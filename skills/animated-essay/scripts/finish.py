"""Bake an episode's silent plate or composite its approved layers and mix."""

import argparse
import ast
import json
import re
import struct
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace


def episode(folder):
    folder = folder.expanduser()
    ep = folder.resolve(strict=True)
    match = re.fullmatch(r"([0-9]{2,})-[a-z0-9]+(?:-[a-z0-9]+)*", ep.name)
    if not match or int(match[1]) < 2 or ep.parent.name != "episodes":
        raise ValueError("仅处理新集目录，例如 episodes/02-weekend")
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("请使用实际的单集目录")
    return ep


def local(ep, name):
    path = ep / name
    if path.resolve() != path or path.is_symlink():
        raise ValueError("禁止读取或写入链接路径")
    return path


def timeline(code):
    # Read literals only. Never import the generated file as Python code.
    values = {}
    for stmt in ast.parse(code).body:
        if not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1:
            raise ValueError("时间线只接受常量赋值")
        name, node = stmt.targets[0].id, stmt.value
        if name == "SUBFRAMES" and isinstance(node, ast.Call):
            if not (
                isinstance(node.func, ast.Name)
                and node.func.id == "frozenset"
                and not node.keywords
                and len(node.args) <= 1
            ):
                raise ValueError("半帧清单格式错误")
            values[name] = frozenset(
                ast.literal_eval(node.args[0]) if node.args else ()
            )
        else:
            values[name] = ast.literal_eval(node)
    t = SimpleNamespace(**values)
    if t.FPS != 12 or type(t.FRAMES) is not int or t.FRAMES <= 0:
        raise ValueError("须使用每秒 12 帧的正整数帧数")
    if len(t.SIZE) != 2 or any(type(n) is not int or n <= 0 or n % 2 for n in t.SIZE):
        raise ValueError("画幅宽高须为正偶数")
    ends = {last for _, last, _ in t.SHOTS}
    if any(
        type(f) is not int or not 1 <= f < t.FRAMES or f in ends for f in t.SUBFRAMES
    ):
        raise ValueError("半帧编号越界")
    return t


def png(path, size):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[16:24] != struct.pack(">II", *size):
        raise ValueError(f"PNG 格式或尺寸错误 {path.name}")
    return data


def poses(ep, t):
    for f in range(1, t.FRAMES + 1):
        full = png(local(ep, f"frames/f{f:04d}.png"), t.SIZE)
        yield full
        yield (
            png(local(ep, f"frames/g{f:04d}.png"), t.SIZE) if f in t.SUBFRAMES else full
        )


