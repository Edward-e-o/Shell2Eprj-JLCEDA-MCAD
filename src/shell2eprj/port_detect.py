"""WP3: Automatic board-edge side-wall port & top button/LED cutout detection.

Identifies external-facing connectors, screw terminals, USB/Type-C ports, switches,
antennas, and SD/SIM slots near or overhanging the PCB perimeter, projects their 3D
cross-section onto the corresponding enclosure side wall along the outward normal,
and applies real process-specific clearance offsets (FDM / SLA / CNC).
"""
from __future__ import annotations

import math
import re
from typing import Any

__all__ = [
    "is_circular_outline",
    "detect_edge_ports_and_top_features",
]

_SIDE_PORT_FP_RE = re.compile(
    r"(?:"
    r"USB|TYPE[-_ ]?C|MICRO[-_ ]?USB|MINI[-_ ]?USB|HDMI|RJ45|ETHERNET|"
    r"SIM|TF[-_ ]?CARD|SD[-_ ]?CARD|MICROSD|CARD[-_ ]?SLOT|"
    r"TERM(?:INAL)?|SCREW[-_ ]?TERM|XT30|XT60|XT90|DC[-_ ]?JACK|BARREL|"
    r"PH2\.?0|XH2\.?54|GH1\.?25|SH1\.?0|ZH1\.?5|JST|MOLEX|FPC|FFC|"
    r"SMA[-_ ]?(?:EDGE|CONN|JACK)|IPEX|U\.?FL|ANTENNA|"
    r"SW[-_ ]?(?:SLIDE|TOGGLE|SIDE)|SLIDE[-_ ]?SWITCH|AUDIO[-_ ]?JACK|TRS|"
    r"CONN[-_ ]?(?:SMD|TH)?|HDR|HEADER|PIN[-_ ]?HDR|2\.54|5\.08|SM\d+B|B\d+B-|S\d+B-|"
    r"KEY[-_ ]?SMD|BUTTON|(?<![A-Z])(?:XH|PH|SH|GH)[-_ ]?\d"
    r")",
    re.IGNORECASE,
)
_SIDE_PORT_DES_RE = re.compile(
    r"^(?:USB\w*|USBC\w*|CN\d+|CON\d+|J\d+|JACK\d*|HDMI\d*|ETH\d*|RJ\d*|SD\d*|TF\d*|DC\d*|ANT\d*|PWR\d*)$",
    re.IGNORECASE,
)
_TOP_BUTTON_RE = re.compile(r"(?:^SW\d+$|^KEY\d+$|^BTN\d+$|TACT|PUSH[-_ ]?BUTTON|SW[-_ ]?(?:SMD|TH))", re.IGNORECASE)
_TOP_LED_RE = re.compile(r"(?:^LED\d+$|^D_LED|LED[-_ ]?SMD)", re.IGNORECASE)


def _clean_outline(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for x, y in pts:
        p = (float(x), float(y))
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    # Enforce CCW winding
    if len(out) >= 3:
        area2 = sum(
            out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1]
            for i in range(len(out))
        )
        if area2 < 0:
            out.reverse()
    return out


def is_circular_outline(outline_pts: list[tuple[float, float]]) -> tuple[bool, tuple[float, float], float]:
    """Detect whether a 2D PCB outline polygon represents a circle / near-circular disc.

    Returns ``(is_circle, (cx, cy), radius_mm)``.
    """
    pts = _clean_outline(outline_pts)
    if len(pts) < 10:
        return False, (0.0, 0.0), 0.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    w = max(xs) - min(xs)
    h = max(ys) - min(ys)
    if w < 5.0 or h < 5.0:
        return False, (0.0, 0.0), 0.0
    aspect = w / h
    if not (0.88 <= aspect <= 1.14):
        return False, (0.0, 0.0), 0.0
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    radii = [math.hypot(x - cx, y - cy) for x, y in pts]
    r_mean = sum(radii) / len(radii)
    if r_mean < 3.0:
        return False, (0.0, 0.0), 0.0
    # Circular disc: area / bbox_area sits near pi/4 (~0.785), whereas rounded squares sit > 0.90!
    poly_area = 0.5 * abs(
        sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    )
    fill_ratio = poly_area / max(1e-6, w * h)
    if not (0.65 <= fill_ratio <= 0.88):
        return False, (cx, cy), r_mean
    # Vertices mostly sit near r_mean (allowing small edge notches / mounting ears / connector tabs)
    within = sum(1 for r in radii if abs(r - r_mean) / r_mean <= 0.16)
    if within / len(radii) >= 0.72:
        return True, (cx, cy), max(radii)
    return False, (cx, cy), r_mean


