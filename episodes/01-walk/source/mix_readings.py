"""Assemble the locked 24 fps soundtrack from the 13 approved stereo lines.

No voice generation, normalization or lip generation. Only the separate,
45-second Blender guide needs time stretching. Never feed it back into the cut.
"""

import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from foley import effects
from import_lines import LENGTH, SR, gain, read_stereo, sample
from timeline import CUES
from timing import OUTPUT_FPS, OUTPUT_FRAMES, SAMPLE_RATE, to_output

EP = Path(__file__).resolve().parents[1]
AUDIO = EP / "audio"
OUTPUT = EP / "cache/mix-cut"
DELIVERY = OUTPUT_FRAMES * SR // OUTPUT_FPS
assert SR == SAMPLE_RATE

# Actual recording windows on the OUTPUT clock, including breath and release.
# The 12 fps animation cues and the on-screen captions have their own holds.
WINDOWS = (
    (0.800, 2.450),
    (5.125, 7.260),
    (7.429, 9.340),
    (10.100, 11.015),
    (11.015, 13.308),
    (13.308, 15.780),
    (15.780, 17.751),
    (17.751, 20.350),
    (20.480, 22.414),
    (22.414, 24.420),
    (26.260, 27.300),
    (27.590, 29.260),
    (29.490, 32.380),
)
PCM24 = frozenset(("mom-reading", "boy-dialogue", "mom-mix", "mix"))


def read24(path, count):
    """Read signed little-endian PCM24 without rounding to 16 bits."""
    with wave.open(str(path)) as wav:
        if wav.getparams()[:4] != (2, 3, SR, count):
            raise ValueError(f"{path.name} 需要 48 kHz 双声道 24 位，共 {count} 帧")
        raw = wav.readframes(count)
    if len(raw) != count * 6:
        raise ValueError(f"{path.name} 数据截断")
    # Left-align in a 32-bit signed container.
    data = np.zeros((count * 2, 4), dtype=np.uint8)
    data[:, 1:] = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    return data.view("<i4").reshape(-1, 2) / 2**31


def dialogue():
    stems = {who: np.zeros((DELIVERY, 2)) for who in ("mom", "boy")}
    last = 0
    for n, (cue, window) in enumerate(zip(CUES, WINDOWS, strict=True), 1):
        a, b, who, words = cue
        first, stop = map(sample, window)
        if not last <= first < stop <= DELIVERY or not (
            window[0] < to_output(b) and to_output(a) < window[1]
        ):
            raise ValueError(f"请核对第 {n} 句的录音和字幕时段")
        line = read24(AUDIO / "lines" / f"{n:02}.wav", stop - first)
        if np.max(np.abs(line)) < 0.001:
            raise ValueError(f"第 {n} 句为空")
        stems[who][first:stop] = line
        last = stop
        print(f"{n:02}  {first / SR:.3f} – {stop / SR:.3f}  {words}")
    return stems


def park_tracks():
    """Front pair = approved park incl. FX. Rear pair = isolated QC reference."""
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            AUDIO / "park-fx.flac",
            "-map",
            "0:a:0",
            "-f",
            "s16le",
            "-",
        ]
    )
    if len(raw) != DELIVERY * 4 * 2:
        raise ValueError("定稿环境与校验轨的声道数或时长有误")
    data = np.frombuffer(raw, "<i2").reshape(-1, 4) / 32768
    return data[:, :2], data[:, 2:]


def final_tracks(stems):
    park, fx = park_tracks()
    mom_mix = park + stems["mom"]
    return {
        "mom-reading": stems["mom"],
        "boy-dialogue": stems["boy"],
        "park": park,
        "fx-only": fx,
        "mom-mix": mom_mix,
        "mix": mom_mix + stems["boy"],
    }


def guide_tracks(stems):
    """Conform dialogue back to the 12 fps animator's guide only.

    Use the original park recording on this clock. Pad before atempo so a
    quiet onset or release cannot be truncated by the overlap/add window.
    """
    bed = read_stereo("bed.wav")
    times = np.arange(LENGTH) / SR
    envelope = np.ones(LENGTH)
    for a, b, who, _ in CUES:
        duck = gain(-2.5 if who == "mom" and a > 30 else -1.5)
        level = np.interp(times, [a - 0.20, a, b, b + 0.34], [1, duck, duck, 1])
        envelope = np.minimum(envelope, level)
    tail = np.interp(times, [39.25, 39.85, 43.25, 44.35], [0, 3, 3, 0])
    park = bed * (envelope * gain(3.2 + tail))[:, None] + effects(bed)
    guide = {who: np.zeros_like(park) for who in stems}
    for (a, b, who, _), (start, end) in zip(CUES, WINDOWS, strict=True):
        lo, hi = sample(a), sample(b)
        line = stems[who][sample(start) : sample(end)]
        count = hi - lo
        rate = len(line) / count
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-f",
                "f32le",
                "-ar",
                str(SR),
                "-ac",
                "2",
                "-i",
                "-",
                "-af",
                f"apad=pad_dur=0.15,atempo={rate:.9f},apad=whole_len={count}",
                "-f",
                "f32le",
                "-",
            ],
            input=line.astype("<f4").tobytes(),
        )
        take = np.frombuffer(raw, "<f4").reshape(-1, 2)[:count].copy()
        fade = np.linspace(0, 1, sample(0.005))[:, None]
        take[: len(fade)] *= fade
        take[-len(fade) :] *= fade[::-1]
        guide[who][lo:hi] = take
    mom = park + guide["mom"]
    return {"source-mom-mix": mom, "source-mix": mom + guide["boy"]}


def write_track(folder, name, samples):
    width = 3 if name in PCM24 else 2
    count = LENGTH if name.startswith("source-") else DELIVERY
    scale = 2 ** (width * 8 - 1)
    peak = np.max(np.abs(samples))
    if samples.shape != (count, 2) or not 0 < peak <= 1 - 1 / scale:
        raise ValueError(f"{name} 音轨长度或峰值异常")
    pcm = np.rint(samples * scale).astype("<i4")
    packed = pcm.view(np.uint8).reshape(-1, 4)[:, :width].tobytes()
    with wave.open(str(folder / (name + ".wav")), "wb") as dst:
        dst.setparams((2, width, SR, count, "NONE", ""))
        dst.writeframes(packed)
    print(f"{name} {count / SR:.3f} s peak {20 * np.log10(peak):.2f} dBFS")


def main():
    stems = dialogue()
    tracks = {**final_tracks(stems), **guide_tracks(stems)}
    OUTPUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
        stage = Path(temp)
        for name, samples in tracks.items():
            write_track(stage, name, samples)
        for item in stage.iterdir():
            item.replace(OUTPUT / item.name)


if __name__ == "__main__":
    main()
