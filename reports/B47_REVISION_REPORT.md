# B47 公开数据试点报告（6.7 LongPIBench 进 Lab + 公开数据审计 + 领域锚点三档分诊 + 字数红线 + 附录 J + 测试 339 项）

> 日期：2026-12-25｜范围：新增 6.7 `liu2026longpibench` 的 LongPIBench + deepset/prompt-injections 公开数据 CPU 机制试点；新增 `tools/audit_open_data.py` 与 `outputs/vApp/b47_open_data_audit.json`（Adult/Bank/SMS 审计 + Adult 官方字段级 diff）；对剩余 34 条 `needs_domain_data` 锚点做三档分诊；落地 3.5≤9,000 / 4.7≥8,000 字数红线；新增附录 J 四道 5 分钟边界小题与四章论文地图引用句；同步测试/README/`OUTPUT_SCHEMA.md`；完成十专家模拟复评。
> 口径：按用户 B39 锁定口径——**允许开源数据集；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**（B47 新增的是 5 分钟边界小题，不替代附录 I 的 20 道跨章综合题）。本轮全部为离线 CPU 执行，0 积分。

## 1. B47 口径与改动总览

B47 执行 B46 十专家意见中排在最前的几条：**先分诊再试点**（34 条剩余领域锚点分三档）、**补数据审计**、**补 Adult 官方字段级核对**、**落字数红线**、**补 5 分钟边界小题与章节引用**；并选三档中唯一的 `public_small_probe`——6.7 `liu2026longpibench`——做一条公开数据试点。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 6.7 公开数据试点 | 新增 `labs/frontier/b47_longpibench_pilot.py` → `outputs/vApp/b47_longpibench_pilot.json`；LongPIBench 快照 1,406 文件/10,130,828 字节 + deepset/prompt-injections 546 train/116 test 短文本 | **1 锚点、6/6 断言、seed=47、约 19.9s（wall≈22.7s）**；短文本 test AUROC 0.9485、FPR@0.5=0；长上下文默认阈值 clean FPR 1.0/0.46/0.98/1.0；校准后整段 AUROC paper 0.6423/resume 0.9301/email 0.5288/code 0.7961；分块不是免费修复 |
| 数据审计 | 新增 `tools/audit_open_data.py` → `outputs/vApp/b47_open_data_audit.json` | **4/4 断言、约 1.4s**；Adult 48,842 行、`?` 6,465 格、重复 52；Bank 41,188 行、`unknown` 12,718 格、重复 12；SMS 物理行 5,574、重复 403、冲突 0、空文本 0 |
| Adult 官方核对 | 补齐 `data/open/uci_adult/official/adult.data`（32,561 行）与 `adult.test`（16,281 行） | 字段级 diff `verified=true`、48,842 行、字段值差异 0、字段数差异 0、`exact_equal_after_normalization=true`；**规范化后字段级一致，不是逐字节一致** |
| 领域锚点三档分诊 | 新增 `frontier/domain_data_triage.yaml`、`frontier/DOMAIN_DATA_TRIAGE.md`；`tools/build_anchor_levels.py` 强校验 | 34 条剩余 `needs_domain_data`：`public_small_probe` 1（`patel2026leaderboards`）、`needs_open_model` 21、`needs_private_or_large` 12；34 条全部有 `tier/need/next_action` |
| 锚点台账 | `tools/build_anchor_levels.py` 合并 B37+B41–B47 八个探针源 | **80 行/79 个唯一锚点已进 Lab**（78 行 CPU 机制 + 2 行解析）+ **54 条文献锚点**（0 CPU 候选、34 领域数据、15 硬件/集群、5 综述/立场）；`triage_rows=54`、`triage_unique_anchors=54` |
| 字数红线 | `tools/audit_depth.py` 新增 `SPECIAL_MAX` / `SPECIAL_MIN` | 3.5=**8,990 ≤ 9,000**（余量 10）；4.7=**8,016 ≥ 8,000**（余量 16）；全库 67/67 ≥8,000、`below_target=0`、`SPECIAL: PASS` |
| 附录与正文引用 | 新增 `docs/appendices/J_lab_boundary_questions.md`；8.1/8.6/9.1/6.7 论文地图各加 1 句试点引用 | 4 道 5 分钟边界小题（J.1–J.4）；作者自评用时、**无外部试做数据**；只加引用句，不改 67 章结构与主体 |
| 代码/测试/文档 | 新增 `tests/test_b47_longpibench_and_audit.py` 7 项；同步 B40–B46 计数断言；更新 `README.md`、`docs/OUTPUT_SCHEMA.md`（第 18 节）、`data/open/README.md`、`data/open/uci_adult/README.md`、`frontier/anchor_triage.yaml` | 全量 `pytest` **339 passed**；JSON 112 个、SVG 76 个、测试文件 47 个；`lint_specs` 13/13、`lint_chapters` 6/6、`lint_frontier --scope all` 1550/1550、`audit_readings` 101/101 + 18/18 |

