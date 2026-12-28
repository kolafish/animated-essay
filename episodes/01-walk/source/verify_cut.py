"""Offline checks for the delivered picture, spoken lines and hand insert."""

import json
import re
import subprocess
import wave
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from exposures import boundary, span
from mix_readings import DELIVERY, WINDOWS, read24
from timeline import (
    CARD_TIMES,
    CUES,
    FPS,
    FRAMES,
    HAND_FRAMES,
    OPEN_END,
    OPEN_START,
    SIZE,
    TITLE,
    TRACK_FRAMES,
)
from timing import (
    MOTION_FRAMES,
    OUTPUT_FPS,
    OUTPUT_FRAMES,
    OUTPUT_SECONDS,
    TITLE_HOLD,
    to_output,
)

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
        (v["width"], v["height"]) != SIZE
        or int(v["nb_frames"]) != OUTPUT_FRAMES
        or v["avg_frame_rate"] != f"{OUTPUT_FPS}/1"
        or a["channels"] != 2
        or int(a["sample_rate"]) != RATE
        or any(abs(float(s["duration"]) - OUTPUT_SECONDS) > 0.002 for s in (v, a))
    ):
        raise ValueError("双人版画面或音轨的时长、画幅、帧率或声道不符")
    print(f"{OUTPUT_SECONDS:.3f} 秒，{v['nb_frames']} 帧，{a['sample_rate']} Hz 双声道")


