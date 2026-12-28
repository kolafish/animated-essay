"""Compose held poses, 24 fps tracking and the thumb close-up. Later dubs can reuse the video stream."""

import argparse
import json
import subprocess
import time
import wave
from functools import lru_cache
from pathlib import Path

import captions
import skia as sk
from exposures import exposure, span
from timeline import FPS, FRAMES, SIZE, SUBFRAMES
from timing import OUTPUT_FPS, OUTPUT_FRAMES, SAMPLE_RATE

EP = Path(__file__).resolve().parents[1]
VIDEO = EP / "video"


@lru_cache(maxsize=1)
def strips():
    index = EP / "layers/strips.json"
    if not index.is_file() and all(path.is_file() for path in captions.INSERT_SOURCES):
        return None
    items = json.loads(index.read_text(encoding="utf8"))
    return sorted(items, key=lambda item: item["channel"])


def composite(image, f):
    surface = sk.Surface(*SIZE)
    c = surface.getCanvas()
    scene = sk.Image.open(str(image))
    if scene is None:
        raise RuntimeError(f"Missing completed frame {f} at {image}")
    c.drawImageRect(
        scene, sk.Rect.MakeWH(*SIZE), sk.SamplingOptions(sk.FilterMode.kLinear)
    )
    # Use the same layers as the Blender sequencer on every machine.
    artwork = strips()
    if artwork is None:
        captions.draw(c, (f - 1) / FPS, *SIZE)
    else:
        for row in artwork:
            if row["first"] <= f < row["end"]:
                c.drawImage(captions.image(EP / "layers" / row["file"]), 0, 0)
    return surface.makeImageSnapshot()


def stream(path, f):
    return (
        composite(path, f)
        .toarray(
            colorType=sk.ColorType.kRGBA_8888_ColorType,
            alphaType=sk.AlphaType.kOpaque_AlphaType,
        )
        .tobytes()
    )


def wait_for_frame(path, f):
    # Each shot's half frames arrive after its full frame pass finishes.
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        if path.is_file() and path.stat().st_size > 32:
            with path.open("rb") as image:
                image.seek(-8, 2)
                if image.read(4) == b"IEND":
                    return
        time.sleep(0.3)
    raise TimeoutError(f"渲染尚未完成，缺少第 {f} 帧")


def export(dubbed, rebuild, wait=False, *, aosen=False, mom=False, clip=None):
    shots = EP / "frames"
    if aosen:
        shots /= "aosen"
    base = "aosen" if aosen else "walk"
    cut = VIDEO / f"{base}.mp4"
    suffix, audio = (
        ("-mom", "mom-mix.wav")
        if mom
        else (("-dubbed", "mix.wav") if dubbed else ("", "bed.wav"))
    )
    if aosen and not (dubbed or mom):
        audio = "park.wav"
    if not aosen and (dubbed or mom):
        audio = "source-" + audio
    sound = EP / "audio" / audio
    target = VIDEO / f"{base}{suffix}.mp4"
    first, last = clip or (1, FRAMES)
    selection = span(first, last) if aosen else range(2 * (first - 1), 2 * last)
    if clip:
        shots = EP / "cache" / "clips" / f"{first:04d}-{last:04d}"
        target = shots.with_suffix(".mp4")
    if not sound.is_file():
        raise FileNotFoundError(sound)

    frames = OUTPUT_FRAMES if aosen else FRAMES * 2
    with wave.open(str(sound)) as track:
        width = 3 if aosen and (dubbed or mom) else 2
        if track.getparams()[:4] != (
            2,
            width,
            SAMPLE_RATE,
            frames * SAMPLE_RATE // OUTPUT_FPS,
        ):
            raise ValueError(
                f"音轨与发布时长不符，请重跑 make.py prepare　{sound.name}"
            )
    # Use the already-captioned picture for changing only the soundtrack.
    copy = not clip and target != cut and cut.is_file() and not rebuild
    if copy:
        # A prior cut can share this filename. Check its duration before reuse.
        count = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                cut,
            ]
        ).strip()
        copy = count == str(len(selection)).encode()
    if not copy:
        if not wait:
            spans = [("f", range(first, last + 1))]
            if aosen:
                spans.append(
                    ("g", [f for f in sorted(SUBFRAMES) if first <= f <= last])
                )
            for prefix, frames in spans:
                for f in frames:
                    p = shots / f"{prefix}{f:04d}.png"
                    if not p.is_file() or not p.stat().st_size:
                        raise FileNotFoundError(f"请先完成三维渲染，缺少 {p.name}")
        if not clip:
            captions.export_srt()
    tmp = target.with_suffix(".partial.mp4")
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    args += (
        ["-i", str(cut)]
        if copy
        else [
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{SIZE[0]}x{SIZE[1]}",
            "-r",
            str(2 * FPS),
            "-i",
            "pipe:0",
        ]
    )
    if clip:
        args += [
            "-ss",
            str(selection.start / OUTPUT_FPS),
            "-t",
            str(len(selection) / OUTPUT_FPS),
        ]
    args += ["-i", str(sound), "-map", "0:v:0", "-map", "1:a:0"]
    if copy:
        args += ["-c:v", "copy"]
    else:
        denoise = "hqdn3d=1:0.75:0.9:0.65," if aosen else ""
        args += [
            "-vf",
            denoise + "fps=24,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "medium",
            "-g",
            "48",
        ]
    if audio == "bed.wav":
        args += ["-af", "volume=9dB"]
    args += [
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=又是被小孩哥数落的一天",
        "-metadata",
        "album=生活小剧场",
        str(tmp),
    ]
    if copy:
        subprocess.run(args, check=True)
    else:
        with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:
            previous = None
            for i in selection:
                prefix, f = exposure(i) if aosen else ("f", i // 2 + 1)
                path = shots / f"{prefix}{f:04d}.png"
                if path != previous:
                    if wait:
                        wait_for_frame(path, f)
                    if f % 60 == 0:
                        print("Frames", f, flush=True)
                    frame = stream(path, f)
                    previous = path
                enc.stdin.write(frame)
        if enc.returncode:
            raise subprocess.CalledProcessError(enc.returncode, args)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(tmp), "-f", "null", "-"],
        check=True,
    )
    tmp.replace(target)
    print(target)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--aosen", action="store_true", help="Use the portrait-cast frames.")
    voices = p.add_mutually_exclusive_group()
    voices.add_argument("--dubbed", action="store_true")
    voices.add_argument("--mom", action="store_true", help="Use the mother-only mix.")
    p.add_argument("--rebuild", action="store_true")
    p.add_argument("--wait", action="store_true")
    p.add_argument(
        "--check", action="store_true", help="Preview overlays on test renders."
    )
    p.add_argument("--clip", nargs=2, type=int)
    opt = p.parse_args()
    if opt.clip and not (opt.aosen and 1 <= opt.clip[0] <= opt.clip[1] <= FRAMES):
        p.error("--clip requires --aosen and an inclusive frame range")
    VIDEO.mkdir(exist_ok=True)
    if opt.check:
        tests = EP / "cache"
        if opt.aosen:
            tests /= "aosen"
        for path in sorted(tests.glob("test[0-9][0-9][0-9][0-9].png")):
            f = int(path.stem[4:])
            im = composite(path, f)
            im.save(str(path.with_name(f"review{f:04d}.jpg")), sk.kJPEG, 96)
    else:
        export(
            opt.dubbed,
            opt.rebuild,
            opt.wait,
            aosen=opt.aosen,
            mom=opt.mom,
            clip=opt.clip,
        )


if __name__ == "__main__":
    main()
