"""Build the editable Blender scene. Run in an environment with bpy installed."""

import argparse
from pathlib import Path

import acting
import birds
import bpy
import park
from mathutils import Vector as V
from studio import key, link, rgb
from timeline import (
    BOY_CLOSE,
    FPS,
    FRAMES,
    HAND_IN,
    HAND_OUT,
    MOTHER_CLOSE,
    PAIRED_PROFILES,
    TITLE,
)

EP = Path(__file__).resolve().parents[1]
FILE = EP / "winter-walk.blend"

SHOTS = (
    (0, "草籽"),
    (1.25, "冬天的奥森"),
    (4.25, "被发现了"),
    (6, "怎么知道的"),
    (8.75, "又偷看手机"),
    (11.75, "你看啊"),
    (13.1, "第一个 · Pawtale"),
    (16, "第二个 · 老余口述"),
    (19.1, "第三个 · Life Mem App"),
    (21.45, "第四个 · 海马卷卷"),
    (24.58, "坚持一下"),
    (27.5, "半途而废"),
    (30, "乌鸦"),
    (31.58, "其实"),
    (35.92, "生活小剧场"),
    (39.33, "第五个"),
    (HAND_IN, "四根 · 停一拍再弹开拇指"),
    (HAND_OUT, "抬眼看妈妈"),
    (TITLE, "又是被小孩哥数落的一天"),
)


def view(t):
    # Offsets are expressed in the moving frame of the curved running track.
    if t < 1.25:
        return V((-1.62, -1.1, 0.47)), V((-2.95, 0.70, 0.18)), 51
    if 30 <= t < 31.58:
        return V((0.15, -26.17, 2.78)), V((-1.1, -24.9, 2.71)), 72
    center = (acting.loc(t, True) + acting.loc(t, False)) * 0.5
    turn = acting.rot(acting.heading(-0.82 * acting.distance_time(t, False)))

    def shot(x, d, h, dest, z, lens=56, y=0.0):
        return center + turn @ V((x, -d, h)), center + turn @ V((dest, y, z)), lens

    if t < 4.25:
        a = acting.ease(t, 1.25, 4.25)
        return shot(0.65 - 0.60 * a, 6.0 - 0.62 * a, 1.02 + 0.14 * a, 0.04, 0.97, 47)
    if t < 6:
        return shot(-0.72, 2.68 - 0.13 * (t - 4.25), 1.60, -0.81, 1.57, 57)
    if t < 8.75:
        return shot(0.34, 2.28, 1.35, -0.448, 1.56, 60)
    if t < 11.75:
        return shot(0.31, 4.04 - 0.07 * (t - 8.75), 1.29, 0.0, 1.30, 57)
    if t < 15.67:
        return shot(0.64, 3.10 - 0.06 * (t - 11.75), 1.13, 0.605, 1.03, 55)
    if t < 17:
        return shot(0.675, 1.67, 1.62, 0.588, 0.790, 72, -0.32)
    if t < 18.75:
        return shot(1.12, 3.11, 1.18, 0.62, 1.046, 56)
    if t < 21.25:
        return shot(-0.45, 4.44, 1.29, 0.33, 1.24, 55)
    if t < 24.58:
        a = acting.ease(t, 21.25, 24.58)
        return shot(
            0.75 - 0.59 * a, 3.16 - 0.12 * a, 1.16 + 0.15 * a, 0.60, 1.04 + 0.04 * a, 56
        )
    if t < 27.5:
        return shot(-0.76, 2.03, 1.55, 0.35, 1.12, 62)
    if t < 30:
        return shot(0.57, 3.70, 1.13, -0.02, 1.33, 54)
    if t < 35.92:
        a = acting.ease(t, 31.58, 35.92)
        return shot(0.18, 2.35 - 0.16 * a, 1.36, -0.456, 1.555, 59)
    if t < 39.33:
        return shot(0.32, 4.05, 1.41, 0, 1.28, 56)
    if t < TITLE:
        return shot(0.78, 2.46, 1.24, 0.61, 1.10, 63, 0.28)
    return shot(0.48, 5.75 + 0.05 * (t - TITLE), 1.12, 0.905, 0.94, 47)


def shader(tree):
    def node(kind, x, y, **props):
        obj = tree.nodes.new("ShaderNode" + kind)
        obj.location = (x, y)
        for name, value in props.items():
            setattr(obj, name, value)
        return obj

    return node, tree.links.new


def forage_focus(camera):
    camera.dof.use_dof = True
    camera.dof.aperture_fstop = 4.5
    camera.dof.aperture_blades = 8
    camera.dof.focus_distance = 2.09


