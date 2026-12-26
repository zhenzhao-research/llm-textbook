# 输出与台账 Schema（v2.3.1 / B25 全库收口）

## 1. Lab JSON 输出

路径：`outputs/vNN/chMM[_lab].json`。B1.3 共 19 个 Lab JSON（B1.1 的 13 个 + B1.2 的 3 个 + 本批 3 个）：`outputs/v00/ch01.json`（0.1）、`outputs/v01/ch01.json`（1.1）、`outputs/v01/ch02.json`（1.2）、`outputs/v01/ch03.json`（1.3）、`outputs/v01/ch04.json`（1.4）、`outputs/v01/ch05.json`（1.5）、`outputs/v01/ch06.json`（1.6）、`outputs/v01/ch07.json`（1.7）、`outputs/v04/ch04_bandit.json` 与 `outputs/v04/ch04_rlvr.json`（4.4 两个 Lab）、`outputs/v05/ch01.json`（5.1）、`outputs/v08/ch01.json`（8.1）、`outputs/vH/h01_rl_prelim.json`（H.1）、`outputs/v02/ch01.json`（2.1）、`outputs/v02/ch02.json`（2.2）、`outputs/v02/ch03.json`（2.3）、`outputs/v02/ch04.json`（2.4）、`outputs/v02/ch05.json`（2.5）、`outputs/v02/ch06.json`（2.6）。

### 1.1 顶层字段（全部必填）

| 字段 | 类型 | 说明 |
|---|---|---|
| `chapter` | string | 章号，如 `"1.3"`、`"H.1"`、`"4.4"` |
| `seed` | int | 随机种子；当前全部为 42 |
| `config` | object | 本次运行的完整可复现配置（模型维度、数据规模、超参） |
| `metrics` | object | 指标；键名与正文公式/字段一一对应；允许嵌套 |
| `assertions` | array | 断言列表，至少 1 条 |
| `runtime_sec` | float | 运行墙钟秒数（≥0） |
| `lab` | string（可选） | 区分同章多个 Lab：`"bandit"` / `"rlvr"` / `"lowrank"` / `"audit"` |
| `figures` | array[string]（可选） | 相对仓库根的 SVG 路径；无图则省略 |

`write_json` 会把 NaN/Inf 转成 `null`；读者应把 `null` 视为不可用数值并检查对应断言。

### 1.2 assertion 对象

```json
{
  "name": "gradcheck_passed",
  "expected": true,
  "actual": true,
  "passed": true
}
```

- 四个字段全部必填：`name`（唯一可读名）、`expected`（阈值/方向/描述）、`actual`（实测值或列表）、`passed`（bool）。
- 方向性断言把实测值放 `actual` 列表并写清顺序，例如 `"expected": "grpo_mean < none"`。

### 1.3 B1.1 十三个 JSON 的 metrics 键

| 文件 | 必须出现的 metrics 键（B1.1 实测） |
|---|---|
| `outputs/v00/ch01.json` | `shape, ranks, relative_errors, explained_variance, lora_alpha, lora_error_by_rank, lora_fixed_error, lora_scale_max_abs, noise_floor_median, singular_values_top16, curve{ranks,relative_errors}` |
| `outputs/v01/ch01.json` | `corpus, ngram{n_values, additive_ppl_valid, backoff_ppl_valid, zero_context_rate, ...}, best_valid_ngram, neural_lm, size_curve, boundary_note` |
| `outputs/v01/ch02.json` | `corpus, scan[{target_vocab, actual_vocab, merges, n_tokens_valid, compression_ratio_bytes_per_token, chars_per_token, raw_byte_token_fraction, ...}], char_baseline, saved_rules_path, boundary_note` |
| `outputs/v01/ch03.json` | `gradcheck_passed, gradcheck_max_rel_error, gradcheck_max_abs_error, softmax_grad_max_error, causal_upper_weights_max, weights_row_sum_max_error, mha_out_shape, weights_shape, score_std_unscaled, score_std_scaled, grad_norm_unscaled, grad_norm_scaled` |
| `outputs/v01/ch04.json` | `rope_relative_max_abs_error, rope_shift_invariance_std, rope_norm_max_abs_error, sinusoidal_abs_max, extrapolation{sinusoidal, learned, rope}, boundary_note` |
| `outputs/v01/ch05.json` | `normalization, parameters{measured_total, formula_main, formula_exact, breakdown, ...}, activation_memory{measured_bytes, estimated_bytes, ratio, ...}, pre_post_ln, boundary_note` |
| `outputs/v01/ch06.json` | `data, model{n_params, param_count_formula, param_breakdown}, training{initial_valid_loss, final_valid_loss, final_train_loss, tokens_per_sec, monitor, ...}, reproducibility{checkpoint_reload_eval_abs_diff, same_seed_20step_rerun_abs_diff}, samples, files{checkpoint, tokenizer}, boundary_note` |
| `outputs/v01/ch07.json` | `assets{checkpoint, tokenizer}, aggregated[7 strategies], samples[], repetition_penalty_probe, greedy_determinism, boundary_note` |
| `outputs/vH/h01_rl_prelim.json` | `bandit{mu,policy,baseline,n_samples,grad_second_moment_no_baseline,grad_second_moment_with_baseline,variance_reduction_ratio,...}, gae{gamma,lambda,rewards,values,deltas,gae0,gae1,gae1_closed_form,gae0_max_error,gae1_max_error}` |
| `outputs/v04/ch04_bandit.json` | `reward_mean, reward_var, arm_mix, G, baseline_type, grad_second_moment, best_arm_prob_last, aggregate{G4_grad_second_moment,G4_reward_mean,G2_grpo_grad_second_moment,G8_grpo_grad_second_moment}, runs[]` |
| `outputs/v04/ch04_rlvr.json` | `pass_rate, pass_rate_initial, sampled_pass_rate, train_pass_rate, train_pass_rate_initial, kl, entropy, length_mean, parse_fail_rate, format_score_mean, G, beta, history{train_acc,test_acc,kl,entropy,length,parse_fail}, parser_check{train,heldout,verifier_diff,sampled_format_rate}` |
| `outputs/v05/ch01.json` | `params, params_M, weights_bytes, kv_cache_bytes, prefill_flops, decode_flops_per_step, mem_read_per_step, prefill_bytes, ai_prefill, ai_decode, ridge_point, bound_prefill, bound_decode, ttft_ms_est, tpot_ms_est, tokens_per_s_est, batch, seq_len_in, seq_len_out, dtype_bytes, bw_gbps, flops_peak_tps, seed, kv_example_fp16_bytes, kv_example_int8_bytes, measured_bw_gbps, measured_flops_tps, bench_bw, bench_matmul, tiny_prefill_measured_ms, est_vs_measured_error, sweep[]` |
| `outputs/v08/ch01.json` | `per_n, mean_overlap_8, mean_overlap_13, group_means{contaminated,near_leak,clean}, flagged, flagged_unique_indices, flagged_count_by_n, benchmark_cards[6], audit_rows[120], boundary_note` |

说明：B1.1 六个新 JSON 均满足 §1.1 顶层字段（`chapter/seed/config/metrics/assertions/runtime_sec`，均有 `figures`）；1.6 另有 `outputs/checkpoints/v01_ch06_minigpt.pt` 与 `v01_ch06_tokenizer.json`，1.2 另有 `outputs/checkpoints/v01_ch02_bpe_large.json`；这些 checkpoint 不属于 Lab JSON，但有独立路径写入对应 JSON 的 `files`/`saved_rules_path`。0.1、8.1 与 4.4 的字段口径保持 B1.0 不变。

### 1.4 图像

- 命名：`plots/vNN_chMM_slug.svg`；4.4 为 `plots/v04_ch04_bandit_reward.svg`、`plots/v04_ch04_rlvr_monitor.svg`；0.1 两张 `plots/v00_ch01_singular_spectrum.svg`、`plots/v00_ch01_lowrank_error.svg`；8.1 为 `plots/v08_ch01_overlap_audit.svg`；B1.1 六张为 `plots/v01_ch01_ngram_ppl.svg`、`v01_ch02_bpe_scan.svg`、`v01_ch04_position_encoding.svg`、`v01_ch04_extrapolation.svg`、`v01_ch05_block_structure.svg`、`v01_ch06_training_curve.svg`、`v01_ch07_strategy_table.svg`（1.4 两张，六章合计 7 张）；B1.2 三张为 `plots/v02_ch01_profile.svg`、`v02_ch02_clean_dedup.svg`、`v02_ch03_mix.svg`；B1.3 三张为 `plots/v02_ch04_objectives.svg`、`v02_ch05_stability.svg`、`v02_ch06_distributed.svg`。
- 写进 JSON 的 `figures` 列表；无图时省略字段。
- 图只呈现实验结果，不在图中嵌入未核验的前沿结论或公开模型排名。

## 2. `frontier/coverage.yaml`

```yaml
policy_version: "v2.3"
default_policy: "required"
b0_scope: ["0.1", "1.3", "4.4", "5.1", "8.1"]
chapters:
  "1.3":
    policy: "required"        # required | exempt
    doc: "docs/samples/v01_ch03_attention.md"
    chapter_class: "A"        # A | B | C | D
    freshness: "STABLE"       # FAST | STABLE | EXEMPT
    last_verified_at: "2026-12-25"
    verified_by: "..."
  "0.1":
    policy: "exempt"
    doc: "..."
    chapter_class: "A"
    freshness: "EXEMPT"
    last_verified_at: "2026-12-25"
    verified_by: "..."
    exemption_reason: "..."   # ≥20 字
    approved_by: "..."
    approved_at: "2026-12-25"
    revisit_on: "2027-06-30"  # 必须晚于 as_of，且 ≤366 天
```

- FAST 章 `last_verified_at` 距检查日 ≤90 天；STABLE ≤180 天；EXEMPT 跳过天数检查但检查 `revisit_on`。
- `--scope all` 要求 67 章全部出现在 `chapters`；B1.3 已登记 17 章（0.1、1.1–1.7、2.1–2.6、4.4、5.1、8.1），所以 `all` 仍预期失败，`coverage_covers_all_67` 的现状是 17/67。
- `b0_scope` 必须保持恰好 5 章（`0.1,1.3,4.4,5.1,8.1`），不得把 1.1/1.2/1.4/1.5/1.6/1.7 加进去。
- 卷 1 分档与 v2.3 的 3 A / 4 B 一致：1.1/1.3/1.4 为 A 类，1.2/1.5/1.6/1.7 为 B 类；freshness 仅 1.6/1.7 为 FAST。
- 章号必须加引号，避免 YAML 把 `1.3` 解析成浮点；lint 会归一化浮点键，但登记时统一写字符串。

## 3. `frontier/anchors.yaml`

```yaml
version: "v2.3"
checked_at: "2026-12-25"
process_checkpoint: "2026-12-25"
lookback_18m_start: "2025-06-25"
lookback_12m_start: "2025-12-25"
chapters:
  "1.3":
    chapter_class: "A"
    anchors:
      - bibkey: "lai2026msa2"          # 必须在 bibliography.bib 中存在且含 frontier 关键词
        title: "..."
        authors: "..."
        published: "2026-12-04"         # 必须在 [D-18m,D]
        venue: "arXiv:2612.07395"
        url: "https://arxiv.org/abs/2612.07395"
        retrieved_at: "2026-12-25"
        evidence_tier: "B"              # A | B | C（A/B/C 合计 ≥2）
        kind: "preprint"                # C 类需 official_report/technical_report/model_card/system_card/official_spec/official_engineering_report/evaluation_report
        status: "争议"                  # 共识 | 争议 | 可能被推翻
        reading: "extension"            # instructor | extension | debate
        relation: "与本章/本节的关系，≥15 字"
        verified_at: "2026-12-25"       # 距检查日 ≤180 天
        verified_by: "..."
```

- 规则：required 章锚点 ≥2；A/B/C 级合计 ≥2；至少 1 条在 12 个月窗口；`extension` ≤2、`debate` ≤1；每章 `bibkey` 唯一且必须出现在对应章文档中；`relation` ≥15 字。
- C 类章（`chapter_class: "C"`）至少 1 条 `evidence_tier: "C"` 且 `kind` 属于允许列表。
- exempt 章 `anchors: []`，用 `excluded_candidates` 记录排除候选（`title/url/reason`）；章文档与卷级 `FRONTIER.md` 都必须出现“本卷无强近作章：X.Y”。
- D 级未核验信息只写进 `FRONTIER.md` 的“观察项（未核验）”，不写进 `anchors.yaml`，不引用为正文结论。

## 4. `frontier/vNN_FRONTIER.md`

每卷必须含 7 个二级标题：`## 版头`、`## 近 18 个月关键进展`、`## 3 个争议`、`## 2 个可能被推翻的判断`、`## 观察项（未核验）`、`## 豁免说明`、`## 本卷学生延伸阅读 3–5 条`。版头须有“上次更新”“下次复核”“版次冻结日 F”。B0 只要求 10 卷文件与结构齐全，样章卷（0/1/4/5/8）的每节内容非空。

## 5. `papers/bibliography.bib`

- 所有 `anchors.yaml` 的 `bibkey` 必须在 BibTeX 中存在，且 `keywords` 含独立 token `frontier`。
- 条目不得含 v2.3 §7.8 的占位词。
- 统一的 BibTeX 是文献唯一事实源；`frontier/` 不另建 `frontier.bib`。
- C 级来源必须有机构、日期与来源类型；厂商自评须在 `note` 写“非同行评审/厂商报告”。

## 6. 确定性、错误与日志

- 库函数遇非法形状/非正参数抛 `ValueError`；测试覆盖边界。
- Lab 必须固定种子并在 `config` 写全超参；同一环境重跑结果允许浮点末位差异，但断言方向应一致。
- 日志保存于 `logs/`：`pytest.txt`、`lint_specs.txt`、`lint_frontier_b0.txt`、`lint_frontier_all_expected_fail.txt`、每章分支日志 `lint_frontier_<章>.txt`；B1.0 七个 Lab 的汇总日志为 `labs_run_b1.txt`（B0 旧日志 `labs_run.txt` 保留作历史）；B1.1 六个 Lab 与关键日志见 `logs/labs_run_b1_1.txt`、`logs/pytest_b1_1.txt`、`logs/lint_frontier_b1_1.txt`、`logs/lint_frontier_all_b1_1_expected_fail.txt` 与 `logs/lint_frontier_<章>_b1_1.txt`；B1.2 三个 Lab 与关键日志见 `logs/labs_run_b1_2.txt`、`logs/pytest_b1_2.txt`、`logs/lint_frontier_b1_2.txt`、`logs/lint_frontier_all_b1_2_expected_fail.txt` 与 `logs/lint_frontier_<章>_b1_2.txt`；B1.3 三个 Lab 与关键日志见 `logs/labs_run_b1_3.txt`、`logs/pytest_b1_3.txt`、`logs/lint_frontier_b1_3.txt`、`logs/lint_frontier_all_b1_3_expected_fail.txt` 与 `logs/lint_frontier_<章>_b1_3.txt`；B1.4 三个 Lab 与关键日志见 `logs/labs_run_b1_4.txt`、`logs/pytest_b1_4.txt`、`logs/lint_frontier_b1_4.txt`、`logs/lint_frontier_all_b1_4_expected_fail.txt` 与 `logs/lint_frontier_<章>_b1_4.txt`。

## 7. B1.2 卷 2 三章新增输出（2.1–2.3）

三个新 JSON 均满足 §1.1 的 `chapter/seed/config/metrics/assertions/runtime_sec` 与 `figures`（各 1 张 SVG）；`seed=42`，`runtime_sec` 为实测墙钟秒数。图路径分别为 `plots/v02_ch01_profile.svg`、`plots/v02_ch02_clean_dedup.svg`、`plots/v02_ch03_mix.svg`。

### 7.1 `outputs/v02/ch01.json`（`lab="profile"`）

- `metrics` 必须键：`n_docs, token_total, token_definition, len_min, len_p25, len_p50, len_p75, len_max, len_mean, domain_share, domain_doc_share, domain_token_counts, domain_doc_counts, lang_share, lang_doc_share, lang_source, quality_flags, domain_token_minus_doc_share, lang_check, data_card, boundary_note`。
- 实测关键值（2026-12-25）：`n_docs=2000`、`token_total=124454`、`len_p25/p50/p75=57/60/68`、`len_mean=62.227`、`domain_share={story:0.364930, code:0.238072, dialogue:0.234062, encyclopedia:0.162936}`、`domain_doc_share={story:0.40, code:0.25, dialogue:0.20, encyclopedia:0.15}`、`lang_share={en:0.943875, zh:0.056125}`、`lang_doc_share={en:0.954500, zh:0.045500}`、`quality_flags={empty_docs:0, too_short_lt5_tokens:0, too_short_rate:0.0}`；5 条断言全部 `passed: true`（`corpus_size_and_tokens`、`shares_sum_to_one`、`length_quantiles_ordered`、`doc_share_differs_from_token_share`、`language_check_consistent`）。
- `data_card` 至少含 `name, created_for, languages, domains, license_note, snapshot_version, known_limits`。

