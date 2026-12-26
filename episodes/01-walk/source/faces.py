"""Sculpted faces for the walk. Head-local dimensions are in millimetres."""

from math import cos, exp, pi, sin, sqrt

from studio import ball, group, key, link, mat, mesh, wire


def _spring(name, pts, radius, color, parent):
    return wire(
        name,
        [(x * 0.001, y * 0.001, z * 0.001, r) for x, y, z, r in pts],
        radius * 0.001,
        color,
        parent,
    )


def _oval(name, xyz, scale, color, parent):
    return ball(
        name,
        tuple(v * 0.001 for v in xyz),
        tuple(v * 0.001 for v in scale),
        color,
        parent,
    )


def _skin(x, z):
    r = (z + 12) / 252
    return -207 * sqrt(max(0.005, 1 - r * r - (x / 218) ** 2))


def _hair(head, mom, dark, cocoa):
    """Coiffure built around an asymmetric hairline, with tapered overlapping locks."""
    vs, fs = [], []
    n, h = 56, 12
    for j in range(h + 1):
        for i in range(n):
            a = 2 * pi * i / n
            edge = (
                1.62
                - 0.63 * cos(a)
                + (0.09 * sin(2 * a) if mom else 0.025 * sin(3 * a))
            )
            t = edge * (1.0 - j / (h + 0.01))
            vs.append(
                (
                    0.239 * sin(a) * sin(t),
                    0.015 - 0.239 * cos(a) * sin(t),
                    0.274 * cos(t),
                )
            )
            if j:
                k = (j - 1) * n + i
                l = (j - 1) * n + (i + 1) % n
                fs.append((k, l, l + n, k + n))
    # Turn the hairline in towards the temples.
    for i in range(n):
        x, y, z = vs[i]
        vs.append((x * 0.83, y * 0.82, z * 0.94))
        b = (i + 1) % n
        fs.append((b, i, (h + 1) * n + i, (h + 1) * n + b))
    link("Hair · crown", mesh("Hairline", vs, fs, dark), parent=head)
    if mom:
        sheen = mat("Walnut highlight", "6c392a")
        mid = mat("Honey-brown", "623428")
        _oval("Hair · nape", (0, 184, -104), (219, 93, 291), dark, head)
        # Rich nested waves sweeping upward from the part over the forehead.
        fringes = [
            [
                (64, -78, 209, 0.3),
                (-10, -131, 238, 1),
                (-106, -122, 213, 1),
                (-203, -54, 124, 0.86),
                (-233, 10, 16, 0.15),
            ],
            [
                (66, -165, 163, 0.52),
                (-15, -177, 202, 1),
                (-112, -149, 169, 1),
                (-190, -103, 77, 1),
                (-236, -12, 72, 0.18),
            ],
            [
                (73, -176, 152, 0.4),
                (13, -189, 174, 0.76),
                (-69, -190, 149, 0.87),
                (-157, -163, 67, 0.86),
                (-217, -95, 56, 0.03),
            ],
            [
                (47, -98, 203, 0.40),
                (126, -113, 216, 1),
                (198, -80, 160, 1),
                (226, -9, 58, 0.88),
                (226, 28, -43, 0.18),
            ],
            [
                (58, -161, 166, 0.65),
                (112, -171, 163, 0.95),
                (179, -129, 100, 0.90),
                (211, -83, 40, 0.60),
                (239, 7, -1, 0.1),
            ],
        ]
        for j, pts in enumerate(fringes):
            _spring(
                "Hair · side part",
                pts,
                [48, 43, 32, 50, 38][j],
                [cocoa, mid, cocoa, cocoa, mid][j],
                head,
            )
        _spring(
            "Hair · light",
            [
                (43, -212, 176, 0.1),
                (-10, -217, 193, 0.8),
                (-88, -211, 157, 1),
                (-155, -184, 95, 0.7),
                (-202, -131, 54, 0.05),
            ],
            5,
            sheen,
            head,
        )
        _spring(
            "Hair · light",
            [(74, -200, 179, 0.06), (135, -197, 152, 0.7), (189, -152, 95, 0.1)],
            5,
            sheen,
            head,
        )
        # A single continuous curve carries each strand from crown to coat.
        for i in range(13):
            angle = i * pi / 12
            x, y = cos(angle), sin(angle)
            pts = [
                (28 + 26 * x, -36 + y * 34, 228, 0.47),
                (109 * x + 18, 19 + 114 * y, 219, 0.94),
                (198 * x + 12, 24 + 200 * y, 128, 1.0),
                (207 * x, 33 + 215 * y, 45, 0.98),
            ]
            for k in range(9):
                u = k / 8
                r = min(1, u * 1.8)
                phase = 1.73 * k + 1.05 * x + 0.30 * sin(i * 3.7)
                pts.append(
                    (
                        (211 + 24 * u) * x + (12 + 15 * u) * sin(phase),
                        37 + 219 * y + (145 - 91 * y) * r + 15 * cos(phase),
                        -24 - u * (523 + 43 * sin(2.3 * i)),
                        [1, 1, 0.98, 1, 0.99, 1, 0.84, 0.55, 0.025][k],
                    )
                )
            _spring(
                "Hair · waves",
                pts,
                56,
                [cocoa, mid, cocoa, dark, cocoa, mid, cocoa][i % 7],
                head,
            )
            if i % 2 == 1:
                ridge = [
                    (a + 54 * x * r, b + 54 * y * r, c + 5 * r, r * 0.8)
                    for a, b, c, r in pts[1:]
                ]
                _spring("Hair · light", ridge, 5, sheen, head)
        for sign in (-1, 1):
            _spring(
                "Hair · temple curl",
                [
                    (sign * 136, -65, 139, 0.6),
                    (sign * 217, -37, 75, 0.94),
                    (sign * 209, 14, -36, 0.96),
                    (sign * 246, 41, -118, 1.03),
                    (sign * 221, 93, -198, 1.0),
                    (sign * 239, 127, -281, 0.94),
                    (sign * 205, 172, -357, 0.7),
                    (sign * 244, 196, -406, 0.03),
                ],
                43,
                cocoa,
                head,
            )
    else:
        # Short sideburns and layered wind-swept locks, with a tousled cowlick.
        ink = mat("India ink", "231e26")
        glint = mat("Slate brown", "46363a")
        for s in (-1, 1):
            _spring(
                "Temple",
                [
                    (s * 175, -54, 144, 0.9),
                    (s * 201, -51, 72, 1),
                    (s * 208, -39, -31, 0.15),
                ],
                34,
                dark,
                head,
            )
            for j in range(5):
                a = 0.56 * j
                _spring(
                    "Tousled tips",
                    [
                        (s * 164 * cos(a), 151 * sin(a), 163, 0.94),
                        (s * 204 * cos(a), 192 * sin(a) + 4, 91, 1.06),
                        (
                            s * 228 * cos(a),
                            211 * sin(a) + 31,
                            12 + 35 * sin(j * 3.7),
                            0.05,
                        ),
                    ],
                    34,
                    [dark, ink, cocoa][j % 3],
                    head,
                )
        for i in range(-4, 5):
            u = i / 4
            bend = sin(1.38 * i) * 10
            z = [52, 88, 66, 97, 59, 85, 104, 68, 40][i + 4]
            x = u * 181
            y = _skin(x, z)
            pts = [
                (x * 0.63 + 31, -53, 231 - 54 * u * u, 0.77),
                (x * 0.87 + 23, -138 + 32 * u * u, 213 - 63 * u * u, 1.05),
                (x + 14, -183 + 58 * u * u, 151 - 42 * u * u, 0.83),
                (x - 13 + bend, y - 12, z, 0.035),
            ]
            _spring("Choppy fringe", pts, 39, [dark, cocoa, ink][i % 3], head)
        for j in range(6):
            x = (j - 2.5) * 48
            _spring(
                "Cowlick",
                [
                    (x + 49, 30, 199 - 26 * abs(x) / 121, 0.45),
                    (x + 17, -42, 251 - 31 * abs(x) / 121, 0.95),
                    (x - 40, -112, 272 - 45 * abs(x) / 121 + 11 * sin(j * 1.8), 0.04),
                ],
                32,
                [ink, cocoa, dark][j % 3],
                head,
            )
        for i in range(15):
            a = -0.16 + i * (pi + 0.32) / 14
            x, y = cos(a), sin(a)
            _spring(
                "Tousled back",
                [
                    (24, -6, 229, 0.33),
                    (x * 155 + 18, y * 151 + 10, 188, 0.98),
                    (x * 211 + 8, y * 218 + 34, 100, 1.14),
                    (x * 220 + 7, y * 218 + 39, 43, 0.94),
                    (x * 224 + 9, y * 206 + 51, -35 - y * 81 + 15 * sin(4 * i), 0.05),
                ],
                34,
                [ink, dark, cocoa, dark][i % 4],
                head,
            )
        _spring(
            "Crown tuft",
            [(37, 14, 229, 0.5), (103, 27, 254, 0.8), (161, 12, 224, 0.03)],
            30,
            glint,
            head,
        )


