"""WP9 & WP10 unit tests: 1D thermal network physics, structural mechanics, mold slider curve, and TIM fastener BOM."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.dfam_quote import estimate_volume_production_curve
from shell2eprj.fastener_bom import compute_fastener_bom, write_fastener_bom_csv
from shell2eprj.structural_mechanics import (
    analyze_lid_stiffness,
    design_u_slot_snap_fit,
    plan_stepped_roof_zones,
)
from shell2eprj.thermal_physics import (
    estimate_component_power_and_rth,
    solve_enclosure_thermal,
)


def _make_power_components(total_power_w: float = 4.0) -> list[dict]:
    p_each = total_power_w / 2.0
    return [
        {
            "designator": "Q1",
            "name": "IRF3205 Power MOSFET",
            "footprint": "D2PAK",
            "x_mm": 30.0,
            "y_mm": 25.0,
            "width_mm": 10.2,
            "length_mm": 9.2,
            "height_mm": 4.5,
            "power_w": p_each,
        },
        {
            "designator": "Q2",
            "name": "IRF3205 Power MOSFET",
            "footprint": "D2PAK",
            "x_mm": 50.0,
            "y_mm": 25.0,
            "width_mm": 10.2,
            "length_mm": 9.2,
            "height_mm": 4.5,
            "power_w": p_each,
        },
        {
            "designator": "U1",
            "name": "STM32F405",
            "footprint": "LQFP-64",
            "x_mm": 20.0,
            "y_mm": 40.0,
            "width_mm": 10.0,
            "length_mm": 10.0,
            "height_mm": 1.6,
            "power_w": 0.0,
        },
    ]


class TestWP9ThermalPhysics(unittest.TestCase):
    def test_01_power_scaling_strictly_monotonic(self):
        comps_2w = _make_power_components(2.0)
        comps_8w = _make_power_components(8.0)
        r2 = solve_enclosure_thermal(comps_2w, (80.0, 60.0), inner_height_mm=18.0, wall_thickness_mm=2.0, process="fdm")
        r8 = solve_enclosure_thermal(comps_8w, (80.0, 60.0), inner_height_mm=18.0, wall_thickness_mm=2.0, process="fdm")
        self.assertTrue(r2["solver"]["converged"])
        self.assertTrue(r8["solver"]["converged"])
        self.assertGreater(r8["max_tj_c"], r2["max_tj_c"] + 15.0)
        self.assertGreater(r8["internal_air_c"], r2["internal_air_c"] + 10.0)

    def test_02_chimney_dual_vent_reduces_air_rise_and_single_vent_zero_flow(self):
        comps = _make_power_components(6.0)
        top_only = solve_enclosure_thermal(
            comps,
            (80.0, 60.0),
            inner_height_mm=22.0,
            wall_thickness_mm=2.0,
            process="mjf",
            top_vent_area_mm2=200.0,
            intake_vent_area_mm2=0.0,
            vent_height_diff_mm=20.0,
        )
        chimney = solve_enclosure_thermal(
            comps,
            (80.0, 60.0),
            inner_height_mm=22.0,
            wall_thickness_mm=2.0,
            process="mjf",
            top_vent_area_mm2=200.0,
            intake_vent_area_mm2=200.0,
            vent_height_diff_mm=20.0,
        )
        self.assertEqual(top_only["effective_vent_area_mm2"], 0.0)
        self.assertEqual(top_only["vent_flow_m3_s"], 0.0)
        self.assertGreater(chimney["effective_vent_area_mm2"], 100.0)
        self.assertGreater(chimney["vent_flow_m3_s"], 0.0)

        rise_top_only = top_only["internal_air_c"] - 25.0
        rise_chimney = chimney["internal_air_c"] - 25.0
        reduction_pct = (rise_top_only - rise_chimney) / max(1e-6, rise_top_only) * 100.0
        self.assertGreaterEqual(reduction_pct, 20.0, f"Expected >=20% cavity air rise reduction, got {reduction_pct:.1f}%")

    def test_03_cnc_al6061_with_tim_pedestal_reduces_tj_rise_40pct_vs_fdm(self):
        comps = _make_power_components(8.0)
        r_fdm = solve_enclosure_thermal(
            comps, (80.0, 60.0), inner_height_mm=16.0, wall_thickness_mm=2.0, process="fdm", pcb_layers=4
        )
        r_cnc = solve_enclosure_thermal(
            comps,
            (80.0, 60.0),
            inner_height_mm=16.0,
            wall_thickness_mm=1.6,
            process="cnc",
            pcb_layers=4,
            tim_pedestal_enabled=True,
        )
        rise_fdm = r_fdm["max_tj_c"] - 25.0
        rise_cnc = r_cnc["max_tj_c"] - 25.0
        drop_pct = (rise_fdm - rise_cnc) / max(1e-6, rise_fdm) * 100.0
        self.assertGreaterEqual(drop_pct, 40.0, f"Expected >=40% Tj rise drop for CNC+TIM, got {drop_pct:.1f}%")
        self.assertGreaterEqual(len(r_cnc["recommended_tim_pedestals"]), 2)

    def test_04_pla_triggers_hdt_warning_under_high_power(self):
        comps = _make_power_components(8.0)
        r_pla = solve_enclosure_thermal(
            comps, (70.0, 50.0), inner_height_mm=15.0, wall_thickness_mm=2.0, process="fdm", ambient_c=30.0
        )
        self.assertEqual(r_pla["material"], "PLA")
        self.assertTrue(r_pla["thermal_hdt_warning"], f"Expected PLA HDT warning, max_wall={r_pla['max_wall_c']}")

    def test_05_honest_uncertainty_bounds_and_non_cfd_disclaimer(self):
        comps = _make_power_components(4.0)
        res = solve_enclosure_thermal(comps, (80.0, 60.0), inner_height_mm=18.0, wall_thickness_mm=2.0, process="fdm")
        self.assertEqual(res["model_basis"], "1d_thermal_network_empirical_estimate")
        self.assertEqual(res["calibration_status"], "uncalibrated_analytical_estimate")
        self.assertGreaterEqual(res["uncertainty_band_pct"], 20.0)
        self.assertGreaterEqual(res["max_tj_error_band_c"], 2.0)
        lo, hi = res["max_tj_range_c"]
        self.assertLessEqual(lo, res["max_tj_c"])
        self.assertGreaterEqual(hi, res["max_tj_c"])
        limits = res["applicability_limits"]
        self.assertIsInstance(limits, list)
        self.assertGreaterEqual(len(limits), 3)
        self.assertTrue(any("CFD" in s for s in limits), limits)

    def test_06_semantic_power_and_rth_inference_filters_non_physical(self):
        raw = [
            {"designator": "TP1", "name": "TESTPOINT", "footprint": "TP_1MM"},
            {"designator": "MH1", "name": "M3_HOLE", "footprint": "MOUNTING_HOLE"},
            {"designator": "U1", "name": "AMS1117-3.3", "footprint": "SOT-223"},
            {"designator": "Q1", "name": "AO3400 MOSFET", "footprint": "SOT-23"},
        ]
        specs = estimate_component_power_and_rth(raw)
        by_des = {c["designator"]: c for c in specs}
        self.assertEqual(by_des["TP1"]["power_w"], 0.0)
        self.assertEqual(by_des["MH1"]["power_w"], 0.0)
        self.assertGreater(by_des["U1"]["power_w"], 0.0)
        self.assertGreater(by_des["Q1"]["power_w"], 0.0)


class TestWP10StructuralMechanics(unittest.TestCase):
    def test_07_u_slot_snap_fit_fdm_and_sla_feasible(self):
        r_fdm = design_u_slot_snap_fit(process="fdm", wall_thickness_mm=2.0, available_wall_height_mm=16.0)
        r_sla = design_u_slot_snap_fit(process="sla", wall_thickness_mm=1.6, available_wall_height_mm=14.0)
        self.assertTrue(r_fdm["feasible"], r_fdm["reason"])
        self.assertEqual(r_fdm["k_aniso"], 0.65)
        self.assertGreaterEqual(r_fdm["safety_factor"], 1.25)
        self.assertEqual(r_fdm["fastener_mode"], "u_slot_snap_plus_screw")
        self.assertTrue(r_sla["feasible"], r_sla["reason"])
        self.assertGreaterEqual(r_sla["safety_factor"], 1.25)

    def test_08_u_slot_snap_fit_cnc_auto_disables_to_screw_only(self):
        r_cnc = design_u_slot_snap_fit(process="cnc", wall_thickness_mm=1.6, available_wall_height_mm=25.0)
        self.assertFalse(r_cnc["feasible"])
        self.assertEqual(r_cnc["fastener_mode"], "screw_only")

    def test_09_u_slot_snap_fit_short_wall_falls_back_to_screw_only(self):
        r_short = design_u_slot_snap_fit(process="fdm", wall_thickness_mm=2.4, available_wall_height_mm=5.0)
        self.assertFalse(r_short["feasible"])
        self.assertEqual(r_short["fastener_mode"], "screw_only")

    def test_10_lid_stiffness_generates_obstacle_avoiding_ribs_and_reduces_deflection(self):
        obs = [
            {"designator": "C_TALL", "x_mm": 60.0, "y_mm": 40.0, "width_mm": 12.0, "length_mm": 12.0, "height_mm": 12.0},
        ]
        res = analyze_lid_stiffness(
            span_x_mm=120.0,
            span_y_mm=80.0,
            lid_thickness_mm=1.6,
            process="fdm",
            top_clearance_mm=1.2,
            load_n=30.0,
            components=obs,
        )
        self.assertTrue(res["needs_ribs"])
        self.assertGreaterEqual(len(res["recommended_ribs_mm"]), 1)
        self.assertGreater(res["inertia_ratio_it_i0"], 1.0)
        self.assertLess(res["deflection_with_ribs_mm"], res["unribbed_deflection_mm"])

    def test_11_stepped_roof_activates_on_mixed_height_board(self):
        comps = [
            {"designator": "C1", "x_mm": 12.0, "y_mm": 12.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 14.0},
            {"designator": "C2", "x_mm": 24.0, "y_mm": 12.0, "width_mm": 10.0, "length_mm": 10.0, "height_mm": 14.0},
        ] + [
            {"designator": f"R{i}", "x_mm": 10.0 + (i % 6) * 12.0, "y_mm": 35.0 + (i // 6) * 8.0, "width_mm": 2.0, "length_mm": 1.2, "height_mm": 1.0}
            for i in range(18)
        ]
        plan = plan_stepped_roof_zones(comps, (0.0, 0.0, 90.0, 65.0))
        self.assertTrue(plan["stepped_feasible"])
        self.assertGreaterEqual(plan["estimated_volume_saved_pct"], 18.0)
        self.assertGreaterEqual(len(plan["tall_zones_mm"]), 1)
        self.assertGreaterEqual(len(plan["low_ceiling_drc_zones_mm"]), 1)

    def test_12_stepped_roof_does_not_false_trigger_on_uniform_flat_board(self):
        comps = [
            {"designator": f"U{i}", "x_mm": 10.0 + i * 8.0, "y_mm": 20.0, "width_mm": 4.0, "length_mm": 4.0, "height_mm": 2.2}
            for i in range(10)
        ]
        plan = plan_stepped_roof_zones(comps, (0.0, 0.0, 90.0, 45.0))
        self.assertFalse(plan["stepped_feasible"])
        self.assertEqual(plan["estimated_volume_saved_pct"], 0.0)
        self.assertEqual(plan["tall_zones_mm"], [])


class TestWP10MoldCurveAndFastenerBOM(unittest.TestCase):
    def test_13_mold_slider_detection_and_surcharge(self):
        kiss_off_ops = [
            {"designator": "USB1", "side": "left", "z_min_mm": 1.6, "z_max_mm": 5.2},
            {"designator": "PWR1", "side": "right", "z_min_mm": 2.0, "z_max_mm": 6.5},
        ]
        trapped_ops = [
            {"designator": "USB1", "side": "left", "z_min_mm": 1.6, "z_max_mm": 5.2},
            {"designator": "HI1", "side": "right", "z_min_mm": 8.0, "z_max_mm": 12.0},
            {"designator": "HI2", "side": "back", "z_min_mm": 8.5, "z_max_mm": 12.5},
        ]
        c0 = estimate_volume_production_curve((80.0, 60.0, 20.0), kiss_off_ops, split_z_mm=3.5, single_unit_quote_cny=42.0)
        c2 = estimate_volume_production_curve((80.0, 60.0, 20.0), trapped_ops, split_z_mm=3.5, single_unit_quote_cny=42.0)
        self.assertEqual(c0["slider_count"], 0)
        self.assertEqual(c2["slider_count"], 2)
        self.assertAlmostEqual(c2["mold_cost_cny"] - c0["mold_cost_cny"], 4400.0, places=2)

    def test_14_volume_curve_5000_cheaper_than_print_and_has_pricing_basis(self):
        res = estimate_volume_production_curve(
            (85.0, 60.0, 20.0),
            [{"designator": "USB1", "side": "left", "z_min_mm": 1.6, "z_max_mm": 5.2}],
            split_z_mm=3.2,
            single_unit_quote_cny=48.0,
            process="sla",
        )
        self.assertEqual(res["pricing_basis"], "parametric_estimate_2026_public_rates")
        self.assertIn("pricing_disclaimer", res)
        self.assertIsNotNone(res["breakeven_qty"])
        self.assertGreater(res["breakeven_qty"], 10)
        pt_5000 = next(p for p in res["curve"] if p["qty"] == 5000)
        self.assertLess(pt_5000["mold_unit_cny"], res["single_unit_quote_cny"])
        self.assertEqual(pt_5000["recommended"], "injection_molding")

    def test_15_fastener_bom_backward_compatible_and_tim_pads_csv(self):
        holes = [{"x_mm": 5.0, "y_mm": 5.0, "diameter_mm": 3.2}] * 4
        bom_legacy = compute_fastener_bom(holes, process="fdm")
        self.assertGreaterEqual(len(bom_legacy["items"]), 2)
        self.assertFalse(any(r["thread"] == "TIM" for r in bom_legacy["items"]))

        bom_tim = compute_fastener_bom(
            holes,
            process="cnc",
            tim_pads=[
                {"designator": "Q1", "width_mm": 10.2, "length_mm": 9.2, "thickness_mm": 1.0, "k_w_mk": 3.0, "pedestal_drop_mm": 6.5}
            ],
        )
        self.assertEqual(bom_tim["tim_pad_count"], 1)
        self.assertTrue(any(r["thread"] == "TIM" and "Q1" in r["item"] for r in bom_tim["items"]))
        with tempfile.TemporaryDirectory() as td:
            csv_p = write_fastener_bom_csv(bom_tim, Path(td) / "bom.csv")
            with csv_p.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(any(r.get("thread") == "TIM" and "Q1" in r.get("item", "") for r in rows))


if __name__ == "__main__":
    unittest.main()
