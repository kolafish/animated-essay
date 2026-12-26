"""Offline checks for the delivered picture, spoken lines and hand insert."""

import json
import subprocess
import wave
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from timeline import CUES, FPS, FRAMES, HAND_FRAMES, SECONDS

EP = Path(__file__).resolve().parents[1]
MOVIE = EP / "video/aosen-dubbed.mp4"
RATE = 48000


def decode(*args):
    return subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *args, "-"]
    )


def check_streams(movie=MOVIE):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
    )
    streams = {r["codec_type"]: r for r in json.loads(result)["streams"]}
    v, a = streams["video"], streams["audio"]
    if (
        (v["width"], v["height"]) != (1280, 720)
        or int(v["nb_frames"]) != FRAMES * 2
        or v["avg_frame_rate"] != f"{FPS * 2}/1"
        or a["channels"] != 2
        or int(a["sample_rate"]) != RATE
        or any(abs(float(s["duration"]) - SECONDS) > 0.002 for s in (v, a))
    ):
        raise ValueError("双人版画面或音轨的时长、画幅、帧率或声道不符")
    print(f"{SECONDS} 秒，{v['nb_frames']} 帧，{a['sample_rate']} Hz 双声道")


def check_dialogue(movie=MOVIE):
    with wave.open(str(EP / "audio/mix.wav")) as wav:
        track = np.frombuffer(wav.readframes(wav.getnframes()), "<i2")
    data = decode("-i", movie, "-vn", "-f", "f32le")
    actual = np.frombuffer(data, "<f4")
    mouth = np.array(json.loads((EP / "audio/mouth.json").read_text()))
    time = np.arange(FRAMES) / FPS
    for i, (start, end, _, words) in enumerate(CUES, 1):
        # Compare the decoded AAC at its exact timeline position, allowing for
        # lossy coding. Also reject lines with no active jaw keyframes.
        span = slice(2 * round(start * RATE), 2 * round(end * RATE))
        r = np.corrcoef(track[span], actual[span])[0, 1]
        if not np.isfinite(r) or r < 0.96:
            raise ValueError(f"第 {i} 句音频与混音不符  {words}")
        if not np.any(mouth[(time >= start) & (time < end)] > 0.05):
            raise ValueError(f"第 {i} 句缺少口型  {words}")
    print(f"{len(CUES)} 句音频与混音对齐，每句均有口型")


def check_phone(movie=MOVIE):
    """Catch accidental reuse of a pre-zoom picture stream with updated audio."""
    import skia as sk

    for f in (55, 60, 68):
        layer = sk.Image.open(str(EP / f"layers/phone-{f:03}.png"))
        rgba = layer.toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        solid = rgba[:, :, 3] == 255
        raw = decode(
            "-ss",
            str((f - 1) / FPS),
            "-i",
            movie,
            "-frames:v",
            "1",
            "-vf",
            "scale=in_color_matrix=bt709",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
        )
        rgb = np.frombuffer(raw, np.uint8).reshape(720, 1280, 3)
        diff = np.abs(rgb[solid].astype(float) - rgba[solid, :3])
        if not diff.size or diff.mean() > 8:
            raise ValueError(f"手机镜头与第 {f} 帧图层不一致")
    print("整屏、推近和海马卷卷特写均与图层一致")


def check_hand(movie=MOVIE):
    count = len(HAND_FRAMES) * 2
    data = decode(
        "-ss",
        str((HAND_FRAMES.start - 1) / FPS),
        "-i",
        movie,
        "-frames:v",
        str(count),
        "-vf",
        "scale=320:180",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
    )
    frames = np.frombuffer(data, np.uint8).reshape(count, 180, 320)
    # A duplicated 12 fps export would be missing the intermediate poses.
    palm = frames[:, 30:150, 75:225].astype(float)
    motion = np.mean(abs(np.diff(palm, axis=0)), axis=(1, 2))
    if np.count_nonzero(motion[9:40] > 0.08) < 24:
        raise ValueError("请检查拇指展开时的半帧渲染和成片帧率")
    print("掌心特写含连续的中间姿势")


def check_archive():
    with ZipFile(EP / "video/aosen-blender.zip") as bundle:
        base = "冬天的奥森/"
        rows = json.loads((EP / "layers/strips.json").read_text(encoding="utf8"))
        required = {
            "aosen.blend",
            "audio/mix.wav",
            "video/walk.srt",
            "layers/strips.json",
        }
        required.update("layers/" + row["file"] for row in rows)
        missing = {base + path for path in required} - set(bundle.namelist())
        if missing:
            raise ValueError(f"工程包缺少 {sorted(missing)}")
        for name in bundle.namelist():
            if name == base + "使用说明.md":
                continue
            path = (EP / name.removeprefix(base)).resolve()
            if not path.is_relative_to(EP) or bundle.read(name) != path.read_bytes():
                raise ValueError(f"工程包与当前文件不一致  {name}")
        print(f"已核对工程包中的 {len(bundle.namelist())} 项")


if __name__ == "__main__":
    check_streams()
    check_dialogue()
    check_phone()
    check_hand()
    check_archive()
