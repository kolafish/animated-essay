"""Continuous hand topology for the two close-ups. Coordinates below in mm.
The left palm faces the viewer. The right hand is pronated to show its nails.
"""

from math import cos, pi, sin
from math import radians as rad

import numpy as np
from acting import ease
from mathutils import Vector as V
from studio import link, mesh, rgb

# Centre at MCP, base height, radius, lengths of the three finger bones, fan.
BONES = (
    (-30, 83, 9.8, (35, 21, 19), -12),
    (-9, 87, 10.1, (38, 24, 20), -3),
    (12, 82, 9.45, (36, 22, 19), 8),
    (31, 73, 8.05, (28, 16, 16), 19),
)
STEPS = 6
NAMES = ("拇指", "食指", "中指", "无名指", "小指")


def directions(j, curl):
    x, z, w, (a, b, c), fan = BONES[j]
    angle = rad(fan * (1 - 0.92 * curl))
    lateral = V((cos(angle), 0, -sin(angle)))

    def axis(p):
        return V((sin(angle) * cos(p), -sin(p), cos(angle) * cos(p)))

    p = rad((3, 0, 3, 8)[j] + (67, 71, 71, 69)[j] * curl)
    q = p + rad((6, 5, 9, 10)[j] + (91, 91, 91, 90)[j] * curl)
    r = q + rad((2, 1, 4, 5)[j] + (59, 61, 60, 59)[j] * curl)
    m = V((x, (0, 2, 1, -2)[j], z))
    pip = m + axis(p) * a
    dip = pip + axis(q) * b
    return w, m, pip, dip, axis, lateral, p, q, r, c


def pad(j, curl=0, tip=False):
    w, _m, pip, dip, axis, u, _p, q, r, c = directions(j, curl)
    if tip:
        a = dip + axis(r) * (c - 5.4)
    else:
        a = pip.lerp(dip, 0.43) - axis(q).cross(u) * (w * 0.88)
    return a * 0.001


def fingertip():
    # Right nail towards the lens. Place the soft tip just in front of the pad.
    x, y, z = pad(0, 0, True)
    return V((x, -y, z))


