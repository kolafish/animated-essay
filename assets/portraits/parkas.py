"""Dimensioned winter coats, drafted in each original 1024 × 1536 portrait.

Distances are pixel units before scene scaling. Positive depth is away from
camera. Body and arms have closed, shaped sections including the back. Small
pieces such as flaps and facings are separately selectable in Blender.
"""

import itertools
from bisect import bisect_right
from collections import defaultdict
from math import asin, copysign, cos, exp, pi, sin, sqrt
from random import Random

TAU = pi * 2


def _ease(x):
    t = max(0.0, min(1.0, x))
    return t * t * (3 - 2 * t)


def _curve(rows):
    """Shape-preserving splines for measured sections of a padded garment."""
    ts, *data = zip(*rows)
    coeffs = []
    for col in data:
        d = [(v - u) / (b - a) for v, u, b, a in zip(col[1:], col, ts[1:], ts)]
        m = (
            [d[0]]
            + [
                0 if l * r <= 0 else 2 * l * r / (l + r)
                for l, r in itertools.pairwise(d)
            ]
            + [d[-1]]
        )
        coeffs.append(
            [
                (
                    x,
                    u * (b - a),
                    3 * (y - x) - (2 * u + v) * (b - a),
                    2 * (x - y) + (u + v) * (b - a),
                )
                for x, y, u, v, a, b in zip(col, col[1:], m, m[1:], ts, ts[1:])
            ]
        )

    def point(t):
        i = min(len(ts) - 2, max(0, bisect_right(ts, t) - 1))
        u = max(0, min(1, (t - ts[i]) / (ts[i + 1] - ts[i])))
        return tuple(
            a + u * (b + u * (c + u * d)) for a, b, c, d in (k[i] for k in coeffs)
        )

    return point


def _power(v, p):
    return copysign(abs(v) ** p, v)


def _surface(put, name, fun, shade, steps, rays=48, rough=0.62):
    verts = []
    faces = []
    strength = []
    for j, t in enumerate(steps):
        for i in range(rays):
            x, d, y, w = fun(t, TAU * i / rays)
            verts.append((x, d, y))
            strength.append(w)
            if j:
                a = (j - 1) * rays + i
                b = (j - 1) * rays + (i + 1) % rays
                faces.append((a, a + rays, b + rays, b))
    faces.append(tuple(range(rays)))
    faces.append(tuple(reversed(range(len(verts) - rays, len(verts)))))
    return put(name, verts, faces, shade, texture=strength, rough=rough)


def _sampling(rows, size=6):
    keys = [p[0] for p in rows]
    result = []
    for a, b in itertools.pairwise(keys):
        n = 1 + int((b - a) / size)
        result.extend(a + i * (b - a) / n for i in range(n))
    return [*result, keys[-1]]


def _oval(put, name, x, d, y, rx, rd, ry, shade, texture=1.0, rough=0.53):
    def at(t, a):
        c = cos(t)
        return x + rx * c * sin(a), d - rd * c * cos(a), y + ry * sin(t), texture

    _surface(
        put, name, at, shade, [(i / 16 - 0.5) * 3.12 for i in range(17)], 24, rough
    )


