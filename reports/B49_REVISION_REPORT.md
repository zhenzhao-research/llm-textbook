# B49 压缩交互试点报告（3.5 `nema2026compression` 进 Lab + SmolLM2-135M 开源权重 CPU 因子消融 + 附录 J.6 + 测试 349 项）

> 日期：2026-12-25｜范围：新增 3.5 `nema2026compression` 的 SmolLM2-135M + WikiText-2 节选 CPU 压缩交互试点（14 配置、7/7 断言）；新增 `data/open/smollm2_135m/` 数据卡与模型卡（**权重不入库**）；把 `nema2026compression` 从 `domain_data_triage` 移入已进 Lab；新增附录 J.6 与 3.5 论文地图引用句；同步测试、README、`OUTPUT_SCHEMA.md` 第 20 节；完成十专家模拟复评。
> 口径：按用户 B39 锁定口径——**允许开源数据集与开源权重；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**（附录 I 的 20 道跨章综合题保持不变，B49 新增的是 J.6 边界小题）；用户明确不使用多 agent 方案。本轮全部在云主机 CPU 执行，**0 积分**。

## 1. B49 口径与改动总览

B49 执行 B48 十专家意见中最优先的一条：**先核验 1 条 `needs_open_model` 锚点的开源权重许可、CPU 内存/时间与公开评测集，再做明确标注的小规模机制切面**。选中的是 3.5 的 `nema2026compression`：论文本身研究“压缩技术交互”，可在 CPU 上用 <200M 开源小 LM 做 14 配置机制切面，直接对应论文的压缩/剪枝/LoRA 交互问题。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 3.5 压缩交互试点 | 新增 `labs/frontier/b49_compression_pilot.py` → `outputs/vApp/b49_compression_pilot.json` | **1 锚点、14 配置、7/7 断言、seed=49、约 207.8s**；基线 PPL 24.0717；INT8 按通道 +1.91%；NF4 +34.66%；25% L1 剪枝 +68.01%；NF4+剪枝 +125–131%（顺序差 1.2842 PPL）；只 LoRA −3.27%，压缩+LoRA 仍高于基线且比只 LoRA 高 31–103% |
| 模型与数据卡 | 新增 `data/open/smollm2_135m/DATA_CARD.md`、`README.md`；更新 `data/open/README.md` | `HuggingFaceTB/SmolLM2-135M` **Apache-2.0**，revision `93efa2f0…`，134,515,008 参数；`model.safetensors` SHA `80521b40…`；**270 MB 权重不入库/交付 zip**；数据沿用 WikiText-2 raw 节选（CC BY-SA 3.0，SHA `4d71c04c…`） |
| 台账 | `frontier/anchor_triage.yaml` 给 `nema2026compression` 标 `resolved_in: B49` 与 `pilot_json`；`frontier/domain_data_triage.yaml` 移除该条、`counts_expected` 改 0/20/12；重建四个台账 Markdown 与两个 JSON | **82 行/81 个唯一锚点已进 Lab（80 行 CPU 机制 + 2 行解析）** + **52 条文献锚点**（0 CPU 候选、32 需领域数据、15 硬件/集群、5 综述/立场）；domain 三档 **0/20/12**；`triage_rows=52`、`triage_unique_anchors=52` |
| 附录与正文引用 | 附录 J 增 J.6（累计 6 道 5 分钟边界题）；3.5 论文地图加 1 句试点引用 | J 共 **6 题**（J.1–J.6）；3.5 引用句写清 14 配置关键数、“不是全量复现”与 J.6；作者自评用时，**无外部试做数据**；3.5 中文字符 8,990→**8,993**（≤9,000，余量 7） |
| 代码/测试/文档 | 新增 `tests/test_b49_compression_pilot.py` 5 项；同步 B40–B48 计数断言与 `probe_sources`；更新 `README.md`、`docs/OUTPUT_SCHEMA.md`（第 20 节 + 第 12 节总表）、`data/open/README.md`、附录 J 使用说明 | 全量 `pytest` **349 passed**（101.66s）；JSON **114** 个、SVG 76 个、测试文件 **49** 个；`lint_specs` 13/13、`lint_chapters` 6/6、`lint_frontier` 1550/1550、`audit_readings` 101/101 + 18/18、`audit_depth` `SPECIAL: PASS`、`audit_open_data` 4/4 |

