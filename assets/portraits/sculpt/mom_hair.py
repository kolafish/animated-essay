"""Side part and hand-sculpted chestnut waves drawn over the winter head."""

import bmesh
import bpy
import numpy as np

from heads import hermite, smooth
from tresses import lock, loft, unit


def read(o):
    v = np.empty((len(o.data.vertices), 3), "f")
    o.data.vertices.foreach_get("co", v.ravel())
    return (v + np.asarray(o.location)) * 1000 - [13, 0, 0]


def write(o, v):
    xyz = (v + [13, 0, 0]) * 0.001 - np.asarray(o.location)
    o.data.vertices.foreach_set("co", xyz.astype("f").ravel())
    o.data.update()


def apply(collection, head):
    h = next(o for o in head.children if o.name.startswith("B ·"))

    def part(k):
        return next(o for o in h.children if o.name.startswith(k))

    c = part("发冠")
    mats = [c.active_material] + [
        part(f"长发 · 右{j}").active_material for j in (1, 2, 3)
    ]

    def put(name, v, f, shade, *args):
        data = bpy.data.meshes.new(name)
        data.from_pydata(((v + [13, 0, 0]) * 0.001).tolist(), [], f)
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(data)
        bm.free()
        data.update()
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
        o = bpy.data.objects.new(name, data)
        h.users_collection[0].objects.link(o)
        o.parent = h
        data.materials.append(mats[shade])
        o["发型"] = "栗色侧分"

    # Tuck each original ribbon below its particular section of the crown.
    for o in h.children:
        if o.name.startswith(("长发 ·", "后发 ·")):
            p = read(o)
            x, y, z = p.T
            n = int(o.name.split(".")[0][-1]) if o.name.startswith("长发 ·") else 0
            m = smooth([-12, -15, -2, -19][n], [161, 133, 126, 140][n], z)
            side = np.sign(x)
            x *= 1 - 0.183 * m
            y *= 1 - 0.188 * m
            y += m * side * 5
            if n:
                y -= m * 29
                x *= 1 - 0.065 * m
            else:
                y += 10 * np.exp(-(((z - 80) / 64) ** 2))
                x += 7 * np.exp(-(((z - 91) / 72) ** 2))
                y -= 11 * smooth(40, 103, z)
                x *= 1.0 - 0.065 * smooth(20, 108, z)
            o.data.materials[0] = mats[0] if not n else mats[1 if n == 1 else 2]
            write(o, p)
    # The shared surface stays closed under the locks, including the part.
    verts = read(c)
    x, y, z = verts.T
    parting = x - 32 + 0.11 * (y + 140)
    scale = smooth(122, 190, z) * smooth(76, -30, y)
    z += scale * (
        7 * np.exp(-(((parting + 48) / 63) ** 2))
        + 3.5 * np.exp(-(((parting - 36) / 35) ** 2))
        - 10 * np.exp(-((parting / 10) ** 2))
    )
    y += smooth(-80, -154, y) * smooth(204, 146, z) * 10.0
    y -= smooth(99, 138, y) * smooth(122, 13, z) * 16.0
    z -= 3 * smooth(150, 235, z)
    write(c, verts)
    grid = verts.reshape(-1, 144, 3)[5:]

    def at(a, z):
        u = (a / (2 * np.pi) + 0.5) * 144
        j = int(np.floor(u))
        f = u - j
        v = (1 - f) * grid[:, j % 144] + f * grid[:, (j + 1) % 144]
        return np.array([np.interp(z, v[:, 2], axis) for axis in v.T])

    displace = np.zeros(len(verts))

    def sweep(name, shade, points):
        # Knots follow the head's own latitude and longitude. A moving cross
        # section lays clay against the scalp, thinning into the receiving lock.
        nodes = []
        for a, z, w, d, l in points:
            p = at(a, z)
            n = unit(np.array([p[0] * 1.18, p[1] + 14, p[2] - 96]))
            nodes.append([*(p + l * n), *n, w, d])
        nodes = np.array(nodes)
        lengths = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(nodes[:, :3], axis=0), axis=1))
        ]
        t = np.interp(
            np.linspace(0, len(nodes) - 1, len(nodes) * 14),
            np.arange(len(nodes)),
            lengths,
        )
        k = np.column_stack(list(hermite(np.column_stack([lengths, nodes]), t)))
        p = k[:, :3]
        tang = unit(np.gradient(p, t, axis=0))
        wi = unit(np.cross(tang, k[:, 3:6]))
        norm = unit(np.cross(wi, tang))
        phi = np.arange(32) * np.pi / 16
        surface = (
            p[:, None]
            + wi[:, None] * np.cos(phi)[None, :, None] * k[:, None, 6:7]
            + norm[:, None] * np.sin(phi)[None, :, None] * k[:, None, 7:8]
        )
        for i in range(0, len(p), 2):
            dist = ((verts - p[i]) ** 2).sum(axis=1)
            w = max(7, k[i, 6])
            idx = np.flatnonzero(dist < (2.8 * w) ** 2)
            if not len(idx):
                continue
            displace[idx] = np.maximum(
                displace[idx], 1.01 * k[i, 7] * np.exp(-dist[idx] / (w * 1.06) ** 2)
            )
        if "浅卷" in name or "鬓角" in name:
            r = smooth(0, 0.25, t / t[-1]) * smooth(1, 0.70, t / t[-1])
            surface += norm[:, None] * (10 * r[:, None, None] - 1)
            loft(put, name, surface, shade)
        if "额发" in name and "弧光" not in name:
            scale = smooth(0.0, 0.38, t / t[-1]) * smooth(1.0, 0.76, t / t[-1])
            surface = (
                p[:, None]
                + wi[:, None] * np.cos(phi)[None, :, None] * k[:, None, 6:7]
                + norm[:, None] * np.sin(phi)[None, :, None] * k[:, None, 7:8] * 0.68
            )
            surface += norm[:, None] * (8 * scale[:, None, None] - 1)
            loft(put, name, surface, shade)

    sweep(
        "额发 · 侧掠",
        2,
        [
            (0.33, 166, 0.3, 0.1, -8),
            (0.18, 165, 12, 8, -1),
            (-0.09, 152, 21, 11, 3),
            (-0.40, 130, 21, 10, 4),
            (-0.74, 106, 19, 9, 3),
            (-1.07, 94, 15, 8, 2),
            (-1.38, 83, 10, 5, 0),
            (-1.65, 61, 0.3, 0.1, -6),
        ],
    )
    sweep(
        "额发 · 弧光",
        1,
        [
            (0.32, 187, 0.3, 0.1, -4),
            (0.03, 185, 11, 8, 2),
            (-0.27, 166, 14, 7, 5),
            (-0.67, 140, 14, 6, 4),
            (-1, 124, 11, 5, 3),
            (-1.34, 109, 6, 4, 1),
            (-1.55, 90, 0.2, 0.1, -2),
        ],
    )
    sweep(
        "额发 · 掖耳",
        2,
        [
            (0.32, 169, 0.3, 0.1, -8),
            (0.54, 161, 13, 8, 1),
            (0.77, 137, 22, 10, 3),
            (1.03, 104, 20, 8, 2),
            (1.30, 87, 13, 7, 2),
            (1.63, 72, 6, 4, 0),
            (1.85, 47, 0.2, 0.1, -4),
        ],
    )
    for a in (-1, 1):
        sweep(
            "顶发 · 起伏",
            2,
            [
                (0.4, 212, 0.3, 0.1, -5),
                (0.37 + 0.40 * a, 208, 13, 8, 2),
                (0.29 + 0.86 * a, 193, 24, 11, 3),
                (0.22 + 1.23 * a, 166, 25, 12, 2),
                (0.15 + 1.53 * a, 130, 19, 10, 2),
                (1.78 * a, 93, 13, 7, 1),
                (1.93 * a, 53, 0.2, 0.1, -5),
            ],
        )
        sweep(
            "顶发 · 向后",
            1,
            [
                (0.64, 232, 0.5, 0.2, -5),
                (0.42 + 1.11 * a, 228, 15, 10, 1),
                (0.19 + 1.62 * a, 207, 19, 10, 2),
                (0.11 + 1.86 * a, 172, 24, 10, 1),
                (2.11 * a, 126, 20, 8, 1),
                (2.23 * a, 92, 9, 5, 0),
                (2.25 * a, 49, 0.2, 0.1, -4),
            ],
        )
    for a in [-1, 1]:
        sweep(
            "后发 · 撇",
            2,
            [
                (a * 2.1, 230, 0.1, 0.1, -1),
                (a * 2.34, 213, 16, 6, 2),
                (a * 2.49, 177, 25, 10, 3),
                (a * 2.39, 139, 25, 10, 2),
                (a * 2.41, 91, 17, 7, 2),
                (a * 2.63, 33, 0.2, 0.1, -3),
            ],
        )
        sweep(
            "后发 · 弯",
            2,
            [
                (a * 2.34, 236, 0.1, 0.1, -1),
                (a * 2.72, 219, 11, 6, 2),
                (a * 2.96, 164, 22, 8, 3),
                (a * 2.81, 113, 28, 9, 2),
                (a * 2.72, 65, 20, 7, 2),
                (a * 2.83, 24, 0.2, 0.1, -3),
            ],
        )
    sweep(
        "发梢 · 额前松弧",
        3,
        [
            (0.33, 173, 0.2, 0.1, -3),
            (0.15, 162, 3.6, 2.5, 1),
            (-0.12, 144, 5.6, 3.7, 3),
            (-0.40, 119, 5, 3, 1),
            (-0.69, 102, 4, 3, 2),
            (-0.98, 89, 3, 2, 1),
            (-1.23, 88, 0.1, 0.1, -2),
        ],
    )
    sweep(
        "发梢 · 鬓角",
        2,
        [
            (0.41, 178, 0.2, 0.1, -4),
            (0.69, 164, 4, 3, 1),
            (0.85, 141, 7, 4, 3),
            (1.03, 119, 6, 3, 2),
            (1.34, 96, 4, 3, 1),
            (1.70, 82, 0.1, 0.1, -3),
        ],
    )
    sweep(
        "发梢 · 浅卷",
        2,
        [
            (-0.05, 202, 0.2, 0.1, -5),
            (-0.48, 177, 5, 3, 0),
            (-0.88, 152, 7, 4, 3),
            (-1.21, 133, 6.5, 3, 1),
            (-1.57, 101, 4, 3, 0),
            (-1.79, 78, 0.1, 0.1, -4),
        ],
    )
    radial = (verts - [0, -15, 95]) * [1.21, 1.0, 1.0]
    verts += unit(radial) * displace[:, None]
    write(c, verts)
    sub = c.modifiers.new("柔化发面", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    # A lock leaves the large sweep above the brow and turns into the temple.
    lock(
        put,
        "额梢 · 垂弧",
        2,
        [
            (26, -143, 161, 0.3, 0.2),
            (13, -164, 144, 4, 3),
            (-12, -178, 119, 5, 3.1),
            (-40, -171, 101, 3.8, 3),
            (-67, -152, 92, 2.8, 2.3),
            (-86, -133, 98, 0.2, 0.1),
        ],
    )
    # Bridge the nape and shoulders with a phase shift between the broad waves.
    for j in [-2, -1, 0, 1, 2]:
        r = j * 0.5
        q = r * r
        bend = 6 * (-1) ** j
        lock(
            put,
            "后发 · 大弧",
            1 if j % 2 else 2,
            [
                (60 * r, 53 - 17 * q, 202 - 15 * q, 0.5, 0.24),
                (69 * r - 4, 120 - 42 * q, 158 - 11 * q, 23, 9),
                (87 * r + 3, 141 - 47 * q, 111 + 8 * r, 31 - 6 * q, 11),
                (104 * r + bend, 149 - 53 * q, 63 + 9 * r, 32 - 5 * q, 14),
                (113 * r - 4, 164 - 48 * q, 1 + 2 * r, 35 - 6 * q, 14),
                (138 * r - 18, 202 - 31 * q, -57 - 5 * r, 32 - 4 * q, 11),
                (151 * r - 17, 239 - 30 * q, -102 - 8 * r, 23, 9),
                (154 * r - 18, 244 - 28 * q, -161 - 17 * r, 0.4, 0.18),
            ],
            (r * 0.58, 1, 0),
        )
    bpy.context.view_layer.update()
