# 从分镜到重建

## 本集工作区和依赖

按 SKILL.md 中的 ROOT、EP、SKILL 变量定位路径。下文的原集代码相对于 `episodes/01-walk/`，只用作实现参考。新集的入口、依赖、混音、镜头与验收写到新集，脚本用自身所在位置解析输入输出。先检查已有环境，缺什么再建什么。

- 合成环境用 Python 3.12、`requirements.txt` 的 NumPy 和 Skia。先找仓库 `.venv/bin/python` 或原集 `.venv/bin/python`，另查 ffmpeg、ffprobe 和 libx264。
- 三维用 Python 3.13、`requirements-blender.txt` 的 bpy 5.2.6 和 NumPy。优先用可工作的 `.env-blender/bin/python`。也可参考 `rebuild.sh` 的 setup 用 uv 为新集单建两个环境。Mac 检测到可用 Metal 才启用，否则用 CPU。
- 在全新后台进程加载场景。母版只读。两个目录各有同名 `studio.py`，进程与搜索路径要隔离。不要在正在编辑的工程执行清空场景的函数。

## 表演和录音先对齐

1. 选有情绪变化的一问一答试声，记录语速、重音、专名读法和停顿。第一集定稿保留辽宁晓北和云夏。妈妈可利落、嘴硬、压低声音，孩子一本正经、话里带一点调侃。听定稿请用重建后的双人版。`audio/试戏/` 是早期选声示例，`audio/lines/` 是逐句素材。只读授权范围内的文本，禁止把照片、完整日记或其他附件随台词发给配音服务。没有新句子的合适音源时先做本地临时对白和可独立完成的画面，明确指出试听与定稿的区别。
2. 音频按句存到 `audio/lines/01.wav` 起，先剪空白，再定时码。参考 `source/mix_readings.py`、`import_lines.py`、`audio/dialogue.py`、`soundtrack.py`。重写固定片长、指定句子的音量、尾声曲线和旧集拟音。以每人对齐的干声驱动口型，按音节修闭口和圆唇。两人叠说时不能共用一条下巴曲线。
3. 输出与画面等长的 48 kHz 双声道 `audio/mix.wav`，保留干声和环境声。按需要轻压缩，闷感明显时才削 200–350 Hz。提示音方向按屏幕位置设定，左负右正，动作落点和新信息各自配音。听耳机与单声道缩混，在手机响度下检查弱句和字头。

**新集试音**　先按[分镜格式](plan.md)编译本集时间线，逐句准备 WAV。在合成环境中运行第一行听原速，需要比较时再用第二行。倍率相对于输入 WAV，每次都从原文件处理。只改一个角色时只传该角色。只有文字时单独用 `--captions-only` 试字号和长度，需要苹方或 Noto Sans CJK SC。

```sh
"$PY" "$SKILL/scripts/rehearse.py" "$EP"
"$PY" "$SKILL/scripts/rehearse.py" "$EP" --tempo mom=1.06 --tempo boy=1.10
```

原速放在 `cache/rehearsal/`，指定倍率的试音单独写入 `cache/rehearsal-paced/`。两处都输出字幕 PNG 和 `strips.json`，有声音时另出 `dialogue.wav`、`mouth.json` 和 `timing.json`。开口量按角色分轨，每整帧取 0–1。报告按句列出角色、倍率、入点、实读秒数 `duration` 和本句时间窗内剩余秒数 `remaining`。只排字幕时不要沿用旧声音。

试速保留每句入点与原分镜，便于听出字间节奏。超时先调读法或改分镜，不截断尾音。选定后，把读法、重音和入点写进本集脚本，重新编译并复查听者的停顿。正式版精修口型、混音，把有效字幕与卡片、片名合并到 `layers/`，只留当前索引引用的文件。第一集的分段剪辑用下文的专用入口。

## 新集三维

