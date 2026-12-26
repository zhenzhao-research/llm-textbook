# B41 锚点分诊与正文一致性报告（+8 CPU 锚点探针 + 112 条文献锚点逐条分诊 + 正文数字门禁 + WikiText 抽检）

> 日期：2026-12-25｜范围：前沿锚点扩样与全量分诊、正文关键数字自动一致性门禁、WikiText-2 固定 200 段启发式抽检、台账/README/测试同步｜前置：B27–B40｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B41 口径与改动总览

B41 接续 B40 十专家意见中排在最前面的三项工程债：**文献锚点没有逐条分诊、正文数字与冻结 JSON 的一致性靠人工、公开数据没有抽检记录**。本轮不改章节正文数字、不重跑 68 章 Lab（B40 的 `repro_b40_fast/slow.json` 仍为全量复跑结果），只做可复核的增量证据与门禁。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 前沿锚点扩样 | 新增 `labs/frontier/b41_anchor_probes.py`，从 `cpu_probe_candidate` 中选 8 条，各做 1 个 CPU 最小机制探针 | 8 条锚点、**24/24 断言通过**、seed=41、总耗时 0.4574 秒；fresh-vs-fresh 除 `runtime_sec` 外完全一致（测试覆盖） |
| 全量锚点分诊 | 新增 `frontier/anchor_triage.yaml` 与 `frontier/ANCHOR_TRIAGE.md`，覆盖全部剩余 111 个唯一 bibkey（按章行计 112 行，`velasco2026ttcgame` 在 4.5/9.5 复用） | `cpu_probe_candidate` 53 个唯一 / 54 行；`needs_domain_data` 38；`needs_hardware_or_cluster` 15；`survey_or_position` 5 |
| 锚点台账 v2 | `tools/build_anchor_levels.py` 升到 `llmbook.anchor_verification_levels.v2`，合并 B37 与 B41 两个探针源，并强制要求每条文献锚点在 `anchor_triage.yaml` 中有分类 | 134 条锚点、66 章有锚点；**22 条已进 Lab（20 CPU 机制 + 2 解析探针）**，112 条文献锚点全部带分诊标签；缺分诊会 `SystemExit` |
| 正文数字门禁 | 新增 `frontier/readings_manifest.yaml` 与 `tools/audit_readings.py`，自动从冻结 JSON 复算读数并核对正文，另设 18 条旧值黑名单 | **31/31 条当前读数通过、18/18 条旧值已消失**；覆盖 2.5、2.6、3.4、3.5、4.1、4.4、4.7、7.4、8.4、8.6 十个章节 |
| 开放数据抽检 | 新增 `tools/audit_wikitext_sample.py`，按原文行序固定取长度≥120 字符的前 200 行做启发式正则/词干计数 | 200 段、149,290 字符、五类命中均为 0（email/URL/IPv4/电话样式/英文脏词词干）；明确不是人工审读、不证明无 PII 或版权合规 |
| 测试/文档 | 新增 `tests/test_b41_anchor_triage_readings.py` 6 项；更新 `test_b40_repro_navigation.py` 的锚点断言；README 的 B40 口径移入历史并改写为 B41 | `pytest` **307 passed**；JSON 102 个、SVG 76 个、测试文件 41 个；README 标注 `repro_b39.json` 为 B39 历史报告 |

**未改动**：66 个既有章 Lab 与 H.1/H.2 的冻结输出、全部 67 章正文与字数、`papers/bibliography.bib`、`frontier/anchors.yaml` 的文献条目。B41 探针输出只写 `outputs/vApp/b41_anchor_probes.json`，不进入任何章节 Lab 的冻结 JSON。

## 2. 8 条新增 CPU 锚点探针

文件：`labs/frontier/b41_anchor_probes.py`；运行：`python -m labs.frontier.b41_anchor_probes`；输出：`outputs/vApp/b41_anchor_probes.json`（`lab=b41_anchor_probes`，`seed=41`）。

