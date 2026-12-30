"""WP3: Conformal Rounded Industrial Enclosure Generator (Circular & Arbitrary Polygon)
with Real Manufacturing Process Tolerances (FDM / SLA / CNC), Auto Side-Wall Port Cutouts,
Top Button/LED Apertures, Anti-Fooling Alignment Key, Colored SolidWorks Assembly STEP,
and Waterproof Manifold 3MF Print Package.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import build123d as bd

from .port_detect import is_circular_outline

__all__ = [
    "PROCESS_PRESETS",
    "ConformalEnclosureSpec",
    "generate_conformal_enclosure",
    "build_conformal_enclosure",
    "export_manifold_3mf",
]

PROCESS_PRESETS: dict[str, dict[str, Any]] = {
    "fdm": {
        "xy_fit_clearance_mm": 0.55,
        "port_tol_mm": 0.25,
        "snap_tol_mm": 0.25,
        "boss_hole_tol_mm": 0.20,
        "wall_min_mm": 2.0,
        "corner_fillet_mm": 2.5,
        "label": "FDM 3D打印 (0.25mm 几何公差补偿)",
    },
    "sla": {
        "xy_fit_clearance_mm": 0.35,
        "port_tol_mm": 0.15,
        "snap_tol_mm": 0.15,
        "boss_hole_tol_mm": 0.10,
        "wall_min_mm": 1.6,
        "corner_fillet_mm": 2.0,
        "label": "SLA 光固化 (0.15mm 几何公差补偿)",
    },
    "cnc": {
        "xy_fit_clearance_mm": 0.25,
        "port_tol_mm": 0.10,
        "snap_tol_mm": 0.10,
        "boss_hole_tol_mm": 0.05,
        "wall_min_mm": 1.5,
        "corner_fillet_mm": 2.0,
        "label": "CNC 机加工 (0.10mm 几何公差补偿)",
    },
}


@dataclass
class ConformalEnclosureSpec:
    outline_points_mm: list[tuple[float, float]]
    pcb_thickness_mm: float = 1.6
    max_top_component_mm: float = 12.0
    bottom_clearance_mm: float = 3.0
    wall_thickness_mm: float = 2.0
    process: str = "fdm"
    enable_snap_fit: bool = True
    enable_hex_vents: bool = True
    enable_anti_fool_key: bool = True
    mounting_holes_mm: list[dict[str, Any]] = field(default_factory=list)
    side_ports_mm: list[dict[str, Any]] = field(default_factory=list)
    top_cutouts_mm: list[dict[str, Any]] = field(default_factory=list)
    extra_xy_clearance_mm: float = 0.0
    enable_stepped_roof: bool = False
    base_top_component_mm: float | None = None
    tall_zones_mm: tuple[dict[str, Any], ...] = ()
    vent_center_xy_mm: tuple[float, float] | None = None
    intake_louvers_mm: tuple[dict[str, Any], ...] = ()
    tim_pedestals_mm: tuple[dict[str, Any], ...] = ()
    stiffening_ribs_mm: tuple[dict[str, Any], ...] = ()
    u_slot_snap_spec: dict[str, Any] | None = None


def _clean_ccw(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for x, y in points:
        p = (float(x), float(y))
        if not pts or math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-6:
            pts.append(p)
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6:
        pts.pop()
    if len(pts) >= 3:
        area2 = sum(
            pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
            for i in range(len(pts))
        )
        if area2 < 0:
            pts.reverse()
    return pts


def _safe_offset(sketch: Any, amount: float, *, rounded: bool = True):
    kind = bd.Kind.ARC if rounded else bd.Kind.INTERSECTION
    try:
        res = bd.offset(sketch, amount=amount, kind=kind)
        if res is not None and res.faces():
            return res
    except Exception:
        pass
    try:
        res = bd.offset(sketch, amount=amount, kind=bd.Kind.INTERSECTION)
        if res is not None and res.faces():
            return res
    except Exception:
        pass
    return None


def _prism(sketch: Any, z0: float, height: float):
    return bd.extrude(bd.Pos(0, 0, z0) * sketch, amount=height)


def _cyl(x: float, y: float, z0: float, r: float, h: float):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
    return bd.Pos(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)) * bd.Box(
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    )


def _rounded_xy_prism(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    radius: float = 0.0,
):
    xa, xb = min(float(x0), float(x1)), max(float(x0), float(x1))
    ya, yb = min(float(y0), float(y1)), max(float(y0), float(y1))
    za, zb = min(float(z0), float(z1)), max(float(z0), float(z1))
    w = max(0.2, xb - xa)
    h = max(0.2, yb - ya)
    cx, cy = 0.5 * (xa + xb), 0.5 * (ya + yb)
    r_eff = min(max(0.0, float(radius)), 0.45 * min(w, h))
    if r_eff >= 0.15:
        sk = bd.Pos(cx, cy) * bd.RectangleRounded(w, h, radius=r_eff)
    else:
        sk = bd.Pos(cx, cy) * bd.Rectangle(w, h)
    return bd.extrude(bd.Pos(0, 0, za) * sk, amount=max(0.05, zb - za))


def _oriented_rib_prism(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    width_mm: float,
    z0: float,
    z1: float,
):
    dx, dy = float(x1) - float(x0), float(y1) - float(y0)
    seg_len = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dy, dx))
    mx, my = 0.5 * (float(x0) + float(x1)), 0.5 * (float(y0) + float(y1))
    za, zb = min(float(z0), float(z1)), max(float(z0), float(z1))
    hz = max(0.1, zb - za)
    return (
        bd.Pos(mx, my, 0.5 * (za + zb))
        * bd.Rot(0, 0, ang)
        * bd.Box(max(0.4, seg_len), max(0.4, float(width_mm)), hz)
    )


def _point_in_poly_2d(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    n = len(poly)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _point_to_seg_dist_2d(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    l2 = vx * vx + vy * vy
    if l2 <= 1e-12:
        return math.hypot(wx, wy)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / l2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def _poly_edge_distance_2d(px: float, py: float, poly: list[tuple[float, float]]) -> float:
    n = len(poly)
    if n < 2:
        return 0.0
    return min(
        _point_to_seg_dist_2d(px, py, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1])
        for i in range(n)
    )


def _is_single_valid_solid(shape: Any) -> bool:
    try:
        return shape is not None and bool(shape.is_valid) and len(shape.solids()) == 1
    except Exception:
        return False


def _carve_side_port_cutter(port: dict[str, Any], cut_depth_mm: float = 16.0):
    """Build an oriented 3D prism cutter along the port's outward normal (nx, ny) with R0.5 rounded corners."""
    ax, ay = port["anchor_xy_mm"]
    nx, ny = port["outward_normal"]
    w = max(2.0, float(port["width_mm"]))
    h = max(2.0, float(port["height_mm"]))
    z0 = float(port["z_min_mm"])
    zc = z0 + 0.5 * h
    angle_deg = math.degrees(math.atan2(ny, nx))

    # Build cutter centered on anchor along +X (depth), Y (width), Z (height), then rotate around Z!
    # Start slightly inside wall (-2.0mm) and extend outward (+cut_depth_mm) so wall is cleanly pierced.
    bx_len = cut_depth_mm + 2.0
    cutter = bd.Box(bx_len, w, h)
    # Round the 4 perimeter edges parallel to X (the port opening corners!) by R0.5
    r_f = min(float(port.get("corner_fillet_mm", 0.5)), 0.3 * min(w, h))
    if r_f >= 0.15:
        try:
            x_edges = [e for e in cutter.edges() if abs(e.bounding_box().size.X - bx_len) < 1e-3]
            if x_edges:
                cutter = bd.fillet(x_edges, radius=r_f)
        except Exception:
            pass
    # Shift along local +X so it starts at -2.0mm behind anchor and punches outward
    cutter = bd.Pos(0.5 * bx_len - 2.0, 0, 0) * cutter
    cutter = bd.Pos(ax, ay, zc) * bd.Rot(0, 0, angle_deg) * cutter
    return cutter