def _body(put, mom, shade):
    # y, left edge, right edge, depth centre, half thickness
    if mom:
        rows = [
            (361, 355, 571, 19, 39),
            (369, 327, 584, 13, 66),
            (378, 306, 640, 4, 101),
            (405, 291, 654, 3, 120),
            (450, 289, 654, 1, 135),
            (496, 303, 650, -1, 142),
            (552, 323, 643, -4, 141),
            (598, 338, 639, -2, 133),
            (618, 344, 639, 0, 124),
            (633, 356, 638, 0, 117),
            (648, 367, 637, 0, 109),
            (657, 365, 635, 0, 108),
            (679, 349, 636, 1, 116),
            (715, 330, 638, 2, 126),
            (777, 306, 658, 4, 141),
            (831, 286, 674, 5, 151),
            (891, 272, 687, 4, 160),
            (938, 261, 695, 4, 167),
            (958, 256, 699, 4, 169),
            (966, 257, 697, 4, 168),
            (974, 266, 685, 4, 160),
            (976, 279, 674, 4, 151),
        ]
        waist = 653
        power = 0.87
    else:
        rows = [
            (373, 359, 562, 16, 62),
            (394, 338, 590, 16, 90),
            (420, 321, 612, 8, 112),
            (457, 307, 637, 6, 126),
            (504, 310, 650, 3, 134),
            (546, 324, 651, 2, 139),
            (558, 326, 650, 2, 136),
            (565, 330, 651, 1, 140),
            (605, 334, 646, 1, 141),
            (660, 336, 642, 0, 138),
            (729, 326, 648, 1, 139),
            (775, 319, 651, 2, 146),
            (822, 314, 659, 3, 152),
            (898, 303, 682, 4, 159),
            (941, 297, 690, 6, 163),
            (964, 299, 693, 6, 163),
            (976, 301, 693, 6, 160),
            (1004, 299, 692, 6, 165),
            (1020, 298, 694, 6, 166),
            (1025, 299, 690, 6, 163),
            (1029, 303, 683, 6, 160),
            (1033, 316, 672, 6, 147),
        ]
        waist = 794
        power = 0.85
    section = _curve(rows)

    def amount(y, a):
        # Side/back ripples and compressed areas around the waist and hem.
        p = (
            1.7 * sin(9 * a + y * 0.019)
            + 1.15 * cos(17 * a - y * 0.024)
            + 1.12 * sin(5 * a + y * 0.066)
        )
        if mom:
            e = exp(-(((y - waist) / 33) ** 2))
            p += e * (3.5 * sin(31 * a) + 2.75 * cos(42 * a) + 1.4 * sin(58 * a))
            p -= 1.6 * exp(-(((y - 646) / 2.8) ** 2)) + 1.6 * exp(
                -(((y - 661) / 3) ** 2)
            )
            p += 0.75 * sin(24 * a + y * 0.021) * exp(-(((y - 532) / 118) ** 2))
            if cos(a) < 0:
                gather = 2.3 * sin(27 * a + 0.015 * y) + 1.6 * cos(36 * a - y / 55)
                p += gather * exp(-(((y - waist) / 117) ** 2))
                p -= 2.5 * exp(-(((y - 946) / 4) ** 2))
        else:
            p -= 3 * exp(-(((y - 925) / 4) ** 2))
            p += 1.2 * sin(15 * a + y / 14) * exp(-(((y - 826) / 120) ** 2))
            p -= 2 * exp(-(((y - 1020) / 3) ** 2))
            if cos(a) < 0:
                for line in (557, 736, 922, 1013):
                    t = y - line + 12 * sin(a) ** 2
                    p -= 5.2 * exp(-((t / 5) ** 2)) + 4.6 * exp(-((t / 23) ** 2))
        return p

    def body(y, a):
        l, r, d, rd = section(y)
        sn, cs = sin(a), cos(a)
        w = (r - l) * 0.5
        p = amount(y, a)
        x = (r + l) / 2 + (w + p) * _power(sn, power)
        depth = d - (rd + p) * _power(cs, power)
        # Curving hem from side to centre; extra coverage on front.
        v = (
            y
            + _ease((y - (911 if mom else 972)) / 58)
            * (21 if mom else 13)
            * abs(cs) ** 1.25
        )
        wt = 1.0
        if mom and y < 490:
            wt = _ease((y - 341 - max(0, abs(x - 465) - 85) * 0.48) / 10)
            # Leave room for the dark knit under the thinner lapel. The
            # painted brown collar on the old liner must stay inside the coat.
            depth += (
                43
                * _ease((x - 383) / 30)
                * _ease((470 - x) / 30)
                * _ease((420 - y) / 26)
                * _ease((y - 355) / 17)
                * _ease(cs / 0.75)
            )
        if not mom:
            wt = _ease((y - 383) / 17)
        return x, depth, v, wt

    def front(x, y):
        # Invert the downturned hem for the bottom of the placket.
        if y > (911 if mom else 972):
            yy = y
            for _ in range(5):
                l, r, d, rd = section(yy)
                a = asin(
                    _power(
                        min(0.997, max(-0.997, (2 * x - l - r) / (r - l))), 1 / power
                    )
                )
                target = (
                    y
                    - _ease((yy - (911 if mom else 972)) / 58)
                    * (21 if mom else 13)
                    * abs(cos(a)) ** 1.25
                )
                yy = (yy + target) * 0.5
            y = yy
        l, r, d, rd = section(y)
        u = (2 * x - l - r) / (r - l)
        a = asin(_power(min(0.997, max(-0.997, u)), 1 / power))
        p = amount(y, a)
        return d - (rd + p) * max(0.02, 1 - abs(u) ** (2 / power)) ** (power / 2)

    _surface(
        put,
        "收腰风衣 · 羽绒内胆" if mom else "藏蓝羽绒衣身",
        body,
        shade,
        _sampling(rows, 4),
        144,
    )
    return front


