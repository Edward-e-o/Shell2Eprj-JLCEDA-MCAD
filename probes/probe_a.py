# -*- coding: utf-8 -*-
"""Probe A: headless copy-project -> create outline + 3 real devices -> save -> readback -> export OBJ/STEP -> disk/validate checks."""
import base64
import binascii
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

EDA = "D:/lceda-pro/lceda-pro.exe"
PROJECTS = Path(r"<USER_HOME>\OneDrive\Documents\LCEDA-Pro\projects")
SRC_HINT = "热身赛"
DST = PROJECTS / "shell2eprj_probe_test"
DST_PROJ = DST / "shell2eprj_probe_test.eprj3"
OUT = Path(r"<REPO_ROOT>\probes\out_a")
USER_SID = "<JLCEDA_USER_SID>"
JS_PATH = OUT / "probe_a_code.js"
RAW_PATH = OUT / "invoke_raw.json"
REPORT = OUT / "probe_a_report.json"

report = {
    "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "script": str(Path(__file__).resolve()),
    "errors": [],
    "success": False,
}


def log(msg):
    print(msg, flush=True)


def run(cmd, timeout=180):
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    return {
        "cmd": cmd,
        "exitCode": p.returncode,
        "stdout": p.stdout,
        "stderr": p.stderr,
        "seconds": round(time.time() - t0, 2),
    }


def file_stats(path):
    b = Path(path).read_bytes()
    return {"path": str(path), "bytes": len(b), "lines": len(b.splitlines())}


def find_src():
    cands = [d for d in PROJECTS.iterdir() if d.is_dir() and d.name != DST.name]
    for d in cands:
        if SRC_HINT in d.name:
            return d
    raise RuntimeError("template project dir not found among: %s" % [c.name for c in cands])


def make_copy():
    src = find_src()
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(src, DST)
    eprj = sorted(DST.glob("*.eprj3"))
    if not eprj:
        raise RuntimeError("no .eprj3 in copy")
    main = eprj[0]
    if main.name != DST_PROJ.name:
        main.rename(DST_PROJ)
    doc = json.loads(DST_PROJ.read_text(encoding="utf-8-sig"))
    doc["name"] = DST.name
    DST_PROJ.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    pcbs = sorted(DST.glob("**/PCB1.epcb2"))
    return {
        "src": str(src),
        "dst": str(DST),
        "eprj3": str(DST_PROJ),
        "nameAfter": doc.get("name"),
        "epcb2": str(pcbs[0]) if pcbs else None,
        "topLevel": sorted(p.name for p in DST.iterdir()),
    }


