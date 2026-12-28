"""Offline production steps for 冬天的奥森. Run with the repository Python."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

sys.dont_write_bytecode = True  # The check command leaves a clean checkout untouched.
from source.timeline import CUES, FRAMES, SECONDS, SIZE
from source.timing import OUTPUT_FPS, OUTPUT_FRAMES, SAMPLE_RATE

EP = Path(__file__).resolve().parent
SOURCE = EP / "source"
AUDIO = EP / "audio"
PORTRAITS = EP.parents[1] / "assets" / "portraits"
BLENDER = Path(
    os.environ.get("BLENDER_PYTHON", EP / ".env-blender/bin/python")
).expanduser()
MIXES = (
    "mix.wav",
    "mom-mix.wav",
    "mom-reading.wav",
    "boy-dialogue.wav",
    "park.wav",
    "fx-only.wav",
    "source-mix.wav",
    "source-mom-mix.wav",
)
CURVES = ("mouth.json", "mom-mouth.json")
PREVIEW = (4, 62, 111, 194, 310, 364, 424, 495, 506, 533)


def check():
    """Validate the inputs shipped in Git, without loading Blender or contacting a service."""
    with wave.open(str(AUDIO / "bed.wav")) as bed:
        if bed.getparams()[:4] != (2, 2, 48000, SECONDS * 48000):
            raise ValueError("环境声应为全片长度的 48 kHz 双声道 16 位 WAV")
    sys.path.insert(0, str(SOURCE))
    from mix_readings import WINDOWS, park_tracks

    park_tracks()
    for i, ((a, b), _) in enumerate(zip(WINDOWS, CUES, strict=True), 1):
        with wave.open(str(AUDIO / "lines" / f"{i:02}.wav")) as line:
            count = round(b * SAMPLE_RATE) - round(a * SAMPLE_RATE)
            if line.getparams()[:4] != (2, 3, SAMPLE_RATE, count):
                raise ValueError(f"第 {i} 句应为 48 kHz 双声道 PCM24，共 {count} 帧")
    for name in CURVES:
        values = json.loads((AUDIO / name).read_text(encoding="utf8"))
        if len(values) != FRAMES or not all(0 <= v <= 1 for v in values):
            raise ValueError(f"口型数据无效 {name}")

    layers = EP / "layers"
    rows = json.loads((layers / "strips.json").read_text(encoding="utf8"))
    tags = set()
    for row in rows:
        name = row["file"]
        if Path(name).name != name or not name.endswith(".png") or "\\" in name:
            raise ValueError(f"无效图层文件名 {name}")
        if not 1 <= row["first"] < row["end"] <= FRAMES + 1:
            raise ValueError(f"图层时间越界 {name}")
        with (layers / name).open("rb") as image:
            if image.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"图层格式无效 {name}")
            image.seek(16)
            if tuple(int.from_bytes(image.read(4), "big") for _ in range(2)) != SIZE:
                raise ValueError(f"图层尺寸不符 {name}")
        tags.add(name.split("-")[0])
    if not {"phone", "title", "item1", "item2", "item3", "item4", "item5"} <= tags:
        raise ValueError("插图或片名缺失")
    if sum(row["channel"] == 3 for row in rows) != len(CUES):
        raise ValueError("字幕与对白数量不一致")

    atlas = PORTRAITS / "textures/mouths.png"
    if not atlas.is_file():
        raise FileNotFoundError(
            f"缺少嘴型图集，可运行 assets/portraits/face_rig/draw_mouths.py 生成 {atlas}"
        )
    with atlas.open("rb") as image:
        header = image.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"嘴型图集格式无效 {atlas}")
    width, height = (int.from_bytes(header[i : i + 4], "big") for i in (16, 20))
    cell_w, cell_h = width // 8, height // 2
    if not width or width % 8 or height % 2 or cell_w * 56 != cell_h * 92:
        raise ValueError("嘴型图集应为两行八列，每格的宽高比为 92:56")

    if not (PORTRAITS / "winter-pair.blend").is_file():
        characters = PORTRAITS.parent / "characters"
        for path in (
            PORTRAITS / "studio.py",
            PORTRAITS / "textures/mother-outfits/04-white-parka.png",
            characters / "son-outfits/01-navy-parka.png",
        ):
            if not path.is_file():
                raise FileNotFoundError(path)
    print(f"输入检查通过，{len(CUES)} 句对白，{len(rows)} 个图层，{FRAMES} 帧。")


def run(python, script, *args):
    print("运行", Path(script).name, *args, flush=True)
    subprocess.run([python, SOURCE / script, *args], check=True)


def prepare():
    run(sys.executable, "mix_readings.py")
    # Jaw keyframes are approved picture inputs. A new mix must never replace them.
    for name in MIXES:
        shutil.copyfile(EP / "cache/mix-cut" / name, AUDIO / name)
    run(sys.executable, "captions.py")


def ready():
    """Reject the 45-second working mix when the delivery files are needed."""
    for name in MIXES:
        path = AUDIO / name
        if not path.is_file():
            return False
        count = (
            SECONDS * SAMPLE_RATE
            if name.startswith("source-")
            else OUTPUT_FRAMES * SAMPLE_RATE // OUTPUT_FPS
        )
        with wave.open(str(path)) as track:
            width = (
                2
                if name.startswith("source-") or name in ("park.wav", "fx-only.wav")
                else 3
            )
            if track.getparams()[:4] != (2, width, SAMPLE_RATE, count):
                return False
    return True


def people():
    if not (PORTRAITS / "winter-pair.blend").is_file():
        run(BLENDER, PORTRAITS / "studio.py", "--save")


def project():
    people()
    if not ready():
        prepare()
    run(BLENDER, "story.py")
    run(BLENDER, "edit.py", "--aosen", "--dubbed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "step",
        choices=(
            "check",
            "prepare",
            "preview",
            "clip",
            "project",
            "render",
            "export",
            "verify",
        ),
    )
    p.add_argument("--metal", action="store_true", help="在 Mac 上使用 Metal 渲染")
    p.add_argument("--frames", nargs="+", type=int, help="仅试渲染指定帧")
    p.add_argument(
        "--span",
        nargs=2,
        type=int,
        metavar=("FIRST", "LAST"),
        help="单独渲染一段带声音的试片，包含起止帧",
    )
    args = p.parse_args()
    # Direct, step-by-step use on a fresh checkout. Never reset an edited index.
    if not (EP / "layers/strips.json").exists() and (EP / "release").is_dir():
        subprocess.run(
            [
                sys.executable,
                EP.parents[1] / "tools/episode_release.py",
                "restore",
                EP,
                "--layers-only",
            ],
            check=True,
        )
    if args.step == "clip":
        if not args.span or not 1 <= args.span[0] <= args.span[1] <= FRAMES:
            p.error(f"clip 需要 --span 起始帧 结束帧，范围为 1–{FRAMES}")
    elif args.span:
        p.error("--span 仅用于 clip")
    if args.frames and (
        args.step != "preview" or any(not 1 <= f <= FRAMES for f in args.frames)
    ):
        p.error(f"--frames 仅用于 preview，帧号范围为 1–{FRAMES}")
    gpu = ["--metal"] if args.metal else []
    if args.step == "check":
        check()
    elif args.step == "prepare":
        prepare()
    elif args.step == "preview":
        people()
        run(BLENDER, "story.py", *gpu, "--test", *map(str, args.frames or PREVIEW))
        run(sys.executable, "export.py", "--aosen", "--check")
        print(EP / "cache/aosen")
    elif args.step == "clip":
        people()
        if not ready():
            prepare()
        values = list(map(str, args.span))
        run(BLENDER, "story.py", *gpu, "--clip", *values)
        run(sys.executable, "export.py", "--aosen", "--dubbed", "--clip", *values)
    elif args.step == "project":
        project()
    elif args.step == "render":
        if not (EP / "aosen.blend").is_file():
            project()
        # Load the edited model. An explicit span refreshes even existing frames.
        run(
            BLENDER,
            "story.py",
            *gpu,
            "--resume",
            "--render",
            "--span",
            "1",
            str(FRAMES),
        )
    elif args.step == "verify":
        run(sys.executable, "verify_cut.py")
    elif args.step == "export":
        if not (EP / "aosen.blend").is_file():
            p.error("请先运行 project 和 render")
        if not ready():
            prepare()
        run(sys.executable, "plate.py", "--bake")
        run(BLENDER, "edit.py", "--aosen", "--dubbed", "--final")
        run(sys.executable, "export.py", "--aosen")
        run(sys.executable, "export.py", "--aosen", "--dubbed")
        run(sys.executable, "export.py", "--aosen", "--mom")
        run(sys.executable, "review_hands.py", "--package", "--clips")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, wave.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
