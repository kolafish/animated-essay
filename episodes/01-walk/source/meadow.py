"""Winter grass insert. Local X crosses the verge, local Y runs into the grove."""

from functools import lru_cache
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector as V
from studio import mesh, rgb

ORIGIN = V((-1.62, -1.10, -0.014))
RIGHT = V((0.80429, 0.59424, 0))
BACK = V((-0.59424, 0.80429, 0))
UP = V((0, 0, 1))
PERCHES = ((-0.185, 1.802), (-0.044, 2.245), (-0.427, 2.416), (0.405, 2.584))
WHEAT = ("D39E52", "E2AF58", "F6D485", "BB7C36", "A86536", "C7955A", "D2B67B")
STRAW = ("F6D289", "D69441", "FFDD99", "DFB578", "FFCC76")
BROWN = ("866045", "905837", "A27645", "B18B58", "7D5F4B")


def opening_only(obj, enabled=True):
    for frame, visible in ((1, enabled), (16, not enabled)):
        obj.hide_render = obj.hide_viewport = not visible
        for prop in ("hide_render", "hide_viewport"):
            obj.keyframe_insert(data_path=prop, frame=frame)


def shader(soil=False):
    m = bpy.data.materials.new("Meadow · " + ("土壤" if soil else "枯草"))
    m.diffuse_color = rgb("BB8E6A" if soil else "E5BC70")
    m.cycles.emission_sampling = "NONE"
    tree = m.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind, x, y=0):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    def multiply(a, b, x, y):
        n = node("VectorMath", x, y)
        n.operation = "MULTIPLY"
        link(a, n.inputs[0])
        if hasattr(b, "node"):
            link(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
        return n.outputs[0]

    geo = node("NewGeometry", -1850)
    if soil:

        def grain(size, lo, hi, y):
            noise = node("TexNoise", -1580, y)
            link(geo.outputs["Position"], noise.inputs["Vector"])
            noise.inputs["Scale"].default_value = size
            noise.inputs["Detail"].default_value = 3.3
            noise.inputs["Roughness"].default_value = 0.69
            ramp = node("ValToRGB", -1320, y)
            link(noise.outputs["Fac"], ramp.inputs[0])
            for e, pos, c in zip(ramp.color_ramp.elements, (0.28, 0.71), (lo, hi)):
                e.position = pos
                e.color = rgb(c)
            return ramp.outputs[0], noise.outputs["Fac"]

        macro, _ = grain(5.8, "B38463", "EBC58F", 360)
        grit, p = grain(143, "B9AF9D", "FFFFFB", -70)
        pigment = multiply(macro, grit, -995, 180)
        bump = node("Bump", -995, -170)
        link(p, bump.inputs["Height"])
        bump.inputs["Strength"].default_value = 0.43
        bump.inputs["Distance"].default_value = 0.003
        normal = bump.outputs[0]
        # Contact shadows beneath the toes and grains, independent of the sun.
        ao = node("AmbientOcclusion", -710, 450)
        ao.samples = 3
        ao.inputs["Distance"].default_value = 0.027
        pigment = multiply(pigment, ao.outputs[0], -500, 285)
    else:
        attribute = node("VertexColor", -800, 160)
        attribute.layer_name = "秋色"
        pigment = attribute.outputs[0]
        normal = geo.outputs["Normal"]
    # A thin veil of lit air separates the feeding hollow from the woodland.
    camera = node("CameraData", -1110, 780)
    distant = node("MapRange", -850, 780)
    link(camera.outputs["View Distance"], distant.inputs[0])
    distant.inputs[1].default_value = 2.7
    distant.inputs[2].default_value = 4.75
    distant.inputs[4].default_value = 0.51
    wash = node("MixRGB", -443, 650)
    link(distant.outputs[0], wash.inputs[0])
    link(pigment, wash.inputs[1])
    wash.inputs[2].default_value = rgb("C8B490")
    pigment = wash.outputs[0]
    ambient = node("Emission", 10, 205)
    sky = (0.51, 0.54, 0.62) if soil else (0.75, 0.71, 0.63)
    link(multiply(pigment, sky, -220, 205), ambient.inputs[0])
    link(node("LightPath", -235, 600).outputs[0], ambient.inputs[1])
    direct = node("BsdfDiffuse", 10, -65)
    link(normal, direct.inputs["Normal"])
    link(pigment, direct.inputs[0])
    both = node("AddShader", 240)
    link(ambient.outputs[0], both.inputs[0])
    link(direct.outputs[0], both.inputs[1])
    link(both.outputs[0], node("OutputMaterial", 445).inputs[0])
    return m


def floor(x, y):
    far = min(1, max(0, (y - 2.72) / 1.4))
    hill = far * (0.245 + 0.025 * sin(x * 4 + y * 3) + 0.055 * cos(x * 2.8 - y))
    ripple = (
        0.004 * cos(31 * x + 9 * y)
        + 0.003 * sin(28 * y - 20 * x)
        + 0.004 * sin(12 * x - 22 * y)
    )
    d = min((x - a) ** 2 + (y - b) ** 2 for a, b in PERCHES)
    # The far bank rolls up into the grove instead of ending on an exposed edge.
    rise = min(1, max(0, (y - 4.42) / 1.92))
    hill += rise * (0.268 + 0.026 * sin(x * 3.2) + 0.021 * cos(x * 2.4 + y))
    return hill + ripple * min(1, max(0, (d - 0.015) / 0.045))


def here(x, y):
    return ORIGIN + x * RIGHT + y * BACK + UP * floor(x, y)


def soil(group):
    vs, faces = [], []
    cols = 118
    for i in range(139):
        y = 1.0 + 0.018 * i + 0.002 * max(0, i - 87) ** 2
        for j in range(cols):
            x = ((j - cols / 2) / cols) * (1.14 + 0.64 * y)
            vs.append(here(x, y))
            if i and j:
                k = len(vs) - 1
                faces.append((k - 1 - cols, k - cols, k, k - 1))
    name = "觅食地 · 暖土"
    ob = bpy.data.objects.new(name, mesh(name, vs, faces, shader(True)))
    group.objects.link(ob)
    opening_only(ob)


@lru_cache(maxsize=256)
def color(tone, gain):
    return tuple(c * gain for c in rgb(tone)[:3]) + (1.0,)


class Grasses:
    def __init__(self, collection):
        self.collection = collection
        self.material = shader()
        self.r = Random(2105)
        self.u, self.pick = self.r.uniform, self.r.choice
        self.vs, self.fs, self.colors = [], [], []

    def flush(self, name, sway=False):
        me = mesh(name, self.vs, self.fs, self.material)
        tint = me.color_attributes.new("秋色", "BYTE_COLOR", "POINT")
        tint.data.foreach_set("color", self.colors)
        obj = bpy.data.objects.new(name, me)
        self.collection.objects.link(obj)
        opening_only(obj)
        if sway:
            obj.shape_key_add(name="静止")
            breeze = obj.shape_key_add(name="微风")
            for i, p in enumerate(self.vs):
                z = max(0, p.z + 0.014)
                breeze.data[i].co = p + RIGHT * (
                    0.22 * z * z * (1 + 0.45 * sin(11 * p.x - 8 * p.y))
                )
            for f, k in ((1, 0.16), (9, 0.82), (16, 0.24)):
                breeze.value = k
                breeze.keyframe_insert("value", frame=f)
        self.vs, self.fs, self.colors = [], [], []

    def strip(self, path, side, shade, light=None):
        for j, (p, w) in enumerate(path):
            i = len(self.vs)
            self.vs.extend((p - w * side, p + w * side))
            value = 0.70 + 0.46 * j / (len(path) - 1)
            self.colors.extend(color(shade, value))
            self.colors.extend(color(light or shade, value))
            if j:
                self.fs.append((i - 2, i - 1, i + 1, i))

    def blade(self, p, length, angle, tilt, bend, width, shade):
        v = cos(angle) * RIGHT + sin(angle) * BACK
        side = sin(angle) * RIGHT - cos(angle) * BACK
        path = []
        for t in (0, 0.23, 0.45, 0.64, 0.82, 1):
            x = tilt * t + bend * t * t
            z = t - (0.06 + bend * 0.82) * t**3
            point = p + length * (UP * z + v * x)
            path.append((point, width * (1 - 0.985 * t**2)))
        self.strip(path, side, shade, self.pick(WHEAT))

    def grain(self, p, v, side, radius, shade):
        # A spindle with an off-centre ridge and tapered ends.
        normal = v.cross(side).normalized()
        start = len(self.vs)
        for j, (t, w) in enumerate(
            ((-0.5, 0.03), (-0.19, 1.0), (0.16, 0.91), (0.5, 0.025))
        ):
            for i, (a, b) in enumerate(
                ((1, 0), (0.38, 0.9), (-0.15, 0.67), (-1, 0), (0, -0.87))
            ):
                k = len(self.vs)
                self.vs.append(p + t * v + radius * w * (a * side + b * normal))
                self.colors.extend(color(shade, (0.85, 1.22, 0.69, 1, 0.71)[i]))
                if j:
                    n = start + j * 5 + (i + 1) % 5
                    self.fs.append((k - 5, n - 5, n, k))

    def plume(self, x, y, h, lean):
        # Arching stem, alternate glumes and the hair-thin awns catching light.
        root = here(x, y) - 0.003 * UP
        angle = self.u(-0.36, 0.36)
        side = (RIGHT + angle * BACK).normalized()

        def point(t):
            return root + h * (UP * (t - 0.16 * t**4) + side * (0.1 * t + lean * t * t))

        stem = [(point(i / 12), 0.00145 - 0.00078 * i / 12) for i in range(13)]
        self.strip(stem, RIGHT, "CA934D", "FAD785")
        count = self.r.randint(10, 19)
        offset = self.u(0.72, 0.80)
        for j in range(count):
            t = offset + (1 - offset) * j / count
            v = (point(t + 0.02) - point(t)).normalized()
            d = v.cross(BACK).normalized() * (1 if j % 2 else -1)
            seed = (v + d * self.u(0.32, 0.68)) * self.u(0.011, 0.019)
            p = point(t)
            self.grain(p + seed * 0.5, seed, d, 0.0032, self.pick(STRAW))
            self.strip(
                [(p + 0.8 * seed, 0.00066), (p + 1.75 * seed, 0.00023)], d, "FFDC8C"
            )

    def copse(self):
        # Broad, softly overlapping strata of dead grasses behind the birds.
        for _ in range(275):
            y = self.u(2.86, 5.45)
            x = self.u(-0.39, 0.39) * y
            size = (
                self.u(0.21, 0.55)
                * min(1, (y - 2.7) * 1.65)
                * (0.84 + 0.22 * sin(5 * x + 1.22))
            )
            for _ in range(9):
                p = here(x + self.u(-0.05, 0.05), y + self.u(-0.05, 0.05))
                self.blade(
                    p - 0.014 * UP,
                    size * self.u(0.6, 1.2),
                    self.u(0, tau),
                    self.u(0.01, 0.24),
                    self.u(0.10, 0.72),
                    self.u(0.0014, 0.0055),
                    self.pick(WHEAT),
                )
        before = self.r.getstate()
        for _ in range(190):
            y = self.u(3.24, 5.91)
            x = self.u(-0.36, 0.36) * y
            size = self.u(0.18, 0.39)
            for _ in range(8):
                p = here(x + self.u(-0.06, 0.06), y + self.u(-0.08, 0.08))
                self.blade(
                    p - 0.012 * UP,
                    size * self.u(0.55, 1.15),
                    self.u(0, tau),
                    self.u(0.09, 0.35),
                    self.u(0.12, 0.84),
                    self.u(0.002, 0.005),
                    self.pick(WHEAT),
                )
        for _ in range(78):
            y = self.u(5.6, 6.68)
            x = self.u(-0.38, 0.38) * y
            for _ in range(7):
                p = here(x + self.u(-0.1, 0.1), y + self.u(-0.1, 0.1))
                self.blade(
                    p - 0.021 * UP,
                    self.u(0.08, 0.23),
                    self.u(0, tau),
                    self.u(0.06, 0.4),
                    self.u(0.10, 0.52),
                    self.u(0.004, 0.011),
                    self.pick(BROWN + WHEAT),
                )
        self.r.setstate(before)
        self.flush("觅食地 · 远处草甸")

    def tufts(self):
        # Empty sightlines at the four beaks. Taller tussocks bracket the flock.
        for x, y, size in (
            (-0.59, 1.85, 0.31),
            (-0.71, 2.38, 0.4),
            (-0.53, 2.78, 0.28),
            (-0.29, 2.63, 0.16),
            (0.13, 2.42, 0.13),
            (0.73, 2.22, 0.23),
            (0.65, 1.92, 0.18),
            (0.95, 2.8, 0.40),
            (0.39, 1.52, 0.145),
            (-0.46, 1.53, 0.14),
            (0.21, 1.99, 0.11),
        ):
            for _ in range(8):
                a = x + self.u(-0.085, 0.085)
                b = y + self.u(-0.09, 0.09)
                length = size * self.u(0.35, 1.1)
                for _ in range(11):
                    p = here(a + self.u(-0.018, 0.018), b + self.u(-0.018, 0.018))
                    self.blade(
                        p - 0.004 * UP,
                        length * self.u(0.52, 1.2),
                        self.u(0, tau),
                        self.u(0.01, 0.48),
                        self.u(0.16, 0.86),
                        self.u(0.0008, 0.0031),
                        self.pick(WHEAT),
                    )
        for x, y, size, lean in (
            (-0.71, 2.41, 0.49, 0.25),
            (-0.62, 2.28, 0.44, -0.19),
            (-0.65, 2.31, 0.36, 0.22),
            (0.75, 2.6, 0.41, -0.34),
            (0.73, 2.5, 0.33, 0.14),
            (0.83, 2.74, 0.55, -0.27),
            (0.15, 2.83, 0.34, -0.18),
            (0.04, 2.91, 0.31, 0.32),
        ):
            self.plume(x, y, size, lean)
        self.flush("觅食地 · 草穗与枯叶", True)

    def leaf(self, x, y, length, angle, shade):
        # A folded blade with a raised midrib, rolled edges and a fine broken stem.
        v = (RIGHT * cos(angle) + BACK * sin(angle)).normalized()
        side = UP.cross(v)
        base = here(x, y) + 0.001 * UP
        roll = self.u(-0.32, 0.37)
        spine = []
        for j in range(17):
            t = j / 16
            w = max(0.01, sin(t**0.80 * tau / 2) ** 0.82) * (0.29 if j % 2 else 0.245)
            center = base + length * (
                t * v + 0.10 * t * t * side + (0.016 * sin(t * tau) + 0.098 * t**4) * UP
            )
            spine.append((center + 0.00075 * UP, 0.00075 * (1 - 0.91 * t)))
            for i, (u, h) in enumerate(
                ((-1, 0.44), (-0.49, 0.10), (0, 0.0), (0.45, 0.19), (1, 0.46))
            ):
                k = len(self.vs)
                p = center + length * w * (u * side + UP * (h + u * roll))
                dx, dy = (p - ORIGIN).dot(RIGHT), (p - ORIGIN).dot(BACK)
                p.z = max(p.z, ORIGIN.z + floor(dx, dy) + 0.0006)
                self.vs.append(p)
                self.colors.extend(color(shade, (0.89, 0.68, 0.57, 0.72, 1.01)[i]))
                if i and j:
                    self.fs.append((k - 6, k - 1, k, k - 5))
        self.strip([(base - v * 0.015 + UP * 0.004, 0.0008), *spine], side, "F1BF68")

    def scatter(self):
        u, pick = self.u, self.pick
        for j in range(1650):
            y = u(1.37, 3.12)
            x = y * u(-0.38, 0.38)
            d = min((x - a) ** 2 + (y - b) ** 2 for a, b in PERCHES)
            p = here(x, y)
            angle = u(0, tau)
            v = RIGHT * cos(angle) + BACK * sin(angle)
            side = v.cross(UP)
            if j < 1250:
                if d < 0.013 and j % 2:
                    continue
                length = u(0.01, 0.063)
                tip = p + v * length + UP * u(0.001, 0.009)
                self.strip(
                    [
                        (p, 0.0012),
                        (p.lerp(tip, 0.5) + UP * u(0.001, 0.005), 0.0014),
                        (tip, 0.00032),
                    ],
                    side,
                    pick(WHEAT + BROWN),
                )
            elif j < 1350 and d > 0.022:
                for _ in range(6):
                    self.blade(
                        p - 0.002 * UP,
                        u(0.024, 0.063),
                        u(0, tau),
                        u(0.30, 0.85),
                        u(0.35, 0.98),
                        u(0.0009, 0.0019),
                        pick(WHEAT),
                    )
            else:
                self.grain(
                    p + 0.0011 * UP,
                    v * u(0.004, 0.015),
                    side,
                    u(0.0015, 0.004),
                    pick(BROWN),
                )
        for x, y in (
            (-0.24, 1.7),
            (-0.40, 1.82),
            (-0.032, 1.93),
            (0.12, 2.24),
            (-0.35, 2.44),
            (0.37, 2.39),
        ):
            for _ in range(15):
                a, b = x + u(-0.105, 0.105), y + u(-0.09, 0.09)
                if min((a - i) ** 2 + (b - j) ** 2 for i, j in PERCHES) < 0.004:
                    continue
                theta = u(0, tau)
                v = RIGHT * cos(theta) + BACK * sin(theta)
                self.grain(
                    here(a, b) + 0.002 * UP,
                    v * u(0.007, 0.012),
                    UP.cross(v),
                    u(0.0019, 0.003),
                    pick(STRAW),
                )
        for leaf in (
            (-0.44, 1.72, 0.083, -0.24, "BD8449"),
            (-0.51, 2.17, 0.076, 0.53, "D77831"),
            (0.19, 1.69, 0.078, -0.73, "955029"),
            (0.38, 2.06, 0.068, 0.6, "C68C3D"),
            (0.25, 2.67, 0.056, 0.34, "BF671F"),
            (-0.36, 2.17, 0.058, -0.3, "EBAC4E"),
            (-0.29, 2.65, 0.104, 0.08, "D88D47"),
            (0.01, 1.49, 0.076, 0.48, "B78643"),
            (-0.07, 2.62, 0.087, -0.64, "B67434"),
        ):
            self.leaf(*leaf)
        self.flush("觅食地 · 散籽和碎草")


def build(collection, wide):
    for obj in wide:
        opening_only(obj, False)
    group = bpy.data.collections.new("草籽 · 第 1 至 15 帧")
    collection.children.link(group)
    soil(group)
    stems = Grasses(group)
    stems.copse()
    stems.tufts()
    stems.scatter()
