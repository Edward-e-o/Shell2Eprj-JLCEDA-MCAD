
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
