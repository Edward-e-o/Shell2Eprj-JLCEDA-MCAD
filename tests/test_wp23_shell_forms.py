"""WP23 unit tests: Unified 3-form shell compiler, Face+CutoutSpec propagation & real lceda-pro validate."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.check_engine import check, find_banned_jargon, load_board_context
from shell2eprj.eprj3_io import EpcbDocument
from shell2eprj.shell_forms import (
    ALU_PROFILES_PATH,
    compile_shell_form,
    extract_face_cutouts,
    match_alu_profile,
)

LCEDA_EXE = Path("D:/lceda-pro/lceda-pro.exe")


def test_wp23_alu_profiles_no_fabricated_lcsc_skus() -> None:
    raw = ALU_PROFILES_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert data["spec_source"] == "industry_standard_extruded_alu_profile"
    assert len(data["profiles"]) >= 6
    # Strictly zero fabricated LCSC C-numbers
    assert re.findall(r"\bC\d{4,}\b", raw) == [], "Must not contain fabricated LCSC part numbers!"


def test_wp23_unified_3_forms_and_cutout_shift_propagation() -> None:
    eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for form in ("3d_print", "fr4_sandwich", "alu_extrusion"):
            res = check(eprj3, shell_form=form, vent_open_ratio=0.18, out_dir=td_path / form)
            assert res["shell_form"] == form
            assert find_banned_jargon(res) == []
            assert res["elapsed_ms"] < 1500.0
            if form == "3d_print":
                assert Path(res["paths"]["stl"]).exists()
                assert Path(res["paths"]["threemf"]).exists()
            elif form == "fr4_sandwich":
                assert Path(res["paths"]["fr4_top_epcb2"]).exists()
                assert Path(res["paths"]["fr4_bottom_epcb2"]).exists()
            elif form == "alu_extrusion":
                assert Path(res["paths"]["alu_front_faceplate_epcb2"]).exists()
                assert Path(res["paths"]["alu_rear_faceplate_epcb2"]).exists()

        # Verify shared CutoutSpec propagation on a board with edge ports: shift port by +2.00 mm
        sunken = ROOT / "tests" / "fixtures" / "sunken_typec_board" / "sunken_typec_board.eprj3"
        ctx = load_board_context(sunken)
        base_cutouts = extract_face_cutouts(ctx)
        side_ports = [c for c in base_cutouts if c.kind == "port"]
        assert len(side_ports) >= 1
        c0 = side_ports[0]
        ctx_shifted = json.loads(json.dumps({k: v for k, v in ctx.items() if k != "doc"}))
        if c0.face in ("front", "back"):
            ctx_shifted["ports"][0]["x_mm"] = float(ctx_shifted["ports"][0]["x_mm"]) + 2.0
        else:
            ctx_shifted["ports"][0]["y_mm"] = float(ctx_shifted["ports"][0]["y_mm"]) + 2.0
        shifted_cutouts = extract_face_cutouts(ctx_shifted)
        c1 = next(c for c in shifted_cutouts if c.designator == c0.designator)
        assert abs((c1.u_mm - c0.u_mm) - 2.0) < 0.02, f"Expected +2.00mm shift, got {c1.u_mm - c0.u_mm}"


def test_wp23_alu_rail_keepout_detection_and_6_boards() -> None:
    manifest = json.loads((ROOT / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json").read_text(encoding="utf-8"))
    matched_count = 0
    for b in manifest["boards"]:
        snap = ROOT / "benchmarks" / "oss_boards_snapshots" / b["snapshot_file"]
        ctx = load_board_context(snap)
        m = match_alu_profile(ctx)
        if m["matched"]:
            matched_count += 1
        res = check(snap, shell_form="alu_extrusion")
        assert find_banned_jargon(res) == []
    assert matched_count == 6, f"Expected all 6 open-source boards to match a standard aluminum profile, got {matched_count}"

    # Inject a component directly inside the matched 2.5mm slide-rail keepout -> must warn with exact coordinate
    eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
    ctx = load_board_context(eprj3)
    m_base = match_alu_profile(ctx)
    assert m_base["matched"] is True
    xmin, ymin, xmax, ymax = ctx["bbox_mm"]
    rx = xmin + 1.0 if m_base["slide_axis"] == "y" else 0.5 * (xmin + xmax)
    ry = 0.5 * (ymin + ymax) if m_base["slide_axis"] == "y" else ymin + 1.0
    ctx["components"].append(
        {
            "designator": "C_RAIL_TEST",
            "footprint": "C0805",
            "name": "10uF",
            "x_mm": rx,
            "y_mm": ry,
            "width_mm": 2.0,
            "length_mm": 1.2,
            "height_mm": 1.5,
        }
    )
    m_bad = match_alu_profile(ctx)
    assert any(v["designator"] == "C_RAIL_TEST" for v in m_bad["rail_keepout_violations"])


def test_wp23_generated_epcb2_passes_real_lceda_format_validate() -> None:
    eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
    ctx = load_board_context(eprj3)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        fr4 = compile_shell_form(ctx, shell_form="fr4_sandwich", vent_open_ratio=0.15, out_dir=td_path / "fr4")
        alu = compile_shell_form(ctx, shell_form="alu_extrusion", out_dir=td_path / "alu")
        generated = [
            Path(fr4["paths"]["fr4_top_epcb2"]),
            Path(fr4["paths"]["fr4_bottom_epcb2"]),
            Path(alu["paths"]["alu_front_faceplate_epcb2"]),
            Path(alu["paths"]["alu_rear_faceplate_epcb2"]),
        ]
        # Verify structural round-trip via EpcbDocument.load
        for g in generated:
            doc = EpcbDocument.load(g)
            assert len(doc.get_board_outline_mm()) >= 4
            assert len(doc.list_mounting_holes_mm()) >= 4

        # Verify against real JLCEDA Pro CLI if present on host (strictly 0 schema errors!)
        if LCEDA_EXE.exists():
            for g in generated:
                proc = subprocess.run(
                    [str(LCEDA_EXE), "format", "validate", "--file", str(g)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30,
                )
                assert proc.returncode == 0, f"lceda-pro format validate rc={proc.returncode} on {g.name}:\n{proc.stderr}"
                payload = json.loads(proc.stdout)
                val = payload["value"]
                assert val["ok"] is True and val["summary"]["error"] == 0, (
                    f"lceda-pro format validate reported errors on {g.name}: {val['problems']}"
                )


if __name__ == "__main__":
    test_wp23_alu_profiles_no_fabricated_lcsc_skus()
    test_wp23_unified_3_forms_and_cutout_shift_propagation()
    test_wp23_alu_rail_keepout_detection_and_6_boards()
    test_wp23_generated_epcb2_passes_real_lceda_format_validate()
    print("WP23 3-form shell compiler & lceda-pro format validate tests PASS (4/4)")
