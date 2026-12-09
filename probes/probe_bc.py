# -*- coding: utf-8 -*-
"""Probe B + C:
B = L-shaped locked outline + 2 real devices + 2 regions -> save -> reopen -> readback + real DRC.
C = append official SHELL / BOSS / SHELL_ENTITY records -> format validate -> get3DShellFile(stl/step).
Never touches the user session <JLCEDA_USER_SID>.
"""
import base64
import json
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

EDA = "D:/lceda-pro/lceda-pro.exe"
PROJECTS = Path(r"<USER_HOME>\OneDrive\Documents\LCEDA-Pro\projects")
SRC_HINT = "热身赛"
DST = PROJECTS / "shell2eprj_probe_bc"
DST_PROJ = DST / "shell2eprj_probe_bc.eprj3"
OUT = Path(r"<REPO_ROOT>\probes\out_bc")
REPORT = OUT / "probe_bc_report.json"
USER_SID = "<JLCEDA_USER_SID>"

report = {
    "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "script": str(Path(__file__).resolve()),
    "errors": [],
    "success": False,
    "validationB": {},
    "validationC": {},
}


def log(m):
    print(m, flush=True)


def run(cmd, timeout=300):
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    return {"cmd": cmd, "exitCode": p.returncode, "stdout": p.stdout,
            "stderr": p.stderr, "seconds": round(time.time() - t0, 2)}


# ---------------------------------------------------------------- JS helpers
JS_PRE = r"""
const out = { errs: [], steps: [] };
const t0 = Date.now();
const msg = (e) => (e && (e.message || e.msg)) ? String(e.message || e.msg) : String(e);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const step = (n, ok, extra) => out.steps.push({ name: n, ok: !!ok, extra: extra === undefined ? null : extra, ms: Date.now() - t0 });
function abToB64(ab) {
  const bytes = new Uint8Array(ab); let s = ''; const CH = 0x8000;
  for (let i = 0; i < bytes.length; i += CH) s += String.fromCharCode.apply(null, bytes.subarray(i, i + CH));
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
  let ctor = null; try { ctor = v && v.constructor ? v.constructor.name : null; } catch (e) {}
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
    } catch (e) { out.errs.push('fetch3D ' + msg(e)); }
    return { kind: 'text', text: v.slice(0, 2000) };
  }
  if (tn === 'object') {
    if (typeof v.arrayBuffer === 'function') { const ab = await v.arrayBuffer(); return { kind: 'blob', ctor: ctor, bytes: ab.byteLength, b64: abToB64(ab) }; }
    if (typeof v.byteLength === 'number' && typeof v.slice === 'function') return { kind: 'arraybuffer', ctor: ctor, bytes: v.byteLength, b64: abToB64(v) };
    if (v && typeof v.size === 'number' && typeof v.slice === 'function') {
      try { const du = await readViaFileReader(v); return { kind: 'filereader', ctor: ctor, bytes: v.size, b64: du.slice(du.indexOf(',') + 1) }; }
      catch (e) { out.errs.push('fileReader ' + msg(e)); }
    }
    if (v.data || v.result || v.content || v.file || v.url || v.path) {
      const got = await toB64(v.data || v.result || v.content || v.file || v.url || v.path);
      got.wrappedKeys = Object.keys(v).slice(0, 20); return got;
    }
    try { return { kind: 'object', ctor: ctor, keys: Object.keys(v).slice(0, 30) }; } catch (e) { return { kind: 'object', ctor: ctor }; }
  }
  return { kind: tn, text: String(v) };
}
function safeJson(v, maxLen) {
  const seen = new WeakSet();
  try {
    const s = JSON.stringify(v, (k, val) => {
      if (typeof val === 'object' && val !== null) { if (seen.has(val)) return '[circ]'; seen.add(val); }
      if (typeof val === 'function') return '[fn]';
      return val;
    });
    return s.length > (maxLen || 3000) ? s.slice(0, maxLen || 3000) + '...[trunc]' : s;
  } catch (e) { return 'ERR:' + msg(e); }
}
async function openPcb() {
  let pcbs = null, tab = null;
  const tPoll = Date.now();
  while (Date.now() - tPoll < 30000) {
    try { pcbs = await eda.dmt_Pcb.getAllPcbsInfo(); } catch (e) { out.errs.push('getAllPcbsInfo: ' + msg(e)); }
    if (pcbs && pcbs.length) break;
    await sleep(1000);
  }
  step('getAllPcbsInfo', !!(pcbs && pcbs.length), pcbs);
  const pcb = (pcbs && pcbs.length) ? (pcbs.find((p) => p && p.name === 'PCB1') || pcbs[0]) : null;
  if (!pcb) { out.errs.push('no pcb'); return { pcb: null, tab: null, pcbs }; }
  try { tab = await eda.dmt_EditorControl.openDocument(pcb.uuid); step('openDocument', true, { tab, uuid: pcb.uuid }); }
  catch (e) { out.errs.push('openDocument: ' + msg(e)); step('openDocument', false, msg(e)); }
  try { await eda.dmt_EditorControl.waitForDocumentReady(tab || pcb.uuid, 30000); step('waitForDocumentReady', true); }
  catch (e) { out.errs.push('waitForDocumentReady: ' + msg(e)); step('waitForDocumentReady', false, msg(e)); }
  return { pcb, tab, pcbs };
}
async function tryGetters(nsNames, fnNames) {
  for (const nsN of nsNames) {
    let ns; try { ns = eda[nsN]; } catch (e) { continue; }
    if (!ns) continue;
    for (const fnN of fnNames) {
      let fn; try { fn = ns[fnN]; } catch (e) { continue; }
      if (typeof fn !== 'function') continue;
      try { const r = await fn.call(ns); if (r !== undefined && r !== null) return { via: nsN + '.' + fnN, data: r }; }
      catch (e) { out.errs.push(nsN + '.' + fnN + ': ' + msg(e)); }
    }
  }
  return null;
}
"""

