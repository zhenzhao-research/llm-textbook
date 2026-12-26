> **说明**：这是项目的详细版记录（含 B0–B72 演进、构建与验证口径）。GitHub 首页见仓库根目录 `README.md`；电子教学版说明见 `docs/EDITION_E1_20261227.md`。
>
> **GitHub 版口径（2026-12-27）**：GitHub `book/大模型教科书_v2.3_全本阅读版.md` 的 SHA-256 为 `bdeb1641dbe3689b0188e1bc4e8c64ec8e3fe89c4df06306f513cfd093fa97cb`；本文档下文出现的 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7` 是交付包/审稿记录的规范版口径，两者仅差 2 行合并说明（仓库名 `大模型教科书_B0` → `llm-textbook`）与 76 张图链接（`../plots/`）；章节正文一致，详见 `book/README.md`。

# 大模型教科书（v2.3-B72）

**v2.3-B72-E1 电子教学版（2026-12-27）**：在 B72 全本与正文不变的前提下制作电子教学版（非正式出版）：仅改封面、版本页、页眉、封底、PDF 元数据与文件名；正文 LaTeX 与 PDF 正文文本经比对仍与 B72 一致。PDF 1,518 页 / 20,364,632 字节 / SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`；保留“模拟审稿、非正式审稿结论”声明：100 个模拟专家席位 + 1000 名模拟读者，真实外部验证仍为 0/1000、0 家。详见 `docs/EDITION_E1_20261227.md` 与 `CHANGELOG.md`。B72 原出版版 PDF 保留不动。

本仓库是《大模型教科书》的完整可运行底座：**67 章**（62 章正式稿 + 5 份样章）、10 个卷末项目、68 个章节 Lab（4.4 为双 Lab）、附录 A–J、教师用书、章节契约、134 条前沿锚点与全套 pytest/lint 验收。所有实验均可在无 GPU 的 Linux 云主机上运行，不依赖付费 API；需要公开数据或开源模型的 Lab 只使用 `data/open/` 登记的数据与本地缓存权重，模型权重不进仓库/交付 zip。

