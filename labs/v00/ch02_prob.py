"""0.2 CPU Lab：交叉熵、KL、困惑度与温度/top-p 采样。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.foundations.prob import cross_entropy, entropy, kl_divergence, perplexity, temperature_sample
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
V = 20


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    # 尖峰 p：前 3 个 token 占大部分；平坦 q：近似均匀
    p = softmax(np.array([1.8, 1.4, 1.1] + [-0.4] * (V - 3)))
    q = softmax(np.random.default_rng(1).normal(0, 0.05, size=V))

    # 手算 3 维小例
    p3 = np.array([0.5, 0.5, 0.0]); q3 = np.array([1 / 3, 1 / 3, 1 / 3])
    kl3 = kl_divergence(p3, q3)
    ce3 = cross_entropy(p3, q3)
    H3 = entropy(p3)

    h_p, h_q = entropy(p), entropy(q)
    ce_pq = cross_entropy(p, q)
    kl_pq = kl_divergence(p, q)
    kl_qp = kl_divergence(q, p)

    # 长度 64 的合成索引序列：从 p 采样作为“真实数据”；模型 q 算 PPL
    targets = rng.choice(V, size=64, p=p)
    probs_q = np.tile(q, (64, 1))
    ppl = perplexity(probs_q, targets)
    ppl_from_ce = float(np.exp(ce_pq))

    # 温度扫描：以 p 的 logits 为模型 logits，T=1 时采样分布恰为 p，KL 应最低
    logits = np.log(p + 1e-12)
    rows = []
    for T in (0.5, 1.0, 1.5):
        for top_p in (0.9, 1.0):
            samples = np.array([temperature_sample(logits, T, top_p, rng) for _ in range(1000)])
            counts = np.bincount(samples, minlength=V) / 1000.0
            emp_kl = kl_divergence(p, counts + 1e-4)
            used = int(np.sum(counts > 0))
            rows.append({"T": T, "top_p": top_p, "empirical_kl": round(float(emp_kl), 5),
                         "n_used_tokens": used, "argmax_freq": round(float(counts[int(np.argmax(p))]), 4)})
    # 熵-温度曲线
    ts = np.linspace(0.3, 2.0, 18)
    ent_curve = [entropy(softmax(logits / t)) for t in ts]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(ts, ent_curve, marker="o", ms=3)
    axes[0].axhline(h_p, color="gray", ls="--", label=f"H(p)={h_p:.2f}")
    axes[0].set_xlabel("temperature T"); axes[0].set_ylabel("entropy of softmax(log p / T)")
    axes[0].set_title("entropy vs temperature (V=20)"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    labels = [f"T={r['T']}\ntop_p={r['top_p']}" for r in rows]
    axes[1].bar(range(len(rows)), [r["empirical_kl"] for r in rows], color="#5b8ff9")
    axes[1].set_xticks(range(len(rows))); axes[1].set_xticklabels(labels, fontsize=7)
    axes[1].set_ylabel("empirical KL(p || counts) after 1000 draws")
    axes[1].set_title("sampling: empirical KL by temperature / top-p"); axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v00_ch02_prob.svg"); plt.close(fig)

    t1 = [r for r in rows if r["T"] == 1.0 and r["top_p"] == 1.0][0]
    t05 = [r for r in rows if r["T"] == 0.5 and r["top_p"] == 1.0][0]
    t15 = [r for r in rows if r["T"] == 1.5 and r["top_p"] == 1.0][0]
    t15_09 = [r for r in rows if r["T"] == 1.5 and r["top_p"] == 0.9][0]
    assertions = [
        {"name": "ce_kl_identity_and_nonneg", "expected": "H(p,q)=H(p)+KL(p||q), KL>=0, KL asymmetric",
         "actual": f"ce={ce_pq:.6f}, H+KL={h_p + kl_pq:.6f}, kl_pq={kl_pq:.4f}, kl_qp={kl_qp:.4f}",
         "passed": bool(abs(ce_pq - h_p - kl_pq) < 1e-9 and kl_pq >= 0 and kl_qp >= 0 and abs(kl_pq - kl_qp) > 1e-3)},
        {"name": "hand_example_3d", "expected": "H=ln2≈0.6931, CE=ln3≈1.0986, KL=ln1.5≈0.4055",
         "actual": f"H={H3:.4f}, CE={ce3:.4f}, KL={kl3:.4f}",
         "passed": bool(abs(H3 - np.log(2)) < 1e-6 and abs(ce3 - np.log(3)) < 1e-6 and abs(kl3 - np.log(1.5)) < 1e-4)},
        {"name": "perplexity_equals_exp_ce", "expected": "PPL=exp(CE)≈exp(2.3)≈9.97 on synthetic; sample PPL finite",
         "actual": f"exp(ce_pq)={ppl_from_ce:.3f}, sample_ppl={ppl:.3f}",
         "passed": bool(abs(ppl_from_ce - np.exp(ce_pq)) < 1e-9 and 1 < ppl < V)},
        {"name": "sampling_temp_top_p", "expected": "KL lowest at T=1; T=1.5 top_p=0.9 uses fewer tokens than top_p=1.0",
         "actual": f"kl T.5={t05['empirical_kl']:.4f}, T1={t1['empirical_kl']:.4f}, T1.5={t15['empirical_kl']:.4f}; used@1.5 {t15_09['n_used_tokens']} vs {t15['n_used_tokens']}",
         "passed": bool(t1["empirical_kl"] < t05["empirical_kl"] and t1["empirical_kl"] < t15["empirical_kl"]
                        and t15_09["n_used_tokens"] < t15["n_used_tokens"])},
    ]
    data = {
        "chapter": "0.2", "lab": "prob_info_sampling", "seed": SEED, "V": V,
        "config": {"V": V, "seq_len": 64, "T_grid": [0.5, 1.0, 1.5], "top_p_grid": [0.9, 1.0], "n_samples": 1000},
        "metrics": {"entropy_p": h_p, "entropy_q": h_q, "ce_pq": ce_pq, "kl_pq": kl_pq, "kl_qp": kl_qp,
                    "perplexity": float(np.exp(ce_pq)), "sample_perplexity_q": ppl,
                    "hand_3d": {"entropy": H3, "cross_entropy": ce3, "kl": kl3},
                    "samples": targets.tolist(), "empirical_kl_by_temp": rows, "entropy_curve": ent_curve},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v00_ch02_prob.svg"],
    }
    write_json(ROOT / "outputs/v00/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print({k: round(v, 4) for k, v in data["metrics"].items() if isinstance(v, float)})
    print(rows)
    return data


if __name__ == "__main__":
    main()