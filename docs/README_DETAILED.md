# 详细文档索引（v2.3-E1）

本文件是《大模型教科书》公开仓库的文档地图与维护说明；首次阅读请从根目录 `README.md` 开始。

## 1. 阅读与教学

- 全本 Markdown：`book/大模型教科书_v2.3_全本阅读版.md`。
- 67 章正文 / 样章（`docs/volumes/v00`–`v09` 62 章 + `docs/samples/` 5 篇）与 11 篇附录（`docs/appendices/`）；前言与教师用书见 `docs/00_front_matter.md`、`docs/teacher_guide.md`。
- 章节契约：`docs/chapter_contracts.md`（由 `tools/build_chapter_contracts.py` 生成）。
- 文档与代码地图：`docs/PACKAGE_MAP.md`（由 `tools/build_package_map.py` 生成）。
- 实验复现索引：`docs/EXPERIMENT_INDEX.md`。

## 2. 环境与安装

Python 3.12；在仓库根目录执行 `pip install -e .` 安装 `llmbook` 与依赖（含 `sympy`，完整版本见 `pyproject.toml` 与 `requirements-lock.txt`）。

## 3. 规范与接口

- 写作规范：`docs/STYLEGUIDE.md`。
- API 契约：`docs/API_CONTRACT.md`。
- 输出与 Schema：`docs/OUTPUT_SCHEMA.md`。
- 符号索引：`docs/SYMBOLS.md`。
- 勘误与修订：`docs/V2.3.1_ERRATA.md`。

## 4. 前沿与数据

- 前沿覆盖台账：`frontier/coverage.yaml`、`frontier/anchors.yaml`、`frontier/OWNERS.md`。
- 分卷快照：`frontier/v00_FRONTIER.md`–`v09_FRONTIER.md`。
- 锚点等级、分诊与优先表：`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`、`frontier/ANCHOR_PRIORITY.md`、`frontier/DOMAIN_DATA_TRIAGE.md`（均由 `tools/build_anchor_levels.py` / `tools/build_anchor_priority.py` 生成）。
- 公开数据登记：`data/open/README.md` 与各目录数据卡。

## 5. 校验与构建

```bash
python -m pytest -q
python tools/lint_specs.py
python tools/lint_chapters.py
python tools/lint_frontier.py --scope all
python tools/audit_readings.py
python tools/audit_depth.py
python tools/audit_open_data.py --no-write
python tools/check_repo_consistency.py
```

`check_repo_consistency.py` 可加 `--skip-generated` 跳过重跑生成器；`audit_open_data.py --no-write` 只校验不覆盖已跟踪 JSON。

重建入口：

```bash
python tools/build_chapter_contracts.py
python tools/build_package_map.py
python tools/build_appendices.py
python tools/build_anchor_levels.py
python tools/build_anchor_priority.py
python tools/build_full_reading.py
cd publication && python build_publication.py --out book_e1.tex
```

版本资产与哈希以 `docs/RELEASE_v2.3-E1.md`、`docs/EDITION_E1_20261227.md` 与仓库 Releases 为准。

## 6. 审阅与过程材料

- 模拟审稿、模拟法务与模拟读者记录保存在 `review/`、`legal/`、`docs/validation/`、`reports/`；这些过程档案保留各自轮次编号，不是教材正文，也不是真实外部评审、真实律师意见或真实读者数据。
- 历史编写规划归档：`docs/大模型教科书编写总规划_v2.3_前沿覆盖修订版.md` 保留 v2.3 编写阶段的 `B0`–`B25` 批次与旧书名说明，仅作为 `tools/lint_specs.py` 的结构基线，不代表当前完成状态。
- 历史运行日志：`logs/` 保留内部批次文件名与旧路径，属于过程归档，不是当前运行说明；见 `logs/README.md`。
- 真实外部验证：0/1000 读者、0 家第三方机构。
- AI 辅助生成与审阅披露：`AI_GENERATION_DISCLOSURE.md`。
- 许可说明：`LICENSE`、`NOTICE`、`LICENSES/`、`data/README.md`。