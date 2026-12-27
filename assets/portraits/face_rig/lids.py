"""Independent lids follow a spherical arc. No keys are added to the cheeks."""

import numpy as np

from . import BROWS, LEVELS, LIDS
from .clay import color_attribute, grid, rgb, smooth


def shapes(obj, poses):
    obj.shape_key_add(name="原位", from_mix=False)
    for name, xyz in poses:
        k = obj.shape_key_add(name=name, from_mix=False)
        k.data.foreach_set("co", np.asarray(xyz * 0.001, dtype="f").ravel())


def stroke(x, y, z, radius):
    # An elliptical cross section gives the line some body at profile angles.
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    return np.stack(
        (
            x[:, None] + a * 0,
            y[:, None] + radius[:, None] * np.cos(a) * 0.69,
            z[:, None] + radius[:, None] * np.sin(a),
        ),
        -1,
    )


def eyebrow(eye):
    h, side = eye.head, eye.side
    t = np.linspace(0, 1, 40)
    if h.mom:
        x = 16 + t * 55
        z = h.eye + 23.5 + 2.5 * np.sin(t * np.pi) + 0.6 * (t - 0.5)
        radius = np.sin(t * np.pi) ** 0.4 * (1.14 - 0.60 * t) * 3.8 + 0.08
    else:
        # A blunt inner end, nearly straight shaft and a short angled tip.
        x = 23 + t * 45
        z = h.eye + 29 + 3.8 * t - 4 * smooth(0.63, 1, t)
        radius = 0.1 + 5.1 * smooth(0, 0.12, t) ** 0.35 * (1 - 0.13 * t)
        radius *= 1 - 0.98 * smooth(0.62, 1.05, t)

    def arc(delta):
        height = z + delta
        y = h.depth(x, height) - 0.3
        return stroke(side * x, y, height, radius)

    obj = h.model(
        "眉 · 弧线", arc(0), grid(len(t), 12, True, side > 0), h.brow, side=side
    )
    shapes(
        obj,
        zip(
            BROWS,
            (
                arc(9 - 2 * t),
                arc(-6 + 2 * t),
                arc(3 - 10 * (1 - t)),
                arc(9 * (1 - t) - 3),
            ),
        ),
    )


def eyelids(eye):
    h, side = eye.head, eye.side
    # Extra samples at both canthi keep the corners joined during closure.
    u = np.r_[
        np.linspace(-34, -h.half, 11)[:-1],
        h.half * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 55)),
        np.linspace(h.half, 34, 11)[1:],
    ]
    x = h.span + u
    v = np.linspace(0, 1, 41 if h.mom else 21)[:, None]
    t = np.clip(u / h.half, -1, 1)
    arch = np.maximum(0, 1 - t * t) ** (0.83 if h.mom else 0.61)
    seam = h.eye + (0.35 if h.mom else 1.0) * t - (2.4 if h.mom else 3.7) * arch
    if h.mom:
        # These bands live on the moving lid mesh. The upper fold fans out
        # towards the temple, and the soft lower roll fades at both ends.
        fold = np.exp(-(((v - 0.22 - 0.065 * t) / 0.035) ** 2)) * arch
        # Leave the seam itself untouched, including at full closure.
        roll = np.exp(-(((v - 0.17) / 0.13) ** 2)) * smooth(0, 0.1, v) * arch

    def geometry(amount, top):
        travel = (13 if h.mom else 20.5) if top else (-7.7 if h.mom else -10)
        edge = seam + amount * travel * arch
        z = edge * (1 - v) + (h.eye + (31 if top else -31)) * v
        natural = h.depth(x, z)
        sphere = eye.front(x, z)
        reach = smooth(30, 22, abs(u)) * smooth(0.85, 0, v) ** 2
        # Roll the leading edge over the globe and feather into the fixed shell.
        delta = np.clip(eye.front(x, edge) - h.depth(x, edge) - 1.25, -3.5, -0.45)
        distance = np.hypot(u / 33, (z - h.eye) / 30)
        # The skirt crosses the shell tangentially outside the socket.
        bevel = 0.06 - 0.34 * smooth(1.06, 0.75, distance)
        y = np.minimum(natural + bevel + reach * (delta - bevel), sphere - 0.78)
        if h.mom and not top:
            y -= 0.78 * roll
        xx = np.broadcast_to(x, z.shape)
        return np.stack((side * xx, y, z), -1)

    def lash(lid):
        # Mother's lash line tapers to nothing at the corner.
        x, y, z = lid[0].T
        if h.mom:
            r = 1.3 * (1 + 0.15 * t) * smooth(-h.half, -9, u)
            # Thicken the roots from mid-lid outward, on the lid arc itself.
            r *= 1 + 0.30 * smooth(-0.5, 0, t)
            r *= smooth(h.half, h.half - 6, u)
        else:
            z = z + 0.18 * np.maximum(0, u - h.half)
            r = 1.55 * smooth(-h.half - 1, -9, u)
            r *= (1 + 0.32 * t) * smooth(h.half + 2, h.half - 2, u)
        keep = np.flatnonzero(r > 0)
        y = y - 0.72
        return stroke(x[keep], y[keep], z[keep], r[keep])

    for top in (True, False):
        samples = [geometry(a, top) for a in LEVELS]
        basis = samples[4]
        obj = h.model(
            "上眼皮" if top else "下眼皮",
            basis,
            grid(len(v), len(x), reverse=(side < 0) == top),
            h.lid,
            side=side,
        )
        colors = h.tint(basis[..., 0], basis[..., 2])
        tint = np.array(rgb("C86859")) - colors
        colors += (
            tint
            * (np.exp(-v * 6) * smooth(30, 21, abs(u)) * (0.44 if top else 0.32))[
                ..., None
            ]
        )
        if h.mom:
            if top:
                colors += 0.30 * fold[..., None] * (np.array(rgb("9B5E47")) - colors)
            else:
                colors += 0.34 * roll[..., None] * (np.array(rgb("FFE6C9")) - colors)
        color_attribute(obj, colors)
        shapes(obj, zip(LIDS, samples))
        if top:
            rim = lash(basis)
            obj = h.model(
                "睫缘", rim, grid(len(rim), 12, True, side > 0), h.ink, side=side
            )
            shapes(obj, zip(LIDS, map(lash, samples)))
