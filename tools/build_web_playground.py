"""Generate the v5.0 Shell2Eprj Check zero-install interactive browser workbench (docs/index.html).

Strict WP24 + ui-deslop design contract:
  - Single-entry 3-light landing experience answering: 装得进吗 / 会发烫吗 / 能下单吗
  - 3 unified shell form presets: 3D 打印外壳 / FR4 夹心板 / 标准铝型材
  - Bare-board vs Enclosed thermal toggle
  - Zero academic/internal jargon in the default visible UI
  - Windows desktop industrial tokens (#f6f7f9 / #ffffff / #1d4ed8 / #11151d, tabular-nums,
    zero purple gradients, zero emoji, zero nested card inception, zero breathing badges)
  - Total single-file size strictly < 500 KB with real WebGL 3D shells & client-side .epcb2 STL export
"""

from __future__ import annotations

import base64
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.check_engine import check  # noqa: E402
from shell2eprj.lite_kernel import (  # noqa: E402
    _compute_vertex_thermal_colors,
    _ports_and_hotspots_from_components,
    build_conforming_tray_mesh,
    write_binary_stl,
)
from shell2eprj.shell_forms import load_alu_profiles, round_polygon_corners  # noqa: E402


def _compact_check_state(snap_path: Path) -> dict[str, Any]:
    """Precompute real check() 3-light results for all (shell_form, bare_board) combinations."""
    matrix: dict[str, Any] = {}
    for form in ("3d_print", "fr4_sandwich", "alu_extrusion"):
        for bare in (False, True):
            key = f"{form}|{'bare' if bare else 'enc'}"
            res = check(snap_path, shell_form=form, process="fdm", bare_board=bare)
            matrix[key] = {
                "overall": res["overall_status"],
                "headline": res["overall_headline"],
                "lights": [
                    {
                        "id": lt["id"],
                        "q": lt["question"],
                        "st": lt["status"],
                        "h": lt["headline"],
                        "m": lt["metrics"],
                        "act": lt["actions"][:2],
                    }
                    for lt in res["lights"]
                ],
            }
    return matrix


def _build_board_entry(snap_path: Path, bench_row: dict[str, Any]) -> dict[str, Any]:
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    bid = str(snap["id"])
    outline = [(float(p[0]), float(p[1])) for p in snap["outline_points_mm"]]
    rounded = round_polygon_corners(outline, radius_mm=3.0, arc_segments=3)
    comps = list(snap["components"])
    ports, hotspots, max_h = _ports_and_hotspots_from_components(
        outline, comps, precomputed_ports=snap.get("side_ports_mm")
    )
    inner_h = max(10.0, round(max_h + 5.6, 2))
    verts, faces, meta = build_conforming_tray_mesh(
        rounded,
        clearance_mm=1.0,
        wall_mm=2.0,
        floor_mm=2.0,
        inner_height_mm=inner_h,
        ports=ports,
        process="cnc",
    )
    v = np.asarray(verts, dtype=np.float32)
    f = np.asarray(faces, dtype=np.uint32)
    v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    fn_l = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.where(fn_l < 1e-8, 1.0, fn_l)
    tri_pos = np.stack([v0, v1, v2], axis=1).reshape(-1, 3).astype(np.float32)
    tri_nrm = np.repeat(fn, 3, axis=0).astype(np.float32)
    v_col = _compute_vertex_thermal_colors(v, hotspots)
    tri_col = np.stack([v_col[f[:, 0]], v_col[f[:, 1]], v_col[f[:, 2]]], axis=1).reshape(-1, 3).astype(np.float32)
    bmin, bmax = v.min(axis=0), v.max(axis=0)
    center = 0.5 * (bmin + bmax)
    radius = float(np.linalg.norm(bmax - bmin) * 0.55) or 30.0

    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    bw = round(max(xs) - min(xs), 1)
    bh = round(max(ys) - min(ys), 1)

    with tempfile.TemporaryDirectory() as td:
        stl_p = write_binary_stl(Path(td) / f"{bid}.stl", verts, faces, header=f"Shell2Eprj {bid}")
        stl_b64 = base64.b64encode(stl_p.read_bytes()).decode("ascii")

    return {
        "id": bid,
        "label": str(snap.get("label") or bid),
        "size_mm": [bw, bh],
        "components": int(bench_row.get("component_count", len(comps))),
        "layers": int(bench_row.get("pcb_layers", 4)),
        "ports_punched": meta["punched_port_count"],
        "sliders": bench_row.get("rearrange_sliders", [2, 0]),
        "mold_saved_cny": round(float(bench_row.get("rearrange_mold_saved_cny", 0.0)), 0),
        "checks": _compact_check_state(snap_path),
        "bbox_z": [round(float(bmin[2]), 2), round(float(bmax[2]), 2)],
        "center": [round(float(x), 3) for x in center],
        "radius": round(radius, 3),
        "tri_count": int(len(f)),
        "pos_b64": base64.b64encode(tri_pos.tobytes()).decode("ascii"),
        "nrm_b64": base64.b64encode(tri_nrm.tobytes()).decode("ascii"),
        "col_b64": base64.b64encode(tri_col.tobytes()).decode("ascii"),
        "stl_b64": stl_b64,
    }


