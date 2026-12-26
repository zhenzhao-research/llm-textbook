"""9.5 前沿开放问题：离线阅读卡片模板与校验、三态标签、可证伪问题检查（不联网）。"""
from __future__ import annotations

import re

STATES = ("共识", "争议", "可能被推翻")
UNVERIFIED_MARKERS = ("据悉", "传闻", "网传", "据说", "未经证实", "小道消息")
_OBS_VERBS = ("观测", "测试", "实验", "复现", "评估", "指标", "准确率", "成功率", "通过率", "误差",
              "迁移", "评分", "差距", "越狱率", "得分", "预算")
_DIRECTION_VERBS = ("低于", "高于", "高出", "不再", "下降", "上升", "超过", "失败", "无法", "没有", "消失", "收敛", "归零", "拉开")
_DATE_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def is_falsifiable(statement: str) -> bool:
    """可证伪判断：须写成“若观测到 X，则主张被削弱/推翻”，含条件词与可观测方向词。"""
    if not isinstance(statement, str):
        return False
    s = statement.strip()
    if len(s) < 12:
        return False
    return ("若" in s and "则" in s and any(v in s for v in _OBS_VERBS) and any(v in s for v in _DIRECTION_VERBS))


def _bad_text(text: str) -> str | None:
    for m in UNVERIFIED_MARKERS:
        if m in str(text):
            return m
    return None


def reading_card(title: str, date: str, consensus_state: str, claims: list, evidence: list,
                 falsifier, rationale: str = "", evidence_tier: str = "B") -> dict:
    """构造并校验一张前沿阅读卡片。校验失败抛 ValueError（含字段与原因）。"""
    errors = []
    if not isinstance(title, str) or len(title.strip()) < 4:
        errors.append("title 不能为空且不少于 4 字")
    if not _DATE_RE.match(str(date)):
        errors.append("date 必须为 YYYY-MM（如 2026-12），并据此写核验日期")
    if consensus_state not in STATES:
        errors.append(f"consensus_state 只能是 {STATES} 之一，收到 {consensus_state!r}")
    if not isinstance(claims, list) or not claims:
        errors.append("claims 至少一条")
        claims = []
    for i, c in enumerate(claims):
        if not isinstance(c, str) or len(c.strip()) < 8:
            errors.append(f"claims[{i}] 过短或非字符串")
        elif _bad_text(c):
            errors.append(f"claims[{i}] 含未核实措辞：{_bad_text(c)}")
    if not isinstance(evidence, list) or not evidence:
        errors.append("evidence 至少一条")
        evidence = []
    for i, e in enumerate(evidence):
        if isinstance(e, dict):
            if not e.get("source"):
                errors.append(f"evidence[{i}] 缺 source（可回溯的论文/报告标识）")
            if _bad_text(e):
                errors.append(f"evidence[{i}] 含未核实措辞")
        elif isinstance(e, str):
            if len(e.strip()) < 4:
                errors.append(f"evidence[{i}] 过短")
            if _bad_text(e):
                errors.append(f"evidence[{i}] 含未核实措辞：{_bad_text(e)}")
        else:
            errors.append(f"evidence[{i}] 须为字符串或含 source 的字典")
    if consensus_state == "共识" and len(evidence) < 2:
        errors.append("共识 需要至少两条独立 evidence（多独立工作同设定复现）")
    if isinstance(falsifier, str):
        falsifiers = [falsifier]
    elif isinstance(falsifier, list) and falsifier:
        falsifiers = falsifier
    else:
        errors.append("falsifier 至少一条可证伪陈述")
        falsifiers = []
    for i, f in enumerate(falsifiers):
        if not is_falsifiable(f):
            errors.append(f"falsifier[{i}] 不符合“若观测到 X，则主张被削弱/推翻”的可证伪写法")
    if consensus_state == "可能被推翻" and not str(rationale).strip():
        errors.append("可能被推翻 需要 rationale 说明为何依赖单一数据/未独立复现")
    if errors:
        raise ValueError("; ".join(errors))
    return {"title": title.strip(), "date": str(date), "consensus_state": consensus_state,
            "claims": [c.strip() for c in claims], "evidence": evidence,
            "falsifier": falsifiers, "rationale": str(rationale).strip(),
            "verified_at": f"截至 {date}", "evidence_tier": evidence_tier,
            "review_due": _next_quarter(str(date))}


def _next_quarter(yyyy_mm: str) -> str:
    y, m = [int(v) for v in yyyy_mm.split("-")]
    m2 = m + 3
    if m2 > 12:
        return f"{y + 1:04d}-{m2 - 12:02d}"
    return f"{y:04d}-{m2:02d}"


def format_card_markdown(card: dict, idx: int | None = None) -> str:
    head = f"## {idx}. {card['title']}" if idx is not None else f"## {card['title']}"
    lines = [head, "",
             f"- 核验日期：**{card['verified_at']}** ｜ 状态：**{card['consensus_state']}** ｜ 证据等级：{card['evidence_tier']} ｜ 下次复核：{card['review_due']}",
             "", "**主张**", ""]
    lines += [f"- {c}" for c in card["claims"]]
    lines += ["", "**证据**", ""]
    for e in card["evidence"]:
        if isinstance(e, dict):
            parts = [f"source={e.get('source', '')}"]
            for k in ("setting", "metric", "replication", "date"):
                if e.get(k):
                    parts.append(f"{k}={e[k]}")
            lines.append("- " + "；".join(parts))
        else:
            lines.append(f"- {e}")
    lines += ["", "**可证伪问题**", ""]
    lines += [f"- {f}" for f in card["falsifier"]]
    if card.get("rationale"):
        lines += ["", f"**状态依据**：{card['rationale']}"]
    lines.append("")
    return "\n".join(lines)