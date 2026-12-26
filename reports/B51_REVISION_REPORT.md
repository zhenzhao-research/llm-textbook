# B51 SAE steering 开源模型机制试点报告（8.4 `jorgensen2026saesteer` + 附录 J.8 + 测试 361 项）

> 日期：2026-12-25｜范围：把 8.4 的 `jorgensen2026saesteer` 从文献锚点推进到 CPU Lab：在 SmolLM2-135M 第 15 层 MLP 输出上自训 tiny top-k SAE（k=8/32），以 WikiText-2 派生的“句子是否含数字”二分类概念做因果方向校准后的 steering，对照均值差、逻辑回归探针、3 个随机 SAE 方向与控制概念，并记录 16×128 块 PPL 副作用；新增附录 J.8、`OUTPUT_SCHEMA.md` 第 22 节与 7 项 B51 测试；同步台账、README 与 8.4 正文。
> 口径：按用户锁定口径——**允许开源数据集与开源权重；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**；用户明确不使用多 agent 方案。B51 全部在云主机 CPU 执行，**0 积分**；公开 SAE 仓库因模型卡未声明许可而不加载，改为本地自训 tiny SAE。

## 1. B51 口径与改动总览

B50 后剩余 19 条 `needs_open_model` 锚点；本轮优先筛选“许可清楚、CPU 可跑、机制可证”的下一条。8.4 `jorgensen2026saesteer` 适合做机制切面，但公开 SAE 仓库 `EleutherAI/sae-SmolLM2-135M-64x` 的模型卡无 `license` 字段，故不加载其权重；改为在 Apache-2.0 的 SmolLM2-135M 激活上自训 4× 字典、2,304 个 latent 的 top-k ReLU SAE。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 公开 SAE 许可审计 | 核对 `EleutherAI/sae-SmolLM2-135M-64x` 的层列表、文件数与每层权重字节 | 10 个 MLP 层（0/3/…/27），每层 2 文件、`sae.safetensors` 170,019,400 字节、`num_latents=36,864`、`k=32`；模型卡无 license 字段，不加载 |
| Tiny SAE | 在 SmolLM2-135M 第 15 层 MLP 输出（d_in=576）上训练 k=8 与 k=32 两个 SAE（d_dict=2,304，240 步，batch=512，lr=1e-3，seed=51） | k8 train EV 0.668339、holdout EV 0.498932、dead 54；k32 train EV 0.755393、holdout EV 0.600360、dead 0 |
| 概念与 prompt | WikiText-2 节选（CC BY-SA 3.0）真实句子派生“是否含数字”二分类 | train/test 3,021/756 行；480 句 SAE 语料 → 12,371 个激活；400 条选择 prompt、200 条留出、200 条控制 prompt |
| 因果方向校准 | 所有方向先在 80 条训练 prompt 上测 alpha=+1 的 logit 差，负则翻转，再在留出集评估 | k8/k32/mean_diff 原始方向均为负（校准符号 −1），linear_probe 为 +1 |
| Steering 与对照 | k8 做 alpha=±1/0.5/2.0 剂量曲线，k32/mean_diff/linear_probe 只评 alpha=1；3 个随机 SAE 方向同样校准 | k8 alpha=+1 shift +0.010219（95% CI [+0.009237,+0.011200]），alpha=−1 −0.010893；k32 +0.026763；mean_diff +0.017991；linear_probe +0.003619；随机均值 +0.016283、最大 0.033455 |
| 控制概念 | 以“是否以 `The ` 开头”为控制概念测选择性 | k8 控制 shift +0.028624，选择性 −0.018405（负）；k32 +0.029294；不能声称概念选择性 |
| PPL 副作用 | 复用 B49 同一 16×128 WikiText-2 块（2,048 token） | 基线 24.071733（与 B49 差 1e-6）；alpha=1：k8 24.045603（−0.109%）、k32 24.087598（+0.066%）、mean_diff 24.086868（+0.063%）、linear_probe 24.052318（−0.081%） |
| 文档与测试 | 新增 `tests/test_b51_sae_steering_pilot.py` 7 项；附录 J 增 J.8；8.4、Schema 第 22 节、README 同步 | JSON **116** 个、SVG **76** 个、测试文件 **51** 个；全量 pytest **361 passed**；台账 **83 行/82 唯一已进 Lab + 51 条文献锚点**，领域数据 0/19/12 |

