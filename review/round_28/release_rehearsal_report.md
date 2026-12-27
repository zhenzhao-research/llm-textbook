> round_28 继承说明：本报告正文为 round_27 发布前模拟彩排的原始记录（彩排时点公开 Release 尚未更新，故第 4 节保留当时状态）；round_28 仅做发布后一致性复核，发布动作与回验结果见 `outputs/release_postcheck.md`。

# 发布前模拟彩排报告 — round_27（大修后候选）

- 彩排性质：发布前模拟彩排（simulated rehearsal），不是真人试读、不是正式出版三审三校，不替代真实外部验证。
- 彩排轮次：rounds=1（1 轮，覆盖 T5/T14/T16 + T13/T15 + T9/T10；全部角色标注“（模拟）”）。
- 候选包：`dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip`，36,889,051 字节，SHA-256 `a7eb38e5fa1f471e8c9114098146f431123ccd70b5dab529dfc33437618b9a4a`（candidate_sha256）。
- 候选 PDF：`dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf`，20,319,093 字节，1,505 页，SHA-256 `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473`。
- 候选全本：`book/大模型教科书_v2.3_全本阅读版.md`，3,932,086 字节，SHA-256 `a9c5d1f8a2f9f22105c4a3f983767d3caeeb00d09327fb2427892b6fd6e32d7b`。
- 冻结时点：候选在彩排前已定稿；彩排期间未改动任何候选文件或 zip，候选摘要与 `release_manifest.json` 的 rehearsal.candidate_sha256 一致。

## 1. 彩排范围与角色

- T5（模拟）：首通命令、学习路径、读者层可读性。
- T9/T10（模拟）：5 章 Lab 入口、`PACKAGE_MAP`、pytest 与仓库一致性。
- T13/T14/T15（模拟）：学时口径、单一声明与载体、公开文档术语与措辞。
- T16（模拟）：发布包完整性、校验和、公开 Release 交付面核对。

## 2. 实跑与核验结果

- 首通命令 `python3 -m labs.v00.ch01_lowrank` 退出码 0，输出 `all_passed=True`；符合书稿“首个成功承诺”。
- 学习路径与章首学时：67 章合计 534.0h；路径 A 153h（19 章）、B 322h（41 章 + 4 项目）、C 222.5h（28 章）、D 269.5h（34 章）、E 534h（67 章 + 10 项目），A–D 求和差值均为 0。
- 5 章 Lab 规格首段均有 `**运行**：\`python -m ...\``：2.7、2.8、3.2、3.3、3.4；`docs/PACKAGE_MAP.md` 三篇样章核心模块分别为 `llmbook/foundations/linalg.py`、`llmbook/posttrain/grpo.py`、`llmbook/inference/kvcache.py`。
- 完整机检：`pytest -q` 417 passed；`lint_chapters` 6/6；`lint_frontier` 122/122；`lint_specs` 13/13；`check_repo_consistency.py` 全部通过（6 个生成器 drift=0、3200 路径引用 missing=0、hash/zip/checksums 通过）。
- 读者层与单一声明：`scan_reader_leaks.py` 13 个目标文件 CLEAN（skip=0、error=0）；`check_disclosure_once.py` 8 个载体 CLEAN（full 6 + pointer 2；error=0、warning=0）。
- 包完整性：zip 178 个成员、包内 SHA256SUMS 176 行、同名 basename 冲突 0；外层 SHA256SUMS 校验 PDF 与 zip 两行。

## 3. 反馈与关闭情况

- 反馈日志：`review/round_27/rehearsal_feedback_log.csv`，7 条记录，全部 simulated=true、role_label 含“（模拟）”。
- 全部 7 条均为 minor 级别并通过复核关闭（status=verified），无 blocking、无 major、无 open 项；open_blocking=0、open_major=0。
- 彩排没有发现需要改动候选的新缺陷；候选在彩排后保持冻结。

## 4. 公开 Release 交付面核对

- GitHub Release `v2.3-E1` 仍存在且可访问（published 2026-12-26T22:07:07Z），但仍是旧资产：PDF 20,320,395 字节 SHA-256 `65d45a9b…`、zip 36,928,500 字节 SHA-256 `a8a4ebff…`，正文仍写“22 轮、100 个模拟专家席位、1000 名合成读者”。
- 本地候选已更新，但本轮未获得用户上传授权，未 push、未修改 Release、未推 tag；因此本轮彩排只证明“本地候选可发布前复核”，不证明公开下载副本已更新。
- 该不一致登记为未关 blocking `TB-9-015`，交由发布门如实呈现；本彩排报告不将状态写成 PASS。

## 5. 结论与边界

- 彩排状态：complete（模拟）；范围：本地候选资产与读者层；公开 Release 不在本轮已交付范围。
- 真实外部读者 0 名、真实第三方机构 0 家；全部审阅角色均为同一模型模拟，不产生正式审稿结论。
- 后续若获用户明确授权 push 并更新 Release，应在更新后重新核对公开资产 SHA-256、Release 正文与本地 manifest，再重跑阶段 9 门禁。