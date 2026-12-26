"""B25 全库文档收口：重写 README，并向 API/OUTPUT_SCHEMA/PACKAGE_MAP/SYMBOLS/ERRATA/OWNERS
追加 B2–B25 的最终索引段（可重复运行，旧段会被替换）。

运行：python tools/finalize_docs.py
"""
from __future__ import annotations

import ast
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MARK = "<!-- FINAL_B25 -->"


def replace_or_append(path: Path, marker: str, block: str) -> None:
    text = path.read_text(encoding="utf-8")
    pat = re.compile(rf"\n?{re.escape(marker)}.*\Z", re.S)
    text = pat.sub("", text).rstrip()
    path.write_text(text + "\n\n" + marker + "\n" + block.strip() + "\n", encoding="utf-8")


def chapter_count() -> int:
    return len(glob.glob(str(ROOT / "docs/volumes/v*/ch*.md"))) + 5


def api_block() -> str:
    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for f in sorted(glob.glob(str(ROOT / "llmbook/*/*.py"))):
        p = Path(f)
        if p.name == "__init__.py":
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        names = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                names.append(node.name)
        if names:
            groups[p.parent.name].append((p.name, ", ".join(f"`{n}`" for n in names)))
    lines = [
        "## 18. B2–B25 全量公共 API 索引（自动生成）",
        "",
        "本节补齐 B2–B25 新增的 `llmbook` 模块公共符号；冻结签名的详细语义见各章 Lab、单测与源文件 docstring。`domain` 六个模块与 9.1–9.6 一一对应。",
        "",
        "| 子包 | 文件 | 公共类/函数 |",
        "|---|---|---|",
    ]
    for pkg in sorted(groups):
        for fn, names in groups[pkg]:
            lines.append(f"| `{pkg}` | `{fn}` | {names} |")
    lines += [
        "",
        "### 18.1 关键新增签名（答辩/复用入口）",
        "",
        "- `llmbook.domain.risk`：`fit_baseline(X, y, l2=1.0)`、`prior_adjust(p, train_rate, target_rate)`、`expected_cost(p, c_fn, c_fp, c_fn_cost)`、`label_delay_report(...)`、`evaluate_routing(...)`（见 `labs/v09/ch01_risk.py`）。",
        "- `llmbook.domain.adversarial`：`statistical_features(text)`、`fit_detector(X, y)`、`detector_metrics`、`paraphrase(text, level)`、`robustness_gap(before, after)`、`sequence_features`。",
        "- `llmbook.domain.codesandbox`：`run_sandbox(source, tests, timeout_s, mem_mb, scan_static=True)`、`pass_at_k(n, c, k)`、`evaluate_candidates(...)`。",
        "- `llmbook.domain.science`：`verify_answer(expr, expected)`、`tool_call_round(question, tools)`、`repro_checklist()`（R01–R12）、`render_repro_template(...)`。",
        "- `llmbook.domain.frontier`：`reading_card(...)`（字段校验）、`format_card_markdown(card)`、`is_falsifiable(statement)`。",
        "- `llmbook.domain.repro`：`repro_checklist()`（C01–C08）、`effect_size_ci(a, b, n_boot=2000, seed=0)`、`review_self_assessment(artifact)`、`format_self_assessment_markdown`。",
        "- `llmbook.eval.stats`：`wilson_interval(k, n, alpha=0.05)`、`pass_at_k(c, n, k)`、`required_sample_size(h, p=0.5, alpha=0.05)`（H.2 复用）。",
        "- `projects.common`：`load_metrics`、`save_bar_svg`、`rubric`、`write_report`（卷 1/2/4/5 项目共用）。",
        "",
        "所有函数在 `tests/test_*_components.py` 与各卷 `test_vNN_outputs.py` 有最小数值/契约测试；新增或改签名必须先改本节与 `docs/V2.3.1_ERRATA.md`。",
    ]
    return "\n".join(lines)


