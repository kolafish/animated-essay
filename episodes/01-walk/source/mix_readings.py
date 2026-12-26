"""Local assembly of 13 already-recorded lines and the park sound bed.

Run .venv/bin/python episodes/01-walk/source/mix_readings.py from the root.
Inputs are numbered 01.wav through 13.wav in audio/lines, in CUES order.
Writes only to cache/mix-cut. No speech generation, model loading or network I/O.
"""

import json
import tempfile
import wave
from pathlib import Path

import numpy as np
from foley import effects
from import_lines import (
    BLOCK,
    LENGTH,
    LEVELS_DB,
    SR,
    activity,
    align,
    decode,
    ffmpeg,
    gain,
    pan,
    read_stereo,
    sample,
)
from timeline import CUES, FPS, FRAMES

CACHE = Path(__file__).resolve().parents[1] / "cache"
READINGS = CACHE.parent / "audio" / "lines"
OUTPUT = CACHE / "mix-cut"


def dialogue():
    """Remove only the outer silence and preserve the space between words."""
    stems = {role: np.zeros((LENGTH, 2)) for role in ("mom", "boy")}
    for i, (a, b, role, words) in enumerate(CUES):
        data = decode(READINGS / f"{i + 1:02d}.wav")
        voiced = activity(data)
        # Keep enough of the attack to preserve unvoiced Mandarin consonants.
        start = max(0, (voiced[0] - 5) * BLOCK)
        stop = min(len(data), (voiced[-1] + 8) * BLOCK)
        clip = data[start:stop].copy()
        room = sample(b) - sample(a)
        # Only compress phrases that would otherwise run into the next cue.
        # atempo preserves pitch. The shared editor levels voiced syllables
        # and tapers both ends, leaving the final admission several dB lower.
        scale = 1.0
        if len(clip) + sample(0.025) > 1.24 * room:
            scale = (len(clip) + sample(0.04)) / room
            clip = ffmpeg(clip, f"atempo={scale:.7f}")
        line, rate = align(clip, room, LEVELS_DB[i])
        offset = min(sample(0.043), (room - len(line)) // 4)
        first = sample(a) + offset
        last = first + len(line)
        assert sample(a) <= first < last <= sample(b)
        stems[role][first:last] = line * pan(-0.085 if role == "mom" else 0.085)
        print(
            f"{i + 1:02d}  {first / SR:6.3f} – {last / SR:6.3f} s   ×{rate * scale:.3f}   {words}"
        )
    return stems


def lips(dry):
    """12 fps amplitude envelopes, normalized separately for each sentence."""
    frames = dry.mean(axis=1).reshape(FRAMES, SR // FPS)
    rms = np.sqrt(np.average(frames**2, axis=1, weights=np.hanning(frames.shape[1])))
    times = np.arange(FRAMES) / FPS
    out = np.zeros(FRAMES)
    for a, b, role, words in CUES:
        select = (a <= times) & (times < b)
        energy = rms[select]
        ceiling = np.percentile(energy, 95)
        if ceiling < 0.005:
            raise ValueError(f"有效音量不足，无法提取口型　{words}")
        local = np.clip(energy / ceiling - 0.042, 0, 1) ** 0.72
        # Keep brief closures legible without snapping between extremes.
        jaw = np.convolve(local, [0.105, 0.815, 0.08], mode="same")
        strength = 0.69 if role == "mom" and a > 30 else 0.91
        out[select] = np.where(jaw < 0.055, 0, jaw * strength)
    return out.round(4).tolist()


def voice(stem, role):
    """Keep the source timing while easing loud attacks and lifting quiet words."""
    mono = stem.mean(axis=1)
    if role == "boy":
        # Tuck the sudden first word down, then bring the question back up.
        a, b = CUES[0][:2]
        line = mono[sample(a) : sample(b)]
        line *= gain(np.interp(np.arange(len(line)) / SR, [0.84, 1.33], [-2.5, 0.4]))
    # Gentle low-mid cut on the close boy voice, presence on the mother's aside.
    eq = (
        "equalizer=f=270:t=h:w=155:g=-2.7"
        if role == "boy"
        else "equalizer=f=2750:t=q:w=1.2:g=0.9"
    )
    cleaned = ffmpeg(
        mono,
        eq
        + ",acompressor=threshold=0.092:ratio=2.2:attack=5:release=85:knee=2"
        + ",volume=7.6dB,aresample=96000"
        + ",alimiter=limit=0.71:attack=4:release=65:level=false:latency=true"
        + f",aresample={SR}",
    )
    if len(cleaned) != LENGTH:
        raise ValueError("处理后声轨长度有误")
    if role == "mom":
        # Lift the onset of “其实” just above the other whispered lines.
        a, b = CUES[10][:2]
        cleaned[sample(a) : sample(b)] *= gain(0.45)
    return cleaned[:, None] * pan(-0.085 if role == "mom" else 0.085)


def ambience():
    bed = read_stereo("bed.wav")
    times = np.arange(LENGTH) / SR
    envelope = np.ones(LENGTH)
    for a, b, who, _ in CUES:
        duck = gain(-2.5 if who == "mom" and a > 30 else -1.5)
        level = np.interp(times, [a - 0.20, a, b, b + 0.34], [1, duck, duck, 1])
        envelope = np.minimum(envelope, level)
    # Let the park come forward between the last sentence and the title.
    tail = np.interp(times, [39.25, 39.85, 43.25, 44.35], [0, 3, 3, 0])
    return bed * (envelope * gain(3.2 + tail))[:, None] + effects(bed)


def main():
    stems = dialogue()
    # Use the aligned takes before compression. Accents must never drive a jaw.
    mouth = lips(stems["mom"] + stems["boy"])
    stems = {role: voice(stem, role) for role, stem in stems.items()}
    mom_mix = stems["mom"] + ambience()
    mix = mom_mix + stems["boy"]
    OUTPUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
        stage = Path(temp)
        for name, samples in (
            ("mom-reading", stems["mom"]),
            ("boy-dialogue", stems["boy"]),
            ("mix", mix),
            ("mom-mix", mom_mix),
        ):
            peak = np.max(abs(samples))
            assert samples.shape == (LENGTH, 2) and 0 < peak < 1
            with wave.open(str(stage / (name + ".wav")), "wb") as dst:
                dst.setparams((2, 2, SR, LENGTH, "NONE", ""))
                dst.writeframes(np.rint(samples * 32767).astype("<i2").tobytes())
            print(f"{name} peak {20 * np.log10(peak):.2f} dBFS")
        (stage / "mouth.json").write_text(json.dumps(mouth) + "\n")
        (stage / "mom-mouth.json").write_text(
            json.dumps(
                [
                    v
                    if any(a <= i / FPS < b and role == "mom" for a, b, role, _ in CUES)
                    else 0.0
                    for i, v in enumerate(mouth)
                ]
            )
            + "\n"
        )
        for item in stage.iterdir():
            item.replace(OUTPUT / item.name)


if __name__ == "__main__":
    main()
