# v2.3-B72-E1 电子教学版（GitHub Release）

**发布日期**：2026-12-27  
**性质**：电子教学版 / 非正式出版；模拟审稿，非正式审稿结论；模拟法审阅，非真实律师意见。无 ISBN，未经出版社三审三校。

## 发布资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `大模型教科书_v2.3-B72-E1_电子教学版_A4.pdf` | 20,364,632 字节 | `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8` |
| `大模型教科书_v2.3-B72-E1_电子教学版_20261227.zip` | 39,216,963 字节 | `a6f9d9740732463767c549b3b0c8ee64de442d7dd17c33c9ed62efa20a058497` |

PDF 为 A4，1,518 页；元数据标题为“大模型教科书（v2.3-B72-E1）电子教学版（模拟审稿，非正式审稿结论）”。

完整 zip 包含：电子教学版 PDF、全本阅读版 Markdown、说明与许可、构建脚本与源、交付清单与 SHA256SUMS。**2026-12-27 发布前审阅后重打（round_20/round_21/round_22）**：更新包内 `LICENSE`（补全 `frontier/`、`papers/`、`publication/plots_png/`、`.github/` 与配置元数据适用范围，明确 `data/scaling_*.csv` 的整理/上游许可边界与完整题录）、`NOTICE`、`LICENSES/README.md`、`AI_GENERATION_DISCLOSURE.md`、`README_交付清单.md`（记录 round_20/round_21/round_22 与 legal round_02/round_03/round_04）、`README_构建说明.md`、`build_publication.py`/`convert_svgs.py` 快照，并把 LICENSE/NOTICE 引用的 `data/README.md`、`data/open/README.md`、`data/open/prompt_injections/DATA_CARD.md`、`papers/bibliography.bib` 随包放在 `03_说明与许可/` 下；PDF 与全本正文未改。

## 这一版改了什么

相对 `v2.3-B72` 出版版，E1 **只改**：封面、版本页、页眉版本号、封底声明、PDF 元数据与文件名。  
**不改**：章节、题号、公式、答案、Lab、图、练习册、附录与教师用书；正文与 B72 逐行一致。

按已确认方案，**不逐页加页脚声明**，页脚保持纯页码；“模拟审稿，非正式审稿结论”保留在封面、版本页和封底。

## 审阅与法务（均为模拟）

- **教材审稿团 round_19**（GitHub 发布结构，100 个模拟专家席位）：首轮 CONDITIONAL（3 major），修复后 PASS（模拟）；3 major + 7 minor 全部关闭。正文未重审（沿用 round_18，正文未改）。
- **教材审稿团 round_20**（GitHub 发布版独立复评，100 个模拟专家席位）：首轮 CONDITIONAL（1 major：LICENSE 漏 `frontier/`、`papers/`、`publication/plots_png/`、`.github/` 与配置元数据；2 minor：CONTRIBUTING PDF 口径、模拟口径/轮次索引），修复后 PASS（模拟）；1 major + 2 minor 全部关闭。
- **教材审稿团 round_21**（GitHub 发布版独立复评，100 个模拟专家席位）：首轮 CONDITIONAL（1 major：`data/scaling_*.csv` 的许可归属与上游署名空白；2 minor：CI 未跑 `lint_specs.py`、轮次索引停在 round_20/legal round_02），修复后 PASS（模拟）；1 major + 2 minor 全部关闭。
- **教材审稿团 round_22**（GitHub 发布版独立复评，100 个模拟专家席位）：首轮 CONDITIONAL（1 major：E1 zip 内 LICENSE/NOTICE/LICENSES 引用的 4 个仓库文档缺失；2 minor：scaling 来源题录不完整、轮次索引停在 round_21/legal round_03），修复后 PASS（模拟）；1 major + 2 minor 全部关闭。
- **模拟外部顶级法务团队**（`legal/round_01/`、`legal/round_02/`、`legal/round_03/`、`legal/round_04/`，各 8 个角色 32 席）：**不是真实律师、不构成法律意见**；round_04 独立复核许可/版权、数据、隐私、平台、AI 治理、商标、责任、跨境等，0 blocking（11 项：4 mitigated、3 mitigated_residual_risk、4 accepted_residual）；正式出版/商用前仍需真实律师意见。
- round_18 仍有 3 条 minor open：TB-3-004（长句）、TB-6-003（overfull）、TB-8-001（测评蓝图）。

## 证据边界（请保留）

- 模拟审稿：100 个模拟专家席位（`review/round_18`，B72 全书）+ 100 个模拟专家席位（`review/round_19`，GitHub 发布结构）+ 100 个模拟专家席位（`review/round_20`，GitHub 发布版独立复评）+ 100 个模拟专家席位（`review/round_21`，GitHub 发布版独立复评）+ 100 个模拟专家席位（`review/round_22`，GitHub 发布版独立复评）；门判定 PASS（模拟）。
- 模拟读者：B71 1000 名合成读者（`is_simulated=true`）；理解 0.8953 / 五点 4.1159 / 推荐 8.5470（模拟，非实测）。
- 真实外部验证：0/1000 读者、0 家第三方机构。
- 引用或转载时不要删除“模拟”“非正式审稿结论”“非法律意见”等限定语。

## 校验

```bash
sha256sum -c 大模型教科书_v2.3-B72-E1_电子教学版_SHA256SUMS.txt
```

`dist/` 下的 SHA 文件校验 PDF 与 zip 两个 Release 资产；完整 zip 内还有逐文件 `SHA256SUMS.txt`（99 个文件，不含交付清单与 SHA 文件自身）。
