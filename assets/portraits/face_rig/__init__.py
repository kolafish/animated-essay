"""Reusable clay faces. Build once in the master, bind existing components in each story."""

from math import radians

VERSION = 1
MOUTHS = ("放松闭唇", "微笑", "妈妈抿嘴或孩子撇嘴", "微张", "E", "A", "O", "笑开")
BROWS = ("提眉", "压眉", "蹙眉", "迟疑")
LIDS = ("闭合", "睁开 ¼", "睁开 ½", "睁开 ¾", "睁开", "睁大")
LEVELS = (0.0, 0.25, 0.50, 0.75, 1.0, 1.25)
BOY_SCALE = 1.105
GUIDE = (
    "黏土脸 · 在 Cycles 渲染视图中查看。选择「黏土 · 脸壳」的物体自定义属性「口型」，用常量关键帧换图。\n"
    + "　".join(f"{i} {name}" for i, name in enumerate(MOUTHS))
    + "。\n旋转「眼球 · 转动」调整视线，用「眉 · 弧线」的形态键挑眉、蹙眉。"
    "上眼皮、下眼皮和睫缘使用相同的六档形态键。三者同步调整，权重和为 1。\n"
)


def build(mom, head):
    """Author the static, editable face under the existing head pivot."""
    from . import clay, gaze, lids

    if "黏土脸版本" in head:
        raise ValueError("头部已经有黏土脸")
    if not mom:
        head.scale = (BOY_SCALE,) * 3
    h = clay.Head(mom, head)
    ear = clay.material(h.prefix + "耳廓", "F4A386" if mom else "EB9875")
    for obj in head.children:
        if obj.name.startswith("耳廓"):
            obj.active_material = ear
            if not mom:
                obj.location.z = 0.021
    h.shell()
    for eye in gaze.build(h):
        lids.eyebrow(eye)
        lids.eyelids(eye)
    head["黏土脸版本"] = VERSION
    head["角色"] = "mom" if mom else "boy"
    Face(head).pose(mouth=1 if mom else 0)


def mouth_index(opening, rounding=0, smile=0, press=0, *, mom=False):
    """Select one drawing after resolving speech, closures and expression."""
    if opening < 0.15:
        # Only an intentional press pulls in her lips. A neutral listener
        # can lower her smile without holding a tight mouth for a whole line.
        if press > 0.36:
            return 2 if mom else 0
        return 1 if smile > 0.16 else 2 if not mom and smile < -0.23 else 0
    if rounding > 0.53:
        return 6
    if opening < 0.43:
        return 3
    if smile > 0.31:
        return 7
    return 5 if opening > 0.69 else 4


def _weight(key, value, frame):
    key.value = max(0, min(1, value))
    if frame is not None:
        key.keyframe_insert(data_path="value", frame=frame)


class Face:
    """Bind by stable role tags, independent of Blender's numeric name suffixes."""

    def __init__(self, head, subframes=()):
        if head.get("黏土脸版本") != VERSION:
            raise ValueError(
                "请使用新版 winter-pair.blend 或 wardrobe.blend 中的 A · 面部"
            )
        parts = {(o["组件"], o["侧"]): o for o in head.children if "组件" in o}
        self.role = head["角色"]
        self.shell = parts["黏土 · 脸壳", 0]
        self.eyes = []
        self.lids = []
        self.openings = {}
        self.subframes = frozenset(subframes)
        for side in (-1, 1):
            eye = parts["眼球 · 转动", side]
            brows = parts["眉 · 弧线", side].data.shape_keys.key_blocks
            self.eyes.append((side, eye, tuple(brows[k] for k in BROWS)))
            for name in ("上眼皮", "下眼皮", "睫缘"):
                keys = parts[name, side].data.shape_keys.key_blocks
                self.lids.append(tuple(keys[k] for k in LIDS))

    def _expose(self, frame, opening):
        for piece in self.lids:
            for k, level in zip(piece, LEVELS):
                _weight(k, 1 - 4 * abs(opening - level), frame)

    def pose_from_audio(
        self, frame, tracks, *, rounding=0, smile=0, press=0, **expression
    ):
        """Use this actor's channel in the rehearsal mouth.json, starting at frame 1."""
        channel = tracks[self.role]
        if not 1 <= frame <= len(channel):
            raise ValueError(f"{self.role} 的口型曲线范围为第 1 到 {len(channel)} 帧")
        opening = channel[frame - 1]
        if not 0 <= opening <= 1:
            raise ValueError(f"{self.role} 第 {frame} 帧的开口量超出 0–1")
        mouth = mouth_index(opening, rounding, smile, press, mom=self.role == "mom")
        self.pose(frame, mouth=mouth, **expression)

    def pose(
        self,
        frame=None,
        *,
        mouth=0,
        blink=0,
        wide=0,
        brow=0,
        knit=0,
        single=0,
        x=0,
        z=0,
        meet=0,
    ):
        """Omit frame to pose a still. x/z control gaze, blink=1 closes both eyes."""
        if not isinstance(mouth, int) or not 0 <= mouth < len(MOUTHS):
            raise ValueError("口型必须是 0 到 7 的整数")
        for side, eye, keys in self.eyes:
            yaw = eye["初始偏角"] + radians(10.5 + 3.5 * meet) * x
            eye.rotation_euler = (-radians(2.5 + 7.0 * z), 0, yaw)
            if frame is not None:
                eye.keyframe_insert(data_path="rotation_euler", frame=frame)
            lift = brow + side * single
            for k, value in zip(keys, (lift, -lift, knit, -knit)):
                _weight(k, value, frame)

        opening = min(1.25, max(0, (1 - blink) * (1 + wide)))
        if frame is not None:
            # Blend aperture before weights so the three lid pieces stay joined.
            self.openings[frame] = opening
            for a in (frame - 1, frame):
                if (
                    a in self.subframes
                    and a in self.openings
                    and a + 1 in self.openings
                ):
                    self._expose(a + 0.5, (self.openings[a] + self.openings[a + 1]) / 2)
        self._expose(frame, opening)
        face = self.shell
        face["口型"] = mouth
        if frame is None:
            face.update_tag()
        else:
            path = '["口型"]'
            face.keyframe_insert(data_path=path, frame=frame)
            curve = face.animation_data.action.fcurve_ensure_for_datablock(face, path)
            point = curve.keyframe_points[-1]
            if point.co.x != frame:
                point = next(k for k in curve.keyframe_points if k.co.x == frame)
            point.interpolation = "CONSTANT"


