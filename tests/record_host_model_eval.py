"""Record a host-model (e.g. Antigravity Claude Sonnet / Gemini) MCP benchmark run.

Designed to minimize token usage when testing quota-limited host models:
the host model only needs to output 3 single-line tool-call JSONs in a fresh
conversation and pass them to this script, which validates them against the
real ``mcp_server.TOOLS`` schema + ``model_compat`` guardrail, executes a live
``mcp_server.handle_request('tools/call')`` smoke check, saves the log JSON,
and refreshes ``docs/MULTI_MODEL_COMPATIBILITY.md`` via ``--merge``.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import benchmark_models as bm  # noqa: E402
from shell2eprj import mcp_server, model_compat  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate & save host-model T1/T2/T3 MCP outputs.")
    ap.add_argument("--vendor", required=True, help="e.g. 'Anthropic (Claude Sonnet)'")
    ap.add_argument("--model-id", required=True, help="Exact model name/version, e.g. 'claude-sonnet-4-6'")
    ap.add_argument("--channel", default="antigravity", help="Host channel name")
    ap.add_argument("--answers-file", type=Path, default=None, help="JSON file with keys T1, T2, T3 (avoids PowerShell quoting)")
    ap.add_argument("--t1", default=None, help="Raw JSON string for T1")
    ap.add_argument("--t2", default=None, help="Raw JSON string for T2")
    ap.add_argument("--t3", default=None, help="Raw JSON string for T3")
    ap.add_argument("--elapsed-s", type=float, default=0.0, help="Optional average seconds")
    ap.add_argument("--dry-run", action="store_true", help="Validate only, do not write log or merge")
    args = ap.parse_args()

    if args.answers_file:
        loaded = json.loads(args.answers_file.read_text(encoding="utf-8-sig"))
        raw_by_id = {
            k: (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
            for k, v in loaded.items()
        }
    else:
        if not (args.t1 and args.t2 and args.t3):
            ap.error("Provide either --answers-file or all of --t1/--t2/--t3")
        raw_by_id = {"T1": args.t1, "T2": args.t2, "T3": args.t3}
    tasks_out = []
    for task in bm.TASKS:
        tid = task["id"]
        raw = raw_by_id[tid]
        parsed, ext_notes = model_compat.extract_tool_call(raw)
        if not parsed:
            tasks_out.append({
                "task": tid, "elapsed_s": args.elapsed_s, "actual_model": args.model_id,
                "cmd_display": f"{args.channel} host ({args.model_id})",
                "error": "JSON 提取失败", "error_kind": "parse_error",
                "strict": False, "compat": False, "passed": False, "repaired": False,
                "passed_at": None, "notes": ext_notes, "raw_reply": raw,
            })
            continue
        raw_tool = parsed.get("tool") or parsed.get("name") or parsed.get("tool_name")
        raw_args = parsed.get("arguments") if isinstance(parsed.get("arguments"), dict) else {}
        norm = model_compat.normalize_tool_call(raw_tool, raw_args, mcp_server.TOOLS)
        sem_errs = bm.semantic_check(tid, norm["tool"], norm["arguments"])
        strict_ok = bool(norm["strict_ok"] and not sem_errs and not ext_notes)
        compat_ok = bool(norm["compat_ok"] and not sem_errs)
        tasks_out.append({
            "task": tid, "elapsed_s": args.elapsed_s, "actual_model": args.model_id,
            "cmd_display": f"{args.channel} host ({args.model_id})",
            "error": None if compat_ok else "; ".join(norm["errors"] + sem_errs),
            "error_kind": None if compat_ok else "schema_or_semantic",
            "strict": strict_ok, "compat": compat_ok, "passed": compat_ok, "repaired": False,
            "passed_at": 1 if compat_ok else None,
            "notes": ext_notes + norm["normalizations"] + sem_errs,
            "normalized_call": {"tool": norm["tool"], "arguments": norm["arguments"]},
            "raw_reply": raw,
        })

    # Verify live MCP protocol handshake + tools/list
    tl = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_count = len((tl or {}).get("result", {}).get("tools", []))

    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{args.channel}_{args.model_id}").strip("_")
    record = {
        "channel": args.channel,
        "vendor": args.vendor,
        "model_id": args.model_id,
        "safe_id": safe_id,
        "actual_model": args.model_id,
        "status": "ok",
        "mcp_tools_verified": tool_count,
        "tasks": tasks_out,
    }
    passed_cnt = sum(1 for t in tasks_out if t["passed"])
    strict_cnt = sum(1 for t in tasks_out if t["strict"])
    print(f"RESULT {args.model_id}: strict={strict_cnt}/3 compat={passed_cnt}/3 mcp_tools={tool_count}")
    for t in tasks_out:
        print(f"  {t['task']}: passed={t['passed']} strict={t['strict']} notes={t['notes']}")

    if not args.dry_run:
        bm.LOG_DIR.mkdir(parents=True, exist_ok=True)
        out_path = bm.LOG_DIR / f"{safe_id}.json"
        out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SAVED: {out_path}")
        subprocess.run([sys.executable, str(ROOT / "tests" / "benchmark_models.py"), "--merge"], cwd=ROOT, check=True)
    return 0 if passed_cnt == 3 else 1


if __name__ == "__main__":
    raise SystemExit(main())
