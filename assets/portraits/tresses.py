"""Swept crowns, interwoven waves and short feathered locks for two winter portraits.

Points are in the reference camera's pixel coordinates (right, away, down).
The silhouette curves are keyed to the approved winter outfit paintings.
"""

from collections import defaultdict
from math import pi
from random import Random

import numpy as np

FINE = True
_M = ("402c26", "53372e", "644437", "714f42", "805c4e", "916f61", "9f7869")
_B = ("1c161a", "251f22", "302629", "382d30", "42363a", "4a4044", "57484b")


def _sample(points, steps):
    """Cubic interpolation of a directed lock; width and height travel with it."""
    q = np.asarray([points[0], *points, points[-1]], dtype=float)
    i, t = np.divmod(np.arange(steps * (len(points) - 1)), steps)
    t = t[:, None] / steps
    p0, p1, p2, p3 = (q[i + j] for j in range(4))
    curve = p1 + 0.5 * t * (
        p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0))
    )
    return np.vstack((curve, q[-1]))


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-8)


def _axes(centers, reference):
    # A rotation-minimizing frame prevents flips in the bends of a ringlet.
    t = _unit(np.gradient(centers, axis=0))
    b = np.zeros_like(t)
    u = np.asarray(reference, dtype=float)
    for i, tangent in enumerate(t):
        u = u - tangent * (u @ tangent)
        if u @ u < 0.00001:
            u = np.array([1.0, 0.0, 0.0])
            u -= tangent * (u @ tangent)
        u = u / (u @ u) ** 0.5
        b[i] = u
    return np.cross(b, t), b