### 7.2 `outputs/v02/ch02.json`（`lab="dedup"`）

- `metrics` 必须键：`removed_rules, n_after_heuristic, n_after_dedup, n_removed_by_dedup, dup_groups, dup_group_samples, near_dup_jaccard, pii_hits, pii_docs, pii_remaining_after_mask, contam_flags, token_before, token_after_pii_mask, token_after_heuristic, token_after_dedup, token_after, boundary_note`。
- 实测关键值（2026-12-25）：`removed_rules={high_symbol_ratio:20, too_short:20, repeated_lines:20}`、`n_after_heuristic=1400`、`n_after_dedup=1320`、`n_removed_by_dedup=80`、`dup_groups=76`、`near_dup_jaccard={min:0.951048951048951, median:0.9765100671140939, max:0.9796511627906976}`、`pii_hits={email:30, phone:30, id:30}`、`pii_docs=30`、`pii_remaining_after_mask=0`、`contam_flags.n_flagged=20`、`contam_flags.bench_items_covered=20`、`contam_flags.false_positive_vs_bench=0`、`token_before=90405`、`token_after_pii_mask=90465`、`token_after_heuristic=87825`、`token_after_dedup=82881`、`token_after=82881`；7 条断言全部通过（`pii_all_masked`、`noise_removed_by_each_rule`、`injected_duplicate_pairs_resolved`、`near_duplicate_jaccard_above_threshold`、`contamination_injected_flagged`、`token_accounting_monotone`、`dedup_groups_nonempty`）。
- `dup_group_samples` 为最多 8 个组的 `{doc_ids, kinds, size}` 抽样；`n_after_dedup = n_after_heuristic - n_removed_by_dedup` 且 `n_removed_by_dedup = sum(size-1)`。

### 7.3 `outputs/v02/ch03.json`（`lab="mix"`）

- `metrics` 必须键：`runs, validation_total_drop, boundary_note`；每个 run 含 `name, weights, allocated_docs, actual_tokens_by_domain, stream_tokens, actual_token_share, repeat_factor, init_val_loss, init_per_domain_loss, train_loss_mean_last_chunk, val_loss, per_domain_loss, runtime_sec`。
- 实测关键值（2026-12-25）：四组 `uniform/story_heavy/code_heavy/dialogue_heavy`；`allocated_docs` 分别为 150/150/150/150、330/90/90/90、90/330/90/90、90/90/330/90；`stream_tokens` 113133/109633/104077/111374；`val_loss` 4.0878/4.0434/4.1951/3.9286；`init_val_loss=6.0311`；`per_domain_loss.uniform={story:4.1047, code:3.8696, dialogue:4.1341, encyclopedia:4.1823}`；三偏重组本领域损失 3.5877/3.4467/3.1957；6 条断言全部通过（`allocation_counts_sum_to_target`、`weight_shift_reflected_in_token_share`、`all_mixes_reduce_validation_loss`、`domain_heavy_lowers_own_domain_loss`、`losses_finite`、`repeat_factor_consistent_with_stream`）。
- `val_loss` 是四领域验证文本拼接后的 token 加权交叉熵（非宏平均）；`repeat_factor` 是“实际消费 token / 该领域候选池唯一 token”，<1 表示覆盖不足而非重复轮次。
- `config` 另含 `mixes`、`unique_tokens_by_domain`、`gpt_config`、`trainer`（`seq_len, batch_size, steps, lr, min_lr, warmup_steps, weight_decay, grad_clip, optimizer, schedule`）。

### 7.4 B1.2 日志与产物计数

- 三个 Lab 的 `runtime_sec` 实测为 0.404 / 20.580 / 20.899 秒；输出 JSON 之外不产生 checkpoint；`outputs/v02/` 下共 3 个 JSON。
- 全库 Lab JSON 16 个、tokenizer/规则 JSON 2 个、checkpoint 1 个；SVG 18 张。


## 8. B1.3 卷 2 三章新增输出（2.4–2.6）

三个新 JSON 均满足 §1.1 的 `chapter/seed/config/metrics/assertions/runtime_sec/figures`；`seed=42`，`runtime_sec` 为实测墙钟秒数。图路径分别为 `plots/v02_ch04_objectives.svg`、`plots/v02_ch05_stability.svg`、`plots/v02_ch06_distributed.svg`。

### 8.1 `outputs/v02/ch04.json`（`lab="objectives"`）

- `metrics` 必须键：`runs`（含 `clm/mlm/fim` 三个子对象）、`clm_loss`、`mlm_loss`、`fim_loss`、`n_targets`（三目标字典）、`pack_mask_check`、`boundary_note`。
- `runs.{clm,mlm,fim}` 每项含 `name, loss_start, loss_end, loss_curve, n_targets, n_positions, valid_target_fraction, batch_size, seq_len, steps, attention, vocab_size`；`n_targets` 顶层摘要为 `{clm:256, mlm:48, fim:72}`；`boundary_note` 说明 MLM mask-only、FIM PSM 与无位置编码隔离等。
- `pack_mask_check` 含 `doc_lengths=[12,16,10]`、`max_len=40`、`n_rows=1`、`n_docs=3`、`n_targets=35`、`cross_visible_pairs=0`、`cross_segment_labels=0`、`leakage_free=True`、`logits_max_abs_diff_vs_unpacked=8.94e-8`、`unmasked_max_abs_diff_vs_unpacked=0.4612`、`detects_unmasked_leakage=True`。
- 实测关键值（2026-12-25）：CLM `5.7304→3.9711`；MLM `5.7345→3.7036`（`valid_target_fraction=0.1875`，20% mask-only，seq=32）；FIM `5.7546→3.5858`（PSM，33-token 样本，P=16/C=9/S=8，`n_positions=264`）；6 条断言全部通过；runtime 4.491s。

### 8.2 `outputs/v02/ch05.json`（`lab="stability"`）

- `metrics` 必须键：`lr_schedule`、`scan`、`loss_curve`、`grad_norm`、`spike_flags`、`clip_applied`、`spike_experiment`、`z_loss_probe`、`boundary_note`。
- `scan`：6 项 `{lr, n_accum, effective_batch, val_init, val_end, val_drop, train_loss_last5_mean, max_grad_norm, mean_grad_norm, n_spikes, spike_steps, clipped_count, runtime_sec}`；`val_init=5.6969`；实测 `lr=1e-3/3e-3/1e-2 × accum=1/4` 的 `val_end` 为 `4.9020/4.7838`、`4.3288/4.2374`、`4.1160/3.9461`；`max_grad_norm` `2.3532/1.1443`、`3.0899/1.5842`、`18.12/1.81`；`n_spikes` `0/0`、`0/1`、`4/0`；`clipped_count` `25/4`、`14/4`、`17/4`；注意 `lr=1e-2,accum=1` 的 val_end 反而最低，不解读为“高 lr 一定发散”。
- `loss_curve`/`grad_norm` 为含 `clip/no_clip` 两个列表与 `bad_step=20` 的完整曲线；`spike_flags.clip={loss_spikes:[20,35], grad_spikes:[20,22,23,35,38], spike_steps:[20,22,23,35,38], n_spikes:5, loss_ratio:1.25, grad_ratio:3.0, min_grad:0.001, window:5, method:"preceding_window_median_threshold"}`；`spike_flags.no_clip={loss_spikes:[20], grad_spikes:[20,35], ...}`。
- `clip_applied`：`clip_run={clip_norm:1.0, clipped_count:21, first_clipped_step:0, pre_clip_norm_at_spike:18.328, post_clip_norm_at_spike:1.0}`；`no_clip_run={clip_norm:1000000.0, clipped_count:0, first_clipped_step:-1, pre_clip_norm_at_spike:18.362, post_clip_norm_at_spike:18.362}`。
- `spike_experiment`：`clip.val_before_bad/after_bad/end=4.4899/4.4792/4.3036`；`no_clip.val_before_bad/after_bad/end=4.4860/4.4810/4.4060`；`runtime_sec≈2.801`。
- `lr_schedule`：`steps=60,warmup=10,eta_max=3e-3,eta_min=3e-4`，含 `cosine/wsd/constant` 三条完整列表与 `phase_summary`；cosine 第 0/9/10/59 步=`0.0003/0.00273/0.003/0.0003`；WSD 第 10..53 步恒 `0.003`、`decay_start=54`、第 59 步 `0.0003`。
- `z_loss_probe`：`{ce:5.6893, z_loss:32.6645, coef:1e-4, ce_plus_coef_z:5.6925}`。
- 6 条断言（`cosine_and_wsd_schedules_end_at_eta_min`、`wsd_has_flat_stable_then_decay`、`effective_batch_grid_covered`、`scan_runs_finite_and_improve_or_flagged`、`injected_spike_detected_in_no_clip_and_clip_suppresses_update`、`z_loss_finite_and_positive`）全部通过；runtime 13.359s。

### 8.3 `outputs/v02/ch06.json`（`lab="distributed"`）

- `metrics` 必须键：`strategy_table`、`memory_breakdown`、`traffic_breakdown`、`ddp_demo`、`boundary_note`。
- `strategy_table` 每行 `{name, parallel, world_size, total_params, memory_gb, static_gb, activation_gb, memory_breakdown_gb, memory_total_gb_recomputed, traffic}`；实测 6 策略：`ddp_dp8` 显存 2.9636、流量 0.4824；`zero1_dp8` 1.5162 / 0.4824；`zero2_dp8` 1.2750 / 0.4824；`zero3_dp8` 1.0568 / 0.7237；`tp4_pp2_dp2` 0.4660 / 0.2641；`tp4_zero3_pp2` 0.3339 / 0.2813（GB，十进制）。
- `memory_breakdown`（`zero3_dp8`）：`total_params=137841408`、`bytes_per_param`、`breakdown_bytes={weight_bytes:34460352, gradient_bytes:34460352, optimizer_state_bytes:137841408, master_weight_bytes:68920704, activation_bytes:758120448, zero3_all_gather_peak_bytes:22973568}`、`static_bytes=275682816`、`total_bytes=1056776832`、`total_gb=1.056776832`、`formulas`、`assumptions`。
- `traffic_breakdown`（`zero3_dp8`）：`gradient_tensor_bytes_per_rank=275682816`、`ring_factor=0.875`、`components_bytes` 8 键，非零 `gradient_reduce_scatter_bytes=param_all_gather_forward_bytes=param_all_gather_backward_bytes=241222464`，`per_rank_total_bytes=723667392`、`per_rank_total_gb=0.723667392`。
- `ddp_demo` 键：`n_procs, world_size, backend, global_batch_size, shard_size_per_rank, input_dim, hidden_dim, output_dim, lr, single_loss, ddp_local_loss_rank0, single_grad_norm, ddp_grad_norm, ddp_grad_max_diff, ddp_update_max_diff, rank_param_max_diff, tolerance, passed, runtime_sec, note`；实测 `n_procs=world_size=2, backend="gloo", global_batch_size=12, shard_size_per_rank=6, single_loss=1.1263, ddp_local_loss_rank0=1.1749, single_grad_norm=0.303843588, ddp_grad_norm=0.303843617, ddp_grad_max_diff=1.490e-08, ddp_update_max_diff=2.980e-08, rank_param_max_diff=0.0, tolerance=1e-6, passed=True, runtime_sec=3.303`；顶层 `timings_sec` 含 `ddp_demo` 等分段。
- 7 条断言全部通过；整 Lab runtime 3.658s。

## 9. B1.4 新增输出（2.7、2.8、3.1）

三个新 JSON 均满足 §1.1 的 `chapter/seed/config/metrics/assertions/runtime_sec/figures`；`seed=42`，`runtime_sec` 为实测墙钟秒数。图路径分别为 `plots/v02_ch07_scaling.svg`、`plots/v02_ch08_longctx.svg`、`plots/v03_ch01_moe.svg`。

### 9.1 `outputs/v02/ch07.json`（`lab="scaling"`）

- `metrics` 必须键：`source_notes, fit_exponents, residual, allocation, extrapolation_range, sensitivity, bootstrap, boundary_note`。
- `source_notes` 必须含 `points_csv, points_count_raw=244, points_used=208, points_excluded=36, exclusion_rule="exclude D/N < 1.0 or D/N > 100.0", exclusion_reason, source_paper, figure, digitization, retrieved_at, l_inf_assumption=1.69, l_inf_source, published_coefficients_csv, published_hoffmann_fit, kaplan_reference_note`；说明点集数字化自 Hoffmann 等（2022）Figure 4（经 Epoch AI arXiv:2404.10102），loss 读数误差约 ±0.01–0.02，`training_tokens=C/(6N)` 类推。
- `fit_exponents` 必须含 `model, l_inf, A, B, alpha, beta, n_points, converged, optimizer, cost, n_starts, rmse, mae, mape, max_abs_error, mean_error, log_rmse, residual_quantiles`；实测（2026-12-25）`A=409.0282, B=410.4390, alpha=0.3394, beta=0.2844, n_points=208, rmse=0.0150, mae=0.0109, mape=0.41%, max_abs_error=0.0717`。
- `residual` 含 `n_points/rmse/mae/mape/log_rmse/max_abs_error/mean_error/residual_quantiles/worst_5/definition`；`definition="residual = predicted_loss - observed_loss on ratio-filtered points"`。
- `allocation` 为 4 个预算项（`1e19/1e21/1e23/1e25`），每项含 `budget_flops, compute_relation, params, tokens, tokens_per_param, predicted_loss, loss_components, exponents, formula, bootstrap_band, within_observed_ranges, extrapolated, neighbor_check`；实测 `1e19→N=0.2680B,D=6.2199B,D/N=23.21,L=2.9271,extrapolated=false`；`1e21→2.1871B/76.2052B/34.84/2.2967/false`；`1e23→17.8510B/933.6554B/52.30/1.9875/true`；`1e25→145.7003B/11.4390T/78.51/1.8359/true`；`bootstrap_band` 各含 `p05/p50/p95/n`。
- `extrapolation_range` 含 `observed_ranges`（`params_min=73,824,700`、`params_max=16,183,300,000`、`tokens_min=1,393,570,000`、`tokens_max=317,754,000,000`、`loss_min=2.07739`、`loss_max=3.40593`、`compute_min≈1.3972e18`、`compute_max≈1.2956e22`）、`criterion`、`first_extrapolated_budget=1e23`、`tested_budgets`、`note`。
- `sensitivity` 含 `all_points_fit`（244 点：`A=54.7973,B=166939.4474,alpha=0.2154,beta=0.5738,rmse=0.0648,mape=1.01%`）、`all_points_allocation`、`refit_vs_published`；`refit_vs_published` 含 `alpha_abs_diff/beta_abs_diff/A_abs_diff/B_abs_diff/published_fit`。
- `bootstrap` 含 `n_boot=30, n_success=30, seed=42, l_inf=1.69, ci, samples, note`；实测 alpha 5–95% `[0.3150,0.3624]`、beta `[0.2714,0.3054]`；`boundary_note` 说明数字化误差、过滤选择与外推边界；6 条断言全部通过；runtime 1.573s。

### 9.2 `outputs/v02/ch08.json`（`lab="long_context"`）

- `metrics` 必须键：`rope_check, interp_mapping, needle_by_position, degradation_note, training, boundary_note`。
- `rope_check` 含 `d_h=16, factor=2.0, positions_base, positions_shifted, norm_preserved_pi_max_abs_diff, norm_preserved_ntk_max_abs_diff, relative_product_shift_invariance_max_abs_diff, relative_product_factor1, relative_product_factor2, pi_changes_relative_angle, note`；实测 `4.768e-7 / 4.768e-7 / 1.431e-6 / 9.1886 / 3.5437 / true`。
- `interp_mapping` 含 `L_train=64, L_target=512, compression_factor=0.125, mapped_first=0.0, mapped_last=63.875, max_gap=0.125, min_gap=0.125, monotone_increasing=true, samples, formula="mapped_pos = pos * L_train / L_target"`。
- `needle_by_position` 含 `train_length=64, eval_lengths=[64,128,256,384,512], positions=[0.05,0.25,0.5,0.75,0.95], digits_tested, shots_per_cell=10, original, interpolated, mean_by_length, accuracy_definition`；`original/interpolated` 按长度给 5 个位置准确率列表；实测 `mean_by_length.original={64:1.00,128:1.00,256:0.96,384:0.44,512:0.36}`、`interpolated` 全 1.00；512 原始按位置 `[0.5,0.2,0.2,0.2,0.7]`、PI 全 1.00。
- `training` 含 `steps=1200, batch_size=24, train_length=64, optimizer="AdamW(lr=3e-3, wd=0.01)", objective="last-position next-char cross entropy", final_loss, first_logged_loss, log_every=100, n_params=84928`；实测 `first_logged_loss=3.8058, final_loss=2.043e-4`；模型字符词表 42（lab 的 `CHARS` 42 字符）。`degradation_note` 与 `boundary_note` 限定这是合成 passkey 探针；5 条断言全部通过；runtime 27.952s。

