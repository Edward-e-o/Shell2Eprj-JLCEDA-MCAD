"""Unit & real-board tests for WP3: port_detect, conformal_shell, fastener_bom, manifold 3MF."""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.conformal_shell import (
    PROCESS_PRESETS,
    ConformalEnclosureSpec,
    generate_conformal_enclosure,
)
from shell2eprj.fastener_bom import compute_fastener_bom, write_fastener_bom_csv
from shell2eprj.port_detect import detect_edge_ports_and_top_features, is_circular_outline


class TestWP3ConformalPortsAndBOM(unittest.TestCase):
    def test_01_circular_outline_detected(self) -> None:
        pts = [(30.0 + 25.0 * math.cos(2 * math.pi * i / 36), 30.0 + 25.0 * math.sin(2 * math.pi * i / 36)) for i in range(36)]
        circ, center, r = is_circular_outline(pts)
        self.assertTrue(circ)
        self.assertAlmostEqual(center[0], 30.0, delta=0.2)
        self.assertAlmostEqual(r, 25.0, delta=0.2)

    def test_02_rectangular_outline_not_circular(self) -> None:
        pts = [(0, 0), (80, 0), (80, 40), (0, 40)]
        circ, _, _ = is_circular_outline(pts)
        self.assertFalse(circ)

    def test_03_auto_port_detection_merges_adjacent_terminals(self) -> None:
        pts = [(0, 0), (60, 0), (60, 40), (0, 40)]
        grouped = {
            "CN1": {"bbox": {"min_x": 51.0, "max_x": 60.5, "min_y": 10.0, "max_y": 18.0, "min_z": 1.6, "max_z": 10.4}},
            "CN2": {"bbox": {"min_x": 51.0, "max_x": 60.5, "min_y": 19.0, "max_y": 27.0, "min_z": 1.6, "max_z": 10.4}},
            "USB1": {"bbox": {"min_x": -0.6, "max_x": 8.0, "min_y": 15.0, "max_y": 24.0, "min_z": 1.6, "max_z": 5.0}},
            "SW1": {"bbox": {"min_x": 28.0, "max_x": 32.0, "min_y": 18.0, "max_y": 22.0, "min_z": 1.6, "max_z": 4.2}},
            "R1": {"bbox": {"min_x": 58.0, "max_x": 59.0, "min_y": 2.0, "max_y": 2.5, "min_z": 1.6, "max_z": 2.1}},
        }
        meta = [
            {"designator": "CN1", "footprint": "SCREW-TERM-2P"},
            {"designator": "CN2", "footprint": "SCREW-TERM-2P"},
            {"designator": "USB1", "footprint": "USB-C-16P"},
            {"designator": "SW1", "footprint": "SW-SMD-TACT"},
            {"designator": "R1", "footprint": "R0402"},
        ]
        res = detect_edge_ports_and_top_features(pts, grouped, meta, process_tolerance_mm=0.25)
        self.assertEqual(res["raw_port_count"], 3)  # CN1, CN2, USB1 (NOT tiny R1!)
        self.assertEqual(res["merged_port_count"], 2)  # CN1+CN2 merged + USB1!
        self.assertEqual(len(res["top_cutouts"]), 1)  # SW1 button aperture!

    def test_04_process_presets_change_real_geometry(self) -> None:
        pts = [(0, 0), (50, 0), (50, 35), (0, 35)]
        with tempfile.TemporaryDirectory() as td:
            r_fdm = generate_conformal_enclosure(
                ConformalEnclosureSpec(outline_points_mm=pts, process="fdm", max_top_component_mm=8.0),
                Path(td) / "fdm",
            )
            r_cnc = generate_conformal_enclosure(
                ConformalEnclosureSpec(outline_points_mm=pts, process="cnc", max_top_component_mm=8.0),
                Path(td) / "cnc",
            )
            self.assertGreater(r_fdm["applied_xy_clearance_mm"], r_cnc["applied_xy_clearance_mm"])
            self.assertGreater(r_fdm["applied_snap_tol_mm"], r_cnc["applied_snap_tol_mm"])
            self.assertTrue(r_fdm["print_pack_3mf"]["all_manifold"])
            self.assertTrue(r_cnc["print_pack_3mf"]["all_manifold"])
            with zipfile.ZipFile(r_fdm["print_pack_3mf"]["path"]) as zf:
                self.assertIn("3D/3dmodel.model", zf.namelist())

    def test_05_circular_conformal_shell_with_radial_port_and_bom(self) -> None:
        pts = [(30.0 + 28.0 * math.cos(2 * math.pi * i / 48), 30.0 + 28.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
        grouped = {
            "CN1": {"bbox": {"min_x": 50.0, "max_x": 58.2, "min_y": 24.0, "max_y": 36.0, "min_z": 1.6, "max_z": 10.4}},
            "SW1": {"bbox": {"min_x": 26.0, "max_x": 30.0, "min_y": 42.0, "max_y": 46.0, "min_z": 1.6, "max_z": 4.2}},
        }
        meta = [
            {"designator": "CN1", "footprint": "SCREW-TERM-2P"},
            {"designator": "SW1", "footprint": "SW-SMD-TACT"},
        ]
        ports = detect_edge_ports_and_top_features(pts, grouped, meta, process_tolerance_mm=0.25)
        self.assertTrue(ports["outline_is_circular"])
        self.assertEqual(ports["merged_port_count"], 1)

        with tempfile.TemporaryDirectory() as td:
            res = generate_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=pts,
                    max_top_component_mm=10.5,
                    process="fdm",
                    mounting_holes_mm=[
                        {"x_mm": 18.0, "y_mm": 18.0, "diameter_mm": 3.2},
                        {"x_mm": 42.0, "y_mm": 18.0, "diameter_mm": 3.2},
                        {"x_mm": 42.0, "y_mm": 42.0, "diameter_mm": 3.2},
                        {"x_mm": 18.0, "y_mm": 42.0, "diameter_mm": 3.2},
                    ],
                    side_ports_mm=ports["side_ports"],
                    top_cutouts_mm=ports["top_cutouts"],
                ),
                Path(td) / "circ",
            )
            self.assertEqual(res["shell_shape_kind"], "circular_conformal")
            self.assertEqual(res["boss_count"], 4)
            self.assertIn("CN1", res["carved_side_ports"])
            self.assertIn("SW1", res["carved_top_cutouts"])
            self.assertTrue(res["anti_fool_key"])
            self.assertTrue(res["print_pack_3mf"]["all_manifold"])

            bom = compute_fastener_bom(
                [{"diameter_mm": 3.2} for _ in range(4)],
                pcb_thickness_mm=1.6,
                bottom_clearance_mm=3.0,
                wall_thickness_mm=2.0,
                process="fdm",
            )
            csv_p = write_fastener_bom_csv(bom, Path(td) / "fastener_bom.csv")
            self.assertTrue(csv_p.is_file())
            txt = csv_p.read_text(encoding="utf-8-sig")
            self.assertIn("M3", txt)
            self.assertIn("热熔铜螺母", txt)

    def test_06_geometry_first_and_template_heights_via_footprint_name(self) -> None:
        outline = [(0.0, 0.0), (50.0, 0.0), (50.0, 40.0), (0.0, 40.0)]
        # Simulate thin placeholder STEP heights (0.76mm) using EpcbDocument's real `footprint_name` key
        grouped = {
            "USB1": {"bbox": {"min_x": 42.0, "max_x": 51.0, "min_y": 15.0, "max_y": 24.0, "min_z": 1.6, "max_z": 2.35}},
            "VTX": {"bbox": {"min_x": 18.0, "max_x": 26.0, "min_y": 34.5, "max_y": 39.4, "min_z": 1.6, "max_z": 2.35}},
            "H1": {"bbox": {"min_x": 1.0, "max_x": 3.5, "min_y": 10.0, "max_y": 22.0, "min_z": 1.6, "max_z": 2.4}},
            "TB1": {"bbox": {"min_x": 15.0, "max_x": 25.0, "min_y": 0.5, "max_y": 5.5, "min_z": 1.6, "max_z": 2.4}},
        }
        meta = [
            {"designator": "USB1", "footprint_name": "USB-C-SMD_TYPE-C-16PIN"},
            {"designator": "VTX", "footprint_name": "CONN-SMD_SM06B-SRSS-TB-LF-SN"},
            {"designator": "H1", "footprint_name": "HDR-TH_4P-P2.54-V"},
            {"designator": "TB1", "footprint_name": "TERM-TH_2P-P5.08"},
        ]
        res = detect_edge_ports_and_top_features(outline, grouped, meta, process_tolerance_mm=0.25)
        by_des = {p["designator"]: p for p in res["raw_side_ports"]}
        self.assertEqual(set(by_des.keys()), {"USB1", "VTX", "H1", "TB1"})
        self.assertGreaterEqual(by_des["USB1"]["height_mm"], 3.4)
        self.assertGreaterEqual(by_des["VTX"]["height_mm"], 3.6)
        self.assertGreaterEqual(by_des["H1"]["height_mm"], 6.0)
        self.assertGreaterEqual(by_des["TB1"]["height_mm"], 8.5)

    def test_07_edge_wire_pads_reported_as_unresolved_never_silent(self) -> None:
        outline = [(0.0, 0.0), (50.0, 0.0), (50.0, 30.0), (0.0, 30.0)]
        grouped = {}
        meta = [
            {"designator": "PVDD", "footprint_name": "SDPAD", "x_mm": 48.5, "y_mm": 10.0},
            {"designator": "GND", "footprint_name": "Test-Point-0.5mm", "x_mm": 48.5, "y_mm": 20.0},
            {"designator": "R1", "footprint_name": "R0603", "x_mm": 25.0, "y_mm": 15.0},
        ]
        res = detect_edge_ports_and_top_features(outline, grouped, meta)
        self.assertEqual(res["merged_port_count"], 0)
        unres = {u["designator"] for u in res["port_candidates_unresolved"]}
        self.assertIn("PVDD", unres)
        self.assertIn("GND", unres)
        self.assertNotIn("R1", unres)


if __name__ == "__main__":
    unittest.main(verbosity=2)
