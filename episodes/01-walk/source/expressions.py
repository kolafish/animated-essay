"""Facial animation for the approved, UV-mapped winter portrait meshes.

All deformation is local to the original portrait objects. The five horizontal
rings bordering the lip contact roll inwards to form a shallow oral cavity.
Closed and speaking poses share the original continuous facial topology.
"""

import bpy
import numpy as np


def ramp(a, b, x):
    p = np.clip((x - a) / (b - a), 0.0, 1.0)
    return p * p * (3 - 2 * p)


def bell(x):
    return np.exp(-x * x)


def _complexion(mesh, mom, pos):
    """Feather the baked shadows into the local skin tone in portrait space.

    The colour stays pinned to the mesh as the cheeks move. Leave the original
    lashes, brow hairs, nostrils and vermilion visible through the wash.
    """
    x, d, y = pos.T
    u = x - (503 if mom else 487.5)
    v = y - (198 if mom else 223) - 0.09 * u
    s = 1.0 if mom else 1.22
    r = abs(u + 0.085 * v) / s
    h = v / s
    cheek = bell((r - 51) / 25) * bell((h - 37) / 19)
    lower_lid = bell((r - 42) / 25) * bell((h - 15) / 7)
    fold = bell((r - 31 - 0.39 * (h - 52)) / 13) * bell((h - 62) / 23)
    jaw = ramp(67, 102, h) * ramp(13, 40, r) + ramp(92, 117, h)
    wash = np.maximum(0.36 + 0.42 * lower_lid, 0.40 + 0.37 * fold)
    wash = np.maximum(wash, 0.51 * ramp(58, 80, r) + 0.19 * cheek)
    wash = np.maximum(wash, 0.69 * np.minimum(1, jaw))
    if not mom:
        # The little red marks above the brow are in the reference albedo.
        wash = np.maximum(wash, 0.96 * ramp(-34, -47, h) * ramp(48, 25, r))
    orbit = ramp(13, 7, h) * ramp(-40, -26, h) * ramp(8, 20, r) * ramp(80, 65, r)
    nose = ramp(34, 17, r) * ramp(-12, 13, h) * ramp(68, 58, h)
    mouth = ramp(42 if mom else 35, 30 if mom else 24, r) * ramp(19, 8, abs(h - 78))
    wash *= (1 - orbit) * (1 - 0.80 * nose) * (1 - mouth)
    wash *= ramp(-13, -88, d) * ramp(-105, -70, h)
    base = np.array([0.93, 0.49, 0.36] if mom else [0.88, 0.43, 0.27])
    tint = base + cheek[:, None] * np.array([0.081, -0.065, -0.026])
    glaze = mesh.color_attributes.new("柔肤", "FLOAT_COLOR", "POINT")
    rgba = np.asarray(np.column_stack((tint, wash)), dtype="f")
    glaze.data.foreach_set("color", rgba.ravel())


