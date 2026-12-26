"""Portrait meshes in the coordinate system of the approved wardrobe plates.

The profile curve gives the skull, zygoma and jaw. The facial landmarks drive
the projection and the displacement together. No view-dependent deformation.
"""

from math import pi

import numpy as np

MOTHER = [
    (41, 508, 3, -13, 0),
    (47, 508, 37, -49, 39),
    (60, 508, 65, -81, 71),
    (90, 510, 88, -126, 92),
    (125, 510, 98, -146, 110),
    (165, 508, 100, -150, 115),
    (200, 507, 96, -147, 111),
    (229, 506, 95, -144, 100),
    (249, 504, 94, -143, 89),
    (260, 503, 91.5, -142, 79),
    (280, 501, 84, -139, 55),
    (294, 500, 73, -137, 27),
    (305, 499, 59.5, -136, -5),
    (315, 498, 42, -133, -45),
    (322, 498, 24, -128, -78),
    (324.4, 498, 12, -121, -97),
    (325.2, 498, 3, -113, -109),
]
SON = [
    (37, 505, 4, -12, -2),
    (42, 504, 41, -47, 42),
    (55, 504, 73, -85, 82),
    (90, 503, 101, -128, 112),
    (130, 500, 110, -154, 132),
    (180, 500, 113, -161, 142),
    (224, 500, 112, -153, 138),
    (265, 498, 112, -152, 119),
    (292, 496, 109, -149, 86),
    (314, 494, 102, -146, 56),
    (331, 493, 95, -144, 37),
    (350, 491, 80, -140, 18),
    (366, 487, 59, -135, -27),
    (375, 484, 38, -129, -65),
    (380, 482, 18, -120, -92),
    (381, 482, 4, -109, -103),
]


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


def portrait_uv(mom, x, y):
    if mom:
        u = (x - 503 + 0.063 * (y - 198)) / 0.464
        v = (y - 198 - 0.084 * (x - 503)) / 0.443
        # Keep the brow line and inner corners as the upper lid relaxes.
        lid = smooth(78, 43, abs(abs(u) - 89)) * smooth(50, 13, abs(v))
        return (
            646 + u - 0.033 * lid * (u - 89 * np.sign(u)),
            430 + v - 0.107 * lid * (v - 1),
        )
    return x, y


def lip_line(x):
    """Height of the joined lips, in the same space as the wardrobe mesh."""
    u = x - 498
    t = np.minimum(abs(u) / 35.5, 1.1)
    return (
        275.7
        + 0.047 * u
        - 6.1 * t**2.3
        + 0.65 * np.exp(-((u / 4.7) ** 2))
        - 0.33 * np.exp(-(((abs(u) - 9) / 5) ** 2))
    )


def soft_smile_uv(x, y, upper):
    """Place the original upper and lower vermilion on either side of a UV seam."""
    u, v = portrait_uv(True, x, y)
    t = (x - 498) / 35.5
    r = abs(t)
    dv = y - lip_line(x)
    left = smooth(2.0, 1.06, r)
    # Landmarks along the two inner edges of the lips on mother-front.
    guide = [0, 0.25, 0.50, 0.72, 0.9, 1.0, 1.18]
    top = np.interp(r, guide, [603, 602, 598, 593, 587, 583, 581])
    bottom = np.interp(r, guide, [622, 621, 614, 603, 591, 583, 581])
    margin = np.where(upper, top, bottom)
    focus = left * smooth(34, 12, abs(dv))
    delta = smooth(0, 13, dv) * 1.2
    dest = margin + 2.23 * dv - delta
    alpha = left * np.where(upper, smooth(-19, -4, dv), smooth(29, 7, dv))
    return u + focus * (646 + t * 91 - u), v + alpha * (dest - v)


