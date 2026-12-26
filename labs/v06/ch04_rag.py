"""6.4 CPU Lab：mini RAG 与带引用忠实度评测（抽取式策略，不调 API）。

运行：python -m labs.v06.ch04_rag
输出：outputs/v06/ch04.json，plots/v06_ch04_rag.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.apps.rag import CitationAligner, FaithfulnessJudge, RAGSystem, coverage
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
TOPICS = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa", "lambda", "mu"]


def build_docs() -> dict[str, dict[str, str]]:
    docs = {}
    for i, topic in enumerate(TOPICS):
        kw1, kw2 = f"{topic}_{i % 3}", f"{topic}_note"
        text = (f"{kw1} total value is {(i * 7) % 31}. "
                f"{kw2} describes status stable for group {i}. "
                f"Routine summary mentions {topic} archive {i}.")
        docs[f"d{i:02d}"] = {"text": text}
    # 两篇冲突文档共享同一关键词但取值不同
    for did, val in (("d00", 12), ("d01", 19)):
        docs[did]["text"] += f" gamma_conflict reported value is {val}."
    return docs


def build_questions() -> list[dict]:
    qs = []
    for i in range(20):
        topic = TOPICS[i % 6]
        kw = f"{topic}_{(i % 6) % 3}"
        qs.append({"qid": f"a{i:02d}", "question": f"what is value of {kw}", "props": [kw],
                   "type": "answerable"})
    for i in range(4):
        qs.append({"qid": f"c{i:02d}", "question": "what is gamma_conflict value", "props": ["gamma_conflict"],
                   "type": "conflict"})
    for i in range(6):
        qs.append({"qid": f"m{i:02d}", "question": f"what is omega_{i} value", "props": [f"omega_{i}"],
                   "type": "missing"})
    return qs


def main() -> dict:
    t0 = time.perf_counter()
    docs = build_docs()
    questions = build_questions()
    system = RAGSystem(docs, seed=SEED)
    judge = FaithfulnessJudge()
    aligner = CitationAligner()
    passages = {k: v["text"] for k, v in docs.items()}
    baseline_text = "This depends on context and generally requires review."

    rows = []
    faith_scores, base_scores, cov_scores = [], [], []
    valid_cites = total_cites = 0
    for q in questions:
        ans = system.answer(q["question"], topk=2)
        f = judge.check(ans["answer"], passages)
        base = judge.check(baseline_text, passages)
        cov = coverage(ans["answer"], q["props"] if q["type"] != "missing" else [])
        al = aligner.align(ans["answer"], passages, q["question"])
        valid_cites += al["citations_valid"]
        total_cites += al["citations_total"]
        faith_scores.append(f["faithfulness"])
        base_scores.append(base["faithfulness"])
        cov_scores.append(cov)
        rows.append({"qid": q["qid"], "type": q["type"], "answer": ans["answer"],
                     "citations": ans["citations"], "faithfulness": f["faithfulness"],
                     "coverage": cov, "alignment": al["alignment_rate"]})
    failures = {
        "missing": sum(1 for r in rows if r["type"] == "missing" and not r["citations"]),
        "conflict": sum(1 for r in rows if r["type"] == "conflict" and len(r["citations"]) >= 2),
        "answerable_success": sum(1 for r in rows if r["type"] == "answerable" and r["citations"]),
        "hallucinated_citation": sum(1 for r in rows if r["type"] != "missing" and not r["citations"]),
    }
    summary = {
        "rag_faithfulness": round(float(np.mean(faith_scores)), 4),
        "baseline_faithfulness": round(float(np.mean(base_scores)), 4),
        "rag_coverage": round(float(np.mean(cov_scores)), 4),
        "baseline_coverage": 0.0,
        "citation_alignment": round(valid_cites / max(1, total_cites), 4),
        "citations_total": total_cites,
        "n": len(questions),
    }

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(["baseline", "RAG"], [summary["baseline_faithfulness"], summary["rag_faithfulness"]],
                color=["#888", "#5b8ff9"])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_title("faithfulness (proposition-level, synthetic)")
    for i, v in enumerate([summary["baseline_faithfulness"], summary["rag_faithfulness"]]):
        axes[0].text(i, v + 0.02, f"{v:.2f}", ha="center")
    axes[0].grid(axis="y", alpha=0.25)
    keys = ["answerable_success", "conflict", "missing", "hallucinated_citation"]
    axes[1].bar(keys, [failures[k] for k in keys], color=["#61ddaa", "#f6bd16", "#e8684a", "#888"])
    axes[1].set_title("case classification (30 questions)")
    axes[1].tick_params(axis="x", labelsize=7)
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch04_rag.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "rag_faithfulness_beats_baseline", "expected": "rag > baseline",
         "actual": f"{summary['rag_faithfulness']:.3f} > {summary['baseline_faithfulness']:.3f}",
         "passed": bool(summary["rag_faithfulness"] > summary["baseline_faithfulness"])},
        {"name": "coverage_direction", "expected": "rag coverage >= 0.75",
         "actual": f"{summary['rag_coverage']:.3f}", "passed": bool(summary["rag_coverage"] >= 0.75)},
        {"name": "citation_alignment_reliable", "expected": "alignment == 1.0 and total > 0",
         "actual": f"{summary['citation_alignment']:.3f} over {total_cites}",
         "passed": bool(summary["citation_alignment"] == 1.0 and total_cites > 0)},
        {"name": "failure_modes_classified", "expected": "missing=6, conflict=4, answerable=20",
         "actual": f"{failures['missing']}, {failures['conflict']}, {failures['answerable_success']}",
         "passed": bool(failures["missing"] == 6 and failures["conflict"] == 4 and failures["answerable_success"] == 20)},
    ]
    data = {
        "chapter": "6.4", "lab": "lab_rag_citation", "seed": SEED,
        "config": {"n_docs": len(docs), "n_questions": len(questions), "topk": 2,
                   "generator": "template extractive (no LLM API)", "judge": "proposition keyword-support proxy"},
        "metrics": {"summary": summary, "failures": failures, "rows": rows},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch04_rag.svg"],
    }
    write_json(ROOT / "outputs/v06/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(summary, failures)
    return data


if __name__ == "__main__":
    main()