| 章 | 锚点 ID | 探针验证的机制切面 | 断言数 | 单探针耗时（秒） |
|---|---|---|---:|---:|
| 1.2 | `smith2026expansion` | 新 token 可精确分解为旧 token、旧 token id 不变、新嵌入取子 token 均值初始化 | 3 | 0.0030 |
| 1.4 | `zilberman2026decay` | RoPE 长程内积：随机 q/k 下均值趋 0、标准差不随距离衰减到 0，按 Θ(1/√d) 缩放 | 3 | 0.4498 |
| 2.2 | `wang2026subdoc` | 子文档去重：全文哈希漏掉的跨文档重复子段，规范化子文档哈希能识别重复组 | 3 | 0.0004 |
| 3.4 | `mohamed2026prokv` | PRO-KV 共享大偏移：RoPE 前先估均值并减去，再 int8 量化可缩小量化范围与误差 | 3 | 0.0026 |
| 5.2 | `xia2026relaxedspec` | 放宽投机解码接受规则：标准接受率=Σmin(p,q) 且保分布；放宽 alpha 提高接受率但引入 TV 偏移 | 3 | 0.0001 |
| 6.3 | `dabod2026rerankgate` | 不确定性门控重排：低置信重排会伤效果，只在高置信时重排优于总是重排/总不重排 | 3 | 0.0012 |
| 8.2 | `anglin2026nestedci` | 二项比例区间：精确枚举下 Wilson 覆盖更接近 95%，Wald 在边界 p 处覆盖偏低 | 3 | 0.0002 |
| 9.2 | `koike2025detectormia` | 机器文本检测与成员推断：同一低损失分数/阈值下检测器 TPR/FPR 与成员推断同构 | 3 | 0.0002 |

- 总计 **8 条锚点、24/24 断言通过**；`runtime_sec=0.4574`，单探针最大耗时来自 1.4 的 RoPE 统计（0.4498 秒）。
- 同一新代码 fresh-vs-fresh 比较：除 `runtime_sec` 外完全一致（`test_b41_probe_lab_is_deterministic_excluding_runtime`）。
- 边界：全部为解析/toy 维度的机制切面，**不是论文全量实验复现**，不含 GPU/集群/通信实测；每条探针的 `boundary` 字段逐条写明不能声称什么。

## 3. 全量文献锚点分诊（111 个唯一 bibkey）

文件：`frontier/anchor_triage.yaml`（schema `llmbook.anchor_triage.v1`）、`frontier/ANCHOR_TRIAGE.md`。分诊对象是 B40 台账中 112 条 `literature_anchor_not_in_lab`（111 个唯一 bibkey，`velasco2026ttcgame` 在 4.5/9.5 两章复用，按章计 112 行）。

| 类别 | 唯一 bibkey | 按章行 | 含义 | 下一步 |
|---|---:|---:|---|---|
| `cpu_probe_candidate` | 53 | 54 | 机制可在 CPU 上用合成/解析小模型做切面验证，当前尚未实现 | 按“单机制、显式假设、边界声明”三要素补最小探针 |
| `needs_domain_data` | 38 | 38 | 需要真实语料、公开基准、预训练模型或人工评分数据 | 先记录所需数据、许可与评测协议，不得用合成结果冒充领域证据 |
| `needs_hardware_or_cluster` | 15 | 15 | 需要 GPU、集群、端侧设备或线上服务环境 | 按 B39 口径可不计入指标；保留文献锚点与边界说明，不包装成硬件实测 |
| `survey_or_position` | 5 | 5 | 综述、立场、路线图或行业报告，没有可独立复算的核心机制 | 保留为论文地图/观察项 |
| 合计 | **111** | **112** | — | — |

- B41 已把其中 8 条 `cpu_probe_candidate` 落成探针（1.2/1.4/2.2/3.4/5.2/6.3/8.2/9.2），因此 v2 台账的 `literature_anchor_not_in_lab` 从 120 降到 112；剩余 **53 个唯一 CPU 候选**（按章 54 行）尚未实现，是下一轮最明确的扩样池。
- `tools/build_anchor_levels.py` 现在会检查：任一文献锚点若不在 `anchor_triage.yaml` 中就报错退出，避免“漏分诊也算通过”。B41 台账输出：`outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`。
- 边界：分诊是作者按论文标题/摘要与方法类型做的归类，**不是对论文质量的评价**，也没有独立第二人复核；`needs_hardware_or_cluster` 按用户口径不扣分，但本轮没有硬件实测。

