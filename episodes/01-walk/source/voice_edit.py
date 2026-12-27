"""Pitch and phrasing edits for the original 48 kHz readings.

The boy's edit points use sample offsets into “你能不能坚持一下啊？不要这么半途而废。”
The mother's curves are timed from the start of her final aligned line.
"""

from itertools import pairwise

import numpy as np
from timing import REPLY
from timing import SAMPLE_RATE as SR

# Seconds on the original 45 s clock and gain corrections in dB.
# fmt: off
EMPHASIS = (
    (0, 0), (1.5, 0), (2.25, 0.25), (2.75, -0.8), (3.1, -2),
    (11.5, 0), (12.09, 0), (12.71, -1.4), (13.07, -1.75), (13.41, -1.3),
    (13.88, -0.8), (14.36, -1.45), (14.74, 0.35), (15.34, 0.34), (15.84, -1.8),
    (16.37, -2.3), (16.86, -1.85), (17.34, 0.55), (17.84, 0.15), (18.43, -0.15),
    (18.82, -1.35), (19.15, -2.1), (19.58, -1.7), (19.96, 0.7), (20.43, 0),
    (21.12, -0.85), (21.48, -0.7), (21.98, -0.55), (22.2, 0.35), (22.5, 0),
    (22.93, -1.4), (23.25, -1.1), (23.75, 0.05), (24.38, -1.6),
)

# Approximate fundamental frequency in Hz, used to find nearby vowel cycles.
PITCH = (
    (0.2, 225), (0.29, 224), (0.38, 201), (0.49, 219), (0.54, 248),
    (0.613, 296), (0.68, 354), (0.73, 356), (0.77, 330), (0.81, 285),
    (0.87, 244), (0.93, 242), (0.99, 283), (1.04, 277), (1.375, 356),
    (1.41, 370), (1.5, 430), (1.565, 444), (1.64, 310), (1.75, 282),
    (1.8, 258), (1.865, 230), (1.915, 234), (2.04, 274), (2.08, 235),
    (2.12, 211), (2.16, 189), (2.2, 167), (2.24, 155), (2.3, 147),
    (2.38, 143), (2.82, 215), (2.9, 238), (2.96, 306), (3, 345),
    (3.04, 372), (3.12, 403), (3.17, 402), (3.2, 393), (3.36, 298),
    (3.4, 279), (3.44, 259), (3.48, 232), (3.52, 218), (3.56, 203),
    (3.6, 183), (3.64, 167), (3.68, 149), (4.02, 320), (4.08, 294),
    (4.16, 255), (4.2, 231), (4.24, 223), (4.4, 214), (4.44, 223),
    (4.49, 236), (4.56, 225), (4.61, 220), (4.67, 236), (4.71, 250),
    (4.87, 288), (4.92, 265), (4.96, 242), (5.01, 210),
)

# Gain envelope in dB, relative to the start of the two-line excerpt.
ENVELOPE = (
    (0, -1), (0.25, -1.1), (0.52, -1.2), (0.68, -3.8), (0.74, -3.4),
    (0.89, -3.9), (1.03, -5.5), (1.305, -2.8), (1.52, -2.4), (1.61, -2.2),
    (1.68, -1.8), (1.75, 1.2), (1.9, 0.5), (1.96, -2.6), (2.04, -2.5),
    (2.15, -2.8), (2.28, -5), (2.405, -7), (2.8, 0), (2.93, -0.5),
    (3.02, -5.0), (3.12, -6.5), (3.2, -6.4), (3.27, -3.8), (3.4, -3.3),
    (3.52, -2.6), (3.65, -4.4), (3.96, -0.2), (4.09, -0.8), (4.21, -0.5),
    (4.39, 1), (4.48, 0.3), (4.66, -0.7), (4.8, -0.6), (4.9, -2.7),
    (5.1, -5),
)

# Local tempo and pitch bends (seconds, semitones). Gaps mark edited pauses.
VOWELS = {
    10608: (1.32, ((0.22, 0), (0.37, 0.1), (0.49, -0.5), (0.61, -2.6))),
    31200: (1.22, ((0.65, -3.4), (0.725, -3.5), (0.785, -3), (0.874, -1), (0.97, -1.9), (1.025, -2.75))),
    66240: (1.11, ((1.38, -2.35), (1.465, -3.65), (1.56, -4.25), (1.59, -4.25))),
    83808: (1.06, ((1.746, -0.8), (1.85, -0.4), (1.934, -0.9))),
    98208: (1.075, ((2.04, -1.35), (2.125, -0.7), (2.21, 0.0), (2.36, 0))),
    135936: (1.28, ((2.83, 0.0), (2.91, -0.7), (3.05, -3.4), (3.14, -4.1), (3.22, -4.4))),
    160896: (1.2, ((3.35, -1.7), (3.46, -1.1), (3.57, -0.15), (3.691, 0.0))),
    193200: (1.045, ((4.025, -2), (4.13, -1.25), (4.24, -0.45))),
    211440: (1.06, ((4.4, 0.15), (4.52, 0.16), (4.625, -0.6), (4.7, -1.3))),
    233904: (1.045, ((4.87, -1.15), (4.95, -1.4), (5.02, -2.15))),
}

