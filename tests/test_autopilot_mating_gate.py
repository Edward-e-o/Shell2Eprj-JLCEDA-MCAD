"""Unit tests for v2.1 autopilot mating_envelope self-heal & PASS gate enforcement."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Allow running pure-logic autopilot gate tests on standard Python without build123d (e.g., CI verify-fast)
try:
    import build123d  # noqa: F401
except ModuleNotFoundError:
    sys.modules["build123d"] = MagicMock()

from shell2eprj import autopilot


class _DummyEpcb:
    def upsert_native_shell_mm(self, **_kwargs):
        return None

    def save(self):
        return None


def _make_fake_ctx(tmp_root: Path, initial_port_width: float = 7.0) -> dict:
    fake_step = tmp_root / "board.step"
    fake_step.write_text("ISO-10303-21;END-ISO-10303-21;", encoding="utf-8")
    return {
        "ok": True,
        "proj_name": "mating_gate_board",
        "proc_key": "fdm",
        "preset": {"xy_fit_clearance_mm": 0.55, "port_tol_mm": 0.25},
        "epcb": _DummyEpcb(),
        "comps_meta": [{"designator": "USB1", "footprint": "USB-C-16P", "name": "TYPE-C"}],
        "mounting_holes": [{"x_mm": 4.0, "y_mm": 4.0, "diameter_mm": 3.0}],
        "pcb_thickness": 1.6,
        "step_p": fake_step,
        "grouped": {
            "USB1": {
                "bbox": {
                    "min_x": 0.0,
                    "max_x": 9.0,
                    "min_y": 15.0,
                    "max_y": 24.0,
                    "min_z": 1.6,
                    "max_z": 4.8,
                }
            }
        },
        "effective_outline": [(0.0, 0.0), (50.0, 0.0), (50.0, 40.0), (0.0, 40.0)],
        "cov_raw": {"mapped_count": 1, "total_components": 1, "coverage_ratio": 1.0, "incomplete": False},
        "sem_cov": {
            "semantic_gate_pass": True,
            "effective_coverage_ratio": 1.0,
            "raw_coverage_pct": 100.0,
            "effective_coverage_pct": 100.0,
            "mapped_count": 1,
            "overridden_count": 0,
            "inferred_count": 0,
            "exact_none_count": 0,
            "physical_components": 1,
            "high_risk_blockers": [],
            "unknown_blockers": [],
            "synthetic_height_overrides": {},
        },
        "ports_info": {
            "side_ports": [
                {
                    "designator": "USB1",
                    "kind": "usb_c",
                    "edge": "left",
                    "side": "left",
                    "outward_normal": [-1.0, 0.0],
                    "anchor_xy_mm": [0.0, 19.5],
                    "width_mm": initial_port_width,
                    "height_mm": 3.0,
                    "z_min_mm": 1.6,
                }
            ],
            "top_cutouts": [],
            "port_candidates_unresolved": [],
        },
        "max_top_comp": 8.0,
        "bot_clr": 3.0,
        "wall_thickness_mm": 2.0,
        "extra_xy": 0.0,
    }


def _fake_generate_shell(spec, out_dir: Path, **_kwargs):
    out_dir.mkdir(parents=True, exist_ok=True)
    asm = out_dir / "enclosure_assembly.step"
    asm.write_text("DUMMY", encoding="utf-8")
    p3mf = out_dir / "enclosure_print_pack.3mf"
    p3mf.write_text("DUMMY", encoding="utf-8")
    return {
        "ok": True,
        "shell_shape_kind": "rect",
        "process": spec.process,
        "wall_thickness_mm": spec.wall_thickness_mm,
        "carved_side_ports": [p.get("designator", "P") for p in (spec.side_ports_mm or [])],
        "carved_top_cutouts": [],
        "bbox_mm": {"min_x": -2.5, "max_x": 52.5, "min_y": -2.5, "max_y": 42.5, "min_z": -5.0, "max_z": 13.0},
        "z_bounds_mm": {"bottom_outer": -5.0, "bottom_inner": -3.0, "top_inner": 11.0, "top_outer": 13.0},
        "assembly_step": str(asm),
        "colored_assembly_step": None,
        "colored_step_mode": "lite_envelope",
        "print_pack_3mf": {"path": str(p3mf), "all_manifold": True},
    }


def _zero_interference(*_args, **_kwargs):
    return {
        "shell_collision_count": 0,
        "substrate_collision_count": 0,
        "total_interference_volume_mm3": 0.0,
        "shell_collisions": [],
        "substrate_collisions": [],
    }


class TestAutopilotMatingGate(unittest.TestCase):
    def test_01_narrow_port_mating_clash_self_heals_in_autopilot(self):
        """A narrow USB1 cutout triggers MATING_ENVELOPE_CLASH inside _eval_once, heals via expand_port_cutout, and passes."""
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = _make_fake_ctx(out_dir, initial_port_width=7.0)
            seen_widths: list[float] = []

            def _fake_mating(ports_info, _shell_res, _grouped, _wall):
                sp = (ports_info.get("side_ports") or [])[0]
                w = float(sp["width_mm"])
                seen_widths.append(w)
                if w < 8.5:
                    return {
                        "collision_count": 1,
                        "mating_collisions": [
                            {
                                "designator": "USB1",
                                "volume_mm3": 14.25,
                                "recommended_expand_w_mm": 2.0,
                                "recommended_expand_h_mm": 1.0,
                                "reason": "plug_overmold_hits_narrow_cutout",
                            }
                        ],
                    }
                return {"collision_count": 0, "mating_collisions": []}

            with (
                patch.object(autopilot, "_prepare_board_context", return_value=ctx),
                patch.object(autopilot, "generate_conformal_enclosure", side_effect=_fake_generate_shell),
                patch.object(autopilot, "check_3d_interferences", side_effect=_zero_interference),
                patch.object(autopilot, "_optional_mating_check", side_effect=_fake_mating),
                patch.object(autopilot, "_optional_dfam_quote", return_value=None),
                patch.object(autopilot, "render_preorder_card", return_value={"png": str(out_dir / "card.png")}),
                patch.object(autopilot, "generate_3d_html_report", return_value=out_dir / "rep.html"),
            ):
                receipt = autopilot.run_autopilot(out_dir / "dummy.eprj3", out_dir=out_dir, process="fdm")

            self.assertGreaterEqual(len(seen_widths), 2, "Expected ECIP heal loop to re-evaluate after expanding port")
            self.assertGreater(seen_widths[-1], seen_widths[0], "Port width must expand during mating self-heal")
            self.assertEqual(receipt["status"], "PASS")
            self.assertEqual(receipt["metrics"]["mating_clashes"], 0)
            self.assertEqual(receipt["blockers"], [])

    def test_02_unhealable_mating_clash_strictly_blocks_pass(self):
        """Persistent mating_clashes > 0 MUST block PASS in both receipt and preorder card."""
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = _make_fake_ctx(out_dir, initial_port_width=9.5)
            captured_card: dict = {}

            def _always_mating_clash(_ports_info, _shell_res, _grouped, _wall):
                return {
                    "collision_count": 1,
                    "mating_collisions": [
                        {
                            "designator": "USB1",
                            "volume_mm3": 18.5,
                            "reason": "cable_bend_hits_external_wall",
                        }
                    ],
                }

            def _capture_card(payload, **_kwargs):
                captured_card.update(payload)
                return {"png": str(out_dir / "card.png")}

            with (
                patch.object(autopilot, "_prepare_board_context", return_value=ctx),
                patch.object(autopilot, "generate_conformal_enclosure", side_effect=_fake_generate_shell),
                patch.object(autopilot, "check_3d_interferences", side_effect=_zero_interference),
                patch.object(autopilot, "_optional_mating_check", side_effect=_always_mating_clash),
                patch.object(autopilot, "_optional_dfam_quote", return_value=None),
                patch.object(autopilot, "render_preorder_card", side_effect=_capture_card),
                patch.object(autopilot, "generate_3d_html_report", return_value=out_dir / "rep.html"),
            ):
                receipt = autopilot.run_autopilot(out_dir / "dummy.eprj3", out_dir=out_dir, process="fdm")

            self.assertEqual(receipt["status"], "BLOCKED_MATING_CLASH")
            self.assertNotEqual(receipt["status"], "PASS")
            self.assertEqual(receipt["metrics"]["mating_clashes"], 1)
            self.assertTrue(any(b.startswith("MATING_CLASH:USB1") for b in receipt["blockers"]), receipt["blockers"])
            self.assertEqual(captured_card["status"], "BLOCKED")
            self.assertEqual(captured_card["mating_collision_count"], 1)

            # Verify full report persisted on disk matches blocked status
            full_rep = json.loads((out_dir / "autopilot_full_report.json").read_text(encoding="utf-8"))
            self.assertEqual(full_rep["status"], "BLOCKED_MATING_CLASH")

    def test_03_simultaneous_shell_and_mating_clash_reports_both(self):
        """When both static shell clash and mating clash remain, status is BLOCKED_CLASH and blockers include both."""
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = _make_fake_ctx(out_dir, initial_port_width=9.5)

            def _shell_clash(*_args, **_kwargs):
                return {
                    "shell_collision_count": 1,
                    "substrate_collision_count": 0,
                    "total_interference_volume_mm3": 42.0,
                    "shell_collisions": [
                        {
                            "designator": "SW1",
                            "intersection_volume_mm3": 42.0,
                            "z_intrusion_mm": 2.5,
                        }
                    ],
                    "substrate_collisions": [],
                }

            def _mating_clash(_ports_info, _shell_res, _grouped, _wall):
                return {
                    "collision_count": 1,
                    "mating_collisions": [{"designator": "USB1", "volume_mm3": 11.0}],
                }

            with (
                patch.object(autopilot, "_prepare_board_context", return_value=ctx),
                patch.object(autopilot, "generate_conformal_enclosure", side_effect=_fake_generate_shell),
                patch.object(autopilot, "check_3d_interferences", side_effect=_shell_clash),
                patch.object(autopilot, "_optional_mating_check", side_effect=_mating_clash),
                patch.object(autopilot, "_optional_dfam_quote", return_value=None),
                patch.object(autopilot, "render_preorder_card", return_value={"png": str(out_dir / "card.png")}),
                patch.object(autopilot, "generate_3d_html_report", return_value=out_dir / "rep.html"),
            ):
                receipt = autopilot.run_autopilot(out_dir / "dummy.eprj3", out_dir=out_dir, process="fdm")

            self.assertEqual(receipt["status"], "BLOCKED_CLASH")
            self.assertTrue(any(b.startswith("CLASH:SW1") for b in receipt["blockers"]))
            self.assertTrue(any(b.startswith("MATING_CLASH:USB1") for b in receipt["blockers"]))


if __name__ == "__main__":
    unittest.main()
