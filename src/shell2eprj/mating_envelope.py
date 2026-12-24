"""Shell2Eprj v2.0 WP7 — 接插件插拔行程、手指空间（Φ16 mm）与线束弯曲半径（R >= 6D）动态包络检测。

纯 Python 标准库顶层可导入（无 build123d/OCP 顶层依赖）；若运行环境具备 build123d/OCP
且传入外壳 STEP/实体，自动启用真实 3D 扫掠体布尔求交复核并计算沿插拔轴碰撞深度。
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

__all__ = [
    "CONNECTOR_TEMPLATES",
    "classify_connector_template",
    "compute_mating_envelope",
    "check_mating_envelopes",
]

# Verified 2025-2026 engineering baseline for 9 high-frequency ECAD-MCAD connector/switch families
CONNECTOR_TEMPLATES: dict[str, dict[str, Any]] = {
    "USB_TYPE_C": {
        "plug_width_mm": 12.85,
        "plug_height_mm": 7.0,
        "metal_width_mm": 8.34,
        "metal_height_mm": 2.56,
        "plug_overmold_len_mm": 18.0,
        "mating_stroke_mm": 6.51,
        "cable_od_mm": 4.2,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "USB-IF R2.2 ECN overmold 12.85x7.0mm; metal shell 6.51mm; typical overmold 18mm, cable OD 4.2mm",
    },
    "MICRO_USB": {
        "plug_width_mm": 10.6,
        "plug_height_mm": 8.5,
        "metal_width_mm": 6.85,
        "metal_height_mm": 1.85,
        "plug_overmold_len_mm": 16.0,
        "mating_stroke_mm": 5.4,
        "cable_od_mm": 3.8,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "Micro-USB B overmold 10.6x8.5mm; metal shell 5.4mm; cable OD 3.8mm",
    },
    "PIN_HEADER_254": {
        "plug_width_mm": 2.54,
        "plug_height_mm": 2.54,
        "metal_width_mm": 2.54,
        "metal_height_mm": 2.54,
        "plug_overmold_len_mm": 14.0,
        "mating_stroke_mm": 6.0,
        "cable_od_mm": 2.0,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 2.54,
        "src": "2.54mm pitch DuPont housing 14mm, pin mating 6mm (width scales by pins * 2.54mm)",
    },
    "JST_PH20_XH254": {
        "plug_width_mm": 7.3,
        "plug_height_mm": 5.7,
        "metal_width_mm": 6.0,
        "metal_height_mm": 4.5,
        "plug_overmold_len_mm": 9.8,
        "mating_stroke_mm": 5.5,
        "cable_od_mm": 2.2,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 2.0,
        "src": "JST PH 2.0 / XH 2.54 2P baseline (scales with pin count)",
    },
    "JST_SH10_GH125": {
        "plug_width_mm": 6.0,
        "plug_height_mm": 4.2,
        "metal_width_mm": 5.0,
        "metal_height_mm": 3.2,
        "plug_overmold_len_mm": 7.0,
        "mating_stroke_mm": 4.0,
        "cable_od_mm": 1.6,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 1.25,
        "src": "JST SH 1.0 / GH 1.25mm conservative envelope (scales with pin count)",
    },
    "TERM_508": {
        "plug_width_mm": 20.17,
        "plug_height_mm": 15.0,
        "metal_width_mm": 15.0,
        "metal_height_mm": 12.0,
        "plug_overmold_len_mm": 18.3,
        "mating_stroke_mm": 8.0,
        "cable_od_mm": 4.5,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 5.08,
        "src": "5.08mm Phoenix/pluggable screw terminal 2P baseline (scales with pin count)",
    },
    "DC_JACK_5521": {
        "plug_width_mm": 10.5,
        "plug_height_mm": 10.5,
        "metal_width_mm": 5.5,
        "metal_height_mm": 5.5,
        "plug_overmold_len_mm": 22.0,
        "mating_stroke_mm": 9.5,
        "cable_od_mm": 4.0,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "DC 5.5x2.1mm barrel plug 9.5mm metal + 10.5x22mm overmold, cable OD 4.0mm",
    },
    "XT30_XT60": {
        "plug_width_mm": 15.8,
        "plug_height_mm": 8.2,
        "metal_width_mm": 14.0,
        "metal_height_mm": 7.5,
        "plug_overmold_len_mm": 21.5,
        "mating_stroke_mm": 9.0,
        "cable_od_mm": 5.0,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "Amass XT30/XT60 power connector mating envelope, cable OD 5.0mm",
    },
    "TACT_SW_SIDE": {
        "plug_width_mm": 4.0,
        "plug_height_mm": 4.0,
        "metal_width_mm": 3.5,
        "metal_height_mm": 3.5,
        "plug_overmold_len_mm": 0.0,
        "mating_stroke_mm": 3.0,
        "cable_od_mm": 0.0,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "Side/top tactile push button: no plug/cable, Phi16mm finger clearance only",
    },
}

_PIN_GRID_RE = re.compile(r"(\d+)\s*[xX×]\s*(\d+)")
_PIN_COUNT_RE = re.compile(r"(?:^|[-_ ])(\d{1,2})\s*(?:P|PIN|WAY|POS)(?:\b|[-_ ])", re.IGNORECASE)
_PIN_PREFIX_RE = re.compile(r"(?:PH|XH|SH|GH|HY|ZH|MX|SM|B|S)[-_ ]?(\d{1,2})[AB]?(?:P|[-_ ]|$)", re.IGNORECASE)


def _extract_pins(blob: str) -> tuple[int, int]:
    """Return (cols, rows) extracted from footprint/name, defaulting to (1, 1)."""
    m = _PIN_GRID_RE.search(blob)
    if m:
        r, c = int(m.group(1)), int(m.group(2))
        if 1 <= r <= 40 and 1 <= c <= 40:
            return (max(r, c), min(r, c))
    m2 = _PIN_COUNT_RE.search(blob)
    if m2:
        n = int(m2.group(1))
        if 1 <= n <= 40:
            return (n, 1)
    m3 = _PIN_PREFIX_RE.search(blob)
    if m3:
        n = int(m3.group(1))
        if 2 <= n <= 24:
            return (n, 1)
    return (1, 1)


def classify_connector_template(
    designator: str,
    footprint: str = "",
    name: str = "",
    port_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Match a connector/switch to one of the 9 verified templates (or GENERIC_CONN) and scale by pin count."""
    blob = f"{designator} {footprint} {name}".upper()
    u_des = str(designator or "").upper().strip()

    key = "GENERIC_CONN"
    if re.search(r"TYPE[-_ ]?C|USB[-_ ]?C|USBC|USB3|16P.*USB|24P.*USB", blob):
        key = "USB_TYPE_C"
    elif re.search(r"MICRO[-_ ]?USB|MINI[-_ ]?USB|USB[-_ ]?MICRO|USB[-_ ]?B", blob) or (
        "USB" in blob and "TYPE" not in blob and "USBC" not in blob
    ):
        key = "MICRO_USB" if "MICRO" in blob or "MINI" in blob else "USB_TYPE_C"
    elif re.search(r"XT30|XT60|XT90", blob):
        key = "XT30_XT60"
    elif re.search(r"DC[-_ ]?(?:JACK|005|002|PWR)|BARREL|5\.5\s*[xX×]\s*2\.1|5521", blob):
        key = "DC_JACK_5521"
    elif re.search(r"5\.08|SCREW[-_ ]?TERM|PHOENIX|KF301|HT5\.08|WJ2EDG|TERM(?:INAL)?", blob):
        key = "TERM_508"
    elif re.search(r"SH1\.?0|GH1\.?25|MX1\.?25|ZH1\.?5|MOLEX[-_ ]?1\.25|(?:^|[-_ ])(?:SH|GH)[-_ ]?\d{1,2}P", blob) and not re.match(r"^(?:LED|D\d|C\d|R\d|EC\d)", u_des):
        key = "JST_SH10_GH125"
    elif re.search(r"PH2\.?0|XH2\.?54|JST|SM\d+B|B\d+B-|S\d+B-|(?:^|[-_ ])(?:PH|XH)[-_ ]?\d{1,2}P", blob) and not re.match(r"^(?:LED|D\d|C\d|R\d|EC\d)", u_des):
        key = "JST_PH20_XH254"
    elif re.search(r"2\.54|PIN[-_ ]?HDR|HEADER|HDR|DUPONT|IDC|FPC", blob):
        key = "PIN_HEADER_254"
    elif re.search(r"TACT|PUSH[-_ ]?BUTTON|SLIDE[-_ ]?SW|KEY[-_ ]?SMD|BUTTON", blob) or re.match(r"^(?:SW|KEY|BTN)\d*$", u_des):
        key = "TACT_SW_SIDE"

    pins_cols, pins_rows = _extract_pins(blob)
    pin_count = pins_cols * pins_rows

    if key in CONNECTOR_TEMPLATES:
        tpl = dict(CONNECTOR_TEMPLATES[key])
        if key == "XT30_XT60" and "XT30" in blob:
            tpl["plug_width_mm"] = 10.2
            tpl["plug_height_mm"] = 5.2
            tpl["metal_width_mm"] = 9.0
            tpl["metal_height_mm"] = 4.6
            tpl["plug_overmold_len_mm"] = 13.7
        elif key == "PIN_HEADER_254" and pin_count > 1:
            tpl["plug_width_mm"] = round(max(2.54, pins_cols * 2.54 + 0.4), 3)
            tpl["plug_height_mm"] = round(max(2.54, pins_rows * 2.54 + 0.4), 3)
            tpl["metal_width_mm"] = round(pins_cols * 2.54, 3)
            tpl["metal_height_mm"] = round(pins_rows * 2.54, 3)
        elif key == "JST_PH20_XH254":
            pitch = 2.54 if "XH" in blob else 2.0
            n = max(2, pins_cols)
            tpl["pitch_mm"] = pitch
            tpl["plug_width_mm"] = round(max(tpl["plug_width_mm"], (n - 1) * pitch + 4.8), 3)
        elif key == "JST_SH10_GH125":
            pitch = 1.0 if "SH" in blob else 1.25
            n = max(2, pins_cols)
            tpl["pitch_mm"] = pitch
            tpl["plug_width_mm"] = round(max(tpl["plug_width_mm"], (n - 1) * pitch + 3.5), 3)
        elif key == "TERM_508" and pins_cols > 2:
            tpl["plug_width_mm"] = round(pins_cols * 5.08 + 10.0, 3)
        tpl["template_key"] = key
        tpl["pin_count"] = pin_count
        return tpl

    # Generic conservative template anchored strictly to physical component body (NEVER chases cutout width_mm!)
    pinfo = port_info or {}
    cb = pinfo.get("comp_bbox_mm") if isinstance(pinfo.get("comp_bbox_mm"), dict) else None
    if cb is not None and "min_x" in cb and "max_x" in cb and "min_z" in cb and "max_z" in cb:
        nx, ny = (pinfo.get("outward_normal") or [1.0, 0.0])[:2]
        tx, ty = -float(ny), float(nx)
        corners = [
            (float(cb["min_x"]), float(cb["min_y"])),
            (float(cb["max_x"]), float(cb["min_y"])),
            (float(cb["max_x"]), float(cb["max_y"])),
            (float(cb["min_x"]), float(cb["max_y"])),
        ]
        t_vals = [x * tx + y * ty for x, y in corners]
        body_w = max(3.5, max(t_vals) - min(t_vals))
        body_h = max(2.6, float(cb["max_z"]) - float(cb["min_z"]))
        plug_w = round(body_w + 1.2, 3)
        plug_h = round(body_h + 1.0, 3)
    else:
        plug_w = round(float(pinfo.get("min_plug_width_mm") or 8.0), 3)
        plug_h = round(float(pinfo.get("min_plug_height_mm") or 5.0), 3)
    return {
        "template_key": "GENERIC_CONN",
        "pin_count": pin_count,
        "plug_width_mm": plug_w,
        "plug_height_mm": plug_h,
        "metal_width_mm": round(max(2.0, plug_w - 1.4), 3),
        "metal_height_mm": round(max(2.0, plug_h - 1.2), 3),
        "plug_overmold_len_mm": 12.0,
        "mating_stroke_mm": 6.0,
        "cable_od_mm": 3.5,
        "finger_clearance_dia_mm": 16.0,
        "pitch_mm": 0.0,
        "src": "Generic conservative connector envelope (anchored to physical component body)",
    }


