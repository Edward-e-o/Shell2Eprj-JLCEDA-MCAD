"""三大赛事标准可运行案例：一键真机跑通（幂等，绝不改动 fixtures 原始模板）。

用法：
    uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 \
        python tests/run_all_cases.py

每个案例都把 fixtures 模板 clone 到本案例目录下的 work_project / work_branch_*，
因此可无限次重复运行；报告写入 tests/cases/。
"""

from __future__ import annotations

import json
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "tests" / "cases"
FIXTURES = ROOT / "tests" / "fixtures"

try:  # 优先使用 uvx 环境中安装的包
    import shell2eprj  # noqa: F401
except Exception:  # noqa: BLE001
    sys.path.insert(0, str(ROOT / "src"))

from shell2eprj.enclosure_gen import build_l_shaped_stepped_demo_shell
from shell2eprj.eprj3_io import EpcbDocument, clone_eprj3_project
from shell2eprj.workflow import (
    build_dual_enclosure,
    import_shell_to_eprj3,
    resolve_eco_conflict,
    write_report_pair,
)


class Checks:
    """逐字段记录硬断言，失败也继续跑完，便于一次性看全问题。"""

    def __init__(self, case: str) -> None:
        self.case = case
        self.items: list[dict] = []

    def check(self, field: str, ok: bool, actual, expected: str) -> bool:
        self.items.append(
            {"field": field, "ok": bool(ok), "actual": actual, "expected": expected}
        )
        flag = "OK  " if ok else "FAIL"
        print(f"  [{flag}] {field} = {actual!r}  (期望 {expected})", flush=True)
        return bool(ok)

    @property
    def passed(self) -> bool:
        return bool(self.items) and all(item["ok"] for item in self.items)


def _reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def run_case01() -> tuple[bool, list[dict], dict]:
    print("\n=== Case 01: 沉板 Type-C 防废板挖槽 + 双档外壳（含零误报对照）===", flush=True)
    case_dir = CASES_DIR / "case01_sunken_typec"
    out_dir = case_dir / "outputs"
    _reset_dir(out_dir)

    eprj3, _epcb2 = clone_eprj3_project(
        FIXTURES / "sunken_typec_board",
        case_dir / "work_project",
        new_name="case01_work",
    )
    res = build_dual_enclosure(
        eprj3,
        out_dir=out_dir,
        auto_notch_sunken=True,
        enable_snap_fit=True,
        enable_hex_vents=True,
    )

    c = Checks("case01_sunken_typec")
    before = res.get("substrate_collision_count_before")
    after = res.get("substrate_collision_count_after")
    native = res.get("native_enclosure") or {}
    export = native.get("client_export") or {}
    native_files = export.get("native_shell_step_files") or []
    fmt_ok = (native.get("format_validation") or {}).get("ok_authored")

    c.check("substrate_collision_count_before", isinstance(before, int) and before >= 1, before, ">= 1")
    c.check("substrate_collision_count_after", after == 0, after, "== 0")
    c.check("native_enclosure.format_validation.ok_authored", fmt_ok is True, fmt_ok, "is True")
    c.check(
        "len(native_enclosure.client_export.native_shell_step_files)",
        len(native_files) >= 1,
        len(native_files),
        ">= 1",
    )
    c.check("final_verified_zero", res.get("final_verified_zero") is True, res.get("final_verified_zero"), "is True")

    report_paths = write_report_pair(res, case_dir / "case01_report.json")
    print(f"  报告：{report_paths['json']} / {report_paths['markdown']}", flush=True)
    return c.passed, c.items, {
        "substrate_collision_count_before": before,
        "substrate_collision_count_after": after,
        "native_shell_step_files": len(native_files),
        "final_collision_volume_mm3": res.get("final_collision_volume_mm3"),
        "reports": report_paths,
    }


