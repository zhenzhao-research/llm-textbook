# B1.0 收口报告（2026-12-25）

- 环境：云主机 `vm`（Linux），Python 3.12.11；numpy 2.5.5、scipy 1.17.1、matplotlib 3.11.0、torch 2.16.0（CPU）、pytest 9.2.0、PyYAML 6.0.3。
- 范围：B1 的第一批——冻结 v2.3.1 接口基线，补 0.1/8.1 独立 Lab，把 4.4 Lab B 扩回两位数加减；不新增 coverage 章。
- 结论：B1.0 全部完成。**`pytest` 48 passed**（35 + 新增 13），`lint_specs` 13/13，`lint_frontier --scope b0` 122/122，7/7 个 Lab 跑通且全部断言通过；`--scope all` 仍按预期失败（309/620，coverage 仍 5/67）。

## 1. v2.3.1 勘误与契约冻结

新建 `docs/V2.3.1_ERRATA.md`，把 `API_CONTRACT.md` §12 的六处差异固化为 E1–E6：

| 编号 | 内容 | B1.0 状态 |
|---|---|---|
| E1 | 1.3 `MultiHeadAttention` 用 `mask="causal"`，无 `causal=True` | 冻结 |
| E2 | 5.1 `inference_estimate` 在 `perf/roofline.py`、参数 `B`；`roofline()` 在 `perf/flops.py` | 冻结 |
| E3 | 4.4 公共函数为 `grpo_advantages/grpo_loss/kl_penalty/grpo_token_loss/categorical_entropy`；`verify_arithmetic` 留在 Lab | 冻结 |
| E4 | 4.4 Lab B 恢复两位数加减，保持 `grpo_*` API 与 JSON schema | 已收口 |
| E5 | 0.1 / 8.1 补独立 Lab 与 JSON；章专属字段收进 `metrics` | 已收口 |
| E6 | 1.3 缩放对照保留查询/键对齐的自匹配序列 | 冻结 |

同步更新 `docs/API_CONTRACT.md`（§9 Lab 表、§11 测试说明、§12 收口注）、`docs/OUTPUT_SCHEMA.md`（七个 JSON 的 metrics 键）、`docs/PACKAGE_MAP.md` 与三篇样章（0.1、4.4、8.1）。

## 2. 新增与升级的三项交付

### 2.1 0.1 线性代数与低秩 Lab

- 入口：`python -m labs.v00.ch01_lowrank`；输出 `outputs/v00/ch01.json`；图 `plots/v00_ch01_singular_spectrum.svg`、`plots/v00_ch01_lowrank_error.svg`。
- 数据：128×128 合成矩阵，16 个强奇异方向（线性谱 1.5..12）+ \(\sigma=0.02\) 高斯噪声，seed=42。
- 实测（最新一次运行 0.785s）：
  - rank ∈ {1,4,16,32} 相对 Frobenius 误差 `0.9162 → 0.6824 → 0.0747 → 0.0568`；解释方差 `0.1605 → 0.5343 → 0.9944 → 0.9968`；
  - `lora_error_by_rank` 与截断 SVD 误差逐项一致（最大差 < 1e-10）；rank=4 的 `B8A8` 与 `2×B4A4` 最大绝对差 `4.44e-16`；固定 `alpha=16` 在 rank=16 的重构误差 `0.07470`；
  - 5/5 断言通过（误差单调下降、rank=16 接近噪声底、LoRA 与 SVD 一致、alpha 线性缩放、解释方差递增且 >0.99）。

### 2.2 8.1 评测科学 Lab

- 入口：`python -m labs.v08.ch01_audit`；输出 `outputs/v08/ch01.json`；图 `plots/v08_ch01_overlap_audit.svg`。
- 数据：合成语料 16 篇×40 token；测试集 120 条（8 条精确混入 20-token 训练片段、6 条近泄漏共享 10-token 片段、106 条干净样本），seed=42，不下载、不写公开模型分数。
- 实测（最新一次运行 0.225s）：
  - 分组平均重叠率（8-gram / 13-gram）：精确混入 `1.0000 / 1.0000`，近泄漏 `0.23077 / 0.0000`，干净 `0.0000 / 0.0000`；全体均值 `0.07821 / 0.06667`；
  - 8 条精确混入在 8/13-gram 下全部被标记，去重后唯一标记索引恰为这 8 条；干净与近泄漏均未被标记；
  - 六类基准卡齐全且 `scores_included=false`；6/6 断言通过。
- 边界：精确 n-gram 会漏掉近泄漏/改写样本（13-gram 为 0）；高重叠只是疑似线索，不推出分数虚高，与 `lbath2026trace` 的争议边界一致。

### 2.3 4.4 Lab B 两位数加减 RLVR

- 入口：`python -m labs.v04.ch04_rlvr`；输出 `outputs/v04/ch04_rlvr.json`；图 `plots/v04_ch04_rlvr_monitor.svg`。
- 任务：900 道固定范围合成题（800 训练 / 100 留出，加减各半）：加法 \(a,b\in[10,49], a+b\le99\)；减法 \(a\in[10,59], b\in[10,a]\)；回答为 2-token 短序列（十位、个位，00..99 前导零补齐）；验证器解析答案并给二值正确性奖励，格式分单列，解析失败计 0。
- 模型与配置：`TwoDigitArithmeticPolicy`（42 维独热 → 64 tanh 隐层 → 10 类十位头 + 条件 10 类个位头）；\(B=16, G=16, 6000\) 步，Adam `lr=0.005`，`clip_eps=0.2`，`beta=0.05`。
- 实测（最新一次运行 24.241s，CPU 预算 ≤10 分钟）：
  - 留出 argmax 通过率 `0.000 → 0.140`（100 题中 14 题）；训练 `0.00875 → 0.2525`；留出单次采样 `sampled_pass_rate=0.130`；
  - `kl=2.2116`，`entropy=0.09911`，`length_mean=2.0`，`parse_fail_rate=0.0`，`format_score_mean=1.0`；
  - 解析器/验证器与张量口径差 `2.98e-9`；7/7 断言通过（留出提升、训练提升、解析失败 0、格式分 1、长度 2、`|kl|<3`、验证器一致）。
