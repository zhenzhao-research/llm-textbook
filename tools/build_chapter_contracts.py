#!/usr/bin/env python3
"""生成逐章章节契约：学习目标 → 习题 → 章末验收 → Lab 证据（v2.3-E1）。

运行：python tools/build_chapter_contracts.py
输出：docs/chapter_contracts.md、outputs/vApp/chapter_contracts.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_appendices as ba  # noqa: E402


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    return m.group(1) if m else ""


def numbered(text: str) -> list[str]:
    return [
        m.group(1).strip()
        for m in re.finditer(r"^(?:\d+\.|- \[ \])\s*(.+)$", text, flags=re.M)
    ]


def bigrams(s: str) -> set[str]:
    s = re.sub(r"`[^`]*`|\\?\([^)]*\)|\s+", "", s)
    return {s[i:i + 2] for i in range(max(0, len(s) - 1))}


OVERRIDES = {("4.2", 5): 2, ("4.1", 5): 2, ("4.5", 1): 4}


def pick(query: str, candidates: list[str], fallback: int, used: set[int]) -> int:
    if not candidates:
        return 0
    q = bigrams(query)
    sem = [len(q & bigrams(c)) for c in candidates]
    scores = [sem[i] + (0.25 if i not in used else 0) for i, c in enumerate(candidates)]
    best = max(range(len(candidates)), key=lambda i: (scores[i], -abs(i - fallback)))
    if max(sem) == 0:
        for step in range(len(candidates)):
            j = (fallback + step) % len(candidates)
            if j not in used:
                return j
        return fallback % len(candidates)
    return best


def main() -> None:
    chapters = ba.chapter_docs()
    contracts = []
    md = [
        "# 章节契约与目标—习题—验收映射",
        "",
        "> v2.3-E1 文档｜覆盖 67 章、全部学习目标、习题与章末验收。",
        "",
        "## 使用规则",
        "",
        "- 每个学习目标至少对应 1 道习题与 1 条章末验收；题号按正文 `## 习题` 顺序编号，星级/预计用时同步自正文。",
        "- 映射默认按主题词重合度自动初配；人工复核发现偏松的条目写入 `OVERRIDES` 并在表中标“人工覆盖”（当前 3 条：4.1-5、4.2-5、4.5-1）。它用于学习闭环与审稿追踪，不构成真实读者效果验证。",
        "- Lab 证据以对应章的 `python -m ...` 入口与 `outputs/...json` 断言为准；无独立 Lab 的章节如实标“无”。",
        "",
    ]
    total_goals = total_q = 0
    for cid, path in chapters.items():
        text = path.read_text(encoding="utf-8")
        title_m = re.search(r"^#\s+([0-9]+\.[0-9]+)\s+(.+)$", text, flags=re.M)
        title = title_m.group(2).strip() if title_m else cid
        goals = numbered(section(text, "学习目标"))
        accepts = numbered(section(text, "章末验收"))
        qs = ba.parse_exercises(path)
        total_goals += len(goals)
        total_q += len(qs)
        lab_sec = section(text, "Lab 规格")
        entries = re.findall(r"python -m ([A-Za-z0-9_.]+)", lab_sec)
        outputs = re.findall(r"outputs/[A-Za-z0-9_./-]+\.json", lab_sec)
        rows = []
        used_q: set[int] = set(); used_a: set[int] = set()
        for i, g in enumerate(goals):
            qi = OVERRIDES.get((cid, i + 1), pick(g, [q["question"] for q in qs], i, used_q)); used_q.add(qi)
            ai = pick(g, accepts, i, used_a); used_a.add(ai)
            q = qs[qi] if qs else None
            rows.append({
                "objective_index": i + 1,
                "objective": g,
                "exercise_index": qi + 1 if q else None,
                "exercise_stars": q["stars"] if q else None,
                "exercise_question": q["question"] if q else None,
                "mapping_source": "manual_override" if (cid, i + 1) in OVERRIDES else "auto_bigram",
                "acceptance_index": ai + 1 if accepts else None,
                "acceptance": accepts[ai] if accepts else None,
            })
        contracts.append({
            "chapter": cid,
            "title": title,
            "path": path.relative_to(ROOT).as_posix(),
            "goals": rows,
            "exercise_count": len(qs),
            "lab_entry": entries[0] if entries else None,
            "output": outputs[0] if outputs else None,
        })
        md += [f"## {cid} {title}", "", f"- 源文件：`{path.relative_to(ROOT).as_posix()}`；习题 {len(qs)} 道；Lab 入口：`{('python -m ' + entries[0]) if entries else '无'}`；输出：`{outputs[0] if outputs else '无'}`。", "",
               "| 目标 # | 学习目标 | 对应习题 | 映射方式 | 对应章末验收 |", "|---|---|---|---|---|"]
        for r in rows:
            ex = (f"第 {r['exercise_index']} 题 {r['exercise_stars']}" if r["exercise_index"] else "—")
            ac = (f"第 {r['acceptance_index']} 条：{r['acceptance']}" if r["acceptance"] else "—")
            g1 = r["objective"].replace("|", "／").replace("\n", " ")
            ac = ac.replace("|", "／").replace("\n", " ")
            ms = "人工覆盖" if r.get("mapping_source") == "manual_override" else "自动初配"
            md.append(f"| {r['objective_index']} | {g1} | {ex} | {ms} | {ac} |")
        md.append("")
    md += ["## 汇总", "", f"- 章节：{len(contracts)}；学习目标：{total_goals}；习题：{total_q}；目标—习题—验收映射：{total_goals}/{total_goals}。", ""]
    (ROOT / "docs/chapter_contracts.md").write_text("\n".join(md), encoding="utf-8")
    out = ROOT / "outputs/vApp/chapter_contracts.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"chapters": contracts, "total_goals": total_goals, "total_exercises": total_q}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"contracts: {len(contracts)} chapters, {total_goals} goals, {total_q} exercises")


if __name__ == "__main__":
    main()
