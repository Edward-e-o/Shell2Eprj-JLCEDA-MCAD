"""WP24: Shell2Eprj Check — Unified Single-Entry Three-Light Inspection Engine.

Freezes the plain-language ``check()`` contract (`shell2eprj-check.v1`) so any user,
EDA plugin, Web playground, CLI command, or AI agent can inspect an ``.eprj3``,
``.epcb2``, or board snapshot JSON in < 1 second with zero mandatory configuration:

  1. ``fit``     — 装得进吗 (board outline, ports, mounting holes, shell/slot fit)
  2. ``thermal`` — 会发烫吗 (bare-board vs enclosed steady temperature + copper Joule heating)
  3. ``order``   — 能下单吗 (process min-wall floor, fastener engagement, DfAM/coupon & cost est.)

Default user-facing text strictly bans academic/internal jargon (``NSGA-II``, ``Hex8``,
``SARIF``, ``流形``, ``Hypervolume``, ``Churchill-Chu``, ``Galerkin``, ``Von Mises``,
``B-Rep``, ``build123d``). Advanced telemetry is tucked behind ``include_expert=True``.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

from .ecosystem_gate import PROCESS_MIN_WALL_MM
from .eprj3_io import EpcbDocument
from .lite_kernel import (
    _ports_and_hotspots_from_components,
    build_conforming_lid_mesh,
    build_conforming_tray_mesh,
    write_3mf,
    write_binary_stl,
)
from .thermal_physics import solve_enclosure_thermal

__all__ = [
    "CHECK_SCHEMA_VERSION",
    "BANNED_DEFAULT_JARGON",
    "SHELL_FORM_LABELS",
    "PROCESS_LABELS",
    "load_board_context",
    "check",
    "check_board",
    "find_banned_jargon",
]

CHECK_SCHEMA_VERSION = "shell2eprj-check.v1"

BANNED_DEFAULT_JARGON: tuple[str, ...] = (
    "NSGA-II",
    "Hex8",
    "SARIF",
    "流形",
    "2-manifold",
    "Hypervolume",
    "Churchill-Chu",
    "Galerkin",
    "Von Mises",
    "B-Rep",
    "build123d",
    "无后端",
    "纯前端",
)

SHELL_FORM_LABELS: dict[str, str] = {
    "3d_print": "3D 打印 / CNC 一体壳",
    "fr4_sandwich": "嘉立创 FR4 夹心板外壳",
    "alu_extrusion": "标准铝型材卡槽壳 + PCB 面板",
}

PROCESS_LABELS: dict[str, str] = {
    "fdm": "FDM 3D 打印",
    "sla": "光固化树脂（SLA）",
    "mjf": "尼龙烧结（MJF）",
    "cnc": "CNC 铝合金（6061）",
    "injection": "注塑开模（ABS）",
}

_STATUS_RANK = {"green": 0, "yellow": 1, "red": 2}


def _worst_status(*statuses: str) -> str:
    best = "green"
    for s in statuses:
        if _STATUS_RANK.get(s, 0) > _STATUS_RANK[best]:
            best = s
    return best


def find_banned_jargon(payload: Any) -> list[str]:
    """Scan all user-facing strings (excluding ``expert_details``) for banned jargon."""
    hits: list[str] = []

    def _walk(obj: Any, path: str) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "expert_details":
                    continue
                _walk(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for idx, v in enumerate(obj):
                _walk(v, f"{path}[{idx}]")
        elif isinstance(obj, str):
            low = obj.lower()
            for term in BANNED_DEFAULT_JARGON:
                if term.lower() in low:
                    hits.append(f"{path}: contains '{term}'")

    _walk(payload, "$")
    return hits


def _discover_epcb2(target: Path) -> Path | None:
    p = Path(target)
    if p.is_file() and p.suffix.lower() == ".epcb2":
        return p
    search_root = p.parent if p.is_file() else p
    if not search_root.exists():
        return None
    cands = sorted(search_root.rglob("PCB1.epcb2")) or sorted(search_root.rglob("*.epcb2"))
    return cands[0] if cands else None


def load_board_context(source: Path | str) -> dict[str, Any]:
    """Load unified board geometry, holes, components, and source metadata from .eprj3/.epcb2/snapshot."""
    p = Path(source)
    if not p.exists():
        raise FileNotFoundError(f"找不到输入工程或板文件：{p}")

    if p.is_file() and p.suffix.lower() == ".json":
        snap = json.loads(p.read_text(encoding="utf-8"))
        outline = [(float(pt[0]), float(pt[1])) for pt in (snap.get("outline_points_mm") or [])]
        raw_comps = list(snap.get("components") or [])
        holes = [
            {
                "x_mm": float(h.get("x_mm", 0.0)),
                "y_mm": float(h.get("y_mm", 0.0)),
                "diameter_mm": float(h.get("diameter_mm", 3.2)),
                "name": str(h.get("name") or f"MH{idx + 1}"),
            }
            for idx, h in enumerate(snap.get("mounting_holes_mm") or [])
        ]
        board_name = str(snap.get("label") or snap.get("id") or p.stem)
        layers = int(snap.get("pcb_layers") or snap.get("layers") or 4)
        pre_ports = snap.get("side_ports_mm")
        epcb2_path = None
        doc = None
    else:
        epcb2_path = _discover_epcb2(p)
        if epcb2_path is None:
            raise FileNotFoundError(f"目录中未找到 .epcb2 文件：{p}")
        doc = EpcbDocument.load(epcb2_path)
        outline = doc.get_board_outline_mm()
        holes = doc.list_mounting_holes_mm()
        raw_comps = []
        for c in doc.list_components():
            raw_comps.append(
                {
                    "designator": str(c.get("designator") or ""),
                    "footprint": str(c.get("footprint") or c.get("footprint_name") or ""),
                    "name": str(c.get("name") or c.get("value") or ""),
                    "layer": c.get("layer", "TOP"),
                    "x_mm": float(c.get("x_mm", 0.0)),
                    "y_mm": float(c.get("y_mm", 0.0)),
                    "width_mm": float(c.get("width_mm", c.get("size_x_mm", 5.0))),
                    "length_mm": float(c.get("length_mm", c.get("size_y_mm", 5.0))),
                    "height_mm": float(c.get("height_mm") or 2.2),
                    "power_w": float(c.get("power_w") or 0.0),
                }
            )
        board_name = p.stem if p.is_file() else p.name
        # Infer copper layer count from active SIGNAL/TOP/BOTTOM LAYER records
        layers = 2
        if hasattr(doc, "records"):
            used_cu = set()
            for idx in range(doc.pcb_start_idx, len(doc.records)):
                it = doc.records[idx]
                if it[0] != "rec":
                    continue
                h, b = it[1], it[2]
                if h.get("type") == "LAYER" and isinstance(b, dict) and b.get("use"):
                    lt = str(b.get("layerType") or "")
                    if lt in ("TOP", "BOTTOM", "SIGNAL", "INNER"):
                        used_cu.add(int(b.get("layerId", 0)))
                elif h.get("type") == "LINE" and isinstance(b, dict):
                    lid = int(b.get("layerId", 0) or 0)
                    if lid in (1, 2) or 15 <= lid <= 32:
                        used_cu.add(lid)
            if len(used_cu) >= 2:
                layers = len(used_cu)
        pre_ports = None

    if len(outline) < 3:
        raise ValueError(f"板框顶点不足（仅 {len(outline)} 个），无法检查外壳配合")

    xs = [pt[0] for pt in outline]
    ys = [pt[1] for pt in outline]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    w_mm = round(xmax - xmin, 2)
    h_mm = round(ymax - ymin, 2)
    ports, hotspots, max_comp_h = _ports_and_hotspots_from_components(
        outline, raw_comps, precomputed_ports=pre_ports
    )

    return {
        "source_path": str(p),
        "epcb2_path": str(epcb2_path) if epcb2_path else None,
        "doc": doc,
        "board_name": board_name,
        "outline_mm": outline,
        "bbox_mm": (xmin, ymin, xmax, ymax),
        "board_size_mm": [w_mm, h_mm],
        "mounting_holes": holes,
        "components": raw_comps,
        "component_count": len(raw_comps),
        "ports": ports,
        "hotspots": hotspots,
        "max_component_height_mm": round(max_comp_h, 2),
        "pcb_layers": layers,
    }


def _solve_bare_board_thermal(
    ctx: dict[str, Any],
    *,
    ambient_c: float = 25.0,
    extra_copper_watts: float = 0.0,
    power_multiplier: float = 1.0,
) -> dict[str, Any]:
    """Bare-board natural convection + radiation steady-state check (no enclosing shell walls)."""
    w_mm, h_mm = ctx["board_size_mm"]
    area_m2 = max(1e-4, (w_mm * h_mm) * 1e-6)
    # Reuse component power estimation from solve_enclosure_thermal with wide-open high-conductance boundary
    ref = solve_enclosure_thermal(
        ctx["components"],
        (w_mm, h_mm),
        inner_height_mm=max(14.0, ctx["max_component_height_mm"] + 6.0),
        wall_thickness_mm=1.0,
        process="cnc",
        pcb_layers=ctx["pcb_layers"],
        ambient_c=ambient_c,
        top_vent_area_mm2=w_mm * h_mm * 0.45,
        intake_vent_area_mm2=w_mm * h_mm * 0.45,
        vent_height_diff_mm=12.0,
        power_multiplier=power_multiplier,
    )
    comp_details = list(ref.get("component_details") or [])
    p_ic = sum(float(c.get("power_w", 0.0)) for c in comp_details)
    p_total = max(0.05, p_ic + max(0.0, float(extra_copper_watts)))

    # Double-sided free horizontal PCB natural convection (h_conv ~ 8-12 W/m2K) + FR4 radiation (eps=0.88, h_rad ~ 5.5)
    # Effective bare-board h_eff ~ 14.5 W/(m2*K) over 2*A_board (top + bottom faces)
    t_pcb = ambient_c
    for _ in range(6):
        dt = max(1.0, t_pcb - ambient_c)
        l_char = max(0.015, area_m2 / (2.0 * (w_mm + h_mm) * 1e-3))
        # Natural convection horizontal plate upper + lower average
        h_conv = max(6.0, 1.32 * ((dt / l_char) ** 0.25))
        t_mean_k = 0.5 * (t_pcb + ambient_c) + 273.15
        h_rad = 4.0 * 0.88 * 5.670374e-8 * (t_mean_k ** 3)
        h_eff = h_conv + h_rad
        # Both sides convecting, bottom side slightly weaker (~0.75x)
        t_pcb = ambient_c + p_total / max(1e-5, area_m2 * (1.75 * h_eff))

    hottest_ic_c = t_pcb
    hottest_des = "PCB"
    hottest_xy = [round(0.5 * (ctx["bbox_mm"][0] + ctx["bbox_mm"][2]), 2), round(0.5 * (ctx["bbox_mm"][1] + ctx["bbox_mm"][3]), 2)]
    for c in comp_details:
        p_c = float(c.get("power_w", 0.0))
        r_jb = float(c.get("r_jc_k_w") or 18.0)
        t_j = t_pcb + p_c * min(35.0, max(8.0, r_jb))
        if t_j > hottest_ic_c:
            hottest_ic_c = t_j
            hottest_des = str(c.get("designator") or "U1")
            hottest_xy = [round(float(c.get("x_mm", hottest_xy[0])), 2), round(float(c.get("y_mm", hottest_xy[1])), 2)]

    return {
        "mode": "bare_board",
        "ambient_c": round(ambient_c, 1),
        "board_temp_c": round(t_pcb, 1),
        "max_junction_c": round(hottest_ic_c, 1),
        "shell_wall_c": None,
        "limit_c": 105.0,
        "total_power_w": round(p_total, 3),
        "hottest_designator": hottest_des,
        "hottest_xy_mm": hottest_xy,
    }


def _estimate_parametric_cost_cny(
    w_mm: float,
    h_mm: float,
    inner_h_mm: float,
    wall_mm: float,
    *,
    shell_form: str,
    process: str,
) -> tuple[float, str]:
    """Fast deterministic parametric unit-cost estimate (labeled clearly as reference estimate)."""
    if shell_form == "fr4_sandwich":
        if w_mm <= 100.0 and h_mm <= 100.0:
            return 0.0, "板面 ≤100×100 mm，上下盖板可用嘉立创免费打样券（另配铜柱螺丝约 ¥3–¥8）"
        area_dm2 = (w_mm * h_mm) / 10000.0
        return round(20.0 + 18.0 * area_dm2, 1), "上下 FR4 盖板估算价（按双面板常规打样测算）"
    if shell_form == "alu_extrusion":
        base_alu = 18.0 + 0.08 * max(w_mm, h_mm)
        return round(base_alu, 1), "标准铝型材外壳 + FR4 前后挡板参考估价（不含邮费）"
    vol_cm3 = ((w_mm + 2 * wall_mm) * (h_mm + 2 * wall_mm) * (inner_h_mm + 2 * wall_mm) - w_mm * h_mm * inner_h_mm) / 1000.0
    vol_cm3 = max(5.0, vol_cm3)
    rates = {
        "fdm": (10.0, 0.35),
        "sla": (8.5, 0.45),
        "mjf": (60.0, 2.2),
        "cnc": (110.0, 4.5),
        "injection": (12.0, 0.20),
    }
    base, per_cc = rates.get(process, (10.0, 0.35))
    return round(base + per_cc * vol_cm3, 1), f"{PROCESS_LABELS.get(process, process)}单件参考估价"


def check(
    source: Path | str,
    *,
    shell_form: str = "3d_print",
    process: str = "fdm",
    bare_board: bool = False,
    alu_profile: str | None = None,
    wall_mm: float = 2.0,
    clearance_mm: float = 1.0,
    vent_open_ratio: float = 0.0,
    copper_oz: float = 1.0,
    net_currents_a: dict[str, float] | None = None,
    ambient_c: float = 25.0,
    power_multiplier: float = 1.0,
    screw_length_mm: float = 8.0,
    standoff_mm: float = 3.0,
    pcb_thickness_mm: float = 1.6,
    out_dir: Path | str | None = None,
    include_expert: bool = False,
) -> dict[str, Any]:
    """Unified single-entry 3-light board check (``shell2eprj-check.v1``).

    Zero mandatory flags beyond ``source`` (.eprj3 / .epcb2 / board_snapshot.json).
    Returns a frozen, jargon-free 3-light structure answering:
      1. 装得进吗 (fit)
      2. 会发烫吗 (thermal)
      3. 能下单吗 (order)
    """
    t0 = time.perf_counter()
    shell_form = str(shell_form or "3d_print").strip().lower()
    if shell_form not in SHELL_FORM_LABELS:
        raise ValueError(f"不支持的外壳形态：{shell_form}（可选 3d_print / fr4_sandwich / alu_extrusion）")
    process = str(process or "fdm").strip().lower()
    if process not in PROCESS_MIN_WALL_MM:
        process = "fdm"

    ctx = load_board_context(source)
    w_mm, h_mm = ctx["board_size_mm"]
    xmin, ymin, xmax, ymax = ctx["bbox_mm"]
    cx_mm = round(0.5 * (xmin + xmax), 2)
    cy_mm = round(0.5 * (ymin + ymax), 2)
    ports = ctx["ports"]
    holes = ctx["mounting_holes"]
    inner_h_mm = max(10.0, round(ctx["max_component_height_mm"] + 5.6, 2))

    # Optional WP23 shell-form compiler hook (graceful if not yet installed)
    form_result: dict[str, Any] | None = None
    try:
        from . import shell_forms as _sf  # type: ignore

        form_result = _sf.compile_shell_form(
            ctx,
            shell_form=shell_form,
            process=process,
            wall_mm=wall_mm,
            clearance_mm=clearance_mm,
            vent_open_ratio=vent_open_ratio,
            alu_profile_id=alu_profile,
            out_dir=Path(out_dir) if out_dir else None,
        )
    except ImportError:
        form_result = None

    # Optional WP22 copper IR-drop & Joule heating hook (graceful if not yet installed)
    copper_result: dict[str, Any] | None = None
    try:
        from . import copper_ir_drop as _cid  # type: ignore

        if ctx.get("epcb2_path"):
            copper_result = _cid.analyze_copper_ir_drop(
                Path(ctx["epcb2_path"]),
                copper_oz=copper_oz,
                net_currents_a=net_currents_a,
                bare_board=bare_board,
                ambient_c=ambient_c,
            )
    except ImportError:
        copper_result = None

    # ---------------- LIGHT 1: 装得进吗 (fit) ----------------
    fit_actions: list[dict[str, Any]] = []
    fit_status = "green"

    # Check component overhang beyond board outline + clearance envelope
    overhang_comps: list[dict[str, Any]] = []
    for c in ctx["components"]:
        x = float(c.get("x_mm", cx_mm))
        y = float(c.get("y_mm", cy_mm))
        cw = float(c.get("width_mm", 2.0))
        cl = float(c.get("length_mm", 2.0))
        if (x - 0.5 * cw) < (xmin - 3.5) or (x + 0.5 * cw) > (xmax + 3.5) or (y - 0.5 * cl) < (ymin - 3.5) or (y + 0.5 * cl) > (ymax + 3.5):
            overhang_comps.append(c)

    if len(holes) == 0 and shell_form in ("fr4_sandwich", "3d_print"):
        fit_status = _worst_status(fit_status, "yellow")
        fit_actions.append(
            {
                "title": "未检测到板卡安装孔",
                "designator": "PCB",
                "coordinate_mm": [round(xmin + 4.0, 2), round(ymin + 4.0, 2)],
                "fix_hint": "建议在四角距板边 4 mm 处补 4 个 M3（Ø3.2 mm）安装孔，方便铜柱或螺丝锁固",
            }
        )

    for c in overhang_comps[:3]:
        des = str(c.get("designator") or "CONN")
        fit_status = _worst_status(fit_status, "yellow")
        fit_actions.append(
            {
                "title": f"{des} 外伸出板边较远",
                "designator": des,
                "coordinate_mm": [round(float(c.get("x_mm", cx_mm)), 2), round(float(c.get("y_mm", cy_mm)), 2)],
                "fix_hint": f"核对 {des} 处侧壁开孔深度，必要时向板内收回 1.5–2.0 mm",
            }
        )

    # Integrate WP23 shell-form fit findings (e.g. aluminum slot rail intrusion / oversize)
    form_fit_issues = (form_result or {}).get("fit_issues") or []
    for iss in form_fit_issues:
        sev = str(iss.get("severity") or "yellow")
        fit_status = _worst_status(fit_status, sev)
        fit_actions.append(
            {
                "title": str(iss.get("title") or "外壳配合提醒"),
                "designator": str(iss.get("designator") or "BOARD"),
                "coordinate_mm": list(iss.get("coordinate_mm") or [cx_mm, cy_mm]),
                "fix_hint": str(iss.get("fix_hint") or "请微调板边器件或换大一号外壳"),
            }
        )

    # Fast watertight tray build when out_dir requested & WP23 did not already emit 3D shell
    out_paths: dict[str, str] = dict((form_result or {}).get("paths") or {})
    if out_dir is not None and shell_form == "3d_print" and "stl" not in out_paths:
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)
        tv, tf, tmeta = build_conforming_tray_mesh(
            ctx["outline_mm"],
            clearance_mm=clearance_mm,
            wall_mm=wall_mm,
            floor_mm=wall_mm,
            inner_height_mm=inner_h_mm,
            ports=ports,
            process=process,
        )
        lv, lf, _lmeta = build_conforming_lid_mesh(
            ctx["outline_mm"],
            clearance_mm=clearance_mm,
            wall_mm=wall_mm,
            lid_thickness_mm=wall_mm,
            z_base_mm=wall_mm + inner_h_mm + 0.4,
        )
        stl_p = write_binary_stl(od / f"{ctx['board_name']}_shell_tray.stl", tv, tf, header=f"Shell2Eprj {ctx['board_name']}")
        m3_p = write_3mf(od / f"{ctx['board_name']}_shell.3mf", [(f"{ctx['board_name']}_tray", tv, tf), (f"{ctx['board_name']}_lid", lv, lf)])
        out_paths["stl"] = str(stl_p)
        out_paths["threemf"] = str(m3_p)
        if not tmeta["topology"]["is_watertight_manifold"]:
            fit_status = "red"
            fit_actions.append(
                {
                    "title": "外壳网格存在未封闭破面",
                    "designator": "SHELL",
                    "coordinate_mm": [cx_mm, cy_mm],
                    "fix_hint": "请检查板框是否自交或存在极短折线后重试",
                }
            )

    if fit_status == "green":
        fit_headline = f"板尺寸 {w_mm:.1f}×{h_mm:.1f} mm，自动识别 {len(ports)} 个侧边接口与 {len(holes)} 个安装孔，装配间隙正常"
    elif fit_status == "yellow":
        fit_headline = f"基本装得进，但有 {len(fit_actions)} 处结构配合建议微调"
    else:
        fit_headline = f"存在 {len(fit_actions)} 处装配阻断，先按坐标改完再打样"

    fit_metrics: dict[str, Any] = {
        "board_size_mm": [w_mm, h_mm],
        "max_component_height_mm": ctx["max_component_height_mm"],
        "inner_height_mm": inner_h_mm,
        "port_cutouts": len(ports),
        "mounting_holes": len(holes),
        "clearance_mm": round(float(clearance_mm), 2),
        "shell_form_label": SHELL_FORM_LABELS[shell_form],
    }
    if form_result and form_result.get("matched_profile"):
        fit_metrics["matched_alu_profile"] = form_result["matched_profile"]

    # ---------------- LIGHT 2: 会发烫吗 (thermal) ----------------
    thermal_actions: list[dict[str, Any]] = []
    thermal_status = "green"
    extra_cu_w = float((copper_result or {}).get("total_joule_power_w") or 0.0)
    copper_max_dt = float((copper_result or {}).get("max_trace_temp_rise_c") or 0.0)
    copper_hotspots = list((copper_result or {}).get("hotspots") or [])

    if bare_board:
        th = _solve_bare_board_thermal(
            ctx,
            ambient_c=ambient_c,
            extra_copper_watts=extra_cu_w,
            power_multiplier=power_multiplier,
        )
        peak_temp = max(th["max_junction_c"], ambient_c + copper_max_dt)
        limit_c = th["limit_c"]
        margin_c = round(limit_c - peak_temp, 1)
        hottest_des = th["hottest_designator"]
        hottest_xy = th["hottest_xy_mm"]
        thermal_mode_label = "裸板散热"
        shell_wall_c = None
    else:
        # Enclosed mode (FR4 sandwich is semi-open with side air gap; Alu extrusion acts like aluminum enclosure)
        eff_proc = "cnc" if shell_form == "alu_extrusion" else process
        vent_ratio = max(0.0, min(0.45, float(vent_open_ratio)))
        if shell_form == "fr4_sandwich":
            # Open side perimeter gives natural airflow
            top_vent = w_mm * h_mm * max(0.18, vent_ratio)
            in_vent = w_mm * h_mm * max(0.18, vent_ratio)
        else:
            top_vent = w_mm * h_mm * vent_ratio
            in_vent = w_mm * h_mm * vent_ratio
        th_raw = solve_enclosure_thermal(
            ctx["components"],
            (w_mm, h_mm),
            inner_height_mm=inner_h_mm,
            wall_thickness_mm=max(0.8, float(wall_mm)),
            process=eff_proc,
            pcb_layers=ctx["pcb_layers"],
            ambient_c=ambient_c,
            top_vent_area_mm2=top_vent,
            intake_vent_area_mm2=in_vent,
            vent_height_diff_mm=inner_h_mm * 0.7 if top_vent > 0 else 0.0,
            tim_pedestal_enabled=(eff_proc == "cnc"),
            power_multiplier=power_multiplier,
        )
        # Add copper Joule delta on board/hotspot conservatively
        cu_delta = min(45.0, copper_max_dt * 0.85)
        raw_tj = float(th_raw.get("max_tj_c") or th_raw.get("max_component_temp_c") or 40.0)
        raw_pcb = float(th_raw.get("pcb_temp_c") or 35.0)
        peak_temp = round(max(raw_tj, raw_pcb + cu_delta), 1)
        shell_wall_c = round(float(th_raw.get("max_wall_c") or 35.0), 1)
        hdt_c = float(th_raw.get("hdt_c") or 55.0)
        limit_c = round(min(105.0, hdt_c + 35.0), 1)
        margin_c = round(min(105.0 - peak_temp, hdt_c - shell_wall_c), 1)
        hottest_des = str(th_raw.get("hottest_designator") or "U1")
        hottest_xy = [cx_mm, cy_mm]
        for cd in th_raw.get("component_details") or []:
            if str(cd.get("designator")) == hottest_des:
                hottest_xy = [round(float(cd.get("x_mm", cx_mm)), 2), round(float(cd.get("y_mm", cy_mm)), 2)]
                break
        thermal_mode_label = "装壳散热"
        if shell_wall_c >= hdt_c:
            thermal_status = "red"
            thermal_actions.append(
                {
                    "title": f"壳体温度（{shell_wall_c:.1f}°C）超过材料软化上限（{hdt_c:.0f}°C）",
                    "designator": hottest_des,
                    "coordinate_mm": hottest_xy,
                    "fix_hint": "建议将外壳改为铝合金/尼龙、增加散热格栅开孔，或在热点下方补导热过孔",
                }
            )
        elif shell_wall_c >= hdt_c - 6.0:
            thermal_status = _worst_status(thermal_status, "yellow")
            thermal_actions.append(
                {
                    "title": f"壳壁温度（{shell_wall_c:.1f}°C）逼近材料上限（{hdt_c:.0f}°C）",
                    "designator": hottest_des,
                    "coordinate_mm": hottest_xy,
                    "fix_hint": "建议开启顶盖散热槽（开孔率 15%–25%）或换耐温更高的材料",
                }
            )

    if peak_temp >= 100.0:
        thermal_status = "red"
        thermal_actions.append(
            {
                "title": f"芯片/板面最高估算温升偏高（{peak_temp:.1f}°C）",
                "designator": hottest_des,
                "coordinate_mm": hottest_xy,
                "fix_hint": f"在 {hottest_des} 下方增加导热过孔阵列与铺铜，装壳时优先选用铝壳+导热垫",
            }
        )
    elif peak_temp >= 80.0:
        thermal_status = _worst_status(thermal_status, "yellow")
        thermal_actions.append(
            {
                "title": f"热点估算温度 {peak_temp:.1f}°C，建议留足散热余量",
                "designator": hottest_des,
                "coordinate_mm": hottest_xy,
                "fix_hint": f"可给 {hottest_des} 周围扩大铺铜面积或开启散热格栅",
            }
        )

    # Surface copper Joule hotspots (WP22) directly into thermal light
    for hs in copper_hotspots[:2]:
        dt_c = float(hs.get("temp_rise_c") or 0.0)
        sev = "red" if dt_c >= 30.0 else ("yellow" if dt_c >= 15.0 else "green")
        if sev != "green":
            thermal_status = _worst_status(thermal_status, sev)
            net_name = str(hs.get("net") or "POWER")
            xy = [round(float(hs.get("x_mm", cx_mm)), 2), round(float(hs.get("y_mm", cy_mm)), 2)]
            rec_w = float(hs.get("recommended_width_mm") or 0.0)
            cur_w = float(hs.get("width_mm") or 0.0)
            hint = (
                f"网络 {net_name} 局部走线偏细（{cur_w:.2f} mm），建议加宽至 {rec_w:.2f} mm 或对表层铜皮开阻焊窗加锡"
                if rec_w > cur_w
                else f"网络 {net_name} 局部电流偏大，建议表层开阻焊窗加锡或增加过孔分流"
            )
            thermal_actions.append(
                {
                    "title": f"电源走线 {net_name} 铜皮温升偏高（+{dt_c:.1f}°C）",
                    "designator": net_name,
                    "coordinate_mm": xy,
                    "fix_hint": hint,
                }
            )

    if thermal_status == "green":
        thermal_headline = f"{thermal_mode_label}趋势安全，估算最高温度 {peak_temp:.1f}°C（环境 {ambient_c:.0f}°C）"
    elif thermal_status == "yellow":
        thermal_headline = f"{thermal_mode_label}偏热（估算最高 {peak_temp:.1f}°C），建议按提示补散热措施"
    else:
        thermal_headline = f"{thermal_mode_label}过热风险（估算最高 {peak_temp:.1f}°C），必须先改善散热再打样"

    thermal_metrics: dict[str, Any] = {
        "mode": thermal_mode_label,
        "ambient_c": round(ambient_c, 1),
        "max_temp_c": round(peak_temp, 1),
        "shell_wall_c": shell_wall_c,
        "margin_c": round(margin_c, 1),
        "hottest_designator": hottest_des,
        "copper_joule_rise_c": round(copper_max_dt, 1),
    }

    # ---------------- LIGHT 3: 能下单吗 (order) ----------------
    order_actions: list[dict[str, Any]] = []
    order_status = "green"
    min_wall_floor = PROCESS_MIN_WALL_MM.get(process, 1.2)
    eff_wall = 1.6 if shell_form == "fr4_sandwich" else float(wall_mm)
    if shell_form == "3d_print" and eff_wall < min_wall_floor:
        order_status = "red"
        order_actions.append(
            {
                "title": f"外壳壁厚（{eff_wall:.2f} mm）低于{PROCESS_LABELS[process]}最小壁厚（{min_wall_floor:.1f} mm）",
                "designator": "WALL",
                "coordinate_mm": [cx_mm, cy_mm],
                "fix_hint": f"将壁厚调至 ≥ {min_wall_floor:.1f} mm（建议 2.0 mm）再下单，避免工厂退单或开裂",
            }
        )
    elif shell_form == "3d_print" and eff_wall < min_wall_floor + 0.3:
        order_status = _worst_status(order_status, "yellow")
        order_actions.append(
            {
                "title": f"壁厚（{eff_wall:.2f} mm）接近工艺下限",
                "designator": "WALL",
                "coordinate_mm": [cx_mm, cy_mm],
                "fix_hint": "建议加厚到 1.8–2.0 mm 以提高成品强度",
            }
        )

    min_screw_needed = round(pcb_thickness_mm + standoff_mm + 2.5, 2)
    if screw_length_mm < min_screw_needed:
        order_status = "red"
        order_actions.append(
            {
                "title": f"固定螺丝过短（{screw_length_mm:.1f} mm < 最低需要 {min_screw_needed:.1f} mm）",
                "designator": "SCREW",
                "coordinate_mm": [round(xmin + 4.0, 2), round(ymin + 4.0, 2)],
                "fix_hint": f"改用 M3×{int(math.ceil(min_screw_needed))} mm 以上螺丝，保证螺纹咬合深度 ≥ 2.5 mm",
            }
        )

    est_cost, cost_note = _estimate_parametric_cost_cny(
        w_mm, h_mm, inner_h_mm, eff_wall, shell_form=shell_form, process=process
    )

    if order_status == "green":
        if shell_form == "fr4_sandwich" and w_mm <= 100.0 and h_mm <= 100.0:
            order_headline = f"符合嘉立创免费打样尺寸（{w_mm:.1f}×{h_mm:.1f} mm），壁厚与螺丝规格全部达标"
        else:
            order_headline = f"符合{PROCESS_LABELS[process]}工艺下限，单件参考估价约 ¥{est_cost:.1f}"
    elif order_status == "yellow":
        order_headline = f"可勉强下单，但有 {len(order_actions)} 项工艺余量偏紧建议调整"
    else:
        order_headline = f"存在 {len(order_actions)} 项下单红线违规，提交打样前必须先修正"

    order_metrics: dict[str, Any] = {
        "shell_form": shell_form,
        "shell_form_label": SHELL_FORM_LABELS[shell_form],
        "process": process,
        "process_label": PROCESS_LABELS[process],
        "wall_mm": round(eff_wall, 2),
        "min_wall_limit_mm": min_wall_floor if shell_form == "3d_print" else 1.6,
        "screw_length_mm": round(screw_length_mm, 1),
        "min_screw_needed_mm": min_screw_needed,
        "est_cost_cny": est_cost,
        "cost_note": cost_note,
        "jlc_free_coupon_eligible": bool(shell_form == "fr4_sandwich" and w_mm <= 100.0 and h_mm <= 100.0),
    }

    overall = _worst_status(fit_status, thermal_status, order_status)
    total_actions = len(fit_actions) + len(thermal_actions) + len(order_actions)
    if overall == "green":
        overall_headline = "三灯全绿，可直接导出文件下单打样"
    elif overall == "yellow":
        overall_headline = f"有 {total_actions} 项注意事项，建议按坐标微调后再打样"
    else:
        overall_headline = f"存在 {total_actions} 项关键风险，请先按红灯坐标修改后再下单"

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    result: dict[str, Any] = {
        "schema_version": CHECK_SCHEMA_VERSION,
        "board_name": ctx["board_name"],
        "board_size_mm": [w_mm, h_mm],
        "component_count": ctx["component_count"],
        "shell_form": shell_form,
        "process": process,
        "bare_board": bool(bare_board),
        "elapsed_ms": elapsed_ms,
        "overall_status": overall,
        "overall_headline": overall_headline,
        "lights": [
            {
                "id": "fit",
                "question": "装得进吗",
                "status": fit_status,
                "headline": fit_headline,
                "metrics": fit_metrics,
                "actions": fit_actions,
            },
            {
                "id": "thermal",
                "question": "会发烫吗",
                "status": thermal_status,
                "headline": thermal_headline,
                "metrics": thermal_metrics,
                "actions": thermal_actions,
            },
            {
                "id": "order",
                "question": "能下单吗",
                "status": order_status,
                "headline": order_headline,
                "metrics": order_metrics,
                "actions": order_actions,
            },
        ],
        "paths": out_paths,
    }
    if include_expert:
        result["expert_details"] = {
            "pcb_layers": ctx["pcb_layers"],
            "ports": ports,
            "shell_form_summary": (form_result or {}).get("summary"),
            "copper_ir_drop": copper_result,
        }
    return result


# Convenient alias
check_board = check
