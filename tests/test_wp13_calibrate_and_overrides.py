"""WP13 unit tests: externalized ASSUMED overrides, single-point thermal calibration, and ±20% sensitivity."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.calibrate import (  # noqa: E402
    DEFAULT_MATERIALS_OVERRIDE,
    DEFAULT_PRICING_OVERRIDE,
    audit_assumed_parameters,
    load_materials_override,
    load_pricing_override,
    run_assumed_sensitivity,
    run_thermal_calibration,
)
from shell2eprj.thermal_physics import solve_enclosure_thermal  # noqa: E402


class TestWp13CalibrateAndOverrides(unittest.TestCase):
    def test_01_override_configs_exist_and_follow_schema(self) -> None:
        m = load_materials_override()
        pr = load_pricing_override()
        self.assertTrue(m["ok"], f"Failed to load {DEFAULT_MATERIALS_OVERRIDE}")
        self.assertTrue(pr["ok"], f"Failed to load {DEFAULT_PRICING_OVERRIDE}")
        self.assertGreaterEqual(len(m["verified_keys"]), 6)
        self.assertGreaterEqual(len(m["assumed_keys"]), 8)
        self.assertGreaterEqual(len(pr["assumed_keys"]), 10)
        # Every entry in materials_override must declare value, unit, source, date
        for proc, fields in m["data"]["materials"].items():
            for key, entry in fields.items():
                if key == "material":
                    continue
                for req in ("value", "unit", "source", "date"):
                    self.assertIn(req, entry, f"Missing {req} in materials.{proc}.{key}")

    def test_02_audit_assumed_parameters_counts_transparently(self) -> None:
        audit = audit_assumed_parameters()
        self.assertEqual(audit["schema"], "shell2eprj.override_audit.v1")
        self.assertTrue(audit["materials_loaded"])
        self.assertTrue(audit["pricing_loaded"])
        self.assertIn("fdm.k_aniso", audit["assumed_parameters"]["materials"])
        self.assertIn("injection_mold.slider_surcharge_per_side_cny", audit["assumed_parameters"]["pricing"])
        self.assertIn("mjf.hdt_c", audit["verified_parameters"]["materials"])

    def test_03_single_point_calibration_passes_within_10pct_gate(self) -> None:
        # Compute model prediction for 3.02W load in PLA_2mm, then simulate realistic ~12% higher physical measurement
        t_amb = 24.6
        p_w = 3.02
        base = solve_enclosure_thermal(
            [{"designator": "R_LOAD", "name": "POWER_RESISTOR_LOAD", "footprint": "D2PAK",
              "x_mm": 30.0, "y_mm": 20.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 5.0, "power_w": p_w}],
            (60.0, 40.0),
            inner_height_mm=18.0,
            wall_thickness_mm=2.0,
            process="fdm",
            pcb_layers=2,
            ambient_c=t_amb,
        )
        dt_src = base["max_tj_c"] - t_amb
        dt_case = base["max_wall_c"] - t_amb
        # True rig runs 1.12x hotter on source and 1.15x hotter on case (consistent structural ratio -> residual <3%)
        cal_input = {
            "P_w": p_w,
            "T_src": round(t_amb + dt_src * 1.12, 2),
            "T_case": round(t_amb + dt_case * 1.15, 2),
            "T_amb": t_amb,
            "enclosure": "PLA_2mm",
            "instrument": "K-type +-1.5C",
            "photo": "cal/IMG_01.jpg",
        }
        with tempfile.TemporaryDirectory() as td:
            res = run_thermal_calibration(cal_input, out_dir=td)
            self.assertEqual(res["status"], "CALIBRATED_PASS", res)
            self.assertEqual(res["calibration_status"], "single_point_calibrated")
            self.assertLessEqual(res["calibrated"]["post_src_error_pct"], 10.0)
            self.assertLessEqual(res["calibrated"]["post_case_error_pct"], 10.0)
            self.assertEqual(res["calibrated"]["post_band_pct"], 10.0)
            self.assertTrue(Path(res["report_path"]).is_file())

    def test_04_calibration_rejects_inconsistent_outlier_gt_10pct(self) -> None:
        # Extreme physically inconsistent wall temperature (residual >> 10%) MUST fail gate
        bad_input = {
            "P_w": 3.0,
            "T_src": 120.0,
            "T_case": 26.5,  # unrealistically cold case relative to 95C source rise
            "T_amb": 25.0,
            "enclosure": "PLA_2mm",
        }
        res = run_thermal_calibration(bad_input)
        self.assertEqual(res["status"], "CALIBRATED_FAIL")
        self.assertTrue(any("E_CASE_RESIDUAL_GT_10PCT" in r for r in res["reasons"]), res)
        self.assertEqual(res["calibrated"]["post_band_pct"], 25.0)

    def test_05_calibration_handles_missing_file_and_nonphysical_input(self) -> None:
        miss = run_thermal_calibration(Path("nonexistent_cal_file_xyz.json"))
        self.assertEqual(miss["status"], "CALIBRATED_FAIL")
        self.assertEqual(miss["error_code"], "E_CALIBRATION_FILE_NOT_FOUND")

        nonphys = run_thermal_calibration({"P_w": 0.0, "T_src": 20.0, "T_case": 20.0, "T_amb": 25.0})
        self.assertEqual(nonphys["status"], "CALIBRATED_FAIL")
        self.assertEqual(nonphys["error_code"], "E_CALIBRATION_NONPHYSICAL_INPUT")

    def test_06_assumed_parameter_20pct_sensitivity_scan(self) -> None:
        pareto_kwargs = {
            "components": [
                {"designator": "U1", "name": "MCU", "footprint": "QFN-48", "x_mm": 30.0, "y_mm": 20.0,
                 "width_mm": 8.0, "length_mm": 8.0, "height_mm": 1.2, "power_w": 1.8},
            ],
            "outline_points_mm": [(0.0, 0.0), (60.0, 0.0), (60.0, 40.0), (0.0, 40.0)],
            "board_name": "sens_test",
            "pcb_layers": 4,
            "build_geometry": False,
        }
        sens = run_assumed_sensitivity(pareto_kwargs, material_process="mjf", param_key="hdt_c", delta_pct=20.0)
        self.assertEqual(sens["schema"], "shell2eprj.sensitivity.v1")
        self.assertEqual(sens["parameter"], "mjf.hdt_c")
        self.assertAlmostEqual(sens["low_value"], sens["baseline_value"] * 0.8, places=2)
        self.assertAlmostEqual(sens["high_value"], sens["baseline_value"] * 1.2, places=2)
        self.assertIsInstance(sens["ranking_changed"], bool)


if __name__ == "__main__":
    unittest.main()
