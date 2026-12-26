# B54 T5 三 seed 稳定性与冷启动复核报告（9.2 `shportko2026paraphrase` + 测试 383 项）

> 日期：2026-12-26｜范围：回应 B53 十专家复评中最集中的两项短板——“T5 第二改写器只有单次采样、没有稳定性与不确定性”和“没有冷启动无缓存复跑、内存/吞吐/分阶段耗时观测”。B54 保持 B53 严格 AI-only 协议（100 条人工测试原样、只改写 100 条 AI 测试）与检测器单次训练冻结，把 T5 扩到 seed 53/54/55 三次采样，并做冷启动无缓存全量复跑；未新增锚点、未修改 B52/B53 冻结 JSON、未改正文 101 条读数。
> 口径：沿用用户锁定口径——**允许开源数据集与开源权重；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题；不使用多 agent 方案**。B54 全部在云主机 CPU 执行，**0 积分**；模型权重不进仓库/zip。

## 1. B54 改动总览

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| T5 三 seed 稳定性 | `Vamsi/T5_Paraphrase_Paws`（MIT）仅改写 100 条 AI 文本，seed 53/54/55；100 条人工原样；检测器只训练一次（同 B52/B53 切分/seed/超参/阈值） | 词 Jaccard 0.866491/0.872760/0.870316，均 > Qwen 0.706865；平均 AUROC gap 0.194725/0.204475/0.2219（均值 0.207033、sd 0.013767、min 0.194725），三次均 > Qwen 0.11065 |
| 排名与 FPR 稳定性 | 三 seed 分别重算四检测器 AUROC、gap、rank、FPR | 三 seed 攻击后排名均为 TF-IDF 第 1、集成第 2、DistilBERT 第 3、风格 RF 第 4；TF-IDF 3/3 次第 1，集成 0/3 次第 1；集成 FPR 均保持 0.09（四检测器 0.20/0.16/0.15/0.09 全部不变） |
| NLI 三 seed 变异性 | 每个 seed 对 100 条 AI 改写做原→改写、改写→原双向 NLI，取最小蕴含 | 最小蕴含均值 0.510759/0.518121/0.542692（均值 0.523857、sd 0.016721、min 0.510759、max 0.542692）；≥0.8 比例 0.43/0.45/0.46；仍非人评、不是语义等价认证 |
| 冷启动无缓存复跑 | `B54_NO_CACHE=1`：重新生成 Qwen 200 条 + T5 三 seed 各 100 条，重训干净检测器并复算全部指标；逐条对比 B52/B53 冻结缓存 | Qwen 200/200 与 B52 缓存逐条一致（word Jaccard 1.0）；T5 seed 53 100/100 与 B53 缓存逐条一致（word Jaccard 1.0）；干净集 `max abs diff=0.0`；四阈值 0.5/0.59/0.715/0.565 一致；Qwen 严格 AI-only 与 T5 seed 53 指标逐项等于 B53 冻结值 |
| 系统观测 | 记录冷启动分阶段耗时、Linux `ru_maxrss` 峰值 RSS 检查点、Qwen/T5 completion tokens 与 tokens/s、CPU/线程数 | 总耗时 903.57s（Qwen 442.011s、T5 126.092s、NLI 19.848s、训练 256.82s、评估 52.096s）；峰值 RSS 3053.2 MB；Qwen 18.561 token/s、T5 95.488–100.791 token/s；4 核 / 4 线程 |
| 文档与测试 | 9.2 追加 B54 稳定性与冷启动段；附录 I 的 I.B53.2 增 B54 三 seed 复核注记；Schema 第 25 节；README、`data/open/README.md`、HC3 数据卡同步；新增 `tests/test_b54_t5_seed_stability.py`（8 项） | JSON **119** 个、SVG（`plots/`）**76** 个、测试文件 **54** 个；全量 pytest **383 passed**；台账保持 **84 行/83 唯一已进 Lab + 50 条文献锚点**，领域数据 0/18/12；正文读数 101/101 |

**未改动**：67 章结构与 10 个固定 H2、B46–B53 冻结 JSON、`outputs/vApp/b52_paraphrase_robustness.json`、`outputs/vApp/b53_paraphrase_protocol_replication.json`、`papers/bibliography.bib`、`frontier/anchors.yaml`、`readings_manifest.yaml`、附录 J 的 9 道边界小题。

