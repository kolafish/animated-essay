"""A stationary clay shell in the local frame of the winter wardrobe.

Design dimensions are in mm, centred on the face, with -Y looking forward.
Only the animated flipbook has UVs. The blush stays fixed to the shell.
"""

from pathlib import Path

import bpy
import numpy as np

from . import MOUTHS, winterlight
from .winterlight import shader

ATLAS = Path(__file__).resolve().parents[1] / "textures/mouths.png"


def rgb(code):
    def channel(i):
        v = int(code[i : i + 2], 16) / 255
        return v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(channel(i) for i in (0, 2, 4)) + (1.0,)


# z, half width, front and back. The mother's cheek volume sits just below
# her eyes. The boy's widest point is lower, at the level of his nose.
MOTHER = [
    (-69, 0, -105, -105),
    (-60, 45, -138, -38),
    (-46, 69, -147, 4),
    (-29, 86, -153, 43),
    (-9, 99, -156, 80),
    (12, 106, -158, 106),
    (45, 104, -161, 122),
    (91, 110, -168, 126),
    (135, 106, -159, 113),
    (180, 84, -119, 88),
    (208, 55, -71, 56),
    (223, 0, -9, -9),
]
BOY = [
    (-61, 0, -89, -89),
    (-53, 52, -124, -20),
    (-42, 76, -135, 12),
    (-25, 98, -141, 53),
    (0, 111, -144, 88),
    (24, 110, -145, 114),
    (66, 104, -146, 130),
    (108, 109, -154, 135),
    (154, 105, -145, 119),
    (191, 92, -117, 100),
    (224, 64, -74, 70),
    (245, 0, -5, -5),
]


def smooth(a, b, t):
    s = np.clip((t - a) / (b - a), 0, 1)
    return s * s * (3 - 2 * s)


def grid(rows, cols, wrap=False, reverse=False):
    # Row-major quads, optionally closing the last column onto the first.
    start = np.arange(rows * cols).reshape(rows, cols)[:-1]
    end = np.roll(start, -1, axis=1)
    faces = np.stack((start, end, end + cols, start + cols), axis=-1)
    if not wrap:
        faces = faces[:, :-1]
    if reverse:
        faces = faces[..., ::-1]
    return faces.reshape(-1, 4).tolist()


def color_attribute(obj, colors):
    attribute = obj.data.color_attributes.new("色彩", "FLOAT_COLOR", "POINT")
    values = np.asarray(colors, dtype="f").reshape(-1, 4)
    attribute.data.foreach_set("color", values.ravel())


