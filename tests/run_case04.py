"""Case 04: 8-vertex dual-step industrial controller shell -> .eprj3 multi-zone HEIGHT DRC + batch ECO repair.

Demonstrates complex MCAD -> ECAD reverse compilation beyond simple demos:
  1. 8-vertex notched industrial housing with TWO distinct stepped low-clearance zones
     (LOW_Z_1 = 3.5 mm battery/screen pocket, LOW_Z_2 = 6.5 mm heatsink pocket) + 4 M3 holes.
  2. 8-component real LCSC PCB (USB1, SW1, SW2, C1..C5), with SW1 placed in LOW_Z_1 and SW2 in LOW_Z_2.
  3. Compiles outline + BOTH independent HEIGHT rules into .epcb2, passes format validate,
     and triggers JLCEDA Pro v4.1.126 native DRC to catch BOTH SW1 & SW2 simultaneously while
     passing all 6 compliant components (including 3.26 mm USB1 inside the 3.5 mm zone!).
  4. Runs batch ECO move-component repair locking all 6 compliant parts, moving only SW1 & SW2
     into the central 18.1 mm high bay, and re-verifies 0 native HEIGHT DRC errors + 0.000 mm3 3D collision.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.eprj3_io import EpcbDocument, clone_eprj3_project  # noqa: E402
from shell2eprj.enclosure_gen import build_industrial_multistep_shell  # noqa: E402
from shell2eprj.workflow import (  # noqa: E402
    import_shell_to_eprj3,
    resolve_eco_conflict,
    write_report_pair,
)


def _extract_height_error_refs(drc_payload: dict) -> list[str]:
    refs: list[str] = []
    def walk(node):
        if isinstance(node, dict):
            if node.get("errorObjType") == "Height" and isinstance(node.get("obj1"), dict):
                suf = str(node["obj1"].get("suffix") or "").lstrip(": ").strip()
                if suf:
                    refs.append(suf)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)
    walk(drc_payload.get("drc_details") or [])
    return sorted(set(refs))


def run_case04() -> dict:
    case_dir = ROOT / "tests" / "cases" / "case04_multistep_industrial"
    case_dir.mkdir(parents=True, exist_ok=True)

    shell_step = case_dir / "input_industrial_shell.step"
    shell_meta = build_industrial_multistep_shell(shell_step)

    fixture_dir = ROOT / "tests" / "fixtures" / "industrial_controller_board"
    work_dir = case_dir / "work_project"
    eprj3_path, _epcb2 = clone_eprj3_project(fixture_dir, work_dir, "case04_work")

    # Stage 1: MCAD STEP -> .eprj3 (8-vertex outline + 4 M3 holes + 2 HEIGHT zones + native DRC)
    import_res = import_shell_to_eprj3(
        shell_step_path=shell_step,
        eprj3_path=eprj3_path,
        wall_clearance_mm=0.3,
        run_client_drc=True,
    )
    height_refs_before = _extract_height_error_refs(import_res.get("client_drc_and_export") or {})

    # Stage 2: Batch ECO move-component repair (lock 6 compliant parts, move SW1 & SW2 into central high bay)
    eco_res = resolve_eco_conflict(
        eprj3_path=eprj3_path,
        out_dir=case_dir / "out_eco_repair",
        target_max_top_mm=3.5,
        strategy="move-component",
        target_move_pos_mm={"SW1": (31.0, 45.5), "SW2": (46.0, 45.5)},
        shell_step_path=shell_step,
    )
    height_refs_after = _extract_height_error_refs(eco_res.get("client_drc_after_move") or {})

    # Merge key fields so 3D HTML report displays dual orange height zones + before/after collision switch
    combined = {
        "task": "case04_multistep_industrial",
        "shell_step_path": str(shell_step),
        "eprj3_path": str(eprj3_path),
        "shell_meta": shell_meta,
        "board_outline_mm": import_res.get("constraints", {}).get("outline_points_mm"),
        "constraints": import_res.get("constraints"),
        "format_validation": import_res.get("format_validation"),
        "import_stage": import_res,
        "height_error_refs_before": height_refs_before,
        "height_error_refs_after": height_refs_after,
        "eco_stage": eco_res,
        "interference_before": eco_res.get("interference_before"),
        "interference_after": eco_res.get("interference_after"),
        "evidence_grade": {
            "local_static": [
                "8 顶点工业控制盒 STEP 精确提取（8 顶点板框、4 个 M3 孔、双级低矮限高区 3.5 mm & 6.5 mm）",
                "8 颗立创真实器件与双阶梯外壳的 3D B-Rep 布尔求交（修复前双撞壳 -> 修复后 0.000 mm³）",
                "6 颗未授权合规器件坐标逐位锁死校验（100% 不变）",
            ],
            "client_required": [
                "lceda-pro format validate 官方 Schema 零新增错误",
                "嘉立创 4.1.126 原生 pcb_Drc.check 双分区限高拦截（SW1 & SW2 同时报 Maximum Height，USB1/C1-C5 全部放行）",
                "批量挪件回写 .epcb2 后重跑原生 DRC 高度违例归零（2 -> 0）",
            ],
        },
        "summary": (
            f"8 顶点双阶梯工业壳反推：提取 {import_res.get('outline_point_count')} 顶点 / "
            f"{len(import_res.get('constraints', {}).get('mounting_holes_mm', []))} M3孔 / "
            f"{import_res.get('height_region_count')} 独立限高区；原生 DRC 超高拦截 "
            f"{height_refs_before} → 批量挪件后 {height_refs_after}；"
            f"三维干涉 {eco_res.get('interference_before', {}).get('total_interference_volume_mm3')} → "
            f"{eco_res.get('after_collision_volume_mm3')} mm³"
        ),
    }

    checks = [
        ("outline_point_count", import_res.get("outline_point_count") == 8, import_res.get("outline_point_count"), "== 8"),
        ("mounting_holes", len(import_res.get("constraints", {}).get("mounting_holes_mm", [])) == 4, len(import_res.get("constraints", {}).get("mounting_holes_mm", [])), "== 4"),
        ("height_region_count", import_res.get("height_region_count") == 2, import_res.get("height_region_count"), "== 2"),
        ("format_ok_after_import", bool(import_res.get("format_validation", {}).get("ok_authored")), import_res.get("format_validation", {}).get("ok_authored"), "is True"),
        ("drc_catches_both_SW1_SW2_only", height_refs_before == ["SW1", "SW2"], height_refs_before, "== ['SW1', 'SW2']"),
        ("3d_before_catches_2_collisions", eco_res.get("before_shell_collision_count") == 2, eco_res.get("before_shell_collision_count"), "== 2"),
        ("unauthorized_6_parts_locked", bool(eco_res.get("assertions", {}).get("unauthorized_coords_identical")), eco_res.get("assertions", {}).get("unauthorized_coords_identical"), "is True"),
        ("drc_height_errors_cleared", height_refs_after == [], height_refs_after, "== []"),
        ("3d_after_zero_collision", bool(eco_res.get("assertions", {}).get("no_interference_after_move")), eco_res.get("after_collision_volume_mm3"), "== 0.0"),
    ]
    combined["assertions"] = [
        {"field": f, "ok": ok, "actual": act, "expected": exp} for f, ok, act, exp in checks
    ]
    combined["passed"] = all(ok for _, ok, _, _ in checks)

    reports = write_report_pair(combined, case_dir / "case04_report.json")
    combined["reports"] = reports

    print("\n=== Case 04: 8 顶点双阶梯工业控制盒 + 8 器件双区限高 DRC 与批量 ECO 闭环 ===")
    for f, ok, act, exp in checks:
        print(f"  [{'OK  ' if ok else 'FAIL'}] {f} = {act}  (期望 {exp})")
    print(f"  报告：{reports}")
    print("CASE04_PASSED" if combined["passed"] else "CASE04_FAILED")
    return combined


if __name__ == "__main__":
    res = run_case04()
    raise SystemExit(0 if res["passed"] else 1)