## 2. 回应 B53 专家评审的短板

B53 十专家模拟均分 9.86（未达 9.9），分项：课程 9.82、LLM 预训练 9.72、数据工程 9.88、推理解码 9.72、系统 9.82、评测复现 9.98、教材编辑 9.90、学术前沿 9.98、习题负荷 9.80、形式一致性 9.96。评审集中的短板与 B54 处理如下：

| B53 短板 | B54 处理 | 是否已实质补上 |
|---|---|---|
| T5 第二改写器只跑一次（单 seed），0.194725 可能是单次采样偶然值 | seed 53/54/55 三次独立采样，逐 seed 复算质量、NLI、四检测器指标/gap/rank/FPR | 是：三次全部 > Qwen 0.11065，均值 0.207033、sd 0.013767、min 0.194725，方向与排名未翻转；但仅 3 seed 且只覆盖 T5，不是全改写器族方差 |
| 没有冷启动无缓存复跑，无法证明冻结读数不是缓存/残留偶然产物 | `B54_NO_CACHE=1` 全量重生成 Qwen 200 条与 T5 三 seed，重训检测器并逐条对冻结缓存比对 | 是：Qwen 200/200、T5 seed 53 100/100 逐条一致，干净集 max abs diff 0.0，Qwen/T5 seed 53 读数逐项等于 B53 |
| 没有 CPU 内存/吞吐/分阶段耗时观测，读者无法判断“同机能稳定复现”的代价 | 记录 4 核/4 线程、Linux `ru_maxrss` 峰值与检查点、分阶段耗时、Qwen/T5 completion tokens 与 token/s | 是：903.57s、峰值 RSS 3053.2 MB、Qwen 18.561 token/s、T5 95.5–100.8 token/s；但 `ru_maxrss` 是进程高水位，不是隔离阶段内存或部署时延 |
| 无外部试做 / 无人类读者验证 | B54 未做（用户口径下不要求真人试做；若要做需另立批次） | 否，继续标注为缺口 |
| 领域数据锚点仍 0/18/12 | B54 未变（本批聚焦 9.2 稳定性） | 否，按既有口径保留三档分诊 |

## 3. 协议、实现与运行方式

- 协议：与 B53 完全一致——测试集 100 对 = 200 条文本，其中 **100 条人工文本原样不动**，只把 **100 条 AI 文本**替换为改写文本；因此任一检测器的 FPR 在攻击前后必须逐位相等，B54 对三 seed 均显式核对 `fpr_unchanged_all=true`。
- 检测器：与 B52/B53 相同——TF-IDF+LR、16 维风格 RF、DistilBERT（2 epoch）、三者平均集成；切分、训练 seed（52）、超参、验证集调出的阈值（0.5/0.59/0.715/0.565）全部沿用；干净检测器只训练一次，三个 T5 seed 共用。
- T5 采样：`temperature=1.0, top_k=50, top_p=0.95, batch=8, max_new_tokens=110`，seed 53/54/55；每个 seed 只改写 100 条 AI 文本；缓存 `/tmp/b54_t5_ai_seed_{53,54,55}.json`，不覆盖 B52/B53 缓存。
- Qwen 冷启动：`Qwen/Qwen2.5-1.5B-Instruct-GGUF` Q4_K_M，prompt、`temperature=0.25/top_p=0.9/seed=52/n_ctx=512` 与 B52 相同，重生成 200 条；逐条与 `/tmp/b52_paraphrase_cache.json` 比较。
- 两种运行模式：`B54_NO_CACHE=1` 为冷启动全量重生成（最终冻结 JSON 用此模式）；默认/`B54_REUSE_CACHE=1` 为复用缓存复跑（419.725s，用于脚本逻辑核对，不覆盖最终 JSON）。
- 代码：`labs/frontier/b54_t5_seed_stability.py`；冻结 JSON：`outputs/vApp/b54_t5_seed_stability.json`（SHA-256 `f598bbc0279c3ec552ee1e85a8e97a604901153f4bb72506227f064cf2e4301e`），`lab=b54_t5_seed_stability`、`seed=54`、`seeds_t5=[53,54,55]`、`n_anchors=0`、`assertions_total=9`、`assertions_passed=9`、`runtime_sec=903.57`。

## 4. T5 三 seed 稳定性读数

### 4.1 逐 seed 主表（100 条 AI 改写；100 条人工原样）