JS_S1 = JS_PRE + r"""
// ---- session 1: build geometry
let ctx = await openPcb();
await sleep(2000);
let outline = null, devs = [], regions = [];
try {
  const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
  out.sysLib = sysLib;
  step('getSystemLibraryUuid', !!sysLib, sysLib);
  const lPoly = eda.pcb_MathPolygon.createPolygon([0, 0, 'L', 2400, 0, 2400, 900, 1200, 900, 1200, 1800, 0, 1800, 0, 0]);
  const pl = await eda.pcb_PrimitivePolyline.create('', 11, lPoly, 10, true);
  outline = { polyOk: !!lPoly, ret: String(pl) };
  step('outline', true, outline);
  const items = [
    { name: 'C115367', uuid: '41d9a7b48ea54cf09e3d30028f1d9308', x: 600, y: 450 },
    { name: 'C1525', uuid: '87bb635d0b2f489a9f60e7cd225beb3c', x: 300, y: 1400 },
  ];
  for (const d of items) {
    try {
      const r = await eda.pcb_PrimitiveComponent.create({ libraryUuid: sysLib, uuid: d.uuid }, 1, d.x, d.y);
      devs.push({ dev: d.name, ok: true, ret: String(r) });
      step('create:' + d.name, true, String(r));
    } catch (e) { devs.push({ dev: d.name, ok: false, err: msg(e) }); out.errs.push('create ' + d.name + ': ' + msg(e)); step('create:' + d.name, false, msg(e)); }
  }
  // region 1: constraint region LOW_HEIGHT_1MM over the tall part
  try {
    const rPoly1 = eda.pcb_MathPolygon.createPolygon(['R', 100, 100, 1000, 700, 0, 0]);
    const r1 = await eda.pcb_PrimitiveRegion.create(1, rPoly1, [9], 'LOW_HEIGHT_1MM', 10, false);
    regions.push({ which: 'LOW_HEIGHT_1MM', ok: true, ret: String(r1) });
    step('region:LOW_HEIGHT_1MM', true, String(r1));
  } catch (e) { regions.push({ which: 'LOW_HEIGHT_1MM', ok: false, err: msg(e) }); out.errs.push('region1: ' + msg(e)); step('region:LOW_HEIGHT_1MM', false, msg(e)); }
  // region 2: keepout components overlapping C115367 (2D control group)
  try {
    const r2 = await eda.pcb_PrimitiveRegion.create(1, eda.pcb_MathPolygon.createPolygon(['R', 550, 400, 200, 200, 0, 0]), [2], 'NO_COMP_TEST', 10, false);
    regions.push({ which: 'NO_COMP_TEST', ok: true, ret: String(r2) });
    step('region:NO_COMP_TEST', true, String(r2));
  } catch (e) { regions.push({ which: 'NO_COMP_TEST', ok: false, err: msg(e) }); out.errs.push('region2: ' + msg(e)); step('region:NO_COMP_TEST', false, msg(e)); }
} catch (e) { out.errs.push('build: ' + msg(e)); step('build', false, msg(e)); }

let ruleCfg = null, regRules = null;
try { ruleCfg = await eda.pcb_Drc.getCurrentRuleConfiguration(); step('getCurrentRuleConfiguration', true, safeJson(ruleCfg, 800)); }
catch (e) { out.errs.push('getCurrentRuleConfiguration: ' + msg(e)); step('getCurrentRuleConfiguration', false, msg(e)); }
try { regRules = await eda.pcb_Drc.getRegionRules(); step('getRegionRules', true, safeJson(regRules, 800)); }
catch (e) { out.errs.push('getRegionRules: ' + msg(e)); step('getRegionRules', false, msg(e)); }

let saved = null;
try { saved = await eda.pcb_Document.save(); step('save', true, safeJson(saved, 300)); }
catch (e) { out.errs.push('save: ' + msg(e)); step('save', false, msg(e)); }
await sleep(2000);

return { ok: out.errs.length === 0, sysLib: out.sysLib || null, outline, devs, regions,
         ruleCfg: ruleCfg, ruleCfgJson: safeJson(ruleCfg, 12000),
         regRules: regRules, regRulesJson: safeJson(regRules, 12000),
         saved: safeJson(saved, 300), steps: out.steps, errs: out.errs };
"""

