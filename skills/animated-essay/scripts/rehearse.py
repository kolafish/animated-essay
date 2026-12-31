"""Rehearse local line WAVs, optionally comparing tempos per speaker in cache/."""

import argparse
import json
import math
import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import skia as sk
from episode import subtitle_text
from finish import episode, local, read_timeline

RATE = 48000


def parse_tempos(settings, cast):
    tempos = {}
    for item in settings:
        role, _, value = item.partition("=")
        if role not in cast or role in tempos:
            raise ValueError(f"试速角色未定义或重复 {role!r}")
        try:
            rate = float(value)
        except ValueError:
            raise ValueError(f"请用 角色=倍率 指定试速，例如 {role}=1.06") from None
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError(f"{role} 的倍率须为有限正数")
        tempos[role] = rate
    return tempos


def take(path, tempo=1.0):
    filters = [] if tempo == 1.0 else ["-af", f"atempo={tempo}"]
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file",
            "-f",
            "wav",
            "-i",
            path,
            *filters,
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "-",
        ]
    )
    line = np.frombuffer(raw, "<f4")
    if not len(line) or not np.isfinite(line).all() or np.max(abs(line)) < 0.001:
        raise ValueError(f"缺少可用人声 {path.name}")
    # Trim only outside the first and last voiced sound, never internal pauses.
    active = np.flatnonzero(abs(line) > np.max(abs(line)) * 0.008)
    return line[max(0, active[0] - 960) : active[-1] + 1440]


def voices(ep, out, t, tempos):
    step = RATE // t.FPS
    dry = np.zeros(t.FRAMES * step, dtype=np.float32)
    mouths = {role: np.zeros(t.FRAMES) for role in t.CAST}
    timing = []
    for n, (a, b, role, _) in enumerate(t.CUES, 1):
        tempo = tempos.get(role, 1.0)
        wav = take(local(ep, f"audio/lines/{n:02}.wav"), tempo)
        first, last = round(a * RATE), round(b * RATE)
        if len(wav) > last - first:
            raise ValueError(
                f"第 {n} 句实长 {len(wav) / RATE:.3f} 秒，超出 {b - a:.3f} 秒，请调整分镜或读法"
            )
        dry[first : first + len(wav)] = wav
        timing.append(
            {
                "line": n,
                "role": role,
                "tempo": tempo,
                "start": a,
                "duration": round(len(wav) / RATE, 4),
                "remaining": round((last - first - len(wav)) / RATE, 4),
            }
        )
        # No other speaker can drive this character's mouth at the cut.
        lo, hi = first // step, math.ceil((first + len(wav)) / step)
        buf = np.zeros((hi - lo) * step)
        buf[first % step : first % step + len(wav)] = wav
        energy = np.sqrt(np.mean(buf.reshape(-1, step) ** 2, axis=1))
        scale = max(1e-6, float(np.percentile(energy, 95)))
        jaw = np.clip(energy / scale - 0.04, 0, 1) ** 0.7
        mouths[role][lo:hi] = np.maximum(mouths[role][lo:hi], jaw * 0.88)
    data = {role: values.round(4).tolist() for role, values in mouths.items()}
    (out / "timing.json").write_text(
        json.dumps(timing, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    (out / "mouth.json").write_text(
        json.dumps(data, ensure_ascii=False) + "\n", encoding="utf8"
    )
    with wave.open(str(out / "dialogue.wav"), "wb") as dest:
        dest.setparams((2, 2, RATE, len(dry), "NONE", ""))
        dest.writeframes(
            np.repeat(np.rint(dry.clip(-1, 1) * 32767).astype("<i2"), 2).tobytes()
        )


def captions(out, t):
    # Use the two caption colours from the series. Check each glyph and fit.
    w, h = t.SIZE
    rows = []
    split = hasattr(t, "DISPLAY")
    track = t.DISPLAY if split else t.CUES
    rate = 2 * t.FPS if split else t.FPS
    texts = [subtitle_text(words) for _, _, _, words in track]
    layouts = texts.copy()
    if split:
        # Anchor an accumulating line to its final width, even for three reveals.
        for i in range(len(track) - 2, -1, -1):
            _, b, role, _ = track[i]
            start, _, following, _ = track[i + 1]
            if b == start and role == following and texts[i + 1].startswith(texts[i]):
                layouts[i] = layouts[i + 1]
    for n, (a, b, role, _) in enumerate(track, 1):
        text, line = texts[n - 1], layouts[n - 1]
        for family in ("PingFang SC", "Noto Sans CJK SC"):
            face = sk.Typeface.MakeFromName(family, sk.FontStyle.Bold())
            if face and all(face.unicharToGlyph(ord(c)) for c in line):
                break
        else:
            raise ValueError(f"第 {n} 条字幕缺字，请更换字体或拆句")
        size = min(w / 15, h / 17)
        font = sk.Font(face, size)
        width = font.measureText(line)
        if width > w * 0.90:
            raise ValueError(f"第 {n} 条字幕过长，请拆句或单独排版")
        surface = sk.Surface(w, h)
        canvas = surface.getCanvas()
        canvas.clear(sk.ColorTRANSPARENT)
        ink = sk.Paint(
            Color=0xEF372322,
            AntiAlias=True,
            Style=sk.Paint.kStroke_Style,
            StrokeWidth=size * 0.12,
        )
        ink.setStrokeJoin(sk.Paint.kRound_Join)
        fill = sk.Paint(
            Color=0xFFFFFCF1 if role == "boy" else 0xFFFFE3AC, AntiAlias=True
        )
        for paint in (ink, fill):
            canvas.drawString(text, (w - width) / 2, h * 0.925, font, paint)
        filename = f"line-{n:02}.png"
        surface.makeImageSnapshot().save(str(out / filename), sk.kPNG)
        rows.append(
            {
                "file": filename,
                "name": text,
                "first": math.ceil(a * rate) + 1,
                "end": math.ceil(b * rate) + 1,
                **({"fps": rate} if split else {}),
                "channel": 3,
            }
        )
    (out / "strips.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--captions-only", action="store_true")
    mode.add_argument(
        "--tempo",
        action="append",
        default=[],
        metavar="角色=倍率",
        help="按角色试速，可重复，例如 --tempo mom=1.06 --tempo boy=1.10。保留各句入点。",
    )
    args = p.parse_args()
    try:
        ep = episode(args.episode)
        t = read_timeline(ep)
        tempos = parse_tempos(args.tempo, t.CAST)
        target = local(ep, "cache/rehearsal-paced" if tempos else "cache/rehearsal")
        target.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=target) as tmp:
            out = Path(tmp)
            captions(out, t)
            if not args.captions_only:
                voices(ep, out, t, tempos)
            for item in out.iterdir():
                item.replace(target / item.name)
        print(target)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
