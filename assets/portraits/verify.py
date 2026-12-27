"""Reopen the master and verify packed artwork, topology and animation controls."""

import sys
from pathlib import Path

import bpy

import bmesh  # isort: skip
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import face_rig

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
# Eyelids are overlapping sheets. Strokes have two ends. The shell has two
# eye openings. Every boundary must be a closed loop without loose edges.
RIMS = {"黏土 · 脸壳": 2, "上眼皮": 1, "下眼皮": 1, "眉 · 弧线": 2, "睫缘": 2}


def verify_mesh(obj):
    me = obj.data
    tag = obj.get("组件")
    assert me.materials[0], obj.name
    if "发型" in obj:
        assert not me.uv_layers and not me.attributes.get("Pigment")
        assert not any(
            n.type in {"TEX_IMAGE", "TEX_NOISE", "BUMP"}
            for n in obj.active_material.node_tree.nodes
        )
    elif not tag:
        assert me.uv_layers.get("Cut"), obj.name
    xyz = np.empty(len(me.vertices) * 3, dtype="f")
    me.vertices.foreach_get("co", xyz)
    assert np.isfinite(xyz).all(), obj.name
    bm = bmesh.new()
    bm.from_mesh(me)
    boundary = [e for e in bm.edges if not e.is_manifold]
    assert all(e.is_boundary for e in boundary), obj.name
    neighbors = {}
    for edge in boundary:
        a, b = edge.verts
        neighbors.setdefault(a, set()).add(b)
        neighbors.setdefault(b, set()).add(a)
    assert all(len(n) == 2 for n in neighbors.values()), obj.name
    loops = 0
    while neighbors:
        loops += 1
        todo = [next(iter(neighbors))]
        while todo:
            todo.extend(neighbors.pop(todo.pop(), ()))
    assert loops == RIMS.get(tag, 0), (obj.name, loops)
    bm.free()


def verify_sources(paths):
    sources = {i.name: i for i in bpy.data.images if i.source == "FILE"}
    assert set(sources) == {p.name for p in paths}, list(sources)
    for path in paths:
        im = sources[path.name]
        assert im.filepath.startswith("//")
        assert Path(bpy.path.abspath(im.filepath)).resolve() == path
        assert all(p.filepath == im.filepath for p in im.packed_files)
        assert im.packed_file and im.packed_file.data == path.read_bytes(), path
        assert im.users > 0
    print("Packed images match source:", sorted(sources))