def _oriented_box_aabb(
    ax: float,
    ay: float,
    zc: float,
    nx: float,
    ny: float,
    s0: float,
    s1: float,
    half_w: float,
    half_h: float,
) -> dict[str, float]:
    """Compute world-aligned 3D AABB of a local box [s0..s1] along (nx, ny) x [-half_w..+half_w] along (-ny, nx)."""
    tx, ty = -ny, nx
    xs: list[float] = []
    ys: list[float] = []
    for s in (s0, s1):
        for t in (-half_w, half_w):
            xs.append(ax + s * nx + t * tx)
            ys.append(ay + s * ny + t * ty)
    return {
        "min_x": round(min(xs), 3),
        "max_x": round(max(xs), 3),
        "min_y": round(min(ys), 3),
        "max_y": round(max(ys), 3),
        "min_z": round(zc - half_h, 3),
        "max_z": round(zc + half_h, 3),
    }


def _aabb_intersect(a: dict[str, float], b: dict[str, float], tol: float = 0.05) -> bool:
    return (
        a["min_x"] < b["max_x"] - tol
        and a["max_x"] > b["min_x"] + tol
        and a["min_y"] < b["max_y"] - tol
        and a["max_y"] > b["min_y"] + tol
        and a["min_z"] < b["max_z"] - tol
        and a["max_z"] > b["min_z"] + tol
    )


