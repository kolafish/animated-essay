# 妈妈的五套穿搭

![五套造型合照](renders/wardrobe.png)

[灰卫衣正脸透明图](../characters/mother-front.png) · [下载 Blender 工程](wardrobe.blend) · [查看高清合照](renders/wardrobe.png)

五套造型直接继承[冬装母版](winter-pair.blend)的眉眼、浅雀斑、右颊梨涡和单侧扬起的嘴角。脸壳、眼球网格、耳朵、莫比乌斯金环和深栗色大波浪共用数据。带形态键的部件各自保留一份网格，五人同框时可以分别转眼、眨眼、挑眉和说话。

| 造型 | 透明全身图，1024 × 1536 |
| --- | --- |
| 猫咪卫衣、青绿运动裤 | [00 · 下载 PNG](../characters/mother.png) |
| 条纹针织衫、米白牛仔裤 | [01 · 下载 PNG](../characters/mother-outfits/01-striped-knit.png) |
| 白色长袖、橄榄绿工装裤 | [02 · 下载 PNG](../characters/mother-outfits/02-olive-cargo.png) |
| 灰色麻花开衫、深蓝牛仔裤 | [03 · 下载 PNG](../characters/mother-outfits/03-grey-cardigan.png) |
| 白色羽绒服、黑色紧身裤、米黄色雪地靴 | [04 · 下载 PNG](../characters/mother-outfits/04-white-parka.png) |

## 在 Blender 里使用

打开工程后，在大纲视图中选择对应编号的集合，移动集合顶层的空物体即可调整整个人物的位置。每套造型已标记为集合资产。贴图都打包在工程中，可以单独携带这个文件。

日常装的上衣、袖子、手、包、裤子和鞋分别建模。衣服正面用原图贴图，背面和遮挡处按可见轮廓补全，大角度转身时材质接缝可能更明显。手插口袋、握包带均为固定姿势。面部可直接[设置动画](README.md#为新一集编排表情)，身体仍是定妆姿势。只有冬装发尾挂在羽绒服上，其余四套可以独立追加。行走或布料模拟需要按镜头另做绑定，冬装先[还原站姿](README.md#如何查看和调整)。

## 重新生成与核验

在本目录运行以下命令。支持 Metal 的 Mac 可用下列参数，其他设备删去 `--metal`。保留 `--save` 会更新本页链接的工程和渲染图，去掉它会把试渲染写到 `work/`。工程默认画幅与合照均为 3502 × 1536。只重建工程并保留现有预览时，运行 `wardrobe.py --save --views`，末尾的视图列表留空。

```sh
../../episodes/01-walk/.env-blender/bin/python wardrobe.py --views all 0 1 2 3 4 --samples 7 --size 1536 --save --metal
../../episodes/01-walk/.env-blender/bin/python check_wardrobe.py
```

首次克隆可直接运行第二条命令。没有本地分套试装图时，校验脚本会读取 `assets/characters/` 的对应定稿图。校验脚本重新打开两个工程，逐一比较头部网格、形态键、UV、颜色和材质，检查独立表情、发尾挂钩、贴图数据、眼眶及眼皮边界，以及母子八张透明图的尺寸与留白。加 `--expressions` 可在 `work/expressions.png` 查看五套造型同框做不同表情，工程中的定妆状态保持不变。

## 同步常用角色素材

妈妈的服装原图保存在 `textures/`，小孩哥的冬装原图在 [son-outfits](../characters/son-outfits/01-navy-parka.png)。建模时用它们做 UV 贴图。发布的透明图另存到 `../characters/`，供排版与选角使用。

要发布新版透明图，先按上方第一条命令重新生成五套造型，再在本目录运行以下命令。先拍妈妈的正脸，再拍小孩哥的[正脸](../characters/son-front.png)和[全身](../characters/son-winter.png)。两张正脸图均为 1254 × 1254。同步时会检查两张正脸图和六张全身像，再写入常用素材目录。

```sh
../../episodes/01-walk/.env-blender/bin/python publish_looks.py --metal
../../episodes/01-walk/.env-blender/bin/python publish_looks.py --boy --metal
../../episodes/01-walk/.env-blender/bin/python publish_looks.py --sync
../../episodes/01-walk/.env-blender/bin/python check_wardrobe.py
```
