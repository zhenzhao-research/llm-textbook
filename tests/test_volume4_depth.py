"""B27 深度扩写进度：卷 4 七章（含 4.4 样章）达到 8000 中文字符且保持章节结构。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [
    "docs/volumes/v04/ch01.md", "docs/volumes/v04/ch02.md", "docs/volumes/v04/ch03.md",
    "docs/samples/v04_ch04_rlvr.md", "docs/volumes/v04/ch05.md",
    "docs/volumes/v04/ch06.md", "docs/volumes/v04/ch07.md", "docs/volumes/v04/ch08.md",
]

def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))

def test_expanded_chapters_are_deep_enough():
    for rel in EXPANDED:
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert ("### 实测读数与断言" in t) or ("实测结果" in t and "判读" in t)
