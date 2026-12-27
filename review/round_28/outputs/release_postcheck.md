# GitHub Release v2.3-E1 发布后一致性复核（round_28）

- 复核时间：2026-12-28（Asia/Shanghai）
- 复核对象：GitHub Release `v2.3-E1`（release id `498908826`，`https://github.com/zhenzhao-research/llm-textbook/releases/tag/v2.3-E1`）
- 授权依据：用户明确回复“好。我认可你的建议，去做吧”，授权 push main、更新 `v2.3-E1` Release 资产与正文、把 tag `v2.3-E1` 移到审稿源码提交 `94f6929`、新建 round_28 复核关闭 `TB-9-015`。
- 发布前备份：`/home/user/Doubao/chats/38461897580526082/release_backup_v2.3-E1_20261228/`（旧 Release JSON 与三个旧资产，未改动）。

## 1. 公开 API 与标签核对

- Release API 返回：tag `v2.3-E1`、release id `498908826`、最近更新 `2026-12-27T22:28:08Z`（即北京时间 2026-12-28 06:28:08）；原始 JSON 见 `outputs/release_api_v2.3-E1.json`。
- GitHub ref `refs/tags/v2.3-E1` 指向 annotated tag 对象 `1958afce812663c1a66bc97c88c6f5093d9f63ae`；该 tag 对象指向 commit `94f69293f6817ad89ba255759d82fc27a43ac117`（`94f6929`），见 `outputs/tag_check.txt` 与 `outputs/tag_ref_v2.3-E1.json`。
- `origin/main` 已快进到 `032f3e2`（round_27 归档提交），包含 `52fe6c9` 源修复与 `94f6929` round_26 归档；`v2.3-E1` 对齐 `94f6929`，与 `release_manifest.json.source.target_commit` 一致。
- 发布通道说明：当前执行环境没有 GitHub Release 写 token / `gh` 登录；经用户授权后，使用一次性 GitHub Actions workflow（临时分支 `release-update-temp`，仅提交 workflow 与 Release 正文）调用仓库 `GITHUB_TOKEN` 替换官方 Release 资产并更新正文；临时分支已删除，仓库 `main` 未保留 workflow 或临时文件。最终验收均以 GitHub 官方 Release 页面与官方下载 URL 为准，未用临时链接替代发布页。

## 2. 官方 Release 资产与下载回验

从官方下载 URL（`https://github.com/zhenzhao-research/llm-textbook/releases/download/v2.3-E1/<name>`）重新下载到 `/tmp/round28_release_downloads/` 并计算 SHA-256：

| 资产名 | 大小（字节） | 下载副本 SHA-256 | 与本地 manifest 一致 |
|---|---:|---|---|
| `llm-textbook_v2.3-E1_teaching-edition_A4.pdf` | 20,319,093 | `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473` | 是 |
| `llm-textbook_v2.3-E1_teaching-edition_20261227.zip` | 36,889,051 | `a7eb38e5fa1f471e8c9114098146f431123ccd70b5dab529dfc33437618b9a4a` | 是 |
| `SHA256SUMS.txt` | 228 | `275bbc2c20a3fc76b2cf9e52ec010392836525855816351f659b9dfd5c3f9305` | 是（校验 PDF 与 zip 两行） |

下载副本哈希记录见 `outputs/release_download_sha256.txt`。`verify_release.py --downloaded-dir /tmp/round28_release_downloads` 已复核通过（12 项全 PASS，0 error / 0 warning，见 `outputs/verify_release.json`）：其中 PDF、zip 与 `SHA256SUMS.txt` 为 GitHub Release 独立资产直接下载；全本 Markdown 从已校验的 zip `02_全本阅读版/` 中解出并比对 SHA-256 `a9c5d1f8…`，checksum 副本以 Release `SHA256SUMS.txt` 同字节文件补齐，以覆盖 manifest 的全部 4 个 artifact。

## 3. Release 正文口径核对

- 旧口径已全部移除：正文不含“22 轮”“100 个模拟专家席位”“1000 名合成读者”。
- 边界声明保留：模拟审稿、模拟法务、模拟读者均为模拟；非正式出版、无 ISBN、未经三审三校；真实外部读者 0 名、真实第三方机构 0 家。
- 新资产信息已写入：PDF 1,505 页、20,319,093 字节、`0d96a609…`；zip 36,889,051 字节、`a7eb38e5…`、178 个文件条目、包内 `SHA256SUMS.txt` 176 行；ASCII 资产名说明与 `sha256sum -c SHA256SUMS.txt` 校验说明保留。
- 源码指针：正文注明 tag `v2.3-E1` 对应提交 `94f6929`。

## 4. 结论

`TB-9-015` 的关闭条件已满足：公开 GitHub Release v2.3-E1 的 PDF、zip 与 `SHA256SUMS.txt` 已与本地候选 manifest 一致，Release 正文已移除旧模拟过程数据并保留边界声明，tag `v2.3-E1` 已对齐源码提交 `94f6929`。本次复核仍为模拟审稿，不构成正式审稿结论。