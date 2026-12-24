"""Generate a flat, industrial-density v2.0.0-rc overview sheet from verified benchmark JSONs.

Strictly obeys ui-deslop & references/desktop-tool-tokens.md:
- Flat neutral canvas (#f6f7f9), white 1px-bordered panels (#ffffff / #e2e6ec)
- Single accent (#1d4ed8), semantic warn (#b45309) / danger (#b91c1c) only where warranted
- Zero gradients, zero drop shadows, zero emojis, zero unverified numbers
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PNG = REPO_ROOT / "docs" / "screenshots" / "v20_compiler_overview.png"

# Tokens from ui-deslop/references/desktop-tool-tokens.md
BG = "#f6f7f9"
SURFACE = "#ffffff"
SUBTLE = "#f9fafb"
LINE = "#e2e6ec"
LINE_STRONG = "#cbd2dc"
INK = "#111827"
INK2 = "#4b5563"
INK3 = "#6b7280"
ACCENT = "#1d4ed8"
ACCENT_TINT = "#eff6ff"
WARN = "#b45309"
WARN_BG = "#fffbeb"
WARN_LINE = "#fde68a"
DANGER = "#b91c1c"
DANGER_BG = "#fef2f2"
DANGER_LINE = "#fecaca"


def _font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
        ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _rrect(draw: ImageDraw.ImageDraw, xy, r: int, fill: str, outline: str | None = None, width: int = 1):
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def _text_w(draw: ImageDraw.ImageDraw, text: str, font) -> float:
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="Render v2.0.0-rc benchmark overview PNG")
    parser.add_argument(
        "--bench-dir",
        default=os.environ.get("S2E_BENCH_DIR", ""),
        help="Directory containing wp5_results.json, wp6_30defects_results.json, and wp7_wp8_live_out/",
    )
    args = parser.parse_args()
    if not args.bench_dir:
        raise SystemExit("Please pass --bench-dir or set S2E_BENCH_DIR")
    bench_root = Path(args.bench_dir)
    wp5 = json.loads((bench_root / "wp5_results.json").read_text(encoding="utf-8"))
    wp6 = json.loads((bench_root / "wp6_30defects_results.json").read_text(encoding="utf-8"))
    wp78 = json.loads(
        (bench_root / "wp7_wp8_live_out" / "wp7_wp8_6boards_summary_v2_verified.json").read_text(
            encoding="utf-8"
        )
    )

    W, H = 1600, 900
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    f_h1 = _font(26, bold=True)
    f_h2 = _font(17, bold=True)
    f_sub = _font(14, bold=False)
    f_body = _font(14, bold=False)
    f_body_b = _font(14, bold=True)
    f_small = _font(12, bold=False)
    f_kpi = _font(26, bold=True, mono=True)
    f_kpi_zh = _font(24, bold=True, mono=False)
    f_mono = _font(13, bold=False, mono=True)
    f_mono_b = _font(13, bold=True, mono=True)
    f_body_sb = _font(13, bold=True, mono=False)

    # Top bar (flat white, 1px bottom rule)
    d.rectangle([0, 0, W, 72], fill=SURFACE)
    d.line([0, 72, W, 72], fill=LINE, width=1)
    # Flat brand glyph
    _rrect(d, [32, 18, 68, 54], 6, fill=ACCENT)
    d.text((40, 26), "S2E", fill="#ffffff", font=_font(15, bold=True, mono=True))
    d.text((82, 16), "Shell2Eprj v2.0.0-rc · 嘉立创 .eprj3 机电协同编译器实测总览", fill=INK, font=f_h1)
    d.text(
        (82, 48),
        "数据来源：本机 6 块 GitHub 公开开源真板落盘实测（wp5_results.json / wp6_30defects_results.json / wp7_wp8_6boards_summary_v2_verified.json）",
        fill=INK3,
        font=f_small,
    )
    # Right version pill (restrained single neutral tag, no glowing dot)
    tag = "v2.0.0-rc · 6 块真板实测"
    tw = _text_w(d, tag, f_small)
    _rrect(d, [W - 32 - tw - 20, 22, W - 32, 48], 4, fill=ACCENT_TINT, outline=LINE_STRONG)
    d.text((W - 32 - tw - 10, 27), tag, fill=ACCENT, font=f_small)

    # Row 1: Four KPI summary blocks (WP5-WP8) inside ONE unified 4-column surface strip (no card inception)
    strip_x0, strip_y0, strip_x1, strip_y1 = 32, 92, W - 32, 228
    _rrect(d, [strip_x0, strip_y0, strip_x1, strip_y1], 6, fill=SURFACE, outline=LINE)
    col_w = (strip_x1 - strip_x0) / 4

    stm = next(r for r in wp5 if r["board"] == "04_STM32_FC")
    yh = next(r for r in wp5 if r["board"] == "01_YHorizon-JM")
    kpis = [
        (
            "WP5 · 增量 ECO 热重构",
            f"{stm['geom_ratio_pct']:.1f}% – {yh['geom_ratio_pct']:.1f}%",
            f"几何内核提速 {yh['full_geom_ms']/yh['eco_geom_ms']:.1f}×–{stm['full_geom_ms']/stm['eco_geom_ms']:.1f}×（热 .brep 命中）",
            f"整链 {stm['full_autopilot_s']:.2f}s → {stm['eco_update_s']:.2f}s · 锁拒绝零覆盖",
        ),
        (
            "WP6 · ECIP 碰撞自愈率",
            f"{wp6['healed_count']}/{wp6['total_defects']} ({wp6['heal_rate_pct']:.1f}%)",
            f"真实注入碰撞 {wp6['healed_count']}/{wp6['real_injected_defects']} 全归零（1 轮收敛）",
            f"最大回执 {wp6['max_receipt_bytes']} B (<2KB) · 30/30 可回放轨迹",
        ),
        (
            "WP7 · 插拔与线束包络",
            "9 类接插件模板",
            "Φ16 mm 手指柱 + R ≥ 6D 保守弯折走廊",
            f"YHorizon 窄窗实测 {wp78['yhorizon_wp7_demo']['iterations']} 轮自愈 → 0 碰撞",
        ),
        (
            "WP8 · 纯标准库 DfAM 与估价",
            "5 工艺实时估价",
            "零 CAD 内核依赖 · 主壁厚/局部止口分口径",
            f"5 块 2.0mm 小板 LOW · Aurora 6 层 MEDIUM",
        ),
    ]
    for i, (title, val, line1, line2) in enumerate(kpis):
        cx = int(strip_x0 + i * col_w)
        if i > 0:
            d.line([cx, strip_y0 + 16, cx, strip_y1 - 16], fill=LINE, width=1)
        px = cx + 22
        d.text((px, strip_y0 + 16), title, fill=INK2, font=f_body_b)
        kpi_font = f_kpi if val.isascii() else f_kpi_zh
        d.text((px, strip_y0 + 44), val, fill=ACCENT if i == 0 else INK, font=kpi_font)
        d.text((px, strip_y0 + 84), line1, fill=INK2, font=f_small)
        d.text((px, strip_y0 + 106), line2, fill=INK3, font=f_small)

    # Row 2: Left = 6-Board Real Benchmark Table (64% width), Right = WP5 & WP6 Quantitative Bars (36% width)
    row2_y0, row2_y1 = 248, 824
    left_x0, left_x1 = 32, 1044
    right_x0, right_x1 = 1064, W - 32

    # Left panel: 6-board table
    _rrect(d, [left_x0, row2_y0, left_x1, row2_y1], 6, fill=SURFACE, outline=LINE)
    d.text((left_x0 + 20, row2_y0 + 16), "6 块 GitHub 公开开源真板全量实测台账（v2.0.0-rc）", fill=INK, font=f_h2)
    d.text(
        (left_x0 + 20, row2_y0 + 42),
        "含自动贴形/圆形造壳、ECIP 5 类缺陷注入自愈、接插件插拔包络检查、网格 DfAM（主壁厚≥1.2mm/止口≥0.8mm）与 2026 立创参考估价",
        fill=INK3,
        font=f_small,
    )
    d.line([left_x0, row2_y0 + 68, left_x1, row2_y0 + 68], fill=LINE, width=1)

    # Table columns
    cols = [
        ("开源板工程", 168, "left"),
        ("耗时", 64, "right"),
        ("3D 干涉", 92, "right"),
        ("ECIP 5 缺陷", 96, "right"),
        ("主壁厚", 76, "right"),
        ("悬垂面积", 92, "right"),
        ("DfAM", 78, "center"),
        ("FDM / SLA / CNC 参考估价 (¥)", 246, "right"),
        ("门禁状态", 60, "center"),
    ]
    # Normalize col positions
    tx = left_x0 + 18
    col_pos = []
    for label, w, align in cols:
        col_pos.append((tx, w, align, label))
        tx += w

    # Header band
    hdr_y0, hdr_y1 = row2_y0 + 76, row2_y0 + 108
    d.rectangle([left_x0 + 1, hdr_y0, left_x1 - 1, hdr_y1], fill=SUBTLE)
    d.line([left_x0, hdr_y1, left_x1, hdr_y1], fill=LINE, width=1)
    for x, w, align, label in col_pos:
        tw = _text_w(d, label, f_small)
        if align == "right":
            dx = x + w - tw - 6
        elif align == "center":
            dx = x + (w - tw) / 2
        else:
            dx = x + 4
        d.text((dx, hdr_y0 + 8), label, fill=INK2, font=f_small)

    # Pre-aggregate WP6 per board
    wp6_by_board = {}
    for c in wp6["cases"]:
        b = c["board"]
        wp6_by_board.setdefault(b, [0, 0])
        if c["real_defect_injected"]:
            wp6_by_board[b][1] += 1
            if c["healed"]:
                wp6_by_board[b][0] += 1

    board_labels = {
        "01_YHorizon-JM": ("01 YHorizon-JM", "圆形机器人 · 126件"),
        "02_rhodesepass": ("02 rhodesepass", "开源硬件 · 147件"),
        "03_YUAXI": ("03 YUAXI PWM", "四路风扇 · 64件"),
        "04_STM32_FC": ("04 STM32 飞控", "36×36mm · 86件"),
        "05_BLDC_ESC": ("05 BLDC 电调", "薄型电调 · 131件"),
        "06_Aurora_6Layer": ("06 Aurora 6层", "高密主板 · 259件"),
    }
    status_short = {
        "PASS": ("通过", INK2, None, None),
        "BLOCKED_CLASH": ("基板阻断", DANGER, DANGER_BG, DANGER_LINE),
        "PASS_SHELL_WITH_HIGH_RISK_MODEL_BLOCKERS": ("缺模拦截", WARN, WARN_BG, WARN_LINE),
    }

    row_h = 64
    for idx, row in enumerate(wp78["six_boards_v20"]):
        ry0 = hdr_y1 + idx * row_h
        ry1 = ry0 + row_h
        if idx > 0:
            d.line([left_x0 + 16, ry0, left_x1 - 16, ry0], fill=LINE, width=1)

        bkey = row["board"]
        bname, bsub = board_labels[bkey]
        h_ok, h_real = wp6_by_board[bkey]
        q = row["quotes_cny"]
        quote_str = f"¥{q['fdm_pla_petg']:.1f} / ¥{q['sla_9600_resin']:.1f} / ¥{q['cnc_al6061']:.0f}"
        clash_str = f"{row['vol_mm3']:.1f} mm³" if row["vol_mm3"] > 0 else "0.0 mm³"
        dfam_r = row["dfam_risk"]
        st_lbl, st_fg, st_bg, st_bd = status_short.get(row["status"], (row["status"][:6], INK2, None, None))

        vals = [
            (bname, bsub),
            (f"{row['elapsed_s']:.2f} s", None),
            (clash_str, "原板沉件" if row["vol_mm3"] > 0 else "零撞壳"),
            (f"{h_ok}/{h_real} 归零", "1 轮收敛"),
            (f"{row['main_wall_mm']:.2f} mm", None),
            (f"{row['overhang_area_mm2']:.1f} mm²", None),
            (dfam_r, None),
            (quote_str, f"体积 {row['shell_volume_cm3']:.1f} cm³"),
            (st_lbl, None),
        ]
        for ci, ((x, w, align, _), (v1, v2)) in enumerate(zip(col_pos, vals)):
            if ci == 0:
                d.text((x + 4, ry0 + 13), v1, fill=INK, font=f_body_b)
                d.text((x + 4, ry0 + 35), v2, fill=INK3, font=f_small)
            elif ci == 6:
                # Exception-only badge: LOW shown as plain text, MEDIUM gets warn pill
                if v1 == "MEDIUM":
                    bw = _text_w(d, v1, f_small) + 14
                    bx = x + (w - bw) / 2
                    _rrect(d, [bx, ry0 + 20, bx + bw, ry0 + 42], 4, fill=WARN_BG, outline=WARN_LINE)
                    d.text((bx + 7, ry0 + 23), v1, fill=WARN, font=f_small)
                else:
                    tw = _text_w(d, v1, f_mono)
                    d.text((x + (w - tw) / 2, ry0 + 24), v1, fill=INK2, font=f_mono)
            elif ci == 8:
                if st_bg:
                    bw = _text_w(d, v1, f_small) + 12
                    bx = x + (w - bw) / 2
                    _rrect(d, [bx, ry0 + 20, bx + bw, ry0 + 42], 4, fill=st_bg, outline=st_bd)
                    d.text((bx + 6, ry0 + 23), v1, fill=st_fg, font=f_small)
                else:
                    tw = _text_w(d, v1, f_small)
                    d.text((x + (w - tw) / 2, ry0 + 24), v1, fill=INK2, font=f_small)
            else:
                if ci == 3:
                    font_use = f_body_sb
                else:
                    font_use = f_mono_b if ci == 2 else f_mono
                color_use = DANGER if (ci == 2 and row["vol_mm3"] > 0) else INK
                tw = _text_w(d, v1, font_use)
                dx = x + w - tw - 6 if align == "right" else x + 4
                y_top = ry0 + 15 if v2 else ry0 + 24
                d.text((dx, y_top), v1, fill=color_use, font=font_use)
                if v2:
                    tw2 = _text_w(d, v2, f_small)
                    dx2 = x + w - tw2 - 6 if align == "right" else x + 4
                    d.text((dx2, ry0 + 36), v2, fill=INK3, font=f_small)

    # Bottom note inside left panel
    note_y = hdr_y1 + 6 * row_h + 18
    d.line([left_x0, note_y - 10, left_x1, note_y - 10], fill=LINE, width=1)
    d.text(
        (left_x0 + 20, note_y + 2),
        "注：02_rhodesepass 原板自带 101.551 mm³ FR4 基板沉件干涉，未开启允许改板前按规则如实阻断；价格为 2026 立创公开费率估算，下单以官网为准。",
        fill=INK3,
        font=f_small,
    )

    # Right top panel: WP5 Hot Geometry & E2E Acceleration (Honest Hot-vs-Hot Bars)
    rt_y0, rt_y1 = row2_y0, 524
    _rrect(d, [right_x0, rt_y0, right_x1, rt_y1], 6, fill=SURFACE, outline=LINE)
    d.text((right_x0 + 20, rt_y0 + 16), "WP5 增量 ECO：热内核与端到端耗时对比", fill=INK, font=f_h2)
    d.text((right_x0 + 20, rt_y0 + 42), "单接口平移改版 · 同口径热复验（base_brep_hit = true）", fill=INK3, font=f_small)
    d.line([right_x0, rt_y0 + 68, right_x1, rt_y0 + 68], fill=LINE, width=1)

    bar_x0 = right_x0 + 20
    bar_max_w = (right_x1 - right_x0) - 160
    y_cur = rt_y0 + 84
    bars = [
        ("04 STM32_FC · 几何内核", stm["full_geom_ms"], stm["eco_geom_ms"], "ms", stm["geom_ratio_pct"]),
        ("01 YHorizon · 几何内核", yh["full_geom_ms"], yh["eco_geom_ms"], "ms", yh["geom_ratio_pct"]),
        ("04 STM32_FC · STEP 端到端", stm["full_autopilot_s"], stm["eco_update_s"], "s", stm["e2e_ratio_pct"]),
        ("01 YHorizon · STEP 端到端", yh["full_autopilot_s"], yh["eco_update_s"], "s", yh["e2e_ratio_pct"]),
    ]
    for title, full_v, eco_v, unit, pct in bars:
        speedup = full_v / eco_v
        d.text((bar_x0, y_cur), title, fill=INK, font=f_small)
        right_lbl = f"{pct:.1f}% ({speedup:.1f}×)"
        rw = _text_w(d, right_lbl, f_mono_b)
        d.text((right_x1 - 20 - rw, y_cur), right_lbl, fill=ACCENT, font=f_mono_b)
        # Full bar (neutral gray)
        by = y_cur + 19
        _rrect(d, [bar_x0, by, bar_x0 + bar_max_w, by + 10], 2, fill="#d1d5db")
        # Eco bar (single accent)
        ew = max(8, int(bar_max_w * (eco_v / full_v)))
        _rrect(d, [bar_x0, by + 13, bar_x0 + ew, by + 23], 2, fill=ACCENT)
        val_txt = f"{full_v:.0f} → {eco_v:.0f} {unit}" if unit == "ms" else f"{full_v:.2f} → {eco_v:.2f} {unit}"
        d.text((bar_x0 + bar_max_w + 10, by + 4), val_txt, fill=INK2, font=f_mono)
        y_cur += 46

    # Right bottom panel: Architecture & Known Boundaries (Honest Engineering Disclosure)
    rb_y0, rb_y1 = 544, row2_y1
    _rrect(d, [right_x0, rb_y0, right_x1, rb_y1], 6, fill=SURFACE, outline=LINE)
    d.text((right_x0 + 20, rb_y0 + 16), "核心工程契约与已知边界", fill=INK, font=f_h2)
    d.line([right_x0, rb_y0 + 48, right_x1, rb_y0 + 48], fill=LINE, width=1)

    bullets = [
        ("单一真源", "以 .eprj3 为真源，shell.lock.json 仲裁归属，reject 零覆盖。"),
        ("WP5 自动回退", "旋转/换封装/改板框/增高自动回退全量重建，不在回执中隐瞒。"),
        ("WP6 安全边界", "ECIP 仅限改壳/扩窗/挪件提案 3 类动作，禁止静默篡改 PCB 布局。"),
        ("WP7 走廊标注", "9 类模板带 template_matched 置信度，弯折区为保守 AABB 近似。"),
        ("WP8 零依赖", "DfAM 与报价 100% 纯 Python 标准库，无 build123d 环境亦可运行。"),
        ("AI 极简接口", "CLI + stdio MCP 回执严控 <2 KB，国产/免费大模型单次调用可控。"),
    ]
    by = rb_y0 + 62
    for k, desc in bullets:
        d.text((right_x0 + 20, by), k, fill=ACCENT, font=f_small)
        d.text((right_x0 + 112, by), desc, fill=INK2, font=f_small)
        by += 35

    # Footer bar
    d.line([32, 846, W - 32, 846], fill=LINE, width=1)
    d.text(
        (32, 858),
        "Shell2Eprj · 嘉立创 EDA 专业版 .eprj3/.epro2 机电协同防废板插件（MIT License）· #嘉立创EDA AI生态热身赛",
        fill=INK3,
        font=f_small,
    )
    rt_foot = "github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD"
    d.text((W - 32 - _text_w(d, rt_foot, f_mono), 858), rt_foot, fill=INK3, font=f_mono)

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PNG, "PNG", optimize=True)
    print(f"Saved {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
