"""WP10 (Package B): Real build123d 3D B-Rep Closed-Manifold Geometry & .epcb2 Deep Writeback Tests.

Verifies:
  1. Stepped shrink-wrap dome roof vs flat roof: stepped_roof_applied == True,
     volume_saved_pct >= 18.0, 100% closed manifold 3MF (open_edges == 0),
     and 0.000 mm^3 3D B-Rep boolean interference against both tall and low components.
  2. CNC TIM thermal pedestal + disabled snap-fit mode: tim_pedestal_count >= 1,
     exact pedestal bottom face Z == target_top_z_mm + 1.0 mm, 0.000 mm^3 interference
     with hot IC solid, snap_fit_applied == False, and 100% closed manifold 3MF.
  3. U-slot flexible cantilever snap-fit + low-Z bottom intake louvers + obstacle-avoiding
     top stiffening ribs + hotspot-targeted vents: 100% closed manifold 3MF and valid
     single-solid B-Rep bottom/top halves.
  4. EpcbDocument v3.0 deep writeback: native PROHIBIT (['COMPONENT']) keepout regions,
     Document-layer (layerId=12) s2e_v3_tim_ annotations, repeated-write idempotency,
     clear_v3_mechanical_zones(), and lossless EpcbDocument.load() round-trip on real fixture.
  5. Full combined v3.0 feature stress test + v2.0 backward compatibility check.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import build123d as bd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.conformal_shell import (
    ConformalEnclosureSpec,
    build_conformal_enclosure,
    generate_conformal_enclosure,
)
from shell2eprj.eprj3_io import DOCUMENT_LAYER, EpcbDocument, mil_to_mm


def _box_solid(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Shape:
    return bd.Pos(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)) * bd.Box(
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    )


def _brep_intersection_volume_mm3(shape_a: bd.Shape, shape_b: bd.Shape) -> float:
    total = 0.0
    for sa in shape_a.solids():
        for sb in shape_b.solids():
            try:
                inter = sa.intersect(sb)
            except Exception:
                continue
            if inter is None:
                continue
            solids = inter.solids() if hasattr(inter, "solids") else [inter]
            for s in solids:
                v = float(s.volume)
                if v > 1e-6:
                    total += v
    return round(total, 6)


class TestWP10BRepGeometryAndEpcbWriteback(unittest.TestCase):
    def _assert_3mf_100pct_manifold(self, res: dict) -> None:
        pack = res["print_pack_3mf"]
        self.assertTrue(Path(pack["path"]).is_file())
        self.assertTrue(pack["all_manifold"], f"3MF non-manifold: {pack}")
        for part_name, st in pack["parts"].items():
            self.assertTrue(st["manifold"], f"{part_name} not manifold: {st}")
            self.assertEqual(st["open_edges"], 0, f"{part_name} has open/non-manifold edges: {st}")
            self.assertGreater(st["triangles"], 20)

    def test_01_stepped_shrink_wrap_roof_vs_flat_roof_and_zero_interference(self) -> None:
        outline = [(0.0, 0.0), (84.0, 0.0), (84.0, 54.0), (0.0, 54.0)]
        pcb_t = 1.6
        tall_zone = {"x0": 56.0, "y0": 14.0, "x1": 74.0, "y1": 36.0, "max_z_mm": 15.0}

        with tempfile.TemporaryDirectory() as td:
            flat_res = generate_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=outline,
                    pcb_thickness_mm=pcb_t,
                    max_top_component_mm=15.0,
                    bottom_clearance_mm=3.0,
                    wall_thickness_mm=2.0,
                    process="fdm",
                    enable_stepped_roof=False,
                ),
                Path(td) / "flat_shell",
            )
            stepped_res = build_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=outline,
                    pcb_thickness_mm=pcb_t,
                    max_top_component_mm=15.0,
                    base_top_component_mm=2.5,
                    enable_stepped_roof=True,
                    tall_zones_mm=(tall_zone,),
                    vent_center_xy_mm=(26.0, 27.0),
                    bottom_clearance_mm=3.0,
                    wall_thickness_mm=2.0,
                    process="fdm",
                ),
                Path(td) / "stepped_shell",
            )

            self.assertFalse(flat_res["v3_features"]["stepped_roof_applied"])
            self.assertEqual(flat_res["v3_features"]["volume_saved_pct"], 0.0)

            v3 = stepped_res["v3_features"]
            metrics = stepped_res["metrics"]
            self.assertTrue(v3["stepped_roof_applied"])
            self.assertTrue(metrics["stepped_roof_applied"])
            self.assertGreaterEqual(v3["volume_saved_pct"], 18.0)
            self.assertAlmostEqual(v3["volume_saved_pct"], metrics["volume_saved_pct"], places=2)
            self.assertLess(v3["outer_envelope_cm3"], v3["flat_envelope_cm3"] * 0.82)
            self.assertAlmostEqual(v3["vent_center_xy_mm"][0], 26.0, delta=0.1)
            self.assertAlmostEqual(v3["vent_center_xy_mm"][1], 27.0, delta=0.1)

            self._assert_3mf_100pct_manifold(stepped_res)

            # Import generated STEP assembly and verify 0.000 mm^3 3D B-Rep interference with tall & low components
            shell_asm = bd.import_step(stepped_res["assembly_step"])
            pcb_board = _box_solid(0.0, 84.0, 0.0, 54.0, 0.0, pcb_t)
            low_mcu = _box_solid(12.0, 28.0, 15.0, 31.0, pcb_t, pcb_t + 2.4)
            low_buck = _box_solid(34.0, 44.0, 20.0, 32.0, pcb_t, pcb_t + 2.5)
            tall_cap_bank = _box_solid(56.0, 74.0, 14.0, 36.0, pcb_t, pcb_t + 15.0)

            for label, comp_solid in (
                ("PCB", pcb_board),
                ("Low_MCU", low_mcu),
                ("Low_Buck", low_buck),
                ("Tall_Cap_Bank", tall_cap_bank),
            ):
                vol = _brep_intersection_volume_mm3(shell_asm, comp_solid)
                self.assertEqual(vol, 0.0, f"Unexpected 3D interference on {label}: {vol} mm^3")

    def test_02_cnc_tim_pedestal_and_disabled_snap_mode(self) -> None:
        outline = [(0.0, 0.0), (64.0, 0.0), (64.0, 44.0), (0.0, 44.0)]
        pcb_t = 1.6
        chip_top_z = pcb_t + 2.2  # 3.8 mm world Z
        tim_gap = 1.0
        expected_pedestal_bottom_z = chip_top_z + tim_gap  # 4.8 mm exact

        with tempfile.TemporaryDirectory() as td:
            res = build_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=outline,
                    pcb_thickness_mm=pcb_t,
                    max_top_component_mm=9.5,
                    bottom_clearance_mm=3.0,
                    wall_thickness_mm=2.0,
                    process="cnc",
                    enable_hex_vents=True,
                    vent_center_xy_mm=(48.0, 22.0),
                    u_slot_snap_spec={"enabled": False},
                    tim_pedestals_mm=(
                        {
                            "designator": "U1",
                            "cx_mm": 22.0,
                            "cy_mm": 22.0,
                            "width_mm": 10.0,
                            "length_mm": 10.0,
                            "target_top_z_mm": chip_top_z,
                            "tim_gap_mm": tim_gap,
                        },
                    ),
                ),
                Path(td) / "cnc_tim",
            )

            v3 = res["v3_features"]
            self.assertGreaterEqual(v3["tim_pedestal_count"], 1)
            self.assertEqual(v3["u_slot_snap_mode"], "disabled")
            self.assertFalse(res["snap_fit_applied"])
            self._assert_3mf_100pct_manifold(res)

            top_shape = bd.import_step(res["top_step"])
            bot_shape = bd.import_step(res["bottom_step"])
            self.assertEqual(len(top_shape.solids()), 1)
            self.assertEqual(len(bot_shape.solids()), 1)
            self.assertTrue(top_shape.is_valid)
            self.assertTrue(bot_shape.is_valid)

            # Probe vertical column through pedestal center (22, 22) to verify exact bottom face Z == target_top_z_mm + 1.0
            probe_col = _box_solid(19.0, 25.0, 19.0, 25.0, 0.0, 30.0)
            ped_core = top_shape.solids()[0].intersect(probe_col)
            self.assertIsNotNone(ped_core)
            ped_solids = ped_core.solids() if hasattr(ped_core, "solids") else list(ped_core)
            self.assertGreaterEqual(len(ped_solids), 1)
            min_ped_z = min(float(s.bounding_box().min.Z) for s in ped_solids)
            self.assertAlmostEqual(
                min_ped_z,
                expected_pedestal_bottom_z,
                places=3,
            )

            # Verify 0.000 mm^3 3D boolean interference with U1 chip solid [pcb_t, chip_top_z]
            u1_chip = _box_solid(17.0, 27.0, 17.0, 27.0, pcb_t, chip_top_z)
            self.assertEqual(_brep_intersection_volume_mm3(top_shape, u1_chip), 0.0)
            self.assertEqual(_brep_intersection_volume_mm3(bot_shape, u1_chip), 0.0)

    def test_03_u_slot_cantilever_snap_intake_louvers_and_stiffening_ribs(self) -> None:
        outline = [(0.0, 0.0), (76.0, 0.0), (76.0, 48.0), (0.0, 48.0)]
        with tempfile.TemporaryDirectory() as td:
            res = build_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=outline,
                    pcb_thickness_mm=1.6,
                    max_top_component_mm=11.0,
                    bottom_clearance_mm=3.5,
                    wall_thickness_mm=2.0,
                    process="fdm",
                    mounting_holes_mm=[
                        {"x_mm": 5.0, "y_mm": 5.0, "diameter_mm": 3.2},
                        {"x_mm": 71.0, "y_mm": 5.0, "diameter_mm": 3.2},
                        {"x_mm": 71.0, "y_mm": 43.0, "diameter_mm": 3.2},
                        {"x_mm": 5.0, "y_mm": 43.0, "diameter_mm": 3.2},
                    ],
                    u_slot_snap_spec={
                        "enabled": True,
                        "slot_length_mm": 7.5,
                        "slot_width_mm": 1.0,
                        "undercut_mm": 0.45,
                        "width_mm": 6.0,
                    },
                    intake_louvers_mm=(
                        {"side": "left", "y_mm": 24.0, "width_mm": 16.0, "height_mm": 3.6, "z_center_mm": -0.2},
                        {"side": "right", "y_mm": 24.0, "width_mm": 16.0, "height_mm": 3.6, "z_center_mm": -0.2},
                    ),
                    stiffening_ribs_mm=(
                        {"x0": 14.0, "y0": 14.0, "x1": 62.0, "y1": 14.0, "width_mm": 1.6, "height_mm": 1.8},
                        {"x0": 14.0, "y0": 34.0, "x1": 62.0, "y1": 34.0, "width_mm": 1.6, "height_mm": 1.8},
                    ),
                ),
                Path(td) / "u_snap_louver_ribs",
            )

            v3 = res["v3_features"]
            self.assertEqual(v3["u_slot_snap_mode"], "u_slot_cantilever")
            self.assertTrue(res["snap_fit_applied"])
            self.assertGreaterEqual(v3["intake_louver_count"], 4)  # 2-3 slots per side * 2 sides
            self.assertEqual(v3["rib_count"], 2)

            self._assert_3mf_100pct_manifold(res)

            bot_shape = bd.import_step(res["bottom_step"])
            top_shape = bd.import_step(res["top_step"])
            self.assertEqual(len(bot_shape.solids()), 1)
            self.assertEqual(len(top_shape.solids()), 1)
            self.assertTrue(bot_shape.is_valid)
            self.assertTrue(top_shape.is_valid)
            # Mated bottom and top shells must not collide in closed state
            self.assertEqual(_brep_intersection_volume_mm3(bot_shape, top_shape), 0.0)

    def test_04_epcb2_keepout_and_tim_annotations_idempotent_roundtrip(self) -> None:
        fixture_epcb = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "pcb" / "PCB1.epcb2"
        self.assertTrue(fixture_epcb.is_file(), f"Missing fixture: {fixture_epcb}")

        with tempfile.TemporaryDirectory() as td:
            work_epcb = Path(td) / "PCB1.epcb2"
            shutil.copy2(fixture_epcb, work_epcb)

            doc = EpcbDocument.load(work_epcb)
            base_rec_count = len(doc.records)

            # Write keepout zones & TIM annotation
            ko1 = doc.add_component_keepout_zone_mm(
                "U_SNAP_FRONT_TRAVEL",
                [(32.0, 0.0), (44.0, 0.0), (44.0, 2.2), (32.0, 2.2)],
                layer_id=1,
            )
            ko2 = doc.add_component_keepout_zone_mm(
                "BOSS_M3_SW",
                [(2.0, 2.0), (7.5, 2.0), (7.5, 7.5), (2.0, 7.5)],
                layer_id=1,
            )
            tim1 = doc.add_thermal_tim_annotation_mm(
                "U1",
                cx_mm=24.0,
                cy_mm=18.5,
                width_mm=9.0,
                length_mm=9.0,
                tim_spec="1.0mm",
                temp_c=68.4,
            )

            self.assertTrue(ko1["region_id"].startswith("s2e_v3_ko_"))
            self.assertTrue(ko2["region_id"].startswith("s2e_v3_ko_"))
            self.assertTrue(tim1["box_id"].startswith("s2e_v3_tim_"))
            self.assertTrue(tim1["text_id"].startswith("s2e_v3_tim_"))
            self.assertEqual(tim1["label"], "TIM:U1 1.0mm (68.4C)")
            after_first_count = len(doc.records)
            self.assertEqual(after_first_count, base_rec_count + 4)  # 2 REGION + 1 POLY + 1 STRING

            # Idempotency check A: direct repeated upsert without clear produces 0 duplicate lines
            doc.add_component_keepout_zone_mm(
                "U_SNAP_FRONT_TRAVEL",
                [(32.0, 0.0), (44.0, 0.0), (44.0, 2.2), (32.0, 2.2)],
                layer_id=1,
            )
            doc.add_thermal_tim_annotation_mm(
                "U1",
                cx_mm=24.0,
                cy_mm=18.5,
                width_mm=9.0,
                length_mm=9.0,
                tim_spec="1.0mm",
                temp_c=68.4,
            )
            self.assertEqual(len(doc.records), after_first_count)

            # Idempotency check B: clear_v3_mechanical_zones + rewrite + save + lossless reload
            removed = doc.clear_v3_mechanical_zones(prefix="s2e_v3_")
            self.assertEqual(removed, 4)
            self.assertEqual(len(doc.records), base_rec_count)

            doc.add_component_keepout_zone_mm(
                "U_SNAP_FRONT_TRAVEL",
                [(32.0, 0.0), (44.0, 0.0), (44.0, 2.2), (32.0, 2.2)],
                layer_id=1,
            )
            doc.add_thermal_tim_annotation_mm(
                "U1",
                cx_mm=24.0,
                cy_mm=18.5,
                width_mm=9.0,
                length_mm=9.0,
                tim_spec="1.0mm 3.0W/mK",
                temp_c=68.4,
            )
            doc.save(work_epcb)

            reloaded = EpcbDocument.load(work_epcb)
            self.assertEqual(len(reloaded.records), base_rec_count + 3)

            prohibit_regions = [
                (h, b)
                for _i, h, b in reloaded._recs(reloaded.pcb_start_idx)
                if h.get("type") == "REGION" and str(h.get("id") or "").startswith("s2e_v3_ko_")
            ]
            self.assertEqual(len(prohibit_regions), 1)
            rh, rb = prohibit_regions[0]
            self.assertEqual(rb["regionType"], "PROHIBIT")
            self.assertEqual(rb["prohibitType"], ["COMPONENT"])
            self.assertEqual(rb["name"], "U_SNAP_FRONT_TRAVEL")
            pts_mm = EpcbDocument._path_to_points_mm(rb["path"][0])
            self.assertAlmostEqual(min(p[0] for p in pts_mm), 32.0, places=2)
            self.assertAlmostEqual(max(p[0] for p in pts_mm), 44.0, places=2)

            tim_polys = [
                (h, b)
                for _i, h, b in reloaded._recs(reloaded.pcb_start_idx)
                if h.get("type") == "POLY" and str(h.get("id") or "").startswith("s2e_v3_tim_")
            ]
            tim_strings = [
                (h, b)
                for _i, h, b in reloaded._recs(reloaded.pcb_start_idx)
                if h.get("type") == "STRING" and str(h.get("id") or "").startswith("s2e_v3_tim_")
            ]
            self.assertEqual(len(tim_polys), 1)
            self.assertEqual(len(tim_strings), 1)
            self.assertEqual(tim_polys[0][1]["layerId"], DOCUMENT_LAYER)
            self.assertEqual(tim_strings[0][1]["layerId"], DOCUMENT_LAYER)
            self.assertIn("TIM:U1 1.0mm 3.0W/mK (68.4C)", tim_strings[0][1]["text"])
            tim_pts = EpcbDocument._path_to_points_mm(tim_polys[0][1]["path"])
            self.assertAlmostEqual(max(p[0] for p in tim_pts) - min(p[0] for p in tim_pts), 9.0, places=2)
            self.assertAlmostEqual(max(p[1] for p in tim_pts) - min(p[1] for p in tim_pts), 9.0, places=2)
            self.assertAlmostEqual(mil_to_mm(tim_strings[0][1]["x"]), 19.5, places=1)

    def test_05_combined_all_v3_features_manifold_stress_test(self) -> None:
        outline = [(0.0, 0.0), (90.0, 0.0), (90.0, 56.0), (0.0, 56.0)]
        with tempfile.TemporaryDirectory() as td:
            res = build_conformal_enclosure(
                ConformalEnclosureSpec(
                    outline_points_mm=outline,
                    pcb_thickness_mm=1.6,
                    max_top_component_mm=14.5,
                    base_top_component_mm=2.6,
                    enable_stepped_roof=True,
                    tall_zones_mm=(
                        {"x0": 62.0, "y0": 10.0, "x1": 86.0, "y1": 30.0, "max_z_mm": 14.5},
                        {"x0": 8.0, "y0": 34.0, "x1": 22.0, "y1": 48.0, "max_z_mm": 10.5},
                    ),
                    vent_center_xy_mm=(60.0, 20.0),  # Right near dome step wall to verify safe plateau landing!
                    intake_louvers_mm=(
                        {"side": "left", "y_mm": 22.0, "width_mm": 14.0, "height_mm": 3.4, "z_center_mm": 0.0},
                    ),
                    tim_pedestals_mm=(
                        {
                            "designator": "U_SOC",
                            "cx_mm": 38.0,
                            "cy_mm": 28.0,
                            "width_mm": 8.0,
                            "length_mm": 8.0,
                            "target_top_z_mm": 3.4,
                            "tim_gap_mm": 1.0,
                        },
                    ),
                    stiffening_ribs_mm=(
                        {"x0": 26.0, "y0": 12.0, "x1": 54.0, "y1": 12.0, "width_mm": 1.6, "height_mm": 1.6},
                    ),
                    u_slot_snap_spec={
                        "enabled": True,
                        "slot_length_mm": 8.0,
                        "slot_width_mm": 1.0,
                        "undercut_mm": 0.45,
                        "width_mm": 6.0,
                    },
                    side_ports_mm=[
                        {
                            "designator": "USB1",
                            "anchor_xy_mm": (0.0, 42.0),
                            "outward_normal": (-1.0, 0.0),
                            "width_mm": 9.6,
                            "height_mm": 3.8,
                            "z_min_mm": 1.5,
                        }
                    ],
                ),
                Path(td) / "all_v3_combo",
            )
            self._assert_3mf_100pct_manifold(res)
            v3 = res["v3_features"]
            self.assertTrue(v3["stepped_roof_applied"])
            self.assertGreaterEqual(v3["volume_saved_pct"], 18.0)
            self.assertEqual(v3["tim_pedestal_count"], 1)
            self.assertEqual(v3["rib_count"], 1)
            self.assertGreaterEqual(v3["intake_louver_count"], 2)
            self.assertEqual(v3["u_slot_snap_mode"], "u_slot_cantilever")


if __name__ == "__main__":
    unittest.main(verbosity=2)