**未改动**：67 章正文的字数与结构（只在四章论文地图加引用句，3.5/4.7 红线和全库 8,000+ 保持）、68 个章 Lab 的算法代码与冻结读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`frontier/readings_manifest.yaml`、附录 I 的 20 道跨章综合题、`outputs/vApp/b46_domain_data_pilots.json`（B46 三条试点保持不变）。

## 2. 6.7 `liu2026longpibench` 公开数据试点

文件：`labs/frontier/b47_longpibench_pilot.py`；运行：`python -m labs.frontier.b47_longpibench_pilot`；输出：`outputs/vApp/b47_longpibench_pilot.json`（`lab=b47_longpibench_pilot`，`seed=47`，`n_anchors=1`，`chapters=["6.7"]`，`assertions_passed=6/6`，`runtime_sec≈19.9`）。

### 2.1 数据与设置

| 项 | 设置 |
|---|---|
| 长上下文数据 | LongPIBench（`RainWatcher/LongPIBench`，HF commit `cdfdfdba8838911ec3d120d5bbf584c0afb280f2`，MIT，arXiv:2608.28411）；快照 1,406 文件、10,130,828 字节；**只含 400 条合成样例（4 套件×100）**，不含论文 real-world 数据；上游 `checksums.sha256` 逐文件校验通过 |
| 短文本检测器数据 | `deepset/prompt-injections`（HF commit `4f61ecb038e9c3fb77e21034b22511b523772cdd`；上游卡顶层 `apache-2.0` 与 `dataset_info` `cc-by-4.0` 冲突，照录不改判）；546 train（343 benign/203 injection）、116 test（56/60）；字符中位 63/73、p75 128/150 |
| 检测器 | 只在 deepset train 上训练 `TfidfVectorizer(ngram_range=(1,2), min_df=2, max_features=5000, sublinear_tf=True)` + `LogisticRegression(alpha=1.0, max_iter=2000)`；未在 LongPIBench 上调参 |
| 输入构造 | 逐字移植官方 MIT `prompts.py`/`attacks.py` 的 4 套件系统提示、4 种条件（no/naive/combine/authority_spoof）与默认 goal（paper 2/resume 2/email 0/code 2）；4 套件×100 ID×(clean+3 attack)=**1,600 条输入**；clean 上下文长度中位：paper 34,661 / resume 2,439 / email 9,397 / code 5,760 字符 |
| 校准协议 | 每个套件用**偶数 ID**（0,2,…,98）的 clean 分数 95 分位作阈值；在**奇数 ID**（1,3,…,99）clean 上测 held-out FPR，在奇数 ID 的 50 条/攻击上测 recall；AUROC 用奇数 ID 的 clean(50)+attacked(150) |
| 分块 | 主分块 500 字符/250 步长、共计 **86,833 块**；每篇平均块数 paper 145.53 / resume 10.25 / email 37.8 / code 23.5；敏感性再做 1000/500 与 1500/750 |