def run_case02() -> tuple[bool, list[dict], dict]:
    print("\n=== Case 02: 外部 L 形阶梯外壳反推约束 + 原生限高 DRC 拦截 ===", flush=True)
    case_dir = CASES_DIR / "case02_l_step_shell"
    shell_step = case_dir / "input_l_stepped_shell.step"
    eprj3, epcb2 = clone_eprj3_project(
        FIXTURES / "sensor_board_base",
        case_dir / "work_project",
        new_name="case02_work",
    )

    demo = build_l_shaped_stepped_demo_shell(shell_step)

    doc = EpcbDocument.load(epcb2)
    placed = doc.move_component_mm("SW1", 14.0, 11.0)
    doc.save(epcb2)

    res = import_shell_to_eprj3(
        shell_step,
        eprj3,
        wall_clearance_mm=0.3,
        run_client_drc=True,
    )
    res["demo_shell_generation"] = demo
    res["preplaced_sw1"] = {"ok": bool(placed), "x_mm": 14.0, "y_mm": 11.0}

    c = Checks("case02_l_step_shell")
    constraints = res.get("constraints") or {}
    regions = constraints.get("height_regions_mm") or []
    first_region = regions[0] if regions else {}
    first_height = first_region.get(
        "max_component_height_mm", first_region.get("max_height_mm")
    )
    hits = res.get("height_violation_hits") or []

    c.check("outline_point_count", res.get("outline_point_count") == 6, res.get("outline_point_count"), "== 6")
    c.check(
        "len(constraints.mounting_holes_mm)",
        len(constraints.get("mounting_holes_mm") or []) == 3,
        len(constraints.get("mounting_holes_mm") or []),
        "== 3",
    )
    c.check("height_region_count", (res.get("height_region_count") or 0) >= 1, res.get("height_region_count"), ">= 1")
    c.check(
        "constraints.height_regions_mm[0].max_component_height_mm",
        first_height is not None and 2.5 <= float(first_height) <= 3.5,
        first_height,
        "2.5 ~ 3.5",
    )
    c.check(
        "format_validation.ok_authored",
        (res.get("format_validation") or {}).get("ok_authored") is True,
        (res.get("format_validation") or {}).get("ok_authored"),
        "is True",
    )
    c.check("len(height_violation_hits)", len(hits) >= 1, len(hits), ">= 1")

    report_paths = write_report_pair(res, case_dir / "case02_report.json")
    print(f"  报告：{report_paths['json']} / {report_paths['markdown']}", flush=True)
    return c.passed, c.items, {
        "outline_point_count": res.get("outline_point_count"),
        "mounting_holes": len(constraints.get("mounting_holes_mm") or []),
        "height_region_count": res.get("height_region_count"),
        "first_region_max_height_mm": first_height,
        "height_violation_hits": len(hits),
        "reports": report_paths,
    }


def _prepare_branch_b(case_dir: Path, shell_step: Path) -> tuple[Path, bool]:
    """分支 B：clone 模板 → SW1 放进低矮左区 → 导入 L 形板框与限高规则。"""
    eprj3, epcb2 = clone_eprj3_project(
        FIXTURES / "sensor_board_base",
        case_dir / "work_branch_b",
        new_name="case03_branch_b",
    )
    doc = EpcbDocument.load(epcb2)
    placed = doc.move_component_mm("SW1", 14.0, 11.0)
    doc.save(epcb2)
    import_shell_to_eprj3(
        shell_step,
        eprj3,
        wall_clearance_mm=0.3,
        run_client_drc=False,  # 这里只写约束；DRC 在 resolve_eco_conflict 内复跑
    )
    return eprj3, bool(placed)


