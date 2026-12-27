"""Small drifting exhalations, placed in world space at a few voiced beats."""

from math import pi, sin

from mathutils import Vector
from studio import ball, key, mat
from timeline import FPS


def world_point(obj, point):
    """Pose callbacks have just set the local transforms for this frame."""
    while obj:
        point = obj.matrix_basis @ point
        obj = obj.parent
    return point


# Release in world space at a few voiced beats. The cloud drifts away
# independently of the next head turn.
RELEASES = {
    round(start * FPS) + 1: role
    for role, start in (
        ("mom", 7.42),
        ("mom", 10.25),
        ("boy", 25.58),
        ("mom", 32.33),
        ("mom", 38.08),
    )
}


def exhale(heads, shader, frame):
    role = RELEASES.get(frame)
    if role is None:
        return
    head = heads[role]
    # Key the release in world space, so a head turn does not drag it along.
    origin = world_point(
        head,
        Vector((0.013, -0.158, -0.026) if role == "mom" else (0.008, -0.145, -0.024)),
    )
    ahead = (
        world_point(head, Vector((0, -1, 0))) - world_point(head, Vector())
    ).normalized()
    for i in range(2):
        m = mat(f"哈气 · {role} {frame} · {i}", "FFFFFF")
        tree = m.node_tree
        tree.nodes.clear()
        node, wire = shader(tree)
        layer = node("LayerWeight", -830, 150)
        density = node("Math", -620, 140, operation="SUBTRACT")
        density.inputs[0].default_value = 1
        wire(layer.outputs["Facing"], density.inputs[1])
        falloff = node("Math", -420, 140, operation="POWER")
        wire(density.outputs[0], falloff.inputs[0])
        falloff.inputs[1].default_value = 5
        amount = node("Math", -230, 140, operation="MULTIPLY")
        wire(falloff.outputs[0], amount.inputs[0])
        scatter = node("Emission", -30, 140)
        scatter.inputs[0].default_value = (0.89, 0.96, 1, 1)
        wire(amount.outputs[0], scatter.inputs[1])
        add = node("AddShader", 180, 130)
        wire(scatter.outputs[0], add.inputs[0])
        wire(node("BsdfTransparent", -30, -90).outputs[0], add.inputs[1])
        wire(add.outputs[0], node("OutputMaterial", 390, 130).inputs[0])
        m.cycles.emission_sampling = "NONE"
        puff = ball("冬日 · 哈气", origin, (0.04,) * 3, m)
        puff.visible_shadow = False
        # Expand and disperse over eight frames, lofting in a cross breeze.
        for k in range(9):
            t = k / 8
            f = frame + i + k
            puff.location = (
                origin
                + ahead * (0.035 + 0.24 * t)
                + Vector((0.11 * t + 0.045 * i, -0.41 * t, 0.116 * t * t + i * 0.018))
            )
            r = (0.018 + 0.088 * t) * (1 - 0.24 * i)
            puff.scale = (1.2 * r, r, 0.72 * r)
            puff.hide_render = puff.hide_viewport = k in (0, 8)
            for prop in ("location", "scale", "hide_render", "hide_viewport"):
                key(puff, prop, f)
            strength = amount.inputs[1]
            strength.default_value = 0.048 * sin(pi * t) ** 1.5 * (1 - 0.42 * i)
            key(strength, "default_value", f)