JS = r"""
const out = { errs: [], steps: [] };
const t0 = Date.now();
const msg = (e) => (e && (e.message || e.msg)) ? String(e.message || e.msg) : String(e);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const step = (n, ok, extra) => out.steps.push({ name: n, ok: !!ok, extra: extra === undefined ? null : extra, ms: Date.now() - t0 });

function abToB64(ab) {
  const bytes = new Uint8Array(ab);
  let s = '';
  const CH = 0x8000;
  for (let i = 0; i < bytes.length; i += CH) {
    s += String.fromCharCode.apply(null, bytes.subarray(i, i + CH));
  }
  return btoa(s);
}
async function readViaFileReader(blob) {
  return await new Promise((resolve, reject) => {
    const fr = new FileReader();
    fr.onload = () => resolve(String(fr.result || ''));
    fr.onerror = () => reject(fr.error);
    fr.readAsDataURL(blob);
  });
}
async function toB64(v) {
  if (v === null || v === undefined) return { kind: 'null' };
  const tn = typeof v;
  let ctor = null;
  try { ctor = v && v.constructor ? v.constructor.name : null; } catch (e) { ctor = null; }
  if (tn === 'string') {
    if (v.slice(0, 5) === 'data:') return { kind: 'dataurl', b64: v.slice(v.indexOf(',') + 1) };
    if (v.length > 200 && /^[A-Za-z0-9+/=\r\n]+$/.test(v)) return { kind: 'base64-string', b64: v.replace(/\s+/g, '') };
    try {
      const r = await fetch(v);
      if (r && r.ok) {
        const b = await r.blob();
        const du = await readViaFileReader(b);
        return { kind: 'fetched', src: String(v).slice(0, 300), bytes: b.size, b64: du.slice(du.indexOf(',') + 1) };
      }
    } catch (e) {
      out.errs.push('fetch3D ' + msg(e));
    }
    return { kind: 'text', text: v.slice(0, 4000) };
  }
  if (tn === 'object') {
    if (typeof v.arrayBuffer === 'function') {
      const ab = await v.arrayBuffer();
      return { kind: 'blob', ctor: ctor, bytes: ab.byteLength, b64: abToB64(ab) };
    }
    if (typeof v.byteLength === 'number' && typeof v.slice === 'function') {
      return { kind: 'arraybuffer', ctor: ctor, bytes: v.byteLength, b64: abToB64(v) };
    }
    if (v && typeof v.size === 'number' && typeof v.slice === 'function') {
      try {
        const du = await readViaFileReader(v);
        return { kind: 'filereader', ctor: ctor, bytes: v.size, b64: du.slice(du.indexOf(',') + 1) };
      } catch (e) { out.errs.push('fileReader ' + msg(e)); }
    }
    if (v.data || v.result || v.content || v.file || v.url || v.path) {
      const inner = v.data || v.result || v.content || v.file || v.url || v.path;
      const got = await toB64(inner);
      got.wrappedKeys = Object.keys(v).slice(0, 20);
      return got;
    }
    try { return { kind: 'object', ctor: ctor, keys: Object.keys(v).slice(0, 30) }; } catch (e) { return { kind: 'object', ctor: ctor }; }
  }
  return { kind: tn, text: String(v) };
}

// 1. project ready
let ready = null;
try { ready = await eda.dmt_Project.waitForReady(undefined, 30000); step('waitForReady', true, ready); }
catch (e) { out.errs.push('waitForReady: ' + msg(e)); step('waitForReady', false, msg(e)); }

// 2. pcb list + open doc
let pcbs = null, tab = null;
const POLL = 25000;
const tPoll = Date.now();
while (Date.now() - tPoll < POLL) {
  try { pcbs = await eda.dmt_Pcb.getAllPcbsInfo(); } catch (e) { out.errs.push('getAllPcbsInfo: ' + msg(e)); pcbs = null; }
  if (pcbs && pcbs.length) break;
  await sleep(1000);
}
step('getAllPcbsInfo', !!(pcbs && pcbs.length), pcbs);
const pcb = (pcbs && pcbs.length) ? (pcbs.find((p) => p && p.name === 'PCB1') || pcbs[0]) : { uuid: '6ce6060fddee8f57', fallback: true };
out.diag = {
  pcbsAfterPoll: pcbs,
  edaPcbNamespaces: (() => { try { return Object.keys(eda).filter((k) => /pcb|Pcb/.test(k)); } catch (e) { return []; } })(),
  polyFn: typeof eda.pcb_MathPolygon,
  compFn: typeof eda.pcb_PrimitiveComponent,
};
if (pcb) {
  try { tab = await eda.dmt_EditorControl.openDocument(pcb.uuid); step('openDocument', true, { tab, uuid: pcb.uuid, fallback: !!pcb.fallback }); }
  catch (e) { out.errs.push('openDocument: ' + msg(e)); step('openDocument', false, msg(e)); }
  try {
    await eda.dmt_EditorControl.waitForDocumentReady(tab || pcb.uuid, 30000);
    step('waitForDocumentReady', true, tab || pcb.uuid);
  } catch (e) {
    out.errs.push('waitForDocumentReady: ' + msg(e));
    step('waitForDocumentReady', false, msg(e));
  }
  await sleep(2000);
} else {
  out.errs.push('no pcb found');
}

// 3. outline + devices
let outline = null, creates = [];
try {
  const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
  out.sysLib = sysLib;
  const poly = eda.pcb_MathPolygon.createPolygon([0, 0, 'L', 2000, 0, 2000, 1500, 0, 1500, 0, 0]);
  if (!poly) { await sleep(1500); }
  const poly2 = poly || eda.pcb_MathPolygon.createPolygon([0, 0, 'L', 2000, 0, 2000, 1500, 0, 1500, 0, 0]);
  const pl = await eda.pcb_PrimitivePolyline.create('', 11, poly2, 10, true);
  outline = { polyCreated: !!poly2, primitive: pl === undefined ? 'undefined' : String(pl) };
  step('outline', true, outline);
  const devs = [
    { name: 'C2765186 TypeC', uuid: '45fb1c7fbc5b42ebbb9f47d092c4f3dc', x: 400, y: 750 },
    { name: 'C115367 SW', uuid: '41d9a7b48ea54cf09e3d30028f1d9308', x: 1000, y: 750 },
    { name: 'C1525 0402C', uuid: '87bb635d0b2f489a9f60e7cd225beb3c', x: 1500, y: 750 },
  ];
  for (const d of devs) {
    try {
      const r = await eda.pcb_PrimitiveComponent.create({ libraryUuid: sysLib, uuid: d.uuid }, 1, d.x, d.y);
      creates.push({ dev: d.name, ok: true, ret: r === undefined ? 'undefined' : String(r) });
      step('create:' + d.name, true, r === undefined ? null : String(r));
    } catch (e) {
      creates.push({ dev: d.name, ok: false, err: msg(e) });
      out.errs.push('create ' + d.name + ': ' + msg(e));
      step('create:' + d.name, false, msg(e));
    }
  }
} catch (e) {
  out.errs.push('outline/devices: ' + msg(e));
  step('outline/devices', false, msg(e));
}

// 4. save + settle
let saved = null;
try { saved = await eda.pcb_Document.save(); step('save', true, saved); }
catch (e) { out.errs.push('save: ' + msg(e)); step('save', false, msg(e)); }
await sleep(2000);

// 5. readback
let comps = null;
try { comps = await eda.pcb_PrimitiveComponent.getAll(); step('getAllComponents', true, comps && comps.length); }
catch (e) { out.errs.push('getAllComponents: ' + msg(e)); step('getAllComponents', false, msg(e)); }
const readback = [];
if (comps && comps.length) {
  for (const c of comps) {
    const rec = {};
    for (const k of ['designator', 'x', 'y', 'rotation', 'layer']) {
      try { rec[k] = c[k]; } catch (e) { rec[k] = 'ERR:' + msg(e); }
    }
    try { rec.model3d = typeof c.getState_Model3D === 'function' ? c.getState_Model3D() : 'NO_FN'; }
    catch (e) { rec.model3d = 'ERR:' + msg(e); out.errs.push('getState_Model3D ' + (rec.designator || '?') + ': ' + msg(e)); }
    try { rec.otherProperty = typeof c.getState_OtherProperty === 'function' ? c.getState_OtherProperty() : 'NO_FN'; }
    catch (e) { rec.otherProperty = 'ERR:' + msg(e); out.errs.push('getState_OtherProperty ' + (rec.designator || '?') + ': ' + msg(e)); }
    readback.push(rec);
  }
}

// 6. 3D exports
let obj = null, step3d = null;
function findGet3DFile() {
  try { if (eda.pcb_Document && typeof eda.pcb_Document.get3DFile === 'function') { out.found3D = 'pcb_Document'; return eda.pcb_Document.get3DFile.bind(eda.pcb_Document); } } catch (e) {}
  try {
    for (const k of Object.keys(eda)) {
      try {
        const ns = eda[k];
        if (ns && typeof ns.get3DFile === 'function') { out.found3D = k; return ns.get3DFile.bind(ns); }
      } catch (e) {}
    }
  } catch (e) {}
  return null;
}
const fn3d = findGet3DFile();
if (!fn3d) out.errs.push('get3DFile: no namespace found');
try {
  obj = await toB64(await fn3d('probe_obj', 'obj', ['Component Model'], 'Outfit', true));
  step('get3DFile:obj', true, { kind: obj.kind, bytes: obj.bytes, b64len: obj.b64 ? obj.b64.length : 0 });
} catch (e) { out.errs.push('get3DFile obj: ' + msg(e)); step('get3DFile:obj', false, msg(e)); }
try {
  step3d = await toB64(await fn3d('probe_step', 'step', ['Component Model'], 'Outfit', true));
  step('get3DFile:step', true, { kind: step3d.kind, bytes: step3d.bytes, b64len: step3d.b64 ? step3d.b64.length : 0 });
} catch (e) { out.errs.push('get3DFile step: ' + msg(e)); step('get3DFile:step', false, msg(e)); }

return {
  ok: !!(readback.length === 3 && obj && obj.b64 && step3d && step3d.b64 && out.errs.length === 0),
  elapsedMs: Date.now() - t0,
  sysLib: out.sysLib || null,
  pcbs: pcbs,
  pcbUuid: pcb ? pcb.uuid : null,
  tab: tab,
  outline: outline,
  creates: creates,
  saved: saved === undefined ? null : saved,
  readback: readback,
  obj: obj,
  step: step3d,
  steps: out.steps,
  diag: out.diag || null,
  found3D: out.found3D || null,
  errs: out.errs,
};
"""


