"""P0 下单前体检红/黄/绿 PNG + JSON 诊断卡生成器（零依赖可选 Pillow，去 AI 塑料味工业规格表风格）。"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


def _safe_stem(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s]+', "_", str(name or "project").strip()).strip("_.")
    return cleaned or "project"


def _to_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _to_int(val: Any, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def build_preorder_verdict(
    report: dict[str, Any],
    project_name: str = "",
    source_kind: str = "gate-check",
) -> dict[str, Any]:
    """把 gate-check / export-step / audit-3d / 精简复验 JSON 归一化为红/黄/绿下单前体检结构。"""
    raw = report if isinstance(report, dict) else {}
    proj = project_name.strip()
    if not proj:
        for key in ("project_name", "project", "eprj3_path"):
            v = raw.get(key)
            if v:
                proj = Path(str(v)).stem
                break
    proj = proj or "unnamed_board"

    # 1) 兼容提取覆盖率字段
    cov = raw.get("coverage") if isinstance(raw.get("coverage"), dict) else {}
    shell_new = raw.get("shell_new") if isinstance(raw.get("shell_new"), dict) else None
    audit_sum = raw.get("audit_summary") if isinstance(raw.get("audit_summary"), dict) else {}

    if shell_new is not None:
        # 兼容 shell_fixed_v2_reverify.json 结构
        cov_str = str(shell_new.get("coverage") or "")
        m = re.match(r"^\s*(\d+)\s*/\s*(\d+)\s*$", cov_str)
        covered_parts = int(m.group(1)) if m else 0
        total_parts = int(m.group(2)) if m else 0
        coverage_ratio = _to_float(shell_new.get("coverage_ratio"), covered_parts / total_parts if total_parts else 0.0)
        collision_vol = _to_float(shell_new.get("total_collision_volume_mm3"), 0.0)
        shell_clash = _to_int(shell_new.get("shell_collision_count"), 0)
        sub_clash = _to_int(shell_new.get("substrate_collision_count"), 0)
        missing_refs: list[str] = []
        override_used = bool(raw.get("height_override_path"))
        passed_flag = bool(shell_new.get("ok_zero_collision"))
        notes = [str(x) for x in (raw.get("notes") or []) if x]
        warnings = [n for n in notes if any(k in n for k in ("保守", "DRC", "板框", "未执行", "无螺柱", "override"))]
    else:
        total_parts = _to_int(
            cov.get("total_components") or cov.get("total_count") or audit_sum.get("component_count") or raw.get("component_count"),
            0,
        )
        covered_parts = _to_int(
            cov.get("covered_components") or cov.get("covered_count") or cov.get("matched_count"),
            0,
        )
        if cov.get("coverage_ratio") is not None:
            coverage_ratio = _to_float(cov.get("coverage_ratio"), 0.0)
        elif raw.get("coverage_ratio") is not None:
            coverage_ratio = _to_float(raw.get("coverage_ratio"), 0.0)
        elif total_parts > 0:
            coverage_ratio = covered_parts / total_parts
        else:
            coverage_ratio = 0.0
        if covered_parts == 0 and total_parts > 0 and coverage_ratio > 0:
            covered_parts = int(round(total_parts * coverage_ratio))

        collision_vol = _to_float(
            audit_sum.get("total_collision_volume_mm3")
            if audit_sum.get("total_collision_volume_mm3") is not None
            else raw.get("total_collision_volume_mm3"),
            0.0,
        )
        shell_clash = _to_int(
            audit_sum.get("shell_collision_count")
            if audit_sum.get("shell_collision_count") is not None
            else raw.get("shell_collision_count"),
            0,
        )
        sub_clash = _to_int(
            audit_sum.get("substrate_collision_count")
            if audit_sum.get("substrate_collision_count") is not None
            else raw.get("substrate_collision_count"),
            0,
        )
        missing_refs = [
            str(x)
            for x in (
                cov.get("missing_critical_refs")
                or raw.get("missing_critical_refs")
                or cov.get("unmatched_designators")
                or cov.get("missing_refs")
                or []
            )
            if x
        ]
        if not missing_refs:
            for item in raw.get("reasons") or []:
                if isinstance(item, dict) and any(k in str(item.get("code") or "").upper() for k in ("MISSING", "UNMAPPED", "COVERAGE")):
                    for r in item.get("refs") or []:
                        if r and str(r) not in missing_refs:
                            missing_refs.append(str(r))
        override_used = bool(
            cov.get("override_count")
            or raw.get("height_override_path")
            or raw.get("height_overrides_path")
            or raw.get("released_with_override")
        )
        passed_flag = raw.get("gate_passed")
        if passed_flag is None:
            passed_flag = raw.get("export_passed")
        if passed_flag is None:
            passed_flag = raw.get("ok_zero_collision")
        warnings = [str(w) for w in (raw.get("warnings") or []) if w]

    # 2) 提取高危器件清单
    high_risk: list[dict[str, str]] = []
    seen_risk: set[tuple[str, str]] = set()

    def _add_risk(ref: str, reason: str, severity: str = "high") -> None:
        key = (ref, reason)
        if key not in seen_risk:
            seen_risk.add(key)
            high_risk.append({"ref": ref, "reason": reason, "severity": severity})

    for item in raw.get("reasons") or []:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "")
        msg = str(item.get("message") or code)
        refs = [str(r) for r in (item.get("refs") or []) if r]
        if refs:
            for r in refs[:12]:
                _add_risk(r, msg, str(item.get("severity") or "error"))
        else:
            _add_risk(code or "GATE", msg, str(item.get("severity") or "error"))

    for col in raw.get("shell_collisions") or raw.get("collisions") or []:
        if not isinstance(col, dict):
            continue
        ref = str(col.get("designator") or col.get("ref") or "PART")
        vol = _to_float(col.get("volume_mm3") or col.get("overlap_volume_mm3"), 0.0)
        _add_risk(ref, f"撞壳干涉 {vol:.3f} mm³" if vol > 0 else "撞壳干涉", "error")

    for r in missing_refs[:16]:
        _add_risk(r, "缺少 3D STEP 模型（禁止误判零干涉）", "error")

    # 3) 提取外壳开孔与修改建议
    openings_or_actions: list[str] = []
    for k in ("openings", "shell_openings"):
        vals = raw.get(k)
        if isinstance(vals, list):
            for op in vals:
                if isinstance(op, dict):
                    label = op.get("label") or op.get("designator") or op.get("name") or "开孔"
                    face = op.get("face") or op.get("side") or ""
                    openings_or_actions.append(f"外壳开孔 {label}" + (f"（{face}）" if face else ""))
                elif op:
                    openings_or_actions.append(str(op))

    for sug in raw.get("fix_suggestions") or raw.get("suggestions") or raw.get("notes") or []:
        s = str(sug).strip()
        if s and s not in openings_or_actions:
            openings_or_actions.append(s)

    if not openings_or_actions:
        if collision_vol > 0 or shell_clash > 0:
            openings_or_actions.append("对高危撞壳件执行自动挖槽/开窗或增高外壳腔体后复跑 3D 复验。")
        elif missing_refs:
            openings_or_actions.append("在嘉立创 EDA 中为缺失位号补绑 3D 模型，或填写保守高度覆盖表。")
        else:
            openings_or_actions.append("当前 3D 干涉归零，可直接进入下单打样与装配核对。")

    # 4) 红 / 黄 / 绿判定
    min_cov = _to_float(raw.get("min_coverage_ratio"), 0.95)
    has_collision = collision_vol > 1e-6 or shell_clash > 0 or sub_clash > 0
    low_coverage = (total_parts > 0 and coverage_ratio + 1e-6 < min_cov) or bool(missing_refs)
    explicit_fail = passed_flag is False

    if has_collision or low_coverage or explicit_fail:
        level = "RED"
        badge_cn = "拦截 · 禁止下单"
        status_summary = (
            f"检出 {shell_clash + sub_clash} 处干涉（{collision_vol:.3f} mm³）"
            if has_collision
            else f"3D 覆盖率 {coverage_ratio * 100:.1f}% 低于门禁底线或关键件缺模型"
        )
    elif override_used or warnings or (total_parts > 0 and coverage_ratio < 0.9999):
        level = "YELLOW"
        badge_cn = "警告 · 需人工复核"
        status_summary = "3D 干涉已归零，但存在保守高度补录 / 未跑客户端 DRC 等复核提醒"
    else:
        level = "GREEN"
        badge_cn = "通过 · 可下单打样"
        status_summary = "3D 覆盖率 100% 且板壳零干涉，满足下单前结构安全门禁"

    return {
        "schema": "shell2eprj.preorder_check.v1",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "project_name": proj,
        "source_kind": source_kind,
        "traffic_light": level,
        "verdict_cn": badge_cn,
        "summary": status_summary,
        "metrics": {
            "coverage_ratio": round(coverage_ratio, 4),
            "coverage_pct": round(coverage_ratio * 100.0, 1),
            "covered_parts": covered_parts,
            "total_parts": total_parts,
            "total_collision_volume_mm3": round(collision_vol, 3),
            "shell_collision_count": shell_clash,
            "substrate_collision_count": sub_clash,
            "high_risk_count": len(high_risk),
            "missing_critical_count": len(missing_refs),
            "override_used": override_used,
            "opening_or_action_count": len(openings_or_actions),
        },
        "high_risk_components": high_risk,
        "openings_and_actions": openings_or_actions,
        "warnings": warnings,
    }


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _truncate(text: str, max_chars: int) -> str:
    s = str(text).replace("\r", " ").replace("\n", " ").strip()
    return s if len(s) <= max_chars else s[: max_chars - 1] + "…"


def render_preorder_card(
    report: dict[str, Any],
    out_dir: Path,
    project_name: str = "",
    source_kind: str = "gate-check",
) -> dict[str, Any]:
    """写出 `<project_stem>_preorder_check.json` 与 `<project_stem>_preorder_check.png`（1600×1000）。"""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    verdict = build_preorder_verdict(report, project_name=project_name, source_kind=source_kind)
    stem = _safe_stem(verdict["project_name"])

    json_path = out_dir / f"{stem}_preorder_check.json"
    png_path = out_dir / f"{stem}_preorder_check.png"

    verdict["files"] = {"json": str(json_path), "png": str(png_path)}
    json_path.write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")

    png_ok = False
    png_error = None
    try:
        from PIL import Image, ImageDraw

        W, H = 1600, 1000
        im = Image.new("RGB", (W, H), (244, 246, 249))
        draw = ImageDraw.Draw(im)

        palette = {
            "RED": ((220, 38, 38), (254, 242, 242), (185, 28, 28)),
            "YELLOW": ((217, 119, 6), (255, 251, 235), (180, 83, 9)),
            "GREEN": ((22, 163, 74), (240, 253, 244), (21, 128, 61)),
        }
        accent, tint_bg, accent_dark = palette.get(verdict["traffic_light"], palette["RED"])

        f_title = _load_font(40, bold=True)
        f_sub = _load_font(22, bold=False)
        f_h2 = _load_font(24, bold=True)
        f_num = _load_font(44, bold=True)
        f_lbl = _load_font(20, bold=False)
        f_row = _load_font(21, bold=False)
        f_row_b = _load_font(21, bold=True)
        f_foot = _load_font(18, bold=False)

        # 外框纯白主卡（无花哨阴影与渐变）
        draw.rounded_rectangle([36, 36, W - 36, H - 36], radius=14, fill=(255, 255, 255), outline=(216, 224, 234), width=2)

        # 顶部单一红/黄/绿状态横幅
        draw.rounded_rectangle([36, 36, W - 36, 152], radius=14, fill=accent)
        draw.rectangle([36, 128, W - 36, 152], fill=accent)
        draw.text((72, 54), verdict["verdict_cn"], font=f_title, fill=(255, 255, 255))
        draw.text((72, 108), _truncate(verdict["summary"], 64), font=f_sub, fill=(248, 250, 252))

        right_proj = f"工程：{_truncate(verdict['project_name'], 24)}"
        rb = draw.textbbox((0, 0), right_proj, font=f_h2)
        draw.text((W - 72 - (rb[2] - rb[0]), 62), right_proj, font=f_h2, fill=(255, 255, 255))
        right_brand = f"Shell2Eprj 下单前体检  |  {verdict['generated_at']}"
        rb2 = draw.textbbox((0, 0), right_brand, font=f_foot)
        draw.text((W - 72 - (rb2[2] - rb2[0]), 106), right_brand, font=f_foot, fill=(238, 242, 248))

        # 4 个核心指标卡片
        m = verdict["metrics"]
        cov_val = f"{m['coverage_pct']:.1f}%"
        cov_sub = f"实测 {m['covered_parts']} / {m['total_parts']} 颗器件" if m["total_parts"] else "按输入报告判定"
        vol_val = f"{m['total_collision_volume_mm3']:.3f} mm³"
        vol_sub = f"外壳 {m['shell_collision_count']} 处 · 基板 {m['substrate_collision_count']} 处"
        risk_val = f"{m['high_risk_count']} 项"
        risk_sub = f"缺 3D 模型 {m['missing_critical_count']} 颗" if m["missing_critical_count"] else "无关键缺模漏导"
        act_val = f"{m['opening_or_action_count']} 条"
        act_sub = "含人工高度补录" if m["override_used"] else "标准几何复核"

        kpis = [
            ("STEP 完整度", cov_val, cov_sub, m["coverage_pct"] < 95.0),
            ("3D 干涉体积", vol_val, vol_sub, m["total_collision_volume_mm3"] > 0),
            ("高危器件与缺模", risk_val, risk_sub, m["high_risk_count"] > 0),
            ("开孔与改版项", act_val, act_sub, False),
        ]
        card_w = 348
        gap = 22
        x0 = 72
        y0 = 186
        for idx, (lbl, big, sub, is_bad) in enumerate(kpis):
            cx = x0 + idx * (card_w + gap)
            bg = tint_bg if is_bad else (248, 250, 252)
            bd = accent if is_bad else (216, 224, 234)
            draw.rounded_rectangle([cx, y0, cx + card_w, y0 + 168], radius=10, fill=bg, outline=bd, width=2 if is_bad else 1)
            draw.text((cx + 22, y0 + 18), lbl, font=f_lbl, fill=(71, 85, 105))
            draw.text((cx + 22, y0 + 54), big, font=f_num, fill=accent_dark if is_bad else (15, 23, 42))
            draw.text((cx + 22, y0 + 124), _truncate(sub, 22), font=f_foot, fill=(100, 116, 139))

        # 中下部左右两栏
        col_y = 388
        col_h = 516
        left_x, left_w = 72, 718
        right_x, right_w = 810, 718

        draw.rounded_rectangle([left_x, col_y, left_x + left_w, col_y + col_h], radius=10, fill=(255, 255, 255), outline=(216, 224, 234), width=1)
        draw.text((left_x + 24, col_y + 20), "高危器件清单（撞壳 / 缺 3D 模型）", font=f_h2, fill=(15, 23, 42))
        draw.line([(left_x + 24, col_y + 60), (left_x + left_w - 24, col_y + 60)], fill=(226, 232, 240), width=1)

        risks = verdict["high_risk_components"]
        ry = col_y + 78
        if not risks:
            draw.text((left_x + 24, ry + 12), "无撞壳器件，无关键接插件缺失 3D 模型。", font=f_row, fill=(21, 128, 61))
        else:
            max_show = 8
            for item in risks[:max_show]:
                ref = _truncate(item.get("ref", ""), 14)
                rsn = _truncate(item.get("reason", ""), 28)
                draw.rounded_rectangle([left_x + 24, ry + 2, left_x + 150, ry + 36], radius=6, fill=tint_bg, outline=accent, width=1)
                draw.text((left_x + 34, ry + 5), ref, font=f_row_b, fill=accent_dark)
                draw.text((left_x + 166, ry + 5), rsn, font=f_row, fill=(30, 41, 59))
                ry += 50
            if len(risks) > max_show:
                draw.text((left_x + 24, ry + 4), f"…… 其余 {len(risks) - max_show} 项详见同名 JSON 报告", font=f_foot, fill=(100, 116, 139))

        draw.rounded_rectangle([right_x, col_y, right_x + right_w, col_y + col_h], radius=10, fill=(255, 255, 255), outline=(216, 224, 234), width=1)
        draw.text((right_x + 24, col_y + 20), "外壳开孔与修改建议", font=f_h2, fill=(15, 23, 42))
        draw.line([(right_x + 24, col_y + 60), (right_x + right_w - 24, col_y + 60)], fill=(226, 232, 240), width=1)

        ay = col_y + 78
        for idx, act in enumerate(verdict["openings_and_actions"][:6], 1):
            full_txt = f"{idx}. {act}"
            if len(full_txt) <= 32:
                draw.text((right_x + 24, ay), full_txt, font=f_row, fill=(30, 41, 59))
                ay += 54
            else:
                draw.text((right_x + 24, ay), full_txt[:32], font=f_row, fill=(30, 41, 59))
                draw.text((right_x + 48, ay + 28), _truncate(full_txt[32:], 34), font=f_foot, fill=(71, 85, 105))
                ay += 72

        # 底部技术尾栏
        draw.text(
            (72, H - 72),
            f"输出文件：{json_path.name}  /  {png_path.name}    |    判定规则：覆盖率达标且 3D 干涉归零方可亮绿灯",
            font=f_foot,
            fill=(100, 116, 139),
        )

        im.save(png_path)
        png_ok = True
    except Exception as exc:  # noqa: BLE001
        png_error = f"{type(exc).__name__}: {exc}"

    return {
        "ok": True,
        "traffic_light": verdict["traffic_light"],
        "verdict_cn": verdict["verdict_cn"],
        "project_name": verdict["project_name"],
        "json": str(json_path),
        "png": str(png_path) if png_ok else None,
        "png_ok": png_ok,
        "png_error": png_error,
        "verdict": verdict,
    }