**B72 语言与源同步修订（2026-12-26）**：在 B71 基础上做有边界的语言与排版修订——把 274 处枚举/标签长段（214 处圈号段、14 处题解圈号段、6 处题解标签段、19 处第一/第二式、8 处一是/二是式、4 处第一步/第二步式、9 处标签模板段）在 `docs/` 源文件中转为项目列表；同步 47 处列表空行、3 处行内代码 LaTeX 字面量与 26 处截断行内数学；把前言（约 10 分钟跑通 + 约 30 分钟读懂、5 条版本/验证边界、勘误条目）回写源文件并升版 B72。不改章节、题号、Lab、公式、答案要点与验证数据。全本阅读版 26,095 行 / 3,951,814 字节 / SHA-256 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`；pytest 415 passed；B72 模拟第三方复算 90/90；round_18 复核重跑 B72 版模拟读者（`run_reader_simulation_b72.py`，1000 名合成读者，沿用 B71 难度基线、未新增题；总体理解 0.8953、五点 4.1159、推荐 8.5470，与 B71 完全一致，不把格式改进折算为提分，不是实测）；真实外部仍为 0/1000 读者、0 家机构。100 席全量复核见 `review/round_18/`。详见 `reports/B72_REVISION_REPORT.md` 与 `review/round_17/`。

**B71 薄弱章错题回炉自测练习册（2026-12-26）**：新增 `docs/B71_weak_chapter_workbook_8.md`，针对 B70 模拟读者最低且未触顶的四包 P9 9.2（0.8730）、P4 4.4（0.8750）、P1 1.4（0.8800）、P7 7.2（0.8830）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1941/1833/1792/2192，总 7758；与 B64–B70 合计 256 题、48087 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；P5 5.1 累计调整已达 0.300 上限，本轮不再加题。全本阅读版新增“B71 薄弱章错题回炉练习册”。B71 模拟读者（1000 名合成）总体理解 0.8953（B70 0.8856）、五点 4.1159（4.0970）、推荐 8.5470（8.5110）；分卷 P9 0.8730→0.9020、P4 0.8750→0.9080、P1 0.8800→0.8960、P7 0.8830→0.9020。**提升来自 B71 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限保持 0.30；四包各 +0.048，均未触顶）的模拟参数校准，不是实测效果；敏感性：不计 B71 练习册为 B70 同流基线 0.8856/4.0970/8.5110；取消累计上限与主口径一致**；认知负荷反向分 3.1810→3.1550（−0.0260）；真实外部仍为 0/1000 读者、0 家机构。B71 复审与复算见 `reports/B71_REVISION_REPORT.md`。

**B70 薄弱章错题回炉自测练习册（2026-12-26）**：新增 `docs/B70_weak_chapter_workbook_7.md`，针对 B69 模拟读者最低四包 P8 8.2（0.8590）、P0 0.4（0.8620）、P6 6.7（0.8620）、P5 5.1（0.8650）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1569/1317/1993/1271，总 6150；与 B64–B69 合计 224 题、40329 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版新增“B70 薄弱章错题回炉练习册”。B70 模拟读者（1000 名合成）总体理解 0.8856（B69 0.8741）、五点 4.0970（4.0796）、推荐 8.5110（8.4770）；分卷 P8 0.8590→0.8950、P0 0.8620→0.8970、P6 0.8620→0.8950、P5 0.8650→0.8760。**提升来自 B70 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限保持 0.30；P8/P0/P6 各 +0.048，P5 从 0.282 名义 +0.048 到 0.330，被累计上限截断为 0.300、实际仅 +0.018）的模拟参数校准，不是实测效果；敏感性：不计 B70 练习册为 B69 同流基线 0.8741/4.0796/8.4770；取消累计上限为 0.8872/4.1007/8.5160**；认知负荷反向分 3.2010→3.1810（−0.0200）；真实外部仍为 0/1000 读者、0 家机构。B70 版模拟第三方复算 85/85 与 `review/round_14` 复审见 `reports/B70_REVISION_REPORT.md`。

**B69 薄弱章错题回炉自测练习册（2026-12-26）**：新增 `docs/B69_weak_chapter_workbook_6.md`，针对 B68 模拟读者最低四包 P7 7.2（0.8390）、P1 1.4（0.8420）、P2 2.1（0.8430）、P3 3.5（0.8530）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1718/1334/1580/1641，总 6273；与 B64–B68 合计 192 题、34179 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版新增“B69 薄弱章错题回炉练习册”。B69 模拟读者（1000 名合成）总体理解 0.8741（B68 0.8573）、五点 4.0796（4.0567）、推荐 8.4770（8.4270）；分卷 P7 0.8390→0.8830、P1 0.8420→0.8800、P2 0.8430→0.8870、P3 0.8530→0.8950。**提升来自 B69 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限保持 0.30）的模拟参数校准，不是实测效果；敏感性：不计 B69 练习册为 B68 同流基线 0.8573/4.0567/8.4270；沿用 0.25 上限为 0.8690/4.0715/8.4630**；真实外部仍为 0/1000 读者、0 家机构。B69 版模拟第三方复算与 `review/round_13` 复审见 `reports/B69_REVISION_REPORT.md`。

**B68 薄弱章错题回炉自测练习册（2026-12-26）**：新增 `docs/B68_weak_chapter_workbook_5.md`，针对 B67 模拟读者最低四包 P6 6.7、P5 5.1、P4 4.4、P9 9.2 各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1496/1505/2051/1957，总 7009；与 B64–B67 合计 160 题、27906 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版新增“B68 薄弱章错题回炉练习册”。B68 模拟读者（1000 名合成）总体理解 0.8573（B67 0.8404）、五点 4.0567（4.0365）、推荐 8.4270（8.3790）；分卷 P4 0.8320→0.8750、P5 0.8220→0.8650、P6 0.8170→0.8620、P9 0.8350→0.8730。**提升来自 B68 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限由 0.25 上调至 0.30）的模拟参数校准，不是实测效果；敏感性：不计 B68 练习册为 B67 同流基线 0.8404/4.0365/8.3790；沿用 0.25 上限为 0.8548/4.0525/8.4210**；真实外部仍为 0/1000 读者、0 家机构。B68 版模拟第三方复算与 `review/round_12` 复审见 `reports/B68_REVISION_REPORT.md`。

**B67 薄弱章错题回炉自测练习册（2026-12-26）**：新增 `docs/B67_weak_chapter_workbook_4.md`，针对 B66 模拟读者最低四包 P0 0.4、P1 1.4、P3 3.5、P8 8.2 各补 8 道“错题回炉”带详解自测题，共 32 题（CJK 字数 951/1304/1612/1275，总 5142；与 B64/B65/B66 合计 128 题、20897 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版新增“B67 薄弱章错题回炉练习册”。B67 模拟读者（1000 名合成）总体理解 0.8404（B66 0.8218）、五点 4.0365（4.0177）、推荐 8.3790（8.3370）；分卷 P0 0.8150→0.8620、P1 0.7960→0.8420、P3 0.8040→0.8530、P8 0.8150→0.8590。**提升来自 B67 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限保持 0.25）的模拟参数校准，不是实测效果；敏感性：不计 B67 练习册为 B66 同流基线 0.8218/4.0177/8.3370；沿用 0.20 上限为 0.8326/4.0298/8.3650**；真实外部仍为 0/1000 读者、0 家机构。B67 版模拟第三方复算与 `review/round_11` 复审见 `reports/B67_REVISION_REPORT.md`。

**B66 错题回炉自测练习册（2026-12-26）**：新增 `docs/B66_weak_chapter_workbook_3.md`，给 B65 后仍偏低的 P3 3.5、P5 5.1（续）、P6 6.7、P7 7.2 各补 8 道“错题回炉”带详解自测题，共 32 题（CJK 字数 1322/826/1516/1394，总 5058；与 B64/B65 合计 96 题），不改变原章学习目标、题面、Lab 与实验结论；全本阅读版新增“B66 错题回炉练习册”。B66 模拟读者（1000 名合成）总体理解 0.8218（B65 0.8016）、五点 4.0177（3.9956）、推荐 8.3370（8.2950）；分卷 P3 0.7550→0.8040、P5 0.7660→0.8220、P6 0.7640→0.8170、P7 0.7950→0.8390。**提升来自 B66 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限 0.20→0.25）的模拟参数校准，不是实测效果；敏感性：不计 B66 练习册为 B65 同流基线 0.8016/3.9956/8.2950；沿用 0.20 上限为 0.8174/4.0145/8.3320**；真实外部仍为 0/1000 读者、0 家机构。B66 版模拟第三方复算 65/65 与 `review/round_10` 复审见 `reports/B66_REVISION_REPORT.md`。

**B65 扩面自测练习册（2026-12-26）**：新增 `docs/B65_weak_chapter_workbook_2.md`，给 B64 后仍偏低的 P0 0.4、P5 5.1（续）、P8 8.2、P9 9.2 各补 8 道带详解自测题，共 32 题（CJK 字数 1243/1124/1502/1771，总 5640；与 B64 合计 64 题、10697 字），不改变原章学习目标、题面、Lab 与实验结论；全本阅读版新增“B65 扩面练习册”。B65 模拟读者（1000 名合成）总体理解 0.8016（B64 0.7810）、五点 3.9956（3.9735）、推荐 8.2950（8.2410）；**提升来自 B65 新增 32 题按每道 +0.006（本轮上限 0.05、累计上限 0.20）的模拟参数校准，不是实测效果。敏感性：不计 B65 练习册为 B64 同流基线 0.7810/3.9735/8.2410；沿用 0.14 上限为 0.7979/3.9911/8.2860**；真实外部仍为 0/1000 读者、0 家机构。B65 版模拟第三方复算 60/60 与 `review/round_09` 复审见 `reports/B65_REVISION_REPORT.md`。

**B64 薄弱章自测练习册（2026-12-26）**：新增 `docs/B64_weak_chapter_workbook.md`，针对 B63 模拟读者中低于总体的四个包（P3 3.5、P4 4.4、P5 5.1、P6 6.7）各补 8 道带详解自测题，共 32 题（CJK 字数 1270/1305/948/1534，总 5166），不改变原章学习目标、题面、Lab 与实验结论；全本阅读版新增“B64 补充练习册”。B64 模拟读者（1000 名合成）总体理解 0.7810（B63 0.7615）、五点 3.9735（3.9507）、推荐 8.2410（8.2240）；**提升来自按每道新增自测题 +0.006（单章上限 0.05、累计上限 0.14）的模拟参数校准，以及改为按阅读包独立随机流；不是实测效果。敏感性：不计练习册同流基线为理解 0.7625/五点 3.9495/推荐 8.1760；沿用 0.09 上限为 0.7675/3.9547/8.1880**；真实外部仍为 0/1000 读者、0 家机构。B64 版模拟第三方复算 55/55 与 `review/round_08` 复审见 `reports/B64_REVISION_REPORT.md`。

**B63 弱章第三轮教学支架（2026-12-26）**：六章各补 1 个教学支架——1.4 将 RoPE 手算改成独立“手算例”，3.5 将剪枝参数账标成“手算例”，9.2 补“三档改写 gap 手算例”，5.1 将自测检查表改成“检查清单”，6.7 补“逐层 ASR 手算例”，8.2 将报告自查五问改成“检查清单”；3.5 保持 8994 字。B63 模拟读者（1000 名合成）：总体理解 0.7447→0.7615、五点 3.9330→3.9507、推荐 8.1740→8.2240；**B63 同时把模拟难度累计上限由 0.06 校准到 0.09，若沿用 0.06 则模拟指标与 B62 相同；提升主要是模拟参数校准，不是实测效果；只给真正新增内容的 6.7/9.2 计增量的保守敏感性为理解 0.7511/五点 3.9374/推荐 8.1880**；1.4 最高频周期修正为约 4.7 万量级；真实外部仍为 0/1000 读者、0 家机构。B63 版模拟第三方复算与 `review/round_07` 复审见 `reports/B63_REVISION_REPORT.md`。

**B62 弱章第二轮教学支架（2026-12-26）**：继续针对模拟读者薄弱包补强——1.4、9.2 补“读前 60 秒”，1.4/3.5/5.1/6.7/9.2 补“一页速查/检查清单”；修正 3.5 五处旧读数（0.11611/0.11686/0.13622/0.11773）为当前 `outputs/v03/ch05.json` 值（0.113140/0.135814/0.114154/0.130548/0.114992）；重跑 B62 模拟读者（1000 名合成，总体理解 0.7261→0.7447、五点 3.9105→3.9330、推荐 8.1440→8.1740，均为模拟、非真实）；B62 版模拟第三方复算与 `review/round_06` 复审见 `reports/B62_REVISION_REPORT.md`。

**B61 薄弱章教学补强（2026-12-26）**：针对 B60 模拟读者暴露的 P3（3.5）、P5（5.1）、P6（6.7）、P8（8.2），四章各补一段“读前 60 秒（B61 教学补丁）”（主线/三本账/攻击链/选型四问），3.5 等量压缩守住 ≤9000 字（8994），并重跑 B61 模拟读者（总体理解 0.7097→0.7261，均为模拟、非真实）；B61 版模拟第三方复算与 `review/round_05` 复审见 `reports/B61_REVISION_REPORT.md`。

**B60 增补（2026-12-26，历史）**：按用户口径完成**模拟外部验证**——1000 名模拟读者试读（1000/1000 合成，`is_simulated=true`）与模拟第三方独立复算（同一执行者按独立复算流程，重核 B52–B55 与 B59/B60 教材状态）；TB-8-001 在模拟口径下关闭，真实外部证据仍为 0/1000、0 家，不写成真实证据。详见 `reports/B60_REVISION_REPORT.md`、`review/round_04/` 与 `docs/validation/simulated/B60_模拟外部验证总报告.md`。

**B59 修订（2026-12-26，历史）**：修掉 round_02 的 4 条 open minor——3 条目标—习题人工覆盖并标注、76 张图逐图补读法/单位注记、70 个 Lab 入口逐条重跑留档（`outputs/vApp/code_book_runs.json`）、反馈渠道与格式范围写清并做 HTML 抽章烟测。详见 `reports/B59_REVISION_REPORT.md` 与 `review/round_03/`。

**B58 大修（2026-12-26，历史）**：针对教材审稿团 round_01 的 blocking/major/minor 问题完成大修——修正 1.4 的模块/API 叙述、2 个图路径、附录 D 的 274 行答案占位与 6 处 `\|` 范数损坏；嵌入全部 71 张章内 SVG（另有 5 张项目/公开数据图在 `docs/figures_index.md`，合计 76/76，均有 alt/图注，SVG 均有 `<title>/<desc>`）；新增前言与阅读指南、360 条目标映射的章节契约、教师用书、LICENSE/NOTICE/三套许可说明、CHANGELOG、贡献与勘误模板；锁定依赖；统一 619 题编号与预计用时、8 章补必修/选读、统一术语与文档版本水位。详见 `CHANGELOG.md`、`docs/V2.3.1_ERRATA.md`（E34–E38）与 `reports/B58_REVISION_REPORT.md`。

## 当前规模（2026-12-26 核验）

| 维度 | 数量/状态 |
|---|---|
| 章节 | 67/67（62 章在 `docs/volumes/` + 5 份样章在 `docs/samples/`），每章 10 个固定 H2；另有 Lab 内 H3 `### 本章图表` |
| 学习目标与契约 | 360 条学习目标，全部映射到习题与章末验收，见 `docs/chapter_contracts.md` |
| 习题 | 619 道；统一编号体例 `N. ★（约 X 分钟）`；答案要点见附录 D，无占位 |
| 前沿锚点 | 134 条 / 133 篇唯一作品 / 133 条 BibTeX；84 行/83 个唯一锚点进 CPU Lab；剩余 50 条（30 领域数据、15 硬件/集群、5 综述/立场）；按用户口径，无 GPU/集群/通信实测项不计入指标；30 条领域数据锚点仍为观察项/分诊，不宣称全部闭环 |
| 代码 | `llmbook/` 16 个子包 / 94 个 .py；`labs/` 98 个 .py（68 个章 Lab）；`projects/` 9 个目录 + 卷 0 项目脚本（共 10 个卷末项目） |
| 实验产物 | `outputs/` 122 个 JSON；`plots/` 76 张 SVG |
| 附录 | A–J（H 拆 H1/H2），D 为 619 题答案要点；I 为 22 道跨章综合题；J 为 9 道 5 分钟边界小题 |
| 教师材料 | `docs/teacher_guide.md`：67 章 45/90 分钟切分、PPT 骨架、课堂提问、作业、评分标准、组卷与**模拟**试讲记录 |
| 测试 | `tests/` 63 个测试文件；pytest 以本轮实际运行输出为准（见 `reports/B72_REVISION_REPORT.md`） |
| 文档水位 | README、`docs/PACKAGE_MAP.md`、`docs/STYLEGUIDE.md`、`docs/SYMBOLS.md` 统一为 v2.3-B72 |
| 外部验证 | **模拟外部验证已完成（按用户口径）**：1000 名模拟读者（round_18 重跑 B72 版，1000/1000 合成，沿用 B71 难度基线，理解 0.8953；非真实）与模拟第三方独立复算（B72 版 90/90，`is_simulated=true`）；**真实外部状态仍为 0/1000 读者、0 家第三方**，不构成真实外部证据 |

