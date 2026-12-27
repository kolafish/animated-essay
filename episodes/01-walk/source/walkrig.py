"""Bind the approved portrait collections, with independent IK for boots and hands."""

import json
from math import cos, pi, sin
from pathlib import Path

import acting as act
import bpy
import hands as handshape
import numpy as np
from acting import between, distance_time, ease, heading, kpose, loc, rot
from mathutils import Euler
from mathutils import Vector as V
from studio import group, key, link, mat, rgb
from timeline import CUES, FPS, FRAMES, OPEN_END, OPEN_START

EP = Path(__file__).resolve().parents[1]


def load_people():
    from portrait_rig import face_rig

    return face_rig.append_cast()


def point(mom, x, d, y):
    scale = 1.68 / 1506 if mom else 1.434 / 1502
    return V((x - (490 if mom else 489), d, (1518 if mom else 1514) - y)) * scale


def find(children, start):
    return next(x for x in children if x.name.startswith(start))


def soft(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def flex(ob, rig, names, bend, length, *, hem=None):
    """Blend the two bones across a band of cloth spanning the joint."""
    coords = np.empty(3 * len(ob.data.vertices), dtype="f")
    ob.data.vertices.foreach_get("co", coords)
    height = coords[2::3] + ob.location.z
    mix = soft(0.5 + (height - bend) / length)
    influences = (mix, 1.0 - mix)
    if hem is not None:
        # The coat reaches well below the hip joint. Keep the hidden denim
        # with the body, handing it over to the walking leg below the hem.
        follow = soft((hem + 0.018 - height) / 0.12)
        names = (*names, "衣内 · 裤腰")
        influences = (mix * follow, (1.0 - mix) * follow, 1.0 - follow)
    for name, weights in zip(names, influences):
        vg = ob.vertex_groups.new(name=name)
        levels = np.rint(weights * 96).astype("i")
        for level in np.unique(levels):
            if level:
                vg.add(
                    np.nonzero(levels == level)[0].tolist(),
                    float(level / 96),
                    "REPLACE",
                )
    mod = ob.modifiers.new("布料随关节弯曲", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    if hem is None:
        # Keep the down filling round when the bent forearm rotates forward.
        mod.use_deform_preserve_volume = True
        smooth = ob.modifiers.new("肘部 · 绗缝过渡", "SMOOTH")
        smooth.factor = 0.52
        smooth.iterations = 5


class Skeleton:
    def __init__(self, root, bones):
        rig = link(
            root.name + " · 四肢", bpy.data.armatures.new("步行与手势"), parent=root
        )
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        for name, (start, end) in bones.items():
            bone = rig.data.edit_bones.new(name)
            bone.head = start
            bone.tail = end
        bpy.ops.object.mode_set(mode="OBJECT")
        self.obj = rig
        rig.show_in_front = True
        rig.data.display_type = "STICK"
        self.rest = {
            b.name: b.matrix_local.to_3x3().to_quaternion() for b in rig.data.bones
        }
        self.bones = bones
        rig.select_set(False)

    def move(self, f, name, a, b):
        bone = self.obj.pose.bones[name]
        u, v = self.bones[name]
        r = self.rest[name]
        bone.location = r.inverted() @ (a - u)
        bone.rotation_quaternion = r.inverted() @ (v - u).rotation_difference(b - a) @ r
        bone.scale = (1, (b - a).length / (v - u).length, 1)
        for k in ("location", "rotation_quaternion", "scale"):
            key(bone, k, f)


def rest(mom, s):
    if mom:
        ax, ad, theta = (366, 0, 0.208) if s < 0 else (603, 21, 0.654)
        hip = point(True, 383 if s < 0 else 560, 0, 880)
        knee = point(True, 367 if s < 0 else 575, -22 if s < 0 else 2, 1130)
        ankle = point(True, ax, ad, 1371)
    else:
        ax, ad, theta = (338, -39, -0.186) if s < 0 else (538, 50, 0.665)
        hip = point(False, 412 if s < 0 else 565, 0, 927)
        knee = point(False, 380 if s < 0 else 560, -44 if s < 0 else 26, 1162)
        ankle = point(False, ax, ad, 1414)
    return hip, knee, ankle, theta


def elbow_rest(s):
    pts = (
        ((333, 10, 488), (283, -2, 676), (354, -126, 862))
        if s < 0
        else ((631, 9, 486), (693, -5, 690), (662, -114, 860))
    )
    return tuple(point(False, *p) for p in pts)


def walk_foot(t, mom, s, u, walk):
    pace = 1.55 if mom else 1.78
    width = 0.106 if mom else 0.085
    step = (u * pace + (0.20 if mom else 0.73) + (s > 0)) % 2
    inv = rot(-heading(-0.82 * u))
    origin = loc(t, mom)

    def target(relative):
        moment = t + relative / pace
        theta = heading(-0.82 * distance_time(moment, mom))
        return inv @ (loc(moment, mom) + rot(theta) @ V((s * width, 0, 0)) - origin)

    pos = target(0.54 - step)
    roll = 0.0
    if step > 1.09:
        h = (step - 1.09) / 0.91
        pos = pos.lerp(target(2.54 - step), ease(h, 0, 1))
        pos.z = (0.083 if mom else 0.073) * sin(pi * h)
        roll = 0.29 * sin(2 * pi * h) * sin(pi * h)
    pos = V((s * width, s * 0.04, 0)).lerp(pos, walk)
    # Keep just enough clearance to avoid coplanar soles and track.
    pos.z += 0.002 + 0.075 * abs(roll) * walk
    return pos, roll * walk


def legs(mom, root, lower, bones):
    items = []
    hem = point(mom, 0, 0, 997 if mom else 1046).z
    waist = V((0, 0, hem + 0.13))
    tail = V((0, 0, hem))
    bones["衣内 · 裤腰"] = (waist, tail)
    for s, side in ((-1, "右"), (1, "左")):
        boot = group(side + "脚 · 落地", parent=root)
        hip, knee, ankle, theta = rest(mom, s)
        thigh, shin = side + " · 大腿", side + " · 小腿"
        bones[thigh] = (hip, knee)
        bones[shin] = (knee, ankle)
        items.append((s, side, boot, hip, knee, ankle, theta, thigh, shin))

    def bind(skeleton):
        for s, side, boot, hip, knee, ankle, theta, thigh, shin in items:
            for ob in list(lower.children):
                if not ob.name.startswith(side + " · "):
                    continue
                if any(word in ob.name for word in ["裤缝", "长裤", "窄腿", "裤脚"]):
                    flex(ob, skeleton.obj, (thigh, shin), knee.z, 0.17, hem=hem)
                else:
                    ob.parent = boot
                    ob.location -= V((ankle.x, ankle.y, 0))

    def pose(f, t, skeleton, body, u, walk):
        skeleton.move(f, "衣内 · 裤腰", waist + body, tail + body)
        for s, side, boot, hip, knee, ankle, theta, thigh, shin in items:
            pos, roll = walk_foot(t, mom, s, u, walk)
            angle = Euler((roll, 0, s * 0.125 - theta))
            kpose(boot, f, pos, angle)
            heel = pos + angle.to_matrix() @ V((0, 0, ankle.z))
            # Extend the leg inside the hem, leaving a full stride below it.
            pelvis = V(
                (
                    s * (0.092 if mom else 0.075) + body.x * 0.7,
                    0,
                    hip.z + body.z - 0.016,
                )
            )
            L = (hip.z - ankle.z) * 0.5 + 0.005
            mid = act.joint(pelvis, heel, L, V((s * 0.035, -1, 0)))
            skeleton.move(f, thigh, pelvis, mid)
            skeleton.move(f, shin, mid, heel)

    return bind, pose


def pocket_sleeve(ob, right):
    """Turn the last rows of the down sleeve into a straight cuff above the welt."""
    me = ob.data
    scale = 1.68 / 1506
    coords = np.empty((len(me.vertices), 3), dtype="f")
    me.vertices.foreach_get("co", coords.ravel())
    original = coords.copy()
    for ring in np.split(coords, np.flatnonzero(np.diff(coords[:, 2])) + 1):
        center = ring.mean(axis=0)
        y = 1518 - (center[2] + ob.location.z) / scale
        if y < 603:
            continue
        close = ease(y, 675, 765)
        ring[:, :2] = center[:2] + (ring[:, :2] - center[:2]) * (1 - 0.28 * close)
        ring[:, 0] += (74 if right else -59) * scale * ease(y, 638, 779)
        ring[:, 1] += (28 if right else 37) * scale * ease(y, 723, 785)
        # Fold the rolled edge back into the sleeve, leaving a narrow slot
        # between the stitched edge and the lip of the pocket.
        ring[:, 2] += scale * (47 * ease(y, 603, 773) + 0.85 * max(0, y - 765))
    me.vertices.foreach_set("co", coords.ravel())
    pigment = me.attributes["Pigment"]
    weights = np.empty(len(coords), dtype="f")
    pigment.data.foreach_get("value", weights)
    y = 1518 - (original[:, 2] + ob.location.z) / scale
    pigment.data.foreach_set("value", weights * (1 - soft((y - 684) / 56)))
    me.update()
    return original


def tuck_cuffs(outer, mom, skin):
    for ob in outer.children:
        if not ob.name.startswith("腕部 · "):
            continue
        if not mom:
            ob.hide_render = ob.hide_viewport = True
            continue
        # The hand disappears *behind* the flap near row 740 of the coat.
        # Follow its sloping surface with the wrist rather than ending the
        # white sleeve in front of it. The two pockets have different depths.
        right = ob.name.startswith("腕部 · 右")
        me = ob.data
        pts = np.empty((len(me.vertices), 3), dtype="f")
        me.vertices.foreach_get("co", pts.ravel())
        rows = np.split(pts, np.flatnonzero(np.diff(pts[:, 2])) + 1)
        for i, ring in enumerate(rows):
            t = i / (len(rows) - 1)
            y = 695 + 70 * t
            x = 375 + 19 * t if right else 625 - 16 * t
            d = (-121 if right else -96) + 36 * ease(y, 725, 754)
            local = ring - ring.mean(axis=0)
            local[:, 1] += local[:, 0] * (-0.41 if right else 0.76)
            ring[:] = local + np.array(point(True, x, d, y) - ob.location)
        me.vertices.foreach_set("co", pts.ravel())
        tint = me.color_attributes.new(
            name="掌心与指尖", type="FLOAT_COLOR", domain="POINT"
        )
        tint.data.foreach_set(
            "color", np.tile(np.array(rgb("eead8c"), dtype="f"), len(pts))
        )
        ob.active_material = skin
        me.update()
    if mom:
        pocket_sleeve(find(outer.children, "袖子 · 右"), True)


def uncover_pockets(outer):
    # The jacket was photographed with hands in both pockets. Fade those
    # occluded texels into the actual navy fabric on the separate side panels.
    for ob in outer.children:
        if not ob.name.startswith(("藏蓝羽绒", "斜插袋", "袋盖", "袖子")):
            continue
        me = ob.data
        attr = me.attributes["Pigment"]
        xys = np.empty(len(me.vertices) * 3, dtype="f")
        me.vertices.foreach_get("co", xys)
        x, _d, z = ((xys.reshape(-1, 3) + np.array(ob.location)) / (1.434 / 1502)).T
        x += 489
        y = 1514 - z
        w = np.empty(len(x), dtype="f")
        attr.data.foreach_get("value", w)
        if ob.name.startswith("袖子"):
            # Deep shadows baked into the resting arm turn into black bands
            # once the elbow moves. Let the quilted mesh cast its own shade.
            w *= (1.0 - 0.86 * soft((y - 483) / 70)) * (1.0 - soft((y - 814) / 32))
        else:
            edge = soft((390 - x) / 54) + soft((x - 594) / 55)
            w *= 1 - soft((y - 570) / 200) * soft((969 - y) / 55) * edge
            w *= 1 - soft((y - 796) / 37) * soft((945 - y) / 31) * (
                soft((424 - x) / 42) + soft((x - 565) / 55)
            )
        attr.data.foreach_set("value", w)


def arms(outer, root, bones, skin):
    uncover_pockets(outer)
    hands = []
    for s, side in ((-1, "右"), (1, "左")):
        shoulder, elbow, wrist = elbow_rest(s)
        upper, lower = side + " · 上臂", side + " · 前臂"
        bones[upper] = (shoulder, elbow)
        bones[lower] = (elbow, wrist)
        sleeve = find(outer.children, "袖子 · " + side)
        hand, gesture = handshape.rig(root, s, skin)
        # Sleeve volume extends slightly past the wrist. A rounded knit cuff
        # follows the forearm as the palm leaves the pocket.
        cuff = group(side + " · 袖口", parent=root)
        knit = act.lathe(
            "罗纹袖口",
            [
                (-0.059, 0.032, 0.029),
                (-0.044, 0.040, 0.036),
                (-0.029, 0.039, 0.035),
                (-0.021, 0.037, 0.032),
                (-0.014, 0.036, 0.030),
                (-0.004, 0.035, 0.028),
                (-0.002, 0.036, 0.029),
                (0.000, 0.036, 0.029),
                (0.002, 0.034, 0.028),
                (0.002, 0.029, 0.021),
                (-0.003, 0.027, 0.020),
            ],
            mat("深蓝罗纹", "24263a"),
            cuff,
            144,
            1,
        )
        for vi, vert in enumerate(knit.data.vertices):
            rib = 1 + (0.016 if vi // 144 in range(1, 6) else 0.003) * cos(vi * pi / 2)
            vert.co.x *= rib
            vert.co.y *= rib
        knit.data.update()
        hands.append(
            (s, shoulder, elbow, wrist, upper, lower, sleeve, hand, gesture, cuff)
        )

    def bind(skeleton):
        for s, shoulder, elbow, wrist, upper, lower, sleeve, *_ in hands:
            sleeve.parent = root
            flex(sleeve, skeleton.obj, (upper, lower), elbow.z, 0.235)

    def pose(f, t, skeleton, rotation, offset):
        lift = between(t, 11.68, 12.67, 24.21, 25.10)
        again = ease(t, 39.31, 40.05)
        cues = (13.0, 16.0, 19.0, 21.45)
        count = [ease(t, q - 0.35, q - 0.035) for q in cues]
        fifth = ease(t, OPEN_START, OPEN_END)
        # Slow the accompanying wrist movement, too, leaving the elbow planted.
        hand_time = t - 0.75 * max(0.0, min(t, 42.25) - 40.0)
        touch = sum(between(t, q - 0.18, q + 0.015, q + 0.145, q + 0.41) for q in cues)
        recoil = sum(between(t, q + 0.13, q + 0.38, q + 0.42, q + 0.67) for q in cues)
        show_size = 1.045
        breath = sin(hand_time * 4)
        raised = V(
            (
                0.073 + 0.169 * again + 0.005 * breath,
                -0.280 - 0.039 * again + 0.007 * touch,
                0.824 + 0.154 * again + 0.005 * breath - 0.003 * touch,
            )
        )
        show = (
            0.18 - 0.08 * again + 0.025 * breath - 0.039 * fifth,
            -0.085 + 0.14 * again - 0.055 * fifth - 0.027 * touch - 0.095 * recoil,
            -0.14
            + 0.043 * sin(2.1 * hand_time)
            + 0.17 * again
            - 0.52 * between(t, 39.78, 40.23, 42.04, 42.55)
            - 0.048 * fifth,
        )
        orient = Euler(show).to_matrix()
        # Curl the unused fingers into the palm. Release the thumb only
        # when the mother mentions the fifth project.
        curl = [(1 - fifth) * (0.965 - 0.115 * count[3]), *(1 - v for v in count)]
        for (
            s,
            shoulder,
            elbow,
            wrist,
            upper,
            lower,
            sleeve,
            hand,
            gesture,
            cuff,
        ) in hands:
            amount = lift + (again if s > 0 else 0)
            if s > 0:
                target = raised
                angles = show
                gesture(f, curl)
                # Sample the actual thumb arc even during a seven-tick release.
                half = t + 0.5 / FPS
                if OPEN_START <= half < OPEN_END:
                    bend = 0.85 * (1 - ease(half, OPEN_START, OPEN_END))
                    gesture(f + 0.5, [bend, *curl[1:]])
            else:
                pad = handshape.pad(0)
                for j, q in enumerate(cues[1:], start=1):
                    pad = pad.lerp(handshape.pad(j), ease(t, q - 0.73, q - 0.16))
                contact = raised + orient @ pad * show_size
                away = 1 - touch
                contact += V(
                    (
                        -0.062 * away - 0.008 * recoil - 0.002,
                        -0.007 - 0.041 * away,
                        -0.020 * away + 0.012 * recoil,
                    )
                )
                point = Euler(
                    (
                        -0.21 + 0.25 * touch,
                        1.115 + 0.11 * touch + 0.05 * recoil,
                        -0.027 + 0.06 * touch,
                    )
                ).to_matrix()
                angles = (point @ act.rot(-0.64 - 0.09 * away)).to_euler()
                target = (
                    contact
                    - Euler(angles).to_matrix() @ handshape.fingertip() * show_size
                )
                gesture(
                    f,
                    [
                        0.66,
                        0.47 * (1 - ease(t, 12.05, 12.70)) + 0.055 * away,
                        0.845,
                        0.913,
                        0.955,
                    ],
                )
            # Bring the wrist up in a shallow arc so fingers clear the parka.
            angles = tuple(
                a * amount + b * (1 - amount)
                for a, b in zip(angles, (1.6, -0.35 * s, -0.60 * s))
            )
            move = lambda p: rotation @ p + offset
            a = move(shoulder)
            b = move(wrist).lerp(move(target), amount) + V(
                (0.016 * s, -0.106, -0.053)
            ) * sin(pi * amount)
            e = act.joint(a, b, 0.201, V((s * 0.82, 0.10, -1)))
            e = move(elbow).lerp(e, amount)
            skeleton.move(f, upper, a, e)
            axis = Euler(angles).to_matrix().col[2]
            sleeve_end = b - ((b - e).normalized() * 0.023 + axis * 0.030) * amount
            skeleton.move(f, lower, e, sleeve_end)
            sz = 0.0001 + 0.9999 * ease(amount, 0.015, 0.38)
            kpose(cuff, f, b, angles, (sz,) * 3)
            palm = b
            kpose(hand, f, palm, angles, (show_size * sz,) * 3)

    return bind, pose


def confession(outer, root, bones, skin):
    """A small gap between finger and thumb on 还有一个更新的呢."""
    shoulder = point(True, 641, 8, 450)
    elbow = point(True, 666, 4, 618)
    wrist = point(True, 610, -43, 781)
    upper, lower = "左 · 上臂", "左 · 前臂"
    bones[upper] = (shoulder, elbow)
    bones[lower] = (elbow, wrist)
    sleeve = find(outer.children, "袖子 · 左")
    rest_wrist = find(outer.children, "腕部 · 左")
    rows = pocket_sleeve(sleeve, False)
    # Release the fold in the tucked sleeve. In the raised pose the fabric
    # runs along the forearm, with each ring normal to the bone.
    sleeve.shape_key_add(name="插兜")
    release = sleeve.shape_key_add(name="抽手 · 展袖")
    axis = wrist - elbow
    align = np.array(V((0, 0, -1)).rotation_difference(axis).to_matrix()).T
    length = rows[:, 2].min() + sleeve.location.z - elbow.z
    for ring in np.split(rows, np.flatnonzero(np.diff(rows[:, 2])) + 1):
        center = ring.mean(axis=0)
        depth = (center[2] + sleeve.location.z - elbow.z) / length
        if depth > 0:
            target = elbow.lerp(wrist, depth) - sleeve.location
            flat = (ring - center) @ align
            ring += ease(depth, 0, 0.36) * (flat + np.array(target) - ring)
    release.data.foreach_set("co", rows.ravel())
    hand, fingers = handshape.rig(root, 1, skin, name="左手 · 一点点")
    cuff = act.lathe(
        "左腕 · 羊毛内袖",
        [
            (-0.082, 0.027, 0.025),
            (-0.060, 0.040, 0.037),
            (-0.036, 0.038, 0.035),
            (-0.016, 0.036, 0.031),
            (-0.006, 0.036, 0.031),
            (-0.002, 0.034, 0.028),
            (-0.003, 0.025, 0.017),
        ],
        sleeve.active_material,
        root,
        48,
        1,
    )
    knit = cuff.data.attributes.new("Quilting", "FLOAT", "POINT")
    knit.data.foreach_set("value", np.full(len(cuff.data.vertices), 0.90, dtype="f"))

    def bind(skeleton):
        sleeve.parent = root
        flex(sleeve, skeleton.obj, (upper, lower), elbow.z, 0.204)

    def pose(f, t, skeleton, rotation, offset):
        # Clear the pocket, hesitate, then narrow the gap on 更新.
        lift = between(t, 32.30, 33.53, 35.13, 35.94)
        release.value = ease(lift, 0, 0.48)
        key(release, "value", f)
        # A small preparation, one downward accent on 更新 (frame 415)
        # and a slower rebound. Let the wrist lead the fingertip by a frame.
        pinch = between(t, 33.52, 34.12, 34.93, 35.48)
        prep = between(t, 33.80, 34.19, 34.22, 34.46)
        tap = between(t, 34.22, 34.44, 34.49, 34.84)
        point_beat = between(t, 34.30, 34.50, 34.54, 34.80)
        relax = ease(t, 34.80, 35.21)
        settle = between(t, 33.39, 33.72, 33.93, 34.30)
        target = V(
            (
                0.220 + 0.010 * pinch + 0.006 * tap,
                -0.248 - 0.008 * prep + 0.006 * tap,
                1.218 - 0.012 * settle + 0.005 * prep - 0.010 * tap - 0.005 * relax,
            )
        )
        arc = sin(pi * lift)
        a = rotation @ shoulder + offset
        # Enter and leave on the right of the caption, then fold in toward
        # the collar. Keep the elbow close while clearing the pocket.
        outward = 0.052 + 0.134 * ease(lift, 0.42, 0.80)
        b = wrist.lerp(target, lift) + V((outward, -0.130, -0.040)) * arc
        b = rotation @ b + offset
        joint = act.joint(a, b, 0.223, V((0.32, -0.14, -1)))
        e = (rotation @ elbow + offset).lerp(joint, lift)
        forearm = (b - e).normalized()
        skeleton.move(f, upper, a, e)
        skeleton.move(f, lower, e, b - 0.036 * forearm * lift)
        rest_wrist.hide_render = rest_wrist.hide_viewport = lift > 0
        key(rest_wrist, "hide_render", f)
        key(rest_wrist, "hide_viewport", f)
        for obj in (hand, cuff):
            obj.hide_render = obj.hide_viewport = lift == 0
            key(obj, "hide_render", f)
            key(obj, "hide_viewport", f)
        if not lift:
            return

        # The wrist follows the forearm through the reach. Only turn the
        # pinch in profile once it is high enough to clear the jacket.
        angles = Euler(
            (
                -0.11 + 0.09 * pinch + 0.11 * tap - 0.05 * relax,
                -0.04 + 0.06 * prep - 0.12 * tap - 0.05 * relax,
                2.62 - 0.13 * pinch + 0.05 * prep - 0.09 * tap,
            )
        )
        show = rotation @ angles.to_matrix()
        tip = (rotation @ V((-0.42, 0.26, -0.87))).lerp(forearm, ease(lift, 0.1, 0.48))
        direction = tip.lerp(show.col[2], ease(lift, 0.42, 0.95))
        orient = show.col[2].rotation_difference(direction).to_matrix() @ show
        kpose(hand, f, b, orient.to_euler("XYZ", hand.rotation_euler))
        cuff_axis = forearm.to_track_quat("Z", "Y")
        kpose(cuff, f, b, cuff_axis.to_euler("XYZ", cuff.rotation_euler))
        index = 0.32 + 0.029 * pinch - 0.042 * prep + 0.073 * point_beat + 0.035 * relax
        fingers(f, [0.50 + 0.025 * pinch, index, 0.87 + 0.03 * tap, 0.92, 0.97])

    return bind, pose


def drape(hair, outer):
    """Let only the roots follow the head, with the lengths resting on the hood."""
    bpy.context.view_layer.update()
    rest = outer.matrix_world.inverted()
    for strand in hair.children:
        if not strand.name.startswith(("后发 · ", "长发 · ")):
            continue
        coords = np.empty((len(strand.data.vertices), 3), dtype="f")
        strand.data.vertices.foreach_get("co", coords.ravel())
        height = coords[:, 2] + strand.location.z
        # Start below the lobes so turning never draws hair across an ear.
        # The hood rises to 84 mm below the head pivot.
        weight = np.rint(100 * soft((-0.006 - height) / 0.090)).astype(int)
        group = strand.vertex_groups.new(name="搭肩")
        for level in np.unique(weight):
            if level:
                ids = np.flatnonzero(weight == level).tolist()
                group.add(ids, int(level) / 100, "REPLACE")
        hold = strand.modifiers.new("随帽摆动", "HOOK")
        hold.object = outer
        hold.vertex_group = group.name
        hold.falloff_type = "NONE"
        hold.matrix_inverse = rest @ strand.matrix_world


def actor(mom, collection, skin, track=None, rehearse=False):
    from performance import eye_line, inspiration

    root = next(o for o in collection.objects if not o.parent)
    root.location = (0, 0, 0)
    head = find(root.children, "A ·")
    # Release the portrait's weight shift before binding the walking boots.
    from portrait_rig import face_rig

    face_rig.rest_pose(head)
    hair = find(head.children, "B ·")
    outer = find(root.children, "C ·")
    lower = find(root.children, "D ·")
    tuck_cuffs(outer, mom, skin)
    if rehearse:
        face = lambda *args: None
    else:
        import expressions

        face = expressions.build(mom, head)
    neck = head.location.copy()
    waist = 0.892 if mom else 0.71
    pivot = V((0, 0, waist))
    torso = group("呼吸与重心", parent=root)
    torso.location = pivot
    outer.parent = torso
    outer.location = -pivot
    head.parent = torso
    head.location = neck - pivot
    bones = {}
    bind, step = legs(mom, root, lower, bones)
    fit, gesture = (confession if mom else arms)(outer, root, bones, skin)
    skeleton = Skeleton(root, bones)
    bind(skeleton)
    fit(skeleton)
    if mom:
        drape(hair, outer)

    def pose(f, t):
        u = distance_time(t, mom)
        ang = heading(-0.82 * u)
        kpose(root, f, loc(t, mom), (0, 0, ang))
        end = 40.1 if mom else 39.3
        walk = 1.0 - ease(t, end - 0.47, end)
        phase = pi * (u * (1.55 if mom else 1.78) + (0.20 if mom else 0.73))
        tilt = sin(phase) * walk
        drop = 0.012 * walk * cos(phase * 2)
        lean = (
            between(t, 7.6, 9.4, 11, 12.2) + between(t, 32, 33.4, 39, 40) if mom else 0
        )
        settle = ease(t, end - 0.43, end + 0.28)
        side = 0.016 * tilt + 0.048 * lean + (-0.025 if mom else 0.021) * settle
        shift = V((side, 0, -drop + 0.0036 * sin(3.55 * t)))
        angles = (
            0.012 - 0.02 * lean + (0 if mom else 0.026),
            0.014 * lean + 0.009 * tilt + (0.033 if mom else -0.024) * settle,
            0.024 * tilt + 0.041 * lean,
        )
        if mom:
            pride, _, chin = inspiration(t)
            # Straighten through the chest as the idea takes shape. Keep the
            # boots on their existing walk cycle and the hands in the pockets.
            shift.z += 0.006 * pride + 0.003 * chin
            angles = (
                angles[0] - 0.020 * pride - 0.011 * chin,
                angles[1] - 0.015 * pride,
                angles[2] - 0.037 * chin,
            )
        kpose(torso, f, pivot + shift, angles)
        step(f, t, skeleton, shift, u, walk)
        turn = Euler(angles).to_matrix()
        gesture(f, t, skeleton, turn, pivot + shift - turn @ pivot)

        def react(f, t, blink, talk, smile, brow, x, z):
            if track and track[f - 1] is not None:
                talk = track[f - 1]
            face(f, t, blink, talk, smile, brow, x, z)

        pitch, bank, yaw = act.expression(f, t, None, react, mom, shift, tilt, lean)
        pitch, yaw = eye_line(t, mom, pitch, yaw)
        nod = 0.012 * sin(phase * 2 - 0.72) * walk + 0.032 * sin(
            (t - 25) * 7
        ) * between(t, 24.7, 25.1, 26.3, 27) * (not mom)
        # The original head pivot sits above the collar. A small compensating
        # displacement lets the chin rotate without crushing the fleece.
        spin = Euler((pitch * 0.74 + nod, bank * 0.42, yaw * 0.80))
        transport = V((0, 0.011, 0.039))
        kpose(head, f, neck - pivot + spin.to_matrix() @ transport - transport, spin)
        if mom:
            kpose(
                hair,
                f,
                angles=(
                    0.012 * sin(phase * 2 - 0.59) * walk,
                    0.014 * sin(phase - 0.55) * walk,
                    -0.035 * tilt - 0.08 * yaw,
                ),
            )

    return pose


def mouth_track(mom):
    path = EP / "audio" / "mouth.json"
    if mom and not path.is_file():
        path = EP / "audio" / "mom-mouth.json"
    if not path.is_file():
        return None
    entries = json.loads(path.read_text())
    assert len(entries) == FRAMES
    # Anticipate vowels by a fraction of a frame while preserving stops.
    # Pure RMS on held frames makes the chin rattle between adjacent vowels.
    raw = np.array(entries, dtype=float)
    connected = np.convolve(raw, (0.19, 0.68, 0.13), mode="same")
    entries = np.where(raw < 0.035, 0, connected)
    return [
        float(value)
        if any(a <= i / FPS < b and (who == "mom") == mom for a, b, who, _ in CUES)
        else None
        for i, value in enumerate(entries)
    ]
