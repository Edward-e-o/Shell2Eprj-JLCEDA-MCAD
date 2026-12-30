"""Shell2Eprj v4.0 WP15 — Pure Open-Source 3D Finite Element Method (Hex8 FEM) Thermal-Structural Kernel."""

from .coupled_solver import (
    compute_pcb_effective_kz,
    run_3d_fem_co_simulation,
    run_3d_fem_structural,
    run_3d_fem_thermal,
    verify_fem_mesh_convergence,
)
from .hex8_core import export_vtu_hex8, hex8_elastic_ke, hex8_thermal_ke

__all__ = [
    "hex8_thermal_ke",
    "hex8_elastic_ke",
    "export_vtu_hex8",
    "compute_pcb_effective_kz",
    "run_3d_fem_thermal",
    "run_3d_fem_structural",
    "run_3d_fem_co_simulation",
    "verify_fem_mesh_convergence",
]
