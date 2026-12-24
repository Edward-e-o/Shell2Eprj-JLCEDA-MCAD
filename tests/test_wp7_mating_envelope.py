"""Unit tests for Shell2Eprj v2.0 WP7 (dynamic connector mating & cable bend envelopes)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.mating_envelope import (
    CONNECTOR_TEMPLATES,
    check_mating_envelopes,
    classify_connector_template,
    compute_mating_envelope,
)


class TestWP7MatingEnvelope(unittest.TestCase):
    def test_all_nine_templates_match(self):
        cases = [
            ("USB1", "USB-C-SMD_TYPE-C-16P", "USB_TYPE_C"),
            ("USB2", "USB-MICRO-B-5P", "MICRO_USB"),
            ("H1", "HDR-TH_2.54-1x4", "PIN_HEADER_254"),
            ("J1", "JST-PH2.0-4P", "JST_PH20_XH254"),
            ("J2", "JST-GH1.25-5P", "JST_SH10_GH125"),
            ("P1", "TERM-5.08-3P", "TERM_508"),
            ("DC1", "DC-005-5.5x2.1", "DC_JACK_5521"),
            ("PWR1", "AMASS-XT60-M", "XT30_XT60"),
            ("SW1", "SW-TACT-SIDE", "TACT_SW_SIDE"),
        ]
        self.assertEqual(len(CONNECTOR_TEMPLATES), 9)
        for des, fp, expected in cases:
            tpl = classify_connector_template(des, fp)
            self.assertEqual(tpl["template_key"], expected, (des, fp, tpl))

    def test_multipin_width_scaling(self):
        hdr = classify_connector_template("J10", "HDR-2x6-2.54mm")
        self.assertEqual(hdr["template_key"], "PIN_HEADER_254")
        self.assertGreaterEqual(hdr["plug_width_mm"], 6 * 2.54)
        self.assertGreaterEqual(hdr["plug_height_mm"], 2 * 2.54)

        term = classify_connector_template("CN1", "TERM_5.08_4P")
        self.assertEqual(term["template_key"], "TERM_508")
        self.assertGreater(term["plug_width_mm"], 25.0)

    def test_type_c_adequate_cutout_passes(self):
        port = {
            "designator": "USB1",
            "footprint": "USB-TYPE-C-16P",
            "anchor_xy_mm": [50.0, 20.0],
            "outward_normal": [1.0, 0.0],
            "width_mm": 14.0,
            "height_mm": 8.0,
            "z_min_mm": 1.3,
            "z_max_mm": 9.3,
        }
        res = check_mating_envelopes([port], wall_thickness_mm=2.0)
        self.assertTrue(res["ok"])
        self.assertEqual(res["collision_count"], 0)
        self.assertEqual(res["mode"], "analytic")

    def test_narrow_type_c_reports_collision_depth_and_expand(self):
        port = {
            "designator": "USB1",
            "footprint": "USB-TYPE-C-16P",
            "anchor_xy_mm": [50.0, 20.0],
            "outward_normal": [1.0, 0.0],
            "width_mm": 9.0,
            "height_mm": 4.2,
            "z_min_mm": 1.3,
            "z_max_mm": 5.5,
        }
        res = check_mating_envelopes([port], wall_thickness_mm=2.0)
        self.assertFalse(res["ok"])
        self.assertEqual(res["collision_count"], 1)
        mc = res["mating_collisions"][0]
        self.assertEqual(mc["err_cau"], "MATING_ENVELOPE_CLASH")
        self.assertGreater(mc["collision_depth_mm"], 0.5)
        self.assertGreater(mc["recommended_expand_w_mm"], 4.0)
        self.assertGreater(mc["recommended_expand_h_mm"], 3.0)
        self.assertIn("碰撞", mc["message_zh"])

    def test_cable_bend_radius_6d(self):
        port = {
            "designator": "USB1",
            "footprint": "USB-TYPE-C-16P",
            "anchor_xy_mm": [50.0, 20.0],
            "outward_normal": [1.0, 0.0],
            "width_mm": 14.0,
            "height_mm": 8.0,
            "z_min_mm": 1.3,
        }
        env = compute_mating_envelope(port, cable_bend_multiplier=6.0)
        self.assertIsNotNone(env["cable_bend_zone_mm"])
        self.assertAlmostEqual(env["cable_bend_zone_mm"]["min_bend_radius_mm"], 25.2, places=2)
        self.assertEqual(env["cable_bend_zone_mm"]["corridor_kind"], "conservative_aabb_approx")
        self.assertEqual(env["confidence"], "template_matched")

        gen_env = compute_mating_envelope({"designator": "CN99", "footprint": "CUSTOM_BLK", "anchor_xy_mm": [0, 0], "outward_normal": [1, 0], "width_mm": 8.0, "height_mm": 5.0})
        self.assertEqual(gen_env["confidence"], "generic_estimated")

    def test_tact_switch_finger_only_no_cable(self):
        port = {
            "designator": "SW1",
            "footprint": "SW-TACT-SIDE",
            "anchor_xy_mm": [0.0, 15.0],
            "outward_normal": [-1.0, 0.0],
            "width_mm": 5.0,
            "height_mm": 5.0,
            "z_min_mm": 1.5,
        }
        env = compute_mating_envelope(port)
        self.assertEqual(env["template_key"], "TACT_SW_SIDE")
        self.assertIsNone(env["cable_bend_zone_mm"])
        self.assertEqual(env["finger_cylinder_mm"]["diameter_mm"], 16.0)

    def test_external_obstructing_component_detected(self):
        port = {
            "designator": "USB1",
            "footprint": "USB-TYPE-C-16P",
            "anchor_xy_mm": [50.0, 20.0],
            "outward_normal": [1.0, 0.0],
            "width_mm": 14.0,
            "height_mm": 8.0,
            "z_min_mm": 1.3,
        }
        # Place an external heatsink/bracket blocking x=56..64mm directly in front of USB1
        other = {
            "HS1": {"bbox": {"min_x": 56.0, "max_x": 64.0, "min_y": 16.0, "max_y": 24.0, "min_z": 1.0, "max_z": 10.0}}
        }
        res = check_mating_envelopes([port], other_components=other)
        self.assertFalse(res["ok"])
        self.assertIn("HS1", res["mating_collisions"][0]["obstructing_components"])

    def test_html_overlay_items_generated(self):
        port = {
            "designator": "DC1",
            "footprint": "DC-005-5.5x2.1",
            "anchor_xy_mm": [0.0, 10.0],
            "outward_normal": [-1.0, 0.0],
            "width_mm": 12.0,
            "height_mm": 12.0,
            "z_min_mm": 1.3,
        }
        res = check_mating_envelopes([port])
        kinds = {it["kind"] for it in res["html_overlay_items"]}
        self.assertIn("plug_envelope", kinds)
        self.assertIn("finger_cylinder", kinds)
        self.assertIn("cable_bend_zone", kinds)


if __name__ == "__main__":
    unittest.main()
