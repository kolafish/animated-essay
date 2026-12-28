# 动画随笔

## 生活小剧场

[<img src="assets/portraits/renders/pair.png" width="540" alt="冬装母子全身定妆。妈妈穿白色羽绒服，小孩哥穿深蓝外套，手插在兜里">](assets/portraits/renders/pair.png)

[第一集 · 又是被小孩哥数落的一天](episodes/01-walk/README.md)　冬天的奥森，小孩哥掰着手指数妈妈最近做的项目。数到第四个，他问“你能不能坚持一下啊？”妈妈犹豫了好一会儿才开口，“其实……”

**第一集定稿 v4**　38.375 秒，1920 × 1080，24 fps，辽宁晓北和小孩哥 B 童声，中文字幕。

[听开场](episodes/01-walk/audio/lines/01.wav) · [听“然后又是 Life Mem”](episodes/01-walk/audio/lines/07.wav) · [听“不要这么半途而废”](episodes/01-walk/audio/lines/10.wav) · [听妈妈说起新点子](episodes/01-walk/audio/lines/13.wav)

[成片封面](episodes/01-walk/video/aosen-cover.jpg) · [分镜与对白](episodes/01-walk/README.md#分镜与对白) · [数到第五个项目](episodes/01-walk/video/counting.jpg) · [鸟和草籽](episodes/01-walk/video/birds-comparison.jpg) · [母子表情](episodes/01-walk/video/expressions.jpg) · [拇指展开](episodes/01-walk/video/palm-comparison.jpg) · [乌鸦特写](episodes/01-walk/video/crow-comparison.jpg) · [中文字幕](episodes/01-walk/video/walk.srt)

## 生成这支视频

下载 [第一集 v4 源码包](https://github.com/kolafish/animated-essay/archive/refs/tags/episode-01-walk-v4.zip) 并解压。在 macOS 或 Linux 准备好 [uv](https://docs.astral.sh/uv/) 和带有 `ffprobe`、`libx264` 的 FFmpeg。在仓库根目录运行以下命令。

```sh
sh episodes/01-walk/rebuild.sh
```

打开 `episodes/01-walk/video/aosen-quick.mp4` 观看全片。脚本核验[定稿清单](episodes/01-walk/release/manifest.json)，恢复已渲染的无字动画和图层，合成 13 句对白、环境声、字幕和插图。首次运行需要下载 Python 依赖。快速合成无需 Blender、配音账号或私人截图。

要看三维表演，在干净副本中运行 `sh episodes/01-walk/rebuild.sh clip 380 432`，看妈妈说“还有一个更新的呢”时的神态和手势。换成 `clip 508 540` 看孩子的片尾反应。这里填的是 Blender 的 **12 fps 动作帧号**，输出视频按对白节奏映射到 24 fps。完整重渲用 `sh episodes/01-walk/rebuild.sh full`。详见[试片与完整重建](episodes/01-walk/README.md#从源码重建)。

打开 Blender 工程时，在「02 · 合成与声音」按源帧编辑，在「03 · 定稿」按成片节奏复看。全片 921 帧，片名落稳后多留 22 帧，远处传来一声鸟鸣。日常制作使用 `main`，复现第一集定稿使用标签 `episode-01-walk-v4`。

## 做下一集

在 Codex 里使用 [生活小剧场 Skill](skills/animated-essay/SKILL.md)，给一段随笔就可以开始，照片和截图可选。可以像这样描述想拍的场面。

> 用 $animated-essay 做下一集。今天在奥森散步，小孩哥突然停下来，把脚尖对齐跑道上的白线。我们都没说话，我也退回去跟他站齐。沿用冬装，先给我看看分镜。

在新电脑首次安装时，从本仓库根目录执行以下命令。若目标已存在，先核对本地版本。打开新对话即可按名称调用。

```sh
skills="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills"
test -e "$skills/animated-essay" || cp -R skills/animated-essay "$skills/"
```

Skill 帮助 Codex 从原文排分镜和字幕，调出母子与奥森试位，按新剧情编排三维动作、声音和剪辑，最后核对成片。下一集单独建目录，沿用已经定稿的人物。参考[穿搭与场景清单](skills/animated-essay/references/plan.md)和[制作、返修与复现步骤](skills/animated-essay/references/production.md)。

[第一集最佳实践](docs/最佳实践.md) · [动画制作规范](docs/动画制作规范.md) · [可复制的单集检查表](docs/单集检查表.md)

先用实际台词和机位检查表情、手势、光照及配角特写。例如，按[试片说明](episodes/01-walk/README.md#从源码重建)渲染第 52–141 帧，就能单独看妈妈听见“海马卷卷”到追问的带声片段。

| 想复用的内容 | 打开或运行 |
| --- | --- |
| 妈妈和小孩哥、五套穿搭 | [冬装人物](assets/portraits/winter-pair.blend) 和 [衣橱](assets/portraits/wardrobe.blend) 可直接在 Blender 里追加集合。 |
| 跑道、树林、冬日光照、四种鸟 | [独立场景](assets/scenes/aosen-winter/README.md) 保留机位与鸟的动作，可以换人物。 |
| 人物表演、运镜、配音和合成 | 按[第一集的重建说明](episodes/01-walk/README.md#从源码重建)生成可编辑工程、预览、成片和工程包。 |

日常只同步代码、规范、定稿素材和少量预览。单集定稿时更新一次 `release/`，用版本标签固定当时的代码和素材。制作人员参见[日常同步与定稿归档](docs/素材同步.md)。实拍参考、原始截图、临时录音、逐帧渲染和成片留在本地。下载仓库或生成视频都不会启用推送。

## 母子三维定妆

[<img src="assets/portraits/renders/duo.png" alt="妈妈和小孩哥的冬装三维近景" width="640">](assets/portraits/renders/duo.png)

[冬装模型与预览生成方法](assets/portraits/README.md) · [Blender 人物工程](assets/portraits/winter-pair.blend) · [全身合照](assets/portraits/renders/pair.png)

妈妈的深栗色长发斜分，耳前清爽，鼻梁和两颊有浅雀斑。小孩哥松着肩膀，眉毛一高一低，右眉梢上方有一颗浅印。冬装母子和妈妈的五套穿搭内置[系列面部系统](assets/portraits/README.md#为新一集编排表情)。新集沿用黏土脸壳、眼球、眉毛、眼皮和八种口型，按当集台词编排[视线、眨眼与对白](episodes/01-walk/README.md#人物表演)。

[![妈妈的五套穿搭](assets/portraits/renders/wardrobe.png)](assets/portraits/wardrobe.md)

[五套造型的 Blender 工程](assets/portraits/wardrobe.blend) · [逐套查看透明全身图](assets/portraits/wardrobe.md)

## 母子角色

| 妈妈 · 正脸 | 小孩哥 · 正脸 |
|:---:|:---:|
| [<img src="assets/characters/mother-front.png" alt="妈妈的斜分长发、浅雀斑和金环" width="280">](assets/characters/mother-front.png) | [<img src="assets/characters/son-front.png" alt="小孩哥的短眉、翘发和眉梢上方的浅印" width="280">](assets/characters/son-front.png) |

正脸和全身图均由三维母版渲染，点击图片可查看透明背景 PNG。另见[妈妈的灰卫衣造型](assets/characters/mother.png)。小孩哥的[二维概念图](assets/characters/son.png)和[羽绒服原始贴图](assets/characters/son-outfits/01-navy-parka.png)单独保留。

## 妈妈的三套日常穿搭

| 条纹毛衣和米白牛仔裤 | 白色长袖和橄榄绿工装裤 | 灰色开衫和深蓝牛仔裤 |
|:---:|:---:|:---:|
| [<img src="assets/characters/mother-outfits/01-striped-knit.png" alt="妈妈穿条纹毛衣、米白牛仔裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/01-striped-knit.png) | [<img src="assets/characters/mother-outfits/02-olive-cargo.png" alt="妈妈穿白色长袖、橄榄绿工装裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/02-olive-cargo.png) | [<img src="assets/characters/mother-outfits/03-grey-cardigan.png" alt="妈妈穿灰色麻花针织开衫、深蓝牛仔裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/03-grey-cardigan.png) |

三套穿搭均为 1024 × 1536 的透明背景 PNG，点击图片可查看原图。

## 母子冬季户外穿搭

| 小孩哥 · 深蓝色连帽羽绒服 | 妈妈 · 白色收腰羽绒服 |
|:---:|:---:|
| [<img src="assets/characters/son-winter.png" alt="小孩哥穿深蓝色连帽羽绒服，搭配深色运动裤和蓝白运动鞋" width="208">](assets/characters/son-winter.png) | [<img src="assets/characters/mother-outfits/04-white-parka.png" alt="妈妈穿白色羽绒服，搭配黑色紧身牛仔裤和米黄色短筒雪地靴" width="260">](assets/characters/mother-outfits/04-white-parka.png) |

两张全身图均为透明背景 PNG。

## 家里的两张书桌

[![客厅全景](assets/scenes/home-study/room.png)](assets/scenes/home-study/room.png)

| [妈妈的书桌](assets/scenes/home-study/mother-desk.png) | [孩子的书桌与懒人沙发](assets/scenes/home-study/study-corner.png) | [大沙发](assets/scenes/home-study/sofa.png) |
|:---:|:---:|:---:|
| ![电脑、台灯和零食](assets/scenes/home-study/mother-desk.png) | ![窗前学习区和云朵抱枕](assets/scenes/home-study/study-corner.png) | ![花朵抱枕、毛绒玩具和童书](assets/scenes/home-study/sofa.png) |

## 圣诞餐厅与两只蜜袋鼯

[![餐厅全景，左边是餐桌和圣诞树挂饰，右边的笼子里有两只蜜袋鼯、薄荷绿跑轮和杏色滑梯](assets/scenes/dining-room/room.png)](assets/scenes/dining-room/room.png)

## 冬天的奥森

[![冬日阳光下的跑道、树林与草地](assets/scenes/aosen-winter/preview.jpg)](assets/scenes/aosen-winter/README.md)

红色跑道绕过大树，阳光把树影拉长。乌鸦和喜鹊停在枝头，灰喜鹊从低枝跳进草丛，和麻雀一起啄食草籽。

[独立场景工程](assets/scenes/aosen-winter/aosen-winter.blend) · [机位和鸟群的使用说明](assets/scenes/aosen-winter/README.md)