### 9.3 `outputs/v03/ch01.json`（`lab="moe"`）

- `metrics` 必须键：`scan, experts_used, entropy, capacity_overflow, active_params, total_params, headline, balanced_vs_unbalanced, component_checks, param_formula, stress_router_note, boundary_note`。
- `scan` 为 4 项（E=4/8 × k=1/2），每项含 `num_experts, top_k, experts_used, experts_used_raw, entropy, router_entropy_normalized, capacity_overflow, overflow_tokens, overflow_rate, capacity, kept_assignments, dropped_assignments, active_params, total_params, active_ratio, load_balance_loss, utilization, tokens_per_expert_raw, tokens_per_expert_kept, output_shape, finite_output`；实测（偏斜压力路由器，`capacity_factor=1.0`，80 tokens）`(4,1): used=2, entropy=0.500, overflow=128, overflow_tokens=128, active=98,816, total=393,728, L_aux=1.1169, cap=64`；`(4,2): 4/0.9979/36/18/197,120/393,728/1.0080/cap=128`；`(8,1): 2/0.3333/192/192/99,328/787,456/1.2621/cap=32`；`(8,2): 4/0.6667/256/128/197,632/787,456/1.0921/cap=64`；`headline` 为 `(8,2)` 的摘要。
- `balanced_vs_unbalanced` 含 `unbalanced` 与 `balanced` 两对象，各有 `aux_weight, steps=120, reconstruction_mse, mean_load_balance_loss, layers, mean_entropy, mean_utilization_std, reconstruction_curve, balance_curve`；实测 `aux_weight=0`：`MSE=6.19e-5, L_aux=1.0309, entropy=0.9604, util_std=0.0804`，两层利用率 `[0.264,0.266,0.137,0.334]`/`[0.139,0.195,0.295,0.371]`；`aux_weight=0.05`：`MSE=2.42e-4, L_aux=0.9958, entropy=0.9999, util_std=0.0025`，两层接近 `[0.25×4]`/`[0.242,0.250,0.252,0.256]`；`layers` 每项含 `utilization` 与相关统计。
- `component_checks` 含 `route_weight_row_sum_max_abs_dev, route_matches_softmax_over_selected_topk_max_abs_diff, route_vs_full_softmax_max_abs_diff, mask_each_row_selects_exactly_k, capacity_mask_per_expert_le_capacity, capacity_mask_total_accepted, capacity_mask_expected_total, uniform_load_balance_loss=1.0, collapsed_load_balance_loss=4.0`；`param_formula` 给出 `router_params, per_expert_params, total_params, active_params, note`；`active_params` 是单 token 前向的 MoE 层参数，不含 attention/embedding/其他层；6 条断言全部通过；runtime 6.145s。

### 9.4 B1.4 日志与计数

- 三个 Lab 的 `runtime_sec` 实测为 1.573 / 27.952 / 6.145 秒；输出 JSON 之外不产生 checkpoint。
- 全库 `outputs/` 下共 24 个 JSON：22 个 Lab JSON（0.1、1.1–1.7、2.1–2.8、3.1、4.4 双 Lab、5.1、8.1、H.1 共 22 个）+ 2 个 tokenizer/规则 JSON（`v01_ch02_bpe_large.json`、`v01_ch06_tokenizer.json`）；另有 1 个 checkpoint（`v01_ch06_minigpt.pt`）；SVG 24 张。


## 10. B1.5 / B1.6 新增输出（3.2–3.6 与卷 3 项目）

五个新 JSON 均满足 §1.1 顶层 `chapter/seed/config/metrics/assertions/runtime_sec/figures`；`seed=42`，`runtime_sec` 为实测墙钟秒数。图路径分别为 `plots/v03_ch02_attention_variants.svg`、`plots/v03_ch03_flash_attention.svg`、`plots/v03_ch04_quantization.svg`、`plots/v03_ch05_distill_prune.svg`、`plots/v03_ch06_roofline.svg`。卷 3 项目的 `results.json` 在 `projects/v03_7b_design/` 下，使用 `project/seed/...` 顶层，不是 Lab JSON。

### 10.1 `outputs/v03/ch02.json`（`lab="attention_variants"`）

- `metrics` 必须键：`kv_bytes, kv_compression_ratio, cosine_to_mha, max_abs_err, headline_scheme, mha_kv_bytes, gqa_kv_bytes, gqa_kv_compression_ratio, gqa_cosine_to_mha, mla_rank_scan, schemes, formula_checks, boundary_note`。
- `config`：`batch=4, seq_len=128, d_model=128, n_heads=8, d_head=16, bytes_per_element=2, gqa_kv_heads=[4,2,1], mla_ranks=[8,16,32,64,128], headline_mla_rank=64, causal, reference, gqa_construction, mla_construction`。
- 实测（2026-12-25 冻结）：`mha_kv_bytes=262144`；`gqa_kv_bytes={GQA-g4:131072, GQA-g2:65536, MQA:32768}`、`gqa_kv_compression_ratio={0.5,0.25,0.125}`、`gqa_cosine_to_mha={0.585462749,0.393451571,0.288541555}`；headline MLA-r64：`kv_bytes=65536`、`kv_compression_ratio=0.25`、`cosine_to_mha=0.843596578`、`max_abs_err=1.36147833`。`mla_rank_scan` 为 5 项（r=8/16/32/64/128），`kv_bytes=8192/16384/32768/65536/131072`，`cosine_to_mha=0.341/0.470/0.637/0.844/1.000`（r128 满秩 cos=1.0、latent cache 为 MHA 的 0.5）。
- 6 条断言（`all_schemes_shapes_finite`、`gqa_mqa_kv_bytes_match_formula`、`gqa_mqa_compression_ratio_equals_kv_head_fraction`、`mla_kv_bytes_scale_with_rank`、`mla_full_rank_reconstructs_mha`、`mla_error_decreases_with_rank`）全部通过；runtime 0.810s。`boundary_note` 说明 GQA 分组平均/MLA 截断 SVD 是未训练数值对照，不代表训练后质量，MLA 不含 decoupled RoPE key/对齐。

### 10.2 `outputs/v03/ch03.json`（`lab="flash_attention"`）

- `metrics` 必须键：`max_abs_err, cosine, io_bytes_naive, io_bytes_tiled, io_reduction_ratio, tile_sizes, headline_tile, online_vs_two_pass_max_abs_diff, global_reference, tile_scan, boundary_note`。
- `config`：`batch=2, n_heads=4, seq_len=64, d_head=16, dtype="float32", dtype_bytes=4, causal=true, tile_sizes=[4,8,16,32,64], headline_tile=16, io_scope="B*H heads, one layer; HBM virtual bytes", module`。
- 实测：`max_abs_err=4.76837158e-7`、`cosine=1.0`；`online_vs_two_pass_max_abs_diff=1.78813934e-7`（tile16；全 tile 最大 2.38418579e-7）；headline `io_bytes_naive=655360`、`io_bytes_tiled=327680`、`io_reduction_ratio=2.0`，`naive_score_traffic_bytes=524288`、`tiled_kv_read_bytes=262144`、四件 `q/k/v/out` 各 32768；`global_reference.attn_row_sum_max_abs_dev=2.38418579e-7`。
- `tile_scan` 为 5 项（tile=4/8/16/32/64，n_tiles=16/8/4/2/1），每项含 `online{max_abs_err,cosine,mean_abs_err,relative_l2_err,finite,shape}`、`two_pass{...}`、`online_vs_two_pass_max_abs_diff`、`io_bytes_naive=655360`、`io_bytes_tiled=1114112/589824/327680/196608/131072`、`io_reduction_ratio=0.588/1.111/2.0/3.333/5.0`；tile=4/8 反超是虚拟 IO 模型边界（K/V 重读超过 score 往返），不是 GPU 实测。
- 6 条断言（`tiled_matches_global_softmax`、`online_and_two_pass_equivalent`、`tiled_io_below_naive_for_tile_ge_16`、`tiled_io_decreases_with_tile`、`full_tile_minimum_io_matches_formula`、`all_outputs_finite_and_invalid_tile_rejected`）全部通过；runtime 0.942s。`boundary_note` 说明不跑 CUDA/Triton、不测 GPU 时延、`count_io` 不折半因果三角、不计 SRAM/框架开销。

### 10.3 `outputs/v03/ch04.json`（`lab="quantization"`）

- `metrics` 必须键：`bits, group_size, mse, cosine, bytes_ratio, gptq_residual_mse, naive_residual_mse, gptq_residual_cosine, gptq_weight_mse, naive_weight_mse, int8, scan, gptq, boundary_note`。
- `config`：`out_features=256, in_features=256, n_cal=256, n_test=256, group_sizes=[32,64,128,256], bits_scan=[8,4], headline_bits=4, headline_group_size=64, sym_headline=true, damp=0.01`。
- 实测：headline 4-bit sym group64 `mse=0.0116183506`、`cosine=0.9942981601`、`bytes_ratio=0.25`；`int8={group_size:256,mse:4.85463e-5,cosine:0.9999759,bytes_ratio:0.5,output_mse:0.18809}`；`scan` 10 项（bits 8/4 × group 32/64/128/256 × sym/asym，bits=8 仅 group256 两 sym），每项 `bits,group_size,sym,bytes_ratio,mse,cosine,max_abs_err,output_mse,output_cosine,finite`。
- GPTQ：顶层 `gptq_residual_mse=1.583015919`、`naive_residual_mse=44.82523346`、`gptq_residual_cosine=0.99979317`、`gptq_weight_mse=0.0170913860`、`naive_weight_mse=0.0116183506` 均为 **structured calibration + 独立 X_test** 口径；`metrics.gptq` 含 `random_calibration`（`gptq_output_mse=109.7583847`、`naive_output_mse=44.82523346`、`gptq_output_cosine=0.9859184`、权重 MSE 0.01709139/0.01161835）、`structured_calibration`（`gptq_output_mse=1.583015919`、`naive 44.82523346`、`gptq_output_cosine=0.99979317`、`gptq_output_max_abs_err=6.914722`、权重 MSE 同上）、`calibration_definition{random:"X ~ N(0,1), [256,256], seed=42", structured:"X = Z @ V, Z~N(0,1) [256,16], V~N(0,1) [16,256], rank 16 shared subspace, seed=49", test:"X_test = Z_test @ V from the same rank-16 subspace as structured calibration"}`、`note`。顶层 `gptq_weight_mse`/`naive_weight_mse` 必须等于 structured 的对应字段（E23），不得用 random 的权重 MSE 冒充。
- 6 条断言（`quantized_tensors_finite_and_shapes_match`、`int8_beats_int4_on_weight_reconstruction`、`smaller_group_no_worse_than_larger_group`、`gptq_reduces_test_output_residual_vs_naive_random_cal`（注意历史命名带 random_cal，实际比较的是 structured 校准口径，见 E23）、`calibration_distribution_changes_gptq_residual`、`invalid_inputs_rejected`）全部通过；runtime 0.415s。`boundary_note` 说明 weight-only 仿真、q 为 int32 概念整数、无打包/整数 kernel、GPTQ 非 bit-exact、无 act-order。

### 10.4 `outputs/v03/ch05.json`（`lab="distill_prune"`）

- `metrics` 必须键：`student_loss, distill_loss, pruned_ratio, recovered_loss, teacher_loss, loss_before_prune, loss_after_prune, params_before, params_after, teacher_params, student_params, head_prune, ffn_prune, curves, boundary_note`。
- `config`：`vocab_size=32, n_modes=4, block=24, seq_len=24, batch=16, n_train_tokens=8000, n_valid_tokens=1600, teacher={n_layer:2,d_model:64,n_head:4,d_ff:128,...}, student={n_layer:1,d_model:32,n_head:4,d_ff:64,...}, teacher_steps=160, student_steps=160, recovery_steps=60, lr_teacher_student=0.003, lr_recovery=0.001, temperature, alpha, head_prune_ratio=0.25, ffn_prune_ratio=0.25, prune_criterion="magnitude"`。
- 实测：`teacher_loss=0.113139795`、`student_loss=0.135813869`、`distill_loss=0.114153931`；`loss_before_prune=0.114153931`、`loss_after_prune=0.130548022`、`recovered_loss=0.114991918`；`teacher_params=84288`、`student_params=11360`、`params_before=11360`、`params_after=8800`、`pruned_ratio=0.225352113`（总参数下降比例，低于名义 25%）。
- `head_prune={requested:0.25, heads_before:4, heads_after:3, layers:[{layer,heads_before,heads_after,kept_heads:[1,2,3],pruned_heads:[0]}]}`；`ffn_prune={requested:0.25, channels_before:64, channels_after:48, layers:[... len(kept_channels)=48, 16 pruned]}`；`curves` 含 `teacher/supervised_student/distilled_student/recovered_student` 四组 `{step,val_ce}` 列表，末值等于对应 loss 字段。
- 6 条断言（`teacher_beats_supervised_student`、`distillation_improves_student_val_ce`、`structured_pruning_reduces_parameters_and_dimensions`、`pruning_hurts_before_recovery`、`distillation_recovery_recovers_loss`、`recovered_model_runs_forward`）全部通过；runtime 8.622s。`boundary_note` 说明合成模式记忆任务、单 seed、非真实 LLM 预测；`pruned_ratio` 为总参数比例；结构化维度裁剪。

### 10.5 `outputs/v03/ch06.json`（`lab="roofline_mfu"`）

- `metrics` 必须键：`ai, bound, mfu, est_time_s, mem_weights, mem_activations, mem_weights_MB, mem_activations_MB, headline_train, training_configs, decode_sweep, decode_b1, decode_b64, decode_b128, ridge_point, boundary_note, formula_notes`。
- `config`：`vocab_size=32000, d_model=768, n_layer=12, n_head=12, d_ff=3072, max_seq_len=1024, dtype_bytes=2, params=137822976, train_configs=[(1,128),(1,1024),(8,512),(32,1024),(64,1024)], headline_train=(8,512), decode_batches=[1,2,4,8,16,32,64,128], decode_context=64, cpu_bench`。
- `hardware`（顶层，非 metrics）：`source, bw_gbps_peak=9.2339906, bw_gbps_median=8.6233852, peak_tflops=0.1793664, median_tflops=0.0476896, bw_bytes_per_s=9.2339906e9, peak_flops=1.793664e11, ridge_point=19.4245815, cpu_bench_raw, measured_matmul_mfu_median_over_peak=0.2658783`；重跑可能因共享主机噪声变化，正文与报告必须引用最后一次输出（本次 2026-12-25 重跑值已同步正文与报告）。
- 训练 headline：`ai=1338.33863198`、`bound="compute"`、`mfu=1.0`、`est_time_s=20.17694294`、`mem_weights=275645952`（275.645952 MB）、`mem_activations=2428502016`（2428.502016 MB）；`training_configs` 5 项，每项 `batch,seq_len,ai,bound,ridge_point,mfu,est_time_s,train_flops,bytes_moved,mem_weights_bytes,mem_activations_bytes,flops_per_token,compute_time_s,memory_time_s`；5 项全部 compute-bound，AI=319.105/931.302/1338.339/1255.648/1262.741，est_time=0.60022/5.36750/20.17694/171.75988/343.51975s。
- `decode_sweep` 8 项（batch 1..128，context=64），每项 `batch,context_len,ai,bound,mfu,est_time_s,decode_flops,mem_weights_bytes,mem_kv_bytes,bytes_moved,ridge_point`；AI=0.9915/1.9663/3.8676/7.4873/14.0728/25.1199/41.3494/61.0812，前 5 项 memory（MFU<1）、后 3 项 compute（MFU=1）；B1 `mem_kv_bytes=2359296`、B16=37748736、B32=75497472、B64=150994944、B128=301989888；est_time_s=0.03011/0.03036/0.03087/0.03190/0.03394/0.04918/0.09835/0.19671s。`decode_b1/decode_b64/decode_b128` 是同一批扫描的重复引用；顶层 `mfu` 是可达上界非实测 MFU。
- 6 条断言（`cpu_bench_positive_and_consistent`、`roofline_ridge_and_side_classification`、`headline_training_estimate_matches_closed_form`、`decode_batch_sweep_crosses_ridge`、`memory_closed_forms`、`invalid_inputs_rejected`）全部通过；runtime 0.121s。

