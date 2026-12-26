"""Render the typeset captions and picture inserts for Blender's sequencer."""

import json
import math

import captions
import skia as sk
from timeline import CUES, FPS, FRAMES, TITLE

DIR = captions.EPISODE / "layers"
INDEX = DIR / "strips.json"
W, H = 1280, 720


def raster(name, fn, *args):
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    fn(c, *args)
    file = DIR / (name + ".png")
    s.makeImageSnapshot().save(str(file), sk.kPNG)
    return file.name


def register(layers, name, tag, a, b, painter, *params):
    """Run-length encode the artwork held between the entrance and exit."""
    first, last = math.ceil(a * FPS) + 1, math.ceil(b * FPS) + 1
    strip = None
    for f in range(first, last):
        t = (f - 1) / FPS
        held = (tag == "title" and t > TITLE + 0.47) or (
            tag.startswith("item") and a + 0.315 < t < b - 0.15
        )
        if held and strip is not None:
            strip["end"] = f + 1
            continue
        art = raster(f"{tag}-{f:03}", painter, t, *params)
        row = {"name": name, "file": art, "first": f, "end": f + 1, "channel": 2}
        layers.append(row)
        if held:
            strip = row


def main():
    DIR.mkdir(exist_ok=True)
    layers = []
    # Only the cropped, animated inserts ship with the episode. When the private
    # originals are unavailable, preserve those strips and their native timing.
    redraw = all(path.is_file() for path in captions.INSERT_SOURCES)
    if not redraw:
        saved = json.loads(INDEX.read_text(encoding="utf8"))

        def preserve(tag):
            rows = [r for r in saved if r["file"].startswith(tag + "-")]
            if not rows or not all((DIR / r["file"]).is_file() for r in rows):
                raise FileNotFoundError(f"请从 Git 恢复 {tag} 图层及 layers/strips.json")
            layers.extend(rows)

    # Resolve the fonts before touching the existing subtitle files.
    captions.font(42)
    captions.title_shapes()
    for i, (a, b, speaker, text) in enumerate(CUES):
        c = raster(f"line-{i + 1:02}", captions.subtitle, speaker, text)
        layers.append(
            {
                "name": text,
                "file": c,
                "first": math.ceil(a * FPS) + 1,
                "end": math.ceil(b * FPS) + 1,
                "channel": 3,
            }
        )
        if 4 <= i <= 7:
            name = ("Pawtale", "老余口述", "Life Mem", "海马卷卷")[i - 4]
            tag = f"item{i - 3}"
            if redraw:
                register(layers, name, tag, a, b, captions.project, i - 4, a, b)
            else:
                preserve(tag)
    if redraw:
        register(layers, "手机 · 海马卷卷", "phone", 4.25, 5.95, captions.focus)
    else:
        preserve("phone")
    register(layers, "片名", "title", TITLE + 0.02, FRAMES / FPS, captions.title)
    INDEX.write_text(
        json.dumps(layers, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print("Layers", len(layers))


if __name__ == "__main__":
    main()