**未改动**：67 章正文的结构与节数（只在 3.5 论文地图加引用句）、68 个章 Lab 的算法代码与冻结读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`frontier/readings_manifest.yaml`、附录 I 的 20 道跨章综合题、B46–B48 的试点 JSON 与数据。

## 2. 模型与数据核验：`nema2026compression` 与 SmolLM2-135M

**关键事实**：`nema2026compression` 是《Compression Technique Interactions in Small Language Models: A Factorial Ablation Study》（2026-10-30，arXiv:2611.00464）。它用 4 个 2.7B–7B SLM、72 个压缩配置加 48 个顺序分析做因子消融。B49 **不是该论文的全量复现**，而是用 135M 开源小模型和 2,048 token 评测块做“压缩路线能否任意叠加、LoRA 能否恢复”的 CPU 机制切面。

### 2.1 模型卡与许可

| 项目 | 值 |
|---|---|
| 模型 | `HuggingFaceTB/SmolLM2-135M`（`LlamaForCausalLM`） |
| 许可 | Apache-2.0（权重与配置随模型卡照录） |
| revision | `93efa2f097d58c2a74874c7e644dbc9b0cee75a2` |
| 参数量 | 134,515,008（`numel` 汇总） |
| 结构 | 30 层、hidden 576、9 heads / 3 KV heads、head_dim 64、intermediate 1536、vocab 49,152、tie_word_embeddings=true、max_position 8192 |
| 本地文件 SHA-256 | `model.safetensors` `80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1`；`config.json` `1d556eab73b69c7f11f64c557a2f9c6f440bd4c6b89bb2584a6b498c92603843`；`tokenizer.json` `9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c` |
| 存储边界 | 270 MB 权重放 `LLMBOOK_SMOLLM2_DIR`（本轮 `~/models/smollm2-135m`），**不进入 Git 仓库、不进入交付 zip**；脚本本地缺权重时按固定 revision 从 Hugging Face 下载到缓存 |

### 2.2 数据卡与 token 账本

| 项目 | 值 |
|---|---|
| 数据 | `data/open/wikitext2/train_first8000_raw.txt`（既有 B46 数据，CC BY-SA 3.0，SHA-256 `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b`） |
| 过滤与切分 | 非空且 `len(line.strip()) >= 40`，前 80% 行训练 / 后 20% 行测试（不打乱） |
| 行数 | 3,777 行保留 → 3,021 训练行 / 756 测试行 |
| token 总量 | 训练行 430,156 token、测试行 105,258 token（SmolLM2 分词器逐行编码，行间 EOS id 0，无额外 BOS） |
| 实际取用 | 训练前 24 块 × 128 = **3,072 token**；评测前 16 块 × 128 = **2,048 token** |
| 边界 | 只取前 2,048 token 做 PPL；不是 WikiText-2 全测试集，也不是论文的评测协议；数据复用不新增公开数据下载 |

## 3. 试点设计与结果

运行：`LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.b49_compression_pilot`；输出：`outputs/vApp/b49_compression_pilot.json`（`lab=b49_compression_pilot`，`seed=49`，`n_anchors=1`，`chapters=["3.5"]`，`assertions_passed=7/7`，`runtime_sec=207.829`）。

- 所有压缩均为 **PyTorch CPU eager fake quant**，不依赖 bitsandbytes/GPU；线性层统计覆盖除 `lm_head` 外的线性权重：106,168,320 个权重、155,520 个输出通道、1,658,880 个 NF4 block。
- 名义线性权重存储：BF16 212.337 MB、INT8 per-channel 106.79 MB、NF4 block=64 59.72 MB、稠密 FP32 张量 424.673 MB；**只是名义字节数，不含 embedding/lm_head/激活，也不是实测 RSS**。
- 非结构化剪枝保留稠密张量（只把 25% 权重置 0），**不节省真实存储或算力**。
- `int8_dynamic_cpu` 使用 PyTorch CPU 动态 INT8（per-tensor + 激活量化），与论文 INT8 配方不同，不作为“论文 INT8 无损/有损”的反证。

