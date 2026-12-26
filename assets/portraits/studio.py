"""Build the two editable portrait models and photograph them under studio lights.

Use the project's bpy venv. The source images are packed into the resulting
blend file. No render requires image composition or a camera projection plane.
"""

import argparse
import importlib
import os
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

import bmesh  # isort: skip
import heads
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
# Keep the UV source plates separate from the published character renders.
REF = ROOT / "textures"
CHARACTERS = ROOT.parent / "characters"
OUT = ROOT / "renders"
WORK = ROOT / "work"
MODEL = ROOT / "winter-pair.blend"
COLORS = {}
SECTIONS = ("heads", "tresses", "parkas", "trousers")
HEIGHT = {True: 1.68, False: 1.434}
ORIGIN = {True: (490, 1518), False: (489, 1514)}
CENTRES = {True: -0.423, False: 0.423}
TEXTURES = {}


def prepare_save():
    """Keep packed images tied to the source artwork, even after publishing PNGs."""
    plates = {path.name: path for path in REF.rglob("*.png")}
    plates["son.png"] = CHARACTERS / "son.png"
    plates["01-navy-parka.png"] = CHARACTERS / "son-outfits" / "01-navy-parka.png"
    for image in bpy.data.images:
        if image.source != "FILE":
            continue
        source = plates[image.name]
        if not image.packed_file or image.packed_file.data != source.read_bytes():
            raise ValueError(f"贴图与源图不一致 {image.name}")
        path = "//" + Path(os.path.relpath(source, ROOT)).as_posix()
        # These paths live in fixed-size C buffers. Overwrite the previous
        # bytes first so a shorter path cannot leave the end of a home folder.
        image.filepath_raw = "/" * max(128, len(os.fsencode(image.filepath_raw)))
        image.filepath_raw = path
        for packed in image.packed_files:
            packed.filepath = "/" * max(128, len(os.fsencode(packed.filepath)))
            packed.filepath = path
    # Blender saves the Shading workspace's file browser, including bytes
    # beyond the terminator when a shorter directory replaces the home path.
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"/" * max(64, len(space.params.directory))
                    space.params.directory = b"//"


def linear(s):
    def decode(k):
        a = int(s[k : k + 2], 16) / 255
        return a / 12.92 if a < 0.04045 else ((a + 0.055) / 1.055) ** 2.4

    return tuple(decode(k) for k in (0, 2, 4)) + (1.0,)


def link(collection, name, data):
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    return ob


def group(collection, name):
    c = bpy.data.collections.new(name)
    collection.children.link(c)
    return c


def picture(mom, face):
    if (mom, face) not in TEXTURES:
        source = REF if mom else CHARACTERS
        path = (
            source / ("mother-front.png" if mom else "son.png")
            if face
            else source
            / (
                "mother-outfits/04-white-parka.png"
                if mom
                else "son-outfits/01-navy-parka.png"
            )
        )
        im = bpy.data.images.load(str(path), check_existing=True)
        im.pack()
        TEXTURES[mom, face] = im
    return TEXTURES[mom, face]


