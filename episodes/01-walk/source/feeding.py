"""The close-up flock. Local sculpt coordinates in mm, facing -Y."""

from math import cos, pi, sin
from random import Random

from crow import loft, orb, skin, spline, surface
from mathutils import Vector as V
from studio import group, key, rgb, wire


def ramp(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def dye(h):
    return V(rgb(h)[:3])


def paint(obj, colors):
    color = obj.data.color_attributes.new("冬羽", "FLOAT_COLOR", "POINT")
    flat = [v for c in colors for v in (*c, 1)]
    color.data.foreach_set("color", flat)
    return obj


def palette():
    mats = {}
    for name, ink, light, gloss in (
        ("down", "bf8d63", "6b5246", 6),
        ("rim", "49302a", "50352b", 8),
        ("iris", "783f21", "453038", 8),
        ("pupil", "100f16", "2f3a52", 17),
        ("spark", "fffcf0", "ffffff", 1),
        ("bill", "292333", "56546b", 8),
        ("tip", "171623", "302638", 7),
        ("seam", "b48455", "975936", 4),
        ("tarsus", "824836", "693e34", 7),
        ("azure", "302c39", "544155", 7),
        ("grain", "e4ba70", "d6ad72", 6),
        ("ridge", "a76d40", "744c2f", 8),
        ("shaft", "ae8461", "8f694b", 9),
        ("silver", "80afcd", "6692ae", 6),
    ):
        m = surface(
            "body" if name == "down" else name, ink, light, gloss, name == "spark"
        )
        m.name = "Songbird · " + name
        mats[name] = m
    # Soft plumage boundaries and light feather grain follow the deformed model.
    tree = mats["down"].node_tree
    color = tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "冬羽"
    color.location = -160, 640
    fill = next(
        n
        for n in tree.nodes
        if n.type == "VECT_MATH"
        and n.operation == "SCALE"
        and not n.inputs[0].is_linked
        and n.inputs["Scale"].links[0].from_node.operation == "MULTIPLY_ADD"
    )
    tree.links.new(color.outputs["Color"], fill.inputs[0])
    sun = next(n for n in tree.nodes if n.type == "BSDF_DIFFUSE")
    mix = tree.nodes.new("ShaderNodeVectorMath")
    mix.operation = "SCALE"
    mix.inputs["Scale"].default_value = 0.40
    mix.location = 950, -460
    tree.links.new(color.outputs["Color"], mix.inputs[0])
    tree.links.new(mix.outputs["Vector"], sun.inputs[0])
    return mats


def contour(parent, name, material, profile, painter, n=60):
    rows = []
    colors = []
    for z, cy, w, h in spline(profile, 5):
        row = []
        for j in range(n):
            a = j * 2 * pi / n
            x, y = w * sin(a), cy - h * cos(a)
            row.append((x, y, z))
            colors.append(painter(abs(x), y, z))
        rows.append(row)
    return paint(skin(name, parent, material, rows), colors)


def face(head, small, m, brown):
    cap = dye(brown if small else "192438")
    cheek = dye("fff1d1" if small else "fff6e7")
    dark = dye("342129" if small else "181825")

    def hues(x, y, z):
        jitter = 1.3 * sin(0.89 * y + 0.25 * x) + 0.84 * sin(0.37 * y)
        edge = -15 - y * 0.095 + 15 * ramp(-6, 41, y) + jitter
        c = cheek.lerp(cap, ramp(edge - 3, edge + 2, z))
        c = c.lerp(cap * 0.62, 0.36 * ramp(59, 33, z))
        if small:
            patch = ((y - 6) / 17) ** 2 + ((z + 19) / 14) ** 2
            c = c.lerp(dark, 1 - ramp(0.64, 1.33, patch))
            line = 1 - ramp(7, 13, abs(z - 2 + 0.38 * (-y - 43)))
            c = c.lerp(dark, line * ramp(-12, -46, y))
            c = c.lerp(dark, ramp(27, 15, x) * ramp(-24, -52, y) * ramp(-8, -24, z))
            c = c.lerp(
                cheek,
                0.72
                * ramp(24, 9, abs(y - 31))
                * ramp(-22, -10, z)
                * ramp(7 + 0.34 * (y - 31), -9 + 0.34 * (y - 31), z),
            )
        else:
            c = c.lerp(dark, ramp(-11, 3, z) * ramp(23, 3, z) * ramp(-9, -60, y))
        return c

    contour(
        head,
        "栗色头巾与颊斑" if small else "墨蓝顶冠",
        m["down"],
        [
            (-69, 0, 2, 3),
            (-60, -1, 35, 36),
            (-41, -4, 57, 55),
            (-17, -3, 69, 67),
            (7, -1, 70, 70),
            (29, 2, 63, 63),
            (47, 4, 48, 50),
            (58, 4, 27, 30),
            (62, 3, 2, 2),
        ],
        hues,
        80,
    )
    eyes = []
    for side in [-1, 1]:
        eye = group("眨眼", (side * 51.6, -42.7, 7), head)
        eye.rotation_euler.z = -side * 0.67
        eyes.append(eye)
        orb(
            eye,
            "眼圈",
            m["rim" if small else "azure"],
            (0, 0, 0),
            V((5.7, 15, 15)),
            n=24,
        )
        orb(
            eye,
            "琥珀虹膜",
            m["iris"],
            (1.2 * side, -0.3, 0.6),
            V((6, 13.3, 13.6)),
            n=26,
        )
        orb(
            eye, "瞳孔", m["pupil"], (2.4 * side, -1.4, 1.4), V((6.1, 11.9, 11.7)), n=26
        )
        for x, y, z, w in [
            (7.55, -5.1, 6, 3.15),
            (8.05, -1, 3.4, 1.1),
            (7.54, 4, -3.7, 0.95),
        ]:
            orb(eye, "冬日眼神光", m["spark"], (x * side, y, z), V((1.2, w, w)), n=14)
        wire(
            "上眼睑",
            [
                (side * 2, -15, -2, 0.12),
                (side * 4, -10, 11, 0.9),
                (side * 2, 1, 14.3, 1),
                (side * 1, 14, 5, 0.10),
            ],
            1.35,
            m["tip"],
            eye,
        )
    length = 104 if small else 141
    jaw = group("下喙转轴", (0, -58, -12), head)
    for up in (True, False):
        rows = []
        for t, w, h in spline(
            [
                (0, 21, 16),
                (0.23, 18, 14.8),
                (0.52, 12.7, 11),
                (0.83, 5.5, 5.6),
                (1, 0.65, 0.7),
            ],
            3,
        ):
            row = []
            for j in range(24):
                a = 2 * pi * j / 24
                z = sin(a)
                z = (
                    (h if z > 0 else 0.17) * z
                    if up
                    else (h * 0.68 if z < 0 else 0.11) * z
                )
                z += 1.7 * sin(pi * t)
                row.append(
                    (
                        w * cos(a),
                        -(length - 58) * t - (58 if up else 0),
                        z + (-11.9 if up else -0.4),
                    )
                )
            rows.append(row)
        skin(
            "上喙" if up else "下喙",
            head if up else jaw,
            m["bill" if up else "tip"],
            rows,
        )
    for s in (-1, 1):
        orb(
            head,
            "鼻孔",
            m["tip"],
            (14 * s, -74, -4),
            V((1.35, 3.5, 1.15)),
            s * 0.37,
            n=16,
        )
        wire(
            "喙缘",
            [
                (s * 21, -61, -12, 0.2),
                (s * 17, -69, -11.5, 1),
                (s * 12, -58 - 0.53 * (length - 58), -11, 0.1),
            ],
            1.5,
            m["seam" if small else "azure"],
            head,
        )
    return eyes, jaw, length


def breast(body, small, m, brown):
    belly = dye("f9e7c6" if small else "f7eddb")
    saddle = dye(brown if small else "b3babd")
    bib = dye("2c1d20")

    def hues(x, y, z):
        c = belly.lerp(
            saddle, ramp(-45, 49, z + (0.32 * y) + 4 * sin(x * 0.23)) * ramp(-86, 4, y)
        )
        c = c.lerp(saddle, 0.10 * ramp(-30, -74, z))
        if small:
            c = c.lerp(
                bib,
                ramp(40, 20, x)
                * ramp(-70, -99, y)
                * ramp(-19 + 3 * sin(0.6 * x), 4, z),
            )
            c = c.lerp(
                belly, 0.61 * ramp(-19, -65, y) * ramp(39, 51, x) * ramp(24, 60, z)
            )
            stripe = ramp(1.2, 0.3, abs(sin(0.17 * x + 0.025 * y)))
            c = c.lerp(bib, 0.62 * stripe * ramp(-17, 29, y) * ramp(16, 55, z))
        return c

    contour(
        body,
        "胸脯与背羽",
        m["down"],
        [
            (-79, 0, 1, 1),
            (-75, -1, 24, 38),
            (-57, -5, 57, 75),
            (-27, -3, 76, 105),
            (-8, 6, 80, 122),
            (16, 9, 79, 129),
            (38, 3, 73, 119),
            (58, -14, 62, 94),
            (76, -36, 47, 61),
            (89, -55, 31, 38),
            (92, -58, 1, 1),
        ],
        hues,
    )
    if small:
        for j in range(-3, 4):
            phi = j * 0.21
            path = []
            for t, w in [(0, 0.1), (0.22, 1), (0.68, 0.9), (0.91, 0.62), (1, 0.1)]:
                x = 50 * sin(phi) * (0.92 - 0.22 * t)
                z = 51 - 55 * t + 2 * sin(3 * j) * t
                y = -109 - 17 * sin(0.59 * pi * t) + x * x * 0.012
                path.append((x, y, z, 8 * w, 4 * w))
            plume = loft(body, "喉斑", m["down"], path, n=10)
            paint(plume, [bib * (1.04 + 0.085 * cos(j * 9))] * len(plume.data.vertices))


def vane(parent, name, m, path, axis, n, base, tip=None):
    obj = loft(parent, name, m["down"], path, axis, n)
    # The two vane edges are pale, with a narrow shaft and a darker centre.
    colors = []
    for i in range(len(obj.data.vertices)):
        t = (i // n) / (len(obj.data.vertices) // n - 1)
        edge = abs(cos((i % n) * 2 * pi / n))
        c = base.lerp(tip, ramp(0.53, 0.75, t)) if tip is not None else base
        colors.append(c * (0.91 + 0.34 * edge**4 + 0.15 * ramp(0.18, 0, edge)))
    paint(obj, colors)
    return obj


def plumes(body, fan, small, m, rand):
    tail = dye("694233" if small else "5884b4")
    for j in (-3, 3, -2, 2, -1, 1, 0):
        x = 10.6 * j
        l = (147 if small else 287) - (1.6 if small else 5.8) * j * j
        path = [
            (x * 0.4, 0, -5, 6, 3),
            (x * 0.7, l * 0.34, -1, 14, 5),
            (x, l * 0.74, -abs(j) * 2, 15, 4.6),
            (x * 1.1, l - 9, 2 - abs(j) * 2, 12, 3),
            (x * 1.1, l, 4 - abs(j) * 2, 1, 0.75),
        ]
        vane(
            fan,
            "尾翎",
            m,
            path,
            (1, 0, 0),
            12,
            tail * (1 - 0.12 * abs(j)),
            dye("e8eded") if not small else None,
        )
    wings = []
    for side in (-1, 1):
        flap = group("翼根", (side * 61, -38, 24), body)
        swing = group("展开", parent=flap)
        roll = group("翻翼", parent=swing)
        wing = group("覆羽", (-side * 61, 38, -24), roll)
        primaries = []
        wings.append((side, flap, swing, roll, primaries))
        shoulder = dye("995936" if small else "83b3d5")
        primary = dye("4e3029" if small else "365780")
        edges = dye("f5cf98" if small else "90c5e3")
        plumage = loft(
            wing,
            "肩胛",
            m["down"],
            [
                (side * 61, -58, 29, 3, 3),
                (side * 68, -41, 22, 12, 32),
                (side * 68, 2, 18, 22, 49),
                (side * 68, 36, 14, 19, 46),
                (side * 52, 99, 9, 14, 27),
                (side * 34, 132, -4, 2, 4),
            ],
            n=24,
        )
        paint(plumage, [shoulder] * len(plumage.data.vertices))
        for layer, (num, front, back, spacing, xc) in enumerate(
            (
                (7, 5, 173, 12, 82),
                (6, -21, 117, 14, 88),
                (5, -38, 82, 15, 93),
                (4, -44, 32, 15, 93),
            )
        ):
            for i in range(num):
                row = i - (num - 1) / 2
                color = (
                    primary
                    if layer == 0
                    else primary.lerp(shoulder, (0.4, 0.38, 0.78, 1)[layer])
                )
                color = color * rand.uniform(0.70, 1.08)
                cut = back + row * 5 - abs(row) * 6 + rand.uniform(-4, 4)
                z = 15 + spacing * row + layer * 2.7
                x = xc - 1.9 * row * row + 0.45 * row
                path = []
                for t, w, h in [
                    (0, 2, 1),
                    (0.28, 10, 5.4),
                    (0.63, 12.4, 5.5),
                    (0.84, 10.6, 4.4),
                    (0.97, 5.8, 2.9),
                    (1, 1.7, 0.6),
                ]:
                    dx = (
                        4 * sin(pi * t)
                        - max(0, t - 0.34) ** 2 * (49, 13, 4, 7)[layer]
                        - max(0, 0.45 - t) ** 2 * 94
                    )
                    dz = 4 * sin(pi * t) - t * (13 + row * (7 if layer == 0 else 2))
                    path.append(
                        (side * (x + dx), front + (cut - front) * t, z + dz, w, h)
                    )
                tip = edges if small and layer in [1, 2] else None
                part = wing
                if layer == 0:
                    pivot = group("分羽", path[0][:3], wing)
                    primaries.append((pivot, row))
                    part = group("飞羽根", -pivot.location, pivot)
                vane(
                    part,
                    "初级飞羽" if layer == 0 else "覆羽",
                    m,
                    path,
                    (0, 0, 1),
                    12,
                    color,
                    tip,
                )
                if layer < 3:
                    wire(
                        "羽轴",
                        [
                            (px + side * h, py, pz, r)
                            for (px, py, pz, w, h), r in zip(
                                path[1:-1], [0.08, 1, 0.67, 0.1]
                            )
                        ],
                        0.73,
                        m["shaft" if small else "silver"],
                        part,
                    )
    return wings


def feet(root, m, small):
    leg = m["tarsus" if small else "azure"]
    for side in (-1, 1):
        x = side * 30
        y = 4 * side
        loft(
            root,
            "胫与跗跖",
            leg,
            [
                (x, 1, 7, 5, 5),
                (x, 11, 22, 4.8, 4.8),
                (x, 19, 42, 5, 5),
                (x, 16, 51, 6, 6),
                (x - 3 * side, -8, 82, 7.2, 7.2),
            ],
            n=12,
        )
        orb(root, "足垫", leg, (x, y, 5), V((7, 9, 5)), n=12)
        for j, (dx, dy) in enumerate(((-19, -31), (0, -39), (19, -34), (6, 23))):
            dx += 4 * side
            wire(
                "趾节",
                [
                    (x, y, 5, 1.13),
                    (x + 0.46 * dx, y + 0.45 * dy, 3.5, 1),
                    (x + 0.8 * dx, y + 0.84 * dy, 4.1, 0.91),
                    (x + dx, y + dy, 3, 0.76),
                ],
                3.1,
                leg,
                root,
            )
            wire(
                "趾爪",
                [
                    (x + 0.96 * dx, y + 0.9 * dy, 3.35, 1),
                    (x + 1.08 * dx, y + 1.1 * dy, 3.7, 0.62),
                    (x + dx * 1.2, y + dy * 1.22, 0.65, 0.1),
                ],
                2.6,
                m["tip"],
                root,
            )


def animate(parts, takeoff, index, size, small):
    body, head, fan, legs, jaw, eyes, wings, grain, length = parts
    # The feeding beats are deliberately staggered. At contact solve for the
    # height of the chest from the full beak, then carry the grain on its tip.
    contact = (4, 6, 3, 8)[index]
    lean = 0.84 if small else 0.62
    dip = 0.52 if small else 0.51
    height = (
        78 * sin(lean)
        - 66 * cos(lean)
        + length * sin(lean + dip)
        + 12 * cos(lean + dip)
        + 2.2 / size
    )
    reach = (
        78 * cos(lean)
        + 66 * sin(lean)
        + length * cos(lean + dip)
        - 12 * sin(lean + dip)
    )
    for f in range(1, 16):
        k = f - takeoff
        delta = f - contact
        t = ramp(0, 1, k)
        peck = ramp(-2.5, 0, delta) * ramp(2.7, 0.25, delta)
        tuck = ramp(-3, -1, k) * ramp(0.5, -1, k)
        alert = ramp(1.6, 3.6, delta) * ramp(-1, -3, k)
        body.location.z = 129 + (height - 129) * peck - 0.8 * alert + tuck * 5
        # The carrier crouches by 11 mm in world space on the last grounded frame.
        legs.location.z = 90 + (11 / size if k == -1 else 0)
        legs.rotation_euler.x = 1.04 * t
        body.rotation_euler.x = (
            0.024 * (1 - peck) + lean * peck + 0.035 * tuck - 0.31 * ramp(-1, 1, k)
        )
        head.rotation_euler.x = (
            0.05 * (1 - peck)
            + dip * peck
            - 0.20 * alert
            + 0.045 * sin(0.74 * f + index) * (1 - peck)
        )
        head.rotation_euler.z = (
            (1 - peck)
            * (1 - t)
            * ((0.18, -0.50, 0.07, 0.026)[index] + 0.24 * sin(0.57 * f + index))
        )
        head.rotation_euler.y = (1 - peck) * (1 - t) * 0.105 * cos(0.63 * f + index)
        fan.rotation_euler.x = (
            0.06 + 0.046 * sin(0.85 * f + index) - 0.39 * peck - 0.22 * t
        )
        jaw.rotation_euler.x = (
            0.135 * ramp(-3, -1, delta) * ramp(0.5, -1, delta) + 0.145 * alert
        )
        for eye in eyes:
            eye.scale.z = 0.08 if f == (9, 3, 10, 4)[index] else 1
            key(eye, "scale", f)
        for obj in (body, head, fan, legs, jaw):
            key(obj, "rotation_euler", f)
        for obj in (body, legs):
            key(obj, "location", f)
        # A coupled yaw and roll takes the long primaries from the flank to
        # the outstretched wing plane. The wrist follows the upstroke.
        for side, flap, swing, roll, primaries in wings:
            opened = ramp(-1.6, 0.57, k)
            swing.rotation_euler.z = -side * 1.42 * opened
            roll.rotation_euler.y = -side * 1.47 * opened
            flap.rotation_euler.y = (
                -side * opened * (0.19 + 1.16 * cos(1.80 * k - 0.59))
            )
            roll.scale = (1, 1 + 0.32 * opened, 1 + 0.12 * opened)
            key(roll, "scale", f)
            for pivot, row in primaries:
                pivot.rotation_euler.x = 0.075 * row * opened
                key(pivot, "rotation_euler", f)
            for obj in (flap, swing, roll):
                key(obj, "rotation_euler", f)
        if delta <= 0:
            grain.location = (0, -reach, 2.2 / size)
        else:
            local = V((0, -length + 21 * ramp(2, 4, delta), -12))
            grain.location = body.location + body.rotation_euler.to_matrix() @ (
                head.location + head.rotation_euler.to_matrix() @ local
            )
        grain.scale = (max(0.0001, (1 - ramp(2.2, 4, delta))) / size,) * 3
        key(grain, "location", f)
        key(grain, "scale", f)


def closeup(root, index, m, takeoff, small):
    original = set(root.children_recursive)
    mm = group("特写 · 林间觅食", parent=root)
    mm.scale = (0.001,) * 3
    body = group("起伏", (0, 0, 129), mm)
    head = group("啄食", (0, -78, 66), body)
    fan = group("摆尾", (0, 68, 10), body)
    legs = group("收爪", (0, 0, 90), mm)
    toes = group("趾", (0, 0, -90), legs)
    brown = ("97502e", "a56139", "85452d", "384858")[index]
    breast(body, small, m, brown)
    eyes, jaw, length = face(head, small, m, brown)
    wings = plumes(body, fan, small, m, Random(161 + index))
    feet(toes, m, small)
    grain = group("啄起的草籽", parent=mm)
    orb(grain, "籽粒", m["grain"], (0, 0, 0), V((4.7, 2.1, 2)), n=14)
    wire(
        "稃壳",
        [(-4.5, 0, 0.3, 0.2), (0, -0.15, 1.95, 0.95), (4.5, -0.3, 0.5, 0.1)],
        0.46,
        m["ridge"],
        grain,
    )
    animate(
        (body, head, fan, legs, jaw, eyes, wings, grain, length),
        takeoff,
        index,
        root.scale.x,
        small,
    )
    for obj in root.children_recursive:
        if obj.type not in {"MESH", "CURVE"}:
            continue
        for f, hidden in ((1, obj in original), (16, obj not in original)):
            obj.hide_render = obj.hide_viewport = hidden
            key(obj, "hide_render", f)
            key(obj, "hide_viewport", f)


def verify(scene):
    """Check the cut and bill contact on a saved Blender scene, in world space."""
    ground = scene.objects["觅食地 · 暖土"]
    birds = sorted(
        (ob for ob in scene.objects if ob.name.startswith("特写 · 林间觅食")),
        key=lambda ob: ob.name,
    )
    assert len(birds) == 4
    current = scene.frame_current
    try:
        for f in (1, 15, 16, 31):
            scene.frame_set(f)
            assert ground.hide_render == (f >= 16)
            for bird in birds:
                detail = {
                    ob for ob in bird.children_recursive if ob.type in {"MESH", "CURVE"}
                }
                wide = {
                    ob
                    for ob in bird.parent.children_recursive
                    if ob.type in {"MESH", "CURVE"}
                } - detail
                assert detail and all(ob.hide_render == (f >= 16) for ob in detail)
                assert wide and all(ob.hide_render == (f < 16) for ob in wide)
        for i, (bird, frame) in enumerate(zip(birds, (4, 6, 3, 8), strict=True)):
            grain = next(ob for ob in bird.children if ob.name.startswith("啄起的草籽"))
            head = next(
                ob for ob in bird.children_recursive if ob.name.startswith("啄食")
            )
            for offset in (0, 1, 2):
                scene.frame_set(frame + offset)
                tip = head.matrix_world @ V((0, -104 if i < 3 else -141, -12))
                assert (tip - grain.matrix_world.translation).length < 0.0008
    finally:
        scene.frame_set(current)
    print("Four bird contacts and opening detail cut verified")
