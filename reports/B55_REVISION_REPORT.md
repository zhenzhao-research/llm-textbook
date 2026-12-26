# B55 修订报告：Qwen 三 seed 稳定性、冷启动全量复核与外部验证准备

日期：2026-12-26。范围：0 新锚点、不改 67 章结构、不改正文 101 条读数门禁；唯一新增实验为 9.2 `shportko2026paraphrase` 的 Qwen 多 seed 稳定性扩展；另建立外部验证待执行工作包（`docs/validation/`）。

## 1. 交付摘要

- 新增实验：`labs/frontier/b55_qwen_seed_stability.py` → `outputs/vApp/b55_qwen_seed_stability.json`（**9/9 断言**，冷启动无缓存，`runtime_sec=1044.812`，峰值 RSS **2979.1 MB**，4 核 4 线程）。
- 核心结果：Qwen seed 52/53/54 平均 AUROC gap 分别为 **0.11065 / 0.11525 / 0.117425**（均值 0.114442±0.003459），三次都小于 B54 T5 三 seed 的最小值 0.194725；Qwen seed 52 冷启动重生成 200 条与 B53 严格 Qwen 指标 **9 个字段 max abs diff = 0.0**。
- 重要降级：Qwen 攻击后排名 **跨 seed 不稳定**（seed 52/54 集成第 1，seed 53 TF-IDF 第 1；TF-IDF 第 1 共 1 次、集成第 1 共 2 次），不能把 B53 单 seed 的“集成仍第 1”写成 seed 稳定结论。
- 用户口径：跨机器、跨 torch/CPU 版本的确定性**直接忽略、不纳入指标**；实验只要求同机稳定复现，本轮冷启动已证明同机同版本依赖下可逐条复现。
- 外部验证：1000 名外部读者试读与第三方独立复算 **尚未真实执行**（真实状态：0/1000；0 家联系、0 家签约、0 份机构报告）；本轮只交付可直接投放/可直接询价的文档包，不伪造参与记录或机构报告。

## 2. B55 实验设计与运行

- 数据：`data/open/hc3/open_qa.jsonl`（SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`，1,187 题→964 对，按题 764/100/100 对；测试 100 对=200 条）。
- 严格 AI-only 协议：100 条人工文本在所有 seed 评估中原样不变，只改写 100 条 AI 文本；`human_unchanged_by_seed={"52":true,"53":true,"54":true}`、`human_unchanged_count=100`、`n_ai_changed=100`。
- 改写器：Qwen2.5-1.5B-Instruct GGUF（`Qwen/Qwen2.5-1.5B-Instruct-GGUF`，revision `91cad51170dc346986eccefdc2dd33a9da36ead9`，GGUF SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`，1,117,320,736 字节，Apache-2.0）；同 B52 prompt 与参数（temperature=0.25、top_p=0.9、n_ctx=512）。
- Seed 安排：seed 52 按 B52 顺序完整重生成 200 条，只在 100 条 AI 位置评估并对照 B53 冻结严格 Qwen；seed 53/54 各只改写 100 条 AI 文本。检测器只训练一次（同 B52/B53/B54 切分、超参与阈值 0.5/0.59/0.715/0.565），NLI 使用 `cross-encoder/nli-deberta-v3-xsmall`（SHA-256 `4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9`，Apache-2.0）。
- 运行模式：`cold_no_cache`，首轮生成缓存全部丢弃重算；三 seed 均 `cache_reused=false`、`n_new=200/100/100`，生成 token 数 8204/4268/4221。

## 3. 最终读数（冷启动重跑冻结版）

| seed | 词 Jaccard | NLI 最小蕴含 | NLI≥0.8 比例 | 平均 AUROC gap | 集成 AUROC | 集成 acc | 攻击后排名（AUROC） | 照抄 |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| 52 | 0.706865 | 0.526913 | 0.48 | 0.11065 | 0.8657 | 0.77 | 集成 → TF-IDF → DistilBERT → 风格 RF | 0 |
| 53 | 0.711532 | 0.491812 | 0.47 | 0.11525 | 0.8592 | 0.76 | TF-IDF → 集成 → DistilBERT → 风格 RF | 0 |
| 54 | 0.717113 | 0.546453 | 0.53 | 0.117425 | 0.8583 | 0.75 | 集成 → TF-IDF → DistilBERT → 风格 RF | 1 |