| seed | 词 Jaccard | 字符 3-gram | 长度比 | 照抄 | 最小双向 NLI | NLI ≥0.8 | 平均 AUROC gap | 平均 acc gap | 集成 AUROC | 集成 acc | 集成 AUROC gap | 集成 acc gap | 攻击后排名（AUROC 降序） |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 53 | 0.866491 | 0.815883 | 1.012879 | 3 | 0.510759 | 0.43 | 0.194725 | 0.201250 | 0.7758 | 0.710 | 0.2033 | 0.230 | TF-IDF > 集成 > DistilBERT > 风格 RF |
| 54 | 0.872760 | 0.825510 | 1.020378 | 1 | 0.518121 | 0.45 | 0.204475 | 0.218750 | 0.7651 | 0.670 | 0.2140 | 0.270 | TF-IDF > 集成 > DistilBERT > 风格 RF |
| 55 | 0.870316 | 0.821053 | 0.977182 | 0 | 0.542692 | 0.46 | 0.221900 | 0.228750 | 0.7528 | 0.655 | 0.2263 | 0.285 | TF-IDF > 集成 > DistilBERT > 风格 RF |
| 均值 | 0.869856 | 0.820815 | 1.003480 | 1.33 | 0.523857 | 0.4467 | 0.207033 | 0.216250 | 0.764567 | 0.6783 | 0.214533 | 0.2617 | 三 seed 排名一致 |
| 标准差 | 0.003160 | 0.004818 | — | — | 0.016721 | 0.015275 | 0.013767 | 0.013919 | 0.011509 | 0.028431 | 0.011509 | 0.028431 | — |

### 4.2 稳定性结论（只陈述本批证据能支持的部分）

- **方向稳定**：三个 T5 seed 的平均 AUROC gap 全部大于 Qwen 严格 AI-only 的 0.11065（最小 0.194725，仍高 0.084075）；三个 seed 的词 Jaccard 全部高于 Qwen 0.706865。B53 的“T5 词面更保守但检测器 gap 更大”不是 seed 53 的偶然值。
- **差距大小有波动**：平均 AUROC gap 从 0.194725 到 0.2219（极差 0.027175，sd 0.013767）；集成 AUROC 从 0.7758 到 0.7528（sd 0.011509）；NLI 最小蕴含均值从 0.510759 到 0.542692（sd 0.016721）。这些波动说明单 seed 点估计不够，B54 用三 seed 范围与 sd 呈现不确定性，不把 0.207033 当精确真值。
- **排名稳定**：三 seed 攻击后排名均为 TF-IDF 第 1、集成第 2、DistilBERT 第 3、风格 RF 第 4；TF-IDF 3/3 次第 1，集成 0/3 次第 1。B53 的“TF-IDF 反超集成”在三 seed 间保持，但集成与 TF-IDF 在第 53 seed 仅差 0.0016，差距很小，不能写成“TF-IDF 稳定碾压集成”。
- **FPR 稳定**：三 seed 四检测器 FPR 全部保持 0.20/0.16/0.15/0.09（`fpr_attacked_minus_clean=0.0`），符合严格 AI-only 协议；任何 FPR 变化都会直接违反协议预期。
- **NLI 非人评**：三 seed NLI 最小蕴含均值 0.5108–0.5427，只说明语义蕴含模型分数的波动范围，不是人评语义保持率，也不能替代人工自然度/事实一致性审查。

## 5. 冷启动复现与逐条一致性

运行命令：`B54_NO_CACHE=1 python -u -m labs.frontier.b54_t5_seed_stability`；最终 JSON 的 `provenance` 与 `system_observation` 均标记 `run_mode=cold_no_cache`。

| 对比对象 | 样本量 | 一致数 | 平均词 Jaccard | 结论 |
|---|---:|---:|---:|---|
| 冷启动 Qwen 重生成 vs B52 冻结缓存 `/tmp/b52_paraphrase_cache.json` | 200 | 200/200 | 1.000000 | 逐条完全一致 |
| 冷启动 T5 seed 53 vs B53 冻结缓存 `/tmp/b53_t5_ai_cache.json` | 100 | 100/100 | 1.000000 | 逐条完全一致 |
| 冷启动重训干净检测器 vs B52 冻结干净读数 | 4 检测器 | max abs diff = 0.0 | — | AUROC/acc 完全一致 |
| 冷启动 Qwen 严格 AI-only vs B53 冻结严格 Qwen | 全指标 | 全部相同 | — | 集成 AUROC 0.8657、acc 0.77、FPR 0.09、平均 gap 0.11065、acc gap 0.14875 |
| 冷启动 T5 seed 53 vs B53 冻结 T5 | 全指标 | 全部相同 | — | 集成 AUROC 0.7758、平均 gap 0.194725、acc gap 0.20125、词 Jaccard 0.866491 |

