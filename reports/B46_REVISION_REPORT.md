# B46 公开数据领域锚点试点报告（3 条原 `needs_domain_data` 锚点进 Lab + 数据卡/许可/SHA + 台账 79 行/78 唯一 + 测试 332 项）

> 日期：2026-12-25｜范围：首次引入 3 个 UCI 公开数据集并复用 WikiText-2 节选，对 9.1 `kothandaraman2026paar`、8.6 `sajith2026dfmu`、8.1 `schaeffer2026contamination` 三条原 `needs_domain_data` 锚点做 CPU 机制试点；补齐数据卡、许可与 SHA-256；重建锚点台账与分诊；更新测试/README/`OUTPUT_SCHEMA.md`；完成十专家模拟复评。
> 口径：按用户 B39 锁定口径——**允许开源数据集；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**（B46 未改附录 I）。本轮全部为离线 CPU 执行，0 积分。

## 1. B46 口径与改动总览

B46 执行 B45 十专家意见中排在最前的数据工程/学术前沿建议：**从 38 条 `needs_domain_data` 锚点中挑 3 条许可清楚的公开小数据集做机制试点，先写数据卡、许可与协议，再落实验**；同时保持“不是论文全量复现、不是欺诈数据、不是真实 LLM 评测”的边界。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 公开数据集 | 新增 `data/open/uci_adult/`、`data/open/uci_bank_marketing/`、`data/open/uci_sms_spam/` 三个目录；复用 `data/open/wikitext2/` | 4 个数据集均有来源、DOI、许可、SHA-256、预处理与边界说明；总登记 `data/open/README.md` |
| 9.1 PAAR 试点 | UCI Adult（48,842 行）+ Bank Marketing（41,188 行）做 prevalence shift 校准与自适应重训流 | Adult naive ECE 0.107→EM 校正 0.0075；Bank 0.050→0.0113；AUC 不变；4 批流 PAAR-lite 仅 2 次重训、平均 ECE 0.0076 / 0.0162，接近 always-retrain 0.0074 / 0.0159 |
| 8.6 DFMU 试点 | UCI SMS Spam（5,574 行 / 747 spam）做精确重训、25% 保留集 data-frugal 重训（5 次子集）、仅遗忘集梯度上升对照 | 原模型成员 gap 0.0689；精确重训 −0.0031；25% 数据 5 次重训均值准确率 96.48%±0.64pp、gap 均值 0.0013、最大 0.0187；梯度上升 gap 0.0655、对照 spam 置信度 0.874→0.664、准确率 98.65%→96.86% |
| 8.1 污染试点 | WikiText-2 节选上做测试行字面污染（10%/25%/50%/100%）与 8-gram 重合检测 | NLL 7.285→7.188→7.027→6.826→6.462；10% 污染降 0.098（占满污染降幅 11.8%）；8-gram 阈值 0.5 检出 75/75 注入行、0 误报（precision=recall=1.0） |
| 锚点台账 | `tools/build_anchor_levels.py` 合并 B37+B41+B42+B43+B44+B45+B46 七个探针源 | **79 行/78 个唯一锚点已进 Lab**（77 行 CPU 机制 + 2 行解析）+ **55 条文献锚点**（0 CPU 候选、35 领域数据、15 硬件/集群、5 综述/立场）；`triage_rows=55`、`triage_unique_anchors=55` |
| 剩余分诊 | `frontier/anchor_triage.yaml` 保留 111 个原始 bibkey 记录；B46 对 3 条加 `resolved_in: B46` 与 `pilot_json` 审计字段 | `frontier/ANCHOR_TRIAGE.md` 只列剩余 55 行；`ANCHOR_PRIORITY.md` 仍为 0 行/0 章，表内注明 55 条文献锚点构成 |
| 代码/测试 | 新增 `labs/frontier/b46_domain_data_pilots.py`、`outputs/vApp/b46_domain_data_pilots.json`、`tests/test_b46_domain_data_pilots.py`；同步 B40–B45 计数断言 | **3 锚点、9/9 断言、约 13–14 秒、seed=46**；除 `runtime_sec` 外 fresh-vs-fresh 一致；全量 `pytest` **332 passed** |
| 文档 | 新增 `data/open/README.md` 与三份 UCI 数据 README；更新 `README.md`、`docs/OUTPUT_SCHEMA.md`（新增第 17 节） | JSON 110 个、SVG 76 个、测试文件 46 个、收集 332 项；读数门禁保持 101 条/67 章、18 旧值通过 |

