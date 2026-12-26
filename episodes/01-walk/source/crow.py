"""Perched crow close-up. All sculpt coordinates are in millimetres."""

from math import cos, pi, sin
from random import Random

import bpy
from mathutils import Vector as V
from studio import group, key, link, mesh, rgb, wire


def surface(label, ink, glow="354265", power=5, flat=False):
    """Broad sky glints and gentle cool bounce survive the tracking shot."""
    mat = bpy.data.materials.new("Corvid · " + label)
    mat.diffuse_color = rgb(ink)
    mat.cycles.emission_sampling = "NONE"
    tree = mat.node_tree
    tree.nodes.clear()

    def node(name, x, y):
        n = tree.nodes.new("ShaderNode" + name)
        n.location = x, y
        return n

    def op(name, a, b, x, y, scalar=False):
        n = node("Math" if scalar else "VectorMath", x, y)
        n.operation = name
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            j = "Scale" if i == 1 and name == "SCALE" else i
            if hasattr(v, "node"):
                tree.links.new(v, n.inputs[j])
            else:
                n.inputs[j].default_value = v
        return n.outputs["Value" if name == "DOT_PRODUCT" else 0]

    emit = node("Emission", 1380, 100)
    base = rgb(ink)[:3]
    if flat:
        emit.inputs[0].default_value = (*base, 1.0)
        out = emit
    else:
        geo = node("NewGeometry", -800, 0)
        normal = geo.outputs["Normal"]
        dot = op("DOT_PRODUCT", normal, (-0.12, -0.56, 0.82), -560, 420)
        fill = op("MULTIPLY_ADD", dot, 0.42, -325, 420, True)
        fill.node.inputs[2].default_value = 0.69
        main = op("SCALE", base, fill, 270, 410)
        add = op("ADD", geo.outputs["Incoming"], (-0.43, -0.62, 0.65), -560, 0)
        halfway = op("NORMALIZE", add, None, -330, 0)
        lobe = op("DOT_PRODUCT", normal, halfway, -110, 0)
        lit = op("POWER", op("MAXIMUM", lobe, 0, 110, 0, True), power, 320, 0, True)
        rim = op("DOT_PRODUCT", normal, (0.12, 0.71, 0.691), -110, -275)
        edge = op("POWER", op("MAXIMUM", rim, 0, 110, -275, True), 5, 320, -275, True)
        both = op("ADD", lit, edge, 560, 0, True)
        spec = op("SCALE", rgb(glow)[:3], both, 805, 0)
        pigment = op("ADD", main, spec, 1090, 110)
        if label in (
            "neck",
            "body",
            "crown",
            "mantle",
            "cover",
            "flight",
            "primary",
            "violet",
        ):
            mapping = node("TexCoord", -850, -720)
            direction = (
                (19.0, 4.0, 13.0)
                if label in ("neck", "body", "crown")
                else (6.0, 3.0, 17.0)
            )
            coord = op("MULTIPLY", mapping.outputs["Generated"], direction, -560, -710)
            noise = node("TexNoise", -320, -710)
            noise.inputs["Scale"].default_value = 2.85
            noise.inputs["Detail"].default_value = 2.3
            tree.links.new(coord, noise.inputs["Vector"])
            grain = op("MULTIPLY_ADD", noise.outputs["Fac"], 0.72, -45, -645, True)
            grain.node.inputs[2].default_value = 0.75
            pigment = op("SCALE", pigment, grain, 970, -250)
        tree.links.new(pigment, emit.inputs[0])
        direct = node("BsdfDiffuse", 1380, -100)
        direct.inputs[0].default_value = tuple(0.42 * v for v in base) + (1.0,)
        out = node("AddShader", 1600, 100)
        tree.links.new(emit.outputs[0], out.inputs[0])
        tree.links.new(direct.outputs[0], out.inputs[1])
    tree.links.new(out.outputs[0], node("OutputMaterial", 1800, 100).inputs[0])
    return mat


