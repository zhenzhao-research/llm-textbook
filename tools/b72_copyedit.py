#!/usr/bin/env python3
"""B72 源文件语言与排版修订（一次性、可复现）。

作用范围：docs 正文、样章、B64–B71 练习册、附录、教师用书、章节契约、前言。
只改排版与句读，不改题目编号、答案要点、数学、代码或验证数据：
1) 把冒号引出的圈号长段（①②③…）改为项目列表；
2) 把「N. … **详解**：①…；②…」改为该题下的嵌套项目列表；
3) 把「第一，…；第二，…」和「一是…；二是…」长段改为项目列表；
4) 把「：**标签**（…）；**标签**（…）」或「：**标签**——…；**标签**——…」模板段改为项目列表；
5) 给紧贴段落的列表补空行；
6) 把行内代码中的 LaTeX 字面量改成直观字符。

用法：python tools/b72_copyedit.py [--dry-run]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORT = ROOT.parent / "work_publish" / "b72_copyedit_report.json"
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def includes() -> list[Path]:
    files: list[Path] = []
    files.append(DOCS / "00_front_matter.md")
    files += sorted((DOCS / "volumes").glob("v*/ch*.md"))
    files += sorted((DOCS / "samples").glob("*.md"))
    files += [DOCS / f"B{i}_weak_chapter_workbook{'' if i == 64 else f'_{i-63}'}.md" for i in range(64, 72)]
    files += sorted((DOCS / "appendices").glob("*.md"))
    files += [DOCS / "teacher_guide.md", DOCS / "chapter_contracts.md", DOCS / "STYLEGUIDE.md", DOCS / "SYMBOLS.md"]
    return [p for p in files if p.exists()]


def cjk_len(s: str) -> int:
    return len(CJK_RE.findall(s))


def split_circled(text: str, min_n: int = 3) -> list[str] | None:
    pos = [(text.find(c), c) for c in CIRC if c in text]
    if len(pos) < min_n:
        return None
    items = []
    for i, (p, _c) in enumerate(pos):
        end = pos[i + 1][0] if i + 1 < len(pos) else len(text)
        seg = text[p + 1:end].strip().rstrip("；;").strip()
        if seg:
            items.append(seg)
    return items if len(items) >= 2 else None


TAIL_STARTS = ("SVG", "注意", "四条", "以上", "这些", "因此", "所以", "结论", "实际", "该", "此外", "最后", "总之", "也就是说", "读者")


def finish_item(s: str) -> str:
    s = s.strip().rstrip("；;，,")
    if s and not s.endswith(("。", "！", "？", "：", ":")):
        s += "。"
    return s


def split_tail_sentence(items: list[str]) -> tuple[list[str], str]:
    """仅当最后一项末尾有一句明显独立的收尾句（如「四条全过。SVG…」）时拆出。"""
    tail = ""
    if items:
        m = re.match(r"^(.{0,45}[。！？])((?:%s|\*\*).*)$" % "|".join(TAIL_STARTS), items[-1], re.S)
        if m:
            items[-1] = m.group(1).strip()
            tail = m.group(2).strip()
    items = [finish_item(it) for it in items if it.strip()]
    return items, tail


def convert_line(line: str) -> tuple[list[str], str] | None:
    """返回 (替换出的行列表, 规则名)；不匹配返回 None。"""
    stripped = line.strip()
    if not stripped:
        return None
    nested = "    " if re.match(r"^\d+\.\s", line) else ""
    # A. 题后 **详解**/**怎么读** 圈号段 → 该题下嵌套列表
    m = re.match(r"^(\d+\.\s+.*?\*\*(?:详解|怎么读)\*\*[：:])\s*(.+)$", line)
    if m:
        head, rest = m.group(1), m.group(2)
        # 先普通圈号
        pos = [(rest.find(c), c) for c in CIRC if c in rest]
        if len(pos) >= 2 and rest[:pos[0][0]].strip() == "":
            items = split_circled(rest, min_n=2)
            if items:
                items, tail = split_tail_sentence(items)
                body = [head, ""] + ["    - " + it for it in items] + (["", "    " + tail] if tail else [])
                body.append("")
                return body, "answer_circled_to_nested_list"
        # 再「目标：…；数据：…；…」标签段
        segs = [s.strip() for s in rest.split("；")]
        labels = []
        for s in segs:
            mm = re.match(r"^([^：:；，。]{1,14})[：:]", s)
            if mm:
                labels.append(s)
            else:
                labels = []
                break
        if len(labels) >= 3 and cjk_len(rest) >= 90:
            items, tail = split_tail_sentence([s.rstrip("。；;") for s in labels])
            # 保留每项末尾句号（若有）
            items = [s if s.endswith(("。", "！", "？")) else s + "。" for s in items]
            body = [head, ""]
            body += ["    - " + it for it in items]
            if tail:
                body += ["", "    " + tail]
            body.append("")
            return body, "answer_labeled_to_nested_list"

    # A2. 独立成段的 **详解**：目标：…；数据：… → 标题 + 项目列表
    m = re.match(r"^(\*\*详解\*\*[：:])\s*(.+)$", line)
    if m and cjk_len(line) >= 90:
        head, rest = m.group(1), m.group(2)
        segs = [x.strip() for x in rest.split("；") if x.strip()]
        if len(segs) >= 3 and all(re.match(r"^[^：:；，。]{1,14}[：:]", x) for x in segs):
            items, tail = split_tail_sentence([x.rstrip("。；;") for x in segs])
            out = [head, ""] + ["- " + it for it in items]
            if tail:
                out += ["", tail]
            out.append("")
            return out, "answer_labeled_to_list"

    # B. 非列表段的冒号圈号段 → 顶层项目列表
    if not line.startswith(("|", "- ", "* ", "+ ", "#", ">", " ", "\t")):
        pos = [(line.find(c), c) for c in CIRC if c in line]
        if len(pos) >= 3:
            first = pos[0][0]
            prefix = line[:first].rstrip()
            if prefix.endswith(("：", ":")):
                items = split_circled(line[first:], min_n=3)
                if items:
                    items, tail = split_tail_sentence(items)
                    out = [prefix, ""] + [nested + "- " + it for it in items]
                    if tail:
                        out += ["", nested + tail if nested else tail]
                    out.append("")
                    return out, "colon_circled_to_list"
        # C. 第一，…；第二，…
        if "第一，" in line and "第二，" in line:
            first = line.find("第一，")
            prefix = line[:first].rstrip()
            if prefix.endswith(("：", ":")):
                parts = re.split(r"(?=第[一二三四五六七八九]+[，、])", line[first:].rstrip())
                parts = [p.strip().rstrip("；;") for p in parts if p.strip()]
                if len(parts) >= 2:
                    return [prefix, ""] + [nested + "- " + p for p in parts] + [""], "di_yi_to_list"
        # C2. 第一步，…；第二步，…
        if "第一步" in line and "第二步" in line:
            first = line.find("第一步")
            prefix = line[:first].rstrip()
            if prefix.endswith(("：", ":")):
                parts = re.split(r"(?=第[一二三四五六七八九十]+步[，、：:])", line[first:].rstrip())
                parts = [p.strip().rstrip("；;") for p in parts if p.strip()]
                if len(parts) >= 2:
                    return [prefix, ""] + [nested + "- " + p for p in parts] + [""], "steps_to_list"
        # D. 一是…；二是…
        if "一是" in line and "二是" in line:
            first = line.find("一是")
            prefix = line[:first].rstrip()
            if prefix.endswith(("：", ":")):
                parts = re.split(r"(?=一是|二是|三是|四是|五是|六是)", line[first:].rstrip())
                parts = [p.strip().rstrip("；;") for p in parts if p.strip()]
                if len(parts) >= 2:
                    return [prefix, ""] + [nested + "- " + p for p in parts] + [""], "yi_shi_to_list"
        # E. 冒号后接 ≥2 个 **标签** 段，用；分隔
        if "：**" in line or ":**" in line:
            m = re.match(r"^(.*?[：:])\s*(\*\*.*)$", line)
            if m:
                prefix, rest = m.group(1), m.group(2)
                parts = [p.strip() for p in re.split(r"[；;](?=\*\*)", rest) if p.strip()]
                if len(parts) >= 3 and all(p.startswith("**") for p in parts) and cjk_len(line) >= 90:
                    items, tails = [], []
                    for p in parts:
                        p = p.rstrip("；;")
                        mm = re.match(r"^(.*?[。！？])(\*\*.*)$", p, re.S)
                        if mm:
                            items.append(mm.group(1).strip())
                            tails.append(mm.group(2).strip())
                        else:
                            items.append(p)
                    out = [prefix, ""] + [nested + "- " + p for p in items]
                    for t in tails:
                        out += ["", nested + t if nested else t]
                    out.append("")
                    return out, "bold_labels_to_list"
    return None


def ensure_blank_before_lists(text: str) -> tuple[str, int]:
    lines = text.splitlines()
    out: list[str] = []
    in_fence = False
    added = 0
    list_re = re.compile(r"^[ ]{0,6}(?:[-*+]|\d+\.)\s+")
    for line in lines:
        if re.match(r"^[ \t]*```", line):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence and list_re.match(line):
            prev = out[-1] if out else ""
            pstrip = prev.strip()
            if (pstrip and not list_re.match(prev)
                    and not pstrip.startswith("|")
                    and not pstrip.endswith("|")
                    and not pstrip.startswith(">")):
                out.append("")
                added += 1
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else ""), added


def fix_inline_code(text: str) -> tuple[str, int]:
    parts = re.split(r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)", text, flags=re.S | re.M)
    changed = 0
    for idx in range(0, len(parts), 2):
        def repl(m):
            nonlocal changed
            s = m.group(1)
            t = s.replace("{,}", ",").replace("\\times", "×").replace("\\approx", "≈")
            if t != s:
                changed += 1
            return "`" + t + "`"
        parts[idx] = re.sub(r"`([^`\n]+)`", repl, parts[idx])
    return "".join(parts), changed


def process(text: str) -> tuple[str, dict]:
    stats = {"circled": 0, "answer_circled": 0, "answer_labeled": 0, "di_yi": 0, "yi_shi": 0, "bold_labels": 0,
             "steps": 0, "answer_labeled_list": 0, "blank_lines": 0, "inline_code": 0}
    out: list[str] = []
    in_fence = False
    for raw in text.splitlines():
        if raw.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(raw)
            continue
        if in_fence:
            out.append(raw)
            continue
        res = convert_line(raw)
        if res is None:
            out.append(raw)
        else:
            new_lines, rule = res
            # 避免在列表项中间误插空行造成段落断裂：结果本身以空行结尾，保持即可
            out.extend(new_lines)
            if rule == "colon_circled_to_list": stats["circled"] += 1
            elif rule == "answer_circled_to_nested_list": stats["answer_circled"] += 1
            elif rule == "answer_labeled_to_nested_list": stats["answer_labeled"] += 1
            elif rule == "di_yi_to_list": stats["di_yi"] += 1
            elif rule == "yi_shi_to_list": stats["yi_shi"] += 1
            elif rule == "steps_to_list": stats["steps"] += 1
            elif rule == "answer_labeled_to_list": stats["answer_labeled_list"] += 1
            elif rule == "bold_labels_to_list": stats["bold_labels"] += 1
    new = "\n".join(out) + ("\n" if text.endswith("\n") else "")
    new, blank = ensure_blank_before_lists(new)
    stats["blank_lines"] = blank
    new, code = fix_inline_code(new)
    stats["inline_code"] = code
    return new, stats


def main() -> None:
    dry = "--dry-run" in sys.argv
    report = {"dry_run": dry, "files_changed": 0, "totals": {}, "changes": {}}
    totals = {k: 0 for k in ["circled", "answer_circled", "answer_labeled", "di_yi", "steps", "yi_shi", "answer_labeled_list", "bold_labels", "blank_lines", "inline_code"]}
    for p in includes():
        old = p.read_text(encoding="utf-8")
        new, stats = process(old)
        if new != old:
            report["files_changed"] += 1
            rel = str(p.relative_to(ROOT))
            report["changes"][rel] = stats
            for k, v in stats.items():
                totals[k] += v
            if not dry:
                p.write_text(new, encoding="utf-8")
    report["totals"] = totals
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"files_changed": report["files_changed"], "totals": totals}, ensure_ascii=False))


if __name__ == "__main__":
    main()
