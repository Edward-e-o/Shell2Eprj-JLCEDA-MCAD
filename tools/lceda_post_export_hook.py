"""Drop-in post-export hook for lceda-pro CLI, easyeda-agent, and jlcmcp pipelines.

Accepts either:
  1. Direct CLI flags: ``python tools/lceda_post_export_hook.py --project board.eprj3 --out-dir out``
  2. A ``shell-intent.v1`` JSON file: ``python tools/lceda_post_export_hook.py --intent intent.json``

Emits compact JSON receipt to stdout and exits with code 0 (clean) or 2 (P0 mechanical/thermal blocker).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from shell2eprj.ecosystem_gate import SCHEMAS_DIR, run_ci_gate, validate_against_schema  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Shell2Eprj post-export hook for lceda-pro / easyeda-agent / jlcmcp")
    parser.add_argument("--intent", help="Path to shell-intent.v1 JSON payload")
    parser.add_argument("--project", help="Path to .eprj3 or board_snapshot.json")
    parser.add_argument("--out-dir", default="out_shell2eprj_hook", help="Output artifacts directory")
    parser.add_argument("--process", default="fdm", choices=["fdm", "sla", "mjf", "cnc", "injection"])
    parser.add_argument("--wall-mm", type=float, default=2.0)
    args = parser.parse_args(argv)

    if args.intent:
        intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
        schema = json.loads((SCHEMAS_DIR / "shell-intent.v1.schema.json").read_text(encoding="utf-8"))
        errs = validate_against_schema(intent, schema)
        if errs:
            print(json.dumps({"ok": False, "schema_errors": errs}, ensure_ascii=False))
            return 2
        proj = Path(intent["project_path"])
        out_dir = Path(intent.get("out_dir") or args.out_dir)
        proc = str(intent["process"])
        wall = float(intent.get("wall_thickness_mm", 2.0))
        clr = float(intent.get("clearance_mm", 1.0))
        qty = int(intent.get("batch_qty", 1))
        amb = float(intent.get("ambient_c", 25.0))
        emit_sarif = bool(intent.get("emit_sarif", True))
        emit_bundle = bool(intent.get("emit_jlc_bundle", True))
    else:
        if not args.project:
            parser.error("Provide either --intent <shell-intent.v1.json> or --project <path>")
        proj = Path(args.project)
        out_dir = Path(args.out_dir)
        proc = args.process
        wall = args.wall_mm
        clr = 1.0
        qty = 1
        amb = 25.0
        emit_sarif = True
        emit_bundle = True

    res = run_ci_gate(
        proj,
        out_dir,
        process=proc,
        wall_thickness_mm=wall,
        clearance_mm=clr,
        ambient_c=amb,
        batch_qty=qty,
        emit_sarif=emit_sarif,
        emit_jlc_bundle=emit_bundle,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return int(res["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
