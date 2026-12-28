"""Export the two counting beats at native speed, plus an uncropped Blender still.

From this episode: python3 source/review_hands.py --frame 194 --package
Use --out cache/hand-test to keep all new outputs out of video/.
"""

import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from exposures import TICKS, boundary
from timeline import SECONDS, SIZE
from timing import OUTPUT_FPS as FPS

EP = Path(__file__).resolve().parents[1]
VIDEO = EP / "video"
# Half-open ranges in source ticks (24 per second), mapped in preview().
CUTS = ((288, 588), (944, SECONDS * 24))


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", *args], check=True)


def count_sheet(movie, target):
    # Four successive counts, the unexpected fifth and the final composition.
    select = "+".join(f"eq(n,{boundary(f)})" for f in (174, 205, 240, 274, 514, 534))
    ffmpeg(
        "-i",
        movie,
        "-vf",
        f"select='{select}',scale=720:405:flags=lanczos,tile=2x3:padding=4:color=white",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        "-pix_fmt",
        "yuvj444p",
        target,
    )


def phone_sheet(movie, target):
    # Use the current cut so the push-in shows the same focus as the film.
    select = "+".join(f"eq(n,{boundary(f)})" for f in (58, 64, 69))
    ffmpeg(
        "-i",
        movie,
        "-vf",
        f"select='{select}',crop=930:1080:10:0,scale=520:604:flags=lanczos,"
        "tile=3x1:padding=4:color=white",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        "-pix_fmt",
        "yuvj444p",
        target,
    )


def preview(movie, target, cuts=CUTS, title="小孩哥数到五"):
    # Keep the full dialogue and ambience mix at native size and speed.
    from bisect import bisect_left

    cuts = [(bisect_left(TICKS, a), bisect_left(TICKS, b)) for a, b in cuts]
    inputs = []
    for start, end in cuts:
        inputs.extend(
            [
                "-ss",
                f"{start / FPS:.6f}",
                "-t",
                f"{(end - start) / FPS:.6f}",
                "-i",
                movie,
            ]
        )
    ffmpeg(
        *inputs,
        "-filter_complex",
        "".join(f"[{i}:v][{i}:a]" for i in range(len(cuts)))
        + f"concat=n={len(cuts)}:v=1:a=1[v][a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "fast",
        "-threads",
        "3",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=" + title,
        target,
    )
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", target]
        )
    )["streams"]
    video, audio = streams
    frames = sum(end - start for start, end in cuts)
    if (
        (video["width"], video["height"]) != SIZE
        or video["avg_frame_rate"] != f"{FPS}/1"
        or int(video["nb_frames"]) != frames
        or audio["channels"] != 2
        or abs(float(audio["duration"]) - frames / FPS) > 0.002
    ):
        raise ValueError("预览的画幅、帧数或音轨时长不符")
    print(f"{frames} frames, {frames / FPS:.3f} s, stereo")