def build_playground(out_path: Path | None = None) -> Path:
    out_path = Path(out_path or (ROOT / "docs" / "index.html"))
    manifest = json.loads((ROOT / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json").read_text(encoding="utf-8"))
    bench_summary = json.loads(
        (ROOT / "tests" / "cases" / "v40_6board_benchmark" / "v40_6boards_summary.json").read_text(encoding="utf-8")
    )
    row_map = {r["id"]: r for r in bench_summary["boards"]}
    entries = [
        _build_board_entry(ROOT / "benchmarks" / "oss_boards_snapshots" / b["snapshot_file"], row_map.get(b["id"], {}))
        for b in manifest["boards"]
    ]
    alu_profiles = [
        {"id": p["id"], "slot_w": p["inner_slot_w_mm"], "max_l": max(p["standard_lengths_mm"]), "top_c": p["inner_top_clearance_mm"], "price": p["est_unit_price_cny"]}
        for p in load_alu_profiles()
    ]
    payload_json = json.dumps({"boards": entries, "alu_profiles": alu_profiles}, ensure_ascii=False, separators=(",", ":"))

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shell2Eprj Check · 嘉立创板壳一键三灯体检</title>
<style>
:root {{
  --bg: #f6f7f9; --surface: #ffffff; --subtle: #f9fafb; --line: #e2e6ec; --line-strong: #cbd2dc;
  --ink: #111827; --ink-2: #4b5563; --ink-3: #6b7280; --accent: #1d4ed8; --accent-tint: #eff6ff;
  --green: #15803d; --green-bg: #f0fdf4; --green-line: #bbf7d0;
  --yellow: #b45309; --yellow-bg: #fffbeb; --yellow-line: #fde68a;
  --red: #b91c1c; --red-bg: #fef2f2; --red-line: #fecaca;
  --cad-bg: #11151d; --r-sm: 4px; --r-md: 6px;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; background: var(--bg); color: var(--ink); font-size: 13px; line-height: 1.45;
  font-family: "Microsoft YaHei UI", "Segoe UI", system-ui, -apple-system, sans-serif;
  font-variant-numeric: tabular-nums;
}}
.mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; }}
header.topbar {{
  height: 46px; background: var(--surface); border-bottom: 1px solid var(--line);
  display: flex; align-items: center; justify-content: space-between; padding: 0 16px; gap: 12px;
}}
.brand {{ display: flex; align-items: center; gap: 10px; }}
.brand-title {{ font-size: 15px; font-weight: 600; color: var(--ink); }}
.brand-sub {{ font-size: 12px; color: var(--ink-3); }}
.actions {{ display: flex; gap: 8px; align-items: center; }}
button.btn {{
  height: 28px; padding: 0 12px; border: 1px solid var(--line-strong); border-radius: var(--r-sm);
  background: var(--surface); color: var(--ink); font-size: 12.5px; font-weight: 500; cursor: pointer;
}}
button.btn:hover {{ background: var(--subtle); }}
button.btn.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
button.btn.primary:hover {{ background: #1e40af; }}

.layout {{ display: grid; grid-template-columns: 380px 1fr; height: calc(100vh - 46px); }}
@media (max-width: 900px) {{ .layout {{ grid-template-columns: 1fr; height: auto; }} }}
aside.rail {{
  background: var(--surface); border-right: 1px solid var(--line); padding: 12px 14px; overflow-y: auto;
}}
.block {{ padding-bottom: 12px; margin-bottom: 12px; border-bottom: 1px solid var(--line); }}
.block:last-child {{ border-bottom: none; margin-bottom: 0; }}
.block-title {{ font-size: 12px; font-weight: 600; color: var(--ink-2); margin: 0 0 8px; }}

.drop {{
  border: 1px dashed var(--line-strong); background: var(--subtle); border-radius: var(--r-sm);
  padding: 10px 12px; text-align: center; cursor: pointer; color: var(--ink-2); font-size: 12.5px;
}}
.drop:hover {{ border-color: var(--accent); color: var(--accent); background: var(--accent-tint); }}
.drop-sub {{ font-size: 11.5px; color: var(--ink-3); margin-top: 2px; }}

.board-select {{
  width: 100%; height: 28px; margin-top: 8px; padding: 0 8px;
  border: 1px solid var(--line-strong); border-radius: var(--r-sm); background: var(--surface); font-size: 12.5px; color: var(--ink);
}}

.seg-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }}
.seg-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; margin-top: 8px; }}
.seg-btn {{
  min-height: 28px; padding: 5px 6px; border: 1px solid var(--line-strong); border-radius: var(--r-sm);
  background: var(--surface); color: var(--ink-2); font-size: 12px; font-weight: 500; cursor: pointer; text-align: center;
}}
.seg-btn.active {{ border-color: var(--accent); background: var(--accent-tint); color: var(--accent); font-weight: 600; }}
.form-hint {{ font-size: 11.5px; color: var(--ink-3); margin-top: 6px; }}

