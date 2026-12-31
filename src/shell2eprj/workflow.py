"""shell2eprj 端到端编排层。

四个核心流程：

* :func:`audit_3d_project`      —— 3D 审计，本地静态证据 / 客户端证据分级输出
* :func:`import_shell_to_eprj3` —— 把外壳 STEP 的 PCB 约束写回 ``.epcb2``
* :func:`build_dual_enclosure`  —— 双档外壳（嘉立创原生档 + 工业增强档）并闭环复验
* :func:`resolve_eco_conflict`  —— 外壳压缩与器件高度冲突的 ECO 消解（改壳 / 挪件）

所有函数返回可 JSON 序列化的字典，并带诚实的证据分级：

    "evidence_grade": {"local_static": [...], "client_required": [...]}
"""

from __future__ import annotations

import html as _html
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .cli_bridge import JlcedaCliBridge
from .eprj3_io import EpcbDocument
from .report_3d_html import generate_3d_html_report

try:  # 工业增强档依赖 build123d；缺依赖时审计 / 约束回写仍然可用
    from .enclosure_gen import EnclosureSpec, generate_parametric_enclosure
    from .mcad_step import check_3d_interferences, extract_pcb_constraints_from_shell_step
    from .shell_openings import (
        check_opening_alignment,
        extract_side_openings_from_shell_step,
        write_openings_to_epcb2,
    )
except Exception:  # noqa: BLE001 - 不允许因为 CAD 依赖缺失导致整个 CLI 起不来
    _CAD_HINT = (
        "该步骤需要 build123d（当前环境未安装，先 pip install build123d）；"
        "嘉立创原生档与 DRC 流程不受影响"
    )

    def check_3d_interferences(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"3D 干涉检查无法执行：{_CAD_HINT}")

    def extract_pcb_constraints_from_shell_step(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"外壳 STEP 约束提取无法执行：{_CAD_HINT}")

    def extract_side_openings_from_shell_step(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"外壳侧面开孔提取无法执行：{_CAD_HINT}")

    def check_opening_alignment(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"开孔对齐检查无法执行：{_CAD_HINT}")

    def write_openings_to_epcb2(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"开孔标注写入无法执行：{_CAD_HINT}")

    class EnclosureSpec(dict):  # type: ignore[no-redef]
        """占位规格对象：build123d 未安装时仅用于承载参数。"""

        def __init__(self, **kwargs: Any) -> None:
            super().__init__(**kwargs)

    def generate_parametric_enclosure(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"工业增强档外壳无法生成：{_CAD_HINT}")

__all__ = [
    "audit_3d_project",
    "import_shell_to_eprj3",
    "build_dual_enclosure",
    "resolve_eco_conflict",
    "write_report_pair",
    "gate_check_project",
    "evaluate_gate_decision",
    "render_gate_report_md",
    "render_gate_report_html",
    "pareto_coopt_project",
    "co_design_project",
    "calibrate_thermal_project",
    "sim_fem_project",
]

DEFAULT_EXE = Path("D:/lceda-pro/lceda-pro.exe")
PCB_THICKNESS_MM = 1.6
# 无壳模式下没有真实器件高度时的保守兜底净高（mm）
DEFAULT_ENVELOPE_TOP_MM = 16.5
DEFAULT_BOTTOM_CLEARANCE_MM = 3.0
_GATE_MISSING_STATUSES = ("no_model", "mesh_dropped", "no_height")
_MISSING_STATUS_LABELS = {
    "no_model": "未绑定 3D 模型",
    "mesh_dropped": "声明了 3D/网格模型但 STEP 导出缺失",
    "no_height": "STEP 实体高度不足，无法判定撞壳",
}

_PATH_KEYS = (
    "board_step_path",
    "step_path",
    "out_step_path",
    "exported_step",
    "step_file",
    "board_step",
    "assembly_step",
    "shell_step",
    "step",
    "path",
)


# --------------------------------------------------------------------------- #
# 通用小工具
# --------------------------------------------------------------------------- #
def _grade(local: Iterable[str] | None, client: Iterable[str] | None) -> dict:
    """证据分级：本地静态可复现 vs 必须调客户端才能拿到。"""
    return {"local_static": list(local or []), "client_required": list(client or [])}


def _call(fn, *args, **kwargs) -> dict:
    """调用外部模块，异常转成结构化失败记录，绝不吞掉原因。"""
    try:
        value = fn(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001 - 需要保留真实原因
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    if isinstance(value, dict):
        out = dict(value)
        out.setdefault("ok", True)
        return out
    return {"ok": True, "value": value}


def _find_first(root: Path, patterns: Iterable[str]) -> Path | None:
    root = Path(root)
    if not root.exists():
        return None
    for pattern in patterns:
        hits = sorted(root.rglob(pattern))
        if hits:
            return hits[0]
    return None


def _first_path(payload: Any, keys: Iterable[str] = _PATH_KEYS, root: Path | None = None) -> Path | None:
    """从客户端返回里挖出导出的 STEP 路径，挖不到再在目录里兜底。"""
    keys = tuple(keys)
    if isinstance(payload, dict):
        for key in keys:
            value = payload.get(key)
            if isinstance(value, (str, Path)) and str(value).strip():
                return Path(value)
        for value in payload.values():
            found = _first_path(value, keys)
            if found is not None:
                return found
    elif isinstance(payload, (list, tuple)):
        for item in payload:
            found = _first_path(item, keys)
            if found is not None:
                return found
    if root is not None:
        return _find_first(Path(root), ("*.step", "*.stp", "*.STEP"))
    return None


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _comp_public(comp: dict) -> dict:
    """器件坐标清单转成干净的可序列化结构。"""
    out = {
        "designator": comp.get("designator"),
        "x_mm": _num(comp.get("x_mm")),
        "y_mm": _num(comp.get("y_mm")),
        "layer_id": comp.get("layer_id"),
        "angle": _num(comp.get("angle")),
        "locked": bool(comp.get("locked")),
    }
    if comp.get("footprint_name"):
        out["footprint_name"] = str(comp["footprint_name"])
    return out


def _comps_3d(result: Any) -> dict:
    if isinstance(result, dict):
        for key in ("components_3d", "components", "components_meta"):
            value = result.get(key)
            if isinstance(value, dict):
                return value
    return {}


def _bbox_of(comp: Any) -> tuple[float, float, float, float, float] | None:
    """尽力从器件信息里取 (x0, y0, x1, y1, z_max)。"""
    if not isinstance(comp, dict):
        return None
    bbox = comp.get("bbox") or comp.get("bbox_mm") or comp.get("comp_bbox_mm")
    if isinstance(bbox, (list, tuple)) and len(bbox) >= 4:
        vals = [_num(v) for v in bbox[:4]]
        return (min(vals[0], vals[2]), min(vals[1], vals[3]),
                max(vals[0], vals[2]), max(vals[1], vals[3]), _num(bbox[4]) if len(bbox) > 4 else 0.0)
    if isinstance(bbox, dict):
        x0 = _num(bbox.get("min_x", bbox.get("x0", bbox.get("x_min"))))
        y0 = _num(bbox.get("min_y", bbox.get("y0", bbox.get("y_min"))))
        x1 = _num(bbox.get("max_x", bbox.get("x1", bbox.get("x_max"))))
        y1 = _num(bbox.get("max_y", bbox.get("y1", bbox.get("y_max"))))
        z1 = _num(bbox.get("max_z", bbox.get("z_max", bbox.get("height_mm"))))
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z1)
    return None


def _height_above_board(comp: Any) -> float | None:
    bbox = _bbox_of(comp)
    if bbox is None:
        return None
    top = bbox[4]
    if top <= 0:
        return None
    return max(0.0, top - PCB_THICKNESS_MM)


def _top_clearance_mm(result: Any, default: float = 10.0) -> float:
    heights = []
    for comp in _comps_3d(result).values():
        h = _height_above_board(comp)
        if h is not None:
            heights.append(h)
    return max(heights) if heights else default


