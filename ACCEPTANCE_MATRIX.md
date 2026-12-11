# Shell2Eprj 目标验收表（对标赛事 AI 评审与专家评审标准）

#嘉立创EDA AI生态热身赛

| 编号 | 模块 | 验收目标描述 | 量化通过标准（自动化核验） | 当前真机实测状态 |
|---|---|---|---|---|
| **G1** | **MCAD → `.eprj3` 编译** | 输入异形/多阶梯壳体 `STEP`，自动提取内腔可用板框、安装孔、多区低矮高度阈值与侧壁开窗，写入 `.eprj3` | 生成图层 11 单条锁定闭合 `Polyline`（误差 `≤ 0.05 mm`）；生成显式多边形 `CONSTRAINT` 区域 + `DEFAULT/NORMAL` 多组 `HEIGHT` 规则；提取侧壁贯穿开窗写入文档层（`layerId=12`）并校验端口偏移；重开工程调用原生 `pcb_Drc.check` 准确报出 `Maximum Height` 违例 | ✅ **已通过（Case 02 6/6 + Case 04 9/9 + Case 06 P0-2 全绿）**：覆盖 6 顶点 L 壳（3×M3、1 限高区）及 **8 顶点双阶梯工业控制盒**（4×M3、`3.5 mm` 与 `6.5 mm` 双独立限高区）；侧壁开窗反推在 Case 01/05 实现 100% 识别（`U19`/`USBC3` 偏差 `0.000 mm`，平移 `1.000 mm` 检出误差 `0.000 mm`，文档层标注 `format validate` 零新增错） |
| **G2** | **三维防废板干涉与覆盖率核验** | 检测“器件 ∩ 外壳”与“沉板器件导致 PCB 基板干涉/孤立废板残片”两类物理碰撞（零误报），并审计缺失 3D 模型/网格漏导器件，未覆盖禁止误报零干涉 | 精确输出冲突器件位号、干涉/残片体积（`mm³`）与 Z 向侵入量（`mm`）；对真沉板 Type-C 自动挖槽清零残片且对普通插板封装零误报；缺失 3D 模型/漏导器件强制分类并阻断零干涉，填写高度补充表后生成 `+0.3 mm` 保守碰撞盒参与核验 | ✅ **已通过（Case 01 5/5 + Case 06 P0-1 全绿）**：Case 01 检出真沉板 Type-C `C5354966` 割裂的 `93.604 mm³` 废板残片（`C2765186` 零误报），切槽后干涉 `0.000 mm³`；Case 06 在 63 器件智能护膝副本精准抓出 3 颗 `no_model` + 2 颗 `mesh_dropped`（5/5 分类全中，`audit_status=INCOMPLETE` 阻断误判），补高度后保守碰撞盒精准检出预埋 `U19` 撞壳 `192.754 mm³` |
| **G3** | **`.eprj3` → 双档外壳生成** | 从 `.eprj3` 自动生成嘉立创原生 3D 外壳记录及工业级 `build123d` B-Rep 外壳 | ① 原生档：`format validate` 零新增错误，`get3DShellFile` 成功导出上下壳 `STEP/STL`；② 工业档：生成带免螺丝卡扣、蜂窝散热孔、侧开窗及 3D 打印首层反倒角补偿的闭合流形 `STEP/STL`，与整板静态干涉体积 `= 0.000 mm³` | ✅ **已通过（Case 01 5/5 全绿）**：`format validate` 零新增错误，成功导出 2 件原生上下壳 `3DShell_*_T/B.step` & `.stl`；工业增强档经 7.41 MB 完整整板 STEP 闭环复验静态干涉 `= 0.000 mm³` |
| **G4** | **改版冲突闭环（异常场景）** | 器件换高或壳体压薄导致碰撞时，给出可执行的“改壳开窗避让”或“锁死其余器件局部/批量挪件+重跑DRC”修复方案 | 修复后重跑三维求交体积 `= 0.000 mm³`，原生 `pcb_Drc.check` 零新增高度违例，未授权锁定的其余器件坐标保持 `100%` 不变 | ✅ **已通过（Case 03 8/8 + Case 04 9/9 全绿）**：Case 03 分支 A 顶盖开窗清零撞壳（`1 → 0`）、分支 B 单件挪移归零；Case 04 批量挪移双区冲突器件 `SW1`/`SW2`（`555.801 → 0.000 mm³`），6 颗未授权合规器件坐标 `100%` 锁死，原生 DRC 高度违例 `2 → 0` |
| **G5** | **多模型厂商兼容矩阵** | 提供标准 stdio MCP Server、跨模型容错护栏 `model_compat.py` 与 `SKILL.md`，使用同一作品版本与同一组公开可复核测试协议横向实测多家大模型厂商 | 实测多家不同模型厂商（附测试协议原文、精确公司名、模型名、测试日期、原始日志、原生严格/护栏兼容双指标） | ✅ **已通过（12 家真实全球基础模型公司全通 · 21/21 有效池 100% 3/3 满贯 + 11 家完成真实 63 器件主板活体 MCP 2/2）**：实测 **OpenAI (`gpt-6-luna`)、Anthropic (`claude-sonnet-5.5-low`)、Google (`gemini-4-neon`)、DeepSeek (`deepseek-v4.1-flash` & `v4-flash[1m]`)、NVIDIA (`nemotron-3.5-lightning` & `super-vl`)、Meta (`muse-ember-1.1`)、Xiaomi 小米 (`mimo-v2.6-flash`)、Tencent 腾讯混元 (`hy4-flash`)、Reflection AI (`beam-contributor` · 5.0s 真板 MCP)、Liquid AI (`lfm-3-1.7b` 1.7B 端侧模型)、Recursive (`flint-v1.1`)、SubQ (`subq-savant-1.4`)** 全部 3/3 (100%) 严格通过，并附完整公开测试协议与日志，详见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md) 与 [docs/VERIFIED_MODELS_ROSTER.md](docs/VERIFIED_MODELS_ROSTER.md) |