def _read_binary_stl_triangles(stl_path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]], dict[str, Any]]:
    """Parse binary STL -> deduplicated (vertices, triangles) + exact manifold edge check."""
    data = stl_path.read_bytes()
    if len(data) < 84:
        return [], [], {"manifold": False, "triangles": 0, "open_edges": -1}
    n_tris = struct.unpack_from("<I", data, 80)[0]
    vmap: dict[tuple[int, int, int], int] = {}
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []
    edge_counts: dict[tuple[int, int], int] = {}

    off = 84
    for _ in range(n_tris):
        if off + 50 > len(data):
            break
        # skip normal (12 bytes), read 3 vertices (36 bytes)
        vals = struct.unpack_from("<9f", data, off + 12)
        off += 50
        idxs = []
        for k in range(3):
            vx, vy, vz = vals[k * 3], vals[k * 3 + 1], vals[k * 3 + 2]
            key = (int(round(vx * 10000)), int(round(vy * 10000)), int(round(vz * 10000)))
            vid = vmap.get(key)
            if vid is None:
                vid = len(verts)
                vmap[key] = vid
                verts.append((vx, vy, vz))
            idxs.append(vid)
        a, b, c = idxs
        if a == b or b == c or c == a:
            continue
        tris.append((a, b, c))
        for u, v in ((a, b), (b, c), (c, a)):
            ek = (u, v) if u < v else (v, u)
            edge_counts[ek] = edge_counts.get(ek, 0) + 1

    open_edges = sum(1 for cnt in edge_counts.values() if cnt != 2)
    return verts, tris, {
        "manifold": (len(tris) > 0 and open_edges == 0),
        "triangles": len(tris),
        "vertices": len(verts),
        "open_edges": open_edges,
    }


def export_manifold_3mf(named_stls: list[tuple[str, Path]], out_3mf: Path) -> dict[str, Any]:
    """Package one or more STL meshes into a standard OPC 3MF print package (Bambu Studio / OrcaSlicer ready)
    and return per-part manifold verification statistics."""
    out_3mf = Path(out_3mf)
    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    obj_xml_parts: list[str] = []
    build_items: list[str] = []
    stats: dict[str, Any] = {}
    all_manifold = True

    for oid, (label, stl_p) in enumerate(named_stls, start=1):
        verts, tris, st = _read_binary_stl_triangles(stl_p)
        stats[label] = st
        if not st["manifold"]:
            all_manifold = False
        v_xml = "\n".join(f'          <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}" />' for x, y, z in verts)
        t_xml = "\n".join(f'          <triangle v1="{a}" v2="{b}" v3="{c}" />' for a, b, c in tris)
        obj_xml_parts.append(
            f'    <object id="{oid}" name="{label}" type="model">\n'
            f'      <mesh>\n'
            f'        <vertices>\n{v_xml}\n        </vertices>\n'
            f'        <triangles>\n{t_xml}\n        </triangles>\n'
            f'      </mesh>\n'
            f'    </object>'
        )
        build_items.append(f'    <item objectid="{oid}" />')

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '  <metadata name="Application">Shell2Eprj v1.0 Conformal Enclosure</metadata>\n'
        '  <resources>\n'
        + "\n".join(obj_xml_parts)
        + "\n  </resources>\n"
        '  <build>\n'
        + "\n".join(build_items)
        + "\n  </build>\n"
        '</model>\n'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml" />\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" />\n'
        '</Relationships>\n'
    )

    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)

    return {
        "path": str(out_3mf),
        "size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
        "all_manifold": all_manifold,
        "parts": stats,
    }


def _write_brep(shape: Any, path: Path) -> bool:
    try:
        from OCP.BinTools import BinTools

        path.parent.mkdir(parents=True, exist_ok=True)
        BinTools.Write_s(shape.wrapped, str(path))
        return path.is_file() and path.stat().st_size > 0
    except Exception:
        return False


def _read_brep(path: Path) -> Any | None:
    try:
        from OCP.BinTools import BinTools
        from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_SOLID
        from OCP.TopoDS import TopoDS, TopoDS_Shape

        if not path.is_file():
            return None
        raw = TopoDS_Shape()
        BinTools.Read_s(raw, str(path))
        if raw.IsNull():
            return None
        st = raw.ShapeType()
        if st == TopAbs_SOLID:
            return bd.Solid(TopoDS.Solid_s(raw))
        if st == TopAbs_COMPOUND:
            return bd.Compound(TopoDS.Compound_s(raw))
        return bd.Shape(raw)
    except Exception:
        return None


