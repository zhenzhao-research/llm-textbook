"""6.2 CPU Lab：从零 BM25 + 小型稠密检索 + RRF 混合检索。

运行：python -m labs.v06.ch02_retrieval
输出：outputs/v06/ch02.json，plots/v06_ch02_retrieval.svg
"""

from __future__ import annotations

import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.apps.retrieval import (BM25, DenseRetriever, InvertedIndex, hybrid_rrf, mrr_at_k,
                                    ndcg_at_k, recall_at_k, tokenize)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
TOPICS = ["alpha", "bravo", "cobalt", "delta", "ember", "flint", "gamma", "harbor", "ivory", "juno",
          "karma", "lumen", "mango", "noble", "olive", "prism", "quartz", "raven", "solar", "terra",
          "umbra", "vapor", "willow", "xenon", "yarrow", "zephyr", "coral", "drift", "epoch", "frost"]
N_DOCS, N_QUERIES = 150, 40
K = 5
FILLERS = ["the", "report", "notes", "case", "record", "sample", "field", "study",
           "review", "table", "value", "entry", "plan", "group"]


def build_corpus() -> tuple[dict[str, list[str]], list[dict]]:
    rng = random.Random(SEED)
    docs: dict[str, list[str]] = {}
    per_topic: dict[str, list[str]] = {}
    for i in range(N_DOCS):
        topic = TOPICS[i % len(TOPICS)]
        # 语义簇用共享前缀但互不相同的词项；词面完全不重合
        words = [f"{topic}_a{i % 7}", f"{topic}_b{(i * 3) % 11}", f"{topic}_c{i % 13}"]
        toks = [rng.choice(FILLERS) for _ in range(6)] + words
        did = f"d{i:03d}"
        docs[did] = toks
        per_topic.setdefault(topic, []).append(did)

    queries = []
    for qi in range(N_QUERIES):
        doc_i = qi * 3
        topic = TOPICS[doc_i % len(TOPICS)]
        rare = f"rarekw{qi}"
        # 每 query 指定 2 篇词面命中 + 2 篇语义命中（同主题、不含 rare）
        group = per_topic[topic]
        lex = group[0], group[1]
        sem = group[2], group[3]
        for d in set(lex):
            docs[d].append(rare)
        queries.append({"qid": f"q{qi:02d}", "topic": topic,
                        "tokens": tokenize(f"{topic}_query0 {topic}_query1 {topic}_query2 {topic}_query3 {rare}"),
                        "qrels": set(lex) | set(sem)})
    return docs, queries


def main() -> dict:
    t0 = time.perf_counter()
    docs, queries = build_corpus()
    idx = InvertedIndex()
    bm25 = BM25(idx, k1=1.5, b=0.75)
    dense = DenseRetriever(dim=48, seed=SEED)
    # 先建倒排与 BM25，再向稠密检索加词
    for did, toks in docs.items():
        idx.add(did, toks)
    bm25 = BM25(idx, k1=1.5, b=0.75)
    for did, toks in docs.items():
        dense.add(did, toks)

    per_system = {"sparse": [], "dense": [], "hybrid": []}
    rankings_cache = []
    for q in queries:
        sparse = bm25.rank(q["tokens"], topk=10)
        dense_r = dense.rank(q["tokens"], topk=10)
        hybrid = hybrid_rrf(sparse, dense_r, k=60)[:10]
        for name, r in (("sparse", sparse), ("dense", dense_r), ("hybrid", hybrid)):
            per_system[name].append({
                "recall@5": recall_at_k(q["qrels"], r, 5),
                "recall@10": recall_at_k(q["qrels"], r, 10),
                "ndcg@10": ndcg_at_k(q["qrels"], r, 10),
                "mrr@10": mrr_at_k(q["qrels"], r, 10),
            })
        rankings_cache.append({"qid": q["qid"], "qrels": sorted(q["qrels"]),
                               "sparse_top5": [d for d, _ in sparse[:5]],
                               "dense_top5": [d for d, _ in dense_r[:5]],
                               "hybrid_top5": [d for d, _ in hybrid[:5]]})

    summary = {}
    for name, rows in per_system.items():
        summary[name] = {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0]}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = ["sparse", "dense", "hybrid"]
    metrics = ["recall@5", "ndcg@10", "mrr@10"]
    width = 0.25
    xs = np.arange(len(metrics))
    for j, name in enumerate(names):
        axes[0].bar(xs + (j - 1) * width, [summary[name][m] for m in metrics], width, label=name)
    axes[0].set_xticks(xs)
    axes[0].set_xticklabels(metrics)
    axes[0].set_ylim(0, 1.05)
    axes[0].set_title("retrieval quality (40 queries)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.25)
    for j, name in enumerate(names):
        vals = [np.mean([r[m] for r in per_system[name]]) for m in metrics]
        for i, v in enumerate(vals):
            axes[0].text(i + (j - 1) * width, v + 0.02, f"{v:.2f}", ha="center", fontsize=6)
    # 参数 k1 扫描（词面召回@5）
    k1_vals = [0.2, 0.8, 1.5, 2.5, 4.0]
    k1_recalls = []
    for k1 in k1_vals:
        tmp = BM25(idx, k1=k1, b=0.75)
        k1_recalls.append(float(np.mean([recall_at_k(q["qrels"], tmp.rank(q["tokens"], 10), 5) for q in queries])))
    axes[1].plot(k1_vals, k1_recalls, marker="o")
    axes[1].set_xlabel("BM25 k1")
    axes[1].set_ylabel("recall@5")
    axes[1].set_title("BM25 saturation sweep (b=0.75)")
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch02_retrieval.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "hybrid_not_worse_than_sparse", "expected": "hybrid recall@5 >= sparse recall@5",
         "actual": f"{summary['hybrid']['recall@5']:.4f} >= {summary['sparse']['recall@5']:.4f}",
         "passed": bool(summary["hybrid"]["recall@5"] >= summary["sparse"]["recall@5"] - 1e-9)},
        {"name": "hybrid_not_worse_than_dense", "expected": "hybrid recall@5 >= dense recall@5",
         "actual": f"{summary['hybrid']['recall@5']:.4f} >= {summary['dense']['recall@5']:.4f}",
         "passed": bool(summary["hybrid"]["recall@5"] >= summary["dense"]["recall@5"] - 1e-9)},
        {"name": "sparse_only_covers_lexical_half", "expected": "0.25 < sparse recall@5 < 0.7",
         "actual": f"{summary['sparse']['recall@5']:.4f}",
         "passed": bool(0.25 < summary["sparse"]["recall@5"] < 0.7)},
        {"name": "ndcg_rrf_high", "expected": "hybrid ndcg@10 > 0.85",
         "actual": f"{summary['hybrid']['ndcg@10']:.4f}",
         "passed": bool(summary["hybrid"]["ndcg@10"] > 0.85)},
    ]
    data = {
        "chapter": "6.2", "lab": "lab_retrieval_hybrid", "seed": SEED,
        "config": {"n_docs": N_DOCS, "n_queries": N_QUERIES, "dim": 48, "k1": 1.5, "b": 0.75,
                   "rrf_k": 60, "embedding": "char-trigram random projection (synthetic; not trained)"},
        "metrics": {"summary": summary, "k1_sweep": dict(zip(map(str, k1_vals), k1_recalls)),
                    "rankings_sample": rankings_cache[:3]},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch02_retrieval.svg"],
    }
    write_json(ROOT / "outputs/v06/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(summary)
    return data


if __name__ == "__main__":
    main()