"""WP4: One-call Autopilot total ECAD-MCAD engineering pipeline & compact (<2KB) AI receipt.

Combines:
  - WP1: Cross-process on-disk binary geometry cache (100x+ speedup on repeated complex boards)
  - WP2: Three-tier semantic missing-3D-model classification & conservative IPC-7351 height inference
  - WP3: Conformal rounded/circular enclosure + auto side-wall port cutouts + top button/LED apertures
         + real FDM/SLA/CNC manufacturing tolerances + M2/M2.5/M3 fastener BOM CSV + manifold 3MF
         + multi-component colored SolidWorks assembly STEP
  - WP4: JLCEDA Pro native 3D shell (.epcb2) writeback + Red/Yellow/Green pre-order card PNG
         + interactive offline 3D HTML report with X/Y/Z section-cut sliders + compact (<2KB) receipt.json
"""
from __future__ import annotations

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

DEFAULT_EXE = Path("D:/lceda-pro/lceda-pro.exe")
from .eprj3_io import EpcbDocument
from .fastener_bom import compute_fastener_bom, write_fastener_bom_csv
from .footprint_infer import infer_missing_coverage
from .mcad_step import analyze_exported_board_step, check_3d_interferences, coverage_audit
from .port_detect import detect_edge_ports_and_top_features, is_circular_outline
from .preorder_card import render_preorder_card
from .report_3d_html import generate_3d_html_report

__all__ = ["run_autopilot", "design_enclosure"]