- 三 seed 汇总：`mean_auroc_gap={mean:0.114442, sd:0.003459, min:0.11065, max:0.117425}`；`mean_accuracy_gap={mean:0.155417, sd:0.007638, min:0.14875, max:0.16375}`；`ensemble_auroc_gap={mean:0.118033, sd:0.004038, min:0.1134, max:0.1208}`；`ensemble_auroc={mean:0.861067, sd:0.004038, min:0.8583, max:0.8657}`；词 Jaccard 均值 0.711837（sd 0.005131）；NLI 最小蕴含均值 0.521726（sd 0.027687）。
- 三 seed FPR 全部不变（0.20/0.16/0.15/0.09）；`all_seeds_fpr_unchanged=true`。
- 与 B54 T5 对照：Qwen 三 seed gap 最大值 0.117425 < T5 三 seed 最小值 0.194725；Qwen 词 Jaccard 最大值 0.717113 < T5 最小值 0.866491；T5 与 Qwen 的差距远大于 Qwen 采样噪声（sd 0.003459），但仍是两个小改写器、100 对测试、单阈值的观察，不是因果证明。
- 排名稳定性：`tfidf_rank1_count=1`、`ensemble_rank1_count=2`；Qwen 攻击后排名跨 seed 不稳定，正文和附录 I 已同步降级表述。
- 质量/语义边界：NLI 仍非人评，不是语义等价认证；三 seed `exact_match_count` 为 0/0/1，空输出均为 0。

## 4. 系统观测（冷启动，4 核 4 线程）

- 总耗时 `1044.812s`：Qwen 生成 `582.498s`、NLI `44.059s`、干净训练 `375.384s`、攻击评估 `38.25s`。
- Qwen 三 seed：`generation_sec/completion_tokens/tokens_per_sec = 276.309/8204/29.691、142.502/4268/29.95、163.687/4221/25.787`。
- 峰值 RSS `2979.1 MB`（进程高水位，Linux `ru_maxrss`；不是隔离阶段内存或部署时延）；检查点 start 749.0 → after_nli 2612.3 → after_detector_training 2979.1 MB。
- 首轮 8/9 断言是脚本把完整 200 条改写输出误当人工原样比较的实现 bug；修复为按 seed 记录 100 条人工位置是否原样后，第二轮冷启动 9/9 通过，指标与首轮一致。最终冻结 JSON 为第二轮版本。

## 5. 断言清单（9/9）

`provenance_and_strict_ai_only_protocol`、`clean_metrics_reproduce_b52`、`qwen_three_seed_stability_recorded`、`qwen_seed52_reproduces_b53_frozen_metrics`、`qwen_seed_quality_nli_and_gap_recorded`、`all_seeds_fpr_unchanged`、`qwen_seed_gap_variation_recorded`、`rank_and_fpr_stability_recorded`、`system_observation_and_boundary_recorded`。

## 6. 外部验证准备（状态：待执行）

已创建 `docs/validation/` 8 个文件：

- `README.md`：状态表（Qwen 多 seed 已完成 B55；1000 读者 0/1000；第三方 0 家联系/0 家签约）与诚实边界。
- `1000读者试读试用_实施与招募方案.md`：10 卷×100 人分层配额、抽样与试读流程、45–60 分钟负担、质控、隐私/知情同意、统计计划。
- `1000读者试读试用_问卷与评分表.md`：同意项、理解测验、Likert 量表、开放题、有效样本规则。
- `1000读者试读试用_数据模板.csv`：仅表头的空数据模板，无伪造记录。
- `1000读者试读试用_招募文案.md`：社群/邮件招募文案。
- `第三方独立复算_工作说明书_SOW.md`：独立性、范围、交付物、验收、时间与费用栏。
- `第三方独立复算_任务清单与验收标准.md`：B52–B55 待复算命令、期望输出与容差。
- `第三方独立复算_候选机构与询价邮件.md`：公开渠道候选、询价邮件草稿、未联系声明（候选：Skelf Research、北京市科学技术研究院/北京市计算中心、CODECHECK、BSI AI Performance；仅公开信息，未联系、未获承诺）。