**未改动**：67 章正文结构与节数、B49 的 14 配置 PPL 冻结读数、B50 的稳定性与系统观测冻结读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`readings_manifest.yaml`、附录 I 的 20 道跨章综合题（本轮新增附录 J.8，不新增附录 I）。

## 2. 数据、模型与公开 SAE 许可审计

### 2.1 数据与标签

- 数据：`data/open/wikitext2/train_first8000_raw.txt`，SHA-256 `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b`，许可 CC BY-SA 3.0，与 B41/B49/B50 同一节选文件。
- train/test 行数：3,021/756。train 前半取 480 句做 SAE 语料（12,371 个 layer-15 MLP 激活，d_in=576）；train 后半取 400 条二分类选择 prompt（200 正/200 负）；test 取 200 条留出 prompt（100 正/100 负）与 200 条控制 prompt（100 正/100 负）。
- 目标概念：句子是否含数字（正则 `\d`），标签从真实 WikiText-2 句子确定性派生，**不是合成文本**。
- 控制概念：句子是否以 `The ` 开头；控制概念只用于测方向选择性，不用于训练 SAE 或选择特征。

### 2.2 模型与公开 SAE 审计

- 模型：`HuggingFaceTB/SmolLM2-135M`，revision `93efa2f097d58c2a74874c7e644dbc9b0cee75a2`，Apache-2.0，134,515,008 参数，hidden_size 576，30 层；hook 在 `model.model.layers.15.mlp` 输出。权重文件 SHA-256：`model.safetensors` `80521b40…`、`config.json` `1d556eab…`、`tokenizer.json` `9ca9acdd…`。权重缓存 `~/models/smollm2-135m`，不进仓库与 zip。
- 公开 SAE 仓库：`EleutherAI/sae-SmolLM2-135M-64x`，基座同为 SmolLM2-135M，含 10 个 MLP 层（0/3/6/9/12/15/18/21/24/27），每层 2 个文件，`sae.safetensors` 170,019,400 字节；`cfg.json` 记 `num_latents=36,864`、`k=32`。
- **许可结论**：HF 模型卡无 `license` 字段（`readme_license_field: null`，`license_status: not_declared_in_hf_model_card`），因此不加载其权重；该审计写入 JSON `data.public_sae_audit` 与第 1 条断言。B51 的 SAE 是本地自训 tiny SAE，**不是**该公开仓库的复现，也**不是**论文 AxBench 复现。

## 3. Tiny SAE 训练与特征选择

### 3.1 SAE 配置与重建

- 结构：top-k ReLU SAE，`d_in=576`、`d_dict=2,304`（4× 扩展）、k=8 与 k=32 各一个；训练 240 步、batch=512、lr=1e-3、seed=51。
- 重建指标：

| 配置 | train MSE | train EV | mean L0 | train dead | holdout MSE | holdout EV | holdout dead |
|---|---:|---:|---:|---:|---:|---:|---:|
| k8 | 0.593162 | 0.668339 | 8.0 | 54 | 0.880003 | 0.498932 | 107 |
| k32 | 0.437469 | 0.755393 | 32.0 | 0 | 0.701870 | 0.600360 | 0 |

- 边界：k8 的 holdout EV 只有 0.499，k32 为 0.600；这是 135M 单层、240 步、小语料下的 toy SAE，不能写成“学到了可解释特征字典”。

### 3.2 监督特征选择

- 选择规则：只在训练集上按正负均值差（separation score）选特征，要求特征活跃频率 >10% 且 train AUROC 非平凡；不接触留出集。
- k8：eligible 21 个，阈值（中位可选分数）0.190887；选中 feature 1850，separation 0.506904、活跃频率 0.4325、train oriented AUROC 0.687562、方向符号 −1（正类均值 1.472991、负类均值 3.345114）。
- k32：eligible 75 个，阈值 0.163145；选中 feature 19，separation 0.659113、活跃频率 0.67、train oriented AUROC 0.736350、方向符号 +1（正类均值 3.332306、负类均值 1.787611）。
- k8 随机对照：3 个随机特征 523/1907/2193，活跃频率 0.305/0.1825/0.2025，方向符号 +1/−1/+1。