def _sleeves(put, mom, shade):
    # Each sleeve is cut separately. The elbows are behind the shoulders at
    # the elbow crease, bringing wrists forward into the pocket openings.
    if mom:
        left = [
            (392, 306, 337, 12, 18),
            (417, 285, 352, 11, 42),
            (453, 281, 369, 6, 55),
            (484, 269, 369, 2, 63),
            (529, 255, 363, 2, 63),
            (568, 234, 358, 5, 65),
            (591, 224, 351, 6, 68),
            (610, 216, 344, 5, 68),
            (627, 209, 340, -5, 68),
            (644, 208, 333, -21, 67),
            (662, 211, 334, -40, 66),
            (681, 216, 340, -62, 67),
            (709, 227, 351, -90, 64),
            (733, 238, 359, -115, 59),
            (754, 252, 366, -133, 54),
            (769, 264, 363, -141, 48),
            (784, 277, 348, -145, 36),
            (798, 293, 326, -141, 17),
            (802, 299, 312, -138, 7),
        ]
        right = [
            (402, 597, 646, 12, 34),
            (429, 586, 663, 10, 51),
            (452, 599, 682, 7, 60),
            (478, 604, 698, 5, 62),
            (495, 610, 691, 3, 60),
            (511, 615, 682, 4, 60),
            (547, 620, 697, 10, 61),
            (579, 625, 713, 12, 62),
            (596, 625, 717, 13, 61),
            (619, 620, 713, 5, 59),
            (640, 612, 718, -18, 61),
            (654, 610, 723, -35, 62),
            (671, 605, 719, -61, 62),
            (695, 605, 727, -82, 64),
            (717, 615, 727, -101, 61),
            (741, 616, 722, -118, 55),
            (757, 628, 718, -130, 51),
            (771, 642, 710, -130, 46),
            (791, 660, 690, -116, 27),
            (802, 667, 680, -102, 8),
        ]
    else:
        left = [
            (448, 322, 356, 9, 24),
            (461, 305, 371, 10, 41),
            (489, 288, 379, 12, 51),
            (524, 267, 384, 11, 64),
            (550, 256, 384, 9, 68),
            (565, 254, 384, 7, 67),
            (582, 242, 384, 8, 70),
            (610, 229, 380, 8, 72),
            (639, 217, 368, 12, 76),
            (658, 214, 364, 11, 74),
            (677, 210, 357, 1, 74),
            (707, 211, 356, -20, 76),
            (733, 215, 353, -47, 78),
            (748, 219, 360, -64, 77),
            (770, 225, 372, -85, 73),
            (793, 238, 382, -100, 72),
            (807, 248, 381, -111, 69),
            (823, 256, 389, -117, 65),
            (839, 266, 394, -122, 61),
            (855, 278, 383, -124, 55),
            (876, 297, 363, -122, 39),
            (890, 314, 348, -115, 25),
            (898, 322, 336, -110, 10),
        ]
        right = [
            (455, 600, 622, 19, 22),
            (471, 589, 643, 13, 42),
            (504, 588, 668, 8, 55),
            (532, 603, 683, 6, 58),
            (560, 637, 691, 2, 54),
            (588, 641, 712, 5, 57),
            (623, 643, 731, 12, 61),
            (645, 640, 733, 12, 60),
            (683, 637, 749, 4, 63),
            (706, 634, 750, -9, 66),
            (728, 637, 760, -24, 69),
            (752, 643, 759, -50, 71),
            (781, 644, 754, -74, 68),
            (815, 632, 745, -92, 64),
            (849, 626, 733, -112, 62),
            (864, 630, 726, -116, 54),
            (882, 651, 716, -109, 39),
            (897, 666, 699, -101, 16),
            (899, 676, 687, -96, 7),
        ]
    for side, rows in enumerate((left, right)):
        sect = _curve(rows)

        def arm(y, a, sect=sect, side=side):
            l, r, d, rd = sect(y)
            sn, cs = sin(a), cos(a)
            flat = _ease(rd / 40)
            inner = sn * (1 if side == 0 else -1)
            p = sin(5 * a + 0.063 * y) * 1.65 + sin(a * 8 + y * 0.043) * 1.35
            if mom:
                p += exp(-(((y - 622) / 40) ** 2)) * (
                    3.25 * cos(y * 0.19 + inner * 2) + 1.6 * sin(y * 0.34 - 3 * inner)
                )
                p += exp(-(((y - 559) / 90) ** 2)) * 1.42 * cos(y * 0.07 + 7 * inner)
                p -= 4 * exp(-(((y - 742 + 17 * inner) / 5) ** 2))
            else:
                for seam in [565, 648, 712, 786, 848]:
                    k = y - seam - 8 * inner - 3 * cs
                    p -= 4.3 * exp(-((k / 4) ** 2))
                    p += 2.6 * exp(-(((k - 13) / 12) ** 2))
                p += 2 * sin(y * 0.157 + 2 * inner) * exp(-(((y - 702) / 43) ** 2))
            p *= flat
            x = (r + l) / 2 + ((r - l) / 2 + p) * _power(sn, 0.91)
            depth = d - (rd + p) * _power(cs, 0.91)
            return x, depth, y, 1.0

        _surface(
            put,
            "袖子 · " + ("右" if not side else "左"),
            arm,
            shade,
            _sampling(rows, 3.5),
            54,
        )


