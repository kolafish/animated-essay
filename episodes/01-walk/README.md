# 冬天的奥森 · 三维场景和试片工具

本目录收录独立场景生成器、动作脚本、画面对照工具和导出检查脚本。制作下一集前可复制[单集检查表](../../docs/单集检查表.md)。[动画制作规范](../../docs/动画制作规范.md)记录了常见返工原因与分段检查方法。

## 先生成一个可用的公园

无需照片、图层或声音。以下命令从仓库根目录运行，使用 uv 和 Python 3.13。建议在 Blender 5.2 中查看。

```sh
EP=episodes/01-walk
uv venv --python 3.13 "$EP/.env-blender"
uv pip install --python "$EP/.env-blender/bin/python" -r "$EP/requirements-blender.txt"
PARK=assets/scenes/aosen-winter
"$EP/.env-blender/bin/python" "$PARK/build.py" --preview
"$EP/.env-blender/bin/python" "$PARK/build.py" --check
```

第一条构建命令在 `$PARK` 下生成 `aosen-winter.blend` 与 `preview.jpg`，再次运行时会覆盖同名文件。检查命令重新打开工程并核对机位、鸟群显隐、鸟喙与草籽接触位置。打开工程后，在新文件里追加「冬天的奥森」集合可使用布景和四种鸟。「镜头与冬阳」集合保留三台摄像机和太阳光。地面为 Z = 0，单位为米。

| 帧段 | 可调整的内容 |
| --- | --- |
| 1–15 | [草地和穗子](source/meadow.py)、[啄食和振翅](source/feeding.py) |
| 16–360、380–540 | [弯道与树林](source/park.py)、[鸟群](source/birds.py)、[冬日光线](source/film.py) |
| 361–379 | [乌鸦](source/crow.py)、[脚下的枝干](source/perch.py) |

## 动作和试片

[计数手型](source/hands.py)与[掌纹](source/palm.py)供绑定手部时参考。[表演节奏](source/performance.py)和[走路及手势](source/acting.py)按 12 帧每秒、45 秒设计，修改时同步调整[时间线](source/timeline.py)。公开模板中的对白列表为空。每句填写起止秒数、角色和台词，在 `DURATIONS` 里写入相应的实际发音时长。

下面两个脚本使用本地渲染及录音。需要 FFmpeg、ffprobe、中文字体、Python 3.12 和 [合成依赖](requirements.txt)。

```sh
uv venv --python 3.12 "$EP/.venv"
uv pip install --python "$EP/.venv/bin/python" -r "$EP/requirements.txt"
"$EP/.venv/bin/python" "$EP/source/compare.py" "$EP/cache/before"
"$EP/.venv/bin/python" "$EP/source/verify_cut.py"
```

- [对照试片](source/compare.py) 读取旧版目录和 `frames/aosen/` 中的 1280 × 720 原始帧 `f####.png`、手部半帧 `g####.png` 和当前的 `audio/mix.wav`。先根据机位修改 `SHOTS` 中的首帧、尾帧和裁切横坐标。输出 `video/acting-comparison.mp4`。
- [成片检查](source/verify_cut.py) 适配第一集的工程结构，需要本地提供 `video/aosen-dubbed.mp4`、`audio/mix.wav`、`audio/mouth.json`、`layers/strips.json`、`video/aosen-blender.zip` 和包内对应的工程文件。核对画幅、帧率、声音同步、口型和手部慢动作。换故事后请先调整预期参数和文件路径。

公开文件不含本集人物工程、逐句音频、图片图层和成片。
