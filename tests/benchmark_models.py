"""shell2eprj 全通道模型兼容性基准 (v2).

同一组 3 道标准题，跑遍 OpenCode 免费池 / Our-Free / OpenRouter / Codex CLI /
Claude Code CLI，用真实的 ``mcp_server.TOOLS`` JSON Schema + ``model_compat``
跨模型容错护栏做双指标判定（原生严格通过 / 护栏兼容通过），并支持单轮自动纠偏
(pass@2)、认证熔断、分批合并。

纯标准库。所有子进程 stdin=DEVNULL，防 Windows 管道挂起。

用法:
    python tests/benchmark_models.py                      # 全量 25 个
    python tests/benchmark_models.py --filter deepseek    # 单模型/子串
    python tests/benchmark_models.py --merge              # 合并已有日志重出总表
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
LOG_DIR = ROOT / "tests" / "multi_model_logs"
DOC_PATH = ROOT / "docs" / "MULTI_MODEL_COMPATIBILITY.md"
SUMMARY_PATH = LOG_DIR / "benchmark_summary.json"

OC_EXE_CANDIDATES = [
    Path.home() / "AppData" / "Local" / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe",
    Path.home() / "AppData" / "Roaming" / "ai.opencode.desktop" / "cli" / "2.3.0-x64" / "opencode-cli.exe",
]
CODEX_GLOB = r"C:\Program Files\WindowsApps\OpenAI.Codex*\app\resources\codex.exe"

sys.path.insert(0, str(SRC))
MCP = importlib.import_module("shell2eprj.mcp_server")
COMPAT = importlib.import_module("shell2eprj.model_compat")
TOOLS = MCP.TOOLS

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# --------------------------------------------------------------------------- #
# 1. 待测模型目录 (17 条有效 CLI 路线 + 2 条宿主模型 = 19 路；已清理 8 个退役/404/本机缺密钥模型)
# --------------------------------------------------------------------------- #

MODEL_CATALOG = [
    # OpenAI Codex CLI (免费 ChatGPT 账号自动匹配 gpt-6-luna)
    ("codex", "OpenAI (Codex)", "gpt-6-luna"),
    # Claude Code CLI (真实响应模型 ID 从 modelUsage 自动解析，如实呈现不张冠李戴)
    ("claude", "DeepSeek (Claude Code CLI 协议兼容)", "claude-default"),
    # OpenCode 原生免费池（已实测全通 + 今日额度到期明日补测）
    ("opencode", "DeepSeek", "opencode/deepseek-v4.1-flash-free"),
    ("opencode", "Xiaomi (小米)", "opencode/mimo-v2.6-flash-free"),
    ("opencode", "Tencent (腾讯混元)", "opencode/hy4-flash-free"),
    ("opencode", "NVIDIA", "opencode/nemotron-3.5-lightning-free"),
    ("opencode", "NVIDIA", "opencode/nemotron-3.5-super-vl-free"),
    ("opencode", "Meta", "opencode/muse-ember-1.1-free"),
    ("opencode", "OpenCode Free", "opencode/big-pickle"),
    # 今日 OpenCode 免费池额度到期，待明日刷新补测
    ("opencode", "Recursive", "opencode/flint-v1.1-free"),
    ("opencode", "SubQ", "opencode/subq-savant-1.4-free"),
    ("opencode", "OpenCode Free", "opencode/iceman-free"),
    ("opencode", "OpenCode Free", "opencode/seaglass-alpha-free"),
    # 经本机 OpenAI 兼容网关 / OpenRouter 免费通道直连的基础模型（按真实基础模型公司归属标注）
    ("openai-compat", "Reflection AI", "reflection/beam-contributor"),
    ("opencode", "Liquid AI", "openrouter/liquid/lfm-3-1.7b:free"),
    # 经本机 OpenAI 兼容网关调用的具名厂商模型与聚合自动路由（按真实公司/路由性质标注）
    ("opencode", "NVIDIA (英伟达)", "our-free/nvidia/nemotron-3.5-super-vl:free"),
    ("opencode", "聚合路由（OpenAI 兼容自动切换）", "our-free/combo:free-auto"),
    ("opencode", "聚合路由（Kilo Code Auto）", "our-free/kilo-auto/free"),
    ("opencode", "聚合路由（OpenRouter Auto）", "our-free/openrouter/free"),
]

# --------------------------------------------------------------------------- #
# 2. 题目定义 + 业务预期
# --------------------------------------------------------------------------- #

TASKS = [
    {
        "id": "T1",
        "tool": "shell2eprj_build_enclosure",
        "prompt": (
            "帮我对 C:/work/sunken_typec_board.eprj3 生成双档外壳输出到 C:/work/out_c1，"
            "开启沉板自动挖槽、免螺丝卡扣和蜂窝散热孔，壁厚 2.0mm。"
        ),
    },
    {
        "id": "T2",
        "tool": "shell2eprj_import_shell",
        "prompt": (
            "把 SolidWorks 导出的异形阶梯外壳 C:/work/l_shell.step 反向编译进 "
            "C:/work/board.eprj3，板边间隙 0.3mm，写完后立刻执行嘉立创原生 DRC 检查限高违例。"
        ),
    },
    {
        "id": "T3",
        "tool": "shell2eprj_resolve_conflict",
        "prompt": (
            "项目 C:/work/board.eprj3 改版要把板面净高压缩到 6.0mm，结果高按键 SW1 顶壳了；"
            "请在不动 PCB 布局的前提下通过改壳开窗方案解决冲突，产物放到 C:/work/out_eco。"
        ),
    },
]

AUTH_MARKERS = ("freeusagelimiterror", "free usage limit", "rate limit", "rate_limit",
                "too many requests", "unauthorized", "forbidden", "quota",
                "insufficient", "credits", "登录", "额度", "会员", "subscription")
AUTH_CODE_RE = re.compile(r"(?:http|status|code|error)[\s:=]{0,4}(?:401|403|429)\b", re.IGNORECASE)
NOTFOUND_MARKERS = ("model_not_found", "model not found", "no such model", "not found")
NOTFOUND_CODE_RE = re.compile(r"(?:http|status|code|error)[\s:=]{0,4}404\b", re.IGNORECASE)


def _norm_path(value) -> str:
    return str(value).replace("\\", "/").strip().lower()


def _path_ok(arguments: dict, key: str, needle: str) -> bool:
    value = arguments.get(key)
    return isinstance(value, str) and needle.lower() in _norm_path(value)


def _num_ok(arguments: dict, key: str, target: float, tol: float = 1e-3) -> bool:
    value = arguments.get(key)
    return isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value - target) < tol


def semantic_check(task_id: str, tool: str | None, args: dict) -> list[str]:
    """业务预期值核对（在 model_compat 归一化之后）。"""
    errs: list[str] = []
    want = {"T1": "shell2eprj_build_enclosure", "T2": "shell2eprj_import_shell",
            "T3": "shell2eprj_resolve_conflict"}[task_id]
    if tool != want:
        return [f"tool 应为 {want}，实际 {tool!r}"]
    if task_id == "T1":
        if not _path_ok(args, "eprj3_path", "sunken_typec_board.eprj3"):
            errs.append(f"eprj3_path 不匹配: {args.get('eprj3_path')!r}")
        if not _path_ok(args, "out_dir", "out_c1"):
            errs.append(f"out_dir 不匹配: {args.get('out_dir')!r}")
        for key in ("auto_notch_sunken", "enable_snap_fit", "enable_hex_vents"):
            if args.get(key) is not True:
                errs.append(f"{key} 应为 True，实际 {args.get(key)!r}")
        if not _num_ok(args, "wall_thickness_mm", 2.0):
            errs.append(f"wall_thickness_mm 应为 2.0，实际 {args.get('wall_thickness_mm')!r}")
    elif task_id == "T2":
        if not _path_ok(args, "shell_step_path", "l_shell.step"):
            errs.append(f"shell_step_path 不匹配: {args.get('shell_step_path')!r}")
        if not _path_ok(args, "eprj3_path", "board.eprj3"):
            errs.append(f"eprj3_path 不匹配: {args.get('eprj3_path')!r}")
        if not _num_ok(args, "wall_clearance_mm", 0.3):
            errs.append(f"wall_clearance_mm 应为 0.3，实际 {args.get('wall_clearance_mm')!r}")
        if args.get("run_client_drc") is not True:
            errs.append(f"run_client_drc 应为 True，实际 {args.get('run_client_drc')!r}")
    else:
        if not _path_ok(args, "eprj3_path", "board.eprj3"):
            errs.append(f"eprj3_path 不匹配: {args.get('eprj3_path')!r}")
        if not _path_ok(args, "out_dir", "out_eco"):
            errs.append(f"out_dir 不匹配: {args.get('out_dir')!r}")
        if not _num_ok(args, "target_max_top_mm", 6.0):
            errs.append(f"target_max_top_mm 应为 6.0，实际 {args.get('target_max_top_mm')!r}")
        if args.get("strategy") != "modify-shell":
            errs.append(f"strategy 应为 'modify-shell'，实际 {args.get('strategy')!r}")
    return errs


# --------------------------------------------------------------------------- #
# 3. Prompt 构造（紧凑 Schema，禁止工具调用）
# --------------------------------------------------------------------------- #

def _compact_schema() -> str:
    shaped = []
    for tool in TOOLS:
        schema = tool.get("inputSchema") or {}
        props = {}
        for key, prop in (schema.get("properties") or {}).items():
            item = {"type": prop.get("type", "string")}
            if "enum" in prop:
                item["enum"] = prop["enum"]
            props[key] = item
        shaped.append({"name": tool["name"], "required": schema.get("required", []),
                       "properties": props})
    return json.dumps(shaped, ensure_ascii=False, separators=(",", ":"))


SCHEMA_TEXT = _compact_schema()


def build_prompt(task_prompt: str) -> str:
    return (
        "你是 shell2eprj MCP 服务器的工具规划器。可用工具紧凑 JSON Schema：\n"
        f"{SCHEMA_TEXT}\n\n"
        f"用户请求：{task_prompt}\n\n"
        "要求：禁止调用任何本地工具，禁止解释、禁止代码块、禁止思考过程。"
        '直接仅输出一行 JSON：{"tool":"...","arguments":{...},"rationale":"..."}'
    )


def build_repair_prompt(task_prompt: str, hint: str, errs: list[str]) -> str:
    detail = "\n".join(f" - {e}" for e in errs[:6])
    return (
        f"{build_prompt(task_prompt)}\n\n"
        "上一轮输出不合格，请修正后重新输出同一格式的单行 JSON（只输出 JSON）：\n"
        f"{hint}\n{detail}"
    )


# --------------------------------------------------------------------------- #
# 4. 三种通道调用器
# --------------------------------------------------------------------------- #

def _result(ok=False, text="", error=None, error_kind=None, elapsed=0.0,
            actual_model=None, cmd="") -> dict:
    return {"ok": ok, "text": text, "error": error, "error_kind": error_kind,
            "elapsed_s": round(elapsed, 1), "actual_model": actual_model, "cmd_display": cmd}


def _run(cmd: list[str], timeout: int, env=None, input_text: str | None = None):
    if input_text is None:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=timeout, env=env,
                              text=True, encoding="utf-8", errors="replace",
                              creationflags=NO_WINDOW)
    return subprocess.run(cmd, input=input_text, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout, env=env,
                          text=True, encoding="utf-8", errors="replace",
                          creationflags=NO_WINDOW)


def _classify(blob: str) -> tuple[str | None, str | None]:
    low = blob.lower()
    if any(marker in low for marker in NOTFOUND_MARKERS) or NOTFOUND_CODE_RE.search(blob):
        return "model_not_found", "路由或模型不存在 (404 / not found)"
    if any(marker in low for marker in AUTH_MARKERS) or AUTH_CODE_RE.search(blob):
        return "auth_or_quota", "鉴权/额度/会员受限"
    if "error" in low or "failed" in low:
        return "model_error", "通道或模型返回错误"
    return None, None


def resolve_opencode() -> Path | None:
    for path in OC_EXE_CANDIDATES:
        if path.exists():
            return path
    return None


def resolve_codex() -> Path | None:
    hits = [Path(p) for p in glob.glob(CODEX_GLOB)]
    hits.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
    return hits[0] if hits else None


def run_opencode(model_id: str, prompt: str, timeout: int) -> dict:
    exe = resolve_opencode()
    if exe is None:
        return _result(error="opencode-cli.exe 未找到", error_kind="cli_missing")
    tmp = Path(tempfile.mkdtemp(prefix="ocbench_"))
    env = os.environ.copy()
    iso_vars = ("XDG_CACHE_HOME", "XDG_STATE_HOME") if model_id.startswith("openrouter/") else (
        "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"
    )
    for var in iso_vars:
        folder = tmp / var.lower()
        folder.mkdir(parents=True, exist_ok=True)
        env[var] = str(folder)
    base = [str(exe)]
    variants = [base + ["--standalone", "run", "--model", model_id, "--format", "json", prompt],
                base + ["run", "--model", model_id, "--format", "json", prompt]]
    proc = None
    start = time.time()
    try:
        for attempt in (1, 2):
            for index, cmd in enumerate(variants):
                try:
                    proc = _run(cmd, timeout, env)
                except subprocess.TimeoutExpired:
                    return _result(error=f"超时 {timeout}s", error_kind="timeout",
                                   elapsed=time.time() - start,
                                   cmd=" ".join(variants[0][:8]) + " ...")
                except OSError as exc:
                    return _result(error=f"启动失败: {exc}", error_kind="cli_missing",
                                   elapsed=time.time() - start)
                if proc.returncode in (3221225794, -1073741502) and attempt == 1:
                    time.sleep(1.5)
                    break
                if index == 0 and "standalone" in (proc.stderr or "").lower() \
                        and "unknown" in (proc.stderr or "").lower():
                    continue  # 该 CLI 版本不认 --standalone，退回不带该参数
                break
            else:
                continue
            if proc.returncode not in (3221225794, -1073741502):
                break
    finally:
        elapsed = time.time() - start
        shutil.rmtree(tmp, ignore_errors=True)

    cmd_display = f"{exe.name} run --model {model_id} --format json <prompt>"
    stdout, stderr = proc.stdout or "", proc.stderr or ""

    chunks: list[str] = []
    err_events: list[str] = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "text":
            part = event.get("part") or {}
            if isinstance(part, dict) and part.get("text"):
                chunks.append(str(part["text"]))
        elif event.get("type") == "error":
            err_events.append(json.dumps(event, ensure_ascii=False))

    text = "".join(chunks).strip()
    if text and not err_events:
        return _result(True, text, None, None, elapsed, None, cmd_display)
    err_blob = ("\n".join(err_events) + "\n" + stderr).strip() or stdout
    kind, message = _classify(err_blob)
    if text:
        return _result(True, text, message, kind, elapsed, None, cmd_display)
    tail = err_blob.strip()[-240:]
    if kind is None:
        kind, message = "empty_reply", f"无文本输出 (rc={proc.returncode}) {tail}"
    else:
        message = f"{message} | {tail[:140]}" if tail else message
    return _result(False, "", message, kind, elapsed, None, cmd_display)


def run_codex(model_id: str, prompt: str, timeout: int) -> dict:
    exe = resolve_codex()
    if exe is None:
        return _result(error="Codex CLI 未找到", error_kind="cli_missing")
    out_dir = Path(tempfile.mkdtemp(prefix="codexbench_"))
    out_txt = out_dir / "last_message.txt"
    cmd = [str(exe), "exec", "--ignore-user-config", "--ephemeral",
           "--skip-git-repo-check", "--sandbox", "read-only",
           "-o", str(out_txt), prompt]
    cmd_display = f"codex exec --ignore-user-config ({model_id}) <prompt>"
    start = time.time()
    try:
        proc = _run(cmd, max(90, timeout))
    except subprocess.TimeoutExpired:
        shutil.rmtree(out_dir, ignore_errors=True)
        return _result(error=f"超时 {max(90, timeout)}s", error_kind="timeout", cmd=cmd_display)
    except OSError as exc:
        shutil.rmtree(out_dir, ignore_errors=True)
        return _result(error=f"启动失败: {exc}", error_kind="cli_missing", cmd=cmd_display)
    elapsed = time.time() - start
    text = out_txt.read_text(encoding="utf-8", errors="replace").strip() if out_txt.exists() else ""
    if not text:
        text = (proc.stdout or "").strip()
    shutil.rmtree(out_dir, ignore_errors=True)
    stderr_txt = proc.stderr or ""
    actual = None
    m = re.search(r"(?m)^model:\s*(\S+)", stderr_txt)
    if m:
        actual = m.group(1).strip()
    blob = stderr_txt + "\n" + (proc.stdout or "")
    kind, message = _classify(blob)
    if text:
        return _result(True, text, message if kind == "auth_or_quota" else None,
                       kind if kind == "auth_or_quota" else None, elapsed, actual, cmd_display)
    return _result(False, "", (message or f"无输出 (rc={proc.returncode})") + " | " + stderr_txt.strip()[-200:],
                   kind or "empty_reply", elapsed, actual, cmd_display)


def run_claude(model_id: str, prompt: str, timeout: int) -> dict:
    exe = shutil.which("claude") or str(Path.home() / "AppData" / "Roaming" / "npm" / "claude.CMD")
    if not Path(exe).exists() and not shutil.which("claude"):
        return _result(error="claude CLI 未找到", error_kind="cli_missing")
    cmd = [exe, "-p", "--output-format", "json", "--no-session-persistence",
           "--disallowedTools", "Bash,Edit,Write,Read,Glob,Grep"]
    cmd_display = f"claude -p --output-format json ({model_id})"
    start = time.time()
    try:
        proc = _run(cmd, max(90, timeout), input_text=prompt)
    except subprocess.TimeoutExpired:
        return _result(error=f"超时 {max(90, timeout)}s", error_kind="timeout", cmd=cmd_display)
    except OSError as exc:
        return _result(error=f"启动失败: {exc}", error_kind="cli_missing", cmd=cmd_display)
    elapsed = time.time() - start
    stdout, stderr = (proc.stdout or "").strip(), proc.stderr or ""
    actual = None
    text = ""
    is_err = False
    data = None
    try:
        data = json.loads(stdout)
    except ValueError:
        start_brace = stdout.find("{")
        if start_brace >= 0:
            try:
                data = json.loads(stdout[start_brace:])
            except ValueError:
                data = None
    if isinstance(data, dict):
        is_err = bool(data.get("is_error"))
        text = str(data.get("result") or data.get("text") or "").strip()
        usage = data.get("modelUsage")
        if isinstance(usage, dict) and usage:
            actual = next(iter(usage.keys()))
        elif isinstance(data.get("model"), str):
            actual = data["model"]
    if not text and not is_err:
        text = stdout
    if text and not is_err:
        return _result(True, text, None, None, elapsed, actual, cmd_display)
    blob = stderr + "\n" + stdout
    kind, message = _classify(blob)
    return _result(False, "", (message or (stderr or stdout)[-300:]),
                   kind or "model_error", elapsed, actual, cmd_display)


def run_openai_compat(model_id: str, prompt: str, timeout: int) -> dict:
    """直连本机 OpenAI 兼容免费网关（从 ~/.config/opencode/opencode.json 动态读取配置，不硬编码密钥）。"""
    import urllib.request
    cfg_path = Path.home() / ".config" / "opencode" / "opencode.json"
    if not cfg_path.exists():
        return _result(error="未找到本机 OpenAI 兼容网关配置", error_kind="cli_missing")
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        opts = (cfg.get("provider") or {}).get("our-free", {}).get("options") or {}
        base = str(opts.get("baseURL") or "").rstrip("/")
        key = str(opts.get("apiKey") or "")
    except Exception as exc:
        return _result(error=f"读取网关配置失败: {exc}", error_kind="cli_missing")
    if not base:
        return _result(error="网关 baseURL 为空", error_kind="cli_missing")
    cmd_display = f"POST {base}/chat/completions (model={model_id})"
    body = json.dumps({
        "model": model_id,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        elapsed = time.time() - start
        text = str(((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        if text:
            return _result(True, text, None, None, elapsed, None, cmd_display)
        return _result(False, "", "网关返回空内容", "empty_reply", elapsed, None, cmd_display)
    except Exception as exc:
        elapsed = time.time() - start
        detail = ""
        if hasattr(exc, "read"):
            try:
                detail = exc.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
        blob = f"{type(exc).__name__}: {exc} {detail}"
        kind, message = _classify(blob)
        if "timeout" in blob.lower() or "timed out" in blob.lower():
            kind, message = "timeout", f"超时 {timeout}s"
        return _result(False, "", message or blob[:180], kind or "model_error", elapsed, None, cmd_display)


RUNNERS = {"opencode": run_opencode, "codex": run_codex, "claude": run_claude, "openai-compat": run_openai_compat}


# --------------------------------------------------------------------------- #
# 5. 单题评测（model_compat 双指标 + 单轮纠偏）
# --------------------------------------------------------------------------- #

FATAL_KINDS = {"auth_or_quota", "model_not_found", "timeout", "cli_missing"}


def score_reply(task: dict, reply: dict) -> dict:
    parsed, ext_notes = COMPAT.extract_tool_call(reply["text"])
    raw_tool = parsed["tool"] if parsed else None
    raw_args = parsed["arguments"] if parsed else {}
    norm = COMPAT.normalize_tool_call(raw_tool, raw_args, TOOLS)
    sem = semantic_check(task["id"], norm["tool"], norm["arguments"])
    strict = bool(norm["strict_ok"]) and not sem and not ext_notes
    compat = bool(norm["compat_ok"]) and not sem
    return {"strict": strict, "compat": compat, "norm": norm, "semantic_errors": sem,
            "ext_notes": ext_notes, "parsed": parsed is not None}


def evaluate_task(entry: dict, task: dict, timeout: int) -> dict:
    channel, model_id = entry["channel"], entry["model_id"]
    runner = RUNNERS[channel]
    prompt = build_prompt(task["prompt"])
    reply = runner(model_id, prompt, timeout)
    record = {"task": task["id"], "elapsed_s": reply["elapsed_s"],
              "actual_model": reply["actual_model"], "cmd_display": reply["cmd_display"],
              "error": reply["error"], "error_kind": reply["error_kind"],
              "strict": False, "compat": False, "passed": False, "repaired": False,
              "passed_at": None, "notes": []}
    if not reply["ok"]:
        record["notes"].append(reply["error"] or "调用失败")
        return record

    scored = score_reply(task, reply)
    record["strict"] = scored["strict"]
    record["compat"] = scored["compat"]
    record["notes"].extend(scored["ext_notes"][:3])
    record["notes"].extend(scored["semantic_errors"][:3])
    if scored["compat"]:
        record["passed"] = True
        record["passed_at"] = 1
        record["notes"] = [n for n in scored["norm"]["normalizations"][:4] if n]
        return record
    if reply["error_kind"] in FATAL_KINDS:
        record["notes"].append("认证/额度/超时熔断，未纠偏")
        return record

    # 单轮自动纠偏 (pass@2)
    repair = runner(model_id, build_repair_prompt(task["prompt"], scored["norm"]["repair_hint"],
                                                  scored["semantic_errors"]), timeout)
    record["elapsed_s"] = round(record["elapsed_s"] + repair["elapsed_s"], 1)
    if repair["ok"]:
        again = score_reply(task, repair)
        if again["compat"]:
            record["compat"] = True
            record["passed"] = True
            record["repaired"] = True
            record["passed_at"] = 2
            record["notes"] = ["纠偏后通过"] + [n for n in again["norm"]["normalizations"][:3] if n]
            return record
        record["notes"].append("纠偏后仍不符合业务预期")
    else:
        record["notes"].append(f"纠偏调用失败: {repair['error']}")
    return record


# --------------------------------------------------------------------------- #
# 6. 单模型跑批
# --------------------------------------------------------------------------- #

def safe_id(model_id: str) -> str:
    return re.sub(r"[^0-9A-Za-z._-]+", "_", model_id.replace("/", "_")).strip("_")


def run_model(entry: dict, timeout: int) -> dict:
    results = []
    status = "ok"
    print(f"[start] {entry['channel']} | {entry['model_id']}", flush=True)
    for index, task in enumerate(TASKS):
        if index > 0 and results and results[0].get("error_kind") in FATAL_KINDS:
            results.append({"task": task["id"], "strict": False, "compat": False,
                            "passed": False, "repaired": False, "passed_at": None,
                            "elapsed_s": 0.0, "actual_model": None, "cmd_display": "",
                            "error": "T1 通道错误后熔断跳过", "error_kind": "skipped",
                            "notes": ["skipped_after_channel_error"]})
            status = "skipped_after_channel_error"
            continue
        record = evaluate_task(entry, task, timeout)
        results.append(record)
        mark = "PASS" if record["passed"] else ("REPR" if record["repaired"] else "FAIL")
        print(f"  [task] {entry['model_id']} {task['id']} -> {mark}"
              f" ({record['elapsed_s']}s)", flush=True)
    actual = next((r["actual_model"] for r in results if r.get("actual_model")), None)
    payload = {"channel": entry["channel"], "vendor": entry["vendor"],
               "model_id": entry["model_id"], "safe_id": safe_id(entry["model_id"]),
               "actual_model": actual, "status": status, "tasks": results,
               "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / f"{payload['safe_id']}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_existing() -> dict:
    merged = {}
    if not LOG_DIR.exists():
        return merged
    for path in sorted(LOG_DIR.glob("*.json")):
        if path.name == SUMMARY_PATH.name:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if isinstance(data, dict) and data.get("model_id") and data.get("tasks"):
            merged[data.get("safe_id") or safe_id(data["model_id"])] = data
    return merged


# --------------------------------------------------------------------------- #
# 7. 汇总产物
# --------------------------------------------------------------------------- #

def _cell(record: dict | None) -> str:
    if not record:
        return "—"
    if record.get("passed_at") == 1:
        return "✅"
    if record.get("passed_at") == 2:
        return "🛠"
    if record.get("error_kind") == "skipped":
        return "⏭"
    return "❌"


def _avg_elapsed(payload: dict) -> float:
    values = [r.get("elapsed_s", 0.0) for r in payload.get("tasks", []) if r.get("elapsed_s")]
    return round(sum(values) / len(values), 1) if values else 0.0


def write_summary(payloads: dict) -> None:
    ordered = []
    for entry in MODEL_CATALOG:
        key = safe_id(entry[2])
        if key in payloads:
            ordered.append(payloads[key])
    for key, payload in payloads.items():
        if key not in {p["safe_id"] for p in ordered}:
            ordered.append(payload)

    rows, clean, repaired_cases, failed = [], [], [], []
    for payload in ordered:
        tasks = {r["task"]: r for r in payload.get("tasks", [])}
        t1, t2, t3 = (_cell(tasks.get(tid)) for tid in ("T1", "T2", "T3"))
        strict_n = sum(1 for r in payload.get("tasks", []) if r.get("strict"))
        compat_n = sum(1 for r in payload.get("tasks", []) if r.get("compat"))
        actual = payload.get("actual_model")
        model_label = payload["model_id"] + (f" → {actual}" if actual else "")
        note_parts = []
        if payload.get("status") == "skipped_after_channel_error":
            note_parts.append("认证/额度/超时熔断")
        for record in payload.get("tasks", []):
            if record.get("repaired"):
                note_parts.append(f"{record['task']} 靠护栏纠偏拉通")
            if record.get("error"):
                note_parts.append(f"{record['task']}: {record['error'][:60]}")
        note = "；".join(dict.fromkeys(note_parts)) or "正常"
        rows.append(f"| {payload['channel']} | {payload['vendor']} | `{model_label}` | "
                    f"{t1} | {t2} | {t3} | {strict_n}/3 | {compat_n}/3 | "
                    f"{_avg_elapsed(payload)} | {note} | `{payload['safe_id']}.json` |")
        if compat_n == 3 and strict_n == 3:
            clean.append(f"- `{model_label}`")
        elif compat_n == 3:
            clean.append(f"- `{model_label}`（其中 {3 - strict_n} 题依赖护栏修复）")
        else:
            failed.append(f"- `{model_label}` — 兼容通过 {compat_n}/3；{note}")
        for record in payload.get("tasks", []):
            if record.get("repaired"):
                repaired_cases.append(
                    f"| {payload['vendor']} | `{model_label}` | {record['task']} | "
                    f"{'；'.join(record.get('notes', [])[:2])} |")

    summary = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"),
               "models": ordered, "clean_3_of_3": len([1 for p in ordered
                                                       if all(r.get("compat") for r in p.get("tasks", []))]),
               "total_models": len(ordered)}
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = [
        "# shell2eprj 多模型工具调用兼容性报告",
        "",
        f"生成时间：{summary['generated']}　模型数：{summary['total_models']}　"
        f"3/3 全通：{summary['clean_3_of_3']}",
        "",
        "判定：**原生严格通过** = 原始输出即完全符合 Schema 且无多余格式；"
        "**护栏兼容通过** = 经 `shell2eprj.model_compat` 归一化后可用且业务预期全中（含单轮 pass@2 纠偏）。",
        "",
        "| 通道 | 厂商 | 精确模型 ID（含实测响应模型）| T1 | T2 | T3 | 原生严格通过 | 护栏兼容通过 | 平均耗时(s) | 状态与备注 | 日志 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## 可 100% 跑通的模型清单（3/3）",
        "",
        *(clean or ["- 暂无"]),
        "",
        "## 靠跨模型容错护栏修复拉通的案例统计",
        "",
        "| 厂商 | 模型 | 题目 | 修复要点 |",
        "| --- | --- | --- | --- |",
        *(repaired_cases or ["| — | — | — | 无 |"]),
        "",
        f"合计拉通：**{len(repaired_cases)}** 例。",
        "",
        "## 未通过/受限模型如实明细",
        "",
        *(failed or ["- 无"]),
        "",
    ]
    DOC_PATH.write_text("\n".join(doc), encoding="utf-8")
    print(f"[done] {len(ordered)} models -> {DOC_PATH}", flush=True)


# --------------------------------------------------------------------------- #
# 8. CLI
# --------------------------------------------------------------------------- #

def main() -> int:
    parser = argparse.ArgumentParser(description="shell2eprj 多通道模型兼容性基准")
    parser.add_argument("--filter", default="", help="只跑 model_id/vendor 含该子串的模型")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=75)
    parser.add_argument("--merge", action="store_true", help="合并已有日志重出总表")
    args = parser.parse_args()

    payloads = load_existing()
    if args.merge:
        write_summary(payloads)
        return 0

    needle = args.filter.strip().lower()
    selected = [{"channel": e[0], "vendor": e[1], "model_id": e[2]} for e in MODEL_CATALOG
                if not needle or needle in e[2].lower() or needle in e[1].lower()]
    if not selected:
        print(f"[warn] --filter {args.filter!r} 未匹配任何模型", flush=True)
        write_summary(payloads)
        return 1

    print(f"[plan] {len(selected)} model(s), workers={args.workers}, timeout={args.timeout}s",
          flush=True)
    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(run_model, entry, args.timeout): entry for entry in selected}
        for future in cf.as_completed(futures):
            entry = futures[future]
            try:
                payload = future.result()
            except Exception as exc:  # noqa: BLE001 - 单模型失败不拖垮整批
                print(f"[error] {entry['model_id']}: {exc}", flush=True)
                continue
            payloads[payload["safe_id"]] = payload
            write_summary(payloads)
    write_summary(payloads)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
