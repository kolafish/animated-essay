"""Sculpted clay hair in the same local millimetres as face_rig.clay.

A closed crown covers the scalp, including the part. Each silhouette lock is
a single flattened, tapered solid. Its wider axis travels across the flow.
"""

from math import pi

import numpy as np

from heads import hermite, net, smooth

MOCHA = ("362128", "42272a", "4b2e2c", "55342f", "5a3831")
INK = ("211c24", "28222a", "302830", "362e35", "3a3036")


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-8)


def loft(put, name, grid, shade):
    rows, n = grid.shape[:2]
    faces = net(n, rows) + [
        tuple(reversed(range(n))),
        tuple(range((rows - 1) * n, rows * n)),
    ]
    put(name, grid.reshape(-1, 3), faces, shade, 0.0, 0.83)


def crown(put):
    # z, half width, near and far bounds. Extend the nape behind the ears,
    # return the lip inside the skull and leave the front open for the brows.
    rings = [
        (-107, 96, -99, 108),
        (-30, 110, -147, 132),
        (55, 118, -174, 144),
        (111, 121, -180, 141),
        (155, 111, -160, 119),
        (188, 94, -126, 96),
        (213, 73, -90, 72),
        (231, 48, -59, 41),
        (239, 23, -31, 15),
        (241, 1, -9, -7),
    ]
    border = [
        (-pi, -58),
        (-2, -42),
        (-1.51, 49),
        (-1.12, 60),
        (-0.88, 70),
        (-0.56, 84),
        (-0.18, 116),
        (0.29, 150),
        (0.56, 137),
        (0.88, 86),
        (1.19, 54),
        (1.52, 46),
        (2, -42),
        (pi, -58),
    ]
    a = np.linspace(-pi, pi, 144, endpoint=False)
    (edge,) = hermite(border, a)
    t = np.linspace(0, pi / 2, 68)[:, None]
    z = edge + np.sin(t) * (rings[-1][0] - edge)
    # Interpolate squared radii where the exposed dome closes. A spline
    # through the radii themselves leaves a horizontal ridge at the pole.
    profile = [
        (h, width**2, (lo + hi) / 2, ((hi - lo) / 2) ** 2) for h, width, lo, hi in rings
    ]
    width2, center, depth2 = hermite(profile, z)
    w, depth = np.sqrt(width2), np.sqrt(depth2)
    near, far = center - depth, center + depth
    x = w * np.sin(a)
    y = (far + near - (far - near) * np.cos(a)) / 2
    # Sculpt both sweeps into the crown itself. Let the part fade out
    # over the forehead and before the apex, with no separate lip.
    rise = z - edge
    part = a - 0.29 - 0.0014 * rise
    lift = (
        12 * np.exp(-(((part + 0.62 - rise * 0.005) / 0.53) ** 2))
        + 9 * np.exp(-(((part - 0.46) / 0.44) ** 2))
        - 4 * np.exp(-((part / 0.13) ** 2))
    )
    lift *= smooth(1.52, 0.88, abs(a)) * smooth(239, 190, z)
    lift *= smooth(0, 36, rise) * smooth(125, 59, rise)
    x += np.sin(a) * lift
    y -= np.cos(a) * lift
    y += 5 * smooth(1.1, 1.45, abs(a)) * smooth(95, 45, z)
    surface = np.stack([x, y, z], axis=-1)
    bottom = surface[0]
    inset = [
        bottom * (r, r, 1) + (0, 0, dz)
        for r, dz in ((0.24, 46), (0.62, 15), (0.88, -2), (0.965, -2.8), (0.992, -1.4))
    ]
    # The undulating hem cannot be capped with one non-planar ngon.
    inset[0][:, 2] = 91
    loft(put, "发冠", np.concatenate([inset, surface]), MOCHA[1])


def lock(put, name, shade, path, normal=(0, -1, 0)):
    # Parameterise by distance so the broad end of a wave rounds off smoothly.
    points = np.asarray(path, dtype=float)
    lengths = np.linalg.norm(np.diff(points[:, :3], axis=0), axis=1)
    knots = np.r_[0, np.cumsum(lengths)]
    t = np.interp(
        np.linspace(0, len(path) - 1, 10 * (len(path) - 1) + 1),
        np.arange(len(path)),
        knots,
    )
    values = np.stack(list(hermite(np.column_stack((knots, points)), t)), axis=-1)
    center = values[:, :3]
    flow = unit(np.gradient(center, t, axis=0))
    wide = unit(np.cross(flow, normal))
    depth = np.cross(wide, flow)
    a = np.arange(28) * 2 * pi / 28
    section = (
        wide[:, None] * np.cos(a)[None, :, None] * values[:, None, 3:4]
        + depth[:, None] * np.sin(a)[None, :, None] * values[:, None, 4:5]
    )
    loft(put, name, center[:, None] + section, shade)


