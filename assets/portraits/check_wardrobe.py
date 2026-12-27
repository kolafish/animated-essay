"""Verify the saved five wardrobe assets and their shared face and hair."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import wardrobe as w
from verify import verify_face, verify_mesh, verify_sources


def data(layer, key, n):
    array = np.empty(n * len(layer), dtype="f")
    layer.foreach_get(key, array)
    return array.tobytes()


def identity(asset):
    result = {}
    for group in asset.children:
        if not group.name.startswith(("A ·", "B ·")):
            continue
        for ob in group.objects:
            if ob.type != "MESH":
                continue
            me = ob.data
            # Brow and eyelid meshes have independent Key blocks and names.
            key = (ob["组件"], ob["侧"]) if "组件" in ob else me.name
            offsets = (
                ()
                if me.shape_keys is None
                else tuple(
                    (k.name, data(k.data, "co", 3)) for k in me.shape_keys.key_blocks
                )
            )
            assert key not in result
            result[key] = (
                tuple(ob.location),
                tuple(ob.rotation_euler),
                tuple(ob.scale),
                offsets,
                data(me.vertices, "co", 3),
                tuple(data(uv.uv, "vector", 2) for uv in me.uv_layers),
                tuple(data(c.data, "color", 4) for c in me.color_attributes),
                tuple(m.name for m in me.materials),
            )
    assert result
    return result


def expressions(rigs):
    """Render a local acting sheet, leaving the saved wardrobe neutral."""
    from math import radians

    poses = (
        {"mouth": 1, "x": 0.32, "brow": 0.16},
        {"mouth": 6, "wide": 0.18, "brow": 0.87, "x": -0.65},
        {"mouth": 0, "x": 0.94, "z": -0.43, "knit": 0.53, "single": 0.65},
        {"mouth": 2, "blink": 1, "knit": -0.5},
        {"mouth": 7, "x": -0.63, "brow": 0.32, "wide": -0.15},
    )
    for rig, options, turn in zip(rigs, poses, (0, -12, 16, -10, -15)):
        rig.pose(**options)
        rig.shell.parent.rotation_euler.z = radians(turn)
    s = bpy.context.scene
    s.camera.location = (0, -2.49, 1.51)
    w.studio.direction(s.camera, (0, 0, 1.43))
    s.render.resolution_x, s.render.resolution_y = 3200, 512
    s.cycles.samples = 5
    folder = Path(__file__).resolve().parent / "work"
    folder.mkdir(exist_ok=True)
    s.render.filepath = str(folder / "expressions.png")
    bpy.ops.render.render(write_still=True)


def cutout(path, portrait=False):
    im = bpy.data.images.load(str(path), check_existing=False)
    size = (1254, 1254) if portrait else (1024, 1536)
    assert tuple(im.size) == size and im.depth == 32, path
    values = np.empty(len(im.pixels), dtype="f")
    im.pixels.foreach_get(values)
    a = values[3::4].reshape(size[::-1])
    # Blender reads pixels bottom-up. Only the busts extend below the frame.
    assert not a[:, [0, -1]].any() and not a[-1].any(), path
    assert a[0].any() == portrait, path
    opaque = np.count_nonzero(a > 0.5)
    assert opaque > 380000, path
    print(path.name, opaque, "opaque pixels, clear margins")
    bpy.data.images.remove(im)


def main():
    root = Path(__file__).parent
    bpy.ops.wm.open_mainfile(filepath=str(w.studio.MODEL))
    reference = identity(bpy.context.scene.collection.children["01 • 妈妈"])
    bpy.ops.wm.open_mainfile(filepath=str(root / "wardrobe.blend"))
    bpy.context.view_layer.update()
    render = bpy.context.scene.render
    frame_size = render.resolution_x, render.resolution_y
    actors = sorted(
        (g for g in bpy.context.scene.collection.children if g.asset_data),
        key=lambda g: g.name,
    )
    assert len(actors) == 5
    rigs = [verify_face(actor) for actor in actors]
    assert len({rig.shell.data for rig in rigs}) == 1
    for index, asset in enumerate(actors):
        assert identity(asset) == reference, asset.name
        holds = [o.modifiers.get("发尾随肩") for o in asset.all_objects]
        holds = [hold for hold in holds if hold]
        assert bool(holds) == (index == 4), asset.name
        assert all(hold.object.name in asset.all_objects for hold in holds)
        heights = [
            (obj.matrix_world @ Vector(corner)).z
            for obj in asset.all_objects
            if obj.type == "MESH"
            for corner in obj.bound_box
        ]
        assert abs(min(heights)) < 0.001, asset.name
        assert abs(max(heights) - asset.objects[0]["身高参考 m"]) < 0.001, asset.name
        print(
            asset.name,
            len(asset.all_objects),
            "objects, matches approved mesh, UVs and colors",
        )
    for ob in actors[0].all_objects:
        if (
            ob.type == "MESH"
            and ob.parent
            and ob.parent.name.startswith(("A ·", "B ·"))
        ):
            assert ob.data.users == (1 if ob.data.shape_keys else 5), ob.name
    originals = [w.studio.REF / name for name in ("mouths.png", "mother.png")] + [
        w.studio.REF / "mother-outfits" / (n + ".png") for n in w.NAMES[1:]
    ]
    verify_sources(originals)
    visited = set()
    for asset in actors:
        for obj in asset.all_objects:
            if obj.type != "MESH" or obj.data in visited:
                continue
            me = obj.data
            visited.add(me)
            verify_mesh(obj)
    print(len(visited), "unique meshes with expected boundaries")
    # Different expressions in the same shot must not bleed into another look.
    for i, rig in enumerate(rigs):
        rig.pose(mouth=i, blink=i / 4, brow=i / 4, x=(i - 2) * 0.5)
    for i, rig in enumerate(rigs):
        assert rig.shell["口型"] == i
        assert all(abs(part[4 - i].value - 1) < 1e-5 for part in rig.lids)
        assert all(abs(keys[0].value - i / 4) < 1e-5 for _, _, keys in rig.eyes)
    print("Independent mouth, blink and brow poses verified")
    if "--expressions" in sys.argv:
        expressions(rigs)
    lineup = bpy.data.images.load(
        str(root / "renders" / "wardrobe.png"), check_existing=False
    )
    assert tuple(lineup.size) == frame_size == (3502, 1536)
    print("lineup", *lineup.size)
    bpy.data.images.remove(lineup)
    for index, name in enumerate(w.NAMES):
        image = root / "renders" / (name + ".png")
        if not image.is_file():
            relative = f"mother-outfits/{name}.png" if index else "mother.png"
            image = w.studio.CHARACTERS / relative
        cutout(image)
    for name in ("mother-front.png", "son-front.png", "son-winter.png"):
        cutout(w.studio.CHARACTERS / name, portrait=name.endswith("-front.png"))


if __name__ == "__main__":
    main()
