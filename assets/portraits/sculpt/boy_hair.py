"""A close nape and swept fans with irregular tips."""

from math import pi

import numpy as np

from heads import hermite, smooth
from tresses import INK, lock, loft

profile = [
    (-38, 102, -138, 97),
    (15, 113, -147, 119),
    (62, 115, -156, 138),
    (108, 117, -168, 143),
    (151, 119, -166, 138),
    (193, 113, -145, 120),
    (228, 92, -112, 94),
    (250, 63, -80, 66),
    (263, 32, -42, 34),
    (267, 1, -5, -3),
]


def arc(z, a, d):
    w, near, far = hermite(profile, z)
    return np.stack(
        (
            (w + d) * np.sin(a),
            (near + far) * 0.5 - ((far - near) * 0.5 + d) * np.cos(a),
            z,
        ),
        -1,
    )


def crown(put):
    side = [
        (0, 130),
        (0.31, 134),
        (0.49, 128),
        (0.66, 115),
        (0.73, 114),
        (0.94, 95),
        (1.08, 67),
        (1.21, 58),
        (1.42, 57),
        (1.58, 54),
        (1.71, 43),
        (1.85, 17),
        (2.04, 7),
        (2.28, 9),
        (2.47, 2),
        (2.70, 5),
        (pi, 0),
    ]
    a = np.linspace(-pi, pi, 220, endpoint=False)
    (edge,) = hermite(side, np.abs(a))
    edge += np.sin(15 * a + 2.4) * 2.7 + np.sin(21 * a) * 2.8 + np.sin(7 * a) * 3
    z = edge + np.sin(np.linspace(0, pi / 2, 62)[:, None]) * (267 - edge)
    th = a + 0.002 * (z - edge) * np.sin(2 * a)
    d = (
        np.sin(th * 13 + 0.006 * z) * 1.55 + np.cos(th * 18 + 0.007 * z) * 0.97
    ) * smooth(252, 215, z)
    base = arc(z, th, d)
    bottom = base[0]
    inset = [
        bottom * (r, r, 1) + (0, 0, dz)
        for r, dz in ((0.24, 46), (0.6, 16), (0.90, 1), (0.968, -2), (0.992, -1))
    ]
    inset[0][:, 2] = 90
    loft(put, "发冠 · 短层", np.concatenate([inset, base]), 1)


def leaf(put, name, ink, rows):
    t = np.linspace(0, len(rows) - 1, 49)
    z0, a0, d0, w, r = hermite(np.column_stack((np.arange(len(rows)), rows)), t)
    a0 = np.radians(a0)
    beta = np.linspace(0, 2 * pi, 26, endpoint=False)[None, :]
    across = np.cos(beta)
    z = (
        z0[:, None]
        + across
        * (-np.gradient(a0) * 125 / np.minimum(-3, np.gradient(z0)))[:, None].clip(
            -1, 1
        )
        * w[:, None]
        * 0.25
    )
    a = a0[:, None] + across * w[:, None] / 125
    d = (
        d0[:, None]
        + r[:, None] * np.sin(beta) * (1 + 0.28 * across)
        - w[:, None] * 0.06 * across**2
    )
    loft(put, name, arc(z, a, d), ink)


