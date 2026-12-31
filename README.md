# Shell2Eprj：嘉立创板壳防废板

MIT License · Python 3.11+ · 当前版本 `v5.0-rc` · 仓库 `Edward-e-o/Shell2Eprj-JLCEDA-MCAD`

#嘉立创EDA AI生态热身赛 · 赛道：**工具生态赛道** · 方向：**板壳结构协同助手**

> **30 秒三灯零安装体检（v5.0 首选入口）**：直接用浏览器打开仓内单文件 **[docs/index.html](docs/index.html)**（`469 KB`），拖入本地嘉立创 `.epcb2` 或切换 6 块开源真板，**一键切换「3D 打印外壳 / 嘉立创 FR4 夹心板 / 标准铝型材」与「装壳 / 裸板散热」**，立刻看到红/黄/绿三灯结论（**装得进吗 / 会发烫吗 / 能下单吗**）、具体修改坐标并下载外壳 STL。

> **诚实边界声明**：本项目是面向嘉立创 EDA 专业版 `.eprj3`/`.epcb2` 的**开源板壳协同与验证工具原型**，编译机、电、热、结构约束与可制造 PCB 布局骨架（板框、M3 安装孔、`PROHIBIT` 禁布区、限高规则、接插件开窗、TIM 散热区、**原生 `VIA` 导热过孔阵列与双面 `POUR` 散热铺铜**，以及 **v5.0 FR4 夹心板/铝型材挡板 `.epcb2` 与表层阻焊开窗加锡写回**），不做铜线自动布线，也不生成原理图；全部生成与写回的 `.epcb2` 均经嘉立创官方 `lceda-pro format validate` 实测 0 新增错。物理求解用于**工程趋势排序与早期风险定位**：快速层（WP9/WP10/WP14）预留 `±25%` 工程余量并支持 `calibrate` 实测导入收窄至 `≤10%`；三维有限元（WP15/WP16/WP19）与 2.5D 铜皮有限体积法（WP22）已通过 **8 项经典解析解与相关性 V&V 验证**（平壁导热 `2.06e-13°C`、MMS 收敛阶 `p=2.0014`、悬臂梁 `1.22%`、6 板 1D/3D 排序 Kendall `τ=0.8039`、2.5D 铜皮直线电阻误差 `0.00087%`、IPC-2152 载流反演 `0.07%`），属三维固体传热与 2.5D 直流电热模型，不替代三维 CFD 流体仿真或物理热电偶实测。全部成本与省模金额均为**参数化模型参考估算**，来源与外置覆盖项见 [docs/SOURCES.md](docs/SOURCES.md)、[config/alu_profiles.json](config/alu_profiles.json)、[config/materials_override.json](config/materials_override.json) 与 [config/pricing_override.json](config/pricing_override.json)。

`Shell2Eprj` 与嘉立创官方正向造壳扩展 `eext-pcb-enclosure-generator`（“壳作”）及上游 AI 画板工具（`easyeda-agent` / `jlcmcp` / 官方 `lceda-pro` CLI）互补协作，围绕统一的 **`check()` 单入口三灯体检** 提供 **三形态统一编译（3D 打印壳 / FR4 免费夹心板 `.epcb2` / 铝型材卡槽 + PCB 面板 `.epcb2`）**、**`.epcb2` 2.5D 铜皮直流压降与焦耳热检查 + 非破坏阻焊开窗加锡**、**零 `build123d` Lite 水密外壳内核**、**`shell-intent.v1` + SARIF 2.1.0 + `action.yml` + `jlc_order.zip` 下单包**、**NSGA-II 与滑块降本**、**3D Hex8 FEM（V1–V8 全通）** 及 **ECO 改版叠影 Diff**。

![Shell2Eprj v2.0 实测总览](docs/screenshots/v20_compiler_overview.png)

## 30 秒快速上手

```powershell
# [v5.0 首选] 0. 单入口一键三灯体检（只传板路径，零必填参数，支持 3 形态与裸板散热切换）
python -m shell2eprj.cli check --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3
python -m shell2eprj.cli check --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --shell-form fr4_sandwich --bare-board

# [v5.0] 1. 三形态统一编译（输出可编辑 FR4 上下夹心板 .epcb2 或铝型材前后 PCB 面板 .epcb2，实测 lceda-pro format validate 0 错）
python -m shell2eprj.cli shell-form --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --form fr4_sandwich --out-dir out_fr4
python -m shell2eprj.cli shell-form --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --form alu_extrusion --out-dir out_alu

# [v5.0] 2. 原生 .epcb2 2.5D 铜皮压降与焦耳热检查（加 --apply-soldermask-fix 可非破坏写回表层阻焊开窗，不改铜线）
python -m shell2eprj.cli copper-check --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --copper-oz 1.0

# [v4.1] 3. 生态下游一键门禁：零 build123d 输出 OASIS SARIF 2.1.0 + 嘉立创制造下单包 jlc_order.zip + WebGL 预览
python -m shell2eprj.cli ci-gate --project tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --out-dir out_ci --process cnc

# [v4.1/v5.0] 4. 多物理场 8 项经典解析解 V&V 基准自证（V1–V6 3D FEM + V7–V8 铜皮 FVM / IPC-2152，生成 docs/FEM_VV_REPORT.md）
python -m shell2eprj.cli fem-vv --report docs/FEM_VV_REPORT.md

# [v4.0] 5. 一键离线复现 6 块开源真板（813 器件）全量基准（NSGA-II + 6/6 滑块降本 + 3D FEM + 网格收敛，无需外网/私有板）
python tests/run_v40_6boards_offline_benchmark.py

# 6. 全量快速自动化验收套件（WP2/WP5–WP24 全量单测 + 19 MCP 工具与 resources/list + lceda-pro 实机 0 错校验 + 8 案例审计）
python tests/run_full_verification.py --fast
```