### 10.6 卷 3 项目 `projects/v03_7b_design/results.json`

- 顶层 `project="vol03_7b_design", seed=42, reference_hardware, model, training, memory, inference, design_choices, assertions, runtime_sec`；9 条断言全通过。`reference_hardware` 是 A100-80GB 级假设（`peak_flops=312e12, bw_bytes_per_s=2039e9, hbm_bytes=80e9, ridge_point=153.016, note`），**非本机实测**。
- `model`：`n_layer=32,d_model=4096,n_head=32,d_head=128,d_ff=12288,vocab_size=32000,max_seq_len=32768,tie_embeddings=true,params=7110397952,weights_fp16_gb=14.2208,tokens_per_param_at_1t=140.639`。
- `training`：`tokens=1e12, micro_batch=1, seq_len=4096, micro_steps=244140625, global_batch_tokens=1048576, grad_accum=256, micro_step{...AI 2868.32, compute-bound, mfu 1.0, compute_time 0.64466, memory_time 0.03439, est_time 0.64466...}, total_train_flops=4.91048e22, gpu_years_at_peak=4.9873, gpu_years_at_40pct_mfu=12.4683, gpu_years_at_35pct_mfu=14.2494, cluster_gpus=1024, days_on_cluster_at_40pct_mfu=4.4473, days_on_cluster_at_35pct_mfu=5.0826, token_scenarios`（200B/1T/2T → 0.889/4.447/8.895 天).
- `memory`：`activation_full_bytes=55901683712 (55.90GB), activation_recompute_bytes=13975420928 (13.98GB), activation_recompute_no_attention_score_bytes=5385486336 (5.39GB), optimizer_grad_states_bytes=113766367232 (113.77GB), unsharded_full_gb=183.89, unsharded_recomp_gb=141.96, fsdp_shards=8, fsdp_state_per_gpu_gb=15.9984, fsdp_total_per_gpu_recompute_gb=29.9738, fsdp_total_per_gpu_flash_recompute_gb=21.3839`。
- `inference`：`headline_context=8192, variants_8k, batch_curves, context_scan, decode_step_estimate_check_b1_8k, note`。`variants_8k`：MHA `kv_per_sequence_gb=4.295, max_batch_fit_80gb=14, reduction 1.0`；GQA-g4 `0.5369, 118, 8.0`；MLA-r512 `0.2684, 237, 16.0`；MLA-r512+RoPE64 `0.302, 211, 14.222`。`batch_curves` 每布局含 B=1/16/64 行（`kv_per_sequence_bytes, kv_total_bytes, kv_total_gb, bytes_moved, bytes_gb, decode_flops, decode_flops_attention_aware, attention_flop_share, ai, bound, attainable_mfu, compute_time_s, memory_time_s, est_time_s, aggregate_tokens_per_s`）；B64 步时 MHA 141.785ms（放不下）、GQA 23.826ms、MLA 15.400ms、MLA+RoPE64 16.453ms；所有变体 B≤64/8K 均 memory-bound（max AI 28.984<153.016）。`decode_step_estimate_check_b1_8k` 与 MHA B1 行一致。
- 报告与复核：`REPORT.md`（≤2 页，含配置/训练/显存/推理/边界）、`REVIEW.md`（rubric 自检 95/100，明确“同一执行者、非独立第三方评审”）、`figure.svg`（左/右两栏 KV 与步时）。项目输出不写入 `outputs/`，由 `tests/test_b16_components.py::test_vol3_project_outputs_report_and_assertions` 校验。

<!-- FINAL_B25 -->
## 11. B2–B25 全库输出索引与最终契约

正式章节 Lab JSON 共 **68** 个（含 4.4 双 Lab），`assertions` 合计 **331** 条；另有 `outputs/vH/h01_rl_prelim.json`、`outputs/vH/h02_stats_prelim.json`、`outputs/vApp/appendices.json` 与 10 个卷项目输出。

| 卷 | JSON 数 | 断言数 | 顶层键（并集） |
|---|---|---|---|
| 0 | 6 | 25 | V, assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 1 | 7 | 49 | assertions, chapter, config, figures, metrics, runtime_sec, seed |
| 2 | 8 | 48 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed, timings_sec |
| 3 | 6 | 36 | assertions, chapter, config, figures, hardware, lab, metrics, runtime_sec, seed |
| 4 | 9 | 39 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 5 | 6 | 28 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 6 | 7 | 28 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 7 | 6 | 24 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 8 | 7 | 30 | assertions, chapter, config, figures, lab, metrics, runtime_sec, seed |
| 9 | 6 | 24 | ablation, artifacts, assertions, cards, category_stats, chapter, config, effect_size_ci, failure_breakdown, failure_rate, falsifiable_questions, feature_importance, figures, lab, limitations, metrics, metrics_after, metrics_before, n_candidates_total, next_review_due, pass_at_1, pass_at_10, pass_at_k_checks, per_problem, probes, reference_verification, repro, repro_checklist, review_date, robustness_gap, runtime_sec, seed, self_review, self_review_probe, sequence_signal, status_summary, tool_trace, top_features, uncertain, unit_cases, validation_probes, verified, verified_rate, wrong |

### 11.1 10 个卷末项目输出

| 卷 | 输出 | rubric | score |
|---|---|---|---|
| 0 | `outputs/v00/project.json` | 5/5 | 1.0 |
| 1 | `outputs/v01/project.json` | 5/5 | 1.0 |
| 2 | `outputs/v02/project.json` | 5/5 | 1.0 |
| 3 | `projects/v03_7b_design/results.json` | 9/9 | 1.0 |
| 4 | `outputs/v04/project.json` | 5/5 | 1.0 |
| 5 | `outputs/v05/project.json` | 5/5 | 1.0 |
| 6 | `outputs/v06/project.json` | 5/5 | 1.0 |
| 7 | `outputs/v07/project.json` | 5/5 | 1.0 |
| 8 | `outputs/v08/project.json` | 5/5 | 1.0 |
| 9 | `outputs/v09/project.json` | 5/5 | 1.0 |

### 11.2 附录与先修输出

- `outputs/vH/h01_rl_prelim.json`：H.1 RL 前置（REINFORCE 方差/GAE 手算）。
- `outputs/vH/h02_stats_prelim.json`：H.2 概率统计（Wald vs Wilson 覆盖率、Hypergeom pass@k 无偏性、样本量），4/4 断言。
- `outputs/vApp/appendices.json`：附录 A–I 生成元数据（67 章、619 习题、134 锚点、133 唯一作品/133 唯一 bibkey、0 重复 bibkey、静态附录 I 20 题），8/8 断言。
- `outputs/v09/repro/` 与 `outputs/v09/project/repro/`：最小复现包（README、run_repro.py、repro.sh、environment.txt、seeds.json、metrics.json、review_self_assessment.md、manifest.json）。

### 11.3 契约红线

- 每个正式章 JSON 必含 `chapter/seed/config/metrics/assertions/runtime_sec`（可加 `figures` 等）；断言项固定 `{name, expected, actual, passed}`。
- `runtime_sec` 为全章 Lab 单次实测秒数；9.3/9.6 约 25–35s，其余通常 <10s；重跑波动不改正文断言，除非超出容差并记录 ERRATA。
- 所有项目输出可由 `python -m projects.<name>.run_project`（卷 0 为 `python -m labs.v0.project_mlp`）重生成；只读本章已有 JSON 的项目不重复跑长 Lab。
- `plots/` 只允许 matplotlib 生成的 SVG；每图必须在章正文或项目报告中被引用。


## 12. B41 新增门禁与前沿台账输出