def material(mom, section, color, rough, mode):
    index = (mom, section, color, round(rough, 2), mode)
    if index in COLORS:
        return COLORS[index]
    face = mode in ("face", "eyes")
    ready = mode != "plain"
    gold = mode == "gold"
    bp = "M" if mom else "B"
    m = bpy.data.materials.new(f"{bp} • {section} • {mode} • {color}")
    base = linear(color.lstrip("#"))
    m.diffuse_color = base
    m.roughness = rough
    tree = m.node_tree
    tree.nodes.clear()

    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = x, y
        return n

    wire = tree.links.new
    p = node("BsdfPrincipled", 390, 150)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.09 if not gold else 0.55
    p.inputs["Metallic"].default_value = 0.68 if gold else 0.0
    p.inputs["Base Color"].default_value = base
    if ready and not gold:
        tc = node("UVMap", -1090, 100)
        tc.uv_map = "Cut"
        pic = node("TexImage", -910, 300)
        pic.image = picture(mom, False)
        pic.extension = "EXTEND"
        wire(tc.outputs[0], pic.inputs[0])
        original = pic.outputs["Color"]
        mask = node("Attribute", -903, -50)
        mask.attribute_name = "Pigment"
        alpha = node("Math", -545, -105)
        alpha.operation = "MULTIPLY"
        wire(pic.outputs["Alpha"], alpha.inputs[0])
        wire(mask.outputs["Fac"], alpha.inputs[1])
        if face:
            tcface = node("UVMap", -1090, 660)
            tcface.uv_map = "Likeness"
            ref = node("TexImage", -855, 665)
            ref.image = picture(mom, True)
            ref.extension = "EXTEND"
            interp = node("Attribute", -548, 660)
            interp.attribute_name = "Identity"
            wire(tcface.outputs[0], ref.inputs[0])
            mix = node("MixRGB", -322, 530)
            mix.label = "定稿五官与外轮廓"
            wire(interp.outputs["Fac"], mix.inputs[0])
            wire(original, mix.inputs[1])
            wire(ref.outputs["Color"], mix.inputs[2])
            original = mix.outputs[0]
        colors = node("MixRGB", -25, 235)
        colors.label = "边缘过渡"
        colors.inputs[1].default_value = base
        wire(alpha.outputs[0], colors.inputs[0])
        wire(original, colors.inputs[2])
        wire(colors.outputs[0], p.inputs["Base Color"])
        wire(colors.outputs[0], p.inputs["Emission Color"])
        if mom and face:
            pigment = node("VertexColor", -134, 880)
            pigment.layer_name = "Complexion" if mode == "face" else "Catchlight"
            coat = node("MixRGB", 178, 566)
            coat.label = "自然肤色与颊红" if mode == "face" else "眼神光"
            wire(pigment.outputs["Alpha"], coat.inputs[0])
            wire(colors.outputs[0], coat.inputs[1])
            wire(pigment.outputs["Color"], coat.inputs[2])
            wire(coat.outputs[0], p.inputs["Base Color"])
            wire(coat.outputs[0], p.inputs["Emission Color"])
    else:
        p.inputs["Emission Color"].default_value = base
    p.inputs["Emission Strength"].default_value = (
        0.56 if face else 0.41 if not gold else 0.21
    )
    if section == "heads" and not gold:
        # Extra occlusion on the jaw line and ear shell, retaining a soft fill.
        shadow = node("AmbientOcclusion", -517, -390)
        shadow.samples = 4
        shadow.inputs["Distance"].default_value = 0.029
        atten = node("Math", -32, -246)
        atten.operation = "MULTIPLY_ADD"
        wire(shadow.outputs["AO"], atten.inputs[0])
        atten.inputs[1].default_value = 0.22
        atten.inputs[2].default_value = 0.366 if face else 0.24
        wire(atten.outputs[0], p.inputs["Emission Strength"])
    if mode == "gold":
        p.inputs["Coat Weight"].default_value = 0.38
        p.inputs["Coat Roughness"].default_value = 0.165
    if mode == "eyes":
        p.inputs["Specular IOR Level"].default_value = 0.055
    if section == "tresses":
        p.inputs["Specular IOR Level"].default_value = 0.073
        p.inputs["Roughness"].default_value = 0.53
        attr = node("Attribute", -1165, -492)
        attr.attribute_name = "Fiber"
        noise = node("TexNoise", -942, -425)
        wire(attr.outputs["Vector"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 0.43
        noise.inputs["Detail"].default_value = 1.75
        factor = node("MapRange", -615, -480)
        wire(noise.outputs["Fac"], factor.inputs["Value"])
        for i, bound in enumerate([0.19, 0.82, 0.35, 1.51], 1):
            factor.inputs[i].default_value = bound
        tint = node("VectorMath", 178, 566)
        tint.operation = "SCALE"
        tint.inputs[0].default_value = base[:3]
        if ready:
            wire(colors.outputs[0], tint.inputs[0])
        wire(factor.outputs[0], tint.inputs["Scale"])
        wire(tint.outputs[0], p.inputs["Base Color"])
        wire(tint.outputs[0], p.inputs["Emission Color"])
        bump = node("Bump", 15, -350)
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.00055
        wire(noise.outputs["Fac"], bump.inputs["Height"])
        wire(bump.outputs[0], p.inputs["Normal"])
    if section == "parkas":
        if color in ("e9e3e5", "2e314c"):
            # Give the inferred back the tailoring and soft contact shading
            # that are already present on the front reference.
            cloth = node("Attribute", -908, 663)
            cloth.attribute_name = "Quilting"
            shadow = node("AmbientOcclusion", -908, 860)
            shadow.samples = 4
            shadow.inputs["Distance"].default_value = 0.058
            fill = node("Math", -633, 845)
            fill.operation = "MULTIPLY_ADD"
            wire(shadow.outputs["AO"], fill.inputs[0])
            fill.inputs[1].default_value = 0.42
            fill.inputs[2].default_value = 0.58
            value = node("Math", -406, 660)
            value.operation = "MULTIPLY"
            wire(fill.outputs[0], value.inputs[0])
            wire(cloth.outputs["Fac"], value.inputs[1])
            tint = node("VectorMath", 177, 566)
            tint.operation = "SCALE"
            tint.inputs[0].default_value = base[:3]
            if ready:
                wire(colors.outputs[0], tint.inputs[0])
            wire(value.outputs[0], tint.inputs["Scale"])
            wire(tint.outputs[0], p.inputs["Base Color"])
            wire(tint.outputs[0], p.inputs["Emission Color"])
        noise = node("TexNoise", -550, -425)
        noise.inputs["Scale"].default_value = 510
        noise.inputs["Detail"].default_value = 2.1
        bump = node("Bump", 15, -350)
        bump.inputs["Strength"].default_value = 0.17
        bump.inputs["Distance"].default_value = 0.00042
        wire(noise.outputs["Fac"], bump.inputs["Height"])
        wire(bump.outputs[0], p.inputs["Normal"])
    wire(p.outputs[0], node("OutputMaterial", 745, 145).inputs["Surface"])
    if ready and not gold:
        for item in tree.nodes:
            item.select = False
        pic.select = True
        tree.nodes.active = pic
    COLORS[index] = m
    return m


def set_float(me, name, arr):
    attr = me.attributes.new(name, "FLOAT", "POINT")
    attr.data.foreach_set("value", np.ascontiguousarray(arr, dtype="f"))


def uv(me, name, x, y, w, h, indices):
    layer = me.uv_layers.new(name=name, do_init=False)
    mapped = np.column_stack([x / w, 1.0 - y / h]).astype("f")
    layer.uv.foreach_set("vector", mapped[indices].ravel())


def smile_uv(me, x, y, idx):
    """Keep teeth out of the closed smile by splitting UVs at the lip contact."""
    counts = np.empty(len(me.polygons), dtype="i")
    me.polygons.foreach_get("loop_total", counts)
    side = np.add.reduceat((y - heads.lip_line(x))[idx], np.cumsum(counts) - counts)
    u, v = heads.soft_smile_uv(x[idx], y[idx], np.repeat(side < 0, counts))
    layer = me.uv_layers.new(name="Likeness", do_init=False)
    mapped = np.column_stack([u / 1254, 1.0 - v / 1254]).astype("f")
    layer.uv.foreach_set("vector", mapped.ravel())


class Dressing:
    def __init__(self, mom, root):
        self.mom = mom
        self.scale = HEIGHT[mom] / (ORIGIN[mom][1] - 12)
        self.top = group(root, "01 • 妈妈" if mom else "02 • 小孩哥")
        self.top.instance_offset = (CENTRES[mom], 0.0, 0.0)
        self.top.asset_mark()
        self.top.asset_data.description = "冬日造型 / 可编辑静态网格 / 含原图 UV"
        self.base = link(self.top, "妈妈" if mom else "小孩哥", None)
        self.base.empty_display_type = "CIRCLE"
        self.base.empty_display_size = 0.24
        self.base.location.x = CENTRES[mom]
        self.base["造型"] = "冬日 · 白色羽绒服" if mom else "冬日 · 藏蓝羽绒服"
        self.base["身高参考 m"] = HEIGHT[mom]
        self.base["源文件"] = picture(mom, False).name
        self.base["五官定稿"] = picture(mom, True).name
        self.collection = self.top
        self.section = None
        self.parents = {}

    def build(self, section):
        self.section = section
        names = {
            "heads": "A · 面部",
            "tresses": "B · 头发",
            "parkas": "C · 羽绒服",
            "trousers": "D · 裤装与鞋",
        }
        self.collection = group(self.top, names[section])
        par = link(self.collection, names[section], None)
        par.parent = self.parents["heads"] if section == "tresses" else self.base
        par.empty_display_size = 0.035
        par.empty_display_type = "PLAIN_AXES"
        if section == "heads":
            par.location.z = (
                ORIGIN[self.mom][1] - (244 if self.mom else 294)
            ) * self.scale
        self.parents[section] = par
        importlib.import_module(section).build(self.mom, self.put)

    def put(self, name, vertices, faces, color, texture=1.0, rough=0.55):
        mom, section = self.mom, self.section
        face = name.startswith("Portrait")
        eye = name.startswith("Cornea")
        earrings = "金耳钉" in name
        pos = np.asarray(vertices, dtype="f")
        x, d, y = pos.T
        x0, y0 = ORIGIN[mom]
        actual = np.column_stack([x - x0, d, y0 - y]) * self.scale
        pivot = (actual.max(axis=0) + actual.min(axis=0)) * 0.5
        me = bpy.data.meshes.new(name)
        me.from_pydata((actual - pivot).tolist(), [], list(faces))
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        me.update()
        if len(me.vertices) != len(x):
            raise RuntimeError(name)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
        ob = link(self.collection, name, me)
        ob.parent = self.parents[section]
        shift = (
            self.parents["heads"].location.z if section in ("heads", "tresses") else 0.0
        )
        ob.location = Vector(pivot) - Vector((0, 0, shift))
        dirs = np.empty(len(x) * 3, dtype="f")
        me.vertices.foreach_get("normal", dirs)
        dot = -dirs.reshape(-1, 3)[:, 1]
        mask = np.broadcast_to(np.array(texture, dtype="f"), (len(x),)).copy()
        if eye or face:
            pass
        elif section == "tresses":
            mask *= heads.smooth(-0.45, 0.36, dot)
        else:
            mask *= heads.smooth(-0.22, 0.47, dot)
        if section == "parkas" and mom:
            if name.startswith(("收腰", "立体贴袋", "贴袋盖")):
                # Areas covered by the wrists in the front reference are
                # fabric on these separate meshes when viewed from a side.
                for qx, qy in ((334, 782), (661, 767)):
                    mask *= heads.smooth(
                        0.9, 1.35, np.hypot((x - qx) / 31, (y - qy) / 24)
                    )
            if name.startswith("腕部"):
                mask *= 0.035
        if section == "parkas" and color in ("e9e3e5", "2e314c"):
            tone = np.ones_like(y)
            if name.startswith(("收腰", "藏蓝羽绒")):
                arc = ((x - 484) / 195) ** 2
                level = y - (21 if mom else 13) * heads.smooth(
                    913 if mom else 972, 969 if mom else 1030, y
                ) * (1 - arc)
                if not mom:
                    level += 12 * arc
                for seam in (646, 661, 946) if mom else (557, 736, 922, 1013):
                    t = level - seam
                    tone -= 0.39 * np.exp(-((t / 3.35) ** 2))
                    tone += 0.105 * np.exp(-(((t + 7) / 4) ** 2))
                if mom:
                    gathers = 0.12 * np.cos(x / 4.4 + y / 29) + 0.089 * np.sin(
                        x / 2.8 - y / 37
                    )
                    tone += gathers * np.exp(-(((y - 654) / 97) ** 2))
                else:
                    tone -= 0.25 * np.exp(-(((y - 560) / 76) ** 2))
            elif name.startswith("袖子") and not mom:
                for seam in (565, 648, 712, 786, 848):
                    tone -= 0.31 * np.exp(-(((y - seam + 3) / 5) ** 2))
            elif name == "连帽 · 蓬松外层":
                tone -= 0.31 * np.exp(-(((x - 457 - 13 * np.sin(y / 74)) / 6) ** 2))
                tone += 0.075 * np.sin(x / 12 + y / 48)
            set_float(me, "Quilting", 1 + (tone - 1) * heads.smooth(-23, 68, d))
        idx = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", idx)
        uv(me, "Cut", x, y, 1024, 1536, idx)
        set_float(me, "Pigment", np.clip(mask, 0, 1))
        if face or eye:
            u, v = heads.portrait_uv(mom, x, y)
            w, h = (1254, 1254) if mom else (1024, 1536)
            if mom and face:
                smile_uv(me, x, y, idx)
            else:
                uv(me, "Likeness", u, v, w, h, idx)
            if mom:
                tone = heads.complexion(x, y, d) if face else heads.catchlight(u, v)
                pigment = me.color_attributes.new(
                    "Complexion" if face else "Catchlight", "FLOAT_COLOR", "POINT"
                )
                pigment.data.foreach_set("color", np.asarray(tone, dtype="f").ravel())
            identity = (
                heads.smooth(198, 147, abs(u - 646))
                * heads.smooth(250, 348, v)
                * heads.smooth(731, 676, v)
                if mom
                else heads.smooth(356, 330, v)
                * heads.smooth(115, 164, v)
                * heads.smooth(110, 84, abs(u - 498))
            )
            set_float(me, "Identity", identity)
        mode = (
            "face"
            if face
            else "gold"
            if earrings
            else "eyes"
            if eye
            else "plain"
            if not mask.any()
            else "style"
        )
        me.materials.append(material(mom, section, color, rough, mode))
        return ob


def direction(camera, aim):
    camera.rotation_euler = (
        (Vector(aim) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )


def stage(s):
    set_ = group(s.collection, "03 • 棚拍")
    for name, loc, size, power, hue in [
        ("左前柔光", (-3, -4, 4.8), 4.0, 154, (1.0, 0.911, 0.841)),
        ("反光板", (4, -2.8, 3.2), 4.0, 82, (0.824, 0.91, 1.0)),
        ("轮廓柔光", (1.4, 1.8, 3.4), 2.7, 144, (1.0, 0.909, 0.823)),
        ("发丝光", (-2.1, 1.1, 2.85), 1.88, 70, (1.0, 0.837, 0.708)),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.shape = "DISK"
        data.energy = power * 0.84
        data.size = size
        data.color = hue
        light = link(set_, name, data)
        light.location = loc
        direction(light, (0, 0, 1.08))
    world = s.world = bpy.data.worlds.new("摄影棚 · 天光")
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.82, 0.87, 1.0, 1.0)
    bg.inputs[1].default_value = 0.268
    # A seamless circular studio horizon. A low, tilted lens shows contact shadows.
    path = (
        [(0.00001, 0), (1.83, 0)]
        + [
            (1.83 + 1.45 * sin(i * pi / 48), 1.45 - 1.45 * cos(i * pi / 48))
            for i in range(1, 25)
        ]
        + [(3.28, 7)]
    )
    n = 112
    mesh = bpy.data.meshes.new("无缝背景纸")
    mesh.from_pydata(
        [
            (r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z)
            for r, z in path
            for i in range(n)
        ],
        [],
        heads.net(n, len(path)),
    )
    mesh.update()
    for f in mesh.polygons:
        f.use_smooth = True
    cyc = link(set_, "暖灰背景", mesh)
    m = bpy.data.materials.new("暖灰色哑光纸")
    m.diffuse_color = linear("c5c1bc")
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Emission Color"].default_value = m.diffuse_color
    p.inputs["Emission Strength"].default_value = 0.35
    p.inputs["Roughness"].default_value = 1.0
    mesh.materials.append(m)
    return set_, cyc


def configure(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.name = "冬日 · 母子定妆"
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 1
    s.cycles.diffuse_bounces = 1
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = -0.186
    s.render.image_settings.file_format = "PNG"
    s.render.use_stamp_filename = False
    s.render.image_settings.color_mode = "RGB"
    s.render.resolution_percentage = 100
    s.render.filepath = "//renders/pair.png"
    return s


def lens(studio, name, point, degree, scale):
    cam = link(studio, name, bpy.data.cameras.new(name))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    tilt = (
        0.21
        if "sheet" in name
        or "body" in name
        or "back" in name
        or name in ("pair", "sideBySide")
        else 0.018
    )
    cam.location = Vector(point) + Vector(
        (2.45 * sin(radians(degree)), -2.45 * cos(radians(degree)), tilt)
    )
    direction(cam, point)
    cam.data.clip_start = 1.15
    cam.data.clip_end = 35
    cam.data.passepartout_alpha = 1
    return cam


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--views", nargs="+", default=[])
    p.add_argument("--sections", nargs="+", default=SECTIONS)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--size", type=int, default=780)
    p.add_argument("--save", action="store_true")
    p.add_argument("--final", action="store_true")
    p.add_argument("--metal", action="store_true")
    p.add_argument("--clay", action="store_true")
    a = p.parse_args()
    WORK.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    s = configure(a.samples)
    studio, _cyc = stage(s)
    pair = {mom: Dressing(mom, s.collection) for mom in (True, False)}
    for model in pair.values():
        for name in a.sections:
            print("Build", model.mom, name, flush=True)
            model.build(name)
    cameras = {}

    def cam(name, point, degree, width, aspect=1.0, isolate=None):
        if name == "pair" or name in a.views:
            cameras[name] = (lens(studio, name, point, degree, width), aspect, isolate)

    cam("pair", (0, 0, 0.86), 0, 1.886, 0.959)
    cam("duo", (-0.054, 0, 1.315), 0, 1.28, 0.692)
    cam("sideBySide", (0, 0, 0.858), 0, 1.88, 0.945)
    cam("mother-sheet", (0, 0, 0.859), 0, 2.457, 0.748, True)
    cam("boy-sheet", (0, 0, 0.738), 0, 2.084, 0.745, False)
    cam("mother-face", (0, 0, 1.435), 0, 2.154, 0.318, True)
    cam(
        "mother-portrait",
        (CENTRES[True] - 0.007, -0.05, 1.407),
        -10,
        0.606,
        1.045,
        True,
    )
    cam("boy-face", (0, 0, 1.218), 0, 1.676, 0.359, False)
    for mom in (True, False):
        prefix = "mother" if mom else "boy"
        h = HEIGHT[mom] - (0.249 if mom else 0.245)
        for angle in (0, 30, -42, 65, 90, 150, 180):
            cam(
                f"{prefix}{angle}",
                (CENTRES[mom], -0.025, h),
                angle,
                0.627 if mom else 0.553,
                1.0,
                mom,
            )
        cam(
            prefix + "body",
            (CENTRES[mom], 0, HEIGHT[mom] * 0.51),
            -32 if mom else 32,
            HEIGHT[mom] * 1.10,
            1.97,
            mom,
        )
        cam(
            prefix + "back",
            (CENTRES[mom], 0, HEIGHT[mom] * 0.51),
            144 if mom else -144,
            HEIGHT[mom] * 1.10,
            1.97,
            mom,
        )
    s.camera = cameras["pair"][0]
    s.render.resolution_x = 2048
    s.render.resolution_y = 1964
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.camera = s.camera
                space.region_3d.view_location = (0, 0, 0.86)
                space.region_3d.view_distance = 3.15
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "TEXTURE"
                space.shading.type = "MATERIAL"
                space.shading.use_scene_world = True
                space.shading.use_scene_lights = True
    if a.save:
        # Let artists orbit beyond the seamless set. It remains visible to F12.
        _cyc.hide_viewport = True
        # The alternate cameras rely on temporary poses and instances. Do
        # not expose them in the reusable asset scene.
        s.camera.hide_select = True
        transient = [entry[0] for key, entry in cameras.items() if key != "pair"]
        for camera in transient:
            studio.objects.unlink(camera)
        info = bpy.data.texts.new("造型说明")
        info.write(
            "冬日母子定妆  /  静态三维模型\n\n两个人物的集合已标记为资产。选择顶层空物体可整体移动人物。\n切换到材质预览或 F12 查看完整材质。正面图和冬装图均已打包。\n上衣、头发、面部及鞋裤均为网格。侧后方由正面推断。尚未做骨骼绑定或面部动画。\n"
        )
        s.cycles.samples = max(24, a.samples)
        bpy.context.preferences.filepaths.save_version = 0
        prepare_save()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(MODEL), compress=True, relative_remap=False
        )
        for camera in transient:
            studio.objects.link(camera)
        s.cycles.samples = a.samples
        _cyc.hide_viewport = False
    if a.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        for dev in devices:
            dev.use = dev.type == "METAL"
        if any(dev.use for dev in devices):
            s.cycles.device = "GPU"
    if a.clay:
        matte = bpy.data.materials.new("Porcelain")
        wax = matte.node_tree.nodes.get("Principled BSDF")
        wax.inputs["Base Color"].default_value = linear("ddd1c4")
        wax.inputs["Roughness"].default_value = 0.64
        for item in bpy.data.objects:
            if item.type == "MESH" and item.parent is not None:
                item.data.materials[0] = matte
    folder = OUT if a.final else WORK
    # For the look sheets, show three positions of the same meshes. These
    # instanced poses are confined to the photographic session.
    clones = group(s.collection, "Look development")
    for view in a.views:
        for linked in list(clones.objects):
            bpy.data.objects.remove(linked, do_unlink=True)
        camera, ratio, role = cameras[view]
        s.camera = camera
        for m, model in pair.items():
            model.top.hide_render = role is not None and m != role
            model.base.location = (CENTRES[m], 0, 0)
            model.base.rotation_euler.z = 0.0
            if view == "duo" or view == "sideBySide":
                model.base.rotation_euler.z = radians(14 if m else -24)
                model.base.location.x = (
                    (-0.271 if m else 0.279)
                    if view == "duo"
                    else (-0.356 if m else 0.348)
                )
                if not m:
                    model.base.location.y = -0.075
            elif view.endswith(("-sheet", "-face")) and m == role:
                bust = view.endswith("-face")
                gap = camera.data.ortho_scale / (3.13 if bust else 3.03)
                model.base.location.x = -gap
                angles = (0, -33, -70) if bust else (0, -43, -153)
                for j, angle in enumerate(angles[1:]):
                    obj = link(clones, view + str(j), None)
                    obj.instance_type = "COLLECTION"
                    obj.instance_collection = model.top
                    # The instance shares the source mesh and its current origin.
                    obj.rotation_euler.z = radians(angle)
                    dx = -gap - CENTRES[m]
                    obj.location = (
                        gap * j - dx * cos(radians(angle)),
                        -dx * sin(radians(angle)),
                        0.0,
                    )
        s.render.resolution_x = round(a.size / max(1.0, ratio))
        s.render.resolution_y = round(a.size * min(1.0, ratio))
        s.render.filepath = str(folder / (("clay-" if a.clay else "") + view + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