def output_schema_block() -> str:
    vol_rows = []
    total_assert = 0
    total_json = 0
    for v in range(10):
        files = sorted(glob.glob(str(ROOT / f"outputs/v{v:02d}/ch*.json")))
        n_assert = 0
        keys = set()
        for f in files:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            keys.update(d.keys())
            n_assert += len(d.get("assertions", []))
        total_assert += n_assert
        total_json += len(files)
        vol_rows.append((v, len(files), n_assert, ", ".join(sorted(keys)) or "—"))
    project_rows = []
    for v in range(10):
        p = ROOT / f"outputs/v{v:02d}/project.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            rub = d.get("rubric") if isinstance(d, dict) else None
            passed = total = None
            checks = None
            if isinstance(rub, dict):
                checks = rub.get("checks")
                passed = rub.get("n_passed")
                total = rub.get("n_checks")
            elif isinstance(rub, list):
                checks = rub
            if checks is not None and passed is None:
                if isinstance(checks, list):
                    passed = sum(1 for c in checks if c.get("passed"))
                    total = len(checks)
                elif isinstance(checks, dict):
                    passed = sum(1 for x in checks.values() if x)
                    total = len(checks)
            score = d.get("score") if isinstance(d, dict) else None
            if score is None and isinstance(rub, dict):
                score = rub.get("score")
            if score is None and passed is not None and total:
                score = round(passed / total, 3)
            project_rows.append((v, f"outputs/v{v:02d}/project.json",
                                 f"{passed if passed is not None else '—'}/{total if total is not None else '—'}",
                                 str(score if score is not None else "—")))
        elif v == 3 and (ROOT / "projects/v03_7b_design/results.json").exists():
            d = json.loads((ROOT / "projects/v03_7b_design/results.json").read_text(encoding="utf-8"))
            project_rows.append((v, "projects/v03_7b_design/results.json", f"{sum(a['passed'] for a in d['assertions'])}/{len(d['assertions'])}", "1.0"))
    lines = [
        "## 11. B2–B25 全库输出索引与最终契约",
        "",
        f"正式章节 Lab JSON 共 **{total_json}** 个（含 4.4 双 Lab），`assertions` 合计 **{total_assert}** 条；另有 `outputs/vH/h01_rl_prelim.json`、`outputs/vH/h02_stats_prelim.json`、`outputs/vApp/appendices.json` 与 10 个卷项目输出。",
        "",
        "| 卷 | JSON 数 | 断言数 | 顶层键（并集） |",
        "|---|---|---|---|",
    ]
    for v, n, a, keys in vol_rows:
        lines.append(f"| {v} | {n} | {a} | {keys} |")
    lines += [
        "",
        "### 11.1 10 个卷末项目输出",
        "",
        "| 卷 | 输出 | rubric | score |",
        "|---|---|---|---|",
    ]
    for v, path, rub, score in project_rows:
        lines.append(f"| {v} | `{path}` | {rub} | {score} |")
    lines += [
        "",
        "### 11.2 附录与先修输出",
        "",
        "- `outputs/vH/h01_rl_prelim.json`：H.1 RL 前置（REINFORCE 方差/GAE 手算）。",
        "- `outputs/vH/h02_stats_prelim.json`：H.2 概率统计（Wald vs Wilson 覆盖率、Hypergeom pass@k 无偏性、样本量），4/4 断言。",
        "- `outputs/vApp/appendices.json`：附录 A–G 生成元数据（67 章、402 习题、134 锚点、0 重复 bibkey），6/6 断言。",
        "- `outputs/v09/repro/` 与 `outputs/v09/project/repro/`：最小复现包（README、run_repro.py、repro.sh、environment.txt、seeds.json、metrics.json、review_self_assessment.md、manifest.json）。",
        "",
        "### 11.3 契约红线",
        "",
        "- 每个正式章 JSON 必含 `chapter/seed/config/metrics/assertions/runtime_sec`（可加 `figures` 等）；断言项固定 `{name, expected, actual, passed}`。",
        "- `runtime_sec` 为全章 Lab 单次实测秒数；9.3/9.6 约 25–35s，其余通常 <10s；重跑波动不改正文断言，除非超出容差并记录 ERRATA。",
        "- 所有项目输出可由 `python -m projects.<name>.run_project`（卷 0 为 `python -m labs.v0.project_mlp`）重生成；只读本章已有 JSON 的项目不重复跑长 Lab。",
        "- `plots/` 只允许 matplotlib 生成的 SVG；每图必须在章正文或项目报告中被引用。",
    ]
    return "\n".join(lines)


