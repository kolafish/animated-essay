# 妈妈的五套穿搭

![五套造型合照](renders/wardrobe.png)

[灰卫衣正脸透明图](../characters/mother-front.png) · [下载 Blender 工程](wardrobe.blend) · [查看高清合照](renders/wardrobe.png)

五套造型沿用[冬装母子工程](winter-pair.blend)里定稿的圆脸和闭唇浅笑。五个角色共享脸部、眼睛、耳朵和卷发的网格数据。修改其中一个造型的头部网格时，其他四套也会同步变化。

| 造型 | 透明全身图，1024 × 1536 |
| --- | --- |
| 猫咪卫衣、青绿运动裤 | [00 · 下载 PNG](../characters/mother.png) |
| 条纹针织衫、米白牛仔裤 | [01 · 下载 PNG](../characters/mother-outfits/01-striped-knit.png) |
| 白色长袖、橄榄绿工装裤 | [02 · 下载 PNG](../characters/mother-outfits/02-olive-cargo.png) |
| 灰色麻花开衫、深蓝牛仔裤 | [03 · 下载 PNG](../characters/mother-outfits/03-grey-cardigan.png) |
| 白色羽绒服、黑色紧身裤、米黄色雪地靴 | [04 · 下载 PNG](../characters/mother-outfits/04-white-parka.png) |

## 在 Blender 里使用

打开工程后，在大纲视图中选择对应编号的集合，移动集合顶层的空物体即可调整整个人物的位置。每套造型已标记为集合资产。贴图都打包在工程中，可以单独携带这个文件。

日常装的上衣、袖子、手、包、裤子和鞋分别建模。衣服正面用原图贴图，背面和遮挡处按可见轮廓补全，大角度转身时材质接缝可能更明显。手插口袋、握包带均为固定姿势。工程用于查看造型，未绑定行走骨骼、口型或布料模拟。

## 重新生成与核验

在本目录运行以下命令。支持 Metal 的 Mac 可用下列参数，其他设备删去 `--metal`。保留 `--save` 会更新本页链接的工程和渲染图，去掉它会把试渲染写到 `work/`。

```sh
../../episodes/01-walk/.env-blender/bin/python wardrobe.py --views all 0 1 2 3 4 --samples 7 --size 1536 --save --metal
../../episodes/01-walk/.env-blender/bin/python check_wardrobe.py
```

首次克隆可直接运行第二条命令。没有本地分套试装图时，校验脚本会读取 `assets/characters/` 的对应定稿图。校验脚本重新打开两个工程，逐一比较头部网格、UV、颜色和材质，检查贴图数据、网格封闭性、透明全身图尺寸与边界。

## 同步常用角色素材

原始绘图保存在 `textures/`，作为建模时使用的 UV 贴图。请将它们与 `../characters/` 里的透明渲染图区分开来。后者供排版与选角使用。

要发布新版透明图，先按上方第一条命令重新生成五套造型，再在本目录运行以下命令。第一条单独拍摄正脸，第二条把正脸和五张全身像写入常用素材目录。

```sh
../../episodes/01-walk/.env-blender/bin/python publish_looks.py --metal
../../episodes/01-walk/.env-blender/bin/python publish_looks.py --sync
```
