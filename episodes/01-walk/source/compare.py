"""Compare two Blender passes with the same camera, dialogue and frame numbers."""

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import skia as sk
from captions import caption_text, font, paint
from exposures import exposure, span
from timeline import CUES, FPS, HAND_FRAMES
from timing import OUTPUT_FPS

EP = Path(__file__).resolve().parents[1]
# Inclusive frames and horizontal crop origin. Keep the same crop on both sides.
SHOTS = [
    (52, 72, 560),
    (73, 105, 238),
    (106, 141, 45),
    (142, 192, 58),
    (296, 330, 389),
    (380, 432, 208),
    (433, 472, 45),
    (473, 481, 198),
    (508, 522, 198),
    (523, 540, 5),
]


def sound(dest):
    with (
        wave.open(str(EP / "audio/mix.wav")) as src,
        wave.open(str(dest), "wb") as out,
    ):
        out.setparams(src.getparams())
        block = src.getframerate() // OUTPUT_FPS
        fade = np.linspace(0, 1, src.getframerate() // 120)[:, None]
        for a, b, _ in SHOTS:
            frames = span(a, b)
            src.setpos(frames.start * block)
            part = np.frombuffer(src.readframes(len(frames) * block), "<i2")
            samples = part.reshape(-1, 2).astype(float)
            samples[: len(fade)] *= fade
            samples[-len(fade) :] *= fade[::-1]
            out.writeframes(samples.astype("<i2").tobytes())


def frame(paths, filename, left, f):
    surface = sk.Surface(1440, 810)
    c = surface.getCanvas()
    c.clear(sk.ColorWHITE)
    for i, path in enumerate(paths):
        shot = sk.Image.open(str(path / filename))
        if not shot or shot.width() * 9 != shot.height() * 16:
            raise ValueError(f"需要 16:9 的源帧  {path / filename}")
        c.drawImageRect(
            shot,
            sk.Rect.MakeXYWH(
                left * shot.height() / 720, 0, shot.height(), shot.height()
            ),
            sk.Rect.MakeXYWH(i * 720, 0, 720, 720),
        )
    c.drawRect(sk.Rect.MakeXYWH(718, 0, 4, 720), paint("FCF7EE"))
    c.drawRect(sk.Rect.MakeXYWH(0, 720, 1440, 90), paint("242B35"))
    c.drawString("调整前", 45, 777, font(30), paint("D6DCE2"))
    c.drawString("调整后", 1305, 777, font(30), paint("FFC85F"))
    t = (f - 1) / FPS
    words = next((caption_text(line) for a, b, _, line in CUES if a <= t < b), "")
    if f in HAND_FRAMES:
        words = "第五根手指"
    face = font(36)
    c.drawString(words, 720 - face.measureText(words) / 2, 779, face, paint("FFFAF0"))
    return (
        surface.makeImageSnapshot()
        .toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        .tobytes()
    )


def portraits(paths, output, *, mother=False):
    """Use the same normalized region even if render resolution has changed."""
    shots = (
        [
            (86, 594, 319, 464),
            (117, 402, 240, 287),
            (415, 646, 365, 566),
            (428, 603, 302, 480),
        ]
        if mother
        else [
            (117, 402, 240, 287),
            (170, 402, 257, 453),
            (415, 646, 365, 566),
            (516, 570, 286, 483),
        ]
    )
    args = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    filters = []
    for row, folder in enumerate(paths):
        for k, (f, x, y, side) in enumerate(shots):
            args.extend(["-i", folder / f"f{f:04}.png"])
            indexes = row * len(shots) + k
            filters.append(
                f"[{indexes}:v]crop=iw*{side}/1280:ih*{side}/720:"
                f"iw*{x - side / 2}/1280:ih*{y - side / 2}/720,"
                f"scale=358:358:flags=lanczos,setsar=1,pad=360:360:0:0:white[t{indexes}]"
            )
    filters.append("".join(f"[t{i}]" for i in range(8)) + "xstack=inputs=8:grid=4x2")
    subprocess.run(
        [
            *args,
            "-filter_complex",
            ";".join(filters),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-pix_fmt",
            "yuvj444p",
            output,
        ],
        check=True,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", type=Path, help="前一版 f####.png 和 g####.png 所在目录")
    cli.add_argument("--after", type=Path, default=EP / "frames/aosen")
    cli.add_argument("--output", type=Path, default=EP / "video/acting-comparison.mp4")
    cli.add_argument("--portraits", type=Path, help="另存上下两排表情对照 JPG")
    cli.add_argument("--mother", type=Path, help="另存妈妈的四个反应对照 JPG")
    args = cli.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        track = Path(temp) / "compare.wav"
        dest = Path(temp) / "compare.mp4"
        sound(track)
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            "1440x810",
            "-r",
            str(OUTPUT_FPS),
            "-i",
            "pipe:0",
            "-i",
            track,
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-preset",
            "fast",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            dest,
        ]
        paths = args.before, args.after
        if args.portraits:
            portraits(paths, args.portraits)
        if args.mother:
            portraits(paths, args.mother, mother=True)
        with subprocess.Popen(command, stdin=subprocess.PIPE) as movie:
            for a, b, x in SHOTS:
                previous = None
                for i in span(a, b):
                    prefix, f = exposure(i)
                    filename = f"{prefix}{f:04d}.png"
                    if filename != previous:
                        full = frame(paths, filename, x, f)
                        previous = filename
                    movie.stdin.write(full)
        if movie.returncode:
            raise subprocess.CalledProcessError(movie.returncode, command)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-xerror", "-i", dest, "-f", "null", "-"],
            check=True,
        )
        dest.replace(args.output)
        print(args.output)


if __name__ == "__main__":
    main()