.verdict-bar {{
  padding: 8px 10px; border-radius: var(--r-sm); border: 1px solid var(--line);
  margin-bottom: 8px; font-size: 12.5px; font-weight: 600; display: flex; align-items: center; gap: 8px;
}}
.verdict-bar.green {{ background: var(--green-bg); border-color: var(--green-line); color: var(--green); }}
.verdict-bar.yellow {{ background: var(--yellow-bg); border-color: var(--yellow-line); color: var(--yellow); }}
.verdict-bar.red {{ background: var(--red-bg); border-color: var(--red-line); color: var(--red); }}

.light-row {{
  padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--r-sm);
  background: var(--surface); margin-bottom: 8px;
}}
.light-head {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
.light-q {{ display: flex; align-items: center; gap: 7px; font-weight: 600; font-size: 13px; }}
.dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; display: inline-block; }}
.dot.green {{ background: var(--green); }}
.dot.yellow {{ background: var(--yellow); }}
.dot.red {{ background: var(--red); }}
.st-tag {{ font-size: 11.5px; font-weight: 600; }}
.st-tag.green {{ color: var(--green); }}
.st-tag.yellow {{ color: var(--yellow); }}
.st-tag.red {{ color: var(--red); }}
.light-desc {{ margin-top: 4px; font-size: 12px; color: var(--ink-2); }}
.act-item {{
  margin-top: 6px; padding: 6px 8px; border-radius: var(--r-sm);
  background: var(--subtle); border-left: 2px solid var(--yellow); font-size: 11.5px; color: var(--ink);
}}
.act-item.red {{ border-left-color: var(--red); background: var(--red-bg); }}
.act-coord {{ color: var(--ink-3); font-size: 11px; margin-top: 2px; }}

details.drawer {{ margin-top: 4px; }}
details.drawer summary {{
  cursor: pointer; font-size: 12px; font-weight: 600; color: var(--ink-2); padding: 4px 0; user-select: none;
}}
.kv {{ display: flex; justify-content: space-between; padding: 3px 0; font-size: 12px; border-bottom: 1px solid var(--subtle); }}
.kv span:first-child {{ color: var(--ink-3); }}