def b64_decode(s):
    return base64.b64decode(s.replace("\n", "").replace("\r", ""), validate=False)


def obj_stats(b):
    txt = b.decode("utf-8", "replace")
    lines = txt.splitlines()
    v = sum(1 for l in lines if l.startswith("v "))
    f = sum(1 for l in lines if l.startswith("f "))
    o = [l[2:].strip() for l in lines if l.startswith("o ")]
    g = [l[2:].strip() for l in lines if l.startswith("g ")]
    return {
        "bytes": len(b),
        "lines": len(lines),
        "vertices": v,
        "faces": f,
        "objects": o[:50],
        "objectCount": len(o),
        "groups": g[:50],
        "groupCount": len(g),
        "head": txt[:200],
    }


def step_stats(b):
    txt = b.decode("utf-8", "replace")
    upper = txt.upper()
    return {
        "bytes": len(b),
        "lines": len(txt.splitlines()),
        "MANIFOLD_SOLID_BREP": upper.count("MANIFOLD_SOLID_BREP"),
        "PRODUCT(": upper.count("PRODUCT("),
        "closedShell": upper.count("CLOSED_SHELL"),
        "advancedFace": upper.count("ADVANCED_FACE"),
        "head": txt[:300],
    }


def save_export(name, info, ext):
    res = {"kind": info.get("kind"), "declaredBytes": info.get("bytes")}
    if not info.get("b64"):
        res["error"] = "no base64 payload"
        return res
    raw = b64_decode(info["b64"])
    binp = OUT / ("probe_%s.bin" % name)
    binp.write_bytes(raw)
    res.update({"file": str(binp), "bytes": len(raw)})
    if raw[:4] == b"PK\x03\x04":
        res["container"] = "zip"
        zdir = OUT / ("unzipped_%s" % name)
        if zdir.exists():
            shutil.rmtree(zdir)
        zdir.mkdir(parents=True)
        with zipfile.ZipFile(binp) as z:
            z.extractall(zdir)
            res["unzipped"] = str(zdir)
            res["zipEntries"] = [{"name": i.filename, "bytes": i.file_size} for i in z.infolist()]
        if name == "obj":
            res["stats"] = obj_stats(raw if False else next((zdir / e["name"]).read_bytes() for e in res["zipEntries"] if e["name"].lower().endswith(".obj")))
        else:
            res["stats"] = step_stats(next((zdir / e["name"]).read_bytes() for e in res["zipEntries"] if e["name"].lower().endswith((".step", ".stp"))))
    else:
        try:
            txt = raw.decode("utf-8")
            textlike = True
        except UnicodeDecodeError:
            textlike = False
        if textlike:
            res["container"] = "text"
            tp = OUT / ("probe_%s.%s" % (name, ext))
            tp.write_bytes(raw)
            res["textFile"] = str(tp)
            res["stats"] = obj_stats(raw) if name == "obj" else step_stats(raw)
        else:
            res["container"] = "binary"
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    copy = make_copy()
    report["copy"] = copy
    init = file_stats(copy["epcb2"])
    report["epcb2_initial"] = init
    log("[1] copy ok: %s -> %s" % (copy["src"], copy["dst"]))
    log("    initial PCB1.epcb2: %d bytes / %d lines" % (init["bytes"], init["lines"]))

    JS_PATH.write_text(JS, encoding="utf-8")

    opened = run([EDA, "open", "--headless", "true", "--path", DST_PROJ.as_posix()], timeout=180)
    report["open"] = {"exitCode": opened["exitCode"], "stdout": opened["stdout"][:4000], "stderr": opened["stderr"][:2000]}
    sid = None
    try:
        env = json.loads(opened["stdout"].strip().splitlines()[-1])
        v = env.get("value") or env
        sid = v.get("sessionId") or v.get("session") or v.get("id")
    except Exception as e:
        report["errors"].append("open parse: %s / %s" % (e, opened["stdout"][:500]))
    report["headlessSession"] = sid
    log("[2] headless session: %s" % sid)
    if not sid:
        raise RuntimeError("no sessionId from open")

    try:
        inv = run([EDA, "invoke", "--session", sid, "--code-file", JS_PATH.as_posix(), "--timeout", "120000"], timeout=200)
        RAW_PATH.write_text(inv["stdout"], encoding="utf-8")
        report["invoke"] = {"exitCode": inv["exitCode"], "seconds": inv["seconds"], "stderr": inv["stderr"][:3000], "rawFile": str(RAW_PATH)}
        try:
            env = json.loads(inv["stdout"].strip().splitlines()[-1])
        except Exception:
            env = json.loads(inv["stdout"])
        report["invokeEnvelope"] = {k: env.get(k) for k in ("ok", "error", "logs", "durationMs") if k in env}
        jsres = env.get("value") or env.get("result") or {}
        if not isinstance(jsres, dict):
            jsres = {"unexpected": jsres}
        report["js"] = {k: v for k, v in jsres.items() if k not in ("obj", "step")}
        if jsres.get("errs"):
            report["errors"].extend(jsres["errs"])
        log("[3] invoke done, js.ok=%s, errs=%s" % (jsres.get("ok"), jsres.get("errs")))
        report["exports"] = {
            "obj": save_export("obj", jsres.get("obj") or {}, "obj"),
            "step": save_export("step", jsres.get("step") or {}, "step"),
        }
        report["saved_js"] = jsres.get("saved")
    finally:
        closed = run([EDA, "session", "close", "--session", sid, "--destroy"], timeout=120)
        report["close"] = {"exitCode": closed["exitCode"], "stdout": closed["stdout"][:2000], "stderr": closed["stderr"][:1000]}
        log("[4] closed headless session %s" % sid)

    after = file_stats(copy["epcb2"])
    report["epcb2_after"] = after
    report["epcb2_delta"] = {"bytes": after["bytes"] - init["bytes"], "lines": after["lines"] - init["lines"]}
    val = run([EDA, "format", "validate", "--file", Path(copy["epcb2"]).as_posix()], timeout=120)
    report["formatValidate"] = {"exitCode": val["exitCode"], "stdout": val["stdout"][:8000], "stderr": val["stderr"][:2000]}
    sessions = run([EDA, "session", "list"], timeout=60)
    report["userSessionAlive"] = USER_SID in sessions["stdout"]
    report["sessions_tail"] = sessions["stdout"][:2000]

    js = report.get("js", {})
    ex = report.get("exports", {})
    report["success"] = bool(
        js.get("ok")
        and ex.get("obj", {}).get("bytes")
        and ex.get("step", {}).get("bytes")
        and report["userSessionAlive"]
        and after["lines"] != init["lines"]
    )
    report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    log("")
    log("===== SUMMARY =====")
    log("success: %s" % report["success"])
    for r in js.get("readback", []):
        log("  %s @(%s,%s) rot=%s layer=%s model3d=%s otherProperty=%s" % (
            r.get("designator"), r.get("x"), r.get("y"), r.get("rotation"), r.get("layer"),
            str(r.get("model3d"))[:160], str(r.get("otherProperty"))[:200]))
    log("  epcb2: %d -> %d bytes (%+d), %d -> %d lines (%+d)" % (
        init["bytes"], after["bytes"], after["bytes"] - init["bytes"],
        init["lines"], after["lines"], after["lines"] - init["lines"]))
    for k in ("obj", "step"):
        s = ex.get(k, {}).get("stats", {})
        log("  %s: bytes=%s container=%s stats=%s" % (k, ex.get(k, {}).get("bytes"), ex.get(k, {}).get("container"),
                                                      json.dumps(s, ensure_ascii=False)[:600]))
    log("  format validate exit=%s out=%s" % (report["formatValidate"]["exitCode"], report["formatValidate"]["stdout"][:500]))
    log("  user session alive: %s" % report["userSessionAlive"])
    log("  report: %s" % REPORT)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        report["errors"].append("fatal: %r" % (e,))
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(1)
