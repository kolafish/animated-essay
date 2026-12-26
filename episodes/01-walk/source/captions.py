"""Episode 01 overlay. Standalone render() and SubRip export share one timeline."""

from functools import lru_cache
from math import sqrt
from pathlib import Path

import skia as sk
from timeline import CUES, SECONDS
from timeline import TITLE as TITLE_TIME

EPISODE = Path(__file__).resolve().parents[1]
REFERENCE = EPISODE.parents[1] / "assets" / "references" / "ep01"
# Both the zoom and the fourth finger use only the privacy-masked plate.
PHONE = EPISODE / "plates" / "phone-safe.png"
INSERT_SOURCES = (PHONE, REFERENCE / "pawtale.png", REFERENCE / "laoyu-menu.jpg")
TITLE = ("又是被小孩哥", "数落的一天")
CREAM, GOLD, INK = "FFFAE9", "FFC151", "372322"
SAMPLE = sk.SamplingOptions(sk.CubicResampler.Mitchell())
rect = sk.Rect.MakeXYWH


def export_srt(filename=EPISODE / "video" / "walk.srt"):
    def stamp(t):
        minutes, ms = divmod(round(t * 1000), 60000)
        seconds, ms = divmod(ms, 1000)
        return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{ms:03}"

    filename = Path(filename)
    filename.parent.mkdir(exist_ok=True, parents=True)
    filename.write_text(
        "\n".join(
            f"{i}\n{stamp(start)} --> {stamp(end)}\n{dialogue}\n"
            for i, (start, end, _, dialogue) in enumerate(CUES, 1)
        ),
        encoding="utf-8",
    )


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def paint(c, width=0, alpha=1.0, blur=0):
    p = sk.Paint(Color=int("ff" + c, 16), AntiAlias=True)
    p.setAlphaf(alpha)
    if width:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, blur))
    return p


@lru_cache(maxsize=40)
def font(size, family="PingFang SC"):
    face = sk.Typeface.MakeFromName(
        family, sk.FontStyle(900, 5, sk.FontStyle.kUpright_Slant)
    )
    if (
        not face
        or face.unicharToGlyph(ord("妈") if family != "Bradley Hand" else ord("a")) == 0
    ):
        name = "Sans" if family == "Bradley Hand" else "Noto Sans CJK SC"
        face = sk.Typeface.MakeFromName(name, sk.FontStyle.Bold())
    if not face or (family != "Bradley Hand" and not face.unicharToGlyph(ord("妈"))):
        raise RuntimeError(
            "重新排版需要中文字体，请安装 Noto Sans CJK SC 或使用随片的图层。"
        )
    result = sk.Font(face, size)
    result.setSubpixel(True)
    result.setHinting(sk.FontHinting.kNone)
    return result


@lru_cache(maxsize=4)
def image(file):
    return sk.Image.open(str(file))


def lettering(canvas, text, f, color, baseline, outline):
    bounds = sk.Rect()
    f.measureText(text, bounds=bounds)
    x = -bounds.centerX()
    for p, y in (
        (paint(INK, outline + 1, 0.62, 2.5), 2.3),
        (paint(INK, outline, 0.93), 0),
        (paint(color), 0),
    ):
        canvas.drawString(text, x, baseline + y, f, p)


def subtitle(canvas, speaker, words):
    canvas.save()
    canvas.translate(640, 0)
    color = "FFFCF1" if speaker == "boy" else "FFE3AC"
    lettering(canvas, words, font(42), color, 670, 5)
    canvas.restore()


@lru_cache(maxsize=1)
def phone_plate():
    src = image(PHONE)
    if (src.width(), src.height()) != (1280, 2781):
        raise ValueError("手机底图尺寸变化，请重新标定海马卷卷的位置")
    return src.withDefaultMipmaps()


