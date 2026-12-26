# B25 批次报告：附录 A–H、卷末项目补齐与全库收口

> 历史基线说明（2026-12-25）：本报告记录 B25 收口时的读数（67 章标签、134 条 BibTeX、254 项测试），已被 B26 第一轮修订更新；最新读数与未完成项见 `B26_REVISION_REPORT.md`。


日期：2026-12-25（Asia/Shanghai）｜环境：`vm`（Linux 云主机，无 GPU，全部为 0 积分本地计算）

## 1. 本批完成内容

| 项 | 产物 | 验收 |
|---|---|---|
| 附录 A | `docs/appendices/A_symbols_glossary.md` | 核心符号 40 条、术语 25 条、指标口径 15 条、轨迹 JSONL schema 7 字段 |
| 附录 B | `docs/appendices/B_paper_map.md` | 67 章去重索引：134 条前沿锚点、0 重复 bibkey、8 条跨章经典主属章 |
| 附录 C | `docs/appendices/C_diagnostic_test.md` | 20 题先修自测、答案、错题数与补课路径（指向卷 0 章号） |
| 附录 D | `docs/appendices/D_exercise_answers.md` | 67 章 402 道习题题干与答案要点索引（每章 ≥6 题，★/★★/★★★ 配比齐全） |
| 附录 E | `docs/appendices/E_troubleshooting.md` | 训练 NaN、形状、显存/CPU、统计评测、契约 lint 五类排错清单 |
| 附录 F | `docs/appendices/F_templates.md` | 论文地图、阅读卡片、复现清单 C01–C08、审稿式自评五维与卷快照模板 |
| 附录 G | `docs/appendices/G_engineering_schedule.md` | B0–B25 批次表、67 章覆盖、验收命令与交付范围 |
| 附录 H.2 | `docs/appendices/H2_stats_prelim.md`、`labs/vH/h02_stats_prelim.py`、`outputs/vH/h02_stats_prelim.json` | 4/4 断言（Wilson vs Wald 覆盖率、Hypergeom pass@k 无偏、样本量公式），0.57s |
| 卷末项目补齐 | `projects/{v01_minigpt,v02_budget,v04_posttrain,v05_inference}` + `projects/common.py` | 4 个项目各 rubric 5/5、score 1.0；补齐全 10 个卷末项目 |
| 全库文档收口 | `README.md`、`docs/{API_CONTRACT,OUTPUT_SCHEMA,PACKAGE_MAP,SYMBOLS,V2.3.1_ERRATA}.md`、`frontier/OWNERS.md` | 由 `tools/finalize_docs.py` 生成/替换（marker `FINAL_B25`）；API §18、OUTPUT_SCHEMA §11、最终目录、E28–E33 |
| 新增工具 | `tools/build_appendices.py`、`tools/finalize_docs.py` | 可重复运行，数据从当前仓库读取，不写死过期计数 |
| 新增测试 | `tests/test_b25_appendices_projects.py`（5 项）；更新旧的全库迁移前断言 | 254 passed |
| 前沿台账 | `frontier/v00_FRONTIER.md` 补 lint 固定短语；`frontier/OWNERS.md` B25 终审记录 | `lint_frontier --scope all` 1550/1550 |

## 2. 关键实测读数（与 JSON 一致）

- **H.2 区间模拟**（4000 次，seed 20261225）：`n=30,p=0.02` 时 Wald 覆盖率 0.451、Wilson 0.981；`n=30,p=0.20` 为 0.947/0.960；`n=200,p=0.05` 为 0.919/0.963。Wilson 在边界偏保守，断言接受 [0.94, 0.995]。
- **H.2 pass@k 无偏性**：`N=20,K=4,n=10,k=3`，精确值 0.50877，30000 次估计均值 0.50826（SE 0.00111，偏差 0.00051）。
- **H.2 样本量**：半宽 0.05 → 385；半宽 0.03 → 1068；DEFF=2.5 → 2670。
- **卷 1 项目**：BPE 300 词表、压缩 1.658 bytes/token、roundtrip=1、OOV=0；MiniGPT valid PPL 5.44（4-gram 最优 1.95）；checkpoint 独立读取按 `data_ptr` 去重后 1,149,440 参数与 JSON 一致；重载误差 0.0。
- **卷 2 项目**：1e21 FLOPs 最优 N≈2.19B、D≈76.2B、预测损失 2.297；1e23 标为外推；显存 ddp_dp8 2.964 GB → zero3_dp8 1.057 GB → tp4_zero3_pp2 0.334 GB；长度 512 passkey 0.36→PI 1.00。
- **卷 4 项目**：response-only SFT exact match 0.55 vs full-mask 0.10；RM holdout 0.95；DPO train 1.00 / OOD 0.50（外推边界）；GRPO pass rate 0→0.14、KL 2.21；proxy-only proxy 1.000/true 0.000；LoRA 合并最大差 1e-5，merge λ=0.25 时 A/B 0.67/0.78。
- **卷 5 项目**：单请求 TTFT 6.92 ms、TPOT 0.284 ms，decode 为 memory-bound；投机解码 m=8 理论/模拟加速 3.54×/3.53×；负载 3.2 时 continuous 相对 static TTFT 99.2 vs 289.3 ms（吞吐 6.75 vs 3.04 tokens/s）；最低成本配置 `compiled_batch32` $0.000236/1k tokens；欠配置 3 副本不满足 SLO。

## 3. 全库验收

```text
python -m pytest -q                                  254 passed, 2 warnings（既有 fork 弃用警告）
python tools/lint_specs.py                           13/13 checks passed; chapters=67, hours=534.0
python tools/lint_frontier.py --scope all            1550/1550 passed; as_of=2026-12-25; 18m=2025-06-25..2026-12-25
python tools/build_appendices.py                     6/6 assertions（67 章/402 题/134 锚点/0 重复）
```

日志：`logs/pytest_b25.txt`、`logs/lint_specs_b25.txt`、`logs/lint_frontier_b25_all.txt`。

全库清单：67 章（62 正式章 + 5 样章）、68 个章 Lab 脚本（67 章，4.4 双 Lab）、80 个 `labs/` Python 文件、`llmbook/` 17 子包、10 个卷末项目、90 个 `outputs/` JSON、75 个 `plots/` SVG、25 个测试文件、134 条锚点 / 134 条 BibTeX、附录 A–G + H.1/H.2。

## 4. 修改与边界声明

- 旧测试 `test_all_scope_fails_before_67_chapters_are_migrated` 在 67 章全部迁移后已不成立，改为 `test_all_scope_passes_when_67_chapters_are_migrated`（断言 0 失败、≥1500 通过、含 `coverage_covers_all_67`）。这是完成态更新，不是放宽门禁。
- `frontier/v00_FRONTIER.md` 豁免说明补上 lint 要求的固定短语“本卷无强近作章：0.1”，不改变已经核验的锚点/豁免事实。
- 卷 1/2/4/5 项目为**只读本章 JSON 的整合验收项目**（卷 1 额外读 checkpoint），不再重训模型；rubric 5 条检查报告完整性与关键一致性，不替代各章 Lab 重跑。
- 自检、附录生成与项目评分均为同一执行者完成，不构成独立第三方评审；沙箱（9.3）为 CPU 教学实现（静态扫描 + 受限子进程），不声称容器级隔离；前沿预印本摘要只作论文地图/观察项，不作为正文证据。
- 所有产物均在 `vm` 本地生成并打包；交付包：`大模型教科书_B25_附录与全库收口交付包.zip`，SHA-256 见 `B25_DELIVERY_SHA256.txt`。