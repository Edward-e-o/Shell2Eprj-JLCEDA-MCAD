"""Shell2Eprj v3.0 WP13 — 单点实测热标定引擎与外置 ASSUMED 参数敏感性审计（100% 纯标准库）。

用途：
  1. 加载并审计 `config/materials_override.json` 与 `config/pricing_override.json`，
     显式列出所有标为 `ASSUMED` 的未核实默认参数，支持用户以实测 TDS / 工厂报价单覆盖；
  2. 执行低成本单点热标定（如 5Ω/4V≈3W 水泥电阻 + K 型热电偶测量 T_src / T_case / T_amb），
     计算实测热阻 R_meas 与模型热阻 R_model 之比 k_cal，给出标定前后误差带（±25% → ≤±10% 门禁）；
  3. 对关键 `ASSUMED` 参数执行 ±20% 敏感性扫描，透明检查 Pareto 可行前沿是否发生翻转。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .pareto_coopt import solve_mechatronic_pareto
from .thermal_physics import ENCLOSURE_THERMAL_MATERIALS, solve_enclosure_thermal

__all__ = [
    "DEFAULT_MATERIALS_OVERRIDE",
    "DEFAULT_PRICING_OVERRIDE",
    "load_materials_override",
    "load_pricing_override",
    "audit_assumed_parameters",
    "run_thermal_calibration",
    "run_assumed_sensitivity",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MATERIALS_OVERRIDE = REPO_ROOT / "config" / "materials_override.json"
DEFAULT_PRICING_OVERRIDE = REPO_ROOT / "config" / "pricing_override.json"


def _walk_override_entries(obj: Any, prefix: str = "") -> tuple[list[str], list[str]]:
    assumed: list[str] = []
    verified: list[str] = []
    if isinstance(obj, dict):
        if "value" in obj and "source" in obj:
            src = str(obj.get("source") or "").strip()
            if src.upper() == "ASSUMED" or not src:
                assumed.append(prefix)
            else:
                verified.append(prefix)
            return assumed, verified
        for k, v in obj.items():
            sub_p = f"{prefix}.{k}" if prefix else str(k)
            a, ve = _walk_override_entries(v, sub_p)
            assumed.extend(a)
            verified.extend(ve)
    return assumed, verified


def load_materials_override(path: str | Path | None = None) -> dict[str, Any]:
    """Load `materials_override.json` and classify verified vs ASSUMED parameters."""
    p = Path(path) if path else DEFAULT_MATERIALS_OVERRIDE
    if not p.is_file():
        return {"ok": False, "source_path": str(p), "data": {}, "assumed_keys": [], "verified_keys": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    assumed, verified = _walk_override_entries(data.get("materials") or {})
    return {
        "ok": True,
        "source_path": str(p),
        "data": data,
        "assumed_keys": assumed,
        "verified_keys": verified,
    }


def load_pricing_override(path: str | Path | None = None) -> dict[str, Any]:
    """Load `pricing_override.json` and classify verified vs ASSUMED parameters."""
    p = Path(path) if path else DEFAULT_PRICING_OVERRIDE
    if not p.is_file():
        return {"ok": False, "source_path": str(p), "data": {}, "assumed_keys": [], "verified_keys": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    a1, v1 = _walk_override_entries(data.get("processes") or {}, "processes")
    a2, v2 = _walk_override_entries(data.get("injection_mold") or {}, "injection_mold")
    return {
        "ok": True,
        "source_path": str(p),
        "data": data,
        "assumed_keys": a1 + a2,
        "verified_keys": v1 + v2,
    }


def audit_assumed_parameters(
    materials_path: str | Path | None = None,
    pricing_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return a unified audit summary of all externalized verified vs ASSUMED parameters."""
    m = load_materials_override(materials_path)
    pr = load_pricing_override(pricing_path)
    return {
        "schema": "shell2eprj.override_audit.v1",
        "materials_loaded": m["ok"],
        "pricing_loaded": pr["ok"],
        "materials_verified_count": len(m["verified_keys"]),
        "materials_assumed_count": len(m["assumed_keys"]),
        "pricing_verified_count": len(pr["verified_keys"]),
        "pricing_assumed_count": len(pr["assumed_keys"]),
        "assumed_parameters": {
            "materials": m["assumed_keys"],
            "pricing": pr["assumed_keys"],
        },
        "verified_parameters": {
            "materials": m["verified_keys"],
            "pricing": pr["verified_keys"],
        },
    }