**未改动**：全部 67 章正文与字数、68 个章 Lab 的算法代码与冻结读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`frontier/readings_manifest.yaml`、附录 I 20 道跨章题、全 68 章 Lab 复跑审计结果。B46 探针输出只写 `outputs/vApp/b46_domain_data_pilots.json`，不改任何既有 JSON。

## 2. 公开数据集、来源、许可与数据卡

| 数据集 | 本仓库文件 | 规模/标签 | 来源与 DOI | 许可 | SHA-256（前 16 位） |
|---|---|---|---|---|---|
| UCI Adult | `data/open/uci_adult/adult-all.csv` + `adult.names` | 48,842 行 × 15 列；`<=50K` 37,155 / `>50K` 11,687（23.93%） | UCI Adult（Becker & Kohavi, 1996）；DOI `10.24432/C5XW20`；镜像 `jbrownlee/Datasets/adult-all.csv` | CC BY 4.0 | `21e0ea2f925a0033…` / `c248284c0b5de30c…` |
| UCI Bank Marketing | `data/open/uci_bank_marketing/bank-additional-full.csv` + `bank-additional-names.txt` | 41,188 行 × 21 列（`;` 分隔）；`no` 36,548 / `yes` 4,640（11.27%） | UCI Bank Marketing（Moro et al., 2014）；DOI `10.24432/C5K306`；官方 zip 解压 | CC BY 4.0 | `74adfc578bf77a7f…` / `10045462a4c026f8…` |
| UCI SMS Spam Collection | `data/open/uci_sms_spam/SMSSpamCollection` + `readme.txt` | 5,574 行（ham 4,827 / spam 747，13.40%），`label<TAB>text` | UCI SMS Spam Collection（Almeida & Hidalgo, 2011）；DOI `10.24432/C5CC84`；官方 zip 解压 | CC BY 4.0 | `7d039a24a6083ed9…` / `8753cd2d3cab68f8…` |
| WikiText-2 raw 节选 | `data/open/wikitext2/train_first8000_raw.txt` | parquet 前 8,000 行拼接为 5,223 非空行、2,354,946 字符；其中 ≥40 字符行 3,777 | `Salesforce/wikitext`，`wikitext-2-raw-v1` train；见原 README | CC BY-SA 3.0 | `4d71c04cf575d8d8…` |

- 全部 7 个数据文件的完整 SHA-256 与字节数同时写入 `outputs/vApp/b46_domain_data_pilots.json` 的 `datasets` 字段，并由 `tests/test_b46_domain_data_pilots.py` 逐项断言。
- **Adult 来源的核验边界**：UCI 官方直连下载过慢，`adult-all.csv` 使用 GitHub 镜像（合并 `adult.data` 32,561 行与 `adult.test` 16,281 行为无表头 CSV，共 48,842 行）；本仓库**未与官方原始文件逐字节比对**，只核对行数、列数与标签分布均与 UCI 公开记录一致；该限制已写进 `data/open/uci_adult/README.md`。
- **Bank/SMS**：从 UCI 原始 zip 解压，保留官方说明文件（Bank 的 `bank-additional-names.txt`、SMS 的 `readme.txt`）；未改动行内容；未做 PII/毒性/版权逐条人工审核。
- **不能声称**：Adult/Bank 是人口普查/银行电话营销表格数据，**不是欺诈交易数据**；SMS 是真实用户短信，仅离线教学，不对外展示原始文本、不用于生产过滤；WikiText-2 节选仅为离线 CPU 教学，**不做全量 PII/法务审核**。

## 3. 三条公开数据试点

文件：`labs/frontier/b46_domain_data_pilots.py`；运行：`python -m labs.frontier.b46_domain_data_pilots`；输出：`outputs/vApp/b46_domain_data_pilots.json`（`lab=b46_domain_data_pilots`，`seed=46`，`n_anchors=3`，`assertions_passed=9/9`，`runtime_sec≈13.4–13.9`）。