## 4. 因果方向校准与 steering

### 4.1 为什么需要校准

最初直接用特征激活差方向 steering 时，发现对留出 logit 差是**负向**：概念相关方向不等于因果方向。B51 因此加入统一的训练集因果校准：对每个候选方向（k8、k32、mean_diff、linear_probe 与 3 个随机 SAE 方向），在 80 条训练 prompt（40 正/40 负）上测 alpha=+1 的 logit 差；若为负则翻转单位方向，再固定该方向在留出集与对照集评估。校准过程写入 JSON `causal_calibration`，留出集从未用于选符号。

### 4.2 留出集 prompt 信号与相关基线

| 指标 | 数值 |
|---|---:|
| 基线 mean logit diff | 1.029869 |
| train 阈值（mean logit diff） | 0.8691 |
| 基线 AUROC / acc@阈值 | 0.6796 / 0.645 |
| 控制 prompt mean logit diff / AUROC | 0.643826 / 0.4661 |
| 逻辑回归探针留出 AUROC / acc | 0.959 / 0.885（仅作相关基线，非因果） |

### 4.3 Steering 剂量与符号反转（留出集）

| 方向 | 校准符号 | alpha | mean shift | 95% CI | AUROC post | acc post | flip rate |
|---|---:|---:|---:|---|---:|---:|---:|
| k8 feature 1850 | −1 | −1.0 | −0.010893 | [−0.011901,−0.009885] | 0.6794 | 0.645 | 0.000 |
| k8 feature 1850 | −1 | 0.5 | +0.005194 | [+0.004700,+0.005688] | 0.6802 | 0.655 | 0.010 |
| k8 feature 1850 | −1 | 1.0 | **+0.010219** | [+0.009237,+0.011200] | 0.6803 | 0.655 | 0.020 |
| k8 feature 1850 | −1 | 2.0 | +0.019755 | [+0.017817,+0.021693] | 0.6814 | 0.645 | 0.030 |
| k32 feature 19 | −1 | 1.0 | **+0.026763** | [+0.025361,+0.028165] | 0.6827 | 0.650 | 0.025 |
| mean_diff | −1 | 1.0 | +0.017991 | [+0.015871,+0.020112] | 0.6862 | 0.655 | 0.020 |
| linear_probe | +1 | 1.0 | +0.003619 | [+0.002640,+0.004598] | 0.6813 | 0.655 | 0.010 |

- k8 的 shift 随 alpha 单调增、在 alpha=+1 与 −1 之间符号反转；这说明 steering 方向可测且符号受控，但不说明它是“该概念的唯一因果特征”。
- 3 个随机 SAE 方向（同样训练集因果校准）alpha=1 的 shift：feature 523 +0.004474、1907 +0.033455、2193 +0.010920；均值 **+0.016283**、最大 0.033455。k8 选中特征 +0.010219 **低于随机均值**，也低于 mean_diff 基线 +0.017991。因此不能声称选中 SAE 特征优于随机方向或简单基线。
- 相关性基线 linear_probe 的 shift 最小（+0.003619），但它的留出分类 AUROC 更高（0.959）；这正是“高相关 ≠ 高因果效应”的教学点。

## 5. 控制概念、PPL 副作用与不可声称点

### 5.1 控制概念选择性

- 控制概念（是否以 `The ` 开头）alpha=1 shift：k8 +0.028624、k32 +0.029294、mean_diff −0.000229、linear_probe +0.007834。
- k8 的选择性 = 目标 shift − 控制 shift = 0.010219 − 0.028624 = **−0.018405**（相对选择性 −1.801057）；k32 为 −0.002531。k8 在控制概念上的位移反而大于目标概念，**不能声称概念选择性**；这也说明小 SAE 方向可能只是通用的 yes/no 边际扰动。

### 5.2 PPL 副作用

