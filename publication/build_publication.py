#!/usr/bin/env python3
"""《大模型教科书》v2.3-E1 电子教学版构建脚本。

流程：
1. 从全本 Markdown 抽取正文（跳过封面/手工总目录，保留前言与全部正文）；
2. Pandoc 转 LaTeX（保留 LaTeX 数学、tango 代码高亮宏）；
3. 后处理：章标题拆分、分卷扉页、SVG→PNG、图索引缩略图、图 [H]、表头底色；
4. 注入 book_template.tex，生成可编译 book.tex。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("BOOK_ROOT", str(_HERE.parent)))
PUB = _HERE
_DEFAULT_MDS = [
    ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md",
    ROOT / "大模型教科书_v2.3_全本阅读版.md",
]
FULL_MD = Path(os.environ["BOOK_MD"]) if os.environ.get("BOOK_MD") else next(
    (p for p in _DEFAULT_MDS if p.exists()), _DEFAULT_MDS[0]
)
PLOTS_PNG = PUB / "plots_png"
TEMPLATE = PUB / "book_template.tex"
WRAPPER = PUB / "body_wrapper.latex"

VOLUMES = [
    ("0.1 ", "第 0 卷", "数学与工程基础"),
    ("1.1 ", "第 1 卷", "语言模型与训练"),
    ("2.1 ", "第 2 卷", "数据、优化与缩放"),
    ("3.1 ", "第 3 卷", "架构与效率"),
    ("4.1 ", "第 4 卷", "后训练与对齐"),
    ("5.1 ", "第 5 卷", "推理系统"),
    ("6.1 ", "第 6 卷", "RAG 与 Agent"),
    ("7.1 ", "第 7 卷", "多模态"),
    ("8.1 ", "第 8 卷", "评测、可解释与安全"),
    ("9.1 ", "第 9 卷", "领域方法与前沿"),
    ("补充练习册 1", "练习册", "补充练习册：薄弱章自测与错题回炉（8 册）"),
    ("附录 A", "附\u3000录", "A–J：符号、论文地图、答案与综合题"),
    ("教师用书", "教学资源", "教师用书与章节契约"),
    ("全书图索引", "图索引", "全书 76 张图总览"),
]


def extract_body_source(start_heading: str = "# 前言与阅读指南", end_before: str | None = None) -> str:
    text = FULL_MD.read_text(encoding="utf-8")
    start = text.index(start_heading)
    end = text.find(end_before, start) if end_before else len(text)
    return text[start:end]


def run_pandoc(md_text: str) -> tuple[str, str]:
    src = PUB / "body_source.md"
    src.write_text(md_text, encoding="utf-8")
    WRAPPER.write_text("%%HIGHLIGHT_MACROS%%\n$highlighting-macros$\n%%PANDOC_BODY_START%%\n$body$\n", encoding="utf-8")
    out = PUB / "pandoc_wrapped.tex"
    cmd = [
        "pandoc", str(src),
        "-f", "markdown+tex_math_single_backslash+tex_math_double_backslash",
        "-t", "latex",
        "--top-level-division=chapter",
        "--highlight-style=tango",
        "--template", str(WRAPPER),
        "--standalone",
        "-o", str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        raise SystemExit("pandoc failed")
    wrapped = out.read_text(encoding="utf-8")
    macros = wrapped.split("%%PANDOC_BODY_START%%\n", 1)[0]
    for leftover in ("%%HIGHLIGHT_MACROS%%\n",):
        macros = macros.replace(leftover, "")
    body = wrapped.split("%%PANDOC_BODY_START%%\n", 1)[1]
    return macros, body


def collapse(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def latex_to_plain(s: str) -> str:
    """把章节标题里的轻量 LaTeX 转成纯文本（只用于生成页眉短标题）。"""
    s = s.replace("---", "—").replace("--", "–")
    s = re.sub(r"\\texorpdfstring\{([^{}]*)\}\{[^{}]*\}", r"\1", s)
    for _ in range(3):
        s = re.sub(r"\\(?:textbf|emph|texttt|textrm|textsf|textsc|textrm)\{([^{}]*)\}", r"\1", s)
    s = s.replace("\\&", "&").replace("\\%", "%").replace("\\#", "#").replace("\\_", "_").replace("\\$", "$")
    s = s.replace("\\{", "{").replace("\\}", "}")
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)
    s = s.replace("{", "").replace("}", "").replace("~", " ")
    return collapse(s)


def escape_latex(s: str) -> str:
    table = {
        "\\": r"\textbackslash{}",
        "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
        "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return "".join(table.get(c, c) for c in s)


def split_chapter(raw: str, is_first: bool) -> dict:
    """输入 Pandoc 的原始章标题，返回 label / display / toc / header。"""
    norm = collapse(raw)
    m = re.match(r"^(\d+\.\d+)\s+(.+)$", norm)
    if m:
        label, title = m.group(1), m.group(2)
    elif (m := re.match(r"^(B\d+)\s+(.+)$", norm)):
        label, title = m.group(1), m.group(2)
    elif (m := re.match(r"^附录\s*([A-Z])\s+(.+)$", norm)):
        label, title = f"附录 {m.group(1)}", m.group(2)
    elif (m := re.match(r"^(H\.\d+)\s+(.+)$", norm)):
        label, title = m.group(1), m.group(2)
    elif norm == "前言与阅读指南":
        label, title = "前言", "阅读指南"
    else:
        label, title = "", norm
    toc = norm
    if norm == "前言与阅读指南":
        toc = "前言与阅读指南"
    return {"label": label, "title": title, "toc": toc, "norm": norm}


def find_matching(s: str, start: int) -> int:
    """start 指向 '{'，返回匹配的 '}' 之后的位置。"""
    assert s[start] == "{"
    depth = 0
    i = start
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced braces")


def convert_chapters(body: str) -> tuple[str, list[dict]]:
    out: list[str] = []
    pos = 0
    chapters: list[dict] = []
    part_map = {}
    for prefix, part_no, part_title in VOLUMES:
        part_map[prefix] = (part_no, part_title)
    while True:
        j = body.find("\\chapter{", pos)
        if j < 0:
            out.append(body[pos:])
            break
        out.append(body[pos:j])
        k = j + len("\\chapter{")
        end = find_matching(body, k - 1)
        raw = body[k:end - 1]
        info = split_chapter(raw, is_first=(len(chapters) == 0))
        chapters.append(info)
        norm = info["norm"]
        # 分卷扉页
        for prefix, (part_no, part_title) in part_map.items():
            if norm.startswith(prefix) or (prefix == "教师用书" and norm.startswith("教师用书")):
                out.append(f"\\BookPart{{{part_no}}}{{{part_title}}}\n")
                break
        # 页眉短标题
        plain = latex_to_plain(info["toc"])
        if len(plain) > 27:
            plain = plain[:25].rstrip(" ：:，,、") + "…"
        header = escape_latex(plain)
        label_tex = escape_latex(info["label"]) if info["label"] else ""
        replacement = f"\\BookChapter{{{label_tex}}}{{{info['title']}}}{{{info['toc']}}}{{{header}}}"
        out.append(replacement)
        pos = end
    return "".join(out), chapters


def replace_figures(body: str) -> str:
    # 按 \BookChapter 分块，便于识别“全书图索引”内的缩略图
    chunks = re.split(r"(?=\\BookChapter\{)", body)
    missing = []
    for ci, chunk in enumerate(chunks):
        is_index = "全书图索引" in chunk[:400]
        def repl(m: re.Match) -> str:
            raw_path = m.group(1).strip()
            stem = Path(raw_path).stem
            png = PLOTS_PNG / f"{stem}.png"
            if not png.exists():
                missing.append(raw_path)
                return m.group(0)
            if is_index:
                return f"\\includegraphics[width=0.50\\linewidth]{{plots_png/{stem}.png}}"
            return f"\\includegraphics{{plots_png/{stem}.png}}"
        chunk = re.sub(r"\\includesvg\{([^{}]+)\}", repl, chunk)
        chunks[ci] = chunk
    if missing:
        raise SystemExit(f"missing PNGs for {len(missing)}: {missing[:5]}")
    body = "".join(chunks)
    body = body.replace("\\begin{figure}", "\\begin{figure}[H]")
    # 把每个 [H] 图再包进 minipage，防止图片与图注在分页处被拆开
    body = re.sub(
        r"\\begin\{figure\}\[H\]\n(.*?)\\end\{figure\}",
        lambda m: "\\begin{figure}[H]\n\\begin{minipage}{\\linewidth}\n" + m.group(1) + "\\end{minipage}\n\\end{figure}",
        body,
        flags=re.S,
    )
    return body


def shade_table_headers(body: str) -> str:
    def repl(m: re.Match) -> str:
        block = m.group(0)
        return re.sub(
            r"(\\toprule\\noalign\{\}\n)(?=[^\n])",
            r"\1\\rowcolor{booktint}",
            block,
            count=1,
        )
    return re.sub(r"\\begin\{longtable\}.*?\\end\{longtable\}", repl, body, flags=re.S)



# ---------------------------------------------------------------------------
# 出版层 Markdown 预清洗（只作用于出版副本 body_source.md，不改规范全本）
# ---------------------------------------------------------------------------

COMPLETE_TRAILING_CMDS = {
    "top", "infty", "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon",
    "theta", "lambda", "mu", "sigma", "pi", "rho", "tau", "phi", "varphi", "omega",
    "max", "min", "log", "ln", "exp", "times", "cdot", "mid", "Vert", "vert",
    "le", "ge", "le", "neq", "approx", "sim", "in", "sum", "prod", "int",
    "partial", "nabla", "ldots", "cdots", "dots", "pm", "mp", "to", "mapsto",
}


def _repair_unclosed_inline_math(line: str) -> str:
    """把截断导致的未闭合 \\( ... … 片段补成合法数学片段。

    只在省略号处收尾：补 \\ldots、补齐缺失的右花括号，再补 \\)。
    完整的 \\( ... \\) 原样保留。
    """
    out = []
    i = 0
    n = len(line)
    while i < n:
        j = line.find("\\(", i)
        if j < 0:
            out.append(line[i:])
            break
        out.append(line[i:j])
        # 找下一个 \( 和下一个 \)
        k_open = line.find("\\(", j + 2)
        k_close = line.find("\\)", j + 2)
        if k_close >= 0 and (k_open < 0 or k_close < k_open):
            out.append(line[j:k_close + 2])
            i = k_close + 2
            continue
        # 未闭合：在下一个 \( 之前找省略号
        limit = k_open if k_open >= 0 else n
        ell = line.find("…", j + 2, limit)
        if ell < 0:
            # 没有省略号可定位，只能原样放回（理论上不会发生）
            out.append(line[j:])
            break
        content = line[j + 2:ell]
        trailing_incomplete = False
        # 去掉省略号前孤立的反斜杠（源写作 \…）
        if content.endswith("\\"):
            content = content[:-1]
        m = re.search(r"\\([A-Za-z]+)$", content)
        if m and m.group(1) not in COMPLETE_TRAILING_CMDS:
            word = m.group(1)
            prefix = content[:m.start()]
            if word in ("al", "a"):
                content = prefix + "\\alpha"
            elif word == "time":
                content = prefix + "\\times"
            elif word == "mathcal":
                content = prefix + "\\mathcal{L}"
            elif word == "t":
                content = prefix + "t"
            else:
                # \te、\l、\pi 后的残缺命令等：统一收成省略号，不再重复追加
                content = prefix
                trailing_incomplete = True
        pieces = [content]
        if not trailing_incomplete:
            if content.endswith("_") or content.endswith("^"):
                pieces.append("{\\ldots}")
            else:
                pieces.append("\\ldots")
        # 补齐未闭合花括号
        opens = len(re.findall(r"(?<!\\)\{", content))
        closes = len(re.findall(r"(?<!\\)\}", content))
        if opens > closes:
            pieces.append("}" * (opens - closes))
        out.append("\\(" + "".join(pieces) + "\\)")
        i = ell + 1
    return "".join(out)


RAW_MATH_FIXES = [
    ("CE=\\ln3\\approx1.0986", "\\(CE=\\ln3\\approx1.0986\\)"),
    ("KL=\\ln1.5\\approx0.4055", "\\(KL=\\ln1.5\\approx0.4055\\)"),
    ("loss=\\ln20", "\\(loss=\\ln20\\)"),
    ("0,20,\\dots,160", "\\(0,20,\\dots,160\\)"),
    ("KL(p\\vert \\vert emp)", "\\(KL(p\\vert\\vert emp)\\)"),
    ("b\\vert (b+c)~Binomial(b+c,0.5)", "\\(b\\vert (b+c)\\sim\\mathrm{Binomial}(b+c,0.5)\\)"),
    ("（-\\sum_{t∈M}\\log P(m_t\\vert P,m_{<t},S)）",
     "（\\(-\\sum_{t\\in M}\\log P(m_t\\vert P,m_{<t},S)\\)）"),
]


def publication_copyedit(md: str) -> str:
    """语言修订已回写 docs 源与全本；出版层只做存在性检查，不再二次改写。"""
    required = [
        "约 10 分钟",
        "约 30 分钟",
        "## 当前版本与外部验证边界",
        "v2.3-E1",
        "勘误与反馈",
    ]
    missing = [x for x in required if x not in md]
    if missing:
        raise SystemExit(f"publication_copyedit: expected source text missing: {missing}")
    return md


def circled_enum_to_bullets(md: str) -> str:
    """把冒号引出的 3 项以上圈号长段改为项目列表，改善正文阅读节奏。"""
    circ = "①②③④⑤⑥⑦⑧⑨⑩"
    lines = md.splitlines(keepends=True)
    incode = False
    out = []
    changed = 0
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```"):
            incode = not incode
            out.append(line)
            continue
        if (
            incode
            or not stripped.strip()
            or line.startswith(("|", "-", "*", "#", ">", " ", "\t"))
            or "**详解**" in line
            or "\\[" in line
            or "$$" in line
        ):
            out.append(line)
            continue
        positions = [(line.find(c), c) for c in circ if c in line]
        if len(positions) < 3:
            out.append(line)
            continue
        first_pos = positions[0][0]
        if not line[:first_pos].rstrip().endswith(("：", ":")):
            out.append(line)
            continue
        header = line[:first_pos].rstrip()
        items = []
        for idx, (pos, _ch) in enumerate(positions):
            end = positions[idx + 1][0] if idx + 1 < len(positions) else len(line)
            seg = line[pos + 1:end].strip()
            seg = seg.rstrip("；;").strip()
            if seg:
                items.append(seg)
        tail = ""
        if items:
            last = items[-1]
            m = re.match(r"^(.+?[。！？])(.+)$", last)
            if m:
                items[-1] = m.group(1).strip()
                tail = m.group(2).strip()
        if len(items) < 2:
            out.append(line)
            continue
        block = header + "\n\n" + "\n".join("- " + it for it in items) + "\n"
        if tail:
            block += "\n" + tail + "\n"
        out.append(block)
        changed += 1
    print(f"Copyedit: converted {changed} circled-enumeration paragraphs to lists")
    return "".join(out)


def sanitize_markdown(md: str) -> str:
    md = md.replace("^\\*", "^{\\ast}")
    md = md.replace("\\nho", "\\rho")
    for old, new in RAW_MATH_FIXES:
        md = md.replace(old, new)
    md = merge_figure_captions(md)
    lines = md.splitlines(keepends=True)
    incode = False
    repaired = 0
    out = []
    for line in lines:
        if line.lstrip().startswith("```"):
            incode = not incode
            out.append(line)
            continue
        if not incode and "…" in line:
            o, c = line.count("\\("), line.count("\\)")
            if o != c:
                new = _repair_unclosed_inline_math(line)
                if new != line:
                    repaired += 1
                out.append(new)
                continue
        out.append(line)
    print(f"Sanitize: fixed {repaired} lines with truncated inline math")
    md = "".join(out)
    md = fix_inline_code_latex_literals(md)
    md = ensure_blank_line_before_lists(md)
    md = wrap_cjk_in_math(md)
    md = break_long_inline_math(md)
    return md


def fix_inline_code_latex_literals(md: str) -> str:
    """行内代码里误写的 LaTeX 记号改为直观字符（只动代码跨，不动数学）。"""
    parts = re.split(r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)", md, flags=re.S | re.M)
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
    print(f"Sanitize: fixed {changed} inline-code LaTeX literals")
    return "".join(parts)


def ensure_blank_line_before_lists(md: str) -> str:
    """Pandoc 需要列表前有空行；给紧贴段落的 - / 1. 列表项补一个空行。"""
    lines = md.splitlines()
    out = []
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
    print(f"Sanitize: inserted blank lines before {added} list blocks")
    return "\n".join(out) + ("\n" if md.endswith("\n") else "")


TEXT_CMD_GROUP = re.compile(
    r"\\(?:text|textrm|textbf|textit|textsf|texttt|textnormal|mathrm|operatorname|mbox|hbox)\s*\{"
)
CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")


def _wrap_cjk_in_math_content(content: str) -> str:
    """把数学环境中裸写的中文包进 \\text{}；已在 \\text{...} 等命令组内的保持不动。"""
    out = []
    i = 0
    n = len(content)
    while i < n:
        m = TEXT_CMD_GROUP.search(content, i)
        if m:
            # 先处理命令前的裸中文
            out.append(CJK_RUN.sub(lambda mm: "\\text{" + mm.group(0) + "}", content[i:m.start()]))
            # 找到该命令组的配对右花括号，整组原样保留
            j = m.end()
            depth = 1
            while j < n and depth:
                if content[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if content[j] == "{":
                    depth += 1
                elif content[j] == "}":
                    depth -= 1
                j += 1
            out.append(content[m.start():j])
            i = j
        else:
            out.append(CJK_RUN.sub(lambda mm: "\\text{" + mm.group(0) + "}", content[i:]))
            break
    return "".join(out)


def wrap_cjk_in_math(md: str) -> str:
    md = md.replace("／", "/")
    md = md.replace("\\setminus", "\\backslash")
    parts = re.split(r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)", md, flags=re.S | re.M)
    changed = 0
    for idx in range(0, len(parts), 2):
        chunk = parts[idx]
        if "\\(" not in chunk and "\\[" not in chunk:
            continue
        def repl_disp(m):
            nonlocal changed
            body = m.group(1)
            if CJK_RUN.search(body):
                new = _wrap_cjk_in_math_content(body)
                if new != body:
                    changed += 1
                return "\\[" + new + "\\]"
            return m.group(0)
        def repl_inline(m):
            nonlocal changed
            body = m.group(1)
            if CJK_RUN.search(body):
                new = _wrap_cjk_in_math_content(body)
                if new != body:
                    changed += 1
                return "\\(" + new + "\\)"
            return m.group(0)
        chunk = re.sub(r"\\\[(.*?)\\\]", repl_disp, chunk, flags=re.S)
        chunk = re.sub(r"\\\((.*?)\\\)", repl_inline, chunk, flags=re.S)
        parts[idx] = chunk
    print(f"Sanitize: wrapped CJK in {changed} math segments")
    return "".join(parts)


def _visible_len(chunk: str) -> int:
    return len(re.sub(r"\\[A-Za-z]+\*?|\\.", "X", chunk))


def _breakable_chunk(chunk: str) -> str:
    """给长代码串加零宽断行点：标点后必断，连续可见字符每 10 个加一个断点。"""
    if _visible_len(chunk) <= 10:
        return chunk
    tokens = []
    i = 0
    while i < len(chunk):
        if chunk[i] == "\\":
            m = re.match(r"\\[A-Za-z]+\*?", chunk[i:])
            if m:
                tokens.append(m.group(0))
                i += len(m.group(0))
            else:
                tokens.append(chunk[i:i + 2])
                i += 2
        else:
            tokens.append(chunk[i])
            i += 1
    break_chars = set("/,;:=|+_.()[]")
    out = []
    since = 0
    for tok in tokens:
        out.append(tok)
        if tok.isspace():
            since = 0
            continue
        visible = 1
        is_group = tok in ("{", "}")
        if tok.startswith("\\"):
            base = tok.lstrip("\\")
            if base in ("textbackslash", "textasciitilde", "textasciicircum", "textquotedbl"):
                visible = 1
            elif len(tok) == 2:  # control symbol like \_ \{ \&
                visible = 1
            else:
                visible = 0
        if is_group or visible == 0:
            continue
        since += visible
        last_char = tok[-1] if len(tok) == 1 else (tok[-1] if tok.startswith("\\") and len(tok) == 2 else "")
        if last_char in break_chars or since >= 10:
            out.append("\\allowbreak{}")
            since = 0
    return "".join(out)


def breakable_texttt(body: str) -> str:
    """让 \\texttt{...} 内的长代码串（路径、JSON、配置）可断行，避免撑出版心。"""
    out = []
    pos = 0
    needle = "\\texttt{"
    count = 0
    while True:
        j = body.find(needle, pos)
        if j < 0:
            out.append(body[pos:])
            break
        out.append(body[pos:j])
        k = j + len(needle) - 1
        end = find_matching(body, k)
        content = body[k + 1:end - 1]
        # 按空白切开，逐段处理
        parts = re.split(r"(\s+)", content)
        new_parts = [_breakable_chunk(pt) if pt and not pt.isspace() else pt for pt in parts]
        new_content = "".join(new_parts)
        if new_content != content:
            count += 1
        out.append("\\texttt{" + new_content + "}")
        pos = end
    print(f"Breakable texttt: adjusted {count} spans")
    return "".join(out)


def break_long_table_cells(md: str) -> str:
    """给 Markdown 表格单元格中裸露的长 ASCII 串（JSON、URL）加断行点。"""
    lines = md.splitlines(keepends=True)
    out = []
    changed = 0
    token_re = re.compile(r"[!-~]{25,}")
    for line in lines:
        stripped = line.lstrip()
        if not stripped.startswith("|") or re.match(r"^\|[\s:|-]+\|?\s*$", stripped):
            out.append(line)
            continue
        # 按反引号分段，跳过 inline code
        segs = line.split("`")
        for i in range(0, len(segs), 2):
            def repl(m):
                nonlocal changed
                tok = m.group(0)
                if any(ch in tok for ch in "\\`$|"):
                    return tok
                pieces = []
                buf = ""
                for idx, ch in enumerate(tok):
                    buf += ch
                    if ch in "/,:;=+_.])}" or (idx + 1) % 12 == 0:
                        buf += "\\allowbreak{}"
                if "\\allowbreak{}" in buf:
                    changed += 1
                return buf
            segs[i] = token_re.sub(repl, segs[i])
        out.append("`".join(segs))
    print(f"Breakable table tokens: adjusted {changed} tokens")
    return "".join(out)


def _break_plain_ascii_token(tok: str) -> str:
    if len(tok) < 20 or any(ch in tok for ch in '$\\`*[]<>|"'):
        return tok
    if not any(ch.isalnum() for ch in tok):
        return tok
    out = []
    for idx, ch in enumerate(tok):
        out.append(ch)
        if ch in "/,:;=+_.])}" or (idx + 1) % 12 == 0:
            out.append("\\allowbreak{}")
    return "".join(out)


def _break_plain_segment(seg: str) -> str:
    return re.sub(r"[!-~]{20,}", lambda m: _break_plain_ascii_token(m.group(0)), seg)


def break_long_plain_tokens(md: str) -> str:
    """给正文/列表中裸露的长 ASCII 串（路径、分数链、字段列表）加断点，跳过代码与数学。"""
    lines = md.splitlines(keepends=True)
    out = []
    in_display = False
    changed = 0
    split_re = re.compile(r"(`[^`]*`|\\\(.*?\\\)|\\\[.*?\\\])", re.S)
    for line in lines:
        if line.lstrip().startswith("```"):
            out.append(line)
            continue
        if in_display:
            out.append(line)
            if "\\]" in line:
                in_display = False
            continue
        if "\\[" in line:
            out.append(line)
            # 同一行有闭合则不算进入跨行 display math
            if line.count("\\[") > line.count("\\]"):
                in_display = True
            continue
        parts = split_re.split(line)
        for i in range(0, len(parts), 2):
            old = parts[i]
            new = _break_plain_segment(old)
            if new != old:
                changed += 1
            parts[i] = new
        out.append("".join(parts))
    print(f"Breakable plain tokens: adjusted {changed} segments")
    return "".join(out)


def drop_figure_alt_captions(body: str) -> str:
    """图下方已有完整的中文图注段落时，去掉 Pandoc 由 alt 文本生成的重复短图注。"""
    count = 0
    out = []
    pos = 0
    while True:
        j = body.find("\\begin{figure}[H]", pos)
        if j < 0:
            out.append(body[pos:])
            break
        k = body.find("\\end{figure}", j)
        if k < 0:
            out.append(body[pos:])
            break
        block = body[j:k]
        c = block.find("\\caption{")
        if c >= 0:
            end = find_matching(block, c + len("\\caption"))
            # 删掉 caption 以及其后的换行/空白
            after = end
            while after < len(block) and block[after] in " \t":
                after += 1
            if after < len(block) and block[after] == "\n":
                after += 1
            block = block[:c] + block[after:]
            count += 1
        out.append(body[pos:j])
        out.append(block)
        pos = k
    print(f"Figure captions dropped (kept full caption paragraphs): {count}")
    return "".join(out)


def merge_figure_captions(md: str) -> str:
    """把图后紧跟的完整图注段落并入图片 alt，让 Pandoc 生成真正的 \\caption。"""
    lines = md.splitlines(keepends=True)
    out = []
    i = 0
    merged = 0
    img_re = re.compile(r"^(\s*!\[)([^\]]*)(\]\([^)]+\)\s*)$")
    while i < len(lines):
        m = img_re.match(lines[i].rstrip("\n"))
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                cap = lines[j].strip()
                if cap.startswith("*") and cap.endswith("*") and cap.count("*") == 2 and len(cap) > 2:
                    inner = cap[1:-1]
                    if "]" not in inner and "[" not in inner and "*" not in inner:
                        out.append(m.group(1) + inner + m.group(3) + "\n")
                        merged += 1
                        i = j + 1
                        # 保留一个空行作为分隔
                        if i < len(lines) and not lines[i].strip():
                            out.append("\n")
                            i += 1
                        continue
        out.append(lines[i])
        i += 1
    print(f"Figure captions merged into alt: {merged}")
    return "".join(out)


def _break_math_content(content: str) -> str:
    """给较长的行内数学在顶层逗号/斜杠后加断点；跳过 \\text{} 等文本组和花括号内部。"""
    text_cmd = re.compile(r"\\(?:text|textrm|textbf|textit|textsf|texttt|textnormal|mathrm|operatorname|mbox|hbox)\s*\{")
    out = []
    i = 0
    depth = 0
    n = len(content)
    while i < n:
        m = text_cmd.match(content, i)
        if m:
            # 整组拷贝
            j = m.end()
            d = 1
            while j < n and d:
                if content[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if content[j] == "{":
                    d += 1
                elif content[j] == "}":
                    d -= 1
                j += 1
            out.append(content[i:j])
            i = j
            continue
        ch = content[i]
        out.append(ch)
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ",/;" and (i == 0 or content[i - 1] != "\\"):
            out.append("\\allowbreak{}")
        i += 1
    return "".join(out)


def break_long_inline_math(md: str) -> str:
    parts = re.split(r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)", md, flags=re.S | re.M)
    changed = 0
    for idx in range(0, len(parts), 2):
        chunk = parts[idx]
        if "\\(" not in chunk:
            continue
        def repl(m):
            nonlocal changed
            body = m.group(1)
            if len(body) <= 12:
                return m.group(0)
            new = _break_math_content(body)
            if new != body:
                changed += 1
            return "\\(" + new + "\\)"
        parts[idx] = re.sub(r"\\\((.*?)\\\)", repl, chunk, flags=re.S)
    print(f"Long inline math: added breakpoints in {changed} segments")
    return "".join(parts)


def _breakable_plain_token(tok: str) -> str:
    if len(tok) < 22:
        return tok
    if any(ch in tok for ch in "|\\$`*[]<>\"#%&"):
        return tok
    if not any(ch.isalnum() for ch in tok):
        return tok
    out = []
    for idx, ch in enumerate(tok):
        out.append(ch)
        if ch in "/,:;=+_.])}":
            out.append("\\allowbreak{}")
        elif (idx + 1) % 12 == 0:
            out.append("\\allowbreak{}")
    return "".join(out)


def break_long_plain_tokens_safe(md: str) -> str:
    """在 Markdown 纯文本中给长 ASCII 串加断点；保护代码、数学、链接/图片路径与 HTML。"""
    parts = re.split(r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)", md, flags=re.S | re.M)
    total = 0
    protect_re = re.compile(
        r"(\\\(.*?\\\)|\\\[.*?\\\]|`[^`\n]*`|!?\[[^\]]*\]\([^)]*\)|<[^>]+>)",
        re.S,
    )
    token_re = re.compile(r"[!-~]{22,}")
    for pi in range(0, len(parts), 2):
        chunk = parts[pi]
        saved = []
        def stash(m):
            saved.append(m.group(0))
            return f"\x00P{len(saved)-1}\x00"
        masked = protect_re.sub(stash, chunk)
        def repl_tok(m):
            nonlocal total
            tok = m.group(0)
            new = _breakable_plain_token(tok)
            if new != tok:
                total += 1
            return new
        masked = token_re.sub(repl_tok, masked)
        for k, val in enumerate(saved):
            masked = masked.replace(f"\x00P{k}\x00", val)
        parts[pi] = masked
    print(f"Plain long tokens: added breakpoints in {total} tokens")
    return "".join(parts)


_VISIBLE_CTRL_SYMBOLS = {
    "\\_": "_", "\\%": "%", "\\&": "&", "\\#": "#", "\\$": "$",
    "\\{": "{", "\\}": "}", "\\ ": " ",
}
_VISIBLE_CTRL_WORDS = {
    "textbackslash": "\\", "textasciitilde": "~", "textasciicircum": "^",
    "textquotedbl": '"', "textbar": "|", "textless": "<", "textgreater": ">",
}
_BREAK_AFTER = set("/,:;=+_.])}")


def _break_atoms(atoms: list[tuple[str, str]]) -> str:
    if len(atoms) < 10:
        return "".join(a[0] for a in atoms)
    out = []
    since = 0
    last = len(atoms) - 1
    for idx, (latex, vis) in enumerate(atoms):
        out.append(latex)
        since += 1
        if idx < last and vis in _BREAK_AFTER:
            out.append("\\allowbreak{}")
            since = 0
        elif since >= 24:
            out.append("\\allowbreak{}")
            since = 0
    return "".join(out)


def break_plain_tokens_latex(body: str) -> str:
    """在 Pandoc 产出的 LaTeX 正文中给长 ASCII 纯文本 token 加断点。

    只处理纯文本：跳过数学、注释、代码块、以及任何命令后的花括号参数组
    （因而不会碰图片路径、标签、标题、图注、\\texttt 等）。
    """
    out = []
    atoms: list[tuple[str, str]] = []
    i = 0
    n = len(body)
    changed = 0

    def flush():
        nonlocal changed
        if atoms:
            piece = _break_atoms(atoms)
            if "\\allowbreak{}" in piece:
                changed += 1
            out.append(piece)
            atoms.clear()

    while i < n:
        ch = body[i]
        # 代码/高亮环境整体跳过
        if body.startswith("\\begin{Highlighting}", i) or body.startswith("\\begin{verbatim}", i) or body.startswith("\\begin{Shaded}", i):
            env = "Highlighting" if body.startswith("\\begin{Highlighting}", i) else ("verbatim" if body.startswith("\\begin{verbatim}", i) else "Shaded")
            endtok = "\\end{" + env + "}"
            j = body.find(endtok, i)
            if j < 0:
                flush(); out.append(body[i:]); break
            flush(); out.append(body[i:j + len(endtok)])
            i = j + len(endtok)
            continue
        if ch == "%":
            flush(); j = body.find("\n", i)
            if j < 0:
                out.append(body[i:]); break
            out.append(body[i:j + 1]); i = j + 1
            continue
        if ch == "\\":
            # 数学定界符：跳到配对定界符
            if i + 1 < n and body[i + 1] in "([":
                close = "\\)" if body[i + 1] == "(" else "\\]"
                j = body.find(close, i + 2)
                if j >= 0:
                    flush(); out.append(body[i:j + 2]); i = j + 2; continue
            # 控制符号
            if i + 1 < n and not body[i + 1].isalpha():
                sym = body[i:i + 2]
                if sym in _VISIBLE_CTRL_SYMBOLS and _VISIBLE_CTRL_SYMBOLS[sym] != " ":
                    atoms.append((sym, _VISIBLE_CTRL_SYMBOLS[sym]))
                    i += 2; continue
                flush(); out.append(sym); i += 2; continue
            # 控制词
            m = re.match(r"\\[A-Za-z]+\*?", body[i:])
            if m:
                cmd = m.group(0)
                j = i + len(cmd)
                base = cmd.lstrip("\\").rstrip("*")
                # 连续的可选参数 [..] 与必选参数 {..} 原样跳过（含 includegraphics/href 等）
                k = j
                while k < n and body[k] in "[{":
                    open_ch = body[k]; close_ch = "]" if open_ch == "[" else "}"
                    depth = 0
                    while k < n:
                        if body[k] == "\\":
                            k += 2; continue
                        if body[k] == open_ch:
                            depth += 1
                        elif body[k] == close_ch:
                            depth -= 1
                            if depth == 0:
                                k += 1; break
                        k += 1
                if k > j:
                    if base in _VISIBLE_CTRL_WORDS and body[j:k] in ("{}", ""):
                        atoms.append((cmd, _VISIBLE_CTRL_WORDS[base]))
                    else:
                        flush(); out.append(body[i:k])
                    i = k; continue
                if base in _VISIBLE_CTRL_WORDS:
                    atoms.append((cmd, _VISIBLE_CTRL_WORDS[base])); i = j; continue
                flush(); out.append(cmd); i = j; continue
            flush(); out.append(ch); i += 1; continue
        if ch in "{}&":
            flush(); out.append(ch); i += 1; continue
        if ch == "\n" or ch == " " or ch == "\t":
            flush(); out.append(ch); i += 1; continue
        if 33 <= ord(ch) <= 126:
            atoms.append((ch, ch)); i += 1; continue
        # 中文或其它非 ASCII：断词
        flush(); out.append(ch); i += 1
    flush()
    print(f"LaTeX plain tokens: added breakpoints in {changed} runs")
    return "".join(out)

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="只构建前言 + 0.1 章用于版式测试")
    ap.add_argument("--out", default="book.tex")
    ap.add_argument("--pdf", default=None, help="可选：构建后直接 xelatex 编译输出 PDF")
    args = ap.parse_args()

    if args.sample:
        md = extract_body_source(end_before="# 0.2 ")
        # 保留 0.1 章标题行，去掉 0.2 标题
        md = md.rstrip() + "\n"
    else:
        md = extract_body_source()

    md = publication_copyedit(md)
    md = circled_enum_to_bullets(md)
    md = sanitize_markdown(md)
    macros, raw_body = run_pandoc(md)
    print(f"Pandoc done: macros {len(macros)} chars, raw body {len(raw_body)} chars")
    body, chapters = convert_chapters(raw_body)
    print(f"Chapters converted: {len(chapters)}")
    for c in chapters[:6]:
        print("  ", c["label"], "|", c["title"][:60], "|", latex_to_plain(c["toc"])[:60])
    print("  ...")
    for c in chapters[-6:]:
        print("  ", c["label"], "|", c["title"][:60], "|", latex_to_plain(c["toc"])[:60])
    body = replace_figures(body)
    body = shade_table_headers(body)
    body = breakable_texttt(body)
    body = break_plain_tokens_latex(body)
    tpl = TEMPLATE.read_text(encoding="utf-8")
    if "%%HIGHLIGHT_MACROS%%" not in tpl or "%%BODY%%" not in tpl:
        raise SystemExit("template placeholders missing")
    if "%%DISCLOSURE_BODY%%" not in tpl:
        raise SystemExit("template disclosure placeholder missing")
    sys.path.insert(0, str(ROOT / "tools"))
    from disclosure_source import notice_latex  # noqa: E402
    tex = (
        tpl.replace("%%HIGHLIGHT_MACROS%%", macros.strip())
        .replace("%%DISCLOSURE_BODY%%", notice_latex())
        .replace("%%BODY%%", body)
    )
    out_path = PUB / args.out
    out_path.write_text(tex, encoding="utf-8")
    print(f"Wrote {out_path} ({len(tex):,} chars)")
    # 保存章节目录元数据，方便核对
    (PUB / (out_path.stem + "_chapters.txt")).write_text(
        "\n".join(f"{i+1:02d}\t{c['label']}\t{c['toc']}" for i, c in enumerate(chapters)),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()