# 冬天的奥森

[![奥森的弯道、长椅和冬日树林](preview.jpg)](aosen-winter.blend)

[下载独立场景](aosen-winter.blend) · [查看构建脚本](build.py)

直接用 Blender 5.2 打开工程。画面包含弯道、枯草、树林、长椅、路灯、指示牌和四种鸟，人物、对白和字幕可按新故事另配。工程不依赖外部贴图。

## 复用

- 保留原光照和机位时，先把工程另存为新文件，再追加人物。打开时停在第 31 帧，按 F12 渲染全景。
- 只取布景和鸟群时，从工程的 Collection 中追加「冬天的奥森」。相机和太阳灯在「镜头与冬阳」集合中，世界环境名为「北京 · 晴」。
- 冬日跑道沿 Y 轴延伸，中心线的横坐标由 `park.track(y)` 给出。人物脚底高度取 Z = 0，场景单位为米。

时间线共 540 帧，每秒 12 帧。第 1–15 帧拍[麻雀与灰喜鹊觅食](../../../episodes/01-walk/video/birds-comparison.jpg)，第 16 帧切回跑道，第 361–379 帧切到乌鸦特写，第 380 帧回到全景。乌鸦和树枝的精细模型只在特写期间显示。移动特写时间时要一起调整相机标记、模型显隐与鸟的动作关键帧。

## 从源码重建

在仓库根目录使用已安装 bpy 5.2.6 的 Python 3.13 环境运行。第一条只核验相机切换、模型显隐和资源依赖，第二条会重建工程和预览图，手动修改过的工程请先另存。

```sh
episodes/01-walk/.env-blender/bin/python assets/scenes/aosen-winter/build.py --check
episodes/01-walk/.env-blender/bin/python assets/scenes/aosen-winter/build.py --preview
```

构建脚本复用[第一集的建模代码](../../../episodes/01-walk/source/)。布景从 `park.py` 生成，`meadow.py` 与 `feeding.py` 负责近景草丛和啄食动作，鸟群和特写由 `birds.py`、`crow.py`、`perch.py` 控制，光照来自 `film.py`。
