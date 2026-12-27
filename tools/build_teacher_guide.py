#!/usr/bin/env python3
"""生成教师用书：45/90 分钟课堂切分、PPT 骨架、提问、作业、评分标准与模拟试讲记录。

运行：python tools/build_teacher_guide.py
输出：docs/teacher_guide.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_appendices as ba  # noqa: E402


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    return m.group(1) if m else ""


def numbered(text: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(r"^\d+\.\s*(.+)$", text, flags=re.M)]


def bullets(text: str) -> list[str]:
    return [re.sub(r"^[-*]\s*", "", x).strip() for x in text.splitlines() if re.match(r"^\s*[-*]\s+\S", x)]


SENTENCE_RE = re.compile(r"[^。！？]+[。！？]?")


def clip(s: str, n: int = 70) -> str:
    """返回完整句子组成的前缀；不从小数、公式或半句话中间截断。"""
    s = re.sub(r"\s+", " ", s).strip().replace("|", "／")
    if len(s) <= n:
        return s
    out = ""
    for m in SENTENCE_RE.finditer(s):
        sent = m.group(0).strip()
        if out and len(out) + len(sent) > n:
            break
        out += sent
        if len(out) >= n:
            break
    return out or s


def main() -> None:
    chapters = ba.chapter_docs()
    md = [
        "# 教师用书（v2.3-E1）",
        "",
        "> 适用范围：67 章正文 + 10 个卷末项目。教师用书与正文同步版本；课堂切分、PPT 骨架、提问、作业与评分标准均为可调整的教学建议。",
        "",
        "## 1. 使用说明",
        "",
        "- 每章按 45 分钟或 90 分钟两种切分给出；45 分钟适合单次课，90 分钟适合“讲授 + Lab + 讨论”连堂。",
        "- PPT 骨架可直接复制到幻灯片大纲；每页 1 个要点，图用 `plots/` 下对应 SVG，公式保留 LaTeX。",
        "- 作业按星级分层：★ 必做、★★ 选做 1–2 题、★★★ 综合题 1 题（可作小组作业）。",
        "- 评分标准四维各 25 分：概念与假设、推导与公式、实验与复现、边界与验证；只写结论不超过 40%。",
        "- **试讲记录为模拟**（`is_simulated=true`），不是真人教师试讲，也不构成教学效果实证。",
        "",
        "## 2. 45/90 分钟通用模板",
        "",
        "| 环节 | 45 分钟 | 90 分钟 | 教师动作 | 学生动作 |",
        "|---|---:|---:|---|---|",
        "| 导入与先修 | 5 | 5 | 用误区/问题引入，点名先修概念 | 回答先修小测 |",
        "| 核心讲授 | 15 | 25 | 讲 2–3 个公式与假设，板书关键推导 | 跟写推导、提 1 个问题 |",
        "| Lab 演示 | 15 | 30 | 跑 `python -m ...`，对照 JSON 断言 | 复跑并记录读数 |",
        "| 讨论/变式 | 5 | 15 | 给一个反例或工程变体 | 小组讨论并汇报 |",
        "| 小结与验收 | 5 | 15 | 用章末验收逐条点名 | 自评 1–5 级并留作业 |",
        "",
        "## 3. 逐章教学卡",
        "",
    ]
    for cid, path in chapters.items():
        text = path.read_text(encoding="utf-8")
        title_m = re.search(r"^#\s+([0-9]+\.[0-9]+)\s+(.+)$", text, flags=re.M)
        title = title_m.group(2).strip() if title_m else cid
        goals = numbered(section(text, "学习目标"))
        accepts = numbered(section(text, "章末验收"))
        traps = numbered(section(text, "常见误区")) or bullets(section(text, "常见误区"))
        qs = ba.parse_exercises(path)
        lab = re.search(r"python -m ([A-Za-z0-9_.]+)", section(text, "Lab 规格"))
        lab_cmd = f"`python -m {lab.group(1)}`" if lab else "无独立 Lab"
        md += [f"### {cid} {title}", "",
               f"- **课时**：45 分钟（导入 5 / 核心 15 / Lab 15 / 总结 10）；90 分钟（导入 5 / 核心 25 / Lab 30 / 讨论 15 / 总结 15）。",
               f"- **Lab**：{lab_cmd}；先跑通再讲数值。",
               "- **授课要点**："]
        for g in goals[:4]:
            md.append(f"  - {clip(g, 100)}")
        md += ["- **PPT/板书骨架**：",
               f"  1. 标题与问题：{clip(title, 50)}；先修连接；",
               "  2. 核心概念/公式 1（写假设与符号）；",
               "  3. 核心公式/推导 2（板书一步推导 + 一个数值例）；",
               f"  4. Lab：{lab_cmd} 的入口、输出 JSON 与 1–2 条断言；",
               "  5. 常见误区 vs 正确口径；",
               "  6. 章末验收清单与作业。",
               "- **课堂提问**："]
        for i, g in enumerate(goals[:3], 1):
            md.append(f"  - Q{i}：{clip(g, 80).rstrip('。！？')}（追问：如果去掉其中一个假设，结论会怎样？）")
        if not goals:
            md.append("  - Q1：本章解决什么问题？")
        md += ["- **作业建议**："]
        if qs:
            n1 = [i for i, q in enumerate(qs, 1) if q["stars"] == "★"]
            n2 = [i for i, q in enumerate(qs, 1) if q["stars"] == "★★"]
            n3 = [i for i, q in enumerate(qs, 1) if q["stars"] == "★★★"]
            md.append(f"  - 必做：第 {', '.join(map(str, n1)) or '—'} 题（★）；选做：第 {', '.join(map(str, n2[:2])) or '—'} 题（★★）；综合：第 {', '.join(map(str, n3[:1])) or '—'} 题（★★★）。")
        else:
            md.append("  - 本章无习题记录，按章末验收自拟 3 题。")
        md += ["- **评分标准**：概念与假设 25；推导/公式 25；实验与复现（命令/seed/JSON 断言）25；边界与验证方式 25。",
               "- **常见错误**：" + "；".join(clip(x, 55).rstrip("。！？；") for x in traps[:3]) if traps else "- **常见错误**：见正文“常见误区”。", ""]
    md += [
        "## 4. 题库与组卷建议",
        "",
        f"- 题库总量：67 章 619 题；星级分布：★ {sum(1 for p in chapters.values() for q in ba.parse_exercises(p) if q['stars']=='★')}、★★ {sum(1 for p in chapters.values() for q in ba.parse_exercises(p) if q['stars']=='★★')}、★★★ {sum(1 for p in chapters.values() for q in ba.parse_exercises(p) if q['stars']=='★★★')}。",
        "- 30 分钟小测：8 题 ★ + 2 题 ★★，覆盖 2–3 章；开卷但要求写公式与一个数值例。",
        "- 60 分钟测验：6 题 ★ + 3 题 ★★ + 1 题 ★★★；按卷内章节均匀抽题，★★★ 可二选一。",
        "- 90 分钟综合卷：5 题 ★ + 5 题 ★★ + 2 题 ★★★ + 1 道跨章综合题（附录 I）；允许带 A4 公式纸。",
        "- 组卷避坑：不要只抽同星级；★★★ 题必须附“验收要点/评分标准”；作业与考试不要重复使用同一道 Lab 题数字。",
        "",
        "## 5. 教师试讲记录（模拟，非真人）",
        "",
        "> **声明**：以下是依据章节文本与 Lab 结构生成的**模拟试讲记录**（`is_simulated=true`），不是真人教师试讲，也不构成教学效果实证；真实试讲仍为 0 场。",
        "",
        "| 模拟教师画像 | 试讲章节 | 时间切分 | 主要问题 | 已做调整 |",
        "|---|---|---|---|---|",
        "| T-SIM-1 高校讲师（2 年教龄） | 1.4、2.6、3.4 | 45 分钟 | 1.4 的 RoPE 推导超时；3.4 量化公式与 Lab 脱节 | 45 分钟只讲 1 个公式 + 1 条断言；PPT 第 3 页改为手算例 |",
        "| T-SIM-2 企业讲师（推理系统） | 3.6、5.1、5.2 | 90 分钟 | 学生卡在 roofline 单位换算；5.2 投机解码接受率解释不足 | 增加单位换算式与 1 个反例；实验前置 3 分钟 min-check |",
        "| T-SIM-3 课程助教（助教带实验） | 4.4、6.4、8.2 | 45 分钟 | 4.4 GRPO 组基线提问过多；6.4 忠实度/覆盖度混淆 | 提问限定 3 个；PPT 增加“忠实度≠覆盖度”对照表 |",
        "",
        "模拟结论：45 分钟课堂最多覆盖 2–3 个核心公式 + 1 个 Lab 断言；90 分钟可加 1 个讨论/变式。该结论仅用于教师用书迭代，不是真人教学证据。",
    ]
    out = ROOT / "docs/teacher_guide.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(md)} lines)")


if __name__ == "__main__":
    main()