def verify_face(asset, mom=True):
    (head,) = [o for o in asset.all_objects if "黏土脸版本" in o]
    assert head["角色"] == ("mom" if mom else "boy")
    assert all(abs(s - (1 if mom else face_rig.BOY_SCALE)) < 1e-5 for s in head.scale)
    assert not any(o.name.startswith(("Portrait", "Cornea")) for o in asset.all_objects)
    hair = [obj for obj in asset.all_objects if "发型" in obj]
    assert any(obj.name.startswith("发冠") for obj in hair)
    assert all(obj.parent.parent == head for obj in hair)
    rings = [obj for obj in head.children if obj.name.startswith("莫比乌斯金环")]
    if mom:
        assert len(rings) == 2 and {obj.location.x > 0 for obj in rings} == {
            True,
            False,
        }
        for ring in rings:
            assert ring["扭转角度"] == 540 and 14 <= ring["外径 mm"] <= 15
            assert 0.014 <= ring.dimensions.z <= 0.015
            ear = next(
                o
                for o in head.children
                if o.name.startswith("耳廓") and o.location.x * ring.location.x > 0
            )
            lobe = ear.location.z - ear.dimensions.z / 2
            exposed = 0.5 + (lobe - ring.location.z) / ring.dimensions.z
            assert 0.27 <= exposed <= 0.39, (ring.name, exposed)
            assert (
                ring.visible_camera and not ring.hide_render and not ring.animation_data
            )
        assert sum(obj.name.startswith("长发 · ") for obj in hair) in (6, 7, 8)
        assert any(obj.name.startswith("额梢 · 垂弧") for obj in hair)
        assert face_rig.mouth_index(0, smile=-0.5, mom=True) == 0
        assert face_rig.mouth_index(0, press=0.6, mom=True) == 2
    else:
        assert not rings
        assert sum(obj.name.startswith("呆毛") for obj in hair) == 2
        assert any(obj.name.startswith("发冠 · 短层") for obj in hair)
        assert face_rig.mouth_index(0, smile=-0.5) == 2
    rig = face_rig.Face(head)
    shell = rig.shell
    detail, count = ("浅雀斑", 17) if mom else ("眉梢上方浅印", 1)
    assert shell[detail] == count
    pigment = next(
        n
        for n in shell.active_material.node_tree.nodes
        if n.type == "MIX_RGB" and n.label == detail
    )
    assert pigment.outputs[0].is_linked
    if not mom:
        # A single soft spot in the open space above his right brow.
        mask = pigment.inputs[0].links[0].from_node
        falloff = mask.inputs[1].links[0].from_node
        assert (
            falloff.type == "MAP_RANGE" and 0 < falloff.inputs[3].default_value < 0.30
        )
        dist = falloff.inputs[0].links[0].from_node
        x, _, z = dist.inputs[1].default_value
        assert -70 < x < -45 and 72 < z < 92
    assert shell.data.shape_keys is None and shell.data.uv_layers.get("嘴型图集")
    assert shell["口型"] == int(mom) and shell.data.color_attributes.get("色彩")
    parts = [o for o in head.children if "组件" in o]
    assert len(parts) == 11
    for part in parts:
        assert not part.animation_data
        keys = part.data.shape_keys
        if keys:
            assert not keys.animation_data and part.data.users == 1
        nodes = part.active_material.node_tree.nodes
        maps = [n.image.name for n in nodes if n.type == "TEX_IMAGE"]
        assert maps == (["mouths.png"] if part == shell else []), part.name
    return rig


def verify_winter_fit(actor):
    """Check the real surfaces, including the side hidden from the pair camera."""
    meshes = [o for o in actor.all_objects if o.type == "MESH"]
    if actor.name == "01 • 妈妈":
        deps = bpy.context.evaluated_depsgraph_get()

        def surface(obj):
            obj = obj.evaluated_get(deps)
            return BVHTree.FromPolygons(
                [obj.matrix_world @ v.co for v in obj.data.vertices],
                [p.vertices[:] for p in obj.data.polygons],
            )

        clearance = {
            o.name: surface(o)
            for o in meshes
            if o.name.startswith(("耳廓", "莫比乌斯金环", "连帽 · 背面"))
        }
        assert len(clearance) == 5
        for obj in meshes:
            if "发型" in obj:
                strand = surface(obj)
                for name, other in clearance.items():
                    assert not strand.overlap(other), (obj.name, name)
    else:
        fleece = [o for o in meshes if o.name.startswith("摇粒绒")]
        assert len(fleece) == 2
        assert all(o.active_material.name.endswith("plain • f0a43b") for o in fleece)
        (lining,) = [o for o in meshes if o.name.startswith("帽内里")]
        assert lining.active_material.name.endswith("plain • 30354e")


def verify_actor(actor):
    assert actor.asset_data and len(actor.children) == 4, actor.name
    rig = verify_face(actor, actor.name == "01 • 妈妈")
    verify_winter_fit(actor)
    meshes = [o for o in actor.all_objects if o.type == "MESH"]
    for obj in meshes:
        verify_mesh(obj)
    heights = [
        (obj.matrix_world @ Vector(p)).z for obj in meshes for p in obj.bound_box
    ]
    assert abs(min(heights)) < 0.001
    assert abs(max(heights) - actor.objects[0]["身高参考 m"]) < 0.001
    print(actor.name, len(meshes), "meshes, height", round(max(heights), 4))
    return rig