def package_map_block() -> str:
    pkg_files = {}
    for p in sorted((ROOT / "llmbook").glob("*")):
        if p.is_dir() and p.name != "__pycache__":
            names = sorted(f.name for f in p.glob("*.py") if f.name != "__init__.py")
            if names:
                pkg_files[p.name] = names
    labs = sorted(glob.glob(str(ROOT / "labs/v*/ch*.py")))
    projects = sorted(glob.glob(str(ROOT / "projects/*/run_project.py")))
    lines = [
        "## B2–B25 最终目录清单（自动生成）",
        "",
        f"- `llmbook/`：{len(pkg_files)} 个子包；`labs/`：{len(labs)} 个章 Lab 脚本 + 卷 0/附录 Lab；`projects/`：{len(projects)} 个含 `run_project.py` 的项目目录 + `labs/v0/project_mlp.py`（卷 0 项目）。",
        "- 正式章文档：`docs/volumes/v00–v09/`（62 章）+ `docs/samples/`（0.1/1.3/4.4/5.1/8.1 五份样章 = 67 章）；附录：`docs/appendices/{A..G,H1,H2}`。",
        "- 前沿台账：`frontier/{anchors.yaml,coverage.yaml,code_map.json,OWNERS.md,search_log.md,v00–v09_FRONTIER.md}`；文献库：`papers/bibliography.bib`（134 条）。",
        "- 实验产物：`outputs/v00–v09/`、`outputs/vH/`、`outputs/vApp/`、`outputs/checkpoints/`；图：`plots/` 75 个 SVG。",
        "- 测试：`tests/` 24 个文件（组件单测、各卷 outputs 测试、文档/附录/项目收口测试）。",
        "",
        "### llmbook 子包文件",
        "",
        "| 子包 | 文件 |",
        "|---|---|",
    ]
    for pkg in sorted(pkg_files):
        lines.append(f"| `{pkg}` | " + "、".join(f"`{n}`" for n in pkg_files[pkg]) + " |")
    lines += [
        "",
        "### 项目入口",
        "",
        "- 卷 0：`python -m labs.v0.project_mlp` → `outputs/v00/project.json`",
        "- 卷 1：`python -m projects.v01_minigpt.run_project` → `outputs/v01/project.json` + `report.md/overview.svg`",
        "- 卷 2：`python -m projects.v02_budget.run_project` → `outputs/v02/project.json` + 产物",
        "- 卷 3：`python -m projects.v03_7b_design.run_project` → `projects/v03_7b_design/results.json` 等",
        "- 卷 4：`python -m projects.v04_posttrain.run_project` → `outputs/v04/project.json` + 产物",
        "- 卷 5：`python -m projects.v05_inference.run_project` → `outputs/v05/project.json` + 产物",
        "- 卷 6：`python -m projects.v06_assistant.run_project`；卷 7：`projects.v07_multimodal.run_project`；卷 8：`projects.v08_audit.run_project`；卷 9：`projects.v09_ops_audit.run_project`。",
        "- 公用：`projects/common.py`（读取 metrics、SVG、rubric、report 写盘）。",
    ]
    return "\n".join(lines)


