"""Fitted denim, track bottoms, shearling snow boots and two-tone sneakers.

Measurements are in the 1024 x 1536 outfit art. The picked silhouette
samples are (y, left, right, centre depth, front-to-back radius). Small
creases are modelled so a turned view doesn't rely on the printed shadows.
"""

from math import copysign, cos, exp, sin, sqrt, tau

DENIM = (
    (
        (890, 296, 470, 6, 96),
        (960, 300, 458, 0, 89),
        (992, 305, 451, -4, 84),
        (1030, 311, 442, -8, 75),
        (1060, 317, 434, -12, 69),
        (1099, 323, 424, -19, 60),
        (1110, 320, 422, -22, 61),
        (1120, 321, 419, -24, 58),
        (1130, 316, 418, -22, 56),
        (1140, 315, 414, -20, 56),
        (1152, 312, 410, -17, 54),
        (1161, 309, 410, -14, 54),
        (1170, 306, 405, -9, 53),
        (1190, 302, 405, -3, 56),
        (1216, 299, 405, 3, 59),
        (1240, 300, 402, 5, 58),
        (1270, 305, 397, 7, 53),
        (1301, 312, 394, 5, 46),
        (1311, 315, 396, 4, 44),
        (1321, 317, 394, 2, 42),
        (1330, 319, 398, 2, 43),
        (1343, 322, 397, 1, 42),
        (1354, 325, 399, 1, 40),
        (1386, 333, 400, 0, 36),
    ),
    (
        (890, 468, 651, 1, 98),
        (964, 479, 646, 6, 93),
        (994, 490, 641, 10, 85),
        (1030, 500, 634, 11, 79),
        (1070, 510, 626, 9, 67),
        (1100, 518, 622, 5, 60),
        (1120, 523, 621, 2, 56),
        (1130, 525, 622, 2, 56),
        (1150, 529, 621, 8, 52),
        (1160, 528, 623, 12, 53),
        (1170, 527, 626, 15, 54),
        (1194, 525, 632, 22, 59),
        (1225, 525, 636, 29, 62),
        (1242, 528, 636, 32, 59),
        (1260, 532, 636, 34, 57),
        (1284, 540, 634, 32, 51),
        (1301, 545, 635, 28, 46),
        (1320, 551, 636, 26, 42),
        (1330, 554, 639, 25, 43),
        (1342, 557, 639, 23, 42),
        (1357, 560, 642, 22, 42),
        (1384, 566, 643, 21, 37),
    ),
)

SWEATS = (
    (
        (945, 324, 501, -5, 99),
        (1017, 332, 492, -8, 89),
        (1050, 330, 490, -15, 88),
        (1070, 328, 486, -17, 85),
        (1090, 330, 474, -21, 77),
        (1110, 334, 467, -28, 72),
        (1120, 326, 465, -34, 75),
        (1140, 312, 462, -41, 76),
        (1160, 305, 458, -44, 77),
        (1180, 303, 454, -44, 80),
        (1200, 303, 447, -41, 77),
        (1220, 293, 438, -37, 77),
        (1240, 287, 425, -32, 74),
        (1260, 286, 422, -28, 73),
        (1280, 287, 426, -23, 77),
        (1303, 291, 425, -23, 74),
        (1323, 299, 420, -27, 69),
        (1331, 295, 418, -31, 67),
        (1341, 287, 412, -35, 69),
        (1352, 277, 406, -38, 67),
        (1364, 272, 397, -39, 66),
        (1373, 272, 401, -39, 65),
        (1382, 276, 406, -39, 68),
        (1391, 284, 404, -39, 65),
        (1398, 291, 401, -39, 60),
        (1404, 293, 397, -39, 53),
        (1417, 294, 386, -39, 48),
        (1428, 299, 381, -39, 45),
        (1433, 302, 377, -39, 42),
    ),
    (
        (945, 480, 654, 9, 99),
        (1019, 485, 645, 16, 91),
        (1061, 487, 641, 20, 87),
        (1107, 487, 637, 19, 85),
        (1131, 490, 635, 19, 81),
        (1159, 496, 631, 20, 78),
        (1180, 491, 625, 25, 75),
        (1207, 486, 619, 33, 74),
        (1230, 485, 615, 42, 72),
        (1251, 488, 613, 51, 68),
        (1265, 492, 613, 55, 68),
        (1283, 486, 614, 57, 72),
        (1305, 481, 615, 57, 75),
        (1321, 483, 611, 56, 70),
        (1339, 492, 611, 53, 65),
        (1349, 484, 608, 51, 65),
        (1358, 486, 594, 51, 60),
        (1371, 495, 587, 52, 54),
        (1383, 497, 584, 51, 49),
        (1392, 499, 581, 50, 44),
        (1410, 497, 581, 49, 44),
        (1422, 498, 581, 49, 42),
    ),
)


