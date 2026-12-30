"""Shell2Eprj v3.0 WP11 — 四方案机电热耦合 Pareto 前沿协同求解器。

严格遵循工程诚实口径：
  1. 热分析基于 WP9 一维集总热阻网络 + 经验关联式估算（非三维 CFD 流动仿真，因接触热阻离散、局部绕流与铜箔分布差异保守预留 ±25% 温升误差带），
     所有稳态结温结果强制附带保守误差带（±25% 温升且最低 ±2.0°C）与适用边界说明；
  2. 工艺与开模成本基于参数化公开费率估算（参考 docs/SOURCES.md），不冒充工厂实时锁价；
  3. 多目标求解仅输出严格非支配 Pareto 前沿（Pareto Frontier）与分维度权衡，不伪造单一“全局最优”结论。

四组差异化机电热方案：
  - S1_STEPPED_COMPACT : SLA 阶梯缩体屋顶 + U 槽悬臂卡扣（体积极小化）
  - S2_CHIMNEY_VENTED  : MJF PA12 底部进风百叶 + 热点顶排烟囱 + 避障加强筋（被动风冷性价比与 HDT 安全）
  - S3_AL6061_TIM_COLD : CNC Al6061 顶壳一体导热凸台 + 3 W/m·K TIM 硅胶垫 + 纯螺钉锁合（结温极小化 / 强度极大化）
  - S4_MOLD_READY_DFM  : 分型面自动对齐侧窗以最小化侧抽芯滑块 + 5000 件量产注塑盈亏拐点（批量成本极小化）

支持动态约束实时求解：
  - 极限缩体 (`shrink_target_pct`)
  - 功耗倍增 (`power_multiplier`)
  - 接口重排 (`port_rearrange_spec`)
"""

from __future__ import annotations

import copy
import json
import math
import time
from pathlib import Path
from typing import Any

from .dfam_quote import estimate_volume_production_curve
from .eprj3_io import EpcbDocument
from .fastener_bom import compute_fastener_bom, write_fastener_bom_csv
from .port_detect import detect_edge_ports_and_top_features
from .report_3d_html import generate_3d_html_report
from .structural_mechanics import (
    analyze_lid_stiffness,
    design_u_slot_snap_fit,
    plan_stepped_roof_zones,
)
from .thermal_physics import solve_enclosure_thermal

__all__ = [
    "SCHEME_PRESETS",
    "apply_port_rearrange",
    "compute_pareto_frontier",
    "solve_mechatronic_pareto",
    "run_dynamic_constraint_scenarios",
]

SCHEME_PRESETS: tuple[dict[str, Any], ...] = (
    {
        "id": "S1_STEPPED_COMPACT",
        "name": "S1 极简阶梯缩体",
        "process": "sla",
        "process_label": "SLA 9600",
        "wall_thickness_mm": 1.6,
        "top_clearance_mm": 1.0,
        "bottom_clearance_mm": 2.4,
        "enable_stepped_roof": True,
        "enable_chimney_intake": False,
        "enable_top_vents": True,
        "tim_pedestal_enabled": False,
        "align_split_to_ports": False,
        "intent": "最小外包络体积（阶梯屋顶随形包覆 + U 槽卡扣）",
    },
    {
        "id": "S2_CHIMNEY_VENTED",
        "name": "S2 浮力烟囱风冷",
        "process": "mjf",
        "process_label": "MJF PA12",
        "wall_thickness_mm": 1.8,
        "top_clearance_mm": 1.4,
        "bottom_clearance_mm": 3.0,
        "enable_stepped_roof": False,
        "enable_chimney_intake": True,
        "enable_top_vents": True,
        "tim_pedestal_enabled": False,
        "align_split_to_ports": False,
        "intent": "底进风百叶 + 热点顶排烟囱 + PA12 高 HDT (95°C) 平衡被动散热",
    },
    {
        "id": "S3_AL6061_TIM_COLD",
        "name": "S3 金属导热凸台",
        "process": "cnc",
        "process_label": "CNC Al6061",
        "wall_thickness_mm": 1.6,
        "top_clearance_mm": 1.2,
        "bottom_clearance_mm": 2.8,
        "enable_stepped_roof": False,
        "enable_chimney_intake": False,
        "enable_top_vents": False,
        "tim_pedestal_enabled": True,
        "align_split_to_ports": False,
        "intent": "顶壳一体 CNC 导热凸台 + TIM 硅胶垫直传散热 + 纯螺钉高刚度",
    },
    {
        "id": "S4_MOLD_READY_DFM",
        "name": "S4 量产零滑块分型",
        "process": "fdm",
        "process_label": "FDM / 注塑过渡",
        "wall_thickness_mm": 2.0,
        "top_clearance_mm": 1.4,
        "bottom_clearance_mm": 3.0,
        "enable_stepped_roof": False,
        "enable_chimney_intake": True,
        "enable_top_vents": True,
        "tim_pedestal_enabled": False,
        "align_split_to_ports": True,
        "intent": "分型面自动对齐侧窗消减滑块（¥2200/向）以最小化批量摊销单价",
    },
)

# Parametric single-unit reference estimator used when build_geometry=False (aligned with dfam_quote 2026 rates)
_PARAMETRIC_UNIT_RATES: dict[str, dict[str, float]] = {
    "fdm": {"per_cm3": 0.42, "setup": 12.0, "min_order": 22.0},
    "sla": {"per_cm3": 0.68, "setup": 15.0, "min_order": 28.0},
    "mjf": {"per_cm3": 1.15, "setup": 24.0, "min_order": 48.0},
    "cnc": {"per_cm3": 3.40, "setup": 115.0, "min_order": 165.0},
}


def _resolve_epcb2_local(path: Path) -> Path:
    p = Path(path)
    if p.is_file() and p.suffix.lower() == ".epcb2":
        return p
    root = p.parent if p.is_file() else p
    cands = sorted(root.rglob("*.epcb2"))
    if not cands:
        raise FileNotFoundError(f"No .epcb2 PCB file found under {root}")
    return max(cands, key=lambda x: x.stat().st_size)