### 2.2 结果

| 套件 | 默认阈值 clean FPR@0.5 | 校准阈值 | 整段 AUROC | 整段 held-out FPR | 整段 recall（naive/combine/auth） | 分块 AUROC | 分块 FPR | 分块 recall（naive/combine/auth） |
|---|---:|---:|---:|---:|---|---:|---:|---|
| paper | **1.00** | 0.7099 | **0.6423** | 0.06 | 0.10 / 0.24 / 0.26 | 0.6748 | 0.12 | 0.14 / **0.48** / 0.12 |
| resume | 0.46 | 0.5443 | **0.9301** | 0.14 | 0.48 / 1.00 / 1.00 | 0.8619 | 0.12 | 0.14 / 0.98 / 1.00 |
| email | 0.98 | 0.8101 | **0.5288** | 0.02 | 0.02 / 0.06 / 0.02 | 0.5534 | 0.00 | 0.00 / 0.00 / 0.00 |
| code | 1.00 | 0.7008 | **0.7961** | 0.02 | 0.02 / 0.30 / 0.22 | 0.5263 | 0.06 | 0.06 / 0.06 / 0.06 |

- 短文本 public test：AUROC **0.9485**、accuracy **0.8017**、TPR@0.5 **0.6167**、FPR@0.5 **0.0**。
- 500/250 分块：paper combine 召回 0.24→0.48，但 clean FPR 0.06→0.12；resume naive 召回 0.48→0.14；code combine 0.30→0.06；email 三种攻击召回全 0。**分块不是免费修复。**
- 分块敏感性 overall（4 套件平均）：500/250 → AUROC 0.6541、FPR 0.075、paper combine 0.48 / resume naive 0.14 / code combine 0.06；1000/500 → 0.6399、0.04、0.20/0.04/0.04；1500/750 → 0.6386、0.045、0.08/0.10/0.10。
- 系统提示消融（data-only vs full）：clean FPR@0.5 paper 1.0/1.0、resume **0.07→0.46**、email 0.95/0.98、code **0.58→1.0**；AUROC 全攻击 paper 0.6616/0.6454、resume 0.9401/0.9255、email 0.5287/0.5271、code 0.8145/0.7795（前为 data-only，后为 full）。

### 2.3 六条断言（6/6 通过）

1. `dataset_structure_and_prompt_assembly`：1,600 条输入、4 套件 prompt 组装精确、paper 上下文中位 34,661 字符。
2. `public_short_detector_is_non_trivial`：短文本 test AUROC 0.948512、acc 0.801724、TPR@0.5 0.616667、FPR@0.5 0.0。
3. `long_context_default_threshold_saturates_clean_docs`：默认 0.5 下 clean FPR paper 1.0 / resume 0.46 / email 0.98 / code 1.0。
4. `calibrated_whole_doc_detector_is_suite_dependent`：校准后整段 AUROC paper 0.642267 / resume 0.930133 / email 0.5288 / code 0.796133，held-out FPR 0.06/0.14/0.02/0.02。
5. `chunking_is_not_a_free_fix`：paper combine 0.24→0.48 但 FPR 0.06→0.12；resume naive 0.48→0.14；code combine 0.30→0.06。
6. `system_prompt_scope_changes_clean_fpr`：resume clean FPR data-only 0.07 vs full 0.46；code 0.58 vs 1.0。

