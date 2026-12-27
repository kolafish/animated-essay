# 动画随笔

## 生活小剧场

[第一集 · 又是被小孩哥数落的一天](episodes/01-walk/README.md)　冬天的奥森，妈妈和小孩哥边走边聊。小孩哥掰着手指，数起妈妈最近做的项目。45 秒，1920 × 1080，24 fps，普通话双人对白，中文字幕。

[![冬天的奥森，母子在红色跑道上停步，小孩哥伸出第五根手指](episodes/01-walk/video/aosen-cover.jpg)](episodes/01-walk/README.md)

[分镜与对白](episodes/01-walk/README.md#分镜与对白) · [数到第五个项目](episodes/01-walk/video/counting.jpg) · [鸟和草籽](episodes/01-walk/video/birds-comparison.jpg) · [母子表情](episodes/01-walk/video/expressions.jpg) · [拇指展开](episodes/01-walk/video/palm-comparison.jpg) · [乌鸦特写](episodes/01-walk/video/crow-comparison.jpg) · [中文字幕](episodes/01-walk/video/walk.srt)

## 生成这支视频

要重现第一集定稿，请下载 [v1 源码包](https://github.com/kolafish/animated-essay/archive/refs/tags/episode-01-walk-v1.zip) 并解压。日常制作使用 main，版本标签固定当时的脚本、配音和素材。

在 macOS 或 Linux 准备好 [uv](https://docs.astral.sh/uv/) 和带有 `ffprobe`、`libx264` 的 FFmpeg。下载仓库后，在根目录运行一条命令。

```sh
sh episodes/01-walk/rebuild.sh
```

打开 `episodes/01-walk/video/aosen-quick.mp4` 就能看完整的 45 秒。脚本先核验[本集定稿](episodes/01-walk/release/manifest.json)，自动恢复底片和图层。下载源码 ZIP 或浅克隆均可，无需拉取 Git 历史。脚本将仓库里的无字动画、13 句对白、环境声、字幕和插图合在一起，检查音画同步、响度、[手机推近](episodes/01-walk/video/phone-focus.jpg)、五张项目卡片、提示音声像和手部特写。首次运行需要下载 Python 依赖。无需 Blender、配音账号或私人截图。

要改三维表演，可在新下载的仓库里运行 `sh episodes/01-walk/rebuild.sh full`。它会从人物模型和场景代码生成 Blender 工程、逐帧渲染，并输出 `episodes/01-walk/video/aosen-dubbed.mp4`。也可以[先试渲一个镜头](episodes/01-walk/README.md#从源码重建)。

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

[动画制作规范](docs/动画制作规范.md) · [可复制的单集检查表](docs/单集检查表.md)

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

第一集用这对冬装角色完成了散步、转头、眨眼、说话和数手指的动作。妈妈的五套穿搭共用同一套脸部、眼睛、耳饰与卷发网格。

[![妈妈的五套穿搭](assets/portraits/renders/wardrobe.png)](assets/portraits/wardrobe.md)

[五套造型的 Blender 工程](assets/portraits/wardrobe.blend) · [逐套查看透明全身图](assets/portraits/wardrobe.md)

## 母子角色

| 妈妈 · 正脸 | 妈妈 · 全身 | 儿子 · 全身 |
|:---:|:---:|:---:|
| [<img src="assets/characters/mother-front.png" alt="妈妈的正脸，长卷发、金色耳钉和微笑" width="240">](assets/characters/mother-front.png) | [<img src="assets/characters/mother.png" alt="长卷发、灰卫衣的妈妈" width="200">](assets/characters/mother.png) | [<img src="assets/characters/son.png" alt="穿浅蓝色抓绒衫的儿子" width="160">](assets/characters/son.png) |
| 1254 × 1254 | 1024 × 1536 | 1024 × 1536 |

角色素材均为透明背景 PNG。妈妈的正脸与五套全身图由三维定稿渲染，脸颊稍圆，双唇自然合拢，嘴角微微上扬。

## 妈妈的三套日常穿搭

| 条纹毛衣和米白牛仔裤 | 白色长袖和橄榄绿工装裤 | 灰色开衫和深蓝牛仔裤 |
|:---:|:---:|:---:|
| [<img src="assets/characters/mother-outfits/01-striped-knit.png" alt="妈妈穿条纹毛衣、米白牛仔裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/01-striped-knit.png) | [<img src="assets/characters/mother-outfits/02-olive-cargo.png" alt="妈妈穿白色长袖、橄榄绿工装裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/02-olive-cargo.png) | [<img src="assets/characters/mother-outfits/03-grey-cardigan.png" alt="妈妈穿灰色麻花针织开衫、深蓝牛仔裤和米白色老爹鞋" width="240">](assets/characters/mother-outfits/03-grey-cardigan.png) |

三套穿搭均为 1024 × 1536 的透明背景 PNG，点击图片可查看原图。

## 母子冬季户外穿搭

| 小孩哥 · 深蓝色连帽羽绒服 | 妈妈 · 白色收腰羽绒服 |
|:---:|:---:|
| [<img src="assets/characters/son-outfits/01-navy-parka.png" alt="小孩哥穿深蓝色连帽羽绒服，搭配深色运动裤和蓝白运动鞋" width="208">](assets/characters/son-outfits/01-navy-parka.png) | [<img src="assets/characters/mother-outfits/04-white-parka.png" alt="妈妈穿棕色绒领白羽绒服，搭配黑色紧身牛仔裤和米黄色短筒雪地靴" width="260">](assets/characters/mother-outfits/04-white-parka.png) |

两张全身图均为 1024 × 1536 的透明背景 PNG。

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
