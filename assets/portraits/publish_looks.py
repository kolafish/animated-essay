"""Render the square avatar from the approved wardrobe and sync the character PNGs."""

import argparse
from pathlib import Path

import bpy
import studio
import wardrobe


def portrait(folder, metal):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "wardrobe.blend"))
    scene = bpy.context.scene
    for group in scene.collection.children:
        if group.asset_data:
            group.hide_render = not group.name.startswith("00")
            if not group.hide_render:
                group.objects[0].location.x = 0
    bpy.data.objects["暖灰背景"].hide_render = True
    scene.render.film_transparent = True
    scene.render.use_stamp_filename = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.camera.location = (-0.005, -2.49, 1.393)
    studio.direction(scene.camera, (-0.005, 0, 1.393))
    scene.camera.data.ortho_scale = 0.654
    scene.render.resolution_x = scene.render.resolution_y = 1254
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
    scene.render.filepath = str(folder / "renders" / "mother-front.png")
    bpy.ops.render.render(write_still=True)


def sync(folder):
    paths = {
        "mother-front.png": "mother-front.png",
        "mother.png": "00-grey-sweatshirt.png",
    }
    for name in wardrobe.NAMES[1:]:
        paths[f"mother-outfits/{name}.png"] = name + ".png"
    checked = []
    for relative, name in paths.items():
        src = folder / "renders" / name
        dest = studio.CHARACTERS / relative
        raw = studio.REF / relative
        assert raw.is_file() and raw.read_bytes() != src.read_bytes(), name
        image = bpy.data.images.load(str(src), check_existing=False)
        size = (1254, 1254) if relative == "mother-front.png" else (1024, 1536)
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
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.sync:
        sync(root)
    else:
        portrait(root, args.metal)
