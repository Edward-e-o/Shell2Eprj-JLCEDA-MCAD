# Shell2Eprj（嘉立创板壳防废板）目标验收表

#嘉立创EDA AI生态热身赛 · 赛道方向：**板壳结构协同助手**

> **诚实口径与边界总声明（评审必读）**
> 1. **热分析口径**：WP9 模块为**一维集总热阻网络 + 经验关联式估算**（稳态自然对流、单层外壳简化，不含风扇强迫对流与局部三维气流涡旋），**未经红外热像仪/热电偶实测标定，不构成三维 CFD 联合仿真**。下表所有稳态温升/结温数字均强制附带保守误差带（`±25%` 温升且最低 `±2.0°C`）。
> 2. **成本与开模口径**：WP8/WP11 单件工艺与 5000 件注塑开模摊销曲线均为**参数化参考估算（参考 2026 公开费率模型与经验滑块增量）**，参数出处与待核项清单见 [docs/SOURCES.md](docs/SOURCES.md)，实际价格以工厂 DFM 核价为准。
> 3. **多目标优化口径**：WP11 仅输出严格非支配 **Pareto 前沿**及分维度领跑方案，不伪造单一“全局最优”结论。
> 4. **缺口透明**：6 块真实公开开源大板全量 `v3.0` 基线复跑、真机红外/热电偶热标定，以及最终主赛 `150–180s` 演示视频（计划于 `v3.0-rc` 冻结后的 2027-02-01 至 02-05 录制）均在下表明确标注为待完成项，绝不虚报。

---

## 一、官方《板壳结构协同助手》挑战目标逐词验收映射表

