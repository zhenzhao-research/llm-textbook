"""6.3 CPU Lab：IVF-PQ / HNSW-lite 与召回-延迟曲线。

运行：python -m labs.v06.ch03_vector_index
输出：outputs/v06/ch03.json，plots/v06_ch03_vector.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.apps.vector_index import HNSWLite, IVFPQ, Reranker, exact_knn
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_VEC, NQ, DIM = 2000, 200, 32
TOPK = 10


def pct(xs: list[float], q: float) -> float:
    return float(np.percentile(xs, q))


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    centers = rng.normal(0, 2.0, size=(8, DIM))
    labels = np.arange(N_VEC) % len(centers)
    vectors = centers[labels] + rng.normal(0, 0.45, size=(N_VEC, DIM))
    qlabels = np.arange(NQ) % len(centers)
    queries = centers[qlabels] + rng.normal(0, 0.55, size=(NQ, DIM))

    t = time.perf_counter()
    gold = exact_knn(queries, vectors, TOPK)
    exact_latency = []
    for _ in range(3):
        ts = time.perf_counter()
        exact_knn(queries, vectors, TOPK)
        exact_latency.append((time.perf_counter() - ts) / NQ * 1000)

    # IVF-PQ
    ivf = IVFPQ(DIM, nlist=8, nsub=8, nbits=6, seed=SEED).fit(vectors)
    ivf_rows = []
    for nprobe in (1, 2, 4):
        lat, rec = [], []
        for qi in range(NQ):
            ts = time.perf_counter()
            got = ivf.search(queries[qi], topk=TOPK, nprobe=nprobe)
            lat.append((time.perf_counter() - ts) * 1000)
            rec.append(len(set(got) & set(gold[qi])) / TOPK)
        ivf_rows.append({"nprobe": nprobe, "recall@10": float(np.mean(rec)),
                         "p50_ms": pct(lat, 50), "p95_ms": pct(lat, 95),
                         "memory_bytes": ivf.memory_bytes()})

    # HNSW-lite
    hnsw = HNSWLite(DIM, m=12).build(vectors)
    hnsw_rows = []
    for efs in (8, 16, 32, 64):
        lat, rec = [], []
        for qi in range(NQ):
            ts = time.perf_counter()
            got = hnsw.search(queries[qi], topk=TOPK, efs=efs)
            lat.append((time.perf_counter() - ts) * 1000)
            rec.append(len(set(got) & set(gold[qi])) / TOPK)
        hnsw_rows.append({"efs": efs, "recall@10": float(np.mean(rec)),
                          "p50_ms": pct(lat, 50), "p95_ms": pct(lat, 95),
                          "memory_bytes": hnsw.index_bytes()})

    # 规则重排：20 条带关键词的候选，金标候选初始分略低但词面重叠
    rer = Reranker(alpha=0.5)
    before = after = 0
    for qi in range(20):
        query = f"gold keyword{qi}"
        candidates = [(i, 0.55, f"distractor text {i}") for i in range(TOPK)]
        candidates[3] = (3, 0.51, f"gold keyword{qi} supporting passage")
        base_top1 = max(candidates, key=lambda x: x[1])[0]
        new = rer.rerank(query, candidates)
        before += int(base_top1 == 3)
        after += int(new[0][0] == 3)

    exact_bytes = N_VEC * DIM * 4  # float32 原始向量
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot([r["p95_ms"] for r in ivf_rows], [r["recall@10"] for r in ivf_rows], "o-", label="IVF-PQ")
    axes[0].plot([r["p95_ms"] for r in hnsw_rows], [r["recall@10"] for r in hnsw_rows], "s-", label="HNSW-lite")
    axes[0].set_xscale("log")
    axes[0].set_xlabel("p95 latency (ms, log)")
    axes[0].set_ylabel("recall@10")
    axes[0].set_title("recall-latency trade-off")
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.25)
    names = ["exact_fp32", "IVF-PQ", "HNSW-lite"]
    mem = [exact_bytes / 1024, ivf_rows[0]["memory_bytes"] / 1024, hnsw.index_bytes() / 1024]
    axes[1].bar(names, mem, color=["#888", "#5b8ff9", "#61ddaa"])
    axes[1].set_ylabel("memory (KB)")
    axes[1].set_title("index memory accounting")
    axes[1].grid(axis="y", alpha=0.25)
    for i, v in enumerate(mem):
        axes[1].text(i, v + 2, f"{v:.0f}", ha="center", fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch03_vector.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "pq_compresses_vs_fp32", "expected": "IVF-PQ bytes < fp32 bytes",
         "actual": f"{ivf_rows[0]['memory_bytes']} < {exact_bytes}",
         "passed": bool(ivf_rows[0]["memory_bytes"] < exact_bytes)},
        {"name": "nprobe_monotonic_recall", "expected": "recall(4) >= recall(2) >= recall(1)",
         "actual": f"{ivf_rows[2]['recall@10']:.3f} >= {ivf_rows[1]['recall@10']:.3f} >= {ivf_rows[0]['recall@10']:.3f}",
         "passed": bool(ivf_rows[2]["recall@10"] >= ivf_rows[1]["recall@10"] - 1e-9
                        and ivf_rows[1]["recall@10"] >= ivf_rows[0]["recall@10"] - 1e-9)},
        {"name": "hnsw_high_recall_at_efs64", "expected": "recall@10 >= 0.9",
         "actual": f"{hnsw_rows[-1]['recall@10']:.4f}",
         "passed": bool(hnsw_rows[-1]["recall@10"] >= 0.9)},
        {"name": "rule_rerank_improves_top1", "expected": "after > before",
         "actual": f"{after}/20 > {before}/20", "passed": bool(after > before)},
    ]
    data = {
        "chapter": "6.3", "lab": "lab_vector_index", "seed": SEED,
        "config": {"n_vectors": N_VEC, "n_queries": NQ, "dim": DIM, "topk": TOPK,
                   "ivfpq": {"nlist": 8, "nsub": 8, "nbits": 6}, "hnsw": {"m": 12}},
        "metrics": {"exact": {"memory_bytes_fp32": exact_bytes,
                              "latency_ms_avg": float(np.mean(exact_latency))},
                    "ivfpq": ivf_rows, "hnsw_lite": hnsw_rows,
                    "rerank": {"top1_before": before / 20, "top1_after": after / 20, "n": 20},
                    "note": "HNSWLite 为单层邻居表束搜索，不是完整多层 HNSW"},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch03_vector.svg"],
    }
    write_json(ROOT / "outputs/v06/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("ivfpq", ivf_rows)
    print("hnsw", hnsw_rows)
    print("rerank", before, after, "exact_ms", exact_latency)
    return data


if __name__ == "__main__":
    main()