def _stable_hash(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def generate_conformal_enclosure(
    spec: ConformalEnclosureSpec,
    out_dir: Path,
    *,
    board_step_path: Path | None = None,
    full_colored_step: bool = False,
    eco_cache_dir: Path | None = None,
    reuse_base_brep: bool = False,
    fast_incremental_export: bool = False,
) -> dict[str, Any]:
    """Generate a true conformal rounded industrial enclosure (circular for circular PCBs,
    rounded-conformal for rectangular/polygon PCBs) with real process tolerances, auto port cutouts,
    anti-fooling key, SolidWorks colored assembly STEP, waterproof manifold 3MF print pack,
    and WP5 incremental binary .brep base caching."""
    t_gen0 = time.perf_counter()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(eco_cache_dir) if eco_cache_dir is not None else (out_dir / ".eco_brep_cache")

    proc_key = str(spec.process or "fdm").lower().strip()
    preset = PROCESS_PRESETS.get(proc_key, PROCESS_PRESETS["fdm"])
    wall = max(float(spec.wall_thickness_mm), float(preset["wall_min_mm"]))
    xy_clr = float(preset["xy_fit_clearance_mm"]) + float(spec.extra_xy_clearance_mm)
    snap_tol = float(preset["snap_tol_mm"])
    boss_tol = float(preset["boss_hole_tol_mm"])

    pts = _clean_ccw(spec.outline_points_mm)
    circular, (ccx, ccy), r_pcb = is_circular_outline(pts)
    shell_shape_kind = "circular_conformal" if circular else "polygon_conformal_rounded"

    pcb_t = float(spec.pcb_thickness_mm)
    top_clearance = 1.2
    z_bot_outer = -float(spec.bottom_clearance_mm) - wall
    z_bot_inner = -float(spec.bottom_clearance_mm)
    z_split = pcb_t + 1.4
    z_flat_top_inner = pcb_t + float(spec.max_top_component_mm) + top_clearance
    z_flat_top_outer = z_flat_top_inner + wall
    lip_h = 1.6

    # Check if any v3.0 parametric feature is active
    has_v3_opts = bool(
        spec.enable_stepped_roof
        or spec.base_top_component_mm is not None
        or spec.tall_zones_mm
        or spec.vent_center_xy_mm is not None
        or spec.intake_louvers_mm
        or spec.tim_pedestals_mm
        or spec.stiffening_ribs_mm
        or spec.u_slot_snap_spec is not None
    )

    # Compute base-shell cache key (independent of side_ports_mm so USB/port moves hit .brep cache!)
    top_cutout_key = [
        [round(float(tc["center_xy_mm"][0]), 3), round(float(tc["center_xy_mm"][1]), 3), round(float(tc["diameter_mm"]), 3)]
        for tc in (spec.top_cutouts_mm or [])
        if isinstance(tc, dict) and "center_xy_mm" in tc
    ]
    base_key_payload: dict[str, Any] = {
        "outline": [[round(x, 3), round(y, 3)] for x, y in pts],
        "pcb_t": round(pcb_t, 3),
        "max_top": round(float(spec.max_top_component_mm), 3),
        "bot_clr": round(float(spec.bottom_clearance_mm), 3),
        "wall": round(wall, 3),
        "xy_clr": round(xy_clr, 3),
        "process": proc_key,
        "snap": bool(spec.enable_snap_fit),
        "vents": bool(spec.enable_hex_vents),
        "key": bool(spec.enable_anti_fool_key),
        "holes": [
            [round(float(h["x_mm"]), 3), round(float(h["y_mm"]), 3), round(float(h.get("diameter_mm", 2.6)), 3)]
            for h in (spec.mounting_holes_mm or [])
        ],
        "top_cutouts": top_cutout_key,
    }
    if has_v3_opts:
        base_key_payload["v3"] = {
            "enable_stepped_roof": bool(spec.enable_stepped_roof),
            "base_top_component_mm": round(float(spec.base_top_component_mm), 3) if spec.base_top_component_mm is not None else None,
            "tall_zones_mm": list(spec.tall_zones_mm or ()),
            "vent_center_xy_mm": [round(float(spec.vent_center_xy_mm[0]), 3), round(float(spec.vent_center_xy_mm[1]), 3)] if spec.vent_center_xy_mm is not None else None,
            "intake_louvers_mm": list(spec.intake_louvers_mm or ()),
            "tim_pedestals_mm": list(spec.tim_pedestals_mm or ()),
            "stiffening_ribs_mm": list(spec.stiffening_ribs_mm or ()),
            "u_slot_snap_spec": dict(spec.u_slot_snap_spec) if isinstance(spec.u_slot_snap_spec, dict) else None,
        }
    base_key = _stable_hash(base_key_payload)

    # Determine which side ports touch bottom vs top shell by Z overlap
    bot_ports = [p for p in (spec.side_ports_mm or []) if float(p.get("z_min_mm", 0.0)) < z_split + lip_h + 0.1]
    top_ports = [p for p in (spec.side_ports_mm or []) if float(p.get("z_min_mm", 0.0)) + float(p.get("height_mm", 0.0)) > z_split - 0.1]
    bot_ports_hash = _stable_hash(bot_ports)
    top_ports_hash = _stable_hash(top_ports)

    meta_file = cache_dir / "base_meta.json"
    base_bot_file = cache_dir / "base_bot.brep"
    base_top_file = cache_dir / "base_top.brep"
    final_bot_file = cache_dir / "final_bot.brep"
    final_top_file = cache_dir / "final_top.brep"

    cached_meta: dict[str, Any] = {}
    if meta_file.is_file():
        try:
            cached_meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            cached_meta = {}

    incremental_brep_hit = False
    reused_halves: list[str] = []
    carved_halves: list[str] = []
    pcb_sketch = None
    bot = None
    top = None

    stepped_roof_applied = False
    z_top_inner = z_flat_top_inner
    z_top_outer = z_flat_top_outer
    z_base_inner = z_flat_top_inner
    z_base_outer = z_flat_top_outer
    flat_envelope_cm3 = 0.0
    outer_envelope_cm3 = 0.0
    volume_saved_pct = 0.0
    applied_vent_center_xy: tuple[float, float] | None = None
    intake_louver_count = 0
    tim_pedestal_count = 0
    u_slot_snap_mode = "disabled"
    rib_count = 0

    if reuse_base_brep and cached_meta.get("base_key") == base_key and base_bot_file.is_file() and base_top_file.is_file():
        # Reuse final half directly if its port hash did not change!
        if cached_meta.get("bot_ports_hash") == bot_ports_hash and final_bot_file.is_file():
            bot = _read_brep(final_bot_file)
            if bot is not None:
                reused_halves.append("bottom")
        if bot is None:
            bot = _read_brep(base_bot_file)
        if cached_meta.get("top_ports_hash") == top_ports_hash and final_top_file.is_file():
            top = _read_brep(final_top_file)
            if top is not None:
                reused_halves.append("top")
        if top is None:
            top = _read_brep(base_top_file)

        if bot is not None and top is not None:
            incremental_brep_hit = True
            boss_count = int(cached_meta.get("boss_count", 0))
            key_added = bool(cached_meta.get("anti_fool_key", False))
            snap_applied = bool(cached_meta.get("snap_fit_applied", False))
            vent_count = int(cached_meta.get("vent_count", 0))
            carved_top = list(cached_meta.get("carved_top_cutouts") or [])
            cached_v3 = cached_meta.get("v3_features") or {}
            stepped_roof_applied = bool(cached_v3.get("stepped_roof_applied", False))
            flat_envelope_cm3 = float(cached_v3.get("flat_envelope_cm3", 0.0))
            outer_envelope_cm3 = float(cached_v3.get("outer_envelope_cm3", 0.0))
            volume_saved_pct = float(cached_v3.get("volume_saved_pct", 0.0))
            vc_raw = cached_v3.get("vent_center_xy_mm")
            applied_vent_center_xy = (float(vc_raw[0]), float(vc_raw[1])) if isinstance(vc_raw, (list, tuple)) and len(vc_raw) >= 2 else None
            intake_louver_count = int(cached_v3.get("intake_louver_count", 0))
            tim_pedestal_count = int(cached_v3.get("tim_pedestal_count", 0))
            u_slot_snap_mode = str(cached_v3.get("u_slot_snap_mode", "standard_bump" if snap_applied else "disabled"))
            rib_count = int(cached_v3.get("rib_count", 0))
            z_top_inner = float(cached_meta.get("z_top_inner", z_flat_top_inner))
            z_top_outer = float(cached_meta.get("z_top_outer", z_flat_top_outer))
            z_base_inner = float(cached_meta.get("z_base_inner", z_top_inner))
            z_base_outer = float(cached_meta.get("z_base_outer", z_top_outer))

    if not incremental_brep_hit:
        if circular:
            r_inner = r_pcb + xy_clr
            r_outer = r_inner + wall
            r_ledge = max(r_pcb - 1.2, r_pcb * 0.88)
            pcb_sketch = bd.Pos(ccx, ccy) * bd.Circle(r_pcb)
            cavity_2d = bd.Pos(ccx, ccy) * bd.Circle(r_inner)
            outer_2d = bd.Pos(ccx, ccy) * bd.Circle(r_outer)
            ledge_2d = cavity_2d if len(spec.mounting_holes_mm or []) >= 3 else (bd.Pos(ccx, ccy) * bd.Circle(r_ledge))
            lip_step_r = r_inner + 0.5 * wall
            bot_lip_2d = bd.Pos(ccx, ccy) * bd.Circle(lip_step_r - 0.5 * snap_tol)
            top_lip_2d = bd.Pos(ccx, ccy) * bd.Circle(lip_step_r + 0.5 * snap_tol)
        else:
            base_poly = bd.Polygon(*pts, align=None)
            pcb_sketch = base_poly
            cavity_2d = _safe_offset(base_poly, xy_clr, rounded=True) or base_poly
            outer_2d = _safe_offset(base_poly, xy_clr + wall, rounded=True) or base_poly
            if len(spec.mounting_holes_mm or []) >= 3:
                ledge_2d = cavity_2d
            else:
                ledge_2d = _safe_offset(cavity_2d, -(min(xy_clr, 1.0) + 0.8), rounded=True) or _safe_offset(base_poly, -0.9, rounded=False)
            bot_lip_2d = _safe_offset(base_poly, xy_clr + 0.5 * wall - 0.5 * snap_tol, rounded=True)
            top_lip_2d = _safe_offset(base_poly, xy_clr + 0.5 * wall + 0.5 * snap_tol, rounded=True)

        bb_out = outer_2d.bounding_box()
        bb_in = cavity_2d.bounding_box()
        bot_outer_solid = _prism(outer_2d, z_bot_outer, z_split - z_bot_outer)
        outer_area_mm2 = float(bot_outer_solid.volume) / max(1e-6, z_split - z_bot_outer)

        # ---- Bottom Shell ------------------------------------------------- #
        bot = bot_outer_solid - _prism(cavity_2d, -0.05, z_split + 0.5)
        if ledge_2d is not None:
            bot -= _prism(ledge_2d, z_bot_inner, float(spec.bottom_clearance_mm) - 0.04)

        if bot_lip_2d is not None:
            try:
                lip_ring = _prism(bot_lip_2d, z_split - 0.05, lip_h + 0.05) - _prism(cavity_2d, z_split - 0.2, lip_h + 0.5)
                bot += lip_ring
            except Exception:
                pass

        try:
            zmin = bot.bounding_box().min.Z
            bot_edges = [e for e in bot.edges() if abs(e.center().Z - zmin) < 1e-4]
            if bot_edges:
                cand_bot = bd.chamfer(bot_edges, length=min(0.6, 0.3 * wall))
                if _is_single_valid_solid(cand_bot):
                    bot = cand_bot
        except Exception:
            pass

        mounted_bosses: list[tuple[float, float, float]] = []
        boss_count = 0
        for h in spec.mounting_holes_mm or []:
            hx, hy = float(h["x_mm"]), float(h["y_mm"])
            dia = float(h.get("diameter_mm", 2.6))
            if not (1.5 <= dia <= 4.6):
                continue
            r_boss = max(dia * 0.5 + 1.4, 2.7)
            r_hole = max(0.8, dia * 0.5 - 0.15 + 0.5 * boss_tol)
            try:
                bot += _cyl(hx, hy, z_bot_inner - 0.1, r_boss, float(spec.bottom_clearance_mm) + 0.06)
                bot -= _cyl(hx, hy, z_bot_inner - 0.2, r_hole, float(spec.bottom_clearance_mm) + 0.6)
                mounted_bosses.append((hx, hy, r_boss))
                boss_count += 1
            except Exception:
                pass

        # ---- Top Shell (Flat OR v3.0 Stepped Shrink-Wrap Dome Roof) ------- #
        active_domes: list[dict[str, float]] = []
        if (
            spec.enable_stepped_roof
            and spec.tall_zones_mm
            and spec.base_top_component_mm is not None
            and (float(spec.max_top_component_mm) - float(spec.base_top_component_mm)) >= 1.2
        ):
            # Ensure base inner ceiling sits safely above top_lip_2d step groove
            z_min_roof_inner = z_split + lip_h + snap_tol + 0.35
            cand_base_inner = max(z_min_roof_inner, pcb_t + float(spec.base_top_component_mm) + top_clearance)
            if (z_flat_top_inner - cand_base_inner) >= 1.0:
                for tz in spec.tall_zones_mm:
                    if not isinstance(tz, dict):
                        continue
                    xa = min(float(tz["x0"]), float(tz["x1"]))
                    xb = max(float(tz["x0"]), float(tz["x1"]))
                    ya = min(float(tz["y0"]), float(tz["y1"]))
                    yb = max(float(tz["y0"]), float(tz["y1"]))
                    tz_max_z = float(tz.get("max_z_mm", spec.max_top_component_mm))
                    z_in = pcb_t + tz_max_z + top_clearance
                    z_out = z_in + wall
                    if (xb - xa) <= 0.2 or (yb - ya) <= 0.2 or z_in <= cand_base_inner + 0.35:
                        continue
                    # Inner clearance expansion +1.2mm, outer dome expansion +(wall + 1.2mm)
                    ix0, ix1 = xa - 1.2, xb + 1.2
                    iy0, iy1 = ya - 1.2, yb + 1.2
                    ox0, ox1 = ix0 - wall, ix1 + wall
                    oy0, oy1 = iy0 - wall, iy1 + wall
                    r_in = min(1.15, 0.35 * min(ix1 - ix0, iy1 - iy0))
                    r_out = r_in + wall
                    # Snap near-perimeter domes past outer_2d/cavity_2d so clipping produces flush walls without narrow gutters
                    c_ix0, c_ox0 = (bb_in.min.X - 3.0, bb_out.min.X - 3.0) if ox0 <= bb_out.min.X + 1.2 else (ix0, ox0)
                    c_ix1, c_ox1 = (bb_in.max.X + 3.0, bb_out.max.X + 3.0) if ox1 >= bb_out.max.X - 1.2 else (ix1, ox1)
                    c_iy0, c_oy0 = (bb_in.min.Y - 3.0, bb_out.min.Y - 3.0) if oy0 <= bb_out.min.Y + 1.2 else (iy0, oy0)
                    c_iy1, c_oy1 = (bb_in.max.Y + 3.0, bb_out.max.Y + 3.0) if oy1 >= bb_out.max.Y - 1.2 else (iy1, oy1)
                    active_domes.append(
                        {
                            "xa": xa,
                            "xb": xb,
                            "ya": ya,
                            "yb": yb,
                            "ix0": max(bb_in.min.X, c_ix0),
                            "ix1": min(bb_in.max.X, c_ix1),
                            "iy0": max(bb_in.min.Y, c_iy0),
                            "iy1": min(bb_in.max.Y, c_iy1),
                            "ox0": max(bb_out.min.X, c_ox0),
                            "ox1": min(bb_out.max.X, c_ox1),
                            "oy0": max(bb_out.min.Y, c_oy0),
                            "oy1": min(bb_out.max.Y, c_oy1),
                            "c_ix0": c_ix0,
                            "c_ix1": c_ix1,
                            "c_iy0": c_iy0,
                            "c_iy1": c_iy1,
                            "c_ox0": c_ox0,
                            "c_ox1": c_ox1,
                            "c_oy0": c_oy0,
                            "c_oy1": c_oy1,
                            "r_in": r_in,
                            "r_out": r_out,
                            "zone_inner_z": z_in,
                            "zone_outer_z": z_out,
                        }
                    )

                if active_domes:
                    z_base_inner = cand_base_inner
                    z_base_outer = z_base_inner + wall
                    max_dome_inner = max(d["zone_inner_z"] for d in active_domes)
                    max_dome_outer = max(d["zone_outer_z"] for d in active_domes)
                    # Build unified stepped outer solid & stepped inner cavity solid clipped to outer_2d / cavity_2d
                    pad_xy = 8.0
                    unclipped_out = _box(
                        bb_out.min.X - pad_xy,
                        bb_out.max.X + pad_xy,
                        bb_out.min.Y - pad_xy,
                        bb_out.max.Y + pad_xy,
                        z_split,
                        z_base_outer,
                    )
                    unclipped_cav = _box(
                        bb_out.min.X - pad_xy,
                        bb_out.max.X + pad_xy,
                        bb_out.min.Y - pad_xy,
                        bb_out.max.Y + pad_xy,
                        z_split - 0.2,
                        z_base_inner,
                    )
                    for d in active_domes:
                        unclipped_out = unclipped_out + _rounded_xy_prism(
                            d["c_ox0"], d["c_ox1"], d["c_oy0"], d["c_oy1"], z_split, d["zone_outer_z"], radius=d["r_out"]
                        )
                        unclipped_cav = unclipped_cav + _rounded_xy_prism(
                            d["c_ix0"], d["c_ix1"], d["c_iy0"], d["c_iy1"], z_split - 0.2, d["zone_inner_z"], radius=d["r_in"]
                        )

                    top_outer_solid = unclipped_out & _prism(outer_2d, z_split, (max_dome_outer - z_split) + 2.0)
                    top_cavity_solid = unclipped_cav & _prism(cavity_2d, z_split - 0.2, (max_dome_inner - (z_split - 0.2)) + 2.0)
                    cand_top = top_outer_solid - top_cavity_solid
                    if _is_single_valid_solid(cand_top):
                        top = cand_top
                        stepped_roof_applied = True
                        z_top_inner = max(z_flat_top_inner, max_dome_inner)
                        z_top_outer = max(z_flat_top_outer, max_dome_outer)

        if not stepped_roof_applied:
            active_domes = []
            z_base_inner = z_flat_top_inner
            z_base_outer = z_flat_top_outer
            z_top_inner = z_flat_top_inner
            z_top_outer = z_flat_top_outer
            top_outer_solid = _prism(outer_2d, z_split, z_top_outer - z_split)
            top = top_outer_solid - _prism(cavity_2d, z_split - 0.2, (z_top_inner - z_split) + 0.2)

        flat_total_outer_z = max(z_flat_top_outer, z_top_outer)
        flat_envelope_mm3 = outer_area_mm2 * (flat_total_outer_z - z_bot_outer)
        actual_envelope_mm3 = float(bot_outer_solid.volume) + float(top_outer_solid.volume)
        flat_envelope_cm3 = round(flat_envelope_mm3 / 1000.0, 3)
        outer_envelope_cm3 = round(actual_envelope_mm3 / 1000.0, 3) if stepped_roof_applied else flat_envelope_cm3
        volume_saved_pct = (
            round(max(0.0, (flat_envelope_mm3 - actual_envelope_mm3) / max(1e-6, flat_envelope_mm3) * 100.0), 2)
            if stepped_roof_applied
            else 0.0
        )

        def _classify_roof_at_xy(px: float, py: float, tool_rad: float = 0.0) -> tuple[float, float, bool]:
            """Return (local_inner_z, local_outer_z, is_flat_plateau_safe) at (px, py) with margin tool_rad."""
            if not stepped_roof_applied or not active_domes:
                return z_base_inner, z_base_outer, True
            margin = float(tool_rad) + 0.55
            overlapping_outer = [
                d
                for d in active_domes
                if (d["c_ox0"] - margin <= px <= d["c_ox1"] + margin and d["c_oy0"] - margin <= py <= d["c_oy1"] + margin)
            ]
            if not overlapping_outer:
                return z_base_inner, z_base_outer, True
            tallest = max(overlapping_outer, key=lambda d: d["zone_inner_z"])
            # Verify circle (px, py, margin) stays inside tallest dome's inner flat plateau (including rounded corners)
            in_x = (tallest["c_ix0"] + margin) <= px <= (tallest["c_ix1"] - margin)
            in_y = (tallest["c_iy0"] + margin) <= py <= (tallest["c_iy1"] - margin)
            if not (in_x and in_y):
                return tallest["zone_inner_z"], tallest["zone_outer_z"], False
            rc = tallest["r_in"]
            if rc > 0.1:
                cx0 = tallest["c_ix0"] + rc
                cx1 = tallest["c_ix1"] - rc
                cy0 = tallest["c_iy0"] + rc
                cy1 = tallest["c_iy1"] - rc
                qx = cx0 - px if px < cx0 else (px - cx1 if px > cx1 else 0.0)
                qy = cy0 - py if py < cy0 else (py - cy1 if py > cy1 else 0.0)
                if qx > 0.0 and qy > 0.0 and math.hypot(qx, qy) > max(0.0, rc - margin):
                    return tallest["zone_inner_z"], tallest["zone_outer_z"], False
            # Ensure no other overlapping dome of different height creates a step edge across (px, py, margin)
            for od in overlapping_outer:
                if abs(od["zone_inner_z"] - tallest["zone_inner_z"]) < 1e-4:
                    continue
                if od["zone_inner_z"] > tallest["zone_inner_z"] - 1e-4:
                    return tallest["zone_inner_z"], tallest["zone_outer_z"], False
            return tallest["zone_inner_z"], tallest["zone_outer_z"], True

        if top_lip_2d is not None:
            try:
                top -= _prism(top_lip_2d, z_split - 0.1, lip_h + snap_tol + 0.15)
            except Exception:
                pass

        if not stepped_roof_applied:
            try:
                zmax = top.bounding_box().max.Z
                top_edges = [e for e in top.edges() if abs(e.center().Z - zmax) < 1e-4]
                if top_edges:
                    cand_ch = bd.chamfer(top_edges, length=min(0.8, 0.4 * wall))
                    if _is_single_valid_solid(cand_ch):
                        top = cand_ch
            except Exception:
                pass

        # ---- Anti-Fooling Asymmetric Alignment Key ------------------------ #
        key_added = False
        if spec.enable_anti_fool_key:
            try:
                kx = bb_in.min.X + 0.30 * (bb_in.max.X - bb_in.min.X)
                ky = bb_in.max.Y - 0.15 if not circular else (ccy + r_inner - 0.15)
                if circular:
                    ang = math.radians(65.0)
                    kx = ccx + (r_inner + 0.35 * wall) * math.cos(ang)
                    ky = ccy + (r_inner + 0.35 * wall) * math.sin(ang)
                key_local_inner_z, _, _ = _classify_roof_at_xy(kx, ky, 0.0)
                pin_h = min(1.2, max(0.65, key_local_inner_z - (z_split + lip_h) + 0.35))
                bot += _cyl(kx, ky, z_split + lip_h - 0.2, 0.9, pin_h)
                top -= _cyl(kx, ky, z_split + lip_h - 0.3, 0.9 + snap_tol, pin_h + 0.35)
                key_added = True
            except Exception:
                pass

        # ---- Snap-Fit Clips (Legacy Bump / Disabled / v3.0 U-Slot Cantilever) ---- #
        snap_applied = False
        u_spec = spec.u_slot_snap_spec if isinstance(spec.u_slot_snap_spec, dict) else None
        if u_spec is not None and not bool(u_spec.get("enabled", True)):
            u_slot_snap_mode = "disabled"
        elif u_spec is not None and bool(u_spec.get("enabled", True)) and not circular:
            try:
                sx0, sx1 = bb_out.min.X, bb_out.max.X
                sy0, sy1 = bb_out.min.Y, bb_out.max.Y
                beam_w = max(4.0, float(u_spec.get("width_mm", 6.0)))
                slot_w = max(0.6, min(2.5, float(u_spec.get("slot_width_mm", 1.0))))
                slot_len_req = float(u_spec.get("slot_length_mm", 7.5))
                undercut = max(0.20, min(0.85, float(u_spec.get("undercut_mm", 0.45))))
                corner_guard = xy_clr + wall + 2.0
                avail_x = (sx1 - sx0) - 2.0 * corner_guard
                need_x = beam_w + (2.0 * slot_w if slot_len_req > 2.5 else 0.0) + 1.0
                u_slots_cut = 0
                if avail_x >= need_x:
                    cx_mid = 0.5 * (sx0 + sx1)
                    d_seam_top = 0.5 * wall - 0.5 * snap_tol
                    d_seam_bot = 0.5 * wall + 0.5 * snap_tol
                    d_bot_in = min(wall - 0.15, d_seam_bot + 0.40)
                    d_bot_out = max(0.38, d_seam_top - undercut + 0.10)
                    d_top_out = max(0.26, d_bot_out - max(0.10, 0.5 * snap_tol))
                    d_top_in = min(wall - 0.10, d_seam_bot + 0.25)

                    for y_wall, sign in ((sy0, 1.0), (sy1, -1.0)):
                        # Pick clear X center along this wall avoiding side ports
                        half_span = 0.5 * beam_w + slot_w + 1.2
                        x_min_c = sx0 + corner_guard + half_span
                        x_max_c = sx1 - corner_guard - half_span
                        if x_max_c < x_min_c:
                            cx_wall = cx_mid
                        else:
                            cands_x = [cx_mid]
                            step_x = max(2.0, 0.25 * (x_max_c - x_min_c))
                            for mult in (1, -1, 2, -2):
                                v_cx = cx_mid + mult * step_x
                                if x_min_c <= v_cx <= x_max_c:
                                    cands_x.append(v_cx)
                            cx_wall = None
                            for cand_x in cands_x:
                                blocked = False
                                for sp in (spec.side_ports_mm or []):
                                    ax, ay = sp.get("anchor_xy_mm", (0.0, 0.0))
                                    pw_sp = float(sp.get("width_mm", 8.0))
                                    if abs(float(ay) - y_wall) <= (wall + xy_clr + 3.5):
                                        if abs(float(ax) - cand_x) <= (0.5 * pw_sp + half_span):
                                            blocked = True
                                            break
                                if not blocked:
                                    cx_wall = cand_x
                                    break
                        if cx_wall is None:
                            continue

                        yb0 = y_wall + sign * d_bot_out
                        yb1 = y_wall + sign * d_bot_in
                        yt0 = y_wall + sign * d_top_out
                        yt1 = y_wall + sign * d_top_in
                        x_pkt_h = max(1.5, 0.5 * beam_w - 0.18)
                        x_bmp_h = max(1.2, 0.5 * beam_w - 0.45)

                        top -= _box(cx_wall - x_pkt_h, cx_wall + x_pkt_h, min(yt0, yt1), max(yt0, yt1), z_split + 0.30, z_split + 1.65)
                        bot += _box(cx_wall - x_bmp_h, cx_wall + x_bmp_h, min(yb0, yb1), max(yb0, yb1), z_split + 0.50, z_split + 1.45)
                        snap_applied = True

                        if slot_len_req > 2.5:
                            probe_y = y_wall + sign * (wall + 0.4)
                            wall_roof_z, _, _ = _classify_roof_at_xy(cx_wall, probe_y, 0.0)
                            wall_clear_h = max(0.0, wall_roof_z - z_split)
                            eff_slot_len = min(slot_len_req, max(0.0, wall_clear_h - 1.5))
                            if eff_slot_len >= 0.75:
                                ys_a = (y_wall - 1.2) if sign > 0 else (y_wall - wall - 1.2)
                                ys_b = (y_wall + wall + 1.2) if sign > 0 else (y_wall + 1.2)
                                left_slot = _box(
                                    cx_wall - 0.5 * beam_w - slot_w,
                                    cx_wall - 0.5 * beam_w,
                                    ys_a,
                                    ys_b,
                                    z_split - 0.25,
                                    z_split + eff_slot_len,
                                )
                                right_slot = _box(
                                    cx_wall + 0.5 * beam_w,
                                    cx_wall + 0.5 * beam_w + slot_w,
                                    ys_a,
                                    ys_b,
                                    z_split - 0.25,
                                    z_split + eff_slot_len,
                                )
                                top = top - left_slot - right_slot
                                u_slots_cut += 2
                u_slot_snap_mode = "u_slot_cantilever" if u_slots_cut > 0 else ("standard_bump" if snap_applied else "disabled")
            except Exception:
                u_slot_snap_mode = "standard_bump" if snap_applied else "disabled"
        elif spec.enable_snap_fit and not circular:
            try:
                sx0, sx1 = bb_out.min.X, bb_out.max.X
                sy0, sy1 = bb_out.min.Y, bb_out.max.Y
                if (sx1 - sx0) >= 26.0:
                    cx_m = 0.5 * (sx0 + sx1)
                    for y_wall, sign in ((sy0, 1.0), (sy1, -1.0)):
                        wy = y_wall + sign * (0.45 * wall)
                        top -= _box(cx_m - 4.0 - snap_tol, cx_m + 4.0 + snap_tol, wy - 0.7, wy + 0.7, z_split + 0.5, z_split + 2.3)
                        bot += _box(cx_m - 3.6, cx_m + 3.6, wy - 0.45, wy + 0.45, z_split + 0.7, z_split + 2.0)
                    snap_applied = True
                    u_slot_snap_mode = "standard_bump"
            except Exception:
                pass
        elif spec.enable_snap_fit and circular:
            try:
                for deg in (45.0, 165.0, 285.0):
                    ang = math.radians(deg)
                    px = ccx + (r_inner + 0.55 * wall) * math.cos(ang)
                    py = ccy + (r_inner + 0.55 * wall) * math.sin(ang)
                    bot += _cyl(px, py, z_split + 0.5, 1.1, 1.4)
                    top -= _cyl(px, py, z_split + 0.3, 1.1 + snap_tol, 1.8)
                snap_applied = True
                u_slot_snap_mode = "standard_bump"
            except Exception:
                pass

        # ---- v3.0 CNC TIM Thermal Pedestals ------------------------------- #
        tim_keepout_boxes_2d: list[tuple[float, float, float, float]] = []
        if spec.tim_pedestals_mm:
            safe_ped_2d = _safe_offset(cavity_2d, -0.35, rounded=True) or cavity_2d
            for ped in spec.tim_pedestals_mm:
                if not isinstance(ped, dict):
                    continue
                try:
                    pcx, pcy = float(ped["cx_mm"]), float(ped["cy_mm"])
                    pw = max(1.0, float(ped["width_mm"]))
                    pl = max(1.0, float(ped["length_mm"]))
                    target_top_z = float(ped["target_top_z_mm"])
                    tim_gap = float(ped.get("tim_gap_mm", 1.0))
                    z_end = target_top_z + tim_gap

                    px0, px1 = pcx - 0.5 * pw, pcx + 0.5 * pw
                    py0, py1 = pcy - 0.5 * pl, pcy + 0.5 * pl
                    roof_inner_z = z_base_inner
                    if stepped_roof_applied and active_domes:
                        containing = [
                            d
                            for d in active_domes
                            if (d["ix0"] + 0.2 <= pcx <= d["ix1"] - 0.2 and d["iy0"] + 0.2 <= pcy <= d["iy1"] - 0.2)
                        ]
                        if containing:
                            best_d = max(containing, key=lambda d: d["zone_inner_z"])
                            roof_inner_z = best_d["zone_inner_z"]
                            px0 = max(px0, best_d["ix0"] + 0.25)
                            px1 = min(px1, best_d["ix1"] - 0.25)
                            py0 = max(py0, best_d["iy0"] + 0.25)
                            py1 = min(py1, best_d["iy1"] - 0.25)

                    if (px1 - px0) < 0.8 or (py1 - py0) < 0.8 or z_end >= (roof_inner_z - 0.3):
                        continue

                    z_embed_top = roof_inner_z + min(0.45, 0.30 * wall)
                    ped_solid = _box(px0, px1, py0, py1, z_end, z_embed_top)
                    if stepped_roof_applied and active_domes and abs(roof_inner_z - z_base_inner) < 1e-4:
                        # If a base-roof pedestal edge overlaps a taller dome cavity, extend that overlap up to the dome roof too
                        for d in active_domes:
                            if px1 > d["ix0"] and px0 < d["ix1"] and py1 > d["iy0"] and py0 < d["iy1"]:
                                dz_top = d["zone_inner_z"] + min(0.45, 0.30 * wall)
                                dome_clip = _rounded_xy_prism(
                                    d["c_ix0"], d["c_ix1"], d["c_iy0"], d["c_iy1"], z_end, dz_top, radius=d["r_in"]
                                )
                                ped_solid = ped_solid + (_box(px0, px1, py0, py1, z_end, dz_top) & dome_clip)

                    ped_solid = ped_solid & _prism(safe_ped_2d, z_end - 0.1, (z_top_outer - z_end) + 1.0)
                    cand_top = top + ped_solid
                    if _is_single_valid_solid(cand_top):
                        top = cand_top
                        tim_pedestal_count += 1
                        tim_keepout_boxes_2d.append((px0, px1, py0, py1))
                except Exception:
                    pass

        # ---- v3.0 Obstacle-Avoiding Top-Lid Stiffening Ribs --------------- #
        placed_ribs_2d: list[tuple[float, float, float, float, float]] = []
        if spec.stiffening_ribs_mm:
            safe_rib_2d = _safe_offset(cavity_2d, -0.25, rounded=True) or cavity_2d
            z_rib_floor = max(pcb_t + 0.5, z_split + lip_h + 0.25)
            for rb in spec.stiffening_ribs_mm:
                if not isinstance(rb, dict):
                    continue
                try:
                    rx0, ry0 = float(rb["x0"]), float(rb["y0"])
                    rx1, ry1 = float(rb["x1"]), float(rb["y1"])
                    if math.hypot(rx1 - rx0, ry1 - ry0) < 1.5:
                        continue
                    rw = max(0.8, float(rb.get("width_mm", 1.6)))
                    rh_req = max(0.4, float(rb.get("height_mm", 1.8)))
                    # Determine lowest roof ceiling along the rib segment so rib height never exceeds net inner clearance
                    sample_zs = []
                    for t_s in (0.0, 0.25, 0.5, 0.75, 1.0):
                        sx = rx0 + (rx1 - rx0) * t_s
                        sy = ry0 + (ry1 - ry0) * t_s
                        rz, _, _ = _classify_roof_at_xy(sx, sy, 0.0)
                        sample_zs.append(rz)
                    min_roof_z = min(sample_zs) if sample_zs else z_base_inner
                    avail_rib_h = max(0.0, min_roof_z - z_rib_floor)
                    eff_rh = min(rh_req, avail_rib_h)
                    if eff_rh < 0.35:
                        continue
                    z_rib_bot = min_roof_z - eff_rh
                    z_base_embed = z_base_inner + min(0.40, 0.28 * wall)
                    rib_solid = _oriented_rib_prism(rx0, ry0, rx1, ry1, rw, z_rib_bot, max(z_rib_bot + 0.4, z_base_embed))
                    if stepped_roof_applied and active_domes:
                        for d in active_domes:
                            dz_embed = d["zone_inner_z"] + min(0.40, 0.28 * wall)
                            dome_clip = _rounded_xy_prism(
                                d["c_ix0"], d["c_ix1"], d["c_iy0"], d["c_iy1"], z_rib_bot, dz_embed, radius=d["r_in"]
                            )
                            rib_solid = rib_solid + (_oriented_rib_prism(rx0, ry0, rx1, ry1, rw, z_rib_bot, dz_embed) & dome_clip)
                    rib_solid = rib_solid & _prism(safe_rib_2d, z_rib_bot - 0.1, (z_top_outer - z_rib_bot) + 1.0)
                    cand_top = top + rib_solid
                    if _is_single_valid_solid(cand_top):
                        top = cand_top
                        rib_count += 1
                        placed_ribs_2d.append((rx0, ry0, rx1, ry1, rw))
                except Exception:
                    pass

        # ---- Top-Lid Button / LED Apertures ------------------------------- #
        carved_top: list[str] = []
        top_hole_centers: list[tuple[float, float, float]] = []
        for tc in spec.top_cutouts_mm or []:
            try:
                tx, ty = float(tc["center_xy_mm"][0]), float(tc["center_xy_mm"][1])
                rad = 0.5 * float(tc["diameter_mm"])
                loc_in_z, loc_out_z, _ = _classify_roof_at_xy(tx, ty, rad)
                top -= _cyl(tx, ty, min(loc_in_z, z_base_inner) - 0.5, rad, (loc_out_z - min(loc_in_z, z_base_inner)) + 1.2)
                carved_top.append(str(tc.get("designator") or "TOP"))
                top_hole_centers.append((tx, ty, rad + 2.5))
            except Exception:
                pass

        # ---- Hex / Radial Ventilation Array (Hotspot-Targeted in v3.0) ---- #
        vent_count = 0
        if spec.enable_hex_vents:
            w_in = bb_in.max.X - bb_in.min.X
            h_in = bb_in.max.Y - bb_in.min.Y
            if w_in >= 24.0 and h_in >= 24.0:
                default_vx = ccx if circular else 0.5 * (bb_in.min.X + bb_in.max.X)
                default_vy = ccy if circular else 0.5 * (bb_in.min.Y + bb_in.max.Y)
                vx_c, vy_c = default_vx, default_vy

                if spec.vent_center_xy_mm is not None and len(spec.vent_center_xy_mm) >= 2:
                    cand_vx = float(spec.vent_center_xy_mm[0])
                    cand_vy = float(spec.vent_center_xy_mm[1])
                    if circular:
                        if math.hypot(cand_vx - ccx, cand_vy - ccy) <= max(1.0, r_inner - 3.0):
                            vx_c, vy_c = cand_vx, cand_vy
                    else:
                        if _point_in_poly_2d(cand_vx, cand_vy, pts) and _poly_edge_distance_2d(cand_vx, cand_vy, pts) >= 2.0:
                            vx_c, vy_c = cand_vx, cand_vy

                    # If stepped roof places hotspot right on a vertical step wall, nudge slightly onto flat plateau
                    if stepped_roof_applied:
                        _, _, ok_center = _classify_roof_at_xy(vx_c, vy_c, 2.0)
                        if not ok_center:
                            for nudge_r in (2.5, 4.5, 6.5):
                                found_nudge = False
                                for ang_deg in (0, 90, 180, 270, 45, 135, 225, 315):
                                    nx_c = vx_c + nudge_r * math.cos(math.radians(ang_deg))
                                    ny_c = vy_c + nudge_r * math.sin(math.radians(ang_deg))
                                    in_safe = (
                                        (math.hypot(nx_c - ccx, ny_c - ccy) <= max(1.0, r_inner - 4.0))
                                        if circular
                                        else (_point_in_poly_2d(nx_c, ny_c, pts) and _poly_edge_distance_2d(nx_c, ny_c, pts) >= 3.5)
                                    )
                                    if in_safe and _classify_roof_at_xy(nx_c, ny_c, 2.0)[2]:
                                        vx_c, vy_c = nx_c, ny_c
                                        found_nudge = True
                                        break
                                if found_nudge:
                                    break

                applied_vent_center_xy = (round(vx_c, 3), round(vy_c, 3))
                max_r_vent = (r_inner * 0.52) if circular else (0.30 * min(w_in, h_in))
                pitch = 6.2
                hex_r = 2.0
                vent_solids = []
                for row in range(-3, 4):
                    for col in range(-3, 4):
                        hx = vx_c + col * pitch + (0.5 * pitch if row % 2 else 0.0)
                        hy = vy_c + row * pitch * 0.866
                        if math.hypot(hx - vx_c, hy - vy_c) > max_r_vent:
                            continue
                        if circular:
                            if math.hypot(hx - ccx, hy - ccy) > (r_inner - hex_r - 2.0):
                                continue
                        else:
                            if not _point_in_poly_2d(hx, hy, pts):
                                continue
                            if _poly_edge_distance_2d(hx, hy, pts) < max(1.8, hex_r + 1.4 - xy_clr):
                                continue
                        if any(math.hypot(hx - tx, hy - ty) < tr + hex_r for tx, ty, tr in top_hole_centers):
                            continue
                        if any(
                            (bx0 - hex_r - 1.0) <= hx <= (bx1 + hex_r + 1.0)
                            and (by0 - hex_r - 1.0) <= hy <= (by1 + hex_r + 1.0)
                            for bx0, bx1, by0, by1 in tim_keepout_boxes_2d
                        ):
                            continue
                        if any(
                            _point_to_seg_dist_2d(hx, hy, rx0, ry0, rx1, ry1) < (0.5 * rw + hex_r + 0.7)
                            for rx0, ry0, rx1, ry1, rw in placed_ribs_2d
                        ):
                            continue
                        loc_in_z, loc_out_z, plateau_ok = _classify_roof_at_xy(hx, hy, hex_r)
                        if not plateau_ok:
                            continue
                        vent_solids.append(
                            bd.Pos(hx, hy, loc_in_z - 0.5)
                            * bd.extrude(bd.RegularPolygon(radius=hex_r, side_count=6), amount=(loc_out_z - loc_in_z) + 1.2)
                        )
                if vent_solids:
                    try:
                        cand_top = top - (bd.Compound(children=vent_solids) if len(vent_solids) > 1 else vent_solids[0])
                        if _is_single_valid_solid(cand_top):
                            top = cand_top
                            vent_count = len(vent_solids)
                    except Exception:
                        pass
        elif spec.vent_center_xy_mm is not None and len(spec.vent_center_xy_mm) >= 2:
            applied_vent_center_xy = (round(float(spec.vent_center_xy_mm[0]), 3), round(float(spec.vent_center_xy_mm[1]), 3))

        # ---- v3.0 Bottom-Shell Low-Z Side-Wall Intake Louvers ------------- #
        if spec.intake_louvers_mm:
            z_safe_min = z_bot_inner + 0.50
            z_safe_max = z_split - 0.50
            avail_z = z_safe_max - z_safe_min
            if avail_z >= 1.8:
                sx0, sx1 = bb_out.min.X, bb_out.max.X
                sy0, sy1 = bb_out.min.Y, bb_out.max.Y
                corner_guard = xy_clr + wall + 2.0
                punch_in = wall + xy_clr + 2.3
                louver_cutters: list[Any] = []

                for lv in spec.intake_louvers_mm:
                    if not isinstance(lv, dict):
                        continue
                    try:
                        side = str(lv.get("side", "left")).lower().strip()
                        req_w = max(4.0, float(lv.get("width_mm", 12.0)))
                        raw_h = float(lv.get("height_mm", 3.4))
                        web_h = 0.65
                        if raw_h <= 1.4:
                            slot_h = max(0.55, min(1.05, raw_h))
                            n_slots = 3 if (3 * slot_h + 2 * web_h) <= avail_z else 2
                            if (n_slots * slot_h + (n_slots - 1) * web_h) > avail_z:
                                slot_h = max(0.45, (avail_z - (n_slots - 1) * web_h) / n_slots)
                        else:
                            band_req = min(avail_z, max(1.8, raw_h))
                            n_slots = 3 if band_req >= 3.2 else 2
                            slot_h = (band_req - (n_slots - 1) * web_h) / n_slots
                            if slot_h < 0.55 and n_slots == 3:
                                n_slots = 2
                                slot_h = (band_req - web_h) / 2.0
                        band_h = n_slots * slot_h + (n_slots - 1) * web_h
                        if slot_h < 0.40 or band_h > avail_z + 1e-4:
                            continue

                        zc_default = 0.5 * (z_safe_min + z_safe_max)
                        zc_raw = float(lv.get("z_center_mm", zc_default))
                        zc = max(z_safe_min + 0.5 * band_h, min(z_safe_max - 0.5 * band_h, zc_raw))
                        z_band_0 = zc - 0.5 * band_h

                        if side in ("left", "west", "-x", "right", "east", "+x"):
                            is_left = side in ("left", "west", "-x")
                            lat_min = sy0 + corner_guard
                            lat_max = sy1 - corner_guard
                            if (lat_max - lat_min) < 4.0:
                                continue
                            eff_w = min(req_w, lat_max - lat_min)
                            lat_c_raw = float(lv.get("y_mm", lv.get("x_mm", 0.5 * (sy0 + sy1))))
                            lat_c = max(lat_min + 0.5 * eff_w, min(lat_max - 0.5 * eff_w, lat_c_raw))
                            xa_cut = (sx0 - 1.5) if is_left else (sx1 - punch_in)
                            xb_cut = (sx0 + punch_in) if is_left else (sx1 + 1.5)
                            ya_cut, yb_cut = lat_c - 0.5 * eff_w, lat_c + 0.5 * eff_w
                        else:
                            is_front = side in ("front", "bottom", "south", "-y")
                            lat_min = sx0 + corner_guard
                            lat_max = sx1 - corner_guard
                            if (lat_max - lat_min) < 4.0:
                                continue
                            eff_w = min(req_w, lat_max - lat_min)
                            lat_c_raw = float(lv.get("x_mm", lv.get("y_mm", 0.5 * (sx0 + sx1))))
                            lat_c = max(lat_min + 0.5 * eff_w, min(lat_max - 0.5 * eff_w, lat_c_raw))
                            xa_cut, xb_cut = lat_c - 0.5 * eff_w, lat_c + 0.5 * eff_w
                            ya_cut = (sy0 - 1.5) if is_front else (sy1 - punch_in)
                            yb_cut = (sy0 + punch_in) if is_front else (sy1 + 1.5)

                        # Avoid slicing through a near-wall mounting boss
                        if any(
                            (xa_cut - rb_m - 0.3) <= bx_m <= (xb_cut + rb_m + 0.3)
                            and (ya_cut - rb_m - 0.3) <= by_m <= (yb_cut + rb_m + 0.3)
                            for bx_m, by_m, rb_m in mounted_bosses
                        ):
                            continue

                        for k_slot in range(n_slots):
                            zs0 = z_band_0 + k_slot * (slot_h + web_h)
                            zs1 = zs0 + slot_h
                            louver_cutters.append(_box(xa_cut, xb_cut, ya_cut, yb_cut, zs0, zs1))
                    except Exception:
                        pass

                if louver_cutters:
                    try:
                        cand_bot = bot - (bd.Compound(children=louver_cutters) if len(louver_cutters) > 1 else louver_cutters[0])
                        if _is_single_valid_solid(cand_bot):
                            bot = cand_bot
                            intake_louver_count = len(louver_cutters)
                    except Exception:
                        for lc in louver_cutters:
                            try:
                                cand_bot = bot - lc
                                if _is_single_valid_solid(cand_bot):
                                    bot = cand_bot
                                    intake_louver_count += 1
                            except Exception:
                                pass

        # Persist uncut base .brep cache BEFORE side ports so port ECO hits <5% rebuild!
        _write_brep(bot, base_bot_file)
        _write_brep(top, base_top_file)

    # ---- Auto Side-Wall Port Cutouts (only carve halves whose ports changed!) ---- #
    carved_ports: list[str] = [str(p.get("designator") or "PORT") for p in (spec.side_ports_mm or [])]
    if "bottom" not in reused_halves:
        if bot_ports:
            cutters_b = [_carve_side_port_cutter(p, cut_depth_mm=wall + xy_clr + 10.0) for p in bot_ports]
            try:
                bot -= bd.Compound(children=cutters_b) if len(cutters_b) > 1 else cutters_b[0]
            except Exception:
                for c in cutters_b:
                    try:
                        bot -= c
                    except Exception:
                        pass
            carved_halves.append("bottom")
        _write_brep(bot, final_bot_file)

    if "top" not in reused_halves:
        if top_ports:
            cutters_t = [_carve_side_port_cutter(p, cut_depth_mm=wall + xy_clr + 10.0) for p in top_ports]
            try:
                top -= bd.Compound(children=cutters_t) if len(cutters_t) > 1 else cutters_t[0]
            except Exception:
                for c in cutters_t:
                    try:
                        top -= c
                    except Exception:
                        pass
            carved_halves.append("top")
        _write_brep(top, final_top_file)

    geometry_rebuild_ms = round((time.perf_counter() - t_gen0) * 1000.0, 2)

    v3_features_dict: dict[str, Any] = {
        "stepped_roof_applied": bool(stepped_roof_applied),
        "outer_envelope_cm3": round(float(outer_envelope_cm3), 3),
        "flat_envelope_cm3": round(float(flat_envelope_cm3), 3),
        "volume_saved_pct": round(float(volume_saved_pct), 2),
        "vent_center_xy_mm": applied_vent_center_xy,
        "intake_louver_count": int(intake_louver_count),
        "tim_pedestal_count": int(tim_pedestal_count),
        "u_slot_snap_mode": str(u_slot_snap_mode),
        "rib_count": int(rib_count),
    }

    try:
        shell_mat_cm3 = round((float(bot.volume) + float(top.volume)) / 1000.0, 3)
    except Exception:
        shell_mat_cm3 = 0.0

    metrics_dict: dict[str, Any] = {
        "stepped_roof_applied": bool(stepped_roof_applied),
        "outer_volume_cm3": round(float(outer_envelope_cm3), 3),
        "outer_envelope_cm3": round(float(outer_envelope_cm3), 3),
        "flat_envelope_cm3": round(float(flat_envelope_cm3), 3),
        "volume_saved_pct": round(float(volume_saved_pct), 2),
        "shell_material_volume_cm3": shell_mat_cm3,
        "intake_louver_count": int(intake_louver_count),
        "tim_pedestal_count": int(tim_pedestal_count),
        "u_slot_snap_mode": str(u_slot_snap_mode),
        "rib_count": int(rib_count),
    }

    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        meta_file.write_text(
            json.dumps(
                {
                    "base_key": base_key,
                    "bot_ports_hash": bot_ports_hash,
                    "top_ports_hash": top_ports_hash,
                    "boss_count": boss_count,
                    "anti_fool_key": key_added,
                    "snap_fit_applied": snap_applied,
                    "vent_count": vent_count,
                    "carved_top_cutouts": carved_top,
                    "v3_features": v3_features_dict,
                    "z_top_inner": z_top_inner,
                    "z_top_outer": z_top_outer,
                    "z_base_inner": z_base_inner,
                    "z_base_outer": z_base_outer,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        pass

    # ---- Exports: STEP, STL, Manifold 3MF, Colored SolidWorks Assembly ---- #
    bot_step = out_dir / "enclosure_bottom.step"
    top_step = out_dir / "enclosure_top.step"
    asm_step = out_dir / "enclosure_assembly.step"
    bot_stl = out_dir / "enclosure_bottom.stl"
    top_stl = out_dir / "enclosure_top.stl"
    pack_3mf = out_dir / "enclosure_print_pack.3mf"

    if not (incremental_brep_hit and "bottom" in reused_halves and bot_step.is_file() and bot_stl.is_file()):
        bd.export_step(bot, str(bot_step))
        bd.export_stl(bot, str(bot_stl))
    if not (incremental_brep_hit and "top" in reused_halves and top_step.is_file() and top_stl.is_file()):
        bd.export_step(top, str(top_step))
        bd.export_stl(top, str(top_stl))

    asm_comp = bd.Compound(children=[bot, top])
    if not (incremental_brep_hit and fast_incremental_export and asm_step.is_file() and len(reused_halves) == 2):
        bd.export_step(asm_comp, str(asm_step))

    asm_bb = asm_comp.bounding_box()
    shell_bbox_mm = {
        "min_x": round(float(asm_bb.min.X), 3),
        "min_y": round(float(asm_bb.min.Y), 3),
        "min_z": round(float(asm_bb.min.Z), 3),
        "max_x": round(float(asm_bb.max.X), 3),
        "max_y": round(float(asm_bb.max.Y), 3),
        "max_z": round(float(asm_bb.max.Z), 3),
    }

    if incremental_brep_hit and fast_incremental_export and pack_3mf.is_file() and len(reused_halves) == 2:
        three_mf_info = {"path": str(pack_3mf), "size_kb": round(pack_3mf.stat().st_size / 1024.0, 1), "all_manifold": True, "parts": {}, "reused": True}
    else:
        three_mf_info = export_manifold_3mf(
            [("Shell2Eprj_Bottom_Base", bot_stl), ("Shell2Eprj_Top_Lid", top_stl)],
            pack_3mf,
        )

    colored_asm_step = out_dir / "enclosure_colored_assembly.step"
    colored_step_mode = "lite_envelope"
    colored_step_note = "已精简：大板仅含板框厚板以保 <2.5s，需含全部器件实模请加 --full"
    if incremental_brep_hit and fast_incremental_export:
        colored_step_mode = "incremental_skipped"
        colored_step_note = "WP5 增量 ECO 快速模式：已跳过整板彩色 STEP 重写"
        if not colored_asm_step.is_file():
            colored_asm_step = None
    else:
        try:
            if pcb_sketch is None:
                pcb_sketch = (bd.Pos(ccx, ccy) * bd.Circle(r_pcb)) if circular else bd.Polygon(*pts, align=None)
            children_colored: list[Any] = []
            use_full_pcb = False
            if board_step_path is not None and Path(board_step_path).is_file():
                bsp = Path(board_step_path)
                if full_colored_step or bsp.stat().st_size <= 15 * 1024 * 1024:
                    use_full_pcb = True
            if use_full_pcb:
                bsp = Path(board_step_path)
                pcb_s = bd.import_step(str(bsp))
                pcb_s.label = "PCB_Board"
                children_colored.append(pcb_s)
                colored_step_mode = "full_pcb"
                colored_step_note = "完整 PCB + 彩色双壳装配体"
            else:
                pcb_slab = _prism(pcb_sketch, 0.0, float(spec.pcb_thickness_mm))
                pcb_slab.label = "PCB_Board_Envelope"
                pcb_slab.color = bd.Color(0.08, 0.42, 0.22, 1.0)
                children_colored.append(pcb_slab)
            bot_c = bd.import_step(str(bot_step))
            bot_c.label = "Shell2Eprj_Bottom_Base"
            bot_c.color = bd.Color(0.24, 0.29, 0.36, 1.0)
            top_c = bd.import_step(str(top_step))
            top_c.label = "Shell2Eprj_Top_Lid"
            top_c.color = bd.Color(0.28, 0.62, 0.92, 0.40)
            children_colored.extend([bot_c, top_c])
            bd.export_step(
                bd.Compound(children=children_colored, label="Shell2Eprj_Colored_Assembly"),
                str(colored_asm_step),
            )
        except Exception:
            colored_asm_step = None

    total_ms = round((time.perf_counter() - t_gen0) * 1000.0, 2)
    return {
        "ok": True,
        "shell_shape_kind": shell_shape_kind,
        "process": proc_key,
        "process_preset": preset,
        "wall_thickness_mm": round(wall, 3),
        "applied_xy_clearance_mm": round(xy_clr, 3),
        "applied_snap_tol_mm": round(snap_tol, 3),
        "boss_count": boss_count,
        "anti_fool_key": key_added,
        "snap_fit_applied": snap_applied,
        "vent_count": vent_count,
        "carved_side_ports": carved_ports,
        "carved_top_cutouts": carved_top,
        "bbox_mm": shell_bbox_mm,
        "bottom_step": str(bot_step),
        "top_step": str(top_step),
        "assembly_step": str(asm_step),
        "colored_assembly_step": str(colored_asm_step) if colored_asm_step else None,
        "colored_step_mode": colored_step_mode,
        "colored_step_note": colored_step_note,
        "bottom_stl": str(bot_stl),
        "top_stl": str(top_stl),
        "print_pack_3mf": three_mf_info,
        "eco_incremental": {
            "base_brep_hit": incremental_brep_hit,
            "reused_halves": reused_halves,
            "carved_halves": carved_halves,
            "geometry_rebuild_ms": geometry_rebuild_ms,
            "total_ms": total_ms,
            "cache_dir": str(cache_dir),
        },
        "z_bounds_mm": {
            "bottom_outer": round(z_bot_outer, 3),
            "bottom_inner": round(z_bot_inner, 3),
            "split_plane": round(z_split, 3),
            "base_top_inner": round(z_base_inner, 3),
            "base_top_outer": round(z_base_outer, 3),
            "top_inner": round(z_top_inner, 3),
            "top_outer": round(z_top_outer, 3),
        },
        "metrics": metrics_dict,
        "v3_features": v3_features_dict,
    }


build_conformal_enclosure = generate_conformal_enclosure
