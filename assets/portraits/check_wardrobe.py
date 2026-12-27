"""Verify the saved five wardrobe assets and their shared face and hair."""

from pathlib import Path

import bpy

import bmesh  # isort: skip
import numpy as np
import wardrobe as w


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
            result[me.name] = (
                data(me.vertices, "co", 3),
                tuple(data(uv.uv, "vector", 2) for uv in me.uv_layers),
                tuple(data(c.data, "color", 4) for c in me.color_attributes),
                tuple(m.name for m in me.materials),
            )
    assert result
    return result


def main():
    root = Path(__file__).parent
    bpy.ops.wm.open_mainfile(filepath=str(w.studio.MODEL))
    reference = identity(bpy.context.scene.collection.children["01 • 妈妈"])
    bpy.ops.wm.open_mainfile(filepath=str(root / "wardrobe.blend"))
    bpy.context.view_layer.update()
    actors = [g for g in bpy.context.scene.collection.children if g.asset_data]
    assert len(actors) == 5
    for asset in actors:
        assert identity(asset) == reference, asset.name
        print(
            asset.name,
            len(asset.all_objects),
            "objects, matches approved mesh, UVs and colors",
        )
    for name in reference:
        assert bpy.data.meshes[name].users == 5, name
    source = {im.name: im for im in bpy.data.images if im.source == "FILE"}
    originals = [w.studio.REF / name for name in ("mother-front.png", "mother.png")] + [
        w.studio.REF / "mother-outfits" / (n + ".png") for n in w.NAMES[1:]
    ]
    for path in originals:
        im = source[path.name]
        assert im.filepath.startswith("//")
        assert Path(bpy.path.abspath(im.filepath)).resolve() == path
        assert all(p.filepath == im.filepath for p in im.packed_files)
        assert im.packed_file and im.packed_file.data == path.read_bytes(), path
        print(im.name, "packed")
    visited = set()
    for asset in actors:
        for obj in asset.all_objects:
            if obj.type != "MESH" or obj.data in visited:
                continue
            me = obj.data
            visited.add(me)
            assert me.materials[0] and me.uv_layers.get("Cut")
            bm = bmesh.new()
            bm.from_mesh(me)
            assert all(e.is_manifold for e in bm.edges), me.name
            bm.free()
    print(len(visited), "unique manifold meshes")
    lineup = bpy.data.images.load(
        str(root / "renders" / "wardrobe.png"), check_existing=False
    )
    assert tuple(lineup.size) == (round(1536 * 2.28), 1536)
    print("lineup", *lineup.size)
    bpy.data.images.remove(lineup)
    for index, name in enumerate(w.NAMES):
        image = root / "renders" / (name + ".png")
        if not image.is_file():
            relative = f"mother-outfits/{name}.png" if index else "mother.png"
            image = w.studio.CHARACTERS / relative
        im = bpy.data.images.load(str(image), check_existing=False)
        assert tuple(im.size) == (1024, 1536), name
        values = np.empty(len(im.pixels), dtype="f")
        im.pixels.foreach_get(values)
        a = values[3::4].reshape(1536, 1024)
        assert np.all(a[:, [0, -1]] == 0) and np.all(a[[0, -1], :] == 0)
        assert np.count_nonzero(a > 0.5) > 380000
        print(name, int(np.count_nonzero(a > 0.5)), "opaque pixels, clear margins")
        bpy.data.images.remove(im)


if __name__ == "__main__":
    main()
