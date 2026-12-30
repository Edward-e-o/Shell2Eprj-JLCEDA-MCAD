"""WP12 Unit Tests: True 3D STL Shell Mesh + Component Thermal Field + Pareto Matrix HTML."""

from __future__ import annotations

import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.report_3d_html import (
    _extract_stl_mesh_payload,
    generate_3d_collision_html,
    generate_3d_html_report,
)

# Full Unicode emoji ranges (emoticons, symbols/pictographs, transport, dingbats, variation selector-16)
_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u27BF"
    "\uFE0F"
    "]"
)


def _cube_triangles(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float
) -> list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]:
    """Return 12 outward-facing triangles of an axis-aligned box."""
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    quads = [
        (0, 3, 2, 1),  # -Z
        (4, 5, 6, 7),  # +Z
        (0, 1, 5, 4),  # -Y
        (2, 3, 7, 6),  # +Y
        (1, 2, 6, 5),  # +X
        (3, 0, 4, 7),  # -X
    ]
    tris = []
    for a, b, c, d in quads:
        tris.append((v[a], v[b], v[c]))
        tris.append((v[a], v[c], v[d]))
    return tris


def _write_binary_stl(path: Path, tris: list, header_prefix: bytes = b"Shell2Eprj WP12 Binary STL") -> Path:
    hdr = bytearray(80)
    hdr[: len(header_prefix)] = header_prefix[:80]
    buf = bytearray(hdr)
    buf += struct.pack("<I", len(tris))
    for v0, v1, v2 in tris:
        buf += struct.pack(
            "<12fH",
            0.0, 0.0, 0.0,
            v0[0], v0[1], v0[2],
            v1[0], v1[1], v1[2],
            v2[0], v2[1], v2[2],
            0,
        )
    path.write_bytes(bytes(buf))
    return path


def _write_ascii_stl(path: Path, tris: list) -> Path:
    lines = ["solid wp12_ascii"]
    for v0, v1, v2 in tris:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        for vx, vy, vz in (v0, v1, v2):
            lines.append(f"      vertex {vx:.4f} {vy:.4f} {vz:.4f}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid wp12_ascii")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _find_node_exe() -> str | None:
    if Path(r"D:\node.exe").is_file():
        return r"D:\node.exe"
    return shutil.which("node")


def _extract_inline_scene_data(html_text: str) -> dict:
    m = re.search(r"window\.__SCENE_DATA__\s*=\s*(\{.*?\});\s*\(function\(\)", html_text, flags=re.S)
    if not m:
        raise AssertionError("window.__SCENE_DATA__ JSON payload not found in HTML")
    raw_json = m.group(1).replace("<\\/", "</")
    return json.loads(raw_json)


class TestWP12HtmlMeshThermal(unittest.TestCase):
    def _sample_report_data(self) -> dict:
        return {
            "task": "wp12_mesh_thermal_pareto",
            "summary": "STM32 工控板机电热联合仿真",
            "board_outline_mm": [[0.0, 0.0], [50.0, 0.0], [50.0, 40.0], [0.0, 40.0]],
            "constraints": {"pcb_thickness_mm": 1.6},
            "industrial_enclosure": {"bbox_mm": {"min": [-2.0, -2.0, -3.0], "max": [52.0, 42.0, 16.0]}},
            "final_interference_check": {
                "components_3d": {
                    "U1": {"bbox": {"min": [18.0, 15.0, 1.6], "max": [26.0, 23.0, 4.2]}, "volume_mm3": 166.4},
                    "U2": {"bbox": {"min": [32.0, 10.0, 1.6], "max": [38.0, 16.0, 3.6]}, "volume_mm3": 72.0},
                    "Q1": {"bbox": {"min": [8.0, 24.0, 1.6], "max": [13.0, 29.0, 3.8]}, "volume_mm3": 55.0},
                    "L1": {"bbox": {"min": [10.0, 8.0, 1.6], "max": [16.0, 14.0, 6.8]}, "volume_mm3": 187.2},
                },
                "substrate_collisions": [],
                "shell_collisions": [],
                "substrate_collision_count": 0,
                "shell_collision_count": 0,
                "total_interference_volume_mm3": 0.0,
            },
            "evidence_grade": {
                "local_static": ["STL 双壳法向提取完成", "稳态热阻网络收敛"],
                "client_required": ["嘉立创 EDA 3D 视口人工抽检"],
            },
        }

    def _sample_thermal_report(self) -> dict:
        return {
            "schema": "shell2eprj.thermal.v1",
            "component_temps_c": {
                "U1": 68.4,
                "Q1": 76.2,
                "L1": 54.8,
                "U2": 43.5,
            },
            "component_powers_w": {
                "U1": 1.15,
                "Q1": 1.45,
                "L1": 0.55,
                "U2": 0.30,
            },
            "hotspots": [
                {"designator": "Q1", "temp_c": 76.2, "power_w": 1.45},
                {"designator": "U1", "temp_c": 68.4, "power_w": 1.15},
                {"designator": "L1", "temp_c": 54.8, "power_w": 0.55},
            ],
            "t_ambient_c": 25.0,
            "t_air_internal_c": 38.2,
            "max_junction_c": 76.2,
            "max_wall_c": 42.6,
            "material_hdt_c": 56.0,
            "chimney_flow_cm3_s": 5.4,
            "total_power_w": 3.45,
        }

    def _sample_structural_report(self) -> dict:
        return {
            "schema": "shell2eprj.structural.v1",
            "snap_fit": {
                "safety_factor": 1.84,
                "insertion_force_n": 9.6,
            },
            "lid_stiffness": {
                "load_n": 30.0,
                "deflection_mm": 0.38,
            },
            "stepped_roof": {
                "volume_saved_pct": 19.4,
            },
        }

    def _sample_pareto_summary(self) -> dict:
        return {
            "selected": "sla_stepped",
            "production_curve": {
                "crossover_qty": 380,
            },
            "schemes": [
                {
                    "id": "fdm_flat",
                    "name": "经济平顶",
                    "process": "fdm",
                    "volume_cm3": 62.4,
                    "max_junction_c": 82.5,
                    "safety_factor": 1.42,
                    "unit_price_cny": 16.5,
                    "amortized_5000_cny": 5.20,
                },
                {
                    "id": "sla_stepped",
                    "name": "阶梯百叶",
                    "process": "sla",
                    "volume_cm3": 50.3,
                    "max_junction_c": 68.4,
                    "safety_factor": 1.84,
                    "unit_price_cny": 28.0,
                    "amortized_5000_cny": 4.85,
                },
                {
                    "id": "sls_pa12",
                    "name": "尼龙耐温",
                    "process": "sls",
                    "volume_cm3": 51.0,
                    "max_junction_c": 71.0,
                    "safety_factor": 2.35,
                    "unit_price_cny": 46.0,
                    "amortized_5000_cny": 6.10,
                },
                {
                    "id": "cnc_al6061",
                    "name": "导热铝壳",
                    "process": "cnc",
                    "volume_cm3": 49.2,
                    "max_junction_c": 46.2,
                    "safety_factor": 4.60,
                    "unit_price_cny": 135.0,
                    "amortized_5000_cny": 29.50,
                },
            ],
        }

    def test_01_stl_mesh_extractor_binary_ascii_and_deterministic_decimation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="s2e_wp12_stl_") as td:
            td_p = Path(td)
            cube_tris = _cube_triangles(0.0, 50.0, 0.0, 40.0, 0.0, 15.0)
            self.assertEqual(len(cube_tris), 12)

            # Even with "solid ..." in the 80-byte binary header, binary detection must hold
            bin_stl = _write_binary_stl(td_p / "cube_bin.stl", cube_tris, header_prefix=b"solid binary_cube")
            p_bin = _extract_stl_mesh_payload(bin_stl, max_triangles=900)
            self.assertIsNotNone(p_bin)
            assert p_bin is not None
            self.assertEqual(p_bin["source_triangles"], 12)
            self.assertEqual(p_bin["triangle_count"], 12)
            self.assertEqual(len(p_bin["verts"]), 12 * 9)
            self.assertEqual(len(p_bin["normals"]), 12 * 3)
            self.assertEqual(p_bin["bbox"], {"min": [0, 0, 0], "max": [50, 40, 15]})

            # ASCII STL compatibility
            asc_stl = _write_ascii_stl(td_p / "cube_ascii.stl", cube_tris)
            p_asc = _extract_stl_mesh_payload(asc_stl, max_triangles=900)
            self.assertIsNotNone(p_asc)
            assert p_asc is not None
            self.assertEqual(p_asc["triangle_count"], 12)
            self.assertEqual(p_asc["verts"], p_bin["verts"])
            self.assertEqual(p_asc["normals"], p_bin["normals"])

            # Deterministic uniform downsampling (> 900 tris -> <= 900 tris) & compact JSON size
            dense_tris = []
            for k in range(200):  # 200 * 12 = 2400 triangles
                off = round(k * 0.123, 4)
                dense_tris.extend(_cube_triangles(off, off + 10.25, 0.5, 20.75, -2.5, 8.15))
            dense_stl = _write_binary_stl(td_p / "dense.stl", dense_tris)
            dec1 = _extract_stl_mesh_payload(dense_stl, max_triangles=900)
            dec2 = _extract_stl_mesh_payload(dense_stl, max_triangles=900)
            assert dec1 is not None and dec2 is not None
            self.assertEqual(dec1["source_triangles"], 2400)
            self.assertLessEqual(dec1["triangle_count"], 900)
            self.assertEqual(dec1["triangle_count"], 900)
            self.assertEqual(dec1["verts"], dec2["verts"], "STL decimation must be 100% deterministic")
            self.assertEqual(dec1["normals"], dec2["normals"])

            # Single 900-tri decimated payload & dual-shell HTML embedded size budget (~30-60 KB)
            single_json = json.dumps(dec1, separators=(",", ":"))
            self.assertLess(len(single_json.encode("utf-8")), 52_000)

            base_html = td_p / "base_no_stl.html"
            dual_html = td_p / "dual_dense_stl.html"
            generate_3d_collision_html(self._sample_report_data(), base_html)
            generate_3d_collision_html(
                self._sample_report_data(),
                dual_html,
                shell_stls={"bottom": str(dense_stl), "top": str(dense_stl)},
            )
            delta_kb = (dual_html.stat().st_size - base_html.stat().st_size) / 1024.0
            self.assertGreater(delta_kb, 20.0)
            self.assertLess(delta_kb, 65.0, f"Dual-shell HTML delta {delta_kb:.1f} KB exceeded ~30-60 KB target")

    def test_02_full_v3_html_mesh_thermal_structural_pareto_and_js_syntax(self) -> None:
        with tempfile.TemporaryDirectory(prefix="s2e_wp12_html_") as td:
            td_p = Path(td)
            bot_stl = _write_binary_stl(
                td_p / "enclosure_bottom.stl",
                _cube_triangles(-2.0, 52.0, -2.0, 42.0, -3.0, 6.0),
            )
            top_stl = _write_binary_stl(
                td_p / "enclosure_top.stl",
                _cube_triangles(-2.0, 52.0, -2.0, 42.0, 6.0, 16.0),
            )
            out_html = td_p / "wp12_v3_report.html"

            res_path = generate_3d_collision_html(
                report_data=self._sample_report_data(),
                out_html_path=out_html,
                title="Shell2Eprj v3.0 机电热一体化体检报告",
                shell_stls={"bottom": str(bot_stl), "top": str(top_stl)},
                thermal_report=self._sample_thermal_report(),
                structural_report=self._sample_structural_report(),
                pareto_summary=self._sample_pareto_summary(),
            )
            self.assertEqual(res_path, out_html)
            self.assertTrue(out_html.is_file())
            html_txt = out_html.read_text(encoding="utf-8")

            # 1. Zero emoji enforcement (ui-deslop)
            emoji_hits = _EMOJI_RE.findall(html_txt)
            self.assertEqual(emoji_hits, [], f"Emoji strictly forbidden by ui-deslop, found: {emoji_hits}")

            # 2. Embedded STL mesh payload verification
            scene_data = _extract_inline_scene_data(html_txt)
            self.assertIn("shell_meshes", scene_data)
            meshes = scene_data["shell_meshes"]
            self.assertIn("bottom", meshes)
            self.assertIn("top", meshes)
            self.assertEqual(meshes["bottom"]["role"], "bottom")
            self.assertEqual(meshes["top"]["role"], "top")
            self.assertEqual(meshes["bottom"]["triangle_count"], 12)
            self.assertEqual(meshes["top"]["triangle_count"], 12)

            # 3. Interactive toggles, section sliders & thermal field UI controls
            for required_token in (
                'data-toggle="mesh"',
                "外壳实体：显示",
                'data-toggle="thermal"',
                "温度热力场：显示",
                "thermalScale",
                "#2563eb",
                "#10b981",
                "#f59e0b",
                "#dc2626",
                "clipX",
                "clipY",
                "clipZ",
                "clipReset",
                "copyCompCoords",
            ):
                self.assertIn(required_token, html_txt, f"Missing required v3.0 UI token: {required_token}")

            # 4. Right sidebar KPI cards (Thermal + Structural + HDT) & Pareto matrix
            for panel_token in (
                "稳态最高结温",
                "76.2",
                "壳内温升 / 烟囱流量",
                "5.4",
                "HDT 热变形风险状态",
                "U 槽卡扣安全系数",
                "1.84",
                "30N 顶盖挠度",
                "0.38",
                "阶梯缩体省体积",
                "19.4",
                "机电热多方案 Pareto 矩阵",
                "阶梯百叶",
                "导热铝壳",
                'class="pareto-sel"',
                "推荐",
                "¥28.0 / ¥4.85",
            ):
                self.assertIn(panel_token, html_txt, f"Missing sidebar metric/Pareto token: {panel_token}")

            # 5. Node.js syntax check on inline <script>
            self._assert_inline_js_syntax_valid(html_txt, td_p / "check_v3.js")

    def test_03_legacy_backward_compatibility_and_html_escaping(self) -> None:
        with tempfile.TemporaryDirectory(prefix="s2e_wp12_legacy_") as td:
            td_p = Path(td)
            legacy_payload = self._sample_report_data()
            legacy_payload["summary"] = "测试转义 <script>alert(1)</script> & 兼容"
            out_legacy = td_p / "legacy_report.html"

            # Must work identically via original generate_3d_html_report with 2 positional args
            generate_3d_html_report(legacy_payload, out_legacy)
            html_txt = out_legacy.read_text(encoding="utf-8")

            self.assertEqual(_EMOJI_RE.findall(html_txt), [])
            self.assertNotIn("<script>alert(1)</script>", html_txt)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_txt)

            # Without shell_stls / thermal_report / pareto_summary: graceful wireframe fallback
            self.assertIn("外壳线框：显示", html_txt)
            self.assertNotIn('data-toggle="mesh"', html_txt)
            self.assertNotIn('data-toggle="thermal"', html_txt)
            self.assertNotIn("机电热多方案 Pareto 矩阵", html_txt)

            scene_data = _extract_inline_scene_data(html_txt)
            self.assertIsNone(scene_data["shell_meshes"])
            self.assertIsNone(scene_data["thermal"])

            self._assert_inline_js_syntax_valid(html_txt, td_p / "check_legacy.js")

    def test_04_node_runtime_canvas_simulation_section_cut_and_detail_card(self) -> None:
        node_exe = _find_node_exe()
        if not node_exe:
            self.skipTest("node executable not installed")
        with tempfile.TemporaryDirectory(prefix="s2e_wp12_rt_") as td:
            td_p = Path(td)
            bot_stl = _write_binary_stl(td_p / "bot.stl", _cube_triangles(-2.0, 52.0, -2.0, 42.0, -3.0, 6.0))
            top_stl = _write_binary_stl(td_p / "top.stl", _cube_triangles(-2.0, 52.0, -2.0, 42.0, 6.0, 16.0))
            out_html = td_p / "runtime_test.html"
            generate_3d_collision_html(
                report_data=self._sample_report_data(),
                out_html_path=out_html,
                shell_stls={"bottom": str(bot_stl), "top": str(top_stl)},
                thermal_report=self._sample_thermal_report(),
                structural_report=self._sample_structural_report(),
                pareto_summary=self._sample_pareto_summary(),
            )
            html_txt = out_html.read_text(encoding="utf-8")
            script_body = re.findall(r"<script[^>]*>(.*?)</script>", html_txt, flags=re.S)[0]

            harness = r"""
const elements = {};
const toggles = ['mesh', 'thermal', 'shell', 'regions', 'mating'].map(t => mkEl('btn_' + t, {'data-toggle': t}));
const views = ['iso', 'top', 'front', 'side', 'reset'].map(v => mkEl('view_' + v, {'data-view': v}));
function mkEl(id, attrs) {
  const listeners = {};
  const cls = new Set(['on']);
  const el = {
    id,
    value: '100',
    textContent: '',
    innerHTML: '',
    className: '',
    style: {},
    clientWidth: 960,
    clientHeight: 640,
    parentElement: { clientWidth: 960, clientHeight: 640, className: '' },
    classList: {
      add: c => cls.add(c),
      remove: c => cls.delete(c),
      toggle: (c, force) => { if (force === undefined) { cls.has(c) ? cls.delete(c) : cls.add(c); } else { force ? cls.add(c) : cls.delete(c); } },
      contains: c => cls.has(c)
    },
    getAttribute: k => (attrs && attrs[k]) || null,
    addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); },
    _emit: (ev, arg) => { (listeners[ev] || []).forEach(fn => fn(arg || {})); },
    querySelectorAll: () => [],
    setPointerCapture: () => {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 960, height: 640 })
  };
  elements[id] = el;
  return el;
}
let fillCount = 0, hotspotTexts = [];
const ctx2d = {
  setTransform: () => {}, clearRect: () => {}, fillRect: () => {},
  beginPath: () => {}, moveTo: () => {}, lineTo: () => {}, closePath: () => {},
  rect: () => {}, fill: () => { fillCount++; }, stroke: () => {},
  setLineDash: () => {}, save: () => {}, restore: () => {},
  measureText: s => ({ width: String(s).length * 7 }),
  strokeText: () => {},
  fillText: s => { hotspotTexts.push(String(s)); }
};
const canvasEl = mkEl('scene', {});
canvasEl.getContext = () => ctx2d;
['info','mComp','mColl','mVol','mFmt','mDrc','collisionList','compareBadge','sceneSwitch',
 'thermalScale','thermalAmbLbl','clipX','clipY','clipZ','clipXv','clipYv','clipZv','clipReset'].forEach(id => mkEl(id, {}));

let rafCb = null;
global.window = {
  devicePixelRatio: 1,
  addEventListener: () => {}
};
global.navigator = { clipboard: { writeText: () => Promise.resolve() } };
global.requestAnimationFrame = cb => { rafCb = cb; };
global.document = {
  getElementById: id => elements[id] || null,
  querySelectorAll: sel => {
    if (sel === '[data-toggle]') return toggles;
    if (sel === '[data-view]') return views;
    return [];
  }
};
""" + "\n" + script_body + r"""
// Verify initial draw rendered STL shell triangles + Top-3 thermal hotspot labels
if (fillCount < 30) throw new Error('Expected >=30 filled polygons (PCB + components + dual STL shells), got ' + fillCount);
if (!hotspotTexts.some(t => t.includes('Q1 76.2°C'))) throw new Error('Missing Top-1 hotspot label Q1 76.2°C: ' + JSON.stringify(hotspotTexts));
if (!hotspotTexts.some(t => t.includes('U1 68.4°C'))) throw new Error('Missing Top-2 hotspot label U1 68.4°C: ' + JSON.stringify(hotspotTexts));

// Exercise 50% X/Y/Z real-time section clipping
elements.clipX.value = '50'; elements.clipX._emit('input');
elements.clipY.value = '55'; elements.clipY._emit('input');
elements.clipZ.value = '60'; elements.clipZ._emit('input');
if (rafCb) rafCb();

// Exercise toggles (mesh & thermal hide/show)
toggles[0]._emit('click');
if (toggles[0].textContent !== '外壳实体：隐藏') throw new Error('Unexpected mesh toggle text: ' + toggles[0].textContent);
toggles[0]._emit('click');
if (toggles[0].textContent !== '外壳实体：显示') throw new Error('Unexpected mesh toggle text after re-show: ' + toggles[0].textContent);

toggles[1]._emit('click');
if (toggles[1].textContent !== '温度热力场：隐藏') throw new Error('Unexpected thermal toggle text: ' + toggles[1].textContent);
toggles[1]._emit('click');

// Reset clipping and simulate clicking near canvas center where U1 sits ([18..26, 15..23])
elements.clipReset._emit('click');
if (rafCb) rafCb();
let foundInfo = false;
for (let x = 200; x <= 760 && !foundInfo; x += 15) {
  for (let y = 140; y <= 500 && !foundInfo; y += 15) {
    canvasEl._emit('pointerdown', { clientX: x, clientY: y, pointerId: 1 });
    canvasEl._emit('pointerup', { clientX: x, clientY: y, pointerId: 1 });
    if (elements.info.innerHTML.includes('68.4 °C') && elements.info.innerHTML.includes('1.15 W')) {
      foundInfo = true;
    }
  }
}
if (!foundInfo) throw new Error('Clicking U1 did not display temperature (68.4 °C) & power (1.15 W) in #info card: ' + elements.info.innerHTML);
console.log('RUNTIME_OK');
"""
            harness_file = td_p / "runtime_harness.js"
            harness_file.write_text(harness, encoding="utf-8")
            proc = subprocess.run(
                [node_exe, str(harness_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"Runtime JS harness failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
            )
            self.assertIn("RUNTIME_OK", proc.stdout)

    def _assert_inline_js_syntax_valid(self, html_txt: str, tmp_js_path: Path) -> None:
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html_txt, flags=re.S)
        self.assertGreaterEqual(len(scripts), 1, "Expected inline <script> block in HTML")
        node_exe = _find_node_exe()
        if not node_exe:
            return
        for idx, script_body in enumerate(scripts):
            js_file = tmp_js_path.with_name(f"{tmp_js_path.stem}_{idx}.js")
            js_file.write_text(script_body, encoding="utf-8")
            proc = subprocess.run(
                [node_exe, "--check", str(js_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"JS syntax error detected by node --check:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
            )


if __name__ == "__main__":
    unittest.main()