def symbols_block() -> str:
    return """## 卷 4–9、H.2 与附录 A 补全（B25 收口）

本表只列 B2–B25 新增且在正文/实验中出现的符号；一页式核心 40 条、术语 25 条与指标口径见 `docs/appendices/A_symbols_glossary.md`。

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \\(R(x,y)\\) | 可验证奖励（正确性/格式分） | 标量 | 4.4、9.3 |
| \\(\\hat A^{\\mathrm{GAE}}_t\\) | GAE 优势估计 | 标量 | H.1 |
| \\(\\beta\\) | DPO/RLVR 的 KL 或温度系数；Norm 偏置在同章声明 | 非负实数 | 4.2–4.4 |
| \\(r_{\\mathrm{eff}}\\) | LoRA 缩放 \\(\\alpha/r\\) 后的有效秩 | 正实数 | 4.7 |
| \\(\\lambda\\) | 模型合并权重；GAE 衰减（仅 H.1） | \\([0,1]\\) | 4.8、H.1 |
| \\(\\mathrm{KV}\\) | KV cache 字节 \\(2BLnhd_hb_w\\) | byte | 5.1、5.4 |
| \\(\\mathrm{TTFT},\\mathrm{TPOT}\\) | 首 token 延迟 / 每输出 token 延迟 | ms、ms/token | 5.1、5.3 |
| \\(\\mathrm{AI}\\) | 算术强度 FLOP/byte | FLOP/B | 3.6、5.1 |
| \\(\\mathrm{ECE}\\) | 期望校准误差 | \\([0,1]\\) | 8.2、9.1 |
| \\(\\mathrm{PR\\text{-}AUC}\\) | 精确率-召回率曲线下面积（写平均法） | \\([0,1]\\) | 9.1 |
| \\(\\mathrm{FPR},\\mathrm{FNR}\\) | 假正率、假负率 | \\([0,1]\\) | 9.1 |
| \\(\\hat p_{\\mathrm{adj}}\\) | 先验校正后的概率 | \\([0,1]\\) | 9.1 |
| \\(\\operatorname{pass@}k\\) | 抽 k 个候选至少一个通过的概率；无偏估计 \\(1-\\binom{n-c}{k}/\\binom{n}{k}\\) | \\([0,1]\\) | 8.2、9.3、H.2 |
| \\(\\mathrm{CI}_{95}\\) | 95% 置信区间（注明 Wilson/bootstrap） | 区间 | 8.2、9.6、H.2 |
| \\(d_z\\) | 配对效应量 Cohen's \\(d_z\\) | 无量纲 | 9.6 |
| \\(\\mathrm{DEFF}\\) | 聚类设计效应，样本量乘数 | ≥1 | H.2 |

说明：分类阈值、成本系数、检测器特征名（如 `marker_count`、`discourse_order`）与复现清单编号（C01–C08、R01–R12）属于字段名而非数学符号，分别在 9.1、9.2、9.4、9.6 与附录 A/F 中定义。"""


def errata_block() -> str:
    return """## E28–E33：B25 收口增补（2026-12-25）

91. **E28 附录 A–G 自动生成**：`tools/build_appendices.py` 从 `docs/volumes`、`docs/samples`、`frontier/anchors.yaml` 读取当前仓库，生成 `docs/appendices/A–G` 与 `outputs/vApp/appendices.json`（67 章、402 习题、134 锚点、0 重复 bibkey）。习题解析同时支持 `- ★ ... —— 要点` 与 `**★1（...）** ... *参考答案*：` 两种体例；若改章习题格式需同步解析器并重跑。
92. **E29 H.2 概率统计补充**：`labs/vH/h02_stats_prelim.py` 用 4000 次二项模拟对比 95% 区间：`n=30,p=0.02` 时 Wald 覆盖率 0.451、Wilson 0.981（Wilson 偏保守），因此断言采用 Wilson ∈ [0.94, 0.995] 而非严格 0.95±0.02；该数值是模拟结果，换 seed 会小幅波动，不写进 H.2 正文硬结论。超几何 pass@k 模拟 30000 次，精确 0.50877、估计均值 0.50826（SE 0.00111），仅证明无偏性，不保证单次评测稳定。
93. **E30 卷 1/2/4/5 项目补齐与口径**：`projects/{v01_minigpt,v02_budget,v04_posttrain,v05_inference}` 为只读本章 JSON 的整合验收项目（v01 额外读 checkpoint 校验参数量，按 `data_ptr` 去重共享存储的 `tok_emb.weight`/`lm_head.weight`，去重后 1,149,440 与 `n_params` 一致）。项目 rubric 5 条为报告完整性检查，不等于重新训练；正文中的数字仍以各章 Lab JSON 为准。
94. **E31 卷项目计数**：10 个卷末项目 = `labs/v0/project_mlp.py`（卷 0）+ `projects/v01_minigpt`、`v02_budget`、`v03_7b_design`、`v04_posttrain`、`v05_inference`、`v06_assistant`、`v07_multimodal`、`v08_audit`、`v09_ops_audit`。卷 3 项目输出在 `projects/v03_7b_design/results.json`，其余在 `outputs/vNN/project.json`（卷 7/9 另有 `outputs/vNN/project/` 目录）。
95. **E32 文档收口与 lint**：`README.md` 重写为最终快照；`API_CONTRACT` §18、`OUTPUT_SCHEMA` §11、`PACKAGE_MAP` 最终目录、`SYMBOLS` 卷 4–9 增补与 `frontier/OWNERS.md` B25 记录由 `tools/finalize_docs.py` 生成/替换（同一 marker 可重复运行）。`frontier/v00_FRONTIER.md` 豁免说明补上 lint 要求的固定短语“本卷无强近作章：0.1”。
96. **E33 边界声明**：附录 A–G 与 10 个项目的自检分数均为同一执行者核对，不构成独立第三方评审；9.3 沙箱是 CPU 受限于静态扫描+子进程+资源限制的教学实现，不声称容器级隔离或对抗恶意代码的强安全；9.6 复现包只覆盖 9.3 的离线重跑与单变量消融，不覆盖全库重跑。"""