## 4. 正文关键数字自动一致性门禁

文件：`frontier/readings_manifest.yaml`（schema `llmbook.readings_manifest.v1`）、`tools/audit_readings.py`；输出：`outputs/vApp/audit_readings.json`。

- **31 条当前读数**：人工登记“章节 → 冻结 JSON 路径 → 字段路径 → 正文中应出现的字符串（含格式）”，脚本从 JSON 重新取值并核对正文文本；结果 **31/31 通过**。覆盖 2.5、2.6、3.4、3.5、4.1、4.4、4.7、7.4、8.4、8.6 十个此前发生过数值漂移或关键读数的章节。
- **18 条旧值黑名单**：登记 B40 修复过的旧值或错误格式，要求它们不再出现在对应章节正文；结果 **18/18 通过**。包括 4.4 的 `0.140/0.2525/2.2116/0.09911/2.98e-9`、8.4 的 `0.030816/22.1304/0.460497/29.87/0.3458/0.5129`、8.6 的 `1.1348/7.0795/2.8177/8.2468`、3.4 的 `1.586438/0.017140/6.914398`。
- 门禁的诚实边界写在 JSON 的 `note` 中：**只验证 manifest 覆盖的 31 条读数与 18 条黑名单**；新增章节/读数需要补 manifest，不是对全部正文数字的自动证明。它把 B40 那种“JSON 重冻了、正文忘了改”的高频事故变成红灯，但不替代人工审读。
- 测试 `test_b41_readings_audit_recomputes_and_passes` 会重跑门禁并断言 `all_ok=True`。

## 5. WikiText-2 固定 200 段启发式抽检

文件：`tools/audit_wikitext_sample.py`；输出：`outputs/vApp/wikitext_sample_audit.json`（schema `llmbook.wikitext_sample_audit.v1`）；记录写入 `data/open/wikitext2/README.md` 末尾。

| 项 | 结果 |
|---|---|
| 源文件 | `data/open/wikitext2/train_first8000_raw.txt`，SHA-256 `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b` |
| 抽样规则 | 按原文行序取长度≥120 字符的前 200 行（确定性，无随机） |
| 样本量 | 200 段、149,290 字符 |
| 五类计数 | email 样式 0、URL 样式 0、IPv4 样式 0、电话样式 0、英文脏词词干 0 |
| 命中段数 | 0 |
| 边界 | 仅正则/词干启发式统计；**不是人工逐条审读，不能证明无 PII、无毒性、无偏见或无版权风险，也不构成法律合规审核** |

## 6. 测试、门禁与文档同步

| 门禁 | 结果 |
|---|---|
| `python -m pytest -q` | **307 passed**，2 warnings（41 个测试文件；B41 新增 6 项，B40 锚点断言更新后仍通过） |
| `python tools/audit_readings.py` | `readings=31/31 stale=18/18 all_ok=True` |
| `python tools/build_anchor_levels.py` | total=134，probed=22，levels=`cpu_mechanism_probe` 20 / `analytic_probe_no_hardware` 2 / `literature_anchor_not_in_lab` 112；triage 54/38/15/5（按章行），triage_unique=111 |
| `python tools/audit_wikitext_sample.py` | 200 段、五类命中 0、`all_ok=True` |
| `python -m labs.frontier.b41_anchor_probes` | 8 锚点、24/24 断言、`runtime_sec=0.4574` |
| `python tools/audit_depth.py` | 67/67 篇 ≥8,000，below=0（B41 未改正文；2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016） |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、619 题、134 锚点、133 作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 8/8（B41 复跑，静态 I 仍登记） |
| 交付物计数 | `outputs/` 102 个 JSON、`plots/` 76 个 SVG、`tests/` 41 个测试文件、pytest 收集 307 项 |

README 已从 B40 口径更新为 B41：标题改为“B41 锚点分诊与正文一致性”，证据行写入 8 条新探针/22 条进 Lab/112 条分诊/31+18 门禁/200 段抽检，补充 B41 命令，并明确标注 `outputs/vApp/repro_b39.json` 为 B39 历史报告（策略以 B40/B41 为准）。

