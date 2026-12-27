"""Stage the series cast on the park track. Run in a fresh bpy process."""

import argparse
import re
import sys
from math import atan, cos, sin
from pathlib import Path

CAST = ("mom", "boy")


def paths(folder):
    folder = Path(folder).expanduser()
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("请使用实际的单集目录")
    episode = folder.resolve()
    match = re.fullmatch(r"([0-9]{2,})-[a-z0-9]+(?:-[a-z0-9]+)*", episode.name)
    if episode.parent.name != "episodes" or not match or int(match[1]) < 2:
        raise ValueError("请指定新集目录，例如 episodes/02-weekend")
    assets = episode.parents[1] / "assets"
    people = assets / "portraits/winter-pair.blend"
    park = assets / "scenes/aosen-winter/aosen-winter.blend"
    for path in (people, park):
        if not path.is_file():
            raise FileNotFoundError(path)
    cache = episode / "cache"
    if cache.is_symlink():
        raise ValueError("缓存目录不能是符号链接")
    for out in (cache / "staging.blend", cache / "staging.png"):
        if out.is_symlink() or (out.exists() and out.stat().st_nlink > 1):
            raise ValueError(f"拒绝覆盖链接文件 {out}")
    return people, park, cache


def stage(people, park, roles, samples, look=4):
    import bpy
    from mathutils import Vector

    if not bpy.app.background:
        raise RuntimeError("请在独立 bpy 进程或 Blender 后台运行")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "冬天的奥森 · 静态走位"
    scene.frame_end = 1
    # Append the wide park only. The master collection also contains a
    # choreographed flock, and the landscape has a separate macro grass set.
    with bpy.data.libraries.load(str(park), link=False) as (_, dst):
        dst.collections = ["奥森 · Winter park", "镜头与冬阳"]
        dst.worlds = ["北京 · 晴"]
    landscape, lights = dst.collections
    scene.world = dst.worlds[0]
    for child in list(landscape.children):
        landscape.children.unlink(child)
    for collection in (landscape, lights):
        scene.collection.children.link(collection)
        for obj in list(collection.objects):
            if obj.name in {"乌鸦 · 冬日栖枝", "草丛觅食", "栖枝特写"}:
                collection.objects.unlink(obj)
                continue
            obj.animation_data_clear()
            obj.hide_render = obj.hide_viewport = False
    sun = lights.objects["冬阳"].data
    sun.animation_data_clear()
    sun.angle = 0.14
    scene.camera = cam = lights.objects["跑道全景"]

    # park.track(y) and its tangent. The portraits face local -Y, feet at Z=0.
    y = -2.2
    center = Vector((1.5 * sin(0.22 * y), y, 0.002))
    yaw = -atan(0.33 * cos(0.22 * y))
    across = Vector((cos(yaw), sin(yaw), 0))
    forward = Vector((sin(yaw), -cos(yaw), 0))
    sys.path.insert(0, str(people.parents[2]))
    from assets.portraits import face_rig

    actors = face_rig.append_cast(roles, look=look)
    for role, collection in zip(roles, actors):
        face_rig.Face(face_rig.head_for(collection))
        root = next(o for o in collection.objects if o.parent is None)
        side = (-1 if role == "mom" else 1) if len(roles) == 2 else 0
        # Each wardrobe root already compensates for the height of its shoes.
        root.location = (
            center + across * (0.44 * side) + Vector((0, 0, root.location.z))
        )
        root.rotation_euler.z = yaw - 0.15 * side

    height = max(c.objects[0]["身高参考 m"] for c in actors)
    aim = center + Vector((0, 0, 0.51 * height))
    cam.data.lens = 52
    cam.location = (
        aim
        + across * (0.62 if len(roles) == 2 else -0.35)
        + forward * (3.1 * height)
        + Vector((0, 0, 0.25))
    )
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.view_settings.view_transform = "Standard"
    render = scene.render
    render.engine = "CYCLES"
    render.resolution_x, render.resolution_y = 960, 540
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"
    render.filepath = "//staging.png"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_overlays = False
    bpy.data.orphans_purge(do_recursive=True)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", help="episodes/02-weekend")
    parser.add_argument("--cast", choices=["pair", *CAST], default="pair")
    parser.add_argument(
        "--look", type=int, choices=range(5), default=4, help="妈妈穿搭编号，默认冬装 4"
    )
    parser.add_argument("--samples", type=int, default=2)
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    args = parser.parse_args(argv)
    if args.samples < 1:
        parser.error("采样数至少为 1")
    people, park, cache = paths(args.episode)
    roles = tuple(CAST) if args.cast == "pair" else (args.cast,)
    scene = stage(people, park, roles, args.samples, args.look)
    import bpy

    cache.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(cache / "staging.blend"), compress=True, relative_remap=False
    )
    scene.render.filepath = str(cache / "staging.png")
    bpy.ops.render.render(write_still=True)
    print(cache / "staging.blend", cache / "staging.png", sep="\n")


if __name__ == "__main__":
    main()
