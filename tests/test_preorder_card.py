import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from shell2eprj.cli import main as cli_main
from shell2eprj.preorder_card import render_preorder_card


class TestPreorderCard(unittest.TestCase):
    def test_red_yellow_green_cards(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)

            # 1) RED: 撞壳 + 缺关键 3D 模型
            red_res = render_preorder_card(
                {
                    "gate_passed": False,
                    "coverage": {"covered_components": 36, "total_components": 147, "coverage_ratio": 0.245, "missing_critical_refs": ["SW1", "USB1", "CARD1"]},
                    "audit_summary": {"shell_collision_count": 3, "substrate_collision_count": 0, "total_collision_volume_mm3": 101.551},
                    "fix_suggestions": ["补绑 SW1/USB1/CARD1 的 3D 模型", "放宽外壳高度或开窗后复验"],
                },
                out_dir=out,
                project_name="rhodesepass",
            )
            self.assertEqual(red_res["traffic_light"], "RED")
            self.assertTrue(red_res["png_ok"])
            self.assertIn("rhodesepass", Path(red_res["png"]).name)
            with Image.open(red_res["png"]) as im:
                self.assertEqual(im.size, (1600, 1000))

            # 2) YELLOW: 0 干涉 + 100% 覆盖但含保守高度补录与 DRC 提示
            yel_res = render_preorder_card(
                {
                    "shell_new": {
                        "coverage": "259/259",
                        "coverage_ratio": 1.0,
                        "shell_collision_count": 0,
                        "substrate_collision_count": 0,
                        "total_collision_volume_mm3": 0.0,
                        "ok_zero_collision": True,
                    },
                    "height_override_path": "height_override_SW1.json",
                    "notes": ["SW1 使用保守碰撞盒", "客户端原生 DRC 未执行"],
                },
                out_dir=out,
                project_name="auroraos-all_v2",
            )
            self.assertEqual(yel_res["traffic_light"], "YELLOW")
            self.assertTrue(yel_res["png_ok"])

            # 3) GREEN: 100% 覆盖 + 0 干涉 + 无警告
            grn_res = render_preorder_card(
                {
                    "gate_passed": True,
                    "coverage": {"covered_components": 63, "total_components": 63, "coverage_ratio": 1.0},
                    "audit_summary": {"shell_collision_count": 0, "substrate_collision_count": 0, "total_collision_volume_mm3": 0.0},
                },
                out_dir=out,
                project_name="knee_brace_v11",
            )
            self.assertEqual(grn_res["traffic_light"], "GREEN")
            self.assertTrue(grn_res["png_ok"])

    def test_cli_preorder_card(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.json"
            p.write_text(
                json.dumps(
                    {
                        "gate_passed": True,
                        "coverage": {"covered_components": 10, "total_components": 10, "coverage_ratio": 1.0},
                        "audit_summary": {"shell_collision_count": 0, "substrate_collision_count": 0, "total_collision_volume_mm3": 0.0},
                    }
                ),
                encoding="utf-8",
            )
            rc = cli_main(["preorder-card", "--input", str(p), "--out-dir", td, "--project-name", "demo_board"])
            self.assertEqual(rc, 0)
            self.assertTrue((Path(td) / "demo_board_preorder_check.png").exists())
            self.assertTrue((Path(td) / "demo_board_preorder_check.json").exists())


if __name__ == "__main__":
    unittest.main()