---

## 六个标准可运行真机测试案例（46/46 断言全绿 · 一键复现）

一键总验收命令：
```powershell
# 快速复核单元测试与全部落盘报告/3D HTML（< 3 秒）
python tests/run_full_verification.py --fast

# 完整重跑 Case 01-04 全部 28 项真机断言（调用嘉立创 EDA Pro v4.1.126 + build123d）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_full_verification.py
```

1. **Case 01（[case01_report.md](tests/cases/case01_sunken_typec/case01_report.md) · [3D 交互报告](tests/cases/case01_sunken_typec/case01_3d_report.html) · 5/5 通过）**：
   - 输入：`tests/fixtures/sunken_typec_board`（含真实立创沉板式 Type-C `C5354966` 忘挖槽 + 四脚插板式 Type-C `C2765186` 零误报对照 + 高按键 `SW1` + `C1`）；
   - 实测结果：检出 `U1` 废板残片 `93.604 mm³`（`USB1` 零误报）→ 自动挖左板边沉板槽并迁出封装冲突重线，残片降为 `0` → 导出嘉立创原生上下壳（2 件 `STEP/STL`）与工业级卡扣/蜂窝/首层反倒角外壳，7.41 MB 整板复验干涉 `= 0.000 mm³`。
2. **Case 02（[case02_report.md](tests/cases/case02_l_step_shell/case02_report.md) · [3D 交互报告](tests/cases/case02_l_step_shell/case02_3d_report.html) · 6/6 通过）**：
   - 输入：外部 L 形阶梯外壳 `STEP`（左半区净高 `3.5 mm`，右半区净高 `16.4 mm`，带 3 个 M3 安装孔）+ `tests/fixtures/sensor_board_base`（高按键 `SW1` 误放左区）；
   - 实测结果：自动写入 6 顶点 L 形锁定板框与 `LOW_Z_1 (3.5 mm)` + `Default (50 mm)` 原生高度规则，嘉立创 4.1.126 原生 DRC 精准拦截 `SW1`（`566.9 mil > 137.8 mil`）并放行同区 `USB1`（`128.3 mil`）。
3. **Case 03（[case03_report.md](tests/cases/case03_eco_conflict/case03_report.md) · [3D 交互报告](tests/cases/case03_eco_conflict/case03_3d_report.html) · 8/8 通过）**：
   - 输入：外壳压缩顶高（分支 A）与阶梯外壳低矮区冲突（分支 B）；
   - 实测结果：分支 A 自动在顶盖生成按键避让窗使撞壳数 `1 → 0`；分支 B 锁死其余器件仅将 `SW1` 从 `(14, 11)` 移至 `(45, 11)`，复验未授权器件坐标 `100%` 一致、原生 DRC 高度违例归零、三维干涉 `= 0.000 mm³`。