### 3.1 14 个配置（评测集 2,048 token 的 PPL）

| 配置 | 操作顺序 | PPL | 相对基线 | 零权重占比 | 名义线性 MB |
|---|---|---:|---:|---:|---:|
| `baseline_fp32` | 无 | **24.0717** | 0.000% | 0.000 | 212.337 |
| `int8_per_channel` | INT8 按输出通道 | **24.5319** | +1.912% | 0.012 | 106.79 |
| `int8_dynamic_cpu` | PyTorch 动态 INT8 | **74.9352** | +211.300% | — | 106.79 |
| `prune25_l1` | 全局 25% L1 剪枝 | **40.4433** | +68.012% | 0.251 | 212.337 |
| `nf4_b64` | NF4 block=64 | **32.4151** | +34.660% | 0.096 | 59.72 |
| `nf4_then_prune25` | NF4 → 剪枝 | **54.2538** | +125.384% | 0.251 | 59.72 |
| `prune25_then_nf4` | 剪枝 → NF4 | **55.5380** | +130.719% | 0.251 | 59.72 |
| `int8_channel_then_prune25` | INT8 按通道 → 剪枝 | **40.5415** | +68.420% | 0.250 | 106.79 |
| `prune25_then_int8_channel` | 剪枝 → INT8 按通道 | **40.3893** | +67.787% | 0.251 | 106.79 |
| `lora_only_fp32` | 只 LoRA（6 步） | **23.2850** | −3.268% | 0.000 | 212.337 |
| `prune25_then_lora` | 剪枝 → LoRA | **36.7063** | +52.487% | 0.251 | 212.337 |
| `nf4_then_lora` | NF4 → LoRA | **30.5688** | +26.990% | 0.096 | 59.72 |
| `nf4_then_prune25_then_lora` | NF4 → 剪枝 → LoRA | **46.2162** | +91.994% | 0.251 | 59.72 |
| `prune25_then_nf4_then_lora` | 剪枝 → NF4 → LoRA | **47.1648** | +95.934% | 0.251 | 59.72 |

### 3.2 六条发现（都限定在 2,048 token PPL 切面）

1. **INT8 按通道接近无损，但非零损失**：24.0717→24.5319（+1.912%）；名义存储约减半（212.337→106.79 MB），但只算线性权重名义字节。
2. **动态 INT8 在 CPU 上明显退化**：74.9352（+211.30%）；这与论文摘要“INT8 几乎无损”不矛盾，因为量化粒度/激活量化/实现都不同，不能互推。
3. **NF4 单独退化 +34.66%，25% L1 剪枝单独退化 +68.01%**：两者的 PPL 都高于基线；剪枝的零占比约 0.2506。
4. **NF4 与剪枝叠加后显著更差，且顺序敏感**：NF4→剪枝 54.2538、剪枝→NF4 55.5380，差 1.2842 PPL（2.312%）；本切片未出现论文所说的“全部 16 组合崩溃”，不能声称复现了论文崩溃现象。
5. **INT8 与剪枝叠加几乎等于只剪枝**：40.5415 / 40.3893 对只剪枝 40.4433，顺序差 0.1523 PPL；在 135M/2,048 token 上，25% L1 的损失主导了 PPL。
6. **LoRA 对照只能算 modest control**：只 LoRA 23.2850（−3.27%，6 步 AdamW lr=3e-4、batch=4×128、r=8、α=16，2,442,240 可训练参数，final_train_loss 3.6225）；压缩后加 LoRA 能降低对应压缩基线的 PPL（−9.24% / −5.70% / −14.82% / −15.08%），但**仍全部高于 FP32 基线**，且比只 LoRA 高 57.64% / 31.28% / 98.48% / 102.55%。这不能证明论文“LoRA 适配本身而非蒸馏信号”的因果机制。

## 4. 七条断言（7/7 通过）