- 评测块：B49 同一 16 块 × 128 token（2,048 token）WikiText-2；基线 PPL 24.071733，与 B49 冻结值 24.071732 绝对差 1e-6。
- alpha=1 的 PPL：k8 24.045603（−0.109%）、k32 24.087598（+0.066%）、mean_diff 24.086868（+0.063%）、linear_probe 24.052318（−0.081%）。
- 这只能说明该 2,048-token 块上 PPL 未出现数量级变化；**不能**说明生成质量、下游任务或安全对齐无副作用。

### 5.3 明确不能声称

1. 不能说选中 SAE 特征唯一因果，或具有概念选择性。
2. 不能说 SAE steering 优于随机方向、均值差基线或逻辑回归探针。
3. 不能说“低 L0 更必要/更可解释”：k8 与 k32 都能 steer，k32 的 shift 反而更大。
4. 不能把 B51 写成 `jorgensen2026saesteer` 的 AxBench 复现或公开 SAE 复现；没有 LoRA 参考、没有多模型/多概念、没有生成质量或安全对齐评测。
5. 公开 SAE 仓库权重未加载，B51 的 tiny SAE 为本地自训，许可边界与来源已写入 JSON 与报告。

## 6. 七条断言（7/7 通过）

`outputs/vApp/b51_sae_steering_pilot.json` 记录 `assertions_total=7`、`assertions_passed=7`，逐条为：

| # | 断言 | 关键证据 |
|---:|---|---|
| 1 | `provenance_public_sae_audit_and_open_model` | WikiText-2 SHA、模型三文件 SHA、134,515,008 参数、公开 SAE 层/字节/license 审计 |
| 2 | `tiny_sae_reconstructs_and_sparse_at_both_k` | k8/k32 train/holdout MSE、EV、L0、dead 特征 |
| 3 | `supervised_feature_selection_is_nontrivial` | eligible 21/75、选中 1850/19、separation 0.506904/0.659113、AUROC 0.687562/0.736350 |
| 4 | `sae_feature_steering_direction_and_sign_reversal` | k8 alpha=−1/0.5/1/2 的 shift、CI、符号反转 |
| 5 | `simple_baselines_shift_and_random_direction_comparison_recorded` | mean_diff/linear_probe/random 3 特征与 `sae_k8_shift_exceeds_random_mean=False` |
| 6 | `both_sparsity_levels_steer_without_low_l0_necessity_claim` | k8/k32 shift 与 selectivity；不声称低 L0 必要 |
| 7 | `ppl_side_effect_recorded_and_specificity_not_established` | 基线/四方向 PPL；k8 选择性为负 |

运行时间：`part_runtime_sec` 与 `runtime_sec` 均 279.227s（云主机 CPU，4 线程内 torch 默认设置；无 GPU）。命令：`LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.b51_sae_steering_pilot`。需要本地缓存 SmolLM2-135M；模型权重不入库、不进 zip。

## 7. 台账、附录与文档同步

### 7.1 台账

- `frontier/anchor_triage.yaml`：`jorgensen2026saesteer` 加 `resolved_in: B51`、`pilot_json: outputs/vApp/b51_sae_steering_pilot.json#probes.jorgensen2026saesteer`。
- `frontier/domain_data_triage.yaml`：移除 `jorgensen2026saesteer`，`counts_expected` 改为 `needs_open_model: 19`（`public_small_probe: 0`、`needs_private_or_large: 12`），条目数 31。
- `tools/build_anchor_levels.py`：`PROBE_SOURCES` 加 B51 JSON、`SRC_LABELS` 加 B51、`src_summary` 加 B51，标题 B51；重建 `outputs/vApp/anchor_verification_levels.json`：**n_anchors=134、n_probed=83、n_probed_unique=82、n_probes=82**；levels `cpu_mechanism_probe 81 + analytic_probe_no_hardware 2 + literature_anchor_not_in_lab 51`；triage `cpu_probe_candidate 0 + needs_domain_data 31 + needs_hardware_or_cluster 15 + survey_or_position 5`。
- `tools/build_anchor_priority.py`：标题与说明升级 B51；重建 `outputs/vApp/anchor_priority.json`、`frontier/ANCHOR_PRIORITY.md`：0 个 CPU 候选、剩余 51 条文献锚点（31 领域数据 + 15 硬件/集群 + 5 综述/立场）。
- 同步 `frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`、`frontier/DOMAIN_DATA_TRIAGE.md`。