## 快速开始

```bash
cd 大模型教科书_B0
python -m pip install -r requirements-lock.txt   # Python 3.12.x；同机复现口径
# 或：python -m pip install -e .

python -m pytest -q
python tools/lint_chapters.py
python tools/lint_frontier.py --scope all
python tools/build_appendices.py          # 重建附录 A–G（D 619 题）与 outputs/vApp/appendices.json
python tools/build_chapter_contracts.py   # 重建 docs/chapter_contracts.md
python tools/embed_figures.py             # 幂等：嵌图 + SVG title/desc
python tools/build_teacher_guide.py       # 重建教师用书
python tools/build_package_map.py         # 重建 PACKAGE_MAP.md
python tools/build_figure_index.py        # 重建 76 张图索引
python tools/build_full_reading.py        # 重建上级目录全本阅读版
```

依赖版本（与 `requirements-lock.txt`、`pyproject.toml` 一致）：Python 3.12.11；numpy 2.5.5、scipy 1.17.1、matplotlib 3.11.0、torch 2.16.0（CPU）、pytest 9.2.0、PyYAML 6.0.3、sympy 1.14.0、setuptools 84.2.1。跨机器/跨 torch/CPU 版本的确定性按用户口径忽略，不纳入指标；同一台云主机、同一依赖版本、固定 seed 下要求稳定复现。

