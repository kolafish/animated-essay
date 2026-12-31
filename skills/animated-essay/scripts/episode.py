"""Prepare one private episode workbench, or compile a reviewed plan locally."""

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

FPS = 12
IGNORE = """/cache/
/frames/
/layers/
/plates/*.mp4
/plates/tmp*/
/video/tmp*/
/.venv/
/.env-blender/
/*.blend
/audio/raw/
/audio/试戏/
/audio/*.wav
!/audio/bed.wav
/video/*.mp4
"""
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"


def repo_root(explicit):
    candidates = (
        [explicit]
        if explicit
        else [
            Path.cwd(),
            *Path.cwd().parents,
            Path(__file__).resolve().parents[3],
            Path.home() / "animated-essay",
        ]
    )
    for root in candidates:
        root = root.expanduser().resolve()
        if (root / "docs/单集检查表.md").is_file() and (
            root / "episodes/01-walk"
        ).is_dir():
            return root
    raise ValueError("未找到动画随笔仓库，请指定 --repo")


def new(args):
    root = repo_root(args.repo)
    episodes = root / "episodes"
    if episodes.is_symlink() or not re.fullmatch(SLUG, args.slug):
        raise ValueError("请使用真实 episodes 目录与英文短名，例如 after-school")
    story = (
        args.text
        if args.text is not None
        else (
            args.file.expanduser().read_text(encoding="utf-8-sig")
            if args.file
            else sys.stdin.read()
        )
    )
    if not story.strip():
        raise ValueError("请提供本集文字")
    refs = [p.expanduser().resolve(strict=True) for p in args.ref]
    if not all(p.is_file() for p in refs):
        raise ValueError("每个 --ref 对应一个普通文件")
    numbers = [
        int(m[1]) for d in episodes.iterdir() if (m := re.match(r"^(\d+)-", d.name))
    ]
    target = episodes / f"{max(numbers, default=1) + 1:02d}-{args.slug}"
    # Use a private, ignored cache. Do not put names, drafts or attachments in source.
    with TemporaryDirectory(dir=episodes) as tmp:
        work = Path(tmp) / "episode"
        cache = work / "cache"
        for name in (
            "source",
            "audio/lines",
            "layers",
            "plates",
            "video",
            "frames",
            "cache/references",
        ):
            (work / name).mkdir(parents=True)
        (work / ".gitignore").write_text(IGNORE, encoding="utf8")
        # Copy only the import adapter. Faces, materials and animation controls
        # remain shared. No cues or reactions from the pilot are inherited.
        adapter = episodes / "01-walk/source/portrait_rig.py"
        if adapter.is_file():
            shutil.copyfile(adapter, work / "source/portrait_rig.py")
        (cache / "story.txt").write_text(story, encoding="utf8")
        shutil.copyfile(root / "docs/单集检查表.md", cache / "检查表.md")
        for i, ref in enumerate(refs, 1):
            shutil.copyfile(ref, cache / "references" / f"{i:02d}-{ref.name}")
        plan = {
            "title": "",
            "scene": "",
            "cast": {},
            "shots": [],
            "cues": [],
            "cards": [],
        }
        (cache / "plan.json").write_text(
            json.dumps(plan, indent=2) + "\n", encoding="utf8"
        )
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        work.rename(target)
    print(target)


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("请补全标题、场景、角色、镜头说明或台词")
    return value.strip()


def stamp(seconds):
    minutes, ms = divmod(round(1000 * seconds), 60000)
    return f"{minutes // 60:02d}:{minutes % 60:02d}:{ms // 1000:02d},{ms % 1000:03d}"


def subtitle_text(words):
    return label(words if words.endswith("...") else words.rstrip("，。,."))