def _point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, tuple[float, float], tuple[float, float]]:
    """Return (dist, closest_pt, outward_unit_normal) for a CCW polygon edge A->B."""
    dx, dy = bx - ax, by - ay
    seg_len2 = dx * dx + dy * dy
    if seg_len2 < 1e-12:
        return math.hypot(px - ax, py - ay), (ax, ay), (1.0, 0.0)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len2))
    qx, qy = ax + t * dx, ay + t * dy
    # For CCW polygon, outward normal of edge (dx, dy) is (dy, -dx) / len
    seg_len = math.sqrt(seg_len2)
    nx, ny = dy / seg_len, -dx / seg_len
    return math.hypot(px - qx, py - qy), (qx, qy), (nx, ny)


def _bbox_nearest_boundary(
    cb: dict[str, float],
    pts: list[tuple[float, float]],
    circular: bool,
    circ_center: tuple[float, float],
    circ_radius: float,
) -> tuple[float, tuple[float, float], tuple[float, float], float]:
    """Compute signed distance from component 3D AABB to board perimeter (<= 0 means overhanging),
    closest wall anchor point, outward unit normal (nx, ny), and projected tangent width."""
    cx = 0.5 * (cb["min_x"] + cb["max_x"])
    cy = 0.5 * (cb["min_y"] + cb["max_y"])
    bw = cb["max_x"] - cb["min_x"]
    bh = cb["max_y"] - cb["min_y"]

    if circular:
        ocx, ocy = circ_center
        vx, vy = cx - ocx, cy - ocy
        vlen = math.hypot(vx, vy)
        if vlen < 1e-6:
            nx, ny = 1.0, 0.0
        else:
            nx, ny = vx / vlen, vy / vlen
        # Project all 4 corners onto radial normal to find outermost radial reach
        corners = [
            (cb["min_x"], cb["min_y"]),
            (cb["max_x"], cb["min_y"]),
            (cb["max_x"], cb["max_y"]),
            (cb["min_x"], cb["max_y"]),
        ]
        max_proj_r = max((x - ocx) * nx + (y - ocy) * ny for x, y in corners)
        tx, ty = -ny, nx
        t_vals = [(x - ocx) * tx + (y - ocy) * ty for x, y in corners]
        t_span = max(t_vals) - min(t_vals)
        t_mid = 0.5 * (min(t_vals) + max(t_vals))
        dist_to_edge = circ_radius - max_proj_r
        anchor = (ocx + circ_radius * nx + t_mid * tx, ocy + circ_radius * ny + t_mid * ty)
        return dist_to_edge, anchor, (nx, ny), t_span

    # Polygon outline: check every edge
    n = len(pts)
    best_dist = 1e9
    best_anchor = (cx, cy)
    best_norm = (1.0, 0.0)
    best_span = max(bw, bh)
    corners = [
        (cb["min_x"], cb["min_y"]),
        (cb["max_x"], cb["min_y"]),
        (cb["max_x"], cb["max_y"]),
        (cb["min_x"], cb["max_y"]),
    ]
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        if math.hypot(bx - ax, by - ay) < 0.5:
            continue
        # Outward normal of edge i
        d_c, q_c, (nx, ny) = _point_to_segment_dist(cx, cy, ax, ay, bx, by)
        # Signed distance of outermost corner toward this edge along outward normal
        # Plane value of edge: ax*nx + ay*ny
        edge_p = ax * nx + ay * ny
        max_corner_p = max(x * nx + y * ny for x, y in corners)
        # Check tangential overlap with edge segment
        tx, ty = -ny, nx
        e_t0, e_t1 = sorted((ax * tx + ay * ty, bx * tx + by * ty))
        c_t0 = min(x * tx + y * ty for x, y in corners)
        c_t1 = max(x * tx + y * ty for x, y in corners)
        if c_t1 < e_t0 - 2.0 or c_t0 > e_t1 + 2.0:
            continue
        signed_gap = edge_p - max_corner_p  # <= 0 means overhanging past this edge!
        if abs(signed_gap) < abs(best_dist) or (signed_gap < 0 and best_dist >= 0):
            if signed_gap <= d_c + 1.0:
                best_dist = signed_gap
                best_anchor = q_c
                best_norm = (nx, ny)
                best_span = max(1.0, c_t1 - c_t0)

    return best_dist, best_anchor, best_norm, best_span