def layers(ep, t):
    rows = json.loads(local(ep, "layers/strips.json").read_text(encoding="utf8"))
    if not isinstance(rows, list) or (getattr(t, "DISPLAY", t.CUES) and not rows):
        raise ValueError("图层清单无效或有对白却缺少图层")
    for row in rows:
        name = row["file"]
        if Path(name).name != name or "\\" in name or not name.endswith(".png"):
            raise ValueError("只允许图层目录内的 PNG 文件名")
        rate = row.get("fps", t.FPS)
        if type(rate) is not int or rate not in (t.FPS, 2 * t.FPS):
            raise ValueError("图层 fps 须为源帧率或成片帧率")
        if any(type(row[k]) is not int for k in ("first", "end", "channel")) or not (
            1 <= row["first"] < row["end"] <= t.FRAMES * (rate // t.FPS) + 1
        ):
            raise ValueError("图层帧号或轨道无效")
    return sorted(rows, key=lambda r: r["channel"])


def layer_rate(t, rows):
    return max((r.get("fps", t.FPS) for r in rows), default=t.FPS)


def overlays(ep, t, rows):
    import skia as sk

    @lru_cache(maxsize=2)
    def flatten(names):
        surface = sk.Surface(*t.SIZE)
        canvas = surface.getCanvas()
        canvas.clear(sk.ColorTRANSPARENT)
        for name in names:
            data = png(local(ep, "layers/" + name), t.SIZE)
            canvas.drawImage(sk.Image.MakeFromEncoded(sk.Data.MakeWithCopy(data)), 0, 0)
        return bytes(surface.makeImageSnapshot().encodeToData(sk.kPNG, 100))

    # Legacy cards use source frames. A subtitle may start halfway through one.
    rate = layer_rate(t, rows)
    spans = []
    for row in rows:
        step = rate // row.get("fps", t.FPS)
        spans.append(((row["first"] - 1) * step, (row["end"] - 1) * step, row["file"]))
    for f in range(t.FRAMES * (rate // t.FPS)):
        yield flatten(tuple(name for first, end, name in spans if first <= f < end))


def verify(path, t, sound):
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-show_streams",
            "-of",
            "json",
            path,
        ]
    )
    streams = json.loads(result)["streams"]
    if [s["codec_type"] for s in streams] != (
        ["video", "audio"] if sound else ["video"]
    ):
        raise ValueError("音视频轨道不符")
    video = streams[0]
    if (
        (video["width"], video["height"]) != tuple(t.SIZE)
        or video["avg_frame_rate"] != f"{2 * t.FPS}/1"
        or int(video["nb_frames"]) != 2 * t.FRAMES
        or any(abs(float(s["duration"]) - t.FRAMES / t.FPS) > 0.002 for s in streams)
    ):
        raise ValueError("画幅、帧率、帧数或时长与时间线不符")
    if sound and (
        streams[1]["channels"] != 2 or int(streams[1]["sample_rate"]) != 48000
    ):
        raise ValueError("混音须为 48 kHz 双声道")


def encode(ep, t, bake):
    plate = local(ep, "plates/animation.mp4")
    target = plate if bake else local(ep, "video/episode.mp4")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]
    rows = []
    rate = 2 * t.FPS
    if not bake:
        verify(plate, t, False)
        rows = layers(ep, t)
        rate = layer_rate(t, rows)
    pipe = [
        "-f",
        "image2pipe",
        "-framerate",
        str(rate),
        "-vcodec",
        "png",
        "-i",
        "pipe:0",
    ]
    if bake:
        frames = poses(ep, t)
        cmd += pipe + ["-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv"]
    else:
        frames = overlays(ep, t, rows) if rows else ()
        cmd += [
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-i",
            plate,
            "-f",
            "wav",
            "-i",
            local(ep, "audio/mix.wav"),
        ]
        if rows:
            cmd += pipe + [
                "-filter_complex",
                "[2:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[art];[0:v][art]overlay[v]",
                "-map",
                "[v]",
            ]
        else:
            cmd += ["-map", "0:v", "-c:v", "copy"]
        cmd += [
            "-map",
            "1:a",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-map_metadata",
            "-1",
            "-metadata",
            f"title={t.TITLE_TEXT}",
        ]
    if bake or rows:
        cmd += [
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-g",
            str(4 * t.FPS),
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
        ]
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / target.name
        cmd += ["-movflags", "+faststart", stage]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
            for frame in frames:
                process.stdin.write(frame)
        if process.returncode:
            raise ValueError(f"FFmpeg 合成失败，退出码 {process.returncode}")
        verify(stage, t, not bake)
        print(stage.replace(target))


def read_timeline(ep):
    plan = local(ep, "cache/compiled/timeline.py")
    if not plan.exists():
        plan = local(ep, "source/timeline.py")
    return timeline(plan.read_text(encoding="utf8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", type=Path)
    parser.add_argument("--bake", action="store_true", help="烘焙静音无字底片")
    parser.add_argument(
        "--quick", action="store_true", help="用底片、图层和混音合成视频"
    )
    args = parser.parse_args()
    if not (args.bake or args.quick):
        parser.error("请选择 --bake、--quick 或同时使用两项")
    try:
        ep = episode(args.episode)
        t = read_timeline(ep)
        if args.bake:
            encode(ep, t, True)
        if args.quick:
            encode(ep, t, False)
    except (
        OSError,
        SyntaxError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.CalledProcessError,
    ) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