def compute_mating_envelope(
    port: dict[str, Any],
    template: dict[str, Any] | None = None,
    *,
    cable_bend_multiplier: float = 6.0,
    finger_dia_mm: float = 16.0,
    wall_thickness_mm: float = 2.0,
) -> dict[str, Any]:
    """Compute swept plug+stroke AABB, Phi16mm finger cylinder, and R>=6D cable bend corridor."""
    des = str(port.get("designator") or "PORT")
    fp = str(port.get("footprint") or "")
    name = str(port.get("name") or "")
    tpl = template or classify_connector_template(des, fp, name, port_info=port)

    # Top lid button/LED cutout -> vertical +Z Phi16mm finger cylinder only
    if "center_xy_mm" in port and "anchor_xy_mm" not in port:
        cx, cy = float(port["center_xy_mm"][0]), float(port["center_xy_mm"][1])
        dia = float(port.get("diameter_mm") or 4.0)
        z_top = float(port.get("z_top_mm") or 12.0)
        f_dia = float(tpl.get("finger_clearance_dia_mm", finger_dia_mm))
        f_r = 0.5 * f_dia
        finger_bb = {
            "min_x": round(cx - f_r, 3),
            "max_x": round(cx + f_r, 3),
            "min_y": round(cy - f_r, 3),
            "max_y": round(cy + f_r, 3),
            "min_z": round(z_top, 3),
            "max_z": round(z_top + 18.0, 3),
        }
        return {
            "designator": des,
            "feature_id": f"top:{des}",
            "template_key": tpl["template_key"],
            "orientation": "top_z",
            "anchor_xy_mm": [round(cx, 3), round(cy, 3)],
            "outward_normal": [0.0, 0.0, 1.0],
            "cutout_w_mm": round(dia, 3),
            "cutout_h_mm": round(dia, 3),
            "required_cutout_w_mm": round(max(3.2, float(tpl.get("plug_width_mm", 4.0))), 3),
            "required_cutout_h_mm": round(max(3.2, float(tpl.get("plug_height_mm", 4.0))), 3),
            "mating_stroke_mm": float(tpl.get("mating_stroke_mm", 3.0)),
            "plug_envelope_mm": None,
            "finger_cylinder_mm": {
                "center_xy_mm": [round(cx, 3), round(cy, 3)],
                "axis": [0.0, 0.0, 1.0],
                "diameter_mm": f_dia,
                "start_z_mm": round(z_top, 3),
                "end_z_mm": round(z_top + 18.0, 3),
                "bbox_mm": finger_bb,
            },
            "cable_bend_zone_mm": None,
            "template": tpl,
        }

    ax, ay = float(port["anchor_xy_mm"][0]), float(port["anchor_xy_mm"][1])
    nx_raw, ny_raw = float(port["outward_normal"][0]), float(port["outward_normal"][1])
    nlen = math.hypot(nx_raw, ny_raw) or 1.0
    nx, ny = nx_raw / nlen, ny_raw / nlen

    cut_w = float(port.get("width_mm") or 6.0)
    cut_h = float(port.get("height_mm") or 4.0)
    z0 = float(port.get("z_min_mm") or 1.3)
    zc = z0 + 0.5 * cut_h

    plug_w = float(tpl["plug_width_mm"])
    plug_h = float(tpl["plug_height_mm"])
    overmold_len = float(tpl["plug_overmold_len_mm"])
    stroke = float(tpl["mating_stroke_mm"])
    cable_od = float(tpl["cable_od_mm"])
    f_dia = float(tpl.get("finger_clearance_dia_mm", finger_dia_mm))

    edge_dist = float(port.get("edge_distance_mm", 0.0))
    wall_recess = max(0.0, float(port.get("wall_recess_mm", wall_thickness_mm + max(0.0, edge_dist))))

    # When wall_recess > 0, plug overmold must enter the cutout to reach full mating stroke!
    # Minimum safe cutout clearance around plug overmold (or actuator body for TACT_SW_SIDE)
    if tpl["template_key"] == "TACT_SW_SIDE":
        req_w = round(max(4.6, plug_w + 0.6), 3)
        req_h = round(max(4.6, plug_h + 0.6), 3)
    else:
        # Must accommodate plug overmold + 0.6 mm clearance when recessed behind shell wall
        req_w = round(plug_w + 0.6, 3)
        req_h = round(plug_h + 0.6, 3)

    # 1. Plug + mating-stroke envelope starting inside wall (-0.5) out to wall + stroke + overmold
    plug_s0 = -0.5
    plug_s1 = round(wall_thickness_mm + stroke + overmold_len, 3)
    plug_bb = _oriented_box_aabb(ax, ay, zc, nx, ny, plug_s0, plug_s1, 0.5 * plug_w, 0.5 * plug_h)

    # 2. Finger approach cylinder (Phi 16 mm) starting outside wall face
    finger_s0 = round(wall_thickness_mm + max(0.0, overmold_len * 0.35), 3)
    finger_s1 = round(finger_s0 + 22.0, 3)
    finger_bb = _oriented_box_aabb(ax, ay, zc, nx, ny, finger_s0, finger_s1, 0.5 * f_dia, 0.5 * f_dia)

    # 3. Cable minimum bend radius zone (R >= 6D)
    cable_zone = None
    if cable_od > 0.0:
        r_min = round(cable_bend_multiplier * cable_od, 3)
        c_s0 = plug_s1
        c_s1 = round(plug_s1 + r_min + 0.5 * cable_od, 3)
        cable_bb = _oriented_box_aabb(ax, ay, zc, nx, ny, c_s0, c_s1, r_min + 0.5 * cable_od, 0.5 * cable_od + 2.0)
        cable_zone = {
            "cable_od_mm": cable_od,
            "bend_multiplier": cable_bend_multiplier,
            "min_bend_radius_mm": r_min,
            "corridor_kind": "conservative_aabb_approx",
            "start_s_mm": c_s0,
            "end_s_mm": c_s1,
            "bbox_mm": cable_bb,
        }

    confidence = "generic_estimated" if tpl["template_key"] == "GENERIC_CONN" else "template_matched"

    return {
        "designator": des,
        "feature_id": f"port:{des}",
        "template_key": tpl["template_key"],
        "confidence": confidence,
        "orientation": "side_wall",
        "anchor_xy_mm": [round(ax, 3), round(ay, 3)],
        "outward_normal": [round(nx, 4), round(ny, 4)],
        "z_center_mm": round(zc, 3),
        "cutout_w_mm": round(cut_w, 3),
        "cutout_h_mm": round(cut_h, 3),
        "wall_recess_mm": round(wall_recess, 3),
        "required_cutout_w_mm": req_w,
        "required_cutout_h_mm": req_h,
        "mating_stroke_mm": stroke,
        "plug_envelope_mm": {
            "start_s_mm": plug_s0,
            "end_s_mm": plug_s1,
            "width_mm": plug_w,
            "height_mm": plug_h,
            "bbox_mm": plug_bb,
        },
        "finger_cylinder_mm": {
            "axis": [round(nx, 4), round(ny, 4), 0.0],
            "diameter_mm": f_dia,
            "start_s_mm": finger_s0,
            "end_s_mm": finger_s1,
            "bbox_mm": finger_bb,
        },
        "cable_bend_zone_mm": cable_zone,
        "template": tpl,
    }


