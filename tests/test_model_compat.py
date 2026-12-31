"""Focused self-check for shell2eprj.model_compat + MCP integration."""

from __future__ import annotations

import json
import sys

from shell2eprj import mcp_server, model_compat, workflow
from shell2eprj.model_compat import extract_tool_call, normalize_tool_call

TOOLS = mcp_server.TOOLS

# ---------------------------------------------------------------- 1. messy ---
raw = (
    "<think>推理: 用户要改壳</think>\n"
    "```json\n"
    '{"tool":"build_enclosure","arguments":{'
    '"project_path":"C:/a.eprj3","output_dir":"C:/out",'
    '"wall_thickness":"2.0mm","auto_notch":"true"}}\n'
    "```"
)
parsed, notes = extract_tool_call(raw)
assert notes, notes
assert parsed["tool"] == "build_enclosure", parsed
res = normalize_tool_call(parsed["tool"], parsed["arguments"], TOOLS)
assert res["strict_ok"] is False, res
assert res["compat_ok"] is True, res
assert res["tool"] == "shell2eprj_build_enclosure", res
assert res["arguments"]["wall_thickness_mm"] == 2.0, res["arguments"]
assert res["arguments"]["auto_notch_sunken"] is True, res["arguments"]
assert res["arguments"]["eprj3_path"] == "C:/a.eprj3"
assert res["arguments"]["out_dir"] == "C:/out"

# ------------------------------------------------- 2. strict, clean payload ---
clean = {"tool": "shell2eprj_build_enclosure",
         "arguments": {"eprj3_path": "C:/a.eprj3", "out_dir": "C:/out"}}
res2 = normalize_tool_call(clean["tool"], clean["arguments"], TOOLS)
assert res2["strict_ok"] is True, res2
assert res2["compat_ok"] is True, res2
assert res2["normalizations"] == [], res2
assert res2["errors"] == [] and res2["repair_hint"] == ""

# ------------------------------------------- 2b. hyphen alias / OpenAI style ---
assert normalize_tool_call("audit-3d", {"eprj3": "C:/a.eprj3"}, TOOLS)["compat_ok"]
openai = '{"function":{"name":"import-shell","arguments":"{\\"shell_step_path\\":\\"C:/s.step\\",\\"eprj3_path\\":\\"C:/a.eprj3\\"}"}}'
parsed2, _ = extract_tool_call(openai)
assert parsed2["arguments"]["eprj3_path"] == "C:/a.eprj3", parsed2
r2b = normalize_tool_call(parsed2["tool"], parsed2["arguments"], TOOLS)
assert r2b["tool"] == "shell2eprj_import_shell" and r2b["compat_ok"], r2b

# --------------------------------------------------- 2c. enum + trailing comma ---
enum_raw = 'Sure! {"tool": "resolve_conflict", "arguments": {"project": "C:\\\\a.eprj3", "dir": "C:/out", "target_max_top": "6.5 mm", "strategy": "改壳开窗",},}'
parsed3, _ = extract_tool_call(enum_raw)
assert parsed3 is not None, enum_raw
r3 = normalize_tool_call(parsed3["tool"], parsed3["arguments"], TOOLS)
assert r3["compat_ok"] is True, r3
assert r3["arguments"]["strategy"] == "modify-shell", r3
assert r3["arguments"]["target_max_top_mm"] == 6.5
assert r3["arguments"]["eprj3_path"] == "C:/a.eprj3", r3
assert any("strategy" in note for note in r3["normalizations"]), r3

# hard failure -> repair hint lists the missing field
bad = normalize_tool_call("build_enclosure", {"eprj3_path": "C:/a.eprj3"}, TOOLS)
assert bad["compat_ok"] is False and "out_dir" in bad["repair_hint"], bad

# ------------------------------------------------------ 3. JSON-RPC surface ---
init = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
assert init["result"]["protocolVersion"] == "2024-11-05", init

listing = mcp_server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
names = [tool["name"] for tool in listing["result"]["tools"]]
assert names == ["check", "shell_form", "copper_check",
                 "shell2eprj_audit_3d", "shell2eprj_import_shell",
                 "shell2eprj_build_enclosure", "shell2eprj_resolve_conflict",
                 "shell2eprj_inspect_eprj3", "shell2eprj_gate_check",
                 "shell2eprj_export_step", "design_enclosure",
                 "heal", "eco_update", "pareto", "co_design", "sim_fem",
                 "lite_shell", "ci_gate", "eco_impact"], names