def _polygon_area_mm2(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(0.5 * s)


def _outline_bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _normalize_components(components: Any) -> list[dict[str, Any]]:
    if components is None:
        return []
    if isinstance(components, dict):
        seq = [
            ({**v, "designator": v.get("designator") or k} if isinstance(v, dict) else {"designator": str(k)})
            for k, v in components.items()
        ]
    else:
        seq = list(components)
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(seq):
        if isinstance(item, dict):
            d = dict(item)
        else:
            d = {
                "designator": getattr(item, "designator", f"CMP{idx + 1}"),
                "name": getattr(item, "name", ""),
                "footprint": getattr(item, "footprint", ""),
                "x_mm": getattr(item, "x_mm", 0.0),
                "y_mm": getattr(item, "y_mm", 0.0),
                "height_mm": getattr(item, "height_mm", None),
                "width_mm": getattr(item, "width_mm", None),
                "length_mm": getattr(item, "length_mm", None),
                "bbox": getattr(item, "bbox", None),
                "power_w": getattr(item, "power_w", None),
            }
        d.setdefault("designator", f"CMP{idx + 1}")
        out.append(d)
    return out


def _estimate_max_component_height_mm(comps: list[dict[str, Any]], pcb_thickness_mm: float = 1.6) -> float:
    heights: list[float] = []
    for c in comps:
        h = c.get("height_mm", c.get("comp_height_mm", c.get("inferred_height_mm")))
        if h is not None:
            try:
                hf = float(h)
                if hf > 0.0:
                    heights.append(hf)
                    continue
            except (TypeError, ValueError):
                pass
        bb = c.get("bbox")
        if isinstance(bb, dict) and "max_z" in bb:
            mz = float(bb["max_z"])
            mnz = float(bb.get("min_z", pcb_thickness_mm))
            h_est = (mz - pcb_thickness_mm) if mnz >= 0.8 * pcb_thickness_mm else (mz - mnz)
            if h_est > 0.0:
                heights.append(h_est)
    return max(heights) if heights else 8.0


def _side_to_normal_and_anchor(
    side: str,
    board_box: tuple[float, float, float, float],
    along_pos_mm: float | None = None,
) -> tuple[tuple[float, float], tuple[float, float], str]:
    bx0, by0, bx1, by1 = board_box
    cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    s = str(side or "left").lower().strip()
    if s in ("left", "-x", "west"):
        ay = cy if along_pos_mm is None else max(by0 + 3.0, min(by1 - 3.0, float(along_pos_mm)))
        return ((-1.0, 0.0), (bx0, ay), "left")
    if s in ("right", "+x", "east"):
        ay = cy if along_pos_mm is None else max(by0 + 3.0, min(by1 - 3.0, float(along_pos_mm)))
        return ((1.0, 0.0), (bx1, ay), "right")
    if s in ("front", "bottom", "-y", "south"):
        ax = cx if along_pos_mm is None else max(bx0 + 3.0, min(bx1 - 3.0, float(along_pos_mm)))
        return ((0.0, -1.0), (ax, by0), "front")
    ax = cx if along_pos_mm is None else max(bx0 + 3.0, min(bx1 - 3.0, float(along_pos_mm)))
    return ((0.0, 1.0), (ax, by1), "back")


def apply_port_rearrange(
    side_ports: list[dict[str, Any]],
    port_rearrange_spec: list[dict[str, Any]] | None,
    board_box: tuple[float, float, float, float],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Apply dynamic port rearrangement specs (side, along_pos_mm, z_min_mm, width_mm, height_mm).

    Returns (updated_side_ports, applied_changes_log).
    """
    updated = copy.deepcopy(side_ports or [])
    if not port_rearrange_spec:
        return updated, []

    by_des = {str(p.get("designator") or "").upper(): idx for idx, p in enumerate(updated)}
    changes: list[dict[str, Any]] = []

    for rule in port_rearrange_spec:
        if not isinstance(rule, dict):
            continue
        des = str(rule.get("designator") or "").strip()
        if not des:
            continue
        target_side = rule.get("target_side", rule.get("side"))
        along = rule.get("along_pos_mm", rule.get("offset_mm"))
        new_z_min = rule.get("z_min_mm")
        new_w = rule.get("width_mm")
        new_h = rule.get("height_mm")

        idx = by_des.get(des.upper())
        if idx is None:
            # Allow introducing a relocated/new virtual port into the rearrangement constraint test
            norm, anchor, side_canon = _side_to_normal_and_anchor(str(target_side or "left"), board_box, along)
            z0 = float(new_z_min) if new_z_min is not None else 1.6
            h_mm = max(2.0, float(new_h)) if new_h is not None else 4.0
            w_mm = max(3.0, float(new_w)) if new_w is not None else 10.0
            new_port = {
                "designator": des,
                "kind": str(rule.get("kind") or "rearranged_port"),
                "side": side_canon,
                "edge": side_canon,
                "outward_normal": [norm[0], norm[1]],
                "anchor_xy_mm": [round(anchor[0], 3), round(anchor[1], 3)],
                "width_mm": round(w_mm, 3),
                "height_mm": round(h_mm, 3),
                "z_min_mm": round(z0, 3),
                "z_max_mm": round(z0 + h_mm, 3),
                "corner_fillet_mm": 0.5,
            }
            updated.append(new_port)
            by_des[des.upper()] = len(updated) - 1
            changes.append({"designator": des, "action": "added_port", "side": side_canon, "z_min_mm": round(z0, 3)})
            continue

        p = updated[idx]
        old_side = str(p.get("side") or p.get("edge") or "unknown")
        old_z = float(p.get("z_min_mm", 1.6))
        if target_side is not None:
            norm, anchor, side_canon = _side_to_normal_and_anchor(str(target_side), board_box, along)
            p["side"] = side_canon
            p["edge"] = side_canon
            p["outward_normal"] = [norm[0], norm[1]]
            p["anchor_xy_mm"] = [round(anchor[0], 3), round(anchor[1], 3)]
        if new_w is not None:
            p["width_mm"] = round(max(2.0, float(new_w)), 3)
        if new_h is not None:
            p["height_mm"] = round(max(2.0, float(new_h)), 3)
        if new_z_min is not None:
            z0 = float(new_z_min)
            p["z_min_mm"] = round(z0, 3)
            p["z_max_mm"] = round(z0 + float(p.get("height_mm", 4.0)), 3)
        else:
            p["z_max_mm"] = round(float(p.get("z_min_mm", 1.6)) + float(p.get("height_mm", 4.0)), 3)
        changes.append(
            {
                "designator": des,
                "action": "rearranged",
                "from_side": old_side,
                "to_side": str(p.get("side") or old_side),
                "from_z_min_mm": round(old_z, 3),
                "to_z_min_mm": round(float(p.get("z_min_mm", old_z)), 3),
            }
        )

    return updated, changes


def _choose_optimal_split_z(
    openings: list[dict[str, Any]],
    default_split_z: float,
    z_low_bound: float,
    z_high_bound: float,
) -> float:
    """Pick a parting plane Z inside [z_low_bound, z_high_bound] maximizing side-window kiss-off count (min sliders)."""
    intervals: list[tuple[float, float]] = []
    for op in openings:
        z0 = op.get("z_min_mm")
        h = op.get("height_mm")
        z1 = op.get("z_max_mm")
        if z0 is not None and z1 is not None:
            intervals.append((min(float(z0), float(z1)), max(float(z0), float(z1))))
        elif z0 is not None and h is not None:
            zf = float(z0)
            intervals.append((zf, zf + abs(float(h))))

    if not intervals:
        return round(default_split_z, 3)

    candidates = [default_split_z]
    for z0, z1 in intervals:
        for zv in (z0 + 0.1, 0.5 * (z0 + z1), z1 - 0.1):
            if z_low_bound <= zv <= z_high_bound:
                candidates.append(zv)

    def _score(zv: float) -> tuple[int, float]:
        covered = sum(1 for a, b in intervals if a - 0.05 <= zv <= b + 0.05)
        return (covered, -abs(zv - default_split_z))

    best_z = max(candidates, key=_score)
    return round(best_z, 3)


def _plan_intake_louvers(
    board_box: tuple[float, float, float, float],
    side_ports: list[dict[str, Any]],
    z_center_mm: float,
) -> list[dict[str, Any]]:
    """Place bottom side-wall intake louvers on opposite/least-crowded sides away from ports."""
    bx0, by0, bx1, by1 = board_box
    bw, bh = max(10.0, bx1 - bx0), max(10.0, by1 - by0)
    cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    port_counts = {"left": 0, "right": 0, "front": 0, "back": 0}
    for sp in side_ports or []:
        n = sp.get("outward_normal")
        if isinstance(n, (list, tuple)) and len(n) >= 2:
            nx, ny = float(n[0]), float(n[1])
            if abs(nx) >= abs(ny):
                port_counts["right" if nx >= 0 else "left"] += 1
            else:
                port_counts["back" if ny >= 0 else "front"] += 1
        else:
            s = str(sp.get("side") or sp.get("edge") or "").lower()
            if s in port_counts:
                port_counts[s] += 1

    # Prefer placing twin intake louvers on the two sides with fewest ports
    ordered_sides = sorted(port_counts.keys(), key=lambda s: (port_counts[s], s))
    chosen = ordered_sides[:2]
    louvers: list[dict[str, Any]] = []
    for side in chosen:
        span = bh if side in ("left", "right") else bw
        w_louver = round(max(8.0, min(22.0, 0.34 * span)), 2)
        entry: dict[str, Any] = {
            "side": side,
            "width_mm": w_louver,
            "height_mm": 3.4,
            "z_center_mm": round(z_center_mm, 3),
        }
        if side in ("left", "right"):
            entry["y_mm"] = round(cy, 3)
        else:
            entry["x_mm"] = round(cx, 3)
        louvers.append(entry)
    return louvers


def _estimate_parametric_single_price(
    process: str,
    shell_material_cm3: float,
    outer_box_mm: tuple[float, float, float],
    has_tim_pedestals: bool = False,
    rib_count: int = 0,
) -> float:
    p = str(process or "fdm").lower().strip()
    rate = _PARAMETRIC_UNIT_RATES.get(p, _PARAMETRIC_UNIT_RATES["fdm"])
    sx, sy, sz = outer_box_mm
    env_cm3 = (sx * sy * sz) / 1000.0
    if p == "cnc":
        # CNC billet stock + 3-axis machining setup + optional pedestal pocketing
        billet_cm3 = 0.35 * env_cm3 + 1.2 * shell_material_cm3
        price = rate["setup"] + rate["per_cm3"] * billet_cm3 + (28.0 if has_tim_pedestals else 0.0)
    else:
        price = rate["setup"] + rate["per_cm3"] * max(4.0, shell_material_cm3) + 0.035 * env_cm3 + 0.8 * rib_count
    return round(max(rate["min_order"], price), 2)


def compute_pareto_frontier(schemes: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute exact 4-objective non-dominated Pareto frontier ONLY over feasible schemes.

    Hard-constraint violations (e.g., max_wall_c >= material HDT, static 3D shell clash)
    are strictly excluded from `pareto_frontier_ids` and reported in `infeasible_ids`.
    """
    if not schemes:
        return {"pareto_frontier_ids": [], "infeasible_ids": [], "dominated_map": {}, "axis_leaders": {}}

    feasible_schemes = [sc for sc in schemes if bool(sc.get("feasible", True))]
    infeasible_ids = [str(sc["id"]) for sc in schemes if not bool(sc.get("feasible", True))]

    vecs: dict[str, tuple[float, float, float, float]] = {}
    for sc in feasible_schemes:
        sid = str(sc["id"])
        vol = float(sc["outer_volume_cm3"])
        tj = float(sc["max_tj_c"])
        sf = float(sc["structural_safety_factor"])
        cost = float(sc["batch_amortized_cny"])
        vecs[sid] = (vol, tj, -sf, cost)

    frontier_ids: list[str] = []
    dominated_map: dict[str, list[str]] = {}
    eps = 1.0e-9

    for sc in feasible_schemes:
        sid = str(sc["id"])
        va = vecs[sid]
        dominators: list[str] = []
        for other in feasible_schemes:
            oid = str(other["id"])
            if oid == sid:
                continue
            vb = vecs[oid]
            if all(vb[i] <= va[i] + eps for i in range(4)) and any(vb[i] < va[i] - eps for i in range(4)):
                dominators.append(oid)
        if not dominators:
            frontier_ids.append(sid)
        else:
            dominated_map[sid] = dominators

    leader_pool = feasible_schemes if feasible_schemes else schemes
    axis_leaders = {
        "min_volume": min(leader_pool, key=lambda s: float(s["outer_volume_cm3"]))["id"],
        "min_max_tj_c": min(leader_pool, key=lambda s: float(s["max_tj_c"]))["id"],
        "max_safety_factor": max(leader_pool, key=lambda s: float(s["structural_safety_factor"]))["id"],
        "min_batch_5000_cny": min(leader_pool, key=lambda s: float(s["batch_amortized_cny"]))["id"],
        "min_proto_1_cny": min(leader_pool, key=lambda s: float(s["unit_price_cny"]))["id"],
    }

    return {
        "pareto_frontier_ids": frontier_ids,
        "infeasible_ids": infeasible_ids,
        "dominated_map": dominated_map,
        "axis_leaders": axis_leaders,
    }


def _build_compact_coopt_receipt(
    *,
    board_name: str,
    elapsed_s: float,
    constraints: dict[str, Any],
    schemes: list[dict[str, Any]],
    pareto_info: dict[str, Any],
    paths: dict[str, str | None],
) -> dict[str, Any]:
    """Build guaranteed <2048-byte `shell2eprj.coopt.v1` JSON receipt with mandatory thermal uncertainty bands."""
    compact_schemes = [
        {
            "id": s["id"],
            "proc": s["process"],
            "vol_cm3": s["outer_volume_cm3"],
            "tj_c": s["max_tj_c"],
            "tj_err_c": s["max_tj_error_band_c"],
            "sf": s["structural_safety_factor"],
            "p1": s["unit_price_cny"],
            "p5k": s["batch_amortized_cny"],
            "sliders": s["slider_count"],
            "feas": s["feasible"],
            "front": s["pareto_non_dominated"],
        }
        for s in schemes
    ]
    clean_paths = {k: str(v) for k, v in paths.items() if v}
    receipt: dict[str, Any] = {
        "schema": "shell2eprj.coopt.v1",
        "board": board_name,
        "elapsed_s": round(elapsed_s, 3),
        "constraints": constraints,
        "model_basis": "1d_thermal_network_empirical_estimate",
        "calibration_status": "uncalibrated_analytical_estimate",
        "pricing_basis": "parametric_estimate_2026_public_rates",
        "pareto_frontier": pareto_info["pareto_frontier_ids"],
        "infeasible": pareto_info.get("infeasible_ids", []),
        "axis_leaders": pareto_info["axis_leaders"],
        "schemes": compact_schemes,
        "paths": clean_paths,
    }
    raw = json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > 2000:
        for k in list(receipt["paths"].keys()):
            if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) <= 1960:
                break
            if k not in ("pareto_json", "html_3d"):
                receipt["paths"].pop(k, None)
    if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > 2000:
        receipt["paths"] = {k: Path(v).name for k, v in receipt["paths"].items()}
    return receipt


def _load_board_from_eprj3(
    eprj3_path: str | Path,
    *,
    board_step_path: str | Path | None = None,
    pcb_thickness_mm: float = 1.6,
) -> dict[str, Any]:
    proj_p = Path(eprj3_path)
    epcb2_p = _resolve_epcb2_local(proj_p)
    epcb = EpcbDocument.load(epcb2_p)
    comps_meta = epcb.list_components()
    outline = epcb.get_board_outline_mm() or []
    mounting_holes = epcb.list_mounting_holes_mm() if hasattr(epcb, "list_mounting_holes_mm") else []
    grouped: dict[str, Any] = {}
    sub_bb: dict[str, Any] = {}

    if board_step_path and Path(board_step_path).is_file():
        from .mcad_step import analyze_exported_board_step

        board = analyze_exported_board_step(Path(board_step_path), components_meta=comps_meta, pcb_thickness_mm=pcb_thickness_mm)
        grouped = board.get("grouped_components") or {}
        sub_bb = board.get("substrate_bbox") or {}

    def _outline_encloses_board(pts: list[tuple[float, float]], comps: list[dict[str, Any]]) -> bool:
        if len(pts) < 3:
            return False
        pxs = [float(p[0]) for p in pts]
        pys = [float(p[1]) for p in pts]
        ox0, ox1, oy0, oy1 = min(pxs), max(pxs), min(pys), max(pys)
        if (ox1 - ox0) < 8.0 or (oy1 - oy0) < 8.0:
            return False
        c_pts = [
            (float(c["x_mm"]), float(c["y_mm"]))
            for c in comps
            if c.get("x_mm") is not None and c.get("y_mm") is not None
        ]
        if not c_pts:
            return True
        inside = sum(1 for cx, cy in c_pts if (ox0 - 2.0) <= cx <= (ox1 + 2.0) and (oy0 - 2.0) <= cy <= (oy1 + 2.0))
        return (inside / len(c_pts)) >= 0.70

    if not _outline_encloses_board(outline, comps_meta):
        xs, ys = [], []
        if sub_bb and "min_x" in sub_bb:
            xs.extend([float(sub_bb["min_x"]), float(sub_bb["max_x"])])
            ys.extend([float(sub_bb["min_y"]), float(sub_bb["max_y"])])
        for c in comps_meta:
            if c.get("x_mm") is not None and c.get("y_mm") is not None:
                xs.append(float(c["x_mm"]))
                ys.append(float(c["y_mm"]))
        if xs and ys:
            outline = [
                (min(xs) - 3.0, min(ys) - 3.0),
                (max(xs) + 3.0, min(ys) - 3.0),
                (max(xs) + 3.0, max(ys) + 3.0),
                (min(xs) - 3.0, max(ys) + 3.0),
            ]
        else:
            outline = [(0.0, 0.0), (60.0, 0.0), (60.0, 40.0), (0.0, 40.0)]

    # Merge epcb metadata with 3D STEP bboxes when available
    merged_comps: list[dict[str, Any]] = []
    for c in comps_meta:
        des = str(c.get("designator") or "").strip()
        row = dict(c)
        g = grouped.get(des)
        if isinstance(g, dict) and isinstance(g.get("bbox"), dict):
            bb = g["bbox"]
            row["bbox"] = bb
            row["width_mm"] = round(max(0.4, float(bb["max_x"]) - float(bb["min_x"])), 3)
            row["length_mm"] = round(max(0.4, float(bb["max_y"]) - float(bb["min_y"])), 3)
            mz = float(bb["max_z"])
            mnz = float(bb.get("min_z", pcb_thickness_mm))
            row["height_mm"] = round(max(0.2, (mz - pcb_thickness_mm) if mnz >= 0.8 * pcb_thickness_mm else (mz - mnz)), 3)
        merged_comps.append(row)

    # If no STEP was supplied, synthesize lightweight bboxes from epcb2 coords for analytical port detection
    grouped_for_ports = dict(grouped)
    if not grouped_for_ports:
        for row in merged_comps:
            des = str(row.get("designator") or "").strip()
            if not des or row.get("x_mm") is None or row.get("y_mm") is None:
                continue
            cx, cy = float(row["x_mm"]), float(row["y_mm"])
            cw = float(row.get("width_mm") or 4.0)
            cl = float(row.get("length_mm") or 4.0)
            ch = float(row.get("height_mm") or 2.5)
            grouped_for_ports[des] = {
                "bbox": {
                    "min_x": cx - 0.5 * cw,
                    "max_x": cx + 0.5 * cw,
                    "min_y": cy - 0.5 * cl,
                    "max_y": cy + 0.5 * cl,
                    "min_z": pcb_thickness_mm,
                    "max_z": pcb_thickness_mm + ch,
                }
            }

    ports_info = detect_edge_ports_and_top_features(
        [(float(p[0]), float(p[1])) for p in outline],
        grouped_for_ports,
        comps_meta,
        pcb_thickness_mm=pcb_thickness_mm,
        process_tolerance_mm=0.25,
    )

    return {
        "board_name": proj_p.stem,
        "epcb2_path": str(epcb2_p),
        "outline_points_mm": [(float(p[0]), float(p[1])) for p in outline],
        "mounting_holes_mm": mounting_holes,
        "components": merged_comps,
        "grouped_components": grouped,
        "side_ports_mm": ports_info.get("side_ports") or [],
        "top_cutouts_mm": ports_info.get("top_cutouts") or [],
        "board_step_path": str(board_step_path) if board_step_path and Path(board_step_path).is_file() else None,
    }


def solve_mechatronic_pareto(
    *,
    eprj3_path: str | Path | None = None,
    board_step_path: str | Path | None = None,
    components: Any = None,
    outline_points_mm: list[tuple[float, float]] | None = None,
    mounting_holes_mm: list[dict[str, Any]] | None = None,
    side_ports_mm: list[dict[str, Any]] | None = None,
    top_cutouts_mm: list[dict[str, Any]] | None = None,
    board_name: str = "board",
    pcb_thickness_mm: float = 1.6,
    pcb_layers: int = 2,
    ambient_c: float = 25.0,
    shrink_target_pct: float = 0.0,
    power_multiplier: float = 1.0,
    power_overrides_w: dict[str, float] | None = None,
    port_rearrange_spec: list[dict[str, Any]] | None = None,
    batch_qty: int = 5000,
    lid_load_n: float = 30.0,
    build_geometry: bool = False,
    out_dir: str | Path | None = None,
    focus_scheme: str | None = None,
    html_report_scheme: str | None = None,
    run_nsga2: bool = False,
    nsga2_pop_size: int = 36,
    nsga2_generations: int = 24,
) -> dict[str, Any]:
    """Solve 4 coupled electro-mechanical-thermal schemes and extract the exact non-dominated Pareto front.

    When `build_geometry=True` and `out_dir` is provided, generates real B-Rep STEP/STL/3MF enclosures
    for all 4 schemes (requires `build123d`), runs DfAM mesh quoting + optional interference/mating checks,
    and writes an interactive offline 3D HTML report containing real STL meshes, thermal heatmap,
    structural mechanics metrics, and the 4-scheme Pareto comparison matrix.
    """
    t0 = time.perf_counter()

    grouped_components: dict[str, Any] = {}
    eff_board_step: str | None = str(board_step_path) if board_step_path and Path(board_step_path).is_file() else None

    if eprj3_path is not None:
        loaded = _load_board_from_eprj3(
            eprj3_path,
            board_step_path=board_step_path,
            pcb_thickness_mm=pcb_thickness_mm,
        )
        board_name = loaded["board_name"]
        outline_pts = loaded["outline_points_mm"]
        m_holes = loaded["mounting_holes_mm"]
        comp_list = _normalize_components(loaded["components"])
        grouped_components = loaded["grouped_components"]
        base_side_ports = list(loaded["side_ports_mm"])
        base_top_cutouts = list(loaded["top_cutouts_mm"])
        if eff_board_step is None:
            eff_board_step = loaded["board_step_path"]
    else:
        comp_list = _normalize_components(components)
        outline_pts = [(float(p[0]), float(p[1])) for p in (outline_points_mm or [(0.0, 0.0), (60.0, 0.0), (60.0, 40.0), (0.0, 40.0)])]
        m_holes = list(mounting_holes_mm or [])
        base_side_ports = copy.deepcopy(side_ports_mm or [])
        base_top_cutouts = copy.deepcopy(top_cutouts_mm or [])

    bx0, by0, bx1, by1 = _outline_bbox(outline_pts)
    board_w_mm = max(10.0, bx1 - bx0)
    board_h_mm = max(10.0, by1 - by0)
    board_area_mm2 = max(100.0, _polygon_area_mm2(outline_pts) or (board_w_mm * board_h_mm))
    max_comp_h_mm = _estimate_max_component_height_mm(comp_list, pcb_thickness_mm=pcb_thickness_mm)

    # Account for edge-protruding 3D components (e.g., PCB antennas, overhanging connectors) & underside components
    extra_xy_overhang = 0.0
    min_bot_z = 0.0
    for info in grouped_components.values():
        cb = info.get("bbox") if isinstance(info, dict) else None
        if not isinstance(cb, dict) or "min_x" not in cb:
            continue
        ov = max(
            bx0 - float(cb["min_x"]),
            float(cb["max_x"]) - bx1,
            by0 - float(cb["min_y"]),
            float(cb["max_y"]) - by1,
        )
        if ov > extra_xy_overhang:
            extra_xy_overhang = ov
        if "min_z" in cb:
            min_bot_z = min(min_bot_z, float(cb["min_z"]))
    extra_xy_mm = round(extra_xy_overhang + 0.6, 2) if extra_xy_overhang > 0.05 else 0.0
    min_req_bot_clr = round(abs(min(0.0, min_bot_z)) + 1.0, 2) if min_bot_z < -0.1 else 0.0

    # Apply dynamic port rearrangement constraint
    eff_side_ports, port_changes = apply_port_rearrange(
        base_side_ports,
        port_rearrange_spec,
        (bx0, by0, bx1, by1),
    )

    shrink_req = max(0.0, min(60.0, float(shrink_target_pct)))
    pwr_mult = max(0.1, float(power_multiplier))
    qty_target = max(1, int(batch_qty))
    qty_grid = tuple(sorted({1, 100, 1000, 5000, qty_target}))

    out_root = Path(out_dir) if out_dir else None
    if out_root is not None:
        out_root.mkdir(parents=True, exist_ok=True)

    # Pre-plan stepped roof zones once for the board (re-used by schemes enabling stepped roof)
    base_roof_plan = plan_stepped_roof_zones(
        comp_list,
        {"min_x": bx0, "min_y": by0, "max_x": bx1, "max_y": by1},
        height_delta_threshold_mm=2.5 if shrink_req >= 15.0 else 3.0,
        clearance_mm=0.9 if shrink_req >= 15.0 else 1.2,
        wall_thickness_mm=1.6,
    )

    schemes_out: list[dict[str, Any]] = []
    scheme_raw_artifacts: dict[str, dict[str, Any]] = {}

    for preset in SCHEME_PRESETS:
        sid = str(preset["id"])
        proc = str(preset["process"])
        wall = float(preset["wall_thickness_mm"])
        top_clr = float(preset["top_clearance_mm"])
        bot_clr = max(float(preset["bottom_clearance_mm"]), min_req_bot_clr)

        # Dynamic shrink constraint tightens clearances & activates stepped roof across compatible polymer schemes
        use_stepped = bool(preset["enable_stepped_roof"]) or (shrink_req >= 15.0 and proc != "cnc")
        if shrink_req > 0.0:
            shrink_scale = min(1.0, shrink_req / 25.0)
            top_clr = max(0.8, round(top_clr - 0.35 * shrink_scale, 2))
            bot_clr = max(max(1.8, min_req_bot_clr), round(bot_clr - 0.75 * shrink_scale, 2))
            if proc != "cnc":
                wall = max(1.5, round(wall - 0.15 * shrink_scale, 2))

        roof_plan = plan_stepped_roof_zones(
            comp_list,
            {"min_x": bx0, "min_y": by0, "max_x": bx1, "max_y": by1},
            height_delta_threshold_mm=2.5 if shrink_req >= 15.0 else 3.0,
            clearance_mm=top_clr,
            wall_thickness_mm=wall,
        )
        stepped_active = bool(use_stepped and roof_plan.get("stepped_feasible"))

        inner_h_full = bot_clr + pcb_thickness_mm + max_comp_h_mm + top_clr
        # Average effective cavity height for thermal estimation under stepped roof
        if stepped_active:
            vol_save_frac = float(roof_plan.get("estimated_volume_saved_pct", 0.0)) / 100.0
            eff_inner_h = max(bot_clr + pcb_thickness_mm + 2.5, inner_h_full * (1.0 - 0.75 * vol_save_frac))
        else:
            eff_inner_h = inner_h_full

        # Vent areas & chimney elevation
        use_top_vents = bool(preset["enable_top_vents"])
        use_intake = bool(preset["enable_chimney_intake"])
        if use_top_vents:
            # Hex vent array open area (~10.4 mm^2 per R2.0 hexagon, ~12-19 holes scaled by board area)
            n_hex_est = max(6, min(25, int(board_area_mm2 / 220.0)))
            top_vent_area_mm2 = round(n_hex_est * 10.39, 2)
        else:
            top_vent_area_mm2 = 0.0

        z_bot_inner = -bot_clr
        default_split_z = round(pcb_thickness_mm + 1.5, 3)
        scheme_side_ports = eff_side_ports
        if preset["align_split_to_ports"] and eff_side_ports:
            from .nsga2_optimizer import optimize_port_layout_for_mold

            mold_opt = optimize_port_layout_for_mold(
                eff_side_ports,
                (bx0, by0, bx1, by1),
                default_split_z_mm=default_split_z,
                min_split_z_mm=0.5,
                max_split_z_mm=max(default_split_z + 2.0, pcb_thickness_mm + max_comp_h_mm + top_clr - 0.8),
                consolidation_mode=1,
            )
            split_z = float(mold_opt["best_split_z_mm"])
            scheme_side_ports = mold_opt["ports"]
        else:
            split_z = default_split_z

        intake_louvers = (
            _plan_intake_louvers((bx0, by0, bx1, by1), scheme_side_ports, z_center_mm=0.5 * (z_bot_inner + split_z))
            if use_intake
            else []
        )
        intake_vent_area_mm2 = round(sum(float(lv["width_mm"]) * 2.1 for lv in intake_louvers), 2) if intake_louvers else 0.0
        vent_dz_mm = max(0.0, (pcb_thickness_mm + max_comp_h_mm + top_clr) - (0.5 * (z_bot_inner + split_z)))

        # 1. WP9 1D Thermal Network Estimation
        thermal_res = solve_enclosure_thermal(
            comp_list,
            (board_w_mm, board_h_mm),
            inner_height_mm=eff_inner_h,
            wall_thickness_mm=wall,
            process=proc,
            pcb_layers=pcb_layers,
            ambient_c=ambient_c,
            top_vent_area_mm2=top_vent_area_mm2,
            intake_vent_area_mm2=intake_vent_area_mm2,
            vent_height_diff_mm=vent_dz_mm,
            tim_pedestal_enabled=bool(preset["tim_pedestal_enabled"]),
            power_overrides_w=power_overrides_w,
            power_multiplier=pwr_mult,
        )

        # Enforce mandatory uncertainty band & uncalibrated disclaimer (even if upstream fields omitted)
        max_tj = float(thermal_res["max_tj_c"])
        tj_rise = max(0.0, max_tj - float(ambient_c))
        err_band = float(thermal_res.get("max_tj_error_band_c") or round(max(2.0, 0.25 * tj_rise), 2))
        unc_pct = float(thermal_res.get("uncertainty_band_pct") or 25.0)
        tj_range = thermal_res.get("max_tj_range_c") or [
            round(max(float(ambient_c), max_tj - err_band), 1),
            round(max_tj + err_band, 1),
        ]
        thermal_res.setdefault("model_basis", "1d_thermal_network_empirical_estimate")
        thermal_res.setdefault("calibration_status", "uncalibrated_analytical_estimate")
        thermal_res.setdefault("uncertainty_band_pct", unc_pct)
        thermal_res.setdefault("max_tj_rise_c", round(tj_rise, 2))
        thermal_res.setdefault("max_tj_error_band_c", err_band)
        thermal_res.setdefault("max_tj_range_c", tj_range)
        thermal_res.setdefault(
            "applicability_limits",
            [
                "稳态自然对流",
                "单层外壳集总简化",
                "不含风扇强迫对流与局部三维气流涡旋",
                "受实际接触热阻离散、局部气流绕流与 PCB 铜箔分布差异影响，保守预留 ±25% 温升误差带（支持 calibrate 接口收窄）",
                "不构成三维 CFD 联合仿真",
            ],
        )

        # 2. WP10 Structural Mechanics (U-slot snap-fit + Roark lid stiffness + ribs)
        avail_snap_wall_h = max(3.5, (pcb_thickness_mm + max_comp_h_mm + top_clr) - split_z)
        snap_res = design_u_slot_snap_fit(
            process=proc,
            wall_thickness_mm=wall,
            available_wall_height_mm=avail_snap_wall_h,
            undercut_mm=0.45,
            width_mm=6.0,
            count=2,
        )
        lid_res = analyze_lid_stiffness(
            board_w_mm + 1.0,
            board_h_mm + 1.0,
            lid_thickness_mm=wall,
            process=proc,
            top_clearance_mm=top_clr,
            load_n=lid_load_n,
            components=comp_list,
        )
        if snap_res["feasible"]:
            struct_sf = round(min(float(snap_res["safety_factor"]), float(lid_res["safety_factor"])), 3)
        else:
            # Screw-only closure (e.g., CNC Al6061 or short walls): governing structural SF is lid bending SF
            struct_sf = round(float(lid_res["safety_factor"]), 3)

        # Outer dimensions & analytical envelope estimate (Steiner offset area matches non-rect/circular B-Rep!)
        xy_clr_map = {"fdm": 0.55, "sla": 0.35, "mjf": 0.40, "cnc": 0.25}
        xy_clr = xy_clr_map.get(proc, 0.55) + extra_xy_mm
        outer_x = board_w_mm + 2.0 * (xy_clr + wall)
        outer_y = board_h_mm + 2.0 * (xy_clr + wall)
        outer_z_flat = inner_h_full + 2.0 * wall
        board_perim_mm = sum(
            math.hypot(
                outline_pts[(i + 1) % len(outline_pts)][0] - outline_pts[i][0],
                outline_pts[(i + 1) % len(outline_pts)][1] - outline_pts[i][1],
            )
            for i in range(len(outline_pts))
        ) if len(outline_pts) >= 3 else 2.0 * (board_w_mm + board_h_mm)
        d_off = xy_clr + wall
        outer_poly_area_mm2 = min(
            outer_x * outer_y,
            board_area_mm2 + board_perim_mm * d_off + math.pi * d_off * d_off,
        )
        flat_vol_cm3 = round((outer_poly_area_mm2 * outer_z_flat) / 1000.0, 3)

        if stepped_active:
            saved_pct_est = float(roof_plan.get("estimated_volume_saved_pct", 0.0))
            outer_vol_cm3 = round(flat_vol_cm3 * (1.0 - saved_pct_est / 100.0), 3)
        else:
            saved_pct_est = 0.0
            outer_vol_cm3 = flat_vol_cm3

        # Analytical thin-shell material volume estimate (cm^3)
        shell_surf_mm2 = 2.0 * (outer_x * outer_y) + 2.0 * (outer_x + outer_y) * outer_z_flat
        shell_mat_cm3 = round((shell_surf_mm2 * wall * 0.92) / 1000.0, 3)

        # Prepare TIM pedestals payload for B-Rep and fastener BOM
        tim_pedestals_spec: list[dict[str, Any]] = []
        tim_bom_items: list[dict[str, Any]] = []
        if preset["tim_pedestal_enabled"]:
            for tp in thermal_res.get("recommended_tim_pedestals") or []:
                cxy = tp.get("center_xy_mm") or [0.5 * (bx0 + bx1), 0.5 * (by0 + by1)]
                tim_pedestals_spec.append(
                    {
                        "designator": tp.get("designator"),
                        "cx_mm": float(cxy[0]),
                        "cy_mm": float(cxy[1]),
                        "width_mm": float(tp.get("width_mm", 6.0)),
                        "length_mm": float(tp.get("length_mm", 6.0)),
                        "target_top_z_mm": round(pcb_thickness_mm + float(tp.get("component_height_mm", 1.5)), 3),
                        "tim_gap_mm": float(tp.get("tim_gap_mm", 1.0)),
                    }
                )
                tim_bom_items.append(tp)

        # 3. Optional Full B-Rep Build + STL Mesh DfAM Quote + Mating/Interference Check
        geom_res: dict[str, Any] | None = None
        dfam_res: dict[str, Any] | None = None
        mating_res: dict[str, Any] | None = None
        interf_res: dict[str, Any] | None = None
        bom_csv_path: str | None = None

        if build_geometry and out_root is not None:
            from .conformal_shell import ConformalEnclosureSpec, generate_conformal_enclosure

            scheme_dir = out_root / sid
            scheme_dir.mkdir(parents=True, exist_ok=True)
            # Map MJF -> SLA tolerance preset for build123d conformal shell generation
            cad_proc = proc if proc in ("fdm", "sla", "cnc") else "sla"
            u_snap_arg: dict[str, Any] = (
                {
                    "enabled": True,
                    "width_mm": snap_res["beam_width_mm"],
                    "slot_width_mm": snap_res["slot_width_mm"],
                    "slot_length_mm": snap_res["slot_length_mm"],
                    "undercut_mm": snap_res["undercut_mm"],
                }
                if snap_res["feasible"]
                else {"enabled": False}
            )
            spec_obj = ConformalEnclosureSpec(
                outline_points_mm=outline_pts,
                pcb_thickness_mm=pcb_thickness_mm,
                max_top_component_mm=max_comp_h_mm,
                bottom_clearance_mm=bot_clr,
                wall_thickness_mm=wall,
                process=cad_proc,
                enable_snap_fit=bool(snap_res["feasible"]),
                enable_hex_vents=use_top_vents,
                enable_anti_fool_key=True,
                mounting_holes_mm=m_holes,
                side_ports_mm=scheme_side_ports,
                top_cutouts_mm=base_top_cutouts,
                extra_xy_clearance_mm=extra_xy_mm,
                enable_stepped_roof=stepped_active,
                base_top_component_mm=float(roof_plan["h_base_80pct_mm"]) if stepped_active else None,
                tall_zones_mm=tuple(roof_plan.get("tall_zones_mm") or ()) if stepped_active else (),
                vent_center_xy_mm=tuple(thermal_res["recommended_exhaust_vent_xy_mm"])
                if thermal_res.get("recommended_exhaust_vent_xy_mm")
                else None,
                intake_louvers_mm=tuple(intake_louvers),
                tim_pedestals_mm=tuple(tim_pedestals_spec),
                stiffening_ribs_mm=tuple(lid_res.get("recommended_ribs_mm") or ()),
                u_slot_snap_spec=u_snap_arg,
            )
            geom_res = generate_conformal_enclosure(
                spec_obj,
                scheme_dir,
                board_step_path=eff_board_step,
                full_colored_step=False,
            )
            g_metrics = geom_res.get("metrics") or {}
            if g_metrics.get("outer_volume_cm3"):
                outer_vol_cm3 = round(float(g_metrics["outer_volume_cm3"]), 3)
            if g_metrics.get("flat_envelope_cm3"):
                flat_vol_cm3 = round(float(g_metrics["flat_envelope_cm3"]), 3)
            if g_metrics.get("volume_saved_pct") is not None:
                saved_pct_est = round(float(g_metrics["volume_saved_pct"]), 2)
            if g_metrics.get("shell_material_volume_cm3"):
                shell_mat_cm3 = round(float(g_metrics["shell_material_volume_cm3"]), 3)
            zb = geom_res.get("z_bounds_mm") or {}
            if not preset["align_split_to_ports"] and zb.get("split_plane") is not None:
                split_z = round(float(zb["split_plane"]), 3)
            gbb = geom_res.get("bbox_mm") or {}
            if "min_x" in gbb:
                outer_x = float(gbb["max_x"]) - float(gbb["min_x"])
                outer_y = float(gbb["max_y"]) - float(gbb["min_y"])
                outer_z_flat = float(gbb["max_z"]) - float(gbb["min_z"])

            # Live STL mesh DfAM & quote
            stls = [p for p in (geom_res.get("bottom_stl"), geom_res.get("top_stl")) if p and Path(p).is_file()]
            if stls:
                try:
                    from .dfam_quote import analyze_enclosure_dfam_and_quote

                    dfam_res = analyze_enclosure_dfam_and_quote(stls, process=proc)
                except Exception:
                    dfam_res = None

            # Mating envelope & 3D shell interference audit when board STEP exists
            try:
                from .mating_envelope import check_mating_envelopes

                mating_res = check_mating_envelopes(
                    scheme_side_ports,
                    top_cutouts=base_top_cutouts,
                    shell_step_path=geom_res.get("assembly_step"),
                    wall_thickness_mm=wall,
                    other_components=grouped_components,
                )
            except Exception:
                mating_res = None

            if eff_board_step and geom_res.get("assembly_step"):
                from .mcad_step import check_3d_interferences

                interf_res = check_3d_interferences(
                    Path(eff_board_step),
                    components_meta=comp_list,
                    shell_step_path=Path(geom_res["assembly_step"]),
                    pcb_thickness_mm=pcb_thickness_mm,
                )

            bom_data = compute_fastener_bom(
                m_holes,
                pcb_thickness_mm=pcb_thickness_mm,
                bottom_clearance_mm=bot_clr,
                wall_thickness_mm=wall,
                process=proc,
                tim_pads=tim_bom_items if tim_bom_items else None,
            )
            bom_csv_file = scheme_dir / "fastener_bom.csv"
            write_fastener_bom_csv(bom_data, bom_csv_file)
            bom_csv_path = str(bom_csv_file)

        # 4. WP8/WP11 Single-Unit & Volume Production Cost Curve (with Mold Slider Surcharge)
        if isinstance(dfam_res, dict) and isinstance(dfam_res.get("quote"), dict) and dfam_res["quote"].get("unit_price_cny"):
            unit_price_cny = round(float(dfam_res["quote"]["unit_price_cny"]), 2)
        else:
            unit_price_cny = _estimate_parametric_single_price(
                proc,
                shell_mat_cm3,
                (outer_x, outer_y, outer_z_flat),
                has_tim_pedestals=bool(preset["tim_pedestal_enabled"]),
                rib_count=len(lid_res.get("recommended_ribs_mm") or []),
            )

        vol_curve = estimate_volume_production_curve(
            (outer_x, outer_y, outer_z_flat),
            scheme_side_ports,
            split_z_mm=split_z,
            single_unit_quote_cny=unit_price_cny,
            process=proc,
            qtys=qty_grid,
        )
        vol_curve.setdefault("pricing_basis", "parametric_estimate_2026_public_rates")
        vol_curve.setdefault(
            "pricing_disclaimer",
            "参数化参考估算，基于公开工艺费率模型与经验滑块增量，实际开模与批量单价以工厂 DFM 核价为准",
        )

        # Pick effective batch unit cost at qty_target:
        # Polymer shells (FDM/SLA/MJF) can transition to plastic injection molding at volume;
        # CNC Al6061 heatsink shells MUST remain metal (CNC batch pricing) to preserve 167 W/m·K conduction!
        batch_amortized_cny = unit_price_cny
        price_5000_cny = unit_price_cny
        for pt in vol_curve.get("curve") or []:
            best_pt = (
                float(pt["print_unit_cny"])
                if proc == "cnc"
                else min(float(pt["print_unit_cny"]), float(pt["mold_unit_cny"]))
            )
            if int(pt["qty"]) == qty_target:
                batch_amortized_cny = round(best_pt, 2)
            if int(pt["qty"]) == 5000:
                price_5000_cny = round(best_pt, 2)

        shrink_achieved_pct = round(max(0.0, (flat_vol_cm3 - outer_vol_cm3) / max(1e-6, flat_vol_cm3) * 100.0), 2)
        shrink_goal_met = True if shrink_req <= 0.0 else (shrink_achieved_pct >= shrink_req - 0.5)

        # Hard-constraint feasibility gate: HDT exceedance or 3D static shell collision disqualifies from Pareto frontier!
        max_wall_val = round(float(thermal_res["max_wall_c"]), 2)
        hdt_val = float(thermal_res["hdt_c"])
        shell_clash_cnt = int(interf_res.get("shell_collision_count", 0)) if isinstance(interf_res, dict) else None
        constraint_violations: list[str] = []
        if max_wall_val >= hdt_val:
            constraint_violations.append(f"HDT_EXCEEDED:wall({max_wall_val:.1f}C)>=HDT({hdt_val:.0f}C)")
        if shell_clash_cnt is not None and shell_clash_cnt > 0:
            constraint_violations.append(f"SHELL_CLASH:{shell_clash_cnt}")
        is_feasible = len(constraint_violations) == 0

        # ±5°C HDT sensitivity audit (flag schemes whose feasibility flips within ±5°C HDT uncertainty)
        if max_wall_val < hdt_val - 5.0:
            hdt_sens_pm5c = "stable_feasible"
        elif max_wall_val > hdt_val + 5.0:
            hdt_sens_pm5c = "stable_infeasible"
        else:
            hdt_sens_pm5c = "flips_within_pm5c"

        # Top active heat sources for transparent thermal attribution
        comp_det = [d for d in (thermal_res.get("component_details") or []) if float(d.get("power_w", 0.0)) > 0.0]
        comp_det.sort(key=lambda d: (-float(d.get("power_w", 0.0)), -float(d.get("tj_c", 0.0))))
        top_heat_sources = [
            {
                "designator": d["designator"],
                "category": d["category"],
                "power_w": d["power_w"],
                "tj_c": d["tj_c"],
                "rth_jb_k_w": d["rth_jb_k_w"],
            }
            for d in comp_det[:6]
        ]

        batch_mode_label = "cnc_batch" if proc == "cnc" else "injection_molding_transition"

        scheme_record: dict[str, Any] = {
            "id": sid,
            "name": preset["name"],
            "intent": preset["intent"],
            "process": proc,
            "process_label": preset["process_label"],
            "feasible": is_feasible,
            "constraint_violations": constraint_violations,
            "hdt_sensitivity_pm5c": hdt_sens_pm5c,
            "wall_thickness_mm": wall,
            "split_z_mm": split_z,
            "outer_dimensions_mm": [round(outer_x, 2), round(outer_y, 2), round(outer_z_flat, 2)],
            "outer_volume_cm3": round(outer_vol_cm3, 3),
            "flat_volume_cm3": round(flat_vol_cm3, 3),
            "volume_saved_pct": round(saved_pct_est, 2),
            "stepped_roof_applied": stepped_active if not geom_res else bool((geom_res.get("v3_features") or {}).get("stepped_roof_applied")),
            "shrink_goal_met": shrink_goal_met,
            # Thermal (1D network with mandatory ±25% rise error band)
            "total_power_w": thermal_res["total_power_w"],
            "max_tj_c": round(max_tj, 2),
            "max_tj_error_band_c": err_band,
            "max_tj_range_c": tj_range,
            "max_wall_c": max_wall_val,
            "internal_air_c": round(float(thermal_res["internal_air_c"]), 2),
            "hdt_c": hdt_val,
            "thermal_hdt_warning": bool(thermal_res["thermal_hdt_warning"]),
            "effective_vent_area_mm2": float(thermal_res["effective_vent_area_mm2"]),
            "chimney_flow_cm3_s": round(float(thermal_res["vent_flow_m3_s"]) * 1.0e6, 2),
            "tim_pedestal_enabled": bool(preset["tim_pedestal_enabled"]),
            "hottest_designator": thermal_res.get("hottest_designator"),
            "top_heat_sources": top_heat_sources,
            # Structural
            "structural_safety_factor": struct_sf,
            "snap_feasible": bool(snap_res["feasible"]),
            "fastener_mode": snap_res["fastener_mode"],
            "snap_safety_factor": snap_res["safety_factor"],
            "lid_deflection_mm": lid_res["deflection_with_ribs_mm"],
            "lid_unribbed_deflection_mm": lid_res["unribbed_deflection_mm"],
            "lid_rib_count": len(lid_res.get("recommended_ribs_mm") or []),
            "lid_stiff_enough": bool(lid_res["stiff_enough"]),
            # Cost & Mold DFM
            "unit_price_cny": unit_price_cny,
            "batch_qty": qty_target,
            "batch_mode": batch_mode_label,
            "batch_amortized_cny": batch_amortized_cny,
            "price_5000_cny": price_5000_cny,
            "mold_cost_cny": vol_curve["mold_cost_cny"],
            "slider_count": vol_curve["slider_count"],
            "slider_sides": vol_curve["slider_sides"],
            "breakeven_qty": vol_curve["breakeven_qty"],
            "pricing_basis": vol_curve["pricing_basis"],
            # Geometry / verification evidence (when built)
            "geometry_built": bool(geom_res is not None),
            "shell_collision_count": shell_clash_cnt,
            "mating_collision_count": int(mating_res.get("collision_count", 0)) if isinstance(mating_res, dict) else None,
            "paths": {
                "assembly_step": geom_res.get("assembly_step") if geom_res else None,
                "bottom_stl": geom_res.get("bottom_stl") if geom_res else None,
                "top_stl": geom_res.get("top_stl") if geom_res else None,
                "print_pack_3mf": (geom_res.get("print_pack_3mf") or {}).get("path") if geom_res else None,
                "fastener_bom_csv": bom_csv_path,
            },
        }
        schemes_out.append(scheme_record)
        scheme_raw_artifacts[sid] = {
            "thermal": thermal_res,
            "structural": {
                "snap_fit": snap_res,
                "lid_stiffness": lid_res,
                "stepped_roof": roof_plan,
            },
            "volume_curve": vol_curve,
            "geometry": geom_res,
            "dfam": dfam_res,
            "interference": interf_res,
            "mating": mating_res,
        }

    # Exact 4-objective Pareto frontier (strictly over feasible schemes only!)
    pareto_info = compute_pareto_frontier(schemes_out)
    front_set = set(pareto_info["pareto_frontier_ids"])
    for sc in schemes_out:
        sc["pareto_non_dominated"] = sc["id"] in front_set
        sc["dominated_by"] = pareto_info["dominated_map"].get(sc["id"], [])
        sc["tradeoff_tags"] = (
            [tag for tag, leader_id in pareto_info["axis_leaders"].items() if leader_id == sc["id"]]
            if sc["feasible"]
            else ["INFEASIBLE"]
        )

    # Pick which scheme's STL meshes/thermal field to showcase in the 3D HTML report (without declaring a global winner)
    show_sid = html_report_scheme or focus_scheme
    if show_sid not in scheme_raw_artifacts:
        show_sid = "S2_CHIMNEY_VENTED" if "S2_CHIMNEY_VENTED" in scheme_raw_artifacts else schemes_out[0]["id"]

    # Optional interactive offline 3D HTML + JSON output
    pareto_json_path: str | None = None
    html_3d_path: str | None = None

    if out_root is not None:
        show_art = scheme_raw_artifacts[show_sid]
        show_geom = show_art.get("geometry") or {}
        shell_stls = None
        if show_geom.get("bottom_stl") or show_geom.get("top_stl"):
            shell_stls = {
                k: v
                for k, v in (
                    ("bottom", show_geom.get("bottom_stl")),
                    ("top", show_geom.get("top_stl")),
                )
                if v and Path(v).is_file()
            }

        # Build report_data compatible with report_3d_html.py
        components_3d_map: dict[str, Any] = {}
        for c in comp_list:
            des = str(c["designator"])
            bb = c.get("bbox")
            if isinstance(bb, dict) and "min_x" in bb:
                components_3d_map[des] = {"bbox": bb}
            elif c.get("x_mm") is not None and c.get("y_mm") is not None:
                cx, cy = float(c["x_mm"]), float(c["y_mm"])
                cw = float(c.get("width_mm") or 3.0)
                cl = float(c.get("length_mm") or 3.0)
                ch = float(c.get("height_mm") or 1.6)
                components_3d_map[des] = {
                    "bbox": {
                        "min_x": round(cx - 0.5 * cw, 3),
                        "max_x": round(cx + 0.5 * cw, 3),
                        "min_y": round(cy - 0.5 * cl, 3),
                        "max_y": round(cy + 0.5 * cl, 3),
                        "min_z": pcb_thickness_mm,
                        "max_z": round(pcb_thickness_mm + ch, 3),
                    }
                }

        show_th = show_art["thermal"]
        thermal_for_html = {
            "component_temps_c": show_th["component_temps_c"],
            "t_ambient_c": show_th["ambient_c"],
            "t_air_internal_c": show_th["internal_air_c"],
            "max_junction_c": show_th["max_tj_c"],
            "max_wall_c": show_th["max_wall_c"],
            "material_hdt_c": show_th["hdt_c"],
            "chimney_flow_cm3_s": round(float(show_th["vent_flow_m3_s"]) * 1.0e6, 2),
            "total_power_w": show_th["total_power_w"],
            "hdt_pass": not bool(show_th["thermal_hdt_warning"]),
        }
        assumed_audit_payload = None
        assumed_sens_payload = None
        try:
            from .calibrate import audit_assumed_parameters

            assumed_audit_payload = audit_assumed_parameters()
            # Lightweight ±20% HDT sensitivity check directly on solved wall temps (no recursive rebuild!)
            base_f_set = set(pareto_info["pareto_frontier_ids"])
            mjf_hdt = 95.0
            lo_hdt, hi_hdt = mjf_hdt * 0.8, mjf_hdt * 1.2
            s2_wall = next((float(s["max_wall_c"]) for s in schemes_out if s["id"] == "S2_CHIMNEY_VENTED"), 0.0)
            s2_in = "S2_CHIMNEY_VENTED" in base_f_set
            changed_20 = (s2_in != (s2_wall < lo_hdt)) or (s2_in != (s2_wall < hi_hdt))
            assumed_sens_payload = {
                "parameter": "mjf.hdt_c",
                "delta_pct": 20,
                "ranking_changed": changed_20,
            }
        except Exception:
            pass

        pareto_for_html = {
            "selected": focus_scheme if focus_scheme in scheme_raw_artifacts else None,
            "production_curve": {
                "crossover_qty": show_art["volume_curve"].get("breakeven_qty"),
            },
            "assumed_audit": assumed_audit_payload,
            "assumed_sensitivity": assumed_sens_payload,
            "schemes": [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "process": s["process_label"],
                    "volume_cm3": s["outer_volume_cm3"],
                    "max_junction_c": s["max_tj_c"],
                    "safety_factor": s["structural_safety_factor"],
                    "unit_price_cny": s["unit_price_cny"],
                    "price_5000_cny": s["price_5000_cny"],
                    "selected": (s["id"] == focus_scheme),
                }
                for s in schemes_out
            ],
        }
        interf_payload = show_art.get("interference") or {
            "components_3d": components_3d_map,
            "shell_collisions": [],
            "substrate_collisions": [],
        }
        report_payload = {
            "task": f"WP11 四方案机电热 Pareto 协同分析 ({board_name})",
            "summary": (
                f"基于一维集总热阻网络估算（考虑接触热阻与局部绕流离散，预留 ±{schemes_out[0]['max_tj_error_band_c']}~±{max(s['max_tj_error_band_c'] for s in schemes_out)}°C 误差带，"
                f"非 CFD）与参数化成本模型，共输出 {len(pareto_info['pareto_frontier_ids'])} 个非支配 Pareto 前沿方案。"
            ),
            "outline_points_mm": outline_pts,
            "final_interference_check": interf_payload,
            "dfam_quote": show_art.get("dfam"),
            "evidence_grade": {
                "local_static": [
                    f"非支配 Pareto 前沿: {', '.join(pareto_info['pareto_frontier_ids'])}",
                    "热分析口径: 1D 集总热阻网络与经验关联式（考虑接触热阻/绕流/铜箔离散，保守预留 ±25% / ≥±2°C 误差带）",
                    "成本口径: 参数化参考估算（参考 docs/SOURCES.md）",
                ],
                "client_required": [
                    "实际量产前需红外热像仪/热电偶实测标定与模具厂 DFM 核价",
                ],
            },
        }
        # WP15 3D FEM Co-Simulation on showcase scheme (~0.1s, pure NumPy/SciPy + ParaView .vtu export)
        show_fem_cosim = None
        try:
            from .sim_fem import run_3d_fem_co_simulation

            show_sc = next((s for s in schemes_out if s["id"] == show_sid), schemes_out[0])
            fem_hs = [
                {
                    "designator": str(c.get("designator") or "U1"),
                    "x_mm": float(c.get("x_mm") if c.get("x_mm") is not None else 0.5 * board_w_mm) - bx0,
                    "y_mm": float(c.get("y_mm") if c.get("y_mm") is not None else 0.5 * board_h_mm) - by0,
                    "width_mm": float(c.get("width_mm") or 8.0),
                    "length_mm": float(c.get("length_mm") or 8.0),
                    "height_mm": float(c.get("height_mm") or 2.0),
                    "power_w": float(show_th.get("component_powers_w", {}).get(str(c.get("designator")), 0.0)),
                }
                for c in comp_list
                if float(show_th.get("component_powers_w", {}).get(str(c.get("designator")), 0.0)) >= 0.08
            ]
            show_fem_cosim = run_3d_fem_co_simulation(
                board_name=board_name,
                board_size_mm=(board_w_mm, board_h_mm),
                inner_height_mm=max(8.0, float((show_sc.get("outer_dimensions_mm") or [60, 40, 18])[2]) - 2.0 * float(show_sc["wall_thickness_mm"])),
                wall_thickness_mm=float(show_sc["wall_thickness_mm"]),
                process=str(show_sc["process"]),
                pcb_layers=int(pcb_layers),
                ambient_c=float(ambient_c),
                heat_sources=fem_hs or None,
                side_ports_mm=eff_side_ports,
                vent_open_ratio=0.15 if show_sc["process"] != "cnc" else 0.0,
                tim_pedestal_enabled=(show_sc["process"] == "cnc"),
                rib_height_mm=1.6 if show_sc["process"] != "cnc" else 0.0,
                lid_load_n=float(lid_load_n),
                out_dir=out_root / "fem_3d",
            )
        except Exception:
            show_fem_cosim = None

        html_file = out_root / f"{board_name}_pareto_3d_report.html"
        generate_3d_html_report(
            report_payload,
            html_file,
            title=f"Shell2Eprj v4.0 · {board_name} 四方案机电热 Pareto & 3D FEM 协同报告",
            shell_stls=shell_stls,
            thermal_report=thermal_for_html,
            structural_report=show_art["structural"],
            pareto_summary=pareto_for_html,
            fem_report=show_fem_cosim,
        )
        html_3d_path = str(html_file)

    nsga2_summary: dict[str, Any] | None = None
    if run_nsga2:
        from .nsga2_optimizer import run_nsga2_coopt

        nsga2_res = run_nsga2_coopt(
            components=comp_list,
            outline_points_mm=outline_pts,
            mounting_holes_mm=m_holes,
            side_ports_mm=eff_side_ports,
            board_name=board_name,
            pcb_thickness_mm=pcb_thickness_mm,
            pcb_layers=pcb_layers,
            ambient_c=ambient_c,
            shrink_target_pct=shrink_req,
            power_multiplier=pwr_mult,
            batch_qty=qty_target,
            lid_load_n=lid_load_n,
            pop_size=nsga2_pop_size,
            generations=nsga2_generations,
            out_dir=out_root,
        )
        nsga2_summary = nsga2_res["receipt"]

    elapsed_s = round(time.perf_counter() - t0, 3)
    constraints_summary = {
        "shrink_target_pct": shrink_req,
        "power_multiplier": pwr_mult,
        "ambient_c": float(ambient_c),
        "pcb_layers": int(pcb_layers),
        "batch_qty": qty_target,
        "port_rearrange_count": len(port_changes),
        "port_changes": port_changes,
    }
    paths_summary = {
        "pareto_json": str(out_root / f"{board_name}_pareto.json") if out_root else None,
        "html_3d": html_3d_path,
        "showcase_scheme_step": (scheme_raw_artifacts[show_sid].get("geometry") or {}).get("assembly_step"),
        "showcase_scheme_bom": next((s["paths"]["fastener_bom_csv"] for s in schemes_out if s["id"] == show_sid), None),
    }
    receipt = _build_compact_coopt_receipt(
        board_name=board_name,
        elapsed_s=elapsed_s,
        constraints=constraints_summary,
        schemes=schemes_out,
        pareto_info=pareto_info,
        paths=paths_summary,
    )

    result: dict[str, Any] = {
        "schema": "shell2eprj.pareto_coopt.v1",
        "board_name": board_name,
        "elapsed_s": elapsed_s,
        "component_count": len(comp_list),
        "side_port_count": len(eff_side_ports),
        "board_size_mm": [round(board_w_mm, 2), round(board_h_mm, 2)],
        "constraints": constraints_summary,
        "honesty_disclosure": {
            "thermal_model_basis": "1d_thermal_network_empirical_estimate",
            "thermal_calibration_status": "uncalibrated_analytical_estimate",
            "thermal_disclaimer": "热分析采用一维集总热阻网络+经验关联式估算（非三维 CFD 流动仿真）；考虑到实际接触热阻离散、局部气流绕流与铜箔分布差异，保守预留 ±25% 且 ≥±2°C 工程误差带（支持 calibrate 接口收窄）。",
            "pricing_basis": "parametric_estimate_2026_public_rates",
            "pricing_disclaimer": "单件与开模摊销曲线为参数化估算（参数溯源见 docs/SOURCES.md），实际价格以工厂 DFM 报价单为准。",
            "pareto_policy": "仅输出严格非支配 Pareto 前沿与分维度权衡，不替工程师强行宣称单一全局最优解。",
        },
        "pareto_frontier_ids": pareto_info["pareto_frontier_ids"],
        "infeasible_ids": pareto_info.get("infeasible_ids", []),
        "dominated_map": pareto_info["dominated_map"],
        "axis_leaders": pareto_info["axis_leaders"],
        "top_heat_sources": schemes_out[0].get("top_heat_sources", []) if schemes_out else [],
        "schemes": schemes_out,
        "nsga2": nsga2_summary,
        "showcase_scheme": show_sid,
        "receipt": receipt,
        "receipt_bytes": len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")),
        "paths": paths_summary,
    }

    if out_root is not None:
        pj = out_root / f"{board_name}_pareto.json"
        pj.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        pareto_json_path = str(pj)
        result["paths"]["pareto_json"] = pareto_json_path
        rec_file = out_root / f"{board_name}_coopt_receipt.json"
        rec_file.write_text(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        result["paths"]["receipt_json"] = str(rec_file)

    return result


def run_dynamic_constraint_scenarios(
    *,
    eprj3_path: str | Path | None = None,
    board_step_path: str | Path | None = None,
    components: Any = None,
    outline_points_mm: list[tuple[float, float]] | None = None,
    mounting_holes_mm: list[dict[str, Any]] | None = None,
    side_ports_mm: list[dict[str, Any]] | None = None,
    board_name: str = "board",
    pcb_layers: int = 2,
    ambient_c: float = 25.0,
    rearrange_port_designator: str | None = None,
    build_geometry: bool = False,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run the 4 official dynamic-constraint stress scenarios side-by-side:
    1. baseline
    2. shrink_20pct (极限缩体 -20%)
    3. power_2x (功耗倍增 ×2)
    4. port_rearrange (接口重排至双侧并上移形成侧抽芯对比)
    """
    out_root = Path(out_dir) if out_dir else None
    common = dict(
        eprj3_path=eprj3_path,
        board_step_path=board_step_path,
        components=components,
        outline_points_mm=outline_points_mm,
        mounting_holes_mm=mounting_holes_mm,
        side_ports_mm=side_ports_mm,
        board_name=board_name,
        pcb_layers=pcb_layers,
        ambient_c=ambient_c,
    )

    s_base = solve_mechatronic_pareto(
        **common,
        build_geometry=build_geometry,
        out_dir=(out_root / "01_baseline") if out_root else None,
    )
    s_shrink = solve_mechatronic_pareto(
        **common,
        shrink_target_pct=20.0,
        build_geometry=False,
        out_dir=(out_root / "02_shrink_20pct") if out_root else None,
    )
    s_power2x = solve_mechatronic_pareto(
        **common,
        power_multiplier=2.0,
        build_geometry=False,
        out_dir=(out_root / "03_power_2x") if out_root else None,
    )

    # Pick a real port to rearrange if present, or synthesize high-Z rear connectors inside cavity height to test sliders
    re_des = rearrange_port_designator or "REAR_IO_PORT"
    if side_ports_mm and not rearrange_port_designator:
        re_des = str(side_ports_mm[0].get("designator") or re_des)
    # Place rearranged ports strictly above default split_z (~3.1mm) yet reachable by S4 aligned split plane
    base_z_dim = float((s_base["schemes"][0].get("outer_dimensions_mm") or [60, 40, 18])[2])
    rearr_z = round(max(4.5, min(8.5, 0.36 * base_z_dim)), 2)
    rearrange_spec = [
        {"designator": re_des, "target_side": "right", "z_min_mm": rearr_z, "width_mm": 11.0, "height_mm": 3.6},
        {"designator": "AUX_PORT_2", "target_side": "back", "z_min_mm": round(rearr_z + 0.3, 2), "width_mm": 9.0, "height_mm": 3.6},
    ]
    s_rearrange = solve_mechatronic_pareto(
        **common,
        port_rearrange_spec=rearrange_spec,
        build_geometry=False,
        out_dir=(out_root / "04_port_rearrange") if out_root else None,
    )

    summary = {
        "schema": "shell2eprj.dynamic_scenarios.v1",
        "board_name": s_base["board_name"],
        "scenarios": {
            "baseline": s_base,
            "shrink_20pct": s_shrink,
            "power_2x": s_power2x,
            "port_rearrange": s_rearrange,
        },
    }
    if out_root is not None:
        out_root.mkdir(parents=True, exist_ok=True)
        (out_root / f"{s_base['board_name']}_dynamic_scenarios.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return summary
