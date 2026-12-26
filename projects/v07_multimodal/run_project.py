"""运行卷 7 综合项目：汇总 6 章 Lab，产出协议副本、评分脚本、指标 JSON 与总览图。"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.utils.jsonio import write_json
from projects.v07_multimodal.eval_pack.scoring import score


def main() -> dict:
    outputs = {f"ch0{i}": json.loads((ROOT / f"outputs/v07/ch0{i}.json").read_text(encoding="utf-8")) for i in range(1, 7)}
    project = {
        "name": "多模态管线综合评测包：视觉表征/连接器/生成/语音/幻觉协议",
        "seed": 42, "offline": True, "cpu_only": True,
        "workspace": "projects/v07_multimodal",
        "sources": [f"outputs/v07/ch0{i}.json" for i in range(1, 7)],
        "vision": {"test_accuracy": outputs["ch01"]["metrics"]["test_accuracy"],
                   "n_patches": outputs["ch01"]["metrics"]["n_patches"]},
        "projector_params": outputs["ch02"]["metrics"]["params"],
        "diffusion": {"ddpm_loss": [outputs["ch03"]["metrics"]["ddpm_loss_start"], outputs["ch03"]["metrics"]["ddpm_loss_end"]],
                      "fm_loss": [outputs["ch03"]["metrics"]["fm_loss_start"], outputs["ch03"]["metrics"]["fm_loss_end"]],
                      "cfg_purity": [r["mode_purity"] for r in outputs["ch03"]["metrics"]["cfg_sweep"]]},
        "generation": {"steps": [r["n_steps"] for r in outputs["ch04"]["metrics"]["step_sweep"]],
                       "toy_distance": [r["toy_energy_distance"] for r in outputs["ch04"]["metrics"]["step_sweep"]]},
        "audio": {"feature_dim": outputs["ch05"]["metrics"]["feature_dim"],
                  "decoded_text": outputs["ch05"]["metrics"]["decoded_text"]},
        "eval": {"hit_rate": outputs["ch06"]["metrics"]["overall"]["rate"],
                 "by_category": {k: v["rate"] for k, v in outputs["ch06"]["metrics"]["by_category"].items()}},
        "deliverables": ["outputs/v07/project/eval_protocol.md", "outputs/v07/project/scoring.py",
                         "outputs/v07/project/metrics.json", "plots/v07_project_eval_dashboard.svg"],
    }
    project["rubric"] = score(project, outputs)

    out_dir = ROOT / "outputs/v07/project"; out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "outputs/v07/eval_protocol.md", out_dir / "eval_protocol.md")
    shutil.copyfile(ROOT / "projects/v07_multimodal/eval_pack/scoring.py", out_dir / "scoring.py")

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    cfg = outputs["ch03"]["metrics"]["cfg_sweep"]
    ws = [r["w"] for r in cfg]
    axes[0].plot(ws, [r["mode_purity"] for r in cfg], "o-", label="mode purity")
    axes[0].plot(ws, [r["spread_to_requested_mode"] for r in cfg], "s-", label="spread to requested mode")
    axes[0].set_xlabel("CFG w"); axes[0].set_title("diffusion: CFG sweep"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    sw = outputs["ch04"]["metrics"]["step_sweep"]
    axes[1].plot([r["n_steps"] for r in sw], [r["toy_energy_distance"] for r in sw], "o-")
    axes[1].set_xscale("log", base=2); axes[1].set_xticks([r["n_steps"] for r in sw]); axes[1].set_xticklabels([r["n_steps"] for r in sw])
    axes[1].set_xlabel("Euler steps"); axes[1].set_ylabel("toy energy distance")
    axes[1].set_title("generation: steps vs toy proxy"); axes[1].grid(alpha=0.25)
    cats = list(project["eval"]["by_category"])
    axes[2].bar(cats, [project["eval"]["by_category"][c] for c in cats], color="#d95f5f")
    axes[2].set_ylim(0, 1); axes[2].set_ylabel("synthetic hallucination hit rate")
    axes[2].set_title(f"eval protocol: overall {project['eval']['hit_rate']:.3f} (synthetic)")
    axes[2].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ROOT / "plots/v07_project_eval_dashboard.svg"); plt.close(fig)

    write_json(ROOT / "outputs/v07/project.json", project)
    write_json(out_dir / "metrics.json", project)
    print("rubric:", project["rubric"]["score"], [(c["name"], c["passed"]) for c in project["rubric"]["checks"]])
    return project


if __name__ == "__main__":
    main()