def complexion(x, y, depth):
    """Tint the raised cheek and soften the deeper creases of the full grin."""
    a, b = portrait_uv(True, x, y)
    u = abs(a - 646) * 0.464
    v = (b - 430) * 0.443

    def falloff(s, t, w, h):
        return np.exp(-((s / w) ** 2 + (t / h) ** 2))

    cheek = falloff(u - 56, v - 38, 24, 16)
    fold = falloff(u - 28 - 0.59 * (v - 42), v - 56, 8.5, 20)
    corner = falloff(u - 41, v - 71, 7.5, 9.4)
    lid = falloff(u - 42, v - 15.5, 27, 5.4)
    chin = falloff(u, v - 105, 27, 15)
    # Preserve the nostril, lip edge and the character's small dimples.
    margin = smooth(34.5, 39.6, u) + smooth(71, 59, v) * smooth(22, 32, u)
    blend = (0.58 * fold + 0.54 * corner) * np.minimum(1, margin)
    blend = np.maximum(blend, 0.34 * lid)
    blend = np.maximum(blend, 0.30 * cheek + 0.1 * chin)
    blend *= smooth(-56, -95, depth)
    rose = np.stack(
        [0.95 + cheek * 0.145, 0.505 - 0.118 * cheek, 0.35 - 0.018 * cheek], axis=1
    )
    seam = falloff(x - 498, y - lip_line(x), 24, 0.74)
    contact = smooth(0.03, 0.25, seam)[:, None]
    color = rose * (1 - contact) + np.array([0.151, 0.028, 0.023]) * contact
    return np.column_stack((color, np.maximum(0.46 * seam, np.minimum(0.68, blend))))


def catchlight(u, v):
    # Accentuate the original small window reflection in each cornea.
    offset = u - np.where(u < 646, 553.5, 730.5)
    glint = np.exp(-((offset / 3.3) ** 2 + ((v - 425) / 3.15) ** 2))
    return np.column_stack((np.ones((len(u), 3)) * 1.32, 0.62 * glint))


def face_depth(mom, x, y):
    """Analytic cheek, eyelid, brow, nasal bridge, alar cartilage and lips."""
    # Warp to a shared anatomical coordinate frame centred between the eyes.
    if mom:
        px, py = portrait_uv(True, x, y)
        u = (px - 646) * 0.463
        v = (py - 430) * 0.443
        scale = 1.0
    else:
        u = (x - 487.5 + 0.10 * (y - 223)) * 0.815
        v = (y - 223 - 0.101 * (x - 487.5)) * 0.815
        scale = 1.2
    w = np.abs(u)

    def g(a, b, sx, sy):
        return np.exp(-((a / sx) ** 2 + (b / sy) ** 2))

    shape = 0.0
    # Malar plane, temples, upper and lower orbital rims.
    if mom:
        shape += 10.6 * g(w - 53, v - 34, 34, 27)
        shape += 3.35 * g(w - 59, v - 59, 26, 32)
    else:
        shape += 10.2 * g(w - 53, v - 28, 31, 21)
    shape += 4.2 * g(w - 48, v - 13, 41, 22)
    shape -= 2.7 * g(w - 84, v + 9, 16, 27)
    shape += 6.5 * g(w - 43, v + 20, 31, 10)
    shape += 4.2 * g(u, v + 19, 19, 18)
    e = (w - 41) / 22.0
    eye_v = v - (1.1 if not mom else 2.2) + 3.3 * e
    shape -= 10.6 * g(w - 41, eye_v, 25, 14)
    shape += 8.75 * g(w - 41, eye_v, 16, 11)
    shape -= 2.5 * g(w - 20, eye_v - 1, 6, 4)
    envelope = np.exp(-np.power(e, 8))
    top = -7.3 + 7.8 * e * e
    bottom = 5.8 - 4.7 * e * e
    shape += envelope * (
        2.9 * np.exp(-(((eye_v - top + 1.25) / 2.5) ** 2))
        + 1.75 * np.exp(-(((eye_v - bottom - 1) / 2.6) ** 2))
    )
    shape -= envelope * 1.38 * np.exp(-(((eye_v - top + 5.2) / 1.62) ** 2))
    shape += 1.25 * g(w - 42, v - 13, 19, 4)
    # Cartilage: a smooth bridge broadening at the tip, alae and recessed nares.
    a = u if mom else u + 1.7
    h = v if mom else v - 1.8
    shape += 10.25 * g(a, h - 26, 12.35, 24.8)
    shape += 5.4 * g(a, h - 6, 14.2, 26)
    shape += 8 * g(a, h - 44, 23, 14.8)
    shape += (9.15 if mom else 11.2) * g(a, h - 45, 12.0, 11.6)
    shape += 4.8 * g(a, h - 53, 5.6, 7.8)
    shape += 9.7 * g(abs(a) - 17.3, h - 48, 8.7, 8.55)
    shape -= 4.7 * g(abs(a) - 14, h - 54.3 + 0.11 * (abs(a) - 14), 5.6, 2.45)
    shape -= 1.4 * g(abs(a) - 26, h - 46, 3, 6)
    shape -= 1.9 * g(a, h - 61, 10, 2.9)
    # Philtrum and cheeks. Relief follows the actual mouth opening on each design.
    if mom:
        m = x - 498
        line = y - lip_line(x)
        arch = 0.9 * np.exp(-(((abs(m) - 8) / 6) ** 2))
        roll = np.exp(-((m / 29.6) ** 4))
        shape += 5.1 * g(m, v - 72, 38, 21)
        shape += 0.8 * g(abs(m) - 3.85, v - 65, 2.4, 6)
        shape += roll * (
            4.35 * np.exp(-(((line + 3.25 + arch) / 3.8) ** 2))
            - 2.35 * np.exp(-((line / 1.5) ** 2))
            + 5.15 * np.exp(-(((line - 4.7) / 4.6) ** 2))
        )
        shape -= 1.95 * g(m, v - 91, 18, 5.5)
        shape += 5.1 * g(m, v - 105, 29, 16.5)
        shape -= 2.18 * g(abs(m) - 36, line, 6.2, 5.5)
        return shape
    m = u + 0.9
    shape += 6.4 * g(m, v - 72, 41, 21)
    shape += 1.1 * g(abs(m) - 3.85, v - 65, 2.4, 6)
    shape -= 0.75 * g(m, v - 65, 2.5, 5)
    k = abs(m) / 30
    smile = 78.3 + 2 * k * k
    vv = v - smile
    atten = np.exp(-(k**6) * 1.5)
    shape += (
        atten
        * 5.25
        * np.exp(-(((vv + 4.7 + 1.2 * np.exp(-(((abs(m) - 7) / 5) ** 2))) / 3.4) ** 2))
    )
    shape -= atten * 2.3 * np.exp(-(((vv - 0.4) / 1.9) ** 2))
    shape += atten * 6.7 * np.exp(-(((vv - 6.3) / 4.6) ** 2))
    shape -= 2.6 * g(m, v - 94, 17, 4.4)
    shape += 7.2 * g(m, v - 110, 27, 14.0)
    shape -= 3.2 * g(abs(m) - 30, vv, 6.4, 5.2)
    shape += 0.9 * g(u - 12, v + 60, 1.8, 2.1) + 0.8 * g(u, v + 56, 2, 1.8)
    return shape * scale