# Original pitch (Hz) and gentle rises (semitones) on “生活”, “剧” and “了”.
# Keep the breath and unvoiced parts of “小剧场” intact.
MOM_PITCH = (
    (2.015, 262), (2.065, 264), (2.105, 280), (2.15, 254), (2.175, 241),
    (2.21, 243), (2.25, 251), (2.28, 230), (2.474, 235), (2.5, 271),
    (2.525, 295), (2.56, 275), (2.831, 165), (2.877, 174), (2.897, 168),
    (2.925, 162), (2.960, 154), (2.982, 149),
)
MOM_RISE = (
    (2.018, 2.285, ((2.02, 0), (2.115, 0.85), (2.185, 0.4), (2.25, 1.05), (2.285, 0.7))),
    (2.473, 2.558, ((2.475, 0.65), (2.51, 1.4), (2.55, 1.0))),
    (2.832, 2.991, ((2.835, 0.5), (2.878, 1.3), (2.91, 1.85), (2.938, 2.65), (2.979, 3.55))),
)

# fmt: on


def envelope(count, points, scale=1, boost=0):
    db = np.interp(np.arange(count) / SR, *zip(*points)) * scale + boost
    return 10.0 ** (db[:, None] / 20)


def _period(k, guide):
    return SR / np.interp(k / SR, *zip(*guide))


def _marks(mono, start, stop, guide):
    """Match each successive pulse by normalized waveform correlation."""
    marks = [start]
    while marks[-1] < stop:
        k = marks[-1]
        step = _period(k + _period(k, guide) * 0.5, guide)
        radius, window = int(step * 0.14), round(step * 0.82)
        search = k + round(step) - radius
        ref = mono[k - window : k + window]
        scan = mono[search - window : search + window + 2 * radius]
        energy = np.convolve(scan**2, np.ones(2 * window), mode="valid")
        score = np.correlate(scan, ref) / np.sqrt(
            np.maximum(1e-12, energy * (ref @ ref))
        )
        best = np.argmax(score - 0.012 * np.linspace(-1, 1, len(score)) ** 2)
        marks.append(search + best if score[best] > 0.44 else k + round(step))
    marks[-1] = stop
    return np.asarray(marks)


def _vowel(take, mono, start, stop, size, tempo, contour, guide=PITCH):
    """Overlap tapered pulses. Pitch follows the contour independently of duration."""
    marks = _marks(mono, start, stop, guide)
    out = np.zeros((size, take.shape[1]))
    weight = np.zeros(size)
    times, pitch = np.array(contour).T
    pitch *= 0.89
    cursor = 0.0
    # Allow for a window centred beyond the last sample.
    while cursor < size + 512:
        k = round(cursor)
        target = start + k * tempo
        i = np.argmin(abs(marks - target))
        pos = marks[i]
        width = round(_period(pos, guide) * 1.38)
        left, right = max(0, k - width), min(size, k + width + 1)
        if right > left:
            taper = np.hanning(2 * width + 1)[left - k + width : right - k + width]
            out[left:right] += take[pos + left - k : pos + right - k] * taper[:, None]
            weight[left:right] += taper
        low, high = max(0, i - 1), min(len(marks) - 1, i + 1)
        period = (marks[high] - marks[low]) / (high - low)
        semitones = np.interp(target / SR, times, pitch)
        cursor += period * 2.0 ** (-semitones / 12)
    out /= np.maximum(weight[:, None], 1e-10)

    # Return to the original release over one and a half periods.
    n = round(int(_period(stop, guide)) * 1.5)
    fade = np.linspace(0, 1, n)[:, None]
    out[-n:] = out[-n:] * (1 - fade) + take[stop - n : stop] * fade
    n = int(_period(start, guide))
    fade = np.linspace(0, 1, n)[:, None]
    out[:n] = out[:n] * fade + take[start : start + n] * (1 - fade)
    return out


def last_line(mono):
    """Lift the end of the admission without moving a single word boundary."""
    out = mono.copy()
    for a, b, bend in MOM_RISE:
        i, j = round(a * SR), round(b * SR)
        vowel = _vowel(mono[:, None], mono, i, j, j - i, 1, bend, MOM_PITCH)[:, 0]
        out[i:j] = vowel * np.linalg.norm(mono[i:j]) / max(np.linalg.norm(vowel), 1e-9)
    levels = (
        (1.95, 0),
        (2.075, 0.3),
        (2.21, 0.4),
        (2.47, 0.6),
        (2.68, 0.25),
        (2.83, 0.45),
        (2.93, 1.3),
        (3.03, 0.6),
    )
    return out * envelope(len(out), levels)[:, 0]


def reply(original):
    """Restore the approved pitch edits and shorten five pauses, without files."""
    # Reproduce 16-bit intermediate rounding so the pulse search uses the
    # same samples as the approved take. Estimate periods before gain rides.
    dry = np.rint(original * 32767) / 32768
    mono = dry.mean(axis=1)
    take = dry * envelope(len(dry), ENVELOPE, scale=1.09, boost=2.28)
    out = np.empty((REPLY[-1][1], 2))
    for (start, dest), (stop, end) in pairwise(REPLY):
        size = end - dest
        if size == stop - start:
            out[dest:end] = take[start:stop]
        elif start in VOWELS:
            out[dest:end] = _vowel(take, mono, start, stop, size, *VOWELS[start])
        else:
            half = size // 2
            mid = dest + half
            out[dest:mid] = take[start : start + half]
            out[mid:end] = take[stop - half : stop]
            out[mid - 120 : mid] *= np.linspace(1, 0, 120)[:, None]
            out[mid : mid + 120] *= np.linspace(0, 1, 120)[:, None]
    return np.rint(out * 32768) / 32768
