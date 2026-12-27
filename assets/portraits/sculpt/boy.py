"""Boy's clay sculpt. Coordinates below are head-local millimetres."""

import numpy as np

import face_rig


def smooth(a, b, t):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def deform(obj, warp, offset=None):
    """Carry the basis and every blink/brow shape through the same sculpt."""
    offset = np.zeros(3) if offset is None else np.array(offset)
    mesh = obj.data
    keys = mesh.shape_keys
    blocks = [mesh.vertices]
    if keys:
        blocks.extend(k.data for k in keys.key_blocks)
    for vs in blocks:
        src = np.empty(3 * len(vs), dtype="f")
        vs.foreach_get("co", src)
        x, y, z = (src.reshape(-1, 3) * 1000 + offset).T
        dst = (np.stack(warp(x, y, z), axis=-1) - offset) * 0.001
        vs.foreach_set("co", np.asarray(dst, dtype="f").ravel())
    mesh.update()


def cheeks(x, y, z):
    # Keep the eye sockets unchanged. Push the volume low and outwards.
    m = smooth(14, -12, z)
    fullness = 0.062 * smooth(45, -9, z) + 0.055 * smooth(-3, -51, z)
    rx = x * (1 + fullness * smooth(32, 98, abs(x)))
    rz = z + 3.6 * smooth(-28, -65, z)
    ry = (
        y
        - 3.7
        * np.exp(-(((abs(x) - 70) / 26) ** 2 + ((z + 10) / 19) ** 2))
        * smooth(-65, -115, y)
        * m
    )
    return rx, ry, rz


def lids(x, y, z):
    # Ease the outer corners open and relax the central arc. Re-seat the rim
    # on the globe, then taper into the original outer skirt.
    u = abs(x) - 46
    strength = (
        smooth(24, 8, abs(z - 31)) * smooth(34, 20, abs(u)) * smooth(-73, -103, y)
    )
    dx = 0.058 * u * strength
    dz = -1.5 * strength * np.exp(-((u / 15) ** 2)) * smooth(31, 39, z)

    def sphere(a, h):
        return np.sqrt(np.maximum(0, 40**2 - (a - 33.6) ** 2 - (h - 31) ** 2))

    dy = np.clip(sphere(abs(x), z) - sphere(abs(x) + dx, z + dz), -1.5, 1.5)
    dy += (0.56 * dx - dy) * smooth(18, 26, u)
    return cheeks(x + dx * np.sign(x), y + dy, z + dz)


def globe(x, y, z):
    # The eye remains spherical. Reduce the amount of ink at the pupil.
    k = 1 - 0.074 * smooth(-21, -33, y)
    return (
        x * k,
        np.sign(y) * np.sqrt(np.maximum(0, 1600 - (x * x + z * z) * k * k)),
        z * k,
    )


def lips(obj):
    uv = obj.data.uv_layers.active.data
    raw = np.empty(2 * len(uv), dtype="f")
    uv.foreach_get("uv", raw)
    s, t = raw.reshape(-1, 2).T
    u = (s * 8 - 0.5) * 92
    v = (t * 2 - 0.5) * 56
    # A 0.92 width and a tiny, offset sag in the left corner, on all cells.
    s[:] = np.clip(0.5 + u / (0.92 * 92), 0.04, 0.96) / 8
    v += 3.0 * smooth(1, -21, u) + 0.6 * smooth(7, 21, u) - 0.4
    t[:] = np.clip(0.5 + v / 56, 0.035, 0.965) / 2
    uv.foreach_set("uv", raw)


def hair(obj):
    offset = np.array(obj.location) * 1000 - [8, 0, 0]

    def change(x, y, z):
        if obj.name.startswith("呆毛 · 长"):
            a = smooth(17, -55, x)
            return x - 15 * a, y - 8 * a, z + 16 * smooth(251, 286, z) - 20 * a**3
        if obj.name.startswith("呆毛 · 短"):
            a = smooth(17, 58, x)
            return x - 5 * a, y, z - 11 * a
        return x, y, z

    deform(obj, change, offset)


def apply(collection, head):
    if head.get("角色") != "boy":
        raise ValueError("Expected the boy's head")
    rig = face_rig.Face(head)
    deform(rig.shell, lids)
    lips(rig.shell)
    for obj in head.children:
        part = obj.get("组件")
        if part in ("上眼皮", "下眼皮", "睫缘"):
            deform(obj, lids)
        elif part == "眼球 · 转动":
            deform(obj, globe)
        elif part == "眉 · 弧线":
            side = obj["侧"]

            def lower(x, y, z, side=side):
                t = smooth(26, 69, abs(x))
                return x, y - 0.4, z - 5.0 + side * (1.3 + 2.0 * t) - 0.6 * t

            deform(obj, lower)
        elif obj.name.startswith("耳廓"):
            obj.location.x += 0.0025 * np.sign(obj.location.x)
        elif obj.name.startswith("B · 头发"):
            for lock in obj.children:
                if lock.name.startswith("呆毛 ·"):
                    hair(lock)
    head["五官特征"] = "低脸颊／非对称短眉／眼睑放松／长短翘发"
