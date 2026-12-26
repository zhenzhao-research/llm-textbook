"""性能与并行估算：FLOPs、roofline 与 2.6 分布式显存/通信计算器。"""

from .bench import bench_cpu_bandwidth, bench_cpu_matmul
from .ddp_demo import launch_ddp_demo
from .flops import count_flops, flops_mlp, roofline
from .parallel import estimate_memory, estimate_traffic, exact_param_count
from .roofline import decode_step_estimate, estimate_intensity, inference_estimate, roofline_bound, training_step_estimate
from .memory import activation_bytes, count_io, kv_bytes, weight_bytes
from .scaling import (
    bootstrap_band,
    bootstrap_fit,
    compute_allocation,
    fit_powerlaw,
    load_points,
    load_published_coefficients,
    predict_loss,
)

__all__ = [
    "bench_cpu_bandwidth",
    "bench_cpu_matmul",
    "count_flops",
    "flops_mlp",
    "roofline",
    "inference_estimate",
    "estimate_intensity",
    "roofline_bound",
    "training_step_estimate",
    "decode_step_estimate",
    "weight_bytes",
    "activation_bytes",
    "kv_bytes",
    "count_io",
    "exact_param_count",
    "estimate_memory",
    "estimate_traffic",
    "launch_ddp_demo",
    "load_points",
    "fit_powerlaw",
    "predict_loss",
    "compute_allocation",
    "bootstrap_fit",
    "bootstrap_band",
    "load_published_coefficients",
]