> 目标验收表与逐项运行证据见 [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)；**v5.0 多物理场 V1–V8 解析解 V&V 报告**见 [docs/FEM_VV_REPORT.md](docs/FEM_VV_REPORT.md)；**v4.0 6 块开源真板（813 器件）离线一键全量基准**见 [docs/V40_6BOARDS_FULL_BENCHMARK.md](docs/V40_6BOARDS_FULL_BENCHMARK.md)；零安装三灯浏览器工作台见 [docs/index.html](docs/index.html)。

## v5.0 极简三灯入口、三形态统一编译与铜皮电热闭环（WP22–WP24）

| 模块 | 实现文件与入口 | 核心能力与量化实测证据 |
| --- | --- | --- |
| **WP24 `Shell2Eprj Check` 单入口三灯与零术语页面** | [check_engine.py](src/shell2eprj/check_engine.py) · [shell2eprj-check.v1.schema.json](schemas/shell2eprj-check.v1.schema.json) · [docs/index.html](docs/index.html) · [ui_studio.html](src/shell2eprj/ui_studio.html) · CLI `check` / MCP `check` / HTTP `POST /api/check` | 冻结 `shell2eprj-check.v1` 单入口三灯契约：仅传板文件路径即可在 `< 1.0 s` 内输出红/黄/绿三灯（**装得进吗 / 会发烫吗 / 能下单吗**）及具体 `(x, y)` 修改坐标；默认界面经自动化扫描确认 **0 条学术术语泄漏**（隐藏底层算法名于折叠抽屉），`docs/index.html` 单文件 `469 KB`（`< 500 KB`）且通过 `node --check` 0 错 |
| **WP23 三形态统一编译 + 5 项工程美学精修** | [shell_forms.py](src/shell2eprj/shell_forms.py) · [config/alu_profiles.json](config/alu_profiles.json) · CLI `shell-form` / MCP `shell_form` | 基于统一的“面 + 切口列表（`CutoutSpec`）”约束模型，同步编译 **① 3D 打印/CNC 一体壳**（含 R3 大圆角、止口台阶、DIN 7991 M3 沉头孔、参数散热格栅）、**② 嘉立创免费券/彩印 FR4 夹心板上下盖 `.epcb2`**（≤100×100 mm 自动识别免费券资格、孔位 0 偏差对齐、顶层丝印端口标注、铜柱螺丝 BOM）、**③ 标准 6063 铝型材卡槽匹配与 FR4 前后挡板 `.epcb2`**（外置规格库零虚构料号，自动拦左右 2.5 mm 导轨侵入器件，6/6 开源真板全匹配）；生成的 4 份 `.epcb2` 全部通过实机 **`lceda-pro format validate --file` `ok=true, error=0`** |
| **WP22 原生 `.epcb2` 2.5D 铜皮压降焦耳热与非破坏阻焊写回** | [copper_ir_drop.py](src/shell2eprj/copper_ir_drop.py) · CLI `copper-check` / MCP `copper_check` | 直接解析真实 `.epcb2` 铜线 `LINE`、铺铜 `POUR`、过孔 `VIA` 与焊盘 `PAD`：① 纯 NumPy/SciPy 2.5D 正交体素 FVM 求解压降与焦耳热，**V7** 直线铜条解析解误差 **`0.00087%`（`< 0.5%`）**、功率守恒残差 `0.0`、精准定位缩颈拐角热点；② **V8** IPC-2152 1A–20A（1oz/2oz，表层/内层）载流温升反演最大误差 **`0.07%`（`< 5%`）**，支持**裸板散热 ↔ 装壳散热**切换；③ **非破坏写回**：绝不静默改动铜线走线，仅在显式开启时往 `TOP/BOT_SOLDER_MASK`（5/6 层）写入幂等开窗加锡 `FILL`，实机 `lceda-pro format validate` **0 新增错**且 `copper_lines_modified = 0` |

## v4.1 工具生态与零门槛体验突破（WP18–WP21）

