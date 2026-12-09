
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
