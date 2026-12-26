"""9.2 CPU Lab：统计式机器文本检测器、三档改写攻击的鲁棒性差与行为序列互补信号。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.domain.adversarial import (detector_metrics, detector_scores, fit_detector, paraphrase,
                                        robustness_gap, simulate_sequence_signals, statistical_features)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 92
FEATURE_NAMES = ["log_len", "uniq_ratio", "char_entropy", "bigram_repeat", "punct_ratio", "digit_ratio",
                 "comma_density", "max_char_freq", "avg_clause_len", "marker_count", "discourse_order"]

INFORMAL = ["起晚了", "没吃早饭", "地铁很挤", "差点迟到", "上午改稿", "下午开会", "晚上散步", "买了杯咖啡",
            "雨下得挺大", "猫又调皮了", "快递还没到", "朋友来电话", "锅烧糊了", "电费该交了", "明天要降温",
            "钥匙忘带了", "鞋带断了", "食堂人好多", "午睡过头了", "电脑又卡了", "同事请喝奶茶", "窗户没关严",
            "楼下来了个快递", "想去剪头发", "手机没电了", "外卖送错了", "外面刮大风", "嗓子有点干",
            "得去买点水果", "今晚想早点睡"]
FORMAL = [("今天复盘了一下", "问题出在接口超时", "日志没有打全", "测试环境也有延迟"),
          ("这周走访了几家门店", "部分陈列不太规范", "促销物料到货偏晚", "店员培训还要补"),
          ("刚看完这份报告", "样本量其实不大", "指标口径也不统一", "结论先别急着下"),
          ("下午参加了评审会", "方案亮点是成本低", "风险在于依赖外部数据", "需要补一轮压测"),
          ("这段时间在改简历", "项目经历还得压缩", "技能栏要按岗位调整", "投递节奏也要安排")]
MACHINE_TEMPLATES = [
    ["首先，要明确项目的核心目标", "其次，制定详细的实施计划", "最后，完成全面的结果评估", "综上所述，该方案整体可行"],
    ["首先，需要分析当前的数据现状", "其次，建立统一的指标口径", "最后，形成完整的结论报告", "因此，后续需要持续推进"],
    ["首先，识别业务中的关键问题", "其次，提出可执行的改进措施", "最后，总结阶段性的实施效果", "此外，还要加强过程监督"],
    ["首先，明确任务的验收要求", "其次，合理分解各项工作步骤", "最后，逐项完成质量检查", "总之，必须保证交付质量"],
    ["首先，梳理现有的业务流程", "其次，优化团队与资源配置", "最后，建立长期的反馈机制", "因此，这样能够提升整体效率"],
    ["首先，收集相关的背景信息", "其次，开展多角度的对比分析", "最后，输出可落地的决策建议", "值得注意的是，需控制边界风险"],
    ["首先，确认用户的核心需求", "其次，设计稳妥的执行方案", "最后，持续跟踪实际落地进展"],
    ["首先，盘点手头的现有资源", "其次，评估可能出现的潜在风险", "最后，提前制定应对预案"],
]
TAILS = ["因此，整体效果值得肯定。", "综上所述，该思路具有可行性。", "总之，需要持续跟进并优化。",
         "此外，后续还要加强监督。", "因此，能够有效提升效率。", "值得注意的是，需控制边界风险。"]


def build_dataset(seed: int = SEED):
    rng = np.random.default_rng(seed)

    def human_informal():
        k = int(rng.integers(5, 9))
        clauses = [INFORMAL[int(rng.integers(len(INFORMAL)))] for _ in range(k)]
        clauses = [c + ("啊" if rng.random() < 0.18 else "") for c in clauses]
        seps = [rng.choice(["，", "；"]) for _ in clauses[:-1]]
        return "".join(c + sp for c, sp in zip(clauses[:-1], seps)) + clauses[-1] + str(rng.choice(["。", "！"]))

    def human_formal():
        t = FORMAL[int(rng.integers(len(FORMAL)))]; conn = ["首先", "其次", "最后"]
        return t[0] + "：" + conn[0] + "，" + t[1] + "；" + conn[1] + "，" + t[2] + "；" + conn[2] + "，" + t[3] + "。"

    def human_long():
        return (INFORMAL[int(rng.integers(len(INFORMAL)))] + str(rng.choice(["。", "，"]))
                + INFORMAL[int(rng.integers(len(INFORMAL)))] + "，"
                + INFORMAL[int(rng.integers(len(INFORMAL)))] + str(rng.choice(["。", "！"])))

    def machine():
        t = list(MACHINE_TEMPLATES[int(rng.integers(len(MACHINE_TEMPLATES)))])
        if rng.random() < 0.6:
            i = int(rng.integers(1, len(t)))
            t[i] = str(rng.choice(list(t[i]))) if len(t[i]) > 1 else t[i]
        return "；".join(t) + "。" + TAILS[int(rng.integers(len(TAILS)))]

    texts = ([human_informal() for _ in range(250)] + [human_formal() for _ in range(150)]
             + [human_long() for _ in range(100)] + [machine() for _ in range(500)])
    y = np.array([0] * 500 + [1] * 500, dtype=int)
    return texts, y


def main() -> dict:
    t0 = time.perf_counter()
    texts, y = build_dataset()
    rng = np.random.default_rng(SEED + 1)
    idx = rng.permutation(len(texts)); tr, te = idx[:700], idx[700:]
    X = np.stack([statistical_features(t) for t in texts])
    detector = fit_detector(X[tr], y[tr], l2=1.0)
    base = detector_metrics(y[te], detector_scores(detector, X[te]))
    coefs = detector["clf"]["coef"]
    importance = {name: float(w) for name, w in zip(FEATURE_NAMES, coefs)}
    top_features = sorted(importance.items(), key=lambda kv: abs(kv[1]), reverse=True)[:5]

    levels = ["synonym", "reorder", "noise"]
    attack_metrics, gaps = {}, {}
    for lvl in levels:
        attacked = [paraphrase(t, lvl) if yy == 1 else t for t, yy in zip(texts, y)]
        Xa = np.stack([statistical_features(t) for t in attacked])
        m = detector_metrics(y[te], detector_scores(detector, Xa[te]))
        m["machine_recall"] = float(m["TP"] / max(1, m["TP"] + m["FN"]))
        attack_metrics[lvl] = m
        gaps[lvl] = robustness_gap(base, m)

    seq = simulate_sequence_signals(n=400, seed=SEED + 2)

    # SVG：左图指标衰减，右图检测器特征权重
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = ["clean"] + levels
    aurocs = [base["AUROC"]] + [attack_metrics[l]["AUROC"] for l in levels]
    f1s = [base["F1"]] + [attack_metrics[l]["F1"] for l in levels]
    xpos = np.arange(len(names))
    axes[0].bar(xpos - 0.18, aurocs, width=0.36, label="AUROC", color="#4c78a8")
    axes[0].bar(xpos + 0.18, f1s, width=0.36, label="F1@0.5", color="#f58518")
    for i, (a, f) in enumerate(zip(aurocs, f1s)):
        axes[0].text(i - 0.18, a + 0.01, f"{a:.2f}", ha="center", fontsize=8)
        axes[0].text(i + 0.18, f + 0.01, f"{f:.2f}", ha="center", fontsize=8)
    axes[0].set_xticks(xpos); axes[0].set_xticklabels(names)
    axes[0].set_ylim(0, 1.15); axes[0].set_ylabel("score")
    axes[0].set_title("detector degradation under paraphrase attacks")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.25)
    order = sorted(importance.items(), key=lambda kv: kv[1])
    axes[1].barh([k for k, _ in order], [v for _, v in order], color="#54a24b")
    axes[1].set_title("standardized detector weights (log-odds)")
    axes[1].set_xlabel("coefficient"); axes[1].grid(axis="x", alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch02_adversarial.svg"); plt.close(fig)

    a1, a2, a3, a4 = attack_metrics["synonym"], attack_metrics["reorder"], attack_metrics["noise"], None
    assertions = [
        {"name": "statistical_detector_strong_in_distribution",
         "expected": "同分布测试集上统计特征检测器 AUROC > 0.95 且 F1 > 0.90",
         "actual": f"AUROC={base['AUROC']:.3f}, F1={base['F1']:.3f}, acc={base['accuracy']:.3f}, pos_recall={base['recall']:.3f}",
         "passed": bool(base["AUROC"] > 0.95 and base["F1"] > 0.90)},
        {"name": "synonym_attack_collapses_thresholded_detector",
         "expected": "同义词替换后 AUROC 至少下降 0.05，F1@0.5 下降超过 0.50",
         "actual": f"AUROC {base['AUROC']:.3f}->{a1['AUROC']:.3f} (gap {gaps['synonym']['gap_AUROC']:.3f}); F1 {base['F1']:.3f}->{a1['F1']:.3f}; machine recall {base['recall']:.3f}->{a1['machine_recall']:.3f}",
         "passed": bool(gaps["synonym"]["gap_AUROC"] >= 0.05 and gaps["synonym"]["gap_F1"] >= 0.50)},
        {"name": "attacks_degrade_monotonically",
         "expected": "AUROC 衰减按 synonym < reorder < noise 单调增大，噪声档 gap_AUROC ≥ 0.25",
         "actual": f"AUROC clean={base['AUROC']:.3f} > syn={a1['AUROC']:.3f} > reorder={a2['AUROC']:.3f} > noise={a3['AUROC']:.3f}; noise gap={gaps['noise']['gap_AUROC']:.3f}",
         "passed": bool(base["AUROC"] > a1["AUROC"] > a2["AUROC"] > a3["AUROC"] and gaps["noise"]["gap_AUROC"] >= 0.25)},
        {"name": "sequence_signal_is_complementary",
         "expected": "行为间隔序列检测 AUROC > 0.90，且脚本变异系数 < 0.2、真人 > 0.4",
         "actual": f"seq AUROC={seq['AUROC']:.3f}; human mean CV={seq['human_mean_cv']:.3f}, bot mean CV={seq['bot_mean_cv']:.3f}",
         "passed": bool(seq["AUROC"] > 0.90 and seq["bot_mean_cv"] < 0.2 and seq["human_mean_cv"] > 0.4)},
    ]
    assertions[3]["passed"] = bool(assertions[3]["passed"])
    data = {
        "chapter": "9.2", "lab": "machine_text_detector_evasion", "seed": SEED,
        "config": {"n_texts": len(texts), "n_human": 500, "n_machine": 500, "n_train": len(tr), "n_test": len(te),
                   "human_mix": {"informal": 250, "formal": 150, "long": 100}, "attack_levels": levels,
                   "threshold": 0.5, "feature_names": FEATURE_NAMES},
        "metrics_before": {k: float(v) for k, v in base.items()},
        "metrics_after": {lvl: {k: float(v) for k, v in attack_metrics[lvl].items()} for lvl in levels},
        "robustness_gap": gaps,
        "feature_importance": importance,
        "top_features": [{"feature": k, "coef": v} for k, v in top_features],
        "sequence_signal": seq,
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "artifacts": ["outputs/v09/ch02.json", "plots/v09_ch02_adversarial.svg"],
    }
    write_json(ROOT / "outputs/v09/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("top features:", [(k, round(v, 3)) for k, v in top_features])
    return data


if __name__ == "__main__":
    main()