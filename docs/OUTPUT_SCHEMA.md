# 输出与台账 Schema（v2.3-E1）

本文件说明章节课件输出、前沿台账与公开数据实验输出的公共约定。各章的具体 `metrics` 键以当前冻结 JSON 与对应章节的 Lab 规格为准。

## 1. 章节 Lab JSON 输出

- 路径：`outputs/vNN/chMM.json`，同章多 Lab 用 `outputs/vNN/chMM_<lab>.json` 区分（如 `outputs/v04/ch04_bandit.json`、`outputs/v04/ch04_rlvr.json`、`outputs/v00/ch01.json`）。
- 全部章节 Lab 使用 `write_json` 输出；`NaN` / `Inf` 写为 `null`，读者应把 `null` 视为不可用数值并检查对应断言。

### 1.1 顶层字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `chapter` | string | 章号，如 `"1.3"`、`"H.1"`、`"4.4"` |
| `seed` | int | 随机种子；章节 Lab 当前全部为 42 |
| `config` | object | 本次运行的完整可复现配置（模型维度、数据规模、超参） |
| `metrics` | object | 指标；键名与正文公式 / 字段对应，允许嵌套 |
| `assertions` | array | 断言列表，至少 1 条 |
| `runtime_sec` | float | 运行墙钟秒数（≥0） |
| `lab` | string（可选） | 区分同章多个 Lab，如 `"bandit"`、`"rlvr"`、`"lowrank"`、`"audit"` |
| `figures` | array[string]（可选） | 相对仓库根的 SVG 路径；无图则省略 |

### 1.2 assertion 对象

```json
{
  "name": "gradcheck_passed",
  "expected": true,
  "actual": true,
  "passed": true
}
```

四个字段全部必填：`name`（唯一可读名）、`expected`（阈值 / 方向 / 描述）、`actual`（实测值或列表）、`passed`（bool）。方向性断言把实测值放 `actual` 列表并写清顺序，例如 `"expected": "grpo_mean < none"`。

### 1.3 图表

- 章节课件图：`plots/vNN_chMM_slug.svg`，例如 `plots/v00_ch01_singular_spectrum.svg`、`plots/v04_ch04_rlvr_monitor.svg`、`plots/v08_ch01_overlap_audit.svg`。
- 写进 JSON 的 `figures` 列表；无图时省略字段。
- 图只呈现实验结果，不在图中嵌入未核验的前沿结论或公开模型排名。

## 2. `frontier/coverage.yaml`

- `policy_version: "v2.3"`、`default_policy: "required"`；67 章全部登记（66 章 `required` + 0.1 `exempt`）。
- 每章字段：`policy`（`required` / `exempt`）、`doc`、`chapter_class`（`A`–`D`）、`freshness`（`FAST` / `STABLE` / `EXEMPT`）、`last_verified_at`、`verified_by`。
- FAST 章 `last_verified_at` 距检查日 ≤90 天；STABLE ≤180 天；EXEMPT 跳过天数检查但检查 `revisit_on`（须晚于 `as_of` 且 ≤366 天）。
- `baseline_scope` 固定列出 `0.1, 1.3, 4.4, 5.1, 8.1` 五个基线章，供 `lint_frontier.py --scope baseline` 快速检查；`--scope all` 检查全部 67 章。
- 章号必须加引号，避免 YAML 把 `1.3` 解析成浮点。

## 3. `frontier/anchors.yaml`

```yaml
version: "v2.3"
checked_at: "2026-12-25"
process_checkpoint: "2026-12-25"
lookback_18m_start: "2025-06-25"
lookback_12m_start: "2025-12-25"
chapters:
  "1.3":
    chapter_class: "A"
    anchors:
      - bibkey: "lai2026msa2"
        title: "..."
        authors: "..."
        published: "2026-12-04"
        venue: "arXiv:2612.07395"
        url: "https://arxiv.org/abs/2612.07395"
        retrieved_at: "2026-12-25"
        evidence_tier: "B"
        kind: "preprint"
        status: "争议"
        reading: "extension"
        relation: "与本章/本节的关系，≥15 字"
        verified_at: "2026-12-25"
        verified_by: "卷 1 责任人"
```