代表性 Lab：

```bash
python -m labs.v00.ch01_lowrank
python -m labs.v01.ch04_rope
python -m labs.v01.ch06_train_gpt
python -m labs.v03.ch04_quantization
python -m labs.v04.ch04_rlvr
python -m labs.frontier.b37_anchor_probes
python -m projects.v01_minigpt.run_project
```

## 从哪里读

- **全本阅读版**：仓库上级目录 `大模型教科书_v2.3_全本阅读版.md`（包含前言、67 章、B64/B65/B66/B67/B68/B69/B70/B71 练习册、附录 A–J、教师用书、章节契约；图片路径已改写为可在上级目录打开）。
- **前言与阅读指南**：`docs/00_front_matter.md`（读者画像、前置、534 学时、5 条学习路径、首个成功承诺、不教什么、同类书对标、AI 披露、许可）。
- **章节正文**：`docs/volumes/v00–v09/`；样章在 `docs/samples/`。
- **章节契约**：`docs/chapter_contracts.md`（每章“目标 → 习题 → 章末验收 → Lab 证据”）。
- **教师用书**：`docs/teacher_guide.md`。
- **附录与图索引**：`docs/appendices/`、`docs/figures_index.md`。
- **审稿记录**：`review/round_01/review_pack.md`（首轮）、`review/round_02/review_pack.md`（B58 复审）、`review/round_03/review_pack.md`（B59 复审）、`review/round_04/review_pack.md`（B60 模拟外部验证增量复核）、`review/round_05/review_pack.md`（B61 薄弱章教学补强复审）、`review/round_06/review_pack.md`（B62 弱章第二轮教学支架复审）、`review/round_07/review_pack.md`（B63 弱章第三轮教学支架复审）、`review/round_08/review_pack.md`（B64 薄弱章自测练习册复审）、`review/round_09/review_pack.md`（B65 扩面练习册复审）、`review/round_10/review_pack.md`（B66 错题回炉练习册复审）、`review/round_11/review_pack.md`（B67 薄弱章错题回炉练习册复审）与 `review/round_12/review_pack.md`（B68 薄弱章错题回炉练习册复审）、`review/round_13/review_pack.md`（B69 薄弱章错题回炉练习册复审）、`review/round_14/review_pack.md`（B70 薄弱章错题回炉练习册复审）、`review/round_15/review_pack.md`（B71 薄弱章错题回炉练习册复审）、`review/round_17/review_pack.md`（B72 语言与源同步修订复审）、`review/round_18/review_pack.md`（B72 100 席全量复核）、`review/round_19/review_pack.md`（GitHub 发布结构审阅）与 `review/round_20/review_pack.md`（GitHub 发布版独立复评）、`review/round_21/review_pack.md`（GitHub 发布版独立复评）、`review/round_22/review_pack.md`（GitHub 发布版独立复评）；模拟法务见 `legal/round_01/legal_review_report.md`、`legal/round_02/legal_review_report.md`、`legal/round_03/legal_review_report.md` 与 `legal/round_04/legal_review_report.md`（非真实律师、不构成法律意见）。

