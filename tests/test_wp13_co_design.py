"""WP13 unit tests: deterministic system-spec -> .eprj3 skeleton + 4-scheme Pareto & 2->0 overflow resolution."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.co_design import DEFAULT_EXE, run_co_design, solve_codesign_layout  # noqa: E402
from shell2eprj.eprj3_io import EpcbDocument  # noqa: E402


def _overflow_spec() -> dict:
    """80x45x22 mm compact industrial node (ESP32-DevKitC class envelope) with USB-C + RJ45 on 45 mm short edge."""
    return {
        "name": "compact_edge_node",
        "envelope_mm": [80.0, 45.0, 22.0],
        "wall_mm": 2.0,
        "process": "fdm",
        "pcb_layers": 4,
        "t_amb": 25.0,
        "mount": {"screw": "M3", "count": 4},
        "heat_sources": [
            {"id": "U1", "w": 2.4, "size": [10.0, 10.0, 2.2], "tjmax": 105.0},
            {"id": "U2", "w": 0.9, "size": [6.0, 6.0, 1.8], "tjmax": 105.0},
        ],
        "connectors": [
            {"id": "J1", "type": "USB-C", "edge": "W", "size": [9.0, 7.5, 3.4]},
            {"id": "J2", "type": "RJ45", "edge": "W", "size": [16.0, 15.5, 11.5]},
        ],
    }


def _clean_spec() -> dict:
    return {
        "name": "clean_controller",
        "envelope_mm": [80.0, 60.0, 22.0],
        "wall_mm": 2.0,
        "process": "fdm",
        "pcb_layers": 4,
        "t_amb": 25.0,
        "mount": {"screw": "M3", "count": 4},
        "heat_sources": [
            {"id": "U1", "w": 2.8, "size": [10.0, 10.0, 2.2], "tjmax": 105.0},
        ],
        "connectors": [
            {"id": "J1", "type": "USB-C", "edge": "W", "size": [9.0, 7.5, 3.4]},
            {"id": "J2", "type": "JST-XH", "edge": "S", "size": [10.0, 6.0, 5.5]},
        ],
    }


class TestWp13CoDesign(unittest.TestCase):
    def test_01_envelope_too_small_returns_error_code(self) -> None:
        bad = _clean_spec()
        bad["envelope_mm"] = [18.0, 18.0, 15.0]
        res = solve_codesign_layout(bad)
        self.assertFalse(res["ok"])
        self.assertEqual(res["errors"][0]["code"], "E_ENVELOPE_TOO_SMALL")

    def test_02_edge_overflow_detects_2_and_relocates_to_0(self) -> None:
        spec = _overflow_spec()
        before = solve_codesign_layout(spec, auto_relocate_overflow=False)
        self.assertFalse(before["ok"])
        self.assertEqual(before["overflow_before"], 2, before)
        self.assertEqual(before["overflow_after"], 2, before)
        self.assertTrue(all(e["code"] == "E_EDGE_OVERFLOW" for e in before["errors"]))

        after = solve_codesign_layout(spec, auto_relocate_overflow=True)
        self.assertTrue(after["ok"], after["errors"])
        self.assertEqual(after["overflow_before"], 2)
        self.assertEqual(after["overflow_after"], 0)
        self.assertGreaterEqual(len(after["relocated_connectors"]), 1)
        rel_j2 = next(r for r in after["relocated_connectors"] if r["connector_id"] == "J2")
        self.assertEqual(rel_j2["from_edge"], "W")
        self.assertIn(rel_j2["to_edge"], ("N", "S"))

    def test_03_deterministic_byte_identical_epcb2_across_runs(self) -> None:
        spec = _clean_spec()
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1 = run_co_design(spec, d1, validate=False, build_geometry=False)
            r2 = run_co_design(spec, d2, validate=False, build_geometry=False)
            self.assertTrue(r1["ok"], r1["receipt"])
            self.assertTrue(r2["ok"], r2["receipt"])
            self.assertEqual(r1["layout"]["layout_sha256"], r2["layout"]["layout_sha256"])
            b1 = Path(r1["epcb2_path"]).read_bytes()
            b2 = Path(r2["epcb2_path"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(b1).hexdigest(),
                hashlib.sha256(b2).hexdigest(),
                "Repeated co-design runs with identical input must produce byte-identical .epcb2",
            )

    def test_04_epcb2_contains_outline_holes_keepouts_height_and_tim(self) -> None:
        spec = _clean_spec()
        with tempfile.TemporaryDirectory() as td:
            res = run_co_design(spec, td, validate=False, build_geometry=False)
            self.assertTrue(res["ok"])
            doc = EpcbDocument.load(Path(res["epcb2_path"]))
            outline = doc.get_board_outline_mm()
            self.assertGreaterEqual(len(outline), 4)
            holes = doc.list_mounting_holes_mm()
            self.assertEqual(len(holes), 4, f"Expected 4 M3 holes written back, got {holes}")
            for h in holes:
                self.assertAlmostEqual(h["diameter_mm"], 3.2, delta=0.05)

            rec_types = [it[1].get("type") for it in doc.records[doc.pcb_start_idx :] if it[0] == "rec"]
            self.assertIn("REGION", rec_types)
            self.assertIn("RULE", rec_types)
            self.assertIn("RULE_SELECTOR", rec_types)
            self.assertIn("STRING", rec_types)

    def test_05_receipt_under_2kb_and_html_has_assumed_badge(self) -> None:
        spec = _overflow_spec()
        with tempfile.TemporaryDirectory() as td:
            res = run_co_design(spec, td, validate=False, build_geometry=False, auto_relocate_overflow=True)
            self.assertTrue(res["ok"], res["receipt"])
            rec_path = Path(res["receipt_path"])
            self.assertTrue(rec_path.is_file())
            self.assertLessEqual(rec_path.stat().st_size, 2048)
            self.assertEqual(res["receipt"]["overflow_before"], 2)
            self.assertEqual(res["receipt"]["overflow_after"], 0)
            self.assertEqual(len(res["receipt"]["shells"]), 4)
            html_path = Path(res["pareto"]["paths"]["html_3d"])
            self.assertTrue(html_path.is_file())
            html_txt = html_path.read_text(encoding="utf-8")
            self.assertIn("ASSUMED", html_txt)
            self.assertIn("Pareto", html_txt)

    def test_06_real_lceda_format_validate_zero_errors_when_installed(self) -> None:
        if not DEFAULT_EXE.is_file():
            self.skipTest(f"lceda-pro CLI not present at {DEFAULT_EXE}")
        spec = _overflow_spec()
        with tempfile.TemporaryDirectory() as td:
            res = run_co_design(
                spec,
                td,
                validate=True,
                build_geometry=False,
                auto_relocate_overflow=True,
                exe_path=DEFAULT_EXE,
            )
            self.assertIs(
                res["format_validated"],
                True,
                f"lceda-pro format validate failed: {res.get('format_validate_detail')}",
            )
            self.assertEqual(
                len((res.get("format_validate_detail") or {}).get("authored_errors") or []),
                0,
                res.get("format_validate_detail"),
            )
            self.assertTrue(res["ok"], res["receipt"])


if __name__ == "__main__":
    unittest.main()