def _enamel(mesh, row, region, offset, mom):
    """Shade four curved rows of mouth lining, exposing teeth on open vowels."""
    nv = len(mesh.loops)
    ids = np.empty(nv, dtype="i")
    mesh.loops.foreach_get("vertex_index", ids)
    counts = np.empty(len(mesh.polygons), dtype="i")
    mesh.polygons.foreach_get("loop_total", counts)
    starts = np.cumsum(counts) - counts
    cavity = np.minimum.reduceat(region[ids], starts) > 0.02
    cavity &= np.maximum.reduceat(abs(row[ids]), starts) <= 2
    active = np.flatnonzero(cavity)
    assert len(active) > 100, "Missing lip rows"
    corners = (starts[active, None] + np.arange(4)).ravel()
    ii = ids[corners]
    xx = offset[ii]
    rr = row[ii]
    upper = np.repeat(np.mean(row[ids[corners]].reshape(-1, 4), axis=1) < -1, 4)
    edge = np.clip(np.abs(xx) / 31, 0, 1)
    enamel = upper * (ramp(23, 13, abs(xx)) if mom else ramp(28, 18, abs(xx)))
    tongue = np.where(rr == 1, 1.0, np.where(rr == 2, 0.54, 0.0)) * ramp(
        26, 14, abs(xx)
    )
    dye = np.zeros((len(ii), 3))
    dye += np.array([0.078, 0.013, 0.018])[None, :]
    dye += np.array([0.26, 0.04, 0.045])[None, :] * tongue[:, None]
    teeth = np.array([0.78, 0.625, 0.52])[None, :] * (0.86 - 0.27 * edge[:, None] ** 2)
    dye = dye * (1 - enamel[:, None]) + teeth * enamel[:, None]
    # The inner surface rolls into the corner and takes on the lip colour.
    # Fade both the enamel and the cavity before reaching the commissure.
    edge_light = ramp(19, 32, abs(xx))[:, None]
    rim = np.array([0.488, 0.099, 0.087]) if mom else np.array([0.294, 0.077, 0.064])
    dye = (1 - edge_light) * dye + edge_light * rim
    # The colour data are only needed at the corners in the mouth. Store
    # corner colours so enamel and the upper lip never share a colour.
    tint = mesh.color_attributes.new("口腔", "BYTE_COLOR", "CORNER")
    for co, vals in zip(corners, dye):
        tint.data[int(co)].color = (*vals, 1.0)
    lining = bpy.data.materials.new("口腔 · 舌面和齿缘")
    lining.cycles.emission_sampling = "NONE"
    tree = lining.node_tree
    tree.nodes.clear()
    add = tree.nodes.new
    link = tree.links.new
    attr = add("ShaderNodeVertexColor")
    attr.location = (-640, 0)
    attr.layer_name = "口腔"
    color = add("ShaderNodeMixRGB")
    color.location = (-395, 0)
    color.inputs[0].default_value = 0
    color.inputs[1].default_value = (0.267, 0.061, 0.053, 1.0)
    link(attr.outputs[0], color.inputs[2])
    emit = add("ShaderNodeEmission")
    emit.location = (-120, 0)
    link(color.outputs[0], emit.inputs[0])
    matte = add("ShaderNodeOutputMaterial")
    matte.location = (130, 0)
    link(emit.outputs[0], matte.inputs[0])
    mesh.materials.append(lining)
    mats = np.zeros(len(mesh.polygons), dtype="i")
    mats[cavity] = len(mesh.materials) - 1
    mesh.polygons.foreach_set("material_index", mats)
    return color.inputs[0]


