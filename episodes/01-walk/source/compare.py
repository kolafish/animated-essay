"""Compare two Blender passes with the same camera, dialogue and frame numbers."""

import argparse
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk
from timeline import CUES, FPS, HAND_FRAMES

EP = Path(__file__).resolve().parents[1]
# Inclusive frames and horizontal crop origin. Keep the same crop on both sides.
SHOTS = [
    (52, 72, 560),
    (73, 105, 238),
    (106, 140, 83),
    (296, 330, 389),
    (380, 431, 154),
    (482, 507, 245),
    (508, 517, 234),
]


def paint(c, width=0, alpha=1.0, blur=0):
    p = sk.Paint(Color=int("ff" + c, 16), AntiAlias=True)
    p.setAlphaf(alpha)
    if width:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, blur))
    return p


@lru_cache(maxsize=40)
def font(size, family="PingFang SC"):
    face = sk.Typeface.MakeFromName(
        family, sk.FontStyle(900, 5, sk.FontStyle.kUpright_Slant)
    )
    if (
        not face
        or face.unicharToGlyph(ord("妈") if family != "Bradley Hand" else ord("a")) == 0
    ):
        name = "Sans" if family == "Bradley Hand" else "Noto Sans CJK SC"
        face = sk.Typeface.MakeFromName(name, sk.FontStyle.Bold())
    if not face or (family != "Bradley Hand" and not face.unicharToGlyph(ord("妈"))):
        raise RuntimeError("重新排版需要中文字体，请安装 Noto Sans CJK SC 或使用随片的图层。")
    result = sk.Font(face, size)
    result.setSubpixel(True)
    result.setHinting(sk.FontHinting.kNone)
    return result


def sound(dest):
    with wave.open(str(EP / "audio/mix.wav")) as src, wave.open(str(dest), "wb") as out:
        out.setparams(src.getparams())
        block = src.getframerate() // FPS
        fade = np.linspace(0, 1, block // 10)[:, None]
        for a, b, _ in SHOTS:
            src.setpos((a - 1) * block)
            part = np.frombuffer(src.readframes((b - a + 1) * block), "<i2")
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
        if not shot or shot.dimensions() != sk.ISize(1280, 720):
            raise ValueError(f"需要 1280 × 720 的源帧  {path / filename}")
        c.drawImageRect(
            shot,
            sk.Rect.MakeXYWH(left, 0, 720, 720),
            sk.Rect.MakeXYWH(i * 720, 0, 720, 720),
        )
    c.drawRect(sk.Rect.MakeXYWH(718, 0, 4, 720), paint("FCF7EE"))
    c.drawRect(sk.Rect.MakeXYWH(0, 720, 1440, 90), paint("242B35"))
    c.drawString("调整前", 45, 777, font(30), paint("D6DCE2"))
    c.drawString("调整后", 1305, 777, font(30), paint("FFC85F"))
    t = (f - 1) / FPS
    words = next((line for a, b, _, line in CUES if a <= t < b), "")
    if f in HAND_FRAMES:
        words = "第五根手指"
    face = font(36)
    c.drawString(words, 720 - face.measureText(words) / 2, 779, face, paint("FFFAF0"))
    return (
        surface.makeImageSnapshot()
        .toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        .tobytes()
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", type=Path, help="前一版 f####.png 和 g####.png 所在目录")
    cli.add_argument("--after", type=Path, default=EP / "frames/aosen")
    cli.add_argument("--output", type=Path, default=EP / "video/acting-comparison.mp4")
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
            str(FPS * 2),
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
        with subprocess.Popen(command, stdin=subprocess.PIPE) as movie:
            for a, b, x in SHOTS:
                for f in range(a, b + 1):
                    full = frame(paths, f"f{f:04d}.png", x, f)
                    movie.stdin.write(full)
                    if f in HAND_FRAMES[:-1]:
                        full = frame(paths, f"g{f:04d}.png", x, f)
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