class Surface:
    def __init__(self, bends, right):
        self.pts = []
        self.faces = []
        self.colors = []
        self.right = right
        self.base()
        for j in range(4):
            self.finger(j, bends[j + 1])
        self.thumb(bends[0])

    def add(self, v, tone="f2ad8b"):
        self.pts.append(tuple(v))
        self.colors.append(tone)
        return len(self.pts) - 1

    def skin(self, a, b, skip=()):
        for i in range(len(a)):
            if i not in skip:
                k = (i + 1) % len(a)
                self.faces.append((a[i], a[k], b[k], b[i]))

    def base(self):
        # 17 longitudinal rows per side, 3 interior crotches on the last ring.
        levels = [
            (-24, 24, 17, 0),
            (-16, 25, 17, 0),
            (-5, 25, 16, 0),
            (3, 26, 16, 0),
            (14, 32, 17, -1),
            (26, 37, 18, -1),
            (40, 41, 18, 0),
            (54, 42, 17, 0),
            (61, 42, 16, 0),
            (72, 42, 14, 0),
        ]
        loops = []
        for j, (height, w, depth, centre) in enumerate(levels):

            def sample(i, side, j=j, w=w, height=height, centre=centre, depth=depth):
                t = (i - 8) / 9
                X = w * t
                profile = (1 - abs(t) ** (2.1 + min(j / 5, 1) * 1.7)) ** 0.48
                mound = max(0, 1 - ((t + 0.54) / 0.52) ** 2) * max(
                    0, 1 - ((height - 30) / 31) ** 2
                )
                outer = max(0, 1 - ((t - 0.72) / 0.46) ** 2) * max(
                    0, 1 - ((height - 35) / 46) ** 2
                )
                arch = (1 - t * t) * min(1, max(0, (height - 10) / 40))
                y = centre + depth * side * profile + 3 * arch
                if side == -1:
                    # Curved heel of the thumb, hypothenar pad and a hollow
                    # between them. Four small fat pads sit below the fingers.
                    thenar = max(0, 1 - ((t + 0.47 + (height - 30) / 90) / 0.48) ** 2)
                    thenar *= max(0, 1 - ((height - 30) / 32) ** 2)
                    hollow = max(0, 1 - ((t - 0.07) / 0.44) ** 2) * max(
                        0, 1 - ((height - 40) / 24) ** 2
                    )
                    pads = (
                        max(0, 1 - ((height - 62) / 12) ** 2)
                        * (1 - cos(pi * i / 2))
                        * 2.06
                    )
                    y += 3.15 * hollow - 6.3 * thenar - pads
                    y -= (
                        mound * 5.5
                        + outer * 7.65
                        + min(1, max(0, (height - 47) / 14)) * 2.8
                    )
                    # Cushion the ridge where the thumb web meets the palm.
                    if j == 7 and i < 5:
                        y -= (1.2, 2.8, 3.4, 1.6, 0.65)[i]
                    if j == 4:
                        y -= 1.65 * (1.0 - max(0, 1 - (t / 0.4) ** 2))
                if side == 1:
                    y += 2 * arch
                incline = np.interp(
                    i,
                    (-1, 0, 2, 4, 6, 8, 10, 12, 14, 16, 17),
                    (-5, -3, 0, 1, 4, 2, -1, -4, -10, -13, -14),
                )
                z = height + incline * ease(height, 45, 72)
                if j == 9:
                    z += 2.5 if side == 1 else -1.5
                    if side != 0:
                        y = side * (10.3 if i % 4 == 0 else 13.1) + 2 * arch
                tone = "f2ad89" if side >= 0 else "ffbf9e"
                if side < 0 and (mound > 0.56 or outer > 0.58):
                    tone = "f9a389"
                if j == 2:
                    tone = "e99a7b"
                if j == 8 and side < 0:
                    tone = "ffa38b"
                return self.add((X, y, z), tone)

            line = (
                [sample(-1, 0)]
                + [sample(i, -1) for i in range(17)]
                + [sample(17, 0)]
                + [sample(i, 1) for i in range(16, -1, -1)]
            )
            if loops:
                self.skin(loops[-1], line, (0, 1, 2) if 5 <= j <= 7 else ())
            else:
                self.faces.append(tuple(reversed(line)))
            loops.append(line)
        self.socket = (
            loops[4][:4]
            + [loops[i][3] for i in (5, 6, 7)]
            + loops[7][2::-1]
            + [loops[i][0] for i in (6, 5)]
        )
        self.web = [line[0]]
        for i in (4, 8, 12):
            a, b = (V(self.pts[line[j]]) for j in (1 + i, 35 - i))
            self.web.append(self.add((a + b) / 2 + V((0, 0, 3)), "ee9b78"))
        self.web.append(line[18])
        self.knuckles = line

    def ring(self, prev, centre, u, v, w, d, tone, thumb=False, crease=0.0):
        band = []
        for i in range(12):
            a = pi * (i / 6 - (0.75 if thumb else 1))
            x, y = cos(a), sin(a)
            shade = tone
            if not thumb and y < -0.42:
                shade = "ffb59a" if tone == "f1a989" else "ffad91"
            if (
                not thumb
                and y < -0.75
                and tone in ("faab8b", "f7a487", "f69f85", "f39e81")
            ):
                shade = "ffa18a"
            if thumb and x > 0.52:
                shade = "ffac90" if tone != "f5a488" else "ff9f82"
                if crease:
                    shade = "ee9078"
            if not thumb and crease and (y < -0.73 or y > 0.72):
                shade = "ec8f75" if y < 0 else "e89b7f"
            along = u.cross(v)
            pleat = 0 if thumb else crease * 18 * x * (x + 0.32)
            band.append(
                self.add(
                    centre
                    + w * x * (1 - crease * max(x, 0) ** 4 if thumb else 1) * u
                    + d * y * (1 - crease * abs(y) ** 4) * v
                    + pleat * along,
                    shade,
                )
            )
        self.skin(prev, band)
        return band

    def nail(self, base, across, out, forward, w, thumb=False):
        # Short, slightly convex nail with a pale free edge.
        last = None
        for t, width, tone in (
            (-0.68, 0.28, "de9379"),
            (-0.57, 0.57, "eea18a"),
            (-0.40, 0.67, "f5b79f"),
            (0.05, 0.67, "f4b59d"),
            (0.37, 0.65, "fac1aa"),
            (0.48, 0.625, "ffd9ba"),
            (0.55, 0.57, "ffe2c3"),
            (0.60, 0.38, "f6c0aa"),
        ):
            row = []
            for i in range(-4, 5):
                x = width * i / 4
                bulge = (
                    (0.850 if thumb else 0.824)
                    - 0.676 * x * x
                    - (0.075 if thumb else 0.108) * t
                    - 0.30 * max(0, t) ** 2
                )
                row.append(
                    self.add(
                        base + w * (x * across + bulge * out + 0.87 * t * forward), tone
                    )
                )
            if last:
                for i in range(len(row) - 1):
                    self.faces.append((last[i], row[i], row[i + 1], last[i + 1]))
            last = row

    def finger(self, j, curl):
        k = 4 * j
        prev = (
            [self.web[j]]
            + self.knuckles[1 + k : 6 + k]
            + [self.web[j + 1]]
            + self.knuckles[31 - k : 36 - k]
        )
        # The last five indices travel from ulnar to radial on the back.
        w, m, pip, dip, axis, u, p, q, r, c = directions(j, curl)

        def band(pt, a, ww, dd, tone="f1a989", groove=0):
            nonlocal prev
            v = axis(a).cross(u)
            prev = self.ring(prev, pt, u, v, ww * w, dd * w, tone, crease=groove)

        # Rounded bends use multiple loops across the outside and a short
        # crease on the inside of each joint. Fingers share the palm boundary.
        def bend(centre, before, after, radius, scale):
            for t, bb in (
                (0, 1),
                (0.23, 1.035),
                (0.43, 1.02),
                (0.50, 0.99),
                (0.57, 1.02),
                (0.77, 1.015),
                (1, 0.963),
            ):
                pt = centre + radius * (
                    (t * t) * axis(after) - ((1 - t) ** 2) * axis(before)
                )
                a = before + (after - before) * t
                sc = bb * scale
                band(
                    pt,
                    a,
                    sc,
                    0.93 * sc,
                    "ef9e80" if 0.23 <= t <= 0.77 else "f1a989",
                    0.042 if t == 0.5 else 0,
                )

        band(m + V((0, 0, -5)), p * 0.12, 1.10, 1.12)
        band(m - V((0, 0, 1.8)), p * 0.31, 1.07, 1.06)
        band(m, p * 0.40, 1.058, 1.04, "f1a284", 0.024)
        band(m + axis(p) * 1.85, p * 0.53, 1.045, 1.035)
        band(m + axis(p) * 7, p * 0.83, 1.02, 1.00)
        band(m.lerp(pip, 0.397), p, 1.038, 1.061)
        band(m.lerp(pip, 0.604), p, 0.966, 0.937)
        bend(pip, p, q, w * 1.01, 0.944)
        band(pip.lerp(dip, 0.535), q, 0.912, 0.954)
        bend(dip, q, r, w * 0.776, 0.852)
        n = axis(r)
        for t, ww, dd, shade in (
            (0.51, 0.85, 0.855, "faab8b"),
            (0.655, 0.817, 0.815, "f7a487"),
            (0.794, 0.717, 0.696, "f69f85"),
            (0.915, 0.497, 0.506, "f39e81"),
            (0.985, 0.255, 0.26, "f2a084"),
            (1, 0.09, 0.105, "f5a489"),
        ):
            band(dip + t * c * n, r, ww, dd, shade)
        self.faces.append(tuple(prev))
        self.nail(dip + 0.582 * c * n, u, n.cross(u), n, w)

    def thumb(self, bend):
        # Opposition is a three-dimensional sweep around the thenar eminence.
        prev = self.socket

        def vec(x, y, z):
            return V((x, y, z))

        # Swing each phalanx around its parent rather than shortening the
        # thumb in mid reach by interpolating absolute fingertip coordinates.
        def swing(extended, tucked):
            u, v = V(extended), V(tucked)
            length = (1 - bend) * u.length + bend * v.length
            return u.normalized().slerp(v.normalized(), bend) * length

        a = vec(-33, -9, 33)
        b = a + swing((-16, -4, 13), (0, -23, 11))
        c = b + swing((-15, 1, 16), (18, -20, 15))
        d = c + swing((-16, 2, 18), (24, -8, 10))

        def basis(n):
            n = n.normalized()
            u = V((-n.y, n.x, 0)).normalized()
            return u, n.cross(u)

        n0 = vec(-0.73, -0.65, 0.12)
        n1 = (b - a).normalized()
        n2 = (c - b).normalized()
        n3 = (d - c).normalized()

        def band(pt, n, w, h, tone="f2a886", groove=0):
            nonlocal prev
            u, v = basis(n)
            prev = self.ring(prev, pt, u, v, w, h, tone, True, groove)

        band(a.lerp(b, 0.36), n0.lerp(n1, 0.37), 14.2, 18.1)
        for idx in range(4, 9):
            weight = (1 - bend) * (1 - abs(idx - 6) / 3)
            point = V(self.pts[prev[idx]])
            point.y -= 4.0 * weight
            point.x -= 1.2 * weight
            self.pts[prev[idx]] = tuple(point)
        band(a.lerp(b, 0.67), n1, 13.5, 16.7)
        band(b, n1.lerp(n2, 0.44), 12.4, 13.7, "ee9d7b")
        band(b.lerp(c, 0.28), n2, 11.9, 11.8)
        band(b.lerp(c, 0.63), n2, 10.8, 11.1)
        band(b.lerp(c, 0.84), n2.lerp(n3, 0.16), 11.4, 11.2)
        band(b.lerp(c, 0.94), n2.lerp(n3, 0.37), 11.2, 10.95)
        band(c, n2.lerp(n3, 0.48), 11, 10.8, "e99a7b", 0.047)
        band(c.lerp(d, 0.058), n2.lerp(n3, 0.68), 11.1, 10.98)
        band(c.lerp(d, 0.14), n2.lerp(n3, 0.86), 10.9, 11.1)
        band(c.lerp(d, 0.40), n3, 10.4, 10.6)
        band(c.lerp(d, 0.62), n3, 10.1, 10.2, "f5a488")
        band(c.lerp(d, 0.80), n3, 8.4, 9.0, "f8a286")
        band(c.lerp(d, 0.93), n3, 5.3, 5.8, "f5a488")
        band(d, n3, 2, 2, "f5a488")
        self.faces.append(tuple(prev))
        u, v = basis(n3)
        self.nail(c.lerp(d, 0.578), v, -u, n3, 12.2, True)

    def coords(self):
        return (
            np.array(self.pts) * [0.001, -0.001 if self.right else 0.001, 0.001]
        ).astype("f")


