"""B68 薄弱章练习册与模拟结果一致性检查。"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs/补充练习册5_薄弱章错题回炉.md"
SIM = ROOT / "docs/validation/simulated"


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_b68_workbook_has_four_sections_and_32_questions():
    text = WORKBOOK.read_text(encoding="utf-8")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    found = {}
    for sec in sections:
        title = sec.splitlines()[0]
        for chap in ("4.4", "5.1", "6.7", "9.2"):
            if title.startswith(chap + " "):
                found[chap] = sec
    assert set(found) == {"4.4", "5.1", "6.7", "9.2"}
    assert all(sec.count("**详解**") == 8 for sec in found.values())
    assert sum(sec.count("**详解**") for sec in found.values()) == 32
    assert {k: cjk(v) for k, v in found.items()} == {
        "4.4": 1496, "5.1": 1505, "6.7": 2051, "9.2": 1962,
    }


def test_b68_full_book_includes_five_workbooks():
    book = (ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md").read_text(encoding="utf-8")
    assert "# 大模型教科书（v2.3-E1）全本阅读版" in book
    assert "**补充练习册 1：薄弱章自测**" in book
    assert "**补充练习册 2：扩面自测**" in book
    assert "**补充练习册 3：错题回炉**" in book
    assert "**补充练习册 4：薄弱章错题回炉**" in book
    assert "**补充练习册 5：薄弱章错题回炉**" in book
    assert "# 补充练习册 1：薄弱章自测详解（3.5 / 4.4 / 5.1 / 6.7）" in book
    assert "# 补充练习册 2：扩面自测详解（0.4 / 5.1（续）/ 8.2 / 9.2）" in book
    assert "# 补充练习册 3：错题回炉自测详解（3.5 / 5.1 / 6.7 / 7.2）" in book
    assert "# 补充练习册 4：薄弱章错题回炉自测详解（0.4 / 1.4 / 3.5 / 8.2）" in book
    assert "# 补充练习册 5：薄弱章错题回炉自测详解（4.4 / 5.1 / 6.7 / 9.2）" in book
    assert "## 4.4 可验证奖励强化学习（RLVR）：错题回炉（8 题）" in book


def test_b68_simulated_readers_and_sensitivity_labelled():
    summary = json.loads((SIM / "B68_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    assert summary["is_simulated"] is True and summary["batch"] == "B68" and summary["n"] == 1000
    assert summary["workbooks"]["b64"]["total_questions"] == 32
    assert summary["workbooks"]["b65"]["total_questions"] == 32
    assert summary["workbooks"]["b66"]["total_questions"] == 32
    assert summary["workbooks"]["b67"]["total_questions"] == 32
    assert summary["workbooks"]["b68"]["total_questions"] == 32
    assert summary["workbooks"]["cumulative_questions"] == 160
    adj = summary["text_adjustments"]
    assert adj["P4"]["b68_new_questions"] == 8 and abs(adj["P4"]["total_difficulty"] - 0.096) < 1e-9
    assert adj["P5"]["b68_new_questions"] == 8 and abs(adj["P5"]["total_difficulty"] - 0.282) < 1e-9
    assert adj["P6"]["b68_new_questions"] == 8 and abs(adj["P6"]["total_difficulty"] - 0.234) < 1e-9
    assert adj["P9"]["b68_new_questions"] == 8 and abs(adj["P9"]["total_difficulty"] - 0.186) < 1e-9
    assert abs(adj["P0"]["total_difficulty"] - 0.096) < 1e-9
    assert abs(adj["P1"]["total_difficulty"] - 0.138) < 1e-9
    assert adj["P2"]["total_difficulty"] == 0.0
    assert abs(adj["P3"]["total_difficulty"] - 0.234) < 1e-9
    assert abs(adj["P7"]["total_difficulty"] - 0.048) < 1e-9
    assert abs(adj["P8"]["total_difficulty"] - 0.186) < 1e-9
    o = summary["overall"]
    assert abs(o["quiz_accuracy_mean"] - 0.8573) < 1e-6
    assert abs(o["composite_5pt_mean"] - 4.0567) < 1e-6
    assert abs(o["recommend_mean_0_10"] - 8.4270) < 1e-6
    sens = summary["sensitivity"]
    assert abs(sens["no_b68_workbook_b67_baseline"]["quiz_accuracy_mean"] - 0.8404) < 1e-6
    assert abs(sens["no_b68_workbook_b67_baseline"]["composite_5pt_mean"] - 4.0365) < 1e-6
    assert abs(sens["no_b68_workbook_b67_baseline"]["recommend_mean"] - 8.3790) < 1e-6
    assert abs(sens["if_cap_0.25"]["quiz_accuracy_mean"] - 0.8548) < 1e-6
    assert abs(sens["if_cap_0.25"]["composite_5pt_mean"] - 4.0525) < 1e-6
    assert abs(sens["if_cap_0.25"]["recommend_mean"] - 8.4210) < 1e-6
    with (SIM / "B68_1000读者试读_模拟数据.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1000 and all(r["is_simulated"] == "true" for r in rows)