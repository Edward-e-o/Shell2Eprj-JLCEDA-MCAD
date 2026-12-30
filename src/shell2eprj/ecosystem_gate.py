"""WP20: Ecosystem Hook, OASIS SARIF 2.1.0 Gate, shell-intent.v1 Validator & JLC Order Bundle.

Provides standard downstream integration infrastructure for the JLCEDA AI ecosystem:
  - Validates ``shell-intent.v1`` and ``jlc-order-manifest.v1`` against shipped JSON Schemas
    using a zero-dependency recursive validator.
  - Emits standards-compliant OASIS SARIF 2.1.0 reports mapping mechanical/thermal/DfAM
    findings directly to component designators, PCB (x, y) coordinates, and ``.epcb2`` locations.
  - Packages ``jlc_order.zip`` containing watertight STL + 3MF, validated ``manifest.json``,
    WP8 wall-thickness DfAM report, and merged PCB + Enclosure + Fastener/Heat-Set-Insert BOM
    with LCSC part-number columns and strict screw-length / min-wall engineering gates.
"""

from __future__ import annotations

import csv
import io
import json
import math
import zipfile
from pathlib import Path
from typing import Any

from .dfam_quote import analyze_enclosure_dfam_and_quote
from .lite_kernel import build_lite_enclosure_from_eprj3, build_lite_enclosure_from_snapshot
from .thermal_physics import solve_enclosure_thermal

__all__ = [
    "SCHEMAS_DIR",
    "SHELL_INTENT_SCHEMA_ID",
    "JLC_MANIFEST_SCHEMA_ID",
    "PROCESS_MIN_WALL_MM",
    "validate_against_schema",
    "findings_to_sarif",
    "validate_sarif_210",
    "build_jlc_order_bundle",
    "run_ci_gate",
]

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"
SHELL_INTENT_SCHEMA_ID = "https://shell2eprj.dev/schemas/shell-intent.v1.schema.json"
JLC_MANIFEST_SCHEMA_ID = "https://shell2eprj.dev/schemas/jlc-order-manifest.v1.schema.json"

PROCESS_MIN_WALL_MM: dict[str, float] = {
    "fdm": 1.2,
    "sla": 1.0,
    "mjf": 1.0,
    "cnc": 1.0,
    "injection": 1.2,
}

PROCESS_DEFAULT_MATERIAL: dict[str, tuple[str, str]] = {
    "fdm": ("PETG / PLA+", "Matte Black"),
    "sla": ("Resin 9600 (3D-Monkey)", "White"),
    "mjf": ("PA12 Nylon (3D-Monkey)", "Dark Grey"),
    "cnc": ("AL6061-T6 (JLC CNC)", "Bead-Blast Clear Anodize"),
    "injection": ("ABS-FR", "Dark Grey"),
}

SARIF_RULES: dict[str, dict[str, str]] = {
    "S2E001": {
        "name": "MinWallThicknessViolation",
        "shortDescription": "Enclosure wall thickness is below process minimum DFM floor",
        "defaultLevel": "error",
    },
    "S2E002": {
        "name": "ThermalHDTExceedance",
        "shortDescription": "Predicted steady enclosure wall temperature exceeds material HDT limit",
        "defaultLevel": "error",
    },
    "S2E003": {
        "name": "FastenerEngagementShortfall",
        "shortDescription": "Mounting screw length is shorter than PCB + standoff + minimum thread engagement",
        "defaultLevel": "error",
    },
    "S2E004": {
        "name": "MeshNotWatertightManifold",
        "shortDescription": "Generated enclosure mesh failed closed oriented 2-manifold topology gate",
        "defaultLevel": "error",
    },
    "S2E005": {
        "name": "DfamHighOverhangOrThinWall",
        "shortDescription": "Pure-stdlib STL DfAM detected thin wall or high overhang manufacturing risk",
        "defaultLevel": "warning",
    },
    "S2E006": {
        "name": "HighJunctionTempWarning",
        "shortDescription": "Predicted junction temperature approaches silicon safe operating limit",
        "defaultLevel": "warning",
    },
}


