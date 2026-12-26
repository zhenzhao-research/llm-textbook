"""7.5 语音与全模态：log-mel 频谱特征与 CTC 贪心解码（纯 numpy，无需 torchaudio）。"""

from __future__ import annotations

import math

import numpy as np


def _hz_to_mel(f):
    return 2595.0 * np.log10(1.0 + np.asarray(f, dtype=np.float64) / 700.0)


def _mel_to_hz(m):
    return 700.0 * (10.0 ** (np.asarray(m, dtype=np.float64) / 2595.0) - 1.0)


def mel_filterbank(sr: int, n_fft: int, n_mels: int, fmin: float = 0.0, fmax: float | None = None) -> np.ndarray:
    """三角 mel 滤波器组，形状 (n_mels, n_fft//2+1)。"""
    fmax = sr / 2.0 if fmax is None else fmax
    n_bins = n_fft // 2 + 1
    fft_freqs = np.linspace(0.0, sr / 2.0, n_bins)
    mel_pts = np.linspace(_hz_to_mel(fmin), _hz_to_mel(fmax), n_mels + 2)
    hz_pts = _mel_to_hz(mel_pts)
    fb = np.zeros((n_mels, n_bins), dtype=np.float64)
    for i in range(n_mels):
        left, center, right = hz_pts[i], hz_pts[i + 1], hz_pts[i + 2]
        up = (fft_freqs - left) / max(center - left, 1e-9)
        down = (right - fft_freqs) / max(right - center, 1e-9)
        fb[i] = np.maximum(0.0, np.minimum(up, down))
    return fb


def log_mel_spectrogram(wave: np.ndarray, sr: int = 8000, n_fft: int = 256, hop: int = 64,
                        n_mels: int = 24, eps: float = 1e-6) -> np.ndarray:
    """波形 -> (n_frames, n_mels) 的 log-mel 能量。帧长 n_fft，帧移 hop，Hann 窗，无补零。"""
    x = np.asarray(wave, dtype=np.float64).reshape(-1)
    if len(x) < n_fft:
        raise ValueError("wave 长度需 >= n_fft")
    n_frames = 1 + (len(x) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n_frames)[:, None]
    frames = x[idx] * np.hanning(n_fft)[None, :]
    power = np.abs(np.fft.rfft(frames, n=n_fft, axis=1)) ** 2
    fb = mel_filterbank(sr, n_fft, n_mels)
    mel = power @ fb.T
    return np.log(mel + eps)


def collapse_blank_repeats(seq, blank_id: int = 0) -> list[int]:
    """先折叠连续重复（含 blank），再删除 blank；等价于先删 blank 再折叠非 blank 重复。"""
    collapsed: list[int] = []
    for tok in seq:
        tok = int(tok)
        if collapsed and collapsed[-1] == tok:
            continue
        collapsed.append(tok)
    return [t for t in collapsed if t != blank_id]


def ctc_greedy_decode(logits: np.ndarray, blank_id: int = 0) -> list[int]:
    """logits: (T, V)，逐帧 argmax 后按 CTC 规则折叠。"""
    seq = np.asarray(logits).argmax(axis=-1)
    return collapse_blank_repeats(seq, blank_id=blank_id)