JS_S2 = JS_PRE + r"""
// ---- session 2: reopen + readback + real DRC
let ctx = await openPcb();
await sleep(2500);
const layersUsed = [11];
const poly = await tryGetters(['pcb_PrimitivePolyline'], ['getAll', 'getAllPrimitives', 'getAllPolylines']);
const reg = await tryGetters(['pcb_PrimitiveRegion'], ['getAll', 'getAllPrimitives', 'getAllRegions']);
let regByRule = null, regByRule2 = null;
try { regByRule = await eda.pcb_PrimitiveRegion.getAll(undefined, [9]); } catch (e) { out.errs.push('regAll9: ' + msg(e)); }
try { regByRule2 = await eda.pcb_PrimitiveRegion.getAll(undefined, [2]); } catch (e) { out.errs.push('regAll2: ' + msg(e)); }
const comp = await tryGetters(['pcb_PrimitiveComponent'], ['getAll', 'getAllComponents']);
const pad = await tryGetters(['pcb_PrimitivePad'], ['getAll']);
step('readPolyline', !!poly, poly ? poly.via : null);
step('readRegion', !!reg, reg ? reg.via : null);
step('readComponent', !!comp, comp ? comp.via : null);
const cnt = (x) => (x && x.data && typeof x.data.length === 'number') ? x.data.length : (x && x.data ? 'not-array:' + typeof x.data : 0);
const layer11Poly = (poly && poly.data && poly.data.length) ? poly.data.filter((p) => { try { return p.layer === 11 || p.getState_Layer && p.getState_Layer() === 11; } catch (e) { return false; } }) : [];

let drcDetails = null, drcDetailsJson = null, drcPassed = null, drcPassedRaw = null;
try { drcDetails = await eda.pcb_Drc.check(true, false, true); drcDetailsJson = safeJson(drcDetails, 60000); step('drc:details', true, 'ok'); }
catch (e) { out.errs.push('drc details: ' + msg(e)); step('drc:details', false, msg(e)); }
try { drcPassedRaw = await eda.pcb_Drc.check(true, false, false); drcPassed = typeof drcPassedRaw === 'boolean' ? drcPassedRaw : safeJson(drcPassedRaw, 400); step('drc:passed', true, drcPassed); }
catch (e) { out.errs.push('drc passed: ' + msg(e)); step('drc:passed', false, msg(e)); }

return {
  ok: true,
  polyVia: poly ? poly.via : null, polyCount: cnt(poly), polyLayer11: layer11Poly.length,
  polySample: poly ? safeJson(poly.data.slice(0, 6), 6000) : null,
  regVia: reg ? reg.via : null, regCount: cnt(reg),
  regCountRule9: regByRule ? cnt({ data: regByRule }) : 0,
  regCountRule2: regByRule2 ? cnt({ data: regByRule2 }) : 0,
  regSample: reg ? safeJson(reg.data.slice(0, 6), 12000) : null,
  compVia: comp ? comp.via : null, compCount: cnt(comp),
  compSample: comp ? safeJson(comp.data.slice(0, 6), 6000) : null,
  drcDetails: drcDetailsJson, drcPassed: drcPassed, drcPassedRaw: safeJson(drcPassedRaw, 600),
  steps: out.steps, errs: out.errs,
};
"""