- 冬装母子从 `source/story.py` 的 portraits 和 `walkrig.load_people()` 入手。第一集 `film.set_scene(..., cast=portraits, camera=lens)` 会重置场景并搭出原集镜头。直接跑 film.py 会用早期简模。抽取需要的代码，删除旧剧情硬编码，按本集 plan 驱动。
- 保留静态试位的定妆姿势。另做行走绑定时，在追加的每个冬装副本上调用 `face_rig.rest_pose(face_rig.head_for(collection))`，恢复腿、衣服与头的基准位置，解除定妆时的发尾挂钩，再绑定动作。第一集的 `walkrig.actor` 已完成这一步。检查承重脚、肩胯摆动及发尾跟随。
- `walkrig.actor(mom, collection, skin, track)` 返回 `pose(f,t)`。第 f 帧的秒数为 `(f-1)/FPS`。重写 `acting.py` 的路线和注视、`walkrig.py` 的步态停步、手势触点与抬手、`performance.py` 的情绪和眨眼。冬装母版的袖子默认插兜，第一集用 `walkrig.confession` 联动左臂、袖口与指尖。按新动作重设姿势和时间，换装后重新定位肩肘腕。孩子的 `hands.rig` 按拇食中无小接收 0–1 的弯曲值。试起势、接触、结束和中间帧，检查衣摆、袖口、掌纹和指向。
- 新集的 `source/portrait_rig.py` 引入共用的 `assets/portraits/face_rig`。在当集脚本中 `from portrait_rig import face_rig`。用 `face_rig.append_cast(look=4)` 追加冬装母子，或换妈妈的 0–3 号造型。已经追加时，用 `face_rig.Face(face_rig.head_for(collection), subframes=SUBFRAMES)` 绑定现有部件。调用 `rig.pose(f, mouth=index, x=x, z=z, blink=blink, brow=brow)` 表演。使用排练生成的 `cache/rehearsal/mouth.json` 时，把它读成字典 `tracks`。逐帧调用 `rig.pose_from_audio(f, tracks, blink=blink, x=x, z=z)`，自动选取本角色的通道。单独编排发音时用 `face_rig.mouth_index(opening, rounding, smile, press, mom=role == "mom")` 选一格。妈妈只在闭唇且 `press > 0.36` 时抿嘴，平常传 0。母版已包含小孩哥的头身比例、柔光材质和口型图集。换装也沿用同一套头。第一集专有的吸气、发音与慢眨眼时刻留在该集。用本集机位检查眼神光、下巴、侧面和半帧闭眼。
- 每镜头写机位、焦点与光照。给最难的动作先拍一段带声试片。检查单人镜头边缘、物体接触面和配角脚下支撑物。开场、爆点和片尾都以最长字幕试排。近景看阴影和穿模，连续播放检查抖动。普通镜头从 Cycles 4–8 采样试起，手部和细节按需提高。
- 将本集工程另存，另设合成场景。参照 `source/edit.py` 的 VSE 相对路径与分轨，重写场景名和单集断言。输出 `frames/f0001.png` 起的原生尺寸整帧。为 SUBFRAMES 的每个 f 调 `scene.frame_set(f, subframe=0.5)`，实际渲染 `frames/g0001.png` 等；快动作也要在中间姿势打键。

## 人物与镜头检查

- **定妆**　同机位比全身和同框，再分别看正面、斜侧、正侧。妈妈眼尾微提、嘴角略不对称，斜分长发从耳后落下，耳前没有单独垂发。转头时鼻梁和两颊的浅雀斑贴着皮肤。小孩哥有低圆脸颊、放松的眼睑和两撮长短翘发。右眉梢与刘海之间留一颗浅棕小印，远景允许自然淡去。用发冠封住头顶，发束只留宽柔光。
- **转头和衣领**　妈妈的方棱莫比乌斯金环外径约 15 mm，扭转 540°，约三分之二贴在耳垂上。放大看耳廓、环孔、后发与兜帽，连看低头和转头的中间帧。冬装可参考第一集 `walkrig.drape`，让发根随头、下段随肩，用 `source/check_drape.py` 检验绑定后的工程。换装时按实际领高重设过渡。领口出现旧颜色时，分别查内衬、外领和衣身上的投影。
- **情绪与手势**　按台词意图分配两侧眉毛的力度。试着让手腕先动，指尖随重音轻点，再慢慢收势。检查手进出袋口时的遮挡和肤色，闭眼、微笑与下一镜视线能否接上。
- **口型**　先看听者放松闭唇，再看微笑、抿嘴与吸气。妈妈唇色柔和，唇缝有小弧度。给抿嘴单独安排起止。对白常用扁宽的露齿口，核过音节才选 O。检查停顿、转头、半帧和尾镜，留意切镜后表情是否意外重置。
- **构图**　人物单人近景先按眼睛的轴向距离对焦，试 f/2.8–4。走动时跟焦，手指与眼睛前后错开时适当收光圈。试片要带字幕，连看手离袋、经过字幕高度、完成手势和回袋。手部特写要连查推近过程和四边，避免眼角、鼻尖或半截衣领意外入画。检查逆光侧的发缘、毛领和肩线，白衣保留褶皱，金饰不跳闪。冷天的哈气只选少量呼气重音，避开眼睛和关键手势。
- **改造型后**　如改了发簇、脸型、耳饰或口型图集，先在 `assets/portraits/` 重建冬装、衣橱并运行 `verify.py` 和 `check_wardrobe.py`，再从新母版组装当集。用相同帧比较前后版本。已追加进工程的旧网格与已打包图集都不会自动刷新。

## 图层、合成与复查

编译时间线见 [plan.md](plan.md)。依 `source/captions.py` 和 `layers.py` 写本集排版。用安全底图，首帧、推近及独立 PNG 均不可泄露通知和私人信息。SRT 与画内字幕同源。生成原生尺寸透明 PNG；`layers/strips.json` 是数组，例 `{"file":"line-01.png","first":7,"end":28,"channel":3}`，1 起数，end 为排他结束，卡片在 2 轨、字幕在 3 轨。没有任何图文时用空数组。核对字体无缺字，卡片过渡后的实际阅读时间足够。

```sh
"$PY" "$SKILL/scripts/finish.py" "$EP" --bake --quick
ffmpeg -hide_banner -nostats -i "$EP/video/episode.mp4" -vn -af ebur128=peak=true:framelog=verbose -f null -
```

