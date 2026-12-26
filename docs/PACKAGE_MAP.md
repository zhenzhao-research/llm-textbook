# 包与文件地图（v2.3-B72）

> 由 `python tools/build_package_map.py` 按仓库当前文件自动生成。历史 B0–B25 的目录树以本节为准，不再保留过期快照。

## 实际规模

| 项 | 数量 | 位置 |
|---|---:|---|
| 正式章 + 样章 | 67（62 + 5） | `docs/volumes/v00–v09/`、`docs/samples/` |
| 附录 | 11 个 Markdown（A–J，H 拆 H1/H2） | `docs/appendices/` |
| 代码库 | 16 个子包 / 94 个 .py | `llmbook/` |
| Labs | 98 个 .py（含 68 个章 Lab；4.4 双 Lab） | `labs/` |
| 卷末项目 | 10 个入口（9 个 projects 目录 + 卷 0 `labs/v0/project_mlp.py`） | `projects/`、`labs/v0/` |
| 测试文件 | 63 个 `test_*.py` | `tests/` |
| 输出 JSON | 122 个（含章节 Lab、前沿试点、附录/复现/审计） | `outputs/` |
| 插图 | 76 个 SVG | `plots/` |
| 工具脚本 | 26 个 | `tools/` |
| 文献库 | 133 条 BibTeX | `papers/bibliography.bib` |
| 前沿锚点 | 134 条 / 133 篇唯一作品 | `frontier/anchors.yaml`、`docs/appendices/B_paper_map.md` |
| 审稿包 | round_01–round_19（全部为模拟审稿，最新 round_19 审 GitHub 发布结构；B72-E1 正文未改） | `review/` |

## 顶层文件

```
llm-textbook/
├── README.md                  GitHub 首页与快速开始
├── book/                      全本阅读版 Markdown（E1 正文）
├── publication/               E1 排版构建脚本、模板与图 PNG
├── reports/                   B0–B72 历史批次报告（55 份）
├── LICENSE / NOTICE / LICENSES/  正文 CC BY-NC-SA 4.0、代码 MIT、第三方数据各自许可
├── CHANGELOG.md               版本记录（含 B58 大修、B59 修订、B60–B72 增补、教学补强与语言修订）
├── CONTRIBUTING.md            勘误与贡献流程
├── AI_GENERATION_DISCLOSURE.md AI 辅助生成与审阅披露
├── .github/ISSUE_TEMPLATE/    勘误 Issue 模板
├── pyproject.toml / requirements-lock.txt  依赖与锁定
├── docs/                      正文、B64/B65/B66/B67/B68/B69/B70/B71 练习册、附录、教师用书、章节契约、规范与审稿说明
├── llmbook/                   16 个子包的可复用 CPU 参考实现
├── labs/                      章节 Lab 与前沿/公开数据试点
├── projects/                  卷末项目（v01–v09，卷 0 在 labs/v0）
├── tests/                     63 个测试文件
├── outputs/                   122 个 JSON 证据
├── plots/                     76 个 SVG（正文已嵌图）
├── frontier/                  134 条锚点台账、分诊与逐卷快照
├── data/open/                 公开数据与数据卡（许可各自独立）
├── review/round_01–round_19  教材审稿团十九轮模拟审稿包（全部为模拟）
├── legal/round_01            外部顶级法务团队模拟审阅包（非真实律师、非法律意见）
└── logs/                      历史运行日志
```

## 章 → 代码 → Lab → 产物（67 章）

