"""只读检查已保存的工程，检测妈妈的头发与耳廓、金环和兜帽的表面相交。

在本集目录用 .env-blender/bin/python source/check_drape.py 抽查关键姿势。
加 --frames 16.5 86 117 445 指定姿势，加 --all 检查全片整帧和实际渲染的半帧。
"""

import argparse
from collections import Counter
from pathlib import Path

import bpy  # Initialize Blender's embedded modules before importing bmesh.

import bmesh  # isort: skip
from mathutils.bvhtree import BVHTree
from timeline import FRAMES, SUBFRAMES

PROJECT = Path(__file__).resolve().parents[1] / "aosen.blend"
QUICK = (16.5, 62, 86, 111, 117, 128, 346, 415, 445, 490.5, 523)
TARGETS = ("耳廓 L", "耳廓 R", "莫比乌斯金环 · 左", "莫比乌斯金环 · 右", "连帽 · 背面")


def surface(obj, graph):
    # Include the shoulder hooks and all parent transforms before comparing.
    posed = obj.evaluated_get(graph)
    mesh = bmesh.new(use_operators=False)
    try:
        mesh.from_mesh(posed.data)
        if not mesh.faces:
            raise ValueError(f"缺少网格面　{obj.name}")
        mesh.transform(posed.matrix_world)
        return BVHTree.FromBMesh(mesh)
    finally:
        mesh.free()


def check(project, frames):
    if not bpy.app.background:
        raise RuntimeError("请在独立的后台进程中检查工程")
    bpy.ops.wm.open_mainfile(filepath=str(project), load_ui=False, use_scripts=False)
    scene = bpy.data.scenes["01 · 冬天的奥森"]
    bpy.context.window.scene = scene
    mother = bpy.data.collections["01 • 妈妈"].all_objects
    targets = [mother[name] for name in TARGETS]
    hair = [obj for obj in mother if "发型" in obj]
    for prefix in ("发冠", "后发 · ", "长发 · 左", "长发 · 右"):
        if not any(obj.name.startswith(prefix) for obj in hair):
            raise ValueError(f"妈妈的头发缺少{prefix}")

    halves = sum(f != int(f) for f in frames)
    print(
        f"{len(frames) - halves} 个整帧，{halves} 个半帧，{len(hair)} 块头发",
        flush=True,
    )
    hits = Counter()
    for f in frames:
        scene.frame_set(int(f), subframe=f - int(f))
        graph = bpy.context.evaluated_depsgraph_get()
        fixed = {obj.name: surface(obj, graph) for obj in targets}
        for strand in hair:
            mesh = surface(strand, graph)
            for name, other in fixed.items():
                if mesh.overlap(other):
                    if hits[name] < 5:
                        print(f"第 {f:g} 帧　{strand.name} 与 {name} 相交")
                    hits[name] += 1
    for name in TARGETS:
        print(f"{name}　{hits[name]} 次相交")
    if hits:
        raise SystemExit("检测到穿模。每个部位最多列出前五处，请检查对应姿势。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--frames", nargs="+", type=float, default=QUICK)
    mode.add_argument("--all", action="store_true")
    args = parser.parse_args()
    rendered = set(range(1, FRAMES + 1)) | {f + 0.5 for f in SUBFRAMES}
    frames = rendered if args.all else set(args.frames)
    if not frames <= rendered:
        parser.error(f"存在未渲染的帧号　{sorted(frames - rendered)}")
    check(args.project.resolve(), sorted(frames))


if __name__ == "__main__":
    main()
