# 又是被小孩哥数落的一天

[![冬日散步与第五个项目](video/aosen-cover.jpg)](video/aosen-cover.jpg)

[分镜与对白](#分镜与对白) · [中文字幕](video/walk.srt) · [人物模型](../../assets/portraits/README.md) · [奥森空景](../../assets/scenes/aosen-winter/README.md) · [重建方法](#从源码重建)

冬日晴天，妈妈和小孩哥在奥森散步。片长 45 秒，使用两人定稿的冬装模型。13 句普通话对白配上鸟鸣、风和脚步声，没有配乐。

## 开场的草地

[![第一帧的鸟和草地，上图为初版，下图为新版](video/birds-comparison.jpg)](video/birds-comparison.jpg)

第 1–15 帧，三只麻雀和一只灰喜鹊交错啄食草籽，最后几帧振翅。[feeding.py](source/feeding.py) 控制喙与草籽的接触、翼羽和收爪，[meadow.py](source/meadow.py) 生成草穗、落叶和土壤。小孩哥的问话在第 0.95 秒先入，鸟还在草丛里。第 1.25 秒切到跑道，跟拍母子。画面切换时保留连续的人声和口型。

## 手机回想

[![从完整手机桌面推近海马卷卷，其他图标和通知始终模糊](video/phone-focus.jpg)](video/phone-focus.jpg)

小孩哥问完，妈妈愣了一下。画面左边从 4.25 秒起浮现整个手机桌面，5 秒开始用约半秒推近到海马卷卷的图标和名称，右边始终看得见妈妈的反应。其他应用、文件夹、角标和状态栏已在[手机底图](plates/phone-safe.png)中模糊处理。

修改 [captions.py](source/captions.py) 的 `focus` 后，运行 `"$EP/.venv/bin/python" "$EP/source/layers.py" --phone-only` 更新第 52–72 帧，再运行 `"$EP/.venv/bin/python" "$EP/source/plate.py"` 预览工作版。第 52 帧为透明过渡。清单里第四个项目的图层与这个镜头分开。更换截图时可参考 [mask_phone.sh](source/mask_phone.sh)，先按实际位置标定清晰区域，只在本地缓存生成并检查底图。复现本集无需运行这个脚本。

## 从一数到五

[![小孩哥边走边数项目，清单上移，切回小孩哥后出现第五项](video/counting.jpg)](video/counting.jpg)

从“你看啊”到“今天又冒出来一个海马卷卷”用同一个半身跟拍镜头。每伸出一根手指，右侧清单就往上移一格。片尾先看拇指弹开。切回小孩哥的半身镜头后，“⑤ 生活小剧场”出现在画面左上方，停留 1.25 秒。

项目卡片、开场手机和片名都由 [captions.py](source/captions.py) 控制。Pawtale 和老余口述使用 [plates](plates/) 里已裁好的小图标。画内字幕与 [SRT](video/walk.srt) 共用显示文本，去掉末尾的逗号和句号，配音稿保留原断句。

## 人物表演

[![妈妈和小孩哥的表情对照，上排为修改前，下排为修改后](video/expressions.jpg)](video/expressions.jpg)

上排为调整前，下排为发布版。妈妈听见项目名先移开视线，再看向小孩哥。眼睛和眼皮能分别运动，唇角在说话时保持接触，抿嘴随开口减弱。小孩哥数项目时看向妈妈或自己的手，眼珠转动和眨眼可以分别调。第 111、385、310、516 帧分别对应追问、迟疑、数落和片尾抬眼。两个人物的虹膜方向由动画工程控制，定妆工程仍保留原来的眼神。

母子在第 9、28 和 36 秒左右对视，头部带动眼球转向，眼睛保留小块高光。妈妈说完最后一句，镜头切到小孩哥，留给他一次慢眨眼。衣摆内的裤腿跟随躯干，口袋遮住腕部，抬臂时让袖管保留体积。这些改动作用于本集动画，保留原始角色模型便于复用。

### 对照两个渲染版本

如果要比较自己的两版表演，在重新渲染前把 `frames/aosen/` 复制到本集的 `cache/before/`，保留同一时间线的整帧和手部半帧。新版渲染完成后，在仓库根目录运行下面的命令。输出的 `video/acting-comparison.mp4` 左右同步，使用当前混音。镜头范围和裁切位置可在 [compare.py](source/compare.py) 的 `SHOTS` 中调整。把 `--portraits "$EP/cache/expressions.jpg"` 加到命令末尾可另存一张表情对照图。前后两版可以使用不同分辨率的 16∶9 源帧。

```sh
EP=episodes/01-walk
"$EP/.venv/bin/python" "$EP/source/compare.py" "$EP/cache/before"
```

### 妈妈的反应和乌鸦特写

[妈妈的四个表情](video/mother-acting.jpg) · [乌鸦和树枝](video/crow-comparison.jpg)

妈妈的对比图上排是调整前，下排是调整后。从左到右，她听到“海马卷卷”愣住，挑眉追问，听到“半途而废”抿嘴移开目光，最后说漏了新项目，嘴角露出一点笑意。对应第 62、86、346、424 帧。

在 Blender 中选中妈妈的「Portrait · 脸与下颌」网格，可以单独调节放松嘴角、抿嘴、偏嘴、睁眼、蹙眉和单侧挑眉。调整时间和幅度时，参考 `source/performance.py`。对白驱动的开口动作会自动减弱抿嘴的力度。定妆模型和其他穿搭共用的脸型保持不变。

乌鸦对比图左边是原版，右边是新版。第 361–379 帧显示特写模型，保留原有的叫声、抬头、眨眼和转头动作。`source/crow.py` 控制喙、眼睛、分层羽毛和脚爪，`source/perch.py` 沿原枝干构建树皮、节疤和分叉。双脚落在同一段弧面上，镜头焦点落在乌鸦身上。

## 冬日光线

[前一轮试光对比](video/hair-light.jpg)　左边是原始光照，右边是为卷发增加暖色高光后的效果。

`source/winterlight.py` 从每束发丝的横截面计算沿发束的方向。主光形成暖色亮带，天光补足另一侧的层次，发束相叠的位置保持较暗。人物转头时，高光随视角移动。第 106–141 和 433–472 帧的双人侧拍按卷发遮挡隐藏了靠画面左侧的耳钉，正面保留两枚。妈妈两段近景中的光线更柔和，卷发在脸上的投影随之变淡。乌鸦和片尾的手部特写分别对焦。

## 声音与台词

[逐句音频](audio/lines/) · [环境声](audio/bed.wav) · [13 句文本](audio/双人台词.txt)

[晓北和云夏 · 成片选段](audio/试戏/晓北和云夏.mp3) · [晓伊和云夏 · 备选试戏](audio/试戏/晓伊和云夏.mp3)　两段都保留同一版小孩哥，去掉了环境声，方便比较妈妈的演绎。

**妈妈**用辽宁晓北，带一点东北口音。“你是怎么知道”脱口而出，“你又”后稍停再追问。最后三句放轻。“其实……”先试探一下，说到“视频版”时又忍不住加快。

**小孩哥**用云夏。开场先念“海马卷卷”，等半拍再问“是什么”。“今天”和“又”各停一下，看一眼妈妈，最后把“半途而废”四个字压低说完。成片在朗读基础上逐句调整了重音、音高走向和停顿。

[混音脚本](source/mix_readings.py) 对两条干声分别轻压缩，将孩子人声以 270 Hz 为中心衰减 2.7 dB，抑制第一句的突入，稍微托起妈妈的轻声。目标约 −15 LUFS，导出后测量 AAC 成片。[拟音脚本](source/foley.py) 从脚步声的起音生成短音效，手机桌面浮现时轻轻弹响，前四项在右侧逐级升高（988、1109、1245、1480 Hz，声像 +0.20）。拇指弹到位时响一声居中的短木敲。切回半身，第五声在左侧接到 1661 Hz（声像 −0.20）。片名落下时用盖章声收尾。保留原来的乌鸦叫声。

将仓库下载到本地，直接打开[试听页](source/reading_desk.html)即可听单句和两组试戏。运行下方的 `prepare` 会生成整集混音 `audio/mix.wav` 及两条人声 `mom-reading.wav` 和 `boy-dialogue.wav`。

在 Mac 上双击[双人配音.command](双人配音.command)，浏览器会打开本机配音台。点击任一句可试听本集的录音。妈妈可选晓北、晓伊或晓晓。选角色、改文字、调语速，再点“生成配音”即可试听和下载新的 MP3，不会改写本集文件。关闭启动时的终端窗口即可停止服务。

重建这集使用仓库中已选好的合成对白，无需录音或在线朗读。只有主动生成新台词时，[edge-tts](https://github.com/rany2/edge-tts) 会将输入的台词交给微软在线语音服务。第一次启动配音台需要 uv 和网络来安装依赖。单句使用 `audio/lines/01.wav` 到 `13.wav`。语音有单独的断句和多音字读法，字幕保留原文。

## 分镜与对白

| 时间（秒） | 画面和声音 | 台词 |
| --- | --- | --- |
| 0–0.95 | 麻雀和灰喜鹊在草丛里啄草籽。 | |
| 0.95–3.15 | 先听见孩子的声音，0.3 秒后切回红色跑道，孩子边走边抬头。 | 小孩哥　海马卷卷是什么？ |
| 3.15–6.0 | 留一拍给妈妈的反应。第 4.25 秒桌面浮现，轻响后留出辨认时间，第 5 秒推近海马卷卷。 | |
| 6.0–8.55 | 妈妈转头，眉毛扬起来。 | 妈妈　你是怎么知道海马卷卷的？ |
| 8.85–11.35 | 两人对视，妈妈朝孩子靠了靠。 | 妈妈　你又偷看我手机了？ |
| 12.0–12.95 | 小孩哥把手从兜里抽出来。 | 小孩哥　你看啊， |
| 13.1–15.8 | 伸出食指，出现 Pawtale。 | 小孩哥　一开始是那个写小说的网站， |
| 16.0–18.8 | 伸出第二根手指，Pawtale 上移，老余口述弹出。 | 小孩哥　然后是写回忆录的小程序， |
| 19.1–21.15 | 伸出第三根手指，清单增加 Life Mem。 | 小孩哥　然后又是 Life Mem， |
| 21.45–24.35 | 第四根手指。他在“又”字上抬眼，海马卷卷出现。 | 小孩哥　今天又冒出来一个海马卷卷。 |
| 24.9–27.25 | 小孩哥抬头盯着妈妈。 | 小孩哥　你能不能坚持一下啊？ |
| 27.5–29.95 | 妈妈垂下下巴，抿嘴移开目光。 | 小孩哥　不要这么半途而废。 |
| 30.0–31.58 | 低枝上的乌鸦抬头叫了一声，眨眼，转过头。 | |
| 32.2–33.1 | 妈妈犹豫一下，偷看孩子一眼，小声开口。 | 妈妈　其实…… |
| 33.55–35.6 | 停一下，悄悄看孩子的反应。 | 妈妈　还有一个更新的呢。 |
| 36.0–39.25 | 两人同框。妈妈说着说着笑起来。 | 妈妈　我开始做一个视频版的生活小剧场了。 |
| 39.33–40.08 | 小孩哥慢慢眨一次眼，举起四根手指。 | |
| 40.08–42.25 | 手部特写只看手势。四指停约 0.71 秒，再用约 0.29 秒弹开拇指，41.08 秒响起短木敲。 | |
| 42.25–43.50 | 切回半身，小孩哥抬眼看妈妈。左上角出现第五项“生活小剧场”，第五声提示音跟上。 | |
| 43.50–45 | 回到两人和跑道的远景。盖章声落下，片名出现在右侧。 | |

## Blender 工程

工程使用 Blender 5.2 制作，原生画幅 1920 × 1080。时间线每秒 12 帧，共 540 帧。MP4 以每秒 24 帧播放。开场跟拍和手部特写分别由 Blender 多渲染 35 和 25 个半帧，切点前的最后一个姿势保持两帧。其他镜头每个姿势保留两帧。两人的口型以各自音轨的音量为基础，圆唇、闭唇和表情另有关键帧。Cycles 常规镜头 4 次采样，妈妈近景 6 次，乌鸦 8 次，开场草地 12 次，掌心 16 次。

打开 `aosen.blend` 后，可在顶栏切换场景。

- **01 · 冬天的奥森** 包含母子、树林、跑道、鸟、摄像机和灯光。时间线标记可定位到镜头切换。头部与手指的姿态可通过关键帧调整。
- **02 · 合成与声音** 通过视频序列编辑器引用场景 01。轨道 2 放回想、项目名和片名，轨道 3 放字幕，轨道 4 放环境声，轨道 5 放备用妈妈对词版，轨道 6 默认播放双人对白混音。三条音轨都含环境声，每次只开启一条。移动工程时请保留 `layers/` 和 `audio/` 的相对位置。
- 文本编辑器里的「本集 · 台词与时间」列出全部 13 句对白。单独的 SRT 供剪辑用，播放已带字幕的 MP4 时可关闭外挂字幕。

## 手部动作

[![拇指展开，左边是修改前，右边是修改后](video/palm-comparison.jpg)](video/palm-comparison.jpg)

左边是第 506 帧的原版，右边是新版。`source/hands.py` 控制掌心、指腹、指尖和拇指根部的形状，`source/palm.py` 让掌纹随手掌一起弯曲。另见[点数第二根手指](video/hand-detail.jpg)。

在小孩哥的集合中选中「左手 · 计数」或「右手 · 点数」，查看网格数据里的形态键。每根手指有六档弯曲，形态之间插值。第 157、193、229 和 259 帧依次指向四根手指。第 482–507 帧使用 122 mm 镜头和浅景深，焦点跟随掌心。拇指从第 490.5 帧开始沿弧线弹开，到第 494 帧完全伸直。第 508 帧回到半身，左上角第五项保留到第 522 帧。渲染脚本在这一段采样每个整帧和相邻整帧之间的姿势，输出到 `frames/aosen/f####.png` 和 `g####.png`。

## 从源码重建

在 macOS 或 Linux 上先安装 uv、FFmpeg 和 ffprobe，FFmpeg 需支持 libx264。此次制作使用 macOS、FFmpeg 7.1.1 和 Blender Python 5.2.6。克隆仓库后在根目录执行，任选一行。

| 目标 | 命令 | 本集目录下的输出 |
| --- | --- | --- |
| 从无字动画重新混音、加字幕、合成并检查 | `sh episodes/01-walk/rebuild.sh` | `video/aosen-quick.mp4` |
| 从模型试渲手机镜头 | `sh episodes/01-walk/rebuild.sh clip 52 72` | `cache/clips/0052-0072.mp4` |
| 从模型重新渲染全片并打包 | `sh episodes/01-walk/rebuild.sh full` | `aosen.blend`、`video/aosen-dubbed.mp4`、`video/aosen-blender.zip` |

默认使用 CPU，支持 Metal 的 Mac 可以在后两条命令末尾加 `--metal`。快速版使用[归档里的无声底片](release/plates/aosen.mp4)，保留全部 60 个中间帧。底片已经压缩，快速合成与逐帧导出会有细微画质差异。三维模型、灯光或动作有变化时，先完整渲染，再运行 `episodes/01-walk/.venv/bin/python episodes/01-walk/source/plate.py --bake` 更新底片。仅改字幕、手机插图或混音可合成本地版。

### 日常编辑与定稿

[归档清单](release/manifest.json)记录底片、图层索引和每个文件的 SHA-256。v1 的 79 份图层使用 60 张不同的 PNG。完整克隆、浅克隆和源码 ZIP 都包含恢复所需的数据。运行重建入口会核验清单并还原原文件名。试片和全渲只恢复图层。恢复遇到手改文件会停止并保留它。

日常编辑用下面的分步命令。首次准备先恢复工作副本，修改后用 `"$PY" "$EP/source/plate.py"` 合成本地版，改三维时先更新底片。工作目录 `layers/` 和 `plates/*.mp4` 不随提交同步。确认定稿后才按[归档步骤](../../docs/素材同步.md)发布新版。

### 分步执行

从仓库根目录执行。准备好 uv、FFmpeg 和 ffprobe。这里将混音合成与 Blender 分成两个 Python 环境。下列命令已按 macOS 的路径编写。若已有装好 bpy 的 Python，可用环境变量 `BLENDER_PYTHON` 指向其可执行文件的绝对路径。

```sh
EP=episodes/01-walk
uv venv --python 3.12 "$EP/.venv"
uv pip install --python "$EP/.venv/bin/python" -r "$EP/requirements.txt"
uv venv --python 3.13 "$EP/.env-blender"
uv pip install --python "$EP/.env-blender/bin/python" -r "$EP/requirements-blender.txt"
PY="$EP/.venv/bin/python"
"$PY" tools/episode_release.py restore "$EP"
"$PY" "$EP/make.py" check
"$PY" "$EP/make.py" prepare
"$PY" "$EP/make.py" preview --frames 4 62 310 364 506
```

`check` 核对对白、口型、图层和人物输入。`prepare` 从 13 句对白和环境声生成音轨、口型曲线和字幕。`preview` 在 `cache/aosen/` 输出指定帧的三维画面和带字幕的 `review####.jpg`，方便先看神态、乌鸦和掌心。支持 Metal 的 Mac 可以在 `preview`、`clip` 或 `render` 命令末尾加 `--metal`。

先按[动画制作规范](../../docs/动画制作规范.md)挑一个最担心的动作做带声试片。例如核对妈妈的追问，用下面的命令单独渲染第 52 至 141 帧。结果在 `cache/clips/0052-0141.mp4`。命令按当前脚本和口型数据新建场景，正式工程和正式帧保持原样。想看手部特写，可把范围换成 `482 507`。

```sh
"$PY" "$EP/make.py" clip --span 52 141
```

确认关键动作后，继续生成工程和全片。

```sh
"$PY" "$EP/make.py" project
"$PY" "$EP/make.py" render
"$PY" "$EP/make.py" export
"$PY" "$EP/make.py" verify
```

- `project` 生成 `aosen.blend`，会覆盖同名工程，手工修改后请先另存。`render` 使用磁盘上的工程重新渲染全部帧。中断后可用 `"$EP/.env-blender/bin/python" "$EP/source/story.py" --resume --render` 只补缺帧。
- `export` 在 `video/` 生成双人对白版 `aosen-dubbed.mp4`、环境声版 `aosen.mp4`、妈妈对词版 `aosen-mom.mp4`，以及 `opening.mp4`、`phone-focus.mp4`、`reaction.mp4`、`hand-study.mp4`、`slow-hand.mp4`、`fifth.mp4` 和可移动的 `aosen-blender.zip`。完整解压后打开其中的工程即可编辑。成片、工程包和缓存不随 Git 分发。
- `verify` 核对双人版画幅、时长、响度、每句对白与混音的同步情况、口型数据、手机和清单画面、五声提示音的音高和声像、跟拍及拇指展开时的中间帧和工程包内容。

## 改台词或拍下一集

下一集可用 [生活小剧场 Skill](../../skills/animated-essay/SKILL.md) 从随笔开始。下表说明如何修改本集。

| 要调整的部分 | 从哪里改 |
| --- | --- |
| 台词和时间 | 编辑 [timeline.py](source/timeline.py) 的 `CUES` 和时长，替换 `audio/lines/` 的对应编号 WAV，并在 [performance.py](source/performance.py) 中对齐圆唇和闭唇的时刻。运行 `prepare` 后按需更新图层，再重建工程和画面。 |
| 字幕和片名 | [captions.py](source/captions.py) 负责排版。运行 `"$PY" "$EP/source/layers.py"` 重画字幕和片名，需要本机有相应中文字体。重新排版会更新 `layers/strips.json` 和图层，随后重建工程。用当前字幕合成无需本地中文字体或手机原图。 |
| 表情和走位 | [performance.py](source/performance.py) 设置表情节奏。[expressions.py](source/expressions.py)、[lids.py](source/lids.py) 和 [gaze.py](source/gaze.py) 控制脸型、眼皮和视线。[walkrig.py](source/walkrig.py) 与 [acting.py](source/acting.py) 控制行走、转头和手势。 |
| 场景与镜头 | [story.py](source/story.py) 编排镜头，[film.py](source/film.py) 组装灯光和场景。单独复用奥森可打开[独立场景](../../assets/scenes/aosen-winter/aosen-winter.blend)。 |

这套时长、动作关键帧和混音参数对应本集。拍新故事时可以沿用人物与场景，重新安排分镜、动作、对白和停顿。
