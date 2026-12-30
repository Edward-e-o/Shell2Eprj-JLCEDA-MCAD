"""WP19 unit tests: 3D Hex8 FEM 5 textbook analytical V&V benchmarks + 6-board 1D/3D Kendall tau consistency."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.sim_fem.vv_benchmarks import (  # noqa: E402
    run_all_fem_vv_benchmarks,
    run_benchmark_1d_3d_ranking_consistency,
    run_benchmark_1d_plane_wall,
    run_benchmark_cantilever_beam,
    run_benchmark_elastic_patch_test,
    run_benchmark_mms_convergence,
    run_benchmark_multilayer_series,
)


class TestWP19FemVV(unittest.TestCase):
    def test_01_1d_plane_wall_exact_linear(self) -> None:
        r = run_benchmark_1d_plane_wall()
        self.assertTrue(r["passed"], r)
        self.assertLess(r["max_abs_error_c"], 1e-10)

    def test_02_multilayer_series_composite_wall(self) -> None:
        r = run_benchmark_multilayer_series()
        self.assertTrue(r["passed"], r)
        self.assertLess(r["max_abs_error_c"], 1e-10)

    def test_03_elastic_constant_strain_patch_test(self) -> None:
        r = run_benchmark_elastic_patch_test()
        self.assertTrue(r["passed"], r)
        self.assertLess(r["max_disp_error_mm"], 1e-10)
        self.assertLess(r["max_stress_error_mpa"], 1e-7)

    def test_04_mms_l2_convergence_order_o_h2(self) -> None:
        r = run_benchmark_mms_convergence()
        self.assertTrue(r["passed"], r)
        self.assertGreaterEqual(r["order_8_to_12"], 1.90)
        self.assertLessEqual(r["order_8_to_12"], 2.10)

    def test_05_cantilever_beam_deflection_and_bending_stress(self) -> None:
        r = run_benchmark_cantilever_beam()
        self.assertTrue(r["passed"], r)
        self.assertLess(r["deflection_error_pct"], 2.0)
        self.assertLess(r["stress_error_pct"], 2.0)

    def test_06_6boards_1d_vs_3d_ranking_consistency_and_report(self) -> None:
        summary = run_all_fem_vv_benchmarks(ROOT, report_path=ROOT / "docs" / "FEM_VV_REPORT.md")
        self.assertTrue(summary["all_passed"], summary)
        v6 = next(x for x in summary["benchmarks"] if x["id"] == "V6_1D_3D_RANK_CONSISTENCY")
        self.assertGreaterEqual(v6["kendall_tau"], 0.80, v6)
        self.assertTrue((ROOT / "docs" / "FEM_VV_REPORT.md").is_file())


if __name__ == "__main__":
    unittest.main()