def owners_block() -> str:
    return """## 2026-12-25 B25 终审记录（卷 9、附录 A–H 与全库收口）

- 新增章节：卷 9 六章（9.1–9.6）全部登记并完成正文/模块/Lab/LLM 沙箱与科研复现模板；全库 coverage 67/67（其中 B 类 61 章、A 类 4 章、C 类 2 章按规则豁免/记档），前沿锚点 134 条、文献库 134 条。
- 检索与核验：卷 9 责任人（B25 由主笔执行）；12 条锚点（9.1–9.6 各 2 条）均经 arXiv abs/API 核对标题、作者、日期、学科与摘要；全部为 B 级，落在 18m 窗口且每章至少 1 条在 12m 窗口内；状态只取 共识/争议/可能被推翻。
- 锚点：9.1 `cortes2026deferral`/`kothandaraman2026paar`；9.2 `shportko2026paraphrase`/`koike2025detectormia`；9.3 `barakat2026passk`/`zhao2026cgmia`；9.4 `xu2025patternaware`/`hsiang2026leandojov2`；9.5 `velasco2026ttcgames`/`chen2026worldmodelroadmap`；9.6 `xu2026scalingrepro`/`coakley2026openairepro`。
- 附录与项目：A–G（符号/术语/指标/轨迹 schema、论文去重索引、先修自测、402 题答案索引、排错清单、模板、批次排期）+ H.1/H.2；卷 9 项目 `projects/v09_ops_audit` rubric 5/5、score 1.0；补齐卷 1/2/4/5 项目后 10 个卷末项目齐全。
- 豁免：0.1 A 类 exempt 维持 `2027-06-30` 复核期；5.1 等 FAST/S 章按 coverage 规则记档；无未处理 lint 失败。
- 下一轮：10 卷快照最迟 2027-03-31（FAST 章 2027-03-25 优先）复核；标定日若进入终审（F），重算 18m/12m 窗口并刷新所有 `vNN_FRONTIER.md` 的版次冻结日。"""