- required 章锚点 ≥2；A/B/C 级合计 ≥2；至少 1 条在 12 个月窗口；`extension` ≤2、`debate` ≤1；每章 `bibkey` 唯一且必须出现在对应章文档中；`relation` ≥15 字。
- C 类章至少 1 条 `evidence_tier: "C"` 且 `kind` 属于允许列表（official_report / technical_report / model_card / system_card / official_spec / official_engineering_report / evaluation_report）。
- exempt 章 `anchors: []`，用 `excluded_candidates` 记录排除候选（`title/url/reason`）；章文档与卷级 `FRONTIER.md` 均须写“本卷无强近作章：X.Y”。
- D 级未核验信息只写进 `FRONTIER.md` 的“观察项（未核验）”，不写进 `anchors.yaml`，不引用为正文结论。

## 4. `frontier/vNN_FRONTIER.md`

- 每卷固定 7 个二级标题：`## 版头`、`## 近 18 个月关键进展`、`## 3 个争议`、`## 2 个可能被推翻的判断`、`## 观察项（未核验）`、`## 豁免说明`、`## 本卷学生延伸阅读 3–5 条`。
- 版头须写上次更新、下次复核、版次冻结日。
- 各卷负责人、核验周期与豁免见 `frontier/OWNERS.md` 与 `frontier/coverage.yaml`。

## 5. `papers/bibliography.bib`

- 所有 `anchors.yaml` 的 `bibkey` 必须在 BibTeX 中存在，且 `keywords` 含独立 token `frontier`。
- 统一的 BibTeX 是文献唯一事实源；`frontier/` 不另建 `frontier.bib`。
- C 级来源必须有机构、日期与来源类型；厂商自评须在 `note` 写“非同行评审 / 厂商报告”。

## 6. 确定性、错误与日志

- 库函数遇非法形状 / 非正参数抛 `ValueError`；测试覆盖边界。
- 章节 Lab 固定种子并在 `config` 写全超参；同一环境重跑结果允许浮点末位差异，但断言方向应一致。
- 前沿与公开数据实验有各自的 `seed` 字段、`provenance` / `boundary_note` 或等效边界说明；`runtime_sec` 是运行记录，不写成稳定性能承诺。
- 历史运行日志保存在 `logs/`，命名含实验轮次，属于过程材料，不是正文依据。

## 7. 前沿与公开数据实验输出

- 冻结输出在 `outputs/vApp/`，每个实验的章节、脚本入口与输出文件见 `docs/EXPERIMENT_INDEX.md`。
- 锚点等级与优先级台账：`outputs/vApp/anchor_verification_levels.json`、`outputs/vApp/anchor_priority.json`（schema 分别为 `llmbook.anchor_verification_levels.v2`、`llmbook.anchor_priority.v1`）；对应的可读台账为 `frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`、`frontier/ANCHOR_PRIORITY.md`、`frontier/DOMAIN_DATA_TRIAGE.md`。
- 正文读数自动核对：`frontier/readings_manifest.yaml`（当前 101 条 / 67 章）与 `outputs/vApp/audit_readings.json`。
- 公开数据与开源模型实验（LongPIBench 提示注入、CODS 2025 榜单预测效度、SmolLM2-135M 压缩交互及稳定性、tiny-SAE steering、HC3 改写攻击鲁棒性与多 seed 复核、领域数据试点）各输出文件均带 `boundary_note` 或等效边界字段；具体字段以冻结 JSON 为准。
- 实验是 CPU 机制切面，不是论文全量复现，也不构成 SOTA 排名或生产结论。

## 8. 公开数据与模型登记

- `data/open/README.md` 为总表；每个目录的数据卡记录来源、引用、许可、SHA-256、预处理与边界。
- 开源模型权重不进入仓库 / 交付 zip；脚本按固定 revision 与缓存目录环境变量按需加载。
- 数据卡中的“不能声称”边界与正文一致；更新数据卡时同步更新 `data/open/README.md` 与对应实验输出说明。