def display_track(rows, cast, frames):
    """Place explicitly timed subtitles on the output grid, independent of takes."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("display 需列出完整字幕，不分段时可省略该字段")
    rate = FPS * 2
    track = []
    previous = 0
    for i, (a, b, role, words) in enumerate(rows, 1):
        if role not in cast or not 0 <= a < b <= frames / FPS:
            raise ValueError(f"第 {i} 条字幕角色未定义或时间越界")
        first, end = round(a * rate), round(b * rate)
        if a < previous or first >= end:
            raise ValueError(f"第 {i} 条字幕重叠或不足一帧")
        track.append((first / rate, end / rate, role, label(words)))
        previous = b
    return tuple(track)


def compile_plan(plan):
    title, scene = label(plan["title"]), label(plan["scene"])
    cast = {label(k): label(v) for k, v in plan["cast"].items()}
    frames, shots, half = 0, [], []
    for shot in plan["shots"]:
        first, last = frames + 1, shot["last"]
        smooth = shot.get("smooth", False)
        if type(last) is not int or last < first or type(smooth) is not bool:
            raise ValueError("请按顺序给出每个镜头的最后一帧和 smooth 布尔值")
        shots.append((first, last, label(shot["action"])))
        if smooth:
            half.extend(range(first, last))  # never motion-sample across a cut
        frames = last
    if not frames:
        raise ValueError("分镜为空")
    cues = []
    for i, (start, end, role, words) in enumerate(plan["cues"], 1):
        if (
            role not in cast
            or not 0 <= start < end <= frames / FPS
            or (cues and start < cues[-1][1])
            or stamp(start) == stamp(end)
            or math.ceil(start * FPS) >= math.ceil(end * FPS)
        ):
            raise ValueError(f"第 {i} 句角色未定义、时长不足、重叠或越界")
        cues.append((start, end, role, label(words)))
    display = (
        display_track(plan["display"], cast, frames) if "display" in plan else None
    )
    subs = []
    for i, (start, end, _, text) in enumerate(display or cues, 1):
        subtitle = subtitle_text(text)
        subs.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{subtitle}\n")
    cards = []
    for first, last, text, side in plan.get("cards", []):
        if not (
            type(first) is type(last) is int
            and any(a <= first <= last <= b for a, b, _ in shots)
            and side in ("left", "center", "right")
        ):
            raise ValueError("卡片须在单镜头内，位置填 left、center 或 right")
        cards.append(
            (
                first,
                last,
                label(text),
                {"left": -0.2, "center": 0.0, "right": 0.2}[side],
            )
        )
    size = plan.get("size", [1920, 1080])
    if len(size) != 2 or any(type(x) is not int or x <= 0 or x % 2 for x in size):
        raise ValueError("宽高均须为正偶数")
    fields = {
        "TITLE_TEXT": title,
        "SCENE": scene,
        "CAST": cast,
        "FPS": FPS,
        "FRAMES": frames,
        "SECONDS": frames / FPS,
        "SIZE": tuple(size),
        "SHOTS": tuple(shots),
        "CUES": tuple(cues),
        "CARDS": tuple(cards),
        "SUBFRAMES": frozenset(half),
    }
    if display is not None:
        fields["DISPLAY"] = display
    code = "# Generated by animated-essay. Shots and cards include both end frames.\n"
    code += "".join(f"{k} = {v!r}\n" for k, v in fields.items())
    board = [f"# {title}", f"{scene}　·　{frames / FPS:g} 秒"]
    board.extend(cast.values())
    roles = {"mom": "妈妈", "boy": "小孩哥", "narrator": "旁白"}
    for n, (first, last, action) in enumerate(shots, 1):
        a, b = (first - 1) / FPS, last / FPS
        board += [f"## {n:02}　{a:.2f}–{b:.2f} 秒", action]
        for start, end, role, text in cues:
            if start < b and end > a:
                who = roles.get(role, role)
                carry = "（接上镜）" if start < a else ""
                board.append(f"{start:g}–{end:g} 秒　{who}{carry}　「{text}」")
        for begin, finish, text, pan in cards:
            if first <= begin <= last:
                side = "左侧" if pan < 0 else "右侧" if pan > 0 else "中央"
                board.append(f"第 {begin}–{finish} 帧　{side}显示「{text}」")
    return code, "\n".join(subs), "\n\n".join(board) + "\n"


def build(args):
    ep = args.episode.expanduser().resolve()
    match = re.fullmatch(r"(\d{2,})-" + SLUG, ep.name)
    if ep.parent.name != "episodes" or not match or int(match[1]) < 2:
        raise ValueError("仅处理新集目录")
    cache = ep / "cache"
    out = cache / "compiled"
    if cache.is_symlink() or out.is_symlink():
        raise ValueError("不写入链接目录")
    plan = json.loads((cache / "plan.json").read_text(encoding="utf8"))
    timeline, srt, board = compile_plan(plan)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        for name, content in (
            ("timeline.py", timeline),
            ("episode.srt", srt),
            ("分镜.md", board),
        ):
            stage = Path(tmp) / name
            stage.write_text(content, encoding="utf8")
            stage.replace(out / name)
    print(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("new", help="按序建集，默认从标准输入读取正文")
    start.add_argument("--repo", type=Path)
    start.add_argument("--slug", required=True)
    source = start.add_mutually_exclusive_group()
    source.add_argument("--file", type=Path)
    source.add_argument("--text")
    start.add_argument("--ref", type=Path, action="append", default=[])
    start.set_defaults(run=new)
    compile_command = commands.add_parser(
        "build", help="检查分镜与台词，生成当集时间线和 SRT"
    )
    compile_command.add_argument("episode", type=Path)
    compile_command.set_defaults(run=build)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
