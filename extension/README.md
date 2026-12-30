# Shell2Eprj 板壳协同编译器（嘉立创 EDA 专业版扩展）

面向嘉立创 EDA 专业版（v4.1+ 桌面客户端）`.eprj3` / `.epro2` 明文工程的 **ECAD–MCAD 双向板壳协同编译与防废板回写插件**。项目全部代码基于 MIT 协议开源，仓库地址：`https://github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD`。

> **使用前必读（架构与兼容性说明）**
> 本扩展采用「嘉立创 EDA 客户端面板 + 本机 Python 几何编译伴侣服务（`http://127.0.0.1:18765`）」架构，需要 **嘉立创 EDA 专业版桌面客户端 v4.1+** 与本机 Python 3.11+ 环境（网页版暂不支持本地 CLI 与本机几何服务）。所有计算与 3D 文件均在本机完成，不上传用户工程数据。

## 核心功能

1. **一键造壳与全量体检（Autopilot）**：直接读取 `.eprj3` / `.epro2` 工程与 3D 高度，一键生成贴形外壳与圆形/沉板双档 STEP/3MF，同步输出紧固件 BOM、离线可剖切 3D HTML 报告、DfAM 工艺门禁与 2026 立创 3D 打印/CNC 估算报价。
2. **增量改版编译与 MCAD 特征锁（WP5 ECO）**：对比 PCB 改版前后 `Add / Move / Delete / Rotate / Height` 五类语义差分，命中 `.brep` 缓存加速热重构，并通过 `shell.lock.json` 保护工程师手工锁定的外壳特征不被覆盖。
3. **撞壳自动自愈（WP6 ECIP）**：检测到高器件或接口与外壳发生 3D 干涉时，按安全白名单动作在 3 轮内确定性归零干涉体积，不静默篡改 PCB 布局，输出可回放 `heal_trace.json`。
4. **接插件插拔与线束包络核验（WP7）**：内置 USB-C、Micro-USB、2.54 排针、JST、5.08 端子、DC5521、XT30/60、侧按开关等 9 类接口模板，自动叠加手指操作柱与线束弯折走廊并在 3D 报告中可视化。
5. **外部外壳反推 PCB 限高 DRC**：导入 SolidWorks 等外部 CAD 设计的阶梯外壳 STEP，自动反推 PCB 板框并将原生限高禁布区写回 `.eprj3`，在嘉立创 EDA 专业版内实时触发原生 DRC 检查。
6. **下单前防废板门禁与带自检 STEP 导出**：拦截高危开关/接口漏导与 3D 覆盖率不足，隔离残缺 STEP 文件，输出红/黄/绿诊断卡。

## 安装与启动步骤（3 步上手）

1. **在嘉立创 EDA 专业版启用外部交互**
   - 打开「设置 → 扩展 → 扩展管理器」，找到 **Shell2Eprj 板壳协同编译器**，勾选 **「允许外部交互」**。
2. **启动本机 Python 几何编译伴侣服务**
   ```powershell
   git clone https://github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD.git
   cd Shell2Eprj-JLCEDA-MCAD
   pip install -e .
   python -m shell2eprj.cli ui --no-open
   ```
   （Windows 用户也可以直接双击仓库根目录的 `启动_Shell2Eprj插件工作台.bat`。）
3. **在编辑器顶部菜单调用**
   - 在嘉立创 EDA 专业版原理图或 PCB 界面，点击顶部菜单栏 **「Shell2Eprj 板壳协同」**，选择「一键造壳与全量体检」「增量改版编译」「撞壳自动自愈」或「外部外壳 STEP 反推板框与限高 DRC」即可打开工作台面板。

## 常见问题

- **提示「未检测到本机 Shell2Eprj 服务（127.0.0.1:18765）」**：请确认已完成上方第 1 步（勾选「允许外部交互」）与第 2 步（本地伴侣服务已启动），然后点击面板中的「重新连接」。
- **与官方「壳作」扩展的区别**：官方 `eext-pcb-enclosure-generator` 侧重只读正向快速生成单版外壳；`Shell2Eprj` 与之互补，聚焦多轮改版后的增量几何编译、特征锁保护、3D 碰撞闭环自愈、插拔包络核验及外部外壳反推 PCB 原生限高 DRC。
- **问题反馈与源码**：请访问 `https://github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD/issues`。
