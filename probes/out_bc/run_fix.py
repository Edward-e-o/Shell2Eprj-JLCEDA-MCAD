import subprocess, json, base64, pathlib

EXE = 'D:/lceda-pro/lceda-pro.exe'
EPCB = pathlib.Path(r'<USER_HOME>\OneDrive\Documents\LCEDA-Pro\projects\shell2eprj_probe_bc\pcb\PCB1.epcb2')
EPRJ = '<USER_HOME>/OneDrive/Documents/LCEDA-Pro/projects/shell2eprj_probe_bc/shell2eprj_probe_bc.eprj3'
OUT = pathlib.Path(r'<REPO_ROOT>\probes\out_bc')

# 1. Split L424 into 3 proper lines (and remove trailing '|' on EOF if needed, or keep '|\n' per record)
lines = EPCB.read_text(encoding='utf-8').splitlines()
fixed = []
for ln in lines:
    if '|{"type":"BOSS"' in ln:
        parts = ln.replace('|{"type":"BOSS"', '|\n{"type":"BOSS"').replace('|{"type":"SHELL_ENTITY"', '|\n{"type":"SHELL_ENTITY"').splitlines()
        fixed.extend(parts)
    else:
        fixed.append(ln)

# Also add a HEIGHT rule and bind it in RULE_SELECTOR for region f1c0dd265ddba85d
new_lines = []
for ln in fixed:
    if '"id":"[\\"RULE_SELECTOR\\",[\\"REGION\\",\\"f1c0dd265ddba85d\\"]]"' in ln:
        ln = ln.replace('"ruleKeyValue":{}', '"ruleKeyValue":{"HEIGHT":"Low1mm"}')
    new_lines.append(ln)
new_lines.insert(-4, '{"type":"RULE","ticket":460,"id":"[\\"RULE\\",\\"HEIGHT\\",\\"Low1mm\\"]"}||{"ruleState":"NORMAL","ruleContext":{"unit":"mm","maxHeight":39.37}}|')

EPCB.write_text('\n'.join(new_lines), encoding='utf-8')

# 2. Run format validate!
v = subprocess.run([EXE, 'format', 'validate', '--file', str(EPCB).replace('\\','/')], capture_output=True, text=True, encoding='utf-8')
vj = json.loads(v.stdout)
my_probs = [p for p in vj['value']['problems'] if p.get('type') in ('SHELL','BOSS','SHELL_ENTITY','RULE','RULE_SELECTOR')]
print('FORMAT VALIDATE summary:', vj['value']['summary'], 'MY_PROBLEMS:', my_probs)

# 3. Open headless session, run DRC + get3DShellFile('stl') & ('step')
js = OUT / 'verify_fix.js'
js.write_text('''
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
''', encoding='utf-8')

o = json.loads(subprocess.run([EXE, 'open', '--headless', 'true', '--path', EPRJ], capture_output=True, text=True, encoding='utf-8').stdout)
sid = o['value']['sessionId']
try:
    inv = json.loads(subprocess.run([EXE, 'invoke', '--session', sid, '--timeout', '60000', '--code-file', str(js).replace('\\','/')], capture_output=True, text=True, encoding='utf-8').stdout)
    val = inv.get('value', {})
    if val.get('stlB64'):
        (OUT / 'native_shell.stl').write_bytes(base64.b64decode(val.pop('stlB64')))
    else:
        val.pop('stlB64', None)
    if val.get('stepB64'):
        (OUT / 'native_shell.step').write_bytes(base64.b64decode(val.pop('stepB64')))
    else:
        val.pop('stepB64', None)
    (OUT / 'final_bc_audit.json').write_text(json.dumps(val, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FINAL_BC_AUDIT:', json.dumps(val, ensure_ascii=False, indent=2)[:3500])
finally:
    subprocess.run([EXE, 'session', 'close', '--session', sid, '--destroy'], capture_output=True, text=True, encoding='utf-8')