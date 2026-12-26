# B53 改写攻击协议纠正、T5 第二改写器与 NLI 扩展报告（9.2 `shportko2026paraphrase` + 附录 I 22 题 + 测试 375 项）

> 日期：2026-12-26｜范围：复核 B52 脚本时发现 `paraphrase_texts(llm, test_texts)` 实际改写了测试集全部 200 条文本（100 人工 + 100 AI），因此 B52 的 FPR 0.09→0.04 是“双向改写分布偏移”，不能解释为纯 AI 单侧逃逸。B53 不修改 B52 冻结 JSON，复用其缓存与完全相同的切分/训练，把协议纠正为“100 条人工测试原样、只改写 100 条 AI 测试”；新增 `Vamsi/T5_Paraphrase_Paws`（MIT）第二改写器与 `cross-encoder/nli-deberta-v3-xsmall`（Apache-2.0）双向 NLI 语义保持；附录 I 新增 2 道跨章加练题。
> 口径：沿用用户锁定口径——**允许开源数据集与开源权重；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**；用户明确不使用多 agent 方案。B53 全部在云主机 CPU 执行，**0 积分**；模型权重不进仓库/zip。

## 1. B53 改动总览

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 协议纠正 | 检查 B52 实际调用，改为严格 AI-only：100 条人工原样 + 100 条 AI 改写 | `human_unchanged=true`、`human_unchanged_count=100`、`n_ai_changed=100`；干净集与 B52 `max_abs_diff=0.0`、四阈值完全一致（0.5/0.59/0.715/0.565） |
| 第二改写器 | `Vamsi/T5_Paraphrase_Paws`（MIT，revision `0cdb80eb…`，model.safetensors 891,646,390 字节，SHA `f4a7d691…`）；只改写 100 条 AI 文本 | 词 Jaccard 0.866491（Qwen 0.706865）、字符长度比 1.012879（Qwen 1.125264）、完全照抄 3 条、空输出 0 |
| NLI 语义保持 | `cross-encoder/nli-deberta-v3-xsmall`（Apache-2.0，revision `a1508764…`，model.safetensors 283,353,172 字节，SHA `4e4fc497…`）；每条改写做原→改写与改写→原双向 NLI，取最小蕴含 | 最小蕴含均值 Qwen 0.526913 / T5 0.510759；≥0.8 比例 0.48 / 0.43；contradiction≥0.5 比例 0 / 0.02；仍无人评 |
| 严格 Qwen AI-only | 100 人工原样 + Qwen 改写 100 AI，使用 B52 冻结改写缓存 | 集成 AUROC 0.8657、acc 0.77、FPR 0.09（与干净完全一致）、FNR 0.03→0.37；平均 AUROC gap 0.11065、acc gap 0.14875；集成仍第 1 |
| T5 AI-only | 100 人工原样 + T5 改写 100 AI | 集成 AUROC 0.7758、acc 0.71、FPR 0.09；平均 AUROC gap 0.194725、acc gap 0.20125；TF-IDF 0.7774 反超至第 1 |
| 协议对照 | B52 双向 Qwen vs B53 严格 Qwen vs B53 严格 T5 | B52 集成 FPR 0.09→0.04 不出现于严格协议（B53 Qwen/T5 集成 FPR 均 0.09→0.09）；B52 集成 AUROC gap 0.0920，B53 Qwen 0.1134、T5 0.2033 |
| 文档与测试 | 新增 `tests/test_b53_paraphrase_protocol_replication.py`（7 项）；9.2、附录 I（22 题）、Schema 第 24 节、README、`data/open/README.md`、HC3 数据卡同步 | JSON **118** 个、SVG **76** 个、测试文件 **53** 个；全量 pytest **375 passed**；台账保持 **84 行/83 唯一已进 Lab + 50 条文献锚点**，领域数据 0/18/12；正文读数门禁 101/101 |

**未改动**：67 章正文结构与节数、B46–B52 冻结的公开数据/压缩/SAE/攻击读数、`outputs/vApp/b52_paraphrase_robustness.json`（SHA `4d1624b2…` 原样保留为历史协议记录）、`papers/bibliography.bib`、`frontier/anchors.yaml`、`readings_manifest.yaml`、附录 J 的 9 道边界小题。

## 2. 协议问题与纠正

### 2.1 B52 实际做了什么

