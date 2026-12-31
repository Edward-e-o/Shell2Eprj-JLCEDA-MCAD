"""One-command repository verification suite for Shell2Eprj.

Usage:
    python tests/run_full_verification.py --fast   # Verify unit tests, MCP handshake & existing reports (< 3s)
    uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_full_verification.py
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(cmd: list[str], title: str) -> bool:
    print(f"\n>>> [{title}] {' '.join(cmd)}")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    proc = subprocess.run(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL)
    ok = proc.returncode == 0
    print(f"<<< [{title}] {'PASS' if ok else 'FAIL'} (rc={proc.returncode})")
    return ok


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def _assertion_cell(report: dict) -> str:
    assertions = report.get("assertions")
    total = len(assertions) if isinstance(assertions, list) else 0
    ok = sum(1 for a in assertions if isinstance(a, dict) and a.get("ok")) if total else 0
    passed = bool(report.get("passed"))
    text = f"{ok}/{total}"
    if not passed:
        return f'<span class="warn">{_esc(text)}（未通过）</span>'
    return f'<span class="num">{_esc(text)}</span> 通过'


def _case01_metric(details: dict) -> str:
    if not details:
        return "—"
    return (
        f"沉板残片 {_esc(details.get('substrate_collision_count_before'))}"
        f" → {_esc(details.get('substrate_collision_count_after'))} 处 · "
        f"最终干涉 {_esc(details.get('final_collision_volume_mm3'))} mm³"
    )


def _case02_metric(details: dict) -> str:
    if not details:
        return "—"
    return (
        f"{_esc(details.get('outline_point_count'))} 顶点板框 · "
        f"{_esc(details.get('mounting_holes'))} 个安装孔 · "
        f"限高 {_esc(details.get('first_region_max_height_mm'))} mm · "
        f"超高命中 {_esc(details.get('height_violation_hits'))} 处"
    )


def _case03_metric(details: dict) -> str:
    if not details:
        return "—"
    return (
        f"分支 A 冲突 {_esc(details.get('branch_a_before'))}"
        f" → {_esc(details.get('branch_a_after'))} · "
        f"分支 B 冲突 {_esc(details.get('branch_b_before'))}"
        f" → 体积 {_esc(details.get('branch_b_after_volume_mm3'))} mm³"
    )


def _case04_metric(report: dict) -> str:
    before = report.get("interference_before") or {}
    after = report.get("interference_after") or {}
    return (
        f"三维干涉 {_esc(before.get('total_interference_volume_mm3'))}"
        f" → {_esc(after.get('total_interference_volume_mm3'))} mm³ · "
        f"DRC 超高件 {len(report.get('height_error_refs_before') or [])}"
        f" → {len(report.get('height_error_refs_after') or [])}"
    )


def _case05_metric(report: dict) -> str:
    before = report.get("interference_before") or {}
    after = report.get("interference_after") or {}
    return (
        f"真板 63 器件 · 干涉 {_esc(before.get('total_interference_volume_mm3'))}"
        f" → {_esc(after.get('total_interference_volume_mm3'))} mm³ · "
        f"最高器件 {_esc(report.get('max_top_component_mm'))} mm"
    )


def generate_acceptance_summary_html(root: Path) -> Path:
    """Generate one-page ACCEPTANCE_SUMMARY.html from all saved case reports."""
    cases_dir = root / "tests" / "cases"
    summary = _read_json(cases_dir / "all_cases_summary.json")
    by_case: dict[str, dict] = {}
    for item in summary.get("cases") or []:
        if isinstance(item, dict) and item.get("case"):
            by_case[str(item["case"])] = item

    case04 = _read_json(cases_dir / "case04_multistep_industrial" / "case04_report.json")
    case05 = _read_json(cases_dir / "case05_smart_knee_brace" / "case05_knee_brace_report.json")
    case06 = _read_json(cases_dir / "case06_coverage_openings" / "case06_report.json")
    case07 = _read_json(cases_dir / "case07_pareto_coopt" / "case07_summary.json")
    case08 = _read_json(cases_dir / "case08_codesign_overflow" / "case08_summary.json")

    specs = [
        ("case01_sunken_typec", "Case 01 · 沉板 Type-C 防废板与双档造壳", None),
        ("case02_l_step_shell", "Case 02 · L 形阶梯外壳反推板框与限高 DRC", None),
        ("case03_eco_conflict", "Case 03 · 改版压薄撞壳双路线急救闭环", None),
        ("case04_multistep_industrial", "Case 04 · 8 顶点双阶梯工业控制盒", case04),
        ("case05_smart_knee_brace", "Case 05 · 智能护膝 V11 真板改造（63 器件）", case05),
        ("case06_coverage_openings", "Case 06 · 缺 3D 模型覆盖率审计与侧壁开窗反推", case06),
        ("case07_pareto_coopt", "Case 07 · 四方案机电热 Pareto 与动态约束压测（63 件真板）", case07),
        ("case08_codesign_overflow", "Case 08 · 整机指标正向生成 .eprj3 骨架与短边 2→0 溢出重排", case08),
    ]

    rows: list[str] = []
    for folder, title, report in specs:
        if report is None:
            item = by_case.get(folder) or {}
            report = {"passed": bool(item.get("passed")), "assertions": item.get("assertions")}
            details = item.get("details") or {}
            if folder.startswith("case01"):
                metric = _case01_metric(details)
            elif folder.startswith("case02"):
                metric = _case02_metric(details)
            else:
                metric = _case03_metric(details)
        else:
            if folder.startswith("case04"):
                metric = _case04_metric(report)
            elif folder.startswith("case05"):
                metric = _case05_metric(report)
            else:
                metric = _esc(report.get("summary") or "—")
        html_map = {
            "case01_sunken_typec": "case01_3d_report.html",
            "case02_l_step_shell": "case02_3d_report.html",
            "case03_eco_conflict": "case03_3d_report.html",
            "case04_multistep_industrial": "case04_3d_report.html",
            "case05_smart_knee_brace": "case05_knee_brace_3d_report.html",
            "case06_coverage_openings": "case06_3d_report.html",
            "case07_pareto_coopt": "01_baseline/smart_knee_brace_v11_pareto_3d_report.html",
            "case08_codesign_overflow": "compact_edge_node_pareto_3d_report.html",
        }
        html_name = html_map.get(folder, f"{folder}_3d_report.html")
        html_path = cases_dir / folder / html_name
        link = (
            f'<a href="tests/cases/{folder}/{html_name}" style="white-space:nowrap;">{_esc(html_name)}</a>'
            if html_path.exists()
            else "—"
        )
        rows.append(
            "<tr>"
            f"<td>{_esc(title)}</td>"
            f'<td class="num">{_assertion_cell(report)}</td>'
            f"<td>{metric}</td>"
            f"<td>{link}</td>"
            "</tr>"
        )

    multi = _read_json(cases_dir / "case05_smart_knee_brace" / "multi_model_real_pcb_summary.json")
    model_rows: list[str] = []
    for item in multi.get("results") or []:
        if not isinstance(item, dict):
            continue
        passed = bool(item.get("passed"))
        status = "通过" if passed else f'<span class="warn box">{_esc(item.get("status") or "失败")}</span>'
        model_rows.append(
            "<tr>"
            f"<td>{_esc(item.get('vendor'))}</td>"
            f"<td>{_esc(item.get('model'))}</td>"
            f"<td>{status}</td>"
            f"<td>{_esc(item.get('detail'))}</td>"
            "</tr>"
        )

    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tested = _esc(multi.get("total_tested", "—"))
    passed_count = _esc(multi.get("passed_count", "—"))

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shell2Eprj 工程总验收表</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 32px 24px 48px;
    background: #f6f7f9; color: #1f2937;
    font-family: "Segoe UI", "Microsoft YaHei", system-ui, -apple-system, sans-serif;
    font-size: 14px; line-height: 1.6;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  header {{ border-left: 3px solid #1d4ed8; padding-left: 14px; margin-bottom: 24px; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; font-weight: 600; }}
  h2 {{ font-size: 16px; margin: 0 0 12px; font-weight: 600; }}
  .meta {{ color: #6b7280; font-size: 12px; }}
  section {{
    background: #ffffff; border: 1px solid #e2e6ec; border-radius: 4px;
    padding: 18px 20px; margin-bottom: 20px;
  }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ border-bottom: 1px solid #e2e6ec; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ font-size: 12px; font-weight: 600; color: #4b5563; background: #f6f7f9; white-space: nowrap; }}
  tr:last-child td {{ border-bottom: none; }}
  td.num, .num {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
  a {{ color: #1d4ed8; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .warn {{ color: #b91c1c; font-weight: 600; }}
  .box {{ display: inline-block; padding: 0 6px; border: 1px solid #eab308; background: #fffbe6; }}
  .note {{ color: #6b7280; font-size: 12px; margin-top: 10px; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>Shell2Eprj：嘉立创板壳防废板 — 工程总验收表</h1>
  <div class="meta">生成时间 {_esc(generated)} · 数据来源：tests/cases 下各案例报告与多模型真板实测日志</div>
</header>

<section>
  <h2>8 大真机与正向协同案例总表</h2>
  <table>
    <thead>
      <tr><th>案例</th><th>断言通过数</th><th>核心量化实测指标</th><th>3D 报告</th></tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
  <div class="note">断言通过数来自各案例 JSON 报告的 assertions 字段；“通过”为纯文本标记，仅异常项标红。</div>
</section>

<section>
  <h2>多模型真板活体 MCP 实测</h2>
  <div class="meta">智能护膝 V11 真板 · 受测 {tested} 个模型 · 通过 {passed_count} 个</div>
  <table>
    <thead>
      <tr><th>厂商</th><th>模型</th><th>状态</th><th>耗时 / 说明</th></tr>
    </thead>
    <tbody>
      {''.join(model_rows)}
    </tbody>
  </table>
</section>
</div>
</body>
</html>
"""
    out = root / "ACCEPTANCE_SUMMARY.html"
    out.write_text(page, encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Shell2Eprj full verification entry point.")
    ap.add_argument("--fast", action="store_true", help="Skip headless JLCEDA runs; verify unit tests, MCP & saved reports")
    args = ap.parse_args()

    results: list[tuple[str, bool]] = []
    results.append(("model_compat & MCP unit tests", _run([sys.executable, "tests/test_model_compat.py"], "Unit Tests")))
    results.append(("gate-check unit tests", _run([sys.executable, "tests/test_gate_check.py"], "Gate Check Tests")))
    results.append(("export-step self-check unit tests", _run([sys.executable, "tests/test_export_self_check.py"], "Export Self-Check Tests")))
    results.append(("WP2 semantic footprint inference tests", _run([sys.executable, "tests/test_footprint_infer.py"], "Footprint Inference Tests")))
    results.append(("v2.0 WP5-WP8 unit tests (ECO/ECIP/Mating/DfAM)", _run([sys.executable, "-m", "unittest", "tests/test_wp5_eco_diff.py", "tests/test_wp6_ecip_heal.py", "tests/test_wp7_mating_envelope.py", "tests/test_wp8_dfam_quote.py"], "v2.0 WP5-WP8 Tests")))
    results.append(("v2.1-v4.1 unit tests (Mating Gate / WP9-WP16 / WP18 Lite Kernel / WP19 FEM V&V / WP20 SARIF & JLC Bundle / WP21 ECO Diff)", _run([sys.executable, "-m", "unittest", "tests/test_autopilot_mating_gate.py", "tests/test_wp9_wp10_physics.py", "tests/test_wp11_pareto_coopt.py", "tests/test_wp12_html_mesh_thermal.py", "tests/test_wp13_calibrate_and_overrides.py", "tests/test_wp13_co_design.py", "tests/test_wp14_nsga2_and_sliders.py", "tests/test_wp15_3d_fem.py", "tests/test_wp16_ecad_vias_fem_coupling.py", "tests/test_wp18_lite_kernel.py", "tests/test_wp19_fem_vv.py", "tests/test_wp20_ecosystem_sarif_jlc_bundle.py", "tests/test_wp21_eco_shell_diff.py"], "v2.1-v4.1 Tests")))
    results.append(("v5.0 WP24 frozen check() 3-light contract", _run([sys.executable, "tests/test_wp24_check_contract.py"], "v5.0 WP24 Check Contract")))
    results.append(("v5.0 WP23 unified 3-form shell & lceda-pro validate", _run([sys.executable, "tests/test_wp23_shell_forms.py"], "v5.0 WP23 Shell Forms")))
    results.append(("v5.0 WP22 2.5D copper FVM (V7/V8) & SolderMask writeback", _run([sys.executable, "tests/test_wp22_copper_ir_drop.py"], "v5.0 WP22 Copper IR-Drop")))
    results.append(("v5.0 WP24 Web Playground, ui-deslop & Studio /api/check", _run([sys.executable, "tests/test_wp24_web_and_ui_deslop.py"], "v5.0 WP24 Web & UI")))

    if not args.fast:
        results.append(("Cases 01-03 end-to-end JLCEDA+build123d", _run([sys.executable, "tests/run_all_cases.py"], "Cases 01-03")))
        results.append(("Case 04 8-part dual-step industrial controller", _run([sys.executable, "tests/run_case04.py"], "Case 04")))
    else:
        # Verify all 5 saved case reports, 3D HTML artifacts, .eext plugin & real-PCB multi-model logs exist & passed
        expected = [
            ROOT / "tests/cases/case01_sunken_typec/case01_3d_report.html",
            ROOT / "tests/cases/case02_l_step_shell/case02_3d_report.html",
            ROOT / "tests/cases/case03_eco_conflict/case03_3d_report.html",
            ROOT / "tests/cases/case04_multistep_industrial/case04_3d_report.html",
            ROOT / "tests/cases/case05_smart_knee_brace/case05_knee_brace_3d_report.html",
            ROOT / "tests/cases/all_cases_summary.json",
            ROOT / "tests/cases/case04_multistep_industrial/case04_report.json",
            ROOT / "tests/cases/case05_smart_knee_brace/case05_knee_brace_report.json",
            ROOT / "tests/cases/case05_smart_knee_brace/multi_model_real_pcb_summary.json",
            ROOT / "tests/cases/case06_coverage_openings/case06_report.json",
            ROOT / "tests/cases/case06_coverage_openings/case06_3d_report.html",
            ROOT / "tests/cases/case06_coverage_openings/openings.json",
            ROOT / "tests/cases/case07_pareto_coopt/case07_summary.json",
            ROOT / "tests/cases/case07_pareto_coopt/case07_report.md",
            ROOT / "tests/cases/case07_pareto_coopt/01_baseline/smart_knee_brace_v11_pareto_3d_report.html",
            ROOT / "tests/cases/case08_codesign_overflow/codesign_input.json",
            ROOT / "tests/cases/case08_codesign_overflow/codesign_receipt.json",
            ROOT / "tests/cases/case08_codesign_overflow/case08_summary.json",
            ROOT / "tests/cases/case08_codesign_overflow/case08_report.md",
            ROOT / "tests/cases/case08_codesign_overflow/compact_edge_node_pareto_3d_report.html",
            ROOT / "tests/cases/v30_6board_baseline/v30_6boards_summary.json",
            ROOT / "tests/cases/v40_6board_benchmark/v40_6boards_summary.json",
            ROOT / "benchmarks/oss_boards_snapshots/MANIFEST.json",
            ROOT / "docs/V30_6BOARDS_PARETO_BASELINE.md",
            ROOT / "docs/V40_6BOARDS_FULL_BENCHMARK.md",
            ROOT / "docs/FEM_VV_REPORT.md",
            ROOT / "docs/index.html",
            ROOT / "action.yml",
            ROOT / "schemas/shell2eprj-check.v1.schema.json",
            ROOT / "schemas/shell-intent.v1.schema.json",
            ROOT / "schemas/jlc-order-manifest.v1.schema.json",
            ROOT / "config/alu_profiles.json",
            ROOT / "tools/lceda_post_export_hook.py",
            ROOT / "config/materials_override.json",
            ROOT / "config/pricing_override.json",
            ROOT / "extension/dist/eext-shell2eprj-studio_v1.1.1.eext",
            ROOT / "extension/dist/eext-shell2eprj-studio_v2.0.0.eext",
            ROOT / "docs/screenshots/v20_compiler_overview.png",
            ROOT / "docs/screenshots/ui_after_deai.png",
            ROOT / "src/shell2eprj/ui_server.py",
            ROOT / "src/shell2eprj/ui_studio.html",
            ROOT / "docs/MULTI_MODEL_COMPATIBILITY.md",
            ROOT / "docs/USER_GUIDE_PLAIN_ZH.md",
            ROOT / "docs/OPUS55_REVIEW_20261211.md",
            ROOT / "docs/EEXT_INSTALL_10MIN.md",
            ROOT / "docs/SOURCES.md",
        ]
        missing = [str(p.relative_to(ROOT)) for p in expected if not p.exists()]
        c123_ok = False
        c4_ok = False
        c5_ok = False
        c6_ok = False
        c7_ok = False
        c8_ok = False
        b6_ok = False
        b6_v4_ok = False
        if not missing:
            c123_ok = bool(json.loads((ROOT / "tests/cases/all_cases_summary.json").read_text(encoding="utf-8")).get("all_passed"))
            c4_ok = bool(json.loads((ROOT / "tests/cases/case04_multistep_industrial/case04_report.json").read_text(encoding="utf-8")).get("passed"))
            c5_ok = bool(json.loads((ROOT / "tests/cases/case05_smart_knee_brace/case05_knee_brace_report.json").read_text(encoding="utf-8")).get("passed"))
            c6_ok = bool(json.loads((ROOT / "tests/cases/case06_coverage_openings/case06_report.json").read_text(encoding="utf-8")).get("passed"))
            c7_ok = bool(json.loads((ROOT / "tests/cases/case07_pareto_coopt/case07_summary.json").read_text(encoding="utf-8")).get("all_passed"))
            c8_ok = bool(json.loads((ROOT / "tests/cases/case08_codesign_overflow/case08_summary.json").read_text(encoding="utf-8")).get("all_passed"))
            b6_ok = bool(json.loads((ROOT / "tests/cases/v30_6board_baseline/v30_6boards_summary.json").read_text(encoding="utf-8")).get("all_passed"))
            b6_v4_ok = bool(json.loads((ROOT / "tests/cases/v40_6board_benchmark/v40_6boards_summary.json").read_text(encoding="utf-8")).get("all_passed"))
        ok = (not missing) and c123_ok and c4_ok and c5_ok and c6_ok and c7_ok and c8_ok and b6_ok and b6_v4_ok
        print(f"\n>>> [Saved Artifacts & Reports Audit] missing={missing} c123_ok={c123_ok} c4_ok={c4_ok} c5_ok={c5_ok} c6_ok={c6_ok} c7_ok={c7_ok} c8_ok={c8_ok} b6_ok={b6_ok} b6_v4_ok={b6_v4_ok}")
        results.append(("Saved 8-case + v4.0 6-board offline benchmark, 3D HTML/VTU, overrides & .eext audit", ok))

    print("\n================ FULL VERIFICATION SUMMARY ================")
    for name, ok in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    all_ok = all(ok for _, ok in results)
    print("FULL_VERIFICATION_PASSED" if all_ok else "FULL_VERIFICATION_FAILED")
    if all_ok:
        summary_path = generate_acceptance_summary_html(ROOT)
        print(f"ACCEPTANCE_SUMMARY: {summary_path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