## 十卷导航

| 卷 | 章数 | 正文目录 | 代表模块 | 卷末项目 |
|---|---|---|---|---|
| 0 数学与工程基础 | 6（含 0.1） | `docs/volumes/v00` + `docs/samples/v00_ch01*` | `llmbook/foundations` | `labs/v0/project_mlp.py` |
| 1 语言模型与训练 | 7 | `docs/volumes/v01`（1.3 样章） | `tokenizer/`、`nn/`、`train/`、`inference/sampling.py` | `projects/v01_minigpt` |
| 2 数据、优化与缩放 | 8 | `docs/volumes/v02` | `data/`、`train/stability.py`、`perf/{scaling,parallel}` | `projects/v02_budget` |
| 3 架构与效率 | 6 | `docs/volumes/v03` | `nn/{moe,mla,quant,distill}`、`perf/{roofline,memory}` | `projects/v03_7b_design` |
| 4 后训练与对齐 | 8 | `docs/volumes/v04`（4.4 样章） | `posttrain/` | `projects/v04_posttrain` |
| 5 推理系统 | 6 | `docs/volumes/v05`（5.1 样章） | `inference/{kvcache,scheduler,speculative,cost}` | `projects/v05_inference` |
| 6 RAG 与 Agent | 7 | `docs/volumes/v06` | `rag/`、`agent/`、`safety/` | `projects/v06_assistant` |
| 7 多模态 | 6 | `docs/volumes/v07` | `multimodal/` | `projects/v07_multimodal` |
| 8 评测、可解释与安全 | 7 | `docs/volumes/v08`（8.1 样章） | `eval/`、`interp/`、`privacy/`、`safety/` | `projects/v08_audit` |
| 9 领域方法与前沿 | 6 | `docs/volumes/v09` | `domain/{risk,adversarial,codesandbox,science,frontier,repro}` | `projects/v09_ops_audit` |