- 三 seed 中只有 seed 53 可与 B53 缓存逐条对照；seed 54/55 是 B54 新增，无外部冻结缓存可比，只能报告其自身读数与三 seed 方差。
- 该结果只证明“本机、同版本依赖与同执行者下可逐条重复”，不等于跨机器、跨 torch/CPU/算子版本、跨量化后端的确定性；跨环境复现仍需固定依赖与权重哈希另测。
- 冷启动与缓存版单看最终指标相同，但冷启动重生成 Qwen/T5 文本后的文本逐条一致性（200/200、100/100）比“指标接近”更强，排除了缓存错位或旧文件残留的嫌疑。

## 6. 系统观测（冷启动，4 核 CPU / 4 线程）

| 阶段/指标 | 读数 | 说明 |
|---|---:|---|
| Qwen 重生成 | 442.011s | 200 条；8,204 completion tokens；18.561 token/s |
| T5 seed 53 / 54 / 55 | 41.105s / 42.835s / 42.152s | 各 100 条；4,143 / 4,190 / 4,025 tokens；100.791 / 97.817 / 95.488 token/s |
| T5 三 seed 合计 | 126.092s | 约 12,358 generated tokens |
| 双向 NLI（三 seed × 100 条） | 19.848s | 仍非人评 |
| 干净检测器训练 | 256.820s | TF-IDF + 风格 RF + DistilBERT 2 epoch + 集成，训练一次 |
| 攻击评估（三 seed × 四检测器） | 52.096s | 含逐 seed gap/bootstrap/排名 |
| 全流程总耗时 | 903.570s | 约 15.1 分钟；含加载/保存等未单列开销 |
| 进程峰值 RSS | 3053.2 MB | Linux `ru_maxrss` 高水位 |
| RSS 检查点：启动 | 749.3 MB | 进程启动后 |
| RSS 检查点：Qwen 后 | 2614.2 MB | Qwen 权重/上下文释放后仍保留分配器高水位 |
| RSS 检查点：T5 各 seed 后 / NLI 后 | 2614.2 MB | 高水位未再上升 |
| RSS 检查点：检测器训练后 / 评估后 | 3053.2 MB | DistilBERT 训练抬高进程高水位 |

- `ru_maxrss` 是进程高水位，不是隔离阶段内存、峰值增量或生产部署内存；检查点相等表示没有超过此前高水位，不表示阶段内只用了该增量。
- 分阶段耗时（442.011 + 126.092 + 19.848 + 256.82 + 52.096 = 896.867s）与总耗时 903.570s 的 6.703s 差额为加载/初始化/保存等开销。
- 吞吐（18.561 / 95.488–100.791 token/s）是此 4 核云主机上的批次生成速度，不是单请求生产延迟，也不是 GPU 对比数据。

## 7. 九条断言（9/9 通过）

| # | 断言 | 关键证据 |
|---:|---|---|
| 1 | `provenance_and_strict_ai_only_protocol` | HC3/T5/NLI/Qwen 哈希；`human_unchanged_count=100`、`n_ai_changed=100`、`clean_test_n=200` |
| 2 | `clean_metrics_reproduce_b52` | `max_abs_diff_vs_b52=0.0`；阈值 0.5/0.59/0.715/0.565 一致 |
| 3 | `t5_three_seed_stability_recorded` | 三 seed 质量/NLI/检测器指标、均值、sd、min、max |
| 4 | `t5_mean_gap_exceeds_b53_qwen_all_seeds` | 0.194725/0.204475/0.2219 全部 > 0.11065；均值 0.207033 |
| 5 | `t5_lexical_conservatism_recorded` | 三 seed 词 Jaccard 0.866491/0.872760/0.870316 均 > Qwen 0.706865 |
| 6 | `nli_variation_recorded_not_human_eval` | NLI 三 seed 均值与边界；`nli_not_human_eval` 显式记录 |
| 7 | `rank_and_fpr_stability_recorded` | TF-IDF 3/3 第 1、集成 0/3 第 1；四检测器 FPR 全不变 |
| 8 | `system_observation_and_run_mode_recorded` | 冷启动模式、峰值 RSS、分阶段耗时、tokens/token/s、4 核/4 线程 |
| 9 | `boundary_and_protocol_correction_recorded` | B52 双向协议记录、B53 严格协议对照、B54 边界声明 |