def _soft(rows, steps):
    """Cubic samples through the picked circumference landmarks."""
    for i in range(len(rows) - 1):
        a, b, c, d = [
            rows[k] for k in (max(i - 1, 0), i, i + 1, min(i + 2, len(rows) - 1))
        ]
        for j in range(steps):
            t = j / steps
            yield tuple(
                v
                + 0.5
                * t
                * (
                    w
                    - u
                    + t * (2 * u - 5 * v + 4 * w - z + t * (3 * v - u - 3 * w + z))
                )
                for u, v, w, z in zip(a, b, c, d)
            )
    yield rows[-1]


def _shell(put, label, rings, color, tex=1.0, rough=0.65):
    n = len(rings[0])
    verts = [pt for row in rings for pt in row]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))))
    return put(label, verts, faces, color, tex, rough)


def _unit(p):
    n = max(sqrt(sum(t * t for t in p)), 1e-9)
    return tuple(t / n for t in p)


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _pipe(put, label, path, radius, color, tex=0.6, n=7):
    rings = []
    guide = (0.0, 0.0, 1.0)
    for i, p in enumerate(path):
        tang = _unit(
            tuple(
                v - u
                for u, v in zip(path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)])
            )
        )
        if abs(sum(u * v for u, v in zip(guide, tang))) > 0.96:
            guide = (0.0, 1.0, 0.0) if abs(tang[1]) < 0.85 else (1.0, 0.0, 0.0)
        a = _unit(_cross(tang, guide))
        guide = _cross(a, tang)
        rings.append(
            [
                tuple(
                    v + radius * (cos(tau * k / n) * b + sin(tau * k / n) * c)
                    for v, b, c in zip(p, a, guide)
                )
                for k in range(n)
            ]
        )
    _shell(put, label, rings, color, tex)


def _leg(put, mom, right, label):
    shape = (DENIM if mom else SWEATS)[right]
    base = "363438" if mom else "35394c"
    rings = []
    weights = []
    side_seam = []
    hem = 1000 if mom else 1060
    side = 1 if right else -1
    f = 0.24 if mom else 0.86
    for y, left, rt, d, deep in _soft(shape, 3):
        ring = []
        x = (left + rt) * 0.5
        # Fold belts at the back of the knee and above the ankle.
        region = exp(-(((y - (1130 if mom else 1160)) / 49) ** 2)) + exp(
            -(((y - (1332 if mom else 1365)) / 36) ** 2)
        )

        def place(t, y=y, x=x, d=d, region=region, deep=deep, radius=(rt - left) * 0.5):
            si, co = sin(t), cos(t)
            wrinkle = 1.6 * sin(y * 0.067 + 2.2 * co) + 1.2 * sin(
                y * 0.037 + 2 * si + 3 * co
            )
            fold = region * (
                3.7 * sin(0.29 * y + side * si * 3.4 + co * 1.3)
                + 1.8 * cos(0.53 * y + 2 * si)
            )
            b = f * (wrinkle + fold)
            return (
                x + si * (radius + b * 0.48),
                d - co * (deep + b),
                y + region * f * 3.5 * si,
            )

        for i in range(44):
            t = i * tau / 44
            ring.append(place(t))
            weights.append(min(1, max(0, (y - hem + 20) / 20)))
        rings.append(ring)
        side_seam.append(place(side * (1.54 + 0.07 * cos(y * 0.012))))
    _shell(
        put,
        label + " · 窄腿牛仔裤" if mom else label + " · 运动长裤",
        rings,
        base,
        weights,
        0.83,
    )
    _pipe(
        put,
        label + " · 裤缝",
        side_seam,
        0.84 if mom else 1.0,
        "5b5759" if mom else "4b5166",
        0.84,
    )
    if not mom:
        # Gathered ribbing below the trouser folds.
        x, d, y = (540, 50, 1372) if right else (340, -39, 1399)
        r = 43 if right else 46
        rows = []
        for dy, k in (
            (-4, 0.98),
            (0, 1.035),
            (3, 1.025),
            (21, 1.0),
            (28, 0.967),
            (30, 0.91),
        ):
            row = []
            for i in range(96):
                t = tau * i / 96
                w = r * k + 0.71 * cos(32 * t)
                row.append((x + w * sin(t), d - 1.07 * w * cos(t), y + dy + 2 * sin(t)))
            rows.append(row)
        _shell(put, label + " · 罗纹裤脚", rows, "2a3044", 0.86, 0.90)


