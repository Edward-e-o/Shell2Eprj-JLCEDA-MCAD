"""Shell2Eprj v4.0 WP14 — Mixed-Variable NSGA-II Multi-Objective Co-Optimizer & Mold-Slider Port Optimizer.

Pure Python + NumPy (zero fragile third-party optimizer dependencies, 100% deterministic with fixed seed).
Searches an 8-variable coupled electro-mechanical-thermal design space:
  [process, wall_thickness_mm, rib_height_mm, vent_open_ratio,
   tim_thickness_mm, split_z_ratio, stepped_roof, port_consolidation]
using Deb's Constrained Non-Dominated Sorting Genetic Algorithm II (NSGA-II, 2002) over real
WP9 thermal network + WP10 structural mechanics + WP8/11 injection-mold slider cost evaluations.
"""

from __future__ import annotations

import copy
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from .dfam_quote import estimate_volume_production_curve
from .structural_mechanics import (
    analyze_lid_stiffness,
    design_u_slot_snap_fit,
    plan_stepped_roof_zones,
)
from .thermal_physics import solve_enclosure_thermal

__all__ = [
    "PROCESS_CHOICES",
    "optimize_port_layout_for_mold",
    "run_nsga2_coopt",
    "select_pareto_representatives",
]

PROCESS_CHOICES = ("fdm", "sla", "mjf", "cnc")
_XY_CLR_MAP = {"fdm": 0.55, "sla": 0.35, "mjf": 0.40, "cnc": 0.25}
_SIDE_NORMALS = {
    "left": (-1.0, 0.0),
    "right": (1.0, 0.0),
    "front": (0.0, -1.0),
    "back": (0.0, 1.0),
}
_SIDE_CANON = {
    "left": "left", "-x": "left", "w": "left", "west": "left",
    "right": "right", "+x": "right", "e": "right", "east": "right",
    "front": "front", "bottom": "front", "-y": "front", "s": "front", "south": "front",
    "back": "back", "top": "back", "+y": "back", "n": "back", "north": "back",
}


def _canon_side(op: dict[str, Any]) -> str:
    raw = str(op.get("side") or op.get("edge") or "").lower().strip()
    if raw in _SIDE_CANON:
        return _SIDE_CANON[raw]
    nrm = op.get("outward_normal")
    if isinstance(nrm, (list, tuple)) and len(nrm) >= 2:
        nx, ny = float(nrm[0]), float(nrm[1])
        if abs(nx) >= abs(ny):
            return "right" if nx >= 0 else "left"
        return "back" if ny >= 0 else "front"
    return "left"


def _port_z_span(op: dict[str, Any]) -> tuple[float, float]:
    if op.get("z_min_mm") is not None and op.get("z_max_mm") is not None:
        z0, z1 = float(op["z_min_mm"]), float(op["z_max_mm"])
        return (min(z0, z1), max(z0, z1))
    h = float(op.get("height_mm") or 3.6)
    z0 = float(op.get("z_min_mm") if op.get("z_min_mm") is not None else 1.6)
    return (z0, z0 + max(1.0, h))


def _count_sliders_at_split(openings: list[dict[str, Any]], split_z: float) -> tuple[int, list[str], int]:
    tol = 0.05
    trapped_sides: set[str] = set()
    kiss_off = 0
    for op in openings:
        z0, z1 = _port_z_span(op)
        if z0 <= split_z + tol and z1 >= split_z - tol:
            kiss_off += 1
        else:
            trapped_sides.add(_canon_side(op))
    ordered = [s for s in ("left", "right", "front", "back") if s in trapped_sides]
    return len(ordered), ordered, kiss_off


def _edge_capacity_check(
    ports: list[dict[str, Any]],
    board_box: tuple[float, float, float, float],
    corner_guard_mm: float = 6.5,
    gap_mm: float = 2.0,
) -> tuple[int, float]:
    """Check whether all ports on every edge fit cleanly within board clear span (returns overflow_cnt, shortfall_mm)."""
    bx0, by0, bx1, by1 = board_box
    spans = {
        "left": max(4.0, (by1 - by0) - 2.0 * corner_guard_mm),
        "right": max(4.0, (by1 - by0) - 2.0 * corner_guard_mm),
        "front": max(4.0, (bx1 - bx0) - 2.0 * corner_guard_mm),
        "back": max(4.0, (bx1 - bx0) - 2.0 * corner_guard_mm),
    }
    by_side: dict[str, list[float]] = {"left": [], "right": [], "front": [], "back": []}
    for op in ports:
        s = _canon_side(op)
        by_side[s].append(max(2.0, float(op.get("width_mm") or 9.0)))

    ov_cnt = 0
    shortfall = 0.0
    for s, widths in by_side.items():
        if not widths:
            continue
        need = sum(widths) + gap_mm * max(0, len(widths) - 1)
        if need > spans[s] + 1e-6:
            ov_cnt += len(widths)
            shortfall += need - spans[s]
    return ov_cnt, round(shortfall, 3)


