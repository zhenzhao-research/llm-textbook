"""卷 6 综合项目：离线工具 Agent harness 入口（复用 labs.v06.ch05_agent 环境）。"""
from __future__ import annotations

from llmbook.apps.agent import AgentHarness, Budget, OfflineEnv, RulePolicy, ToolRegistry, TrajectoryLogger


def build_harness() -> tuple[AgentHarness, ToolRegistry]:
    registry = ToolRegistry()
    for tool in OfflineEnv.load_scenario()["tools"]:
        registry.register(tool)
    return AgentHarness(registry), registry


def run_episode(index: int = 0, log_path: str | None = None) -> dict:
    env = OfflineEnv.load_scenario()
    harness, _ = build_harness()
    task = env["tasks"][index]
    logger = TrajectoryLogger(log_path)
    res = harness.run(task, RulePolicy(), budget=Budget(), logger=logger)
    return {"task": task["id"], "result": res, "events": logger.events}


if __name__ == "__main__":
    print(run_episode(0)["result"])