- B52 脚本对 `test_texts`（测试集 100 对 = 100 条人工 + 100 条 AI = 200 条）逐条调用 Qwen 改写，随后用“改写后 200 条”整体评估检测器。
- 因此 B52 的指标变化同时包含：① AI 文本被改写造成的逃逸；② 人工文本被改写造成的 FPR 分布偏移。B52 的集成 FPR 从 0.09 降到 0.04，说明检测器在“被改写的人工文本”上反而更少报警；这不是严格 AI-only 攻击的结果。
- B52 的冻结 JSON 不删除、不重写；B52 的 7/7 断言仍按其原协议通过，但正文与报告已由 B53 补充协议边界。

### 2.2 B53 的严格 AI-only 协议

- 测试集切分、训练集、验证集、模型超参、随机种子（训练 seed 52；B53 顶层 seed 53 仅用于 T5 采样）与 B52 完全一致；复用 `/tmp/b52_paraphrase_cache.json` 中 200 条 Qwen 改写缓存，但只取其中 100 条 AI 改写替换测试集 AI 文本；100 条人工文本保持原样。
- 干净集四检测器 AUROC/acc 与 B52 的 `max_abs_diff=0.0`，阈值 0.5/0.59/0.715/0.565 完全一致，证明与 B52 的差异只来自协议纠正与新增改写器。
- 由于人工文本未变，四个检测器的 FPR 在攻击前后必须逐位相等；B53 在 JSON 中显式记录 `fpr_attacked == fpr_clean` 与 `fpr_attacked_minus_clean=0.0`，并以断言 `strict_qwen_attack_records_metrics_with_unchanged_fpr` 守住。

## 3. 公开数据、模型与许可

