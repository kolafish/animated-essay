#!/usr/bin/env python3
"""Local opt-in post-commit hook. Never stages, commits or force pushes."""

import argparse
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
    r"(?:README\.md|\.gitignore|tools/push_materials\.py|docs/[^/]+\.md"
    r"|assets/\.gitignore"
    r"|assets/(?:characters|scenes|portraits)/(?:[\w.-]+/)*(?:\.gitignore|[\w.-]+\.(?:blend|png|jpg|py|md))"
    r"|episodes/[0-9]+-[a-z0-9-]+/(?:"
    r"\.gitignore|README\.md|requirements(?:-blender)?\.txt|make\.py|rebuild\.sh|双人配音\.command"
    r"|source/[\w.-]+\.(?:py|html|sh)"
    r"|layers/(?:strips\.json|[\w-]+\.png)"
    r"|audio/(?:bed\.wav|lines/\d+\.wav|[\w.-]+\.py|(?:mom-)?mouth\.json|双人台词\.txt|试戏/[\w-]+\.mp3)"
    r"|plates/(?:[\w-]+-safe\.png|[\w-]+\.mp4)"
    r"|video/[\w-]+\.(?:jpg|srt)))"
)


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8").strip("\n")


def check_commit(commit):
    diff = git("diff-tree", "--no-commit-id", "--no-renames", "-r", "-z", commit)
    fields = diff.split("\0")
    for meta, name in zip(fields[::2], fields[1::2]):
        mode = meta.split()[1]
        private = {"cache", "raw", "references", "frames", "work"}
        allowed = name in SKILL_FILES or (
            SHARED.fullmatch(name) and not private.intersection(name.split("/"))
        )
        if mode not in ("100644", "100755", "000000") or not allowed:
            raise ValueError(f"提交 {commit[:8]} 含未列入自动推送范围的路径 {name!r}")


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
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(f"未确认推送成功，本地提交保留。{exc}", file=sys.stderr)
        sys.exit(1)
