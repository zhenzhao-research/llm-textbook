"""8.7 CPU Lab：校准（ECE/Brier）、语义熵、选择性预测与扰动一致性网格。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.eval.uncertainty import (aurc, brier_score, ece, robustness_grid, selective_curve,
                                      semantic_entropy, semantic_similarity)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 7


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def reliability_bins(conf, correct, n_bins=10):
    edges = np.linspace(0, 1, n_bins + 1)
    rows = []
    for b in range(n_bins):
        mask = (conf >= edges[b]) & ((conf < edges[b + 1]) if b < n_bins - 1 else (conf <= edges[b + 1]))
        if mask.sum() > 0:
            rows.append({"bin": b, "lo": float(edges[b]), "hi": float(edges[b + 1]), "n": int(mask.sum()),
                         "conf": float(conf[mask].mean()), "acc": float(correct[mask].mean())})
    return rows


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)

    # ---------- 1) 校准：合成二分类概率-标签 ----------
    N = 800
    ability = rng.normal(0.0, 1.35, size=N)
    p_true = sigmoid(ability)
    y = (rng.random(N) < p_true).astype(int)
    raw_conf = sigmoid(2.4 * ability)          # 过度自信
    ts_conf = sigmoid(ability)                 # 温度 T=2.4 缩放后的等价置信度
    cal_conf = p_true                          # 理想校准参照（只有合成数据可得）
    d = {
        "raw_overconfident": {"ece": ece(raw_conf, y), "brier": brier_score(raw_conf, y), "acc": float(y.mean()),
                              "mean_conf": float(raw_conf.mean())},
        "temp_scaled_T2.4": {"ece": ece(ts_conf, y), "brier": brier_score(ts_conf, y),
                             "acc": float(y.mean()), "mean_conf": float(ts_conf.mean())},
        "oracle_calibrated": {"ece": ece(cal_conf, y), "brier": brier_score(cal_conf, y),
                              "acc": float(y.mean()), "mean_conf": float(cal_conf.mean())},
    }
    rel_raw = reliability_bins(raw_conf, y)
    rel_ts = reliability_bins(ts_conf, y)

    # ---------- 2) 选择性预测：覆盖-风险 ----------
    cov, risk = selective_curve(raw_conf, y)
    per_curve = {
        "coverage_0.1": float(risk[int(0.1 * N) - 1]),
        "coverage_0.2": float(risk[int(0.2 * N) - 1]),
        "coverage_0.5": float(risk[int(0.5 * N) - 1]),
        "coverage_1.0": float(risk[-1]),
        "aurc": aurc(raw_conf, y),
    }

    # ---------- 3) 语义熵：120 题 × 8 次采样 ----------
    main_variants = ["北京", "北京市", "中国北京"]
    distractors = ["上海", "上海市", "广州", "南京"]
    q_rows = []
    for qi in range(120):
        group = "low" if qi < 60 else "high"
        p_main = 0.9 if group == "low" else 0.45
        answers, is_correct = [], []
        for _ in range(8):
            if rng.random() < p_main:
                a = main_variants[int(rng.integers(0, len(main_variants)))]
                answers.append(a); is_correct.append(True)
            else:
                a = distractors[int(rng.integers(0, len(distractors)))]
                answers.append(a); is_correct.append(False)
        h, info = semantic_entropy(answers, sim_threshold=0.3)
        # 多数簇答案是否属于主簇（正确）：用簇大小最大者；并列取按代表与“北京”的相似度
        best_c = max(range(info["n_clusters"]), key=lambda c: (len(info["clusters"][c]),
                                                               semantic_similarity(info["representatives"][c], "北京")))
        majority_correct = semantic_similarity(info["representatives"][best_c], "北京") >= 0.3
        q_rows.append({"qid": qi, "group": group, "entropy": h, "exact_match_frac": sum(is_correct) / 8,
                       "n_clusters": info["n_clusters"], "majority_correct": bool(majority_correct)})
    low_rows = [r for r in q_rows if r["group"] == "low"]
    high_rows = [r for r in q_rows if r["group"] == "high"]
    sem = {
        "threshold": 0.3, "n_questions": 120, "samples_per_question": 8,
        "low": {"mean_entropy": float(np.mean([r["entropy"] for r in low_rows])),
                "mean_exact_match": float(np.mean([r["exact_match_frac"] for r in low_rows])),
                "majority_error_rate": float(np.mean([not r["majority_correct"] for r in low_rows]))},
        "high": {"mean_entropy": float(np.mean([r["entropy"] for r in high_rows])),
                 "mean_exact_match": float(np.mean([r["exact_match_frac"] for r in high_rows])),
                 "majority_error_rate": float(np.mean([not r["majority_correct"] for r in high_rows]))},
    }
    # 阈值敏感性（固定同一批 sampled answers 需重算：重新按行保存 answers）
    sens = []
    # 为敏感性重采样一次同分布数据，避免存储全部 960 条答案
    rng_s = np.random.default_rng(SEED + 1)
    ans_all = []
    for qi in range(120):
        p_main = 0.9 if qi < 60 else 0.45
        ans = []
        for _ in range(8):
            if rng_s.random() < p_main:
                ans.append(main_variants[int(rng_s.integers(0, len(main_variants)))])
            else:
                ans.append(distractors[int(rng_s.integers(0, len(distractors)))])
        ans_all.append(ans)
    for th in (0.1, 0.2, 0.3, 0.5, 0.7):
        ents_low = [semantic_entropy(a, th)[0] for a in ans_all[:60]]
        ents_high = [semantic_entropy(a, th)[0] for a in ans_all[60:]]
        sens.append({"threshold": th, "low_mean": float(np.mean(ents_low)), "high_mean": float(np.mean(ents_high)),
                     "gap": float(np.mean(ents_high) - np.mean(ents_low))})

    # 熵与错误的关系（全体按熵中位数分半）
    med = float(np.median([r["entropy"] for r in q_rows]))
    lo_ent = [not r["majority_correct"] for r in q_rows if r["entropy"] <= med]
    hi_ent = [not r["majority_correct"] for r in q_rows if r["entropy"] > med]
    sem["error_by_entropy_half"] = {"median_entropy": med, "low_half_error": float(np.mean(lo_ent)),
                                    "high_half_error": float(np.mean(hi_ent)),
                                    "n_low": len(lo_ent), "n_high": len(hi_ent)}

    # ---------- 4) 鲁棒性：答案层面低风险表面扰动 ----------
    base_answers = [
        "这样安排很好，因为可以增加效率。", "这个方案很好，但是通常需要增加预算。",
        "第一步很重要，因为可以降低风险。", "结果不错，所以最后我们决定保留原计划。",
        "这个办法很好，因为能够减少重复工作。", "说明很清楚，所以通常不需要额外解释。",
        "流程可以简化，但是最后仍要复核。", "先做小范围试验很好，因为可以降低失败成本。",
    ] * 5
    robe = robustness_grid(base_answers, ["punctuation", "spacing", "paraphrase", "prefix_noise"])

    # ---------- 图 ----------
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    axes[0].plot([0, 1], [0, 1], "k--", lw=1, label="perfect calibration")
    axes[0].plot([b["conf"] for b in rel_raw], [b["acc"] for b in rel_raw], "o-", label="raw (T=1)")
    axes[0].plot([b["conf"] for b in rel_ts], [b["acc"] for b in rel_ts], "s-", label="temp T=2.4")
    axes[0].set_xlabel("mean confidence"); axes[0].set_ylabel("empirical accuracy")
    axes[0].set_title(f"reliability: ECE {d['raw_overconfident']['ece']:.3f} -> {d['temp_scaled_T2.4']['ece']:.3f}")
    axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    axes[1].plot(cov, risk, lw=1.5)
    axes[1].set_xlabel("coverage"); axes[1].set_ylabel("selective risk (error rate)")
    axes[1].set_title(f"selective prediction, AURC={per_curve['aurc']:.3f}"); axes[1].grid(alpha=0.25)
    axes[2].hist([r["entropy"] for r in low_rows], bins=10, alpha=0.6, label="low-uncertainty group")
    axes[2].hist([r["entropy"] for r in high_rows], bins=10, alpha=0.6, label="high-uncertainty group")
    axes[2].set_xlabel("semantic entropy (nats)"); axes[2].set_title("semantic entropy of sampled answers")
    axes[2].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch07_uncertainty.svg"); plt.close(fig)

    assertions = [
        {"name": "calibration_raw_vs_scaled", "expected": "raw overconfident ECE 比 oracle 高 ≥0.03；温度 T=2.4 缩放后 ECE < raw 的 60%；Brier 同向改善",
         "actual": f"ECE raw={d['raw_overconfident']['ece']:.4f}, ts={d['temp_scaled_T2.4']['ece']:.4f}, oracle={d['oracle_calibrated']['ece']:.4f}; Brier raw={d['raw_overconfident']['brier']:.4f}, ts={d['temp_scaled_T2.4']['brier']:.4f}",
         "passed": bool(d["raw_overconfident"]["ece"] - d["oracle_calibrated"]["ece"] >= 0.03
                        and d["temp_scaled_T2.4"]["ece"] < 0.6 * d["raw_overconfident"]["ece"]
                        and d["temp_scaled_T2.4"]["brier"] < d["raw_overconfident"]["brier"])},
        {"name": "selective_risk_monotone", "expected": "risk(cov=0.2) < risk(cov=1.0)；risk 大致随覆盖上升（AURC < overall risk）",
         "actual": f"risk@0.2={per_curve['coverage_0.2']:.3f}, risk@0.5={per_curve['coverage_0.5']:.3f}, risk@1.0={per_curve['coverage_1.0']:.3f}, AURC={per_curve['aurc']:.3f}",
         "passed": bool(per_curve["coverage_0.2"] < per_curve["coverage_1.0"] and per_curve["aurc"] < per_curve["coverage_1.0"])},
        {"name": "semantic_entropy_separates_uncertainty", "expected": "高不确定组平均语义熵 > 低组 ≥0.3；高组多数簇错误率 > 低组；熵上半分组的错误率 > 下半分组",
         "actual": f"mean entropy low={sem['low']['mean_entropy']:.3f}, high={sem['high']['mean_entropy']:.3f}; majority error low={sem['low']['majority_error_rate']:.3f}, high={sem['high']['majority_error_rate']:.3f}; err by entropy half={sem['error_by_entropy_half']}",
         "passed": bool(sem["high"]["mean_entropy"] - sem["low"]["mean_entropy"] >= 0.3
                        and sem["high"]["majority_error_rate"] > sem["low"]["majority_error_rate"]
                        and sem["error_by_entropy_half"]["high_half_error"] > sem["error_by_entropy_half"]["low_half_error"])},
        {"name": "robustness_grid_direction", "expected": "punctuation/spacing 规范化一致率=1.0；paraphrase 平均相似度 >0.25 且 exact<1；prefix_noise exact≈0",
         "actual": {k: (round(v["exact_match_rate"], 3), round(v["mean_similarity"], 3)) for k, v in robe["perturbations"].items()},
         "passed": bool(robe["perturbations"]["punctuation"]["exact_match_rate"] == 1.0
                        and robe["perturbations"]["spacing"]["exact_match_rate"] == 1.0
                        and robe["perturbations"]["paraphrase"]["mean_similarity"] > 0.25
                        and robe["perturbations"]["paraphrase"]["exact_match_rate"] < 1.0
                        and robe["perturbations"]["prefix_noise"]["exact_match_rate"] == 0.0)},
    ]
    data = {
        "chapter": "8.7", "lab": "calibration_semantic_entropy_selective_robustness", "seed": SEED,
        "config": {"calibration_n": N, "overconfidence_scale": 2.4, "temperature": 2.4, "sim_threshold": 0.3,
                   "sql_n_questions": 120, "samples_per_question": 8, "low_p_main": 0.9, "high_p_main": 0.45,
                   "robustness_n_answers": len(base_answers), "perturbations": ["punctuation", "spacing", "paraphrase", "prefix_noise"]},
        "metrics": {"calibration": d, "reliability_raw": rel_raw, "reliability_temp": rel_ts,
                    "selective": {"curve_head": {"coverage": [round(float(x), 4) for x in cov[:10]],
                                                 "risk": [round(float(x), 4) for x in risk[:10]]}, **per_curve},
                    "semantic_entropy": sem, "threshold_sensitivity": sens,
                    "semantic_entropy_questions": q_rows, "robustness": robe},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v08_ch07_uncertainty.svg"],
    }
    write_json(ROOT / "outputs/v08/ch07.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    return data


if __name__ == "__main__":
    main()