_EDGE_PAD_RE = re.compile(
    r"(?:SDPAD|SOLDEERPAD|SOLDER[-_ ]?PAD|TEST[-_ ]?POINT|WIRE[-_ ]?PAD|^(?:PVDD|VBAT|BAT|GND|VCC|5V|\+5V|3V3|\+3\.3V|PWM|DIO|CLK|SWD|TX|RX|OUT[A-C]|TH)$)",
    re.IGNORECASE,
)


def _min_template_port_height_mm(blob: str) -> float:
    """Realistic minimum side-wall port cutout height (mm) for standard connectors even when STEP is thin."""
    u = blob.upper()
    if "5.08" in u or "SCREW" in u or "TERM" in u or "XT60" in u or "XT30" in u:
        return 8.5
    if "2.54" in u or "PIN-HDR" in u or "PIN_HDR" in u or "HEADER" in u or "HDR" in u:
        return 6.0
    if "USB" in u or "TYPE-C" in u or "TYPE_C" in u:
        return 3.4
    if re.search(r"(?:JST|SM\d+B|B\d+B-|S\d+B-|CONN|PH2|XH2|GH1|SH1|ZH1|MOLEX|FPC)", u):
        return 3.6
    if re.search(r"(?:KEY|SW|BUTTON|SLIDE)", u):
        return 2.6
    return 2.2


