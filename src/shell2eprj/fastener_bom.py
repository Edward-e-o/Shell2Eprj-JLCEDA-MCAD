"""WP3: Automatic M2 / M2.5 / M3 Fastener & Brass Heat-Set Insert BOM generator."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

__all__ = [
    "compute_fastener_bom",
    "write_fastener_bom_csv",
]

_STANDARD_METRIC_LENGTHS_MM = (4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30)


def _round_up_metric_length(raw_mm: float) -> int:
    for L in _STANDARD_METRIC_LENGTHS_MM:
        if L >= raw_mm - 1e-6:
            return L
    return int(round(raw_mm))


def _pick_thread_spec(hole_dia_mm: float) -> dict[str, Any]:
    if hole_dia_mm <= 2.45:
        return {
            "thread": "M2",
            "insert_spec": "M2×3.5×3.2 滚花热熔铜螺母",
            "self_tap_spec": "M2 塑料自攻螺钉 (PA2.0)",
            "insert_od_mm": 3.2,
            "boss_od_mm": 5.4,
            "clearance_hole_mm": 2.3,
        }
    if hole_dia_mm <= 2.95:
        return {
            "thread": "M2.5",
            "insert_spec": "M2.5×4.0×3.5 滚花热熔铜螺母",
            "self_tap_spec": "M2.5 塑料自攻螺钉 (PA2.5)",
            "insert_od_mm": 3.5,
            "boss_od_mm": 6.0,
            "clearance_hole_mm": 2.8,
        }
    return {
        "thread": "M3",
        "insert_spec": "M3×4.5×4.2 滚花热熔铜螺母",
        "self_tap_spec": "M3 塑料自攻螺钉 (PA3.0)",
        "insert_od_mm": 4.2,
        "boss_od_mm": 7.0,
        "clearance_hole_mm": 3.3,
    }


def compute_fastener_bom(
    mounting_holes_mm: list[dict[str, Any]],
    *,
    pcb_thickness_mm: float = 1.6,
    bottom_clearance_mm: float = 3.0,
    wall_thickness_mm: float = 2.0,
    process: str = "fdm",
    engagement_mm: float = 3.5,
) -> dict[str, Any]:
    """Compute exact screw lengths, heat-set inserts, and standoff specs from PCB mounting holes."""
    proc = str(process or "fdm").lower().strip()
    holes = [h for h in (mounting_holes_mm or []) if 1.6 <= float(h.get("diameter_mm", 2.5)) <= 4.5]
    source_kind = "pcb_mounting_holes" if holes else "perimeter_fallback_4x"
    if not holes:
        holes = [{"diameter_mm": 2.6, "source": "perimeter_fallback"} for _ in range(4)]

    grouped: dict[str, list[dict[str, Any]]] = {}
    for h in holes:
        spec = _pick_thread_spec(float(h.get("diameter_mm", 2.6)))
        grouped.setdefault(spec["thread"], []).append({"hole": h, "spec": spec})

    # Screw length formula: pcb_thickness + standoff_boss_height + engagement (capped cleanly to ISO metric series)
    boss_h = max(2.0, float(bottom_clearance_mm))
    raw_pcb_screw = float(pcb_thickness_mm) + boss_h + float(engagement_mm) - 1.0
    pcb_screw_len = _round_up_metric_length(raw_pcb_screw)
    # Lid closure screws (through bottom wall + boss + top engagement)
    raw_shell_screw = float(wall_thickness_mm) + boss_h + float(pcb_thickness_mm) + float(engagement_mm)
    shell_screw_len = _round_up_metric_length(raw_shell_screw)

    rows: list[dict[str, Any]] = []
    for thread, entries in sorted(grouped.items()):
        qty = len(entries)
        spec = entries[0]["spec"]
        rows.append(
            {
                "item": f"{thread}×{pcb_screw_len} 内六角/盘头机丝螺钉 (固定PCB)",
                "thread": thread,
                "length_mm": pcb_screw_len,
                "qty": qty,
                "purpose": "固定 PCB 至底壳螺丝柱",
                "formula": f"板厚({pcb_thickness_mm:.1f}) + 柱高({boss_h:.1f}) + 啮合({engagement_mm:.1f}) → 标准长度 {pcb_screw_len}mm",
                "mating_hardware": f"{thread} CNC 机加工内螺纹攻丝" if proc == "cnc" else spec["insert_spec"],
                "process": proc.upper(),
            }
        )
        if proc != "cnc":
            rows.append(
                {
                    "item": spec["insert_spec"],
                    "thread": thread,
                    "length_mm": round(spec["insert_od_mm"], 1),
                    "qty": qty,
                    "purpose": f"{proc.upper()} 外壳螺丝柱预埋螺母 (也可用 {spec['self_tap_spec']} 替代)",
                    "formula": f"柱外径 {spec['boss_od_mm']:.1f}mm / 预留孔径 {spec['insert_od_mm'] - 0.1:.1f}mm",
                    "mating_hardware": f"{thread}×{pcb_screw_len} 机丝螺钉",
                    "process": proc.upper(),
                }
            )
    # Also note shell lid closure option if snap-fit is supplemented by corner fasteners
    rows.append(
        {
            "item": f"M2.5×{shell_screw_len} 上下壳合盖螺钉 (备选加强)",
            "thread": "M2.5",
            "length_mm": shell_screw_len,
            "qty": 4,
            "purpose": "卡扣之外的螺钉加强锁合（高振动工况建议）",
            "formula": f"底壁({wall_thickness_mm:.1f}) + 柱高({boss_h:.1f}) + 板厚({pcb_thickness_mm:.1f}) + 啮合({engagement_mm:.1f}) → {shell_screw_len}mm",
            "mating_hardware": "M2.5×4.0×3.5 热熔螺母或卡扣直接扣合",
            "process": proc.upper(),
        }
    )

    return {
        "source_kind": source_kind,
        "hole_count": len(holes),
        "process": proc,
        "items": rows,
    }


def write_fastener_bom_csv(bom: dict[str, Any], out_csv: Path) -> Path:
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = ["item", "thread", "length_mm", "qty", "purpose", "mating_hardware", "formula", "process"]
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in bom.get("items") or []:
            w.writerow({k: row.get(k, "") for k in fields})
    return out_csv
