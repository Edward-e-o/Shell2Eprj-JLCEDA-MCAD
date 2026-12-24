"use strict";
// Official JLCEDA Pro v4.1+ extension entry bundle (IIFE with globalName = edaEsbuildExportName)
var edaEsbuildExportName = (() => {
  const STUDIO_HTML = "/iframe/index.html";
  const IFRAME_ID = "shell2eprj-studio";
  const CTX_KEY = "shell2eprj_panel_ctx";

  async function _openPanel(tab, task, title) {
    let projName = "";
    let pcbName = "";
    try {
      const pInfo = await eda.dmt_Project.getCurrentProjectInfo();
      if (pInfo && pInfo.friendlyName) projName = String(pInfo.friendlyName);
    } catch (e) {}
    try {
      const bInfo = await eda.dmt_Pcb.getCurrentPcbInfo();
      if (bInfo && bInfo.name) pcbName = String(bInfo.name);
    } catch (e) {}

    const ctx = {
      tab: tab || "run",
      task: task || "autopilot",
      proj: projName,
      pcb: pcbName,
      ts: Date.now(),
    };
    try {
      await eda.sys_Storage.setExtensionUserConfig(CTX_KEY, JSON.stringify(ctx));
    } catch (e) {}

    try {
      const exists = await eda.sys_IFrame.isIFrameAlreadyExist(IFRAME_ID);
      if (exists) {
        await eda.sys_IFrame.closeIFrame(IFRAME_ID);
      }
    } catch (e) {}

    await eda.sys_IFrame.openIFrame(STUDIO_HTML, 1140, 740, IFRAME_ID, {
      title: title || "Shell2Eprj · 板壳协同编译工作台",
      maximizeButton: true,
      minimizeButton: true,
    });
  }

  async function openAutopilot() {
    await _openPanel("run", "autopilot", "Shell2Eprj · 一键造壳与全量体检");
  }
  async function openEcoUpdate() {
    await _openPanel("run", "eco", "Shell2Eprj · 增量改版编译与特征锁仲裁");
  }
  async function openHeal() {
    await _openPanel("run", "heal", "Shell2Eprj · 撞壳自动自愈");
  }
  async function openExportStep() {
    await _openPanel("run", "export-step", "Shell2Eprj · 带自检导出 3D STEP");
  }
  async function openGateCheck() {
    await _openPanel("run", "gate-check", "Shell2Eprj · 下单前无壳体检");
  }
  async function openStudio() {
    await _openPanel("run", "autopilot", "Shell2Eprj · 板壳协同编译工作台");
  }
  async function openAudit() {
    await _openPanel("run", "audit-3d", "Shell2Eprj · 沉板防废板 3D 体检");
  }
  async function openImportShell() {
    await _openPanel("run", "import-shell", "Shell2Eprj · 外部外壳反推板框与限高 DRC");
  }
  async function openBuildEnclosure() {
    await _openPanel("run", "build-enclosure", "Shell2Eprj · 沉板挖槽与双档造壳");
  }
  async function openResolveConflict() {
    await _openPanel("run", "resolve-conflict", "Shell2Eprj · 改版撞壳冲突修正");
  }

  return {
    openAutopilot,
    openEcoUpdate,
    openHeal,
    openExportStep,
    openGateCheck,
    openStudio,
    openAudit,
    openImportShell,
    openBuildEnclosure,
    openResolveConflict,
  };
})();