### 7.2 附录 J.8

- `docs/appendices/J_lab_boundary_questions.md` 新增 J.8“8.4 tiny-SAE steering 的边界”，含 4 个追问方向：因果方向为什么要训练集校准、为什么 k8 不能声称优于随机/均值差、控制概念选择性为负怎么读、PPL 不变能说明什么；使用说明改“第 17–22 节”，J 题由 7 道增至 8 道。
- `docs/volumes/v08/ch04.md`：在 8.4 `jorgensen2026saesteer` 论文地图条目下补 B51 试点段（配置、数值、边界），章末验收第 3 条补 B51 指向；字数 8,501（原 8,301）。
- `docs/OUTPUT_SCHEMA.md`：追加“## 22. B51 tiny-SAE steering 机制试点”节，记录 JSON SHA、字段、数值与边界。
- `README.md`：标题/当前状态/前沿锚点计数/代码与实验产物/快速开始同步 B51；测试行改 51 个测试文件、pytest 361 项、验收明细 `B51_REVISION_REPORT.md`。
- 历史测试同步：B40–B50 共 11 个测试文件更新台账计数与 `probe_sources`（83/82/82、81/2/51、31、19、B51 末项），未放宽任何断言阈值。

### 7.3 全量验证

- `python -m pytest -q`：**361 passed**, 3 warnings（87.15s）。
- `python tools/lint_specs.py`：13/13 通过（chapters=67, hours=534.0）。
- `python tools/lint_frontier.py --scope all`：1550/1550 通过（scope=all, as_of=2026-12-25）。
- `python tools/lint_chapters.py`：6/6 通过（chapters=67）。
- `python tools/audit_readings.py`：readings=101/101、stale=18/18、all_ok=True。
- `python tools/audit_open_data.py`：公开数据校验通过（Adult 48,842 行、字段级 diff verified）。
- `python tools/audit_depth.py`：SPECIAL PASS；3.5 8,993/9,000（余量 7）、4.7 8,016/8,000（余量 16）、8.4 8,501。
- `python tools/audit_wikitext_sample.py`：200 segments / 149,290 chars，五类泄漏计数均为 0。

## 8. 复现与边界

1. 环境：Linux 云主机，CPU（4 核，约 7.9GB 内存，无 GPU），Python 3.12；B51 使用 transformers/torch 与 scikit-learn，未下载新模型以外的数据。
2. 模型：`~/models/smollm2-135m`（SmolLM2-135M，Apache-2.0，revision `93efa2f0…`）；需设置 `LLMBOOK_SMOLLM2_DIR`。模型权重 270MB 不入库、不进 zip；离线重建前需缓存该目录。
3. 数据：`data/open/wikitext2/train_first8000_raw.txt`（CC BY-SA 3.0），随仓库提交（节选），SHA 已锁定。
4. 运行：`LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.b51_sae_steering_pilot`；单次约 279s，生成 `outputs/vApp/b51_sae_steering_pilot.json`。单测不重跑训练，只读冻结 JSON。
5. 随机性：SAE 训练、特征选择与 prompt 划分固定 seed=51；steering 评估为确定性前向；本机 CPU 数值可复现到报告所列精度（B49 基线 PPL 与本次差 1e-6，来自不同脚本的浮点累加路径差异，已在 JSON 记录）。
6. 边界：单模型（135M）、单层（layer 15 MLP）、单概念（是否含数字）、200 条留出 prompt、200 条控制 prompt；无 LoRA 参考、无多概念/多模型、无生成质量或安全对齐评测；公开 SAE 仓库因许可不明未加载。

## 9. 十专家模拟复评（B51）

> 以下 10 位专家均为**同一执行者按 10 个专业视角模拟**，不是独立同行评审；分数供用户复核，不构成 9.9 达标宣称。

