"""Zero-dependency stdio MCP server for shell2eprj.

Implements JSON-RPC 2.0 over the MCP 2024-11-05 stdio line protocol using only
the Python standard library. Every diagnostic message goes to stderr so that
stdout stays a clean stream of single-line JSON responses.

Every ``tools/call`` goes through :func:`shell2eprj.model_compat.normalize_tool_call`
so that small / open-source / Chinese models that emit aliases, units, booleans
as strings or hallucinated keys are still routed correctly, while the accepted
repairs are echoed back as ``_compat_normalizations`` for auditing.
"""

from __future__ import annotations

import inspect
import json
import sys
import traceback

from shell2eprj.model_compat import normalize_tool_call

SERVER_NAME = "shell2eprj"
SERVER_VERSION = "5.0.0-rc"
PROTOCOL_VERSION = "2024-11-05"

from pathlib import Path

_SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"
MCP_RESOURCES = [
    {
        "uri": "shell2eprj://schemas/shell2eprj-check.v1",
        "name": "shell2eprj-check.v1 JSON Schema",
        "description": "Frozen single-entry 3-light board check result schema ($id: https://shell2eprj.dev/schemas/shell2eprj-check.v1.schema.json).",
        "mimeType": "application/schema+json",
        "file": _SCHEMAS_DIR / "shell2eprj-check.v1.schema.json",
    },
    {
        "uri": "shell2eprj://schemas/shell-intent.v1",
        "name": "shell-intent.v1 JSON Schema",
        "description": "Standard JSON Schema ($id: https://shell2eprj.dev/schemas/shell-intent.v1.schema.json) for upstream AI PCB agents (easyeda-agent / jlcmcp / lceda-pro CLI) calling Shell2Eprj.",
        "mimeType": "application/schema+json",
        "file": _SCHEMAS_DIR / "shell-intent.v1.schema.json",
    },
    {
        "uri": "shell2eprj://schemas/jlc-order-manifest.v1",
        "name": "jlc-order-manifest.v1 JSON Schema",
        "description": "Manifest JSON Schema ($id: https://shell2eprj.dev/schemas/jlc-order-manifest.v1.schema.json) for jlc_order.zip manufacturing bundles.",
        "mimeType": "application/schema+json",
        "file": _SCHEMAS_DIR / "jlc-order-manifest.v1.schema.json",
    },
]

# --------------------------------------------------------------------------- #
# Tool schemas (bilingual, boundary + enum hints)
# --------------------------------------------------------------------------- #