class Hair:
    def __init__(self, mom):
        self.rng = Random(208 if mom else 83)
        self.mom = mom
        self.colors = _M if mom else _B
        self.fiber = defaultdict(list)
        self.parts = defaultdict(lambda: ([], [], []))

    def add(self, region, idx, grid, weight):
        verts, fs, w = self.parts[region, idx]
        rows, n = grid.shape[:2]
        # Coordinates carried by each swept lock. Fibres follow the curve even
        # on the reverse of the head where there are no reference pixels.
        t = np.arange(n)[None, :] * (2 * pi / n)
        centers = np.mean(grid, axis=1)
        distances = np.linalg.norm(np.diff(centers, axis=0), axis=1)
        length = np.r_[0, np.cumsum(distances)][:, None]
        radius = np.clip(
            np.mean(np.linalg.norm(grid - centers[:, None, :], axis=2)), 1, 47
        )
        fibres = np.stack(
            np.broadcast_arrays(
                np.cos(t) * radius,
                np.sin(t) * radius,
                length * 0.035 + len(verts) * 0.029,
            ),
            axis=-1,
        )
        self.fiber[region, idx].extend(fibres.reshape(-1, 3).tolist())
        start = len(verts)
        verts.extend(grid.reshape(-1, 3).tolist())
        w.extend(np.broadcast_to(weight, (rows, n)).ravel().tolist())
        ids = np.arange(rows * n).reshape(rows, n) + start
        adj = np.roll(ids, -1, axis=1)
        fs.extend(
            np.stack([ids[:-1], adj[:-1], adj[1:], ids[1:]], axis=-1)
            .reshape(-1, 4)
            .tolist()
        )
        fs.append(ids[0, ::-1].tolist())
        fs.append(ids[-1].tolist())

    def finish(self, put):
        for (part, idx), (vertices, faces, weight) in self.parts.items():
            points = np.asarray(vertices)
            x, d, y = points.T
            mask = np.asarray(weight)
            # Place the face-framing curls on the two temples without hiding brows.
            if self.mom:
                dx = np.interp(
                    y,
                    [
                        15,
                        23,
                        40,
                        52,
                        60,
                        80,
                        110,
                        137,
                        165,
                        210,
                        226,
                        243,
                        260,
                        277,
                        294,
                        316,
                        336,
                        353,
                    ],
                    [0, 7, 20, 24, 4, 5, 13, 10, 3, 0, 7, 8, 0, 1, 19, 22, 6, 0],
                )
                x -= dx * np.clip((x - 552) / 87, 0, 1)
                x += np.interp(
                    y,
                    [146, 175, 194, 227, 245, 268, 281, 295],
                    [0, 4, 0, 0, 4, 20, 5, 0],
                ) * np.clip((374 - x) / 70, 0, 1)
                front = np.clip((-d - 20) / 57, 0, 1)
                curl = np.interp(
                    y,
                    [96, 110, 120, 143, 163, 178, 195, 209],
                    [0, 13, 18, 11, 7, 3, 2, 0],
                )
                x -= (
                    curl
                    * np.exp(-(((x - (607 - y)) / 53) ** 2))
                    * front
                    * np.clip((540 - x) / 31, 0, 1)
                )
                x += (
                    np.interp(y, [97, 115, 138, 158, 181, 198], [0, 12, 15, 13, 7, 0])
                    * np.exp(-(((x - 576) / 45) ** 2))
                    * front
                )
                # Keep gold earrings off the overlapping side locks.
                left = np.interp(
                    y,
                    [99, 120, 154, 185, 215, 238, 261, 295],
                    [521, 477, 454, 433, 385, 384, 405, 424],
                )
                right = np.interp(
                    y,
                    [99, 124, 154, 181, 225, 250, 267, 295],
                    [513, 570, 581, 587, 596, 600, 590, 575],
                )
                mask *= np.clip(np.maximum(left - x, x - right) / 9 + 0.16, 0, 1)
                # Fade the painting before reaching the coat, retaining the shaded roots behind it.
                limit = np.interp(
                    y,
                    [287, 313, 344, 395, 428, 495, 530, 604, 645],
                    [23, 78, 140, 188, 211, 212, 226, 257, 266],
                )
                mask *= np.clip((np.abs(x - 475) - limit + 7) / 19, 0, 1) + np.clip(
                    (309 - y) / 12, 0, 1
                )
            else:
                dx = np.interp(
                    y,
                    [22, 30, 42, 56, 68, 84, 105, 129, 155, 184, 214, 236, 254],
                    [0, 7, 29, 25, 21, 12, 10, 15, 12, 10, 12, 4, 0],
                )
                x += (
                    dx
                    * np.clip((476 - x) / 87, 0, 1)
                    * (0.51 if part == "发冠" else 0.93)
                )
                x -= np.interp(
                    y,
                    [24, 38, 54, 78, 98, 122, 144, 190, 211, 236, 253],
                    [0, 10, 27, 23, 13, 10, 4, 6, 7, 9, 0],
                ) * np.clip((x - 554) / 78, 0, 1)
                x += (
                    np.interp(y, [130, 145, 173, 196, 220, 230], [0, 4, 8, 11, 9, 0])
                    * np.exp(-(((x - 595) / 36) ** 2))
                    * np.clip((-d - 30) / 60, 0, 1)
                )
                y -= (
                    6.8
                    * np.clip((74 - y) / 46, 0, 1)
                    * np.clip((105 - np.abs(x - 518)) / 75, 0, 1)
                )
                # Suppress any penetrating tuft above the rounded head contour.
                baseline = 15.0 + 0.00335 * (x - 513) ** 2
                y += np.maximum(0, baseline - y) * 0.94
                # Keep the temple pieces clear of the cheek pigment.
                left = np.interp(
                    y,
                    [86, 122, 140, 157, 186, 226, 270],
                    [540, 459, 419, 407, 393, 385, 359],
                )
                right = np.interp(
                    y,
                    [86, 120, 141, 158, 186, 226, 270],
                    [466, 532, 549, 587, 602, 613, 657],
                )
                w = np.clip(np.maximum(left - x, x - right) / 6, 0, 1)
                mask *= w
            item = put(
                f"{part} · {idx + 1}",
                points.tolist(),
                faces,
                self.colors[idx],
                np.clip(mask, 0, 1).tolist(),
                0.43,
            )
            if item is not None:
                attr = item.data.attributes.new("Fiber", "FLOAT_VECTOR", "POINT")
                attr.data.foreach_set(
                    "vector", np.asarray(self.fiber[part, idx], dtype="f").ravel()
                )
                item.data.update()

    def strand(
        self,
        name,
        col,
        path,
        tex=1.0,
        *,
        back=False,
        n=12,
        hairs=3,
        steps=4,
        twist=0.16,
    ):
        # tufts vary both their radial thickness and their lateral spread
        q = _sample(path, steps)
        ctr = q[:, :3]
        radii = np.maximum(q[:, 3:5], 0.23)
        pos = np.linspace(0.0, 1.0, len(q))
        w, h = radii[:, 0], radii[:, 1]
        a, b = _axes(ctr, (0, 1 if back else -1, 0))
        rot = twist * np.sin(pos * 2 * pi + self.rng.uniform(0.1, 5.9))
        c, s = np.cos(rot[:, None]), np.sin(rot[:, None])
        a, b = a * c + b * s, b * c - a * s
        a *= w[:, None]
        b *= h[:, None]
        ph = np.arange(n)[None, :] * 2 * pi / n
        # Small variations of the profile break the uniformity of swept geometry.
        angle = ph + 0.11 * np.sin(pos[:, None] * 4.6)
        flutes = 1 + 0.025 * np.cos(4 * angle) + 0.013 * np.sin(7 * angle)
        grid = (
            ctr[:, None, :]
            + (
                a[:, None, :] * np.sin(ph[:, :, None])
                + b[:, None, :] * np.cos(ph[:, :, None])
            )
            * flutes[:, :, None]
        )
        # Give the backs full colour. At the outer edge avoid sampling skin and collars.
        if np.ndim(tex) > 0:
            tex = np.interp(pos, np.linspace(0, 1, len(tex)), tex)[:, None]
        texture = tex * np.clip(0.62 + 1.28 * np.cos(ph), 0, 1)
        self.add(name, col, grid, texture)
        if not FINE:
            return
        # Fine filaments physically follow the section surface with irregular spacing.
        for j in range(hairs):
            p = (j + 0.35 + self.rng.random() * 0.38) / hairs
            az = (p - 0.5) * 3.95 + self.rng.uniform(-0.17, 0.17)
            phi = az + 0.088 * np.sin(5.8 * pos + self.rng.uniform(0.1, 6.2))
            phi += self.rng.uniform(-0.06, 0.06) * (pos - 0.5)
            dir_a = np.sin(phi[:, None])
            dir_b = np.cos(phi[:, None])
            wav = phi + 0.11 * np.sin(pos * 4.6)
            f = 1.001 + 0.025 * np.cos(wav * 4) + 0.013 * np.sin(wav * 7)
            f += self.rng.uniform(-0.016, 0.053) * np.sin(pos * pi)
            origin = ctr + (dir_a * a + dir_b * b) * f[:, None]
            ax = _unit(a)
            bx = _unit(b)
            rw = (
                self.rng.uniform(0.28, 0.75)
                * np.maximum(0.04, np.sin(pi * pos)) ** 0.66
            )
            theta = np.arange(4)[None, :, None] * pi / 2
            fiber = origin[:, None, :] + rw[:, None, None] * (
                ax[:, None, :] * np.sin(theta) + bx[:, None, :] * np.cos(theta)
            )
            shade = min(6, max(0, col + self.rng.choice([-1, -1, 0, 1, 2])))
            self.add("发丝", shade, fiber, np.clip(texture[:, 0:1] * 0.87, 0, 1))

    def crown(self):
        # Horizontal sections (height, centre x, half-width, near surface, far surface)
        if self.mom:
            sections = [
                (19, 496, 5, -23, -15),
                (27, 499, 48, -61, 35),
                (41, 501, 74, -90, 72),
                (61, 502, 97, -120, 88),
                (85, 505, 113, -141, 115),
                (111, 506, 125, -157, 126),
                (138, 506, 134, -163, 137),
                (166, 506, 138, -164, 146),
                (196, 506, 138, -161, 148),
                (231, 504, 133, -150, 144),
                (273, 505, 121, -138, 121),
                (298, 504, 111, -124, 105),
            ]
            edge = [
                (-3.15, 292),
                (-2.05, 289),
                (-1.86, 282),
                (-1.55, 212),
                (-1.27, 205),
                (-0.91, 210),
                (-0.72, 194),
                (-0.54, 174),
                (-0.33, 141),
                (-0.17, 117),
                (0, 101),
                (0.15, 105),
                (0.35, 114),
                (0.45, 131),
                (0.54, 160),
                (0.66, 190),
                (0.75, 205),
                (1.27, 210),
                (1.55, 216),
                (1.96, 276),
                (2.14, 289),
                (3.15, 292),
            ]
        else:
            sections = [
                (24, 513, 4, -25, -22),
                (32, 511, 58, -68, 37),
                (43, 509, 80, -90, 69),
                (63, 508, 105, -119, 96),
                (94, 509, 125, -145, 126),
                (132, 508, 138, -165, 145),
                (163, 506, 140, -171, 151),
                (194, 504, 138, -174, 150),
                (225, 502, 131, -167, 147),
                (267, 501, 119, -164, 127),
                (303, 500, 103, -147, 91),
            ]
            edge = [
                (-3.15, 296),
                (-2.46, 296),
                (-2.1, 281),
                (-1.91, 249),
                (-1.7, 264),
                (-1.4, 223),
                (-1.0, 204),
                (-0.87, 182),
                (-0.73, 152),
                (-0.55, 130),
                (-0.33, 118),
                (-0.12, 115),
                (0.08, 117),
                (0.24, 125),
                (0.38, 133),
                (0.53, 143),
                (0.69, 171),
                (0.79, 194),
                (0.93, 216),
                (1.16, 231),
                (1.47, 257),
                (1.68, 281),
                (1.86, 258),
                (2.06, 288),
                (2.4, 299),
                (3.15, 296),
            ]
        q = np.asarray(sections)
        n = 112
        th = np.arange(n)[None, :] * (2 * pi / n) - pi
        edge_a, edge_y = zip(*edge, strict=True)
        y_max = np.interp(th, edge_a, edge_y)
        pos = np.linspace(0, 1, 33)[:, None]
        y = q[0, 0] + (y_max - q[0, 0]) * pos**1.29
        x0, r, near, far = (np.interp(y, q[:, 0], q[:, i]) for i in range(1, 5))
        fold = 1 + (
            0.009 * np.sin(24 * th + pos * 2.2) + 0.005 * np.sin(17 * th - 5 * pos)
        )
        # Nest the lower rim in the skull instead of a flat outer wall.
        temple = np.exp(-(((np.abs(th) - 1.26) / 0.56) ** 4))
        taper = np.clip((pos - 0.76) / 0.24, 0, 1) ** 1.45
        shave = (0.29 if self.mom else 0.23) * taper * temple
        x = x0 + np.sin(th) * r * fold * (1 - shave)
        d = 0.5 * (near + far) - 0.5 * (far - near) * np.cos(th) * fold * (1 - shave)
        ratio = np.clip(np.cos(th) * 2 + 0.2, 0, 1) * np.clip((y_max - y + 3) / 6, 0, 1)
        # Roll the hairline back against the cranium to create a solid rim.
        grid = np.stack((x, d, y), axis=-1)
        rim = grid[-1].copy()
        rim[:, 0] = 508 + 0.81 * (rim[:, 0] - 508)
        rim[:, 1] *= 0.80
        rim[:, 2] -= 4
        cap = np.vstack([grid, rim[None, :, :]])
        ratio = np.vstack([ratio, np.zeros((1, n))])
        self.add("发冠", 1, cap, ratio)