def validate_against_schema(obj: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Minimal zero-dependency JSON Schema validator (type, required, enum, min/max, properties)."""
    errs: list[str] = []
    expected_type = schema.get("type")
    if expected_type == "object":
        if not isinstance(obj, dict):
            return [f"{path}: expected object, got {type(obj).__name__}"]
        for req in schema.get("required") or []:
            if req not in obj:
                errs.append(f"{path}.{req}: missing required property")
        props = schema.get("properties") or {}
        for k, sub_schema in props.items():
            if k in obj:
                errs.extend(validate_against_schema(obj[k], sub_schema, f"{path}.{k}"))
    elif expected_type == "array":
        if not isinstance(obj, list):
            return [f"{path}: expected array, got {type(obj).__name__}"]
        if "items" in schema:
            for idx, it in enumerate(obj):
                errs.extend(validate_against_schema(it, schema["items"], f"{path}[{idx}]"))
    elif expected_type == "string":
        if not isinstance(obj, str):
            return [f"{path}: expected string, got {type(obj).__name__}"]
    elif expected_type == "integer":
        if not (isinstance(obj, int) and not isinstance(obj, bool)):
            return [f"{path}: expected integer, got {type(obj).__name__}"]
    elif expected_type == "number":
        if not (isinstance(obj, (int, float)) and not isinstance(obj, bool)):
            return [f"{path}: expected number, got {type(obj).__name__}"]
    elif expected_type == "boolean":
        if not isinstance(obj, bool):
            return [f"{path}: expected boolean, got {type(obj).__name__}"]

    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{path}: value {obj!r} not in allowed enum {schema['enum']}")
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if "minimum" in schema and obj < schema["minimum"]:
            errs.append(f"{path}: value {obj} < minimum {schema['minimum']}")
        if "maximum" in schema and obj > schema["maximum"]:
            errs.append(f"{path}: value {obj} > maximum {schema['maximum']}")
    return errs


def findings_to_sarif(
    findings: list[dict[str, Any]],
    *,
    artifact_uri: str,
    tool_version: str = "4.1.0-rc",
) -> dict[str, Any]:
    """Convert structured Shell2Eprj findings into OASIS SARIF 2.1.0 JSON."""
    rules_list = [
        {
            "id": rid,
            "name": rmeta["name"],
            "shortDescription": {"text": rmeta["shortDescription"]},
            "defaultConfiguration": {"level": rmeta["defaultLevel"]},
        }
        for rid, rmeta in SARIF_RULES.items()
    ]
    results = []
    for f in findings:
        rid = str(f.get("rule_id") or "S2E005")
        level = str(f.get("level") or SARIF_RULES.get(rid, {}).get("defaultLevel", "warning"))
        if level not in ("error", "warning", "note"):
            level = "warning"
        line_no = max(1, int(f.get("line") or 1))
        results.append(
            {
                "ruleId": rid,
                "level": level,
                "message": {"text": str(f.get("message") or "Shell2Eprj mechanical/thermal check finding")},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": artifact_uri.replace("\\", "/")},
                            "region": {"startLine": line_no, "startColumn": 1},
                        }
                    }
                ],
                "properties": {
                    "severity_tier": str(f.get("severity") or ("P0" if level == "error" else "P1")),
                    "designator": str(f.get("designator") or "ENCLOSURE"),
                    "pcb_xy_mm": f.get("pcb_xy_mm") or [0.0, 0.0],
                },
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Shell2Eprj",
                        "version": tool_version,
                        "informationUri": "https://github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD",
                        "rules": rules_list,
                    }
                },
                "results": results,
            }
        ],
    }


def validate_sarif_210(doc: dict[str, Any]) -> list[str]:
    """Verify structural conformance to OASIS SARIF 2.1.0 required fields."""
    errs: list[str] = []
    if doc.get("version") != "2.1.0":
        errs.append("SARIF version must be '2.1.0'")
    runs = doc.get("runs")
    if not isinstance(runs, list) or len(runs) < 1:
        errs.append("SARIF must contain non-empty runs array")
        return errs
    run0 = runs[0]
    driver = (run0.get("tool") or {}).get("driver") or {}
    if not driver.get("name"):
        errs.append("runs[0].tool.driver.name missing")
    rules = driver.get("rules") or []
    rule_ids = {r.get("id") for r in rules if isinstance(r, dict)}
    if not rule_ids:
        errs.append("runs[0].tool.driver.rules missing")
    results = run0.get("results")
    if not isinstance(results, list):
        errs.append("runs[0].results must be a list")
        return errs
    for idx, res in enumerate(results):
        if res.get("ruleId") not in rule_ids:
            errs.append(f"results[{idx}].ruleId {res.get('ruleId')!r} not registered in driver.rules")
        if res.get("level") not in ("error", "warning", "note", "none"):
            errs.append(f"results[{idx}].level invalid: {res.get('level')!r}")
        if not (res.get("message") or {}).get("text"):
            errs.append(f"results[{idx}].message.text missing")
        locs = res.get("locations") or []
        if not locs or not ((locs[0].get("physicalLocation") or {}).get("artifactLocation") or {}).get("uri"):
            errs.append(f"results[{idx}].locations[0].physicalLocation.artifactLocation.uri missing")
    return errs


def build_jlc_order_bundle(
    zip_path: Path,
    *,
    board_id: str,
    process: str,
    wall_thickness_mm: float,
    stl_path: Path,
    threemf_path: Path,
    dfam_report: dict[str, Any],
    tray_topology: dict[str, Any],
    mounting_hole_count: int = 4,
    pcb_thickness_mm: float = 1.6,
    standoff_height_mm: float = 3.0,
    thread_engagement_mm: float = 3.0,
    screw_length_mm: float | None = None,
    quantity: int = 1,
    material: str | None = None,
    color: str | None = None,
    pcb_component_count: int = 0,
) -> dict[str, Any]:
    """Package ``jlc_order.zip`` with hard min-wall & screw-engagement manufacturing gates."""
    proc = str(process).lower()
    min_wall = PROCESS_MIN_WALL_MM.get(proc, 1.2)
    if float(wall_thickness_mm) + 1e-6 < min_wall:
        raise ValueError(
            f"Wall thickness {wall_thickness_mm} mm is below {proc.upper()} process minimum {min_wall} mm"
        )
    if not tray_topology.get("is_watertight_manifold"):
        raise ValueError("Refusing to package jlc_order.zip: enclosure mesh is not a watertight 2-manifold")

    min_req_screw = float(pcb_thickness_mm) + float(standoff_height_mm) + float(thread_engagement_mm)
    chosen_screw_len = float(screw_length_mm) if screw_length_mm is not None else float(math.ceil(min_req_screw))
    if chosen_screw_len + 1e-6 < min_req_screw:
        raise ValueError(
            f"Screw length {chosen_screw_len} mm < required pcb({pcb_thickness_mm}) + standoff({standoff_height_mm}) + engagement({thread_engagement_mm}) = {min_req_screw} mm"
        )

    def_mat, def_col = PROCESS_DEFAULT_MATERIAL.get(proc, ("PETG", "Black"))
    mat = material or def_mat
    col = color or def_col

    # Extract estimated single-unit price from WP8 dfam_quote if present
    quotes = dfam_report.get("quotes") or dfam_report.get("process_quotes") or {}
    est_price = 18.0
    if isinstance(quotes, dict):
        q_item = quotes.get(proc) or quotes.get(proc.upper())
        if isinstance(q_item, dict):
            est_price = float(q_item.get("estimated_cny") or q_item.get("total_cny") or est_price)

    n_holes = max(2, int(mounting_hole_count or 4))
    manifest = {
        "schema": "jlc-order-manifest.v1",
        "board_id": board_id,
        "process": proc,
        "material": mat,
        "color": col,
        "quantity": int(quantity),
        "wall_thickness_mm": round(float(wall_thickness_mm), 3),
        "min_wall_allowed_mm": min_wall,
        "watertight_manifold": True,
        "volume_cm3": float(tray_topology.get("volume_cm3") or 0.0),
        "pricing_basis": "parametric_estimate_2026_public_rates",
        "estimated_unit_price_cny": round(est_price, 2),
        "fastener_spec": {
            "screw_size": "M3",
            "screw_length_mm": chosen_screw_len,
            "pcb_thickness_mm": float(pcb_thickness_mm),
            "standoff_height_mm": float(standoff_height_mm),
            "thread_engagement_mm": float(thread_engagement_mm),
            "length_check_passed": True,
        },
        "files": {
            "stl": "enclosure_tray.stl",
            "threemf": "enclosure_assembly.3mf",
            "assembly_bom_csv": "assembly_bom.csv",
            "dfam_report_json": "wall_thickness_report.json",
        },
    }
    schema_path = SCHEMAS_DIR / "jlc-order-manifest.v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    val_errs = validate_against_schema(manifest, schema)
    if val_errs:
        raise ValueError(f"jlc-order-manifest schema validation failed: {val_errs}")

    # Build merged PCB + Enclosure + Fastener + Heat-Set-Insert + TIM assembly BOM CSV
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["item_no", "category", "part_name", "spec", "qty", "lcsc_part_number", "notes"])
    writer.writerow([1, "PCB", f"{board_id}_PCBA", f"thickness={pcb_thickness_mm}mm, {pcb_component_count} parts", quantity, "JLC-PCB-CUSTOM", "Exported from JLCEDA Pro .eprj3"])
    writer.writerow([2, "Enclosure", f"{board_id}_Shell", f"{proc.upper()} / {mat} / wall={wall_thickness_mm}mm / {manifest['volume_cm3']}cm3", quantity, "JLC-3D-MONKEY" if proc != "cnc" else "JLC-CNC-AL6061", "Watertight 2-manifold STL+3MF included"])
    writer.writerow([3, "Fastener", "Machine Screw Pan-Head", f"M3x{int(chosen_screw_len)}mm Stainless 304", n_holes * quantity, "TBD_LCSC_M3_SCREW", f"Verified >= {min_req_screw:.1f}mm (PCB+standoff+engagement)"])
    if proc in ("fdm", "sla", "mjf", "injection"):
        writer.writerow([4, "Fastener", "Brass Heat-Set Threaded Insert", "M3xOD5.0xL4.0mm Knurled Brass", n_holes * quantity, "TBD_LCSC_M3_INSERT", "Press-fit into shell boss"])
    else:
        writer.writerow([4, "Fastener", "CNC Tapped Blind Hole", "M3x0.5 ISO Thread Depth 5mm", n_holes * quantity, "N/A_INTEGRAL_CNC", "Direct CNC tapping in AL6061 boss"])
    writer.writerow([5, "Fastener", "Nylon/Brass PCB Standoff Spacer", f"M3 H={standoff_height_mm:.1f}mm", n_holes * quantity, "TBD_LCSC_M3_STANDOFF", "Maintains bottom-side clearance"])
    if proc == "cnc":
        writer.writerow([6, "Thermal", "Silicone Thermal Interface Pad", "15x15x1.0mm 3.0W/mK", quantity, "TBD_LCSC_TIM_3WMK", "Bridges primary IC hotspot to CNC pedestal"])

    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
        zf.write(stl_path, arcname="enclosure_tray.stl")
        zf.write(threemf_path, arcname="enclosure_assembly.3mf")
        zf.writestr("assembly_bom.csv", csv_buf.getvalue().encode("utf-8-sig"))
        zf.writestr("wall_thickness_report.json", json.dumps(dfam_report, ensure_ascii=False, indent=2).encode("utf-8"))

    return {"zip_path": str(zip_path), "manifest": manifest}


def run_ci_gate(
    project_path: Path,
    out_dir: Path,
    *,
    process: str = "fdm",
    wall_thickness_mm: float = 2.0,
    clearance_mm: float = 1.0,
    ambient_c: float = 25.0,
    batch_qty: int = 1,
    emit_sarif: bool = True,
    emit_jlc_bundle: bool = True,
) -> dict[str, Any]:
    """Run zero-build123d CI/Agent downstream gate -> STL/3MF/HTML + SARIF 2.1.0 + jlc_order.zip."""
    project_path = Path(project_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = str(process).lower()

    is_snapshot = project_path.is_file() and project_path.suffix.lower() == ".json"
    if is_snapshot:
        snap = json.loads(project_path.read_text(encoding="utf-8"))
        board_id = str(snap.get("id") or project_path.stem)
        outline = [(float(p[0]), float(p[1])) for p in snap.get("outline_points_mm") or []]
        comps = list(snap.get("components") or [])
        holes = list(snap.get("mounting_holes_mm") or [])
        layers = int(snap.get("pcb_layers") or 4)
        lite_res = build_lite_enclosure_from_snapshot(
            project_path, out_dir / "lite", process=proc, wall_mm=wall_thickness_mm, clearance_mm=clearance_mm
        )
        artifact_uri = project_path.name
    else:
        from .eprj3_io import EpcbDocument

        lite_res = build_lite_enclosure_from_eprj3(
            project_path, out_dir / "lite", process=proc, wall_mm=wall_thickness_mm, clearance_mm=clearance_mm
        )
        epcb2 = Path(lite_res["epcb2_path"])
        doc = EpcbDocument.load(epcb2)
        board_id = lite_res["board_id"]
        outline = doc.get_board_outline_mm()
        comps = doc.list_components()
        holes = doc.list_mounting_holes_mm()
        layers = 4
        artifact_uri = epcb2.name

    xs = [p[0] for p in outline] if outline else [0.0, 60.0]
    ys = [p[1] for p in outline] if outline else [0.0, 40.0]
    bw, bh = max(10.0, max(xs) - min(xs)), max(10.0, max(ys) - min(ys))

    stl_path = Path(lite_res["paths"]["stl"])
    threemf_path = Path(lite_res["paths"]["threemf"])
    dfam = analyze_enclosure_dfam_and_quote([stl_path], process=proc, quantity=batch_qty)
    th = solve_enclosure_thermal(
        comps,
        (bw, bh),
        float(lite_res["tray"]["inner_height_mm"]),
        float(wall_thickness_mm),
        process=proc,
        pcb_layers=layers,
        ambient_c=ambient_c,
        tim_pedestal_enabled=(proc == "cnc"),
    )

    findings: list[dict[str, Any]] = []
    min_wall = PROCESS_MIN_WALL_MM.get(proc, 1.2)
    if float(wall_thickness_mm) + 1e-6 < min_wall:
        findings.append(
            {
                "rule_id": "S2E001",
                "level": "error",
                "severity": "P0",
                "designator": "ENCLOSURE_WALL",
                "pcb_xy_mm": [round(0.5 * bw, 2), round(0.5 * bh, 2)],
                "message": f"Wall thickness {wall_thickness_mm:.2f} mm is below {proc.upper()} minimum {min_wall:.2f} mm",
            }
        )
    if not lite_res["tray"]["topology"]["is_watertight_manifold"]:
        findings.append(
            {
                "rule_id": "S2E004",
                "level": "error",
                "severity": "P0",
                "designator": "ENCLOSURE_MESH",
                "pcb_xy_mm": [0.0, 0.0],
                "message": "Enclosure mesh failed watertight 2-manifold topology check",
            }
        )
    if bool(th.get("thermal_hdt_warning")):
        hottest = str(th.get("hottest_designator") or "U1")
        findings.append(
            {
                "rule_id": "S2E002",
                "level": "error",
                "severity": "P0",
                "designator": hottest,
                "pcb_xy_mm": [round(float(x), 2) for x in (th.get("hotspot_centroid_xy_mm") or [0.0, 0.0])],
                "message": f"Enclosure wall temp {th.get('max_wall_c'):.1f} C exceeds {proc.upper()} HDT {th.get('hdt_c')} C (hottest: {hottest} at {th.get('max_tj_c'):.1f} C)",
            }
        )
    elif float(th.get("max_tj_c") or 0.0) >= 95.0:
        hottest = str(th.get("hottest_designator") or "U1")
        findings.append(
            {
                "rule_id": "S2E006",
                "level": "warning",
                "severity": "P1",
                "designator": hottest,
                "pcb_xy_mm": [round(float(x), 2) for x in (th.get("hotspot_centroid_xy_mm") or [0.0, 0.0])],
                "message": f"Estimated junction temp {th.get('max_tj_c'):.1f} C (+/-{th.get('max_tj_error_band_c'):.1f} C) approaches 105 C limit",
            }
        )
    if str(dfam.get("risk_level") or "LOW").upper() == "HIGH":
        findings.append(
            {
                "rule_id": "S2E005",
                "level": "warning",
                "severity": "P1",
                "designator": "ENCLOSURE_DFAM",
                "pcb_xy_mm": [round(0.5 * bw, 2), round(0.5 * bh, 2)],
                "message": f"DfAM flagged HIGH risk (min wall={dfam.get('min_wall_thickness_mm')} mm, overhang={dfam.get('overhang_area_mm2')} mm2)",
            }
        )

    p0_count = sum(1 for f in findings if f.get("severity") == "P0")
    sarif_path = None
    if emit_sarif:
        sarif_doc = findings_to_sarif(findings, artifact_uri=artifact_uri)
        sarif_errs = validate_sarif_210(sarif_doc)
        if sarif_errs:
            raise RuntimeError(f"Generated invalid SARIF 2.1.0: {sarif_errs}")
        sarif_path = out_dir / "shell2eprj.sarif.json"
        sarif_path.write_text(json.dumps(sarif_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    bundle_path = None
    bundle_error = None
    if emit_jlc_bundle and float(wall_thickness_mm) + 1e-6 >= min_wall and lite_res["tray"]["topology"]["is_watertight_manifold"]:
        b_res = build_jlc_order_bundle(
            out_dir / "jlc_order.zip",
            board_id=board_id,
            process=proc,
            wall_thickness_mm=wall_thickness_mm,
            stl_path=stl_path,
            threemf_path=threemf_path,
            dfam_report=dfam,
            tray_topology=lite_res["tray"]["topology"],
            mounting_hole_count=len(holes) or 4,
            quantity=batch_qty,
            pcb_component_count=len(comps),
        )
        bundle_path = b_res["zip_path"]
    elif emit_jlc_bundle:
        bundle_error = "Blocked jlc_order.zip packaging due to P0 wall-thickness or manifold violation"

    exit_code = 2 if p0_count > 0 else 0
    receipt = {
        "schema": "shell2eprj.ci_gate.v1",
        "intent_schema_id": SHELL_INTENT_SCHEMA_ID,
        "board_id": board_id,
        "process": proc,
        "exit_code": exit_code,
        "p0_count": p0_count,
        "finding_count": len(findings),
        "watertight_manifold": bool(lite_res["tray"]["topology"]["is_watertight_manifold"]),
        "volume_cm3": lite_res["tray"]["topology"]["volume_cm3"],
        "max_tj_c": round(float(th.get("max_tj_c") or 0.0), 2),
        "dfam_risk": dfam.get("risk_level"),
        "bundle_error": bundle_error,
        "paths": {
            "sarif": str(sarif_path) if sarif_path else None,
            "jlc_order_zip": bundle_path,
            "stl": str(stl_path),
            "threemf": str(threemf_path),
            "webgl_html": lite_res["paths"]["webgl_html"],
        },
        "findings": findings,
    }
    (out_dir / "ci_gate_receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt
