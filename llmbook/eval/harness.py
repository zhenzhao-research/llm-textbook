"""8.3 评测工程：可复现 harness、规则 judge、Cohen's κ、位置偏差与 Pareto 前沿。"""

from __future__ import annotations

from collections import Counter

import numpy as np


def run_eval(dataset: list[dict], responder, seed: int = 0) -> list[dict]:
    """逐条运行评测并记录可复现元数据。responder(item) 返回 str 或 dict。"""
    rows = []
    for i, item in enumerate(dataset):
        out = responder(item)
        if isinstance(out, dict):
            response = out.get("response", out.get("output", ""))
            extra = {k: v for k, v in out.items() if k not in ("response", "output")}
        else:
            response, extra = str(out), {}
        rows.append({
            "id": item.get("id", f"ex-{i:04d}"),
            "index": i,
            "prompt": item.get("prompt", ""),
            "prompt_template": item.get("prompt_template", "plain"),
            "response": response,
            "meta": {"model": item.get("model", "rule-responder"), "temperature": item.get("temperature", 0.0),
                     "data_version": item.get("data_version", "v1"), "seed": seed, **extra},
        })
    return rows


def _score_answer(text: str, rubric: dict) -> float:
    """按 rubric 的关键词维度给单个答案打分；不含任何位置信息。"""
    low = text.lower()
    score = 0.0
    for dim in rubric.get("dimensions", []):
        kws = [k.lower() for k in dim.get("keywords", [])]
        hits = sum(1 for k in kws if k in low)
        frac = hits / len(kws) if kws else 0.0
        score += float(dim.get("weight", 1.0)) * frac
    for bad in rubric.get("penalties", []):
        if bad.lower() in low:
            score -= float(rubric.get("penalty_weight", 0.5))
    return score


def rule_judge(answers: dict, rubric: dict) -> str:
    """规则成对评审：返回 'A'/'B'/'tie'。rubric.first_position_bonus 可模拟位置偏差。"""
    sa = _score_answer(answers.get("a", ""), rubric) + float(rubric.get("first_position_bonus", 0.0))
    sb = _score_answer(answers.get("b", ""), rubric)
    eps = float(rubric.get("tie_eps", 1e-9))
    if sa - sb > eps:
        return "A"
    if sb - sa > eps:
        return "B"
    return "tie"


def cohens_kappa(a: list[str], b: list[str]) -> float:
    """两名评审的 Cohen's κ；单类别退化时一致返回 1，否则 0。"""
    if len(a) != len(b):
        raise ValueError("标签长度不一致")
    n = len(a)
    if n == 0:
        raise ValueError("标签为空")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[c] / n) * (cb[c] / n) for c in set(ca) | set(cb))
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if po > 1 - 1e-12 else 0.0
    return float((po - pe) / (1.0 - pe))


def position_bias(prefer_ab: list[bool], prefer_ba: list[bool]) -> dict:
    """prefer_ab[i]=原顺序下是否偏好 A；prefer_ba[i]=交换后是否仍偏好原 A。
    无位置偏差时两者应一致；flip_rate = 结论翻转比例。首位置胜率合并两轮统计。"""
    if len(prefer_ab) != len(prefer_ba):
        raise ValueError("两组长度需一致")
    n = len(prefer_ab)
    if n == 0:
        raise ValueError("为空")
    flips = sum(bool(x) != bool(y) for x, y in zip(prefer_ab, prefer_ba))
    first_wins = sum(bool(x) for x in prefer_ab) + sum(not bool(y) for y in prefer_ba)
    return {"n": n, "flip_count": flips, "flip_rate": flips / n,
            "first_position_win_rate": first_wins / (2 * n)}


def swap_flip_rate(choices_ab: list[str], choices_ba: list[str]) -> dict:
    """更直接的口径：choices_ab[i]∈{A,B,tie} 为原顺序胜者；choices_ba[i]∈{A,B,tie} 为交换后胜者。
    将交换后的选择映射回内容身份：交换后 'A' ⇒ 原 B 内容胜。内容胜者翻转即位置偏差造成的翻转。"""
    if len(choices_ab) != len(choices_ba):
        raise ValueError("长度需一致")
    both_decisive = flips = ties_both = 0
    for c1, c2 in zip(choices_ab, choices_ba):
        m2 = {"A": "B", "B": "A", "tie": "tie"}[c2]
        if c1 == "tie" or c2 == "tie":
            ties_both += 1
            continue
        both_decisive += 1
        if c1 != m2:
            flips += 1
    return {"n": len(choices_ab), "decisive_pairs": both_decisive, "flip_count": flips,
            "flip_rate": flips / both_decisive if both_decisive else 0.0,
            "tie_pairs": ties_both}


def pareto_front(effect: list[float], cost: list[float]) -> list[int]:
    """最大化 effect、最小化 cost 的非支配前沿，按 cost 升序返回索引。"""
    if len(effect) != len(cost):
        raise ValueError("effect/cost 长度需一致")
    idx = []
    for i in range(len(effect)):
        dominated = False
        for j in range(len(effect)):
            if i == j:
                continue
            if effect[j] >= effect[i] and cost[j] <= cost[i] and (effect[j] > effect[i] or cost[j] < cost[i]):
                dominated = True
                break
        if not dominated:
            idx.append(i)
    return sorted(idx, key=lambda i: (cost[i], -effect[i]))