| 断言 | 核对内容 | 结果 |
|---|---|---|
| `model_and_data_provenance` | 模型 revision/许可/参数量/三文件 SHA、数据 SHA/行数/token、线性权重统计 | PASS |
| `baseline_ppl_sanity` | FP32 基线 24.0717 有限且落在合理范围 | PASS |
| `int8_per_channel_near_lossless_relative_to_nf4_and_prune` | INT8 按通道 +1.91% 明显小于 NF4/剪枝 | PASS |
| `nf4_plus_prune_materially_worse_and_order_sensitive` | NF4+剪枝远差于单独、顺序差 1.2842 PPL | PASS |
| `int8_plus_prune_stays_close_to_prune_alone` | INT8+剪枝与只剪枝接近（差 0.1523） | PASS |
| `lora_only_is_a_modest_control` | 只 LoRA 为小幅正向对照（2,442,240 参数） | PASS |
| `lora_recovery_improves_compressed_but_residual_gap_persists` | 四个压缩+LoRA 均较压缩基线下降，但仍高于基线且落后只 LoRA | PASS |

## 5. 台账、附录 J.6 与 3.5 引用

### 5.1 台账变化

| 项目 | B48 | B49 |
|---|---:|---:|
| 已进 Lab 行数 | 81 | **82** |
| 已进 Lab 唯一锚点 | 80 | **81** |
| CPU 机制探针行 | 79 | **80** |
| 解析探针行 | 2 | 2 |
| 未进 Lab 文献锚点 | 53 | **52** |
| 其中需领域数据 | 33 | **32** |
| domain 三档 `public_small_probe / needs_open_model / needs_private_or_large` | 0 / 21 / 12 | **0 / 20 / 12** |
| triage `0 / 32 / 15 / 5` | 0 / 33 / 15 / 5 | **0 / 32 / 15 / 5** |

- `frontier/anchor_triage.yaml` 给 `nema2026compression` 加 `resolved_in: B49` 与 `pilot_json: outputs/vApp/b49_compression_pilot.json#probes.nema2026compression`，仍保留 B41 原始 111 个唯一 bibkey；`ANCHOR_TRIAGE.md` 只列剩余 52 行。
- `frontier/domain_data_triage.yaml` 移除 `nema2026compression`，`counts_expected` 改为 `public_small_probe=0`、`needs_open_model=20`、`needs_private_or_large=12`；`build_anchor_levels.py` 强校验 32 条全部有档位且计数一致；`DOMAIN_DATA_TRIAGE.md` 明示“B49 已把 `nema2026compression` 用 SmolLM2-135M + WikiText-2 节选移入 Lab”。
- `ANCHOR_PRIORITY.md` 仍为剩余 0 行/0 章，P0/P1/P2 全 0；表内注明剩余 52 条文献锚点为 32 领域数据 + 15 硬件/集群 + 5 综述/立场。
- **领域数据覆盖**：从 B48 的 5/38 升到 **6/38**（B46 三条 + B47 一条 + B48 一条 + B49 一条）；分诊不等于验证，B49 只是 135M 单模型的机制切面。

### 5.2 附录 J.6 与 3.5 论文地图

- `docs/appendices/J_lab_boundary_questions.md` 增 J.6（对应 `outputs/vApp/b49_compression_pilot.json`）：题目要求看 `baseline_fp32`、`int8_per_channel`、`nf4_b64`、`prune25_l1`、`nf4_then_prune25`、`prune25_then_nf4`、`lora_only_fp32` 与 `lora_controls`，回答“能否说论文 INT8 结论错 / 压缩崩溃被复现 / 剪枝省内存 / LoRA 恢复了”；参考答案写出 24.07→24.53/32.42/40.44/54.25/55.54、顺序差 1.2842、只 LoRA −3.27%、四个压缩+LoRA 仍高于基线且比只 LoRA 高 31–103%，并写清 fake quant、稠密剪枝、2,048 token、单 seed、非全量复现等不能声称项。**作者自评 5–8 分钟，无外部试做数据。**
- 3.5 `docs/volumes/v03/ch05.md` 的 `nema2026compression` 条目加 1 句 B49 试点引用（`b49_compression_pilot.json`、J.6、关键百分比、“不是全量复现”）；不改 67 章结构与节数。3.5 中文字符压到 **8,993**（≤9,000，余量 7），4.7 保持 8,016（≥8,000，余量 16），全库 `below_target=0`。

