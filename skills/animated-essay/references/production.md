# 从分镜到重建

## 本集工作区和依赖

按 SKILL.md 中的 ROOT、EP、SKILL 变量定位路径。下文的原集代码相对于 `episodes/01-walk/`，只用作实现参考。新集的入口、依赖、混音、镜头与验收写到新集，脚本用自身所在位置解析输入输出。先检查已有环境，缺什么再建什么。

- 合成环境用 Python 3.12、`requirements.txt` 的 NumPy 和 Skia。先找仓库 `.venv/bin/python` 或原集 `.venv/bin/python`，另查 ffmpeg、ffprobe 和 libx264。
- 三维用 Python 3.13、`requirements-blender.txt` 的 bpy 5.2.6 和 NumPy。优先用可工作的 `.env-blender/bin/python`。也可参考 `rebuild.sh` 的 setup 用 uv 为新集单建两个环境。Mac 检测到可用 Metal 才启用，否则用 CPU。
- 在全新后台进程加载场景。母版只读。两个目录各有同名 `studio.py`，进程与搜索路径要隔离。不要在正在编辑的工程执行清空场景的函数。

## 表演和录音先对齐

1. 选有情绪变化的一问一答试声，记录语速、重音、专名读法和停顿。第一集用辽宁晓北和云夏，参考 `audio/试戏/` 与定稿 `audio/lines/` 的表演。妈妈可利落、嘴硬、压低声音，孩子一本正经、话里带一点调侃。根据本集情境重新导演。只读授权范围内的文本，禁止把照片、完整日记或其他附件随台词发给配音服务。没有新句子的合适音源时先做本地临时对白和可独立完成的画面，明确指出试听与定稿的区别。
2. 音频按句存到 `audio/lines/01.wav` 起，先剪空白，再定时码。参考 `source/mix_readings.py`、`import_lines.py`、`audio/dialogue.py`、`soundtrack.py`。重写固定片长、指定句子的音量、尾声曲线和旧集拟音。以每人对齐的干声驱动口型，按音节修闭口和圆唇。两人叠说时不能共用一条下巴曲线。
3. 输出与画面等长的 48 kHz 双声道 `audio/mix.wav`，保留干声和环境声。按需要轻压缩，闷感明显时才削 200–350 Hz。提示音方向按屏幕位置设定，左负右正，动作落点和新信息各自配音。听耳机与单声道缩混，在手机响度下检查弱句和字头。

**排练工具**　用合成环境运行 `"$PY" "$SKILL/scripts/rehearse.py" "$EP"`。输入为按台词顺序准备的 WAV。只有文字时加 `--captions-only` 先试字号和长度，需要苹方或 Noto Sans CJK SC。程序在 `cache/rehearsal/` 生成字幕 PNG 和 `strips.json`，有音频时另出对齐的 `dialogue.wav`、按角色名分开的 `mouth.json`。每个角色每整帧一个 0–1 的开口量。只排字幕时不要沿用旧声音。超时先调整读法或改分镜，不要直接截断。正式版精修口型、混音并把有效字幕与卡片、片名合并到 `layers/`，仅包含当前索引引用的文件。

## 新集三维

- 冬装母子从 `source/story.py` 的 portraits 和 `walkrig.load_people()` 入手。第一集 `film.set_scene(..., cast=portraits, camera=lens)` 会重置场景并搭出原集镜头。直接跑 film.py 会用早期简模。抽取需要的代码，删除旧剧情硬编码，按本集 plan 驱动。
- `walkrig.actor(mom, collection, skin, track)` 返回 `pose(f,t)`。第 f 帧的秒数为 `(f-1)/FPS`。重写 `acting.py` 的路线和注视、`walkrig.py` 的步态停步、手势触点与抬手、`performance.py` 的情绪和眨眼。母亲袖子默认插兜，要动手就另绑。孩子的 `hands.rig` 按拇食中无小接收 0–1 的弯曲值。试起势、接触、结束和中间帧，检查衣摆、袖口、掌纹和指向。
- `expressions.build(mom,head)` 返回 `pose(f,t,blink,talk,smile,brow,x,z)`。保留 Portrait 和 Cornea 的数据结构，移除第一集专用的观察、抿嘴、发音、慢眨眼时码。先测试中性脸和转头，再逐层加眼神、口型和表情。检查眼神光、下巴阴影、发束层次、侧脸饰品遮挡。参考 `winterlight.py` 和 `palm.py`。
- 每镜头写机位、焦点与光照。给最难的动作先拍一段带声试片。检查单人镜头边缘、物体接触面和配角脚下支撑物。开场、爆点和片尾都以最长字幕试排。近景看阴影和穿模，连续播放检查抖动。普通镜头从 Cycles 4–8 采样试起，手部和细节按需提高。
- 将本集工程另存，另设合成场景。参照 `source/edit.py` 的 VSE 相对路径与分轨，重写场景名和单集断言。输出 `frames/f0001.png` 起的原生尺寸整帧。为 SUBFRAMES 的每个 f 调 `scene.frame_set(f, subframe=0.5)`，实际渲染 `frames/g0001.png` 等；快动作也要在中间姿势打键。