## 8. 文档、测试与门禁

- 9.2：在 B52/B53 试点段之后追加“B54 稳定性与冷启动复核”段，记录三 seed gap 均值 0.207033±0.013767、三次均 > 0.11065、TF-IDF 3/3 第 1、FPR 0.09 不变、冷启动 200/200 与 100/100 一致、903.57s、3053.2 MB、Qwen 18.561 token/s、T5 95.5–100.8 token/s，并写明 `ru_maxrss` 边界与“仍非人评/非 SOTA”。
- 附录 I：`I.B53.2` 增 B54 三 seed 复核注记（均值 0.207033、sd 0.013767、三次 TF-IDF 第 1、冷启动 200/200 与 100/100），并把详解中“单一 seed”改为“B53 单一 seed，B54 扩到三个 seed”；附录 I 仍 22 题，没有为凑数新增题。
- Schema：`docs/OUTPUT_SCHEMA.md` 新增第 25 节，登记 B54 JSON SHA、字段、断言与边界。
- 数据文档：`data/open/README.md` 与 `data/open/hc3/DATA_CARD.md` 登记 B54 只复用既有权重/数据、不新增锚点，T5 三 seed 与冷启动逐条一致。
- README：标题改为 v2.3 B54；当前状态、代码清单、证据加固、测试计数、快速开始命令同步为 119 个 JSON、54 个测试文件、383 项 pytest、B54 报告。
- 测试：新增 `tests/test_b54_t5_seed_stability.py`（8 项：顶层/断言、provenance 与冷启动逐条一致、干净集复现、三 seed 质量/NLI/gap、方向与排名/FPR 稳定、Qwen 严格 AI-only 保持 B53、系统观测、文档与计数同步）；同步 B51/B52 的 README 计数断言到 119 JSON。
- 门禁（本机实跑）：`python -m pytest -q` **383 passed**（87.51s）；`tools/lint_specs.py` 13/13；`tools/lint_frontier.py --scope all` 1550/1550；`tools/lint_chapters.py` 6/6；`tools/audit_readings.py` 101/101、旧值 18/18；`tools/audit_depth.py` below_target=0、3.5 8,993/≤9,000、4.7 8,016/≥8,000；`tools/audit_open_data.py` 4/4；`tools/build_anchor_levels.py`：134 行/133 唯一锚点，84 行/83 唯一进 Lab（82 CPU 机制探针 + 2 解析探针），50 条文献锚点，triage 0/30/15/5，domain_data 0/18/12。

## 9. 本批边界与仍未解决的缺口

- **只扩了 T5 的 seed**：Qwen 严格 AI-only 仍为 B52/B53 的单个采样（seed 52），B54 只做了冷启动逐条复现，没有为 Qwen 另跑多个采样 seed；因此“改写器采样方差”只在 T5 上量化，不能直接外推到 Qwen。
- **冷启动仅单机**：903.57s、3053.2 MB、18.561/95.5–100.8 token/s 均来自当前 4 核云主机；跨硬件、跨 torch/CPU 版本、跨量化后端的确定性未验证；`ru_maxrss` 不是部署时延或隔离阶段内存。
- **样本与改写器仍小**：100 对=200 条测试文本、HC3 `open_qa` 单域、两个小改写器、单阈值；不能声称 SOTA 检测器、生产鲁棒性、跨域/跨模型泛化或“T5 改写更强是因果结论”。
- **NLI 不是人评**：三 seed NLI 只给蕴含分数变化，没有人工自然度/事实一致性评审；仍不把 NLI 当语义等价认证。
- **未补的专家意见**：无外部试做/人类读者验证；领域数据锚点仍 0/18/12；这两个缺口按用户口径不阻塞 CPU 可复现主线，但会在复评中如实标注。
- **评分口径**：B54 是否把十专家模拟均分推到 9.9 需按 B54 证据重新独立打分，见 `大模型教科书_十专家审核意见_B54.md`；本报告不预先宣称 9.9。