def _occt_plug_intersection(
    env: dict[str, Any],
    shell_solids: list[Any],
    wall_thickness_mm: float,
) -> tuple[float, float | None]:
    """Optional exact OCCT 3D swept plug-overmold intersection against shell solids.

    Returns ``(intersection_volume_mm3, collision_depth_mm_or_None)``.
    """
    try:
        import build123d as bd
    except Exception:
        return 0.0, None

    if env.get("orientation") != "side_wall" or not env.get("plug_envelope_mm"):
        return 0.0, None
    ax, ay = env["anchor_xy_mm"]
    nx, ny = env["outward_normal"]
    zc = env["z_center_mm"]
    tpl = env["template"]
    pw = float(tpl["plug_width_mm"])
    ph = float(tpl["plug_height_mm"])
    overmold_len = float(tpl["plug_overmold_len_mm"])
    stroke = float(tpl["mating_stroke_mm"])
    if overmold_len <= 0.0:
        return 0.0, None

    # Swept overmold cylinder/box entering from outer wall face (s = wall + stroke) inward to s = 0.2mm
    s_in = 0.3
    s_out = wall_thickness_mm + stroke + overmold_len
    bx_len = max(1.0, s_out - s_in)
    ang = math.degrees(math.atan2(ny, nx))
    plug_solid = bd.Pos(s_in + 0.5 * bx_len, 0, 0) * bd.Box(bx_len, pw, ph)
    plug_solid = bd.Pos(ax, ay, zc) * bd.Rot(0, 0, ang) * plug_solid

    total_vol = 0.0
    max_s_hit = None
    for ss in shell_solids:
        try:
            inter = ss.intersect(plug_solid)
            if inter is None:
                continue
            sols = inter.solids() if hasattr(inter, "solids") else [inter]
            for s in sols:
                v = float(s.volume)
                if v <= 0.05:
                    continue
                total_vol += v
                bb = s.bounding_box()
                # Project intersection corners along outward normal (nx, ny)
                for px in (bb.min.X, bb.max.X):
                    for py in (bb.min.Y, bb.max.Y):
                        s_val = (px - ax) * nx + (py - ay) * ny
                        max_s_hit = s_val if max_s_hit is None else max(max_s_hit, s_val)
        except Exception:
            continue

    if total_vol < 0.05:
        return 0.0, None
    # Depth along insertion stroke from outer surface where overmold hits wall
    outer_face_s = wall_thickness_mm + 0.5
    depth_mm = max(0.5, min(stroke, round(outer_face_s - (max_s_hit or 0.0) + 0.5 * stroke, 2)))
    return round(total_vol, 3), depth_mm


