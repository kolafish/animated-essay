"""Draw the two rows of the packed flipbook with the compositing environment."""

from pathlib import Path

import skia as sk

SCALE = 5
W, H = 92, 56
OUT = Path(__file__).resolve().parents[1] / "textures/mouths.png"


def draw(canvas, mom, index):
    # Points in millimetres from the resting lip line, y positive down.
    ink = "843C43" if mom else "612C26"
    if mom:
        canvas.scale(1.12, 1)

    def paint(code, alpha=255):
        return sk.Paint(Color=(alpha << 24) + int(code, 16), AntiAlias=True)

    def dimples(half, corner, strength):
        # Carry the small shadows with each lip corner. They deepen on a
        # smile and relax on a breath, without pinning dots to the cheeks.
        for side in (-1, 1):
            x = side * (half + 1.6)
            for radius, opacity in ((3.4, 22), (2.5, 28), (1.6, 36), (0.8, 25)):
                rect = sk.Rect.MakeXYWH(
                    x - radius * 0.78, corner - radius, radius * 1.56, radius * 2
                )
                canvas.drawOval(rect, paint("934537", round(strength * opacity)))

    def path(d, color, alpha=255, width=None):
        p = sk.Path()
        args = iter(d.split())
        for op in args:
            method, n = {
                "M": (p.moveTo, 2),
                "Q": (p.quadTo, 4),
                "C": (p.cubicTo, 6),
                "L": (p.lineTo, 2),
                "Z": (p.close, 0),
            }[op]
            method(*(float(next(args)) for _ in range(n)))
        pen = paint(color, alpha)
        if width:
            pen.setStyle(sk.Paint.kStroke_Style)
            pen.setStrokeWidth(width)
            pen.setStrokeCap(sk.Paint.kRound_Cap)
        canvas.drawPath(p, pen)
        return p

    def petals(half, corner, top, base):
        # The corners, cupid's bow and gloss follow the chosen opening.
        # The upper lip is in shade, the round lower lip catches the light.
        peak = half * 0.26
        shoulder = top - 3 if base > top else corner - 1
        path(
            f"M {-half} {corner} "
            f"C {-half * 0.8} {shoulder} {-peak * 1.9} {top - 7.5} {-peak} {top - 7.5} "
            f"C {-peak * 0.50} {top - 7.5} -2 {top - 5.5} 0 {top - 5.5} "
            f"C 2 {top - 5.5} {peak * 0.50} {top - 7.5} {peak} {top - 7.5} "
            f"C {peak * 1.9} {top - 7.5} {half * 0.8} {shoulder} {half} {corner} "
            f"Q 0 {2 * base - corner + 3} {-half} {corner} Z",
            "BF5960",
        )
        path(
            f"M {-half} {corner} Q 0 {2 * top - corner - 2} {half} {corner} "
            f"C {half * 0.65} {base + 5} {half * 0.43} {base + 6.5} 0 {base + 6.5} "
            f"C {-half * 0.43} {base + 6.5} {-half * 0.65} {base + 5} {-half} {corner} Z",
            "E7837F",
        )
        path(
            f"M -7 {base + 3.1} Q -5 {base + 3.9} -1 {base + 3.8}",
            "FFE1C9",
            200,
            1.35,
        )
        canvas.drawCircle(2, base + 3.7, 0.68, paint("FFE1C9", 190))

    if mom and index < 3:
        # Resting lips meet gently, with a small dip under the bow. The
        # corners pull in only for the brief, self-conscious press (2).
        half, corner, middle, height = (
            (26, -1.8, 0.4, 1.0),
            (29, -5.6, 1.0, 1.0),
            (22, 1.5, -0.6, 0.73),
        )[index]
        dimples(half, corner * height, (0.55, 1.0, 0.25)[index])
        canvas.save()
        canvas.scale(half / 26, height)
        seam = (
            f"M -26 {corner} C -17 {corner + 2} -9 {middle - 1.2} -4 {middle} "
            f"Q 0 {middle + 1.25} 4 {middle} C 11 {middle - 1} 18 {corner + 2.4} 26 {corner - 0.45}"
        )
        path(
            seam + f" C 16 {corner + 0.5} 9 -6.1 5 -5.7 Q 0 -4.1 -5 -5.7 "
            f"C -10 -6.1 -16 {corner + 0.5} -26 {corner} Z",
            "C26267",
            230,
        )
        path(
            seam + f" C 16 2.8 12 7.0 0 7.0 C -12 7.0 -17 2.7 -26 {corner} Z",
            "E7817C",
            224,
        )
        path(seam, "8D4246", 222, 1.5)
        path("M -8 3.85 Q -5 4.65 -1 4.45", "FFE4C9", 165, 1.4)
        canvas.drawCircle(2, 4.2, 0.65, paint("FFE1C9", 150))
        canvas.restore()
        return

    if index < 3:
        half, corner, middle = ((23, 0, -0.5), (28, -8, 2.5), (21, 4, -1.0))[index]
        path(
            f"M {-half} {corner} Q 0 {2 * middle - corner} {half} {corner}",
            ink,
            255,
            3.5,
        )
        return

    # The three voiced shapes (E, A and smiling) have a broad upper edge
    # and a shorter rounded base. Reserve puckered lips for the O drawing.
    outline, teeth, tongue, lips = (
        (
            "M -17 0 Q -17 -4 -11 -4 L 11 -4 Q 17 -4 17 0 C 16 7 -16 7 -17 0 Z",
            None,
            4,
            (20, 0, -4, 5.25),
        ),
        (
            (
                "M -23 -2 Q -23 -6 -17 -6 L 17 -6 Q 23 -6 23 -2 "
                "C 22 6 13 10 6 10 L -6 10 C -13 10 -22 6 -23 -2 Z"
            ),
            0,
            6,
            (26, -2, -6, 10),
        ),
        (
            (
                "M -21 -2 Q -21 -7 -14 -7 L 14 -7 Q 21 -7 21 -2 "
                "C 20 10 13 17 5 17 L -5 17 C -13 17 -20 10 -21 -2 Z"
            ),
            -1,
            9,
            (24, -2, -7, 17),
        ),
        (
            "M -11 2 C -11 -12 11 -12 11 2 C 11 18 -11 18 -11 2 Z",
            None,
            9,
            (15, 1, -8.5, 14),
        ),
        (
            (
                "M -28 -5 Q -28 -9 -21 -8 Q 0 -5 21 -8 Q 28 -9 28 -5 "
                "C 27 4 14 15 0 15 C -14 15 -27 4 -28 -5 Z"
            ),
            1,
            8,
            (31, -7, -6.5, 15),
        ),
    )[index - 3]
    if mom:
        if index == 3:
            # A quiet intake of breath has little jaw drop and relaxed corners.
            canvas.translate(0, 0.5)
            canvas.scale(1.22, 0.75)
        dimples(lips[0], lips[1], (0.3, 0.55, 0.4, 0.18, 1.0)[index - 3])
        path(outline, "BF5960", 255, 4.3)
        petals(*lips)
    cavity = path(outline, "52202A")
    canvas.save()
    canvas.clipPath(cavity, doAntiAlias=True)
    canvas.drawOval(sk.Rect.MakeXYWH(-16, tongue, 34, 22), paint("EC7A7C"))
    canvas.drawOval(sk.Rect.MakeXYWH(-8, tongue + 1.3, 14, 2.7), paint("FFAAA0", 165))
    if teeth is not None:
        path(
            f"M -32 -20 L 32 -20 L 32 {teeth - 5} Q 0 {teeth + 5} -32 {teeth - 5} Z",
            "FFF4E0",
        )
    canvas.restore()
    path(outline, ink, 255, 1.9)


def main():
    surface = sk.Surface(8 * W * SCALE, 2 * H * SCALE)
    c = surface.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    c.scale(SCALE, SCALE)
    for row, mom in enumerate((True, False)):
        for i in range(8):
            c.save()
            c.translate((i + 0.5) * W, (row + 0.5) * H)
            draw(c, mom, i)
            c.restore()
    surface.makeImageSnapshot().save(str(OUT), sk.kPNG, 100)


if __name__ == "__main__":
    main()