### 3.1 9.1 `kothandaraman2026paar`（UCI Adult + Bank Marketing）

| 步骤 | 设置 |
|---|---|
| 切分/预处理 | 70/30 分层切分（seed=46）；数值特征 StandardScaler，类别特征 OneHotEncoder(handle_unknown=ignore)，`LogisticRegression(alpha=1.0, max_iter=500)` |
| 先验偏移测试批 | 保留全部阴性，下采样阳性：Adult → 0.05，Bank → 0.03（实际 0.0500 / 0.0300） |
| EM 先验校正 | 只用无标签测试批的预测概率与源先验估计 π̂，再做先验校正；AUC 必须不变 |
| 自适应重训流 | 4 个批次（2 自然 + 2 偏移）；每批抽 1,500 条已到标签审计样本估计 prevalence，`|π̂−π_train|>0.05` 才用加权 LogisticRegression 重训；对照 always-retrain 4 批更新 |

| 指标 | Adult | Bank Marketing |
|---|---:|---:|
| 训练/测试行数（源先验） | 34,189 / 14,653（0.2393） | 28,831 / 12,357（0.1127） |
| 偏移批行数（实际 prevalence） | 11,734（0.0500） | 11,304（0.0300） |
| naive 平均预测 / ECE | 0.1575 / **0.1074** | 0.0801 / **0.0501** |
| EM 估计 prevalence / 校正后 ECE | 0.0576 / **0.0075** | 0.0396 / **0.0113** |
| naive → 校正 Brier | 0.0637 → 0.0356 | 0.0348 → 0.0271 |
| AUC（校正前后） | 0.90804 → 0.90804 | 0.92901 → 0.92901 |
| 流：PAAR-lite 触发次数 / always 更新次数 | **2 / 4** | **2 / 4** |
| 流：naive / PAAR-lite / always 平均 ECE | 0.0593 / **0.0076** / 0.0074 | 0.0378 / **0.0162** / 0.0159 |
| 偏移批 ECE（PAAR-lite / always） | 0.0039 / 0.0039 | 0.0070 / 0.0070 |

- 断言（3/3）：① 两个数据集上 prior shift 都使 naive ECE>0.04 且平均预测高估实际 prevalence>0.04；② EM 校正后 ECE≤0.015、不到 naive 一半、AUC 差<1e-12；③ 4 批流只在 2 个偏移批触发重训、平均 ECE≤0.02 且与 always-retrain 差≤0.01。
- **读法**：在真实表格数据上，先验偏移会让“未校准分数”系统性偏高；EM 校正与触发式加权重训都能把 ECE 压回 0.01 量级，且 AUC 不变；触发式只更新 2 次而非 4 次。
- **不能声称**：这是 Adult/Bank 的表格逻辑回归机制切面，**不是 PAAR 论文的 BAF/FDH 合成欺诈数据、延迟监督月度重放或 AP 指标**；不构成生产欺诈检测结论；单 seed、未调参；`fitted_cache` 对相同审计 prevalence 复用拟合结果（等价缓存，不改变输入/输出）。

### 3.2 8.6 `sajith2026dfmu`（UCI SMS Spam Collection）

| 步骤 | 设置 |
|---|---|
| 切分/模型 | 80/20 分层切分（seed=46，4,459 / 1,115 行）；TF-IDF `max_features=5000, ngram_range=(1,2), min_df=2, sublinear_tf=True`；`LogisticRegression(alpha=0.05, max_iter=2000)` |
| 遗忘集 | 从训练 spam 中随机抽 100 条；保留集 4,359 条（其余 860 条 spam + 3,499 条 ham） |
| 对照模型 | 原模型；精确重训（仅保留集）；data-frugal 重训（25% 保留集=1,090 条，5 次随机子集，不用遗忘集、不热启动）；仅遗忘集梯度上升（lr=1.0、20 步，不动保留集） |

| 模型 | 测试准确率 | 遗忘集 spam 置信度 | 对照 spam 置信度 | 成员 gap（遗忘−对照） |
|---|---:|---:|---:|---:|
| 原模型 | 0.9865 | 0.9429 | 0.8740 | **0.0689** |
| 精确重训（100% 保留集） | 0.9857 | 0.8535 | 0.8566 | **−0.0031** |
| data-frugal（25% 保留集，5 次均值） | **0.9648**（sd 0.0064，min 0.9543，max 0.9713） | 0.6628 | — | **0.0013**（sd 0.0128，max 0.0187） |
| 仅遗忘集梯度上升（负面对照） | 0.9686 | 0.7298 | 0.6644 | **0.0655** |

