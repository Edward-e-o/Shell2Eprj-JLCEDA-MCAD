"""Unit tests for Shell2Eprj v2.0 WP8 (pure-stdlib STL DfAM & 2026 JLCPCB live quote)."""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.dfam_quote import (
    JLCPCB_PROCESS_MODELS,
    analyze_enclosure_dfam_and_quote,
    analyze_mesh_dfam,
    estimate_jlcpcb_quote,
    read_stl_mesh,
)


def _box_tris(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, invert: bool = False):
    """Build 12 outward-facing (or inward-facing when invert=True) triangles of an axis-aligned box."""
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    quads = [
        (0, 3, 2, 1),  # -Z bottom
        (4, 5, 6, 7),  # +Z top
        (0, 1, 5, 4),  # -Y front
        (2, 3, 7, 6),  # +Y back
        (1, 2, 6, 5),  # +X right
        (3, 0, 4, 7),  # -X left
    ]
    tris = []
    for a, b, c, d in quads:
        if invert:
            tris.append((v[a], v[c], v[b]))
            tris.append((v[a], v[d], v[c]))
        else:
            tris.append((v[a], v[b], v[c]))
            tris.append((v[a], v[c], v[d]))
    return tris


def _hollow_box_tris(lx: float, ly: float, lz: float, wall: float):
    """Closed hollow shell (outer box + inverted inner cavity) with exact wall thickness `wall`."""
    outer = _box_tris(0.0, lx, 0.0, ly, 0.0, lz, invert=False)
    inner = _box_tris(wall, lx - wall, wall, ly - wall, wall, lz - wall, invert=True)
    return outer + inner


def _write_binary_stl(path: Path, tris: list) -> Path:
    buf = bytearray(80)
    buf.extend(struct.pack("<I", len(tris)))
    for v0, v1, v2 in tris:
        buf.extend(struct.pack("<12fH", 0.0, 0.0, 0.0, *v0, *v1, *v2, 0))
    path.write_bytes(bytes(buf))
    return path


def _write_ascii_stl(path: Path, tris: list) -> Path:
    lines = ["solid test"]
    for v0, v1, v2 in tris:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        lines.append(f"      vertex {v0[0]} {v0[1]} {v0[2]}")
        lines.append(f"      vertex {v1[0]} {v1[1]} {v1[2]}")
        lines.append(f"      vertex {v2[0]} {v2[1]} {v2[2]}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid test")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