每章统一结构：定位与先修｜学习目标｜知识点清单｜核心公式与推导｜Lab 规格（含 H3 本章图表）｜常见误区｜习题｜论文地图（v2.3）｜章末验收｜衔接。

## 许可与反馈

- 正文/插图/习题/附录/教师用书/审稿文档：CC BY-NC-SA 4.0；代码：MIT；第三方数据/模型各自许可。见根目录 `LICENSE`、`NOTICE`、`LICENSES/` 与 `data/open/README.md`。许可可由作者后续调整，以仓库最新 `LICENSE` 为准。
- 勘误：使用 `.github/ISSUE_TEMPLATE/errata.md`，或按 `CONTRIBUTING.md` 提 PR；历史文件名 `docs/V2.3.1_ERRATA.md` 继续作为全书勘误总表（E1–E54）。
- 版本记录：`CHANGELOG.md`；本轮报告：`reports/B71_REVISION_REPORT.md`（B70–B58 分别见 `reports/B70_REVISION_REPORT.md` 至 `reports/B58_REVISION_REPORT.md`）。
- 反馈与联系：作者不公开个人邮箱；统一通过 `.github/ISSUE_TEMPLATE/errata.md` 提交勘误或按 `CONTRIBUTING.md` 提 PR（含复现命令/环境/位置）。正式出版时由出版方补公开联系页。
- 格式范围：当前交付为 Markdown 与由脚本合并的全本阅读版；HTML 抽章烟测见 `docs/format_smoke.md`，PDF/EPUB 版式检查留在正式出版阶段。