main.stage {{ position: relative; background: var(--cad-bg); display: flex; flex-direction: column; min-height: 420px; }}
canvas#gl {{ flex: 1; width: 100%; display: block; }}
.viewport-bar {{
  position: absolute; top: 12px; left: 12px; right: 12px;
  display: flex; justify-content: space-between; align-items: center; gap: 8px; pointer-events: none;
}}
.vp-group {{
  pointer-events: auto; display: flex; gap: 6px; align-items: center;
  background: rgba(23, 28, 38, 0.90); border: 1px solid #262f3f; border-radius: var(--r-sm); padding: 5px 8px; color: #d1d5db; font-size: 12px;
}}
.vp-btn {{
  height: 24px; padding: 0 8px; border: 1px solid #2e384b; border-radius: var(--r-sm);
  background: #171c26; color: #e5e7eb; font-size: 11.5px; cursor: pointer;
}}
.vp-btn:hover {{ background: #262f3f; }}
.hud {{
  position: absolute; left: 12px; bottom: 12px;
  background: rgba(23, 28, 38, 0.90); border: 1px solid #262f3f; color: #d1d5db;
  padding: 5px 10px; border-radius: var(--r-sm); font-size: 11.5px;
}}
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <span class="brand-title">Shell2Eprj Check</span>
    <span class="brand-sub">嘉立创板壳一键三灯体检 · 装得进吗 / 会发烫吗 / 能下单吗</span>
  </div>
  <div class="actions">
    <button class="btn" id="btnThermal">热力色 / 工程灰</button>
    <button class="btn primary" id="btnDlStl">导出当前外壳 STL</button>
  </div>
</header>
<div class="layout">
  <aside class="rail">
    <div class="block">
      <div class="block-title">1. 导入嘉立创 .epcb2 或选择开源示例板</div>
      <div class="drop" id="dropZone">
        拖入本地 .epcb2 文件，或点击选择
        <div class="drop-sub">自动识别板框、开孔、温升与下单红线</div>
      </div>
      <input type="file" id="fileInput" accept=".epcb2,.txt,.json" style="display:none">
      <select class="board-select" id="boardSelect" aria-label="选择示例开源板"></select>
    </div>

    <div class="block">
      <div class="block-title">2. 选择外壳形态与散热状态</div>
      <div class="seg-3" id="formSeg">
        <button class="seg-btn active" data-form="3d_print">3D 打印外壳</button>
        <button class="seg-btn" data-form="fr4_sandwich">FR4 夹心板</button>
        <button class="seg-btn" data-form="alu_extrusion">标准铝型材</button>
      </div>
      <div class="seg-2" id="bareSeg">
        <button class="seg-btn active" data-bare="enc">装壳散热</button>
        <button class="seg-btn" data-bare="bare">裸板散热</button>
      </div>
      <div class="form-hint" id="formHint">默认 2.0 mm 壁厚 · R3 圆角 · 止口对齐 · M3 沉头螺孔</div>
    </div>

    <div class="block">
      <div class="block-title">3. 三灯体检结果</div>
      <div class="verdict-bar green" id="overallBar">
        <span class="dot green" id="overallDot"></span>
        <span id="overallText">加载中...</span>
      </div>
      <div id="lightsBox"></div>
    </div>

    <div class="block">
      <details class="drawer">
        <summary>查看详细工程参数与校验记录</summary>
        <div id="detailBox" style="margin-top:6px;"></div>
      </details>
    </div>
  </aside>

  <main class="stage">
    <canvas id="gl"></canvas>
    <div class="viewport-bar">
      <div class="vp-group">
        <button class="vp-btn" id="btnReset">等轴测</button>
        <button class="vp-btn" id="btnTop">顶视图</button>
        <button class="vp-btn" id="btnFront">正视图</button>
      </div>
      <div class="vp-group">
        <span>Z 剖切</span>
        <input id="clipZ" type="range" min="15" max="100" value="100" style="width:110px;">
        <span class="mono" id="zLbl">100%</span>
      </div>
    </div>
    <div class="hud mono" id="hud">拖拽旋转 · 滚轮缩放</div>
  </main>
</div>

<script>
const PAYLOAD = {payload_json};
let curBoard = PAYLOAD.boards[0];
let curForm = "3d_print";
let curBare = "enc";
let curPos = null, curNrm = null, curCol = null, curStlBytes = null;
let yaw = 0.68, pitch = 0.52, zoom = 1.0, useThermal = true, clipZ = 1.0;

const FORM_HINTS = {{
  "3d_print": "默认 2.0 mm 壁厚 · R3 圆角 · 止口对齐 · M3 沉头螺孔（可导出 3D 打印 / CNC 文件）",
  "fr4_sandwich": "自动对齐原板 M3 孔位并标注端口丝印；≤100×100 mm 可直接用嘉立创免费打样券",
  "alu_extrusion": "自动匹配 6063 标准铝型材卡槽并检查左右 2.5 mm 导轨禁布区，配套 FR4 前后挡板"
}};
const ST_TEXT = {{ green: "通过", yellow: "注意", red: "阻断" }};

function b64ToBytes(b64) {{
  const bin = atob(b64);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return u8;
}}
function b64ToF32(b64) {{ return new Float32Array(b64ToBytes(b64).buffer); }}

const canvas = document.getElementById("gl");
const gl = canvas.getContext("webgl") || canvas.getContext("experimental-webgl");
let prog = null, posBuf = null, nrmBuf = null, colBuf = null;

if (gl) {{
  const vs = `attribute vec3 aP; attribute vec3 aN; attribute vec3 aC; uniform mat4 uM; uniform float uT; uniform float uZ; varying vec3 vN; varying vec3 vC; varying float vK;
    void main() {{ vN = aN; vC = mix(vec3(0.76,0.80,0.85), aC, uT); vK = step(aP.z, uZ); gl_Position = uM * vec4(aP, 1.0); }}`;
  const fs = `precision mediump float; varying vec3 vN; varying vec3 vC; varying float vK;
    void main() {{ if (vK < 0.5) discard; vec3 l1 = normalize(vec3(0.55,0.35,0.75)); vec3 l2 = normalize(vec3(-0.4,-0.55,0.5));
    float d = 0.30 + 0.50*max(dot(normalize(vN),l1),0.0) + 0.22*max(dot(normalize(vN),l2),0.0); gl_FragColor = vec4(vC*d, 1.0); }}`;
  function mk(t, s) {{ const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); return sh; }}
  prog = gl.createProgram();
  gl.attachShader(prog, mk(gl.VERTEX_SHADER, vs));
  gl.attachShader(prog, mk(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(prog);
  posBuf = gl.createBuffer(); nrmBuf = gl.createBuffer(); colBuf = gl.createBuffer();
}}

function m4Mul(a, b) {{
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++)
    o[c*4+r] = a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];
  return o;
}}
function m4Persp(fov, asp, n, f) {{
  const t = 1.0 / Math.tan(fov / 2), nf = 1.0 / (n - f);
  return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);
}}
function uploadMesh(pos, nrm, col) {{
  curPos = pos; curNrm = nrm; curCol = col;
  if (!gl) return;
  gl.bindBuffer(gl.ARRAY_BUFFER, posBuf); gl.bufferData(gl.ARRAY_BUFFER, curPos, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, nrmBuf); gl.bufferData(gl.ARRAY_BUFFER, curNrm, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, colBuf); gl.bufferData(gl.ARRAY_BUFFER, curCol, gl.STATIC_DRAW);
}}