| 输出 | schema | 关键字段与说明 |
|---|---|---|
| `outputs/vApp/b41_anchor_probes.json` | `llmbook.anchor_probes.v1`（lab=`b41_anchor_probes`） | 8 条锚点、24/24 断言、seed=41；每条探针含 `chapter/kind/data/metrics/assertions/boundary`；仅机制切面，不含 GPU/集群实测 |
| `frontier/anchor_triage.yaml` | `llmbook.anchor_triage.v1` | 覆盖 111 个唯一 bibkey（按章 112 行）；类别 `cpu_probe_candidate` / `needs_domain_data` / `needs_hardware_or_cluster` / `survey_or_position`；每条含 chapter、anchor_id、category、title、next_step |
| `outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md` | `llmbook.anchor_verification_levels.v2` | B49 合并 B37+B41–B49 探针源；134 条锚点 = 82 行/81 唯一已进 Lab（80 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`，`velasco2026ttcgame` 跨 4.5/9.5 两行）+ 52 `literature_anchor_not_in_lab`（52 个唯一 bibkey）；任一文献锚点缺分诊会 `SystemExit`；`triage_counts` 为 `needs_domain_data=32`、`needs_hardware_or_cluster=15`、`survey_or_position=5`；`domain_data_triage_counts` 当前为 `public_small_probe=0`、`needs_open_model=20`、`needs_private_or_large=12` |
| `outputs/vApp/anchor_priority.json`、`frontier/ANCHOR_PRIORITY.md` | `llmbook.anchor_priority.v1` | 剩余 0 行 CPU 候选：B45 补完全部 CPU 候选，B46/B47/B48/B49 分别将 3 条/1 条/1 条/1 条领域数据锚点移入已进 Lab，`priority_counts` 全 0；剩余 52 条文献锚点为 32 需领域数据（三档 0/20/12）+ 15 需硬件/集群 + 5 综述/立场；由 `tools/build_anchor_priority.py` 从等级台账机械推导 |
| `frontier/readings_manifest.yaml`、`outputs/vApp/audit_readings.json` | `llmbook.readings_manifest.v1`、`llmbook.audit_readings.v1` | B45 扩到 101 条正文读数/67 章（全书每章至少 1 条）从 JSON 复算核对 + 18 条旧值黑名单；输出 `checks`/`stale_checks`/`failed`/`all_ok`；只覆盖已登记条目，不是全库数字自动证明 |
| `outputs/vApp/wikitext_sample_audit.json` | `llmbook.wikitext_sample_audit.v1` | 固定 200 段（149,290 字符）、五类启发式计数、`all_ok` 与边界说明；仅正则/词干统计，不是人工审读或法务合规审核 |

- 红线：B41 的门禁是“登记覆盖”而非“全库证明”；新增章节读数需补 `readings_manifest.yaml`，新增文献锚点需补 `anchor_triage.yaml`，否则相应脚本/测试报错。


## 13. B42 新增前沿锚点探针（历史批次）

- `labs/frontier/b42_anchor_probes.py` → `outputs/vApp/b42_anchor_probes.json`
- schema：`llmbook.anchor_probes.v1`（`lab=b42_anchor_probes`，`seed=42`）
- 内容：12 条 B41 剩余 CPU 候选锚点各 1 个 CPU 最小机制探针，共 36/36 断言；每条含 `chapter/anchor_id/kind/data/metrics/assertions/boundary`。
- 覆盖章节：0.3、1.1、2.3、3.1、4.3、4.4、5.2、5.4、6.5、7.3、8.1、9.3。
- 台账同步（B42 当时口径）：`tools/build_anchor_levels.py` 合并 B37+B41+B42，输出 34/134 已进 Lab（32 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 100 `literature_anchor_not_in_lab`（42 行/41 个唯一 CPU 候选、38 需领域数据、15 需硬件/集群、5 综述/立场）；B44 已继续更新为 61 行/60 唯一、73 条剩余。
- 边界：只验证机制切面，不是论文全量实验复现；B42 的 12 条 CPU 探针均为确定性合成/解析小样本，不含 GPU/集群/通信实测。

## 14. B43 新增前沿锚点探针、读数扩面与优先级表

- `labs/frontier/b43_anchor_probes.py` → `outputs/vApp/b43_anchor_probes.json`
- schema：`llmbook.anchor_probes.v1`（`lab=b43_anchor_probes`，`seed=43`）
- 内容：12 条 B42 剩余 CPU 候选锚点各 1 个 CPU 最小机制探针，共 36/36 断言；每条含 `chapter/anchor_id/kind/data/metrics/assertions/boundary`。
- 覆盖锚点：0.6 `mahapatra2026gradient`、1.1 `das2026tree`、1.3 `kubicek2026lsa`、1.7 `zenn2026likely`、3.4 `zhao2026calibrationforward`、4.2 `viswanathan2026discretizing`、4.2 `jin2026drto`、4.5 `velasco2026ttcgame`（9.5 复用）、4.7 `zhang2026hybridlora`、4.8 `ba2026synthselect`、8.3 `sargent2026pprank`、9.1 `cortes2026deferral`。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41+B42+B43，输出 47 行/46 唯一已进 Lab（45 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 87 条 `literature_anchor_not_in_lab`（87 个唯一 bibkey）；`frontier/ANCHOR_TRIAGE.md` 仅列剩余 87 行；`triage_counts` 为 cpu 29、domain 38、hardware 15、survey 5。
- 优先级表：`tools/build_anchor_priority.py` → `outputs/vApp/anchor_priority.json` 与 `frontier/ANCHOR_PRIORITY.md`；29 行/23 章，P0 15（整章尚无锚点进 Lab）、P1 13、P2 1（`zhou2026servingoptim` 服务/立场类例外）。
- 读数扩面：`frontier/readings_manifest.yaml` 增加 15 条（0.2/0.4/1.1/1.5/2.1/2.2/3.1/4.2/4.5/4.6/5.2/6.1/7.1/8.3/9.1）到 65 条/31 章；`audit_readings.py` 65/65、旧值 18/18 通过；`revision: B43`。
- 边界：只验证机制切面，不是论文全量实验复现；B43 的 12 条 CPU 探针均为确定性合成/解析小样本，不含 GPU/集群/通信实测；优先级 P0/P1/P2 只按覆盖缺口机械推导，不代表论文重要性。


## 15. B44 新增 P0 前沿锚点探针、读数再扩面与剩余优先级

- `labs/frontier/b44_anchor_probes.py` → `outputs/vApp/b44_anchor_probes.json`
- schema：`llmbook.anchor_probes.v1`（`lab=b44_anchor_probes`，`seed=44`）
- 内容：14 条 B43 剩余 P0 CPU 候选锚点各 1 个 CPU 最小机制探针，共 42/42 断言（每条 3 项），除 `runtime_sec` 外 fresh-vs-fresh 一致；每条含 `chapter/anchor_id/kind/data/metrics/assertions/boundary`。
- 覆盖锚点：0.2 `phan2026klbounds`、0.2 `shinnick2026beyondppl`、0.4 `zhang2026precisionlaws`、0.4 `tang2025quantconv`、0.5 `kim2026iam`、1.5 `kanavalau2026tapernorm`、1.5 `trochelmann2026kitenorm`、1.6 `joseph2026minigpt`、1.6 `teke2026ufakzeka`、4.6 `roth2026hackenv`、4.6 `khalifa2026countdown`、6.6 `bellibatlu2026audit`、8.6 `gaucher2026robustmia`、9.4 `xu2025patternaware`；P0 中仅 `lovig2026decoupled`（AMP 状态演化）未做，保留在候选中。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41+B42+B43+B44，输出 61 行/60 唯一已进 Lab（59 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 73 条 `literature_anchor_not_in_lab`（73 个唯一 bibkey）；`frontier/ANCHOR_TRIAGE.md` 仅列剩余 73 行；`triage_counts` 为 cpu 15、domain 38、hardware 15、survey 5。
- 优先级表：`tools/build_anchor_priority.py` → `outputs/vApp/anchor_priority.json` 与 `frontier/ANCHOR_PRIORITY.md`；15 行/15 章，P0 0、P1 14、P2 1（`zhou2026servingoptim` 服务/立场类例外）；`lovig2026decoupled` 因所在 0.5 章已有 1 条进 Lab 而归 P1。
- 读数扩面：`frontier/readings_manifest.yaml` 增加 18 条（0.1/0.3/0.5/0.6/1.2/1.3/1.4/1.6/1.7/2.3/3.6/4.3/4.8/5.1/6.3/7.2/8.1/8.5）到 83 条/49 章；`audit_readings.py` 83/83、旧值 18/18 通过；`revision: B44`。
- 边界：只验证机制切面，不是论文全量实验复现；B44 的 14 条 CPU 探针均为确定性合成/解析/玩具模型，不含 GPU/集群/通信实测；优先级 P0/P1/P2 只按覆盖缺口机械推导，不代表论文重要性。


## 16. B45 补完剩余 15 条 CPU 候选并实现全书读数覆盖

- `labs/frontier/b45_anchor_probes.py` → `outputs/vApp/b45_anchor_probes.json`
- schema：`llmbook.anchor_probes.v1`（`lab=b45_anchor_probes`，`seed=45`）
- 内容：15 条 B44 剩余 CPU 候选锚点（14 P1 + 1 P2）各 1 个 CPU 最小机制探针，共 45/45 断言（每条 3 项），运行约 0.08s，除 `runtime_sec` 外 fresh-vs-fresh 一致；每条含 `chapter/anchor_id/kind/data/metrics/assertions/boundary`。
- 覆盖锚点：0.3 `chooi2025dpadamw`（DP-AdamW 解耦衰减/噪声敏感偏差修正）、0.5 `lovig2026decoupled`（阻尼 AMP 状态演化）、0.6 `zhang2026backpropoptimal`（合成梯度反馈与样本效率交叉点）、1.2 `alqahtani2026tokenizers`（英语 BPE 不压缩中文/emoji）、1.4 `zhu2026rirope`（稀疏注意力 RoPE 重索引）、2.2 `spiesberger2026softcontam`（软污染与概念近邻基准）、4.3 `ji2026tlrsdpo`（TLRS-DPO token 风险份额）、4.4 `zhang2026conspo`（对比 RLVR 与 GRPO clip 饱和）、4.5 `zuo2026adaptive`（自适应 TTC 预算分配与演示演化）、4.7 `zhang2026geora`（GeoRA 几何谱/子空间对齐）、4.8 `zheng2026comerge`（CoMerge 任务权重/符号冲突合并）、5.3 `zhou2026servingoptim`（P2 小调度反例）、6.5 `feng2026agentmodular`（模块化 Agent 架构穷举搜索）、7.3 `clemente2026coupledguidance`（Flow matching 耦合引导/CFG 支撑）、8.2 `perezgonzalez2026severity`（CI 包含与低功效）。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41+B42+B43+B44+B45（B45 当时口径；B46 已更新为 79 行/78 唯一），输出 **76 行/75 唯一已进 Lab（74 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 58 条 `literature_anchor_not_in_lab`**；分诊为 `cpu_probe_candidate` 0、`needs_domain_data` 38、`needs_hardware_or_cluster` 15、`survey_or_position` 5（`triage_rows=58`、`triage_unique_anchors=58`）。
- 优先级表：`tools/build_anchor_priority.py` → `outputs/vApp/anchor_priority.json` 与 `frontier/ANCHOR_PRIORITY.md`；剩余 0 行/0 章，P0/P1/P2 全 0，并注明剩余 58 条文献锚点构成。
- 读数扩面：`frontier/readings_manifest.yaml` 增加 18 条（5.3/5.4/5.5/5.6/6.2/6.4/6.5/6.6/6.7/7.3/7.5/7.6/8.7/9.2/9.3/9.4/9.5/9.6）到 **101 条/67 章**（全书每章至少 1 条）；`audit_readings.py` 101/101、旧值 18/18 通过；`revision: B45`。
- 边界：只验证机制切面，不是论文全量实验复现；B45 的 15 条 CPU 探针均为确定性合成/解析/玩具模型，不含 GPU/集群/通信实测；P2 `zhou2026servingoptim` 只是小调度反例，不证明其立场；`lovig2026decoupled` 只实现阻尼 AMP 状态演化玩具，不是论文 decoupled descent 的精确算法；不声称 9.9 分或真实同行评审通过。
- 复跑审计：`outputs/vApp/repro_b45_fast.json`（`llmbook.repro_audit.v2`，58 个快章目标，runs=2，`all_ok=true`）与 `outputs/vApp/repro_b45_slow.json`（10 个慢章目标，runs=2，`all_ok=true`）；68/68 目标、136/136 次运行、零 mismatch、`restored_byte_identical=true`；只证明同机同执行者当前工作树稳定复现，不替代跨机器/异构环境。
- 附录 I 题眼：`docs/appendices/I_cross_chapter_problems.md` 的 20 道跨章综合题标题下各加 1 条“30 秒题眼”（每条中文字符 ≤40，不删题设单位与假设，不替代题目与详解）；测试 `test_b39_appendix_i_cross_chapter_problems_complete` 断言 20 条题眼与长度上限。


## 17. B46 公开数据领域锚点试点（3 条原 `needs_domain_data`）

- `labs/frontier/b46_domain_data_pilots.py` → `outputs/vApp/b46_domain_data_pilots.json`
- 顶层字段：`lab=b46_domain_data_pilots`、`seed=46`、`n_anchors=3`、`chapters=["8.1","8.6","9.1"]`、`probes`、`assertions_total=9`、`assertions_passed=9`、`part_runtime_sec`、`runtime_sec`、`datasets`（path/bytes/sha256）、`boundary_note`。
- 每条探针含 `anchor_id/chapter/short/kind=public-domain-data-pilot/data/metrics/assertions/boundary/runtime_sec`；断言固定 3 项。
- **9.1 `kothandaraman2026paar`**（UCI Adult 48,842 行 + Bank Marketing 41,188 行，CC BY 4.0，DOI 10.24432/C5XW20 / C5K306）：70/30 分层切分、标准+One-Hot、逻辑回归；测试批保持阴性、下采样阳性到 target prevalence（Adult 0.05、Bank 0.03）；报告 naive ECE / EM 先验校正 ECE / Brier / AUC，以及 4 批流（2 自然 + 2 偏移、1,500 条审计样本、|π̂−π_train|>0.05 触发）下 PAAR-lite 与 always-retrain 的触发次数和平均 ECE。
- **8.6 `sajith2026dfmu`**（UCI SMS Spam Collection 5,574 行 / 747 spam，CC BY 4.0，DOI 10.24432/C5CC84）：80/20 分层切分、TF-IDF 5,000 维、L2 逻辑回归（alpha=0.05）；遗忘集为 100 条训练 spam；对比原模型、精确重训、25% 保留集 5 次随机子集重训、仅遗忘集梯度上升（lr=1.0、20 步）的测试准确率、遗忘置信度、对照 spam 置信度、成员 gap。
- **8.1 `schaeffer2026contamination`**（WikiText-2 raw 节选：parquet 前 8,000 行拼接为 5,223 非空行，CC BY-SA 3.0）：≥40 字符行按 80/20 切分，词级插值 bigram（λ=0.7、α=0.1）；训练中追加测试行前缀 10%/25%/50%/100% 看 NLL，另做 8-gram 重合检测（阈值 0.5）在 10% 污染下统计 precision/recall。
- 数据登记：`data/open/README.md` 与 `data/open/uci_adult/README.md`、`data/open/uci_bank_marketing/README.md`、`data/open/uci_sms_spam/README.md` 记录来源、引用、许可（均 CC BY 4.0）、文件 SHA-256、预处理和不能声称的边界。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41–B46 → **79 行/78 唯一已进 Lab（77 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 55 条 `literature_anchor_not_in_lab`**；`triage_counts` = `cpu_probe_candidate` 0、`needs_domain_data` 35、`needs_hardware_or_cluster` 15、`survey_or_position` 5；`triage_rows=55`、`triage_unique_anchors=55`；`ANCHOR_PRIORITY.md` 仍为剩余 0 行/0 章并注明 55 条文献锚点构成。
- 读数门禁不变：仍为 B45 的 101 条/67 章（B46 不改正文读数）。
- 边界：3 条均为公开真实小数据上的 CPU 机制切面，不是论文全量复现；Adult/Bank 不是欺诈数据、SMS 重训不是 DFMU 的模块重要性/参数编辑、WikiText bigram 不是真实 LLM 生成评测；不含 GPU/集群/通信实测；单数据切分（DFMU 的 data-frugal 子集有 5 次重复），不构成生产结论。


## 18. B47 公开数据试点（6.7 LongPIBench）、数据审计、三档分诊与红线

- `labs/frontier/b47_longpibench_pilot.py` → `outputs/vApp/b47_longpibench_pilot.json`
- 顶层字段：`lab=b47_longpibench_pilot`、`seed=47`、`n_anchors=1`、`chapters=["6.7"]`、`probes`、`assertions_total=6`、`assertions_passed=6`、`part_runtime_sec`、`runtime_sec`、`boundary_note`。
- 唯一探针 `liu2026longpibench`：`kind=public-domain-data-pilot`，含 `anchor_id/chapter/short/kind/data/metrics/assertions/boundary/runtime_sec`；`data=["longpibench","prompt_injections"]`；6 条断言为 `dataset_structure_and_prompt_assembly`、`public_short_detector_is_non_trivial`、`long_context_default_threshold_saturates_clean_docs`、`calibrated_whole_doc_detector_is_suite_dependent`、`chunking_is_not_a_free_fix`、`system_prompt_scope_changes_clean_fpr`。
- 数据与设置：LongPIBench 快照 1,406 文件/10,130,828 字节（HF commit `cdfdfdba8838911ec3d120d5bbf584c0afb280f2`，MIT，仅 400 条合成样例、4 套件×100）；deepset/prompt-injections 546 train/116 test 短文本（HF commit `4f61ecb038e9c3fb77e21034b22511b523772cdd`，上游顶层 Apache-2.0 与 dataset_info CC-BY-4.0 冲突照录）；TF-IDF（1–2 元、5,000 维、`min_df=2`、`sublinear_tf`）+ 逻辑回归（`alpha=1.0`、`max_iter=2000`）只在 deepset train 训练；输入为 4 套件×100 ID×(clean+3 attack)=1,600 条。
- 主要指标（`probes.liu2026longpibench.metrics`）：public test AUROC 0.948512、acc 0.801724、TPR@0.5 0.616667、FPR@0.5 0.0；整段默认阈值 clean FPR（paper/resume/email/code）1.0/0.46/0.98/1.0；按偶数 ID clean 95 分位校准后整段 AUROC 0.642267/0.930133/0.5288/0.796133，held-out clean FPR 0.06/0.14/0.02/0.02；500/250 分块 86,833 块，paper/resume/email/code 平均块数 145.53/10.25/37.8/23.5，分块后 AUROC 0.6748/0.861933/0.5534/0.526267；三档分块平均 AUROC 0.6541/0.639917/0.63855；系统提示消融给出 data-only 与 full 的 clean FPR 与 AUROC。
- 数据登记：`data/open/longpibench/`（上游 1,406 文件 + `DATA_CARD.md`）、`data/open/prompt_injections/`（`train.parquet`、`test.parquet`、`SOURCE_CARD.md`、`DATA_CARD.md`）；`data/open/README.md` 与 `data/open/uci_adult/README.md` 已更新 B47 登记与官方字段级核对说明。
- `tools/audit_open_data.py` → `outputs/vApp/b47_open_data_audit.json`（`schema=llmbook.open_data_audit.v1`、`lab=b47_open_data_audit`、`assertions_total=4`、`assertions_passed=4`）：`audits.uci_adult`（48,842×15、`<=50K` 37,155 / `>50K` 11,687、`?` 6,465、重复 52）、`audits.uci_bank_marketing`（41,188×21、重复 12、`unknown` 占位 12,718）、`audits.uci_sms_spam`（原始物理行 5,574、ham 4,827 / spam 747、重复 403、冲突标签 0、空文本 0）；`adult_official_diff` 在 `data/open/uci_adult/official/adult.data`（3,974,305 字节，SHA-256 `5b00264637dbfec36bdeaab5676b0b309ff9eb788d63554ca0a249491c86603d`）与 `adult.test`（2,003,153 字节，SHA-256 `a2a9044bc167a35b2361efbabec64e89d69ce82d9790d2980119aac5fd7e9c05`）就位后为 `verified=true`、`status=field_level_equal_after_normalization`、48,842 行、`field_value_mismatches=0`、`field_count_mismatches=0`、`exact_equal_after_normalization=true`；这是规范化后字段级一致，不是逐字节比较。
- `frontier/domain_data_triage.yaml` → `frontier/DOMAIN_DATA_TRIAGE.md`（`schema=llmbook.domain_data_triage.v1`）：对 34 条剩余 `needs_domain_data` 锚点逐条给 `tier/need/next_action`，`counts_expected` 为 `public_small_probe=1`（`patel2026leaderboards`）、`needs_open_model=21`、`needs_private_or_large=12`；`tools/build_anchor_levels.py` 强校验全部 34 条有档位且计数一致，并输出 `domain_data_triage_counts`、`domain_data_tiers`。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41–B47 → **80 行/79 唯一已进 Lab（78 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 54 条 `literature_anchor_not_in_lab`**；`triage_counts` = `cpu_probe_candidate` 0、`needs_domain_data` 34、`needs_hardware_or_cluster` 15、`survey_or_position` 5；`triage_rows=54`、`triage_unique_anchors=54`；`frontier/anchor_triage.yaml` 给 `liu2026longpibench` 标 `resolved_in: B47` 与 `pilot_json: outputs/vApp/b47_longpibench_pilot.json#probes.liu2026longpibench`；`frontier/ANCHOR_PRIORITY.md` 仍为剩余 0 行/0 章并注明 54 条文献锚点构成。
- 字数红线：`tools/audit_depth.py` 新增 `SPECIAL_MAX={"docs/volumes/v03/ch05.md":9000}` 与 `SPECIAL_MIN={"docs/volumes/v04/ch07.md":8000}`；当前 3.5=8,990（余量 10）、4.7=8,016（余量 16），全库 67/67 ≥8,000、`below_target=0`、`SPECIAL: PASS`。
- 章节引用与附录 J：8.1/8.6/9.1 的论文地图各加 B46 试点引用句，6.7 的论文地图加 B47 试点引用句；新增 `docs/appendices/J_lab_boundary_questions.md`（J.1–J.4 共 4 道 5 分钟边界小题，作者自评用时，无外部试做）。
- 测试：`tests/test_b47_longpibench_and_audit.py`（7 项），并同步 B40–B46 历史回归测试中的台账计数与 B47 文案；边界：6.7 试点只测检测器分数、不是 LLM ASR 评测或 SOTA 防御复现，LongPIBench 仅 400 条合成样例；B47 不改正文读数（仍 101 条/67 章）。


## 19. B48 公开榜单预测效度试点（6.6 `patel2026leaderboards`）

- `labs/frontier/b48_leaderboards_pilot.py` → `outputs/vApp/b48_leaderboards_pilot.json`
- 顶层字段：`lab=b48_leaderboards_pilot`、`seed=48`、`n_anchors=1`、`chapters=["6.6"]`、`probes`、`assertions_total=7`、`assertions_passed=7`、`part_runtime_sec`、`runtime_sec`、`boundary_note`。
- 唯一探针 `patel2026leaderboards`：`kind=public-domain-data-pilot`，含 `anchor_id/chapter/short/kind/data/metrics/assertions/boundary/runtime_sec`；`data=["cods2025_leaderboard"]`；7 条断言为 `final_score_reconstruction_and_margin`、`track_weight_sensitivity_flips_top1`、`top8_planning_alignment_is_null_and_tie_sensitive`、`top8_execution_alignment_is_negative_in_this_slice`、`reported_full_sample_and_top8_slice_disagree`、`submission_log_aggregates_reconcile`、`data_provenance_hashes_and_card`。
- 数据登记：`data/open/cods2025_leaderboard/`（`final_teams.csv` 11 行、`top8_public_hidden.csv` 16 行、`reported_aggregates.csv` 2 行、`scoring_variants.csv` 4 行、`submission_log_summary.csv` 19 行、`DATA_CARD.md`、`README.md`）；论文 arXiv:2605.08518（CC BY 4.0）Table 3/4/13 与 Appendix F.4 + IBM/AssetOpsBench 仓库 commit `2d66c7537feccae5a4f6b05ee7112336cde1a196`（Apache-2.0）`benchmark/experiments/generate_leaderboard.py`（SHA-256 `c185ec10…`）的 top-8 匿名数组；`Owner` 列与提交日志逐行数据不入库，只保留无用户名汇总。
- 主要指标（`probes.patel2026leaderboards.metrics`）：`final_ranking` 11 队，`max_abs_final_error_vs_reported=0.0004`、`top1=Smart Maint. Crew`、`top2=WaterLevel`、`top1_minus_top2=0.227`、`rank3_minus_rank4=0.001`；`weight_sensitivity` 两轨等权时 `top1=WaterLevel`、`equal_weights_margin=0.398`（与 Table 4 一致），执行权重 α∈[0,1] 步长 0.001 扫描时官方第一只在 α∈[0.564,0.999]（43.56% 网格）唯一第一、平均 Kendall τ 0.7538；`top8_alignment` Planning ρ=-0.130744（p=0.757634，并列随机打破 90% 区间约 [-0.5714,0.381]）、Execution ρ=-0.751779（p=0.03147，并列打破 95% 分位 -0.4762），两轨各仅 4 个不同公开分；`reported_aggregates` 记录 Table 3 Planning ρ=0.69（n=20，Fisher-z 95% CI [0.3563,0.8676]）与 F.4 ρ=0.62 的冲突、Planning 最大位移 8 vs 6、Execution 9 vs 8，Execution ρ=-0.13（n=13，CI [-0.6355,0.4535]）跨 0；`submission_log` 300 行、Finished 234 / Failed 53 / Cancelled 9 / Submitting 4、Planning 140 / Execution 85 / 缺失 75、41 个 Owner、26 个具名队、4 行 Anonymous。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41–B48 → **81 行/80 唯一已进 Lab（79 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 53 条 `literature_anchor_not_in_lab`**；`triage_counts` = `cpu_probe_candidate` 0、`needs_domain_data` 33、`needs_hardware_or_cluster` 15、`survey_or_position` 5；`triage_rows=53`、`triage_unique_anchors=53`；`domain_data_triage_counts` = `public_small_probe=0`、`needs_open_model=21`、`needs_private_or_large=12`；`frontier/anchor_triage.yaml` 给 `patel2026leaderboards` 标 `resolved_in: B48` 与 `pilot_json: outputs/vApp/b48_leaderboards_pilot.json#probes.patel2026leaderboards`。
- 章节引用与附录 J：6.6 论文地图加 B48 试点引用句（含 0.69 vs 0.62 的冲突与边界指向）；附录 J 增 J.5（5 道 5 分钟边界小题，覆盖 8.1/8.6/9.1/6.7/6.6），作者自评用时，无外部试做。
- 测试：`tests/test_b48_leaderboards_pilot.py`（5 项），并同步 B40–B47 历史回归测试中的台账计数、`probe_sources` 列表与 B48 文案；边界：这不是比赛全量原始数据复算，没有每队完整公开/隐藏分数对，top-8 是匿名选择性截断切片，不涉及 LLM Agent 执行或能力评测；不改正文读数（仍 101 条/67 章）。