4. **Case 04（[case04_report.md](tests/cases/case04_multistep_industrial/case04_report.md) · [3D 交互报告](tests/cases/case04_multistep_industrial/case04_3d_report.html) · 9/9 通过）**：
   - 输入：8 顶点 T 型双阶梯工业控制盒 `STEP`（4 个 M3 安装孔 + 左前 `LOW_Z_1 = 3.5 mm` 电池压顶区 + 右前 `LOW_Z_2 = 6.5 mm` 散热筋压顶区）+ 8 颗真实立创器件板 `tests/fixtures/industrial_controller_board`（`SW1`、`SW2` 误入双低矮区，`USB1` 与 `C1..C5` 合规）；
   - 实测结果：一次提取全部 8 顶点板框、4 个 M3 孔与 2 个独立限高区；原生 DRC 精准同时拦截 `['SW1', 'SW2']` 并放行其余 6 颗合规器件；批量 ECO 挪件锁死 6 颗未授权器件（坐标 `100%` 不变），将 `SW1`/`SW2` 迁至中央 `18.1 mm` 高净空区 `(31.0, 45.5)` / `(46.0, 45.5)`，复验三维干涉 `555.801 → 0.000 mm³`、原生 DRC 高度违例 `2 → 0`。
5. **Case 05（真实量产板实战 · [case05_knee_brace_report.md](tests/cases/case05_smart_knee_brace/case05_knee_brace_report.md) · [3D 交互报告](tests/cases/case05_smart_knee_brace/case05_knee_brace_3d_report.html) · [对比渲染图](tests/cases/case05_smart_knee_brace/case05_knee_brace_showcase.png) · 8/8 通过）**：
   - 输入：用户真实大创产品板 **智能护膝 V11（`KNEE-C3 V11` · 63 颗真实器件 · 1046 条真实铜线 · 15.8 MB `.epro2`）**；
   - 实测结果：无损 `.epro2 → .eprj3` 并经 Gzip+分片导出 **29.6 MB** 完整 3D STEP（63/63 全映射、0 基板误报）；自动捕获常规紧贴外壳触发的 3 处真实撞壳（`U22` ESP32-C3 蓝牙天线顶伸 `+7.28 mm`、`U19` 拨动开关高 `6.90 mm` 左伸 `0.30 mm`、`USBC3` 左伸 `0.73 mm`，干涉 `30.508 mm³`）；非破坏性升级生成外扩天线护舱 + 侧开窗 + 卡扣蜂窝 3D 打印外壳（63 器件全量复验 `0.000 mm³`），并同步写入嘉立创原生双壳导出 2 件 `.step` + 2 件 `.stl`，1046 条原铜线原生 DRC 零回归错误。
6. **Case 06（Opus 5.5 P0-1 覆盖率红线 + P0-2 侧壁开窗反推 · [case06_report.md](tests/cases/case06_coverage_openings/case06_report.md) · [3D 交互报告](tests/cases/case06_coverage_openings/case06_3d_report.html) · 10/10 通过）**：
   - 输入：智能护膝 V11 副本（人为移除 3 颗器件 3D 模型 `C35/C36/U22` 并标记 2 颗纯网格漏导 `U19/USBC3`）+ Case 01 / Case 05 外壳 STEP；
   - 实测结果：① 5/5 漏件精准分类（3 `no_model` + 2 `mesh_dropped`），强制阻断零干涉判定（`audit_status=INCOMPLETE`）并写出预填封装尺寸的 `height_override.template.json`；补高度后保守碰撞盒（封装外形 `+0.3 mm` 余量）精准检出预埋 `U19` 18 mm 撞壳（`192.754 mm³`）；② Case 01 / Case 05 侧壁 USB/开关开窗 100% 识别（`U19`/`USBC3` 偏差 `0.000 mm`），人为平移 `USBC3` `+1.000 mm` 检出偏移增量 `1.000 mm`（误差 `0.000 mm ≤ 0.05 mm`），文档层（`layerId=12`）开窗标注经 `lceda-pro format validate` 零新增格式错。

一页式总验收表见 [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html)，详细多模型实测矩阵与公开测试协议见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)，Opus 5.5 独立终期评审记录见 [docs/OPUS55_REVIEW_20261211.md](docs/OPUS55_REVIEW_20261211.md)。
