# Shell2Eprj 与同类生态工具的源码级差异化对比

#嘉立创EDA AI生态热身赛

## 一、与嘉立创官方 `easyeda/eext-pcb-enclosure-generator`（“壳作”）的精准互补关系

在立项与研发阶段，我们完整调研并逐文件审计了嘉立创官方开源的 `easyeda/eext-pcb-enclosure-generator`（v1.11.1，17 个前端模块）以及 `easyeda/easyeda-eprj3-skill`。

- **官方“壳作”的定位与强项**：它是出色的**正向 GUI 造壳插件**（调用只读 API `getCurrentDocumentInfo` 与 `get3DFile` 读取当前 PCB 的 STEP，在 Three.js + Replicad 浏览器窗口中通过视觉模型对话生成外壳 STEP/STL，并在弹窗内高亮外壳干涉）。
- **官方“壳作”源码实锤未覆盖的三大空白（也是硬件落地中 70% 的反向协同痛点）**：
  1. **只读不写，不支持 MCAD → ECAD 反向编译**：官方插件全仓零回写 `.eprj3`/`.epcb2`，无法将结构工程师在 SolidWorks/CAD 中已定型的异形阶梯壳体自动反向编译为嘉立创 PCB 的锁定板框、安装孔与原生分区 `HEIGHT` 限高 DRC 规则；
  2. **不修 PCB，不拦截沉板接插件割裂基板废板**：官方插件仅检查“壳体与器件是否撞击”，不检测沉板式器件（如立创 `C5354966` `USB4500-03-0-A`）忘挖板框槽或封装自带 `layerId=11` 边框线与外板框重线导致的孤立 FR4 废板残片，也无法自动切槽修复；
  3. **纯 GUI 人工弹窗，不支持无头 CLI / CI 门禁 / ECO 回写闭环 / MCP 协议**：无法融入自动化脚本、CI 质检与跨模型 Agent 工作流，也无法在结构压薄改版后自动锁死其余器件、局部挪件并重跑嘉立创原生 DRC 复验。

| 能力维度 | 官方 `eext-pcb-enclosure-generator` | KiCad `kicadStepUpMod` | **Shell2Eprj（本项目）** |
|---|---|---|---|
| 目标 EDA 生态 | 嘉立创 EDA 专业版 | 仅 KiCad（需安装重型 FreeCAD） | **嘉立创 EDA 专业版 CLI v4.1.126+ 与 `.eprj3`** |
| **方向 A：SolidWorks / 外部 STEP 外壳 → `.eprj3` 锁定异形板框 + 安装孔 + 原生多区限高 DRC** | ❌ 未覆盖（只读不写） | ⚠️ 仅同步板框，不写嘉立创原生分区 `HEIGHT` DRC | ✅ **核心主力能力（Case 02 6/6 + Case 04 8 顶点双阶梯 9/9 全绿）** |
| **沉板器件防废板检测（区分正常插脚零误报）+ 自动板框挖槽与封装重线降级** | ❌ 未覆盖 | ❌ 未覆盖 | ✅ **核心主力能力（Case 01 5/5 全绿）** |
| **结构改版（ECO）双向闭环回写 PCB + 原生 DRC 复验 + 锁死未授权器件校验** | ❌ 未覆盖 | ❌ 未覆盖 | ✅ **核心主力能力（Case 03 8/8 + Case 04 批量挪件全绿）** |
| **方向 B：`.eprj3` 原生 `SHELL/BOSS` 回写 + 无头双档外壳导出（可承接官方壳作上游）** | ✅ 正向 GUI 造壳主力 | ❌ | ✅ **作为无头 CI/CLI 互补能力提供** |
| **大体积整板 STEP（>8MB）无头突破 `RESULT_TOO_LARGE`** | 浏览器内存模式 | 本地磁盘 | ✅ **Chromium `CompressionStream('gzip')` + 4MB 自动分片（实测 7.41 MB 无损落盘）** |
| **无头 CLI / CI 门禁 / 零依赖 stdio MCP Server / 跨厂商模型实测** | ❌ 需手动点界面+视觉模型 | ❌ 纯 GUI 宏 | ✅ **已实测 27 路跨厂商模型（15 路 3/3 满贯，覆盖 OpenAI/Anthropic/Google/DeepSeek/Meta/NVIDIA/小米/腾讯）+ 离线 3D HTML 交互报告** |

## 二、生态协同工作流

`Shell2Eprj` **不重复造轮子，而是与官方 `eext-pcb-enclosure-generator` 组成完整闭环**：
- **先结构后电路（常见产品化流程）**：SolidWorks / 外部结构壳 `STEP` → `Shell2Eprj import-shell` 自动生成 `.eprj3` 异形板框 + 安装孔 + 原生分区限高 DRC → 电子工程师在嘉立创 EDA 中受限高规则护航布板 → `Shell2Eprj audit-3d` 拦截沉板忘挖槽并一键自动修板框；
- **先电路后结构 / 改版迭代**：用嘉立创官方 `eext-pcb-enclosure-generator` 或 `Shell2Eprj` 生成/调整外壳 `STEP` → 结构压薄或改筋后直接输入 `Shell2Eprj resolve-conflict`，自动定位毫米级撞壳器件，执行改壳开窗或锁死未授权器件局部挪件，并经嘉立创原生 DRC + 三维 B-Rep 复验归零。
