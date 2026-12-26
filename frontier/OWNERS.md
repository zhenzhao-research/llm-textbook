# 前沿覆盖职责表（frontier/OWNERS.md）

> B0 阶段由主笔执行检索、登记与 lint；作者团队组建后按角色接替，不改变本文件的责任结构。

| 角色 | 责任 | B0 登记 |
|---|---|---|
| 前沿主编（1 人） | 维护 §7 SOP、`lint_frontier.py`、模板；裁决豁免与争议；组织季度刷新 | 主笔（B0 代执行）；作者团队指定后接替 |
| 卷 0 责任人 | 本卷锚点质量、`coverage.yaml`、`FRONTIER.md`、复核作者提交 | 主笔（B0 代执行） |
| 卷 1 责任人 | 同上 | 主笔（B0 代执行） |
| 卷 2 责任人 | 同上 | 主笔（B1.2–B1.4 代执行） |
| 卷 3 责任人 | 同上 | 主笔（B1.4 代执行） |
| 卷 4 责任人 | 同上 | 主笔（B0 代执行） |
| 卷 5 责任人 | 同上 | 主笔（B0 代执行） |
| 卷 6 责任人 | 同上 | B1 起登记 |
| 卷 7 责任人 | 同上 | B1 起登记 |
| 卷 8 责任人 | 同上 | 主笔（B0 代执行） |
| 卷 9 责任人 | 同上 | B1 起登记 |

## 2026-12-25 B0 复核记录

- 检索与核验：主笔；以 arXiv abs 页面、ACL Anthology、AWS 官方博客与 Stanford HAI 报告页为来源。
- 豁免：0.1 按 §7.2 由前沿主编角色（B0 由主笔执行）签字，有效期至 `2027-06-30`。
- 下一轮：B1 批次按 §7.4 检索 SOP 补齐其余 62 章；B25 终审按版次冻结日 F 统一刷新。

## 2026-12-25 B1.1 复核记录（卷 1 六章）

- 新增章节：1.1（A/STABLE）、1.2（B/STABLE）、1.4（A/STABLE）、1.5（B/STABLE）、1.6（B/FAST）、1.7（B/FAST）；连同 B0 的 1.3（A/STABLE），卷 1 七章全部登记，覆盖从 5/67 增至 11/67。
- 检索与核验：卷 1 责任人（B1.1 由主笔执行）；以 arXiv abs 页面逐条核对标题、作者、提交日期、学科与摘要，EACL/NeurIPS/KDD Explorations 信息按 arXiv 元数据与摘要登记。
- 锚点：新增 12 条（1.1 2、1.2 2、1.4 2、1.5 2、1.6 2、1.7 2），全部为 A/B 级；每章 extension≤2、debate≤1；1.3 仍用 B0 既有 2 条，不重复计。
- 豁免：本卷无豁免章；0.1 豁免仍归卷 0，维持 B0 记录与 `2027-06-30` 复核期。
- 下一轮：B1.2 按批次继续补卷 2 等章节；卷 1 的 FAST 章（1.6/1.7）须在 `2027-03-25` 前复核，其余最迟 `2027-06-23`。

## 2026-12-25 B1.2 复核记录（卷 2 2.1–2.3）

- 新增章节：2.1（B/STABLE）、2.2（B/STABLE）、2.3（B/STABLE）；连同 B0 与 B1.1 既有登记，全库 coverage 从 11/67 增至 14/67。
- 检索与核验：卷 2 责任人（B1.2 由主笔执行）；以 arXiv API/abs 逐条核对标题、作者、提交/更新日期、主学科与摘要；`vanoort2026gptnl` 的 LREC 2026 接收信息按 arXiv 元数据登记为 A 级会议，其余 5 条为 B 级预印本。
- 锚点：新增 6 条（2.1 为 `ryan2026generative`、`vanoort2026gptnl`；2.2 为 `spiesberger2026softcontam`、`wang2026subdoc`；2.3 为 `wen2026dataschedules`、`xu2026datastrategies`），全库 28 条；每章 extension≤2、debate≤1；全部在 18m 窗口且在 12m 窗口内（核对日 2026-12-25）。
- 文献口径：2.2 规划稿必读“Shin 等（2020）”按 arXiv 原文更正为 Lee 等（2022），记入 `docs/V2.3.1_ERRATA.md` E12；`v02_FRONTIER.md` 观察项记录未独立复现的预印本数字。
- 豁免：2.1–2.3 均为 required，无豁免章。
- 下一轮：2.1–2.3 为 STABLE，最迟 2027-06-23 复核；后续批次可继续 2.4–2.6；FAST 章（1.6/1.7）仍按 2027-03-25 优先。

## 2026-12-25 B1.3 复核记录（卷 2 2.4–2.6）

