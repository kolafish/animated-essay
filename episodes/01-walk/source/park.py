"""冬天的奥森 · a hand-built grove along the running track. Distances in metres."""

from math import atan, cos, pi, sin
from random import Random

import bpy
import meadow
from mathutils import Vector
from studio import mat

TAU = pi * 2
Z = Vector((0, 0, 1))
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))


def track(y):
    return 1.5 * sin(0.22 * y)


class Park:
    def __init__(self):
        self.rng = Random(621)
        self.u = self.rng.uniform
        self.pick = self.rng.choice
        self.collection = bpy.data.collections.new("奥森 · Winter park")
        bpy.context.scene.collection.children.link(self.collection)
        self.verts, self.faces, self.tags, self.normals = [], [], [], []

    def face(self, pts, color, soft=False):
        n = len(self.verts)
        self.verts.extend(tuple(v) for v in pts)
        self.faces.append(tuple(range(n, n + len(pts))))
        self.tags.append(color)
        self.normals.append(soft)

    def finish(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        indices = {}
        for color in dict.fromkeys(self.tags):
            indices[color] = len(indices)
            me.materials.append(mat("Park " + color, color))
        me.polygons.foreach_set("material_index", [indices[k] for k in self.tags])
        me.polygons.foreach_set("use_smooth", self.normals)
        me.update()
        obj = bpy.data.objects.new(name, me)
        self.collection.objects.link(obj)
        self.verts, self.faces, self.tags, self.normals = [], [], [], []
        return obj

    def pipe(self, path, radii, color, n=6, cap=False, smooth=True):
        """Join rings, so the branches curve cleanly with few vertices."""
        path = list(map(Vector, path))
        t = (path[1] - path[0]).normalized()
        a = X if abs(t.x) < 0.9 else Y
        first = len(self.verts)
        for i, point in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
            b = t.cross(a).normalized()
            a = b.cross(t)
            start = len(self.verts)
            for j in range(n):
                angle = TAU * j / n
                self.verts.append(
                    tuple(point + (a * cos(angle) + b * sin(angle)) * radii[i])
                )
            if not i:
                continue
            for j in range(n):
                x, y = start + j, start + (j + 1) % n
                self.faces.append((x - n, y - n, y, x))
                self.tags.append(color[i - 1] if isinstance(color, list) else color)
                self.normals.append(smooth)
        if cap:
            self.faces.extend(
                [
                    tuple(range(first + n - 1, first - 1, -1)),
                    tuple(range(start, start + n)),
                ]
            )
            self.tags.extend([color, color])
            self.normals.extend([False, False])

    def rod(self, a, b, r, c, n=6, cap=True):
        self.pipe([a, b], [r, r], c, n, cap)

    def box(self, center, dims, c, angle=0):
        x = Vector((cos(angle), sin(angle), 0)) * dims[0] / 2
        y = Vector((-sin(angle), cos(angle), 0)) * dims[1] / 2
        z = Z * dims[2] / 2
        pts = [
            Vector(center) + x * i + y * j + z * k
            for k in (-1, 1)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        for ids in (
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ):
            self.face([pts[i] for i in ids], c)

    def path(self):
        self.face(
            [
                (-90, -110, -0.018),
                (90, -110, -0.018),
                (90, 90, -0.018),
                (-90, 90, -0.018),
            ],
            "D8B17B",
        )
        # The five ribbons share boundaries, avoiding z-fighting in long views.
        prev = None
        for i in range(-160, 101):
            y = i * 0.5
            coords = [
                (-2.66, -0.005),
                (-2.54, 0.008),
                (-1.72, 0),
                (-1.66, 0),
                (1.66, 0),
                (1.72, 0),
                (2.54, 0.008),
                (2.66, -0.005),
            ]
            row = [(track(y) + x, y, z) for x, z in coords]
            if prev:
                colors = [
                    "C8AC90",
                    "CDB89F",
                    "FFF1CB",
                    "BF5744",
                    "FFF1CB",
                    "CDB89F",
                    "C8AC90",
                ]
                for k, color in enumerate(colors):
                    self.face([prev[k], prev[k + 1], row[k + 1], row[k]], color)
            prev = row
        for s in [-1, 1]:
            # Continuous shallow mounds hide the far horizon.
            for i in range(38):
                y = self.u(-66, 36)
                w = self.u(2.5, 9)
                self.mound(
                    (s * self.u(14, 28), y, -0.9),
                    (w, w * 1.6, self.u(1.6, 3.2)),
                    self.pick(["A6A990", "D7B886", "C5B382"]),
                )
        self.track = self.finish("赭红跑道 · Track and verges")

    def mound(self, p, size, c):
        # Slightly irregular heaped shapes for bushes, leaf litter and far ground.
        a, b, h = size
        p = Vector(p)
        n = 7
        ang = self.u(0, TAU)
        bottom, top = [], []
        for i in range(n):
            ang += TAU / n
            fac = self.u(0.84, 1.12)
            bottom.append(
                p + Vector((a * fac * cos(ang), b * fac * sin(ang), -0.08 * h))
            )
            top.append(
                p
                + Vector(
                    (
                        a * 0.74 * cos(ang + 0.28),
                        b * 0.74 * sin(ang + 0.28),
                        self.u(0.50, 0.83) * h,
                    )
                )
            )
        for i in range(n):
            self.face([bottom[i - 1], bottom[i], top[i], top[i - 1]], c)
            self.face([top[i - 1], top[i], p + Z * h], c)

    def branch(self, p, a, size, slope, r, depth, bark):
        u = self.u
        points = [p]
        for i in range(3):
            angle = a + u(-0.30, 0.30)
            up = slope + i * 0.14 + u(-0.16, 0.16)
            points.append(
                points[-1]
                + Vector((cos(angle) * cos(up), sin(angle) * cos(up), sin(up)))
                * size
                / 3
            )
        self.pipe(
            points,
            [r, r * 0.82, r * 0.62, r * 0.36 if depth else 0.003],
            bark,
            5 if r > 0.055 else 3,
        )
        if depth:
            side = self.pick([-1, 1])
            self.branch(
                points[-1],
                a + side * u(0.3, 0.8),
                size * u(0.56, 0.87),
                u(0.46, 1.4),
                r * 0.43,
                depth - 1,
                bark,
            )
            self.branch(
                points[self.pick([1, 2])],
                a - side * u(0.7, 1.8),
                size * u(0.42, 0.8),
                u(0.2, 1.24),
                r * 0.44,
                depth - 1,
                bark,
            )

    def tree(self, x, y, height, r, detail, perch=False):
        u = self.u
        bark = self.pick(
            [
                ["B29B86", "A29589", "A09C92"],
                ["8A6C5C", "97785E", "7B6660"],
                ["715043", "654637", "7F5941", "69483D"],
            ][detail]
        )
        base = Vector((x, y, -0.06))
        p = base.copy()
        points = []
        angles = u(0, TAU)
        for i, t in enumerate((0, 0.06, 0.15, 0.30, 0.44, 0.62, 0.81, 1)):
            if i:
                angles += u(-1.15, 1.15)
                p += (
                    Vector((cos(angles), sin(angles), 0)) * height * t * u(0.016, 0.095)
                )
            if perch and t <= 0.30:
                p = base.copy()
            points.append(Vector((p.x, p.y, base.z + height * t)))
        colors = [bark] * 7
        if detail == 2 or (detail and u(0, 1) < 0.47):
            colors[:2] = ["E4D3BA", "E4D3BA"]
        self.pipe(
            points,
            [r * s for s in (1.4, 1.06, 1, 0.89, 0.66, 0.49, 0.26, 0.012)],
            colors,
            [4, 6, 9][detail],
        )
        for i in range([4, 6, 8][detail]):
            ix = min(6, 3 + i // 2)
            angle = angles + i * 2.4 + u(-0.35, 0.35)
            length = height * u(0.23, 0.43) * (1.16 - i * 0.047)
            start = points[ix].lerp(points[ix + 1], u(0.0, 0.7))
            self.branch(
                start,
                angle,
                length,
                u(0.35, 1.07),
                r * (0.50 - 0.042 * i),
                max(0, detail - (i >= 6)),
                bark,
            )
        if detail == 2:
            # Roots visible just above the grass.
            for j in range(4):
                d = Vector((cos(j * 1.57 + angles), sin(j * 1.57 + angles), 0))
                self.pipe(
                    [
                        base + d * r * 0.55 + Z * 0.33,
                        base + d * r * 1.48 + Z * 0.09,
                        base + d * r * 2.8,
                    ],
                    [0.48 * r, 0.36 * r, 0.04],
                    "C4AD91",
                    5,
                )
            if perch:
                import perch as closeup

                self.finish("行道树 · 西岸南段")
                self.pipe(
                    [
                        (x, y, 2.02),
                        (x + 0.33, y, 2.32),
                        (-1.55, y, 2.49),
                        (-1.1, y, 2.495),
                        (-0.74, y, 2.505),
                        (-0.43, y, 2.64),
                        (-0.21, y, 2.67),
                    ],
                    [0.14, 0.104, 0.07, 0.055, 0.043, 0.023, 0.005],
                    bark,
                    8,
                )
                self.branch(Vector((-0.74, y, 2.51)), -0.9, 0.50, 0.15, 0.026, 0, bark)
                self.branch(Vector((-1.69, y, 2.45)), 1, 0.70, 0.45, 0.035, 1, bark)

                closeup.build(self.collection, self.finish("冬日栖枝 · 远景"), y)

    def woods(self):
        for s in (-1, 1):
            for row, distance, spacing in [(0, 16, 2.8), (1, 8.6, 3.65)]:
                for j in range(int(95 / spacing)):
                    y = -62 + j * spacing + self.u(-1, 1)
                    x = s * (distance + self.u(-1.7, 2.0))
                    self.tree(x, y, self.u(5.1, 11.3), self.u(0.105, 0.24), row)
            self.finish("远林 · West" if s < 0 else "远林 · East")
            ys = (
                [-54, -46, -39, -32.8, -24.9, -17.3, -10, -2.8, 4.2, 11, 18, 26, 34]
                if s < 0
                else [-52, -44, -37, -30, -21, -14, -7, 0, 7, 15, 22, 30]
            )
            for y in ys:
                perch = y == -24.9
                hero = s > 0 and y in [-7, -30, 7]
                x = track(y) + s * (
                    3.31 if perch else 3.68 if hero else self.u(3.36, 5.28)
                )
                self.tree(
                    x,
                    y,
                    self.u(7.45, 9.15),
                    0.355 if hero else self.u(0.18, 0.276),
                    2 if -41 < y < 12 else 1,
                    perch,
                )
                if hero:
                    self.curb(x, y)
            self.finish("行道树 · West" if s < 0 else "行道树 · East")

    def overhang(self):
        # Bare boughs overhead. Only their soft diagonal shadows enter the
        # composition. Match the low sun direction in film.lighting.
        for i, y in enumerate((-36, -31, -26, -19, -12, -6, -2, 5)):
            x = track(y)

            def branch(a, b, c, radius, x=x, y=y):
                points = [
                    (x + u - 0.81 * h, y + v - 0.75 * h, h) for u, v, h in (a, b, c)
                ]
                self.pipe(
                    points, [radius, 0.78 * radius, 0.28 * radius], "534345", cap=True
                )

            shift = 0.35 * sin(2 * i)
            branch((-3, -1.8, 3.8), (-0.8, -0.6, 4.4), (2.3, 1.7 + shift, 5), 0.14)
            branch((-0.8, -0.6, 4.4), (0.1, 0.7, 4.7), (0.55, 1.95 + shift, 5), 0.088)
            branch((0.65, 0.5, 4.6), (1.4, 0.43, 5), (2.3, 0.73, 5.5), 0.064)
        boughs = self.finish("冬树 · 斜影")
        boughs.visible_camera = False

    def horizon(self):
        # The last bend disappears behind a low ridge of cool hazy hills.
        # Keep it well clear of the visible parallax layers in both directions.
        for i in range(2):
            previous = None
            for j in range(201):
                a = TAU * j / 200
                p = Vector(((32 + 15 * i) * cos(a), (54 + 18 * i) * sin(a) - 16, -0.6))
                height = (
                    3.9
                    + 3.2 * i
                    + 1.18 * sin(9 * a + i * 2)
                    + 0.6 * sin(17 * a - i)
                    + self.u(-0.28, 0.28)
                )
                q = p + Z * height
                if previous:
                    self.face([previous[0], previous[1], q, p], ["A9BDC0", "BCD3DB"][i])
                previous = p, q
        for s in (-1, 1):
            for j in range(24):
                x = self.u(-20, 20)
                self.mound(
                    (x, s * self.u(39, 47) - 16, -0.12),
                    (self.u(2.6, 5.4), 5, self.u(1.7, 3.85)),
                    self.pick(["A1A989", "C4B58F", "BEB89D", "B3AD88"]),
                )
        self.finish("西山 · Distant ridges")

    def curb(self, x, y):
        for layer, n in enumerate((13, 13, 13)):
            for i in range(n):
                a = TAU * (i + layer * 0.5) / n
                self.box(
                    (x + 0.86 * cos(a), y + 0.86 * sin(a), 0.056 + 0.115 * layer),
                    (0.21, 0.397, 0.112),
                    self.pick(["C39B71", "CDA87C", "DCB88E", "D9B28C"]),
                    a,
                )
        self.pipe([(x, y, 0), (x, y, 0.234)], [0.81, 0.81], "987351", 14, True)

    def verge(self):
        u, pick = self.u, self.pick
        for s in (-1, 1):
            for j in range(32):
                y = u(-56, 23)
                x = track(y) + s * u(5, 11)
                h = u(0.53, 1.7)
                for k in range(4):
                    self.mound(
                        (x + u(-0.68, 0.68), y + u(-1.7, 1.7), -0.024),
                        (u(0.68, 1.78), u(0.72, 1.78), h * u(0.6, 1.15)),
                        pick(
                            ["738055", "91925B", "59705A", "6B7D55", "88905B", "5B7660"]
                        ),
                    )
            for j in range(28):
                y = u(-45, 15)
                x = track(y) + s * u(3.68, 5.6)
                self.mound(
                    (x, y, -0.04),
                    (0.9, 1.25, u(0.12, 0.52)),
                    pick(["B79250", "CBA45C", "CE914C", "CFAB62"]),
                )
        shrubs = self.finish("松绿 · Shrubbery")
        leaf = [
            "B56C31",
            "DA9440",
            "EABE5E",
            "AC6A3F",
            "F9D08B",
            "A97844",
            "BF7831",
            "E6AA4D",
        ]
        for i in range(3100):
            y = u(-42, 11)
            x = track(y) + pick([-1, 1]) * u(2.72, 6.2)
            z = -0.014
            if i < 500:
                x = track(y) + pick([-1, 1]) * u(1.21, 2.44)
                z = 0.011
            elif i < 556:
                x = track(y) + u(-1.6, 1.6)
                z = 0.004
            p = Vector((x, y, z))
            a = u(0, TAU)
            d = Vector((cos(a), sin(a), 0.06)) * u(0.031, 0.083)
            side = Vector((-d.y, d.x, 0)) * 0.55
            color = pick(leaf)
            self.face([p - d, p - side, p + Z * 0.012, p + side], color)
            self.face([p + Z * 0.012, p - side, p + d, p + side], color)
        for i in range(920):
            y = u(-46, 12)
            x = track(y) + pick([-1, 1]) * u(2.74, 6.23)
            h = u(0.075, 0.32)
            color = pick(["D59849", "D3AA56", "F7D58D", "986B39", "D9A75E", "EBC678"])
            for j in range(5):
                a = u(0, TAU)
                v = Vector((cos(a), sin(a), 0))
                p = Vector((x, y, -0.019)) + v * u(0.02, 0.15)
                blade = Vector((-v.y, v.x, 0)) * u(0.009, 0.024)
                self.face(
                    [
                        p - blade,
                        p + blade,
                        p + (v * u(0.1, 0.9) + Z * u(0.37, 1.05)) * h,
                    ],
                    color,
                )
        lawn = self.finish("冬草 · Dry grass and fallen leaves")
        meadow.build(self.collection, (self.track, shrubs, lawn))

    def bench(self, s, y):
        # Slatted wood with wrought iron legs and curved armrests.
        a = -atan(0.33 * cos(y * 0.22))
        p = Vector((track(y) + s * 2.96, y, 0))
        side = Vector((cos(a), sin(a), 0)) * s
        axis = Vector((-sin(a), cos(a), 0))

        def loc(x, l, z):
            return p + x * side + l * axis + z * Z

        metal = "334745"
        woods = ["BA6A38", "B35835", "D48448", "B35835", "D88043"]
        for j in range(5):
            self.box(loc((j - 2) * 0.105, 0, 0.448), (0.09, 1.86, 0.048), woods[j], a)
        for j in range(4):
            self.box(
                loc(0.246 + j * 0.027, 0, 0.553 + 0.115 * j),
                (0.045, 1.86, 0.093),
                woods[4 - j],
                a,
            )
        for l in (-0.76, 0.76):
            self.box(loc(0, l, 0.385), (0.56, 0.072, 0.068), metal, a)
            for x in (-1, 1):
                self.rod(
                    loc(x * 0.232, l, -0.02), loc(x * 0.159, l, 0.394), 0.036, metal, 6
                )
                self.box(loc(x * 0.232, l, 0.016), (0.13, 0.105, 0.042), metal, a)
            self.rod(loc(0.253, l, 0.394), loc(0.363, l, 0.948), 0.037, metal, 6)
            self.pipe(
                [
                    loc(-0.195, l, 0.45),
                    loc(-0.21, l, 0.600),
                    loc(-0.132, l, 0.688),
                    loc(0.283, l, 0.688),
                ],
                [0.026] * 4,
                metal,
                6,
            )

    def lamp(self, s, y):
        x = track(y) + s * 2.79
        p = Vector((x, y, -0.04))
        metal = "344D4A"
        for h1, h2, r in (
            (0, 0.12, 0.172),
            (0.12, 0.48, 0.095),
            (0.48, 3.42, 0.043),
            (3.35, 3.49, 0.08),
            (0.45, 0.56, 0.104),
        ):
            self.rod(p + h1 * Z, p + h2 * Z, r, metal, 10)
        self.pipe(
            [p + Z * v for v in (3.44, 3.49, 3.68, 3.83)],
            [0.066, 0.115, 0.206, 0.212],
            "FFF0C3",
            12,
            True,
        )
        self.pipe(
            [p + Z * v for v in (3.83, 3.866, 3.923, 3.975)],
            [0.29, 0.29, 0.176, 0.036],
            metal,
            12,
            True,
        )
        self.pipe([p + Z * v for v in (3.8, 3.84)], [0.21, 0.238], "BD8044", 12, True)
        for d in (0, TAU * 0.25, TAU * 0.5, TAU * 0.75):
            r = Vector((cos(d), sin(d), 0))
            self.pipe(
                [
                    p + 3.46 * Z + 0.1 * r,
                    p + 3.68 * Z + 0.21 * r,
                    p + 3.85 * Z + 0.22 * r,
                ],
                [0.015, 0.011, 0.015],
                metal,
                4,
            )

    def marker(self, s, y):
        # Teal enamel walking trail plaque with a graphic of two summits and a rising sun.
        p = Vector((track(y) + s * 2.87, y, 0))
        self.rod(p - 0.03 * Z, p + 1.82 * Z, 0.048, "4E5553")
        self.box(p + 1.566 * Z, (0.50, 0.095, 0.612), "F7D593")
        self.box(p + 1.566 * Z, (0.453, 0.106, 0.569), "306966")
        for d in (-1, 1):
            c = p + Y * 0.055 * d + Z * 1.57
            self.rod(
                c + 0.122 * X + 0.103 * Z,
                c + 0.122 * X + 0.103 * Z + 0.008 * d * Y,
                0.058,
                "FFBD56",
                10,
            )
            for dx, w, h in ((-0.068, 0.134, 0.10), (0.085, 0.116, 0.044)):
                self.face(
                    [
                        c + X * (dx - w) - 0.06 * Z,
                        c + X * (dx + w) - 0.06 * Z,
                        c + X * dx + Z * h,
                    ],
                    "FCEDCE",
                )
            self.box(c - 0.177 * Z, (0.17, 0.016, 0.022), "FCEDCE")
            self.pipe(
                [
                    c - 0.128 * Z + X * 0.059,
                    c - 0.177 * Z + X * 0.11,
                    c - 0.226 * Z + X * 0.059,
                ],
                [0.013] * 3,
                "FCEDCE",
                4,
            )

    def furniture(self):
        for s, y in [
            (-1, 5),
            (1, -3.2),
            (-1, -13),
            (1, -18.4),
            (-1, -28.75),
            (1, -34),
            (-1, -44.2),
        ]:
            self.bench(s, y)
        self.finish("园中小物 · 长椅")
        for j in range(12):
            self.lamp((-1) ** j, 14 - j * 6.28)
        for s, y in ((1, 4), (-1, -8), (1, -26.8), (1, -40)):
            self.marker(s, y)
        self.finish("奥森 · 路牌与路灯")


def build():
    park = Park()
    park.path()
    park.woods()
    park.verge()
    park.furniture()
    park.horizon()
    park.overhang()
    return park.collection
