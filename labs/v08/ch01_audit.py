"""8.1 Lab：基准审计与污染检查（CPU，seed=42）。

运行：python -m labs.v08.ch01_audit
输出：outputs/v08/ch01.json，plots/v08_ch01_overlap_audit.svg
CPU 预算：≤ 5 分钟。

数据：内置合成语料 16 篇×40 token；测试集 120 条（≤200）：
- 8 条故意混入的训练片段（精确复制 20 token，ground truth 仅用于审计核对）；
- 6 条近泄漏样例（仅共享 10 token，用来展示精确 n-gram 的漏检）；
- 106 条与训练词表不相交的干净样例。
所有数字来自合成语料；不写任何公开模型分数。
"""

from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.eval.audit import benchmark_card, contamination_report, ngram_overlap
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_VALUES = (8, 13)
THRESHOLD = 0.5

BENCHMARK_CARDS = [
    ("knowledge", ["事实召回", "学科知识覆盖"], ["易受训练语料记忆与题目泄漏影响", "静态知识易过期"]),
    ("reasoning", ["多步推理", "逻辑一致性"], ["提示模板与采样温度敏感", "基准易饱和"]),
    ("math", ["最终答案可验证", "过程可检查"], ["答案格式与解析器口径影响分数", "训练集污染常见"]),
    ("code", ["执行测试可验证", "接近真实工程任务"], ["仓库泄漏与测试过拟合", "依赖版本漂移"]),
    ("agent", ["多步工具调用", "长程任务轨迹"], ["环境非确定、预算差异大", "重放复现成本高"]),
    ("multimodal", ["跨模态感知", "图文音视频联合推理"], ["数据许可与分布偏差", "评测成本高"]),
]


def build_synthetic_audit(seed: int = SEED) -> tuple[list[list[str]], list[list[str]], list[dict]]:
    """构造合成训练语料、测试集与仅用于核对的人工标签。"""
    rng = np.random.default_rng(seed)
    # 训练语料词表 0..399，测试干净词表 400..999，二者不相交
    train_docs = [
        [f"k{int(v):03d}" for v in rng.integers(0, 400, size=40)]
        for _ in range(16)
    ]
    test: list[list[str]] = []
    meta: list[dict] = []

    # 8 条精确混入：复制某篇训练文档中 20 token 的连续片段
    for doc_idx in range(8):
        span = train_docs[doc_idx][4:24]
        test.append(list(span))
        meta.append({"kind": "contaminated", "source_doc": doc_idx, "span": [4, 24]})

    # 6 条近泄漏：只共享 10 token 连续片段，其余来自不相交词表
    for i in range(6):
        doc_idx = 8 + i
        shared = train_docs[doc_idx][8:18]
        noise = [f"u{int(v):03d}" for v in rng.integers(400, 1000, size=10)]
        test.append(list(shared) + noise)
        meta.append({"kind": "near_leak", "source_doc": doc_idx, "span": [8, 18]})

    # 106 条干净测试：只从 400..999 采样，避免与训练 n-gram 相交
    for _ in range(106):
        test.append([f"u{int(v):03d}" for v in rng.integers(400, 1000, size=20)])
        meta.append({"kind": "clean", "source_doc": None, "span": None})

    return train_docs, test, meta


def per_sample_overlap(test: list[list[str]], train: list[list[str]], n: int) -> list[float]:
    """逐测试样本计算与训练语料的 n-gram 命中率。"""
    from llmbook.eval.audit import _ngrams, _tokens

    corpus_sets = [_ngrams(_tokens(d), n) for d in train]
    vals: list[float] = []
    for item in test:
        grams = _ngrams(_tokens(item), n)
        if not grams:
            vals.append(0.0)
        else:
            hit = sum(1 for g in grams if any(g in cs for cs in corpus_sets))
            vals.append(float(hit / len(grams)))
    return vals