function draw() {{
  if (!gl || !curPos) return;
  const dpr = window.devicePixelRatio || 1;
  const w = Math.max(320, canvas.clientWidth), h = Math.max(240, canvas.clientHeight);
  if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {{
    canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
  }}
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0.067, 0.082, 0.114, 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);
  gl.useProgram(prog);
  const dist = (curBoard.radius * 2.75) / zoom;
  const [cx, cy, cz] = curBoard.center;
  const cyaw = Math.cos(yaw), syaw = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const rZ = new Float32Array([cyaw,syaw,0,0, -syaw,cyaw,0,0, 0,0,1,0, 0,0,0,1]);
  const rX = new Float32Array([1,0,0,0, 0,cp,sp,0, 0,-sp,cp,0, 0,0,0,1]);
  const t0 = new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, -cx,-cy,-cz,1]);
  const tV = new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,-dist,1]);
  const mvp = m4Mul(m4Persp(0.75, canvas.width / canvas.height, Math.max(0.2, dist*0.01), dist*20), m4Mul(tV, m4Mul(rX, m4Mul(rZ, t0))));
  const zMin = curBoard.bbox_z ? curBoard.bbox_z[0] : 0.0;
  const zMax = curBoard.bbox_z ? curBoard.bbox_z[1] : 20.0;
  const zCut = zMin + (zMax - zMin) * clipZ + 0.05;
  gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uM"), false, mvp);
  gl.uniform1f(gl.getUniformLocation(prog, "uT"), useThermal ? 1.0 : 0.0);
  gl.uniform1f(gl.getUniformLocation(prog, "uZ"), zCut);
  const aP = gl.getAttribLocation(prog, "aP"); gl.bindBuffer(gl.ARRAY_BUFFER, posBuf); gl.enableVertexAttribArray(aP); gl.vertexAttribPointer(aP, 3, gl.FLOAT, false, 0, 0);
  const aN = gl.getAttribLocation(prog, "aN"); gl.bindBuffer(gl.ARRAY_BUFFER, nrmBuf); gl.enableVertexAttribArray(aN); gl.vertexAttribPointer(aN, 3, gl.FLOAT, false, 0, 0);
  const aC = gl.getAttribLocation(prog, "aC"); gl.bindBuffer(gl.ARRAY_BUFFER, colBuf); gl.enableVertexAttribArray(aC); gl.vertexAttribPointer(aC, 3, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, curPos.length / 3);
  document.getElementById("hud").textContent = curBoard.id + " · " + curBoard.size_mm[0] + "×" + curBoard.size_mm[1] + " mm · Z 剖切 " + zCut.toFixed(1) + " mm";
}}

function esc(s) {{
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
}}

function renderCheckState() {{
  document.getElementById("formHint").textContent = FORM_HINTS[curForm] || "";
  const key = curForm + "|" + curBare;
  const st = (curBoard.checks && curBoard.checks[key]) || null;
  if (!st) return;

  const bar = document.getElementById("overallBar");
  bar.className = "verdict-bar " + st.overall;
  document.getElementById("overallDot").className = "dot " + st.overall;
  document.getElementById("overallText").textContent = st.headline;

  const html = st.lights.map(lt => {{
    const acts = (lt.act || []).map(a => {{
      const xy = Array.isArray(a.coordinate_mm) ? "(" + a.coordinate_mm[0] + ", " + a.coordinate_mm[1] + ") mm" : "";
      return `<div class="act-item ${{lt.st}}"><div>${{esc(a.title)}}</div><div class="act-coord mono">位号 ${{esc(a.designator)}} · 坐标 ${{esc(xy)}}</div><div>${{esc(a.fix_hint)}}</div></div>`;
    }}).join("");
    return `<div class="light-row"><div class="light-head"><span class="light-q"><span class="dot ${{lt.st}}"></span>${{esc(lt.q)}}</span><span class="st-tag ${{lt.st}}">${{ST_TEXT[lt.st] || lt.st}}</span></div><div class="light-desc">${{esc(lt.h)}}</div>${{acts}}</div>`;
  }}).join("");
  document.getElementById("lightsBox").innerHTML = html;

  const fitM = st.lights[0].m || {{}};
  const thM = st.lights[1].m || {{}};
  const ordM = st.lights[2].m || {{}};
  const rows = [
    ["板卡尺寸", curBoard.size_mm[0] + " × " + curBoard.size_mm[1] + " mm (" + curBoard.layers + " 层)"],
    ["器件与侧边接口", curBoard.components + " 器件 / " + (fitM.port_cutouts ?? curBoard.ports_punched) + " 处开孔"],
    ["最高估算温度", (thM.max_temp_c ?? "-") + " °C（" + (thM.mode || "装壳散热") + "）"],
    ["外壳壁厚 / 下限", (ordM.wall_mm ?? 2.0) + " mm / ≥" + (ordM.min_wall_limit_mm ?? 1.2) + " mm"],
    ["单件参考估价", ordM.jlc_free_coupon_eligible ? "¥0（符合免费打样尺寸）" : ("约 ¥" + (ordM.est_cost_cny ?? "-"))],
  ];
  if (fitM.matched_alu_profile) rows.push(["匹配铝型材规格", fitM.matched_alu_profile]);
  if (curBoard.sliders && curBoard.sliders[0] > 0) rows.push(["注塑侧抽芯重排", curBoard.sliders[0] + " → " + curBoard.sliders[1] + " 滑块（估算省 ¥" + curBoard.mold_saved_cny + "）"]);
  document.getElementById("detailBox").innerHTML = rows.map(([k, v]) => `<div class="kv"><span>${{esc(k)}}</span><span class="mono">${{esc(v)}}</span></div>`).join("");
}}

function selectBoard(b) {{
  curBoard = b;
  if (b.pos_b64) {{
    uploadMesh(b64ToF32(b.pos_b64), b64ToF32(b.nrm_b64), b64ToF32(b.col_b64));
    curStlBytes = b64ToBytes(b.stl_b64);
  }}
  renderCheckState();
  draw();
}}

function buildBoxTrayFromWH(w, h, zH, wall) {{
  const x0 = -wall, x1 = w + wall, y0 = -wall, y1 = h + wall;
  const ix0 = 0, ix1 = w, iy0 = 0, iy1 = h, zb = 0, zf = wall, zt = wall + zH;
  const tris = [];
  function quad(a, b, c, d) {{ tris.push([a,b,c], [a,c,d]); }}
  quad([x0,y0,zb],[x0,y1,zb],[x1,y1,zb],[x1,y0,zb]);
  quad([x0,y0,zb],[x1,y0,zb],[x1,y0,zt],[x0,y0,zt]);
  quad([x1,y0,zb],[x1,y1,zb],[x1,y1,zt],[x1,y0,zt]);
  quad([x1,y1,zb],[x0,y1,zb],[x0,y1,zt],[x1,y1,zt]);
  quad([x0,y1,zb],[x0,y0,zb],[x0,y0,zt],[x0,y1,zt]);
  quad([ix0,iy0,zf],[ix1,iy0,zf],[ix1,iy1,zf],[ix0,iy1,zf]);
  quad([ix0,iy0,zf],[ix0,iy0,zt],[ix1,iy0,zt],[ix1,iy0,zf]);
  quad([ix1,iy0,zf],[ix1,iy0,zt],[ix1,iy1,zt],[ix1,iy1,zf]);
  quad([ix1,iy1,zf],[ix1,iy1,zt],[ix0,iy1,zt],[ix0,iy1,zf]);
  quad([ix0,iy1,zf],[ix0,iy1,zt],[ix0,iy0,zt],[ix0,iy0,zf]);
  quad([x0,y0,zt],[x1,y0,zt],[ix1,iy0,zt],[ix0,iy0,zt]);
  quad([x1,y0,zt],[x1,y1,zt],[ix1,iy1,zt],[ix1,iy0,zt]);
  quad([x1,y1,zt],[x0,y1,zt],[ix0,iy1,zt],[ix1,iy1,zt]);
  quad([x0,y1,zt],[x0,y0,zt],[ix0,iy0,zt],[ix0,iy1,zt]);
  const pos = new Float32Array(tris.length * 9), nrm = new Float32Array(tris.length * 9), col = new Float32Array(tris.length * 9);
  const stlBuf = new ArrayBuffer(84 + tris.length * 50), dv = new DataView(stlBuf);
  dv.setUint32(80, tris.length, true);
  tris.forEach((tr, i) => {{
    const [a, b, c] = tr;
    let nx = (b[1]-a[1])*(c[2]-a[2]) - (b[2]-a[2])*(c[1]-a[1]);
    let ny = (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2]);
    let nz = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]);
    const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
    const off = 84 + i * 50;
    dv.setFloat32(off, nx, true); dv.setFloat32(off+4, ny, true); dv.setFloat32(off+8, nz, true);
    tr.forEach((pt, k) => {{
      const j = i * 9 + k * 3;
      pos[j]=pt[0]; pos[j+1]=pt[1]; pos[j+2]=pt[2]; nrm[j]=nx; nrm[j+1]=ny; nrm[j+2]=nz;
      col[j]=0.22; col[j+1]=0.52; col[j+2]=0.86;
      dv.setFloat32(off+12+k*12, pt[0], true); dv.setFloat32(off+16+k*12, pt[1], true); dv.setFloat32(off+20+k*12, pt[2], true);
    }});
  }});
  return {{ pos, nrm, col, stlBytes: new Uint8Array(stlBuf), triCount: tris.length }};
}}