## 7. 第十七轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B40 | B41 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 9.25 | 9.27 | 分诊表让读者看清哪些前沿可 CPU 验证；课程结构本身未改 |
| LLM 预训练与优化 | 8.85 | 8.92 | 1.2/1.4 新探针；2.5/3.4/3.5 正文数字纳入自动门禁；仍小模型单 seed |
| 数据工程 | 8.95 | 9.12 | WikiText-2 固定 200 段启发式抽检；仍非人工审读、仍单公开集 |
| 推理与解码 | 8.85 | 8.98 | 3.4 PRO-KV、5.2 放宽投机解码新探针；仍是 toy 维度、无真实 kernel |
| 系统与架构 | 9.00 | 9.12 | 22/134 锚点进 Lab；112 条文献锚点全部分诊，15 条硬件项按口径不计分 |
| 评测与可复现 | 9.45 | 9.62 | 正文读数 31/31 + 旧值 18/18 自动门禁，B41 探针确定性测试，307 项通过；仍同机同执行者 |
| 教材编辑 | 9.15 | 9.32 | 31 条读数与 18 条旧值门禁防漂移；3.5/4.7 仍贴近字数边界 |
| 学术前沿与证据 | 9.20 | 9.38 | +8 条 CPU 探针、111 个唯一文献锚点逐条分诊；剩余 112 条未进 Lab、53 个 CPU 候选待实现 |
| 习题与认知负荷 | 9.15 | 9.15 | 本轮未动附录 I；仍无外部试做标定 |
| 形式与一致性 | 9.25 | 9.42 | 102 JSON/41 测试文件/307 项、README 与报告同步；`repro_b39.json` 已标历史 |
| **均分** | **9.11** | **9.23** | **未达 9.9；不凑分、不宣称达标** |

**十专家模拟均分 9.23/10**（B40 为 9.11，提升约 0.12）。**仍远未达到 9.9，不得对外宣称 9.9**。

主要剩余差距：
1. **112/134 条锚点仍未进 Lab**；其中 53 个唯一 CPU 候选只是分诊为“可做”，尚未实现探针；8 条新探针也全是 toy/解析切面，不是论文全量复现。
2. **同机同执行者**：B40 的 68 章 ×2 复跑与 B41 的 8 探针都在同一台云主机完成；5.1/3.6 标定字段与时间/RSS 字段被投影或忽略，不能替代第三方/异构环境或真实硬件。
3. **正文数字门禁只覆盖登记的 31 条读数与 18 条旧值**，不是全库数字自动证明；新增章节仍需补 manifest。
4. **WikiText 抽检是正则启发式**，不是人工审读或法务合规审核；仍只有 WikiText-2 一个公开集。
5. **附录 I 难度/用时是作者自评**，没有外部读者试做；2.5=8,800、3.5=8,990、4.7=8,016 仍在字数边界附近。
6. **模拟评审不是真实同行评审**；9.9 目标在当前“CPU-only、无真实业务数据、单人执行”的证据层不可达。

## 8. 下一步建议

1. **继续消化 53 个 CPU 候选**：下一轮选 8–12 个机制最清楚、与现有章节 Lab 不重复的候选补探针；仍坚持“单机制、显式假设、边界声明”，不为把 22 变成 30 硬造。
2. **领域数据类 38 条**：只挑 2–3 条能用许可清楚的公开小数据集验证的（例如检索/评测/校准类），先写数据卡与协议，再决定是否引入；其余保持文献锚点。
3. **硬件/集群类 15 条**：按用户 B39 口径不再计入指标，不补假实测；在台账中保留边界说明。
4. **一致性门禁扩面**：优先把 3.4/3.5/4.1/4.4/4.7/7.4/8.4/8.6 之外发生过读数引用的章节也登记进 `readings_manifest.yaml`；每次重冻 JSON 后先跑 `audit_readings.py`。
5. **附录 I 外部试做**：若用户能提供 3–5 名读者试做 4–6 道综合题，再回填真实用时/错误点；未做前保持“作者自评”，不写成外部标定。
6. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分。