- 断言（3/3）：① 精确重训移除成员 gap（>0.05→<0.02）且准确率不降超过 1pp；② 25% 数据 5 次重训平均准确率在精确重训 2.5pp 内、平均 gap<0.01、最大 gap<0.025、遗忘置信度比原模型降>0.15；③ 仅遗忘集梯度上升后 gap 仍>原 gap 一半、对照 spam 置信度降>0.15、准确率降≥1pp。
- **读法**：精确重训把成员信号降到统计噪声；只用 25% 保留集重训也能以约 2.1pp 准确率换取接近精确重训的 gap，说明 data-frugal 重训有实用空间；但只对遗忘集做梯度上升会同时压低对照 spam 置信度（0.874→0.664），gap 反而保持 0.0655，不是选择性遗忘。
- **不能声称**：这是线性 TF-IDF 分类器上的重训/反演机制切面，**不是 DFMU 的模块重要性/参数编辑算法**，也不是神经网络模型；不评估真实部署隐私风险或认证式遗忘保证；只有 5 次 data-frugal 子集重复，数据切分单 seed。

### 3.3 8.1 `schaeffer2026contamination`（WikiText-2 raw 节选）

| 步骤 | 设置 |
|---|---|
| 语料 | 从 `data/open/wikitext2/train_first8000_raw.txt` 取非空且 ≥40 字符的行 3,777 条；前 80%（3,021）训练，后 20%（756）测试；测试共 86,393 tokens |
| 生成式代理 | 词级插值 bigram（λ=0.7, α=0.1）的测试 NLL |
| 字面污染 | 在训练行后追加测试行前缀 10%/25%/50%/100%（75/189/378/756 行） |
| 检测器 | 8-gram 重合率阈值 0.5；参考集为训练行 8-gram 集合；10% 污染时统计注入 75 行与其余 681 行的检出 |

| 污染比例 | 追加测试行数 | 测试 NLL | 相对 clean 降幅 |
|---|---:|---:|---:|
| 0% | 0 | 7.2853 | — |
| 10% | 75 | 7.1878 | **0.0975**（占满污染降幅 11.8%） |
| 25% | 189 | 7.0271 | 0.2582 |
| 50% | 378 | 6.8264 | 0.4589 |
| 100% | 756 | 6.4617 | **0.8236** |

- 断言（3/3）：① NLL 随污染比例严格单调下降，满污染降幅>0.5；② 10% 污染已使 NLL 降>0.05 且小于满污染降幅；③ 8-gram 检测 precision/recall≥0.99 且 clean 最大重合率<0.5。
- 检测细节：clean 测试行相对训练行最大 8-gram 重合率 0.1429、无一行超 0.5；加 10% 污染后 75 条注入行全部命中、其余 0 条误报（TP=75、FP=0、FN=0，precision=recall=1.0）。
- **读法**：评测集被字面复制进训练会直接压低生成式 NLL，且少量（10%）污染已产生可测的虚高；8-gram 重合可抓住字面复制，但抓不住改写/语义污染。
- **不能声称**：这不是 LLM 的 log-likelihood 评测，而是词级插值 bigram 代理；污染是字面行复制，不是真实 benchmark 污染率估计；不能外推到改写、翻译、语义等价污染或真实训练数据审计；单语料节选。

## 4. 锚点台账与剩余分诊

产物：`outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`、`outputs/vApp/anchor_priority.json`、`frontier/ANCHOR_PRIORITY.md`。

| 等级 | B43 | B44 | B45 | B46 | 说明 |
|---|---:|---:|---:|---:|---|
| `cpu_mechanism_probe` | 45 | 59 | 74 | **77 行** | 已进 CPU Lab 的机制探针（B37 14 + B41 8 + B42 12 + B43 12 + B44 14 + B45 15 + B46 3） |
| `analytic_probe_no_hardware` | 2 | 2 | 2 | **2 行** | 3.6 的解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 87 | 73 | 58 | **55 行** | 仍有分诊类别与下一步的文献锚点 |
| 合计 | 134 | 134 | 134 | **134 行** | 唯一已进 Lab 锚点：B43 46 → B44 60 → B45 75 → **B46 78**；B46 行数 79（`velasco2026ttcgame` 跨 4.5/9.5 复用两行） |