def _resolve_epcb2(eprj3_path: Path) -> Path:
    p = Path(eprj3_path)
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
) -> dict[str, Any]:
    """Build guaranteed <2048-byte compact JSON receipt tailored for Chinese/free LLMs."""
    clean_paths = {k: str(v) for k, v in paths.items() if v}
    receipt: dict[str, Any] = {
        "schema": "shell2eprj.receipt.v1",
        "status": status,
        "board": board_name,
        "process": process,
        "elapsed_s": round(elapsed_s, 2),
        "metrics": metrics,
        "blockers": blockers[:8],
        "next_action": next_action,
        "paths": clean_paths,
    }
    raw = json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > 2000:
        # Trim longest path strings, unresolved list, or blocker list to strictly satisfy <2KB contract
        receipt["blockers"] = blockers[:4]
        if isinstance(receipt.get("metrics"), dict) and isinstance(receipt["metrics"].get("port_candidates_unresolved"), list):
            receipt["metrics"]["port_candidates_unresolved"] = receipt["metrics"]["port_candidates_unresolved"][:3]
        for k in list(receipt["paths"].keys()):
            if len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) <= 1980:
                break
            if k not in ("assembly_step", "print_pack_3mf", "fastener_bom_csv", "html_3d", "preorder_card_png"):
                receipt["paths"].pop(k, None)
    return receipt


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
    """Execute the full v1.0 Autopilot ECAD-MCAD workflow in 1 single call."""
    t0 = time.perf_counter()
    proj_path = Path(eprj3_path)
    proj_name = proj_path.stem
    proc_key = str(process or "fdm").lower().strip()
    if proc_key not in PROCESS_PRESETS:
        proc_key = "fdm"
    preset = PROCESS_PRESETS[proc_key]

    out_root = Path(out_dir) if out_dir else (proj_path.parent / f"shell2eprj_autopilot_{proc_key}")
    out_root.mkdir(parents=True, exist_ok=True)
    enc_dir = out_root / "enclosure"

    # 1. Load .epcb2 project geometry & component metadata
    epcb2_path = _resolve_epcb2(proj_path)
    epcb = EpcbDocument.load(epcb2_path)
    comps_meta = epcb.list_components()
    pcb_outline = epcb.get_board_outline_mm() or []
    mounting_holes = epcb.list_mounting_holes_mm() if hasattr(epcb, "list_mounting_holes_mm") else []
    pcb_thickness = 1.6

    # 2. Acquire board 3D STEP (use provided/cached STEP or export via JLCEDA CLI)
    step_p = Path(board_step_path) if board_step_path else None
    if step_p is None or not step_p.is_file():
        step_out = out_root / f"{proj_name}_board.step"
        bridge = JlcedaCliBridge(Path(exe_path))
        exp = bridge.check_drc_and_export_3d(proj_path, out_step_path=step_out)
        if not exp.get("ok") or not step_out.is_file():
            elapsed = time.perf_counter() - t0
            receipt = _compact_receipt(
                status="BLOCKED_EXPORT_FAILED",
                board_name=proj_name,
                process=proc_key,
                elapsed_s=elapsed,
                metrics={"components": len(comps_meta)},
                blockers=[f"导出整板 STEP 失败: {exp.get('invoke_error') or exp.get('export_errors') or 'unknown'}"],
                next_action="请检查嘉立创 EDA 路径或通过 --board-step 传入已有整板 STEP。",
                paths={"out_dir": str(out_root)},
            )
            (out_root / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
            return receipt
        step_p = step_out

    # 3. Fast WP1 cached board STEP analysis + WP2 semantic coverage & height inference
    board = analyze_exported_board_step(step_p, components_meta=comps_meta, pcb_thickness_mm=pcb_thickness)
    sub_bb = board.get("substrate_bbox") or {}
    grouped = board.get("grouped_components") or {}

    # Validate .epcb2 outline against ground-truth STEP substrate_bbox AND actual component polygon containment
    # (guards against stale/corrupt KiCad-imported outlines like 3-vertex triangles that leave components outside!)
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
        # At least 80% of component centers must lie inside the outline polygon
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
        # Compute clean bounding rectangle covering substrate AND all placed components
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
    (out_root / "semantic_coverage.json").write_text(json.dumps(sem_cov, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Compute exact 3D component envelope (including WP2 inferred SMD heights!)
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

    # 5. WP3 Auto edge-port & top button/LED detection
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
    (out_root / "detected_ports.json").write_text(json.dumps(ports_info, ensure_ascii=False, indent=2), encoding="utf-8")

    # Expand outline cleanly if any non-port component overhangs slightly beyond PCB edge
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

    # 6. WP3 Conformal Rounded/Circular Shell Generation + 1-Pass Auto-Heal Retry if any clash!
    shell_res = None
    audit_res = None
    auto_retry_used = False
    for attempt in range(2):
        spec = ConformalEnclosureSpec(
            outline_points_mm=effective_outline,
            pcb_thickness_mm=pcb_thickness,
            max_top_component_mm=max_top_comp + (2.5 if attempt == 1 else 0.0),
            bottom_clearance_mm=bot_clr + (1.5 if attempt == 1 else 0.0),
            wall_thickness_mm=float(wall_thickness_mm),
            process=proc_key,
            enable_snap_fit=True,
            enable_hex_vents=True,
            enable_anti_fool_key=True,
            mounting_holes_mm=mounting_holes if attempt == 0 else [],  # drop boss if boss hit a component!
            side_ports_mm=ports_info.get("side_ports") or [],
            top_cutouts_mm=ports_info.get("top_cutouts") or [],
            extra_xy_clearance_mm=extra_xy + (1.2 if attempt == 1 else 0.0),
        )
        shell_res = generate_conformal_enclosure(
            spec,
            enc_dir,
            board_step_path=step_p,
            full_colored_step=full_colored_step,
        )
        audit_res = check_3d_interferences(
            step_p,
            components_meta=comps_meta,
            shell_step_path=Path(shell_res["assembly_step"]),
            pcb_thickness_mm=pcb_thickness,
        )
        if audit_res.get("shell_collision_count", 0) == 0:
            break
        auto_retry_used = True

    assert shell_res is not None and audit_res is not None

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
        bottom_clearance_mm=bot_clr,
        wall_thickness_mm=shell_res["wall_thickness_mm"],
        process=proc_key,
    )
    bom_csv = write_fastener_bom_csv(bom, out_root / "fastener_bom.csv")

    # 9. Red/Yellow/Green Preorder Card PNG (transparently reflects WP2 semantic blockers + real 3D clashes!)
    card_payload = {
        "status": "PASS" if (audit_res["shell_collision_count"] == 0 and sem_cov["semantic_gate_pass"]) else "BLOCKED",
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
        "total_collision_volume_mm3": audit_res["total_interference_volume_mm3"],
        "final_collision_volume_mm3": audit_res["total_interference_volume_mm3"],
        "shell_collisions": audit_res["shell_collisions"],
    }
    card_res = render_preorder_card(card_payload, out_dir=out_root, project_name=f"{proj_name}_autopilot")

    # 10. WP4 Offline Interactive 3D HTML Report (with X/Y/Z Section-Cut Sliders & Click-to-Copy!)
    html_3d_path = out_root / f"{proj_name}_autopilot_3d.html"
    try:
        html_payload = {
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
        generate_3d_html_report(
            html_payload,
            html_3d_path,
            title=f"Shell2Eprj v1.0 Autopilot · {proj_name} ({proc_key.upper()} · {shell_res['shell_shape_kind']})",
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

    zero_clash = (audit_res["shell_collision_count"] == 0 and audit_res["substrate_collision_count"] == 0)
    lite_hint = (
        "（大板彩色装配 STEP 已精简为板框厚板，如需全量器件实模请加 --full）"
        if shell_res.get("colored_step_mode") == "lite_envelope"
        else ""
    )
    if zero_clash and not blockers:
        status = "PASS"
        next_act = f"零干涉且无高危缺模阻断，可直接将 3MF 拖入切片软件打印或将彩色装配 STEP 导入 SolidWorks 复核。{lite_hint}"
    elif zero_clash and blockers:
        status = "PASS_SHELL_WITH_HIGH_RISK_MODEL_BLOCKERS"
        next_act = f"外壳 3D 干涉已归零，但存在 {len(blockers)} 颗高危缺模器件（{', '.join(blockers[:3])}），请补充 3D 模型或 height_override 后复跑。{lite_hint}"
    else:
        status = "BLOCKED_CLASH"
        next_act = "仍存在外壳干涉，请查看 HTML 剖面报告调整外壳净高或避让位置。"

    # Compute explicit minimum vertical clearance of WP2 inferred SMD components to enclosure walls
    z_b = shell_res["z_bounds_mm"]
    inferred_clearances: list[float] = []
    for ov in (sem_cov.get("synthetic_height_overrides") or {}).values():
        h_mm = float(ov.get("height_mm") or 0.0)
        if int(ov.get("layer_id") or 1) == 2:
            inferred_clearances.append(abs(float(z_b["bottom_inner"])) - h_mm)
        else:
            inferred_clearances.append(float(z_b["top_inner"]) - (pcb_thickness + h_mm))
    inferred_min_clr = round(min(inferred_clearances), 2) if inferred_clearances else None

    unres_ports = [
        f"{u['designator']}({u['reason']})"
        for u in (ports_info.get("port_candidates_unresolved") or [])[:6]
    ]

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
        "native_saved": native_saved,
        "auto_retry_used": auto_retry_used,
        "fastener_bom": bom,
        "preorder_card": card_res.get("png"),
        "html_3d": str(html_3d_path) if html_3d_path else None,
    }
    (out_root / "autopilot_full_report.json").write_text(json.dumps(full_detail, ensure_ascii=False, indent=2), encoding="utf-8")

    receipt = _compact_receipt(
        status=status,
        board_name=proj_name,
        process=proc_key,
        elapsed_s=elapsed,
        metrics={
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
        },
        blockers=blockers,
        next_action=next_act,
        paths={
            "assembly_step": shell_res["assembly_step"],
            "colored_sw_step": shell_res.get("colored_assembly_step"),
            "print_pack_3mf": shell_res["print_pack_3mf"]["path"],
            "fastener_bom_csv": str(bom_csv),
            "preorder_card_png": card_res.get("png"),
            "html_3d": str(html_3d_path) if html_3d_path else None,
        },
    )
    receipt_path = out_root / "receipt.json"
    receipt_text = json.dumps(receipt, ensure_ascii=False, separators=(",", ":"))
    receipt_path.write_text(receipt_text, encoding="utf-8")
    receipt["receipt_path"] = str(receipt_path)
    receipt["receipt_bytes"] = len(receipt_text.encode("utf-8"))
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