- 新增章节：2.4（B/STABLE）、2.5（B/STABLE）、2.6（B/STABLE）；连同 B1.2 的 2.1–2.3，卷 2 前六章全部登记，全库 coverage 从 14/67 增至 17/67。
- 检索与核验：卷 2 责任人（B1.3 由主笔执行）；以 arXiv API/abs 逐条核对 6 条锚点的标题、完整作者列表、提交/更新日期、主学科、摘要与 arXiv comment；`vonarx2026memfim` 的 MemFM @ ICML 2026 接收、`li2026weightnorm` 的 AAAI 扩展版本均按 arXiv comment 登记为 B 级预印本，不升级 A 级。
- 锚点：新增 6 条（2.4 为 `vonarx2026memfim`、`teoh2026mtp`；2.5 为 `naganuma2026schedules`、`li2026weightnorm`；2.6 为 `wang2026vescalefsdp`、`fan2026gtp`），全库 34 条；每章 extension≤2、debate=0，全部在 18m 窗口且在 12m 窗口内（核对日 2026-12-25）。
- 文献与接口口径：2.4 FIM 原文更正为 Bavarian 等（2022，arXiv:2207.14255）并修正 PSM/SPM 后缀可见性，记 E15；2.5 WSD 代表文献更正为 Hu 等（2024，arXiv:2404.06395 MiniCPM），记 E16；2.6 计算器字段/平均层 all-gather 近似/DP 流量不乘 micro-batch 的口径与 CPU Gloo 演示边界记 E17；`v02_FRONTIER.md` 观察项逐条记录 6 条预印本的未独立复现数字/局限。
- 豁免：2.4–2.6 均为 required，无豁免章；0.1 豁免仍归卷 0，维持 `2027-06-30` 复核期。
- 下一轮：2.4–2.6 为 STABLE，最迟 2027-06-23 复核；FAST 章（1.6/1.7）仍按 2027-03-25 优先。后续可按批次推进卷 2 其余章或卷 3。

## 2026-12-25 B1.4 复核记录（卷 2 2.7–2.8、卷 3 3.1）

- 新增章节：2.7（B/FAST）、2.8（B/STABLE）、3.1（B/FAST）；连同既有 B0–B1.3 登记，全库 coverage 从 17/67 增至 20/67，其中卷 2 八章全部登记，卷 3 首章登记。
- 检索与核验：2.7/2.8 由卷 2 责任人、3.1 由卷 3 责任人执行（B1.4 均由主笔代执行）；以 arXiv API/abs 逐条核对 6 条锚点的标题、完整作者列表、提交/更新日期、主学科与摘要；6 条均为 B 级预印本，不升级 A 级。
- 锚点：新增 6 条（2.7 为 `qin2026cdscaling`、`roberts2026tt2`；2.8 为 `lin2026needle`、`chen2026iclhallucination`；3.1 为 `li2026slicingmoe`、`jin2026silentdeath`），全库 40 条；2.7/2.8 各 extension=1、debate=1，3.1 为 extension=2、debate=0，全部在 18m 窗口且在 12m 窗口内（核对日 2026-12-25）。
- 数据与口径：2.7 使用 Hoffmann 等（2022）Figure 4 散点经 Epoch AI replication（arXiv:2404.10102）数字化的 244 点公开数据，主拟合固定 L∞=1.69 并披露剔除 36 个极端点、以 208 点拟合，全 244 点拟合作敏感性对照；2.8 采用 64 字符训练、64–512 字符评测评的字符级 passkey 复制探针；3.1 Lab 为合成隐状态与两层 MoE 栈的教学构造。相关口径、边界与未复现数字记入 `docs/V2.3.1_ERRATA.md` E18–E20 与两卷 `FRONTIER.md` 观察项。
- 豁免：2.7、2.8、3.1 均为 required，无豁免章；0.1 豁免仍归卷 0，维持 `2027-06-30` 复核期。
- 下一轮：3.1 与 2.7 为 FAST，最迟 2027-03-25 复核；2.8 为 STABLE，最迟 2027-06-23 复核；FAST 章（1.6/1.7）仍按 2027-03-25 优先。后续批次按规划继续推进卷 3 其余章。


## 2026-12-25 B1.5 复核记录（卷 3 3.2–3.4）

