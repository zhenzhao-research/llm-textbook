"""9.4 CPU Lab：30 道 sympy 可核对数学题、工具调用一轮闭环与论文复现模板。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sympy

from llmbook.domain.science import (evaluate_math, render_repro_template, repro_checklist, tool_call_round,
                                    verify_answer)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 94

QUESTIONS = [
    {"id": "q01", "category": "方程", "text": "解方程：2*x + 3 = 7", "expr": "2*x + 3 = 7", "expected": "2"},
    {"id": "q02", "category": "方程", "text": "解方程：3*x - 5 = 10", "expr": "3*x - 5 = 10", "expected": "5"},
    {"id": "q03", "category": "方程", "text": "解方程：x**2 - 5*x + 6 = 0", "expr": "x**2 - 5*x + 6 = 0", "expected": "[2, 3]"},
    {"id": "q04", "category": "方程", "text": "解方程：x**2 - 1 = 0", "expr": "x**2 - 1 = 0", "expected": "[1, -1]"},
    {"id": "q05", "category": "方程", "text": "解方程：x**2 + 2*x + 1 = 0", "expr": "x**2 + 2*x + 1 = 0", "expected": "[-1]"},
    {"id": "q06", "category": "方程", "text": "解方程：2*x**2 - 8 = 0", "expr": "2*x**2 - 8 = 0", "expected": "[2, -2]"},
    {"id": "q07", "category": "方程", "text": "解方程：1/x = 2", "expr": "1/x = 2", "expected": "1/2"},
    {"id": "q08", "category": "方程", "text": "解方程：x**3 - x = 0", "expr": "x**3 - x = 0", "expected": "[0, 1, -1]"},
    {"id": "q09", "category": "方程", "text": "解方程：3*(x - 2) = 12", "expr": "3*(x - 2) = 12", "expected": "6"},
    {"id": "q10", "category": "方程", "text": "解方程：x/4 + 1 = 3", "expr": "x/4 + 1 = 3", "expected": "8"},
    {"id": "q11", "category": "方程", "text": "解方程：5 - 2*x = 1", "expr": "5 - 2*x = 1", "expected": "2"},
    {"id": "q12", "category": "方程", "text": "解方程：x**2 - 4*x + 4 = 0", "expr": "x**2 - 4*x + 4 = 0", "expected": "[2]"},
    {"id": "q13", "category": "化简", "text": "化简：展开 (x + 1)**2", "expr": "(x + 1)**2", "expected": "x**2 + 2*x + 1"},
    {"id": "q14", "category": "化简", "text": "化简：展开 (x - 2)*(x + 3)", "expr": "(x - 2)*(x + 3)", "expected": "x**2 + x - 6"},
    {"id": "q15", "category": "化简", "text": "化简：因式分解 x**2 - 9", "expr": "x**2 - 9", "expected": "(x - 3)*(x + 3)"},
    {"id": "q16", "category": "化简", "text": "化简并核对某答案：模型给出 x - 1，原式 (x**2 - 1)/(x - 1)", "expr": "(x**2 - 1)/(x - 1)", "expected": "x - 1"},
    {"id": "q17", "category": "化简", "text": "化简：sin(x)**2 + cos(x)**2", "expr": "sin(x)**2 + cos(x)**2", "expected": "1"},
    {"id": "q18", "category": "化简", "text": "化简：展开 (2*x + 1)**2", "expr": "(2*x + 1)**2", "expected": "4*x**2 + 4*x + 1"},
    {"id": "q19", "category": "化简", "text": "化简：x**3 / x", "expr": "x**3 / x", "expected": "x**2"},
    {"id": "q20", "category": "化简", "text": "化简：展开 (x + 2)**3", "expr": "(x + 2)**3", "expected": "x**3 + 6*x**2 + 12*x + 8"},
    {"id": "q21", "category": "求导", "text": "求导：diff(x**3, x)", "expr": "diff(x**3, x)", "expected": "3*x**2"},
    {"id": "q22", "category": "求导", "text": "求导：diff(sin(x), x)", "expr": "diff(sin(x), x)", "expected": "cos(x)"},
    {"id": "q23", "category": "求导", "text": "求导并核对某答案：模型给出 x*exp(x)，原式 diff(exp(x)*x, x)", "expr": "diff(exp(x)*x, x)", "expected": "x*exp(x)"},
    {"id": "q24", "category": "求导", "text": "求导：diff(1/x, x)", "expr": "diff(1/x, x)", "expected": "-1/x**2"},
    {"id": "q25", "category": "求导", "text": "求导：diff(x**2*cos(x), x)", "expr": "diff(x**2*cos(x), x)", "expected": "2*x*cos(x) - x**2*sin(x)"},
    {"id": "q26", "category": "积分", "text": "积分：integrate(x**2, x)", "expr": "integrate(x**2, x)", "expected": "x**3/3"},
    {"id": "q27", "category": "积分", "text": "积分并核对某答案：模型给出 x**2，原式 integrate(2*x + 1, x)", "expr": "integrate(2*x + 1, x)", "expected": "x**2"},
    {"id": "q28", "category": "积分", "text": "积分：integrate(cos(x), x)", "expr": "integrate(cos(x), x)", "expected": "sin(x)"},
    {"id": "q29", "category": "歧义", "text": "解方程：x**2 + 1 = 0，问实数解", "expr": "x**2 + 1 = 0", "expected": "无实数解"},
    {"id": "q30", "category": "歧义", "text": "解方程：x**2 - 5*x + 6 = 0，某答案只给出 2", "expr": "x**2 - 5*x + 6 = 0", "expected": "2"},
]


def sympy_engine(q: dict) -> dict:
    output = evaluate_math(q["expr"])
    v = verify_answer(q["expr"], q["expected"])
    return {"output": output, "verdict": v["verdict"], "verified": v["verdict"] == "对",
            "detail": v["reason"], "parsed": v["parsed"]}


def main() -> dict:
    t0 = time.perf_counter()
    tools = [{"name": "sympy_engine", "keywords": ["解方程", "化简", "求导", "积分"], "run": sympy_engine}]
    traces, verified, uncertain, wrong = [], [], [], []
    for q in QUESTIONS:
        tr = tool_call_round(q, tools)
        tr["id"] = q["id"]; tr["category"] = q["category"]
        tr["expected"] = q["expected"]
        tr["detail"] = sympy_engine(q)["detail"]
        traces.append(tr)
        if tr["verdict"] == "对":
            verified.append(q["id"])
        elif tr["verdict"] == "不确定":
            uncertain.append(q["id"])
        else:
            wrong.append(q["id"])

    # 直接单元核对：三种判定与多解边界
    unit_cases = [
        ("x**2 - 5*x + 6 = 0", "[2, 3]"), ("x**2 - 5*x + 6 = 0", "2"), ("x**2", "x"),
        ("x**2 + 1 = 0", "无实数解"), ("sin(x)**2 + cos(x)**2", "1"), ("", "1"),
    ]
    unit = [{"expr": e, "expected": a, **verify_answer(e, a)} for e, a in unit_cases]

    checklist = repro_checklist()
    template = render_repro_template(
        title="9.4 可验证数学工具调用实验",
        seeds=f"固定种子 {SEED}（题目集与顺序固定；无随机采样）",
        env=f"Python {__import__('sys').version.split()[0]}；sympy {sympy.__version__}；numpy {np.__version__}；无 GPU、无网络",
        metrics="verdict∈{对,错,不确定}；verified=对的数量/30；工具闭环率=closed_loop=True/30",
        command="python -m labs.v09.ch04_science",
    )
    (ROOT / "outputs/v09/repro_template.md").write_text(template + "\n", encoding="utf-8")

    n = len(QUESTIONS)
    correct_rate = len(verified) / n
    cats = ["方程", "化简", "求导", "积分", "歧义"]
    cat_stats = {}
    for c in cats:
        ids = [q["id"] for q in QUESTIONS if q["category"] == c]
        rows = [t for t in traces if t["category"] == c]
        cat_stats[c] = {"n": len(ids), "verified": sum(t["verdict"] == "对" for t in rows),
                        "wrong": sum(t["verdict"] == "错" for t in rows),
                        "uncertain": sum(t["verdict"] == "不确定" for t in rows)}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    verdicts = ["对", "错", "不确定"]
    axes[0].bar(verdicts, [len(verified), len(wrong), len(uncertain)], color=["#54a24b", "#e45756", "#f58518"])
    for i, v in enumerate([len(verified), len(wrong), len(uncertain)]):
        axes[0].text(i, v + 0.3, str(v), ha="center")
    axes[0].set_title("verdict distribution over 30 problems"); axes[0].set_ylim(0, 30)
    axes[0].grid(axis="y", alpha=0.25)
    bottom = np.zeros(len(cats))
    for key, color in [("verified", "#54a24b"), ("wrong", "#e45756"), ("uncertain", "#f58518")]:
        vals = np.array([cat_stats[c][key] for c in cats])
        axes[1].bar(cats, vals, bottom=bottom, label=key, color=color)
        bottom += vals
    axes[1].set_title("verdict by category"); axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch04_science.svg"); plt.close(fig)

    assertions = [
        {"name": "verify_answer_three_way_judgement",
         "expected": "精确解→对；错误答案→错；残缺解/自然语言标准答案/空输入→不确定",
         "actual": "; ".join(f"{u['expr'] or '∅'}|{u['expected'] or '∅'}->{u['verdict']}({u['reason']})" for u in unit),
         "passed": bool(unit[0]["verdict"] == "对" and unit[1]["verdict"] == "不确定" and unit[2]["verdict"] == "错"
                        and unit[3]["verdict"] == "不确定" and unit[4]["verdict"] == "对" and unit[5]["verdict"] == "不确定")},
        {"name": "lab_verdict_counts_and_specific_items",
         "expected": "30 题：对=25、错=3（q16/q23/q27）、不确定=2（q29/q30）；q29 为自然语言边界，q30 为多解残缺",
         "actual": f"对={len(verified)}, 错={wrong}, 不确定={uncertain}; correct_rate={correct_rate:.3f}; reasons q29={traces[28]['detail']}, q30={traces[29]['detail']}",
         "passed": bool(len(verified) == 25 and wrong == ["q16", "q23", "q27"] and uncertain == ["q29", "q30"]
                        and traces[28]["detail"] == "natural_language_expected" and traces[29]["detail"] == "partial_solution_set")},
        {"name": "tool_trace_is_closed_loop_only_when_verified",
         "expected": "30 条轨迹均有 select_tool→compute→verify 三步；closed_loop=True 恰为 25 条且与 verdict=对 一致；工具输出与判定分开记录",
         "actual": f"traces={len(traces)}, closed_loop={sum(t['closed_loop'] for t in traces)}, verdict对={len(verified)}, stages_ok={all([s['stage'] for s in t['steps']][-3:] == ['select_tool', 'compute', 'verify'] for t in traces)}",
         "passed": bool(len(traces) == 30 and sum(t["closed_loop"] for t in traces) == len(verified)
                        and all(t["closed_loop"] == (t["verdict"] == "对") for t in traces)
                        and all([s["stage"] for s in t["steps"]][-3:] == ["select_tool", "compute", "verify"] for t in traces))},
        {"name": "repro_checklist_and_template_complete",
         "expected": "清单 ≥10 条、其中 ≥10 条为必需项并覆盖 data/license/code/env/seed/metrics/baseline/ablation/boundary；模板文件存在并列出所有编号",
         "actual": f"checklist={len(checklist)} items, required={sum(i['required'] for i in checklist)}, ids={[i['id'] for i in checklist][:4]}...; template chars={len(template)}",
         "passed": bool(len(checklist) >= 10 and sum(i["required"] for i in checklist) >= 10
                        and all(i["id"] in template for i in checklist) and (ROOT / "outputs/v09/repro_template.md").exists())},
    ]

    data = {
        "chapter": "9.4", "lab": "verifiable_math_tool_round_and_repro_template", "seed": SEED,
        "config": {"n_questions": n, "categories": cats, "sympy_version": sympy.__version__,
                   "verdict_rule": "对/错/不确定 三值；不确定不计为通过", "tool": "sympy_engine"},
        "verified": verified, "uncertain": uncertain, "wrong": wrong,
        "verified_rate": correct_rate, "category_stats": cat_stats,
        "tool_trace": [{"id": t["id"], "category": t["category"], "question": t["question"], "tool": t["tool"],
                        "output": t["output"], "verdict": t["verdict"], "observed_expected": t["expected"],
                        "closed_loop": t["closed_loop"], "detail": t["detail"], "steps": t["steps"]} for t in traces],
        "unit_cases": unit,
        "repro_checklist": checklist,
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "artifacts": ["outputs/v09/ch04.json", "outputs/v09/repro_template.md", "plots/v09_ch04_science.svg"],
    }
    write_json(ROOT / "outputs/v09/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("对", len(verified), "错", wrong, "不确定", uncertain, "rate", round(correct_rate, 3))
    return data


if __name__ == "__main__":
    main()