class TestWP8DfamQuote(unittest.TestCase):
    def test_binary_and_ascii_stl_exact_volume(self):
        tris = _box_tris(0, 40, 0, 30, 0, 10)  # 12000 mm^3 = 12.0 cm^3
        with tempfile.TemporaryDirectory() as td:
            p_bin = _write_binary_stl(Path(td) / "bin.stl", tris)
            p_asc = _write_ascii_stl(Path(td) / "asc.stl", tris)
            t_bin = read_stl_mesh(p_bin)
            t_asc = read_stl_mesh(p_asc)
            self.assertEqual(len(t_bin), 12)
            self.assertEqual(len(t_asc), 12)
            d_bin = analyze_mesh_dfam(t_bin, process="fdm")
            d_asc = analyze_mesh_dfam(t_asc, process="fdm")
            self.assertAlmostEqual(d_bin["volume_cm3"], 12.0, places=3)
            self.assertAlmostEqual(d_asc["volume_cm3"], 12.0, places=3)

    def test_hollow_box_wall_thickness_2mm(self):
        tris = _hollow_box_tris(50.0, 40.0, 16.0, wall=2.0)
        dfam = analyze_mesh_dfam(tris, process="fdm")
        self.assertGreaterEqual(dfam["min_wall_mm"], 1.85)
        self.assertLessEqual(dfam["min_wall_mm"], 2.15)
        self.assertGreater(dfam["sampled_wall_rays"], 0)

    def test_thin_wall_06mm_triggers_fdm_risk(self):
        tris = _hollow_box_tris(40.0, 30.0, 12.0, wall=0.6)
        dfam = analyze_mesh_dfam(tris, process="fdm")
        self.assertLess(dfam["min_wall_mm"], 1.0)
        self.assertIn(dfam["dfam_risk"], ("MEDIUM", "HIGH"))
        self.assertTrue(any("薄壁" in r for r in dfam["risk_reasons"]))

    def test_overhang_detects_ceiling_not_bed(self):
        # Solid box sitting on z=0 has bottom face at z=0 (bed) -> 0 overhang!
        solid = _box_tris(0, 40, 0, 30, 0, 10)
        d_solid = analyze_mesh_dfam(solid, process="fdm")
        self.assertAlmostEqual(d_solid["overhang_area_mm2"], 0.0, places=2)

        # Hollow shell has internal ceiling at z=14mm facing -Z -> overhang > 0!
        hollow = _hollow_box_tris(50.0, 40.0, 16.0, wall=2.0)
        d_hollow = analyze_mesh_dfam(hollow, process="fdm")
        self.assertAlmostEqual(d_hollow["overhang_area_mm2"], 46.0 * 36.0, delta=5.0)
        self.assertGreater(d_hollow["estimated_support_volume_cm3"], 0.0)

    def test_mjf_zero_support_volume(self):
        hollow = _hollow_box_tris(50.0, 40.0, 16.0, wall=2.0)
        d_mjf = analyze_mesh_dfam(hollow, process="mjf")
        self.assertEqual(d_mjf["estimated_support_volume_cm3"], 0.0)

    def test_cnc_undercut_and_multiaxis_surcharge(self):
        hollow = _hollow_box_tris(50.0, 40.0, 16.0, wall=2.0)
        d_cnc = analyze_mesh_dfam(hollow, process="cnc")
        self.assertGreater(d_cnc["cnc_undercut_faces"], 0)
        self.assertTrue(d_cnc["cnc_needs_multi_axis"])
        q_multi = estimate_jlcpcb_quote(d_cnc, process="cnc")
        d_no_uc = dict(d_cnc, cnc_needs_multi_axis=False)
        q_std = estimate_jlcpcb_quote(d_no_uc, process="cnc")
        self.assertAlmostEqual(q_multi["unit_price_cny"] - q_std["unit_price_cny"], 45.0, places=1)

    def test_five_process_quote_ordering(self):
        hollow = _hollow_box_tris(80.0, 60.0, 20.0, wall=2.5)
        dfam = analyze_mesh_dfam(hollow, process="fdm")
        q = estimate_jlcpcb_quote(dfam, process="fdm")
        all_p = q["all_processes_unit_cny"]
        self.assertEqual(len(all_p), len(JLCPCB_PROCESS_MODELS))
        self.assertLessEqual(all_p["fdm_pla_petg"], all_p["sla_8228_resin"])
        self.assertLess(all_p["sla_8228_resin"], all_p["mjf_pa12_nylon"])
        self.assertLess(all_p["mjf_pa12_nylon"], all_p["cnc_al6061"])

    def test_eco_cost_delta_positive_when_enclosure_grows(self):
        with tempfile.TemporaryDirectory() as td:
            p1 = _write_binary_stl(Path(td) / "v1.stl", _hollow_box_tris(60.0, 50.0, 14.0, wall=2.0))
            p2 = _write_binary_stl(Path(td) / "v2.stl", _hollow_box_tris(80.0, 65.0, 26.0, wall=2.5))
            r1 = analyze_enclosure_dfam_and_quote([p1], process="fdm")
            r2 = analyze_enclosure_dfam_and_quote([p2], process="fdm", previous_quote=r1)
            self.assertIsNotNone(r2["eco_cost_delta_cny"])
            self.assertGreater(r2["eco_cost_delta_cny"], 0.0)
            self.assertGreater(r2["eco_cost_delta_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
