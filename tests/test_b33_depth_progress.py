"""B33 深度扩写进度：卷 9 六章达到 8000 中文字符，保留结构、实测读数与引用。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [f"docs/volumes/v09/ch0{i}.md" for i in range(1, 7)]
LABS = [
    "labs.v09.ch01_risk",
    "labs.v09.ch02_adversarial",
    "labs.v09.ch03_codesandbox",
    "labs.v09.ch04_science",
    "labs.v09.ch05_frontier",
    "labs.v09.ch06_repro",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_volume9_expanded_chapters_are_deep_enough():
    for i, rel in enumerate(EXPANDED, start=1):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "v2.3 修订正文（B30）" in t, rel
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "### 实测读数与断言" in t
        assert "### 前沿锚点（2 条" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert re.search(rf"`outputs/v09/ch0{i}[^`]*\.json`", t), rel
        assert f"python -m {LABS[i - 1]}" in t, rel
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel
        assert t.count("**详解**：") == 10, rel


def test_v09_outputs_and_specific_metrics_match_handwritten_claims():
    ch03 = json.loads((ROOT / "outputs/v09/ch03.json").read_text(encoding="utf-8"))
    assert ch03["pass_at_1"] == 0.545 and ch03["pass_at_10"] == 0.95
    assert ch03["failure_breakdown"] == {
        "passed": 109,
        "failed": 30,
        "timeout": 25,
        "crash": 20,
        "network_blocked": 16,
        "forbidden": 0,
    }
    ch05 = json.loads((ROOT / "outputs/v09/ch05.json").read_text(encoding="utf-8"))
    assert ch05["status_summary"] == {"共识": 1, "争议": 4, "可能被推翻": 3}
    assert len(ch05["cards"]) == 8
    assert len(ch05["falsifiable_questions"]) == 8
    ch06 = json.loads((ROOT / "outputs/v09/ch06.json").read_text(encoding="utf-8"))
    assert ch06["repro"]["abs_diff"] == {"pass_at_1": 0.0, "pass_at_10": 0.0}
    assert ch06["repro"]["per_problem_match"] == 20
    assert ch06["repro"]["status_match"] == 20
    assert ch06["ablation"]["flipped"] == 16
    assert ch06["ablation"]["changed_problems"] == 12
    assert ch06["self_review"]["mean_score"] == 3.8
    for i in range(1, 7):
        data = json.loads((ROOT / f"outputs/v09/ch{i:02d}.json").read_text(encoding="utf-8"))
        assert all(a["passed"] for a in data["assertions"]), i
        body = (ROOT / f"docs/volumes/v09/ch{i:02d}.md").read_text(encoding="utf-8")
        assert f"`{data['runtime_sec']}` 秒" in body or f"`{data['runtime_sec']:.3f}` 秒" in body, i