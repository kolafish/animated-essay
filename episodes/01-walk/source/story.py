"""The portrait cast in Winter at Olympic Forest Park, shot on the original set."""

import argparse
from pathlib import Path

import acting
import bpy
import film
import walkrig
import winterlight
from mathutils import Vector as V
from studio import mat
from timeline import (
    FRAMES,
    HAND_FRAMES,
    HAND_IN,
    HAND_OUT,
    TITLE,
    render_ranges,
)

EP = Path(__file__).resolve().parents[1]
FILE = EP / "aosen.blend"
FRAMES_DIR = EP / "frames" / "aosen"
CHECK = EP / "cache" / "aosen"


def portraits(s):
    cast = walkrig.load_people()
    s.view_settings.view_transform = "Standard"
    s.cycles.use_denoising = True
    s.cycles.denoising_use_gpu = True
    s.cycles.denoising_quality = "BALANCED"
    s.cycles.denoising_prefilter = "ACCURATE"
    winterlight.groom()
    for m in bpy.data.materials:
        if m.name.startswith(("M • ", "B • ")):
            winterlight.portrait(m)
    hand = mat("手 · 暖肤色", "efa782")
    tree = hand.node_tree
    tree.nodes.clear()
    node, wire = film.shader(tree)
    # Soft, peach-toned knuckles, pale nails and a warm bounce in the creases.
    color = node("VertexColor", -1060, 520, layer_name="掌心与指尖")
    geo = node("NewGeometry", -1050, 230)
    dot = node("VectorMath", -855, 230, operation="DOT_PRODUCT")
    wire(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = (-0.43, -0.64, 0.63)
    shade = node("Math", -640, 230, operation="MULTIPLY_ADD")
    wire(dot.outputs["Value"], shade.inputs[0])
    shade.inputs[1].default_value = 0.355
    shade.inputs[2].default_value = 0.671
    occ = node("AmbientOcclusion", -800, -50)
    occ.samples = 10
    occ.inputs["Distance"].default_value = 0.024
    curve = node("MixRGB", -455, 70)
    wire(occ.outputs["AO"], curve.inputs[0])
    curve.inputs[1].default_value = (0.74, 0.52, 0.42, 1)
    curve.inputs[2].default_value = (1, 1, 1, 1)
    pigment = node("VectorMath", -215, 420, operation="MULTIPLY")
    from palm import detail

    tint, normal = detail(node, wire, color.outputs[0], geo.outputs["Normal"])
    wire(normal, dot.inputs[0])
    wire(tint, pigment.inputs[0])
    wire(curve.outputs[0], pigment.inputs[1])
    soft = node("Emission", 30, 390)
    wire(pigment.outputs[0], soft.inputs[0])
    wire(shade.outputs[0], soft.inputs[1])
    spot = node("VectorMath", -120, 100, operation="SCALE")
    wire(pigment.outputs[0], spot.inputs[0])
    spot.inputs["Scale"].default_value = 0.105
    direct = node("BsdfDiffuse", 120, 135)
    wire(spot.outputs[0], direct.inputs[0])
    wire(normal, direct.inputs["Normal"])
    both = node("AddShader", 380, 290)
    wire(soft.outputs[0], both.inputs[0])
    wire(direct.outputs[0], both.inputs[1])
    wire(both.outputs[0], node("OutputMaterial", 570, 300).inputs[0])
    hand.cycles.emission_sampling = "NONE"
    actors = []
    for mom, col in zip((True, False), cast):
        bpy.context.view_layer.active_layer_collection = (
            bpy.context.view_layer.layer_collection.children[col.name]
        )
        actors.append(
            walkrig.actor(
                mom, col, mat("手 · 暖肤色", "efa782"), walkrig.mouth_track(mom)
            )
        )
    return actors


def lens(t):
    if t < 1.25 or 30 <= t < 31.58:
        return film.view(t)
    center = (acting.loc(t, True) + acting.loc(t, False)) * 0.5
    facing = acting.rot(acting.heading(-0.82 * acting.distance_time(t, False)))

    def shot(x, d, h, dest, z, lens=56, y=0.0):
        return center + facing @ V((x, -d, h)), center + facing @ V((dest, y, z)), lens

    if t < 4.25:
        a = acting.ease(t, 1.25, 4.25)
        return shot(0.94 - 0.94 * a, 5.60 - 0.72 * a, 1.11 + 0.14 * a, 0.01, 0.894, 48)
    if t < 6:
        return shot(-0.78, 2.75 - 0.13 * (t - 4.25), 1.56, -0.852, 1.421, 60)
    if t < 8.75:
        return shot(0.36, 2.15, 1.4, -0.44, 1.415, 64)
    if t < 11.75:
        return shot(0.31, 3.70 - 0.07 * (t - 8.75), 1.35, 0, 1.255, 58)
    if t < 15.67:
        return shot(0.62, 2.85 - 0.069 * (t - 11.75), 1.20, 0.644, 1.092, 58)
    if t < 17:
        return shot(0.675, 1.57, 1.47, 0.574, 0.890, 71, -0.29)
    if t < 18.75:
        return shot(1.15, 2.98, 1.21, 0.61, 1.098, 57)
    if t < 21.25:
        return shot(-0.46, 4.01, 1.31, 0.255, 1.19, 55)
    if t < 24.58:
        a = acting.ease(t, 21.25, 24.58)
        return shot(
            0.84 - 0.61 * a,
            2.92 - 0.11 * a,
            1.22 + 0.12 * a,
            0.61,
            1.09 + 0.013 * a,
            57,
        )
    if t < 27.5:
        return shot(-0.61, 1.99, 1.49, 0.43, 1.185, 64)
    if t < 30:
        return shot(0.57, 3.70, 1.32, -0.02, 1.29, 56)
    if t < 35.92:
        a = acting.ease(t, 31.58, 35.92)
        return shot(0.21, 2.35 - 0.19 * a, 1.44, -0.41, 1.424, 62)
    if t < 39.33:
        return shot(0.35, 3.67, 1.43, 0, 1.247, 58)
    if HAND_IN <= t < HAND_OUT:
        push = acting.ease(t, HAND_IN, HAND_OUT)
        center = acting.loc(t, False)
        return shot(
            -0.943,
            1.255 - 0.053 * push,
            0.956,
            0.256 - 0.028 * push,
            1.058,
            122,
            -0.326,
        )
    if t < TITLE:
        return shot(0.82, 2.39, 1.25, 0.59, 1.169, 62, 0.24)
    return shot(0.48, 5.60 + 0.06 * (t - TITLE), 1.23, 0.94, 0.89, 47)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--test", nargs="+", type=int)
    cli.add_argument("--width", type=int, default=1280)
    cli.add_argument("--samples", type=int, default=3)
    cli.add_argument("--span", nargs=2, type=int, action="append")
    cli.add_argument("--render", action="store_true")
    cli.add_argument("--clip", nargs=2, type=int)
    cli.add_argument("--metal", action="store_true")
    cli.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    folder = FRAMES_DIR
    if args.clip:
        if (
            args.resume
            or args.test
            or args.span
            or not 1 <= args.clip[0] <= args.clip[1] <= FRAMES
        ):
            cli.error("--clip requires one inclusive frame range from source")
        # A trial builds exactly the same rig, without touching a manually
        # edited shot or mixing preview PNGs into the production sequence.
        folder = EP / "cache" / "clips" / f"{args.clip[0]:04d}-{args.clip[1]:04d}"
        args.span, args.render = [args.clip], True
    for directory in (CHECK, folder):
        directory.mkdir(parents=True, exist_ok=True)
    if args.resume:
        bpy.ops.wm.open_mainfile(filepath=str(FILE))
        s = bpy.data.scenes["01 · 冬天的奥森"]
        bpy.context.window.scene = s
    else:
        s = film.set_scene(
            args.test or range(1, FRAMES + 1), args.width, args.samples, portraits, lens
        )
        s.render.filepath = "//frames/aosen/f"
        s.frame_set(32)
        if not args.test and not args.clip:
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
    if args.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        for dev in devices:
            dev.use = dev.type == "METAL"
            print(dev.name, dev.use)
        if any(dev.use for dev in devices):
            s.cycles.device = "GPU"
    if args.test:
        for f in args.test:
            s.frame_set(f)
            s.render.filepath = str(CHECK / f"test{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    elif args.render:
        s.render.use_overwrite = not args.resume or bool(args.span)
        for start, end in args.span or [(1, FRAMES)]:
            if not 1 <= start <= end <= FRAMES:
                raise ValueError("Invalid inclusive frame range")
            # The macro has real 24 fps subframes from the animated rig,
            # including the focus and wrist, with more samples for defocus.
            last = HAND_FRAMES[-1]
            for frames, minimum in render_ranges():
                a, b = max(frames[0], start), min(frames[-1], end)
                if b < a:
                    continue
                s.frame_start = 1
                s.frame_end = b
                s.frame_start = a
                s.cycles.samples = max(minimum, args.samples)
                s.cycles.use_denoising = True
                s.render.filepath = str(folder / "f")
                bpy.ops.render.render(animation=True)
                if a in HAND_FRAMES:
                    for f in range(a, min(b + 1, last)):
                        path = folder / f"g{f:04d}.png"
                        if not s.render.use_overwrite and path.exists():
                            continue
                        s.frame_set(f, subframe=0.5)
                        s.render.filepath = str(path)
                        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
