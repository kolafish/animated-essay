"""Mother's reaction beats, independent of the audio-driven jaw."""

from math import radians

from acting import between, turn

BLINKS = (
    1.79,
    2.86,
    5.33,
    8.62,
    11.49,
    16.1,
    19.25,
    22.58,
    26.2,
    28.60,
    29.68,
    32.0,
    35.41,
    39.7,
    43.67,
)


def contact(t):
    """Return to the partner on the three frontal two-shots."""
    return (
        between(t, 8.43, 9.03, 10.92, 11.64)
        + between(t, 27.33, 27.87, 28.26, 28.91)
        + between(t, 35.44, 36.01, 39.10, 39.41)
    )


def eye_line(t, mom, pitch, yaw):
    """Aim the heads toward each other, leaving the final turn to the eyes.

    Angles here precede the rig's 0.74 pitch and 0.80 yaw multipliers.
    Keep some of the original nod and turn through each line.
    """
    weight = contact(t)
    elevation = radians(15.0 if mom else -14.5)
    turn_to = radians(61.5 if mom else -59.0)
    return (
        pitch + (elevation - pitch) * weight * 0.68,
        yaw + (turn_to - yaw) * weight * 0.91,
    )


def mother(t):
    def beat(a, b, c, d):
        return between(t, a, b, c, d)

    # Hear the name, freeze on the mental image, and turn to check his face.
    startle = beat(1.78, 2.23, 5.05, 5.51)
    watch = beat(1.89, 2.52, 4.06, 4.57) + beat(5.57, 6.37, 15.3, 16.5)
    watch += beat(23.7, 24.54, 28.05, 28.82) + beat(32.46, 33.41, 39.41, 40.51)
    watch += beat(42.32, 43.08, 44.67, 45.55)
    # Avoid eye contact during the inventory, then drop the chin on the verdict.
    away = beat(17.99, 19.86, 21.48, 22.49)
    down = beat(28.06, 28.98, 32.03, 32.94)
    defend = beat(8.57, 9.16, 10.64, 11.45)
    secret = beat(32.13, 32.65, 34.48, 35.73)
    yaw = 35 * watch - 14 * away - 10 * down + 8 * beat(5.99, 6.22, 8.49, 8.77)
    pitch = 12 * watch - 6 * away + 13 * down - 4 * startle - 6 * defend + 3 * secret
    pitch += 3.1 * beat(6.14, 6.6, 6.71, 7.02) - 4 * beat(34.05, 34.68, 35.22, 35.68)
    pitch += 5 * beat(42.34, 43.04, 43.62, 44.2)
    x = 0.89 * watch - 0.84 * away - 0.55 * down + 0.75 * beat(5.13, 5.53, 5.63, 6.12)
    x += 0.98 * beat(31.96, 32.33, 32.48, 33.23)
    z = -0.68 * watch + 0.64 * away - 0.91 * down - 0.27 * secret + 0.22 * startle
    z += 0.52 * beat(32.06, 32.45, 32.62, 33.18)
    z -= 0.34 * beat(3.54, 4.34, 4.87, 5.39)
    x -= 0.80 * beat(4.12, 4.44, 4.97, 5.45)
    # A small smile only escapes as she starts describing the fifth project.
    smile = turn(
        t,
        [
            (0, 0.32),
            (1.60, 0.32),
            (2.15, -0.22),
            (5.1, -0.17),
            (6.22, -0.27),
            (8.6, -0.16),
            (9.38, -0.47),
            (11.36, -0.31),
            (18.6, -0.24),
            (20.4, -0.12),
            (22, -0.28),
            (28, -0.25),
            (29.45, -0.41),
            (31.83, -0.18),
            (32.7, -0.26),
            (33.45, -0.32),
            (34.47, -0.08),
            (35.3, 0.26),
            (36.06, -0.04),
            (37.71, 0.41),
            (38.87, 0.50),
            (39.63, -0.17),
            (42.7, -0.09),
            (43.81, -0.41),
            (44.9, 0.20),
        ],
    )
    brow = 0.93 * startle + 0.62 * beat(5.88, 6.33, 6.72, 7.77) - 0.17 * defend
    brow += 0.34 * beat(18.71, 19.41, 20.7, 21.52) + 0.12 * down + 0.47 * secret
    brow += 0.46 * beat(34.34, 34.75, 35.2, 35.91) + 0.70 * beat(
        42.32, 43.1, 43.6, 44.45
    )
    # The eyes lead, the head follows, then the gaze settles on the child.
    x += 0.20 * beat(5.58, 5.91, 6.34, 6.82)
    x -= 0.17 * beat(6.28, 6.69, 8.34, 8.89)
    x -= 0.22 * beat(32.97, 33.3, 34.4, 34.93)
    smile += 0.13 - 0.16 * startle
    return yaw, pitch, smile, brow, max(-1, min(1, x)), max(-1, min(1, z)), BLINKS