## 20. B49 压缩交互因子消融 CPU 试点（3.5 `nema2026compression`）

- `labs/frontier/b49_compression_pilot.py` → `outputs/vApp/b49_compression_pilot.json`
- 顶层字段：`lab=b49_compression_pilot`、`seed=49`、`n_anchors=1`、`chapters=["3.5"]`、`probes`、`assertions_total=7`、`assertions_passed=7`、`part_runtime_sec`、`runtime_sec`、`boundary_note`。
- 唯一探针 `nema2026compression`：`kind=cpu-open-model-compression-factorial-pilot`，含 `anchor_id/chapter/short/title/provenance/configs/derived/assertions/boundary/runtime_sec`；7 条断言为 `model_and_data_provenance`、`baseline_ppl_sanity`、`int8_per_channel_near_lossless_relative_to_nf4_and_prune`、`nf4_plus_prune_materially_worse_and_order_sensitive`、`int8_plus_prune_stays_close_to_prune_alone`、`lora_only_is_a_modest_control`、`lora_recovery_improves_compressed_but_residual_gap_persists`。
- 模型与数据：`HuggingFaceTB/SmolLM2-135M`（Apache-2.0，revision `93efa2f097d58c2a74874c7e644dbc9b0cee75a2`，134,515,008 参数，`model.safetensors` SHA-256 `80521b40…`）；权重按需下载到 `LLMBOOK_SMOLLM2_DIR` 或缓存，**不进仓库/交付 zip**。数据沿用 `data/open/wikitext2/train_first8000_raw.txt`（SHA-256 `4d71c04c…`，CC BY-SA 3.0）：3,777 行→3,021 训练/756 测试行（430,156/105,258 token），训练取 24×128 块、评测取 16×128 块（2,048 token）。数据卡：`data/open/smollm2_135m/DATA_CARD.md`、`README.md`；`data/open/README.md` 已登记。
- `provenance`：`model_id/model_revision/model_license/model_dir/model_files_sha256/model_params/model_config/linear_stats/nominal_weight_mb/data`；`linear_stats` 为 106,168,320 个线性层权重、155,520 个输出通道、1,658,880 个 NF4 block、稠密零占比 0.0；`nominal_weight_mb` 为 BF16 212.337 MB、INT8 per-channel 106.79 MB、NF4 59.72 MB、dense FP32 张量 424.673 MB。
- `configs` 共 14 项，每项含 `name/ops/lora/apply_details/prune_threshold_detail/ppl/mean_nll/per_block_loss/zero_fraction/linear_zero_numel/nominal_weight_mb/eval_seconds/runtime_sec/lora_applied/delta_ppl_vs_base/delta_pct_vs_base`；非 LoRA 配置 `lora=null`，动态 INT8 的 `zero_fraction=null`；LoRA 配置含 `r=8/alpha=16/target_modules/steps=6/batch=4/seq_len=128/lr=3e-4/seed=49/trainable_params=2,442,240/adapter_fp32_mb/train_losses/final_train_loss`。
- 主要读数（`probes.nema2026compression.configs`，基线 PPL 24.0717）：`int8_per_channel` 24.5319（+1.912%）、`int8_dynamic_cpu` 74.9352（+211.30%）、`nf4_b64` 32.4151（+34.66%）、`prune25_l1` 40.4433（+68.012%）、`nf4_then_prune25` 54.2538（+125.384%）、`prune25_then_nf4` 55.5380（+130.719%）、`int8_channel_then_prune25` 40.5415（+68.42%）、`prune25_then_int8_channel` 40.3893（+67.787%）、`lora_only_fp32` 23.2850（−3.268%，final_train_loss 3.6225）、`prune25_then_lora` 36.7063、`nf4_then_lora` 30.5688、`nf4_then_prune25_then_lora` 46.2162、`prune25_then_nf4_then_lora` 47.1648；`derived` 记录 NF4/剪枝顺序差 1.2842 PPL（2.312%）、INT8/剪枝顺序差 0.1523 PPL、只 LoRA 增益 3.268%，以及 4 个压缩+LoRA 对照相对压缩基线的降幅与残差。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41–B49 → **82 行/81 唯一已进 Lab（80 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 52 条 `literature_anchor_not_in_lab`**；`triage_counts` = `cpu_probe_candidate` 0、`needs_domain_data` 32、`needs_hardware_or_cluster` 15、`survey_or_position` 5；`triage_rows=52`、`triage_unique_anchors=52`；`domain_data_triage_counts` = `public_small_probe=0`、`needs_open_model=20`、`needs_private_or_large=12`；`frontier/anchor_triage.yaml` 给 `nema2026compression` 标 `resolved_in: B49` 与 `pilot_json: outputs/vApp/b49_compression_pilot.json#probes.nema2026compression`，并从 `frontier/domain_data_triage.yaml` 移出（32 条）。
- 章节引用与附录 J：3.5 论文地图加 B49 试点引用句；附录 J 增 J.6（累计 6 道 5 分钟边界小题，覆盖 8.1/8.6/9.1/6.7/6.6/3.5），作者自评用时，无外部试做。
- 测试：`tests/test_b49_compression_pilot.py`（5 项），并同步 B40–B48 历史回归测试中的台账计数、`probe_sources` 列表与 B49 文案；边界：只测 135M 单模型、单 seed、2,048 token 的 PPL 机制切面，不是论文 2.7B–7B、72+48 配置全量复现；不是 benchmark 准确率或真实显存/时延测量；非结构化剪枝在稠密张量中不节省存储/计算；动态 INT8 与论文配方不同；不改正文读数（仍 101 条/67 章）。


## 21. B50 压缩稳定性、LoRA 多 seed 与 CPU 系统观测补强（3.5 `nema2026compression`）

- `labs/frontier/b50_compression_stability.py` → `outputs/vApp/b50_compression_stability.json`
- 顶层字段：`lab=b50_compression_stability`、`seed=50`、`n_anchors=0`、`chapters=["3.5"]`、`probes`、`assertions_total=7`、`assertions_passed=7`、`part_runtime_sec`、`runtime_sec`、`boundary_note`。B50 是 B49 的**补强审计**，不新增锚点，不改变 82 行/81 唯一已进 Lab 与 52 条文献锚点台账。
- 探针键 `nema2026compression_stability`：`kind=supplementary-stability-and-system-audit`，含 `anchor_id/chapter/source_b49_json/source_b49_sha256/block_stability/paired_vs_baseline/lora_seed_sweep/system/assertions/boundary/runtime_sec`；`source_b49_sha256` 锁定 B49 JSON `c8ed5759…`。
- `block_stability`：复用 B49 的 16 个评测块逐块损失（16×128=2,048 token），`per_config` 记录 `mean_nll/ppl_from_mean_loss/loss_sd_across_blocks/loss_se/ci95_nll_low/high/ci95_ppl_low/high/block_ppl_min/median/max/fold_ppl/fold_spread_pct`；4 折各 512 token；`full_ranking` 给 14 配置全量排序；`fold_spearman_vs_full` 为 4 折与全量排序的 Spearman 相关；`key_relation_folds_true` 记录近基线、NF4 低于剪枝、NF4+剪枝更差、INT8+剪枝接近只剪枝、只 LoRA 低于基线这 5 条关系在 4 折中的成立次数。
- `paired_vs_baseline`：逐块配对 NLL 差，记录 `mean_delta_nll_vs_base/delta_nll_sd_across_blocks/delta_nll_ci95_low/high/delta_ppl_pct_geomean/blocks_cfg_worse/better/ci95_excludes_zero`；t 临界值按 15 自由度计算。
- `lora_seed_sweep`：seed 49 取 B49 冻结 JSON，seed 50/51 用同一代码路径重跑；覆盖 5 个 LoRA 配置。`summary` 按配置给 `ppl_by_seed/mean_ppl/sd_ppl/min_ppl/max_ppl/all_above_fp32_baseline/all_below_fp32_baseline`；压缩+LoRA 另给 `compressed_base/compressed_base_ppl/reduction_pct_by_seed_vs_compressed/all_below_compressed_base/gap_vs_lora_only_ppl_mean/min/max/all_above_lora_only`。
- `system`：6 个非 LoRA 配置（`baseline_fp32/int8_per_channel/int8_dynamic_cpu/nf4_b64/prune25_l1/nf4_then_prune25`）各起独立子进程；`configs` 记录 `rss_start/after_load/after_apply/after_generate/peak_rss_mb`、`model_mem_mb`（`get_memory_footprint`）、128-token prefill 5 次运行与中位、16-token 贪心生成 3 次运行与中位、`new_tokens_seen`、线程数与测量备注；这是同机 CPU 短时观测，不是吞吐、QPS、KV cache、能耗或生产时延。
- 主要读数：4 折 Spearman 0.986813/0.995604/0.995604/0.995604（最低 0.986813）；只 LoRA 三 seed PPL 23.285013/23.286777/23.304153，增益 3.268%/3.261%/3.189%；动态 INT8 模型张量内存 113.387 MB、prefill 119.334 ms、16-token 生成 366.876 ms；基线张量内存 538.060 MB、prefill 158.251 ms、生成 402.267 ms；dense fake quant/剪枝张量内存仍为 538.060 MB，剪枝配置峰值 RSS 受临时副本/掩码/分配器影响，不能解释为省内存。
- 断言 7 条：`b49_source_and_16_blocks`、`block_dispersion_and_fixed_relations`、`lora_seed_sweep_covers_3_seeds_and_5_configs`、`lora_gain_and_residual_sign_stable_across_seeds`、`cpu_system_measurements_complete`、`dense_fake_quant_shrinks_nominal_not_real_tensor_memory`、`peak_rss_observed_for_all_configs_without_speedup_claims`。
- 测试：`tests/test_b50_compression_stability.py`（5 项）；边界：B50 只补 135M 单模型、2,048 token、3 个 LoRA seed、6 个同机子进程系统采样；不是论文全量复现、下游准确率、GPU/集群/通信实测或生产部署结论；不改正文读数与锚点台账。


## 22. B51 tiny-SAE steering 机制试点（8.4 `jorgensen2026saesteer`）

- `labs/frontier/b51_sae_steering_pilot.py` → `outputs/vApp/b51_sae_steering_pilot.json`（SHA-256 `f951c10f1ff832fdd947d4e2ba22730013cfd597b716efa5e1d3681f2ee22fe7`）
- 顶层字段：`lab=b51_sae_steering_pilot`、`seed=51`、`n_anchors=1`、`chapters=["8.4"]`、`probes`、`assertions_total=7`、`assertions_passed=7`、`part_runtime_sec`、`runtime_sec`、`boundary_note`；探针键 `jorgensen2026saesteer`，`kind=cpu-open-model-sae-steering-pilot`。
- 数据与模型：沿用 `data/open/wikitext2/train_first8000_raw.txt`（SHA-256 `4d71c04c…`，CC BY-SA 3.0）与 `HuggingFaceTB/SmolLM2-135M`（Apache-2.0，revision `93efa2f0…`，134,515,008 参数，文件 SHA 见 `data.model.model_files_sha256`）；权重不进入仓库/zip。WikiText 行按 train/test=3,021/756，train 前半段取 480 句做 SAE 语料（12,371 个 layer-15 MLP 激活向量、d_in=576），train 后半段取 400 条二分类选择 prompt（200/200），test 段取 200 条留出 prompt（100/100）与 200 条控制 prompt（100/100）；标签为“句子是否含数字”（正则 `\d`，确定性规则，来自真实 WikiText-2 句子，不是合成文本），控制概念为“是否以 `The ` 开头”。
- `data.public_sae_audit`：记录 `EleutherAI/sae-SmolLM2-135M-64x` 的 10 个 MLP 层（0/3/…/27）、每层 2 个文件、`sae.safetensors` 每层 170,019,400 字节、`cfg.json` 的 `num_latents=36,864`、`k=32`，但 HuggingFace 模型卡无 `license` 字段（`license_status=not_declared_in_hf_model_card`）；B51 不加载其权重，改为在开源模型激活上自训 tiny SAE。
- `design`：`sae_type=top-k ReLU SAE trained locally on layer-15 MLP outputs`、`d_dict=2,304`（4×）、`ks=[8,32]`、`steps=240`、`batch=512`、`lr=0.001`、`seed=51`；hook 在 `model.model.layers.15.mlp` 输出，steering 在整个序列 token 位置加 `alpha*unit_direction`；`alpha_grid` 为 k8 [-1.0,0.5,1.0,2.0]、k32/mean_diff/linear_probe [1.0]、random [1.0]；所有方向先在 `train 80 prompts (40 pos/40 neg)` 上测 alpha=+1 的 logit 差，若为负则翻转（`causal_calibration` 逐方向记录 `raw_concept_shift_at_alpha_1_train/causal_orientation_sign/calibrated_shift_at_alpha_1_train`），再在留出集评估。
- `sae.k8` / `sae.k32`：各含 `k/d_dict/d_in/seed/steps/batch/lr/train_loss_first/train_loss_last/train_recon/holdout_recon/selection/random_features/train_sec`；`train_recon` 与 `holdout_recon` 含 `x_var/recon_mse/explained_var/mean_l0/max_l0/dead_features/dead_feature_fraction/max_feature_freq/mean_feature_freq`。k8：train ev 0.6683、recon MSE 0.5932、dead 54；holdout ev 0.4989、MSE 0.8800；k32：train ev 0.7554、MSE 0.4375、dead 0；holdout ev 0.6004、MSE 0.7019。`selection` 含 `feature_index/train_separation_score/feature_active_freq_train/feature_mean_pos/feature_mean_neg/orientation_sign/train_auroc_oriented/eligible_features/median_eligible_score`；k8 选中 1850（score 0.5069，train AUROC 0.6876，eligible 21），k32 选中 19（score 0.6591，train AUROC 0.7364，eligible 75）；`random_features` 仅 k8 生成 3 个（index 523/1907/2193）。
- `baseline_prompt_signal`：留出 200 条上 `mean_logitdiff=1.029869`、`train_threshold_mean_logitdiff=0.8691`、`auroc=0.6796`、`accuracy_at_train_threshold=0.645`；控制概念 `control_mean_logitdiff=0.643826`、`control_auroc=0.4661`；逻辑回归探针 `probe_eval_auroc=0.959`、`probe_eval_accuracy=0.885`（探针只作相关基线，不是 steering 方向）。
- `steering.curve`：键为 `k8/k32/mean_diff/linear_probe`，每项含 `direction_norm/causal_calibration/per_alpha/control_at_alpha_1/selectivity_at_alpha_1/relative_selectivity_at_alpha_1`；`per_alpha["alpha"]` 含 `mean/sd/se/ci95_low/ci95_high/frac_delta_positive/auroc_post/accuracy_post/prediction_flip_rate/gold_neg_flip_to_pos_rate/mean_logitdiff_post`。主要读数：k8 alpha=+1 shift +0.010219（95% CI [+0.009237,+0.011200]，AUROC 0.6803，acc 0.655，flip 0.02），alpha=-1 −0.010893，0.5 +0.005194，2.0 +0.019755；k32 alpha=+1 +0.026763 [+0.025361,+0.028165]；mean_diff +0.017991 [+0.015871,+0.020112]；linear_probe +0.003619 [+0.002640,+0.004598]。控制概念 shift：k8 +0.028624、k32 +0.029294、mean_diff −0.000229、linear_probe +0.007834；k8 选择性 −0.018405（负，不能声称概念特异）。
- `steering.random_summary`：`n=3`，`mean_shift_at_alpha_1=0.016283`、`max_abs_shift_at_alpha_1=0.033455`，逐特征在 `per_feature`（均为训练集因果校准后的方向）；k8 选中特征 shift 小于随机均值，`sae_k8_shift_exceeds_random_mean=false`，不声称选中特征唯一因果或优于随机/均值差。
- `ppl_side_effect`：B49 同一 16×128 WikiText-2 块（2,048 token），基线 PPL 24.071733（与 B49 24.071732 差 1e-6，核对通过）；alpha=1 steering：k8 24.045603（−0.109%）、k32 24.087598（+0.066%）、mean_diff 24.086868（+0.063%）、linear_probe 24.052318（−0.081%）；不声称生产质量/安全无损。
- 断言 7 条：`provenance_public_sae_audit_and_open_model`、`tiny_sae_reconstructs_and_sparse_at_both_k`、`supervised_feature_selection_is_nontrivial`、`sae_feature_steering_direction_and_sign_reversal`、`simple_baselines_shift_and_random_direction_comparison_recorded`、`both_sparsity_levels_steer_without_low_l0_necessity_claim`、`ppl_side_effect_recorded_and_specificity_not_established`。
- 台账同步：`tools/build_anchor_levels.py` 合并 B37+B41–B49+B51 → **83 行/82 唯一已进 Lab（81 `cpu_mechanism_probe` + 2 `analytic_probe_no_hardware`）+ 51 条 `literature_anchor_not_in_lab`**；`triage_counts` = `cpu_probe_candidate 0`、`needs_domain_data 31`、`needs_hardware_or_cluster 15`、`survey_or_position 5`；`domain_data_triage_counts` = `public_small_probe 0`、`needs_open_model 19`、`needs_private_or_large 12`；`frontier/anchor_triage.yaml` 给 `jorgensen2026saesteer` 标 `resolved_in: B51` 与 `pilot_json`，并从 `frontier/domain_data_triage.yaml` 移出（31 条）。B51 不改变 134 行/133 篇唯一作品总数。
- 章节与附录：8.4 论文地图加 B51 试点句与边界；`docs/appendices/J_lab_boundary_questions.md` 增 J.8（累计 8 道 5 分钟边界小题，覆盖 8.1/8.6/9.1/6.7/6.6/3.5/8.4），作者自评用时，无外部试做。
- 测试：`tests/test_b51_sae_steering_pilot.py`；并同步 B40–B50 历史回归测试中的台账计数、`probe_sources` 末项与 `needs_open_model` 计数；边界：单模型 SmolLM2-135M、单层 layer-15、单概念“是否含数字”、200 条留出、自训 4× 字典 top-k SAE、无 LoRA 参考、无多模型/多概念、不是 AxBench 全量复现或生产 steering/可解释性结论；不改正文读数（仍 101 条/67 章）。


