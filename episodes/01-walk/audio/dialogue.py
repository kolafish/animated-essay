"""Edit already recorded dialogue against timeline.CUES. No generation or network.

Run from the project .venv with FFmpeg on PATH:
    python episodes/01-walk/audio/dialogue.py --plan
    python episodes/01-walk/audio/dialogue.py

Place per-line raw/01.wav ... raw/13.wav, or two compact, dry recordings
(raw/boy.wav and raw/mom.wav) following --plan. A numbered recording overrides
that one line. Use --timeline for full-length pre-timed single-speaker tracks.
The 45-second rehearsal and stems go to cache/dialogue on the source clock.
"""

import argparse
import json
import subprocess
import sys
import wave
from functools import lru_cache

import numpy as np
from soundtrack import BASE, FRAMES, RAW, SR, fade, gain, pan, sample, write

sys.path.insert(0, str(BASE.parent / "source"))
from timeline import CUES, DURATIONS

OUTPUT = BASE.parent / "cache" / "dialogue"
LEVELS_DB = (
    -19,
    -18.4,
    -18.7,
    -19.8,
    -19,
    -19.2,
    -19.1,
    -18.6,
    -18.2,
    -18.9,
    -23.9,
    -22.9,
    -22.7,
)
assert len(CUES) == len(DURATIONS) == len(LEVELS_DB)


def plan(timeline=False):
    """Return film cue index → dry recording slot (seconds, end exclusive)."""
    cursor = {"boy": 0.35, "mom": 0.35}
    slots = {}
    for index, (start, end, role, _) in enumerate(CUES):
        a = start if timeline else cursor[role]
        b = end if timeline else round(a + DURATIONS[index], 2)
        slots[index] = a, b
        gap = 0.75 if index in (0, 2, 7) else 0.46
        cursor[role] = round(b + gap, 2)
    return slots


def describe(slots):
    result = {}
    for role in ("boy", "mom"):
        lines = []
        for i, (a, b) in slots.items():
            if role == CUES[i][2]:
                lines.append({"cue": i + 1, "start": a, "end": b, "text": CUES[i][3]})
        result[role] = {"seconds": round(lines[-1]["end"] + 0.48, 1), "lines": lines}
    print(json.dumps(result, ensure_ascii=False, indent=2))


