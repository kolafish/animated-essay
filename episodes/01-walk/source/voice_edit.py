"""小孩哥 B 的本地试音工具。定稿重建直接用逐句成品，不运行本脚本。

从第一集目录运行，输入为已对齐、未调童声的 48 kHz 双声道 B 干声。
    python source/voice_edit.py INPUT.wav
    python source/voice_edit.py TUNED.wav --deess-only --name deessed.wav

验证环境依赖 numpy==2.5.5 scipy==1.18.1 soundfile==0.14.0
pyloudnorm==0.2.0 praat-parselmouth==0.4.7。
新对白先按秒改 DURATION、SPANS、DEESS 和声像 PAN。输出只在 cache/ 新建。
旧试音的 Praat 无声段合成未固定种子。重新调制可复现参数和时序，
逐样本复核 v4 的压齿结果须从当时已调童声的 24 位干声开始。
"""

import argparse
from io import BytesIO
from pathlib import Path

import numpy as np
import parselmouth as pm
import pyloudnorm as pyln
import soundfile as sf
from parselmouth.praat import call
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import correlate, istft, sosfilt, stft

SR = 48000
DURATION = 38.375
PAN = 0.085
GAINS = np.sqrt([1 - PAN, 1 + PAN])
SPANS = (  # 第 1、4–10 句的处理窗口，含气口，按成片秒数计。
    (0.8, 2.45),
    (10.10, 11.015),
    (11.015, 13.308),
    (13.308, 15.78),
    (15.78, 17.751),
    (17.751, 20.35),
    (20.48, 22.414),
    (22.414, 24.42),
)
DEESS = (0.65, 24.6)


def load(path):
    data, rate = sf.read(path, always_2d=True)
    if rate != SR or data.shape != (round(DURATION * SR), 2):
        raise ValueError(f"需要 {DURATION} 秒、{SR} Hz 双声道干声")
    if not np.isfinite(data).all() or np.max(abs(data)) < 1e-5:
        raise ValueError("干声为空或有无效采样")
    return data


def low_shelf(x):
    """230 Hz 低架均衡 −4 dB。"""
    a = 10 ** (-4 / 40)
    w = 2 * np.pi * 230 / SR
    v = 2 * np.sqrt(a) * (np.sin(w) / 2 * np.sqrt(2))
    u, q, r = np.cos(w), a + 1, a - 1
    k = np.array(
        [
            a * (q - r * u + v),
            2 * a * (r - q * u),
            a * (q - r * u - v),
            q + r * u + v,
            -2 * (r + q * u),
            q + r * u - v,
        ]
    )
    return sosfilt([k / k[3]], x)


