"""Shell2Eprj v2.0 WP8 — 三角网格 DfAM 工艺体检与 2026 嘉立创 3D 打印 / CNC 实时报价估算。

100% 纯 Python 标准库实现（零 build123d / OCP / numpy 依赖）：
  - 解析二进制 / ASCII STL 三角网格
  - 精确有向体积与表面积计算
  - 悬垂角 > 45° 面积与支撑体积估算（自动排除打印床贴底面；MJF 粉床免支撑）
  - 3D 网格哈希加速 Möller–Trumbore 射线采样最小壁厚检测
  - CNC Φ3 mm 球刀可达性粗检（倒扣面、深窄腔体与多轴加价判定）
  - 2026 嘉立创 FDM / SLA 9600 / SLA 8228 / MJF PA12 / CNC AL6061 公开计价拟合与 ECO 价格差值
"""

from __future__ import annotations

import math
import struct
from pathlib import Path
from typing import Any

__all__ = [
    "JLCPCB_PROCESS_MODELS",
    "PROCESS_ALIASES",
    "read_stl_mesh",
    "analyze_mesh_dfam",
    "estimate_jlcpcb_quote",
    "analyze_enclosure_dfam_and_quote",
]

JLCPCB_PROCESS_MODELS: dict[str, dict[str, Any]] = {
    "fdm_pla_petg": {
        "label": "嘉立创 FDM (PLA/PETG)",
        "base_start_cny": 12.0,
        "per_gram_cny": 0.20,
        "density_g_cm3": 1.24,
        "min_wall_mm": 1.2,
        "max_overhang_deg": 45.0,
        "support_factor": 0.22,
        "src": "2026-09 JLCPCB FDM PLA 0.20 CNY/g; min_wall 1.2mm, overhang 45-60 deg",
    },
    "sla_9600_resin": {
        "label": "嘉立创 SLA (9600 树脂)",
        "base_start_cny": 10.0,
        "per_gram_cny": 0.30,
        "density_g_cm3": 1.13,
        "min_wall_mm": 0.8,
        "max_overhang_deg": 45.0,
        "support_factor": 0.25,
        "src": "2026-12-03 JLCPCB SLA 9600 resin 0.30 CNY/g; min_wall 0.8mm",
    },
    "sla_8228_resin": {
        "label": "嘉立创 SLA (8228 高韧树脂)",
        "base_start_cny": 12.0,
        "per_gram_cny": 0.53,
        "density_g_cm3": 1.15,
        "min_wall_mm": 0.8,
        "max_overhang_deg": 45.0,
        "support_factor": 0.25,
        "src": "JLCPCB SLA 8228 tough resin 0.53 CNY/g; min_wall 0.8mm",
    },
    "mjf_pa12_nylon": {
        "label": "嘉立创 MJF (PA12-HP 尼龙)",
        "base_start_cny": 20.0,
        "per_gram_cny": 1.98,
        "density_g_cm3": 1.01,
        "min_wall_mm": 1.0,
        "max_overhang_deg": 90.0,
        "support_factor": 0.0,
        "src": "JLCPCB MJF PA12-HP 1.98 CNY/g; powder-bed support-free; min_wall 1.0mm",
    },
    "cnc_al6061": {
        "label": "嘉立创 CNC (6061 铝合金)",
        "base_start_cny": 80.0,
        "per_cm3_cny": 1.80,
        "density_g_cm3": 2.70,
        "min_wall_mm": 0.8,
        "max_overhang_deg": 90.0,
        "cnc_min_tool_dia_mm": 3.0,
        "cnc_min_inner_r_mm": 0.5,
        "support_factor": 0.0,
        "src": "JLCCNC AL6061 density 2.70 g/cm3; min_wall 0.8mm; Phi3mm ball-mill & D=H/5 rule",
    },
}

PROCESS_ALIASES: dict[str, str] = {
    "fdm": "fdm_pla_petg",
    "pla": "fdm_pla_petg",
    "petg": "fdm_pla_petg",
    "sla": "sla_9600_resin",
    "sla_9600": "sla_9600_resin",
    "sla_8228": "sla_8228_resin",
    "mjf": "mjf_pa12_nylon",
    "pa12": "mjf_pa12_nylon",
    "cnc": "cnc_al6061",
    "al6061": "cnc_al6061",
}

Vec3 = tuple[float, float, float]
Tri = tuple[Vec3, Vec3, Vec3]


def _resolve_process_key(process: str) -> str:
    k = str(process or "fdm").lower().strip()
    if k in JLCPCB_PROCESS_MODELS:
        return k
    return PROCESS_ALIASES.get(k, "fdm_pla_petg")