def _mouth(obj, mom, pos):
    mesh = obj.data
    # Work in portrait plate coordinates. The round skull has 309 rows,
    # with 376 vertices per row and extra resolution through the face.
    assert len(pos) == 309 * 376
    x, d, y = pos.T
    row = np.arange(len(pos)) // 376 - (255 if mom else 253)
    u = x - (498 if mom else 477.5)
    front = ramp(-55, -110, d)
    span = 34.5 if mom else 33.0
    region = ramp(span + 3, span * 0.95, abs(u)) * front
    if not mom:
        # The boy originally had a slightly tilted, closed expression. Align
        # a row to this seam and match both of the registered portrait UVs.
        seam = 319.5 + 0.091 * u + 0.00081 * u * u
        center = y.reshape(309, 376)[253].copy()
        dy = (
            (seam - np.tile(center, 309))
            * ramp(24, 2, abs(row))
            * ramp(59, 37, abs(u))
            * front
        )
        y += dy
        ids = np.empty(len(mesh.loops), dtype="i")
        mesh.loops.foreach_get("vertex_index", ids)
        for name in ("Cut", "Likeness"):
            layer = mesh.uv_layers[name].uv
            samples = np.empty(len(ids) * 2, dtype="f")
            layer.foreach_get("vector", samples)
            samples[1::2] -= dy[ids] / 1536
            layer.foreach_set("vector", samples)
    curve = y.reshape(309, 376)[255 if mom else 253].copy()
    dv = y - np.tile(curve, 309)
    visible = _enamel(mesh, row, ramp(span, span - 2, abs(u)) * front, u, mom)
    ratio = np.clip(row * 0.5, -1.0, 1.0)
    # Keep the outer vermilion full, with room for the four interior rings.
    y -= (
        region
        * (dv - 0.36 * ratio)
        * np.minimum(1, 2 / np.maximum(0.1, abs(row)))
        * ramp(13, 2, abs(row))
    )
    d += region * bell(row / 2.25) * 0.35
    # The lower jaw moves almost as a rigid segment at its centre, rotating
    # slightly back towards the ears. The upper lip follows the cheek.
    lift = -1.86 * bell(np.minimum(dv, 0) / 10)
    drop = 14.2 - 7.3 * ramp(7, 46, dv)
    gape = lift + (drop - lift) * (ratio + 1) * 0.5
    # The corners stay in contact, even while the middle of the lips parts.
    opening_width = 27.4 if mom else 29.8
    full = np.maximum(0.0, 1 - (abs(u) / opening_width) ** 2.55) ** 1.68 * front
    chin = ramp(6, 30, dv) * np.maximum(0.0, 1 - (u / 74.0) ** 2)
    weight = full + (1 - full) * chin * ramp(-34, -109, d)
    tunnel = 4.7 * full * (1 - abs(ratio) ** 1.6)
    roll = bell((dv - 3) / 17) * bell(u / 36) * front
    aperture = np.column_stack(
        (
            -0.014 * u * roll,
            tunnel + (2.7 * ramp(-2, 32, dv)) * weight - 0.65 * roll,
            gape * weight,
        )
    )
    edges = bell((abs(u) - 33) / 15) * bell(dv / 16) * front
    smile = np.column_stack((1.8 * np.sign(u) * edges, 0.75 * edges, -3.95 * edges))
    rounding = np.column_stack((-0.14 * u * roll, -3.2 * roll, roll * ratio * 0.6))
    if not mom:
        return visible, [aperture, smile, rounding]
    # The reference is a broad smile. Ease baked nasolabial shadows, the
    # coloured corners of the smile and under-eye folds on the neutral head.
    pigment = mesh.color_attributes["Complexion"]
    rgba = np.empty((len(pos), 4), "f")
    pigment.data.foreach_get("color", rgba.ravel())
    r = abs(u)
    fold = bell((r - 43 - 0.42 * dv) / 12) * bell((dv + 9) / 14)
    dimple = bell((r - 38) / 7) * bell((dv + 0.8) / 5)
    lower = bell((r - 44) / 28) * bell((y - 216 - 0.08 * u) / 6)
    mask = np.maximum(0.39 * lower, 0.83 * fold * ramp(26, 38, r) + 0.82 * dimple)
    blush = bell((r - 55) / 22) * bell((dv + 32) / 17)
    wash = np.column_stack(
        (0.955 + 0.06 * blush, 0.483 - 0.052 * blush, 0.344 - 0.029 * blush)
    )
    a = np.minimum(0.95, mask * front)
    alpha = rgba[:, 3] * (1 - a) + a
    rgba[:, :3] = (
        rgba[:, :3] * (rgba[:, 3] * (1 - a))[:, None] + wash * a[:, None]
    ) / np.maximum(alpha[:, None], 0.001)
    rgba[:, 3] = alpha
    lips = bell((dv - 0.6) / 9.6) * ramp(35, 24, r) * front
    rgba[:, :3] = (
        rgba[:, :3] * (1 - lips[:, None])
        + np.array([0.829, 0.228, 0.184]) * lips[:, None]
    )
    rgba[:, 3] = np.maximum(rgba[:, 3], lips * 0.57)
    pigment.data.foreach_set("color", rgba.ravel())
    # Follow the smile seam down with the cheeks rather than shearing it.
    x -= 0.065 * u * bell(u / 52) * bell(dv / 23) * front
    # Ease the sharp cupid's bow across the very thin inner lip rings.
    y += (0.41 * bell((r - 9) / 6) - 0.54 * bell(u / 5.6)) * bell(dv / 6) * front
    d += 1.75 * roll - 1.88 * dimple * front

    # The portrait's closed lip line rises more than 6 mm at each corner.
    # Relax both lips, cheeks and dimples together. All four lining rings
    # travel with the seam, preserving the original UV alignment.
    radius = abs(u)
    around = ramp(65, 37, radius) * bell(dv / 24) * front
    relaxed = np.minimum(radius / 35.5, 1.045) ** 2.18
    cheek = bell((radius - 51) / 21) * bell((dv + 24) / 19) * front
    settle = np.column_stack(
        (
            -0.023 * u * around,
            -0.62 * edges + 0.87 * cheek,
            (8.3 * relaxed - 0.48) * around + 0.76 * cheek,
        )
    )
    sealed = bell(dv / 11.5) * bell(u / 32) * front
    press = np.column_stack(
        (0.032 * u * sealed, 0.87 * sealed, -0.24 * (y - np.tile(curve, 309)) * sealed)
    )
    lopsided = np.column_stack(
        (0.8 * around, 0.34 * edges, -1.8 * edges * np.tanh(u / 16))
    )
    return visible, [aperture, smile, rounding, settle, press, lopsided]


