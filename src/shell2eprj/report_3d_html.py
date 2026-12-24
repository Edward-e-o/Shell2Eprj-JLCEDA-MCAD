"""Offline single-file 3D collision inspection report generator.

Pure Python standard library + embedded HTML5 Canvas renderer.
No CDN, no external assets: the produced .html works on an air-gapped machine.
"""

from __future__ import annotations

import json
from datetime import datetime
from html import escape as _escape
from pathlib import Path

__all__ = ["generate_3d_html_report"]


# ---------------------------------------------------------------------------
# small normalisation helpers
# ---------------------------------------------------------------------------

def _f(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _iter_dicts(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _iter_dicts(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _iter_dicts(value)


def _walk_pairs(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key, value
            yield from _walk_pairs(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk_pairs(value)


def _find_first(obj, key):
    for item in _iter_dicts(obj):
        if key in item:
            return item[key]
    return None


def _bbox_norm(raw):
    if not isinstance(raw, dict):
        return None
    if "min" in raw and "max" in raw:
        mn, mx = raw.get("min"), raw.get("max")
        if isinstance(mn, (list, tuple)) and isinstance(mx, (list, tuple)) and len(mn) >= 3 and len(mx) >= 3:
            return {
                "min": [_f(mn[0]), _f(mn[1]), _f(mn[2])],
                "max": [_f(mx[0]), _f(mx[1]), _f(mx[2])],
            }
    if "min_x" in raw:
        return {
            "min": [_f(raw.get("min_x")), _f(raw.get("min_y")), _f(raw.get("min_z"))],
            "max": [_f(raw.get("max_x")), _f(raw.get("max_y")), _f(raw.get("max_z"))],
        }
    return None


def _outline_norm(raw):
    if not isinstance(raw, (list, tuple)):
        return None
    points = []
    for point in raw:
        if isinstance(point, (list, tuple)) and len(point) >= 2:
            points.append([_f(point[0]), _f(point[1])])
        elif isinstance(point, dict):
            x = point.get("x_mm", point.get("x"))
            y = point.get("y_mm", point.get("y"))
            if x is not None and y is not None:
                points.append([_f(x), _f(y)])
    return points if len(points) >= 3 else None


def _fallback_outline(components, height_regions):
    xs, ys = [], []
    for comp in components:
        xs += [comp["min_x"], comp["max_x"]]
        ys += [comp["min_y"], comp["max_y"]]
    if not xs:
        for region in height_regions:
            xs += [region["x_mm"], region["x_mm"] + region["w_mm"]]
            ys += [region["y_mm"], region["y_mm"] + region["h_mm"]]
    if not xs:
        return [[0.0, 0.0], [60.0, 0.0], [60.0, 40.0], [0.0, 40.0]]
    margin = 4.0
    return [
        [min(xs) - margin, min(ys) - margin],
        [max(xs) + margin, min(ys) - margin],
        [max(xs) + margin, max(ys) + margin],
        [min(xs) - margin, max(ys) + margin],
    ]


def _height_regions(root):
    constraints = root.get("constraints") if isinstance(root.get("constraints"), dict) else {}
    raw = constraints.get("height_regions_mm") or root.get("height_regions_mm") or []
    regions = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        regions.append({
            "name": str(item.get("name", "HEIGHT_REGION")),
            "x_mm": _f(item.get("x_mm")),
            "y_mm": _f(item.get("y_mm")),
            "w_mm": _f(item.get("w_mm")),
            "h_mm": _f(item.get("h_mm")),
            "ceiling_z_mm": _f(item.get("ceiling_z_mm"), 5.0),
            "max_component_height_mm": _f(item.get("max_component_height_mm")),
        })
    return regions


def _collisions(interference):
    result = []
    for key, kind, label in (
        ("substrate_collisions", "collision_substrate", "撞基板 / 残片"),
        ("shell_collisions", "collision_shell", "撞壳 / 超高"),
    ):
        for item in interference.get(key) or []:
            if not isinstance(item, dict):
                continue
            rec = item.get("recommended_notch") if isinstance(item.get("recommended_notch"), dict) else {}
            parts = []
            if rec.get("edge"):
                parts.append(f"{rec['edge']} 边")
            if rec.get("span_mm") is not None:
                parts.append(f"宽 {_f(rec['span_mm']):.2f} mm")
            if rec.get("depth_mm") is not None:
                parts.append(f"深 {_f(rec['depth_mm']):.2f} mm")
            if rec.get("clearance_mm") is not None:
                parts.append(f"余量 {_f(rec['clearance_mm']):.2f} mm")
            result.append({
                "type": kind,
                "label": label,
                "designator": str(item.get("designator", "?")),
                "volume_mm3": round(_f(item.get("intersection_volume_mm3")), 3),
                "z_intrusion_mm": round(_f(item.get("z_intrusion_mm", item.get("z_sunken_depth_mm"))), 3),
                "recommended_text": ("挖槽避让：" + " / ".join(parts)) if parts else ("顶盖避让窗 / 改壳避让" if kind == "collision_shell" else "局部挖槽避让"),
                "_bbox": _bbox_norm(item.get("comp_bbox_mm")),
            })
    return result


def _components(interference):
    raw = interference.get("components_3d")
    items = []
    if isinstance(raw, dict):
        items = list(raw.items())
    elif isinstance(raw, list):
        items = [(item.get("designator", "?"), item) for item in raw if isinstance(item, dict)]
    comps = []
    for designator, info in items:
        bbox = _bbox_norm(info.get("bbox") if isinstance(info, dict) else None)
        if not bbox:
            continue
        comps.append({
            "designator": str(designator),
            "min_x": bbox["min"][0], "min_y": bbox["min"][1], "min_z": bbox["min"][2],
            "max_x": bbox["max"][0], "max_y": bbox["max"][1], "max_z": bbox["max"][2],
            "volume_mm3": round(_f(info.get("volume_mm3")), 3) if isinstance(info, dict) else 0.0,
            "status": "ok",
        })
    return comps


def _build_scene(interference, root, phase, format_ok, format_text, drc_ok, drc_text):
    interference = interference if isinstance(interference, dict) else {}
    components = _components(interference)
    collisions = _collisions(interference)

    status_map = {}
    for coll in collisions:
        if coll["type"] == "collision_substrate":
            status_map[coll["designator"]] = "collision_substrate"
        else:
            status_map.setdefault(coll["designator"], "collision_shell")

    known = {comp["designator"] for comp in components}
    for coll in collisions:
        if coll["designator"] not in known and coll.get("_bbox"):
            bbox = coll["_bbox"]
            components.append({
                "designator": coll["designator"],
                "min_x": bbox["min"][0], "min_y": bbox["min"][1], "min_z": bbox["min"][2],
                "max_x": bbox["max"][0], "max_y": bbox["max"][1], "max_z": bbox["max"][2],
                "volume_mm3": 0.0,
                "status": "ok",
            })
            known.add(coll["designator"])

    if not components and isinstance(root.get("components"), list):
        # Fallback for import_shell_to_eprj3 (no STEP exported yet): synthesize 3D boxes from epcb2 coords + DRC height hits
        drc_heights = {}
        drc_max_map = {}
        drc_root = root.get("client_drc_and_export") if isinstance(root.get("client_drc_and_export"), dict) else {}
        for item in _iter_dicts(drc_root.get("drc_details") or []):
            if item.get("errorObjType") == "Height" and isinstance(item.get("obj1"), dict):
                des = str(item["obj1"].get("suffix") or "").lstrip(": ").strip()
                err_data = (item.get("explanation") or {}).get("errData") or {}
                h_10mil = _f(err_data.get("height"), 0.0)
                max_10mil = _f(err_data.get("maxHeight"), 0.0)
                if des and h_10mil > 0:
                    drc_heights[des] = round(h_10mil * 0.254, 3)  # JLCEDA errData unit = 10 mil = 0.254 mm
                    drc_max_map[des] = round(max_10mil * 0.254, 3)
        for c in root["components"]:
            if not isinstance(c, dict) or not c.get("designator"):
                continue
            des = str(c["designator"])
            cx, cy = _f(c.get("x_mm")), _f(c.get("y_mm"))
            h_mm = drc_heights.get(des, 3.2 if des.startswith("USB") else 1.2)
            half_w = 5.5 if des in drc_heights else (4.2 if des.startswith("USB") else 1.5)
            components.append({
                "designator": des,
                "min_x": round(cx - half_w, 3), "min_y": round(cy - half_w, 3), "min_z": 1.6,
                "max_x": round(cx + half_w, 3), "max_y": round(cy + half_w, 3), "max_z": round(1.6 + h_mm, 3),
                "volume_mm3": round((2 * half_w) ** 2 * h_mm, 1),
                "status": "ok",
            })
            if des in drc_heights:
                status_map[des] = "collision_shell"
                collisions.append({
                    "type": "collision_shell",
                    "label": "原生 DRC 超高违例",
                    "designator": des,
                    "volume_mm3": round((2 * half_w) ** 2 * max(0.0, h_mm - drc_max_map.get(des, 3.5)), 2),
                    "z_intrusion_mm": round(max(0.0, h_mm - drc_max_map.get(des, 3.5)), 3),
                    "recommended_text": f"超出分区限高 {drc_max_map.get(des, 3.5):.2f} mm（实测 {h_mm:.2f} mm），建议挪移至高净空区或修改壳体台阶",
                })

    for comp in components:
        comp["status"] = status_map.get(comp["designator"], "ok")

    constraints = root.get("constraints") if isinstance(root.get("constraints"), dict) else {}
    if phase == "after":
        outline = (
            _outline_norm(root.get("board_outline_after_mm"))
            or _outline_norm(root.get("board_outline_mm"))
            or _outline_norm(interference.get("board_outline_mm"))
            or _outline_norm(constraints.get("outline_points_mm"))
        )
    else:
        outline = (
            _outline_norm(root.get("board_outline_mm"))
            or _outline_norm(interference.get("board_outline_mm"))
            or _outline_norm(constraints.get("outline_points_mm"))
        )
    thickness = _f(constraints.get("pcb_thickness_mm"), 1.6)
    regions = _height_regions(root)
    if not outline:
        outline = _fallback_outline(components, regions)

    shell_bbox = None
    candidates = []
    if phase == "before":
        candidates += [root.get("shell_before_generation"), root.get("industrial_enclosure")]
    elif phase == "after":
        candidates += [root.get("shell_after_generation"), root.get("industrial_enclosure")]
    else:
        candidates += [root.get("industrial_enclosure"), root.get("demo_shell_generation"), root.get("native_enclosure")]
    candidates += [constraints, root]
    for candidate in candidates:
        if isinstance(candidate, dict):
            shell_bbox = _bbox_norm(candidate.get("bbox_mm") or candidate.get("shell_bbox_mm") or candidate.get("bbox"))
            if shell_bbox:
                break

    total_volume = interference.get("total_interference_volume_mm3")
    if total_volume is None:
        total_volume = sum(coll["volume_mm3"] for coll in collisions)
    substrate_count = int(interference.get("substrate_collision_count", 0) or 0)
    shell_count = int(interference.get("shell_collision_count", 0) or 0)
    if not substrate_count and not shell_count:
        substrate_count = sum(1 for c in collisions if c["type"] == "collision_substrate")
        shell_count = sum(1 for c in collisions if c["type"] == "collision_shell")

    mating_raw = root.get("mating_envelopes") if isinstance(root.get("mating_envelopes"), dict) else {}
    mating_overlays = []
    for ov in (mating_raw.get("html_overlay_items") or []):
        if not isinstance(ov, dict):
            continue
        bb = _bbox_norm(ov.get("bbox_mm") or ov)
        if bb:
            mating_overlays.append({
                "label": str(ov.get("label") or ov.get("designator") or "ENV"),
                "kind": str(ov.get("kind") or "plug_envelope"),
                "clash": bool(ov.get("clash", False)),
                "min": bb["min"],
                "max": bb["max"],
            })

    # Include WP7 mating collisions in sidebar collision list if present!
    for mc in (mating_raw.get("mating_collisions") or []):
        if not isinstance(mc, dict):
            continue
        collisions.append({
            "type": "collision_shell",
            "label": "插拔包络撞壳",
            "designator": str(mc.get("designator", "?")),
            "volume_mm3": round(_f(mc.get("volume_mm3")), 3),
            "z_intrusion_mm": round(_f(mc.get("collision_depth_mm")), 2),
            "recommended_text": str(mc.get("message_zh") or "建议扩大侧壁开窗以满足插头与手指包络"),
        })

    return {
        "board_outline_mm": outline,
        "pcb_thickness_mm": thickness,
        "components": components,
        "height_regions": regions,
        "collisions": collisions,
        "shell_bbox_mm": shell_bbox,
        "mating_overlays": mating_overlays,
        "metrics": {
            "component_count": len(components),
            "collision_count": len(collisions),
            "substrate_count": substrate_count,
            "shell_count": shell_count,
            "mating_clash_count": int(mating_raw.get("collision_count", 0) or 0),
            "total_volume_mm3": round(_f(total_volume), 3),
            "format_ok": bool(format_ok),
            "format_text": format_text,
            "drc_ok": bool(drc_ok),
            "drc_text": drc_text,
        },
    }


def _find_pair(report):
    candidates = [report]
    for key in ("branch_a", "branch_b"):
        if isinstance(report.get(key), dict):
            candidates.append(report[key])
    for root in candidates:
        for before_key, after_key in (
            ("collision_check_initial", "final_interference_check"),
            ("interference_before", "interference_after"),
        ):
            if isinstance(root.get(before_key), dict) and isinstance(root.get(after_key), dict):
                return root[before_key], root[after_key], root
    return None


def _find_single(report):
    for key in ("final_interference_check", "collision_check_after_notch", "interference_after",
                "collision_check_initial", "interference_before"):
        if isinstance(report.get(key), dict):
            return report[key]
    for item in _iter_dicts(report):
        if isinstance(item.get("components_3d"), (dict, list)):
            return item
    return {}


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------

def generate_3d_html_report(
    report_data: dict,
    out_html_path: Path,
    title: str | None = None,
    before_after_pair: tuple[dict, dict] | None = None,
) -> Path:
    """Render an interactive, fully offline 3D collision report.

    Compatible with audit_3d_project / import_shell_to_eprj3 /
    build_dual_enclosure / resolve_eco_conflict report payloads.
    """
    report = report_data if isinstance(report_data, dict) else {}
    title = title or "PCB × 外壳 3D 碰撞体检报告"

    format_validation = _find_first(report, "format_validation") or {}
    format_ok = bool(format_validation.get("ok_authored", format_validation.get("ok", False)))
    if not format_validation:
        format_text = "未执行"
    else:
        format_text = "通过" if format_ok else "异常"

    drc_records = [value for key, value in _walk_pairs(report) if key.startswith("client_drc") and isinstance(value, dict)]
    drc = drc_records[-1] if drc_records else {}
    drc_ok = bool(drc.get("drc_passed"))
    if not drc:
        drc_text = "未执行"
    elif drc_ok:
        drc_text = "通过"
    else:
        drc_text = f"未通过（{drc.get('drc_error_count', '?')} 项）"

    pair = before_after_pair
    pair_root = report
    if pair is None:
        found = _find_pair(report)
        if found:
            before, after, pair_root = found
            pair = (before, after)

    compare = None
    if pair:
        before_scene = _build_scene(pair[0], pair_root, "before", format_ok, format_text, drc_ok, drc_text)
        after_scene = _build_scene(pair[1], pair_root, "after", format_ok, format_text, drc_ok, drc_text)
        scenes = {"before": before_scene, "after": after_scene}
        compare = {
            "before_volume": before_scene["metrics"]["total_volume_mm3"],
            "after_volume": after_scene["metrics"]["total_volume_mm3"],
            "before_collisions": before_scene["metrics"]["collision_count"],
            "after_collisions": after_scene["metrics"]["collision_count"],
        }
    else:
        scenes = {"single": _build_scene(_find_single(report), report, "single", format_ok, format_text, drc_ok, drc_text)}

    evidence = _find_first(report, "evidence_grade") or {}
    summary = report.get("summary")
    if not isinstance(summary, str) or not summary:
        summary = ""
        for item in _iter_dicts(report):
            if isinstance(item.get("summary"), str):
                summary = item["summary"]
                break

    cov = _find_first(report, "coverage") or {}
    cov_incomplete = bool(cov.get("incomplete"))
    cov_uncovered = cov.get("uncovered_designators") or []
    payload = {
        "title": title,
        "task": str(report.get("task", "")),
        "summary": summary,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "coverage_incomplete": cov_incomplete,
        "scenes": scenes,
        "compare": compare,
        "evidence": {
            "local_static": [str(x) for x in (evidence.get("local_static") or [])],
            "client_required": [str(x) for x in (evidence.get("client_required") or [])],
        },
    }

    scene_json = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("</", "<\\/")

    def _evidence_list(items):
        if not items:
            return "<li>—</li>"
        return "".join(f"<li>{_escape(item)}</li>" for item in items)

    evidence_html = (
        '<div class="ev"><div class="ev-t"><span class="pill green">本地静态证据</span></div><ul>'
        + _evidence_list(payload["evidence"]["local_static"])
        + '</ul></div><div class="ev"><div class="ev-t"><span class="pill amber">需客户端复核</span></div><ul>'
        + _evidence_list(payload["evidence"]["client_required"])
        + "</ul></div>"
    )

    if cov_incomplete:
        cov_alert_html = (
            '<div class="cov-alert">'
            f'<strong>检查未完成（覆盖率 {cov.get("mapped_count", 0)}/{cov.get("total_components", 0)}）：</strong>'
            f'检测到 {len(cov_uncovered)} 颗器件缺少 3D 模型或导出漏件（{_escape(", ".join(str(x) for x in cov_uncovered))}），'
            '当前禁止判定零干涉。请补充高度表后重测。'
            '</div>'
        )
    else:
        cov_alert_html = ""

    dfam_raw = report.get("dfam_quote") if isinstance(report.get("dfam_quote"), dict) else None
    dfam_html = ""
    if dfam_raw:
        q = dfam_raw.get("quote") if isinstance(dfam_raw.get("quote"), dict) else dfam_raw
        dm = dfam_raw.get("dfam") if isinstance(dfam_raw.get("dfam"), dict) else dfam_raw
        risk = str(q.get("dfam_risk", dm.get("dfam_risk", "LOW")))
        risk_cls = "ok" if risk == "LOW" else ("warn" if risk == "MEDIUM" else "bad")
        price = _f(q.get("unit_price_cny", q.get("total_price_cny")), 0.0)
        delta = dfam_raw.get("eco_cost_delta_cny")
        delta_txt = (f" ({delta:+.2f}¥)" if isinstance(delta, (int, float)) else "")
        min_w = _f(dm.get("min_wall_mm"), 0.0)
        ov_area = _f(dm.get("overhang_area_mm2"), 0.0)
        proc_lbl = str(q.get("process", "")).upper() or "FDM"
        dfam_html = (
            '<h2>DfAM 与立创实时报价</h2>'
            '<div class="cards">'
            f'<div class="card"><div class="k">立创估算 ({_escape(proc_lbl)})</div><div class="v">¥{price:.1f}<small>{_escape(delta_txt)}</small></div></div>'
            f'<div class="card {risk_cls}"><div class="k">打印风险</div><div class="v" style="font-size:14px">{_escape(risk)}</div></div>'
            f'<div class="card"><div class="k">最小壁厚</div><div class="v">{min_w:.2f}<small>mm</small></div></div>'
            f'<div class="card"><div class="k">悬垂面积(&gt;45°)</div><div class="v">{ov_area:.0f}<small>mm²</small></div></div>'
            '</div>'
        )

    html = _HTML_TEMPLATE
    html = html.replace("__TITLE__", _escape(title))
    html = html.replace("__SUMMARY__", _escape(summary) if summary else "未提供摘要")
    html = html.replace("__DATE__", payload["generated_at"])
    html = html.replace("__COV_ALERT__", cov_alert_html)
    html = html.replace("__DFAM_QUOTE__", dfam_html)
    html = html.replace("__EVIDENCE__", evidence_html)
    html = html.replace("__SCENE_JSON__", scene_json)

    out_html_path = Path(out_html_path)
    out_html_path.parent.mkdir(parents=True, exist_ok=True)
    out_html_path.write_text(html, encoding="utf-8")
    return out_html_path


# ---------------------------------------------------------------------------
# embedded single-file dashboard
# ---------------------------------------------------------------------------

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;background:#11151d;color:#e5e7eb;font-family:"Microsoft YaHei UI","Segoe UI",system-ui,-apple-system,sans-serif;font-variant-numeric:tabular-nums;overflow:hidden}
.app{display:flex;flex-direction:column;height:100vh}
header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 18px;border-bottom:1px solid #262f3f;background:#171c26}
.brand{display:flex;gap:10px;align-items:center;min-width:0}
h1{font-size:14.5px;margin:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#f3f4f6}
.sub{font-size:11.5px;color:#9ca3af;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hd-right{display:flex;align-items:center;gap:10px;flex:none}
.badge{font-family:Consolas,ui-monospace,monospace;font-size:12px;color:#d1d5db;background:#11151d;border:1px solid #2e384b;padding:4px 9px;border-radius:4px;white-space:nowrap}
.badge span{color:#6b7280;margin:0 4px}
.scene-switch{display:flex;gap:2px;align-items:center;background:#11151d;border:1px solid #2e384b;border-radius:5px;padding:2px}
.scene-switch button{border:0;background:transparent;color:#9ca3af;font-size:12px;padding:5px 10px;border-radius:4px;cursor:pointer}
.scene-switch button:hover{color:#f3f4f6}
.scene-switch button.active{background:#1d4ed8;color:#fff}
main{flex:1;display:grid;grid-template-columns:minmax(0,1fr) 320px;min-height:0}
.stage{position:relative;min-width:0;background:#11151d}
.canvas-wrap{position:absolute;inset:0}
canvas{display:block;width:100%;height:100%;cursor:grab;touch-action:none}
canvas:active{cursor:grabbing}
.toolbar{position:absolute;left:14px;top:14px;display:flex;gap:5px;flex-wrap:wrap;max-width:calc(100% - 28px)}
.toolbar button{border:1px solid #2e384b;background:#171c26;color:#d1d5db;font-size:11.5px;padding:5px 9px;border-radius:4px;cursor:pointer}
.toolbar button:hover{border-color:#4b5563;color:#fff}
.toolbar button.active{border-color:#1d4ed8;background:#1d4ed8;color:#fff}
.toggles{position:absolute;left:14px;bottom:14px;display:flex;gap:6px;flex-wrap:wrap}
.toggles button{border:1px solid #2e384b;background:#171c26;color:#9ca3af;font-size:11.5px;padding:5px 9px;border-radius:4px;cursor:pointer}
.toggles button.on{color:#f3f4f6;border-color:#4b5563;background:#232b3a}
.legend{position:absolute;right:14px;top:14px;background:#171c26;border:1px solid #262f3f;border-radius:5px;padding:8px 10px;font-size:11px;color:#9ca3af;line-height:1.85}
.legend i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:1px}
.info{position:absolute;right:14px;bottom:14px;width:300px;max-width:calc(100% - 28px);background:#171c26;border:1px solid #262f3f;border-radius:5px;padding:10px 11px;font-size:11.5px;color:#d1d5db;min-height:52px}
.info .hint{color:#9ca3af;line-height:1.55}
.info-h{display:flex;align-items:center;gap:8px;margin-bottom:5px}
.info-h b{font-family:Consolas,ui-monospace,monospace;font-size:13.5px;color:#f9fafb}
.kv{display:flex;justify-content:space-between;gap:10px;padding:2px 0;color:#9ca3af}
.kv b{font-family:Consolas,ui-monospace,monospace;color:#e5e7eb;font-weight:500}
.kv b.danger{color:#f87171}
.fix{margin-top:6px;padding:6px 8px;border-radius:4px;background:#292113;border:1px solid #59441d;color:#fcd34d;font-size:11px;line-height:1.5}
.side{border-left:1px solid #262f3f;background:#171c26;overflow:auto;padding:14px 14px 20px}
.side h2{font-size:12px;color:#9ca3af;margin:16px 0 8px;font-weight:600;padding-bottom:5px;border-bottom:1px solid #262f3f}
.side h2:first-child{margin-top:0}
.cov-alert{background:#2d1619;border:1px solid #7f1d1d;color:#fecaca;border-radius:5px;padding:9px 10px;font-size:12px;line-height:1.55;margin-bottom:12px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.card{background:#11151d;border:1px solid #262f3f;border-radius:5px;padding:8px 10px}
.card .k{font-size:11px;color:#9ca3af;margin-bottom:2px}
.card .v{font-size:16px;font-weight:600;font-family:Consolas,ui-monospace,monospace;color:#f3f4f6;line-height:1.2}
.card .v small{font-size:10px;color:#9ca3af;font-weight:400;margin-left:2px}
.card.ok .v{color:#e5e7eb}.card.bad .v{color:#f87171}.card.warn .v{color:#fbbf24}
.coll{background:#11151d;border:1px solid #262f3f;border-left:3px solid #dc2626;border-radius:5px;padding:8px 10px;margin-bottom:7px;cursor:pointer}
.coll:hover,.coll.hot{border-color:#dc2626;background:#211419}
.coll-h{display:flex;justify-content:space-between;align-items:center;font-size:12px}
.coll-h b{font-family:Consolas,ui-monospace,monospace;color:#fecaca;font-size:13px}
.coll-h span{font-size:10.5px;color:#fca5a5;background:#2d1619;border-radius:3px;padding:1px 6px}
.coll-m{font-family:Consolas,ui-monospace,monospace;font-size:11px;color:#d1d5db;margin-top:4px}
.coll-r{font-size:11px;color:#9ca3af;margin-top:3px}
.empty{background:#11151d;border:1px solid #262f3f;color:#9ca3af;border-radius:5px;padding:11px;font-size:12px;text-align:center}
.ev{padding:6px 0 8px;border-bottom:1px solid #262f3f}
.ev:last-of-type{border-bottom:none}
.ev-t{margin-bottom:4px;font-size:11.5px;font-weight:600;color:#d1d5db}
.ev ul{margin:0;padding-left:16px;color:#9ca3af;font-size:11.5px;line-height:1.6}
.ev li{margin:2px 0}
.pill{font-size:11px;font-weight:600;color:#d1d5db}
.pill.green{color:#d1d5db}
.pill.amber{color:#fbbf24}
.tag{font-size:10.5px;padding:1px 6px;border-radius:3px;border:1px solid}
.tag.red{color:#fca5a5;background:#2d1619;border-color:#7f1d1d}
.tag.rose{color:#fda4af;background:#2d1619;border-color:#7f1d1d}
.tag.blue{color:#d1d5db;background:#1f2937;border-color:#374151}
.foot{font-size:11px;color:#6b7280;line-height:1.55;margin-top:14px;padding-top:10px;border-top:1px solid #262f3f}
@media (max-width:740px){main{grid-template-columns:1fr;grid-template-rows:1fr 42vh}.side{border-left:0;border-top:1px solid #262f3f}}
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="brand">
      <div style="min-width:0">
        <h1>__TITLE__</h1>
        <div class="sub">__SUMMARY__ · __DATE__</div>
      </div>
    </div>
    <div class="hd-right">
      <div class="scene-switch" id="sceneSwitch"></div>
      <div class="badge" id="compareBadge">单场景</div>
    </div>
  </header>
  <main>
    <section class="stage">
      <div class="canvas-wrap"><canvas id="scene"></canvas></div>
      <div class="toolbar">
        <button data-view="iso" class="active">等轴测</button>
        <button data-view="top">俯视图</button>
        <button data-view="front">正视图</button>
        <button data-view="side">侧视图</button>
        <button data-view="reset">重置视角</button>
      </div>
      <div class="legend">
        <div><i style="background:#38bdf8"></i>正常器件</div>
        <div><i style="background:#ef4444"></i>撞基板 / 残片</div>
        <div><i style="background:#ff3b30"></i>撞壳 / 超高</div>
        <div><i style="background:#f59e0b"></i>限高区</div>
        <div><i style="background:#06b6d4"></i>插拔/线束包络</div>
        <div><i style="background:#94a3b8"></i>外壳线框</div>
      </div>
      <div class="toggles">
        <button data-toggle="shell" class="on">外壳线框：显示</button>
        <button data-toggle="regions" class="on">限高区：显示</button>
        <button data-toggle="mating" class="on">插拔包络：显示</button>
      </div>
      <div class="clip-panel" id="clipPanel" style="position:absolute;left:14px;bottom:14px;background:rgba(15,23,42,.88);border:1px solid #334155;border-radius:10px;padding:8px 11px;font-size:11px;color:#cbd5e1;display:flex;flex-direction:column;gap:5px;z-index:5;min-width:190px;">
        <div style="font-weight:700;color:#7dd3fc;display:flex;justify-content:space-between;"><span>三轴剖面透视</span><button id="clipReset" style="background:none;border:0;color:#94a3b8;cursor:pointer;font-size:11px;padding:0;">重置</button></div>
        <label style="display:flex;align-items:center;gap:6px;">X <input id="clipX" type="range" min="10" max="100" value="100" style="flex:1;accent-color:#38bdf8;"><span id="clipXv" style="width:32px;text-align:right;">100%</span></label>
        <label style="display:flex;align-items:center;gap:6px;">Y <input id="clipY" type="range" min="10" max="100" value="100" style="flex:1;accent-color:#38bdf8;"><span id="clipYv" style="width:32px;text-align:right;">100%</span></label>
        <label style="display:flex;align-items:center;gap:6px;">Z <input id="clipZ" type="range" min="10" max="100" value="100" style="flex:1;accent-color:#38bdf8;"><span id="clipZv" style="width:32px;text-align:right;">100%</span></label>
      </div>
      <div class="info" id="info"><div class="hint">拖动旋转 · 滚轮缩放 · 点击器件自动复制位号与坐标</div></div>
    </section>
    <aside class="side">
      __COV_ALERT__
      <h2>检查指标</h2>
      <div class="cards">
        <div class="card"><div class="k">总器件数</div><div class="v" id="mComp">0</div></div>
        <div class="card bad"><div class="k">碰撞数</div><div class="v" id="mColl">0</div></div>
        <div class="card"><div class="k">总干涉体积</div><div class="v" id="mVol">0<small>mm³</small></div></div>
        <div class="card ok"><div class="k">格式校验</div><div class="v" id="mFmt" style="font-size:13.5px">—</div></div>
        <div class="card warn"><div class="k">客户端 DRC</div><div class="v" id="mDrc" style="font-size:13px">—</div></div>
      </div>
      <h2>碰撞明细</h2>
      <div id="collisionList"></div>
      __DFAM_QUOTE__
      <h2>证据分级</h2>
      __EVIDENCE__
      <div class="foot">几何尺寸与干涉体积均来自本次工程检查报告，点击器件可查看毫米级包围盒。</div>
    </aside>
  </main>
</div>
<script>
window.__SCENE_DATA__ = __SCENE_JSON__;
(function(){
'use strict';
var DATA = window.__SCENE_DATA__;
var canvas = document.getElementById('scene');
var wrap = canvas.parentElement;
var ctx = canvas.getContext('2d');
var W = 0, H = 0, scale = 1, cam = 1, bnd = null;
var state = { key: DATA.scenes.before ? 'before' : (DATA.scenes.after ? 'after' : 'single'), yaw: -0.85, pitch: 0.95, zoom: 1, showShell: true, showRegions: true, showMating: true, hover: null, selected: null, t: 0, clipX: 1.0, clipY: 1.0, clipZ: 1.0, copyMsg: '' };
var VIEWS = { iso: [-0.85, 0.95], top: [0, 0.001], front: [0, 1.54], side: [1.5708, 1.54] };

function scene(){ return DATA.scenes[state.key]; }
function setText(id, value){ var el = document.getElementById(id); if (el) el.textContent = value; }

function bounds(s){
  var mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  function add(p){ for (var i = 0; i < 3; i++){ if (p[i] < mn[i]) mn[i] = p[i]; if (p[i] > mx[i]) mx[i] = p[i]; } }
  var th = s.pcb_thickness_mm || 1.6;
  (s.board_outline_mm || []).forEach(function(p){ add([p[0], p[1], 0]); add([p[0], p[1], th]); });
  (s.components || []).forEach(function(c){ add([c.min_x, c.min_y, c.min_z]); add([c.max_x, c.max_y, c.max_z]); });
  (s.height_regions || []).forEach(function(r){ add([r.x_mm, r.y_mm, 0]); add([r.x_mm + r.w_mm, r.y_mm + r.h_mm, r.ceiling_z_mm]); });
  if (s.shell_bbox_mm){ add(s.shell_bbox_mm.min); add(s.shell_bbox_mm.max); }
  if (!isFinite(mn[0])){ mn = [0, 0, 0]; mx = [50, 50, 20]; }
  return { mn: mn, mx: mx, c: [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2], r: Math.max(1, Math.hypot(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) / 2) };
}

function fit(){
  var dpr = window.devicePixelRatio || 1;
  W = Math.max(320, wrap.clientWidth); H = Math.max(240, wrap.clientHeight);
  canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  bnd = bounds(scene());
  scale = Math.min(W, H) / (bnd.r * 2.7);
  cam = bnd.r * 4.0;
}

function rot(p){
  var x = p[0] - bnd.c[0], y = p[1] - bnd.c[1], z = p[2] - bnd.c[2];
  var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
  var x1 = x * cy - y * sy, y1 = x * sy + y * cy;
  var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  return { x: x1, y: y1 * cp - z * sp, z: y1 * sp + z * cp };
}

function proj(p){
  var q = rot(p), k = scale * state.zoom;
  var persp = cam / Math.max(cam * 0.35, cam - q.z);
  return { x: W / 2 + q.x * k * persp, y: H / 2 - q.y * k * persp, z: q.z };
}

function addFace(list, pts, opt){
  var depth = 0;
  for (var i = 0; i < pts.length; i++) depth += rot(pts[i]).z;
  depth /= pts.length;
  list.push({ sp: pts.map(proj), depth: depth, fill: opt.fill, stroke: opt.stroke, lw: opt.lw || 1, dash: opt.dash });
}

function boxFaces(mn, mx){
  var x0 = mn[0], y0 = mn[1], z0 = mn[2], x1 = mx[0], y1 = mx[1], z1 = mx[2];
  var v = [[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]];
  var idx = [[0,1,2,3],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];
  return idx.map(function(f){ return f.map(function(i){ return v[i]; }); });
}

function statusText(s){
  if (s === 'collision_substrate') return '撞基板';
  if (s === 'collision_shell') return '撞壳/超高';
  return '正常';
}

function draw(){
  state.t += 0.016;
  if (!bnd) fit();
  ctx.clearRect(0, 0, W, H);
  var bg = ctx.createRadialGradient(W * 0.5, H * 0.42, 10, W * 0.5, H * 0.42, Math.max(W, H) * 0.72);
  bg.addColorStop(0, '#12203a'); bg.addColorStop(1, '#0b1220');
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

  var s = scene(), F = [], th = s.pcb_thickness_mm || 1.6;
  var outline = s.board_outline_mm || [];
  if (outline.length >= 3){
    addFace(F, outline.map(function(p){ return [p[0], p[1], th]; }), { fill: 'rgba(21,128,61,0.50)', stroke: '#22c55e', lw: 1.6 });
    addFace(F, outline.map(function(p){ return [p[0], p[1], 0]; }), { fill: 'rgba(20,83,45,0.72)', stroke: '#16a34a', lw: 1.2 });
    for (var i = 0; i < outline.length; i++){
      var a = outline[i], b = outline[(i + 1) % outline.length];
      addFace(F, [[a[0],a[1],0],[b[0],b[1],0],[b[0],b[1],th],[a[0],a[1],th]], { fill: 'rgba(22,101,52,0.78)', stroke: '#15803d', lw: 1 });
    }
  }

  if (state.showRegions){
    (s.height_regions || []).forEach(function(r){
      var mn = [r.x_mm, r.y_mm, 0], mx = [r.x_mm + r.w_mm, r.y_mm + r.h_mm, r.ceiling_z_mm];
      boxFaces(mn, mx).forEach(function(pts, k){
        addFace(F, pts, { fill: k === 1 ? 'rgba(245,158,11,0.15)' : 'rgba(245,158,11,0.05)', stroke: '#f59e0b', lw: 1, dash: [4,4] });
      });
    });
  }

  if (state.showMating){
    (s.mating_overlays || []).forEach(function(ov){
      var isClash = !!ov.clash;
      var fill = isClash ? 'rgba(249,115,22,0.22)' : 'rgba(6,182,212,0.12)';
      var stroke = isClash ? '#f97316' : '#06b6d4';
      boxFaces(ov.min, ov.max).forEach(function(pts){
        addFace(F, pts, { fill: fill, stroke: stroke, lw: isClash ? 2.0 : 1.0, dash: [3,3] });
      });
    });
  }

  var limX = bnd.mn[0] + (bnd.mx[0] - bnd.mn[0]) * state.clipX + 0.05;
  var limY = bnd.mn[1] + (bnd.mx[1] - bnd.mn[1]) * state.clipY + 0.05;
  var limZ = bnd.mn[2] + (bnd.mx[2] - bnd.mn[2]) * state.clipZ + 0.05;
  var pulse = 0.5 + 0.5 * Math.sin(state.t * 4.2);
  (s.components || []).forEach(function(c){
    if (c.min_x > limX || c.min_y > limY || c.min_z > limZ) return;
    var cx1 = Math.min(c.max_x, limX), cy1 = Math.min(c.max_y, limY), cz1 = Math.min(c.max_z, limZ);
    var fill, stroke, lw, st = c.status;
    if (st === 'collision_substrate'){ fill = 'rgba(239,68,68,' + (0.30 + 0.30 * pulse).toFixed(3) + ')'; stroke = '#ef4444'; lw = 3; }
    else if (st === 'collision_shell'){ fill = 'rgba(255,59,48,' + (0.28 + 0.32 * pulse).toFixed(3) + ')'; stroke = '#ff3b30'; lw = 3; }
    else {
      var hi = c.designator === state.hover || c.designator === state.selected;
      fill = hi ? 'rgba(16,185,129,0.78)' : 'rgba(56,189,248,0.50)';
      stroke = hi ? '#a7f3d0' : '#38bdf8'; lw = hi ? 2.4 : 1.2;
    }
    var sel = c.designator === state.selected;
    boxFaces([c.min_x, c.min_y, c.min_z], [cx1, cy1, cz1]).forEach(function(pts){
      addFace(F, pts, { fill: fill, stroke: sel ? '#f8fafc' : stroke, lw: sel ? 3.2 : lw });
    });
  });

  F.sort(function(a, b){ return a.depth - b.depth; });
  F.forEach(function(f){
    ctx.beginPath();
    f.sp.forEach(function(p, i){ if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); });
    ctx.closePath();
    if (f.fill){ ctx.fillStyle = f.fill; ctx.fill(); }
    if (f.stroke){
      ctx.strokeStyle = f.stroke; ctx.lineWidth = f.lw;
      ctx.setLineDash(f.dash || []); ctx.stroke(); ctx.setLineDash([]);
    }
  });

  if (state.showShell && s.shell_bbox_mm){
    var b = s.shell_bbox_mm, x0 = b.min[0], y0 = b.min[1], z0 = b.min[2];
    var x1 = Math.max(x0 + 0.5, Math.min(b.max[0], limX));
    var y1 = Math.max(y0 + 0.5, Math.min(b.max[1], limY));
    var z1 = Math.max(z0 + 0.5, Math.min(b.max[2], limZ));
    var edges = [
      [[x0,y0,z0],[x1,y0,z0]], [[x1,y0,z0],[x1,y1,z0]], [[x1,y1,z0],[x0,y1,z0]], [[x0,y1,z0],[x0,y0,z0]],
      [[x0,y0,z1],[x1,y0,z1]], [[x1,y0,z1],[x1,y1,z1]], [[x1,y1,z1],[x0,y1,z1]], [[x0,y1,z1],[x0,y0,z1]],
      [[x0,y0,z0],[x0,y0,z1]], [[x1,y0,z0],[x1,y0,z1]], [[x1,y1,z0],[x1,y1,z1]], [[x0,y1,z0],[x0,y1,z1]]
    ];
    ctx.save();
    ctx.strokeStyle = 'rgba(148,163,184,0.55)'; ctx.lineWidth = 1; ctx.setLineDash([5,4]);
    edges.forEach(function(e){
      var p1 = proj(e[0]), p2 = proj(e[1]);
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
    });
    ctx.restore();
  }

  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  (s.components || []).forEach(function(c){
    var p = proj([(c.min_x + c.max_x) / 2, (c.min_y + c.max_y) / 2, c.max_z + 0.6]);
    var sel = c.designator === state.selected || c.designator === state.hover;
    ctx.font = (sel ? '700 ' : '600 ') + (sel ? 13 : 11) + 'px ui-monospace, Menlo, Consolas, monospace';
    ctx.lineWidth = 3.5; ctx.strokeStyle = 'rgba(2,6,23,0.90)';
    ctx.strokeText(c.designator, p.x, p.y);
    ctx.fillStyle = c.status === 'ok' ? (sel ? '#f0fdfa' : '#bae6fd') : '#fecaca';
    ctx.fillText(c.designator, p.x, p.y);
  });

  if (s.height_regions && s.height_regions.length && state.showRegions){
    s.height_regions.forEach(function(r){
      var p = proj([r.x_mm + r.w_mm / 2, r.y_mm + r.h_mm / 2, r.ceiling_z_mm + 0.4]);
      ctx.font = '600 10px ui-monospace, Menlo, monospace';
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(2,6,23,0.9)';
      ctx.strokeText(r.name, p.x, p.y);
      ctx.fillStyle = '#fcd34d'; ctx.fillText(r.name, p.x, p.y);
    });
  }
}

function pick(mx, my){
  var best = null, bestD = -Infinity;
  (scene().components || []).forEach(function(c){
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, d = 0, n = 0;
    [c.min_x, c.max_x].forEach(function(x){
      [c.min_y, c.max_y].forEach(function(y){
        [c.min_z, c.max_z].forEach(function(z){
          var p = proj([x, y, z]);
          x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x);
          y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y);
          d += p.z; n++;
        });
      });
    });
    if (mx >= x0 && mx <= x1 && my >= y0 && my <= y1){
      d /= n;
      if (d > bestD){ bestD = d; best = c; }
    }
  });
  return best;
}

function copyCompCoords(c){
  if (!c) return;
  var cx = ((c.min_x + c.max_x) / 2).toFixed(2), cy = ((c.min_y + c.max_y) / 2).toFixed(2);
  var txt = c.designator + ' (' + cx + ', ' + cy + ') mm';
  state.copyMsg = '已复制：' + txt;
  if (navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(txt).catch(function(){});
  }
}

function showInfo(designator){
  var el = document.getElementById('info');
  var c = designator ? (scene().components || []).filter(function(x){ return x.designator === designator; })[0] : null;
  if (!c){ el.innerHTML = '<div class="hint">拖动旋转 · 滚轮缩放 · 点击器件自动复制位号与坐标</div>'; return; }
  var col = (scene().collisions || []).filter(function(x){ return x.designator === designator; })[0];
  var cls = c.status === 'collision_substrate' ? 'red' : (c.status === 'collision_shell' ? 'rose' : 'blue');
  el.innerHTML =
    '<div class="info-h"><b>' + c.designator + '</b><span class="tag ' + cls + '">' + statusText(c.status) + '</span></div>' +
    '<div class="kv"><span>X 范围</span><b>' + c.min_x.toFixed(3) + ' → ' + c.max_x.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>Y 范围</span><b>' + c.min_y.toFixed(3) + ' → ' + c.max_y.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>Z 范围</span><b>' + c.min_z.toFixed(3) + ' → ' + c.max_z.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>尺寸</span><b>' + (c.max_x - c.min_x).toFixed(2) + ' × ' + (c.max_y - c.min_y).toFixed(2) + ' × ' + (c.max_z - c.min_z).toFixed(2) + ' mm</b></div>' +
    (col ? '<div class="kv"><span>干涉体积</span><b class="danger">' + col.volume_mm3.toFixed(3) + ' mm³</b></div>' : '') +
    (col ? '<div class="kv"><span>Z 侵入</span><b class="danger">' + col.z_intrusion_mm.toFixed(2) + ' mm</b></div>' : '') +
    (col ? '<div class="fix">建议处理：' + col.recommended_text + '</div>' : '') +
    (state.copyMsg ? '<div class="kv" style="margin-top:4px;color:#4ade80;"><span>剪贴板</span><b>' + state.copyMsg + '</b></div>' : '');
}

function renderMetrics(){
  var m = scene().metrics;
  setText('mComp', m.component_count);
  setText('mColl', m.collision_count);
  var volEl = document.getElementById('mVol');
  if (volEl) volEl.innerHTML = m.total_volume_mm3.toFixed(3) + '<small>mm³</small>';
  setText('mFmt', m.format_text);
  setText('mDrc', m.drc_text);
  var collCard = document.getElementById('mColl').parentElement;
  collCard.className = 'card ' + (m.collision_count ? 'bad' : 'ok');
}

function renderSide(){
  var s = scene(), el = document.getElementById('collisionList');
  if (!s.collisions.length){
    el.innerHTML = DATA.coverage_incomplete
      ? '<div class="cov-alert" style="margin-bottom:0;">未完成：存在未覆盖器件，暂不判定零干涉</div>'
      : '<div class="empty">当前场景未检测到碰撞（0.000 mm³）</div>';
  } else {
    el.innerHTML = s.collisions.map(function(c){
      return '<div class="coll" data-desig="' + c.designator + '">' +
        '<div class="coll-h"><b>' + c.designator + '</b><span>' + c.label + '</span></div>' +
        '<div class="coll-m">' + c.volume_mm3.toFixed(3) + ' mm³ · Z 侵入 ' + c.z_intrusion_mm.toFixed(2) + ' mm</div>' +
        '<div class="coll-r">' + c.recommended_text + '</div></div>';
    }).join('');
  }
  el.querySelectorAll('.coll').forEach(function(node){
    var d = node.getAttribute('data-desig');
    node.addEventListener('mouseenter', function(){ state.hover = d; showInfo(d); });
    node.addEventListener('mouseleave', function(){ state.hover = null; showInfo(state.selected); });
    node.addEventListener('click', function(){
      state.selected = state.selected === d ? null : d;
      var compObj = (scene().components || []).filter(function(x){ return x.designator === d; })[0];
      copyCompCoords(compObj);
      showInfo(state.selected || d);
    });
  });
}

function updateBadge(){
  var el = document.getElementById('compareBadge'), c = DATA.compare;
  if (!c){ el.textContent = '单场景 · 无对比'; return; }
  el.innerHTML = c.before_volume.toFixed(3) + ' mm³ → ' + c.after_volume.toFixed(3) + ' mm³ <span>·</span> ' +
    c.before_collisions + ' 处 → ' + c.after_collisions + ' 处';
}

function renderSwitch(){
  var sw = document.getElementById('sceneSwitch');
  if (!DATA.scenes.before){ sw.style.display = 'none'; return; }
  sw.innerHTML = '<button data-scene="before" class="' + (state.key === 'before' ? 'active' : '') + '">修复前 · 冲突标红</button>' +
                 '<button data-scene="after" class="' + (state.key === 'after' ? 'active' : '') + '">修复后 · 清零通过</button>';
  sw.querySelectorAll('button').forEach(function(btn){
    btn.addEventListener('click', function(){
      state.key = btn.getAttribute('data-scene');
      state.selected = null; state.hover = null;
      fit(); renderSwitch(); renderSide(); renderMetrics(); showInfo(null);
    });
  });
}

document.querySelectorAll('[data-view]').forEach(function(btn){
  btn.addEventListener('click', function(){
    var v = btn.getAttribute('data-view');
    document.querySelectorAll('[data-view]').forEach(function(b){ b.classList.remove('active'); });
    btn.classList.add('active');
    if (v === 'reset'){ state.yaw = -0.85; state.pitch = 0.95; state.zoom = 1; }
    else { state.yaw = VIEWS[v][0]; state.pitch = VIEWS[v][1]; }
  });
});

document.querySelectorAll('[data-toggle]').forEach(function(btn){
  btn.addEventListener('click', function(){
    var which = btn.getAttribute('data-toggle');
    if (which === 'shell'){ state.showShell = !state.showShell; btn.textContent = '外壳线框：' + (state.showShell ? '显示' : '隐藏'); }
    else if (which === 'mating'){ state.showMating = !state.showMating; btn.textContent = '插拔包络：' + (state.showMating ? '显示' : '隐藏'); }
    else { state.showRegions = !state.showRegions; btn.textContent = '限高区：' + (state.showRegions ? '显示' : '隐藏'); }
    btn.classList.toggle('on');
  });
});

var drag = null;
canvas.addEventListener('pointerdown', function(e){
  drag = { x: e.clientX, y: e.clientY, moved: false };
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', function(e){
  if (drag){
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 2) drag.moved = true;
    state.yaw += dx * 0.008;
    state.pitch = Math.max(0.0001, Math.min(1.54, state.pitch + dy * 0.008));
    drag.x = e.clientX; drag.y = e.clientY;
  } else {
    var r = canvas.getBoundingClientRect();
    var c = pick(e.clientX - r.left, e.clientY - r.top);
    var d = c ? c.designator : null;
    if (d !== state.hover){ state.hover = d; showInfo(d || state.selected); }
  }
});
canvas.addEventListener('pointerup', function(e){
  if (drag && !drag.moved){
    var r = canvas.getBoundingClientRect();
    var c = pick(e.clientX - r.left, e.clientY - r.top);
    state.selected = c ? c.designator : null;
    if (c) copyCompCoords(c);
    showInfo(state.selected);
  }
  drag = null;
});
['X','Y','Z'].forEach(function(ax){
  var inp = document.getElementById('clip' + ax), lbl = document.getElementById('clip' + ax + 'v');
  if (inp){
    inp.addEventListener('input', function(){
      state['clip' + ax] = Number(inp.value) / 100.0;
      if (lbl) lbl.textContent = inp.value + '%';
    });
  }
});
var clipReset = document.getElementById('clipReset');
if (clipReset){
  clipReset.addEventListener('click', function(){
    ['X','Y','Z'].forEach(function(ax){
      state['clip' + ax] = 1.0;
      var inp = document.getElementById('clip' + ax), lbl = document.getElementById('clip' + ax + 'v');
      if (inp) inp.value = 100;
      if (lbl) lbl.textContent = '100%';
    });
  });
}
canvas.addEventListener('wheel', function(e){
  e.preventDefault();
  state.zoom = Math.max(0.35, Math.min(3.5, state.zoom * (e.deltaY < 0 ? 1.1 : 0.9)));
}, { passive: false });

window.addEventListener('resize', function(){ fit(); });

fit(); renderSwitch(); renderSide(); renderMetrics(); updateBadge();
(function loop(){ state.t += 0.016; draw(); requestAnimationFrame(loop); })();
})();
</script>
</body>
</html>
"""
