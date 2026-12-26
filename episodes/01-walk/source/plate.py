"""Recompose the dubbed cut from the silent plate. Use --bake after a 3D render."""

import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import skia as sk
import verify_cut
from export import EP, SIZE, VIDEO, strips
from timeline import FPS, FRAMES, HAND_FRAMES

PLATE = EP / "plates/aosen.mp4"
QUICK = VIDEO / "aosen-quick.mp4"


def poses():
    folder = EP / "frames/aosen"
    for f in range(1, FRAMES + 1):
        pose = (folder / f"f{f:04d}.png").read_bytes()
        yield pose
        yield (folder / f"g{f:04d}.png").read_bytes() if f in HAND_FRAMES[:-1] else pose


def overlays():
    # Each overlay holds for two output frames, including during the hand insert.
    rows = strips()
    if rows is None:
        raise FileNotFoundError(EP / "layers/strips.json")

    @lru_cache(maxsize=2)
    def flatten(names):
        surface = sk.Surface(*SIZE)
        canvas = surface.getCanvas()
        canvas.clear(sk.ColorTRANSPARENT)
        for name in names:
            canvas.drawImage(sk.Image.open(str(EP / "layers" / name)), 0, 0)
        return bytes(surface.makeImageSnapshot().encodeToData(sk.kPNG, 100))

    for f in range(1, FRAMES + 1):
        yield flatten(tuple(r["file"] for r in rows if r["first"] <= f < r["end"]))


def encode(filename, *, bake):
    # Send PNGs directly to FFmpeg, without extracting the plate to disk.
    args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]
    args += [
        "-f",
        "image2pipe",
        "-framerate",
        str(FPS * (2 if bake else 1)),
        "-vcodec",
        "png",
        "-i",
        "pipe:0",
    ]
    if bake:
        args += [
            "-an",
            "-vf",
            "hqdn3d=2:1.5:1.8:1.3,scale=out_color_matrix=bt709:out_range=tv",
        ]
    else:
        args += [
            "-i",
            PLATE,
            "-i",
            EP / "audio/mix.wav",
            "-filter_complex",
            "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[art];[1:v][art]overlay[v]",
            "-map",
            "[v]",
            "-map",
            "2:a",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-metadata",
            "title=又是被小孩哥数落的一天",
        ]
    args += [
        "-c:v",
        "libx264",
        "-crf",
        "14" if bake else "16",
        "-g",
        str(4 * FPS),
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        filename,
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in poses() if bake else overlays():
            proc.stdin.write(frame)
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, args)


def check_plate(path):
    info = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
    )
    (video,) = json.loads(info)["streams"]
    if (
        (video["width"], video["height"]) != SIZE
        or int(video["nb_frames"]) != FRAMES * 2
        or video["avg_frame_rate"] != f"{FPS * 2}/1"
    ):
        raise ValueError("底片画幅、帧数或帧率不符")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bake", action="store_true", help="从 Blender 的整帧与半帧更新无声底片"
    )
    bake = parser.parse_args().bake
    if not bake:
        check_plate(PLATE)
        if not (EP / "audio/mix.wav").is_file():
            parser.error("请先运行 make.py prepare")
    target = PLATE if bake else QUICK
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as folder:
        staged = Path(folder) / target.name
        encode(staged, bake=bake)
        if bake:
            check_plate(staged)
        else:
            verify_cut.check_streams(staged)
            verify_cut.check_dialogue(staged)
            verify_cut.check_phone(staged)
        verify_cut.check_hand(staged)
        print(staged.replace(target))


if __name__ == "__main__":
    main()
