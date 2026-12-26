"""9.1 CPU Lab：合成交易文本风控基线、重采样先验校正、标签延迟、成本阈值与人机路由。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.domain.risk import (expected_cost_sweep, fit_baseline, pr_auc, predict_proba, prior_shift,
                                 roc_auc, routing_curve, simulate_label_delay, threshold_costs)
from llmbook.eval.uncertainty import ece
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 91


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    N = 2400
    # 5 维特征：x0/x1/x2 线性风险，x3 阈值效应，x4 噪声
    X = rng.normal(0, 1, size=(N, 5))
    logits = -4.6 + 1.5 * X[:, 0] + 1.1 * X[:, 1] + 0.8 * X[:, 2] + 0.7 * (X[:, 3] > 1.0) + 0.1 * X[:, 4]
    p_true = 1 / (1 + np.exp(-logits))
    y = (rng.random(N) < p_true).astype(int)
    idx = rng.permutation(N)
    n_tr = int(0.6 * N)
    tr, te = idx[:n_tr], idx[n_tr:]
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    base_rate = float(y.mean())

    # 1) 全量训练基线：ROC vs PR
    model = fit_baseline(Xtr, ytr, l2=1.0)
    p_all = predict_proba(model, Xte)
    roc_full = roc_auc(yte, p_all); pr_full = pr_auc(yte, p_all)

    # 2) 负样本下采样（保留全部正样本，负样本抽 12%）→ 基率抬高 → 先验校正
    neg_tr = tr[y[tr] == 0]; pos_tr = tr[y[tr] == 1]
    keep_neg = rng.choice(neg_tr, size=int(0.12 * len(neg_tr)), replace=False)
    sub = np.concatenate([pos_tr, keep_neg]); rng.shuffle(sub)
    model_sub = fit_baseline(X[sub], y[sub], l2=1.0)
    p_sub_raw = predict_proba(model_sub, Xte)
    sample_rate = float(y[sub].mean())
    target_rate = float(ytr.mean())
    p_sub_adj = prior_shift(p_sub_raw, sample_rate, target_rate)
    ece_raw = ece(p_sub_raw, yte, 10); ece_adj = ece(p_sub_adj, yte, 10)
    pr_raw = pr_auc(yte, p_sub_raw); pr_adj = pr_auc(yte, p_sub_adj)
    roc_sub_raw = roc_auc(yte, p_sub_raw); roc_sub_adj = roc_auc(yte, p_sub_adj)

    # 3) 标签延迟（测试集）：事件时间 0..45；负样本延迟 ~ Exp(3)，正样本延迟取决于难易（低分 = 更长延迟）
    t_event = rng.uniform(0, 45, size=len(te))
    score_te = p_all
    pos_mask = yte == 1
    neg_delay = rng.exponential(3.0, size=len(te))
    hard = 1.0 - (score_te - score_te.min()) / (score_te.max() - score_te.min() + 1e-9)
    pos_delay = 2.0 + 40.0 * hard ** 2
    delays = np.where(pos_mask, pos_delay, neg_delay)
    obs_time = 45.0
    sim = simulate_label_delay(t_event, yte, delays, obs_time)
    mature = sim["mature_mask"]
    thr = 0.18
    # oracle：全量测试标签 + 全量 p；mature-only：只在成熟样本上评召回
    oracle = threshold_costs(yte, score_te, thr, 5, 50)
    mature_pos = int((mature & pos_mask).sum()); mature_fn = int((mature & pos_mask & (score_te < thr)).sum())
    mature_only_fnr = mature_fn / max(1, mature_pos)
    # naive：未成熟当负样本，算召回/精确率与正例率
    y_naive = np.where(mature, yte, 0)
    naive_eval = threshold_costs(y_naive, score_te, thr, 5, 50)
    naive_prev = float(y_naive.mean()); true_prev = float(yte.mean())
    label_delay = {
        "observation_time": obs_time, "n_test": len(te), "mature_rate": sim["mature_rate"],
        "n_mature": int(sim["n_mature"]), "n_mature_pos": mature_pos,
        "prevalence_true": true_prev, "prevalence_naive": naive_prev,
        "oracle_FNR": oracle["FNR"], "mature_only_FNR": float(mature_only_fnr),
        "naive_FNR": naive_eval["FNR"], "naive_P": naive_eval["TP"] / max(1, naive_eval["TP"] + naive_eval["FP"]),
        "oracle_PR_AUC": pr_full, "naive_labels_PR_AUC": pr_auc(y_naive, score_te),
        "true_positives_missing": int((~mature & pos_mask).sum()),
    }

    # 4) 成本敏感阈值：c_fp=5（误拦一单的申诉/体验成本），c_fn=50（漏放损失）
    C_FP, C_FN, C_HUMAN = 5.0, 50.0, 2.0
    sweep = expected_cost_sweep(yte, score_te, c_fp=C_FP, c_fn=C_FN, n_grid=99)
    best = sweep["best_cost_threshold"]; acc_best = sweep["best_accuracy_threshold"]
    base_thr_cost = threshold_costs(yte, score_te, 0.5, C_FP, C_FN)

    # 5) 人机路由：以成本最优阈值为自动判定阈值，人工容量 0..0.5
    route_thr = best["threshold"]
    caps = [0.0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
    curve = routing_curve(yte, score_te, caps, threshold=route_thr, c_fp=C_FP, c_fn=C_FN, c_human=C_HUMAN)
    route_0, route_10 = curve[0], curve[3]
    route_20 = curve[5]

    # ---------- 图 ----------
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    ts = [r["threshold"] for r in sweep["curve"]]
    axes[0].plot(ts, [r["FPR"] for r in sweep["curve"]], label="FPR")
    axes[0].plot(ts, [r["FNR"] for r in sweep["curve"]], label="FNR")
    axes[0].axvline(best["threshold"], color="tab:red", ls="--", label=f"cost-opt t={best['threshold']:.2f}")
    axes[0].axvline(0.5, color="gray", ls=":", label="t=0.5")
    axes[0].set_xlabel("threshold"); axes[0].set_ylabel("rate"); axes[0].set_title("cost-sensitive threshold sweep")
    axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    axes[1].plot([c["auto_coverage"] for c in curve], [c["miss_rate_overall"] for c in curve], "o-", label="overall miss rate")
    axes[1].plot([c["auto_coverage"] for c in curve], [c["cost_per_item"] for c in curve], "s--", label="cost / item")
    axes[1].invert_xaxis(); axes[1].set_xlabel("auto coverage (1 − routed fraction)"); axes[1].set_title("human routing tradeoff")
    axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25)
    axes[2].bar(["true prevalence", "naive (immature=neg)"], [true_prev, naive_prev], color=["#4c78a8", "#f58518"])
    axes[2].set_ylabel("positive rate"); axes[2].set_title("label delay understates risk")
    for i, v in enumerate([true_prev, naive_prev]):
        axes[2].text(i, v + 0.001, f"{v:.4f}", ha="center", fontsize=9)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch01_risk.svg"); plt.close(fig)

    assertions = [
        {"name": "roc_above_pr_and_sampling_calibration", "expected": "ROC-AUC > PR-AUC；下采样模型原始预测 ECE 明显偏高，先验校正后 ECE 下降且 PR-AUC 改善（或至少不降）",
         "actual": f"full ROC={roc_full:.3f}, PR={pr_full:.3f}, base={base_rate:.3f}; sampled rate={sample_rate:.3f}; ECE raw={ece_raw:.3f}->adj={ece_adj:.3f}; PR raw={pr_raw:.3f}->adj={pr_adj:.3f}; ROC raw={roc_sub_raw:.3f}->adj={roc_sub_adj:.3f}",
         "passed": bool(roc_full > pr_full and ece_raw > ece_adj + 0.05 and pr_adj >= pr_raw)},
        {"name": "label_delay_optimistic_fnr", "expected": "未成熟正例占比 >0且 mature-only/oracle FNR 低于全量 oracle FNR（naive 乐观）；naive 正例率 < 真实正例率",
         "actual": f"mature={sim['mature_rate']:.3f}, missing_pos={label_delay['true_positives_missing']}; FNR naive={naive_eval['FNR']:.3f}, mature={mature_only_fnr:.3f}, oracle={oracle['FNR']:.3f}; prevalence {naive_prev:.4f} vs {true_prev:.4f}",
         "passed": bool(label_delay["true_positives_missing"] > 0 and mature_only_fnr < oracle["FNR"] - 0.02 and naive_prev < true_prev * 0.85)},
        {"name": "cost_threshold_beats_accuracy_and_default", "expected": "成本最优阈值 <0.5，期望总成本低于 t=0.5 与准确率最优阈值",
         "actual": f"best t={best['threshold']:.3f}, cost={best['expected_cost']:.1f}, FNR={best['FNR']:.3f}, FPR={best['FPR']:.3f}; t=0.5 cost={base_thr_cost['expected_cost']:.1f}; acc-best t={acc_best['threshold']:.3f}, cost={acc_best['expected_cost']:.1f}",
         "passed": bool(best["threshold"] < 0.5 and best["expected_cost"] < base_thr_cost["expected_cost"]
                        and best["expected_cost"] <= acc_best["expected_cost"])},
        {"name": "routing_reduces_miss_and_cost", "expected": "覆盖 90% 的漏放率低于全覆盖；容量 20% 时漏放率进一步下降且总成本低于容量 0",
         "actual": f"cap0 miss={route_0['miss_rate_overall']:.3f} cost/item={route_0['cost_per_item']:.3f}; cap10 miss={route_10['miss_rate_overall']:.3f}; cap20 miss={route_20['miss_rate_overall']:.3f} cost/item={route_20['cost_per_item']:.3f}",
         "passed": bool(route_10["miss_rate_overall"] < route_0["miss_rate_overall"]
                        and route_20["miss_rate_overall"] <= route_10["miss_rate_overall"]
                        and route_20["cost_per_item"] < route_0["cost_per_item"])},
    ]
    data = {
        "chapter": "9.1", "lab": "synthetic_transaction_risk_routing", "seed": SEED,
        "config": {"N": N, "n_train": n_tr, "n_test": len(te), "base_rate": base_rate, "neg_subsample": 0.12,
                   "c_fp": C_FP, "c_fn": C_FN, "c_human": C_HUMAN, "delay_obs_time": obs_time,
                   "routing_threshold": route_thr, "capacities": caps},
        "metrics": {"base_rate": base_rate, "pr_auc": pr_full, "roc_auc": roc_full,
                    "sampling_calibration": {"sample_rate": sample_rate, "target_rate": target_rate,
                                             "ece_raw": ece_raw, "ece_adjusted": ece_adj, "pr_raw": pr_raw,
                                             "pr_adjusted": pr_adj, "roc_raw": roc_sub_raw, "roc_adjusted": roc_sub_adj,
                                             "mean_prob_raw": float(p_sub_raw.mean()), "mean_prob_adjusted": float(p_sub_adj.mean())},
                    "label_delay_gap": label_delay,
                    "threshold_costs": {"best_cost": best, "best_accuracy": acc_best, "at_0.5": base_thr_cost,
                                        "curve": sweep["curve"]},
                    "routing_curve": curve},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v09_ch01_risk.svg"],
    }
    write_json(ROOT / "outputs/v09/ch01.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("n_pos", int(y.sum()), "test_pos", int(yte.sum()), "base", round(base_rate, 4))
    return data


if __name__ == "__main__":
    main()