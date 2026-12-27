"""Joint animation for the walk, the count and the fifth finger."""

import itertools
from math import atan, cos, pi, radians, sin, sqrt

import faces
from mathutils import Euler, Matrix
from mathutils import Vector as V
from studio import ball, group, key, link, mat, mesh, wire
from timeline import CUES, DURATIONS, OPEN_END, OPEN_START

TAU = 2 * pi


def ease(t, a, b):
    t = min(1, max(0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def between(t, a, b, c, d):
    return ease(t, a, b) - ease(t, c, d)


def turn(t, keys):
    total = keys[0][1]
    for (a, u), (b, v) in itertools.pairwise(keys):
        if t <= a:
            break
        total += (v - u) * ease(t, a, b)
    return total


def route(y):
    return 1.5 * sin(0.22 * y)


def heading(y):
    return -atan(0.33 * cos(y * 0.22))


def rot(z):
    return Matrix.Rotation(z, 3, "Z")


def distance_time(t, mom):
    stop = 40.1 if mom else 39.3
    # ease into a planted stop
    d = 0.45
    a = t - stop + d
    return t if a <= 0 else stop - 0.5 * d if a >= d else t - 0.5 * a * a / d


def loc(t, mom):
    y = -0.82 * distance_time(t, mom)
    x = -0.505 if mom else 0.505
    return V((route(y), y, 0)) + rot(heading(y)) @ V((x, 0, 0))


def kpose(o, f, xyz=None, angles=None, scale=None):
    if xyz is not None:
        o.location = xyz
        key(o, "location", f)
    if angles is not None:
        o.rotation_euler = angles
        key(o, "rotation_euler", f)
    if scale is not None:
        o.scale = scale
        key(o, "scale", f)


def lathe(name, rows, m, parent, n=24, flat=0.9):
    vs, fs = [], []

    def power(x):
        return abs(x) ** flat * (1 if x > 0 else -1)

    for j, row in enumerate(rows):
        z, xr, yr, *r = row
        for i in range(n):
            x = power(sin(i * TAU / n))
            y = -power(cos(i * TAU / n))
            vs.append((xr * x, yr * y + (r or [0])[0], z))
            if j:
                a = (j - 1) * n + i
                b = (j - 1) * n + (i + 1) % n
                fs.append((a, b, b + n, a + n))
    fs.extend([tuple(range(n - 1, -1, -1)), tuple(range(len(vs) - n, len(vs)))])
    return link(name, mesh(name, vs, fs, m), parent=parent)


def look(obj, direction):
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")


def limb(name, r1, r2, m, par, sleeve=False, puffy=False):
    ob = group(name, parent=par)
    rows = [(-0.10, r1 * 0.6), (-0.04, r1 * 0.93), (0.05, r1), (0.30, r1 * 1.04)]
    if puffy:
        rows += [
            (0.45, r1 * 1.01),
            (0.48, r1 * 0.96),
            (0.52, r1 * 1.02),
            (0.66, r1 * 1.03),
        ]
    rows += [(0.80, r2 * 1.08), (0.95, r2 * 1.05), (1.0, r2), (1.023, r2 * 0.82)]
    lathe(name + " · textile", [(z, r, r) for z, r in rows], m, ob, 16, 1)
    if sleeve:
        lathe(
            name + " cuff",
            [
                (0.861, r2 * 1.08, r2 * 1.08),
                (0.895, r2 * 1.12, r2 * 1.12),
                (1.02, r2 * 1.05, r2 * 1.05),
                (1.04, r2 * 0.84, r2 * 0.84),
            ],
            m,
            ob,
            16,
            1,
        )
    return ob


def span(obj, f, a, b):
    delta = b - a
    kpose(obj, f, a, scale=(1, 1, delta.length))
    look(obj, delta)
    key(obj, "rotation_quaternion", f)


def joint(a, b, length, pole):
    v = b - a
    q = v.normalized()
    perp = pole - q * pole.dot(q)
    return (a + b) * 0.5 + perp.normalized() * sqrt(
        max(0.00035, length**2 - v.length_squared / 4)
    )


# Local dimensions from the palm centre. The left palm faces the lens.
_DIGITS = (
    (0.047, -0.016, 0.096, 1.08),
    (0.047, 0.042, 0.112, 0.23),
    (0.015, 0.054, 0.121, 0.054),
    (-0.018, 0.050, 0.110, -0.115),
    (-0.049, 0.036, 0.093, -0.32),
)
_HEEL = 0.061


def _pad(j, side, fraction):
    """Point on an extended finger, in wrist space."""
    x, z, length, spread = _DIGITS[j]
    axis = Euler((0.045, side * spread, 0)).to_matrix()
    return V((side * x, 0, _HEEL + z)) + axis @ V((0, -0.004, length * fraction))


def jointed_hand(root, s, skin, detailed=False):
    palm = group("Counting palm" if s == 1 else "Pointing palm", parent=root)
    if detailed:
        # One uninterrupted contour from the narrow wrist to the four knuckles.
        lathe(
            "手掌",
            [
                (-0.078, 0.024, 0.014, 0.001),
                (-0.072, 0.039, 0.021, 0.001),
                (-0.060, 0.045, 0.024),
                (-0.049, 0.049, 0.026),
                (-0.034, 0.057, 0.030),
                (-0.015, 0.064, 0.032),
                (0.008, 0.065, 0.030),
                (0.029, 0.067, 0.027),
                (0.041, 0.067, 0.023),
                (0.049, 0.063, 0.020),
                (0.055, 0.052, 0.016),
                (0.062, 0.030, 0.009),
            ],
            skin,
            palm,
            36,
            0.77,
        )
    else:
        ball("Palm", (0, 0, 0), (0.072, 0.037, 0.074), skin, palm)
        ball("Heel of palm", (0, 0.002, -0.046), (0.047, 0.035, 0.055), skin, palm)
    digit = []
    for j, (x, z, sz, ang) in enumerate(_DIGITS):
        thumb = j == 0
        base = group(
            ("Thumb", "Index", "Middle", "Ring", "Little")[j],
            (s * x, -0.014 if thumb else 0, z),
            palm,
        )
        bend = group("Knuckle", (0, 0, sz * 0.52), base)
        width = 0.020 if thumb else 0.0155 if j < 4 else 0.014
        for o, k in [(base, 0.52), (bend, 0.48)]:
            L = sz * k
            # Rounded continuous caps keep the close-up clear at the joints.
            r0 = width * (1.0 if o == base else 0.955)
            r1 = width * (0.965 if o == base else 0.93)
            if detailed:
                r0 = width * (1.18 if o == base else 0.965)
                r1 = width * (0.975 if o == base else 0.79)
            profile = [
                (-r0 * sin(a), r0 * cos(a), r0 * cos(a))
                for a in (1.48, 1.17, 0.78, 0.4, 0)
            ]
            if detailed:
                curve = (
                    ((0.29, 1.12), (0.67, 0.99), (0.84, 1.005))
                    if o == base
                    else ((0.21, 0.945), (0.49, 0.86), (0.67, 0.87), (0.86, 0.85))
                )
                profile += [(L * t, width * r, width * r * 0.98) for t, r in curve]
            else:
                profile += [(L * 0.35, width, width)]
            profile += [
                (L + r1 * sin(a), r1 * cos(a), r1 * cos(a))
                for a in (0, 0.4, 0.78, 1.17, 1.48)
            ]
            lathe("Finger", profile, skin, o, 16, 1)
        digit.append((base, bend, ang))

    def fingers(f, amounts):
        for j, (base, bend, ang) in enumerate(digit):
            up = amounts[j]
            if j == 0:
                # Fan the thumb out from a tucked position across the palm.
                base.rotation_euler = (0.86 - 0.74 * up, s * (-1.13 + 2.21 * up), 0)
                bend.rotation_euler = (-0.53 + 0.56 * up, s * (-0.54 + 0.57 * up), 0)
            else:
                base.rotation_euler = (
                    1.58 * (1 - up) + 0.045,
                    ang * s * (0.22 + 0.78 * up),
                    0,
                )
                bend.rotation_euler.x = 1.46 * (1 - up) + 0.085
            key(base, "rotation_euler", f)
            key(bend, "rotation_euler", f)

    return palm, fingers


def footwear(foot, s, mom):
    beige = mat("Wheat suede", "dfb783")
    lining = mat("Shearling", "ffebcb")
    shoe = mat("Milk", "fff0db")
    blue = mat("Laces", "467197")
    outsole = mat("Boot sole", "a8744a") if mom else mat("Sole", "233450")
    k = 1 if mom else 0.86
    base = group("Shoe", parent=foot)
    base.scale = (k, k, k)
    lathe(
        "Sole",
        [
            (0.008, 0.082, 0.162, -0.048),
            (0.014, 0.091, 0.166, -0.048),
            (0.033, 0.091, 0.166, -0.048),
            (0.039, 0.087, 0.162, -0.048),
        ],
        outsole,
        base,
        24,
        0.72,
    )
    lathe(
        "Upper",
        [
            (0.029, 0.087, 0.165, -0.048),
            (0.043, 0.091, 0.167, -0.048),
            (0.078, 0.089, 0.160, -0.047),
            (0.105, 0.081, 0.133, -0.034),
            (0.145, 0.073, 0.091, 0.005),
            (0.16, 0.061, 0.07, 0.008),
        ],
        beige if mom else shoe,
        base,
        24,
        0.79,
    )
    if mom:
        lathe(
            "Snow boot",
            [
                (0.075, 0.08, 0.09),
                (0.175, 0.081, 0.093),
                (0.231, 0.09, 0.1),
                (0.251, 0.091, 0.104),
            ],
            beige,
            base,
        )
        lathe(
            "Wool cuff",
            [
                (0.23, 0.09, 0.102),
                (0.241, 0.099, 0.109),
                (0.26, 0.099, 0.109),
                (0.271, 0.09, 0.102),
                (0.273, 0.074, 0.085),
            ],
            lining,
            base,
        )
        wire(
            "Boot seam",
            [
                (s * 0.079, -0.01, 0.075),
                (s * 0.082, -0.012, 0.142),
                (s * 0.092, -0.015, 0.244),
            ],
            0.0036,
            lining,
            base,
        )
    else:
        for j in (-1, 1):
            for v in (-0.037, 0.012):
                wire(
                    "Blue stripes",
                    [
                        (j * 0.088, v - 0.04, 0.047),
                        (j * 0.087, v - 0.021, 0.072),
                        (j * 0.079, v, 0.108),
                    ],
                    0.011,
                    blue,
                    base,
                )
        for i in range(3):
            wire(
                "Laces",
                [
                    (-0.051, -0.135 + i * 0.026, 0.101 + i * 0.012),
                    (0, -0.141 + i * 0.026, 0.122 + i * 0.012),
                    (0.051, -0.135 + i * 0.026, 0.101 + i * 0.012),
                ],
                0.006,
                shoe,
                base,
            )


def costume(p, mom, coat, trim, skin):
    ink = mat("Charcoal black", "222034")
    metal = mat("Warm metal", "dbaf6c")
    wool = mat("Honey shearling", "b6723f")
    inside = mat("Ice fleece", "8eb8e3")
    # Local coordinates in this block use the mother's scale, waist at 0.
    jacket = group("Parka", parent=p)
    if not mom:
        jacket.scale = (0.86, 0.86, 0.82)
    rows = [
        (-0.24, 0.232, 0.173),
        (-0.23, 0.253, 0.187),
        (-0.19, 0.252, 0.192),
        (-0.02, 0.229, 0.176),
        (0.048, 0.219, 0.17),
        (0.14, 0.231, 0.18),
        (0.265, 0.252, 0.187),
        (0.316, 0.239, 0.17),
        (0.35, 0.206, 0.139),
        (0.365, 0.137, 0.12),
    ]
    if not mom:
        rows = [
            (-0.249, 0.243, 0.194),
            (-0.23, 0.258, 0.2),
            (-0.119, 0.257, 0.199),
            (-0.105, 0.251, 0.191),
            (-0.092, 0.26, 0.199),
            (0.09, 0.253, 0.195),
            (0.177, 0.257, 0.196),
            (0.19, 0.251, 0.19),
            (0.20, 0.254, 0.196),
            (0.305, 0.241, 0.18),
            (0.35, 0.215, 0.166),
            (0.368, 0.14, 0.148),
        ]
    lathe("Windproof shell", rows, coat, jacket)
    lathe(
        "Collar",
        [
            (0.29, 0.192, 0.13),
            (0.32, 0.205, 0.161),
            (0.39, 0.191, 0.145),
            (0.46, 0.167, 0.125),
            (0.47, 0.122, 0.096),
        ],
        ink if mom else inside,
        jacket,
    )
    ball("Folded hood", (0, 0.09, 0.348), (0.278, 0.18, 0.13), coat, jacket)
    for s in (-1, 1):
        wire(
            "Lapel",
            [
                (s * 0.039, -0.182, 0.231, 0.55),
                (s * 0.136, -0.149, 0.33, 1),
                (s * 0.215, -0.051, 0.401, 1.15),
                (s * 0.166, 0.134, 0.391, 0.87),
            ],
            0.062,
            coat,
            jacket,
        )
        wire(
            "Fleece",
            [
                (s * 0.034, -0.158, 0.254, 0.38),
                (s * 0.114, -0.148, 0.355, 0.89),
                (s * 0.176, -0.073, 0.438, 1),
                (s * 0.148, 0.092, 0.431, 0.87),
            ],
            0.05,
            wool if mom else trim,
            jacket,
        )
        ball("Snap", (s * 0.148, -0.193, 0.317), (0.013, 0.008, 0.013), metal, jacket)
        # Welt and flap pockets
        offset = 0.019 if not mom else 0
        wire(
            "Slanted hand warmer",
            [
                (s * 0.192, -0.125 - offset, -0.013),
                (s * 0.157, -0.154 - offset, -0.082),
                (s * 0.124, -0.175 - offset, -0.145),
            ],
            0.013,
            trim,
            jacket,
        )
        wire(
            "Pocket flap",
            [
                (s * 0.077, -0.175 - offset, -0.021),
                (s * 0.128, -0.16 - offset, -0.021),
                (s * 0.192, -0.114 - offset, -0.019),
            ],
            0.024,
            coat,
            jacket,
        )
    wire(
        "Storm zip",
        [(0, -r - 0.004, z) for z, x, r in rows if z <= 0.264],
        0.008,
        trim,
        jacket,
    )
    if mom:
        for z, y in [(-0.159, -0.194), (0.046, -0.175), (0.209, -0.188)]:
            ball("Black tab", (0.018, y, z), (0.012, 0.006, 0.025), ink, jacket)
        wire(
            "Waist seam",
            [
                (
                    0.23 * sin(i * pi / 10),
                    -0.178 * cos(i * pi / 10),
                    0.026 + 0.002 * cos(i * 2),
                )
                for i in range(20)
            ],
            0.006,
            trim,
            jacket,
            True,
        )
    else:
        wire(
            "Zip pocket",
            [(0.11, -0.184, 0.061), (0.11, -0.185, 0.192)],
            0.011,
            ink,
            jacket,
        )
        ball("Zipper", (0.11, -0.195, 0.17), (0.008, 0.006, 0.019), metal, jacket)
        ball("Puppy", (0.105, -0.181, 0.243), (0.021, 0.012, 0.028), wool, jacket)
        for s in (-1, 1):
            ball(
                "Puppy ear",
                (0.105 + s * 0.021, -0.185, 0.245),
                (0.009, 0.006, 0.014),
                wool,
                jacket,
            )
        ball(
            "Snout",
            (0.105, -0.191, 0.234),
            (0.011, 0.005, 0.013),
            mat("Milk", "fff0db"),
            jacket,
        )


def make(mom):
    root = group("MOTHER · walking" if mom else "SON · walking")
    torso = group("Body", parent=root)
    head = group("Head", parent=root)
    face = faces.build(head, mom)
    skin = mat("Skin", "f1b18b") if mom else mat("Tan", "eaa37b")
    coat = mat("Snow white", "fffaf1") if mom else mat("Midnight navy", "263764")
    trim = mat("Oyster", "d8d0c8") if mom else mat("Blue trim", "52688c")
    pants = mat("Black denim", "262638") if mom else mat("Joggers", "384059")
    costume(torso, mom, coat, trim, skin)
    ball("Neck", (0, 0, 0.353 if mom else 0.299), (0.105, 0.10, 0.133), skin, torso)
    legs = []
    arms = []
    for s in (-1, 1):
        a = (
            limb("Thigh", 0.091, 0.079, pants, root)
            if mom
            else limb("Thigh", 0.095, 0.081, pants, root)
        )
        b = (
            limb("Shin", 0.077, 0.059, pants, root)
            if mom
            else limb("Shin", 0.081, 0.062, pants, root)
        )
        knee = ball("Knee", (0, 0, 0), (0.08, 0.079, 0.08), pants, root)
        foot = group("Foot", parent=root)
        footwear(foot, s, mom)
        legs.append((s, a, b, knee, foot))
        r = 0.092 if mom else 0.081
        cap = ball("Shoulder", (0, 0, 0), (r, r, r), coat, root)
        arm = limb("Sleeve", r, r * 0.916, coat, root, puffy=not mom)
        elbow = ball("Elbow", (0, 0, 0), (r * 0.94, r * 0.94, r * 0.94), coat, root)
        fore = limb("Forearm", r * 0.91, r * 0.76, coat, root, True, not mom)
        hand, gesture = jointed_hand(root, s, skin) if not mom else (None, None)
        arms.append((s, cap, arm, elbow, fore, hand, gesture))
    pace = 1.55 if mom else 1.78
    end = 40.1 if mom else 39.3

    def pose(f, t):
        u = distance_time(t, mom)
        rt = loc(t, mom)
        ang = heading(-0.82 * u)
        inv = rot(-ang)
        kpose(root, f, rt, (0, 0, ang))
        phase = pi * (u * pace + (0.2 if mom else 0.73))
        walk = 1 - ease(t, end - 0.47, end)
        drop = 0.017 * walk * cos(phase * 2)
        tilt = sin(phase) * walk
        sway = 0.019 * tilt
        waist = (0.923 if mom else 0.652) - drop
        breathe = 0.004 * sin(3.55 * t)
        lean = (
            between(t, 7.6, 9.4, 11, 12.2) + between(t, 32, 33.4, 39, 40) if mom else 0
        )
        shift = V((sway + lean * 0.055, 0, waist + breathe))
        curl = 0.051 * tilt
        kpose(torso, f, shift, (0.013, -lean * 0.15 + 0.019 * tilt, curl + 0.13 * lean))
        for s, a, b, knee, foot in legs:
            # One planted foot per half cycle. Interpolate only during swing.
            tau = u * pace + (0.2 if mom else 0.73) + (1 if s > 0 else 0)
            step = tau % 2
            height = 0
            roll = 0

            def sole(dt, s=s):
                v = t + dt / pace
                return inv @ (
                    loc(v, mom)
                    + rot(heading(-0.82 * distance_time(v, mom)))
                    @ V((s * (0.115 if mom else 0.105), 0, 0))
                    - rt
                )

            if step <= 1.09:
                ankle = sole(0.54 - step)
            else:
                h = (step - 1.09) / 0.91
                ankle = sole(0.54 - step).lerp(sole(2.54 - step), ease(h, 0, 1))
                height = (0.086 if mom else 0.075) * sin(pi * h)
                roll = -0.30 * sin(2 * pi * h) * sin(pi * h)
            rest = V((s * (0.115 if mom else 0.105), s * 0.05, 0))
            ankle = rest.lerp(ankle, walk)
            ankle.z = height * walk
            kpose(foot, f, ankle, (roll * walk, 0, 0.095 * s))
            hip = V(
                (
                    s * (0.105 if mom else 0.096) + sway * 0.76,
                    0,
                    waist - (0.112 if mom else 0.076),
                )
            )
            heel = ankle + V((0, 0, 0.139 if mom else 0.113))
            kneep = joint(hip, heel, 0.35 if mom else 0.253, V((0.03 * s, -1, 0)))
            span(a, f, hip, kneep)
            span(b, f, kneep, heel)
            kpose(knee, f, kneep)
        lift = between(t, 11.68, 12.67, 24.21, 25.10)
        again = ease(t, 39.31, 40.05)
        cues = (13.0, 16.0, 19.0, 21.45)
        # A short lead-in puts each extended finger on the named beat.
        count = [ease(t, q - 0.26, q) for q in cues]
        fifth = ease(t, OPEN_START, OPEN_END)
        tap = sum(between(t, q - 0.24, q + 0.02, q + 0.14, q + 0.43) for q in cues)
        raised = V(
            (
                0.105 + 0.226 * again + 0.008 * sin(t * 4),
                -0.311 + 0.045 * again,
                0.716 + 0.196 * again - drop + 0.008 * tap,
            )
        )
        show_angles = (0.10, -0.04 + 0.11 * again, -0.045)
        for s, cap, arm, elbow, fore, hand, gesture in arms:
            w = 1 if mom else 0.86
            shoulder = shift + V(
                (s * 0.219 * w, s * 0.22 * curl * w, 0.26 if mom else 0.215)
            )
            shoulder.x -= 0.037 * lean
            wrist = shift + V((s * 0.186 * w, -0.137 * w, -0.044 * w))
            pole = V((s, 0.44, -0.86))
            if not mom:
                is_count = s == 1
                amount = lift + again if is_count else lift
                if is_count:
                    target = raised
                    angles = show_angles
                    gesture(f, [amount * fifth, *(amount * v for v in count)])
                else:
                    # Slide to the next knuckle beneath the fingers, then
                    # tap precisely once on its middle pad with the index.
                    address = _pad(1, 1, 0.65)
                    for j in range(2, 5):
                        q = cues[j - 1]
                        address = address.lerp(
                            _pad(j, 1, 0.65), ease(t, q - 0.86, q - 0.26)
                        )
                    contact = raised + Euler(show_angles).to_matrix() @ address
                    contact += V(
                        (
                            -0.120 * (1 - tap),
                            -0.030 - 0.033 * (1 - tap),
                            -0.028 * (1 - tap),
                        )
                    )
                    angles = (-0.20, 1.075 + 0.15 * tap, 0.12)
                    target = contact - Euler(angles).to_matrix() @ _pad(1, -1, 1.0)
                    gesture(f, [0, amount, 0, 0, 0])
                wrist = wrist.lerp(target, amount)
                pole = pole.lerp(V((s * 0.52, 0.34, -1)), amount)
                size = 0.001 + 0.999 * ease(amount, 0.08, 0.53)
                palm = wrist + Euler(angles).to_matrix() @ V((0, 0, _HEEL * size))
                kpose(hand, f, palm, angles, (size,) * 3)
            el = joint(shoulder, wrist, 0.27 if mom else 0.232, pole)
            kpose(cap, f, shoulder)
            kpose(elbow, f, el)
            span(arm, f, shoulder, el)
            span(fore, f, el, wrist)
        expression(f, t, head, face, mom, shift, tilt, lean)

    return pose


def expression(f, t, head, face, mom, shift, tilt, lean):
    """Dialogue beats keyed to the same cue timings used for audio editing."""
    if mom:
        from performance import mother

        yaw, pitch, smile, brow, x, z, blinks = mother(t)
    else:
        glance = (
            between(t, 1.78, 2.43, 4.85, 5.4)
            + between(t, 8.4, 9.2, 11.5, 12.1)
            + between(t, 23.1, 23.9, 29.9, 30.5)
            + between(t, 34, 34.8, 39.4, 39.88)
            # After counting to five, hold her gaze through the title cut.
            + ease(t, 42.14, 42.64)
        )
        palm = between(t, 12, 12.86, 22.94, 23.57) + between(
            t, 39.32, 39.94, 42.13, 42.44
        )
        yaw = -32 * glance + 6 * palm
        pitch = -13 * glance + 17 * palm + 4 * between(t, 27.3, 27.8, 28, 28.5)
        smile = -0.13 - 0.26 * between(t, 17, 22, 30, 32) - 0.25 * ease(t, 37.5, 39.5)
        smile += 0.38 * between(t, 2.32, 2.98, 3.37, 4.12)
        brow = (
            0.87 * between(t, 1.9, 2.5, 4.3, 5)
            - 0.58 * between(t, 18, 24, 29.7, 31)
            + ease(t, 36.4, 38.3)
            - 0.96 * ease(t, 42.32, 42.76)
        )
        # On "今天…又" he checks that she is still listening. Then look
        # up, wait for a reply, and deliver the verdict with a straight face.
        gotcha = between(t, 21.51, 21.97, 22.50, 22.95)
        wait = between(t, 25.22, 25.69, 26.02, 26.65)
        smile += 0.63 * gotcha + 0.49 * wait
        brow += 0.76 * gotcha + 1.31 * wait
        pitch -= 3.5 * wait
        x = -0.97 * glance + 0.19 * palm
        x -= 0.85 * gotcha
        z = 0.9 * glance - palm + 0.95 * gotcha
        blinks = [
            1.3,
            5.1,
            8.1,
            11.9,
            15.9,
            18.95,
            21.4,
            24.25,
            27.82,
            31.9,
            35.8,
            39.12,
            40.85,
        ]
    blink = max(0, 1 - min(abs(t - b) for b in blinks) / 0.11) ** 0.55
    offset = V((0.048 * lean, -0.022 - 0.042 * lean, 0.688 if mom else 0.538))
    bank = 0.019 * tilt - 0.07 * lean
    if mom:
        bank += radians(
            -3.0 * between(t, 8.7, 9.2, 10.52, 11.65)
            - 3.0 * between(t, 31.1, 31.9, 33.34, 34.53)
        )
    rotation = (radians(pitch), bank, radians(yaw))
    if head is not None:
        kpose(head, f, shift + offset, rotation)
    talk = 0.43 * between(t, 3.12, 3.69, 5.04, 5.55) if mom else 0
    for i, (start, end, who, words) in enumerate(CUES):
        if (who == "mom") != mom or not start <= t < end:
            continue
        duration = DURATIONS[i]
        elapsed = t - start - 0.06
        n = len(words.rstrip("，。？…")) if i != 6 else 6
        # Subtle variation in jaw opening and spacing, with a softer last line.
        phase = n * elapsed / duration
        phase += 0.075 * sin(phase * 3.3)
        amp = 0.72 + 0.13 * sin(2.2 * phase + i)
        if mom and i >= 10:
            amp *= 0.71
        pulse = 0.57 - 0.43 * cos(phase * TAU)
        talk = amp * pulse * between(elapsed, 0, 0.08, duration - 0.09, duration)
    face(f, t, blink, talk, smile, brow, x, z)
    return rotation
