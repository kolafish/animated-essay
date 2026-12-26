"""Little articulated inhabitants of the winter park. Birds face local -Y."""

from math import atan2, cos, pi, sin

import feeding
from mathutils import Vector
from studio import group, key, link, mat, mesh
from timeline import SECONDS

# Crown, breast, shoulder, primaries, cheek, tail, bill and tail scale.
DRESS = {
    "乌鸦": (
        "1A2133",
        "242E42",
        "303950",
        "182032",
        "1A2133",
        "25334B",
        "0E1323",
        1.04,
    ),
    "麻雀": (
        "93502E",
        "F2D6A9",
        "A3582C",
        "59342B",
        "FFF0D3",
        "64362A",
        "382122",
        0.65,
    ),
    "灰喜鹊": (
        "22233A",
        "F4DDBD",
        "7CAAD5",
        "4779B5",
        "F8EDDA",
        "6699D3",
        "272134",
        1.35,
    ),
    "喜鹊": (
        "182237",
        "FAF3E6",
        "25596B",
        "1F324C",
        "182237",
        "2C556E",
        "13152A",
        1.44,
    ),
}


def clamp(x):
    return min(1.0, max(0.0, x))


def ease(x):
    return (3 - 2 * clamp(x)) * clamp(x) ** 2


def oval(name, pos, scales, color, parent, tilt=(0, 0, 0), n=9):
    """Build a low segment ellipsoid with smooth normals even at miniature scale."""
    k = n // 2 + 1
    points = [(0, 0, -1)]
    faces = []
    for i in range(1, k):
        v = pi * i / k
        for j in range(n):
            u = 2 * pi * j / n
            points.append((sin(v) * cos(u), sin(v) * sin(u), -cos(v)))
    points.append((0, 0, 1))
    for i in range(n):
        a, b = i + 1, 1 + (i + 1) % n
        faces.append((0, b, a))
        for _ in range(k - 2):
            faces.append((a, b, b + n, a + n))
            a, b = a + n, b + n
        faces.append((a, b, len(points) - 1))
    geometry = mesh(name, points, faces, mat("羽 · " + color, color))
    obj = link(name, geometry, pos, parent)
    obj.scale = scales
    obj.rotation_euler = tilt
    return obj


def line(name, a, b, width, color, parent):
    a, b = Vector(a), Vector(b)
    obj = oval(
        name, (a + b) / 2, (width, width, (a - b).length * 0.55), color, parent, n=6
    )
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


def bill(head, color, size):
    hinge = group("下喙 · Beak hinge", (0, -0.048, -0.011), head)
    pivot = group("上喙", (0, -0.048, -0.011), head)
    for upper in (True, False):
        vs, fs = [], []
        for i, (w, h, length) in enumerate(
            (
                (0.028, 0.023, 0),
                (0.022, 0.019, 0.028),
                (0.012, 0.012, 0.054),
                (0.002, 0.003, 0.083),
            )
        ):
            for j in range(7):
                a = j * pi / 6
                x = w * cos(a)
                z = sin(a) * h * (1 if upper else -0.60) - length**2 * 1.1
                vs.append((x, -length * size, z))
            if i:
                for j in range(7):
                    a = i * 7 + j
                    b = i * 7 + (j + 1) % 7
                    fs.append((a - 7, b - 7, b, a) if upper else (a, b, b - 7, a - 7))
        m = mesh("喙", vs, fs, mat("羽 · " + color, color))
        link("上喙" if upper else "下喙", m, (0, 0, 0), pivot if upper else hinge)
    return hinge


