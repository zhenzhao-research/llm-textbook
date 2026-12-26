"""6.1 提示与上下文工程：模板渲染、预算裁剪、压缩与规则策略对照。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


class PromptTemplate:
    """极简安全模板：只替换 {slot}，缺失槽位抛错，避免静默漏填。"""

    PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")

    def __init__(self, template: str):
        self.template = template

    def slots(self) -> list[str]:
        return sorted(set(self.PLACEHOLDER.findall(self.template)))

    def render(self, slots: dict[str, Any]) -> str:
        missing = [s for s in self.slots() if s not in slots]
        if missing:
            raise KeyError(f"missing slots: {missing}")
        return self.PLACEHOLDER.sub(lambda m: str(slots[m.group(1)]), self.template)


@dataclass
class ContextCompactor:
    """上下文压缩：去重 -> 保留 system/最近轮次 -> 按预算截断。"""

    budget_chars: int = 240
    keep_recent: int = 3

    def compact(self, turns: list[dict[str, str]], budget_chars: int | None = None) -> dict[str, Any]:
        budget = self.budget_chars if budget_chars is None else budget_chars
        if budget <= 0:
            raise ValueError("budget_chars 必须为正")
        seen: set[str] = set()
        deduped: list[dict[str, str]] = []
        dropped = 0
        for t in turns:
            key = re.sub(r"\s+", " ", t["content"].strip().lower())
            if key and key in seen:
                dropped += 1
                continue
            seen.add(key)
            deduped.append(dict(t))
        # 系统指令始终优先级最高；其余按最近保留，直到预算耗尽
        chosen: list[dict[str, str]] = []
        used = 0
        for t in deduped:
            if t.get("role") == "system":
                chosen.append(t)
                used += len(t["content"])
        for t in reversed(deduped[-self.keep_recent:]):
            if t.get("role") == "system" or t in chosen:
                continue
            if used + len(t["content"]) <= budget:
                chosen.insert(len([c for c in chosen if c.get("role") == "system"]), t)
                used += len(t["content"])
        chosen_ids = {id(t) for t in chosen}
        original_chars = sum(len(t["content"]) for t in turns)
        kept_chars = sum(len(t["content"]) for t in chosen)
        return {
            "kept": chosen,
            "dropped_duplicates": dropped,
            "kept_turns": len(chosen),
            "original_turns": len(turns),
            "original_chars": original_chars,
            "used_chars": kept_chars,
            "compression_ratio": round(kept_chars / max(1, original_chars), 4),
            "order_ok": [t["content"] for t in chosen] == [t["content"] for t in deduped if any(t is c for c in chosen)],
        }


class RulePolicy:
    """离线规则策略：为 prompt 策略对照提供确定性、无 API 的替身。

    注意：它模拟的是“某种提示下规则可用的信息”，数值只用于验证实验管线，
    不能代表真实 LLM 在不同提示模板下的表现。
    """

    @staticmethod
    def answer(sample: dict[str, Any], mode: str) -> str:
        mode = mode.lower()
        if mode == "zero_shot":
            return sample.get("majority_answer", "A")
        if mode == "few_shot":
            # 示例教会“用第一个数与第二个数相加”的格式，但示例数字不同
            return sample.get("few_shot_guess", sample.get("majority_answer", "A"))
        if mode == "cot":
            nums = [int(x) for x in re.findall(r"\d+", sample["context"])]
            if len(nums) >= 2:
                return str(nums[0] + nums[1])
            return sample.get("majority_answer", "A")
        raise ValueError(f"unknown mode: {mode}")


def evaluate_prompts(
    samples: list[dict[str, Any]],
    templates: dict[str, PromptTemplate],
    policy: RulePolicy | type[RulePolicy] = RulePolicy,
) -> dict[str, Any]:
    """在固定样本上评估各模板：准确率与渲染后平均 token 代理（字符数）。"""
    results: dict[str, Any] = {}
    for name, tpl in templates.items():
        correct = 0
        lengths = []
        for s in samples:
            slots = {"context": s["context"], "question": s["question"],
                     "examples": s.get("examples", ""), "answer_format": s.get("answer_format", "")}
            rendered = tpl.render({k: slots.get(k, "") for k in tpl.slots()})
            lengths.append(len(rendered))
            pred = policy.answer(s, name)
            correct += int(str(pred).strip() == str(s["answer"]).strip())
        results[name] = {
            "accuracy": correct / max(1, len(samples)),
            "avg_chars": sum(lengths) / max(1, len(lengths)),
            "n": len(samples),
        }
    return results