def _long_wave(hair):
    strand = hair.strand
    # Deep side part. Tucked roots support an outward curl above the left eyebrow.
    strand(
        "额发",
        3,
        [
            (572, -59, 80, 4, 7),
            (543, -91, 54, 26, 34),
            (492, -113, 45, 29, 36),
            (441, -116, 66, 35, 40),
            (395, -88, 112, 33, 39),
            (367, -78, 146, 28, 28),
            (327, -72, 135, 2, 3),
        ],
        n=24,
        hairs=9,
        steps=6,
    )
    strand(
        "额发",
        3,
        [
            (553, -85, 94, 4, 5),
            (523, -137, 73, 24, 27),
            (482, -154, 95, 26, 29),
            (445, -154, 137, 25, 28),
            (400, -137, 157, 23, 23),
            (350, -118, 152, 14, 15),
            (330, -109, 133, 1, 3),
        ],
        n=24,
        hairs=10,
        steps=6,
    )
    strand(
        "额发",
        2,
        [
            (530, -132, 97, 4, 4),
            (504, -151, 97, 11, 16),
            (466, -160, 135, 12, 25),
            (440, -159, 166, 10, 17),
            (402, -134, 180, 6, 13),
            (374, -126, 171, 1, 2),
        ],
        n=16,
        hairs=4,
        steps=5,
    )
    strand(
        "额发",
        3,
        [
            (465, -65, 35, 6, 6),
            (494, -92, 51, 24, 24),
            (544, -107, 69, 24, 27),
            (589, -113, 104, 21, 27),
            (615, -85, 153, 23, 31),
            (612, -59, 195, 22, 20),
            (642, -41, 229, 11, 11),
            (660, -32, 251, 3, 4),
        ],
        n=24,
        hairs=8,
        steps=6,
    )
    strand(
        "额发",
        2,
        [
            (524, -118, 97, 1, 2),
            (550, -136, 101, 10, 15),
            (578, -124, 128, 13, 20),
            (597, -110, 194, 13, 18),
            (622, -76, 229, 6, 11),
            (644, -43, 246, 1, 1),
        ],
        n=16,
        hairs=5,
    )
    # Outer locks. The shoulder curls sit behind the white jacket.
    left = [
        (505, 24, 32, 6, 14),
        (449, 10, 57, 29, 31),
        (397, 0, 104, 38, 33),
        (360, 1, 171, 37, 38),
        (328, 18, 218, 39, 44),
        (336, 51, 260, 35, 43),
        (283, 78, 310, 37, 40),
        (290, 81, 351, 37, 43),
        (250, 79, 399, 37, 38),
        (258, 90, 445, 31, 36),
        (217, 109, 483, 32, 35),
        (245, 132, 534, 32, 31),
        (209, 130, 584, 24, 18),
        (213, 118, 613, 1, 2),
    ]
    right = [
        (516, 25, 42, 6, 16),
        (567, -3, 73, 27, 30),
        (603, -8, 109, 31, 37),
        (626, 4, 171, 37, 39),
        (628, 25, 222, 31, 43),
        (662, 57, 269, 35, 41),
        (648, 76, 306, 31, 38),
        (693, 99, 364, 35, 44),
        (682, 91, 401, 32, 41),
        (731, 106, 461, 37, 43),
        (707, 137, 511, 29, 33),
        (741, 139, 557, 29, 34),
        (712, 155, 600, 19, 23),
        (741, 157, 627, 4, 6),
        (722, 149, 641, 1, 2),
    ]
    for side, path in [(-1, left), (1, right)]:
        strand("长卷", 3, path, n=20, hairs=9, steps=5, twist=0.45)
        # Interweave two smaller locks around the central wave.
        for j in range(2):
            p = []
            for i, (x, d, y, w, b) in enumerate(path):
                u = (i + j * 1.2) * 1.84
                p.append(
                    (
                        x - side * w * (0.51 + 0.68 * np.cos(u)),
                        d - b * (0.67 + 0.5 * np.sin(u)),
                        y + w * 0.45 * np.sin(u),
                        w * 0.55,
                        b * 0.55,
                    )
                )
            strand("长卷", 2 + j, p, n=16, hairs=5, steps=4, twist=0.26)
    # Behind the ears, junction with the coat collar.
    strand(
        "耳侧",
        1,
        [
            (389, 6, 142, 9, 6),
            (378, 13, 209, 35, 31),
            (380, 28, 260, 37, 39),
            (343, 64, 298, 49, 40),
            (371, 95, 368, 45, 52),
            (341, 135, 419, 36, 28),
            (310, 158, 477, 6, 5),
        ],
        tex=[1, 1, 1, 1, 0.1, 0, 0],
        n=18,
        hairs=4,
    )
    strand(
        "耳侧",
        1,
        [
            (604, 10, 158, 9, 6),
            (617, 15, 216, 30, 28),
            (600, 27, 268, 39, 38),
            (623, 54, 302, 49, 46),
            (628, 96, 359, 43, 44),
            (645, 131, 400, 41, 35),
            (676, 142, 490, 6, 6),
        ],
        tex=[1, 1, 1, 1, 0.1, 0, 0],
        n=18,
        hairs=4,
    )
    # Multiple staggered rows give the back a soft, convex shape, from part to ends.
    rng = hair.rng
    for j in range(14):
        k = 2 * j / 13 - 1
        u = 1 - k * k
        phase = 4.3 * k + rng.uniform(-0.8, 0.8)
        end = 600 + u * 58 + rng.uniform(-22, 29)
        path = [
            (510 + 45 * k, 38, 39 + 32 * k * k, 9, 9),
            (506 + 100 * k, 76 + 36 * u, 86 + 16 * k * k, 28, 26),
            (504 + 129 * k, 85 + 43 * u, 167, 29, 35),
            (500 + 131 * k, 94 + 35 * u, 228, 32, 38),
        ]
        for i in range(1, 10):
            f = i / 9
            x = 500 + k * (136 + 95 * f) + (16 + f * 8) * np.sin(i * 1.89 + phase)
            d = 89 + 80 * u + 41 * f + 16 * np.cos(i * 1.89 + phase)
            y = 228 + f * (end - 228)
            w = (33 + 3 * np.cos(i + phase)) * (
                1 if i < 7 else 0.79 if i == 7 else 0.53 if i == 8 else 0.038
            )
            path.append((x, d, y, w, w * 0.98))
        strand(
            "背卷",
            rng.choice([1, 2, 2, 3, 3]),
            path,
            0,
            back=True,
            n=14,
            hairs=5,
            steps=4,
            twist=0.38,
        )
    # loose back-combed waves catch a rim light on a turn
    for j in range(11):
        k = 2 * j / 10 - 1
        path = []
        u = 1 - k * k
        phase = k * 6 + rng.uniform(-0.5, 0.5)
        for i in range(11):
            f = i / 10
            x = 498 + k * (97 + 105 * f) + (12 + 9 * f) * np.cos(i * 1.98 + phase)
            d = 115 + 49 * u + 63 * f + 12 * np.sin(i * 1.98 + phase)
            y = 120 + f * (515 - 44 * k * k + rng.uniform(-9, 9))
            w = (14 + 3 * np.cos(i + phase)) * (0.03 if i in (0, 10) else 1.0)
            path.append((x, d, y, w, w * 0.72))
        strand(
            "背卷",
            rng.choice([2, 3, 3, 4]),
            path,
            0,
            back=True,
            n=12,
            hairs=4,
            twist=0.41,
        )

    # Flowing lateral strands over the return of the crown. These turn away
    # from the front treatment and sweep naturally down toward the shoulders.
    for side in (-1, 1):
        for i in range(12):
            t = i / 11

            def ctrl(offset, d, y, w, side=side):
                return (500 + side * offset, d, y, w, w * 0.81)

            phase = rng.uniform(-0.8, 0.8)
            bias = 15 * np.cos(i * 1.32)
            r = rng.uniform(8, 17)
            path = [
                ctrl(14 + 25 * t, 13, 38 + t * 11, 2),
                ctrl(73 + t * 14, 34 + t * 42, 52 + t * 17, r),
                ctrl(108 + 16 * t, 44 + t * 52, 84 + 9 * t + bias, 1.13 * r),
                ctrl(135 + 19 * t, 35 + t * 71, 136 + 12 * phase, 1.28 * r),
                ctrl(151 + 13 * t, 26 + t * 86, 197 + bias, 1.1 * r),
                ctrl(162 + 15 * np.cos(i * 0.36), 35 + t * 92, 236 + 12 * phase, r),
                ctrl(175 + 13 * phase, 55 + t * 94, 263 + bias, 1.14 * r),
                ctrl(163 + 17 * phase, 75 + t * 96, 308 + bias, r),
                ctrl(207 + 16 * phase, 79 + t * 100, 355 + 8 * phase, r),
                ctrl(195 + 15 * phase, 91 + t * 101, 409 - bias, r),
                ctrl(249 + 9 * phase, 114 + t * 90, 459 + 16 * phase, r),
                ctrl(226 + 18 * phase, 127 + t * 87, 507 + bias, 0.8 * r),
                ctrl(251 + 8 * phase, 142 + t * 67, 560 + bias, 0.5 * r),
                ctrl(217 + 25 * phase, 162 + t * 41, 604 + bias, 0.3),
            ]
            strand(
                "发浪",
                rng.choice([1, 2, 2, 3, 3, 4]),
                path,
                0.87 * (1 - t) ** 2,
                n=12,
                hairs=5,
                steps=4,
                twist=0.28,
            )
        for j in range(6):
            # Hair wisps over the temple. Slight sweep toward the ears.
            t = j / 5
            if side < 0:
                curve = [
                    (461 - 17 * t, -113, 110, 1, 1),
                    (444 - 16 * t, -126, 154, 10, 13),
                    (419 - 18 * t, -102, 185, 9, 12),
                    (401 - 16 * t, -67, 210 + 6 * t, 5, 6),
                    (395 - 12 * t, -39, 225 - 2 * t, 1, 1),
                ]
            else:
                curve = [
                    (577 + 13 * t, -89, 122, 1, 1),
                    (594 + 11 * t, -110, 154, 10, 11),
                    (598 + 15 * t, -94, 185, 10, 11),
                    (602 + 19 * t, -60, 221, 5, 5),
                    (618 + 13 * t, -28, 234, 1, 1),
                ]
            strand(
                "鬓角", rng.choice([1, 2, 2, 3]), curve, 0.83, n=12, hairs=3, steps=5
            )

    # Bridge the side part to both ears with smaller independently bent locks.
    for side in (-1, 1):
        for i in range(14):
            t = i / 13
            w = rng.uniform(5.6, 10.2)
            x0 = 506
            bias = 6 * np.sin(i * 1.5)
            skew = rng.uniform(-5.0, 5.0)

            def arc(dx, d, y, r, side=side, x0=x0, w=w):
                return (x0 + side * dx, d, y, r * w + 0.3, r * w * 0.91 + 0.3)

            ribbon = [
                arc(7 + t * 15, -62 + 55 * t, 40, 0),
                arc(36 + t * 17, -96 + 80 * t, 40 + skew, 0.69),
                arc(76 + t * 24, -105 + 102 * t, 62 + bias, 1.0),
                arc(103 + t * 29, -106 + 110 * t, 98 + bias, 1.12),
                arc(119 + t * 26, -98 + 124 * t, 142 + skew, 1.14),
                arc(120 + t * 37, -88 + 122 * t, 191 + bias, 1.02),
                arc(136 + t * 31, -58 + 102 * t, 230 + skew, 1.1),
                arc(170 + t * 11, -19 + 92 * t, 259 + bias, 0.97),
                arc(182 + t * 9, -2 + 95 * t, 279 + skew, 0.83),
                arc(167 + t * 23, 12 + 101 * t, 306 + bias, 1.0),
                arc(169 + t * 24, 27 + 105 * t, 326 + skew, 0.93),
                arc(191 + t * 22, 45 + 116 * t, 354 + bias, 1.2),
                arc(202 + t * 10, 50 + 119 * t, 388 + skew, 0.66),
                arc(185 + t * 12, 54 + 108 * t, 416 + bias, 0.04),
            ]
            strand(
                "侧卷",
                rng.choice([1, 2, 2, 3, 3, 4]),
                ribbon,
                1 - 0.57 * t,
                n=12,
                hairs=3,
                steps=4,
                twist=0.47,
            )


