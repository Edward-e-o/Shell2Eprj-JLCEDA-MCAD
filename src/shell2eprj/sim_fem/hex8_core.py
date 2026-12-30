"""Exact 8-node isoparametric hexahedral finite element (Q1 Hex8) math & VTK XML (.vtu) exporter.

Conventions (VTK_HEXAHEDRON, cell type 12):
  Local node order in reference cube [-1, 1]^3:
    0: (-1, -1, -1)   4: (-1, -1, +1)
    1: (+1, -1, -1)   5: (+1, -1, +1)
    2: (+1, +1, -1)   6: (+1, +1, +1)
    3: (-1, +1, -1)   7: (-1, +1, +1)
  All stiffness / conductivity / Robin boundary matrices are integrated exactly using 2x2x2
  (or 2x2 surface) Gauss-Legendre quadrature.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "HEX8_LOCAL_COORDS",
    "hex8_thermal_ke",
    "quad4_robin_ke_fe",
    "hex8_elastic_ke",
    "hex8_centroid_b_matrix",
    "elastic_d_matrix",
    "export_vtu_hex8",
]

HEX8_LOCAL_COORDS = np.array(
    [
        [-1.0, -1.0, -1.0],
        [+1.0, -1.0, -1.0],
        [+1.0, +1.0, -1.0],
        [-1.0, +1.0, -1.0],
        [-1.0, -1.0, +1.0],
        [+1.0, -1.0, +1.0],
        [+1.0, +1.0, +1.0],
        [-1.0, +1.0, +1.0],
    ],
    dtype=float,
)

_GP1 = (-1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0))


def _hex8_grad_n(xi: float, eta: float, zeta: float, dx: float, dy: float, dz: float) -> np.ndarray:
    """Return physical shape-function gradient matrix B_th of shape (3, 8) for rectangular brick (dx, dy, dz)."""
    sx = HEX8_LOCAL_COORDS[:, 0]
    sy = HEX8_LOCAL_COORDS[:, 1]
    sz = HEX8_LOCAL_COORDS[:, 2]
    dN_dxi = 0.125 * sx * (1.0 + sy * eta) * (1.0 + sz * zeta)
    dN_deta = 0.125 * sy * (1.0 + sx * xi) * (1.0 + sz * zeta)
    dN_dzeta = 0.125 * sz * (1.0 + sx * xi) * (1.0 + sy * eta)
    # Physical Jacobian for brick [0, dx]x[0, dy]x[0, dz] is diag(dx/2, dy/2, dz/2)
    return np.vstack((dN_dxi * (2.0 / dx), dN_deta * (2.0 / dy), dN_dzeta * (2.0 / dz)))


def hex8_thermal_ke(dx: float, dy: float, dz: float, kx: float, ky: float, kz: float) -> np.ndarray:
    """Exact 8x8 anisotropic thermal conductivity matrix (W/K) for a rectangular Hex8 element (dx, dy, dz in meters)."""
    det_j = 0.125 * dx * dy * dz
    k_diag = np.diag([float(kx), float(ky), float(kz)])
    ke = np.zeros((8, 8), dtype=float)
    for xi in _GP1:
        for eta in _GP1:
            for zeta in _GP1:
                b = _hex8_grad_n(xi, eta, zeta, dx, dy, dz)
                ke += (b.T @ k_diag @ b) * det_j
    return ke


def quad4_robin_ke_fe(da: float, db: float, h_eff: float, t_amb: float) -> tuple[np.ndarray, np.ndarray]:
    """Exact 4x4 consistent Robin convection matrix (W/K) and load vector (W) on a rectangular Quad4 face (m^2)."""
    area = float(da) * float(db)
    # Exact integral of N_i * N_j over [-1, 1]^2 is (area / 36) * [[4,2,1,2],[2,4,2,1],[1,2,4,2],[2,1,2,4]]
    m_unit = np.array(
        [
            [4.0, 2.0, 1.0, 2.0],
            [2.0, 4.0, 2.0, 1.0],
            [1.0, 2.0, 4.0, 2.0],
            [2.0, 1.0, 2.0, 4.0],
        ],
        dtype=float,
    )
    ke = (float(h_eff) * area / 36.0) * m_unit
    fe = np.full(4, 0.25 * float(h_eff) * area * float(t_amb), dtype=float)
    return ke, fe


def elastic_d_matrix(e_mpa: float, nu: float = 0.33) -> np.ndarray:
    """3D isotropic linear elasticity constitutive matrix D (6x6, in MPa = N/mm^2)."""
    e = float(e_mpa)
    v = float(nu)
    c = e / ((1.0 + v) * (1.0 - 2.0 * v))
    g = e / (2.0 * (1.0 + v))
    d = np.zeros((6, 6), dtype=float)
    d[0:3, 0:3] = c * v
    d[0, 0] = d[1, 1] = d[2, 2] = c * (1.0 - v)
    d[3, 3] = d[4, 4] = d[5, 5] = g
    return d


def _hex8_strain_b(xi: float, eta: float, zeta: float, dx: float, dy: float, dz: float) -> np.ndarray:
    """Return 3D strain-displacement matrix B (6, 24) for node DOFs [u0,v0,w0, ..., u7,v7,w7]."""
    g = _hex8_grad_n(xi, eta, zeta, dx, dy, dz)  # (3, 8)
    b = np.zeros((6, 24), dtype=float)
    for a in range(8):
        nx, ny, nz = g[0, a], g[1, a], g[2, a]
        c = 3 * a
        b[0, c] = nx
        b[1, c + 1] = ny
        b[2, c + 2] = nz
        b[3, c] = ny
        b[3, c + 1] = nx
        b[4, c + 1] = nz
        b[4, c + 2] = ny
        b[5, c] = nz
        b[5, c + 2] = nx
    return b


def hex8_centroid_b_matrix(dx: float, dy: float, dz: float) -> np.ndarray:
    """Return 6x24 strain-displacement matrix B evaluated at the element centroid (0, 0, 0)."""
    return _hex8_strain_b(0.0, 0.0, 0.0, dx, dy, dz)


def hex8_elastic_ke(dx: float, dy: float, dz: float, e_mpa: float, nu: float = 0.33) -> np.ndarray:
    """Exact 24x24 3D linear elasticity stiffness matrix (N/mm) for Hex8 brick (dx, dy, dz in mm, E in MPa)."""
    det_j = 0.125 * dx * dy * dz
    d_mat = elastic_d_matrix(e_mpa, nu)
    ke = np.zeros((24, 24), dtype=float)
    for xi in _GP1:
        for eta in _GP1:
            for zeta in _GP1:
                b = _hex8_strain_b(xi, eta, zeta, dx, dy, dz)
                ke += (b.T @ d_mat @ b) * det_j
    return ke


def export_vtu_hex8(
    out_path: str | Path,
    points_mm: np.ndarray,
    cells_conn: np.ndarray,
    *,
    point_scalars: dict[str, np.ndarray] | None = None,
    point_vectors: dict[str, np.ndarray] | None = None,
    cell_scalars: dict[str, np.ndarray] | None = None,
) -> Path:
    """Write a standard ParaView-compatible VTK XML UnstructuredGrid (.vtu) for Hex8 (VTK type 12) meshes."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)

    pts = np.asarray(points_mm, dtype=float)
    conn = np.asarray(cells_conn, dtype=np.int64)
    n_pts = int(pts.shape[0])
    n_cells = int(conn.shape[0])

    lines: list[str] = [
        '<?xml version="1.0"?>',
        '<VTKFile type="UnstructuredGrid" version="0.1" byte_order="LittleEndian">',
        "  <UnstructuredGrid>",
        f'    <Piece NumberOfPoints="{n_pts}" NumberOfCells="{n_cells}">',
    ]

    # PointData
    if point_scalars or point_vectors:
        lines.append("      <PointData>")
        for name, arr in (point_scalars or {}).items():
            vals = " ".join(f"{float(v):.4f}" for v in np.asarray(arr).ravel())
            lines.append(f'        <DataArray type="Float32" Name="{name}" NumberOfComponents="1" format="ascii">')
            lines.append(f"          {vals}")
            lines.append("        </DataArray>")
        for name, arr in (point_vectors or {}).items():
            a2 = np.asarray(arr, dtype=float).reshape(n_pts, 3)
            vals = " ".join(f"{row[0]:.5f} {row[1]:.5f} {row[2]:.5f}" for row in a2)
            lines.append(f'        <DataArray type="Float32" Name="{name}" NumberOfComponents="3" format="ascii">')
            lines.append(f"          {vals}")
            lines.append("        </DataArray>")
        lines.append("      </PointData>")

    # CellData
    if cell_scalars:
        lines.append("      <CellData>")
        for name, arr in cell_scalars.items():
            vals = " ".join(f"{float(v):.4f}" for v in np.asarray(arr).ravel())
            lines.append(f'        <DataArray type="Float32" Name="{name}" NumberOfComponents="1" format="ascii">')
            lines.append(f"          {vals}")
            lines.append("        </DataArray>")
        lines.append("      </CellData>")

    # Points (mm)
    pts_str = " ".join(f"{row[0]:.3f} {row[1]:.3f} {row[2]:.3f}" for row in pts)
    lines.extend(
        [
            "      <Points>",
            '        <DataArray type="Float32" NumberOfComponents="3" format="ascii">',
            f"          {pts_str}",
            "        </DataArray>",
            "      </Points>",
        ]
    )

    # Cells (Hex8 -> VTK cell type 12)
    conn_str = " ".join(" ".join(str(int(v)) for v in row) for row in conn)
    off_str = " ".join(str(8 * (i + 1)) for i in range(n_cells))
    type_str = " ".join("12" for _ in range(n_cells))
    lines.extend(
        [
            "      <Cells>",
            '        <DataArray type="Int32" Name="connectivity" format="ascii">',
            f"          {conn_str}",
            "        </DataArray>",
            '        <DataArray type="Int32" Name="offsets" format="ascii">',
            f"          {off_str}",
            "        </DataArray>",
            '        <DataArray type="UInt8" Name="types" format="ascii">',
            f"          {type_str}",
            "        </DataArray>",
            "      </Cells>",
            "    </Piece>",
            "  </UnstructuredGrid>",
            "</VTKFile>",
        ]
    )

    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p
