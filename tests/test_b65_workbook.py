"""B65 扩面自测练习册与模拟结果一致性检查。"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs/B65_weak_chapter_workbook_2.md"
SIM = ROOT / "docs/validation/simulated"


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_b65_workbook_has_four_sections_and_32_questions():
    text = WORKBOOK.read_text(encoding="utf-8")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    found = {}
    for sec in sections:
        title = sec.splitlines()[0]
        for chap in ("0.4", "5.1", "8.2", "9.2"):
            if title.startswith(chap + " "):
                found[chap] = sec
    assert set(found) == {"0.4", "5.1", "8.2", "9.2"}
    assert all(sec.count("**详解**") == 8 for sec in found.values())
    assert sum(sec.count("**详解**") for sec in found.values()) == 32
    assert {k: cjk(v) for k, v in found.items()} == {
        "0.4": 1243, "5.1": 1124, "8.2": 1502, "9.2": 1771,
    }


def test_b65_full_book_includes_both_workbooks():
    book = (ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md").read_text(encoding="utf-8")
    assert "# 大模型教科书（v2.3-B72）全本阅读版" in book
    assert "**B64 补充练习册**" in book
    assert "**B65 扩面练习册**" in book
    assert "# B64 薄弱章自测详解：3.5 / 4.4 / 5.1 / 6.7" in book
    assert "# B65 扩面自测详解：0.4 / 5.1（续）/ 8.2 / 9.2" in book
    assert "## 0.4 数值计算与资源核算（8 题）" in book
    assert "## 5.1 推理数学与瓶颈（续，8 题）" in book


def test_b65_simulated_readers_and_sensitivity_labelled():
    summary = json.loads((SIM / "B65_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    assert summary["is_simulated"] is True and summary["batch"] == "B65" and summary["n"] == 1000
    assert summary["workbooks"]["b64"]["total_questions"] == 32
    assert summary["workbooks"]["b65"]["total_questions"] == 32
    assert summary["workbooks"]["cumulative_questions"] == 64
    adj = summary["text_adjustments"]
    assert adj["P0"]["b65_new_questions"] == 8 and adj["P0"]["total_difficulty"] == 0.048
    assert adj["P5"]["b65_new_questions"] == 8 and abs(adj["P5"]["total_difficulty"] - 0.186) < 1e-9
    assert all(abs(adj[p]["b65_new_questions"] - 8) < 1e-9 for p in ("P8", "P9"))
    assert all(abs(adj[p]["total_difficulty"] - 0.138) < 1e-9 for p in ("P8", "P9"))
    assert adj["P1"]["total_difficulty"] == 0.09
    assert adj["P2"]["total_difficulty"] == 0.0 and adj["P7"]["total_difficulty"] == 0.0
    o = summary["overall"]
    assert abs(o["quiz_accuracy_mean"] - 0.8016) < 1e-6
    assert abs(o["composite_5pt_mean"] - 3.9956) < 1e-6
    assert abs(o["recommend_mean_0_10"] - 8.2950) < 1e-6
    sens = summary["sensitivity"]
    assert abs(sens["no_b65_workbook_b64_baseline"]["quiz_accuracy_mean"] - 0.7810) < 1e-6
    assert abs(sens["if_b64_cap_0.14"]["recommend_mean"] - 8.2860) < 1e-6
    with (SIM / "B65_1000读者试读_模拟数据.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1000 and all(r["is_simulated"] == "true" for r in rows)