| 模块 | 实现文件与入口 | 核心能力与量化实测证据 |
| --- | --- | --- |
| **WP18 Lite 零 `build123d` 水密几何内核 + WebGL** | [lite_kernel.py](src/shell2eprj/lite_kernel.py) · [docs/index.html](docs/index.html) · CLI `lite-shell` / MCP `lite_shell` | 纯 NumPy 边界贴合环形晶格构建精确封闭定向 **2-流形** 外壳与顶盖（支持圆形、矩形、凸包贴形板与侧壁真穿孔开窗）；在显式屏蔽 `build123d`/`OCP` 条件下，**6 块开源真板全部在 `0.23 s` 内输出二进制 STL + OBJ + 合规 3MF（ZIP/XML 校验通过）+ 零外链原生 WebGL HTML**，开放边 `0`、非流形边 `0`、欧拉示性数 `χ = 2-2g` 全数成立、体积与解析值偏差 `< 0.01%` |
| **WP19 3D Hex8 FEM 经典解析解 V&V 与排序自证** | [vv_benchmarks.py](src/shell2eprj/sim_fem/vv_benchmarks.py) · [docs/FEM_VV_REPORT.md](docs/FEM_VV_REPORT.md) · CLI `fem-vv` | 直接调用生产 FEM 矩阵完成 6 项硬核验证：**V1** 1D 平壁导热 `2.06e-13°C`；**V2** FR4+TIM+Al6061 复合墙 `4.26e-14°C`；**V3** 3D 非均匀网格线弹性分片检验 `5.20e-18 mm / 7.11e-14 MPa`；**V4** 3D 制造解法（MMS）$L_2$ 收敛阶 **`p = 2.0014`**（理论 $O(h^2)$）；**V5** 3D 悬臂梁挠度与弯曲应力误差 **`1.22% / 1.21%`（`< 2%`）**；**V6** 6 板 18 构型 1D 快速热网 vs 3D FEM 排序一致性 **Kendall `τ = 0.8039 ≥ 0.80`** 且 **6/6 板内单调排序完全一致** |
| **WP20 生态下游标准协议、SARIF 2.1.0、GitHub Action 与嘉立创下单包** | [ecosystem_gate.py](src/shell2eprj/ecosystem_gate.py) · [action.yml](action.yml) · [lceda_post_export_hook.py](tools/lceda_post_export_hook.py) · [schemas/](schemas/shell-intent.v1.schema.json) | ① 定义 `shell-intent.v1` 与 `jlc-order-manifest.v1` 标准 JSON Schema 并通过 MCP `resources/list` / `resources/read` 与 `tools/list` `$id` 暴露（共 **16 工具**），`easyeda-agent`/`jlcmcp`/`lceda-pro` 可一行接入；② 输出标准 **OASIS SARIF 2.1.0** 代码扫描报告（P0 违规则自动返回非 0 退出码）；③ 一键打包 **`jlc_order.zip`**（水密 STL/3MF + Schema 校验 `manifest.json` + WP8 DfAM 报告 + 含立创编号列的 PCB/外壳/螺丝/热熔螺母合并装配 BOM，强制门禁 `螺丝长度 ≥ 板厚+铜柱+啮合量` 与工艺最小壁厚） |
| **WP21 ECO 改版外壳影响 Diff 与叠影对比** | [eco_shell_diff.py](src/shell2eprj/eco_shell_diff.py) · CLI `eco-impact` / MCP `eco_impact` | 对比两版 `.eprj3`/`.epcb2`，精确检出移动接插件开孔位移（测试移动 USB `2.00 mm` 零误报检出）、判定是否需改模与参数化估算改模费差，生成零外链前后叠影对比 HTML |

## v4.0 核心突破（WP14–WP16 真实进化寻优 · 3D Hex8 有限元 · ECAD 导热过孔耦合）

| 模块 | 实现文件与入口 | 核心能力与量化实测证据 |
| --- | --- | --- |
| **WP14 混合变量 NSGA-II 与滑块降本** | [nsga2_optimizer.py](src/shell2eprj/nsga2_optimizer.py) · CLI `pareto --nsga2` / MCP `pareto` | 纯 Python/NumPy 混合变量 NSGA-II（连续壁厚/间隙/通风比 + 离散工艺/TIM/开窗），内置非支配排序、拥挤距离与 **4D Hypervolume 单调增益追踪**；同步嵌入注塑侧抽芯滑块最小化端口重排。6 块开源真板实测每板产出 **191–269 个可行非支配前沿解**（HV 增益 **`+13.0%–+18.1%`**），**`6/6` 板成功消减模具侧滑块**（4 板 `2→0`、2 板 `2→1`，单模参数化模型估算省模费 **`¥2,080–¥4,311`**） |
| **WP15 边界贴合 3D Hex8 FEM 联合求解** | [sim_fem/hex8_core.py](src/shell2eprj/sim_fem/hex8_core.py) · [coupled_solver.py](src/shell2eprj/sim_fem/coupled_solver.py) · CLI `sim-fem` / MCP `sim_fem` | 纯 NumPy/SciPy 边界贴合三维 8 节点六面体有限元（将壳壁、FR4 基板、功率芯片与 TIM 凸台精准嵌入节点向量，消除阶梯误差）：① 求解三维各向异性热传导 PDE（6 块开源真板离散能量守恒残差全部 **`< 10⁻¹¹`**，`3.4e-14 ~ 6.0e-12`）；② 求解 30 N 顶盖三维线弹性力学（输出真实 3D Von Mises 应力与挠度场，平衡残差 `1.8e-13`）；③ `04_STM32_FC` 4 热源真板粗/细网格加密收敛（`4,998 → 18,088` Hex8 单元）温升偏差 **`1.42% ≤ 5.0%`**；④ 导出标准 ParaView **`.vtu`** 三维场文件并集成至离线 3D HTML 报告 |
| **WP16 ECAD 导热过孔/铺铜耦合 3D FEM** | [eprj3_io.py](src/shell2eprj/eprj3_io.py) · [co_design.py](src/shell2eprj/co_design.py) · CLI `co-design` / MCP `co_design` | 在正向 `.epcb2` 生成中新增**高器件高顶区协同摆位**、热点区原生 **`VIA` 导热过孔阵列**（`0.30 mm` 钻孔 / `0.60 mm` 盘径 / `GND`）及顶/底层 **`POUR` 实心散热铺铜**（`layerId=1, 2`），经实机 `lceda-pro format validate` **0 新增错**；过孔密度直连 WP15 3D FEM 的 PCB 法向有效导热率 $k_z$，Case 08 实测 **89 颗导热过孔使 3D FEM 芯片峰值温度真实下降 `9.62°C`**（附带仓内可直接打开的 [热场 .vtu](tests/cases/case08_codesign_overflow/compact_edge_node_fdm_thermal_3d.vtu) 与 [力学场 .vtu](tests/cases/case08_codesign_overflow/compact_edge_node_fdm_structural_3d.vtu)） |
| **6 板 813 器件离线一键复现基准** | [benchmarks/oss_boards_snapshots/](benchmarks/oss_boards_snapshots/MANIFEST.json) · [run_v40_6boards_offline_benchmark.py](tests/run_v40_6boards_offline_benchmark.py) | 将 6 块开源真板的实测几何/功率拓扑提取为轻量离线快照（含原始 `.epcb2` SHA-256 与上游开源地址），评委克隆仓库后无需外网、无需私有板、无需 EDA 客户端，单条命令 **`115 s`** 即可完整复现 6 板缩体/2×功耗/滑块重排/NSGA-II/3D FEM 与网格收敛全套数字 |

