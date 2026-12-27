"""章节修订质量门禁：禁止模板残留、通配命令、重复目标/习题、占位引用与空论文地图。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOL_FILES = sorted((ROOT / "docs/volumes").glob("v*/ch*.md"))
SAMPLE_FILES = sorted((ROOT / "docs/samples").glob("*.md"))
ALL_FILES = VOL_FILES + SAMPLE_FILES


def _chapter_files():
    return [p for p in ALL_FILES if p.is_file()]


def test_no_template_or_placeholder_residue():
    for p in _chapter_files():
        t = p.read_text(encoding="utf-8")
        assert "本节推导刻意保留" not in t, p
        assert "能识别常见实现错误，并设计最小消融实验定位问题" not in t, p
        assert "以定稿时可核验来源为准" not in t, p
        assert not re.search(r"python -m labs\.[A-Za-z0-9_.]+\*", t), p
        assert not re.search(r"plots/[A-Za-z0-9_./]+\*", t), p


def test_every_lab_command_resolves_to_existing_module():
    files = _chapter_files()
    assert len(files) == 67
    for p in files:
        t = p.read_text(encoding="utf-8")
        mods = re.findall(r"python -m (labs(?:\.[A-Za-z0-9_]+)+)", t)
        assert mods, f"missing lab command: {p}"
        for m in mods:
            assert (ROOT / (m.replace(".", "/") + ".py")).is_file(), (p, m)


def test_learning_goals_exercises_and_pitfalls_have_no_duplicates():
    for p in _chapter_files():
        t = p.read_text(encoding="utf-8")
        for sec in ("学习目标", "习题", "常见误区"):
            m = re.search(rf"^## {sec}\n(.*?)(?=^## |\Z)", t, re.M | re.S)
            assert m, (p, sec)
            lines = []
            for ln in m.group(1).splitlines():
                s = ln.strip()
                if not s or s.startswith("###"):
                    continue
                s = re.sub(r"^(\d+\.|[-*])\s*(★+)?\s*", "", s).strip()
                s = re.sub(r"——.*$", "", s).strip()
                if s:
                    lines.append(s)
            assert len(lines) == len(set(lines)), (p, sec, [x for x in lines if lines.count(x) > 1])


def test_revised_chapters_have_full_teaching_parts_and_measured_numbers():
    revised = [p for p in VOL_FILES if "v2.3 修订正文" in p.read_text(encoding="utf-8")]
    assert len(revised) == 42, len(revised)
    for p in revised:
        t = p.read_text(encoding="utf-8")
        goals = re.search(r"^## 学习目标\n(.*?)(?=^## |\Z)", t, re.M | re.S).group(1)
        assert len([l for l in goals.splitlines() if re.match(r"^\d+\.", l.strip())]) >= 4, p
        ex = re.search(r"^## 习题\n(.*?)(?=^## |\Z)", t, re.M | re.S).group(1)
        assert len([l for l in ex.splitlines() if re.match(r"^\s*(?:-|\d+\.)\s*★", l)]) >= 6, p
        assert "### 实测读数与断言" in t, p
        assert "### 前沿锚点（2 条" in t, p
        assert "### 前沿锚点" in t and "`" in t.split("### 前沿锚点")[1][:300], p
        assert "**输出文件**：" in t and "**图表**：" in t, p
        # 论文地图不能为空
        pm = t.split("## 论文地图（v2.3）", 1)[1].split("### 前沿锚点", 1)[0].strip()
        assert len(pm) >= 10, p
        # 实测 JSON 应存在并被正文引用
        assert re.search(r"`outputs/v\d\d/ch\d\d[^`]*\.json`", t), p


def test_anchor_metadata_and_dependencies_are_consistent():
    meta = json.loads((ROOT / "outputs/vApp/appendices.json").read_text(encoding="utf-8"))
    assert meta["anchors"] == 134 and meta["unique_works"] == 133
    assert meta["bib_entries"] == 133 and meta["duplicate_works"] == 0
    assert "sympy" in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    readme = (ROOT / "docs/README_DETAILED.md").read_text(encoding="utf-8")
    assert "pip install" in readme and "sympy" in readme


def test_package_version_matches_pyproject():
    import tomllib
    import llmbook
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert llmbook.__version__ == project["project"]["version"] == "2.3.1"


def test_generated_reading_docs_are_not_sentence_truncated():
    teacher = (ROOT / "docs/teacher_guide.md").read_text(encoding="utf-8")
    assert "…" not in teacher
    answers = (ROOT / "docs/appendices/D_exercise_answers.md").read_text(encoding="utf-8")
    assert not re.search(r"…\s*\|\s*$", answers, re.M)
    assert "90 篇？实际" not in answers
    assert "21 题？不" not in answers
