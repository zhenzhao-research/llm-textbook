"""B32 深度扩写进度：卷 8 六章达到 8000 中文字符，保留结构、实测读数与引用。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [f"docs/volumes/v08/ch0{i}.md" for i in range(2, 8)]
LABS = [
    "labs.v08.ch02_stats",
    "labs.v08.ch03_harness",
    "labs.v08.ch04_interp",
    "labs.v08.ch05_redteam",
    "labs.v08.ch06_privacy",
    "labs.v08.ch07_uncertainty",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_volume8_expanded_chapters_are_deep_enough():
    for i, rel in enumerate(EXPANDED, start=2):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "v2.3 修订正文（B30）" in t, rel
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "### 实测读数与断言" in t
        assert "### 前沿锚点（2 条" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert re.search(rf"`outputs/v08/ch0{i}[^`]*\.json`", t), rel
        assert f"python -m {LABS[i - 2]}" in t, rel
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel


def test_v08_ch03_position_bias_mapping_fixed():
    data = json.loads((ROOT / "outputs/v08/ch03.json").read_text(encoding="utf-8"))
    bias = data["metrics"]["position_bias"]
    assert bias["flip_count"] == 50
    assert abs(bias["flip_rate"] - 0.625) < 1e-9
    assert abs(bias["first_position_win_rate"] - 0.8125) < 1e-9
    body = (ROOT / "docs/volumes/v08/ch03.md").read_text(encoding="utf-8")
    assert "0.625" in body and "0.8125" in body
    assert "0.375" not in body or "原" in body