## v3.0 机电热物理与正向骨架底座（WP9–WP13）

| 模块 | 实现文件与入口 | 核心能力与量化实测证据 |
| --- | --- | --- |
| **WP9 1D 快速热阻网络** | [thermal_physics.py](src/shell2eprj/thermal_physics.py) · [docs/SOURCES.md](docs/SOURCES.md) | 识别功率器件 + 多层 PCB 扩展热阻 + Churchill-Chu 自然对流 + 辐射 + 浮力烟囱双口通流 + CNC Al6061 一体 TIM 凸台并联导热；面向快速搜索预留 `±25%`（`≥±2.0°C`）工程余量与超 HDT 硬约束门禁 |
| **WP10 结构力学与阶梯 B-Rep** | [structural_mechanics.py](src/shell2eprj/structural_mechanics.py) · [conformal_shell.py](src/shell2eprj/conformal_shell.py) | BASF 悬臂梁卡扣（含 FDM 各向异性折减 `k_aniso=0.65`，CNC 自动回退纯螺钉）+ Roark 30 N 顶盖挠度与避障加强筋 + 阶梯缩体屋顶 + `.epcb2` 原生 `PROHIBIT` / `TIM` 写回（5/5 B-Rep 单测通过） |
| **WP11 机电热 Pareto 门禁** | [pareto_coopt.py](src/shell2eprj/pareto_coopt.py) · CLI `pareto` / MCP `pareto` | 并行对比 4 组基准构型（`S1–S4`，`S4` 内置滑块消减重排）并与 WP14 NSGA-II 联用，严格剔除超 HDT 或撞壳不可行解；塑料 5000 件标「转注塑」，CNC 保持金属批价；已在 **6 块公开开源真板（813 器件，24 组真 B-Rep 壳体）** 完成基线实测（[v3.0 基线](docs/V30_6BOARDS_PARETO_BASELINE.md) · [v4.0 离线基准](docs/V40_6BOARDS_FULL_BENCHMARK.md)） |
| **WP12 离线 STL 热力 & FEM 3D HTML** | [report_3d_html.py](src/shell2eprj/report_3d_html.py) | 纯标准库解析降采样真实 STL 网格 + X/Y/Z 三轴剖切 + 器件稳态热力场 + 3D FEM 指标卡与 `.vtu` 链接 + Pareto 对比矩阵 + `ASSUMED` 外置参数黄色标注与 `±20%` 敏感度提示 |
| **WP13 整机正向协同与热校准** | [co_design.py](src/shell2eprj/co_design.py) · [calibrate.py](src/shell2eprj/calibrate.py) · CLI `co-design` / `calibrate` | ① 确定性输入 `codesign_input.json` → 逐字节可复现 `.eprj3` 骨架（板框、安装孔、PROHIBIT 禁布区、限高、开窗、TIM、导热 VIA 与双面 POUR，通过 `lceda-pro format validate` 0 错）+ 短边溢出 `2 → 0` 自动重排 + 4 方案真 B-Rep 外壳（`<2 KB` 回执，详见公开 Case 08）；② 外置 `config/*_override.json` 与单点实测校准接口（`≤10%` 门禁） |

## 核心模块（v2.0 编译器管线）

### WP5：增量 ECO 与 MCAD 归属锁
实现文件：[eco_diff.py](src/shell2eprj/eco_diff.py) / [conformal_shell.py](src/shell2eprj/conformal_shell.py) · 入口：CLI `eco` / MCP `eco_update`