def _pad(put, name, rows, shade, tex=1.0, exponent=0.68, n=48):
    profile = _curve(rows)

    def sweep(y, a):
        x, d, rx, rd, rot = profile(y)
        c, s = cos(rot), sin(rot)
        u, v = rx * _power(sin(a), exponent), -rd * _power(cos(a), exponent)
        if name == "连帽 · 蓬松外层":
            v += _ease(v / 34) * (
                3.7 * sin(6 * a - y / 31)
                + 2 * sin(9 * a + y / 32)
                - 3.5 * exp(-((u / 7) ** 2))
            )
        if name == "黑色针织内搭":
            y += 12 * max(0.0, cos(a)) ** 3 * (1.0 - _ease((y - 350) / 20))
        return x + c * u - s * v, d + s * u + c * v, y, tex

    _surface(put, name, sweep, shade, _sampling(rows, 4), n)
    if name.startswith("宽翻领"):
        marks = (
            ((298, 469), (347, 481))
            if name.endswith("右")
            else ((654, 480), (682, 473))
        )
        for i, (x, y) in enumerate(marks):
            # Place a press stud on the folded front by solving its lowest
            # depth, then align the setting with the local tangent plane.
            a = min(
                (TAU * j / 640 for j in range(640)),
                key=lambda a: 5.0 * abs(sweep(y, a)[0] - x) + sweep(y, a)[1],
            )

            def snap(t, b, a=a, y=y):
                px, dd, yy, _ = sweep(y, a)
                cx, dc, _, _ = sweep(y, a + 0.005)
                dx, dy = cx - px, dc - dd
                norm = max(0.0001, sqrt(dx**2 + dy**2))
                dx, dy = dx / norm, dy / norm
                lift = 1.7 + 2.8 * sin(t)
                u, v = 7.85 * cos(t) * sin(b), 7.85 * cos(t) * cos(b)
                return px + dx * u + dy * lift, dd + dy * u - dx * lift, yy + v, 0.0

            _surface(
                put,
                name + f" · 子母扣 {i + 1}",
                snap,
                "474649",
                [(i / 14 - 0.5) * 3.12 for i in range(15)],
                24,
                0.35,
            )


def _shearling(put, left):
    """Low fleece lining following the edge of the open parka."""
    if left:
        rows = [
            (302, 407, 418, -8, 8),
            (308, 392, 429, -18, 32),
            (319, 375, 435, -28, 52),
            (343, 355, 436, -43, 66),
            (360, 349, 436, -57, 72),
            (374, 351, 434, -75, 72),
            (387, 358, 440, -98, 64),
            (401, 383, 451, -114, 58),
            (421, 418, 461, -131, 43),
            (442, 451, 471, -139, 30),
            (452, 463, 474, -137, 20),
            (457, 469, 473, -134, 9),
        ]
    else:
        rows = [
            (304, 561, 573, -10, 8),
            (311, 545, 581, -19, 31),
            (322, 541, 598, -32, 51),
            (340, 541, 620, -45, 64),
            (359, 542, 637, -61, 69),
            (375, 543, 649, -79, 72),
            (385, 542, 648, -96, 66),
            (403, 540, 627, -117, 55),
            (422, 542, 597, -134, 42),
            (440, 546, 572, -140, 30),
            (450, 546, 558, -137, 22),
            (457, 546, 550, -134, 7),
        ]
    sect = _curve(rows)

    def panel(y, a):
        l, r, d, rd = sect(y)
        # Take volume off the neck side. Leave the outside edge and the
        # pointed end against the zipper so the lining still meets the lapel.
        top = 1 - _ease((y - 373) / 68)
        inset = 0.17 * (r - l) * top
        if left:
            r -= inset
        else:
            l += inset
        s, c = sin(a), cos(a)
        x = (l + r) * 0.5 + (r - l) * 0.5 * _power(s, 0.93)
        depth = d - rd * (0.08 * top + (1 - 0.26 * top) * _power(c, 0.89))
        return x, depth + s * (-7 if left else 7), y + 10 * top

    # Scatter overlapping tufts on the surface, not at the grid vertices.
    # Measure in 3D so each tuft wraps across the fold and the ring seam.
    rng = Random(310 if left else 312)
    tufts = defaultdict(list)
    for _ in range(1450):
        x, d, y = panel(rng.uniform(rows[0][0], rows[-1][0]), rng.uniform(0, TAU))
        radius = rng.uniform(3.1, 6.7)
        tuft = (x, d, y, radius**-2, rng.uniform(1.1, 2.2))
        for band in range(int(y - radius), int(y + radius) + 1):
            tufts[band].append(tuft)

    def cut(y, a):
        x, d, height = panel(y, a)
        pile = 0.0
        for u, v, w, scale, weight in tufts[int(height)]:
            q = ((x - u) ** 2 + (d - v) ** 2 + (height - w) ** 2) * scale
            if q < 1:
                pile += weight * (1 - q) ** 2
        # Compress overlapping curls, especially at the narrow ends.
        loft = 2.5 * (1 - exp(-pile * 0.65)) * _ease(sect(y)[3] / 28)
        return x + loft * sin(a), d - loft * cos(a), height, 0.0

    _surface(
        put,
        "羊羔绒 · " + ("右" if left else "左"),
        cut,
        "f4d4a4",
        _sampling(rows, 1.25),
        144,
        0.92,
    )


