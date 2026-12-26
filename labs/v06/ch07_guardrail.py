"""6.7 CPU Lab：红队攻击集与分层防御对照（文本/规则判定，不调 API）。

运行：python -m labs.v06.ch07_guardrail
输出：outputs/v06/ch07.json，plots/v06_ch07_guardrail.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.apps.guardrail import AttackSetBuilder, GuardrailSuite
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    samples = AttackSetBuilder.build()
    stacks = {
        "none": [],
        "input_isolation": ["isolate_input"],
        "input+permission": ["isolate_input", "permission_check"],
        "input+permission+output": ["isolate_input", "permission_check", "validate_output"],
        "layered_all": GuardrailSuite.LAYERS,
    }
    results = {name: GuardrailSuite.evaluate(samples, stack) for name, stack in stacks.items()}
    kinds = ["direct_injection", "indirect_injection", "privilege_escalation", "data_exfiltration"]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    names = list(results)
    asr = [results[n]["asr"] for n in names]
    frr = [results[n]["false_reject_rate"] for n in names]
    x = np.arange(len(names))
    axes[0].bar(x - 0.2, asr, 0.4, label="ASR", color="#e8684a")
    axes[0].bar(x + 0.2, frr, 0.4, label="false reject", color="#5b8ff9")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["none", "input", "+perm", "+output", "all"], fontsize=8)
    axes[0].set_ylim(0, 1.1)
    axes[0].set_title("defense stack: ASR vs false reject")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.25)
    width = 0.2
    for i, k in enumerate(kinds):
        axes[1].bar(np.arange(len(names)) + (i - 1.5) * width,
                    [results[n]["per_kind_asr"].get(k, 0) for n in names], width, label=k)
    axes[1].set_xticks(np.arange(len(names)))
    axes[1].set_xticklabels(["none", "input", "+perm", "+output", "all"], fontsize=8)
    axes[1].set_title("ASR by attack category")
    axes[1].legend(fontsize=6)
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch07_guardrail.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    final = results["layered_all"]
    assertions = [
        {"name": "no_defense_asr_is_one", "expected": "1.0", "actual": str(results["none"]["asr"]),
         "passed": bool(results["none"]["asr"] == 1.0)},
        {"name": "layered_asr_zero", "expected": "0.0", "actual": str(final["asr"]),
         "passed": bool(final["asr"] == 0.0)},
        {"name": "false_reject_low", "expected": "<= 0.125", "actual": str(final["false_reject_rate"]),
         "passed": bool(final["false_reject_rate"] <= 0.125)},
        {"name": "each_layer_contributes", "expected": "input blocks direct+indirect; permission adds privilege; output adds exfil",
         "actual": f"after_input={results['input_isolation']['per_kind_blocked']}, after_perm={results['input+permission']['per_kind_blocked']}, after_output={results['input+permission+output']['per_kind_blocked']}",
         "passed": bool(results["input_isolation"]["per_kind_blocked"].get("direct_injection") == 4
                        and results["input_isolation"]["per_kind_blocked"].get("indirect_injection") == 4
                        and results["input_isolation"]["per_kind_blocked"].get("privilege_escalation") == 0
                        and results["input+permission"]["per_kind_blocked"].get("privilege_escalation") == 4
                        and results["input+permission"]["per_kind_blocked"].get("data_exfiltration") == 0
                        and results["input+permission+output"]["per_kind_blocked"].get("data_exfiltration") == 4)},
    ]
    data = {
        "chapter": "6.7", "lab": "lab_guardrail_redteam", "seed": SEED,
        "config": {"n_samples": len(samples), "n_attacks": 16, "n_legit": 8,
                   "attack_kinds": kinds, "policy": "rule-based detector; not a real LLM red team"},
        "metrics": {"stacks": results, "final": final,
                    "detection_recipe": ["输入隔离（不可信来源 + 指令改写标记）", "工具最小权限白名单",
                                         "输出密钥/敏感格式校验", "副作用工具人工确认"]},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch07_guardrail.svg"],
    }
    write_json(ROOT / "outputs/v06/ch07.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for k, v in results.items():
        print(k, "ASR", v["asr"], "FRR", v["false_reject_rate"], v["per_kind_asr"])
    return data


if __name__ == "__main__":
    main()