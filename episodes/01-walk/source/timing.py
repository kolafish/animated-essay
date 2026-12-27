"""Map the original 45-second performance to the approved 24 fps cut.

The motion runs to 37.441 s. Hold the last exposure for 22 more frames
without stretching the dialogue, title entrance or fifth-finger gag.
"""

from bisect import bisect_right

OUTPUT_FPS = 24
SAMPLE_RATE = 48_000
BASE = 1.12
MOM = 1.06
BOY = 1.10

# Source seconds, additional speed, contribution to the dialogue mix.
# Only the manually rephrased last two lines skip the base speed increase.
BLOCKS = (
    (0.00, 0.78, 1, "park"),
    (0.78, 3.30, BOY, "boy"),
    (3.30, 5.83, 1, "phone"),
    (5.83, 11.61, MOM, "mom"),
    (11.61, 24.75, BOY, "boy"),
    (24.75, 30.00, BOY, "edited"),
    (30.00, 31.87, 1, "crow"),
    (31.87, 39.32, MOM, "mom"),
    (39.32, 45.00, 1, "title"),
)

# Pairs of source and edited sample offsets from 24.75 s, before BOY.
# Each pair fixes a vowel or pause boundary independently of the audio backend.
# fmt: off
REPLY = (
    (0, 0), (10608, 10608), (29557, 24683), (31200, 26326),
    (49320, 40903), (50640, 42223), (61680, 45295), (66240, 49855),
    (76086, 58513), (83808, 66235), (92890, 74416), (98208, 79734),
    (113316, 93503), (117120, 97307), (131280, 108107), (135936, 112763),
    (154556, 127094), (160896, 133434), (177397, 146676), (179520, 148799),
    (191952, 151199), (193200, 152447), (203851, 162218), (206448, 164815),
    (210192, 166543), (211440, 167791), (225734, 180960), (228720, 183946),
    (232800, 186682), (233904, 187786), (241135, 194512), (252000, 205377),
)

# fmt: on


def _anchors():
    elapsed = 0.0
    yield 0.0, elapsed
    for start, end, factor, part in BLOCKS:
        if part == "edited":
            for src, dst in REPLY[1:]:
                yield start + src / SAMPLE_RATE, elapsed + dst / SAMPLE_RATE / factor
            elapsed += REPLY[-1][1] / SAMPLE_RATE / factor
        else:
            elapsed += (end - start) / BASE / factor
            yield end, elapsed


_SOURCE, _OUTPUT = zip(*_anchors())
MOTION_FRAMES = round(_OUTPUT[-1] * OUTPUT_FPS)
TITLE_HOLD = 22
OUTPUT_FRAMES = MOTION_FRAMES + TITLE_HOLD
OUTPUT_SECONDS = OUTPUT_FRAMES / OUTPUT_FPS


def _map(t, src, dst):
    if t <= src[0]:
        return dst[0]
    if t >= src[-1]:
        return dst[-1]
    i = bisect_right(src, t)
    weight = (t - src[i - 1]) / (src[i] - src[i - 1])
    return dst[i - 1] + weight * (dst[i] - dst[i - 1])


def to_output(t):
    """Source seconds to output seconds, clamped to the continuous edit."""
    return _map(t, _SOURCE, _OUTPUT)


def to_source(t):
    """Output seconds to source seconds, clamped to the performance."""
    return _map(t, _OUTPUT, _SOURCE)


def source_tick(i):
    """Zero-based original 24 fps exposure at the centre of output frame i."""
    if not 0 <= i < OUTPUT_FRAMES:
        raise IndexError(i)
    i = min(i, MOTION_FRAMES - 1)
    return int(to_source((i + 0.5) / OUTPUT_FPS) * OUTPUT_FPS)