剩余 55 行（55 个唯一 bibkey）的分诊统计：

| 类别 | B43 剩余 | B44 剩余 | B45 剩余 | B46 剩余 | 说明 |
|---|---:|---:|---:|---:|---|
| `cpu_probe_candidate` | 29 行 / 29 唯一 | 15 行 / 15 唯一 | 0 行 / 0 唯一 | **0 行 / 0 唯一** | B45 清零 |
| `needs_domain_data` | 38 | 38 | 38 | **35** | B46 把 9.1 PAAR、8.6 DFMU、8.1 污染移入 Lab |
| `needs_hardware_or_cluster` | 15 | 15 | 15 | **15** | 按用户 B39 口径不计入指标，不包装成硬件实测 |
| `survey_or_position` | 5 | 5 | 5 | **5** | 综述/立场/报告，保留为论文地图观察项 |
| 合计 | 87 行 / 87 唯一 | 73 行 / 73 唯一 | 58 行 / 58 唯一 | **55 行 / 55 唯一** | — |

- `frontier/anchor_triage.yaml` 保留 B41 原始 111 个唯一 bibkey 的 `category`，给 B46 三条加 `resolved_in: B46` 与 `pilot_json` 审计字段；builder 生成 `ANCHOR_TRIAGE.md` 时只列仍未进 Lab 的 55 行。
- `ANCHOR_PRIORITY.md` 仍为剩余 0 行 / 0 章 CPU 候选，P0/P1/P2 全 0；表内注明剩余 55 条文献锚点为 35 领域数据 + 15 硬件/集群 + 5 综述/立场。
- **边界**：B46 只是把 3/38 条领域数据锚点用公开真实小数据集做了机制试点，不等于 35 条剩余领域锚点已验证；分诊/优先级仍是作者单人机械归类，无第二人复核；不把“公开数据试点”写成“论文全量复现”。

## 5. 复现、测试与门禁

| 检查 | 命令 | 结果 |
|---|---|---|
| B46 探针 | `python -m labs.frontier.b46_domain_data_pilots` | 3 锚点、9/9 断言、约 13.4–13.9 秒、seed=46；除 `runtime_sec` 外 fresh-vs-fresh 一致 |
| 锚点台账 | `python tools/build_anchor_levels.py` | 134 条锚点：79 行/78 唯一已进 Lab（77 CPU 机制 + 2 解析）+ 55 文献锚点；triage 0/35/15/5；`triage_rows=55`、`triage_unique_anchors=55` |
| 剩余优先级 | `python tools/build_anchor_priority.py` | 剩余 0 行 / 0 章，P0/P1/P2 全 0 |
| 正文读数门禁 | `python tools/audit_readings.py` | 101/101、旧值 18/18、`all_ok=true`（B46 未改正文与 manifest，仍为 `revision: B45`） |
| 结构门禁 | `tools/lint_chapters.py`、`tools/lint_specs.py`、`tools/lint_frontier.py --scope all` | 6/6、13/13、1550/1550；`audit_depth.py` 全 OK、below-target 为空 |
| 全量测试 | `python -m pytest -q` | **332 passed**（B46 新增 5 项；B40–B45 计数断言全部同步到当前台账） |

- 新增 `tests/test_b46_domain_data_pilots.py` 5 项：① 3 锚点/9 断言/边界与专属指标；② 新代码 fresh-vs-fresh 除 runtime 外一致；③ 7 个数据文件 SHA-256 与数据卡关键词、行数核对；④ 台账 79/78、55 条剩余、B46 锚点 `probe_json` 与分诊排除；⑤ 优先级/读数不变。
- 复跑只证明**同一云主机、同一执行者、当前工作树、同一 Python/sklearn 版本**下稳定；不证明跨机器/跨版本绝对一致；不替代独立同行评审。

## 6. 边界与不能声称