def _eyelids(mom, pos):
    x, d, y = pos.T
    # Coordinates along the brow and the curved rim of each orbit.
    horizontal = x - (503 if mom else 487.5)
    along = abs(horizontal) - (41.2 if mom else 51.0)
    across = y - (198.4 if mom else 223.0) - 0.089 * horizontal + 0.135 * along
    front = ramp(-57, -104, d)
    eye = ramp(32 if mom else 38, 18 if mom else 22, abs(along)) * front
    eyelid = eye * ramp(24, 10, abs(across))
    shut = eyelid * (3.35 - 0.946 * across)
    blink = np.column_stack((0 * x, eyelid * 0.76, shut))
    # Lift the inner end a little earlier on the child's already arched brow.
    arch = (
        bell((across + (26 if mom else 35)) / (12 if mom else 15))
        * bell(along / 33)
        * front
    )
    if mom:
        arch *= ramp(-11, -23, across)
    brow = np.column_stack(
        (
            0.66 * np.sign(horizontal) * arch,
            -0.77 * arch,
            -5.2 * arch * (1 - 0.013 * along),
        )
    )
    sclera = eye * ramp(14, 5, abs(across)) * bell(along / 17.0)
    if mom:
        slide = 0.20 * sclera
    else:
        # Pupil travel is shaded directly on the convex surface.
        slide = 0.48 * sclera
    axis = np.column_stack(
        (
            slide,
            (0.006 * horizontal) * slide,
            (0.089 - 0.133 * np.sign(horizontal)) * slide,
        )
    )
    up = np.column_stack((0 * x, 0 * x, -sclera * (0.25 if mom else 0.26)))
    if not mom:
        return [blink, brow, axis, up]
    # Keep the textured cornea attached to the eyelids. Suppress the
    # extra aperture during a blink and keep the brow weights separate.
    widen = np.column_stack((0 * x, -0.28 * eyelid, (0.22 * across - 1.6) * eyelid))
    inner = ramp(19, -17, along) * arch
    pinch = np.column_stack(
        (-2.9 * np.sign(horizontal) * inner, -0.67 * inner, 3.7 * inner - 1.28 * arch)
    )
    one = brow * np.tanh(horizontal[:, None] / 18)
    return [blink, brow, axis, up, widen, pinch, one]


def neutral(mom, pos):
    """Rebalance the cheek-to-jaw arc in 3D before adding any expression.

    The original plates have a few degrees of head roll and off-centre
    chins. Keep UVs anchored on the same vertices of the face and cornea.
    The neck, ears, hairline and back of the skull remain at their rest fit.
    """
    x, d, y = pos.T
    u = x - (502.0 if mom else 491.0)
    level = y - (198 if mom else 223)
    face = ramp(-12, -108, d) * ramp(-95, -40, level)
    cheek = bell((level - (54 if mom else 64)) / (51 if mom else 55))
    jaw = ramp(25, 93, level)
    outer = ramp(26, 88, abs(u))
    squeeze = (0.054 if mom else 0.052) * cheek * outer
    # Bring the lower face back under the nose instead of canting the
    # entire head. Preserve a little of the asymmetry in the source.
    tx = ((-1.7 + 5.7 * jaw) if mom else (2.4 + 5.2 * jaw)) * face
    roll = (-0.081 if mom else -0.097) * u * face
    roundness = bell((level - (46 if mom else 60)) / 30) * bell((abs(u) - 51) / 26)
    depth = (0.6 if mom else 2.1) * roundness * face
    x += tx - squeeze * u * ramp(20, -63, d)
    # Smooth the hollow below the cheek and ease the point of the chin.
    d -= depth
    if mom:
        # Preserve the high forehead and keep the cheeks round as the jaw turns.
        d += 2.2 * bell(u / 22) * bell((level - 45) / 19) * face
        x -= 0.084 * u * bell(u / 26) * bell((level - 46) / 17) * face
        y += 2.9 * bell((level - 43) / 35) * face
        y += 0.035 * u * bell((level - 78) / 22) * face
        y -= 2.5 * jaw * face * bell(u / 48)
    d += jaw * (1.8 if mom else 3.5) * face
    y += roll + (1.7 if mom else 1.3) * cheek * outer * face
    y -= (1.7 if mom else 2.4) * jaw * face * bell(u / 35)


