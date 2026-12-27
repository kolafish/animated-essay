"""Finish both winter sculpts, then apply the reversible standing pose."""

from math import radians

import bpy
import numpy as np
from mathutils import Euler, Vector

import face_rig

from . import boy, mom_hair, mother, skin


def smooth(z):
    x = np.clip(z, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def hold_hair(head, coat):
    bpy.context.view_layer.update()
    rest = coat.matrix_world.inverted()
    hair = next(c for c in head.children if c.name.startswith("B ·"))
    for o in hair.children:
        if not o.name.startswith(("后发 ·", "长发 ·")):
            continue
        a = np.empty((len(o.data.vertices), 3), np.float32)
        o.data.vertices.foreach_get("co", a.ravel())
        k = np.rint(100 * smooth((-0.006 - a[:, 2] - o.location.z) / 0.090)).astype(int)
        g = o.vertex_groups.new(name="落在衣领上")
        for i in np.unique(k):
            if i:
                g.add(np.flatnonzero(k == i).tolist(), i / 100, "REPLACE")
        m = o.modifiers.new("发尾随肩", "HOOK")
        m.object = coat
        m.vertex_group = g.name
        m.falloff_type = "NONE"
        m.matrix_inverse = rest @ o.matrix_world


def posture(head, mom):
    root = head.parent
    coat = next(c for c in root.children if c.name.startswith("C ·"))
    pants = next(c for c in root.children if c.name.startswith("D ·"))
    root["定妆头位"] = tuple(head.location)
    if mom:
        hold_hair(head, coat)
    pivot = Vector((0, 0, 0.876 if mom else 0.69))
    offset = Vector((-0.043, 0, -0.003) if mom else (0.031, -0.004, -0.013))
    # Oppose the lean of the shoulders to the loaded hip. The soles stay planted.
    mat = Euler(
        tuple(map(radians, ((1.6, 4.2, -4.5) if mom else (5.3, -3.1, 4.6)))), "XYZ"
    ).to_matrix()
    coast = pivot + offset - mat @ pivot
    for ob in pants.children:
        if ob.type != "MESH":
            continue
        pts = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", pts.ravel())
        original = ob.data.attributes.new(
            face_rig.REST_ATTRIBUTE, "FLOAT_VECTOR", "POINT"
        )
        original.data.foreach_set("vector", pts.ravel())
        pos = pts + np.array(ob.location)
        w = smooth((pos[:, 2] - 0.165) / (0.604 if mom else 0.48))
        dst = pos @ np.array(mat).T + np.array(coast)
        pts += ((dst - pos) * w[:, None]).astype("f")
        ob.data.vertices.foreach_set("co", pts.ravel())
        ob.data.update()
    coat.location = coast
    coat.rotation_euler = mat.to_euler()
    head.location = coast + mat @ head.location
    if not mom:
        head.location += Vector((0, -0.014, -0.002))
    head.rotation_euler = tuple(
        map(radians, (5.2, 1.2, 2.2) if mom else (-3.1, 2.6, -2.2))
    )
    root["重心"] = "单腿承重，肩线反向" if mom else "肩背松弛，微抬下巴"
    bpy.context.view_layer.update()


def finish(actors, *, hair=True, standing=True):
    """Sculpt once while the original head and garment pivots are still at rest."""
    heads = [face_rig.head_for(actor) for actor in actors]
    for i, func in enumerate((mother.apply, boy.apply)):
        func(actors[i], heads[i])
        if hair and i == 0:
            mom_hair.apply(actors[i], heads[i])
        if i == 0:
            # Re-parameterize only the front area of the eyeball where the
            # vertex-painted iris sits. All vertices stay on the same globe.
            for side, eye, _ in face_rig.Face(heads[i]).eyes:
                verts = eye.data.vertices
                a = np.empty((len(verts), 3), "f")
                verts.foreach_get("co", a.ravel())
                rad = np.linalg.norm(a, axis=1)
                factor = 1.0 - 0.070 * smooth((-0.021 - a[:, 1]) / 0.012)
                a[:, 0] *= factor
                a[:, 2] *= factor
                a[:, 1] = np.sign(a[:, 1]) * np.sqrt(
                    np.clip(rad**2 - a[:, 0] ** 2 - a[:, 2] ** 2, 0, None)
                )
                verts.foreach_set("co", a.ravel())
                eye.data.update()
            face_rig.Face(heads[i]).pose(
                mouth=1,
                wide=-0.045,
                brow=0.24,
                knit=-0.04,
                single=-0.55,
                x=0.82,
                z=-0.61,
            )
        else:
            face_rig.Face(heads[i]).pose(
                mouth=0,
                blink=0.265,
                brow=0.025,
                single=0.32,
                knit=-0.04,
                x=-0.65,
                z=0.45,
            )

        if standing:
            posture(heads[i], i == 0)
    skin.apply(heads)
    bpy.context.view_layer.update()
