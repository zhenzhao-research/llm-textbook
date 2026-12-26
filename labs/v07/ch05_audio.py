"""7.5 CPU Lab：合成波形 log-mel 频谱与合成帧概率矩阵的 CTC 贪心解码。

运行：python -m labs.v07.ch05_audio
输出：outputs/v07/ch05.json，plots/v07_ch05_audio.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.multimodal.audio import collapse_blank_repeats, ctc_greedy_decode, log_mel_spectrogram, mel_filterbank
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
SR, N_FFT, HOP, N_MELS = 8000, 256, 64, 24
BLANK = 0
VOCAB = ["<blank>", "a", "b", "c", "d"]


def synth_wave(seconds: float = 0.5, sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    t = np.arange(int(seconds * sr)) / sr
    wave = 0.6 * np.sin(2 * np.pi * 440 * t) + 0.35 * np.sin(2 * np.pi * 880 * t)
    return wave + 0.05 * rng.standard_normal(len(t))


def main() -> dict:
    t0 = time.perf_counter()
    wave = synth_wave()
    mel = log_mel_spectrogram(wave, sr=SR, n_fft=N_FFT, hop=HOP, n_mels=N_MELS)
    n_frames, n_mels = mel.shape
    total_frames = 1 + (len(wave) - N_FFT) // HOP

    # 每个 mel 带的中心频率，确认 440Hz / 880Hz 落在高能量带
    fb = mel_filterbank(SR, N_FFT, N_MELS)
    freqs = np.linspace(0, SR / 2, N_FFT // 2 + 1)
    centers = (fb * freqs[None, :]).sum(axis=1) / np.maximum(fb.sum(axis=1), 1e-9)
    mean_energy = mel.mean(axis=0)
    top_bands = np.argsort(mean_energy)[-3:][::-1]
    top_centers = [round(float(centers[i]), 1) for i in top_bands]
    has_440 = any(abs(c - 440) < 60 for c in [float(centers[i]) for i in top_bands])
    has_880 = any(abs(c - 880) < 100 for c in [float(centers[i]) for i in top_bands])

    # 合成帧级概率矩阵（logits，非概率也可，argmax 不变）
    rng = np.random.default_rng(SEED)
    argmax_path = [0, 1, 1, 0, 1, 2, 2, 0, 3, 3, 0, 4, 0, 0, 4, 4, 0, 2, 0, 1, 1, 1, 0, 0]
    T = len(argmax_path)
    logits = rng.normal(0, 0.4, size=(T, len(VOCAB)))
    for i, tok in enumerate(argmax_path):
        logits[i, tok] += 6.0
    logits[5, 1] += 0.5  # 轻微噪声不改变 argmax

    decoded = ctc_greedy_decode(logits, blank_id=BLANK)
    expected = [1, 1, 2, 3, 4, 4, 2, 1]
    manual = collapse_blank_repeats(argmax_path, blank_id=BLANK)
    text = "".join(VOCAB[i] for i in decoded)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].imshow(mel.T, origin="lower", aspect="auto", cmap="magma",
                   extent=[0, n_frames, 0, n_mels])
    axes[0].set_xlabel("frame (hop=64 samples = 8 ms)"); axes[0].set_ylabel("mel band")
    axes[0].set_title("log-mel spectrogram (sr=8kHz, n_fft=256, 24 mels)")
    axes[1].step(range(T), argmax_path, where="mid", label="argmax path")
    axes[1].plot(range(T), [0] * T, "k.", ms=2)
    axes[1].set_xlabel("frame"); axes[1].set_ylabel("token id"); axes[1].set_yticks(range(len(VOCAB)))
    axes[1].set_yticklabels(VOCAB, fontsize=8); axes[1].legend(fontsize=8)
    axes[1].set_title(f"CTC path -> '{text}'")
    fig.tight_layout()
    fig.savefig(ROOT / "plots/v07_ch05_audio.svg")
    plt.close(fig)

    assertions = [
        {"name": "mel_shape_and_finite", "expected": f"({total_frames}, {N_MELS}) all finite",
         "actual": f"{mel.shape}, finite={bool(np.isfinite(mel).all())}",
         "passed": bool(mel.shape == (total_frames, N_MELS) and np.isfinite(mel).all())},
        {"name": "tonal_bands_near_440_880", "expected": "top-3 energy mel bands include ~440Hz and ~880Hz",
         "actual": f"top centers {top_centers}", "passed": bool(has_440 and has_880)},
        {"name": "ctc_fold_matches_manual", "expected": "blank removed, adjacent repeats merged after folding",
         "actual": f"decoded={decoded}, expected={expected}",
         "passed": bool(decoded == expected and manual == expected)},
        {"name": "path_longer_than_transcript", "expected": "T=24 > len(label)=8",
         "actual": f"T={T}, label_len={len(decoded)}",
         "passed": bool(T == 24 and len(decoded) == 8)},
    ]
    data = {
        "chapter": "7.5", "lab": "lab_logmel_ctc", "seed": SEED,
        "config": {"sr": SR, "n_fft": N_FFT, "hop": HOP, "n_mels": N_MELS, "duration_sec": 0.5,
                   "blank_id": BLANK, "vocab": VOCAB},
        "metrics": {"wave_samples": int(len(wave)), "feature_dim": [n_frames, n_mels],
                    "frame_hop_ms": 1000.0 * HOP / SR, "window_ms": 1000.0 * N_FFT / SR,
                    "top_mel_centers_hz": top_centers, "mean_energy_top3": [round(float(mean_energy[i]), 3) for i in top_bands],
                    "argmax_path": argmax_path, "decoded_ids": decoded, "decoded_text": text,
                    "collapsed_with_blank": collapse_blank_repeats(argmax_path, blank_id=BLANK),
                    "path_length": T, "transcript_length": len(decoded)},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v07_ch05_audio.svg"],
    }
    write_json(ROOT / "outputs/v07/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("mel", mel.shape, "top centers", top_centers, "decoded", decoded, text)
    return data


if __name__ == "__main__":
    main()
