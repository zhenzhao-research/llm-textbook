# 大模型教科书（Large Model Textbook）

**v2.3-B72-E1 电子教学版（非正式出版）**  
从数学基础、语言模型与训练，到推理系统、RAG/Agent、多模态与评测安全的一本开源教材：**67 章正文 + 10 个卷末项目 + 68 个 CPU Lab + 附录 A–J + 教师用书 + 256 道薄弱章练习册**。

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License: CC BY-NC-SA 4.0 + MIT](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0%20%2B%20MIT-lightgrey.svg)](LICENSE)
[![CPU only](https://img.shields.io/badge/CPU-only-green.svg)](#快速开始)

> **重要声明（请先读）**
> - 本仓库是 **电子教学版（非正式出版）**，未经出版社三审三校，没有 ISBN。
> - 审稿与读者数据均为 **模拟**：`round_18`/`round_19`/`round_20`/`round_21`/`round_22` 各 100 个模拟专家席位（每轮，`is_simulated=true`）；另有 B71 1000 名模拟读者（`is_simulated=true`）；**真实外部验证为 0/1000 读者、0 家第三方机构**。
> - 正文、代码、图表与文档使用过 AI 辅助生成与修订；不构成真人审稿或第三方独立认证。
> - 公开面审阅记录：`round_18`（B72 全书，PASS 模拟，仍有 3 条 minor open：TB-3-004 长句、TB-6-003 overfull、TB-8-001 测评蓝图）；`round_19`（GitHub 发布结构，首轮 3 major 修复后 PASS 模拟）；`round_20`（GitHub 发布版独立复评，首轮 1 major + 2 minor 修复后 PASS 模拟）；`round_21`（GitHub 发布版独立复评，首轮 1 major + 2 minor 修复后 PASS 模拟）；`round_22`（GitHub 发布版独立复评，首轮 1 major + 2 minor 修复后 PASS 模拟，含 E1 包内许可引用同步）。另附 `legal/round_01/`、`legal/round_02/`、`legal/round_03/`、`legal/round_04/` 模拟外部法务复核（8 角色 32 席，**非真实律师、不构成法律意见**）。

## 这本书是什么

- **67 章**：卷 0–9 共 62 章正式稿 + 5 份样章，覆盖线性代数/概率/优化基础、语言模型与训练、数据/缩放、架构与效率、后训练与对齐、推理系统、RAG 与 Agent、多模态、评测与安全、领域方法与前沿。
- **68 个 CPU Lab**：全部可在无 GPU 的 Linux 环境运行；固定 seed、离线数据、不需要付费 API。
- **完整的教学闭环**：360 条学习目标、619 道原习题、256 道 B64–B71 错题回炉练习册、10 个卷末项目、章节契约与验收映射。
- **可核验的证据链**：122 个输出 JSON、76 张 SVG、134 条前沿锚点（132 条 arXiv 链接 + 2 条非 arXiv 链接）、源码/LaTeX/PDF 构建脚本。
- **透明的审稿记录**：22 轮教材审稿团记录（**全部为模拟审稿**）与模拟读者数据；不把模拟结果当真实市场验证。

## 快速开始

要求 Python 3.12（`>=3.12,<3.13`）。**不需要 GPU，不需要联网**（模型权重不随仓库分发）。主要依赖：`numpy`、`scipy`、`sympy`、`matplotlib`、`torch`（CPU）、`pandas`、`scikit-learn`、`transformers`、`peft`、`huggingface_hub`、`pyarrow` 等，完整清单见 `requirements-lock.txt`（已含测试与前沿 Lab 依赖；可选 `playwright`+Chromium 仅用于 `publication/convert_svgs.py`）。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt

# 10 分钟跑通第一个 Lab（0.1 低秩结构）
python -m labs.v00.ch01_lowrank
# 期望：退出码 0，生成 outputs/v00/ch01.json 与两张 SVG
```

运行测试（B72 基线 415 项；按 `requirements-lock.txt` 安装后无需额外装包）：

```bash
python -m pytest -q
```

阅读入口：

1. 想先读全书：`book/大模型教科书_v2.3_全本阅读版.md`（26,095 行，GitHub 版 SHA-256 `bdeb1641dbe3689b0188e1bc4e8c64ec8e3fe89c4df06306f513cfd093fa97cb`；交付包/审稿记录的规范版为 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`，仅差 2 行合并说明与 76 张图相对路径，正文一致，见 `book/README.md`）
2. 想看电子教学版 PDF：见 GitHub Releases 的 `v2.3-B72-E1` 资产（不放进 git 历史；SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`）
3. 想按章读 + 跑代码：`docs/PACKAGE_MAP.md` 有 67 章的正文 → 模块 → Lab → 输出 → 图 对照表
4. 想备课/教学：`docs/teacher_guide.md`、`docs/chapter_contracts.md`、`docs/appendices/`
5. 想了解版本与边界：`docs/README_DETAILED.md`、`CHANGELOG.md`、`docs/EDITION_E1_20261227.md`

## 仓库结构

```text
.
├── README.md                     本文件（GitHub 首页）
├── book/                         全本阅读版 Markdown（与 E1 PDF 正文一致）
├── docs/                         章节源文件、附录、教师用书、契约、规范、模拟验证
├── reports/                      历史批次报告（B0–B72）与修订记录
├── publication/                  E1 排版构建脚本、模板、图 PNG 与生成的 LaTeX
├── review/                       22 轮模拟审稿包（round_01–round_22）
├── legal/                        模拟外部顶级法务审阅（round_01–round_04；非真实律师、非法律意见）
├── llmbook/                      16 个子包的可复用 CPU 参考实现
├── labs/                         68 个章节 Lab + 前沿/公开数据试点
├── projects/                     10 个卷末项目（v01–v09 + 卷 0）
├── tests/                        63 个测试文件（B72 基线 415 项）
├── tools/                        lint / 审计 / 事实核验 / 文档构建工具
├── data/open/                    公开数据与数据卡（许可各自独立，见 data/open/README.md）
├── outputs/                      122 个 JSON 证据（含 1.6 MiniGPT checkpoint）
├── plots/                        76 张 SVG 图
├── frontier/                     前沿锚点台账与分域快照
├── papers/                       BibTeX 文献库
├── logs/                         历史运行日志
├── dist/                         （不入 git）发布资产：E1 PDF / zip
├── CITATION.cff                  引用信息
├── CONTRIBUTING.md               勘误与贡献指南
├── SECURITY.md                   安全问题报告方式
└── LICENSE / NOTICE / LICENSES/  分许可说明
```

## 版本与证据边界

| 项目 | 当前状态 |
|---|---|
| 底稿版本 | `v2.3-B72`（2026-12-26） |
| 电子教学版 | `v2.3-B72-E1`（2026-12-27，仅改封面/版本页/页眉/封底/元数据/文件名；正文不改） |
| 规模 | 67 章、68 个 CPU Lab、10 个卷末项目、619 道原习题、256 道练习册题、76 张 SVG、134 条前沿锚点 |
| 测试 | B72 基线 415 项通过（见 `reports/B72_REVISION_REPORT.md`） |
| 模拟审稿 | `round_18`（全书，100 席）+ `round_19`（GitHub 发布结构，100 席）+ `round_20`（GitHub 发布版独立复评，100 席）+ `round_21`（GitHub 发布版独立复评，100 席）+ `round_22`（GitHub 发布版独立复评，100 席）；均 PASS（模拟）；round_18 3 minor open；round_19/round_20/round_21/round_22 问题均已关闭 |
| 模拟法务 | `legal/round_01/`–`legal/round_04/`：8 角色 32 席的模拟外部法务复核（**非真实律师、非法律意见**） |
| 模拟读者 | 1000 名合成读者；理解 0.8953 / 五点 4.1159 / 推荐 8.5470（**模拟，非实测**） |
| 真实外部验证 | **0/1000 读者、0 家机构** |
| 许可 | 正文/插图/习题/附录/教师用书：CC BY-NC-SA 4.0；代码：MIT；第三方数据：各自数据卡 |

**不要把模拟数据写成真实试读、真实第三方复算或真实律师意见。** 所有模拟结果都带 `is_simulated=true`，见 `docs/validation/simulated/README.md`、`review/README.md` 与 `legal/round_04/README.md`。

## 许可与使用

- **正文、插图、习题、附录、教师用书与审稿文档**：CC BY-NC-SA 4.0（署名—非商业性使用—相同方式共享）。
- **代码**（`llmbook/`、`labs/`、`projects/`、`tools/`、`tests/` 等）：MIT License。
- **第三方数据与模型**：不由本书重新许可；详见 `data/open/README.md`、各目录 `README.md` / `DATA_CARD.md` 与 `LICENSES/`。
- 课堂、自学与非商业分享可直接使用；**商业出版、付费发行或商业培训需另行取得著作权人许可**。

## 引用

当前引用信息见 `CITATION.cff`。建议格式：

> 赵震.《大模型教科书》v2.3-B72-E1 电子教学版（模拟审稿，非正式审稿结论）[EB/OL]. 2026-12-27.

引用具体章节或数据时，请同时注明底稿版本 `v2.3-B72` 与对应 SHA-256；正式出版后以出版社版本为准。

## 贡献与反馈

- 勘误：使用 `.github/ISSUE_TEMPLATE/errata.md`，写清**文件路径 + 行号/节号 + 复现命令或依据**。
- 贡献流程与本地检查：见 `CONTRIBUTING.md`。
- 行为准则：对事不对人；引用他人材料注明来源与许可；不要提交模型权重或未获许可的数据。
- 安全问题（如仓库中发现敏感信息）：见 `SECURITY.md`，不要在公开 Issue 里贴敏感内容。

## 详细材料

- 详细项目记录（含 B0–B72 演进、数据、验证口径）：`docs/README_DETAILED.md`
- 版本记录：`CHANGELOG.md`
- 包与文件地图：`docs/PACKAGE_MAP.md`
- 已知勘误：`docs/V2.3.1_ERRATA.md`
- E1 电子教学版说明：`docs/EDITION_E1_20261227.md`
- E1 发布说明（资产与哈希）：`docs/RELEASE_v2.3-B72-E1.md`
- 模拟审稿说明：`review/README.md`
- 模拟法务审阅：`legal/round_01/legal_review_report.md`、`legal/round_02/legal_review_report.md`、`legal/round_03/legal_review_report.md`、`legal/round_04/legal_review_report.md`（**非真实律师、不构成法律意见**）
- AI 辅助生成与审阅披露：`AI_GENERATION_DISCLOSURE.md`
- 数据许可说明：`data/README.md`、`data/open/README.md`

---

**一句话**：这是一本“把公式讲清楚、把实现跑通、把结论边界说明白”的 CPU-only 大模型教材；它可复现、可纠错、可教学使用，但**不是正式出版物**，审稿与读者结论均为**模拟**。