| # | 专家视角 | B50 | B51 | 变动 | 一句话理由 |
|---|---|---:|---:|---:|---|
| 1 | 课程设计与教材结构 | 9.72 | 9.75 | +0.03 | 8.4 论文地图补上可复算 pilot，J.8 把因果校准与选择性边界接回正文；领域覆盖仍窄 |
| 2 | LLM 预训练与优化 | 9.55 | 9.62 | +0.07 | 新增 tiny SAE 两档 k 与因果方向校准；仍单模型、240 步、无 LoRA/生成评测 |
| 3 | 数据工程 | 9.76 | 9.77 | +0.01 | 公开 SAE 许可审计诚实、标签来自真实 WikiText-2；无新数据集，样本量小 |
| 4 | 推理与解码 | 9.50 | 9.52 | +0.02 | 给出剂量曲线、符号反转与 PPL 副作用；无生成质量或下游任务 |
| 5 | 系统与架构 | 9.73 | 9.75 | +0.02 | CPU 279s 可复现、单层 hook 清楚；无吞吐或内存系统观测 |
| 6 | 评测与可复现 | 9.93 | 9.94 | +0.01 | 7/7 断言、随机/均值差/控制对照齐全；同机同执行者，无第三方复算 |
| 7 | 教材编辑 | 9.80 | 9.82 | +0.02 | Schema 第 22 节、J.8、8.4、README 同步；J.8 无外部试做 |
| 8 | 学术前沿与证据 | 9.92 | 9.95 | +0.03 | 又一条 `needs_open_model` 锚点进 Lab（82 唯一 + 51 文献）；仍剩 19 条 open model |
| 9 | 习题与认知负荷 | 9.48 | 9.50 | +0.02 | J.8 练“相关 ≠ 因果、PPL 不变 ≠ 无副作用”；无错误率与外部试做 |
| 10 | 形式与一致性 | 9.89 | 9.91 | +0.02 | 116 JSON / 51 测试文件 / 361 项一致；历史报告保留旧口径 |
| | **均分** | **9.73** | **9.75** | **+0.02** | **未达 9.9；不凑分、不宣称达标** |

### 各专家详细意见

#### 专家 1｜课程设计与教材结构（9.75/10）

- **肯定**：8.4 的原论文地图条目只有文献锚点与“待试”提示，B51 补上 pilot 段，把“SAE 字典学习 → 特征选择 → 因果校准 → steering → 控制/PPL”接成完整教学链条；J.8 把学生最容易误读的“因果方向不是相关方向”和“PPL 不变不等于无副作用”变成可练的边界题。67 章固定结构未改。
- **问题**：领域数据试点仍只有 7/38（B51 是 open-model 机制试点，不算新领域数据）；J.8 仍是作者自评题，没有外部学生试做；8.4 字数 8,501，后续再加正文需注意其他章节红线。
- **建议**：J.8 标为可选边界练习；下一批继续选不碰 3.5 红线的锚点；不要把 B51 的 toy 结果写成 AxBench 复现。

#### 专家 2｜LLM 预训练与优化（9.62/10）

- **肯定**：B51 没有把 SAE 当黑箱，而是先训练 k=8/k=32 两档 top-k SAE，再报 train/holdout MSE、EV、L0 与 dead 特征；最关键的是发现“特征激活差方向”对留出 logit 差为负后，统一加了 80 条训练 prompt 的因果方向校准，并在 JSON 记录校准符号与原始 shift。k8 的 alpha=−1/0.5/1/2 剂量曲线（−0.010893/+0.005194/+0.010219/+0.019755）清楚展示了符号反转和单调性。
- **问题**：仍是 135M 单模型、单层、240 步 SAE、单概念（是否含数字），holdout EV 只有 0.499/0.600；无 LoRA 参考、无多模型/多概念、无生成质量或下游推理评测。k8 选中特征 shift 还低于均值差和 3 个随机方向均值，说明“特征选择”带来的因果效应不突出。
- **建议**：后续如继续 SAE 方向，优先补多概念/多 seed/多模型复验与 LoRA 对照，或改做 8.4 的其他机制锚点；在只有单模型单概念前，不把 B51 写成“SAE 可解释性”强结论。

#### 专家 3｜数据工程（9.77/10）

