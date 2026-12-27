"""Photograph the approved cast and publish transparent character PNGs."""

import argparse
from pathlib import Path

import bpy

import studio
import wardrobe


def cutout_scene(model, prefix, metal):
    bpy.ops.wm.open_mainfile(filepath=str(model))
    scene = bpy.context.scene
    for group in scene.collection.children:
        if group.asset_data:
            group.hide_render = not group.name.startswith(prefix)
            if not group.hide_render:
                group.objects[0].location.x = 0
    bpy.data.objects["暖灰背景"].hide_render = True
    scene.render.film_transparent = True
    scene.render.use_stamp_filename = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    if metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        for device in devices:
            device.use = device.type == "METAL"
        if any(device.use for device in devices):
            scene.cycles.device = "GPU"
    scene.cycles.samples = 10
    return scene


def shoot(scene, path, x, z, span, size):
    scene.camera.location = (x, -2.49, z)
    studio.direction(scene.camera, (x, 0, z))
    scene.camera.data.ortho_scale = span
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def portrait(folder, metal):
    scene = cutout_scene(folder / "wardrobe.blend", "00", metal)
    shoot(
        scene, folder / "renders/mother-front.png", -0.005, 1.393, 0.654, (1254, 1254)
    )


def boy(folder, metal):
    scene = cutout_scene(studio.MODEL, "02", metal)
    shoot(scene, folder / "renders/son-front.png", 0.012, 1.17, 0.68, (1254, 1254))
    shoot(scene, folder / "renders/son-winter.png", 0, 0.744, 1.574, (1024, 1536))


def sync(folder):
    paths = {
        "mother-front.png": "mother-front.png",
        "mother.png": "00-grey-sweatshirt.png",
        "son-front.png": "son-front.png",
        "son-winter.png": "son-winter.png",
    }
    for name in wardrobe.NAMES[1:]:
        paths[f"mother-outfits/{name}.png"] = name + ".png"
    checked = []
    for relative, name in paths.items():
        src = folder / "renders" / name
        dest = studio.CHARACTERS / relative
        if relative.startswith("mother"):
            raw = studio.REF / relative
            assert raw.is_file() and raw.read_bytes() != src.read_bytes(), name
        image = bpy.data.images.load(str(src), check_existing=False)
        size = (1254, 1254) if relative.endswith("-front.png") else (1024, 1536)
        assert tuple(image.size) == size and image.depth == 32, name
        bpy.data.images.remove(image)
        checked.append((src, dest))
    for src, dest in checked:
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(src.read_bytes())
        tmp.replace(dest)
        print(dest.name, "published")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--sync", action="store_true")
    parser.add_argument("--boy", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.sync:
        sync(root)
    elif args.boy:
        boy(root, args.metal)
    else:
        portrait(root, args.metal)