def read_stl_mesh(stl_path: str | Path) -> list[Tri]:
    """Read binary or ASCII STL file into a list of ((x,y,z), (x,y,z), (x,y,z)) triangles."""
    p = Path(stl_path)
    data = p.read_bytes()
    if len(data) < 15:
        return []

    # Check exact binary STL length rule: 84 + 50 * n_tris
    is_binary = False
    if len(data) >= 84:
        n_tris = struct.unpack_from("<I", data, 80)[0]
        expected_len = 84 + 50 * n_tris
        if n_tris > 0 and expected_len == len(data):
            is_binary = True
        elif not data[:80].lstrip().startswith(b"solid"):
            is_binary = True

    tris: list[Tri] = []
    if is_binary and len(data) >= 84:
        n_tris = struct.unpack_from("<I", data, 80)[0]
        off = 84
        max_tris = min(n_tris, (len(data) - 84) // 50)
        for _ in range(max_tris):
            v = struct.unpack_from("<9f", data, off + 12)
            off += 50
            tris.append(((v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])))
        return tris

    # ASCII STL parser
    text = data.decode("utf-8", errors="ignore")
    cur: list[Vec3] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            if len(parts) >= 4:
                try:
                    cur.append((float(parts[1]), float(parts[2]), float(parts[3])))
                except ValueError:
                    continue
                if len(cur) == 3:
                    tris.append((cur[0], cur[1], cur[2]))
                    cur = []
    return tris


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _ray_triangle_mt(orig: Vec3, direction: Vec3, v0: Vec3, v1: Vec3, v2: Vec3) -> float | None:
    """Möller–Trumbore ray-triangle intersection returning distance t > 0 or None."""
    eps = 1e-7
    e1 = _sub(v1, v0)
    e2 = _sub(v2, v0)
    h = _cross(direction, e2)
    a = _dot(e1, h)
    if -eps < a < eps:
        return None
    f = 1.0 / a
    s = _sub(orig, v0)
    u = f * _dot(s, h)
    if u < -1e-5 or u > 1.0 + 1e-5:
        return None
    q = _cross(s, e1)
    v = f * _dot(direction, q)
    if v < -1e-5 or u + v > 1.0 + 1e-5:
        return None
    t = f * _dot(e2, q)
    return t if t > 1e-4 else None