## 6. 复现、测试与门禁

| 检查 | 命令 | 结果 |
|---|---|---|
| B49 试点 | `LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.b49_compression_pilot` | 1 锚点、14 配置、7/7 断言、seed=49、约 207.8s；独立重跑剥离顶层/探针/configs 的全部计时字段后完全一致（`deterministic_excluding_all_timing=True`） |
| 模型/数据卡 | `tests/test_b49_compression_pilot.py::test_b49_data_model_card_and_registry` | 数据卡关键词、模型卡 SHA、`data/open/README.md` 登记通过；本地权重存在时复核 `model.safetensors` SHA-256 |
| 压缩助手函数 | `tests/test_b49_compression_pilot.py::test_b49_compression_helpers_are_deterministic` | 8×8 小张量上的 INT8 按通道误差界、NF4 码本/零值、25% 剪枝零占比 0.24–0.26、重复执行按位一致、名义 MB 公式通过 |
| 台账 | `python tools/build_anchor_levels.py` + `python tools/build_anchor_priority.py` | 134 条：82 行/81 唯一已进 Lab（80 CPU 机制 + 2 解析）+ 52 文献锚点；triage 0/32/15/5；domain 0/20/12；`triage_rows=52`；剩余 0 行/0 章 |
| 正文读数门禁 | `python tools/audit_readings.py` | 101/101、旧值 18/18、`all_ok=true`（B49 不改正文读数；仍 `revision: B45`） |
| 字数/结构门禁 | `tools/audit_depth.py`、`lint_chapters.py`、`lint_specs.py`、`lint_frontier.py --scope all` | `SPECIAL: PASS`、`below_target=0`；6/6、13/13、1550/1550 |
| 数据审计（历史） | `python tools/audit_open_data.py` | 4/4；B47 的 Adult/Bank/SMS 审计与官方字段级 diff 不受 B49 影响 |
| 全量测试 | `python -m pytest -q` | **349 passed**（101.66s，3 条既有 warning，其中 1 条 PEFT FutureWarning、2 条 multiprocessing DeprecationWarning）；B49 新增 `tests/test_b49_compression_pilot.py` 5 项；B40–B48 计数断言与 `probe_sources` 列表全部同步 |

- 复跑只证明**同一云主机、同一执行者、当前工作树、同一 Python/PyTorch/transformers 版本、已缓存权重**下稳定；不证明跨机器/跨版本/不同 CPU 指令集下逐位一致；不替代独立同行评审；单 seed=49。
- `int8_dynamic_cpu` 的 `zero_fraction` 为 `null`（PyTorch 动态量化不暴露等价稠密权重零占比）；非 LoRA 配置 `lora=null`；这些是契约字段，不是缺失数据。

## 7. 边界与不能声称

1. **不是论文全量复现**：原论文用 4 个 2.7B–7B SLM、72 个压缩配置加 48 个顺序分析；B49 只用 135M 单模型、单 seed、2,048 token PPL 的 14 配置，不能把 PPL 方向当成完整论文结论，也不能声称复现了论文的“NF4+剪枝全组合崩溃”。
2. **不是准确率/生成质量评测**：只测下一个 token 的 PPL（2,048 token 评测块），没有 benchmark 准确率、生成样例人工评估、推理/代码能力或安全评测；PPL 下降不等于任务能力同幅下降。
3. **不是真实显存/时延测量**：名义线性权重字节只算 BF16/INT8/NF4 的权重与元数据，不含 embedding/lm_head/优化器/激活/KV cache；未测实际 RSS、延迟、吞吐。非结构化剪枝是稠密张量，**不节省存储或算力**。
4. **动态 INT8 与论文 INT8 配方不同**：PyTorch CPU 动态 INT8 是 per-tensor + 激活量化；`int8_per_channel` 是 weight-only fake quant；两者都不能反推论文 INT8 结论对错。`int8_dynamic_cpu` 的 +211% 是当前实现/配置下的机制观察。
5. **LoRA 对照不是机制定论**：只 6 步 AdamW、单一学习率/秩、无超参搜索；只 LoRA 的 −3.27% 是 modest control；压缩+LoRA 的改善不能区分“适配本身”与“蒸馏信号”，也不构成对论文结论的因果检验。
6. **数据与模型复用边界**：只使用既有 WikiText-2 节选的前 3,072 训练 token 与 2,048 评测 token；SmolLM2-135M 是 2024/2025 年公开小模型，不能代表 2.7B–7B SLM；模型权重不随仓库/zip 分发，首次运行需网络下载。
7. **单 seed 与切面边界**：seed=49；评测块只有 16×128；没有多 seed 置信区间、没有换评估块稳定性、没有跨模型复验；独立重跑一致只证明确定性，不证明统计泛化。
8. **不声称 9.9**：十专家模拟均分 **9.68/10**（B48 9.64），未达 9.9，也不是独立同行评审；附录 J.6 无外部试做；B49 不把模拟分数写成达标。

