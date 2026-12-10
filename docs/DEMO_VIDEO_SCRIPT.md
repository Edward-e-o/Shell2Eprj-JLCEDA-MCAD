# Shell2Eprj 赛事演示视频分镜脚本（3 分 30 秒黄金冲奖版）

#嘉立创EDA AI生态热身赛

> **录屏核心策略**：评委前 30 秒决定打分档位。全程**少念 PPT、多看真机实操**：用嘉立创 EDA 专业版 `v4.1.126` 界面 + 终端一键执行 + 离线 3D HTML 碰撞对比画面，展示「正常主流程 + 异常/改版自愈闭环 + 与官方正向造壳插件的清晰互补」。

---

## 分镜一（0:00 – 0:35）：痛点破题与生态互补定位
- **画面**：
  1. 分屏左侧展示 SolidWorks 2025 异形双阶梯控制盒壳体，右侧展示嘉立创 EDA 专业版工程；
  2. 弹出对比表（[COMPETITOR_DIFFERENTIATION.md](COMPETITOR_DIFFERENTIATION.md)）：标亮「官方 `eext-pcb-enclosure-generator` = 正向 PCB→外壳 GUI 造壳」与「`Shell2Eprj` = 反向 MCAD STEP→`.eprj3` 编译 + 沉板防废板自愈 + 改版回写 PCB 闭环」。
- **旁白要点**：
  > “嘉立创官方已经做出了很棒的正向造壳插件。但工程里 70% 的返工在反方向：结构先在 SolidWorks 定好了异形阶梯壳，或者沉板 Type-C 忘挖板框槽、改版压薄外壳顶坏器件。`Shell2Eprj` 不重复造轮子，专门补齐官方未覆盖的 **MCAD 反向约束编译、沉板防废板自愈与 ECO 回写闭环**。”

---

## 分镜二（0:35 – 1:35）：核心杀手锏 — 8 顶点双阶梯工业壳反推 `.eprj3` + 双区原生限高 DRC + 批量自愈（Case 04）
- **实操命令**：
  ```powershell
  uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case04.py
  ```
- **画面切换**：
  1. 终端展示自动从 STEP 提取 **8 顶点 T 型板框、4 个 M3 安装孔、双级低矮限高区（左前 `3.5 mm` 电池压顶区 + 右前 `6.5 mm` 散热筋压顶区）**；
  2. 打开生成后的 `case04_work.eprj3`（或展示终端原生 DRC 日志）：嘉立创 4.1.126 原生 DRC 精准同时拦截 `SW1`（违反 `3.5 mm`）与 `SW2`（违反 `6.5 mm`），同时放行同在 `3.5 mm` 区的 `3.26 mm` `USB1` 及全部 5 颗贴片电容；
  3. 双击打开 [case04_3d_report.html](../tests/cases/case04_multistep_industrial/case04_3d_report.html)，鼠标旋转 3D 画面：**左侧两块不同高度的橙色限高屋顶下，`SW1` 与 `SW2` 闪烁标红** → 点击右上角**「修复后」**：锁死其余 6 颗合规器件纹丝不动，仅把 `SW1`/`SW2` 移入中央 `18.1 mm` 高净空区，三维干涉瞬间归零 `0.000 mm³`，原生 DRC 高度违例 `2 → 0`！

---

## 分镜三（1:35 – 2:25）：硬核防废板 — 沉板 Type-C 自动挖槽与正常插脚零误报对照（Case 01）
- **实操命令**：
  ```powershell
  uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_all_cases.py
  ```
- **画面切换**：
  1. 展示同一块板上同时放了真沉板式 Type-C `C5354966`（`U1`，忘挖槽）和普通四脚插板 Type-C `C2765186`（`USB1`）；
  2. 说明底层攻关：通过 `CompressionStream('gzip')` + 自动分片突破嘉立创 CLI 8 MB (`RESULT_TOO_LARGE`) 返回墙，无损导出 `7.41 MB` 完整整板 STEP；
  3. 双击打开 [case01_3d_report.html](../tests/cases/case01_sunken_typec/case01_3d_report.html)：
     - **修复前**：精准抓出 `U1` 割裂的 `93.604 mm³` 废板残片，而普通插板 `USB1` 绿灯零误报；
     - **修复后**：左板边自动切出 9 顶点沉板槽并将封装内冲突的 `layerId=11` 重线安全迁至文档层（`layerId=12`），残片清零，同时导出 2 件嘉立创原生上下壳 `STEP/STL` + 工业级卡扣/蜂窝/首层反倒角外壳（干涉 `0.000 mm³`）。

---

## 分镜四（2:25 – 3:05）：真实产品板【智能护膝 V11 · 63 器件】插件窗口一键改造与实体打印展示（Case 05）
- **实操演示**：
  1. 双击 **`启动_Shell2Eprj插件工作台.bat`**（或在嘉立创 EDA 专业版顶部菜单点击 **「Shell2Eprj 机电闭环」** 弹出原生 `.eext` 内嵌插件窗口），无需敲命令；
  2. 直接选入真实 63 器件产品板 `smart_knee_brace_v11.epro2`（自动无损转 `.eprj3` 副本，1046 条原铜线零改动）→ 通过 Gzip+分片突破 8 MB 墙导出 **29.6 MB** 整板 STEP；
  3. 打开 [case05_knee_brace_3d_report.html](../tests/cases/case05_smart_knee_brace/case05_knee_brace_3d_report.html) 与对比图 [case05_knee_brace_showcase.png](../tests/cases/case05_smart_knee_brace/case05_knee_brace_showcase.png)：展示普通板框壳触发 **`U22` ESP32-C3 蓝牙天线外伸 `+7.28 mm` 撞顶壁、`U19` 拨动开关（`6.90 mm`）撞顶+左壁、`USBC3` 撞左壁（`30.508 mm³`）** → 一键升级为自动外扩塑胶天线护舱 + 侧开窗 + 卡扣蜂窝 3D 打印外壳，63 器件碰撞归零 **`0.000 mm³`**，并同步导出嘉立创原生上下壳 `STEP/STL`！
  4. 若已用本机拓竹 3D 打印机打印外壳：插入 5 秒实物卡扣合壳实拍镜头（极强加分项！）。

---

## 分镜五（3:05 – 3:35）：确定性内核 + 每个 AI 都能调用的真板 MCP 实测矩阵收尾
- **画面**：
  - 展示插件工作台「5. 每个 AI 都能调用」标签页与 [MULTI_MODEL_COMPATIBILITY.md](MULTI_MODEL_COMPATIBILITY.md) 实测表：**OpenAI (`gpt-6-luna`)、Anthropic (`claude-sonnet-5.5-low`)、Google (`gemini-4-neon`)、DeepSeek、NVIDIA (`nemotron-3.5`)、Meta (`muse-ember-1.1`)、小米 (`mimo-v2.6-flash`)、腾讯混元 (`hy4-flash`) 共 8 家真实模型厂商全通**（另兼容 OpenRouter / Kilo Code 等聚合路由），并已直接在真实智能护膝 V11 63 器件主板上通过真实 MCP Server 实测跑通。
- **收尾旁白**：
  > “确定性几何引擎保底零幻觉，独立中文插件窗口 + 嘉立创原生 `.eext` 菜单让硬件工程师零门槛鼠标操作，零依赖 MCP + `model_compat` 容错护栏让全球主流 AI 都能稳妥调度，全部 5 大工程案例（36/36 真机断言）与多模型日志全部一键可复现。欢迎体验 `Shell2Eprj`！”
