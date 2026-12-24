from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shell2eprj.ecip_heal import (
    ALLOWED_CORR_ACTIONS, EcipDiagnostic, diagnose_to_ecip,
    apply_ecip_patch_to_spec, run_heal_loop,
)


class TestWP6(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(ALLOWED_CORR_ACTIONS, ("shift_shell_feature", "expand_port_cutout", "propose_pcb_move"))

    def test_top_clash_classification(self):
        audit = {"shell_collisions": [{"designator": "U1", "feature_id": "top", "xyz_mm": [1,2,3], "intrusion_mm": 1.2, "volume_mm3": 5.0}]}
        ds = diagnose_to_ecip(audit)
        self.assertEqual(ds[0].err_cau, "SHELL_TOP_CLASH")
        for p in ds[0].corr_act:
            self.assertIn(p["action"], ALLOWED_CORR_ACTIONS)

    def test_bottom_wall_port_boss_substrate(self):
        audit = {"shell_collisions": [
            {"designator": "A", "feature_id": "bottom", "xyz_mm": [0,0,0], "intrusion_mm": 0.5, "volume_mm3": 1.0},
            {"designator": "B", "feature_id": "wall_xy", "xyz_mm": [0,0,0], "intrusion_mm": 0.5, "volume_mm3": 1.0},
        ],
        "substrate_collisions": [{"designator": "C", "feature_id": "f", "xyz_mm": [0,0,0], "intrusion_mm": 0.3, "volume_mm3": 0.5}]}
        shell = {"boss_collisions": [{"designator": "D", "feature_id": "boss", "xyz_mm": [0,0,0], "intrusion_mm": 0.2, "volume_mm3": 0.1}]}
        ports = {"ports": [{"designator": "USB", "feature_id": "usb", "width_mm": 3, "height_mm": 2, "required_w_mm": 6, "required_h_mm": 4, "misalign_mm": 1.0, "xyz_mm": [0,0,0]}]}
        ds = diagnose_to_ecip(audit, shell, ports_info=ports)
        causes = {d.err_cau for d in ds}
        self.assertIn("SHELL_BOTTOM_CLASH", causes)
        self.assertIn("SHELL_WALL_XY_CLASH", causes)
        self.assertIn("SUBSTRATE_SUNKEN_CLASH", causes)
        self.assertIn("BOSS_CLASH", causes)
        self.assertIn("PORT_TOO_NARROW", causes)
        self.assertIn("PORT_MISALIGNED", causes)

    def test_high_risk_missing(self):
        audit = {"coverage_incomplete": True, "coverage": {"uncovered_designators": ["X1"]}}
        ds = diagnose_to_ecip(audit)
        self.assertTrue(any(d.err_cau == "HIGH_RISK_MODEL_MISSING" for d in ds))

    def test_apply_patch(self):
        spec = {"shell_features": {"top_height_mm": 10.0}, "port_cutouts": []}
        patch = {"patch_id": "p", "action": "shift_shell_feature", "params": {"delta_top_mm": 2.0}}
        out = apply_ecip_patch_to_spec(spec, patch)
        self.assertEqual(out["shell_features"]["top_height_mm"], 12.0)
        self.assertEqual(spec["shell_features"]["top_height_mm"], 10.0)  # pure

    def test_heal_loop_converges(self):
        state = {"clashes": 5}
        def ev(s):
            # reduce clashes each round based on applied
            state["clashes"] = max(0, state["clashes"] - 2)
            if state["clashes"] == 0:
                return {"audit_res": {"shell_collisions": [], "total_collision_volume_mm3": 0.0}}
            return {"audit_res": {"shell_collisions": [{"designator": "U", "feature_id": "top", "xyz_mm": [0,0,0], "intrusion_mm": 1.0, "volume_mm3": 1.0}], "total_collision_volume_mm3": 1.0}}
        spec = {"shell_features": {}}
        res = run_heal_loop(ev, spec, max_iters=3)
        self.assertIn(res["status"], ("HEALED", "PARTIAL"))
        self.assertLess(len(json.dumps(res).encode()), 2048)

    def test_selected_patch_ids_and_trace(self):
        def ev(s):
            return {"audit_res": {"shell_collisions": [{"designator": "U", "feature_id": "top", "xyz_mm": [0,0,0], "intrusion_mm": 1.0, "volume_mm3": 1.0}], "total_collision_volume_mm3": 1.0}}
        # second call healed
        calls = {"n": 0}
        def ev2(s):
            calls["n"] += 1
            if calls["n"] >= 2:
                return {"audit_res": {"shell_collisions": [], "total_collision_volume_mm3": 0.0}}
            return ev(s)
        with tempfile.TemporaryDirectory() as td:
            spec = {"shell_features": {}}
            # get patch id first
            ds = diagnose_to_ecip(ev(spec)["audit_res"])
            pid = ds[0].corr_act[0]["patch_id"]
            res = run_heal_loop(ev2, spec, max_iters=3, selected_patch_ids=[pid], out_dir=Path(td))
            self.assertTrue(Path(td, "heal_trace.json").is_file())
            self.assertLess(res["receipt_bytes"], 2048)
            self.assertLess(len(json.dumps(res).encode("utf-8")), 2048)


if __name__ == "__main__":
    unittest.main(verbosity=2)
