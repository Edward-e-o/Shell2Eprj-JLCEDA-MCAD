"""WP22 unit tests: 2.5D copper FVM (V7), IPC-2152 (V8), real routed .epcb2 & lceda-pro validate."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.check_engine import check, find_banned_jargon
from shell2eprj.copper_ir_drop import (
    analyze_copper_ir_drop,
    apply_soldermask_tin_windows,
    verify_v7_straight_trace_and_neckdown,
    verify_v8_ipc2152_table,
)
from shell2eprj.eprj3_io import EpcbDocument

LCEDA_EXE = Path("D:/lceda-pro/lceda-pro.exe")


def test_wp22_v7_and_v8_benchmarks() -> None:
    v7 = verify_v7_straight_trace_and_neckdown()
    assert v7["passed"] is True, f"V7 failed: {v7}"
    assert v7["rel_error_pct"] < 0.5
    assert v7["neck_localized"] is True

    v8 = verify_v8_ipc2152_table()
    assert v8["passed"] is True, f"V8 failed: {v8}"
    assert v8["max_err_pct"] < 5.0


def test_wp22_unrouted_fixture_graceful_and_routed_real_pcb() -> None:
    # Unrouted fixture must return clean status without crashing
    unrouted = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "pcb" / "PCB1.epcb2"
    r0 = analyze_copper_ir_drop(unrouted)
    assert r0["status"] == "no_routed_copper_traces"
    assert r0["total_joule_power_w"] == 0.0

    # Real routed PCB (PCB1_11.epcb2 if present in workspace) OR synthetic routed test copy
    routed_candidates = [
        ROOT / "tests" / "cases" / "_studio_runs" / "knee_v11_check" / "work_project_copy" / "pcb" / "PCB1_11.epcb2",
    ]
    real_pcb = next((p for p in routed_candidates if p.exists()), None)
    if real_pcb is not None:
        r_real = analyze_copper_ir_drop(real_pcb, copper_oz=1.0, bare_board=True)
        assert r_real["status"] == "analyzed"
        assert r_real["total_lines"] > 500
        assert len(r_real["analyzed_nets"]) >= 1
        assert r_real["max_trace_temp_rise_c"] > 0.0


def test_wp22_routed_hotspot_and_soldermask_writeback_passes_lceda_validate() -> None:
    src_epcb = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "pcb" / "PCB1.epcb2"
    with tempfile.TemporaryDirectory() as td:
        work_epcb = Path(td) / "routed_power_test.epcb2"
        shutil.copy2(src_epcb, work_epcb)

        # Author a clean narrow 0.25mm VIN power trace (10 mil) carrying 4.0A -> guaranteed hotspot
        doc = EpcbDocument.load(work_epcb)
        doc._add(
            "LINE",
            {
                "partitionId": "",
                "groupId": 0,
                "netName": "VIN_12V",
                "layerId": 1,
                "startX": 400.0,
                "startY": 400.0,
                "endX": 1400.0,
                "endY": 400.0,
                "width": 10.0,
                "locked": False,
                "zIndex": -1,
            },
            ident="s2e_test_line_vin",
        )
        doc.save(work_epcb)

        # Analyze in bare-board & enclosed mode -> enclosed rise > bare rise
        res_bare = analyze_copper_ir_drop(work_epcb, copper_oz=1.0, net_currents_a={"VIN_12V": 4.0}, bare_board=True)
        res_enc = analyze_copper_ir_drop(work_epcb, copper_oz=1.0, net_currents_a={"VIN_12V": 4.0}, bare_board=False)
        assert res_bare["status"] == "analyzed"
        assert res_bare["max_trace_temp_rise_c"] > 30.0
        assert res_enc["max_trace_temp_rise_c"] > res_bare["max_trace_temp_rise_c"]
        assert any(p["action"] == "soldermask_tin_window" for p in res_bare["fix_proposals"])

        # Confirm check() surfaces this copper hotspot directly in the thermal light with zero jargon
        chk = check(work_epcb, bare_board=True, net_currents_a={"VIN_12V": 4.0})
        assert chk["lights"][1]["status"] == "red"
        assert any("VIN_12V" in a["title"] for a in chk["lights"][1]["actions"])
        assert find_banned_jargon(chk) == []

        # Non-destructive solder-mask tin-window writeback (0 copper lines modified)
        out_epcb = Path(td) / "routed_power_fixed.epcb2"
        wb = apply_soldermask_tin_windows(work_epcb, res_bare["fix_proposals"], out_epcb2_path=out_epcb)
        assert wb["windows_added"] >= 1
        assert wb["copper_lines_modified"] == 0

        # Real JLCEDA format validate: check authored records cause 0 NEW errors vs input file
        if LCEDA_EXE.exists():
            def _err_count(fp: Path) -> tuple[int, list]:
                proc = subprocess.run(
                    [str(LCEDA_EXE), "format", "validate", "--file", str(fp)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30,
                )
                assert proc.returncode == 0
                v = json.loads(proc.stdout)["value"]
                return int(v["summary"]["error"]), v["problems"]

            base_errs, _ = _err_count(src_epcb)
            new_errs, new_probs = _err_count(out_epcb)
            assert new_errs <= base_errs, f"SolderMask writeback introduced errors ({base_errs} -> {new_errs}): {new_probs}"


if __name__ == "__main__":
    test_wp22_v7_and_v8_benchmarks()
    test_wp22_unrouted_fixture_graceful_and_routed_real_pcb()
    test_wp22_routed_hotspot_and_soldermask_writeback_passes_lceda_validate()
    print("WP22 2.5D copper FVM (V7/V8) & SolderMask writeback tests PASS (3/3)")