- **5 类语义差分**：解析 `.epcb2` 器件 `Add`、`Move`、`Delete`、`Rotate`、`Height` 变更，仅重算受影响区域。
- **MCAD 归属锁**：通过 `shell.lock.json` 与 `--lock-feature` / `--accept` / `--reject` 管控手工结构特征；锁拒绝场景下保持零覆盖，未受影响 `FeatureNode` 哈希逐比特一致，回执体积 `918–941 B`。
- **同口径热重构实测（`base_brep_hit=true`）**：
  - `04_STM32_FC`：几何内核 `1312 ms → 214 ms`（耗时占比 `16.3%`，`6.1×`），STEP 端到端 `4.44 s → 0.90 s`（`4.9×`）。
  - `01_YHorizon-JM`：几何内核 `422 ms → 110 ms`（耗时占比 `26.2%`，`3.8×`），STEP 端到端 `2.24 s → 0.62 s`（`3.6×`）。

### WP6：ECIP 碰撞自愈
实现文件：[ecip_heal.py](src/shell2eprj/ecip_heal.py) / [autopilot.py](src/shell2eprj/autopilot.py) · 入口：CLI `heal` / MCP `heal`

- **安全动作白名单**：仅允许执行 `shift_shell_feature`、`expand_port_cutout`、`propose_pcb_move` 3 类确定性动作，绝不静默篡改 PCB 布局。
- **6 块开源真板 30 缺陷实测**：29/29 例真实注入碰撞全部在 **1 轮迭代**内归零至 `0.000 mm³`（含 1 例薄板未撞壳边界用例为 `29/30 = 96.7%`）；最大回执 `513 B`（小于 2 KB），30/30 生成可回放审计轨迹 `heal_trace.json`。

### WP7：接插件插拔与线束包络核验
实现文件：[mating_envelope.py](src/shell2eprj/mating_envelope.py) / [report_3d_html.py](src/shell2eprj/report_3d_html.py)

- **9 类高频接插件模板**：内置 USB-C、Micro-USB、2.54 排针、JST PH/XH、SH/GH、5.08 端子、DC5521、XT30/60、侧按开关，自动叠加 `Φ16 mm` 手指操作柱与 `R ≥ 6D` 线束弯折走廊。
- **置信度标记与离线可视化**：每个接插件显式标注 `template_matched` 或 `generic_estimated`；离线 3D HTML 报告支持「插拔包络」图层开关与 X/Y/Z 三轴剖切。
- **真板开窗实测**：在 `01_YHorizon-JM` 收窄 `CN3` 开窗用例中，检出「插头在 1.5 mm 处碰撞，建议扩窗 +W3.5/+H2.3 mm」，经 1 轮 ECIP 自愈后干涉归零。

### WP8：纯标准库 DfAM 与加工参考估价
实现文件：[dfam_quote.py](src/shell2eprj/dfam_quote.py)

- **零 CAD 内核依赖**：不依赖 `build123d` / `OCP`，纯 Python 标准库直接解析二进制/ASCII STL；自动翻面摆盘并执行面积加权射线壁厚采样。
- **分级红线与粗检**：区分主结构壁厚（FDM ≥ 1.2 mm 红线）与局部止口壁厚（FDM ≥ 0.8 mm 红线），另附 CNC `Φ3` 球刀可达性粗检。
- **6 块开源真板全量实测（`1.68–3.16 s`）**：5 块 2.0 mm 小板主壁厚均为 `1.999 mm`、风险 `LOW`，FDM 参考估价 `¥12.0–¥14.5`、CNC AL6061 `¥154–¥218`；`06_Aurora_6Layer`（259 器件 6 层板）悬垂 `217.5 mm²`、风险 `MEDIUM`，FDM `¥29.0` / SLA 9600 `¥36.1` / MJF PA12 `¥191.4` / CNC AL6061 `¥637.3`（壁厚 2→3 mm 改版差价 `+¥11.99`，`+41.3%`）。

## 嘉立创 EDA 原生插件与中文工作台

- **原生插件包**：[eext-shell2eprj-studio_v2.0.0.eext](extension/dist/eext-shell2eprj-studio_v2.0.0.eext)（安装步骤见 [docs/EEXT_INSTALL_10MIN.md](docs/EEXT_INSTALL_10MIN.md)）
- **EDA 顶部菜单入口**：「Shell2Eprj 板壳协同」，直接覆盖 7 项高频动作：
  1. 一键造壳与全量体检
  2. 增量改版编译
  3. 撞壳自动自愈
  4. 带自检导出 3D STEP
  5. 下单前无壳体检
  6. 外部外壳反推
  7. 打开插件工作台
- **独立中文工作台**：Windows 下双击根目录 `启动_Shell2Eprj插件工作台.bat` 或运行 `python -m shell2eprj.cli ui`；大白话操作说明见 [docs/USER_GUIDE_PLAIN_ZH.md](docs/USER_GUIDE_PLAIN_ZH.md)。

![Shell2Eprj v2.0 中文插件工作台](docs/screenshots/ui_after_deai.png)

## 6 块开源真板实测总览

自动化验证基线：8 大工程案例（Case 01–08）+ **v4.0 6 块开源真板（813 器件）离线全量基准（`6/6` 滑块降本 + NSGA-II + 3D Hex8 FEM + `1.42%` 网格收敛）** + WP2/WP5–WP16 全量单元测试 + 13 工具 MCP 容错护栏（一页式验收表见 [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html) / [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)）。

