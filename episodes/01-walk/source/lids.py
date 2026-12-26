"""Fold the upper lid over the cornea and restore the lash line in a blink."""

import numpy as np

RIM = "闭眼 · 睫根"


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def points(obj):
    key = obj.data.shape_keys.key_blocks["眨眼"]
    co = np.empty((len(key.data), 3), dtype="f")
    key.data.foreach_get("co", co.ravel())
    return co


def shader(mat):
    """Apply pigmentation before winterlight's diffuse and ambient branches."""
    tree = mat.node_tree
    p = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    source = p.inputs["Base Color"].links[0].from_socket
    outputs = [l.to_socket for l in source.links]
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = RIM
    attr.location = (-360, -1250)
    factor = tree.nodes.new("ShaderNodeMath")
    factor.operation = "MULTIPLY"
    factor.label = "闭眼深度"
    factor.location = (-120, -1250)
    tree.links.new(attr.outputs["Fac"], factor.inputs[0])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.location = (350, -360)
    mix.label = RIM
    mix.inputs[2].default_value = (0.046, 0.012, 0.008, 1)
    tree.links.new(factor.outputs[0], mix.inputs[0])
    tree.links.new(source, mix.inputs[1])
    for dest in outputs:
        tree.links.new(mix.outputs[0], dest)
    return factor.inputs[1]


def build(mom, head):
    eyes = [c for c in head.children if c.name.startswith("Cornea")]
    portrait = next(c for c in head.children if c.name.startswith("Portrait"))
    objects = [portrait, *eyes]
    # Front surface of each convex cornea. Sample a meridian in the
    # sculpted closed pose; its slant follows this character's own eye.
    guides = []
    for eye in eyes:
        points3 = points(eye)[: 24 * 83].reshape(24, 83, 3)
        points3 += np.array(eye.location, dtype="f")
        line = points3[10:14].mean(axis=0)
        guides.append((line[:, 0], line[:, 2]))
    for obj in objects:
        shut = points(obj)
        x, y, z = (shut + np.array(obj.location, dtype="f")).T
        color = np.zeros(len(x))
        for xx, zz in guides:
            t = 2 * (x - xx[0]) / (xx[-1] - xx[0]) - 1
            span = smooth(-1.09, -0.45, t) * smooth(1.15, 0.58, t)
            fit = np.interp(x, np.sort(xx), zz[np.argsort(xx)])
            d = z - fit
            # Real curvature from a small vertical displacement shared
            # by the face and both surfaces of the rolling eyelid.
            arc = (0.0024 if mom else 0.0028) * np.maximum(1 - t * t, 0)
            front = smooth(-0.04, -0.085, y)
            shut[:, 2] -= arc * front * smooth(0.018, 0.005, np.abs(d))
            width = (0.00172 if mom else 0.00154) * (0.82 + 0.18 * span)
            root = smooth(1.35, 0.46, abs(d) / width)
            fold = np.exp(-(((d - 0.005) / 0.0018) ** 2))
            color += front * span * (0.99 * root + 0.17 * fold)
        key = obj.data.shape_keys.key_blocks["眨眼"]
        key.data.foreach_set("co", shut.ravel())
        mask = obj.data.attributes.new(RIM, "FLOAT", "POINT")
        mask.data.foreach_set("value", np.asarray(color, dtype="f"))
    plugs = [shader(mat) for mat in dict.fromkeys(c.data.materials[0] for c in objects)]

    def pose(f, blink):
        # At 12 fps a blink can straddle two frames, leaving a bright
        # slit in both exposures if the eyelids never quite meet.
        close = float(smooth(0.45, 0.78, blink))
        if close and blink < 1:
            for obj in objects:
                keys = obj.data.shape_keys.key_blocks
                keys["眨眼"].value = blink + (1 - blink) * close
                keys["眨眼"].keyframe_insert(data_path="value", frame=f)
                # Extend the existing (1 - blink) suppression to the new
                # contact point. Otherwise gaze can drag the closed seam.
                for name in ("侧看", "抬眼", "睁眼"):
                    if name in keys:
                        keys[name].value *= 1 - close
                        keys[name].keyframe_insert(data_path="value", frame=f)
        for plug in plugs:
            plug.default_value = close
            plug.keyframe_insert(data_path="default_value", frame=f)

    return pose
