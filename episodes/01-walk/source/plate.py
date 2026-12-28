"""Recompose the dubbed cut from the silent plate. Use --bake after a 3D render."""

import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import skia as sk
import verify_cut
from export import EP, SIZE, VIDEO, strips, wait_for_frame
from exposures import exposure
from timing import OUTPUT_FPS, OUTPUT_FRAMES

PLATE = EP / "plates/aosen.mp4"
QUICK = VIDEO / "aosen-quick.mp4"


def poses(wait):
    folder = EP / "frames/aosen"

    def read(name, frame):
        path = folder / f"{name}{frame:04d}.png"
        if wait:
            wait_for_frame(path, frame)
        return path.read_bytes()

    previous = None
    for i in range(OUTPUT_FRAMES):
        item = exposure(i)
        if item != previous:
            pose = read(*item)
            previous = item
        yield pose


def overlays():
    # Sample the same source exposure as the plate, even across speed changes.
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

    for i in range(OUTPUT_FRAMES):
        _, f = exposure(i)
        yield flatten(tuple(r["file"] for r in rows if r["first"] <= f < r["end"]))


def encode(filename, *, bake, wait=False):
    # Send PNGs directly to FFmpeg, without extracting the plate to disk.
    args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]
    args += [
        "-f",
        "image2pipe",
        "-framerate",
        str(OUTPUT_FPS),
        "-vcodec",
        "png",
        "-i",
        "pipe:0",
    ]
    if bake:
        args += [
            "-an",
            "-vf",
            "hqdn3d=1:0.75:0.9:0.65,scale=out_color_matrix=bt709:out_range=tv",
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
            "224k",
            "-metadata",
            "title=又是被小孩哥数落的一天",
        ]
    args += [
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-g",
        str(2 * OUTPUT_FPS),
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
        for frame in poses(wait) if bake else overlays():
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
        or int(video["nb_frames"]) != OUTPUT_FRAMES
        or video["avg_frame_rate"] != f"{OUTPUT_FPS}/1"
    ):
        raise ValueError("底片画幅、帧数或帧率不符")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bake", action="store_true", help="从 Blender 的整帧与半帧更新无声底片"
    )
    parser.add_argument(
        "--wait", action="store_true", help="从空目录开始渲染时，等待每一帧写完"
    )
    args = parser.parse_args()
    bake = args.bake
    if args.wait and not bake:
        parser.error("--wait 只用于 --bake")
    if not bake:
        check_plate(PLATE)
        if not (EP / "audio/mix.wav").is_file():
            parser.error("请先运行 make.py prepare")
    target = PLATE if bake else QUICK
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as folder:
        staged = Path(folder) / target.name
        encode(staged, bake=bake, wait=args.wait)
        if bake:
            check_plate(staged)
        else:
            verify_cut.check_streams(staged)
            verify_cut.check_dialogue(staged)
            verify_cut.check_graphics(staged)
            verify_cut.check_loudness(staged)
        verify_cut.check_tracking(staged)
        verify_cut.check_hand(staged)
        print(staged.replace(target))


if __name__ == "__main__":
    main()
