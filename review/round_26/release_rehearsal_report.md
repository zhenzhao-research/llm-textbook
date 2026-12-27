# v2.3-E1 发布前模拟彩排报告（round_25，9B-1）

> **round_26 归属说明（2026-12-28）**：本报告继承自 `review/round_25`，不是 round_26 新执行的发布彩排。round_26 仅抽检当前 PDF/zip 哈希仍与报告第 3 节所列一致，并因本轮新发现 `CITATION.cff` 读者层泄漏与公开 GitHub Release 旧资产而判定阶段 9 为 BLOCK；fix 后须重建候选并重新彩排/复验，不得沿用本报告作为新候选的通过证据。

**日期**：2026-12-28  
**性质**：**发布前模拟彩排（pre-release rehearsal）**，不是真实外部试读；所有角色均为同一模型模拟，真实外部读者 = 0，真实外部机构 = 0。  
**复核轮次**：`review/round_25`（承接 `review/round_24` 的 3 blocking + 3 major 整改复核）。  
**候选冻结**：最终 zip `a53dced33a96988b2e7687aa0996be77ae3aeeff9e2ac99447e77b3ab607df10`（36,887,909 字节，178 个成员）；PDF `4b5aff3537fdcf17cc11ea675fc67ee870a14e698996653bcf7d9a1458c44776`（1,505 页，20,318,280 字节）。

## 1. 彩排范围与角色覆盖

按 v2.5.2 `release_manifest_spec.md` §4.5 的彩排反馈 schema 执行两轮模拟彩排，覆盖 T1–T16 共 16 个角色、每轮 16 条、合计 32 条反馈记录；全部 `simulated=true`，所有 `role_label` 均带「（模拟）」，每行 severity 仅使用 `blocking`/`major`/`minor`。`rehearsal.code_roles_required=true`，T9、T10 代码角色均在两轮记录中。

| 轮次 | 记录数 | 覆盖角色 | 未关闭 blocking/major |
|---|---:|---|---:|
| round 1 | 16 | T1–T16 | 0（3 条 major 均在 R2 前修复） |
| round 2 | 16 | T1–T16 | 0 |

## 2. Round 1 发现与处置

1. **Major（T13，交付清单与包内校验）**：R1 候选的交付清单把全本 Markdown 行数误写为 26,090（实际 26,088），包内 `SHA256SUMS.txt` 需随最终文件重建。  
   **处置**：修正交付清单行数，按统一映射重建 zip 与包内校验；R2 复核 178 个成员、176 条包内校验全部 OK（`sha256sum -c` 176/176 OK），全包同 basename 内容冲突 0 处。
2. **Major（T15，单一声明覆盖）**：R1 检查配置只列 5 个声明载体，`book/README.md` 与 `publication/delivery_readme.md` 也承载完整声明但未纳入检查。  
   **处置**：纳入检查后共 7 个载体（6 个 full + 1 个 pointer），运行 `check_disclosure_once.py` 得到 `检查载体：7`、`error：0`、`结论：CLEAN`；`scan_reader_leaks.py` 扫描 9 个文件、跳过 0、error 0、warning 0、CLEAN；权威声明源 `publication/disclosure_block.md` 的 SHA-256 为 `923080f63a9e92c722e094769a99df6186604e2e6ffa7be40fbd3a412b143cae`。
3. **Major（T16，生成器漂移）**：R1 复跑发现新增 3 个工具脚本后 `docs/PACKAGE_MAP.md` 仍写「工具脚本 26 个」，全量 `check_repo_consistency.py` 报 `drift=1`。  
   **处置**：运行 `tools/build_package_map.py` 更新为 29 个工具；复跑全量 `check_repo_consistency.py` 得 `6 generators, drift=0`，全部检查通过。

## 3. Round 2 重建与复验

- 包内文件 **178** 个；`SHA256SUMS.txt` **176** 行（不含 `README_交付清单.md` 与自身）；解压后 `sha256sum -c` **176/176 OK**；同 basename 内容冲突 **0**（三份易重名 README 已在包内改名为 `README_许可说明.md`、`README_数据说明.md`、`README_开放数据说明.md`）。
- 全本 Markdown：26,088 行、3,931,204 字节、SHA-256 `7581923e23df2bbba3c926edd2867faf1773f2e6575ebf2b2a44d55d0947721d`；PDF 1,505 页、20,318,280 字节、SHA-256 `4b5aff3537fdcf17cc11ea675fc67ee870a14e698996653bcf7d9a1458c44776`。
- 单一声明：7 个载体 CLEAN（error=0）；读者层泄漏扫描：9 个文件 CLEAN（跳过 0、error=0、warning=0）。
- 自动验证：`pytest` 417 passed / 3 warnings；`lint_chapters`、`lint_frontier`、`lint_specs`、`audit_readings`、`audit_depth`、`audit_open_data --no-write` 全部 exit 0；`check_repo_consistency.py` 全量检查（含 6 个生成器 `drift=0`）通过；首通 Lab `python3 -m labs.v00.ch01_lowrank` 退出码 0、`all_passed=True`。
- 发布证据链：`release_policy.json` 与 `build_release_manifest.py` 生成的 `release_manifest.json` 均指向 `round_25`；`verify_release.py` 通过；`gate_runner.py` 阶段 9 全部条件通过后给出 PASS（模拟）。
- 累计矩阵归属：`objective_matrix.csv`（360 条）与 `assessment_blueprint.csv`（360 条）承接 `round_18` 并经 `round_24` 导入复核，`round_25` 以同内容与哈希登记；`release_prerequisites_complete` 复核 `coverage=100%`（360/360）、`blueprint 360/360`、`cold_read_filled PASS`。
- 边界：本次模拟彩排不是真实外部试读；真实外部读者与机构仍为 0；未执行 git push、未更新 GitHub Release。

## 4. 彩排结论

**完成（模拟）**：rounds=2，`open_blocking=0`，`open_major=0`；已知限制保留为 2 条 minor（PDF 73 处 overfull 且 `Tagged: no`；部分图表依赖颜色/alt text 偏弱）。最终候选包通过发布前模拟彩排，可进入发布门与人工确认；不得将本报告表述为真实外部试读或正式出版审稿。