def envelope(x):
    block = SR // 1000
    frames = x[: len(x) // block * block].reshape(-1, block)
    return np.sqrt(np.mean(frames**2, axis=1))


def tune_line(x, meter):
    pad = SR // 5
    sound = pm.Sound(np.pad(x, pad), sampling_frequency=SR)
    pitch = sound.to_pitch(0.005, pitch_floor=105, pitch_ceiling=540)
    median = call(pitch, "Get quantile", 0, 0, 0.5, "Hertz")
    if not np.isfinite(median):
        raise ValueError("处理窗口缺少可测基频，请检查 SPANS")
    target = 2 ** (3 / 12) * median * (215 / median) ** 0.11
    # 以 215 Hz 为参考升 3 半音，保留 89% 的起伏，保持时长。
    y = call([sound, pitch], "Change gender", 1.092, target, 0.89, 1.0).values[0]
    y = np.pad(y, (0, max(0, len(x) + 2 * pad - len(y))))
    y = low_shelf(y[pad : pad + len(x)])
    a = envelope(x)
    lag = int(np.argmax(correlate(envelope(y), a))) - len(a) + 1
    if 2 < abs(lag) < 32:
        y = np.roll(y, -(SR // 1000) * lag)
    active = np.flatnonzero(abs(x) > 1e-5)
    start, end = active[0], active[-1]
    points = [
        0,
        max(1, start - 660),
        max(2, start - 60),
        min(end + 60, len(x) - 3),
        min(end + 660, len(x) - 2),
        len(x) - 1,
    ]
    y *= np.interp(np.arange(len(x)), points, [0, 0, 1, 1, 0, 0])
    loud = meter.integrated_loudness
    return y * 10 ** ((loud(x) - loud(y)) / 20)


def tune(stereo):
    pm.praat.run("random_initializeWithSeedUnsafelyButPredictably (36)")
    meter = pyln.Meter(SR)
    mono = (stereo @ GAINS) / 2
    out = np.zeros_like(mono)
    previous = 0
    for start, end in SPANS:
        a, b = round(start * SR), round(end * SR)
        if not previous <= a < b <= len(out) or np.any(abs(mono[previous:a]) > 1e-5):
            raise ValueError("请检查 SPANS 的顺序、边界和未覆盖的对白")
        out[a:b] = tune_line(mono[a:b], meter)
        previous = b
    if np.any(abs(mono[previous:]) > 1e-5):
        raise ValueError("最后一个窗口后还有对白，请检查 SPANS")
    # 在内存中复现压齿前的 24 位中间文件。
    stereo = out[:, None] * GAINS
    if not np.isfinite(stereo).all() or np.max(abs(stereo)) >= 1:
        raise ValueError("调制后有无效采样或削波，请检查输入电平")
    with BytesIO() as buf:
        sf.write(buf, stereo, SR, format="WAV", subtype="PCM_24")
        buf.seek(0)
        return load(buf)


def deess(stereo):
    """只在齿音强且相对突出时衰减 6.5–8 kHz，最多 1.5 dB。"""
    window = slice(round(DEESS[0] * SR), round(DEESS[1] * SR))
    mono = (stereo[window] @ GAINS) / 2
    opts = {"fs": SR, "nperseg": 1536, "noverlap": 1296}
    f, _, z = stft(mono, **opts)

    def db(low, high):
        power = abs(z[(f >= low) & (f < high)]) ** 2
        return 10 * np.log10(1e-12 + np.sum(power, axis=0) * 4 / 3)

    upper, lower = db(6500, 8000), db(150, 5200)
    s = np.clip((upper + 41) / 9, 0, 1) * np.clip((upper - lower + 17) / 10, 0, 1)
    curve = gaussian_filter1d(maximum_filter1d(s, size=3), 1.45)
    weight = np.interp(f, [0, 5750, 6500, 8000, 8750, SR / 2], [0, 0, 1, 1, 0, 0])
    gain = 10 ** (-1.5 * weight[:, None] * curve[None, :] / 20)
    _, delta = istft(z * (gain - 1), **opts)
    out = stereo.copy()
    out[window] += delta[: len(mono), None] * GAINS
    return np.rint(out * 2**23) / 2**23


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("input", type=Path, help="已对齐的 B 干声 WAV")
    parser.add_argument(
        "--deess-only", action="store_true", help="输入已调童声，只压齿"
    )
    parser.add_argument(
        "--name", default="boy-B-preview.wav", help="cache 下的新 WAV 文件名"
    )
    args = parser.parse_args()
    cache = Path(__file__).resolve().parents[1] / "cache"
    if (
        cache.is_symlink()
        or Path(args.name).name != args.name
        or not args.name.endswith(".wav")
    ):
        parser.error("只能写入本集 cache 目录下的新 .wav 文件")
    target = cache / args.name
    if target.exists():
        parser.error(f"文件已存在，请用 --name 另取文件名 {target}")
    data = load(args.input)
    out = deess(data if args.deess_only else tune(data))
    if not np.isfinite(out).all() or np.max(abs(out)) >= 1:
        parser.error("输出有无效采样或削波，请检查输入电平")
    cache.mkdir(exist_ok=True)
    with target.open("xb+") as dest:
        sf.write(dest, out, SR, format="WAV", subtype="PCM_24")
    print(target)


if __name__ == "__main__":
    main()