ci_gate_schema = [t for t in listing["result"]["tools"] if t["name"] == "ci_gate"][0]["inputSchema"]
assert ci_gate_schema.get("$id") == "https://shell2eprj.dev/schemas/shell-intent.v1.schema.json", ci_gate_schema

res_list = mcp_server.handle_request({"jsonrpc": "2.0", "id": 20, "method": "resources/list"})
res_uris = [r["uri"] for r in res_list["result"]["resources"]]
assert "shell2eprj://schemas/shell2eprj-check.v1" in res_uris, res_uris
assert "shell2eprj://schemas/shell-intent.v1" in res_uris, res_uris
res_read = mcp_server.handle_request({"jsonrpc": "2.0", "id": 21, "method": "resources/read", "params": {"uri": "shell2eprj://schemas/shell-intent.v1"}})
schema_obj = json.loads(res_read["result"]["contents"][0]["text"])
assert schema_obj["$id"] == "https://shell2eprj.dev/schemas/shell-intent.v1.schema.json", schema_obj
# Verify v5.0 Chinese aliases normalize cleanly
r_v5 = normalize_tool_call("三灯体检", {"project_path": "C:/a.eprj3"}, TOOLS)
assert r_v5["compat_ok"] is True and r_v5["tool"] == "check", r_v5
resolve_schema = [t for t in listing["result"]["tools"]
                  if t["name"] == "shell2eprj_resolve_conflict"][0]["inputSchema"]
assert "shell_step_path" in resolve_schema["properties"]

captured = {}


def _fake_build(**kwargs):
    captured.update(kwargs)
    return {"ok": True, "status": "built"}


original = getattr(workflow, "build_dual_enclosure", None)
workflow.build_dual_enclosure = _fake_build
try:
    call = mcp_server.handle_request({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "build-enclosure", "arguments": {
            "project_path": "C:\\work\\a.eprj3",
            "output_dir": "C:/out",
            "wall_thickness": "2.0mm",
            "auto_notch": "yes",
            "hallucinated_key": 1,
        }},
    })
finally:
    if original is not None:
        workflow.build_dual_enclosure = original

result = call["result"]
assert result["isError"] is False, result
payload = json.loads(result["content"][0]["text"])
assert payload["ok"] is True
assert payload["_compat_normalizations"], payload
assert captured["wall_thickness_mm"] == 2.0, captured
assert captured["auto_notch_sunken"] is True, captured
assert captured["eprj3_path"] == "C:/work/a.eprj3", captured
assert "hallucinated_key" not in captured

bad_call = mcp_server.handle_request({
    "jsonrpc": "2.0", "id": 4, "method": "tools/call",
    "params": {"name": "build_enclosure", "arguments": {"project_path": "C:/a.eprj3"}},
})
assert bad_call["result"]["isError"] is True, bad_call
assert "out_dir" in bad_call["result"]["content"][0]["text"], bad_call

# ------------------------------------------- 4. gate-check alias + shell-less ---
gate_alias = normalize_tool_call(
    "gate-check",
    {"project": "C:/work/board.eprj3", "dir": "C:/gate_out", "min_coverage": "0.9"},
    TOOLS,
)
assert gate_alias["tool"] == "shell2eprj_gate_check", gate_alias
assert gate_alias["compat_ok"] is True, gate_alias
assert gate_alias["arguments"]["eprj3_path"] == "C:/work/board.eprj3", gate_alias
assert gate_alias["arguments"]["out_dir"] == "C:/gate_out", gate_alias
assert gate_alias["arguments"]["min_coverage_ratio"] == 0.9, gate_alias

assert normalize_tool_call("出厂门禁", {"board_path": "C:/a.eprj3", "output_dir": "C:/out"}, TOOLS)["tool"] == "shell2eprj_gate_check"

