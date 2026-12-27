"""Local assembly of 13 already-recorded lines and the park sound bed.

Run .venv/bin/python episodes/01-walk/source/mix_readings.py from the root.
Inputs are numbered 01.wav through 13.wav in audio/lines, in CUES order.
Writes only to cache/mix-cut. No speech generation, model loading or network I/O.
"""

import json
import subprocess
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
from timeline import CUES, FPS, FRAMES, SECONDS
from timing import (
    BASE,
    BLOCKS,
    OUTPUT_FPS,
    OUTPUT_FRAMES,
    SAMPLE_RATE,
    TITLE_HOLD,
    to_output,
)
from voice_edit import EMPHASIS, envelope, last_line, reply

CACHE = Path(__file__).resolve().parents[1] / "cache"
READINGS = CACHE.parent / "audio" / "lines"
OUTPUT = CACHE / "mix-cut"
DELIVERY = OUTPUT_FRAMES * SR // OUTPUT_FPS
LEAD = sample(0.043)
assert SR == SAMPLE_RATE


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
        offset = min(LEAD, (room - len(line)) // 4)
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
    else:
        # Apply after extracting the mouth curve so the acting is unchanged.
        a, b = CUES[-1][:2]
        span = slice(sample(a) + LEAD, sample(b))
        mono[span] = last_line(mono[span])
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
    return bed * (envelope * gain(3.2 + tail))[:, None], effects(bed)


def stretch(data, rate):
    """Pitch-preserving tempo change with deterministic sample count."""
    channels = str(data.shape[1])
    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ac",
            channels,
            "-ar",
            str(SR),
            "-i",
            "pipe:0",
            "-af",
            f"atempo={rate:.9f}",
            "-f",
            "f32le",
            "pipe:1",
        ],
        input=data.astype("<f4").tobytes(),
    )
    count = round(len(data) / rate)
    audio = np.frombuffer(buf, "<f4").reshape(-1, data.shape[1])
    return np.pad(audio[:count], ((0, max(count - len(audio), 0)), (0, 0)))


def park_tracks(park, fx):
    """Crossfade ambience at the cuts, keeping an isolated foley check track.

    FFmpeg's atempo picks alignment from the loudest channel in each sample.
    The extra reference pair stays far below one PCM step to preserve the
    stereo edit. Processing all four together keeps even the shortest attacks
    in phase. A separate atempo pass would pick different overlap points.
    """
    attenuation = 2.0**-20
    reference = fx * attenuation
    reference[(park == 0).all(axis=1)] = 0
    pad, margin = sample(0.17), sample(0.055)
    padded = np.pad(np.column_stack((park, reference)), ((pad, pad), (0, 0)))
    ramp = np.sin(np.linspace(0, np.pi / 2, 2 * margin))[:, None] ** 2
    out = np.zeros((DELIVERY, 4))
    for a, b, _, _ in BLOCKS:
        start, end = to_output(a), to_output(b)
        rate = (b - a) / (end - start)
        first, last = sample(start), sample(end)
        extra = round(margin * rate)
        window = padded[sample(a) + pad - extra : sample(b) + pad + extra]
        count = last - first + 2 * margin
        piece = stretch(window, rate).astype(float)
        piece = np.pad(piece[:count], ((0, max(count - len(piece), 0)), (0, 0)))
        if a > 0:
            piece[: 2 * margin] *= ramp
        if b < SECONDS:
            piece[-2 * margin :] *= ramp[::-1]
        left, right = max(0, first - margin), min(DELIVERY, last + margin)
        out[left:right] += piece[left - first + margin : right - first + margin]
    return out[:, :2], out[:, 2:] / attenuation


