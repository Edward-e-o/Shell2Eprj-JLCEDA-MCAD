"""Cross-model tolerance layer ("跨模型容错") for the shell2eprj MCP server.

Pure Python standard library only. Two public entry points:

* :func:`extract_tool_call` -- recover a ``{"tool": ..., "arguments": {...}}``
  payload from arbitrary model output: reasoning tags, markdown fences, chatty
  prose, trailing commas, or an OpenAI-style ``function`` envelope.
* :func:`normalize_tool_call` -- map tool/key aliases, repair units and types,
  then report ``strict_ok`` (raw call already matched the schema exactly) and
  ``compat_ok`` (usable after safe repairs) plus an auditable repair list.

Every repair is recorded in ``normalizations`` so callers can log it, and every
remaining hard failure is recorded in ``errors`` and summarised in
``repair_hint`` (bilingual) so the model can self-correct in one round trip.
"""

from __future__ import annotations

import json
import re

__all__ = [
    "TOOL_ALIASES",
    "ARG_ALIASES",
    "ENUM_ALIASES",
    "extract_tool_call",
    "normalize_tool_call",
]

# --------------------------------------------------------------------------- #
# Alias tables
# --------------------------------------------------------------------------- #

TOOL_ALIASES = {
    "audit_3d": "shell2eprj_audit_3d",
    "audit_3d_project": "shell2eprj_audit_3d",
    "import_shell": "shell2eprj_import_shell",
    "import_shell_to_eprj3": "shell2eprj_import_shell",
    "build_enclosure": "shell2eprj_build_enclosure",
    "build_dual_enclosure": "shell2eprj_build_enclosure",
    "resolve_conflict": "shell2eprj_resolve_conflict",
    "resolve_eco_conflict": "shell2eprj_resolve_conflict",
    "inspect_eprj3": "shell2eprj_inspect_eprj3",
    "inspect_eprj3_project": "shell2eprj_inspect_eprj3",
    "inspect_pcb": "shell2eprj_inspect_eprj3",
    "inspect": "shell2eprj_inspect_eprj3",
    "gate_check": "shell2eprj_gate_check",
    "gate-check": "shell2eprj_gate_check",
    "pre_order_check": "shell2eprj_gate_check",
    "preorder_gate": "shell2eprj_gate_check",
    "出厂门禁": "shell2eprj_gate_check",
    "无壳检查": "shell2eprj_gate_check",
    "export_step": "shell2eprj_export_step",
    "export-step": "shell2eprj_export_step",
    "safe_export_step": "shell2eprj_export_step",
    "export_step_with_self_check": "shell2eprj_export_step",
    "导出自检": "shell2eprj_export_step",
    "带自检导出": "shell2eprj_export_step",
    "安全导出": "shell2eprj_export_step",
    "autopilot": "design_enclosure",
    "shell2eprj_autopilot": "design_enclosure",
    "shell2eprj_design_enclosure": "design_enclosure",
    "design-enclosure": "design_enclosure",
    "一键外壳": "design_enclosure",
    "自动生成外壳": "design_enclosure",
    "shell2eprj_heal": "heal",
    "heal_enclosure": "heal",
    "ecip_heal": "heal",
    "自愈": "heal",
    "自动修复": "heal",
    "外壳自愈": "heal",
    "shell2eprj_eco": "eco_update",
    "shell2eprj_eco_update": "eco_update",
    "eco": "eco_update",
    "eco-update": "eco_update",
    "增量更新": "eco_update",
    "增量eco": "eco_update",
    "pareto_coopt": "pareto",
    "shell2eprj_pareto": "pareto",
    "多方案优化": "pareto",
    "帕累托": "pareto",
    "co-design": "co_design",
    "codesign": "co_design",
    "shell2eprj_co_design": "co_design",
    "正向协同": "co_design",
    "整机生成": "co_design",
    "sim-fem": "sim_fem",
    "3d_fem": "sim_fem",
    "fem": "sim_fem",
    "shell2eprj_sim_fem": "sim_fem",
    "lite-shell": "lite_shell",
    "shell2eprj_lite_shell": "lite_shell",
    "轻量外壳": "lite_shell",
    "零依赖出壳": "lite_shell",
    "ci-gate": "ci_gate",
    "shell2eprj_ci_gate": "ci_gate",
    "sarif": "ci_gate",
    "jlc_bundle": "ci_gate",
    "生态门禁": "ci_gate",
    "eco-impact": "eco_impact",
    "shell2eprj_eco_impact": "eco_impact",
    "改版对比": "eco_impact",
    "外壳diff": "eco_impact",
    "shell2eprj_check": "check",
    "三灯体检": "check",
    "一键检查": "check",
    "一键体检": "check",
    "shell-form": "shell_form",
    "shell2eprj_shell_form": "shell_form",
    "夹心板": "shell_form",
    "铝型材": "shell_form",
    "三形态": "shell_form",
    "copper-check": "copper_check",
    "shell2eprj_copper_check": "copper_check",
    "铜皮焦耳热": "copper_check",
    "压降检查": "copper_check",
    "有限元仿真": "sim_fem",
    "三维热力仿真": "sim_fem",
}

ARG_ALIASES = {
    # project / pcb paths
    "eprj3": "eprj3_path",
    "project": "eprj3_path",
    "project_path": "eprj3_path",
    "eprj3_file": "eprj3_path",
    "pcb_path": "eprj3_path",
    "board_path": "eprj3_path",
    # shell / board STEP models
    "shell_step": "shell_step_path",
    "step_path": "shell_step_path",
    "shell_path": "shell_step_path",
    "external_shell": "shell_step_path",
    "board_step": "board_step_path",
    "pcb_step": "board_step_path",
    "board_step_file": "board_step_path",
    # output locations
    "output_dir": "out_dir",
    "out_path": "out_dir",
    "output_path": "out_dir",
    "dest_dir": "out_dir",
    "dir": "out_dir",
    "out_step": "out_step_path",
    "step_out": "out_step_path",
    "export_step_path": "out_step_path",
    "target_step": "out_step_path",
    # millimetre parameters
    "wall_clearance": "wall_clearance_mm",
    "clearance_mm": "wall_clearance_mm",
    "clearance": "wall_clearance_mm",
    "wall_thickness": "wall_thickness_mm",
    "thickness_mm": "wall_thickness_mm",
    "thickness": "wall_thickness_mm",
    "target_max_top": "target_max_top_mm",
    "max_top_mm": "target_max_top_mm",
    "max_height_mm": "target_max_top_mm",
    "target_height_mm": "target_max_top_mm",
    # gate-check coverage threshold
    "min_coverage": "min_coverage_ratio",
    "coverage_ratio": "min_coverage_ratio",
    "height_overrides": "height_overrides_path",
    "height_override": "height_overrides_path",
    # switches
    "run_drc": "run_client_drc",
    "enable_drc": "run_client_drc",
    "drc": "run_client_drc",
    "auto_notch": "auto_notch_sunken",
    "notch_sunken": "auto_notch_sunken",
    "snap_fit": "enable_snap_fit",
    "snapfit": "enable_snap_fit",
    "hex_vents": "enable_hex_vents",
    "hex_vent": "enable_hex_vents",
    "vents": "enable_hex_vents",
    # strategy enum
    "mode": "strategy",
    "action": "strategy",
    "fix_strategy": "strategy",
    # v3.0 pareto & co_design aliases
    "input": "input_json",
    "spec": "input_json",
    "spec_json": "input_json",
    "shrink_pct": "shrink_target_pct",
    "power_mult": "power_multiplier",
    "auto_relocate": "auto_relocate_overflow",
}

ENUM_ALIASES = {
    "modify_shell": "modify-shell",
    "modify shell": "modify-shell",
    "modifyshell": "modify-shell",
    "改壳": "modify-shell",
    "改壳开窗": "modify-shell",
    "开窗": "modify-shell",
    "window": "modify-shell",
    "move_component": "move-component",
    "move component": "move-component",
    "movecomponent": "move-component",
    "挪件": "move-component",
    "移动器件": "move-component",
    "3d打印": "fdm",
    "3d_print": "fdm",
    "pla": "fdm",
    "petg": "fdm",
    "光固化": "sla",
    "树脂": "sla",
    "resin": "sla",
    "铝壳": "cnc",
    "机加工": "cnc",
    "aluminum": "cnc",
}

_TRUTHY = {"true", "yes", "y", "1", "on", "是", "对"}
_FALSY = {"false", "no", "n", "0", "off", "否", "不"}

_REASONING_RE = re.compile(
    r"<(?P<tag>think|thinking|reasoning)>.*?</(?P=tag)>", re.IGNORECASE | re.DOTALL
)
_FENCE_RE = re.compile(r"```[ \t]*(?:json|JSON|javascript|js)?[ \t]*\r?\n?(.*?)```", re.DOTALL)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
_NUMBER_RE = re.compile(
    r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(mm|mil|cm|in)?$", re.IGNORECASE
)
_UNIT_TO_MM = {"mm": 1.0, "mil": 0.0254, "cm": 10.0, "in": 25.4}

_KEY_ALIAS_INDEX: dict[str, str] = {}


# --------------------------------------------------------------------------- #
# Extraction
# --------------------------------------------------------------------------- #

def _normalize_key(key: str) -> str:
    """Alias comparison key: lower-case, separators collapsed."""
    return re.sub(r"[\s_\-]+", "_", str(key).strip().strip("\"'`").lower())


def _loads_lenient(text: str):
    """json.loads with a trailing-comma repair fallback."""
    if not text:
        return None
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        pass
    fixed = _TRAILING_COMMA_RE.sub(r"\1", text)
    if fixed != text:
        try:
            return json.loads(fixed)
        except (ValueError, TypeError):
            return None
    return None


def _balanced_spans(text: str) -> list[tuple[int, int]]:
    """Span of every balanced ``{...}`` substring, string literals respected."""
    spans: list[tuple[int, int]] = []
    stack: list[int] = []
    in_string = False
    escaped = False
    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            stack.append(index)
        elif char == "}" and stack:
            spans.append((stack.pop(), index))
    return spans


def _score(candidate: dict) -> tuple[int, int]:
    """Prefer envelopes that name a tool and carry arguments."""
    keys = {str(key).lower() for key in candidate}
    score = 0
    if "tool" in keys or "tool_name" in keys:
        score = 4
    elif "function" in keys:
        score = 3
    elif "name" in keys:
        score = 1
    if keys & {"arguments", "args", "parameters"}:
        score += 2
    return (score, len(candidate))


def _as_arguments(value):
    """Arguments may arrive as a dict, a JSON string, or be missing."""
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        parsed = _loads_lenient(value.strip())
        if isinstance(parsed, dict):
            return parsed
    return {}


def extract_tool_call(raw_text: str) -> tuple[dict | None, list[str]]:
    """Recover ``{"tool": name, "arguments": {...}}`` from free-form model text."""
    notes: list[str] = []
    if not isinstance(raw_text, str) or not raw_text.strip():
        return None, ["empty input / 输入为空"]

    text, removed = _REASONING_RE.subn("", raw_text)
    if removed:
        notes.append(f"removed {removed} reasoning block(s)")

    fences = _FENCE_RE.findall(text)
    if fences:
        notes.append(f"stripped {len(fences)} markdown code fence(s)")
        text = _FENCE_RE.sub(lambda match: match.group(1), text)

    candidates: list[dict] = []
    for source in [text] + fences:
        parsed = _loads_lenient(source.strip())
        if isinstance(parsed, dict):
            candidates.append(parsed)

    if not candidates:
        recovered = 0
        for start, end in _balanced_spans(text):
            parsed = _loads_lenient(text[start:end + 1])
            if isinstance(parsed, dict):
                candidates.append(parsed)
                recovered += 1
        if recovered:
            notes.append(f"recovered JSON via balanced brace scan ({recovered} candidate(s))")

    if not candidates:
        notes.append("no JSON object found / 未找到 JSON 对象")
        return None, notes

    best = max(candidates, key=_score)

    if isinstance(best.get("function"), dict):  # OpenAI function-call envelope
        inner = best["function"]
        name = inner.get("name") or inner.get("tool")
        raw_arguments = inner.get("arguments", inner.get("parameters"))
        notes.append("unwrapped OpenAI function-call envelope")
    else:
        name = best.get("tool") or best.get("tool_name") or best.get("name")
        raw_arguments = best.get("arguments", best.get("args", best.get("parameters")))

    if not isinstance(name, str) or not name.strip():
        notes.append("JSON object has no tool/name key / 缺少工具名")
        return None, notes

    arguments = _as_arguments(raw_arguments)
    if isinstance(raw_arguments, str) and arguments:
        notes.append("expanded JSON-string arguments")
    return {"tool": name.strip(), "arguments": arguments}, notes


# --------------------------------------------------------------------------- #
# Normalisation helpers
# --------------------------------------------------------------------------- #

def _type_ok(value, prop: dict) -> bool:
    kind = prop.get("type")
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "string":
        return isinstance(value, str)
    if kind == "array":
        return isinstance(value, list)
    if kind == "object":
        return isinstance(value, dict)
    return True


def _enum_ok(value, prop: dict) -> bool:
    allowed = prop.get("enum")
    return True if not allowed else value in allowed