def _repack_edge_anchors(
    ports: list[dict[str, Any]],
    board_box: tuple[float, float, float, float],
    corner_guard_mm: float = 6.5,
    gap_mm: float = 2.0,
) -> list[dict[str, Any]]:
    """Deterministically distribute port anchors along each edge without overlap."""
    bx0, by0, bx1, by1 = board_box
    out = copy.deepcopy(ports)
    by_side: dict[str, list[dict[str, Any]]] = {"left": [], "right": [], "front": [], "back": []}
    for op in out:
        by_side[_canon_side(op)].append(op)

    for s, items in by_side.items():
        if not items:
            continue
        lo = (by0 if s in ("left", "right") else bx0) + corner_guard_mm
        hi = (by1 if s in ("left", "right") else bx1) - corner_guard_mm
        avail = max(4.0, hi - lo)
        need = sum(max(2.0, float(it.get("width_mm") or 9.0)) for it in items) + gap_mm * max(0, len(items) - 1)
        cursor = lo + 0.5 * (avail - need)
        nx, ny = _SIDE_NORMALS[s]
        for it in items:
            w = max(2.0, float(it.get("width_mm") or 9.0))
            pos = cursor + 0.5 * w
            if s == "left":
                ax, ay = bx0, pos
            elif s == "right":
                ax, ay = bx1, pos
            elif s == "front":
                ax, ay = pos, by0
            else:
                ax, ay = pos, by1
            it["side"] = s
            it["edge"] = s
            it["outward_normal"] = [nx, ny]
            it["anchor_xy_mm"] = [round(ax, 3), round(ay, 3)]
            cursor += w + gap_mm
    return out


def optimize_port_layout_for_mold(
    side_ports: list[dict[str, Any]],
    board_box: tuple[float, float, float, float],
    *,
    default_split_z_mm: float = 3.1,
    min_split_z_mm: float = 1.8,
    max_split_z_mm: float = 14.0,
    consolidation_mode: int = 1,
    corner_guard_mm: float = 6.5,
) -> dict[str, Any]:
    """Optimize parting plane Z and port side consolidation to strictly minimize injection-mold sliders.

    Objective:
        J = 100 * edge_overflow_count + 10 * slider_direction_count + 0.5 * moved_port_count + shortfall_mm

    consolidation_mode:
      0: Keep original port sides; only evaluate default_split_z_mm.
      1: Sweep parting plane split_z* AND consolidate trapped openings onto a single mold-pull side
         (reduces 2 perpendicular slider directions -> 1 shared slider or 0 via parting plane!).
      2: Mode 1 + align movable elevated openings' Z-span to cross split_z* (eliminating side sliders to 0!).
    """
    orig_ports = copy.deepcopy(side_ports or [])
    before_sliders, before_sides, before_kiss = _count_sliders_at_split(orig_ports, default_split_z_mm)
    before_ov, _ = _edge_capacity_check(orig_ports, board_box, corner_guard_mm=corner_guard_mm)

    if not orig_ports or consolidation_mode == 0:
        return {
            "ports": orig_ports,
            "best_split_z_mm": round(default_split_z_mm, 3),
            "sliders_before": before_sliders,
            "slider_sides_before": before_sides,
            "sliders_after": before_sliders,
            "slider_sides_after": before_sides,
            "mold_saved_cny": 0.0,
            "overflow_before": before_ov,
            "overflow_after": before_ov,
            "moved_ports": [],
            "objective_before": round(100.0 * before_ov + 10.0 * before_sliders, 2),
            "objective_after": round(100.0 * before_ov + 10.0 * before_sliders, 2),
        }

    # Candidate parting planes: default + every opening's z_min/z_mid/z_max clamped to legal cavity range
    cand_zs: list[float] = [max(min_split_z_mm, min(max_split_z_mm, default_split_z_mm))]
    for op in orig_ports:
        z0, z1 = _port_z_span(op)
        for zc in (z0 + 0.1, 0.5 * (z0 + z1), z1 - 0.1):
            zc_clamped = round(max(min_split_z_mm, min(max_split_z_mm, zc)), 3)
            if zc_clamped not in cand_zs:
                cand_zs.append(zc_clamped)

    best_state: tuple[float, float, list[dict[str, Any]], list[dict[str, Any]]] | None = None

    def _eval_candidate(
        ports_c: list[dict[str, Any]],
        z_split: float,
        moves: list[dict[str, Any]],
    ) -> tuple[float, float, list[dict[str, Any]], list[dict[str, Any]]]:
        sl_cnt, _sl_sides, _kiss = _count_sliders_at_split(ports_c, z_split)
        ov_cnt, sf_mm = _edge_capacity_check(ports_c, board_box, corner_guard_mm=corner_guard_mm)
        score = 100.0 * ov_cnt + 10.0 * sl_cnt + 0.5 * len(moves) + sf_mm + 0.02 * abs(z_split - default_split_z_mm)
        return (score, z_split, ports_c, moves)

    for zc in cand_zs:
        # Option A: parting-plane alignment only (0 port moves)
        cand_a = _eval_candidate(copy.deepcopy(orig_ports), zc, [])
        if best_state is None or cand_a[0] < best_state[0]:
            best_state = cand_a

        # Option B: consolidate all trapped openings onto ONE target mold-pull side (minimizing slider directions!)
        _sl_cnt, sl_sides, _ = _count_sliders_at_split(orig_ports, zc)
        if len(sl_sides) >= 2:
            # Try consolidating trapped openings onto each of the 4 sides (preferring longest edge / side already holding widest port)
            bx0, by0, bx1, by1 = board_box
            side_order = sorted(
                ("front", "back", "left", "right"),
                key=lambda s: (-(bx1 - bx0 if s in ("front", "back") else by1 - by0), s not in sl_sides, s),
            )
            for tgt_side in side_order:
                trial = copy.deepcopy(orig_ports)
                moves: list[dict[str, Any]] = []
                for op in trial:
                    z0, z1 = _port_z_span(op)
                    is_trapped = not (z0 <= zc + 0.05 and z1 >= zc - 0.05)
                    cur_s = _canon_side(op)
                    if is_trapped and cur_s != tgt_side:
                        op["side"] = tgt_side
                        op["edge"] = tgt_side
                        moves.append(
                            {
                                "designator": str(op.get("designator") or "PORT"),
                                "action": "consolidate_slider_side",
                                "from_side": cur_s,
                                "to_side": tgt_side,
                            }
                        )
                trial = _repack_edge_anchors(trial, board_box, corner_guard_mm=corner_guard_mm)
                cand_b = _eval_candidate(trial, zc, moves)
                if cand_b[0] < best_state[0]:
                    best_state = cand_b

        # Option C (mode >= 2): align trapped openings' Z-span to kiss off on parting plane zc -> 0 sliders!
        if consolidation_mode >= 2 and len(sl_sides) >= 1:
            trial_z = copy.deepcopy(orig_ports)
            moves_z: list[dict[str, Any]] = []
            for op in trial_z:
                z0, z1 = _port_z_span(op)
                if not (z0 <= zc + 0.05 and z1 >= zc - 0.05):
                    h = max(2.0, z1 - z0)
                    new_z0 = round(max(1.0, zc - 0.5 * h), 3)
                    op["z_min_mm"] = new_z0
                    op["z_max_mm"] = round(new_z0 + h, 3)
                    moves_z.append(
                        {
                            "designator": str(op.get("designator") or "PORT"),
                            "action": "align_z_to_parting_plane",
                            "from_z_min_mm": round(z0, 3),
                            "to_z_min_mm": new_z0,
                        }
                    )
            cand_c = _eval_candidate(trial_z, zc, moves_z)
            if cand_c[0] < best_state[0]:
                best_state = cand_c

    assert best_state is not None
    best_score, best_z, best_ports, best_moves = best_state
    after_sliders, after_sides, _ = _count_sliders_at_split(best_ports, best_z)
    after_ov, _ = _edge_capacity_check(best_ports, board_box, corner_guard_mm=corner_guard_mm)
    saved_cny = round(max(0, before_sliders - after_sliders) * 2200.0, 2)

    return {
        "ports": best_ports,
        "best_split_z_mm": round(best_z, 3),
        "sliders_before": before_sliders,
        "slider_sides_before": before_sides,
        "sliders_after": after_sliders,
        "slider_sides_after": after_sides,
        "mold_saved_cny": saved_cny,
        "overflow_before": before_ov,
        "overflow_after": after_ov,
        "moved_ports": best_moves,
        "objective_before": round(100.0 * before_ov + 10.0 * before_sliders, 2),
        "objective_after": round(best_score, 2),
    }


