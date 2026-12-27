"""Mother's rising smile, dimple, brows and swept eye corners."""

import bpy
import numpy as np

from face_rig.clay import rgb, smooth


def _array(items, prop="co", n=3):
    a = np.empty((len(items), n), "f")
    items.foreach_get(prop, a.ravel())
    return a


def _shape(p, part):
    x, y, z = p.T.copy()
    out = p.copy()
    w = smooth(-62, -106, y)

    def bump(cx, cz, rx, rz):
        return w * np.exp(-(((x - cx) / rx) ** 2) - ((z - cz) / rz) ** 2)

    if part in ["黏土 · 脸壳", "下眼皮", "上眼皮", "睫缘"]:
        # A soft oval narrowing below the apple of the cheek.
        out[:, 0] -= x * 0.080 * np.exp(-(((z + 47) / 32) ** 2)) * smooth(8, -29, z)
        out[:, 2] -= 4.2 * smooth(-30, -68, z)
        out[:, 1] -= 2 * bump(0, 8, 11, 24)
        out[:, 1] -= smooth(32, 12, z) * (
            4.6 * bump(-57, 11, 28, 20) + 2.9 * bump(57, 10, 28, 18)
        )
        out[:, 1] += 2.15 * bump(-39, -14, 5.5, 6.2)
        out[:, 1] -= 1.35 * bump(0, -25, 28, 13)
    if part == "眉 · 弧线":
        u = (abs(x) - 16) / 55
        lift = 4.5 * np.exp(-(((u - 0.64) / 0.29) ** 2)) + 1.9 * (u - 0.5)
        lift *= np.where(x < 0, 1.0, 0.56)
        out[:, 2] += lift
        out[:, 1] -= 0.5
    elif part in ["黏土 · 脸壳", "上眼皮", "下眼皮", "睫缘"]:
        # Lift both outer canthi using the sphere centre as pivot. Feather
        # towards the brow so that lash, skin and all blinks remain coincident.
        u = abs(x) - 29.04
        v = z - 44
        a = 0.084 * smooth(41, 24, np.hypot(abs(x) - 42, v)) * w
        out[:, 0] += np.sign(x) * (u * (np.cos(a) - 1) - v * np.sin(a))
        out[:, 2] += u * np.sin(a) + v * (np.cos(a) - 1)
    return out


def _mouth(obj, p):
    x, y, z = p.T
    # Tilt the resting line locally without shearing the chin or nose.
    lift = 5.35 * smooth(-4, -32, x) - 3.6 * smooth(0, 33, x)
    u = np.clip(0.5 + (x + 0.65) / 96, 0.04, 0.96)
    v = np.where(y < -80, np.clip(0.5 + (z + 25 - lift) / 53, 0.035, 0.965), 0.035)
    uv = np.column_stack((u / 8, (v + 1) / 2))
    ids = np.empty(len(obj.data.loops), np.int32)
    obj.data.loops.foreach_get("vertex_index", ids)
    obj.data.uv_layers.active.data.foreach_set("uv", np.asarray(uv[ids], "f").ravel())


def _cheeks(obj, p):
    x, y, z = p.T
    attr = obj.data.color_attributes["色彩"].data
    a = _array(attr, "color", 4)

    def tint(cx, cz, rx, rz, color, amount):
        m = (
            amount
            * smooth(-65, -96, y)
            * np.exp(-(((x - cx) / rx) ** 2) - ((z - cz) / rz) ** 2)
        )
        a[:] += m[:, None] * (np.array(rgb(color)) - a)

    tint(-39, -14, 4.2, 4.8, "9B4438", 0.34)
    tint(-62, 8, 24, 15, "F47D6D", 0.26)
    tint(61, 8, 24, 15, "F47D6D", 0.22)
    attr.foreach_set("color", a.ravel())


def apply(collection, head):
    if head.get("角色") != "mom":
        raise ValueError("Expected mother's head")
    for o in head.children:
        part = o.get("组件", "")
        if part not in ["黏土 · 脸壳", "上眼皮", "下眼皮", "睫缘", "眉 · 弧线"]:
            continue
        data = o.data
        sets = [data.vertices]
        if data.shape_keys:
            sets.extend(k.data for k in data.shape_keys.key_blocks)
        for verts in sets:
            p = _array(verts) * 1000
            if part == "黏土 · 脸壳":
                _mouth(o, p)
            if verts is sets[0] and part in ["黏土 · 脸壳", "下眼皮"]:
                _cheeks(o, p)
            verts.foreach_set("co", (_shape(p, part) * 0.001).astype("f").ravel())
        data.update()
    head["五官特征"] = "栗发偏分／右眉弧度／眼尾微提／右颊梨涡"
    bpy.context.view_layer.update()
