"""Shell2Eprj v2.0 WP6 — ECIP 三元组自愈闭环（对标 arXiv CADDesigner）。

纯标准库可导入（无 build123d/OCP 顶层依赖）。
将任意 3D 干涉/开窗/插拔包络告警翻译为结构化 ECIP 三元组：
  - ErrCau (误差原因枚举)
  - ErrLoc (精确坐标与特征 ID)
  - CorrAct (严格限定 3 类安全确定性补丁动作: shift_shell_feature / expand_port_cutout / propose_pcb_move)
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "ALLOWED_CORR_ACTIONS",
    "ERR_CAUSES",
    "EcipDiagnostic",
    "diagnose_to_ecip",
    "apply_ecip_patch_to_spec",
    "run_heal_loop",
]

ALLOWED_CORR_ACTIONS = ("shift_shell_feature", "expand_port_cutout", "propose_pcb_move")

ERR_CAUSES = (
    "SHELL_TOP_CLASH",
    "SHELL_BOTTOM_CLASH",
    "SHELL_WALL_XY_CLASH",
    "PORT_TOO_NARROW",
    "PORT_MISALIGNED",
    "MATING_ENVELOPE_CLASH",
    "BOSS_CLASH",
    "SUBSTRATE_SUNKEN_CLASH",
    "HIGH_RISK_MODEL_MISSING",
)


@dataclass
class EcipDiagnostic:
    id: str
    err_cau: str
    err_loc: dict[str, Any]
    corr_act: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "err_cau": self.err_cau,
            "err_loc": self.err_loc,
            "corr_act": self.corr_act,
        }


def _num(v: Any, default: float = 0.0) -> float:
    try:
        if v is None:
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def _bbox_center(cb: dict[str, Any] | None) -> list[float]:
    if isinstance(cb, dict) and "min_x" in cb and "max_x" in cb:
        return [
            round(0.5 * (_num(cb["min_x"]) + _num(cb["max_x"])), 3),
            round(0.5 * (_num(cb["min_y"]) + _num(cb["max_y"])), 3),
            round(0.5 * (_num(cb["min_z"]) + _num(cb["max_z"])), 3),
        ]
    return [0.0, 0.0, 0.0]


def _clash_loc(c: dict[str, Any], default_feature: str = "") -> dict[str, Any]:
    cb = c.get("comp_bbox_mm") if isinstance(c.get("comp_bbox_mm"), dict) else None
    raw_xyz = c.get("xyz_mm") or c.get("xyz") or c.get("center_mm")
    if isinstance(raw_xyz, (list, tuple)) and len(raw_xyz) >= 3:
        xyz = [round(_num(raw_xyz[0]), 3), round(_num(raw_xyz[1]), 3), round(_num(raw_xyz[2]), 3)]
    elif cb is not None:
        xyz = _bbox_center(cb)
    else:
        xyz = [0.0, 0.0, 0.0]
    intrusion = _num(
        c.get("intrusion_mm", c.get("z_intrusion_mm", c.get("intrusion", c.get("collision_depth_mm", 0.0))))
    )
    vol = _num(c.get("intersection_volume_mm3", c.get("volume_mm3", c.get("volume", 0.0))))
    return {
        "designator": str(c.get("designator", c.get("id", ""))),
        "feature_id": str(c.get("feature_id", c.get("feature", default_feature))),
        "xyz_mm": xyz,
        "intrusion_mm": round(intrusion, 3),
        "volume_mm3": round(vol, 3),
    }


def _make_patch(patch_id: str, action: str, params: dict[str, Any], cost: float, summary: str) -> dict[str, Any]:
    assert action in ALLOWED_CORR_ACTIONS, f"Disallowed action: {action}"
    return {
        "patch_id": patch_id,
        "action": action,
        "params": params,
        "cost_score": round(float(cost), 3),
        "summary": summary,
    }


def _outline_xy_bounds(outline_mm: list | None) -> tuple[float, float, float, float] | None:
    if not outline_mm:
        return None
    xs: list[float] = []
    ys: list[float] = []
    for p in outline_mm:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            xs.append(_num(p[0]))
            ys.append(_num(p[1]))
        elif isinstance(p, dict):
            xs.append(_num(p.get("x_mm", p.get("x"))))
            ys.append(_num(p.get("y_mm", p.get("y"))))
    if not xs:
        return None
    return (min(xs), max(xs), min(ys), max(ys))


def diagnose_to_ecip(
    audit_res: dict[str, Any],
    shell_res: dict[str, Any] | None = None,
    *,
    ports_info: dict[str, Any] | None = None,
    sem_cov: dict[str, Any] | None = None,
    mating_res: dict[str, Any] | None = None,
    mounting_holes_mm: list[dict[str, Any]] | None = None,
    pcb_thickness_mm: float = 1.6,
    outline_mm: list | None = None,
) -> list[EcipDiagnostic]:
    """Translate 3D collision / port / mating-envelope / coverage alerts into ECIP triplets."""
    diag: list[EcipDiagnostic] = []
    n = 1

    sres = shell_res if isinstance(shell_res, dict) else {}
    z_bounds = sres.get("z_bounds_mm") if isinstance(sres.get("z_bounds_mm"), dict) else {}
    z_top_inner = _num(z_bounds.get("top_inner"), 0.0) if "top_inner" in z_bounds else None
    z_bot_inner = _num(z_bounds.get("bottom_inner"), 0.0) if "bottom_inner" in z_bounds else None
    z_split = _num(z_bounds.get("split_plane"), pcb_thickness_mm + 1.4)
    wall_t = _num(sres.get("wall_thickness_mm"), 2.0)
    xy_clr = _num(sres.get("applied_xy_clearance_mm"), 0.55)
    out_bb = _outline_xy_bounds(outline_mm)

    # Index known side ports by designator
    side_port_map: dict[str, dict[str, Any]] = {}
    if isinstance(ports_info, dict):
        sp = ports_info.get("side_ports") or []
        if isinstance(sp, list):
            for p in sp:
                if isinstance(p, dict) and p.get("designator"):
                    side_port_map[str(p["designator"])] = p
        elif isinstance(sp, dict):
            for k, v in sp.items():
                if isinstance(v, dict):
                    side_port_map[str(k)] = v

    # Collect shell collisions from audit_res (real mcad_step.py) or shell_res
    shell_colls: list[dict[str, Any]] = []
    if isinstance(audit_res, dict):
        shell_colls = list(audit_res.get("shell_collisions") or audit_res.get("shell_collision_list") or [])
    if not shell_colls and isinstance(sres, dict):
        for key in ("shell_collisions", "shell_collision_list", "enclosure_collisions"):
            if sres.get(key):
                shell_colls = list(sres[key])
                break

    for c in shell_colls:
        if not isinstance(c, dict):
            continue
        des = str(c.get("designator", c.get("id", "")))
        cb = c.get("comp_bbox_mm") if isinstance(c.get("comp_bbox_mm"), dict) else None
        feat = str(c.get("feature_id", c.get("feature", "")))
        feat_l = feat.lower()
        loc = _clash_loc(c)
        intrusion = loc["intrusion_mm"]

        err: str | None = None
        patches: list[dict[str, Any]] = []

        # 1. Explicit feature_id from test/external tool
        if "boss" in feat_l:
            err = "BOSS_CLASH"
            patches.append(_make_patch(f"P{n}-a", "shift_shell_feature", {"drop_boss_near_xy": loc["xyz_mm"][:2]}, 1.4, "移除干涉定位柱"))
        elif "bottom" in feat_l or "base" in feat_l:
            err = "SHELL_BOTTOM_CLASH"
            patches.append(_make_patch(f"P{n}-a", "shift_shell_feature", {"delta_bottom_mm": round(max(0.5, intrusion + 0.6), 3)}, 1.0, "加厚底壳净空"))
        elif "wall" in feat_l or "xy" in feat_l or "side" in feat_l:
            err = "SHELL_WALL_XY_CLASH"
            patches.append(_make_patch(f"P{n}-a", "shift_shell_feature", {"delta_xy_mm": round(max(0.6, intrusion + 0.6), 3)}, 1.3, "外扩侧壁 XY"))
        elif "top" in feat_l:
            err = "SHELL_TOP_CLASH"
            patches.append(_make_patch(f"P{n}-a", "shift_shell_feature", {"delta_top_mm": round(max(0.5, intrusion + 0.6), 3)}, 1.0, "抬高顶壳净高"))
        else:
            # 2. Geometric classification using real comp_bbox_mm + shell z_bounds + mounting_holes + side_ports
            matched_boss = None
            if cb is not None and mounting_holes_mm:
                cx, cy = loc["xyz_mm"][0], loc["xyz_mm"][1]
                for mh in mounting_holes_mm:
                    hx, hy = _num(mh.get("x_mm")), _num(mh.get("y_mm"))
                    dia = _num(mh.get("diameter_mm", mh.get("d_mm")), 2.6)
                    r_boss = max(dia * 0.5 + 1.4, 2.7)
                    # Check AABB distance to boss cylinder in XY & Z <= 0.3mm (bottom boss height)
                    dx_b = max(_num(cb["min_x"]) - hx, 0.0, hx - _num(cb["max_x"]))
                    dy_b = max(_num(cb["min_y"]) - hy, 0.0, hy - _num(cb["max_y"]))
                    if math.hypot(dx_b, dy_b) <= r_boss + 0.5 and _num(cb["min_z"]) <= 0.35:
                        matched_boss = [round(hx, 3), round(hy, 3)]
                        break

            # Priority A: Top lid ceiling clash
            if cb is not None and z_top_inner is not None and _num(cb["max_z"]) > z_top_inner - 0.15:
                over_top = max(0.3, _num(cb["max_z"]) - z_top_inner)
                err = "SHELL_TOP_CLASH"
                loc["feature_id"] = "shell_top"
                loc["intrusion_mm"] = round(over_top, 3)
                patches.append(
                    _make_patch(
                        f"P{n}-a",
                        "shift_shell_feature",
                        {"delta_top_mm": round(over_top + 1.0, 3)},
                        1.0,
                        f"抬高顶壳净高 +{round(over_top + 1.0, 2)} mm",
                    )
                )

            # Priority B: Bottom floor / boss clash
            elif matched_boss is not None:
                err = "BOSS_CLASH"
                loc["feature_id"] = f"boss:{matched_boss[0]},{matched_boss[1]}"
                patches.append(
                    _make_patch(
                        f"P{n}-a",
                        "shift_shell_feature",
                        {"drop_boss_near_xy": matched_boss},
                        1.2,
                        f"移除靠近 {des} 的定位柱",
                    )
                )
            elif cb is not None and z_bot_inner is not None and _num(cb["min_z"]) < z_bot_inner + 0.15:
                over_bot = max(0.3, z_bot_inner - _num(cb["min_z"]))
                err = "SHELL_BOTTOM_CLASH"
                loc["feature_id"] = "shell_bottom"
                loc["intrusion_mm"] = round(over_bot, 3)
                patches.append(
                    _make_patch(
                        f"P{n}-a",
                        "shift_shell_feature",
                        {"delta_bottom_mm": round(over_bot + 1.0, 3)},
                        1.0,
                        f"加深底壳净空 +{round(over_bot + 1.0, 2)} mm",
                    )
                )

            # Priority C: Known side port hitting side wall -> expand/re-align port cutout!
            elif des in side_port_map and cb is not None:
                port = side_port_map[des]
                fid = f"port:{des}"
                loc["feature_id"] = fid
                pw = _num(port.get("width_mm"), 6.0)
                ph = _num(port.get("height_mm"), 4.0)
                nx, ny = (port.get("outward_normal") or [1.0, 0.0])[:2]
                tx, ty = -_num(ny), _num(nx)
                # Compute true component tangent span and Z span + center offset
                corners = [
                    (_num(cb["min_x"]), _num(cb["min_y"])),
                    (_num(cb["max_x"]), _num(cb["min_y"])),
                    (_num(cb["max_x"]), _num(cb["max_y"])),
                    (_num(cb["min_x"]), _num(cb["max_y"])),
                ]
                t_vals = [x * tx + y * ty for x, y in corners]
                comp_t_span = max(t_vals) - min(t_vals)
                comp_t_mid = 0.5 * (min(t_vals) + max(t_vals))
                ax, ay = (port.get("anchor_xy_mm") or [loc["xyz_mm"][0], loc["xyz_mm"][1]])[:2]
                port_t_mid = _num(ax) * tx + _num(ay) * ty
                shift_t = comp_t_mid - port_t_mid
                need_w = comp_t_span + 2.0
                need_h = (_num(cb["max_z"]) - _num(cb["min_z"])) + 2.0
                dw = max(1.6, need_w - pw)
                dh = max(1.2, need_h - ph)
                err = "PORT_MISALIGNED" if abs(shift_t) > 0.6 else "PORT_TOO_NARROW"
                shift_xy = [round(shift_t * tx, 3), round(shift_t * ty, 3)]
                patches.append(
                    _make_patch(
                        f"P{n}-a",
                        "expand_port_cutout",
                        {
                            "feature_id": fid,
                            "designator": des,
                            "delta_w_mm": round(dw, 3),
                            "delta_h_mm": round(dh, 3),
                            "shift_anchor_xy": shift_xy,
                            "z_min_mm": round(min(_num(port.get("z_min_mm"), pcb_thickness_mm - 0.3), _num(cb["min_z"]) - 0.8), 3),
                        },
                        1.0,
                        f"扩宽/对齐 {des} 侧壁开窗 (+W{dw:.1f}/+H{dh:.1f}mm)",
                    )
                )
                # Secondary fallback: slightly widen XY clearance if port sits recessed behind lip
                patches.append(
                    _make_patch(
                        f"P{n}-b",
                        "shift_shell_feature",
                        {"delta_xy_mm": 1.2},
                        1.8,
                        "外扩侧壁 XY 间隙 +1.2 mm",
                    )
                )

            # Priority D: Side-wall / XY perimeter / bottom ledge / split-lip clash
            else:
                xy_over = 1.0
                if cb is not None and out_bb is not None:
                    ox0, ox1, oy0, oy1 = out_bb
                    ov = max(
                        ox0 - _num(cb["min_x"]),
                        _num(cb["max_x"]) - ox1,
                        oy0 - _num(cb["min_y"]),
                        _num(cb["max_y"]) - oy1,
                    )
                    xy_over = max(1.0, ov - xy_clr + 1.0)
                if cb is not None and _num(cb["min_z"]) < 0.0 and z_bot_inner is not None:
                    # Bottom-side component near ledge or floor
                    err = "SHELL_BOTTOM_CLASH"
                    loc["feature_id"] = "shell_bottom"
                    patches.append(
                        _make_patch(
                            f"P{n}-a",
                            "shift_shell_feature",
                            {
                                "delta_bottom_mm": round(max(1.2, abs(_num(cb["min_z"])) - abs(z_bot_inner) + 1.5), 3),
                                "delta_xy_mm": round(max(1.0, xy_over), 3),
                            },
                            1.1,
                            "同步加厚底壳净空与外扩侧壁",
                        )
                    )
                else:
                    err = "SHELL_WALL_XY_CLASH"
                    loc["feature_id"] = "shell_wall_xy"
                    # Recover past any negative xy_clr as well as component protrusion
                    need_xy = max(1.5, xy_over + (abs(min(0.0, xy_clr)) + 0.8))
                    patches.append(
                        _make_patch(
                            f"P{n}-a",
                            "shift_shell_feature",
                            {"delta_xy_mm": round(need_xy, 3)},
                            1.2,
                            f"外扩外壳 XY 侧壁 +{round(need_xy, 2)} mm",
                        )
                    )
                    # Also propose PCB inward move (only applied if allow_pcb_move=True)
                    if out_bb is not None and cb is not None:
                        ocx = 0.5 * (out_bb[0] + out_bb[1])
                        ocy = 0.5 * (out_bb[2] + out_bb[3])
                        vx, vy = ocx - loc["xyz_mm"][0], ocy - loc["xyz_mm"][1]
                        vlen = math.hypot(vx, vy) or 1.0
                        step = round(max(1.0, xy_over), 3)
                        dx_in = round(step * vx / vlen, 3)
                        dy_in = round(step * vy / vlen, 3)
                        patches.append(
                            _make_patch(
                                f"P{n}-b",
                                "propose_pcb_move",
                                {
                                    "designator": des,
                                    "dx_mm": dx_in,
                                    "dy_mm": dy_in,
                                    "new_x_mm": round(loc["xyz_mm"][0] + dx_in, 3),
                                    "new_y_mm": round(loc["xyz_mm"][1] + dy_in, 3),
                                },
                                3.0,
                                f"建议将 {des} 向板内平移 ({dx_in:+.1f}, {dy_in:+.1f}) mm",
                            )
                        )

        diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau=err or "SHELL_WALL_XY_CLASH", err_loc=loc, corr_act=patches[:2]))
        n += 1

    # Substrate sunken collisions (FR4-to-component collision inside PCB STEP; cannot be healed by shell edits alone)
    sub_colls = list(audit_res.get("substrate_collisions") or audit_res.get("substrate_collision_list") or []) if isinstance(audit_res, dict) else []
    for c in sub_colls:
        if not isinstance(c, dict):
            continue
        loc = _clash_loc(c, default_feature="pcb_substrate")
        rec_notch = c.get("recommended_notch") if isinstance(c.get("recommended_notch"), dict) else {}
        patches = [
            _make_patch(
                f"P{n}-a",
                "propose_pcb_move",
                {
                    "designator": loc["designator"],
                    "dx_mm": 0.0,
                    "dy_mm": 0.0,
                    "new_x_mm": loc["xyz_mm"][0],
                    "new_y_mm": loc["xyz_mm"][1],
                    "recommended_notch": rec_notch,
                },
                3.5,
                "PCB 沉板干涉（需在 .epcb2 板框挖槽或挪件，非外壳可消解）",
            )
        ]
        diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="SUBSTRATE_SUNKEN_CLASH", err_loc=loc, corr_act=patches))
        n += 1

    # Explicit boss collisions
    boss_colls = list(sres.get("boss_collisions") or [])
    for c in boss_colls:
        if not isinstance(c, dict):
            continue
        loc = _clash_loc(c, default_feature="boss")
        patches = [
            _make_patch(f"P{n}-a", "shift_shell_feature", {"drop_boss_near_xy": loc["xyz_mm"][:2]}, 1.5, "移除干涉定位柱")
        ]
        diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="BOSS_CLASH", err_loc=loc, corr_act=patches))
        n += 1

    # Port dimension/alignment checks (explicit port list)
    ports_d = ports_info or {}
    if isinstance(ports_d, dict):
        for p in ports_d.get("ports", []) or ports_d.get("port_list", []) or []:
            if not isinstance(p, dict):
                continue
            w = _num(p.get("width_mm", p.get("w_mm", 0)))
            h = _num(p.get("height_mm", p.get("h_mm", 0)))
            need_w = _num(p.get("required_w_mm", 6.0))
            need_h = _num(p.get("required_h_mm", 4.0))
            misalign = _num(p.get("misalign_mm", 0.0))
            fid = str(p.get("feature_id", p.get("id", f"port:{p.get('designator', 'port')}")))
            des = str(p.get("designator", ""))
            xyz = p.get("xyz_mm", [0.0, 0.0, 0.0])
            if w < need_w or h < need_h:
                loc = {
                    "designator": des,
                    "feature_id": fid,
                    "xyz_mm": xyz,
                    "intrusion_mm": round(max(need_w - w, need_h - h), 3),
                    "volume_mm3": 0.0,
                }
                patches = [
                    _make_patch(
                        f"P{n}-a",
                        "expand_port_cutout",
                        {
                            "feature_id": fid,
                            "designator": des,
                            "delta_w_mm": round(max(0.0, need_w - w) + 0.5, 3),
                            "delta_h_mm": round(max(0.0, need_h - h) + 0.5, 3),
                            "shift_anchor_xy": [0.0, 0.0],
                        },
                        1.0,
                        "扩大接口开窗",
                    )
                ]
                diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="PORT_TOO_NARROW", err_loc=loc, corr_act=patches))
                n += 1
            if misalign > 0.5:
                loc = {
                    "designator": des,
                    "feature_id": fid,
                    "xyz_mm": xyz,
                    "intrusion_mm": round(misalign, 3),
                    "volume_mm3": 0.0,
                }
                patches = [
                    _make_patch(
                        f"P{n}-a",
                        "expand_port_cutout",
                        {
                            "feature_id": fid,
                            "designator": des,
                            "delta_w_mm": 0.5,
                            "delta_h_mm": 0.5,
                            "shift_anchor_xy": [round(misalign, 3), 0.0],
                        },
                        1.2,
                        "校正开窗偏位",
                    )
                ]
                diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="PORT_MISALIGNED", err_loc=loc, corr_act=patches))
                n += 1

    # WP7 Mating-envelope collisions
    if isinstance(mating_res, dict):
        for mc in mating_res.get("mating_collisions") or []:
            if not isinstance(mc, dict):
                continue
            des = str(mc.get("designator", ""))
            fid = str(mc.get("feature_id", f"port:{des}"))
            loc = _clash_loc(mc, default_feature=fid)
            dw = _num(mc.get("recommended_expand_w_mm", mc.get("intrusion_w_mm", 0.0)))
            dh = _num(mc.get("recommended_expand_h_mm", mc.get("intrusion_h_mm", 0.0)))
            patches = [
                _make_patch(
                    f"P{n}-a",
                    "expand_port_cutout",
                    {
                        "feature_id": fid,
                        "designator": des,
                        "delta_w_mm": round(max(0.0, dw), 3),
                        "delta_h_mm": round(max(0.0, dh), 3),
                        "shift_anchor_xy": [0.0, 0.0],
                    },
                    1.0,
                    mc.get("message_zh") or f"扩窗满足 {des} 插拔包络",
                )
            ]
            diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="MATING_ENVELOPE_CLASH", err_loc=loc, corr_act=patches))
            n += 1

    # High-risk missing 3D models (do NOT block pure mechanical heal unless explicit)
    seen_missing: set[str] = set()
    cov = sem_cov or {}
    if isinstance(cov, dict):
        uncovered = cov.get("high_risk_blockers") or cov.get("uncovered_designators") or cov.get("missing") or []
        if cov.get("coverage_incomplete") or uncovered:
            for item in uncovered:
                des = str(item.get("designator") if isinstance(item, dict) else item)
                if not des or des in seen_missing:
                    continue
                seen_missing.add(des)
                loc = {"designator": des, "feature_id": "model", "xyz_mm": [0.0, 0.0, 0.0], "intrusion_mm": 0.0, "volume_mm3": 0.0}
                patches = [
                    _make_patch(
                        f"P{n}-a",
                        "propose_pcb_move",
                        {"designator": des, "dx_mm": 0.0, "dy_mm": 0.0, "new_x_mm": 0.0, "new_y_mm": 0.0},
                        5.0,
                        "高危缺模器件占位提醒",
                    )
                ]
                diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="HIGH_RISK_MODEL_MISSING", err_loc=loc, corr_act=patches))
                n += 1

    if isinstance(audit_res, dict) and audit_res.get("coverage_incomplete"):
        cov2 = audit_res.get("coverage") or {}
        for des in cov2.get("uncovered_designators") or []:
            des_s = str(des)
            if not des_s or des_s in seen_missing:
                continue
            seen_missing.add(des_s)
            loc = {"designator": des_s, "feature_id": "model", "xyz_mm": [0.0, 0.0, 0.0], "intrusion_mm": 0.0, "volume_mm3": 0.0}
            patches = [
                _make_patch(
                    f"P{n}-a",
                    "propose_pcb_move",
                    {"designator": des_s, "dx_mm": 0.0, "dy_mm": 0.0, "new_x_mm": 0.0, "new_y_mm": 0.0},
                    5.0,
                    "高危缺模器件占位提醒",
                )
            ]
            diag.append(EcipDiagnostic(id=f"ECIP-{n:03d}", err_cau="HIGH_RISK_MODEL_MISSING", err_loc=loc, corr_act=patches))
            n += 1

    for i, d in enumerate(diag, 1):
        d.id = f"ECIP-{i:03d}"
    return diag


def apply_ecip_patch_to_spec(spec_dict: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """Pure functional transform applying a single ECIP patch onto a shell spec dict."""
    out = copy.deepcopy(spec_dict)
    action = patch.get("action")
    params = patch.get("params", {}) or {}

    if action == "shift_shell_feature":
        sf = out.setdefault("shell_features", {})
        if "delta_top_mm" in params:
            dt = _num(params["delta_top_mm"])
            sf["top_height_mm"] = round(_num(sf.get("top_height_mm", 0.0)) + dt, 3)
            if "max_top_component_mm" in out:
                out["max_top_component_mm"] = round(_num(out["max_top_component_mm"]) + dt, 3)
        if "delta_bottom_mm" in params:
            db = _num(params["delta_bottom_mm"])
            sf["bottom_height_mm"] = round(_num(sf.get("bottom_height_mm", 0.0)) + db, 3)
            if "bottom_clearance_mm" in out:
                out["bottom_clearance_mm"] = round(_num(out["bottom_clearance_mm"]) + db, 3)
        if "delta_xy_mm" in params:
            dxy = _num(params["delta_xy_mm"])
            sf["xy_clearance_mm"] = round(_num(sf.get("xy_clearance_mm", 0.0)) + dxy, 3)
            if "extra_xy_clearance_mm" in out:
                out["extra_xy_clearance_mm"] = round(_num(out["extra_xy_clearance_mm"]) + dxy, 3)
        if "drop_boss_near_xy" in params:
            pt = params["drop_boss_near_xy"]
            sf.setdefault("dropped_bosses", []).append(pt)
            if isinstance(out.get("mounting_holes_mm"), list) and isinstance(pt, (list, tuple)) and len(pt) >= 2:
                px, py = _num(pt[0]), _num(pt[1])
                out["mounting_holes_mm"] = [
                    h for h in out["mounting_holes_mm"]
                    if math.hypot(_num(h.get("x_mm")) - px, _num(h.get("y_mm")) - py) > 4.5
                ]

    elif action == "expand_port_cutout":
        fid = str(params.get("feature_id") or "")
        des = str(params.get("designator") or (fid.split(":", 1)[1] if ":" in fid else fid))
        dw = _num(params.get("delta_w_mm", 0.0))
        dh = _num(params.get("delta_h_mm", 0.0))
        shift_xy = params.get("shift_anchor_xy") or [0.0, 0.0]

        # 1. Update real conformal_shell side_ports_mm list if present
        if isinstance(out.get("side_ports_mm"), list):
            for sp in out["side_ports_mm"]:
                if not isinstance(sp, dict):
                    continue
                sp_des = str(sp.get("designator") or "")
                if sp_des == des or f"port:{sp_des}" == fid:
                    sp["width_mm"] = round(_num(sp.get("width_mm", 6.0)) + dw, 3)
                    sp["height_mm"] = round(_num(sp.get("height_mm", 4.0)) + dh, 3)
                    if "z_min_mm" in params:
                        sp["z_min_mm"] = round(_num(params["z_min_mm"]), 3)
                    sp["z_max_mm"] = round(_num(sp.get("z_min_mm", 1.3)) + sp["height_mm"], 3)
                    if isinstance(sp.get("anchor_xy_mm"), list) and len(sp["anchor_xy_mm"]) >= 2 and isinstance(shift_xy, (list, tuple)) and len(shift_xy) >= 2:
                        sp["anchor_xy_mm"] = [
                            round(_num(sp["anchor_xy_mm"][0]) + _num(shift_xy[0]), 3),
                            round(_num(sp["anchor_xy_mm"][1]) + _num(shift_xy[1]), 3),
                        ]

        # 1b. Update top_cutouts_mm diameter if feature_id targets top:<des>
        if isinstance(out.get("top_cutouts_mm"), list):
            for tc in out["top_cutouts_mm"]:
                if not isinstance(tc, dict):
                    continue
                tc_des = str(tc.get("designator") or "")
                if tc_des == des or f"top:{tc_des}" == fid:
                    tc["diameter_mm"] = round(_num(tc.get("diameter_mm", 3.5)) + max(dw, dh), 3)

        # 2. Update generic port_cutouts list (for unit tests & lightweight callers)
        ports = out.setdefault("port_cutouts", [])
        found = False
        for pc in ports:
            if isinstance(pc, dict) and (pc.get("feature_id") == fid or pc.get("designator") == des):
                pc["w_mm"] = round(_num(pc.get("w_mm", 0.0)) + dw, 3)
                pc["h_mm"] = round(_num(pc.get("h_mm", 0.0)) + dh, 3)
                pc["shift_anchor_xy"] = shift_xy
                found = True
                break
        if not found:
            ports.append({
                "feature_id": fid,
                "designator": des,
                "w_mm": round(dw, 3),
                "h_mm": round(dh, 3),
                "shift_anchor_xy": shift_xy,
            })

    elif action == "propose_pcb_move":
        out.setdefault("pcb_move_proposals", []).append(dict(params))

    return out


def _coalesce_patches(patches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Coalesce compatible patches in a single heal round so multiple top/bottom/XY clashes converge in 1 pass."""
    max_top = 0.0
    max_bot = 0.0
    max_xy = 0.0
    top_pid = bot_pid = xy_pid = None
    out: list[dict[str, Any]] = []
    seen_boss: set[tuple[float, float]] = set()
    port_merged: dict[str, dict[str, Any]] = {}

    for p in patches:
        act = p.get("action")
        params = p.get("params") or {}
        if act == "shift_shell_feature":
            if "delta_top_mm" in params and _num(params["delta_top_mm"]) > max_top:
                max_top = _num(params["delta_top_mm"])
                top_pid = p["patch_id"]
            if "delta_bottom_mm" in params and _num(params["delta_bottom_mm"]) > max_bot:
                max_bot = _num(params["delta_bottom_mm"])
                bot_pid = p["patch_id"]
            if "delta_xy_mm" in params and _num(params["delta_xy_mm"]) > max_xy:
                max_xy = _num(params["delta_xy_mm"])
                xy_pid = p["patch_id"]
            if "drop_boss_near_xy" in params:
                pt = params["drop_boss_near_xy"]
                key = (round(_num(pt[0]), 1), round(_num(pt[1]), 1)) if isinstance(pt, (list, tuple)) and len(pt) >= 2 else (0.0, 0.0)
                if key not in seen_boss:
                    seen_boss.add(key)
                    out.append(p)
        elif act == "expand_port_cutout":
            fid = str(params.get("feature_id") or params.get("designator") or "port")
            prev = port_merged.get(fid)
            if prev is None:
                port_merged[fid] = copy.deepcopy(p)
            else:
                prev["params"]["delta_w_mm"] = max(_num(prev["params"].get("delta_w_mm")), _num(params.get("delta_w_mm")))
                prev["params"]["delta_h_mm"] = max(_num(prev["params"].get("delta_h_mm")), _num(params.get("delta_h_mm")))
        else:
            out.append(p)

    if max_top > 0 and top_pid:
        out.append(_make_patch(top_pid, "shift_shell_feature", {"delta_top_mm": round(max_top, 3)}, 1.0, f"合并抬高顶壳 +{max_top:.2f}mm"))
    if max_bot > 0 and bot_pid:
        out.append(_make_patch(bot_pid, "shift_shell_feature", {"delta_bottom_mm": round(max_bot, 3)}, 1.0, f"合并加深底壳 +{max_bot:.2f}mm"))
    if max_xy > 0 and xy_pid:
        out.append(_make_patch(xy_pid, "shift_shell_feature", {"delta_xy_mm": round(max_xy, 3)}, 1.2, f"合并外扩侧壁 +{max_xy:.2f}mm"))
    out.extend(port_merged.values())
    return out


