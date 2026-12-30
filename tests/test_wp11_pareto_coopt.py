"""WP11 unit & integration tests for pareto_coopt.py (4-scheme mechatronic-thermal Pareto co-optimizer)."""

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

from shell2eprj.pareto_coopt import (
    SCHEME_PRESETS,
    apply_port_rearrange,
    compute_pareto_frontier,
    run_dynamic_constraint_scenarios,
    solve_mechatronic_pareto,
)


def _sample_power_board():
    """Realistic 85x60mm mixed-height power controller board (tall caps + MOSFETs + MCU + USB-C)."""
    outline = [(0.0, 0.0), (85.0, 0.0), (85.0, 60.0), (0.0, 60.0)]
    mounting_holes = [
        {"x_mm": 4.0, "y_mm": 4.0, "diameter_mm": 3.2},
        {"x_mm": 81.0, "y_mm": 4.0, "diameter_mm": 3.2},
        {"x_mm": 81.0, "y_mm": 56.0, "diameter_mm": 3.2},
        {"x_mm": 4.0, "y_mm": 56.0, "diameter_mm": 3.2},
    ]
    components = [
        # Two localized tall electrolytic capacitors in one corner (triggers stepped roof!)
        {"designator": "C1", "name": "470uF 35V", "footprint": "CAP_RADIAL_10MM", "x_mm": 12.0, "y_mm": 12.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 13.5, "power_w": 0.05},
        {"designator": "C2", "name": "470uF 35V", "footprint": "CAP_RADIAL_10MM", "x_mm": 24.0, "y_mm": 12.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 13.5, "power_w": 0.05},
        # High-power MOSFETs & buck stage (main heat sources)
        {"designator": "Q1", "name": "IRF3205 MOSFET", "footprint": "D2PAK", "x_mm": 52.0, "y_mm": 30.0, "width_mm": 10.2, "length_mm": 9.2, "height_mm": 4.5, "power_w": 2.4},
        {"designator": "Q2", "name": "IRF3205 MOSFET", "footprint": "D2PAK", "x_mm": 66.0, "y_mm": 30.0, "width_mm": 10.2, "length_mm": 9.2, "height_mm": 4.5, "power_w": 2.4},
        {"designator": "U1", "name": "TPS5430 BUCK", "footprint": "SOIC-8", "x_mm": 45.0, "y_mm": 46.0, "width_mm": 5.0, "length_mm": 6.0, "height_mm": 1.8, "power_w": 1.2},
        {"designator": "U2", "name": "STM32F405RGT6", "footprint": "LQFP-64", "x_mm": 30.0, "y_mm": 38.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 1.6, "power_w": 0.6},
    ]
    # Add 14 low-profile SMD passives so 80th percentile height stays low (~4.5mm vs 13.5mm tall caps)
    for i in range(14):
        components.append(
            {
                "designator": f"R{i + 1}",
                "name": "10k",
                "footprint": "R0603",
                "x_mm": 10.0 + (i % 7) * 10.0,
                "y_mm": 42.0 + (i // 7) * 8.0,
                "width_mm": 1.6,
                "length_mm": 0.8,
                "height_mm": 0.6,
                "power_w": 0.01,
            }
        )
    side_ports = [
        {
            "designator": "USB1",
            "kind": "usb_c",
            "side": "left",
            "edge": "left",
            "outward_normal": [-1.0, 0.0],
            "anchor_xy_mm": [0.0, 32.0],
            "width_mm": 9.4,
            "height_mm": 3.6,
            "z_min_mm": 1.6,
            "z_max_mm": 5.2,
            "corner_fillet_mm": 0.5,
        },
        {
            "designator": "J_PWR",
            "kind": "terminal",
            "side": "right",
            "edge": "right",
            "outward_normal": [1.0, 0.0],
            "anchor_xy_mm": [85.0, 28.0],
            "width_mm": 12.0,
            "height_mm": 6.0,
            "z_min_mm": 1.6,
            "z_max_mm": 7.6,
            "corner_fillet_mm": 0.5,
        },
    ]
    return outline, mounting_holes, components, side_ports


class TestWP11ParetoCoopt(unittest.TestCase):
    def test_01_four_schemes_and_pareto_frontier(self):
        outline, holes, comps, ports = _sample_power_board()
        res = solve_mechatronic_pareto(
            components=comps,
            outline_points_mm=outline,
            mounting_holes_mm=holes,
            side_ports_mm=ports,
            board_name="bldc_unit_sample",
            pcb_layers=4,
            build_geometry=False,
        )
        self.assertEqual(res["schema"], "shell2eprj.pareto_coopt.v1")
        self.assertEqual(len(res["schemes"]), 4)
        ids = [s["id"] for s in res["schemes"]]
        self.assertEqual(ids, [p["id"] for p in SCHEME_PRESETS])
        self.assertGreaterEqual(len(res["pareto_frontier_ids"]), 2)

        by_id = {s["id"]: s for s in res["schemes"]}
        # S1 stepped compact strictly reduces volume vs flat S4
        self.assertTrue(by_id["S1_STEPPED_COMPACT"]["stepped_roof_applied"])
        self.assertLess(
            by_id["S1_STEPPED_COMPACT"]["outer_volume_cm3"],
            by_id["S4_MOLD_READY_DFM"]["outer_volume_cm3"],
        )
        # S3 CNC Al6061 + TIM achieves lowest Tj and disables snap-fit -> screw_only
        self.assertFalse(by_id["S3_AL6061_TIM_COLD"]["snap_feasible"])
        self.assertEqual(by_id["S3_AL6061_TIM_COLD"]["fastener_mode"], "screw_only")
        self.assertLess(
            by_id["S3_AL6061_TIM_COLD"]["max_tj_c"],
            by_id["S1_STEPPED_COMPACT"]["max_tj_c"] - 10.0,
        )
        self.assertEqual(res["axis_leaders"]["min_max_tj_c"], "S3_AL6061_TIM_COLD")
        # S2 chimney activates effective vent area & flow
        self.assertGreater(by_id["S2_CHIMNEY_VENTED"]["effective_vent_area_mm2"], 0.0)
        self.assertGreater(by_id["S2_CHIMNEY_VENTED"]["chimney_flow_cm3_s"], 0.0)
        # S4 mold-aligned split plane eliminates sliders when ports share Z overlap
        self.assertEqual(by_id["S4_MOLD_READY_DFM"]["slider_count"], 0)

    def test_02_honesty_error_bands_and_compact_receipt(self):
        outline, holes, comps, ports = _sample_power_board()
        res = solve_mechatronic_pareto(
            components=comps,
            outline_points_mm=outline,
            mounting_holes_mm=holes,
            side_ports_mm=ports,
            board_name="honesty_check",
            build_geometry=False,
        )
        disc = res["honesty_disclosure"]
        self.assertEqual(disc["thermal_model_basis"], "1d_thermal_network_empirical_estimate")
        self.assertEqual(disc["thermal_calibration_status"], "uncalibrated_analytical_estimate")
        self.assertIn("CFD", disc["thermal_disclaimer"])
        self.assertEqual(disc["pricing_basis"], "parametric_estimate_2026_public_rates")

        for s in res["schemes"]:
            self.assertGreaterEqual(s["max_tj_error_band_c"], 2.0)
            lo, hi = s["max_tj_range_c"]
            self.assertLessEqual(lo, s["max_tj_c"])
            self.assertGreaterEqual(hi, s["max_tj_c"])
            self.assertEqual(s["pricing_basis"], "parametric_estimate_2026_public_rates")

        rec = res["receipt"]
        self.assertEqual(rec["schema"], "shell2eprj.coopt.v1")
        self.assertLessEqual(res["receipt_bytes"], 2048)
        raw_bytes = len(json.dumps(rec, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        self.assertLessEqual(raw_bytes, 2048)

    def test_03_dynamic_constraints_shrink_power_and_port_rearrange(self):
        outline, holes, comps, ports = _sample_power_board()
        sc = run_dynamic_constraint_scenarios(
            components=comps,
            outline_points_mm=outline,
            mounting_holes_mm=holes,
            side_ports_mm=ports,
            board_name="dyn_stress",
            pcb_layers=4,
        )
        base_by = {s["id"]: s for s in sc["scenarios"]["baseline"]["schemes"]}
        shrink_by = {s["id"]: s for s in sc["scenarios"]["shrink_20pct"]["schemes"]}
        pwr_by = {s["id"]: s for s in sc["scenarios"]["power_2x"]["schemes"]}
        port_by = {s["id"]: s for s in sc["scenarios"]["port_rearrange"]["schemes"]}

        # Shrink -20% reduces S2 & S4 volume vs baseline
        self.assertLess(shrink_by["S2_CHIMNEY_VENTED"]["outer_volume_cm3"], base_by["S2_CHIMNEY_VENTED"]["outer_volume_cm3"])
        self.assertLess(shrink_by["S4_MOLD_READY_DFM"]["outer_volume_cm3"], base_by["S4_MOLD_READY_DFM"]["outer_volume_cm3"])

        # Power 2x strictly raises max Tj across all 4 schemes
        for sid in base_by:
            self.assertGreater(pwr_by[sid]["max_tj_c"], base_by[sid]["max_tj_c"] + 5.0)
        # Under 2x power, CNC Al6061 remains HDT-safe while low-HDT SLA/FDM warns
        self.assertFalse(pwr_by["S3_AL6061_TIM_COLD"]["thermal_hdt_warning"])

        # Port rearrange adds trapped high-Z ports on non-aligned split plane -> sliders increase
        self.assertGreater(port_by["S1_STEPPED_COMPACT"]["slider_count"], base_by["S1_STEPPED_COMPACT"]["slider_count"])
        self.assertGreater(port_by["S1_STEPPED_COMPACT"]["mold_cost_cny"], base_by["S1_STEPPED_COMPACT"]["mold_cost_cny"])
        self.assertGreaterEqual(sc["scenarios"]["port_rearrange"]["constraints"]["port_rearrange_count"], 2)

    def test_04_pareto_dominance_math_exactness(self):
        mock = [
            {"id": "A", "outer_volume_cm3": 50.0, "max_tj_c": 60.0, "structural_safety_factor": 3.0, "batch_amortized_cny": 10.0, "unit_price_cny": 30.0},
            {"id": "B", "outer_volume_cm3": 60.0, "max_tj_c": 70.0, "structural_safety_factor": 2.5, "batch_amortized_cny": 12.0, "unit_price_cny": 35.0},
            {"id": "C", "outer_volume_cm3": 80.0, "max_tj_c": 45.0, "structural_safety_factor": 4.0, "batch_amortized_cny": 15.0, "unit_price_cny": 80.0},
        ]
        pf = compute_pareto_frontier(mock)
        self.assertEqual(set(pf["pareto_frontier_ids"]), {"A", "C"})
        self.assertEqual(pf["dominated_map"], {"B": ["A"]})

    def test_05_port_rearrange_helper_and_html_export(self):
        outline, holes, comps, ports = _sample_power_board()
        updated, changes = apply_port_rearrange(
            ports,
            [{"designator": "USB1", "target_side": "front", "z_min_mm": 6.5}],
            (0.0, 0.0, 85.0, 60.0),
        )
        self.assertEqual(len(changes), 1)
        usb = next(p for p in updated if p["designator"] == "USB1")
        self.assertEqual(usb["side"], "front")
        self.assertAlmostEqual(usb["z_min_mm"], 6.5, places=2)

        with tempfile.TemporaryDirectory() as td:
            res = solve_mechatronic_pareto(
                components=comps,
                outline_points_mm=outline,
                mounting_holes_mm=holes,
                side_ports_mm=ports,
                board_name="html_out_test",
                out_dir=td,
                build_geometry=False,
            )
            html_p = Path(res["paths"]["html_3d"])
            json_p = Path(res["paths"]["pareto_json"])
            self.assertTrue(html_p.is_file())
            self.assertTrue(json_p.is_file())
            txt = html_p.read_text(encoding="utf-8")
            self.assertIn("机电热多方案 Pareto 矩阵", txt)
            self.assertIn("S1 极简阶梯缩体", txt)
            self.assertIn("S3 金属导热凸台", txt)

    def test_06_real_eprj3_case04_loading(self):
        c4 = ROOT / "tests" / "cases" / "case04_multistep_industrial" / "work_project" / "case04_work.eprj3"
        if not c4.is_file():
            self.skipTest("case04_work.eprj3 not present")
        res = solve_mechatronic_pareto(
            eprj3_path=c4,
            pcb_layers=4,
            build_geometry=False,
        )
        self.assertEqual(len(res["schemes"]), 4)
        self.assertGreater(res["component_count"], 0)
        self.assertGreaterEqual(len(res["pareto_frontier_ids"]), 1)

    def test_07_infeasible_hdt_scheme_strictly_excluded_from_pareto_frontier(self):
        """Hard-constraint gate: any scheme exceeding HDT MUST NOT enter pareto_frontier_ids."""
        mock = [
            {"id": "S_INFEAS", "feasible": False, "outer_volume_cm3": 30.0, "max_tj_c": 90.0, "structural_safety_factor": 2.0, "batch_amortized_cny": 2.0, "unit_price_cny": 10.0},
            {"id": "S_OK_1", "feasible": True, "outer_volume_cm3": 50.0, "max_tj_c": 75.0, "structural_safety_factor": 2.5, "batch_amortized_cny": 4.0, "unit_price_cny": 40.0},
            {"id": "S_OK_2", "feasible": True, "outer_volume_cm3": 55.0, "max_tj_c": 50.0, "structural_safety_factor": 10.0, "batch_amortized_cny": 90.0, "unit_price_cny": 140.0},
        ]
        pf = compute_pareto_frontier(mock)
        self.assertNotIn("S_INFEAS", pf["pareto_frontier_ids"])
        self.assertEqual(pf["infeasible_ids"], ["S_INFEAS"])
        self.assertEqual(set(pf["pareto_frontier_ids"]), {"S_OK_1", "S_OK_2"})

        # End-to-end check: under power_multiplier=2.0 on sample board, any HDT-exceeded scheme is infeasible & excluded
        outline, holes, comps, ports = _sample_power_board()
        res = solve_mechatronic_pareto(
            components=comps,
            outline_points_mm=outline,
            mounting_holes_mm=holes,
            side_ports_mm=ports,
            board_name="hdt_gate_check",
            power_multiplier=2.0,
            build_geometry=False,
        )
        for s in res["schemes"]:
            if s["max_wall_c"] >= s["hdt_c"]:
                self.assertFalse(s["feasible"])
                self.assertFalse(s["pareto_non_dominated"])
                self.assertIn(s["id"], res["infeasible_ids"])
                self.assertNotIn(s["id"], res["pareto_frontier_ids"])
                self.assertTrue(any(v.startswith("HDT_EXCEEDED:") for v in s["constraint_violations"]))


if __name__ == "__main__":
    unittest.main()