def build(mom, head):
    unit = 1.68 / 1506 if mom else 1.434 / 1502
    origin = np.array([490, 0, 244] if mom else [489, 0, 294])
    axes = np.array([unit, unit, -unit])
    names = ("眨眼", "挑眉", "侧看", "抬眼", "开口", "微笑", "圆唇")
    if mom:
        names += ("放松嘴角", "抿嘴", "偏嘴", "睁眼", "蹙眉", "单侧挑眉")
    handles = [[] for _ in names]
    for obj in head.children:
        if obj.type != "MESH" or not obj.name.startswith(("Portrait", "Cornea")):
            continue
        mesh = obj.data
        coords = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", coords)
        pos = (coords.reshape(-1, 3) + np.array(obj.location)) / axes + origin
        import gaze

        gaze.fit(obj, pos, mom)
        eyes = _eyelids(mom, pos)
        keys = list(enumerate(eyes[:4]))
        if mom:
            keys.extend(enumerate(eyes[4:], 10))
        if obj.name.startswith("Portrait"):
            _complexion(mesh, mom, pos)
            visible, lips = _mouth(obj, mom, pos)
            keys.extend(enumerate(lips, 4))
        neutral(mom, pos)
        basis = np.ascontiguousarray(
            (pos - origin) * axes - np.array(obj.location), dtype="f"
        )
        mesh.vertices.foreach_set("co", basis.ravel())
        mesh.update()
        obj.shape_key_add(name="定妆", from_mix=False)
        for j, delta in keys:
            shape = obj.shape_key_add(name=names[j], from_mix=False)
            shape.slider_min = -1 if j in (1, 2, 3, 5, 9, 10, 11, 12) else 0
            shape.data.foreach_set(
                "co", np.ascontiguousarray(basis + delta * axes, dtype="f").ravel()
            )
            handles[j].append(shape)
    assert len(handles[0]) == 3 and len(handles[4]) == 1

    import lids

    look = gaze.build(head, mom)
    close_lids = lids.build(mom, head)

    def pose(f, t, blink, talk, smile, brow, x, z):
        talk = min(1.0, max(0.0, talk))
        blink = min(1.0, max(0.0, blink * 1.3))
        # Match rounded vowels and bilabial closures to the dialogue.
        from performance import articulation, contact

        # Let the eyes arrive two frames before the head. Hold through
        # the question and release the gaze before looking down.
        meet = float(contact(t + 0.12))
        x += meet * ((1.0 if mom else -1.0) - x)
        z += meet * ((-0.74 if mom else 0.88) - z)
        if not mom and 39.0 <= t < 40.0:
            # Replace the old quick blink at 39.12. Wait for the solo cut,
            # close in disbelief, then open again before the hand insert.
            blink = float(ramp(39.33, 39.61, t) * ramp(39.92, 39.64, t))

        talk, rounding = articulation(mom, t, talk)
        if mom:
            from performance import details

            soften, press, wry, eyes, knit, single, purse = details(t)
            rounding = max(rounding, purse)
            if 3.1 < t < 5.57:
                talk = 0.74 * talk + 0.21 * purse
        motion = (
            blink,
            brow,
            (x if mom else x * 0.74 - 0.37) * (1 - blink),
            z * (1 - blink),
            talk,
            smile * (0.77 if mom else 0.81),
            rounding,
        )
        if mom:
            motion += (
                soften,
                press * max(0, 1 - 2.1 * talk),
                wry,
                (eyes + min(0, z) * 0.51) * (1 - blink),
                knit,
                single,
            )
        for group, value in zip(handles, motion, strict=True):
            for shape in group:
                shape.value = float(value)
                shape.keyframe_insert(data_path="value", frame=f)
        if look is not None:
            look(f, x, z, meet)
        close_lids(f, blink)
        visible.default_value = float(
            (0.18 if 3.1 < t < 5.57 else 1.0) * ramp(0.19, 0.80, talk)
            if mom
            else ramp(0.13, 0.74, talk)
        )
        visible.keyframe_insert(data_path="default_value", frame=f)

    return pose