def run_thermal_calibration(
    calibration_json: str | Path | dict[str, Any],
    *,
    board_size_mm: tuple[float, float] = (60.0, 40.0),
    inner_height_mm: float = 18.0,
    wall_thickness_mm: float = 2.0,
    process: str = "fdm",
    pcb_layers: int = 2,
    top_vent_area_mm2: float = 0.0,
    intake_vent_area_mm2: float = 0.0,
    vent_height_diff_mm: float = 0.0,
    tim_pedestal_enabled: bool = False,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Perform single-point physical thermal calibration and verify calibrated residual <= 10%.

    Expected input JSON fields (per Opus 5.5 spec):
      {
        "P_w": 3.02,
        "T_src": 78.4,
        "T_case": 52.1,
        "T_amb": 24.6,
        "enclosure": "PLA_2mm",
        "instrument": "K-type ±1.5°C",
        "photo": "cal/IMG_01.jpg"
      }
    """
    if isinstance(calibration_json, dict):
        cal = dict(calibration_json)
        src_ref = "inline_dict"
    else:
        p = Path(calibration_json)
        if not p.is_file():
            return {
                "schema": "shell2eprj.thermal_calibration.v1",
                "status": "CALIBRATED_FAIL",
                "error_code": "E_CALIBRATION_FILE_NOT_FOUND",
                "error": f"Calibration file not found: {p}",
            }
        cal = json.loads(p.read_text(encoding="utf-8-sig"))
        src_ref = str(p)

    try:
        p_w = float(cal["P_w"])
        t_src = float(cal["T_src"])
        t_case = float(cal["T_case"])
        t_amb = float(cal["T_amb"])
    except (KeyError, TypeError, ValueError) as exc:
        return {
            "schema": "shell2eprj.thermal_calibration.v1",
            "status": "CALIBRATED_FAIL",
            "error_code": "E_CALIBRATION_INVALID_SCHEMA",
            "error": f"Missing or invalid numeric fields (P_w, T_src, T_case, T_amb): {exc}",
        }

    if p_w <= 0.05 or t_src <= t_amb + 0.5 or t_case <= t_amb:
        return {
            "schema": "shell2eprj.thermal_calibration.v1",
            "status": "CALIBRATED_FAIL",
            "error_code": "E_CALIBRATION_NONPHYSICAL_INPUT",
            "error": "Require P_w > 0.05 W, T_src > T_amb + 0.5 C, and T_case > T_amb.",
        }

    # Optional geometry override inside calibration JSON
    b_sz = cal.get("board_size_mm") or board_size_mm
    h_in = float(cal.get("inner_height_mm") or inner_height_mm)
    w_t = float(cal.get("wall_thickness_mm") or wall_thickness_mm)
    proc = str(cal.get("process") or process).lower().strip()

    # Single lumped resistor/load source at board center matching physical test rig
    cx, cy = 0.5 * float(b_sz[0]), 0.5 * float(b_sz[1])
    resistor_comp = [
        {
            "designator": "R_LOAD",
            "name": "POWER_RESISTOR_LOAD",
            "footprint": "D2PAK",
            "x_mm": cx,
            "y_mm": cy,
            "width_mm": float(cal.get("source_width_mm") or 10.0),
            "length_mm": float(cal.get("source_length_mm") or 10.0),
            "height_mm": float(cal.get("source_height_mm") or 5.0),
            "power_w": p_w,
        }
    ]

    model_res = solve_enclosure_thermal(
        resistor_comp,
        (float(b_sz[0]), float(b_sz[1])),
        inner_height_mm=h_in,
        wall_thickness_mm=w_t,
        process=proc,
        pcb_layers=pcb_layers,
        ambient_c=t_amb,
        top_vent_area_mm2=top_vent_area_mm2,
        intake_vent_area_mm2=intake_vent_area_mm2,
        vent_height_diff_mm=vent_height_diff_mm,
        tim_pedestal_enabled=tim_pedestal_enabled,
    )

    dt_src_meas = t_src - t_amb
    dt_case_meas = t_case - t_amb
    dt_src_model = max(0.1, float(model_res["max_tj_c"]) - t_amb)
    dt_case_model = max(0.1, float(model_res["max_wall_c"]) - t_amb)

    r_meas = dt_src_meas / p_w
    r_case_meas = dt_case_meas / p_w
    r_model = dt_src_model / p_w
    r_case_model = dt_case_model / p_w

    k_cal = r_meas / max(1e-6, r_model)
    k_case = r_case_meas / max(1e-6, r_case_model)

    pre_src_err_pct = abs(dt_src_model - dt_src_meas) / max(1e-6, dt_src_meas) * 100.0
    pre_case_err_pct = abs(dt_case_model - dt_case_meas) / max(1e-6, dt_case_meas) * 100.0

    # Apply single-factor scale k_cal to both source and case rises; case residual tests structural consistency!
    cal_dt_src = dt_src_model * k_cal
    cal_dt_case = dt_case_model * k_cal
    post_src_err_pct = abs(cal_dt_src - dt_src_meas) / max(1e-6, dt_src_meas) * 100.0
    post_case_err_pct = abs(cal_dt_case - dt_case_meas) / max(1e-6, dt_case_meas) * 100.0

    # Validation gate (Opus 5.5 spec): k_cal within physically plausible [0.45, 2.2] AND calibrated residual <= 10%
    k_plausible = 0.45 <= k_cal <= 2.20
    residual_ok = post_src_err_pct <= 10.0 and post_case_err_pct <= 10.0
    passed = k_plausible and residual_ok

    reasons: list[str] = []
    if not k_plausible:
        reasons.append(f"E_K_CAL_OUT_OF_RANGE:k_cal={k_cal:.3f} not in [0.45, 2.20]")
    if post_case_err_pct > 10.0:
        reasons.append(f"E_CASE_RESIDUAL_GT_10PCT:case_err={post_case_err_pct:.2f}%>10.0%")

    report: dict[str, Any] = {
        "schema": "shell2eprj.thermal_calibration.v1",
        "status": "CALIBRATED_PASS" if passed else "CALIBRATED_FAIL",
        "calibration_status": "single_point_calibrated" if passed else "uncalibrated_failed_gate",
        "input_source": src_ref,
        "enclosure": str(cal.get("enclosure") or f"{proc.upper()}_{w_t}mm"),
        "instrument": str(cal.get("instrument") or "unspecified"),
        "photo": cal.get("photo"),
        "measurement": {
            "P_w": round(p_w, 3),
            "T_src_c": round(t_src, 2),
            "T_case_c": round(t_case, 2),
            "T_amb_c": round(t_amb, 2),
            "R_meas_k_w": round(r_meas, 3),
            "R_case_meas_k_w": round(r_case_meas, 3),
        },
        "model_uncalibrated": {
            "T_src_c": round(float(model_res["max_tj_c"]), 2),
            "T_case_c": round(float(model_res["max_wall_c"]), 2),
            "R_model_k_w": round(r_model, 3),
            "R_case_model_k_w": round(r_case_model, 3),
            "pre_src_error_pct": round(pre_src_err_pct, 2),
            "pre_case_error_pct": round(pre_case_err_pct, 2),
            "pre_band_pct": 25.0,
        },
        "calibrated": {
            "k_cal": round(k_cal, 4),
            "k_case_ratio": round(k_case, 4),
            "T_src_cal_c": round(t_amb + cal_dt_src, 2),
            "T_case_cal_c": round(t_amb + cal_dt_case, 2),
            "post_src_error_pct": round(post_src_err_pct, 2),
            "post_case_error_pct": round(post_case_err_pct, 2),
            "post_band_pct": 10.0 if passed else 25.0,
        },
        "reasons": reasons,
    }

    if out_dir is not None:
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)
        out_p = od / "calibration_report.json"
        out_p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        report["report_path"] = str(out_p)

    return report


def run_assumed_sensitivity(
    pareto_kwargs: dict[str, Any],
    *,
    material_process: str = "mjf",
    param_key: str = "hdt_c",
    delta_pct: float = 20.0,
) -> dict[str, Any]:
    """Perturb an ASSUMED/default material parameter by ±delta_pct and check if Pareto frontier flips."""
    proc = str(material_process).lower().strip()
    if proc not in ENCLOSURE_THERMAL_MATERIALS or param_key not in ENCLOSURE_THERMAL_MATERIALS[proc]:
        raise ValueError(f"Unknown thermal parameter: {proc}.{param_key}")

    base_res = solve_mechatronic_pareto(**pareto_kwargs)
    orig_val = float(ENCLOSURE_THERMAL_MATERIALS[proc][param_key])
    lo_val = round(orig_val * (1.0 - abs(delta_pct) / 100.0), 4)
    hi_val = round(orig_val * (1.0 + abs(delta_pct) / 100.0), 4)

    try:
        ENCLOSURE_THERMAL_MATERIALS[proc][param_key] = lo_val
        low_res = solve_mechatronic_pareto(**pareto_kwargs)
        ENCLOSURE_THERMAL_MATERIALS[proc][param_key] = hi_val
        high_res = solve_mechatronic_pareto(**pareto_kwargs)
    finally:
        ENCLOSURE_THERMAL_MATERIALS[proc][param_key] = orig_val

    base_f = list(base_res["pareto_frontier_ids"])
    low_f = list(low_res["pareto_frontier_ids"])
    high_f = list(high_res["pareto_frontier_ids"])
    ranking_changed = (set(low_f) != set(base_f)) or (set(high_f) != set(base_f))

    return {
        "schema": "shell2eprj.sensitivity.v1",
        "parameter": f"{proc}.{param_key}",
        "baseline_value": orig_val,
        "low_value": lo_val,
        "high_value": hi_val,
        "delta_pct": abs(float(delta_pct)),
        "baseline_frontier": base_f,
        "low_frontier": low_f,
        "high_frontier": high_f,
        "ranking_changed": ranking_changed,
    }