def bird(kind, pos, angle, scale, fly=False):
    crown, breast, shoulder, primary, cheek, tail, billcolor, length = DRESS[kind]
    root = group(kind, pos)
    root.rotation_euler.z = angle
    root.scale = (scale,) * 3
    body = group(kind + " · 重心", (0, 0, 0.128), root)
    head = group(kind + " · 扭头", (0, -0.075, 0.064), body)
    fan = group(kind + " · 尾羽", (0, 0.061, 0.01), body)
    legs = group(kind + " · 足", (0, 0, 0.089), root)
    oval("胸腹", (0, 0, 0), (0.078, 0.112, 0.079), breast, body, (0.00, 0, 0), 14)
    oval(
        "背羽",
        (0, 0.024, 0.036),
        (0.071, 0.109, 0.055),
        shoulder,
        body,
        (-0.17, 0, 0),
        12,
    )
    oval("头", (0, 0, 0), (0.071, 0.072, 0.068), crown, head, n=15)
    if kind in ("麻雀", "灰喜鹊"):
        oval("下颌", (0, -0.004, -0.032), (0.066, 0.063, 0.044), cheek, head, n=12)
    if kind in ("麻雀", "喜鹊", "乌鸦"):
        oval(
            "围脖",
            (0, -0.080, 0.012),
            (0.058, 0.04, 0.060 if kind != "麻雀" else 0.037),
            billcolor,
            body,
            n=12,
        )
    if kind == "乌鸦":
        for i in (-1, 0, 1):
            oval(
                "翘羽",
                (0.014 * i, 0.023, 0.062),
                (0.009, 0.036, 0.009),
                crown,
                head,
                (0.37, 0, -0.32 * i),
            )
    hinge = bill(head, billcolor, 0.62 if kind == "麻雀" else 1.03)
    if kind == "乌鸦":
        oval("舌", (0, -0.026, -0.0005), (0.018, 0.024, 0.004), "9D5443", hinge)
    eyes = []
    wings = []
    for s in (-1, 1):
        # Eye patches and tiny points of reflected sky.
        if kind == "麻雀":
            oval(
                "耳斑",
                (s * 0.063, -0.007, -0.020),
                (0.010, 0.016, 0.014),
                "492827",
                head,
            )
        eye = group("眼", (s * 0.047, -0.047, 0.005), head)
        eyes.append(eye)
        oval(
            "眼圈",
            (0, 0, 0),
            (0.019, 0.018, 0.021),
            "714326" if kind == "麻雀" else "5C6373",
            eye,
            n=12,
        )
        oval(
            "瞳孔",
            (0.002 * s, -0.002, 0.001),
            (0.017, 0.017, 0.019),
            "110F15",
            eye,
            n=12,
        )
        oval(
            "眼神光",
            (0.012 * s, -0.011, 0.010),
            (0.0053, 0.0053, 0.0053),
            "FFFAEC",
            eye,
            n=8,
        )
        # Bent tarsus, toes, and the folded shoulder with two covert strips.
        h = (s * 0.033, 0.018, -0.041)
        t = (s * 0.033, -0.005, -0.083)
        line("腿", (s * 0.027, 0.003, 0.009), h, 0.007, billcolor, legs)
        line("胫", h, t, 0.0056, billcolor, legs)
        oval("踝", h, (0.0068,) * 3, billcolor, legs, n=6)
        for side in (-1, 1):
            line(
                "爪",
                t,
                (s * 0.034 + side * 0.015, -0.040, -0.087),
                0.0045,
                billcolor,
                legs,
            )
        line("爪", t, (s * 0.03, 0.021, -0.086), 0.0045, billcolor, legs)
        oval(
            "肩胛",
            (0.062 * s, 0.021, 0.013),
            (0.030, 0.091, 0.049),
            shoulder,
            body,
            (-0.11, 0, 0),
            12,
        )
        for j in range(3):
            tint = primary
            if kind in ("麻雀", "喜鹊") and j == 1:
                tint = "F2D9B0" if kind == "麻雀" else "F9F1E1"
            oval(
                "覆羽",
                (s * (0.080 - j * 0.001), 0.053 + j * 0.011, -0.014 + j * 0.019),
                (0.011, 0.082, 0.014),
                tint,
                body,
                (-0.16, 0, s * 0.11),
            )
        if fly:
            arm = group(kind + " · 展翅", (s * 0.060, -0.033, 0.035), body)
            tip = group("初级飞羽", (s * 0.093, 0, 0), arm)
            wings.append((arm, tip, s))
            oval(
                "次级飞羽",
                (s * 0.058, 0.015, 0),
                (0.081, 0.074, 0.023),
                shoulder,
                arm,
                n=10,
            )
            for j in range(6):
                oval(
                    "羽片",
                    (s * (0.065 - 0.007 * j), -0.019 + j * 0.016, 0.001 * j),
                    (0.105 - 0.006 * j, 0.023, 0.009),
                    primary if j < 4 else shoulder,
                    tip,
                    (0, 0, s * (-0.13 + 0.16 * j)),
                )
    for j in (-1, 0, 1):
        oval(
            "尾羽",
            (j * 0.016, 0.101 * length, 0),
            (0.026, 0.113 * length, 0.011),
            tail if not j else primary,
            fan,
            (0, 0, -0.098 * j),
        )
    return root, body, head, fan, legs, hinge, eyes, wings


def rot(obj, xyz, frame):
    obj.rotation_euler = xyz
    key(obj, "rotation_euler", frame)


def shift(obj, pos, frame):
    obj.location = pos
    key(obj, "location", frame)


def blink(eyes, at, fps):
    for eye in eyes:
        for dt, z in [(-1, 1), (0, 0.115), (1, 1)]:
            eye.scale.z = z
            key(eye, "scale", 1 + round(at * fps) + dt)


