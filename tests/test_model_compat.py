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
assert names == ["shell2eprj_audit_3d", "shell2eprj_import_shell",
                 "shell2eprj_build_enclosure", "shell2eprj_resolve_conflict",
                 "shell2eprj_inspect_eprj3"], names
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

print("MODEL_COMPAT_OK")
