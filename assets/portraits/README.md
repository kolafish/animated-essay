# 冬日母子 · 三维定妆

[打开 Blender 工程](winter-pair.blend)　[全身合照](renders/pair.png)　[同一角度的白模](renders/clay-duo.png)

[![冬装合照](renders/duo.png)](renders/duo.png)

## 妈妈

[五套穿搭](wardrobe.md) · [Blender 衣橱](wardrobe.blend) · [正脸透明图](renders/mother-front.png)

[![灰卫衣、条纹毛衣、橄榄绿工装裤、开衫和羽绒服](renders/wardrobe.png)](wardrobe.md)

妈妈的五套衣服共用冬装模型的眉眼与卷发。三维版的脸颊稍显圆润，下巴略短，双唇自然合拢，嘴角微微上扬。

[<img src="renders/mother-portrait.png" width="480" alt="妈妈轻轻抿嘴微笑的近景">](renders/mother-portrait.png)

[![妈妈的正脸、斜侧脸和近侧脸](renders/mother-face.png)](renders/mother-face.png)

[![妈妈的全身正面、斜侧面和斜背面](renders/mother-sheet.png)](renders/mother-sheet.png)

## 小孩哥

保留[人物定稿](../characters/son.png)里一高一低的眉毛、往旁边看的眼神和额头的小痘痘。按[冬装全身图](../characters/son-outfits/01-navy-parka.png)做了深蓝连帽羽绒服、运动裤和蓝白运动鞋。

[![小孩哥的正脸、斜侧脸和近侧脸](renders/boy-face.png)](renders/boy-face.png)

[![小孩哥的全身正面、斜侧面和斜背面](renders/boy-sheet.png)](renders/boy-sheet.png)

## 如何查看和调整

工程由 Blender 5.2.6 保存。两个人物集合都标记为资产，可分别追加到其他场景。四张原图已打包，打开工程无需运行脚本。

- 在大纲视图里选中“妈妈”或“小孩哥”同名的顶层空物体，能整体移动、旋转或缩放人物。身高暂按约 168 和 143 厘米设置，仅用于预览相对比例。
- 每个人物都分为面部、头发、羽绒服、裤装与鞋四组。转动面部的父物体时，头发会跟着转。退出相机视角可绕人物查看，按 F12 渲染正面全身合照。
- 脸颊、眼窝、鼻唇、耳廓和发束有独立的立体起伏。眼睛、眉毛和部分衣料细节来自原图贴图。妈妈的上下唇沿唇缝分别贴图，脸颊的颜色与眼神光可以通过网格颜色属性调整。侧脸、后脑和衣背按正面推断。
- 本工程保留插兜的定妆姿势。需要编辑行走、手指、口型或表情时，按[第一集的说明](../../episodes/01-walk/README.md#从源码重建)执行 `make.py project`，再打开生成的 `aosen.blend`。

## 从源文件重建

先安装[第一集所用的 bpy 环境](../../episodes/01-walk/README.md#从源码重建)，然后在本目录运行。第一条命令重新打开工程，核验贴图和几何并输出一张小图到 `work/`。后两条会重建预览，其中第二条会覆盖当前工程，手工修改后请先另存。

```sh
../../episodes/01-walk/.env-blender/bin/python verify.py --render
../../episodes/01-walk/.env-blender/bin/python studio.py --views duo pair mother-portrait mother-face boy-face mother-sheet boy-sheet --samples 10 --size 1800 --final --save
../../episodes/01-walk/.env-blender/bin/python studio.py --views duo --samples 7 --size 1456 --clay --final
```
