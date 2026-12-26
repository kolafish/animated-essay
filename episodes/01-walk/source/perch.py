"""Close-up winter bough for the crow, in metres. Local y=0 is the tree's midline."""

from itertools import pairwise
from math import cos, exp, pi, sin, sqrt, tau

import bpy
from mathutils import Vector
from studio import mat, rgb


# Apply the close-up geometry just for the insert, leaving the wide shots intact.
def gate(obj, close):
    for f, active in ((1, False), (361, True), (380, False)):
        obj.hide_render = obj.hide_viewport = active != close
        for prop in ("hide_render", "hide_viewport"):
            obj.keyframe_insert(data_path=prop, frame=f)


def bark():
    m = mat("Bark · 灰褐冬枝", "806856")
    m.cycles.emission_sampling = "NONE"
    t = m.node_tree
    t.nodes.clear()
    link = t.links.new

    def new(kind, x, y=0):
        n = t.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    grain = new("Attribute", -1990, 240)
    grain.attribute_name = "纹理"
    noise = new("TexNoise", -1720, 320)
    link(grain.outputs["Vector"], noise.inputs["Vector"])
    for k, v in (
        ("Scale", 41),
        ("Detail", 3.6),
        ("Roughness", 0.61),
        ("Distortion", 0.26),
    ):
        noise.inputs[k].default_value = v
    flakes = new("ValToRGB", -850, 270)
    link(noise.outputs[0], flakes.inputs[0])
    ramp = flakes.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (p, c) in enumerate(
        (
            (0.21, "453328"),
            (0.35, "60493b"),
            (0.43, "776050"),
            (0.54, "877260"),
            (0.64, "968677"),
            (0.79, "b0a18a"),
        )
    ):
        e = ramp.elements.new(p) if i else ramp.elements[0]
        e.position = p
        e.color = rgb(c)
    # A separate set of narrow ridges follows the grain. Fissures fragment
    # as they turn through the larger knots; the cylinder has no UV seam.
    seams = new("TexVoronoi", -1120, -130)
    seams.feature = "DISTANCE_TO_EDGE"
    fibers = new("VectorMath", -1740, -260)
    fibers.operation = "MULTIPLY"
    fibers.inputs[1].default_value = (0.49, 1.35, 1.35)
    link(grain.outputs["Vector"], fibers.inputs[0])
    warp = new("VectorMath", -1460, -40)
    warp.operation = "MULTIPLY_ADD"
    link(noise.outputs["Color"], warp.inputs[0])
    warp.inputs[1].default_value = (0.008, 0.013, 0.013)
    link(fibers.outputs[0], warp.inputs[2])
    link(warp.outputs[0], seams.inputs["Vector"])

    seams.inputs["Scale"].default_value = 62.5
    seams.inputs["Detail"].default_value = 1.35
    seams.inputs["Roughness"].default_value = 0.42
    ridges = new("MapRange", -880, -340)
    link(seams.outputs["Distance"], ridges.inputs[0])
    ridges.inputs[1].default_value = 0.004
    ridges.inputs[2].default_value = 0.076
    ridges.inputs[3].default_value = 0.59
    ridges.inputs[4].default_value = 0.93
    chipped = new("Math", -665, -330)
    chipped.operation = "MULTIPLY"
    link(noise.outputs[0], chipped.inputs[0])
    link(ridges.outputs[0], chipped.inputs[1])
    emboss = new("Bump", -460, -360)
    link(chipped.outputs[0], emboss.inputs["Height"])
    emboss.inputs["Strength"].default_value = 0.39
    emboss.inputs["Distance"].default_value = 0.004
    a = new("VectorMath", -500, -30)
    a.operation = "DOT_PRODUCT"
    link(emboss.outputs[0], a.inputs[0])
    a.inputs[1].default_value = (-0.15, -0.5, 0.86)
    light = new("Math", -270, -30)
    light.operation = "MULTIPLY_ADD"
    link(a.outputs["Value"], light.inputs[0])
    light.inputs[1].default_value = 0.33
    light.inputs[2].default_value = 0.48
    scars = new("Attribute", -700, 550)
    scars.attribute_name = "节疤"
    base = new("VectorMath", -450, 320)
    base.operation = "SCALE"
    link(flakes.outputs[0], base.inputs[0])
    flakes_value = new("Math", -640, 740)
    flakes_value.operation = "MULTIPLY"
    link(scars.outputs["Fac"], flakes_value.inputs[0])
    link(ridges.outputs[0], flakes_value.inputs[1])
    link(flakes_value.outputs[0], base.inputs["Scale"])
    ao = new("AmbientOcclusion", -450, 650)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.026
    contact = new("MapRange", -230, 630)
    link(ao.outputs["AO"], contact.inputs[0])
    contact.inputs[3].default_value = 0.25
    albedo = new("VectorMath", -15, 350)
    albedo.operation = "SCALE"
    link(base.outputs[0], albedo.inputs[0])
    link(contact.outputs[0], albedo.inputs["Scale"])
    fill = new("Emission", 230, 300)
    link(albedo.outputs[0], fill.inputs[0])
    link(light.outputs[0], fill.inputs[1])
    direct = new("VectorMath", 15, 0)
    direct.operation = "SCALE"
    link(albedo.outputs[0], direct.inputs[0])
    direct.inputs["Scale"].default_value = 0.17
    diff = new("BsdfDiffuse", 240, 0)
    link(direct.outputs[0], diff.inputs[0])
    link(emboss.outputs[0], diff.inputs["Normal"])
    add = new("AddShader", 490, 180)
    link(fill.outputs[0], add.inputs[0])
    link(diff.outputs[0], add.inputs[1])
    link(add.outputs[0], new("OutputMaterial", 690, 180).inputs[0])
    return m


