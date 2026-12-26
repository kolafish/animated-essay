"""A pair of irises on each character's convex corneas, independent of the eyelids."""

import numpy as np


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def mother_eye(x, y, d):
    """Fit both visible whites from the portrait UVs, excluding the eye liner."""
    u = (x - 503 + 0.063 * (y - 198)) / 0.464
    v = (y - 198 - 0.084 * (x - 503)) / 0.443
    # Restore the lid correction in the studio portrait projection.
    ax = (np.abs(u) - 89.0) * 0.967
    ay = v - 0.107 * (v - 1)
    top = np.interp(
        ax,
        [-46, -40, -34, -27, -18, -8, 4, 15, 25, 34, 41, 45],
        [18, 10, 2, -5, -10.7, -13, -14.3, -13.6, -11, -7, -1, 2],
    )
    bottom = np.interp(
        ax,
        [-46, -39, -31, -20, -10, 2, 14, 25, 35, 41, 45],
        [18, 13, 12, 12.6, 13.2, 12.9, 10.7, 8, 5, 3, 2],
    )
    mask = smooth((np.minimum(ay - top, bottom - ay) + 2.3) / 3.1)
    mask *= smooth((45.5 - abs(ax)) / 3.7) * smooth((-d - 70) / 25)
    coords = np.column_stack((0.475 * ax * np.sign(u), 0.48 * ay, mask))
    sky = (0.33 + 0.43 * smooth((ay - top) / 15)) * (
        1 - 0.47 * np.clip(ax / 45, -1, 1) ** 2
    )
    return coords, sky[:, None] * np.array([0.72, 0.61, 0.555])


def fit(obj, pos, mom=False):
    # The reference drawing looks to the right even when the head turns
    # left. Fit the two visible apertures separately in portrait coordinates.
    x, d, y = pos.T
    weights = np.zeros((len(x), 3))
    white = np.zeros_like(weights)
    for cx, cy, xx, upper, lower in (
        (
            440.5,
            218.6,
            [420, 424, 430, 437, 444, 451, 457, 461, 463],
            [217, 212.5, 210.6, 210.2, 211, 212, 216, 222, 227],
            [217, 221.2, 224.1, 226, 227.4, 227.6, 227.4, 227.7, 227],
        ),
        (
            539.5,
            227.7,
            [515, 520, 525, 531, 539, 547, 554, 560, 564],
            [233, 225, 221.7, 220.3, 220.2, 220.9, 223, 226, 231],
            [233, 234, 235, 236.3, 237.5, 237.6, 236.8, 234, 231],
        ),
    ):
        top, bottom = np.interp(x, xx, upper), np.interp(x, xx, lower)
        distance = np.minimum(y - top, bottom - y)
        factor = smooth((distance + 0.93) / 1.55) * smooth((-d - 70) / 25)
        factor *= smooth((x - xx[0]) / 2) * smooth((xx[-1] - x) / 2)
        # A collar of valid coordinates prevents interpolation to the
        # centre of the iris on the fine boundary between eye and skin.
        use = abs(x - cx) < 37
        weights[use] = np.stack([(x - cx)[use], (y - cy)[use], factor[use]], axis=1)
        light = (0.23 + 0.50 * smooth((y - top) / 8)) * (
            1 - 0.39 * ((x - cx) / 22) ** 2
        )
        white[use] = light[use, None] * np.array([0.72, 0.609, 0.545])
    if mom:
        weights, white = mother_eye(x, y, d)
    for field, data in (("眼球坐标", weights), ("巩膜", white)):
        attr = obj.data.attributes.new(field, "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", np.ascontiguousarray(data, dtype="f").ravel())


