"""Pure-Python unit tests for guarded 3D STEP export (`export-step` / `export_step_with_self_check`).

覆盖以下 8 项核心断言（无 build123d / lceda-pro 依赖，可在 Windows/Ubuntu CI 毫秒级执行）：
1. STEP 物理健全性校验：正常 ISO-10303-21 放行，截断/空文件/无实体直接拦截
2. 覆盖率 < 95% 时即使 0 干涉也阻断导出并隔离
3. 即使总覆盖率 >= 95%（如 98%），只要高危接口/开关（USBC3 / SW1 / J1 / ESP32 天线）缺 3D，仍强制阻断导出
4. 完整端到端隔离行为（mock audit）：不通过时绝不留下干净目标 .step，而是隔离为 .INCOMPLETE_DO_NOT_USE.step
5. 显式 allow_incomplete=True 时允许放行并输出告警自检凭证
6. 全部通过（100% 覆盖 + 有效 STEP + 0 干涉）时放行干净 .step 并清理旧隔离文件
7. Markdown / HTML 自检凭证零 emoji 渲染
8. CLI `export-step --help` 与 MCP `shell2eprj_export_step` 中文别名（"导出自检"）兼容
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shell2eprj import workflow
from shell2eprj.mcp_server import TOOLS, TOOL_FUNCTIONS
from shell2eprj.model_compat import normalize_tool_call
from shell2eprj.workflow import (
    detect_critical_structural_missing,
    evaluate_export_self_check,
    export_step_with_self_check,
    inspect_step_file_integrity,
    render_export_self_check_html,
    render_export_self_check_md,
)

VALID_STEP_SAMPLE = (
    "ISO-10303-21;\n"
    "HEADER;\n"
    "FILE_DESCRIPTION(('Shell2Eprj test STEP'),'2;1');\n"
    "FILE_NAME('board.step','2026-12-14',('test'),('test'),'','','');\n"
    "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\n"
    "ENDSEC;\n"
    "DATA;\n"
    "#10=CLOSED_SHELL('pcb',(#11));\n"
    "#12=MANIFOLD_SOLID_BREP('board_body',#10);\n"
    "#13=MANIFOLD_SOLID_BREP('U1',#10);\n"
    "ENDSEC;\n"
    "END-ISO-10303-21;\n"
)


def _make_audit(
    *,
    coverage_ratio: float = 1.0,
    uncovered: list[str] | None = None,
    components: list[dict] | None = None,
    interference_mm3: float = 0.0,
    substrate_collisions: int = 0,
    shell_collisions: int = 0,
    board_step_path: str = "",
) -> dict:
    uncovered = list(uncovered or [])
    components = list(components or [])
    incomplete = bool(uncovered) or coverage_ratio < 1.0
    cov = {
        "coverage_ratio": coverage_ratio,
        "uncovered_designators": uncovered,
        "uncovered_count": len(uncovered),
        "components": components,
        "incomplete": incomplete,
        "audit_status": "INCOMPLETE" if incomplete else "COMPLETE",
    }
    return {
        "ok": True,
        "board_step_path": board_step_path,
        "coverage": cov,
        "coverage_audit": cov,
        "coverage_ratio": coverage_ratio,
        "coverage_incomplete": incomplete,
        "uncovered_designators": uncovered,
        "components": components,
        "total_collision_volume_mm3": interference_mm3,
        "total_interference_volume_mm3": interference_mm3,
        "substrate_collision_count": substrate_collisions,
        "shell_collision_count": shell_collisions,
        "audit_status": cov["audit_status"],
    }


def test_1_step_integrity_validation():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        good = tmp / "good.step"
        good.write_text(VALID_STEP_SAMPLE, encoding="utf-8")
        res_good = inspect_step_file_integrity(good)
        assert res_good["ok"] is True, res_good
        assert res_good["manifold_solid_count"] == 2, res_good

        tiny = tmp / "tiny.step"
        tiny.write_text("ISO-10303-21;", encoding="utf-8")
        res_tiny = inspect_step_file_integrity(tiny)
        assert res_tiny["ok"] is False, res_tiny

        no_solids = tmp / "empty_data.step"
        no_solids.write_text(
            "ISO-10303-21;\n" + ("/* pad */\n" * 40) + "DATA;\nENDSEC;\nEND-ISO-10303-21;\n",
            encoding="utf-8",
        )
        res_empty = inspect_step_file_integrity(no_solids)
        assert res_empty["ok"] is False, res_empty


def test_2_coverage_below_redline_blocks():
    audit = _make_audit(
        coverage_ratio=0.90,
        uncovered=["R1", "R2"],
        components=[
            {"designator": "R1", "status": "no_model", "footprint": "R0402"},
            {"designator": "R2", "status": "no_model", "footprint": "R0402"},
        ],
    )
    res = evaluate_export_self_check(audit, {"ok": True, "size_bytes": 1024, "manifold_solid_count": 50})
    assert res["export_passed"] is False, res
    assert res["status"] == "EXPORT_BLOCKED_INCOMPLETE", res


def test_3_high_coverage_still_blocks_when_critical_connector_missing():
    # 98% overall coverage (> 95%!) BUT USBC3 & SW1 are missing/mesh_dropped -> MUST STILL BLOCK!
    audit = _make_audit(
        coverage_ratio=0.98,
        uncovered=["USBC3", "SW1", "U22"],
        components=[
            {"designator": "USBC3", "status": "mesh_dropped", "footprint": "USB-C-16P"},
            {"designator": "SW1", "status": "mesh_dropped", "footprint": "SK12D07_SWITCH"},
            {"designator": "U22", "status": "no_model", "footprint": "ESP32-C3-MINI-1"},
        ],
    )
    hits = detect_critical_structural_missing(audit)
    hit_refs = {h["designator"] for h in hits}
    assert {"USBC3", "SW1", "U22"}.issubset(hit_refs), f"Expected all 3 critical parts detected, got {hits}"

    res = evaluate_export_self_check(
        audit,
        {"ok": True, "size_bytes": 4096, "manifold_solid_count": 60},
        min_coverage_ratio=0.95,
        strict_critical=True,
    )
    assert res["export_passed"] is False, res
    assert res["status"] == "EXPORT_BLOCKED_CRITICAL_MISSING", res
    assert any(r["code"] == "EXPORT_CRITICAL_STRUCTURAL_MISSING" for r in res["reasons"]), res["reasons"]


def test_4_quarantine_blocks_clean_step_release():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        fake_proj = tmp / "demo.eprj3"
        fake_proj.write_text("{}", encoding="utf-8")
        raw_step = tmp / "raw_partial.step"
        raw_step.write_text(VALID_STEP_SAMPLE, encoding="utf-8")
        target_step = tmp / "out" / "demo_board.step"
        # Pre-plant a stale clean step to prove quarantine removes stale clean output!
        target_step.parent.mkdir(parents=True, exist_ok=True)
        target_step.write_text("STALE_OLD_STEP", encoding="utf-8")

        fake_audit = _make_audit(
            coverage_ratio=0.80,
            uncovered=["SW1", "USB1"],
            components=[
                {"designator": "SW1", "status": "mesh_dropped", "footprint": "SWITCH"},
                {"designator": "USB1", "status": "no_model", "footprint": "TYPE-C"},
            ],
            board_step_path=str(raw_step),
        )
        with mock.patch.object(workflow, "_prepare_safe_project", return_value=fake_proj), \
             mock.patch.object(workflow, "audit_3d_project", return_value=fake_audit):
            rep = export_step_with_self_check(fake_proj, out_step_path=target_step)

        assert rep["export_passed"] is False, rep
        assert rep["export_exit_code"] == 2, rep
        assert rep["delivered_step_path"] is None, rep
        assert not target_step.exists(), "Clean target STEP must NOT exist when self-check fails!"
        q_path = Path(rep["quarantined_step_path"])
        assert q_path.exists() and ".INCOMPLETE_DO_NOT_USE.step" in q_path.name, q_path
        assert Path(rep["reports"]["json"]).exists()
        assert Path(rep["reports"]["markdown"]).exists()
        assert Path(rep["reports"]["html"]).exists()


def test_5_allow_incomplete_override_releases_with_warning():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        fake_proj = tmp / "demo.eprj3"
        fake_proj.write_text("{}", encoding="utf-8")
        raw_step = tmp / "raw_partial.step"
        raw_step.write_text(VALID_STEP_SAMPLE, encoding="utf-8")
        target_step = tmp / "out" / "demo_board.step"

        fake_audit = _make_audit(
            coverage_ratio=0.85,
            uncovered=["SW1"],
            components=[{"designator": "SW1", "status": "mesh_dropped"}],
            board_step_path=str(raw_step),
        )
        with mock.patch.object(workflow, "_prepare_safe_project", return_value=fake_proj), \
             mock.patch.object(workflow, "audit_3d_project", return_value=fake_audit):
            rep = export_step_with_self_check(fake_proj, out_step_path=target_step, allow_incomplete=True)

        assert rep["export_passed"] is False
        assert rep["released_with_override"] is True
        assert rep["status"] == "EXPORT_WARN_INCOMPLETE_ALLOWED"
        assert rep["export_exit_code"] == 0
        assert target_step.exists()


def test_6_clean_export_passes_and_cleans_old_quarantine():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        fake_proj = tmp / "clean.eprj3"
        fake_proj.write_text("{}", encoding="utf-8")
        raw_step = tmp / "raw_clean.step"
        raw_step.write_text(VALID_STEP_SAMPLE, encoding="utf-8")
        target_step = tmp / "out" / "clean_board.step"
        old_q = target_step.with_name("clean_board.INCOMPLETE_DO_NOT_USE.step")
        old_q.parent.mkdir(parents=True, exist_ok=True)
        old_q.write_text("OLD_QUARANTINE", encoding="utf-8")

        fake_audit = _make_audit(coverage_ratio=1.0, uncovered=[], board_step_path=str(raw_step))
        with mock.patch.object(workflow, "_prepare_safe_project", return_value=fake_proj), \
             mock.patch.object(workflow, "audit_3d_project", return_value=fake_audit):
            rep = export_step_with_self_check(fake_proj, out_step_path=target_step)

        assert rep["export_passed"] is True, rep
        assert rep["status"] == "EXPORT_VERIFIED", rep
        assert rep["export_exit_code"] == 0
        assert target_step.exists()
        assert not old_q.exists(), "Old quarantine STEP should be removed once clean export succeeds"


def test_7_reports_have_no_emoji():
    audit = _make_audit(
        coverage_ratio=0.80,
        uncovered=["USBC3"],
        components=[{"designator": "USBC3", "status": "mesh_dropped"}],
    )
    rep = evaluate_export_self_check(audit, {"ok": True, "size_bytes": 2048, "manifold_solid_count": 20})
    md = render_export_self_check_md(rep)
    ht = render_export_self_check_html(rep)
    assert "USBC3" in md and "USBC3" in ht
    for bad in ("✅", "❌", "🚨", "🔥", "🌟", "🔧", "⚠", "▶", "😀"):
        assert bad not in md, f"Emoji found in MD: {bad}"
        assert bad not in ht, f"Emoji found in HTML: {bad}"


def test_8_cli_help_and_mcp_alias():
    proc = subprocess.run(
        [sys.executable, "-m", "shell2eprj.cli", "export-step", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONUTF8": "1"},
    )
    assert proc.returncode == 0, proc.stderr
    assert "--allow-incomplete" in proc.stdout and "--no-strict-critical" in proc.stdout, proc.stdout

    assert "shell2eprj_export_step" in TOOL_FUNCTIONS
    norm = normalize_tool_call("导出自检", {"project": "demo.eprj3", "out_step": "demo.step"}, TOOLS)
    assert norm["compat_ok"] is True, norm
    assert norm["tool"] == "shell2eprj_export_step", norm
    assert norm["arguments"]["eprj3_path"] == "demo.eprj3"
    assert norm["arguments"]["out_step_path"] == "demo.step"


if __name__ == "__main__":
    tests = [
        test_1_step_integrity_validation,
        test_2_coverage_below_redline_blocks,
        test_3_high_coverage_still_blocks_when_critical_connector_missing,
        test_4_quarantine_blocks_clean_step_release,
        test_5_allow_incomplete_override_releases_with_warning,
        test_6_clean_export_passes_and_cleans_old_quarantine,
        test_7_reports_have_no_emoji,
        test_8_cli_help_and_mcp_alias,
    ]
    ok_cnt = 0
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
        ok_cnt += 1
    print(f"\nALL {ok_cnt}/{len(tests)} EXPORT SELF-CHECK TESTS PASSED")