def verify_stance(rig):
    """Release the pose once, with no shift in the shot or change to the face."""
    head = rig.shell.parent
    root = head.parent
    coat = next(o for o in root.children if o.name.startswith("C ·"))
    pants = next(o for o in root.children if o.name.startswith("D ·"))
    origin = root.matrix_world.copy()
    location = tuple(root["定妆头位"])
    gaze = [tuple(eye.rotation_euler) for _, eye, _ in rig.eyes]
    assert any(head.rotation_euler) and any(coat.rotation_euler)
    holds = [o for o in head.children_recursive if "发尾随肩" in o.modifiers]
    assert bool(holds) == (rig.role == "mom")
    assert all(o.modifiers["发尾随肩"].object == coat for o in holds)
    reference = {}
    for item in pants.children:
        if item.type != "MESH":
            continue
        mesh = item.data
        attr = mesh.attributes[face_rig.REST_ATTRIBUTE]
        reference[mesh] = np.empty(len(mesh.vertices) * 3, dtype="f")
        attr.data.foreach_get("vector", reference[mesh])
    assert reference and face_rig.rest_pose(head)
    assert not face_rig.rest_pose(head)
    assert root.matrix_world == origin and tuple(head.location) == location
    assert not any(head.rotation_euler) and not any(coat.rotation_euler)
    assert not any(coat.location)
    assert gaze == [tuple(eye.rotation_euler) for _, eye, _ in rig.eyes]
    for o in holds:
        assert "发尾随肩" not in o.modifiers and "落在衣领上" not in o.vertex_groups
    for mesh, original in reference.items():
        assert face_rig.REST_ATTRIBUTE not in mesh.attributes
        actual = np.empty_like(original)
        mesh.vertices.foreach_get("co", actual)
        assert np.array_equal(actual, original), mesh.name
    print(rig.role, "standing pose released, all lower-body vertices restored")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "winter-pair.blend"))
    s = bpy.context.scene
    bpy.context.view_layer.update()
    assert s.camera.name == "pair"
    assert (s.render.resolution_x, s.render.resolution_y) == (1456, 1720)
    assert [o.name for o in s.objects if o.type == "CAMERA"] == ["pair"]
    verify_sources(
        [
            TEX / "mouths.png",
            TEX / "mother-outfits/04-white-parka.png",
            ROOT.parent / "characters/son-outfits/01-navy-parka.png",
        ]
    )
    rigs = [
        verify_actor(s.collection.children[n]) for n in ("01 • 妈妈", "02 • 小孩哥")
    ]
    if "--render" in sys.argv:
        (ROOT / "work").mkdir(exist_ok=True)
        s.render.resolution_percentage = 25
        s.cycles.samples = 2
        s.render.use_stamp_filename = False
        s.render.filepath = str(ROOT / "work/reopened.png")
        bpy.ops.render.render(write_still=True)
    # Exercise both roles in memory without writing story keys into the master.
    for rig in rigs:
        verify_stance(rig)
        for i in range(len(face_rig.MOUTHS)):
            rig.pose(i + 1, mouth=i, blink=i / 7, x=i / 7, brow=i / 7)
    for i in range(len(face_rig.MOUTHS)):
        s.frame_set(i + 1)
        for rig in rigs:
            assert all(abs(sum(k.value for k in part) - 1) < 1e-5 for part in rig.lids)
        s.frame_set(i + 1, subframe=0.5)
        for rig in rigs:
            assert rig.shell["口型"] == i

            if i == 7:
                assert all(part[0].value > 0.99 for part in rig.lids)
    print("All eight mouth holds and closure verified")
    tracks = {"mom": [0.0] * 8 + [0.8, 0.0, 0.0], "boy": [0.0] * 9 + [0.6, 0.0]}
    for frame, expected in enumerate(((5, 0), (0, 4), (2, 0)), start=9):
        for rig in rigs:
            rig.pose_from_audio(frame, tracks, press=0.6 if frame == 11 else 0)
        s.frame_set(frame, subframe=0.5)
        assert tuple(rig.shell["口型"] for rig in rigs) == expected
    print("Separate speech channels and lip press verified")


if __name__ == "__main__":
    main()
