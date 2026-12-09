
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
