"""B37 深度扩写进度：最后七篇短章（2.4、2.5、2.7、2.8、3.2、3.3、3.6）达到 8000 中文字符，结构与 Lab 读数一致。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPANDED = [
    ("docs/volumes/v02/ch07.md", "outputs/v02/ch07.json", "labs.v02.ch07_scaling"),
    ("docs/volumes/v02/ch08.md", "outputs/v02/ch08.json", "labs.v02.ch08_longctx"),
    ("docs/volumes/v02/ch04.md", "outputs/v02/ch04.json", "labs.v02.ch04_objectives"),
    ("docs/volumes/v02/ch05.md", "outputs/v02/ch05.json", "labs.v02.ch05_stability"),
    ("docs/volumes/v03/ch02.md", "outputs/v03/ch02.json", "labs.v03.ch02_attention_variants"),
    ("docs/volumes/v03/ch03.md", "outputs/v03/ch03.json", "labs.v03.ch03_flash_attention"),
    ("docs/volumes/v03/ch06.md", "outputs/v03/ch06.json", "labs.v03.ch06_roofline"),
]

H2 = [
    "定位与先修", "学习目标", "知识点清单", "核心公式与推导", "Lab 规格",
    "常见误区", "习题", "论文地图（v2.3）", "章末验收", "衔接",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b37_seven_chapters_deep_and_well_formed():
    for rel, out, lab in EXPANDED:
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        for h in H2:
            assert f"\n## {h}\n" in t, (rel, h)
        assert "v2.3 正式正文" in t, rel
        assert "**输出文件**：" in t and "**图表**：" in t
        assert f"`{out}`" in t, (rel, out)
        assert f"python -m {lab}" in t, (rel, lab)
        assert "### 实测读数与断言" in t, rel
        assert "前沿锚点（2 条，2026-12-25 核验）" in t, rel
        assert "\n  1. **`" in t and "\n  2. **`" in t, rel
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel
        assert t.count("**详解**：") == 10, (rel, t.count("**详解**："))
        data = load(out)
        assert len(data["assertions"]) >= 5 and all(a["passed"] for a in data["assertions"]), out
        assert f"runtime_sec={data['runtime_sec']:.3f}" in t, (rel, data["runtime_sec"])


def test_b37_scaling_and_longctx_match_json():
    m = load("outputs/v02/ch07.json")["metrics"]
    fit = m["fit_exponents"]
    assert fit["n_points"] == 208
    assert abs(fit["alpha"] - 0.3393976961910073) < 1e-12
    assert abs(fit["beta"] - 0.28437946866215735) < 1e-12
    assert fit["l_inf"] == 1.69
    boot = m["bootstrap"]["ci"]
    assert abs(boot["alpha"]["p05"] - 0.3150401400065414) < 1e-12
    assert abs(boot["beta"]["p95"] - 0.30535657455478304) < 1e-12
    alloc = {r["budget_flops"]: r for r in m["allocation"]}
    assert round(alloc[1e21]["params"]) == 2187076064
    assert round(alloc[1e21]["tokens"]) == 76205244730
    assert alloc[1e21]["extrapolated"] is False
    assert alloc[1e23]["extrapolated"] is True
    body = (ROOT / "docs/volumes/v02/ch07.md").read_text(encoding="utf-8")
    assert "runtime_sec=1.252" in body and "1.573" not in body
    assert "2.187\\text{B}" in body and "76.21\\text{B}" in body

    m8 = load("outputs/v02/ch08.json")["metrics"]
    means = {int(k): round(v, 2) for k, v in m8["needle_by_position"]["mean_by_length"]["original"].items()}
    assert means == {64: 1.0, 128: 1.0, 256: 0.96, 384: 0.44, 512: 0.36}
    assert m8["needle_by_position"]["mean_by_length"]["interpolated"]["512"] == 1.0
    body = (ROOT / "docs/volumes/v02/ch08.md").read_text(encoding="utf-8")
    assert "0.6230" in body and "P(X\\ge5)" in body


def test_b37_objectives_and_stability_match_json():
    m = load("outputs/v02/ch04.json")["metrics"]
    assert m["n_targets"]["fim"] == 72 and m["n_targets"]["clm"] == 256
    pack = m["pack_mask_check"]
    assert pack["doc_lengths"] == [12, 16, 10] and pack["n_targets"] == 35
    assert pack["cross_visible_pairs"] == 0 and pack["leakage_free"] is True
    body = (ROOT / "docs/volumes/v02/ch04.md").read_text(encoding="utf-8")
    assert "500" in body and "runtime_sec=4.138" in body

    m5 = load("outputs/v02/ch05.json")["metrics"]
    runs = {(r["lr"], r["n_accum"]): r for r in m5["scan"]}
    assert runs[(0.003, 4)]["n_spikes"] == 1 and runs[(0.003, 4)]["spike_steps"] == [24]
    assert runs[(0.01, 1)]["n_spikes"] == 4
    assert runs[(0.01, 4)]["val_end"] == min(r["val_end"] for r in m5["scan"])
    body = (ROOT / "docs/volumes/v02/ch05.md").read_text(encoding="utf-8")
    assert "54" in body and "runtime_sec=14.381" in body


def test_b37_attention_variants_flash_and_roofline_match_json():
    m2 = load("outputs/v03/ch02.json")["metrics"]
    assert m2["headline_scheme"] == "MLA-r64"
    r128 = next(r for r in m2["schemes"] if r["name"] == "MLA-r128")
    assert abs(r128["max_abs_err"] - 3.7848949432373047e-06) < 1e-15
    body = (ROOT / "docs/volumes/v03/ch02.md").read_text(encoding="utf-8")
    assert "3.78\\times10^{-6}" in body and "runtime_sec=0.623" in body

    m3 = load("outputs/v03/ch03.json")["metrics"]
    scan = {r["tile"]: r for r in m3["tile_scan"]}
    assert scan[16]["io_bytes_tiled"] == 327680
    assert scan[64]["io_bytes_tiled"] == 131072
    assert scan[4]["io_reduction_ratio"] == 0.5882352941176471
    body = (ROOT / "docs/volumes/v03/ch03.md").read_text(encoding="utf-8")
    assert "runtime_sec=0.805" in body and "327,680" in body

    d6 = load("outputs/v03/ch06.json")
    m6, hw = d6["metrics"], d6["hardware"]
    assert hw["bw_gbps_peak"] == 24.40960488697651
    assert hw["peak_tflops"] == 0.12671996173817102
    assert m6["ridge_point"] == 5.191397498030832
    assert abs(m6["est_time_s"] - 28.559554805088396) < 1e-9
    assert m6["decode_sweep"][2]["bound"] == "memory"
    assert m6["decode_sweep"][3]["bound"] == "compute"
    assert m6["decode_sweep"][3]["batch"] == 8
    body6 = (ROOT / "docs/volumes/v03/ch06.md").read_text(encoding="utf-8")
    assert "runtime_sec=0.068" in body6 and "19.4246" not in body6
    assert "28.560" in body6 and "5.1914" in body6


def test_b37_no_control_char_or_broken_escape_corruption():
    """B37 全库清洗：正式正文/附录/样章不得含 Python 转义误生成的控制字符或断开的 LaTeX 命令。"""
    bad = []
    for folder in ("docs/volumes", "docs/appendices", "docs/samples"):
        for p in sorted((ROOT / folder).rglob("*.md")):
            t = p.read_text(encoding="utf-8")
            ctrl = [hex(ord(c)) for c in t if ord(c) < 32 and c != "\n"]
            if ctrl:
                bad.append((str(p), "ctrl", sorted(set(ctrl))))
            for frag in ("\nrac{", "\nrat", "\npprox", "\ni g", "\notin[", "\nho_t"):
                if frag in t:
                    bad.append((str(p), "frag", frag))
    assert not bad, bad