def crow(fps):
    # The top of the park's low bough is at z=2.55.
    parts = bird("乌鸦", (-1.1, -24.9, 2.55), -0.54, 1.08)
    _, body, head, tail, _, hinge, eyes, _ = parts
    from crow import dress

    blink(dress(parts, fps), 30.82, fps)
    blink(eyes, 30.82, fps)
    for t, b, h, yaw, opening in [
        (0, 0, 0.08, -0.1, 0),
        (29.85, 0, 0.08, -0.10, 0),
        (30.08, 0.12, 0.19, -0.14, 0),
        (30.17, -0.02, -0.05, -0.1, 0.19),
        (30.25, -0.16, -0.28, -0.11, 0.65),
        (30.40, -0.15, -0.16, -0.12, 0.60),
        (30.51, 0.03, 0.00, -0.05, 0.02),
        (30.66, 0.09, 0.14, 0.1, 0),
        (30.91, 0.02, 0.00, 0.28, 0),
        (31.13, 0.03, 0.12, 0.48, 0),
        (31.6, 0.08, 0.23, 0.6, 0),
    ]:
        f = 1 + t * fps
        rot(body, (b, 0, 0), f)
        rot(tail, (-0.13 - b * 0.6, 0, 0), f)
        rot(head, (h, 0.14 * sin(3 * yaw), yaw), f)
        rot(hinge, (opening, 0, 0), f)


def forage(fps, kind, x, y, size, angle, delay, departure=None, detail=None):
    base = Vector((x, y, -0.014))
    root, body, head, tail, legs, _, eyes, wings = bird(
        kind, base, angle, size, departure is not None
    )
    flight = departure is not None
    end = 1.0 + delay if flight else SECONDS
    # The relative rotations put the beak tip just above the soil at full extension.
    for k in range(-1, 1 + int(end / 0.69)):
        for t, amount, twist in [
            (0, 0, 0.23),
            (0.21, 0.07, 0.06),
            (0.35, 1, 0.02),
            (0.415, 1, 0),
            (0.54, 0.04, -0.20),
        ]:
            at = t + delay + k * 0.69
            if at > end - 0.21 or at < -0.18:
                continue
            f = 1 + at * fps
            a = 0.81 if kind == "麻雀" else 0.58
            rot(body, (0.05 + a * amount, 0, 0), f)
            rot(head, (0.04 + 0.49 * amount, 0, twist), f)
            rot(tail, (0.1 - 0.44 * amount, 0, 0), f)
    if not flight:
        return
    if detail:
        index, palette = detail
        feeding.closeup(root, index, palette, 1 + round(end * fps), kind == "麻雀")
    blink(eyes, end - 0.32, fps)
    # Short crouch, spring from the ground, lift and fold the wing tips out of phase.
    dx, dy = departure
    aim = atan2(dx, -dy)
    aim = angle + (aim - angle + pi) % (2 * pi) - pi
    for k in range(-3, 24):
        t = k / fps
        frame = 1 + round(end * fps) + k
        open_ = ease((k + 1) / 2)
        turn = ease((k + 3) / 6)
        extension = max(0.035, open_)
        rise = max(0, t)
        hop = rise * 2.40 - 0.22 * (rise**2)
        pos = base + Vector((dx, dy, 0)) * rise**1.43 + Vector((0, 0, hop))
        if k == -1:
            pos.z -= 0.011
        shift(root, pos, frame)
        rot(root, (0, 0, angle + turn * (aim - angle)), frame)
        rot(body, (-0.42 * open_ + 0.23 * ease(k / 5), 0, 0), frame)
        rot(tail, (-0.25, 0, 0), frame)
        rot(legs, (1.25 * open_, 0, 0), frame)
        rot(head, (0.13, 0.0, 0.04), frame)
        for arm, tip, s in wings:
            phi = k * pi * 0.68
            arm.scale = (extension, 1, 0.55 + 0.45 * open_)
            key(arm, "scale", frame)
            rot(arm, (0, -s * (1.07 * cos(phi)), 0), frame)
            rot(tip, (0, -s * 0.47 * cos(phi - 0.95), 0), frame)


def build(fps):
    crow(fps)
    plumage = feeding.palette()
    for index, bird_data in enumerate(
        (
            ("麻雀", -2.84, 0.24, 0.63, 0.04, -0.03, (-4.0, -0.25)),
            ("麻雀", -2.99, 0.68, 0.59, 1.87, 0.07, (-3.15, 1.93)),
            ("麻雀", -3.40, 0.59, 0.58, 1.94, 0.17, (-3.7, 2.0)),
            ("灰喜鹊", -2.83, 1.22, 0.91, -0.38, 0.14, (-2.6, 3.7)),
        )
    ):
        forage(fps, *bird_data, detail=(index, plumage))
    forage(fps, "喜鹊", 2.98, -1.26, 0.91, -0.85, 0.32)
    forage(fps, "麻雀", -4.1, -6.19, 0.65, 0.83, 0.12)
    forage(fps, "喜鹊", 3.61, -11.0, 1.0, -1.27, 0.1)
    forage(fps, "灰喜鹊", 3.72, -26.6, 0.90, 0.61, 0.03)
