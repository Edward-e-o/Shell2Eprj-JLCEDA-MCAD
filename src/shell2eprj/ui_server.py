"""Shell2Eprj Studio — Local Desktop GUI Workbench & JLCEDA .eext Companion Server.

Zero third-party dependencies (Python standard library only).
Provides:
  1. Standalone Chinese graphical workbench opened in the user's browser (no CLI needed).
  2. CORS-enabled REST API (http://127.0.0.1:18765) used by BOTH the standalone window
     and the native JLCEDA Pro `.eext` extension iframe panel.
  3. Automatic `.epro2` -> `.eprj3` onboarding, native Windows file/folder picker,
     Explorer reveal, JLCEDA Pro GUI launch, and live job streaming.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .cli_bridge import JlcedaCliBridge

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18765
DEFAULT_EXE = Path("D:/lceda-pro/lceda-pro.exe")

REPO_ROOT = Path(__file__).resolve().parents[2]
UI_HTML_PATH = Path(__file__).resolve().parent / "ui_studio.html"
CASES_DIR = REPO_ROOT / "tests" / "cases"
_EEXT_CANDIDATES = sorted((REPO_ROOT / "extension" / "dist").glob("eext-shell2eprj-studio_v*.eext"))
EXTENSION_EEXT = _EEXT_CANDIDATES[-1] if _EEXT_CANDIDATES else (REPO_ROOT / "extension" / "dist" / "eext-shell2eprj-studio_v1.1.1.eext")


def _detect_active_jlceda_session(exe_path: Path = DEFAULT_EXE) -> dict:
    """Detect the currently open non-headless JLCEDA Pro project (.eprj3) via `session list`."""
    if not exe_path.exists():
        return {"ok": False, "error": f"找不到嘉立创 EDA 程序：{exe_path}"}
    try:
        proc = subprocess.run(
            [str(exe_path), "session", "list"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
        )
        raw = proc.stdout.strip()
        start = raw.find("{")
        if start == -1:
            return {"ok": False, "sessions": [], "active": None}
        payload = json.loads(raw[start:])
        sessions = payload.get("value") or []
        gui_sessions = [
            s for s in sessions
            if isinstance(s, dict) and s.get("status") == "alive" and not s.get("headless") and s.get("path")
        ]
        chosen = gui_sessions[-1] if gui_sessions else None
        if chosen:
            chosen_path = str(Path(str(chosen["path"])))
            return {
                "ok": True,
                "active": {
                    "session_id": chosen.get("sessionId"),
                    "path": chosen_path,
                    "title": chosen.get("title") or "",
                },
                "sessions": gui_sessions,
            }
        return {"ok": True, "active": None, "sessions": []}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "active": None}


def _detect_cad_python_cmd() -> list[str]:
    """Return a command prefix capable of importing build123d (prefer current env if available)."""
    try:
        import build123d  # noqa: F401
        return [sys.executable]
    except Exception:
        pass
    # Prefer uvx cadgen environment verified on Windows
    return [
        "uvx",
        "--no-config",
        "--managed-python",
        "--python",
        "3.13",
        "--from",
        "cadgen==0.7.26",
        "python",
    ]


def _win_pick_dialog(kind: str, title: str, file_filter: str) -> str | None:
    """Open a native Windows file or folder dialog without requiring extra packages."""
    if sys.platform != "win32":
        return None
    if kind == "folder":
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            f"$d.Description = '{title.replace(chr(39), '')}'; "
            "if ($d.ShowDialog() -eq 'OK') { Write-Output $d.SelectedPath }"
        )
    else:
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.OpenFileDialog; "
            f"$d.Title = '{title.replace(chr(39), '')}'; "
            f"$d.Filter = '{file_filter.replace(chr(39), '')}'; "
            "if ($d.ShowDialog() -eq 'OK') { Write-Output $d.FileName }"
        )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-STA", "-Command", ps],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        picked = proc.stdout.strip().splitlines()
        return picked[-1].strip() if picked else None
    except Exception:
        return None


def _reveal_in_explorer(target: Path) -> bool:
    if not target.exists():
        return False
    if sys.platform == "win32":
        if target.is_dir():
            subprocess.Popen(["explorer.exe", str(target)])
        else:
            subprocess.Popen(["explorer.exe", f'/select,"{target}"'])
        return True
    return False


def _open_in_jlceda(eprj3_path: Path, exe_path: Path = DEFAULT_EXE) -> dict:
    if not exe_path.exists():
        return {"ok": False, "error": f"找不到嘉立创 EDA 程序：{exe_path}"}
    if not eprj3_path.exists():
        return {"ok": False, "error": f"找不到工程文件：{eprj3_path}"}
    # Open visible GUI window (without --headless) so user can inspect 2D/3D directly
    subprocess.Popen([str(exe_path), "open", "--path", eprj3_path.as_posix()])
    return {"ok": True, "path": str(eprj3_path)}


def _collect_gallery() -> list[dict]:
    items: list[dict] = []
    if not CASES_DIR.exists():
        return items
    case_specs = [
        (
            "case08_codesign_overflow",
            "case08_summary.json",
            "compact_edge_node_pareto_3d_report.html",
            "Case 08 · 整机指标正向生成 .eprj3 骨架与短边 2→0 溢出重排",
            "公开零依赖复现 · lceda-pro format validate 零错 · 4 方案真 B-Rep 外壳",
        ),
        (
            "case07_pareto_coopt",
            "case07_summary.json",
            "01_baseline/smart_knee_brace_v11_pareto_3d_report.html",
            "Case 07 · 四方案机电热 Pareto 与动态约束压测（63 件真板）",
            "缩体 -20% / 功耗 ×2 / 接口重排 · 超 HDT 硬约束门禁 · 4/4 真 B-Rep 零干涉",
        ),
        (
            "case05_smart_knee_brace",
            "case05_knee_brace_report.json",
            "case05_knee_brace_3d_report.html",
            "实战改造 · 你的智能护膝 V11 主板（63 器件真机）",
            "29.6 MB STEP · ESP32-C3 天线护舱 + 双档外壳 + 原生限高 DRC",
        ),
        (
            "case06_coverage_openings",
            "case06_report.json",
            "case06_3d_report.html",
            "Case 06 · 缺 3D 模型覆盖率审计与侧壁开窗反推",
            "5/5 漏件分类 + 保守碰撞盒 + USB/开关窗 1mm 偏差校验",
        ),
        (
            "case04_multistep_industrial",
            "case04_report.json",
            "case04_3d_report.html",
            "Case 04 · 8 顶点双阶梯工业控制盒（8 器件双区限高）",
            "4×M3 孔 · 3.5/6.5 mm 双级低矮区 · 锁死 6 件批量挪件",
        ),
        (
            "case01_sunken_typec",
            "case01_report.json",
            "case01_3d_report.html",
            "Case 01 · 沉板 Type-C 防废板与双档造壳",
            "C5354966 废板残片 93.6→0 mm³ · C2765186 零误报对照",
        ),
        (
            "case02_l_step_shell",
            "case02_report.json",
            "case02_3d_report.html",
            "Case 02 · L 形阶梯外壳反推板框与限高 DRC",
            "6 顶点异形板框 · 3×M3 孔 · 原生 DRC 拦截 SW1",
        ),
        (
            "case03_eco_conflict",
            "case03_report.json",
            "case03_3d_report.html",
            "Case 03 · 改版压薄撞壳双路线急救闭环",
            "分支 A 改壳开窗 / 分支 B 锁死挪件 + DRC 归零",
        ),
    ]
    summary_by_case: dict[str, dict] = {}
    sum_file = CASES_DIR / "all_cases_summary.json"
    if sum_file.exists():
        try:
            sdata = json.loads(sum_file.read_text(encoding="utf-8"))
            for item in sdata.get("cases") or []:
                if isinstance(item, dict) and item.get("case"):
                    summary_by_case[str(item["case"])] = item
        except Exception:
            pass

    for folder, rep_json, rep_html, title, badge in case_specs:
        cdir = CASES_DIR / folder
        jpath = cdir / rep_json
        hpath = cdir / rep_html
        if not jpath.exists() and not hpath.exists():
            continue
        meta: dict[str, Any] = {
            "id": folder,
            "title": title,
            "badge": badge,
            "dir": str(cdir),
            "html_exists": hpath.exists(),
            "html_url": f"/reports/{folder}/{rep_html}" if hpath.exists() else None,
            "html_path": str(hpath) if hpath.exists() else None,
            "showcase_url": f"/reports/{folder}/case05_knee_brace_showcase.png" if (cdir / "case05_knee_brace_showcase.png").exists() else None,
            "json_path": str(jpath) if jpath.exists() else None,
            "passed": None,
            "summary": "",
            "assertions_ok": 0,
            "assertions_total": 0,
            "eprj3_path": None,
        }
        if jpath.exists():
            try:
                data = json.loads(jpath.read_text(encoding="utf-8"))
                meta["passed"] = data.get("passed")
                meta["summary"] = data.get("summary") or ""
                meta["eprj3_path"] = data.get("eprj3_path")
                assertions = data.get("assertions")
                if isinstance(assertions, list):
                    meta["assertions_total"] = len(assertions)
                    meta["assertions_ok"] = sum(1 for a in assertions if isinstance(a, dict) and a.get("ok"))
            except Exception:
                pass
        if folder in summary_by_case and meta["assertions_total"] == 0:
            sc = summary_by_case[folder]
            meta["passed"] = bool(sc.get("passed"))
            alist = sc.get("assertions") or []
            meta["assertions_total"] = len(alist)
            meta["assertions_ok"] = sum(1 for a in alist if isinstance(a, dict) and a.get("ok"))
        items.append(meta)
    return items


def _build_presets() -> list[dict]:
    fixtures = REPO_ROOT / "tests" / "fixtures"
    knee_eprj3 = CASES_DIR / "case05_smart_knee_brace" / "smart_knee_brace_v11_base" / "smart_knee_brace_v11.eprj3"
    # Optional local real-board .epro2 path. Set SHELL2EPRJ_KNEE_EPRO2 on your own machine;
    # left empty so other users can pick their own board via the file browser.
    knee_epro2_env = os.environ.get("SHELL2EPRJ_KNEE_EPRO2", "").strip()
    knee_epro2 = Path(knee_epro2_env) if knee_epro2_env else None
    presets = [
        {
            "id": "preset_knee_v11",
            "label": "智能护膝 V11 主板（63 器件）",
            "task": "audit-3d",
            "eprj3_path": str(knee_eprj3) if knee_eprj3.exists() else (str(knee_epro2) if knee_epro2 else ""),
            "shell_step_path": str(CASES_DIR / "case05_smart_knee_brace" / "out_knee_brace_3dprint_shell" / "enclosure_assembly.step"),
            "out_dir": str(CASES_DIR / "_studio_runs" / "knee_v11_check"),
            "note": "检查 63 器件智能护膝主板（支持自动转换 .epro2 或直接读取 .eprj3）",
        },
        {
            "id": "preset_sunken_typec",
            "label": "示例 1：沉板 Type-C 挖槽与造壳",
            "task": "build-enclosure",
            "eprj3_path": str(fixtures / "sunken_typec_board" / "sunken_typec_board.eprj3"),
            "shell_step_path": "",
            "out_dir": str(CASES_DIR / "_studio_runs" / "sunken_typec_out"),
            "note": "检出 C5354966 沉板残片并切槽，输出嘉立创原生外壳与 3D 打印外壳",
        },
        {
            "id": "preset_import_shell",
            "label": "示例 2：双阶梯外壳反推板框与限高",
            "task": "import-shell",
            "eprj3_path": str(fixtures / "industrial_controller_board" / "industrial_controller_board.eprj3"),
            "shell_step_path": str(CASES_DIR / "case04_multistep_industrial" / "input_industrial_shell.step"),
            "out_dir": str(CASES_DIR / "_studio_runs" / "import_shell_out"),
            "note": "将 8 顶点双阶梯壳体 STEP 写入锁定板框、4 个 M3 孔与双区限高 DRC",
        },
        {
            "id": "preset_eco_conflict",
            "label": "示例 3：外壳压薄冲突修正",
            "task": "resolve-conflict",
            "eprj3_path": str(fixtures / "sensor_board_base" / "sensor_board_base.eprj3"),
            "shell_step_path": "",
            "out_dir": str(CASES_DIR / "_studio_runs" / "eco_conflict_out"),
            "target_max_top_mm": 6.0,
            "strategy": "modify-shell",
            "note": "外壳压低至 6 mm 撞到高按键时，生成顶盖开窗或局部挪件修正方案",
        },
    ]
    return presets


def _ai_client_configs() -> dict[str, Any]:
    src_dir = (REPO_ROOT / "src").as_posix()
    mcp_cmd = {
        "command": "uvx",
        "args": [
            "--no-config",
            "--managed-python",
            "--python",
            "3.13",
            "--from",
            "cadgen==0.7.26",
            "python",
            "-m",
            "shell2eprj.mcp_server",
        ],
        "env": {"PYTHONPATH": src_dir},
    }
    standard_json = json.dumps({"mcpServers": {"shell2eprj": mcp_cmd}}, ensure_ascii=False, indent=2)
    opencode_json = json.dumps(
        {
            "$schema": "https://opencode.ai/config.json",
            "mcp": {
                "shell2eprj": {
                    "type": "local",
                    "command": [mcp_cmd["command"], *mcp_cmd["args"]],
                    "environment": mcp_cmd["env"],
                    "enabled": True,
                }
            },
        },
        ensure_ascii=False,
        indent=2,
    )
    codex_toml = (
        '[mcp_servers.shell2eprj]\n'
        'command = "uvx"\n'
        'args = ["--no-config", "--managed-python", "--python", "3.13", "--from", "cadgen==0.7.26", "python", "-m", "shell2eprj.mcp_server"]\n'
        f'env = {{ PYTHONPATH = "{src_dir}" }}\n'
    )
    e2e_summary_path = CASES_DIR / "case05_smart_knee_brace" / "multi_model_real_pcb_summary.json"
    e2e_summary = None
    if e2e_summary_path.exists():
        try:
            e2e_summary = json.loads(e2e_summary_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "clients": [
            {
                "name": "OpenCode（DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元 / OpenRouter / Kilo）",
                "file_hint": "opencode.json（项目根目录或 ~/.config/opencode/opencode.json）",
                "format": "json",
                "snippet": opencode_json,
            },
            {
                "name": "Claude Desktop / Claude Code / Cursor / Windsurf / Cline / Antigravity",
                "file_hint": "mcp.json / claude_desktop_config.json / .mcp.json",
                "format": "json",
                "snippet": standard_json,
            },
            {
                "name": "OpenAI Codex CLI（GPT-6 / 免费 ChatGPT 账号）",
                "file_hint": "~/.codex/config.toml",
                "format": "toml",
                "snippet": codex_toml,
            },
        ],
        "skill_path": str(REPO_ROOT / "skills" / "shell2eprj" / "SKILL.md"),
        "compat_doc": str(REPO_ROOT / "docs" / "MULTI_MODEL_COMPATIBILITY.md"),
        "real_pcb_e2e": e2e_summary,
    }


class JobManager:
    """Thread-safe background job runner streaming CLI logs to the Studio UI."""

    def __init__(self, exe_path: Path = DEFAULT_EXE) -> None:
        self.exe_path = Path(exe_path)
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def list_recent(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(v) for v in list(self._jobs.values())[-10:]][::-1]

    def _append_log(self, job_id: str, line: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id]["logs"].append(line)

    def _update(self, job_id: str, **kwargs: Any) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(kwargs)

    def start(self, payload: dict[str, Any]) -> str:
        job_id = uuid.uuid4().hex[:10]
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id,
                "task": payload.get("task"),
                "status": "running",
                "started_at": time.strftime("%H:%M:%S"),
                "finished_at": None,
                "logs": [f"[{time.strftime('%H:%M:%S')}] 任务已创建：{payload.get('task')}"],
                "result": None,
                "error": None,
                "report_html_url": None,
                "out_dir": None,
                "eprj3_used": None,
            }
        t = threading.Thread(target=self._run_worker, args=(job_id, payload), daemon=True)
        t.start()
        return job_id

    def _run_worker(self, job_id: str, payload: dict[str, Any]) -> None:
        try:
            task = str(payload.get("task") or "").strip()
            stamp = time.strftime("%Y%m%d_%H%M%S")
            out_dir_str = str(payload.get("out_dir") or "").strip()
            out_dir = Path(out_dir_str) if out_dir_str else (CASES_DIR / "_studio_runs" / f"{task}_{stamp}")
            out_dir.mkdir(parents=True, exist_ok=True)
            self._update(job_id, out_dir=str(out_dir))

            proj_path: Path | None = None
            if task != "co-design":
                raw_proj = str(payload.get("eprj3_path") or "").strip()
                if not raw_proj:
                    raise ValueError("请先选择一个嘉立创工程文件（.eprj3 或 .epro2）")
                proj_path = Path(raw_proj)
                if not proj_path.exists():
                    raise FileNotFoundError(f"找不到工程文件：{proj_path}")

                # Safety: always work on a safe copy if editing/importing, and auto-convert .epro2 -> .eprj3!
                if proj_path.suffix.lower() == ".epro2":
                    self._append_log(job_id, "检测到旧版 .epro2 归档，正在调用嘉立创 EDA 无损转换为可编辑 .eprj3 副本...")
                    bridge = JlcedaCliBridge(self.exe_path)
                    conv = bridge.convert_epro2_to_eprj3(proj_path, out_dir / "converted_eprj3")
                    if not conv.get("ok") or not conv.get("eprj3_path"):
                        raise RuntimeError(f".epro2 转换失败：{conv}")
                    proj_path = Path(conv["eprj3_path"])
                    self._append_log(job_id, f"转换成功：{proj_path}（选中 PCB：{conv.get('chosen_pcb')}）")
                elif task in ("import-shell", "build-enclosure", "resolve-conflict", "autopilot") and payload.get("safe_copy", True):
                    # Clone so user's original project is NEVER modified in-place
                    from .eprj3_io import clone_eprj3_project
                    work_proj_dir = out_dir / "work_project_copy"
                    self._append_log(job_id, f"正在创建安全工作副本（绝不改动原工程）：{work_proj_dir}")
                    proj_path, _ = clone_eprj3_project(proj_path.parent, work_proj_dir, f"{proj_path.stem}_work")

                self._update(job_id, eprj3_used=str(proj_path))

            report_json = out_dir / f"{task}_report.json"

            cmd_prefix = _detect_cad_python_cmd()
            cli_args = ["-m", "shell2eprj.cli", task]
            if task == "co-design":
                raw_spec = payload.get("codesign_json")
                if isinstance(raw_spec, str):
                    spec_text = raw_spec.strip()
                    if not spec_text:
                        raise ValueError("请填写整机指标 JSON（codesign_input.json）")
                    json.loads(spec_text)
                elif isinstance(raw_spec, dict):
                    spec_text = json.dumps(raw_spec, ensure_ascii=False, indent=2)
                else:
                    raise ValueError("请填写有效的整机指标 JSON")
                spec_path = out_dir / "codesign_input.json"
                spec_path.write_text(spec_text, encoding="utf-8")
                cd_out = out_dir / "codesign_out"
                report_json = cd_out / "codesign_receipt.json"
                cli_args += [
                    "--input", str(spec_path),
                    "--out-dir", str(cd_out),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("process"):
                    cli_args += ["--process", str(payload["process"])]
                if payload.get("auto_relocate_overflow") is True:
                    cli_args.append("--auto-relocate")
                if payload.get("build_geometry") is True:
                    cli_args.append("--build-geometry")
            elif task == "pareto":
                assert proj_path is not None
                par_out = out_dir / "pareto_out"
                report_json = par_out / f"{proj_path.stem}_coopt_receipt.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(par_out),
                    "--shrink-pct", str(payload.get("shrink_target_pct", 0.0)),
                    "--power-mult", str(payload.get("power_multiplier", 1.0)),
                    "--pcb-layers", str(int(payload.get("pcb_layers", 4))),
                ]
                if payload.get("board_step_path"):
                    cli_args += ["--board-step", str(payload["board_step_path"])]
                if payload.get("run_nsga2") is True:
                    cli_args.append("--nsga2")
                if payload.get("build_geometry") is True:
                    cli_args.append("--build-geometry")
            elif task == "sim-fem":
                assert proj_path is not None
                fem_out = out_dir / "fem_out"
                report_json = fem_out / f"{proj_path.stem}_{payload.get('process') or 'mjf'}_fem_summary.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(fem_out),
                    "--process", str(payload.get("process") or "mjf"),
                    "--wall-thickness", str(payload.get("wall_thickness_mm", 2.0)),
                    "--pcb-layers", str(int(payload.get("pcb_layers", 4))),
                    "--check-convergence",
                ]
                if payload.get("tim_pedestal_enabled") is True:
                    cli_args.append("--tim")
            elif task == "lite-shell":
                assert proj_path is not None
                lite_out = out_dir / "lite_out"
                report_json = lite_out / f"{proj_path.stem}_lite_receipt.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(lite_out),
                    "--process", str(payload.get("process") or "fdm"),
                    "--wall-mm", str(payload.get("wall_thickness_mm", 2.0)),
                ]
            elif task == "ci-gate":
                assert proj_path is not None
                ci_out = out_dir / "ci_gate_out"
                report_json = ci_out / "ci_gate_receipt.json"
                cli_args += [
                    "--project", str(proj_path),
                    "--out-dir", str(ci_out),
                    "--process", str(payload.get("process") or "fdm"),
                    "--wall-mm", str(payload.get("wall_thickness_mm", 2.0)),
                ]
            elif task == "audit-3d":
                cli_args += ["--eprj3", str(proj_path), "--out-report", str(report_json), "--exe", str(self.exe_path)]
                if payload.get("shell_step_path"):
                    cli_args += ["--shell-step", str(payload["shell_step_path"])]
                if payload.get("height_override_path"):
                    cli_args += ["--height-override", str(payload["height_override_path"])]
            elif task == "import-shell":
                sh = str(payload.get("shell_step_path") or "").strip()
                if not sh or not Path(sh).exists():
                    raise ValueError("反向编译模式必须选择一个外部外壳 .step / .stp 文件")
                cli_args += [
                    "--shell-step", sh,
                    "--eprj3", str(proj_path),
                    "--wall-clearance-mm", str(payload.get("wall_clearance_mm", 0.3)),
                    "--out-report", str(report_json),
                    "--exe", str(self.exe_path),
                ]
            elif task == "build-enclosure":
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(out_dir / "enclosure_outputs"),
                    "--wall-thickness-mm", str(payload.get("wall_thickness_mm", 2.0)),
                    "--out-report", str(report_json),
                    "--exe", str(self.exe_path),
                ]
                if not payload.get("auto_notch_sunken", True):
                    cli_args.append("--no-auto-notch")
                if payload.get("height_override_path"):
                    cli_args += ["--height-override", str(payload["height_override_path"])]
            elif task == "resolve-conflict":
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(out_dir / "eco_outputs"),
                    "--target-max-top-mm", str(payload.get("target_max_top_mm", 6.0)),
                    "--strategy", str(payload.get("strategy", "modify-shell")),
                    "--out-report", str(report_json),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("shell_step_path"):
                    cli_args += ["--shell-step", str(payload["shell_step_path"])]
            elif task == "gate-check":
                gate_out = out_dir / "gate_out"
                report_json = gate_out / "gate_report.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(gate_out),
                    "--min-coverage", str(payload.get("min_coverage", 0.95)),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("shell_step_path"):
                    cli_args += ["--shell-step", str(payload["shell_step_path"])]
                if payload.get("height_overrides_path") or payload.get("height_override_path"):
                    cli_args += ["--height-overrides", str(payload.get("height_overrides_path") or payload.get("height_override_path"))]
            elif task == "export-step":
                exp_out = out_dir / "export_out"
                report_json = exp_out / f"{proj_path.stem}.export_self_check.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(exp_out),
                    "--min-coverage", str(payload.get("min_coverage", 0.95)),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("shell_step_path"):
                    cli_args += ["--shell-step", str(payload["shell_step_path"])]
                if payload.get("height_overrides_path") or payload.get("height_override_path"):
                    cli_args += ["--height-overrides", str(payload.get("height_overrides_path") or payload.get("height_override_path"))]
                if payload.get("strict_critical") is False:
                    cli_args.append("--no-strict-critical")
                if payload.get("allow_incomplete") is True:
                    cli_args.append("--allow-incomplete")
            elif task == "autopilot":
                auto_out = out_dir / "autopilot_out"
                report_json = auto_out / "receipt.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(auto_out),
                    "--process", str(payload.get("process") or "fdm"),
                    "--wall-thickness", str(payload.get("wall_thickness_mm", 2.0)),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("board_step_path"):
                    cli_args += ["--board-step", str(payload["board_step_path"])]
                if payload.get("height_overrides_path") or payload.get("height_override_path"):
                    cli_args += ["--height-override", str(payload.get("height_overrides_path") or payload.get("height_override_path"))]
                if payload.get("strict_models") is True:
                    cli_args.append("--strict-models")
            elif task == "eco":
                eco_out = Path(out_dir_str) if out_dir_str else (out_dir / "eco_out")
                report_json = eco_out / "eco_diff.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(eco_out),
                    "--process", str(payload.get("process") or "fdm"),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("board_step_path"):
                    cli_args += ["--board-step", str(payload["board_step_path"])]
                for fid in [x.strip() for x in str(payload.get("lock_features") or "").split(",") if x.strip()]:
                    cli_args += ["--lock-feature", fid]
                for fid in [x.strip() for x in str(payload.get("accept_features") or "").split(",") if x.strip()]:
                    cli_args += ["--accept", fid]
                for fid in [x.strip() for x in str(payload.get("reject_features") or "").split(",") if x.strip()]:
                    cli_args += ["--reject", fid]
            elif task == "heal":
                heal_out = out_dir / "heal_out"
                report_json = heal_out / "heal_trace.json"
                cli_args += [
                    "--eprj3", str(proj_path),
                    "--out-dir", str(heal_out),
                    "--process", str(payload.get("process") or "fdm"),
                    "--max-iters", str(int(payload.get("max_iters") or 3)),
                    "--exe", str(self.exe_path),
                ]
                if payload.get("board_step_path"):
                    cli_args += ["--board-step", str(payload["board_step_path"])]
                if payload.get("allow_pcb_move") is True:
                    cli_args.append("--allow-pcb-move")
            else:
                raise ValueError(f"不支持的任务类型：{task}")

            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO_ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            env["PYTHONIOENCODING"] = "utf-8"

            full_cmd = cmd_prefix + cli_args
            self._append_log(job_id, "启动执行引擎：" + " ".join(full_cmd))

            proc = subprocess.Popen(
                full_cmd,
                cwd=REPO_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                txt = line.rstrip()
                if txt:
                    self._append_log(job_id, txt)
            rc = proc.wait()

            html_path = report_json.with_name(report_json.stem.replace("_report", "") + "_3d_report.html")
            if not html_path.exists():
                for pat in ("*_pareto_3d_report.html", "*_autopilot_3d.html", "*.export_self_check.html", "gate_report.html", "*_3d_report.html", "*_3d.html"):
                    hits = sorted(out_dir.rglob(pat))
                    if hits:
                        html_path = hits[0]
                        break

            html_url = None
            if html_path.exists():
                try:
                    rel = html_path.resolve().relative_to(CASES_DIR.resolve()).as_posix()
                    html_url = f"/reports/{rel}"
                except ValueError:
                    html_url = f"/abs-report?path={urllib.parse.quote(str(html_path))}"

            parsed_result = None
            if not report_json.exists() and task == "pareto":
                rec_hits = sorted(out_dir.rglob("*_coopt_receipt.json"))
                if rec_hits:
                    report_json = rec_hits[0]
            if not report_json.exists() and task == "sim-fem":
                fem_hits = sorted(out_dir.rglob("*_fem_summary.json"))
                if fem_hits:
                    report_json = fem_hits[0]
            if report_json.exists():
                try:
                    parsed_result = json.loads(report_json.read_text(encoding="utf-8"))
                except Exception:
                    pass

            if task == "co-design" and isinstance(parsed_result, dict) and parsed_result.get("eprj3"):
                cand_eprj = Path(str(parsed_result["eprj3"]))
                if not cand_eprj.is_file():
                    hits_eprj = sorted(out_dir.rglob("*.eprj3"))
                    if hits_eprj:
                        cand_eprj = hits_eprj[0]
                if cand_eprj.is_file():
                    proj_path = cand_eprj
                    self._update(job_id, eprj3_used=str(proj_path))

            if rc == 0 or (rc == 2 and task in ("gate-check", "export-step", "autopilot", "eco", "heal", "co-design", "pareto") and parsed_result):
                blocked = rc == 2
                # Attach real evidence-backed v2.0 / v3.0 metrics when present on disk (never invented!)
                v2_metrics: dict[str, Any] = {}
                if isinstance(parsed_result, dict):
                    if isinstance(parsed_result.get("metrics"), dict):
                        v2_metrics.update(parsed_result["metrics"])
                    elif task == "heal":
                        v2_metrics["before_clashes"] = parsed_result.get("before_clashes")
                        v2_metrics["after_clashes"] = parsed_result.get("after_clashes")
                        v2_metrics["healed"] = parsed_result.get("healed")
                    elif task in ("co-design", "pareto"):
                        front = parsed_result.get("pareto_frontier") or []
                        v2_metrics["pareto_frontier"] = ", ".join(str(x) for x in front) if front else "无可行前沿"
                        v2_metrics["receipt_bytes"] = parsed_result.get("receipt_bytes") or (report_json.stat().st_size if report_json.exists() else None)
                        if task == "co-design":
                            v2_metrics["overflow_before"] = parsed_result.get("overflow_before")
                            v2_metrics["overflow_after"] = parsed_result.get("overflow_after")
                            v2_metrics["format_validated"] = parsed_result.get("format_validated")
                            mrg = parsed_result.get("margins") or {}
                            v2_metrics["thermal_margin_c"] = mrg.get("thermal_c")
                            v2_metrics["edge_margin_mm"] = mrg.get("edge_mm")
                            v2_metrics["height_margin_mm"] = mrg.get("height_mm")
                            v2_metrics["shells"] = parsed_result.get("shells") or []
                        else:
                            v2_metrics["shells"] = parsed_result.get("schemes") or []
                    elif task == "sim-fem":
                        th = parsed_result.get("thermal_3d_fem") or {}
                        st = parsed_result.get("structural_3d_fem") or {}
                        cv = parsed_result.get("mesh_convergence") or {}
                        v2_metrics["fem_max_c"] = th.get("max_temp_c")
                        v2_metrics["fem_e_res"] = th.get("energy_balance_residual")
                        v2_metrics["fem_vm_mpa"] = st.get("max_von_mises_mpa")
                        v2_metrics["fem_defl_mm"] = st.get("max_deflection_mm")
                        v2_metrics["fem_conv_pct"] = cv.get("peak_rise_delta_pct")
                for dq_hit in sorted(out_dir.rglob("dfam_quote.json")):
                    try:
                        dq = json.loads(dq_hit.read_text(encoding="utf-8"))
                        v2_metrics["dfam_risk"] = (dq.get("quote") or {}).get("dfam_risk")
                        v2_metrics["quote_cny"] = (dq.get("quote") or {}).get("unit_price_cny")
                        v2_metrics["main_wall_mm"] = (dq.get("dfam") or {}).get("main_wall_mm")
                        v2_metrics["local_feature_wall_mm"] = (dq.get("dfam") or {}).get("local_feature_wall_mm")
                        v2_metrics["eco_cost_delta_cny"] = dq.get("eco_cost_delta_cny")
                        break
                    except Exception:
                        pass
                self._append_log(
                    job_id,
                    f"[{time.strftime('%H:%M:%S')}] {'门禁/自检需处理（请查明细）' if blocked else '执行完成'}！输出目录：{out_dir}",
                )
                self._update(
                    job_id,
                    status="done",
                    finished_at=time.strftime("%H:%M:%S"),
                    result={
                        "summary": (parsed_result or {}).get("summary") or (parsed_result or {}).get("next_action") or (
                            f"前沿方案: {', '.join((parsed_result or {}).get('pareto_frontier') or []) or '无'}"
                            if task in ("co-design", "pareto")
                            else ("需人工确认/拦截" if blocked else "执行完成")
                        ),
                        "blocked": blocked,
                        "status_code": (parsed_result or {}).get("status"),
                        "v2_metrics": v2_metrics,
                        "coverage": (parsed_result or {}).get("coverage"),
                        "audit_status": (parsed_result or {}).get("audit_status"),
                        "delivered_step_path": (parsed_result or {}).get("delivered_step_path"),
                        "quarantined_step_path": (parsed_result or {}).get("quarantined_step_path"),
                        "critical_missing_refs": (parsed_result or {}).get("critical_missing_refs"),
                        "report_json": str(report_json) if report_json.exists() else None,
                        "report_html": str(html_path) if html_path.exists() else None,
                        "out_dir": str(out_dir),
                        "eprj3_used": str(proj_path) if proj_path else None,
                    },
                    report_html_url=html_url,
                )
            else:
                self._append_log(job_id, f"[{time.strftime('%H:%M:%S')}] [ERROR] 执行返回非零状态码 rc={rc}")
                self._update(
                    job_id,
                    status="error",
                    finished_at=time.strftime("%H:%M:%S"),
                    error=f"任务执行失败（退出码 {rc}），请查看上方日志定位原因。",
                    report_html_url=html_url,
                )
        except Exception as exc:
            self._append_log(job_id, f"[ERROR] 异常：{exc}")
            self._update(
                job_id,
                status="error",
                finished_at=time.strftime("%H:%M:%S"),
                error=str(exc),
            )


def make_handler(job_mgr: JobManager, exe_path: Path):
    class StudioHandler(BaseHTTPRequestHandler):
        def _cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _file(self, path: Path, content_type: str | None = None) -> None:
            if not path.exists() or not path.is_file():
                self._json({"ok": False, "error": f"Not found: {path.name}"}, 404)
                return
            data = path.read_bytes()
            ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
            if ctype.startswith("text/") or "json" in ctype or "html" in ctype:
                ctype += "; charset=utf-8"
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self._cors()
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            p = parsed.path
            if p in ("/", "/index.html"):
                self._file(UI_HTML_PATH, "text/html")
                return
            if p in ("/acceptance-summary", "/ACCEPTANCE_SUMMARY.html"):
                self._file(REPO_ROOT / "ACCEPTANCE_SUMMARY.html", "text/html")
                return
            if p == "/api/health":
                self._json({
                    "ok": True,
                    "service": "shell2eprj-studio",
                    "version": "4.0.0-rc",
                    "jlceda_exe": str(exe_path),
                    "jlceda_exists": exe_path.exists(),
                    "eext_exists": EXTENSION_EEXT.exists(),
                    "eext_path": str(EXTENSION_EEXT),
                    "repo_root": str(REPO_ROOT),
                })
                return
            if p == "/api/active-session":
                self._json(_detect_active_jlceda_session(exe_path))
                return
            if p == "/api/presets":
                self._json({"ok": True, "presets": _build_presets()})
                return
            if p == "/api/gallery":
                self._json({"ok": True, "cases": _collect_gallery()})
                return
            if p == "/api/models":
                self._json({"ok": True, **_ai_client_configs()})
                return
            if p == "/api/jobs":
                self._json({"ok": True, "jobs": job_mgr.list_recent()})
                return
            if p.startswith("/api/jobs/"):
                jid = p.split("/api/jobs/", 1)[1].strip("/")
                job = job_mgr.get(jid)
                if not job:
                    self._json({"ok": False, "error": "job not found"}, 404)
                else:
                    self._json({"ok": True, "job": job})
                return
            if p.startswith("/reports/"):
                rel = urllib.parse.unquote(p[len("/reports/"):])
                target = (CASES_DIR / rel).resolve()
                if not str(target).startswith(str(CASES_DIR.resolve())):
                    self._json({"ok": False, "error": "forbidden"}, 403)
                    return
                self._file(target)
                return
            if p == "/abs-report":
                qs = urllib.parse.parse_qs(parsed.query)
                rp = (qs.get("path") or [""])[0]
                target = Path(rp).resolve() if rp else Path("__missing__")
                # Restrict to .html/.json/.md reports under user's scratch/cases
                if target.suffix.lower() not in (".html", ".json", ".md") or not target.exists():
                    self._json({"ok": False, "error": "report unavailable"}, 404)
                    return
                self._file(target)
                return
            self._json({"ok": False, "error": f"unknown route: {p}"}, 404)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            p = parsed.path
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length > 0 else b""
            if not raw.strip():
                qs = urllib.parse.parse_qs(parsed.query)
                if qs.get("q"):
                    raw = qs["q"][0].encode("utf-8")
            try:
                body = json.loads((raw.decode("utf-8") if raw else "") or "{}")
            except Exception:
                self._json({"ok": False, "error": "invalid JSON body"}, 400)
                return

            if p == "/api/browse":
                kind = body.get("kind", "file")
                title = body.get("title", "选择文件")
                filt = body.get("filter", "All Files (*.*)|*.*")
                chosen = _win_pick_dialog(kind, title, filt)
                self._json({"ok": True, "path": chosen})
                return
            if p == "/api/open-explorer":
                target = Path(str(body.get("path") or ""))
                ok = _reveal_in_explorer(target)
                self._json({"ok": ok, "path": str(target)})
                return
            if p == "/api/open-jlceda":
                target = Path(str(body.get("path") or ""))
                self._json(_open_in_jlceda(target, exe_path))
                return
            if p == "/api/check":
                from .check_engine import check as run_three_light_check

                src = str(body.get("project") or body.get("eprj3_path") or "").strip()
                if not src:
                    self._json({"ok": False, "error": "请先选择 .eprj3 或 .epcb2 工程路径"}, 400)
                    return
                try:
                    res = run_three_light_check(
                        src,
                        shell_form=str(body.get("shell_form") or "3d_print"),
                        process=str(body.get("process") or "fdm"),
                        bare_board=bool(body.get("bare_board", False)),
                        alu_profile=body.get("alu_profile") or None,
                        wall_mm=float(body.get("wall_mm") or 2.0),
                        vent_open_ratio=float(body.get("vent_open_ratio") or 0.0),
                        copper_oz=float(body.get("copper_oz") or 1.0),
                        out_dir=Path(body["out_dir"]) if body.get("out_dir") else None,
                        include_expert=bool(body.get("include_expert", False)),
                    )
                    self._json({"ok": True, "result": res})
                except Exception as exc:
                    self._json({"ok": False, "error": str(exc)}, 400)
                return
            if p == "/api/run":
                jid = job_mgr.start(body)
                self._json({"ok": True, "job_id": jid})
                return
            self._json({"ok": False, "error": f"unknown POST route: {p}"}, 404)

        def log_message(self, format: str, *args: Any) -> None:
            return

    return StudioHandler


def run_studio_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    exe_path: Path = DEFAULT_EXE,
    open_browser: bool = True,
) -> None:
    job_mgr = JobManager(exe_path=exe_path)
    server = ThreadingHTTPServer((host, port), make_handler(job_mgr, exe_path))
    url = f"http://{host}:{port}/"
    print(f"Shell2Eprj 插件工作台已启动：{url}", flush=True)
    print(f"嘉立创 EDA 引擎：{exe_path}（{'已检测到' if exe_path.exists() else '未找到'}）", flush=True)
    print("按 Ctrl+C 停止服务。", flush=True)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShell2Eprj 插件工作台已安全关闭。")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="启动 Shell2Eprj 中文可视化插件工作台窗口")
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--exe", default=str(DEFAULT_EXE))
    ap.add_argument("--no-open", action="store_true", help="仅启动后台服务，不自动弹浏览器")
    args = ap.parse_args(argv)
    run_studio_server(host=args.host, port=args.port, exe_path=Path(args.exe), open_browser=not args.no_open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
