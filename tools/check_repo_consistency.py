#!/usr/bin/env python3
"""公开仓库一致性门禁：生成物漂移、版本号、行内路径/链接与 SHA-256 声明。

用法：
    python tools/check_repo_consistency.py
    python tools/check_repo_consistency.py --skip-generated   # 快速检查，不重跑生成器

检查项：
1. 重新运行阅读层生成器，逐字节比较受跟踪的生成物，检查后恢复原文件；
2. pyproject.toml 与 llmbook.__version__ 一致；
3. docs/README/全本中的行内代码仓库路径与相对 Markdown 链接存在；
4. README、EDITION、RELEASE、publication/README 中的大小/SHA-256 与本地文件一致；
5. data/open/longpibench/checksums.sha256 与 dist/SHA256SUMS.txt（若存在）校验通过。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GENERATORS = [
    "tools/build_teacher_guide.py",
    "tools/build_package_map.py",
    "tools/build_appendices.py",
    "tools/build_chapter_contracts.py",
    "tools/build_figure_index.py",
    "tools/build_full_reading.py",
]

GENERATED_FILES = [
    "docs/teacher_guide.md",
    "docs/PACKAGE_MAP.md",
    "docs/chapter_contracts.md",
    "docs/figures_index.md",
    "docs/appendices/A_symbols_glossary.md",
    "docs/appendices/B_paper_map.md",
    "docs/appendices/C_diagnostic_test.md",
    "docs/appendices/D_exercise_answers.md",
    "docs/appendices/E_troubleshooting.md",
    "docs/appendices/F_templates.md",
    "docs/appendices/G_engineering_schedule.md",
    "outputs/vApp/appendices.json",
    "outputs/vApp/chapter_contracts.json",
    "book/大模型教科书_v2.3_全本阅读版.md",
]

PATH_PREFIXES = (
    "docs/", "tools/", "llmbook/", "labs/", "outputs/", "plots/", "publication/",
    "frontier/", "data/", "papers/", "tests/", "projects/", "review/", "legal/",
    "reports/", "book/", "scripts/", "dist/",
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_generated(errors: list[str]) -> int:
    original = {rel: (ROOT / rel).read_bytes() for rel in GENERATED_FILES}
    env = dict(os.environ)
    warnings = env.get("PYTHONWARNINGS", "")
    env["PYTHONWARNINGS"] = (warnings + "," if warnings else "") + "error::SyntaxWarning"
    try:
        for script in GENERATORS:
            proc = subprocess.run(
                [sys.executable, script], cwd=ROOT, env=env,
                capture_output=True, text=True, timeout=300,
            )
            if proc.returncode != 0:
                errors.append(f"generator failed: {script} rc={proc.returncode}\n{proc.stderr[-800:]}")
        changed = []
        for rel in GENERATED_FILES:
            now = (ROOT / rel).read_bytes()
            if now != original[rel]:
                changed.append(rel)
        if changed:
            errors.append("generated files out of date: " + ", ".join(changed))
        print(f"[generated] {len(GENERATORS)} generators, drift={len(changed)}")
        return len(changed)
    finally:
        for rel, data in original.items():
            p = ROOT / rel
            if p.read_bytes() != data:
                p.write_bytes(data)


def check_versions(errors: list[str]) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    expected = project["project"]["version"]
    sys.path.insert(0, str(ROOT))
    import llmbook  # noqa: PLC0415
    actual = llmbook.__version__
    if actual != expected:
        errors.append(f"version mismatch: llmbook.__version__={actual!r}, pyproject={expected!r}")
    print(f"[version] llmbook={actual} pyproject={expected}")


def _strip_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def _path_candidate(raw: str) -> str | None:
    s = raw.strip().strip("`")
    if not s or any(ch in s for ch in " \t*?<>{}[]$|\\") or "://" in s or "..." in s:
        return None
    if not s.startswith(PATH_PREFIXES):
        return None
    s = re.sub(r":\d+(?:-\d+)?$", "", s).split("#", 1)[0].rstrip(".,;:")
    if s.endswith("/"):
        s = s[:-1]
    if not s or any(ch in s for ch in "*?<>{}[]$|\\"):
        return None
    # 模板/示例路径，例如 outputs/vNN/chMM.json、docs/volumes/v00–v09/
    if re.search(r"(?:^|/)(?:vNN|chMM|round_NN)(?:_|/|\.|$)", s):
        return None
    if "…" in s or "—" in s or "–" in s:
        return None
    return s


def check_paths(errors: list[str]) -> None:
    md_files = [ROOT / "README.md", ROOT / "publication/README.md"]
    md_files += sorted((ROOT / "docs").rglob("*.md"))
    md_files += [ROOT / "book/大模型教科书_v2.3_全本阅读版.md"]
    # 审计归档（模拟记录）与历史规划稿不是读者正文，其中保留了当时的旧路径；
    # 示例输入 frontier/new_anchors.json 由作者在登记新锚点前自行创建。
    skip_prefixes = ("docs/validation/simulated/",)
    skip_names = ("docs/大模型教科书编写总规划_v2.3_前沿覆盖修订版.md",)
    example_inputs = {"frontier/new_anchors.json"}
    missing: set[tuple[str, str]] = set()
    checked = 0
    for p in md_files:
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(skip_prefixes) or rel in skip_names:
            continue
        text = _strip_fences(p.read_text(encoding="utf-8"))
        for raw in re.findall(r"`([^`\n]+)`", text):
            cand = _path_candidate(raw)
            if not cand or cand in example_inputs:
                continue
            checked += 1
            if not (ROOT / cand).exists():
                missing.add((rel, cand))
        for target in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", text):
            if "://" in target or target.startswith("#") or target.startswith("mailto:"):
                continue
            t = target.split("#", 1)[0]
            if not t or any(ch in t for ch in "*?<>{}[]|"):
                continue
            checked += 1
            if not (p.parent / t).resolve().exists():
                missing.add((rel, target))
    for rel, cand in sorted(missing):
        errors.append(f"missing path reference in {rel}: `{cand}`")
    print(f"[paths] {len(md_files)} markdown files, {checked} references, missing={len(missing)}")


def _check_file_claim(label: str, path: Path, size: int | None, digest: str | None,
                      errors: list[str]) -> None:
    if not path.is_file():
        errors.append(f"{label}: missing file {path.relative_to(ROOT)}")
        return
    if size is not None and path.stat().st_size != size:
        errors.append(f"{label}: size {path.stat().st_size} != declared {size}")
    if digest is not None and sha256(path) != digest:
        errors.append(f"{label}: sha256 {sha256(path)} != declared {digest}")


def check_hashes(errors: list[str]) -> None:
    # 1) README / EDITION 中的全本 Markdown 声明
    book = ROOT / "book/大模型教科书_v2.3_全本阅读版.md"
    book_claims = []
    for doc in ("README.md", "docs/EDITION_E1_20261227.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        m = re.search(r"`book/[^`]+全本阅读版\.md`（?[^，\n]*?([\d,]+) 行[、，] ?([\d,]+) 字节，SHA-256 `([0-9a-f]{64})`", text)
        if not m:
            m = re.search(r"`book/[^`]+全本阅读版\.md`，([\d,]+) 行，([\d,]+) 字节，SHA-256 `([0-9a-f]{64})`", text)
        if not m:
            errors.append(f"{doc}: cannot parse full-reading markdown claim")
            continue
        lines, size, digest = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", "")), m.group(3)
        book_claims.append((doc, lines, size, digest))
    if book.is_file():
        actual_lines = book.read_bytes().count(b"\n")
        for doc, lines, size, digest in book_claims:
            if actual_lines != lines:
                errors.append(f"{doc}: book line count {actual_lines} != declared {lines}")
            _check_file_claim(doc, book, size, digest, errors)
    print(f"[hash] book claims checked={len(book_claims)}")

    # 2) LaTeX 源声明
    tex = ROOT / "publication/book_e1.tex"
    for doc, pattern in (
        ("docs/EDITION_E1_20261227.md", r"`publication/book_e1\.tex`，([\d,]+) 字节，SHA-256 `([0-9a-f]{64})`"),
        ("publication/README.md", r"（([\d,]+) 字节，SHA-256 `([0-9a-f]{64})`）"),
    ):
        text = (ROOT / doc).read_text(encoding="utf-8")
        m = re.search(pattern, text)
        if not m:
            errors.append(f"{doc}: cannot parse LaTeX source claim")
            continue
        _check_file_claim(doc, tex, int(m.group(1).replace(",", "")), m.group(2), errors)
    print("[hash] LaTeX claims checked")

    # 3) RELEASE 表与 dist 资产（dist 不入 git；不存在时跳过而不是失败）
    release = (ROOT / "docs/RELEASE_v2.3-E1.md").read_text(encoding="utf-8")
    assets = {
        "llm-textbook_v2.3-E1_teaching-edition_A4.pdf": ROOT / "dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf",
        "llm-textbook_v2.3-E1_teaching-edition_20261227.zip": ROOT / "dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip",
    }
    checked_assets = 0
    for name, path in assets.items():
        m = re.search(rf"`{re.escape(name)}` \| ([\d,]+) 字节 \| `([0-9a-f]{{64}})`", release)
        if not m:
            errors.append(f"docs/RELEASE_v2.3-E1.md: cannot parse asset row {name}")
            continue
        if path.is_file():
            _check_file_claim(f"RELEASE:{name}", path, int(m.group(1).replace(",", "")), m.group(2), errors)
            checked_assets += 1
    print(f"[hash] release assets present and checked={checked_assets}/2")

    # 4) SHA256SUMS 校验
    for sums, base in (
        (ROOT / "data/open/longpibench/checksums.sha256", ROOT / "data/open/longpibench"),
        (ROOT / "dist/大模型教科书_v2.3-E1_电子教学版_SHA256SUMS.txt", ROOT / "dist"),
    ):
        if not sums.is_file():
            continue
        ok = 0
        for line in sums.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            m = re.match(r"^([0-9a-f]{64})\s+\*?(.+)$", line)
            if not m:
                errors.append(f"{sums.name}: malformed line: {line[:80]}")
                continue
            ascii_to_dist = {
                "llm-textbook_v2.3-E1_teaching-edition_A4.pdf": "大模型教科书_v2.3-E1_电子教学版_A4.pdf",
                "llm-textbook_v2.3-E1_teaching-edition_20261227.zip": "大模型教科书_v2.3-E1_电子教学版_20261227.zip",
            }
            target = base / ascii_to_dist.get(m.group(2).strip(), m.group(2).strip())
            if not target.is_file():
                errors.append(f"{sums.name}: file missing: {m.group(2)}")
            elif sha256(target) != m.group(1):
                errors.append(f"{sums.name}: checksum mismatch: {m.group(2)}")
            else:
                ok += 1
        print(f"[hash] {sums.relative_to(ROOT)} verified={ok}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-generated", action="store_true", help="skip rerunning reading-layer generators")
    args = ap.parse_args()
    errors: list[str] = []
    if not args.skip_generated:
        check_generated(errors)
    check_versions(errors)
    check_paths(errors)
    check_hashes(errors)
    if errors:
        print(f"\nFAILED ({len(errors)}):")
        for e in errors:
            print("-", e)
        return 1
    print("\nOK: repository consistency checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())