def _mouth(head, mom):
    """A contoured mouth with distinct upper teeth, tongue, lips and a speech aperture."""
    n = 26
    dark = mat("Mouth", "511e27")
    lip = mat("Vermilion", "c45650") if mom else mat("Lip", "bd5c51")
    tongue = mat("Tongue", "e87170")
    ivory = mat("Porcelain", "fff4dc")

    # Dimensionless arc parameters define each strip edge from left to right.
    def vertices(op, smile):
        rows = [[] for _ in range(7)]
        for i in range(n + 1):
            u = 2 * i / n - 1
            k = (max(0.001, 1 - u * u)) ** 0.73
            x = u * ((57 if mom else 52) + 13 * smile - 12 * op)
            z = -147 + smile * (22 * u * u - 5) + (1.2 * u if mom else 0)
            gaps = k * (5 + 34 * op + 6 * smile)
            top = z + gaps * 0.41
            bottom = z - gaps * 0.59
            thick = (3 + 4 * k) if mom else (1.7 + 1.6 * k)
            points = [
                (bottom - thick, 3),
                (bottom, 6),
                (bottom + gaps * 0.23 * k, 6),
                (top - gaps * (0.19 + 0.17 * smile), 6),
                (top, 6),
                (top + thick * (1 - 0.27 * exp(-u * u * 36)), 4),
                (top + thick + 1, 0.4),
            ]
            for row, (e, d) in zip(rows, points):
                row.append((x * 0.001, (_skin(x, e) - d * 0.71) * 0.001, e * 0.001))
        return [p for r in rows for p in r]

    fs = []
    for j in range(6):
        for i in range(n):
            k = j * (n + 1) + i
            fs.append((k, k + 1, k + n + 2, k + n + 1))
    data = mesh("Smile strips", vertices(0, 0), fs, lip)
    for m in (tongue, dark, ivory):
        data.materials.append(m)
    for i, p in enumerate(data.polygons):
        p.material_index = [0, 1, 2, 3, 0, 0][i // n]
    mouth = link("Lips · expression", data, parent=head)
    mouth.shape_key_add(name="Rest")
    keys = []
    for label, o, s in [("Speak", 1, 0), ("Smile", 0, 1), ("Frown", 0, -0.84)]:
        k = mouth.shape_key_add(name=label)
        for v, co in zip(k.data, vertices(o, s)):
            v.co = co
        keys.append(k)
    return keys


def build(parent, mom):
    skin = mat("Skin", "f1b18b") if mom else mat("Tan", "eaa37b")
    blush = mat("Cheeks", "ef967f" if mom else "e38a72")
    rose = mat("Inner ear", "db866e" if mom else "cb755e")
    gold = mat("Gold stud", "efa434")
    dark = mat("Chestnut", "41232a") if mom else mat("Night hair", "211b24")
    cocoa = mat("Cocoa", "562e25") if mom else mat("Soft black", "352a32")
    liner = mat("Lash", "382026")
    iris = mat("Iris", "64321d") if mom else mat("Iris boy", "48251e")
    pupil = mat("Pupil", "150f18")
    whites = mat("Eye whites", "fff3df")
    glint = mat("Eye sparkle", "fffefa")
    # Round cheeks, softly tapered jaw, smooth contours at close range.
    n, h = 52, 34
    vs, fs = [], []
    for j in range(h + 1):
        b = pi * ((j + 0.001) / (h + 0.002) - 0.5)
        for i in range(n):
            a = 2 * pi * i / n
            vs.append(
                (
                    0.218 * cos(b) * sin(a),
                    -0.207 * cos(b) * cos(a),
                    0.252 * sin(b) - 0.012,
                )
            )
            if j:
                l = (j - 1) * n + i
                r = (j - 1) * n + (i + 1) % n
                fs.append((l, r, r + n, l + n))
    link("Face · clay", mesh("Head", vs, fs, skin), parent=parent)
    _hair(parent, mom, dark, cocoa)
    _oval("Nose", (0, -202, -85), (24, 22, 18), skin, parent)
    _oval("Nose bridge", (0, -201, -70), (15, 12, 26), skin, parent)
    for s in (-1, 1):
        _oval("Nostril", (s * 10, -218, -94), (3.2, 2, 2.1), rose, parent)
    if not mom:
        for x, z, r in [(1, 44, 3.4), (22, 37, 4.2), (-6, 28, 2.5)]:
            _oval("Freckle", (x, _skin(x, z) - 1, z), (r, 1.8, r), rose, parent)
    eye_rigs = []
    for s in (-1, 1):
        _oval("Ear", (s * 213, -3, -65), (36, 30, 52), skin, parent)
        _oval("Ear cup", (s * 222, -28, -66), (18, 8, 29), rose, parent)
        if mom:
            _oval("Gold stud", (s * 220, -30, -95), (13, 13, 13), gold, parent)
            _oval(
                "Jewellery catchlight",
                (s * 220 - 4, -41, -90),
                (4, 3, 4),
                glint,
                parent,
            )
        # Blush patch conforms to the surface, even in three-quarter view.
        points = []
        faces = []
        for k in range(5):
            for i in range(18):
                a = i * pi / 9
                r = (k + 0.001) / 4.001
                x = s * 127 + 27 * r * cos(a)
                z = -97 + 13 * r * sin(a)
                points.append((x * 0.001, (_skin(x, z) - 0.9) * 0.001, z * 0.001))
                if k:
                    a = (k - 1) * 18 + i
                    b = (k - 1) * 18 + (i + 1) % 18
                    faces.append((a, b, b + 18, a + 18))
        link("Blush", mesh("Rouge", points, faces, blush), parent=parent)
        eye = group("Eye pivot", (s * 0.084, -0.186, -0.038), parent)
        eye.rotation_euler.z = s * 0.394
        lid = group("Blink", (0, 0, 0), eye)
        _oval("Sclera", (0, 0, 0), (54, 16, 31), whites, lid)
        sight = group("Sight", (0, -0.022, 0), lid)
        _oval("Limbal ring", (0, 0, 0), (26, 5, 27), liner, sight)
        _oval("Iris", (0, -2, 0), (23, 4, 24), iris, sight)
        _oval("Pupil", (0, -5, 1), (16, 3, 18), pupil, sight)
        _oval("Catchlight", (-8, -8, 10), (6, 2, 6), glint, sight)
        _oval("Catchlight · pin", (9, -8, -9), (2.9, 1.5, 2.9), glint, sight)
        _spring(
            "Upper eyelid",
            [
                (s * x, y, z, r)
                for x, y, z, r in [
                    (-51, -5, 0, 0.26),
                    (-38, -9, 20, 0.78),
                    (0, -9, 30, 1),
                    (35, -8, 23, 1),
                    (53, -6, 9, 0.8),
                    (62, -4, 14 if mom else 8, 0.06),
                ]
            ],
            5,
            liner,
            lid,
        )
        if mom:
            _spring(
                "Lash tips",
                [(s * 39, -8, 21, 1), (s * 50, -9, 25, 0.6), (s * 54, -8, 30, 0.05)],
                3,
                liner,
                lid,
            )
        shut = group("Closed lids", (0, -0.012, 0), eye)
        _spring(
            "Closed eyes",
            [
                (s * x, y, z, r)
                for x, y, z, r in [
                    (-50, 10, 0, 0.25),
                    (-24, 1, -7, 0.82),
                    (0, -2, -9, 1),
                    (28, 1, -6, 0.89),
                    (56, 8, 5, 0.18),
                ]
            ],
            5,
            liner,
            shut,
        )
        brow = group("Brow", (s * 0.084, -0.186, 0.034), parent)
        brow.rotation_euler.z = s * 0.399
        _spring(
            "Eyebrow",
            [
                (s * x, y, z, r)
                for x, y, z, r in [
                    (-48, 3, -3, 0.44),
                    (-27, 0, 5, 0.95),
                    (6, 1, 10, 1),
                    (27, 4, 8, 0.78),
                    (52, 12, -3, 0.13),
                ]
            ],
            9 if mom else 11,
            cocoa,
            brow,
        )
        eye_rigs.append((s, lid, sight, shut, brow))
    mouth_keys = _mouth(parent, mom)

    def pose(f, t, blink, mouth, smile, brow, gaze_x, gaze_z):
        blink = max(0, min(1, blink))
        for s, lid, sight, shut, arch in eye_rigs:
            lid.scale = (0.001,) * 3 if blink > 0.87 else (1, 1, max(0.07, 1 - blink))
            shut.scale = (1, 1, 1) if blink > 0.87 else (0.0001, 0.0001, 0.0001)
            key(lid, "scale", f)
            key(shut, "scale", f)
            x = 0.012 * gaze_x - 0.003 * s
            z = 0.0065 * gaze_z
            sight.location = (x, -0.014 + 3 * x * x + 7 * z * z, z)
            key(sight, "location", f)
            h = brow * (0.013 + (0.011 if s < 0 else 0)) + (
                0.003 if not mom and s < 0 else -0.002
            )
            arch.location.z = 0.031 + h
            arch.location.y = -0.185 + h * 0.21
            arch.rotation_euler.y = s * (
                0.04 + 0.19 * min(0, brow) + 0.18 * max(0, brow)
            )
            key(arch, "location", f)
            key(arch, "rotation_euler", f)
        for track, value in zip(mouth_keys, (mouth, max(0, smile), max(0, -smile))):
            track.value = min(1, max(0, value))
            key(track, "value", f)

    return pose
