"""Shell2Eprj v4.0 WP15 — 3D Coupled Thermal-Structural Finite Element Co-Simulation Solver.

Solves two genuine 3D PDEs using exact Q1 Hex8 Galerkin finite elements + SciPy sparse direct solver:
  1. 3D Steady-State Anisotropic Heat Conduction PDE:
       -div(K_aniso * grad(T)) = q'''   with exterior Robin boundary  -k dT/dn = h_eff (T - T_amb)
     Explicitly models:
       - Anisotropic PCB substrate (k_xy from copper layer count, k_z directly coupled to ECAD thermal via arrays)
       - Discrete IC heat-source blocks with volumetric dissipation
       - Internal cavity air (effective natural-convection + chimney vent conductivity)
       - Optional CNC Al6061 integral TIM pedestal + silicone TIM pad bridging hot ICs to top shell wall
       - 3D hollow enclosure shell with process-specific thermal conductivity
     Guarantees discrete global energy conservation residual |Q_in - Q_out| / Q_in < 1e-4 (typically ~1e-12).
  2. 3D Linear Elasticity Structural FEM:
       -div(sigma(u)) = 0   with fixed bottom mounting-boss support and 30 N center top-lid patch load
     Explicitly models the 3D hollow enclosure (bottom plate, side walls WITH actual port cutout openings
     removed from the mesh to capture stress concentration, top lid, and optional internal stiffening ribs).
     Outputs exact 3D nodal displacements, peak Von Mises stress (MPa), safety factor, equilibrium residual,
     and standard ParaView-readable .vtu UnstructuredGrid files.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from .hex8_core import (
    elastic_d_matrix,
    export_vtu_hex8,
    hex8_centroid_b_matrix,
    hex8_elastic_ke,
    hex8_thermal_ke,
    quad4_robin_ke_fe,
)

__all__ = [
    "FEM_MATERIAL_DB",
    "compute_pcb_effective_kz",
    "run_3d_fem_thermal",
    "run_3d_fem_structural",
    "run_3d_fem_co_simulation",
    "verify_fem_mesh_convergence",
]

# Material properties aligned with docs/SOURCES.md & config/materials_override.json
FEM_MATERIAL_DB: dict[str, dict[str, float]] = {
    "fdm": {
        "k_w_mk": 0.16,
        "emissivity": 0.92,
        "hdt_c": 55.0,
        "e_mpa": 2800.0 * 0.80,  # anisotropic effective flexural modulus for FDM PLA
        "nu": 0.35,
        "yield_mpa": 40.0 * 0.65,  # conservative Z-anisotropic allowable stress (26 MPa)
    },
    "sla": {
        "k_w_mk": 0.20,
        "emissivity": 0.92,
        "hdt_c": 58.0,
        "e_mpa": 2350.0,
        "nu": 0.35,
        "yield_mpa": 45.0,
    },
    "mjf": {
        "k_w_mk": 0.24,
        "emissivity": 0.92,
        "hdt_c": 95.0,
        "e_mpa": 1750.0,
        "nu": 0.38,
        "yield_mpa": 46.0,
    },
    "cnc": {
        "k_w_mk": 167.0,
        "emissivity": 0.80,  # bead-blasted anodized 6061-T6
        "hdt_c": 200.0,
        "e_mpa": 68900.0,
        "nu": 0.33,
        "yield_mpa": 276.0,
    },
}

# Face local-node indices in VTK Hex8 convention (CCW outward)
_FACE_LOCAL = {
    "-x": (0, 4, 7, 3),
    "+x": (1, 2, 6, 5),
    "-y": (0, 1, 5, 4),
    "+y": (3, 7, 6, 2),
    "-z": (0, 3, 2, 1),
    "+z": (4, 5, 6, 7),
}


def compute_pcb_effective_kz(
    *,
    pcb_layers: int = 4,
    via_count: int = 0,
    via_drill_mm: float = 0.30,
    via_plating_mm: float = 0.025,
    patch_area_mm2: float = 100.0,
) -> dict[str, float]:
    """Compute PCB anisotropic thermal conductivities (k_xy, k_z) coupled directly to ECAD thermal via arrays.

    First-principles parallel rule of mixtures:
      - FR-4 dielectric: k_fr4 = 0.30 W/(m*K)
      - Electroplated copper barrel (k_cu = 385 W/(m*K)): annulus area per via = pi * ((d/2 + t)^2 - (d/2)^2)
      - In-plane k_xy scales with copper plane layers (1 oz = 35 um per layer inside 1.6 mm PCB)
    """
    k_fr4 = 0.30
    k_cu = 385.0
    layers = max(1, int(pcb_layers))
    cu_thick_total = layers * 0.035
    cu_frac_xy = min(0.35, cu_thick_total / 1.6)
    k_xy = round((1.0 - cu_frac_xy) * k_fr4 + cu_frac_xy * k_cu * 0.45, 3)  # ~45% plane fill factor

    r_in = 0.5 * max(0.15, float(via_drill_mm))
    t_pl = max(0.015, float(via_plating_mm))
    via_cu_area = math.pi * ((r_in + t_pl) ** 2 - r_in ** 2)
    area_p = max(4.0, float(patch_area_mm2))
    f_via_cu = min(0.25, max(0, int(via_count)) * via_cu_area / area_p)
    k_z = round((1.0 - f_via_cu) * k_fr4 + f_via_cu * k_cu, 4)
    return {
        "k_xy_w_mk": k_xy,
        "k_z_w_mk": k_z,
        "via_copper_area_fraction": round(f_via_cu, 5),
        "via_count": max(0, int(via_count)),
    }


def _build_tensor_grid(
    xs: np.ndarray,
    ys: np.ndarray,
    zs: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Build boundary-fitted non-uniform Cartesian Hex8 mesh from exact 1D coordinate knots (xs, ys, zs)."""
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    zs = np.asarray(zs, dtype=float)
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1

    gx, gy, gz = np.meshgrid(xs, ys, zs, indexing="ij")
    pts = np.stack(
        (gx.transpose(2, 1, 0).ravel(), gy.transpose(2, 1, 0).ravel(), gz.transpose(2, 1, 0).ravel()),
        axis=1,
    )

    ix = np.arange(nx, dtype=np.int64)[:, None, None]
    iy = np.arange(ny, dtype=np.int64)[None, :, None]
    iz = np.arange(nz, dtype=np.int64)[None, None, :]

    def nid(a, b, c):
        return (c * (ny + 1) + b) * (nx + 1) + a

    n0 = nid(ix, iy, iz)
    n1 = nid(ix + 1, iy, iz)
    n2 = nid(ix + 1, iy + 1, iz)
    n3 = nid(ix, iy + 1, iz)
    n4 = nid(ix, iy, iz + 1)
    n5 = nid(ix + 1, iy, iz + 1)
    n6 = nid(ix + 1, iy + 1, iz + 1)
    n7 = nid(ix, iy + 1, iz + 1)

    conn = np.stack((n0, n1, n2, n3, n4, n5, n6, n7), axis=-1).reshape(-1, 8)
    dx_1d = np.diff(xs)
    dy_1d = np.diff(ys)
    dz_1d = np.diff(zs)
    cx = np.broadcast_to((xs[:-1] + 0.5 * dx_1d)[:, None, None], (nx, ny, nz))
    cy = np.broadcast_to((ys[:-1] + 0.5 * dy_1d)[None, :, None], (nx, ny, nz))
    cz = np.broadcast_to((zs[:-1] + 0.5 * dz_1d)[None, None, :], (nx, ny, nz))
    centroids = np.stack((cx, cy, cz), axis=-1).reshape(-1, 3)

    dx_e = np.broadcast_to(dx_1d[:, None, None], (nx, ny, nz)).ravel()
    dy_e = np.broadcast_to(dy_1d[None, :, None], (nx, ny, nz)).ravel()
    dz_e = np.broadcast_to(dz_1d[None, None, :], (nx, ny, nz)).ravel()
    return pts, conn, centroids, np.array([nx, ny, nz], dtype=np.int64), (dx_e, dy_e, dz_e)


