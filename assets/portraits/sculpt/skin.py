"""Facial pigment in local millimetres, in the shader so it moves with the head."""

import numpy as np

from face_rig import Face
from face_rig.clay import rgb


def dots(ob, specs, color, title):
    tree = ob.active_material.node_tree

    def add(kind, x, y, label=""):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        n.label = label
        return n

    def wire(src, n, i):
        if isinstance(src, (float, int, list, tuple)):
            n.inputs[i].default_value = src
        else:
            tree.links.new(src, n.inputs[i])

    def math(kind, a, b, x, y):
        n = add("Math", x, y)
        n.operation = kind
        wire(a, n, 0)
        wire(b, n, 1)
        return n.outputs[0]

    ink = next(
        n for n in tree.nodes if n.type == "VERTEX_COLOR" and n.layer_name == "色彩"
    )
    target = [q.to_socket for q in ink.outputs[0].links]
    loc = add("TexCoord", -4100, -45, title).outputs["Object"]
    plane = add("VectorMath", -3830, -45)
    plane.operation = "MULTIPLY"
    wire(loc, plane, 0)
    wire((1000, 0, 1000), plane, 1)
    depth = add("SeparateXYZ", -3800, 270)
    wire(loc, depth, 0)
    front = math("LESS_THAN", depth.outputs[1], -0.060, -3560, 280)
    masks = []
    for j, (x, z, r, val) in enumerate(specs):
        y = -390 * j
        dist = add("VectorMath", -3470, y)
        dist.operation = "DISTANCE"
        wire(plane.outputs[0], dist, 0)
        wire((x, 0, z), dist, 1)
        a = add("MapRange", -3240, y)
        a.interpolation_type = "SMOOTHERSTEP"
        for k, b in enumerate((dist.outputs["Value"], 0.22 * r, 1.43 * r, val, 0.0)):
            wire(b, a, k)
        masks.append((a.outputs[0], y))
    col = -3010
    while len(masks) > 1:
        out = []
        for i in range(0, len(masks), 2):
            if i + 1 >= len(masks):
                out.append(masks[i])
                continue
            y = 0.5 * (masks[i][1] + masks[i + 1][1])
            out.append((math("MAXIMUM", masks[i][0], masks[i + 1][0], col, y), y))
        masks = out
        col += 210
    cover = math("MULTIPLY", front, masks[0][0], -1690, 20)
    mix = add("MixRGB", -560, 335, title)
    wire(cover, mix, 0)
    wire(ink.outputs[0], mix, 1)
    wire(rgb(color), mix, 2)
    for t in target:
        tree.links.new(mix.outputs[0], t)
    ob[title] = len(specs)


def apply(heads):
    a, b = (Face(h).shell for h in heads)
    # Irregular accents and faint neighbours tapering across the nose.
    freckles = [
        (-73, 10, 1.4, 0.31),
        (-63, 3, 1.68, 0.39),
        (-57, 11.4, 2.02, 0.39),
        (-46, 8, 1.12, 0.28),
        (-50, -1, 1.40, 0.25),
        (-32, 3, 1.3, 0.31),
        (-24, 10, 1.67, 0.33),
        (-10, 15, 1.22, 0.27),
        (-4, 9, 1.45, 0.28),
        (6, 12, 1.1, 0.26),
        (22, 7, 1.65, 0.26),
        (40, 11, 1.16, 0.23),
        (49, 1, 1.62, 0.35),
        (55, 8, 1.97, 0.37),
        (64, 5, 1.35, 0.34),
        (70, 11.6, 1.69, 0.35),
        (59, -4.5, 1.1, 0.26),
    ]
    dots(a, freckles, "8D472C", "浅雀斑")
    bumps = [(-26.0, 80.0, 3.20, 0.53), (4.5, 87.0, 2.40, 0.41)]
    dots(b, bumps, "C94F46", "额头两颗小痘")
    me = b.data
    p = np.empty((len(me.vertices), 3), "f")
    me.vertices.foreach_get("co", p.ravel())
    c = np.empty((len(p), 4), "f")
    me.color_attributes["色彩"].data.foreach_get("color", c.ravel())
    x, y, z = p.T * 1000
    for u, v, r, alpha in bumps:
        rr = ((x - u) ** 2 + (z - v) ** 2) / r**2
        p[:, 1] -= 0.00096 * np.exp(-rr * 0.91) * (y < -80)
        c += (
            0.20
            * (np.exp(-rr * 0.30) * (y < -80))[:, None]
            * (np.array(rgb("DF6A58")) - c)
        )
    me.vertices.foreach_set("co", p.ravel())
    me.color_attributes["色彩"].data.foreach_set("color", c.ravel())
    me.update()