def iris(mat, mom):
    graph = mat.node_tree
    wire = graph.links.new
    p = next(n for n in graph.nodes if n.type == "BSDF_PRINCIPLED")
    skin = p.inputs["Base Color"].links[0].from_socket
    sinks = [l.to_socket for l in skin.links]

    def node(kind, x, y):
        n = graph.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    coords = node("Attribute", -2160, -620)
    coords.attribute_name = "眼球坐标"
    white = node("Attribute", -1020, -896)
    white.attribute_name = "巩膜"
    xyz = node("SeparateXYZ", -1900, -576)
    wire(coords.outputs["Vector"], xyz.inputs[0])
    flat = node("CombineXYZ", -1700, -600)
    for i in (0, 1):
        wire(xyz.outputs[i], flat.inputs[i])
    aim = node("VectorMath", -1490, -648)
    aim.operation = "SUBTRACT"
    aim.label = "注视方向"
    wire(flat.outputs[0], aim.inputs[0])

    def circle(x, y, name, center, colors):
        dist = node("VectorMath", x, y)
        dist.operation = "DISTANCE"
        wire(aim.outputs[0], dist.inputs[0])
        dist.inputs[1].default_value = center
        radius = node("Math", x + 190, y)
        radius.operation = "DIVIDE"
        radius.inputs[1].default_value = 11.35 if mom else 13.05
        wire(dist.outputs["Value"], radius.inputs[0])
        grad = node("ValToRGB", x + 390, y)
        grad.label = name
        grad.color_ramp.interpolation = "EASE"
        stops = grad.color_ramp.elements
        stops.remove(stops[-1])
        for i, (r, color) in enumerate(colors):
            stop = stops.new(r / 12) if i else stops[0]
            if mom and name == "虹膜与瞳孔":
                color = (*[c * k for c, k in zip(color, (2.65, 2.90, 1.96))], color[3])
            stop.color = color
        wire(radius.outputs[0], grad.inputs[0])
        return grad

    brown = circle(
        -1240,
        -470,
        "虹膜与瞳孔",
        (0, 0, 0),
        [
            (0, (0.006, 0.003, 0.004, 1)),
            (5.1, (0.009, 0.004, 0.004, 1)),
            (6.2, (0.043, 0.019, 0.011, 1)),
            (8.8, (0.064, 0.026, 0.018, 1)),
            (9.8, (0.021, 0.009, 0.007, 1)),
            (10.7, (0.009, 0.004, 0.003, 1)),
            (11.5, (0.021, 0.008, 0.004, 0)),
        ],
    )
    glint = circle(
        -1240,
        -1220,
        "角膜高光",
        (-3.0, -1.7, 0),
        [
            (0, (2.35, 2.26, 2.08, 1)),
            (1.65, (1.60, 1.69, 1.78, 0.94)),
            (2.65, (0.64, 0.68, 0.89, 0)),
        ],
    )

    def blend(x, y, a, b, f):
        m = node("MixRGB", x, y)
        for i, item in enumerate((f, a, b)):
            wire(item, m.inputs[i])
        return m.outputs[0]

    base = blend(
        -532, -589, white.outputs["Vector"], brown.outputs[0], brown.outputs[1]
    )
    ball = blend(-298, -637, base, glint.outputs[0], glint.outputs[1])
    glint2 = circle(
        -1240,
        -1640,
        "柔光",
        (3.2, 1.55, 0),
        [(0, (1.08, 0.94, 0.72, 0.88)), (1.87, (0.83, 0.8, 0.71, 0.0))],
    )
    ball = blend(-80, -820, ball, glint2.outputs[0], glint2.outputs[1])
    if mom:
        # A warm iris rim and soft natural shadow from the upper eyelid.
        light = node("MapRange", -440, -1500)
        wire(xyz.outputs[1], light.inputs[0])
        for socket, value in zip(light.inputs[1:5], (-6, 4, 0.51, 1.1)):
            socket.default_value = value
        shade = node("VectorMath", -235, -1430)
        shade.operation = "SCALE"
        wire(ball, shade.inputs[0])
        wire(light.outputs[0], shade.inputs["Scale"])
        ball = shade.outputs[0]
    surface = blend(-85, -697, skin, ball, xyz.outputs[2])
    for plug in sinks:
        wire(surface, plug)
    return aim.inputs[1]


def build(head, mom=False):
    mats = {
        c.data.materials[0]
        for c in head.children
        if c.name.startswith(("Cornea", "Portrait"))
    }
    targets = [iris(m, mom) for m in mats]

    def pose(f, x, z, meet):
        for target in targets:
            target.default_value = (
                ((4.08 + 3.45 * meet) * x, -1.52 - 1.87 * z + 1.65 * meet, 0)
                if mom
                else (1.05 + (6.24 + 3.75 * meet) * x, -0.35 - 2.1 * z - 0.88 * meet, 0)
            )
            target.keyframe_insert(data_path="default_value", frame=f)

    return pose