def details(t):
    def beat(a, b, c, d):
        return between(t, a, b, c, d)

    shock = beat(1.80, 2.26, 5.09, 5.55)
    protest = beat(8.4, 8.97, 10.85, 11.48)
    caught = beat(27.92, 28.86, 31.84, 32.67)
    aside = beat(32.08, 32.61, 34.1, 35.22)
    idea = beat(35.8, 37.74, 38.97, 39.56)
    settle = (
        0.94
        - 0.21 * beat(-1, 0, 1.50, 2.06)
        - 0.36 * idea
        - 0.14 * beat(34.18, 34.91, 35.48, 36.1)
    )
    press = 0.52 * beat(5.24, 5.55, 5.82, 6.11) + 0.61 * beat(8.13, 8.47, 8.77, 9.08)
    press += (
        0.71 * beat(11.05, 11.62, 20.74, 21.39)
        + 0.48 * beat(27.17, 28.19, 29.77, 31.88)
        + 0.20 * beat(30.28, 31.48, 31.96, 32.23)
    )
    press += 0.64 * beat(32.85, 33.14, 33.38, 33.63) + 0.66 * beat(
        42.43, 43.21, 44.25, 45.0
    )
    wry = (
        -0.29 * protest
        + 0.26 * caught
        + 0.47 * beat(34.47, 35.13, 35.49, 36.18)
        + 0.68 * beat(43, 43.6, 44.6, 45.2)
    )
    eyes = (
        0.92 * shock
        + 0.59 * beat(5.81, 6.18, 6.95, 7.93)
        - 0.48 * protest
        - 0.13 * caught
    )
    eyes += 0.24 * aside + 0.21 * idea + 0.69 * beat(42.15, 43.19, 43.78, 44.61)
    knit = (
        0.45 * beat(6.82, 7.46, 8.07, 8.61)
        + 0.75 * protest
        - 0.77 * caught
        - 0.41 * aside
    )
    single = (
        0.65 * beat(6.14, 6.53, 7.2, 8.36)
        + 0.78 * protest
        - 0.45 * beat(18.44, 19.58, 20.7, 21.51)
    )
    single += (
        -0.22 * caught
        + 0.44 * beat(34.38, 34.76, 35.38, 36)
        + 0.33 * beat(43.11, 43.48, 44.02, 44.7)
    )
    purse = 0.55 * shock + 0.10 * beat(28.18, 28.91, 30.17, 31.87)
    settle -= 0.138 + 0.26 * idea
    eyes = eyes * 0.64 - 0.06 + 0.16 * caught + 0.19 * protest
    knit -= 0.48 * shock + 0.52 * aside
    wry *= 0.35
    return settle, press, wry, eyes, knit, single, purse


def articulation(mom, t, voice):
    """Jaw energy from dialogue with hand-keyed closures and rounded vowels."""
    from math import exp

    def marks(points, width):
        return max(exp(-(((t - i) / width) ** 2)) for i in points)

    if mom:
        close = marks((6.57, 7.78, 10.55, 32.97, 34.24, 36.35, 37.52, 38.05), 0.061)
        lip = marks(
            (
                6.44,
                7.19,
                7.89,
                8.14,
                9.3,
                9.98,
                10.26,
                10.5,
                33.78,
                34.65,
                36.1,
                36.48,
                38.1,
                38.57,
            ),
            0.129,
        )
    else:
        close = marks(
            (1.27, 2.82, 16.48, 19.78, 20.35, 22.36, 23.45, 25.54, 27.5, 28.65), 0.055
        )
        lip = marks(
            (
                1.47,
                1.76,
                1.95,
                13.89,
                14.23,
                15.13,
                16.7,
                17.5,
                18.3,
                19.4,
                21.93,
                22.54,
                23.59,
                23.86,
                25.57,
                27.6,
                27.83,
                28.81,
                29.32,
            ),
            0.12,
        )
    return min(0.95, voice * (1.18 - 0.63 * close)), lip * min(1, voice * 3.2)
