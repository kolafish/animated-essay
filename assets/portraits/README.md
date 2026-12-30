# 冬日母子 · 三维定妆

[打开 Blender 工程](winter-pair.blend)　[全身合照](renders/pair.png)

[![冬装合照](renders/duo.png)](renders/duo.png)

## 书桌前的母子

[三套桌前造型与透明预览](desk-looks/README.md)　妈妈穿浅驼色假两件，戴微笑项链和莫比乌斯耳环。小孩哥的两件 Minecraft 圆领卫衣可以分开追加。

## 妈妈

[五套穿搭](wardrobe.md) · [Blender 衣橱](wardrobe.blend) · [正脸透明图](../characters/mother-front.png)

[![灰卫衣、条纹毛衣、橄榄绿工装裤、开衫和羽绒服](renders/wardrobe.png)](wardrobe.md)

五套穿搭共用同一张黏土脸。妈妈右眉弧度稍高，眼尾微挑，鼻梁和两颊散着浅雀斑。一侧嘴角先扬起，右颊跟着露出一枚浅梨涡。合照里她把重心落在一条腿上，低眼看孩子，像是刚被说中，想笑又忍着。

[栗色大波浪](sculpt/mom_hair.py)沿偏分线向两侧铺开，额前单独垂下一绺，耳后发束贴着肩头绕开兜帽。莫比乌斯金环外径约 15 mm，方形截面沿圆周扭转 540°。正面约三分之二贴在耳垂上，转头时由耳垂与头发自然遮挡。

## 小孩哥

[正脸透明图](../characters/son-front.png) · [冬装全身透明图](../characters/son-winter.png)

五年级的小孩哥双手插袋，肩膀松着，下巴微仰。脸颊低而圆，短眉一高一低，上眼皮松松搭着，眼睛往妈妈那边瞟，一边嘴角略往下撇。[斜分短发](sculpt/boy_hair.py)从后颈到鬓角分层收短，右眉梢与刘海之间留一颗很淡的小印，头顶一长一短两撮翘发。头部、头发和耳朵的 10.5% 放大比例已写进母版。

藏蓝羽绒服内露出姜黄色立领，配运动裤和蓝白运动鞋。[原始冬装图](../characters/son-outfits/01-navy-parka.png)用于服装 UV 贴图，[二维立绘](../characters/son.png)保留作造型参考。排版请用上面的透明渲染图。

## 如何查看和调整

Blender 5.2.6 保存的两个人物集合均已标记为资产。追加集合后，在 Cycles 渲染视图查看。口型图集和冬装贴图已打包。静态定妆无剧情关键帧。