def lighting(scene):
    scene.world = bpy.data.worlds.new("北京 · 晴")
    world = scene.world
    world.cycles.sampling_method = "NONE"
    w = world.node_tree
    w.nodes.clear()
    node, wire = shader(w)
    coord = node("TexCoord", -970, 100)
    z = node("SeparateXYZ", -755, 100)
    wire(coord.outputs["Normal"], z.inputs[0])
    height = node("MapRange", -545, 100)
    wire(z.outputs[2], height.inputs[0])
    height.inputs[1].default_value = 0.0
    height.inputs[2].default_value = -0.225
    mix = node("MixRGB", -280, 100)
    wire(height.outputs[0], mix.inputs[0])
    mix.inputs[1].default_value = rgb("fffae7")
    mix.inputs[2].default_value = rgb("8cc6fa")
    bg = node("Background", -50, 100)
    wire(mix.outputs[0], bg.inputs[0])
    wire(node("LightPath", -260, -210).outputs[0], bg.inputs[1])
    wire(bg.outputs[0], node("OutputWorld", 200, 100).inputs[0])
    sun = bpy.data.lights.new("低角度冬阳", "SUN")
    sun.energy = 3.42
    sun.color = (1.0, 0.79, 0.585)
    sun.angle = 0.0
    link("冬阳", sun, (0, 0, 6)).rotation_euler = (
        V((0.81, 0.75, -1.0)).to_track_quat("-Z", "Y").to_euler()
    )

    for m in bpy.data.materials:
        if not m.users or m.name.startswith(
            ("Corvid · ", "Bark · ", "Songbird · ", "Meadow · ", "Feeding · ")
        ):
            continue
        tree = m.node_tree
        tree.nodes.clear()
        node, wire = shader(tree)
        color = tuple(m.diffuse_color)
        park_mat = m.name.startswith("Park ")
        skin = m.name.split(".")[0] in ("Skin", "Tan", "Cheeks", "Inner ear")
        if not park_mat:
            # Keeping part of the directional fill independent of the park's
            # moving shadows protects the tiny faces from strobing.
            part = 0.3 if skin else 0.48
            fill_color = (1.04, 0.98, 0.98) if skin else (0.97, 0.98, 1.035)
        else:
            part = 1.0
            fill_color = (0.69, 0.89, 1.27)
        # Warm directional shadows, cool sky fill, blue aerial perspective.
        geo = node("NewGeometry", -1210, 200)
        dot = node("VectorMath", -1000, 200, operation="DOT_PRODUCT")
        wire(geo.outputs["Normal"], dot.inputs[0])
        dot.inputs[1].default_value = (
            (0.42, -0.4, 0.8) if park_mat else (-0.4, -0.56, 0.77)
        )
        coeff = node("Math", -785, 200, operation="MULTIPLY_ADD")
        wire(dot.outputs["Value"], coeff.inputs[0])
        coeff.inputs[1].default_value = 0.245 if park_mat else 0.34
        coeff.inputs[2].default_value = 0.365 if park_mat else 0.695 if skin else 0.61
        fill = node("VectorMath", -555, 200, operation="SCALE")
        fill.inputs[0].default_value = tuple(c * k for c, k in zip(color, fill_color))
        wire(coeff.outputs[0], fill.inputs["Scale"])
        dist = node("CameraData", -1000, -230)
        mist = node("MapRange", -785, -225)
        wire(dist.outputs["View Distance"], mist.inputs[0])
        mist.inputs[1].default_value = 5.8
        mist.inputs[2].default_value = 35
        mist.inputs[4].default_value = 0.62
        sky = node("MixRGB", -300, 225)
        wire(mist.outputs[0], sky.inputs[0])
        wire(fill.outputs[0], sky.inputs[1])
        sky.inputs[2].default_value = rgb("bcdaf6")
        light = node("Emission", -70, 225)
        wire(node("LightPath", -290, 640).outputs[0], light.inputs[1])
        wire(sky.outputs[0], light.inputs[0])
        base = node("MixRGB", -300, -50)
        wire(mist.outputs[0], base.inputs[0])
        base.inputs[1].default_value = tuple(c * part for c in color[:3]) + (1.0,)
        base.inputs[2].default_value = (0, 0, 0, 1)
        keylight = node("BsdfDiffuse", -70, -50)
        wire(base.outputs[0], keylight.inputs[0])
        add = node("AddShader", 180, 100)
        wire(light.outputs[0], add.inputs[0])
        wire(keylight.outputs[0], add.inputs[1])
        wire(add.outputs[0], node("OutputMaterial", 380, 100).inputs[0])
        m.cycles.emission_sampling = "NONE"