def detect_edge_ports_and_top_features(
    outline_points_mm: list[tuple[float, float]],
    grouped_components: dict[str, dict[str, Any]],
    components_meta: list[dict[str, Any]] | None = None,
    *,
    pcb_thickness_mm: float = 1.6,
    edge_threshold_mm: float = 3.0,
    base_clearance_mm: float = 0.5,
    process_tolerance_mm: float = 0.25,
    include_top_features: bool = True,
) -> dict[str, Any]:
    """Detect side-wall port cutouts, top-lid button/LED holes, and unresolved edge wire/pad candidates."""
    pts = _clean_outline(outline_points_mm)
    circular, circ_center, circ_radius = is_circular_outline(pts)
    meta_map = {str(m.get("designator") or "").strip(): m for m in (components_meta or []) if m.get("designator")}

    total_clr = float(base_clearance_mm) + float(process_tolerance_mm)
    side_ports: list[dict[str, Any]] = []
    top_cutouts: list[dict[str, Any]] = []
    unresolved_edge: list[dict[str, Any]] = []

    for des, info in grouped_components.items():
        cb = info.get("bbox") or {}
        if not cb or "min_x" not in cb:
            continue
        meta = meta_map.get(des) or {}
        fp = str(meta.get("footprint_name") or meta.get("footprint") or "").strip()
        name = str(meta.get("name") or meta.get("value") or "").strip()
        blob = f"{des} {fp} {name}"

        comp_h = float(cb["max_z"]) - float(cb["min_z"])
        above_pcb = float(cb["max_z"]) - pcb_thickness_mm
        is_semantic_port = bool(_SIDE_PORT_FP_RE.search(blob) or _SIDE_PORT_DES_RE.match(des))
        is_button = bool(_TOP_BUTTON_RE.search(blob))
        is_led = bool(_TOP_LED_RE.search(blob))

        dist_edge, anchor, (nx, ny), t_span = _bbox_nearest_boundary(cb, pts, circular, circ_center, circ_radius)

        # Geometry-first + template-backed side-wall port rule:
        #   1) Semantic connector/header/terminal/USB/side-button within edge_threshold_mm (<=3.0mm) & protruding above PCB, OR
        #   2) Any tall protruding edge body (dist_edge <= 3.0mm, above_pcb >= 2.2mm, footprint >= 3.5mm) regardless of designator!
        bw = float(cb["max_x"]) - float(cb["min_x"])
        bh = float(cb["max_y"]) - float(cb["min_y"])
        is_geom_edge_port = (dist_edge <= edge_threshold_mm) and (above_pcb >= 2.2) and (max(bw, bh) >= 3.5)
        is_sem_edge_port = is_semantic_port and (dist_edge <= edge_threshold_mm) and (above_pcb > 0.35 or comp_h >= 0.6)

        if is_sem_edge_port or is_geom_edge_port:
            min_tpl_h = _min_template_port_height_mm(blob) if is_sem_edge_port else 2.2
            cut_w = round(max(2.6, t_span + 2.0 * total_clr), 3)
            z0 = max(pcb_thickness_mm - 0.3, float(cb["min_z"]) - total_clr)
            z1_geom = float(cb["max_z"]) + total_clr
            cut_h = round(max(min_tpl_h, z1_geom - z0), 3)
            side_ports.append(
                {
                    "designator": des,
                    "footprint": fp,
                    "kind": "semantic_port" if is_sem_edge_port else "geometry_edge_port",
                    "edge_distance_mm": round(dist_edge, 3),
                    "anchor_xy_mm": [round(anchor[0], 3), round(anchor[1], 3)],
                    "outward_normal": [round(nx, 4), round(ny, 4)],
                    "width_mm": cut_w,
                    "height_mm": cut_h,
                    "z_min_mm": round(z0, 3),
                    "z_max_mm": round(z0 + cut_h, 3),
                    "corner_fillet_mm": 0.5,
                    "applied_clearance_mm": round(total_clr, 3),
                    "comp_bbox_mm": cb,
                }
            )
            continue

        # Record borderline semantic ports sitting slightly inward (3.0..6.0mm) so we never silently drop them
        if is_semantic_port and edge_threshold_mm < dist_edge <= 6.0:
            unresolved_edge.append(
                {
                    "designator": des,
                    "footprint": fp,
                    "edge_distance_mm": round(dist_edge, 2),
                    "reason": "inward_connector_confirm_cutout",
                }
            )

        if include_top_features and above_pcb >= 0.4:
            cx = 0.5 * (float(cb["min_x"]) + float(cb["max_x"]))
            cy = 0.5 * (float(cb["min_y"]) + float(cb["max_y"]))
            if is_button:
                dia = round(max(3.2, min(bw, bh) + 2.0 * process_tolerance_mm + 0.6), 3)
                top_cutouts.append(
                    {
                        "designator": des,
                        "footprint": fp,
                        "kind": "button_aperture",
                        "center_xy_mm": [round(cx, 3), round(cy, 3)],
                        "diameter_mm": dia,
                        "applied_tolerance_mm": round(process_tolerance_mm, 3),
                    }
                )
            elif is_led:
                dia = round(2.2 + 2.0 * process_tolerance_mm, 3)
                top_cutouts.append(
                    {
                        "designator": des,
                        "footprint": fp,
                        "kind": "led_lightpipe_hole",
                        "center_xy_mm": [round(cx, 3), round(cy, 3)],
                        "diameter_mm": dia,
                        "applied_tolerance_mm": round(process_tolerance_mm, 3),
                    }
                )

    # Also scan .epcb2 metadata for edge wire/solder pads lacking 3D solids (e.g. BLDC ESC PVDD/GND/OUTA pads)
    seen_unres = {u["designator"] for u in unresolved_edge}
    for m in components_meta or []:
        des = str(m.get("designator") or "").strip()
        if not des or des in grouped_components or des in seen_unres:
            continue
        fp = str(m.get("footprint_name") or m.get("footprint") or "").strip()
        if not (_EDGE_PAD_RE.search(des) or _EDGE_PAD_RE.search(fp) or _SIDE_PORT_FP_RE.search(f"{des} {fp}")):
            continue
        mx = float(m.get("x_mm") or 0.0)
        my = float(m.get("y_mm") or 0.0)
        pad_box = {"min_x": mx - 0.5, "max_x": mx + 0.5, "min_y": my - 0.5, "max_y": my + 0.5}
        d_edge, _, _, _ = _bbox_nearest_boundary(pad_box, pts, circular, circ_center, circ_radius)
        if d_edge <= 3.5:
            seen_unres.add(des)
            unresolved_edge.append(
                {
                    "designator": des,
                    "footprint": fp,
                    "edge_distance_mm": round(d_edge, 2),
                    "reason": "edge_wire_or_solder_pad_no_3d",
                }
            )

    # Merge closely overlapping side ports on the same wall face so adjacent CN1+CN2 form 1 clean slot!
    merged_ports = _merge_adjacent_ports(side_ports)
    return {
        "outline_is_circular": circular,
        "outline_center_mm": [round(circ_center[0], 3), round(circ_center[1], 3)] if circular else None,
        "outline_radius_mm": round(circ_radius, 3) if circular else None,
        "raw_port_count": len(side_ports),
        "merged_port_count": len(merged_ports),
        "side_ports": merged_ports,
        "raw_side_ports": side_ports,
        "top_cutouts": top_cutouts,
        "port_candidates_unresolved": unresolved_edge,
    }


