"""Turn the park recording's footfalls into short cues without extra source files."""

import numpy as np
from import_lines import SR, gain, pan, sample
from timeline import CARD_TIMES, OPEN_END, TITLE


def effects(bed):
    track = np.zeros_like(bed)

    def strike(start, length):
        # A few milliseconds of the sole hitting the track excite each resonator.
        at, n = sample(start), sample(length)
        raw = bed[at : at + n].mean(axis=1)
        return np.diff(raw, prepend=raw[0]) * np.hanning(n)

    def place(at, sound, peak, side=0.0):
        first = sample(at)
        x = sound * (gain(peak) / max(np.max(abs(sound)), 1e-12))
        track[first : first + len(x)] += x[:, None] * pan(side)

    def ring(hit, hz, decay, bend=0.0):
        # The initial pitch glide gives the phone a much softer edge than the wood.
        t = np.arange(sample(0.32)) / SR
        phase = hz * (t - bend * 0.016 * (1 - np.exp(-t / 0.016)))
        response = np.sin(2 * np.pi * phase) * np.exp(-t / decay)
        out = np.convolve(hit, response)[: len(t)]
        out[-480:] *= np.linspace(1, 0, 480)
        return out / max(np.max(abs(out)), 1e-12)

    toe = strike(1.097, 0.003)
    bubble = ring(toe, 570, 0.038, 0.67) + 0.16 * ring(toe, 1140, 0.021, 0.67)
    place(4.36, bubble, -13, -0.19)

    # Use one recognisable touch sound, stepping up with each counted project.
    for at, hz, delay, side in zip(
        CARD_TIMES,
        (988, 1109, 1245, 1480, 1661),
        (0.10, 0.10, 0.10, 0.11, 0.055),
        (0.20, 0.20, 0.20, 0.20, -0.20),
        strict=True,
    ):
        tone = ring(toe, hz, 0.066, 0.09) + 0.28 * ring(toe, hz * 2.01, 0.029)
        place(at + delay, tone, -11.0, side)

    heel = strike(39.306, 0.004)
    knock = ring(heel, 358, 0.026) + 0.82 * ring(heel, 920, 0.012)
    knock += 0.51 * ring(heel, 1890, 0.008)
    place(OPEN_END, knock, -10.5)

    # A broad rubber impact, a dry paper edge and the spring settling back.
    stamp = ring(heel, 160, 0.038, -0.21) + 0.58 * ring(heel, 335, 0.025)
    stamp += 0.24 * ring(heel, 792, 0.012)
    paper = strike(1.085, 0.090)
    paper = np.convolve(paper, np.hanning(12), mode="same")
    paper = np.tanh(2.3 * paper / max(np.max(abs(paper)), 1e-12))
    stamp[: len(paper)] += 0.68 * paper
    place(TITLE + 0.14, stamp, -7.5)
    place(TITLE + 0.206, stamp, -24)
    return track
