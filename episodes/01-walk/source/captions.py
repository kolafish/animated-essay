"""Episode 01 overlay. Standalone render() and SubRip export share one timeline."""

from functools import lru_cache
from math import sqrt
from pathlib import Path

import skia as sk
from timeline import CARD_TIMES, CUES, SECONDS
from timeline import TITLE as TITLE_TIME
from timing import to_output

EPISODE = Path(__file__).resolve().parents[1]
REFERENCE = EPISODE / "plates"
# Both the zoom and the fourth finger use only the privacy-masked plate.
PHONE = EPISODE / "plates" / "phone-safe.png"
INSERT_SOURCES = (PHONE, REFERENCE / "pawtale-safe.png", REFERENCE / "laoyu-safe.png")
TITLE = ("又是被小孩哥", "数落的一天")
CREAM, GOLD, INK = "FFFAE9", "FFC151", "372322"
SAMPLE = sk.SamplingOptions(sk.CubicResampler.Mitchell())
rect = sk.Rect.MakeXYWH


def caption_text(line):
    return line.rstrip("，。")


def export_srt(filename=EPISODE / "video" / "walk.srt"):
    def stamp(t):
        minutes, ms = divmod(round(t * 1000), 60000)
        seconds, ms = divmod(ms, 1000)
        return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{ms:03}"

    filename = Path(filename)
    filename.parent.mkdir(exist_ok=True, parents=True)
    filename.write_text(
        "\n".join(
            f"{i}\n{stamp(to_output(start))} --> {stamp(to_output(end))}\n{caption_text(dialogue)}\n"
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
    push = ease((t - 5.00) / 0.51)
    settle = ease((t - 5.51) / 0.30)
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


PROJECTS = ("Pawtale", "老余口述", "Life Mem App", "海马卷卷", "生活小剧场")
# The first two projects are explained aloud. Give the unfamiliar names a
# second line while the boy is counting. Keep the fifth punchline by itself.
DETAILS = {2: "记下走过的路", 3: "把照片串成日记"}
CARD_OUT = 24.55
FIFTH_OUT = TITLE_TIME


def badge(c, index):
    """Use one tile size for original artwork and drawn book and clapper badges."""
    tile = rect(-29, -29, 58, 58)
    border = sk.RRect.MakeRectXY(tile, 14, 14)
    c.drawRRect(border, paint("FFFFFF"))
    c.save()
    c.clipRRect(border, doAntiAlias=True)
    if index == 0:
        c.drawImageRect(image(INSERT_SOURCES[1]), rect(7, 2, 50, 50), tile, SAMPLE)
    elif index == 1:
        c.drawImageRect(image(INSERT_SOURCES[2]), rect(18, 14, 106, 106), tile, SAMPLE)
    elif index == 3:
        c.drawImageRect(image(PHONE), rect(679, 1852, 196, 196), tile, SAMPLE)
    elif index == 2:
        c.drawRRect(border, paint("377772"))
        for side in (-1, 1):
            p = sk.Path().moveTo(side * 1.4, -10)
            p.quadTo(side * 10, -16, side * 20, -14).lineTo(side * 20, 12)
            p.quadTo(side * 11, 10, side * 1.4, 16).close()
            c.drawPath(p, paint(CREAM))
        c.drawPath(
            sk.Path()
            .moveTo(8, -14)
            .lineTo(8, -1)
            .lineTo(11, -4)
            .lineTo(14, -2)
            .lineTo(14, -15)
            .close(),
            paint(GOLD),
        )
    else:
        c.drawRRect(border, paint("C65132"))
        c.drawRoundRect(rect(-18, -5, 36, 24), 4, 4, paint(CREAM))
        c.drawPath(
            sk.Path().moveTo(-4, 0).lineTo(7, 7).lineTo(-4, 14).close(), paint("C65132")
        )
        c.rotate(-12)
        c.drawRoundRect(rect(-18, -17, 36, 9), 2, 2, paint(CREAM))
        for x in (-10, 2, 14):
            c.drawLine(x - 4, -9, x, -16, paint("C65132", 3))
    c.restore()
    c.drawRRect(border, paint(INK, 1.3, 0.22))


def card(c, index, x, y, scale, opacity, highlight):
    if opacity <= 0:
        return
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    half, h = (178, 42) if index == 4 else (205, 47)
    c.saveLayerAlpha(
        rect(-half - 28, -h - 21, 2 * half + 56, 2 * h + 52), round(255 * opacity)
    )
    c.drawRoundRect(
        rect(-half, 6 - h, 2 * half, 2 * h), 26, 26, paint("321B17", alpha=0.29, blur=6)
    )
    c.drawRoundRect(rect(-half, 5 - h, 2 * half, 2 * h - 2), 24, 24, paint(INK))
    panel = rect(-half, -h, 2 * half, 2 * h)
    c.drawRoundRect(panel, 24, 24, paint("FFF8E9"))
    c.drawRoundRect(panel, 24, 24, paint(INK, 2.6))
    c.translate(178 - half, 0)
    c.drawCircle(-137, 0, 23, paint("E8DDCA"))
    c.drawCircle(-137, 0, 23, paint(GOLD, alpha=highlight))
    number = font(31)
    c.drawString(
        str(index + 1),
        -137 - number.measureText(str(index + 1)) / 2,
        11,
        number,
        paint(INK),
    )
    c.save()
    c.translate(-69, 0)
    badge(c, index)
    c.restore()
    text = PROJECTS[index]
    if index in DETAILS:
        c.drawString(text, -20, -5, font(34), paint(INK))
        c.drawString(DETAILS[index], -20, 29, font(26), paint("704732"))
    else:
        face = font(35 if index != 4 else 34)
        c.drawString(text, -20, 12, face, paint(INK))
    c.restore()
    c.restore()


def project(canvas, t, index):
    fifth = index == 4
    # Enter visibly on the reaction cut, never over the preceding palm.
    a = t - CARD_TIMES[index] + (0.055 if fifth else 0)
    exit_at = FIFTH_OUT if fifth else CARD_OUT
    enter = ease(a / 0.23)
    fade = ease((exit_at - t) / (0.10 if fifth else 0.20))
    x, y = (236, 134) if fifth else (960, 464)
    if not fifth:
        for k in range(index):
            rise = index - 1 - k + enter
            card(
                canvas,
                k,
                x,
                y - 110 * rise,
                1 - min(1, rise) * 0.035,
                fade * (1 - 0.10 * min(1, rise)),
                1 - min(1, rise),
            )
    scale = 0.53 + 0.52 * enter - 0.05 * ease((a - 0.23) / 0.14)
    card(
        canvas,
        index,
        x + (64 if fifth else -277) * (1 - enter),
        y + (116 if fifth else 84) * (1 - enter),
        scale,
        ease(a / 0.105) * fade,
        1,
    )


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
    for i, (a, b) in enumerate(
        zip(CARD_TIMES, (*CARD_TIMES[1:4], CARD_OUT, FIFTH_OUT))
    ):
        if a <= t < b:
            project(c, t, i)
    for start, end, role, words in CUES:
        if start <= t < end:
            subtitle(c, role, caption_text(words))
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
