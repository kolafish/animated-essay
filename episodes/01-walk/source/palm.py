"""Palm flexion folds in undeformed hand coordinates, in millimetres."""


def detail(node, wire, skin, normal):
    coords = node("Attribute", -3290, 820, attribute_name="掌纹坐标")
    xyz = node("SeparateXYZ", -3060, 1020)
    wire(coords.outputs["Vector"], xyz.inputs[0])
    x, y, z = xyz.outputs

    def math(op, *args, limit=False):
        # Lay out nodes by dependency depth, with one row per expression.
        inputs = [a for a in args if hasattr(a, "node")]
        col = max(a.node.location.x for a in inputs) + 164
        n = node("Math", col, rows.get(col, -210), operation=op, use_clamp=limit)
        rows[col] = n.location.y - 88
        n.hide = True
        for i, v in enumerate(args):
            if hasattr(v, "node"):
                wire(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    rows = {}

    # Cross-palmar and thenar creases are tapered parabola segments. Their
    # colour and relief soften independently, to keep the palm supple.
    def fold(u, v, center, span, level, slope, curvature, thickness, depth):
        t = math("MULTIPLY_ADD", u, 1 / span, -center / span)
        gate = math("MULTIPLY_ADD", t, math("MULTIPLY", t, -1), 1, limit=True)
        curve = math(
            "MULTIPLY_ADD", t, math("MULTIPLY_ADD", t, curvature, slope), level
        )
        dist = math("SUBTRACT", v, curve)
        delta = math("MULTIPLY", dist, 1 / thickness)
        d2 = math("MULTIPLY_ADD", delta, delta, 1)
        return math("DIVIDE", math("MULTIPLY", gate, depth), d2)

    folds = [
        fold(x, z, 8, 32, 57, -4.7, 5.0, 0.67, 0.68),
        fold(x, z, -4, 32, 47, -10.4, 1.9, 0.62, 0.65),
        fold(z, x, 32, 27, -6, -9.6, -11.2, 0.78, 0.74),
        fold(x, z, 0, 22, 6.2, -0.08, 2.45, 0.54, 0.48),
        fold(z, x, 29, 16, 6.8, 1.4, 2.3, 0.50, 0.24),
    ]
    lines = folds[0]
    for value in folds[1:]:
        lines = math("MAXIMUM", lines, value)
    palm = math("MULTIPLY_ADD", y, -0.16, -0.55, limit=True)
    mask = math("MULTIPLY", palm, lines)
    grain = node("TexNoise", -2760, 1240)
    wire(coords.outputs["Vector"], grain.inputs["Vector"])
    grain.inputs["Scale"].default_value = 1.17
    grain.inputs["Detail"].default_value = 2.7
    relief = math("MULTIPLY_ADD", grain.outputs["Fac"], -0.19, mask)
    bump = node("Bump", -780, -430)
    bump.invert = True
    bump.inputs["Distance"].default_value = 0.00068
    bump.inputs["Strength"].default_value = 0.51
    wire(relief, bump.inputs["Height"])
    wire(normal, bump.inputs["Normal"])
    wash = node("MixRGB", -900, 850, blend_type="MULTIPLY")
    wire(mask, wash.inputs[0])
    wire(skin, wash.inputs[1])
    wash.inputs[2].default_value = (0.77, 0.40, 0.35, 1)
    return wash.outputs[0], bump.outputs["Normal"]
