# 电子教学版排版构建（publication/）

本目录用于从 `book/大模型教科书_v2.3_全本阅读版.md` 重建 `v2.3-E1` 电子教学版的 LaTeX 源与 PDF。

## 文件

| 文件 | 说明 |
|---|---|
| `build_publication.py` | 主构建脚本：抽取正文、Pandoc 转 LaTeX、后处理、注入模板 |
| `book_template.tex` | E1 模板：封面、版本页、页眉、封底、PDF 元数据；页脚保持纯页码 |
| `disclosure_block.md` | 「生成与审阅说明」唯一权威源；同时供 Markdown 同步脚本与 LaTeX 构建注入 |
| `book_e1.tex` | 用当前模板生成的 LaTeX 源（5,003,397 字节，SHA-256 `5e850cc250478df0de41a5a51c503e0df6b06e7b5cb7e239c876715e86197dc2`），供核对 |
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

- 1,505 页，A4
- 0 error、0 Missing character、0 LaTeX Warning
- 73 处 overfull（已知版式瑕疵）
- Tagged PDF：否（`Tagged: no`，屏幕阅读器结构标签未启用，电子教学版已知限制）
- SHA-256 `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473`
- 大小 20,319,093 字节

不同系统字体/工具链版本可能导致分页或哈希略有差异；以“1,505 页、0 error、0 Missing character”和正文一致性为准。

## 本版说明

- 公开版本号为 `v2.3-E1`；封面、版本页、页眉、封底、PDF 元数据与文件名使用同一版本号。
- 按已确认方案，**不逐页加页脚声明**；页脚保持纯页码，完整「生成与审阅说明」只在书内版本页放置 1 处。
- 声明正文的唯一权威源为 `publication/disclosure_block.md`，构建时由 `publication/build_publication.py` 注入 `publication/book_template.tex` 的 `%%DISCLOSURE_BODY%%` 占位符。

详细说明见 `../docs/EDITION_E1_20261227.md` 与 `../docs/RELEASE_v2.3-E1.md`。