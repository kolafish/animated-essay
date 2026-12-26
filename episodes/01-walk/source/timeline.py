"""Time in seconds shared by the animation, soundtrack and subtitles."""

FPS = 12
SECONDS = 45
FRAMES = SECONDS * FPS
HAND_IN, HAND_OUT = 40.08, 42.25
OPEN_START, OPEN_END = 40.38, 41.92
TITLE = 43.08
# Frames are 1-based in Blender. Never sample into the returning reaction shot.
HAND_FRAMES = range(round(HAND_IN * FPS) + 1, round(HAND_OUT * FPS) + 1)
CROW_FRAMES = range(round(30 * FPS) + 1, round(31.58 * FPS) + 1)
MOTHER_CLOSE = (range(52, 106), range(380, 433))


# Minimum Cycles samples for the portrait lights, crow and hand insert.
# Split at the cut so a high setting never bleeds into adjacent wide shots.
def render_ranges():
    current = 1
    for frames, minimum in (
        (range(1, 16), 12),
        (MOTHER_CLOSE[0], 5),
        (CROW_FRAMES, 8),
        (MOTHER_CLOSE[1], 5),
        (HAND_FRAMES, 16),
    ):
        if current < frames.start:
            yield range(current, frames.start), 1
        yield frames, minimum
        current = frames.stop
    yield range(current, FRAMES + 1), 1


# Insert your own (start, end, role, text) tuples here. End times are exclusive.
# Roles are "mom" and "boy". Supply one active duration per cue.
CUES = ()
DURATIONS = ()