- 边界：这是 42 维特征的极小策略（卷 1 mini-GPT 规模的 CPU 替身），不是卷 1 mini-GPT 本体；固定 2-token 回答不展示长度偏置；留出绝对通过率 14% 仍然很低，只能说明闭环有效，不能外推通用算术或真实 LLM 推理能力。
- 过程记录：先用 80 训练/20 留出与嵌入特征试验时，训练能上升但留出停滞（约 0.05），按“留出停滞只算过拟合”的口径没有采用；改为 800/100 的固定题量、独热特征与 `G=16` 后，留出出现 `0.000→0.140` 的方向性提升。该过程与边界已写入样章，不将 toy 结果包装为大成果。

## 3. 全量验证

| 检查 | 命令 | 结果 | 日志 |
|---|---|---|---|
| 测试 | `python -m pytest -q` | **48 passed in 9.08s**（35 原有 + 13 `test_b1_labs.py`） | `logs/pytest.txt` |
| 规划结构 lint | `python tools/lint_specs.py` | **13/13 passed**；67 章、534.0h | `logs/lint_specs.txt` |
| 前沿 lint（B0 scope） | `python tools/lint_frontier.py --scope b0` | **122/122 passed** | `logs/lint_frontier_b0.txt` |
| 章分支 | `--chapter 0.1 / 1.3 / 4.4 / 5.1 / 8.1` | 24/24、31/31、31/31、32/32、32/32 | `logs/lint_frontier_<章>.txt` |
| 全量 lint 守卫 | `--scope all` | 预期失败 **309/620**（coverage 仍 5/67，B1.0 不新增章） | `logs/lint_frontier_all_expected_fail.txt` |
| 七个 Lab | 见 `README.md` 快速开始 | 7/7 跑通，断言分别 5/5、3/3、7/7、4/4、7/7、8/8、6/6 | `logs/labs_run_b1.txt` |

## 4. 改动文件

- 新增：`docs/V2.3.1_ERRATA.md`、`labs/v00/ch01_lowrank.py`、`labs/v08/ch01_audit.py`、`tests/test_b1_labs.py`、`outputs/v00/ch01.json`、`outputs/v08/ch01.json`、`plots/v00_ch01_singular_spectrum.svg`、`plots/v00_ch01_lowrank_error.svg`、`plots/v08_ch01_overlap_audit.svg`、`B1_REPORT.md`、`logs/labs_run_b1.txt`。
- 重写/升级：`labs/v04/ch04_rlvr.py`、`outputs/v04/ch04_rlvr.json`、`plots/v04_ch04_rlvr_monitor.svg`。
- 文档同步：`README.md`、`docs/API_CONTRACT.md`、`docs/OUTPUT_SCHEMA.md`、`docs/PACKAGE_MAP.md`、`docs/samples/v00_ch01_linear_algebra_frontier_gate.md`、`docs/samples/v04_ch04_rlvr.md`、`docs/samples/v08_ch01_eval_validity_frontier_gate.md`、`labs/v00/__init__.py`、`labs/v08/__init__.py`、`llmbook/eval/audit.py` docstring。

## 5. 未决事项（不阻塞 B1.0 验收）

| 项 | 现状 | 下一步 |
|---|---|---|
| 0.1 豁免签字 | `approved_by` 为“前沿主编（B0 由主笔执行）”过程代签 | 作者团队确定后由实际前沿主编追签；复查日 2027-06-30 |
| 5.1 C 级来源 | AWS 官方工程报告为非同行评审厂商报告 | 正文已标边界；若审稿要求可补机构技术报告并列/替代 |
| 4.4 模型基座 | 42 维特征的极小策略，非卷 1 mini-GPT | 在 B1.1 卷 1 训练闭环完成后再评估是否迁移到 mini-GPT；当前保持 CPU 与 24s 可复现 |
| 卷 1 其余章节 | 1.1、1.2、1.4、1.5、1.6、1.7 尚未迁入正式卷目录 | B1.1 按顺序补齐并新增 coverage/anchors，目标 coverage 11/67 |
| 前沿治理 | OWNERS 仍为 B0 代执行 | 作者团队接替，按季度 SOP 刷新 FAST 章 |

## 6. B1.0 验收对照

- [x] v2.3.1 勘误文件建立，E1–E6 状态明确，API/输出 schema/包地图同步。
- [x] 0.1 独立 Lab、JSON、2 张图与测试；5/5 断言通过。
- [x] 8.1 独立 Lab、JSON、1 张图与测试；6/6 断言通过。
- [x] 4.4 Lab B 两位数加减（800/100、2-token、真实训练），7/7 断言通过；样章数值与 JSON 对齐。
- [x] `pytest` 48 passed；`lint_specs` 13/13；`lint_frontier --scope b0` 122/122；五个章分支全部通过；`--scope all` 保持预期失败。
- [x] 全部改动在云主机 `vm` 上完成，CPU-only、固定 seed=42、未下载数据。