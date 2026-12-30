"""Offline single-file 3D collision, STL shell mesh, thermal & Pareto inspection report generator.

Pure Python standard library + embedded HTML5 Canvas renderer.
No CDN, no external assets: the produced .html works on an air-gapped machine.
"""

from __future__ import annotations

import json
import math
import struct
from datetime import datetime
from html import escape as _escape
from pathlib import Path
from typing import Any

__all__ = [
    "generate_3d_html_report",
    "generate_3d_collision_html",
    "_extract_stl_mesh_payload",
]


# ---------------------------------------------------------------------------
# small normalisation helpers
# ---------------------------------------------------------------------------

def _f(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        val = float(value)
        return val if math.isfinite(val) else default
    except (TypeError, ValueError):
        return default


def _opt_f(value: Any) -> float | None:
    try:
        if value is None:
            return None
        val = float(value)
        return val if math.isfinite(val) else None
    except (TypeError, ValueError):
        return None


def _num2(value: float) -> int | float:
    if not math.isfinite(value):
        return 0
    r = round(float(value), 2)
    if r == 0.0:
        return 0
    ir = int(r)
    return ir if r == ir else r


def _iter_dicts(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _iter_dicts(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _iter_dicts(value)


def _walk_pairs(obj: Any):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key, value
            yield from _walk_pairs(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk_pairs(value)


def _find_first(obj: Any, key: str):
    for item in _iter_dicts(obj):
        if key in item:
            return item[key]
    return None


def _bbox_norm(raw: Any):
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


def _outline_norm(raw: Any):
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


# ---------------------------------------------------------------------------
# WP12: Pure-stdlib binary/ASCII STL parser & deterministic uniform decimator
# ---------------------------------------------------------------------------

def _compute_unit_normal(
    fn: tuple[float, float, float],
    v0: tuple[float, float, float],
    v1: tuple[float, float, float],
    v2: tuple[float, float, float],
) -> tuple[float, float, float]:
    e1x, e1y, e1z = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    e2x, e2y, e2z = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    cx = e1y * e2z - e1z * e2y
    cy = e1z * e2x - e1x * e2z
    cz = e1x * e2y - e1y * e2x
    clen = math.hypot(cx, cy, cz)
    if clen > 1e-12:
        return (cx / clen, cy / clen, cz / clen)
    flen = math.hypot(fn[0], fn[1], fn[2])
    if flen > 1e-12:
        return (fn[0] / flen, fn[1] / flen, fn[2] / flen)
    return (0.0, 0.0, 1.0)


def _extract_stl_mesh_payload(
    stl_path: str | Path | None,
    max_triangles: int = 900,
) -> dict[str, Any] | None:
    """Read binary or ASCII STL and deterministically downsample to <= max_triangles.

    Returns a compact JSON-ready dictionary with flat 2-decimal `verts` (9 * N)
    and unit face `normals` (3 * N), or None if file does not exist / empty.
    """
    if not stl_path:
        return None
    p = Path(stl_path)
    if not p.is_file():
        return None
    try:
        data = p.read_bytes()
    except OSError:
        return None
    if len(data) < 15:
        return None

    max_t = max(1, int(max_triangles))

    is_binary = False
    if len(data) >= 84:
        n_header = struct.unpack_from("<I", data, 80)[0]
        if n_header > 0 and 84 + 50 * n_header == len(data):
            is_binary = True
        elif not data[:80].lstrip().startswith(b"solid") or b"\x00" in data[: min(len(data), 512)]:
            is_binary = True

    raw_tris: list[tuple[
        tuple[float, float, float],
        tuple[float, float, float],
        tuple[float, float, float],
        tuple[float, float, float],
    ]] = []

    if is_binary and len(data) >= 84:
        n_header = struct.unpack_from("<I", data, 80)[0]
        avail = (len(data) - 84) // 50
        total_rec = min(n_header, avail) if n_header > 0 else avail
        if total_rec <= 0:
            return None
        for idx in range(total_rec):
            vals = struct.unpack_from("<12f", data, 84 + idx * 50)
            if not all(math.isfinite(x) for x in vals):
                continue
            raw_tris.append((
                (vals[0], vals[1], vals[2]),
                (vals[3], vals[4], vals[5]),
                (vals[6], vals[7], vals[8]),
                (vals[9], vals[10], vals[11]),
            ))
    else:
        text = data.decode("utf-8", errors="ignore")
        cur_fn: tuple[float, float, float] = (0.0, 0.0, 0.0)
        cur_v: list[tuple[float, float, float]] = []
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("facet normal "):
                parts = s.split()
                if len(parts) >= 5:
                    try:
                        fx, fy, fz = float(parts[2]), float(parts[3]), float(parts[4])
                        if math.isfinite(fx) and math.isfinite(fy) and math.isfinite(fz):
                            cur_fn = (fx, fy, fz)
                    except ValueError:
                        cur_fn = (0.0, 0.0, 0.0)
                cur_v = []
            elif s.startswith("vertex "):
                parts = s.split()
                if len(parts) >= 4:
                    try:
                        vx, vy, vz = float(parts[1]), float(parts[2]), float(parts[3])
                    except ValueError:
                        continue
                    if not (math.isfinite(vx) and math.isfinite(vy) and math.isfinite(vz)):
                        continue
                    cur_v.append((vx, vy, vz))
                    if len(cur_v) == 3:
                        raw_tris.append((cur_fn, cur_v[0], cur_v[1], cur_v[2]))
                        cur_v = []

    source_count = len(raw_tris)
    if source_count == 0:
        return None

    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    for _fn, v0, v1, v2 in raw_tris:
        for vx, vy, vz in (v0, v1, v2):
            if vx < min_x:
                min_x = vx
            if vx > max_x:
                max_x = vx
            if vy < min_y:
                min_y = vy
            if vy > max_y:
                max_y = vy
            if vz < min_z:
                min_z = vz
            if vz > max_z:
                max_z = vz

    if source_count > max_t:
        # Fixed rational stride: strictly deterministic uniform sampling across [0, source_count - 1]
        sampled = [raw_tris[(i * source_count) // max_t] for i in range(max_t)]
    else:
        sampled = raw_tris

    verts: list[int | float] = []
    normals: list[int | float] = []
    for fn, v0, v1, v2 in sampled:
        nx, ny, nz = _compute_unit_normal(fn, v0, v1, v2)
        verts.extend((
            _num2(v0[0]), _num2(v0[1]), _num2(v0[2]),
            _num2(v1[0]), _num2(v1[1]), _num2(v1[2]),
            _num2(v2[0]), _num2(v2[1]), _num2(v2[2]),
        ))
        normals.extend((_num2(nx), _num2(ny), _num2(nz)))

    return {
        "source_triangles": source_count,
        "triangle_count": len(sampled),
        "verts": verts,
        "normals": normals,
        "bbox": {
            "min": [_num2(min_x), _num2(min_y), _num2(min_z)],
            "max": [_num2(max_x), _num2(max_y), _num2(max_z)],
        },
    }


def _extract_shell_meshes(shell_stls: dict[str, Any] | None, max_triangles: int = 900) -> dict[str, Any]:
    if not isinstance(shell_stls, dict):
        return {}
    valid_items = [(str(k), v) for k, v in shell_stls.items() if v and Path(v).is_file()]
    if not valid_items:
        return {}
    # Keep dual-shell embedded JSON payload within ~30-60 KB budget while allowing <=900 for single shell
    per_shell_budget = max_triangles if len(valid_items) <= 1 else min(max_triangles, max(300, 1100 // len(valid_items)))
    meshes: dict[str, Any] = {}
    for key, path_val in valid_items:
        mesh = _extract_stl_mesh_payload(path_val, max_triangles=per_shell_budget)
        if not mesh or mesh.get("triangle_count", 0) <= 0:
            continue
        k_low = key.lower()
        role = "top" if any(tok in k_low for tok in ("top", "lid", "upper", "cover")) else "bottom"
        mesh["role"] = role
        meshes[key] = mesh
    return meshes


# ---------------------------------------------------------------------------
# WP12: Thermal / Structural / Pareto payload normalisers
# ---------------------------------------------------------------------------

def _normalize_thermal(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, dict) or not raw:
        return None
    temps_map: dict[str, float] = {}
    powers_map: dict[str, float] = {}

    raw_powers = raw.get("component_powers_w") or raw.get("powers_w")
    if isinstance(raw_powers, dict):
        for k, v in raw_powers.items():
            pv = _opt_f(v)
            if pv is not None:
                powers_map[str(k)] = round(pv, 3)

    ct = raw.get("component_temps_c")
    if ct is None:
        ct = raw.get("components")
    if isinstance(ct, dict):
        for k, v in ct.items():
            des = str(k)
            if isinstance(v, dict):
                tv = _opt_f(v.get("temp_c", v.get("junction_c", v.get("t_junction_c", v.get("temperature_c")))))
                if tv is not None:
                    temps_map[des] = round(tv, 2)
                pv = _opt_f(v.get("power_w", v.get("pd_w")))
                if pv is not None:
                    powers_map[des] = round(pv, 3)
            else:
                tv = _opt_f(v)
                if tv is not None:
                    temps_map[des] = round(tv, 2)
    elif isinstance(ct, list):
        for item in ct:
            if not isinstance(item, dict) or not item.get("designator"):
                continue
            des = str(item["designator"])
            tv = _opt_f(item.get("temp_c", item.get("junction_c", item.get("t_junction_c", item.get("temperature_c")))))
            if tv is not None:
                temps_map[des] = round(tv, 2)
            pv = _opt_f(item.get("power_w", item.get("pd_w")))
            if pv is not None:
                powers_map[des] = round(pv, 3)

    hotspots: list[dict[str, Any]] = []
    raw_hs = raw.get("hotspots")
    if isinstance(raw_hs, list):
        for h in raw_hs:
            if isinstance(h, dict) and h.get("designator"):
                des = str(h["designator"])
                tv = _opt_f(h.get("temp_c", h.get("junction_c", h.get("t_junction_c", temps_map.get(des)))))
                tc = round(tv if tv is not None else 25.0, 2)
                temps_map.setdefault(des, tc)
                pv = _opt_f(h.get("power_w", h.get("pd_w")))
                if pv is not None:
                    powers_map.setdefault(des, round(pv, 3))
                hotspots.append({
                    "designator": des,
                    "temp_c": tc,
                    "power_w": powers_map.get(des),
                })
            elif isinstance(h, str) and h in temps_map:
                hotspots.append({
                    "designator": h,
                    "temp_c": temps_map[h],
                    "power_w": powers_map.get(h),
                })

    if not hotspots and temps_map:
        sorted_pairs = sorted(temps_map.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        hotspots = [
            {"designator": k, "temp_c": v, "power_w": powers_map.get(k)}
            for k, v in sorted_pairs
        ]
    else:
        hotspots = sorted(hotspots, key=lambda item: (-item["temp_c"], item["designator"]))[:3]

    t_amb = _f(raw.get("t_ambient_c", raw.get("ambient_c")), 25.0)
    t_air = _f(raw.get("t_air_internal_c", raw.get("internal_air_c")), t_amb)
    air_rise = _opt_f(raw.get("air_rise_c", raw.get("delta_t_air_c")))
    if air_rise is None:
        air_rise = max(0.0, t_air - t_amb)

    default_max_j = max(temps_map.values()) if temps_map else t_air
    max_j = _f(raw.get("max_junction_c", raw.get("t_junction_max_c")), default_max_j)
    max_wall = _f(raw.get("max_wall_c", raw.get("t_wall_max_c")), t_air)
    hdt_c = _f(raw.get("material_hdt_c", raw.get("hdt_c")), 0.0)
    chimney = _f(raw.get("chimney_flow_cm3_s", raw.get("airflow_cm3_s")), 0.0)
    tot_p = _f(raw.get("total_power_w", raw.get("power_total_w")), sum(powers_map.values()) if powers_map else 0.0)

    raw_risk = str(raw.get("hdt_risk", raw.get("hdt_status", ""))).strip().upper()
    if raw.get("hdt_pass") is False or raw_risk in ("HIGH", "FAIL", "DANGER", "CRITICAL") or (hdt_c > 0 and max_wall >= hdt_c):
        hdt_cls = "bad"
        hdt_text = f"超限 ({max_wall:.1f}/{hdt_c:.0f}°C)" if hdt_c > 0 else "超限"
    elif raw_risk in ("MEDIUM", "WARN", "WARNING") or (hdt_c > 0 and (hdt_c - max_wall) < 10.0):
        hdt_cls = "warn"
        hdt_text = f"临界 ({max_wall:.1f}/{hdt_c:.0f}°C)" if hdt_c > 0 else "临界"
    else:
        hdt_cls = "ok"
        hdt_text = f"安全 ({max_wall:.1f}/{hdt_c:.0f}°C)" if hdt_c > 0 else "安全"

    return {
        "component_temps_c": temps_map,
        "component_powers_w": powers_map,
        "hotspots": hotspots,
        "t_ambient_c": round(t_amb, 2),
        "t_air_internal_c": round(t_air, 2),
        "air_rise_c": round(air_rise, 2),
        "max_junction_c": round(max_j, 2),
        "max_wall_c": round(max_wall, 2),
        "material_hdt_c": round(hdt_c, 2),
        "chimney_flow_cm3_s": round(chimney, 2),
        "total_power_w": round(tot_p, 3),
        "hdt_cls": hdt_cls,
        "hdt_text": hdt_text,
    }


def _normalize_structural(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, dict) or not raw:
        return None
    snap = raw.get("snap_fit") if isinstance(raw.get("snap_fit"), dict) else {}
    lid = raw.get("lid_stiffness") if isinstance(raw.get("lid_stiffness"), dict) else {}
    roof = raw.get("stepped_roof") if isinstance(raw.get("stepped_roof"), dict) else {}

    snap_sf = _opt_f(
        snap.get(
            "safety_factor",
            snap.get("sf", snap.get("min_safety_factor", snap.get("strain_safety_factor", raw.get("snap_safety_factor", raw.get("safety_factor"))))),
        )
    )
    lid_defl = _opt_f(
        lid.get(
            "deflection_mm",
            lid.get("max_deflection_mm", lid.get("center_deflection_mm", lid.get("deflection_30n_mm", lid.get("delta_max_mm", raw.get("lid_deflection_mm"))))),
        )
    )
    lid_load = _f(lid.get("load_n", lid.get("force_n")), 30.0)

    saved_pct = _opt_f(
        roof.get(
            "volume_saved_pct",
            roof.get("saved_volume_pct", roof.get("volume_reduction_pct", roof.get("shrink_pct", roof.get("saving_pct", raw.get("volume_saved_pct"))))),
        )
    )
    if saved_pct is None:
        v_flat = _opt_f(roof.get("flat_volume_mm3", roof.get("volume_before_mm3", roof.get("flat_volume_cm3", roof.get("volume_before_cm3")))))
        v_step = _opt_f(roof.get("stepped_volume_mm3", roof.get("volume_after_mm3", roof.get("stepped_volume_cm3", roof.get("volume_after_cm3")))))
        if v_flat is not None and v_step is not None and v_flat > 1e-6:
            saved_pct = max(0.0, (1.0 - v_step / v_flat) * 100.0)

    return {
        "snap_safety_factor": round(snap_sf, 2) if snap_sf is not None else None,
        "lid_deflection_mm": round(lid_defl, 3) if lid_defl is not None else None,
        "lid_load_n": round(lid_load, 0),
        "stepped_saved_pct": round(saved_pct, 1) if saved_pct is not None else None,
    }


def _lookup_curve_5000(curve: Any, sid: str, proc: str) -> float | None:
    if isinstance(curve, dict):
        for k in ("5000", 5000):
            if k in curve and isinstance(curve[k], (int, float)):
                return _opt_f(curve[k])
        for key_candidate in (sid, proc, proc.lower()):
            sub = curve.get(key_candidate)
            if isinstance(sub, dict):
                for k in ("5000", 5000, "unit_price_5000_cny", "amortized_5000_cny"):
                    if k in sub:
                        val = _opt_f(sub[k])
                        if val is not None:
                            return val
            elif isinstance(sub, list):
                res = _lookup_curve_5000(sub, sid, proc)
                if res is not None:
                    return res
        pts = curve.get("points") or curve.get("quantities")
        if isinstance(pts, list):
            return _lookup_curve_5000(pts, sid, proc)
    elif isinstance(curve, list):
        for item in curve:
            if not isinstance(item, dict):
                continue
            qty = item.get("qty", item.get("quantity", item.get("n")))
            if qty == 5000 or str(qty) == "5000":
                for k in (
                    "unit_price_cny",
                    "amortized_unit_cny",
                    "injection_unit_cny",
                    "price_cny",
                    sid,
                    proc,
                    proc.lower(),
                ):
                    if k in item:
                        val = _opt_f(item[k])
                        if val is not None:
                            return val
    return None


def _normalize_pareto(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, dict) or not raw:
        return None
    raw_schemes = raw.get("schemes") or raw.get("candidates") or raw.get("options")
    if not isinstance(raw_schemes, list) or not raw_schemes:
        return None

    sel_raw = raw.get("selected", raw.get("recommended"))
    sel_tokens: set[str] = set()
    if isinstance(sel_raw, str) and sel_raw.strip():
        sel_tokens.add(sel_raw.strip())
    elif isinstance(sel_raw, dict):
        for k in ("id", "scheme_id", "key", "code", "name", "label"):
            if sel_raw.get(k):
                sel_tokens.add(str(sel_raw[k]).strip())

    prod_curve = raw.get("production_curve")
    rows: list[dict[str, Any]] = []
    for idx, sc in enumerate(raw_schemes):
        if not isinstance(sc, dict):
            continue
        sid = str(sc.get("id") or sc.get("scheme_id") or sc.get("key") or sc.get("code") or sc.get("name") or f"S{idx + 1}")
        name = str(sc.get("name") or sc.get("label") or sc.get("title") or sid)
        proc = str(sc.get("process_label") or sc.get("process") or sc.get("material") or "—").upper()

        vol_cm3 = _opt_f(sc.get("volume_cm3", sc.get("enclosure_volume_cm3", sc.get("shell_volume_cm3", sc.get("box_volume_cm3")))))
        if vol_cm3 is None:
            vol_mm3 = _opt_f(sc.get("volume_mm3", sc.get("shell_volume_mm3")))
            if vol_mm3 is not None:
                vol_cm3 = vol_mm3 / 1000.0

        th_sub = sc.get("thermal") if isinstance(sc.get("thermal"), dict) else {}
        tj_c = _opt_f(sc.get("max_junction_c", sc.get("tj_max_c", sc.get("temp_max_c", th_sub.get("max_junction_c")))))

        st_sub = sc.get("structural") if isinstance(sc.get("structural"), dict) else {}
        sf = _opt_f(sc.get("safety_factor", sc.get("min_safety_factor", sc.get("snap_safety_factor", sc.get("structural_sf", st_sub.get("safety_factor"))))))

        qt_sub = sc.get("quote") if isinstance(sc.get("quote"), dict) else {}
        pr_sub = sc.get("pricing") if isinstance(sc.get("pricing"), dict) else {}
        p1 = _opt_f(
            sc.get(
                "unit_price_cny",
                sc.get("price_1_cny", sc.get("single_price_cny", sc.get("proto_price_cny", qt_sub.get("unit_price_cny", pr_sub.get("1", pr_sub.get(1)))))),
            )
        )
        p5k = _opt_f(
            sc.get(
                "amortized_5000_cny",
                sc.get(
                    "price_5000_cny",
                    sc.get(
                        "batch_5000_unit_cny",
                        sc.get(
                            "mass_5000_cny",
                            sc.get("tooling_amortized_5000_cny", pr_sub.get("5000", pr_sub.get(5000))),
                        ),
                    ),
                ),
            )
        )
        if p5k is None:
            p5k = _lookup_curve_5000(sc.get("production_curve"), sid, proc)
        if p5k is None:
            p5k = _lookup_curve_5000(prod_curve, sid, proc)

        is_sel = bool(
            sc.get("selected")
            or sc.get("recommended")
            or sc.get("is_selected")
            or (sid in sel_tokens)
            or (name in sel_tokens)
        )
        rows.append({
            "id": sid,
            "name": name,
            "process": proc,
            "volume_cm3": round(vol_cm3, 1) if vol_cm3 is not None else None,
            "max_junction_c": round(tj_c, 1) if tj_c is not None else None,
            "safety_factor": round(sf, 2) if sf is not None else None,
            "price_1_cny": round(p1, 1) if p1 is not None else None,
            "price_5000_cny": round(p5k, 2) if p5k is not None else None,
            "selected": is_sel,
        })

    if rows and not any(r["selected"] for r in rows) and isinstance(sel_raw, int) and 0 <= sel_raw < len(rows):
        rows[sel_raw]["selected"] = True

    crossover_qty = None
    if isinstance(prod_curve, dict):
        cq = _opt_f(prod_curve.get("crossover_qty", prod_curve.get("breakeven_qty", prod_curve.get("injection_crossover_qty"))))
        if cq is not None and cq > 0:
            crossover_qty = int(round(cq))

    return {
        "rows": rows,
        "crossover_qty": crossover_qty,
        "assumed_audit": raw.get("assumed_audit") if isinstance(raw.get("assumed_audit"), dict) else None,
        "assumed_sensitivity": raw.get("assumed_sensitivity") if isinstance(raw.get("assumed_sensitivity"), dict) else None,
    }


def _render_thermal_structural_html(
    thermal_norm: dict[str, Any] | None,
    structural_norm: dict[str, Any] | None,
) -> str:
    if not thermal_norm and not structural_norm:
        return ""
    cards: list[str] = []
    if thermal_norm:
        tj = thermal_norm["max_junction_c"]
        tj_cls = "bad" if tj >= 100.0 else ("warn" if tj >= 80.0 else "ok")
        rise = thermal_norm["air_rise_c"]
        flow = thermal_norm["chimney_flow_cm3_s"]
        cards.append(
            f'<div class="card {tj_cls}"><div class="k">稳态最高结温 Tj,max</div>'
            f'<div class="v">{tj:.1f}<small>°C</small></div></div>'
        )
        cards.append(
            f'<div class="card"><div class="k">壳内温升 / 烟囱流量</div>'
            f'<div class="v" style="font-size:13.5px">+{rise:.1f}<small>°C</small> · {flow:.1f}<small>cm³/s</small></div></div>'
        )
        cards.append(
            f'<div class="card {thermal_norm["hdt_cls"]}" style="grid-column:span 2"><div class="k">HDT 热变形风险状态</div>'
            f'<div class="v" style="font-size:13.5px">{_escape(thermal_norm["hdt_text"])}</div></div>'
        )
    if structural_norm:
        sf = structural_norm["snap_safety_factor"]
        sf_txt = f"{sf:.2f}×" if sf is not None else "—"
        sf_cls = "ok" if (sf is None or sf >= 1.25) else ("warn" if sf >= 1.0 else "bad")

        defl = structural_norm["lid_deflection_mm"]
        load_n = int(structural_norm["lid_load_n"])
        defl_txt = f'{defl:.2f}<small>mm</small>' if defl is not None else "—"
        defl_cls = "ok" if (defl is None or defl <= 0.8) else ("warn" if defl <= 1.5 else "bad")

        sv = structural_norm["stepped_saved_pct"]
        sv_txt = f'{sv:.1f}<small>%</small>' if sv is not None else "—"

        cards.append(
            f'<div class="card {sf_cls}"><div class="k">U 槽卡扣安全系数</div>'
            f'<div class="v">{sf_txt}</div></div>'
        )
        cards.append(
            f'<div class="card {defl_cls}"><div class="k">{load_n}N 顶盖挠度</div>'
            f'<div class="v">{defl_txt}</div></div>'
        )
        cards.append(
            f'<div class="card" style="grid-column:span 2"><div class="k">阶梯缩体省体积</div>'
            f'<div class="v">{sv_txt}</div></div>'
        )
    return '<h2>热流与结构力学指标</h2><div class="cards">' + "".join(cards) + "</div>"


def _render_fem_html(fem_report: dict[str, Any] | None) -> str:
    if not isinstance(fem_report, dict) or not fem_report:
        return ""
    th = fem_report.get("thermal_3d_fem") if isinstance(fem_report.get("thermal_3d_fem"), dict) else {}
    st = fem_report.get("structural_3d_fem") if isinstance(fem_report.get("structural_3d_fem"), dict) else {}
    if not th and not st:
        return ""
    cards: list[str] = []
    if th:
        t_pk = _opt_f(th.get("max_temp_c"))
        e_res = th.get("energy_balance_residual")
        t_cls = "ok" if th.get("hdt_pass", True) else "bad"
        cards.append(
            f'<div class="card {t_cls}"><div class="k">3D FEM 稳态峰值温度</div>'
            f'<div class="v">{(f"{t_pk:.1f}" if t_pk is not None else "—")}<small>°C</small></div></div>'
        )
        cards.append(
            f'<div class="card ok"><div class="k">PDE 能量守恒残差</div>'
            f'<div class="v" style="font-size:13px">{_escape(f"{float(e_res):.2e}" if e_res is not None else "—")}</div></div>'
        )
    if st:
        vm = _opt_f(st.get("max_von_mises_mpa"))
        df = _opt_f(st.get("max_deflection_mm"))
        sf = _opt_f(st.get("safety_factor"))
        cards.append(
            f'<div class="card ok"><div class="k">3D FEM 峰值 Von Mises</div>'
            f'<div class="v">{(f"{vm:.2f}" if vm is not None else "—")}<small>MPa</small></div></div>'
        )
        cards.append(
            f'<div class="card ok"><div class="k">3D FEM 30N 挠度 / SF</div>'
            f'<div class="v" style="font-size:13px">{(f"{df:.3f}" if df is not None else "—")}<small>mm</small> · {(f"{sf:.1f}×" if sf is not None else "—")}</div></div>'
        )
    vtu_note = ""
    vtu_th = th.get("vtu_path")
    if vtu_th:
        vtu_note = f'<div class="pareto-note">ParaView 标准 3D 场文件：<code>{_escape(Path(str(vtu_th)).name)}</code>（{int(th.get("element_count") or 0)} Hex8 单元）</div>'
    return '<h2>WP15 三维有限元（3D FEM）联合精算</h2><div class="cards">' + "".join(cards) + "</div>" + vtu_note


def _render_pareto_html(pareto_norm: dict[str, Any] | None) -> str:
    if not pareto_norm or not pareto_norm.get("rows"):
        return ""
    body_rows: list[str] = []
    for r in pareto_norm["rows"]:
        tr_cls = ' class="pareto-sel"' if r["selected"] else ""
        rec_tag = '<span class="p-rec">推荐</span>' if r["selected"] else ""
        vol_s = f'{r["volume_cm3"]:.1f}' if r["volume_cm3"] is not None else "—"
        tj_s = f'{r["max_junction_c"]:.1f}' if r["max_junction_c"] is not None else "—"
        sf_s = f'{r["safety_factor"]:.2f}' if r["safety_factor"] is not None else "—"
        p1_s = f'¥{r["price_1_cny"]:.1f}' if r["price_1_cny"] is not None else "—"
        p5k_s = f'¥{r["price_5000_cny"]:.2f}' if r["price_5000_cny"] is not None else "—"
        body_rows.append(
            f"<tr{tr_cls}>"
            f'<td><span class="p-name">{_escape(r["name"])}</span>{rec_tag}</td>'
            f'<td>{_escape(r["process"])}</td>'
            f"<td>{vol_s}</td>"
            f"<td>{tj_s}</td>"
            f"<td>{sf_s}</td>"
            f"<td>{_escape(p1_s)} / {_escape(p5k_s)}</td>"
            "</tr>"
        )
    note_parts: list[str] = []
    if pareto_norm.get("crossover_qty"):
        note_parts.append(f'<div class="pareto-note">量产开模盈亏拐点：约 {int(pareto_norm["crossover_qty"])} 件</div>')
    aa = pareto_norm.get("assumed_audit")
    if isinstance(aa, dict):
        m_a = int(aa.get("materials_assumed_count") or 0)
        p_a = int(aa.get("pricing_assumed_count") or 0)
        sens = pareto_norm.get("assumed_sensitivity") if isinstance(pareto_norm.get("assumed_sensitivity"), dict) else {}
        sens_txt = ""
        if sens:
            changed = bool(sens.get("ranking_changed"))
            sens_txt = f' · ±{int(sens.get("delta_pct") or 20)}% 敏感度({ _escape(sens.get("parameter") or "HDT") }): ' + (
                "前沿发生变化" if changed else "Pareto 前沿不变"
            )
        note_parts.append(
            '<div class="pareto-note">'
            '<span class="tag-assumed">ASSUMED</span> '
            f'外置可覆盖项：材料 {m_a} 项 / 费率 {p_a} 项（见 config/*_override.json）{sens_txt}'
            '</div>'
        )
    return (
        "<h2>机电热多方案 Pareto 矩阵</h2>"
        '<div class="pareto-wrap">'
        '<table class="pareto-tbl">'
        "<thead><tr>"
        "<th>方案</th><th>工艺</th><th>体积 cm³</th><th>最高结温 °C</th><th>安全系数</th><th>单件 / 5000件</th>"
        "</tr></thead>"
        "<tbody>" + "".join(body_rows) + "</tbody>"
        "</table>"
        + "".join(note_parts)
        + "</div>"
    )


# ---------------------------------------------------------------------------
# scene builders
# ---------------------------------------------------------------------------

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

    for coll in collisions:
        coll.pop("_bbox", None)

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

    # Include WP7 mating collisions in sidebar collision list if present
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

def generate_3d_collision_html(
    report_data: dict,
    out_html_path: Path | str,
    title: str | None = None,
    before_after_pair: tuple[dict, dict] | None = None,
    shell_stls: dict[str, str | Path] | None = None,
    thermal_report: dict | None = None,
    structural_report: dict | None = None,
    pareto_summary: dict | None = None,
    fem_report: dict | None = None,
) -> Path:
    """Render an interactive, fully offline 3D collision, STL mesh, thermal & Pareto report.

    100% backward compatible with audit_3d_project / import_shell_to_eprj3 /
    build_dual_enclosure / resolve_eco_conflict / run_autopilot report payloads.
    """
    report = report_data if isinstance(report_data, dict) else {}
    title = title or "PCB × 外壳 3D 碰撞体检报告"

    eff_shell_stls = shell_stls if shell_stls is not None else (
        report.get("shell_stls") if isinstance(report.get("shell_stls"), dict) else None
    )
    eff_thermal = thermal_report if thermal_report is not None else (
        report.get("thermal_report") if isinstance(report.get("thermal_report"), dict) else None
    )
    eff_structural = structural_report if structural_report is not None else (
        report.get("structural_report") if isinstance(report.get("structural_report"), dict) else None
    )
    eff_pareto = pareto_summary if pareto_summary is not None else (
        report.get("pareto_summary") if isinstance(report.get("pareto_summary"), dict) else None
    )
    eff_fem = fem_report if fem_report is not None else (
        report.get("fem_cosim") if isinstance(report.get("fem_cosim"), dict) else None
    )

    shell_meshes = _extract_shell_meshes(eff_shell_stls, max_triangles=900)
    thermal_norm = _normalize_thermal(eff_thermal)
    structural_norm = _normalize_structural(eff_structural)
    pareto_norm = _normalize_pareto(eff_pareto)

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
    payload: dict[str, Any] = {
        "title": title,
        "task": str(report.get("task", "")),
        "summary": summary,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "coverage_incomplete": cov_incomplete,
        "scenes": scenes,
        "compare": compare,
        "shell_meshes": shell_meshes if shell_meshes else None,
        "thermal": thermal_norm,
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

    thermal_structural_html = _render_thermal_structural_html(thermal_norm, structural_norm)
    fem_html = _render_fem_html(eff_fem)
    pareto_html = _render_pareto_html(pareto_norm)

    mesh_toggle_html = (
        '<button data-toggle="mesh" class="on">外壳实体：显示</button>'
        if shell_meshes
        else ""
    )
    thermal_toggle_html = (
        '<button data-toggle="thermal" class="on">温度热力场：显示</button>'
        if thermal_norm
        else ""
    )
    shell_wire_cls = "" if shell_meshes else ' class="on"'
    shell_wire_lbl = "外壳线框：隐藏" if shell_meshes else "外壳线框：显示"

    mesh_legend_html = (
        '<div><i style="background:#94a3b8"></i>底壳实体 (α=0.55)</div>'
        '<div><i style="background:#38bdf8"></i>顶壳透视 (α=0.28)</div>'
        if shell_meshes
        else ""
    )

    html = _HTML_TEMPLATE
    html = html.replace("__TITLE__", _escape(title))
    html = html.replace("__SUMMARY__", _escape(summary) if summary else "未提供摘要")
    html = html.replace("__DATE__", payload["generated_at"])
    html = html.replace("__COV_ALERT__", cov_alert_html)
    html = html.replace("__THERMAL_STRUCTURAL__", thermal_structural_html)
    html = html.replace("__FEM_COSIM__", fem_html)
    html = html.replace("__PARETO_MATRIX__", pareto_html)
    html = html.replace("__DFAM_QUOTE__", dfam_html)
    html = html.replace("__EVIDENCE__", evidence_html)
    html = html.replace("__MESH_TOGGLE__", mesh_toggle_html)
    html = html.replace("__THERMAL_TOGGLE__", thermal_toggle_html)
    html = html.replace("__SHELL_WIRE_CLS__", shell_wire_cls)
    html = html.replace("__SHELL_WIRE_LBL__", shell_wire_lbl)
    html = html.replace("__MESH_LEGEND__", mesh_legend_html)
    html = html.replace("__SCENE_JSON__", scene_json)

    out_html_path = Path(out_html_path)
    out_html_path.parent.mkdir(parents=True, exist_ok=True)
    out_html_path.write_text(html, encoding="utf-8")
    return out_html_path


def generate_3d_html_report(
    report_data: dict,
    out_html_path: Path | str,
    title: str | None = None,
    before_after_pair: tuple[dict, dict] | None = None,
    shell_stls: dict[str, str | Path] | None = None,
    thermal_report: dict | None = None,
    structural_report: dict | None = None,
    pareto_summary: dict | None = None,
    fem_report: dict | None = None,
) -> Path:
    """Backward-compatible entry point delegating to generate_3d_collision_html."""
    return generate_3d_collision_html(
        report_data=report_data,
        out_html_path=out_html_path,
        title=title,
        before_after_pair=before_after_pair,
        shell_stls=shell_stls,
        thermal_report=thermal_report,
        structural_report=structural_report,
        pareto_summary=pareto_summary,
        fem_report=fem_report,
    )


# ---------------------------------------------------------------------------
# embedded single-file dashboard (UI-Deslop compliant dark slate CAD viewport)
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
header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:8px 16px;border-bottom:1px solid #262f3f;background:#171c26}
.brand{display:flex;gap:8px;align-items:center;min-width:0}
h1{font-size:15px;margin:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#f3f4f6}
.sub{font-size:11.5px;color:#9ca3af;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hd-right{display:flex;align-items:center;gap:8px;flex:none}
.badge{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:12px;color:#d1d5db;background:#11151d;border:1px solid #2e384b;padding:4px 8px;border-radius:4px;white-space:nowrap}
.badge span{color:#9ca3af;margin:0 4px}
.scene-switch{display:flex;gap:4px;align-items:center;background:#11151d;border:1px solid #2e384b;border-radius:4px;padding:2px}
.scene-switch button{border:0;background:transparent;color:#9ca3af;font-size:12px;padding:4px 10px;border-radius:4px;cursor:pointer}
.scene-switch button:hover{color:#f3f4f6}
.scene-switch button.active{background:#1d4ed8;color:#fff}
main{flex:1;display:grid;grid-template-columns:minmax(0,1fr) 384px;min-height:0}
.stage{position:relative;min-width:0;background:#11151d}
.canvas-wrap{position:absolute;inset:0}
canvas{display:block;width:100%;height:100%;cursor:grab;touch-action:none}
canvas:active{cursor:grabbing}
.toolbar{position:absolute;left:12px;top:12px;display:flex;gap:4px;flex-wrap:wrap;max-width:calc(100% - 24px)}
.toolbar button{border:1px solid #2e384b;background:#171c26;color:#d1d5db;font-size:12px;padding:4px 8px;border-radius:4px;cursor:pointer}
.toolbar button:hover{border-color:#4b5563;color:#fff}
.toolbar button.active{border-color:#1d4ed8;background:#1d4ed8;color:#fff}
.hud-bl{position:absolute;left:12px;bottom:12px;display:flex;flex-direction:column;gap:8px;z-index:5;max-width:calc(100% - 328px)}
.therm-scale{background:#171c26;border:1px solid #262f3f;border-radius:4px;padding:6px 10px;width:224px;display:none}
.therm-scale.show{display:block}
.therm-scale-h{display:flex;justify-content:space-between;font-size:11px;color:#d1d5db;margin-bottom:4px}
.therm-bar{height:8px;border-radius:4px;background:linear-gradient(90deg,#2563eb 0%,#10b981 38.5%,#f59e0b 69.2%,#dc2626 100%);border:1px solid #2e384b}
.therm-ticks{display:flex;justify-content:space-between;font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:11px;color:#9ca3af;margin-top:4px}
.clip-panel{background:#171c26;border:1px solid #262f3f;border-radius:4px;padding:8px 10px;font-size:11.5px;color:#d1d5db;display:flex;flex-direction:column;gap:4px;width:224px}
.clip-hd{font-weight:600;color:#f3f4f6;display:flex;justify-content:space-between;align-items:center}
.clip-hd button{background:none;border:0;color:#9ca3af;cursor:pointer;font-size:11.5px;padding:0}
.clip-hd button:hover{color:#f3f4f6}
.clip-row{display:flex;align-items:center;gap:8px;font-family:Consolas,"Cascadia Mono",ui-monospace,monospace}
.clip-row input{flex:1;accent-color:#1d4ed8}
.clip-row span{width:36px;text-align:right;color:#d1d5db}
.toggles{display:flex;gap:4px;flex-wrap:wrap}
.toggles button{border:1px solid #2e384b;background:#171c26;color:#9ca3af;font-size:12px;padding:4px 8px;border-radius:4px;cursor:pointer}
.toggles button.on{color:#f3f4f6;border-color:#1d4ed8;background:#172554}
.legend{position:absolute;right:12px;top:12px;background:#171c26;border:1px solid #262f3f;border-radius:6px;padding:8px 10px;font-size:11.5px;color:#d1d5db;line-height:1.8}
.legend i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:1px}
.info{position:absolute;right:12px;bottom:12px;width:300px;max-width:calc(100% - 24px);background:#171c26;border:1px solid #262f3f;border-radius:6px;padding:8px 12px;font-size:12px;color:#d1d5db;min-height:48px}
.info .hint{color:#9ca3af;line-height:1.55}
.info-h{display:flex;align-items:center;gap:8px;margin-bottom:4px}
.info-h b{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:13.5px;color:#f3f4f6}
.kv{display:flex;justify-content:space-between;gap:8px;padding:2px 0;color:#9ca3af;line-height:1.5}
.kv b{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;color:#e5e7eb;font-weight:500}
.kv b.danger{color:#f87171}
.kv b.warn{color:#fbbf24}
.fix{margin-top:6px;padding:6px 8px;border-radius:4px;background:#292113;border:1px solid #59441d;color:#fcd34d;font-size:11.5px;line-height:1.5}
.side{border-left:1px solid #262f3f;background:#171c26;overflow:auto;padding:12px 12px 20px}
.side h2{font-size:12.5px;color:#d1d5db;margin:16px 0 8px;font-weight:600;padding-bottom:4px;border-bottom:1px solid #262f3f}
.side h2:first-child{margin-top:0}
.cov-alert{background:#2d1619;border:1px solid #7f1d1d;color:#fecaca;border-radius:4px;padding:8px 10px;font-size:12px;line-height:1.55;margin-bottom:12px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.card{background:#11151d;border:1px solid #262f3f;border-radius:4px;padding:8px}
.card .k{font-size:11.5px;color:#9ca3af;margin-bottom:4px}
.card .v{font-size:15px;font-weight:600;font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;color:#f3f4f6;line-height:1.25}
.card .v small{font-size:11px;color:#9ca3af;font-weight:400;margin-left:2px}
.card.ok .v{color:#e5e7eb}.card.bad .v{color:#f87171}.card.warn .v{color:#fbbf24}
.pareto-wrap{background:#11151d;border:1px solid #262f3f;border-radius:4px;overflow-x:auto}
.pareto-tbl{width:100%;border-collapse:collapse;font-size:11.5px;line-height:24px}
.pareto-tbl th{text-align:left;padding:4px 6px;color:#9ca3af;font-weight:600;border-bottom:1px solid #262f3f;background:#171c26;white-space:nowrap}
.pareto-tbl td{padding:4px 6px;color:#d1d5db;border-bottom:1px solid #1e2533;font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;white-space:nowrap}
.pareto-tbl td:first-child{font-family:"Microsoft YaHei UI","Segoe UI",system-ui,sans-serif}
.pareto-tbl tr:last-child td{border-bottom:0}
.pareto-tbl tr.pareto-sel{background:#172554}
.pareto-tbl tr.pareto-sel td{color:#f3f4f6;font-weight:600}
.pareto-tbl tr.pareto-sel td:first-child{box-shadow:inset 3px 0 0 #1d4ed8}
.p-rec{display:inline-block;margin-left:4px;padding:0 4px;font-size:10.5px;line-height:16px;border-radius:4px;background:#1d4ed8;color:#fff;font-weight:600;vertical-align:1px}
.tag-assumed{display:inline-block;padding:0 5px;font-size:10.5px;line-height:16px;border-radius:4px;background:#292113;border:1px solid #b45309;color:#fbbf24;font-weight:600;font-family:Consolas,"Cascadia Mono",ui-monospace,monospace}
.pareto-note{padding:4px 8px;border-top:1px solid #262f3f;font-size:11.5px;color:#9ca3af}
.coll{background:#11151d;border:1px solid #262f3f;border-left:3px solid #dc2626;border-radius:4px;padding:8px 10px;margin-bottom:8px;cursor:pointer}
.coll:hover,.coll.hot{border-color:#dc2626;background:#211419}
.coll-h{display:flex;justify-content:space-between;align-items:center;font-size:12px}
.coll-h b{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;color:#fecaca;font-size:13px}
.coll-h span{font-size:11px;color:#fca5a5;background:#2d1619;border-radius:4px;padding:1px 6px}
.coll-m{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:11.5px;color:#d1d5db;margin-top:4px}
.coll-r{font-size:11.5px;color:#9ca3af;margin-top:4px}
.empty{background:#11151d;border:1px solid #262f3f;color:#9ca3af;border-radius:4px;padding:10px;font-size:12px;text-align:center}
.ev{padding:6px 0 8px;border-bottom:1px solid #262f3f}
.ev:last-of-type{border-bottom:none}
.ev-t{margin-bottom:4px;font-size:12px;font-weight:600;color:#d1d5db}
.ev ul{margin:0;padding-left:16px;color:#9ca3af;font-size:12px;line-height:1.6}
.ev li{margin:2px 0}
.pill{font-size:11.5px;font-weight:600;color:#d1d5db}
.pill.green{color:#d1d5db}
.pill.amber{color:#fbbf24}
.tag{font-size:11px;padding:1px 6px;border-radius:4px;border:1px solid}
.tag.red{color:#fca5a5;background:#2d1619;border-color:#7f1d1d}
.tag.rose{color:#fda4af;background:#2d1619;border-color:#7f1d1d}
.tag.blue{color:#d1d5db;background:#1f2937;border-color:#374151}
.foot{font-size:11.5px;color:#9ca3af;line-height:1.55;margin-top:16px;padding-top:8px;border-top:1px solid #262f3f}
@media (max-width:820px){main{grid-template-columns:1fr;grid-template-rows:1fr 44vh}.side{border-left:0;border-top:1px solid #262f3f}.hud-bl{max-width:calc(100% - 24px)}}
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
        __MESH_LEGEND__
        <div><i style="background:#38bdf8"></i>正常器件</div>
        <div><i style="background:#dc2626"></i>撞基板 / 撞壳</div>
        <div><i style="background:#f59e0b"></i>限高区</div>
        <div><i style="background:#06b6d4"></i>插拔/线束包络</div>
        <div><i style="background:#94a3b8"></i>外壳线框</div>
      </div>
      <div class="hud-bl">
        <div class="therm-scale" id="thermalScale">
          <div class="therm-scale-h"><span>器件稳态热力场</span><span id="thermalAmbLbl">Ta 25°C</span></div>
          <div class="therm-bar"></div>
          <div class="therm-ticks"><span>25°C</span><span>50°C</span><span>70°C</span><span>90°C+</span></div>
        </div>
        <div class="clip-panel" id="clipPanel">
          <div class="clip-hd"><span>三轴剖面透视</span><button id="clipReset" type="button">重置</button></div>
          <label class="clip-row">X <input id="clipX" type="range" min="10" max="100" value="100"><span id="clipXv">100%</span></label>
          <label class="clip-row">Y <input id="clipY" type="range" min="10" max="100" value="100"><span id="clipYv">100%</span></label>
          <label class="clip-row">Z <input id="clipZ" type="range" min="10" max="100" value="100"><span id="clipZv">100%</span></label>
        </div>
        <div class="toggles">
          __MESH_TOGGLE__
          __THERMAL_TOGGLE__
          <button data-toggle="shell"__SHELL_WIRE_CLS__>__SHELL_WIRE_LBL__</button>
          <button data-toggle="regions" class="on">限高区：显示</button>
          <button data-toggle="mating" class="on">插拔包络：显示</button>
        </div>
      </div>
      <div class="info" id="info"><div class="hint">拖动旋转 · 滚轮缩放 · 点击器件查看尺寸与温升并复制坐标</div></div>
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
      __THERMAL_STRUCTURAL__
      __FEM_COSIM__
      __PARETO_MATRIX__
      <h2>碰撞明细</h2>
      <div id="collisionList"></div>
      __DFAM_QUOTE__
      <h2>证据分级</h2>
      __EVIDENCE__
      <div class="foot">几何尺寸、网格法向、热阻网络与结构挠度均来自工程计算结果，点击器件可查看毫米级包围盒。</div>
    </aside>
  </main>
</div>
<script>
window.__SCENE_DATA__ = __SCENE_JSON__;
(function(){
'use strict';
var DATA = window.__SCENE_DATA__;
var HAS_MESH = !!(DATA.shell_meshes && Object.keys(DATA.shell_meshes).length);
var HAS_THERMAL = !!DATA.thermal;
var canvas = document.getElementById('scene');
var wrap = canvas.parentElement;
var ctx = canvas.getContext('2d');
var W = 0, H = 0, scale = 1, cam = 1, bnd = null;
var state = {
  key: DATA.scenes.before ? 'before' : (DATA.scenes.after ? 'after' : 'single'),
  yaw: -0.85,
  pitch: 0.95,
  zoom: 1,
  showMesh: HAS_MESH,
  showThermal: HAS_THERMAL,
  showShell: !HAS_MESH,
  showRegions: true,
  showMating: true,
  hover: null,
  selected: null,
  t: 0,
  clipX: 1.0,
  clipY: 1.0,
  clipZ: 1.0,
  copyMsg: ''
};
var VIEWS = { iso: [-0.85, 0.95], top: [0, 0.001], front: [0, 1.54], side: [1.5708, 1.54] };

function esc(str){
  return String(str == null ? '' : str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function scene(){ return DATA.scenes[state.key]; }
function setText(id, value){ var el = document.getElementById(id); if (el) el.textContent = value; }

function syncThermalScale(){
  var el = document.getElementById('thermalScale');
  if (!el) return;
  if (HAS_THERMAL && state.showThermal){
    el.classList.add('show');
    var amb = document.getElementById('thermalAmbLbl');
    if (amb && DATA.thermal.t_air_internal_c != null){
      amb.textContent = '壳内 ' + Number(DATA.thermal.t_air_internal_c).toFixed(1) + '°C';
    }
  } else {
    el.classList.remove('show');
  }
}

function thermalRgb(tempC){
  var t = Number(tempC);
  if (!isFinite(t) || t <= 25) return [37, 99, 235];
  var u;
  if (t <= 50){
    u = (t - 25) / 25;
    return [Math.round(37 + (16 - 37) * u), Math.round(99 + (185 - 99) * u), Math.round(235 + (129 - 235) * u)];
  }
  if (t <= 70){
    u = (t - 50) / 20;
    return [Math.round(16 + (245 - 16) * u), Math.round(185 + (158 - 185) * u), Math.round(129 + (11 - 129) * u)];
  }
  if (t < 90){
    u = (t - 70) / 20;
    return [Math.round(245 + (220 - 245) * u), Math.round(158 + (38 - 158) * u), Math.round(11 + (38 - 11) * u)];
  }
  return [220, 38, 38];
}

function thermalRgba(tempC, alpha){
  var c = thermalRgb(tempC);
  return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + alpha + ')';
}

function getCompTemp(des){
  if (!HAS_THERMAL) return null;
  var map = DATA.thermal.component_temps_c || {};
  if (Object.prototype.hasOwnProperty.call(map, des)) return Number(map[des]);
  if (DATA.thermal.t_air_internal_c != null) return Number(DATA.thermal.t_air_internal_c);
  return 25.0;
}

function getCompPower(des){
  if (!HAS_THERMAL) return null;
  var map = DATA.thermal.component_powers_w || {};
  return Object.prototype.hasOwnProperty.call(map, des) ? Number(map[des]) : null;
}

function bounds(s){
  var mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  function add(p){ for (var i = 0; i < 3; i++){ if (p[i] < mn[i]) mn[i] = p[i]; if (p[i] > mx[i]) mx[i] = p[i]; } }
  var th = s.pcb_thickness_mm || 1.6;
  (s.board_outline_mm || []).forEach(function(p){ add([p[0], p[1], 0]); add([p[0], p[1], th]); });
  (s.components || []).forEach(function(c){ add([c.min_x, c.min_y, c.min_z]); add([c.max_x, c.max_y, c.max_z]); });
  (s.height_regions || []).forEach(function(r){ add([r.x_mm, r.y_mm, 0]); add([r.x_mm + r.w_mm, r.y_mm + r.h_mm, r.ceiling_z_mm]); });
  if (s.shell_bbox_mm){ add(s.shell_bbox_mm.min); add(s.shell_bbox_mm.max); }
  if (HAS_MESH){
    Object.keys(DATA.shell_meshes).forEach(function(k){
      var mb = DATA.shell_meshes[k] && DATA.shell_meshes[k].bbox;
      if (mb && mb.min && mb.max){ add(mb.min); add(mb.max); }
    });
  }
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

function rotN(nx, ny, nz){
  var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
  var x1 = nx * cy - ny * sy, y1 = nx * sy + ny * cy;
  var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  return { x: x1, y: y1 * cp - nz * sp, z: y1 * sp + nz * cp };
}

function proj(p){
  var q = rot(p), k = scale * state.zoom;
  var persp = cam / Math.max(cam * 0.35, cam - q.z);
  return { x: W / 2 + q.x * k * persp, y: H / 2 - q.y * k * persp, z: q.z };
}

function clipPolyMax(poly, axis, limit){
  if (!poly || !poly.length) return [];
  var out = [], n = poly.length;
  for (var i = 0; i < n; i++){
    var a = poly[i], b = poly[(i + 1) % n];
    var ina = a[axis] <= limit, inb = b[axis] <= limit;
    if (ina && inb){
      out.push(b);
    } else if (ina && !inb){
      var t1 = (limit - a[axis]) / (b[axis] - a[axis]);
      out.push([a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1, a[2] + (b[2] - a[2]) * t1]);
    } else if (!ina && inb){
      var t2 = (limit - a[axis]) / (b[axis] - a[axis]);
      out.push([a[0] + (b[0] - a[0]) * t2, a[1] + (b[1] - a[1]) * t2, a[2] + (b[2] - a[2]) * t2]);
      out.push(b);
    }
  }
  return out;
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

function addShellMeshes(F, limX, limY, limZ){
  if (!HAS_MESH || !state.showMesh) return;
  var LX = -0.36, LY = 0.58, LZ = 0.73;
  Object.keys(DATA.shell_meshes).forEach(function(key){
    var m = DATA.shell_meshes[key];
    if (!m || !m.verts || !m.normals) return;
    var isTop = m.role === 'top';
    var baseR = isTop ? 64 : 148;
    var baseG = isTop ? 172 : 163;
    var baseB = isTop ? 228 : 184;
    var alpha = isTop ? 0.28 : 0.55;
    var strokeCol = isTop ? 'rgba(125,211,252,0.18)' : 'rgba(148,163,184,0.22)';
    var vs = m.verts, ns = m.normals, triCount = (vs.length / 9) | 0;
    for (var t = 0; t < triCount; t++){
      var vi = t * 9, ni = t * 3;
      var x0 = vs[vi], y0 = vs[vi + 1], z0 = vs[vi + 2];
      var x1 = vs[vi + 3], y1 = vs[vi + 4], z1 = vs[vi + 5];
      var x2 = vs[vi + 6], y2 = vs[vi + 7], z2 = vs[vi + 8];
      if (x0 > limX && x1 > limX && x2 > limX) continue;
      if (y0 > limY && y1 > limY && y2 > limY) continue;
      if (z0 > limZ && z1 > limZ && z2 > limZ) continue;
      var pts;
      if (x0 <= limX && x1 <= limX && x2 <= limX &&
          y0 <= limY && y1 <= limY && y2 <= limY &&
          z0 <= limZ && z1 <= limZ && z2 <= limZ){
        pts = [[x0, y0, z0], [x1, y1, z1], [x2, y2, z2]];
      } else {
        pts = clipPolyMax([[x0, y0, z0], [x1, y1, z1], [x2, y2, z2]], 0, limX);
        if (pts.length >= 3) pts = clipPolyMax(pts, 1, limY);
        if (pts.length >= 3) pts = clipPolyMax(pts, 2, limZ);
        if (pts.length < 3) continue;
      }
      var vn = rotN(ns[ni], ns[ni + 1], ns[ni + 2]);
      var dot = vn.x * LX + vn.y * LY + vn.z * LZ;
      var shade = vn.z >= 0 ? (0.44 + 0.56 * Math.max(0, dot)) : (0.30 + 0.38 * Math.max(0, -dot));
      var r = Math.min(255, Math.round(baseR * shade));
      var g = Math.min(255, Math.round(baseG * shade));
      var b = Math.min(255, Math.round(baseB * shade));
      addFace(F, pts, {
        fill: 'rgba(' + r + ',' + g + ',' + b + ',' + alpha + ')',
        stroke: strokeCol,
        lw: 0.55
      });
    }
  });
}

function drawHotspots(s, limX, limY, limZ){
  if (!HAS_THERMAL || !state.showThermal) return;
  var hs = DATA.thermal.hotspots || [];
  if (!hs.length) return;
  var compMap = {};
  (s.components || []).forEach(function(c){ compMap[c.designator] = c; });
  ctx.save();
  ctx.font = '600 11.5px Consolas, "Cascadia Mono", ui-monospace, monospace';
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  hs.forEach(function(h, idx){
    var c = compMap[h.designator];
    if (!c) return;
    var cx = (c.min_x + c.max_x) / 2, cy = (c.min_y + c.max_y) / 2, cz = c.max_z;
    if (c.min_x > limX || c.min_y > limY || c.min_z > limZ) return;
    var anchor = proj([Math.min(cx, limX), Math.min(cy, limY), Math.min(cz, limZ) + 1.2]);
    var label = h.designator + ' ' + Number(h.temp_c).toFixed(1) + '°C';
    var tw = ctx.measureText(label).width;
    var bx = anchor.x - tw / 2 - 6, by = anchor.y - 16 - (idx === 0 ? 2 : 0), bw = tw + 12, bh = 20;
    ctx.fillStyle = 'rgba(17,21,29,0.92)';
    ctx.strokeStyle = thermalRgba(h.temp_c, 1);
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.rect(bx, by, bw, bh);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#f3f4f6';
    ctx.fillText(label, bx + 6, by + bh / 2 + 0.5);
  });
  ctx.restore();
}

function draw(){
  state.t += 0.016;
  if (!bnd) fit();
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#11151d';
  ctx.fillRect(0, 0, W, H);

  var s = scene(), F = [], th = s.pcb_thickness_mm || 1.6;
  var limX = bnd.mn[0] + (bnd.mx[0] - bnd.mn[0]) * state.clipX + 0.05;
  var limY = bnd.mn[1] + (bnd.mx[1] - bnd.mn[1]) * state.clipY + 0.05;
  var limZ = bnd.mn[2] + (bnd.mx[2] - bnd.mn[2]) * state.clipZ + 0.05;

  var outline = s.board_outline_mm || [];
  if (outline.length >= 3){
    var topPoly = clipPolyMax(clipPolyMax(outline.map(function(p){ return [p[0], p[1], th]; }), 0, limX), 1, limY);
    var botPoly = clipPolyMax(clipPolyMax(outline.map(function(p){ return [p[0], p[1], 0]; }), 0, limX), 1, limY);
    if (th <= limZ && topPoly.length >= 3){
      addFace(F, topPoly, { fill: 'rgba(21,128,61,0.52)', stroke: '#22c55e', lw: 1.4 });
    }
    if (0 <= limZ && botPoly.length >= 3){
      addFace(F, botPoly, { fill: 'rgba(20,83,45,0.74)', stroke: '#16a34a', lw: 1.1 });
    }
    for (var i = 0; i < outline.length; i++){
      var a = outline[i], b = outline[(i + 1) % outline.length];
      var wall = clipPolyMax(clipPolyMax(clipPolyMax([[a[0],a[1],0],[b[0],b[1],0],[b[0],b[1],th],[a[0],a[1],th]], 0, limX), 1, limY), 2, limZ);
      if (wall.length >= 3){
        addFace(F, wall, { fill: 'rgba(22,101,52,0.78)', stroke: '#15803d', lw: 1 });
      }
    }
  }

  if (state.showRegions){
    (s.height_regions || []).forEach(function(r){
      var mn = [r.x_mm, r.y_mm, 0], mx = [r.x_mm + r.w_mm, r.y_mm + r.h_mm, r.ceiling_z_mm];
      boxFaces(mn, mx).forEach(function(pts, k){
        addFace(F, pts, { fill: k === 1 ? 'rgba(245,158,11,0.14)' : 'rgba(245,158,11,0.05)', stroke: '#f59e0b', lw: 1, dash: [4,4] });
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

  var useThermal = HAS_THERMAL && state.showThermal;
  (s.components || []).forEach(function(c){
    if (c.min_x > limX || c.min_y > limY || c.min_z > limZ) return;
    var cx1 = Math.min(c.max_x, limX), cy1 = Math.min(c.max_y, limY), cz1 = Math.min(c.max_z, limZ);
    var fill, stroke, lw, dash = null, st = c.status;
    var hi = c.designator === state.hover || c.designator === state.selected;
    if (useThermal){
      var tc = getCompTemp(c.designator);
      fill = thermalRgba(tc, hi ? 0.92 : 0.78);
      stroke = (st === 'collision_substrate' || st === 'collision_shell') ? '#fecaca' : thermalRgba(tc, 1.0);
      lw = (st === 'collision_substrate' || st === 'collision_shell') ? 2.6 : (hi ? 2.2 : 1.2);
      if (st === 'collision_substrate' || st === 'collision_shell') dash = [4, 2];
    } else if (st === 'collision_substrate'){
      fill = 'rgba(220,38,38,0.48)'; stroke = '#dc2626'; lw = 2.6;
    } else if (st === 'collision_shell'){
      fill = 'rgba(220,38,38,0.44)'; stroke = '#ef4444'; lw = 2.6;
    } else {
      fill = hi ? 'rgba(29,78,216,0.78)' : 'rgba(56,189,248,0.48)';
      stroke = hi ? '#93c5fd' : '#38bdf8'; lw = hi ? 2.2 : 1.2;
    }
    var sel = c.designator === state.selected;
    boxFaces([c.min_x, c.min_y, c.min_z], [cx1, cy1, cz1]).forEach(function(pts){
      addFace(F, pts, { fill: fill, stroke: sel ? '#f8fafc' : stroke, lw: sel ? 3.0 : lw, dash: dash });
    });
  });

  addShellMeshes(F, limX, limY, limZ);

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

  var hsSet = {};
  if (useThermal && DATA.thermal.hotspots){
    DATA.thermal.hotspots.forEach(function(h){ hsSet[h.designator] = true; });
  }

  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  (s.components || []).forEach(function(c){
    if (c.min_x > limX || c.min_y > limY || c.min_z > limZ) return;
    if (useThermal && hsSet[c.designator]) return;
    var p = proj([(c.min_x + c.max_x) / 2, (c.min_y + c.max_y) / 2, Math.min(c.max_z, limZ) + 0.6]);
    var sel = c.designator === state.selected || c.designator === state.hover;
    ctx.font = (sel ? '700 ' : '600 ') + (sel ? 13 : 11) + 'px Consolas, "Cascadia Mono", ui-monospace, monospace';
    ctx.lineWidth = 3.5; ctx.strokeStyle = 'rgba(17,21,29,0.92)';
    ctx.strokeText(c.designator, p.x, p.y);
    ctx.fillStyle = c.status === 'ok' ? (sel ? '#f3f4f6' : '#bae6fd') : '#fecaca';
    ctx.fillText(c.designator, p.x, p.y);
  });

  drawHotspots(s, limX, limY, limZ);

  if (s.height_regions && s.height_regions.length && state.showRegions){
    s.height_regions.forEach(function(r){
      var p = proj([r.x_mm + r.w_mm / 2, r.y_mm + r.h_mm / 2, r.ceiling_z_mm + 0.4]);
      ctx.font = '600 10.5px Consolas, "Cascadia Mono", ui-monospace, monospace';
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(17,21,29,0.92)';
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
  if (!c){ el.innerHTML = '<div class="hint">拖动旋转 · 滚轮缩放 · 点击器件查看尺寸与温升并复制坐标</div>'; return; }
  var col = (scene().collisions || []).filter(function(x){ return x.designator === designator; })[0];
  var cls = c.status === 'collision_substrate' ? 'red' : (c.status === 'collision_shell' ? 'rose' : 'blue');
  var tc = getCompTemp(c.designator);
  var pw = getCompPower(c.designator);
  var tCls = tc != null ? (tc >= 85 ? ' class="danger"' : (tc >= 70 ? ' class="warn"' : '')) : '';
  el.innerHTML =
    '<div class="info-h"><b>' + esc(c.designator) + '</b><span class="tag ' + cls + '">' + esc(statusText(c.status)) + '</span></div>' +
    '<div class="kv"><span>X 范围</span><b>' + c.min_x.toFixed(3) + ' → ' + c.max_x.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>Y 范围</span><b>' + c.min_y.toFixed(3) + ' → ' + c.max_y.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>Z 范围</span><b>' + c.min_z.toFixed(3) + ' → ' + c.max_z.toFixed(3) + ' mm</b></div>' +
    '<div class="kv"><span>尺寸</span><b>' + (c.max_x - c.min_x).toFixed(2) + ' × ' + (c.max_y - c.min_y).toFixed(2) + ' × ' + (c.max_z - c.min_z).toFixed(2) + ' mm</b></div>' +
    (tc != null ? '<div class="kv"><span>稳态温度</span><b' + tCls + '>' + tc.toFixed(1) + ' °C</b></div>' : '') +
    (pw != null ? '<div class="kv"><span>器件功耗</span><b>' + pw.toFixed(2) + ' W</b></div>' : '') +
    (col ? '<div class="kv"><span>干涉体积</span><b class="danger">' + col.volume_mm3.toFixed(3) + ' mm³</b></div>' : '') +
    (col ? '<div class="kv"><span>Z 侵入</span><b class="danger">' + col.z_intrusion_mm.toFixed(2) + ' mm</b></div>' : '') +
    (col ? '<div class="fix">建议处理：' + esc(col.recommended_text) + '</div>' : '') +
    (state.copyMsg ? '<div class="kv" style="margin-top:4px;"><span>剪贴板</span><b>' + esc(state.copyMsg) + '</b></div>' : '');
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
      return '<div class="coll" data-desig="' + esc(c.designator) + '">' +
        '<div class="coll-h"><b>' + esc(c.designator) + '</b><span>' + esc(c.label) + '</span></div>' +
        '<div class="coll-m">' + c.volume_mm3.toFixed(3) + ' mm³ · Z 侵入 ' + c.z_intrusion_mm.toFixed(2) + ' mm</div>' +
        '<div class="coll-r">' + esc(c.recommended_text) + '</div></div>';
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
    if (which === 'mesh'){
      state.showMesh = !state.showMesh;
      btn.textContent = '外壳实体：' + (state.showMesh ? '显示' : '隐藏');
      btn.classList.toggle('on', state.showMesh);
    } else if (which === 'thermal'){
      state.showThermal = !state.showThermal;
      btn.textContent = '温度热力场：' + (state.showThermal ? '显示' : '隐藏');
      btn.classList.toggle('on', state.showThermal);
      syncThermalScale();
    } else if (which === 'shell'){
      state.showShell = !state.showShell;
      btn.textContent = '外壳线框：' + (state.showShell ? '显示' : '隐藏');
      btn.classList.toggle('on', state.showShell);
    } else if (which === 'mating'){
      state.showMating = !state.showMating;
      btn.textContent = '插拔包络：' + (state.showMating ? '显示' : '隐藏');
      btn.classList.toggle('on', state.showMating);
    } else {
      state.showRegions = !state.showRegions;
      btn.textContent = '限高区：' + (state.showRegions ? '显示' : '隐藏');
      btn.classList.toggle('on', state.showRegions);
    }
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

fit(); renderSwitch(); renderSide(); renderMetrics(); updateBadge(); syncThermalScale();
(function loop(){ state.t += 0.016; draw(); requestAnimationFrame(loop); })();
})();
</script>
</body>
</html>
"""