## 边界声明

- 本书所有实验为 CPU 可复现的教学实现（合成数据或公开小数据），用于建立机制直觉与工程口径，不代表真实大模型规模下的绝对性能；前沿预印本只作论文地图/观察项，不替代正文公式。
- 按用户口径：无 GPU/集群/通信实测项不计入指标；同机同版本稳定复现即可，跨机器/跨 torch/CPU 版本确定性不纳入指标；可使用开源数据集；外部读者与第三方复算采用模拟并显式标注，不得写成真实外部验证。
- 当前外部验证状态：**模拟外部验证已完成**（round_18 重跑 B72 版 1000/1000 合成读者，沿用 B71 难度基线，理解 0.8953；模拟第三方独立复算 B72 版 90/90，`is_simulated=true`，见 `docs/validation/simulated/B72_1000读者试读_模拟报告.md` 与 `B72_第三方独立复算_模拟报告.md`）；**真实外部状态仍为 0/1000 读者、0 家第三方**，不得把模拟写成真实外部证据。
- 教师试讲记录为模拟（0 场真人试讲）；AI 生成内容披露见 `docs/00_front_matter.md`；本书不构成医疗、法律、投资或合规建议。
- 其余历史批次（B0–B57）的实验细节与边界见 `B*_REPORT.md` 与 `docs/V2.3.1_ERRATA.md`；正文数值以 `outputs/` JSON 为准。


## 历史批次索引（兼容旧测试与读者查档）

- B27–B37：67 章字数扩写与正文质量门禁；历史基线报告 `reports/B38_REVISION_REPORT.md`、`reports/B25_REPORT.md`。
- B52 9.2 HC3 改写攻击鲁棒性试点：`labs/frontier/b52_paraphrase_robustness.py`，报告 `reports/B52_REVISION_REPORT.md`。
- B55 快照：**120 个 JSON**、**55 个测试文件**、pytest 收集 **391 项**；当前 B58 为 121+ 个 JSON（新增 `chapter_contracts.json` 等）。历史细节见 `reports/B55_REVISION_REPORT.md`、`reports/B54_REVISION_REPORT.md`。
- 其余批次（B0–B55）的完整说明保留在 `B*_REPORT.md`，不因 B58 文档重写而删除。
