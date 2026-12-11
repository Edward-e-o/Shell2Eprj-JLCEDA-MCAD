"""Case 06: Opus 5.5 P0-1 coverage audit (conservative collision boxes) + P0-2 shell side openings.

Part A (P0-1) runs twice on a SAFE CLONE of the real Smart Knee Brace V11 project:
  1. 3 real parts are flagged as having no 3D model (C35, C36, U22) and 2 as mesh-dropped
     (U19, USBC3); their STEP solids are stripped from the 29.6 MB board STEP, so the audit
     must report 5/5 missing parts and forbid a false "zero collision" verdict.
  2. Round 1 (no height table): coverage_incomplete=True, audit_status=INCOMPLETE,
     ok_zero_collision=False, coverage_report.json + height_override.template.json written.
  3. Round 2 (height table filled, U19=18.0 mm deliberately too tall): 5/5 overridden,
     coverage_ratio=1.0, and the conservative box catches the预埋 shell collision on U19.

Part B (P0-2) reverse-maps shell side-wall openings back onto the PCB Document layer:
  - Case 01 finds the single left Type-C window.
  - Case 05 finds both left windows and pairs them with U19 / USBC3 at <=0.05 mm offset.
  - Shifting USBC3 +1.000 mm in memory is detected as a 1.000 mm misalignment.
  - The two windows are written to a second clone's PCB1_11.epcb2 on layer 12 and pass
    native format validation with zero newly authored errors.
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import build123d as bd  # noqa: E402

from shell2eprj.cli_bridge import JlcedaCliBridge  # noqa: E402
from shell2eprj.eprj3_io import EpcbDocument, clone_eprj3_project  # noqa: E402
from shell2eprj.mcad_step import analyze_exported_board_step  # noqa: E402
from shell2eprj.shell_openings import (  # noqa: E402
    check_opening_alignment,
    extract_side_openings_from_shell_step,
    write_openings_to_epcb2,
)
from shell2eprj.workflow import audit_3d_project, write_report_pair  # noqa: E402

BASE_DIR = ROOT / "tests" / "cases" / "case05_smart_knee_brace" / "smart_knee_brace_v11_base"
BASE_BOARD_STEP = ROOT / "tests" / "cases" / "case05_smart_knee_brace" / "v11_board_before.step"
CASE05_SHELL = (
    ROOT / "tests" / "cases" / "case05_smart_knee_brace" / "out_knee_brace_3dprint_shell" / "enclosure_assembly.step"
)
CASE01_SHELL = (
    ROOT / "tests" / "cases" / "case01_sunken_typec" / "outputs" / "industrial_b3d" / "enclosure_assembly.step"
)
OUT = ROOT / "tests" / "cases" / "case06_coverage_openings"

NO_MODEL_TARGETS = ["C35", "C36", "U22"]
MESH_TARGETS = ["U19", "USBC3"]
ALL_TARGETS = NO_MODEL_TARGETS + MESH_TARGETS


def _component_ids(doc: EpcbDocument) -> dict[str, str]:
    return {
        str(c.get("designator")): str(c.get("id"))
        for c in doc.list_components()
        if c.get("designator") and c.get("id")
    }


def _flag_missing_models(epcb_path: Path) -> list[dict]:
    """Write Shell2Eprj 3D-model markers directly into COMPONENT body attrs."""
    doc = EpcbDocument.load(epcb_path)
    id_to_des = {v: k for k, v in _component_ids(doc).items()}
    touched: list[dict] = []
    for _i, header, body in doc._recs(doc.pcb_start_idx):
        if header.get("type") != "COMPONENT":
            continue
        des = id_to_des.get(str(header.get("id")))
        if des not in ALL_TARGETS:
            continue
        attrs = body.setdefault("attrs", {})
        if not isinstance(attrs, dict):
            attrs = {}
            body["attrs"] = attrs
        if des in NO_MODEL_TARGETS:
            attrs["Shell2Eprj Model3D"] = "none"
            marker = "none"
        else:
            attrs["Shell2Eprj Model3D Format"] = "mesh"
            marker = "mesh"
        touched.append({"designator": des, "marker": marker, "component_id": str(header.get("id"))})
    doc.save(epcb_path)
    return touched


def _drop_target_solids(board_step: Path, comps_before: list[dict], out_step: Path) -> dict:
    """Strip the 5 flagged components' solids from the exported board STEP."""
    analysis = analyze_exported_board_step(board_step, components_meta=comps_before)
    grouped = analysis["grouped_components"]
    substrate = analysis["substrate"]

    dropped_counts: dict[str, int] = {}
    kept = []
    if substrate is not None:
        kept.append(substrate)
    for des, info in grouped.items():
        solids = list(info.get("solids") or [])
        if des in ALL_TARGETS:
            dropped_counts[des] = len(solids)
            continue
        kept.extend(solids)

    out_step.parent.mkdir(parents=True, exist_ok=True)
    shape = bd.Compound(children=kept)
    bd.export_step(shape, str(out_step))
    return {
        "out_step": str(out_step),
        "out_bytes": out_step.stat().st_size,
        "kept_solid_count": len(kept),
        "dropped_solid_counts": dropped_counts,
        "substrate_kept": substrate is not None,
        "groups_before_drop": len(grouped),
    }


