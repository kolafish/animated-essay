# 书桌前的母子

《生活小剧场》第三集《被偷了》的三套半身造型。点图可查看透明大图。

| 妈妈 · 浅驼假两件 | 小孩哥 · 第一天 | 小孩哥 · 几天后 |
| --- | --- | --- |
| [![妈妈的浅驼色假两件毛衣](mother-knit.png)](mother-knit.png) | [![深蓝色 Minecraft 群像卫衣](boy-navy.png)](boy-navy.png) | [![绿色 Minecraft 字母卫衣](boy-green.png)](boy-green.png) |
| 奶白圆领、深色小扣，配玫瑰金微笑项链、莫比乌斯耳环和豆沙色美甲。 | 深蓝圆领、罗纹袖口，胸前是彩色人物群像。 | 绿色圆领、深绿罗纹，胸前是四行像素字母。 |

## 在 Blender 里使用

在 Blender 5.2.6 中选「文件 → 追加」，进入下方文件的 `Collection`，选中需要的造型。每套集合都能单独使用，口型和胸前印花已打包。两件卫衣各含一个完整的半身人物，在同一位置只显示一套。

| 文件 | 集合名称 |
| --- | --- |
| [mother-knit.blend](mother-knit.blend) | 妈妈 · 奶茶色假两件 |
| [boy-sweaters.blend](boy-sweaters.blend) | 01 · 小孩哥 · 深蓝群像卫衣 |
| [boy-sweaters.blend](boy-sweaters.blend) | 02 · 小孩哥 · 绿色字母卫衣 |

三套人物正面均朝向 −Y。移动各自的顶层空物体，让指尖落在场景里的键盘上。妈妈的衣摆接近场景原点，小孩哥保留坐姿高度。桌椅、电脑、下肢和行走动作由各集单独安排。

头部沿用[系列表情控制](../README.md#为新一集编排表情)。对已追加的集合调用 `face_rig.Face(face_rig.head_for(collection))`，即可调节视线、眉眼和八种嘴型。

在仓库根目录运行以下命令，可依次将三套造型追加到空场景，检查贴图、透明预览和面部控制。

```sh
episodes/01-walk/.env-blender/bin/python -B assets/portraits/desk-looks/verify.py
```
