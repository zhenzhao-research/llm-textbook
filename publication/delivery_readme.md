# 《大模型教科书》v2.3-E1 电子教学版 · 交付清单

**公开版本号**：v2.3-E1  
**日期**：2026-12-27  
**性质**：电子教学版（非正式出版）

# 生成与审阅说明

本版正文、代码、图表与文档在编写和修订过程中使用了 AI 辅助生成与编辑，最终内容由作者组织与确认。文中的审稿、法务与读者数据均为模拟，不是真人评审、真实律师意见或真实试读；真实外部读者与机构验证为 0。本版为非正式出版电子教学版，无 ISBN，未经出版社三审三校。

## 一、包内文件

| 路径 | 说明 |
|---|---|
| `01_电子教学版/大模型教科书_v2.3-E1_电子教学版_A4.pdf` | 主交付物：A4 电子教学版 PDF，1,505 页，20,318,280 字节 |
| `02_全本阅读版/大模型教科书_v2.3_全本阅读版.md` | 全本 Markdown，26,088 行，3,931,204 字节 |
| `03_说明与许可/电子教学版说明_20261227.md` | 版本说明、生成与审阅说明、许可与引用方式 |
| `03_说明与许可/LICENSE`、`NOTICE`、`LICENSES/`、`AI_GENERATION_DISCLOSURE.md` | 分许可说明：正文等 CC BY-NC-SA 4.0，代码 MIT；含 AI 辅助生成披露 |
| `03_说明与许可/LICENSES/README_许可说明.md`、`data/README_数据说明.md`、`data/open/README_开放数据说明.md` | 重命名后的包内说明文件，避免同名 `README.md` 解压覆盖 |
| `03_说明与许可/data/`、`papers/bibliography.bib` | prompt-injections 数据卡、两份教学整理 CSV 与文献库；本包不分发完整开放数据集 |
| `04_构建脚本与源/` | 复现排版的源码快照：全本 Markdown、`work_publish/build_publication.py`、`convert_svgs.py`、`book_template.tex`、`book_e1.tex`、`plots_png/`（76 张 PNG）、`publication/disclosure_block.md`、`tools/disclosure_source.py`、`tools/sync_disclosure.py` |
| `plots/` | 全本 Markdown 引用的 76 张 SVG 图（`../plots/*.svg` 相对链接在解压后可直接打开） |
| `README_仓库首页.md` | 仓库首页快照 |
| `README_交付清单.md` | 本文件 |
| `SHA256SUMS.txt` | 包内全部内容文件（不含本清单与 SHA 文件自身）的 SHA-256，共 176 条 |

## 二、关键校验值

| 项目 | 值 |
|---|---|
| PDF SHA-256 | `4b5aff3537fdcf17cc11ea675fc67ee870a14e698996653bcf7d9a1458c44776` |
| PDF 页数 / 字节 | 1,505 页 / 20,318,280 字节 |
| 全本 Markdown SHA-256 | `7581923e23df2bbba3c926edd2867faf1773f2e6575ebf2b2a44d55d0947721d` |
| 全本 Markdown 行数 / 字节 | 26,088 行 / 3,931,204 字节 |
| `book_e1.tex` SHA-256 / 字节 | `54ebf88425a85d4f2ffb7e32f292dde4d80df0ac99756d5ebbca8713cf433f70` / 5,001,362 字节 |
| XeLaTeX 编译 | 0 error、0 Missing character、0 LaTeX Warning；73 处 overfull（已知版式瑕疵；PDF 未启用 Tagged PDF 结构标签） |

## 三、复现排版（可选）

```bash
cd 04_构建脚本与源/work_publish
python3 build_publication.py --out book_e1.tex
xelatex -interaction=nonstopmode -halt-on-error book_e1.tex
xelatex -interaction=nonstopmode -halt-on-error book_e1.tex
```

依赖：Python 3、Pandoc、XeLaTeX（ctexbook、tcolorbox、tikz、fancyhdr 等）与系统 Noto CJK / TeX Gyre Pagella 字体。输出应为 1,505 页 PDF；如与上表 SHA-256 不同，说明环境字体或工具链版本不同，请以内容为准。

> 注：本包为独立下载包；文中以 `docs/`、`review/`、`legal/`、`reports/`、`publication/`、`book/`、`frontier/` 等仓库路径出现的引用指向 GitHub 仓库完整内容，不等同于包内路径。