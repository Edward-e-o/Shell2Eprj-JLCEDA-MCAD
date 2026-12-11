"""Side-wall opening reverse mapping from MCAD shell STEP to JLCEDA PCB Document layer.

Implements Opus 5.5 P0-2:
  1. Detect through-cutouts / port windows on the four vertical walls of a shell STEP.
  2. Export structured ``openings.json`` with opening center, width, height, edge & normal.
  3. Pair board-edge interface components (USB, switches, connectors) with openings and compute
     signed alignment offsets (mm) within <= 0.05 mm accuracy.
  4. Write clean Document-layer (layerId=12) projection brackets, centerlines & text labels into
     ``.epcb2`` so engineers can verify port alignment directly in JLCEDA Pro.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import build123d as bd


def _solids_of(shape) -> list:
    return [s for s in shape.solids() if getattr(s, "volume", 0.0) >= 0.01]


def _union_solids(solids: list):
    if not solids:
        return None
    acc = solids[0]
    for s in solids[1:]:
        try:
            acc = acc + s
        except Exception:
            acc = bd.Compound(children=[acc, s])
    return acc


def _detect_wall_extents_on_edge(
    shell_solids: list,
    B,
    edge: str,
    probe_depth_mm: float = 3.2,
) -> tuple[float, float, float, float, float] | None:
    """Measure where shell wall material actually exists on a side face.

    Returns (wall_coord, u_min, u_max, z_min, z_max) where u is the tangent axis (Y for left/right,
    X for bottom/top), avoiding false openings outside stepped/L-shaped corners.
    """
    # Slice a thin strip hugging the outer boundary of this edge
    if edge == "left":
        strip = bd.Pos(B.min.X + 0.5 * probe_depth_mm, 0.5 * (B.min.Y + B.max.Y), 0.5 * (B.min.Z + B.max.Z)) * bd.Box(
            probe_depth_mm, max(1.0, B.max.Y - B.min.Y), max(1.0, B.max.Z - B.min.Z)
        )
    elif edge == "right":
        strip = bd.Pos(B.max.X - 0.5 * probe_depth_mm, 0.5 * (B.min.Y + B.max.Y), 0.5 * (B.min.Z + B.max.Z)) * bd.Box(
            probe_depth_mm, max(1.0, B.max.Y - B.min.Y), max(1.0, B.max.Z - B.min.Z)
        )
    elif edge == "bottom":
        strip = bd.Pos(0.5 * (B.min.X + B.max.X), B.min.Y + 0.5 * probe_depth_mm, 0.5 * (B.min.Z + B.max.Z)) * bd.Box(
            max(1.0, B.max.X - B.min.X), probe_depth_mm, max(1.0, B.max.Z - B.min.Z)
        )
    else:  # top
        strip = bd.Pos(0.5 * (B.min.X + B.max.X), B.max.Y - 0.5 * probe_depth_mm, 0.5 * (B.min.Z + B.max.Z)) * bd.Box(
            max(1.0, B.max.X - B.min.X), probe_depth_mm, max(1.0, B.max.Z - B.min.Z)
        )

    us: list[float] = []
    zs: list[float] = []
    for s in shell_solids:
        try:
            inter = strip.intersect(s)
        except Exception:
            continue
        if inter is None:
            continue
        for sub in (inter.solids() if hasattr(inter, "solids") else [inter]):
            if getattr(sub, "volume", 0.0) < 0.05:
                continue
            sb = sub.bounding_box()
            if edge in ("left", "right"):
                us.extend([sb.min.Y, sb.max.Y])
            else:
                us.extend([sb.min.X, sb.max.X])
            zs.extend([sb.min.Z, sb.max.Z])

    if not us or not zs:
        return None
    wall_coord = {
        "left": B.min.X,
        "right": B.max.X,
        "bottom": B.min.Y,
        "top": B.max.Y,
    }[edge]
    return wall_coord, min(us), max(us), min(zs), max(zs)


def extract_side_openings_from_shell_step(
    shell_step_path: Path,
    pcb_mount_z_mm: float = 0.0,
    pcb_thickness_mm: float = 1.6,
    wall_probe_depth_mm: float = 2.6,
    min_width_mm: float = 3.5,
    min_height_mm: float = 1.8,
    out_json_path: Path | None = None,
) -> dict:
    """Extract through-openings (port/switch windows) on the 4 side walls of a shell STEP."""
    shell_step_path = Path(shell_step_path)
    shp = bd.import_step(str(shell_step_path))
    solids = _solids_of(shp)
    if not solids:
        return {"shell_step_path": str(shell_step_path), "opening_count": 0, "openings": []}

    B = shp.bounding_box()
    shell_union = _union_solids(solids)

    normals = {
        "left": [-1.0, 0.0, 0.0],
        "right": [1.0, 0.0, 0.0],
        "bottom": [0.0, -1.0, 0.0],
        "top": [0.0, 1.0, 0.0],
    }

    openings: list[dict] = []
    idx_counter = 0

    for edge in ("left", "right", "bottom", "top"):
        ext = _detect_wall_extents_on_edge(solids, B, edge, probe_depth_mm=wall_probe_depth_mm)
        if ext is None:
            continue
        wall_coord, u_min, u_max, z_min, z_max = ext
        # Inset from wall corners & floor/ceiling chamfers so only genuine side-wall cutouts appear
        u_pad = 2.2
        z_pad = 1.4
        if (u_max - u_min) <= 2.0 * u_pad + min_width_mm:
            continue
        if (z_max - z_min) <= 2.0 * z_pad + min_height_mm:
            continue

        u0, u1 = u_min + u_pad, u_max - u_pad
        z0, z1 = z_min + z_pad, z_max - z_pad
        # Thin sheet near the outer skin of the side wall catches every through-opening cleanly
        skin_t = min(1.4, wall_probe_depth_mm * 0.55)
        skin_offset = 0.25 + 0.5 * skin_t

        if edge == "left":
            probe = bd.Pos(wall_coord + skin_offset, 0.5 * (u0 + u1), 0.5 * (z0 + z1)) * bd.Box(
                skin_t, u1 - u0, z1 - z0
            )
        elif edge == "right":
            probe = bd.Pos(wall_coord - skin_offset, 0.5 * (u0 + u1), 0.5 * (z0 + z1)) * bd.Box(
                skin_t, u1 - u0, z1 - z0
            )
        elif edge == "bottom":
            probe = bd.Pos(0.5 * (u0 + u1), wall_coord + skin_offset, 0.5 * (z0 + z1)) * bd.Box(
                u1 - u0, skin_t, z1 - z0
            )
        else:
            probe = bd.Pos(0.5 * (u0 + u1), wall_coord - skin_offset, 0.5 * (z0 + z1)) * bd.Box(
                u1 - u0, skin_t, z1 - z0
            )

        void = probe
        for s in solids:
            try:
                void = void - s
            except Exception:
                pass

        # Morphological vertical erosion separates real port windows bridged by a thin <=0.5mm clamshell parting seam
        seam_pad = 0.35
        try:
            v_up = void.moved(bd.Location((0.0, 0.0, seam_pad)))
            v_dn = void.moved(bd.Location((0.0, 0.0, -seam_pad)))
            eroded = void & v_up & v_dn
        except Exception:
            eroded = void

        for vs in _solids_of(eroded):
            vb = vs.bounding_box()
            if edge in ("left", "right"):
                w_mm = vb.max.Y - vb.min.Y
                span_lo, span_hi = vb.min.Y, vb.max.Y
                # Recover full un-eroded Z bounds strictly inside this opening's [span_lo, span_hi] window
                col = bd.Pos(0.5 * (vb.min.X + vb.max.X), 0.5 * (span_lo + span_hi), 0.5 * (z0 + z1)) * bd.Box(
                    max(0.5, vb.max.X - vb.min.X), max(0.5, w_mm - 0.1), z1 - z0
                )
            else:
                w_mm = vb.max.X - vb.min.X
                span_lo, span_hi = vb.min.X, vb.max.X
                col = bd.Pos(0.5 * (span_lo + span_hi), 0.5 * (vb.min.Y + vb.max.Y), 0.5 * (z0 + z1)) * bd.Box(
                    max(0.5, w_mm - 0.1), max(0.5, vb.max.Y - vb.min.Y), z1 - z0
                )

            try:
                full_win = void & col
                fw_bb = full_win.bounding_box()
                win_z0, win_z1 = fw_bb.min.Z, fw_bb.max.Z
            except Exception:
                win_z0, win_z1 = vb.min.Z - seam_pad, vb.max.Z + seam_pad

            if edge in ("left", "right"):
                center = [wall_coord, 0.5 * (span_lo + span_hi), 0.5 * (win_z0 + win_z1)]
                touches_u_end = (abs(span_lo - u0) < 0.05) or (abs(span_hi - u1) < 0.05)
            else:
                center = [0.5 * (span_lo + span_hi), wall_coord, 0.5 * (win_z0 + win_z1)]
                touches_u_end = (abs(span_lo - u0) < 0.05) or (abs(span_hi - u1) < 0.05)

            h_mm = win_z1 - win_z0
            if w_mm < min_width_mm or h_mm < min_height_mm:
                continue
            # Reject a stepped recess that eats more than 75% of the entire wall width and touches an end
            if touches_u_end and w_mm > 0.7 * (u1 - u0):
                continue
            # Ensure opening actually overlaps near the PCB vertical band (not purely roof vents)
            if win_z1 < pcb_mount_z_mm - 5.0 or win_z0 > pcb_mount_z_mm + pcb_thickness_mm + 20.0:
                continue

            idx_counter += 1
            oid = f"OPEN_{edge[0].upper()}{idx_counter}"
            openings.append(
                {
                    "id": oid,
                    "edge": edge,
                    "normal": normals[edge],
                    "wall_coord_mm": round(wall_coord, 3),
                    "center_mm": [round(center[0], 3), round(center[1], 3), round(center[2], 3)],
                    "width_mm": round(w_mm, 3),
                    "height_mm": round(h_mm, 3),
                    "span_range_mm": [round(span_lo, 3), round(span_hi, 3)],
                    "z_range_mm": [round(win_z0, 3), round(win_z1, 3)],
                }
            )

    # Sort deterministically by edge and tangent coordinate
    openings.sort(key=lambda o: (o["edge"], o["span_range_mm"][0]))

    result = {
        "shell_step_path": str(shell_step_path),
        "shell_bbox_mm": {
            "min_x": round(B.min.X, 3), "min_y": round(B.min.Y, 3), "min_z": round(B.min.Z, 3),
            "max_x": round(B.max.X, 3), "max_y": round(B.max.Y, 3), "max_z": round(B.max.Z, 3),
        },
        "opening_count": len(openings),
        "openings": openings,
    }
    if out_json_path is not None:
        p = Path(out_json_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        result["openings_json_path"] = str(p)
    return result


def _is_interface_candidate(comp: dict) -> bool:
    des = str(comp.get("designator") or "").upper()
    fp = str(comp.get("footprint_name") or "").upper()
    if any(des.startswith(p) for p in ("USB", "SW", "KEY", "BTN", "J", "CON", "P", "DC")):
        return True
    if any(k in fp for k in ("USB", "TYPE-C", "SW-", "SW_", "SWITCH", "KEY", "CONN", "JACK", "HDR")):
        return True
    return False


def check_opening_alignment(
    openings: list[dict],
    components_meta: list[dict],
    components_3d: dict[str, dict] | None = None,
    board_outline_mm: list[tuple[float, float]] | None = None,
    tolerance_mm: float = 0.2,
    use_3d_center: bool = False,
) -> dict:
    """Pair board-edge interface components with side-wall openings and measure center offset."""
    components_3d = components_3d or {}
    if board_outline_mm:
        bx0 = min(p[0] for p in board_outline_mm)
        bx1 = max(p[0] for p in board_outline_mm)
        by0 = min(p[1] for p in board_outline_mm)
        by1 = max(p[1] for p in board_outline_mm)
    else:
        bx0 = by0 = None
        bx1 = by1 = None

    alignments: list[dict] = []
    for op in openings:
        edge = op["edge"]
        op_u = op["center_mm"][1] if edge in ("left", "right") else op["center_mm"][0]
        wall_c = float(op["wall_coord_mm"])
        half_w = 0.5 * float(op["width_mm"])

        best_comp = None
        best_score = float("inf")
        best_u = 0.0
        best_ref_source = "epcb2_coord"

        # Prefer known interface parts (USB/SW/CONN), fallback to any edge-adjacent part
        candidates = [c for c in components_meta if c.get("designator")]
        iface = [c for c in candidates if _is_interface_candidate(c)]

        for pool in (iface, candidates):
            for c in pool:
                des = str(c["designator"])
                c3d = components_3d.get(des)
                bb = c3d.get("bbox") if isinstance(c3d, dict) else None
                cx_epcb = float(c.get("x_mm", 0.0))
                cy_epcb = float(c.get("y_mm", 0.0))
                if use_3d_center and isinstance(bb, dict):
                    cx = 0.5 * (float(bb["min_x"]) + float(bb["max_x"]))
                    cy = 0.5 * (float(bb["min_y"]) + float(bb["max_y"]))
                    ref_src = "step_3d_bbox_center"
                else:
                    cx, cy = cx_epcb, cy_epcb
                    ref_src = "epcb2_coord"

                if edge == "left":
                    edge_dist = abs((float(bb["min_x"]) if isinstance(bb, dict) else cx) - wall_c)
                    comp_u = cy
                elif edge == "right":
                    edge_dist = abs((float(bb["max_x"]) if isinstance(bb, dict) else cx) - wall_c)
                    comp_u = cy
                elif edge == "bottom":
                    edge_dist = abs((float(bb["min_y"]) if isinstance(bb, dict) else cy) - wall_c)
                    comp_u = cx
                else:
                    edge_dist = abs((float(bb["max_y"]) if isinstance(bb, dict) else cy) - wall_c)
                    comp_u = cx

                # Must sit reasonably close to this side wall and near the opening span
                if edge_dist > 12.0:
                    continue
                du = abs(comp_u - op_u)
                if du > half_w + 8.0:
                    continue
                score = du + 0.25 * edge_dist
                if score < best_score:
                    best_score = score
                    best_comp = c
                    best_u = comp_u
                    best_ref_source = ref_src
            if best_comp is not None:
                break

        if best_comp is not None:
            des = str(best_comp["designator"])
            signed_off = round(best_u - op_u, 4)
            abs_err = round(abs(signed_off), 4)
            aligned = abs_err <= tolerance_mm
            axis_name = "Y" if edge in ("left", "right") else "X"
            kind_tag = "USB窗" if ("USB" in des.upper() or "USB" in str(best_comp.get("footprint_name", "")).upper()) else "侧壁窗"
            annotation = f"{kind_tag}({des})中心 {axis_name}={op_u:.2f}mm ±{tolerance_mm:.1f}mm"
            alignments.append(
                {
                    "opening_id": op["id"],
                    "edge": edge,
                    "opening_center_along_wall_mm": round(op_u, 4),
                    "opening_width_mm": op["width_mm"],
                    "opening_height_mm": op["height_mm"],
                    "paired_designator": des,
                    "component_footprint": best_comp.get("footprint_name", ""),
                    "component_center_along_wall_mm": round(best_u, 4),
                    "reference_source": best_ref_source,
                    "signed_offset_mm": signed_off,
                    "abs_error_mm": abs_err,
                    "tolerance_mm": tolerance_mm,
                    "aligned": aligned,
                    "annotation_text": annotation,
                }
            )
        else:
            axis_name = "Y" if edge in ("left", "right") else "X"
            alignments.append(
                {
                    "opening_id": op["id"],
                    "edge": edge,
                    "opening_center_along_wall_mm": round(op_u, 4),
                    "opening_width_mm": op["width_mm"],
                    "opening_height_mm": op["height_mm"],
                    "paired_designator": None,
                    "signed_offset_mm": None,
                    "abs_error_mm": None,
                    "tolerance_mm": tolerance_mm,
                    "aligned": None,
                    "annotation_text": f"侧壁窗({op['id']})中心 {axis_name}={op_u:.2f}mm ±{tolerance_mm:.1f}mm",
                }
            )

    misaligned = [a for a in alignments if a.get("aligned") is False]
    return {
        "tolerance_mm": tolerance_mm,
        "opening_count": len(openings),
        "paired_count": sum(1 for a in alignments if a.get("paired_designator")),
        "misaligned_count": len(misaligned),
        "all_aligned": len(misaligned) == 0,
        "alignments": alignments,
    }


def write_openings_to_epcb2(
    epcb_doc,
    openings: list[dict],
    alignment_report: dict | None = None,
) -> list[dict]:
    """Project extracted side-wall openings onto the PCB Document layer (layerId=12)."""
    outline = epcb_doc.get_board_outline_mm()
    if not outline:
        return []
    bx0 = min(p[0] for p in outline)
    bx1 = max(p[0] for p in outline)
    by0 = min(p[1] for p in outline)
    by1 = max(p[1] for p in outline)
    edge_coords = {"left": bx0, "right": bx1, "bottom": by0, "top": by1}

    by_id = {
        a["opening_id"]: a
        for a in ((alignment_report or {}).get("alignments") or [])
        if isinstance(a, dict) and a.get("opening_id")
    }
    epcb_doc.clear_opening_annotations()
    written: list[dict] = []
    for op in openings:
        edge = op["edge"]
        if edge not in edge_coords:
            continue
        span_lo, span_hi = float(op["span_range_mm"][0]), float(op["span_range_mm"][1])
        al = by_id.get(op["id"]) or {}
        label = al.get("annotation_text") or f"侧壁窗({op['id']}) ±0.2mm"
        rec = epcb_doc.add_document_opening_annotation_mm(
            opening_id=op["id"],
            edge=edge,
            span_start_mm=span_lo,
            span_end_mm=span_hi,
            edge_coord_mm=edge_coords[edge],
            label_text=label,
        )
        written.append({"opening_id": op["id"], "edge": edge, "label": label, **rec})
    return written
