"""Add a non-destructive final cut to a film.py or story.py scene."""

import argparse
import json
from pathlib import Path

import bpy
from timeline import (
    CROW_FRAMES,
    CUES,
    FPS,
    FRAMES,
    HAND_FRAMES,
    MOTHER_CLOSE,
    PAIRED_PROFILES,
    render_ranges,
)

EP = Path(__file__).resolve().parents[1]
MASTER = EP / "winter-walk.blend"
EDIT = "02 · 合成与声音"
NOTE = "本集 · 台词与时间"
LABELS = EP / "layers"


def build(master, aosen):
    production = bpy.context.scene
    if aosen:
        # Match the close-focus samples in story.py in Blender's own renderer.
        settings = production.cycles
        normal = settings.samples
        if settings.bl_rna.properties["samples"].is_animatable:
            for frames, minimum in render_ranges():
                for f in (frames[0], frames[-1]):
                    settings.samples = max(normal, minimum)
                    settings.keyframe_insert(data_path="samples", frame=f)
    cut = bpy.data.scenes.new(EDIT)
    cut.frame_start = 1
    cut.frame_end = FRAMES
    cut.render.fps = FPS
    cut.render.resolution_x = production.render.resolution_x
    cut.render.resolution_y = production.render.resolution_y
    cut.render.resolution_percentage = 100
    cut.render.filepath = "//frames/edited/cut"
    cut.render.image_settings.file_format = "PNG"
    cut.view_settings.view_transform = production.view_settings.view_transform
    edit = cut.sequence_editor_create()
    art = edit.strips.new_scene("冬天的奥森 · 镜头", production, 1, 1)
    art.scene_input = "CAMERA"
    art.select = False
    rows = json.loads((LABELS / "strips.json").read_text(encoding="utf8"))
    for r in rows:
        layer = edit.strips.new_image(
            r["name"], str(LABELS / r["file"]), r["channel"], r["first"]
        )
        layer.blend_type = "ALPHA_OVER"
        layer.frame_final_duration = r["end"] - r["first"]
        layer.select = False
        layer.directory = "//layers/"
    soundtrack = edit.strips.new_sound(
        "风 · 鸟鸣 · 脚步", str(EP / "audio" / "bed.wav"), 4, 1
    )
    soundtrack.volume = 10 ** (9 / 20)
    soundtrack.sound.filepath = "//audio/bed.wav"
    soundtrack.select = False
    for shot in production.timeline_markers:
        cut.timeline_markers.new(shot.name, frame=shot.frame)
    guide = bpy.data.texts.new(NOTE)
    guide.write(
        "又是被小孩哥数落的一天\n\n01 · 调整三维角色、动作与镜头。\n02 · 在视频序列编辑器里调整插图、字幕与环境声。\n每秒 12 帧，全片 45 秒。\n\n"
    )
    if aosen:
        guide.write(
            "轨道 4 为环境声，轨道 5 为妈妈对词，轨道 6 为双人对白。每条都包含环境声，每次只开启一条。\n\n"
            "发布版 1920 × 1080。第 16–51 帧跟拍和第 482–507 帧掌心特写使用相邻姿势间的半帧。请用随附制作代码按 24 fps 导出。\n"
            "第 13 帧先入对白，第 16 帧切回跑道。第 52–72 帧为手机推近。第 5 张卡片在拇指张开后出现。\n\n"
        )
        guide.write(
            "妈妈的表情可以在面部网格的形态键中调整。第 62 帧愣住，第 346 帧听孩子数落，第 383 帧犹豫，第 424 帧露出一点笑意。\n"
            "小孩哥的视线由眼部材质里的「注视方向」控制，睫缘随眨眼动作闭合。第 310 帧可检查视线，第 385 帧可检查妈妈的闭眼。\n"
            "第 361 至 379 帧切到乌鸦。特写羽毛和枝干按镜头显隐，叫声随环境声播放。\n\n"
        )
        guide.write(
            "在小孩哥集合下选择「左手 · 计数」或「右手 · 点数」。五根手指各有六档弯曲形态键。\n"
            "手掌上的「掌纹坐标」与手形一起弯曲。第 506 帧可查看完全张开的左手。\n"
            "第 157、193、229、259 帧依次点数，第 482 至 507 帧为拇指特写。\n第 490.5 帧弹开拇指，至第 494 帧完全打开。第 508 帧回到小孩哥抬眼的近景，出现第五项。\n\n"
        )
    for a, b, who, text in CUES:
        person = "小孩哥" if who == "boy" else "妈妈"
        guide.write(f"{a:05.2f} – {b:05.2f}   {person}    {text}\n")
    cut.frame_set(1)
    bpy.context.window.scene = production
    production.frame_set(31)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(master), compress=True)
    return cut