- 移动「妈妈」或「小孩哥」顶层空物体调整站位。从鞋底到发顶的高度见顶层空物体的「身高参考 m」。转动「A · 面部」时头发、耳朵和五官一起转动。
- 在「黏土 · 脸壳」的物体自定义属性中选择「口型」，用常量关键帧换图。按顺序为 0 放松闭唇、1 微笑、2 妈妈抿嘴或孩子撇嘴、3 微张、4 E、5 A、6 O、7 笑开。[图集](textures/mouths.png)上排是妈妈，下排是小孩哥。
- 旋转「眼球 · 转动」改变视线，用「眉 · 弧线」的形态键提眉、压眉、蹙眉或迟疑。上眼皮、下眼皮、睫缘同步调整，六个形态键的权重之和保持为 1。脸壳没有形态键。
- 母版保留定妆站姿和对视。拍静帧或只编排表情时直接使用。给冬装另做身体绑定时，在追加的副本上先调用一次 `face_rig.rest_pose(face_rig.head_for(actor))`，还原头位、衣服和裤腿，解除发尾随肩的挂钩，保留角色站位和面部表情。日常装或已还原的副本会返回 `False`。
- 冬装行走可参考第一集 [walkrig.py](../../episodes/01-walk/source/walkrig.py)。绑定身体后再让长发下段随兜帽走，用 [check_drape.py](../../episodes/01-walk/source/check_drape.py) 检查转头。行走、数手指和情绪节奏见[第一集的表演](../../episodes/01-walk/README.md#人物表演)。

## 为新一集编排表情

用本仓库的制作工具新建单集时，`source/portrait_rig.py` 会引入[系列共用的控制代码](face_rig/__init__.py)。在该集的 `source/` 脚本中调用，或参考下面这段独立的表情试验。已有角色时直接用对应集合绑定一次即可。

```python
from portrait_rig import face_rig

mom, boy = face_rig.append_cast(look=4)
face = face_rig.Face(face_rig.head_for(mom), subframes={1, 2})
face.pose(1, mouth=1, x=0.4)
face.pose(2, mouth=1, blink=1)
face.pose(3, mouth=6, brow=0.7, x=-0.5)
```

`look` 为妈妈的穿搭编号，默认 4 对应冬装。传 `roles=("boy",)` 只追加孩子。省略帧号可试静态表情。对白时先按本集说话人和音频曲线确定开合，再用 `face_rig.mouth_index(opening, rounding, smile, press, mom=role == "mom")` 选一格。妈妈只在闭唇且 `press > 0.36` 时抿嘴，平常传 0。需要拍半帧时，把相应的整帧号传给 `subframes`。第一集的吸气和慢眨眼等时刻留在当集脚本。

新集用 [rehearse.py](../../skills/animated-essay/scripts/rehearse.py) 排练后，可直接按角色读入开口曲线。以下示例在单集的 `source/` 脚本里运行，角色名沿用 `mom` 和 `boy`。每帧从该角色的干声选择嘴型。圆唇、笑意和抿嘴可分别用 `rounding`、`smile` 和 `press` 调节。

```python
import json
from pathlib import Path
from portrait_rig import face_rig

path = Path(__file__).resolve().parents[1] / "cache/rehearsal/mouth.json"
tracks = json.loads(path.read_text(encoding="utf8"))
for actor in face_rig.append_cast(look=1):
    rig = face_rig.Face(face_rig.head_for(actor))
    for frame in range(1, len(tracks[rig.role]) + 1):
        rig.pose_from_audio(frame, tracks)
```

修改[口型绘制脚本](face_rig/draw_mouths.py)后，用合成环境运行 `python face_rig/draw_mouths.py`。改脸型、材质或图集时，先重建冬装，再按[衣橱步骤](wardrobe.md#重新生成与核验)刷新五套造型和透明图。已追加到旧工程的副本保留原样。

## 从源文件重建

仓库保留冬装近景、全身合照和五套穿搭合照。其他角度、白模和分套试装只在本地生成，定稿的透明单人图见 [characters](../characters/)。[studio.py](studio.py) 生成基础模型，再由 [sculpt](sculpt/) 调整五官、发型、皮肤细节和站姿。只重建工程时运行 `studio.py --save`。指定 `--views` 会额外渲染到 `work/`，加 `--final` 会写入 `renders/`。彩色定稿全身照为 1456 × 1720，近景为 1600 × 1152。

先安装[第一集所用的 bpy 环境](../../episodes/01-walk/README.md#从源码重建)，然后在本目录运行。第一条命令核验现有母版、衣领用色和贴图，检查还原站姿及定妆长发与耳廓、金环、兜帽的交界，试转眼、眨眼和八种嘴型。第二条重建母版和预览，第三条生成本地白模，最后一条检查正侧面和金环与耳垂的接触。手工修改过的工程请先另存。支持 Metal 的 Mac 可在渲染命令末尾加 `--metal`。

```sh
../../episodes/01-walk/.env-blender/bin/python verify.py --render
../../episodes/01-walk/.env-blender/bin/python studio.py --views duo pair mother-portrait mother-face boy-face mother-sheet boy-sheet --samples 8 --size 1800 --final --save
../../episodes/01-walk/.env-blender/bin/python studio.py --views duo --samples 7 --size 1456 --clay --final
../../episodes/01-walk/.env-blender/bin/python studio.py --views mother90 mobius --samples 6 --size 816 --final
```
