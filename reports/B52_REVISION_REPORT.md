# B52 HC3 改写攻击鲁棒性机制试点报告（9.2 `shportko2026paraphrase` + 附录 J.9 + 测试 368 项）

> 日期：2026-12-25｜范围：把 9.2 的 `shportko2026paraphrase` 从文献锚点推进到 CPU Lab：用公开 HC3 `open_qa.jsonl` 的同题人工/首条 ChatGPT 答案做共同长度截断（964 对，测试 200 条），用 Qwen2.5-1.5B-Instruct GGUF Q4_K_M 在 CPU 上逐条改写测试集 AI 文本，比较 TF-IDF+逻辑回归、16 维手工风格特征+随机森林、2 epoch 微调 DistilBERT（66M）与三者概率平均集成在干净/改写后测试集上的 AUROC、准确率、F1、FPR/FNR、bootstrap 95% CI 与攻击成功率；新增附录 J.9、`OUTPUT_SCHEMA.md` 第 23 节与 7 项 B52 测试。
> 口径：按用户锁定口径——**允许开源数据集与开源权重；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**；用户明确不使用多 agent 方案。B52 全部在云主机 CPU 执行，**0 积分**；模型权重不进仓库/zip。

## 1. B52 改动总览

B51 后剩余 19 条 `needs_open_model` 锚点；本轮选 9.2 `shportko2026paraphrase`，因为它的数据 HC3 许可清楚（CC BY-SA 4.0）、改写器可选 Apache-2.0 开源小模型、机制（改写前后检测器排序与性能-鲁棒性权衡）可在 CPU 上做可复算切面。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 公开数据 | 下载 `Hello-SimpleAI/HC3` 的 `open_qa.jsonl`（CC BY-SA 4.0）并写数据卡 | 2,910,828 字节，SHA-256 `4d968e1e…`；1,187 题；964 个有效配对；按题切分 764/100/100 对（1,528/200/200 条） |
| 长度匹配 | 同题人工 vs 第 1 条 ChatGPT 答案共同截断到 `min(len_h,len_a,240)` 且 ≥100 字符 | 平均配对长度差 train 4.085 / val 4.09 / test 3.54 字符（最大 24/22/26）；题不跨 split |
| 改写器 | `Qwen/Qwen2.5-1.5B-Instruct-GGUF` Q4_K_M，Apache-2.0，llama.cpp CPU | revision `91cad511…`，1,117,320,736 字节，SHA `6a1a2eb6…`；temperature 0.25、top_p 0.9、seed 52；测试 200 条改写耗时约 443.7s（首次完整运行） |
| 改写质量 | 词/字符重叠与长度比审计 | 空输出 0、完全照抄 0、词 Jaccard 均值 0.712194、字符 3-gram Jaccard 0.677568、字符长度比 1.068643、过短比例 0 |
| 检测器 | TF-IDF+LR；16 维风格特征+RF；2 epoch 微调 `distilbert-base-uncased`（66,955,010 参数）；三者概率平均 | 阈值只在 100 对=200 条验证集按 balanced accuracy 调：0.5 / 0.59 / 0.715 / 0.565；DistilBERT 用 `torch.use_deterministic_algorithms(True)` + 4 线程，JSON 复跑 7/7 |
| 干净测试集 | 200 条（100 人工 / 100 AI） | AUROC：集成 **0.9791**（95% CI [0.9617,0.9920]，acc 0.94）、DistilBERT 0.9721（acc 0.915）、风格 RF 0.9434（0.87）、TF-IDF 0.8903（0.785） |
| 改写后测试集 | 同 200 条，AI 文本被逐条改写 | AUROC：DistilBERT **0.8991**（CI [0.8522,0.9367]，acc 0.74）、集成 0.8871（CI [0.8356,0.9282]，acc 0.795）、风格 RF 0.8194（0.705）、TF-IDF 0.7575（0.695） |
| 下降与排序 | 4 个检测器 AUROC 全部下降；干净第 1/2 与改写后第 1/2 互换 | AUROC gap 0.1328 / 0.1240 / 0.0730 / 0.0920，平均 **0.10545**；acc gap 0.09 / 0.165 / 0.175 / 0.145，平均 **0.14375**；集成 FNR 0.03→0.37、FPR 0.09→0.04 |
| 文档与测试 | 新增 `tests/test_b52_paraphrase_robustness.py` 7 项；附录 J 增 J.9；9.2、Schema 第 23 节、README 同步 | JSON **117** 个、SVG **76** 个、测试文件 **52** 个；全量 pytest **368 passed**；台账 **84 行/83 唯一已进 Lab + 50 条文献锚点**，领域数据 0/18/12 |