- **肯定**：WikiText-2 节选 SHA 与 B41/B49/B50 同源（CC BY-SA 3.0），目标概念标签用正则 `\d` 从真实句子确定性派生，明确不是合成文本；公开 SAE 审计把 repo、层列表、每层字节、num_latents、k、license 缺失全部写入 JSON，并据此决定“不加载”。SmolLM2-135M 的 revision 与三文件 SHA 也被锁定。
- **问题**：没有新增公开数据集；200 条留出 + 200 条控制 prompt 仍小；WikiText-2 句子分布偏维基，含数字句子的语义异质性（年份、数量、编号）未分层审计；模型权重不进仓库，复现依赖 HF 缓存长期可得性。
- **建议**：报告中继续写“节选/200 条留出/真实句子派生”；后续若做新概念，先审计正负样本语义分布，避免把“含数字”误读成单一线索；保持权重不入库/zip。

#### 专家 4｜推理与解码（9.52/10）

- **肯定**：B51 把 steering 当作干预实验而不是“解释故事”：k8 给出 alpha 剂量曲线与 95% CI，k32/mean_diff/linear_probe 只评 alpha=1，并记录每条方向的校准符号；同时记录 AUROC/accuracy/flip rate 与 PPL 副作用，能区分“logit 边际位移”与“分类决策翻转”（k8 alpha=1 flip rate 仅 0.02）。
- **问题**：没有生成文本质量、答案正确率、安全对齐或长上下文评测；没有多 token 生成下的干预累积；200 条二分类 prompt 不是下游任务；PPL 只在 2,048 token 上测，不能说明生成不退化。
- **建议**：未来若补生成侧，应先用小样本人工/规则检查生成退化，再谈“steering 无副作用”；当前严格限定为 logit 边距与 PPL 两个切面。

#### 专家 5｜系统与架构（9.75/10）

- **肯定**：B51 在 4 核 CPU 云主机上 279s 跑完 SAE 训练 + 特征选择 + 多方向 steering + PPL 评估，单层 hook 站点、d_in/d_dict、batch/lr/steps 都清楚；模型张量/权重不进仓库；JSON 记录 runtime 与 part_runtime。
- **问题**：没有吞吐、内存峰值、KV cache 或延迟观测；没有与公开 SAE（因许可未加载）做规模/速度对照；SAE 解码是稠密 2,304×576，未测稀疏激活推理成本。
- **建议**：如继续系统观测，明确线程数、预热、重复轮次与内存口径；不要拿本次 279s 当部署时延。

#### 专家 6｜评测与可复现（9.94/10）

- **肯定**：7/7 断言覆盖来源审计、SAE 重建、特征选择、steering 符号反转、简单基线/随机对照、两档 k 与 PPL/选择性；所有关键数值冻结在 `b51_sae_steering_pilot.json`（SHA `f951c10f…`）；全量 pytest 361 项通过、全部门禁通过；B51 新测试只读 JSON，不在单测中重训。
- **问题**：同机同执行者一次运行，无独立复算或第二台机器验证；随机对照只有 3 个特征、k8 单 seed；holdout 200 条使 CI 宽度有限；公开 SAE 许可审计是人工读模型卡，无自动 license 解析。
- **建议**：保留 `b51_sae_steering_pilot.json` 与日志哈希；后续批次若复用，优先记录第二次运行的差异；不把“7/7 断言”写成外部复现。

#### 专家 7｜教材编辑（9.82/10）

- **肯定**：`OUTPUT_SCHEMA.md` 第 22 节逐字段说明 B51 JSON 的来源、字段、断言与边界；8.4 的 pilot 段没有把论文地图写成“已复现”；J.8 题目具体，答案给抓手和四条不能声称；README 的计数/命令/历史报告链同步。
- **问题**：J.8 无外部试做与评分表；8.4 正文增量 200 字，后续章节字数管理需继续注意；B51 报告本身较长，移动端阅读负担偏高。
- **建议**：J.8 保持可选；报告保留表格与“不能声称”清单，避免把内部审稿口吻写进正文。

#### 专家 8｜学术前沿与证据（9.95/10）