JS_S3 = JS_PRE + r"""
// ---- session 3: 3D shell export
let ctx = await openPcb();
await sleep(2500);
try { await eda.pcb_Document.save(); } catch (e) { out.errs.push('save3: ' + msg(e)); }
await sleep(500);
let protoNames = [];
try { protoNames = Object.getOwnPropertyNames(Object.getPrototypeOf(eda.pcb_ManufactureData)); } catch (e) {}
try { out.ownKeys = Object.keys(eda.pcb_ManufactureData); } catch (e) {}
const tried = [];
async function tryShell(ty) {
  const variants = [['native_shell', ty], ['', ty], [undefined, ty], ['native', ty], ['Native Shell', ty]];
  for (const v of variants) {
    try {
      const r = await eda.pcb_ManufactureData.get3DShellFile(v[0], v[1]);
      tried.push({ name: String(v[0]), type: v[1], got: r === null ? 'null' : (r === undefined ? 'undefined' : typeof r) });
      if (r !== null && r !== undefined) return r;
    } catch (e) { tried.push({ name: String(v[0]), type: v[1], err: msg(e) }); }
  }
  return null;
}
let stlRaw = null, stepRaw = null, stlErr = null, stepErr = null;
try { stlRaw = await tryShell('stl'); } catch (e) { stlErr = msg(e); }
try { stepRaw = await tryShell('step'); } catch (e) { stepErr = msg(e); }
const stlF = stlRaw ? await toB64(stlRaw) : null;
const stepF = stepRaw ? await toB64(stepRaw) : null;
step('get3DShellFile:stl', !!stlRaw, stlF ? { kind: stlF.kind, bytes: stlF.bytes } : 'null');
step('get3DShellFile:step', !!stepRaw, stepF ? { kind: stepF.kind, bytes: stepF.bytes } : 'null');
// diagnostics: shell-ish state available on the document
let shells = null;
try { shells = await tryGetters(['pcb_PrimitiveShell', 'pcb_Shell', 'pcb_Primitive3DShell'], ['getAll']); } catch (e) {}
return { ok: !!(stlF && stlF.b64) || !!(stepF && stepF.b64), stl: stlF, step: stepF, stlErr, stepErr,
         tried: tried, protoNames: protoNames.slice(0, 80), ownKeys: out.ownKeys || [],
         shells: shells ? safeJson({ via: shells.via, data: shells.data }, 2000) : null,
         steps: out.steps, errs: out.errs };
"""

JS_S4 = JS_PRE + r"""
// ---- session 4: does a HEIGHT RULE get picked up by the DRC rule config?
let ctx = await openPcb();
await sleep(2000);
let ruleCfg = null, regRules = null, drcDetails = null, drcPassed = null;
try { ruleCfg = await eda.pcb_Drc.getCurrentRuleConfiguration(); } catch (e) { out.errs.push('cfg: ' + msg(e)); }
try { regRules = await eda.pcb_Drc.getRegionRules(); } catch (e) { out.errs.push('regRules: ' + msg(e)); }
try { drcDetails = await eda.pcb_Drc.check(true, false, true); } catch (e) { out.errs.push('drcDet: ' + msg(e)); }
try { const p = await eda.pcb_Drc.check(true, false, false); drcPassed = typeof p === 'boolean' ? p : safeJson(p, 300); } catch (e) { out.errs.push('drcPass: ' + msg(e)); }
const cfgJson = safeJson(ruleCfg, 12000), regJson = safeJson(regRules, 12000), detJson = safeJson(drcDetails, 60000);
return { ok: true, ruleCfgHasHEIGHT: /HEIGHT/i.test(cfgJson), regRulesHasHEIGHT: /HEIGHT/i.test(regJson),
         ruleCfgJson: cfgJson, regRulesJson: regJson, drcDetails: detJson, drcPassed: drcPassed,
         regCount: (await (async () => { try { const r = await eda.pcb_PrimitiveRegion.getAll(); return r ? r.length : 0; } catch (e) { return 'err'; } })()),
         steps: out.steps, errs: out.errs };
"""


def find_src():
    for d in PROJECTS.iterdir():
        if d.is_dir() and d.name != DST.name and SRC_HINT in d.name:
            return d
    raise RuntimeError("template project not found")


def make_copy():
    src = find_src()
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(src, DST)
    eprj = sorted(DST.glob("*.eprj3"))
    if not eprj:
        raise RuntimeError("no .eprj3")
    if eprj[0].name != DST_PROJ.name:
        eprj[0].rename(DST_PROJ)
    doc = json.loads(DST_PROJ.read_text(encoding="utf-8-sig"))
    doc["name"] = DST.name
    DST_PROJ.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"src": str(src), "dst": str(DST), "eprj3": str(DST_PROJ), "nameAfter": doc.get("name")}