gate_missing = normalize_tool_call("gate-check", {"project": "C:/a.eprj3"}, TOOLS)
assert gate_missing["compat_ok"] is False, gate_missing
assert "out_dir" in gate_missing["repair_hint"], gate_missing

gate_captured = {}


def _fake_gate(**kwargs):
    gate_captured.update(kwargs)
    return {
        "gate_passed": True,
        "status": "PASS",
        "coverage_ratio": 1.0,
        "reasons": [],
        "fix_suggestions": [],
        "report_paths": {"json": "C:/out/gate_report.json",
                         "markdown": "C:/out/gate_report.md",
                         "html": "C:/out/gate_report.html"},
    }


original_gate = getattr(workflow, "gate_check_project", None)
workflow.gate_check_project = _fake_gate
try:
    gate_call = mcp_server.handle_request({
        "jsonrpc": "2.0", "id": 5, "method": "tools/call",
        "params": {"name": "gate-check", "arguments": {
            "project": "C:/work/board.eprj3",
            "output_dir": "C:/work/gate_out",
            "min_coverage": "0.9",
        }},
    })
finally:
    if original_gate is not None:
        workflow.gate_check_project = original_gate

gate_result = gate_call["result"]
assert gate_result["isError"] is False, gate_result
gate_payload = json.loads(gate_result["content"][0]["text"])
assert gate_payload["gate_passed"] is True, gate_payload
assert gate_payload["report_paths"]["markdown"].endswith("gate_report.md"), gate_payload
assert gate_captured["eprj3_path"] == "C:/work/board.eprj3", gate_captured
assert gate_captured["out_dir"] == "C:/work/gate_out", gate_captured
assert gate_captured["min_coverage_ratio"] == 0.9, gate_captured
assert "shell_step_path" not in gate_captured, gate_captured

gate_bad_call = mcp_server.handle_request({
    "jsonrpc": "2.0", "id": 6, "method": "tools/call",
    "params": {"name": "gate-check", "arguments": {"project": "C:/a.eprj3"}},
})
assert gate_bad_call["result"]["isError"] is True, gate_bad_call
assert "out_dir" in gate_bad_call["result"]["content"][0]["text"], gate_bad_call

assert normalize_tool_call("自愈", {"project": "C:/a.eprj3"}, TOOLS)["tool"] == "heal"
assert normalize_tool_call("增量更新", {"project": "C:/a.eprj3", "dir": "C:/out"}, TOOLS)["tool"] == "eco_update"

# ------------------------------------------- 5. v3.0 pareto & co_design ---
par_norm = normalize_tool_call(
    "多方案优化",
    {"project": "C:/work/board.eprj3", "shrink_pct": "20", "power_mult": "2.0"},
    TOOLS,
)
assert par_norm["tool"] == "pareto" and par_norm["compat_ok"] is True, par_norm
assert par_norm["arguments"]["eprj3_path"] == "C:/work/board.eprj3"
assert par_norm["arguments"]["shrink_target_pct"] == 20.0
assert par_norm["arguments"]["power_multiplier"] == 2.0

cd_norm = normalize_tool_call(
    "正向协同",
    {"input": "C:/work/spec.json", "output_dir": "C:/work/cd_out", "process": "3d打印", "auto_relocate": "yes"},
    TOOLS,
)
assert cd_norm["tool"] == "co_design" and cd_norm["compat_ok"] is True, cd_norm
assert cd_norm["arguments"]["input_json"] == "C:/work/spec.json"
assert cd_norm["arguments"]["out_dir"] == "C:/work/cd_out"
assert cd_norm["arguments"]["process"] == "fdm"
assert cd_norm["arguments"]["auto_relocate_overflow"] is True

cd_bad = normalize_tool_call("co-design", {"input": "C:/work/spec.json"}, TOOLS)
assert cd_bad["compat_ok"] is False and "out_dir" in cd_bad["repair_hint"], cd_bad

fem_norm = normalize_tool_call("三维热力仿真", {"project": "C:/work/b.eprj3", "output_dir": "C:/work/fem", "process": "铝壳"}, TOOLS)
assert fem_norm["tool"] == "sim_fem" and fem_norm["compat_ok"] is True, fem_norm
assert fem_norm["arguments"]["process"] == "cnc"

print("MODEL_COMPAT_OK")
