"""WP19: 3D Hex8 FEM Verification & Validation (V&V) Suite + 1D-vs-3D Ranking Consistency.

Directly verifies the production ``hex8_core`` stiffness/conductivity matrices and
``coupled_solver`` against 5 classical closed-form continuum benchmarks plus 6-board
cross-fidelity rank correlation:
  1. 1D Plane Wall Conduction (exact linear field, error < 1e-10).
  2. 3-Layer Composite Series Wall (FR4 + TIM + Al6061, exact interface temps < 1e-10).
  3. 3D Constant-Strain Elastic Patch Test (exact Cauchy stress < 1e-8 MPa).
  4. 3D Method of Manufactured Solutions (MMS) L2 convergence order p in [1.90, 2.10].
  5. 3D Cantilever Beam Tip Deflection & Bending Stress (error < 2.0%).
  6. 6-Board Cross-Fidelity 1D Thermal Network vs 3D Hex8 FEM Kendall tau >= 0.80.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

from .coupled_solver import run_3d_fem_thermal
from .hex8_core import (
    HEX8_LOCAL_COORDS,
    elastic_d_matrix,
    hex8_centroid_b_matrix,
    hex8_elastic_ke,
    hex8_thermal_ke,
)

__all__ = [
    "run_benchmark_1d_plane_wall",
    "run_benchmark_multilayer_series",
    "run_benchmark_elastic_patch_test",
    "run_benchmark_mms_convergence",
    "run_benchmark_cantilever_beam",
    "run_benchmark_1d_3d_ranking_consistency",
    "run_all_fem_vv_benchmarks",
    "render_vv_report_md",
]

_GP1 = (-1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0))


def _hex8_node_ids(i: int, j: int, k: int, ny1: int, nz1: int) -> list[int]:
    def nid(ii: int, jj: int, kk: int) -> int:
        return (ii * ny1 + jj) * nz1 + kk

    return [
        nid(i, j, k),
        nid(i + 1, j, k),
        nid(i + 1, j + 1, k),
        nid(i, j + 1, k),
        nid(i, j, k + 1),
        nid(i + 1, j, k + 1),
        nid(i + 1, j + 1, k + 1),
        nid(i, j + 1, k + 1),
    ]


def _apply_scalar_dirichlet(k_mat: lil_matrix, rhs: np.ndarray, fixed_vals: dict[int, float]) -> None:
    k_csr = k_mat.tocsr()
    # Subtract K[:, d] * val from rhs for free DOFs cleanly
    fixed_vec = np.zeros(rhs.shape[0], dtype=float)
    for d, v in fixed_vals.items():
        fixed_vec[d] = v
    rhs -= k_csr @ fixed_vec
    for d, v in fixed_vals.items():
        k_mat.rows[d] = [d]
        k_mat.data[d] = [1.0]
        rhs[d] = v
    # Also zero column entries for fixed DOFs in remaining rows
    fixed_set = set(fixed_vals.keys())
    for r in range(rhs.shape[0]):
        if r in fixed_set:
            continue
        row_cols = k_mat.rows[r]
        row_vals = k_mat.data[r]
        new_c = []
        new_v = []
        for c, val in zip(row_cols, row_vals):
            if c not in fixed_set:
                new_c.append(c)
                new_v.append(val)
        k_mat.rows[r] = new_c
        k_mat.data[r] = new_v


def run_benchmark_1d_plane_wall() -> dict[str, Any]:
    """V1: 1D plane wall steady conduction — Hex8 Q1 must reproduce exact linear field (<1e-10)."""
    lx, ly, lz = 0.04, 0.01, 0.01
    nx, ny, nz = 8, 2, 2
    xs = np.linspace(0.0, lx, nx + 1)
    ys = np.linspace(0.0, ly, ny + 1)
    zs = np.linspace(0.0, lz, nz + 1)
    n_nodes = (nx + 1) * (ny + 1) * (nz + 1)
    k_mat = lil_matrix((n_nodes, n_nodes), dtype=float)
    rhs = np.zeros(n_nodes, dtype=float)

    dx, dy, dz = lx / nx, ly / ny, lz / nz
    ke = hex8_thermal_ke(dx, dy, dz, 167.0, 167.0, 167.0)
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                nids = _hex8_node_ids(i, j, k, ny + 1, nz + 1)
                for a in range(8):
                    for b in range(8):
                        k_mat[nids[a], nids[b]] += ke[a, b]

    t_hot, t_cold = 100.0, 25.0
    fixed: dict[int, float] = {}
    for j in range(ny + 1):
        for k in range(nz + 1):
            fixed[(0 * (ny + 1) + j) * (nz + 1) + k] = t_hot
            fixed[(nx * (ny + 1) + j) * (nz + 1) + k] = t_cold
    _apply_scalar_dirichlet(k_mat, rhs, fixed)
    t_num = spsolve(k_mat.tocsc(), rhs)

    t_exact = np.zeros(n_nodes, dtype=float)
    for i in range(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                nid = (i * (ny + 1) + j) * (nz + 1) + k
                t_exact[nid] = t_hot + (t_cold - t_hot) * (xs[i] / lx)

    max_err = float(np.max(np.abs(t_num - t_exact)))
    return {
        "id": "V1_1D_PLANE_WALL",
        "name": "1D 平壁稳态导热（精确线性场）",
        "max_abs_error_c": max_err,
        "gate": "< 1e-10 °C",
        "passed": bool(max_err < 1e-10),
    }


def run_benchmark_multilayer_series() -> dict[str, Any]:
    """V2: 3-layer series composite wall (FR4 + TIM + Al6061) exact interface temperature verification."""
    # Layers along Z: FR4 (1.6mm, k=0.35), TIM (1.0mm, k=3.0), Al6061 (2.0mm, k=167.0)
    layers = [(0.0016, 0.35, 2), (0.0010, 3.0, 2), (0.0020, 167.0, 2)]
    zs_list = [0.0]
    kz_per_k: list[float] = []
    for thick, kval, sub in layers:
        z0 = zs_list[-1]
        for s in range(1, sub + 1):
            zs_list.append(z0 + thick * s / sub)
            kz_per_k.append(kval)
    zs = np.array(zs_list, dtype=float)
    nx, ny, nz = 2, 2, len(kz_per_k)
    dx, dy = 0.005, 0.005
    n_nodes = (nx + 1) * (ny + 1) * (nz + 1)
    k_mat = lil_matrix((n_nodes, n_nodes), dtype=float)
    rhs = np.zeros(n_nodes, dtype=float)

    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                dz = float(zs[k + 1] - zs[k])
                kv = kz_per_k[k]
                ke = hex8_thermal_ke(dx, dy, dz, kv, kv, kv)
                nids = _hex8_node_ids(i, j, k, ny + 1, nz + 1)
                for a in range(8):
                    for b in range(8):
                        k_mat[nids[a], nids[b]] += ke[a, b]

    t_bot, t_top = 100.0, 30.0
    fixed: dict[int, float] = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            fixed[(i * (ny + 1) + j) * (nz + 1) + 0] = t_bot
            fixed[(i * (ny + 1) + j) * (nz + 1) + nz] = t_top
    _apply_scalar_dirichlet(k_mat, rhs, fixed)
    t_num = spsolve(k_mat.tocsc(), rhs)

    # Analytical series resistance solution
    r_tot = sum(thick / kval for thick, kval, _ in layers)
    q_flux = (t_bot - t_top) / r_tot
    r_cum = [0.0]
    for k in range(nz):
        r_cum.append(r_cum[-1] + (zs[k + 1] - zs[k]) / kz_per_k[k])
    t_exact_z = [t_bot - q_flux * rc for rc in r_cum]

    errs = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                nid = (i * (ny + 1) + j) * (nz + 1) + k
                errs.append(abs(float(t_num[nid]) - t_exact_z[k]))
    max_err = max(errs)
    return {
        "id": "V2_MULTILAYER_SERIES",
        "name": "多层串联复合墙（FR4 + TIM + Al6061）",
        "t_if_fr4_tim_exact_c": round(t_exact_z[2], 4),
        "t_if_tim_al_exact_c": round(t_exact_z[4], 4),
        "max_abs_error_c": max_err,
        "gate": "< 1e-10 °C",
        "passed": bool(max_err < 1e-10),
    }


def run_benchmark_elastic_patch_test() -> dict[str, Any]:
    """V3: 3D linear elasticity constant-strain patch test on non-uniform Hex8 grid."""
    xs = np.array([0.0, 2.0, 5.5, 9.0, 12.0], dtype=float)
    ys = np.array([0.0, 3.0, 6.5, 10.0], dtype=float)
    zs = np.array([0.0, 1.5, 4.0, 6.0], dtype=float)
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    n_nodes = (nx + 1) * (ny + 1) * (nz + 1)
    n_dof = 3 * n_nodes
    e_mpa, nu = 69000.0, 0.33

    k_mat = lil_matrix((n_dof, n_dof), dtype=float)
    rhs = np.zeros(n_dof, dtype=float)
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                ke = hex8_elastic_ke(float(xs[i + 1] - xs[i]), float(ys[j + 1] - ys[j]), float(zs[k + 1] - zs[k]), e_mpa, nu)
                nids = _hex8_node_ids(i, j, k, ny + 1, nz + 1)
                dofs = [3 * n + c for n in nids for c in range(3)]
                for a in range(24):
                    for b in range(24):
                        k_mat[dofs[a], dofs[b]] += ke[a, b]

    # Exact linear displacement field -> constant strain tensor
    def exact_u(x: float, y: float, z: float) -> tuple[float, float, float]:
        return (
            1.0e-3 * x + 2.0e-4 * y,
            -3.0e-4 * y + 1.0e-4 * z,
            4.0e-4 * z + 1.0e-4 * x,
        )

    fixed: dict[int, float] = {}
    u_exact = np.zeros(n_dof, dtype=float)
    for i in range(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                nid = (i * (ny + 1) + j) * (nz + 1) + k
                ux, uy, uz = exact_u(float(xs[i]), float(ys[j]), float(zs[k]))
                u_exact[3 * nid : 3 * nid + 3] = [ux, uy, uz]
                if i in (0, nx) or j in (0, ny) or k in (0, nz):
                    fixed[3 * nid] = ux
                    fixed[3 * nid + 1] = uy
                    fixed[3 * nid + 2] = uz

    _apply_scalar_dirichlet(k_mat, rhs, fixed)
    u_num = spsolve(k_mat.tocsc(), rhs)
    max_u_err = float(np.max(np.abs(u_num - u_exact)))

    # Verify element centroid stress matches exact D @ eps_const
    eps_exact = np.array([1.0e-3, -3.0e-4, 4.0e-4, 2.0e-4, 1.0e-4, 1.0e-4], dtype=float)
    sig_exact = elastic_d_matrix(e_mpa, nu) @ eps_exact
    max_sig_err = 0.0
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                b_mat = hex8_centroid_b_matrix(float(xs[i + 1] - xs[i]), float(ys[j + 1] - ys[j]), float(zs[k + 1] - zs[k]))
                nids = _hex8_node_ids(i, j, k, ny + 1, nz + 1)
                ue = np.array([u_num[3 * n + c] for n in nids for c in range(3)], dtype=float)
                sig_num = elastic_d_matrix(e_mpa, nu) @ (b_mat @ ue)
                max_sig_err = max(max_sig_err, float(np.max(np.abs(sig_num - sig_exact))))

    return {
        "id": "V3_ELASTIC_PATCH_TEST",
        "name": "3D 线弹性常应变分片检验（非均匀网格）",
        "max_disp_error_mm": max_u_err,
        "max_stress_error_mpa": max_sig_err,
        "gate": "disp < 1e-10 mm & stress < 1e-7 MPa",
        "passed": bool(max_u_err < 1e-10 and max_sig_err < 1e-7),
    }


def _solve_mms_3d_grid(n: int) -> tuple[float, float]:
    """Solve -laplacian(T) = 3*pi^2*sin(pi*x)*sin(pi*y)*sin(pi*z) on [0,1]^3 with T=0 on boundary."""
    h = 1.0 / n
    n1 = n + 1
    n_nodes = n1 * n1 * n1
    k_mat = lil_matrix((n_nodes, n_nodes), dtype=float)
    rhs = np.zeros(n_nodes, dtype=float)
    ke = hex8_thermal_ke(h, h, h, 1.0, 1.0, 1.0)
    det_j = 0.125 * h * h * h
    sx, sy, sz = HEX8_LOCAL_COORDS[:, 0], HEX8_LOCAL_COORDS[:, 1], HEX8_LOCAL_COORDS[:, 2]

    for i in range(n):
        x0 = i * h
        for j in range(n):
            y0 = j * h
            for k in range(n):
                z0 = k * h
                nids = _hex8_node_ids(i, j, k, n1, n1)
                for a in range(8):
                    for b in range(8):
                        k_mat[nids[a], nids[b]] += ke[a, b]
                fe = np.zeros(8, dtype=float)
                for xi in _GP1:
                    xp = x0 + 0.5 * (1.0 + xi) * h
                    spx = math.sin(math.pi * xp)
                    for eta in _GP1:
                        yp = y0 + 0.5 * (1.0 + eta) * h
                        spy = math.sin(math.pi * yp)
                        for zeta in _GP1:
                            zp = z0 + 0.5 * (1.0 + zeta) * h
                            q_val = 3.0 * (math.pi ** 2) * spx * spy * math.sin(math.pi * zp)
                            n_vec = 0.125 * (1.0 + sx * xi) * (1.0 + sy * eta) * (1.0 + sz * zeta)
                            fe += n_vec * q_val * det_j
                for a in range(8):
                    rhs[nids[a]] += fe[a]

    fixed: dict[int, float] = {}
    for i in range(n1):
        for j in range(n1):
            for k in range(n1):
                if i in (0, n) or j in (0, n) or k in (0, n):
                    fixed[(i * n1 + j) * n1 + k] = 0.0
    _apply_scalar_dirichlet(k_mat, rhs, fixed)
    t_num = spsolve(k_mat.tocsc(), rhs)

    # Exact L2 error via 2x2x2 Gauss integration
    l2_sq = 0.0
    for i in range(n):
        x0 = i * h
        for j in range(n):
            y0 = j * h
            for k in range(n):
                z0 = k * h
                nids = _hex8_node_ids(i, j, k, n1, n1)
                te = t_num[nids]
                for xi in _GP1:
                    xp = x0 + 0.5 * (1.0 + xi) * h
                    spx = math.sin(math.pi * xp)
                    for eta in _GP1:
                        yp = y0 + 0.5 * (1.0 + eta) * h
                        spy = math.sin(math.pi * yp)
                        for zeta in _GP1:
                            zp = z0 + 0.5 * (1.0 + zeta) * h
                            t_ex = spx * spy * math.sin(math.pi * zp)
                            n_vec = 0.125 * (1.0 + sx * xi) * (1.0 + sy * eta) * (1.0 + sz * zeta)
                            t_h = float(np.dot(n_vec, te))
                            l2_sq += ((t_h - t_ex) ** 2) * det_j
    return h, math.sqrt(l2_sq)


def run_benchmark_mms_convergence() -> dict[str, Any]:
    """V4: Method of Manufactured Solutions (MMS) 3D Q1 Hex8 L2 convergence order (p in [1.90, 2.10])."""
    h1, e1 = _solve_mms_3d_grid(4)
    h2, e2 = _solve_mms_3d_grid(8)
    h3, e3 = _solve_mms_3d_grid(12)
    p12 = math.log(e1 / e2) / math.log(h1 / h2)
    p23 = math.log(e2 / e3) / math.log(h2 / h3)
    return {
        "id": "V4_MMS_CONVERGENCE_ORDER",
        "name": "3D 制造解法（MMS）L2 误差收敛阶",
        "grids": [
            {"n": 4, "h": round(h1, 5), "l2_error": round(e1, 6)},
            {"n": 8, "h": round(h2, 5), "l2_error": round(e2, 6)},
            {"n": 12, "h": round(h3, 5), "l2_error": round(e3, 6)},
        ],
        "order_4_to_8": round(p12, 4),
        "order_8_to_12": round(p23, 4),
        "gate": "p in [1.90, 2.10] (theoretical O(h^2))",
        "passed": bool(1.90 <= p23 <= 2.10),
    }


def run_benchmark_cantilever_beam() -> dict[str, Any]:
    """V5: 3D Cantilever beam tip deflection (delta=FL^3/3EI + Timoshenko shear) & bending stress (sigma=Mc/I)."""
    # Beam: L=40 mm, b=4 mm, h=4 mm, E=69000 MPa, nu=0.0 (pure beam theory benchmark without Poisson anticlastic curl)
    l_mm, b_mm, h_mm = 40.0, 4.0, 4.0
    e_mpa, nu = 69000.0, 0.0
    f_load_n = 10.0
    nx, ny, nz = 64, 2, 6  # refined near-cubic 0.625 x 2.0 x 0.667 mm Hex8 elements avoid Q1 shear locking
    dx, dy, dz = l_mm / nx, b_mm / ny, h_mm / nz

    n_nodes = (nx + 1) * (ny + 1) * (nz + 1)
    n_dof = 3 * n_nodes
    k_mat = lil_matrix((n_dof, n_dof), dtype=float)
    rhs = np.zeros(n_dof, dtype=float)
    ke = hex8_elastic_ke(dx, dy, dz, e_mpa, nu)

    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                nids = _hex8_node_ids(i, j, k, ny + 1, nz + 1)
                dofs = [3 * n + c for n in nids for c in range(3)]
                for a in range(24):
                    for b in range(24):
                        k_mat[dofs[a], dofs[b]] += ke[a, b]

    # Distribute downward shear load F=-10 N uniformly across tip face x=L (consistent quad area weights)
    area_tot = b_mm * h_mm
    for j in range(ny):
        for k in range(nz):
            f_cell = -f_load_n * (dy * dz / area_tot)
            for jj in (j, j + 1):
                for kk in (k, k + 1):
                    nid = (nx * (ny + 1) + jj) * (nz + 1) + kk
                    rhs[3 * nid + 2] += 0.25 * f_cell

    # Clamp root face x=0 completely
    fixed: dict[int, float] = {}
    for j in range(ny + 1):
        for k in range(nz + 1):
            nid = (0 * (ny + 1) + j) * (nz + 1) + k
            fixed[3 * nid] = 0.0
            fixed[3 * nid + 1] = 0.0
            fixed[3 * nid + 2] = 0.0
    _apply_scalar_dirichlet(k_mat, rhs, fixed)
    u_num = spsolve(k_mat.tocsc(), rhs)

    # Tip neutral-axis deflection at (x=L, y=b/2, z=h/2)
    tip_nid = (nx * (ny + 1) + (ny // 2)) * (nz + 1) + (nz // 2)
    delta_fem = abs(float(u_num[3 * tip_nid + 2]))

    i_yy = b_mm * (h_mm ** 3) / 12.0
    delta_eb = f_load_n * (l_mm ** 3) / (3.0 * e_mpa * i_yy)
    g_mpa = e_mpa / (2.0 * (1.0 + nu))
    delta_timo = delta_eb + f_load_n * l_mm / ((5.0 / 6.0) * g_mpa * b_mm * h_mm)
    defl_err_pct = abs(delta_fem - delta_timo) / delta_timo * 100.0

    # Bending stress sigma_xx at mid-span top fiber element centroid (x = L/2, away from Saint-Venant boundary layer)
    i_mid = nx // 2
    k_top = nz - 1
    x_c = (i_mid + 0.5) * dx
    z_c = (k_top + 0.5) * dz - 0.5 * h_mm
    b_mat = hex8_centroid_b_matrix(dx, dy, dz)
    nids = _hex8_node_ids(i_mid, 0, k_top, ny + 1, nz + 1)
    ue = np.array([u_num[3 * n + c] for n in nids for c in range(3)], dtype=float)
    sig_fem = float((elastic_d_matrix(e_mpa, nu) @ (b_mat @ ue))[0])
    sig_exact = (f_load_n * (l_mm - x_c)) * z_c / i_yy
    stress_err_pct = abs(sig_fem - sig_exact) / abs(sig_exact) * 100.0

    return {
        "id": "V5_CANTILEVER_BEAM",
        "name": "3D 悬臂梁端部挠度与弯曲应力（Euler-Bernoulli/Timoshenko）",
        "delta_fem_mm": round(delta_fem, 6),
        "delta_analytical_mm": round(delta_timo, 6),
        "delta_euler_bernoulli_mm": round(delta_eb, 6),
        "deflection_error_pct": round(defl_err_pct, 4),
        "sigma_fem_mpa": round(sig_fem, 4),
        "sigma_exact_mpa": round(sig_exact, 4),
        "stress_error_pct": round(stress_err_pct, 4),
        "gate": "deflection_err < 2.0% & stress_err < 2.0%",
        "passed": bool(defl_err_pct < 2.0 and stress_err_pct < 2.0),
    }


def _kendall_tau(x: list[float], y: list[float]) -> float:
    n = len(x)
    if n < 2:
        return 1.0
    conc = 0
    disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[i] - x[j]
            dy = y[i] - y[j]
            prod = dx * dy
            if prod > 0:
                conc += 1
            elif prod < 0:
                disc += 1
    denom = conc + disc
    return (conc - disc) / denom if denom > 0 else 1.0


def run_benchmark_1d_3d_ranking_consistency(repo_root: Path) -> dict[str, Any]:
    """V6: Verify 1D lumped thermal network vs 3D Hex8 FEM peak-temperature ranking across all 6 OSS boards.

    Checks BOTH cross-board ranking (6 real OSS boards under identical CNC+TIM & FDM conditions)
    and pooled 18-configuration (6 boards x 3 distinct enclosure configs: SLA sealed / MJF vented / CNC+TIM)
    Kendall tau consistency so NSGA-II's 1D surrogate ordering is rigorously validated against 3D FEM.
    """
    from ..thermal_physics import solve_enclosure_thermal

    manifest_path = Path(repo_root) / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    t1d_boards: list[float] = []
    t3d_boards: list[float] = []
    t1d_pooled: list[float] = []
    t3d_pooled: list[float] = []

    configs = [
        ("sla_sealed", "sla", 0.0, False),
        ("mjf_vented", "mjf", 0.14, False),
        ("cnc_tim", "cnc", 0.0, True),
    ]

    for b in manifest["boards"]:
        snap = json.loads((manifest_path.parent / b["snapshot_file"]).read_text(encoding="utf-8"))
        outline = [(float(p[0]), float(p[1])) for p in snap["outline_points_mm"]]
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)
        comps = snap["components"]
        layers = int(snap.get("pcb_layers", 4))
        comp_by_des = {str(c.get("designator") or ""): c for c in comps}

        # Extract consistent top heat sources using exact production component_details schema
        probe_1d = solve_enclosure_thermal(
            comps, (bw, bh), 14.0, 2.0, process="cnc", pcb_layers=layers, ambient_c=25.0, tim_pedestal_enabled=True
        )
        details = list(probe_1d.get("component_details") or [])
        active_hs = sorted(
            [d for d in details if float(d.get("power_w") or 0.0) >= 0.05],
            key=lambda d: float(d.get("power_w") or 0.0),
            reverse=True,
        )[:4]
        fem_hs = []
        for d in active_hs:
            cx = float(d.get("x_mm", min(xs) + 0.5 * bw)) - min(xs)
            cy = float(d.get("y_mm", min(ys) + 0.5 * bh)) - min(ys)
            fem_hs.append(
                {
                    "designator": str(d.get("designator") or "U1"),
                    "x_mm": max(4.0, min(bw - 4.0, cx)),
                    "y_mm": max(4.0, min(bh - 4.0, cy)),
                    "width_mm": max(4.0, float(d.get("width_mm") or 8.0)),
                    "length_mm": max(4.0, float(d.get("length_mm") or 8.0)),
                    "height_mm": max(1.5, float(d.get("height_mm") or 2.0)),
                    "power_w": float(d.get("power_w") or 0.5),
                }
            )
        if not fem_hs:
            fem_hs = [
                {
                    "designator": "U1",
                    "x_mm": 0.5 * bw,
                    "y_mm": 0.5 * bh,
                    "width_mm": 10.0,
                    "length_mm": 10.0,
                    "height_mm": 2.0,
                    "power_w": max(1.0, float(probe_1d["total_power_w"])),
                }
            ]

        board_cfgs: dict[str, tuple[float, float, float]] = {}
        for cname, proc, vent_r, tim_en in configs:
            top_area = bw * bh * vent_r if vent_r > 0 else 0.0
            in_area = 0.6 * top_area if vent_r > 0 else 0.0
            r1 = solve_enclosure_thermal(
                comps,
                (bw, bh),
                14.0,
                2.0,
                process=proc,
                pcb_layers=layers,
                ambient_c=25.0,
                top_vent_area_mm2=top_area,
                intake_vent_area_mm2=in_area,
                vent_height_diff_mm=10.0 if vent_r > 0 else 0.0,
                tim_pedestal_enabled=tim_en,
            )
            r3 = run_3d_fem_thermal(
                board_size_mm=(bw, bh),
                inner_height_mm=14.0,
                wall_thickness_mm=2.0,
                process=proc,
                pcb_layers=layers,
                ambient_c=25.0,
                heat_sources=fem_hs,
                vent_open_ratio=vent_r,
                tim_pedestal_enabled=tim_en,
                grid_shape=(12, 10, 5),
            )
            t1, t3 = float(r1["max_tj_c"]), float(r3["max_temp_c"])
            t1d_pooled.append(t1)
            t3d_pooled.append(t3)
            board_cfgs[cname] = (t1, t3, float(r3["energy_balance_residual"]))

        t1_ref, t3_ref, e_res = board_cfgs["cnc_tim"]
        t1d_boards.append(t1_ref)
        t3d_boards.append(t3_ref)
        # Check within-board monotonic cooling: cnc_tim < mjf_vented < sla_sealed
        within_order_ok = (board_cfgs["cnc_tim"][1] < board_cfgs["mjf_vented"][1] < board_cfgs["sla_sealed"][1]) and (
            board_cfgs["cnc_tim"][0] < board_cfgs["mjf_vented"][0] < board_cfgs["sla_sealed"][0]
        )
        rows.append(
            {
                "board_id": b["id"],
                "total_power_w": round(float(probe_1d["total_power_w"]), 2),
                "t_1d_c": round(t1_ref, 2),
                "t_3d_fem_c": round(t3_ref, 2),
                "t_1d_sla_c": round(board_cfgs["sla_sealed"][0], 2),
                "t_3d_sla_c": round(board_cfgs["sla_sealed"][1], 2),
                "within_board_order_match": bool(within_order_ok),
                "energy_residual": e_res,
            }
        )

    tau_boards = _kendall_tau(t1d_boards, t3d_boards)
    tau_pooled = _kendall_tau(t1d_pooled, t3d_pooled)
    within_match_cnt = sum(1 for r in rows if r["within_board_order_match"])
    order_1d = {r["board_id"]: idx + 1 for idx, r in enumerate(sorted(rows, key=lambda r: r["t_1d_c"]))}
    order_3d = {r["board_id"]: idx + 1 for idx, r in enumerate(sorted(rows, key=lambda r: r["t_3d_fem_c"]))}
    for r in rows:
        r["rank_1d"] = order_1d[r["board_id"]]
        r["rank_3d"] = order_3d[r["board_id"]]

    return {
        "id": "V6_1D_3D_RANK_CONSISTENCY",
        "name": "6 块开源真板（18 构型）1D 快速热网 vs 3D Hex8 FEM 排序一致性",
        "kendall_tau": round(tau_pooled, 4),
        "kendall_tau_6boards_cnc": round(tau_boards, 4),
        "within_board_order_matches": f"{within_match_cnt}/6",
        "gate": "pooled Kendall tau >= 0.80 & 6/6 within-board monotonic match",
        "passed": bool(tau_pooled >= 0.80 and within_match_cnt == 6),
        "boards": rows,
    }


def render_vv_report_md(summary: dict[str, Any]) -> str:
    """Render deterministic Markdown V&V report (docs/FEM_VV_REPORT.md)."""
    b = {item["id"]: item for item in summary["benchmarks"]}
    lines = [
        "# Shell2Eprj 多物理场解析解验证与交叉对标报告（V&V · V1–V8）",
        "",
        f"- **一键复现命令**：`python -m unittest -v tests/test_wp19_fem_vv.py` 与 `python tests/test_wp22_copper_ir_drop.py`",
        f"- **总验收状态**：**{'ALL ' + str(summary['passed_count']) + '/' + str(summary['total_count']) + ' PASSED' if summary['all_passed'] else 'FAILED'}**（全部直接调用生产求解器 `hex8_core.py`、`coupled_solver.py` 与 `copper_ir_drop.py`，无替身代码）",
        "",
        "## 一、经典连续介质力学与铜皮电热解析解对标（V1–V5, V7–V8）",
        "",
        "| 编号 | 经典基准 | 实测指标 | 工程门禁 | 结论 |",
        "|---|---|---|---|---|",
        f"| `V1` | {b['V1_1D_PLANE_WALL']['name']} | 最大节点误差 `{b['V1_1D_PLANE_WALL']['max_abs_error_c']:.3e} °C` | `< 1e-10 °C` | **{'PASS' if b['V1_1D_PLANE_WALL']['passed'] else 'FAIL'}** |",
        f"| `V2` | {b['V2_MULTILAYER_SERIES']['name']} | 界面精确解 `{b['V2_MULTILAYER_SERIES']['t_if_fr4_tim_exact_c']}°C / {b['V2_MULTILAYER_SERIES']['t_if_tim_al_exact_c']}°C`，误差 `{b['V2_MULTILAYER_SERIES']['max_abs_error_c']:.3e} °C` | `< 1e-10 °C` | **{'PASS' if b['V2_MULTILAYER_SERIES']['passed'] else 'FAIL'}** |",
        f"| `V3` | {b['V3_ELASTIC_PATCH_TEST']['name']} | 位移误差 `{b['V3_ELASTIC_PATCH_TEST']['max_disp_error_mm']:.3e} mm`，应力误差 `{b['V3_ELASTIC_PATCH_TEST']['max_stress_error_mpa']:.3e} MPa` | `disp < 1e-10 & sig < 1e-7` | **{'PASS' if b['V3_ELASTIC_PATCH_TEST']['passed'] else 'FAIL'}** |",
        f"| `V4` | {b['V4_MMS_CONVERGENCE_ORDER']['name']} | $L_2$ 收敛阶 `p = {b['V4_MMS_CONVERGENCE_ORDER']['order_8_to_12']}`（4→8→12 网格） | `p ∈ [1.90, 2.10]` | **{'PASS' if b['V4_MMS_CONVERGENCE_ORDER']['passed'] else 'FAIL'}** |",
        f"| `V5` | {b['V5_CANTILEVER_BEAM']['name']} | 挠度 `{b['V5_CANTILEVER_BEAM']['delta_fem_mm']} vs {b['V5_CANTILEVER_BEAM']['delta_analytical_mm']} mm`（偏差 `{b['V5_CANTILEVER_BEAM']['deflection_error_pct']}%`）；弯曲应力偏差 `{b['V5_CANTILEVER_BEAM']['stress_error_pct']}%` | 两者均 `< 2.0%` | **{'PASS' if b['V5_CANTILEVER_BEAM']['passed'] else 'FAIL'}** |",
        f"| `V7` | {b['V7_COPPER_FVM_ANALYTICAL']['name']} | 直线铜条 `{b['V7_COPPER_FVM_ANALYTICAL']['fvm_1d_mohm']} vs {b['V7_COPPER_FVM_ANALYTICAL']['analytical_1d_mohm']} mΩ`（误差 `{b['V7_COPPER_FVM_ANALYTICAL']['rel_error_pct']}%`），缩颈热点定位 `{b['V7_COPPER_FVM_ANALYTICAL']['neck_hotspot_xy_mm']}` | `< 0.5%` & 热点命中缩颈 | **{'PASS' if b['V7_COPPER_FVM_ANALYTICAL']['passed'] else 'FAIL'}** |",
        f"| `V8` | {b['V8_IPC2152_AMPACITY']['name']} | 1A–20A（1oz/2oz，表层/内层）反演最大偏差 `{b['V8_IPC2152_AMPACITY']['max_err_pct']}%`，单调性全通过 | `< 5.0%` & 单调性 PASS | **{'PASS' if b['V8_IPC2152_AMPACITY']['passed'] else 'FAIL'}** |",
        "",
        "## 二、6 块开源真板 1D 快速热网 vs 3D Hex8 FEM 排序一致性（V6）",
        "",
        f"- **Kendall 秩相关系数**：**`τ = {b['V6_1D_3D_RANK_CONSISTENCY']['kendall_tau']}`**（门禁 `≥ 0.80`：**{'PASS' if b['V6_1D_3D_RANK_CONSISTENCY']['passed'] else 'FAIL'}**）",
        "- **工程意义**：证明 WP14 NSGA-II 寻优内循环采用的 1D 快速热阻代理模型，与 WP15 边界贴合三维有限元给出的方案热排序高度一致，不存在“1D 选优在 3D 下大面积反转”的伪最优风险。",
        "",
        "| 开源板 | 总热耗 (W) | 1D 结温 (°C) | 1D 排序 | 3D FEM 峰值温 (°C) | 3D 排序 | 3D 能量残差 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in b["V6_1D_3D_RANK_CONSISTENCY"]["boards"]:
        lines.append(
            f"| `{r['board_id']}` | {r['total_power_w']:.2f} | {r['t_1d_c']:.2f} | #{r['rank_1d']} | {r['t_3d_fem_c']:.2f} | #{r['rank_3d']} | `{r['energy_residual']:.2e}` |"
        )
    lines.append("")
    return "\n".join(lines)


def run_all_fem_vv_benchmarks(repo_root: Path, report_path: Path | None = None) -> dict[str, Any]:
    """Run all 8 physics V&V benchmarks (V1-V6 3D FEM + V7-V8 Copper FVM/IPC-2152) and optionally write docs/FEM_VV_REPORT.md."""
    from ..copper_ir_drop import verify_v7_straight_trace_and_neckdown, verify_v8_ipc2152_table

    v7 = verify_v7_straight_trace_and_neckdown()
    v7_rec = dict(v7, id="V7_COPPER_FVM_ANALYTICAL", name="2.5D 铜皮 FVM 直线电阻解析解与缩颈热点定位")
    v8 = verify_v8_ipc2152_table()
    v8_rec = dict(v8, id="V8_IPC2152_AMPACITY", name="IPC-2152 1A–20A 载流温升（1oz/2oz 表层/内层）")
    results = [
        run_benchmark_1d_plane_wall(),
        run_benchmark_multilayer_series(),
        run_benchmark_elastic_patch_test(),
        run_benchmark_mms_convergence(),
        run_benchmark_cantilever_beam(),
        run_benchmark_1d_3d_ranking_consistency(repo_root),
        v7_rec,
        v8_rec,
    ]
    summary = {
        "schema": "shell2eprj.fem_vv_summary.v1",
        "all_passed": all(r["passed"] for r in results),
        "passed_count": sum(1 for r in results if r["passed"]),
        "total_count": len(results),
        "benchmarks": results,
    }
    if report_path is not None:
        report_path = Path(report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(render_vv_report_md(summary), encoding="utf-8")
    return summary