def _coverage_status(rep: dict) -> dict[str, str]:
    cov = rep.get("coverage") or {}
    return {
        str(item.get("designator")): str(item.get("status"))
        for item in (cov.get("components") or [])
        if item.get("designator")
    }


def _pair_by_designator(alignment: dict) -> dict[str, dict]:
    return {
        str(a.get("paired_designator")): a
        for a in (alignment.get("alignments") or [])
        if a.get("paired_designator")
    }


def run_case06() -> dict:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    if not BASE_DIR.exists():
        raise FileNotFoundError(f"缺少 Case 05 基础工程：{BASE_DIR}")
    if not BASE_BOARD_STEP.exists():
        raise FileNotFoundError(f"缺少 Case 05 整板 STEP：{BASE_BOARD_STEP}")

    # ------------------------------------------------------------------ Part A
    copy_dir = OUT / "knee_v11_p01_test"
    copy_eprj3, copy_epcb2 = clone_eprj3_project(BASE_DIR, copy_dir, new_name="knee_v11_p01_test")
    if copy_epcb2.name != "PCB1_11.epcb2":
        raise RuntimeError(f"副本 PCB 文件名异常：{copy_epcb2}")

    # Snapshot pristine metadata BEFORE marking, then mark the copy only.
    pristine_doc = EpcbDocument.load(copy_epcb2)
    comps_before = pristine_doc.list_components()
    touched = _flag_missing_models(copy_epcb2)

    marked_doc = EpcbDocument.load(copy_epcb2)
    marked_meta = {str(c.get("designator")): c for c in marked_doc.list_components()}
    marker_checks = {
        des: {
            "model3d_present": marked_meta[des].get("model3d_present"),
            "model3d_format": marked_meta[des].get("model3d_format"),
        }
        for des in ALL_TARGETS
    }

    dropped_step = OUT / "v11_board_dropped5.step"
    drop_info = _drop_target_solids(BASE_BOARD_STEP, comps_before, dropped_step)

    # Round 1: no height override table -> must be INCOMPLETE, never "zero collision".
    rep1 = audit_3d_project(
        eprj3_path=copy_eprj3,
        shell_step_path=CASE05_SHELL,
        board_step_path=dropped_step,
        work_dir=OUT / "audit_before_override",
        run_client_drc=False,
    )
    cov1 = rep1.get("coverage") or {}
    status1 = _coverage_status(rep1)
    no_model_all_ok = all(status1.get(d) == "no_model" for d in NO_MODEL_TARGETS)
    mesh_all_ok = all(status1.get(d) == "mesh_dropped" for d in MESH_TARGETS)

    template_path = OUT / "audit_before_override" / "height_override.template.json"
    coverage_report_path = OUT / "audit_before_override" / "coverage_report.json"
    template = json.loads(template_path.read_text(encoding="utf-8")) if template_path.exists() else {}
    template_items = {str(it.get("designator")): it for it in template.get("components") or []}
    template_has_all = all(d in template_items for d in ALL_TARGETS)
    template_dims_ok = all(
        float(template_items[d].get("footprint_width_mm") or 0.0) > 0.0
        and float(template_items[d].get("footprint_length_mm") or 0.0) > 0.0
        for d in ALL_TARGETS
        if d in template_items
    )
    artifacts_ok = (
        coverage_report_path.exists()
        and template_path.exists()
        and template_has_all
        and template_dims_ok
    )

    # Round 2: fill height table; U19 deliberately 18.0 mm (taller than the shell ceiling).
    heights = {d: 1.2 for d in ALL_TARGETS}
    heights["U19"] = 18.0
    heights["U22"] = 2.5
    for des, item in template_items.items():
        if des in heights:
            item["height_mm"] = heights[des]
    filled_path = OUT / "height_override_filled.json"
    filled_path.write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")

    rep2 = audit_3d_project(
        eprj3_path=copy_eprj3,
        shell_step_path=CASE05_SHELL,
        board_step_path=dropped_step,
        work_dir=OUT / "audit_after_override",
        run_client_drc=False,
        height_override_path=filled_path,
    )
    cov2 = rep2.get("coverage") or {}
    shell_hits = {str(c.get("designator")): c for c in (rep2.get("shell_collisions") or [])}
    u19_hit = shell_hits.get("U19") or {}
    u19_volume = float(u19_hit.get("intersection_volume_mm3") or 0.0)

    # ------------------------------------------------------------------ Part B
    open1 = extract_side_openings_from_shell_step(
        CASE01_SHELL, out_json_path=OUT / "case01_openings.json"
    )
    case01_left_typec = (
        open1.get("opening_count") == 1
        and len(open1.get("openings") or []) == 1
        and open1["openings"][0].get("edge") == "left"
    )

    open5 = extract_side_openings_from_shell_step(CASE05_SHELL, out_json_path=OUT / "openings.json")
    base_doc5 = EpcbDocument.load(BASE_DIR / "pcb" / "PCB1_11.epcb2")
    comps5 = base_doc5.list_components()
    outline5 = base_doc5.get_board_outline_mm()
    align5 = check_opening_alignment(open5.get("openings") or [], comps5, board_outline_mm=outline5)
    paired5 = _pair_by_designator(align5)
    case05_two_windows = (
        open5.get("opening_count") == 2
        and set(paired5) >= set(MESH_TARGETS)
        and all(float(paired5[d].get("abs_error_mm")) <= 0.05 for d in MESH_TARGETS)
        and all(open5["openings"][i].get("edge") == "left" for i in range(2))
    )

    comps_shifted = copy.deepcopy(comps5)
    for comp in comps_shifted:
        if str(comp.get("designator")) == "USBC3":
            comp["y_mm"] = float(comp.get("y_mm") or 0.0) + 1.0
    align_shift = check_opening_alignment(open5.get("openings") or [], comps_shifted, board_outline_mm=outline5)
    shifted = _pair_by_designator(align_shift).get("USBC3") or {}
    before_off = float((paired5.get("USBC3") or {}).get("abs_error_mm") or 0.0)
    after_off = float(shifted.get("abs_error_mm") if shifted.get("abs_error_mm") is not None else -999.0)
    delta = after_off - before_off
    shift_detected = abs(delta - 1.000) <= 0.05 and shifted.get("aligned") is False

    open_dir = OUT / "knee_v11_p02_openings"
    open_eprj3, open_epcb2 = clone_eprj3_project(BASE_DIR, open_dir, new_name="knee_v11_p02_openings")
    doc_open = EpcbDocument.load(open_epcb2)
    written = write_openings_to_epcb2(doc_open, open5.get("openings") or [], align5)
    doc_open.save(open_epcb2)

    layer12_records = 0
    verify_doc = EpcbDocument.load(open_epcb2)
    for _i, header, body in verify_doc._recs(verify_doc.pcb_start_idx):
        if str(header.get("id") or "").startswith("s2e_open_") and int(body.get("layerId") or 0) == 12:
            layer12_records += 1

    fmt_val = JlcedaCliBridge().validate_epcb2(open_epcb2)
    format_ok = bool(fmt_val.get("ok_authored")) and len(written) == 2
    format_public = {
        "ok_authored": fmt_val.get("ok_authored"),
        "summary": fmt_val.get("summary"),
        "authored_errors": fmt_val.get("authored_errors"),
        "builtin_baseline_count": fmt_val.get("builtin_baseline_count"),
        "legacy_warning_count": fmt_val.get("legacy_warning_count"),
        "annotations_written": len(written),
        "layer12_record_count": layer12_records,
    }

    # ------------------------------------------------------------- assertions
    checks = [
        (
            "P0-1 coverage: 3 no_model parts classified",
            cov1.get("no_model_count") == 3 and no_model_all_ok,
            {"no_model_count": cov1.get("no_model_count"), "status": {d: status1.get(d) for d in NO_MODEL_TARGETS}},
            "== 3 且 C35/C36/U22 均为 no_model",
        ),
        (
            "P0-1 coverage: 2 mesh_dropped parts classified",
            cov1.get("mesh_dropped_count") == 2 and mesh_all_ok,
            {"mesh_dropped_count": cov1.get("mesh_dropped_count"), "status": {d: status1.get(d) for d in MESH_TARGETS}},
            "== 2 且 U19/USBC3 均为 mesh_dropped",
        ),
        (
            "P0-1 audit: incomplete gate forbids zero-collision claim",
            rep1.get("coverage_incomplete") is True
            and rep1.get("audit_status") == "INCOMPLETE"
            and rep1.get("ok_zero_collision") is False,
            {
                "coverage_incomplete": rep1.get("coverage_incomplete"),
                "audit_status": rep1.get("audit_status"),
                "ok_zero_collision": rep1.get("ok_zero_collision"),
            },
            "incomplete=True, INCOMPLETE, ok_zero=False",
        ),
        (
            "P0-1 artifacts: coverage report + prefilled override template",
            bool(artifacts_ok),
            {
                "coverage_report": coverage_report_path.exists(),
                "template": template_path.exists(),
                "template_has_5": template_has_all,
                "template_dims_ok": template_dims_ok,
                "template_designators": sorted(template_items),
            },
            "两文件落盘且 5 颗封装宽长已预填",
        ),
        (
            "P0-1 override: 5/5 covered, coverage ratio 1.0",
            rep2.get("coverage_incomplete") is False
            and cov2.get("overridden_count") == 5
            and cov2.get("coverage_ratio") == 1.0,
            {
                "coverage_incomplete": rep2.get("coverage_incomplete"),
                "overridden_count": cov2.get("overridden_count"),
                "coverage_ratio": cov2.get("coverage_ratio"),
                "mapped_count": cov2.get("mapped_count"),
                "total_components": cov2.get("total_components"),
            },
            "incomplete=False, overridden=5, ratio=1.0",
        ),
        (
            "P0-1 conservative box catches planted U19 18 mm collision",
            int(rep2.get("shell_collision_count") or 0) >= 1 and u19_volume > 0.0,
            {
                "shell_collision_count": rep2.get("shell_collision_count"),
                "hit_designators": sorted(shell_hits),
                "U19_intersection_volume_mm3": u19_volume,
            },
            "count>=1 且 U19 干涉体积>0",
        ),
        (
            "P0-2 Case 01: single left Type-C window",
            bool(case01_left_typec),
            {
                "opening_count": open1.get("opening_count"),
                "edges": [o.get("edge") for o in open1.get("openings") or []],
                "windows": open1.get("openings"),
            },
            "count==1 且 edge==left",
        ),
        (
            "P0-2 Case 05: two left windows paired to U19/USBC3 <=0.05 mm",
            bool(case05_two_windows),
            {
                "opening_count": open5.get("opening_count"),
                "pairs": {
                    d: {
                        "signed_offset_mm": paired5[d].get("signed_offset_mm"),
                        "abs_error_mm": paired5[d].get("abs_error_mm"),
                        "aligned": paired5[d].get("aligned"),
                    }
                    for d in sorted(paired5)
                },
            },
            "count==2 且 U19/USBC3 偏移<=0.05",
        ),
        (
            "P0-2 +1.000 mm USBC3 shift detected and flagged",
            bool(shift_detected),
            {
                "before_abs_offset_mm": before_off,
                "after_abs_offset_mm": after_off,
                "delta_mm": round(delta, 4),
                "after_aligned": shifted.get("aligned"),
            },
            "|delta-1.000|<=0.05 且 aligned=False",
        ),
        (
            "P0-2 Document-layer annotations validate with 0 new errors",
            bool(format_ok),
            {
                "ok_authored": fmt_val.get("ok_authored"),
                "annotations_written": len(written),
                "layer12_records": layer12_records,
                "authored_error_count": len(fmt_val.get("authored_errors") or []),
            },
            "ok_authored=True 且 写入数==2",
        ),
    ]

    assertions = [
        {"field": field, "ok": bool(ok), "actual": actual, "expected": expected}
        for field, ok, actual, expected in checks
    ]
    all_ok = all(a["ok"] for a in assertions)

    summary = (
        f"P0-1：在真实智能护膝 V11 副本上人工制造 5 颗漏件（3 颗 no_model：{', '.join(NO_MODEL_TARGETS)}；"
        f"2 颗 mesh_dropped：{', '.join(MESH_TARGETS)}）。第 1 轮体检覆盖率 "
        f"{cov1.get('effective_covered_count', 0)}/{cov1.get('total_components', 0)}，状态 "
        f"{rep1.get('audit_status')}，ok_zero_collision={rep1.get('ok_zero_collision')}，"
        f"拒绝误报零干涉。第 2 轮填写高度表后 overridden={cov2.get('overridden_count')}、"
        f"覆盖率={cov2.get('coverage_ratio')}，保守碰撞盒检出 U19 预埋撞壳 "
        f"{u19_volume} mm³。"
        f"P0-2：Case 01 检出 {open1.get('opening_count')} 处左壁 Type-C 窗；Case 05 检出 "
        f"{open5.get('opening_count')} 处左壁窗并配对 U19/USBC3（偏移 "
        f"{before_off:.3f} mm）；USBC3 平移 +1.000 mm 后偏移变化 {delta:.3f} mm 且 aligned=False；"
        f"两处窗写入副本 Document 层（layerId=12）共 {layer12_records} 条图元，"
        f"格式校验 ok_authored={fmt_val.get('ok_authored')}。"
    )

    report = {
        "task": "case06_coverage_and_openings",
        "passed": all_ok,
        "assertions": assertions,
        "summary": summary,
        "interference_check": rep1.get("interference_check"),
        "audit_before_override": rep1,
        "audit_after_override": rep2,
        "evidence_grade": {
            "local_static": [
                "真实 Case 05 智能护膝 V11 副本上注入 5 颗 3D 模型缺失标记并剔除对应 STEP 实体，覆盖率审计 5/5 分类准确",
                "未填高度表时硬门禁返回 INCOMPLETE 且禁止判定零干涉；填写后 5/5 保守碰撞盒生效、覆盖率 1.0",
                "U19 预埋 18.0 mm 超高保守盒被外壳顶盖 3D B-Rep 干涉检出，证明漏件不再成为安全盲区",
                "Case 01 / Case 05 外壳 STEP 侧壁开窗反推、器件配对与 1 mm 偏差检出",
                "两处开窗以 Document 层（layerId=12）图元写回 .epcb2 并通过格式校验",
            ],
            "client_required": [
                "嘉立创 EDA 专业版打开写入开窗标注的副本，人工核对侧壁接口对位",
                "真实外壳上机装配验证 USB/开关窗与器件的 1 mm 级对位公差",
            ],
        },
        "coverage_injection": {
            "flags": touched,
            "marker_readback": marker_checks,
            "dropped_step": drop_info,
            "template_filled_heights_mm": heights,
        },
        "openings_case01": open1,
        "openings_case05": open5,
        "opening_alignment_case05": align5,
        "shift_check": {
            "shift_designator": "USBC3",
            "shift_mm": 1.0,
            "before_abs_offset_mm": before_off,
            "after_abs_offset_mm": after_off,
            "delta_mm": round(delta, 4),
            "after": shifted,
            "alignment_after_shift": align_shift,
        },
        "format_validation": format_public,
        "write_targets": {
            "audit_eprj3": str(copy_eprj3),
            "audit_epcb2": str(copy_epcb2),
            "openings_eprj3": str(open_eprj3),
            "openings_epcb2": str(open_epcb2),
        },
    }

    reports = write_report_pair(
        report,
        OUT / "case06_report.json",
        OUT / "case06_report.md",
        OUT / "case06_3d_report.html",
    )
    report["reports"] = reports

    print("\n=== Case 06: 覆盖率审计 + 保守碰撞盒 + 侧壁开窗反推（真机 build123d）===")
    for a in assertions:
        print(f"  [{'OK  ' if a['ok'] else 'FAIL'}] {a['field']} = {a['actual']}  (期望 {a['expected']})")
    print(f"  报告：{reports}")
    print("CASE06_PASSED" if all_ok else "CASE06_FAILED")
    return report


if __name__ == "__main__":
    res = run_case06()
    raise SystemExit(0 if res["passed"] else 1)
