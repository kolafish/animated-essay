"""Freeze a final silent plate and referenced overlays, or restore them offline."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

INDEX = "layers/strips.json"
MANIFEST = "manifest.json"
LAYER = re.compile(r"[\w-]+\.png")
PLATE = re.compile(r"[\w-]+\.mp4")


def local(root, name):
    path = root / name
    if path.resolve() != path or not path.is_relative_to(root) or path.is_symlink():
        raise ValueError(f"拒绝链接或越界路径 {path}")
    return path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs(folder, plate):
    if not PLATE.fullmatch(plate):
        raise ValueError("只接受 plates 目录下的无声 MP4 文件名")
    rows = json.loads(local(folder, INDEX).read_text(encoding="utf8"))
    if not isinstance(rows, list):
        raise TypeError("无效的图层索引")
    names = set()
    for row in rows:
        if not LAYER.fullmatch(row["file"]):
            raise ValueError("只接受 layers 目录下的 PNG 文件名")
        names.add("layers/" + row["file"])
    return [INDEX, "plates/" + plate, *sorted(names)]


def check_plate(path):
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "json",
            path,
        ]
    )
    if json.loads(raw)["streams"] != [{"codec_type": "video"}]:
        raise ValueError("归档底片必须是单视频轨，不含声音或字幕轨")


def unique(files):
    """Map identical overlays to the first layer name, retaining every VSE path."""
    seen = {}
    return {name: seen.setdefault(files[name], name) for name in sorted(files)}


def verify(folder):
    data = json.loads(local(folder, MANIFEST).read_text(encoding="utf8"))
    if data["format"] != 1 or not re.fullmatch("v[1-9][0-9]*", data["version"]):
        raise ValueError("无效的归档版本")
    files = data["sha256"]
    if set(inputs(folder, data["plate"])) != set(files):
        raise ValueError("归档清单与底片、图层索引不一致")
    archived = set(unique(files).values())
    actual = {
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_symlink() or (p.is_file() and p.name != ".DS_Store")
    }
    if actual != archived | {MANIFEST}:
        raise ValueError(f"归档有额外或缺失的文件 {actual ^ (archived | {MANIFEST})}")
    for name in archived:
        if digest(local(folder, name)) != files[name]:
            raise ValueError(f"归档校验失败 {name}")
    return data


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf8",
    )


def freeze(ep, version, plate):
    if not re.fullmatch("v[1-9][0-9]*", version):
        raise ValueError("版本应为 v1、v2 等")
    names = inputs(ep, plate)
    check_plate(local(ep, "plates/" + plate))
    files = {name: digest(local(ep, name)) for name in names}
    data = {"format": 1, "plate": plate, "version": version, "sha256": files}
    release = local(ep, "release")
    previous = verify(release) if release.exists() else None
    if previous == data:
        print("定稿未变", version)
        return
    if previous and int(version[1:]) <= int(previous["version"][1:]):
        raise ValueError("内容变化时请递增归档版本")
    cache = local(ep, "cache")
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=cache) as temp:
        stage = Path(temp) / "release"
        for name in sorted(set(unique(files).values())):
            dst = stage / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local(ep, name), dst)
        write_json(stage / MANIFEST, data)
        verify(stage)
        if previous:
            backup = local(ep, "cache/archives/" + previous["version"])
            backup.parent.mkdir(parents=True, exist_ok=True)
            if backup.exists():
                raise ValueError(f"保留已有备份，请先检查 {backup}")
            release.rename(backup)
        try:
            stage.rename(release)
        except OSError:
            if previous:
                backup.rename(release)
            raise
    print(
        f"定稿 {version}，{len(files) - 2} 个图层文件，去重后 {len(set(files.values())) - 2} 个。请检查 release/ 再提交。"
    )


def restore(ep, layers_only=False):
    release = local(ep, "release")
    data = verify(release)
    files = data["sha256"]
    # Advance untouched restored files on git pull, never overwrite hand edits.
    ledger = local(ep, "cache/restored.json")
    old = json.loads(ledger.read_text(encoding="utf8")) if ledger.is_file() else {}
    todo = []
    next_state = {}
    for name, stored in unique(files).items():
        if layers_only and name.startswith("plates/"):
            if name in old:
                next_state[name] = old[name]
            continue
        dst = local(ep, name)
        current = digest(dst) if dst.exists() else None
        if current != files[name]:
            if current is not None and current != old.get(name):
                raise ValueError(
                    f"保留本地修改 {name}。请另存后移出工作目录，或使用新副本重建。"
                )
            todo.append((release / stored, dst))
        next_state[name] = files[name]
    ledger.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ledger.parent) as temp:
        for src, dst in todo:
            dst.parent.mkdir(exist_ok=True)
            tmp = Path(temp) / "copy"
            shutil.copyfile(src, tmp)
            os.replace(tmp, dst)
        if next_state != old:
            write_json(Path(temp) / "state", next_state)
            os.replace(Path(temp) / "state", ledger)
    print(f"{ep.name} {data['version']} 归档已核验，恢复 {len(todo)} 项。")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "verify", "restore"))
    cli.add_argument("episode", type=Path)
    cli.add_argument("--version")
    cli.add_argument("--plate", default="animation.mp4")
    cli.add_argument("--layers-only", action="store_true")
    args = cli.parse_args()
    ep = args.episode.resolve()
    if (
        ep.parent.name != "episodes"
        or not re.fullmatch(r"[0-9]+-[a-z0-9-]+", ep.name)
        or not ep.is_dir()
    ):
        cli.error("请指定已有的单集目录")
    try:
        if args.action == "freeze":
            if not args.version:
                cli.error("定稿需要 --version")
            freeze(ep, args.version, args.plate)
        elif args.action == "restore":
            restore(ep, args.layers_only)
        else:
            print("归档校验通过", verify(local(ep, "release"))["version"])
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.CalledProcessError,
    ) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