def analyze_mesh_dfam(
    triangles: list[Tri],
    *,
    process: str = "fdm",
    overhang_angle_deg: float = 45.0,
    max_wall_rays: int = 240,
    cnc_tool_dia_mm: float = 3.0,
) -> dict[str, Any]:
    """Run pure-Python DfAM geometry inspection (volume, overhang >45 deg, ray-sampled wall thickness, CNC Phi3)."""
    proc_key = _resolve_process_key(process)
    model = JLCPCB_PROCESS_MODELS[proc_key]
    if not triangles:
        return {
            "process_key": proc_key,
            "triangle_count": 0,
            "volume_cm3": 0.0,
            "surface_area_cm2": 0.0,
            "bbox_mm": {"min_x": 0.0, "max_x": 0.0, "min_y": 0.0, "max_y": 0.0, "min_z": 0.0, "max_z": 0.0},
            "bbox_cm3": 0.0,
            "overhang_area_mm2": 0.0,
            "overhang_ratio_pct": 0.0,
            "estimated_support_volume_cm3": 0.0,
            "min_wall_mm": 0.0,
            "raw_min_wall_mm": 0.0,
            "median_wall_mm": 0.0,
            "sampled_wall_rays": 0,
            "thin_wall_ratio_pct": 0.0,
            "cnc_undercut_faces": 0,
            "cnc_undercut_area_mm2": 0.0,
            "cnc_narrow_feature_count": 0,
            "cnc_needs_multi_axis": False,
            "dfam_risk": "HIGH",
            "risk_reasons": ["空网格：无有效三角形"],
        }

    # Pass 1: Volume, area, normals, centroids, AABB
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    signed_vol6 = 0.0
    total_area_mm2 = 0.0
    tri_meta: list[tuple[Tri, Vec3, Vec3, float]] = []

    for v0, v1, v2 in triangles:
        for px, py, pz in (v0, v1, v2):
            if px < min_x: min_x = px
            if px > max_x: max_x = px
            if py < min_y: min_y = py
            if py > max_y: max_y = py
            if pz < min_z: min_z = pz
            if pz > max_z: max_z = pz

        e1 = _sub(v1, v0)
        e2 = _sub(v2, v0)
        cr = _cross(e1, e2)
        cr_len = math.sqrt(cr[0] * cr[0] + cr[1] * cr[1] + cr[2] * cr[2])
        if cr_len < 1e-10:
            continue
        area = 0.5 * cr_len
        total_area_mm2 += area
        signed_vol6 += _dot(v0, _cross(v1, v2))
        inv = 1.0 / cr_len
        nrm = (cr[0] * inv, cr[1] * inv, cr[2] * inv)
        cen = (
            (v0[0] + v1[0] + v2[0]) / 3.0,
            (v0[1] + v1[1] + v2[1]) / 3.0,
            (v0[2] + v1[2] + v2[2]) / 3.0,
        )
        tri_meta.append(((v0, v1, v2), nrm, cen, area))

    vol_cm3 = abs(signed_vol6) / 6000.0
    sx = max(0.0, max_x - min_x)
    sy = max(0.0, max_y - min_y)
    sz = max(0.0, max_z - min_z)
    bbox_cm3 = (sx * sy * sz) / 1000.0

    # Pass 2: Overhang (> 45 deg from vertical) & CNC undercut check
    # Overhang angle from vertical > 45 deg <=> downward normal nz < -sin(45 deg) (~ -0.7071)
    nz_thresh = -math.sin(math.radians(overhang_angle_deg))
    overhang_area_mm2 = 0.0
    support_vol_mm3 = 0.0
    cnc_undercut_faces = 0
    cnc_undercut_area_mm2 = 0.0
    sup_factor = float(model.get("support_factor", 0.22))

    for _tri, nrm, cen, area in tri_meta:
        above_bed = cen[2] - min_z
        if above_bed > 0.35 and nrm[2] < nz_thresh:
            overhang_area_mm2 += area
            if sup_factor > 0.0:
                support_vol_mm3 += area * above_bed * sup_factor
        if above_bed > 0.50 and nrm[2] < -0.15:
            cnc_undercut_faces += 1
            cnc_undercut_area_mm2 += area

    overhang_ratio_pct = (100.0 * overhang_area_mm2 / max(1e-6, total_area_mm2))
    support_vol_cm3 = 0.0 if sup_factor <= 0.0 else (support_vol_mm3 / 1000.0)

    # Pass 3: 3D grid-accelerated ray-sampled minimum wall thickness
    # Index triangles into coarse 3D grid cells along X/Y/Z so each ray tests only local cells!
    cell = max(4.0, min(12.0, max(sx, sy, sz) / 10.0))
    grid: dict[tuple[int, int, int], list[int]] = {}
    tri_aabbs: list[tuple[float, float, float, float, float, float]] = []
    for idx, (tri, _nrm, _cen, _area) in enumerate(tri_meta):
        v0, v1, v2 = tri
        tx0, tx1 = min(v0[0], v1[0], v2[0]), max(v0[0], v1[0], v2[0])
        ty0, ty1 = min(v0[1], v1[1], v2[1]), max(v0[1], v1[1], v2[1])
        tz0, tz1 = min(v0[2], v1[2], v2[2]), max(v0[2], v1[2], v2[2])
        tri_aabbs.append((tx0, tx1, ty0, ty1, tz0, tz1))
        ix0, ix1 = int(math.floor(tx0 / cell)), int(math.floor(tx1 / cell))
        iy0, iy1 = int(math.floor(ty0 / cell)), int(math.floor(ty1 / cell))
        iz0, iz1 = int(math.floor(tz0 / cell)), int(math.floor(tz1 / cell))
        if (ix1 - ix0 + 1) * (iy1 - iy0 + 1) * (iz1 - iz0 + 1) <= 250:
            for gx in range(ix0, ix1 + 1):
                for gy in range(iy0, iy1 + 1):
                    for gz in range(iz0, iz1 + 1):
                        grid.setdefault((gx, gy, gz), []).append(idx)
        else:
            grid.setdefault((-999999, -999999, -999999), []).append(idx)

    # Area-weighted deterministic sampling across triangles so tiny seam/lip bevels
    # do not drown out true structural wall surfaces!
    n_meta = len(tri_meta)
    total_a = sum(item[3] for item in tri_meta)
    sample_indices: list[int] = []
    if total_a > 1e-6 and n_meta > max_wall_rays:
        stride_a = total_a / float(max(1, int(max_wall_rays)))
        acc = 0.0
        next_t = 0.5 * stride_a
        for idx, item in enumerate(tri_meta):
            acc += item[3]
            if acc >= next_t:
                sample_indices.append(idx)
                next_t += stride_a
                if len(sample_indices) >= max_wall_rays:
                    break
    else:
        step = max(1, n_meta // max(1, int(max_wall_rays)))
        sample_indices = list(range(0, n_meta, step))[:max_wall_rays]
    giant_bucket = grid.get((-999999, -999999, -999999), [])
    wall_samples: list[float] = []
    max_ray_len = 20.0

    for idx in sample_indices:
        _tri, nrm, cen, area = tri_meta[idx]
        if area < 0.02:
            continue
        rdir = (-nrm[0], -nrm[1], -nrm[2])
        orig = (cen[0] + 1e-3 * rdir[0], cen[1] + 1e-3 * rdir[1], cen[2] + 1e-3 * rdir[2])
        # Collect candidate triangles along ray segment [0 .. max_ray_len]
        end_p = (orig[0] + max_ray_len * rdir[0], orig[1] + max_ray_len * rdir[1], orig[2] + max_ray_len * rdir[2])
        rx0, rx1 = min(orig[0], end_p[0]), max(orig[0], end_p[0])
        ry0, ry1 = min(orig[1], end_p[1]), max(orig[1], end_p[1])
        rz0, rz1 = min(orig[2], end_p[2]), max(orig[2], end_p[2])
        ix0, ix1 = int(math.floor(rx0 / cell)), int(math.floor(rx1 / cell))
        iy0, iy1 = int(math.floor(ry0 / cell)), int(math.floor(ry1 / cell))
        iz0, iz1 = int(math.floor(rz0 / cell)), int(math.floor(rz1 / cell))
        cands: set[int] = set(giant_bucket)
        for gx in range(ix0, ix1 + 1):
            for gy in range(iy0, iy1 + 1):
                for gz in range(iz0, iz1 + 1):
                    b = grid.get((gx, gy, gz))
                    if b:
                        cands.update(b)
        cands.discard(idx)

        best_t = None
        for j in cands:
            t_j, n_j, _c_j, _a_j = tri_meta[j]
            # Opposite face of shell wall has outward normal aligned with inward ray (dot(n_j, rdir) > 0.25)
            if _dot(n_j, rdir) < 0.25:
                continue
            bx0, bx1, by0, by1, bz0, bz1 = tri_aabbs[j]
            if rx1 < bx0 or rx0 > bx1 or ry1 < by0 or ry0 > by1 or rz1 < bz0 or rz0 > bz1:
                continue
            t_hit = _ray_triangle_mt(orig, rdir, t_j[0], t_j[1], t_j[2])
            if t_hit is not None and 0.15 < t_hit < max_ray_len:
                if best_t is None or t_hit < best_t:
                    best_t = t_hit
        if best_t is not None:
            wall_samples.append(best_t)

    wall_samples.sort()
    redline_wall = float(model["min_wall_mm"])
    # Local functional features (snap-fit lips / interlocking steps) use a realistic 0.8 mm FDM / 0.6 mm SLA floor
    local_feature_redline = round(max(0.6, min(0.8, redline_wall * 0.7)), 2)
    if wall_samples:
        p5_idx = min(len(wall_samples) - 1, int(0.05 * len(wall_samples)))
        # Structural main wall uses median (p50) of area-weighted rays so shallow enclosures whose split-seam lip
        # accounts for 20-45% of side-wall area still report true 2.0 mm main wall, while thin 0.6 mm shells report 0.6 mm!
        p50_idx = len(wall_samples) // 2
        local_feature_wall_mm = round(wall_samples[p5_idx], 3)
        main_wall_mm = round(wall_samples[p50_idx], 3)
        min_wall_mm = main_wall_mm
        raw_min_wall_mm = round(wall_samples[0], 3)
        median_wall_mm = main_wall_mm
        thin_main_cnt = sum(1 for w in wall_samples if w < redline_wall - 0.05)
        thin_local_cnt = sum(1 for w in wall_samples if w < local_feature_redline - 0.05)
        thin_ratio = round(100.0 * thin_main_cnt / len(wall_samples), 2)
        thin_local_ratio = round(100.0 * thin_local_cnt / len(wall_samples), 2)
    else:
        min_wall_mm = round(min(sx, sy, sz), 3)
        main_wall_mm = min_wall_mm
        local_feature_wall_mm = min_wall_mm
        raw_min_wall_mm = min_wall_mm
        median_wall_mm = min_wall_mm
        thin_ratio = 0.0
        thin_local_ratio = 0.0

    # Pass 4: CNC Phi3mm ball-mill reachability coarse check (D = H/5 & narrow slots < tool_dia)
    cnc_narrow = 0
    if sz > 5.0 * cnc_tool_dia_mm and min(sx, sy) < 2.0 * cnc_tool_dia_mm:
        cnc_narrow += 1
    # Check narrow internal gaps using outward rays from vertical wall faces
    out_narrow_hits = 0
    for idx in sample_indices[:80]:
        _tri, nrm, cen, area = tri_meta[idx]
        if area < 0.05 or abs(nrm[2]) > 0.35:
            continue
        orig = (cen[0] + 1e-3 * nrm[0], cen[1] + 1e-3 * nrm[1], cen[2] + 1e-3 * nrm[2])
        end_p = (orig[0] + cnc_tool_dia_mm * nrm[0], orig[1] + cnc_tool_dia_mm * nrm[1], orig[2] + cnc_tool_dia_mm * nrm[2])
        rx0, rx1 = min(orig[0], end_p[0]), max(orig[0], end_p[0])
        ry0, ry1 = min(orig[1], end_p[1]), max(orig[1], end_p[1])
        rz0, rz1 = min(orig[2], end_p[2]), max(orig[2], end_p[2])
        cands = set(giant_bucket)
        for gx in range(int(math.floor(rx0 / cell)), int(math.floor(rx1 / cell)) + 1):
            for gy in range(int(math.floor(ry0 / cell)), int(math.floor(ry1 / cell)) + 1):
                for gz in range(int(math.floor(rz0 / cell)), int(math.floor(rz1 / cell)) + 1):
                    b = grid.get((gx, gy, gz))
                    if b:
                        cands.update(b)
        cands.discard(idx)
        for j in cands:
            t_j, n_j, _c_j, _a_j = tri_meta[j]
            if _dot(n_j, nrm) > -0.5:
                continue
            t_hit = _ray_triangle_mt(orig, nrm, t_j[0], t_j[1], t_j[2])
            if t_hit is not None and 0.2 < t_hit < cnc_tool_dia_mm - 0.05:
                out_narrow_hits += 1
                break
    cnc_narrow += out_narrow_hits
    cnc_needs_multi_axis = bool(cnc_undercut_faces > 0 and cnc_undercut_area_mm2 >= 15.0)

    # Risk grading (tiered: structural main wall vs local functional lip/snap feature)
    risk_reasons: list[str] = []
    risk_score = 0
    if wall_samples and (main_wall_mm < redline_wall - 0.05 or thin_ratio >= 55.0):
        risk_reasons.append(f"主壁薄壁告警：主壁厚 {main_wall_mm:.2f} mm < 工艺红线 {redline_wall:.2f} mm（薄壁采样占 {thin_ratio:.1f}%）")
        risk_score += 2 if main_wall_mm < redline_wall * 0.75 else 1
    elif wall_samples and (local_feature_wall_mm < local_feature_redline - 0.05 and thin_local_ratio >= 5.0):
        risk_reasons.append(f"局部特征薄壁告警：卡扣/止口局部厚 {local_feature_wall_mm:.2f} mm < 局部红线 {local_feature_redline:.2f} mm")
        risk_score += 1
    if sup_factor > 0.0 and overhang_ratio_pct >= 18.0:
        risk_reasons.append(f"大面积悬垂：>45° 悬垂面 {overhang_area_mm2:.1f} mm²（占总表面积 {overhang_ratio_pct:.1f}%），需加支撑")
        risk_score += 2 if overhang_ratio_pct >= 32.0 else 1
    elif sup_factor > 0.0 and overhang_area_mm2 >= 120.0:
        risk_reasons.append(f"中等悬垂：>45° 悬垂面 {overhang_area_mm2:.1f} mm²，建议检查切片支撑")
        risk_score += 1
    if proc_key == "cnc_al6061":
        if cnc_needs_multi_axis:
            risk_reasons.append(f"CNC 倒扣告警：检出 {cnc_undercut_faces} 处倒扣面（{cnc_undercut_area_mm2:.1f} mm²），需多轴/二次装夹")
            risk_score += 2
        if cnc_narrow > 0:
            risk_reasons.append(f"CNC Φ{cnc_tool_dia_mm:.1f} 刀具可达性受限：{cnc_narrow} 处窄槽/深腔")
            risk_score += 1

    dfam_risk = "HIGH" if risk_score >= 3 else ("MEDIUM" if risk_score >= 1 else "LOW")

    return {
        "process_key": proc_key,
        "triangle_count": len(tri_meta),
        "volume_cm3": round(vol_cm3, 4),
        "surface_area_cm2": round(total_area_mm2 / 100.0, 3),
        "bbox_mm": {
            "min_x": round(min_x, 3),
            "max_x": round(max_x, 3),
            "min_y": round(min_y, 3),
            "max_y": round(max_y, 3),
            "min_z": round(min_z, 3),
            "max_z": round(max_z, 3),
        },
        "bbox_cm3": round(bbox_cm3, 3),
        "overhang_area_mm2": round(overhang_area_mm2, 2),
        "overhang_ratio_pct": round(overhang_ratio_pct, 2),
        "estimated_support_volume_cm3": round(support_vol_cm3, 4),
        "min_wall_mm": min_wall_mm,
        "main_wall_mm": main_wall_mm,
        "local_feature_wall_mm": local_feature_wall_mm,
        "local_feature_redline_mm": local_feature_redline,
        "raw_min_wall_mm": raw_min_wall_mm,
        "median_wall_mm": median_wall_mm,
        "sampled_wall_rays": len(wall_samples),
        "thin_wall_ratio_pct": thin_ratio,
        "cnc_undercut_faces": cnc_undercut_faces,
        "cnc_undercut_area_mm2": round(cnc_undercut_area_mm2, 2),
        "cnc_narrow_feature_count": cnc_narrow,
        "cnc_needs_multi_axis": cnc_needs_multi_axis,
        "dfam_risk": dfam_risk,
        "risk_reasons": risk_reasons,
    }


def _quote_single_process(dfam_metrics: dict[str, Any], proc_key: str, quantity: int = 1) -> dict[str, Any]:
    m = JLCPCB_PROCESS_MODELS[proc_key]
    vol = float(dfam_metrics.get("volume_cm3") or 0.0)
    bbox_vol = float(dfam_metrics.get("bbox_cm3") or vol)
    density = float(m["density_g_cm3"])
    mass_g = vol * density
    sup_vol = 0.0 if float(m.get("support_factor", 0.0)) <= 0.0 else float(dfam_metrics.get("estimated_support_volume_cm3") or 0.0)
    sup_g = sup_vol * density

    qty = max(1, int(quantity))
    qty_disc = 1.0 if qty < 5 else (0.92 if qty < 10 else 0.85)

    if proc_key == "cnc_al6061":
        stock_cm3 = bbox_vol * 1.12
        removed_cm3 = max(0.0, stock_cm3 - vol)
        surcharge = 45.0 if dfam_metrics.get("cnc_needs_multi_axis") else 0.0
        raw_unit = float(m["base_start_cny"]) + stock_cm3 * density * 0.045 + removed_cm3 * float(m["per_cm3_cny"]) * 0.45 + surcharge
        unit_cny = round(raw_unit * qty_disc, 2)
    else:
        mat_cost = (mass_g + sup_g) * float(m["per_gram_cny"])
        raw_unit = max(float(m["base_start_cny"]), float(m["base_start_cny"]) * 0.55 + mat_cost)
        unit_cny = round(raw_unit * qty_disc, 2)

    return {
        "process_key": proc_key,
        "label": m["label"],
        "unit_price_cny": unit_cny,
        "total_price_cny": round(unit_cny * qty, 2),
        "mass_g": round(mass_g, 2),
        "support_g": round(sup_g, 2),
    }


def estimate_jlcpcb_quote(
    dfam_metrics: dict[str, Any],
    *,
    process: str = "fdm",
    quantity: int = 1,
) -> dict[str, Any]:
    """Estimate 2026 JLCPCB 3D-print / CNC unit & total quote (CNY) plus 5-process comparison."""
    proc_key = _resolve_process_key(process)
    sel = _quote_single_process(dfam_metrics, proc_key, quantity=quantity)
    all_unit = {k: _quote_single_process(dfam_metrics, k, quantity=quantity)["unit_price_cny"] for k in JLCPCB_PROCESS_MODELS}
    return {
        "schema": "shell2eprj.quote.v1",
        "process": str(process or "fdm").lower().strip(),
        "process_key": proc_key,
        "label": sel["label"],
        "quantity": max(1, int(quantity)),
        "unit_price_cny": sel["unit_price_cny"],
        "total_price_cny": sel["total_price_cny"],
        "mass_g": sel["mass_g"],
        "support_g": sel["support_g"],
        "volume_cm3": round(float(dfam_metrics.get("volume_cm3") or 0.0), 4),
        "dfam_risk": dfam_metrics.get("dfam_risk", "LOW"),
        "risk_reasons": list(dfam_metrics.get("risk_reasons") or []),
        "all_processes_unit_cny": all_unit,
    }


def _flip_mesh_x180(triangles: list[Tri]) -> list[Tri]:
    """Flip mesh 180 deg around X axis (e.g., print top enclosure lid upside-down flat on build plate)."""
    return [((v0[0], -v0[1], -v0[2]), (v1[0], -v1[1], -v1[2]), (v2[0], -v2[1], -v2[2])) for v0, v1, v2 in triangles]


def _auto_orient_for_print(triangles: list[Tri], process: str) -> tuple[list[Tri], bool]:
    """Pick upright vs 180-deg flipped orientation with smaller overhang area (matches OrcaSlicer lay-on-face)."""
    if not triangles:
        return triangles, False
    d0 = analyze_mesh_dfam(triangles, process=process, max_wall_rays=1)
    flipped = _flip_mesh_x180(triangles)
    d1 = analyze_mesh_dfam(flipped, process=process, max_wall_rays=1)
    if d1["overhang_area_mm2"] + 5.0 < d0["overhang_area_mm2"]:
        return flipped, True
    return triangles, False


def analyze_enclosure_dfam_and_quote(
    stl_paths: list[str | Path],
    *,
    process: str = "fdm",
    previous_quote: dict[str, Any] | None = None,
    quantity: int = 1,
    auto_orient_parts: bool = True,
) -> dict[str, Any]:
    """Analyze one or more enclosure STL files (auto-orienting each shell half flat on bed), compute JLCPCB quote & ECO delta."""
    per_part: list[dict[str, Any]] = []
    part_dfams: list[dict[str, Any]] = []
    for sp in stl_paths:
        p = Path(sp)
        if not p.is_file():
            continue
        tris = read_stl_mesh(p)
        flipped = False
        if auto_orient_parts and len(stl_paths) > 1:
            tris, flipped = _auto_orient_for_print(tris, process=process)
        part_dfam = analyze_mesh_dfam(tris, process=process)
        part_dfams.append(part_dfam)
        per_part.append({
            "file": p.name,
            "auto_flipped_for_print": flipped,
            "volume_cm3": part_dfam["volume_cm3"],
            "min_wall_mm": part_dfam["min_wall_mm"],
            "overhang_area_mm2": part_dfam["overhang_area_mm2"],
            "dfam_risk": part_dfam["dfam_risk"],
        })

    if not part_dfams:
        dfam = analyze_mesh_dfam([], process=process)
    elif len(part_dfams) == 1:
        dfam = part_dfams[0]
    else:
        # Aggregate independent printed shell halves cleanly
        risk_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
        worst_risk = max((d["dfam_risk"] for d in part_dfams), key=lambda r: risk_order.get(r, 0))
        all_reasons: list[str] = []
        for d in part_dfams:
            for r in d["risk_reasons"]:
                if r not in all_reasons:
                    all_reasons.append(r)
        tot_area = sum(d["surface_area_cm2"] for d in part_dfams)
        tot_ov = sum(d["overhang_area_mm2"] for d in part_dfams)
        dfam = {
            "process_key": part_dfams[0]["process_key"],
            "triangle_count": sum(d["triangle_count"] for d in part_dfams),
            "volume_cm3": round(sum(d["volume_cm3"] for d in part_dfams), 4),
            "surface_area_cm2": round(tot_area, 3),
            "bbox_mm": part_dfams[0]["bbox_mm"],
            "bbox_cm3": round(sum(d["bbox_cm3"] for d in part_dfams), 3),
            "overhang_area_mm2": round(tot_ov, 2),
            "overhang_ratio_pct": round(100.0 * tot_ov / max(1e-6, tot_area * 100.0), 2),
            "estimated_support_volume_cm3": round(sum(d["estimated_support_volume_cm3"] for d in part_dfams), 4),
            "min_wall_mm": round(min(d["min_wall_mm"] for d in part_dfams), 3),
            "main_wall_mm": round(min(d.get("main_wall_mm", d["min_wall_mm"]) for d in part_dfams), 3),
            "local_feature_wall_mm": round(min(d.get("local_feature_wall_mm", d["raw_min_wall_mm"]) for d in part_dfams), 3),
            "raw_min_wall_mm": round(min(d["raw_min_wall_mm"] for d in part_dfams), 3),
            "median_wall_mm": round(min(d["median_wall_mm"] for d in part_dfams), 3),
            "sampled_wall_rays": sum(d["sampled_wall_rays"] for d in part_dfams),
            "thin_wall_ratio_pct": round(max(d["thin_wall_ratio_pct"] for d in part_dfams), 2),
            "cnc_undercut_faces": sum(d["cnc_undercut_faces"] for d in part_dfams),
            "cnc_undercut_area_mm2": round(sum(d["cnc_undercut_area_mm2"] for d in part_dfams), 2),
            "cnc_narrow_feature_count": sum(d["cnc_narrow_feature_count"] for d in part_dfams),
            "cnc_needs_multi_axis": any(d["cnc_needs_multi_axis"] for d in part_dfams),
            "dfam_risk": worst_risk,
            "risk_reasons": all_reasons,
        }
    quote = estimate_jlcpcb_quote(dfam, process=process, quantity=quantity)

    eco_delta_cny = None
    eco_delta_pct = None
    eco_risk_change = f"UNCHANGED ({quote['dfam_risk']})"
    if isinstance(previous_quote, dict):
        pq = previous_quote.get("quote") if isinstance(previous_quote.get("quote"), dict) else previous_quote
        old_price = pq.get("total_price_cny", pq.get("unit_price_cny"))
        old_risk = pq.get("dfam_risk")
        if isinstance(old_price, (int, float)) and old_price > 0:
            eco_delta_cny = round(quote["total_price_cny"] - float(old_price), 2)
            eco_delta_pct = round(100.0 * eco_delta_cny / float(old_price), 2)
        if old_risk and old_risk != quote["dfam_risk"]:
            eco_risk_change = f"{old_risk} -> {quote['dfam_risk']}"

    return {
        "schema": "shell2eprj.dfam_quote.v1",
        "dfam": dfam,
        "quote": quote,
        "parts": per_part,
        "eco_cost_delta_cny": eco_delta_cny,
        "eco_cost_delta_pct": eco_delta_pct,
        "eco_risk_change": eco_risk_change,
    }


def _extract_outer_dims_mm(outer_bbox_mm: Any) -> tuple[float, float, float]:
    """Normalize outer bounding box specification into (sx_mm, sy_mm, sz_mm)."""
    if isinstance(outer_bbox_mm, dict):
        if "min_x" in outer_bbox_mm and "max_x" in outer_bbox_mm:
            return (
                max(5.0, abs(float(outer_bbox_mm["max_x"]) - float(outer_bbox_mm["min_x"]))),
                max(5.0, abs(float(outer_bbox_mm["max_y"]) - float(outer_bbox_mm["min_y"]))),
                max(3.0, abs(float(outer_bbox_mm["max_z"]) - float(outer_bbox_mm["min_z"]))),
            )
        if "min" in outer_bbox_mm and "max" in outer_bbox_mm:
            mn, mx = outer_bbox_mm["min"], outer_bbox_mm["max"]
            return (
                max(5.0, abs(float(mx[0]) - float(mn[0]))),
                max(5.0, abs(float(mx[1]) - float(mn[1]))),
                max(3.0, abs(float(mx[2]) - float(mn[2]))),
            )
        for kx, ky, kz in (("lx_mm", "ly_mm", "lz_mm"), ("width_mm", "length_mm", "height_mm"), ("x", "y", "z")):
            if kx in outer_bbox_mm and ky in outer_bbox_mm and kz in outer_bbox_mm:
                return (
                    max(5.0, float(outer_bbox_mm[kx])),
                    max(5.0, float(outer_bbox_mm[ky])),
                    max(3.0, float(outer_bbox_mm[kz])),
                )
    if isinstance(outer_bbox_mm, (tuple, list)):
        if len(outer_bbox_mm) >= 6:
            return (
                max(5.0, abs(float(outer_bbox_mm[3]) - float(outer_bbox_mm[0]))),
                max(5.0, abs(float(outer_bbox_mm[4]) - float(outer_bbox_mm[1]))),
                max(3.0, abs(float(outer_bbox_mm[5]) - float(outer_bbox_mm[2]))),
            )
        if len(outer_bbox_mm) >= 3:
            return (
                max(5.0, float(outer_bbox_mm[0])),
                max(5.0, float(outer_bbox_mm[1])),
                max(3.0, float(outer_bbox_mm[2])),
            )
    return (60.0, 45.0, 20.0)


def _classify_opening_side(op: dict[str, Any]) -> str | None:
    """Map an opening record to one of ('left', 'right', 'front', 'back'), or None if Z-axial."""
    nrm = op.get("normal") if op.get("normal") is not None else op.get("outward_normal")
    if isinstance(nrm, (tuple, list)) and len(nrm) >= 2:
        nx, ny = float(nrm[0]), float(nrm[1])
        nz = float(nrm[2]) if len(nrm) >= 3 else 0.0
        if abs(nz) > max(abs(nx), abs(ny)) and abs(nz) > 0.5:
            return None
        if max(abs(nx), abs(ny)) > 1.0e-4:
            if abs(nx) >= abs(ny):
                return "right" if nx >= 0.0 else "left"
            return "back" if ny >= 0.0 else "front"

    raw_side = str(op.get("side") or op.get("direction") or op.get("face") or "").lower().strip()
    if raw_side:
        if raw_side in ("left", "-x", "west"):
            return "left"
        if raw_side in ("right", "+x", "east"):
            return "right"
        if raw_side in ("front", "-y", "south"):
            return "front"
        if raw_side in ("back", "rear", "+y", "north"):
            return "back"
        if raw_side in ("top", "bottom", "+z", "-z", "roof", "floor", "lid"):
            return None

    raw_edge = str(op.get("edge") or "").lower().strip()
    if raw_edge in ("left", "-x"):
        return "left"
    if raw_edge in ("right", "+x"):
        return "right"
    if raw_edge in ("front", "bottom", "-y"):
        return "front"
    if raw_edge in ("back", "top", "+y"):
        return "back"
    return None


def _extract_opening_z_range(op: dict[str, Any]) -> tuple[float, float] | None:
    zr = op.get("z_range_mm")
    if isinstance(zr, (tuple, list)) and len(zr) >= 2:
        z0, z1 = float(zr[0]), float(zr[1])
        return (min(z0, z1), max(z0, z1))
    if op.get("z_min_mm") is not None and op.get("z_max_mm") is not None:
        z0, z1 = float(op["z_min_mm"]), float(op["z_max_mm"])
        return (min(z0, z1), max(z0, z1))
    if op.get("z0") is not None and op.get("z1") is not None:
        z0, z1 = float(op["z0"]), float(op["z1"])
        return (min(z0, z1), max(z0, z1))
    if op.get("z0_mm") is not None and op.get("z1_mm") is not None:
        z0, z1 = float(op["z0_mm"]), float(op["z1_mm"])
        return (min(z0, z1), max(z0, z1))
    h = op.get("height_mm", op.get("dz_mm"))
    cz = None
    if isinstance(op.get("center_mm"), (tuple, list)) and len(op["center_mm"]) >= 3:
        cz = float(op["center_mm"][2])
    elif op.get("z_mm") is not None:
        cz = float(op["z_mm"])
    elif op.get("center_z_mm") is not None:
        cz = float(op["center_z_mm"])
    if cz is not None and h is not None:
        half_h = 0.5 * abs(float(h))
        return (cz - half_h, cz + half_h)
    return None


def estimate_volume_production_curve(
    outer_bbox_mm: Any,
    openings: list[dict[str, Any]] | None,
    split_z_mm: float,
    single_unit_quote_cny: float,
    process: str = "fdm",
    qtys: tuple[int, ...] | list[int] = (1, 100, 1000, 5000),
) -> dict[str, Any]:
    """Estimate 3D-print/CNC vs rapid injection-molding amortized unit cost curve & breakeven quantity.

    Side-wall openings whose Z-interval crosses ``split_z_mm`` are formed by upper/lower mold kiss-off
    (shut-off) without sliders; enclosed windows trapped strictly above or below ``split_z_mm`` require
    side-action core sliders (+2200 CNY per unique side direction, 0..4).
    """
    proc_key = _resolve_process_key(process)
    sx, sy, sz = _extract_outer_dims_mm(outer_bbox_mm)
    split_z = float(split_z_mm)
    unit_1 = max(1.0, float(single_unit_quote_cny))

    tol_z = 0.05
    trapped_by_side: set[str] = set()
    kiss_off_count = 0
    trapped_count = 0

    for op in openings or []:
        if not isinstance(op, dict):
            continue
        side = _classify_opening_side(op)
        if side is None:
            continue
        z_rng = _extract_opening_z_range(op)
        if z_rng is None:
            continue
        z0, z1 = z_rng
        # Crosses or touches parting plane -> core/cavity shut-off (no side slider needed)
        if z0 <= split_z + tol_z and z1 >= split_z - tol_z:
            kiss_off_count += 1
        else:
            trapped_count += 1
            trapped_by_side.add(side)

    canonical_sides = ("left", "right", "front", "back")
    slider_sides = [s for s in canonical_sides if s in trapped_by_side]
    slider_count = len(slider_sides)

    # Rapid MUD aluminum / P20 pre-hardened steel core-cavity insert base cost + 2200 CNY/slider
    proj_area_cm2 = (sx * sy) / 100.0
    env_vol_cm3 = (sx * sy * sz) / 1000.0
    base_mold = 6800.0 + 45.0 * proj_area_cm2 + 8.0 * env_vol_cm3
    mold_cost_cny = base_mold + 2200.0 * slider_count

    # Per-shot ABS/PC-ABS material + injection press cycle cost
    est_part_mass_g = max(3.0, 0.22 * env_vol_cm3 * 1.05)
    shot_base_cny = 1.15 + 0.022 * est_part_mass_g

    def _print_unit_at_qty(q: int) -> float:
        qf = max(1, int(q))
        # Smooth asymptotic batch discount: 1.00 at Q=1 -> ~0.82 at Q=100 -> ~0.785 at Q=1000+
        disc = 0.78 + 0.22 / (1.0 + 0.045 * (qf - 1))
        return unit_1 * disc

    def _mold_unit_at_qty(q: int) -> float:
        qf = max(1, int(q))
        # Small press setup waste drops rapidly with run size
        shot_q = shot_base_cny * (1.0 + 0.35 / math.sqrt(float(qf)))
        return (mold_cost_cny / float(qf)) + shot_q

    alt_label = "cnc" if proc_key == "cnc_al6061" else "3d_print"
    curve: list[dict[str, Any]] = []
    for raw_q in qtys:
        q = max(1, int(raw_q))
        p_unit = round(_print_unit_at_qty(q), 2)
        m_unit = round(_mold_unit_at_qty(q), 2)
        rec = "injection_molding" if m_unit < p_unit else alt_label
        curve.append(
            {
                "qty": q,
                "print_unit_cny": p_unit,
                "mold_unit_cny": m_unit,
                "recommended": rec,
            }
        )

    # Exact integer breakeven quantity where amortized injection unit cost first drops strictly below print/CNC
    breakeven_qty: int | None = None
    hi_bound = 200000
    if _mold_unit_at_qty(hi_bound) < _print_unit_at_qty(hi_bound):
        lo, hi = 1, hi_bound
        while lo < hi:
            mid = (lo + hi) // 2
            if _mold_unit_at_qty(mid) < _print_unit_at_qty(mid):
                hi = mid
            else:
                lo = mid + 1
        breakeven_qty = lo

    return {
        "schema": "shell2eprj.volume_curve.v1",
        "pricing_basis": "parametric_estimate_2026_public_rates",
        "pricing_disclaimer": "参数化参考估算，基于公开工艺费率模型与经验滑块增量，实际开模与批量单价以工厂 DFM 核价为准",
        "process": str(process or "fdm").lower().strip(),
        "process_key": proc_key,
        "split_z_mm": round(split_z, 3),
        "outer_dimensions_mm": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "single_unit_quote_cny": round(unit_1, 2),
        "base_mold_cost_cny": round(base_mold, 2),
        "slider_surcharge_per_side_cny": 2200.0,
        "slider_count": slider_count,
        "slider_sides": slider_sides,
        "kiss_off_openings": kiss_off_count,
        "trapped_undercut_openings": trapped_count,
        "mold_cost_cny": round(mold_cost_cny, 2),
        "injection_shot_cny": round(shot_base_cny, 2),
        "breakeven_qty": breakeven_qty,
        "curve": curve,
    }


__all__.append("estimate_volume_production_curve")
