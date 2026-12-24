import sys, os, json, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from shell2eprj.eco_diff import (
    FeatureNode, build_board_snapshot, build_feature_nodes, compute_semantic_diff,
    ShellLockFile, arbitrate_eco, resolve_arbitration,
)

class TestWP5(unittest.TestCase):
    def test_hash(self):
        fn = FeatureNode(id="a", kind="side_port", params={"x": 1})
        h = fn.compute_hash()
        self.assertEqual(len(h), 16)
        fn2 = FeatureNode.from_dict(fn.to_dict())
        self.assertEqual(fn2.id, fn.id)

    def test_diff_five_classes(self):
        before = {"components": {"U1": {"x_mm":0,"y_mm":0,"angle":0,"height_mm":1},
                                   "R1":{"x_mm":1,"y_mm":1,"angle":0,"height_mm":0.5}}}
        after = {"components": {"U1": {"x_mm":2,"y_mm":0,"angle":90,"height_mm":2},
                                "C1":{"x_mm":3,"y_mm":3,"angle":0,"height_mm":0.5}}}
        d = compute_semantic_diff(before, after)
        self.assertIn("U1", [m["designator"] for m in d["Move"]])
        self.assertIn("U1", [r["designator"] for r in d["Rotate"]])
        self.assertIn("U1", [h["designator"] for h in d["Height"]])
        self.assertIn("C1", d["Add"])
        self.assertIn("R1", d["Delete"])

    def test_usb_edge_translate_no_rebuild(self):
        before = {"components": {"USB1": {"x_mm":0,"y_mm":0,"angle":0,"height_mm":2}}, "outline_mm":[[0,0],[10,0],[10,10],[0,10]]}
        after = {"components": {"USB1": {"x_mm":2,"y_mm":0,"angle":0,"height_mm":2}}, "outline_mm":[[0,0],[10,0],[10,10],[0,10]]}
        d = compute_semantic_diff(before, after)
        self.assertFalse(d["requires_base_shell_rebuild"])
        self.assertEqual(d["affected_designators"], ["USB1"])

    def test_lock_roundtrip(self):
        nodes = [FeatureNode(id="port:USB1", kind="side_port", owner="MCAD", locked=True, params={"a":1})]
        lf = ShellLockFile.from_nodes({"x":1}, nodes)
        p = os.path.join(tempfile.gettempdir(), "shell.lock.json")
        lf.save(p)
        lf2 = ShellLockFile.load(p)
        self.assertEqual(lf2.features["port:USB1"].owner, "MCAD")
        self.assertTrue(lf2.features["port:USB1"].locked)

    def test_arbitration_mcad_pending(self):
        nodes = [FeatureNode(id="port:USB1", kind="side_port", owner="MCAD", locked=True, params={"a":1}, source_hash="h")]
        lf = ShellLockFile.from_nodes({}, nodes)
        lf.features["port:USB1"].source_hash = "h"
        proposed = [FeatureNode(id="port:USB1", kind="side_port", owner="ECAD", params={"a":2}, source_hash="h2")]
        diff = {"affected_designators": ["USB1"]}
        # make affected by designator match: node source_designator None -> set id in affected? use affected includes port:USB1?
        diff = {"affected_designators": ["port:USB1"]}
        arb = arbitrate_eco(lf, diff, proposed)
        self.assertIn("port:USB1", arb["decisions_pending"])
        item = [i for i in arb["items"] if i["feature_id"]=="port:USB1"][0]
        self.assertEqual(item["status"], "pending_mcad_approval")

    def test_resolve_accept_reject(self):
        nodes = [FeatureNode(id="f1", kind="side_port", owner="MCAD", locked=True, params={"a":1}, source_hash="h")]
        lf = ShellLockFile.from_nodes({}, nodes)
        lf.features["f1"].source_hash = "h"
        proposed = [FeatureNode(id="f1", kind="side_port", params={"a":2}, source_hash="h2")]
        diff = {"affected_designators": ["f1"]}
        arb = arbitrate_eco(lf, diff, proposed)
        res = resolve_arbitration(arb, lf, {"f1":"reject"})
        merged = {n.id: n for n in res["merged_nodes"]}
        self.assertEqual(merged["f1"].params["a"], 1)
        # accept
        res2 = resolve_arbitration(arb, lf, {"f1":"accept"})
        merged2 = {n.id: n for n in res2["merged_nodes"]}
        self.assertEqual(merged2["f1"].params["a"], 2)

    def test_snapshot_build(self):
        snap = build_board_snapshot({"outline_mm":[[0,0],[1,1]],"mounting_holes_mm":[], "components":{}}, pcb_thickness_mm=2.0)
        self.assertEqual(snap["schema"], "shell2eprj.snapshot.v1")
        self.assertEqual(snap["pcb_thickness_mm"], 2.0)

    def test_build_feature_nodes(self):
        shell_res = {"vent_grid": True, "anti_fool_key": True}
        ports_info = {"side_ports": {"USB1": {"w": 5}}, "top_cutouts": {"J1": {"d": 3}}}
        nodes = build_feature_nodes(shell_res, ports_info, [{"name":"h0"}], [[0,0]])
        ids = [n.id for n in nodes]
        self.assertIn("shell_body", ids)
        self.assertIn("port:USB1", ids)
        self.assertIn("top:J1", ids)
        self.assertIn("boss:h0", ids)
        self.assertIn("vent_grid", ids)
        self.assertIn("anti_fool_key", ids)

    def test_non_translation_fallback_reasons(self):
        base = {"outline_mm": [[0,0],[20,0],[20,20],[0,20]], "components": {"USB1": {"x_mm":10,"y_mm":0,"angle":0,"height_mm":3.2,"footprint_name":"USB-C-16P"}}}
        rot = {"outline_mm": [[0,0],[20,0],[20,20],[0,20]], "components": {"USB1": {"x_mm":10,"y_mm":0,"angle":90,"height_mm":3.2,"footprint_name":"USB-C-16P"}}}
        d_rot = compute_semantic_diff(base, rot)
        self.assertTrue(d_rot["requires_base_shell_rebuild"])
        self.assertIn("component_rotated_non_translation", d_rot["fallback_reasons"])

        fp = {"outline_mm": [[0,0],[20,0],[20,20],[0,20]], "components": {"USB1": {"x_mm":10,"y_mm":0,"angle":0,"height_mm":3.2,"footprint_name":"MICRO-USB-5P"}}}
        d_fp = compute_semantic_diff(base, fp)
        self.assertTrue(d_fp["requires_base_shell_rebuild"])
        self.assertIn("footprint_changed_non_translation", d_fp["fallback_reasons"])

if __name__ == "__main__":
    unittest.main()
