"""Bridge to the JLCEDA (lceda-pro) CLI.

All work happens through the local ``lceda-pro.exe`` command line: sessions are
opened headless, JS is executed inside them, and results come back as JSON.
"""

from __future__ import annotations

import base64
import gzip
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path

JS_HEADER = """const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const blobToB64 = (blob) => new Promise((resolve, reject) => {
  const fr = new FileReader();
  fr.onload = () => resolve(String(fr.result || '').split(',')[1] || '');
  fr.onerror = () => reject(fr.error);
  fr.readAsDataURL(blob);
});
const blobToCompactB64 = async (blob) => {
  if (!blob) return '';
  if (typeof CompressionStream === 'function') {
    try {
      const ab = typeof blob.arrayBuffer === 'function' ? await blob.arrayBuffer() : null;
      if (ab) {
        const cs = new CompressionStream('gzip');
        const writer = cs.writable.getWriter();
        writer.write(new Uint8Array(ab));
        writer.close();
        const reader = cs.readable.getReader();
        const parts = [];
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          if (value) parts.push(value);
        }
        const gzBlob = new Blob(parts);
        return await blobToB64(gzBlob);
      }
    } catch (e) {}
  }
  return await blobToB64(blob);
};
let pcbs = [];
for (let i = 0; i < 30; i++) {
  pcbs = (await eda.dmt_Pcb.getAllPcbsInfo()) || [];
  if (pcbs.length) break;
  await sleep(500);
}
if (!pcbs.length) throw new Error('No PCB found in project');
const pcbInfo = pcbs.find((p) => p && p.name === 'PCB1') || pcbs[0];
const tabId = await eda.dmt_EditorControl.openDocument(pcbInfo.uuid);
try { await eda.dmt_EditorControl.waitForDocumentReady(tabId || pcbInfo.uuid, 15000); } catch (e) {}
await sleep(2000);
"""