def build(add):
    def put(name, pts, faces, ink, texture, rough):
        add(name, pts, faces, INK[ink], texture, rough, hair_style="小孩哥 · 短碎发")

    crown(put)
    # Layered nape. Underlying locks wrap the sides, arching around each ear.
    for sign in [-1, 1]:

        def fan(name, i, coords, sign=sign):
            leaf(put, name, i, [(z, a * sign, d, w, r) for z, a, d, w, r in coords])

        fan(
            "鬓角 · 向前",
            1,
            [
                (173, 70, -4, 4, 3),
                (131, 66, 1, 23, 7),
                (92, 63, 2, 22, 6),
                (67, 62, 1, 13, 5),
                (44, 61, 1, 1, 1),
            ],
        )
        fan(
            "鬓角 · 向后",
            2,
            [
                (143, 52, -3, 4, 2),
                (98, 62, 3, 13, 6),
                (72, 67, 4, 11, 4),
                (51, 74, 1, 1, 1),
            ],
        )
        for i, (a, end, w) in enumerate(
            [(95, 53, 32), (116, 7, 33), (138, -4, 34), (159, -4, 32), (178, 1, 28)]
        ):
            if sign == 1 and i == 4:
                continue
            a0 = a + 3 * np.sin(2 * i + sign)
            fan(
                "颈发 · 外翻",
                1 + (i + 1) % 2,
                [
                    (186, a0 - 16, -8, 8, 4),
                    (138, a0 - 8, -2, w, 7),
                    (98, a0 + 1, -2, w, 6),
                    (end + 24, a0 + 4, 0, w * 0.58, 5),
                    (end + 2 * sign, a0 - 1, 0, 0.9, 0.8),
                ],
            )
        for i, (a, end, w) in enumerate(
            [
                (62, 103, 18),
                (77, 77, 24),
                (100, 66, 32),
                (126, 38, 29),
                (151, 61, 36),
                (174, 28, 33),
            ]
        ):
            if i == 2 or (sign == 1 and i == 5):
                continue
            a0 = a + 2 * sign
            fan(
                "发束 · 侧扫",
                3 if i == 1 else 2,
                [
                    (233, a0 - 27, -7, 9, 4),
                    (192, a0 - 17, 3, w * 0.94, 8),
                    (149, a0 - 7, 4, w, 8),
                    (end + 29, a0 + 3, 5, w * 0.58, 6),
                    (end + 5 * sign, a0 + 10, 5, 1, 0.7),
                ],
            )
        for i, (a, end, w) in enumerate(
            [(79, 123, 30), (106, 93, 36), (137, 133, 38), (165, 76, 33)]
        ):
            fan(
                "发束 · 蓬顶",
                2 + i % 2,
                [
                    (257, a - 35, -6, 4, 2),
                    (226, a - 23, 4, w * 0.8, 9),
                    (194, a - 14, 7, w, 10),
                    (end + 24, a + 5, 8, w * 0.47, 6),
                    (end + 5 * sign, a + 15, 10, 0.7, 0.7),
                ],
            )

    # The part sits off-centre. Broad main sweep, split fringe and two whiskers.
    def front(name, ink, *coords):
        lock(put, name, ink, coords)

    front(
        "斜分 · 主",
        3,
        (45, -69, 236, 5, 6),
        (10, -121, 222, 33, 17),
        (-25, -163, 177, 36, 17),
        (-57, -156, 141, 26, 13),
        (-89, -132, 130, 13, 7),
        (-111, -113, 140, 0.7, 0.7),
    )
    front(
        "斜分 · 尖",
        2,
        (5, -96, 215, 4, 4),
        (-42, -139, 198, 31, 17),
        (-83, -133, 163, 29, 13),
        (-99, -113, 123, 19, 9),
        (-100, -100, 86, 1, 0.7),
    )
    front(
        "斜分 · 侧",
        2,
        (32, -62, 226, 8, 4),
        (66, -121, 203, 32, 15),
        (85, -134, 163, 25, 12),
        (91, -121, 119, 16, 7),
        (111, -99, 94, 0.6, 0.6),
    )
    front(
        "刘海 · 主",
        2,
        (39, -101, 223, 4, 5),
        (37, -148, 194, 25, 14),
        (23, -173, 145, 24, 10),
        (0, -175, 115, 15, 8),
        (-24, -168, 96, 1, 0.7),
    )
    front(
        "刘海 · 错",
        3,
        (44, -112, 201, 5, 4),
        (51, -147, 171, 17, 10),
        (54, -157, 127, 13, 7),
        (46, -161, 101, 7, 5),
        (36, -158, 91, 0.65, 0.65),
    )
    front(
        "刘海 · 分叉",
        2,
        (2, -161, 176, 8, 4),
        (-22, -176, 146, 12, 7),
        (-39, -172, 120, 9, 5),
        (-59, -158, 101, 0.75, 0.55),
    )
    front(
        "刘海 · 零星",
        2,
        (60, -136, 174, 6, 4),
        (74, -147, 146, 10, 6),
        (74, -140, 120, 5, 4),
        (68, -141, 108, 0.6, 0.65),
    )
    for sign in [-1, 1]:
        lock(
            put,
            "蓬顶 · 偏分",
            3,
            [
                (32, -43, 230, 4, 3),
                (10 + sign * 45, -70, 248 if sign < 0 else 239, 41, 19),
                (88 * sign, -74, 217, 41, 18),
                (sign * 114, -65, 182, 23, 12),
                (sign * 132, -43, 158, 0.9, 0.7),
            ],
            (0, -0.65, 1),
        )
