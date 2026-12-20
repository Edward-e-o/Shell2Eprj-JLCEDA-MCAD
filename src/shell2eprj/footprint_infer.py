"""WP2: Three-tier semantic classification & conservative IPC-7351 height inference
for PCB components missing 3D models.

Tiers:
  1. ``exact-none``       : Non-physical pads / test points / fiducials / mounting holes / silkscreen logos.
                            Height = 0.0 mm, excluded from missing-model blockers.
  2. ``inferred``         : Standard SMD / semiconductor packages matched against ``pkg_height_table.json``
                            (IPC-7351 upper bound + 0.2 mm margin). Generates conservative synthetic boxes
                            for 3D clash protection while remaining transparently labeled ``inferred``.
  3. ``high-risk-blocked``: Mechanical / external interface / tall components (USB, Type-C, switches,
                            buttons, connectors, pin headers, antennas, modules, relays, batteries,
                            electrolytic capacitors). ALWAYS strictly blocks the gate if missing a 3D model!
  4. ``unknown-blocked``  : Any unrecognized footprint safely falls back to blocking the gate.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

__all__ = [
    "load_pkg_height_table",
    "classify_component_missing",
    "infer_missing_coverage",
]

_TABLE_PATH = Path(__file__).with_name("pkg_height_table.json")

# Priority 1: Non-physical zero-height features (test points, fiducials, bare solder pads, NPTH/holes, logos)
_EXACT_NONE_FP_RE = re.compile(
    r"(?:"
    r"TEST[-_ ]?POINT|TESTPOINT|TESTPAD|"
    r"FIDUCIAL|MARK[-_ ]?POINT|\bFID\d*\b|"
    r"SOLDER[-_ ]?PAD|SOLDEERPAD|SDPAD|PAD[-_ ]?(?:ROUND|RECT|SMD|TH|1|2)|"
    r"MOUNT(?:ING)?[-_ ]?HOLE|NPTH|M[2345][-_ ]?HOLE|SCREW[-_ ]?HOLE|"
    r"NET[-_ ]?TIE|SHORTS?|JUMPER[-_ ]?PAD|LOGO|SILK|QR[-_ ]?CODE|BARCODE"
    r")",
    re.IGNORECASE,
)
_EXACT_NONE_DES_RE = re.compile(
    r"^(?:TP\d*|FID\d*|MARK\d*|MH\d*|H\d+|HOLE\d*|NT\d+|LOGO\d*|PAD\d*)$",
    re.IGNORECASE,
)

# Priority 2 (ABSOLUTE GUARD): High-risk mechanical / connector / switch / antenna / tall cap patterns
# Checked BEFORE standard SMD inference so a switch/connector never slips into a passive rule!
_HIGH_RISK_FP_RE = re.compile(
    r"(?:"
    r"USB|TYPE[-_ ]?C|MICRO[-_ ]?USB|MINI[-_ ]?USB|HDMI|RJ45|ETHERNET|"
    r"SIM|TF[-_ ]?CARD|SD[-_ ]?CARD|MICROSD|CARD[-_ ]?SLOT|"
    r"SW[-_ ]?(?:SMD|TH|TACT|SLIDE|TOGGLE|DIP|PUSH)|SWITCH|TACT|BUTTON|KEY[-_ ]?(?:SMD|TH)|"
    r"ANTENNA|\bANT\b|IPEX|U\.?FL|SMA[-_ ]?(?:EDGE|VERT|CONN|JACK)|"
    r"ESP32|ESP8266|WROOM|WROVER|MODULE|LORA|GPS|OLED|LCD|DISPLAY|"
    r"RELAY|FUSE[-_ ]?HOLDER|BATT(?:ERY)?|CR2032|18650|"
    r"TERM(?:INAL)?|SCREW[-_ ]?TERM|XT30|XT60|XT90|DC[-_ ]?JACK|BARREL|"
    r"PH2\.?0|XH2\.?54|GH1\.?25|SH1\.?0|ZH1\.?5|JST|MOLEX|DUPONT|FPC|FFC|"
    r"HDR[-_ ]?(?:TH|SMD|M|F)|PIN[-_ ]?HEADER|HEADER[-_ ]?\d|CONN[-_ ]|SOCKET|"
    r"CAP[-_ ]?(?:TH|AL|ELEC|RADIAL)|ELECTROLYTIC|SMD[-_ ]?CAP[-_ ]?D\d"
    r")",
    re.IGNORECASE,
)
_HIGH_RISK_DES_RE = re.compile(
    r"^(?:USB\w*|USBC\w*|SW\d+|KEY\d+|BTN\d+|ANT\d*|J\d+|CN\d+|CON\d+|P\d+|H[DR]\d+|BT\d+|BAT\d+|RLY\d+|K\d+|SPK\d+|MIC\d+|BUZZ\d*)$",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def load_pkg_height_table() -> list[dict[str, Any]]:
    raw = json.loads(_TABLE_PATH.read_text(encoding="utf-8"))
    compiled: list[dict[str, Any]] = []
    for r in raw.get("rules", []):
        compiled.append(
            {
                **r,
                "_regexes": [re.compile(pat, re.IGNORECASE) for pat in r.get("patterns", [])],
            }
        )
    return compiled


def classify_component_missing(comp: dict[str, Any]) -> dict[str, Any]:
    """Classify a single uncovered component into exact-none / high-risk-blocked / inferred / unknown-blocked."""
    des = str(comp.get("designator") or "").strip()
    fp = str(comp.get("footprint") or "").strip()
    name = str(comp.get("name") or comp.get("value") or "").strip()
    blob = f"{fp} {name}".strip()

    # 1. Non-physical zero-height check FIRST only for unmistakable pads/testpoints/fiducials
    # (never misclassify a real switch/connector even if its footprint is blank!)
    fp_is_pad = bool(fp and _EXACT_NONE_FP_RE.search(fp))
    des_is_tp = bool(des and _EXACT_NONE_DES_RE.match(des))
    if fp_is_pad or (des_is_tp and not _HIGH_RISK_FP_RE.search(blob)):
        basis = f"footprint '{fp}' matched non-physical feature" if fp_is_pad else f"designator '{des}' is non-physical testpoint/fiducial"
        return {
            "designator": des,
            "footprint": fp,
            "tier": "exact-none",
            "confidence": "exact-none",
            "inferred_height_mm": 0.0,
            "blocks_gate": False,
            "matched_rule": "NON_PHYSICAL_ZERO_HEIGHT",
            "basis": basis,
        }

    # 2. High-risk mechanical / connector / switch / antenna / tall capacitor GUARD (STRICTLY BLOCKS)
    if _HIGH_RISK_FP_RE.search(blob) or _HIGH_RISK_DES_RE.match(des):
        return {
            "designator": des,
            "footprint": fp,
            "tier": "high-risk-blocked",
            "confidence": "high-risk-blocked",
            "inferred_height_mm": None,
            "blocks_gate": True,
            "matched_rule": "HIGH_RISK_MECHANICAL_GUARD",
            "basis": f"高危结构/接口器件（{des} / {fp or '未知封装'}）缺少真实 3D 模型，禁止推断放行，必须补充 3D 模型或人工 height_override",
        }

    # 3. Standard IPC-7351 / LCSC SMD & semiconductor footprint height lookup
    rules = load_pkg_height_table()
    # Special check: LED designator with L1.0-W0.5 or standard metric
    for rule in rules:
        if any(rx.search(fp) for rx in rule["_regexes"]) or (blob and any(rx.search(blob) for rx in rule["_regexes"])):
            return {
                "designator": des,
                "footprint": fp,
                "tier": "inferred",
                "confidence": "inferred",
                "inferred_height_mm": float(rule["inferred_height_mm"]),
                "max_height_mm": float(rule["max_height_mm"]),
                "margin_mm": float(rule["margin_mm"]),
                "category": rule.get("category", "smd"),
                "blocks_gate": False,
                "matched_rule": rule["id"],
                "basis": f"{rule['id']} ({rule['source']})",
            }

    # 4. Unrecognized footprint -> conservatively block
    return {
        "designator": des,
        "footprint": fp,
        "tier": "unknown-blocked",
        "confidence": "unknown-blocked",
        "inferred_height_mm": None,
        "blocks_gate": True,
        "matched_rule": "UNKNOWN_FOOTPRINT_BLOCKED",
        "basis": f"未识别封装 '{fp or '(空)'}'，按保守门禁策略拦截，请补充 3D 模型或 height_override",
    }


def infer_missing_coverage(
    coverage_report: dict[str, Any],
    *,
    strict_models: bool = False,
    min_coverage_ratio: float = 0.95,
) -> dict[str, Any]:
    """Apply WP2 semantic classification to a coverage_audit() report.

    Preserves raw 3D coverage transparently alongside effective semantic coverage.
    When ``strict_models=True``, reverts 100% to legacy strict blocking behavior.
    """
    comps = list(coverage_report.get("components") or [])
    total = int(coverage_report.get("total_components") or len(comps))
    mapped_count = int(coverage_report.get("mapped_count") or 0)
    overridden_count = int(coverage_report.get("overridden_count") or 0)
    raw_ratio = float(coverage_report.get("coverage_ratio") or 0.0)

    unmapped = [
        c for c in comps
        if c.get("status") not in ("mapped", "overridden") and not c.get("override_applied")
    ]

    exact_none_items: list[dict[str, Any]] = []
    inferred_items: list[dict[str, Any]] = []
    high_risk_blockers: list[dict[str, Any]] = []
    unknown_blockers: list[dict[str, Any]] = []
    synthetic_overrides: dict[str, dict[str, Any]] = {}

    for c in unmapped:
        cl = classify_component_missing(c)
        if strict_models:
            if cl["tier"] == "high-risk-blocked":
                high_risk_blockers.append(cl)
            else:
                unknown_blockers.append({**cl, "blocks_gate": True, "basis": f"[strict-models] {cl['basis']}"})
            continue

        tier = cl["tier"]
        if tier == "exact-none":
            exact_none_items.append(cl)
        elif tier == "inferred":
            inferred_items.append(cl)
            des = cl["designator"]
            if des:
                synthetic_overrides[des] = {
                    "height_mm": cl["inferred_height_mm"],
                    "source": f"inferred:{cl['matched_rule']}",
                    "confidence": "inferred",
                    "basis": cl["basis"],
                    "x_mm": c.get("x_mm"),
                    "y_mm": c.get("y_mm"),
                    "layer_id": c.get("layer_id", 1),
                    "footprint_width_mm": c.get("footprint_width_mm"),
                    "footprint_length_mm": c.get("footprint_length_mm"),
                }
        elif tier == "high-risk-blocked":
            high_risk_blockers.append(cl)
        else:
            unknown_blockers.append(cl)

    remaining_blockers = high_risk_blockers + unknown_blockers
    if strict_models:
        phys_total = total
        eff_covered = mapped_count + overridden_count
    else:
        phys_total = max(0, total - len(exact_none_items))
        eff_covered = mapped_count + overridden_count + len(inferred_items)

    eff_ratio = 1.0 if phys_total == 0 else min(1.0, eff_covered / phys_total)
    raw_blocker_rate = (len(unmapped) / total) if total else 0.0
    eff_blocker_rate = (len(remaining_blockers) / phys_total) if phys_total else 0.0
    semantic_gate_pass = (len(high_risk_blockers) == 0) and (len(unknown_blockers) == 0) and (eff_ratio >= min_coverage_ratio)

    return {
        "strict_models": bool(strict_models),
        "total_components": total,
        "physical_components": phys_total,
        "mapped_count": mapped_count,
        "overridden_count": overridden_count,
        "raw_coverage_ratio": round(raw_ratio, 4),
        "raw_coverage_pct": round(raw_ratio * 100.0, 2),
        "effective_coverage_ratio": round(eff_ratio, 4),
        "effective_coverage_pct": round(eff_ratio * 100.0, 2),
        "raw_missing_count": len(unmapped),
        "raw_missing_rate_pct": round(raw_blocker_rate * 100.0, 2),
        "effective_blocker_count": len(remaining_blockers),
        "effective_blocker_rate_pct": round(eff_blocker_rate * 100.0, 2),
        "exact_none_count": len(exact_none_items),
        "inferred_count": len(inferred_items),
        "high_risk_blocker_count": len(high_risk_blockers),
        "unknown_blocker_count": len(unknown_blockers),
        "exact_none_items": exact_none_items,
        "inferred_items": inferred_items,
        "high_risk_blockers": high_risk_blockers,
        "unknown_blockers": unknown_blockers,
        "remaining_blockers": remaining_blockers,
        "synthetic_height_overrides": synthetic_overrides,
        "semantic_gate_pass": semantic_gate_pass,
    }
