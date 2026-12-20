"""Unit tests for WP1 on-disk binary geometry cache (geom_cache.py)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import build123d as bd
from shell2eprj import geom_cache, mcad_step


def _make_demo_board_step(path: Path) -> None:
    sub = bd.Pos(20, 15, 0.8) * bd.Box(40, 30, 1.6)
    c1 = bd.Pos(10, 10, 1.6 + 2.5) * bd.Box(6, 6, 5.0)
    c2 = bd.Pos(28, 18, 1.6 + 4.0) * bd.Box(8, 5, 8.0)
    bd.export_step(bd.Compound(children=[sub, c1, c2]), str(path))


def _make_tight_shell_step(path: Path) -> None:
    outer = bd.Pos(20, 15, 3.0) * bd.Box(48, 38, 10.0)
    inner = bd.Pos(20, 15, 3.0) * bd.Box(44, 34, 6.0)
    bd.export_step(outer - inner, str(path))


class TestGeomCache(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cache_dir = self.tmp / "cache"
        self._old_dir = os.environ.get("S2E_CACHE_DIR")
        self._old_en = os.environ.get("S2E_DISK_CACHE")
        os.environ["S2E_CACHE_DIR"] = str(self.cache_dir)
        os.environ["S2E_DISK_CACHE"] = "1"
        mcad_step._BOARD_STEP_CACHE.clear()
        self.board_step = self.tmp / "demo_board.step"
        self.shell_step = self.tmp / "tight_shell.step"
        _make_demo_board_step(self.board_step)
        _make_tight_shell_step(self.shell_step)
        self.meta = [
            {"designator": "U1", "x_mm": 10.0, "y_mm": 10.0, "model3d_present": True},
            {"designator": "C1", "x_mm": 28.0, "y_mm": 18.0, "model3d_present": True},
        ]

    def tearDown(self) -> None:
        if self._old_dir is None:
            os.environ.pop("S2E_CACHE_DIR", None)
        else:
            os.environ["S2E_CACHE_DIR"] = self._old_dir
        if self._old_en is None:
            os.environ.pop("S2E_DISK_CACHE", None)
        else:
            os.environ["S2E_DISK_CACHE"] = self._old_en
        mcad_step._BOARD_STEP_CACHE.clear()
        self._tmp.cleanup()

    def test_1_save_and_disk_reload_exact_match(self) -> None:
        b1 = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        key = geom_cache.make_key(self.board_step, len(self.meta), 1.6)
        self.assertIsNotNone(key)
        entry = self.cache_dir / key
        self.assertTrue((entry / "substrate.brep").is_file())
        self.assertTrue((entry / "bbox_index.json").is_file())
        self.assertTrue((entry / "comps").is_dir())

        mcad_step._BOARD_STEP_CACHE.clear()
        b2 = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        self.assertEqual(b1["component_count"], b2["component_count"])
        self.assertEqual(b1["substrate_bbox"], b2["substrate_bbox"])
        self.assertEqual(set(b1["grouped_components"].keys()), set(b2["grouped_components"].keys()))

    def test_2_interference_exact_parity_with_and_without_cache(self) -> None:
        os.environ["S2E_DISK_CACHE"] = "0"
        mcad_step._BOARD_STEP_CACHE.clear()
        r_nocache = mcad_step.check_3d_interferences(
            self.board_step, components_meta=self.meta, shell_step_path=self.shell_step
        )

        os.environ["S2E_DISK_CACHE"] = "1"
        mcad_step._BOARD_STEP_CACHE.clear()
        _ = mcad_step.check_3d_interferences(
            self.board_step, components_meta=self.meta, shell_step_path=self.shell_step
        )
        # Clear in-memory cache so second call MUST load from disk binary cache
        mcad_step._BOARD_STEP_CACHE.clear()
        r_disk = mcad_step.check_3d_interferences(
            self.board_step, components_meta=self.meta, shell_step_path=self.shell_step
        )
        self.assertEqual(r_nocache["shell_collision_count"], r_disk["shell_collision_count"])
        self.assertGreater(r_disk["shell_collision_count"], 0)
        self.assertAlmostEqual(
            r_nocache["total_interference_volume_mm3"],
            r_disk["total_interference_volume_mm3"],
            places=3,
        )

    def test_3_disable_flag_skips_disk_writes(self) -> None:
        os.environ["S2E_DISK_CACHE"] = "0"
        mcad_step._BOARD_STEP_CACHE.clear()
        _ = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        self.assertFalse(self.cache_dir.exists())

    def test_4_corrupt_brep_auto_recovers(self) -> None:
        _ = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        key = geom_cache.make_key(self.board_step, len(self.meta), 1.6)
        (self.cache_dir / key / "substrate.brep").write_bytes(b"CORRUPTED_GARBAGE_BYTES")
        mcad_step._BOARD_STEP_CACHE.clear()
        b = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        self.assertEqual(b["component_count"], 2)
        self.assertGreater((self.cache_dir / key / "substrate.brep").stat().st_size, 100)

    def test_5_corrupt_json_auto_recovers(self) -> None:
        _ = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        key = geom_cache.make_key(self.board_step, len(self.meta), 1.6)
        (self.cache_dir / key / "bbox_index.json").write_text("{bad json", encoding="utf-8")
        mcad_step._BOARD_STEP_CACHE.clear()
        b = mcad_step.analyze_exported_board_step(self.board_step, components_meta=self.meta)
        self.assertEqual(b["component_count"], 2)

    def test_6_substrate_collisions_persisted_in_index(self) -> None:
        _ = mcad_step.check_3d_interferences(
            self.board_step, components_meta=self.meta, shell_step_path=self.shell_step
        )
        key = geom_cache.make_key(self.board_step, len(self.meta), 1.6)
        mcad_step._BOARD_STEP_CACHE.clear()
        b = geom_cache.load_cached_board(self.board_step, len(self.meta), 1.6)
        self.assertIsNotNone(b)
        self.assertIn("_substrate_collisions_cache", b)


if __name__ == "__main__":
    unittest.main(verbosity=2)