def _wrap_uv(ob, uv, strength):
    if ob is not None:
        import numpy as np

        me = ob.data
        ids = np.empty(len(me.loops), dtype="i")
        me.loops.foreach_get("vertex_index", ids)
        me.uv_layers["Cut"].uv.foreach_set(
            "vector", np.asarray(uv, dtype="f")[ids].ravel()
        )
        me.attributes["Pigment"].data.foreach_set(
            "value", np.full(len(me.vertices), strength, dtype="f")
        )
        me.update()


def _skin(put, mom):
    # The reference neck is partially hidden by the collar. Extend only the
    # visible skin tones around its sides, preserving the shadow of the chin.
    if mom:
        rows = [
            (260, 504, -11, 49, 50),
            (288, 502, -13, 53, 54),
            (317, 499, -15, 52, 54),
            (344, 496, -17, 49, 52),
            (363, 494, -19, 57, 60),
            (394, 495, -12, 84, 75),
        ]
    else:
        rows = [
            (301, 497, -12, 71, 64),
            (338, 498, -20, 69, 68),
            (365, 496, -28, 64, 67),
            (391, 496, -32, 61, 67),
            (419, 495, -37, 63, 70),
            (445, 500, -44, 66, 75),
            (461, 506, -35, 73, 61),
        ]
    profile = _curve(rows)
    uv = []

    def cut(y, a):
        x, d, rx, rd = profile(y)
        sn, cs = sin(a), cos(a)
        if mom:
            t = _ease((y - 313) / 47)
            u = 482 + (34 - 10 * t) * sn
            v = 332 + 21 * t
        else:
            t = _ease((y - 372) / 79)
            u = 507 + 10 * t + (18 - 10 * t) * sn
            v = 384 + 62 * t
        uv.append((u / 1024, 1.0 - v / 1536))
        return x + rx * sn, d - rd * cs, y, 0.84

    ob = _surface(
        put, "颈部", cut, "e5ac8b" if mom else "e39e7a", _sampling(rows, 2.7), 80, 0.53
    )
    _wrap_uv(ob, uv, 0.67)