### v4.0 机电热协同实测（离线一键复现：`python tests/run_v40_6boards_offline_benchmark.py`）

| 开源板工程（器件 / 层数） | 缩体 -20% 体积 | 滑块重排 S1→S4（参数估算省模费） | NSGA-II 前沿 / HV 增益 | 3D FEM 峰值温（能量残差） | 3D FEM 30N 挠度 / Von Mises |
| --- | ---: | ---: | ---: | ---: | ---: |
| [01_YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM)（126 件 / 4L） | `22.8 → 20.4 cm³` | **`2 → 0`**（`-¥4,301`） | **219 解**（`+18.1%`） | `55.6°C`（`9.9e-13`） | `0.0036 mm` / `1.02 MPa` |
| [02_rhodesepass](https://github.com/rhodesepass/hardware)（147 件 / 4L） | `66.1 → 59.4 cm³` | **`2 → 0`**（`-¥4,215`） | **206 解**（`+13.5%`） | `46.9°C`（`2.9e-13`） | `0.0043 mm` / `0.88 MPa` |
| [03_YUAXI](https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4)（64 件 / 2L） | `36.1 → 32.3 cm³` | **`2 → 1`**（`-¥2,080`） | **229 解**（`+17.7%`） | `48.5°C`（`2.1e-13`） | `0.0030 mm` / `1.00 MPa` |
| [04_STM32_FC](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER)（86 件 / 4L） | `18.7 → 16.7 cm³` | **`2 → 1`**（`-¥2,124`） | **213 解**（`+14.3%`） | `51.7°C`（`7.8e-14`，网格收敛 `1.42%`） | `0.0026 mm` / `0.91 MPa` |
| [05_BLDC_ESC](https://github.com/Prateek-elec/single-channel-bldc-esc)（131 件 / 4L） | `23.2 → 20.7 cm³` | **`2 → 0`**（`-¥4,311`） | **269 解**（`+13.0%`） | `93.4°C`（`3.4e-14`） | `0.0024 mm` / `0.95 MPa` |
| `06_Aurora_6Layer`（259 件 / 6L） | `61.3 → 55.0 cm³` | **`2 → 0`**（`-¥4,070`） | **191 解**（`+17.8%`） | `43.9°C`（`6.0e-12`） | `0.0072 mm` / `0.93 MPa` |

### v2.0 3D 干涉、ECIP 自愈与 DfAM 基线

| 开源板工程 | 实测耗时 | 3D 干涉 | ECIP 5 缺陷自愈 | 主壁厚 / 悬垂 | DfAM 风险 | FDM / SLA 9600 / CNC AL6061 参考估价 | 门禁结论 |
| --- | ---: | ---: | ---: | ---: | :---: | ---: | --- |
| [01_YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM)（圆形机器人 · 126 件） | 1.68 s | `0.0 mm³` | `5/5`（1 轮） | `2.00 mm` / `16.1 mm²` | `LOW` | `¥12.0` / `¥10.6` / `¥186` | 通过（含 CN3 窄窗自愈） |
| [02_rhodesepass](https://github.com/rhodesepass/hardware)（开源硬件 · 147 件） | 2.63 s | `101.6 mm³` | `5/5`（1 轮） | `2.00 mm` / `39.5 mm²` | `LOW` | `¥14.5` / `¥16.2` / `¥218` | 原板 FR4 沉件干涉按规则阻断 |
| [03_YUAXI](https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4)（四路风扇 · 64 件） | 2.20 s | `0.0 mm³` | `5/5`（1 轮） | `2.00 mm` / `89.0 mm²` | `LOW` | `¥12.0` / `¥12.7` / `¥207` | 按规则拦截高危缺模器件 |
| [04_STM32_FC](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER)（36×36 飞控 · 86 件） | 3.16 s | `0.0 mm³` | `5/5`（1 轮） | `2.00 mm` / `38.4 mm²` | `LOW` | `¥12.0` / `¥10.0` / `¥154` | 通过（热内核提速 6.1×） |
| [05_BLDC_ESC](https://github.com/Prateek-elec/single-channel-bldc-esc)（薄型电调 · 131 件） | 2.82 s | `0.0 mm³` | `4/4`（1 轮） | `2.00 mm` / `59.5 mm²` | `LOW` | `¥12.0` / `¥10.0` / `¥155` | 通过（1 例薄板未碰边界） |
| `06_Aurora_6Layer`（高密 6 层板 · 259 件） | 3.12 s | `0.0 mm³` | `5/5`（1 轮） | `2.00 mm` / `217.5 mm²` | `MEDIUM` | `¥29.0` / `¥36.1` / `¥637` | 按规则拦截缺模并预警悬垂 |

<details>
<summary>展开查看历史实测图与案例演示（v0.3–v1.0 实证存档）</summary>

#### 碰撞自愈归零过程
![碰撞自愈归零演示](docs/screenshots/interference_to_zero.gif)

#### 6 块开源真板贴形/圆形外壳与自动开窗实测
![6 块开源真板外壳实测](docs/screenshots/v101_6boards_shell_showcase.png)

#### 下单前体检诊断卡（红/黄/绿四联预览）
![下单前体检卡预览](demo_preorder_cards/preorder_cards_preview_2x2.png)

#### 案例 05：智能护膝 V11 主板（63 器件）改造前后 3D 对比
![智能护膝案例演示](tests/cases/case05_smart_knee_brace/case05_knee_brace_showcase.png)

</details>

## 已知边界与适用前提

1. **WP5 增量 ECO 自动回退范围**：当前热 `.brep` 局部重构仅针对器件平移与常规增删；发生器件旋转（`Rotate`）、换封装（`FootprintChanged`）、板框/安装孔变更或最高件增高时，引擎会自动回退至全量重建，并在 ECO 回执中显式输出 `requires_base_shell_rebuild=true` 与 `fallback_reasons`。
2. **WP6 自愈安全边界**：未显式开启允许改板参数前，ECIP 仅调整外壳开窗或特征偏移；对于原板自带的 FR4 基板沉件干涉（如 `02_rhodesepass` 的 `101.551 mm³`），引擎按规则阻断并输出 ECAD 整改建议，不静默修改 PCB 走线。
3. **WP7 插拔与线束包络精度**：9 类内置模板标记为 `template_matched`，未命中模板的通用器件标记为 `generic_estimated`；线束弯折区采用保守 AABB 近似走廊（`conservative_aabb_approx`），用于提前暴露明显挡手或死弯问题，精细柔性线束仿真请结合专业 MCAD 复核。
4. **WP8 报价估算口径**：5 工艺报价基于 2026 年立创三维猴 / CNC 公开费率模型在纯标准库环境下离线估算，适用于对比不同工艺与改版壁厚带来的相对成本变化，不替代官网下单实时核价。
5. **运行环境要求**：无 CAD 内核与无嘉立创客户端环境（如普通 Linux/macOS/Windows CI，仅需 Python 3.11+ + NumPy/SciPy）可直接运行 WP5–WP9、WP11–WP16 全量单测、NSGA-II 寻优、3D Hex8 FEM 求解与 `.vtu` 导出、MCP 13 工具护栏及 6 板离线基准（缺少 `lceda-pro` 时 `format validate` 自动降级并显式标注 `SKIPPED`）；需要生成三维 B-Rep STEP/STL/3MF 或调用嘉立创原生 DRC / `format validate` 时，需 `build123d` 及 Windows 下嘉立创 EDA 专业版 `v4.1.126+`。

## AI 客户端接入与多模型兼容实测

项目内置零第三方依赖的标准 stdio JSON-RPC 2.0 MCP Server（[mcp_server.py](src/shell2eprj/mcp_server.py)）与 Agent Skill（[skills/shell2eprj/SKILL.md](skills/shell2eprj/SKILL.md)），核心工具回执严格控制在 `<2 KB` 内：

```json
{
  "mcpServers": {
    "shell2eprj": {
      "command": "uvx",
      "args": ["--no-config", "--managed-python", "--python", "3.13", "--from", "cadgen==0.7.26", "python", "-m", "shell2eprj.mcp_server"]
    }
  }
}
```

- **12 家全球大模型厂商实测兼容**：已在 OpenAI、Anthropic、Google、DeepSeek、NVIDIA、Meta、Xiaomi、Tencent、Reflection AI、Liquid AI、Recursive、SubQ 统一工具集上通过实测，内置 [model_compat.py](src/shell2eprj/model_compat.py) 跨模型参数容错护栏（支持国产/免费模型中文参数别名）。
- 完整测试协议、逐题日志与一键复现脚本（`python tests/benchmark_models.py`）见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md) 与 [docs/VERIFIED_MODELS_ROSTER.md](docs/VERIFIED_MODELS_ROSTER.md)。

## 工程文档导航

| 文档 | 内容说明 |
| --- | --- |
| [docs/QUICKSTART_5MIN.md](docs/QUICKSTART_5MIN.md) | 3 行命令 5 分钟复现与社区回执指引 |
| [docs/USER_GUIDE_PLAIN_ZH.md](docs/USER_GUIDE_PLAIN_ZH.md) | 面向硬件工程师的中文插件操作说明 |
| [docs/EEXT_INSTALL_10MIN.md](docs/EEXT_INSTALL_10MIN.md) | 嘉立创 EDA 专业版 `.eext` 原生插件安装指南 |
| [docs/COMPETITOR_DIFFERENTIATION.md](docs/COMPETITOR_DIFFERENTIATION.md) | 与官方 `eext-pcb-enclosure-generator` 的源码级互补对比 |
| [docs/REAL_OPEN_SOURCE_BENCHMARK.md](docs/REAL_OPEN_SOURCE_BENCHMARK.md) | 第三方开源真板无壳出厂门禁实测明细（5 块板 554 颗器件） |
| [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html) / [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) | 8 大案例与官方赛道关键词逐项验收总表 |
| [docs/index.html](docs/index.html) | **v4.1 零安装浏览器 WebGL 沙盒（6 块开源真板水密壳体预览 + STL 导出 + 拖入 `.epcb2` 现算）** |
| [docs/FEM_VV_REPORT.md](docs/FEM_VV_REPORT.md) | **v4.1 3D Hex8 FEM 6 项经典解析解 V&V 与 1D/3D 排序一致性自证报告** |
| [docs/V40_6BOARDS_FULL_BENCHMARK.md](docs/V40_6BOARDS_FULL_BENCHMARK.md) | **v4.0 6 块开源真板 813 器件离线全量实测基准（NSGA-II + 6/6 滑块降本 + 3D FEM + 网格收敛）** |
| [docs/V30_6BOARDS_PARETO_BASELINE.md](docs/V30_6BOARDS_PARETO_BASELINE.md) | v3.0 6 块开源真板 813 器件 24 组真 B-Rep 壳体 Pareto 基线 |
| [docs/SOURCES.md](docs/SOURCES.md) | 工程公式、材料 TDS 与外置 `ASSUMED` 覆盖配置溯源 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 社区众测复现打卡与贡献流程 |

<details>
<summary>展开查看仓库核心目录结构</summary>

```text
shell2eprj/
├── 启动_Shell2Eprj插件工作台.bat          # Windows 中文插件工作台快捷入口
├── extension/                             # 嘉立创 EDA 专业版 .eext 插件源码与安装包（v2.0.0）
├── benchmarks/oss_boards_snapshots/       # 6 块公开开源真板轻量离线几何快照（含原 .epcb2 SHA-256 与上游溯源）
├── config/                                # 外置材料热力参数与加工费率覆盖配置（ASSUMED 溯源）
├── src/shell2eprj/
│   ├── nsga2_optimizer.py                 # WP14 混合变量 NSGA-II 进化寻优（4D Hypervolume + 模具滑块最小化端口重排）
│   ├── sim_fem/                           # WP15 边界贴合 3D Hex8 FEM 求解器（三维导热 PDE + 30N 线弹性 Von Mises + .vtu）
│   ├── co_design.py & calibrate.py        # WP13/WP16 整机指标正向 .eprj3 编译（含导热 VIA/POUR 耦合 3D FEM）与热校准
│   ├── pareto_coopt.py & thermal_physics.py & structural_mechanics.py # WP9–WP11 机电热快速建模与 Pareto 硬门禁
│   ├── autopilot.py                       # 一键全量闭环与 <2 KB 回执
│   ├── eco_diff.py                        # WP5 语义差分与 shell.lock.json 归属仲裁
│   ├── ecip_heal.py                       # WP6 ECIP 碰撞确定性自愈与轨迹记录
│   ├── mating_envelope.py                 # WP7 9 类接插件插拔与线束弯折包络
│   ├── dfam_quote.py                      # WP8 纯标准库 STL DfAM 与立创五工艺参考估价
│   ├── conformal_shell.py                 # 贴形/圆形/阶梯双壳、卡扣/加强筋 B-Rep、.brep 增量缓存与彩色 STEP/3MF
│   ├── eprj3_io.py & cli_bridge.py        # .eprj3/.epcb2 明文读写（含 VIA/POUR/PROHIBIT/RULE）与嘉立创 CLI 桥接
│   ├── mcad_step.py & geom_cache.py       # 外部外壳反推、盘缓存与三维 B-Rep 干涉计算
│   ├── footprint_infer.py & shell_openings.py # 缺模语义分级推断与侧壁开窗偏差校验
│   ├── report_3d_html.py                  # 零外链离线 3D 报告（含 STL 网格、热力场、3D FEM 指标与插拔包络）
│   ├── ui_server.py & ui_studio.html      # 中文插件工作台与 .eext 伴侣服务（v4.0）
│   ├── cli.py & mcp_server.py & model_compat.py # CLI、13 工具 stdio MCP Server 与跨模型容错护栏
├── tools/                                 # .eext 打包器、AI 客户端配置生成与总览图渲染脚本
├── tests/                                 # 8 大案例脚本、6 板离线一键基准与 WP2/WP5–WP16 自动化单元测试套件
└── docs/                                  # 安装手册、实测基准、多模型报告与竞品对比
```

</details>

## 开源设计思想致谢与合规声明

公开仓库仅包含开源合成测试夹具与脱敏统计报告；真实产品板（Case 05 智能护膝 V11、Case 06 覆盖率审计板）的原始原理图、BOM、Gerber 及本机路径均已剥离，不含任何密钥、账号或个人隐私信息。

本项目全部源码按 **MIT 协议原创编写**，未复制任何 GPL/LGPL 或闭源插件源码。在交互与数据建模设计上，特向以下开源社区先驱的**工程思想**致谢（详细许可证追溯见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 与 [benchmarks/oss_boards_snapshots/MANIFEST.json](benchmarks/oss_boards_snapshots/MANIFEST.json)）：
- 嘉立创官方 `easyeda/eext-pcb-enclosure-generator`（“壳作”）：借鉴了面向电子工程师的“所见即所得”即时预览节奏；
- `mrWheel/YAPP_Box`（MIT）：借鉴了用“面 + 切口列表（Face + Cutout List）”统一组织多侧壁开孔的参数化数据建模思路；
- `somebox/pcb-kit`：借鉴了从板框和接插件位置自动推导外壳开孔与 CLI/Agent 串联的工作流思想；
- `easyw/kicadStepUpMod`：借鉴了 ECAD 与 MCAD 双向协同同步理念（本项目全部 `.epcb2`/B-Rep/Lite 内核均为独立 MIT 重写，未引用其代码）。
