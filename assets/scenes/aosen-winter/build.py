"""Build a standalone three-camera park from the original episode geometry."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "episodes" / "01-walk" / "source"))

import birds
import feeding
import film
import park
from studio import link
from timeline import CROW_FRAMES, FPS, FRAMES

ASSET = "冬天的奥森"
WIDE = ((-1.2, -35.5, 1.6), (-0.5, -24, 2.47), 21)


def activate(scene, name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    layer = bpy.context.view_layer
    layer.active_layer_collection = layer.layer_collection.children[name]
    return group


def camera(name, shot, macro=False):
    eye, aim, lens = shot
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36
    data.clip_start = 0.02
    data.clip_end = 200
    obj = link(name, data, eye)
    line = Vector(aim) - Vector(eye)
    obj.rotation_euler = line.to_track_quat("-Z", "Y").to_euler()
    if macro:
        data.dof.use_dof = True
        data.dof.focus_distance = line.length - 0.027
        data.dof.aperture_fstop = 6
        data.dof.aperture_blades = 8
    return obj


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = ASSET
    scene.frame_start, scene.frame_end = 1, FRAMES
    r = scene.render
    r.engine = "CYCLES"
    r.fps = FPS
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1600, 900, 100
    r.filepath = "//work/park-"
    r.use_stamp_filename = False
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 0
    scene.cycles.use_light_tree = False
    scene.view_settings.view_transform = "Standard"

    landscape = park.build()
    flock = activate(scene, "林间的鸟")
    birds.build(FPS)
    activate(scene, "镜头与冬阳")
    film.lighting(scene)
    park_set = bpy.data.collections.new(ASSET)
    scene.collection.children.link(park_set)
    for group in (landscape, flock):
        park_set.children.link(group)
        scene.collection.children.unlink(group)
    park_set.asset_mark()
    park_set.asset_data.description = (
        "冬日公园、红色跑道与四种鸟类，含取食、起飞和鸣叫动作。"
    )
    scene.world.asset_mark()
    wide = camera("跑道全景", WIDE)
    grass = camera("草丛觅食", film.view(0))
    film.forage_focus(grass.data)
    sunlight = bpy.data.lights["低角度冬阳"]
    for frame, radius in ((1, 0.095), (15, 0.095), (16, 0.0)):
        sunlight.angle = radius
        sunlight.keyframe_insert(data_path="angle", frame=frame)
    crow = camera("栖枝特写", film.view((CROW_FRAMES.start - 1) / FPS), True)
    scene.camera = wide
    for f, cam in (
        (1, grass),
        (16, wide),
        (CROW_FRAMES.start, crow),
        (CROW_FRAMES.stop, wide),
    ):
        marker = scene.timeline_markers.new(cam.name, frame=f)
        marker.camera = cam
    scene.frame_set(31)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    # Blender persists unused bytes beyond the null terminator.
                    space.params.directory = b"/" * max(64, len(space.params.directory))
                    space.params.directory = b"//"
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
    return scene


def verify():
    scene = bpy.context.scene
    assert scene.collection.children[ASSET].asset_data
    assert not bpy.data.libraries and not bpy.data.sounds
    assert not any(im.source == "FILE" for im in bpy.data.images)
    assert len(bpy.data.cameras) == 3
    feeding.verify(scene)
    perch = bpy.data.objects["乌鸦 · 冬日栖枝"]
    for f, cam in (
        (1, "草丛觅食"),
        (16, "跑道全景"),
        (360, "跑道全景"),
        (361, "栖枝特写"),
        (379, "栖枝特写"),
        (380, "跑道全景"),
    ):
        scene.frame_set(f)
        assert scene.camera.name == cam, (f, scene.camera.name)
        assert perch.hide_render == (f not in CROW_FRAMES)
    scene.frame_set(31)
    print("Verified", len(scene.objects), "objects and three cameras")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preview", action="store_true", help="Also render preview.jpg"
    )
    parser.add_argument(
        "--check", action="store_true", help="Only verify the saved file"
    )
    args = parser.parse_args()
    model = HERE / "aosen-winter.blend"
    if not args.check:
        build()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(model), compress=True, copy=True, relative_remap=False
        )
    bpy.ops.wm.open_mainfile(filepath=str(model))
    verify()
    if args.preview:
        r = bpy.context.scene.render
        r.image_settings.file_format = "JPEG"
        r.image_settings.quality = 96
        r.filepath = str(HERE / "preview.jpg")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
