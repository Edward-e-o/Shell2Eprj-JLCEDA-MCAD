"""WP18 unit tests: Zero-build123d Lite watertight manifold kernel, STL/OBJ/3MF & native WebGL HTML."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.lite_kernel import (  # noqa: E402
    build_conforming_tray_mesh,
    build_lite_enclosure_from_eprj3,
    build_lite_enclosure_from_snapshot,
    verify_manifold_topology,
)


class TestWP18LiteKernel(unittest.TestCase):
    def test_01_rectangular_and_punched_cutout_exact_euler_and_volume(self) -> None:
        outline = [(0.0, 0.0), (80.0, 0.0), (80.0, 50.0), (0.0, 50.0)]
        ports = [
            {"designator": "J1", "x_mm": 0.0, "y_mm": 25.0, "cutout_width_mm": 10.0, "cutout_height_mm": 4.0, "z_base_mm": 3.0},
            {"designator": "J2", "x_mm": 40.0, "y_mm": 0.0, "cutout_width_mm": 16.0, "cutout_height_mm": 6.0, "z_base_mm": 3.0},
        ]
        verts, faces, meta = build_conforming_tray_mesh(
            outline,
            clearance_mm=1.0,
            wall_mm=2.0,
            floor_mm=2.0,
            inner_height_mm=14.0,
            ports=ports,
            process="fdm",
        )
        topo = meta["topology"]
        self.assertTrue(topo["is_watertight_manifold"], topo)
        self.assertEqual(topo["open_boundary_edges"], 0)
        self.assertEqual(topo["non_manifold_edges"], 0)
        self.assertEqual(topo["orientation_mismatches"], 0)
        # 2 closed through-wall port windows -> genus g = 2 -> Euler characteristic chi = 2 - 2*2 = -2!
        self.assertEqual(meta["punched_port_count"], 2)
        self.assertEqual(topo["genus"], 2)
        self.assertEqual(topo["euler_characteristic"], -2)
        self.assertTrue(topo["euler_matches_2c_minus_2g"])
        self.assertLess(meta["volume_vs_analytical_err_pct"], 0.1, meta)

    def test_02_all_6_oss_boards_watertight_under_30s_with_build123d_blocked(self) -> None:
        manifest_path = ROOT / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        boards = manifest["boards"]
        self.assertEqual(len(boards), 6)

        t0 = time.perf_counter()
        with mock.patch.dict(sys.modules, {"build123d": None, "OCP": None}):
            with tempfile.TemporaryDirectory() as td:
                for b in boards:
                    snap = manifest_path.parent / b["snapshot_file"]
                    res = build_lite_enclosure_from_snapshot(snap, Path(td) / b["id"], process="fdm")
                    topo = res["tray"]["topology"]
                    self.assertTrue(topo["is_watertight_manifold"], f"{b['id']} not watertight: {topo}")
                    self.assertTrue(res["lid_watertight"], f"{b['id']} lid not watertight")
                    self.assertEqual(topo["open_boundary_edges"], 0)
                    self.assertEqual(topo["non_manifold_edges"], 0)
                    self.assertTrue(topo["euler_matches_2c_minus_2g"])
                    self.assertLess(res["tray"]["volume_vs_analytical_err_pct"], 1.0, res["tray"])

                    # Verify Binary STL, OBJ, valid 3MF ZIP+XML, and zero-CDN WebGL HTML
                    stl_p = Path(res["paths"]["stl"])
                    obj_p = Path(res["paths"]["obj"])
                    tmf_p = Path(res["paths"]["threemf"])
                    html_p = Path(res["paths"]["webgl_html"])
                    self.assertGreater(stl_p.stat().st_size, 1000)
                    self.assertGreater(obj_p.stat().st_size, 500)
                    with zipfile.ZipFile(tmf_p, "r") as zf:
                        names = set(zf.namelist())
                        self.assertIn("3D/3dmodel.model", names)
                        self.assertIn("[Content_Types].xml", names)
                        ET.fromstring(zf.read("3D/3dmodel.model"))
                    html_txt = html_p.read_text(encoding="utf-8")
                    self.assertNotIn("https://", html_txt)
                    self.assertIn("getContext(\"webgl\")", html_txt)
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 30.0, f"6 boards took {elapsed:.2f}s (> 30s limit)")

    def test_03_direct_eprj3_and_js_syntax_check(self) -> None:
        eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
        with mock.patch.dict(sys.modules, {"build123d": None, "OCP": None}):
            with tempfile.TemporaryDirectory() as td:
                res = build_lite_enclosure_from_eprj3(eprj3, Path(td), process="cnc")
                self.assertTrue(res["tray"]["topology"]["is_watertight_manifold"])
                html_txt = Path(res["paths"]["webgl_html"]).read_text(encoding="utf-8")
                scripts = re.findall(r"<script[^>]*>(.*?)</script>", html_txt, re.S)
                self.assertTrue(scripts)
                node_exe = shutil.which("node") or (r"D:\node.exe" if Path(r"D:\node.exe").is_file() else None)
                if node_exe:
                    subprocess.run([node_exe, "--check"], input="\n".join(scripts), text=True, check=True)


if __name__ == "__main__":
    unittest.main()
