#!/usr/bin/env python3
"""Local opt-in post-commit hook. Never stages, commits or force pushes."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REMOTE = "https://github.com/kolafish/animated-essay.git"
UPSTREAM = "refs/remotes/origin/main"
# Only these versioned skill files. Its references are production notes,
# distinct from a family's private episode reference images.
SKILL_FILES = {
    "skills/animated-essay/" + name
    for name in (
        "SKILL.md",
        "agents/openai.yaml",
        "references/plan.md",
        "references/production.md",
        "scripts/episode.py",
        "scripts/staging.py",
        "scripts/rehearse.py",
        "scripts/finish.py",
    )
}
# Only published asset directories and selected takes. Check intermediate
# commits too, so deleting a private file in the last commit cannot hide it.
SHARED = re.compile(
    r"(?:README\.md|\.gitignore|tools/(?:push_materials|episode_release|test_episode_release)\.py|docs/[^/]+\.md"
    r"|assets/\.gitignore"
    r"|assets/portraits/renders/(?:duo|pair|wardrobe)\.png"
    r"|assets/(?:characters|scenes|portraits)/(?!renders/)(?:[\w.-]+/)*(?:\.gitignore|[\w.-]+\.(?:blend|png|jpg|py|md))"
    r"|episodes/[0-9]+-[a-z0-9-]+/(?:"
    r"\.gitignore|README\.md|requirements(?:-blender)?\.txt|make\.py|rebuild\.sh|双人配音\.command"
    r"|source/[\w.-]+\.(?:py|html|sh)"
    r"|audio/(?:bed\.wav|lines/\d+\.wav|[\w.-]+\.py|(?:mom-)?mouth\.json|双人台词\.txt)"
    r"|plates/[\w-]+-safe\.png"
    r"|video/[\w-]+\.(?:jpg|srt)))"
)
LEGACY = re.compile(
    r"(?:assets/portraits/renders/[\w-]+\.png|episodes/[0-9]+-[a-z0-9-]+/"
    r"(?:layers/(?:strips\.json|[\w-]+\.png)|plates/[\w-]+\.mp4|audio/试戏/[\w-]+\.mp3))"
)
RELEASE = re.compile(
    r"episodes/([0-9]+-[a-z0-9-]+)/release/"
    r"(?:manifest\.json|layers/(?:strips\.json|[\w-]+\.png)|plates/[\w-]+\.mp4)"
)


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8").strip("\n")


def check_release(commit, episode):
    """Validate the committed tree, even when a later commit changed it."""
    root = f"episodes/{episode}/release/"
    message = git("show", "-s", "--format=%B", commit).splitlines()
    manifest = json.loads(git("show", f"{commit}:{root}manifest.json"))
    version = manifest["version"]
    marker = f"Episode-Release: {episode} {version}"
    if not re.fullmatch(r"v[1-9]\d*", version) or marker not in message:
        raise ValueError(f"仅定稿提交可更新归档，请核对提交标记 {marker}")
    if manifest["format"] != 1:
        raise ValueError("不支持的归档格式")
    parent = f"{commit}^"
    if git("ls-tree", parent, "--", root + "manifest.json"):
        previous = json.loads(git("show", f"{parent}:{root}manifest.json"))
        if int(version[1:]) <= int(previous["version"][1:]):
            raise ValueError("更新定稿必须递增版本")
    if not re.fullmatch(r"[\w-]+\.mp4", manifest["plate"]):
        raise ValueError("底片文件名无效")
    rows = json.loads(git("show", f"{commit}:{root}layers/strips.json"))
    names = {"layers/strips.json", "plates/" + manifest["plate"]}
    names.update("layers/" + row["file"] for row in rows)
    files = manifest["sha256"]
    if set(files) != names or not all(RELEASE.fullmatch(root + n) for n in names):
        raise ValueError("归档索引与清单不符")
    unique = {}
    for name in sorted(files):
        unique.setdefault(files[name], root + name)
    paths = git("ls-tree", "-r", "--name-only", "-z", commit, "--", root)
    if set(paths.rstrip("\0").split("\0")) != set(unique.values()) | {
        root + "manifest.json"
    }:
        raise ValueError("归档含额外或缺失的文件")
    for digest, name in unique.items():
        data = subprocess.check_output(["git", "show", f"{commit}:{name}"])
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"归档内容与校验值不符 {name}")


def check_commit(commit):
    diff = git("diff-tree", "--no-commit-id", "--no-renames", "-r", "-z", commit)
    fields = diff.split("\0")
    releases = set()
    for meta, name in zip(fields[::2], fields[1::2]):
        mode = meta.split()[1]
        private = {"cache", "raw", "references", "frames", "work"}
        allowed = name in SKILL_FILES or (
            SHARED.fullmatch(name) and not private.intersection(name.split("/"))
        )
        if mode == "000000" and LEGACY.fullmatch(name):
            allowed = True
        # The approved park and its isolated sync reference are one FLAC.
        # Require the same release marker and version bump as for the plate.
        if name == "episodes/01-walk/audio/park-fx.flac":
            releases.add("01-walk")
            allowed = True
        if match := RELEASE.fullmatch(name):
            releases.add(match[1])
            allowed = True
        if mode not in ("100644", "100755", "000000") or not allowed:
            raise ValueError(f"提交 {commit[:8]} 含未列入自动推送范围的路径 {name!r}")
    for episode in releases:
        check_release(commit, episode)


def main():
    hook = Path(__file__).name == "post-commit"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--push", action="store_true", help="检查后推送，默认只检查")
    args = parser.parse_args()
    if hook and os.environ.get("ANIMATED_ESSAY_NO_PUSH") == "1":
        return
    if git("branch", "--show-current") != "main":
        if hook:
            return
        raise ValueError("仅支持 main 分支")
    if git("remote", "get-url", "--push", "--all", "origin") != REMOTE:
        raise ValueError("origin 的推送地址已变化")
    if git("rev-parse", "--symbolic-full-name", "@{upstream}") != UPSTREAM:
        raise ValueError("main 的上游已变化")
    head = git("rev-parse", "HEAD")
    base = git("rev-parse", UPSTREAM)
    if base == head:
        print("本地提交已与 origin/main 对齐")
        return
    if git("merge-base", base, head) != base:
        raise ValueError("本地历史与 origin/main 分叉")
    lines = git("rev-list", "--parents", f"{base}..{head}").splitlines()
    for row in lines:
        if len(row.split()) != 2:
            raise ValueError("请手工核对合并提交")
        check_commit(row.split()[0])
    print(f"已核对 {len(lines)} 个待推送提交，目标为 {REMOTE} main", flush=True)
    if hook or args.push:
        subprocess.run(
            [
                "git",
                "push",
                "--no-follow-tags",
                "--recurse-submodules=no",
                "origin",
                f"{head}:refs/heads/main",
            ],
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            check=True,
            timeout=240,
        )


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:
        print(f"未确认推送成功，本地提交保留。{exc}", file=sys.stderr)
        sys.exit(1)
