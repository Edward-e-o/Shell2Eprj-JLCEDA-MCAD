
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
