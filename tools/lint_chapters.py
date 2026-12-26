#!/usr/bin/env python3
"""正文质量门禁：检查 67 章模板残留、通配命令、重复段、公式、论文地图与实测引用。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED_H2 = ["定位与先修", "学习目标", "知识点清单", "核心公式与推导", "Lab 规格",
            "常见误区", "习题", "论文地图（v2.3）", "章末验收", "衔接"]


def main() -> int:
    files = sorted((ROOT / "docs/volumes").glob("v*/ch*.md")) + sorted((ROOT / "docs/samples").glob("*.md"))
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    add("chapter_files_67", len(files) == 67, f"found={len(files)}")
    no_template, bad_cmd, dup_goals, dup_ex, dup_mis, empty_map, few_formula, missing_h2 = [], [], [], [], [], [], [], []
    for p in files:
        t = p.read_text(encoding="utf-8")
        rel = p.relative_to(ROOT).as_posix()
        if "本节推导刻意保留" in t or "能识别常见实现错误，并设计最小消融实验定位问题" in t:
            no_template.append(rel)
        if re.search(r"python -m labs\.[A-Za-z0-9_.]+\*", t) or re.search(r"plots/[A-Za-z0-9_./]+\*", t):
            bad_cmd.append(rel)
        for sec, bag in (("学习目标", dup_goals), ("习题", dup_ex), ("常见误区", dup_mis)):
            m = re.search(rf"^## {sec}\n(.*?)(?=^## |\Z)", t, re.M | re.S)
            if not m:
                missing_h2.append(rel + ":" + sec)
                continue
            lines = []
            for ln in m.group(1).splitlines():
                s = ln.strip()
                if not s or s.startswith("###"):
                    continue
                s = re.sub(r"^(\d+\.|[-*])\s*(★+)?\s*", "", s).strip()
                s = re.sub(r"——.*$", "", s).strip()
                if s:
                    lines.append(s)
            if len(lines) != len(set(lines)):
                bag.append(rel)
        mods = re.findall(r"python -m (labs(?:\.[A-Za-z0-9_]+)+)", t)
        if not mods or any(not (ROOT / (m.replace(".", "/") + ".py")).is_file() for m in mods):
            bad_cmd.append(rel)
        core = re.search(r"^## 核心公式与推导\n(.*?)(?=^## |\Z)", t, re.M | re.S)
        if not core or len(re.findall(r"\\\(|\\\[|\$", core.group(1))) < 1:
            few_formula.append(rel)
        if "## 论文地图（v2.3）" not in t:
            empty_map.append(rel)
        else:
            if "### 前沿锚点" in t:
                pm = t.split("## 论文地图（v2.3）", 1)[1].split("### 前沿锚点", 1)[0].strip()
                anchor_ok = "### 前沿锚点（2 条" in t
            else:
                pm = t.split("## 论文地图（v2.3）", 1)[1].split("\n## ", 1)[0].strip()
                anchor_ok = "**前沿锚点" in pm and (
                    len(re.findall(r"`[a-z]+\d{4}", pm)) >= 2
                    or len(re.findall(r"(?m)^\s*-\s*[a-z]+\d{4}", pm)) >= 2
                    or "0 条" in pm or "exempt" in pm
                )
            if len(pm) < 10 or not anchor_ok:
                empty_map.append(rel)
        if "以定稿时可核验来源为准" in t:
            empty_map.append(rel + ":placeholder")
        for h in FIXED_H2:
            if f"## {h}" not in t:
                missing_h2.append(rel + ":" + h)

    add("no_template_residue", not no_template, str(no_template[:5]))
    add("no_wildcard_and_commands_resolve", not bad_cmd, str(bad_cmd[:5]))
    add("no_duplicate_goals_exercises_pitfalls", not (dup_goals or dup_ex or dup_mis),
        f"goals={dup_goals[:3]} ex={dup_ex[:3]} misconceptions={dup_mis[:3]}")
    add("all_chapters_have_formula_markup_and_paper_map", not (few_formula or empty_map),
        f"formula={few_formula[:3]} map={empty_map[:3]}")
    add("all_chapters_have_10_fixed_h2", not missing_h2, str(missing_h2[:5]))
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    passed = sum(ok for _, ok, _ in checks)
    print(f"SUMMARY: {passed}/{len(checks)} checks passed; chapters={len(files)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