- 新增章节：3.2（B/STABLE）、3.3（B/FAST）、3.4（B/STABLE）；连同 B1.4 的 3.1，卷 3 前四章登记，全库 coverage 从 20/67 增至 23/67。
- 检索与核验：卷 3 责任人（B1.5 由主笔执行）；以 arXiv API/abs 逐条核对 6 条锚点的标题、完整作者列表、提交/更新日期、主学科与摘要；6 条均为 B 级（`zou2026kvbuffer` 为 NeurIPS 2026 会议论文，其余为预印本），不升级 A 级。
- 锚点：新增 6 条（3.2 为 `wang2026mlafication`、`lin2026hybridrecast`；3.3 为 `zou2026kvbuffer`、`dong2026sffs`；3.4 为 `mohamed2026prokv`、`zhao2026calibrationforward`），全库 46 条；3.2/3.3/3.4 各 extension=1、debate=1，全部在 18m 窗口且在 12m 窗口内（核对日 2026-12-25）。
- 数据与口径：3.2 Lab 为未训练 MHA/GQA/MLA 数值对照（MLA 仅缓存 latent c）；3.3 为 fp32 分块数值模拟 + 虚拟 HBM `count_io`，tile=16 headline；3.4 Lab 修正 `calibration_definition.random` 为 `[256,256]` 且顶层 `gptq_weight_mse`/`naive_weight_mse` 对齐 structured calibration；相关口径/边界/未复现数字记入 `docs/V2.3.1_ERRATA.md` E21–E24 与 `v03_FRONTIER.md` 观察项。
- 豁免：3.2–3.4 均为 required，无豁免章；0.1 豁免仍归卷 0，维持 `2027-06-30` 复核期。
- 下一轮：3.3 为 FAST，最迟 2027-03-25 复核；3.2/3.4 为 STABLE，最迟 2027-06-23 复核；3.1 同为 FAST（2027-03-25）。

## 2026-12-25 B1.6 复核记录（卷 3 3.5–3.6 与卷 3 项目）

- 新增章节：3.5（B/STABLE）、3.6（B/STABLE）；卷 3 六章全部登记，全库 coverage 从 23/67 增至 25/67；卷 3 卷末项目（7B 级方案设计）交付。
- 检索与核验：卷 3 责任人（B1.6 由主笔执行）；以 arXiv API/abs 逐条核对 4 条锚点的标题、完整作者列表、提交/更新日期、主学科与摘要；4 条均为 B 级预印本。
- 锚点：新增 4 条（3.5 为 `nema2026compression`、`mishra2026pruningfragility`；3.6 为 `lv2026rooflinecomm`、`singhania2026parallelism`），全库 50 条；3.5/3.6 各 extension=1、debate=1，全部在 18m 窗口且在 12m 窗口内（核对日 2026-12-25）。
- 项目与口径：卷 3 项目 `projects/v03_7b_design` 取 7.11B 稠密模型（L=32,d=4096,h=32,d_ff=12288,V=32000,tied），参考 A100-80GB 级假设参数（312 TFLOP/s、2039 GB/s、80GB），输出训练预算/显存/ GQA/MLA/MHA KV 与 roofline 方案；报告 ≤2 页，代码复用 `llmbook`，9/9 断言通过，自检 95/100（同一执行者，非独立第三方）。3.6 CPU 标定/闭式与项目假设边界记入 `docs/V2.3.1_ERRATA.md` E25–E27 与 `v03_FRONTIER.md` 观察项。
- 豁免：3.5/3.6 均为 required，无豁免章；0.1 豁免仍归卷 0，维持 `2027-06-30` 复核期。
- 下一轮：3.5/3.6 为 STABLE，最迟 2027-06-23 复核；FAST 章（1.6/1.7/2.7/3.1/3.3）仍按 2027-03-25 优先。

<!-- FINAL_B25 -->
## 2026-12-25 B25 终审记录（卷 9、附录 A–H 与全库收口）

- 新增章节：卷 9 六章（9.1–9.6）全部登记并完成正文/模块/Lab/LLM 沙箱与科研复现模板；全库 coverage 67/67（其中 B 类 61 章、A 类 4 章、C 类 2 章按规则豁免/记档），前沿锚点 134 条、文献库 134 条。
- 检索与核验：卷 9 责任人（B25 由主笔执行）；12 条锚点（9.1–9.6 各 2 条）均经 arXiv abs/API 核对标题、作者、日期、学科与摘要；全部为 B 级，落在 18m 窗口且每章至少 1 条在 12m 窗口内；状态只取 共识/争议/可能被推翻。
- 锚点：9.1 `cortes2026deferral`/`kothandaraman2026paar`；9.2 `shportko2026paraphrase`/`koike2025detectormia`；9.3 `barakat2026passk`/`zhao2026cgmia`；9.4 `xu2025patternaware`/`hsiang2026leandojov2`；9.5 `velasco2026ttcgames`/`chen2026worldmodelroadmap`；9.6 `xu2026scalingrepro`/`coakley2026openairepro`。
- 附录与项目：A–G（符号/术语/指标/轨迹 schema、论文去重索引、先修自测、402 题答案索引、排错清单、模板、批次排期）+ H.1/H.2；卷 9 项目 `projects/v09_ops_audit` rubric 5/5、score 1.0；补齐卷 1/2/4/5 项目后 10 个卷末项目齐全。
- 豁免：0.1 A 类 exempt 维持 `2027-06-30` 复核期；5.1 等 FAST/S 章按 coverage 规则记档；无未处理 lint 失败。
- 下一轮：10 卷快照最迟 2027-03-31（FAST 章 2027-03-25 优先）复核；标定日若进入终审（F），重算 18m/12m 窗口并刷新所有 `vNN_FRONTIER.md` 的版次冻结日。
