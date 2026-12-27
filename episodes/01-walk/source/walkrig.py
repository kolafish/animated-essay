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
from studio import group, key, link, mat
from timeline import CUES, FPS, FRAMES, OPEN_END, OPEN_START

EP = Path(__file__).resolve().parents[1]
ASSET = EP.parents[1] / "assets/portraits/winter-pair.blend"
NAMES = ["01 • 妈妈", "02 • 小孩哥"]


def load_people():
    with bpy.data.libraries.load(str(ASSET), link=False) as (src, dst):
        assert all(n in src.collections for n in NAMES)
        dst.collections = NAMES
    for c in dst.collections:
        bpy.context.scene.collection.children.link(c)
        c.instance_offset = (0, 0, 0)
    return dst.collections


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


def tuck_cuffs(outer, mom):
    # The portrait uses short skin-coloured plugs for the pocket pose.
    # Carry the folded fabric into the opening instead. The boy has separate
    # articulated hands and ribbed inner cuffs that appear as he reaches out.
    for ob in outer.children:
        if ob.name.startswith("腕部 · "):
            ob.hide_render = True
            ob.hide_viewport = True
        if not mom or not ob.name.startswith("袖子 · "):
            continue
        right = ob.name.startswith("袖子 · 右")
        scale = 1.68 / 1506
        me = ob.data
        coords = np.empty((len(me.vertices), 3), dtype="f")
        me.vertices.foreach_get("co", coords.ravel())
        x, _, z = ((coords + np.array(ob.location)) / scale).T
        y = 1518 - z
        # Remove the printed sliver of skin on the turned edge as well.
        pigment = me.attributes["Pigment"]
        weights = np.empty(len(coords), dtype="f")
        pigment.data.foreach_get("value", weights)
        qx, qy = (334, 782) if right else (661, 767)
        dist = np.hypot((x + 490 - qx) / 30, (y - qy) / 22)
        weights *= soft((dist - 0.87) / 0.37)
        pigment.data.foreach_set("value", weights)
        tuck = soft((y - (748 if right else 735)) / (55 if right else 67))
        coords[:, 0] += scale * (55 if right else -44) * tuck
        coords[:, 1] += scale * (62 if right else 54) * tuck**2
        me.vertices.foreach_set("co", coords.ravel())
        me.update()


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


def actor(mom, collection, skin, track=None, rehearse=False):
    root = next(o for o in collection.objects if not o.parent)
    root.location = (0, 0, 0)
    head = find(root.children, "A ·")
    hair = find(head.children, "B ·")
    outer = find(root.children, "C ·")
    lower = find(root.children, "D ·")
    tuck_cuffs(outer, mom)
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
    if not mom:
        fit, gesture = arms(outer, root, bones, skin)
    skeleton = Skeleton(root, bones)
    bind(skeleton)
    if not mom:
        fit(skeleton)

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
        side = 0.016 * tilt + 0.048 * lean
        shift = V((side, 0, -drop + 0.0036 * sin(3.55 * t)))
        angles = (
            0.012 - 0.02 * lean,
            0.014 * lean + 0.009 * tilt,
            0.024 * tilt + 0.041 * lean,
        )
        kpose(torso, f, pivot + shift, angles)
        step(f, t, skeleton, shift, u, walk)
        if not mom:
            turn = Euler(angles).to_matrix()
            gesture(f, t, skeleton, turn, pivot + shift - turn @ pivot)

        def react(f, t, blink, talk, smile, brow, x, z):
            if track and track[f - 1] is not None:
                talk = track[f - 1]
            face(f, t, blink, talk, smile, brow, x, z)

        pitch, bank, yaw = act.expression(f, t, None, react, mom, shift, tilt, lean)
        from performance import eye_line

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
