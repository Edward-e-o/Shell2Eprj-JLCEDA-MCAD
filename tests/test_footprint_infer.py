"""Unit tests for WP2 semantic missing-3D-model classification & IPC-7351 height inference."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.footprint_infer import (
    classify_component_missing,
    infer_missing_coverage,
    load_pkg_height_table,
)


class TestFootprintInfer(unittest.TestCase):
    def test_01_table_loads_valid_rules(self) -> None:
        rules = load_pkg_height_table()
        self.assertGreaterEqual(len(rules), 20)
        for r in rules:
            self.assertAlmostEqual(r["max_height_mm"] + r["margin_mm"], r["inferred_height_mm"], places=2)

    def test_02_testpoint_and_fiducial_exact_none(self) -> None:
        for comp in (
            {"designator": "TP1", "footprint": "Test-Point-0.5mm"},
            {"designator": "GND", "footprint": "Test-Point-0.5mm"},
            {"designator": "TP5", "footprint": ""},
            {"designator": "FID1", "footprint": "FIDUCIAL_1MM"},
            {"designator": "MH1", "footprint": "MountingHole_3.2mm_M3"},
        ):
            r = classify_component_missing(comp)
            self.assertEqual(r["confidence"], "exact-none", msg=comp)
            self.assertEqual(r["inferred_height_mm"], 0.0)
            self.assertFalse(r["blocks_gate"])

    def test_03_solderpad_and_typo_soldeerpad_exact_none(self) -> None:
        for fp in ("SDPAD", "SOLDEERPAD", "SOLDERPAD", "PAD-SMD-1"):
            r = classify_component_missing({"designator": "RX1", "footprint": fp})
            self.assertEqual(r["confidence"], "exact-none", msg=fp)
            self.assertFalse(r["blocks_gate"])

    def test_04_standard_chip_passives_inferred(self) -> None:
        for des, fp, exp_min, exp_max in [
            ("R1", "R0402", 0.7, 0.9),
            ("C2", "C_0603_1608Metric", 1.0, 1.3),
            ("R9", "RES-SMD_0805", 1.5, 1.8),
            ("C10", "CAP-SMD_1206", 1.9, 2.2),
        ]:
            r = classify_component_missing({"designator": des, "footprint": fp})
            self.assertEqual(r["confidence"], "inferred", msg=fp)
            self.assertFalse(r["blocks_gate"])
            self.assertGreaterEqual(r["inferred_height_mm"], exp_min)
            self.assertLessEqual(r["inferred_height_mm"], exp_max)

    def test_05_smd_led_and_inductor_inferred(self) -> None:
        r_led = classify_component_missing({"designator": "LED2", "footprint": "LED-SMD_L1.0-W0.5_FC-F1005UGK"})
        self.assertEqual(r_led["confidence"], "inferred")
        self.assertFalse(r_led["blocks_gate"])
        self.assertLessEqual(r_led["inferred_height_mm"], 1.2)

        r_ind = classify_component_missing({"designator": "L3", "footprint": "IND-SMD_L4.4-W4.2_PSPMAA0412"})
        self.assertEqual(r_ind["confidence"], "inferred")
        self.assertFalse(r_ind["blocks_gate"])
        self.assertGreaterEqual(r_ind["inferred_height_mm"], 1.4)

    def test_06_semiconductor_packages_inferred(self) -> None:
        for des, fp in [
            ("Q1", "SOT-23-3_L2.9-W1.3"),
            ("U2", "SOIC-8_3.9x4.9mm"),
            ("U3", "QFN-32_5x5mm"),
            ("U4", "LQFP-64_10x10mm"),
            ("Q2", "TO-252-2_DPAK"),
            ("D1", "SMA_DO-214AC"),
        ]:
            r = classify_component_missing({"designator": des, "footprint": fp})
            self.assertEqual(r["confidence"], "inferred", msg=fp)
            self.assertFalse(r["blocks_gate"])
            self.assertGreater(r["inferred_height_mm"], 1.0)

    def test_07_high_risk_usb_switch_connector_always_blocked(self) -> None:
        for comp in [
            {"designator": "SW1", "footprint": "SW-SMD_L3.9-W3.0_TS-1088-AR02026"},
            {"designator": "USBC1", "footprint": "USB-C-SMD_TYPE-C-16P"},
            {"designator": "J3", "footprint": "HDR-TH_4P-P2.54"},
            {"designator": "CN1", "footprint": "SCREW-TERM-2P"},
            {"designator": "U22", "footprint": "ESP32-C3-WROOM-02"},
            {"designator": "C30", "footprint": "CAP-TH_ELECTROLYTIC_D8x10"},
            {"designator": "ANT1", "footprint": "SMA-EDGE-CONN"},
            {"designator": "BT1", "footprint": "BATTERY_CR2032"},
        ]:
            r = classify_component_missing(comp)
            self.assertEqual(r["confidence"], "high-risk-blocked", msg=comp)
            self.assertTrue(r["blocks_gate"], msg=comp)
            self.assertIsNone(r["inferred_height_mm"])

    def test_08_unknown_footprint_conservatively_blocked(self) -> None:
        r = classify_component_missing({"designator": "X99", "footprint": "CUSTOM_WEIRD_BRACKET_V7"})
        self.assertEqual(r["confidence"], "unknown-blocked")
        self.assertTrue(r["blocks_gate"])

    def test_09_strict_models_flag_restores_legacy_blocking(self) -> None:
        cov = {
            "total_components": 10,
            "mapped_count": 8,
            "overridden_count": 0,
            "coverage_ratio": 0.8,
            "components": [
                {"designator": f"R{i}", "status": "mapped", "footprint": "0603"} for i in range(1, 9)
            ]
            + [
                {"designator": "TP1", "status": "no_model", "footprint": "Test-Point-0.5mm"},
                {"designator": "R9", "status": "no_model", "footprint": "0603"},
            ],
        }
        smart = infer_missing_coverage(cov, strict_models=False)
        self.assertTrue(smart["semantic_gate_pass"])
        self.assertEqual(smart["effective_blocker_count"], 0)
        self.assertIn("R9", smart["synthetic_height_overrides"])

        strict = infer_missing_coverage(cov, strict_models=True)
        self.assertFalse(strict["semantic_gate_pass"])
        self.assertEqual(strict["effective_blocker_count"], 2)

    def test_10_real_4_github_open_source_boards_benchmark(self) -> None:
        import os

        bench_env = os.environ.get("SHELL2EPRJ_BENCH_DIR", "").strip()
        if not bench_env:
            return
        bench = Path(bench_env)
        boards = [
            ("01_BLDC_ESC_131parts", 0, True),
            ("02_YHorizon_Robot_126parts", 0, True),
            ("03_Aurora_6Layer_259parts", 1, False),  # SW1 MUST stay blocked!
            ("04_STM32_Flight_Controller", 0, True),
        ]
        for bname, exp_blockers, exp_pass in boards:
            p = bench / bname / "enclosure_out" / "coverage_report.json"
            if not p.exists():
                continue
            cov = json.loads(p.read_text(encoding="utf-8"))
            # For Aurora, test WITHOUT artificial SW1 manual override so we prove SW1 stays strictly blocked!
            if bname == "03_Aurora_6Layer_259parts":
                for c in cov.get("components", []):
                    if c.get("designator") == "SW1":
                        c["override_applied"] = False
                        c["status"] = "no_model"
                cov["overridden_count"] = 0
            res = infer_missing_coverage(cov, strict_models=False)
            print(
                f"  [REAL BOARD {bname}] raw={res['raw_coverage_pct']}% ({res['raw_missing_count']} missing) "
                f"-> eff={res['effective_coverage_pct']}% | exact_none={res['exact_none_count']} "
                f"inferred={res['inferred_count']} high_risk_blockers={res['high_risk_blocker_count']} "
                f"pass={res['semantic_gate_pass']}"
            )
            self.assertEqual(res["effective_blocker_count"], exp_blockers, msg=bname)
            self.assertEqual(res["semantic_gate_pass"], exp_pass, msg=bname)
            if bname == "03_Aurora_6Layer_259parts":
                self.assertEqual([x["designator"] for x in res["high_risk_blockers"]], ["SW1"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