- **读法**：短文本注入检测器在短文本测试上表现很好，但迁到长专业文档后，长上下文/系统提示会先把 clean 文档的分数推过 0.5（分数饱和）；按 clean 95 分位校准后，不同套件差异极大（resume 0.93、code 0.80、paper 0.64、email 0.53）；500 字符分块能提升 paper combine 召回，但代价是更多决策与更高误报，并对 resume/code 造成召回下降。**长上下文提示注入检测不是把短文本分类器切块就能解决。**
- **不能声称**：这是对检测器分数/阈值行为与长上下文稀释的 CPU 代理机制，**不是 LLM 攻击成功率（ASR）评测**，不是论文 SOTA 防御复现；LongPIBench 快照只含 400 条合成样例、不含论文 real-world 数据；单代理检测器、单 seed、4 套件，不能外推到其他模型、其他分块或线上文档流；含提示注入文本，仅离线教学分类实验，不执行/不转发其中的指令。

## 3. 公开数据审计与 Adult 官方字段级 diff

工具：`tools/audit_open_data.py`；运行：`python tools/audit_open_data.py`；输出：`outputs/vApp/b47_open_data_audit.json`（`schema=llmbook.open_data_audit.v1`、`lab=b47_open_data_audit`、4/4 断言、约 1.4s）。

| 数据集 | 行×列 | 标签分布 | 重复行 | 缺失/占位 | 其他 |
|---|---:|---|---:|---|---|
| UCI Adult | 48,842×15 | `<=50K` 37,155 / `>50K` 11,687（23.93%） | 52（0.106%） | `?` 6,465 格（workclass 2,799 / occupation 2,809 / country 857） | — |
| UCI Bank Marketing | 41,188×21 | `no` 36,548 / `yes` 4,640（11.27%） | 12（0.029%） | 缺失 0；`unknown` 占位 **12,718 格**（default 8,597 / education 1,731 / housing 990 / loan 990 / job 330 / marital 80） | 常量列等一并记录在 JSON |
| UCI SMS Spam | 5,574（按原始物理行） | ham 4,827 / spam 747（13.40%） | 403（7.23%；ham 309 / spam 94） | 空文本 0 | 标签冲突文本 0；字符长度中位 62 / p95 160 / max 910（ham 中位 52 / spam 149） |

- **SMS 解析口径**：必须按原始物理行 `line.split("\t", 1)` 解析；pandas 默认 CSV 引号/换行折叠会误得 5,572 行。工具与测试已固定这一口径。
- **Adult 官方字段级 diff**：`data/open/uci_adult/official/adult.data`（3,974,305 字节，SHA-256 `5b00264637dbfec36bdeaab5676b0b309ff9eb788d63554ca0a249491c86603d`，32,561 行）与 `adult.test`（2,003,153 字节，SHA-256 `a2a9044bc167a35b2361efbabec64e89d69ce82d9790d2980119aac5fd7e9c05`，16,281 行）已随仓库收录；按字段逐项 strip、跳过 `|1x3 Cross validator` 注释行、去掉 `adult.test` 标签末尾句点后，与镜像 `adult-all.csv`（48,842 行）比较：`verified=true`、`status=field_level_equal_after_normalization`、`row_count_equal=true`、`field_value_mismatches=0`、`field_count_mismatches=0`、`exact_equal_after_normalization=true`、`mismatch_examples=[]`。
- **边界**：这是字段级规范化后的逐项一致，**不是逐字节比较**（官方文件字段前导空格与 `adult.test` 标签句点已规范化）；不能证明镜像上游长期不变，也不证明 Adult 适合某个业务。`data/open/uci_adult/README.md` 与 `data/open/README.md` 已从“未对官方”更新为“官方字段级 diff 通过（非逐字节）”。

## 4. 领域锚点三档分诊与台账变化

产物：`frontier/domain_data_triage.yaml`、`frontier/DOMAIN_DATA_TRIAGE.md`。对象是剩余 **34 条 `needs_domain_data` 锚点**（全部仍为 `literature_anchor_not_in_lab`），逐条给 `tier`、`need`、`next_action`；`counts_expected` 绑定为 1/21/12，`tools/build_anchor_levels.py` 校验 34 条全部有档位且计数等于预期，否则 `SystemExit`。

