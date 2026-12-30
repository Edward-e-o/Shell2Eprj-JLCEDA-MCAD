"""Shell2Eprj v3.0 WP13 — 整机指标正向联合生成 `.eprj3` PCB 骨架 + 4 方案机电热外壳协同器。

诚实边界声明：
  本模块编译的是机、电、热、结构约束与可制造 PCB 布局骨架（板框、安装孔、PROHIBIT 禁布区、
  接插件靠边防碰撞坐标与开窗标注、发热器件推荐布局区、限高 DRC 规则），不做全自动铜线布线，
  也不生成原理图；产出的 `.eprj3` 骨架可通过 `lceda-pro format validate` 校验零新增错，
  可直接在嘉立创 EDA 专业版中打开继续手工或 AI 辅助布线，并同步串联 WP11 输出 4 方案外壳。
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import time
from pathlib import Path
from typing import Any

from .eprj3_io import EpcbDocument
from .pareto_coopt import solve_mechatronic_pareto

__all__ = [
    "SCREW_SPECS_MM",
    "solve_codesign_layout",
    "run_co_design",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PROJECT_DIR = REPO_ROOT / "tests" / "fixtures" / "sensor_board_base"
DEFAULT_EXE = Path("D:/lceda-pro/lceda-pro.exe")

SCREW_SPECS_MM: dict[str, dict[str, float]] = {
    "M2": {"hole_dia": 2.2, "boss_od": 4.8, "head_r": 2.0},
    "M2.5": {"hole_dia": 2.7, "boss_od": 5.6, "head_r": 2.4},
    "M3": {"hole_dia": 3.2, "boss_od": 6.5, "head_r": 2.9},
}

_EDGE_CANON = {
    "N": "N", "NORTH": "N", "TOP": "N", "BACK": "N", "+Y": "N",
    "S": "S", "SOUTH": "S", "BOTTOM": "S", "FRONT": "S", "-Y": "S",
    "E": "E", "EAST": "E", "RIGHT": "E", "+X": "E",
    "W": "W", "WEST": "W", "LEFT": "W", "-X": "W",
}
_EDGE_TO_SIDE = {"N": "back", "S": "front", "E": "right", "W": "left"}
_EDGE_TO_DOC = {"N": "top", "S": "bottom", "E": "right", "W": "left"}
_EDGE_TO_NORMAL = {"N": [0.0, 1.0], "S": [0.0, -1.0], "E": [1.0, 0.0], "W": [-1.0, 0.0]}
_ADJACENT_EDGES = {"N": ("E", "W", "S"), "S": ("E", "W", "N"), "E": ("N", "S", "W"), "W": ("N", "S", "E")}


def _normalize_spec(raw: dict[str, Any]) -> dict[str, Any]:
    env = raw.get("envelope_mm") or [80.0, 60.0, 22.0]
    if not isinstance(env, (list, tuple)) or len(env) < 3:
        raise ValueError("envelope_mm must be [L, W, H] in mm")
    proc_raw = str(raw.get("process") or "fdm").lower().strip()
    proc = "cnc" if "cnc" in proc_raw else ("sla" if "sla" in proc_raw else ("mjf" if "mjf" in proc_raw else "fdm"))
    mount = raw.get("mount") if isinstance(raw.get("mount"), dict) else {}
    screw = str(mount.get("screw") or "M3").upper().strip()
    if screw not in SCREW_SPECS_MM:
        screw = "M3"
    m_cnt = max(2, min(8, int(mount.get("count", 4))))
    return {
        "name": str(raw.get("name") or "codesign_board").strip() or "codesign_board",
        "envelope_mm": [float(env[0]), float(env[1]), float(env[2])],
        "wall_mm": max(1.2, float(raw.get("wall_mm", 2.0))),
        "process": proc,
        "pcb_layers": max(2, int(raw.get("pcb_layers", 4))),
        "pcb_thickness_mm": float(raw.get("pcb_thickness_mm", 1.6)),
        "t_amb": float(raw.get("t_amb", 25.0)),
        "mount": {"screw": screw, "count": m_cnt},
        "heat_sources": list(raw.get("heat_sources") or []),
        "tall_components": list(raw.get("tall_components") or []),
        "connectors": list(raw.get("connectors") or []),
        "enable_thermal_vias": bool(raw.get("enable_thermal_vias", True)),
    }


def _pack_connectors_on_edges(
    connectors: list[dict[str, Any]],
    board_l: float,
    board_w: float,
    corner_guard: float,
    gap_mm: float = 2.0,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, float]]:
    """Deterministically pack connectors along N/S/E/W edges; return (placed, overflow_errors, edge_margins)."""
    edge_spans = {
        "N": (corner_guard, board_l - corner_guard),
        "S": (corner_guard, board_l - corner_guard),
        "E": (corner_guard, board_w - corner_guard),
        "W": (corner_guard, board_w - corner_guard),
    }
    by_edge: dict[str, list[dict[str, Any]]] = {"N": [], "S": [], "E": [], "W": []}
    for idx, c in enumerate(connectors):
        edge = _EDGE_CANON.get(str(c.get("edge") or "W").upper().strip(), "W")
        sz = c.get("size") or [9.0, 7.5, 3.4]
        w_along = max(2.0, float(sz[0]))
        depth_in = max(2.0, float(sz[1]))
        h_z = max(1.8, float(sz[2]))
        by_edge[edge].append(
            {
                "id": str(c.get("id") or f"J{idx + 1}"),
                "type": str(c.get("type") or "CONN"),
                "edge": edge,
                "w_along": w_along,
                "depth_in": depth_in,
                "h_z": h_z,
                "z_min_mm": float(c.get("z_min_mm", 1.6)),
            }
        )

    placed: list[dict[str, Any]] = []
    overflow_errors: list[dict[str, Any]] = []
    edge_margins: dict[str, float] = {}

    for edge in ("N", "S", "E", "W"):
        lo, hi = edge_spans[edge]
        avail = max(0.0, hi - lo)
        items = by_edge[edge]
        if not items:
            edge_margins[edge] = round(avail, 2)
            continue
        needed = sum(it["w_along"] for it in items) + gap_mm * max(0, len(items) - 1)
        margin = avail - needed
        edge_margins[edge] = round(margin, 2)

        if margin < -1e-6:
            # Symmetrically center-pack along the edge: any connector intruding into lower/upper
            # corner mounting-boss keepout zones [0, lo) or (hi, edge_len] triggers E_EDGE_OVERFLOW.
            cursor = lo + 0.5 * margin
            for it in items:
                s_pos = cursor
                e_pos = cursor + it["w_along"]
                c_pos = 0.5 * (s_pos + e_pos)
                if s_pos < lo - 1e-6 or e_pos > hi + 1e-6:
                    overflow_errors.append(
                        {
                            "code": "E_EDGE_OVERFLOW",
                            "connector_id": it["id"],
                            "edge": edge,
                            "needed_mm": round(needed, 2),
                            "available_mm": round(avail, 2),
                            "shortfall_mm": round(needed - avail, 2),
                            "intrusion_mm": round(max(0.0, lo - s_pos, e_pos - hi), 2),
                        }
                    )
                placed.append(_make_placed_connector(it, edge, c_pos, board_l, board_w, overflowed=True))
                cursor = e_pos + gap_mm
        else:
            # Center the packed interval deterministically on the clear edge span
            cursor = lo + 0.5 * margin
            for it in items:
                c_pos = cursor + 0.5 * it["w_along"]
                placed.append(_make_placed_connector(it, edge, c_pos, board_l, board_w, overflowed=False))
                cursor += it["w_along"] + gap_mm

    return placed, overflow_errors, edge_margins


def _make_placed_connector(
    it: dict[str, Any], edge: str, c_pos: float, board_l: float, board_w: float, *, overflowed: bool
) -> dict[str, Any]:
    protrude = 0.6
    w_a = it["w_along"]
    d_in = it["depth_in"]
    if edge == "W":
        ax, ay = 0.0, c_pos
        cx, cy = 0.5 * d_in - protrude, c_pos
        bw, bl = d_in, w_a
    elif edge == "E":
        ax, ay = board_l, c_pos
        cx, cy = board_l - 0.5 * d_in + protrude, c_pos
        bw, bl = d_in, w_a
    elif edge == "S":
        ax, ay = c_pos, 0.0
        cx, cy = c_pos, 0.5 * d_in - protrude
        bw, bl = w_a, d_in
    else:  # N
        ax, ay = c_pos, board_w
        cx, cy = c_pos, board_w - 0.5 * d_in + protrude
        bw, bl = w_a, d_in

    cut_w = round(w_a + 0.6, 3)  # +0.3mm per side shell clearance
    cut_h = round(it["h_z"] + 0.6, 3)
    z0 = round(it["z_min_mm"], 3)
    return {
        "designator": it["id"],
        "type": it["type"],
        "edge": edge,
        "side": _EDGE_TO_SIDE[edge],
        "doc_edge": _EDGE_TO_DOC[edge],
        "outward_normal": _EDGE_TO_NORMAL[edge],
        "anchor_xy_mm": [round(ax, 3), round(ay, 3)],
        "center_xy_mm": [round(cx, 3), round(cy, 3)],
        "body_width_mm": round(bw, 3),
        "body_length_mm": round(bl, 3),
        "width_mm": cut_w,
        "height_mm": cut_h,
        "z_min_mm": z0,
        "z_max_mm": round(z0 + cut_h, 3),
        "corner_fillet_mm": 0.5,
        "span_start_mm": round(c_pos - 0.5 * w_a, 3),
        "span_end_mm": round(c_pos + 0.5 * w_a, 3),
        "overflowed": overflowed,
    }


def solve_codesign_layout(
    spec_raw: dict[str, Any],
    *,
    auto_relocate_overflow: bool = False,
) -> dict[str, Any]:
    """Deterministic 5-stage system-spec -> PCB skeleton layout & constraint solver."""
    spec = _normalize_spec(spec_raw)
    env_l, env_w, env_h = spec["envelope_mm"]
    wall = spec["wall_mm"]
    proc = spec["process"]
    pcb_t = spec["pcb_thickness_mm"]
    gap = 0.5
    snap_margin = 0.0 if proc == "cnc" else 0.8

    board_l = round(env_l - 2.0 * wall - 2.0 * gap - 2.0 * snap_margin, 3)
    board_w = round(env_w - 2.0 * wall - 2.0 * gap - 2.0 * snap_margin, 3)
    errors: list[dict[str, Any]] = []

    if board_l < 15.0 or board_w < 15.0:
        errors.append(
            {
                "code": "E_ENVELOPE_TOO_SMALL",
                "message": f"Computed PCB size {board_l}x{board_w}mm is below 15x15mm minimum",
            }
        )
        return {"ok": False, "spec": spec, "errors": errors}

    screw_key = spec["mount"]["screw"]
    s_info = SCREW_SPECS_MM[screw_key]
    inset = round(0.5 * s_info["boss_od"] + 1.0, 3)
    corner_guard = round(inset + 0.5 * s_info["boss_od"] + 1.5, 3)

    # 1. Board outline (CCW rectangle with deterministic corner metadata)
    outline_mm = [(0.0, 0.0), (board_l, 0.0), (board_l, board_w), (0.0, board_w)]
    corner_radius_mm = round(s_info["head_r"] + 1.0, 2)

    # 2. Mounting holes & PROHIBIT keepout polygons around each boss
    hole_coords = [
        (inset, inset),
        (board_l - inset, inset),
        (board_l - inset, board_w - inset),
        (inset, board_w - inset),
    ]
    if spec["mount"]["count"] == 2:
        hole_coords = [hole_coords[0], hole_coords[2]]
    elif spec["mount"]["count"] >= 6:
        hole_coords.extend([(0.5 * board_l, inset), (0.5 * board_l, board_w - inset)])

    mounting_holes: list[dict[str, Any]] = []
    keepout_zones: list[dict[str, Any]] = []
    ko_r = round(0.5 * s_info["hole_dia"] + 1.5, 3)
    for idx, (hx, hy) in enumerate(hole_coords[: spec["mount"]["count"]], start=1):
        mounting_holes.append(
            {
                "id": f"MH{idx}",
                "screw": screw_key,
                "x_mm": round(hx, 3),
                "y_mm": round(hy, 3),
                "diameter_mm": s_info["hole_dia"],
                "boss_od_mm": s_info["boss_od"],
            }
        )
        keepout_zones.append(
            {
                "name": f"BOSS_KO_{idx}",
                "kind": "mounting_boss",
                "poly_mm": [
                    (round(hx - ko_r, 3), round(hy - ko_r, 3)),
                    (round(hx + ko_r, 3), round(hy - ko_r, 3)),
                    (round(hx + ko_r, 3), round(hy + ko_r, 3)),
                    (round(hx - ko_r, 3), round(hy + ko_r, 3)),
                ],
            }
        )

    # 3. 1D Edge-packed connectors + optional deterministic overflow relocation (proving N -> 0!)
    placed_before, ov_before, margins_before = _pack_connectors_on_edges(
        spec["connectors"], board_l, board_w, corner_guard
    )
    overflow_before_count = len(ov_before)
    relocated_log: list[dict[str, Any]] = []

    if ov_before and auto_relocate_overflow:
        repaired_conns = [dict(c) for c in spec["connectors"]]
        # Iteratively relocate each overflowing connector onto the adjacent edge with maximum remaining margin
        for _pass in range(len(repaired_conns) + 1):
            _, cur_ov, cur_margins = _pack_connectors_on_edges(repaired_conns, board_l, board_w, corner_guard)
            if not cur_ov:
                break
            # Prefer relocating the widest overflowing connector onto the adjacent edge with maximum margin
            bad = max(
                cur_ov,
                key=lambda ev: (
                    float(
                        next(
                            (
                                (c.get("size") or [9.0])[0]
                                for c in repaired_conns
                                if str(c.get("id")) == ev["connector_id"]
                            ),
                            0.0,
                        )
                    ),
                    ev["connector_id"],
                ),
            )
            bad_id = bad["connector_id"]
            src_edge = bad["edge"]
            target_idx = next((i for i, c in enumerate(repaired_conns) if str(c.get("id")) == bad_id), None)
            if target_idx is None:
                break
            need_w = float((repaired_conns[target_idx].get("size") or [9.0])[0]) + 2.0
            best_edge = max(
                _ADJACENT_EDGES[src_edge],
                key=lambda e: (cur_margins.get(e, -999.0), e),
            )
            if cur_margins.get(best_edge, -1.0) >= need_w - 0.01:
                repaired_conns[target_idx]["edge"] = best_edge
                relocated_log.append({"connector_id": bad_id, "from_edge": src_edge, "to_edge": best_edge})
            else:
                break
        placed_conns, ov_after, edge_margins = _pack_connectors_on_edges(
            repaired_conns, board_l, board_w, corner_guard
        )
    else:
        placed_conns, ov_after, edge_margins = placed_before, ov_before, margins_before

    errors.extend(ov_after)

    # 4. Power-descending heat source placement away from connectors & bosses
    bot_clr = 3.0
    top_clr = 1.2
    h_allow_mm = round(env_h - 2.0 * wall - bot_clr - pcb_t - top_clr, 3)

    ranked_hs = sorted(
        enumerate(spec["heat_sources"], start=1),
        key=lambda pair: (-float(pair[1].get("w", 0.5)), str(pair[1].get("id", f"U{pair[0]}"))),
    )
    placed_hs: list[dict[str, Any]] = []
    inner_x0, inner_x1 = corner_guard + 2.0, max(corner_guard + 4.0, board_l - corner_guard - 2.0)
    inner_y0, inner_y1 = corner_guard + 2.0, max(corner_guard + 4.0, board_w - corner_guard - 2.0)

    for idx_ord, (_orig_i, hs) in enumerate(ranked_hs):
        hid = str(hs.get("id") or f"U{idx_ord + 1}")
        pw = max(0.05, float(hs.get("w", 1.0)))
        sz = hs.get("size") or [10.0, 10.0, 2.2]
        hw, hl, hh = max(2.0, float(sz[0])), max(2.0, float(sz[1])), max(0.8, float(sz[2]))
        tj_max = float(hs.get("tjmax", 105.0))
        min_sep = max(10.0, 5.0 * math.sqrt(pw))

        # Deterministic candidate grid biased toward center (optimal chimney exhaust / TIM pedestal projection)
        cx_mid, cy_mid = 0.5 * board_l, 0.5 * board_w
        candidates: list[tuple[float, float]] = [(cx_mid, cy_mid)]
        for ring in (1, 2, 3):
            step_x = ring * max(6.0, 0.14 * (inner_x1 - inner_x0))
            step_y = ring * max(6.0, 0.14 * (inner_y1 - inner_y0))
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                px = min(inner_x1 - 0.5 * hw, max(inner_x0 + 0.5 * hw, cx_mid + dx * step_x))
                py = min(inner_y1 - 0.5 * hl, max(inner_y0 + 0.5 * hl, cy_mid + dy * step_y))
                candidates.append((round(px, 3), round(py, 3)))

        def _cand_score(pt: tuple[float, float]) -> tuple[int, float]:
            px, py = pt
            # Penalize overlap with already placed heat sources or connectors
            sep_ok = 1
            for prev in placed_hs:
                req = max(min_sep, 0.5 * (hw + prev["width_mm"]) + 2.0)
                if math.hypot(px - prev["x_mm"], py - prev["y_mm"]) < req:
                    sep_ok = 0
                    break
            for pc in placed_conns:
                cxy = pc["center_xy_mm"]
                if (
                    abs(px - cxy[0]) < 0.5 * (hw + pc["body_width_mm"]) + 1.5
                    and abs(py - cxy[1]) < 0.5 * (hl + pc["body_length_mm"]) + 1.5
                ):
                    sep_ok = 0
                    break
            # Prefer close to center (vent/TIM target) and farthest from connectors
            dist_center = math.hypot(px - cx_mid, py - cy_mid)
            min_conn_d = min(
                (math.hypot(px - pc["center_xy_mm"][0], py - pc["center_xy_mm"][1]) for pc in placed_conns),
                default=20.0,
            )
            return (sep_ok, round(min_conn_d - 0.6 * dist_center, 3))

        best_xy = max(candidates, key=_cand_score)
        if hh > h_allow_mm:
            errors.append(
                {
                    "code": "E_HEIGHT_EXCEEDED",
                    "component_id": hid,
                    "height_mm": hh,
                    "h_allow_mm": h_allow_mm,
                }
            )
        placed_hs.append(
            {
                "designator": hid,
                "name": f"HEAT_SRC_{pw:.1f}W",
                "footprint": "QFN_POWER" if pw >= 1.5 else "SOIC-8",
                "x_mm": best_xy[0],
                "y_mm": best_xy[1],
                "width_mm": round(hw, 3),
                "length_mm": round(hl, 3),
                "height_mm": round(hh, 3),
                "power_w": round(pw, 3),
                "tjmax_c": tj_max,
            }
        )

    # 4b. Optional tall non-heat components clustered cleanly into a dedicated high-bay corner zone
    # (enables stepped-roof cavity shrink-wrap while preventing overlap with heat sources, bosses & connectors)
    placed_tall: list[dict[str, Any]] = []
    for t_idx, tc in enumerate(spec.get("tall_components") or [], start=1):
        tid = str(tc.get("id") or f"C_TALL{t_idx}")
        tsz = tc.get("size") or [8.0, 8.0, 9.5]
        tw, tl, th_z = max(2.0, float(tsz[0])), max(2.0, float(tsz[1])), max(2.0, float(tsz[2]))
        if th_z > h_allow_mm:
            errors.append({"code": "E_HEIGHT_EXCEEDED", "component_id": tid, "height_mm": th_z, "h_allow_mm": h_allow_mm})
        # Deterministic high-bay candidate search anchored near upper-right quadrant (away from central TIM/vent zone)
        best_t_xy = (round(inner_x1 - 0.5 * tw, 3), round(inner_y1 - 0.5 * tl, 3))
        t_cands: list[tuple[float, float]] = []
        for gx in (inner_x1 - 0.5 * tw, inner_x1 - 1.6 * tw, inner_x0 + 0.5 * tw, 0.72 * board_l):
            for gy in (inner_y1 - 0.5 * tl, inner_y0 + 0.5 * tl, 0.5 * board_w):
                px = min(inner_x1 - 0.5 * tw, max(inner_x0 + 0.5 * tw, gx))
                py = min(inner_y1 - 0.5 * tl, max(inner_y0 + 0.5 * tl, gy))
                t_cands.append((round(px, 3), round(py, 3)))

        def _tall_score(pt: tuple[float, float]) -> tuple[int, float]:
            px, py = pt
            ok_sep = 1
            for prev in placed_hs + placed_tall:
                if (
                    abs(px - prev["x_mm"]) < 0.5 * (tw + prev["width_mm"]) + 2.0
                    and abs(py - prev["y_mm"]) < 0.5 * (tl + prev["length_mm"]) + 2.0
                ):
                    ok_sep = 0
                    break
            for pc in placed_conns:
                cxy = pc["center_xy_mm"]
                if (
                    abs(px - cxy[0]) < 0.5 * (tw + pc["body_width_mm"]) + 1.5
                    and abs(py - cxy[1]) < 0.5 * (tl + pc["body_length_mm"]) + 1.5
                ):
                    ok_sep = 0
                    break
            # Prefer clustering near upper-right high-bay corner to minimize stepped roof footprint
            d_corner = math.hypot(px - (inner_x1 - 0.5 * tw), py - (inner_y1 - 0.5 * tl))
            return (ok_sep, -round(d_corner, 3))

        if t_cands:
            best_t_xy = max(t_cands, key=_tall_score)
        placed_tall.append(
            {
                "designator": tid,
                "name": str(tc.get("type") or "TALL_CAP"),
                "footprint": str(tc.get("type") or "TALL_RADIAL"),
                "x_mm": best_t_xy[0],
                "y_mm": best_t_xy[1],
                "width_mm": round(tw, 3),
                "length_mm": round(tl, 3),
                "height_mm": round(th_z, 3),
                "power_w": 0.0,
            }
        )

    # Plan ECAD thermal via arrays & dual-side copper heat-spreading pours under every power IC (>= 0.8 W)
    thermal_via_plans: list[dict[str, Any]] = []
    if spec.get("enable_thermal_vias", True):
        for hs in placed_hs:
            if float(hs["power_w"]) >= 0.8:
                pitch = 1.2
                uw = max(0.5, float(hs["width_mm"]) - 1.2)
                ul = max(0.5, float(hs["length_mm"]) - 1.2)
                nx_v = max(2, min(8, int(math.floor(uw / pitch)) + 1))
                ny_v = max(2, min(8, int(math.floor(ul / pitch)) + 1))
                thermal_via_plans.append(
                    {
                        "designator": hs["designator"],
                        "cx_mm": hs["x_mm"],
                        "cy_mm": hs["y_mm"],
                        "width_mm": round(float(hs["width_mm"]) + 2.0, 3),
                        "length_mm": round(float(hs["length_mm"]) + 2.0, 3),
                        "pad_width_mm": hs["width_mm"],
                        "pad_length_mm": hs["length_mm"],
                        "pitch_mm": pitch,
                        "drill_mm": 0.30,
                        "od_mm": 0.60,
                        "via_count": nx_v * ny_v,
                        "grid": [nx_v, ny_v],
                    }
                )

    # Check connector heights vs allowed height
    max_conn_h = max((c["height_mm"] - 0.6 for c in placed_conns), default=0.0)
    max_hs_h = max((h["height_mm"] for h in placed_hs), default=2.0)
    max_tall_h = max((t["height_mm"] for t in placed_tall), default=0.0)
    max_comp_h = max(max_conn_h, max_hs_h, max_tall_h, 2.0)
    height_margin_mm = round(h_allow_mm - max_comp_h, 2)
    if height_margin_mm < 0.0:
        errors.append(
            {
                "code": "E_HEIGHT_EXCEEDED",
                "max_component_mm": round(max_comp_h, 2),
                "h_allow_mm": h_allow_mm,
            }
        )

    # Build combined synthetic components list for pareto_coopt (heat sources + tall parts + connectors)
    all_comps: list[dict[str, Any]] = list(placed_hs) + list(placed_tall)
    for pc in placed_conns:
        all_comps.append(
            {
                "designator": pc["designator"],
                "name": pc["type"],
                "footprint": pc["type"],
                "x_mm": pc["center_xy_mm"][0],
                "y_mm": pc["center_xy_mm"][1],
                "width_mm": pc["body_width_mm"],
                "length_mm": pc["body_length_mm"],
                "height_mm": round(max(1.5, pc["height_mm"] - 0.6), 3),
                "power_w": 0.0,
            }
        )

    min_edge_margin = min(edge_margins.values()) if edge_margins else 0.0
    layout = {
        "ok": len(errors) == 0,
        "spec": spec,
        "board_size_mm": [board_l, board_w],
        "corner_radius_mm": corner_radius_mm,
        "h_allow_mm": h_allow_mm,
        "outline_points_mm": outline_mm,
        "mounting_holes_mm": mounting_holes,
        "keepout_zones_mm": keepout_zones,
        "connectors": placed_conns,
        "heat_sources": placed_hs,
        "tall_components": placed_tall,
        "thermal_via_plans": thermal_via_plans,
        "components": all_comps,
        "overflow_before": overflow_before_count,
        "overflow_after": len(ov_after),
        "relocated_connectors": relocated_log,
        "edge_margins_mm": edge_margins,
        "margins": {
            "edge_mm": round(min_edge_margin, 2),
            "height_mm": height_margin_mm,
        },
        "errors": errors,
    }
    digest = hashlib.sha256(
        json.dumps(
            {
                "board_size_mm": layout["board_size_mm"],
                "mounting_holes_mm": layout["mounting_holes_mm"],
                "connectors": layout["connectors"],
                "heat_sources": layout["heat_sources"],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:16]
    layout["layout_sha256"] = digest
    return layout


def _write_eprj3_skeleton(layout: dict[str, Any], out_root: Path) -> tuple[Path, Path]:
    """Clone clean repo .eprj3 template and write deterministic outline, holes, keepouts, height rule & TIM annotations."""
    name = layout["spec"]["name"]
    proj_dir = out_root / f"{name}_eprj3"
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    shutil.copytree(TEMPLATE_PROJECT_DIR, proj_dir)

    # Rename .eprj3 manifest to target project name
    old_eprj3 = next(proj_dir.glob("*.eprj3"))
    new_eprj3 = proj_dir / f"{name}.eprj3"
    if old_eprj3 != new_eprj3:
        old_eprj3.rename(new_eprj3)

    epcb2 = next(proj_dir.rglob("*.epcb2"))
    doc = EpcbDocument.load(epcb2)

    # Clear legacy template components (plus cascade-deleting their PAD_NET/FOOTPRINT_NET/ATTR records)
    # and stale shell/region annotations so lceda-pro format validate has 0 dangling references.
    start = doc.pcb_start_idx
    removed_comp_ids = {
        str(it[1].get("id"))
        for i, it in enumerate(doc.records)
        if i > start and it[0] == "rec" and it[1].get("type") == "COMPONENT" and it[1].get("id")
    }

    def _is_stale_template_rec(i: int, it: tuple) -> bool:
        if i <= start or it[0] != "rec":
            return False
        h, b = it[1], it[2]
        rtype = h.get("type")
        if rtype in ("COMPONENT", "SHELL", "BOSS", "SHELL_ENTITY", "REGION"):
            return True
        if rtype in ("PAD_NET", "FOOTPRINT_NET"):
            rid = str(h.get("id") or "")
            return any(cid in rid for cid in removed_comp_ids)
        if rtype == "ATTR" and isinstance(b, dict):
            return str(b.get("parentId") or "") in removed_comp_ids
        return False

    doc.records = [it for i, it in enumerate(doc.records) if not _is_stale_template_rec(i, it)]
    doc.clear_opening_annotations()
    doc.clear_v3_mechanical_zones()

    # 1. Board outline on Layer 11 (locked closed polyline, deterministic ID)
    doc.set_board_outline_mm(layout["outline_points_mm"], locked=True, ident="s2e_v3_outline")

    # 2. Mounting holes + PROHIBIT keepout zones around each boss
    for mh in layout["mounting_holes_mm"]:
        doc.add_mounting_hole_mm(
            mh["x_mm"],
            mh["y_mm"],
            mh["diameter_mm"],
            num=mh["id"],
        )
    for ko in layout["keepout_zones_mm"]:
        doc.add_component_keepout_zone_mm(ko["name"], ko["poly_mm"], layer_id=1)

    # 3. Overall height constraint region (deterministic region_id for byte reproducibility)
    bl, bw = layout["board_size_mm"]
    if layout["h_allow_mm"] > 1.0:
        doc.add_height_constraint_region_mm(
            "CODESIGN_MAX_HEIGHT",
            0.0,
            0.0,
            bl,
            bw,
            max_height_mm=layout["h_allow_mm"],
            region_id="s2e_v3_height_region",
        )

    # 4. Connector edge opening annotations on Document layer (12)
    for pc in layout["connectors"]:
        edge_coord = 0.0 if pc["doc_edge"] in ("left", "bottom") else (bl if pc["doc_edge"] == "right" else bw)
        doc.add_document_opening_annotation_mm(
            opening_id=pc["designator"],
            edge=pc["doc_edge"],
            span_start_mm=pc["span_start_mm"],
            span_end_mm=pc["span_end_mm"],
            edge_coord_mm=edge_coord,
            label_text=f"{pc['designator']}:{pc['type']} {pc['width_mm']:.1f}x{pc['height_mm']:.1f}mm",
        )

    # 5. Heat-source TIM / thermal zone annotations + WP16 native Thermal Via Arrays (VIA) & Copper Pours (POUR)
    for hs in layout["heat_sources"]:
        doc.add_thermal_tim_annotation_mm(
            designator=hs["designator"],
            cx_mm=hs["x_mm"],
            cy_mm=hs["y_mm"],
            width_mm=hs["width_mm"],
            length_mm=hs["length_mm"],
            tim_spec=f"P={hs['power_w']:.1f}W TIM 1.0mm",
        )
    for tv in layout.get("thermal_via_plans") or []:
        doc.add_thermal_via_array_mm(
            designator=tv["designator"],
            cx_mm=tv["cx_mm"],
            cy_mm=tv["cy_mm"],
            width_mm=tv["pad_width_mm"],
            length_mm=tv["pad_length_mm"],
            pitch_mm=tv["pitch_mm"],
            drill_mm=tv["drill_mm"],
            via_od_mm=tv["od_mm"],
            net_name="GND",
        )
        doc.add_thermal_copper_pour_mm(
            designator=tv["designator"],
            cx_mm=tv["cx_mm"],
            cy_mm=tv["cy_mm"],
            width_mm=tv["width_mm"],
            length_mm=tv["length_mm"],
            layer_ids=(1, 2),
            net_name="GND",
        )

    doc.save()
    return new_eprj3, epcb2


def run_co_design(
    input_json: str | Path | dict[str, Any],
    out_dir: str | Path,
    *,
    process: str | None = None,
    validate: bool = True,
    build_geometry: bool = False,
    auto_relocate_overflow: bool = False,
    run_fem: bool = True,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    """End-to-end forward co-design: system indicators -> valid .eprj3 PCB skeleton + 4-scheme Pareto shells."""
    t0 = time.perf_counter()
    if isinstance(input_json, dict):
        raw_spec = dict(input_json)
    else:
        s = str(input_json).strip()
        if s.startswith("{"):
            raw_spec = json.loads(s)
        else:
            p = Path(s)
            if not p.is_file():
                return {
                    "schema": "shell2eprj.codesign.v1",
                    "ok": False,
                    "errors": [{"code": "E_INPUT_NOT_FOUND", "message": f"Missing input JSON: {p}"}],
                }
            raw_spec = json.loads(p.read_text(encoding="utf-8-sig"))

    if process:
        raw_spec["process"] = process

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    layout = solve_codesign_layout(raw_spec, auto_relocate_overflow=auto_relocate_overflow)
    if not layout.get("board_size_mm"):
        return {
            "schema": "shell2eprj.codesign.v1",
            "ok": False,
            "errors": layout.get("errors") or [{"code": "E_LAYOUT_FAILED"}],
        }

    # Write valid .eprj3 skeleton
    eprj3_path, epcb2_path = _write_eprj3_skeleton(layout, out_root)

    # Optional lceda-pro format validate check on the authored .epcb2
    format_validated: bool | str = "skipped"
    format_validate_detail: dict[str, Any] | None = None
    format_errors: list[str] = []
    if validate:
        if Path(exe_path).is_file():
            try:
                from .cli_bridge import JlcedaCliBridge

                bridge = JlcedaCliBridge(Path(exe_path))
                fv = bridge.validate_epcb2(epcb2_path)
                format_validate_detail = fv
                fv_ok = bool(fv.get("ok_authored", False))
                format_validated = fv_ok
                if not fv_ok:
                    errs = fv.get("authored_errors") or []
                    format_errors.append(f"E_FORMAT_VALIDATE_FAILED:{len(errs)}")
            except Exception as exc:
                format_validated = False
                format_errors.append(f"E_FORMAT_VALIDATE_EXCEPTION:{type(exc).__name__}")
        else:
            format_validated = "skipped_no_lceda_cli"

    # Chain WP11 4-scheme Pareto co-optimizer on the synthesized skeleton!
    pareto_dir = out_root / "pareto"
    pareto_res = solve_mechatronic_pareto(
        components=layout["components"],
        outline_points_mm=layout["outline_points_mm"],
        mounting_holes_mm=layout["mounting_holes_mm"],
        side_ports_mm=layout["connectors"],
        board_name=layout["spec"]["name"],
        pcb_thickness_mm=layout["spec"]["pcb_thickness_mm"],
        pcb_layers=layout["spec"]["pcb_layers"],
        ambient_c=layout["spec"]["t_amb"],
        build_geometry=build_geometry,
        out_dir=pareto_dir,
    )

    # Optional WP15+WP16 closed-loop 3D FEM verification (comparing with vs without ECAD thermal vias!)
    fem_cosim: dict[str, Any] | None = None
    via_cooling_delta_c: float | None = None
    if run_fem:
        try:
            from .sim_fem import run_3d_fem_co_simulation, run_3d_fem_thermal

            fem_dir = out_root / "fem_3d"
            fem_proc = layout["spec"]["process"]
            bl, bw = layout["board_size_mm"]
            inner_h = max(8.0, float(layout["spec"]["envelope_mm"][2]) - 2.0 * float(layout["spec"]["wall_mm"]))
            via_patches = layout.get("thermal_via_plans") or []
            fem_cosim = run_3d_fem_co_simulation(
                board_name=layout["spec"]["name"],
                board_size_mm=(bl, bw),
                inner_height_mm=inner_h,
                wall_thickness_mm=layout["spec"]["wall_mm"],
                process=fem_proc,
                pcb_layers=layout["spec"]["pcb_layers"],
                ambient_c=layout["spec"]["t_amb"],
                heat_sources=layout["heat_sources"],
                thermal_via_patches=via_patches,
                side_ports_mm=layout["connectors"],
                vent_open_ratio=0.12 if fem_proc != "cnc" else 0.0,
                tim_pedestal_enabled=(fem_proc == "cnc"),
                rib_height_mm=1.6 if fem_proc != "cnc" else 0.0,
                out_dir=fem_dir,
            )
            if via_patches:
                base_no_vias = run_3d_fem_thermal(
                    board_size_mm=(bl, bw),
                    inner_height_mm=inner_h,
                    wall_thickness_mm=layout["spec"]["wall_mm"],
                    process=fem_proc,
                    pcb_layers=layout["spec"]["pcb_layers"],
                    ambient_c=layout["spec"]["t_amb"],
                    heat_sources=layout["heat_sources"],
                    thermal_via_patches=[],
                    vent_open_ratio=0.12 if fem_proc != "cnc" else 0.0,
                    tim_pedestal_enabled=(fem_proc == "cnc"),
                )
                via_cooling_delta_c = round(
                    float(base_no_vias["max_temp_c"]) - float(fem_cosim["thermal_3d_fem"]["max_temp_c"]),
                    2,
                )
                fem_cosim["via_ablation"] = {
                    "no_vias_max_temp_c": base_no_vias["max_temp_c"],
                    "with_vias_max_temp_c": fem_cosim["thermal_3d_fem"]["max_temp_c"],
                    "temp_drop_c": via_cooling_delta_c,
                    "total_thermal_vias": sum(int(v["via_count"]) for v in via_patches),
                }
        except Exception:
            fem_cosim = None

    # Compute thermal margin relative to tightest heat-source tjmax across feasible frontier schemes
    min_tjmax = min((float(h["tjmax_c"]) for h in layout["heat_sources"]), default=105.0)
    feasible_schemes = [s for s in pareto_res["schemes"] if s.get("feasible")]
    best_tj = min((float(s["max_tj_c"]) for s in (feasible_schemes or pareto_res["schemes"])), default=25.0)
    thermal_margin_c = round(min_tjmax - best_tj, 2)

    all_errors = list(layout["errors"]) + [{"code": e} for e in format_errors]
    ok_final = (len(all_errors) == 0) and (format_validated is not False) and (len(pareto_res["pareto_frontier_ids"]) >= 1)

    compact_shells = [
        {
            "id": s["id"],
            "proc": s["process"],
            "vol_cm3": s["outer_volume_cm3"],
            "tj_c": s["max_tj_c"],
            "tj_err_c": s["max_tj_error_band_c"],
            "feas": s["feasible"],
            "front": s["pareto_non_dominated"],
            "p5k": s["price_5000_cny"],
        }
        for s in pareto_res["schemes"]
    ]
    elapsed_s = round(time.perf_counter() - t0, 3)

    receipt: dict[str, Any] = {
        "schema": "shell2eprj.codesign.v1",
        "ok": ok_final,
        "name": layout["spec"]["name"],
        "elapsed_s": elapsed_s,
        "layout_sha256": layout["layout_sha256"],
        "eprj3": str(eprj3_path),
        "html_3d": pareto_res["paths"].get("html_3d"),
        "format_validated": format_validated,
        "overflow_before": layout["overflow_before"],
        "overflow_after": layout["overflow_after"],
        "relocated": layout["relocated_connectors"],
        "margins": {
            "thermal_c": thermal_margin_c,
            "edge_mm": layout["margins"]["edge_mm"],
            "height_mm": layout["margins"]["height_mm"],
        },
        "pareto_frontier": pareto_res["pareto_frontier_ids"],
        "infeasible": pareto_res.get("infeasible_ids", []),
        "thermal_vias": sum(int(v["via_count"]) for v in (layout.get("thermal_via_plans") or [])),
        "fem_3d": (
            {
                "max_c": fem_cosim["thermal_3d_fem"]["max_temp_c"],
                "e_res": fem_cosim["thermal_3d_fem"]["energy_balance_residual"],
                "vm_mpa": fem_cosim["structural_3d_fem"]["max_von_mises_mpa"],
                "defl_mm": fem_cosim["structural_3d_fem"]["max_deflection_mm"],
                "via_dt_c": via_cooling_delta_c,
            }
            if isinstance(fem_cosim, dict)
            else None
        ),
        "shells": compact_shells,
        "errors": [e.get("code") if isinstance(e, dict) else str(e) for e in all_errors[:6]],
    }
    raw_rec = json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw_rec) > 2000:
        receipt["eprj3"] = eprj3_path.name
        if receipt.get("html_3d"):
            receipt["html_3d"] = Path(str(receipt["html_3d"])).name
        raw_rec = json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    receipt["receipt_bytes"] = len(raw_rec)

    rec_path = out_root / "codesign_receipt.json"
    rec_path.write_text(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    full_path = out_root / "codesign_full.json"
    full_payload = {
        "schema": "shell2eprj.codesign_full.v1",
        "ok": ok_final,
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2_path),
        "format_validated": format_validated,
        "format_validate_detail": format_validate_detail,
        "layout": layout,
        "pareto": pareto_res,
        "fem_cosim": fem_cosim,
        "receipt": receipt,
        "receipt_path": str(rec_path),
        "honest_scope": (
            "本工具编译机、电、热、结构约束与可制造 PCB 骨架（板框、孔、禁布区、接口开窗、热源推荐区、限高规则），"
            "不做铜线自动布线，也不生成原理图；产出的 .eprj3 可直接在嘉立创 EDA 打开继续布线。"
        ),
    }
    full_path.write_text(json.dumps(full_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return full_payload