def material(name, code, *, vertex=False, decal=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgb(code)
    tree = m.node_tree
    node, wire = shader(tree)
    base = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[
        "Base Color"
    ]
    base.default_value = m.diffuse_color
    if vertex:
        color = node("VertexColor", -740, 640, layer_name="色彩").outputs[0]
        if decal:
            uv = node("TexCoord", -1430, 970)
            index = node(
                "Attribute", -1430, 610, attribute_type="OBJECT", attribute_name="口型"
            )
            column = node("CombineXYZ", -1200, 590)
            wire(index.outputs["Fac"], column.inputs["X"])
            offset = node("VectorMath", -1000, 940, operation="MULTIPLY_ADD")
            wire(column.outputs[0], offset.inputs[0])
            offset.inputs[1].default_value = (1 / len(MOUTHS), 0, 0)
            wire(uv.outputs["UV"], offset.inputs[2])
            tex = node("TexImage", -770, 1040, extension="CLIP")
            tex.image = bpy.data.images.load(str(ATLAS), check_existing=True)
            if not tex.image.packed_file:
                tex.image.pack()
            wire(offset.outputs[0], tex.inputs[0])
            mix = node("MixRGB", -355, 810)
            wire(tex.outputs["Alpha"], mix.inputs[0])
            wire(color, mix.inputs[1])
            wire(tex.outputs["Color"], mix.inputs[2])
            color = mix.outputs[0]
        wire(color, base)
    winterlight.portrait(m)
    return m


class Head:
    def __init__(self, mom, parent):
        self.mom = mom
        self.parent = parent
        self.prefix = "M • heads • " if mom else "B • heads • "
        self.origin = np.array([13 if mom else 8, 0, 0])
        self.eye = 44 if mom else 31
        self.span = 42 if mom else 46
        self.half = 24.5 if mom else 25
        self.nose = 5 if mom else 2
        self.mouth = -26 if mom else -22
        self.skin = "FFC7A6" if mom else "F8B58F"
        self.profile = np.array(MOTHER if mom else BOY, float)
        # Interpolate squared radii so that the poles are round.
        self.profile[:, 1] **= 2
        front, back = self.profile[:, 2:].copy().T
        self.profile[:, 2] = (front + back) / 2
        self.profile[:, 3] = ((back - front) / 2) ** 2
        self.tangents = np.gradient(self.profile[:, 1:], self.profile[:, 0], axis=0)
        self.lid = material(self.prefix + "眼睑", self.skin, vertex=True)
        self.ink = material(self.prefix + "睫毛", "4C302A" if mom else "321D1C")
        self.brow = material(self.prefix + "眉", "80685D" if mom else "271A1D")

    def model(self, name, xyz, faces, mat, center=None, *, side=0):
        pos = np.asarray(xyz).reshape(-1, 3)
        pivot = np.zeros(3) if center is None else np.asarray(center)
        data = bpy.data.meshes.new(name)
        data.from_pydata(((pos - pivot) * 0.001).tolist(), [], faces)
        data.materials.append(mat)
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
        data.update()
        obj = bpy.data.objects.new(name, data)
        self.parent.users_collection[0].objects.link(obj)
        obj.parent = self.parent
        obj.location = (self.origin + pivot) * 0.001
        obj["组件"] = name
        obj["侧"] = side
        return obj

    def section(self, z):
        # Smooth cubic interpolation in height with a common tangent at each ring.
        p = self.profile
        i = np.clip(np.searchsorted(p[:, 0], z) - 1, 0, len(p) - 2)
        dz = p[i + 1, 0] - p[i, 0]
        a = ((z - p[i, 0]) / dz)[..., None]
        b = 1 - a
        section = b * b * (1 + 2 * a) * p[i, 1:] + a * a * (1 + 2 * b) * p[i + 1, 1:]
        section += (
            a * b * dz[..., None] * (b * self.tangents[i] - a * self.tangents[i + 1])
        )
        section[..., 0] = np.sqrt(np.maximum(0, section[..., 0]))
        width, center, squared = np.moveaxis(section, -1, 0)
        radius = np.sqrt(np.maximum(0, squared))
        return width, center - radius, center + radius

    def depth(self, x, z, back=False):
        width, front, rear = self.section(z)
        u = np.clip(x / np.maximum(width, 0.001), -1, 1)
        r = np.sqrt(1 - u * u)
        if back:
            return (rear + front + r * (rear - front)) * 0.5
        # A broad, gently flatter facial plane blends into the round cranium.
        y = (rear + front - r * (rear - front)) * 0.5 - 0.098 * (
            rear - front
        ) * u * u * r * r
        nose = z - self.nose
        if self.mom:
            bridge = 8 * np.exp(-((x / 11) ** 2 + ((nose - 18) / 28) ** 2))
            # A rounded tip blending into two low, soft alar lobes.
            tip = 13.5 * np.exp(-(((x / 15.5) ** 2 + (nose / 10.8) ** 2) ** 1.25))
            tip += 4.2 * np.exp(-(((abs(x) - 15) / 5.5) ** 2 + ((nose + 3) / 5.7) ** 2))
            y -= r * 5.4 * np.exp(-(((abs(x) - 60) / 31) ** 2 + ((z - 11) / 22) ** 2))
        else:
            bridge = 5 * np.exp(-((x / 13) ** 2 + ((nose - 12) / 18) ** 2))
            tip = 11 * np.exp(-(((x / 16) ** 2 + (nose / 9) ** 2) ** 1.35))
            y -= r * 5 * np.exp(-(((abs(x) - 63) / 32) ** 2 + ((z + 4) / 24) ** 2))
        return y - r * (bridge + tip)

    def tint(self, x, z, front=1):
        if self.mom:
            rose = 0.60 * np.exp(-(((abs(x) - 63) / 24) ** 2 + ((z - 16) / 15) ** 2))
        else:
            rose = np.exp(-(((abs(x) - 63) / 29) ** 2 + ((z + 4) / 20) ** 2))
        tip = np.exp(-((x / 15) ** 2 + ((z - self.nose) / 13) ** 2))
        tint = front * (0.42 * rose + 0.20 * tip)
        skin = np.asarray(rgb(self.skin))
        color = skin + tint[..., None] * (np.asarray(rgb("FF777A")) - skin)
        shadow = front * np.exp(
            -(
                ((abs(x) - (10.8 if self.mom else 8.2)) / 3.9) ** 2
                + ((z - self.nose + (8.5 if self.mom else 7)) / 1.9) ** 2
            )
        )
        return color + (0.56 * shadow)[..., None] * (np.asarray(rgb("9B4336")) - color)

    def shell(self):
        cols, rows = 272, 236
        top, bottom = self.profile[-1, 0], self.profile[0, 0]
        z = bottom + (top - bottom) * (
            0.5 - 0.5 * np.cos(np.arange(1, rows + 1) * np.pi / (rows + 1))
        )
        a = np.arange(cols) * 2 * np.pi / cols
        angle, height = np.meshgrid(a, z)
        x = self.section(height)[0] * np.sin(angle)
        front = np.cos(angle) >= 0
        y = self.depth(x, height)
        # Leave real windows for the eyes. The lid skirts overlap the rims
        # without a recessed wall casting a ring of shadow on the cheeks.
        distance = np.hypot((abs(x) - self.span) / 27.5, (height - self.eye) / 22)
        socket = (front & (distance < 1)).ravel()
        y = np.where(front, y, self.depth(x, height, True))
        xyz = np.stack((x, y, height), -1).reshape(-1, 3)
        xyz = np.vstack(
            (xyz, [0, self.profile[0, 2], bottom], [0, self.profile[-1, 2], top])
        )
        quads = np.asarray(grid(rows, cols, wrap=True))
        quads = quads[~np.all(socket[quads], axis=1)]
        ids, indices = np.unique(quads.ravel(), return_inverse=True)
        xyz = np.vstack((xyz[ids], xyz[-2:]))
        faces = indices.reshape(-1, 4).tolist()
        for i in range(cols):
            j = (i + 1) % cols
            faces.append((len(ids), j, i))
            faces.append((len(ids) + 1, len(ids) - cols + i, len(ids) - cols + j))
        mat = material(self.prefix + "黏土与口型", self.skin, vertex=True, decal=True)
        obj = self.model("黏土 · 脸壳", xyz, faces, mat)
        x, y, z = xyz.T
        color_attribute(obj, self.tint(x, z, smooth(-40, -90, y)))
        # A separate transparent gutter on each cell prevents mip bleed.
        u = np.clip(0.5 + x / 92, 0.04, 0.96)
        v = np.where(y < -80, np.clip(0.5 + (z - self.mouth) / 56, 0.035, 0.965), 0.035)
        uv = np.column_stack((u / len(MOUTHS), (v + int(self.mom)) / 2))
        ids = np.empty(len(obj.data.loops), dtype=np.int32)
        obj.data.loops.foreach_get("vertex_index", ids)
        layer = obj.data.uv_layers.new(name="嘴型图集")
        layer.data.foreach_set("uv", np.asarray(uv[ids], dtype="f").ravel())
        obj["口型"] = 0
        obj.id_properties_ui("口型").update(
            min=0,
            max=len(MOUTHS) - 1,
            description="　".join(f"{i} {name}" for i, name in enumerate(MOUTHS)),
        )
        return obj
