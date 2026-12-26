"""5.1 KV cache / FLOPs / roofline 估算测试。"""

from __future__ import annotations

import pytest

from llmbook.config import GPTConfig, param_count
from llmbook.inference.kvcache import kv_cache_bytes
from llmbook.perf.flops import count_flops, flops_mlp, roofline
from llmbook.perf.roofline import inference_estimate

pytestmark = pytest.mark.fast


def test_kv_cache_textbook_example():
    assert kv_cache_bytes(32, 32, 128, 4096, 4, 2) == 8 * 1024**3
    assert kv_cache_bytes(32, 32, 128, 4096, 4, 1) == 4 * 1024**3
    assert kv_cache_bytes(2, 4, 8, 16, 1, 2) == 2 * 1 * 2 * 16 * 4 * 8 * 2


def test_kv_cache_validation():
    with pytest.raises(ValueError):
        kv_cache_bytes(0, 1, 1, 1)


def test_flops_mlp_and_count_flops():
    out = flops_mlp(4, [8, 8], 2, tokens=10)
    # params = (4*8+8)+(8*8+8)+(8*2+2)=40+72+18=130
    # linear macs = 32+64+16=112, flops = 2*10*112 = 2240
    assert out["params"] == 130
    assert out["linear_flops"] == 2240
    assert out["total_flops"] == 2240 + 10 * (8 + 8 + 2)

    cfg = GPTConfig(n_layer=2, d_model=8, n_head=2, d_ff=16, vocab_size=32)
    P = param_count(cfg)
    res = count_flops(cfg, 5)
    assert res["params"] == P
    assert res["linear_flops"] == 2 * P * 5
    assert res["attention_flops"] == 4 * 2 * 5 * 5 * 8
    assert res["total_flops"] == res["linear_flops"] + res["attention_flops"]


def test_roofline_switch():
    r = roofline(10.0, 100.0, 10.0)
    assert r["ridge_point"] == 10.0
    assert r["bound"] == "compute"  # I == ridge 归入 compute
    assert roofline(9.99, 100.0, 10.0)["bound"] == "memory"
    assert roofline(10.01, 100.0, 10.0)["bound"] == "compute"


def test_inference_estimate_contract_and_bounds():
    cfg = GPTConfig(n_layer=4, d_model=128, n_head=4, d_ff=512, vocab_size=1000)
    est = inference_estimate(cfg, 256, 64, B=1, dtype_bytes=2, bw_gbps=10.0, flops_peak_tps=0.2)
    for key in [
        "params_M", "weights_bytes", "kv_cache_bytes", "prefill_flops",
        "decode_flops_per_step", "mem_read_per_step", "ai_prefill", "ai_decode",
        "bound_prefill", "bound_decode", "ttft_ms_est", "tpot_ms_est",
        "tokens_per_s_est", "batch", "seq_len_in", "seq_len_out",
        "dtype_bytes", "bw_gbps", "flops_peak_tps", "seed",
    ]:
        assert key in est
    assert est["decode_flops_per_step"] == 2 * param_count(cfg)
    assert est["bound_decode"] == "memory"
    assert est["bound_prefill"] == "compute"
    assert est["ai_decode"] < est["ai_prefill"]
    assert est["ttft_ms_est"] > 0 and est["tpot_ms_est"] > 0
    assert est["kv_cache_bytes"] == kv_cache_bytes(4, 4, 32, 320, 1, 2)