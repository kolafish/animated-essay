"""Dialogue, exposure and end-hold checks. No renders or local cache needed."""

import unittest
from itertools import pairwise

from exposures import TICKS, boundary, exposure, output_rows, span
from timeline import CUES, FPS, FRAMES, HAND_FRAMES, SUBFRAMES, TRACK_FRAMES
from timing import (
    BASE,
    BLOCKS,
    BOY,
    MOM,
    MOTION_FRAMES,
    OUTPUT_FPS,
    OUTPUT_FRAMES,
    OUTPUT_SECONDS,
    REPLY,
    SAMPLE_RATE,
    TITLE_HOLD,
    to_output,
    to_source,
)


class TimingTests(unittest.TestCase):
    def test_approved_dialogue(self):
        self.assertEqual((BASE, MOM, BOY), (1.12, 1.06, 1.10))
        self.assertEqual((MOTION_FRAMES, TITLE_HOLD, OUTPUT_FRAMES), (899, 22, 921))
        self.assertEqual(CUES[6], (19.1, 21.35, "boy", "然后又是 Life Mem App，"))
        self.assertLess(CUES[6][1], CUES[7][0])
        self.assertEqual(OUTPUT_FPS, 24)
        self.assertEqual(round(OUTPUT_SECONDS * SAMPLE_RATE), 1_842_000)
        starts = [round(to_output(a) * 1000) for a, *_ in CUES]
        self.assertEqual(
            starts,
            [
                834,
                5144,
                7545,
                10186,
                11079,
                13433,
                15949,
                17856,
                20671,
                22596,
                26372,
                27509,
                29573,
            ],
        )
        for a, b, role, words in CUES:
            _start, end, factor, block = next(r for r in BLOCKS if r[0] <= a < r[1])
            self.assertLessEqual(b, end, words)
            self.assertEqual(role, "boy" if block == "edited" else block)
            self.assertEqual(factor, MOM if role == "mom" else BOY)
            if block != "edited":
                self.assertAlmostEqual(
                    to_output(b) - to_output(a), (b - a) / BASE / factor
                )

    def test_sample_boundaries(self):
        # The manually joined words are already edited. Applying BASE twice
        # would displace the '半途而废' gesture and the cutaway.
        start = next(a for a, _, _, part in BLOCKS if part == "edited")
        for src, cut in REPLY:
            self.assertAlmostEqual(
                to_output(start + src / SAMPLE_RATE) - to_output(start),
                cut / SAMPLE_RATE / BOY,
            )
        for i in range(MOTION_FRAMES):
            t = (i + 0.5) / OUTPUT_FPS
            self.assertAlmostEqual(to_output(to_source(t)), t)
        self.assertTrue(all(a < b for a, b in pairwise(TICKS[:MOTION_FRAMES])))
        self.assertEqual((TICKS[0], TICKS[-1]), (0, 2 * FRAMES - 1))

    def test_clips_and_artwork(self):
        self.assertEqual(span(1, FRAMES), range(921))
        self.assertEqual(span(16, 51), range(26, 86))
        self.assertEqual(span(482, 507), range(793, 840))
        self.assertEqual(span(508, 522), range(840, 866))
        labels = [{"first": f, "end": f + 1} for f in range(1, FRAMES + 1)]
        art = list(output_rows(labels))
        self.assertEqual(art[0]["first"], 1)
        self.assertEqual(art[-1]["end"], OUTPUT_FRAMES + 1)
        self.assertTrue(all(x["end"] == y["first"] for x, y in pairwise(art)))
        self.assertEqual(labels[0], {"first": 1, "end": 2})
        for i in range(MOTION_FRAMES):
            letter, f = exposure(i)
            self.assertTrue(boundary(f) <= i < boundary(f + 1))
            if letter == "g":
                self.assertIn(f, SUBFRAMES)
                self.assertTrue(f in HAND_FRAMES or f in TRACK_FRAMES)
                self.assertEqual(TICKS[i] % 2, 1)
            self.assertLessEqual(
                abs(to_output((f - 1) / FPS) - i / OUTPUT_FPS), 1 / FPS
            )

    def test_title_hold(self):
        self.assertEqual(OUTPUT_SECONDS, 38.375)
        for i in range(MOTION_FRAMES - 1, OUTPUT_FRAMES):
            self.assertEqual(exposure(i), ("f", FRAMES))
        self.assertEqual(boundary(FRAMES + 1), OUTPUT_FRAMES)
        (title,) = output_rows([{"first": 529, "end": FRAMES + 1}])
        self.assertLess(title["first"], MOTION_FRAMES)
        self.assertEqual(title["end"], OUTPUT_FRAMES + 1)


if __name__ == "__main__":
    unittest.main()