def focus(canvas, t):
    # Hold the whole portrait screen, then follow the app into the thought bubble.
    arrival = ease((t - 4.25) / 0.11)
    strength = arrival * ease((5.95 - t) / 0.13)
    if strength <= 0:
        return
    push = ease((t - 4.67) / 0.51)
    settle = ease((t - 5.18) / 0.62)
    full = 616 / 2781
    w = 1280 * full * (1 - push) + 444 * push
    h = 616 - 172 * push
    radius = 32 + 190 * push
    # Interpolate the target in screen space so it never slips below the frame.
    scale = full * (1.26 / full) ** push + 0.025 * settle
    dx = (777 - 640) * full * (1 - push)
    dy = (1979 - 2781 / 2) * full * (1 - push)
    canvas.saveLayerAlpha(rect(0, 0, 640, 720), round(255 * strength))
    canvas.translate(312, 352 - 40 * push + 10 * (1 - arrival))
    # Anchor the two thought dots just outside the changing corner.
    arc_y = max(0, 147 - h / 2 + radius)
    edge = w / 2 - radius + sqrt(radius**2 - arc_y**2)
    for x, y, r in [(edge + 39, 147, 21), (edge + 83, 166, 10)]:
        canvas.drawCircle(x, y + 4, r + 2, paint("392319", alpha=0.28, blur=5))
        canvas.drawCircle(x, y, r, paint("FFFAED"))
    box = rect(-w / 2, -h / 2, w, h)
    border = 6 + 3 * push
    rim = sk.RRect.MakeRectXY(
        box.makeOutset(border, border), radius + border, radius + border
    )
    canvas.save()
    canvas.translate(0, 8)
    canvas.drawRRect(rim, paint("301914", alpha=0.4, blur=13))
    canvas.restore()
    canvas.drawRRect(rim, paint("FFFAED"))
    canvas.save()
    canvas.clipRRect(sk.RRect.MakeRectXY(box, radius, radius), doAntiAlias=True)
    canvas.translate(dx - 777 * scale, dy - 1979 * scale)
    canvas.scale(scale, scale)
    downsample = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
    canvas.drawImage(phone_plate(), 0, 0, downsample if scale < 1 else SAMPLE)
    canvas.restore()
    canvas.restore()


def icon(canvas, bitmap, region, dst, radius, stroke=4):
    frame = sk.RRect.MakeRectXY(dst, radius, radius)
    canvas.save()
    canvas.translate(0, 5)
    canvas.drawRRect(frame, paint("25191C", alpha=0.44, blur=7))
    canvas.restore()
    canvas.save()
    canvas.clipRRect(frame, doAntiAlias=True)
    canvas.drawImageRect(bitmap, region, dst, SAMPLE)
    canvas.restore()
    canvas.drawRRect(frame, paint(CREAM, stroke))


def project(canvas, t, index, start, end):
    # A small pop of the current app on each successive finger.
    a = t - start
    show = ease(a / 0.13) * ease((end - t) / 0.13)
    if show <= 0:
        return
    canvas.saveLayerAlpha(rect(940, 52, 309, 297), round(255 * show))
    canvas.translate(1088, 178 + 14 * (1 - ease(a / 0.18)))
    s = 0.76 + 0.30 * ease(a / 0.16) - 0.06 * ease((a - 0.16) / 0.13)
    canvas.scale(s, s)
    if index == 0:
        icon(
            canvas,
            image(REFERENCE / "pawtale.png"),
            rect(12, 138, 272, 101),
            rect(-117, -43, 234, 87),
            23,
        )
    elif index == 1:
        icon(
            canvas,
            image(REFERENCE / "laoyu-menu.jpg"),
            rect(751, 996, 140, 140),
            rect(-64, -74, 128, 128),
            64,
        )
        lettering(canvas, "老余口述", font(28), CREAM, 95, 4)
    elif index == 2:
        canvas.rotate(-6)
        lettering(canvas, "Life Mem", font(52, "Bradley Hand"), CREAM, 15, 6)
        line = sk.Path().moveTo(-89, 35).quadTo(-2, 24, 93, 35)
        canvas.drawPath(line, paint(INK, 8))
        canvas.drawPath(line, paint(GOLD, 4))
    else:
        icon(
            canvas,
            image(PHONE),
            rect(680, 1853, 194, 194),
            rect(-64, -74, 128, 128),
            27,
        )
        lettering(canvas, "海马卷卷", font(28), CREAM, 95, 4)
    canvas.restore()