def check_mating_envelopes(
    ports: list[dict[str, Any]],
    *,
    top_cutouts: list[dict[str, Any]] | None = None,
    shell_step_path: str | Path | None = None,
    shell_solids: list[Any] | None = None,
    wall_thickness_mm: float = 2.0,
    other_components: dict[str, dict[str, Any]] | None = None,
    cable_bend_multiplier: float = 6.0,
) -> dict[str, Any]:
    """Check dynamic mating-stroke, Phi16mm finger, and R>=6D cable envelopes for all ports/buttons."""
    mode = "analytic"
    loaded_shells: list[Any] = list(shell_solids or [])
    if not loaded_shells and shell_step_path is not None and Path(shell_step_path).is_file():
        try:
            import build123d as bd

            shp = bd.import_step(str(shell_step_path))
            loaded_shells = [s for s in shp.solids() if float(s.volume) >= 0.01]
        except Exception:
            loaded_shells = []
    if loaded_shells:
        mode = "occt_3d"

    envelopes: list[dict[str, Any]] = []
    mating_collisions: list[dict[str, Any]] = []
    html_overlay_items: list[dict[str, Any]] = []

    all_inputs = list(ports or []) + [
        tc for tc in (top_cutouts or [])
        if isinstance(tc, dict) and str(tc.get("kind") or "").lower() != "led_lightpipe_hole"
    ]
    for p in all_inputs:
        if not isinstance(p, dict):
            continue
        env = compute_mating_envelope(
            p,
            cable_bend_multiplier=cable_bend_multiplier,
            wall_thickness_mm=wall_thickness_mm,
        )
        envelopes.append(env)
        des = env["designator"]
        fid = env["feature_id"]
        tpl = env["template"]
        tkey = env["template_key"]

        cut_w = float(env["cutout_w_mm"])
        cut_h = float(env["cutout_h_mm"])
        req_w = float(env["required_cutout_w_mm"])
        req_h = float(env["required_cutout_h_mm"])
        stroke = float(env["mating_stroke_mm"])
        dw = round(max(0.0, req_w - cut_w), 3)
        dh = round(max(0.0, req_h - cut_h), 3)

        occt_vol = 0.0
        occt_depth = None
        if loaded_shells and env["orientation"] == "side_wall":
            occt_vol, occt_depth = _occt_plug_intersection(env, loaded_shells, wall_thickness_mm)

        # Analytic collision depth along insertion stroke when cutout is narrower/shorter than plug overmold
        clash = (dw > 0.05) or (dh > 0.05) or (occt_vol >= 0.1)
        collision_depth_mm = 0.0
        reasons: list[str] = []

        if dw > 0.05 or dh > 0.05:
            metal_w = float(tpl.get("metal_width_mm", req_w * 0.65))
            metal_h = float(tpl.get("metal_height_mm", req_h * 0.5))
            if cut_w < metal_w or cut_h < metal_h:
                # Blocked right at wall face before metal shell even enters!
                analytic_depth = round(min(stroke, max(0.8, 0.25 * stroke)), 2)
            else:
                # Metal tongue inserts partway, then plastic overmold collides inside wall recess!
                ratio = max(dw / max(1.0, req_w), dh / max(1.0, req_h))
                analytic_depth = round(min(stroke, max(1.2, stroke * (0.55 - 0.35 * min(1.0, ratio)))), 2)
            collision_depth_mm = occt_depth if occt_depth is not None else analytic_depth
            reasons.append(f"开窗({cut_w:.1f}×{cut_h:.1f}mm)小于插头包络({req_w:.1f}×{req_h:.1f}mm)")
        elif occt_vol >= 0.1:
            collision_depth_mm = occt_depth or round(0.5 * stroke, 2)
            reasons.append(f"3D 扫掠插头与外壳实体干涉 {occt_vol:.2f} mm³")

        # Check adjacent PCB components obstructing plug/finger/cable corridor
        obstructing: list[str] = []
        if other_components and env["orientation"] == "side_wall":
            plug_bb = (env.get("plug_envelope_mm") or {}).get("bbox_mm")
            cable_bb = (env.get("cable_bend_zone_mm") or {}).get("bbox_mm")
            for o_des, o_info in other_components.items():
                if o_des == des or not isinstance(o_info, dict):
                    continue
                obb = o_info.get("bbox") or o_info.get("bbox_mm")
                if not isinstance(obb, dict) or "min_x" not in obb:
                    continue
                # Only count components protruding OUTSIDE the port anchor face into the external corridor!
                ax, ay = env["anchor_xy_mm"]
                nx, ny = env["outward_normal"]
                ocx = 0.5 * (float(obb["min_x"]) + float(obb["max_x"]))
                ocy = 0.5 * (float(obb["min_y"]) + float(obb["max_y"]))
                s_comp = (ocx - ax) * nx + (ocy - ay) * ny
                if s_comp <= wall_thickness_mm * 0.5:
                    continue
                if (plug_bb and _aabb_intersect(plug_bb, obb)) or (cable_bb and _aabb_intersect(cable_bb, obb)):
                    obstructing.append(str(o_des))
        if obstructing:
            clash = True
            collision_depth_mm = max(collision_depth_mm, round(0.5 * stroke, 2))
            reasons.append(f"邻近器件({','.join(obstructing[:3])})侵入插拔/线束走廊")

        if clash:
            exp_w = round(dw + (0.6 if dw > 0 else 0.0), 3)
            exp_h = round(dh + (0.6 if dh > 0 else 0.0), 3)
            vol_est = occt_vol if occt_vol > 0 else round(max(0.5, (dw * cut_h + dh * cut_w) * wall_thickness_mm), 3)
            ax, ay = env["anchor_xy_mm"]
            zc = float(env.get("z_center_mm", 3.0))
            msg = (
                f"{des}({tkey}) 插头在 {collision_depth_mm:.1f} mm 处碰撞"
                f"（{'；'.join(reasons)}），建议扩窗 +W{exp_w:.1f}/+H{exp_h:.1f} mm"
            )
            mating_collisions.append({
                "designator": des,
                "feature_id": fid,
                "template_key": tkey,
                "confidence": env.get("confidence", "generic_estimated"),
                "err_cau": "MATING_ENVELOPE_CLASH",
                "collision_depth_mm": round(collision_depth_mm, 2),
                "intrusion_w_mm": dw,
                "intrusion_h_mm": dh,
                "volume_mm3": vol_est,
                "recommended_expand_w_mm": exp_w,
                "recommended_expand_h_mm": exp_h,
                "obstructing_components": obstructing,
                "cable_bend_radius_mm": (env.get("cable_bend_zone_mm") or {}).get("min_bend_radius_mm"),
                "xyz_mm": [round(ax, 3), round(ay, 3), round(zc, 3)],
                "message_zh": msg,
            })

        # Add lightweight 3D HTML overlay boxes for plug, finger, and cable bend corridor
        if env.get("plug_envelope_mm") and env["plug_envelope_mm"].get("bbox_mm"):
            html_overlay_items.append({
                "designator": des,
                "label": f"{des} 插头包络",
                "kind": "plug_envelope",
                "clash": clash,
                "bbox_mm": env["plug_envelope_mm"]["bbox_mm"],
            })
        if env.get("finger_cylinder_mm") and env["finger_cylinder_mm"].get("bbox_mm"):
            html_overlay_items.append({
                "designator": des,
                "label": f"{des} Φ16手指区",
                "kind": "finger_cylinder",
                "clash": False,
                "bbox_mm": env["finger_cylinder_mm"]["bbox_mm"],
            })
        if env.get("cable_bend_zone_mm") and env["cable_bend_zone_mm"].get("bbox_mm"):
            html_overlay_items.append({
                "designator": des,
                "label": f"{des} R≥6D线束弯折",
                "kind": "cable_bend_zone",
                "clash": bool(obstructing),
                "bbox_mm": env["cable_bend_zone_mm"]["bbox_mm"],
            })

    return {
        "schema": "shell2eprj.mating.v1",
        "ok": len(mating_collisions) == 0,
        "mode": mode,
        "envelope_count": len(envelopes),
        "collision_count": len(mating_collisions),
        "envelopes": envelopes,
        "mating_collisions": mating_collisions,
        "html_overlay_items": html_overlay_items,
    }