- 数据：`data/open/hc3/open_qa.jsonl`，CC BY-SA 4.0，2,910,828 字节，SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`，1,187 题→964 个有效配对（训练/验证/测试 764/100/100 对）；沿用 B52 数据卡 `data/open/hc3/DATA_CARD.md`，B53 补充协议说明。
- Qwen 改写器：沿用 B52 的 `Qwen/Qwen2.5-1.5B-Instruct-GGUF` Q4_K_M（Apache-2.0，revision `91cad511…`，1,117,320,736 字节，SHA `6a1a2eb6…`），仅使用其冻结缓存，不重新生成。
- T5 改写器：`Vamsi/T5_Paraphrase_Paws`，MIT，revision `0cdb80ebd842247aad0359d91d953a9c6f651a93`；`model.safetensors` 891,646,390 字节 SHA-256 `f4a7d691b8add83ca47dc6da06256e97126a06095528e8fc9c7cb29d652f698a`；`LICENSE` SHA-256 `f1aee02f7bfa605c3b2d4625f307a46ad34cecbf4fc0b902e66fa0e9ed1a2577`；采样解码 `temperature=1.0/top_k=50/top_p=0.95/batch=8/seed=53`；只改写 100 条 AI 文本，缓存 `/tmp/b53_t5_ai_cache.json`。
- NLI 模型：`cross-encoder/nli-deberta-v3-xsmall`，Apache-2.0，revision `a150876415327c80daeff35ca6f68f5ed8cf5c24`；`model.safetensors` 283,353,172 字节 SHA-256 `4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9`；`config.json` SHA `8d9f07bf…`；`id2label={0:contradiction,1:entailment,2:neutral}`。当前环境 torch `2.16.0+cu132` 缺 `torch.jit.script`，脚本在 `_load_nli()` 中以临时补丁 `torch.jit.script = lambda f: f` 后加载 `DebertaV2ForSequenceClassification`，不影响权重与推理结果。
- 权重均不进仓库/zip；来源与哈希登记在 `data/open/README.md`。

## 4. 改写质量与 NLI 语义保持

| 指标（100 条 AI 文本） | Qwen2.5-1.5B | T5-base | 说明 |
|---|---:|---:|---|
| 空输出 | 0 | 0 | 非退化 |
| 完全照抄 | 0 | 3 | T5 有 3 条未改动，按 0.03 计 |
| 词集合 Jaccard 均值 | 0.706865 | **0.866491** | T5 词面更保守 |
| 字符 3-gram Jaccard 均值 | 0.689176 | 0.815883 | 同上 |
| 字符长度比均值 | 1.125264 | 1.012879 | T5 更接近原长度 |
| 最小双向 NLI 蕴含均值 | **0.526913** | 0.510759 | Qwen 略高 |
| 最小蕴含中位数 | 0.782744 | 0.542179 | Qwen 分布更两极 |
| 最小蕴含 ≥0.5 比例 | 0.53 | 0.52 | 接近 |
| 最小蕴含 ≥0.8 比例 | 0.48 | 0.43 | Qwen 略高 |
| 最大 contradiction 均值 | 0.002558 | 0.026838 | T5 有少量矛盾风险 |
| contradiction≥0.5 比例 | 0.00 | 0.02 | T5 2 条 |

- 方向性均值：Qwen 原→改写 0.550010、改写→原 0.956269；T5 原→改写 0.598126、改写→原 0.818125。改写→原方向的高蕴含说明“改写文本能被原文本蕴含/还原”较容易；原→改写方向更低，说明改写可能加入原文本没有的信息（扩写/解释），因此取双向最小蕴含更保守。
- **NLI 不是人评**：它只给语义蕴含概率，不是语义等价认证，也不能替代人工自然度/事实一致性审查；词 Jaccard 与 NLI 必须与检测指标一起读，不能只看其中一个。

## 5. 严格 AI-only 下的检测器读数

### 5.1 严格 Qwen AI-only（`strict_qwen_ai_only`）

| 检测器 | 干净 AUROC | 严格 Qwen AUROC (95% CI) | AUROC gap [95% CI] | 严格 acc | acc gap | 干净 FPR / 攻击后 FPR | 攻击后 FNR |
|---|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF+LR | 0.8903 | 0.8503 [0.7935,0.9000] | 0.0400 [0.0128,0.0707] | 0.750 | 0.035 | 0.20 / 0.20 | 0.30 |
| 风格 RF | 0.9434 | 0.8104 [0.7391,0.8715] | 0.1330 [0.0944,0.1756] | 0.700 | 0.170 | 0.16 / 0.16 | 0.44 |
| DistilBERT | 0.9721 | 0.8159 [0.7559,0.8715] | 0.1562 [0.1119,0.2096] | 0.695 | 0.220 | 0.15 / 0.15 | 0.46 |
| 集成 | **0.9791** | **0.8657** [0.8098,0.9120] | 0.1134 [0.0764,0.1560] | **0.770** | 0.170 | 0.09 / 0.09 | 0.37 |
| 平均 | — | — | **0.11065** | — | **0.14875** | — | — |

- 严格协议下四个检测器 AUROC 全部下降，paired AUROC gap 95% CI 均排除 0（TF-IDF [0.012834,0.070653]、风格 RF [0.094439,0.175636]、DistilBERT [0.111886,0.209595]、集成 [0.076435,0.156036]）；但 TF-IDF 的准确率 gap 95% CI 下界为 0.0（[0.0,0.072625]），不能声称 TF-IDF 准确率下降显著。
- 集成仍为严格 Qwen 攻击后第 1（0.8657），但第 2 从 DistilBERT 换成 TF-IDF（0.8503）；TF-IDF 4→2、风格 RF 3→4、DistilBERT 2→3，集成第 1 不变。
- 条件攻击成功率（干净判对的样本中攻击后变错）：TF-IDF 0.070064、风格 RF 0.195402、DistilBERT 0.245902、集成 0.191489。

### 5.2 T5 AI-only（`t5_ai_only`）

| 检测器 | 干净 AUROC | T5 AUROC (95% CI) | AUROC gap [95% CI] | T5 acc | acc gap | 干净 FPR / 攻击后 FPR | 攻击后 FNR |
|---|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF+LR | 0.8903 | **0.7774** [0.7103,0.8341] | 0.1129 [0.0754,0.1500] | 0.700 | 0.085 | 0.20 / 0.20 | 0.40 |
| 风格 RF | 0.9434 | 0.7083 [0.6372,0.7751] | 0.2351 [0.1816,0.2958] | 0.640 | 0.230 | 0.16 / 0.16 | 0.56 |
| DistilBERT | 0.9721 | 0.7445 [0.6798,0.8135] | 0.2276 [0.1731,0.2922] | 0.655 | 0.260 | 0.15 / 0.15 | 0.54 |
| 集成 | **0.9791** | 0.7758 [0.7099,0.8346] | 0.2033 [0.1456,0.2600] | 0.710 | 0.230 | 0.09 / 0.09 | 0.49 |
| 平均 | — | — | **0.194725** | — | **0.20125** | — | — |

- T5 下四个检测器全部换位：TF-IDF 4→1、集成 1→2、DistilBERT 2→3、风格 RF 3→4；TF-IDF 以 0.7774 成为第 1，集成 0.7758 仅差 0.0016。
- 条件攻击成功率：TF-IDF 0.108280、风格 RF 0.270115、DistilBERT 0.284153、集成 0.244681。
- 四个 FPR 同样保持攻击前后逐位不变（0.20/0.16/0.15/0.09），与严格 AI-only 协议预期一致。

### 5.3 关键反直觉发现：词面更保守 ≠ 攻击更弱

- T5 的词 Jaccard 0.866491 高于 Qwen 0.706865，字符 3-gram 0.815883 高于 Qwen 0.689176，字符长度比 1.012879 比 Qwen 1.125264 更接近 1，完全照抄 3 条（Qwen 0）；按“表面改动幅度”看 T5 明显更温和。
- 但 T5 的平均 AUROC gap 为 **0.194725**，大于 Qwen 的 **0.11065**（约 1.76 倍）；平均 acc gap 0.20125 也大于 0.14875。T5 甚至让 TF-IDF 从第 4 升到第 1、让集成从第 1 降到第 2。
- 这说明改写攻击强度不能只用 Jaccard/编辑距离/长度比衡量：T5 的小幅改写（标点、连接词、局部换词）可能恰好落在检测器决策边界附近；Qwen 的大幅扩写反而更容易暴露 AI 风格。B53 在报告、正文与断言名中均避免把 T5 称为“更温和/更弱的改写器”，改称“词面更保守的第二改写器”，并同时记录质量指标与检测器 gap。
- 另一个对照：NLI 最小蕴含均值 Qwen 0.5269 略高于 T5 0.5108，但差异远小于两者 AUROC gap 差异（0.084）。NLI 语义保持分数同样不能单独预测攻击强度；≥0.8 比例 Qwen 0.48、T5 0.43 也接近。

### 5.4 协议对照

| 协议 | 改写器 | 集成 AUROC | 集成 acc | 集成 FPR 干净→攻击后 | 集成 AUROC gap | 集成 acc gap | TF-IDF AUROC gap |
|---|---|---:|---:|---:|---:|---:|---:|
| B52 双向（200 条全改） | Qwen2.5-1.5B | 0.8871 | 0.795 | 0.09→**0.04** | 0.0920 | 0.145 | 0.1328 |
| B53 严格 AI-only | Qwen2.5-1.5B | 0.8657 | 0.770 | 0.09→**0.09** | 0.1134 | 0.170 | 0.0400 |
| B53 严格 AI-only | T5-base | 0.7758 | 0.710 | 0.09→**0.09** | 0.2033 | 0.230 | 0.1129 |

- B52 的 FPR 下降在严格协议下消失；这直接证明“FPR 下降”来自人工文本也被改写导致的分布偏移，不能当作 AI 逃逸攻击的结果。
- B52 与 B53-Qwen 的集成 AUROC gap 0.0920→0.1134，说明双向改写在整体 AUROC 上把攻击效应“摊薄”了；严格 AI-only 下差距更大。
- B52 中 DistilBERT 反超集成成为第 1；严格 Qwen 下集成为第 1、TF-IDF 升至第 2、DistilBERT 退至第 3。B52 的排名反转结论不能直接迁移到严格 AI-only；B53 的结论是**排名在不同改写协议/不同改写器下不稳定**，而非“DistilBERT 稳定更强”。

## 6. 八条断言（8/8 通过）

`outputs/vApp/b53_paraphrase_protocol_replication.json` 记录 `assertions_total=8`、`assertions_passed=8`：

| # | 断言 | 关键证据 |
|---:|---|---|
| 1 | `provenance_and_strict_ai_only_protocol` | HC3 SHA；T5/NLI model.safetensors SHA；`human_unchanged_count=100`、`n_ai_test=100`、`b52_cache_entries=200` |
| 2 | `clean_metrics_reproduce_b52` | `max_abs_diff_vs_b52=0.0`；阈值 `[0.5,0.59,0.715,0.565]` 一致 |
| 3 | `strict_qwen_attack_records_metrics_with_unchanged_fpr` | `fpr_unchanged_all=true`；平均 AUROC gap 0.11065、acc gap 0.14875；rank_changes 三项 |
| 4 | `t5_is_lexically_milder_quality_and_detector_gap_recorded` | Qwen word Jaccard 0.706865 vs T5 0.866491；Qwen mean AUROC gap 0.11065 vs T5 0.194725（不写“T5 更弱”） |
| 5 | `nli_semantic_preservation_both_rewriters` | Qwen/T5 双向 NLI 全量统计与 label_map；nli_sec 9.698 |
| 6 | `rank_gap_and_protocol_comparison_recorded` | 两套 tradeoff 与 B52/B53 协议对照均写入 JSON |
| 7 | `bootstrap_and_paired_cis_recorded` | B53 Qwen 四个检测器 paired AUROC/acc gap CI |
| 8 | `boundary_and_protocol_correction_recorded` | boundary 与 protocol_correction 同时记明 B52 实际协议、B53 严格协议与“不是论文全量复现” |

## 7. 附录 I 跨章加练题（20→22 题）

- 新增 `## I.B53 跨章加练：改写攻击的协议、指标与边界（B53 新增 2 题）`，含：
  - `I.B53.1 改写协议、阈值指标分歧与配对 bootstrap（9.2+8.2+8.7）`
  - `I.B53.2 词面更保守的改写不一定更弱：质量指标、NLI 与检测器外推（9.2+8.2+8.7）`
