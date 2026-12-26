"""2.6 真跑部分：CPU 多进程 Gloo DDP 与单进程全量梯度对齐演示。

只做极小 MLP 的一步 SGD 对照：
- 单进程：全批量 12 条样本求平均交叉熵并反传、更新；
- 多进程 DDP：把 12 条样本均分给 N 个进程，每进程本地平均损失反传，
  DDP 默认对梯度做 all-reduce 求平均；若分片等长，所得梯度应与全批量平均一致。
不把 CPU 2–4 进程演示冒充多机 TP/PP 或 GPU 通信性能测试。
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from typing import Any

import torch
import torch.distributed as dist
import torch.nn as nn
import torch.nn.functional as F
import torch.multiprocessing as mp

SEED = 42
INIT_SEED = 1234
GLOBAL_BATCH = 12
INPUT_DIM = 4
HIDDEN_DIM = 12
OUTPUT_DIM = 3
LR = 0.1
TOLERANCE = 1e-6


def _make_model() -> nn.Module:
    return nn.Sequential(
        nn.Linear(INPUT_DIM, HIDDEN_DIM),
        nn.ReLU(),
        nn.Linear(HIDDEN_DIM, OUTPUT_DIM),
    )


def _make_batch() -> tuple[torch.Tensor, torch.Tensor]:
    g = torch.Generator().manual_seed(SEED + 7)
    x = torch.randn(GLOBAL_BATCH, INPUT_DIM, generator=g)
    y = torch.randint(0, OUTPUT_DIM, (GLOBAL_BATCH,), generator=g)
    return x, y


def _init_state() -> dict[str, torch.Tensor]:
    torch.manual_seed(INIT_SEED)
    model = _make_model()
    return {k: v.detach().clone() for k, v in model.state_dict().items()}


def _flat_params(model: nn.Module) -> torch.Tensor:
    return torch.cat([p.detach().reshape(-1) for p in model.parameters()])


def _flat_grads(model: nn.Module) -> torch.Tensor:
    grads = []
    for p in model.parameters():
        if p.grad is None:
            grads.append(torch.zeros_like(p).reshape(-1))
        else:
            grads.append(p.grad.detach().reshape(-1))
    return torch.cat(grads)


def _single_process_reference() -> dict[str, Any]:
    torch.set_num_threads(1)  # B40: 与 DDP worker 同线程数，避免参考梯度归约顺序抖动
    x, y = _make_batch()
    model = _make_model()
    model.load_state_dict(_init_state())
    optimizer = torch.optim.SGD(model.parameters(), lr=LR)
    optimizer.zero_grad(set_to_none=True)
    logits = model(x)
    loss = F.cross_entropy(logits, y)
    loss.backward()
    grads = _flat_grads(model).clone()
    optimizer.step()
    params = _flat_params(model).clone()
    return {
        "loss": float(loss.detach().item()),
        "grads": grads,
        "params": params,
        "grad_norm": float(grads.norm().item()),
    }


def _ddp_worker(rank: int, world_size: int, init_file: str, result_file: str) -> None:
    torch.set_num_threads(1)
    os.environ.setdefault("GLOO_SOCKET_IFNAME", "lo")
    dist.init_process_group(
        backend="gloo",
        init_method=f"file://{init_file}",
        rank=rank,
        world_size=world_size,
    )
    try:
        x, y = _make_batch()
        shard = GLOBAL_BATCH // world_size
        x_local = x[rank * shard:(rank + 1) * shard]
        y_local = y[rank * shard:(rank + 1) * shard]
        model = _make_model()
        model.load_state_dict(_init_state())
        ddp_model = nn.parallel.DistributedDataParallel(model)
        optimizer = torch.optim.SGD(ddp_model.parameters(), lr=LR)
        optimizer.zero_grad(set_to_none=True)
        logits = ddp_model(x_local)
        loss = F.cross_entropy(logits, y_local)
        loss.backward()
        grads_flat = _flat_grads(ddp_model.module).clone()
        optimizer.step()
        params_flat = _flat_params(ddp_model.module).clone()
        gathered = [torch.zeros_like(params_flat) for _ in range(world_size)]
        dist.all_gather(gathered, params_flat)
        if rank == 0:
            params_stack = torch.stack(gathered)
            rank_diff = float((params_stack - params_stack[0]).abs().max().item())
            torch.save(
                {
                    "grads": grads_flat.cpu(),
                    "params_by_rank": params_stack.cpu(),
                    "rank_param_max_diff": rank_diff,
                    "local_loss": float(loss.detach().item()),
                },
                result_file,
            )
        dist.barrier()
    finally:
        if dist.is_initialized():
            dist.destroy_process_group()


def launch_ddp_demo(n_procs: int = 2) -> dict[str, Any]:
    """启动 `n_procs`（2–4，且整除 12）个 CPU Gloo 进程，与单进程全量更新对比。"""
    if isinstance(n_procs, bool) or int(n_procs) != n_procs or n_procs not in (2, 3, 4):
        raise ValueError("n_procs 仅支持 2/3/4")
    n_procs = int(n_procs)
    if GLOBAL_BATCH % n_procs != 0:
        raise ValueError("GLOBAL_BATCH 必须能被 n_procs 整除")
    t0 = time.perf_counter()
    ref = _single_process_reference()
    tmpdir = tempfile.mkdtemp(prefix="llmbook_ddp_")
    init_file = os.path.join(tmpdir, "init")
    result_file = os.path.join(tmpdir, "result.pt")
    try:
        mp.start_processes(
            _ddp_worker,
            args=(n_procs, init_file, result_file),
            nprocs=n_procs,
            join=True,
            start_method=("fork" if hasattr(os, "fork") else "spawn"),
        )
        res = torch.load(result_file, map_location="cpu", weights_only=True)
        ddp_grads = res["grads"].reshape(-1)
        ddp_params = res["params_by_rank"][0].reshape(-1)
        grad_diff = float((ddp_grads - ref["grads"]).abs().max().item())
        update_diff = float((ddp_params - ref["params"]).abs().max().item())
        rank_diff = float(res["rank_param_max_diff"])
        passed = grad_diff <= TOLERANCE and update_diff <= TOLERANCE and rank_diff <= TOLERANCE
        runtime = time.perf_counter() - t0
        return {
            "n_procs": n_procs,
            "world_size": n_procs,
            "backend": "gloo",
            "global_batch_size": GLOBAL_BATCH,
            "shard_size_per_rank": GLOBAL_BATCH // n_procs,
            "input_dim": INPUT_DIM,
            "hidden_dim": HIDDEN_DIM,
            "output_dim": OUTPUT_DIM,
            "lr": LR,
            "single_loss": ref["loss"],
            "ddp_local_loss_rank0": float(res["local_loss"]),
            "single_grad_norm": ref["grad_norm"],
            "ddp_grad_norm": float(ddp_grads.norm().item()),
            "ddp_grad_max_diff": grad_diff,
            "ddp_update_max_diff": update_diff,
            "rank_param_max_diff": rank_diff,
            "tolerance": TOLERANCE,
            "passed": bool(passed),
            "runtime_sec": float(runtime),
            "note": "CPU Gloo 极小 MLP 一步 SGD；仅验证 DDP 梯度求平均与更新一致性，不代表多机/GPU 性能。",
        }
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


__all__ = ["launch_ddp_demo"]