def rig(root, s, skin, *, name=None):
    right = s < 0
    shape = Surface([0] * 5, right)
    faces = [tuple(reversed(f)) for f in shape.faces] if right else shape.faces
    name = name or ("右手 · 点数" if right else "左手 · 计数")
    # Vertices behind the open thumb socket do not form part of the skin.
    kept = sorted({i for f in faces for i in f})
    lut = {original: i for i, original in enumerate(kept)}
    faces = [tuple(lut[v] for v in f) for f in faces]
    data = mesh(name, shape.coords()[kept].tolist(), faces, skin)
    ob = link(name, data, parent=root)
    tint = data.color_attributes.new(
        name="掌心与指尖", type="FLOAT_COLOR", domain="POINT"
    )
    tint.data.foreach_set(
        "color", np.asarray([rgb(shape.colors[i]) for i in kept], dtype="f").ravel()
    )
    # Rest-space coordinates in millimetres follow the skin through all
    # thirty pose keys. The palm mask keeps folds off the nails and dorsum.
    location = np.asarray(shape.pts, dtype="f")[kept]
    data.attributes.new("掌纹坐标", "FLOAT_VECTOR", "POINT").data.foreach_set(
        "vector", location.ravel()
    )
    sub = ob.modifiers.new("指缝与关节平滑", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    ob.shape_key_add(name="五指张开")
    layers = []
    for j in range(5):
        bank = []
        for step in range(1, STEPS + 1):
            bends = [0] * 5
            bends[j] = step / STEPS
            state = Surface(bends, right)
            k = ob.shape_key_add(name=f"{NAMES[j]} · {step}")
            k.data.foreach_set("co", state.coords()[kept].ravel())
            bank.append(k)
        layers.append(bank)

    def pose(f, bends):
        for x, bank in zip(bends, layers):
            for i, k in enumerate(bank):
                k.value = max(0, 1 - abs(STEPS * x - i - 1))
                k.keyframe_insert(data_path="value", frame=f)

    return ob, pose
