# 又是被小孩哥数落的一天

[![冬日散步与第五个项目](video/aosen-cover.jpg)](video/aosen-cover.jpg)

[分镜与对白](#分镜与对白) · [中文字幕](video/walk.srt) · [人物模型](../../assets/portraits/README.md) · [奥森空景](../../assets/scenes/aosen-winter/README.md) · [重建方法](#从源码重建)

冬日晴天，妈妈和小孩哥在奥森散步。小孩哥掰着手指数到第四个，妈妈才小声说，还有个更新的。一说起新点子，她又忍不住笑了。

**定稿 v4** 采用[新版母子冬装](../../assets/portraits/renders/pair.png)，片长 38.375 秒，1920 × 1080，24 fps，共 921 帧。13 句对白使用辽宁晓北和小孩哥 B 童声，配上鸟鸣、风和脚步声。从仓库根目录运行 `sh episodes/01-walk/rebuild.sh`，打开 `video/aosen-quick.mp4` 观看带声版。[定稿镜头说明和练习方法](../../docs/最佳实践.md)记录了两人的造型、语气和节奏。

以下秒数按成片计。文中的三维帧号取自 12 fps 动作工程，可在 Blender 场景 01 中定位。

## 开场的草地

[![第一帧的鸟和草地，上图为初版，下图为新版](video/birds-comparison.jpg)](video/birds-comparison.jpg)

第 1–15 帧，三只麻雀和一只灰喜鹊交错啄食草籽，最后几帧振翅。[feeding.py](source/feeding.py) 控制喙与草籽的接触、翼羽和收爪，[meadow.py](source/meadow.py) 生成草穗、落叶和土壤。小孩哥的问话在第 0.83 秒先入，鸟还在草丛里。第 1.08 秒切到跑道，跟拍母子。画面切换时保留连续的人声和口型。

## 手机回想

[![从完整手机桌面推近海马卷卷，其他图标和通知始终模糊](video/phone-focus.jpg)](video/phone-focus.jpg)

小孩哥问完，妈妈愣了一下。画面左边从第 3.59 秒起浮现整个手机桌面，4.26 秒开始用约半秒推近到海马卷卷的图标和名称，右边始终看得见妈妈的反应。其他应用、文件夹、角标和状态栏已在[手机底图](plates/phone-safe.png)中模糊处理。

修改 [captions.py](source/captions.py) 的 `focus` 后，运行 `"$EP/.venv/bin/python" "$EP/source/layers.py" --phone-only` 更新第 52–72 帧，再运行 `"$EP/.venv/bin/python" "$EP/source/plate.py"` 预览工作版。第 52 帧为透明过渡。清单里第四个项目的图层与这个镜头分开。更换截图时可参考 [mask_phone.sh](source/mask_phone.sh)，先按实际位置标定清晰区域，只在本地缓存生成并检查底图。复现本集无需运行这个脚本。

## 从一数到五

[![小孩哥边走边数项目，清单上移，切回小孩哥后出现第五项](video/counting.jpg)](video/counting.jpg)

小孩哥只说“然后又是 Life Mem”，底部字幕和 SRT 与口播一致。右侧卡片写全名 Life Mem App，记下走过的路线，海马卷卷把照片串成日记。第三、四张卡在名字下各留一行说清用途，这样，开场那句“海马卷卷是什么？”就有了答案。

从“你看啊”到“今天又冒出来一个海马卷卷”用同一个半身跟拍镜头。每伸出一根手指，右侧清单就往上移一格。片尾先看拇指弹开。切回小孩哥的半身镜头后，“⑤ 生活小剧场”出现在画面左上方，停留 26 个输出帧，约 1.08 秒。

项目卡片、开场手机和片名都由 [captions.py](source/captions.py) 控制。Pawtale 和老余口述使用 [plates](plates/) 里已裁好的小图标。画内字幕与 [SRT](video/walk.srt) 共用显示文本，去掉末尾的逗号和句号，配音稿保留原断句。

## 人物表演

[![妈妈和小孩哥的表情对照，上排为修改前，下排为修改后](video/expressions.jpg)](video/expressions.jpg)

上排为调整前的黏土脸，下排为定稿造型。第 117、170、415、516 帧分别对应妈妈抓包时的挑眉、小孩哥数第一个项目、妈妈轻点食指和片尾抬眼。用[小孩哥三面定妆对比](video/winter-fit.jpg)看刘海和眉眼，再看[冬日实景近景](video/hair-light.jpg)检查皮肤细节。眼皮沿眼球合拢，口型在脸壳表面切换，脸颊和下巴一直保持原形。

母子在第 7.7、23 和 29.6 秒左右对视。说“你又偷看我手机了”时，妈妈靠镜头的一边眉毛微挑，另一边轻轻压下。到“更新”时手腕先动，食指在第 415 帧轻轻一点。收手时短暂闭眼微笑，第 426–428 帧完全合眼，第 432 帧重新睁眼。妈妈说完最后一句，镜头切到小孩哥，他慢慢眨一次眼，在第 476、477 帧完全合眼。小孩哥的头部连同头发和耳朵在[系列母版](../../assets/portraits/README.md)中放大了 10.5%。[本集表演脚本](source/expressions.py)直接控制母版已有的五官，头部比例沿用母版。

### 对照两个渲染版本

如果要比较自己的两版表演，在重新渲染前把 `frames/aosen/` 复制到本集的 `cache/before/`，保留同一时间线的整帧和半帧。新版渲染完成后，在仓库根目录运行下面的命令。输出的 `video/acting-comparison.mp4` 左旧右新，使用当前混音。镜头范围和裁切位置可在 [compare.py](source/compare.py) 的 `SHOTS` 中调整。前后两版可以使用不同分辨率的 16∶9 源帧。

```sh
EP=episodes/01-walk
"$EP/.venv/bin/python" "$EP/source/compare.py" "$EP/cache/before" \
  --portraits "$EP/cache/expressions.jpg" --mother "$EP/cache/mother-acting.jpg"
```

### 妈妈的反应和乌鸦特写

[妈妈定妆前后对照](video/mother-look.jpg) · [妈妈的四个表情](video/mother-acting.jpg) · [乌鸦和树枝](video/crow-comparison.jpg)

妈妈的对比图上排是调整前，下排是调整后。从左到右，她先问孩子怎么知道“海马卷卷”，接着挑眉追问，后来抬手承认还有个新项目，最后闭眼一笑。对应第 86、117、415、428 帧。

在 Blender 场景「01 · 冬天的奥森」里切到 Cycles 渲染视图，展开人物头部。

- 选中「黏土 · 脸壳」，在物体自定义属性里调「口型」。0 放松闭唇、1 微笑、2 妈妈抿嘴或孩子撇嘴、3 微张、4 E、5 A、6 O、7 笑开。每帧只选一格，关键帧用常量插值，半帧也保持原图案。
- 旋转「眼球 · 转动」调整视线。「眉 · 弧线」有提眉、压眉、蹙眉和迟疑四个形态键。眨眼时同步调整同一只眼的上眼皮、下眼皮和睫缘，用相邻两档混合，权重之和为 1。
- [嘴型图集](../../assets/portraits/textures/mouths.png)上排是妈妈，下排是小孩哥，已打包进工程。重画时用合成环境运行 [draw_mouths.py](../../assets/portraits/face_rig/draw_mouths.py)，重建[冬装母版和衣橱](../../assets/portraits/README.md#从源文件重建)，再重建本集工程。只改口型时机可直接调整工程关键帧，或修改 [performance.py](source/performance.py) 后重建。

乌鸦对比图左边是原版，右边是新版。第 361–379 帧显示特写模型，保留原有的叫声、抬头、眨眼和转头动作。`source/crow.py` 控制喙、眼睛、分层羽毛和脚爪，`source/perch.py` 沿原枝干构建树皮、节疤和分叉。双脚落在同一段弧面上，镜头焦点落在乌鸦身上。

## 冬日光线与造型

妈妈的深栗色头发斜分，前额的发束有层次，耳前收干净，露出小金环。鼻梁和两颊留一层淡雀斑，一侧眉毛和嘴角先动。小孩哥的脸颊低而圆，短眉下的眼皮自然垂一点。右眉梢和刘海之间有一颗浅棕色小印，头顶留两撮长短不同的翘发。换装时按[共享造型代码](../../assets/portraits/sculpt/)和[母版说明](../../assets/portraits/README.md)保留这些特征。

追加冬装后，[walkrig.py](source/walkrig.py) 先通过 `face_rig.rest_pose(head)` 还原定妆照里偏向一条腿的静态站姿，再绑定双脚、重心和发尾。停步后把重量偏到一侧，避免静态姿势和步行动作叠加。

[人物绑定](source/walkrig.py)让妈妈的发根随头转动，耳垂以下逐渐跟随外套，发尾落在兜帽外面。手腕末端藏在袋盖后，抽手时切到能弯曲手指的手掌。孩子的姜黄领口和藏蓝帽里由[冬装母版](../../assets/portraits/parkas.py)提供。

[摄影机](source/film.py)沿光轴跟随双眼对焦。单人近景用 f/3，数数、抬手和举五指的半身镜头用 f/4。单人近景与双人对话镜头移出会挡住头部轮廓的灯杆。开场草地、乌鸦和掌心保持各自的焦距与光圈。跑道上方的[树枝](source/park.py)投下斜影。[哈气](source/breath.py)只在几次呼气时出现，离开嘴边后逐渐散开。

## 声音与台词

[13 句定稿录音](audio/lines/) · [双人台词](audio/双人台词.txt) · [成片字幕](video/walk.srt) · [声音素材说明](../../docs/素材同步.md#第一集定稿需要哪些声音)

**妈妈用辽宁晓北。** [反问孩子时](audio/lines/03.wav)说得快，听到他一件件数，声音低下来。“其实……”停半拍，提到“更新的”又有了底气。[最后一句](audio/lines/13.wav)把兴奋放在“生活”“剧”，末尾轻声“了”自然收低。保留东北口音和原来的说话人。

**小孩哥用 B 童声。** [开场](audio/lines/01.wav)边走边问，连续几个“然后”轻轻带过。[第三个项目](audio/lines/07.wav)说到 Mem 就停。[“你能不能坚持一下啊？”](audio/lines/09.wav)后面接[“不要这么半途而废。”](audio/lines/10.wav) 小学生说出大人常用的成语，配上半眯眼，像是这话已经说过很多遍了。

这次以 B 的自然对白为底，在 215 Hz 附近升约 3 个半音，保留 89% 的音高起伏，共振峰乘 1.092，230 Hz 低架均衡减 4 dB，逐句匹配响度。只在齿音突出时压低 6.5–8 kHz，最多减 1.5 dB。可听[“写小说的网站”](audio/lines/05.wav)检查擦音。

**重建用成片速度的 WAV。** [混音脚本](source/mix_readings.py)按 `WINDOWS` 的入点摆放 13 条 48 kHz 双声道 24 位干声，再加上 `audio/park-fx.flac` 的前两个声道。后两个声道只核验[八处提示音](source/foley.py)，不重复叠加。保留最后 22 帧定格期间渐远的鸟鸣。定稿混音测得约 −15.3 LUFS，AAC 真峰约 −1.9 dBTP。

[时间映射](source/timing.py)保留原剪辑的 1.12 倍基准、妈妈再快 6%、孩子再快 10% 和最后两句的局部节奏，供[画面取样](source/exposures.py)与字幕排版。v4 沿用同一无字底片、镜头和手调口型，归档只换第七句底部字幕及其索引文字。录音窗口留有气口，与字幕阅读时间不必等长。不要再次提速、升调或用新音量包络覆盖口型。45 秒的[环境录音](audio/bed.wav)和回排的对词只供动作工程用。

[童声微调脚本](source/voice_edit.py)供有未处理 B 干声时做新试音，需要独立的科学计算和 Praat 环境。它不会在重建时运行。新试音的无声辅音相位可能与当时录制的样本不同，复现定稿直接用逐句录音。原始试音、语音模型和生成缓存均留在本地。

将仓库下载到本地，直接打开[试听页](source/reading_desk.html)即可听单句和两组试戏。运行下方的 `prepare` 会生成定稿混音 `audio/mix.wav`、两条定稿人声 `mom-reading.wav` 和 `boy-dialogue.wav`、环境与拟音轨 `park.wav`、提示音校验轨 `fx-only.wav`，另保留供 12 fps 工程用的 `source-mix.wav` 和 `source-mom-mix.wav`。

在 Mac 上双击[双人配音.command](双人配音.command)，浏览器会打开本机配音台。点击任一句可试听本集的录音。妈妈可选晓北、晓伊或晓晓。在线试读的孩子是云夏，页面里的两组云夏对戏属于早期试音。听小孩哥 B 请点本集单句或整集。选角色、改文字、调语速，再点“生成配音”即可试听和下载新的 MP3，不会改写本集文件。关闭启动时的终端窗口即可停止服务。

重建这集使用仓库中已选好的合成对白，无需录音或在线朗读。只有主动生成新台词时，[edge-tts](https://github.com/rany2/edge-tts) 会将输入的台词交给微软在线语音服务。第一次启动配音台需要 uv 和网络来安装依赖。单句使用 `audio/lines/01.wav` 到 `13.wav`。语音有单独的断句和多音字读法，字幕保留原文。

## 分镜与对白

| 时间（秒） | 画面和声音 | 台词 |
| --- | --- | --- |
| 0.00–0.83 | 麻雀和灰喜鹊在草丛里啄草籽。 | |
| 0.83–2.62 | 先听见孩子的声音，约 0.25 秒后切回红色跑道，孩子边走边抬头。 | 小孩哥　海马卷卷是什么？ |
| 2.62–5.14 | 留一拍给妈妈的反应。第 3.59 秒桌面浮现，轻响后留出辨认时间，第 4.26 秒推近海马卷卷。 | |
| 5.14–7.29 | 妈妈转头，眉毛扬起来。 | 妈妈　你是怎么知道海马卷卷的？ |
| 7.54–9.65 | 两人对视，妈妈朝孩子靠了靠。 | 妈妈　你又偷看我手机了？ |
| 10.19–10.96 | 小孩哥把手从兜里抽出来。 | 小孩哥　你看啊， |
| 11.08–13.27 | 伸出食指，出现 Pawtale。 | 小孩哥　一开始是那个写小说的网站， |
| 13.43–15.71 | 伸出第二根手指，Pawtale 上移，老余口述弹出。 | 小孩哥　然后是写回忆录的小程序， |
| 15.95–17.78 | 伸出第三根手指，Life Mem App 下写着“记下走过的路”。 | 小孩哥　然后又是 Life Mem， |
| 17.86–20.21 | 第四根手指。他在“又”字上抬眼，海马卷卷下写着“把照片串成日记”。 | 小孩哥　今天又冒出来一个海马卷卷。 |
| 20.67–22.42 | 小孩哥抬头盯着妈妈。 | 小孩哥　你能不能坚持一下啊？ |
| 22.60–24.38 | 妈妈垂下下巴，抿嘴移开目光。 | 小孩哥　不要这么半途而废。 |
| 24.42–25.84 | 低枝上的乌鸦抬头叫了一声，眨眼，转过头。 | |
| 26.37–27.13 | 妈妈犹豫一下，偷看孩子一眼，小声开口。 | 妈妈　其实…… |
| 27.51–29.24 | 左手抬到胸前，拇指和食指比出“一点点”，随后收回。 | 妈妈　还有一个更新的呢。 |
| 29.57–32.31 | 说到“视频版”时妈妈扬起下巴，眼睛一亮，又笑着看回孩子。 | 妈妈　我开始做一个视频版的生活小剧场了！ |
| 32.38–33.05 | 小孩哥慢慢眨一次眼，举起四根手指。 | |
| 33.05–34.99 | 手部特写只看手势。四指停约 0.63 秒，再用约 0.26 秒弹开拇指，33.94 秒响起短木敲。 | |
| 34.99–36.10 | 切回半身，小孩哥抬眼看妈妈。左上角出现第五项“生活小剧场”，第五声提示音跟上。 | |
| 36.10–38.38 | 回到两人和跑道的远景。小孩哥仍半眯眼、微撇嘴看着妈妈。盖章声落下，片名出现在右侧。最后多停 22 帧，远处传来一声鸟鸣。 | |

## Blender 工程

工程使用 Blender 5.2 制作，原生画幅 1920 × 1080。动作工程每秒 12 帧，共 540 帧。MP4 以每秒 24 帧播放。开场跟拍和手部特写分别由 Blender 多渲染 35 和 25 个半帧，变速时从这些真实姿势中取帧，不跨镜头补间。对白期间，`audio/mouth.json` 只驱动当前说话的人，再结合圆唇、闭唇和笑意选取嘴型。妈妈听到项目名后微张嘴吸气。平常轻合双唇，听到“半途而废”和说出“其实”后的停顿才短暂抿嘴。常用语音用扁宽的露齿嘴，仅在重读圆唇音使用 O。Cycles 常规镜头 4 次采样，妈妈近景 6 次，乌鸦 8 次，开场草地 12 次，掌心 16 次。

打开 `aosen.blend` 后，可在顶栏切换场景。

- **01 · 冬天的奥森** 包含母子、树林、跑道、鸟、摄像机和灯光。时间线标记可定位到镜头切换。头部与手指的姿态可通过关键帧调整。
- **02 · 合成与声音** 通过视频序列编辑器引用场景 01。轨道 2 放回想、项目名和片名，轨道 3 放字幕，轨道 4 放环境声，轨道 5 放备用妈妈对词版，轨道 6 默认播放动作时间轴的对词混音。
- **03 · 定稿** 使用 921 帧的无字底片和按定稿入点合成的双人混音，图层已映射到 24 fps。两个合成场景的轨道 4 至 6 每次只开启一条。移动工程时请保留 `plates/`、`layers/` 和 `audio/` 的相对位置。改动作后重新渲染、导出，场景 03 会重新生成，有手工修改请先另存。
- 文本编辑器里的「本集 · 台词与时间」和「定稿 · 语速与镜头」分别列出源时码与成片时码。单独的 SRT 供剪辑用，播放已带字幕的 MP4 时可关闭外挂字幕。

## 手部动作

[![拇指展开，左边是修改前，右边是修改后](video/palm-comparison.jpg)](video/palm-comparison.jpg)

左边是第 506 帧的原版，右边是新版。`source/hands.py` 控制掌心、指腹、指尖和拇指根部的形状，`source/palm.py` 让掌纹随手掌一起弯曲。另见[点数第二根手指](video/hand-detail.jpg)。

在小孩哥的集合中选中「左手 · 计数」或「右手 · 点数」，查看网格数据里的形态键。每根手指有六档弯曲，形态之间插值。第 157、193、229 和 259 帧依次指向四根手指。第 482–507 帧使用 135 mm 镜头和浅景深，机位沿画面向右移 22 mm、下移 12 mm。焦点跟随掌心，脸和衣领保持在左边界外。拇指从第 490.5 帧开始沿弧线弹开，到第 494 帧完全伸直。第 508 帧回到半身，左上角第五项保留到第 522 帧。渲染脚本在这一段采样每个整帧和相邻整帧之间的姿势，输出到 `frames/aosen/f####.png` 和 `g####.png`。

## 从源码重建

使用 [第一集 v4 源码包](https://github.com/kolafish/animated-essay/archive/refs/tags/episode-01-walk-v4.zip) 或检出标签 `episode-01-walk-v4`。

在 macOS 或 Linux 上先安装 uv、FFmpeg 和 ffprobe，FFmpeg 需支持 libx264 和 FLAC 解码。此次制作使用 macOS、FFmpeg 7.1.1 和 Blender Python 5.2.6。克隆仓库后在根目录执行，任选一行。

| 目标 | 命令 | 本集目录下的输出 |
| --- | --- | --- |
| 用 v4 底片和逐句录音重建定稿 | `sh episodes/01-walk/rebuild.sh` | `video/aosen-quick.mp4` |
| 核对“Life Mem”的底部字幕与右侧卡片 | `sh episodes/01-walk/rebuild.sh clip 229 257` | `cache/clips/0229-0257.mp4` |
| 试渲新版黏土脸与手势 | `sh episodes/01-walk/rebuild.sh clip 380 432` | `cache/clips/0380-0432.mp4` |
| 从模型试渲手机镜头 | `sh episodes/01-walk/rebuild.sh clip 52 72` | `cache/clips/0052-0072.mp4` |
| 从模型重新渲染全片并打包 | `sh episodes/01-walk/rebuild.sh full` | `aosen.blend`、`video/aosen-dubbed.mp4`、`video/aosen-blender.zip` |

默认使用 CPU，支持 Metal 的 Mac 可以在 clip 或 full 命令末尾加 `--metal`。快速版使用[归档里的无声底片](release/plates/aosen.mp4)。底片已经压缩，快速合成与逐帧导出会有细微画质差异。更新三维后运行 `make.py render` 和 `make.py export`，后者会烘焙新的 24 fps 无字底片、更新场景 03 并生成成片与工程包。仅改字幕、手机插图或混音可合成本地版。

核对定稿时，使用本集已装好依赖的 Python 运行 `python -m unittest discover -s episodes/01-walk/source`。测试逐采样核对双人混音、分轨和提示音，检查口型、台词稿、卡片和字幕。后续确认新版本时再按新审片的实测数据更新基准。

### 日常编辑与定稿

[归档清单](release/manifest.json)记录底片、图层索引和每个文件的 SHA-256。v4 的 79 份图层使用 60 张不同的 PNG。完整克隆、浅克隆和源码 ZIP 都包含恢复所需的数据。运行重建入口会核验清单并还原原文件名。试片和全渲只恢复图层。恢复遇到手改文件会停止并保留它。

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
"$EP/.env-blender/bin/python" "$EP/source/check_drape.py" --all
"$PY" "$EP/make.py" render
"$PY" "$EP/make.py" export
"$PY" "$EP/make.py" verify
```

- `project` 生成 `aosen.blend`，会覆盖同名工程，手工修改后请先另存。`render` 使用磁盘上的工程重新渲染全部帧。中断后可用 `"$EP/.env-blender/bin/python" "$EP/source/story.py" --resume --render` 只补缺帧。
- [check_drape.py](source/check_drape.py) 只读检查工程里头发与双耳、金环及兜帽的表面相交。默认抽查 11 个姿势，`--frames 16.5 86 117 445` 指定帧，`--all` 覆盖 540 个整帧与 60 个半帧。
- `export` 在 `video/` 生成双人对白版 `aosen-dubbed.mp4`、环境声版 `aosen.mp4`、妈妈对词版 `aosen-mom.mp4`，以及 `opening.mp4`、`phone-focus.mp4`、`reaction.mp4`、`mom-gesture.mp4`、`hand-study.mp4`、`slow-hand.mp4`、`fifth.mp4`、`ending-look.mp4` 和可移动的 `aosen-blender.zip`。完整解压后打开其中的工程即可编辑。成片、工程包和缓存不随 Git 分发。
- `verify` 核对双人版画幅、时长、响度、每句对白与混音的同步情况、口型数据、手机和清单画面、八处提示音的音高和声像、跟拍及拇指展开时的中间帧和工程包内容。

## 改台词或拍下一集

下一集可用 [生活小剧场 Skill](../../skills/animated-essay/SKILL.md) 从随笔开始。下表说明如何修改本集。

| 要调整的部分 | 从哪里改 |
| --- | --- |
| 台词和时间 | 按 [混音脚本](source/mix_readings.py) 的 `WINDOWS` 核对入点和长度。台词文字改在 [timeline.py](source/timeline.py) 的 `CUES`，同步台词稿、试听页、字幕图层和 SRT。只换声音时用原片复制视频流，验收其哈希。需要重做口型时才改 [performance.py](source/performance.py) 和表演曲线，在副本试渲。 |
| 字幕和片名 | [captions.py](source/captions.py) 负责排版。运行 `"$PY" "$EP/source/layers.py"` 重画字幕和片名，需要本机有相应中文字体。重新排版会更新 `layers/strips.json` 和图层，随后重建工程。用当前字幕合成无需本地中文字体或手机原图。 |
| 表情和走位 | [clay.py](../../assets/portraits/face_rig/clay.py) 生成脸壳、腮红和嘴型材质。[gaze.py](../../assets/portraits/face_rig/gaze.py) 和 [lids.py](../../assets/portraits/face_rig/lids.py) 控制眼球、眼皮和眉毛。[expressions.py](source/expressions.py) 按 [performance.py](source/performance.py) 的节奏设置关键帧。[walkrig.py](source/walkrig.py) 与 [acting.py](source/acting.py) 控制行走、转头和手势。 |
| 场景与镜头 | [story.py](source/story.py) 编排镜头，[film.py](source/film.py) 组装灯光和场景。单独复用奥森可打开[独立场景](../../assets/scenes/aosen-winter/aosen-winter.blend)。 |

这套时长、动作关键帧和混音参数对应本集。拍新故事时可以沿用人物与场景，重新安排分镜、动作、对白和停顿。