def surface(mom, x, y):
    profile = MOTHER if mom else SON
    cx, width, front, back = hermite(profile, y)
    fraction = np.clip((x - cx) / width, -1.0, 1.0)
    return (
        (front + back) * 0.5
        - (back - front) * 0.5 * np.maximum(0, 1 - fraction**2) ** 0.44
        - face_depth(mom, x, y) * smooth(0.99, 0.80, abs(fraction))
    )


def net(n, m, wrap=True):
    faces = []
    for r in range(m - 1):
        for j in range(n if wrap else n - 1):
            a = r * n + j
            b = r * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    return faces


def skull(mom, put):
    # Densify the angle samples over the face, leaving a continuous quad flow
    # around the cranium. The two tiny polar caps are inside hair / under chin.
    nodes = MOTHER if mom else SON
    vertical = np.linspace(nodes[0][0], nodes[-1][0], 309)
    phi = np.linspace(-pi, pi, 376, endpoint=False)
    phi = phi - 0.59 * np.sin(phi)
    y = vertical[:, None] + np.zeros_like(phi)[None, :]
    cx, width, front, back = hermite(nodes, vertical[:, None])
    squash = 0.88 + 0.12 * smooth(66, 179, y)
    width = width * squash
    x = cx + width * np.sin(phi)
    co = np.cos(phi)
    d = (front + back) * 0.5 - (back - front) * 0.5 * np.sign(co) * np.abs(co) ** 0.88
    d *= squash
    if mom:
        # One continuous row of quads follows the closed mouth. Re-evaluate
        # the depth on the moved rows to keep the cheek curvature intact.
        center = vertical[np.argmin(abs(vertical - 276))]
        region = (
            smooth(0.26, 0.48, co)
            * smooth(75, 51, abs(x - 498))
            * smooth(26, 0, abs(y - center))
        )
        y += region * (lip_line(x) - center)
        moved = region > 0
        c, w, f, b = hermite(nodes, y[moved])
        d[moved] = (f + b) * 0.5 - (b - f) * 0.5 * np.maximum(
            0, 1 - ((x[moved] - c) / w) ** 2
        ) ** 0.44
    d -= face_depth(mom, x, y) * smooth(0.18, 0.59, co)
    # Taper the occiput into the neck, with no under-chin texture from the coat.
    if not mom:
        d -= 10 * smooth(0.22, -0.79, co) * smooth(262, 319, y)
    # The under-jaw is softly shaded into the neck.
    # Soft UV boundaries stop the hair and collar textures wrapping onto skin.
    weight = (
        smooth(0.06, 0.60, co)
        * smooth(77, 130, y)
        * smooth(335 if mom else 388, 319 if mom else 366, y)
    )
    if mom:
        weight *= smooth(0.987, 0.798, np.abs((x - cx) / width))
        # Keep the original chin shadow off the model's lower jaw.
        contour = np.interp(
            y,
            [90, 205, 229, 251, 271, 285, 298, 305, 314, 323, 329],
            [94, 81, 82, 81, 79, 71, 61, 53, 40, 21, 3],
        )
        weight *= smooth(0.0, 12.0, contour - abs(x - (504 - 0.073 * (y - 211))))
    else:
        weight *= smooth(1.0, 0.876, np.abs((x - cx) / width))
        contour = np.interp(
            y,
            [160, 230, 272, 302, 322, 338, 354, 362, 372, 377, 381],
            [111, 108, 108, 102, 96, 88, 71, 57, 39, 24, 8],
        )
        weight *= smooth(3.0, 22.0, contour - abs(x - (496 - 0.148 * (y - 300))))
    vertices = np.stack([x, d, y], axis=-1).reshape(-1, 3)
    n, m = len(phi), len(vertical)
    facets = net(n, m)
    facets += [tuple(range(n - 1, -1, -1)), tuple(range(n * (m - 1), n * m))]
    put(
        "Portrait · 脸与下颌",
        vertices,
        facets,
        "edb193" if mom else "e7a079",
        weight.ravel(),
        0.53,
    )


