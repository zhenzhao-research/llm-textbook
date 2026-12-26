"""2.2 Lab：规则清洗 + 字符级 MinHash 去重 + PII 占位 + 基准污染标记。

运行：python -m labs.v02.ch02_dedup
输出：outputs/v02/ch02.json，plots/v02_ch02_clean_dedup.svg
CPU 预算：≤ 8 分钟。

数据：内置合成脏语料（约 1.5k 篇）：1,320 篇干净基座 + 40 精确重复 +
40 近重复 + 30 篇含 PII + 60 篇三类噪声，另有 20 条唯一基准句注入前 20 篇。
"""

from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.data.clean import (
    contamination_score, filter_reason, find_pii, flag_contamination,
    heuristic_filter, mask_pii,
)
from llmbook.data.dedup import jaccard, minhash_dedup, minhash_groups
from llmbook.data.synthetic import make_dirty_corpus, profile_tokens
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
NUM_PERM = 64
BANDS = 16
THRESHOLD = 0.8
SHINGLE_N = 5
CONTAM_N = 8
CONTAM_THRESHOLD = 0.5


def main() -> dict:
    t0 = time.perf_counter()
    docs, bench = make_dirty_corpus(seed=SEED)
    raw_texts = [d["text"] for d in docs]
    pii_texts = [mask_pii(t) for t in raw_texts]
    token_before = sum(profile_tokens(t) for t in raw_texts)
    token_after_pii = sum(profile_tokens(t) for t in pii_texts)

    pii_hits: Counter[str] = Counter()
    pii_doc_indices: list[int] = []
    for i, text in enumerate(raw_texts):
        hits = find_pii(text)
        if any(hits.values()):
            pii_doc_indices.append(i)
        for k, v in hits.items():
            pii_hits[k] += v
    pii_remaining = sum(sum(find_pii(t).values()) for t in pii_texts)

    reasons = [filter_reason(t) for t in pii_texts]
    removed_rules = Counter(r for r in reasons if r is not None)
    keep1 = heuristic_filter(pii_texts)
    kept1_idx = [i for i, ok in enumerate(keep1) if ok]
    token_after_heuristic = sum(profile_tokens(pii_texts[i]) for i in kept1_idx)

    kept1_texts = [pii_texts[i] for i in kept1_idx]
    keep2 = minhash_dedup(
        kept1_texts, num_perm=NUM_PERM, threshold=THRESHOLD, n=SHINGLE_N,
        bands=BANDS, seed=0,
    )
    groups_local = minhash_groups(
        kept1_texts, num_perm=NUM_PERM, threshold=THRESHOLD, n=SHINGLE_N,
        bands=BANDS, seed=0,
    )
    kept2_idx = [kept1_idx[j] for j, ok in enumerate(keep2) if ok]
    removed_by_dedup = [kept1_idx[j] for j, ok in enumerate(keep2) if not ok]
    token_after_dedup = sum(profile_tokens(pii_texts[i]) for i in kept2_idx)

    final_texts = [pii_texts[i] for i in kept2_idx]
    contam_flags = flag_contamination(
        final_texts, bench, threshold=CONTAM_THRESHOLD, n=CONTAM_N,
    )
    flagged_local = [j for j, yes in enumerate(contam_flags) if yes]
    flagged_orig_idx = [kept2_idx[j] for j in flagged_local]
    flagged_doc_ids = [docs[i]["id"] for i in flagged_orig_idx]
    injected_contam_idx = {i for i, d in enumerate(docs) if d.get("contaminated")}
    injected_flagged = sum(1 for i in injected_contam_idx if i in set(flagged_orig_idx))
    bench_items_covered = 0
    for b in bench:
        if any(flag_contamination(final_texts, [b], threshold=CONTAM_THRESHOLD, n=CONTAM_N)):
            bench_items_covered += 1
    false_positive = sum(
        1 for j in flagged_local
        if max(contamination_score(final_texts[j], b, n=CONTAM_N) for b in bench) < CONTAM_THRESHOLD
    )
    token_after = sum(profile_tokens(t) for t in final_texts)

    injected_dup_idx = {i for i, d in enumerate(docs) if d.get("kind") in ("exact_dup", "near_dup")}
    exact_injected = sum(1 for d in docs if d.get("kind") == "exact_dup")
    near_injected = sum(1 for d in docs if d.get("kind") == "near_dup")
    kept2_set = set(kept2_idx)
    doc_index_by_id = {d["id"]: i for i, d in enumerate(docs)}
    resolved_pairs = 0
    for i in sorted(injected_dup_idx):
        src_idx = doc_index_by_id.get(docs[i].get("duplicate_of"))
        if src_idx is None or not (i in kept2_set and src_idx in kept2_set):
            resolved_pairs += 1
    # 核对每组保留的一篇是否被正确保留（每组只删 size-1 篇）
    dup_groups_report = []
    for g in groups_local:
        orig_ids = [docs[kept1_idx[j]]["id"] for j in g]
        kinds = [docs[kept1_idx[j]].get("kind", "clean") for j in g]
        dup_groups_report.append({"doc_ids": orig_ids, "kinds": kinds, "size": len(g)})

    # 近重复对的 Jaccard 概览（只统计注入近重复与其源文档，便于解释阈值）
    near_pairs = []
    by_id = {d["id"]: i for i, d in enumerate(docs)}
    for d in docs:
        if d.get("kind") == "near_dup" and d.get("duplicate_of") in by_id:
            src = docs[by_id[d["duplicate_of"]]]
            near_pairs.append(jaccard(d["text"], src["text"], n=SHINGLE_N))
    near_pairs_sorted = sorted(near_pairs)

    # 图：左侧语料漏斗（文档数），右侧 token 数 before/after
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4))
    stages = ["raw", "after\nheuristic", "after\nminhash"]
    doc_counts = [len(docs), len(kept1_idx), len(kept2_idx)]
    axes[0].bar(stages, doc_counts, color=["tab:gray", "tab:orange", "tab:green"])
    for i, v in enumerate(doc_counts):
        axes[0].text(i, v, str(v), ha="center", va="bottom", fontsize=8)
    axes[0].set_title("Document count through pipeline")
    axes[0].set_ylabel("documents")
    axes[0].grid(axis="y", alpha=0.3)
    axes[1].bar(
        ["raw", "after PII mask", "after heuristic", "after dedup"],
        [token_before, token_after_pii, token_after_heuristic, token_after_dedup],
        color=["tab:gray", "tab:blue", "tab:orange", "tab:green"],
    )
    axes[1].set_title("Profile-token count")
    axes[1].tick_params(axis="x", rotation=20, labelsize=7)
    axes[1].grid(axis="y", alpha=0.3)
    fig.suptitle("2.2 synthetic dirty corpus: cleaning & MinHash dedup")
    fig.tight_layout()
    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig_path = plots_dir / "v02_ch02_clean_dedup.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {
            "name": "pii_all_masked",
            "expected": "90 injected PII hits (30 each type) and 0 remaining after mask",
            "actual": [dict(pii_hits), pii_remaining, len(pii_doc_indices)],
            "passed": pii_hits["email"] == 30 and pii_hits["phone"] == 30 and pii_hits["id"] == 30
            and pii_remaining == 0 and len(pii_doc_indices) >= 30,
        },
        {
            "name": "noise_removed_by_each_rule",
            "expected": "at least 20 removals for too_short, high_symbol_ratio, repeated_lines",
            "actual": dict(removed_rules),
            "passed": removed_rules["too_short"] >= 20
            and removed_rules["high_symbol_ratio"] >= 20
            and removed_rules["repeated_lines"] >= 20,
        },
        {
            "name": "injected_duplicate_pairs_resolved",
            "expected": "none of the 80 injected exact/near duplicate pairs remain both kept",
            "actual": [resolved_pairs, exact_injected + near_injected],
            "passed": resolved_pairs == exact_injected + near_injected == 80,
        },
        {
            "name": "near_duplicate_jaccard_above_threshold",
            "expected": "min Jaccard over injected near-dup pairs >= 0.8",
            "actual": [near_pairs_sorted[0] if near_pairs_sorted else None, len(near_pairs_sorted)],
            "passed": len(near_pairs_sorted) == 40 and near_pairs_sorted[0] >= THRESHOLD,
        },
        {
            "name": "contamination_injected_flagged",
            "expected": "20/20 bench items covered, 20 injected docs flagged, 0 clean false positives",
            "actual": [bench_items_covered, len(bench), injected_flagged, false_positive],
            "passed": bench_items_covered == len(bench) == 20
            and injected_flagged == len(injected_contam_idx) == 20 and false_positive == 0,
        },
        {
            "name": "token_accounting_monotone",
            "expected": "token_before > after heuristic > after dedup and all > 0",
            "actual": [token_before, token_after_heuristic, token_after_dedup],
            "passed": token_before > token_after_heuristic > token_after_dedup > 0,
        },
        {
            "name": "dedup_groups_nonempty",
            "expected": "at least 40 duplicate groups; removed count equals sum(size-1)",
            "actual": [len(dup_groups_report), sum(g["size"] - 1 for g in dup_groups_report)],
            "passed": len(dup_groups_report) >= 40
            and sum(g["size"] - 1 for g in dup_groups_report) == len(removed_by_dedup),
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.2",
        "lab": "dedup",
        "seed": SEED,
        "config": {
            "n_docs_raw": len(docs),
            "injected": {
                "exact_dup": exact_injected,
                "near_dup": near_injected,
                "pii_docs": 30,
                "noise_per_type": 20,
                "contaminated_docs": len(injected_contam_idx),
                "bench_items": len(bench),
            },
            "minhash": {"num_perm": NUM_PERM, "bands": BANDS, "rows": NUM_PERM // BANDS,
                        "threshold": THRESHOLD, "shingle_n": SHINGLE_N},
            "contamination": {"n": CONTAM_N, "threshold": CONTAM_THRESHOLD},
        },
        "metrics": {
            "removed_rules": dict(removed_rules),
            "n_after_heuristic": len(kept1_idx),
            "n_after_dedup": len(kept2_idx),
            "n_removed_by_dedup": len(removed_by_dedup),
            "dup_groups": len(dup_groups_report),
            "dup_group_samples": dup_groups_report[:8],
            "near_dup_jaccard": {
                "min": near_pairs_sorted[0] if near_pairs_sorted else None,
                "median": near_pairs_sorted[len(near_pairs_sorted) // 2] if near_pairs_sorted else None,
                "max": near_pairs_sorted[-1] if near_pairs_sorted else None,
            },
            "pii_hits": dict(pii_hits),
            "pii_docs": len(pii_doc_indices),
            "pii_remaining_after_mask": pii_remaining,
            "contam_flags": {
                "n_flagged": len(flagged_orig_idx),
                "flagged_doc_ids": flagged_doc_ids,
                "bench_items_covered": bench_items_covered,
                "bench_total": len(bench),
                "injected_flagged": injected_flagged,
                "injected_total": len(injected_contam_idx),
                "false_positive_vs_bench": false_positive,
            },
            "token_before": token_before,
            "token_after_pii_mask": token_after_pii,
            "token_after_heuristic": token_after_heuristic,
            "token_after_dedup": token_after_dedup,
            "token_after": token_after,
            "boundary_note": "合成脏语料注入的重复/PII/污染是受控标签；MinHash 只做字符级近重复，规则过滤会误伤代码和短对话，污染检测只覆盖字面重叠，不覆盖语义改写（软污染）。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v02/ch02.json", result)
    print(
        f"[2.2] wrote outputs/v02/ch02.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"docs {len(docs)} -> {len(kept1_idx)} -> {len(kept2_idx)}, "
        f"flagged contaminated={len(flagged_orig_idx)}"
    )
    return result


if __name__ == "__main__":
    main()