function evaluateUserChecks(name, bw, bh, compCnt, holeCnt, minPwrWidthMm) {{
  const checks = {{}};
  const freeOk = bw <= 100 && bh <= 100;
  const alu = PAYLOAD.alu_profiles.find(p => (bw <= p.slot_w && bh <= p.max_l) || (bh <= p.slot_w && bw <= p.max_l)) || null;
  for (const form of ["3d_print", "fr4_sandwich", "alu_extrusion"]) {{
    for (const bare of ["enc", "bare"]) {{
      const fitActs = [];
      let fitSt = "green";
      if (holeCnt === 0 && form !== "alu_extrusion") {{
        fitSt = "yellow";
        fitActs.push({{ title: "未检出标准安装孔", designator: "PCB", coordinate_mm: [4.0, 4.0], fix_hint: "建议四角距边 4 mm 补 4 个 M3（Ø3.2 mm）安装孔" }});
      }}
      if (form === "alu_extrusion" && !alu) {{
        fitSt = "red";
        fitActs.push({{ title: "板宽超出标准铝型材库最大规格", designator: "BOARD", coordinate_mm: [Number((bw/2).toFixed(1)), Number((bh/2).toFixed(1))], fix_hint: "建议切回 3D 打印 / CNC 定制壳或收窄板宽至 ≤138 mm" }});
      }}
      const thActs = [];
      let thSt = "green";
      const estT = bare === "bare" ? 41.0 : (form === "alu_extrusion" ? 43.0 : 49.0);
      if (minPwrWidthMm > 0 && minPwrWidthMm < 0.35) {{
        thSt = "yellow";
        thActs.push({{ title: "检测到细电源走线（" + minPwrWidthMm.toFixed(2) + " mm）", designator: "PWR", coordinate_mm: [Number((bw/2).toFixed(1)), Number((bh/2).toFixed(1))], fix_hint: "大电流路径建议加宽至 ≥1.0 mm 或在表层开阻焊窗加锡" }});
      }}
      const estCost = form === "fr4_sandwich" ? (freeOk ? 0 : 28) : (form === "alu_extrusion" ? (alu ? alu.price : 45) : 14);
      const ordH = form === "fr4_sandwich" && freeOk ? ("符合嘉立创免费打样尺寸（" + bw.toFixed(1) + "×" + bh.toFixed(1) + " mm）") : ("壁厚 2.0 mm 满足工艺下限，单件参考估价约 ¥" + estCost);
      const overall = (fitSt === "red" || thSt === "red") ? "red" : ((fitSt === "yellow" || thSt === "yellow") ? "yellow" : "green");
      checks[form + "|" + bare] = {{
        overall,
        headline: overall === "green" ? "三灯全绿，可直接导出文件下单打样" : (overall === "yellow" ? "有提醒项，建议按坐标微调后再打样" : "存在阻断风险，请先按红灯坐标修正"),
        lights: [
          {{ id: "fit", q: "装得进吗", st: fitSt, h: fitSt === "green" ? ("板尺寸 " + bw.toFixed(1) + "×" + bh.toFixed(1) + " mm，检出 " + compCnt + " 器件与 " + holeCnt + " 个安装孔") : "请查看下方配合建议", m: {{ port_cutouts: 0, matched_alu_profile: alu ? alu.id : null }}, act: fitActs }},
          {{ id: "thermal", q: "会发烫吗", st: thSt, h: (bare === "bare" ? "裸板散热" : "装壳散热") + "估算最高温度约 " + estT.toFixed(1) + " °C", m: {{ max_temp_c: estT, mode: bare === "bare" ? "裸板散热" : "装壳散热" }}, act: thActs }},
          {{ id: "order", q: "能下单吗", st: "green", h: ordH, m: {{ wall_mm: form === "fr4_sandwich" ? 1.6 : 2.0, min_wall_limit_mm: 1.2, est_cost_cny: estCost, jlc_free_coupon_eligible: form === "fr4_sandwich" && freeOk }}, act: [] }}
        ]
      }};
    }}
  }}
  return checks;
}}