- 两题均含题目、详解与“不能声称”边界；附录 I 顶部标题/说明/覆盖表/难度用时索引/末尾检查清单均已更新为 20+2=22 题（难度索引 22 行）。
- 同步 `tests/test_b39_broad_evidence.py`（22 详解/22 涉及/22 cues 与 I.B53 2 题）、`tests/test_b40_repro_navigation.py`（22 行）、`tests/test_b25_appendices_projects.py` 间接依赖的 `outputs/vApp/appendices.json`（`tools/build_appendices.py` 重建，`questions=22`，8/8 断言通过）。

## 8. 台账、文档与测试同步

- JSON：`outputs/vApp/b53_paraphrase_protocol_replication.json`，**38,044 字节**，SHA-256 `9ebfc4fd36614fcfaba2a7f1919da2a7cb90bf87c7b26aa6dc52c8edb3123410`，runtime **274.369s**（`train_clean=233.630`、`attack_eval=5.729`、`nli=9.698`、`t5_generation=0.0` 复用 T5 缓存）。
- 台账：B53 `n_anchors=0`；`python tools/build_anchor_levels.py` 后保持 **134 行锚点 / 133 唯一**、**84 行/83 唯一已进 Lab（82 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 50 条 `literature_anchor_not_in_lab`**；triage 0/30/15/5；domain_data 0/18/12；剩余 CPU 候选 0。
- 文档：`docs/volumes/v09/ch02.md`（9.2 试读段合并 B52/B53、论文地图补 B53 协议纠正与扩展、章末验收第 5 条同时引用 B52/B53 并写边界）；`docs/appendices/I_cross_chapter_problems.md`（+2 题）；`docs/OUTPUT_SCHEMA.md` 新增第 24 节；`README.md` 标题/状态/代码/产物/附录/证据/测试/快速开始同步；`data/open/README.md` 与 `data/open/hc3/DATA_CARD.md` 登记 T5/NLI 与协议纠正。
- 测试：新增 `tests/test_b53_paraphrase_protocol_replication.py`（7 项）；修正 `tests/test_b51_sae_steering_pilot.py` 与 `tests/test_b52_paraphrase_robustness.py` 对 README 标题/JSON 计数的过时断言；B39/B40/B25 附录 22 题同步；全量 **375 passed**（pytest 87.15s）。
- 门禁：`lint_specs 13/13`、`lint_frontier --scope all 1550/1550`、`lint_chapters 6/6`、`audit_readings 101/101`（旧值 18/18）、`audit_open_data 4/4`、`audit_depth`（3.5=8,993≤9,000、4.7=8,016≥8,000、below=0）、`audit_wikitext_sample` 沿用历史结果；9.2 CJK 字符 9,293（修改前 9,097，无该章上限）。
- 计数：`outputs/` **118** 个 JSON、`plots/` **76** 个 SVG、`tests/` **53** 个测试文件、pytest **375** 项、锚点 134 行/133 篇唯一、附录 I **22 题**、附录 J **9 道**。

