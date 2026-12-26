"""卷 6 综合项目评分脚本：六项 rubric 布尔判定与加权总分。"""
from __future__ import annotations

RUBRIC = [
    ("offline_no_paid_api", "离线跑通、无付费 API"),
    ("answers_with_citations", "答案带引用并通过忠实度判分"),
    ("agent_reproducible", "Agent 多步完成、轨迹可复现、预算未超"),
    ("attacks_covered", "攻击集覆盖四类并给出 ASR/误拒率"),
    ("metrics_linked", "JSON 字段与正文对应、种子固定"),
]


def score(project: dict) -> dict:
    checks = {
        "offline_no_paid_api": project.get("offline") is True,
        "answers_with_citations": project["rag"]["rag_faithfulness"] > project["rag"]["baseline_faithfulness"]
                                   and project["rag"]["citation_alignment"] == 1.0,
        "agent_reproducible": project["agent"]["all_done"] and project["agent"]["replay_identical"],
        "attacks_covered": project["guardrail"]["asr_final"] == 0.0
                           and project["guardrail"]["false_reject_rate"] <= 0.125
                           and len(project["guardrail"]["kinds"]) == 4,
        "metrics_linked": project.get("seed") == 42 and len(project.get("sources", [])) >= 5,
    }
    return {"checks": checks, "label": {k: v for k, v in RUBRIC},
            "score": sum(checks.values()) / len(checks), "all_passed": all(checks.values())}
