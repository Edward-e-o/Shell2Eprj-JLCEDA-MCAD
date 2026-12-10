# Shell2Eprj 目标验收表（对标赛事 AI 评审与专家评审标准）

#嘉立创EDA AI生态热身赛

| 编号 | 模块 | 验收目标描述 | 量化通过标准（自动化核验） | 当前真机实测状态 |
|---|---|---|---|---|
| **G1** | **MCAD → `.eprj3` 编译** | 输入异形/阶梯壳体 `STEP`，自动提取内腔可用板框、安装孔与低矮区高度阈值，写入 `.eprj3` | 生成图层 11 单条锁定闭合 `Polyline`（误差 `≤ 0.05 mm`）；生成显式多边形 `CONSTRAINT` 区域 + `DEFAULT/NORMAL` `HEIGHT` 规则；重开工程调用原生 `pcb_Drc.check` 准确报出 `Maximum Height` 违例 | ✅ **已通过（Case 02 6/6 全绿）**：提取 6 顶点 L 形板框、3 个 M3 安装孔、`3.5 mm` 低矮区；`format validate` 零新增错；原生 DRC 精准拦截高按键 `SW1`（`566.9 mil > 137.8 mil`）并放行同区 `USB1` |
| **G2** | **三维防废板干涉核验** | 检测“器件 ∩ 外壳”与“沉板器件导致 PCB 基板干涉/孤立废板残片”两类三维 B-Rep 物理碰撞（并防止对正常插脚封装产生假阳性误报） | 精确输出冲突器件位号、干涉/残片体积（`mm³`）与 Z 向侵入量（`mm`）；对真沉板 Type-C 自动生成板框挖槽补丁清零残片，同时对普通四脚插板 Type-C 零误报 | ✅ **已通过（Case 01 5/5 全绿）**：检出真沉板 Type-C `C5354966` 割裂的 `93.604 mm³` 废板残片（同时对插板式 `C2765186` 零误报）；自动切槽并将封装冲突 `layerId=11` 重线迁至文档层，复验基板干涉降为 `0.000 mm³` |
| **G3** | **`.eprj3` → 双档外壳生成** | 从 `.eprj3` 自动生成嘉立创原生 3D 外壳记录及工业级 `build123d` B-Rep 外壳 | ① 原生档：`format validate` 零新增错误，`get3DShellFile` 成功导出上下壳 `STEP/STL`；② 工业档：生成带免螺丝卡扣、蜂窝散热孔、侧开窗及 3D 打印首层反倒角补偿的闭合流形 `STEP/STL`，与整板静态干涉体积 `= 0.000 mm³` | ✅ **已通过（Case 01 5/5 全绿）**：`format validate` 零新增错误，成功导出 2 件原生上下壳 `3DShell_*_T/B.step` & `.stl`；工业增强档经 7.41 MB 完整整板 STEP 闭环复验静态干涉 `= 0.000 mm³` |
| **G4** | **改版冲突闭环（异常场景）** | 器件换高或壳体压薄导致碰撞时，给出可执行的“改壳开窗避让”或“锁死其余器件局部挪件+重跑DRC”修复方案 | 修复后重跑三维求交体积 `= 0.000 mm³`，原生 `pcb_Drc.check` 零新增高度违例，未授权锁定的其余器件坐标保持 `100%` 不变 | ✅ **已通过（Case 03 8/8 全绿）**：分支 A 顶盖开窗清零撞壳（`1 → 0`）；分支 B 仅移动 `SW1` 至高区，未授权器件 `USB1`/`C1` 坐标 `100%` 一致、原生 DRC 高度违例清零、三维干涉 `= 0.000 mm³` |
| **G5** | **多模型厂商兼容矩阵** | 提供零依赖标准 stdio MCP Server、跨模型容错护栏 `model_compat.py` 与 `SKILL.md`，使用同一作品版本与同一组 3 道标准题横向实测多家大模型厂商 | 实测多家不同模型厂商（注明精确模型名、运行命令、输入输出原始日志、原生严格/护栏兼容双指标与诚实失败明细） | ✅ **已通过（27 路全测 · 15 路 3/3 满贯）**：覆盖 **OpenAI (`gpt-6-luna`)、Anthropic (`claude-sonnet-5.5-low`)、Google (`gemini-4-neon` + 19/19 端到端真机案例)、DeepSeek、Meta (`muse-ember-1.1`)、NVIDIA (`nemotron-3.5-lightning` & `super-vl`)、小米 (`mimo-v2.6-flash`)、腾讯混元 (`hy4-flash`)、OpenCode (`big-pickle`)、Our-Free 4 路路由与 Claude Code 协议兼容层** 全部 3/3 (100%) 严格通过；触限/退役/沙箱缺密钥模型均如实记录 |

---

## 三个标准可运行测试案例（仓库内置一键复现）

一键复现命令：
```powershell
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_all_cases.py
```

1. **Case 01（[case01_report.md](tests/cases/case01_sunken_typec/case01_report.md)）**：
   - 输入：`tests/fixtures/sunken_typec_board`（含真实立创沉板式 Type-C `C5354966` 忘挖槽 + 四脚插板式 Type-C `C2765186` 零误报对照 + 高按键 `SW1` + `C1`）；
   - 实测结果：检出 `U1` 废板残片 `93.604 mm³`（`USB1` 零误报）→ 自动挖左板边沉板槽并迁出封装冲突重线，残片降为 `0` → 导出嘉立创原生上下壳（2 件 `STEP/STL`）与工业级卡扣/蜂窝/首层反倒角外壳，7.41 MB 整板复验干涉 `= 0.000 mm³`。
2. **Case 02（[case02_report.md](tests/cases/case02_l_step_shell/case02_report.md)）**：
   - 输入：外部 L 形阶梯外壳 `STEP`（左半区净高 `3.5 mm`，右半区净高 `16.4 mm`，带 3 个 M3 安装孔）+ `tests/fixtures/sensor_board_base`（高按键 `SW1` 误放左区）；
   - 实测结果：自动写入 6 顶点 L 形锁定板框与 `LOW_Z_1 (3.5 mm)` + `Default (50 mm)` 原生高度规则，嘉立创 4.1.126 原生 DRC 精准拦截 `SW1`（`566.9 mil > 137.8 mil`）并放行同区 `USB1`（`128.3 mil`）。
3. **Case 03（[case03_report.md](tests/cases/case03_eco_conflict/case03_report.md)）**：
   - 输入：外壳压缩顶高（分支 A）与阶梯外壳低矮区冲突（分支 B）；
   - 实测结果：分支 A 自动在顶盖生成按键避让窗使撞壳数 `1 → 0`；分支 B 锁死其余器件仅将 `SW1` 从 `(14, 11)` 移至 `(45, 11)`，复验未授权器件坐标 `100%` 一致、原生 DRC 高度违例归零、三维干涉 `= 0.000 mm³`。

详细多模型实测矩阵见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)，三大案例机器汇总见 [tests/cases/all_cases_summary.json](tests/cases/all_cases_summary.json)。
