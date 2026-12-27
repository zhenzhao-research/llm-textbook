"""跨 CPU/BLAS 的 JSON 数值比较辅助：结构与非数值内容必须完全一致，浮点数允许微小误差。"""
from __future__ import annotations

import math


def assert_json_close(actual, expected, *, rel: float = 1e-6, abs: float = 1e-8, path: str = "root"):
    """比较两份 JSON 结构。

    确定性试点会重新运行数值实验；不同 CPU SIMD/OpenBLAS 内核可能产生 1e-11 量级的
    浮点差异，因此非数值字段精确比较，浮点数按相对/绝对容差比较，整数精确比较。
    """
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: 期望 dict，实际 {type(actual).__name__}"
        missing = set(expected) - set(actual)
        extra = set(actual) - set(expected)
        assert not missing and not extra, f"{path}: 键集合不同，缺失={sorted(missing)}，多出={sorted(extra)}"
        for key in expected:
            assert_json_close(actual[key], expected[key], rel=rel, abs=abs, path=f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: 期望 list，实际 {type(actual).__name__}"
        assert len(actual) == len(expected), f"{path}: 长度不同 {len(actual)} != {len(expected)}"
        for i, (a, e) in enumerate(zip(actual, expected)):
            assert_json_close(a, e, rel=rel, abs=abs, path=f"{path}[{i}]")
    elif isinstance(expected, bool) or expected is None or isinstance(expected, str):
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"
    elif isinstance(expected, int) and isinstance(actual, int):
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"
    elif isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        assert math.isfinite(actual) and math.isfinite(expected), f"{path}: 非有限值 {actual!r} / {expected!r}"
        assert math.isclose(actual, expected, rel_tol=rel, abs_tol=abs), (
            f"{path}: {actual!r} != {expected!r}（rel={rel}, abs={abs}）"
        )
    else:
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"