1. **不是论文全量复现**：PAAR 原论文不是 Adult/Bank、不是逻辑回归；DFMU 不是 TF-IDF 线性分类器、本试点不含模块重要性/参数编辑；Schaeffer 等讨论的是 LLM 生成式评测污染，本试点只做 bigram 代理与字面复制。
2. **不是欺诈/生产结论**：Adult（人口普查）与 Bank（电话营销）不是欺诈交易数据；SMS 不做生产过滤；9.1 不声称线上重训系统或 LLM 推理服务证据。
3. **数据限制**：Adult 使用 GitHub 镜像、未与官方逐字节比对（只核对行数/标签分布）；Bank/SMS 未做重复行/PII/缺失人工审计；WikiText-2 节选仅有 B41 的 200 段启发式抽检，未做全量人工/法务审核。
4. **统计限制**：单 seed、单数据切分（仅 DFMU 的 25% 保留集子集做 5 次重复）；未调参、未做多 seed 置信区间；PAAR 的 δ、1,500 条审计样本、4 批流均为手工设定；NLL 记录到 6 位小数。
5. **不声称 9.9**：十专家模拟均分 9.54/10，**未达 9.9**，不得对外写成 9.9 或“已通过真实同行评审”。

## 7. 十专家模拟复评

详见同目录 `大模型教科书_十专家审核意见_B46.md`。

| 专家视角 | B45 | B46 |
|---|---:|---:|
| 课程设计与教材结构 | 9.50 | 9.52 |
| LLM 预训练与优化 | 9.30 | 9.32 |
| 数据工程 | 9.26 | 9.50 |
| 推理与解码 | 9.28 | 9.28 |
| 系统与架构 | 9.50 | 9.50 |
| 评测与可复现 | 9.83 | 9.85 |
| 教材编辑 | 9.65 | 9.65 |
| 学术前沿与证据 | 9.79 | 9.84 |
| 习题与认知负荷 | 9.20 | 9.20 |
| 形式与一致性 | 9.68 | 9.74 |
| **均分** | **9.50** | **9.54** |

**结论：B46 十专家模拟均分 9.54/10（B45 为 9.50，提升约 0.04），未达 9.9。** 本轮最实的进步是 3 条原 `needs_domain_data` 锚点首次以公开真实数据进入 Lab（9.1、8.6、8.1）并配齐数据卡/许可/SHA、9/9 断言与约 13–14 秒复跑，台账升至 79 行/78 唯一；最大差距是 3/38 覆盖率、Adult 镜像未逐字节对官方、仍无论文全量复现、55 条文献锚点未进 Lab，以及 B45 专家提出的 3.5≤9,000 / 4.7≥8,000 字数红线仍未落地。

## 8. 下一轮建议（B47 候选）

1. **先分诊再试点**：把剩余 35 条 `needs_domain_data` 分成“公开小集可试点 / 需开源预训练模型 / 需私有或大规模数据”三档，写入台账或单独表；B47 最多再选 1–2 条（如 `qi2026calibrating` 可评估复用仓库已有 UCI Wine Quality；`wang2026textdoc` 需先核实 HC3 许可/体量）。
2. **补数据审计**：给 Bank/SMS 补重复率、缺失值、标签分布最小审计；条件允许时补 Adult 镜像与官方文件的字段级比对。
3. **落字数红线**：把 3.5≤9,000、4.7≥8,000 写进 lint 或测试，避免只停留在专家意见。
4. **继续如实评审**：B47 完成后继续十专家模拟复评，未达 9.9 不宣称达标。

## 9. 交付物清单

- `大模型教科书_B46_公开数据试点交付包.zip`（含仓库全部文件、数据文件与数据卡、B46 报告与专家意见、SHA-256 清单；排除 `__pycache__`/`.pytest_cache`/`.git`/`.pyc`/`.DS_Store`）
- `大模型教科书_B46_公开数据试点报告.md`（本文件；仓库副本 `B46_REVISION_REPORT.md`）
- `大模型教科书_十专家审核意见_B46.md`
- `B46_DELIVERY_SHA256.txt`（zip 与报告/专家意见的 SHA-256）

> 注：交付包生成后再把实际 SHA-256 与 URL 填入 `B46_DELIVERY_SHA256.txt` 与最终回复；本报告正文中的运行时/计数以 2026-12-25 当前工作树为准。