- PY 是合成环境。bake 用真实帧生成无声无字 `plates/animation.mp4`；quick 用底片、混音和图层输出 `video/episode.mp4`。只动包装或混音可只跑 quick。移动镜头、改表演、口型或灯光要重新渲染受影响的整帧和半帧并更新底片。检查旧缓存。
- 核对实际编码的帧数、24 fps、时长、声道和尺寸。通用 `finish.py` 按每个 12 fps 动作帧对应两个输出帧合成。需要分段变速时，另用当集时间映射、合成和验证程序。参考 `source/verify_cut.py`，逐句检查同步、声像、口型、插图、运动与工程包。参考综合响度 −15 LUFS，真峰不高于 −1 dBTP。静音看一次，再带声音看同一段。按当集检查表记录证据和未验证项。

## 定稿和重建

先读仓库的 `docs/素材同步.md`。仓库的 `tools/episode_release.py` 是归档入口。日常的 `finish.py --bake --quick` 只更新工作底片及成片，不能替代定稿。

1. 新集公开重建前，将已审核的 `cache/compiled/timeline.py` 和字幕同步到 `source/timeline.py`、`video/episode.srt`。把本集的依赖文件、三维脚本、混音程序、定稿语音和环境声、脱敏底图及重建脚本纳入同一版。给每集写好可移植的 `rebuild.sh`，参考第一集的环境准备与 quick、clip、full 三条路径。命令必须从仓库就能运行，不能依赖已安装的个人 Skill、私人 plan、现成混音或工作缓存。
2. 新集重建脚本在准备环境后调用 `"$PY" "$ROOT/tools/episode_release.py" restore "$EP"`。全渲和试片可加 `--layers-only`。用已选逐句音频离线重混，再调用仓库内的 `skills/animated-essay/scripts/finish.py` 或本集等效脚本。quick 用归档恢复的材料，full 从模型和动作生成，再烘焙本地底片。若有本地改动冲突，保留它并在干净目录验证。
3. 用户定稿后复查内容和隐私。在本集完成试片、更新底片后，用 `"$PY" "$ROOT/tools/episode_release.py" freeze "$EP" --version "$VERSION"` 归档。首次归档从版本号 1 开始，格式为小写 v 加正整数。再定稿时按已有清单递增版本。默认工作底片为 `animation.mp4`，第一集加 `--plate aosen.mp4`。仅纳入无声无字底片和索引引用的图层。再用 `verify "$EP"` 检查清单和文件。
4. 明确暂存公开源、定稿素材和该集 `release/`。在干净副本跑快速整片重建、三维试片和换目录工程检查。核对字幕、听感、时长和画幅。有授权时使用单独一行提交标记 `Episode-Release: 01-walk v3`，按实际集名和版本替换。核对远端 main 后再发 `episode-01-walk-v3` 这类标签。提供精确的重建命令与验证结果。
5. 仅在明确要求只保留最新定稿时，等新定稿验收通过并核对本地、远端标签后，再按授权范围移除该集指定旧标签和对应的本地归档备份。保留 Git 提交历史和无关工作文件。日常返修不清理旧定稿。

## 第一集返修的专用入口

从标签 `episode-01-walk-v3` 的干净副本运行 `sh episodes/01-walk/rebuild.sh`，用归档底片重建黏土脸定稿。在命令后加 `clip 52 105` 看手机回想和追问，`clip 229 257` 核对“Life Mem App”的发音和口型，`clip 433 472` 看妈妈抬眼说起新项目，`clip 508 540` 看孩子片尾，`full` 重新渲染全片。保留已手改的工程，分步命令见该集 README。

- **时间**　工程「02 · 合成与声音」、图层索引和 `clip` 使用 12 fps 的源动作帧 1–540。工程「03 · 定稿」、底片与对外成片使用 24 fps，共 921 帧，38.375 秒。按 `source/timing.py` 的 `to_output((f - 1) / 12)` 查源帧 f 对应的成片秒数。逆查用 `source_tick(i)`，参数是从 0 开始的输出帧序号，返回原动作按 24 fps 展开的采样序号。
- **声音**　对白试剪选 v4。一般说话段在上一版 1.12 倍基础上，妈妈再乘 1.06，孩子再乘 1.10。孩子最后两句先由 `source/voice_edit.py` 调整音高、轻重和五处停顿，再乘 1.10。第七句的“App”已经剪进 `audio/lines/07.wav`，用这一条原料重混即可。妈妈说到“生活小剧场了”时轻扬尾音。换录音时重定音节和口型，这些采样点仅适用于本集录音。
- **片尾**　读秒从片名落稳算起。第一集定稿在 899 帧动作后多留 22 帧，保持最后一帧和片名，远处一声鸟鸣渐弱。只加留白时保留前面节奏。
- **返修**　改对白或时序时重建混音、口型和 SRT。图层内容或源帧范围变化时重画图层。三维变更需重新组装工程、渲染受影响的源帧并更新底片。变速边界变化时重新映射画面、声音和图层，再复查工程和交付版同一处动作。试音页、试剪缓存和全套对照图仅在本地保存。