## 23. B52 改写攻击鲁棒性试点（9.2 `shportko2026paraphrase`）

- `labs/frontier/b52_paraphrase_robustness.py` → `outputs/vApp/b52_paraphrase_robustness.json`（SHA-256 `4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f`）
- 顶层字段：`lab=b52_paraphrase_robustness`、`seed=52`、`n_anchors=1`、`chapters=["9.2"]`、`probes`、`assertions_total=7`、`assertions_passed=7`、`part_runtime_sec`、`runtime_sec=262.352`、`boundary_note`；探针键 `shportko2026paraphrase`，`kind=cpu_mechanism_probe`，`runtime_sec=262.352`（复用改写缓存 + 确定性 CPU 训练复跑；首次完整运行含 Qwen 改写 200 条约 694s，改写阶段 443.7s）。
- 数据：`data/open/hc3/open_qa.jsonl`（CC BY-SA 4.0，2,910,828 字节，SHA-256 `4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`，1,187 题）；每题取人工答案与第 1 条 ChatGPT 答案，双方截断到 `m=min(len_h,len_a,240)` 且 `m>=100`，得 964 对；按题 shuffle(seed=52) 切 764/100/100 对（1,528/200/200 条），题不跨 split；各 split 平均配对长度差 4.085/4.09/3.54 字符（最大 24/22/26），标签计数 train 764/764、val 100/100、test 100/100。
- 改写器：Qwen2.5-1.5B-Instruct GGUF Q4_K_M（`Qwen/Qwen2.5-1.5B-Instruct-GGUF` revision `91cad51170dc346986eccefdc2dd33a9da36ead9`，Apache-2.0，1,117,320,736 字节，SHA-256 `6a1a2eb6…`；基座 `Qwen/Qwen2.5-1.5B-Instruct` revision `989aa798…`）；llama.cpp CPU，`temperature=0.25/top_p=0.9/seed=52`，`max_tokens=max(32,min(110,int(words*1.7)+8))`；权重不进仓库/zip。
- 检测器：`tfidf_logreg`（char_wb 2–5 8,000 维 + word 1–2 5,000 维，`alpha=1.0,max_iter=2000,random_state=52`）；`stylometric_rf`（16 个手工风格特征，200 棵树、max_depth=8、random_state=52）；`distilbert_ft`（`distilbert/distilbert-base-uncased` revision `12040acc…`，Apache-2.0，66,955,010 参数，2 epoch、batch 16、lr 2e-5、weight_decay 0.01、max_len 128；`torch.use_deterministic_algorithms(True)` + 4 线程）；`ensemble_avg`（三者测试概率平均）。阈值只在 100 对=200 条验证集按 balanced accuracy 调：0.5/0.59/0.715/0.565。
- `provenance.detectors`：各检测器训练秒与配置（DistilBERT epoch_losses 0.475786/0.168872、train_sec 241.962）；`provenance.seed=52`。
- `paraphrase_quality`：n=200、empty_count=0、exact_match_count=0、`word_jaccard_mean=0.712194`、`char_3gram_jaccard_mean=0.677568`、`char_length_ratio_mean=1.068643`、`very_short_ratio=0.0`，例 5 条。
- `clean_metrics`：每检测器含 `auroc/accuracy/f1/threshold/fpr_human_to_ai/fnr_ai_to_human/tpr_ai/mean_score_human/mean_score_ai/n/auroc_ci95/accuracy_ci95`（bootstrap 500 次）。AUROC：TF-IDF 0.8903（acc 0.785）、风格 RF 0.9434（0.87）、DistilBERT 0.9721（0.915，CI [0.9462,0.9911]）、集成 0.9791（0.94，CI [0.9617,0.9920]，F1 0.941748）。
- `attacked_metrics`：格式同上；AUROC：DistilBERT 0.8991（acc 0.74，CI [0.8522,0.9367]）、集成 0.8871（acc 0.795，CI [0.8356,0.9282]）、风格 RF 0.8194（0.705）、TF-IDF 0.7575（0.695）。集成 FNR 0.03→0.37、FPR 0.09→0.04。
- `gaps`：每检测器含 `auroc_gap/accuracy_gap/fpr_human_to_ai_increase/fnr_ai_to_human_increase/attack_success_rate_conditional_on_clean_correct/paired`；AUROC gap 分别为 0.1328/0.1240/0.0730/0.0920，acc gap 0.09/0.165/0.175/0.145，平均 0.10545/0.14375；条件攻击成功率 0.165605/0.218391/0.262295/0.196809；paired AUROC gap CI 均排除 0。
- `tradeoff`：clean 排名 `[ensemble_avg, distilbert_ft, stylometric_rf, tfidf_logreg]`，attacked 排名 `[distilbert_ft, ensemble_avg, stylometric_rf, tfidf_logreg]`，rank_changes 前二互换；`strongest_clean_detector=ensemble_avg`（AUROC gap 0.092、acc gap 0.145），`weakest_clean_detector=tfidf_logreg`（AUROC gap 0.1328、acc gap 0.09）。
- `timings_sec`：`paraphrase=1.448`（复用缓存）、`train_clean=243.172`、`attack_eval=3.172`、`total=262.352`。
- 断言 7 条：`provenance_public_data_models_and_length_matched_split`、`all_detectors_above_chance_on_clean_length_matched_test`、`paraphrase_is_substantive_and_not_degenerate`、`paraphrase_degrades_most_detectors`、`performance_resilience_tradeoff_recorded`、`bootstrap_cis_and_tail_rates_recorded`、`boundary_and_overclaim_guard_recorded`。
- 测试：`tests/test_b52_paraphrase_robustness.py`（7 项）；边界：单一 1.5B 改写器、一次攻击、开放问答域、200 条测试，2 epoch DistilBERT/TF-IDF/风格 RF 不是论文 RoBERTa/Binoculars/8 LLM judge 全量复现；未做人评语义保持/自然度或 ASR 评测；同题人工/AI 共享问题语境，长度匹配只削弱长度线索；不能声称 SOTA、生产鲁棒性或跨改写器/跨域结论；不改正文 101 条读数与锚点总数。


## 24. B53 改写协议纠正、第二改写器与 NLI 扩展（9.2 `shportko2026paraphrase`）

- `labs/frontier/b53_paraphrase_protocol_replication.py` → `outputs/vApp/b53_paraphrase_protocol_replication.json`（SHA-256 `9ebfc4fd36614fcfaba2a7f1919da2a7cb90bf87c7b26aa6dc52c8edb3123410`）
- 顶层字段：`lab=b53_paraphrase_protocol_replication`、`seed=53`、`b52_seed=52`、`n_anchors=0`、`chapters=["9.2"]`、`probes`、`assertions_total=8`、`assertions_passed=8`、`part_runtime_sec`、`runtime_sec=274.369`、`boundary_note`；探针键 `shportko2026paraphrase`，`kind=cpu_mechanism_probe_extension`（B53 不新增锚点，只做 B52 协议纠正与扩展）。
- 协议纠正：`protocol_correction.b52_actual_protocol` 记录 B52 实际调用 `paraphrase_texts(llm, test_texts)` 改写了全部 200 条测试文本（100 人工 + 100 AI），因此 B52 的 FPR 变化是**双向改写分布偏移**，不是纯 AI 逃逸；`b53_strict_protocol` 记录 B53 保持 100 条人工文本原样，只用冻结的 B52 Qwen 缓存替换 100 条 AI 文本；`human_unchanged=true`、`human_unchanged_count=100`、`n_ai_changed=100`、`b52_json_sha256=4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f`。
- `provenance.data`：沿用 HC3 `open_qa.jsonl`（SHA-256 `4d968e1e…`，2,910,828 字节，1,187 题→964 对，按题切分 764/100/100）；`provenance.b52_cache=/tmp/b52_paraphrase_cache.json`（200 条缓存）；`provenance.detector_training` 记录四个检测器配置与验证阈值（0.5/0.59/0.715/0.565）。
- 第二改写器：`provenance.t5` 为 `Vamsi/T5_Paraphrase_Paws`（MIT，revision `0cdb80ebd842247aad0359d91d953a9c6f651a93`，`model.safetensors` 891,646,390 字节 SHA-256 `f4a7d691…`，`LICENSE` SHA-256 `f1aee02f…`）；解码 `temperature=1.0/top_k=50/top_p=0.95/batch=8/seed=53`；B53 只改写 100 条 AI 文本，缓存路径 `/tmp/b53_t5_ai_cache.json`。
- NLI：`provenance.nli` 为 `cross-encoder/nli-deberta-v3-xsmall`（Apache-2.0，revision `a150876415327c80daeff35ca6f68f5ed8cf5c24`，`model.safetensors` 283,353,172 字节 SHA-256 `4e4fc497…`）；`label_map={0:contradiction,1:entailment,2:neutral}`。
- `quality_ai_only`：Qwen `n=100`、empty 0、exact 0、`word_jaccard_mean=0.706865`、`char_3gram_jaccard_mean=0.689176`、`char_length_ratio_mean=1.125264`；T5 `n=100`、empty 0、exact 3、`word_jaccard_mean=0.866491`、`char_3gram_jaccard_mean=0.815883`、`char_length_ratio_mean=1.012879`。词面更保守（Jaccard 更高、长度更接近）的 T5 并不意味着检测器 gap 更小。
- `nli_semantic_preservation`：双向（原→改写、改写→原）NLI 概率，取两条方向的最小蕴含。Qwen：`min_bidirectional_entailment_mean=0.526913`、median 0.782744、≥0.5 比例 0.53、≥0.8 比例 0.48、`contradiction_ge_0.5_ratio=0`；T5：mean 0.510759、median 0.542179、≥0.5 0.52、≥0.8 0.43、`contradiction_ge_0.5_ratio=0.02`；orig→para/para→orig 均值 Qwen 0.550010/0.956269、T5 0.598126/0.818125。NLI 不是人评，不能当语义等价认证。
- `strict_qwen_ai_only`（100 人工原样 + 100 AI 改写）：`attacked_metrics` AUROC：TF-IDF 0.8503（acc 0.75）、风格 RF 0.8104（0.70）、DistilBERT 0.8159（0.695）、集成 0.8657（0.77）；集成 TPR 0.63、FNR 0.37。`gaps`：AUROC gap 0.0400/0.1330/0.1562/0.1134，acc gap 0.035/0.17/0.22/0.17，平均 AUROC gap 0.11065、acc gap 0.14875；四个检测器 `fpr_attacked == fpr_clean`、`fpr_attacked_minus_clean=0.0`（集成保持 0.09）；条件攻击成功率 0.070064/0.195402/0.245902/0.191489。paired AUROC gap 95% CI：TF-IDF [0.012834,0.070653]、风格 RF [0.094439,0.175636]、DistilBERT [0.111886,0.209595]、集成 [0.076435,0.156036]。
- `strict_qwen_ai_only.tradeoff`：clean 排名 `[ensemble_avg, distilbert_ft, stylometric_rf, tfidf_logreg]`，attacked 排名 `[ensemble_avg, tfidf_logreg, distilbert_ft, stylometric_rf]`；TF-IDF 4→2、风格 RF 3→4、DistilBERT 2→3，集成仍第 1；rank_changes 只列变化的三项。
- `t5_ai_only`：`attacked_metrics` AUROC：TF-IDF 0.7774（acc 0.70）、风格 RF 0.7083（0.64）、DistilBERT 0.7445（0.655）、集成 0.7758（0.71）；`gaps` AUROC gap 0.1129/0.2351/0.2276/0.2033，acc gap 0.085/0.23/0.26/0.23，平均 AUROC gap 0.194725、acc gap 0.20125；四个 FPR 不变（0.20/0.16/0.15/0.09）；条件攻击成功率 0.10828/0.270115/0.284153/0.244681；paired AUROC gap CI [0.075419,0.149958]/[0.181590,0.295837]/[0.173103,0.292162]/[0.145555,0.259968]。`tradeoff` attacked 排名 `[tfidf_logreg, ensemble_avg, distilbert_ft, stylometric_rf]`，4 个检测器全部换位（TF-IDF 4→1、集成 1→2、DistilBERT 2→3、风格 RF 3→4）。
- `protocol_comparison`：三列 `b52_both_sides_qwen` / `b53_qwen_ai_only` / `b53_t5_ai_only`，每列每检测器含 `auroc_gap/accuracy_gap/fpr_clean/fpr_attacked/fnr_attacked`。关键对照：B52 双向集成 FPR 0.09→0.04、AUROC gap 0.0920；B53 严格 Qwen 集成 FPR 0.09→0.09、AUROC gap 0.1134；B53 T5 集成 FPR 0.09→0.09、AUROC gap 0.2033。B52 的 FPR 下降不能解释为严格 AI-only 攻击结果。
- `timings_sec`：`train_clean=233.630`、`attack_eval=5.729`、`nli=9.698`、`t5_generation=0.0`（复用 T5 缓存）、`total=274.369`。
- 断言 8 条：`provenance_and_strict_ai_only_protocol`、`clean_metrics_reproduce_b52`（max abs diff vs B52 = 0.0，阈值 0.5/0.59/0.715/0.565 一致）、`strict_qwen_attack_records_metrics_with_unchanged_fpr`、`t5_is_lexically_milder_quality_and_detector_gap_recorded`、`nli_semantic_preservation_both_rewriters`、`rank_gap_and_protocol_comparison_recorded`、`bootstrap_and_paired_cis_recorded`、`boundary_and_protocol_correction_recorded`。
- 文档与测试：9.2 试读/论文地图/章末验收同步 B52+B53 与协议纠正；附录 I 新增 `I.B53.1`、`I.B53.2`（跨章加练由 20 题→22 题）；`tests/test_b53_paraphrase_protocol_replication.py`（7 项）；B39/B40/B25 回归测试与 `tools/build_appendices.py` 同步 22 题。
- 边界：仍是两个小改写器（Qwen2.5-1.5B、T5-base）、200 条测试、NLI 非人评、同题共享上下文、单一开放问答域；不是论文 RoBERTa/Binoculars/8 LLM judge 全量复现，不声称 SOTA 检测器、生产鲁棒性或跨改写器/跨域结论；B53 不修改 B52 冻结 JSON（保留为历史协议记录），不改正文 101 条读数、锚点总数与 67 章结构。