def skin(name, parent, mat, rings):
    n = len(rings[0])
    vs = [v for row in rings for v in row]
    faces = [
        (j, (j // n) * n + (j + 1) % n, (j // n + 1) * n + (j + 1) % n, j + n)
        for j in range(len(vs) - n)
    ]
    faces.extend([tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))])
    return link(name, mesh(name, vs, faces, mat), parent=parent)


def spline(controls, steps=4):
    pts = [controls[0], *controls, controls[-1]]
    for i in range(len(pts) - 3):
        for j in range(steps):
            t = j / steps
            yield tuple(
                b
                + 0.5
                * t
                * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))
                for a, b, c, d in zip(*pts[i : i + 4])
            )
    yield controls[-1]


def loft(parent, name, mat, pts, axis=(1, 0, 0), n=22):
    pts = list(spline(pts))
    rings = []
    for j, (x, y, z, w, h) in enumerate(pts):
        d = (
            V(pts[min(j + 1, len(pts) - 1)][:3]) - V(pts[max(j - 1, 0)][:3])
        ).normalized()
        t = d.cross(V(axis)).normalized()
        u = t.cross(d)
        rings.append(
            [
                V((x, y, z))
                + u * max(0.08, w) * cos(i * 2 * pi / n)
                + t * max(0.08, h) * sin(i * 2 * pi / n)
                for i in range(n)
            ]
        )
    return skin(name, parent, mat, rings)