def open_session(js, tag):
    p = OUT / ("%s.js" % tag)
    p.write_text(js, encoding="utf-8")
    op = run([EDA, "open", "--headless", "true", "--path", DST_PROJ.as_posix()], timeout=180)
    sid = None
    try:
        env = json.loads(op["stdout"].strip().splitlines()[-1])
        v = env.get("value") or env
        sid = v.get("sessionId") or v.get("session") or v.get("id")
    except Exception as e:
        report["errors"].append("%s open parse: %s / %s" % (tag, e, op["stdout"][:400]))
    if not sid:
        raise RuntimeError("%s: no sessionId (%s)" % (tag, op["stdout"][:300]))
    assert sid != USER_SID, "refusing to touch user session"
    log("    [%s] headless session %s" % (tag, sid))
    return sid, p


def invoke(sid, js_path, tag):
    inv = run([EDA, "invoke", "--session", sid, "--code-file", js_path.as_posix(), "--timeout", "180000"], timeout=240)
    raw = OUT / ("%s_raw.json" % tag)
    raw.write_text(inv["stdout"], encoding="utf-8")
    env = None
    for line in reversed(inv["stdout"].strip().splitlines()):
        try:
            env = json.loads(line)
            break
        except Exception:
            continue
    if env is None:
        try:
            env = json.loads(inv["stdout"])
        except Exception as e:
            report["errors"].append("%s invoke parse: %s" % (tag, e))
            env = {}
    val = env.get("value") or env.get("result") or {}
    if not isinstance(val, dict):
        val = {"unexpected": val}
    return {"exitCode": inv["exitCode"], "seconds": inv["seconds"], "stderr": inv["stderr"][:2000],
            "envelope": {k: env.get(k) for k in ("ok", "error", "durationMs") if k in env},
            "value": val, "raw": str(raw)}


def close_session(sid, tag):
    c = run([EDA, "session", "close", "--session", sid, "--destroy"], timeout=120)
    log("    [%s] closed (exit=%s)" % (tag, c["exitCode"]))
    return {"exitCode": c["exitCode"], "stdout": c["stdout"][:800], "stderr": c["stderr"][:500]}


def read_lines(epcb2):
    raw = Path(epcb2).read_bytes()
    return raw, raw.decode("utf-8", "replace")


def parse_tickets(text):
    max_t, types = 0, {}
    rule_lines = []
    for i, ln in enumerate(text.splitlines()):
        s = ln.strip()
        if not s:
            continue
        head = s.split("||")[0]
        try:
            obj = json.loads(head)
        except Exception:
            continue
        t = obj.get("ticket")
        if isinstance(t, int) and t > max_t:
            max_t = t
        ty = obj.get("type")
        types[ty] = types.get(ty, 0) + 1
        if ty in ("RULE", "RULE_SELECTOR") or "LOW_HEIGHT_1MM" in s or "NO_COMP_TEST" in s:
            rule_lines.append({"line": i + 1, "text": s[:900]})
    return max_t, types, rule_lines


SHELL_TMPL = [    '{"type":"SHELL","ticket":%d,"id":"635cf5dbed32ac34"}||{"partitionId":"","groupId":0,"shellType":"T&B","shellHeight":800,"pcbHeight":63,"strokeWidth":10,"path":[[0,0,"L",2400,0,2400,900,1200,900,1200,1800,0,1800,0,0]],"locked":false,"zIndex":-1,"thickness":80,"direction":"Y_AXIS_POSITIVE","bottomHeight":240,"topInnerHeight":40,"bottomInnerHeight":40}|',
    '{"type":"BOSS","ticket":%d,"id":"d087ce2533d63dfa"}||{"partitionId":"","groupId":0,"layerId":55,"centerX":200,"centerY":200,"specification":"M3","depth":180,"thickness":60,"holeDiameter":118,"counterBore":{"height":80,"diameter":220},"stiffener":null,"locked":false,"zIndex":-1}|',
    '{"type":"SHELL_ENTITY","ticket":%d,"id":"307b9ad6b32b684e"}||{"partitionId":"","groupId":0,"layerId":54,"depth":120,"strokeWidth":10,"path":[["R",500,350,300,300,0,0]],"locked":false,"type":"SLOT","slotOptions":[],"refs":[],"zIndex":-1}|',
]