def use_dialogue(master, dubbed):
    """Switch mixes on an existing cut without rebuilding the picture."""
    edit = bpy.data.scenes[EDIT].sequence_editor
    sources = {5: ("妈妈对词与环境声", "mom-mix.wav")}
    if dubbed:
        sources[6] = ("母子对白与环境声", "mix.wav")
    for channel, (name, filename) in sources.items():
        path = EP / "audio" / filename
        if not path.is_file():
            raise FileNotFoundError(path)
        strip = next(
            (s for s in edit.strips if s.type == "SOUND" and s.channel == channel), None
        )
        if strip is None:
            strip = edit.strips.new_sound(name, str(path), channel, 1)
        strip.name = name
        strip.sound.filepath = "//audio/" + filename
        strip.select = False
    for st in edit.strips:
        if st.type == "SOUND" and st.channel in (4, 5, 6):
            st.mute = st.channel != (6 if dubbed else 5)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(master), compress=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--aosen", action="store_true")
    p.add_argument("--dubbed", action="store_true")
    p.add_argument("--update-audio", action="store_true")
    p.add_argument("--check", type=int, nargs="+")
    args = p.parse_args()
    master = EP / "aosen.blend" if args.aosen else MASTER
    bpy.ops.wm.open_mainfile(filepath=str(master))
    fresh = EDIT not in bpy.data.scenes
    if fresh:
        build(master, args.aosen)
    if args.aosen and (fresh or args.dubbed or args.update_audio):
        use_dialogue(master, args.dubbed)
    if fresh or args.dubbed or args.update_audio:
        bpy.ops.wm.open_mainfile(filepath=str(master))
    cut = bpy.data.scenes[EDIT]
    strips = cut.sequence_editor.strips
    print("scenes", len(bpy.data.scenes), "strips", len(strips))
    if args.aosen:
        assert bpy.data.scenes["01 · 冬天的奥森"].frame_end == FRAMES
        active = [st for st in strips if st.type == "SOUND" and not st.mute]
        assert len(active) == 1 and active[0].channel in (5, 6)
        if args.dubbed:
            assert active[0].channel == 6
        for name in ("左手 · 计数", "右手 · 点数"):
            hand = bpy.data.objects[name]
            assert len(hand.data.shape_keys.key_blocks) == 31
            print(name, len(hand.data.vertices), "control vertices")
        for f, expected in (
            (157, 1),
            (193, 2),
            (229, 3),
            (259, 4),
            (490, 4),
            (494, 5),
            (506, 5),
        ):
            primary = bpy.data.scenes["01 · 冬天的奥森"]
            primary.frame_set(f)
            shapes = bpy.data.objects["左手 · 计数"].data.shape_keys.key_blocks
            opened = [
                digit
                for digit in "食中无小拇"
                if sum(k.value for k in shapes if k.name.startswith(digit)) < 0.05
            ]
            print(f, "open digits", opened)
            assert len(opened) == expected
        for f in (
            HAND_FRAMES[0] - 1,
            HAND_FRAMES[0],
            495,
            HAND_FRAMES[-1],
            HAND_FRAMES[-1] + 1,
        ):
            primary.frame_set(f)
            camera = primary.camera.data
            assert camera.dof.use_dof
            if f in HAND_FRAMES:
                assert 1 < camera.dof.focus_distance < 2 and camera.lens > 100
            print(
                f,
                "focus",
                round(camera.dof.focus_distance, 3),
                "DOF",
                camera.dof.use_dof,
                "samples",
                primary.cycles.samples,
            )
        if fresh:
            import feeding

            feeding.verify(primary)
            # Keep the facial features and palmar region bound after save/reload.
            for name in ("左手 · 计数", "右手 · 点数"):
                assert (
                    bpy.data.objects[name].data.attributes.get("掌纹坐标") is not None
                )
            heads = [
                obj.data for obj in primary.objects if obj.name.startswith("Portrait")
            ]
            assert len(heads) == 2
            assert all(mesh.attributes.get("闭眼 · 睫根") is not None for mesh in heads)
            assert (
                sum(mesh.attributes.get("眼球坐标") is not None for mesh in heads) == 2
            )
            # The detail model has to disappear even at a single-frame cut.
            perch = bpy.data.objects["乌鸦 · 冬日栖枝"]
            feather = next(
                ob
                for ob in primary.objects
                if ob.type == "MESH"
                and ob.active_material
                and ob.active_material.name.startswith("Corvid · primary")
            )
            sun = bpy.data.lights["低角度冬阳"]
            for f in (51, 52, 105, 106, 360, 361, 364, 379, 380, 432, 433):
                primary.frame_set(f)
                assert all(
                    ob.hide_render == (f not in CROW_FRAMES) for ob in (feather, perch)
                )
                assert (sun.angle > 0.1) == any(f in r for r in MOTHER_CLOSE)
            studs = [o for o in primary.objects if o.name.startswith("金耳钉")]
            assert len(studs) == 2
            for shot in PAIRED_PROFILES:
                for f in (shot.start - 1, shot.start, shot.stop - 1, shot.stop):
                    primary.frame_set(f)
                    for stud in studs:
                        assert stud.hide_render == (f in shot and stud.location.x < 0)
            print("Crow, perch, earring and key light cuts verified")
        primary.frame_set(31)
        for im in bpy.data.images:
            if im.source == "FILE":
                assert im.packed_file, im.name
        print("packed images", [im.name for im in bpy.data.images if im.packed_file])
    for st in strips:
        if st.type == "IMAGE":
            assert (
                Path(bpy.path.abspath(st.directory)) / st.elements[0].filename
            ).is_file()
        if st.type == "SOUND":
            assert Path(bpy.path.abspath(st.sound.filepath)).is_file()
            assert st.frame_final_duration == FRAMES
            print("sound frames", st.frame_final_duration)
    if args.check:
        bpy.context.window.scene = cut
        for f in args.check:
            cut.frame_set(f)
            out = EP / "cache"
            if args.aosen:
                out /= "aosen"
                out.mkdir(exist_ok=True)
            cut.render.filepath = str(out / f"edit{f:04d}.png")
            bpy.ops.render.render(write_still=True, scene=EDIT)


if __name__ == "__main__":
    main()