**诚实边界**：AI 不能代替用户招募 1000 名真实外部读者，也不能冒用机构名义联系、报价、签约或伪造第三方复算报告。要真实执行，还需要用户提供：投放渠道、执行主体/合规与隐私责任方、激励预算、机构选择与授权联系、NDA/合同与费用。未获得真实回收数据与机构报告前，不得声称外部验证已完成。

## 7. 文档与测试同步

- `docs/volumes/v09/ch02.md` 9.2 新增“B55 Qwen 多 seed 稳定性”段；B54 边界句改为按用户口径不纳入跨机器/跨版本指标。
- `docs/appendices/I_cross_chapter_problems.md` 的 I.B53.2 追加 B55 三 seed 复核注记（说明排名种子依赖）。
- `docs/OUTPUT_SCHEMA.md` 新增第 26 节 B55（并修正第 25 节边界口径）。
- `README.md`：标题/状态/JSON 120/测试文件 55/pytest 391/B55 命令与边界；`data/open/README.md` 与 `data/open/hc3/DATA_CARD.md` 增 B55 条目；`docs/validation/README.md` 同步最终 SHA 与运行值。
- 新测试：`tests/test_b55_qwen_seed_stability.py`（8 项）；更新 3 个旧测试的 README 计数断言（`test_b51_sae_steering_pilot.py`、`test_b52_paraphrase_robustness.py`、`test_b54_t5_seed_stability.py`）以匹配 120 JSON/55 测试文件/391 项。
- 全量 `python -m pytest -q`：**391 passed**；`tools/lint_chapters.py` 6/6，`tools/lint_specs.py` 13/13，`tools/lint_frontier.py --scope all` 1550/1550，`tools/audit_readings.py` 101/101（详见第 8 节命令输出）。

## 8. 验收命令与结果

（见本报告末尾“验收记录”节，由命令实际输出回填。）

## 9. 边界与未完成项

- B55 仍为 HC3 `open_qa` 100 对=200 条、Qwen2.5-1.5B 与 T5-base 两个小改写器、单阈值；不改 B52/B53/B54 冻结 JSON，不新增锚点，不改正文 101 条读数与 67 章结构。
- Qwen 攻击后排名跨 seed 不稳定是真实观察，不应写成“集成稳定第一”；T5 gap 大于 Qwen 在三 seed 下同向，但不能外推到其他改写器/域或生产流量。
- 按用户口径，跨机器/跨 torch/CPU 版本确定性忽略，不再作为待办或扣分项；同机冷启动逐条复现已证明。
- 外部 1000 名读者试读、第三方独立复算未真实执行，是当前最主要未完成项，需要用户侧资源与授权，不能由 AI 冒充完成。
- 领域数据锚点仍为 0/18/12（公开小试点 0、需开源模型 18、需私有/大规模 12），本轮未变。

## 验收记录

- `python -m pytest -q`：**391 passed, 3 warnings in 92.15s**（exit 0）。
- `python tools/lint_specs.py`：**13/13 checks passed; chapters=67, hours=534.0**（exit 0）。
- `python tools/lint_frontier.py --scope all`：**1550/1550 checks passed; scope=all, as_of=2026-12-25, 18m=2025-06-25..2026-12-25**（exit 0）。
- `python tools/audit_readings.py`：**readings=101/101 stale=18/18 all_ok=True**（exit 0）。
- `python tools/audit_depth.py`：**SPECIAL: PASS; below_target=0**（exit 0；3.5/4.7 红线保持）。
- 数量核对：`outputs/` JSON **120**、`tests/test_*.py` **55**、测试收集 **391**。
- 新产物 SHA-256：`b55_qwen_seed_stability.json` `6b0f93185babd1fabb60d197e731cd8d5dd4532961612f007991ed5dc60f226a`；`b55_qwen_seed_stability.py` `b349b46abaea14b5636e3fcb8b77b50911bef18e7e193620a71b106e347a5770`；`test_b55_qwen_seed_stability.py` `903e6c3731fc4a6ded48095b1bd83a528a2b89a99f413a038fc6101204bbb3ee`。