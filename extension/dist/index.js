"use strict";
// Official JLCEDA Pro v4.1+ extension entry bundle (IIFE with globalName = edaEsbuildExportName)
var edaEsbuildExportName = (() => {
  const STUDIO_URL = "/dist/iframe/index.html";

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

    const qs = new URLSearchParams();
    if (tab) qs.set("tab", tab);
    if (task) qs.set("task", task);
    if (projName) qs.set("proj", projName);
    if (pcbName) qs.set("pcb", pcbName);

    const url = STUDIO_URL + "?" + qs.toString();
    await eda.sys_IFrame.openIFrame(url, 1080, 700, "shell2eprj-studio", {
      title: title || "Shell2Eprj · 嘉立创机电闭环插件工作台",
      maximizeButton: true,
      minimizeButton: true,
    });
  }

  async function openExportStep() {
    await _openPanel("run", "export-step", "Shell2Eprj · 带自检导出 3D STEP（防漏件/防撞壳拦截）");
  }
  async function openGateCheck() {
    await _openPanel("run", "gate-check", "Shell2Eprj · 无壳一键出厂门禁");
  }
  async function openStudio() {
    await _openPanel("guide", "export-step", "Shell2Eprj · 机电闭环插件工作台");
  }
  async function openAudit() {
    await _openPanel("run", "audit-3d", "Shell2Eprj · 沉板防废板 3D 体检");
  }
  async function openImportShell() {
    await _openPanel("run", "import-shell", "Shell2Eprj · 外部外壳反推板框与限高 DRC");
  }
  async function openBuildEnclosure() {
    await _openPanel("run", "build-enclosure", "Shell2Eprj · 一键双档造壳");
  }
  async function openResolveConflict() {
    await _openPanel("run", "resolve-conflict", "Shell2Eprj · 改版撞壳急救闭环");
  }

  return {
    openExportStep,
    openGateCheck,
    openStudio,
    openAudit,
    openImportShell,
    openBuildEnclosure,
    openResolveConflict,
  };
})();