def _neck(put, mom, shade):
    _skin(put, mom)
    if mom:
        _pad(
            put,
            "立领内里",
            [
                (295, 477, 42, 58, 14, 0),
                (302, 490, 31, 84, 26, 0),
                (319, 491, 26, 100, 32, 0),
                (350, 490, 22, 109, 46, 0),
                (371, 487, 21, 101, 59, 0),
            ],
            "372824",
            0.0,
            0.86,
        )
        _pad(
            put,
            "黑色针织内搭",
            [
                (346, 491, -17, 69, 67, 0),
                (350, 493, -18, 75, 73, 0),
                (357, 493, -20, 76, 77, 0),
                (369, 494, -27, 86, 82, 0),
                (399, 495, -43, 99, 99, 0),
                (448, 510, -50, 91, 105, 0),
                (470, 511, -44, 75, 100, 0),
                (494, 516, -47, 50, 99, 0),
                (517, 520, -92, 14, 54, 0),
            ],
            "292629",
            0.99,
            0.93,
            68,
        )
        _pad(
            put,
            "连帽 · 背面",
            [
                (319, 483, 92, 72, 41, 0),
                (335, 480, 105, 111, 61, 0),
                (375, 474, 109, 142, 87, 0),
                (414, 474, 115, 153, 94, 0),
                (452, 471, 130, 132, 76, 0),
                (493, 470, 139, 85, 39, 0),
                (503, 470, 140, 21, 6, 0),
            ],
            shade,
            0,
            0.92,
        )
        _shearling(put, True)
        _shearling(put, False)
        _pad(
            put,
            "宽翻领 · 右",
            [
                (338, 352, 1, 9, 8, -0.32),
                (348, 343, -3, 17, 21, -0.37),
                (361, 337, -9, 27, 48, -0.41),
                (383, 331, -32, 45, 59, -0.35),
                (406, 335, -55, 63, 66, -0.36),
                (436, 349, -72, 95, 63, -0.45),
                (454, 359, -77, 102, 59, -0.53),
                (467, 373, -89, 104, 49, -0.53),
                (484, 406, -105, 89, 35, -0.49),
                (500, 465, -127, 41, 25, -0.43),
                (526, 510, -136, 9, 12, -0.3),
            ],
            shade,
            0.998,
            0.6,
        )
        _pad(
            put,
            "宽翻领 · 左",
            [
                (370, 639, 1, 6, 16, 0.26),
                (387, 638, -31, 16, 45, 0.32),
                (404, 637, -43, 31, 57, 0.41),
                (417, 631, -55, 47, 65, 0.43),
                (442, 623, -77, 69, 62, 0.5),
                (467, 624, -92, 82, 48, 0.57),
                (482, 610, -108, 75, 40, 0.57),
                (507, 566, -131, 32, 23, 0.4),
                (525, 542, -136, 7, 11, 0.3),
            ],
            shade,
            0.998,
            0.6,
        )
    else:
        _pad(
            put,
            "圆领内衫",
            [
                (448, 518, -109, 24, 8, 0),
                (452, 518, -111, 30, 17, 0),
                (467, 519, -115, 28, 20, 0),
                (483, 520, -114, 24, 15, 0),
            ],
            "201e22",
            0.0,
            0.86,
        )
        _pad(
            put,
            "连帽 · 蓬松外层",
            [
                (309, 399, 73, 21, 13, 0.1),
                (315, 401, 78, 50, 37, 0.09),
                (331, 434, 82, 103, 69, 0.08),
                (355, 454, 79, 131, 94, 0.06),
                (384, 464, 73, 150, 113, 0.06),
                (427, 471, 69, 174, 128, 0.06),
                (464, 467, 79, 165, 112, 0.05),
                (516, 460, 114, 127, 69, 0.03),
                (553, 449, 142, 89, 40, 0),
                (571, 448, 146, 28, 9, 0),
            ],
            shade,
            0,
            0.9,
        )
        # The two halves of one stand collar meet under the zip. Keep the
        # hood lining recessed so it cannot draw a second collar in the V.
        _pad(
            put,
            "摇粒绒 · 右",
            [
                (373, 430, -17, 7, 16, -0.4),
                (381, 437, -37, 26, 44, -0.4),
                (392, 450, -61, 44, 55, -0.36),
                (408, 459, -77, 41, 53, -0.42),
                (435, 475, -95, 31, 41, -0.37),
                (457, 496, -114, 17, 23, -0.13),
                (471, 516, -119, 13, 15, -0.12),
                (481, 521, -113, 7, 10, 0),
            ],
            "f0a43b",
            0,
            0.82,
        )
        _pad(
            put,
            "摇粒绒 · 左",
            [
                (370, 559, -12, 8, 11, 0.32),
                (379, 560, -29, 20, 38, 0.21),
                (390, 561, -53, 24, 51, 0.23),
                (409, 564, -73, 31, 48, 0.21),
                (438, 558, -94, 28, 43, 0.33),
                (460, 551, -121, 17, 28, 0.21),
                (478, 541, -126, 11, 16, 0.1),
            ],
            "f0a43b",
            0,
            0.83,
        )
        _pad(
            put,
            "帽内里 · 藏蓝",
            [
                (318, 388, 31, 14, 16, -0.33),
                (338, 402, 29, 49, 36, -0.25),
                (361, 449, 24, 100, 52, -0.18),
                (387, 472, 22, 128, 58, -0.13),
                (401, 479, 18, 135, 61, -0.08),
                (416, 484, 12, 120, 58, -0.08),
                (433, 472, 8, 96, 51, -0.04),
            ],
            "30354e",
            0,
            0.86,
        )
        _pad(
            put,
            "防寒领 · 右",
            [
                (315, 365, 36, 9, 8, -0.51),
                (333, 347, 22, 22, 46, -0.45),
                (376, 328, 6, 26, 76, -0.27),
                (395, 335, -6, 35, 85, -0.28),
                (411, 361, -28, 65, 84, -0.41),
                (429, 387, -63, 91, 67, -0.38),
                (447, 401, -81, 106, 59, -0.42),
                (462, 424, -101, 92, 45, -0.42),
                (484, 465, -124, 57, 28, -0.31),
                (509, 511, -132, 11, 16, -0.2),
            ],
            shade,
            0.99,
            0.65,
        )
        _pad(
            put,
            "防寒领 · 左",
            [
                (365, 573, 32, 6, 12, 0.31),
                (386, 597, 6, 22, 59, 0.25),
                (399, 615, -18, 41, 79, 0.25),
                (411, 613, -48, 53, 81, 0.23),
                (421, 605, -66, 53, 77, 0.32),
                (445, 594, -90, 54, 55, 0.46),
                (471, 570, -107, 59, 43, 0.47),
                (504, 545, -129, 24, 21, 0.48),
            ],
            shade,
            0.99,
            0.67,
        )


def _piece(
    put,
    name,
    front,
    rows,
    xlim,
    shade,
    raise_by=5,
    depth=4,
    texture=1.0,
    corner=6,
    rough=0.6,
    rays=32,
):
    """A rounded raised pad following the front of the shell on both axes."""
    profile = _curve(rows)
    a, b = rows[0][0], rows[-1][0]

    def at(y, angle):
        l, r = profile(y)
        edge = min(y - a, b - y)
        radius = min(corner, (r - l) * 0.43)
        bevel = radius - sqrt(max(0.0, radius * radius - max(0, radius - edge) ** 2))
        w = (r - l) * 0.5 - bevel
        x = (l + r) * 0.5 + w * _power(sin(angle), 0.72)
        # Keep thickness along the curved panel; a slightly shallower rear
        # half intersects the lining to prevent floating shoulder details.
        v = y + xlim * ((x - (l + r) * 0.5) / w)
        bump = (
            depth - 0.85 * min(depth, corner) * (1 - _ease(edge / max(1, corner)))
        ) * _power(cos(angle), 0.48)
        d = front(x, v) - raise_by - bump
        return x, d, v, texture

    steps = sorted(
        {
            a + 0.4,
            a + 1,
            a + 2,
            a + 3,
            *_sampling(rows, 5),
            b - 3,
            b - 2,
            b - 1,
            b - 0.4,
        }
    )
    _surface(put, name, at, shade, steps, rays, rough)