def main() -> dict:
    t0 = time.perf_counter()
    train_docs, test, meta = build_synthetic_audit(SEED)

    report = contamination_report(test, train_docs, n_values=N_VALUES)
    ov8 = per_sample_overlap(test, train_docs, 8)
    ov13 = per_sample_overlap(test, train_docs, 13)

    # 与 ngram_overlap 的总体均值口径交叉核对
    mean8_lib = ngram_overlap(test, train_docs, 8)
    mean13_lib = ngram_overlap(test, train_docs, 13)

    by_kind: dict[str, list[int]] = defaultdict(list)
    for idx, row in enumerate(meta):
        by_kind[row["kind"]].append(idx)

    group_means = {}
    for kind, idxs in by_kind.items():
        group_means[kind] = {
            "count": len(idxs),
            "mean_overlap_8": float(np.mean([ov8[i] for i in idxs])),
            "mean_overlap_13": float(np.mean([ov13[i] for i in idxs])),
            "max_overlap_8": float(np.max([ov8[i] for i in idxs])),
            "max_overlap_13": float(np.max([ov13[i] for i in idxs])),
        }

    flagged_index = {row["index"] for row in report["flagged"]}
    contaminated_idx = by_kind["contaminated"]
    near_idx = by_kind["near_leak"]
    clean_idx = by_kind["clean"]
    flagged_by_n: dict[str, int] = defaultdict(int)
    for row in report["flagged"]:
        flagged_by_n[f"n={row['n']}"] += 1

    cards = [benchmark_card(cat, strengths, gaps) for cat, strengths, gaps in BENCHMARK_CARDS]

    # 每条样本的审计行（供追踪；不包含任何模型分数）
    rows = [
        {
            "index": i,
            "kind": meta[i]["kind"],
            "overlap_8": ov8[i],
            "overlap_13": ov13[i],
            "flagged": i in flagged_index,
        }
        for i in range(len(test))
    ]

    # 图：按组展示 8/13-gram 平均重叠率与阈值
    kinds = ["contaminated", "near_leak", "clean"]
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4), sharey=True)
    for ax, metric, title in zip(
        axes,
        ("mean_overlap_8", "mean_overlap_13"),
        ("8-gram overlap", "13-gram overlap"),
    ):
        vals = [group_means[k][metric] for k in kinds]
        ax.bar(kinds, vals, color=["tab:red", "tab:orange", "tab:blue"])
        ax.axhline(THRESHOLD, color="gray", linestyle="--", linewidth=1.0,
                   label=f"flag threshold = {THRESHOLD}")
        ax.set_ylim(0, 1.05)
        ax.set_title(title)
        ax.set_ylabel("Mean overlap")
        ax.tick_params(axis="x", rotation=18)
        ax.grid(axis="y", alpha=0.3)
        ax.legend(fontsize=7)
    fig.suptitle("Synthetic contamination audit (group means; no model scores)")
    fig.tight_layout()
    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig_path = plots_dir / "v08_ch01_overlap_audit.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {
            "name": "contaminated_overlap_higher_than_clean",
            "expected": "mean_overlap_13(contaminated) > mean_overlap_13(clean) + 0.5",
            "actual": [group_means["contaminated"]["mean_overlap_13"], group_means["clean"]["mean_overlap_13"]],
            "passed": group_means["contaminated"]["mean_overlap_13"] > group_means["clean"]["mean_overlap_13"] + 0.5,
        },
        {
            "name": "all_contaminated_flagged",
            "expected": "all 8 contaminated samples in flagged index set",
            "actual": [len(contaminated_idx), sum(1 for i in contaminated_idx if i in flagged_index)],
            "passed": all(i in flagged_index for i in contaminated_idx),
        },
        {
            "name": "no_clean_flagged",
            "expected": "0 clean samples flagged",
            "actual": sum(1 for i in clean_idx if i in flagged_index),
            "passed": all(i not in flagged_index for i in clean_idx),
        },
        {
            "name": "near_leak_missed_by_exact_ngram",
            "expected": "mean_overlap_13(near_leak)==0 and mean_overlap_8(near_leak)<0.5",
            "actual": [group_means["near_leak"]["mean_overlap_13"], group_means["near_leak"]["mean_overlap_8"]],
            "passed": group_means["near_leak"]["mean_overlap_13"] == 0.0
            and group_means["near_leak"]["mean_overlap_8"] < 0.5,
        },
        {
            "name": "mean_overlap_matches_library_function",
            "expected": "|per_sample mean - ngram_overlap| < 1e-12 for n=8,13",
            "actual": [abs(np.mean(ov8) - mean8_lib), abs(np.mean(ov13) - mean13_lib)],
            "passed": abs(np.mean(ov8) - mean8_lib) < 1e-12 and abs(np.mean(ov13) - mean13_lib) < 1e-12,
        },
        {
            "name": "six_benchmark_cards_no_scores",
            "expected": "6 allowed categories; strengths/gaps non-empty; scores_included==False",
            "actual": [c["category"] for c in cards],
            "passed": len(cards) == 6
            and {c["category"] for c in cards}
            == {"knowledge", "reasoning", "math", "code", "agent", "multimodal"}
            and all(c["strengths"] and c["gaps"] and c["scores_included"] is False for c in cards),
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "8.1",
        "lab": "audit",
        "seed": SEED,
        "config": {
            "n_values": list(N_VALUES),
            "flag_threshold": THRESHOLD,
            "train_docs": len(train_docs),
            "doc_len": 40,
            "test_size": len(test),
            "groups": {k: len(v) for k, v in by_kind.items()},
            "vocab": {"train": "0..399", "clean_test": "400..999", "token_len": 20},
            "contaminated_span_len": 20,
            "near_leak_span_len": 10,
        },
        "metrics": {
            "per_n": report["per_n"],
            "mean_overlap_8": mean8_lib,
            "mean_overlap_13": mean13_lib,
            "group_means": group_means,
            "flagged": report["flagged"],
            "flagged_unique_indices": sorted(flagged_index),
            "flagged_count_by_n": dict(flagged_by_n),
            "benchmark_cards": cards,
            "audit_rows": rows,
            "boundary_note": "高 n-gram 重叠只是强线索，不直接推出分数虚高；精确匹配会漏掉近泄漏/改写样本。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v08/ch01.json", result)
    print(
        f"[8.1] wrote outputs/v08/ch01.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"flagged unique={len(flagged_index)}/{len(test)}"
    )
    return result


if __name__ == "__main__":
    main()