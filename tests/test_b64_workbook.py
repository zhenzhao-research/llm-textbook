"""B64 薄弱章自测练习册与模拟结果一致性检查。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs/B64_weak_chapter_workbook.md"
SIM = ROOT / "docs/validation/simulated"


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_b64_workbook_has_four_sections_and_32_questions():
    text = WORKBOOK.read_text(encoding="utf-8")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    found = {}
    for sec in sections:
        title = sec.splitlines()[0]
        for chap in ("3.5", "4.4", "5.1", "6.7"):
            if title.startswith(chap + " "):
                found[chap] = sec
    assert set(found) == {"3.5", "4.4", "5.1", "6.7"}
    assert all(sec.count("**详解**") == 8 for sec in found.values())
    assert sum(sec.count("**详解**") for sec in found.values()) == 32
    assert {k: cjk(v) for k, v in found.items()} == {
        "3.5": 1270, "4.4": 1305, "5.1": 948, "6.7": 1534,
    }


def test_b64_full_book_includes_workbook():
    book = (ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md").read_text(encoding="utf-8")
    assert "# 大模型教科书（v2.3-B72）全本阅读版" in book
    assert "**B64 补充练习册**" in book
    assert "# B64 薄弱章自测详解：3.5 / 4.4 / 5.1 / 6.7" in book
    assert "## 6.7 应用安全与护栏（8 题）" in book


def test_b64_simulated_readers_and_sensitivity_labelled():
    summary = json.loads((SIM / "B64_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    assert summary["is_simulated"] is True and summary["batch"] == "B64" and summary["n"] == 1000
    assert summary["workbook"]["total_questions"] == 32
    adj = summary["text_adjustments"]
    assert adj["P4"]["total_difficulty"] == 0.048
    assert all(abs(adj[p]["total_difficulty"] - 0.138) < 1e-9 for p in ("P3", "P5", "P6"))
    assert all(abs(adj[p]["total_difficulty"] - 0.09) < 1e-9 for p in ("P1", "P8", "P9"))
    o = summary["overall"]
    assert abs(o["quiz_accuracy_mean"] - 0.7810) < 1e-6
    assert abs(o["composite_5pt_mean"] - 3.9735) < 1e-6
    assert abs(o["recommend_mean_0_10"] - 8.2410) < 1e-6
    sens = summary["sensitivity"]
    assert abs(sens["no_workbook_b63_text"]["quiz_accuracy_mean"] - 0.7625) < 1e-6
    assert abs(sens["if_b63_cap_0.09"]["recommend_mean"] - 8.1880) < 1e-6
