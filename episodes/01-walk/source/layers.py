"""Render the typeset captions and picture inserts for Blender's sequencer."""

import argparse
import json
import math

import captions
import skia as sk
from timeline import CUES, FPS, FRAMES, SIZE, TITLE

DIR = captions.EPISODE / "layers"
INDEX = DIR / "strips.json"
W, H = SIZE


def raster(name, fn, *args):
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    c.scale(W / 1280, H / 720)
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
            tag.startswith("item") and a + 0.37 < t < b - 0.21
        )
        if held and strip is not None:
            strip["end"] = f + 1
            continue
        art = raster(f"{tag}-{f:03}", painter, t, *params)
        row = {"name": name, "file": art, "first": f, "end": f + 1, "channel": 2}
        layers.append(row)
        if held:
            strip = row


def phone_only():
    rows = json.loads(INDEX.read_text(encoding="utf8"))
    phone = [r for r in rows if r["file"].startswith("phone-")]
    if [r["first"] for r in phone] != list(range(52, 73)) or any(
        r["end"] != r["first"] + 1 or r["file"] != f"phone-{r['first']:03}.png"
        for r in phone
    ):
        raise ValueError("手机镜头的图层索引已变化，请检查时码")
    captions.phone_plate()
    for row in phone:
        raster(row["file"][:-4], captions.focus, (row["first"] - 1) / FPS)
    print("已重建手机镜头", len(phone), "帧")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phone-only", action="store_true", help="只重建手机回想镜头")
    if parser.parse_args().phone_only:
        phone_only()
        return
    DIR.mkdir(exist_ok=True)
    layers = []
    # Resolve the fonts before touching the existing subtitle files.
    captions.font(42)
    captions.title_shapes()
    for i, (a, b, speaker, text) in enumerate(CUES):
        text = captions.caption_text(text)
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
    ends = (*captions.CARD_TIMES[1:4], captions.CARD_OUT, captions.FIFTH_OUT)
    for i, (name, start, end) in enumerate(
        zip(captions.PROJECTS, captions.CARD_TIMES, ends)
    ):
        register(layers, name, f"item{i + 1}", start, end, captions.project, i)
    register(layers, "手机 · 海马卷卷", "phone", 4.25, 5.95, captions.focus)
    register(layers, "片名", "title", TITLE + 0.02, FRAMES / FPS, captions.title)
    INDEX.write_text(
        json.dumps(layers, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print("Layers", len(layers))


if __name__ == "__main__":
    main()