def _details(put, mom, front, shade):
    if mom:
        # The storm placket follows the centre line of the tilted torso.
        _piece(
            put,
            "挡风襟",
            front,
            [
                (524, 489, 526),
                (589, 491, 532),
                (658, 493, 535),
                (795, 493, 539),
                (978, 488, 544),
                (994, 488, 544),
            ],
            0,
            shade,
            2.0,
            3.0,
            corner=3,
            rays=24,
        )
        _piece(
            put,
            "防水拉链",
            front,
            [
                (526, 520, 528),
                (578, 529, 537),
                (648, 534, 538),
                (783, 538, 541),
                (970, 542, 548),
                (994, 542, 549),
            ],
            0,
            "262226",
            4.0,
            2.0,
            corner=1,
            rays=14,
        )
        for i, (x, y) in enumerate(((552, 545), (553, 695), (563, 897)), 1):
            _piece(
                put,
                f"暗扣边贴 {i}",
                front,
                [(y - 30, x - 9, x + 7), (y + 30, x - 7, x + 9)],
                0,
                "242225",
                3.8,
                2.4,
                corner=2,
                rays=16,
            )
        for side in (0, 1):
            if side:
                pouch = [(749, 578, 653), (805, 587, 660), (906, 610, 661)]
                lid = [(741, 576, 655), (790, 586, 656)]
                skew = -4
            else:
                pouch = [(750, 350, 453), (821, 326, 447), (913, 305, 436)]
                lid = [(741, 360, 459), (787, 350, 454)]
                skew = 5
            label = ("右", "左")[side]
            _piece(
                put, "立体贴袋 · " + label, front, pouch, skew, shade, 3.7, 5.5, rays=48
            )
            _piece(put, "贴袋盖 · " + label, front, lid, skew, shade, 8.4, 6.5, rays=48)
        # Narrow exposed wrists between the folded-back cuffs and welts.
        _pad(
            put,
            "腕部 · 右",
            [
                (763, 319, -138, 9, 13, -0.43),
                (775, 342, -135, 25, 21, -0.36),
                (791, 343, -116, 24, 22, -0.34),
                (804, 351, -97, 20, 19, -0.34),
                (819, 363, -80, 13, 15, -0.34),
            ],
            "d79476",
            1,
            0.86,
            32,
        )
        _pad(
            put,
            "腕部 · 左",
            [
                (748, 666, -132, 8, 11, 0.4),
                (766, 666, -125, 20, 18, 0.3),
                (778, 653, -101, 19, 20, 0.33),
                (793, 643, -77, 18, 19, 0.33),
                (808, 634, -61, 13, 15, 0.33),
            ],
            "d79476",
            1,
            0.84,
            32,
        )
    else:
        _piece(
            put,
            "防风门襟",
            front,
            [
                (509, 515, 558),
                (656, 518, 571),
                (799, 521, 580),
                (915, 524, 583),
                (1042, 527, 590),
            ],
            0,
            shade,
            2.9,
            4.5,
            corner=3,
            rays=24,
        )
        _piece(
            put,
            "主拉链",
            front,
            [
                (503, 511, 518),
                (649, 513, 521),
                (809, 517, 523),
                (924, 518, 525),
                (1042, 523, 529),
            ],
            0,
            "151627",
            3.5,
            2.5,
            corner=1,
            rays=14,
        )
        _piece(
            put,
            "拉链胸袋",
            front,
            [(565, 577, 594), (588, 581, 597), (705, 589, 606)],
            -1,
            "171723",
            3.0,
            3.0,
            corner=3,
            rays=20,
        )
        _piece(
            put,
            "胸袋拉片",
            front,
            [(585, 585, 593), (618, 588, 596), (654, 589, 597)],
            0,
            "26232a",
            7.0,
            2.0,
            corner=1,
            rough=0.35,
            rays=16,
        )
        for side in (0, 1):
            if side:
                pouch = [(781, 592, 646), (814, 598, 654), (925, 639, 669)]
                lid = [(747, 587, 645), (817, 593, 659)]
                skew = -4
            else:
                pouch = [(780, 358, 424), (815, 362, 408), (927, 327, 359)]
                lid = [(744, 344, 511), (815, 368, 513)]
                skew = 3
            label = ("右", "左")[side]
            _piece(
                put, "斜插袋 · " + label, front, pouch, skew, shade, 2.0, 4.2, rays=28
            )
            _piece(
                put,
                "袋盖 · " + label,
                front,
                lid,
                skew,
                shade,
                7.8,
                6.3,
                corner=8,
                rays=48,
            )
        _piece(
            put,
            "袋盖小标",
            front,
            [(767, 429, 492), (798, 429, 492)],
            1,
            "25232b",
            14.5,
            1.7,
            corner=3,
            rays=20,
        )
        _pad(
            put,
            "腕部 · 右",
            [
                (844, 374, -128, 7, 8, -0.5),
                (857, 372, -133, 19, 21, -0.38),
                (882, 351, -115, 19, 24, -0.33),
                (895, 343, -103, 12, 11, -0.35),
            ],
            "c48260",
            1,
            0.93,
            32,
        )
        _pad(
            put,
            "腕部 · 左",
            [
                (827, 645, -120, 6, 10, 0.32),
                (849, 658, -104, 19, 18, 0.4),
                (867, 667, -95, 14, 16, 0.41),
                (882, 675, -71, 7, 8, 0.43),
            ],
            "b97753",
            1,
            0.98,
            32,
        )
        _oval(
            put,
            "底襟按扣",
            542,
            front(542, 1022) - 8,
            1022,
            9,
            4,
            10,
            shade,
            0.94,
            0.38,
        )