def _boy(hair):
    rng = hair.rng

    # A low irregular fringe, with separated points above both brows. Each lock
    # starts inside the crown, rolls outward and narrows back to a fine tip.
    def blade(a, b, width, col, layer=0, back=False, bend=0.0, role="碎发"):
        start = np.array(a, float)
        end = np.array(b, float)
        path = []
        for t, size in [(0, 0.15), (0.31, 0.92), (0.56, 1), (0.8, 0.67), (1, 0.02)]:
            q = (1 - t) * start + t * end
            rise = np.sin(t * pi)
            q[1] += (1 if back else -1) * rise * (0.92 * width + layer)
            q[0] += bend * rise
            path.append((*q, max(0.3, size * width), max(0.32, size * width * 0.75)))
        hair.strand(
            role,
            col,
            path,
            0.0 if back else 1.0,
            back=back,
            n=10,
            hairs=1,
            steps=3,
            twist=0.14,
        )

    tips = [
        (376, -61, 169),
        (386, -80, 164),
        (395, -94, 150),
        (403, -105, 147),
        (414, -119, 147),
        (423, -129, 132),
        (430, -136, 137),
        (443, -146, 130),
        (452, -154, 132),
        (463, -157, 127),
        (475, -164, 125),
        (487, -165, 124),
        (496, -169, 129),
        (502, -171, 137),
        (514, -171, 132),
        (522, -170, 135),
        (533, -165, 146),
        (542, -164, 142),
        (547, -163, 158),
        (555, -157, 154),
        (566, -155, 152),
        (578, -144, 155),
        (584, -142, 157),
        (596, -130, 168),
        (605, -120, 175),
        (612, -111, 180),
        (622, -97, 171),
        (631, -78, 184),
    ]
    for j, (x, d, y) in enumerate(tips):
        start = (
            x * 0.53 + 542 * 0.47,
            d * 0.71,
            58 + abs(x - 520) * 0.22 + rng.uniform(-6, 6),
        )
        blade(
            start,
            (x, d, y),
            rng.uniform(9, 13),
            rng.choice([1, 2, 2, 3]),
            12,
            bend=-5 + (j % 3) * 4,
        )
    # Left-swept upper locks
    for i in range(15):
        x = 388 + i * 11
        y = 74 + (i % 2) * 9 + abs(x - 498) * 0.22
        d = -143 + 85 * ((x - 493) / 114) ** 2
        src = (x * 0.42 + 535 * 0.58, -51 - 23 * (i % 3) / 2, 33 + rng.uniform(-4, 10))
        blade(
            src,
            (x, d - 10, y),
            rng.uniform(10, 15),
            rng.choice([2, 2, 3, 4]),
            14,
            bend=-9,
        )
    for i in range(11):
        x = 547 + i * 9
        y = 80 + (i % 3) * 7 + abs(x - 530) * 0.21
        d = -128 + 74 * ((x - 515) / 132) ** 2
        src = (x * 0.35 + 526 * 0.65, -53, 33 + rng.uniform(0, 12))
        blade(
            src,
            (x, d - 6, y),
            rng.uniform(10, 15),
            rng.choice([1, 2, 3, 4]),
            12,
            bend=9,
        )
    # small feathered crest and silhouette around the temples
    for i in range(19):
        side = -1 if i < 10 else 1
        x = 408 + 11 * i if i < 10 else 531 + (i - 10) * 10
        shift = abs(520 - x)
        y = 22 + 0.00385 * shift**2 + rng.uniform(-2, 9)
        a = (x - 48 * side, 20 + 7 * (i % 3), y + 20)
        b = (x, -32 + rng.uniform(-24, 24), y + 7.5)
        blade(a, b, rng.uniform(10, 15), rng.choice([2, 3, 4]), 13, bend=side * 7)
    for side in (-1, 1):
        for i in range(12):
            y = 92 + i * 12
            x = 510 + side * (131 + 16 * np.sin((y - 93) * pi / 140))
            d = -13 + rng.uniform(-26, 20)
            src = (x - side * (44 - i * 2.8), d + 15, y - rng.uniform(37, 49))
            blade(
                src,
                (x, d, y + 4),
                rng.uniform(9, 14),
                rng.choice([1, 2, 2, 3]),
                3,
                bend=12 * side,
            )
        for i in range(10):
            y = (189 if side < 0 else 207) + i * 4 + rng.uniform(-3, 7)
            x = 506 + side * (111 + i * 2.7)
            d = -81 + i * 8
            blade(
                (x + side * 6, d + 13, y - 61),
                (x, d, y),
                rng.uniform(7, 11),
                rng.choice([1, 2, 3]),
                4,
                bend=8 * side,
            )
    # Tapered sideburns, shallow combed waves, and close-cut hair behind each ear.
    for side in (-1, 1):
        for j in range(13):
            t = j / 12
            x = 501 + side * (109 + 26 * t)
            yy = (211 if side < 0 else 232) + 18 * t + rng.uniform(-5, 6)
            d = -73 + 101 * t
            root = (x - side * (12 + 21 * t), d + 6, yy - 80)
            blade(
                root,
                (x, d, yy),
                rng.uniform(8, 12),
                rng.choice([1, 2, 2, 3]),
                6,
                bend=side * (9 + 5 * t),
            )
        for j in range(9):
            d = -7 + 10 * j
            x = 502 + side * (126 - 24 * (j / 8) ** 2)
            yy = 261 + 20 * j / 8 + rng.uniform(-7, 8)
            if side < 0:
                yy -= 13
            blade(
                (x + side * 5, d + 12, yy - 80),
                (x, d, yy),
                rng.uniform(11, 15),
                rng.choice([1, 2, 2, 3]),
                2,
                True,
                8 * side,
                "后发",
            )
        for j in range(11):
            d = -120 + 10 * j
            x = 500 + side * (86 + 52 * np.sin(j / 11 * 1.6))
            yy = 158 + 3 * j + rng.uniform(-12, 11)
            blade(
                (x - side * 39, d + 24, yy - 82),
                (x, d, yy),
                rng.uniform(11, 14),
                rng.choice([1, 2, 3]),
                9,
                False,
                18 * side,
            )
    # Combed layers follow the skull from the whorl toward the nape.
    # Vary their length and arc so no horizontal course is visible.
    for j in range(96):
        t = (j + rng.random() * 0.7) / 95.0 - 0.5
        theta = t * 3.54
        swish = rng.uniform(-0.13, 0.12)
        phase = rng.uniform(-pi, pi)
        start = rng.choice([0, 0, 1, 2, 3])
        end = rng.choice([6, 7, 8, 9, 10, 10, 10, 10])
        if j % 3 == 0:
            start = 0
            end = 10
        path = []
        width = rng.uniform(3.2, 8.2)
        light = rng.choice([1, 1, 2, 2, 2, 3])
        for k, (h, rx, rd) in enumerate(
            [
                (29, 48, 34),
                (41, 84, 70),
                (69, 116, 106),
                (99, 133, 133),
                (135, 144, 151),
                (167, 145, 159),
                (204, 142, 157),
                (238, 136, 149),
                (262, 124, 141),
                (285, 117, 123),
                (304, 103, 99),
            ]
        ):
            if not start <= k <= end:
                continue
            v = k / 10.0
            ang = (
                theta
                + (1 - v) * 0.22
                + swish * np.sin(v * pi)
                + 0.046 * np.sin(k * 1.1 + phase)
            )
            rr = 0.45 * np.sin(phase) + rng.uniform(-1.8, 1.8)
            if k == start:
                rr -= 7
            if k == end:
                rr -= 2
            y = h - 24 * np.clip((abs(theta) - 0.6) * 1.3, 0, 1) * v**3
            y += rng.uniform(-4, 4) if k != end else rng.uniform(-11, 9)
            x = 506 + np.sin(ang) * (rx + rr)
            d = np.cos(ang) * (rd + rr)
            w = 0.26 if k in (start, end) else width * (1.0 + 0.22 * np.sin(k + phase))
            path.append((x, d, y, w, 0.62 * w))
        hair.strand(
            "后发", light, path, 0.0, back=True, n=8, hairs=1, steps=3, twist=0.1
        )

    # Feather the crown sideways over the juncture between top and nape.
    for side in (-1, 1):
        for i in range(20):
            t = 0.45 + 1.50 * (i + rng.uniform(-0.33, 0.33)) / 19
            r = rng.uniform(5.7, 10.2)
            phase = rng.uniform(-1.1, 1.1)
            path = []
            end = rng.choice([5, 6, 6, 7, 7, 8])
            for j, (y, rx, rd) in enumerate(
                [
                    (22, 9, 13),
                    (28, 44, 43),
                    (42, 83, 84),
                    (63, 112, 116),
                    (86, 129, 132),
                    (108, 143, 146),
                    (129, 147, 154),
                    (155, 147, 165),
                    (175, 151, 161),
                ]
            ):
                if j > end:
                    break
                w = 0.25 if j in (0, end) else r * (1 + 0.16 * np.sin(j + phase))
                angle = t + (0.13 * phase + 0.048) * np.sin(j * 0.88)
                x = 512 + side * np.sin(angle) * rx
                d = -np.cos(angle) * rd - np.interp(y, [22, 43, 168], [15, 11, 6])
                h = y + (rng.uniform(-6, 7) if j == end else 3 * phase)
                if j == end:
                    h += 14 * phase
                path.append((x, d, h, w, 0.7 * w))
            # The lateral feathers stop over the fringe above each eyebrow.
            if t < 0.83 and path[-1][2] > 128:
                path = path[:6]
                x, d, h, _, _ = path[-1]
                path[-1] = (x, d, min(h, 126.0), 0.26, 0.18)
            hair.strand(
                "顶发",
                rng.choice([1, 2, 2, 3, 4]),
                path,
                1.0,
                n=10,
                hairs=1,
                steps=4,
                twist=0.25,
            )


def build(mom, put):
    hair = Hair(mom)
    hair.crown()
    if mom:
        _long_wave(hair)
    else:
        _boy(hair)
    hair.finish(put)