def rings(points, step):
    p = list(map(Vector, points))
    for i, (a, b) in enumerate(pairwise(p)):
        before = p[max(0, i - 1)]
        after = p[min(len(p) - 1, i + 2)]
        count = max(4, round((a - b).length / step))
        for j in range(count):
            s = j / count
            yield (
                a
                + (b - a) * s * s * (3 - 2 * s)
                + (b - before) * (0.5 * s * (1 - s) ** 2)
                - (after - a) * (0.5 * s * s * (1 - s))
            )
    yield p[-1]


def build(collection, wide, y):
    gate(wide, False)
    pts, faces, grain, value = [], [], [], []

    def limb(controls, n=18, main=False, shade=1.0):
        curve = list(rings(controls, 0.003 if main else 0.009))
        axis = Vector((0, -1, 0))
        length = 0.0
        first = len(pts)
        prev = curve[0].xyz
        for i, row in enumerate(curve):
            x, dy, z, r = row
            center = Vector((x, dy, z))
            slope = (
                curve[min(len(curve) - 1, i + 1)] - curve[max(0, i - 1)]
            ).xyz.normalized()
            # Use circular, vertical sections under both feet. The talons
            # follow this same radius, with three digits ahead and one behind.
            freedom = 1.0
            if main:
                freedom = min(1, max(0, (abs(x + 1.1) - 0.078) / 0.068))
                freedom = freedom**2 * (3 - 2 * freedom)
                center.y *= freedom
                center.z = freedom * z + (1 - freedom) * (
                    2.495 + (x + 1.1) * (0.005 / 0.45 if x < -1.1 else 0.01 / 0.36)
                )
                r = freedom * r + (1 - freedom) * (0.055 - (x + 1.1) / 30)
                slope = Vector((1, 0, 0)).lerp(slope, freedom).normalized()
            if i:
                length += (center - prev).length
            prev = center
            cross = slope.cross(axis).normalized()
            axis = cross.cross(slope)
            off = len(pts)
            for j in range(n):
                a = tau * j / n
                sa, ca = sin(a), cos(a)
                u = length
                fold = (
                    0.029 * sin(4 * a + 8 * u)
                    + 0.022 * cos(7 * a - 13 * u)
                    + 0.013 * cos(13 * a + 15 * u)
                    + 0.008 * sin(21 * a + 29 * u)
                )
                h = 0
                dark = shade
                if main:
                    for cx, ang, w, d in (
                        (-1.398, -0.47, 0.034, 0.022),
                        (-0.887, -0.44, 0.024, 0.011),
                        (-1.553, -1.19, 0.017, 0.010),
                    ):
                        if abs(x - cx) > w * 2.5:
                            continue
                        da = (a - ang + pi) % tau - pi
                        q = sqrt(((x - cx) / w) ** 2 + (da * r / d) ** 2)
                        if q > 2.5:
                            continue
                        q *= 1 + 0.055 * cos(5 * a + x * 100)
                        ridge = exp(-(((q - 0.88) / 0.22) ** 2))
                        pit = exp(-((q / 0.52) ** 2))
                        h += d * (0.25 * ridge - 0.28 * pit)
                        dark *= (
                            1
                            + 0.12 * ridge
                            - 0.69 * pit
                            - 0.20 * exp(-(((q - 1.24) / 0.17) ** 2))
                        )
                        u += 0.018 * exp(-q * q)
                rr = r * (1 + fold * freedom) + h
                pts.append(tuple(center + rr * (axis * ca + cross * sa)))
                grain.extend(
                    (
                        u * 0.20,
                        ca * r + 0.002 * sin(u * 48 + 3 * sa),
                        sa * r + 0.003 * cos(39 * u + 4 * ca),
                    )
                )
                value.append(dark)
                if i:
                    a0, b0 = off + j, off + (j + 1) % n
                    faces.append((a0 - n, b0 - n, b0, a0))
        faces.extend(
            (tuple(range(first + n - 1, first - 1, -1)), tuple(range(off, off + n)))
        )

    limb(
        [
            (-2.2286, 0, 2.02, 0.14),
            (-1.899, 0, 2.32, 0.104),
            (-1.69, 0.005, 2.447, 0.087),
            (-1.55, 0, 2.49, 0.072),
            (-1.408, -0.005, 2.5, 0.069),
            (-1.265, 0.004, 2.49, 0.059),
            (-1.1, 0, 2.495, 0.055),
            (-0.936, 0.003, 2.5, 0.05),
            (-0.845, -0.005, 2.493, 0.048),
            (-0.74, 0, 2.505, 0.045),
            (-0.606, 0.006, 2.561, 0.031),
            (-0.43, 0, 2.64, 0.023),
            (-0.21, 0, 2.67, 0.005),
        ],
        100,
        True,
    )
    # The live fork behind the bird, and a slender shoot pointing towards camera.
    limb(
        [
            (-0.74, 0, 2.51, 0.031),
            (-0.696, -0.040, 2.526, 0.026),
            (-0.623, -0.111, 2.553, 0.017),
            (-0.543, -0.244, 2.612, 0.010),
            (-0.508, -0.305, 2.629, 0.006),
            (-0.448, -0.368, 2.671, 0.0015),
        ],
        36,
    )
    limb(
        [
            (-0.543, -0.244, 2.612, 0.006),
            (-0.503, -0.266, 2.612, 0.004),
            (-0.465, -0.274, 2.628, 0.001),
        ]
    )
    limb(
        [
            (-1.69, 0, 2.45, 0.042),
            (-1.536, 0.158, 2.526, 0.028),
            (-1.38, 0.293, 2.635, 0.019),
            (-1.313, 0.476, 2.763, 0.011),
            (-1.282, 0.572, 2.868, 0.008),
            (-1.28, 0.645, 2.994, 0.005),
            (-1.272, 0.687, 3.13, 0.001),
        ],
        22,
    )
    limb(
        [
            (-1.38, 0.293, 2.635, 0.015),
            (-1.313, 0.257, 2.767, 0.011),
            (-1.274, 0.233, 2.911, 0.007),
            (-1.262, 0.23, 3.063, 0.002),
        ]
    )
    # A bare, pencil-thin, bifurcated winter shoot on the far shoulder.
    limb(
        [
            (-1.54, 0.035, 2.514, 0.013),
            (-1.582, 0.044, 2.551, 0.007),
            (-1.611, 0.049, 2.566, 0.006),
            (-1.648, 0.049, 2.6, 0.0024),
            (-1.681, 0.065, 2.619, 0.0011),
        ],
        16,
        shade=0.76,
    )
    limb(
        [
            (-1.611, 0.049, 2.566, 0.004),
            (-1.64, 0.04, 2.569, 0.003),
            (-1.675, 0.031, 2.581, 0.001),
        ],
        12,
        shade=0.76,
    )
    me = bpy.data.meshes.new("冬日奥森 · 枯枝与节疤")
    me.from_pydata(pts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.attributes.new("纹理", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", grain)
    me.attributes.new("节疤", "FLOAT", "POINT").data.foreach_set("value", value)
    me.materials.append(bark())
    me.update()
    obj = bpy.data.objects.new("乌鸦 · 冬日栖枝", me)
    obj.location.y = y
    collection.objects.link(obj)
    gate(obj, True)