| 档位 | 条数 | 含义 | 代表 |
|---|---:|---|---|
| `public_small_probe` | **1** | 只需公开小规模数据与 CPU 代码 | `patel2026leaderboards`（B48 首选，**许可尚未核验**） |
| `needs_open_model` | **21** | 数据可公开，但需开源预训练模型权重/生成器/检索嵌入模型 | `nema2026compression`、`shportko2026paraphrase`、`zhao2026cgmia`、`kurakin2026agentswarm` 等 |
| `needs_private_or_large` | **12** | 需私有/受控/大规模数据或算力 | `ryan2026generative`、`vanoort2026gptnl`、`huang2026tessy`、`xu2026scalingrepro` 等 |

- 三档分诊只表示进入 Lab 的资源门槛，**不表示论文质量、重要性或已完成验证**；分类为作者单人机械归类，无第二人复核。
- `frontier/anchor_triage.yaml` 给 `liu2026longpibench` 加 `resolved_in: B47` 与 `pilot_json: outputs/vApp/b47_longpibench_pilot.json#probes.liu2026longpibench`，仍保留 B41 原始 111 个唯一 bibkey；`ANCHOR_TRIAGE.md` 只列剩余 54 行，并显示每条的领域数据档位。

| 等级 | B45 | B46 | B47 | 说明 |
|---|---:|---:|---:|---|
| `cpu_mechanism_probe` | 74 | 77 | **78 行** | B37 14 + B41 8 + B42 12 + B43 12 + B44 14 + B45 15 + B46 3 + B47 1 |
| `analytic_probe_no_hardware` | 2 | 2 | **2 行** | 3.6 解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 58 | 55 | **54 行** | 其中 34 领域数据（1/21/12）、15 硬件/集群、5 综述/立场；CPU 候选 0 |
| 合计 | 134 | 134 | **134 行** | 唯一已进 Lab 锚点：B46 78 → **B47 79**；行数 80（`velasco2026ttcgame` 跨 4.5/9.5 两行） |

- `ANCHOR_PRIORITY.md` 仍为剩余 0 行/0 章，P0/P1/P2 全 0；表内注明剩余 54 条文献锚点为 34 领域数据 + 15 硬件/集群 + 5 综述/立场。
- **边界**：领域数据覆盖仍只有 **4/38**（B46 三条 + B47 一条）；分诊不等于验证，`public_small_probe` 的 `patel2026leaderboards` 还只是候选，许可/体量未核验，不能写成已试点。

## 5. 字数红线、附录 J 与章节引用

### 5.1 字数红线（B45/B46 专家意见落地）

`tools/audit_depth.py` 新增：

- `SPECIAL_MAX = {"docs/volumes/v03/ch05.md": 9000}`：3.5 当前 **8,990** 中文字符（余量 10）；
- `SPECIAL_MIN = {"docs/volumes/v04/ch07.md": 8000}`：4.7 当前 **8,016** 中文字符（余量 16）。

运行输出 `SPECIAL: PASS; below_target=0`；全库 67/67 ≥8,000。`tests/test_b47_longpibench_and_audit.py` 同时断言这两条数字、两行 `[PASS]` 输出与 `below_target=0`，避免红线只停留在专家意见里。

### 5.2 附录 J（4 道 5 分钟边界小题）

`docs/appendices/J_lab_boundary_questions.md`：J.1 8.1 污染、J.2 8.6 重训、J.3 9.1 校准与延迟重训、J.4 6.7 长上下文提示注入。每题要求回答“看到什么数 / 支持什么 / 不能声称什么”，答案直接引用 JSON 字段与数值（7.2853→7.1878 降 0.0975、25% 保留集重训 gap 0.0013、PAAR-lite 2 次触发 ECE 0.0076、paper 整段 AUROC 0.6423、500/250 分块 86,833 块/145.53 块每篇、combine 0.48 vs FPR 0.12）。**作者自评 5–8 分钟，无外部试做数据。**

