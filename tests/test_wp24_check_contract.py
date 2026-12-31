"""WP24 unit tests: Frozen check() 3-light contract, zero-jargon audit, bare-board toggle & speed."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.check_engine import (
    CHECK_SCHEMA_VERSION,
    check,
    find_banned_jargon,
)
from shell2eprj.ecosystem_gate import validate_against_schema


def test_wp24_check_schema_and_zero_jargon_across_6_boards() -> None:
    schema = json.loads((ROOT / "schemas" / "shell2eprj-check.v1.schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json").read_text(encoding="utf-8"))

    for b in manifest["boards"]:
        snap = ROOT / "benchmarks" / "oss_boards_snapshots" / b["snapshot_file"]
        res = check(snap)
        assert res["schema_version"] == CHECK_SCHEMA_VERSION
        errs = validate_against_schema(res, schema)
        assert errs == [], f"{b['id']} schema errors: {errs}"
        assert [lt["id"] for lt in res["lights"]] == ["fit", "thermal", "order"]
        assert [lt["question"] for lt in res["lights"]] == ["装得进吗", "会发烫吗", "能下单吗"]
        jargon_hits = find_banned_jargon(res)
        assert jargon_hits == [], f"{b['id']} leaked jargon: {jargon_hits}"
        assert res["elapsed_ms"] < 1000.0, f"{b['id']} check took {res['elapsed_ms']} ms (>=1000ms)"


def test_wp24_real_eprj3_and_bare_board_vs_enclosed() -> None:
    eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
    with tempfile.TemporaryDirectory() as td:
        enclosed = check(eprj3, process="fdm", bare_board=False, out_dir=Path(td))
        bare = check(eprj3, process="fdm", bare_board=True)

        assert Path(enclosed["paths"]["stl"]).exists()
        assert Path(enclosed["paths"]["threemf"]).exists()
        assert find_banned_jargon(enclosed) == []
        assert find_banned_jargon(bare) == []
        t_enc = enclosed["lights"][1]["metrics"]["max_temp_c"]
        t_bare = bare["lights"][1]["metrics"]["max_temp_c"]
        assert bare["lights"][1]["metrics"]["mode"] == "裸板散热"
        assert enclosed["lights"][1]["metrics"]["mode"] == "装壳散热"
        assert t_bare <= t_enc + 5.0, f"Expected bare board ({t_bare}) <= enclosed plastic ({t_enc})"


def test_wp24_red_light_gates_fire_with_coordinates() -> None:
    eprj3 = ROOT / "tests" / "fixtures" / "industrial_controller_board" / "industrial_controller_board.eprj3"
    # Thin wall + short screw must turn order light red with concrete coordinates & hints
    res_bad = check(eprj3, process="fdm", wall_mm=0.8, screw_length_mm=5.0)
    order_light = res_bad["lights"][2]
    assert order_light["status"] == "red"
    assert res_bad["overall_status"] == "red"
    assert len(order_light["actions"]) >= 2
    for act in order_light["actions"]:
        assert len(act["coordinate_mm"]) == 2
        assert act["fix_hint"]
    assert find_banned_jargon(res_bad) == []

    # High power stress on real BLDC ESC board must turn thermal light red with coordinates
    manifest = json.loads((ROOT / "benchmarks" / "oss_boards_snapshots" / "MANIFEST.json").read_text(encoding="utf-8"))
    esc_entry = next(b for b in manifest["boards"] if "BLDC" in b["id"])
    esc_snap = ROOT / "benchmarks" / "oss_boards_snapshots" / esc_entry["snapshot_file"]
    res_hot = check(esc_snap, process="fdm", power_multiplier=2.0)
    th_light = res_hot["lights"][1]
    assert th_light["status"] == "red", f"Expected BLDC 2x power FDM thermal red, got {th_light}"
    assert len(th_light["actions"]) >= 1
    assert find_banned_jargon(res_hot) == []


if __name__ == "__main__":
    test_wp24_check_schema_and_zero_jargon_across_6_boards()
    test_wp24_real_eprj3_and_bare_board_vs_enclosed()
    test_wp24_red_light_gates_fire_with_coordinates()
    print("WP24 check contract tests PASS (3/3)")
