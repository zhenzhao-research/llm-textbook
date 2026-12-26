#!/usr/bin/env python3
"""按当前仓库实际文件重新生成 docs/PACKAGE_MAP.md（B72）。"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_appendices as ba  # noqa: E402


def main() -> None:
    chapters = ba.chapter_docs()
    code_map = json.loads((ROOT / "frontier/code_map.json").read_text(encoding="utf-8"))
    counts = {
        "volumes": len(glob.glob(str(ROOT / "docs/volumes/v*/ch*.md"))),
        "samples": len(glob.glob(str(ROOT / "docs/samples/*.md"))),
        "appendices": len(glob.glob(str(ROOT / "docs/appendices/*.md"))),
        "llmbook_subpkgs": len([p for p in (ROOT / "llmbook").iterdir() if p.is_dir() and p.name != "__pycache__"]),
        "llmbook_py": len(glob.glob(str(ROOT / "llmbook/**/*.py"), recursive=True)),
        "labs_py": len(glob.glob(str(ROOT / "labs/**/*.py"), recursive=True)),
        "chapter_labs": len(glob.glob(str(ROOT / "labs/v[0-9][0-9]/ch*.py"))),
        "projects": len(glob.glob(str(ROOT / "projects/*/run_project.py"))) + 1,
        "tests": len(glob.glob(str(ROOT / "tests/test_*.py"))),
        "json": len(glob.glob(str(ROOT / "outputs/**/*.json"), recursive=True)),
        "svg": len(glob.glob(str(ROOT / "plots/*.svg"))),
        "tools": len(glob.glob(str(ROOT / "tools/*.py"))),
        "bib": len(re.findall(r"^@", (ROOT / "papers/bibliography.bib").read_text(encoding="utf-8"), flags=re.M)),
    }
    md = [
        "# 包与文件地图（v2.3-B72）",
        "",
        "> 由 `python tools/build_package_map.py` 按仓库当前文件自动生成。历史 B0–B25 的目录树以本节为准，不再保留过期快照。",
        "",
        "## 实际规模",
        "",
        "| 项 | 数量 | 位置 |",
        "|---|---:|---|",
        f"| 正式章 + 样章 | {counts['volumes'] + counts['samples']}（{counts['volumes']} + {counts['samples']}） | `docs/volumes/v00–v09/`、`docs/samples/` |",
        f"| 附录 | {counts['appendices']} 个 Markdown（A–J，H 拆 H1/H2） | `docs/appendices/` |",
        f"| 代码库 | {counts['llmbook_subpkgs']} 个子包 / {counts['llmbook_py']} 个 .py | `llmbook/` |",
        f"| Labs | {counts['labs_py']} 个 .py（含 {counts['chapter_labs']} 个章 Lab；4.4 双 Lab） | `labs/` |",
        f"| 卷末项目 | {counts['projects']} 个入口（9 个 projects 目录 + 卷 0 `labs/v0/project_mlp.py`） | `projects/`、`labs/v0/` |",
        f"| 测试文件 | {counts['tests']} 个 `test_*.py` | `tests/` |",
        f"| 输出 JSON | {counts['json']} 个（含章节 Lab、前沿试点、附录/复现/审计） | `outputs/` |",
        f"| 插图 | {counts['svg']} 个 SVG | `plots/` |",
        f"| 工具脚本 | {counts['tools']} 个 | `tools/` |",
        f"| 文献库 | {counts['bib']} 条 BibTeX | `papers/bibliography.bib` |",
        f"| 前沿锚点 | 134 条 / 133 篇唯一作品 | `frontier/anchors.yaml`、`docs/appendices/B_paper_map.md` |",
        "| 审稿包 | round_01–round_19（全部为模拟审稿，最新 round_19 审 GitHub 发布结构；B72-E1 正文未改） | `review/` |",
        "",
        "## 顶层文件",
        "",
        "```",
        "llm-textbook/",
        "├── README.md                  GitHub 首页与快速开始",
        "├── book/                      全本阅读版 Markdown（E1 正文）",
        "├── publication/               E1 排版构建脚本、模板与图 PNG",
        "├── reports/                   B0–B72 历史批次报告（55 份）",
        "├── LICENSE / NOTICE / LICENSES/  正文 CC BY-NC-SA 4.0、代码 MIT、第三方数据各自许可",
        "├── CHANGELOG.md               版本记录（含 B58 大修、B59 修订、B60–B72 增补、教学补强与语言修订）",
        "├── CONTRIBUTING.md            勘误与贡献流程\n├── AI_GENERATION_DISCLOSURE.md AI 辅助生成与审阅披露",
        "├── .github/ISSUE_TEMPLATE/    勘误 Issue 模板",
        "├── pyproject.toml / requirements-lock.txt  依赖与锁定",
        "├── docs/                      正文、B64/B65/B66/B67/B68/B69/B70/B71 练习册、附录、教师用书、章节契约、规范与审稿说明",
        "├── llmbook/                   16 个子包的可复用 CPU 参考实现",
        "├── labs/                      章节 Lab 与前沿/公开数据试点",
        "├── projects/                  卷末项目（v01–v09，卷 0 在 labs/v0）",
        f"├── tests/                     {counts['tests']} 个测试文件",
        f"├── outputs/                   {counts['json']} 个 JSON 证据",
        "├── plots/                     76 个 SVG（正文已嵌图）",
        "├── frontier/                  134 条锚点台账、分诊与逐卷快照",
        "├── data/open/                 公开数据与数据卡（许可各自独立）",
        "├── review/round_01–round_19  教材审稿团十九轮模拟审稿包（全部为模拟）",
        "├── legal/round_01            外部顶级法务团队模拟审阅包（非真实律师、非法律意见）",
        "└── logs/                      历史运行日志",
        "```",
        "",
        "## 章 → 代码 → Lab → 产物（67 章）",
        "",
        "| 章 | 正文 | 核心模块 | Lab 入口 | 输出 JSON / 图 |",
        "|---|---|---|---|---|",
    ]
    for cid, path in chapters.items():
        text = path.read_text(encoding="utf-8")
        lab_sec = re.search(r"^## Lab 规格[^\n]*\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
        labtxt = lab_sec.group(1) if lab_sec else ""
        cmds = sorted(set(re.findall(r"python -m ([A-Za-z0-9_.]+)", labtxt)))
        outs = sorted(set(re.findall(r"outputs/[A-Za-z0-9_./-]+\.json", labtxt)))
        figs = []
        for s in re.findall(r"plots/([A-Za-z0-9_]+)\.svg", text):
            if s not in figs:
                figs.append(s)
        mods = code_map.get(cid, "")
        if not mods:
            m = re.search(r"对应代码\s+([^｜\n]+)", text)
            mods = m.group(1).strip() if m else "—"
        md.append(
            f"| {cid} | `{path.relative_to(ROOT).as_posix()}` | {mods.replace('|', '／')} | "
            f"{('、'.join('`python -m ' + c + '`' for c in cmds) or '—')} | "
            f"{('、'.join('`' + o + '`' for o in outs) or '—')}；"
            f"{('、'.join('`plots/' + f + '.svg`' for f in figs) or '无图')} |"
        )
    md += [
        "",
        "## 文档入口",
        "",
        "- 前言与阅读指南：`docs/00_front_matter.md`",
        "- 章节契约：`docs/chapter_contracts.md`（360 条目标映射，JSON 在 `outputs/vApp/chapter_contracts.json`）",
        "- 教师用书：`docs/teacher_guide.md`（45/90 分钟、PPT、提问、组卷、模拟试讲）",
        "- 图表索引：`docs/figures_index.md`（76/76 张 SVG 的 alt/图注核对）",
        "- 写作规范：`docs/STYLEGUIDE.md`（v2.3-B72，与当前实际口径对齐）",
        "- 符号表：`docs/SYMBOLS.md`（v2.3-B72）",
        "- 勘误：`docs/V2.3.1_ERRATA.md`（历史文件名保留，追加至 B72 E34–E55）",
        "- 审查记录：`review/round_19/review_pack.md`（当前，模拟审稿）；`legal/round_01/legal_review_report.md`（模拟法务，不构成法律意见）",
        "",
        "## 依赖与运行环境",
        "",
        "- Python 3.12.11（`requires-python >=3.12,<3.13`）；numpy 2.5.5、scipy 1.17.1、matplotlib 3.11.0、torch 2.16.0（CPU）、pytest 9.2.0、PyYAML 6.0.3、sympy 1.14.0、pandas 2.2.3、scikit-learn 1.10.0、transformers 4.57.6、peft 0.22.0、huggingface_hub 0.36.0、safetensors 0.8.0、tokenizers 0.22.2、pyarrow 27.0.0；锁定见 `requirements-lock.txt` 与 `pyproject.toml`。可选 `playwright`+Chromium 仅用于 `publication/convert_svgs.py`。",
        "- 不需要 GPU、不需要网络；需要公开数据的 Lab 仅使用 `data/open/` 已登记的本地数据或用户缓存模型，模型权重不进仓库。",
        "- 复现口径：同一台云主机、同一依赖版本、固定 seed 下稳定；跨机器/跨 torch/CPU 版本按用户口径忽略。",
    ]
    (ROOT / "docs/PACKAGE_MAP.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("wrote docs/PACKAGE_MAP.md", counts)


if __name__ == "__main__":
    main()
