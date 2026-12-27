#!/usr/bin/env python3
"""LongPIBench 提示注入试点 公开数据最小审计：UCI Adult / Bank Marketing / SMS Spam 的缺失、重复、标签分布与字段级 diff。

运行：python tools/audit_open_data.py
输出：outputs/vApp/open_data_audit.json
只校验不写文件（CI 用）：python tools/audit_open_data.py --no-write

说明：
- 仅统计公开数据集本身的表格结构/缺失/重复/标签分布与文本长度，不做 PII/法务/毒性人工审核；
- Adult 若本目录已放官方 `adult.data` / `adult.test`（UCI 直连下载）与镜像 `adult-all.csv`，
  则做“规范化后逐字段”diff：官方文件字段去首尾空格、跳过 `|` 注释行、去掉 adult.test 标签末尾句点；
  该比较是字段级而非逐字节（官方文件带前导空格与测试标签句点）；
- 未下载官方文件时明确写 `verified=false`，不把镜像当成已逐字节核对。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.utils.jsonio import write_json

OUT_PATH = ROOT / "outputs/vApp/open_data_audit.json"
ADULT_DIR = ROOT / "data/open/uci_adult"
BANK_PATH = ROOT / "data/open/uci_bank_marketing/bank-additional-full.csv"
SMS_PATH = ROOT / "data/open/uci_sms_spam/SMSSpamCollection"
ADULT_COLUMNS = [
    "age", "workclass", "fnlwgt", "education", "education_num", "marital",
    "occupation", "relationship", "race", "sex", "cap_gain", "cap_loss",
    "hours", "country", "income",
]


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rate(n: int, d: int) -> float:
    return round(n / d, 6) if d else 0.0


def _labels(series: pd.Series) -> tuple[dict[str, int], dict[str, float]]:
    counts = {str(k): int(v) for k, v in series.value_counts().items()}
    total = sum(counts.values())
    rates = {k: _rate(v, total) for k, v in counts.items()}
    return counts, rates


def audit_bank() -> dict[str, Any]:
    df = pd.read_csv(BANK_PATH, sep=";")
    n, cols = df.shape
    dup = int(df.duplicated().sum())
    na_cells = int(df.isna().sum().sum())
    unknown_by_col = {
        c: int((df[c].astype(str) == "unknown").sum())
        for c in df.columns
        if df[c].dtype == object and (df[c].astype(str) == "unknown").any()
    }
    unknown_cells = int(sum(unknown_by_col.values()))
    labels, label_rates = _labels(df["y"])
    return {
        "path": "data/open/uci_bank_marketing/bank-additional-full.csv",
        "bytes": BANK_PATH.stat().st_size, "sha256": _sha256(BANK_PATH),
        "n_rows": int(n), "n_cols": int(cols),
        "label_column": "y", "label_counts": labels, "label_rates": label_rates,
        "duplicate_rows": dup, "duplicate_rate": _rate(dup, n),
        "missing_cells": na_cells, "missing_cells_by_column": {},
        "unknown_marker_cells": unknown_cells, "unknown_marker_by_column": unknown_by_col,
        "constant_columns": [c for c in df.columns if df[c].nunique(dropna=False) <= 1],
    }


def audit_adult() -> dict[str, Any]:
    df = pd.read_csv(ADULT_DIR / "adult-all.csv", header=None, names=ADULT_COLUMNS, keep_default_na=False)
    n, cols = df.shape
    dup = int(df.duplicated().sum())
    miss_by_col = {c: int((df[c].astype(str) == "?").sum()) for c in df.columns}
    miss_by_col = {k: v for k, v in miss_by_col.items() if v > 0}
    miss = int(sum(miss_by_col.values()))
    labels, label_rates = _labels(df["income"])
    return {
        "path": "data/open/uci_adult/adult-all.csv",
        "bytes": (ADULT_DIR / "adult-all.csv").stat().st_size,
        "sha256": _sha256(ADULT_DIR / "adult-all.csv"),
        "n_rows": int(n), "n_cols": int(cols),
        "label_column": "income", "label_counts": labels, "label_rates": label_rates,
        "duplicate_rows": dup, "duplicate_rate": _rate(dup, n),
        "missing_marker": "?", "missing_cells": miss, "missing_cells_by_column": miss_by_col,
        "missing_rate": _rate(miss, n * cols),
    }


def audit_sms() -> dict[str, Any]:
    rows: list[tuple[str, str]] = []
    for line in SMS_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        lab, txt = line.split("\t", 1)
        rows.append((lab, txt))
    n = len(rows)
    counts = Counter(lab for lab, _ in rows)
    pair_counts = Counter(rows)
    dup = int(sum(v - 1 for v in pair_counts.values() if v > 1))
    text_labels: dict[str, set[str]] = {}
    for lab, txt in rows:
        text_labels.setdefault(txt, set()).add(lab)
    duplicated_texts = {txt for txt, c in Counter(txt for _, txt in rows).items() if c > 1}
    conflicting = int(sum(1 for v in text_labels.values() if len(v) > 1))
    empty = int(sum(1 for _, txt in rows if not txt.strip()))
    lengths = sorted(len(txt) for _, txt in rows)
    by_label: dict[str, Any] = {}
    for lab in sorted(counts):
        sub = [(l, t) for l, t in rows if l == lab]
        sc = Counter(sub)
        ls = sorted(len(t) for _, t in sub)
        by_label[lab] = {
            "rows": len(sub), "duplicate_rows": int(sum(v - 1 for v in sc.values() if v > 1)),
            "chars_median": int(ls[len(ls) // 2]),
        }
    return {
        "path": "data/open/uci_sms_spam/SMSSpamCollection",
        "bytes": SMS_PATH.stat().st_size, "sha256": _sha256(SMS_PATH),
        "n_rows": n, "n_cols": 2, "label_column": "label",
        "label_counts": {k: int(counts[k]) for k in sorted(counts)},
        "label_rates": {k: _rate(counts[k], n) for k in sorted(counts)},
        "empty_text_rows": empty,
        "duplicate_rows": dup, "duplicate_rate": _rate(dup, n),
        "n_duplicated_text_values": len(duplicated_texts),
        "conflicting_label_texts": conflicting,
        "chars_median": int(lengths[len(lengths) // 2]),
        "chars_p95": int(lengths[min(len(lengths) - 1, int(0.95 * len(lengths)))]),
        "chars_max": int(lengths[-1]),
        "by_label": by_label,
        "parse_note": "按原始物理行解析（label<TAB>text），不做 CSV 引号/换行折叠；共 5,574 行。",
    }


def _read_official(path: Path) -> list[list[str]]:
    out: list[list[str]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.lstrip().startswith("|"):
                continue
            fields = [x.strip() for x in next(csv.reader([line.rstrip("\n")]))]
            out.append(fields)
    return out


def adult_official_diff() -> dict[str, Any]:
    data_path = ADULT_DIR / "official" / "adult.data"
    test_path = ADULT_DIR / "official" / "adult.test"
    if not (data_path.is_file() and test_path.is_file()):
        return {
            "verified": False,
            "status": "official_files_not_bundled",
            "note": "未找到 data/open/uci_adult/official/adult.data 与 adult.test；本报告不能声称已与 UCI 官方字段级核对。",
        }
    off_data = _read_official(data_path)
    off_test = _read_official(test_path)
    # 规范化：官方 adult.test 的标签末尾带句点，统一去掉；字段已 strip。
    norm_data = [row for row in off_data]
    norm_test = []
    for row in off_test:
        row = list(row)
        if row:
            row[-1] = row[-1].rstrip(".")
        norm_test.append(row)
    official_rows = norm_data + norm_test
    mirror_rows: list[list[str]] = []
    with (ADULT_DIR / "adult-all.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.reader(f):
            if row:
                mirror_rows.append([x.strip() for x in row])
    n_min = min(len(official_rows), len(mirror_rows))
    mismatches: list[dict[str, Any]] = []
    n_field_value_mismatch = 0
    n_field_count_mismatch = 0
    for i in range(n_min):
        a, b = official_rows[i], mirror_rows[i]
        if len(a) != len(b):
            n_field_count_mismatch += 1
            if len(mismatches) < 5:
                mismatches.append({"row": i, "field_count": [len(a), len(b)]})
            continue
        for j, (x, y) in enumerate(zip(a, b)):
            if x != y:
                n_field_value_mismatch += 1
                if len(mismatches) < 5:
                    mismatches.append({
                        "row": i, "source": "adult.data" if i < len(norm_data) else "adult.test",
                        "field_index": j, "official": x, "mirror": y,
                    })
    equal = (
        len(official_rows) == len(mirror_rows)
        and n_field_count_mismatch == 0
        and n_field_value_mismatch == 0
    )
    return {
        "verified": bool(equal),
        "status": "field_level_equal_after_normalization" if equal else "field_level_differences_found",
        "official_files": {
            "adult.data": {"bytes": data_path.stat().st_size, "sha256": _sha256(data_path)},
            "adult.test": {"bytes": test_path.stat().st_size, "sha256": _sha256(test_path)},
        },
        "mirror_file": {"bytes": (ADULT_DIR / "adult-all.csv").stat().st_size,
                        "sha256": _sha256(ADULT_DIR / "adult-all.csv")},
        "official_data_rows": len(off_data), "official_test_rows": len(off_test),
        "official_total_rows": len(official_rows), "mirror_rows": len(mirror_rows),
        "row_count_equal": len(official_rows) == len(mirror_rows),
        "field_count_mismatches": n_field_count_mismatch,
        "field_value_mismatches": n_field_value_mismatch,
        "exact_equal_after_normalization": bool(equal),
        "mismatch_examples": mismatches,
        "normalization": "字段逐项 strip；跳过以 | 开头的注释行；adult.test 标签去掉末尾句点；按 adult.data 后 adult.test 的顺序与 adult-all.csv 对比。",
        "byte_level_note": "不是逐字节比较：官方文件字段前导空格与 adult.test 标签句点已在字段级规范化，原始字节哈希各自保留。",
    }


def main(write_output: bool = True) -> dict[str, Any]:
    t0 = time.perf_counter()
    adult = audit_adult()
    bank = audit_bank()
    sms = audit_sms()
    diff = adult_official_diff()
    assertions = [
        _ok(
            "bank_structure_and_placeholder_audit",
            bank["n_rows"] == 41188 and bank["n_cols"] == 21
            and bank["label_counts"] == {"no": 36548, "yes": 4640}
            and bank["duplicate_rows"] == 12 and bank["missing_cells"] == 0
            and bank["unknown_marker_cells"] == 12718,
            {k: bank[k] for k in ("n_rows", "n_cols", "label_counts", "duplicate_rows",
                                  "missing_cells", "unknown_marker_cells")},
        ),
        _ok(
            "sms_structure_and_duplicate_audit",
            sms["n_rows"] == 5574 and sms["label_counts"] == {"ham": 4827, "spam": 747}
            and sms["duplicate_rows"] == 403 and sms["conflicting_label_texts"] == 0
            and sms["empty_text_rows"] == 0,
            {k: sms[k] for k in ("n_rows", "label_counts", "duplicate_rows",
                                 "conflicting_label_texts", "empty_text_rows")},
        ),
        _ok(
            "adult_structure_and_missing_audit",
            adult["n_rows"] == 48842 and adult["n_cols"] == 15
            and adult["label_counts"] == {"<=50K": 37155, ">50K": 11687}
            and adult["missing_cells"] == 6465 and adult["duplicate_rows"] == 52,
            {k: adult[k] for k in ("n_rows", "n_cols", "label_counts", "missing_cells",
                                   "missing_cells_by_column", "duplicate_rows")},
        ),
        _ok(
            "adult_official_field_level_diff_is_honest",
            (diff["verified"] is True and diff["field_value_mismatches"] == 0
             and diff["field_count_mismatches"] == 0 and diff["row_count_equal"])
            or (diff["verified"] is False and diff["status"] == "official_files_not_bundled"),
            {k: diff.get(k) for k in ("verified", "status", "official_total_rows", "mirror_rows",
                                      "field_value_mismatches", "field_count_mismatches")},
        ),
    ]
    result = {
        "schema": "llmbook.open_data_audit.v1",
        "checked_at": "2026-12-25",
        "lab": "open_data_audit",
        "audits": {"uci_adult": adult, "uci_bank_marketing": bank, "uci_sms_spam": sms},
        "adult_official_diff": diff,
        "assertions": assertions,
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "notes": [
            "Bank 的未知值以字符串 unknown 表示，不是 NaN；本审计单列 unknown_marker_cells。",
            "SMS 按原始物理行解析以避免 CSV 引号/换行折叠，得到 5,574 行；重复按 label+text 完全相同计。",
            "Adult 镜像有 52 行完全重复、6,465 个 ? 缺失格；是否保留重复行沿用 领域数据试点 原始文件，未改数据。",
            "所有统计为离线 CPU 机器核对，不是人工逐条内容审核；不声称 PII/法务/毒性已清洗。",
        ],
    }
    if write_output:
        write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-write", action="store_true", help="只运行校验，不覆盖 outputs/vApp/open_data_audit.json")
    args = ap.parse_args()
    r = main(write_output=not args.no_write)
    print(f"audit assertions={r['assertions_passed']}/{r['assertions_total']} runtime={r['runtime_sec']}s")
    for a in r["assertions"]:
        print(f"  [{'PASS' if a['passed'] else 'FAIL'}] {a['name']}: {a.get('detail')}")
    print("adult_official_diff:", {k: r["adult_official_diff"].get(k) for k in
                                   ("verified", "status", "official_total_rows", "mirror_rows",
                                    "field_value_mismatches", "field_count_mismatches")})
    raise SystemExit(0 if r["assertions_passed"] == r["assertions_total"] else 1)
