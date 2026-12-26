"""B31 深度扩写进度：卷 7 六章达到 8000 中文字符，保留结构、实测读数与引用。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [f"docs/volumes/v07/ch0{i}.md" for i in range(1, 7)]
LABS = [
    "labs.v07.ch01_vision",
    "labs.v07.ch02_architecture",
    "labs.v07.ch03_diffusion",
    "labs.v07.ch04_generation",
    "labs.v07.ch05_audio",
    "labs.v07.ch06_eval_safety",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_volume7_expanded_chapters_are_deep_enough():
    for i, rel in enumerate(EXPANDED, start=1):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "v2.3 修订正文（B30）" in t, rel
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "### 实测读数与断言" in t
        assert "### 前沿锚点（2 条" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert re.search(rf"`outputs/v07/ch0{i}[^`]*\.json`", t), rel
        assert f"python -m {LABS[i - 1]}" in t, rel
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel