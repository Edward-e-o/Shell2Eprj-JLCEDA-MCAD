"""Zero-dependency stdio MCP server for shell2eprj.

Implements JSON-RPC 2.0 over the MCP 2024-11-05 stdio line protocol using only
the Python standard library. Every diagnostic message goes to stderr so that
stdout stays a clean stream of single-line JSON responses.
"""

from __future__ import annotations

import json
import sys
import traceback

SERVER_NAME = "shell2eprj"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"

# --------------------------------------------------------------------------- #
# Tool schemas
# --------------------------------------------------------------------------- #

TOOLS = [
    {
        "name": "shell2eprj_audit_3d",
        "description": (
            "Audit the 3D model chain of an EasyEDA Pro project (.eprj3), optionally "
            "including a shell STEP and an imported board STEP, and report clearance "
            "and DRC issues."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "shell_step_path": {"type": "string", "description": "Optional shell STEP model."},
                "board_step_path": {"type": "string", "description": "Optional board STEP model."},
                "run_client_drc": {
                    "type": "boolean",
                    "description": "Run the EDA client DRC as part of the audit.",
                    "default": False,
                },
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_import_shell",
        "description": (
            "Import an external shell STEP model into an EasyEDA Pro project as the "
            "enclosure base, keeping a configurable wall clearance."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "shell_step_path": {"type": "string", "description": "Source shell STEP model."},
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "wall_clearance_mm": {
                    "type": "number",
                    "description": "Clearance from the shell wall in millimetres.",
                },
                "run_client_drc": {
                    "type": "boolean",
                    "description": "Run the EDA client DRC after import.",
                    "default": False,
                },
            },
            "required": ["shell_step_path", "eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_build_enclosure",
        "description": (
            "Generate an enclosure (notches, snap fit, hex vents) for an EasyEDA Pro "
            "project and write the resulting models to out_dir."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "out_dir": {"type": "string", "description": "Output directory for generated models."},
                "auto_notch_sunken": {"type": "boolean"},
                "enable_snap_fit": {"type": "boolean"},
                "enable_hex_vents": {"type": "boolean"},
                "wall_thickness_mm": {"type": "number"},
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_resolve_conflict",
        "description": (
            "Resolve a height conflict between the shell and the board by either "
            "modifying the shell or moving a component."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "out_dir": {"type": "string", "description": "Output directory for generated models."},
                "target_max_top_mm": {"type": "number"},
                "strategy": {"type": "string", "enum": ["modify-shell", "move-component"]},
            },
            "required": ["eprj3_path", "out_dir", "target_max_top_mm", "strategy"],
            "additionalProperties": False,
        },
    },
]

# MCP tool name -> shell2eprj.workflow function name
TOOL_FUNCTIONS = {
    "shell2eprj_audit_3d": "audit_3d_project",
    "shell2eprj_import_shell": "import_shell_to_eprj3",
    "shell2eprj_build_enclosure": "build_dual_enclosure",
    "shell2eprj_resolve_conflict": "resolve_eco_conflict",
}

_SCHEMA_BY_TOOL = {tool["name"]: tool["inputSchema"] for tool in TOOLS}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def log(message: str) -> None:
    """Write a diagnostic line to stderr (never stdout)."""
    print(f"[{SERVER_NAME}] {message}", file=sys.stderr, flush=True)


def _error(req_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _result(req_id, result) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _filter_arguments(tool_name: str, arguments: dict) -> dict:
    schema = _SCHEMA_BY_TOOL.get(tool_name, {})
    allowed = set(schema.get("properties", {}))
    return {key: value for key, value in arguments.items() if key in allowed}


def _call_tool(name: str, arguments: dict) -> dict:
    """Dispatch a tools/call to the lazily imported workflow function."""
    func_name = TOOL_FUNCTIONS.get(name)
    if func_name is None:
        raise ValueError(f"Unknown tool: {name}")

    from shell2eprj import workflow  # lazy import keeps startup cheap

    func = getattr(workflow, func_name, None)
    if func is None:
        raise AttributeError(f"shell2eprj.workflow has no function '{func_name}'")

    result = func(**_filter_arguments(name, arguments))
    payload = {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}],
               "isError": False}
    return payload


# --------------------------------------------------------------------------- #
# Request handling
# --------------------------------------------------------------------------- #

def handle_request(req: dict) -> dict | None:
    """Pure request handler: return a JSON-RPC response, or None for notifications."""
    if not isinstance(req, dict):
        return _error(None, -32600, "Invalid Request: expected a JSON object")

    method = req.get("method")
    has_id = "id" in req
    req_id = req.get("id")

    # Notifications (no id) are never answered.
    if not has_id or (isinstance(method, str) and method.startswith("notifications/")):
        if method in ("notifications/initialized", None):
            return None
        if not has_id:
            return None

    if method == "initialize":
        return _result(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })

    if method == "ping":
        return _result(req_id, {})

    if method == "tools/list":
        return _result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return _error(req_id, -32602, "Invalid params: 'arguments' must be an object")
        try:
            tool_result = _call_tool(name, arguments)
        except Exception as exc:  # surfaced to the client, never crashes the loop
            log(f"tool '{name}' failed: {exc}")
            log(traceback.format_exc())
            tool_result = {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                "isError": True,
            }
        return _result(req_id, tool_result)

    if not has_id:
        return None
    return _error(req_id, -32601, f"Method not found: {method}")

def main() -> int:
    """Read JSON-RPC requests line by line from stdin, write responses to stdout."""
    try:
        sys.stdin.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass

    log("MCP stdio server started")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            response = _error(None, -32700, f"Parse error: {exc}")
        else:
            try:
                response = handle_request(request)
            except Exception as exc:  # never let the loop die
                log(f"unhandled error: {exc}")
                log(traceback.format_exc())
                response = _error(request.get("id") if isinstance(request, dict) else None,
                                  -32603, f"Internal error: {exc}")

        if response is None:
            continue
        sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
        sys.stdout.flush()

    log("MCP stdio server stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
