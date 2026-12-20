"""WP4 Unit & End-to-End Tests for Shell2Eprj v1.0 Autopilot + MCP design_enclosure + X/Y/Z Section HTML."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from shell2eprj import cli, mcp_server
from shell2eprj.autopilot import design_enclosure, run_autopilot
from shell2eprj.eprj3_io import EpcbDocument
from shell2eprj.model_compat import normalize_tool_call

_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_PROJ_DIR = _REPO_ROOT / "tests" / "fixtures" / "industrial_controller_board"
STM32_PROJ_DIR = Path(os.environ["SHELL2EPRJ_STM32_PROJ_DIR"]) if os.environ.get("SHELL2EPRJ_STM32_PROJ_DIR") else Path("")
STM32_STEP = Path(os.environ["SHELL2EPRJ_STM32_STEP"]) if os.environ.get("SHELL2EPRJ_STM32_STEP") else Path("")


class TestWP4Autopilot(unittest.TestCase):
    def test_01_mcp_tool_schema_and_aliases(self) -> None:
        listing = mcp_server.handle_request({"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
        tools = listing["result"]["tools"]
        tool_map = {t["name"]: t for t in tools}
        self.assertIn("design_enclosure", tool_map)
        props = tool_map["design_enclosure"]["inputSchema"]["properties"]
        self.assertLessEqual(len(props), 4, "design_enclosure must expose <= 4 parameters for Chinese/free LLMs")

        # Chinese & hyphen alias + process enum alias
        n1 = normalize_tool_call(
            "一键外壳",
            {"project": "C:/board.eprj3", "process": "铝壳", "output_dir": "C:/out"},
            tools,
        )
        self.assertTrue(n1["compat_ok"], n1)
        self.assertEqual(n1["tool"], "design_enclosure")
        self.assertEqual(n1["arguments"]["process"], "cnc")
        self.assertEqual(n1["arguments"]["eprj3_path"], "C:/board.eprj3")

        n2 = normalize_tool_call(
            "autopilot",
            {"eprj3": "C:/board.eprj3", "process": "光固化"},
            tools,
        )
        self.assertTrue(n2["compat_ok"], n2)
        self.assertEqual(n2["tool"], "design_enclosure")
        self.assertEqual(n2["arguments"]["process"], "sla")

    def test_02_cli_parser_autopilot(self) -> None:
        parser = cli.build_parser()
        args = parser.parse_args(
            ["autopilot", "--eprj3", "board.eprj3", "--process", "cnc", "--strict-models", "--full"]
        )
        self.assertEqual(args.command, "autopilot")
        self.assertEqual(args.process, "cnc")
        self.assertTrue(args.strict_models)
        self.assertTrue(args.full_colored_step)

    @unittest.skipUnless(STM32_PROJ_DIR.is_dir() and STM32_STEP.is_file(), "STM32 FC open-source board fixture required")
    def test_03_autopilot_e2e_stm32_fc_and_mcp_receipt(self) -> None:
        with tempfile.TemporaryDirectory(prefix="s2e_wp4_test_") as td:
            td_p = Path(td)
            proj_copy = td_p / "stm32_copy"
            shutil.copytree(STM32_PROJ_DIR, proj_copy)
            eprj3 = next(proj_copy.glob("*.eprj3"))
            epcb_path = max(proj_copy.rglob("*.epcb2"), key=lambda x: x.stat().st_size)

            # Count original copper traces before autopilot to prove zero copper modification
            doc_before = EpcbDocument.load(epcb_path)
            lines_before = sum(1 for _i, h, _b in doc_before._recs(doc_before.pcb_start_idx) if h.get("type") == "LINE")

            out_dir = td_p / "out_fdm"
            receipt = design_enclosure(
                eprj3_path=str(eprj3),
                out_dir=str(out_dir),
                process="fdm",
                board_step_path=str(STM32_STEP),
            )

            # Compact <2KB receipt contract
            receipt_file = Path(receipt["receipt_path"])
            self.assertTrue(receipt_file.is_file())
            raw_bytes = receipt_file.read_bytes()
            self.assertLess(len(raw_bytes), 2048, f"receipt.json exceeded 2KB: {len(raw_bytes)} bytes")
            parsed = json.loads(raw_bytes.decode("utf-8"))
            self.assertEqual(parsed["schema"], "shell2eprj.receipt.v1")
            self.assertEqual(parsed["status"], "PASS", parsed)
            self.assertEqual(parsed["metrics"]["clashes"], 0)
            self.assertEqual(parsed["metrics"]["vol_mm3"], 0.0)
            self.assertTrue(parsed["metrics"]["manifold_3mf"])
            self.assertTrue(parsed["metrics"]["native_saved"])
            self.assertEqual(parsed["metrics"]["shape"], "polygon_conformal_rounded")
            self.assertGreaterEqual(parsed["metrics"]["ports_carved"], 3, parsed["metrics"])
            self.assertIsNotNone(parsed["metrics"].get("inferred_min_clr_mm"))
            self.assertEqual(parsed["metrics"].get("colored_step_mode"), "full_pcb")

            # Verify all deliverables exist on disk
            for k in ("assembly_step", "colored_sw_step", "print_pack_3mf", "fastener_bom_csv", "preorder_card_png", "html_3d"):
                p = Path(parsed["paths"][k])
                self.assertTrue(p.is_file() and p.stat().st_size > 100, f"Missing/empty deliverable {k}: {p}")

            # Verify Fastener BOM picked up the 4x M3 mounting holes (3.5mm)
            bom_txt = Path(parsed["paths"]["fastener_bom_csv"]).read_text(encoding="utf-8-sig")
            self.assertIn("M3", bom_txt)

            # Verify WP4 X/Y/Z section-cut sliders & click-to-copy exist in offline HTML
            html_txt = Path(parsed["paths"]["html_3d"]).read_text(encoding="utf-8")
            for token in ("clipX", "clipY", "clipZ", "clipReset", "copyCompCoords"):
                self.assertIn(token, html_txt, f"Missing interactive 3D HTML control: {token}")

            # Verify original copper traces untouched & native SHELL written
            doc_after = EpcbDocument.load(epcb_path)
            lines_after = sum(1 for _i, h, _b in doc_after._recs(doc_after.pcb_start_idx) if h.get("type") == "LINE")
            has_shell = any(h.get("type") == "SHELL" for _i, h, _b in doc_after._recs(doc_after.pcb_start_idx))
            self.assertEqual(lines_before, lines_after, "Copper LINE count must remain 100% unchanged!")
            self.assertTrue(has_shell, "Native SHELL record must be written to .epcb2")

            # Verify strict_models=True blocks inferred SMD (L3 on STM32 FC)
            strict_out = td_p / "out_strict"
            strict_res = run_autopilot(
                eprj3_path=eprj3,
                out_dir=strict_out,
                process="cnc",
                board_step_path=STM32_STEP,
                strict_models=True,
            )
            self.assertEqual(strict_res["status"], "PASS_SHELL_WITH_HIGH_RISK_MODEL_BLOCKERS", strict_res)
            self.assertGreater(len(strict_res["blockers"]), 0)
            sem_strict = json.loads((strict_out / "semantic_coverage.json").read_text(encoding="utf-8"))
            strict_des = [x["designator"] for x in sem_strict["unknown_blockers"]]
            self.assertIn("L3", strict_des)

            # Verify MCP JSON-RPC end-to-end call to design_enclosure
            mcp_out = td_p / "out_mcp"
            rpc = mcp_server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 99,
                    "method": "tools/call",
                    "params": {
                        "name": "design_enclosure",
                        "arguments": {
                            "eprj3_path": str(eprj3),
                            "out_dir": str(mcp_out),
                            "process": "sla",
                            "board_step_path": str(STM32_STEP),
                        },
                    },
                }
            )
            self.assertFalse(rpc["result"]["isError"], rpc)
            mcp_payload = json.loads(rpc["result"]["content"][0]["text"])
            self.assertEqual(mcp_payload["status"], "PASS", mcp_payload)
            self.assertLess(mcp_payload["receipt_bytes"], 2048)


    def test_04_self_contained_fixture_autopilot_e2e(self) -> None:
        """Self-contained E2E autopilot test using built-in repo fixture (works on any fresh clone)."""
        import build123d as bd

        with tempfile.TemporaryDirectory(prefix="s2e_wp4_self_") as td:
            td_p = Path(td)
            proj_copy = td_p / "board_copy"
            shutil.copytree(_FIXTURE_PROJ_DIR, proj_copy)
            eprj3 = next(proj_copy.glob("*.eprj3"))
            epcb_path = max(proj_copy.rglob("*.epcb2"), key=lambda x: x.stat().st_size)
            doc = EpcbDocument.load(epcb_path)
            pts = doc.get_board_outline_mm()
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            sub = bd.Pos(0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.8) * bd.Box(
                max(xs) - min(xs), max(ys) - min(ys), 1.6
            )
            solids = [sub]
            for c in doc.list_components():
                solids.append(bd.Pos(c["x_mm"], c["y_mm"], 1.6 + 1.5) * bd.Box(3.0, 3.0, 3.0))
            step_p = td_p / "synth_board.step"
            bd.export_step(bd.Compound(children=solids), str(step_p))

            out_dir = td_p / "out_auto"
            res = design_enclosure(str(eprj3), str(out_dir), process="fdm", board_step_path=str(step_p))
            self.assertEqual(res["status"], "PASS", res)
            self.assertLess(res["receipt_bytes"], 2048)
            self.assertEqual(res["metrics"]["clashes"], 0)
            self.assertTrue(res["metrics"]["manifold_3mf"])
            self.assertTrue(res["metrics"]["native_saved"])
            html_txt = Path(res["paths"]["html_3d"]).read_text(encoding="utf-8")
            self.assertIn("clipX", html_txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
