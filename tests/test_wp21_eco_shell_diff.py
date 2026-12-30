"""WP21 unit tests: ECO enclosure cutout impact diff (2 mm USB shift detection, zero false positives, ghost HTML)."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.eco_shell_diff import compute_eco_shell_impact  # noqa: E402
from shell2eprj.eprj3_io import EpcbDocument, clone_eprj3_project  # noqa: E402


class TestWP21EcoShellDiff(unittest.TestCase):
    def test_01_usb_shift_2mm_detected_with_zero_false_positives(self) -> None:
        src_dir = ROOT / "tests" / "fixtures" / "industrial_controller_board"
        with tempfile.TemporaryDirectory() as td:
            old_dir = Path(td) / "rev_old"
            new_dir = Path(td) / "rev_new"
            old_eprj3, _old_epcb2 = clone_eprj3_project(src_dir, old_dir, "rev_old")
            new_eprj3, new_epcb2 = clone_eprj3_project(src_dir, new_dir, "rev_new")

            doc = EpcbDocument.load(new_epcb2)
            comps = doc.list_components()
            usb = next((c for c in comps if "J" in str(c.get("designator", "")).upper() or "USB" in str(c.get("designator", "")).upper()), comps[0])
            des = str(usb["designator"])
            doc.move_component_mm(des, float(usb["x_mm"]), float(usb["y_mm"]) + 2.0)
            doc.save(new_epcb2)

            out_dir = Path(td) / "diff_out"
            rep = compute_eco_shell_impact(old_eprj3, new_eprj3, out_dir=out_dir)
            self.assertEqual(rep["moved_count"], 1, f"Expected exactly 1 moved component (no false positives), got: {rep['moved']}")
            self.assertEqual(rep["moved"][0]["designator"], des)
            self.assertAlmostEqual(rep["moved"][0]["shift_mm"], 2.0, delta=0.02)
            self.assertTrue(rep["moved"][0]["affects_cutout"])
            self.assertTrue(rep["mold_rework_required"])
            self.assertGreater(rep["estimated_mold_rework_cny"], 0.0)

            html_p = Path(rep["paths"]["html"])
            self.assertTrue(html_p.is_file())
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html_p.read_text(encoding="utf-8"), re.S)
            node_exe = shutil.which("node") or (r"D:\node.exe" if Path(r"D:\node.exe").is_file() else None)
            if node_exe:
                subprocess.run([node_exe, "--check"], input="\n".join(scripts), text=True, check=True)


if __name__ == "__main__":
    unittest.main()
