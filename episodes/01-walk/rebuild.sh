#!/bin/sh
# Rebuild episode 01 on macOS or Linux from the files in a clean clone.
set -eu
cd "$(dirname "$0")"
mode=${1:-quick}
if [ "$#" -gt 0 ]; then shift; fi
case "$mode" in
  quick) [ "$#" = 0 ] || { echo '用法  sh rebuild.sh quick' >&2; exit 2; } ;;
  clip) [ "$#" -ge 2 ] || { echo '用法  sh rebuild.sh clip 52 72 [--metal]' >&2; exit 2; } ;;
  full)
    if [ -e aosen.blend ]; then
      echo '已存在 aosen.blend。请先另存编辑内容，或按 README 的分步命令从现有工程渲染。' >&2
      exit 1
    fi
    ;;
  *) echo '用法  sh rebuild.sh [quick | clip FIRST LAST [--metal] | full [--metal]]' >&2; exit 2 ;;
esac

for cmd in uv ffmpeg ffprobe; do
  command -v "$cmd" >/dev/null || { echo "请先安装 $cmd" >&2; exit 1; }
done
ffmpeg -hide_banner -encoders 2>/dev/null | grep -qw libx264 || {
  echo '请使用包含 libx264 的 FFmpeg。' >&2
  exit 1
}

setup() {
  if [ ! -x "$1/bin/python" ]; then uv venv --python "$2" "$1"; fi
  uv pip install --python "$1/bin/python" -r "$3"
}
setup .venv 3.12 requirements.txt
run() { .venv/bin/python -u make.py "$@"; }
restore() { .venv/bin/python ../../tools/episode_release.py restore "$PWD" "$@"; }
if [ "$mode" = quick ]; then restore; else restore --layers-only; fi
run check
if [ "$mode" != quick ] && [ -z "${BLENDER_PYTHON:-}" ]; then
  setup .env-blender 3.13 requirements-blender.txt
fi
run prepare
case "$mode" in
  quick) .venv/bin/python -u source/plate.py ;;
  clip) run clip --span "$@" ;;
  full)
    run project
    run render "$@"
    run export
    run verify
    ;;
esac
