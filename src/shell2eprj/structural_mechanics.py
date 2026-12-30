"""Shell2Eprj v3.0 WP10 — 结构力学核（U 槽悬臂梁卡扣、Roark 顶盖挠度加筋、阶梯缩体屋顶分区）。

100% 纯 Python 标准库实现：
  1. BASF 悬臂梁卡扣方程 (eps_max = 1.5 * t * y * Q / L^2, Q=1.15)，含 FDM Z 向层间各向异性折减 k_aniso=0.65
     及 CNC Al6061 自动禁卡扣回退纯螺钉；
  2. Roark 矩形平板中心集中力 (30 N) 最大挠度与弯曲应力分析，超限自动避开高器件 AABB 规划 1.6×1.8mm 加强筋，
     并用平行轴定理 T 型截面等效惯性矩 I_T / I_0 重算加筋挠度与安全系数；
  3. 器件高度 80% 分位阶梯缩体屋顶聚类分析与低矮区限高 DRC 矩形精确剖分。
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any

from .footprint_infer import classify_component_missing

__all__ = [
    "STRUCTURAL_MATERIALS",
    "design_u_slot_snap_fit",
    "analyze_lid_stiffness",
    "plan_stepped_roof_zones",
]

STRUCTURAL_MATERIALS: dict[str, dict[str, Any]] = {
    "fdm": {
        "material": "PLA",
        "e_mpa": 2800.0,
        "eps_yield_bulk": 0.022,
        "k_aniso": 0.65,  # Z-axis interlayer tensile/flexural anisotropy factor
        "poisson": 0.35,
        "friction_mu": 0.30,
    },
    "sla": {
        "material": "SLA_9600",
        "e_mpa": 2350.0,
        "eps_yield_bulk": 0.025,
        "k_aniso": 0.90,
        "poisson": 0.36,
        "friction_mu": 0.32,
    },
    "mjf": {
        "material": "PA12",
        "e_mpa": 1750.0,
        "eps_yield_bulk": 0.040,
        "k_aniso": 0.85,
        "poisson": 0.38,
        "friction_mu": 0.25,
    },
    "sls": {
        "material": "PA12",
        "e_mpa": 1750.0,
        "eps_yield_bulk": 0.040,
        "k_aniso": 0.85,
        "poisson": 0.38,
        "friction_mu": 0.25,
    },
    "cnc": {
        "material": "AL6061",
        "e_mpa": 68900.0,
        "eps_yield_bulk": 0.004,
        "k_aniso": 1.00,
        "poisson": 0.33,
        "friction_mu": 0.20,
    },
}

_PROC_ALIASES: dict[str, str] = {
    "fdm": "fdm",
    "pla": "fdm",
    "petg": "fdm",
    "fdm_pla_petg": "fdm",
    "sla": "sla",
    "sla_9600": "sla",
    "sla_9600_resin": "sla",
    "sla_8228": "sla",
    "sla_8228_resin": "sla",
    "mjf": "mjf",
    "mjf_pa12_nylon": "mjf",
    "pa12": "mjf",
    "sls": "sls",
    "cnc": "cnc",
    "al6061": "cnc",
    "cnc_al6061": "cnc",
}


def _resolve_struct_process(process: str) -> str:
    return _PROC_ALIASES.get(str(process or "fdm").lower().strip(), "fdm")


def _get_val(obj: Any, *keys: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        for k in keys:
            if k in obj and obj[k] is not None:
                return obj[k]
        return default
    for k in keys:
        if hasattr(obj, k):
            v = getattr(obj, k)
            if v is not None:
                return v
    return default


def _extract_comp_boxes(components: Any) -> list[dict[str, Any]]:
    if components is None:
        return []
    if isinstance(components, Mapping):
        seq: Iterable[Any] = [
            ({**v, "designator": v.get("designator") or k} if isinstance(v, Mapping) else v)
            for k, v in components.items()
        ]
    else:
        seq = components

    items: list[dict[str, Any]] = []
    for idx, c in enumerate(seq):
        des = str(_get_val(c, "designator", "ref", "id", default=f"CMP{idx + 1}")).strip() or f"CMP{idx + 1}"
        fp = str(_get_val(c, "footprint_name", "footprint", "package", default="")).strip()
        name = str(_get_val(c, "name", "value", "comment", default="")).strip()
        bbox = _get_val(c, "bbox", "comp_bbox_mm", default=None)
        if not isinstance(bbox, Mapping):
            bbox = None

        w_raw = _get_val(c, "footprint_width_mm", "width_mm", "w_mm", default=None)
        l_raw = _get_val(c, "footprint_length_mm", "length_mm", "l_mm", default=None)
        x_raw = _get_val(c, "x_mm", "x", default=None)
        y_raw = _get_val(c, "y_mm", "y", default=None)

        if bbox and "min_x" in bbox and "max_x" in bbox:
            x0, x1 = float(bbox["min_x"]), float(bbox["max_x"])
            cx = 0.5 * (x0 + x1) if x_raw is None else float(x_raw)
            w_mm = max(0.4, (x1 - x0) if w_raw is None else float(w_raw))
        else:
            cx = float(x_raw) if x_raw is not None else 0.0
            w_mm = max(0.4, float(w_raw) if w_raw is not None else 2.4)
            x0, x1 = cx - 0.5 * w_mm, cx + 0.5 * w_mm

        if bbox and "min_y" in bbox and "max_y" in bbox:
            y0, y1 = float(bbox["min_y"]), float(bbox["max_y"])
            cy = 0.5 * (y0 + y1) if y_raw is None else float(y_raw)
            l_mm = max(0.4, (y1 - y0) if l_raw is None else float(l_raw))
        else:
            cy = float(y_raw) if y_raw is not None else 0.0
            l_mm = max(0.4, float(l_raw) if l_raw is not None else 2.4)
            y0, y1 = cy - 0.5 * l_mm, cy + 0.5 * l_mm

        h_raw = _get_val(c, "height_mm", "comp_height_mm", "max_z_mm", "inferred_height_mm", default=None)
        if h_raw is not None:
            h_mm = float(h_raw)
        elif bbox and "max_z" in bbox:
            min_z = float(bbox.get("min_z", 1.6))
            max_z = float(bbox["max_z"])
            h_mm = max(0.0, (max_z - 1.6) if min_z >= 1.2 else (max_z - min_z))
        else:
            cl = classify_component_missing({"designator": des, "footprint": fp, "name": name})
            if cl.get("tier") == "exact-none":
                h_mm = 0.0
            elif cl.get("inferred_height_mm") is not None:
                h_mm = float(cl["inferred_height_mm"])
            else:
                h_mm = 1.4

        if h_mm <= 0.01:
            continue

        items.append(
            {
                "designator": des,
                "x0": min(x0, x1),
                "x1": max(x0, x1),
                "y0": min(y0, y1),
                "y1": max(y0, y1),
                "cx": cx,
                "cy": cy,
                "width_mm": w_mm,
                "length_mm": l_mm,
                "height_mm": h_mm,
            }
        )
    return items


def design_u_slot_snap_fit(
    process: str,
    wall_thickness_mm: float,
    available_wall_height_mm: float,
    undercut_mm: float = 0.45,
    width_mm: float = 6.0,
    count: int = 2,
    entry_angle_deg: float = 30.0,
) -> dict[str, Any]:
    """Design a U-slot side-wall cantilever snap-fit using BASF strain-deflection mechanics."""
    proc_key = _resolve_struct_process(process)
    mat = STRUCTURAL_MATERIALS[proc_key]
    t = max(0.4, float(wall_thickness_mm))
    avail_h = max(0.5, float(available_wall_height_mm))
    y = max(0.05, float(undercut_mm))
    b = max(1.5, float(width_mm))
    n_cnt = max(1, int(count))
    alpha_rad = math.radians(max(10.0, min(65.0, float(entry_angle_deg))))
    ret_rad = math.radians(50.0)  # Serviceable semi-permanent return chamfer angle

    q_factor = 1.15  # BASF root deflection & strain magnification factor for rectangular wall U-slot
    min_sf = 1.25
    eps_allow = float(mat["eps_yield_bulk"]) * float(mat["k_aniso"])
    e_eff = float(mat["e_mpa"]) * (0.88 if proc_key == "fdm" else 1.0)
    mu = float(mat["friction_mu"])

    # Minimum cantilever length required to achieve safety_factor >= 1.25:
    # eps_max = 1.5 * t * y * Q / L^2 <= eps_allow / 1.25
    eps_design_limit = eps_allow / min_sf
    l_min = math.sqrt(1.5 * t * y * q_factor / max(1.0e-9, eps_design_limit))

    # Pick design cantilever length within available wall height (with practical margin when extra height exists)
    if avail_h >= l_min:
        l_slot = min(avail_h, max(l_min * 1.04, min(l_min * 1.18, avail_h)))
    else:
        l_slot = avail_h

    eps_max = 1.5 * t * y * q_factor / max(1.0e-6, l_slot * l_slot)
    sf = eps_allow / max(1.0e-9, eps_max)

    # Lateral beam force per hook: P_lat = 3 * E * I * y / (Q * L^3), I = b * t^3 / 12
    p_lat = (e_eff * b * (t ** 3) * y) / (4.0 * q_factor * max(1.0e-6, l_slot ** 3))
    tan_entry = math.tan(alpha_rad)
    tan_ret = math.tan(ret_rad)
    entry_mult = (mu + tan_entry) / max(0.15, 1.0 - mu * tan_entry)
    ret_mult = (mu + tan_ret) / max(0.15, 1.0 - mu * tan_ret)
    f_assy = n_cnt * p_lat * entry_mult
    f_ret = n_cnt * p_lat * ret_mult

    if proc_key == "cnc":
        feasible = False
        fastener_mode = "screw_only"
        reason = (
            f"CNC Al6061 屈服应变仅 {eps_allow * 100.0:.2f}%（需最小悬臂长 L_min={l_min:.2f} mm），"
            f"且三轴铣削无法低成本加工 1.0mm U 型窄缝与内部 0.45mm 弹性卡扣倒扣、易咬死塑性变形，自动切换纯机丝螺钉锁合"
        )
    elif l_min > avail_h + 1.0e-9 or sf < min_sf - 1.0e-6:
        feasible = False
        fastener_mode = "screw_only"
        reason = (
            f"壁高不足以容纳安全悬臂梁：所需最小卡扣长 L_min={l_min:.2f} mm > 可用壁高 {avail_h:.2f} mm "
            f"（当前最大弯曲应变 {eps_max * 100.0:.2f}%，安全系数 {sf:.2f} < {min_sf:.2f}），自动回退纯螺钉紧固"
        )
    else:
        feasible = True
        fastener_mode = "u_slot_snap_plus_screw"
        reason = (
            f"{mat['material']} U 槽悬臂卡扣可行：悬臂长 L={l_slot:.2f} mm >= L_min={l_min:.2f} mm，"
            f"安全系数 {sf:.2f} >= {min_sf:.2f}，装配推力 {f_assy:.1f} N / 保持力 {f_ret:.1f} N"
        )

    return {
        "schema": "shell2eprj.snap_fit.v1",
        "feasible": feasible,
        "fastener_mode": fastener_mode,
        "process": proc_key,
        "material": mat["material"],
        "k_aniso": float(mat["k_aniso"]),
        "slot_length_mm": round(l_slot, 3),
        "min_slot_length_mm": round(l_min, 3),
        "slot_width_mm": 1.0,
        "beam_width_mm": round(b, 3),
        "wall_thickness_mm": round(t, 3),
        "available_wall_height_mm": round(avail_h, 3),
        "undercut_mm": round(y, 3),
        "count": n_cnt,
        "entry_angle_deg": round(float(entry_angle_deg), 2),
        "max_strain_pct": round(eps_max * 100.0, 4),
        "allow_strain_pct": round(eps_allow * 100.0, 4),
        "safety_factor": round(sf, 3),
        "assembly_force_n": round(f_assy, 3),
        "retention_force_n": round(f_ret, 3),
        "reason": reason,
    }


def _roark_rect_plate_coeffs(aspect_a_over_b: float) -> tuple[float, float]:
    """Interpolate Roark Table 11.4 coefficients (alpha_deflection, beta1_stress) for a/b >= 1.0."""
    r = max(1.0, float(aspect_a_over_b))
    table = (
        (1.0, 0.1267, 0.435),
        (1.2, 0.1478, 0.576),
        (1.4, 0.1621, 0.687),
        (1.6, 0.1715, 0.775),
        (1.8, 0.1770, 0.840),
        (2.0, 0.1805, 0.888),
        (3.0, 0.1846, 0.975),
        (5.0, 0.1851, 1.000),
    )
    if r >= table[-1][0]:
        return table[-1][1], table[-1][2]
    for i in range(len(table) - 1):
        r0, a0, b0 = table[i]
        r1, a1, b1 = table[i + 1]
        if r0 <= r <= r1:
            u = (r - r0) / (r1 - r0)
            return a0 + u * (a1 - a0), b0 + u * (b1 - b0)
    return table[0][1], table[0][2]


def _subtract_1d_intervals(
    lo: float, hi: float, blocked: list[tuple[float, float]], min_seg_len: float = 6.0
) -> list[tuple[float, float]]:
    """Return clear 1D intervals inside [lo, hi] after subtracting blocked intervals."""
    if hi - lo < min_seg_len:
        return []
    if not blocked:
        return [(lo, hi)]
    segs = sorted((max(lo, b0), min(hi, b1)) for b0, b1 in blocked if b1 > lo and b0 < hi)
    merged: list[tuple[float, float]] = []
    for b0, b1 in segs:
        if not merged or b0 > merged[-1][1] + 1.0e-6:
            merged.append((b0, b1))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b1))
    clear: list[tuple[float, float]] = []
    cur = lo
    for b0, b1 in merged:
        if b0 - cur >= min_seg_len:
            clear.append((cur, b0))
        cur = max(cur, b1)
    if hi - cur >= min_seg_len:
        clear.append((cur, hi))
    return clear


def analyze_lid_stiffness(
    span_x_mm: float,
    span_y_mm: float,
    lid_thickness_mm: float,
    *,
    process: str = "fdm",
    top_clearance_mm: float = 1.2,
    load_n: float = 30.0,
    components: Any = None,
) -> dict[str, Any]:
    """Analyze lid central concentrated-load deflection & stress (Roark) and plan obstacle-avoiding T-ribs."""
    proc_key = _resolve_struct_process(process)
    mat = STRUCTURAL_MATERIALS[proc_key]
    sx = max(6.0, float(span_x_mm))
    sy = max(6.0, float(span_y_mm))
    t = max(0.4, float(lid_thickness_mm))
    c_top = max(0.2, float(top_clearance_mm))
    p_load = max(0.0, float(load_n))

    a_long = max(sx, sy)
    b_short = min(sx, sy)
    e_mpa = float(mat["e_mpa"]) * (0.88 if proc_key == "fdm" else 1.0)
    nu = float(mat["poisson"])
    eps_allow = float(mat["eps_yield_bulk"]) * float(mat["k_aniso"])
    sigma_yield = e_mpa * eps_allow

    alpha_d, beta1_s = _roark_rect_plate_coeffs(a_long / b_short)
    # Roark central concentrated load maximum deflection: delta_max = alpha * P * b^2 / (E * t^3)
    delta_unribbed = alpha_d * p_load * (b_short ** 2) / max(1.0e-6, e_mpa * (t ** 3))

    # Roark Table 11.4 Case 1b central contact patch radius r0 = 3.0mm (thumb/probe pad)
    r0 = max(2.5, 0.5 * t)
    r_eff = math.sqrt(1.6 * r0 * r0 + t * t) - 0.675 * t if r0 < 0.5 * t else r0
    log_term = max(0.15, math.log(max(1.15, (2.0 * b_short) / (math.pi * r_eff))))
    sigma_unribbed = (3.0 * p_load / (2.0 * math.pi * t * t)) * ((1.0 + nu) * log_term + beta1_s)
    sf_unribbed = sigma_yield / max(1.0e-6, sigma_unribbed) if p_load > 0.0 else 999.0

    allow_defl = min(0.8, 0.5 * c_top)
    needs_ribs = bool(delta_unribbed > allow_defl or sf_unribbed < 2.0)

    rib_w = 1.6
    rib_h = 1.8
    ribs: list[dict[str, Any]] = []
    it_over_i0 = 1.0
    delta_ribbed = delta_unribbed
    sigma_ribbed = sigma_unribbed
    sf_final = sf_unribbed

    if needs_ribs:
        comp_boxes = _extract_comp_boxes(components)
        # Align lid coordinate origin to component field if shifted away from [0, sx] x [0, sy]
        if comp_boxes and (
            min(c["x0"] for c in comp_boxes) < -1.0
            or max(c["x1"] for c in comp_boxes) > sx + 1.0
            or min(c["y0"] for c in comp_boxes) < -1.0
            or max(c["y1"] for c in comp_boxes) > sy + 1.0
        ):
            cx_mid = 0.5 * (min(c["x0"] for c in comp_boxes) + max(c["x1"] for c in comp_boxes))
            cy_mid = 0.5 * (min(c["y0"] for c in comp_boxes) + max(c["y1"] for c in comp_boxes))
            ox0, oy0 = cx_mid - 0.5 * sx, cy_mid - 0.5 * sy
        else:
            ox0, oy0 = 0.0, 0.0

        # Identify tall components that could interfere with a downward 1.8mm ceiling rib
        if comp_boxes:
            h_max_comp = max(c["height_mm"] for c in comp_boxes)
            rib_floor_z = h_max_comp + c_top - rib_h - 0.35
            tall_obs = [c for c in comp_boxes if c["height_mm"] > rib_floor_z]
        else:
            tall_obs = []

        # Determine how many transverse ribs are needed to meet target stiffness ratio (pitch >= 9.0mm)
        target_ratio = max(delta_unribbed / max(0.05, allow_defl), 2.05 / max(0.1, sf_unribbed), 1.35)
        max_n_ribs = max(2, min(8, int(a_long // 9.0)))
        chosen_n = 2
        for n_try in range(2, max_n_ribs + 1):
            pitch_try = a_long / float(n_try + 1)
            af = pitch_try * t
            aw = rib_w * rib_h
            z_na = (af * (0.5 * t) + aw * (t + 0.5 * rib_h)) / (af + aw)
            i0_u = pitch_try * (t ** 3) / 12.0
            it_u = (i0_u + af * ((z_na - 0.5 * t) ** 2)) + (
                (rib_w * (rib_h ** 3) / 12.0) + aw * ((t + 0.5 * rib_h - z_na) ** 2)
            )
            chosen_n = n_try
            if it_u / i0_u >= target_ratio:
                break

        # Place ribs spanning across the short axis (transverse to long span), nudging or segmenting around tall_obs
        rib_along_y = sx >= sy  # True -> long axis is X, ribs run along Y (short span = sy)
        obs_pad = 0.8 + 0.5 * rib_w
        end_margin = 1.5
        eff_rib_span_sum = 0.0
        rib_idx = 0

        for k in range(1, chosen_n + 1):
            base_pos = (ox0 if rib_along_y else oy0) + a_long * (k / float(chosen_n + 1))
            # Try small nudges (-3.0..+3.0mm) first to find a 100% obstacle-free full-span track
            best_pos = base_pos
            best_segs: list[tuple[float, float]] = []
            best_cov = -1.0
            for nudge in (0.0, -2.2, 2.2, -4.0, 4.0):
                cand_pos = base_pos + nudge
                if rib_along_y:
                    if not (ox0 + 3.0 <= cand_pos <= ox0 + sx - 3.0):
                        continue
                    blocked = [
                        (c["y0"] - obs_pad, c["y1"] + obs_pad)
                        for c in tall_obs
                        if (c["x0"] - obs_pad) <= cand_pos <= (c["x1"] + obs_pad)
                    ]
                    segs = _subtract_1d_intervals(oy0 + end_margin, oy0 + sy - end_margin, blocked, min_seg_len=6.0)
                else:
                    if not (oy0 + 3.0 <= cand_pos <= oy0 + sy - 3.0):
                        continue
                    blocked = [
                        (c["x0"] - obs_pad, c["x1"] + obs_pad)
                        for c in tall_obs
                        if (c["y0"] - obs_pad) <= cand_pos <= (c["y1"] + obs_pad)
                    ]
                    segs = _subtract_1d_intervals(ox0 + end_margin, ox0 + sx - end_margin, blocked, min_seg_len=6.0)
                cov = sum(s1 - s0 for s0, s1 in segs)
                if cov > best_cov:
                    best_cov = cov
                    best_pos = cand_pos
                    best_segs = segs
                if not blocked and cov > 0:
                    break

            for s0, s1 in best_segs:
                rib_idx += 1
                seg_len = s1 - s0
                eff_rib_span_sum += seg_len / max(1.0, b_short - 2.0 * end_margin)
                if rib_along_y:
                    rx0, rx1 = best_pos - 0.5 * rib_w, best_pos + 0.5 * rib_w
                    ry0, ry1 = s0, s1
                    axis_tag = "y"
                else:
                    rx0, rx1 = s0, s1
                    ry0, ry1 = best_pos - 0.5 * rib_w, best_pos + 0.5 * rib_w
                    axis_tag = "x"
                ribs.append(
                    {
                        "id": f"RIB_{rib_idx}",
                        "axis": axis_tag,
                        "x0": round(rx0, 3),
                        "y0": round(ry0, 3),
                        "x1": round(rx1, 3),
                        "y1": round(ry1, 3),
                        "width_mm": rib_w,
                        "height_mm": rib_h,
                        "length_mm": round(seg_len, 3),
                    }
                )

        # Compute exact T-section equivalent moment of inertia I_T / I_0 across the plate width a_long
        n_eff = max(0.0, min(float(chosen_n + 1), eff_rib_span_sum))
        if n_eff > 0.05:
            i0_total = a_long * (t ** 3) / 12.0
            af_tot = a_long * t
            aw_tot = n_eff * rib_w * rib_h
            z_f = 0.5 * t
            z_w = t + 0.5 * rib_h
            z_na = (af_tot * z_f + aw_tot * z_w) / (af_tot + aw_tot)
            it_total = (i0_total + af_tot * ((z_na - z_f) ** 2)) + (
                n_eff * (rib_w * (rib_h ** 3) / 12.0) + aw_tot * ((z_w - z_na) ** 2)
            )
            it_over_i0 = max(1.0, it_total / i0_total)
            delta_ribbed = delta_unribbed / it_over_i0
            # Skin bending stress scales with (z_NA / (t/2)) * (I_0 / I_T); global rib-tip stress carries global moment
            skin_stress = sigma_unribbed * (z_na / max(1.0e-6, 0.5 * t)) / it_over_i0
            sigma_global_0 = (3.0 * p_load / (2.0 * math.pi * t * t)) * beta1_s
            rib_tip_stress = sigma_global_0 * ((t + rib_h - z_na) / max(1.0e-6, 0.5 * t)) / it_over_i0
            sigma_ribbed = max(skin_stress, rib_tip_stress)
            sf_final = sigma_yield / max(1.0e-6, sigma_ribbed) if p_load > 0.0 else 999.0

    return {
        "schema": "shell2eprj.lid_stiffness.v1",
        "process": proc_key,
        "material": mat["material"],
        "span_x_mm": round(sx, 3),
        "span_y_mm": round(sy, 3),
        "lid_thickness_mm": round(t, 3),
        "top_clearance_mm": round(c_top, 3),
        "load_n": round(p_load, 3),
        "roark_alpha": round(alpha_d, 5),
        "deflection_mm": round(delta_unribbed, 4),
        "unribbed_deflection_mm": round(delta_unribbed, 4),
        "allow_deflection_mm": round(allow_defl, 4),
        "max_stress_mpa": round(sigma_unribbed, 3),
        "yield_strength_mpa": round(sigma_yield, 3),
        "unribbed_safety_factor": round(sf_unribbed, 3),
        "needs_ribs": needs_ribs,
        "recommended_ribs_mm": ribs,
        "inertia_ratio_it_i0": round(it_over_i0, 4),
        "deflection_with_ribs_mm": round(delta_ribbed, 4),
        "stress_with_ribs_mpa": round(sigma_ribbed, 3),
        "safety_factor": round(sf_final, 3),
        "stiff_enough": bool(delta_ribbed <= allow_defl + 1.0e-6 and sf_final >= 2.0 - 1.0e-6),
    }


def _parse_board_bbox_mm(board_bbox_mm: Any, comp_boxes: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    if isinstance(board_bbox_mm, Mapping):
        if "min_x" in board_bbox_mm and "max_x" in board_bbox_mm:
            return (
                float(board_bbox_mm["min_x"]),
                float(board_bbox_mm["min_y"]),
                float(board_bbox_mm["max_x"]),
                float(board_bbox_mm["max_y"]),
            )
        if "x0" in board_bbox_mm and "x1" in board_bbox_mm:
            return (
                float(board_bbox_mm["x0"]),
                float(board_bbox_mm["y0"]),
                float(board_bbox_mm["x1"]),
                float(board_bbox_mm["y1"]),
            )
        if "min" in board_bbox_mm and "max" in board_bbox_mm:
            mn, mx = board_bbox_mm["min"], board_bbox_mm["max"]
            return (float(mn[0]), float(mn[1]), float(mx[0]), float(mx[1]))
    if isinstance(board_bbox_mm, (tuple, list)):
        if len(board_bbox_mm) >= 4:
            return (
                float(board_bbox_mm[0]),
                float(board_bbox_mm[1]),
                float(board_bbox_mm[2]),
                float(board_bbox_mm[3]),
            )
        if len(board_bbox_mm) == 2:
            return (0.0, 0.0, float(board_bbox_mm[0]), float(board_bbox_mm[1]))
    if comp_boxes:
        return (
            min(c["x0"] for c in comp_boxes) - 2.0,
            min(c["y0"] for c in comp_boxes) - 2.0,
            max(c["x1"] for c in comp_boxes) + 2.0,
            max(c["y1"] for c in comp_boxes) + 2.0,
        )
    return (0.0, 0.0, 50.0, 40.0)


def _decompose_complement_rectangles(
    board_box: tuple[float, float, float, float],
    tall_zones: list[dict[str, Any]],
    max_height_mm: float,
    min_dim_mm: float = 1.5,
) -> list[dict[str, Any]]:
    """Exact 2D coordinate-compressed Boolean difference (board_box \\ union(tall_zones)) coalesced into DRC rectangles."""
    bx0, by0, bx1, by1 = board_box
    xs = sorted({round(v, 4) for v in ([bx0, bx1] + [z["x0"] for z in tall_zones] + [z["x1"] for z in tall_zones]) if bx0 <= v <= bx1})
    ys = sorted({round(v, 4) for v in ([by0, by1] + [z["y0"] for z in tall_zones] + [z["y1"] for z in tall_zones]) if by0 <= v <= by1})
    if len(xs) < 2 or len(ys) < 2:
        return []

    # Build horizontal strips per Y-band
    row_strips: list[tuple[float, float, list[tuple[float, float]]]] = []
    for j in range(len(ys) - 1):
        y0, y1 = ys[j], ys[j + 1]
        if y1 - y0 < 1.0e-5:
            continue
        ym = 0.5 * (y0 + y1)
        strips: list[tuple[float, float]] = []
        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            if x1 - x0 < 1.0e-5:
                continue
            xm = 0.5 * (x0 + x1)
            covered = any(
                (z["x0"] - 1.0e-6 <= xm <= z["x1"] + 1.0e-6) and (z["y0"] - 1.0e-6 <= ym <= z["y1"] + 1.0e-6)
                for z in tall_zones
            )
            if not covered:
                if strips and abs(strips[-1][1] - x0) < 1.0e-5:
                    strips[-1] = (strips[-1][0], x1)
                else:
                    strips.append((x0, x1))
        row_strips.append((y0, y1, strips))

    # Vertically coalesce identical X-span strips across adjacent Y-bands
    active: dict[tuple[float, float], tuple[float, float]] = {}
    finished: list[tuple[float, float, float, float]] = []
    for y0, y1, strips in row_strips:
        cur_keys = set(strips)
        for span_key in list(active.keys()):
            ay0, ay1 = active[span_key]
            if span_key in cur_keys and abs(ay1 - y0) < 1.0e-5:
                active[span_key] = (ay0, y1)
                cur_keys.remove(span_key)
            else:
                finished.append((span_key[0], ay0, span_key[1], ay1))
                del active[span_key]
        for span_key in cur_keys:
            active[span_key] = (y0, y1)
    for (sx0, sx1), (ay0, ay1) in active.items():
        finished.append((sx0, ay0, sx1, ay1))

    finished.sort(key=lambda r: (r[1], r[0]))
    drc_rects: list[dict[str, Any]] = []
    for rx0, ry0, rx1, ry1 in finished:
        rw = rx1 - rx0
        rh = ry1 - ry0
        if rw < min_dim_mm or rh < min_dim_mm:
            continue
        idx = len(drc_rects) + 1
        drc_rects.append(
            {
                "name": f"LOW_ROOF_DRC_{idx}",
                "x0": round(rx0, 3),
                "y0": round(ry0, 3),
                "x1": round(rx1, 3),
                "y1": round(ry1, 3),
                "x_mm": round(rx0, 3),
                "y_mm": round(ry0, 3),
                "w_mm": round(rw, 3),
                "h_mm": round(rh, 3),
                "area_mm2": round(rw * rh, 3),
                "max_height_mm": round(max_height_mm, 3),
            }
        )
    return drc_rects


def plan_stepped_roof_zones(
    components: Any,
    board_bbox_mm: Any,
    *,
    height_delta_threshold_mm: float = 3.0,
    max_tall_area_ratio: float = 0.45,
    clearance_mm: float = 1.2,
    wall_thickness_mm: float = 2.0,
) -> dict[str, Any]:
    """Identify localized tall component clusters for a stepped slimming roof and emit low-ceiling DRC zones."""
    comp_boxes = _extract_comp_boxes(components)
    bx0, by0, bx1, by1 = _parse_board_bbox_mm(board_bbox_mm, comp_boxes)
    if bx1 < bx0:
        bx0, bx1 = bx1, bx0
    if by1 < by0:
        by0, by1 = by1, by0
    board_area = max(1.0, (bx1 - bx0) * (by1 - by0))
    clr = max(0.2, float(clearance_mm))
    t_wall = max(0.5, float(wall_thickness_mm))

    if not comp_boxes:
        ceil = round(clr, 3)
        return {
            "schema": "shell2eprj.stepped_roof.v1",
            "stepped_feasible": False,
            "h_base_80pct_mm": 0.0,
            "h_max_mm": 0.0,
            "height_delta_mm": 0.0,
            "board_area_mm2": round(board_area, 3),
            "tall_area_mm2": 0.0,
            "tall_area_ratio": 0.0,
            "base_ceiling_mm": ceil,
            "dome_ceiling_mm": ceil,
            "estimated_volume_saved_pct": 0.0,
            "tall_zones_mm": [],
            "low_ceiling_drc_zones_mm": [],
        }

    heights = sorted(c["height_mm"] for c in comp_boxes)
    n_c = len(heights)
    idx_80 = min(n_c - 1, max(0, int(math.ceil(0.80 * n_c)) - 1))
    h_base = heights[idx_80]
    h_max = heights[-1]
    h_delta = h_max - h_base

    dome_ceiling = h_max + clr
    tall_comps = [c for c in comp_boxes if c["height_mm"] > h_base + 1.0e-6]

    # Expand each tall component footprint by clearance + half step-wall transition, clamped to board bbox
    pad_xy = clr + 0.5 * t_wall
    clusters: list[dict[str, Any]] = []
    for tc in tall_comps:
        clusters.append(
            {
                "x0": max(bx0, min(bx1, tc["x0"] - pad_xy)),
                "y0": max(by0, min(by1, tc["y0"] - pad_xy)),
                "x1": max(bx0, min(bx1, tc["x1"] + pad_xy)),
                "y1": max(by0, min(by1, tc["y1"] + pad_xy)),
                "max_z_mm": tc["height_mm"],
                "designators": [tc["designator"]],
            }
        )

    # Agglomerative AABB clustering for overlapping or closely adjacent tall components
    merge_gap = max(2.5, 1.5 * t_wall)
    merged = True
    while merged and len(clusters) > 1:
        merged = False
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                a, b = clusters[i], clusters[j]
                if (
                    a["x0"] <= b["x1"] + merge_gap
                    and a["x1"] >= b["x0"] - merge_gap
                    and a["y0"] <= b["y1"] + merge_gap
                    and a["y1"] >= b["y0"] - merge_gap
                ):
                    nx0, ny0 = min(a["x0"], b["x0"]), min(a["y0"], b["y0"])
                    nx1, ny1 = max(a["x1"], b["x1"]), max(a["y1"], b["y1"])
                    area_union_est = (nx1 - nx0) * (ny1 - ny0)
                    area_sum = (a["x1"] - a["x0"]) * (a["y1"] - a["y0"]) + (b["x1"] - b["x0"]) * (b["y1"] - b["y0"])
                    # Merge if boxes genuinely overlap or their merged bounding box doesn't bloat wildly
                    overlaps = (a["x0"] <= b["x1"] and a["x1"] >= b["x0"] and a["y0"] <= b["y1"] and a["y1"] >= b["y0"])
                    if overlaps or area_union_est <= 1.45 * area_sum:
                        clusters[i] = {
                            "x0": nx0,
                            "y0": ny0,
                            "x1": nx1,
                            "y1": ny1,
                            "max_z_mm": max(a["max_z_mm"], b["max_z_mm"]),
                            "designators": sorted(set(a["designators"] + b["designators"])),
                        }
                        clusters.pop(j)
                        merged = True
                        break
            if merged:
                break

    clusters.sort(key=lambda z: (-z["max_z_mm"], z["x0"], z["y0"]))
    formatted_zones: list[dict[str, Any]] = []
    for z in clusters:
        zw = max(0.0, z["x1"] - z["x0"])
        zl = max(0.0, z["y1"] - z["y0"])
        formatted_zones.append(
            {
                "x0": round(z["x0"], 3),
                "y0": round(z["y0"], 3),
                "x1": round(z["x1"], 3),
                "y1": round(z["y1"], 3),
                "width_mm": round(zw, 3),
                "length_mm": round(zl, 3),
                "area_mm2": round(zw * zl, 3),
                "max_z_mm": round(z["max_z_mm"], 3),
                "zone_ceiling_mm": round(z["max_z_mm"] + clr, 3),
                "designators": z["designators"],
            }
        )

    # Exact low-area & tall-area computation via complement decomposition
    low_rects_candidate = _decompose_complement_rectangles((bx0, by0, bx1, by1), formatted_zones, max_height_mm=h_base)
    exact_low_area = sum((r["x1"] - r["x0"]) * (r["y1"] - r["y0"]) for r in low_rects_candidate)
    # Account for any narrow <1.5mm slivers excluded from DRC rectangles so tall_area never under-counts
    raw_zone_area = min(board_area, sum(z["area_mm2"] for z in formatted_zones))
    tall_area = min(board_area, raw_zone_area if not low_rects_candidate else max(0.0, board_area - exact_low_area))
    tall_ratio = tall_area / board_area

    feasible = bool(
        formatted_zones
        and h_delta >= float(height_delta_threshold_mm) - 1.0e-6
        and 0.0 < tall_ratio < float(max_tall_area_ratio)
    )

    if feasible:
        base_ceiling = h_base + clr
        uni_top_h = dome_ceiling + t_wall
        low_top_h = base_ceiling + t_wall
        vol_uniform = board_area * uni_top_h
        # Each tall zone rises to its local max_z_mm + clearance + wall_thickness
        vol_tall = sum(z["area_mm2"] * (z["max_z_mm"] + clr + t_wall) for z in formatted_zones)
        vol_low = max(0.0, board_area - sum(z["area_mm2"] for z in formatted_zones)) * low_top_h
        vol_stepped = min(vol_uniform, vol_tall + vol_low)
        vol_saved_pct = max(0.0, 100.0 * (vol_uniform - vol_stepped) / max(1.0e-6, vol_uniform))
        tall_out = formatted_zones
        drc_out = low_rects_candidate
    else:
        base_ceiling = dome_ceiling
        vol_saved_pct = 0.0
        tall_out = []
        drc_out = []

    return {
        "schema": "shell2eprj.stepped_roof.v1",
        "stepped_feasible": feasible,
        "h_base_80pct_mm": round(h_base, 3),
        "h_max_mm": round(h_max, 3),
        "height_delta_mm": round(h_delta, 3),
        "board_area_mm2": round(board_area, 3),
        "tall_area_mm2": round(tall_area, 3),
        "tall_area_ratio": round(tall_ratio, 4),
        "base_ceiling_mm": round(base_ceiling, 3),
        "dome_ceiling_mm": round(dome_ceiling, 3),
        "estimated_volume_saved_pct": round(vol_saved_pct, 2),
        "tall_zones_mm": tall_out,
        "low_ceiling_drc_zones_mm": drc_out,
    }
