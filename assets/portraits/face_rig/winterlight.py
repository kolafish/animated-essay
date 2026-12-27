"""Direct sunlight and sky reflections on the portrait cast in the winter park."""

from mathutils import Vector


def shader(tree):
    def node(kind, x, y, **props):
        obj = tree.nodes.new("ShaderNode" + kind)
        obj.location = (x, y)
        for name, value in props.items():
            setattr(obj, name, value)
        return obj

    return node, tree.links.new


def portrait(m):
    """Cool sky fill and a broad, soft reflection on sculpted clay."""
    if m.get("冬日柔光"):
        return
    tree = m.node_tree
    p = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    surface = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    material = p.inputs["Base Color"]
    node, wire = shader(tree)
    mom = m.name.startswith("M •")
    hair = "tresses" in m.name
    neck = "parkas" in m.name and m.name.endswith(("e5ac8b", "e39e7a"))
    gold = "• gold •" in m.name
    clay = "heads" in m.name
    face = clay or neck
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
    if neck:
        wash = node("MixRGB", 355, 930)
        wash.label = "颈部反光"
        plug(pigment, wash.inputs[1])
        wash.inputs[0].default_value = 0.48 if mom else 0.67
        wash.inputs[2].default_value = (
            (0.81, 0.41, 0.30, 1) if mom else (0.75, 0.35, 0.22, 1)
        )
        pigment = wash.outputs[0]
        wire(pigment, material)
    geom = node("NewGeometry", 530, 700)
    normal = geom.outputs["Normal"]
    view = geom.outputs["Incoming"]
    # Cool skylight in the shade. Warm direct light is evaluated by Cycles:
    # tree shadows, sleeve creases and overlapping locks all occlude it.
    sun = norm((-0.81, -0.75, 1.0))
    hemi = dot(normal, norm((0.30, -0.60, 0.91)), 825, 860)
    b, k = (0.54, 0.23) if hair else (0.757, 0.126) if face else (0.485, 0.23)
    if clay:
        # Directional softbox for the untextured skin. Keep the same sun
        # and backlight as the hair, but roll off the jaw and temples.
        hemi = dot(normal, norm((-0.36, -0.66, 0.85)), 820, 1120)
        b, k = (0.62, 0.27) if eyes else (0.595, 0.315)
    ambient = math("ADD", math("MULTIPLY", hemi, k, 1020, 875), b, 1220, 875)
    if face or hair:
        ao = node("AmbientOcclusion", 880, 1325)
        ao.samples = 3
        ao.inputs["Distance"].default_value = 0.018 if face else 0.041
        shadow = math(
            "MULTIPLY_ADD",
            ao.outputs["AO"],
            0.24 if hair else 0.42 if eyes else 0.21 if clay else 0.095,
            1090,
            1325,
        )
        shadow.node.inputs[2].default_value = (
            0.76 if hair else 0.58 if eyes else 0.79 if clay else 0.905
        )
        ambient = math("MULTIPLY", ambient, shadow, 1450, 1050)
    tint = (
        (1.025, 0.96, 0.97)
        if hair and mom
        else (0.83, 0.94, 1.16)
        if not face
        else (1.02, 0.985, 1.024)
    )
    tinted = vec("MULTIPLY", pigment, tint, 830, 434)
    fill = vec("SCALE", tinted, ambient, 1690, 790)
    weight = (
        0.19 if clay else 0.185 if face else 0.36 if hair else 0.382 if white else 0.46
    )
    direct = vec("SCALE", pigment, weight, 1735, 370)
    diffuse = node("BsdfDiffuse", 2180, 410)
    wire(direct, diffuse.inputs[0])

    # The low sun skims the open side of the hair and outerwear. Restrict
    # the wider lobe to these surfaces so skin and jewellery keep their fill.
    coat = "parkas" in m.name and m.name.endswith(("e9e3e5", "2e314c", "f4d4a4"))
    sunlit = hair or coat
    edge = math("SUBTRACT", 1.0, dot(normal, view, 1090, 15), 1280, 15, True)
    edge = math("POWER", edge, 1.48 if sunlit else 2.1, 1480, 15)
    rim = unit(
        dot(normal, norm((0.98, 0.42, 0.55)), 1260, -195),
        1.05 if sunlit else 1.3,
        1460,
        -195,
    )
    strength = math("MULTIPLY", edge, rim, 1885, 0)
    color = (
        ((0.56, 0.275, 0.08) if mom else (0.36, 0.174, 0.058))
        if hair
        else ((0.74, 0.41, 0.123) if mom else (0.26, 0.15, 0.073))
        if coat
        else (0.245, 0.113, 0.041)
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

    if gold:
        # The reflected horizon bends across the broad face of the gold ribbon.
        # Preserve a honey-coloured edge as the band turns away from camera.
        facing = dot(normal, view, 840, -1100)
        grazing = math("SUBTRACT", 1.0, facing, 1050, -1100, True)
        glow = math("POWER", grazing, 2, 1280, -1100)
        glint = vec("SCALE", (0.72, 0.48, 0.16), glow, 1660, -1100)
        reflection = dot(normal, norm((0.25, -0.25, 1)), 840, -1360)
        horizon = math("MULTIPLY", reflection, reflection, 1050, -1360)
        horizon = math("MULTIPLY_ADD", horizon, 1.2, 1240, -1360, True)
        horizon.node.inputs[2].default_value = 0.39
        total = vec("ADD", vec("SCALE", total, horizon, 2440, 500), glint, 2630, 480)

    # One soft lobe across each mass. No strand attributes, image or bump.
    h = half(sun, -640)
    power = 9 if hair else 65 if gold else 25 if face else 36
    factor = unit(dot(normal, h, 1420, -620), power, 1670, -620)
    if hair:
        amount = 0.052 if mom else 0.032
        factor = math("MULTIPLY", factor, coverage, 1900, -610)
    else:
        amount = (
            1.15
            if gold
            else 0.04
            if eyes
            else 0.036
            if face
            else 0.064
            if white
            else 0.019
        )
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
    m["冬日柔光"] = True
