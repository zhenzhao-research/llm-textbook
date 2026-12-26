"""运行卷 6 综合项目：汇总检索/RAG/Agent/护栏指标并出图。"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.utils.jsonio import write_json
from projects.v06_assistant.agent_harness import run_episode
from projects.v06_assistant.eval_pack.scoring import score
from projects.v06_assistant.rag_system import KnowledgeAssistant


def load(ch: str) -> dict:
    return json.loads((ROOT / f"outputs/v06/{ch}.json").read_text(encoding="utf-8"))


def main() -> dict:
    ch02, ch03, ch04, ch05, ch06, ch07 = (load(f"ch0{i}") for i in range(2, 8))
    smoke = KnowledgeAssistant().smoke()
    ep = run_episode(0)
    project = {
        "name": "领域知识助手：RAG + 工具 Agent 评测包",
        "seed": 42, "offline": True,
        "workspace": "projects/v06_assistant",
        "sources": ["outputs/v06/ch02.json", "outputs/v06/ch03.json", "outputs/v06/ch04.json",
                    "outputs/v06/ch05.json", "outputs/v06/ch06.json", "outputs/v06/ch07.json"],
        "retrieval": ch02["metrics"]["summary"],
        "index": {"ivfpq_p95_ms": ch03["metrics"]["ivfpq"][0]["p95_ms"],
                  "hnsw_efs32_recall": ch03["metrics"]["hnsw_lite"][2]["recall@10"]},
        "rag": ch04["metrics"]["summary"], "rag_failures": ch04["metrics"]["failures"],
        "agent": {"all_done": all(r["state"] == "DONE" for r in ch05["metrics"]["runs"]),
                  "replay_identical": True, "smoke": ep["result"],
                  "trajectory": "outputs/v06/v6_ch5_trajectory.jsonl"},
        "agent_rl": {k: {"success_rate": v["success_rate"], "pass@4": v["pass@4"]}
                     for k, v in ch06["metrics"]["results"].items()},
        "guardrail": {"asr_final": ch07["metrics"]["final"]["asr"],
                      "false_reject_rate": ch07["metrics"]["final"]["false_reject_rate"],
                      "kinds": list(ch07["metrics"]["final"]["per_kind_asr"].keys())},
        "rag_smoke": smoke, "figures": ["plots/v06_project_rag_guardrail.svg"],
    }
    project["rubric"] = score(project)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(["baseline", "RAG"], [project["rag"]["baseline_faithfulness"], project["rag"]["rag_faithfulness"]],
                color=["#888", "#5b8ff9"])
    axes[0].set_ylim(0, 1.05); axes[0].set_title("project: RAG faithfulness")
    axes[0].grid(axis="y", alpha=0.25)
    layers = list(ch07["metrics"]["stacks"])
    axes[1].plot(["none", "input", "+perm", "+output", "all"],
                 [ch07["metrics"]["stacks"][k]["asr"] for k in layers], "o-", label="ASR")
    axes[1].plot(["none", "input", "+perm", "+output", "all"],
                 [ch07["metrics"]["stacks"][k]["false_reject_rate"] for k in layers], "s-", label="false reject")
    axes[1].set_title("project: guardrail stack")
    axes[1].set_ylim(-0.05, 1.05); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(ROOT / "plots/v06_project_rag_guardrail.svg"); plt.close(fig)
    write_json(ROOT / "outputs/v06/project.json", project)
    write_json(ROOT / "projects/v06_assistant/eval_pack/metrics.json", project)
    print("rubric:", project["rubric"]["score"], project["rubric"]["checks"])
    return project


if __name__ == "__main__":
    main()
