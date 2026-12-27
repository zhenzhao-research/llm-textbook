# v2.3-E1 发布前模拟彩排报告（9B-1）

**日期**：2026-12-27  
**性质**：**发布前模拟彩排（pre-release rehearsal）**，不是真实外部试读；所有角色均为模拟，真实外部读者 = 0，真实外部机构 = 0。  
**候选冻结**：round 1 zip `16e4c0d2…`（35,952,228 字节）→ round 2 zip `a8a4ebff807f3bbd6bd5edce2a8a128dddefcddbd7f34803e94197fadb32c25a`（36,928,500 字节）。PDF 始终为 `65d45a9b…`（20,320,395 字节，1,505 页）。

## 1. 彩排范围与 50 席五视角

在隔离目录解压候选 zip 后，按 5 类身份各 10 席进行模拟试读；不读取仓库内部文件作为“读者可见内容”：

| 身份组 | 席位 | 模拟席位数 | 本轮反馈 |
|---|---|---:|---|
| 普通 AI 研究员 | P01–P10 | 10 | 10 席通过（仅记录核验点） |
| 顶尖 AI 研究员 | R01–R10 | 10 | 9 席通过；1 席提出 minor（检索记录偏过程化，保留） |
| 大学教授 | U01–U10 | 10 | 8 席通过；1 席 minor 已修；1 席 minor 已知限制 |
| 在校大学生 | S01–S10 | 10 | 10 席通过（含 R2 图片链接复验） |
| 互联网大厂相关从业者 | I01–I10 | 10 | 7 席通过；2 席 major 已修；1 席 minor 已修 |
| 技术签核（T13/T15/T16） | T13、T15、T16 | 3 | 3 席 R2 通过 |

合计 **53 条反馈记录**（50 席五视角 + 3 技术签核），全部 `simulated=true` 且角色标签含 `（模拟）`；详表见 `rehearsal_feedback_log.csv`。

## 2. Round 1 发现与分诊（2 major + 4 minor）

1. **Major M-01（I09，发布工程）**：`02_全本阅读版/大模型教科书_v2.3_全本阅读版.md` 含 147 处 `../plots/*.svg` 图片链接，但 R1 zip 根没有 `plots/` 目录，独立解压后图片全部断链。  
   **处理**：R2 在 zip 根加入 `plots/` 76 张 SVG，交付清单与 Release 说明同步；`check_repo_consistency.py` 新增“打包 Markdown 图片链接必须存在”校验。
2. **Major M-02（I04，数据与合规）**：`LICENSE`、`NOTICE`、`LICENSES/README.md` 引用 `data/scaling_points_chinchilla.csv` 与 `data/scaling_published_coefficients.csv`，但 R1 zip 的 `03_说明与许可/data/` 未包含这两个文件。  
   **处理**：R2 将两份教学整理 CSV 纳入 `03_说明与许可/data/`，交付清单与 Release 说明同步；`check_repo_consistency.py` 校验成员与仓库源逐字节一致。
3. **Minor L-01（I07，技术文档）**：Release 文档写“22 轮模拟审稿，每轮 100 个模拟专家席位”，与历史轮次实际面板规模（如 round_16 为 1000、早期轮无 100 席名单）不符。  
   **处理**：改为“22 轮模拟审稿；当前 v2.3-E1 对应的最近一轮为 100 个模拟专家席位”；复跑读者层扫描 CLEAN。
4. **Minor L-02（U07，课程使用）**：EDITION 的“可核验数据”只给仓库路径 `book/`、`publication/`，单解压 zip 的读者无法直接对应包内路径。  
   **处理**：EDITION 源与包内文档补充 `02_全本阅读版/`、`01_电子教学版/`、`04_构建脚本与源/work_publish/` 包内路径；`check_repo_consistency.py` 增加 EDITION 成员与源一致性校验。
5. **Minor L-03（U09，无障碍）**：PDF 仍有 73 处 overfull、`Tagged: no`，屏幕阅读器结构支持有限。  
   **处理**：不是本轮新引入；EDITION 与 Release 已披露为已知限制，`wontfix` 转入正式出版前清理与无障碍专项，不阻断电子教学版。
6. **Minor L-04（R10，学术阅读）**：正文含 48 个 `### 检索记录` 与 13 条 bullet，内容含过程检查点、候选/排除与 `frontier/search_log.md` 等内部台账路径，读感偏研究工作日志。  
   **处理**：`wontfix`，保留作为“前沿锚点”溯源机制；正式出版前再评估是否改为附录或网页链接。

## 3. Round 2 重建与复验

- 包内文件 175 个；`SHA256SUMS.txt` 173 行（仅不含 `README_交付清单.md` 与自身）；`sha256sum -c` **173/173 OK**。
- 全本 Markdown 图片链接 **147/147 可解析**；`LICENSE`/`NOTICE`/`LICENSES/README.md` 相对引用缺失 **0**。
- 读者层泄漏扫描：7 个公开文档 **CLEAN**（error=0、warning=0）。
- PDF：`pdffonts` 字体全部嵌入，`pdftotext` 可抽取全文；页数 1,505，哈希未变（`65d45a9b…`）。
- 包内构建脚本冒烟：在解压副本执行 `python3 build_publication.py --sample --out book_sample.tex` 返回 0，生成 54,673 字符 LaTeX 小样。
- 仓库一致性：`python3 tools/check_repo_consistency.py --skip-generated` **PASS**，含 zip 成员、图片链接、许可引用与版本声明校验。
- 待发布前最后一步：本次候选由 `fa3392e` 基线 + 工作区未提交修复构建；**未 commit、未 push GitHub、未更新 Release**。正式发布前需提交这些修复并用同一候选 zip 重跑 `verify_release.py` 与发布门。

## 4. 彩排结论

**完成（模拟）**：rounds=2，`open_blocking=0`，`open_major=0`，`open_minor=2`（均为已披露/保留的已知限制）。Round 2 候选包通过发布前模拟彩排，可进入发布门与人工确认；不得将本报告表述为真实外部试读或正式出版审稿。