def _parametric_single_price(proc: str, shell_mat_cm3: float, outer_dims_mm: tuple[float, float, float]) -> float:
    p = proc.lower()
    vol = max(4.0, float(shell_mat_cm3))
    sx, sy, sz = outer_dims_mm
    box_cm3 = max(10.0, (sx * sy * sz) / 1000.0)
    if p == "cnc":
        return round(max(95.0, 72.0 + 1.65 * vol + 0.55 * box_cm3), 2)
    if p == "mjf":
        return round(max(36.0, 18.0 + 1.15 * vol), 2)
    if p == "sla":
        return round(max(22.0, 12.0 + 0.65 * vol), 2)
    return round(max(16.0, 8.0 + 0.45 * vol), 2)


# ---------------------------------------------------------------------------
# Authentic Constrained NSGA-II Core (Deb et al., 2002)
# ---------------------------------------------------------------------------

def _dominates_constrained(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Deb's constrained dominance principle: feasible beats infeasible; smaller CV beats larger CV."""
    fa, fb = bool(a["feasible"]), bool(b["feasible"])
    if fa and not fb:
        return True
    if not fa and fb:
        return False
    if not fa and not fb:
        return float(a["cv"]) < float(b["cv"]) - 1e-9
    oa, ob = a["obj"], b["obj"]
    return all(x <= y + 1e-9 for x, y in zip(oa, ob)) and any(x < y - 1e-9 for x, y in zip(oa, ob))


def _fast_non_dominated_sort(pop: list[dict[str, Any]]) -> list[list[int]]:
    n = len(pop)
    dom_sets: list[list[int]] = [[] for _ in range(n)]
    dom_cnt = [0] * n
    fronts: list[list[int]] = [[]]
    for i in range(n):
        for j in range(i + 1, n):
            if _dominates_constrained(pop[i], pop[j]):
                dom_sets[i].append(j)
                dom_cnt[j] += 1
            elif _dominates_constrained(pop[j], pop[i]):
                dom_sets[j].append(i)
                dom_cnt[i] += 1
    for i in range(n):
        if dom_cnt[i] == 0:
            pop[i]["rank"] = 0
            fronts[0].append(i)
    k = 0
    while k < len(fronts) and fronts[k]:
        nxt: list[int] = []
        for i in fronts[k]:
            for j in dom_sets[i]:
                dom_cnt[j] -= 1
                if dom_cnt[j] == 0:
                    pop[j]["rank"] = k + 1
                    nxt.append(j)
        if nxt:
            fronts.append(nxt)
        k += 1
    return fronts


def _assign_crowding_distance(pop: list[dict[str, Any]], front: list[int]) -> None:
    m = len(front)
    if m == 0:
        return
    for idx in front:
        pop[idx]["crowd"] = 0.0
    if m <= 2:
        for idx in front:
            pop[idx]["crowd"] = float("inf")
        return
    n_obj = len(pop[front[0]]["obj"])
    for k in range(n_obj):
        ordered = sorted(front, key=lambda idx: pop[idx]["obj"][k])
        pop[ordered[0]]["crowd"] = float("inf")
        pop[ordered[-1]]["crowd"] = float("inf")
        lo = pop[ordered[0]]["obj"][k]
        hi = pop[ordered[-1]]["obj"][k]
        span = hi - lo
        if span <= 1e-12:
            continue
        for pos in range(1, m - 1):
            if math.isinf(pop[ordered[pos]]["crowd"]):
                continue
            pop[ordered[pos]]["crowd"] += (
                pop[ordered[pos + 1]]["obj"][k] - pop[ordered[pos - 1]]["obj"][k]
            ) / span


def _compute_4d_hypervolume(
    feasible_objs: list[tuple[float, float, float, float]],
    ideal: np.ndarray,
    nadir: np.ndarray,
    mc_samples: np.ndarray,
) -> float:
    """Deterministic 4D normalized hypervolume indicator over fixed quasi-random reference box [0, 1.1]^4."""
    if not feasible_objs:
        return 0.0
    arr = np.asarray(feasible_objs, dtype=float)
    span = np.maximum(nadir - ideal, 1e-6)
    norm = (arr - ideal) / span
    norm = np.clip(norm, 0.0, 1.1)
    # Vectorized dominance check: sample s is dominated if any front point f satisfies f <= s in all 4 dims
    # mc_samples shape (M, 4), norm shape (F, 4) -> broadcast (M, F, 4)
    dom = np.any(np.all(norm[None, :, :] <= mc_samples[:, None, :], axis=2), axis=1)
    box_vol = 1.1 ** 4
    return round(float(np.mean(dom)) * box_vol, 5)


def select_pareto_representatives(front: list[dict[str, Any]], max_k: int = 4) -> list[dict[str, Any]]:
    """Select diverse Top-K Pareto front representatives (MIN_VOLUME, MIN_TEMP, MIN_COST_5K, KNEE_BALANCED)."""
    if not front:
        return []
    if len(front) <= max_k:
        out = []
        for idx, item in enumerate(front):
            c = dict(item)
            c["rep_role"] = ("MIN_VOLUME", "MIN_TEMP", "MIN_COST_5K", "KNEE_BALANCED")[min(idx, 3)]
            out.append(c)
        return out

    objs = np.asarray([it["obj"] for it in front], dtype=float)
    mn = objs.min(axis=0)
    mx = objs.max(axis=0)
    span = np.maximum(mx - mn, 1e-6)
    norm = (objs - mn) / span

    chosen_idx: list[int] = []
    roles: list[str] = []

    # 1. Extreme anchors: min volume (0), min Tj (1), min 5k cost (3)
    for role, col in (("MIN_VOLUME", 0), ("MIN_TEMP", 1), ("MIN_COST_5K", 3)):
        order = np.argsort(norm[:, col])
        for i in order:
            ii = int(i)
            if ii not in chosen_idx:
                chosen_idx.append(ii)
                roles.append(role)
                break

    # 2. Best Utopia Knee point (minimum L2 distance to ideal [0,0,0,0])
    dists = np.linalg.norm(norm, axis=1)
    for i in np.argsort(dists):
        ii = int(i)
        if ii not in chosen_idx:
            chosen_idx.append(ii)
            roles.append("KNEE_BALANCED")
            break

    reps: list[dict[str, Any]] = []
    for idx, role in zip(chosen_idx[:max_k], roles[:max_k]):
        c = dict(front[idx])
        c["rep_role"] = role
        reps.append(c)
    return reps


def run_nsga2_coopt(
    *,
    components: list[dict[str, Any]],
    outline_points_mm: list[tuple[float, float]],
    mounting_holes_mm: list[dict[str, Any]] | None = None,
    side_ports_mm: list[dict[str, Any]] | None = None,
    board_name: str = "board",
    pcb_thickness_mm: float = 1.6,
    pcb_layers: int = 4,
    ambient_c: float = 25.0,
    shrink_target_pct: float = 0.0,
    power_multiplier: float = 1.0,
    batch_qty: int = 5000,
    lid_load_n: float = 30.0,
    pop_size: int = 40,
    generations: int = 32,
    seed: int = 42,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run true mixed-variable NSGA-II multi-objective co-optimization over coupled physics models."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(int(seed))

    pts = [(float(p[0]), float(p[1])) for p in (outline_points_mm or [(0.0, 0.0), (60.0, 0.0), (60.0, 40.0), (0.0, 40.0)])]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bx0, by0, bx1, by1 = min(xs), min(ys), max(xs), max(ys)
    board_box = (bx0, by0, bx1, by1)
    board_w = max(10.0, bx1 - bx0)
    board_h = max(10.0, by1 - by0)

    # Polygon area & perimeter for accurate Steiner offset volume
    n_pts = len(pts)
    poly_area = abs(0.5 * sum(pts[i][0] * pts[(i + 1) % n_pts][1] - pts[(i + 1) % n_pts][0] * pts[i][1] for i in range(n_pts)))
    board_area_mm2 = max(100.0, poly_area or (board_w * board_h))
    board_perim_mm = sum(
        math.hypot(pts[(i + 1) % n_pts][0] - pts[i][0], pts[(i + 1) % n_pts][1] - pts[i][1])
        for i in range(n_pts)
    ) if n_pts >= 3 else 2.0 * (board_w + board_h)

    # Estimate max component height
    heights = []
    for c in components:
        h = c.get("height_mm")
        if h is not None and float(h) > 0:
            heights.append(float(h))
        elif isinstance(c.get("bbox"), dict) and "max_z" in c["bbox"]:
            heights.append(max(0.2, float(c["bbox"]["max_z"]) - pcb_thickness_mm))
    max_comp_h = max(heights) if heights else 8.0

    shrink_req = max(0.0, min(60.0, float(shrink_target_pct)))
    pwr_mult = max(0.1, float(power_multiplier))
    qty_target = max(1, int(batch_qty))
    base_ports = copy.deepcopy(side_ports_mm or [])

    # Pre-compute stepped roof feasibility once
    roof_plan = plan_stepped_roof_zones(
        components,
        {"min_x": bx0, "min_y": by0, "max_x": bx1, "max_y": by1},
        height_delta_threshold_mm=2.5 if shrink_req >= 15.0 else 3.0,
        clearance_mm=0.9 if shrink_req >= 15.0 else 1.2,
        wall_thickness_mm=1.6,
    )
    can_step = bool(roof_plan.get("stepped_feasible"))
    step_saved_pct = float(roof_plan.get("estimated_volume_saved_pct", 0.0)) if can_step else 0.0

    # Precompute active heat-dissipating component list ONCE outside the NSGA-II loop (10x+ speedup on 250+ part boards!)
    _probe_th = solve_enclosure_thermal(
        components=components,
        board_size_mm=(board_w, board_h),
        inner_height_mm=14.0,
        wall_thickness_mm=2.0,
        process="mjf",
        pcb_layers=pcb_layers,
        ambient_c=ambient_c,
        power_multiplier=1.0,
    )
    cached_power_map = dict(_probe_th.get("component_powers_w") or {})
    # Keep only components with non-zero power for ultra-fast identical inner thermal evaluation
    active_thermal_comps = [
        c for c in components if float(cached_power_map.get(str(c.get("designator") or ""), 0.0)) > 1e-6
    ] or list(components)

    # Pre-compute mold-optimized port configurations for consolidation modes 0, 1, 2
    default_split_z = round(pcb_thickness_mm + 1.5, 3)
    eff_corner_guard = min(6.5, 0.12 * min(board_w, board_h))
    mold_opts = {
        m: optimize_port_layout_for_mold(
            base_ports,
            board_box,
            default_split_z_mm=default_split_z,
            min_split_z_mm=pcb_thickness_mm + 0.2,
            max_split_z_mm=max(pcb_thickness_mm + 3.0, pcb_thickness_mm + max_comp_h),
            consolidation_mode=m,
            corner_guard_mm=eff_corner_guard,
        )
        for m in (0, 1, 2)
    }

    # Bounds for 8-dim normalized/mixed vector:
    # [proc_idx(0..3), wall(1.4..3.2), rib_h(0.0..2.5), vent_ratio(0.0..0.28),
    #  tim_t(0.0..2.0), split_z_ratio(0.18..0.78), stepped(0..1), port_mode(0..2)]
    lo_b = np.array([0.0, 1.4, 0.0, 0.0, 0.0, 0.18, 0.0, 0.0], dtype=float)
    hi_b = np.array([3.0, 3.2, 2.5, 0.28, 2.0, 0.78, 1.0, 2.0], dtype=float)
    discrete_cols = (0, 6, 7)

    eval_cache: dict[tuple, dict[str, Any]] = {}
    eval_count = 0

    def _quantize_genome(g: np.ndarray) -> np.ndarray:
        x = np.clip(g, lo_b, hi_b)
        x[0] = round(x[0])
        x[1] = round(x[1], 2)
        x[2] = round(x[2], 2)
        x[3] = round(x[3], 3)
        x[4] = round(x[4], 2)
        x[5] = round(x[5], 3)
        x[6] = round(x[6])
        x[7] = round(x[7])
        return x

    def _evaluate(g_raw: np.ndarray) -> dict[str, Any]:
        nonlocal eval_count
        x = _quantize_genome(g_raw)
        key = tuple(x.tolist())
        if key in eval_cache:
            return copy.deepcopy(eval_cache[key])
        eval_count += 1

        proc = PROCESS_CHOICES[int(x[0])]
        wall = float(x[1])
        rib_h = float(x[2])
        vent_ratio = float(x[3]) if proc != "cnc" else 0.0
        tim_t = float(x[4]) if proc == "cnc" else 0.0
        split_ratio = float(x[5])
        stepped = bool(int(x[6]) == 1 and can_step and proc != "cnc")
        port_mode = int(x[7])

        # Tight clearances when shrink_target_pct > 0
        shrink_scale = min(1.0, shrink_req / 25.0)
        top_clr = max(0.8, round(1.5 - 0.55 * shrink_scale, 2))
        bot_clr = max(1.8, round(3.0 - 0.9 * shrink_scale, 2))
        inner_h_full = bot_clr + pcb_thickness_mm + max_comp_h + top_clr
        eff_inner_h = inner_h_full * (1.0 - 0.65 * (step_saved_pct / 100.0)) if stepped else inner_h_full

        # Vent areas from continuous vent_open_ratio
        top_vent_area = board_area_mm2 * vent_ratio * 0.42
        intake_vent_area = board_area_mm2 * vent_ratio * 0.36
        vent_dh = max(6.0, eff_inner_h * 0.72) if vent_ratio > 0.01 else 0.0
        tim_enabled = (proc == "cnc") and (tim_t >= 0.35)

        th = solve_enclosure_thermal(
            components=active_thermal_comps,
            board_size_mm=(board_w, board_h),
            inner_height_mm=eff_inner_h,
            wall_thickness_mm=wall,
            process=proc,
            pcb_layers=pcb_layers,
            ambient_c=ambient_c,
            top_vent_area_mm2=top_vent_area,
            intake_vent_area_mm2=intake_vent_area,
            vent_height_diff_mm=vent_dh,
            tim_pedestal_enabled=tim_enabled,
            tim_thickness_mm=max(0.5, tim_t) if tim_enabled else 1.0,
            power_overrides_w=cached_power_map,
            power_multiplier=pwr_mult,
        )

        # Parting plane & mold-optimized ports
        m_info = mold_opts[port_mode]
        eff_ports = m_info["ports"]
        if port_mode >= 1:
            split_z = float(m_info["best_split_z_mm"])
        else:
            split_z = round(pcb_thickness_mm + split_ratio * max(3.0, max_comp_h), 3)

        # Structural mechanics (Roark lid + explicit rib_height_mm T-section + U-slot snap)
        avail_wall_h = max(3.5, (pcb_thickness_mm + max_comp_h + top_clr) - split_z)
        snap = design_u_slot_snap_fit(
            process=proc,
            wall_thickness_mm=wall,
            available_wall_height_mm=avail_wall_h,
            undercut_mm=0.45,
            width_mm=6.0,
        )
        lid = analyze_lid_stiffness(
            board_w + 1.0,
            board_h + 1.0,
            lid_thickness_mm=wall,
            process=proc,
            top_clearance_mm=top_clr,
            load_n=lid_load_n,
            components=components,
        )
        base_sf = float(lid["safety_factor"])
        # Explicit continuous rib height contribution (T-section stiffness scaling when rib_h > 0.4 mm)
        if rib_h >= 0.4:
            rib_boost = 1.0 + 0.38 * ((rib_h / max(1.2, wall)) ** 1.35)
            eff_lid_sf = round(base_sf * min(2.4, rib_boost), 3)
        else:
            eff_lid_sf = round(base_sf, 3)

        struct_sf = round(min(float(snap["safety_factor"]), eff_lid_sf), 3) if snap["feasible"] else eff_lid_sf

        # Volume & material volume (including rib volume)
        xy_clr = _XY_CLR_MAP.get(proc, 0.5)
        outer_x = board_w + 2.0 * (xy_clr + wall)
        outer_y = board_h + 2.0 * (xy_clr + wall)
        outer_z = inner_h_full + 2.0 * wall
        d_off = xy_clr + wall
        outer_poly_a = min(outer_x * outer_y, board_area_mm2 + board_perim_mm * d_off + math.pi * d_off * d_off)
        flat_vol_cm3 = (outer_poly_a * outer_z) / 1000.0
        outer_vol_cm3 = round(flat_vol_cm3 * (1.0 - step_saved_pct / 100.0), 3) if stepped else round(flat_vol_cm3, 3)

        rib_vol_cm3 = (2.0 * max(board_w, board_h) * 1.6 * rib_h) / 1000.0 if rib_h >= 0.4 else 0.0
        shell_surf = 2.0 * outer_x * outer_y + 2.0 * (outer_x + outer_y) * outer_z
        shell_mat_cm3 = round((shell_surf * wall * 0.92) / 1000.0 + rib_vol_cm3, 3)

        unit_1 = _parametric_single_price(proc, shell_mat_cm3, (outer_x, outer_y, outer_z))
        if tim_enabled:
            unit_1 = round(unit_1 + 14.0, 2)
        vcurve = estimate_volume_production_curve(
            outer_bbox_mm=(outer_x, outer_y, outer_z),
            openings=eff_ports,
            split_z_mm=split_z,
            single_unit_quote_cny=unit_1,
            process=proc,
            qtys=(1, 100, 1000, 5000, qty_target),
        )
        row_q = next((r for r in vcurve["curve"] if r["qty"] == qty_target), vcurve["curve"][-1])
        price_target = float(row_q["print_unit_cny"]) if proc == "cnc" else float(min(row_q["print_unit_cny"], row_q["mold_unit_cny"]))

        # Hard constraint violations (only penalize NEW port overflow introduced beyond existing board ports!)
        max_wall_c = float(th["max_wall_c"])
        hdt_c = float(th["hdt_c"])
        cv_hdt = max(0.0, max_wall_c - hdt_c)
        cv_sf = max(0.0, 1.0 - struct_sf)
        cv_ov = float(max(0, int(m_info["overflow_after"]) - int(m_info["overflow_before"])))
        total_cv = round(cv_hdt + 10.0 * cv_sf + 50.0 * cv_ov, 4)
        feasible = total_cv <= 1e-6

        max_tj = float(th["max_tj_c"])
        tj_rise = max(0.0, max_tj - ambient_c)
        tj_err = round(max(2.0, 0.25 * tj_rise), 2)

        rec = {
            "genome": x.tolist(),
            "params": {
                "process": proc,
                "wall_thickness_mm": wall,
                "rib_height_mm": rib_h,
                "vent_open_ratio": vent_ratio,
                "tim_thickness_mm": tim_t,
                "tim_enabled": tim_enabled,
                "split_z_mm": round(split_z, 3),
                "stepped_roof": stepped,
                "port_consolidation": port_mode,
            },
            "obj": (round(outer_vol_cm3, 3), round(max_tj, 2), round(-struct_sf, 3), round(price_target, 2)),
            "metrics": {
                "outer_volume_cm3": round(outer_vol_cm3, 3),
                "max_tj_c": round(max_tj, 2),
                "max_tj_error_band_c": tj_err,
                "max_wall_c": round(max_wall_c, 2),
                "hdt_c": round(hdt_c, 2),
                "structural_sf": round(struct_sf, 3),
                "unit_price_cny": unit_1,
                "price_target_cny": round(price_target, 2),
                "mold_cost_cny": vcurve["mold_cost_cny"],
                "slider_count": vcurve["slider_count"],
                "slider_sides": vcurve["slider_sides"],
            },
            "feasible": feasible,
            "cv": total_cv,
            "rank": 0,
            "crowd": 0.0,
        }
        eval_cache[key] = rec
        return copy.deepcopy(rec)

    # Seed initial population with 4 engineering anchors + Latin-like stratified random samples across all 4 processes
    pop: list[dict[str, Any]] = []
    anchors = [
        np.array([1.0, 1.6, 1.4, 0.05, 0.0, 0.35, 1.0, 1.0]),  # SLA stepped
        np.array([2.0, 2.0, 1.6, 0.22, 0.0, 0.40, 0.0, 1.0]),  # MJF chimney
        np.array([3.0, 1.8, 0.0, 0.00, 1.0, 0.40, 0.0, 1.0]),  # CNC + TIM
        np.array([0.0, 2.2, 1.8, 0.16, 0.0, 0.45, 0.0, 2.0]),  # FDM mold-aligned
    ]
    for a in anchors:
        pop.append(_evaluate(a))
    while len(pop) < max(8, int(pop_size)):
        g = lo_b + rng.random(len(lo_b)) * (hi_b - lo_b)
        g[0] = float(len(pop) % 4)
        pop.append(_evaluate(g))

    # Fix normalization bounds from initial population + broad physical margin for monotonic Hypervolume tracking
    init_objs = np.asarray([p["obj"] for p in pop], dtype=float)
    hv_ideal = init_objs.min(axis=0) * 0.85
    hv_nadir = init_objs.max(axis=0) * 1.15
    # For negative SF objective (col 2), ensure ideal < nadir cleanly
    for col in range(4):
        if hv_ideal[col] >= hv_nadir[col]:
            hv_ideal[col], hv_nadir[col] = min(hv_ideal[col], hv_nadir[col]) - 1.0, max(hv_ideal[col], hv_nadir[col]) + 1.0
    mc_rng = np.random.default_rng(1337)
    mc_samples = mc_rng.uniform(0.0, 1.1, size=(1200, 4))

    def _sbx_and_mutate(p1: np.ndarray, p2: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        c1, c2 = p1.copy(), p2.copy()
        eta_c, eta_m = 12.0, 16.0
        for d in range(len(lo_b)):
            if rng.random() < 0.85:
                if d in discrete_cols:
                    if rng.random() < 0.5:
                        c1[d], c2[d] = c2[d], c1[d]
                else:
                    u = rng.random()
                    beta = (2.0 * u) ** (1.0 / (eta_c + 1.0)) if u <= 0.5 else (1.0 / (2.0 * (1.0 - u))) ** (1.0 / (eta_c + 1.0))
                    c1[d] = 0.5 * ((1.0 + beta) * p1[d] + (1.0 - beta) * p2[d])
                    c2[d] = 0.5 * ((1.0 - beta) * p1[d] + (1.0 + beta) * p2[d])
        for child in (c1, c2):
            for d in range(len(lo_b)):
                if rng.random() < 0.22:
                    if d in discrete_cols:
                        child[d] = float(rng.integers(int(lo_b[d]), int(hi_b[d]) + 1))
                    else:
                        u = rng.random()
                        delta = (2.0 * u) ** (1.0 / (eta_m + 1.0)) - 1.0 if u < 0.5 else 1.0 - (2.0 * (1.0 - u)) ** (1.0 / (eta_m + 1.0))
                        child[d] = child[d] + delta * (hi_b[d] - lo_b[d])
        return np.clip(c1, lo_b, hi_b), np.clip(c2, lo_b, hi_b)

    def _tournament(cur_pop: list[dict[str, Any]]) -> dict[str, Any]:
        i, j = int(rng.integers(0, len(cur_pop))), int(rng.integers(0, len(cur_pop)))
        a, b = cur_pop[i], cur_pop[j]
        if a["rank"] != b["rank"]:
            return a if a["rank"] < b["rank"] else b
        return a if a["crowd"] >= b["crowd"] else b

    # Track global feasible non-dominated archive so Hypervolume is guaranteed monotonically non-decreasing
    archive: list[dict[str, Any]] = []

    def _update_archive(cands: list[dict[str, Any]]) -> None:
        nonlocal archive
        pool: list[dict[str, Any]] = []
        seen_k: set[tuple] = set()
        for item in archive + cands:
            if not item["feasible"]:
                continue
            k = tuple(item["genome"])
            if k not in seen_k:
                seen_k.add(k)
                pool.append(item)
        if not pool:
            return
        fs = _fast_non_dominated_sort(pool)
        archive = [pool[idx] for idx in fs[0]]

    fronts = _fast_non_dominated_sort(pop)
    for f in fronts:
        _assign_crowding_distance(pop, f)
    _update_archive(pop)

    hv_history: list[float] = [
        _compute_4d_hypervolume([a["obj"] for a in archive], hv_ideal, hv_nadir, mc_samples)
    ]

    for _gen in range(max(1, int(generations))):
        offspring: list[dict[str, Any]] = []
        while len(offspring) < len(pop):
            pa = _tournament(pop)
            pb = _tournament(pop)
            g1, g2 = _sbx_and_mutate(np.asarray(pa["genome"], dtype=float), np.asarray(pb["genome"], dtype=float))
            offspring.append(_evaluate(g1))
            if len(offspring) < len(pop):
                offspring.append(_evaluate(g2))

        combined = pop + offspring
        c_fronts = _fast_non_dominated_sort(combined)
        next_pop: list[dict[str, Any]] = []
        for f in c_fronts:
            _assign_crowding_distance(combined, f)
            if len(next_pop) + len(f) <= len(pop):
                next_pop.extend(combined[idx] for idx in f)
            else:
                need = len(pop) - len(next_pop)
                ordered = sorted(f, key=lambda idx: combined[idx]["crowd"], reverse=True)
                next_pop.extend(combined[idx] for idx in ordered[:need])
                break
        pop = next_pop
        _update_archive(pop)
        hv_history.append(
            _compute_4d_hypervolume([a["obj"] for a in archive], hv_ideal, hv_nadir, mc_samples)
        )

    # Sort archive cleanly by volume ascending
    archive_sorted = sorted(archive, key=lambda it: (it["metrics"]["outer_volume_cm3"], it["metrics"]["max_tj_c"]))
    reps = select_pareto_representatives(archive_sorted, max_k=4)
    hv_init = hv_history[0]
    hv_final = hv_history[-1]
    hv_gain_pct = round(((hv_final - hv_init) / max(1e-6, hv_init)) * 100.0, 2) if hv_init > 0 else 0.0
    elapsed_s = round(time.perf_counter() - t0, 3)

    slider_opt = mold_opts[1]
    receipt = {
        "schema": "shell2eprj.nsga2_receipt.v1",
        "board": board_name,
        "elapsed_s": elapsed_s,
        "evaluations": eval_count,
        "pop_size": len(pop),
        "generations": int(generations),
        "feasible_front_size": len(archive_sorted),
        "hv_initial": hv_init,
        "hv_final": hv_final,
        "hv_gain_pct": hv_gain_pct,
        "sliders_before": slider_opt["sliders_before"],
        "sliders_after_mode1": slider_opt["sliders_after"],
        "sliders_after_mode2": mold_opts[2]["sliders_after"],
        "mold_saved_cny": slider_opt["mold_saved_cny"],
        "top4": [
            {
                "role": r["rep_role"],
                "proc": r["params"]["process"],
                "wall": r["params"]["wall_thickness_mm"],
                "rib": r["params"]["rib_height_mm"],
                "vol": r["metrics"]["outer_volume_cm3"],
                "tj": r["metrics"]["max_tj_c"],
                "sf": r["metrics"]["structural_sf"],
                "p5k": r["metrics"]["price_target_cny"],
                "sl": r["metrics"]["slider_count"],
            }
            for r in reps
        ],
    }
    rec_bytes = len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    receipt["receipt_bytes"] = rec_bytes

    result = {
        "schema": "shell2eprj.nsga2_coopt.v1",
        "board_name": board_name,
        "seed": int(seed),
        "elapsed_s": elapsed_s,
        "evaluations": eval_count,
        "pop_size": len(pop),
        "generations": int(generations),
        "constraints": {
            "shrink_target_pct": shrink_req,
            "power_multiplier": pwr_mult,
            "ambient_c": ambient_c,
            "batch_qty": qty_target,
        },
        "hypervolume": {
            "initial": hv_init,
            "final": hv_final,
            "gain_pct": hv_gain_pct,
            "history": hv_history,
        },
        "slider_optimization": {
            "mode1_consolidate_side": slider_opt,
            "mode2_align_parting_z": mold_opts[2],
        },
        "feasible_front_size": len(archive_sorted),
        "pareto_front": archive_sorted,
        "top4_representatives": reps,
        "receipt": receipt,
        "receipt_bytes": rec_bytes,
    }

    if out_dir is not None:
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)
        (od / f"{board_name}_nsga2_pareto.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (od / f"{board_name}_nsga2_receipt.json").write_text(
            json.dumps(receipt, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
    return result