def oval(put, name, p, r, color, texture, rough=0.45):
    u = np.linspace(-pi, pi, 36, endpoint=False)[None, :]
    v = np.linspace(-1.565, 1.565, 23)[:, None]
    xyz = np.broadcast_arrays(np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v))
    points = np.stack(xyz, axis=-1).reshape(-1, 3) * np.array(r) + np.array(p)
    faces = net(36, 23)
    faces += [tuple(range(35, -1, -1)), tuple(range(792, 828))]
    put(name, points, faces, color, texture, rough)


def ear(mom, sign, put):
    # Cupped pinna, broad helix and interior relief.
    if mom:
        x0, y0 = (401, 229) if sign == -1 else (596, 232)
        w, h = 15.5, 25
    else:
        x0, y0 = (386, 262) if sign == -1 else (611, 282)
        w, h = (19, 38) if sign == -1 else (24, 39)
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
        point = (x0 - sign * 2.95, -65, y0 + 11.5)
        oval(put, "金耳钉", point, (4.34, 4.34, 4.34), "e6a533", 0.0, 0.24)


def eyes(mom, s, put):
    # Convex exposed cornea. The solid eyelids are sculpted into the surface.
    t = np.linspace(-1.0, 1.0, 83)[None, :]
    a = np.linspace(0, 1, 24)[:, None]
    if mom:
        u = 646 + s * (89 + 42.4 * t)
        v = 431 + 1.119 * (-6 * t + (-13 + 15 * t**2) * (1 - a) + (11 - 9 * t * t) * a)
        x = 503 + 0.464 * (u - 646) - 0.063 * 0.443 * (v - 430)
        y = 198 + 0.443 * (v - 430) + 0.084 * (x - 503)
    else:
        x = 487.5 + s * (51 + 24 * t) + 0 * a
        y = (
            223
            + (4.5 * s - 2.9 * t)
            + (-7.9 + 8 * t * t) * (1 - a)
            + (7.25 - 6.2 * t * t) * a
        )
    d = surface(mom, x, y) - 0.33 - 1.9 * np.sin(a * pi) * (1 - t * t)
    positions = np.stack([x, d, y], axis=-1).reshape(-1, 3)
    size = len(positions)
    hidden = positions.copy()
    hidden[:, 1] += 5
    main = net(83, 24, False)
    faces = main + [tuple(j + size for j in reversed(face)) for face in main]
    border = [
        *range(83),
        *range(165, size, 83),
        *range(size - 2, size - 84, -1),
        *range(size - 166, 0, -83),
    ]
    for i, j in zip(border, border[1:] + [0]):
        faces.append((i, j, j + size, i + size))
    put(
        "Cornea · 眼球表面 " + ("L" if s > 0 else "R"),
        np.vstack([positions, hidden]),
        faces,
        "ebd3bd",
        1.0,
        0.29,
    )


def build(mom, put):
    skull(mom, put)
    for sign in (-1, 1):
        ear(mom, sign, put)
        eyes(mom, sign, put)