## 25. B54 T5 三 seed 稳定性与冷启动系统观测（9.2 `shportko2026paraphrase`）

- `labs/frontier/b54_t5_seed_stability.py` → `outputs/vApp/b54_t5_seed_stability.json`（SHA-256 `f598bbc0279c3ec552ee1e85a8e97a604901153f4bb72506227f064cf2e4301e`）
- 顶层字段：`lab=b54_t5_seed_stability`、`seed=54`、`seeds_t5=[53,54,55]`、`n_anchors=0`、`chapters=["9.2"]`、`probes`、`assertions_total=9`、`assertions_passed=9`、`part_runtime_sec`、`runtime_sec=903.57`、`boundary_note`；探针键 `shportko2026paraphrase`，`kind=cpu_mechanism_probe_stability_extension`。
- 运行模式：`run_mode=cold_no_cache`（最终冻结 JSON 为冷启动无缓存运行；此前缓存复用版 419.725s 用于验证脚本，不覆盖），`provenance.qwen.generation.mode=cold_no_cache`、`n_new=200`、`generation_sec=442.011`、`completion_tokens=8204`、`tokens_per_sec=18.561`；`comparison_to_frozen_b52_cache` 记录 `exact_match_count=200/200`、`word_jaccard_mean=1.0`。T5 seed 53/54/55 均 `n_new=100`、`generation_sec=41.105/42.835/42.152`、`generated_tokens=4143/4190/4025`、`tokens_per_sec=100.791/97.817/95.488`；`provenance.t5.meta["53"].comparison_to_b53_seed53_cache` 记录 `exact_match_count=100/100`、`word_jaccard_mean=1.0`。
- `protocol`：`human_unchanged=true`、`human_unchanged_count=100`、`n_ai_changed=100`、`clean_test_n=200`；严格 AI-only 与 B52/B53 相同（100 条人工原样 + 100 条 AI 改写）。
- `provenance`：HC3 数据 SHA `4d968e1e…`、1,187 题→964 对；Qwen2.5-1.5B GGUF SHA `6a1a2eb6…`；T5 `model.safetensors` SHA `f4a7d691…`；NLI `model.safetensors` SHA `4e4fc497…`；`b52_json_sha256=4d1624b2…`、`b53_json_sha256=9ebfc4fd…`；`detector_training` 含四个检测器配置与阈值 0.5/0.59/0.715/0.565。
- `clean_metrics`：与 B52 逐检测器一致（`max_abs_diff_vs_b52=0.0`）；集成 AUROC 0.9791、acc 0.94；阈值与 B52/B53 完全一致。
- `qwen_strict_ai_only`：与 B53 的严格 Qwen 完全一致——集成 AUROC 0.8657、acc 0.77、FPR 0.09、FNR 0.37；平均 AUROC gap 0.11065、acc gap 0.14875；`qwen_eval_vs_b53` 记录 `b53_mean_auroc_gap=current_mean_auroc_gap=0.11065`、`b53_ensemble_auroc=current_ensemble_auroc=0.8657`、`b53_ensemble_fpr=current_ensemble_fpr=0.09`。`qwen_quality_ai_only.word_jaccard_mean=0.706865`；`qwen_nli.min_bidirectional_entailment_mean=0.526913`。
- `t5_ai_only_by_seed`：键 `"53"/"54"/"55"`，每项含 `quality/nli/evaluation`（evaluation 结构与 B53 的 `strict_qwen_ai_only` 相同：`attacked_metrics/gaps/tradeoff`）。三 seed 关键读数：
  - seed 53：word Jaccard 0.866491、字符 3-gram 0.815883、长度比 1.012879、照抄 3；NLI 最小蕴含 0.510759（≥0.8 比例 0.43）；平均 AUROC gap 0.194725、acc gap 0.20125；集成 AUROC 0.7758、acc 0.71；TF-IDF 0.7774 第 1，集成第 2，DistilBERT 第 3，风格 RF 第 4；四检测器 FPR 均保持 0.09/0.15/0.16/0.20。
  - seed 54：word Jaccard 0.87276、字符 3-gram 0.82551、长度比 1.020378、照抄 1；NLI 最小蕴含 0.518121（≥0.8 比例 0.45）；平均 AUROC gap 0.204475、acc gap 0.21875；集成 AUROC 0.7651、acc 0.67；排名同为 TF-IDF、集成、DistilBERT、风格 RF。
  - seed 55：word Jaccard 0.870316、字符 3-gram 0.821053、长度比 0.977182、照抄 0；NLI 最小蕴含 0.542692（≥0.8 比例 0.46）；平均 AUROC gap 0.2219、acc gap 0.22875；集成 AUROC 0.7528、acc 0.655；排名同为 TF-IDF、集成、DistilBERT、风格 RF。
- `t5_seed_stability`：汇总三 seed——`mean_auroc_gap={mean:0.207033, sd:0.013767, min:0.194725, max:0.2219}`、`mean_accuracy_gap={mean:0.21625, sd:0.013919, min:0.20125, max:0.22875}`、`ensemble_auroc_gap={mean:0.214533, sd:0.011509, min:0.2033, max:0.2263}`、`ensemble_auroc` 均值 0.764567（sd 0.011509）、`word_jaccard_mean` 均值 0.869856（sd 0.00316）、`nli_min_bidirectional_entailment_mean` 均值 0.523857（sd 0.016721）；`t5_word_jaccard_gt_qwen_all_seeds=true`、`t5_mean_auroc_gap_gt_b53_qwen_all_seeds=true`、`tfidf_rank1_count=3`、`ensemble_rank1_count=0`、`all_seeds_fpr_unchanged=true`；`rows` 逐 seed 列出上述行字段。`t5_seed53_vs_b53` 记录 seed 53 与 B53 冻结 JSON 的 gap/集成 AUROC/Jaccard 全部相等。
- `system_observation`：`run_mode=cold_no_cache`、`cold_no_cache=true`、`cpu_count=4`、`torch_num_threads=4`、`peak_rss_mb=3053.2`、`checkpoints_rss_mb={start:749.3, after_qwen:2614.2, after_t5_seed_53:2614.2, after_t5_seed_54:2614.2, after_t5_seed_55:2614.2, after_nli:2614.2, after_detector_training:3053.2, after_eval:3053.2}`；`part_runtime_sec={qwen_generation:442.011, t5_generation:126.092, nli:19.848, train_clean:256.82, attack_eval:52.096, total:903.57}`；`qwen_generation` 的 `completion_tokens/tokens_per_sec=8204/18.561`，T5 三 seed 的 `generated_tokens/tokens_per_sec=4143/100.791、4190/97.817、4025/95.488`。峰值 RSS 是进程高水位（Linux `ru_maxrss`，KiB 换算 MB），不是隔离阶段内存或生产部署时延。
- 断言 9 条：`provenance_and_strict_ai_only_protocol`、`clean_metrics_reproduce_b52`、`t5_three_seed_stability_recorded`、`t5_mean_gap_exceeds_b53_qwen_all_seeds`、`t5_lexical_conservatism_recorded`、`nli_variation_recorded_not_human_eval`、`rank_and_fpr_stability_recorded`、`system_observation_and_run_mode_recorded`、`boundary_and_protocol_correction_recorded`。
- 文档与测试：9.2 追加“B54 稳定性与冷启动复核”段；`docs/appendices/I_cross_chapter_problems.md` 的 I.B53.2 补 B54 三 seed 复核注记；`tests/test_b54_t5_seed_stability.py`（8 项）；README、`data/open/README.md`、HC3 数据卡同步；B54 `n_anchors=0` 台账保持 84 行/83 唯一 + 50 条文献锚点、领域数据 0/18/12。
- 边界：仍为 HC3 `open_qa` 100 对=200 条（100 人工原样 + 100 AI 改写）、Qwen2.5-1.5B 与 T5-base 两个小改写器、单阈值；NLI 非人评、不是语义等价认证；冷启动证明本机同版本同执行者可逐条复现，跨机器/跨 torch/CPU 版本确定性按用户口径不纳入指标；不改 B52/B53 冻结 JSON、不改正文 101 条读数与 67 章结构；不是论文 RoBERTa/Binoculars/8 judge 复现或生产鲁棒性证明。


## 26. B55 Qwen 三 seed 稳定性与冷启动全量复核（9.2 `shportko2026paraphrase`）

- `labs/frontier/b55_qwen_seed_stability.py` → `outputs/vApp/b55_qwen_seed_stability.json`（SHA-256 `6b0f93185babd1fabb60d197e731cd8d5dd4532961612f007991ed5dc60f226a`）
- 顶层字段：`lab=b55_qwen_seed_stability`、`seed=55`、`seeds_qwen=[52,53,54]`、`n_anchors=0`、`chapters=["9.2"]`、`probes`、`assertions_total=9`、`assertions_passed=9`、`runtime_sec=1044.812`、`boundary_note`；探针键 `shportko2026paraphrase`，`kind=cpu_mechanism_probe_seed_stability_extension`。
- 运行模式：`run_mode=cold_no_cache`（最终冻结 JSON 为冷启动无缓存重跑；首轮 1018.165s 因脚本对人工文本的计数断言实现 bug 未采用），`provenance.qwen.meta["52"]` 记录 `n_new=200`、`generation_sec=276.309`、`completion_tokens=8204`、`tokens_per_sec=29.691`；`meta["53"]` 为 `100/142.502/4268/29.95`；`meta["54"]` 为 `100/163.687/4221/25.787`；三 seed 均 `cache_reused=false`。
- `protocol`：`human_unchanged=true`、`human_unchanged_count=100`、`n_ai_changed=100`、`clean_test_n=200`；断言 `provenance_and_strict_ai_only_protocol` 另记录 `human_unchanged_by_seed={"52":true,"53":true,"54":true}`。
- `provenance`：HC3 数据 SHA `4d968e1e…`、1,187 题→964 对；Qwen2.5-1.5B-Instruct GGUF SHA `6a1a2eb6…`（1,117,320,736 字节，Apache-2.0，repo revision `91cad511…`、base revision `989aa798…`）；NLI `model.safetensors` SHA `4e4fc497…`；`b52_json_sha256=4d1624b2…`、`b53_json_sha256=9ebfc4fd…`、`b54_json_sha256=f598bbc0…`；`detector_training` 含四个检测器配置与阈值 0.5/0.59/0.715/0.565。
- `clean_metrics`：与 B52 逐检测器一致（`max_abs_diff_vs_b52=0.0`）；阈值与 B52/B53/B54 一致。
- `qwen_seed52_vs_b53`：9 个字段 `per_field_abs_diff` 全为 0.0，`max_abs_diff=0.0`、`matches_b53_frozen=true`；记录 seed 52 的 `mean_auroc_gap=0.11065`、集成 AUROC 0.8657、acc 0.77、FPR 0.09、词 Jaccard 0.706865、NLI 最小蕴含 0.526913，与 B53 严格 Qwen 完全相等。
- `qwen_seed_stability`：三 seed 汇总——`mean_auroc_gap={mean:0.114442, sd:0.003459, min:0.11065, max:0.117425}`、`mean_accuracy_gap={mean:0.155417, sd:0.007638, min:0.14875, max:0.16375}`、`ensemble_auroc_gap={mean:0.118033, sd:0.004038, min:0.1134, max:0.1208}`、`ensemble_accuracy_gap={mean:0.18, sd:0.01, min:0.17, max:0.19}`、`ensemble_auroc={mean:0.861067, sd:0.004038, min:0.8583, max:0.8657}`、`ensemble_accuracy={mean:0.76, sd:0.01, min:0.75, max:0.77}`、`word_jaccard_mean={mean:0.711837, sd:0.005131, min:0.706865, max:0.717113}`、`char_3gram_jaccard_mean={mean:0.693976, sd:0.005377, min:0.689176, max:0.699786}`、`char_length_ratio_mean={mean:1.133164, sd:0.007635, min:1.125264, max:1.140504}`、`nli_min_bidirectional_entailment_mean={mean:0.521726, sd:0.027687, min:0.491812, max:0.546453}`、`nli_min_entailment_ge_0.8_ratio` 均值 0.493333、`exact_match_count` 均值 0.333333、`all_seeds_fpr_unchanged=true`、`tfidf_rank1_count=1`、`ensemble_rank1_count=2`；`rows` 逐 seed 列出上述行字段。
- 逐 seed 关键读数：seed 52 词 Jaccard 0.706865、NLI 最小蕴含 0.526913（≥0.8 比例 0.48）、平均 AUROC gap 0.11065、集成 AUROC 0.8657、acc 0.77、排名 集成→TF-IDF→DistilBERT→风格 RF；seed 53 为 0.711532/0.491812（0.47）/0.11525/0.8592/0.76、排名 TF-IDF→集成→DistilBERT→风格 RF；seed 54 为 0.717113/0.546453（0.53）/0.117425/0.8583/0.75、排名 集成→TF-IDF→DistilBERT→风格 RF；三 seed 的 FPR 均不变（0.20/0.16/0.15/0.09）。seed 54 有 1 条完全照抄，seed 52/53 为 0。
- `qwen_vs_t5_b54`：Qwen 三 seed 平均 AUROC gap 最大值 0.117425 小于 B54 T5 最小值 0.194725；Qwen 词 Jaccard 最大值 0.717113 小于 T5 三 seed 最小值 0.866491；并列出 T5 对照的 `mean_auroc_gap`/`mean_accuracy_gap`/`word_jaccard_mean` 汇总。
- `system_observation`：`run_mode=cold_no_cache`、`cpu_count=4`、`torch_num_threads=4`、`peak_rss_mb=2979.1`、`checkpoints_rss_mb={start:749.0, after_qwen_seed_52:2612.3, after_qwen_seed_53:2612.3, after_qwen_seed_54:2612.3, after_nli:2612.3, after_detector_training:2979.1, after_eval:2979.1}`；`part_runtime_sec={qwen_generation:582.498, nli:44.059, train_clean:375.384, attack_eval:38.25, total:1044.812}`；`qwen_generation` 三 seed 的 `generation_sec/completion_tokens/tokens_per_sec=276.309/8204/29.691、142.502/4268/29.95、163.687/4221/25.787`。峰值 RSS 是进程高水位（Linux `ru_maxrss`），不是隔离阶段内存或生产部署时延。
- 断言 9 条：`provenance_and_strict_ai_only_protocol`、`clean_metrics_reproduce_b52`、`qwen_three_seed_stability_recorded`、`qwen_seed52_reproduces_b53_frozen_metrics`、`qwen_seed_quality_nli_and_gap_recorded`、`all_seeds_fpr_unchanged`、`qwen_seed_gap_variation_recorded`、`rank_and_fpr_stability_recorded`、`system_observation_and_boundary_recorded`。
- 文档与测试：9.2 追加“B55 Qwen 多 seed 稳定性”段；`docs/appendices/I_cross_chapter_problems.md` 的 I.B53.2 补 B55 Qwen 三 seed 复核注记；`tests/test_b55_qwen_seed_stability.py`（8 项）；README、`data/open/README.md`、HC3 数据卡与 `docs/validation/README.md` 同步；B55 `n_anchors=0` 台账保持 84 行/83 唯一 + 50 条文献锚点、领域数据 0/18/12。
- 边界：仍为 HC3 `open_qa` 100 对=200 条（100 人工原样 + 100 AI 改写）、Qwen2.5-1.5B 与 T5-base 两个小改写器、单阈值；NLI 非人评、不是语义等价认证；Qwen 攻击后排名跨 seed 不稳定，不能把 B53 单 seed 的集成第 1 写成稳定结论；跨机器/跨 torch/CPU 版本确定性按用户口径不纳入指标；不改 B52/B53/B54 冻结 JSON、不改正文 101 条读数与 67 章结构；外部 1000 名读者试读与第三方独立复算尚未真实执行（详见 `docs/validation/README.md`）。