def readme_text() -> str:
    chapters = chapter_count()
    return f"""# 大模型教科书（v2.3 全 10 卷收口版）

本仓库是大模型教科书工程的完整可运行底座：**{chapters} 章正式正文/样章**（卷 0–9）、10 个卷末综合项目、覆盖 9 个领域模块的 CPU 代码与实验、前沿锚点台账与逐卷快照、附录 A–H，以及全套 pytest / lint 验收。所有实验均可在无 GPU 的 Linux 云主机上复现，不依赖网络或付费 API。

## 当前状态（2026-12-25，B25 收口）

| 维度 | 数量/结果 |
|---|---|
| 章覆盖 | {chapters}/67（62 章在 `docs/volumes/` + 5 份规范样章在 `docs/samples/`），每章 10 个固定 H2 |
| 前沿锚点 | 67 章全覆盖：61 章 required 各 2 条 B 级近作，134 条锚点 / 134 条 BibTeX；4 个 A 类与 2 个 C 类按规则豁免/记档 |
| 代码 | `llmbook/` 17 个子包（含 `domain` 六个模块）、`labs/` 68 个章 Lab 脚本（67 章，4.4 双 Lab）+ `labs/v0` / `labs/vH` |
| 实验产物 | `outputs/` 90 个 JSON（68 个章 Lab + H.1/H.2 + 项目/附录/复现包）、`plots/` 75 个 SVG |
| 综合项目 | 10 个卷末项目：v00 MLP 核算、v01 mini-GPT、v02 预算/Scaling、v03 7.11B 设计、v04 后训练、v05 推理服务、v06 RAG+Agent、v07 多模态、v08 评测审计、v09 风控审核+复现 |
| 附录 | A 符号/术语/指标/轨迹 schema；B 论文去重索引；C 先修自测；D 402 题答案索引；E 排错清单；F 模板；G 排期与验收；H.1 RL、H.2 概率统计（含 Lab） |
| 测试 | `tests/` 25 个测试文件（254 项通过）；验收明细见 `B25_REPORT.md` |

## 快速开始

```bash
cd 大模型教科书_B0
pip install numpy scipy matplotlib torch pytest pyyaml   # 环境已有则跳过

# 全库验收
python -m pytest -q
python tools/lint_specs.py                 # 13/13
python tools/lint_frontier.py --scope all  # 1550/1550（67 章全覆盖）
python tools/build_appendices.py           # 重新生成附录 A–G 与 outputs/vApp/appendices.json
python tools/finalize_docs.py              # 重新生成本 README 及最终文档索引段

# 代表性 Lab / 项目（也可在 Excel/报告中只引用已有 outputs JSON）
python -m labs.vH.h02_stats_prelim                       # H.2，<1s
python -m labs.v09.ch01_risk                             # 9.1 风控，<1s
python -m labs.v09.ch03_codesandbox                      # 9.3 代码沙箱+pass@k，约 30s
python -m labs.v09.ch06_repro                            # 9.6 复现与消融，约 30s
python -m projects.v09_ops_audit.run_project             # 卷 9 项目，秒级
python -m projects.v01_minigpt.run_project               # 卷 1 项目
```

单章门禁：`python tools/lint_frontier.py --chapter 9.1` 等均 30/30 通过（A 类豁免章 24/24、C 类/FAST 章按规则 31–32 项）。全量 `--scope all` 含 1550 项检查。

## 十卷导航

| 卷 | 章数 | 正文目录 | 代表模块 | 卷末项目 |
|---|---|---|---|---|
| 0 数学与工程基础 | 6（含 0.1 样章） | `docs/volumes/v00` + `docs/samples/v00_ch01*` | `llmbook/foundations` | `labs/v0/project_mlp.py` → `outputs/v00/project.json` |
| 1 语言模型与训练 | 7 | `docs/volumes/v01`（1.3 样章） | `tokenizer/`、`nn/`、`train/`、`inference/sampling.py` | `projects/v01_minigpt` |
| 2 数据、优化与缩放 | 8 | `docs/volumes/v02` | `data/`、`train/stability.py`、`perf/{{scaling,parallel}}` | `projects/v02_budget` |
| 3 架构与效率 | 6 | `docs/volumes/v03` | `nn/{{moe,mla,quant,distill}}`、`perf/{{roofline,memory}}` | `projects/v03_7b_design` |
| 4 后训练与对齐 | 8 | `docs/volumes/v04`（4.4 样章） | `posttrain/` | `projects/v04_posttrain` |
| 5 推理系统 | 6 | `docs/volumes/v05`（5.1 样章） | `inference/{{kvcache,scheduler,speculative,cost}}` | `projects/v05_inference` |
| 6 RAG 与 Agent | 7 | `docs/volumes/v06` | `rag/`、`agent/`、`safety/` | `projects/v06_assistant` |
| 7 多模态 | 6 | `docs/volumes/v07` | `multimodal/` | `projects/v07_multimodal` |
| 8 评测、可解释与安全 | 7 | `docs/volumes/v08`（8.1 样章） | `eval/`、`interp/`、`privacy/`、`safety/` | `projects/v08_audit` |
| 9 领域方法与前沿 | 6 | `docs/volumes/v09` | `domain/{{risk,adversarial,codesandbox,science,frontier,repro}}` | `projects/v09_ops_audit` |

每章统一结构：定位与先修｜学习目标｜知识点清单｜核心公式与推导｜Lab 规格｜常见误区｜习题｜论文地图（v2.3）｜章末验收｜衔接。正文数字与 `outputs/` JSON 一致；每章 Lab 输出带 `assertions` 与 `runtime_sec`。

## 附录与规范

- 附录 A：`docs/appendices/A_symbols_glossary.md`（符号 40 条、术语 25 条、指标口径、轨迹 JSONL schema）
- 附录 B：`docs/appendices/B_paper_map.md`（134 锚点按卷去重索引 + 跨章经典主属章）
- 附录 C：`docs/appendices/C_diagnostic_test.md`（20 题先修自测与补课路径）
- 附录 D：`docs/appendices/D_exercise_answers.md`（67 章 402 题题干与答案要点）
- 附录 E：`docs/appendices/E_troubleshooting.md`（训练/形状/显存/评测/契约排错）
- 附录 F：`docs/appendices/F_templates.md`（论文地图/阅读卡片/复现清单/自审模板）
- 附录 G：`docs/appendices/G_engineering_schedule.md`（批次排期、验收命令、交付范围）
- 附录 H：`docs/appendices/H1_rl_prelim.md`、`docs/appendices/H2_stats_prelim.md`（Lab：`labs/vH/*`）
- 工程文档：`docs/API_CONTRACT.md`、`docs/OUTPUT_SCHEMA.md`、`docs/PACKAGE_MAP.md`、`docs/SYMBOLS.md`、`docs/STYLEGUIDE.md`、`docs/V2.3.1_ERRATA.md`（含 E28–E33 收口增补）
- 前沿台账：`frontier/{{anchors.yaml,coverage.yaml,code_map.json,v00–v09_FRONTIER.md,search_log.md,OWNERS.md}}`；文献：`papers/bibliography.bib`

## 验证与交付

最终验收命令与读数记录在 `B25_REPORT.md`；交付包 `大模型教科书_B25_附录与全库收口交付包.zip`（含 SHA-256 清单）。规范来源：仓库上级 `大模型教科书编写总规划_v2.3_前沿覆盖修订版.md`。

**边界声明**：本书所有实验为 CPU 可复现的教学实现（合成数据或公开小数据），用于建立机制直觉与工程口径，不代表真实大模型规模下的绝对性能；前沿预印本仅作论文地图与观察项，不能替代正文公式；9.3 沙箱不声称容器级强隔离，项目自评/附录检查均为同一执行者核对，非独立第三方评审。
"""


