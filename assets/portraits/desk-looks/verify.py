"""Load each seated portrait on its own and exercise the shared face controls."""

import struct
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from assets.portraits import face_rig

LOOKS = (
    ("mother-knit", "妈妈 · 奶茶色假两件", "mother-knit", None),
    ("boy-sweaters", "01 · 小孩哥 · 深蓝群像卫衣", "boy-navy", "chest-navy.png"),
    ("boy-sweaters", "02 · 小孩哥 · 绿色字母卫衣", "boy-green", "chest-green.png"),
)


def check(library, name, preview, print_file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    png = (HERE / f"{preview}.png").read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack(">IIBB", png[16:26]) == (900, 1050, 8, 6)
    with bpy.data.libraries.load(str(HERE / f"{library}.blend")) as (src, dst):
        assert set(src.collections) == {c for f, c, _, _ in LOOKS if f == library}
        assert not (src.scenes or src.sounds or src.texts or src.actions)
        dst.collections = [name]
    (group,) = dst.collections
    assert group.asset_data and group.name == name
    bpy.context.scene.collection.children.link(group)
    assert len([o for o in group.all_objects if not o.parent]) == 1
    assert not any(lib.users_id for lib in bpy.data.libraries)
    expected = {"mouths.png"}
    if print_file:
        expected.add(print_file)
    assert set(bpy.data.images.keys()) == expected
    for image in bpy.data.images:
        assert image.packed_file and image.packed_file.size
        assert all(p.filepath.startswith("//") for p in image.packed_files)
    atlas = HERE.parent / "textures/mouths.png"
    assert bpy.data.images["mouths.png"].packed_file.data == atlas.read_bytes()
    face = face_rig.Face(face_rig.head_for(group))
    assert face.role == ("boy" if print_file else "mom") and len(face.eyes) == 2
    for i in range(8):
        face.pose(mouth=i, x=i / 8 - 0.5, brow=i / 8, blink=i % 2)
        bpy.context.view_layer.update()
        assert face.shell["口型"] == i
    print(f"通过　{name}　{len(group.all_objects)} 个物体")


if __name__ == "__main__":
    for look in LOOKS:
        check(*look)
