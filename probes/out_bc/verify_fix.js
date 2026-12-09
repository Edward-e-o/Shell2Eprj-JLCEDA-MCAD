
const toB64 = (blob) => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res(String(r.result).split(',')[1] || '');
  r.onerror = rej;
  r.readAsDataURL(blob);
});
let pcbs = [];
for (let i=0; i<20; i++) {
  pcbs = await eda.dmt_Pcb.getAllPcbsInfo() || [];
  if (pcbs.length) break;
  await new Promise(r => setTimeout(r, 500));
}
const tab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
await new Promise(r => setTimeout(r, 2500));
const drcPassed = await eda.pcb_Drc.check(true, false, false);
const drcDetails = await eda.pcb_Drc.check(true, false, true);
const regRules = await eda.pcb_Drc.getRegionRules();
let stl = null, step = null;
try {
  const f1 = await eda.pcb_ManufactureData.get3DShellFile('sh_stl', 'stl');
  stl = f1 ? { name: f1.name, size: f1.size, b64: await toB64(f1) } : null;
} catch (e) { stl = { err: String(e) }; }
try {
  const f2 = await eda.pcb_ManufactureData.get3DShellFile('sh_step', 'step');
  step = f2 ? { name: f2.name, size: f2.size, b64: await toB64(f2) } : null;
} catch (e) { step = { err: String(e) }; }
return { drcPassed, drcCount: (drcDetails||[]).length, drcDetails, regRules, stlMeta: stl ? {name:stl.name, size:stl.size, err:stl.err} : null, stepMeta: step ? {name:step.name, size:step.size, err:step.err} : null, stlB64: stl?.b64 || null, stepB64: step?.b64 || null };