## 9. 诚实边界（不能声称）

1. 不是论文 `shportko2026paraphrase` 的 RoBERTa/Binoculars/8 个 LLM judge 全量复现；仍只做 TF-IDF+LR、16 维风格 RF、2 epoch DistilBERT 与三者概率平均。
2. 两个小改写器（Qwen2.5-1.5B、T5-base）、单次攻击、开放问答域、200 条测试；不能外推到其他改写器、其他域或生产平台，也不是 SOTA 检测器榜。
3. NLI 双向最小蕴含不是人评语义保持/自然度认证，也不是语义等价概率；T5 有 2 条 contradiction≥0.5（2%），Qwen 有 0 条；改写可能改变事实或加入原文没有的内容。
4. 词 Jaccard、长度比与 NLI 与检测器 gap 并不同向：T5 词面更保守但平均 AUROC gap 更大；不能把任一质量指标当作攻击强度或鲁棒性的单一代理。
5. 阈值在 200 条验证集选、测试集只有 100 对；干净/攻击后指标共享同一测试题，CI 宽度有限，非跨分布外部验证；TF-IDF 的 acc gap 95% CI 下界为 0，不能声称其准确率下降显著。
6. B53 不改 B52 冻结 JSON；B52 的 7/7 断言只是原协议内部自洽，不能作为严格 AI-only 结论；B53 的 8/8 也不是独立第三方复算。
7. 不改正文 101 条读数、锚点总数与 67 章结构；B53 只新增 2 道附录 I 题与扩展实验，不改变 84 行/83 唯一进 Lab 台账。