- **肯定**：B51 把 8.4 `jorgensen2026saesteer` 从文献锚点移入 Lab，台账变为 83 行/82 唯一已进 Lab + 51 条文献锚点，领域数据分诊 0/19/12；公开 SAE 许可审计诚实，避免“拿许可不明权重做复现”的误导；控制概念与随机对照让证据强度不被夸大。
- **问题**：仍剩 19 条 `needs_open_model`、12 条 `needs_private_or_large`；B51 只是 1 条锚点的机制试点，不改变领域覆盖 7/38 的窄格局；无 LoRA 参考、无多模型，无法对论文主结论做外部效度检验。
- **建议**：下一批优先选许可清楚、CPU 可跑、机制可证的下一条 `needs_open_model`；若候选需要 VLM/大模型/代码生成，继续保留文献锚点，不硬凑。

#### 专家 9｜习题与认知负荷（9.50/10）

- **肯定**：J.8 的四个追问直接对应 B51 的真实陷阱：为什么“相关方向” steering 会反向、为什么 k8 不能说自己优于随机/均值差、控制概念 shift 更大说明什么、PPL 不变能说明什么；学生必须回到 JSON 数字才能作答，不是背概念。
- **问题**：没有外部学生试做、错误率、完成时间分布或评分量表；J.8 只有 1 道，附录 I 的 20 道跨章题本轮未增加；题量对“补足跨章综合题”的诉求仍显不足。
- **建议**：没有试做数据前不继续精修用时；若要补跨章题，先检查附录 I 是否已有 SAE/可解释性/因果干预同型题，避免重复。

#### 专家 10｜形式与一致性（9.91/10）

- **肯定**：B51 后 `outputs/` **116** 个 JSON、`plots/` **76** 个 SVG、`tests/` **51** 个测试文件、pytest **361** 项；台账计数（83/82/82、81/2/51、31、19）在 README、Schema、附录、测试中一致；历史测试 11 个文件的旧计数已同步，未放宽门槛；B51 报告与顶层交付报告同字节。
- **问题**：zip/SHA 与上传链接需在交付阶段生成；公开 SAE 未加载的事实需在报告中显眼；旧报告中的 82/81/52、0/20/12 是历史口径，不能与当前混用。
- **建议**：交付前生成 B51 zip 与 `B51_DELIVERY_SHA256.txt`，复核 zip 不含 `model.safetensors`、`__pycache__`、`.git`；最终回复只引用当前 116/51/361、83/82/51、0/19/12。

## 10. 与 B50 相比的主要变化

| 维度 | B50 | B51 |
|---|---|---|
| 锚点台账 | 82 行/81 唯一；52 条文献锚点；0/20/12 | **83 行/82 唯一；51 条文献锚点；0/19/12** |
| 8.4 机制试点 | 仅文献锚点 | **SmolLM2-135M layer-15 tiny SAE（k8/k32）+ 因果校准 steering + 随机/均值差/控制对照 + PPL** |
| 公开 SAE 许可审计 | 无 | **`EleutherAI/sae-SmolLM2-135M-64x` 无 license，不加载，改本地自训** |
| 习题/边界题 | 附录 J 7 题 | **附录 J 8 题（新增 J.8）** |
| 测试与门禁 | 115 JSON / 50 测试文件 / 354 项 | **116 JSON / 51 测试文件 / 361 项；门禁全过** |
| 十专家模拟均分 | 9.73 | **9.75（未达 9.9）** |

## 11. 下一轮建议（不承诺达到 9.9）

1. **继续筛下一条 `needs_open_model`**：优先许可清楚、CPU 可跑、机制可证的候选；需要 VLM、长上下文大模型或代码生成大模型的候选继续保留文献锚点。
2. **不重复 B51 的 toy 配置**：若继续 SAE 方向，必须补多概念/多 seed/多模型或 LoRA 对照；否则优先换锚点扩大覆盖。
3. **守住红线与边界**：3.5≤9,000 / 4.7≥8,000 继续作为门禁；8.4 为 8,501；附录 J 维持作者自评、无外部试做；不把模拟分数写成 9.9 或独立评审。
4. **如实评审**：后续批次继续十专家同口径模拟复评；未达 9.9 不宣称达标。

> 注：本报告为同一执行者按十个视角模拟的审核意见，不是独立同行评审；所有分数均保留给用户复核，不构成 9.9 达标宣称。