@lru_cache(maxsize=1)
def title_shapes():
    # A stepped baseline, varying size and a hand-drawn swash emphasize 小孩哥.
    marks = []
    layout = [
        ([53, 53, 53, 80, 80, 80], [-3, 2, -1, -5, 4, -2], [0, -2, 1, -4, 1, -5], -22),
        ([82, 82, 62, 62, 62], [2, -4, 1, -4, 4], [0, 2, 1, 0, 3], 72),
    ]
    for row, (sizes, tilts, jumps, y) in enumerate(layout):
        x = -sum(sizes) / 2
        for i, letter in enumerate(TITLE[row]):
            sz = sizes[i]
            f = font(sz, "Songti SC")
            path = f.getPath(f.textToGlyphs(letter)[0])
            trans = sk.Matrix.RotateDeg(tilts[i], sk.Point(sz / 2, -sz * 0.36))
            trans.postTranslate(x, y + jumps[i])
            path.transform(trans)
            marks.append((path, GOLD if row == 0 and i >= 3 else CREAM))
            x += sz
    swash = sk.Path().moveTo(-145, 96).quadTo(-24, 81, 139, 97)
    return marks, swash


def title(canvas, t):
    enter = ease((t - (TITLE_TIME + 0.02)) / 0.16)
    if enter <= 0:
        return
    canvas.saveLayerAlpha(rect(746, 122, 514, 447), round(255 * enter))
    canvas.translate(991, 342 + (1 - enter) * 15)
    scale = 0.89 + 0.14 * enter - 0.03 * ease((t - (TITLE_TIME + 0.18)) / 0.13)
    canvas.scale(scale, scale)
    canvas.rotate(-5)
    marks, underline = title_shapes()
    canvas.save()
    canvas.translate(1, 5)
    for path, _ in marks:
        canvas.drawPath(path, paint(INK, 10, 0.52, 2.5))
    canvas.restore()
    for path, _ in marks:
        canvas.drawPath(path, paint(INK, 9))
    for path, color in marks:
        canvas.drawPath(path, paint(color))
        canvas.drawPath(path, paint(color, 1.6))
    canvas.save()
    canvas.scale(0.1 + 0.9 * ease((t - (TITLE_TIME + 0.14)) / 0.26), 1)
    canvas.drawPath(underline, paint(INK, 10))
    canvas.drawPath(underline, paint(GOLD, 5))
    canvas.restore()
    canvas.restore()


def draw(c, t, w, h):
    """Paint the foreground at its original timing, on any 16:9 canvas."""
    c.save()
    c.scale(w / 1280, h / 720)
    if 4.25 <= t < 5.95:
        focus(c, t)
    if TITLE_TIME + 0.02 <= t < SECONDS:
        title(c, t)
    for k, (start, end, role, words) in enumerate(CUES):
        if start <= t < end:
            if 4 <= k <= 7:
                project(c, t, k - 4, start, end)
            subtitle(c, role, words)
            break
    c.restore()


def render(t, w, h):
    """Return a straight-alpha uint8 RGBA overlay at timestamp t in seconds."""
    surface = sk.Surface(w, h)
    c = surface.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    draw(c, t, w, h)
    return surface.makeImageSnapshot().toarray(
        colorType=sk.ColorType.kRGBA_8888_ColorType,
        alphaType=sk.AlphaType.kUnpremul_AlphaType,
    )


if __name__ == "__main__":
    export_srt()
