"""B30 深度扩写进度：卷 6 七章达到 8000 中文字符，保留结构、实测读数与引用。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [f"docs/volumes/v06/ch0{i}.md" for i in range(1, 8)]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_volume6_expanded_chapters_are_deep_enough():
    for rel in EXPANDED:
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "v2.3 修订正文（B30）" in t, rel
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "### 实测读数与断言" in t
        assert "### 前沿锚点（2 条" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert re.search(r"`outputs/v06/ch0[1-7][^`]*\.json`", t), rel
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