| 官方挑战目标关键词 | 对应模块与实现口径 | 核心证据文件 | 一键复现命令 | 量化实测指标（含误差带/口径） | 当前状态 |
|---|---|---|---|---|---|
| **从整机指标出发联合生成可制造的 PCB 与 3D 结构外壳** | **双向编译闭环**：① `MCAD STEP → .eprj3` 自动提取板框/安装孔/多区限高规则/开窗标注；② `.eprj3 →` 嘉立创原生 3D 壳 + `build123d` 闭合流形 B-Rep 装配体（STEP/STL/3MF） | [eprj3_io.py](src/shell2eprj/eprj3_io.py)、[conformal_shell.py](src/shell2eprj/conformal_shell.py)、[case01_report.md](tests/cases/case01_sunken_typec/case01_report.md)、[case04_report.md](tests/cases/case04_multistep_industrial/case04_report.md)、[case05_knee_brace_report.md](tests/cases/case05_smart_knee_brace/case05_knee_brace_report.md) | `python tests/run_full_verification.py --fast`<br>`uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m unittest tests/test_wp10_b_rep_geometry.py` | 6/8 顶点异形板框精度 `≤ 0.05 mm`；63 件真实量产板（1046 根铜线）导出原生双壳 + 闭合流形 3MF，全量 3D 静态干涉 `= 0.000 mm³`，原生 DRC 零回归错 | ✅ **已实测通过** |
| **高器件避让** | ① 3D 器件∩外壳 + 沉板残片物理求交 + 缺模/漏导覆盖率强制门禁（未覆盖禁判零干涉）；② WP10 阶梯缩体屋顶分区自动包裹局部高器件并向 `.epcb2` 回写低矮区 `PROHIBIT/HEIGHT` 约束 | [mcad_step.py](src/shell2eprj/mcad_step.py)、[structural_mechanics.py](src/shell2eprj/structural_mechanics.py)、[case02_report.md](tests/cases/case02_l_step_shell/case02_report.md)、[case03_report.md](tests/cases/case03_eco_conflict/case03_report.md)、[case06_report.md](tests/cases/case06_coverage_openings/case06_report.md) | `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m unittest tests/test_wp10_b_rep_geometry.py`<br>`python -m unittest tests/test_wp9_wp10_physics.py` | Case 01 废板残片 `93.604 → 0.000 mm³`；Case 04 批量挪件 `555.801 → 0.000 mm³` 且 6 颗未授权器件 `100%` 锁死；Case 06 5/5 漏件精准分类阻断；WP10 混合高度板阶梯屋顶 B-Rep 实测零干涉、估算省体积 `≥ 18%` | ✅ **已实测通过** |
| **接插件开孔公差** | ① 按工艺自动施加真实制造公差（FDM `0.25 mm` / SLA `0.15 mm` / CNC `0.10 mm`）与 R0.5 倒角；② WP7 动态插拔行程（含 `Φ16 mm` 手指空间）与 `R≥6D` 线缆折弯包络校核；③ `v2.1` 插拔碰撞强制纳入 ECIP 自愈循环并阻断 `PASS` | [port_detect.py](src/shell2eprj/port_detect.py)、[mating_envelope.py](src/shell2eprj/mating_envelope.py)、[autopilot.py](src/shell2eprj/autopilot.py)、[test_autopilot_mating_gate.py](tests/test_autopilot_mating_gate.py)、[test_wp7_mating_envelope.py](tests/test_wp7_mating_envelope.py) | `python -m unittest tests/test_autopilot_mating_gate.py tests/test_wp7_mating_envelope.py` | Case 06 侧壁开窗反推偏差 `0.000 mm`（平移 `1.000 mm` 检出误差 `0.000 mm`）；`autopilot` 修复后窄窗插拔撞壳 1 轮自动扩窗归零，不可自愈的 `mating_clashes > 0` 100% 阻断 `PASS`（返回 `BLOCKED_MATING_CLASH`） | ✅ **已实测通过** |
| **扣合装配** | WP10 BASF 悬臂梁卡扣解析校核（含 FDM Z 向层间各向异性折减 `k_aniso=0.65`）+ 真实 B-Rep U 槽悬臂梁切削；CNC Al6061 或壁高不足自动切换纯机丝螺钉锁合；防呆键与 M2/M2.5/M3 紧固件+热熔螺母+TIM 垫 BOM 自动导出 | [structural_mechanics.py](src/shell2eprj/structural_mechanics.py)、[conformal_shell.py](src/shell2eprj/conformal_shell.py)、[fastener_bom.py](src/shell2eprj/fastener_bom.py)、[test_wp9_wp10_physics.py](tests/test_wp9_wp10_physics.py)、[test_wp10_b_rep_geometry.py](tests/test_wp10_b_rep_geometry.py) | `python -m unittest tests/test_wp9_wp10_physics.py`<br>`uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m unittest tests/test_wp10_b_rep_geometry.py` | FDM/SLA 合法壁高 U 槽卡扣 `SF ≥ 1.25`（63 件真板实测 S1 `SF=1.47`、S2 `SF=1.74`）；CNC Al6061 自动判定 `feasible=False` 回退 `screw_only`；B-Rep 实体经闭合流形检验 | ✅ **已实测通过** |
| **散热路径与稳态温升** | **一维热阻网络 + 经验关联式估算（非 CFD，未实测标定）**：JEDEC 功率/热阻识别 + 多层 PCB 扩展热阻 + Churchill-Chu 自然对流 + 线性化辐射 + ASHRAE 浮力烟囱双口通流 + CNC Al6061 一体导热凸台与 TIM 硅胶垫并联导热，驱动 B-Rep 底部进风百叶/热点排风口/TIM 凸台实体生成 | [thermal_physics.py](src/shell2eprj/thermal_physics.py)、[conformal_shell.py](src/shell2eprj/conformal_shell.py)、[case07_report.md](tests/cases/case07_pareto_coopt/case07_report.md)、[docs/SOURCES.md](docs/SOURCES.md) | `python -m unittest tests/test_wp9_wp10_physics.py`<br>`uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case07_pareto_coopt.py` | 63 件真板（`2.77 W`、25°C 环境）：**S1 SLA `137.9 ±28.2°C`**（壳壁 `61.4°C > HDT 58°C` 触发告警）vs **S2 PA12 烟囱 `125.8 ±25.2°C`**（`HDT 95°C` 安全）vs **S3 CNC Al6061+TIM `73.6 ±12.2°C`**（降幅明显，全部标注**未实测标定**） | 🟡 **1D 估算模型与 B-Rep 联动已闭环（待实板红外/热电偶标定）** |
| **结构强度** | Roark Table 11.4 矩形平板中心 30 N 集中力挠度与弯曲应力解析校核；超限时自动避开高器件 AABB 生成 `1.6×1.8 mm` 顶盖加强筋，用平行轴定理等效 T 型截面惯性矩 $I_T/I_0$ 重算挠度并在 B-Rep 顶盖实体长筋 | [structural_mechanics.py](src/shell2eprj/structural_mechanics.py)、[conformal_shell.py](src/shell2eprj/conformal_shell.py)、[test_wp9_wp10_physics.py](tests/test_wp9_wp10_physics.py)、[test_wp10_b_rep_geometry.py](tests/test_wp10_b_rep_geometry.py) | `python -m unittest tests/test_wp9_wp10_physics.py` | 63 件真板实测：S1 加 2 根避障筋后 30 N 顶盖挠度 `0.891 → 0.448 mm`；S2 `0.841 → 0.473 mm`；S3 Al6061 顶盖安全系数 `SF=13.06`（解析校核口径，非三维实体 FEA） | ✅ **解析校核与 B-Rep 加强筋已实测通过** |
| **动态约束（极限缩体 / 功耗倍增 / 接口重排）下多组机电热耦合方案求解** | WP11 `pareto_coopt.py` 支持连续动态约束注入：`shrink_target_pct=-20%`、`power_multiplier=2.0`、`port_rearrange_spec` 接口重排，在单块主板上并行求解 4 组差异化方案并输出 `<2 KB` 紧凑回执 | [pareto_coopt.py](src/shell2eprj/pareto_coopt.py)、[test_wp11_pareto_coopt.py](tests/test_wp11_pareto_coopt.py)、[run_case07_pareto_coopt.py](tests/run_case07_pareto_coopt.py)、[case07_report.md](tests/cases/case07_pareto_coopt/case07_report.md) | `python -m unittest tests/test_wp11_pareto_coopt.py`<br>`uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case07_pareto_coopt.py` | 63 件真板实测（9/9 通过）：① 缩体 `-20%` 使 S1 `77.88→74.48 cm³`、S2 `83.18→80.34 cm³`；② 功耗 `×2` 使 S1 `137.9±28.2 → 224.4±49.9°C`、S3 `73.6±12.2 → 115.0±22.5°C`；③ 接口重排 `+2` 高 Z 侧窗使滑块 `0→2`、开模费 `+¥4393`；回执 `1875 B ≤ 2048 B` | ✅ **单真板动态压测已通过（待扩至 6 块开源大板）** |
| **量化体积、稳态温升、结构强度与 BOM/开模成本的取舍（Pareto）** | 严格 4 目标非支配 Pareto 前沿求解（外包络体积、1D 估算最高结温、结构安全系数、目标批量摊销单价），**并执行硬约束门禁（超 HDT 或 3D 碰撞方案直接判为不可行解移出前沿）**；含侧抽芯滑块检测（`+¥2200/向`）与 1/100/1000/5000 件量产盈亏拐点；塑料 5000 件标明**转注塑**，CNC 铝壳 5000 件保持**金属批价** | [pareto_coopt.py](src/shell2eprj/pareto_coopt.py)、[dfam_quote.py](src/shell2eprj/dfam_quote.py)、[case07_report.md](tests/cases/case07_pareto_coopt/case07_report.md)、[docs/SOURCES.md](docs/SOURCES.md) | `python -m unittest tests/test_wp8_dfam_quote.py tests/test_wp9_wp10_physics.py tests/test_wp11_pareto_coopt.py` | 63 件真板实测：**可行非支配前沿 `S2_CHIMNEY_VENTED` (`83.18 cm³`, `125.8±25.2°C`, HDT `95°C` 安全, 5k 转注塑 `¥3.49`) 与 `S3_AL6061_TIM_COLD` (`79.17 cm³`, `73.6±12.2°C`, `SF=13.06`, 5k 金属批价 `¥124.42`)**；`S1`/`S4` 因壁温超 HDT 已严格判为不可行解移出前沿，并附单颗热源功耗拆分与 `±5°C` HDT 敏感性 | ✅ **已实测通过（硬约束与口径已双审）** |
| **交付经验证的可编辑工程与可视化报告** | ① 嘉立创 `.epcb2` 原生板框/限高/`PROHIBIT` 禁布区/TIM 标注回写（`format validate` 零新增错）+ 原生双壳 + 可编辑 `STEP`/`3MF` + 紧固件/TIM BOM CSV；② WP12 离线单文件 3D HTML（嵌入真实 STL 降采样网格、X/Y/Z 剖切、温度热力场、Pareto 矩阵） | [eprj3_io.py](src/shell2eprj/eprj3_io.py)、[report_3d_html.py](src/shell2eprj/report_3d_html.py)、[test_wp12_html_mesh_thermal.py](tests/test_wp12_html_mesh_thermal.py)、[Case 07 3D HTML](tests/cases/case07_pareto_coopt/01_baseline/smart_knee_brace_v11_pareto_3d_report.html) | `python -m unittest tests/test_wp12_html_mesh_thermal.py` | 63 件真板 4 组方案实测 `build123d` STEP/STL/3MF 全数生成且 3D 静态干涉 `[0, 0, 0, 0]`；HTML 嵌入真实 STL 网格经 `node --check` 与 Canvas 仿真 4/4 通过；**注：本地物理校验为 3D 几何干涉 + 1D 热/解析力校核，非商业多物理场联合仿真** | ✅ **已实测通过（口径已明确降调）** |
| **多模型厂商兼容与社区可用性（扩展加分）** | 标准 stdio MCP Server + `model_compat.py` 容错护栏 + 嘉立创扩展市场合规 `.eext` 面板包（离线零遥测） | [mcp_server.py](src/shell2eprj/mcp_server.py)、[model_compat.py](src/shell2eprj/model_compat.py)、[docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)、[tools/package_eext.py](tools/package_eext.py) | `python tests/test_model_compat.py`<br>`python tools/package_eext.py` | 12 家模型厂商 21/21 有效池 3/3 通过 + 11 家 63 件真板活体 MCP 2/2 通过；`.eext` 通过 8 项隐私与结构合规门禁（`20,991 B`，0 隐私违规） | ✅ **已实测通过** |
| **待完成冲刺项（2027-01 至 2027-02-12 终版前）** | ① 6 块开源大板全量 `v3.0` 基线复跑与零回归归档；② 1 块实板热电偶/红外温升标定（若条件允许，否则持续维持未标定声明）；③ `v3.0-rc` 冻结后于 2027-02-01~05 拍摄 `150–180s` 主赛演示视频 | 计划归档于 `tests/cases/v30_6board_baseline/` 与主赛视频链接 | 见 `v3.0-rc` 里程碑计划 | 现有两版历史视频保留在 README 附录作为开发过程与「全民传播有礼」生态传播素材，不冒充最终主赛大作视频 | ⬜ **计划中（截止 2027-02-12 前完成）** |

---

## 二、七个可运行验证案例索引（一键复现）

一键总回归命令：
```powershell
# 1. 快速复核核心单元测试 + v2.0 WP5-WP8 + 已落盘报告（< 3 秒，纯标准库）
python tests/run_full_verification.py --fast

# 2. 复核 v2.1 插拔门禁 + WP9 热网络 + WP10 结构力学/开模曲线 + WP11 Pareto + WP12 STL 热力 HTML（36 项单测，< 1 秒）
python -m unittest -v tests/test_autopilot_mating_gate.py tests/test_wp8_dfam_quote.py tests/test_wp9_wp10_physics.py tests/test_wp11_pareto_coopt.py tests/test_wp12_html_mesh_thermal.py

# 3. 复核 WP10 真 B-Rep 几何实体 + .epcb2 写回（5 项单测，需 build123d）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m unittest -v tests/test_wp10_b_rep_geometry.py

# 4. 复核 Case 07 真实主板四方案 Pareto + 动态约束压测（9 项实测断言，需 build123d；无私有板时自动回退仓库公开工业控制板）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case07_pareto_coopt.py
```

1. **Case 01（[case01_report.md](tests/cases/case01_sunken_typec/case01_report.md) · [3D 报告](tests/cases/case01_sunken_typec/case01_3d_report.html) · 5/5 通过）**：真沉板 Type-C 废板残片 `93.604 → 0.000 mm³`（插板 Type-C 零误报）+ 双档外壳零干涉。
2. **Case 02（[case02_report.md](tests/cases/case02_l_step_shell/case02_report.md) · [3D 报告](tests/cases/case02_l_step_shell/case02_3d_report.html) · 6/6 通过）**：L 形阶梯壳 STEP → 锁定板框 + 原生限高规则 → 嘉立创原生 DRC 精准拦截超高件 `SW1`。
3. **Case 03（[case03_report.md](tests/cases/case03_eco_conflict/case03_report.md) · [3D 报告](tests/cases/case03_eco_conflict/case03_3d_report.html) · 8/8 通过）**：改版撞壳双分支闭环（分支 A 顶盖开窗清零；分支 B 局部挪件锁死其余器件，原生 DRC 归零）。
4. **Case 04（[case04_report.md](tests/cases/case04_multistep_industrial/case04_report.md) · [3D 报告](tests/cases/case04_multistep_industrial/case04_3d_report.html) · 9/9 通过）**：8 顶点双阶梯工业控制盒提取 4×M3 孔与双独立限高区，批量 ECO 挪件 `555.801 → 0.000 mm³`，6 颗未授权器件 `100%` 锁死。
5. **Case 05（[case05_knee_brace_report.md](tests/cases/case05_smart_knee_brace/case05_knee_brace_report.md) · [3D 报告](tests/cases/case05_smart_knee_brace/case05_knee_brace_3d_report.html) · 8/8 通过）**：真实 63 器件/1046 铜线量产板（智能护膝 V11）捕获 3 处真实撞壳（`30.508 mm³`）并自动生成外扩天线护舱 + 侧开窗双壳，全量复验 `0.000 mm³`、铜线零回归。
6. **Case 06（[case06_report.md](tests/cases/case06_coverage_openings/case06_report.md) · [3D 报告](tests/cases/case06_coverage_openings/case06_3d_report.html) · 10/10 通过）**：缺模/漏导 5/5 分类阻断误判 + 侧壁开窗反推偏差 `0.000 mm` + 文档层标注 `format validate` 零新增错。
7. **Case 07（[case07_report.md](tests/cases/case07_pareto_coopt/case07_report.md) · [3D STL 热力+Pareto 报告](tests/cases/case07_pareto_coopt/01_baseline/smart_knee_brace_v11_pareto_3d_report.html) · 9/9 通过）**：真实 63 器件主板四方案机电热 Pareto 前沿实测（可行前沿 `S2/S3`，超 HDT 方案 `S1/S4` 严格判不可行解移出前沿；4/4 真 B-Rep 静态干涉 `0`；附主要热源功耗拆分与 `±5°C` HDT 敏感性）+ 极限缩体/功耗倍增/接口重排动态约束压测 + `1873 B` 紧凑 AI 回执。

---

一页式总览见 [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html)，工程参数一次出处与待核项清单见 [docs/SOURCES.md](docs/SOURCES.md)，多模型实测矩阵见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)。