def _power(v, f):
    return copysign(abs(v) ** f, v)


def _shoe(put, mom, right, label):
    """Horizontal sections of the last, registered to a rotated foot axis."""
    if mom:
        cx, cd, yaw, back, front, width = (
            (603, 21, 0.654, -61, 178, 63) if right else (366, 0, 0.208, -58, 179, 64)
        )
        floor = 1518
    else:
        cx, cd, yaw, back, front, width = (
            (538, 50, 0.665, -58, 173, 59)
            if right
            else (338, -39, -0.186, -50, 167, 59)
        )
        floor = 1514
    ca, sa = cos(yaw), sin(yaw)

    # Fit the cross section of the last at the ankle, vamp and toe.
    # Each triple is (level, width multiplier, lateral centre shift).
    if mom and right:
        fit = [
            (1350, 0.99, 0),
            (1373, 0.985, 1),
            (1410, 0.966, 5),
            (1426, 0.98, 3),
            (1446, 0.94, -2),
            (1460, 0.936, -5),
            (1476, 0.965, -2),
            (1498, 1.0, 0),
        ]
    elif mom:
        fit = [
            (1348, 0.96, 0),
            (1372, 0.94, 1),
            (1393, 0.925, 3),
            (1417, 0.882, 5),
            (1435, 0.85, 3),
            (1453, 0.87, -1),
            (1470, 0.93, 0.5),
            (1489, 1.0, 1),
        ]
    elif right:
        fit = [
            (1394, 0.89, 6),
            (1408, 0.904, 6),
            (1425, 0.965, 2),
            (1444, 1.0, 1),
            (1467, 1.038, 1),
            (1486, 1.025, 1),
            (1505, 1.0, 1),
        ]
    else:
        fit = [
            (1407, 0.93, 0),
            (1419, 0.89, 3),
            (1433, 0.816, 4),
            (1463, 0.853, 5),
            (1476, 0.89, 4),
            (1495, 0.957, 1),
            (1512, 0.99, -0.5),
        ]

    def point(u, v, y):
        for h, (level, size, shift) in enumerate(fit[1:]):
            if y < level:
                start, size0, shift0 = fit[h]
                t = max(0, (y - start) / (level - start))
                size = size0 + (size - size0) * t
                shift = shift0 + (shift - shift0) * t
                break
        return (cx + (ca * u + sa * v) * size + shift, cd + sa * u - ca * v, y)

    def edge(row, t, dx=0):
        y, a, b, w, _, curve = row
        # Angle 0 is the toe tip, pi the heel.
        l = _power(cos(t), 0.77 + 0.23 * curve)
        v = a + (b - a) * (0.5 + 0.5 * l)
        taper = 1 + (0.12 * l + 0.05 * l * l - 0.07) * (1 - curve)
        u = w * _power(sin(t), 0.72 + 0.28 * curve) * taper
        toe = max(0, (v - front + 49) / 49) ** 2
        y -= toe * (4 if mom else 8)
        if curve > 0.76 and mom:
            y += max(0, min(1, (1377 - y) / 14)) * (3 * cos(t) + 1.8 * sin(t))
        return point(u + dx, v, y)

    def part(title, color, rows, subdiv=1, rough=0.64, n=56):
        rings = []
        weights = []
        for row in _soft(rows, subdiv):
            rings.append([edge(row, tau * j / n) for j in range(n)])
            weights.extend([min(1, max(0, row[4]))] * n)
        return _shell(put, label + " · " + title, rings, color, weights, rough)

    def oval(level, sz, weight=0.12):
        return (level, sz * back, sz * front, sz * width, weight, 0)

    if mom:
        part(
            "雪地靴底",
            "e2bf92",
            [
                oval(1495, 0.975),
                oval(1496, 0.995),
                oval(1498, 1),
                oval(1513, 1),
                oval(1516, 0.993),
                oval(floor, 0.97),
            ],
            rough=0.72,
        )
        part(
            "外底滚边",
            "ddb17e",
            [
                oval(1490, 0.95, 0.76),
                oval(1491, 0.991, 0.67),
                oval(1493, 1.002, 0.65),
                oval(1496, 0.998, 0.55),
                oval(1497, 0.98, 0.38),
            ],
            rough=0.65,
        )
        last = [
            oval(1494, 0.959),
            oval(1489, 0.974, 0.76),
            oval(1479, 0.971, 0.9),
            (1466, back + 2, front - 11, width * 0.95, 1, 0.07),
            (1456, -56, front - 26, width * 0.926, 1, 0.14),
            (1447, -55, front - 57, width * 0.9, 1, 0.24),
            (1437, -53, front - 87, width * 0.865, 1, 0.52),
            (1421, -52, 64, width * 0.808, 1, 0.87),
            (1402, -54, 56, width * 0.79, 1, 0.95),
            (1371, -57, 55, width * 0.82, 1, 1),
            (1355, -56, 55, width * 0.83, 1, 1),
            (1350, -54, 53, width * 0.8, 1, 1),
        ]
        part("麂皮靴面", "cc9f70", last, 3, 0.89)
        # The panel seam runs around the ankle and toward the sole at the sides.
        for side in (-1, 1):
            line = []
            for row in _soft(last, 4):
                y = row[0]
                angle = (
                    1.81
                    - 0.18 * exp(-(((y - 1440) / 33) ** 2))
                    + 0.45 * max(0, (y - 1447) / 48)
                )
                line.append(edge(row, side * angle, 0.68 * side))
            _pipe(put, label + " · 靴筒包缝", line, 1.48, "d8b083", 0.81)
        welt = []
        candidates = list(_soft(last, 24))
        for i in range(45):
            t = (i - 22) * 1.63 / 22
            h = 1434 + 12 * (1 - cos(t))
            row = min(candidates, key=lambda a: abs(a[0] - h))
            welt.append(edge(row, t))
        _pipe(put, label + " · 靴面车线", welt, 1.9, "debb92", 0.86)
        # Shearling crown formed by a fully enclosed loop around the leg.
        top = 1354 if right else 1357
        rings = []
        for dy, r in (
            (-8, 41),
            (-10, 47),
            (-8, 53),
            (-5, 56),
            (0, 57),
            (6, 55),
            (9, 51),
            (8, 46),
            (4, 41),
            (0, 38),
            (-5, 39),
        ):
            row = []
            for i in range(96):
                t = tau * i / 96
                w = r + 1.04 * sin(17 * t + dy * 0.07) + 0.53 * cos(37 * t)
                row.append(
                    point(
                        w * sin(t),
                        1.09 * w * cos(t),
                        top + dy + 3 * cos(t) + 1.8 * sin(t) + 0.62 * cos(19 * t),
                    )
                )
            rings.append(row)
        _ring_band(put, label + " · 羊羔绒靴口", rings, "fff0d7", 0.62)
        # Shallow paired welt stitching traces both sides of the rear quarter.
        for side in (-1, 1):
            stripe = [
                edge(oval(floor - 12.5, 1, 0), side * tau * i / 64)
                for i in range(18, 33)
            ]
            _pipe(put, label + " · 立体绲边", stripe, 0.75, "cca575", 0.3, 6)
    else:
        sole = 1483 if right else 1486
        part(
            "深蓝橡胶底",
            "182537",
            [
                oval(1503, 0.985, 0.02),
                oval(1505, 0.999, 0),
                oval(1511, 1, 0),
                oval(floor, 0.979, 0),
            ],
            rough=0.60,
        )
        part(
            "轻质中底",
            "f5e8d9",
            [
                oval(sole, 0.945, 0.44),
                oval(sole + 1, 0.976, 0.44),
                oval(sole + 5, 0.999, 0.36),
                oval(1500, 1.004, 0.17),
                oval(1504, 1, 0.08),
                oval(1507, 0.988, 0),
            ],
            rough=0.72,
        )
        part(
            "鞋底沿",
            "ddcdb8",
            [
                oval(sole - 2, 0.95, 0.73),
                oval(sole, 0.985, 0.69),
                oval(sole + 2, 0.98, 0.55),
            ],
        )
        lift = 0 if right else 15
        shoe = [
            oval(sole + 1, 0.954, 0.90),
            oval(sole - 5, 0.97, 0.98),
            (1464, back + 2, front - 8, width * 0.93, 1, 0.08),
            (1455, back + 3, front - 24, width * 0.916, 1, 0.11),
            (1448, back + 4, front - 44, width * 0.89, 1, 0.15),
            (1436 + lift * 0.23, back + 5, front - 65, width * 0.857, 1, 0.21),
            (1422 + lift * 0.43, back + 5, 81, width * 0.845, 1, 0.58),
            (1412 + lift * 0.55, back + 2, 69, width * 0.829, 1, 0.78),
            (1405 + lift * 0.65, back, 59, width * 0.831, 1, 0.94),
            (1398 + lift * 0.74, back + 2, 56, width * 0.80, 0.87, 1),
            (1396 + lift * 0.84, back + 6, 54, width * 0.722, 0.86, 1),
        ]
        part("奶白运动鞋面", "f1e1cc", shoe, 3, 0.66)
        # Two diagonal woven tapes on both quarters, including the far side.
        for side in (-1, 1):
            for k in (0, 1):
                ribbons = []
                for row in _soft(shoe[:9], 2):
                    u = (sole - row[0]) / (sole - shoe[8][0])
                    a = 1.32 + 0.39 * k + 0.32 * u
                    section = []
                    for j in range(10):
                        phi = j * tau / 10
                        section.append(
                            edge(
                                row,
                                (a + 0.094 * cos(phi)) * side,
                                (0.62 + 1.3 * sin(phi)) * side,
                            )
                        )
                    ribbons.append(section)
                _shell(put, label + " · 蓝色织带", ribbons, "4979b4", 0.62, 0.69)
        # The laces follow the curved vamp, with mild, alternating slant.
        for idx, row in enumerate(list(_soft(shoe[3:10], 4))[3:22:4]):
            cord = []
            for j in range(27):
                t = (j - 13) * 0.045
                x, d, y = edge(row, t)
                cord.append(
                    (x + sa * 2.3, d - ca * 2.3, y - 1.5 + (-1) ** idx * 3.5 * t)
                )
            _pipe(put, label + " · 鞋带", cord, 2.95, "fff8e7", 0.88, 9)
        # Soft rolled collar.
        y = 1401 + lift
        rings = []
        for dy, r in (
            (-5, 39),
            (-6, 44),
            (-4, 48),
            (0, 49),
            (6, 47),
            (9, 45),
            (6, 41),
            (0, 40),
        ):
            rings.append(
                [
                    point(
                        r * sin(tau * i / 48),
                        r * 1.077 * cos(tau * i / 48),
                        y + dy + 3.2 * cos(tau * i / 48),
                    )
                    for i in range(48)
                ]
            )
        _ring_band(put, label + " · 鞋口包边", rings, "e8d8c4", 0.85)
        for k in range(8):
            v = -36 + k * 25
            rise = 4 if k == 7 else 0
            w = width * (0.59 + 0.16 * sin(k * 0.5))
            path = [point(w * (i / 5 - 1), v, floor - 1.1 - rise) for i in range(11)]
            _pipe(put, label + " · 鞋底横纹", path, 0.98, "25364a", 0, 6)


def _ring_band(put, label, rings, color, weight):
    n = len(rings[0])
    verts = [p for row in rings for p in row]
    faces = []
    for j in range(len(rings)):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, b, (b + n) % len(verts), (a + n) % len(verts)))
    put(label, verts, faces, color, weight, 0.85)


def build(mom, put):
    for right in (False, True):
        label = "左" if right else "右"
        _leg(put, mom, right, label)
        _shoe(put, mom, right, label)
