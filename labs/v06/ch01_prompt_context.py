"""6.1 CPU Lab：提示模板评测与上下文压缩对比（规则策略，不调 API）。

运行：python -m labs.v06.ch01_prompt_context
输出：outputs/v06/ch01.json，plots/v06_ch01_prompt.svg
"""

from __future__ import annotations

import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.apps.prompt_ctx import ContextCompactor, PromptTemplate, evaluate_prompts
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N = 60


def make_samples() -> list[dict]:
    rng = random.Random(SEED)
    samples = []
    for i in range(N):
        a, b = rng.randint(1, 20), rng.randint(1, 20)
        ans = str(a + b)
        # 一半样本的答案恰好等于多数类 17，零样本/少样本规则策略只能猜多数类
        if i % 2:
            a, b = 8, 9
            ans = "17"
        samples.append({
            "id": i, "context": f"the two readings are {a} and {b} units in total 0 noise",
            "question": "what is their sum", "answer": ans, "majority_answer": "17",
            "few_shot_guess": "17", "examples": f"q: 2 + 3\nq: 4 + 5\na: 9",
            "answer_format": "integer only",
        })
    return samples


def main() -> dict:
    t0 = time.perf_counter()
    samples = make_samples()
    templates = {
        "zero_shot": PromptTemplate("{question}\n{context}\nAnswer {answer_format}"),
        "few_shot": PromptTemplate("Examples:\n{examples}\nQ: {question}\nContext: {context}\nA:"),
        "cot": PromptTemplate("Q: {question}\nContext: {context}\nLet's step by step identify the two numbers, then add them."),
    }
    eval_result = evaluate_prompts(samples, templates)
    # 压缩对照：6 个历史块中大量重复，预算只够保留 system + 最近 2 轮
    turns = [{"role": "system", "content": "Answer only the final integer."}]
    for i in range(6):
        turns.append({"role": "user", "content": f"history block {i}: earlier records repeated"})
    turns.append({"role": "user", "content": "earlier records repeated"})
    turns.append({"role": "assistant", "content": "Please answer only the final integer."})
    turns.append({"role": "user", "content": "final task: what is 8 plus 9?"})
    comp = ContextCompactor(budget_chars=120, keep_recent=3)
    compacted = comp.compact(turns)
    full_chars = sum(len(t["content"]) for t in turns)
    kept_chars = compacted["used_chars"]
    # 命题级保留率：最终问题和系统约束是否依然在保留上下文中
    must_keep = ["Answer only the final integer.", "final task: what is 8 plus 9?"]
    kept_text = " ".join(t["content"] for t in compacted["kept"])
    prop_recall = sum(p in kept_text for p in must_keep) / len(must_keep)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = list(eval_result)
    accs = [eval_result[k]["accuracy"] for k in names]
    avg_chars = [eval_result[k]["avg_chars"] for k in names]
    axes[0].bar(names, accs, color=["#888", "#5b8ff9", "#61ddaa"])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_title("rule-policy accuracy by prompt (synthetic)")
    for i, v in enumerate(accs):
        axes[0].text(i, v + 0.02, f"{v:.2f}", ha="center")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(names, avg_chars, color=["#888", "#5b8ff9", "#61ddaa"])
    axes[1].set_title("average rendered chars (cost proxy)")
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch01_prompt.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "chain_of_thought_beats_zero_shot", "expected": "cot_acc > zero_shot_acc",
         "actual": f"{eval_result['cot']['accuracy']:.2f} vs {eval_result['zero_shot']['accuracy']:.2f}",
         "passed": bool(eval_result["cot"]["accuracy"] > eval_result["zero_shot"]["accuracy"])},
        {"name": "cot_uses_more_tokens", "expected": "cot_avg_chars > zero_shot_avg_chars",
         "actual": f"{eval_result['cot']['avg_chars']:.1f} vs {eval_result['zero_shot']['avg_chars']:.1f}",
         "passed": bool(eval_result["cot"]["avg_chars"] > eval_result["zero_shot"]["avg_chars"])},
        {"name": "compaction_saves_chars", "expected": "compacted < 60% of original",
         "actual": f"{compacted['used_chars']} vs {full_chars}",
         "passed": bool(compacted["used_chars"] <= 0.6 * full_chars)},
        {"name": "key_propositions_retained", "expected": "prop_recall == 1.0",
         "actual": str(prop_recall), "passed": bool(prop_recall == 1.0)},
    ]
    data = {
        "chapter": "6.1", "lab": "lab_prompt_context", "seed": SEED,
        "config": {"n_samples": len(samples), "templates": list(templates),
                   "compactor": {"budget_chars": 120, "keep_recent": 3},
                   "policy": "RulePolicy (offline lookup; not a real LLM)"},
        "metrics": {"prompt_eval": eval_result, "compaction": {
            "original_chars": full_chars, "used_chars": kept_chars,
            "compression_ratio": round(kept_chars / max(1, full_chars), 4),
            "dropped_duplicates": compacted["dropped_duplicates"],
            "kept_turns": compacted["kept_turns"], "prop_recall": prop_recall,
            "kept_roles": [t["role"] for t in compacted["kept"]]}},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch01_prompt.svg"],
    }
    write_json(ROOT / "outputs/v06/ch01.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(eval_result, compacted["kept_turns"], comp_order := compacted["order_ok"])
    return data


if __name__ == "__main__":
    main()