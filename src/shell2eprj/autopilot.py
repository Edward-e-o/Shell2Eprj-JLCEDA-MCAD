"""WP4 + v2.0 (WP5-WP8): ECAD-MCAD Collaborative Compiler Autopilot, Incremental ECO, & ECIP Self-Healing.

Combines:
  - WP1: Cross-process on-disk binary geometry cache + boundary-triangle spatial hash
  - WP2: Three-tier semantic missing-3D-model classification & conservative IPC-7351 height inference
  - WP3: Conformal rounded/circular enclosure + auto side-wall port cutouts + top button/LED apertures
         + real FDM/SLA/CNC manufacturing tolerances + M2/M2.5/M3 fastener BOM CSV + manifold 3MF
         + multi-component colored SolidWorks assembly STEP
  - WP4: JLCEDA Pro native 3D shell (.epcb2) writeback + Red/Yellow/Green pre-order card PNG
         + interactive offline 3D HTML report with X/Y/Z section-cut sliders + compact (<2KB) receipt.json
  - WP5: Incremental ECO semantic diff (Add/Move/Delete/Rotate/Height), FeatureNode, shell.lock.json
         MCAD ownership lock & approval arbitration, and binary .brep base cache
  - WP6: ECIP triplet self-healing loop (ErrCau / ErrLoc / CorrAct) with <=3 iterations & replayable trace
  - WP7: Connector mating-stroke (+Phi16mm finger) & cable bend-radius (R>=6D) dynamic envelopes
  - WP8: Triangle-mesh DfAM (overhang >45 deg, ray-sampled min wall, CNC Phi3 reachability)
         & 2026 JLCPCB FDM/SLA/MJF/CNC live pricing + per-ECO cost delta
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path
from typing import Any

from .cli_bridge import JlcedaCliBridge
from .conformal_shell import (
    PROCESS_PRESETS,
    ConformalEnclosureSpec,
    generate_conformal_enclosure,
)
from .eco_diff import (
    FeatureNode,
    ShellLockFile,
    arbitrate_eco,
    build_board_snapshot,
    build_feature_nodes,
    compute_semantic_diff,
    resolve_arbitration,
    summarize_arbitration,
)
from .ecip_heal import run_heal_loop
from .eprj3_io import EpcbDocument
from .fastener_bom import compute_fastener_bom, write_fastener_bom_csv
from .footprint_infer import infer_missing_coverage
from .mcad_step import analyze_exported_board_step, check_3d_interferences, coverage_audit
from .port_detect import detect_edge_ports_and_top_features, is_circular_outline
from .preorder_card import render_preorder_card
from .report_3d_html import generate_3d_html_report

DEFAULT_EXE = Path("D:/lceda-pro/lceda-pro.exe")

__all__ = [
    "run_autopilot",
    "design_enclosure",
    "run_eco_update",
    "heal_enclosure",
]


def _resolve_epcb2(eprj3_path: Path) -> Path:
    p = Path(eprj3_path)
    if p.is_file() and p.suffix.lower() == ".epcb2":
        return p
    root = p.parent if p.is_file() else p
    cands = sorted(root.rglob("*.epcb2"))
    if not cands:
        raise FileNotFoundError(f"No .epcb2 PCB file found under {root}")
    return max(cands, key=lambda x: x.stat().st_size)


def _compact_receipt(
    *,
    status: str,
    board_name: str,
    process: str,
    elapsed_s: float,
    metrics: dict[str, Any],
    blockers: list[str],
    next_action: str,
    paths: dict[str, str | None],
    schema: str = "shell2eprj.receipt.v1",
) -> dict[str, Any]:
    """Build guaranteed <2048-byte compact JSON receipt tailored for Chinese/free LLMs."""
    clean_paths = {k: str(v) for k, v in paths.items() if v}
    receipt: dict[str, Any] = {
        "schema": schema,
        "status": status,
        "board": board_name,
        "process": process,
        "elapsed_s": round(elapsed_s, 3),
        "metrics": metrics,
        "blockers": blockers[:8],
        "next_action": next_action,
        "paths": clean_paths,
    }
    raw = json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > 2000:
        receipt["blockers"] = blockers[:4]
        if isinstance(receipt.get("metrics"), dict) and isinstance(receipt["metrics"].get("port_candidates_unresolved"), list):
            receipt["metrics"]["port_candidates_unresolved"] = receipt["metrics"]["port_candidates_unresolved"][:3]
        for k in list(receipt["paths"].keys()):
            if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) <= 1980:
                break
            if k not in ("assembly_step", "print_pack_3mf", "fastener_bom_csv", "html_3d", "preorder_card_png", "lock_json", "trace_path"):
                receipt["paths"].pop(k, None)
        if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > 1980:
            receipt["blockers"] = receipt["blockers"][:2]
            for k in list(receipt["paths"].keys()):
                if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) <= 1980:
                    break
                receipt["paths"].pop(k, None)
    return receipt


def _optional_mating_check(
    ports_info: dict[str, Any],
    shell_res: dict[str, Any],
    grouped: dict[str, Any],
    wall_thickness_mm: float,
) -> dict[str, Any] | None:
    try:
        from .mating_envelope import check_mating_envelopes
    except Exception:
        return None
    try:
        return check_mating_envelopes(
            ports_info.get("side_ports") or [],
            top_cutouts=ports_info.get("top_cutouts") or [],
            shell_step_path=shell_res.get("assembly_step"),
            wall_thickness_mm=wall_thickness_mm,
            other_components=grouped,
        )
    except Exception:
        return None


def _optional_dfam_quote(
    shell_res: dict[str, Any],
    process: str,
    previous_quote: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    try:
        from .dfam_quote import analyze_enclosure_dfam_and_quote
    except Exception:
        return None
    stls = [p for p in (shell_res.get("bottom_stl"), shell_res.get("top_stl")) if p and Path(p).is_file()]
    if not stls:
        return None
    try:
        return analyze_enclosure_dfam_and_quote(stls, process=process, previous_quote=previous_quote)
    except Exception:
        return None


def _prepare_board_context(
    eprj3_path: str | Path,
    out_root: Path,
    *,
    process: str = "fdm",
    board_step_path: str | Path | None = None,
    strict_models: bool = False,
    auto_ports: bool = True,
    wall_thickness_mm: float = 2.0,
    bottom_clearance_mm: float = 3.0,
    height_override_path: str | Path | None = None,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    proj_path = Path(eprj3_path)
    proj_name = proj_path.stem
    proc_key = str(process or "fdm").lower().strip()
    if proc_key not in PROCESS_PRESETS:
        proc_key = "fdm"
    preset = PROCESS_PRESETS[proc_key]

    epcb2_path = _resolve_epcb2(proj_path)
    epcb = EpcbDocument.load(epcb2_path)
    comps_meta = epcb.list_components()
    pcb_outline = epcb.get_board_outline_mm() or []
    mounting_holes = epcb.list_mounting_holes_mm() if hasattr(epcb, "list_mounting_holes_mm") else []
    pcb_thickness = 1.6

    step_p = Path(board_step_path) if board_step_path else None
    if step_p is None or not step_p.is_file():
        step_out = out_root / f"{proj_name}_board.step"
        bridge = JlcedaCliBridge(Path(exe_path))
        exp = bridge.check_drc_and_export_3d(proj_path, out_step_path=step_out)
        if not exp.get("ok") or not step_out.is_file():
            return {
                "ok": False,
                "proj_name": proj_name,
                "proc_key": proc_key,
                "comps_meta": comps_meta,
                "export_error": exp.get("invoke_error") or exp.get("export_errors") or "unknown",
            }
        step_p = step_out

    board = analyze_exported_board_step(step_p, components_meta=comps_meta, pcb_thickness_mm=pcb_thickness)
    sub_bb = board.get("substrate_bbox") or {}
    grouped = board.get("grouped_components") or {}

    def _point_in_poly(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
        inside = False
        n = len(poly)
        if n < 3:
            return False
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    def _outline_valid(pts: list[tuple[float, float]], bb: dict[str, Any], comp_map: dict[str, Any]) -> bool:
        if len(pts) < 3:
            return False
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ox0, ox1, oy0, oy1 = min(xs), max(xs), min(ys), max(ys)
        if bb and "min_x" in bb:
            sx0, sx1 = float(bb["min_x"]), float(bb["max_x"])
            sy0, sy1 = float(bb["min_y"]), float(bb["max_y"])
            sw, sh = max(1.0, sx1 - sx0), max(1.0, sy1 - sy0)
            ix = max(0.0, min(ox1, sx1) - max(ox0, sx0))
            iy = max(0.0, min(oy1, sy1) - max(oy0, sy0))
            inter = ix * iy
            union = max(1e-6, (ox1 - ox0) * (oy1 - oy0) + sw * sh - inter)
            if (inter / union) < 0.70:
                return False
        centers = []
        for info in (comp_map or {}).values():
            cb = info.get("bbox") or {}
            if "min_x" in cb:
                centers.append((0.5 * (cb["min_x"] + cb["max_x"]), 0.5 * (cb["min_y"] + cb["max_y"])))
        if centers:
            inside_cnt = sum(1 for cx, cy in centers if _point_in_poly(cx, cy, pts))
            if inside_cnt / len(centers) < 0.80:
                return False
        return True

    if not _outline_valid(pcb_outline, sub_bb, grouped):
        all_x0, all_x1, all_y0, all_y1 = [], [], [], []
        if sub_bb and "min_x" in sub_bb:
            all_x0.append(float(sub_bb["min_x"]))
            all_x1.append(float(sub_bb["max_x"]))
            all_y0.append(float(sub_bb["min_y"]))
            all_y1.append(float(sub_bb["max_y"]))
        for info in grouped.values():
            cb = info.get("bbox") or {}
            if "min_x" in cb:
                all_x0.append(float(cb["min_x"]))
                all_x1.append(float(cb["max_x"]))
                all_y0.append(float(cb["min_y"]))
                all_y1.append(float(cb["max_y"]))
        if all_x0:
            x0, x1, y0, y1 = min(all_x0), max(all_x1), min(all_y0), max(all_y1)
            pcb_outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

    cov_raw = coverage_audit(
        comps_meta,
        grouped,
        height_overrides=Path(height_override_path) if height_override_path else None,
        pcb_thickness_mm=pcb_thickness,
    )
    sem_cov = infer_missing_coverage(cov_raw, strict_models=strict_models, min_coverage_ratio=0.95)

    max_top_z = pcb_thickness + 4.0
    min_bot_z = -bottom_clearance_mm
    for info in grouped.values():
        cb = info.get("bbox") or {}
        if "max_z" in cb:
            max_top_z = max(max_top_z, float(cb["max_z"]))
        if "min_z" in cb:
            min_bot_z = min(min_bot_z, float(cb["min_z"]))
    for ov in sem_cov.get("synthetic_height_overrides", {}).values():
        h_mm = float(ov.get("height_mm") or 0.0)
        if int(ov.get("layer_id") or 1) == 2:
            min_bot_z = min(min_bot_z, -h_mm)
        else:
            max_top_z = max(max_top_z, pcb_thickness + h_mm)

    max_top_comp = max(4.0, (max_top_z - pcb_thickness) + 1.0)
    bot_clr = max(float(bottom_clearance_mm), abs(min(0.0, min_bot_z)) + 1.0)

    ports_info = (
        detect_edge_ports_and_top_features(
            pcb_outline,
            grouped,
            comps_meta,
            pcb_thickness_mm=pcb_thickness,
            process_tolerance_mm=float(preset["port_tol_mm"]),
        )
        if auto_ports
        else {"side_ports": [], "top_cutouts": [], "raw_port_count": 0, "merged_port_count": 0}
    )

    effective_outline = list(pcb_outline)
    extra_xy = 0.0
    is_circ, circ_c, circ_r = is_circular_outline(effective_outline)
    if is_circ:
        max_comp_r = circ_r
        for info in grouped.values():
            cb = info.get("bbox") or {}
            if "min_x" not in cb:
                continue
            for x in (cb["min_x"], cb["max_x"]):
                for y in (cb["min_y"], cb["max_y"]):
                    r_pt = ((x - circ_c[0]) ** 2 + (y - circ_c[1]) ** 2) ** 0.5
                    if r_pt > max_comp_r:
                        max_comp_r = r_pt
        if max_comp_r > circ_r:
            extra_xy = max(0.0, max_comp_r - circ_r) + 0.6
    elif effective_outline:
        ox0 = min(p[0] for p in effective_outline)
        ox1 = max(p[0] for p in effective_outline)
        oy0 = min(p[1] for p in effective_outline)
        oy1 = max(p[1] for p in effective_outline)
        ov_max = 0.0
        for info in grouped.values():
            cb = info.get("bbox") or {}
            if "min_x" not in cb:
                continue
            ov_max = max(ov_max, ox0 - cb["min_x"], cb["max_x"] - ox1, oy0 - cb["min_y"], cb["max_y"] - oy1)
        if ov_max > 0.0:
            extra_xy = ov_max + 0.6

    return {
        "ok": True,
        "proj_name": proj_name,
        "proc_key": proc_key,
        "preset": preset,
        "epcb": epcb,
        "epcb2_path": epcb2_path,
        "step_p": step_p,
        "comps_meta": comps_meta,
        "pcb_thickness": pcb_thickness,
        "mounting_holes": mounting_holes,
        "effective_outline": effective_outline,
        "grouped": grouped,
        "cov_raw": cov_raw,
        "sem_cov": sem_cov,
        "max_top_comp": max_top_comp,
        "bot_clr": bot_clr,
        "extra_xy": extra_xy,
        "wall_thickness_mm": float(wall_thickness_mm),
        "ports_info": ports_info,
    }


def _spec_from_dict(d: dict[str, Any]) -> ConformalEnclosureSpec:
    return ConformalEnclosureSpec(
        outline_points_mm=[tuple(p) for p in d["outline_points_mm"]],
        pcb_thickness_mm=float(d.get("pcb_thickness_mm", 1.6)),
        max_top_component_mm=float(d.get("max_top_component_mm", 12.0)),
        bottom_clearance_mm=float(d.get("bottom_clearance_mm", 3.0)),
        wall_thickness_mm=float(d.get("wall_thickness_mm", 2.0)),
        process=str(d.get("process", "fdm")),
        enable_snap_fit=bool(d.get("enable_snap_fit", True)),
        enable_hex_vents=bool(d.get("enable_hex_vents", True)),
        enable_anti_fool_key=bool(d.get("enable_anti_fool_key", True)),
        mounting_holes_mm=list(d.get("mounting_holes_mm") or []),
        side_ports_mm=list(d.get("side_ports_mm") or []),
        top_cutouts_mm=list(d.get("top_cutouts_mm") or []),
        extra_xy_clearance_mm=float(d.get("extra_xy_clearance_mm", 0.0)),
    )


def run_autopilot(
    eprj3_path: str | Path,
    out_dir: str | Path | None = None,
    *,
    process: str = "fdm",
    board_step_path: str | Path | None = None,
    full_colored_step: bool = False,
    strict_models: bool = False,
    conformal: bool = True,
    auto_ports: bool = True,
    wall_thickness_mm: float = 2.0,
    bottom_clearance_mm: float = 3.0,
    height_override_path: str | Path | None = None,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    """Execute the full v2.0 Autopilot ECAD-MCAD compiler workflow in 1 single call."""
    t0 = time.perf_counter()
    proj_path = Path(eprj3_path)
    proc_key = str(process or "fdm").lower().strip()
    if proc_key not in PROCESS_PRESETS:
        proc_key = "fdm"

    out_root = Path(out_dir) if out_dir else (proj_path.parent / f"shell2eprj_autopilot_{proc_key}")
    out_root.mkdir(parents=True, exist_ok=True)
    enc_dir = out_root / "enclosure"

    ctx = _prepare_board_context(
        eprj3_path,
        out_root,
        process=proc_key,
        board_step_path=board_step_path,
        strict_models=strict_models,
        auto_ports=auto_ports,
        wall_thickness_mm=wall_thickness_mm,
        bottom_clearance_mm=bottom_clearance_mm,
        height_override_path=height_override_path,
        exe_path=exe_path,
    )
    if not ctx.get("ok"):
        elapsed = time.perf_counter() - t0
        receipt = _compact_receipt(
            status="BLOCKED_EXPORT_FAILED",
            board_name=ctx["proj_name"],
            process=ctx["proc_key"],
            elapsed_s=elapsed,
            metrics={"components": len(ctx["comps_meta"])},
            blockers=[f"导出整板 STEP 失败: {ctx['export_error']}"],
            next_action="请检查嘉立创 EDA 路径或通过 --board-step 传入已有整板 STEP。",
            paths={"out_dir": str(out_root)},
        )
        (out_root / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
        return receipt

    proj_name = ctx["proj_name"]
    preset = ctx["preset"]
    epcb = ctx["epcb"]
    step_p = ctx["step_p"]
    comps_meta = ctx["comps_meta"]
    pcb_thickness = ctx["pcb_thickness"]
    mounting_holes = ctx["mounting_holes"]
    effective_outline = ctx["effective_outline"]
    grouped = ctx["grouped"]
    cov_raw = ctx["cov_raw"]
    sem_cov = ctx["sem_cov"]
    ports_info = ctx["ports_info"]

    (out_root / "semantic_coverage.json").write_text(json.dumps(sem_cov, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_root / "detected_ports.json").write_text(json.dumps(ports_info, ensure_ascii=False, indent=2), encoding="utf-8")

    # Load previous quote (for WP8 ECO cost delta) and existing shell.lock.json (for WP5 lock preservation)
    prev_quote_path = out_root / "dfam_quote.json"
    prev_quote = None
    if prev_quote_path.is_file():
        try:
            prev_quote = json.loads(prev_quote_path.read_text(encoding="utf-8"))
        except Exception:
            prev_quote = None

    lock_path = out_root / "shell.lock.json"
    existing_lock = ShellLockFile.load(lock_path) if lock_path.is_file() else None
    cur_snap = build_board_snapshot(epcb, grouped_components=grouped, pcb_thickness_mm=pcb_thickness)

    eco_diff_res = None
    reuse_base = False
    active_side_ports = copy.deepcopy(ports_info.get("side_ports") or [])
    active_top_cutouts = copy.deepcopy(ports_info.get("top_cutouts") or [])

    if existing_lock is not None and existing_lock.snapshot is not None:
        eco_diff_res = compute_semantic_diff(existing_lock.snapshot, cur_snap)
        reuse_base = not bool(eco_diff_res.get("requires_base_shell_rebuild"))
        # Preserve any MCAD-locked port params from previous lock!
        for i, sp in enumerate(active_side_ports):
            fid = f"port:{sp.get('designator')}"
            lnode = existing_lock.features.get(fid)
            if lnode is not None and (lnode.locked or lnode.owner == "MCAD"):
                merged_sp = dict(sp)
                merged_sp.update(lnode.params)
                active_side_ports[i] = merged_sp

    # 6. WP3 + WP6 Conformal Shell Generation + Deterministic ECIP Self-Healing if any clash!
    base_spec_dict: dict[str, Any] = {
        "outline_points_mm": effective_outline,
        "pcb_thickness_mm": pcb_thickness,
        "max_top_component_mm": ctx["max_top_comp"],
        "bottom_clearance_mm": ctx["bot_clr"],
        "wall_thickness_mm": float(wall_thickness_mm),
        "process": proc_key,
        "enable_snap_fit": True,
        "enable_hex_vents": True,
        "enable_anti_fool_key": True,
        "mounting_holes_mm": list(mounting_holes),
        "side_ports_mm": active_side_ports,
        "top_cutouts_mm": active_top_cutouts,
        "extra_xy_clearance_mm": ctx["extra_xy"],
    }

    last_holder: dict[str, Any] = {}

    def _eval_once(spec_d: dict[str, Any]) -> dict[str, Any]:
        s_res = generate_conformal_enclosure(
            _spec_from_dict(spec_d),
            enc_dir,
            board_step_path=step_p,
            full_colored_step=full_colored_step,
            eco_cache_dir=enc_dir / ".eco_brep_cache",
            reuse_base_brep=reuse_base,
        )
        a_res = check_3d_interferences(
            step_p,
            components_meta=comps_meta,
            shell_step_path=Path(s_res["assembly_step"]),
            pcb_thickness_mm=pcb_thickness,
        )
        cur_ports_info = {
            "side_ports": spec_d.get("side_ports_mm") or [],
            "top_cutouts": spec_d.get("top_cutouts_mm") or [],
        }
        m_res = _optional_mating_check(cur_ports_info, s_res, grouped, float(s_res["wall_thickness_mm"]))
        last_holder["shell_res"] = s_res
        last_holder["audit_res"] = a_res
        last_holder["mating_res"] = m_res
        last_holder["spec_dict"] = spec_d
        return {
            "audit_res": a_res,
            "shell_res": s_res,
            "ports_info": cur_ports_info,
            "mating_res": m_res,
            "mounting_holes_mm": spec_d.get("mounting_holes_mm") or [],
            "outline_mm": effective_outline,
        }

    heal_res = run_heal_loop(_eval_once, base_spec_dict, max_iters=3, out_dir=out_root)
    shell_res = last_holder["shell_res"]
    audit_res = last_holder["audit_res"]
    auto_retry_used = bool(heal_res.get("applied_patches"))

    # WP7 Dynamic Mating-Stroke & Cable Bend-Radius Envelopes (reuse latest post-heal evaluation!)
    final_spec_d = last_holder["spec_dict"]
    final_ports_info = {
        "side_ports": final_spec_d.get("side_ports_mm") or [],
        "top_cutouts": final_spec_d.get("top_cutouts_mm") or [],
    }
    mating_res = last_holder.get("mating_res")
    if mating_res is None:
        mating_res = _optional_mating_check(final_ports_info, shell_res, grouped, float(shell_res["wall_thickness_mm"]))
    mating_clashes = int((mating_res or {}).get("collision_count") or 0)
    if mating_res is not None:
        (out_root / "mating_envelopes.json").write_text(json.dumps(mating_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # WP8 Mesh DfAM + JLCPCB 2026 Live Pricing Estimator (optional if module present)
    dfam_quote_res = _optional_dfam_quote(shell_res, proc_key, previous_quote=prev_quote)
    if dfam_quote_res is not None:
        prev_quote_path.write_text(json.dumps(dfam_quote_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # WP5 Write / update shell.lock.json (preserving any existing MCAD locks + exact base_spec for bit-exact .brep cache!)
    proposed_nodes = build_feature_nodes(
        shell_res,
        final_ports_info,
        final_spec_d.get("mounting_holes_mm") or [],
        effective_outline,
    )
    for pn in proposed_nodes:
        if pn.id == "shell_body":
            pn.params["base_spec"] = {
                "outline_points_mm": [[round(float(p[0]), 4), round(float(p[1]), 4)] for p in final_spec_d["outline_points_mm"]],
                "pcb_thickness_mm": float(final_spec_d["pcb_thickness_mm"]),
                "max_top_component_mm": float(final_spec_d["max_top_component_mm"]),
                "bottom_clearance_mm": float(final_spec_d["bottom_clearance_mm"]),
                "wall_thickness_mm": float(final_spec_d["wall_thickness_mm"]),
                "process": str(final_spec_d["process"]),
                "enable_snap_fit": bool(final_spec_d["enable_snap_fit"]),
                "enable_hex_vents": bool(final_spec_d["enable_hex_vents"]),
                "enable_anti_fool_key": bool(final_spec_d["enable_anti_fool_key"]),
                "extra_xy_clearance_mm": float(final_spec_d["extra_xy_clearance_mm"]),
            }
            pn.source_hash = pn.compute_hash()
            break
    if existing_lock is not None:
        for pn in proposed_nodes:
            old = existing_lock.features.get(pn.id)
            if old is not None and (old.locked or old.owner == "MCAD"):
                pn.owner = old.owner
                pn.locked = old.locked
                pn.note = old.note
        new_lock = ShellLockFile.from_nodes(cur_snap, proposed_nodes)
        new_lock.history = list(existing_lock.history)
    else:
        new_lock = ShellLockFile.from_nodes(cur_snap, proposed_nodes)
    new_lock.save(lock_path)

    # 7. Write JLCEDA Native 3D Shell (.epcb2) without touching any copper traces!
    native_saved = False
    try:
        if hasattr(epcb, "upsert_native_shell_mm"):
            z_b = shell_res["z_bounds_mm"]
            total_shell_h = max(8.0, float(z_b["top_outer"]) - float(z_b["bottom_outer"]))
            bot_h = max(2.5, abs(float(z_b["bottom_outer"])))
            epcb.upsert_native_shell_mm(
                outline_pts_mm=effective_outline,
                shell_height_mm=round(total_shell_h, 2),
                bottom_height_mm=round(bot_h, 2),
                thickness_mm=float(shell_res["wall_thickness_mm"]),
                pcb_thickness_mm=pcb_thickness,
                clearance_mm=round(float(preset["xy_fit_clearance_mm"]), 2),
            )
            epcb.save()
            native_saved = True
    except Exception:
        native_saved = False

    # 8. WP3 Fastener BOM CSV
    bom = compute_fastener_bom(
        mounting_holes,
        pcb_thickness_mm=pcb_thickness,
        bottom_clearance_mm=ctx["bot_clr"],
        wall_thickness_mm=shell_res["wall_thickness_mm"],
        process=proc_key,
    )
    bom_csv = write_fastener_bom_csv(bom, out_root / "fastener_bom.csv")

    # 9. Red/Yellow/Green Preorder Card PNG
    card_payload = {
        "status": "PASS"
        if (
            audit_res["shell_collision_count"] == 0
            and audit_res["substrate_collision_count"] == 0
            and mating_clashes == 0
            and sem_cov["semantic_gate_pass"]
        )
        else "BLOCKED",
        "project_name": f"{proj_name} ({proc_key.upper()} · {shell_res['shell_shape_kind']})",
        "coverage": {
            **cov_raw,
            "coverage_ratio": sem_cov["effective_coverage_ratio"],
            "effective_covered_count": sem_cov["mapped_count"] + sem_cov["overridden_count"] + sem_cov["inferred_count"],
            "total_components": sem_cov["physical_components"],
            "incomplete": not sem_cov["semantic_gate_pass"],
        },
        "shell_collision_count": audit_res["shell_collision_count"],
        "substrate_collision_count": audit_res["substrate_collision_count"],
        "mating_collision_count": mating_clashes,
        "total_collision_volume_mm3": audit_res["total_interference_volume_mm3"],
        "final_collision_volume_mm3": audit_res["total_interference_volume_mm3"],
        "shell_collisions": audit_res["shell_collisions"],
    }
    card_res = render_preorder_card(card_payload, out_dir=out_root, project_name=f"{proj_name}_autopilot")

    # 10. WP4 + WP7 Offline Interactive 3D HTML Report
    html_3d_path = out_root / f"{proj_name}_autopilot_3d.html"
    try:
        html_payload: dict[str, Any] = {
            "board_outline_mm": effective_outline,
            "constraints": {"pcb_thickness_mm": pcb_thickness},
            "industrial_enclosure": {"bbox_mm": shell_res["bbox_mm"]},
            "final_interference_check": audit_res,
            "coverage": {
                **cov_raw,
                "coverage_ratio": sem_cov["effective_coverage_ratio"],
                "incomplete": not sem_cov["semantic_gate_pass"],
            },
        }
        if mating_res is not None:
            html_payload["mating_envelopes"] = mating_res
        if dfam_quote_res is not None:
            html_payload["dfam_quote"] = dfam_quote_res
        generate_3d_html_report(
            html_payload,
            html_3d_path,
            title=f"Shell2Eprj v2.0 Autopilot · {proj_name} ({proc_key.upper()} · {shell_res['shell_shape_kind']})",
        )
    except Exception:
        html_3d_path = None

    # 11. Build strict <2KB compact AI receipt.json + full verbose detail file
    blockers: list[str] = []
    for blk in sem_cov.get("high_risk_blockers") or []:
        blockers.append(f"HIGH_RISK_NO_3D:{blk['designator']}({blk['footprint']})")
    for blk in sem_cov.get("unknown_blockers") or []:
        blockers.append(f"UNKNOWN_NO_3D:{blk['designator']}({blk['footprint']})")
    for col in audit_res.get("shell_collisions") or []:
        blockers.append(f"CLASH:{col['designator']}({col['intersection_volume_mm3']}mm3)")
    if mating_clashes > 0:
        mc_items = (mating_res or {}).get("mating_collisions") or (mating_res or {}).get("collisions") or []
        if mc_items:
            for mc in mc_items:
                des_m = mc.get("designator") or mc.get("port") or "?"
                vol_m = mc.get("intersection_volume_mm3", mc.get("volume_mm3", "?"))
                blockers.append(f"MATING_CLASH:{des_m}({vol_m}mm3)")
        else:
            blockers.append(f"MATING_CLASH:count({mating_clashes})")

    zero_shell_clash = (audit_res["shell_collision_count"] == 0 and audit_res["substrate_collision_count"] == 0)
    zero_clash = (zero_shell_clash and mating_clashes == 0)
    lite_hint = (
        "（大板彩色装配 STEP 已精简为板框厚板，如需全量器件实模请加 --full）"
        if shell_res.get("colored_step_mode") == "lite_envelope"
        else ""
    )
    if zero_clash and not blockers:
        status = "PASS"
        next_act = f"零干涉且无高危缺模与插拔阻断，可直接将 3MF 拖入切片软件打印或将彩色装配 STEP 导入 SolidWorks 复核。{lite_hint}"
    elif zero_clash and blockers:
        status = "PASS_SHELL_WITH_HIGH_RISK_MODEL_BLOCKERS"
        next_act = f"外壳 3D 干涉与插拔包络均已归零，但存在 {len(blockers)} 颗高危缺模器件（{', '.join(blockers[:3])}），请补充 3D 模型或 height_override 后复跑。{lite_hint}"
    elif not zero_shell_clash:
        status = "BLOCKED_CLASH"
        next_act = "仍存在外壳干涉，请调用 heal 工具或查看 HTML 剖面报告调整外壳净高/开窗。"
    else:
        status = "BLOCKED_MATING_CLASH"
        next_act = f"外壳静态干涉为 0，但检测到 {mating_clashes} 处插拔/线缆包络撞壳，请扩大侧壁开窗或检查接口避让后再复跑。"

    z_b = shell_res["z_bounds_mm"]
    inferred_clearances: list[float] = []
    for ov in (sem_cov.get("synthetic_height_overrides") or {}).values():
        h_mm = float(ov.get("height_mm") or 0.0)
        if int(ov.get("layer_id") or 1) == 2:
            inferred_clearances.append(abs(float(z_b["bottom_inner"])) - h_mm)
        else:
            inferred_clearances.append(float(z_b["top_inner"]) - (pcb_thickness + h_mm))
    inferred_min_clr = round(min(inferred_clearances), 2) if inferred_clearances else None
    unres_ports = [f"{u['designator']}({u['reason']})" for u in (ports_info.get("port_candidates_unresolved") or [])[:6]]

    elapsed = time.perf_counter() - t0
    full_detail = {
        "status": status,
        "elapsed_s": round(elapsed, 2),
        "process": proc_key,
        "shell": shell_res,
        "ports": ports_info,
        "semantic_coverage": sem_cov,
        "interference": {
            "shell_collision_count": audit_res["shell_collision_count"],
            "substrate_collision_count": audit_res["substrate_collision_count"],
            "total_interference_volume_mm3": audit_res["total_interference_volume_mm3"],
            "shell_collisions": audit_res["shell_collisions"],
        },
        "ecip_heal": heal_res,
        "eco_diff": eco_diff_res,
        "mating_envelopes": mating_res,
        "dfam_quote": dfam_quote_res,
        "shell_lock_json": str(lock_path),
        "native_saved": native_saved,
        "auto_retry_used": auto_retry_used,
        "fastener_bom": bom,
        "preorder_card": card_res.get("png"),
        "html_3d": str(html_3d_path) if html_3d_path else None,
    }
    (out_root / "autopilot_full_report.json").write_text(json.dumps(full_detail, ensure_ascii=False, indent=2), encoding="utf-8")

    metrics: dict[str, Any] = {
        "parts": len(comps_meta),
        "shape": shell_res["shell_shape_kind"],
        "raw_cov_pct": sem_cov["raw_coverage_pct"],
        "eff_cov_pct": sem_cov["effective_coverage_pct"],
        "exact_none": sem_cov["exact_none_count"],
        "inferred": sem_cov["inferred_count"],
        "inferred_min_clr_mm": inferred_min_clr,
        "ports_carved": len(shell_res["carved_side_ports"]),
        "top_holes": len(shell_res["carved_top_cutouts"]),
        "port_candidates_unresolved": unres_ports,
        "colored_step_mode": shell_res.get("colored_step_mode", "full_pcb"),
        "clashes": audit_res["shell_collision_count"],
        "vol_mm3": audit_res["total_interference_volume_mm3"],
        "manifold_3mf": bool(shell_res["print_pack_3mf"]["all_manifold"]),
        "native_saved": native_saved,
    }
    if mating_res is not None:
        metrics["mating_clashes"] = int(mating_res.get("collision_count", 0))
    if dfam_quote_res is not None:
        q = dfam_quote_res.get("quote") or dfam_quote_res
        metrics["dfam_risk"] = q.get("dfam_risk")
        metrics["quote_cny"] = q.get("unit_price_cny", q.get("total_price_cny"))
        if dfam_quote_res.get("eco_cost_delta_cny") is not None:
            metrics["eco_delta_cny"] = dfam_quote_res["eco_cost_delta_cny"]

    receipt = _compact_receipt(
        status=status,
        board_name=proj_name,
        process=proc_key,
        elapsed_s=elapsed,
        metrics=metrics,
        blockers=blockers,
        next_action=next_act,
        paths={
            "assembly_step": shell_res["assembly_step"],
            "colored_sw_step": shell_res.get("colored_assembly_step"),
            "print_pack_3mf": shell_res["print_pack_3mf"]["path"],
            "fastener_bom_csv": str(bom_csv),
            "preorder_card_png": card_res.get("png"),
            "html_3d": str(html_3d_path) if html_3d_path else None,
            "lock_json": str(lock_path),
        },
    )
    receipt_path = out_root / "receipt.json"
    receipt_text = json.dumps(receipt, ensure_ascii=False, separators=(",", ":"))
    receipt_path.write_text(receipt_text, encoding="utf-8")
    receipt["receipt_path"] = str(receipt_path)
    receipt["receipt_bytes"] = len(receipt_text.encode("utf-8"))
    return receipt


def run_eco_update(
    eprj3_path: str | Path,
    out_dir: str | Path,
    *,
    process: str = "fdm",
    board_step_path: str | Path | None = None,
    lock_path: str | Path | None = None,
    decisions: dict[str, str] | None = None,
    lock_features: list[str] | None = None,
    unlock_features: list[str] | None = None,
    lock_note: str = "MCAD manual lock",
    full_export: bool = False,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    """WP5 Incremental ECO Update & MCAD Ownership Arbitration Compiler."""
    t0 = time.perf_counter()
    proj_path = Path(eprj3_path)
    proj_name = proj_path.stem
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    enc_dir = out_root / "enclosure"
    lp = Path(lock_path) if lock_path else (out_root / "shell.lock.json")

    if not lp.is_file():
        base_receipt = run_autopilot(
            eprj3_path,
            out_dir=out_root,
            process=process,
            board_step_path=board_step_path,
            exe_path=exe_path,
        )
        return {
            "schema": "shell2eprj.eco.v1",
            "status": "INITIALIZED_LOCK",
            "board": proj_name,
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "lock_path": str(lp),
            "baseline_receipt": base_receipt,
        }

    lock_file = ShellLockFile.load(lp)

    # Apply explicit MCAD lock / unlock actions first
    lock_changed = False
    for fid in lock_features or []:
        if lock_file.lock_feature(fid, owner="MCAD", note=lock_note):
            lock_changed = True
    for fid in unlock_features or []:
        if lock_file.unlock_feature(fid):
            lock_changed = True
    if lock_changed:
        lock_file.save(lp)

    # Load current .epcb2 (fast, milliseconds) and compute 5-class semantic ECO diff!
    epcb = EpcbDocument.load(_resolve_epcb2(proj_path))
    prev_snap = lock_file.snapshot or {}
    # Reuse cached heights from previous snapshot if board_step is not re-analyzed
    prev_comps = prev_snap.get("components") or {}
    cur_snap = build_board_snapshot(epcb, pcb_thickness_mm=float(prev_snap.get("pcb_thickness_mm", 1.6)))
    for des, cinfo in cur_snap["components"].items():
        if cinfo.get("height_mm", 0.0) == 0.0 and des in prev_comps:
            cinfo["height_mm"] = prev_comps[des].get("height_mm", 0.0)
            if cinfo.get("bbox_mm") is None and prev_comps[des].get("bbox_mm"):
                dx = cinfo["x_mm"] - prev_comps[des].get("x_mm", 0.0)
                dy = cinfo["y_mm"] - prev_comps[des].get("y_mm", 0.0)
                pbb = prev_comps[des]["bbox_mm"]
                cinfo["bbox_mm"] = {
                    "min_x": round(pbb["min_x"] + dx, 3),
                    "max_x": round(pbb["max_x"] + dx, 3),
                    "min_y": round(pbb["min_y"] + dy, 3),
                    "max_y": round(pbb["max_y"] + dy, 3),
                    "min_z": pbb["min_z"],
                    "max_z": pbb["max_z"],
                }

    eco_diff = compute_semantic_diff(prev_snap, cur_snap)
    move_map = {m["designator"]: (m["dx_mm"], m["dy_mm"]) for m in eco_diff.get("Move") or []}
    del_set = set(eco_diff.get("Delete") or [])

    # Build proposed FeatureNodes from current lock + semantic deltas
    proposed_nodes: list[FeatureNode] = []
    for fid, old_node in lock_file.features.items():
        des = old_node.source_designator or (fid.split(":", 1)[1] if fid.startswith(("port:", "top:")) else None)
        if des and des in del_set:
            continue
        pn = FeatureNode.from_dict(old_node.to_dict())
        pn.owner = "ECAD"
        pn.locked = False
        if des and des in move_map:
            dx, dy = move_map[des]
            if pn.kind == "side_port" and isinstance(pn.params.get("anchor_xy_mm"), list) and len(pn.params["anchor_xy_mm"]) >= 2:
                pn.params["anchor_xy_mm"] = [
                    round(float(pn.params["anchor_xy_mm"][0]) + dx, 3),
                    round(float(pn.params["anchor_xy_mm"][1]) + dy, 3),
                ]
            elif pn.kind == "top_cutout" and isinstance(pn.params.get("center_xy_mm"), list) and len(pn.params["center_xy_mm"]) >= 2:
                pn.params["center_xy_mm"] = [
                    round(float(pn.params["center_xy_mm"][0]) + dx, 3),
                    round(float(pn.params["center_xy_mm"][1]) + dy, 3),
                ]
            pn.source_hash = pn.compute_hash()
        elif fid == "shell_body" and eco_diff["requires_base_shell_rebuild"]:
            pn.params["outline_mm"] = cur_snap.get("outline_mm")
            pn.source_hash = pn.compute_hash()
        proposed_nodes.append(pn)

    arb = arbitrate_eco(lock_file, eco_diff, proposed_nodes)
    resolved = resolve_arbitration(arb, lock_file, decisions=decisions, after_snapshot=cur_snap)
    merged_nodes = resolved["merged_nodes"]
    next_lock: ShellLockFile = resolved["lock_file"]

    # Reconstruct ConformalEnclosureSpec strictly from merged arbitrated nodes (bit-exact base_spec -> .brep cache hit!)
    body_node = next((n for n in merged_nodes if n.id == "shell_body"), None)
    body_p = body_node.params if body_node else {}
    bspec = body_p.get("base_spec") if isinstance(body_p.get("base_spec"), dict) else None
    side_ports = [dict(n.params) for n in merged_nodes if n.kind == "side_port"]
    top_cutouts = [dict(n.params) for n in merged_nodes if n.kind == "top_cutout"]
    holes = [dict(n.params) for n in merged_nodes if n.kind == "mounting_boss"]
    if bspec is not None and not eco_diff["requires_base_shell_rebuild"]:
        proc_key = str(bspec.get("process") or process or "fdm").lower().strip()
        spec = ConformalEnclosureSpec(
            outline_points_mm=[tuple(p) for p in bspec["outline_points_mm"]],
            pcb_thickness_mm=float(bspec["pcb_thickness_mm"]),
            max_top_component_mm=float(bspec["max_top_component_mm"]),
            bottom_clearance_mm=float(bspec["bottom_clearance_mm"]),
            wall_thickness_mm=float(bspec["wall_thickness_mm"]),
            process=proc_key,
            enable_snap_fit=bool(bspec.get("enable_snap_fit", True)),
            enable_hex_vents=bool(bspec.get("enable_hex_vents", True)),
            enable_anti_fool_key=bool(bspec.get("enable_anti_fool_key", True)),
            mounting_holes_mm=holes,
            side_ports_mm=side_ports,
            top_cutouts_mm=top_cutouts,
            extra_xy_clearance_mm=float(bspec.get("extra_xy_clearance_mm", 0.0)),
        )
    else:
        z_b = body_p.get("z_bounds_mm") or {}
        pcb_t = float(cur_snap.get("pcb_thickness_mm", 1.6))
        wall_t = float(body_p.get("wall_thickness_mm") or 2.0)
        max_top = max(4.0, float(z_b.get("top_inner", pcb_t + 12.0)) - pcb_t - 1.2)
        bot_clr = max(2.0, abs(float(z_b.get("bottom_inner", -3.0))))
        outline_pts = [tuple(p) for p in (body_p.get("outline_mm") or cur_snap.get("outline_mm") or [])]
        proc_key = str(body_p.get("process") or process or "fdm").lower().strip()
        extra_xy = float((bspec or {}).get("extra_xy_clearance_mm", 0.0))
        spec = ConformalEnclosureSpec(
            outline_points_mm=outline_pts,
            pcb_thickness_mm=pcb_t,
            max_top_component_mm=max_top,
            bottom_clearance_mm=bot_clr,
            wall_thickness_mm=wall_t,
            process=proc_key,
            enable_snap_fit=True,
            enable_hex_vents=any(n.kind == "vent_grid" for n in merged_nodes),
            enable_anti_fool_key=any(n.kind == "anti_fool_key" for n in merged_nodes),
            mounting_holes_mm=holes,
            side_ports_mm=side_ports,
            top_cutouts_mm=top_cutouts,
            extra_xy_clearance_mm=extra_xy,
        )

    shell_res = generate_conformal_enclosure(
        spec,
        enc_dir,
        board_step_path=Path(board_step_path) if board_step_path else None,
        eco_cache_dir=enc_dir / ".eco_brep_cache",
        reuse_base_brep=(not eco_diff["requires_base_shell_rebuild"]),
        fast_incremental_export=(not full_export),
    )

    # WP8 ECO Cost Delta if dfam_quote is present
    prev_quote_path = out_root / "dfam_quote.json"
    prev_quote = json.loads(prev_quote_path.read_text(encoding="utf-8")) if prev_quote_path.is_file() else None
    dfam_quote_res = _optional_dfam_quote(shell_res, proc_key, previous_quote=prev_quote)
    if dfam_quote_res is not None:
        prev_quote_path.write_text(json.dumps(dfam_quote_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # Persist lock file & ECO audit trail (ready for Git commit)
    next_lock.save(lp)
    (out_root / "eco_diff.json").write_text(json.dumps(eco_diff, ensure_ascii=False, indent=2), encoding="utf-8")
    arb_serializable = {
        k: v for k, v in arb.items() if k != "items"
    }
    arb_serializable["items"] = [
        {k: (v.to_dict() if isinstance(v, FeatureNode) else v) for k, v in it.items()}
        for it in arb["items"]
    ]
    (out_root / "eco_arbitration.json").write_text(json.dumps(arb_serializable, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_root / "eco_changelog.json").write_text(json.dumps(next_lock.history, ensure_ascii=False, indent=2), encoding="utf-8")

    elapsed = time.perf_counter() - t0
    pending = list(arb.get("decisions_pending") or [])
    unresolved_pending = [fid for fid in pending if not (decisions and fid in decisions)]
    status = "PENDING_MCAD_APPROVAL" if unresolved_pending else "ECO_APPLIED"

    metrics: dict[str, Any] = {
        "affected": len(eco_diff.get("affected_designators") or []),
        "requires_base_rebuild": bool(eco_diff.get("requires_base_shell_rebuild")),
        "fallback_reasons": list(eco_diff.get("fallback_reasons") or []),
        "base_brep_hit": bool((shell_res.get("eco_incremental") or {}).get("base_brep_hit")),
        "geometry_rebuild_ms": (shell_res.get("eco_incremental") or {}).get("geometry_rebuild_ms"),
        "reused_halves": (shell_res.get("eco_incremental") or {}).get("reused_halves"),
        "carved_halves": (shell_res.get("eco_incremental") or {}).get("carved_halves"),
        "arbitration": summarize_arbitration(arb),
    }
    if dfam_quote_res is not None:
        q = dfam_quote_res.get("quote") or dfam_quote_res
        metrics["dfam_risk"] = q.get("dfam_risk")
        metrics["quote_cny"] = q.get("unit_price_cny", q.get("total_price_cny"))
        metrics["eco_cost_delta_cny"] = dfam_quote_res.get("eco_cost_delta_cny")

    receipt = _compact_receipt(
        status=status,
        board_name=proj_name,
        process=proc_key,
        elapsed_s=elapsed,
        metrics=metrics,
        blockers=[f"MCAD_LOCKED:{fid}" for fid in unresolved_pending],
        next_action=(
            f"存在 {len(unresolved_pending)} 项 MCAD 锁定特征待审批，已保护原参数未覆盖；可用 --accept/--reject 仲裁。"
            if unresolved_pending
            else "增量 ECO 已编译完成并更新 shell.lock.json，可直接 git commit 追溯。"
        ),
        paths={
            "assembly_step": shell_res["assembly_step"],
            "print_pack_3mf": shell_res["print_pack_3mf"]["path"],
            "lock_json": str(lp),
        },
        schema="shell2eprj.eco.v1",
    )
    receipt["receipt_bytes"] = len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return receipt


def heal_enclosure(
    eprj3_path: str | Path,
    out_dir: str | Path | None = None,
    *,
    process: str = "fdm",
    board_step_path: str | Path | None = None,
    selected_patch_ids: list[str] | None = None,
    allow_pcb_move: bool = False,
    max_iters: int = 3,
    initial_spec_overrides: dict[str, Any] | None = None,
    include_mating_check: bool = True,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    """WP6 ECIP Self-Healing MCP/CLI Entrypoint (<=3 iterations, <2KB receipt, replayable heal_trace.json)."""
    proj_path = Path(eprj3_path)
    proc_key = str(process or "fdm").lower().strip()
    if proc_key not in PROCESS_PRESETS:
        proc_key = "fdm"
    out_root = Path(out_dir) if out_dir else (proj_path.parent / f"shell2eprj_heal_{proc_key}")
    out_root.mkdir(parents=True, exist_ok=True)
    enc_dir = out_root / "enclosure"

    ctx = _prepare_board_context(
        eprj3_path,
        out_root,
        process=proc_key,
        board_step_path=board_step_path,
        exe_path=exe_path,
    )
    if not ctx.get("ok"):
        return {
            "schema": "shell2eprj.heal.v1",
            "status": "BLOCKED_EXPORT_FAILED",
            "healed": False,
            "error": ctx.get("export_error"),
        }

    spec_dict: dict[str, Any] = {
        "outline_points_mm": ctx["effective_outline"],
        "pcb_thickness_mm": ctx["pcb_thickness"],
        "max_top_component_mm": ctx["max_top_comp"],
        "bottom_clearance_mm": ctx["bot_clr"],
        "wall_thickness_mm": ctx["wall_thickness_mm"],
        "process": proc_key,
        "enable_snap_fit": True,
        "enable_hex_vents": True,
        "enable_anti_fool_key": True,
        "mounting_holes_mm": list(ctx["mounting_holes"]),
        "side_ports_mm": copy.deepcopy(ctx["ports_info"].get("side_ports") or []),
        "top_cutouts_mm": copy.deepcopy(ctx["ports_info"].get("top_cutouts") or []),
        "extra_xy_clearance_mm": ctx["extra_xy"],
    }
    if initial_spec_overrides:
        for k, v in initial_spec_overrides.items():
            spec_dict[k] = copy.deepcopy(v)

    last_shell: dict[str, Any] = {}

    def _eval(cur_spec: dict[str, Any]) -> dict[str, Any]:
        s_res = generate_conformal_enclosure(
            _spec_from_dict(cur_spec),
            enc_dir,
            board_step_path=ctx["step_p"],
            eco_cache_dir=enc_dir / ".eco_brep_cache",
            reuse_base_brep=True,
            fast_incremental_export=True,
        )
        a_res = check_3d_interferences(
            ctx["step_p"],
            components_meta=ctx["comps_meta"],
            shell_step_path=Path(s_res["assembly_step"]),
            pcb_thickness_mm=ctx["pcb_thickness"],
        )
        m_res = None
        if include_mating_check:
            m_res = _optional_mating_check(
                {"side_ports": cur_spec.get("side_ports_mm") or [], "top_cutouts": cur_spec.get("top_cutouts_mm") or []},
                s_res,
                ctx["grouped"],
                float(s_res["wall_thickness_mm"]),
            )
        last_shell["res"] = s_res
        return {
            "audit_res": a_res,
            "shell_res": s_res,
            "ports_info": {"side_ports": cur_spec.get("side_ports_mm") or [], "top_cutouts": cur_spec.get("top_cutouts_mm") or []},
            "mating_res": m_res,
            "mounting_holes_mm": cur_spec.get("mounting_holes_mm") or [],
            "outline_mm": ctx["effective_outline"],
        }

    receipt = run_heal_loop(
        _eval,
        spec_dict,
        max_iters=max_iters,
        selected_patch_ids=selected_patch_ids,
        allow_pcb_move=allow_pcb_move,
        out_dir=out_root,
    )
    if last_shell.get("res"):
        receipt["assembly_step"] = last_shell["res"]["assembly_step"]
        # Re-check <2KB ceiling after adding assembly_step
        while len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) >= 2000:
            if receipt.get("applied_patches"):
                receipt["applied_patches"] = receipt["applied_patches"][:-1]
            else:
                receipt.pop("assembly_step", None)
                break
        receipt["receipt_bytes"] = len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return receipt


def design_enclosure(
    eprj3_path: str,
    out_dir: str | None = None,
    process: str = "fdm",
    board_step_path: str | None = None,
) -> dict[str, Any]:
    """Minimal <=4-argument MCP facade for Chinese & global LLMs (returns <2KB receipt)."""
    return run_autopilot(
        eprj3_path=eprj3_path,
        out_dir=out_dir,
        process=process,
        board_step_path=board_step_path,
    )
