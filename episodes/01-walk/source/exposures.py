"""One frame selection for the Blender edit, release plate, clips and captions."""

from bisect import bisect_left
from itertools import pairwise

from timeline import FPS, FRAMES, SUBFRAMES
from timing import MOTION_FRAMES, OUTPUT_FPS, OUTPUT_FRAMES, source_tick

assert OUTPUT_FPS == FPS * 2
TICKS = tuple(source_tick(i) for i in range(OUTPUT_FRAMES))
assert all(a < b for a, b in pairwise(TICKS[:MOTION_FRAMES]))
assert all(t == TICKS[-1] for t in TICKS[MOTION_FRAMES:])
assert TICKS[0] == 0 and TICKS[-1] == 2 * FRAMES - 1


def boundary(frame):
    """Zero-based output boundary before a one-based Blender source frame."""
    if not 1 <= frame <= FRAMES + 1:
        raise ValueError(f"源帧越界 {frame}")
    return bisect_left(TICKS, (frame - 1) * 2)


def span(first, last):
    """Output index range for an inclusive pair of source frame numbers."""
    a, b = boundary(first), boundary(last + 1)
    if a >= b:
        raise ValueError("该源帧在变速剪辑中未单独停留，请向前或向后扩一个源帧")
    return range(a, b)


def exposure(i):
    frame = TICKS[i] // 2 + 1
    return ("g" if TICKS[i] % 2 and frame in SUBFRAMES else "f"), frame


def output_rows(rows):
    """Keep the archive's source frame numbers untouched for future edits."""
    for row in rows:
        start = boundary(row["first"])
        stop = boundary(row["end"])
        if start < stop:
            yield dict(row, first=start + 1, end=stop + 1)