def _merge_adjacent_ports(ports: list[dict[str, Any]], gap_mm: float = 1.6) -> list[dict[str, Any]]:
    """Merge adjacent side-wall ports with parallel normals into single clean combined cutouts."""
    if len(ports) <= 1:
        return list(ports)
    used = [False] * len(ports)
    merged: list[dict[str, Any]] = []
    for i, p in enumerate(ports):
        if used[i]:
            continue
        used[i] = True
        group = [p]
        nx, ny = p["outward_normal"]
        tx, ty = -ny, nx
        changed = True
        while changed:
            changed = False
            # Compute current tangent & Z interval of group
            t_mins, t_maxs = [], []
            for g in group:
                ax, ay = g["anchor_xy_mm"]
                tc = ax * tx + ay * ty
                t_mins.append(tc - 0.5 * g["width_mm"])
                t_maxs.append(tc + 0.5 * g["width_mm"])
            gt0, gt1 = min(t_mins), max(t_maxs)
            gz0 = min(g["z_min_mm"] for g in group)
            gz1 = max(g["z_max_mm"] for g in group)
            for j, q in enumerate(ports):
                if used[j]:
                    continue
                qnx, qny = q["outward_normal"]
                if nx * qnx + ny * qny < 0.94:  # within ~20 deg
                    continue
                qax, qay = q["anchor_xy_mm"]
                qtc = qax * tx + qay * ty
                qt0, qt1 = qtc - 0.5 * q["width_mm"], qtc + 0.5 * q["width_mm"]
                if qt0 <= gt1 + gap_mm and qt1 >= gt0 - gap_mm and q["z_min_mm"] <= gz1 + 2.0 and q["z_max_mm"] >= gz0 - 2.0:
                    used[j] = True
                    group.append(q)
                    changed = True

        if len(group) == 1:
            merged.append(group[0])
        else:
            # Combine group into 1 unified cutout
            ax0, ay0 = group[0]["anchor_xy_mm"]
            n_val = sum(g["anchor_xy_mm"][0] * nx + g["anchor_xy_mm"][1] * ny for g in group) / len(group)
            t_mins = [g["anchor_xy_mm"][0] * tx + g["anchor_xy_mm"][1] * ty - 0.5 * g["width_mm"] for g in group]
            t_maxs = [g["anchor_xy_mm"][0] * tx + g["anchor_xy_mm"][1] * ty + 0.5 * g["width_mm"] for g in group]
            gt0, gt1 = min(t_mins), max(t_maxs)
            gt_mid = 0.5 * (gt0 + gt1)
            gz0 = min(g["z_min_mm"] for g in group)
            gz1 = max(g["z_max_mm"] for g in group)
            merged.append(
                {
                    "designator": "+".join(g["designator"] for g in group),
                    "designators": [g["designator"] for g in group],
                    "footprint": "+".join(filter(None, (g["footprint"] for g in group))),
                    "kind": "merged_port_slot",
                    "edge_distance_mm": min(g["edge_distance_mm"] for g in group),
                    "anchor_xy_mm": [round(n_val * nx + gt_mid * tx, 3), round(n_val * ny + gt_mid * ty, 3)],
                    "outward_normal": [round(nx, 4), round(ny, 4)],
                    "width_mm": round(gt1 - gt0, 3),
                    "height_mm": round(gz1 - gz0, 3),
                    "z_min_mm": round(gz0, 3),
                    "z_max_mm": round(gz1, 3),
                    "corner_fillet_mm": 0.5,
                    "applied_clearance_mm": max(g["applied_clearance_mm"] for g in group),
                }
            )
    return merged
