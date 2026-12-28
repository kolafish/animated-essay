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
    SUBFRAMES,
    render_ranges,
)

EP = Path(__file__).resolve().parents[1]
MASTER = EP / "winter-walk.blend"
EDIT = "02 · 合成与声音"
FINAL = "03 · 定稿"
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
        "又是被小孩哥数落的一天\n\n01 · 调整三维角色、动作与镜头。\n02 · 在视频序列编辑器里调整插图、字幕与环境声。\n动作工程每秒 12 帧，源时间 45 秒。03 · 定稿使用重排后的成片时间。\n\n"
    )
    if aosen:
        guide.write(
            "轨道 4 为环境声，轨道 5 为妈妈对词，轨道 6 为双人对白。每条都包含环境声，每次只开启一条。\n\n"
            "发布版 1920 × 1080。第 16–51 帧跟拍和第 482–507 帧掌心特写使用相邻姿势间的半帧。请用随附制作代码按 24 fps 导出。\n"
            "第 13 帧先入对白，第 16 帧切回跑道。第 52–72 帧为手机推近。第 5 张卡片在拇指张开后出现。\n\n"
        )
        guide.write(
            "在「黏土 · 脸壳」的物体自定义属性里切换口型。0 放松闭唇，1 微笑，2 妈妈抿嘴或孩子撇嘴，3 微张，4 E，5 A，6 O，7 笑开。每帧只显示一个图案。\n"
            "旋转「眼球 · 转动」调整视线。在「眉 · 弧线」上调眉形。每只眼的上眼皮、下眼皮和睫缘共用闭合到睁大的六档动作，调节时同步修改三者。\n"
            "第 62 帧妈妈愣住，第 86 帧挑眉追问，第 385 帧闭眼。第 310 帧小孩哥抬眼，第 477 帧闭眼。第 414 帧妈妈左手比划一点点，片尾孩子保持半眯眼。\n"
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
    sources = {5: ("妈妈对词与环境声", "source-mom-mix.wav")}
    if dubbed:
        sources[6] = ("母子对白与环境声", "source-mix.wav")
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


def final_cut(master):
    """Assemble the release clock without rescaling the animator's 12 fps rig."""
    from exposures import boundary, output_rows
    from timing import OUTPUT_FPS, OUTPUT_FRAMES, OUTPUT_SECONDS, TITLE_HOLD, to_output

    movie = EP / "plates/aosen.mp4"
    if not movie.is_file():
        raise FileNotFoundError("请先运行 source/plate.py --bake")
    production = bpy.data.scenes["01 · 冬天的奥森"]
    bpy.context.window.scene = production
    old = bpy.data.scenes.get(FINAL)
    if old:
        if not old.get("自动合成"):
            raise ValueError("请先将同名的手工定稿场景改名保留")
        bpy.data.scenes.remove(old)
    cut = bpy.data.scenes.new(FINAL)
    cut["自动合成"] = True
    cut.frame_start, cut.frame_end = 1, OUTPUT_FRAMES
    cut.render.fps = OUTPUT_FPS
    cut.render.resolution_x = production.render.resolution_x
    cut.render.resolution_y = production.render.resolution_y
    cut.render.resolution_percentage = 100
    cut.render.filepath = "//frames/edited/final"
    cut.render.image_settings.file_format = "PNG"
    cut.view_settings.view_transform = production.view_settings.view_transform
    edit = cut.sequence_editor_create()
    plate = edit.strips.new_movie("第一集 · 母子冬装", str(movie), 1, 1)
    if plate.frame_final_duration != OUTPUT_FRAMES:
        raise ValueError("当前无字底片的帧数与定稿不符")
    plate.filepath = "//plates/aosen.mp4"
    plate.select = False
    rows = json.loads((LABELS / "strips.json").read_text(encoding="utf8"))
    for row in output_rows(rows):
        layer = edit.strips.new_image(
            row["name"], str(LABELS / row["file"]), row["channel"], row["first"]
        )
        layer.blend_type = "ALPHA_OVER"
        layer.frame_final_duration = row["end"] - row["first"]
        layer.directory = "//layers/"
        layer.select = False
    for channel, title, file in (
        (4, "公园和提示音", "park.wav"),
        (5, "妈妈对词与环境声", "mom-mix.wav"),
        (6, "母子对白与环境声", "mix.wav"),
    ):
        sound = edit.strips.new_sound(title, str(EP / "audio" / file), channel, 1)
        sound.sound.filepath = "//audio/" + file
        sound.mute = channel != 6
        sound.select = False
    for marker in production.timeline_markers:
        cut.timeline_markers.new(marker.name, frame=boundary(marker.frame) + 1)
    cut.frame_set(1)
    note = bpy.data.texts.get("定稿 · 语速与镜头") or bpy.data.texts.new(
        "定稿 · 语速与镜头"
    )
    note.clear()
    note.write(
        f"03 · 定稿　{OUTPUT_SECONDS:.3f} 秒，{OUTPUT_FRAMES} 帧，{OUTPUT_FPS} fps。\n"
        "轨道 1 为无字底片，2 为插图，3 为字幕。4 至 6 为三种混音，默认只启用双人对白。\n"
        "01 和 02 保留 12 fps 动作帧号及源时钟。修改三维动作后，用仓库脚本重新渲染并导出。\n"
        "辽宁晓北和小孩哥 B 的逐句配音已包含最终语速。右侧写 Life Mem App，口播和底部字幕只到 Life Mem。\n"
        f"片名定格延长 {TITLE_HOLD} 帧，远处一声鸟鸣渐弱。\n\n"
    )
    for a, b, who, text in CUES:
        person = "妈妈" if who == "mom" else "小孩哥"
        note.write(
            f"{to_output(a):05.2f} – {to_output(b):05.2f}   {person}    {text}\n"
        )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(master), compress=True)


