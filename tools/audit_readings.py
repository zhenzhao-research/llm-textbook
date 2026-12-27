#!/usr/bin/env python3
"""正文关键数字 vs 冻结 JSON 的轻量自动一致性门禁。

读 frontier/readings_manifest.yaml：逐条从 JSON 取值、按 fmt 渲染，确认正文包含该读数，
并检查 stale 列表中的旧读数不再出现。只覆盖已登记的关键读数，不声称覆盖全书每个数字。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.utils.jsonio import write_json

MANIFEST = ROOT / "frontier/readings_manifest.yaml"
OUT_JSON = ROOT / "outputs/vApp/audit_readings.json"


def _get_path(obj: Any, path: str) -> Any:
    cur = obj
    for part in path.split("."):
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\[(\d+)\])?", part)
        if not m:
            raise KeyError(f"bad path part: {part}")
        key, idx = m.group(1), m.group(2)
        cur = cur[key]
        if idx is not None:
            cur = cur[int(idx)]
    return cur


def _render(value: Any, fmt: str, transform: str | None = None) -> str:
    if transform == "pct":
        value = float(value) * 100.0
    if fmt == "sci_short":
        return f"{float(value):.2e}".replace("e-0", "e-").replace("e+0", "e+")
    if fmt == "int":
        return str(int(value))
    return format(value, fmt)


def main() -> dict[str, Any]:
    doc = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    cache: dict[str, str] = {}

    def text_of(rel: str) -> str:
        if rel not in cache:
            cache[rel] = (ROOT / rel).read_text(encoding="utf-8")
        return cache[rel]

    checks: list[dict[str, Any]] = []
    for e in doc.get("entries", []):
        raw = json.loads((ROOT / e["json"]).read_text(encoding="utf-8"))
        try:
            val = _get_path(raw, e["path"])
            rendered = _render(val, e["fmt"], e.get("transform"))
            found = rendered in text_of(e["file"])
            checks.append({
                "id": e["id"], "file": e["file"], "json": e["json"], "path": e["path"],
                "value": val, "rendered": rendered, "found": found, "ok": bool(found),
            })
        except Exception as exc:  # noqa: BLE001
            checks.append({
                "id": e["id"], "file": e.get("file"), "json": e.get("json"), "path": e.get("path"),
                "error": f"{type(exc).__name__}: {exc}", "ok": False,
            })

    stale_checks: list[dict[str, Any]] = []
    for s in doc.get("stale", []):
        text = text_of(s["file"])
        for tok in s.get("tokens", []):
            present = tok in text
            stale_checks.append({"file": s["file"], "token": tok, "present": present, "ok": not present})

    failed = [c for c in checks if not c["ok"]] + [c for c in stale_checks if not c["ok"]]
    data = {
        "schema": "llmbook.audit_readings.v1",
        "checked_at": doc.get("updated_at", ""),
        "manifest": str(MANIFEST.relative_to(ROOT)),
        "n_checks": len(checks),
        "n_checks_passed": sum(1 for c in checks if c["ok"]),
        "n_stale_checks": len(stale_checks),
        "n_stale_passed": sum(1 for c in stale_checks if c["ok"]),
        "all_ok": not failed,
        "checks": checks,
        "stale_checks": stale_checks,
        "failed": failed,
        "note": "轻量人工登记门禁：只验证 manifest 覆盖的读数与旧值黑名单；新增章节/读数需补 manifest。",
    }
    write_json(OUT_JSON, data)
    return data


if __name__ == "__main__":
    r = main()
    print(f"readings={r['n_checks_passed']}/{r['n_checks']} stale={r['n_stale_passed']}/{r['n_stale_checks']} all_ok={r['all_ok']}")
    for c in r["checks"]:
        if not c["ok"]:
            print("FAIL", c)
    for c in r["stale_checks"]:
        if not c["ok"]:
            print("STALE", c)
    raise SystemExit(0 if r["all_ok"] else 1)