def check_dialogue(movie=MOVIE):
    track = read24(EP / "audio/mix.wav", DELIVERY).ravel()
    data = decode("-i", movie, "-vn", "-f", "f32le")
    actual = np.frombuffer(data, "<f4")
    mouth = np.array(json.loads((EP / "audio/mouth.json").read_text()))
    time = np.arange(FRAMES) / FPS
    for i, (start, end, _, words) in enumerate(CUES, 1):
        # Compare the decoded AAC at its exact timeline position, allowing for
        # lossy coding. Also reject lines with no active jaw keyframes.
        a, b = WINDOWS[i - 1]
        span = slice(2 * round(a * RATE), 2 * round(b * RATE))
        r = np.corrcoef(track[span], actual[span])[0, 1]
        if not np.isfinite(r) or r < 0.96:
            raise ValueError(f"第 {i} 句音频与混音不符  {words}")
        if not np.any(mouth[(time >= start) & (time < end)] > 0.05):
            raise ValueError(f"第 {i} 句缺少口型  {words}")
    print(f"{len(CUES)} 句音频与混音对齐，每句均有口型")
    tail = slice(2 * MOTION_FRAMES * (RATE // OUTPUT_FPS), len(track))
    call = actual[tail].reshape(-1, 2)
    if (
        np.std(call) < 1e-5
        or np.corrcoef(track[tail], actual[tail])[0, 1] < 0.92
        or np.std(call[-RATE // 10 :]) > 0.15 * np.std(call[: RATE // 2])
    ):
        raise ValueError("片名定格期间的公园声与鸟鸣应随母带渐弱")
    check_effects(actual.reshape(-1, 2))


def check_effects(decoded):
    """Match the transient to both decoded channels, even under speech."""
    with wave.open(str(EP / "audio/fx-only.wav")) as wav:
        assert wav.getparams()[:4] == (2, 2, RATE, OUTPUT_FRAMES * (RATE // OUTPUT_FPS))
        fx = (
            np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, 2)
            / 32768
        )
    cues = [(4.25, 570, -1), (OPEN_END, 358, 0), (TITLE, 160, 0)]
    cues.extend(zip(CARD_TIMES, (988, 1109, 1245, 1480, 1661), (1, 1, 1, 1, -1)))
    for t, hz, side in cues:
        t = to_output(t)
        span = slice(round(t * RATE), round((t + 0.32) * RATE))
        mono = fx[span].mean(axis=1)
        peak = np.argmax(abs(np.fft.rfft(mono, n=RATE)))
        if abs(peak - hz) > 8:
            raise ValueError(f"{t:.2f} 秒提示音缺失或音高不符")
        left, right = (mono @ decoded[span]) / (mono @ mono)
        if min(left, right) < 0.35 or (side and side * (right - left) < 0.03):
            raise ValueError(f"{t:.2f} 秒拟音与成片不同步或声像错误")
        print(f"{t:.2f} 秒  {hz} Hz  左 {left:.2f} 右 {right:.2f}")


def check_graphics(movie=MOVIE):
    """Catch an old picture stream being reused after a timing or art edit."""
    import skia as sk

    rows = json.loads((EP / "layers/strips.json").read_text(encoding="utf8"))
    (caption,) = [r for r in rows if r["file"] == "line-07.png"]
    if (
        caption["name"] != "然后又是 Life Mem"
        or not any(r["name"] == "Life Mem App" and r["channel"] == 2 for r in rows)
        or not caption["first"] <= 253 < caption["end"]
    ):
        raise ValueError("第七句只在项目卡片上保留 App，请检查卡片与字幕图层")
    fifth = [r for r in rows if r["file"].startswith("item5-")]
    first, end = HAND_FRAMES.stop, round(TITLE * FPS) + 1
    if (
        [f for r in fifth for f in range(r["first"], r["end"])]
        != list(range(first, end))
        or boundary(end) - boundary(first) < 26
        or any(r["first"] < first and r["end"] > HAND_FRAMES.start for r in rows)
    ):
        raise ValueError("手部特写须干净，第五项从反应镜头开始并留足阅读时间")
    samples = [(f, 2) for f in (55, 61, 64, 69, 174, 209, 244, 274, first + 5, end + 8)]
    samples.extend([(244, 3), (340, 3)])
    for f, channel in samples:
        (row,) = [
            r for r in rows if r["channel"] == channel and r["first"] <= f < r["end"]
        ]
        layer = sk.Image.open(str(EP / "layers" / row["file"]))
        rgba = layer.toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        solid = rgba[:, :, 3] == 255
        raw = decode(
            "-ss",
            str(boundary(f) / OUTPUT_FPS),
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
        rgb = np.frombuffer(raw, np.uint8).reshape(SIZE[1], SIZE[0], 3)
        diff = np.abs(rgb[solid].astype(float) - rgba[solid, :3])
        if not diff.size or diff.mean() > 8:
            raise ValueError(f"成片与第 {f} 帧图层不一致")
    print(
        f"手机推近、五张项目卡片和片名均与图层一致，第五项停留 {boundary(end) - boundary(first)} 帧"
    )
    # Include the last moving exposure in this comparison. The extra 22
    # exposures hold picture and title together, with audio free to decay.
    raw = decode(
        "-ss",
        str((MOTION_FRAMES - 1) / OUTPUT_FPS),
        "-i",
        movie,
        "-frames:v",
        str(TITLE_HOLD + 1),
        "-vf",
        "scale=320:180",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
    )
    tail = np.frombuffer(raw, np.uint8).reshape(TITLE_HOLD + 1, 180, 320)
    if (
        tail[0].std() < 12
        or np.abs(tail.astype(float) - tail[0]).mean(axis=(1, 2)).max() > 1.0
    ):
        raise ValueError("片名定格缺失或片尾出现切黑")
    print(f"片名多停 {TITLE_HOLD} 帧，最后一帧仍在画面内")


def check_loudness(movie=MOVIE):
    result = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-i",
            movie,
            "-vn",
            "-af",
            "ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    # Keep the same EBU R128 measurement as the production checklist.
    values = dict(
        re.findall(r"^\s*(I|LRA|Peak):\s*([-+.\d]+)", result.stderr, re.MULTILINE)
    )
    if not {"I", "LRA", "Peak"} <= values.keys():
        raise ValueError("无法从 FFmpeg 结果读取 EBU R128 响度数据")
    level, peak = float(values["I"]), float(values["Peak"])
    print(f"成片 {level:.1f} LUFS，真峰 {peak:.1f} dBTP，LRA {values['LRA']} LU")
    if not (-16 <= level <= -14 and peak <= -1):
        print("请复听发布版并检查响度与真峰余量")


def check_tracking(movie=MOVIE):
    samples = span(TRACK_FRAMES.start, TRACK_FRAMES.stop - 1)
    count = len(samples)
    data = decode(
        "-ss",
        str(samples.start / OUTPUT_FPS),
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
    # Test scenery rather than the child's gestures or subtitle changes.
    step = np.abs(np.diff(frames[:-1, :128, :78].astype(float), axis=0)).mean(
        axis=(1, 2)
    )
    if np.count_nonzero(step > 0.12) < len(step) - 3:
        raise ValueError("请检查开场跟拍的 24 fps 中间帧")
    print("开场跟拍的背景连续移动")


def check_hand(movie=MOVIE):
    samples = span(HAND_FRAMES.start, HAND_FRAMES.stop - 1)
    count = len(samples)
    data = decode(
        "-ss",
        str(samples.start / OUTPUT_FPS),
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
    start, end = [
        round(to_output(t) * OUTPUT_FPS) - samples.start for t in (OPEN_START, OPEN_END)
    ]
    if np.count_nonzero(motion > 0.08) < len(motion) - 3 or (
        motion[start:end].mean() < 1.5 * motion[5:start].mean()
    ):
        raise ValueError("请检查拇指展开时的半帧渲染和成片帧率")
    print("掌心特写含连续的中间姿势")


def check_archive():
    with ZipFile(EP / "video/aosen-blender.zip") as bundle:
        base = "冬天的奥森/"
        rows = json.loads((EP / "layers/strips.json").read_text(encoding="utf8"))
        required = {
            "aosen.blend",
            "audio/mix.wav",
            "audio/source-mix.wav",
            "audio/source-mom-mix.wav",
            "audio/park.wav",
            "plates/aosen.mp4",
            "video/walk.srt",
            "layers/strips.json",
        }
        required.update("layers/" + row["file"] for row in rows)
        required.update(f"audio/lines/{i:02d}.wav" for i in range(1, len(CUES) + 1))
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
    check_graphics()
    check_loudness()
    check_tracking()
    check_hand()
    check_archive()
