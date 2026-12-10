"""One-command repository verification suite for Shell2Eprj.

Usage:
    python tests/run_full_verification.py --fast   # Verify unit tests, MCP handshake & existing reports (< 3s)
    uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_full_verification.py
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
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


def main() -> int:
    ap = argparse.ArgumentParser(description="Shell2Eprj full verification entry point.")
    ap.add_argument("--fast", action="store_true", help="Skip headless JLCEDA runs; verify unit tests, MCP & saved reports")
    args = ap.parse_args()

    results: list[tuple[str, bool]] = []
    results.append(("model_compat & MCP unit tests", _run([sys.executable, "tests/test_model_compat.py"], "Unit Tests")))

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
            ROOT / "extension/dist/eext-shell2eprj-studio_v1.0.0.eext",
            ROOT / "src/shell2eprj/ui_server.py",
            ROOT / "src/shell2eprj/ui_studio.html",
            ROOT / "docs/MULTI_MODEL_COMPATIBILITY.md",
            ROOT / "docs/USER_GUIDE_PLAIN_ZH.md",
        ]
        missing = [str(p.relative_to(ROOT)) for p in expected if not p.exists()]
        c123_ok = False
        c4_ok = False
        c5_ok = False
        if not missing:
            c123_ok = bool(json.loads((ROOT / "tests/cases/all_cases_summary.json").read_text(encoding="utf-8")).get("all_passed"))
            c4_ok = bool(json.loads((ROOT / "tests/cases/case04_multistep_industrial/case04_report.json").read_text(encoding="utf-8")).get("passed"))
            c5_ok = bool(json.loads((ROOT / "tests/cases/case05_smart_knee_brace/case05_knee_brace_report.json").read_text(encoding="utf-8")).get("passed"))
        ok = (not missing) and c123_ok and c4_ok and c5_ok
        print(f"\n>>> [Saved Artifacts & Reports Audit] missing={missing} c123_ok={c123_ok} c4_ok={c4_ok} c5_ok={c5_ok}")
        results.append(("Saved 5-case reports, 3D HTML, .eext plugin & AI matrix audit", ok))

    print("\n================ FULL VERIFICATION SUMMARY ================")
    for name, ok in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    all_ok = all(ok for _, ok in results)
    print("FULL_VERIFICATION_PASSED" if all_ok else "FULL_VERIFICATION_FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
