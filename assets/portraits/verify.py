"""Check the saved character assets in a fresh Blender session."""

import sys
from pathlib import Path

import bpy

import bmesh  # isort: skip
import numpy as np

ROOT = Path(__file__).resolve().parent
REF = ROOT.parent / "characters"
PLATES = (
    "mother-front.png",
    "mother-outfits/04-white-parka.png",
    "son.png",
    "son-outfits/01-navy-parka.png",
)


def verify_actor(actor):
    assert actor.asset_data and len(actor.children) == 4, actor.name
    meshes = [o for o in actor.all_objects if o.type == "MESH"]
    nvert, nface, open_edges = 0, 0, 0
    zlo, zhi = 2.0, 0.0
    for obj in meshes:
        me = obj.data
        assert me.uv_layers.get("Cut") and me.materials[0], obj.name
        if obj.name.startswith(("Portrait", "Cornea")):
            assert me.uv_layers.get("Likeness") and me.attributes.get("Identity")
            if actor.name == "01 • 妈妈":
                if obj.name.startswith("Portrait"):
                    assert me.color_attributes.get("Complexion")
                    # Both lips meet along one row of vertices. Their UVs
                    # must skip over the teeth in the original open smile.
                    uv = np.empty(len(me.loops) * 2, dtype="f")
                    me.uv_layers["Likeness"].uv.foreach_get("vector", uv)
                    ids = np.empty(len(me.loops), dtype="i")
                    me.loops.foreach_get("vertex_index", ids)
                    lo = np.ones(len(me.vertices))
                    hi = np.zeros(len(me.vertices))
                    np.minimum.at(lo, ids, uv[1::2])
                    np.maximum.at(hi, ids, uv[1::2])
                    assert np.count_nonzero((hi - lo) * 1254 > 10) > 25
                else:
                    assert me.color_attributes.get("Catchlight")
        positions = np.empty(len(me.vertices) * 3, dtype="f")
        me.vertices.foreach_get("co", positions)
        assert np.isfinite(positions).all(), obj.name
        zlo = min(zlo, float(np.min(positions[2::3])) + obj.matrix_world.translation.z)
        zhi = max(zhi, float(np.max(positions[2::3])) + obj.matrix_world.translation.z)
        nvert += len(me.vertices)
        nface += len(me.polygons)
        bm = bmesh.new()
        bm.from_mesh(me)
        edges = sum(not edge.is_manifold for edge in bm.edges)
        if edges:
            print("Non-manifold edges", obj.name, edges)
        open_edges += edges
        bm.free()
    print(
        actor.name,
        len(meshes),
        "meshes,",
        nvert,
        "vertices,",
        nface,
        "faces,",
        open_edges,
        "non-manifold edges, elevation",
        round(zlo, 4),
        "to",
        round(zhi, 4),
    )
    assert open_edges == 0 and abs(zlo) < 0.001
    assert abs(zhi - actor.objects[0]["身高参考 m"]) < 0.01


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "winter-pair.blend"))
    s = bpy.context.scene
    bpy.context.view_layer.update()
    assert s.camera.name == "pair"
    assert [o.name for o in s.objects if o.type == "CAMERA"] == ["pair"]
    sources = {i.name: i for i in bpy.data.images if i.source == "FILE"}
    assert set(sources) == {Path(p).name for p in PLATES}, list(sources)
    for path in PLATES:
        im = sources[Path(path).name]
        base = ROOT / "textures" if path.startswith("mother") else REF
        assert im.filepath.startswith("//")
        assert Path(bpy.path.abspath(im.filepath)).resolve() == base / path
        assert all(p.filepath == im.filepath for p in im.packed_files)
        assert im.packed_file and im.packed_file.data == (base / path).read_bytes(), (
            path
        )
        assert im.users > 0
        print(im.name, im.packed_file.size, "bytes, matches source")
    for name in ("01 • 妈妈", "02 • 小孩哥"):
        verify_actor(s.collection.children[name])
    if "--render" in sys.argv:
        (ROOT / "work").mkdir(exist_ok=True)
        s.render.resolution_percentage = 25
        s.cycles.samples = 2
        s.render.use_stamp_filename = False
        s.render.filepath = str(ROOT / "work" / "reopened.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