def title_tail(bed, park):
    """Carry the winter air across the title hold, with one receding bird."""
    hold = TITLE_HOLD * SR // OUTPUT_FPS
    count = hold + sample(0.78)
    # The original bed already fades out. Bring up a stretch without footsteps.
    start = sample(40.42)
    air = park[start : start + count]
    t = np.arange(count) / SR
    fade = np.sin(np.interp(t, [0, 0.675, 0.901, t[-1]], [0, 1, 1, 0]) * np.pi / 2) ** 2
    bed[-count:] += air * (gain(-1.7) * fade)[:, None]

    # Isolate the 3.28 kHz call in the same recording, without the title chimes.
    source = park[sample(42.155) : sample(42.595)].mean(axis=1)
    window = np.hanning(167)
    band = window * np.cos((2 * np.pi * 3280 / SR) * np.arange(-83, 84))
    call = np.convolve(source, 2 * band / window.sum(), mode="same")
    bird = np.interp(np.arange(0, len(call), 0.95), np.arange(len(call)), call)
    t = np.arange(len(bird)) / SR
    side = np.interp(t, [0, 0.44], [0.06, 0.38])
    fade = np.interp(t, [0, 0.083, 0.164, 0.233, 0.41], [0, 0.99, 1, 0.5, 0])
    start = len(bed) - hold + sample(0.11)
    bed[start : start + len(bird)] += (2.1 * fade * bird)[:, None] * np.sqrt(
        np.column_stack((1 - side, 1 + side))
    )


def source_pcm(x):
    """Round as in the original 16-bit source mix, without an intermediate WAV."""
    return np.rint(x * 32767) / 32768


def final_tracks(stems, park, fx):
    """Conform each character independently, never time-stretching the full mix."""
    source_dialogue = stems["mom"] + (park + fx)
    source_mix = source_pcm(source_dialogue + stems["boy"])
    dry = {who: source_pcm(sound) for who, sound in stems.items()}
    bed, reference = park_tracks(source_mix - dry["boy"] - dry["mom"], fx)
    if TITLE_HOLD:
        title_tail(bed, park)
    final = {who: np.zeros((DELIVERY, 2)) for who in dry}
    emphasis = envelope(LENGTH, EMPHASIS)
    margin = sample(0.056)
    for a, b, factor, part in BLOCKS:
        if part not in ("boy", "mom", "edited"):
            continue
        first, last = sample(to_output(a)), sample(to_output(b))
        span = slice(sample(a), sample(b))
        who = "boy" if part == "edited" else part
        raw = dry[who][span]
        if max(abs(raw[:margin]).max(), abs(raw[-margin:]).max()) >= 0.001:
            raise ValueError(f"对白边界不在静音处，请核对 {a}–{b} 秒")
        if part == "edited":
            cut = reply(raw)
            # Retain the quiet release used when the retimed reply was approved.
            padded = np.pad(cut, ((0, sample(4.5) - len(cut)), (0, 0)))
            piece = np.rint(stretch(padded, factor)[: last - first] * 32768) / 32768
        else:
            if who == "boy":
                raw = raw * emphasis[span]
            piece = stretch(raw, BASE * factor)
        if abs(len(piece) - (last - first)) > 1:
            raise ValueError(f"对白变速后长度错误 {a}–{b} 秒")
        final[who][first : min(last, first + len(piece))] = piece[: last - first]
    mix_mom = bed + final["mom"]
    mix = mix_mom + final["boy"]
    level = min(0.93 / abs(mix).max(), 1.035)
    tracks = {
        "mom-reading": final["mom"],
        "boy-dialogue": final["boy"],
        "park": bed,
        "fx-only": reference,
        "mom-mix": mix_mom,
        "mix": mix,
    }
    attack, release = sample(0.006), sample(0.05)
    for values in tracks.values():
        values[:attack] *= np.linspace(0, 1, attack)[:, None]
        values[-release:] *= np.linspace(1, 0, release)[:, None]
        values *= level
    # The editable Blender scene continues to use its original performance clock.
    tracks.update(
        {"source-mix": source_mix, "source-mom-mix": source_pcm(source_dialogue)}
    )
    return tracks


def main():
    stems = dialogue()
    mouth = lips(stems["mom"] + stems["boy"])
    stems = {role: voice(stem, role) for role, stem in stems.items()}
    tracks = final_tracks(stems, *ambience())
    OUTPUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
        stage = Path(temp)
        for name, samples in tracks.items():
            peak = np.max(abs(samples))
            length = LENGTH if name.startswith("source-") else DELIVERY
            if samples.shape != (length, 2) or not 0 < peak <= 32767 / 32768:
                raise ValueError(f"{name} 音轨长度或峰值异常")
            with wave.open(str(stage / (name + ".wav")), "wb") as dst:
                dst.setparams((2, 2, SR, length, "NONE", ""))
                dst.writeframes(np.rint(samples * 32768).astype("<i2").tobytes())
            print(f"{name} {length / SR:.3f} s peak {20 * np.log10(peak):.2f} dBFS")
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