| 章 | 正文 | 核心模块 | Lab 入口 | 输出 JSON / 图 |
|---|---|---|---|---|
| 0.1 | `docs/samples/v00_ch01_linear_algebra_frontier_gate.md` | — | `python -m labs.v00.ch01_lowrank` | `outputs/v00/ch01.json`；`plots/v00_ch01_singular_spectrum.svg`、`plots/v00_ch01_lowrank_error.svg` |
| 0.2 | `docs/volumes/v00/ch02.md` | `llmbook/foundations/prob.py`、`labs/v00/ch02_prob.py` | `python -m labs.v00.ch02_prob` | `outputs/v00/ch02.json`；`plots/v00_ch02_prob.svg` |
| 0.3 | `docs/volumes/v00/ch03.md` | `llmbook/foundations/optim.py`、`labs/v00/ch03_optim.py` | `python -m labs.v00.ch03_optim` | `outputs/v00/ch03.json`；`plots/v00_ch03_optim.svg` |
| 0.4 | `docs/volumes/v00/ch04.md` | `llmbook/foundations/numerics.py`、`llmbook/perf/cost.py`、`labs/v00/ch04_numerics.py` | `python -m labs.v00.ch04_numerics` | `outputs/v00/ch04.json`；`plots/v00_ch04_numerics.svg` |
| 0.5 | `docs/volumes/v00/ch05.md` | `llmbook/foundations/ml_basics.py`、`labs/v00/ch05_ml_basics.py` | `python -m labs.v00.ch05_ml_basics` | `outputs/v00/ch05.json`；`plots/v00_ch05_ml_basics.svg` |
| 0.6 | `docs/volumes/v00/ch06.md` | `llmbook/foundations/mlp.py`、`labs/v00/ch06_mlp.py` | `python -m labs.v00.ch06_mlp` | `outputs/v00/ch06.json`；`plots/v00_ch06_mlp.svg` |
| 1.1 | `docs/volumes/v01/ch01.md` | `labs/v01/ch01_ngram.py`、`llmbook/` 中相关基础模块 | `python -m labs.v01.ch01_ngram` | `outputs/v01/ch01.json`；`plots/v01_ch01_ngram_ppl.svg` |
| 1.2 | `docs/volumes/v01/ch02.md` | `llmbook/tokenizer/bpe.py`、`labs/v01/ch02_bpe.py` | `python -m labs.v01.ch02_bpe` | `outputs/checkpoints/v01_ch02_bpe_large.json`、`outputs/v01/ch02.json`；`plots/v01_ch02_bpe_scan.svg` |
| 1.3 | `docs/samples/v01_ch03_attention.md` | `llmbook/nn/attention.py`、`labs/v01/ch03_attention.py` | `python -m labs.v01.ch03_attention` | `outputs/v01/ch03.json`；`plots/v01_ch03_attention_single_head.svg`、`plots/v01_ch03_attention_heads.svg` |
| 1.4 | `docs/volumes/v01/ch04.md` | `llmbook/nn/rope.py`、`labs/v01/ch04_rope.py` | `python -m labs.v01.ch04_rope` | `outputs/v01/ch04.json`；`plots/v01_ch04_position_encoding.svg`、`plots/v01_ch04_extrapolation.svg` |
| 1.5 | `docs/volumes/v01/ch05.md` | `llmbook/nn/block.py`、`llmbook/nn/gpt.py`、`labs/v01/ch05_block.py` | `python -m labs.v01.ch05_block` | `outputs/v01/ch05.json`；`plots/v01_ch05_block_structure.svg` |
| 1.6 | `docs/volumes/v01/ch06.md` | `llmbook/train/trainer.py`、`llmbook/nn/gpt.py`、`labs/v01/ch06_train_gpt.py` | `python -m labs.v01.ch06_train_gpt` | `outputs/checkpoints/v01_ch06_tokenizer.json`、`outputs/v01/ch06.json`；`plots/v01_ch06_training_curve.svg` |
| 1.7 | `docs/volumes/v01/ch07.md` | `llmbook/inference/sampling.py`、`labs/v01/ch07_decoding.py` | `python -m labs.v01.ch07_decoding` | `outputs/v01/ch07.json`；`plots/v01_ch07_strategy_table.svg` |
| 2.1 | `docs/volumes/v02/ch01.md` | `llmbook/data/profile.py`、`llmbook/data/synthetic.py`、`labs/v02/ch01_profile.py` | `python -m labs.v02.ch01_profile` | `outputs/v02/ch01.json`；`plots/v02_ch01_profile.svg` |
| 2.2 | `docs/volumes/v02/ch02.md` | `llmbook/data/clean.py`、`llmbook/data/dedup.py`、`labs/v02/ch02_dedup.py` | `python -m labs.v02.ch02_dedup` | `outputs/v02/ch02.json`；`plots/v02_ch02_clean_dedup.svg` |
| 2.3 | `docs/volumes/v02/ch03.md` | `llmbook/data/mix.py`、`labs/v02/ch03_mix.py` | `python -m labs.v02.ch03_mix` | `outputs/v02/ch03.json`；`plots/v02_ch03_mix.svg` |
| 2.4 | `docs/volumes/v02/ch04.md` | `llmbook/train/objectives.py`、`labs/v02/ch04_objectives.py` | `python -m labs.v02.ch04_objectives` | `outputs/v02/ch04.json`；`plots/v02_ch04_objectives.svg` |
| 2.5 | `docs/volumes/v02/ch05.md` | `llmbook/train/stability.py`、`labs/v02/ch05_stability.py` | `python -m labs.v02.ch05_stability` | `outputs/v02/ch05.json`；`plots/v02_ch05_stability.svg` |
| 2.6 | `docs/volumes/v02/ch06.md` | `llmbook/perf/parallel.py`、`llmbook/perf/ddp_demo.py`、`labs/v02/ch06_distributed.py` | `python -m labs.v02.ch06_distributed` | `outputs/v02/ch06.json`；`plots/v02_ch06_distributed.svg` |
| 2.7 | `docs/volumes/v02/ch07.md` | `llmbook/perf/scaling.py`、`data/scaling_points_chinchilla.csv`、`labs/v02/ch07_scaling.py` | — | `outputs/v02/ch07.json`；`plots/v02_ch07_scaling.svg` |
| 2.8 | `docs/volumes/v02/ch08.md` | `llmbook/nn/longctx.py`、`llmbook/nn/gpt.py`、`labs/v02/ch08_longctx.py` | — | `outputs/v02/ch08.json`；`plots/v02_ch08_longctx.svg` |
| 3.1 | `docs/volumes/v03/ch01.md` | `llmbook/nn/moe.py`、`labs/v03/ch01_moe.py` | `python -m labs.v03.ch01_moe` | `outputs/v03/ch01.json`；`plots/v03_ch01_moe.svg` |
| 3.2 | `docs/volumes/v03/ch02.md` | `llmbook/nn/mla.py`、`labs/v03/ch02_attention_variants.py` | — | `outputs/v03/ch02.json`；`plots/v03_ch02_attention_variants.svg` |
| 3.3 | `docs/volumes/v03/ch03.md` | `llmbook/nn/attention.py`、`llmbook/perf/memory.py`、`labs/v03/ch03_flash_attention.py` | — | `outputs/v03/ch03.json`；`plots/v03_ch03_flash_attention.svg` |
| 3.4 | `docs/volumes/v03/ch04.md` | `llmbook/nn/quant.py`、`labs/v03/ch04_quantization.py` | — | `outputs/v03/ch04.json`；`plots/v03_ch04_quantization.svg` |
| 3.5 | `docs/volumes/v03/ch05.md` | `llmbook/nn/distill.py`、`labs/v03/ch05_distill_prune.py` | `python -m labs.v03.ch05_distill_prune` | `outputs/v03/ch05.json`；`plots/v03_ch05_distill_prune.svg` |
| 3.6 | `docs/volumes/v03/ch06.md` | `llmbook/perf/roofline.py`、`llmbook/perf/memory.py`、`labs/v03/ch06_roofline.py` | `python -m labs.frontier.b37_anchor_probes`、`python -m labs.v03.ch06_roofline` | `outputs/v03/ch06.json`、`outputs/v03/ch06_calibration_sensitivity.json`、`outputs/v03/ch06_calibration_stability.json`；`plots/v03_ch06_roofline.svg` |
| 4.1 | `docs/volumes/v04/ch01.md` | `llmbook/posttrain/sft.py`、`labs/v04/ch01_sft.py` | `python -m labs.v04.ch01_sft` | `outputs/v04/ch01.json`；`plots/v04_ch01_sft_curves.svg` |
| 4.2 | `docs/volumes/v04/ch02.md` | `llmbook/posttrain/ppo.py`、`labs/v04/ch02_reward_ppo.py` | `python -m labs.v04.ch02_reward_ppo` | `outputs/v04/ch02.json`；`plots/v04_ch02_reward_ppo.svg` |
| 4.3 | `docs/volumes/v04/ch03.md` | `llmbook/posttrain/dpo.py`、`labs/v04/ch03_dpo.py` | `python -m labs.v04.ch03_dpo` | `outputs/v04/ch03.json`；`plots/v04_ch03_dpo_beta.svg` |
| 4.4 | `docs/samples/v04_ch04_rlvr.md` | — | `python -m labs.v04.ch04_bandit`、`python -m labs.v04.ch04_rlvr` | `outputs/v04/ch04_bandit.json`、`outputs/v04/ch04_rlvr.json`；`plots/v04_ch04_bandit_reward.svg`、`plots/v04_ch04_rlvr_monitor.svg` |
| 4.5 | `docs/volumes/v04/ch05.md` | `llmbook/posttrain/test_time.py`、`labs/v04/ch05_test_time.py` | `python -m labs.v04.ch05_test_time` | `outputs/v04/ch05.json`；`plots/v04_ch05_test_time.svg` |
| 4.6 | `docs/volumes/v04/ch06.md` | `llmbook/posttrain/rl_engineering.py`、`labs/v04/ch06_rl_engineering.py` | `python -m labs.v04.ch06_rl_engineering` | `outputs/v04/ch06.json`；`plots/v04_ch06_hacking.svg` |
| 4.7 | `docs/volumes/v04/ch07.md` | `llmbook/posttrain/lora.py`、`labs/v04/ch07_peft_lora.py` | `python -m labs.v04.ch07_peft_lora` | `outputs/v04/ch07.json`；`plots/v04_ch07_lora_scan.svg` |
| 4.8 | `docs/volumes/v04/ch08.md` | `llmbook/posttrain/synth_merge.py`、`labs/v04/ch08_synth_merge.py` | `python -m labs.v04.ch08_synth_merge` | `outputs/v04/ch08.json`；`plots/v04_ch08_synth_merge.svg` |
| 5.1 | `docs/samples/v05_ch01_inference_math.md` | — | `python -m labs.v05.ch01_inference` | `outputs/v05/ch01.json`；`plots/v05_ch01_scaling.svg` |
| 5.2 | `docs/volumes/v05/ch02.md` | `llmbook/inference/speculative.py`、`labs/v05/ch02_speculative.py` | `python -m labs.v05.ch02_speculative` | `outputs/v05/ch02.json`；`plots/v05_ch02_speculative.svg` |
| 5.3 | `docs/volumes/v05/ch03.md` | `llmbook/inference/scheduler.py`、`labs/v05/ch03_scheduler.py` | `python -m labs.v05.ch03_scheduler` | `outputs/v05/ch03.json`；`plots/v05_ch03_scheduler.svg` |
| 5.4 | `docs/volumes/v05/ch04.md` | `llmbook/perf/parallel.py`、`labs/v05/ch04_distributed.py` | `python -m labs.v05.ch04_distributed` | `outputs/v05/ch04.json`；`plots/v05_ch04_parallel.svg` |
| 5.5 | `docs/volumes/v05/ch05.md` | `llmbook/inference/cost.py`、`labs/v05/ch05_deploy_cost.py` | `python -m labs.v05.ch05_deploy_cost` | `outputs/v05/ch05.json`；`plots/v05_ch05_cost.svg` |
| 5.6 | `docs/volumes/v05/ch06.md` | `llmbook/inference/edge.py`、`labs/v05/ch06_edge.py` | `python -m labs.v05.ch06_edge` | `outputs/v05/ch06.json`；`plots/v05_ch06_edge.svg` |
| 6.1 | `docs/volumes/v06/ch01.md` | `llmbook/apps/prompt_ctx.py`、`labs/v06/ch01_prompt_context.py` | `python -m labs.v06.ch01_prompt_context` | `outputs/v06/ch01.json`；`plots/v06_ch01_prompt.svg` |
| 6.2 | `docs/volumes/v06/ch02.md` | `llmbook/apps/retrieval.py`、`labs/v06/ch02_retrieval.py` | `python -m labs.v06.ch02_retrieval` | `outputs/v06/ch02.json`；`plots/v06_ch02_retrieval.svg` |
| 6.3 | `docs/volumes/v06/ch03.md` | `llmbook/apps/vector_index.py`、`labs/v06/ch03_vector_index.py` | `python -m labs.v06.ch03_vector_index` | `outputs/v06/ch03.json`；`plots/v06_ch03_vector.svg` |
| 6.4 | `docs/volumes/v06/ch04.md` | `llmbook/apps/rag.py`、`labs/v06/ch04_rag.py` | `python -m labs.v06.ch04_rag` | `outputs/v06/ch04.json`；`plots/v06_ch04_rag.svg` |
| 6.5 | `docs/volumes/v06/ch05.md` | `llmbook/apps/agent.py`、`labs/v06/ch05_agent.py` | `python -m labs.v06.ch05_agent` | `outputs/v06/ch05.json`、`outputs/v06/v6_ch5_trajectory.json`；`plots/v06_ch05_agent.svg` |
| 6.6 | `docs/volumes/v06/ch06.md` | `llmbook/apps/agent_rl.py`、`labs/v06/ch06_agent_rl.py` | `python -m labs.v06.ch06_agent_rl` | `outputs/v06/ch06.json`；`plots/v06_ch06_agent_rl.svg` |
| 6.7 | `docs/volumes/v06/ch07.md` | `llmbook/apps/guardrail.py`、`labs/v06/ch07_guardrail.py` | `python -m labs.v06.ch07_guardrail` | `outputs/v06/ch07.json`；`plots/v06_ch07_guardrail.svg` |
| 7.1 | `docs/volumes/v07/ch01.md` | `llmbook/multimodal/vision.py`、`labs/v07/ch01_vision.py` | `python -m labs.v07.ch01_vision` | `outputs/v07/ch01.json`；`plots/v07_ch01_vision.svg` |
| 7.2 | `docs/volumes/v07/ch02.md` | `llmbook/multimodal/projector.py`、`labs/v07/ch02_architecture.py` | `python -m labs.v07.ch02_architecture` | `outputs/v07/ch02.json`；`plots/v07_ch02_architecture.svg` |
| 7.3 | `docs/volumes/v07/ch03.md` | `llmbook/multimodal/diffusion.py`、`labs/v07/ch03_diffusion.py` | `python -m labs.v07.ch03_diffusion` | `outputs/v07/ch03.json`；`plots/v07_ch03_diffusion.svg` |
| 7.4 | `docs/volumes/v07/ch04.md` | `llmbook/multimodal/generation.py`、`labs/v07/ch04_generation.py` | `python -m labs.v07.ch04_generation` | `outputs/v07/ch04.json`；`plots/v07_ch04_generation.svg` |
| 7.5 | `docs/volumes/v07/ch05.md` | `llmbook/multimodal/audio.py`、`labs/v07/ch05_audio.py` | `python -m labs.v07.ch05_audio` | `outputs/v07/ch05.json`；`plots/v07_ch05_audio.svg` |
| 7.6 | `docs/volumes/v07/ch06.md` | `llmbook/multimodal/eval_protocol.py`、`labs/v07/ch06_eval_safety.py` | `python -m labs.v07.ch06_eval_safety` | `outputs/v07/ch06.json`；`plots/v07_ch06_hallucination.svg` |
| 8.1 | `docs/samples/v08_ch01_eval_validity_frontier_gate.md` | `llmbook/eval/audit.py`、`labs/v08/ch01_audit.py`、`outputs/v08/ch01.json` | `python -m labs.v08.ch01_audit` | `outputs/v08/ch01.json`；`plots/v08_ch01_overlap_audit.svg` |
| 8.2 | `docs/volumes/v08/ch02.md` | `llmbook/eval/stats.py`、`labs/v08/ch02_stats.py`、`outputs/v08/ch02.json` | `python -m labs.v08.ch02_stats` | `outputs/v08/ch02.json`；`plots/v08_ch02_stats.svg` |
| 8.3 | `docs/volumes/v08/ch03.md` | `llmbook/eval/harness.py`、`labs/v08/ch03_harness.py`、`outputs/v08/ch03.json` | `python -m labs.v08.ch03_harness` | `outputs/v08/ch03.json`；`plots/v08_ch03_harness.svg` |
| 8.4 | `docs/volumes/v08/ch04.md` | `llmbook/interp/{logit_lens,patching,heads,sae}.py`、`labs/v08/ch04_interp.py`、`outputs/v08/ch04.json` | `python -m labs.v08.ch04_interp` | `outputs/v08/ch04.json`；`plots/v08_ch04_interp.svg` |
| 8.5 | `docs/volumes/v08/ch05.md` | `llmbook/safety/redteam.py`、`labs/v08/ch05_redteam.py`、`outputs/v08/ch05.json` | `python -m labs.v08.ch05_redteam` | `outputs/v08/ch05.json`；`plots/v08_ch05_redteam.svg` |
| 8.6 | `docs/volumes/v08/ch06.md` | `llmbook/privacy/memory.py`、`labs/v08/ch06_privacy.py`、`outputs/v08/ch06.json` | `python -m labs.v08.ch06_privacy` | `outputs/v08/ch06.json`；`plots/v08_ch06_privacy.svg` |
| 8.7 | `docs/volumes/v08/ch07.md` | `llmbook/eval/uncertainty.py`、`labs/v08/ch07_uncertainty.py`、`outputs/v08/ch07.json` | `python -m labs.v08.ch07_uncertainty` | `outputs/v08/ch07.json`；`plots/v08_ch07_uncertainty.svg` |
| 9.1 | `docs/volumes/v09/ch01.md` | `llmbook/domain/risk.py`、`labs/v09/ch01_risk.py`、`outputs/v09/ch01.json` | `python -m labs.v09.ch01_risk` | `outputs/v09/ch01.json`；`plots/v09_ch01_risk.svg` |
| 9.2 | `docs/volumes/v09/ch02.md` | `llmbook/domain/adversarial.py`、`labs/v09/ch02_adversarial.py`、`outputs/v09/ch02.json` | `python -m labs.v09.ch02_adversarial` | `outputs/v09/ch02.json`；`plots/v09_ch02_adversarial.svg` |
| 9.3 | `docs/volumes/v09/ch03.md` | `llmbook/domain/codesandbox.py`、`labs/v09/ch03_codesandbox.py`、`outputs/v09/ch03.json` | `python -m labs.v09.ch03_codesandbox` | `outputs/v09/ch03.json`；`plots/v09_ch03_codesandbox.svg` |
| 9.4 | `docs/volumes/v09/ch04.md` | `llmbook/domain/science.py`、`labs/v09/ch04_science.py`、`outputs/v09/ch04.json` | `python -m labs.v09.ch04_science` | `outputs/v09/ch04.json`；`plots/v09_ch04_science.svg` |
| 9.5 | `docs/volumes/v09/ch05.md` | `llmbook/domain/frontier.py`、`labs/v09/ch05_frontier.py`、`outputs/v09/ch05.json` | `python -m labs.v09.ch05_frontier` | `outputs/v09/ch05.json`；`plots/v09_ch05_frontier.svg` |
| 9.6 | `docs/volumes/v09/ch06.md` | `llmbook/domain/repro.py`、`labs/v09/ch06_repro.py`、`outputs/v09/ch06.json` | `python -m labs.v09.ch06_repro` | `outputs/v09/ch06.json`；`plots/v09_ch06_repro.svg` |

