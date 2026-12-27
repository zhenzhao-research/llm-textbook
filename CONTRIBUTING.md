# 贡献与勘误指南

感谢你帮助改进《大模型教科书》。

## 报告问题

1. 先搜索 `docs/V2.3.1_ERRATA.md` 与已有 issue，避免重复。
2. 使用 `.github/ISSUE_TEMPLATE/errata.md` 提交，写清**文件路径 + 行号/节号 + 复现命令或依据**。
3. 涉及代码/读数时，附 `python -m ...` 命令、`outputs/...json` 关键字段与环境（Python、torch/numpy 版本、seed）。
4. 涉及论文引用时，给出 DOI/arXiv 链接与原文页/节。

## 修改流程

- 小修（错字、链接、图注）：直接提 PR，说明改前/改后；不要改历史报告中的旧读数。
- 大修（公式、API、实验读数、章节契约）：先开 issue 对齐口径，再改正文与对应 `outputs/`/测试，最后同步 `docs/appendices/`、`docs/chapter_contracts.md` 与 `CHANGELOG.md`。
- 禁止只改正文不改代码/JSON，或只手改附录 D（应由 `python tools/build_appendices.py` 重新生成）。

## 本地检查（提交前）

```bash
python -m pytest -q
python tools/lint_chapters.py
python tools/lint_frontier.py --scope all
python tools/build_appendices.py
python tools/build_chapter_contracts.py
python tools/embed_figures.py
python tools/check_repo_consistency.py
```

`python tools/check_repo_consistency.py` 会重跑阅读层生成器并检查路径、版本与哈希；只做快速检查时可加 `--skip-generated`（不重跑生成器）。

## 贡献许可

提交 PR、补丁或其他贡献即表示你同意：代码类贡献按 MIT License 进入本仓库，文档、图表、习题与审稿类贡献按 CC BY-NC-SA 4.0 进入本仓库（与 `LICENSE` 的分层一致）；你确认有权提交该内容。第三方材料请单独注明来源与许可，不得提交未获许可的数据、模型权重或大段转载文本。

## 模拟与真实证据边界

- 不得把 `docs/validation/simulated/` 的模拟结果写成真人试读、教师试讲或第三方机构报告。
- 外部验证状态以 `README.md` 与 `review/` 的记录为准；未执行就写“未执行”。

## 行为准则

讨论对事不对人；引用他人材料请注明来源与许可；不要提交第三方或未获许可的模型权重（可重建的教学 checkpoint 除外）或未获许可的数据。


## 联系作者

- 作者不公开个人邮箱，避免个人信息暴露；所有勘误、问题与改进建议统一走 `.github/ISSUE_TEMPLATE/errata.md` 或 PR。
- 如无法使用代码托管平台，请通过课程/出版合作方转达；正式出版时由出版方提供公开联系页。
- 提交时请写清文件路径 + 行号/节号 + 复现命令/环境（Python、torch/numpy 版本、seed），便于复核。

## 格式范围

- 唯一源格式是 Markdown；全本阅读版由 `tools/build_full_reading.py` 自动合并，不手改两份。
- 当前版本提供 Markdown 阅读版与 `v2.3-E1` 电子教学版 A4 PDF（非正式出版；见 `docs/EDITION_E1_20261227.md`）；HTML 抽章烟测见 `docs/format_smoke.md`。EPUB、正式出版级书签/分页与资源打包在正式出版阶段执行，不作为本版交付承诺。
