"""v3.0 6-Board Open-Source Mechatronic-Thermal Pareto Baseline Benchmark.

Runs WP9 (1D Thermal Network + ±25% rise error bands) + WP10 (BASF U-slot snap + Roark lid stiffness
+ Stepped Roof) + WP11 (4-Scheme Feasible Pareto Frontier + Shrink/Power/Port Dynamic Constraints)
+ WP12 (Offline STL-Mesh + Thermal + Pareto 3D HTML) across all 6 real public GitHub open-source PCBs
(total 813 components), plus real build123d B-Rep generation & STL manifold verification when CAD is available.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.pareto_coopt import run_dynamic_constraint_scenarios

OUTREACH_ROOT = Path(r"C:\Users\LHS\.gemini\antigravity\scratch\shell2eprj_outreach_v101")

BOARDS: list[dict] = [
    {
        "id": "01_YHorizon-JM",
        "label": "YHorizon-JM 圆形机器人 (126 件)",
        "repo": "https://github.com/YHorizon-Robot/YHorizon-JM",
        "eprj3": OUTREACH_ROOT / "01_YHorizon-JM_442stars_CircularRobot" / "project" / "YHorizon-JM.eprj3",
        "pcb_layers": 4,
    },
    {
        "id": "02_rhodesepass",
        "label": "rhodesepass 开源硬件 (147 件)",
        "repo": "https://github.com/rhodesepass/hardware",
        "eprj3": OUTREACH_ROOT / "02_rhodesepass_252stars_PasswordManager" / "project" / "白银明日方舟电子通行证-你的开源舟学播放器与开发平台.eprj3",
        "pcb_layers": 4,
    },
    {
        "id": "03_YUAXI",
        "label": "YUAXI 四路 PWM 风扇控制 (64 件)",
        "repo": "https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4",
        "eprj3": OUTREACH_ROOT / "03_YUAXI_59stars_HomeAssistant_PWM_Fan" / "project" / "esp32_4路pwm调速模块.eprj3",
        "pcb_layers": 2,
    },
    {
        "id": "04_STM32_FC",
        "label": "STM32 飞控 36×36 (86 件)",
        "repo": "https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER",
        "eprj3": OUTREACH_ROOT / "04_STM32_Flight_Controller_4xM3" / "project" / "PrashantHalai-212__Flight_Controller_eprj3.eprj3",
        "pcb_layers": 4,
    },
    {
        "id": "05_BLDC_ESC",
        "label": "BLDC 无刷电调 (131 件)",
        "repo": "https://github.com/Prateek-elec/single-channel-bldc-esc",
        "eprj3": OUTREACH_ROOT / "05_BLDC_ESC_131parts_SLA" / "project" / "esc_v1.eprj3",
        "pcb_layers": 4,
    },
    {
        "id": "06_Aurora_6Layer",
        "label": "Aurora 6 层高密主板 (259 件)",
        "repo": "https://oshwhub.com/ (6-layer open-source)",
        "eprj3": OUTREACH_ROOT / "06_Aurora_6Layer_259parts_CNC" / "project" / "auroraos-all.eprj3",
        "pcb_layers": 6,
    },
]


def main() -> int:
    try:
        import build123d  # noqa: F401
        has_cad = True
    except ModuleNotFoundError:
        has_cad = False

    out_root = ROOT / "tests" / "cases" / "v30_6board_baseline"
    out_root.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    t_all = time.perf_counter()

    for b in BOARDS:
        ep = b["eprj3"]
        if not ep.is_file():
            print(f"[SKIP] missing {ep}")
            continue
        b_dir = out_root / b["id"]
        t0 = time.perf_counter()
        res = run_dynamic_constraint_scenarios(
            eprj3_path=ep,
            pcb_layers=b["pcb_layers"],
            ambient_c=25.0,
            build_geometry=has_cad,
            out_dir=b_dir,
        )
        dt = round(time.perf_counter() - t0, 2)
        base = res["scenarios"]["baseline"]
        shrink = res["scenarios"]["shrink_20pct"]
        pwr2x = res["scenarios"]["power_2x"]
        rearr = res["scenarios"]["port_rearrange"]

        by = {s["id"]: s for s in base["schemes"]}
        sh_by = {s["id"]: s for s in shrink["schemes"]}
        pw_by = {s["id"]: s for s in pwr2x["schemes"]}
        re_by = {s["id"]: s for s in rearr["schemes"]}

        row = {
            "id": b["id"],
            "label": b["label"],
            "repo": b["repo"],
            "pcb_layers": b["pcb_layers"],
            "component_count": base["component_count"],
            "board_size_mm": base["board_size_mm"],
            "elapsed_s": dt,
            "has_cad": has_cad,
            "total_power_w": by["S1_STEPPED_COMPACT"]["total_power_w"],
            "pareto_frontier_ids": base["pareto_frontier_ids"],
            "infeasible_ids": base.get("infeasible_ids", []),
            "receipt_bytes": base["receipt_bytes"],
            "s1_vol_cm3": by["S1_STEPPED_COMPACT"]["outer_volume_cm3"],
            "s1_tj_c": by["S1_STEPPED_COMPACT"]["max_tj_c"],
            "s1_err_c": by["S1_STEPPED_COMPACT"]["max_tj_error_band_c"],
            "s1_feasible": by["S1_STEPPED_COMPACT"]["feasible"],
            "s2_vol_cm3": by["S2_CHIMNEY_VENTED"]["outer_volume_cm3"],
            "s2_tj_c": by["S2_CHIMNEY_VENTED"]["max_tj_c"],
            "s2_err_c": by["S2_CHIMNEY_VENTED"]["max_tj_error_band_c"],
            "s2_feasible": by["S2_CHIMNEY_VENTED"]["feasible"],
            "s2_p5k_cny": by["S2_CHIMNEY_VENTED"]["price_5000_cny"],
            "s3_vol_cm3": by["S3_AL6061_TIM_COLD"]["outer_volume_cm3"],
            "s3_tj_c": by["S3_AL6061_TIM_COLD"]["max_tj_c"],
            "s3_err_c": by["S3_AL6061_TIM_COLD"]["max_tj_error_band_c"],
            "s3_sf": by["S3_AL6061_TIM_COLD"]["structural_safety_factor"],
            "s3_p5k_cny": by["S3_AL6061_TIM_COLD"]["price_5000_cny"],
            "s3_feasible": by["S3_AL6061_TIM_COLD"]["feasible"],
            "s4_sliders_base": by["S4_MOLD_READY_DFM"]["slider_count"],
            "s4_sliders_rearr": re_by["S4_MOLD_READY_DFM"]["slider_count"],
            "s1_sliders_rearr": re_by["S1_STEPPED_COMPACT"]["slider_count"],
            "shrink_s2_vol_cm3": sh_by["S2_CHIMNEY_VENTED"]["outer_volume_cm3"],
            "pwr2x_s3_tj_c": pw_by["S3_AL6061_TIM_COLD"]["max_tj_c"],
            "pwr2x_s3_err_c": pw_by["S3_AL6061_TIM_COLD"]["max_tj_error_band_c"],
            "all_geoms_built": all(s["geometry_built"] for s in base["schemes"]) if has_cad else False,
            "html_3d": str(Path(base["paths"]["html_3d"]).relative_to(ROOT).as_posix()) if base["paths"].get("html_3d") else None,
        }
        rows.append(row)
        print(
            f"[OK] {b['id']} ({row['component_count']} parts, {row['total_power_w']:.2f}W) "
            f"dt={dt}s front={row['pareto_frontier_ids']} infeas={row['infeasible_ids']} "
            f"S1={row['s1_tj_c']}±{row['s1_err_c']}C S3={row['s3_tj_c']}±{row['s3_err_c']}C "
            f"rec={row['receipt_bytes']}B geoms={row['all_geoms_built']}"
        )

    total_parts = sum(r["component_count"] for r in rows)
    total_s = round(time.perf_counter() - t_all, 2)
    all_ok = len(rows) == 6 and all(
        len(r["pareto_frontier_ids"]) >= 1
        and r["receipt_bytes"] <= 2048
        and r["s3_tj_c"] < r["s1_tj_c"]
        and (not has_cad or r["all_geoms_built"])
        for r in rows
    )

    summary = {
        "schema": "shell2eprj.v30_6boards_baseline.v1",
        "boards_tested": len(rows),
        "total_components": total_parts,
        "has_cad_brep": has_cad,
        "elapsed_s": total_s,
        "all_passed": all_ok,
        "boards": rows,
    }
    (out_root / "v30_6boards_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    md_lines = [
        "# Shell2Eprj v3.0：6 块公开开源真板全量机电热 Pareto 基线报告",
        "",
        f"- **实测规模**：**{len(rows)} 块公开开源 PCB，累计 {total_parts} 颗器件**（全量 `build123d` 真 B-Rep：`{'已实测生成 STEP/STL/3MF' if has_cad else '纯解析模式'}`，总耗时 `{total_s} s`）",
        "- **诚实口径声明**：热指标采用 WP9 一维热阻网络估算，误差带按温升 `±25%`（最低 `±2.0°C`）计算，未经实板热电偶标定，不构成三维 CFD 联合仿真；5000 件单价中塑料方案为转注塑摊销，CNC Al6061 保持金属批价，所有参数出处与 `ASSUMED` 外置项见 `docs/SOURCES.md` 与 `config/*_override.json`。",
        "- **硬约束门禁**：凡壳壁最高温 `≥` 材料 HDT 者自动判为不可行解移出 Pareto 前沿。",
        "",
        "## 一、6 块公开开源板基线 Pareto 实测总表（25°C 环境）",
        "",
        "| 开源板（器件数 / 层数） | 估算功耗 | S1 SLA 结温 (±25%温升) | S2 PA12 烟囱结温 / 5k转注塑 | S3 CNC铝+TIM 结温 / SF / 5k金属 | 可行 Pareto 前沿 | 超 HDT 不可行解 | 回执字节 | 3D 报告 |",
        "|---|---:|---:|---:|---:|---|---|---:|---|",
    ]
    for r in rows:
        front_s = ", ".join(x.split("_")[0] for x in r["pareto_frontier_ids"])
        infeas_s = ", ".join(x.split("_")[0] for x in r["infeasible_ids"]) if r["infeasible_ids"] else "无"
        hlink = f"[3D HTML](../{r['html_3d']})" if r["html_3d"] else "—"
        md_lines.append(
            f"| **{r['label']}** ({r['pcb_layers']}L) | {r['total_power_w']:.2f} W "
            f"| {r['s1_tj_c']:.1f}±{r['s1_err_c']:.1f}°C{' (超HDT)' if not r['s1_feasible'] else ''} "
            f"| {r['s2_tj_c']:.1f}±{r['s2_err_c']:.1f}°C / ¥{r['s2_p5k_cny']:.2f} "
            f"| {r['s3_tj_c']:.1f}±{r['s3_err_c']:.1f}°C / SF={r['s3_sf']:.1f} / ¥{r['s3_p5k_cny']:.1f} "
            f"| **{front_s}** | {infeas_s} | {r['receipt_bytes']} B | {hlink} |"
        )

    md_lines.extend(
        [
            "",
            "## 二、6 块板动态约束切换实测摘要（缩体 -20% / 功耗 ×2 / 接口重排）",
            "",
            "| 开源板 | S2 体积基线 → 缩体-20% (cm³) | S3 结温基线 → 功耗×2 (°C) | 接口重排 S1 滑块数 → S4 分型对齐滑块数 |",
            "|---|---:|---:|---:|",
        ]
    )
    for r in rows:
        md_lines.append(
            f"| **{r['id']}** | {r['s2_vol_cm3']:.2f} → {r['shrink_s2_vol_cm3']:.2f} "
            f"| {r['s3_tj_c']:.1f}±{r['s3_err_c']:.1f} → {r['pwr2x_s3_tj_c']:.1f}±{r['pwr2x_s3_err_c']:.1f} "
            f"| {r['s1_sliders_rearr']} → {r['s4_sliders_rearr']} |"
        )

    md_path = ROOT / "docs" / "V30_6BOARDS_PARETO_BASELINE.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"V30_6BOARDS_SUMMARY: {len(rows)}/6 boards, {total_parts} parts, all_passed={all_ok}, md={md_path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
