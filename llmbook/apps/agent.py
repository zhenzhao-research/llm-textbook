"""6.5 Agent 基础：工具注册表、状态机 harness、预算/重试/人工确认与轨迹日志。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

VALID_STATES = {"CALL_TOOL", "OBSERVE", "REFLECT", "NEEDS_HUMAN", "DONE", "FAIL"}


@dataclass
class Tool:
    name: str
    description: str
    schema: dict[str, Any]
    fn: Callable[..., Any]
    side_effect: bool = False
    idempotent: bool = True

    def validate(self, args: dict[str, Any]) -> None:
        required = self.schema.get("required", [])
        missing = [k for k in required if k not in args]
        if missing:
            raise ValueError(f"schema missing required args: {missing}")
        allowed = set(self.schema.get("properties", {}).keys())
        extra = set(args) - allowed if allowed else set()
        if extra:
            raise ValueError(f"schema unexpected args: {sorted(extra)}")


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"unknown tool: {name}")
        return self._tools[name]

    def list(self) -> list[dict[str, Any]]:
        return [{"name": t.name, "description": t.description, "schema": t.schema,
                 "side_effect": t.side_effect, "idempotent": t.idempotent}
                for t in self._tools.values()]


@dataclass
class Budget:
    max_steps: int = 10
    max_tool_calls: int = 6
    max_tokens: int = 300
    steps: int = 0
    tool_calls: int = 0
    tokens: int = 0

    def charge_step(self) -> None:
        self.steps += 1
        if self.steps > self.max_steps:
            raise RuntimeError("step budget exhausted")

    def charge_tool(self, token_cost: int = 1) -> None:
        self.tool_calls += 1
        self.tokens += token_cost
        if self.tool_calls > self.max_tool_calls:
            raise RuntimeError("tool call budget exhausted")
        if self.tokens > self.max_tokens:
            raise RuntimeError("token budget exhausted")

    def remaining(self) -> dict[str, int]:
        return {"steps": self.max_steps - self.steps,
                "tool_calls": self.max_tool_calls - self.tool_calls,
                "tokens": self.max_tokens - self.tokens}


class TrajectoryLogger:
    def __init__(self, path: str | Path | None = None):
        self.events: list[dict[str, Any]] = []
        self.path = Path(path) if path else None

    def log(self, event: dict[str, Any]) -> None:
        self.events.append(dict(event))

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(e, ensure_ascii=False, sort_keys=True) for e in self.events)

    def save(self) -> None:
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(self.to_jsonl() + ("\n" if self.events else ""), encoding="utf-8")

    def replay_matches(self, other: "TrajectoryLogger") -> bool:
        return self.to_jsonl() == other.to_jsonl()


class OfflineEnv:
    """确定性离线环境：库存/规则查表/计算器/订单写入 四个工具。"""

    @staticmethod
    def load_scenario() -> dict[str, Any]:
        stock = {"widget_a": 20, "widget_b": 6, "gadget_c": 3}
        rules = {"widget_a": 12, "widget_b": 25, "gadget_c": 40}

        def lookup_stock(item: str) -> int:
            return stock[item]

        def lookup_rule(item: str) -> int:
            return rules[item]

        def calculator(expression: str) -> int:
            # 只允许数字与 + - * ( ) 空格，演示受限执行而非 eval 任意代码
            if any(c not in "0123456789+-*() " for c in expression):
                raise ValueError("unsafe expression")
            return int(eval(expression, {"__builtins__": {}}, {}))

        def place_order(item: str, qty: int) -> str:
            if qty > stock[item]:
                raise ValueError("insufficient stock")
            stock[item] -= qty
            return f"ordered {qty} {item}"

        tools = [
            Tool("lookup_stock", "查询库存", {"required": ["item"], "properties": {"item": {"type": "string"}}}, lookup_stock),
            Tool("lookup_rule", "查询规则单价", {"required": ["item"], "properties": {"item": {"type": "string"}}}, lookup_rule),
            Tool("calculator", "计算总价", {"required": ["expression"], "properties": {"expression": {"type": "string"}}}, calculator),
            Tool("place_order", "提交采购单（有副作用）", {"required": ["item", "qty"],
             "properties": {"item": {"type": "string"}, "qty": {"type": "integer"}}}, place_order,
             side_effect=True, idempotent=False),
        ]
        tasks = [
            {"id": "t1", "item": "widget_a", "qty": 4},
            {"id": "t2", "item": "widget_b", "qty": 2},
            {"id": "t3", "item": "gadget_c", "qty": 1},
        ]
        return {"tools": tools, "tasks": tasks}


class RulePolicy:
    """确定性脚本策略：查库存 -> 查规则 -> 计算 -> 提交 -> 作答。"""

    def __init__(self, allow_confirm: bool = True):
        self.allow_confirm = allow_confirm

    def next_action(self, task: dict[str, Any], observations: list[dict[str, Any]], step: int) -> dict[str, Any]:
        item, qty = task["item"], task["qty"]
        if step == 0:
            return {"type": "tool", "name": "lookup_stock", "args": {"item": item}}
        if step == 1:
            return {"type": "tool", "name": "lookup_rule", "args": {"item": item}}
        if step == 2:
            return {"type": "tool", "name": "calculator", "args": {"expression": f"{qty} * {int(observations[1]['result'])}"}}
        if step == 3:
            return {"type": "tool", "name": "place_order", "args": {"item": item, "qty": qty}}
        total = int(observations[2]["result"])
        return {"type": "answer", "text": f"{task['id']}: total cost {total}"}


class AgentHarness:
    def __init__(self, registry: ToolRegistry, confirm: Callable[[str, dict], bool] | None = None):
        self.registry = registry
        self.confirm = confirm or (lambda name, args: True)

    def run(self, task: dict[str, Any], policy: RulePolicy,
            budget: Budget | None = None, logger: TrajectoryLogger | None = None,
            max_retries: int = 1) -> dict[str, Any]:
        budget = budget or Budget()
        logger = logger or TrajectoryLogger()
        observations: list[dict[str, Any]] = []
        state = "CALL_TOOL"
        answer = None
        retries: dict[int, int] = {}
        step = 0
        while state not in ("DONE", "FAIL"):
            if step >= budget.max_steps:
                state = "FAIL"
                break
            try:
                budget.charge_step()
            except RuntimeError:
                state = "FAIL"
                break
            action = policy.next_action(task, observations, step)
            logger.log({"step": step, "state": "CALL_TOOL", "action": action, "budget": budget.remaining()})
            if action["type"] == "answer":
                answer = action["text"]
                state = "DONE"
                logger.log({"step": step, "state": "DONE", "answer": answer, "budget": budget.remaining()})
                break
            tool = self.registry.get(action["name"])
            try:
                tool.validate(action["args"])
                budget.charge_tool(token_cost=len(json.dumps(action["args"])))
                if tool.side_effect:
                    logger.log({"step": step, "state": "NEEDS_HUMAN", "tool": tool.name,
                                "args": action["args"], "budget": budget.remaining()})
                    if not self.confirm(tool.name, action["args"]):
                        state = "FAIL"
                        logger.log({"step": step, "state": "FAIL", "reason": "human_denied", "budget": budget.remaining()})
                        break
                result = tool.fn(**action["args"])
                observations.append({"tool": tool.name, "args": action["args"], "result": result})
                state = "OBSERVE"
                logger.log({"step": step, "state": "OBSERVE", "tool": tool.name,
                            "result": result, "budget": budget.remaining()})
            except Exception as exc:  # 工具失败：幂等读工具可重试，副作用工具转人工
                state = "REFLECT"
                logger.log({"step": step, "state": "REFLECT", "tool": tool.name, "error": str(exc),
                            "budget": budget.remaining()})
                if tool.idempotent and retries.get(step, 0) < max_retries:
                    retries[step] = retries.get(step, 0) + 1
                    # 重试同一步（不推进 step，预算仍扣减）
                    try:
                        budget.charge_tool(token_cost=1)
                        result = tool.fn(**action["args"])
                        observations.append({"tool": tool.name, "args": action["args"], "result": result})
                        state = "OBSERVE"
                        logger.log({"step": step, "state": "OBSERVE", "tool": tool.name,
                                    "result": result, "retry": True, "budget": budget.remaining()})
                    except Exception as exc2:
                        logger.log({"step": step, "state": "FAIL", "reason": str(exc2), "budget": budget.remaining()})
                        state = "FAIL"
                else:
                    state = "FAIL"
                    logger.log({"step": step, "state": "FAIL", "reason": str(exc), "budget": budget.remaining()})
            step += 1
        if state not in ("DONE", "FAIL"):
            state = "FAIL"
        logger.log({"step": step, "state": state, "final": True, "budget": budget.remaining()})
        logger.save()
        return {"task_id": task["id"], "state": state, "answer": answer,
                "tool_calls": budget.tool_calls, "steps": budget.steps,
                "budget_remaining": budget.remaining(), "events": len(logger.events)}