def append_records(path, records):
    """Append raw records, guaranteeing a '|' terminator + newline first."""
    p = Path(path)
    raw = p.read_bytes()
    tail = raw.rstrip(b"\r\n \t")
    head = raw[:len(tail)]
    need_pipe = not tail.endswith(b"|")
    add = (b"|" if need_pipe else b"") + b"\n" + "".join(records).encode("utf-8")
    with open(p, "ab") as f:
        f.write(add)
    return {"needPipe": need_pipe, "addedBytes": len(add), "fileBytes": len(raw) + len(add)}


def validate(epcb2):
    v = run([EDA, "format", "validate", "--file", Path(epcb2).as_posix()], timeout=180)
    probs = []
    env = None
    for line in reversed(v["stdout"].strip().splitlines()):
        try:
            env = json.loads(line)
            break
        except Exception:
            continue
    if env:
        val = env.get("value") or env
        probs = val.get("problems") or []
        if isinstance(probs, dict):
            probs = [probs]
    mine = [p for p in probs if re.search(r"SHELL|BOSS|SHELL_ENTITY", json.dumps(p, ensure_ascii=False))]
    return {"exitCode": v["exitCode"], "stdout": v["stdout"][:20000], "stderr": v["stderr"][:2000],
            "problemCount": len(probs), "problems": probs, "problemsMine": mine,
            "mineCount": len(mine)}


def stl_stats(b):
    head = b[:80]
    if b[:5].lower() == b"solid" and b"facet" in b[:2048].lower():
        return {"format": "ascii", "facets": b.lower().count(b"facet normal"), "bytes": len(b)}
    if len(b) >= 84:
        n = struct.unpack("<I", b[80:84])[0]
        if 84 + n * 50 == len(b):
            return {"format": "binary", "triangles": n, "bytes": len(b), "consistent": True}
        return {"format": "binary?", "declaredTriangles": n, "bytes": len(b), "consistent": False}
    return {"format": "unknown", "bytes": len(b), "head": head[:40].hex()}


def step_stats(b):
    t = b.decode("utf-8", "replace")
    u = t.upper()
    return {"bytes": len(b), "lines": len(t.splitlines()),
            "MANIFOLD_SOLID_BREP": u.count("MANIFOLD_SOLID_BREP"),
            "CLOSED_SHELL": u.count("CLOSED_SHELL"),
            "ADVANCED_FACE": u.count("ADVANCED_FACE"),
            "PRODUCT": u.count("PRODUCT("), "head": t[:300]}


