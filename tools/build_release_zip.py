#!/usr/bin/env python3
"""构建 v2.3-E1 电子教学版发布 zip，并生成包内交付清单与 SHA256SUMS。"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from disclosure_source import notice_markdown  # noqa: E402

PDF = ROOT / "dist" / "大模型教科书_v2.3-E1_电子教学版_A4.pdf"
BOOK = ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md"
TEX = ROOT / "publication" / "book_e1.tex"
ZIP = ROOT / "dist" / "大模型教科书_v2.3-E1_电子教学版_20261227.zip"
DELIVERY = ROOT / "publication" / "delivery_readme.md"
TEMPLATE = ROOT / "publication" / "delivery_readme_template.md"
TOP = "大模型教科书_v2.3-E1_电子教学版_20261227"
DATE_TIME = (2026, 12, 27, 0, 0, 0)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pdf_pages(path: Path) -> int:
    import re
    import subprocess

    out = subprocess.check_output(["pdfinfo", str(path)], text=True)
    m = re.search(r"^Pages:\s+(\d+)", out, flags=re.M)
    if not m:
        raise SystemExit("cannot read PDF page count")
    return int(m.group(1))


def build_members() -> dict[str, Path]:
    members: dict[str, Path] = {
        "01_电子教学版/大模型教科书_v2.3-E1_电子教学版_A4.pdf": PDF,
        "02_全本阅读版/大模型教科书_v2.3_全本阅读版.md": BOOK,
        "03_说明与许可/AI_GENERATION_DISCLOSURE.md": ROOT / "AI_GENERATION_DISCLOSURE.md",
        "03_说明与许可/LICENSE": ROOT / "LICENSE",
        "03_说明与许可/LICENSES/MIT.txt": ROOT / "LICENSES" / "MIT.txt",
        "03_说明与许可/LICENSES/README_许可说明.md": ROOT / "LICENSES" / "README.md",
        "03_说明与许可/NOTICE": ROOT / "NOTICE",
        "03_说明与许可/data/README_数据说明.md": ROOT / "data" / "README.md",
        "03_说明与许可/data/open/README_开放数据说明.md": ROOT / "data" / "open" / "README.md",
        "03_说明与许可/data/open/prompt_injections/DATA_CARD.md": ROOT / "data" / "open" / "prompt_injections" / "DATA_CARD.md",
        "03_说明与许可/data/scaling_points_chinchilla.csv": ROOT / "data" / "scaling_points_chinchilla.csv",
        "03_说明与许可/data/scaling_published_coefficients.csv": ROOT / "data" / "scaling_published_coefficients.csv",
        "03_说明与许可/papers/bibliography.bib": ROOT / "papers" / "bibliography.bib",
        "03_说明与许可/电子教学版说明_20261227.md": ROOT / "docs" / "EDITION_E1_20261227.md",
        "04_构建脚本与源/大模型教科书_v2.3_全本阅读版.md": BOOK,
        "04_构建脚本与源/work_publish/book_e1.tex": TEX,
        "04_构建脚本与源/work_publish/book_e1_chapters.txt": ROOT / "publication" / "book_e1_chapters.txt",
        "04_构建脚本与源/work_publish/book_template.tex": ROOT / "publication" / "book_template.tex",
        "04_构建脚本与源/work_publish/build_publication.py": ROOT / "publication" / "build_publication.py",
        "04_构建脚本与源/work_publish/convert_svgs.py": ROOT / "publication" / "convert_svgs.py",
        "04_构建脚本与源/publication/disclosure_block.md": ROOT / "publication" / "disclosure_block.md",
        "04_构建脚本与源/tools/disclosure_source.py": ROOT / "tools" / "disclosure_source.py",
        "04_构建脚本与源/tools/sync_disclosure.py": ROOT / "tools" / "sync_disclosure.py",
        "README_仓库首页.md": ROOT / "README.md",
    }
    for p in sorted((ROOT / "publication" / "plots_png").glob("*.png")):
        members[f"04_构建脚本与源/work_publish/plots_png/{p.name}"] = p
    for p in sorted((ROOT / "plots").glob("*.svg")):
        members[f"plots/{p.name}"] = p
    return members


def render_delivery(members: dict[str, Path], sums_count: int) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    book_lines = BOOK.read_bytes().count(b"\n")
    repl = {
        "%%DISCLOSURE_BLOCK%%": notice_markdown(),
        "%%PDF_PAGES%%": f"{pdf_pages(PDF):,}",
        "%%PDF_SIZE%%": f"{PDF.stat().st_size:,}",
        "%%PDF_SHA%%": sha256_file(PDF),
        "%%BOOK_LINES%%": f"{book_lines:,}",
        "%%BOOK_SIZE%%": f"{BOOK.stat().st_size:,}",
        "%%BOOK_SHA%%": sha256_file(BOOK),
        "%%TEX_SIZE%%": f"{TEX.stat().st_size:,}",
        "%%TEX_SHA%%": sha256_file(TEX),
        "%%SUMS_COUNT%%": f"{sums_count:,}",
    }
    for k, v in repl.items():
        tpl = tpl.replace(k, v)
    if "%%" in tpl:
        raise SystemExit("delivery template still has unreplaced placeholders")
    return tpl


def write_member(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(f"{TOP}/{name}", date_time=DATE_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ZIP))
    args = ap.parse_args()
    for p in (PDF, BOOK, TEX):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")
    members = build_members()
    data_map: dict[str, bytes] = {}
    for rel, src in members.items():
        if not src.is_file():
            raise SystemExit(f"missing member source: {rel} <- {src}")
        data_map[rel] = src.read_bytes()

    # 防止同名 README 等文件解压覆盖：同名文件只允许内容相同
    groups: dict[str, set[str]] = {}
    for rel, data in data_map.items():
        groups.setdefault(Path(rel).name, set()).add(sha256_bytes(data))
    conflicts = {k: v for k, v in groups.items() if len(v) > 1}
    if conflicts:
        raise SystemExit(f"same basename with conflicting contents: {sorted(conflicts)}")

    delivery = render_delivery(members, len(data_map)).encode("utf-8")
    DELIVERY.write_bytes(delivery)
    data_map["README_交付清单.md"] = delivery

    sums_lines = [
        f"{sha256_bytes(data_map[rel])}  ./{rel}"
        for rel in sorted(data_map)
        if rel != "README_交付清单.md"
    ]
    sums = ("\n".join(sums_lines) + "\n").encode("utf-8")
    data_map["SHA256SUMS.txt"] = sums

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in sorted(data_map):
            write_member(zf, rel, data_map[rel])
    out.write_bytes(buf.getvalue())
    print(f"wrote {out} ({out.stat().st_size:,} bytes, sha256={sha256_file(out)})")
    print(f"members={len(data_map)} | inner SHA256SUMS lines={len(data_map) - 2}")
    print(f"delivery readme={DELIVERY} ({DELIVERY.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())