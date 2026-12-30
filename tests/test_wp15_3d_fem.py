"""WP15 unit tests: True 3D Hex8 FEM thermal PDE, 3D linear elasticity Von Mises, energy balance, mesh convergence & .vtu export."""

from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.sim_fem import (  # noqa: E402
    compute_pcb_effective_kz,
    run_3d_fem_co_simulation,
    run_3d_fem_structural,
    run_3d_fem_thermal,
    verify_fem_mesh_convergence,
)


class TestWP15ThreeDFem(unittest.TestCase):
    def test_01_thermal_3d_fem_energy_conservation_and_cnc_tim_cooling(self) -> None:
        srcs = [{"designator": "U1", "x_mm": 32.0, "y_mm": 21.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 2.0, "power_w": 3.5}]
        pla = run_3d_fem_thermal(board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0, process="fdm", heat_sources=srcs)
        cnc = run_3d_fem_thermal(
            board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0,
            process="cnc", heat_sources=srcs, tim_pedestal_enabled=True,
        )
        self.assertTrue(pla["energy_conserved"], pla)
        self.assertLess(pla["energy_balance_residual"], 1e-4)
        self.assertTrue(cnc["energy_conserved"], cnc)
        self.assertLess(cnc["energy_balance_residual"], 1e-4)
        # CNC Al6061 + TIM pedestal MUST significantly reduce 3D FEM peak temperature vs plastic PLA!
        self.assertLess(cnc["max_temp_c"] + 15.0, pla["max_temp_c"], f"CNC={cnc['max_temp_c']} vs PLA={pla['max_temp_c']}")
        self.assertTrue(cnc["hdt_pass"])

    def test_02_thermal_vias_physically_lower_3d_fem_temperature(self) -> None:
        srcs = [{"designator": "U1", "x_mm": 32.0, "y_mm": 21.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 2.0, "power_w": 4.0}]
        no_via = run_3d_fem_thermal(
            board_size_mm=(64.0, 42.0), inner_height_mm=14.0, wall_thickness_mm=2.0,
            process="mjf", pcb_layers=2, heat_sources=srcs, thermal_via_patches=[],
        )
        with_via = run_3d_fem_thermal(
            board_size_mm=(64.0, 42.0), inner_height_mm=14.0, wall_thickness_mm=2.0,
            process="mjf", pcb_layers=2, heat_sources=srcs,
            thermal_via_patches=[{"cx_mm": 32.0, "cy_mm": 21.0, "width_mm": 12.0, "length_mm": 12.0, "via_count": 25}],
        )
        k_no = compute_pcb_effective_kz(pcb_layers=2, via_count=0)["k_z_w_mk"]
        k_yes = compute_pcb_effective_kz(pcb_layers=2, via_count=25, patch_area_mm2=144.0)["k_z_w_mk"]
        self.assertGreater(k_yes, k_no * 3.0)
        self.assertEqual(with_via["thermal_via_patches_applied"], 1)
        self.assertLess(with_via["max_temp_c"], no_via["max_temp_c"] - 1.5, f"with_via={with_via['max_temp_c']} vs no_via={no_via['max_temp_c']}")

    def test_03_structural_3d_fem_equilibrium_ribs_stiffen_and_cnc_stronger(self) -> None:
        ports = [{"designator": "J1", "side": "left", "width_mm": 10.0, "height_mm": 4.0, "z_min_mm": 2.0, "anchor_xy_mm": [0.0, 21.0]}]
        plain = run_3d_fem_structural(
            board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0,
            process="mjf", lid_load_n=30.0, rib_height_mm=0.0, side_ports_mm=ports,
        )
        ribbed = run_3d_fem_structural(
            board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0,
            process="mjf", lid_load_n=30.0, rib_height_mm=2.2, side_ports_mm=ports,
        )
        al = run_3d_fem_structural(
            board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0,
            process="cnc", lid_load_n=30.0, rib_height_mm=0.0, side_ports_mm=ports,
        )
        self.assertLess(plain["equilibrium_residual"], 1e-6)
        self.assertGreater(plain["max_deflection_mm"], 0.0)
        self.assertGreater(plain["max_von_mises_mpa"], 0.0)
        self.assertGreaterEqual(plain["cutouts_punched"], 1)
        # Adding internal stiffening ribs MUST reduce 3D lid deflection
        self.assertLess(ribbed["max_deflection_mm"], plain["max_deflection_mm"], f"ribbed={ribbed['max_deflection_mm']} vs plain={plain['max_deflection_mm']}")
        # CNC Al6061 (E=68900 MPa) MUST deflect far less and have much higher safety factor than PA12
        self.assertLess(al["max_deflection_mm"] * 10.0, plain["max_deflection_mm"])
        self.assertGreater(al["safety_factor"], plain["safety_factor"] * 3.0)

    def test_04_mesh_refinement_convergence_within_5pct(self) -> None:
        srcs = [{"designator": "U1", "x_mm": 32.0, "y_mm": 21.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 2.0, "power_w": 2.5}]
        conv = verify_fem_mesh_convergence(
            board_size_mm=(64.0, 42.0), inner_height_mm=15.0, wall_thickness_mm=2.0,
            process="cnc", heat_sources=srcs, tim_pedestal_enabled=True,
        )
        self.assertTrue(conv["converged_within_5pct"], conv)
        self.assertLess(conv["coarse_energy_residual"], 1e-4)
        self.assertLess(conv["fine_energy_residual"], 1e-4)

    def test_05_cosim_exports_valid_paraview_vtu_xml_files(self) -> None:
        srcs = [{"designator": "U1", "x_mm": 32.0, "y_mm": 21.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 2.0, "power_w": 3.0}]
        with tempfile.TemporaryDirectory() as td:
            res = run_3d_fem_co_simulation(
                board_name="vtu_check",
                board_size_mm=(64.0, 42.0),
                inner_height_mm=15.0,
                wall_thickness_mm=2.0,
                process="mjf",
                heat_sources=srcs,
                out_dir=td,
            )
            self.assertTrue(res["passed_physics_gates"], res)
            th_vtu = Path(res["thermal_3d_fem"]["vtu_path"])
            st_vtu = Path(res["structural_3d_fem"]["vtu_path"])
            self.assertTrue(th_vtu.is_file() and th_vtu.stat().st_size > 1000)
            self.assertTrue(st_vtu.is_file() and st_vtu.stat().st_size > 1000)
            # Parse VTK XML strictly to confirm ParaView compatibility
            root_th = ET.parse(th_vtu).getroot()
            self.assertEqual(root_th.tag, "VTKFile")
            self.assertEqual(root_th.attrib.get("type"), "UnstructuredGrid")
            root_st = ET.parse(st_vtu).getroot()
            self.assertEqual(root_st.tag, "VTKFile")
            names = [el.attrib.get("Name") for el in root_st.iter("DataArray")]
            self.assertIn("Displacement_mm", names)
            self.assertIn("VonMises_MPa", names)


if __name__ == "__main__":
    unittest.main()
