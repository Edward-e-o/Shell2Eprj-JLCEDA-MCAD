"""Pure Python gate-check unit tests — no build123d/lceda-pro dependency.

覆盖以下断言：
1. 覆盖率 < 95% 时即使干涉 0 也阻断
2. mesh_dropped / no_model 直接阻断
3. 存在 3D 干涉且有建议的情况阻断
4. 100% 且 0 干涉通过
5. MD/HTML 报告渲染无 emoji
6. cli.py gate-check --help 正常
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure src is on PYTHONPATH so we import the package under test
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shell2eprj.workflow import (
    evaluate_gate_decision,
    gate_check_project,
    render_gate_report_html,
    render_gate_report_md,
)
from shell2eprj.model_compat import normalize_tool_call


# ---------------------------------------------------------------------------
# Helper: fake audit_result dicts for various scenarios
# ---------------------------------------------------------------------------

def make_audit(coverage_ratio: float = 0.95,
               total_interference: float = 0.0,
               substrate_collisions: int = 0,
               shell_collisions: int = 0,
               uncovered_designators: list | None = None,
               components: list | None = None,
               coverage_incomplete: bool = False,
               status: str | None = None) -> dict:
    """Build a minimal audit_result dict that mimics output from audit_3d_project."""
    cov = {
        "coverage_ratio": coverage_ratio,
        "uncovered_designators": uncovered_designators or [],
        "components": components or [],
        "audit_status": "INCOMPLETE" if (coverage_incomplete or uncovered_designators) else (status or "COMPLETE"),
    }
    return {
        "coverage_audit": cov,
        "coverage_ratio": coverage_ratio,
        "total_interference_volume_mm3": total_interference,
        "substrate_collision_count": substrate_collisions,
        "shell_collision_count": shell_collisions,
        "uncovered_designators": uncovered_designators or [],
        "components": components or [],
        "coverage_incomplete": coverage_incomplete,
        "audit_status": cov["audit_status"],
    }


# ---------------------------------------------------------------------------
# Test 1: 覆盖率 < 95% 时即使干涉 0 也阻断
# ---------------------------------------------------------------------------
def test_coverage_below_95_blocks_even_with_zero_interference():
    """Coverage < min_coverage_ratio (0.95) should FAIL even if interference is 0."""
    audit = make_audit(coverage_ratio=0.90, total_interference=0.0)
    report = evaluate_gate_decision(audit, min_coverage_ratio=0.95)
    assert report["gate_passed"] is False, f"Expected gate_passed=False, got {report}"
    assert any(r["code"] == "COVERAGE_RATIO_BELOW_MIN" for r in report["reasons"]), \
        f"Expected COVERAGE_RATIO_BELOW_MIN reason, got {report['reasons']}"


# ---------------------------------------------------------------------------
# Test 2: mesh_dropped / no_model 直接阻断
# ---------------------------------------------------------------------------
def test_missing_model_statuses_block():
    """Components with status 'mesh_dropped' or 'no_model' should block the gate."""
    audit = make_audit(
        coverage_ratio=1.0,
        total_interference=0.0,
        uncovered_designators=["U1", "U2"],
        components=[
            {"designator": "U1", "status": "mesh_dropped"},
            {"designator": "U2", "status": "no_model"},
        ],
    )
    report = evaluate_gate_decision(audit, min_coverage_ratio=0.95)
    assert report["gate_passed"] is False, f"Expected gate_passed=False, got {report}"
    codes = {r["code"] for r in report["reasons"]}
    assert any(code.startswith("COVERAGE_") for code in codes), \
        f"Expected COVERAGE_* reason, got {codes}"


# ---------------------------------------------------------------------------
# Test 3: 存在 3D 干涉且有建议的情况阻断
# ---------------------------------------------------------------------------
def test_interference_with_suggestions_blocks():
    """3D interference with non-zero volume and suggestions should block without double-counting."""
    col = {"designator": "U22", "intersection_volume_mm3": 5.23}
    audit = make_audit(
        coverage_ratio=1.0,
        total_interference=5.23,
        substrate_collisions=1,
        shell_collisions=0,
        uncovered_designators=None,
    )
    # Mirror real audit_3d_project nesting where both top-level and interference_check carry collisions
    audit["substrate_collisions"] = [col]
    audit["interference_check"] = {"substrate_collisions": [col], "substrate_collision_count": 1}
    report = evaluate_gate_decision(audit, min_coverage_ratio=0.95)
    assert report["gate_passed"] is False, f"Expected gate_passed=False, got {report}"
    codes = {r["code"] for r in report["reasons"]}
    assert "SUBSTRATE_INTERFERENCE" in codes or "SHELL_INTERFERENCE" in codes, \
        f"Expected interference reason, got {codes}"
    sub_reason = next(r for r in report["reasons"] if r["code"] == "SUBSTRATE_INTERFERENCE")
    assert "1 处" in sub_reason["message"] and "5.23 mm3" in sub_reason["message"], sub_reason
    # Should have fix_suggestions
    assert len(report["fix_suggestions"]) > 0, \
        "Expected non-empty fix_suggestions when interference exists"


# ---------------------------------------------------------------------------
# Test 4: 100% 且 0 干涉通过
# ---------------------------------------------------------------------------
def test_100_percent_zero_interference_passes():
    """Coverage 100% with 0 interference should PASS."""
    audit = make_audit(
        coverage_ratio=1.0,
        total_interference=0.0,
        substrate_collisions=0,
        shell_collisions=0,
        uncovered_designators=[],
    )
    report = evaluate_gate_decision(audit, min_coverage_ratio=0.95)
    assert report["gate_passed"] is True, f"Expected gate_passed=True, got {report}"
    assert report["status"] == "PASS", f"Expected status=PASS, got {report['status']}"
    assert report["coverage_ratio"] == 1.0, f"Expected coverage_ratio=1.0, got {report['coverage_ratio']}"


# ---------------------------------------------------------------------------
# Test 5: MD/HTML 报告渲染无 emoji
# ---------------------------------------------------------------------------
def test_report_render_no_emoji():
    """Rendered markdown and HTML reports should not contain emoji characters."""
    audit = make_audit(
        coverage_ratio=0.90,
        total_interference=30.508,
        substrate_collisions=0,
        shell_collisions=3,
        uncovered_designators=["U19"],
        components=[{"designator": "U19", "status": "mesh_dropped"}],
        coverage_incomplete=True,
    )
    report = evaluate_gate_decision(audit, min_coverage_ratio=0.95)
    assert report["gate_passed"] is False
    md_text = render_gate_report_md(report)
    html_text = render_gate_report_html(report)
    assert "FAIL" in md_text and "U19" in md_text, md_text[:200]
    assert "<html" in html_text.lower() and "U19" in html_text, html_text[:200]
    for bad in ("✅", "❌", "🚨", "🔥", "🌟", "🔧", "▶", "😀"):
        assert bad not in md_text, f"MD contains emoji {bad}"
        assert bad not in html_text, f"HTML contains emoji {bad}"


# ---------------------------------------------------------------------------
# Test 6: cli.py gate-check --help 正常
# ---------------------------------------------------------------------------
def test_cli_gate_check_help():
    """cli.py gate-check --help should run without error (exit code 0)."""
    import subprocess
    result = subprocess.run(
        [sys.executable, "-m", "shell2eprj.cli", "gate-check", "--help"],
        cwd=Path(__file__).resolve().parents[1],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={
            **__import__("os").environ,
            "PYTHONPATH": "src",
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        },
    )
    assert result.returncode == 0, f"gate-check --help failed: {result.stderr}"
    # Should print help text containing key arguments
    assert "eprj3" in result.stdout.lower() or "project" in result.stdout.lower(), \
        f"Expected --help to mention eprj3/project, got: {result.stdout[:200]}"


# ---------------------------------------------------------------------------
# Additional: integration-style test with fake gate_check_project
# ---------------------------------------------------------------------------
def test_gate_check_project_with_shell_less():
    """gate_check_project with shell_step_path=None should run without crashing on mocked data.

    This tests the function signature and basic flow without real CAD dependencies.
    """
    # We can't run the real function without build123d/lceda-pro, but we can verify
    # the function accepts the expected keyword arguments.
    import inspect
    sig = inspect.signature(gate_check_project)
    # Verify key params exist
    assert "eprj3_path" in sig.parameters
    assert "out_dir" in sig.parameters
    assert "shell_step_path" in sig.parameters
    assert "min_coverage_ratio" in sig.parameters
    # shell_step_path should default to None for shell-less mode
    assert sig.parameters["shell_step_path"].default is None
    print("gate_check_project signature validated")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Run all tests
    tests = [
        test_coverage_below_95_blocks_even_with_zero_interference,
        test_missing_model_statuses_block,
        test_interference_with_suggestions_blocks,
        test_100_percent_zero_interference_passes,
        test_report_render_no_emoji,
        test_cli_gate_check_help,
        test_gate_check_project_with_shell_less,
    ]
    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {t.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"ERROR: {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed out of {len(tests)}")
    sys.exit(0 if failed == 0 else 1)
