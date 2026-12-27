# 单一声明与 AI 痕迹检查报告

- 声明来源：`review/round_24/checks/expected_notice.md`
- 声明来源摘要（文件 SHA-256）：`923080f63a9e92c722e094769a99df6186604e2e6ffa7be40fbd3a412b143cae`
- 声明摘要（空白归一化 SHA-256）：`35a2f2d350089a712f23202ef284f31fa35a8216d58962cbaab564609a64bec2`
- 模板档位（notice_profile）：`public_electronic_teaching_edition`
- 检查配置：`review/round_24/checks/disclosure_check.json`
- 检查配置摘要（文件 SHA-256）：`24b33908ec552399bc3376507983fe13fa233e6c26cb637adaa756290034e841`
- 检查载体：5 个
- 结论：NOT CLEAN
- error：40 ｜ warning：0

## 逐载体结果

| 载体 | 模式 | 完整声明次数 | 禁用/过程命中 | 结论 |
|---|---|---:|---:|---|
| `README.md` | full | 0 | 8 | FAIL |
| `book/大模型教科书_v2.3_全本阅读版.md` | full | 0 | 5 | FAIL |
| `dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf` | full | 0 | 8 | FAIL |
| `docs/EDITION_E1_20261227.md` | full | 0 | 4 | FAIL |
| `docs/RELEASE_v2.3-E1.md` | pointer | 0 | 9 | FAIL |

## 目标文件摘要

| 载体 | SHA-256 |
|---|---|
| `README.md` | `47f59dc0c4ed9758dba550cb6eae1c1be7b7d06c730d1e0ea5aa03407f693025` |
| `book/大模型教科书_v2.3_全本阅读版.md` | `d2dc80e654df225e7ede57c176b883acd0f699df568140e5eff24bb94a00901c` |
| `dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf` | `65d45a9bf412a354d742a700acd4241c42de79ff9b83b148c84384c2244322d7` |
| `docs/EDITION_E1_20261227.md` | `13d19bfd639b724331652fa1cfd83472372331f7ef614ac68e8e53fa2996ff58` |
| `docs/RELEASE_v2.3-E1.md` | `4825237d070a373067cdbd5ed571705edaa26fb4267c39ad4a5641ca37cd7bd7` |

## 违规与警告

- ERROR: README.md: 完整声明出现 0 次（要求恰好 1 次）
- ERROR: README.md: simulated_process_claims 命中（第 23 行）：22 轮模拟审稿
- ERROR: README.md: simulated_process_claims 命中（第 23 行）：4 轮模拟法务
- ERROR: README.md: simulated_process_claims 命中（第 23 行）：1000 名合成读者
- ERROR: README.md: simulated_process_claims 命中（第 92 行）：22 轮模拟审稿
- ERROR: README.md: simulated_process_claims 命中（第 92 行）：4 轮模拟法务
- ERROR: README.md: simulated_process_claims 命中（第 93 行）：1000 名合成读者
- ERROR: README.md: simulated_process_claims 命中（第 97 行）：is_simulated=true
- ERROR: README.md: repeated_slogan 命中（第 110 行）：模拟审稿，非正式审稿结论
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: 完整声明出现 0 次（要求恰好 1 次）
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: simulated_process_claims 命中（第 194 行）：is_simulated=true
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: simulated_process_claims 命中（第 234 行）：1000 名合成读者
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: simulated_process_claims 命中（第 234 行）：is_simulated=true
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: simulated_process_claims 命中（第 23074 行）：is_simulated=true
- ERROR: book/大模型教科书_v2.3_全本阅读版.md: simulated_process_claims 命中（第 24773 行）：is_simulated=true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: 完整声明出现 0 次（要求恰好 1 次）
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 46 行）：100 个模拟专家席位
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 70 行）：is_simulated=true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 315 行）：is_simulated=
     true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 407 行）：1000 名合成读者
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 408 行）：is_simulated=true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 69543 行）：is_simulated=true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: simulated_process_claims 命中（第 73301 行）：is_simulated=true
- ERROR: dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf: repeated_slogan 命中（第 79060 行）：模拟审稿，非正式审稿结论
- ERROR: docs/EDITION_E1_20261227.md: 完整声明出现 0 次（要求恰好 1 次）
- ERROR: docs/EDITION_E1_20261227.md: simulated_process_claims 命中（第 31 行）：100 个模拟专家席位
- ERROR: docs/EDITION_E1_20261227.md: simulated_process_claims 命中（第 32 行）：is_simulated=true
- ERROR: docs/EDITION_E1_20261227.md: repeated_slogan 命中（第 6 行）：模拟审稿，非正式审稿结论
- ERROR: docs/EDITION_E1_20261227.md: repeated_slogan 命中（第 48 行）：模拟审稿，非正式审稿结论
- ERROR: docs/RELEASE_v2.3-E1.md: 指针载体缺少指向「生成与审阅说明」/完整披露的指针
- ERROR: docs/RELEASE_v2.3-E1.md: 指针载体缺少可核验的完整披露链接/URL（不能只写关键词）
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 32 行）：22 轮模拟审稿
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 32 行）：100 个模拟专家席位
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 33 行）：4 轮模拟法务
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 33 行）：8 个角色 32 个席位
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 34 行）：1000 名合成读者
- ERROR: docs/RELEASE_v2.3-E1.md: simulated_process_claims 命中（第 34 行）：is_simulated=true
- ERROR: docs/RELEASE_v2.3-E1.md: repeated_slogan 命中（第 4 行）：模拟审稿，非正式审稿结论
- ERROR: docs/RELEASE_v2.3-E1.md: repeated_slogan 命中（第 16 行）：模拟审稿，非正式审稿结论
- ERROR: docs/RELEASE_v2.3-E1.md: repeated_slogan 命中（第 27 行）：模拟审稿，非正式审稿结论
- WARNING: 无