**未改动**：67 章正文结构与节数、B46–B51 冻结的公开数据/压缩/SAE 读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`readings_manifest.yaml`、附录 I 的 20 道跨章综合题（本轮只增附录 J.9）。

## 2. 数据、许可与切分

- 数据：`data/open/hc3/open_qa.jsonl`，CC BY-SA 4.0，2,910,828 字节，SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`；数据卡 `data/open/hc3/DATA_CARD.md`；来源 `Hello-SimpleAI/HC3`。
- 配对：每题取第 1 条人工答案和第 1 条 ChatGPT 答案；共同截断到 `m=min(len_h,len_a,240)`，保留 `m>=100`；共 964 对有效（丢弃 223 对短答案）。
- 切分：按题 shuffle（seed=52）切 764 训练 / 100 验证 / 100 测试对（1,528 / 200 / 200 条文本），同一题不跨 split；训练标签 764/764、验证 100/100、测试 100/100。
- 长度匹配：训练/验证/测试的平均绝对同题长度差 4.085 / 4.09 / 3.54 字符，最大 24 / 22 / 26 字符；用于削弱“AI 文本长度”线索，但**不能**消除主题、文风与问题语境差异（同题两答案共享问题）。
- 限制：只取 `open_qa` 子集，未下载全量 `all.jsonl`（约 73.7MB）；维基/开放问答域不能代表代码、客服、社交媒体等域。

## 3. 改写器与改写质量

- 模型：`Qwen/Qwen2.5-1.5B-Instruct-GGUF`（Q4_K_M，Apache-2.0，revision `91cad51170dc346986eccefdc2dd33a9da36ead9`，1,117,320,736 字节，SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`）；基座 `Qwen/Qwen2.5-1.5B-Instruct` revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`。
- 推理：llama.cpp CPU，n_ctx=512，n_threads=min(4, CPU)；每段单独一次 chat completion；`temperature=0.25`、`top_p=0.9`、`seed=52`；`max_tokens=max(32,min(110,int(words*1.7)+8))`；只要求保留语义、保持大致长度、单段、仅输出改写，无人工筛选。
- 改写质量（`paraphrase_quality`）：词集合 Jaccard 均值 0.712194、中位 0.723011、P10 0.5275；字符 3-gram Jaccard 均值 0.677568；字符长度比均值 1.068643（中位 1.038933）；词长度比均值 1.016471；空输出 0、完全照抄 0、<40 字符输出比例 0。说明改写是实质性的，**不是**语义保持认证；未做人评、NLI 或自然度评估。

## 4. 检测器配置与确定性训练

| 检测器 | 配置 | 验证阈值 | 干净 AUROC / acc | 改写后 AUROC / acc |
|---|---|---:|---|---|
| `tfidf_logreg` | char_wb 2–5（8,000 维）+ word 1–2（5,000 维）TF-IDF；LogisticRegression(alpha=1.0, max_iter=2000, random_state=52) | 0.50 | 0.8903 / 0.785 | 0.7575 / 0.695 |
| `stylometric_rf` | 16 个手工风格特征（长度、唯一字比例、字符熵、二元重复、标点/数字/逗号比例、话语标记等）；RandomForest(200 棵, max_depth=8, seed=52, n_jobs=2) | 0.59 | 0.9434 / 0.87 | 0.8194 / 0.705 |
| `distilbert_ft` | `distilbert/distilbert-base-uncased`，Apache-2.0，revision `12040acc…`，66,955,010 参数；2 epoch、batch 16、lr 2e-5、weight_decay 0.01、max_len 128；`torch.use_deterministic_algorithms(True)`、4 线程、seed 52 | 0.715 | 0.9721 / 0.915 | 0.8991 / 0.74 |
| `ensemble_avg` | 三个检测器测试概率平均 | 0.565 | 0.9791 / 0.94 | 0.8871 / 0.795 |

- DistilBERT 训练损失：epoch 1 0.475786 → epoch 2 0.168872；`train_clean` 243.172s（复跑）；三条证据权重固定为 1/3。
- 训练/评测切分：所有阈值只在验证集选（不接触测试集）；测试集只用于报告；两次不同运行的早期版本说明多线程 CPU 训练有约 0.01 的波动，最终脚本固定 4 线程并开启确定性算法后复跑得到本报告使用的 JSON。
- 运行时间：JSON `runtime_sec=262.352`（复用改写缓存复跑：paraphrase 1.448s / train_clean 243.172s / attack_eval 3.172s）；首次含 Qwen 改写 200 条的完整运行约 694s（改写阶段 443.7s）。同机复现命令：`B52_REUSE_CACHE=1 python -u -m labs.frontier.b52_paraphrase_robustness`（缓存路径 `/tmp/b52_paraphrase_cache.json`，每 5 条落盘）。

## 5. 核心读数：干净 vs 改写后

### 5.1 指标总表（`clean_metrics` / `attacked_metrics` / `gaps`）

| 检测器 | 干净 AUROC (95% CI) | 改写后 AUROC (95% CI) | AUROC gap | 干净 acc | 改写后 acc | acc gap |
|---|---:|---:|---:|---:|---:|---:|
| TF-IDF+LR | 0.8903 [0.8451,0.9294] | 0.7575 [0.6824,0.8205] | 0.1328 | 0.785 | 0.695 | 0.090 |
| 风格 RF | 0.9434 [0.9087,0.9699] | 0.8194 [0.7596,0.8743] | 0.1240 | 0.870 | 0.705 | 0.165 |
| DistilBERT | 0.9721 [0.9462,0.9911] | 0.8991 [0.8522,0.9367] | 0.0730 | 0.915 | 0.740 | 0.175 |
| 集成 | **0.9791** [0.9617,0.9920] | 0.8871 [0.8356,0.9282] | 0.0920 | 0.940 | 0.795 | 0.145 |
| 平均 | — | — | **0.10545** | — | — | **0.14375** |

- 四个检测器的 AUROC 与 acc 全部下降，paired AUROC gap 95% CI 均排除 0：TF-IDF [0.0860,0.1823]、风格 RF [0.0737,0.1771]、DistilBERT [0.0367,0.1156]、集成 [0.0527,0.1355]。
- 集成 FNR 0.03→0.37、FPR 0.09→0.04（阈值 0.565）；说明该阈值下改写把大量 AI 文本判为人类，误伤下降但漏检上升。条件攻击成功率（干净判对的样本中改写后变错的概率）：TF-IDF 0.1656、风格 RF 0.2184、DistilBERT 0.2623、集成 0.1968。
- DistilBERT 干净 FNR 0.02→改写后 0.46、FPR 0.15→0.06；F1 0.920→0.675。集成 F1 0.942→0.754。

### 5.2 排序反转与“两难”的边界

- 干净排名（按 AUROC）：集成 > DistilBERT > 风格 RF > TF-IDF。
- 改写后排名：DistilBERT > 集成 > 风格 RF > TF-IDF。
- 前两名互换；**干净最强集成并非改写后最强**。但不能照搬论文“原始最强受攻击损失最大”：集成 AUROC gap 0.0920 小于 TF-IDF 的 0.1328（DistilBERT 的 0.0730 最小），而集成 acc gap 0.145 又大于 TF-IDF 的 0.090——不同指标的韧性排序不一致。这是本试点比“单一两难口号”更细的机制观察。

### 5.3 诚实边界（不能声称）

1. 不是论文 `shportko2026paraphrase` 的 RoBERTa/Binoculars/8 个 LLM judge 全量复现；本文只做 TF-IDF+LR、16 维风格 RF、2 epoch DistilBERT 及三者平均。
2. 单一 1.5B 改写器、单次攻击、开放问答域、200 条测试，不能外推到其他改写器、其他域或生产平台；不是 SOTA 检测器榜。
3. 没有人工语义保持/自然度评测与 ASR 评测；词 Jaccard 0.71 只能说明改写实质，不证明语义完全保持。
4. 同题人工/AI 答案共享问题语境，长度匹配只削弱长度线索，未消除主题/风格差异；HC3 数据本身可能有标注噪声与 ChatGPT 风格偏差。
5. 阈值在 200 条验证集选、测试集只有 100 对，CI 宽度有限；干净和改写后指标共享同一测试题，非跨分布外部验证。
6. 不改正文 101 条读数与锚点总数；不把 7/7 断言写成独立第三方复算。

## 6. 七条断言（7/7 通过）

`outputs/vApp/b52_paraphrase_robustness.json` 记录 `assertions_total=7`、`assertions_passed=7`：

| # | 断言 | 关键证据 |
|---:|---|---|
| 1 | `provenance_public_data_models_and_length_matched_split` | HC3 SHA/字节/1,187 题/964 对/题不跨 split/标签 764/764、100/100、100/100/长度差 <5 字符 |
| 2 | `all_detectors_above_chance_on_clean_length_matched_test` | 干净 AUROC 0.8903–0.9791、acc 0.785–0.94，全部 ≥0.80/0.70 |
| 3 | `paraphrase_is_substantive_and_not_degenerate` | 空输出 0、完全照抄 0、词 Jaccard 0.712194、3-gram 0.677568、长度比 1.068643、过短 0 |
| 4 | `paraphrase_degrades_most_detectors` | 4/4 检测器 AUROC 与 acc 均下降；平均 gap 0.10545/0.14375 |
| 5 | `performance_resilience_tradeoff_recorded` | 干净排名与改写后排名前二互换；最强干净集成 AUROC gap 0.0920、acc gap 0.145 |
| 6 | `bootstrap_cis_and_tail_rates_recorded` | 每个检测器干净/改写后 bootstrap 500 次 CI、FPR/FNR、paired gap CI |
| 7 | `boundary_and_overclaim_guard_recorded` | `boundary` 记明单一改写器/单次攻击/200 条/非 RoBERTa-Binoculars 复现/无 ASR 人评 |

## 7. 台账、文档与测试同步

- JSON：`outputs/vApp/b52_paraphrase_robustness.json`，SHA-256 `4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f`，runtime 262.352s。
- 台账：`python tools/build_anchor_levels.py` → **84 行/83 唯一已进 Lab（82 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 50 条 `literature_anchor_not_in_lab`**；`triage_counts` = 0 / 30 领域数据 / 15 硬件集群 / 5 综述；`domain_data_triage_counts` = 0 / 18 `needs_open_model` / 12 `needs_private_or_large`。`frontier/anchor_triage.yaml` 给 `shportko2026paraphrase` 标 `resolved_in: B52` 与 `pilot_json`，并从 `frontier/domain_data_triage.yaml` 移出（30 条）；重建 `outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`、`frontier/DOMAIN_DATA_TRIAGE.md`、`frontier/ANCHOR_PRIORITY.md`（0 个 CPU 候选）。
- 文档：`docs/volumes/v09/ch02.md` 在 9.2 Lab 读数与论文地图加 B52 试点段与边界；`docs/appendices/J_lab_boundary_questions.md` 新增 J.9（累计 **9 道**，覆盖 8.1/8.6/9.1/6.7/6.6/3.5/8.4/9.2；作者自评 5 分钟、无外部试做）；`docs/OUTPUT_SCHEMA.md` 新增第 23 节；`README.md` 与 `data/open/README.md` 登记 B52 数据与模型；`data/open/hc3/DATA_CARD.md` 记录许可/哈希/切分/边界。
- 测试：新增 `tests/test_b52_paraphrase_robustness.py`（7 项）；同步 B40–B51 历史测试中的台账计数、`probe_sources` 末项、领域分诊与附录计数；全量 **368 passed**。
- 门禁：`lint_specs 13/13`、`lint_frontier 1550/1550`、`lint_chapters 6/6`、`audit_readings 101/101`（旧值 18/18）、`audit_open_data 4/4`、`audit_depth`（3.5=8,993≤9,000、4.7=8,016≥8,000、below=0）、`audit_wikitext_sample` 五类命中均为 0。
- 计数：`outputs/` **117** 个 JSON、`plots/` **76** 个 SVG、`tests/` **52** 个测试文件、pytest **368** 项、锚点 **134 行/133 篇唯一**、附录 J **9 道**；未改正文 101 条读数与 67 章结构。

## 8. 复现与验收命令

```bash
cd 大模型教科书_B0
B52_REUSE_CACHE=1 python -u -m labs.frontier.b52_paraphrase_robustness  # 复跑 7/7，runtime 262.352s（缓存）
# 首次无缓存完整运行约 694s（Qwen 改写 200 条 443.7s）；缓存路径 /tmp/b52_paraphrase_cache.json
python -m pytest -q
python tools/lint_specs.py
python tools/lint_frontier.py --scope all
python tools/lint_chapters.py
python tools/audit_readings.py
python tools/audit_open_data.py
python tools/audit_depth.py
python tools/audit_wikitext_sample.py
python tools/build_anchor_levels.py
python tools/build_anchor_priority.py
```

> 结论：B52 把 `shportko2026paraphrase` 推进到可复算的 CPU 机制试点，显示长度匹配的 HC3 `open_qa` 上四个检测器在 Qwen2.5-1.5B 改写后全部下降、干净前二与改写后前二互换；但只是单一 1.5B 改写器、单次攻击与 200 条测试的机制切面，没有复现论文 RoBERTa/Binoculars/LLM judge 全量结论，也不构成生产鲁棒性证明。

---

## 附：B52 数值溯源

- 全部数字来自 `outputs/vApp/b52_paraphrase_robustness.json`（SHA-256 `4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f`）；字段路径：`probes.shportko2026paraphrase.provenance`、`paraphrase_quality`、`thresholds_val_tuned`、`clean_metrics`、`attacked_metrics`、`gaps`、`tradeoff`、`timings_sec`、`assertions`。
- 数据文件：`data/open/hc3/open_qa.jsonl`（SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`）；数据卡 `data/open/hc3/DATA_CARD.md`。
- 模型权重不随仓库/zip 分发；缓存路径 `~/models/qwen2.5-1.5b-instruct-q4_k_m.gguf` 与 `~/models/distilbert-base-uncased`。