"""Ears, earrings and common sampling helpers in wardrobe plate coordinates."""

from math import pi

import numpy as np


def hermite(nodes, x):
    data = np.array(nodes, dtype=float)
    t = data[:, 0]
    i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(t) - 2)
    h = t[i + 1] - t[i]
    a = np.clip((x - t[i]) / h, 0, 1)
    b = 1 - a
    for y in data.T[1:]:
        m = np.gradient(y, t)
        yield (
            (1 + 2 * a) * b * b * y[i]
            + (1 + 2 * b) * a * a * y[i + 1]
            + a * b * h * (b * m[i] - a * m[i + 1])
        )


def smooth(a, b, x):
    f = np.clip((x - a) / (b - a), 0.0, 1.0)
    return f * f * (3 - 2 * f)


def net(n, m, wrap=True):
    faces = []
    for r in range(m - 1):
        for j in range(n if wrap else n - 1):
            a = r * n + j
            b = r * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    return faces


def ear(mom, sign, put):
    # Cupped pinna, broad helix and interior relief.
    if mom:
        x0, y0 = (398, 226) if sign == -1 else (600, 229)
        w, h = 15.5, 20
    else:
        scale = 1502 / 1434
        x0, y0 = 489 + (8 + sign * 111) * scale, 272
        w, h = 26 * scale, 35 * scale
    u = np.linspace(-pi, pi, 64, endpoint=False)[None, :]
    v = np.linspace(-1.56, 1.56, 45)[:, None]
    X = np.cos(v) * np.sin(u)
    Y = np.sin(v) + 0 * u
    D = np.cos(v) * np.cos(u)
    R = np.sqrt((X - 0.03) ** 2 + (Y + 0.07) ** 2)
    relief = 8 * np.exp(-(((R - 0.77) / 0.146) ** 2)) + 4.6 * np.exp(
        -(((R - 0.406) / 0.108) ** 2)
    )
    relief -= 3.7 * np.exp(-((R / 0.36) ** 2))
    a = x0 + sign * (w * X - h * 0.21 * Y)
    b = y0 + h * Y
    d = (-49 if mom else -38) + 10 * X + 3 * Y - 14 * D - relief * smooth(0.03, 0.34, D)
    if mom:
        # Soften the ridge into a fleshy lobe. Keep its front tangent to the
        # stud, even where the small triangular fossa meets the lower helix.
        pad = smooth(0.29, 0.66, Y) * smooth(0.02, 0.32, D)
        lobe = -60.4 + 0.64 * sign * (a - x0) + 2.8 * smooth(0.8, 1, Y)
        d += pad * (lobe - d)
    coords = np.stack([a, d, b], axis=-1).reshape(-1, 3)
    faces = net(64, 45) + [tuple(range(63, -1, -1)), tuple(range(2816, 2880))]
    put(
        "耳廓 " + ("L" if sign > 0 else "R"),
        coords,
        faces,
        "e3997c",
        (0.025 if mom else 0.27) * smooth(-0.3, 0.4, D).ravel(),
        0.52,
    )
    if mom:
        mobius(put, x0 - sign * 0.6, y0 + 17.5, sign)


def mobius(put, x, y, sign):
    """Flush 14.8 mm stud. A square gold wire turns through three half turns."""
    rows, n = 144, 32
    a = np.arange(rows)[:, None] * (2 * pi / rows)
    b = np.arange(n)[None, :] * (2 * pi / n)
    # Convert physical dimensions to the same coordinates as the ear.
    px = 1506 / 1680

    def bevel(q):
        return np.sign(q) * np.abs(q) ** 0.19

    twist = 1.5 * a + 0.26
    wide = 1.18 * px * bevel(np.cos(b))
    thin = 1.18 * px * bevel(np.sin(b))
    radius = 5.9 * px + wide * np.cos(twist) - thin * np.sin(twist)
    u = radius * np.sin(a)
    depth = wide * np.sin(twist) + thin * np.cos(twist)
    angle = np.arctan(0.64)
    world_x = x + sign * (u * np.cos(angle) - depth * np.sin(angle))
    world_d = -62.25 + u * np.sin(angle) + depth * np.cos(angle)
    world_y = y - radius * np.cos(a)
    points = np.stack((world_x, world_d, world_y), -1).reshape(-1, 3)
    # At the seam each vertex joins its opposite on the first section.
    faces = net(n, rows)
    for j in range(n):
        end = (rows - 1) * n
        k = (j + n // 2) % n
        faces.append((end + j, end + (j + 1) % n, (k + 1) % n, k))
    ring = put(
        "莫比乌斯金环 · " + ("左" if sign > 0 else "右"),
        points,
        faces,
        "ffc14c",
        0,
        0.21,
    )
    if ring is not None:
        ring["扭转角度"] = 540
        ring["外径 mm"] = float(2 * radius.max() / px)


def build(mom, put):
    for sign in (-1, 1):
        ear(mom, sign, put)