def set_scene(frames, width, samples, cast=None, camera=view):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.name = "01 · 冬天的奥森"
    s.frame_start, s.frame_end = 1, FRAMES
    r = s.render
    r.fps = FPS
    r.resolution_x, r.resolution_y = width, width * 9 // 16
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 12
    r.engine = "CYCLES"
    r.use_persistent_data = True
    s.cycles.use_auto_tile = False
    s.cycles.samples = samples
    s.cycles.max_bounces = 0
    s.cycles.light_sampling_threshold = 0.0
    s.cycles.use_light_tree = False
    s.cycles.diffuse_bounces = 0
    s.cycles.min_light_bounces = 0
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.render.filepath = "//frames/f"
    park.build()
    # Keep the lamps in the establishing shot. They cross the child's hair
    # in the two-shots and the space reserved for the closing title.
    if cast is not None:
        fixtures = bpy.data.objects["奥森 · 路牌与路灯"]
        portraits = (*MOTHER_CLOSE, *BOY_CLOSE, *PAIRED_PROFILES)
        changes = {1, round(TITLE * FPS) + 1}
        for shot in portraits:
            changes.update((shot.start, shot.stop))
        for f in sorted(changes):
            fixtures.hide_render = f > TITLE * FPS or any(
                f in shot for shot in portraits
            )
            key(fixtures, "hide_render", f)

    def collection(name):
        c = bpy.data.collections.new(name)
        s.collection.children.link(c)
        bpy.context.view_layer.active_layer_collection = (
            bpy.context.view_layer.layer_collection.children[c.name]
        )

    collection("林间的鸟")
    birds.build(FPS)
    if cast is None:
        collection("妈妈 · 白色羽绒服")
        mom = acting.make(True)
        collection("小孩哥 · 藏蓝羽绒服")
        boy = acting.make(False)
    else:
        from studio import mat

        mat("深蓝罗纹", "24263a").use_fake_user = True
        mat("手 · 暖肤色", "efa782").use_fake_user = True
    collection("镜头与阳光")
    cam = link("主机位", bpy.data.cameras.new("奥森 · 跟拍"))
    cam.data.clip_start = 0.02
    cam.data.clip_end = 200
    cam.data.sensor_width = 36
    s.camera = cam
    lighting(s)
    if cast is not None:
        from breath import exhale, world_point

        mom, boy = cast(s)
        heads = {o["角色"]: o for o in s.objects if "黏土脸版本" in o}
        eyes = {
            role: [obj for obj in head.children if obj.get("组件") == "眼球 · 转动"]
            for role, head in heads.items()
        }
        bpy.context.view_layer.active_layer_collection = (
            bpy.context.view_layer.layer_collection.children["镜头与阳光"]
        )
    for start, title in SHOTS:
        s.timeline_markers.new(title, frame=1 + round(start * FPS))
    for f in frames:
        t = (f - 1) / FPS
        mom(f, t)
        boy(f, t)
        eye, target, focal = camera(t)
        cam.location = eye
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = focal
        key(cam, "location", f)
        key(cam, "rotation_euler", f)
        key(cam.data, "lens", f)
        if cast is not None:
            # Soften the key where the swept fringe crosses her cheek.
            exhale(heads, shader, f)
            sun = bpy.data.lights["低角度冬阳"]
            sun.angle = (
                0.24
                if any(f in r for r in MOTHER_CLOSE)
                else (
                    0.095
                    if t < 1.25
                    else 0.0
                    if 30 <= t < 31.58 or HAND_IN <= t < HAND_OUT
                    else 0.089
                )
            )
            key(sun, "angle", f)
            close = HAND_IN <= t < HAND_OUT
            dof = cam.data.dof
            crow = 30 <= t < 31.58
            mother = any(f in shot for shot in MOTHER_CLOSE)
            child = any(f in shot for shot in BOY_CLOSE)
            dof.aperture_blades = 8
            dof.use_dof = close or focal >= 54 or t >= TITLE
            distance = (target - eye).length
            if t < 1.25:
                forage_focus(cam.data)
            elif crow or close or t >= TITLE:
                dof.aperture_fstop = 6.0 if crow else 6.7 if close else 1.8
                dof.focus_distance = distance - (
                    0.027 if crow else 0.007 if close else 0.07
                )
            elif mother or child:
                # Project the centre of the two corneas onto the optical axis.
                # Recalculate after the actor pose, including torso and head tilt.
                axis = (target - eye).normalized()
                pair = eyes["mom" if mother else "boy"]
                depths = [
                    (world_point(o, V((0, -0.04, 0))) - eye).dot(axis) for o in pair
                ]
                dof.focus_distance = sum(depths) / len(depths)
                hands = 142 <= f <= 295 or 380 <= f <= 432 or f >= 473
                dof.aperture_fstop = 4.0 if hands else 3.0
            else:
                dof.aperture_fstop = 5.0
                dof.focus_distance = distance - 0.075
            key(dof, "use_dof", f)
            key(dof, "aperture_fstop", f)
            key(dof, "focus_distance", f)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
    s.frame_set(31)
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--test", nargs="+", type=int)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--metal", action="store_true")
    p.add_argument("--render", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--span", type=int, nargs=2)
    a = p.parse_args()
    frames = range(1, FRAMES + 1)
    for folder in ["cache", "frames"]:
        (EP / folder).mkdir(exist_ok=True)
    if a.resume:
        bpy.ops.wm.open_mainfile(filepath=str(FILE))
        s = bpy.context.scene
    else:
        s = set_scene(a.test or frames, a.width, a.samples)
        if not a.test:
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
    if a.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        for dev in devices:
            dev.use = dev.type == "METAL"
            print(dev.name, dev.use)
        if any(dev.use for dev in devices):
            s.cycles.device = "GPU"
    if a.test:
        for f in a.test:
            s.frame_set(f)
            s.render.filepath = str(EP / "cache" / f"test{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    elif a.render or a.resume:
        if a.span:
            s.frame_start, s.frame_end = a.span
        s.render.filepath = str(EP / "frames" / "f")
        s.render.use_overwrite = not a.resume or bool(a.span)
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