def verify_final(cut):
    from exposures import output_rows
    from timing import OUTPUT_FPS, OUTPUT_FRAMES

    assert cut.render.fps == OUTPUT_FPS and cut.frame_end == OUTPUT_FRAMES
    strips = cut.sequence_editor.strips
    (movie,) = [s for s in strips if s.type == "MOVIE"]
    assert movie.filepath == "//plates/aosen.mp4"
    assert Path(bpy.path.abspath(movie.filepath)).is_file()
    assert movie.frame_final_duration == OUTPUT_FRAMES
    tracks = {s.channel: s for s in strips if s.type == "SOUND"}
    assert set(tracks) == {4, 5, 6}
    assert [key for key, s in tracks.items() if not s.mute] == [6]
    for s in tracks.values():
        assert s.frame_final_duration == OUTPUT_FRAMES
        assert Path(bpy.path.abspath(s.sound.filepath)).is_file()
    rows = json.loads((LABELS / "strips.json").read_text(encoding="utf8"))
    expected = sorted(
        (r["channel"], r["first"], r["end"], r["file"]) for r in output_rows(rows)
    )
    found = sorted(
        (s.channel, s.frame_final_start, s.frame_final_end, s.elements[0].filename)
        for s in strips
        if s.type == "IMAGE"
    )
    assert expected == found
    print("03 · 定稿", OUTPUT_FRAMES, "帧，已核对", len(found), "个图层和三条混音")


