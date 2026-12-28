# 大模型教科书（Large Model Textbook）

**v2.3-E1 电子教学版（非正式出版）**  
一本章节 Lab 可离线运行、可复现的开源中文大模型教材：**67 章正文 + 68 个 CPU Lab + 10 个卷末项目 + 附录 A–J + 教师用书 + 8 册 256 道补充练习册**。适合系统自学、课程教学与实验复现。

[![Version](https://img.shields.io/badge/version-v2.3--E1-blue.svg)](#版本与证据边界)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License: CC BY-NC-SA 4.0 + MIT](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0%20%2B%20MIT-lightgrey.svg)](LICENSE)
[![CPU only](https://img.shields.io/badge/CPU-only-green.svg)](#快速开始)
[![Tests](https://img.shields.io/badge/tests-417%20passed-brightgreen.svg)](#快速开始)

**快速入口**：[下载 PDF（v2.3-E1）](https://github.com/zhenzhao-research/llm-textbook/releases/download/v2.3-E1/llm-textbook_v2.3-E1_teaching-edition_A4.pdf) · [10 分钟跑通第一个 Lab](#快速开始) · [阅读全书 Markdown](book/大模型教科书_v2.3_全本阅读版.md) · [章节 → 代码 → Lab 地图](docs/PACKAGE_MAP.md)

<!-- disclosure:start -->
# 生成与审阅说明

本版正文、代码、图表与文档在编写和修订过程中使用了 AI 辅助生成与编辑，最终内容由作者组织与确认。文中的审稿、法务与读者数据均为模拟，不是真人评审、真实律师意见或真实试读；真实外部读者与机构验证为 0。本版为非正式出版电子教学版，无 ISBN，未经出版社三审三校。
<!-- disclosure:end -->

审计与过程材料归档在 `review/`、`legal/`、`reports/` 与 `docs/validation/simulated/`；完整披露说明见 `AI_GENERATION_DISCLOSURE.md`。

## 这本书是什么

- **67 章**：卷 0–9 共 62 章正式稿 + 5 份样章，覆盖线性代数/概率/优化基础、语言模型与训练、数据/缩放、架构与效率、后训练与对齐、推理系统、RAG 与 Agent、多模态、评测与安全、领域方法与前沿。
- **68 个 CPU Lab**：全部可在无 GPU 的 Linux 环境运行；固定 seed、离线数据、不需要付费 API。
- **完整的教学闭环**：360 条学习目标、619 道原习题、8 册 256 道补充练习册、10 个卷末项目、章节契约与验收映射。
- **可核验的证据链**：122 个输出 JSON、76 张 SVG、134 条前沿锚点（132 条 arXiv 链接 + 2 条非 arXiv 链接）、源码/LaTeX/PDF 构建脚本。
- **公开的模拟审阅归档**：历史审稿、模拟法务与模拟读者材料保留在 `review/`、`legal/`、`docs/validation/simulated/`；均为流程自测归档，不是真实外部评审。

## 快速开始

要求 Python 3.12（`>=3.12,<3.13`）。**68 个章节 Lab 为 CPU 实现，运行时不联网、不调用付费 API，也不下载模型权重**；首次安装依赖需要联网（`pip install -r requirements-lock.txt`）。主要依赖见 `requirements-lock.txt`（已含测试与前沿试点依赖）：该文件固定 16 个直接依赖的版本，不含传递依赖与文件哈希，是版本锁定清单而非完整可复现构建锁；其中 `torch==2.16.0` 未限定 CPU 专用 wheel，无 GPU 的 Linux 环境可直接运行。`labs/frontier/` 的前沿公开数据试点不在 68 个章节 Lab 内：本机缓存缺少固定模型或数据时会通过 `huggingface_hub` 下载，内存占用也更高。可选 `playwright`+Chromium 仅用于 `publication/convert_svgs.py`。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt

# 10 分钟跑通第一个 Lab（0.1 低秩结构）
python -m labs.v00.ch01_lowrank
# 期望：退出码 0，生成 outputs/v00/ch01.json 与两张 SVG
```

> 注意：章节 Lab 会重写已跟踪的 `outputs/` JSON 与 `plots/` SVG，个别 Lab 还会生成较大的 checkpoint；因此重跑后 `git status` 出现改动属于正常的复现差异。提交前不要把无意重跑产生的改动当作正文修订；需要恢复干净工作区时，可先核对差异，再用 `git checkout -- outputs plots`。

运行测试（基线 417 项；按 `requirements-lock.txt` 安装后无需额外装包）：

```bash
python -m pytest -q
```

阅读入口：

1. 想先读全书：`book/大模型教科书_v2.3_全本阅读版.md`（26,100 行、3,932,086 字节，SHA-256 `a9c5d1f8a2f9f22105c4a3f983767d3caeeb00d09327fb2427892b6fd6e32d7b`）
2. 想看电子教学版 PDF：见 GitHub Releases 的 `v2.3-E1` 资产（不放进 git 历史；A4、1,505 页、20,319,093 字节，SHA-256 `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473`）
3. 想按章读 + 跑代码：`docs/PACKAGE_MAP.md` 有 67 章的正文 → 模块 → Lab → 输出 → 图 对照表
4. 想备课/教学：`docs/teacher_guide.md`、`docs/chapter_contracts.md`、`docs/appendices/`
5. 想了解版本与边界：`docs/EDITION_E1_20261227.md`、`docs/RELEASE_v2.3-E1.md`、`docs/README_DETAILED.md`

## 仓库结构

```text
.
├── README.md                     本文件（GitHub 首页）
├── book/                         全本阅读版 Markdown（与 v2.3-E1 PDF 正文一致）
├── docs/                         章节源文件、附录、教师用书、契约、规范、模拟验证
├── reports/                      历史项目报告（审计归档，不是教材正文）
├── publication/                  E1 排版构建脚本、模板、图 PNG 与生成的 LaTeX
├── review/                       模拟审稿记录（模拟流程，非真实同行评审）
├── legal/                        模拟法务审阅（审计材料，非真实律师、非法律意见）
├── llmbook/                      16 个子包的可复用 CPU 参考实现
├── labs/                         68 个章节 Lab + 前沿/公开数据试点
├── projects/                     10 个卷末项目（v01–v09 + 卷 0）
├── tests/                        63 个测试文件（基线 417 项）
├── tools/                        lint / 审计 / 事实核验 / 文档构建工具
├── data/open/                    公开数据与数据卡（许可各自独立，见 data/open/README.md）
├── outputs/                      122 个 JSON 证据（含 1.6 MiniGPT checkpoint）
├── plots/                        76 张 SVG 图
├── frontier/                     前沿锚点台账与分域快照
├── papers/                       BibTeX 文献库
├── logs/                         历史运行日志归档（见 logs/README.md）
├── dist/                         （不入 git）发布资产：E1 PDF / zip
├── CITATION.cff                  引用信息
├── CONTRIBUTING.md               勘误与贡献指南
├── SECURITY.md                   安全问题报告方式
└── LICENSE / NOTICE / LICENSES/  分许可说明
```

## 版本与证据边界

| 项目 | 当前状态 |
|---|---|
| 公开版本 | `v2.3-E1`（2026-12-27，电子教学版） |
| 正文 | 67 章、68 个 CPU Lab、10 个卷末项目、619 道原习题、8 册 256 道补充练习册、76 张 SVG、134 条前沿锚点 |
| 本版说明 | 公开版本号 v2.3-E1；67 章正文、68 个 CPU Lab、10 个卷末项目、附录 A–J、教师用书与 8 册补充练习册同版发布 |
| 测试 | 417 项通过（`python -m pytest -q`） |
| 审稿与法务 | 审稿、法务与读者记录均为模拟流程归档，不是真实同行评审、律师意见或试读 |
| 真实外部验证 | **0 名真实外部读者、0 家真实外部机构** |
| 许可 | 正文/插图/习题/附录/教师用书：CC BY-NC-SA 4.0；代码：MIT；第三方数据：各自数据卡 |

模拟材料仅用于流程自测，不应被表述为真实试读、真实第三方复算或真实律师意见。材料归档见 `docs/validation/simulated/README.md`、`review/README.md` 与 `legal/README.md`。

## 许可与使用

- **正文、插图、习题、附录、教师用书与审稿文档**：CC BY-NC-SA 4.0（署名—非商业性使用—相同方式共享）。
- **代码**（`llmbook/`、`labs/`、`projects/`、`tools/`、`tests/` 等）：MIT License。
- **第三方数据与模型**：不由本书重新许可；详见 `data/open/README.md`、各目录 `README.md` / `DATA_CARD.md` 与 `LICENSES/`。
- 课堂、自学与非商业分享可直接使用；**商业出版、付费发行或商业培训需另行取得著作权人许可**。

## 引用

当前引用信息见 `CITATION.cff`。建议格式：

> 赵震.《大模型教科书》v2.3-E1 电子教学版[EB/OL]. 2026-12-27.

引用具体章节或数据时，请同时注明公开版本号 `v2.3-E1` 与对应 SHA-256；正式出版后以出版社版本为准。

## 贡献与反馈

- 勘误：使用 `.github/ISSUE_TEMPLATE/errata.md`，写清**文件路径 + 行号/节号 + 复现命令或依据**。
- 贡献流程与本地检查：见 `CONTRIBUTING.md`。
- 行为准则：对事不对人；引用他人材料注明来源与许可；不要提交第三方或未获许可的模型权重（可重建的教学 checkpoint 除外）或未获许可的数据。
- 安全问题（如仓库中发现敏感信息）：见 `SECURITY.md`，不要在公开 Issue 里贴敏感内容。
- 如果这本教材对你有用，欢迎 Star 本仓库或提交勘误 Issue；这有助于更多读者发现它。

## 详细材料

- 版本说明：`docs/EDITION_E1_20261227.md`
- 发布说明（资产与哈希）：`docs/RELEASE_v2.3-E1.md`
- 包与文件地图：`docs/PACKAGE_MAP.md`
- 详细文档索引与维护说明：`docs/README_DETAILED.md`
- 版本记录：`CHANGELOG.md`
- 已知勘误：`docs/V2.3.1_ERRATA.md`
- 模拟审稿说明：`review/README.md`
- 模拟法务审阅：`legal/README.md`（**非真实律师、不构成法律意见**）
- AI 辅助生成与审阅披露：`AI_GENERATION_DISCLOSURE.md`
- 数据许可说明：`data/README.md`、`data/open/README.md`

---

**一句话**：这是一本“把公式讲清楚、把实现跑通、把结论边界说明白”的 CPU-only 大模型教材；它可复现、可纠错、可教学使用，但**不是正式出版物**，审稿与读者结论均为**模拟**。