def short(put):
    lock(
        put,
        "呆毛 · 长",
        INK[3],
        [
            (22, -16, 247, 6, 5),
            (9, -18, 266, 16, 14),
            (-12, -16, 283, 11, 11),
            (-36, -12, 287, 6, 6),
            (-54, -8, 281, 0.7, 0.7),
        ],
    )
    lock(
        put,
        "呆毛 · 短",
        INK[2],
        [
            (19, 2, 253, 6, 5),
            (26, 1, 270, 10, 9),
            (43, 3, 282, 6, 6),
            (57, 7, 283, 0.7, 0.7),
        ],
    )


def waves(put):
    # Arc over the parka's hood. The outside of its padding reaches
    # y=233 at z=-190. Allow for the entire thickness of each ribbon.
    for i in range(-2, 3):
        q = i / 2
        lock(
            put,
            "后发 · 波浪",
            MOCHA[1 + i % 2],
            [
                (26 * q, 45, 193, 8, 3),
                (76 * q, 114 - 38 * q * q, 153, 41, 17),
                (94 * q, 137 - 42 * q * q, 52, 46, 19),
                (110 * q - 5, 159 - 38 * q * q, -24, 47, 16),
                (134 * q - 13, 211 - 26 * q * q, -81, 46, 14),
                (149 * q - 20, 246 - 28 * q * q, -139, 49, 14),
                (160 * q - 22, 259 - 36 * q * q, -194, 52, 14),
                (158 * q - 19, 251 - 32 * q * q, -249, 51, 14),
                (147 * q - 11, 216 - 27 * q * q, -317, 50, 14),
                (158 * q, 187 - 20 * q * q, -389 + 26 * q * q, 32, 10),
                (165 * q - 5, 184 - 19 * q * q, -453 + 38 * q * q + 6 * i, 1, 0.6),
            ],
            (q * 0.7, 1, 0),
        )

    # Leave room for the ear. Keep the broad side ribbons together at
    # the roots, stagger their bends and let the short one flick out.
    for s in (-1, 1):
        for j in range(3):
            offset = (1 - j) * 47
            inset = (12, 0, 2)[j]
            hood = (-2, 0, 2)[j]
            line = [
                (31, -10 + offset * 0.50, 211, 10, 4),
                (91 - inset, -9 + offset * 0.86, 173, 32, 11),
                (119 - inset, 3 + offset * 0.82, 105, 31, 14),
                (122 - inset, 32 + offset * 0.61, 32, 24, 14),
                (149 - inset, 48 + offset * 0.73, -34, 29, 13),
                (148 - s * 7 - hood, 64 + offset, -70, 32, 12),
                (182 - s * 15 - hood, 91 + offset * 1.28, -123, 39, 13),
                (204 - s * 25 - hood, 116 + offset * 1.4, -189, 42, 13),
                (184 - s * 16 - inset, 124 + offset * 1.22, -253, 36, 12),
            ]
            line.extend(
                (
                    [
                        (188, 184, -327, 32, 11),
                        (176, 167, -392, 18, 8),
                        (197, 179, -424, 1, 0.5),
                    ],
                    [
                        (197, 134, -315, 30, 11),
                        (178, 132, -376, 16, 7),
                        (189, 149, -409, 1, 0.5),
                    ],
                    [
                        (201, 81, -288, 19, 9),
                        (218, 94, -294, 11, 4),
                        (234, 107, -282, 1, 0.5),
                    ],
                )[j]
            )
            lock(
                put,
                "长发 · " + ("左" if s > 0 else "右") + str(j + 1),
                MOCHA[1 + j],
                [
                    (s * x, y, z + (s * 8 if z < -260 else 0), w, d)
                    for x, y, z, w, d in line
                ],
                (s, (0.35, 0, -0.12)[j], 0),
            )


def build(mom, put):
    if mom:
        crown(put)
        waves(put)
    else:
        from sculpt import boy_hair

        short(put)
        boy_hair.build(put)
