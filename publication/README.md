# 电子教学版排版构建（publication/）

本目录用于从 `book/大模型教科书_v2.3_全本阅读版.md` 重建 `v2.3-E1` 电子教学版的 LaTeX 源与 PDF。

## 文件

| 文件 | 说明 |
|---|---|
| `build_publication.py` | 主构建脚本：抽取正文、Pandoc 转 LaTeX、后处理、注入模板 |
| `book_template.tex` | E1 模板：封面、版本页、页眉、封底、PDF 元数据；页脚保持纯页码 |
| `book_e1.tex` | 用当前模板生成的 LaTeX 源（5,004,740 字节，SHA-256 `aafa9ed79b2b8c5465771438c6a997d751e308056da379a3a47806b578975199`），供核对 |
| `book_e1_chapters.txt` | `book_e1.tex` 的章节目录元数据 |
| `plots_png/` | 76 张图的 PNG 版本（由 `plots/` 的 SVG 转换） |
| `convert_svgs.py` | 从 `plots/` SVG 生成 `plots_png/` 的**可选**辅助脚本；需要 `playwright` 与 Chromium（可用 `CHROMIUM_BIN` 指定，默认 `/usr/local/bin/chromium`） |

> `publication/` 只做排版，不改正文事实、公式或题号。最终 PDF 不提交到 git，作为 GitHub Release `v2.3-E1` 的资产发布。

## 可选依赖

- 重新生成 LaTeX 需要 **Pandoc**；编译 PDF 需要 **XeLaTeX** 与系统字体（见下）。
- `convert_svgs.py` 是可选工具，不在 `requirements-lock.txt` 中：`pip install playwright` 后准备 Chromium，并设置 `CHROMIUM_BIN`（未设置时优先用 `/usr/local/bin/chromium`，否则用 Playwright 自带 Chromium）。
- 只读/只核对 `book_e1.tex` 与 PDF 时不需要上述可选依赖。

## 重新生成 LaTeX

```bash
cd publication
python3 build_publication.py --out book_e1.tex
```

默认输入为 `../book/大模型教科书_v2.3_全本阅读版.md`；也可显式指定：

```bash
BOOK_MD=../book/大模型教科书_v2.3_全本阅读版.md python3 build_publication.py --out book_e1.tex
```

## 编译 PDF

需要 XeLaTeX、Pandoc 与系统字体（Noto Serif/Sans CJK SC、TeX Gyre Pagella 等）：

```bash
xelatex -interaction=nonstopmode -halt-on-error book_e1.tex
xelatex -interaction=nonstopmode -halt-on-error book_e1.tex
```

当前构建环境的结果：

- 1,502 页，A4
- 0 error、0 Missing character、0 LaTeX Warning
- 73 处 overfull
- SHA-256 `55a3de3bffbcc65b09b965f419b2b7d92bf4c58f1840c769a508074220f4e1ce`
- 大小 20,325,354 字节

不同系统字体/工具链版本可能导致分页或哈希略有差异；以“1,502 页、0 error、0 Missing character”和正文一致性为准。

## 本版改了什么

- 统一公开版本号为 `v2.3-E1`，并清理读者可见正文、章节、附录、练习册标题与构建链中的内部写作编号。
- 章节结构、公式、题号、实验读数与结论不变。
- 按已确认方案，**不逐页加页脚声明**；“模拟审稿，非正式审稿结论”保留在封面、版本页和封底。

详细说明见 `../docs/EDITION_E1_20261227.md` 与 `../docs/RELEASE_v2.3-E1.md`。