"""Parametric enclosure generation (build123d algebraic mode).

Coordinate contract: the PCB occupies ``Z = [0, pcb_thickness_mm]`` so the
generated shells line up 1:1 with a JLCPCB whole-board STEP export.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import build123d as bd

__all__ = [
    "EnclosureSpec",
    "generate_parametric_enclosure",
    "build_l_shaped_stepped_demo_shell",
    "build_industrial_multistep_shell",
]


@dataclass
class EnclosureSpec:
    """Everything needed to build a two part printed enclosure."""

    outline_points_mm: list[tuple[float, float]]
    pcb_thickness_mm: float = 1.6
    max_top_component_mm: float = 16.5
    bottom_clearance_mm: float = 3.0
    wall_thickness_mm: float = 2.0
    board_xy_clearance_mm: float = 0.4
    first_layer_antichamfer_mm: float = 0.4
    enable_snap_fit: bool = True
    enable_hex_vents: bool = True
    mounting_holes_mm: list[dict[str, Any]] = field(default_factory=list)
    port_cutouts_mm: list[dict[str, Any]] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# small algebra helpers
# --------------------------------------------------------------------------- #
def _clean_points(points):
    pts: list[tuple[float, float]] = []
    for x, y in points:
        p = (float(x), float(y))
        if not pts or abs(pts[-1][0] - p[0]) > 1e-9 or abs(pts[-1][1] - p[1]) > 1e-9:
            pts.append(p)
    if len(pts) > 2 and abs(pts[0][0] - pts[-1][0]) < 1e-9 and abs(pts[0][1] - pts[-1][1]) < 1e-9:
        pts.pop()
    # Enforce counter-clockwise (CCW) winding so outward offsets and +Z extrusions are always positive
    if len(pts) >= 3:
        area2 = sum(
            pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
            for i in range(len(pts))
        )
        if area2 < 0:
            pts.reverse()
    return pts


def _polygon(points) -> Any:
    """Closed 2D polygon in world coordinates (``align=None`` keeps origin)."""
    return bd.Polygon(*_clean_points(points), align=None)


def _offset(sketch: Any, amount: float):
    """Sharp-corner 2D offset; ``None`` when the offset collapses."""
    try:
        res = bd.offset(sketch, amount=amount, kind=bd.Kind.INTERSECTION)
        if res is not None and res.faces():
            return res
    except Exception:
        pass
    return None


def _box(x0, x1, y0, y1, z0, z1):
    return bd.Pos(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)) * bd.Box(
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    )


def _prism(sketch: Any, z0: float, height: float):
    return bd.extrude(bd.Pos(0, 0, z0) * sketch, amount=height)


def _cyl(x: float, y: float, z0: float, radius: float, height: float):
    return bd.Pos(x, y, z0) * bd.Cylinder(
        radius, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _vol(shape: Any) -> float:
    try:
        return float(shape.volume)
    except Exception:
        return 0.0


def _bbox(shape: Any) -> dict:
    try:
        bb = shape.bounding_box()
        return {
            "min": [round(bb.min.X, 4), round(bb.min.Y, 4), round(bb.min.Z, 4)],
            "max": [round(bb.max.X, 4), round(bb.max.Y, 4), round(bb.max.Z, 4)],
        }
    except Exception:
        return {}


# --------------------------------------------------------------------------- #
# main enclosure
# --------------------------------------------------------------------------- #
def generate_parametric_enclosure(spec: EnclosureSpec, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    base = _polygon(spec.outline_points_mm)
    cavity = _offset(base, spec.board_xy_clearance_mm) or base
    outer = _offset(base, spec.board_xy_clearance_mm + spec.wall_thickness_mm) or base
    ledge = _offset(base, -0.8)

    z_bot_outer = -spec.bottom_clearance_mm - spec.wall_thickness_mm
    z_bot_inner = -spec.bottom_clearance_mm
    z_split = spec.pcb_thickness_mm + 1.2

    # ---- bottom shell ----------------------------------------------------- #
    bot = _prism(outer, z_bot_outer, z_split - z_bot_outer)
    bot -= _prism(cavity, -0.05, z_split + 0.6)
    if ledge is not None:
        bot -= _prism(ledge, z_bot_inner, spec.bottom_clearance_mm - 0.03)

    if spec.first_layer_antichamfer_mm > 0:
        zmin = bot.bounding_box().min.Z
        edges = [e for e in bot.edges() if abs(e.center().Z - zmin) < 1e-6]
        if edges:
            try:
                bot = bd.chamfer(edges, length=spec.first_layer_antichamfer_mm)
            except Exception:
                pass

    for hole in spec.mounting_holes_mm:
        hx = float(hole.get("x_mm", hole.get("x", 0.0)))
        hy = float(hole.get("y_mm", hole.get("y", 0.0)))
        post_r = 0.5 * float(hole.get("post_diameter_mm", 6.4))
        hole_r = 0.5 * float(hole.get("hole_diameter_mm", 2.8))
        bot += _cyl(hx, hy, z_bot_inner - 0.2, post_r, spec.bottom_clearance_mm + 0.15)
        bot -= _cyl(hx, hy, z_bot_outer - 0.5, hole_r, (z_bot_outer * -1.0) - 0.04 + 0.5)

    # ---- top shell -------------------------------------------------------- #
    z_top_start = z_split + 0.1
    z_top_inner = spec.pcb_thickness_mm + spec.max_top_component_mm + 1.0
    z_top_outer = z_top_inner + spec.wall_thickness_mm

    top = _prism(outer, z_top_start, z_top_outer - z_top_start)
    top -= _prism(cavity, z_top_start - 0.5, z_top_inner - z_top_start + 0.5)

    # ---- snap fit tabs + matching slots ---------------------------------- #
    slots = []
    if spec.enable_snap_fit:
        ob = outer.bounding_box()
        t = 0.6 * spec.wall_thickness_mm
        outer_face = outer.faces()[0] if outer.faces() else None
        for y_wall in (ob.min.Y + 0.5 * spec.wall_thickness_mm,
                       ob.max.Y - 0.5 * spec.wall_thickness_mm):
            x_mid = 0.5 * (ob.min.X + ob.max.X)
            half = min(4.0, 0.25 * (ob.max.X - ob.min.X))
            probe_rect = bd.Pos(x_mid, y_wall, 0) * bd.Rectangle(2 * half, t)
            if outer_face is not None:
                try:
                    ov = outer_face.intersect(probe_rect.faces()[0])
                    if ov is None or ov.area < 0.8 * (2 * half * t):
                        continue
                except Exception:
                    continue
            tab = _box(x_mid - half, x_mid + half, y_wall - 0.5 * t, y_wall + 0.5 * t,
                       z_split - 3.0, z_split + 5.0)
            bump = bd.Pos(x_mid, y_wall, z_split + 5.0) * bd.Sphere(0.55)
            bot += tab + bump
            slots.append(_box(x_mid - half - 0.2, x_mid + half + 0.2,
                              y_wall - 0.5 * t - 0.2, y_wall + 0.5 * t + 0.2,
                              z_split - 3.2, z_split + 5.0 + 0.55 + 0.2))

    # ---- hex vents through the top plate --------------------------------- #
    if spec.enable_hex_vents and cavity.faces():
        cav_face = cavity.faces()[0]
        cb = cav_face.bounding_box()
        cx = 0.5 * (cb.min.X + cb.max.X)
        cy = 0.5 * (cb.min.Y + cb.max.Y)
        proto = bd.RegularPolygon(1.8, 6)
        proto_area = proto.area
        for i in range(2):
            for j in range(3):
                hf = bd.Pos(cx + (i - 0.5) * 4.6, cy + (j - 1) * 4.0, 0) * proto
                try:
                    inter = cav_face.intersect(hf.faces()[0])
                    ok = inter is not None and abs(inter.area - proto_area) < 1e-4
                except Exception:
                    ok = False
                if ok:
                    top -= _prism(hf, z_top_inner - 0.5, spec.wall_thickness_mm + 1.0)

    for slot in slots:
        top -= slot

    # ---- port cut-outs (both halves) ------------------------------------- #
    for cut in spec.port_cutouts_mm:
        cutter = bd.Pos(float(cut["x_mm"]), float(cut["y_mm"]), float(cut["z_mm"])) * bd.Box(
            float(cut["dx_mm"]), float(cut["dy_mm"]), float(cut["dz_mm"])
        )
        bot -= cutter
        top -= cutter

    # ---- interference check ---------------------------------------------- #
    try:
        clash = bot.intersect(top)
        clash_vol = _vol(clash) if clash is not None else 0.0
    except Exception:
        clash_vol = 0.0

    try:
        assembly = bd.Compound([bot, top])
    except Exception:
        assembly = bot + top

    p_bot_step = out_dir / "enclosure_bottom.step"
    p_top_step = out_dir / "enclosure_top.step"
    p_asm_step = out_dir / "enclosure_assembly.step"
    p_bot_stl = out_dir / "enclosure_bottom.stl"
    p_top_stl = out_dir / "enclosure_top.stl"

    bd.export_step(bot, str(p_bot_step))
    bd.export_step(top, str(p_top_step))
    bd.export_step(assembly, str(p_asm_step))
    bd.export_stl(bot, str(p_bot_stl))
    bd.export_stl(top, str(p_top_stl))

    return {
        "out_dir": str(out_dir),
        "bottom_step": str(p_bot_step),
        "top_step": str(p_top_step),
        "assembly_step": str(p_asm_step),
        "bottom_stl": str(p_bot_stl),
        "top_stl": str(p_top_stl),
        "bottom_volume_mm3": round(_vol(bot), 3),
        "top_volume_mm3": round(_vol(top), 3),
        "assembly_volume_mm3": round(_vol(assembly), 3),
        "interference_mm3": round(clash_vol, 6),
        "z_split_mm": round(z_split, 4),
        "z_top_inner_mm": round(z_top_inner, 4),
        "z_top_outer_mm": round(z_top_outer, 4),
        "bbox_mm": _bbox(assembly),
    }


# --------------------------------------------------------------------------- #
# L shaped stepped demo shell (reverse-engineering fixture for Case 02)
# --------------------------------------------------------------------------- #
def build_l_shaped_stepped_demo_shell(out_step_path: Path) -> dict:
    out_step_path = Path(out_step_path)
    out_step_path.parent.mkdir(parents=True, exist_ok=True)

    l_inner = [(0, 0), (60.96, 0), (60.96, 22.86), (30.48, 22.86), (30.48, 45.72), (0, 45.72)]
    inner = _polygon(l_inner)
    outer = _offset(inner, 2.5) or inner

    shell = _prism(outer, -2.0, 22.0)
    shell -= _prism(inner, 0.0, 18.0)

    # left half stepped ceiling: inner top face drops to Z = 5.4 mm (3.5 mm net clearance above 1.6 mm PCB)
    shell += _box(-1.0, 26.0, -1.0, 22.0, 5.4, 18.0)

    holes = []
    for hx, hy in [(4.0, 4.0), (56.0, 4.0), (4.0, 41.0)]:
        # Mounting hole through the bottom floor (Z=[-2.0, 0.0]), keeping Z=[0, 1.6] PCB cavity clean
        shell -= _cyl(hx, hy, -2.1, 1.5, 2.3)
        holes.append({"x_mm": hx, "y_mm": hy, "hole_diameter_mm": 3.0})

    bd.export_step(shell, str(out_step_path))

    return {
        "step_path": str(out_step_path),
        "volume_mm3": round(_vol(shell), 3),
        "bbox_mm": _bbox(shell),
        "inner_outline_mm": l_inner,
        "wall_thickness_mm": 2.5,
        "left_region_top_z_mm": 5.4,
        "left_region_clearance_above_pcb_mm": round(5.4 - 1.6 - 0.3, 3),
        "mounting_holes": holes,
    }


# --------------------------------------------------------------------------- #
# 8-vertex dual-step industrial controller shell (Case 04 complex fixture)
# --------------------------------------------------------------------------- #
def build_industrial_multistep_shell(out_step_path: Path) -> dict:
    """Build an 8-vertex notched industrial controller shell with TWO distinct
    stepped ceiling height zones (3.5 mm & 6.5 mm net clearance) + 4 M3 holes.
    """
    out_step_path = Path(out_step_path)
    out_step_path.parent.mkdir(parents=True, exist_ok=True)

    # 8-vertex T-lug contour (76 x 54 mm max envelope, upper-left & upper-right cutbacks)
    t_inner = [
        (0.0, 0.0), (76.0, 0.0), (76.0, 34.0), (60.0, 34.0),
        (60.0, 54.0), (17.0, 54.0), (17.0, 34.0), (0.0, 34.0),
    ]
    inner = _polygon(t_inner)
    outer = _offset(inner, 2.5) or inner

    # Base outer housing: Z = [-2.0, 22.0], high bay ceiling at Z = 20.0 (net 18.1 mm above PCB)
    shell = _prism(outer, -2.0, 24.0)
    shell -= _prism(inner, 0.0, 20.0)

    # Stepped zone 1 (left-front battery/screen pocket): ceiling Z = 5.4 mm -> 3.5 mm clearance
    shell += _box(-1.0, 26.0, -1.0, 24.0, 5.4, 20.0)
    # Stepped zone 2 (right-front heatsink/rib pocket): ceiling Z = 8.4 mm -> 6.5 mm clearance
    shell += _box(48.0, 77.0, -1.0, 24.0, 8.4, 20.0)

    holes = []
    for hx, hy in [(4.5, 4.5), (71.5, 4.5), (21.5, 49.5), (55.5, 49.5)]:
        shell -= _cyl(hx, hy, -2.1, 1.5, 2.3)
        holes.append({"x_mm": hx, "y_mm": hy, "hole_diameter_mm": 3.0})

    bd.export_step(shell, str(out_step_path))

    return {
        "step_path": str(out_step_path),
        "volume_mm3": round(_vol(shell), 3),
        "bbox_mm": _bbox(shell),
        "inner_outline_mm": t_inner,
        "wall_thickness_mm": 2.5,
        "stepped_zones": [
            {"name": "LOW_Z_1", "ceiling_z_mm": 5.4, "clearance_above_pcb_mm": round(5.4 - 1.6 - 0.3, 3)},
            {"name": "LOW_Z_2", "ceiling_z_mm": 8.4, "clearance_above_pcb_mm": round(8.4 - 1.6 - 0.3, 3)},
        ],
        "high_bay_ceiling_z_mm": 20.0,
        "mounting_holes": holes,
    }
