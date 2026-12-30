"""WP16 unit tests: ECAD native VIA thermal via arrays + POUR dual-side copper pours + 3D FEM k_z coupling + lceda-pro format validate."""

from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.co_design import DEFAULT_EXE, run_co_design  # noqa: E402
from shell2eprj.eprj3_io import EpcbDocument  # noqa: E402


def _wp16_spec() -> dict:
    return {
        "name": "wp16_thermal_via_node",
        "envelope_mm": [80.0, 50.0, 22.0],
        "wall_mm": 2.0,
        "process": "mjf",
        "pcb_layers": 2,
        "t_amb": 25.0,
        "mount": {"screw": "M3", "count": 4},
        "heat_sources": [
            {"id": "U1", "w": 3.6, "size": [10.0, 10.0, 2.2], "tjmax": 105.0},
            {"id": "U2", "w": 1.2, "size": [6.0, 6.0, 1.8], "tjmax": 105.0},
        ],
        "tall_components": [
            {"id": "C_BULK1", "type": "CAP_ELEC_D8", "size": [8.0, 8.0, 9.5]},
        ],
        "connectors": [
            {"id": "J1", "type": "USB-C", "edge": "W", "size": [9.0, 7.5, 3.4]},
            {"id": "J2", "type": "RJ45", "edge": "S", "size": [16.0, 15.5, 11.5]},
        ],
        "enable_thermal_vias": True,
    }


class TestWP16EcadViasAndFemCoupling(unittest.TestCase):
    def test_01_epcb2_writes_native_vias_and_copper_pours_deterministically(self) -> None:
        spec = _wp16_spec()
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1 = run_co_design(spec, d1, validate=False, build_geometry=False, run_fem=True)
            r2 = run_co_design(spec, d2, validate=False, build_geometry=False, run_fem=False)
            self.assertTrue(r1["ok"], r1["receipt"])
            doc = EpcbDocument.load(Path(r1["epcb2_path"]))
            vias = doc.list_thermal_vias_mm()
            self.assertGreaterEqual(len(vias), 20, f"Expected thermal via grid under U1+U2, got {len(vias)}")

            pour_recs = [
                it[2] for it in doc.records[doc.pcb_start_idx :]
                if it[0] == "rec" and it[1].get("type") == "POUR" and str(it[1].get("id") or "").startswith("s2e_v4_tpour_")
            ]
            self.assertGreaterEqual(len(pour_recs), 4, "Expected Top (L1) + Bottom (L2) copper pours for U1 and U2")

            # Byte-identical deterministic .epcb2
            s1 = hashlib.sha256(Path(r1["epcb2_path"]).read_bytes()).hexdigest()
            s2 = hashlib.sha256(Path(r2["epcb2_path"]).read_bytes()).hexdigest()
            self.assertEqual(s1, s2)

            # Coupled 3D FEM verification: thermal vias physically reduce 3D FEM peak temperature!
            fem = r1["fem_cosim"]
            self.assertIsNotNone(fem)
            self.assertTrue(fem["passed_physics_gates"], fem)
            ab = fem["via_ablation"]
            self.assertGreater(ab["temp_drop_c"], 2.0, f"Expected >=2C real 3D FEM cooling from thermal vias, got {ab}")
            self.assertTrue(Path(fem["thermal_3d_fem"]["vtu_path"]).is_file())
            self.assertTrue(Path(fem["structural_3d_fem"]["vtu_path"]).is_file())

    def test_02_lceda_format_validate_zero_errors_with_vias_and_pours(self) -> None:
        if not DEFAULT_EXE.is_file():
            self.skipTest(f"lceda-pro CLI not installed at {DEFAULT_EXE}")
        spec = _wp16_spec()
        with tempfile.TemporaryDirectory() as td:
            res = run_co_design(spec, td, validate=True, build_geometry=False, run_fem=False, exe_path=DEFAULT_EXE)
            self.assertIs(
                res["format_validated"],
                True,
                f"lceda-pro format validate rejected VIA/POUR records: {res.get('format_validate_detail')}",
            )
            self.assertEqual(len((res.get("format_validate_detail") or {}).get("authored_errors") or []), 0)


if __name__ == "__main__":
    unittest.main()
