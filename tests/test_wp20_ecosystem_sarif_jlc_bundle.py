"""WP20 unit tests: shell-intent.v1 schema, OASIS SARIF 2.1.0, jlc_order.zip gates, action.yml & hook."""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.ecosystem_gate import (  # noqa: E402
    SCHEMAS_DIR,
    build_jlc_order_bundle,
    run_ci_gate,
    validate_against_schema,
    validate_sarif_210,
)


class TestWP20EcosystemSarifAndJlcBundle(unittest.TestCase):
    def test_01_clean_project_exits_0_with_valid_sarif_and_jlc_order_zip(self) -> None:
        eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
        with mock.patch.dict(sys.modules, {"build123d": None, "OCP": None}):
            with tempfile.TemporaryDirectory() as td:
                res = run_ci_gate(eprj3, Path(td), process="cnc", wall_thickness_mm=2.0)
                self.assertEqual(res["exit_code"], 0, res)
                self.assertEqual(res["p0_count"], 0)
                self.assertTrue(res["watertight_manifold"])

                # Validate OASIS SARIF 2.1.0 strictly
                sarif_p = Path(res["paths"]["sarif"])
                self.assertTrue(sarif_p.is_file())
                sarif_doc = json.loads(sarif_p.read_text(encoding="utf-8"))
                self.assertEqual(validate_sarif_210(sarif_doc), [])

                # Validate jlc_order.zip structure, manifest schema, and merged BOM
                zip_p = Path(res["paths"]["jlc_order_zip"])
                self.assertTrue(zip_p.is_file())
                with zipfile.ZipFile(zip_p, "r") as zf:
                    names = set(zf.namelist())
                    self.assertTrue(
                        {"manifest.json", "enclosure_tray.stl", "enclosure_assembly.3mf", "assembly_bom.csv", "wall_thickness_report.json"}.issubset(names),
                        names,
                    )
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    m_schema = json.loads((SCHEMAS_DIR / "jlc-order-manifest.v1.schema.json").read_text(encoding="utf-8"))
                    self.assertEqual(validate_against_schema(manifest, m_schema), [])
                    fs = manifest["fastener_spec"]
                    self.assertGreaterEqual(
                        fs["screw_length_mm"],
                        fs["pcb_thickness_mm"] + fs["standoff_height_mm"] + fs["thread_engagement_mm"],
                    )
                    bom_rows = list(csv.DictReader(io.StringIO(zf.read("assembly_bom.csv").decode("utf-8-sig"))))
                    self.assertGreaterEqual(len(bom_rows), 5)
                    self.assertTrue(all("lcsc_part_number" in r for r in bom_rows))

    def test_02_p0_min_wall_violation_blocks_bundle_and_exits_nonzero(self) -> None:
        eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
        with mock.patch.dict(sys.modules, {"build123d": None, "OCP": None}):
            with tempfile.TemporaryDirectory() as td:
                # 0.9 mm wall violates FDM 1.2 mm floor -> must emit SARIF error, block jlc_order.zip, exit 2
                res = run_ci_gate(eprj3, Path(td), process="fdm", wall_thickness_mm=0.9)
                self.assertEqual(res["exit_code"], 2, res)
                self.assertGreaterEqual(res["p0_count"], 1)
                self.assertIsNone(res["paths"]["jlc_order_zip"])
                sarif_doc = json.loads(Path(res["paths"]["sarif"]).read_text(encoding="utf-8"))
                self.assertEqual(validate_sarif_210(sarif_doc), [])
                rule_ids = [r["ruleId"] for r in sarif_doc["runs"][0]["results"]]
                self.assertIn("S2E001", rule_ids)

    def test_03_short_screw_length_rejected_by_bundle_builder(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dummy_stl = Path(td) / "a.stl"
            dummy_3mf = Path(td) / "a.3mf"
            dummy_stl.write_bytes(b"solid")
            dummy_3mf.write_bytes(b"PK")
            with self.assertRaises(ValueError):
                build_jlc_order_bundle(
                    Path(td) / "bad.zip",
                    board_id="b",
                    process="fdm",
                    wall_thickness_mm=2.0,
                    stl_path=dummy_stl,
                    threemf_path=dummy_3mf,
                    dfam_report={},
                    tray_topology={"is_watertight_manifold": True, "volume_cm3": 10.0},
                    pcb_thickness_mm=1.6,
                    standoff_height_mm=3.0,
                    thread_engagement_mm=3.0,
                    screw_length_mm=5.0,  # too short (< 7.6 mm)!
                )

    def test_04_post_export_hook_with_shell_intent_v1_and_action_yml(self) -> None:
        action_p = ROOT / "action.yml"
        self.assertTrue(action_p.is_file())
        act_txt = action_p.read_text(encoding="utf-8")
        self.assertIn("shell2eprj.cli ci-gate", act_txt)
        self.assertIn("shell2eprj.sarif.json", act_txt)

        snap = ROOT / "benchmarks" / "oss_boards_snapshots" / "04_STM32_FC.board_snapshot.json"
        with tempfile.TemporaryDirectory() as td:
            intent_p = Path(td) / "intent.json"
            intent_p.write_text(
                json.dumps(
                    {
                        "schema_version": "shell-intent.v1",
                        "project_path": str(snap),
                        "out_dir": str(Path(td) / "hook_out"),
                        "process": "cnc",
                        "wall_thickness_mm": 2.0,
                        "caller_agent": "easyeda-agent",
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "lceda_post_export_hook.py"), "--intent", str(intent_p)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["exit_code"], 0)
            self.assertTrue(Path(payload["paths"]["jlc_order_zip"]).is_file())
            self.assertTrue(Path(payload["paths"]["sarif"]).is_file())


if __name__ == "__main__":
    unittest.main()