## 8. 十专家模拟复评

详见同目录（仓库上级）`大模型教科书_十专家审核意见_B49.md`。

| 专家视角 | B48 | B49 |
|---|---:|---:|
| 课程设计与教材结构 | 9.65 | 9.68 |
| LLM 预训练与优化 | 9.34 | 9.44 |
| 数据工程 | 9.72 | 9.75 |
| 推理与解码 | 9.28 | 9.33 |
| 系统与架构 | 9.58 | 9.62 |
| 评测与可复现 | 9.90 | 9.92 |
| 教材编辑 | 9.76 | 9.79 |
| 学术前沿与证据 | 9.90 | 9.92 |
| 习题与认知负荷 | 9.38 | 9.43 |
| 形式与一致性 | 9.85 | 9.88 |
| **均分** | **9.64** | **9.68** |

**结论：B49 十专家模拟均分 9.68/10（B48 为 9.64，提升约 0.04），未达 9.9。** 本轮最实的进步是第一次把 **开源预训练权重**（SmolLM2-135M，Apache-2.0）纳入固定 revision 的 CPU 试点，并给出可复算的压缩/剪枝/LoRA 交互结果（含顺序敏感与 LoRA 对照）；最大差距仍是单模型/单 seed/2,048 token PPL、无准确率与真实时延/显存、32 条领域锚点仍未进 Lab、附录 J 无外部试做、模拟评审非独立。

## 9. 下一轮建议（B50 候选，不承诺达到 9.9）

1. **不要用同一 135M/2,048 token 切片反复刷同类配置**：B49 已把机制切面做实，继续在同一评测块加配置收益递减；若复验，优先做多评测块/多 seed 的稳定性小实验，而不是堆配置数。
2. **优先核验下一条 `needs_open_model` 中能用现有小权重与公开小集落地的锚点**：候选包括 6.x/8.x 的检测/解释类锚点；先核验数据集许可、模型许可、CPU 时间与是否真能验证机制，再决定是否进 Lab；不得为了覆盖率把弱信号包装成论文复现。
3. **3.5 可选深化**：用同一 SmolLM2-135M 在更多评测块（如 8–16 个独立块）复核 14 配置的 PPL 排序稳定性，并报告块间离散度；仍不声称真实显存/时延或下游准确率。
4. **保持红线与外部边界**：3.5≤9,000 / 4.7≥8,000 继续作为改动门禁；附录 J 维持“作者自评、无外部试做”；不把任何模拟专家分数写成 9.9 或独立评审。
5. **如实评审**：B50 完成后继续十专家同口径模拟复评；未达 9.9 不宣称达标。

## 10. 交付物清单

- `大模型教科书_B49_压缩交互试点交付包.zip`（仓库全部文件、数据与数据卡、B49 报告与专家意见、SHA-256 清单；排除 `__pycache__`/`.pytest_cache`/`.git`/`.pyc`/`.DS_Store` 与 270 MB 模型权重）
- `大模型教科书_B49_压缩交互试点报告.md`（本文件；仓库副本 `B49_REVISION_REPORT.md`）
- `大模型教科书_十专家审核意见_B49.md`
- `B49_DELIVERY_SHA256.txt`（zip 与报告/专家意见的 SHA-256）