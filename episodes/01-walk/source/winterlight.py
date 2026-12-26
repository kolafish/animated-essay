"""Direct sunlight and sky reflections on the portrait cast in the winter park."""

import bpy
import numpy as np
from film import shader
from mathutils import Vector


def groom():
    """Recover lengthwise tangents from each lock's intrinsic Fiber coordinates."""
    count = 0
    for me in bpy.data.meshes:
        hair = me.attributes.get("Fiber")
        if not hair or not me.users or me.attributes.get("StrandAxis"):
            continue
        n = len(me.vertices)
        fiber, point = np.empty((2, n, 3), dtype=np.float32)
        hair.data.foreach_get("vector", fiber.ravel())
        me.vertices.foreach_get("co", point.ravel())
        edges = np.empty((len(me.edges), 2), np.int32)
        me.edges.foreach_get("vertices", edges.ravel())
        a, b = edges.T
        dz = fiber[b, 2] - fiber[a, 2]
        lanes = np.abs(dz) > 1.0e-6
        a, b = a[lanes], b[lanes]
        step = (point[b] - point[a]) * np.sign(dz[lanes, None])
        step /= np.maximum(np.linalg.norm(step, axis=1, keepdims=True), 1.0e-8)
        axis = np.zeros_like(point)
        for ids in (a, b):
            np.add.at(axis, ids, step)
        length = np.linalg.norm(axis, axis=1, keepdims=True)
        axis /= np.maximum(length, 1.0e-8)
        axis[length[:, 0] < 1.0e-8] = (0, 0, -1)
        me.attributes.new("StrandAxis", "FLOAT_VECTOR", "POINT").data.foreach_set(
            "vector", axis.ravel()
        )
        me.update()
        count += n
    print("Fibres oriented", count)
    assert count