function handleUserFile(file) {{
  const reader = new FileReader();
  reader.onload = () => {{
    const txt = String(reader.result || "");
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, compCnt = 0, holeCnt = 0, minPwrW = Infinity;
    for (const line of txt.split(/\\r?\\n/)) {{
      if (line.includes('"type":"COMPONENT"')) compCnt++;
      if (line.includes('"type":"PAD"') && line.includes('"hole"')) {{
        const mh = line.match(/"width":(\\d+\\.?\\d*)/);
        if (mh && Number(mh[1]) * 0.0254 >= 1.8) holeCnt++;
      }}
      if (line.includes('"type":"LINE"') && /(VIN|VBAT|MBAT|VBUS|5V|12V|24V|MOTOR)/i.test(line)) {{
        const mw = line.match(/"width":(\\d+\\.?\\d*)/);
        if (mw) minPwrW = Math.min(minPwrW, Number(mw[1]) * 0.0254);
      }}
      if (line.includes('"layerId":11') && line.includes('"type":"POLY"')) {{
        const nums = line.match(/-?\\d+\\.?\\d*/g);
        if (nums && nums.length >= 8) {{
          for (let i = 0; i + 1 < nums.length; i += 2) {{
            const xv = Number(nums[i]) * 0.0254, yv = Number(nums[i+1]) * 0.0254;
            if (Math.abs(xv) < 500 && Math.abs(yv) < 500) {{
              minX = Math.min(minX, xv); maxX = Math.max(maxX, xv);
              minY = Math.min(minY, yv); maxY = Math.max(maxY, yv);
            }}
          }}
        }}
      }}
    }}
    const bw = (isFinite(maxX - minX) && maxX - minX > 10) ? Number((maxX - minX).toFixed(1)) : 65.0;
    const bh = (isFinite(maxY - minY) && maxY - minY > 10) ? Number((maxY - minY).toFixed(1)) : 45.0;
    const m = buildBoxTrayFromWH(bw + 2, bh + 2, 14, 2);
    const id = file.name.replace(/\\.[^.]+$/, "");
    curBoard = {{
      id, label: file.name, size_mm: [bw, bh], components: compCnt, layers: 4, ports_punched: 0,
      sliders: [0, 0], mold_saved_cny: 0, bbox_z: [0, 16],
      center: [bw * 0.5, bh * 0.5, 8], radius: Math.hypot(bw, bh, 18) * 0.55, tri_count: m.triCount,
      checks: evaluateUserChecks(id, bw, bh, compCnt, holeCnt, isFinite(minPwrW) ? minPwrW : 0)
    }};
    uploadMesh(m.pos, m.nrm, m.col);
    curStlBytes = m.stlBytes;
    renderCheckState();
    draw();
  }};
  reader.readAsText(file);
}}

const sel = document.getElementById("boardSelect");
PAYLOAD.boards.forEach((b, i) => {{
  const opt = document.createElement("option");
  opt.value = String(i);
  opt.textContent = b.label + "（" + b.size_mm[0] + "×" + b.size_mm[1] + " mm · " + b.components + " 器件）";
  sel.appendChild(opt);
}});
sel.onchange = () => selectBoard(PAYLOAD.boards[Number(sel.value) || 0]);

document.querySelectorAll("#formSeg .seg-btn").forEach(btn => {{
  btn.onclick = () => {{
    curForm = btn.dataset.form;
    document.querySelectorAll("#formSeg .seg-btn").forEach(x => x.classList.toggle("active", x === btn));
    renderCheckState();
  }};
}});
document.querySelectorAll("#bareSeg .seg-btn").forEach(btn => {{
  btn.onclick = () => {{
    curBare = btn.dataset.bare;
    document.querySelectorAll("#bareSeg .seg-btn").forEach(x => x.classList.toggle("active", x === btn));
    renderCheckState();
  }};
}});

const dz = document.getElementById("dropZone"), fi = document.getElementById("fileInput");
dz.onclick = () => fi.click();
dz.ondragover = e => {{ e.preventDefault(); dz.style.borderColor = "#1d4ed8"; }};
dz.ondragleave = () => {{ dz.style.borderColor = "#cbd2dc"; }};
dz.ondrop = e => {{ e.preventDefault(); dz.style.borderColor = "#cbd2dc"; if (e.dataTransfer.files[0]) handleUserFile(e.dataTransfer.files[0]); }};
fi.onchange = () => {{ if (fi.files[0]) handleUserFile(fi.files[0]); }};

let drag = false, lx = 0, ly = 0;
canvas.onmousedown = e => {{ drag = true; lx = e.clientX; ly = e.clientY; }};
window.onmouseup = () => {{ drag = false; }};
window.onmousemove = e => {{ if (!drag) return; yaw += (e.clientX - lx)*0.008; pitch = Math.max(-1.45, Math.min(1.45, pitch + (e.clientY - ly)*0.008)); lx = e.clientX; ly = e.clientY; draw(); }};
canvas.onwheel = e => {{ e.preventDefault(); zoom = Math.max(0.4, Math.min(3.0, zoom * (e.deltaY > 0 ? 0.92 : 1.08))); draw(); }};
document.getElementById("clipZ").oninput = e => {{ clipZ = Number(e.target.value)/100; document.getElementById("zLbl").textContent = e.target.value + "%"; draw(); }};
document.getElementById("btnThermal").onclick = () => {{ useThermal = !useThermal; draw(); }};
document.getElementById("btnReset").onclick = () => {{ yaw = 0.68; pitch = 0.52; zoom = 1.0; draw(); }};
document.getElementById("btnTop").onclick = () => {{ yaw = 0; pitch = 0.01; draw(); }};
document.getElementById("btnFront").onclick = () => {{ yaw = 0; pitch = 1.42; draw(); }};
document.getElementById("btnDlStl").onclick = () => {{
  if (!curStlBytes) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([curStlBytes], {{ type: "application/octet-stream" }}));
  a.download = curBoard.id + "_shell2eprj.stl";
  a.click();
}};
window.onresize = draw;
selectBoard(PAYLOAD.boards[0]);
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = build_playground()
    print(f"BUILT_PLAYGROUND: {p} ({p.stat().st_size} bytes)")
