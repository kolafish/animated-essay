"""Edit one local recording of eight lines, or eight files in script order.

    .venv/bin/python episodes/01-walk/source/import_lines.py take.m4a
    .venv/bin/python episodes/01-walk/source/import_lines.py 01.wav 02.wav ... 08.wav

Run make.py prepare first. This 45-second rehearsal uses the source clock
and writes to cache/import-lines. For a continuous take with ambiguous
pauses, pass seven cut times in seconds after --cuts. No network access.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from timeline import CUES, DURATIONS, FPS, FRAMES

AUDIO = Path(__file__).resolve().parents[1] / "audio"
CACHE = AUDIO.parent / "cache"
sys.path.insert(0, str(AUDIO))
from dialogue import LEVELS_DB, align, ffmpeg, short_rms
from soundtrack import SR, gain, pan, sample

INDICES = [i for i, cue in enumerate(CUES) if cue[2] == "boy"]
LENGTH = FRAMES * SR // FPS
BLOCK = SR // 100


def decode(path):
    """FFmpeg handles phone recordings as well as WAV, including video files."""
    if not path.is_file():
        raise ValueError(f"找不到本地录音 {path}")
    result = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path.resolve()),
            "-map",
            "0:a:0",
            "-af",
            "highpass=f=64:p=2",
            "-f",
            "f32le",
            "-ac",
            "1",
            "-ar",
            str(SR),
            "pipe:1",
        ],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(
            f"录音解码失败 {path}  {result.stderr.decode(errors='replace')}"
        )
    data = np.frombuffer(result.stdout, "<f4").astype(float)
    if len(data) < sample(0.1) or not np.isfinite(data).all():
        raise ValueError(f"录音为空、过短或损坏 {path}")
    return data


def activity(data):
    """Detect 10 ms sound blocks with a threshold relative to the room floor."""
    energy = short_rms(data, BLOCK)
    if not len(energy) or energy.max() < 1e-4:
        raise ValueError("录音里没有可识别的声音")
    floor, speech = np.percentile(energy, [8, 94])
    speech = max(speech, energy.max() * 0.2)
    threshold = np.clip(floor * 3.3, speech * gain(-32), speech * gain(-17))
    # Ignore isolated ticks without cutting real consonants.
    mask = np.convolve((energy > threshold).astype(int), np.ones(3), "same") >= 2
    indices = np.flatnonzero(mask)
    if len(indices) < 5:
        raise ValueError("录音的有效片段过短")
    return indices


def auto_cuts(data):
    """Select seven quiet boundaries, allowing extra pauses within a sentence.

    Each path through the ordered gaps corresponds to eight contiguous lines.
    Prefer longer boundary pauses and plausible relative line durations. Do
    not assume the speaker follows the film's absolute clock or speaking rate.
    """
    active = activity(data)
    gaps = np.flatnonzero(np.diff(active) >= 13)
    if len(gaps) < len(INDICES) - 1:
        raise ValueError(
            "未找到七个清楚的停顿。可用 --cuts 指定七个切点，或传入八个文件。"
        )
    # Neutral leading/trailing 'gaps' bound the first and last line.
    left = np.r_[active[0], active[gaps + 1]]
    right = np.r_[active[gaps] + 1, active[-1] + 1]
    quiet = np.r_[0, left[1:] - right[:-1], 0] / 100
    expected = np.array([DURATIONS[i] for i in INDICES])
    pace = np.clip(np.sum(right - left) / (100 * expected.sum()), 0.6, 1.45)
    count = len(left)
    costs = np.full(count + 1, np.inf)
    costs[0] = 0
    parents = np.full((len(expected), count + 1), -1, dtype=int)
    for k, duration in enumerate(expected):
        new = np.full_like(costs, np.inf)
        for end in range(k + 1, count - len(expected) + k + 2):
            span = (right[end - 1] - left[:end]) / 100
            shape = (np.log(span / (duration * pace)) / 0.42) ** 2
            candidates = costs[:end] + shape
            start = int(np.argmin(candidates))
            parents[k, end] = start
            new[end] = candidates[start] - 2.2 * min(1.0, quiet[end] / 0.56)
        costs = new
    chosen = []
    for k in range(len(expected) - 1, 0, -1):
        count = parents[k, count]
        chosen.append((left[count] + right[count - 1]) * BLOCK // 2)
    return chosen[::-1]


def split(files, cuts):
    tracks = [decode(p) for p in files]
    if len(tracks) == len(INDICES):
        if cuts is not None:
            raise ValueError("--cuts 只适用于一段连续录音")
        return tracks
    data = tracks[0]
    marks = auto_cuts(data) if cuts is None else [sample(t) for t in cuts]
    if np.any(np.diff([0, *marks, len(data)]) < sample(0.1)):
        raise ValueError("切点应在录音内依次递增，每段至少 0.1 秒")
    print("原录音切点（秒）", " ".join(f"{v / SR:.3f}" for v in marks))
    return np.split(data, marks)


def fit_line(data, index):
    """Retain attack and decay, using pitch-preserving tempo only if needed."""
    active = activity(data)
    clip = data[max(0, (active[0] - 5) * BLOCK) : (active[-1] + 9) * BLOCK].copy()
    start, end = CUES[index][:2]
    room = sample(end) - sample(start)
    pre = 1.0
    if len(clip) + sample(0.025) > room * 1.24:
        # The common editor's first pass limits stretching. Handle unusually
        # slow takes separately, without clipping words or changing pitch.
        pre = (len(clip) + sample(0.025)) / room
        print(f"请复听“{CUES[index][3]}”，录音比预留时间长，需加速约 {pre:.2f} 倍。")
        clip = ffmpeg(clip, f"atempo={pre:.8f}")
    piece, speed = align(clip, room, LEVELS_DB[index])
    at = sample(start) + min(sample(0.047), (room - len(piece)) // 4)
    return at, piece * pan(0.085), speed * pre


def render_boy(lines):
    stem = np.zeros((LENGTH, 2))
    for index, data in zip(INDICES, lines, strict=True):
        try:
            at, clip, tempo = fit_line(data, index)
        except ValueError as exc:
            raise ValueError(f"请核对“{CUES[index][3]}”  {exc}") from exc
        end = at + len(clip)
        assert sample(CUES[index][0]) <= at < end <= sample(CUES[index][1])
        stem[at:end] = clip
        print(f"{at / SR:6.3f} – {end / SR:6.3f} s   ×{tempo:.3f}   {CUES[index][3]}")
    return stem


def mouth(boy):
    values = json.loads((AUDIO / "mom-mouth.json").read_text())
    if len(values) != FRAMES or not all(0 <= x <= 1 for x in values):
        raise ValueError("妈妈的口型数据与本集不匹配")
    mono = boy.mean(axis=1).reshape(FRAMES, SR // FPS)
    rms = np.sqrt(np.average(mono**2, weights=np.hanning(mono.shape[1]), axis=1))
    time = np.arange(FRAMES) / FPS
    for index in INDICES:
        a, b = CUES[index][:2]
        frames = np.flatnonzero((a <= time) & (time < b))
        energy = rms[frames]
        peak = np.percentile(energy, 96)
        if peak <= 1e-4:
            raise ValueError(f"本句未能提取口型 “{CUES[index][3]}”")
        motion = 0.91 * np.clip(energy / peak - 0.045, 0, 1) ** 0.72
        for frame, value in zip(frames, motion, strict=True):
            values[frame] = round(float(value), 4)
    return values


def read_stereo(name):
    with wave.open(str(AUDIO / name), "rb") as wav:
        if wav.getparams()[:4] != (2, 2, SR, LENGTH):
            raise ValueError(f"{name} 格式与本集不匹配")
        return np.frombuffer(wav.readframes(LENGTH), "<i2").reshape(-1, 2) / 32768.0


def mix(boy):
    # The source mix already includes the park, ducking and timed effects.
    if not (AUDIO / "source-mom-mix.wav").is_file():
        raise ValueError("请先运行 make.py prepare，生成 45 秒的妈妈对词版。")
    full = boy + read_stereo("source-mom-mix.wav")
    return full * min(1.0, gain(-1.6) / np.max(abs(full)))


def export(folder, boy, full, curve):
    # Complete all decoding, analysis and writing before replacing any output.
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        stage = Path(temp)
        for name, data in (("boy-dialogue.wav", boy), ("mix.wav", full)):
            with wave.open(str(stage / name), "wb") as wav:
                wav.setparams((2, 2, SR, LENGTH, "NONE", ""))
                wav.writeframes(np.rint(data * 32767).astype("<i2").tobytes())
        (stage / "mouth.json").write_text(json.dumps(curve) + "\n")
        for file in stage.iterdir():
            file.replace(folder / file.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "recordings", type=Path, nargs="+", help="连续录音或按顺序排列的八句录音"
    )
    parser.add_argument(
        "--cuts",
        type=float,
        nargs=len(INDICES) - 1,
        help="手动指定相邻两句之间的秒数位置",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=CACHE / "import-lines",
        help="45 秒试音输出目录，默认本集 cache/import-lines",
    )
    args = parser.parse_args()
    if args.out.resolve() in (AUDIO.resolve(), (CACHE / "mix-cut").resolve()):
        parser.error("请另选试音目录，以免覆盖定稿音频和口型。")
    if len(args.recordings) not in (1, len(INDICES)):
        parser.error("请传入一段包含八句话的录音，或八个按顺序排列的文件。")
    paths = {file.resolve() for file in args.recordings}
    if any(
        (args.out / name).resolve() in paths
        for name in ("mix.wav", "boy-dialogue.wav", "mouth.json")
    ):
        parser.error("请通过 --out 指定其他输出目录以免覆盖原录音。")
    try:
        boy = render_boy(split(args.recordings, args.cuts))
        export(args.out, boy, mix(boy), mouth(boy))
        print(f"45 秒试音和口型已保存到 {args.out}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
