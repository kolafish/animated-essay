"""Shared modelling primitives. Local axes face -Y. One unit is a metre."""

from math import cos, pi, sin

import bpy

_materials = {}
_meshes = {}


def rgb(hexcode):
    def lin(x):
        return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(lin(int(hexcode[i : i + 2], 16) / 255) for i in [0, 2, 4]) + (1.0,)


def mat(name, code):
    k = (name, code)
    if k in _materials:
        return _materials[k]
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgb(code.lstrip("#"))
    m.roughness = 0.84
    _materials[k] = m
    return m


def link(name, data, loc=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    return obj


def group(name, loc=(0, 0, 0), parent=None):
    obj = link(name, None, loc, parent)
    obj.empty_display_size = 0.03
    return obj


def key(obj, prop, frame):
    obj.keyframe_insert(data_path=prop, frame=frame)


def mesh(name, vs, fs, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(material)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return me


def ball(name, loc, scale, material, parent=None):
    q = 20 if max(scale) >= 0.12 else 14 if max(scale) >= 0.03 else 10
    k = (q, material.name)
    if k not in _meshes:
        n = q // 2 + 1
        vs = [(0, 0, -1)]
        fs = []
        for j in range(1, n):
            v = pi * j / n
            vs.extend(
                (sin(v) * cos(2 * pi * i / q), sin(v) * sin(2 * pi * i / q), -cos(v))
                for i in range(q)
            )
        vs.append((0, 0, 1))
        for i in range(q):
            a = 1 + i
            b = 1 + (i + 1) % q
            fs.append((0, b, a))
            for j in range(n - 2):
                fs.append((a, b, b + q, a + q))
                a += q
                b += q
            fs.append((a, b, len(vs) - 1))
        _meshes[k] = mesh("Oval · " + material.name, vs, fs, material)
    obj = link(name, _meshes[k], loc, parent)
    obj.scale = scale
    return obj


def wire(name, pts, rad, material, parent=None, cyclic=False):
    cv = bpy.data.curves.new(name, "CURVE")
    cv.dimensions = "3D"
    cv.bevel_depth = rad
    cv.bevel_resolution = 1
    cv.resolution_u = 4
    cv.use_fill_caps = True
    path = cv.splines.new("BEZIER")
    path.bezier_points.add(len(pts) - 1)
    for b, co in zip(path.bezier_points, pts):
        b.co = co[:3]
        b.handle_left_type = b.handle_right_type = "AUTO"
        if len(co) > 3:
            b.radius = co[3]
    path.use_cyclic_u = cyclic
    cv.materials.append(material)
    return link(name, cv, (0, 0, 0), parent)