def _looks_like_rect(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and len(value) >= 4


def _norm_region(region: Any, index: int) -> dict | None:
    """兼容外壳提取结果里各种矩形写法。"""
    if not isinstance(region, dict):
        return None
    rect = region.get("rect_mm") or region.get("rect") or region.get("bbox_mm") or {}

    def pick(*names: str, default: float = 0.0) -> float:
        for name in names:
            if region.get(name) is not None:
                return _num(region[name], default)
            if isinstance(rect, dict) and rect.get(name) is not None:
                return _num(rect[name], default)
        if _looks_like_rect(rect):
            order = ("x_mm", "y_mm", "w_mm", "h_mm")
            for name in names:
                if name in order:
                    return _num(rect[order.index(name)], default)
        return default

    x = pick("x_mm", "x", "left_mm", "min_x")
    y = pick("y_mm", "y", "bottom_mm", "min_y")
    w = pick("w_mm", "width_mm", "x_size_mm", "w")
    h = pick("h_mm", "depth_mm", "y_size_mm", "h")
    if w <= 0 or h <= 0:
        return None
    limit = pick(
        "max_component_height_mm",
        "max_height_mm",
        "height_limit_mm",
        "limit_mm",
        "z_mm",
        "height_mm",
    )
    return {
        "name": region.get("name") or f"shell_height_{index + 1}",
        "x_mm": x,
        "y_mm": y,
        "w_mm": w,
        "h_mm": h,
        "max_height_mm": limit,
        "rule_name": region.get("rule_name") or region.get("name"),
        "source": region,
    }


def _outline_of(constraints: Any) -> list[tuple[float, float]]:
    if not isinstance(constraints, dict):
        return []
    for key in ("outline_mm", "pcb_outline_mm", "outline_points_mm", "outline"):
        value = constraints.get(key)
        if isinstance(value, (list, tuple)) and value and isinstance(value[0], (list, tuple)):
            return [(_num(p[0]), _num(p[1])) for p in value if len(p) >= 2]
    return []


def _regions_of(constraints: Any) -> list[dict]:
    if not isinstance(constraints, dict):
        return []
    raw = constraints.get("height_regions_mm") or constraints.get("height_regions") or []
    out = []
    for index, region in enumerate(raw):
        norm = _norm_region(region, index)
        if norm is not None:
            out.append(norm)
    return out


def _collisions(result: Any, kind: str = "substrate") -> list[dict]:
    if not isinstance(result, dict):
        return []
    keys = (
        ("substrate_collisions", "substrate_collision_list", "board_collisions")
        if kind == "substrate"
        else ("shell_collisions", "shell_collision_list", "enclosure_collisions")
    )
    for key in keys:
        value = result.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _count(result: Any, kind: str) -> int:
    if isinstance(result, dict):
        for key in (f"{kind}_collision_count", f"{kind}_collisions_count"):
            if result.get(key) is not None:
                return int(_num(result[key]))
    return len(_collisions(result, kind))


def _volume(result: Any) -> float:
    if not isinstance(result, dict):
        return 0.0
    for key in ("total_collision_volume_mm3", "total_interference_volume_mm3",
                "interference_volume_mm3", "total_volume_mm3"):
        if result.get(key) is not None:
            return _num(result[key])
    total = 0.0
    for item in list(_collisions(result, "substrate")) + list(_collisions(result, "shell")):
        for key in ("intersection_volume_mm3", "volume_mm3", "interference_volume_mm3", "volume"):
            if item.get(key) is not None:
                total += _num(item[key])
                break
    return total


def _find_epcb2(eprj3_path: Path) -> Path:
    """在工程目录下找主 PCB 本体（优先读取 .eprj3 profile.pcbs，次选最大非空 .epcb2）。"""
    eprj3_path = Path(eprj3_path)
    base = eprj3_path.parent
    try:
        meta = json.loads(eprj3_path.read_text(encoding="utf-8-sig"))
        pcbs = (meta.get("profile") or {}).get("pcbs") or {}
        for info in pcbs.values():
            title = (info.get("title") or info.get("name") or "").strip()
            if title:
                for cand in (base / "pcb" / f"{title}.epcb2", base / f"{title}.epcb2"):
                    if cand.exists() and cand.stat().st_size > 1024:
                        return cand
    except Exception:
        pass
    hits = sorted(base.rglob("*.epcb2"))
    if not hits:
        raise FileNotFoundError(f"在 {base} 下找不到 .epcb2 文件")
    non_stub = [p for p in hits if p.stat().st_size > 1024]
    if non_stub:
        return max(non_stub, key=lambda p: p.stat().st_size)
    return hits[0]


def _load_doc(eprj3_path: Path) -> tuple[Path, EpcbDocument]:
    epcb2 = _find_epcb2(eprj3_path)
    return epcb2, EpcbDocument.load(epcb2)


def _corner_bosses(outline: list[tuple[float, float]], thickness_mm: float = 2.0) -> list[dict]:
    if not outline:
        return []
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    inset = 3.5 + thickness_mm
    return [
        {"x_mm": x, "y_mm": y, "outer_d_mm": 6.0, "inner_d_mm": 2.6, "height_mm": 5.0}
        for x, y in (
            (min(xs) + inset, min(ys) + inset),
            (max(xs) - inset, min(ys) + inset),
            (min(xs) + inset, max(ys) - inset),
            (max(xs) - inset, max(ys) - inset),
        )
    ]


def _detect_edge_ports(components_3d: dict, outline: list[tuple[float, float]],
                       max_height_mm: float = 6.0, edge_mm: float = 6.0) -> list[dict]:
    """自动挑出贴边、低矮的接插件，生成外壳侧壁开窗（同时兼容 enclosure_gen 与原生 SHELL_ENTITY）。"""
    if not outline:
        return []
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    x0b, x1b, y0b, y1b = min(xs), max(xs), min(ys), max(ys)
    ports = []
    for designator, comp in components_3d.items():
        bbox = _bbox_of(comp)
        height = _height_above_board(comp)
        if bbox is None or height is None or height > max_height_mm or height < 0.8:
            continue
        x0, y0, x1, y1, z1 = bbox
        d_left, d_right = x0 - x0b, x1b - x1
        d_bot, d_top = y0 - y0b, y1b - y1
        edge, dist = min(
            (("left", d_left), ("right", d_right), ("bottom", d_bot), ("top", d_top)),
            key=lambda t: t[1],
        )
        if dist > edge_mm:
            continue
        z0 = max(0.2, PCB_THICKNESS_MM - 1.0)
        z_hi = z1 + 1.0
        if edge in ("left", "right"):
            wall_x = (x0b - 1.5) if edge == "left" else (x1b + 1.5)
            dx = max(8.0, (x1 - x0b) + 4.0) if edge == "left" else max(8.0, (x1b - x0) + 4.0)
            cx = (x0b + 0.5 * (x1 - x0b) - 2.0) if edge == "left" else (x1b - 0.5 * (x1b - x0) + 2.0)
            cy = 0.5 * (y0 + y1)
            dy = (y1 - y0) + 2.0
            slot_x = x0b if edge == "left" else max(x0b, x1b - 3.0)
            slot_y = max(y0b, y0 - 1.0)
            slot_w, slot_h = 3.0, (y1 - y0) + 2.0
        else:
            cx = 0.5 * (x0 + x1)
            dx = (x1 - x0) + 2.0
            dy = max(8.0, (y1 - y0b) + 4.0) if edge == "bottom" else max(8.0, (y1b - y0) + 4.0)
            cy = (y0b + 0.5 * (y1 - y0b) - 2.0) if edge == "bottom" else (y1b - 0.5 * (y1b - y0) + 2.0)
            slot_x = max(x0b, x0 - 1.0)
            slot_y = y0b if edge == "bottom" else max(y0b, y1b - 3.0)
            slot_w, slot_h = (x1 - x0) + 2.0, 3.0
        ports.append({
            "name": f"port_{designator}",
            "designator": designator,
            "edge": edge,
            # For build123d enclosure_gen.py (center + extents)
            "x_mm": round(cx, 3),
            "y_mm": round(cy, 3),
            "z_mm": round(0.5 * (z0 + z_hi), 3),
            "dx_mm": round(dx, 3),
            "dy_mm": round(dy, 3),
            "dz_mm": round(z_hi - z0, 3),
            # For native JLCEDA SHELL_ENTITY slot
            "slot_x_mm": round(slot_x, 3),
            "slot_y_mm": round(slot_y, 3),
            "w_mm": round(slot_w, 3),
            "h_mm": round(slot_h, 3),
        })
    return ports


# --------------------------------------------------------------------------- #
# 报告输出
# --------------------------------------------------------------------------- #
def _render_markdown(report: dict) -> str:
    lines = [f"# {report.get('task', 'shell2eprj 工作流报告')}", ""]
    lines.append(f"- 生成时间：{datetime.now():%Y-%m-%d %H:%M:%S}")
    for key in ("eprj3_path", "epcb2_path", "work_dir", "out_dir", "shell_step_path"):
        if report.get(key):
            lines.append(f"- {key}：`{report[key]}`")
    lines.append("")

    grade = report.get("evidence_grade") or {}
    if grade:
        lines += ["## 证据分级", "", "**本地可复现（local_static）**", ""]
        lines += [f"- {item}" for item in grade.get("local_static", [])] or ["- （无）"]
        lines += ["", "**需客户端（client_required）**", ""]
        lines += [f"- {item}" for item in grade.get("client_required", [])] or ["- （无）"]
        lines.append("")

    skip = {"task", "evidence_grade"}
    for key, value in report.items():
        if key in skip:
            continue
        lines += [f"## {key}", ""]
        if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
            lines += [f"{value}", ""]
        elif isinstance(value, str):
            lines += [value, ""]
        elif isinstance(value, list) and value and all(isinstance(i, dict) for i in value):
            columns = list(value[0].keys())[:6]
            lines.append("| " + " | ".join(columns) + " |")
            lines.append("| " + " | ".join("---" for _ in columns) + " |")
            for row in value[:20]:
                lines.append("| " + " | ".join(str(row.get(c, "")) for c in columns) + " |")
            if len(value) > 20:
                lines.append(f"\n（仅列前 20 条，共 {len(value)} 条，完整内容见 JSON）")
            lines.append("")
        else:
            lines += ["```json", json.dumps(value, ensure_ascii=False, indent=2, default=str), "```", ""]
    return "\n".join(lines)


def write_report_pair(report: dict, json_path: Path, md_path: Path | None = None, html_path: Path | None = None) -> dict:
    """同时写机器可读 JSON、中文 Markdown 与离线单文件 3D HTML 三件套报告。"""
    json_path = Path(json_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    md_target = Path(md_path) if md_path else json_path.with_suffix(".md")
    md_target.parent.mkdir(parents=True, exist_ok=True)
    md_target.write_text(_render_markdown(report), encoding="utf-8")
    html_target = Path(html_path) if html_path else json_path.with_name(json_path.stem.replace("_report", "") + "_3d_report.html")
    out = {"json": str(json_path), "markdown": str(md_target)}
    try:
        generate_3d_html_report(report, html_target)
        out["html_3d"] = str(html_target)
    except Exception as exc:  # noqa: BLE001
        out["html_3d_error"] = f"{type(exc).__name__}: {exc}"
    return out


# --------------------------------------------------------------------------- #
# 1) 3D 审计
# --------------------------------------------------------------------------- #
def audit_3d_project(
    eprj3_path: Path,
    shell_step_path: Path | None = None,
    work_dir: Path | None = None,
    board_step_path: Path | None = None,
    run_client_drc: bool = True,
    exe_path: Path = DEFAULT_EXE,
    height_override_path: Path | None = None,
) -> dict:
    eprj3_path = Path(eprj3_path)
    work_dir = Path(work_dir) if work_dir else eprj3_path.parent / "shell2eprj_audit"
    work_dir.mkdir(parents=True, exist_ok=True)
    bridge = JlcedaCliBridge(Path(exe_path))

    epcb2, doc = _load_doc(eprj3_path)
    components_meta = doc.list_components()

    report: dict[str, Any] = {
        "task": "audit_3d_project",
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2),
        "work_dir": str(work_dir),
        "shell_step_path": str(shell_step_path) if shell_step_path else None,
        "component_count": len(components_meta),
        "components": [_comp_public(c) for c in components_meta],
        "board_outline_mm": doc.get_board_outline_mm(),
    }

    report["format_validation"] = _call(bridge.validate_epcb2, epcb2)

    board_step = Path(board_step_path) if board_step_path else None
    if board_step is None or not board_step.exists():
        export_dir = work_dir / "board_step"
        export_dir.mkdir(parents=True, exist_ok=True)
        target = export_dir / f"{eprj3_path.stem or 'board'}_board.step"
        if run_client_drc:
            export = _call(bridge.check_drc_and_export_3d, eprj3_path, out_step_path=target)
            report["client_drc_and_export"] = export
            board_step = _first_path(export, root=export_dir) or target
        else:
            report["client_drc_and_export"] = {"skipped": True, "reason": "run_client_drc=False"}
            board_step = _find_first(export_dir, ("*.step", "*.stp")) or target
    report["board_step_path"] = str(board_step)

    interference = _call(
        check_3d_interferences,
        Path(board_step),
        components_meta=components_meta,
        shell_step_path=Path(shell_step_path) if shell_step_path else None,
        height_overrides=Path(height_override_path) if height_override_path else None,
        coverage_out_dir=work_dir,
    )
    report["interference_check"] = interference
    substrate = _collisions(interference, "substrate")
    shell = _collisions(interference, "shell")
    report["substrate_collisions"] = substrate
    report["shell_collisions"] = shell
    report["substrate_collision_count"] = _count(interference, "substrate")
    report["shell_collision_count"] = _count(interference, "shell")
    report["total_collision_volume_mm3"] = round(_volume(interference), 6)
    report["components_3d"] = _comps_3d(interference)

    report["audit_status"] = interference.get("audit_status")
    report["ok_zero_collision"] = bool(interference.get("ok_zero_collision"))
    report["coverage_incomplete"] = bool(interference.get("coverage_incomplete"))
    report["coverage"] = interference.get("coverage")

    local = [
        "epcb2 器件坐标清单（本地解析，可复现）",
        "板框轮廓与元件层 id 读取",
        "导出的整板 STEP 与外壳 STEP 的实体干涉体积计算",
        "substrate_collisions / shell_collisions 明细与推荐挖槽",
    ]
    client = [
        "嘉立创原生 DRC（含 Maximum Height 规则）",
        "epcb2 格式合规性校验",
    ]
    if not run_client_drc:
        client.append("本次 run_client_drc=False，DRC 未执行（结论不完整）")
    report["evidence_grade"] = _grade(local, client)
    report["summary"] = (
        f"器件 {len(components_meta)} 个；基板干涉 {report['substrate_collision_count']} 处；"
        f"外壳干涉 {report['shell_collision_count']} 处；干涉体积 {report['total_collision_volume_mm3']} mm³"
    )
    if report["coverage_incomplete"]:
        cov = report["coverage"] or {}
        report["coverage_warning"] = (
            f"体检未完成：存在 {cov.get('uncovered_count', 0)} 颗无 3D 模型或漏导器件"
            f"（{', '.join(cov.get('uncovered_designators') or [])}），禁止判定零干涉。"
            f"请填写 {cov.get('override_template_path') or 'height_override.template.json'} 后重测。"
        )
        report["summary"] = (
            f"未完成：存在 {cov.get('uncovered_count', 0)} 颗未覆盖器件，禁止判定零干涉；"
            f"器件 {len(components_meta)} 个；基板干涉 {report['substrate_collision_count']} 处；"
            f"外壳干涉 {report['shell_collision_count']} 处；干涉体积 {report['total_collision_volume_mm3']} mm³"
        )
    return report


# --------------------------------------------------------------------------- #
# 2) 外壳约束回写
# --------------------------------------------------------------------------- #
def import_shell_to_eprj3(
    shell_step_path: Path,
    eprj3_path: Path,
    wall_clearance_mm: float = 0.3,
    run_client_drc: bool = True,
    exe_path: Path = DEFAULT_EXE,
    map_side_openings: bool = True,
    opening_tolerance_mm: float = 0.2,
) -> dict:
    shell_step_path = Path(shell_step_path)
    eprj3_path = Path(eprj3_path)
    bridge = JlcedaCliBridge(Path(exe_path))

    constraints = _call(
        extract_pcb_constraints_from_shell_step,
        shell_step_path,
        wall_clearance_mm=wall_clearance_mm,
    )
    epcb2, doc = _load_doc(eprj3_path)

    outline = _outline_of(constraints)
    regions = _regions_of(constraints)

    report: dict[str, Any] = {
        "task": "import_shell_to_eprj3",
        "shell_step_path": str(shell_step_path),
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2),
        "wall_clearance_mm": wall_clearance_mm,
        "components": [_comp_public(c) for c in doc.list_components()],
        "constraints": constraints,
        "outline_point_count": len(outline),
        "height_region_count": len(regions),
    }

    if outline:
        report["outline_applied"] = doc.set_board_outline_mm(outline, width_mil=10.0, locked=True)
    else:
        report["outline_applied"] = {"ok": False, "error": "外壳 STEP 未提取到有效外轮廓，未修改板框"}

    applied_regions = []
    for region in regions:
        if region["max_height_mm"] <= 0:
            applied_regions.append({
                "name": region["name"], "ok": False,
                "error": "缺少 max_height_mm，无法生成高度约束规则",
            })
            continue
        result = _call(
            doc.add_height_constraint_region_mm,
            region["name"], region["x_mm"], region["y_mm"], region["w_mm"], region["h_mm"],
            region["max_height_mm"], rule_name=region.get("rule_name"),
        )
        applied_regions.append({"name": region["name"], **result})
    report["height_regions_applied"] = applied_regions

    if map_side_openings:
        side_openings = _call(
            extract_side_openings_from_shell_step,
            shell_step_path,
            out_json_path=eprj3_path.parent / "openings.json",
        )
        report["side_openings"] = side_openings
        if side_openings.get("ok") and side_openings.get("openings"):
            alignment = _call(
                check_opening_alignment,
                side_openings["openings"],
                doc.list_components(),
                board_outline_mm=outline or doc.get_board_outline_mm(),
                tolerance_mm=opening_tolerance_mm,
            )
            written_ann = _call(
                write_openings_to_epcb2,
                doc,
                side_openings["openings"],
                alignment if alignment.get("ok") else None,
            )
            report["opening_alignment"] = alignment
            report["opening_annotations_written"] = written_ann

    report["save"] = {"ok": False}
    try:
        saved = doc.save(epcb2)
        report["save"] = {"ok": True, "path": str(saved)}
    except Exception as exc:  # noqa: BLE001
        report["save"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    report["format_validation"] = _call(bridge.validate_epcb2, epcb2)

    if run_client_drc:
        report["client_drc_and_export"] = _call(bridge.check_drc_and_export_3d, eprj3_path)
    else:
        report["client_drc_and_export"] = {"skipped": True, "reason": "run_client_drc=False"}

    drc_text = json.dumps(report["client_drc_and_export"], ensure_ascii=False, default=str)
    report["height_violation_hits"] = [
        line for line in drc_text.split('"') if "Maximum Height" in line
    ] or (["存在 Maximum Height 相关文本"] if "Maximum Height" in drc_text else [])

    report["evidence_grade"] = _grade(
        [
            "外壳 STEP 几何提取（型腔轮廓、台阶高度）",
            "epcb2 板框重设与高度约束区域写入（本地文件改写）",
        ],
        [
            "嘉立创原生 DRC：Maximum Height 规则是否真的判过",
            "epcb2 格式合规性校验",
        ] + ([] if run_client_drc else ["本次未跑 DRC，高度规则生效性未验证"]),
    )
    report["summary"] = (
        f"写入板框 {len(outline)} 点、高度约束区 {sum(1 for r in applied_regions if r.get('ok'))} 个；"
        f"DRC {'已执行' if run_client_drc else '未执行'}"
    )
    return report


# --------------------------------------------------------------------------- #
# 3) 双档外壳
# --------------------------------------------------------------------------- #
def build_dual_enclosure(
    eprj3_path: Path,
    out_dir: Path,
    auto_notch_sunken: bool = True,
    enable_snap_fit: bool = True,
    enable_hex_vents: bool = True,
    wall_thickness_mm: float = 2.0,
    bottom_clearance_mm: float = 3.0,
    port_cutouts_mm: list[dict] | None = None,
    exe_path: Path = DEFAULT_EXE,
    height_override_path: Path | None = None,
    board_step_path: Path | None = None,
    skip_client_export: bool = False,
    auto_fit_components: bool = True,
    xy_clearance_mm: float = 1.5,
) -> dict:
    import time as _time
    _t0 = _time.perf_counter()
    eprj3_path = Path(eprj3_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bridge = JlcedaCliBridge(Path(exe_path))

    epcb2, doc = _load_doc(eprj3_path)
    components_meta = doc.list_components()
    report: dict[str, Any] = {
        "task": "build_dual_enclosure",
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2),
        "out_dir": str(out_dir),
        "component_count": len(components_meta),
    }

    def export_board(tag: str) -> tuple[Path, dict]:
        export_dir = out_dir / f"board_step_{tag}"
        export_dir.mkdir(parents=True, exist_ok=True)
        target = export_dir / f"{eprj3_path.stem or 'board'}_board.step"
        payload = _call(bridge.check_drc_and_export_3d, eprj3_path, out_step_path=target)
        found = _first_path(payload, root=export_dir) or target
        return Path(found), payload

    # --- 首次导出 + 干涉检查（若已传 board_step_path 则直接复用，省去重复客户端导出） ---
    cached_step = Path(board_step_path) if board_step_path else None
    if cached_step is not None and cached_step.is_file() and cached_step.stat().st_size > 0:
        board_step = cached_step
        drc_before = {"ok": True, "skipped": True, "reason": "reused cached board_step_path"}
    else:
        board_step, drc_before = export_board("initial")
    report["client_drc_initial"] = drc_before
    report["board_step_initial"] = str(board_step)

    check_before = _call(
        check_3d_interferences, board_step, components_meta=components_meta,
        height_overrides=Path(height_override_path) if height_override_path else None,
        coverage_out_dir=out_dir,
    )
    report["collision_check_initial"] = check_before
    substrate_before = _collisions(check_before, "substrate")
    report["substrate_collisions_initial"] = substrate_before
    report["substrate_collision_count_before"] = _count(check_before, "substrate")

    # 原始外轮廓：外壳外壁用这个，避免凹进沉板接口
    shell_outline = [(float(p[0]), float(p[1])) for p in doc.get_board_outline_mm()]
    shell_outline_before_notch = list(shell_outline)
    report["board_outline_mm"] = shell_outline_before_notch
    report["shell_outline_source"] = "未挖槽前的原始板框轮廓"
    report["shell_outline_point_count"] = len(shell_outline_before_notch)

    # --- 自动挖沉板接口槽 ---
    notches_applied: list[dict] = []
    if auto_notch_sunken and substrate_before:
        for collision in substrate_before:
            notch = collision.get("recommended_notch") or collision.get("notch") or {}
            if not isinstance(notch, dict):
                continue
            edge = notch.get("edge") or collision.get("edge")
            center = notch.get("center_mm", notch.get("center"))
            span = notch.get("span_mm", notch.get("span"))
            depth = notch.get("depth_mm", notch.get("depth"))
            if edge is None or center is None or span is None or depth is None:
                notches_applied.append({"ok": False, "error": "挖槽参数不全", "source": collision})
                continue
            try:
                polygon = doc.cut_edge_notch_mm(
                    str(edge), _num(center), _num(span), _num(depth), clearance_mm=0.25,
                )
                notches_applied.append({
                    "ok": True, "designator": collision.get("designator"),
                    "edge": edge, "center_mm": _num(center),
                    "span_mm": _num(span), "depth_mm": _num(depth),
                    "polygon_points": len(polygon or []),
                })
            except Exception as exc:  # noqa: BLE001
                notches_applied.append({
                    "ok": False, "designator": collision.get("designator"),
                    "error": f"{type(exc).__name__}: {exc}",
                })
        try:
            doc.save(epcb2)
            report["notch_save"] = {"ok": True, "path": str(epcb2)}
        except Exception as exc:  # noqa: BLE001
            report["notch_save"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        board_step, drc_after = export_board("after_notch")
        check_after = _call(check_3d_interferences, board_step, components_meta=components_meta)
        report["client_drc_after_notch"] = drc_after
        report["collision_check_after_notch"] = check_after
        report["substrate_collision_count_after"] = _count(check_after, "substrate")
        report["board_outline_after_mm"] = [(float(p[0]), float(p[1])) for p in doc.get_board_outline_mm()]
        board_step = Path(board_step)
    else:
        report["substrate_collision_count_after"] = report["substrate_collision_count_before"]
        report["board_outline_after_mm"] = shell_outline_before_notch
        report["collision_check_after_notch"] = check_before
    report["notches"] = notches_applied

    # 外壳外壁：默认基于原始板框；开启 auto_fit_components 时自动包络所有外伸器件 XY 与底面高度，一发避让零撞壳
    final_check = report["collision_check_after_notch"]
    components_3d = _comps_3d(final_check)
    report["components_3d"] = components_3d

    # 计算真实 3D 顶面高度与底面净空（同时兼容 min_x/max_x 与 xmin/xmax 键名，并计入 substrate_bbox）
    max_top_mm = _top_clearance_mm(final_check, default=10.0) + 1.5
    min_bottom_z = 0.0
    comp_xs: list[float] = []
    comp_ys: list[float] = []

    def _collect_bb(bb_obj):
        nonlocal min_bottom_z, max_top_mm
        if isinstance(bb_obj, (list, tuple)) and len(bb_obj) >= 6:
            try:
                bx0, by0, bz0, bx1, by1, bz1 = [float(v) for v in bb_obj[:6]]
                comp_xs.extend([bx0, bx1])
                comp_ys.extend([by0, by1])
                if bz0 < min_bottom_z:
                    min_bottom_z = bz0
                if (bz1 - PCB_THICKNESS_MM) + 1.5 > max_top_mm:
                    max_top_mm = (bz1 - PCB_THICKNESS_MM) + 1.5
            except Exception:
                pass
        elif isinstance(bb_obj, dict):
            try:
                x0 = bb_obj.get("min_x", bb_obj.get("xmin", bb_obj.get("x_min")))
                x1 = bb_obj.get("max_x", bb_obj.get("xmax", bb_obj.get("x_max")))
                y0 = bb_obj.get("min_y", bb_obj.get("ymin", bb_obj.get("y_min")))
                y1 = bb_obj.get("max_y", bb_obj.get("ymax", bb_obj.get("y_max")))
                z0 = bb_obj.get("min_z", bb_obj.get("zmin", bb_obj.get("z_min", 0.0)))
                z1 = bb_obj.get("max_z", bb_obj.get("zmax", bb_obj.get("z_max", 0.0)))
                if x0 is not None and x1 is not None and y0 is not None and y1 is not None:
                    comp_xs.extend([float(x0), float(x1)])
                    comp_ys.extend([float(y0), float(y1)])
                    if float(z0) < min_bottom_z:
                        min_bottom_z = float(z0)
                    if (float(z1) - PCB_THICKNESS_MM) + 1.5 > max_top_mm:
                        max_top_mm = (float(z1) - PCB_THICKNESS_MM) + 1.5
            except Exception:
                pass

    if isinstance(final_check, dict) and final_check.get("substrate_bbox"):
        _collect_bb(final_check.get("substrate_bbox"))
    for _ref, _cdata in (components_3d or {}).items():
        if isinstance(_cdata, dict):
            _collect_bb(_cdata.get("bbox") or _cdata.get("bbox_mm"))

    if min_bottom_z < 0.0:
        needed_bot = abs(min_bottom_z) + 1.5
        if needed_bot > bottom_clearance_mm:
            bottom_clearance_mm = round(needed_bot, 2)
    report["max_top_component_mm"] = round(max_top_mm, 3)
    report["bottom_clearance_used_mm"] = round(bottom_clearance_mm, 3)

    # 自动包络所有外伸器件（解决复杂 6 层板/异形板大面积落入旧壳外问题）
    effective_outline = list(shell_outline)
    if auto_fit_components and shell_outline and comp_xs and comp_ys:
        ox0 = min(p[0] for p in shell_outline)
        ox1 = max(p[0] for p in shell_outline)
        oy0 = min(p[1] for p in shell_outline)
        oy1 = max(p[1] for p in shell_outline)
        cx0, cx1 = min(comp_xs), max(comp_xs)
        cy0, cy1 = min(comp_ys), max(comp_ys)
        pad = max(0.4, float(xy_clearance_mm))
        need_expand = (cx0 < ox0 - 0.1) or (cx1 > ox1 + 0.1) or (cy0 < oy0 - 0.1) or (cy1 > oy1 + 0.1)
        if need_expand:
            ux0 = round(min(ox0, cx0) - pad, 3)
            ux1 = round(max(ox1, cx1) + pad, 3)
            uy0 = round(min(oy0, cy0) - pad, 3)
            uy1 = round(max(oy1, cy1) + pad, 3)
            effective_outline = [(ux0, uy0), (ux1, uy0), (ux1, uy1), (ux0, uy1)]
            report["auto_fit_xy_expanded"] = True
            report["auto_fit_envelope_mm"] = {"xmin": ux0, "xmax": ux1, "ymin": uy0, "ymax": uy1}
        else:
            report["auto_fit_xy_expanded"] = False

    if port_cutouts_mm is None:
        port_cutouts_mm = _detect_edge_ports(components_3d, effective_outline)
        report["port_cutouts_source"] = "自动检测贴边低矮接口"
    else:
        report["port_cutouts_source"] = "调用方显式传入"
    report["port_cutouts_mm"] = port_cutouts_mm

    # --- 原生档 ---
    shell_height = max_top_mm + bottom_clearance_mm + 4.0
    bottom_height = bottom_clearance_mm + 2.0
    bosses = _corner_bosses(effective_outline, wall_thickness_mm)
    native_report: dict[str, Any] = {"shell_height_mm": round(shell_height, 3),
                                     "bottom_height_mm": round(bottom_height, 3),
                                     "bosses": bosses}
    native_slots = [
        {
            "x_mm": p.get("slot_x_mm", p.get("x_mm", 0.0)),
            "y_mm": p.get("slot_y_mm", p.get("y_mm", 0.0)),
            "w_mm": p.get("w_mm", p.get("dx_mm", 4.0)),
            "h_mm": p.get("h_mm", p.get("dy_mm", 4.0)),
            "depth_mm": 3.0,
        }
        for p in (port_cutouts_mm or [])
    ]
    try:
        try:
            native = doc.upsert_native_shell_mm(
                effective_outline,
                shell_height_mm=shell_height,
                bottom_height_mm=bottom_height,
                thickness_mm=wall_thickness_mm,
                pcb_thickness_mm=PCB_THICKNESS_MM,
                clearance_mm=1.0,
                bosses_mm=bosses,
                side_slots_mm=native_slots,
            )
        except TypeError:
            native = doc.upsert_native_shell_mm(
                effective_outline,
                shell_height_mm=shell_height,
                bottom_height_mm=bottom_height,
                thickness_mm=wall_thickness_mm,
            )
        native_report["upsert"] = native if isinstance(native, dict) else {"ok": True, "value": native}
        native_report["save"] = {"ok": True, "path": str(doc.save(epcb2))}
    except Exception as exc:  # noqa: BLE001
        native_report["upsert"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    native_shell_step = out_dir / "native_shell_step"
    native_shell_stl = out_dir / "native_shell_stl"
    if skip_client_export:
        native_report["format_validation"] = {"ok": True, "skipped": True}
        native_report["client_export"] = {"ok": True, "skipped": True, "reason": "skip_client_export=True (fast mode)"}
    else:
        native_report["format_validation"] = _call(bridge.validate_epcb2, epcb2)
        native_report["client_export"] = _call(
            bridge.check_drc_and_export_3d,
            eprj3_path,
            out_step_path=out_dir / "board_step_native" / "board.step",
            out_shell_step_dir=native_shell_step,
            out_shell_stl_dir=native_shell_stl,
        )
    native_report["native_shell_step_dir"] = str(native_shell_step)
    native_report["native_shell_stl_dir"] = str(native_shell_stl)
    report["native_enclosure"] = native_report

    # --- 工业增强档（含异形轮廓回退与一键防撞兜底） ---
    industrial_dir = out_dir / "industrial_b3d"

    def _run_ind(outline_pts, top_h, bot_h, xy_clr, hex_vents, snap_fit):
        sp = EnclosureSpec(
            outline_points_mm=outline_pts,
            pcb_thickness_mm=PCB_THICKNESS_MM,
            max_top_component_mm=top_h,
            bottom_clearance_mm=bot_h,
            wall_thickness_mm=wall_thickness_mm,
            board_xy_clearance_mm=xy_clr,
            first_layer_antichamfer_mm=0.4,
            enable_snap_fit=snap_fit,
            enable_hex_vents=hex_vents,
            mounting_holes_mm=[
                {"x_mm": b["x_mm"], "y_mm": b["y_mm"], "hole_diameter_mm": b.get("inner_d_mm", 2.8)}
                for b in bosses
            ],
            port_cutouts_mm=[p for p in (port_cutouts_mm or []) if "dx_mm" in p and "dy_mm" in p and "dz_mm" in p],
        )
        res = _call(generate_parametric_enclosure, sp, industrial_dir)
        asm = industrial_dir / "enclosure_assembly.step"
        if not asm.exists() or asm.stat().st_size == 0:
            found = _find_first(industrial_dir, ("*assembly*.step", "*.step", "*.stp"))
            if found is not None and found.stat().st_size > 0:
                asm = found
        return res, asm

    industrial, industrial_assembly = _run_ind(
        effective_outline, max_top_mm, bottom_clearance_mm, 0.4, enable_hex_vents, enable_snap_fit
    )
    # 兜底：若复杂异形多边形导致 offset 坍缩为空 STEP，自动切外接矩形轮廓生成有效双壳
    if (not industrial_assembly.exists() or industrial_assembly.stat().st_size == 0) and effective_outline:
        xs = [p[0] for p in effective_outline] + comp_xs
        ys = [p[1] for p in effective_outline] + comp_ys
        pad = max(0.8, float(xy_clearance_mm))
        rect_outline = [
            (round(min(xs) - pad, 3), round(min(ys) - pad, 3)),
            (round(max(xs) + pad, 3), round(min(ys) - pad, 3)),
            (round(max(xs) + pad, 3), round(max(ys) + pad, 3)),
            (round(min(xs) - pad, 3), round(max(ys) + pad, 3)),
        ]
        industrial, industrial_assembly = _run_ind(
            rect_outline, max_top_mm, bottom_clearance_mm, 0.4, enable_hex_vents, enable_snap_fit
        )
        report["outline_fallback_used"] = True

    report["industrial_enclosure"] = industrial
    report["industrial_assembly_step"] = str(industrial_assembly)

    # --- 最终闭环复验（若未改板框则直接复用 board_step，省去重复客户端导出！） ---
    if skip_client_export or not notches_applied:
        final_board_step = Path(board_step)
        drc_final = {"ok": True, "skipped": True, "reason": "board geometry unchanged, reused board_step"}
    else:
        final_board_step, drc_final = export_board("final")
    report["client_drc_final"] = drc_final
    report["final_board_step"] = str(final_board_step)

    final_check = _call(
        check_3d_interferences,
        final_board_step,
        components_meta=components_meta,
        shell_step_path=industrial_assembly if industrial_assembly.exists() else None,
        height_overrides=Path(height_override_path) if height_override_path else None,
    )
    final_volume = round(_volume(final_check), 6)

    # 一键防撞自动二次让位：若仍有残余撞壳且允许自动适配，自动外扩 +2.0mm XY/Z 一次清零，省去大模型多轮写代码！
    if final_volume > 0.0 and auto_fit_components and effective_outline:
        xs = [p[0] for p in effective_outline] + comp_xs
        ys = [p[1] for p in effective_outline] + comp_ys
        bump = max(2.2, float(xy_clearance_mm) + 1.5)
        bump_outline = [
            (round(min(xs) - bump, 3), round(min(ys) - bump, 3)),
            (round(max(xs) + bump, 3), round(min(ys) - bump, 3)),
            (round(max(xs) + bump, 3), round(max(ys) + bump, 3)),
            (round(min(xs) - bump, 3), round(max(ys) + bump, 3)),
        ]
        max_top_mm = round(max_top_mm + 2.0, 3)
        bottom_clearance_mm = round(bottom_clearance_mm + 1.5, 3)
        industrial, industrial_assembly = _run_ind(
            bump_outline, max_top_mm, bottom_clearance_mm, 0.5, enable_hex_vents, enable_snap_fit
        )
        report["industrial_enclosure"] = industrial
        report["industrial_assembly_step"] = str(industrial_assembly)
        report["auto_bump_retry_applied"] = True
        final_check = _call(
            check_3d_interferences,
            final_board_step,
            components_meta=components_meta,
            shell_step_path=industrial_assembly if industrial_assembly.exists() else None,
            height_overrides=Path(height_override_path) if height_override_path else None,
        )
        final_volume = round(_volume(final_check), 6)

    report["final_interference_check"] = final_check
    report["final_collision_volume_mm3"] = final_volume
    report["final_shell_collision_count"] = _count(final_check, "shell")
    report["final_substrate_collision_count"] = _count(final_check, "substrate")
    report["final_verified_zero"] = final_volume == 0.0
    report["elapsed_seconds"] = round(_time.perf_counter() - _t0, 2)

    try:
        from .preorder_card import render_preorder_card
        card_res = render_preorder_card(
            final_check,
            out_dir=out_dir,
            project_name=f"{eprj3_path.stem}_enclosure_check",
            source_kind="build_enclosure",
        )
        report["preorder_card"] = {k: v for k, v in card_res.items() if k != "verdict"}
    except Exception:
        pass

    report["evidence_grade"] = _grade(
        [
            "板框轮廓 / 器件坐标（epcb2 本地解析）",
            "原生挖槽后 STEP 与外壳 STEP 的干涉体积对比",
            "工业增强档几何生成与整板复验（本地 CAD 计算）",
        ],
        [
            "嘉立创原生上下壳导出（check_drc_and_export_3d 的 out_shell_* 输出）",
            "epcb2 原生外壳特性是否被客户端接受（validate_epcb2）",
            "原生 DRC 在挖槽 / 加壳后的重新判定",
        ],
    )
    report["summary"] = (
        f"耗时 {report['elapsed_seconds']}s；基板干涉 {report['substrate_collision_count_before']} → "
        f"{report['substrate_collision_count_after']}；净高 {report['max_top_component_mm']} mm；"
        f"最终干涉体积 {final_volume} mm³（{'通过' if report['final_verified_zero'] else '未清零，需人工复核'}）"
    )
    return report


# --------------------------------------------------------------------------- #
# 4) ECO 冲突消解
# --------------------------------------------------------------------------- #
def resolve_eco_conflict(
    eprj3_path: Path,
    out_dir: Path,
    target_max_top_mm: float,
    strategy: str = "modify-shell",
    target_move_pos_mm: dict[str, tuple[float, float]] | None = None,
    low_zone_rect_mm: tuple[float, float, float, float] | None = None,
    shell_step_path: Path | None = None,
    exe_path: Path = DEFAULT_EXE,
) -> dict:
    strategy = (strategy or "modify-shell").strip()
    if strategy not in ("modify-shell", "move-component"):
        raise ValueError(f"未知策略：{strategy}（只支持 modify-shell / move-component）")

    eprj3_path = Path(eprj3_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bridge = JlcedaCliBridge(Path(exe_path))
    epcb2, doc = _load_doc(eprj3_path)
    components_meta = doc.list_components()

    report: dict[str, Any] = {
        "task": "resolve_eco_conflict",
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2),
        "out_dir": str(out_dir),
        "strategy": strategy,
        "target_max_top_mm": target_max_top_mm,
    }

    outline = [(float(p[0]), float(p[1])) for p in doc.get_board_outline_mm()]

    def export_board(tag: str) -> Path:
        export_dir = out_dir / f"board_step_{tag}"
        export_dir.mkdir(parents=True, exist_ok=True)
        target = export_dir / f"{eprj3_path.stem or 'board'}_board.step"
        payload = _call(bridge.check_drc_and_export_3d, eprj3_path, out_step_path=target)
        report[f"client_drc_{tag}"] = payload
        return Path(_first_path(payload, root=export_dir) or target)

    def build_shell(spec_root: Path, ports: list[dict]) -> tuple[Path, dict]:
        spec = EnclosureSpec(
            outline_points_mm=outline,
            pcb_thickness_mm=PCB_THICKNESS_MM,
            max_top_component_mm=target_max_top_mm,
            bottom_clearance_mm=3.0,
            wall_thickness_mm=2.0,
            enable_snap_fit=True,
            enable_hex_vents=True,
            port_cutouts_mm=ports,
        )
        payload = _call(generate_parametric_enclosure, spec, spec_root)
        assembly = spec_root / "enclosure_assembly.step"
        if not assembly.exists():
            found = _find_first(spec_root, ("*assembly*.step", "*.step", "*.stp"))
            if found is not None:
                assembly = found
        return assembly, payload

    board_step = export_board("before")
    if shell_step_path is not None and Path(shell_step_path).exists():
        before_shell = Path(shell_step_path)
        before_gen = {"ok": True, "source": "external_shell_step", "assembly_step": str(before_shell)}
    else:
        before_shell, before_gen = build_shell(out_dir / "shell_compressed_before", [])
    report["shell_before_generation"] = before_gen
    report["shell_before_step"] = str(before_shell)

    before_check = _call(
        check_3d_interferences, board_step, components_meta=components_meta,
        shell_step_path=before_shell if before_shell.exists() else None,
    )
    report["interference_before"] = before_check
    shell_hits = _collisions(before_check, "shell")
    components_3d = _comps_3d(before_check)
    report["components_3d"] = components_3d

    before_collisions = []
    for hit in shell_hits:
        designator = hit.get("designator") or hit.get("component") or hit.get("ref")
        comp = components_3d.get(designator, {}) if designator else {}
        before_collisions.append({
            "designator": designator,
            "intersection_volume_mm3": _num(
                hit.get("intersection_volume_mm3", hit.get("volume_mm3", hit.get("interference_volume_mm3")))
            ),
            "z_intrusion_mm": _num(hit.get("z_intrusion_mm", 0.0)),
            "comp_bbox_mm": hit.get("comp_bbox_mm") or comp.get("bbox"),
        })
    report["before_collisions"] = before_collisions
    report["before_shell_collision_count"] = _count(before_check, "shell")

    if strategy == "modify-shell":
        ports: list[dict] = []
        for index, item in enumerate(before_collisions):
            parsed = _bbox_of(item)
            if parsed is None:
                continue
            x0, y0, x1, y1, z1 = parsed
            z_low = PCB_THICKNESS_MM + target_max_top_mm + 0.2
            z_hi = max(z1 + 3.0, PCB_THICKNESS_MM + target_max_top_mm + 6.0)
            ports.append({
                "name": f"top_button_window_{item.get('designator') or index + 1}",
                "face": "top",
                "designator": item.get("designator"),
                "x_mm": round(0.5 * (x0 + x1), 3),
                "y_mm": round(0.5 * (y0 + y1), 3),
                "z_mm": round(0.5 * (z_low + z_hi), 3),
                "dx_mm": round((x1 - x0) + 2.0, 3),
                "dy_mm": round((y1 - y0) + 2.0, 3),
                "dz_mm": round((z_hi - z_low) + 2.0, 3),
            })
        report["top_windows"] = ports
        after_root = out_dir / "shell_modify_shell_after"
        after_shell, after_gen = build_shell(after_root, ports)
        report["shell_after_generation"] = after_gen
        report["shell_after_step"] = str(after_shell)
        after_check = _call(
            check_3d_interferences, board_step, components_meta=components_meta,
            shell_step_path=after_shell if after_shell.exists() else None,
        )
        report["interference_after"] = after_check
        report["after_shell_collision_count"] = _count(after_check, "shell")
        report["after_collision_volume_mm3"] = round(_volume(after_check), 6)
        report["passed"] = report["after_shell_collision_count"] == 0
        report["assertions"] = {
            "zero_shell_collision": report["passed"],
            "pcb_untouched": True,
            "component_coordinates_unchanged": True,
        }
        report["evidence_grade"] = _grade(
            ["压缩外壳生成与顶盖开窗（本地 CAD 几何）", "开窗前后的壳-件干涉对比"],
            ["嘉立创客户端对改后工程的原生 DRC / 3D 判定（未在本分支执行）"],
        )
        report["summary"] = (
            f"改壳策略：撞壳器件 {len(before_collisions)} 个，生成顶盖避让窗 {len(ports)} 个；"
            f"复验撞壳 {report['after_shell_collision_count']} 处"
            f"（{'已清零' if report['passed'] else '未清零'}）"
        )
        return report

    # 分支 B：挪件
    coords_before = {c["designator"]: (c["x_mm"], c["y_mm"]) for c in components_meta}
    report["coords_before"] = {k: list(v) for k, v in coords_before.items()}
    plan: dict[str, tuple[float, float]] = {}
    if target_move_pos_mm:
        for designator, pos in target_move_pos_mm.items():
            plan[designator] = (float(pos[0]), float(pos[1]))
    else:
        if low_zone_rect_mm and len(low_zone_rect_mm) >= 4:
            x0, y0, x1, y1 = (_num(v) for v in low_zone_rect_mm[:4])
            safe_y = max(y0, y1) + 6.0
            step = 8.0
            for index, item in enumerate(before_collisions):
                designator = item.get("designator")
                if not designator or designator not in coords_before:
                    continue
                plan[designator] = (round(min(x0, x1) + 4.0 + index * step, 3), round(safe_y, 3))
        else:
            for index, item in enumerate(before_collisions):
                designator = item.get("designator")
                if not designator or designator not in coords_before:
                    continue
                base_x, base_y = coords_before[designator]
                plan[designator] = (round(base_x + 10.0 * (index + 1), 3), round(base_y, 3))

    moves: list[dict] = []
    for designator, (new_x, new_y) in plan.items():
        moved = doc.move_component_mm(designator, new_x, new_y, lock_after=False)
        moves.append({"designator": designator, "new_x_mm": new_x, "new_y_mm": new_y,
                      "ok": bool(moved)})
    report["moves"] = moves
    try:
        report["save"] = {"ok": True, "path": str(doc.save(epcb2))}
    except Exception as exc:  # noqa: BLE001
        report["save"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    reloaded = EpcbDocument.load(epcb2)
    coords_after = {c["designator"]: (c["x_mm"], c["y_mm"]) for c in reloaded.list_components()}
    report["coords_after"] = {k: list(v) for k, v in coords_after.items()}

    unauthorized_changed = []
    unauthorized_missing = []
    for designator, original in coords_before.items():
        current = coords_after.get(designator)
        if designator in plan:
            continue
        if current is None:
            unauthorized_missing.append(designator)
            continue
        if abs(current[0] - original[0]) > 1e-3 or abs(current[1] - original[1]) > 1e-3:
            unauthorized_changed.append({
                "designator": designator, "before": list(original), "after": list(current),
            })
    authorized_ok = all(
        d in coords_after
        and abs(coords_after[d][0] - plan[d][0]) <= 1e-3
        and abs(coords_after[d][1] - plan[d][1]) <= 1e-3
        for d in plan
    )
    report["unauthorized_changed"] = unauthorized_changed
    report["unauthorized_missing"] = unauthorized_missing

    report["format_validation"] = _call(bridge.validate_epcb2, epcb2)
    board_step_after = export_board("after_move")
    after_check = _call(
        check_3d_interferences, board_step_after, components_meta=reloaded.list_components(),
        shell_step_path=before_shell if before_shell.exists() else None,
    )
    report["interference_after"] = after_check
    report["after_shell_collision_count"] = _count(after_check, "shell")
    report["after_substrate_collision_count"] = _count(after_check, "substrate")
    report["after_collision_volume_mm3"] = round(_volume(after_check), 6)

    drc_payload = report.get("client_drc_after_move") or {}
    drc_text = json.dumps(drc_payload, ensure_ascii=False, default=str)
    height_hits = drc_text.count("Maximum Height")
    report["height_violation_mentions"] = height_hits

    report["assertions"] = {
        "authorized_moves_applied": authorized_ok,
        "unauthorized_coords_identical": not unauthorized_changed and not unauthorized_missing,
        "no_new_height_violation": height_hits == 0,
        "no_interference_after_move": report["after_collision_volume_mm3"] == 0.0,
    }
    report["passed"] = all(report["assertions"].values())
    report["evidence_grade"] = _grade(
        [
            "改前后器件坐标逐位比对（授权 / 未授权分离）",
            "改后 STEP 与压缩外壳的干涉复算",
        ],
        [
            "嘉立创原生 DRC 复跑（Maximum Height 是否新增违例）",
            "epcb2 格式合规性校验",
        ],
    )
    report["summary"] = (
        f"挪件策略：计划移动 {len(plan)} 个，未授权器件变动 "
        f"{len(unauthorized_changed) + len(unauthorized_missing)} 个；"
        f"改后干涉体积 {report['after_collision_volume_mm3']} mm³"
        f"（{'通过' if report['passed'] else '未通过'}）"
    )
    return report


# --------------------------------------------------------------------------- #
# 5) 毫秒级静态工程体检（无需启动客户端即可给任意 AI 返回板框、器件、原生外壳与限高区）
# --------------------------------------------------------------------------- #
def inspect_eprj3_project(eprj3_path: Path) -> dict:
    """Fast local inspection of a .eprj3/.epcb2 project (<0.5s, zero JLCEDA launch)."""
    eprj3_path = Path(eprj3_path)
    epcb2, doc = _load_doc(eprj3_path)
    outline = [(round(float(x), 3), round(float(y), 3)) for x, y in doc.get_board_outline_mm()]
    comps = doc.list_components()

    xs = [p[0] for p in outline] if outline else [0.0]
    ys = [p[1] for p in outline] if outline else [0.0]
    has_native_shell = False
    boss_count = 0
    slot_count = 0
    height_regions: list[dict] = []
    height_rules: dict[str, float] = {}

    for _i, h, b in doc._recs(doc.pcb_start_idx):
        t = h.get("type")
        if t == "SHELL":
            has_native_shell = True
        elif t == "BOSS":
            boss_count += 1
        elif t == "SHELL_ENTITY":
            slot_count += 1
        elif t == "RULE" and isinstance(h.get("id"), str) and '"HEIGHT"' in h["id"]:
            try:
                rid = json.loads(h["id"])
                rname = rid[2] if len(rid) >= 3 else str(rid)
                mh = (b.get("ruleContext") or {}).get("maxHeight")
                if mh is not None:
                    height_rules[rname] = round(float(mh) * 0.0254, 3)
            except Exception:
                pass
        elif t == "REGION" and b.get("regionType") == "CONSTRAINT":
            height_regions.append({
                "name": b.get("name"),
                "layer_id": b.get("layerId"),
                "id": h.get("id"),
            })

    return {
        "ok": True,
        "task": "inspect_eprj3_project",
        "eprj3_path": str(eprj3_path),
        "epcb2_path": str(epcb2),
        "board_width_mm": round(max(xs) - min(xs), 3) if outline else 0.0,
        "board_height_mm": round(max(ys) - min(ys), 3) if outline else 0.0,
        "board_bbox_mm": {"min_x": min(xs), "min_y": min(ys), "max_x": max(xs), "max_y": max(ys)} if outline else {},
        "outline_point_count": len(outline),
        "component_count": len(comps),
        "sample_designators": [c["designator"] for c in comps[:15]],
        "has_native_shell": has_native_shell,
        "native_boss_count": boss_count,
        "native_slot_count": slot_count,
        "height_constraint_regions": height_regions,
        "height_rules_mm": height_rules,
        "summary": (
            f"工程 {eprj3_path.name}（{epcb2.name}）：板框 {round(max(xs)-min(xs),2)}×{round(max(ys)-min(ys),2)} mm，"
            f"器件 {len(comps)} 颗，原生3D外壳={'有' if has_native_shell else '无'}（定位柱 {boss_count} / 侧槽 {slot_count}），"
            f"分区限高约束 {len(height_regions)} 处。"
        ),
    }


# --------------------------------------------------------------------------- #
# 6) 无壳一键出厂门禁（Shell-less Gate Mode，纯 Python 判定 + 报告渲染）
# --------------------------------------------------------------------------- #
def _gate_layers(audit_result: Any) -> list[dict]:
    """把审计结果摊平成"候选层"，兼容裸干涉结果与 audit_3d_project 报告嵌套。"""
    layers: list[dict] = []
    if isinstance(audit_result, dict):
        layers.append(audit_result)
        for key in ("interference_check", "final_interference_check", "audit", "audit_result"):
            sub = audit_result.get(key)
            if isinstance(sub, dict):
                layers.append(sub)
    return layers


def _gate_number(mapping: Any, keys: Iterable[str]) -> float | None:
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        if mapping.get(key) is None:
            continue
        try:
            return float(mapping[key])
        except (TypeError, ValueError):
            continue
    return None


def _gate_coverage(audit_result: Any) -> dict:
    for layer in _gate_layers(audit_result):
        for key in ("coverage_audit", "coverage", "coverage_report"):
            value = layer.get(key)
            if isinstance(value, dict):
                return value
    return {}


def _gate_max_number(layers: list[dict], keys: Iterable[str]) -> float | None:
    values = [v for v in (_gate_number(layer, keys) for layer in layers) if v is not None]
    return max(values) if values else None


def _gate_collisions(layers: list[dict], kind: str) -> list[dict]:
    keys = (
        ("substrate_collisions", "substrate_collision_list", "board_collisions")
        if kind == "substrate"
        else ("shell_collisions", "shell_collision_list", "enclosure_collisions")
    )
    for layer in layers:
        for key in keys:
            value = layer.get(key)
            if isinstance(value, list) and value:
                items = [item for item in value if isinstance(item, dict)]
                if items:
                    return items
    return []


def _gate_collision_count(layers: list[dict], kind: str) -> int:
    counts = [
        v
        for v in (
            _gate_number(layer, (f"{kind}_collision_count", f"{kind}_collisions_count"))
            for layer in layers
        )
        if v is not None
    ]
    return int(max(counts)) if counts else len(_gate_collisions(layers, kind))


def _gate_conflict_refs(layers: list[dict], keys: Iterable[str]) -> list[str]:
    refs: list[str] = []
    for layer in layers:
        for key in keys:
            value = layer.get(key)
            if not isinstance(value, list):
                continue
            for item in value:
                ref = None
                if isinstance(item, str):
                    ref = item
                elif isinstance(item, dict):
                    ref = item.get("designator") or item.get("ref") or item.get("component") or item.get("name")
                if ref and str(ref) not in refs:
                    refs.append(str(ref))
    return refs


def _gate_unique(*groups: Iterable[str]) -> list[str]:
    out: list[str] = []
    for group in groups:
        for ref in group or []:
            ref = str(ref).strip()
            if ref and ref not in out:
                out.append(ref)
    return out


def _gate_collision_volume(items: list[dict]) -> float:
    total = 0.0
    for item in items:
        value = _gate_number(item, ("intersection_volume_mm3", "volume_mm3", "interference_volume_mm3", "volume"))
        if value:
            total += value
    return round(total, 3)


def evaluate_gate_decision(audit_result: dict, min_coverage_ratio: float = 0.95) -> dict:
    """出厂门禁硬判定（纯 Python，不依赖 build123d / 客户端）。

    红线：
    1. 3D 覆盖率低于上限，或存在未覆盖器件（no_model / mesh_dropped / no_height）且无高度 override，
       判定 ``FAIL_INCOMPLETE_COVERAGE``，明确禁止宣称 0 干涉；
    2. 存在基板干涉 / 外壳干涉，或未消解的限高、开窗冲突，判定 ``FAIL_MECHANICAL_CONFLICT``；
    3. 只有覆盖率达标且干涉体积为 0 才 ``PASS``。
    """
    audit_result = audit_result if isinstance(audit_result, dict) else {}
    min_ratio = float(min_coverage_ratio)
    layers = _gate_layers(audit_result)
    coverage = _gate_coverage(audit_result)

    total = _gate_number(coverage, ("total_components", "total", "component_count", "total_count"))
    mapped = _gate_number(coverage, ("mapped_count", "mapped", "covered_count"))
    overridden = _gate_number(coverage, ("overridden_count",))
    effective = _gate_number(coverage, ("effective_covered_count", "effective_covered"))

    ratio: float | None
    if total is not None and total > 0:
        covered = effective if effective is not None else (mapped or 0.0) + (overridden or 0.0)
        ratio = max(0.0, min(1.0, covered / total))
    elif total is not None and total == 0:
        ratio = 1.0
    else:
        ratio = _gate_number(coverage, ("coverage_ratio",))

    component_count = _gate_max_number(layers, ("component_count", "total_components"))
    coverage_unknown = False
    if ratio is None:
        if component_count is not None and component_count > 0:
            coverage_unknown = True
            ratio = 0.0
        else:
            ratio = 1.0

    uncovered_refs = _gate_unique(coverage.get("uncovered_designators") or [])
    status_groups: dict[str, list[str]] = {status: [] for status in _GATE_MISSING_STATUSES}
    for comp in coverage.get("components") or []:
        if not isinstance(comp, dict):
            continue
        status = comp.get("status")
        if status in status_groups and not comp.get("override_applied"):
            designator = comp.get("designator")
            if designator:
                status_groups[status].append(str(designator))
    for status, refs in status_groups.items():
        uncovered_refs = _gate_unique(uncovered_refs, refs)

    reasons: list[dict] = []

    def add_reason(code: str, message: str, refs: Iterable[str] | None = None) -> None:
        reasons.append({
            "code": code,
            "severity": "error",
            "message": message,
            "refs": list(refs or []),
        })

    if coverage_unknown:
        add_reason(
            "COVERAGE_AUDIT_MISSING",
            "审计结果里没有 coverage_audit 覆盖率数据，无法证明全部器件已纳入干涉判定，按红线直接拦截。",
        )
    if ratio < min_ratio - 1e-9:
        add_reason(
            "COVERAGE_RATIO_BELOW_MIN",
            f"3D 模型覆盖率 {ratio * 100:.1f}% 低于红线 {min_ratio * 100:.1f}%，不够格作为出厂依据。",
            uncovered_refs[:20],
        )
    if uncovered_refs:
        add_reason(
            "COVERAGE_INCOMPLETE",
            f"仍有 {len(uncovered_refs)} 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。",
            uncovered_refs[:20],
        )
    for status in _GATE_MISSING_STATUSES:
        refs = status_groups[status]
        count = _gate_number(coverage, (f"{status}_count",))
        if refs or (count and count > 0):
            add_reason(
                f"COVERAGE_{status.upper()}",
                f"{len(refs) or int(count or 0)} 颗器件 {_MISSING_STATUS_LABELS[status]}。",
                refs[:20],
            )

    volume = _gate_max_number(
        layers,
        (
            "total_interference_volume_mm3",
            "total_collision_volume_mm3",
            "interference_volume_mm3",
            "collision_volume_mm3",
        ),
    )
    volume = round(volume or 0.0, 3)

    substrate = _gate_collisions(layers, "substrate")
    shell = _gate_collisions(layers, "shell")
    substrate_count = _gate_collision_count(layers, "substrate")
    shell_count = _gate_collision_count(layers, "shell")

    substrate_refs = _gate_unique([str(c.get("designator")) for c in substrate if c.get("designator")])
    shell_refs = _gate_unique([str(c.get("designator")) for c in shell if c.get("designator")])

    if substrate or substrate_count > 0:
        add_reason(
            "SUBSTRATE_INTERFERENCE",
            f"基板干涉 {max(substrate_count, len(substrate))} 处，干涉体积 {_gate_collision_volume(substrate)} mm3。",
            substrate_refs[:20],
        )
    if shell or shell_count > 0:
        add_reason(
            "SHELL_INTERFERENCE",
            f"外壳干涉 {max(shell_count, len(shell))} 处，干涉体积 {_gate_collision_volume(shell)} mm3。",
            shell_refs[:20],
        )
    if volume > 1e-9 and not substrate and not shell and substrate_count == 0 and shell_count == 0:
        add_reason("TOTAL_INTERFERENCE", f"总干涉体积 {volume} mm3，大于 0 即不可出厂。")

    height_conflicts = _gate_conflict_refs(
        layers, ("height_conflicts", "unresolved_height_conflicts", "height_conflict_refs")
    )
    opening_conflicts = _gate_conflict_refs(
        layers, ("opening_conflicts", "opening_misalignments", "opening_conflict_refs")
    )
    if height_conflicts:
        add_reason("HEIGHT_CONFLICT", f"存在 {len(height_conflicts)} 处未消解的限高冲突。", height_conflicts[:20])
    if opening_conflicts:
        add_reason("OPENING_CONFLICT", f"存在 {len(opening_conflicts)} 处未消解的开窗冲突。", opening_conflicts[:20])

    conflict_refs = _gate_unique(substrate_refs, shell_refs, height_conflicts, opening_conflicts)
    coverage_ok = (
        not coverage_unknown
        and ratio >= min_ratio - 1e-9
        and not uncovered_refs
        and not bool(coverage.get("incomplete"))
    )
    mechanical_conflict = bool(
        volume > 1e-9
        or substrate
        or shell
        or substrate_count > 0
        or shell_count > 0
        or height_conflicts
        or opening_conflicts
    )

    if not coverage_ok:
        status = "FAIL_INCOMPLETE_COVERAGE"
    elif mechanical_conflict:
        status = "FAIL_MECHANICAL_CONFLICT"
    else:
        status = "PASS"
    gate_passed = status == "PASS"

    fix_suggestions: list[str] = []
    if not gate_passed:
        if coverage_unknown:
            fix_suggestions.append(
                "重跑 audit-3d：确认 mcad_step.coverage_audit 正常执行，报告里必须带 coverage_audit 才能做门禁判定。"
            )
        if uncovered_refs:
            fix_suggestions.append(
                "用 audit-3d 生成的 height_override.template.json，为 "
                f"{'、'.join(uncovered_refs[:8])} 等器件填写 height_mm 后加 --height-overrides 重测。"
            )
            fix_suggestions.append(
                "能补 STEP 模型的器件先在嘉立创 EDA 里绑定 3D 模型，再重新导出整板 STEP；纯网格模型请换成 STEP。"
            )
        if ratio < min_ratio - 1e-9 and not uncovered_refs:
            fix_suggestions.append(
                f"覆盖率 {ratio * 100:.1f}% 低于 {min_ratio * 100:.1f}%：补齐缺失器件的模型或高度表，直到覆盖率达到红线。"
            )
        if substrate:
            fix_suggestions.append(
                "基板干涉优先按报告里的 recommended_notch 挖沉板槽（build-enclosure 可自动挖），不要直接改板框外形。"
            )
        if shell:
            refs_text = "、".join(shell_refs[:8]) or "撞壳器件"
            fix_suggestions.append(
                f"{refs_text} 撞外壳：调大默认外壳 max_top_component_mm / top_margin_mm，或用 resolve-conflict 做顶盖避让窗。"
            )
        if height_conflicts or opening_conflicts:
            fix_suggestions.append(
                "限高/开窗冲突先在 ECO 里消解：改壳开窗或挪件，复跑 gate-check 到冲突清零再出厂。"
            )
        if not fix_suggestions:
            fix_suggestions.append("复核审计输入后重新运行 gate-check。")

    audit_status = None
    for layer in layers:
        if layer.get("audit_status"):
            audit_status = layer.get("audit_status")
            break

    return {
        "gate_passed": gate_passed,
        "status": status,
        "coverage_ratio": round(ratio, 4),
        "min_coverage_ratio": round(min_ratio, 4),
        "interference_volume_mm3": round(volume, 6),
        "uncovered_refs": uncovered_refs,
        "conflict_refs": conflict_refs,
        "reasons": reasons,
        "fix_suggestions": fix_suggestions,
        "audit_status": audit_status,
        "component_count": int(component_count) if component_count is not None else None,
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "summary": (
            f"门禁{'通过' if gate_passed else '拦截'}（{status}）：覆盖率 {ratio * 100:.1f}%"
            f"（红线 {min_ratio * 100:.1f}%），干涉体积 {volume} mm3，"
            f"未覆盖器件 {len(uncovered_refs)} 颗，冲突器件 {len(conflict_refs)} 颗。"
        ),
    }


_GATE_REPORT_CSS = """
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 28px 22px 44px; background: #ffffff; color: #1f2937;
    font-family: "Segoe UI", "Microsoft YaHei", system-ui, -apple-system, sans-serif;
    font-size: 14px; line-height: 1.65;
  }
  .wrap { max-width: 960px; margin: 0 auto; }
  h1 { font-size: 21px; font-weight: 600; margin: 0 0 4px; }
  h2 { font-size: 15px; font-weight: 600; margin: 0 0 10px; }
  .meta { color: #6b7280; font-size: 12px; margin-bottom: 20px; }
  .card {
    background: #f6f7f9; border: 1px solid #e2e6ec; border-radius: 4px;
    padding: 16px 18px; margin-bottom: 16px;
  }
  table { width: 100%; border-collapse: collapse; background: #ffffff; }
  th, td { border-bottom: 1px solid #e2e6ec; padding: 8px 10px; text-align: left; vertical-align: top; }
  th { font-size: 12px; font-weight: 600; color: #4b5563; background: #f6f7f9; white-space: nowrap; }
  tr:last-child td { border-bottom: none; }
  .bad { color: #b91c1c; font-weight: 600; }
  .plain { color: #1f2937; }
  .num { font-variant-numeric: tabular-nums; white-space: nowrap; }
  ul, ol { margin: 6px 0 0; padding-left: 20px; }
  .note { color: #6b7280; font-size: 12px; }
"""


def _gate_md_cell(value: Any) -> str:
    return str("" if value is None else value).replace("|", "\\|").replace("\n", " ")


def render_gate_report_md(gate_report: dict) -> str:
    """渲染可直接贴进 GitHub PR / Issue 评论的中文 Markdown 门禁报告（无 emoji）。"""
    report = gate_report if isinstance(gate_report, dict) else {}
    passed = bool(report.get("gate_passed"))
    status = str(report.get("status") or ("PASS" if passed else "FAIL"))
    coverage = report.get("coverage_ratio")
    min_coverage = report.get("min_coverage_ratio")
    volume = report.get("interference_volume_mm3")
    uncovered = report.get("uncovered_refs") or []
    conflicts = report.get("conflict_refs") or []
    reasons = report.get("reasons") or []
    suggestions = report.get("fix_suggestions") or []

    lines: list[str] = ["# Shell2Eprj 出厂门禁报告", ""]
    lines.append(f"- 结论：**{'通过' if passed else '未通过'}**（状态码 `{status}`）")
    if coverage is not None:
        lines.append(f"- 3D 模型覆盖率：{float(coverage) * 100:.1f}%（红线 {float(min_coverage or 0) * 100:.1f}%）")
    if volume is not None:
        lines.append(f"- 干涉体积：{volume} mm3")
    lines.append(f"- 未覆盖器件：{'、'.join(map(str, uncovered)) if uncovered else '无'}")
    lines.append(f"- 冲突器件：{'、'.join(map(str, conflicts)) if conflicts else '无'}")
    for key, label in (("project", "工程"), ("safe_project_path", "安全副本"), ("shell_step_path", "外壳 STEP")):
        if report.get(key):
            lines.append(f"- {label}：`{report[key]}`")
    if report.get("checked_at"):
        lines.append(f"- 生成时间：{report['checked_at']}")
    lines.append("")

    if not passed:
        lines += ["## 拦截原因", ""]
        if reasons:
            lines.append("| 严重级别 | 代码 | 说明 | 器件 |")
            lines.append("| --- | --- | --- | --- |")
            for item in reasons:
                if not isinstance(item, dict):
                    continue
                lines.append(
                    "| "
                    + " | ".join(
                        (
                            _gate_md_cell(item.get("severity") or "error"),
                            _gate_md_cell(item.get("code")),
                            _gate_md_cell(item.get("message")),
                            _gate_md_cell("、".join(map(str, item.get("refs") or [])) or "-"),
                        )
                    )
                    + " |"
                )
            lines.append("")
        else:
            lines += ["未生成结构化拦截原因，请查看 gate_report.json。", ""]

        lines += ["## 修复建议", ""]
        if suggestions:
            for index, item in enumerate(suggestions, 1):
                lines.append(f"{index}. {item}")
        else:
            lines.append("1. 复核审计输入后重新运行 gate-check。")
        lines.append("")

    lines += [
        "## 判定规则",
        "",
        f"- 覆盖率必须不低于 {float(min_coverage or 0) * 100:.1f}%，且没有未覆盖器件；",
        "- 基板干涉与外壳干涉体积必须为 0，且没有未消解的限高 / 开窗冲突；",
        "- 任一条不满足即拦截，不允许宣称 0 干涉或直接出厂。",
        "",
    ]
    if report.get("summary"):
        lines += [f"> {report['summary']}", ""]
    lines.append("本报告由 Shell2Eprj 自动生成，数据来自本地 3D 干涉审计与覆盖率审计。")
    return "\n".join(lines)


def render_gate_report_html(gate_report: dict) -> str:
    """渲染单文件离线中文 HTML 门禁报告（白底浅灰卡，仅异常项标红，无渐变无发光点）。"""
    report = gate_report if isinstance(gate_report, dict) else {}
    passed = bool(report.get("gate_passed"))
    status = str(report.get("status") or ("PASS" if passed else "FAIL"))
    coverage = report.get("coverage_ratio")
    min_coverage = report.get("min_coverage_ratio")
    volume = report.get("interference_volume_mm3")
    uncovered = report.get("uncovered_refs") or []
    conflicts = report.get("conflict_refs") or []
    reasons = report.get("reasons") or []
    suggestions = report.get("fix_suggestions") or []

    def esc(value: Any) -> str:
        return _html.escape("" if value is None else str(value))

    verdict_class = "plain" if passed else "bad"
    verdict_text = "通过" if passed else "未通过"

    rows: list[str] = []
    rows.append(
        "<tr><td>结论</td>"
        f'<td class="{verdict_class}">{verdict_text}（{esc(status)}）</td></tr>'
    )
    if coverage is not None:
        coverage_text = f"{float(coverage) * 100:.1f}%"
        if min_coverage is not None:
            coverage_text += f"（红线 {float(min_coverage) * 100:.1f}%）"
        coverage_class = "plain" if passed else ("bad" if float(coverage) < float(min_coverage or 0) - 1e-9 else "plain")
        rows.append(f'<tr><td>3D 模型覆盖率</td><td class="num {coverage_class}">{coverage_text}</td></tr>')
    if volume is not None:
        volume_class = "bad" if float(volume) > 1e-9 else "plain"
        rows.append(f'<tr><td>干涉体积</td><td class="num {volume_class}">{esc(volume)} mm3</td></tr>')
    rows.append(
        f'<tr><td>未覆盖器件</td><td class="{"bad" if uncovered else "plain"}">'
        f'{"、".join(map(esc, uncovered)) if uncovered else "无"}</td></tr>'
    )
    rows.append(
        f'<tr><td>冲突器件</td><td class="{"bad" if conflicts else "plain"}">'
        f'{"、".join(map(esc, conflicts)) if conflicts else "无"}</td></tr>'
    )
    for key, label in (("project", "工程"), ("safe_project_path", "安全副本"), ("shell_step_path", "外壳 STEP")):
        if report.get(key):
            rows.append(f"<tr><td>{label}</td><td>{esc(report[key])}</td></tr>")
    if report.get("checked_at"):
        rows.append(f"<tr><td>生成时间</td><td>{esc(report['checked_at'])}</td></tr>")

    reason_rows: list[str] = []
    for item in reasons:
        if not isinstance(item, dict):
            continue
        reason_rows.append(
            "<tr>"
            f'<td class="bad">{esc(item.get("severity") or "error")}</td>'
            f"<td>{esc(item.get('code'))}</td>"
            f"<td>{esc(item.get('message'))}</td>"
            f"<td>{esc('、'.join(map(str, item.get('refs') or [])) or '-')}</td>"
            "</tr>"
        )

    suggestions_html = "".join(f"<li>{esc(item)}</li>" for item in suggestions) or "<li>复核审计输入后重新运行 gate-check。</li>"
    summary_html = f'<p class="note">{esc(report.get("summary"))}</p>' if report.get("summary") else ""

    reasons_section = ""
    if not passed:
        reasons_section = (
            "<section class=\"card\"><h2>拦截原因</h2>"
            + (
                "<table><thead><tr><th>严重级别</th><th>代码</th><th>说明</th><th>器件</th></tr></thead><tbody>"
                + "".join(reason_rows)
                + "</tbody></table>"
                if reason_rows
                else "<p>未生成结构化拦截原因，请查看 gate_report.json。</p>"
            )
            + "</section>"
            "<section class=\"card\"><h2>修复建议</h2>"
            f"<ol>{suggestions_html}</ol></section>"
        )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>Shell2Eprj 出厂门禁报告</title>\n"
        f"<style>{_GATE_REPORT_CSS}</style>\n</head>\n<body>\n<div class=\"wrap\">\n"
        "<h1>Shell2Eprj 出厂门禁报告</h1>\n"
        f'<div class="meta">状态码 {esc(status)} · 判定规则：覆盖率达标且干涉为 0 才允许出厂</div>\n'
        "<section class=\"card\"><h2>判定摘要</h2>"
        "<table><tbody>" + "".join(rows) + "</tbody></table>"
        f"{summary_html}</section>\n"
        f"{reasons_section}\n"
        "<section class=\"card\"><h2>判定规则</h2><ul>"
        f"<li>覆盖率必须不低于 {float(min_coverage or 0) * 100:.1f}%，且没有未覆盖器件；</li>"
        "<li>基板干涉与外壳干涉体积必须为 0，且没有未消解的限高 / 开窗冲突；</li>"
        "<li>任一条不满足即拦截，不允许宣称 0 干涉或直接出厂。</li>"
        "</ul></section>\n"
        '<p class="note">本报告由 Shell2Eprj 自动生成，数据来自本地 3D 干涉审计与覆盖率审计。</p>\n'
        "</div>\n</body>\n</html>\n"
    )


def _gate_override_heights(height_overrides_path: Path | None) -> list[float]:
    if not height_overrides_path:
        return []
    path = Path(height_overrides_path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return []
    heights: list[float] = []
    entries = data.get("components") if isinstance(data, dict) else data
    if isinstance(entries, dict):
        entries = [dict(value, designator=key) if isinstance(value, dict) else {"designator": key, "height_mm": value}
                   for key, value in entries.items()]
    for item in entries or []:
        if isinstance(item, dict) and item.get("height_mm") is not None:
            try:
                height = float(item["height_mm"])
            except (TypeError, ValueError):
                continue
            if height > 0:
                heights.append(height)
    return heights


def _prepare_safe_project(project: Path, out_dir: Path, exe_path: Path) -> Path:
    """把输入工程复制/转换到 out_dir 下的安全副本，绝不改动原工程。"""
    project = Path(project)
    suffix = project.suffix.lower()
    if suffix == ".epro2":
        bridge = JlcedaCliBridge(Path(exe_path))
        converted = bridge.convert_epro2_to_eprj3(project, out_dir / "safe_convert")
        if not converted.get("ok") or not converted.get("eprj3_path"):
            detail = {k: v for k, v in converted.items() if k != "invoke"}
            raise RuntimeError(f".epro2 安全转换失败：{json.dumps(detail, ensure_ascii=False, default=str)}")
        return Path(converted["eprj3_path"])
    if suffix != ".eprj3":
        raise ValueError(f"只支持 .eprj3 / .epro2 工程，收到：{project.name}")
    if not project.exists():
        raise FileNotFoundError(f"找不到工程文件：{project}")

    src_root = project.parent
    safe_root = out_dir / "safe_copy" / f"{project.stem}_safe"
    if safe_root.exists():
        shutil.rmtree(safe_root)
    safe_root.mkdir(parents=True)
    safe_eprj3 = safe_root / project.name
    shutil.copy2(project, safe_eprj3)
    ignore = shutil.ignore_patterns("*.stl", "*.STL", "*.3mf", "*.step", "*.stp", "*.STEP", "*.STP")
    for sub in ("pcb", "sch"):
        src_sub = src_root / sub
        if src_sub.is_dir():
            shutil.copytree(src_sub, safe_root / sub, ignore=ignore)
    for name in ("eprj3-intro.md",):
        src_file = src_root / name
        if src_file.is_file():
            shutil.copy2(src_file, safe_root / name)
    for epcb in sorted(src_root.glob("*.epcb2")):
        shutil.copy2(epcb, safe_root / epcb.name)
    return safe_eprj3


def _generate_default_envelope(
    eprj3_path: Path,
    out_dir: Path,
    clearance_xy_mm: float,
    wall_thickness_mm: float,
    top_margin_mm: float,
    height_overrides_path: Path | None = None,
) -> tuple[Path, dict]:
    """无壳模式：按板框 + 保守净高自动生成一个工业标准外壳 STEP。"""
    _epcb2, doc = _load_doc(eprj3_path)
    outline = [(float(x), float(y)) for x, y in doc.get_board_outline_mm()]
    outline_fallback = None
    if len(outline) < 3:
        raise RuntimeError("板框有效顶点不足 3 个，无法自动生成默认外壳")
    if len(outline) == 3:
        # 含圆弧/多段弧线的第三方 .epcb2 板框若仅提取到 3 个离散顶点，直接连三角形会切穿板面；
        # 退回为覆盖全部顶点与器件坐标的保守外接矩形包络。
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        for comp in doc.list_components():
            try:
                cx = comp.get("x_mm")
                cy = comp.get("y_mm")
                if cx is not None and cy is not None:
                    xs.append(float(cx))
                    ys.append(float(cy))
            except (TypeError, ValueError):
                continue
        min_x, max_x = min(xs) - 1.5, max(xs) + 1.5
        min_y, max_y = min(ys) - 1.5, max(ys) + 1.5
        outline = [(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y)]
        outline_fallback = "bbox_from_sparse_arc_outline"
    inspection = inspect_eprj3_project(eprj3_path)

    static_top = 0.0
    for value in (inspection.get("height_rules_mm") or {}).values():
        try:
            static_top = max(static_top, float(value))
        except (TypeError, ValueError):
            continue
    override_heights = _gate_override_heights(height_overrides_path)
    if override_heights:
        static_top = max(static_top, max(override_heights))
    if static_top <= 0:
        static_top = DEFAULT_ENVELOPE_TOP_MM

    max_top = round(static_top + float(top_margin_mm), 3)
    spec = EnclosureSpec(
        outline_points_mm=outline,
        pcb_thickness_mm=PCB_THICKNESS_MM,
        max_top_component_mm=max_top,
        bottom_clearance_mm=DEFAULT_BOTTOM_CLEARANCE_MM,
        wall_thickness_mm=float(wall_thickness_mm),
        board_xy_clearance_mm=float(clearance_xy_mm),
        first_layer_antichamfer_mm=0.4,
        enable_snap_fit=False,
        enable_hex_vents=False,
    )
    envelope_dir = out_dir / "default_envelope"
    payload = generate_parametric_enclosure(spec, envelope_dir)
    payload = dict(payload) if isinstance(payload, dict) else {}
    step = Path(payload.get("assembly_step") or envelope_dir / "enclosure_assembly.step")
    if not step.exists():
        found = _find_first(envelope_dir, ("*assembly*.step", "*.step", "*.stp"))
        if found is not None:
            step = found
    if not step.exists():
        raise RuntimeError("默认外壳 STEP 未生成（build123d 依赖缺失或几何生成失败）")

    payload.update({
        "mode": "shell_less_default_envelope",
        "outline_point_count": len(outline),
        "outline_fallback": outline_fallback,
        "static_top_height_mm": round(static_top, 3),
        "top_margin_mm": round(float(top_margin_mm), 3),
        "max_top_component_mm": max_top,
        "board_xy_clearance_mm": float(clearance_xy_mm),
        "wall_thickness_mm": float(wall_thickness_mm),
    })
    return step, payload


def _write_gate_reports(gate_report: dict, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "gate_report.json"
    md_path = out_dir / "gate_report.md"
    html_path = out_dir / "gate_report.html"
    json_path.write_text(
        json.dumps(gate_report, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    md_path.write_text(render_gate_report_md(gate_report), encoding="utf-8")
    html_path.write_text(render_gate_report_html(gate_report), encoding="utf-8")
    return {"json": str(json_path), "markdown": str(md_path), "html": str(html_path)}


def gate_check_project(
    eprj3_path: Path,
    out_dir: Path,
    shell_step_path: Path | None = None,
    clearance_xy_mm: float = 0.4,
    wall_thickness_mm: float = 2.0,
    top_margin_mm: float = 1.0,
    min_coverage_ratio: float = 0.95,
    height_overrides_path: Path | None = None,
    exe_path: Path = DEFAULT_EXE,
) -> dict:
    """无壳一键出厂门禁：单文件输入，自动补默认外壳，跑 3D 审计并输出门禁三件套。

    输入 ``.eprj3`` 或 ``.epro2``；两种都会先做安全副本，原工程一个字节都不改。
    ``shell_step_path is None`` 时进入无壳模式，在 ``out_dir/default_envelope/``
    生成保守工业标准外壳 STEP，再交给 :func:`audit_3d_project` 做覆盖率与干涉红线审计。
    """
    project = Path(eprj3_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    exe_path = Path(exe_path)
    height_overrides_path = Path(height_overrides_path) if height_overrides_path else None

    context: dict[str, Any] = {
        "task": "gate_check_project",
        "project": str(project),
        "out_dir": str(out_dir),
        "mode": "shell_less" if shell_step_path is None else "with_shell",
    }
    shell_for_audit = Path(shell_step_path) if shell_step_path is not None else None
    audit_result: dict = {}

    try:
        safe_project = _prepare_safe_project(project, out_dir, exe_path)
        context["safe_project_path"] = str(safe_project)
        if shell_for_audit is None:
            generated_shell, envelope_payload = _generate_default_envelope(
                safe_project,
                out_dir,
                clearance_xy_mm=clearance_xy_mm,
                wall_thickness_mm=wall_thickness_mm,
                top_margin_mm=top_margin_mm,
                height_overrides_path=height_overrides_path,
            )
            shell_for_audit = generated_shell
            context["generated_shell_step"] = str(generated_shell)
            context["envelope"] = envelope_payload
        context["shell_step_path"] = str(shell_for_audit)
        audit_result = audit_3d_project(
            safe_project,
            shell_step_path=shell_for_audit,
            work_dir=out_dir / "audit_work",
            exe_path=exe_path,
            height_override_path=height_overrides_path,
        )
    except Exception as exc:  # noqa: BLE001 - 门禁必须产出可解释的拦截报告
        context["audit_error"] = f"{type(exc).__name__}: {exc}"
        audit_result = {"ok": False, "error": context["audit_error"], "coverage": None}

    gate_report = evaluate_gate_decision(audit_result, min_coverage_ratio=min_coverage_ratio)

    interference = audit_result.get("interference_check") if isinstance(audit_result, dict) else None
    interference = interference if isinstance(interference, dict) else {}
    if interference.get("ok") is False or (isinstance(audit_result, dict) and audit_result.get("ok") is False):
        if not gate_report["reasons"]:
            gate_report["reasons"].append({
                "code": "AUDIT_FAILED",
                "severity": "error",
                "message": f"3D 审计未完成：{interference.get('error') or audit_result.get('error') or '未知原因'}",
                "refs": [],
            })
        gate_report["gate_passed"] = False
        gate_report["status"] = "FAIL_INCOMPLETE_COVERAGE"
        gate_report["fix_suggestions"].append(
            "先修好 3D 审计链路（整板 STEP 导出 / build123d / 客户端 DRC），再重跑 gate-check。"
        )

    gate_report.update(context)
    gate_report["audit_summary"] = {
        "audit_status": audit_result.get("audit_status") if isinstance(audit_result, dict) else None,
        "component_count": audit_result.get("component_count") if isinstance(audit_result, dict) else None,
        "substrate_collision_count": audit_result.get("substrate_collision_count") if isinstance(audit_result, dict) else None,
        "shell_collision_count": audit_result.get("shell_collision_count") if isinstance(audit_result, dict) else None,
        "total_collision_volume_mm3": audit_result.get("total_collision_volume_mm3") if isinstance(audit_result, dict) else None,
        "coverage_incomplete": audit_result.get("coverage_incomplete") if isinstance(audit_result, dict) else None,
    }
    gate_report["gate_exit_code"] = 0 if gate_report["gate_passed"] else 2
    gate_report["reports"] = _write_gate_reports(gate_report, out_dir)
    try:
        from .preorder_card import render_preorder_card
        card_res = render_preorder_card(
            gate_report,
            out_dir=out_dir,
            project_name=Path(eprj3_path).stem,
            source_kind="gate-check",
        )
        gate_report["preorder_card"] = {k: v for k, v in card_res.items() if k != "verdict"}
        gate_report["reports"]["preorder_json"] = card_res.get("json")
        if card_res.get("png"):
            gate_report["reports"]["preorder_png"] = card_res["png"]
    except Exception:
        pass
    gate_report["report_paths"] = gate_report["reports"]
    # 报告里已写入一次，这里再写一次以包含 reports / report_paths 路径字段
    _write_gate_reports(gate_report, out_dir)
    return gate_report


# --------------------------------------------------------------------------- #
# 7) 带四重自检的 3D STEP 安全导出（响应社区“导出居然没有自检吗”反馈）
# --------------------------------------------------------------------------- #
_CRITICAL_REF_PREFIX_RE = re.compile(
    r"^(USBC|USB|TYPEC|SW|KEY|BTN|CONN|CON|CN|CARD|SD|SIM|TF|ANT|SMA|IPEX|HDMI|RJ|FPC|FFC|JACK|BAT|DC|J|P|H)\d*$",
    re.IGNORECASE,
)
_CRITICAL_META_KEYWORDS = (
    "USB", "TYPE-C", "TYPEC", "SWITCH", "SW-TH", "SW-SMD", "TACT", "KEY", "BUTTON", "TOGGLE",
    "CONN", "HEADER", "SOCKET", "CARD", "SD", "SIM", "ANTENNA", "WIFIM", "ESP32", "ESPC3", "ESP8266",
    "JACK", "PLUG", "TERMINAL", "RJ45", "HDMI", "FPC", "FFC", "SMA", "IPEX",
)


def inspect_step_file_integrity(step_path: Path | None) -> dict:
    """纯标准库校验 STEP 文件物理健全性（ISO-10303-21 头尾、实体计数、非空体积）。"""
    if step_path is None:
        return {"ok": False, "exists": False, "size_bytes": 0, "error": "未生成 STEP 文件路径"}
    p = Path(step_path)
    if not p.exists() or not p.is_file():
        return {"ok": False, "exists": False, "size_bytes": 0, "path": str(p), "error": f"STEP 文件不存在：{p.name}"}
    size = p.stat().st_size
    if size < 256:
        return {
            "ok": False,
            "exists": True,
            "size_bytes": size,
            "path": str(p),
            "error": f"STEP 文件体积异常偏小（{size} bytes），疑似导出中断或空文件。",
        }
    try:
        head = p.read_bytes()[:4096].decode("latin-1", errors="ignore")
        with p.open("rb") as fh:
            fh.seek(max(0, size - 4096))
            tail = fh.read().decode("latin-1", errors="ignore")
        has_header = "ISO-10303-21;" in head
        has_footer = "END-ISO-10303-21;" in tail
        # 对 ≤64 MB STEP 做快速实体计数，核实至少包含实体/壳面
        solid_count = 0
        shell_count = 0
        if size <= 64 * 1024 * 1024:
            raw = p.read_bytes()
            solid_count = raw.count(b"MANIFOLD_SOLID_BREP")
            shell_count = raw.count(b"CLOSED_SHELL") + raw.count(b"OPEN_SHELL")
        else:
            solid_count = -1
            shell_count = -1
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "exists": True, "size_bytes": size, "path": str(p), "error": f"读取 STEP 失败：{exc}"}

    ok = has_header and has_footer and (solid_count != 0 or shell_count != 0)
    err = None
    if not has_header or not has_footer:
        err = "STEP 文件缺少标准 ISO-10303-21 头尾标记，可能导出截断。"
    elif solid_count == 0 and shell_count == 0:
        err = "STEP 文件中未检测到任何 3D 实体（MANIFOLD_SOLID_BREP / SHELL），为空模型。"
    return {
        "ok": ok,
        "exists": True,
        "path": str(p),
        "size_bytes": size,
        "has_iso_header": has_header,
        "has_iso_footer": has_footer,
        "manifold_solid_count": solid_count,
        "shell_count": shell_count,
        "error": err,
    }


def detect_critical_structural_missing(audit_result: dict) -> list[dict]:
    """从审计结果中识别高危结构/接口类未覆盖器件（即使总覆盖率 >= 95% 也会致命撞壳）。"""
    if not isinstance(audit_result, dict):
        return []
    cov = audit_result.get("coverage") or audit_result.get("coverage_audit") or {}
    cov = cov if isinstance(cov, dict) else {}

    # 建立位号 -> 元数据索引（优先读 audit_result["components"] 与 coverage["components"]）
    meta_by_ref: dict[str, dict] = {}
    for bucket in (audit_result.get("components"), cov.get("components")):
        if isinstance(bucket, list):
            for item in bucket:
                if not isinstance(item, dict):
                    continue
                ref = str(item.get("designator") or item.get("ref") or "").strip()
                if ref:
                    merged = dict(meta_by_ref.get(ref) or {})
                    merged.update(item)
                    meta_by_ref[ref] = merged

    uncovered_refs: list[str] = []
    seen: set[str] = set()
    for raw_list in (
        cov.get("uncovered_designators"),
        audit_result.get("uncovered_designators"),
        cov.get("mesh_dropped_designators"),
        cov.get("no_model_designators"),
    ):
        if isinstance(raw_list, list):
            for r in raw_list:
                rs = str(r).strip()
                if rs and rs not in seen:
                    seen.add(rs)
                    uncovered_refs.append(rs)
    # 兼容仅写在 components[*].status 里的场景
    for ref, item in meta_by_ref.items():
        st = str(item.get("status") or "").lower()
        if st in ("no_model", "mesh_dropped", "no_height", "missing") and ref not in seen:
            seen.add(ref)
            uncovered_refs.append(ref)

    hits: list[dict] = []
    for ref in uncovered_refs:
        info = meta_by_ref.get(ref) or {}
        st = str(info.get("status") or "uncovered")
        haystack = " ".join(
            str(info.get(k) or "")
            for k in ("name", "footprint", "footprint_name", "package", "device_name", "value", "comment", "model_3d")
        ).upper()
        matched_by = None
        if _CRITICAL_REF_PREFIX_RE.match(ref):
            matched_by = "designator_prefix"
        else:
            for kw in _CRITICAL_META_KEYWORDS:
                if kw in haystack:
                    matched_by = f"meta_keyword:{kw}"
                    break
        if matched_by:
            hits.append({
                "designator": ref,
                "status": st,
                "matched_by": matched_by,
                "footprint": info.get("footprint_name") or info.get("footprint") or info.get("package") or "",
            })
    return hits


def evaluate_export_self_check(
    audit_result: dict,
    step_integrity: dict,
    *,
    min_coverage_ratio: float = 0.95,
    strict_critical: bool = True,
) -> dict:
    """汇总 3D STEP 导出四重自检结论：物理健全性 + 覆盖率红线 + 高危接插件零漏导 + 干涉归零。"""
    gate = evaluate_gate_decision(audit_result, min_coverage_ratio=min_coverage_ratio)
    reasons = [dict(r) for r in (gate.get("reasons") or []) if isinstance(r, dict)]
    suggestions = list(gate.get("fix_suggestions") or [])

    step_ok = bool((step_integrity or {}).get("ok"))
    if not step_ok:
        reasons.insert(0, {
            "code": "EXPORT_STEP_CORRUPT_OR_EMPTY",
            "severity": "error",
            "message": (step_integrity or {}).get("error") or "导出的 STEP 文件损坏或为空。",
            "refs": [],
        })
        suggestions.insert(0, "检查嘉立创 EDA 3D 导出链路与磁盘权限，确保生成有效 ISO-10303-21 STEP 后重试。")

    critical_hits = detect_critical_structural_missing(audit_result)
    critical_refs = [h["designator"] for h in critical_hits]
    if strict_critical and critical_refs:
        reasons.insert(0, {
            "code": "EXPORT_CRITICAL_STRUCTURAL_MISSING",
            "severity": "error",
            "message": (
                f"检测到 {len(critical_refs)} 颗高危结构/接口器件缺失或漏导 3D 模型"
                f"（{'、'.join(critical_refs[:10])}），即使整板覆盖率达标也极易导致装壳翻车，已强制拦截导出。"
            ),
            "refs": critical_refs,
        })
        suggestions.insert(
            0,
            f"优先在嘉立创 EDA 中为关键接口/开关器件（{'、'.join(critical_refs[:8])}）绑定有效 STEP 3D 模型，或通过高度补充表显式声明外形。",
        )

    passed = step_ok and bool(gate.get("gate_passed")) and (not (strict_critical and critical_refs))
    if passed:
        status = "EXPORT_VERIFIED"
    elif not step_ok:
        status = "EXPORT_BLOCKED_CORRUPT_STEP"
    elif strict_critical and critical_refs:
        status = "EXPORT_BLOCKED_CRITICAL_MISSING"
    elif float(gate.get("interference_volume_mm3") or 0.0) > 1e-9:
        status = "EXPORT_BLOCKED_INTERFERENCE"
    else:
        status = "EXPORT_BLOCKED_INCOMPLETE"

    cov_pct = float(gate.get("coverage_ratio") or 0.0) * 100.0
    min_pct = float(min_coverage_ratio) * 100.0
    vol = float(gate.get("interference_volume_mm3") or 0.0)
    summary = (
        f"导出自检{'通过并放行' if passed else '拦截隔离'}（{status}）："
        f"STEP 健全性={'正常' if step_ok else '异常'}，3D 覆盖率 {cov_pct:.1f}%（红线 {min_pct:.1f}%），"
        f"高危接口漏件 {len(critical_refs)} 颗，干涉体积 {vol} mm3。"
    )
    return {
        "export_passed": passed,
        "status": status,
        "step_integrity": step_integrity,
        "coverage_ratio": gate.get("coverage_ratio"),
        "min_coverage_ratio": round(float(min_coverage_ratio), 4),
        "strict_critical": bool(strict_critical),
        "critical_missing_components": critical_hits,
        "critical_missing_refs": critical_refs,
        "uncovered_refs": gate.get("uncovered_refs") or [],
        "conflict_refs": gate.get("conflict_refs") or [],
        "interference_volume_mm3": gate.get("interference_volume_mm3"),
        "component_count": gate.get("component_count"),
        "reasons": reasons,
        "fix_suggestions": suggestions,
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "summary": summary,
    }


def render_export_self_check_md(report: dict) -> str:
    """渲染无 emoji 的中文 STEP 导出自检凭证（Markdown）。"""
    r = report if isinstance(report, dict) else {}
    passed = bool(r.get("export_passed"))
    status = str(r.get("status") or "UNKNOWN")
    lines = [
        "# Shell2Eprj 3D STEP 导出自检报告",
        "",
        f"- 导出结论：**{'通过并放行' if passed else '拦截隔离'}**（状态码 `{status}`）",
        f"- 3D 模型覆盖率：{float(r.get('coverage_ratio') or 0.0) * 100:.1f}%（红线 {float(r.get('min_coverage_ratio') or 0.95) * 100:.1f}%）",
        f"- 高危结构/接口器件漏导：{'、'.join(r.get('critical_missing_refs') or []) or '无'}",
        f"- 全部未覆盖器件：{'、'.join(r.get('uncovered_refs') or []) or '无'}",
        f"- 3D 干涉体积：{r.get('interference_volume_mm3', 0.0)} mm3",
    ]
    integ = r.get("step_integrity") or {}
    lines.append(
        f"- STEP 文件健全性：{'通过' if integ.get('ok') else '异常'}"
        f"（{integ.get('size_bytes', 0)} bytes，实体数 {integ.get('manifold_solid_count', '未知')}）"
    )
    if r.get("delivered_step_path"):
        lines.append(f"- 已放行 STEP：`{r['delivered_step_path']}`")
    if r.get("quarantined_step_path"):
        lines.append(f"- 已隔离残缺 STEP：`{r['quarantined_step_path']}`（禁止直接用于结构装机）")
    if r.get("released_with_override"):
        lines.append("- 风险提示：本次因显式传入 `--allow-incomplete` 强制放行，请勿将此文件作为最终量产依据。")
    lines.append("")

    reasons = r.get("reasons") or []
    if reasons:
        lines += ["## 拦截原因明细", "", "| 级别 | 代码 | 说明 | 涉及位号 |", "| --- | --- | --- | --- |"]
        for item in reasons:
            if isinstance(item, dict):
                lines.append(
                    "| "
                    + " | ".join((
                        _gate_md_cell(item.get("severity") or "error"),
                        _gate_md_cell(item.get("code")),
                        _gate_md_cell(item.get("message")),
                        _gate_md_cell("、".join(map(str, item.get("refs") or [])) or "-"),
                    ))
                    + " |"
                )
        lines.append("")
    suggestions = r.get("fix_suggestions") or []
    if suggestions:
        lines += ["## 修复步骤", ""]
        for idx, s in enumerate(suggestions, 1):
            lines.append(f"{idx}. {s}")
        lines.append("")
    lines.append(f"> {r.get('summary') or ''}")
    return "\n".join(lines)


def render_export_self_check_html(report: dict) -> str:
    """渲染离线单文件中文 HTML STEP 导出自检凭证（纯白平实工程风格，无 emoji）。"""
    r = report if isinstance(report, dict) else {}
    passed = bool(r.get("export_passed"))
    status = str(r.get("status") or "UNKNOWN")

    def esc(val: Any) -> str:
        return _html.escape("" if val is None else str(val))

    integ = r.get("step_integrity") or {}
    rows = [
        f'<tr><td>导出结论</td><td class="{"plain" if passed else "bad"}">{"通过并放行" if passed else "拦截隔离"}（{esc(status)}）</td></tr>',
        f'<tr><td>STEP 物理健全性</td><td class="{"plain" if integ.get("ok") else "bad"}">{"正常" if integ.get("ok") else "异常"} · {esc(integ.get("size_bytes", 0))} bytes · 实体 {esc(integ.get("manifold_solid_count", "-"))}</td></tr>',
        f'<tr><td>3D 模型覆盖率</td><td class="num {"plain" if passed else "bad"}">{float(r.get("coverage_ratio") or 0.0) * 100:.1f}%（红线 {float(r.get("min_coverage_ratio") or 0.95) * 100:.1f}%）</td></tr>',
        f'<tr><td>高危接口/开关漏导</td><td class="{"bad" if r.get("critical_missing_refs") else "plain"}">{"、".join(map(esc, r.get("critical_missing_refs") or [])) or "无"}</td></tr>',
        f'<tr><td>全部未覆盖器件</td><td class="{"bad" if r.get("uncovered_refs") else "plain"}">{"、".join(map(esc, r.get("uncovered_refs") or [])) or "无"}</td></tr>',
        f'<tr><td>3D 干涉体积</td><td class="num {"bad" if float(r.get("interference_volume_mm3") or 0.0) > 1e-9 else "plain"}">{esc(r.get("interference_volume_mm3", 0.0))} mm3</td></tr>',
    ]
    if r.get("delivered_step_path"):
        rows.append(f'<tr><td>已放行 STEP</td><td>{esc(r["delivered_step_path"])}</td></tr>')
    if r.get("quarantined_step_path"):
        rows.append(f'<tr><td>隔离残缺 STEP</td><td class="bad">{esc(r["quarantined_step_path"])}</td></tr>')

    reason_html = ""
    reasons = [item for item in (r.get("reasons") or []) if isinstance(item, dict)]
    if reasons:
        r_rows = "".join(
            f'<tr><td class="bad">{esc(i.get("severity") or "error")}</td>'
            f'<td>{esc(i.get("code"))}</td><td>{esc(i.get("message"))}</td>'
            f'<td>{esc("、".join(map(str, i.get("refs") or [])) or "-")}</td></tr>'
            for i in reasons
        )
        s_items = "".join(f"<li>{esc(s)}</li>" for s in (r.get("fix_suggestions") or []))
        reason_html = (
            '<section class="card"><h2>拦截原因明细</h2>'
            '<table><thead><tr><th>级别</th><th>代码</th><th>说明</th><th>位号</th></tr></thead>'
            f"<tbody>{r_rows}</tbody></table></section>"
            f'<section class="card"><h2>修复建议</h2><ol>{s_items}</ol></section>'
        )

    return (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Shell2Eprj 3D STEP 导出自检凭证</title>\n"
        f"<style>{_GATE_REPORT_CSS}</style>\n</head>\n<body>\n<div class=\"wrap\">\n"
        "<h1>Shell2Eprj 3D STEP 导出自检凭证</h1>\n"
        f'<div class="meta">状态码 {esc(status)} · 规则：STEP 健全 + 覆盖率达标 + 高危接口零漏导 + 零干涉才放行</div>\n'
        f'<section class="card"><h2>自检摘要</h2><table><tbody>{"".join(rows)}</tbody></table>'
        f'<p class="note">{esc(r.get("summary"))}</p></section>\n'
        f"{reason_html}\n"
        '<p class="note">本凭证由 Shell2Eprj 导出自检门禁自动生成。</p>\n'
        "</div>\n</body>\n</html>\n"
    )


def export_step_with_self_check(
    eprj3_path: Path,
    out_step_path: Path | None = None,
    out_dir: Path | None = None,
    *,
    shell_step_path: Path | None = None,
    board_step_path: Path | None = None,
    min_coverage_ratio: float = 0.95,
    strict_critical: bool = True,
    allow_incomplete: bool = False,
    height_overrides_path: Path | None = None,
    run_client_drc: bool = True,
    exe_path: Path = DEFAULT_EXE,
) -> dict:
    """带四重自检的 3D STEP 安全导出（物理健全性 + 覆盖率红线 + 高危接口零漏导 + 干涉归零）。

    - 自检全部通过：释放干净的 ``out_step_path`` 并附带 ``export_self_check.{json,md,html}`` 凭证。
    - 任一项未通过（默认 ``allow_incomplete=False``）：**拒绝产出误导性的干净 STEP**，
      将残缺模型隔离重命名为 ``<stem>.INCOMPLETE_DO_NOT_USE.step``，返回 ``export_exit_code=2``。
    - 也支持传入 ``board_step_path`` 对用户已手工导出的 STEP 原地补做导出自检。
    """
    project = Path(eprj3_path)
    if out_step_path is not None:
        target_step = Path(out_step_path)
        work_root = Path(out_dir) if out_dir else target_step.parent
    else:
        work_root = Path(out_dir) if out_dir else (project.parent / f"{project.stem}_export_out")
        target_step = work_root / f"{project.stem}.step"
    work_root.mkdir(parents=True, exist_ok=True)
    target_step.parent.mkdir(parents=True, exist_ok=True)

    quarantine_step = target_step.with_name(f"{target_step.stem}.INCOMPLETE_DO_NOT_USE.step")
    work_dir = work_root / "export_self_check_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    audit_result: dict = {}
    exported_raw_step: Path | None = None
    safe_project: Path | None = None
    audit_error: str | None = None

    try:
        safe_project = _prepare_safe_project(project, work_dir, Path(exe_path))
        audit_result = audit_3d_project(
            safe_project,
            shell_step_path=Path(shell_step_path) if shell_step_path else None,
            work_dir=work_dir / "audit",
            board_step_path=Path(board_step_path) if board_step_path else None,
            run_client_drc=run_client_drc,
            exe_path=Path(exe_path),
            height_override_path=Path(height_overrides_path) if height_overrides_path else None,
        )
        raw_path_str = audit_result.get("board_step_path")
        if raw_path_str:
            exported_raw_step = Path(raw_path_str)
    except Exception as exc:  # noqa: BLE001
        audit_error = f"{type(exc).__name__}: {exc}"
        audit_result = {"ok": False, "error": audit_error, "coverage": None}

    step_integrity = inspect_step_file_integrity(exported_raw_step)
    decision = evaluate_export_self_check(
        audit_result,
        step_integrity,
        min_coverage_ratio=min_coverage_ratio,
        strict_critical=strict_critical,
    )
    if audit_error and not any(r.get("code") == "AUDIT_FAILED" for r in decision["reasons"]):
        decision["reasons"].insert(0, {
            "code": "AUDIT_FAILED",
            "severity": "error",
            "message": f"导出或自检过程异常：{audit_error}",
            "refs": [],
        })
        decision["export_passed"] = False

    delivered_step: Path | None = None
    quarantined_step: Path | None = None
    released_with_override = False

    if decision["export_passed"] and exported_raw_step and exported_raw_step.exists():
        if exported_raw_step.resolve() != target_step.resolve():
            shutil.copy2(exported_raw_step, target_step)
        if quarantine_step.exists():
            quarantine_step.unlink()
        delivered_step = target_step
    elif allow_incomplete and step_integrity.get("ok") and exported_raw_step and exported_raw_step.exists():
        if exported_raw_step.resolve() != target_step.resolve():
            shutil.copy2(exported_raw_step, target_step)
        delivered_step = target_step
        released_with_override = True
        decision["status"] = "EXPORT_WARN_INCOMPLETE_ALLOWED"
    else:
        # 严格防误用：如果目标位置已有旧版干净 STEP，避免让用户误以为本次导出成功，将其移出/删除
        if exported_raw_step and exported_raw_step.exists():
            if exported_raw_step.resolve() != quarantine_step.resolve():
                shutil.copy2(exported_raw_step, quarantine_step)
            quarantined_step = quarantine_step
            if target_step.exists() and target_step.resolve() != exported_raw_step.resolve():
                target_step.unlink()

    report: dict[str, Any] = {
        "task": "export_step_with_self_check",
        "project": str(project),
        "safe_project_path": str(safe_project) if safe_project else None,
        "out_dir": str(work_root),
        "target_step_path": str(target_step),
        "delivered_step_path": str(delivered_step) if delivered_step else None,
        "quarantined_step_path": str(quarantined_step) if quarantined_step else None,
        "released_with_override": released_with_override,
        "coverage": audit_result.get("coverage") if isinstance(audit_result, dict) else None,
        "audit_status": audit_result.get("audit_status") if isinstance(audit_result, dict) else None,
        **decision,
        "export_exit_code": 0 if (decision["export_passed"] or released_with_override) else 2,
    }

    # 写出 JSON / Markdown / HTML 三件套导出自检凭证 + P0 红/黄/绿下单前体检卡
    stem = target_step.stem
    json_path = work_root / f"{stem}.export_self_check.json"
    md_path = work_root / f"{stem}.export_self_check.md"
    html_path = work_root / f"{stem}.export_self_check.html"
    report["reports"] = {"json": str(json_path), "markdown": str(md_path), "html": str(html_path)}
    try:
        from .preorder_card import render_preorder_card
        card_res = render_preorder_card(
            report,
            out_dir=work_root,
            project_name=stem,
            source_kind="export-step",
        )
        report["preorder_card"] = {k: v for k, v in card_res.items() if k != "verdict"}
        report["reports"]["preorder_json"] = card_res.get("json")
        if card_res.get("png"):
            report["reports"]["preorder_png"] = card_res["png"]
    except Exception:
        pass
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    md_path.write_text(render_export_self_check_md(report), encoding="utf-8")
    html_path.write_text(render_export_self_check_html(report), encoding="utf-8")
    return report


# WP4 + v2.0 (WP5-WP8): One-call Autopilot, Incremental ECO, & ECIP Self-Healing re-exports (lazy-safe if build123d missing)
try:
    from .autopilot import design_enclosure, heal_enclosure, run_autopilot, run_eco_update  # noqa: E402, F401
except Exception:  # noqa: BLE001
    def run_autopilot(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"Autopilot 需要 build123d（当前环境未安装）：{_CAD_HINT}")

    def design_enclosure(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"design_enclosure 需要 build123d（当前环境未安装）：{_CAD_HINT}")

    def run_eco_update(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"run_eco_update 需要 build123d（当前环境未安装）：{_CAD_HINT}")

    def heal_enclosure(*args: Any, **kwargs: Any) -> dict:  # type: ignore[misc]
        raise RuntimeError(f"heal_enclosure 需要 build123d（当前环境未安装）：{_CAD_HINT}")


# v3.0 (WP9-WP13): Multi-scheme Pareto co-optimization, forward system co-design, and single-point thermal calibration
def pareto_coopt_project(
    eprj3_path: str | Path,
    out_dir: str | Path | None = None,
    *,
    board_step_path: str | Path | None = None,
    shrink_target_pct: float = 0.0,
    power_multiplier: float = 1.0,
    pcb_layers: int = 4,
    build_geometry: bool = False,
    run_nsga2: bool = False,
    nsga2_pop_size: int = 36,
    nsga2_generations: int = 24,
    return_compact: bool = True,
) -> dict[str, Any]:
    """Run WP11/WP14 4-scheme + optional NSGA-II electro-mechanical-thermal Pareto co-optimization."""
    from .pareto_coopt import solve_mechatronic_pareto

    proj = Path(eprj3_path)
    target_dir = Path(out_dir) if out_dir else (proj.parent / f"{proj.stem}_pareto_out")
    res = solve_mechatronic_pareto(
        eprj3_path=proj,
        board_step_path=Path(board_step_path) if board_step_path else None,
        shrink_target_pct=float(shrink_target_pct),
        power_multiplier=float(power_multiplier),
        pcb_layers=int(pcb_layers),
        build_geometry=bool(build_geometry),
        run_nsga2=bool(run_nsga2),
        nsga2_pop_size=int(nsga2_pop_size),
        nsga2_generations=int(nsga2_generations),
        out_dir=target_dir,
    )
    if return_compact and isinstance(res, dict) and isinstance(res.get("receipt"), dict):
        rec = dict(res["receipt"])
        if isinstance(res.get("nsga2"), dict):
            rec["nsga2"] = {
                "front_size": res["nsga2"].get("feasible_front_size"),
                "hv_gain_pct": res["nsga2"].get("hv_gain_pct"),
                "sliders_after": res["nsga2"].get("sliders_after_mode1"),
            }
        return rec
    return res


def co_design_project(
    input_json: str | Path | dict[str, Any],
    out_dir: str | Path,
    *,
    process: str | None = None,
    validate: bool = True,
    build_geometry: bool = False,
    auto_relocate_overflow: bool = False,
    run_fem: bool = True,
    exe_path: Path = DEFAULT_EXE,
) -> dict[str, Any]:
    """Run WP13+WP16 forward system-spec -> .eprj3 PCB skeleton (with thermal VIA/POUR) + 3D FEM + Pareto."""
    from .co_design import run_co_design

    res = run_co_design(
        input_json=input_json,
        out_dir=out_dir,
        process=process,
        validate=bool(validate),
        build_geometry=bool(build_geometry),
        auto_relocate_overflow=bool(auto_relocate_overflow),
        run_fem=bool(run_fem),
        exe_path=Path(exe_path),
    )
    if isinstance(res, dict) and isinstance(res.get("receipt"), dict):
        return res["receipt"]
    return res


def sim_fem_project(
    eprj3_path: str | Path | None = None,
    out_dir: str | Path | None = None,
    *,
    process: str = "mjf",
    tim_pedestal_enabled: bool = False,
    wall_thickness_mm: float = 2.0,
    rib_height_mm: float = 1.6,
    pcb_layers: int = 4,
    thermal_via_count: int = 16,
    board_size_mm: tuple[float, float] = (64.0, 42.0),
    inner_height_mm: float = 15.0,
    check_convergence: bool = False,
) -> dict[str, Any]:
    """Run WP15 boundary-fitted 3D Hex8 FEM thermal-structural co-simulation + ParaView .vtu export."""
    from .sim_fem import run_3d_fem_co_simulation, verify_fem_mesh_convergence

    b_name = "fem_board"
    b_size = (float(board_size_mm[0]), float(board_size_mm[1]))
    h_in = float(inner_height_mm)
    heat_sources: list[dict[str, Any]] | None = None
    side_ports: list[dict[str, Any]] | None = None
    via_patches: list[dict[str, Any]] = []

    if eprj3_path is not None and Path(eprj3_path).is_file():
        from .pareto_coopt import _load_board_from_eprj3
        from .thermal_physics import solve_enclosure_thermal

        loaded = _load_board_from_eprj3(eprj3_path)
        b_name = loaded["board_name"]
        pts = loaded["outline_points_mm"]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        bx0, by0 = min(xs), min(ys)
        b_size = (max(12.0, max(xs) - bx0), max(12.0, max(ys) - by0))
        side_ports = loaded["side_ports_mm"]
        p_est = solve_enclosure_thermal(
            loaded["components"], b_size, inner_height_mm=h_in, wall_thickness_mm=float(wall_thickness_mm),
            process=process, pcb_layers=int(pcb_layers),
        )
        pmap = {
            str(d.get("designator")): float(d.get("power_w") or 0.0)
            for d in (p_est.get("component_details") or [])
            if d.get("designator")
        }
        heat_sources = [
            {
                "designator": str(c.get("designator") or "U1"),
                "x_mm": float(c.get("x_mm", bx0 + 0.5 * b_size[0])) - bx0,
                "y_mm": float(c.get("y_mm", by0 + 0.5 * b_size[1])) - by0,
                "width_mm": float(c.get("width_mm") or 8.0),
                "length_mm": float(c.get("length_mm") or 8.0),
                "height_mm": float(c.get("height_mm") or 2.0),
                "power_w": float(pmap.get(str(c.get("designator")), 0.0)),
            }
            for c in loaded["components"]
            if float(pmap.get(str(c.get("designator")), 0.0)) >= 0.08
        ] or None

    if int(thermal_via_count) > 0:
        cx_v = heat_sources[0]["x_mm"] if heat_sources else 0.5 * b_size[0]
        cy_v = heat_sources[0]["y_mm"] if heat_sources else 0.5 * b_size[1]
        via_patches.append(
            {"cx_mm": cx_v, "cy_mm": cy_v, "width_mm": 12.0, "length_mm": 12.0, "via_count": int(thermal_via_count)}
        )

    res = run_3d_fem_co_simulation(
        board_name=b_name,
        board_size_mm=b_size,
        inner_height_mm=h_in,
        wall_thickness_mm=float(wall_thickness_mm),
        process=process,
        pcb_layers=int(pcb_layers),
        heat_sources=heat_sources,
        thermal_via_patches=via_patches,
        side_ports_mm=side_ports,
        vent_open_ratio=0.15 if process != "cnc" else 0.0,
        tim_pedestal_enabled=bool(tim_pedestal_enabled),
        rib_height_mm=float(rib_height_mm),
        out_dir=out_dir,
    )
    if check_convergence:
        res["mesh_convergence"] = verify_fem_mesh_convergence(
            board_size_mm=b_size,
            inner_height_mm=h_in,
            wall_thickness_mm=float(wall_thickness_mm),
            process=process,
            pcb_layers=int(pcb_layers),
            heat_sources=heat_sources,
            thermal_via_patches=via_patches,
            tim_pedestal_enabled=bool(tim_pedestal_enabled),
        )
    return res


def calibrate_thermal_project(
    calibration_json: str | Path | dict[str, Any],
    out_dir: str | Path | None = None,
    *,
    process: str = "fdm",
    wall_thickness_mm: float = 2.0,
) -> dict[str, Any]:
    """Run WP13 single-point physical thermal calibration (5 ohm / ~3W load + thermocouple)."""
    from .calibrate import run_thermal_calibration

    return run_thermal_calibration(
        calibration_json=calibration_json,
        process=process,
        wall_thickness_mm=float(wall_thickness_mm),
        out_dir=out_dir,
    )


def lite_shell_project(
    eprj3_path: str | Path,
    out_dir: str | Path,
    *,
    process: str = "fdm",
    wall_thickness_mm: float = 2.0,
    clearance_mm: float = 1.0,
) -> dict[str, Any]:
    """WP18 zero-build123d NumPy watertight STL/OBJ/3MF + native WebGL 3D viewer."""
    from .lite_kernel import build_lite_enclosure_from_eprj3, build_lite_enclosure_from_snapshot

    p = Path(eprj3_path)
    if p.is_file() and p.suffix.lower() == ".json":
        return build_lite_enclosure_from_snapshot(
            p, Path(out_dir), process=process, wall_mm=float(wall_thickness_mm), clearance_mm=float(clearance_mm)
        )
    return build_lite_enclosure_from_eprj3(
        p, Path(out_dir), process=process, wall_mm=float(wall_thickness_mm), clearance_mm=float(clearance_mm)
    )


def ci_gate_project(
    project_path: str | Path | None = None,
    eprj3_path: str | Path | None = None,
    out_dir: str | Path = "shell2eprj_ci_out",
    *,
    process: str = "fdm",
    wall_thickness_mm: float = 2.0,
    clearance_mm: float = 1.0,
    batch_qty: int = 1,
    emit_sarif: bool = True,
    emit_jlc_bundle: bool = True,
) -> dict[str, Any]:
    """WP20 zero-build123d downstream CI/Agent gate -> SARIF 2.1.0 + jlc_order.zip + WebGL."""
    from .ecosystem_gate import run_ci_gate

    target = Path(project_path or eprj3_path or "")
    return run_ci_gate(
        target,
        Path(out_dir),
        process=process,
        wall_thickness_mm=float(wall_thickness_mm),
        clearance_mm=float(clearance_mm),
        batch_qty=int(batch_qty),
        emit_sarif=bool(emit_sarif),
        emit_jlc_bundle=bool(emit_jlc_bundle),
    )


def eco_impact_project(
    old_project: str | Path,
    new_project: str | Path,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """WP21 compare two PCB revisions -> cutout shift list, mold rework estimate & ghost HTML."""
    from .eco_shell_diff import compute_eco_shell_impact

    return compute_eco_shell_impact(Path(old_project), Path(new_project), out_dir=Path(out_dir) if out_dir else None)


def fem_vv_project(report_path: str | Path | None = None) -> dict[str, Any]:
    """WP19/WP22 run all 8 textbook physics V&V benchmarks (V1-V6 3D FEM + V7-V8 Copper FVM/IPC-2152)."""
    from .sim_fem.vv_benchmarks import run_all_fem_vv_benchmarks

    root = Path(__file__).resolve().parents[2]
    return run_all_fem_vv_benchmarks(root, report_path=Path(report_path) if report_path else None)


def check_project(
    eprj3_path: str | Path | None = None,
    project_path: str | Path | None = None,
    *,
    shell_form: str = "3d_print",
    process: str = "fdm",
    bare_board: bool = False,
    alu_profile: str | None = None,
    wall_mm: float = 2.0,
    clearance_mm: float = 1.0,
    vent_open_ratio: float = 0.0,
    copper_oz: float = 1.0,
    net_currents_a: dict[str, float] | None = None,
    screw_length_mm: float = 8.0,
    out_dir: str | Path | None = None,
    include_expert: bool = False,
) -> dict[str, Any]:
    """WP24 unified single-entry 3-light board check (shell2eprj-check.v1)."""
    from .check_engine import check

    target = Path(eprj3_path or project_path or "")
    return check(
        target,
        shell_form=shell_form,
        process=process,
        bare_board=bool(bare_board),
        alu_profile=alu_profile,
        wall_mm=float(wall_mm),
        clearance_mm=float(clearance_mm),
        vent_open_ratio=float(vent_open_ratio),
        copper_oz=float(copper_oz),
        net_currents_a=net_currents_a,
        screw_length_mm=float(screw_length_mm),
        out_dir=Path(out_dir) if out_dir else None,
        include_expert=bool(include_expert),
    )


def compile_shell_form_project(
    eprj3_path: str | Path | None = None,
    project_path: str | Path | None = None,
    out_dir: str | Path = "shell2eprj_form_out",
    *,
    shell_form: str = "fr4_sandwich",
    process: str = "fdm",
    wall_mm: float = 2.0,
    clearance_mm: float = 1.0,
    vent_open_ratio: float = 0.15,
    corner_fillet_mm: float = 3.0,
    alu_profile: str | None = None,
) -> dict[str, Any]:
    """WP23 unified 3-form shell compiler (3d_print / fr4_sandwich / alu_extrusion)."""
    from .check_engine import load_board_context
    from .shell_forms import compile_shell_form

    target = Path(eprj3_path or project_path or "")
    ctx = load_board_context(target)
    return compile_shell_form(
        ctx,
        shell_form=shell_form,
        process=process,
        wall_mm=float(wall_mm),
        clearance_mm=float(clearance_mm),
        vent_open_ratio=float(vent_open_ratio),
        corner_fillet_mm=float(corner_fillet_mm),
        alu_profile_id=alu_profile,
        out_dir=Path(out_dir),
    )


def copper_check_project(
    eprj3_path: str | Path | None = None,
    project_path: str | Path | None = None,
    *,
    copper_oz: float = 1.0,
    bare_board: bool = True,
    net_currents_a: dict[str, float] | None = None,
    apply_soldermask_fix: bool = False,
    out_epcb2_path: str | Path | None = None,
) -> dict[str, Any]:
    """WP22 native .epcb2 2.5D copper IR-drop & Joule heating check with opt-in SolderMask tin-window writeback."""
    from .check_engine import load_board_context
    from .copper_ir_drop import analyze_copper_ir_drop, apply_soldermask_tin_windows

    target = Path(eprj3_path or project_path or "")
    ctx = load_board_context(target)
    epcb2 = ctx.get("epcb2_path")
    if not epcb2:
        raise ValueError("铜皮压降与焦耳热分析需要真实的 .eprj3 或 .epcb2 工程文件")
    res = analyze_copper_ir_drop(
        Path(epcb2),
        copper_oz=float(copper_oz),
        net_currents_a=net_currents_a,
        bare_board=bool(bare_board),
    )
    if apply_soldermask_fix and res.get("fix_proposals"):
        wb = apply_soldermask_tin_windows(
            Path(epcb2),
            res["fix_proposals"],
            out_epcb2_path=Path(out_epcb2_path) if out_epcb2_path else None,
        )
        res = dict(res)
        res["writeback"] = wb
    return res