## 文档入口

- 前言与阅读指南：`docs/00_front_matter.md`
- 章节契约：`docs/chapter_contracts.md`（360 条目标映射，JSON 在 `outputs/vApp/chapter_contracts.json`）
- 教师用书：`docs/teacher_guide.md`（45/90 分钟、PPT、提问、组卷、模拟试讲）
- 图表索引：`docs/figures_index.md`（76/76 张 SVG 的 alt/图注核对）
- 写作规范：`docs/STYLEGUIDE.md`（v2.3-B72，与当前实际口径对齐）
- 符号表：`docs/SYMBOLS.md`（v2.3-B72）
- 勘误：`docs/V2.3.1_ERRATA.md`（历史文件名保留，追加至 B72 E34–E55）
- 审查记录：`review/round_19/review_pack.md`（当前，模拟审稿）；`legal/round_01/legal_review_report.md`（模拟法务，不构成法律意见）

## 依赖与运行环境

- Python 3.12.11（`requires-python >=3.12,<3.13`）；numpy 2.5.5、scipy 1.17.1、matplotlib 3.11.0、torch 2.16.0（CPU）、pytest 9.2.0、PyYAML 6.0.3、sympy 1.14.0、pandas 2.2.3、scikit-learn 1.10.0、transformers 4.57.6、peft 0.22.0、huggingface_hub 0.36.0、safetensors 0.8.0、tokenizers 0.22.2、pyarrow 27.0.0；锁定见 `requirements-lock.txt` 与 `pyproject.toml`。可选 `playwright`+Chromium 仅用于 `publication/convert_svgs.py`。
- 不需要 GPU、不需要网络；需要公开数据的 Lab 仅使用 `data/open/` 已登记的本地数据或用户缓存模型，模型权重不进仓库。
- 复现口径：同一台云主机、同一依赖版本、固定 seed 下稳定；跨机器/跨 torch/CPU 版本按用户口径忽略。