class JlcedaCliBridge:
    """Thin wrapper around the lceda-pro CLI."""

    def __init__(self, exe_path: Path = Path("D:/lceda-pro/lceda-pro.exe")) -> None:
        self.exe_path = Path(exe_path)

    # ------------------------------------------------------------------ core
    def _run_cli(self, args: list[str], timeout: int = 120) -> dict:
        p = subprocess.run(
            [str(self.exe_path), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        try:
            return json.loads(p.stdout)
        except json.JSONDecodeError:
            return {
                "ok": False,
                "error": "invalid JSON from CLI",
                "stdout": p.stdout,
                "stderr": p.stderr,
                "returncode": p.returncode,
            }

    def list_sessions(self) -> list[dict]:
        res = self._run_cli(["session", "list", "--json"])
        return res.get("value", []) or []

    # -------------------------------------------------------------- validate
    def validate_epcb2(self, epcb_path: Path) -> dict:
        raw = self._run_cli(["format", "validate", "--file", Path(epcb_path).as_posix()])
        if not raw.get("ok", False):
            return {
                "ok_authored": False,
                "summary": None,
                "authored_errors": [{"severity": "error", "code": "CLI_FAILED", "message": str(raw)}],
                "builtin_baseline_count": 0,
                "all_problems": [],
                "raw": raw,
            }
        val = raw.get("value") or {}
        problems = val.get("problems", []) or []
        builtin = [
            p
            for p in problems
            if p.get("code") == "SCHEMA_REQUIRED"
            and p.get("type") in ("PREFERENCE", "PRIMITIVE")
        ]
        legacy_warnings = [
            p
            for p in problems
            if p.get("severity") == "warning"
            and p.get("code") == "REF_DANGLING"
            and p.get("type") == "POURED"
        ]
        authored_errors = [
            p
            for p in problems
            if p not in builtin
            and p not in legacy_warnings
            and p.get("severity") in ("error", "warning")
        ]
        return {
            "ok_authored": len(authored_errors) == 0,
            "summary": val.get("summary"),
            "authored_errors": authored_errors,
            "builtin_baseline_count": len(builtin),
            "legacy_warning_count": len(legacy_warnings),
            "all_problems": problems,
        }

    # -------------------------------------------------------- epro2 -> eprj3
    def convert_epro2_to_eprj3(
        self,
        epro2_path: Path,
        out_dir: Path,
        target_pcb_name: str | None = None,
        timeout_sec: int = 180,
    ) -> dict:
        """Convert a JLCEDA Pro .epro2 archive into an editable local .eprj3 folder."""
        epro2_path = Path(epro2_path)
        if not epro2_path.exists():
            raise FileNotFoundError(f"找不到 .epro2 文件：{epro2_path}")
        out_dir = Path(out_dir)
        raw_dir = out_dir / "_raw_imported"
        if raw_dir.exists():
            shutil.rmtree(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)

        data_bytes = epro2_path.read_bytes()

        class _OneShotHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(data_bytes)))
                self.end_headers()
                self.wfile.write(data_bytes)

            def log_message(self, *args):
                return

        srv = http.server.HTTPServer(("127.0.0.1", 0), _OneShotHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()

        user_sids = {
            s.get("sessionId")
            for s in self.list_sessions()
            if s.get("origin") == "user"
        }
        opened = self._run_cli(["open", "--headless", "true"])
        if not opened.get("ok") or not (opened.get("value") or {}).get("sessionId"):
            srv.shutdown()
            raise RuntimeError(f"Failed to open bare headless JLCEDA session: {opened}")
        sid = opened["value"]["sessionId"]
        assert sid not in user_sids, f"refusing to touch user session {sid}"

        try:
            folder_js = raw_dir.as_posix()
            fname = epro2_path.name.replace("'", "_")
            code = (
                f"const resp = await eda.sys_ClientUrl.request('http://127.0.0.1:{port}/{fname}', 'GET');\n"
                f"const blob = await resp.blob();\n"
                f"const file = new File([blob], '{fname}', {{type: 'application/octet-stream'}});\n"
                f"const res = await eda.sys_FileManager.importProjectByProjectFile(\n"
                f"  file, 'JLCEDA Pro', undefined,\n"
                f"  {{ operation: 'Offline Client Local Path', folderPath: '{folder_js}', fileFormat: 'eprj3' }}\n"
                f");\n"
                f"return {{ blobSize: blob.size, res }};\n"
            )
            inv = self._run_cli(
                ["invoke", "--session", sid, "--timeout", str(timeout_sec * 1000), "--code", code],
                timeout=timeout_sec + 30,
            )
        finally:
            srv.shutdown()
            try:
                self._run_cli(["session", "close", "--session", sid, "--destroy"], timeout=60)
            except Exception:
                pass

        eprj3_hits = sorted(raw_dir.rglob("*.eprj3"))
        if not inv.get("ok") or not eprj3_hits:
            return {"ok": False, "invoke": inv, "eprj3_path": None}

        src_eprj3 = eprj3_hits[0]
        src_root = src_eprj3.parent
        meta = json.loads(src_eprj3.read_text(encoding="utf-8-sig"))
        prof = meta.get("profile") or {}
        pcbs = prof.get("pcbs") or {}
        if len(pcbs) <= 1:
            return {"ok": True, "eprj3_path": str(src_eprj3), "pcb_count": len(pcbs)}

        # Isolate target (or latest) board into a clean single-board .eprj3 for fast deterministic workflows
        chosen_pcb_uuid, chosen_pcb_meta = None, None
        for uid, info in pcbs.items():
            title = str(info.get("title") or info.get("name") or "")
            if target_pcb_name and title == target_pcb_name:
                chosen_pcb_uuid, chosen_pcb_meta = uid, info
                break
        if chosen_pcb_uuid is None:
            chosen_pcb_uuid, chosen_pcb_meta = next(iter(pcbs.items()))

        board_uuid = chosen_pcb_meta.get("board")
        pcb_title = chosen_pcb_meta.get("title") or chosen_pcb_meta.get("name") or "PCB1"
        clean_dir = out_dir / f"{epro2_path.stem}_eprj3"
        if clean_dir.exists():
            shutil.rmtree(clean_dir)
        (clean_dir / "pcb").mkdir(parents=True)
        (clean_dir / "sch").mkdir(parents=True)

        pcb_file = src_root / "pcb" / f"{pcb_title}.epcb2"
        if not pcb_file.exists():
            pcb_file = max((src_root / "pcb").glob("*.epcb2"), key=lambda p: p.stat().st_size)
        shutil.copy2(pcb_file, clean_dir / "pcb" / pcb_file.name)

        sch_match = {
            k: v for k, v in (prof.get("schematics") or {}).items()
            if (not board_uuid) or v.get("board") == board_uuid
        }
        if not sch_match and (prof.get("schematics") or {}):
            first_k, first_v = next(iter(prof["schematics"].items()))
            sch_match = {first_k: first_v}
        kept_sheets = {}
        for suid, sinfo in sch_match.items():
            sname = sinfo.get("name") or sinfo.get("title")
            if sname and (src_root / "sch" / sname).exists():
                shutil.copytree(src_root / "sch" / sname, clean_dir / "sch" / sname)
            for sh_u, sh_i in (prof.get("sheets") or {}).items():
                if sh_i.get("schematic_uuid") == suid:
                    kept_sheets[sh_u] = sh_i

        if (src_root / "eprj3-intro.md").exists():
            shutil.copy2(src_root / "eprj3-intro.md", clean_dir / "eprj3-intro.md")

        if board_uuid and board_uuid in (prof.get("boards") or {}):
            prof["boards"] = {board_uuid: prof["boards"][board_uuid]}
        prof["schematics"] = sch_match
        prof["pcbs"] = {chosen_pcb_uuid: chosen_pcb_meta}
        prof["sheets"] = kept_sheets

        if isinstance(meta.get("config"), str) and board_uuid:
            kept_cfg, in_target = [], False
            for line in meta["config"].splitlines():
                if '"docType":"BOARD"' in line:
                    in_target = f'"uuid":"{board_uuid}"' in line
                if in_target:
                    kept_cfg.append(line)
            if kept_cfg:
                meta["config"] = "\n".join(kept_cfg)
        meta["name"] = clean_dir.name
        clean_eprj3 = clean_dir / f"{clean_dir.name}.eprj3"
        clean_eprj3.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        return {
            "ok": True,
            "eprj3_path": str(clean_eprj3),
            "epcb2_path": str(clean_dir / "pcb" / pcb_file.name),
            "chosen_pcb": pcb_title,
            "original_pcb_count": len(pcbs),
        }

    # ------------------------------------------------------------ headless
    def run_headless_pcb_job(
        self, eprj3_path: Path, js_body: str, timeout_sec: int = 120
    ) -> dict:
        user_sids = {
            s.get("sessionId")
            for s in self.list_sessions()
            if s.get("origin") == "user"
        }
        opened = self._run_cli(
            ["open", "--headless", "true", "--path", Path(eprj3_path).as_posix()]
        )
        if not opened.get("ok") or not (opened.get("value") or {}).get("sessionId"):
            raise RuntimeError(f"Failed to open headless JLCEDA session: {opened}")
        sid = opened["value"]["sessionId"]
        assert sid not in user_sids, f"refusing to touch user session {sid}"

        fd, tmp_path = tempfile.mkstemp(prefix="lceda_job_", suffix=".js")
        os.close(fd)
        tmp_js = Path(tmp_path)
        try:
            tmp_js.write_text(JS_HEADER + "\n" + js_body, encoding="utf-8")
            return self._run_cli(
                [
                    "invoke",
                    "--session",
                    sid,
                    "--timeout",
                    str(timeout_sec * 1000),
                    "--code-file",
                    tmp_js.as_posix(),
                ],
                timeout=timeout_sec + 60,
            )
        finally:
            try:
                self._run_cli(
                    ["session", "close", "--session", sid, "--destroy"], timeout=60
                )
            except Exception:
                pass
            try:
                tmp_js.unlink()
            except OSError:
                pass

    # ---------------------------------------------------------- drc + export
    @staticmethod
    def _decode_b64_bytes(b64: str) -> bytes:
        raw = base64.b64decode(b64 or "")
        if raw[:2] == b"\x1f\x8b":
            return gzip.decompress(raw)
        return raw

    @staticmethod
    def _decode_and_maybe_unzip(
        b64: str, target_dir: Path, suffixes: tuple[str, ...], prefix: str
    ) -> list[str]:
        """Decode base64 payload (auto-gunzip if gzipped); if zip, unpack matching members."""
        target_dir.mkdir(parents=True, exist_ok=True)
        raw = JlcedaCliBridge._decode_b64_bytes(b64)
        if not raw:
            return []
        if raw[:2] == b"PK":
            zip_path = target_dir / f"{prefix}.zip"
            zip_path.write_bytes(raw)
            written: list[str] = []
            with zipfile.ZipFile(zip_path) as zf:
                for name in zf.namelist():
                    if name.lower().endswith(suffixes):
                        out = target_dir / Path(name).name
                        out.write_bytes(zf.read(name))
                        written.append(str(out))
            return written
        # not a zip: single file
        ext = suffixes[0]
        out = target_dir / f"{prefix}{ext}"
        out.write_bytes(raw)
        return [str(out)]

    def check_drc_and_export_3d(
        self,
        eprj3_path: Path,
        out_step_path: Path | None = None,
        out_shell_step_dir: Path | None = None,
        out_shell_stl_dir: Path | None = None,
        timeout_sec: int = 90,
        max_attempts: int = 2,
    ) -> dict:
        last_result: dict = {}
        for attempt in range(max(1, int(max_attempts))):
            last_result = self._check_drc_and_export_3d_once(
                eprj3_path=eprj3_path,
                out_step_path=out_step_path,
                out_shell_step_dir=out_shell_step_dir,
                out_shell_stl_dir=out_shell_stl_dir,
                timeout_sec=timeout_sec,
            )
            if last_result.get("ok"):
                return last_result
            err = last_result.get("invoke_error")
            code = err.get("code") if isinstance(err, dict) else ""
            if code != "REQUEST_TIMEOUT" or attempt + 1 >= max_attempts:
                return last_result
        return last_result

    def _check_drc_and_export_3d_once(
        self,
        eprj3_path: Path,
        out_step_path: Path | None = None,
        out_shell_step_dir: Path | None = None,
        out_shell_stl_dir: Path | None = None,
        timeout_sec: int = 90,
    ) -> dict:
        want_step = out_step_path is not None
        want_sh_step = out_shell_step_dir is not None
        want_sh_stl = out_shell_stl_dir is not None

        js: list[str] = [
            "const out = { drcPassed: false, drcDetails: [], exportErrors: [] };",
            "try { out.drcPassed = !!(await eda.pcb_Drc.check(true, false, false)); } catch (e) { out.exportErrors.push('drc_bool:' + String(e)); }",
            "try { out.drcDetails = (await eda.pcb_Drc.check(true, false, true)) || []; } catch (e) { out.exportErrors.push('drc_detail:' + String(e)); }",
        ]
        if want_step:
            js.append(
                "try { const fStep = await eda.pcb_ManufactureData.get3DFile('board_3d', 'step', ['Component Model'], 'Outfit', true); if (fStep) { const b64 = await blobToCompactB64(fStep); if (b64.length > 5000000) { globalThis.__s2e_step_b64 = b64; out.stepChunked = { total: b64.length, chunkSize: 4000000 }; } else { out.stepB64 = b64; } } } catch (e) { out.exportErrors.push('step:' + String(e)); }"
            )
        if want_sh_step:
            js.append(
                "try { const fShStep = await eda.pcb_ManufactureData.get3DShellFile('shell_step', 'step'); if (fShStep) out.shStepB64 = await blobToCompactB64(fShStep); } catch (e) { out.exportErrors.push('shell_step:' + String(e)); }"
            )
        if want_sh_stl:
            js.append(
                "try { const fShStl = await eda.pcb_ManufactureData.get3DShellFile('shell_stl', 'stl'); if (fShStl) out.shStlB64 = await blobToCompactB64(fShStl); } catch (e) { out.exportErrors.push('shell_stl:' + String(e)); }"
            )
        js.append("return out;")

        # Use a managed headless session so chunked payloads > 8MB can be fetched before close
        user_sids = {
            s.get("sessionId")
            for s in self.list_sessions()
            if s.get("origin") == "user"
        }
        opened = self._run_cli(
            ["open", "--headless", "true", "--path", Path(eprj3_path).as_posix()]
        )
        if not opened.get("ok") or not (opened.get("value") or {}).get("sessionId"):
            raise RuntimeError(f"Failed to open headless JLCEDA session: {opened}")
        sid = opened["value"]["sessionId"]
        assert sid not in user_sids, f"refusing to touch user session {sid}"

        fd, tmp_path = tempfile.mkstemp(prefix="lceda_job_", suffix=".js")
        os.close(fd)
        tmp_js = Path(tmp_path)
        try:
            tmp_js.write_text(JS_HEADER + "\n" + "\n".join(js), encoding="utf-8")
            res = self._run_cli(
                [
                    "invoke",
                    "--session",
                    sid,
                    "--timeout",
                    str(timeout_sec * 1000),
                    "--code-file",
                    tmp_js.as_posix(),
                ],
                timeout=timeout_sec + 60,
            )
            invoke_ok = bool(res.get("ok")) if isinstance(res, dict) else False
            invoke_error = res.get("error") if isinstance(res, dict) and not invoke_ok else None
            value = (res.get("value") or {}) if isinstance(res, dict) and invoke_ok else {}

            if invoke_ok and value.get("stepChunked"):
                total_len = int(value["stepChunked"]["total"])
                csize = int(value["stepChunked"]["chunkSize"])
                chunks: list[str] = []
                for off in range(0, total_len, csize):
                    c_res = self._run_cli(
                        [
                            "invoke",
                            "--session",
                            sid,
                            "--timeout",
                            "30000",
                            "--code",
                            f"return (globalThis.__s2e_step_b64 || '').slice({off}, {off + csize});",
                        ],
                        timeout=60,
                    )
                    if not c_res.get("ok"):
                        invoke_ok = False
                        invoke_error = c_res.get("error")
                        break
                    chunks.append(c_res.get("value") or "")
                value["stepB64"] = "".join(chunks)
                self._run_cli(
                    ["invoke", "--session", sid, "--timeout", "10000", "--code", "delete globalThis.__s2e_step_b64; return true;"],
                    timeout=30,
                )
        finally:
            try:
                self._run_cli(["session", "close", "--session", sid, "--destroy"], timeout=60)
            except Exception:
                pass
            try:
                tmp_js.unlink()
            except OSError:
                pass
        details = value.get("drcDetails") or []
        drc_passed = bool(value.get("drcPassed"))

        board_step_path = None
        board_step_bytes = None
        if want_step and value.get("stepB64"):
            out_step_path = Path(out_step_path)
            out_step_path.parent.mkdir(parents=True, exist_ok=True)
            raw = self._decode_b64_bytes(value["stepB64"])
            out_step_path.write_bytes(raw)
            board_step_path = str(out_step_path)
            board_step_bytes = len(raw)

        native_sh_step: list[str] = []
        if want_sh_step and value.get("shStepB64"):
            native_sh_step = self._decode_and_maybe_unzip(
                value["shStepB64"], Path(out_shell_step_dir), (".step",), "shell_step"
            )

        native_sh_stl: list[str] = []
        if want_sh_stl and value.get("shStlB64"):
            native_sh_stl = self._decode_and_maybe_unzip(
                value["shStlB64"], Path(out_shell_stl_dir), (".stl",), "shell_stl"
            )

        return {
            "ok": invoke_ok,
            "invoke_error": invoke_error,
            "drc_passed": drc_passed,
            "drc_error_count": len(details),
            "drc_details": details,
            "export_errors": value.get("exportErrors", []),
            "board_step_path": board_step_path,
            "board_step_bytes": board_step_bytes,
            "native_shell_step_files": native_sh_step,
            "native_shell_stl_files": native_sh_stl,
        }

    # --------------------------------------------------------------- placing
    def place_lcsc_components_and_save(
        self, eprj3_path: Path, placements: list[dict]
    ) -> dict:
        items = []
        for p in placements:
            items.append(
                {
                    "lcsc": p["lcsc"],
                    "xMil": p.get("x_mm", 0) / 0.0254,
                    "yMil": p.get("y_mm", 0) / 0.0254,
                    "layer": p.get("layer", 1),
                    "angle": p.get("angle", 0),
                }
            )
        js = f"""const items = {json.dumps(items)};
const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
const placed = [];
for (const item of items) {{
  const hit = (await eda.lib_Device.getByLcscIds([item.lcsc], sysLib))[0];
  if (!hit) {{ placed.push({{ lcsc: item.lcsc, ok: false }}); continue; }}
  await eda.pcb_PrimitiveComponent.create(
    {{ libraryUuid: hit.libraryUuid || sysLib, uuid: hit.uuid || hit.deviceUuid }},
    item.layer || 1,
    item.xMil,
    item.yMil,
    item.angle || 0,
    false
  );
  await eda.pcb_Document.save();
  await sleep(1500);
  placed.push({{ lcsc: item.lcsc, ok: true }});
}}
return {{ placed }};"""
        res = self.run_headless_pcb_job(eprj3_path, js)
        value = res.get("value", res) if isinstance(res, dict) else {}
        return {"placed": value.get("placed", []), "raw": res}