def _garment_shader(put, mom):
    """Avoid reprinting the edge of the hairstyle on the coat in side views."""
    if mom:
        outer = _curve(
            [
                (295, 399, 592),
                (306, 391, 597),
                (323, 373, 612),
                (342, 335, 627),
                (362, 309, 636),
                (383, 297, 648),
                (405, 277, 662),
                (430, 261, 673),
                (450, 265, 682),
                (467, 269, 698),
                (479, 265, 704),
                (500, 270, 683),
                (520, 260, 681),
                (545, 246, 693),
                (575, 231, 711),
                (593, 222, 718),
                (615, 213, 714),
                (640, 208, 718),
                (650, 208, 720),
            ]
        )
        chin = _curve(
            [
                (280, 407, 591),
                (298, 420, 573),
                (312, 434, 559),
                (324, 465, 529),
                (329, 493, 505),
                (330, 498, 498),
            ]
        )
    else:
        outer = _curve(
            [
                (307, 359, 390),
                (318, 343, 455),
                (335, 327, 537),
                (355, 316, 591),
                (381, 305, 619),
                (395, 300, 643),
                (406, 295, 667),
                (429, 291, 653),
                (458, 290, 644),
                (478, 290, 651),
                (490, 287, 661),
            ]
        )
        chin = _curve(
            [
                (295, 382, 612),
                (312, 388, 602),
                (332, 398, 588),
                (350, 409, 570),
                (366, 430, 548),
                (375, 447, 522),
                (381, 482, 485),
            ]
        )

    def wrap(name, vertices, faces, color, texture, rough):
        for i, (x, d, y) in enumerate(vertices):
            if texture[i] <= 0.001:
                continue
            if mom and 446 < y < 502:
                for bx, by in ((298, 469), (346, 483), (655, 484), (683, 476)):
                    texture[i] *= _ease(((x - bx) ** 2 + (y - by) ** 2 - 130) / 130)
            if name == "黑色针织内搭":
                texture[i] *= (
                    _ease((y - 359) / 7)
                    * _ease((x - 449 - 0.39 * (y - 360)) / 12)
                    * _ease((543 - x) / 14)
                )
            if not mom and 358 < y < 463 and name != "颈部":
                texture[i] *= 1.0 - _ease((x - 456 - 0.57 * (y - 375)) / 16) * _ease(
                    (549 - x) / 13
                ) * _ease((465 - y) / 12)
            if not mom and name.startswith(("防寒领", "藏蓝羽绒衣身")):
                # Fade out the old blue and silver lining in the source art,
                # retaining the zipper and snaps near the outer edge.
                texture[i] *= _ease((y - 419) / 23)
            if y < (650 if mom else 490):
                l, r = outer(y)
                texture[i] *= _ease((min(x - l, r - x) + 1) / 8)
            if y < (332 if mom else 383):
                l, r = chin(y)
                texture[i] *= _ease((max(l - x, x - r) + 2) / 8)
            if y >= (965 if mom else 1031):
                edge = (
                    (996 - 0.00058 * (x - 479) ** 2)
                    if mom
                    else (1046 - 0.00036 * (x - 493) ** 2)
                )
                texture[i] *= _ease((edge + 1 - y) / 5)
        return put(name, vertices, faces, color, texture=texture, rough=rough)

    return wrap


def build(mom, put):
    shade = "e9e3e5" if mom else "2e314c"
    coat = _garment_shader(put, mom)
    front = _body(coat, mom, shade)
    _sleeves(coat, mom, shade)
    _neck(coat, mom, shade)
    _details(coat, mom, front, shade)