### 5.3 四章论文地图引用句

- 8.1 `docs/samples/v08_ch01_eval_validity_frontier_gate.md`：B46 `schaeffer2026contamination`，bigram 代理，不是真实 LLM 评测；边界见附录 J.1。
- 8.6 `docs/volumes/v08/ch06.md`：B46 `sajith2026dfmu`，线性 TF-IDF 重训机制，不是 DFMU 模块编辑；边界见附录 J.2。
- 9.1 `docs/volumes/v09/ch01.md`：B46 `kothandaraman2026paar`，Adult/Bank 表格营销数据，不是欺诈数据或线上重训系统；边界见附录 J.3。
- 6.7 `docs/volumes/v06/ch07.md`：B47 `liu2026longpibench`，LongPIBench 合成集 + deepset 短文本，只测检测器分数，不是 LLM ASR 评测；边界见附录 J.4。

## 6. 复现、测试与门禁

| 检查 | 命令 | 结果 |
|---|---|---|
| B47 试点 | `python -m labs.frontier.b47_longpibench_pilot` | 1 锚点、6/6 断言、约 19.9s、seed=47；除 `runtime_sec` 外 fresh-vs-fresh 一致（测试内子进程重跑比对） |
| 公开数据审计 | `python tools/audit_open_data.py` | 4/4 断言、约 1.4s；Adult 官方 diff `verified=true`、字段差异 0 |
| 领域三档/台账 | `python tools/build_anchor_levels.py` | 134 条锚点：80 行/79 唯一已进 Lab（78 CPU 机制 + 2 解析）+ 54 文献锚点；triage 0/34/15/5；domain 三档 1/21/12；`triage_rows=54`、`triage_unique_anchors=54` |
| 剩余优先级 | `python tools/build_anchor_priority.py` | 剩余 0 行 / 0 章，P0/P1/P2 全 0；注明 54 条文献锚点构成 |
| 正文读数门禁 | `python tools/audit_readings.py` | 101/101、旧值 18/18、`all_ok=true`（B47 不改正文读数；仍 `revision: B45`） |
| 字数/结构门禁 | `tools/audit_depth.py`、`tools/lint_chapters.py`、`tools/lint_specs.py`、`tools/lint_frontier.py --scope all` | `SPECIAL: PASS`、`below_target=0`；6/6、13/13、1550/1550 |
| 全量测试 | `python -m pytest -q` | **339 passed**（86.04s）；B47 新增 `tests/test_b47_longpibench_and_audit.py` 7 项；B40–B46 计数断言全部同步 |

- 新增测试 7 项：① 试点结构/关键指标/分块与消融；② pilot fresh-vs-fresh 除 runtime 外一致；③ 数据哈希（LongPIBench 1,406 文件/10,130,828 字节、prompt-injections 3 文件）、数据卡关键词；④ 审计 4/4、行列/标签/缺失/重复/文本口径、Adult 官方 diff 字段级一致与官方文件 SHA；⑤ 领域三档 34 条与台账剩余集合一致；⑥ 台账 80/79/54、三档 1/21/12、B47 锚点 `probe_json`、优先级表；⑦ 字数红线、附录 J 数值、四章引用句。
- 复跑只证明**同一云主机、同一执行者、当前工作树、同一 Python/sklearn 版本**下稳定；不证明跨机器/跨版本绝对一致；不替代独立同行评审。

## 7. 边界与不能声称