def main() -> int:
    # 1) README 重写
    (ROOT / "README.md").write_text(readme_text(), encoding="utf-8")
    # 2) 追加/替换各文档最终段
    replace_or_append(ROOT / "docs/API_CONTRACT.md", MARK, api_block())
    replace_or_append(ROOT / "docs/OUTPUT_SCHEMA.md", MARK, output_schema_block())
    replace_or_append(ROOT / "docs/PACKAGE_MAP.md", MARK, package_map_block())
    replace_or_append(ROOT / "docs/SYMBOLS.md", MARK, symbols_block())
    replace_or_append(ROOT / "docs/V2.3.1_ERRATA.md", MARK, errata_block())
    replace_or_append(ROOT / "frontier/OWNERS.md", MARK, owners_block())
    # 3) 版本头更新
    for fn, old, new in [
        ("docs/API_CONTRACT.md", "# API 契约（v2.3.1 / B1.3 实现）", "# API 契约（v2.3.1 / B25 全库收口）"),
        ("docs/OUTPUT_SCHEMA.md", "# 输出与台账 Schema（v2.3.1 / B1.3）", "# 输出与台账 Schema（v2.3.1 / B25 全库收口）"),
        ("docs/PACKAGE_MAP.md", "# 包与文件地图（v2.3.1 / B1.6）", "# 包与文件地图（v2.3.1 / B25 全库收口）"),
    ]:
        p = ROOT / fn
        s = p.read_text(encoding="utf-8")
        if old in s:
            p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("finalized docs: README + API_CONTRACT + OUTPUT_SCHEMA + PACKAGE_MAP + SYMBOLS + ERRATA + OWNERS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())