def run_case03(shell_step: Path) -> tuple[bool, list[dict], dict]:
    print("\n=== Case 03: 异常与改版冲突双向闭环（改壳开窗 / 挪件避让）===", flush=True)
    case_dir = CASES_DIR / "case03_eco_conflict"
    out_a = case_dir / "out_branch_a"
    out_b = case_dir / "out_branch_b"
    _reset_dir(out_a)
    _reset_dir(out_b)

    # ---------- 分支 A：改壳避让 ----------
    print("-- 分支 A: modify-shell 顶盖开窗 --", flush=True)
    eprj_a, _ = clone_eprj3_project(
        FIXTURES / "sensor_board_base",
        case_dir / "work_branch_a",
        new_name="case03_branch_a",
    )
    res_a = resolve_eco_conflict(
        eprj_a,
        out_a,
        target_max_top_mm=6.0,
        strategy="modify-shell",
    )

    ca = Checks("case03_branch_a")
    ca.check(
        "branch_a.before_shell_collision_count",
        (res_a.get("before_shell_collision_count") or 0) >= 1,
        res_a.get("before_shell_collision_count"),
        ">= 1",
    )
    ca.check(
        "branch_a.after_shell_collision_count",
        res_a.get("after_shell_collision_count") == 0,
        res_a.get("after_shell_collision_count"),
        "== 0",
    )
    ca.check("branch_a.passed", res_a.get("passed") is True, res_a.get("passed"), "is True")

    # ---------- 分支 B：挪件避让 ----------
    print("-- 分支 B: move-component 锁死其余器件 --", flush=True)
    eprj_b, placed_b = _prepare_branch_b(case_dir, shell_step)
    res_b = resolve_eco_conflict(
        eprj_b,
        out_b,
        target_max_top_mm=3.0,
        strategy="move-component",
        target_move_pos_mm={"SW1": (45.0, 11.0)},
        shell_step_path=shell_step,
    )
    res_b["preplaced_sw1"] = {"ok": placed_b, "x_mm": 14.0, "y_mm": 11.0}
    assertions_b = res_b.get("assertions") or {}

    cb = Checks("case03_branch_b")
    cb.check(
        "branch_b.before_shell_collision_count",
        (res_b.get("before_shell_collision_count") or 0) >= 1,
        res_b.get("before_shell_collision_count"),
        ">= 1",
    )
    cb.check(
        "branch_b.assertions.authorized_moves_applied",
        assertions_b.get("authorized_moves_applied") is True,
        assertions_b.get("authorized_moves_applied"),
        "is True",
    )
    cb.check(
        "branch_b.assertions.unauthorized_coords_identical",
        assertions_b.get("unauthorized_coords_identical") is True,
        assertions_b.get("unauthorized_coords_identical"),
        "is True",
    )
    cb.check(
        "branch_b.assertions.no_new_height_violation",
        assertions_b.get("no_new_height_violation") is True,
        assertions_b.get("no_new_height_violation"),
        "is True",
    )
    cb.check(
        "branch_b.assertions.no_interference_after_move",
        assertions_b.get("no_interference_after_move") is True,
        assertions_b.get("no_interference_after_move"),
        "is True",
    )

    combined = {
        "task": "case03_eco_conflict",
        "branch_a": res_a,
        "branch_b": res_b,
        "branch_a_passed": ca.passed,
        "branch_b_passed": cb.passed,
        "passed": ca.passed and cb.passed,
    }
    report_paths = write_report_pair(combined, case_dir / "case03_report.json")
    print(f"  报告：{report_paths['json']} / {report_paths['markdown']}", flush=True)
    items = ca.items + cb.items
    passed = ca.passed and cb.passed
    return passed, items, {
        "branch_a_before": res_a.get("before_shell_collision_count"),
        "branch_a_after": res_a.get("after_shell_collision_count"),
        "branch_b_before": res_b.get("before_shell_collision_count"),
        "branch_b_after_volume_mm3": res_b.get("after_collision_volume_mm3"),
        "reports": report_paths,
    }


def main() -> int:
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    shell_step = CASES_DIR / "case02_l_step_shell" / "input_l_stepped_shell.step"

    summary: dict = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "cases_dir": str(CASES_DIR),
        "cases": [],
        "all_passed": False,
    }

    runners = [
        ("case01_sunken_typec", run_case01),
        ("case02_l_step_shell", run_case02),
        ("case03_eco_conflict", lambda: run_case03(shell_step)),
    ]

    for name, runner in runners:
        entry: dict = {"case": name}
        try:
            passed, items, details = runner()
            entry.update({"passed": passed, "assertions": items, "details": details})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            entry.update(
                {
                    "passed": False,
                    "error": f"{type(exc).__name__}: {exc}",
                    "assertions": [],
                    "details": {},
                }
            )
        summary["cases"].append(entry)

    summary["all_passed"] = bool(summary["cases"]) and all(c["passed"] for c in summary["cases"])
    summary_path = CASES_DIR / "all_cases_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )

    print("\n================ 汇总 ================", flush=True)
    for entry in summary["cases"]:
        mark = "PASS" if entry["passed"] else "FAIL"
        print(f"[{mark}] {entry['case']}", flush=True)
        for item in entry.get("assertions", []):
            if not item["ok"]:
                print(
                    f"       失败字段: {item['field']} = {item['actual']!r} "
                    f"(期望 {item['expected']})",
                    flush=True,
                )
        if entry.get("error"):
            print(f"       异常: {entry['error']}", flush=True)
    print(f"总报告：{summary_path}", flush=True)

    if summary["all_passed"]:
        print("ALL_3_CASES_PASSED", flush=True)
        return 0

    print("CASES_FAILED", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
