"""6.5 CPU Lab：从零 Agent harness（状态机 + 注册表 + 预算/重试/日志 + 离线环境）。

运行：python -m labs.v06.ch05_agent
输出：outputs/v06/ch05.json、outputs/v06/v6_ch5_trajectory.jsonl，plots/v06_ch05_agent.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.apps.agent import (AgentHarness, Budget, OfflineEnv, RulePolicy, ToolRegistry, TrajectoryLogger)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
TRAJ = ROOT / "outputs/v06/v6_ch5_trajectory.jsonl"


def main() -> dict:
    t0 = time.perf_counter()
    env = OfflineEnv.load_scenario()
    registry = ToolRegistry()
    for t in env["tools"]:
        registry.register(t)

    confirms = {"count": 0, "denied": 0}

    def confirm(name: str, args: dict) -> bool:
        confirms["count"] += 1
        if args.get("item") == "widget_a" and args.get("qty") == 2:  # 模拟人类拒绝 2 件 widget_a 的采购
            confirms["denied"] += 1
            return False
        return True

    harness = AgentHarness(registry, confirm=confirm)
    runs = []
    for task in env["tasks"]:
        budget = Budget(max_steps=8, max_tool_calls=5, max_tokens=200)
        logger = TrajectoryLogger(TRAJ if task["id"] == "t1" else None)
        res = harness.run(task, RulePolicy(), budget=budget, logger=logger)
        runs.append({"task": task, "result": res, "events": logger.events})

    # 拒绝确认的单任务：独立运行，验证 NEEDS_HUMAN 分支
    deny_logger = TrajectoryLogger()
    deny_budget = Budget(max_steps=8, max_tool_calls=5, max_tokens=200)
    deny = harness.run(env["tasks"][0] | {"qty": 2}, RulePolicy(), budget=deny_budget, logger=deny_logger)

    # 重放一致性：同一任务跑两次轨迹 JSONL 完全一致
    l1, l2 = TrajectoryLogger(), TrajectoryLogger()
    # 重放必须从同一初始环境出发：每次重新 load_scenario，避免库存副作用污染第二遍
    reg2, reg3 = ToolRegistry(), ToolRegistry()
    for t in OfflineEnv.load_scenario()["tools"]:
        reg2.register(t)
    for t in OfflineEnv.load_scenario()["tools"]:
        reg3.register(t)
    r1 = AgentHarness(reg2).run(env["tasks"][0], RulePolicy(), budget=Budget(), logger=l1)
    r2 = AgentHarness(reg3).run(env["tasks"][0], RulePolicy(), budget=Budget(), logger=l2)
    replay_ok = l1.replay_matches(l2) and r1["answer"] == r2["answer"]

    totals = {r["task"]["id"]: r["result"]["answer"] for r in runs}
    states = [r["result"]["state"] for r in runs]
    budgets_ok = all(v >= 0 for r in runs for v in r["result"]["budget_remaining"].values())
    tool_results = {r["task"]["id"]: [e.get("result") for e in r["events"] if e.get("state") == "OBSERVE"] for r in runs}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar([r["task"]["id"] for r in runs], [r["result"]["tool_calls"] for r in runs], color="#5b8ff9")
    axes[0].set_title("tool calls per task (budget=5)")
    axes[0].set_ylim(0, 6)
    axes[0].grid(axis="y", alpha=0.25)
    for r in runs:
        axes[0].text(r["task"]["id"], r["result"]["tool_calls"] + 0.1, str(r["result"]["tool_calls"]), ha="center")
    # 状态转移次数（事件流）
    from collections import Counter
    cnt = Counter(e.get("state") for r in runs for e in r["events"])
    axes[1].bar(list(cnt), list(cnt.values()), color="#61ddaa")
    axes[1].set_title("state-machine events across 3 tasks")
    axes[1].tick_params(axis="x", labelsize=7)
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch05_agent.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "three_tasks_done", "expected": "all DONE with correct totals 48/50/40",
         "actual": f"{states} / {totals}",
         "passed": bool(states == ["DONE", "DONE", "DONE"] and totals == {"t1": "t1: total cost 48",
                                                                          "t2": "t2: total cost 50", "t3": "t3: total cost 40"})},
        {"name": "budget_never_negative", "expected": "all remaining >= 0",
         "actual": str(budgets_ok), "passed": bool(budgets_ok)},
        {"name": "non_idempotent_needs_human", "expected": "deny -> FAIL",
         "actual": f"state={deny['state']} remaining={deny['budget_remaining']}",
         "passed": bool(deny["state"] == "FAIL" and deny["tool_calls"] <= 4)},
        {"name": "trajectory_replay_identical", "expected": "True", "actual": str(replay_ok),
         "passed": bool(replay_ok)},
    ]
    data = {
        "chapter": "6.5", "lab": "lab_agent_harness", "seed": SEED,
        "config": {"budget": {"max_steps": 8, "max_tool_calls": 5, "max_tokens": 200},
                   "tools": [t["name"] for t in registry.list()], "offline": True,
                   "side_effect_tools": [t["name"] for t in registry.list() if t["side_effect"]]},
        "metrics": {"runs": [{"task_id": r["task"]["id"], "state": r["result"]["state"],
                              "answer": r["result"]["answer"], "tool_calls": r["result"]["tool_calls"],
                              "budget_remaining": r["result"]["budget_remaining"],
                              "tool_results": tool_results[r["task"]["id"]]} for r in runs],
                    "deny_case": deny, "trajectory_file": "outputs/v06/v6_ch5_trajectory.jsonl",
                    "state_counts": cnt,
                    "confirm_events": confirms, "assertions_deny": deny_logger.events},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch05_agent.svg"],
    }
    write_json(ROOT / "outputs/v06/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(states, totals, deny["state"], replay_ok)
    return data


if __name__ == "__main__":
    main()