TOOLS = [
    {
        "name": "check",
        "description": (
            "v5.0 WP24 默认单入口一键三灯体检：只需传工程或 .epcb2 路径，立刻返回红/黄/绿三灯"
            "（装得进吗 / 会发烫吗 / 能下单吗）及修改坐标，支持 3D 打印 / FR4 夹心板 / 铝型材三形态与裸板切换。"
            " Single-entry 3-light check (fit / thermal / order) with zero mandatory extra flags."
            " 必填 required: eprj3_path；可选 optional: shell_form('3d_print'|'fr4_sandwich'|'alu_extrusion'),"
            " process('fdm'|'sla'|'mjf'|'cnc'|'injection'), bare_board(bool), wall_mm, out_dir。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to .eprj3, .epcb2, or board snapshot JSON."},
                "shell_form": {
                    "type": "string",
                    "enum": ["3d_print", "fr4_sandwich", "alu_extrusion"],
                    "default": "3d_print",
                },
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc", "injection"],
                    "default": "fdm",
                },
                "bare_board": {"type": "boolean", "default": False},
                "alu_profile": {"type": "string", "description": "Optional extruded aluminum profile ID (e.g. ALU-88x38)."},
                "wall_mm": {"type": "number", "default": 2.0},
                "vent_open_ratio": {"type": "number", "default": 0.0},
                "copper_oz": {"type": "number", "default": 1.0},
                "out_dir": {"type": "string", "description": "Optional output directory for STL/3MF or .epcb2 deliverables."},
                "include_expert": {"type": "boolean", "default": False},
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell_form",
        "description": (
            "v5.0 WP23 三形态统一编译：从同一组接口开孔模型输出 3D 打印外壳、嘉立创 FR4 夹心板上下盖 .epcb2 或"
            "标准铝型材卡槽匹配与 PCB 前后挡板 .epcb2（含大R圆角、止口、沉头孔、散热格栅与丝印标注）。"
            " 必填 required: eprj3_path, out_dir；可选 optional: shell_form, process, vent_open_ratio, corner_fillet_mm, alu_profile。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string"},
                "out_dir": {"type": "string"},
                "shell_form": {
                    "type": "string",
                    "enum": ["3d_print", "fr4_sandwich", "alu_extrusion"],
                    "default": "fr4_sandwich",
                },
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc", "injection"],
                    "default": "fdm",
                },
                "vent_open_ratio": {"type": "number", "default": 0.15},
                "corner_fillet_mm": {"type": "number", "default": 3.0},
                "alu_profile": {"type": "string"},
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "copper_check",
        "description": (
            "v5.0 WP22 原生 .epcb2 2.5D 铜皮压降与焦耳热检查（含 IPC-2152 载流温升），可选非破坏表层阻焊开窗加锡写回。"
            " 必填 required: eprj3_path；可选 optional: copper_oz, bare_board, apply_soldermask_fix, out_epcb2_path。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string"},
                "copper_oz": {"type": "number", "default": 1.0},
                "bare_board": {"type": "boolean", "default": True},
                "apply_soldermask_fix": {"type": "boolean", "default": False},
                "out_epcb2_path": {"type": "string"},
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_audit_3d",
        "description": (
            "审计 .eprj3 三维链路：检查项目、可选外壳/板 STEP 的间隙、高度冲突，可选跑客户端 DRC。"
            " Audit the 3D chain of an .eprj3 project (optional shell/board STEP): clearances, "
            "height conflicts, optional client DRC. 必填 required: eprj3_path；可选 optional: "
            "shell_step_path, board_step_path, run_client_drc(boolean)。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "shell_step_path": {"type": "string", "description": "Optional shell STEP model."},
                "board_step_path": {"type": "string", "description": "Optional board STEP model."},
                "height_override_path": {
                    "type": "string",
                    "description": "Optional JSON path providing heights for components missing 3D models.",
                },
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
            "把外部外壳 STEP 导入 .eprj3 作为外壳基体，并保留壁间隙。Import an external shell STEP "
            "into the .eprj3 project as the enclosure base, keeping a wall clearance in millimetres. "
            "必填 required: shell_step_path, eprj3_path；可选 optional: wall_clearance_mm(number, "
            "单位毫米), run_client_drc(boolean)。"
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
            "为 .eprj3 生成外壳（凹槽、卡扣、六边形散热孔）并写入 out_dir。Build an enclosure for the "
            ".eprj3 project (auto notches, snap fit, hex vents) and write models to out_dir. 必填 "
            "required: eprj3_path, out_dir；可选 optional: auto_notch_sunken(boolean), "
            "enable_snap_fit(boolean), enable_hex_vents(boolean), wall_thickness_mm(number, 毫米)。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "out_dir": {"type": "string", "description": "Output directory for generated models."},
                "auto_notch_sunken": {"type": "boolean", "description": "Auto notch the shell."},
                "enable_snap_fit": {"type": "boolean", "description": "Add snap-fit features."},
                "enable_hex_vents": {"type": "boolean", "description": "Add hex ventilation holes."},
                "wall_thickness_mm": {"type": "number", "description": "Wall thickness in mm."},
                "board_step_path": {"type": "string", "description": "Optional cached board STEP path to skip slow re-export."},
                "skip_client_export": {"type": "boolean", "description": "Skip extra JLCEDA client export for fast 1-call mode."},
                "auto_fit_components": {"type": "boolean", "description": "Auto-expand XY/Z envelope for overhanging components to hit 0.000 mm3 in 1 call."},
                "height_override_path": {"type": "string", "description": "Optional height overrides JSON path."},
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_resolve_conflict",
        "description": (
            "解决外壳与板件的高度冲突：改壳开窗或挪动器件。Resolve the shell/board height conflict by "
            "either modifying the shell or moving a component. 必填 required: eprj3_path, out_dir, "
            "target_max_top_mm(number, 单位毫米), strategy(枚举 enum: 'modify-shell' 或 'move-component')；"
            "可选 optional: shell_step_path。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
                "out_dir": {"type": "string", "description": "Output directory for generated models."},
                "target_max_top_mm": {"type": "number", "description": "Target maximum top height in mm."},
                "strategy": {
                    "type": "string",
                    "enum": ["modify-shell", "move-component"],
                    "description": "Repair strategy: 'modify-shell' or 'move-component'.",
                },
                "shell_step_path": {
                    "type": "string",
                    "description": "Optional shell STEP model used while resolving the conflict.",
                },
            },
            "required": ["eprj3_path", "out_dir", "target_max_top_mm", "strategy"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_inspect_eprj3",
        "description": (
            "毫秒级静态体检 .eprj3 工程（无需打开嘉立创客户端）：读取板框尺寸、全部器件数量与位号、"
            "已写入的原生 3D 外壳/定位柱/侧开槽及分区限高 DRC 规则。Fast local inspection of an .eprj3 "
            "project (outline, components, native shell, height constraint rules). 必填 required: eprj3_path。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project."},
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_gate_check",
        "description": (
            "无壳一键出厂门禁：只给一个 .eprj3 或 .epro2 工程，自动补保守默认外壳、跑 3D 覆盖率与"
            "干涉红线审计，输出 gate_report.json / gate_report.md / gate_report.html。"
            "Shell-less pre-factory gate from a single project file: auto-builds a conservative default "
            "enclosure, audits 3D coverage and interference, then writes JSON/Markdown/HTML reports. "
            "必填 required: eprj3_path, out_dir；可选 optional: shell_step_path, min_coverage_ratio"
            "(number, 0-1), height_overrides_path。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 or .epro2 project."},
                "out_dir": {"type": "string", "description": "Output directory for gate reports and models."},
                "shell_step_path": {
                    "type": "string",
                    "description": "Optional shell STEP model; omit for shell-less gate mode.",
                },
                "min_coverage_ratio": {
                    "type": "number",
                    "description": "Minimum 3D coverage ratio allowed (0-1, default 0.95).",
                    "default": 0.95,
                },
                "height_overrides_path": {
                    "type": "string",
                    "description": "Optional JSON path providing heights for components missing 3D models.",
                },
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "shell2eprj_export_step",
        "description": (
            "带四重自检的 3D STEP 安全导出：自动校验导出 STEP 的 ISO-10303-21 物理健全性、3D 覆盖率红线（默认 95%）、"
            "高危结构/接口器件（USB/SW/J/CARD/ANT 等）零漏导以及基板/外壳 0 干涉；不达标自动拦截并隔离为 "
            ".INCOMPLETE_DO_NOT_USE.step，防止把残缺 3D 误发给结构工程师。"
            "Guarded 3D STEP export with 4-point self-check (STEP integrity, coverage redline, zero dropped critical "
            "connectors/switches, and zero interference) with quarantine-on-fail. "
            "必填 required: eprj3_path；可选 optional: out_step_path, out_dir, shell_step_path, board_step_path, "
            "min_coverage_ratio(number, 0-1), strict_critical(boolean), allow_incomplete(boolean), height_overrides_path。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 or .epro2 project."},
                "out_step_path": {"type": "string", "description": "Target verified .step output file path."},
                "out_dir": {"type": "string", "description": "Output directory for STEP and export self-check reports."},
                "shell_step_path": {"type": "string", "description": "Optional external shell STEP for collision check."},
                "board_step_path": {"type": "string", "description": "Optional already-exported board STEP to self-check in place."},
                "min_coverage_ratio": {
                    "type": "number",
                    "description": "Minimum 3D coverage ratio allowed (0-1, default 0.95).",
                    "default": 0.95,
                },
                "strict_critical": {
                    "type": "boolean",
                    "description": "Block export if any critical structural/connector part (USB/SW/J/CARD/ANT) lacks 3D.",
                    "default": True,
                },
                "allow_incomplete": {
                    "type": "boolean",
                    "description": "Explicitly allow releasing an incomplete STEP with warning certificate.",
                    "default": False,
                },
                "height_overrides_path": {"type": "string", "description": "Optional height override JSON path."},
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "design_enclosure",
        "description": (
            "v1.0 一键总闭环（专为国产大模型优化，仅需 ≤4 参数，返回 <2KB 极简回执）：自动完成盘缓存体检、缺模三级语义推断、"
            "板边接口/USB/端子自动开窗、圆形/异形贴形圆角双壳（真实应用 FDM/SLA/CNC 工艺公差）、嘉立创原生外壳写入、"
            "SolidWorks 彩色装配 STEP、流形 3MF 打印包、M2/M3 紧固件 BOM CSV 以及三轴剖面 3D HTML 报告。"
            "One-call total enclosure autopilot returning a compact <2KB JSON receipt (status/metrics/blockers/next_action/paths)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project file."},
                "out_dir": {"type": "string", "description": "Optional output directory."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "cnc"],
                    "description": "Manufacturing process tolerance preset applied to geometry (fdm/sla/cnc).",
                    "default": "fdm",
                },
                "board_step_path": {"type": "string", "description": "Optional pre-exported board STEP path (uses disk cache)."},
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "heal",
        "description": (
            "v2.0 WP6 ECIP 三元组自愈接口：自动将 3D 干涉、侧壁开窗过窄/偏位、插拔包络撞壳翻译为 "
            "(ErrCau, ErrLoc, CorrAct) 安全确定性补丁，最多迭代 3 轮直至 0 干涉，输出可回放 heal_trace.json "
            "与 <2KB 极简回执。免费大模型仅需挑选 selected_patch_ids 或直接留空自动选最低成本补丁。"
            "ECIP triplet self-healing loop (<=3 rounds, deterministic CAD repair, <2KB receipt)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project file."},
                "out_dir": {"type": "string", "description": "Optional output directory for healed STEP and heal_trace.json."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "cnc"],
                    "description": "Manufacturing process preset (fdm/sla/cnc).",
                    "default": "fdm",
                },
                "board_step_path": {"type": "string", "description": "Optional pre-exported board STEP path."},
                "selected_patch_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional ECIP patch IDs selected by LLM/engineer.",
                },
                "allow_pcb_move": {
                    "type": "boolean",
                    "description": "Allow proposing PCB component moves if shell edits cannot resolve clash.",
                    "default": False,
                },
                "max_iters": {
                    "type": "integer",
                    "description": "Maximum self-healing rounds (1-5, default 3).",
                    "default": 3,
                },
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "eco_update",
        "description": (
            "v2.0 WP5 增量 ECO 双向差分与 MCAD 归属仲裁：对比 .eprj3 与 shell.lock.json，输出 Add/Move/Delete/Rotate/Height "
            "五类差分，保护 MCAD 锁定特征（支持 accept/reject 审批），复用二进制 .brep 缓存增量重建受影响开窗并输出立创报价差值。"
            "Incremental ECAD-MCAD ECO compiler with shell.lock.json ownership lock and .brep cache reuse."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the updated .eprj3 project file."},
                "out_dir": {"type": "string", "description": "Directory containing shell.lock.json and enclosure artifacts."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "cnc"],
                    "description": "Manufacturing process preset (fdm/sla/cnc).",
                    "default": "fdm",
                },
                "board_step_path": {"type": "string", "description": "Optional pre-exported board STEP path."},
                "decisions": {
                    "type": "object",
                    "description": "Optional MCAD approval map: {feature_id: 'accept' | 'reject'}.",
                },
                "lock_features": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Feature IDs to lock as MCAD-owned (e.g. ['port:USB1']).",
                },
                "unlock_features": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Feature IDs to unlock back to ECAD-owned.",
                },
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pareto",
        "description": (
            "v3.0 WP11 四方案机电热 Pareto 协同求解（极简 <=4 参数，返回 <2KB 回执）：基于一维热阻网络估算（因接触热阻与绕流离散预留 ±25% 温升误差带，"
            "非三维 CFD）与 Roark 结构力学、参数化成本/开模曲线，输出严格非支配 Pareto 前沿（超 HDT 方案自动移出前沿）"
            "与离线 3D HTML 报告路径。4-scheme Pareto co-optimizer returning <2KB receipt."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to the .eprj3 project file."},
                "out_dir": {"type": "string", "description": "Optional output directory for Pareto JSON and 3D HTML."},
                "shrink_target_pct": {
                    "type": "number",
                    "description": "Dynamic shrink target percentage (0-60, default 0).",
                    "default": 0.0,
                },
                "power_multiplier": {
                    "type": "number",
                    "description": "Dynamic power multiplier (e.g. 2.0 for 2x heat load, default 1.0).",
                    "default": 1.0,
                },
            },
            "required": ["eprj3_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "co_design",
        "description": (
            "v3.0 WP13 整机指标正向协同编译器（极简 <=4 参数，返回 <2KB 回执）：从外包络尺寸、热源、接插件与安装孔指标"
            "确定性生成可制造 .eprj3 PCB 布局骨架（板框、安装孔、PROHIBIT 禁布区、限高规则、开窗与 TIM 标注，自动校验格式），"
            "并联动输出 4 方案外壳 Pareto 权衡与各项余量（不做自动铜线布线或原理图生成）。"
            "Forward system-spec -> .eprj3 PCB skeleton + 4-scheme Pareto co-designer returning <2KB receipt."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_json": {"type": "string", "description": "Path to codesign_input.json or inline JSON spec string."},
                "out_dir": {"type": "string", "description": "Output directory for .eprj3 skeleton and Pareto artifacts."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc"],
                    "description": "Optional process override (fdm/sla/mjf/cnc).",
                },
                "auto_relocate_overflow": {
                    "type": "boolean",
                    "description": "Deterministically relocate overflowing short-edge connectors to adjacent long edge.",
                    "default": False,
                },
            },
            "required": ["input_json", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "sim_fem",
        "description": (
            "v4.0 WP15 边界贴合三维六面体有限元（3D Hex8 FEM）热-力联合精算工具（极简 <=4 参数）："
            "联立求解三维各向异性热传导 PDE（含导热过孔 kz 耦合、离散能量守恒残差 <1e-4）与 30 N 顶盖三维线弹性 Von Mises 应力，"
            "导出标准 ParaView .vtu 物理场文件。3D Hex8 FEM thermal-structural co-simulation + .vtu export."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Optional .eprj3 project file path."},
                "out_dir": {"type": "string", "description": "Output directory for .vtu 3D fields and JSON summary."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc"],
                    "description": "Enclosure material process (fdm/sla/mjf/cnc).",
                    "default": "mjf",
                },
                "tim_pedestal_enabled": {
                    "type": "boolean",
                    "description": "Enable integral TIM thermal pedestal coupling hot IC to top lid.",
                    "default": False,
                },
            },
            "required": ["out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "lite_shell",
        "description": (
            "v4.1 WP18 零 build123d 依赖纯 NumPy 水密 2-流形外壳编译：输出二进制 STL/OBJ/3MF + 零外链原生 WebGL 3D 检视器。"
            " Zero-build123d watertight 2-manifold enclosure compiler (STL/OBJ/3MF + native WebGL HTML)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "eprj3_path": {"type": "string", "description": "Path to .eprj3 project or offline board_snapshot.json."},
                "out_dir": {"type": "string", "description": "Output directory for STL, OBJ, 3MF, and WebGL HTML."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc", "injection"],
                    "default": "fdm",
                },
                "wall_thickness_mm": {"type": "number", "default": 2.0},
            },
            "required": ["eprj3_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ci_gate",
        "description": (
            "v4.1 WP20 生态标准下游门禁（遵循 shell-intent.v1 Schema）：一键运行零 build123d 水密外壳编译 + "
            "OASIS SARIF 2.1.0 代码扫描报告 + 嘉立创制造下单包 jlc_order.zip（含合并装配 BOM 与螺丝/壁厚硬校验）。"
            " Downstream CI/Agent mechanical-thermal gate emitting SARIF 2.1.0 and jlc_order.zip."
        ),
        "inputSchema": {
            "$id": "https://shell2eprj.dev/schemas/shell-intent.v1.schema.json",
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Path to .eprj3 project or offline board_snapshot.json."},
                "out_dir": {"type": "string", "description": "Output directory for SARIF 2.1.0, jlc_order.zip, and WebGL HTML."},
                "process": {
                    "type": "string",
                    "enum": ["fdm", "sla", "mjf", "cnc", "injection"],
                    "default": "fdm",
                },
                "wall_thickness_mm": {"type": "number", "default": 2.0},
            },
            "required": ["project_path", "out_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "eco_impact",
        "description": (
            "v4.1 WP21 两版 PCB 改版外壳影响 Diff：精确列出移位接插件开孔（mm）、是否需改模与参数化估价差，并生成前后叠影对比 HTML。"
            " Compare two PCB revisions for enclosure cutout shifts, mold rework risk, and ghost-overlay HTML."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "old_project": {"type": "string", "description": "Previous revision .eprj3 / .epcb2 / snapshot.json."},
                "new_project": {"type": "string", "description": "New revision .eprj3 / .epcb2 / snapshot.json."},
                "out_dir": {"type": "string", "description": "Optional output directory for diff JSON & ghost HTML."},
            },
            "required": ["old_project", "new_project"],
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
    "shell2eprj_inspect_eprj3": "inspect_eprj3_project",
    "shell2eprj_gate_check": "gate_check_project",
    "shell2eprj_export_step": "export_step_with_self_check",
    "design_enclosure": "design_enclosure",
    "heal": "heal_enclosure",
    "eco_update": "run_eco_update",
    "pareto": "pareto_coopt_project",
    "co_design": "co_design_project",
    "sim_fem": "sim_fem_project",
    "lite_shell": "lite_shell_project",
    "ci_gate": "ci_gate_project",
    "eco_impact": "eco_impact_project",
    "check": "check_project",
    "shell_form": "compile_shell_form_project",
    "copper_check": "copper_check_project",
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


def _fit_signature(func, kwargs: dict) -> dict:
    """Never forward keys the workflow function cannot accept."""
    try:
        parameters = inspect.signature(func).parameters
    except (TypeError, ValueError):
        return kwargs
    if any(param.kind is inspect.Parameter.VAR_KEYWORD for param in parameters.values()):
        return kwargs
    return {key: value for key, value in kwargs.items() if key in parameters}


def _call_tool(name: str, arguments: dict) -> dict:
    """Normalize, validate, then dispatch a tools/call to the workflow function."""
    compat = normalize_tool_call(name, arguments, TOOLS)
    if not compat["compat_ok"]:
        raise ValueError(compat["repair_hint"] or f"Invalid arguments for tool: {name}")

    tool_name = compat["tool"]
    func_name = TOOL_FUNCTIONS.get(tool_name)
    if func_name is None:
        raise ValueError(f"Unknown tool: {tool_name}")

    from shell2eprj import workflow  # lazy import keeps startup cheap

    func = getattr(workflow, func_name, None)
    if func is None:
        raise AttributeError(f"shell2eprj.workflow has no function '{func_name}'")

    kwargs = _fit_signature(func, _filter_arguments(tool_name, compat["arguments"]))
    result = func(**kwargs)

    if compat["normalizations"]:
        if isinstance(result, dict):
            result = dict(result)
            result["_compat_normalizations"] = compat["normalizations"]
        else:  # pragma: no cover - workflow returns dicts today
            result = {"result": result, "_compat_normalizations": compat["normalizations"]}

    return {
        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}],
        "isError": False,
    }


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
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })

    if method == "ping":
        return _result(req_id, {})

    if method == "tools/list":
        return _result(req_id, {"tools": TOOLS})

    if method == "resources/list":
        return _result(
            req_id,
            {
                "resources": [
                    {
                        "uri": r["uri"],
                        "name": r["name"],
                        "description": r["description"],
                        "mimeType": r["mimeType"],
                    }
                    for r in MCP_RESOURCES
                ]
            },
        )

    if method == "resources/read":
        params = req.get("params") or {}
        uri = str(params.get("uri") or "")
        match = next((r for r in MCP_RESOURCES if r["uri"] == uri), None)
        if match is None or not Path(match["file"]).is_file():
            return _error(req_id, -32602, f"Unknown resource URI: {uri}")
        return _result(
            req_id,
            {
                "contents": [
                    {
                        "uri": match["uri"],
                        "mimeType": match["mimeType"],
                        "text": Path(match["file"]).read_text(encoding="utf-8"),
                    }
                ]
            },
        )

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