## 图层、合成与复查

编译时间线见 [plan.md](plan.md)。依 `source/captions.py` 和 `layers.py` 写本集排版。用安全底图，首帧、推近及独立 PNG 均不可泄露通知和私人信息。SRT 与画内字幕同源。生成原生尺寸透明 PNG；`layers/strips.json` 是数组，例 `{"file":"line-01.png","first":7,"end":28,"channel":3}`，1 起数，end 为排他结束，卡片在 2 轨、字幕在 3 轨。没有任何图文时用空数组。核对字体无缺字，卡片过渡后的实际阅读时间足够。

```sh
"$PY" "$SKILL/scripts/finish.py" "$EP" --bake --quick
ffmpeg -hide_banner -nostats -i "$EP/video/episode.mp4" -vn -af ebur128=peak=true:framelog=verbose -f null -
```

- PY 是合成环境。bake 用真实帧生成无声无字 `plates/animation.mp4`；quick 用底片、混音和图层输出 `video/episode.mp4`。只动包装或混音可只跑 quick。移动镜头、改表演、口型或灯光要重新渲染受影响的整帧和半帧并更新底片。检查旧缓存。
- 核对实际编码的帧数、24 fps、时长、声道和尺寸。另按本集改写 `source/verify_cut.py` 的逐句同步、声像、口型、插图、运动与工程包检查。参考综合响度 −15 LUFS，真峰不高于 −1 dBTP。静音看一次，再带声音看同一段。按当集检查表记录证据和未验证项。

## 定稿和重建

先读仓库的 `docs/素材同步.md`。仓库的 `tools/episode_release.py` 是归档入口。日常的 `finish.py --bake --quick` 只更新工作底片及成片，不能替代定稿。

1. 新集公开重建前，将已审核的 `cache/compiled/timeline.py` 和字幕同步到 `source/timeline.py`、`video/episode.srt`。把本集的依赖文件、三维脚本、混音程序、定稿语音和环境声、脱敏底图及重建脚本纳入同一版。给每集写好可移植的 `rebuild.sh`，参考第一集的环境准备与 quick、clip、full 三条路径。命令必须从仓库就能运行，不能依赖已安装的个人 Skill、私人 plan、现成混音或工作缓存。
2. 新集重建脚本在准备环境后调用 `"$PY" "$ROOT/tools/episode_release.py" restore "$EP"`。全渲和试片可加 `--layers-only`。用已选逐句音频离线重混，再调用仓库内的 `skills/animated-essay/scripts/finish.py` 或本集等效脚本。quick 用归档恢复的材料，full 从模型和动作生成，再烘焙本地底片。若有本地改动冲突，保留它并在干净目录验证。
3. 用户定稿后复查内容和隐私。在本集完成试片、更新底片后，用 `"$PY" "$ROOT/tools/episode_release.py" freeze "$EP" --version v1` 归档。默认工作底片为 `animation.mp4`，第一集加 `--plate aosen.mp4`。有新版时读取已有清单递增版本。仅纳入无声无字底片和索引引用的图层。再用 `verify "$EP"` 检查清单和文件。
4. 明确暂存公开源、定稿素材和该集 `release/`。在干净副本跑快速整片重建、三维试片和换目录工程检查。核对字幕、听感、时长和画幅。有授权时使用单独一行提交标记 `Episode-Release: 01-walk v1`，按实际集名和版本替换。核对远端 main 后再发 `episode-01-walk-v1` 这类标签。旧标签原样保留。提供精确的重建命令与验证结果。

## 第一集返修的专用入口

`sh episodes/01-walk/rebuild.sh` 自动恢复并合成已发布底片。干净副本用 `sh episodes/01-walk/rebuild.sh clip 482 507` 试镜头，`full` 重新渲染。已编辑工程先保存，分步命令看该集 README。修改工作图层时直接用当集 source/plate.py 合成本地版。prepare 生成混音、口型与 SRT；改图层另跑 layers.py。改三维后从源码重建工程、更新 VSE、渲染对应范围、导出、更新底片和验证。单跑 --dubbed 可能复用旧画面。修改同步到图层索引、工程说明、试听片、预览图与文档。检查新旧版同一段，不能凭代码变化判断效果。