def run_heal_loop(
    evaluate_fn,
    initial_spec: dict[str, Any],
    *,
    max_iters: int = 3,
    selected_patch_ids: list[str] | None = None,
    allow_pcb_move: bool = False,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Run deterministic ECIP diagnose -> patch -> verify loop (<= max_iters patch rounds),
    writing replayable heal_trace.json and returning a strict <2KB receipt."""
    cur = copy.deepcopy(initial_spec)
    rounds: list[dict[str, Any]] = []
    before_clashes: int | None = None
    before_vol = 0.0
    after_clashes = 0
    after_vol = 0.0
    applied: list[str] = []
    remaining: list[str] = []
    healed = False
    status = "UNHEALED"
    last_eval: dict[str, Any] = {}

    for it in range(1, max_iters + 2):
        ev = evaluate_fn(cur)
        last_eval = ev if isinstance(ev, dict) else {}
        audit_res = last_eval.get("audit_res", {}) if isinstance(last_eval.get("audit_res"), dict) else {}
        shell_res = last_eval.get("shell_res")
        ports_info = last_eval.get("ports_info")
        sem_cov = last_eval.get("sem_cov")
        mating_res = last_eval.get("mating_res")
        mounting_holes = last_eval.get("mounting_holes_mm", cur.get("mounting_holes_mm"))
        outline_mm = last_eval.get("outline_mm", cur.get("outline_points_mm"))

        diags = diagnose_to_ecip(
            audit_res,
            shell_res,
            ports_info=ports_info,
            sem_cov=sem_cov,
            mating_res=mating_res,
            mounting_holes_mm=mounting_holes,
            outline_mm=outline_mm,
        )
        # Shell/enclosure-healable clashes exclude pure HIGH_RISK_MODEL_MISSING advisories
        # and read-only PCB FR4 SUBSTRATE_SUNKEN_CLASH when allow_pcb_move=False (recorded as ecad_advisories!)
        ecad_advisories = [
            f"{d.id}:{d.err_cau}({d.err_loc.get('designator', '')})"
            for d in diags
            if d.err_cau == "HIGH_RISK_MODEL_MISSING" or (d.err_cau == "SUBSTRATE_SUNKEN_CLASH" and not allow_pcb_move)
        ]
        geom_diags = [
            d for d in diags
            if d.err_cau != "HIGH_RISK_MODEL_MISSING" and (allow_pcb_move or d.err_cau != "SUBSTRATE_SUNKEN_CLASH")
        ]
        clashes = len(geom_diags)
        # Measure shell + mating interference volume specifically (not frozen FR4 substrate volume when allow_pcb_move=False)
        shell_vol = sum(
            _num(c.get("intersection_volume_mm3", c.get("volume_mm3", 0.0)))
            for c in (audit_res.get("shell_collisions") or [])
            if isinstance(c, dict)
        )
        mating_vol = sum(
            _num(c.get("volume_mm3", 0.0))
            for c in ((mating_res or {}).get("mating_collisions") or [])
            if isinstance(c, dict)
        )
        if shell_vol > 0.0 or mating_vol > 0.0 or not audit_res.get("substrate_collisions"):
            vol = shell_vol + mating_vol
            if vol == 0.0 and clashes > 0:
                vol = _num(audit_res.get("total_interference_volume_mm3", audit_res.get("total_collision_volume_mm3", 0.0)))
        else:
            vol = 0.0 if not allow_pcb_move else _num(audit_res.get("total_interference_volume_mm3", 0.0))

        if before_clashes is None:
            before_clashes = clashes
            before_vol = vol
        after_clashes = clashes
        after_vol = vol
        remaining = [f"{d.id}:{d.err_cau}" for d in geom_diags]

        if clashes == 0:
            status = "HEALED"
            healed = True
            rounds.append({"iteration": it, "clashes": 0, "vol_mm3": round(vol, 4), "applied": []})
            break

        if it > max_iters:
            status = "PARTIAL" if (before_clashes or 0) > after_clashes or before_vol > after_vol + 1e-3 else "UNHEALED"
            rounds.append({
                "iteration": it,
                "clashes": clashes,
                "vol_mm3": round(vol, 4),
                "applied": [],
                "diagnostics": [d.to_dict() for d in geom_diags],
            })
            break

        # Choose one best allowed patch per diagnostic (or user/LLM selected_patch_ids)
        per_diag_chosen: list[dict[str, Any]] = []
        all_allowed: list[dict[str, Any]] = []
        for d in geom_diags:
            allowed = [p for p in d.corr_act if allow_pcb_move or p["action"] != "propose_pcb_move"]
            all_allowed.extend(allowed)
            if not selected_patch_ids and allowed:
                allowed.sort(key=lambda x: x.get("cost_score", 99.0))
                per_diag_chosen.append(allowed[0])

        if selected_patch_ids:
            chosen = [p for p in all_allowed if p["patch_id"] in selected_patch_ids]
            if not chosen:
                chosen = _coalesce_patches(per_diag_chosen or all_allowed[:1])
        else:
            chosen = _coalesce_patches(per_diag_chosen)

        if not chosen:
            status = "PARTIAL" if (before_clashes or 0) > after_clashes else "UNHEALED"
            rounds.append({
                "iteration": it,
                "clashes": clashes,
                "vol_mm3": round(vol, 4),
                "applied": [],
                "diagnostics": [d.to_dict() for d in geom_diags],
            })
            break

        applied_ids: list[str] = []
        applied_summaries: list[str] = []
        for p in chosen:
            cur = apply_ecip_patch_to_spec(cur, p)
            applied.append(p["patch_id"])
            applied_ids.append(p["patch_id"])
            applied_summaries.append(f"{p['action']}:{p['params']}")

        rounds.append({
            "iteration": it,
            "clashes": clashes,
            "vol_mm3": round(vol, 4),
            "applied": applied_ids,
            "applied_details": applied_summaries,
            "diagnostics": [d.to_dict() for d in geom_diags],
        })

    trace_path = ""
    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        tp = out_dir / "heal_trace.json"
        tp.write_text(
            json.dumps(
                {
                    "schema": "shell2eprj.heal_trace.v1",
                    "status": status,
                    "healed": healed,
                    "before_clashes": before_clashes or 0,
                    "after_clashes": after_clashes,
                    "before_vol_mm3": round(before_vol, 4),
                    "after_vol_mm3": round(after_vol, 4),
                    "final_spec_summary": {
                        k: v for k, v in cur.items()
                        if k in ("max_top_component_mm", "bottom_clearance_mm", "extra_xy_clearance_mm", "shell_features", "port_cutouts")
                    },
                    "rounds": rounds,
                },
                ensure_ascii=False,
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )
        trace_path = str(tp)

    patch_rounds = sum(1 for r in rounds if r.get("applied"))
    receipt: dict[str, Any] = {
        "schema": "shell2eprj.heal.v1",
        "status": status,
        "healed": healed,
        "before_clashes": before_clashes if before_clashes is not None else 0,
        "after_clashes": after_clashes,
        "before_vol_mm3": round(before_vol, 4),
        "after_vol_mm3": round(after_vol, 4),
        "iterations": patch_rounds if patch_rounds > 0 else len(rounds),
        "applied_patches": applied,
        "remaining_ecip": [] if healed else remaining,
        "trace_path": trace_path,
    }
    while len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) >= 1980:
        if receipt["applied_patches"]:
            receipt["applied_patches"] = receipt["applied_patches"][:-1]
        elif receipt["remaining_ecip"]:
            receipt["remaining_ecip"] = receipt["remaining_ecip"][:-1]
        elif receipt["trace_path"]:
            receipt["trace_path"] = Path(receipt["trace_path"]).name
        else:
            break
    receipt["receipt_bytes"] = len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return receipt