def ffmpeg(data, filters):
    """Use the established FFmpeg time stretcher only where a cue would overrun."""
    raw = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(SR),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            filters,
            "-f",
            "f32le",
            "-ar",
            str(SR),
            "-ac",
            "1",
            "pipe:1",
        ],
        input=data.astype("<f4").tobytes(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


@lru_cache(maxsize=16)
def recording(name):
    path = RAW / (name + ".wav")
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError(f"Expected a mono or stereo 16-bit WAV at {path}")
        src = np.frombuffer(w.readframes(w.getnframes()), "<i2")
        src = src.reshape(-1, w.getnchannels()).mean(axis=1) / 32768
        if w.getframerate() != SR:
            src = ffmpeg(src, f"asetrate={w.getframerate()},aresample={SR}")
    return ffmpeg(src, "highpass=f=64:p=2")


def short_rms(data, block=480):
    windows = data[: len(data) // block * block].reshape(-1, block)
    return np.sqrt(np.mean(windows**2, axis=1))


def nearest_gap(data, middle):
    """Find a quiet 60 ms splice near the nominal inter-line pause."""
    left = max(0, sample(middle - 0.36))
    right = min(len(data), sample(middle + 0.36))
    energies = short_rms(data[left:right])
    if len(energies) < 6:
        raise ValueError("Recording shorter than planned. Use numbered WAVs instead.")
    local = np.convolve(energies, np.ones(6) / 6, mode="valid")
    seconds = left / SR + 0.03 + np.arange(len(local)) * 0.01
    cost = 20 * np.log10(np.maximum(local, 0.00012)) + 28 * (seconds - middle) ** 2
    return sample(seconds[np.argmin(cost)])


def section(i, slots):
    stem = f"{i + 1:02d}"
    if (RAW / (stem + ".wav")).is_file():
        return recording(stem).copy()
    role = CUES[i][2]
    source = recording(role)
    own = [k for k, line in enumerate(CUES) if line[2] == role]
    n = own.index(i)
    a, b = slots[i]
    first = (
        nearest_gap(source, (slots[own[n - 1]][1] + a) * 0.5)
        if n
        else max(0, sample(a - 0.25))
    )
    last = (
        nearest_gap(source, (b + slots[own[n + 1]][0]) * 0.5)
        if n + 1 < len(own)
        else min(len(source), sample(b + 0.38))
    )
    return source[first:last].copy()


def align(data, target, level):
    """Keep leading consonants, complete releases and all inside pauses."""
    rms = short_rms(data)
    if len(rms) < 5 or max(rms) < 1e-4:
        raise ValueError("No speech in this slot. Check the requested cue.")
    active = np.flatnonzero(rms > max(np.percentile(rms, 95) * gain(-34), 8e-5))
    clip = data[max(0, (active[0] - 5) * 480) : (active[-1] + 9) * 480]
    stretch = max(1.0, (len(clip) + sample(0.025)) / target)
    if stretch > 1.25:
        raise ValueError(
            "This line overflows the slot by over 25%. Shorten that dry take."
        )
    if stretch > 1:
        clip = ffmpeg(clip, f"atempo={stretch:.7f}")
    if len(clip) > target:
        raise ValueError(
            "The full line did not fit. Check the leading and trailing breaths."
        )
    # Normalize only the voiced portion. Preserve variations inside each phrase.
    rms = short_rms(clip)
    voiced = rms[rms > rms.max() * gain(-23)]
    clip *= gain(level) / np.sqrt(np.mean(voiced**2))
    # A smooth knee only on unusually sharp peaks; zero change below threshold.
    knee, ceiling = 0.54, 0.74
    peaks = abs(clip) > knee
    clip[peaks] = np.sign(clip[peaks]) * (
        knee + (ceiling - knee) * np.tanh((abs(clip[peaks]) - knee) / (ceiling - knee))
    )
    return fade(clip[:, None], 0.007, 0.018), stretch


def assemble(slots, *, recordings=None):
    stems = {k: np.zeros((FRAMES, 2)) for k in ("boy", "mom")}
    for i, (start, end, role, words) in enumerate(CUES):
        n = sample(end) - sample(start)
        try:
            data = section(i, slots) if recordings is None else recordings[i].copy()
            clip, speed = align(data, n, LEVELS_DB[i])
        except ValueError as e:
            raise ValueError(f"Cue {i + 1}, {role} — {words} {e}") from e
        off = min(sample(0.08), (n - len(clip)) // 4)
        p = sample(start) + off
        placement = -0.085 if role == "mom" else 0.085
        stems[role][p : p + len(clip)] = clip * pan(placement)
        print(
            f"{i + 1:02d} {role} {p / SR:.3f}–{(p + len(clip)) / SR:.3f}, "
            f"tempo {speed:.03f}  {words}"
        )
    for role, samples in stems.items():
        write(OUTPUT / f"{role}.wav", samples)
    return stems["boy"] + stems["mom"]


def mix(dry):
    with wave.open(str(BASE / "bed.wav"), "rb") as wav:
        assert wav.getparams()[:4] == (2, 2, SR, FRAMES)
        bed = np.frombuffer(wav.readframes(FRAMES), "<i2").reshape(-1, 2) / 32768.0
    # The park opens back up after each reply. No music or artificial room tone.
    t = np.arange(FRAMES) / SR
    bed_db = np.full(FRAMES, 4.0)
    for a, b, _, _ in CUES:
        bed_db = np.minimum(
            bed_db, np.interp(t, [a - 0.23, a, b, b + 0.38], [4.0, 0.5, 0.5, 4.0])
        )
    bed_db = np.minimum(
        bed_db, np.interp(t, [29.9, 30.08, 30.6, 30.9], [4.0, 0.0, 0.0, 4.0])
    )
    result = dry + bed * gain(bed_db[:, None])
    level = min(gain(1.0), gain(-1.6) / np.max(abs(result)))
    write(OUTPUT / "mix.wav", result * level)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan", action="store_true", help="Only print the dry take script."
    )
    parser.add_argument(
        "--timeline",
        action="store_true",
        help="Inputs follow the 45-second source clock.",
    )
    parser.add_argument(
        "--dry", action="store_true", help="Only align voice stems for review."
    )
    args = parser.parse_args()
    slots = plan(args.timeline)
    if args.plan:
        describe(slots)
    else:
        dry = assemble(slots)
        if not args.dry:
            mix(dry)
