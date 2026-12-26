"""B71 薄弱章练习册与模拟结果一致性检查。"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs/补充练习册8_薄弱章错题回炉.md"
SIM = ROOT / "docs/validation/simulated"


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_b71_workbook_has_four_sections_and_32_questions():
    text = WORKBOOK.read_text(encoding="utf-8")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    found = {}
    for sec in sections:
        title = sec.splitlines()[0]
        for chap in ("9.2", "4.4", "1.4", "7.2"):
            if title.startswith(chap + " "):
                found[chap] = sec
    assert set(found) == {"9.2", "4.4", "1.4", "7.2"}
    assert all(sec.count("**详解**") == 8 for sec in found.values())
    assert sum(sec.count("**详解**") for sec in found.values()) == 32
    assert {k: cjk(v) for k, v in found.items()} == {
        "9.2": 1941, "4.4": 1833, "1.4": 1792, "7.2": 2182,
    }


def test_b71_full_book_includes_eight_workbooks():
    book = (ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md").read_text(encoding="utf-8")
    assert "# 大模型教科书（v2.3-E1）全本阅读版" in book
    assert "**补充练习册 1：薄弱章自测**" in book
    assert "**补充练习册 2：扩面自测**" in book
    assert "**补充练习册 3：错题回炉**" in book
    assert "**补充练习册 4：薄弱章错题回炉**" in book
    assert "**补充练习册 5：薄弱章错题回炉**" in book
    assert "**补充练习册 6：薄弱章错题回炉**" in book
    assert "**补充练习册 7：薄弱章错题回炉**" in book
    assert "**补充练习册 8：薄弱章错题回炉**" in book
    assert "# 补充练习册 1：薄弱章自测详解（3.5 / 4.4 / 5.1 / 6.7）" in book
    assert "# 补充练习册 2：扩面自测详解（0.4 / 5.1（续）/ 8.2 / 9.2）" in book
    assert "# 补充练习册 3：错题回炉自测详解（3.5 / 5.1 / 6.7 / 7.2）" in book
    assert "# 补充练习册 4：薄弱章错题回炉自测详解（0.4 / 1.4 / 3.5 / 8.2）" in book
    assert "# 补充练习册 5：薄弱章错题回炉自测详解（4.4 / 5.1 / 6.7 / 9.2）" in book
    assert "# 补充练习册 6：薄弱章错题回炉自测详解（7.2 / 1.4 / 2.1 / 3.5）" in book
    assert "# 补充练习册 7：薄弱章错题回炉自测详解（8.2 / 0.4 / 6.7 / 5.1）" in book
    assert "# 补充练习册 8：薄弱章错题回炉自测详解（9.2 / 4.4 / 1.4 / 7.2）" in book
    assert "## 7.2 多模态大模型架构：错题回炉（8 题）" in book


def test_b71_simulated_readers_and_sensitivity_labelled():
    summary = json.loads((SIM / "B71_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    assert summary["is_simulated"] is True and summary["batch"] == "B71" and summary["n"] == 1000
    assert all(summary["workbooks"][k]["total_questions"] == 32 for k in ("b64", "b65", "b66", "b67", "b68", "b69", "b70", "b71"))
    assert summary["workbooks"]["cumulative_questions"] == 256
    adj = summary["text_adjustments"]
    assert adj["P9"]["b71_new_questions"] == 8 and abs(adj["P9"]["total_difficulty"] - 0.234) < 1e-9
    assert adj["P4"]["b71_new_questions"] == 8 and abs(adj["P4"]["total_difficulty"] - 0.144) < 1e-9
    assert adj["P1"]["b71_new_questions"] == 8 and abs(adj["P1"]["total_difficulty"] - 0.234) < 1e-9
    assert adj["P7"]["b71_new_questions"] == 8 and abs(adj["P7"]["total_difficulty"] - 0.144) < 1e-9
    assert adj["P5"]["b71_new_questions"] == 0 and abs(adj["P5"]["total_difficulty"] - 0.300) < 1e-9
    assert all(adj[p]["cumulative_cap_applied"] is False for p in adj)
    for p, total in {"P0": 0.144, "P2": 0.048, "P3": 0.282, "P6": 0.282, "P8": 0.234}.items():
        assert abs(adj[p]["total_difficulty"] - total) < 1e-9
    o = summary["overall"]
    assert abs(o["quiz_accuracy_mean"] - 0.8953) < 1e-6
    assert abs(o["composite_5pt_mean"] - 4.1159) < 1e-6
    assert abs(o["recommend_mean_0_10"] - 8.5470) < 1e-6
    sens = summary["sensitivity"]
    assert abs(sens["no_b71_workbook_b70_baseline"]["quiz_accuracy_mean"] - 0.8856) < 1e-6
    assert abs(sens["no_b71_workbook_b70_baseline"]["composite_5pt_mean"] - 4.0970) < 1e-6
    assert abs(sens["no_b71_workbook_b70_baseline"]["recommend_mean"] - 8.5110) < 1e-6
    assert abs(sens["if_no_cumulative_cap"]["quiz_accuracy_mean"] - 0.8953) < 1e-6
    with (SIM / "B71_1000读者试读_模拟数据.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1000 and all(r["is_simulated"] == "true" for r in rows)