def orb(parent, name, mat, center, radii, spin=0, n=32):
    rows = []
    for j in range(n // 2 + 1):
        a = pi * (j / (n // 2) - 0.5) * 0.999
        rows.append(
            [
                (
                    radii.x * cos(a) * cos(i * 2 * pi / n),
                    radii.y * cos(a) * sin(i * 2 * pi / n),
                    radii.z * sin(a),
                )
                for i in range(n)
            ]
        )
    obj = skin(name, parent, mat, rows)
    obj.location = center
    obj.rotation_euler.z = spin
    return obj


def headpiece(head, hinge, eyes, m):
    orb(head, "额与后枕", m["crown"], (0, 0, 0), V((67, 74, 63)), n=56)
    for j in (-1, 0, 1):
        loft(
            head,
            "枕羽",
            m["crown"],
            [
                (8 * j, -18, 55, 7, 2),
                (10 * j, 6, 57, 13, 6.8),
                (13 * j, 31, 56, 12, 6),
                (16 * j, 50 + j * 4, 57, 8, 3.8),
                (18 * j, 60 + j * 4, 60, 1, 0.8),
            ],
        )
    # Upper mandible and matching lower jaw share the same gently hooked commissure.
    for up, par in [(True, head), (False, hinge)]:
        stations = [
            (0, 29, 22, 15),
            (15, 25, 22, 15),
            (28, 22, 21, 14),
            (45, 17, 18.5, 12),
            (63, 12, 14.4, 9),
            (78, 6.9, 9.4, 5),
            (84, 4, 6, 2),
            (87, 2, 3.5, 0.1),
            (89, 0.55, 0.5, 0.1),
        ]
        if not up:
            stations = stations[:-2]
        rings = []
        for l, w, a, b in spline(stations):
            row = []
            for i in range(42):
                ang = i * 2 * pi / 42
                h = sin(ang)
                seam = -0.0014 * l * l + 0.091 * l - 3.6 * (l / 88) ** 10
                if up:
                    coord = (
                        w * cos(ang),
                        -48 - l,
                        -11 + seam + 0.18 + h * (a if h > 0 else 0.37),
                    )
                else:
                    coord = (w * cos(ang), -l, seam - 0.42 + h * (0.21 if h > 0 else b))
                row.append(coord)
            rings.append(row)
        skin("上喙" if up else "下喙", par, m["bill"], rings)
    orb(hinge, "舌面", m["tongue"], (0, -21, 1), V((17, 29, 4.3)))
    for s, eye in zip((-1, 1), eyes):
        nostril = orb(
            head, "鼻孔", m["hole"], (s * 18.4, -84, 1.5), V((2.3, 6, 2.2)), s * 0.31
        )
        nostril.rotation_euler.y = s * 0.6
        eye.location = (s * 0.054, -0.037, 0.006)
        eye.rotation_euler.z = -s * 0.54
        e = unit(eye)
        orb(e, "眼眶", m["rim"], (0, 0, 0), V((6, 18, 16.4)))
        orb(e, "虹膜", m["iris"], (s * 2.6, -1, 0.4), V((6.3, 15.7, 14.9)))
        orb(e, "瞳孔", m["pupil"], (s * 5.2, -2.1, 1.3), V((4.9, 12.9, 12.2)))
        for x, y, z, r in [
            (9.25, -7, 6, 3.35),
            (10, -2, 3.6, 1.26),
            (8.55, 4.7, -5, 0.86),
        ]:
            orb(e, "天光", m["spark"], (s * x, y, z), V((0.95, r, r * 0.95)), n=18)
        wire(
            "上眼睑",
            [
                (s * 3, -18, -1, 0.38),
                (s * 4, -10, 12.5, 0.8),
                (s * 3, 1, 16, 1),
                (s * 2, 13, 11, 0.8),
                (0, 21, 2, 0.04),
            ],
            1.95,
            m["crown"],
            e,
        )
        wire(
            "下睑光",
            [
                (s * 4, -13, -9, 0.1),
                (s * 4, -2, -14.7, 0.73),
                (s * 3, 10, -11, 0.38),
                (s * 3, 17, -5, 0.05),
            ],
            1,
            m["lip"],
            e,
        )
        for j in range(4):
            wire(
                "鼻须",
                [
                    (s * (16 + j * 2.6), -61, 11 - j * 3, 0.6),
                    (s * (16 + j * 2.1), -70, 9 - j * 3, 1),
                    (s * (15 + j), -82 - j * 1.5, 6 - j * 3, 0.02),
                ],
                1.3,
                m["crown"],
                head,
            )


def plumage(body, fan, m):
    rng = Random(318)
    loft(
        body,
        "背与胸腹",
        m["body"],
        [
            (0, -117, 16, 2, 6),
            (0, -105, 19, 39, 45),
            (0, -70, 13, 67, 72),
            (0, -16, 4, 80, 84),
            (0, 32, 3, 76, 77),
            (0, 83, 7, 58, 56),
            (0, 126, 8, 28, 26),
            (0, 140, 6, 2, 3),
        ],
        n=52,
    )
    orb(body, "颈", m["crown"], (0, -72, 39), V((62, 54, 65)), n=46)
    # Loose hackles drape over the breast.
    bib = orb(body, "喉囊", m["neck"], (0, -72, 23), V((63, 52, 66)), n=48)
    bib.rotation_euler.x = -0.19
    for j in range(-16, 17):
        a = j * 0.095
        swing = rng.uniform(0.07, 0.28)
        height = rng.uniform(-0.74, -0.33)
        start = rng.uniform(0.15, 0.50)
        w = rng.uniform(3, 6)
        path = []
        for t, r in [(0, 0.25), (0.35, 1), (0.63, 0.81), (0.85, 0.45), (1, 0.05)]:
            v = start + (height - start) * t
            side = a + swing * t
            x = 62.8 * sin(side) * cos(v)
            y = -52 * cos(side) * cos(v)
            z = 66 * sin(v)
            path.append(
                (
                    x,
                    -72 + y * 0.982 + z * 0.189,
                    23 - y * 0.189 + z * 0.982,
                    w * r,
                    1.45 * r + 0.12,
                )
            )
        loft(
            body,
            "喉羽",
            m[rng.choice(["neck", "crown", "neck"])],
            path,
            (cos(a), sin(a), 0),
            10,
        )
    for j in [3, -3, 2, -2, 1, -1, 0]:
        x = j * 11
        end = 211 - 2.9 * j * j
        loft(
            fan,
            "尾翎",
            m["flight" if j % 2 else "primary"],
            [
                (x * 0.33, 2, -3, 6, 2),
                (x * 0.68, 64, 4, 14, 7),
                (x, 135, 5 - abs(j) * 2, 14, 6),
                (x * 1.06, end - 10, 1 - abs(j) * 1.8, 11, 4.5),
                (x * 1.06, end, -abs(j) * 1.8, 2, 1),
            ],
            n=16,
        )
    for s in [-1, 1]:
        loft(
            body,
            "翼肩",
            m["mantle"],
            [
                (s * 64, -65, 27, 1, 2),
                (s * 67, -46, 23, 11, 32),
                (s * 68, -8, 17, 19, 48),
                (s * 66, 35, 13, 19, 48),
                (s * 56, 83, 11, 14, 35),
                (s * 39, 135, 4, 3, 5),
            ],
            n=34,
        )
        # Overlapping vanes taper at different rates along the folded wing.
        for layer, (num, start, end, spacing, width, xc) in enumerate(
            [
                (7, -2, 171, 12.6, 12, 84),
                (6, -24, 105, 14.4, 13, 89),
                (5, -42, 62, 14.8, 13, 93),
                (4, -52, 22, 14.5, 12, 91),
            ]
        ):
            for j in range(num):
                v = j - (num - 1) * 0.5
                a = start + abs(v) * 4 + rng.uniform(-5, 4)
                b = end - abs(v) * 7 + rng.uniform(-9, 8) + v * (7 if layer < 2 else 5)
                x = xc - v * v * 1.78 + v * 1.02
                z = 16 + v * spacing + layer * 2.5
                drop = 14 + v * (7 if not layer else 2) + rng.uniform(-3, 3)

                def at(t, w, h, s=s, x=x, layer=layer, a=a, b=b, z=z, drop=drop):
                    return (
                        s
                        * (
                            x
                            + 4 * sin(t * pi)
                            - max(0, t - 0.34) ** 2
                            * (60 if layer == 0 else 19 if layer == 1 else 8)
                            - max(0, 0.45 - t) ** 2 * 90
                        ),
                        a + (b - a) * t,
                        z + 6 * sin(pi * t) - drop * t,
                        w,
                        h,
                    )

                color = (
                    rng.choice(["primary", "flight"])
                    if layer == 0
                    else rng.choice(["cover", "violet", "cover", "mantle"])
                )
                pts = [
                    at(t, width * w, h)
                    for t, w, h in [
                        (0, 0.16, 1),
                        (0.26, 0.79, 4.9),
                        (0.57, 1, 5.1),
                        (0.84, 0.86, 4.1),
                        (0.96, 0.5, 2.5),
                        (1, 0.12, 0.6),
                    ]
                ]
                loft(
                    body, "飞羽" if layer == 0 else "覆羽", m[color], pts, (0, 0, 1), 16
                )
                if layer < 4:
                    rc = []
                    for t, h, r in [
                        (0.34, 5.09, 0.02),
                        (0.63, 5.24, 0.87),
                        (0.83, 4.37, 0.62),
                        (0.955, 2.55, 0.04),
                    ]:
                        xp, yp, zp, *_ = at(t, 0, 0)
                        rc.append((xp + s * h, yp, zp - 1, r))
                    wire("羽轴", rc, 0.70, m["shaft"], body)
                    if layer < 3:
                        for side in [-1, 1]:
                            shaft = []
                            for t, h, r in [
                                (0.46, 4.6, 0.01),
                                (0.62, 4.97, 0.54),
                                (0.79, 4.24, 0.36),
                                (0.89, 3, 0.04),
                            ]:
                                xp, yp, zp, *_ = at(t, 0, 0)
                                shaft.append((xp + s * h, yp, zp + side * 2.7 - 0.6, r))
                            wire("羽枝", shaft, 0.46, m["shaft"], body)


def feet(root, m):
    leg = group("乌足", (0, 0, 0), root)
    leg.rotation_euler.z = 0.54
    leg.scale = (0.001 / 1.08,) * 3
    for s in [-1, 1]:
        x0 = s * 41
        loft(
            leg,
            "跗跖",
            m["leg"],
            [
                (x0 - 18, 12, 83, 11, 12),
                (x0 + 6, 18, 47, 7.5, 7),
                (x0 + 8, 17, 40, 7, 7),
                (x0 + 2, 5, 15, 5.5, 5.5),
                (x0, 0, 6, 7, 6),
            ],
            n=16,
        )
        orb(leg, "足垫", m["leg"], (x0, -2, 5), V((10, 11, 6)))
        for j in [-1, 0, 1, 2]:
            sign = -1 if j != 2 else 1
            spread = (-22, -5, 13, 9)[j + 1]
            length = (0.85, 1.04, 0.82, 0.78)[j + 1]

            def around(t, r, x0=x0, spread=spread, sign=sign, length=length):
                x = x0 + spread * t
                angle = sign * t * length
                rad = 55 - x / 30 + r
                return (
                    x,
                    rad * sin(angle),
                    -55
                    + x * (0.005 / 0.45 if x < 0 else 0.01 / 0.36)
                    + rad * cos(angle),
                )

            curve = [
                (*around(t, r), w)
                for t, r, w in [
                    (0, 4, 1.18),
                    (0.22, 4.4, 1),
                    (0.52, 3.7, 0.95),
                    (0.70, 4.1, 1.02),
                    (0.88, 3.4, 0.87),
                ]
            ]
            wire("趾节", curve, 3.95, m["leg"], leg)
            wire(
                "钩爪",
                [
                    (*around(t, r), w)
                    for t, r, w in [
                        (0.8, 3.5, 1),
                        (0.95, 4.3, 0.93),
                        (1.13, 4, 0.63),
                        (1.27, 0.45, 0.095),
                    ]
                ],
                3.52,
                m["bill"],
                leg,
            )


def unit(parent):
    obj = group("雕塑", parent=parent)
    obj.scale = (0.001,) * 3
    return obj


def dress(parts, fps):
    root, body, head, tail, _, hinge, _, _ = parts
    old = set(root.children_recursive)
    mats = {
        k: surface(k, *params)
        for k, params in {
            "crown": ("181b26", "3a435e", 4),
            "neck": ("1a2030", "27334c", 4),
            "body": ("242b3c", "354769", 4),
            "mantle": ("252c41", "4a5e85", 5),
            "primary": ("151c2a", "384b72", 7),
            "flight": ("1b1f32", "433d65", 6),
            "cover": ("293453", "506998", 7),
            "violet": ("25253b", "534970", 6),
            "leg": ("24212a", "464350", 8),
            "rim": ("202331", "384051", 5),
            "bill": ("10131c", "47546b", 9),
            "shaft": ("3c4866", "455777", 8),
            "lip": ("394560", "546481", 10),
            "hole": ("07080b", "101115", 4),
            "iris": ("583528", "644735", 9),
            "pupil": ("080710", "23344a", 19),
            "spark": ("fffdf2", "ffffff", 1, True),
            "tongue": ("884550", "48332c", 3),
        }.items()
    }
    eyes = [group("乌鸦 · 眼", parent=head) for _ in range(2)]
    headpiece(unit(head), unit(hinge), eyes, mats)
    plumage(unit(body), unit(tail), mats)
    feet(root, mats)
    for obj in root.children_recursive:
        if obj.type not in ("CURVE", "MESH"):
            continue
        for f, close in [
            (1, False),
            (1 + fps * 30, True),
            (1 + round(fps * 31.58), False),
        ]:
            obj.hide_render = obj.hide_viewport = close == (obj in old)
            key(obj, "hide_render", f)
            key(obj, "hide_viewport", f)
    return eyes