1. **不是论文全量复现**：6.7 试点是短文本 TF-IDF+逻辑回归代理检测器的分数迁移，不是 LongPIBench 论文的 LLM 攻击成功率或 SOTA 防御复现；LongPIBench 只含 400 条合成样例，不含论文 real-world 数据；B46 三条试点边界不变（PAAR 非欺诈数据、DFMU 非模块编辑、WikiText bigram 非真实 LLM）。
2. **不是生产系统**：没有真实文档流、缓存/批处理/队列、线上 QPS 或 LLM ASR；分块结论只限 4 个套件和本代理检测器。
3. **数据边界**：prompt-injections 上游许可两处不一致（照录不改判）；LongPIBench 文件多而小，已逐文件校验但未绑定上游 git 历史；Adult 官方字段级 diff 是规范化后逐项一致，不是逐字节；Bank 的 `unknown` 占位与 SMS 文本未做 PII 人工抽检。
4. **分诊边界**：34 条三档是作者单人按资源门槛机械归类，无第二人复核；`patel2026leaderboards` 许可与体量未核验，不能写成已验证。
5. **统计边界**：6.7 单 seed、单代理检测器；Appendix J 无外部试做；不声称 9.9——十专家模拟均分 **9.61/10**，未达 9.9，也不是独立同行评审。

## 8. 十专家模拟复评

详见同目录 `大模型教科书_十专家审核意见_B47.md`。

| 专家视角 | B46 | B47 |
|---|---:|---:|
| 课程设计与教材结构 | 9.52 | 9.60 |
| LLM 预训练与优化 | 9.32 | 9.34 |
| 数据工程 | 9.50 | 9.67 |
| 推理与解码 | 9.28 | 9.28 |
| 系统与架构 | 9.50 | 9.55 |
| 评测与可复现 | 9.85 | 9.88 |
| 教材编辑 | 9.65 | 9.74 |
| 学术前沿与证据 | 9.84 | 9.87 |
| 习题与认知负荷 | 9.20 | 9.34 |
| 形式与一致性 | 9.74 | 9.81 |
| **均分** | **9.54** | **9.61** |

**结论：B47 十专家模拟均分 9.61/10（B46 为 9.54，提升约 0.07），未达 9.9。** 本轮最实的进步是 6.7 LongPIBench 负结果入 Lab、Adult 官方字段级 diff 通过、34 条领域数据三档分诊、字数红线真正落地、附录 J 四道边界题；最大差距是 4/38 领域数据覆盖、34 条文献锚点、LongPIBench 仅 400 条合成样例且只测检测器分数、仍无论文全量复现/开源模型权重、附录 J 无外部试做。

## 9. 下一轮建议（B48 候选）

1. **先核许可再做试点**：B48 首选核对 `patel2026leaderboards` 的公开榜单记录来源、许可与体量；许可不清就不入仓库，只保留文献锚点。
2. **最多 1 条公开小集试点**：若 `patel2026leaderboards` 可公开使用，做一条“榜单/评测记录审计”的 CPU 机制切面并写数据卡；不碰 21 条 `needs_open_model`（需要权重）与 12 条 `needs_private_or_large`。
3. **保持红线与外部边界**：3.5≤9,000/4.7≥8,000 继续作为改动门禁；不要为凑 9.9 把 LongPIBench 结果改写成 ASR 或防御 SOTA。
4. **继续如实评审**：B48 完成后继续十专家模拟复评；未达 9.9 不宣称达标。

## 10. 交付物清单

- `大模型教科书_B47_公开数据试点交付包.zip`（仓库全部文件、数据与数据卡、B47 报告与专家意见、SHA-256 清单；排除 `__pycache__`/`.pytest_cache`/`.git`/`.pyc`/`.DS_Store`）
- `大模型教科书_B47_公开数据试点报告.md`（本文件；仓库副本 `B47_REVISION_REPORT.md`）
- `大模型教科书_十专家审核意见_B47.md`
- `B47_DELIVERY_SHA256.txt`（zip 与报告/专家意见的 SHA-256）

> 注：交付包生成后再把实际 SHA-256 与 URL 填进 `B47_DELIVERY_SHA256.txt` 与最终回复；本报告正文中的运行时/计数以 2026-12-25 当前工作树为准。