"""WP14 unit tests: Mixed-variable NSGA-II multi-objective Pareto optimizer & mold-slider-minimizing port rearrangement."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.nsga2_optimizer import (  # noqa: E402
    optimize_port_layout_for_mold,
    run_nsga2_coopt,
)


def _sample_board():
    comps = [
        {"designator": "U1", "name": "MCU_SOC", "footprint": "QFN-48", "x_mm": 32.0, "y_mm": 22.0,
         "width_mm": 9.0, "length_mm": 9.0, "height_mm": 1.6, "power_w": 2.6},
        {"designator": "U2", "name": "BUCK_REG", "footprint": "SOIC-8", "x_mm": 18.0, "y_mm": 15.0,
         "width_mm": 6.0, "length_mm": 5.0, "height_mm": 1.8, "power_w": 1.4},
        {"designator": "C_TALL", "name": "CAP_ELEC", "footprint": "CAP-D10", "x_mm": 50.0, "y_mm": 25.0,
         "width_mm": 10.0, "length_mm": 10.0, "height_mm": 10.5, "power_w": 0.05},
    ]
    outline = [(0.0, 0.0), (65.0, 0.0), (65.0, 42.0), (0.0, 42.0)]
    ports = [
        {"designator": "J_USB", "side": "left", "width_mm": 9.6, "height_mm": 3.6, "z_min_mm": 1.6, "z_max_mm": 5.2},
        {"designator": "J_AUX1", "side": "right", "width_mm": 11.0, "height_mm": 3.6, "z_min_mm": 7.0, "z_max_mm": 10.6},
        {"designator": "J_AUX2", "side": "back", "width_mm": 9.5, "height_mm": 3.6, "z_min_mm": 7.2, "z_max_mm": 10.8},
    ]
    return comps, outline, ports


class TestWP14Nsga2AndSliders(unittest.TestCase):
    def test_01_slider_minimizing_port_rearrange_reduces_2_to_1_and_0(self) -> None:
        _c, _o, ports = _sample_board()
        box = (0.0, 0.0, 65.0, 42.0)

        # Mode 1: consolidate trapped high-Z ports on right + back onto ONE shared slider side -> 2 -> 1 (-2200 CNY)
        m1 = optimize_port_layout_for_mold(ports, box, default_split_z_mm=3.1, consolidation_mode=1)
        self.assertEqual(m1["sliders_before"], 2, m1)
        self.assertLessEqual(m1["sliders_after"], 1, m1)
        self.assertGreaterEqual(m1["mold_saved_cny"], 2200.0, m1)
        self.assertEqual(m1["overflow_after"], 0, m1)

        # Mode 2: align trapped ports' Z-span to parting plane -> 2 -> 0 (-4400 CNY)
        m2 = optimize_port_layout_for_mold(ports, box, default_split_z_mm=3.1, consolidation_mode=2)
        self.assertEqual(m2["sliders_before"], 2, m2)
        self.assertEqual(m2["sliders_after"], 0, m2)
        self.assertEqual(m2["mold_saved_cny"], 4400.0, m2)
        self.assertEqual(m2["overflow_after"], 0, m2)

    def test_02_nsga2_finds_rich_feasible_pareto_front_and_monotonic_hypervolume(self) -> None:
        comps, outline, ports = _sample_board()
        with tempfile.TemporaryDirectory() as td:
            res = run_nsga2_coopt(
                components=comps,
                outline_points_mm=outline,
                side_ports_mm=ports,
                board_name="wp14_test",
                pop_size=32,
                generations=24,
                seed=42,
                out_dir=td,
            )
            self.assertGreaterEqual(res["feasible_front_size"], 8, res["receipt"])
            self.assertEqual(len(res["top4_representatives"]), 4)
            # Strict non-dominance check across entire archive
            front = res["pareto_front"]
            for i in range(len(front)):
                self.assertTrue(front[i]["feasible"])
                self.assertLessEqual(front[i]["metrics"]["max_wall_c"], front[i]["metrics"]["hdt_c"] + 1e-6)
                for j in range(len(front)):
                    if i == j:
                        continue
                    oi, oj = front[i]["obj"], front[j]["obj"]
                    dom = all(a <= b + 1e-9 for a, b in zip(oi, oj)) and any(a < b - 1e-9 for a, b in zip(oi, oj))
                    self.assertFalse(dom, f"Front member {i} dominates {j}")
            # Monotonic non-decreasing Hypervolume history
            hv = res["hypervolume"]["history"]
            self.assertEqual(len(hv), 25)
            for a, b in zip(hv, hv[1:]):
                self.assertGreaterEqual(b, a - 1e-6, f"Hypervolume regressed: {a} -> {b}")
            self.assertGreaterEqual(res["hypervolume"]["final"], res["hypervolume"]["initial"])
            self.assertLessEqual(res["receipt_bytes"], 2048)

    def test_03_nsga2_is_100pct_deterministic_with_same_seed(self) -> None:
        comps, outline, ports = _sample_board()
        r1 = run_nsga2_coopt(components=comps, outline_points_mm=outline, side_ports_mm=ports, pop_size=20, generations=10, seed=7)
        r2 = run_nsga2_coopt(components=comps, outline_points_mm=outline, side_ports_mm=ports, pop_size=20, generations=10, seed=7)
        self.assertEqual(r1["hypervolume"]["history"], r2["hypervolume"]["history"])
        self.assertEqual(r1["feasible_front_size"], r2["feasible_front_size"])
        self.assertEqual(
            [x["obj"] for x in r1["top4_representatives"]],
            [x["obj"] for x in r2["top4_representatives"]],
        )

    def test_04_dynamic_constraints_shrink_and_power2x_shift_pareto_front(self) -> None:
        comps, outline, ports = _sample_board()
        base = run_nsga2_coopt(components=comps, outline_points_mm=outline, side_ports_mm=ports, pop_size=24, generations=14, seed=42)
        shrunk = run_nsga2_coopt(components=comps, outline_points_mm=outline, side_ports_mm=ports, shrink_target_pct=20.0, pop_size=24, generations=14, seed=42)
        hot = run_nsga2_coopt(components=comps, outline_points_mm=outline, side_ports_mm=ports, power_multiplier=2.0, pop_size=24, generations=14, seed=42)

        min_vol_base = min(s["metrics"]["outer_volume_cm3"] for s in base["pareto_front"])
        min_vol_shrunk = min(s["metrics"]["outer_volume_cm3"] for s in shrunk["pareto_front"])
        self.assertLess(min_vol_shrunk, min_vol_base, f"Expected shrink min vol {min_vol_shrunk} < {min_vol_base}")

        min_tj_base = min(s["metrics"]["max_tj_c"] for s in base["pareto_front"])
        min_tj_hot = min(s["metrics"]["max_tj_c"] for s in hot["pareto_front"])
        self.assertGreater(min_tj_hot, min_tj_base, f"Expected 2x power min Tj {min_tj_hot} > {min_tj_base}")


if __name__ == "__main__":
    unittest.main()
