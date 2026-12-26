"""Mix Sound recordings for episode 1. Python 3.12 with NumPy. No music."""
import argparse
import random
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
RAW = BASE / 'raw'
SR = 48000
LENGTH = 45
FRAMES = LENGTH * SR


def sample(t):
    return round(t * SR)


def gain(db):
    return 10 ** (db / 20)


def read(name):
    with wave.open(str(RAW / (name + '.wav')), 'rb') as wav:
        assert wav.getsampwidth() == 2 and wav.getframerate() == SR
        a = np.frombuffer(wav.readframes(wav.getnframes()), '<i2')
        a = a.reshape(-1, wav.getnchannels()).astype('float64') / 32768
        return np.broadcast_to(a, (len(a), 2)).copy()


def write(name, values):
    path = name if isinstance(name, Path) else BASE / (name + ".wav")
    path.parent.mkdir(parents=True, exist_ok=True)
    assert values.shape == (FRAMES, 2)
    peak = abs(values).max()
    assert 0 < peak < 1, (path, peak)
    tmp = path.with_suffix('.part')
    with wave.open(str(tmp), 'wb') as wav:
        wav.setparams((2, 2, SR, len(values), 'NONE', ''))
        wav.writeframes(np.round(values * 32767).astype('<i2').tobytes())
    tmp.replace(path)
    print(f'{path} peak {20*np.log10(peak):.1f} dBFS, RMS {10*np.log10(np.mean(values**2)):.1f} dBFS')


def pan(amount):
    return np.sqrt([[1 - amount, 1 + amount]])


def fade(clip, attack, release):
    start, end = sample(attack), sample(release)
    clip[:start] *= np.linspace(0, 1, start)[:, None]
    clip[-end:] *= np.linspace(1, 0, end)[:, None]
    return clip


def envelope(points):
    x, y = zip(*points)
    return gain(np.interp(np.arange(FRAMES) / SR, x, y))[:, None]


def place(dest, clip, t):
    start = sample(t)
    i, j = max(start, 0), min(start + len(clip), len(dest))
    dest[i:j] += clip[i-start:j-start]


BOOTS = [.705, 1.368, 1.97, 2.612, 3.26, 3.9, 4.58]
TRAINERS = [6.29, 6.78, 7.3, 7.845, 8.38, 8.93, 9.47, 10.54]


def footsteps(src, attacks, rate, stop, side, rng):
    # Separate the footfalls so that each character slows and stops independently.
    result = np.zeros((FRAMES, 2))
    last = -1
    for n in reversed(range(1 + int(rate * stop))):
        which = rng.choice([i for i in range(len(attacks)) if i != last])
        last = which
        at = attacks[which]
        clip = src[sample(at - .05):sample(at + .35)].mean(axis=1)
        speed = rng.uniform(.965, 1.025)
        clip = np.interp(np.arange(0, len(clip), speed), np.arange(len(clip)), clip)
        clip = fade(clip[:, None], .025, .08)
        # Match transients in 100 ms windows while retaining natural variation.
        rms = np.mean(clip[sample(.05):sample(.15)]**2)**.5
        target = -33.5 if side < 0 else -36.5
        db = target + rng.uniform(-2.5, 1.5) + (0.7 if n % 2 else 0)
        clip *= min(gain(db) / rms, gain(-17)/abs(clip).max())
        t = stop - n/rate + rng.uniform(-.011, .011)
        place(result, clip * pan(side + (-1)**n * .07), t - .05/speed)
    return result


def winter_tail(source):
    # Reuse the same stereo park take. Crossfade before its final two ticks,
    # so the stillness around the fifth finger gives way to distant birds.
    join = sample(40.20)
    overlap = sample(.80)
    start = sample(34.54)
    out = np.empty((FRAMES, 2))
    out[:join] = source[:join]
    out[join:] = source[start:start + FRAMES - join]
    angle = np.linspace(0, np.pi / 2, overlap)[:, None]
    region = slice(join, join + overlap)
    out[region] = source[region] * np.cos(angle) + out[region] * np.sin(angle)
    return out


def park():
    rng = random.Random(284)
    source = read('walk')
    boot = footsteps(source, BOOTS, 1.55, 40.1, -.25, rng)
    shoe = footsteps(source, TRAINERS, 1.78, 39.3, .25, rng)
    footsteps_db = envelope([(0, 2), (1.6, 1), (2.2, -2), (4.2, -2), (4.45, -9),
                             (5.7, -9), (6, -2), (25, -3), (29.8, -2), (30.4, .5),
                             (31.8, .5), (32.15, -3), (39, -3), (39.4, 2)])
    air_db = envelope([(0, 29), (1.7, 28), (2.2, 25), (4.15, 25), (4.45, 18),
                       (5.7, 18), (6, 26), (16, 25), (20, 23), (28, 24),
                       (29.7, 26), (30.1, 24), (30.55, 24), (31, 26),
                       (32.05, 24), (39.15, 24), (39.58, 25), (40.08, 23),
                       (42.25, 23), (42.90, 27.5), (43.08, 28), (45, 28)])
    air = winter_tail(read('winter')) * air_db
    return fade(air + (boot + shoe) * footsteps_db, .11, 1.05)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bed', action='store_true', help='Only make the park ambience and steps.')
    parser.add_argument('--out', type=Path, default=BASE / 'bed.wav',
                        help='Stereo WAV output path. Defaults to the episode ambience.')
    args = parser.parse_args()
    ambience = park()
    write(args.out, ambience)