def package(target):
    """Build directly from the project and its explicit layer list."""
    folder = "冬天的奥森/"
    note = """# 又是被小孩哥数落的一天

请先完整解压，在 Blender 中打开 aosen.blend。工程使用相对路径，移动时请保留各子目录与工程文件的相对位置。

「03 · 定稿」是 24 fps、921 帧的发布剪辑。轨道 1 使用去掉字幕和声音的定稿底片，轨道 2 和 3 分别为插图与字幕。修改三维动作后请用仓库的 make.py 重新渲染、烘焙和导出。
「02 · 合成与声音」使用动作工程的 12 fps 和按动作时钟回排的对词。两个合成场景的轨道 6 默认启用双人对白和环境声混音。轨道 5 是备用的妈妈对词版，轨道 4 只有环境声。切换时只开启一条音轨，避免环境声叠加。

在「01 · 冬天的奥森」中选「黏土 · 脸壳」，在物体自定义属性里调「口型」（0–7）。嘴型图集已打包。旋转「眼球 · 转动」调整视线。眉毛、上眼皮、下眼皮和睫缘各自有形态键。第 346 帧她避开孩子的目光，第 361–379 帧切到低枝上的乌鸦，第 380 帧回到妈妈的近景。乌鸦和栖枝的特写模型只在这个镜头里显示。

妈妈平时用 0 放松闭唇，2 只在刻意抿嘴时使用。第 117 帧可看一侧提眉、另一侧轻压的追问神态。第 380–432 帧可看她抽手、比划和收手的完整动作。第 415 帧食指轻点，第 426–428 帧闭眼微笑，切回双人镜头前重新睁眼。第 433–472 帧，她说到“视频版”时抬眼、扬起下巴，笑着看回孩子。

两只莫比乌斯金环随头转动。长发上的「随帽摆动」修改器让发梢搭在兜帽外侧。调整转头幅度后，切到侧后方检查耳廓和后发。修改抬手动作时，让插兜的「腕部 · 左」与「左手 · 一点点」交替显隐。

第 482–507 帧是手部特写。先停住四指，第 490.5–494 帧弹开拇指。第 508 帧切回小孩哥，左上角出现第五项，半眯眼和微撇嘴保持到片尾。动作工程 45 秒、12 fps。发布版 38.375 秒、1920×1080，开场跟拍与手部特写另渲染了 35 和 25 个半帧，以 24 fps 播放。片名落稳后另留 22 帧定格，伴着远处的鸟鸣收尾。

audio/mom-reading.wav 和 audio/boy-dialogue.wav 分别是辽宁晓北和小孩哥 B 的定稿干声，已含语速和音色处理。另附 video/walk.srt 中文字幕。
"""
    files = [
        "aosen.blend",
        "plates/aosen.mp4",
        "audio/bed.wav",
        "audio/park.wav",
        "audio/source-mix.wav",
        "audio/source-mom-mix.wav",
        "audio/mom-mix.wav",
        "audio/mix.wav",
        "audio/mom-reading.wav",
        "audio/boy-dialogue.wav",
        "layers/strips.json",
        "video/walk.srt",
    ]
    files.extend(f"audio/lines/{i:02d}.wav" for i in range(1, 14))
    rows = json.loads((EP / "layers/strips.json").read_text(encoding="utf-8"))
    for name in sorted({row["file"] for row in rows}):
        if Path(name).name != name or "\\" in name or Path(name).suffix != ".png":
            raise ValueError(f"无效的图层文件名 {name!r}")
        files.append("layers/" + name)
    with ZipFile(target, "w") as archive:
        for relative in files:
            source = EP / relative
            if source.resolve() != source or not source.is_file():
                raise ValueError(f"工程包缺少本地文件 {relative}")
            mode = ZIP_STORED if source.suffix in {".blend", ".png"} else ZIP_DEFLATED
            archive.write(source, folder + relative, compress_type=mode)
        archive.writestr(folder + "使用说明.md", note, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as check:
        expected = [folder + name for name in [*files, "使用说明.md"]]
        if check.namelist() != expected or check.testzip() is not None:
            raise ValueError("工程包校验失败")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frame", type=int, default=194, help="Blender 源帧号，从 1 开始"
    )
    parser.add_argument("--out", type=Path, default=VIDEO, help="输出目录")
    parser.add_argument(
        "--package", action="store_true", help="同时生成含双人混音与独立干声的工程包"
    )
    parser.add_argument(
        "--clips", action="store_true", help="另导出开场、乌鸦和手部特写"
    )
    args = parser.parse_args()
    frame = EP / "frames" / "aosen" / f"f{args.frame:04d}.png"
    if not frame.is_file():
        parser.error(f"缺少三维渲染帧 {frame}")
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        still = Path(tmp) / "hand-detail.jpg"
        clip = Path(tmp) / "hand-study.mp4"
        ffmpeg(
            "-i", frame, "-frames:v", "1", "-q:v", "1", "-pix_fmt", "yuvj444p", still
        )
        preview(VIDEO / "aosen-dubbed.mp4", clip)
        ending = Path(tmp) / "fifth.mp4"
        preview(VIDEO / "aosen-dubbed.mp4", ending, ((36 * FPS, SECONDS * FPS),))
        outputs = [still, clip, ending]
        if args.clips:
            sheet = Path(tmp) / "counting.jpg"
            count_sheet(VIDEO / "aosen-dubbed.mp4", sheet)
            outputs.append(sheet)
            phone = Path(tmp) / "phone-focus.jpg"
            phone_sheet(VIDEO / "aosen-dubbed.mp4", phone)
            outputs.append(phone)
            cover = Path(tmp) / "aosen-cover.jpg"
            ffmpeg(
                "-ss",
                str(boundary(532) / FPS),
                "-i",
                VIDEO / "aosen-dubbed.mp4",
                "-frames:v",
                "1",
                "-q:v",
                "1",
                "-pix_fmt",
                "yuvj444p",
                cover,
            )
            outputs.append(cover)
            for file, title, span in (
                ("opening.mp4", "海马卷卷是什么", (0, 282)),
                ("phone-focus.mp4", "海马卷卷 · 手机回想", (12, 210)),
                ("reaction.mp4", "妈妈的反应和乌鸦特写", (660, 864)),
                ("mom-gesture.mp4", "其实……还有一个更新的呢", (758, 864)),
                ("slow-hand.mp4", "第五根手指", CUTS[-1]),
                ("ending-look.mp4", "小孩哥的最后一眼", (1014, SECONDS * FPS)),
            ):
                path = Path(tmp) / file
                preview(VIDEO / "aosen-dubbed.mp4", path, (span,), title)
                outputs.append(path)
        if args.package:
            archive = Path(tmp) / "aosen-blender.zip"
            package(archive)
            outputs.append(archive)
        for path in outputs:
            print(path.replace(args.out / path.name))


if __name__ == "__main__":
    main()
