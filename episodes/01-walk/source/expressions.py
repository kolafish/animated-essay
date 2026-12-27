"""Direct this episode's performance on the shared, already assembled faces."""

from acting import between, ease
from performance import articulation, contact, details, inspiration
from portrait_rig import face_rig
from timeline import FPS, HAND_OUT, SUBFRAMES


def build(mom, head):
    rig = face_rig.Face(head, SUBFRAMES)

    def pose(f, t, blink, talk, smile, brow, x, z):
        meet = contact(t + 0.12)
        x += meet * ((1 if mom else -1) - x)
        z += meet * ((-0.74 if mom else 0.88) - z)
        blink = min(1, blink * 1.3)
        if mom:
            press, wide, knit, single = details(t)
            pride, look, _ = inspiration(t)
            x += (0.34 - x) * look
            z += (0.34 - z) * look - 0.17 * pride * (1 - look)
            # Keep her uneven brows at rest, easing into the authored reaction.
            single -= 0.32 * (1 - min(1.0, abs(single) * 2.5)) * (1 - meet)
            # On the last syllable let the hand come down, hold a smiling
            # blink on 426–428, then meet his eyes before the next cut.
            blink = max(blink, between(t, 35.25, 425 / FPS, 427 / FPS, 35.9))
        else:
            # Hold his relaxed upper lids through the list. Open briefly
            # while waiting for an answer, then return to the final squint.
            press, wide, knit, single = 0, brow * 0.32, -0.46 * brow, 0.32 - 0.28 * brow
            weight = 1 - ease(t, 39.24, 39.66)
            blink = max(blink, weight * (0.23 - 0.11 * max(0, brow)))
            brow *= 0.72
            if 39 <= t < 40:
                # Hold full contact on exposures 476 and 477.
                blink = between(t, 39.33, 475 / FPS, 476 / FPS, 39.92)
            # Settle into a half-lidded stare before cutting back from the hand.
            blink = max(blink, 0.45 * ease(t, HAND_OUT - 0.40, HAND_OUT))
        opening, rounding = articulation(mom, t, talk)
        if mom and 3.1 < t < 5.57:
            # Let the eyes carry the surprise. Only part her lips on the inhale.
            opening = min(opening, 0.35)
        mouth = face_rig.mouth_index(opening, rounding, smile, press, mom=mom)
        rig.pose(
            f,
            mouth=mouth,
            blink=blink,
            wide=0.33 * wide + 0.13 * min(0, z) - (0.12 * max(0, smile) if mom else 0),
            brow=brow,
            knit=knit,
            single=single,
            x=x,
            z=z,
            meet=meet,
        )

    return pose
