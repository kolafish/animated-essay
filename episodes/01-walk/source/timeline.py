"""Source animation seconds. timing.py maps them to final picture and sound."""

FPS = 12
SECONDS = 45
FRAMES = SECONDS * FPS
SIZE = (1920, 1080)
HAND_IN, HAND_OUT = 40.08, 42.25
# Hold four for 17 source ticks, then release the thumb in seven ticks.
OPEN_START, OPEN_END = 979 / 24, 986 / 24
TITLE = HAND_OUT + 1.25
PAIRED_PROFILES = (range(106, 142), range(433, 473))
# Frames are 1-based in Blender. Never sample into the returning reaction shot.
HAND_FRAMES = range(round(HAND_IN * FPS) + 1, round(HAND_OUT * FPS) + 1)
TRACK_FRAMES = range(16, 52)
SUBFRAMES = frozenset((*TRACK_FRAMES[:-1], *HAND_FRAMES[:-1]))
CROW_FRAMES = range(round(30 * FPS) + 1, round(31.58 * FPS) + 1)
MOTHER_CLOSE = (range(52, 106), range(380, 433))
BOY_CLOSE = (range(142, 331), range(473, 482), range(508, 523))


# Minimum Cycles samples for the portrait lights, crow and hand insert.
# Split at the cut so a high setting never bleeds into adjacent wide shots.
def render_ranges():
    current = 1
    for frames, minimum in (
        (range(1, 16), 12),
        (MOTHER_CLOSE[0], 6),
        (CROW_FRAMES, 8),
        (MOTHER_CLOSE[1], 6),
        (HAND_FRAMES, 16),
    ):
        if current < frames.start:
            yield range(current, frames.start), 4
        yield frames, minimum
        current = frames.stop
    yield range(current, FRAMES + 1), 4


# Each end time is exclusive. Keep the silent beat after 半途而废.
CUES = (
    (0.95, 3.15, "boy", "海马卷卷是什么？"),
    (6.00, 8.55, "mom", "你是怎么知道海马卷卷的？"),
    (8.85, 11.35, "mom", "你又偷看我手机了？"),
    (12.00, 12.95, "boy", "你看啊，"),
    (13.10, 15.80, "boy", "一开始是那个写小说的网站，"),
    (16.00, 18.80, "boy", "然后是写回忆录的小程序，"),
    (19.10, 21.35, "boy", "然后又是 Life Mem App，"),
    (21.45, 24.35, "boy", "今天又冒出来一个海马卷卷。"),
    (24.90, 27.25, "boy", "你能不能坚持一下啊？"),
    (27.50, 29.95, "boy", "不要这么半途而废。"),
    (32.20, 33.10, "mom", "其实……"),
    (33.55, 35.60, "mom", "还有一个更新的呢。"),
    (36.00, 39.25, "mom", "我开始做一个视频版的生活小剧场了！"),
)

CARD_TIMES = tuple(start for start, *_ in CUES[4:8]) + (HAND_OUT,)

DURATIONS = (
    1.84,
    2.29,
    2.01,
    0.78,
    2.40,
    2.49,
    1.72,
    2.56,
    1.99,
    1.95,
    0.73,
    1.72,
    3.10,
)