def verify_faces(scene):
    """Exercise the saved rig, including holds during the 24 fps tracking shot."""
    from portrait_rig import face_rig

    assert not any(obj.name.startswith(("Portrait", "Cornea")) for obj in scene.objects)
    shells = [obj for obj in scene.objects if obj.name.startswith("黏土 · 脸壳")]
    assert len(shells) == 2
    for face in shells:
        assert face.data.shape_keys is None
        (atlas,) = [
            node.image
            for node in face.active_material.node_tree.nodes
            if node.type == "TEX_IMAGE"
        ]
        assert atlas.packed_file and atlas.name.startswith("mouths.png")
        mom = face.active_material.name.startswith("M •")
        if mom:
            assert face["浅雀斑"] > 0
            assert not any(
                ob.name.startswith("耳前 ·") for ob in face.parent.children_recursive
            )
        else:
            assert face["眉梢上方浅印"] == 1
        rig = face_rig.Face(face.parent)
        assert rig.shell == face
        parts = face.parent.children
        for name in ("眼球 · 转动", "眉 · 弧线", "上眼皮", "下眼皮", "睫缘"):
            pair = [obj for obj in parts if obj.name.startswith(name)]
            assert len(pair) == 2
            for obj in pair:
                if name.startswith("眼球"):
                    assert obj.animation_data.action and not obj.data.shape_keys
                else:
                    assert obj.data.shape_keys.animation_data.action
        curve = face.animation_data.action.fcurve_ensure_for_datablock(face, '["口型"]')
        assert len(curve.keyframe_points) == FRAMES
        poses = []
        for f, point in enumerate(curve.keyframe_points, 1):
            assert point.co.x == f and point.interpolation == "CONSTANT"
            index = int(point.co.y)
            assert (
                0 <= index < len(face_rig.MOUTHS) and curve.evaluate(f + 0.5) == index
            )
            poses.append(index)
        for a, b, who, words in CUES:
            line = [pose for i, pose in enumerate(poses) if a <= i / FPS < b]
            assert any(pose >= 3 for pose in line) == (mom == (who == "mom")), words
        if mom:
            scene.frame_set(117)
            brows = [
                o.data.shape_keys.key_blocks
                for o in parts
                if o.name.startswith("眉 · 弧线")
            ]
            lifts = sorted(k["提眉"].value - k["压眉"].value for k in brows)
            assert -0.35 < lifts[0] < 0 and lifts[1] > 0.5, lifts
            assert all(k["蹙眉"].value < 0.25 for k in brows)
            assert poses[425:428] == [1, 1, 1]
        for f in (385, 426, 427, 428) if mom else (476, 477):
            scene.frame_set(f)
            for obj in parts:
                if obj.name.startswith(("上眼皮", "下眼皮", "睫缘")):
                    assert obj.data.shape_keys.key_blocks["闭合"].value > 0.99
        upper = next(obj for obj in parts if obj.name.startswith("上眼皮"))
        keys = upper.data.shape_keys
        curves = [
            keys.animation_data.action.fcurve_ensure_for_datablock(
                keys, k.path_from_id("value")
            )
            for k in list(keys.key_blocks)[1:]
        ]
        for f in SUBFRAMES:
            assert abs(sum(c.evaluate(f + 0.5) for c in curves) - 1.0) < 1e-5
        if not mom:
            # Keep the approved mouth poses as the shot settles before 今天.
            # The spoken name ends at Mem. Do not re-time the locked picture.
            assert any(v >= 3 for v in poses[251:254]) and poses[254] < 3
            for f in range(508, FRAMES + 1):
                assert poses[f - 1] == 2
                opening = sum(
                    level * c.evaluate(f) for level, c in zip(face_rig.LEVELS, curves)
                )
                assert 0.48 < opening < 0.66, (f, opening)
        print(
            face.parent.name,
            "mouths",
            [poses.count(i) for i in range(len(face_rig.MOUTHS))],
        )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--aosen", action="store_true")
    p.add_argument("--dubbed", action="store_true")
    p.add_argument("--update-audio", action="store_true")
    p.add_argument(
        "--final", action="store_true", help="从底片和已对齐的混音更新定稿场景"
    )
    p.add_argument("--check", type=int, nargs="+")
    args = p.parse_args()
    master = EP / "aosen.blend" if args.aosen else MASTER
    bpy.ops.wm.open_mainfile(filepath=str(master))
    fresh = EDIT not in bpy.data.scenes
    if fresh:
        build(master, args.aosen)
    if args.aosen and (fresh or args.dubbed or args.update_audio):
        use_dialogue(master, args.dubbed)
    if args.final:
        if not args.aosen:
            p.error("--final requires --aosen")
        # Refresh label text in an existing edit without regenerating its poses.
        rows = json.loads((LABELS / "strips.json").read_text(encoding="utf8"))
        labels = {r["file"]: r["name"] for r in rows if r["channel"] == 3}
        for strip in bpy.data.scenes[EDIT].sequence_editor.strips:
            if strip.type == "IMAGE" and strip.channel == 3:
                filename = strip.elements[0].filename
                if filename in labels:
                    strip.name = labels[filename]
        note = bpy.data.texts.get(NOTE)
        if note:
            for a, b, who, text in CUES:
                person = "妈妈" if who == "mom" else "小孩哥"
                prefix = f"{a:05.2f} – {b:05.2f}   {person}    "
                for line in note.lines:
                    if line.body.startswith(prefix):
                        line.body = prefix + text
        final_cut(master)
    if fresh or args.dubbed or args.update_audio or args.final:
        bpy.ops.wm.open_mainfile(filepath=str(master))
    if args.final or FINAL in bpy.data.scenes:
        verify_final(bpy.data.scenes[FINAL])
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
            verify_faces(primary)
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
            earrings = [o for o in primary.objects if o.name.startswith("莫比乌斯金环")]
            assert len(earrings) == 2
            for f in (117, 411, 415, 419, 445):
                primary.frame_set(f)
                in_pocket = f in (117, 445)
                assert primary.objects["左手 · 一点点"].hide_render == in_pocket
                assert primary.objects["腕部 · 左"].hide_render != in_pocket
                assert not primary.objects["腕部 · 右"].hide_render
            for shot in PAIRED_PROFILES:
                for f in (shot.start - 1, shot.start, shot.stop - 1, shot.stop):
                    primary.frame_set(f)
                    if f in shot:
                        assert primary.objects["奥森 · 路牌与路灯"].hide_render
                    assert all(
                        not part.hide_render and part.parent.get("角色") == "mom"
                        for part in earrings
                    )
            for f in (62, 86, 157, 310, 414, 516):
                primary.frame_set(f)
                camera = primary.camera.data
                assert camera.dof.use_dof and 2.8 <= camera.dof.aperture_fstop <= 4
                assert primary.objects["奥森 · 路牌与路灯"].hide_render
                assert primary.objects["左手 · 一点点"].hide_render == (f != 414)
            print("Crow, perch, gold hoops, finger gesture and focus verified")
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