def _coerce_number(value) -> float:
    if isinstance(value, bool):
        raise ValueError("boolean is not a number")
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        match = _NUMBER_RE.match(value.strip().strip("\"'"))
        if match:
            number = float(match.group(1))
            return number * _UNIT_TO_MM[(match.group(2) or "mm").lower()]
    raise ValueError(f"cannot convert {value!r} to number")


def _coerce_boolean(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        token = value.strip().strip("\"'").lower()
        if token in _TRUTHY:
            return True
        if token in _FALSY:
            return False
    raise ValueError(f"cannot convert {value!r} to boolean")


def _coerce_enum(value, allowed: list) -> tuple:
    if not isinstance(value, str) or value in allowed:
        return value, None
    raw = value.strip().strip("\"'")
    lookup = {_normalize_key(item): item for item in allowed}
    target = lookup.get(_normalize_key(raw))
    if target is None:
        for alias, canonical in ENUM_ALIASES.items():
            if _normalize_key(alias) == _normalize_key(raw) and canonical in allowed:
                target = canonical
                break
    if target and target != value:
        return target, f"enum {value!r} -> {target!r}"
    return value, None


def _looks_like_path(name: str, prop: dict) -> bool:
    return prop.get("type") == "string" and (
        "path" in name or "file" in name or name.endswith("_dir") or name == "dir"
    )


def _map_key(raw_key: str, props: dict) -> str | None:
    """Map one argument key onto a schema property, or None when unknown."""
    key = str(raw_key)
    if key in props:
        return key
    target = ARG_ALIASES.get(_normalize_key(key))
    if target in props:
        return target
    # case / separator insensitive fallback (EPRJ3_PATH, eprj3Path ...)
    for candidate in props:
        if _normalize_key(candidate) == _normalize_key(key):
            return candidate
    return None


def _normalize_arguments(arguments: dict, props: dict) -> tuple[dict, list[str], list[str]]:
    normalized: dict = {}
    notes: list[str] = []
    errors: list[str] = []

    for raw_key, value in arguments.items():
        if not isinstance(raw_key, str):
            notes.append(f"dropped non-string key {raw_key!r}")
            continue
        key = _map_key(raw_key, props)
        if key is None:
            notes.append(f"dropped unknown arg {raw_key!r}")
            continue
        if key != raw_key:
            notes.append(f"arg {raw_key!r} -> {key!r}")
        if key in normalized:
            notes.append(f"dropped duplicate arg {raw_key!r}")
            continue

        prop = props.get(key, {})
        if "enum" in prop:
            value, note = _coerce_enum(value, prop["enum"])
            if note:
                notes.append(f"arg {key!r}: {note}")

        kind = prop.get("type")
        if kind in ("number", "integer"):
            converted = value
            if kind == "number" and not _type_ok(value, prop):
                try:
                    converted = _coerce_number(value)
                    notes.append(f"arg {key!r}: {value!r} -> {converted!r} (mm)")
                except (ValueError, TypeError) as exc:
                    errors.append(f"arg {key!r}: {exc}")
            elif kind == "integer" and not _type_ok(value, prop):
                try:
                    converted = int(float(str(value).strip()))
                    notes.append(f"arg {key!r}: {value!r} -> {converted!r}")
                except (ValueError, TypeError):
                    errors.append(f"arg {key!r}: cannot convert {value!r} to integer")
            value = converted
        elif kind == "boolean" and not _type_ok(value, prop):
            try:
                converted = _coerce_boolean(value)
                notes.append(f"arg {key!r}: {value!r} -> {converted!r}")
                value = converted
            except (ValueError, TypeError) as exc:
                errors.append(f"arg {key!r}: {exc}")
        elif _looks_like_path(key, prop) and isinstance(value, str) and "\\" in value:
            fixed = value.replace("\\", "/")
            notes.append(f"arg {key!r}: path separators normalised to '/'")
            value = fixed

        normalized[key] = value

    return normalized, notes, errors


def _validate(tool, arguments, schema_map: dict) -> list[str]:
    """Return the list of hard schema violations for a (possibly raw) call."""
    errors: list[str] = []
    if not isinstance(tool, str) or not tool:
        return ["missing tool name / 缺少工具名"]
    if tool not in schema_map:
        return [f"unknown tool {tool!r} / 未知工具名"]
    if not isinstance(arguments, dict):
        return ["arguments must be an object / arguments 必须是对象"]

    schema = schema_map[tool] or {}
    props = schema.get("properties", {}) or {}
    required = schema.get("required", []) or []

    for key in arguments:
        if key not in props:
            errors.append(f"unexpected arg {key!r} / 多余参数")
    for key in required:
        if key not in arguments:
            errors.append(f"missing required arg {key!r} / 缺少必填参数")
    for key, value in arguments.items():
        prop = props.get(key)
        if not prop:
            continue
        if not _type_ok(value, prop):
            errors.append(
                f"arg {key!r} expects {prop.get('type')}, got {type(value).__name__}"
                f" ({value!r}) / 类型不符"
            )
        if not _enum_ok(value, prop):
            errors.append(
                f"arg {key!r} must be one of {prop['enum']}, got {value!r} / 枚举不合法"
            )
    return errors


def _build_hint(tool, errors: list[str], schema_map: dict, names: list[str]) -> str:
    lines = ["工具调用需修正 / tool call must be repaired:"]
    if not errors:
        return ""
    lines.extend(f" - {message}" for message in errors)
    schema = schema_map.get(tool) if isinstance(tool, str) else None
    if schema:
        required = schema.get("required", []) or []
        if required:
            lines.append("必填/required: " + ", ".join(required))
        for key, prop in (schema.get("properties") or {}).items():
            if "enum" in prop:
                lines.append(f"  {key} ∈ {prop['enum']}")
    else:
        lines.append("可用工具/available tools: " + ", ".join(names))
    if "shell2eprj_build_enclosure" in names:
        lines.append(
            "示例/Example: shell2eprj_build_enclosure(eprj3_path='C:/x.eprj3', "
            "out_dir='C:/out', wall_thickness_mm=2.0, auto_notch_sunken=True)"
        )
    return "\n".join(lines)


def _tool_index(tools_schema: list[dict]) -> tuple[list[str], dict, dict]:
    names: list[str] = []
    schema_map: dict = {}
    index: dict[str, str] = {}
    for tool in tools_schema or []:
        name = tool.get("name") if isinstance(tool, dict) else None
        if not name:
            continue
        names.append(name)
        schema_map[name] = tool.get("inputSchema") or {}
        index[_normalize_key(name)] = name
        if name.startswith("shell2eprj_"):
            index.setdefault(_normalize_key(name[len("shell2eprj_"):]), name)
    for alias, canonical in TOOL_ALIASES.items():
        if canonical in schema_map:
            index[_normalize_key(alias)] = canonical
    return names, schema_map, index


def _resolve_tool(raw_tool, names: list[str], index: dict) -> tuple[str | None, str | None]:
    if not isinstance(raw_tool, str) or not raw_tool.strip():
        return None, None
    candidate = raw_tool.strip().strip("\"'`").strip()
    if candidate in names:
        return candidate, None
    for name in names:
        if candidate.lower() == name.lower():
            return name, f"tool name {candidate!r} -> {name!r} (case)"
    canonical = index.get(_normalize_key(candidate))
    if canonical and canonical != candidate:
        return canonical, f"tool alias {candidate!r} -> {canonical!r}"
    if canonical:
        return canonical, None
    return candidate, None


# --------------------------------------------------------------------------- #
# Public normaliser
# --------------------------------------------------------------------------- #

def normalize_tool_call(raw_tool, raw_args, tools_schema: list[dict]) -> dict:
    """Normalise an incoming MCP tool call and report fidelity vs. usability."""
    names, schema_map, index = _tool_index(tools_schema)
    arguments = dict(raw_args) if isinstance(raw_args, dict) else {}

    strict_errors = _validate(raw_tool, arguments, schema_map)

    tool, tool_note = _resolve_tool(raw_tool, names, index)
    normalizations: list[str] = []
    if tool_note:
        normalizations.append(tool_note)

    props = (schema_map.get(tool) or {}).get("properties", {}) if tool else {}
    if props:
        normalized_args, notes, coerce_errors = _normalize_arguments(arguments, props)
        normalizations.extend(notes)
    else:
        normalized_args, coerce_errors = dict(arguments), []

    compat_errors = _validate(tool, normalized_args, schema_map)
    for message in coerce_errors:
        if message not in compat_errors:
            compat_errors.append(message)

    compat_ok = not compat_errors
    repair_hint = "" if compat_ok else _build_hint(tool, compat_errors, schema_map, names)

    return {
        "tool": tool,
        "arguments": normalized_args,
        "strict_ok": not strict_errors,
        "compat_ok": compat_ok,
        "normalizations": normalizations,
        "errors": compat_errors,
        "repair_hint": repair_hint,
    }