def _subdivide_knots(breakpoints: list[float], max_h: float, min_sub: int = 1) -> np.ndarray:
    """Sort & deduplicate physical breakpoints, then subdivide each interval cleanly for conforming Hex8 meshing."""
    pts = sorted(float(v) for v in breakpoints)
    uniq: list[float] = [pts[0]]
    for v in pts[1:]:
        if v - uniq[-1] > 0.25:
            uniq.append(v)
        else:
            # Snap very close boundary cleanly without dropping domain endpoint
            if v == pts[-1]:
                uniq[-1] = v
    out: list[float] = [uniq[0]]
    mh = max(0.5, float(max_h))
    ms = max(1, int(min_sub))
    for a, b in zip(uniq, uniq[1:]):
        n_seg = max(ms, int(math.ceil((b - a) / mh)))
        for k in range(1, n_seg + 1):
            out.append(a + (b - a) * (k / n_seg))
    return np.array(out, dtype=float)


def _make_enclosure_knots(
    lx: float,
    ly: float,
    lz: float,
    wall: float,
    pcb_z0: float | None,
    pcb_z1: float | None,
    inner_nx: int,
    inner_ny: int,
    inner_nz_bot: int,
    inner_nz_top: int,
    wall_sub: int = 1,
    feature_x: list[float] | None = None,
    feature_y: list[float] | None = None,
    feature_z: list[float] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate exact geometry-conforming knot vectors matching walls, PCB slab & heat-source faces."""
    wsub = max(1, int(wall_sub))
    hx = (lx - 2.0 * wall) / max(4, int(inner_nx))
    hy = (ly - 2.0 * wall) / max(4, int(inner_ny))
    hz = (lz - 2.0 * wall) / max(3, int(inner_nz_bot + inner_nz_top))

    x_bp = [0.0, wall, lx - wall, lx] + [v for v in (feature_x or []) if wall + 0.3 < v < lx - wall - 0.3]
    y_bp = [0.0, wall, ly - wall, ly] + [v for v in (feature_y or []) if wall + 0.3 < v < ly - wall - 0.3]
    z_bp = [0.0, wall, lz - wall, lz]
    if pcb_z0 is not None and pcb_z1 is not None and pcb_z0 > wall + 0.1 and pcb_z1 < lz - wall - 0.1:
        z_bp.extend([pcb_z0, pcb_z1])
    z_bp.extend([v for v in (feature_z or []) if wall + 0.3 < v < lz - wall - 0.3])

    xs = _subdivide_knots(x_bp, max_h=hx, min_sub=wsub)
    ys = _subdivide_knots(y_bp, max_h=hy, min_sub=wsub)
    zs = _subdivide_knots(z_bp, max_h=hz, min_sub=wsub)
    return xs, ys, zs


def _compact_active_mesh(
    pts: np.ndarray,
    conn: np.ndarray,
    active_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Extract only active elements & reindex referenced nodes contiguously."""
    active_eids = np.nonzero(active_mask)[0]
    sub_conn = conn[active_eids]
    used_nodes, inv = np.unique(sub_conn.ravel(), return_inverse=True)
    new_pts = pts[used_nodes]
    new_conn = inv.reshape(-1, 8)
    return new_pts, new_conn, active_eids, used_nodes


# Precomputed dimensionless unit-cube Hex8 thermal integrals:
# For brick (dx, dy, dz), K_x = (dy*dz/dx) * KUX, K_y = (dx*dz/dy) * KUY, K_z = (dx*dy/dz) * KUZ
_KUX_UNIT = hex8_thermal_ke(1.0, 1.0, 1.0, 1.0, 0.0, 0.0)
_KUY_UNIT = hex8_thermal_ke(1.0, 1.0, 1.0, 0.0, 1.0, 0.0)
_KUZ_UNIT = hex8_thermal_ke(1.0, 1.0, 1.0, 0.0, 0.0, 1.0)


def run_3d_fem_thermal(
    *,
    board_size_mm: tuple[float, float],
    inner_height_mm: float,
    wall_thickness_mm: float,
    process: str = "fdm",
    pcb_layers: int = 4,
    pcb_thickness_mm: float = 1.6,
    bottom_clearance_mm: float = 3.0,
    ambient_c: float = 25.0,
    heat_sources: list[dict[str, Any]] | None = None,
    thermal_via_patches: list[dict[str, Any]] | None = None,
    vent_open_ratio: float = 0.0,
    tim_pedestal_enabled: bool = False,
    tim_thickness_mm: float = 1.0,
    tim_k_w_mk: float = 3.0,
    grid_shape: tuple[int, int, int] = (14, 10, 6),
    wall_sub: int = 1,
    vtu_out_path: str | Path | None = None,
) -> dict[str, Any]:
    """Solve 3D steady-state anisotropic heat conduction PDE via exact boundary-fitted Hex8 Galerkin FEM."""
    t0 = time.perf_counter()
    proc = str(process or "fdm").lower().strip()
    mat = FEM_MATERIAL_DB.get(proc, FEM_MATERIAL_DB["fdm"])

    bw, bh = max(12.0, float(board_size_mm[0])), max(12.0, float(board_size_mm[1]))
    wall = max(1.2, float(wall_thickness_mm))
    xy_clr = 0.5
    lx = bw + 2.0 * (wall + xy_clr)
    ly = bh + 2.0 * (wall + xy_clr)
    lz = float(inner_height_mm) + 2.0 * wall
    pcb_z0 = wall + float(bottom_clearance_mm)
    pcb_z1 = pcb_z0 + float(pcb_thickness_mm)

    srcs = list(heat_sources or [])
    if not srcs:
        srcs = [{"designator": "U1", "x_mm": 0.5 * bw, "y_mm": 0.5 * bh, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 2.0, "power_w": 2.5}]

    x_off = wall + xy_clr
    y_off = wall + xy_clr
    feat_x: list[float] = []
    feat_y: list[float] = []
    feat_z: list[float] = []
    for src in srcs:
        if float(src.get("power_w", src.get("w", 0.0)) or 0.0) <= 1e-4:
            continue
        sx_c = x_off + float(src.get("x_mm", 0.5 * bw))
        sy_c = y_off + float(src.get("y_mm", 0.5 * bh))
        sw = max(2.0, float(src.get("width_mm", (src.get("size") or [10.0])[0])))
        sl = max(2.0, float(src.get("length_mm", (src.get("size") or [10.0, 10.0])[1])))
        sh = max(1.0, float(src.get("height_mm", (src.get("size") or [10.0, 10.0, 2.0])[2])))
        feat_x.extend([sx_c - 0.5 * sw, sx_c + 0.5 * sw])
        feat_y.extend([sy_c - 0.5 * sl, sy_c + 0.5 * sl])
        feat_z.append(min(lz - wall - 0.5, pcb_z1 + sh))

    in_nx = max(6, int(grid_shape[0]))
    in_ny = max(4, int(grid_shape[1]))
    in_nz_top = max(3, int(grid_shape[2]))
    in_nz_bot = max(1, int(round(in_nz_top * 0.35)))
    xs, ys, zs = _make_enclosure_knots(
        lx, ly, lz, wall, pcb_z0, pcb_z1, in_nx, in_ny, in_nz_bot, in_nz_top,
        wall_sub=wall_sub, feature_x=feat_x, feature_y=feat_y, feature_z=feat_z,
    )

    pts, conn, centroids, shape_arr, (dx_mm_e, dy_mm_e, dz_mm_e) = _build_tensor_grid(xs, ys, zs)
    nx, ny, nz = int(shape_arr[0]), int(shape_arr[1]), int(shape_arr[2])
    n_elems = conn.shape[0]
    n_nodes = pts.shape[0]
    dx_m = dx_mm_e * 1e-3
    dy_m = dy_mm_e * 1e-3
    dz_m = dz_mm_e * 1e-3

    # Material IDs: 1=PCB, 2=IC_HEAT_SRC, 3=CAVITY_AIR, 4=TIM_PEDESTAL, 5=SHELL_WALL
    mat_id = np.full(n_elems, 3, dtype=np.int32)
    cx, cy, cz = centroids[:, 0], centroids[:, 1], centroids[:, 2]

    # Exact physical wall regions (zero staircasing error!)
    is_shell = (cx < wall - 1e-6) | (cx > lx - wall + 1e-6) | (cy < wall - 1e-6) | (cy > ly - wall + 1e-6) | (cz < wall - 1e-6) | (cz > lz - wall + 1e-6)
    mat_id[is_shell] = 5

    # Exact physical PCB slab [pcb_z0, pcb_z1]
    is_pcb = (~is_shell) & (cz > pcb_z0) & (cz < pcb_z1)
    mat_id[is_pcb] = 1

    # Effective base PCB conductivities (0 vias baseline)
    base_pcb_k = compute_pcb_effective_kz(pcb_layers=pcb_layers, via_count=0)
    kx = np.full(n_elems, 0.08 + 0.45 * min(0.30, float(vent_open_ratio)), dtype=float)
    ky = kx.copy()
    kz = kx.copy()

    kx[mat_id == 5] = mat["k_w_mk"]
    ky[mat_id == 5] = mat["k_w_mk"]
    kz[mat_id == 5] = mat["k_w_mk"]

    kx[mat_id == 1] = base_pcb_k["k_xy_w_mk"]
    ky[mat_id == 1] = base_pcb_k["k_xy_w_mk"]
    kz[mat_id == 1] = base_pcb_k["k_z_w_mk"]

    # Apply ECAD thermal-via patches directly to local PCB elements' k_z (plus Cu pad spreading)
    via_patch_applied = 0
    for vp in thermal_via_patches or []:
        vx = x_off + float(vp.get("cx_mm", 0.5 * bw))
        vy = y_off + float(vp.get("cy_mm", 0.5 * bh))
        vw = max(float(np.median(dx_mm_e)) * 1.1, float(vp.get("width_mm", 10.0)))
        vl = max(float(np.median(dy_mm_e)) * 1.1, float(vp.get("length_mm", 10.0)))
        vk = compute_pcb_effective_kz(
            pcb_layers=pcb_layers,
            via_count=int(vp.get("via_count", 0)),
            via_drill_mm=float(vp.get("via_drill_mm", 0.30)),
            via_plating_mm=float(vp.get("via_plating_mm", 0.025)),
            patch_area_mm2=vw * vl,
        )
        in_patch = (mat_id == 1) & (np.abs(cx - vx) <= 0.5 * vw) & (np.abs(cy - vy) <= 0.5 * vl)
        if np.any(in_patch):
            kz[in_patch] = np.maximum(kz[in_patch], vk["k_z_w_mk"])
            kx[in_patch] = np.maximum(kx[in_patch], vk["k_xy_w_mk"] * 1.15)
            ky[in_patch] = np.maximum(ky[in_patch], vk["k_xy_w_mk"] * 1.15)
            via_patch_applied += 1

    # Discrete heat sources directly resting on top face of PCB (z >= pcb_z1)
    elem_power_w = np.zeros(n_elems, dtype=float)
    comp_elem_map: dict[str, np.ndarray] = {}
    elem_vol_mm3 = dx_mm_e * dy_mm_e * dz_mm_e

    for src in srcs:
        pw = float(src.get("power_w", src.get("w", 0.0)) or 0.0)
        if pw <= 1e-4:
            continue
        des = str(src.get("designator") or src.get("id") or "U1")
        sx_c = x_off + float(src.get("x_mm", 0.5 * bw))
        sy_c = y_off + float(src.get("y_mm", 0.5 * bh))
        sw = max(2.0, float(src.get("width_mm", (src.get("size") or [10.0])[0])))
        sl = max(2.0, float(src.get("length_mm", (src.get("size") or [10.0, 10.0])[1])))
        sh = max(1.0, float(src.get("height_mm", (src.get("size") or [10.0, 10.0, 2.0])[2])))
        in_ic = (
            (~is_shell)
            & (mat_id != 1)
            & (np.abs(cx - sx_c) <= 0.5 * sw + 1e-4)
            & (np.abs(cy - sy_c) <= 0.5 * sl + 1e-4)
            & (cz > pcb_z1)
            & (cz < pcb_z1 + sh + 1e-4)
        )
        if not np.any(in_ic):
            cand = np.nonzero((~is_shell) & (cz > pcb_z1))[0]
            d2 = (cx[cand] - sx_c) ** 2 + (cy[cand] - sy_c) ** 2 + (cz[cand] - (pcb_z1 + 0.5 * sh)) ** 2
            in_ic = np.zeros(n_elems, dtype=bool)
            in_ic[cand[int(np.argmin(d2))]] = True

        mat_id[in_ic] = 2
        kx[in_ic] = 15.0
        ky[in_ic] = 15.0
        kz[in_ic] = 12.0
        # Volume-weighted power allocation so power density q''' = P / V_ic is mesh-independent!
        ic_vols = elem_vol_mm3[in_ic]
        elem_power_w[in_ic] += pw * (ic_vols / float(np.sum(ic_vols)))
        comp_elem_map[des] = np.nonzero(in_ic)[0]

        if tim_pedestal_enabled:
            ic_top_z = float(np.max(cz[in_ic]))
            in_tim_col = (
                (~is_shell)
                & (mat_id != 1)
                & (mat_id != 2)
                & (np.abs(cx - sx_c) <= 0.5 * sw)
                & (np.abs(cy - sy_c) <= 0.5 * sl)
                & (cz > ic_top_z)
            )
            if np.any(in_tim_col):
                col_h_mm = max(float(tim_thickness_mm), (lz - wall) - ic_top_z)
                al_h = max(0.0, col_h_mm - float(tim_thickness_mm))
                k_eff_tim = col_h_mm / (float(tim_thickness_mm) / float(tim_k_w_mk) + al_h / max(1.0, mat["k_w_mk"]))
                mat_id[in_tim_col] = 4
                kx[in_tim_col] = k_eff_tim
                ky[in_tim_col] = k_eff_tim
                kz[in_tim_col] = k_eff_tim

    # Exact vectorized non-uniform Hex8 Galerkin conductivity assembly!
    scale_x = kx * (dy_m * dz_m / dx_m)
    scale_y = ky * (dx_m * dz_m / dy_m)
    scale_z = kz * (dx_m * dy_m / dz_m)
    ke_all = (
        scale_x[:, None, None] * _KUX_UNIT[None, :, :]
        + scale_y[:, None, None] * _KUY_UNIT[None, :, :]
        + scale_z[:, None, None] * _KUZ_UNIT[None, :, :]
    )
    rows = np.repeat(conn, 8, axis=1).ravel()
    cols = np.tile(conn, (1, 8)).ravel()
    vals = ke_all.ravel()

    # Exterior Robin convective + linearized radiative boundary on all 6 outer surfaces (exact per-face area!)
    h_rad = 4.0 * mat["emissivity"] * 5.670374e-8 * ((float(ambient_c) + 273.15 + 20.0) ** 3)
    h_conv_side = 6.5
    h_conv_top = 8.0 * (1.0 + 1.8 * min(0.30, float(vent_open_ratio)))
    h_conv_bot = 4.5 * (1.0 + 1.2 * min(0.30, float(vent_open_ratio)))
    h_face = {
        "-x": h_conv_side + h_rad,
        "+x": h_conv_side + h_rad,
        "-y": h_conv_side + h_rad,
        "+y": h_conv_side + h_rad,
        "-z": h_conv_bot + h_rad,
        "+z": h_conv_top + h_rad,
    }

    robin_rows: list[np.ndarray] = []
    robin_cols: list[np.ndarray] = []
    robin_vals: list[np.ndarray] = []
    f_robin = np.zeros(n_nodes, dtype=float)

    e_grid = np.arange(n_elems, dtype=np.int64).reshape(nx, ny, nz)
    m_unit_f = np.array(
        [[4.0, 2.0, 1.0, 2.0], [2.0, 4.0, 2.0, 1.0], [1.0, 2.0, 4.0, 2.0], [2.0, 1.0, 2.0, 4.0]],
        dtype=float,
    ) / 36.0
    face_specs = [
        ("-x", e_grid[0, :, :].ravel(), dy_m, dz_m),
        ("+x", e_grid[-1, :, :].ravel(), dy_m, dz_m),
        ("-y", e_grid[:, 0, :].ravel(), dx_m, dz_m),
        ("+y", e_grid[:, -1, :].ravel(), dx_m, dz_m),
        ("-z", e_grid[:, :, 0].ravel(), dx_m, dy_m),
        ("+z", e_grid[:, :, -1].ravel(), dx_m, dy_m),
    ]
    robin_balance_terms: list[tuple[np.ndarray, np.ndarray]] = []
    for fname, eids, da_arr, db_arr in face_specs:
        loc = _FACE_LOCAL[fname]
        f_nodes = conn[eids][:, loc]  # (nf, 4)
        areas = da_arr[eids] * db_arr[eids]  # (nf,)
        hf = h_face[fname]
        kf_all = (hf * areas)[:, None, None] * m_unit_f[None, :, :]  # (nf, 4, 4)
        ff_all = (0.25 * hf * areas * float(ambient_c))[:, None] * np.ones((1, 4), dtype=float)
        robin_rows.append(np.repeat(f_nodes, 4, axis=1).ravel())
        robin_cols.append(np.tile(f_nodes, (1, 4)).ravel())
        robin_vals.append(kf_all.ravel())
        np.add.at(f_robin, f_nodes.ravel(), ff_all.ravel())
        # Nodal boundary flux weights: sum_j K_f[i,j] = 0.25 * hf * area_face
        robin_balance_terms.append((f_nodes, 0.25 * hf * areas))

    all_r = np.concatenate([rows] + robin_rows)
    all_c = np.concatenate([cols] + robin_cols)
    all_v = np.concatenate([vals] + robin_vals)
    k_global = coo_matrix((all_v, (all_r, all_c)), shape=(n_nodes, n_nodes)).tocsr()

    f_heat = np.zeros(n_nodes, dtype=float)
    nz_e = np.nonzero(elem_power_w > 0.0)[0]
    if len(nz_e) > 0:
        per_node_q = (elem_power_w[nz_e] / 8.0)[:, None]
        np.add.at(f_heat, conn[nz_e].ravel(), np.repeat(per_node_q, 8, axis=1).ravel())

    t_vec = spsolve(k_global, f_heat + f_robin)

    q_in_total = float(np.sum(f_heat))
    q_out_total = 0.0
    for f_nodes, w_face in robin_balance_terms:
        dt_face = t_vec[f_nodes] - float(ambient_c)  # (nf, 4)
        q_out_total += float(np.sum(dt_face * w_face[:, None]))
    energy_res = abs(q_in_total - q_out_total) / max(1e-9, q_in_total)

    shell_nodes = np.unique(conn[mat_id == 5].ravel())
    max_shell_wall_c = float(np.max(t_vec[shell_nodes])) if len(shell_nodes) else float(np.max(t_vec))
    pcb_nodes = np.unique(conn[mat_id == 1].ravel())
    max_pcb_c = float(np.max(t_vec[pcb_nodes])) if len(pcb_nodes) else float(np.max(t_vec))

    comp_temps_c: dict[str, float] = {}
    for des, eids in comp_elem_map.items():
        c_nodes = np.unique(conn[eids].ravel())
        comp_temps_c[des] = round(float(np.max(t_vec[c_nodes])), 2)
    max_temp_c = max(comp_temps_c.values()) if comp_temps_c else round(float(np.max(t_vec)), 2)

    vtu_written = None
    if vtu_out_path is not None:
        vtu_written = str(
            export_vtu_hex8(
                vtu_out_path,
                pts,
                conn,
                point_scalars={"Temperature_C": t_vec},
                cell_scalars={"Material_ID": mat_id, "Conductivity_Kz_W_mK": kz},
            )
        )

    elapsed_s = round(time.perf_counter() - t0, 3)
    return {
        "schema": "shell2eprj.fem_thermal.v1",
        "solver": "Hex8_Q1_BoundaryFitted_Galerkin_SciPy_SPSOLVE",
        "process": proc,
        "elapsed_s": elapsed_s,
        "grid_shape": [nx, ny, nz],
        "node_count": int(n_nodes),
        "element_count": int(n_elems),
        "ambient_c": round(float(ambient_c), 2),
        "heat_in_w": round(q_in_total, 4),
        "heat_out_robin_w": round(q_out_total, 4),
        "energy_balance_residual": float(f"{energy_res:.3e}"),
        "energy_conserved": bool(energy_res < 1e-4),
        "max_temp_c": round(max_temp_c, 2),
        "max_pcb_c": round(max_pcb_c, 2),
        "max_shell_wall_c": round(max_shell_wall_c, 2),
        "hdt_c": float(mat["hdt_c"]),
        "hdt_pass": bool(max_shell_wall_c < float(mat["hdt_c"])),
        "pcb_base_k": base_pcb_k,
        "thermal_via_patches_applied": via_patch_applied,
        "component_temps_c": comp_temps_c,
        "vtu_path": vtu_written,
    }


def run_3d_fem_structural(
    *,
    board_size_mm: tuple[float, float],
    inner_height_mm: float,
    wall_thickness_mm: float,
    process: str = "fdm",
    lid_load_n: float = 30.0,
    rib_height_mm: float = 0.0,
    side_ports_mm: list[dict[str, Any]] | None = None,
    grid_shape: tuple[int, int, int] = (12, 8, 5),
    vtu_out_path: str | Path | None = None,
) -> dict[str, Any]:
    """Solve 3D linear elasticity FEM on exact-wall boundary-fitted hollow enclosure shell under 30 N top-lid load."""
    t0 = time.perf_counter()
    proc = str(process or "fdm").lower().strip()
    mat = FEM_MATERIAL_DB.get(proc, FEM_MATERIAL_DB["fdm"])

    bw, bh = max(12.0, float(board_size_mm[0])), max(12.0, float(board_size_mm[1]))
    wall = max(1.2, float(wall_thickness_mm))
    xy_clr = 0.5
    lx = bw + 2.0 * (wall + xy_clr)
    ly = bh + 2.0 * (wall + xy_clr)
    lz = float(inner_height_mm) + 2.0 * wall
    in_nx, in_ny, in_nz = max(6, int(grid_shape[0])), max(4, int(grid_shape[1])), max(3, int(grid_shape[2]))

    xs, ys, zs = _make_enclosure_knots(lx, ly, lz, wall, None, None, in_nx, in_ny, 1, in_nz - 1, wall_sub=1)
    pts_full, conn_full, centroids, shape_arr, (dx_e, dy_e, dz_e) = _build_tensor_grid(xs, ys, zs)
    nx, ny, nz = int(shape_arr[0]), int(shape_arr[1]), int(shape_arr[2])
    cx, cy, cz = centroids[:, 0], centroids[:, 1], centroids[:, 2]

    # Exact physical wall shell domain!
    active = (
        (cx < wall - 1e-6)
        | (cx > lx - wall + 1e-6)
        | (cy < wall - 1e-6)
        | (cy > ly - wall + 1e-6)
        | (cz < wall - 1e-6)
        | (cz > lz - wall + 1e-6)
    )

    # Punch actual side-port cutouts out of side walls to capture stress concentration around openings
    cutouts_punched = 0
    for op in side_ports_mm or []:
        side = str(op.get("side") or op.get("edge") or "").lower().strip()
        pw = float(op.get("width_mm") or 9.0)
        ph = float(op.get("height_mm") or 3.6)
        z0 = wall + 2.0 + float(op.get("z_min_mm", 1.6))
        z1 = z0 + ph
        anc = op.get("anchor_xy_mm") or [0.5 * bw, 0.5 * bh]
        ax, ay = wall + xy_clr + float(anc[0]), wall + xy_clr + float(anc[1])
        mask_cut = np.zeros_like(active)
        if side in ("left", "w", "-x"):
            mask_cut = (cx < wall) & (np.abs(cy - ay) <= 0.5 * pw) & (cz >= z0) & (cz <= z1)
        elif side in ("right", "e", "+x"):
            mask_cut = (cx > lx - wall) & (np.abs(cy - ay) <= 0.5 * pw) & (cz >= z0) & (cz <= z1)
        elif side in ("front", "bottom", "s", "-y"):
            mask_cut = (cy < wall) & (np.abs(cx - ax) <= 0.5 * pw) & (cz >= z0) & (cz <= z1)
        elif side in ("back", "top", "n", "+y"):
            mask_cut = (cy > ly - wall) & (np.abs(cx - ax) <= 0.5 * pw) & (cz >= z0) & (cz <= z1)
        mask_cut &= (cz > wall) & (cz < lz - wall)
        if np.any(mask_cut):
            active &= ~mask_cut
            cutouts_punched += 1

    # Add 2 internal top-lid stiffening ribs when rib_height_mm >= 0.4 mm
    ribs_added = 0
    if float(rib_height_mm) >= 0.4:
        inner_dz = float(np.median(dz_e[(cz > wall) & (cz < lz - wall)]))
        rh = min(float(inner_height_mm) * 0.45, max(float(rib_height_mm), inner_dz * 0.95))
        if lx >= ly:
            inner_dx = float(np.median(dx_e[(cx > wall) & (cx < lx - wall)]))
            for rx in (0.33 * lx, 0.67 * lx):
                rib_m = (np.abs(cx - rx) <= 0.55 * inner_dx) & (cz >= lz - wall - rh) & (cz < lz - wall)
                if np.any(rib_m):
                    active |= rib_m
                    ribs_added += 1
        else:
            inner_dy = float(np.median(dy_e[(cy > wall) & (cy < ly - wall)]))
            for ry in (0.33 * ly, 0.67 * ly):
                rib_m = (np.abs(cy - ry) <= 0.55 * inner_dy) & (cz >= lz - wall - rh) & (cz < lz - wall)
                if np.any(rib_m):
                    active |= rib_m
                    ribs_added += 1

    pts, conn, active_eids, _ = _compact_active_mesh(pts_full, conn_full, active)
    n_elems = conn.shape[0]
    n_nodes = pts.shape[0]
    n_dof = 3 * n_nodes

    # Cache exact 24x24 Hex8 stiffness matrix by unique rounded (dx, dy, dz) brick dimensions!
    ke_cache: dict[tuple[float, float, float], np.ndarray] = {}
    b_cache: dict[tuple[float, float, float], np.ndarray] = {}
    d_mat = elastic_d_matrix(mat["e_mpa"], mat["nu"])

    dx_a = dx_e[active_eids]
    dy_a = dy_e[active_eids]
    dz_a = dz_e[active_eids]

    e_dofs = np.empty((n_elems, 24), dtype=np.int64)
    e_dofs[:, 0::3] = 3 * conn
    e_dofs[:, 1::3] = 3 * conn + 1
    e_dofs[:, 2::3] = 3 * conn + 2

    ke_list = np.empty((n_elems, 24, 24), dtype=float)
    for i in range(n_elems):
        key = (round(float(dx_a[i]), 4), round(float(dy_a[i]), 4), round(float(dz_a[i]), 4))
        ke_mat = ke_cache.get(key)
        if ke_mat is None:
            ke_mat = hex8_elastic_ke(key[0], key[1], key[2], mat["e_mpa"], mat["nu"])
            ke_cache[key] = ke_mat
            b_cache[key] = d_mat @ hex8_centroid_b_matrix(key[0], key[1], key[2])
        ke_list[i] = ke_mat

    rows = np.repeat(e_dofs, 24, axis=1).ravel()
    cols = np.tile(e_dofs, (1, 24)).ravel()
    k_global = coo_matrix((ke_list.ravel(), (rows, cols)), shape=(n_dof, n_dof)).tocsr()

    # Load vector: -lid_load_n distributed over center 10x10 mm patch on top surface (z == lz)
    f_vec = np.zeros(n_dof, dtype=float)
    top_nodes = np.nonzero(np.abs(pts[:, 2] - lz) < 1e-3)[0]
    med_dx = float(np.median(dx_a))
    med_dy = float(np.median(dy_a))
    patch_nodes = top_nodes[
        (np.abs(pts[top_nodes, 0] - 0.5 * lx) <= max(5.0, med_dx * 0.75))
        & (np.abs(pts[top_nodes, 1] - 0.5 * ly) <= max(5.0, med_dy * 0.75))
    ]
    if len(patch_nodes) == 0:
        d2 = (pts[top_nodes, 0] - 0.5 * lx) ** 2 + (pts[top_nodes, 1] - 0.5 * ly) ** 2
        patch_nodes = np.array([top_nodes[int(np.argmin(d2))]])
    f_vec[3 * patch_nodes + 2] = -float(lid_load_n) / float(len(patch_nodes))

    # Fixed Dirichlet BC on bottom base (z == 0)
    fixed_nodes = np.nonzero(pts[:, 2] < 1e-3)[0]
    fixed_dofs = np.concatenate([3 * fixed_nodes, 3 * fixed_nodes + 1, 3 * fixed_nodes + 2])
    free_mask = np.ones(n_dof, dtype=bool)
    free_mask[fixed_dofs] = False
    free_dofs = np.nonzero(free_mask)[0]

    k_ff = k_global[free_dofs][:, free_dofs]
    f_f = f_vec[free_dofs]
    u_f = spsolve(k_ff, f_f)

    u_vec = np.zeros(n_dof, dtype=float)
    u_vec[free_dofs] = u_f
    eq_res = float(np.linalg.norm(k_ff @ u_f - f_f) / max(1e-12, float(np.linalg.norm(f_f))))

    # Element-centroid Cauchy stress & exact Von Mises stress (MPa)
    u_elems = u_vec[e_dofs]
    stresses = np.empty((n_elems, 6), dtype=float)
    for i in range(n_elems):
        key = (round(float(dx_a[i]), 4), round(float(dy_a[i]), 4), round(float(dz_a[i]), 4))
        stresses[i] = b_cache[key] @ u_elems[i]
    sx, sy, sz_s, txy, tyz, tzx = [stresses[:, i] for i in range(6)]
    vm_mpa = np.sqrt(
        np.maximum(
            0.0,
            0.5 * ((sx - sy) ** 2 + (sy - sz_s) ** 2 + (sz_s - sx) ** 2) + 3.0 * (txy ** 2 + tyz ** 2 + tzx ** 2),
        )
    )

    disp_3d = u_vec.reshape(n_nodes, 3)
    max_defl_mm = float(np.max(np.abs(disp_3d[:, 2])))
    max_vm_mpa = float(np.max(vm_mpa)) if len(vm_mpa) else 0.0
    sf = round(float(mat["yield_mpa"]) / max(1e-3, max_vm_mpa), 3)

    vtu_written = None
    if vtu_out_path is not None:
        vtu_written = str(
            export_vtu_hex8(
                vtu_out_path,
                pts,
                conn,
                point_vectors={"Displacement_mm": disp_3d},
                point_scalars={"Disp_Z_mm": disp_3d[:, 2]},
                cell_scalars={"VonMises_MPa": vm_mpa},
            )
        )

    elapsed_s = round(time.perf_counter() - t0, 3)
    return {
        "schema": "shell2eprj.fem_structural.v1",
        "solver": "Hex8_Q1_BoundaryFitted_3D_LinearElasticity_SciPy_SPSOLVE",
        "process": proc,
        "elapsed_s": elapsed_s,
        "grid_shape": [nx, ny, nz],
        "node_count": int(n_nodes),
        "element_count": int(n_elems),
        "dof_count": int(n_dof),
        "lid_load_n": float(lid_load_n),
        "cutouts_punched": cutouts_punched,
        "ribs_added": ribs_added,
        "equilibrium_residual": float(f"{eq_res:.3e}"),
        "max_deflection_mm": round(max_defl_mm, 4),
        "max_von_mises_mpa": round(max_vm_mpa, 3),
        "yield_strength_mpa": float(mat["yield_mpa"]),
        "safety_factor": sf,
        "vtu_path": vtu_written,
    }


def verify_fem_mesh_convergence(
    *,
    board_size_mm: tuple[float, float],
    inner_height_mm: float,
    wall_thickness_mm: float,
    process: str = "mjf",
    pcb_layers: int = 4,
    heat_sources: list[dict[str, Any]] | None = None,
    thermal_via_patches: list[dict[str, Any]] | None = None,
    vent_open_ratio: float = 0.12,
    tim_pedestal_enabled: bool = False,
) -> dict[str, Any]:
    """Run coarse vs 2x-refined boundary-fitted 3D FEM grids to verify mesh convergence (<5% peak rise delta)."""
    common = dict(
        board_size_mm=board_size_mm,
        inner_height_mm=inner_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        process=process,
        pcb_layers=pcb_layers,
        heat_sources=heat_sources,
        thermal_via_patches=thermal_via_patches,
        vent_open_ratio=vent_open_ratio,
        tim_pedestal_enabled=tim_pedestal_enabled,
    )
    coarse = run_3d_fem_thermal(**common, grid_shape=(14, 10, 5), wall_sub=1)
    fine = run_3d_fem_thermal(**common, grid_shape=(22, 16, 8), wall_sub=2)
    dt_c = max(1.0, coarse["max_temp_c"] - coarse["ambient_c"])
    dt_f = max(1.0, fine["max_temp_c"] - fine["ambient_c"])
    rel_pct = round(abs(dt_f - dt_c) / max(1e-6, dt_f) * 100.0, 2)
    return {
        "schema": "shell2eprj.fem_convergence.v1",
        "coarse_grid": coarse["grid_shape"],
        "fine_grid": fine["grid_shape"],
        "coarse_elements": coarse["element_count"],
        "fine_elements": fine["element_count"],
        "coarse_max_temp_c": coarse["max_temp_c"],
        "fine_max_temp_c": fine["max_temp_c"],
        "peak_rise_delta_pct": rel_pct,
        "converged_within_5pct": bool(rel_pct <= 5.0),
        "coarse_energy_residual": coarse["energy_balance_residual"],
        "fine_energy_residual": fine["energy_balance_residual"],
    }


def run_3d_fem_co_simulation(
    *,
    board_name: str = "board",
    board_size_mm: tuple[float, float] = (65.0, 42.0),
    inner_height_mm: float = 16.0,
    wall_thickness_mm: float = 2.0,
    process: str = "mjf",
    pcb_layers: int = 4,
    ambient_c: float = 25.0,
    heat_sources: list[dict[str, Any]] | None = None,
    thermal_via_patches: list[dict[str, Any]] | None = None,
    side_ports_mm: list[dict[str, Any]] | None = None,
    vent_open_ratio: float = 0.15,
    tim_pedestal_enabled: bool = False,
    rib_height_mm: float = 1.6,
    lid_load_n: float = 30.0,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run full 3D FEM thermal + 3D FEM structural elasticity + mesh convergence + ParaView .vtu export."""
    od = Path(out_dir) if out_dir else None
    if od is not None:
        od.mkdir(parents=True, exist_ok=True)

    th = run_3d_fem_thermal(
        board_size_mm=board_size_mm,
        inner_height_mm=inner_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        process=process,
        pcb_layers=pcb_layers,
        ambient_c=ambient_c,
        heat_sources=heat_sources,
        thermal_via_patches=thermal_via_patches,
        vent_open_ratio=vent_open_ratio,
        tim_pedestal_enabled=tim_pedestal_enabled,
        vtu_out_path=(od / f"{board_name}_{process}_thermal_3d.vtu") if od else None,
    )
    st = run_3d_fem_structural(
        board_size_mm=board_size_mm,
        inner_height_mm=inner_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        process=process,
        lid_load_n=lid_load_n,
        rib_height_mm=rib_height_mm,
        side_ports_mm=side_ports_mm,
        vtu_out_path=(od / f"{board_name}_{process}_structural_3d.vtu") if od else None,
    )

    payload = {
        "schema": "shell2eprj.fem_cosim.v1",
        "board_name": board_name,
        "process": process,
        "thermal_3d_fem": th,
        "structural_3d_fem": st,
        "passed_physics_gates": bool(
            th["energy_conserved"]
            and st["equilibrium_residual"] < 1e-4
        ),
    }
    if od is not None:
        (od / f"{board_name}_{process}_fem_summary.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return payload