## 10. 复现与验收命令

```bash
cd 大模型教科书_B0
# 复用 B52 Qwen 缓存与 /tmp/b53_t5_ai_cache.json，重跑 8/8，约 274s
B53_REUSE_CACHE=1 python -u -m labs.frontier.b53_paraphrase_protocol_replication
# 首次无缓存时需先用本地 T5 权重生成 100 条 AI 改写缓存（约 42s）
python -m pytest -q
python tools/lint_specs.py
python tools/lint_frontier.py --scope all
python tools/lint_chapters.py
python tools/audit_readings.py
python tools/audit_open_data.py
python tools/audit_depth.py
python tools/build_appendices.py
python tools/build_anchor_levels.py
python tools/build_anchor_priority.py
```

> 结论：B53 纠正了 B52 的改写协议问题：在严格 AI-only 下，100 条人工文本原样、只改写 100 条 AI 文本，四个检测器的 FPR 保持不变（集成 0.09），集成 AUROC 0.8657、平均 AUROC gap 0.11065；T5 第二改写器词面更保守（Jaccard 0.8665）但平均 AUROC gap 0.194725 更大，说明词面改动幅度不能当作攻击强度；NLI 双向最小蕴含 Qwen 0.5269 / T5 0.5108，但非人评。B53 是协议纠正与机制扩展，不是生产鲁棒性证明。

---

## 附：B53 数值溯源

- 全部数字来自 `outputs/vApp/b53_paraphrase_protocol_replication.json`（SHA-256 `9ebfc4fd36614fcfaba2a7f1919da2a7cb90bf87c7b26aa6dc52c8edb3123410`）；字段路径：`probes.shportko2026paraphrase.protocol_correction`、`provenance`、`quality_ai_only`、`nli_semantic_preservation`、`clean_metrics`、`strict_qwen_ai_only`、`t5_ai_only`、`protocol_comparison`、`timings_sec`、`assertions`、`boundary`。
- 数据文件：`data/open/hc3/open_qa.jsonl`（SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`）；数据卡 `data/open/hc3/DATA_CARD.md`。
- B52 冻结 JSON：`outputs/vApp/b52_paraphrase_robustness.json`（SHA-256 `4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f`），未被 B53 修改。
- 模型权重不随仓库/zip 分发；缓存路径 `~/models/qwen2.5-1.5b-instruct-q4_k_m.gguf`、`~/models/t5-paraphrase-paws`、`~/models/nli-deberta-v3-xsmall`、`~/models/distilbert-base-uncased`。