def save_export(tag, info, ext):
    res = {"kind": (info or {}).get("kind"), "declaredBytes": (info or {}).get("bytes")}
    b64 = (info or {}).get("b64")
    if not b64:
        res["error"] = "no base64 payload"
        res["detail"] = json.dumps({k: v for k, v in (info or {}).items() if k != "b64"}, ensure_ascii=False)[:800]
        return res
    raw = base64.b64decode(b64.replace("\n", "").replace("\r", ""))
    p = OUT / ("native_shell.%s" % ext)
    p.write_bytes(raw)
    res.update({"file": str(p), "bytes": len(raw)})
    if raw[:4] == b"PK\x03\x04":
        import zipfile
        zdir = OUT / ("unzipped_%s" % ext)
        if zdir.exists():
            shutil.rmtree(zdir)
        zdir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(p) as z:
            z.extractall(zdir)
            res["container"] = "zip"
            res["zipEntries"] = [{"name": i.filename, "bytes": i.file_size} for i in z.infolist()]
        inner = [f for f in zdir.rglob("*") if f.is_file() and f.suffix.lower().lstrip(".") in (ext, "stp" if ext == "step" else ext)]
        if inner:
            res["innerFile"] = str(inner[0])
            res["stats"] = stl_stats(inner[0].read_bytes()) if ext == "stl" else step_stats(inner[0].read_bytes())
        return res
    res["container"] = "text" if ext == "step" or raw[:100].lower().lstrip().startswith(b"solid") else "binary"
    res["stats"] = stl_stats(raw) if ext == "stl" else step_stats(raw)
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    copy = make_copy()
    report["copy"] = copy
    epcb2 = next(DST.glob("**/PCB1.epcb2"))
    report["epcb2"] = str(epcb2)
    before_bytes = len(Path(epcb2).read_bytes())
    log("[1] copy %s -> %s" % (copy["src"], copy["dst"]))
    log("    PCB1.epcb2 = %s (%d bytes)" % (epcb2, before_bytes))

    # ---------------- session 1
    log("[2] session 1: geometry + save")
    sid1, js1 = open_session(JS_S1, "s1_build")
    try:
        r1 = invoke(sid1, js1, "s1_build")
    finally:
        report["vB_close1"] = close_session(sid1, "s1")
    v1 = r1["value"]
    report["vB_session1"] = {k: v1.get(k) for k in ("ok", "sysLib", "outline", "devs", "regions", "saved", "steps", "errs")}
    report["vB_ruleCfg"] = v1.get("ruleCfgJson")
    report["vB_regionRules"] = v1.get("regRulesJson")
    report["vB_ruleCfgHasHEIGHT"] = bool(re.search(r"HEIGHT", v1.get("ruleCfgJson") or ""))
    report["vB_regionRulesHasHEIGHT"] = bool(re.search(r"HEIGHT", v1.get("regRulesJson") or ""))
    report["vB_invoke1"] = {k: r1[k] for k in ("exitCode", "seconds", "stderr", "envelope", "raw")}
    log("    errs=%s" % v1.get("errs"))
    log("    ruleCfg has HEIGHT: %s ; regionRules has HEIGHT: %s" % (
        report["vB_ruleCfgHasHEIGHT"], report["vB_regionRulesHasHEIGHT"]))

    after1_bytes = len(Path(epcb2).read_bytes())
    raw, text = read_lines(epcb2)
    max_t, types, rule_lines = parse_tickets(text)
    report["vB_epcb2"] = {"beforeBytes": before_bytes, "afterSaveBytes": after1_bytes,
                          "lines": len(text.splitlines()), "maxTicket": max_t,
                          "typeCounts": types, "ruleLines": rule_lines[:12]}
    log("    epcb2 %d -> %d bytes, maxTicket=%d, types=%s" % (before_bytes, after1_bytes, max_t, types))
    for rl in rule_lines[:8]:
        log("      L%d: %s" % (rl["line"], rl["text"][:220]))

    # ---------------- append official shell records
    log("[3] append SHELL/BOSS/SHELL_ENTITY")
    add = "".join(t % (max_t + i + 1) for i, t in enumerate(SHELL_TMPL))
    app = append_records(epcb2, add.splitlines(keepends=True))
    report["vC_appended"] = {"tickets": [max_t + 1, max_t + 2, max_t + 3],
                             "records": add.splitlines(), "fileBytes": app["fileBytes"],
                             "needPipe": app["needPipe"], "addedBytes": app["addedBytes"]}
    log("    appended (needPipe=%s, +%d bytes)" % (app["needPipe"], app["addedBytes"]))

    val = validate(epcb2)
    report["formatValidate1"] = val
    log("    validate: exit=%s problems=%d mine=%d" % (val["exitCode"], val["problemCount"], val["mineCount"]))
    for p in val["problemsMine"][:6]:
        log("      PROBLEM: %s" % json.dumps(p, ensure_ascii=False)[:400])

    # ---------------- session 2 (only if file loads)
    raw2, text2 = read_lines(epcb2)
    max_t2, types2, _ = parse_tickets(text2)
    # ---------------- session 3
    log("[4] session 2: reopen readback + DRC")
    sid2, js2 = open_session(JS_S2, "s2_drc")
    try:
        r2 = invoke(sid2, js2, "s2_drc")
    finally:
        report["vB_close2"] = close_session(sid2, "s2")
    v2 = r2["value"]
    report["vB_session2"] = v2
    report["vB_invoke2"] = {k: r2[k] for k in ("exitCode", "seconds", "stderr", "envelope", "raw")}
    drc_cats = sorted(set(re.findall(r'"(?:ruleId|ruleType|category|type|errType|checkType)"\s*:\s*"([^"]+)"', v2.get("drcDetails") or "")))
    report["vB_drcCategories"] = drc_cats
    log("    poly=%s/%s layer11=%s region=%s/%s comp=%s/%s" % (
        v2.get("polyVia"), v2.get("polyCount"), v2.get("polyLayer11"),
        v2.get("regVia"), v2.get("regCount"), v2.get("compVia"), v2.get("compCount")))
    log("    drcPassed=%s drcDetailCats=%s" % (v2.get("drcPassed"), drc_cats[:12]))
    log("    errs=%s" % v2.get("errs"))

    log("[5] session 3: get3DShellFile stl/step")
    sid3, js3 = open_session(JS_S3, "s3_shell")
    try:
        r3 = invoke(sid3, js3, "s3_shell")
    finally:
        report["vC_close3"] = close_session(sid3, "s3")
    v3 = r3["value"]
    report["vC_invoke3"] = {k: r3[k] for k in ("exitCode", "seconds", "stderr", "envelope", "raw")}
    report["vC_session3"] = {"stlErr": v3.get("stlErr"), "stepErr": v3.get("stepErr"),
                             "manufKeys": v3.get("manufKeys"), "steps": v3.get("steps"), "errs": v3.get("errs")}
    report["vC_stl"] = save_export("stl", v3.get("stl"), "stl")
    report["vC_step"] = save_export("step", v3.get("step"), "step")
    log("    stl: %s" % json.dumps({k: report["vC_stl"].get(k) for k in ("kind", "bytes", "file", "container", "stats", "error")}, ensure_ascii=False)[:500])
    log("    step: %s" % json.dumps({k: report["vC_step"].get(k) for k in ("kind", "bytes", "file", "container", "stats", "error")}, ensure_ascii=False)[:500])

    # ---------------- HEIGHT rule probe (session 4)
    log("[6] HEIGHT rule probe")
    raw3, text3 = read_lines(epcb2)
    max_t3, _, _ = parse_tickets(text3)
    height_rec = '{"type":"RULE","ticket":%d,"id":"[\\"RULE\\",\\"HEIGHT\\",\\"Low1mm\\"]"}||{"ruleState":"NORMAL","ruleContext":{"unit":"mil","maxHeight":39.37}}|' % (max_t3 + 1)
    report["vH_record"] = height_rec
    app2 = append_records(epcb2, [height_rec])
    val_height = validate(epcb2)
    report["vH_validate"] = {"exitCode": val_height["exitCode"], "problemCount": val_height["problemCount"],
                             "mineCount": val_height["mineCount"], "problemsMine": val_height["problemsMine"]}
    log("    HEIGHT rule validate: problems=%d mine=%d" % (val_height["problemCount"], val_height["mineCount"]))
    if val_height["mineCount"] == 0:
        sid4, js4 = open_session(JS_S4, "s4_height")
        try:
            r4 = invoke(sid4, js4, "s4_height")
        finally:
            report["vH_close4"] = close_session(sid4, "s4")
        v4 = r4["value"]
        report["vH_session4"] = v4
        log("    ruleCfgHasHEIGHT=%s regRulesHasHEIGHT=%s regCount=%s" % (
            v4.get("ruleCfgHasHEIGHT"), v4.get("regRulesHasHEIGHT"), v4.get("regCount")))
        log("    drcPassed=%s errs=%s" % (v4.get("drcPassed"), v4.get("errs")))
    else:
        log("    HEIGHT rule rejected by schema -> rolling it back")
        keep = Path(epcb2).read_bytes()
        Path(epcb2).write_bytes(keep[:keep.rfind(height_rec.encode("utf-8"))] if height_rec.encode("utf-8") in keep else keep)
        report["vH_rolledBack"] = True

    # ---------------- session list / user session alive
    sl = run([EDA, "session", "list"], timeout=60)
    report["sessions"] = sl["stdout"][:3000]
    report["userSessionAlive"] = USER_SID in sl["stdout"]

    report["validationB"] = {
        "outlinePersisted": bool(v2.get("polyLayer11")),
        "regionPersisted": bool(v2.get("regCountRule2")),
        "regionCount": v2.get("regCount"),
        "regionCountRule2_noComponents": v2.get("regCountRule2"),
        "componentsPersisted": v2.get("compCount"),
        "drcPassed": v2.get("drcPassed"),
        "drcCategories": drc_cats,
    }
    report["validationC"] = {
        "formatValidateProblemsMine": val["mineCount"],
        "stl": {k: report["vC_stl"].get(k) for k in ("bytes", "file", "stats", "error")},
        "step": {k: report["vC_step"].get(k) for k in ("bytes", "file", "stats", "error")},
    }
    report["success"] = bool(
        (v2.get("polyLayer11") or 0) >= 1 and (v2.get("regCountRule2") or 0) >= 1
        and (v2.get("compCount") or 0) >= 2 and report["userSessionAlive"]
        and (report["vC_stl"].get("bytes") or report["vC_step"].get("bytes")))
    report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    log("")
    log("===== SUMMARY =====")
    log("B: outline(layer11)=%s regions=%s(no-comp=%s) comps=%s drcPassed=%s cats=%s" % (
        v2.get("polyLayer11"), v2.get("regCount"), v2.get("regCountRule2"),
        v2.get("compCount"), v2.get("drcPassed"), drc_cats[:10]))
    log("C: validateProblemsMine=%s stl=%s step=%s" % (
        val["mineCount"], report["vC_stl"].get("bytes"), report["vC_step"].get("bytes")))
    log("user session alive: %s" % report["userSessionAlive"])
    log("report: %s" % REPORT)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        report["errors"].append("fatal: %r" % (e,))
        try:
            REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        sys.exit(1)
