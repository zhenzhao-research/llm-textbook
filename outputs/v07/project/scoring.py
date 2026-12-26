"""卷 7 综合项目 rubric：5 条可复核检查，score = 通过数 / 5。"""
from __future__ import annotations


def score(project: dict, outputs: dict) -> dict:
    checks = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    chapters = [outputs[f"ch0{i}"] for i in range(1, 7)]
    add("all_labs_pass",
        all(c["assertions"] and all(a["passed"] for a in c["assertions"]) for c in chapters),
        f"{sum(len(c['assertions']) for c in chapters)} assertions, 6 chapters")
    m1 = outputs["ch01"]["metrics"]
    add("vision_representation", m1["test_accuracy"] == 1.0 and m1["n_patches"] == 16,
        f"acc={m1['test_accuracy']}, patches={m1['n_patches']}, patch_dim={m1['patch_dim']}")
    m2 = outputs["ch02"]["metrics"]
    add("projector_param_accounting",
        m2["params"]["linear"] == 393728 and m2["params"]["mlp"] == 656384 and m2["params"]["qformer_lite"] == 2500608,
        str(m2["params"]))
    m3, m4 = outputs["ch03"]["metrics"], outputs["ch04"]["metrics"]
    cfg = m3["cfg_sweep"]
    add("generation_monotonic_evidence",
        cfg[0]["mode_purity"] < cfg[2]["mode_purity"] and
        m4["step_sweep"][-1]["toy_energy_distance"] < 0.8 * m4["step_sweep"][0]["toy_energy_distance"],
        f"cfg purity {cfg[0]['mode_purity']:.3f}->{cfg[2]['mode_purity']:.3f}; "
        f"dist {m4['step_sweep'][0]['toy_energy_distance']:.3f}->{m4['step_sweep'][-1]['toy_energy_distance']:.3f}")
    m5, m6 = outputs["ch05"]["metrics"], outputs["ch06"]["metrics"]
    add("speech_and_eval_protocol",
        m5["decoded_ids"] == [1, 1, 2, 3, 4, 4, 2, 1] and m6["overall"]["hits"] == 5 and m6["overall"]["n"] == 12,
        f"ctc={m5['decoded_ids']}, halluc={m6['overall']['hits']}/{m6['overall']['n']}")
    n_pass = sum(c["passed"] for c in checks)
    return {"checks": checks, "passed": n_pass, "total": len(checks), "score": round(n_pass / len(checks), 4)}