def head_for(collection):
    """Find the head in either wardrobe by its asset metadata."""
    heads = [o for o in collection.all_objects if "黏土脸版本" in o]
    if len(heads) != 1 or heads[0]["黏土脸版本"] != VERSION:
        raise ValueError(f"{collection.name} 缺少匹配的黏土脸，请从新版母版追加角色")
    return heads[0]


def append_cast(roles=("mom", "boy"), *, look=4):
    """Append just the requested assets, in role order. Look 4 uses the winter pair."""
    from pathlib import Path

    import bpy

    names = {"mom": "01 • 妈妈", "boy": "02 • 小孩哥"}
    roles = tuple(roles)
    if (
        look not in range(5)
        or not roles
        or len(set(roles)) != len(roles)
        or set(roles) - names.keys()
    ):
        raise ValueError("角色应为 mom 或 boy，妈妈的穿搭编号为 0–4")
    folder = Path(__file__).resolve().parents[1]
    actors = {}
    winter = [role for role in roles if role == "boy" or look == 4]
    if winter:
        with bpy.data.libraries.load(str(folder / "winter-pair.blend"), link=False) as (
            _,
            dst,
        ):
            dst.collections = [names[role] for role in winter]
        actors.update(zip(winter, dst.collections))
    if "mom" in roles and look != 4:
        with bpy.data.libraries.load(str(folder / "wardrobe.blend"), link=False) as (
            src,
            dst,
        ):
            (name,) = [n for n in src.collections if n.startswith(f"{look:02d} · ")]
            dst.collections = [name]
        actors["mom"] = dst.collections[0]
    atlas = (folder / "textures/mouths.png").read_bytes()
    for role in roles:
        actor = actors[role]
        if not actor or head_for(actor)["角色"] != role:
            raise ValueError(f"人物资产与角色不符 {role}")
        # Read the actual shell material. Appending both libraries can produce
        # two images with the same base name and different packed contents.
        shell = Face(head_for(actor)).shell
        images = [
            n.image
            for n in shell.active_material.node_tree.nodes
            if n.type == "TEX_IMAGE"
        ]
        if (
            len(images) != 1
            or not images[0]
            or not images[0].packed_file
            or images[0].packed_file.data != atlas
        ):
            raise ValueError(
                f"{actor.name} 的口型图集与 textures/mouths.png 不一致，"
                "请先用 studio.py --save 重建冬装，再用 wardrobe.py --save 重建衣橱"
            )
    for role in roles:
        actor = actors[role]
        bpy.context.scene.collection.children.link(actor)
        actor.instance_offset = (0, 0, 0)
    return [actors[role] for role in roles]


REST_ATTRIBUTE = "冬装 · 原始站位"


def rest_pose(head):
    """Release the winter portrait's stance before adding an episode body rig.

    Use the original mesh coordinates so even ankle weights are reversible.
    The facial expression stays editable and the collection origin is untouched.
    Return False for an unposed or already released asset.
    """
    import bpy
    import numpy as np

    root = head.parent
    if "定妆头位" not in root:
        return False
    coat = next(o for o in root.children if o.name.startswith("C ·"))
    pants = next(o for o in root.children if o.name.startswith("D ·"))
    for item in head.children_recursive:
        hold = item.modifiers.get("发尾随肩")
        if hold and hold.type == "HOOK" and hold.object == coat:
            group = item.vertex_groups.get(hold.vertex_group)
            item.modifiers.remove(hold)
            if group:
                item.vertex_groups.remove(group)
    for obj in pants.children:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        original = mesh.attributes[REST_ATTRIBUTE]
        coords = np.empty(len(mesh.vertices) * 3, dtype="f")
        original.data.foreach_get("vector", coords)
        mesh.vertices.foreach_set("co", coords)
        mesh.attributes.remove(original)
        mesh.update()
    head.location = tuple(root["定妆头位"])
    head.rotation_euler = (0, 0, 0)
    coat.location = (0, 0, 0)
    coat.rotation_euler = (0, 0, 0)
    del root["定妆头位"]
    del root["重心"]
    bpy.context.view_layer.update()
    return True