def portrait(m):
    """A camera-dependent sky softbox and a narrow sun lobe across the curls."""
    tree = m.node_tree
    p = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    surface = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    material = p.inputs["Base Color"]
    node, wire = shader(tree)
    mom = m.name.startswith("M •")
    hair = "tresses" in m.name
    neck = "parkas" in m.name and m.name.endswith(("e5ac8b", "e39e7a"))
    face = "heads" in m.name or neck
    eyes = "eyes" in m.name
    white = "parkas" in m.name and mom
    tree.nodes.active = p

    def plug(a, slot):
        if hasattr(a, "node"):
            wire(a, slot)
        else:
            slot.default_value = a

    def math(op, a, b, x, y, clamp=False):
        q = node("Math", x, y, operation=op, use_clamp=clamp)
        plug(a, q.inputs[0])
        plug(b, q.inputs[1])
        return q.outputs[0]

    def vec(op, a, b, x, y):
        q = node("VectorMath", x, y, operation=op)
        plug(a, q.inputs[0])
        if b is not None:
            plug(b, q.inputs["Scale" if op == "SCALE" else 1])
        return q.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def dot(a, b, x, y):
        return vec("DOT_PRODUCT", a, b, x, y)

    def norm(v):
        return tuple(Vector(v).normalized())

    def half(sun, y):
        return vec("NORMALIZE", vec("ADD", view, norm(sun), 1000, y), None, 1190, y)

    def unit(a, exponent, x, y):
        return math("POWER", math("MAXIMUM", a, 0.0, x, y), exponent, x + 180, y)

    pigment = (
        material.links[0].from_socket
        if material.is_linked
        else tuple(material.default_value[:3])
    )
    if "heads • face" in m.name or neck:
        # Apply the finish before the animated iris and lash shaders. The
        # neck texture already contains a dark chin shadow, so let the 3D
        # jaw do most of the occluding as the child lifts his head.
        wash = node("MixRGB", 355, 930)
        wash.label = "柔肤与颈部反光"
        plug(pigment, wash.inputs[1])
        if neck:
            wash.inputs[0].default_value = 0.48 if mom else 0.67
            wash.inputs[2].default_value = (
                (0.81, 0.41, 0.30, 1) if mom else (0.75, 0.35, 0.22, 1)
            )
        else:
            glaze = node("VertexColor", 120, 1060, layer_name="柔肤")
            wire(glaze.outputs["Alpha"], wash.inputs[0])
            wire(glaze.outputs["Color"], wash.inputs[2])
        pigment = wash.outputs[0]
        wire(pigment, material)
    geom = node("NewGeometry", 530, 700)
    normal = geom.outputs["Normal"]
    view = geom.outputs["Incoming"]
    # Cool skylight in the shade. Warm direct light is evaluated by Cycles:
    # tree shadows, sleeve creases and overlapping locks all occlude it.
    sun = norm((-0.81, -0.75, 1.0))
    hemi = dot(normal, norm((0.30, -0.60, 0.91)), 825, 860)
    b, k = (0.32, 0.16) if hair else (0.757, 0.126) if face else (0.485, 0.23)
    ambient = math("ADD", math("MULTIPLY", hemi, k, 1020, 875), b, 1220, 875)
    if face or hair:
        ao = node("AmbientOcclusion", 880, 1325)
        ao.samples = 3
        ao.inputs["Distance"].default_value = 0.018 if face else 0.041
        shadow = math(
            "MULTIPLY_ADD", ao.outputs["AO"], 0.24 if hair else 0.095, 1090, 1325
        )
        shadow.node.inputs[2].default_value = 0.76 if hair else 0.905
        ambient = math("MULTIPLY", ambient, shadow, 1450, 1050)
    tint = (
        (1.1, 0.90, 0.82)
        if hair and mom
        else (0.89, 0.95, 1.1)
        if not face
        else (1.02, 0.985, 1.024)
    )
    tinted = vec("MULTIPLY", pigment, tint, 830, 434)
    fill = vec("SCALE", tinted, ambient, 1690, 790)
    weight = 0.185 if face else 0.48 if hair else 0.382 if white else 0.46
    direct = vec("SCALE", pigment, weight, 1735, 370)
    diffuse = node("BsdfDiffuse", 2180, 410)
    wire(direct, diffuse.inputs[0])

    # Thin strip of warm backlight across the silhouette facing the open park.
    edge = math("SUBTRACT", 1.0, dot(normal, view, 1090, 15), 1280, 15, True)
    edge = math("POWER", edge, 2.1, 1480, 15)
    rim = unit(dot(normal, norm((0.98, 0.42, 0.55)), 1260, -195), 1.3, 1460, -195)
    strength = math("MULTIPLY", edge, rim, 1885, 0)
    color = (
        ((0.29, 0.147, 0.056) if mom else (0.069, 0.056, 0.041))
        if hair
        else (0.19, 0.094, 0.041)
        if face
        else (0.30, 0.225, 0.14)
        if white
        else (0.13, 0.116, 0.102)
    )
    if hair:
        coverage = math("MULTIPLY_ADD", ao.outputs["AO"], 0.67, 1570, 1510)
        coverage.node.inputs[2].default_value = 0.33
        strength = math("MULTIPLY", strength, coverage, 1980, -310)
    rimlight = vec("SCALE", color, strength, 2100, -60)
    total = vec("ADD", fill, rimlight, 2360, 850)

    if hair:
        strand = node("Attribute", 420, -760)
        strand.attribute_name = "StrandAxis"
        world = node(
            "VectorTransform",
            620,
            -760,
            vector_type="VECTOR",
            convert_from="OBJECT",
            convert_to="WORLD",
        )
        wire(strand.outputs["Vector"], world.inputs["Vector"])
        axis = vec("NORMALIZE", world.outputs[0], None, 880, -810)
        texture = next(n for n in tree.nodes if n.type == "TEX_NOISE")
        grain = math("MULTIPLY_ADD", texture.outputs["Fac"], 1.17, 1580, -600)
        grain.node.inputs[2].default_value = 0.40
        # Kajiya–Kay lobes. The specular band runs across each fibre, never
        # through it, and moves across the curls when the head turns.
        bump = next(n for n in tree.nodes if n.type == "BUMP")
        bump.inputs["Strength"].default_value = 0.15
        bump.inputs["Distance"].default_value = 0.00036
        wire(bump.outputs["Normal"], diffuse.inputs["Normal"])

        def band(light, offset, sharpness, falloff, color, y):
            h = half(light, y)
            along = math("ADD", dot(axis, h, 1410, y), offset, 1620, y)
            sine2 = math(
                "SUBTRACT", 1.0, math("MULTIPLY", along, along, 1820, y), 2010, y, True
            )
            reflection = math("POWER", sine2, sharpness, 2200, y)
            side = unit(
                dot(bump.outputs["Normal"], h, 1605, y - 210), falloff, 1820, y - 210
            )
            glint = math("MULTIPLY", reflection, side, 2400, y - 90)
            glint = math("MULTIPLY", glint, grain, 2590, y - 90)
            return vec("SCALE", color, glint, 2790, y - 90)

        sunref = band(
            sun,
            0.035,
            58.0,
            6.5,
            (0.395, 0.268, 0.168) if mom else (0.096, 0.079, 0.065),
            -1030,
        )
        sky = band(
            (0.75, -0.28, 0.84),
            -0.073,
            27.0,
            5.0,
            (0.142, 0.117, 0.109) if mom else (0.033, 0.032, 0.047),
            -1550,
        )
        bloom = vec("ADD", sunref, sky, 3040, -960)
        bloom = vec("SCALE", bloom, coverage, 3150, -1200)
        total = vec("ADD", total, bloom, 3270, 790)
    else:
        h = half(sun, -640)
        factor = unit(dot(normal, h, 1420, -620), 25 if face else 36, 1670, -620)
        amount = 0.036 if face else 0.064 if white else 0.019
        if eyes:
            amount = 0.105
        color = vec("SCALE", (amount, 0.88 * amount, 0.78 * amount), factor, 2150, -600)
        total = vec("ADD", total, color, 2680, 655)
    fill_shader = node("Emission", 3480, 735)
    wire(total, fill_shader.inputs[0])
    blend = node("AddShader", 3680, 535)
    wire(fill_shader.outputs[0], blend.inputs[0])
    wire(diffuse.outputs[0], blend.inputs[1])
    surface.location = (3890, 510)
    wire(blend.outputs[0], surface.inputs[0])
    m.cycles.emission_sampling = "NONE"
