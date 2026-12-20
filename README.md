# Shell2Eprj：嘉立创板壳防废板

> 面向嘉立创 `.eprj3`/`.epro2` 的 MCAD 反向约束编译、三维防废板回写与双档外壳生成插件

#嘉立创EDA AI生态热身赛

MIT License · Python 3.11+ · **`v1.0.1` 一键 Autopilot（盘缓存 618×–1,214× 热复验 + 圆形/贴形自动开窗外壳 + 闭流形 3MF + 紧固件 BOM + 三轴剖面 3D 报告）** · 6 大案例 46/46 断言 · 12 家大模型实测

![v1.0.1 一键 Autopilot · 6 块 GitHub 公开开源板贴形/圆形外壳与自动开窗实测总览](docs/screenshots/v101_6boards_shell_showcase.png)

![10 秒看懂：红色撞壳拦截到零干涉归零](docs/screenshots/interference_to_zero.gif)

![v0.3.2 下单前体检（红/黄/绿 PNG+JSON 诊断卡）四联实测](demo_preorder_cards/preorder_cards_preview_2x2.png)

![智能护膝 V11 改造前后 3D 对比](tests/cases/case05_smart_knee_brace/case05_knee_brace_showcase.png)

![Shell2Eprj 中文插件工作台与 Case 06 覆盖率红线告警](docs/screenshots/ui_after_deai.png)

## 30 秒极速启动（`v1.0.0` 一键 Autopilot / 带自检导出 / 无壳门禁）

```powershell
python -m shell2eprj.cli autopilot --eprj3 <your_board.eprj3> --process fdm  # v1.0 一键闭环：贴形/圆形外壳+自动开窗+流形3MF+彩色STEP+紧固件BOM+三轴剖面HTML+<2KB回执
python -m shell2eprj.cli export-step --project <your_board.eprj3>            # 带四重自检导出 STEP：不达标或漏导 USB/开关直接拦截隔离
python -m shell2eprj.cli gate-check --project <your_board.eprj3>             # 仅需 1 个板子文件，无外部外壳 STEP 也能出厂体检
启动_Shell2Eprj插件工作台.bat                                                 # 双击运行，打开中文工作台（含 Autopilot / 导出自检 / 无壳门禁入口）
python tests/run_full_verification.py --fast                                  # 3 秒跑完单测、语义缺模推断、导出自检、门禁判定与 6 大案例复核
```

> 3 行命令 5 分钟复现与社区回执指引见 [docs/QUICKSTART_5MIN.md](docs/QUICKSTART_5MIN.md)；硬件仓库 PR 自动拦截模板见 [.github/workflows/shell2eprj-gate-template.yml](.github/workflows/shell2eprj-gate-template.yml)。

## `v1.0.0` 架构级飞跃与 4 块复杂开源板压测（WP1–WP4 全部落地）

`v1.0.0` 围绕复杂多板实战与国产/免费大模型直连落地四大底层升级：

1. **WP1 · 跨进程二进制盘缓存 + 外壳三角网保守空间哈希预筛（[geom_cache.py](src/shell2eprj/geom_cache.py) & [mcad_step.py](src/shell2eprj/mcad_step.py)）**：
   - 将复杂整板 STEP 拆分为 `bbox_index.json` + 按器件懒加载 `.brep`（坏缓存自动重建、LRU 自动清理、`S2E_DISK_CACHE=0` 可关闭）；
   - 结合外壳表面三角网扩张空间哈希与外提 `SolidClassifier`，WP1 速度数据诚实拆分（杜绝以热复验冒充冷启动）：
     - **冷启动全量解析**：YHorizon 46.96s / Aurora 123.89s（首次无盘缓存时的完整整板 STEP 解析耗时）；
     - **盘缓存零干涉热复验**：`0.076s = 618×`（YHorizon）/ `0.102s = 1,214×`（Aurora），磁盘缓存命中、零撞壳工况；
     - **盘缓存 20 处真实撞壳热复验**：`20.56s = 6.03×`，逐比特一致 `20 clashes / 425.926 mm³`（含撞壳工况的热复验，耗时更高但结果逐比特一致）。
2. **WP2 · 缺 3D 模型三级语义分类与 IPC-7351 保守高度推断（[footprint_infer.py](src/shell2eprj/footprint_infer.py) & [pkg_height_table.json](src/shell2eprj/pkg_height_table.json)）**：
   - 自动区分「纯焊盘/测试点/Mark 点（`exact-none` 免误拦）」「标准贴片封装（`inferred` 按 IPC-7351 上限 +0.2 mm 合成碰撞盒）」与「高危结构/接口件（USB/开关 `SW1`/接插件/天线/电解电容 `high-risk-blocked` 绝不自动放行）」，保留 `--strict-models` 兼容旧版严格门禁。
3. **WP3 · 圆形/贴形圆角双壳 + 板边接口自动开窗 + 真实工艺公差 + 紧固件 BOM + 流形 3MF（[conformal_shell.py](src/shell2eprj/conformal_shell.py) / [port_detect.py](src/shell2eprj/port_detect.py) / [fastener_bom.py](src/shell2eprj/fastener_bom.py)）**：
   - 完整解析嘉立创 `.epcb2` 圆角矩形 `R`、圆弧 `ARC` 板框与 `PAD/HOLE` 安装孔；圆形板自动产出真圆形贴形双壳，非圆形板输出 `Kind.ARC` 圆角贴形双壳；
   - `fdm` / `sla` / `cnc` 预设真实改变 XY 装配间隙、卡扣止口、螺丝柱孔径与侧壁开窗余量；同步输出闭流形 `enclosure_print_pack.3mf`（`open_edges == 0`）、SolidWorks 彩色装配 STEP（深灰底壳 + 半透明蓝顶盖 + PCB）及可直接采购的 `fastener_bom.csv`（FDM 配热熔铜螺母、CNC 配机加工内螺纹攻丝）。
   - **大板彩色 STEP 默认精简 + `--full` 全量**：`--board-step` 所指整板 STEP 文件大小 ≤ 15 MB 时，彩色装配 STEP 内嵌完整 PCB 实模并记录 `colored_step_mode="full_pcb"`；大于 15 MB 时默认仅内嵌绿色板框厚板（`colored_step_mode="lite_envelope"`，保 <2.5s），若需含全部器件实模的完整彩色装配 STEP，请在 `autopilot` 子命令显式加上 `--full`（或 `--full-colored-step`），将 `colored_step_mode` 升为 `full_pcb`。
4. **WP4 · 一键 `autopilot` / MCP `design_enclosure`（≤4 参数、`<2KB` 极简回执）+ 离线三轴剖面 3D HTML（[autopilot.py](src/shell2eprj/autopilot.py) & [report_3d_html.py](src/shell2eprj/report_3d_html.py)）**：
   - 专为国产与免费模型优化：MCP `design_enclosure(eprj3_path, out_dir?, process?, board_step_path?)` 仅暴露 ≤4 参数并输出严格 `<2KB` 的 `receipt.json`（含 `status / metrics / blockers / next_action / paths`），免费模型 `our-free/kilo-auto/free` 实测在 442★ 圆形机器人板 `YHorizon-JM` 上 **1 次工具调用直接 `PASS`**；离线 3D HTML 新增 X/Y/Z 三轴实时剖切滑块与点击复制位号坐标。

| 真实 GitHub 复杂开源板 | 器件 / STEP 体积 | 工艺 | Autopilot 引擎耗时 | 外壳形态与自动开窗 | 语义覆盖率 (`raw → eff`) | 3D 干涉 | 彩色 STEP 模式 / 3MF / 原生壳 | 回执体积 | 结论 |
|---|---:|---|---:|---|---|---:|---|---:|---|
| [STM32 飞控](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER) (`36×36mm`, 4×M3) | 86 件 / 0.46 MB | FDM | **3.17 s** | **贴形圆角双壳 + 4 侧壁开窗（USB1/SW1/VTX/ESC）+ 显式上报边沿焊盘** | `84.88% → 100.0%`（推断最小余量 `4.6mm`） | `0 / 0.0 mm³` | `full_pcb` / 全通过 | 1,888 B | `PASS` |
| [BLDC 电机电调](https://github.com/Prateek-elec/single-channel-bldc-esc) | 131 件 / 1.26 MB | SLA | **2.64 s** | 贴形圆角双壳（无 3D 接插件，显式上报 `PVDD/GND/DIO/CLK` 等边沿飞线焊盘） | `84.73% → 100.0%` | `0 / 0.0 mm³` | `full_pcb` / 全通过 | 1,753 B | `PASS` |
| [YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM)（442★ 圆形机器人） | 126 件 / 39.41 MB | FDM | **1.45 s** | **真圆形贴形双壳 + 2 径向开窗** | `90.48% → 100.0%`（推断最小余量 `10.19mm`） | `0 / 0.0 mm³` | `lite_envelope`（可 `--full`） / 全通过 | 1,895 B | `PASS` |
| Aurora 6 层高密主板（未补 `SW1`） | 259 件 / 79.80 MB | FDM | **2.36 s** | 贴形圆角双壳 + 侧壁开窗 | `99.61% → 99.61%` | `0 / 0.0 mm³` | `lite_envelope` / 全通过 | 1,635 B | 精准拦截高危 `SW1` |
| Aurora 6 层高密主板（补 `SW1`） | 259 件 / 79.80 MB | CNC | **2.91 s** | **贴形圆角双壳 + 3 侧壁开窗 + M2.5 CNC 攻丝 BOM + 内缩接口提示** | `100.0% → 100.0%` | `0 / 0.0 mm³` | `lite_envelope`（可 `--full`） / 全通过 | 1,948 B | `PASS` |

## 第三方开源真板无壳出厂门禁实测（5 块 GitHub 公开板 · 共 554 颗真实器件）

无需外部外壳 STEP，直接对 5 个公开 GitHub 嘉立创 `.epro2` 工程执行单文件 `gate-check`（完整实测明细与复现命令见 [docs/REAL_OPEN_SOURCE_BENCHMARK.md](docs/REAL_OPEN_SOURCE_BENCHMARK.md)）：

| 开源项目 | Stars | 协议 | 器件数 | 3D 覆盖率 | 实测干涉 | 门禁拦截结论 | 耗时 |
|---|---:|---|---:|---:|---:|---|---:|
| [YHorizon-Robot/YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM) | 442 | Open Source | 126 | 90.5% | 0.0 mm³ | `FAIL_INCOMPLETE_COVERAGE`（12 颗无模型） | 112.2s |
| [rhodesepass/hardware](https://github.com/rhodesepass/hardware) | 252 | CERN-OHL-P-2.0 | 147 | 24.5% | **101.551 mm³** | `FAIL_INCOMPLETE_COVERAGE`（23 颗网格漏导 + 基板干涉） | 89.6s |
| [YUAXI/HomeAssistant-PWM-Fan-Controlx4](https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4) | 59 | MIT | 64 | 0.0% | 0.0 mm³ | `FAIL_INCOMPLETE_COVERAGE`（整板缺 3D 模型阻断误判） | 72.8s |
| [Prateek-elec/single-channel-bldc-esc](https://github.com/Prateek-elec/single-channel-bldc-esc) | 0 | MIT | 131 | 84.7% | 0.0 mm³ | `FAIL_INCOMPLETE_COVERAGE`（弧线板框自愈，零误报） | 30.5s |
| [PrashantHalai-212/STM32-FLIGHT-CONTROLLER](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER) | 0 | MIT | 86 | 84.9% | 0.0 mm³ | `FAIL_INCOMPLETE_COVERAGE`（弧线板框自愈，零误报） | 28.5s |

> **关键发现**：5/5 真实第三方开源工程均存在不同程度的 3D 模型缺失或网格漏导（覆盖率 0%–90.5%），普通 3D 工具极易误报“0 干涉”；同时在真板实测中直接暴露并修复了稀疏弧线板框退化包络与嵌套冲突双重计数两项边界 Bug（`f869641`）。

## 一、项目定位与生态互补价值（与官方 `eext-pcb-enclosure-generator` 精准互补）

硬件产品化过程中，**70% 以上属于“先定结构外壳（SolidWorks/CAD），再在受限空间内画 PCB”或“结构改版压薄迫使 PCB 避让”的反向协同场景**。

经源码级调研（详见 [docs/COMPETITOR_DIFFERENTIATION.md](docs/COMPETITOR_DIFFERENTIATION.md)），嘉立创官方开源的 `easyeda/eext-pcb-enclosure-generator`（“壳作”）已出色解决了**正向 GUI 造壳（只读 PCB STEP → 浏览器生成外壳）**，但未涉及向 `.eprj3`/`.epcb2` 回写约束、沉板废板自愈、原生 DRC 闭环与无头 CLI/MCP 自动化。

`Shell2Eprj` **不重复造轮子，而是专门补齐官方生态缺失的“MCAD → `.eprj3` 反向编译与防废板回写闭环”**：深度集成嘉立创 EDA 专业版 CLI（v4.1.126+）与 `.eprj3` 明文工程，实现确定性的异形外壳反向约束编译、沉板防废板自愈与改版 ECO 回写核验，既支持工程师脱离 AI 直接作为无头确定性工具/CI 门禁运行，也提供零依赖 stdio MCP Server 与 Agent Skill 兼容多家主流大模型协同调用。

### 四大核心能力与已通过的真机实证（6 大工程案例 · 46/46 断言全绿 · 含真实 63 器件智能护膝主板）

1. **平实工程界面与双形态插件：独立中文工作台 + 嘉立创 EDA 原生 `.eext` 菜单插件（开箱即用，不敲命令）**
   - 双击根目录 **`启动_Shell2Eprj插件工作台.bat`**（或运行 `python -m shell2eprj.cli ui`）即可打开中文图形化工作台：浏览 `.eprj3` / `.epro2`（自动无损转换且**自动复制安全副本，绝不改动原工程**）、一键运行、查看 3D 交互碰撞图、定位输出目录或直接拉起嘉立创 EDA 专业版查看；
   - 同步提供按官方规范打包并在真实嘉立创 EDA 专业版 V4.1.128 桌面端实机跑通的原生插件 [eext-shell2eprj-studio_v1.2.0.eext](extension/dist/eext-shell2eprj-studio_v1.2.0.eext)（原理图 + PCB 顶部菜单直达 **「Shell2Eprj 机电闭环」**，顶部菜单 **第 1 项直达 Autopilot**，弹窗内置工作台免混合内容拦截，自动识别当前嘉立创打开的 `.eprj3` 工程），新机 10 分钟安装手册见 [docs/EEXT_INSTALL_10MIN.md](docs/EEXT_INSTALL_10MIN.md)，大白话操作指南见 [docs/USER_GUIDE_PLAIN_ZH.md](docs/USER_GUIDE_PLAIN_ZH.md)。
   - **社区听劝升级（`v0.3.0` · 导出自带四重自检拦截 `export-step`）**：针对硬件同行反馈「导出为什么没有自检」，新增导出即自检门禁——在释放 3D STEP 前自动校验 ① ISO-10303-21 实体物理健全性、② 3D 模型覆盖率红线（默认 95%）、③ **高危结构/接口器件（USB / Type-C / SW / KEY / J / CARD / ANT / ESP32 等）零漏导专项拦截**（即使整板覆盖率 ≥ 95%，漏掉任意关键开关/接口依然强制拦停）、④ 沉板基板与外壳 0 干涉；任一项不通过时拒绝产出干净 `.step`，自动隔离为 `.INCOMPLETE_DO_NOT_USE.step` 并生成自检凭证（也支持 `--board-step` 对手工已导出的 STEP 原地补做自检）。
2. **真实产品板实战与缺 3D 模型覆盖率红线防护（Case 05 8/8 + Case 06 10/10 全绿）**
   - 直接从旧版 `.epro2`（15.8 MB）无损转成 `.eprj3` 并通过 Gzip+分片突破 8 MB IPC 限制，导出 **29.6 MB** 完整整板 STEP（63/63 器件全映射、0 基板误报）；
   - 自动捕获普通紧贴外壳会触发的 **3 处真实撞壳隐患（`30.508 mm³`）**：`U22` ESP32-C3 蓝牙天线顶边外伸 `+7.28 mm`、`U19` 拨动开关（`6.90 mm` 高、左伸 `0.30 mm`、下伸 `-1.00 mm`）、`USBC3` Type-C 左伸 `0.73 mm`；在**不动 1046 条原铜线、原生 DRC 零回归错误**的前提下，外扩天线保护舱（`Y→74.58 mm`）并切出左壁接口窗，输出 3D 打印外壳（63 器件全量复验 **`0.000 mm³`**）与嘉立创原生双壳（对比图见 [case05_knee_brace_showcase.png](tests/cases/case05_smart_knee_brace/case05_knee_brace_showcase.png)）；
   - **缺模型/网格漏导覆盖率红线（Case 06）**：逐颗比对 `.epcb2` 位号表与导出 STEP 实体，精确分类 `mapped / no_model / mesh_dropped / no_height` 并生成预填封装尺寸的 `height_override.template.json`；存在未覆盖器件时强制标为 **`INCOMPLETE`（禁止误报零干涉）**；人工补充高度后按封装外形 `+0.3 mm` 余量生成保守碰撞盒并精准抓出预埋的 `U19` 顶壳碰撞（`192.754 mm³`）。
3. **外部 SolidWorks / STEP 外壳 → `.eprj3` 反向约束编译、多区限高与侧壁开窗标注（Case 02 6/6 + Case 04 9/9 + Case 06 全绿）**
   - 自动解析外部异形多阶梯外壳 `STEP`，提取闭合内腔板框（6 顶点 L 壳、**8 顶点 T 型双阶梯工业控制盒**）、M2/M3 安装孔、**多级独立低矮净高区**（`LOW_Z_1 = 3.5 mm`、`LOW_Z_2 = 6.5 mm`）以及**壳体侧壁贯穿开窗**（`shell_openings.py`：Case 01 与 Case 05 USB/开关窗 100% 识别，人为平移 `USBC3` `1.000 mm` 偏移检出误差 `0.000 mm`，文档层 `layerId=12` 标注 `format validate` 零新增错）；
   - 自动写入图层 11 锁定板框、显式多边形 `CONSTRAINT` 区域及 `DEFAULT (50 mm)` + 多组局部 `NORMAL` `HEIGHT` 规则，触发嘉立创 4.1.126 原生 `pcb_Drc.check` 精准同时拦截双区超高按键 `SW1`/`SW2`，同时放行同区低矮 Type-C `USB1` 及贴片电容 `C1..C5`。
4. **沉板接插件防废板自愈 & 改版（ECO）双向闭环（Case 01 5/5 + Case 03 8/8 全绿）**
   - 精准区分真沉板破板事故（立创 `C5354966` 割裂 `93.604 mm³` 废板残片 → 一键挖槽+重线迁出清零）与正常插脚封装（`C2765186` 零误报）；
   - 结构改版压薄顶坏器件时，支持 **分支 A（`modify-shell` 顶盖自动开窗）** 与 **分支 B（`move-component` 锁死未授权器件局部/批量挪件 + 原生 DRC 与 3D 干涉归零）**，并全部生成零 CDN 单文件离线 3D 交互 HTML 报告。

---

## 二、快速上手与一键复现

### 环境要求
- Windows + 嘉立创 EDA 专业版 `v4.1.126+`（默认路径 `D:/lceda-pro/lceda-pro.exe`，可通过 `--exe` 覆盖）
- Python 3.11+ 与 `build123d`（本机推荐用 `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python` 零配置秒开）

### 0. 零命令行图形化插件启动（最推荐）
- **独立中文工作台窗口**：直接双击仓库根目录的 **`启动_Shell2Eprj插件工作台.bat`**（或执行 `python -m shell2eprj.cli ui`），自动打开 `http://127.0.0.1:18765`。
- **嘉立创 EDA 专业版原生插件（`.eext`）**：在嘉立创 EDA `高级 (A) → 扩展管理器 (E) → 导入` 选中 [eext-shell2eprj-studio_v1.1.1.eext](extension/dist/eext-shell2eprj-studio_v1.1.1.eext)，在插件「配置」中勾选「允许外部交互」与「显示在顶部菜单」，即可在原理图与 PCB 顶部菜单 **「Shell2Eprj 机电闭环」** 一键弹出内嵌窗口并自动关联当前打开工程。
- 大白话图文操作指南：[docs/USER_GUIDE_PLAIN_ZH.md](docs/USER_GUIDE_PLAIN_ZH.md)。

### 1. 一键复现全部 6 个标准赛事与真实产品板案例（46 项真机断言 + 一页式总验收表）
```powershell
# 快速复核（<3秒：验证单元测试、MCP 握手、.eext 插件包、6 大案例落盘报告并刷新 ACCEPTANCE_SUMMARY.html）
python tests/run_full_verification.py --fast

# 完整真机端到端复验（调用嘉立创 EDA 专业版 v4.1.126 + build123d）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_full_verification.py

# 也可单独运行 Case 01-03、Case 04（双阶梯工业盒）、Case 05（智能护膝 V11）或 Case 06（覆盖率审计+侧壁开窗反推）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_all_cases.py
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case04.py
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case05_knee_brace.py
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case06_coverage_and_openings.py
```
一页式工程总验收页见 [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html) 与 [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)；离线 3D 交互碰撞体检页见 `tests/cases/*/case0*_3d_report.html`。

### 2. CLI 四大子命令
```powershell
# ① 三维防废板审计（含沉板撞基板 + 外部外壳碰撞）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli audit-3d --eprj3 <project.eprj3> --out-report audit.json

# ② 外部 SolidWorks/STEP 外壳反推板框与原生分区限高 DRC
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli import-shell --shell-step <shell.step> --eprj3 <project.eprj3> --out-report import.json

# ③ 自动沉板挖槽 + 双档外壳生成（原生 SHELL + 工业级 STEP/STL）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli build-enclosure --eprj3 <project.eprj3> --out-dir <out_dir> --out-report build.json

# ④ 改版冲突双向消解（modify-shell 改壳开窗 / move-component 局部挪件）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli resolve-conflict --eprj3 <project.eprj3> --out-dir <out_dir> --target-max-top-mm 6.0 --strategy modify-shell --out-report eco.json
```

### 3. MCP Server 与 Agent Skill 接入（多模型协同）
零第三方依赖的标准 stdio JSON-RPC 2.0 MCP Server（见 [src/shell2eprj/mcp_server.py](src/shell2eprj/mcp_server.py) 与 [skills/shell2eprj/SKILL.md](skills/shell2eprj/SKILL.md)）：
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

### 4. 多模型厂商兼容矩阵实测
一键复现跨厂商实测：
```powershell
python tests/benchmark_models.py
```
已在 **12 家全球大模型厂商**——**OpenAI (`gpt-6-luna`)、Anthropic (`claude-sonnet-5.5-low`)、Google (`gemini-4-neon`)、DeepSeek (`deepseek-v4.1-flash` & `deepseek-v4-flash[1m]`)、NVIDIA (`nemotron-3.5-lightning` & `nemotron-3.5-super-vl`)、Meta (`muse-ember-1.1`)、Xiaomi 小米 (`mimo-v2.6-flash`)、Tencent 腾讯混元 (`hy4-flash`)、Reflection AI (`beam-contributor`)、Liquid AI (`lfm-3-1.7b` 1.7B 端侧模型)、Recursive (`flint-v1.1`)、SubQ (`subq-savant-1.4`)**（另含 OpenCode 内置 `big-pickle`/`iceman`/`seaglass` 与 OpenRouter / Kilo Code / OpenAI 兼容自动切换聚合路由，**21/21 有效池 100% 3/3 严格通过**）上验证同一版本、同一套 MCP 工具集通过，并在 **智能护膝 V11 真实 63 器件主板** 上完成 **11 家不同基础模型公司**的活体 MCP 2/2 实测；内置 `src/shell2eprj/model_compat.py` 跨模型参数自愈护栏，全部 6 大真机案例 46/46 断言通过。完整测试协议、逐题提示词与日志见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)。

---

## 三、报名立项填报草稿（工具生态赛道）

> 报名页面：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem`（推荐赛道：**工具生态赛道**）
> - **项目名称（≤20 字）**：`Shell2Eprj：嘉立创板壳防废板`（19 字）
> - **已验证全球模型厂商（12 家全通，表单填满前 10 席）**：`OpenAI、Anthropic (Claude)、Google (Gemini)、DeepSeek (深度求索)、NVIDIA (英伟达)、Meta、Xiaomi (小米)、Tencent (腾讯混元)、Reflection AI、Liquid AI`（另实测全通 `Recursive、SubQ`，完整协议与日志见 [docs/VERIFIED_MODELS_ROSTER.md](docs/VERIFIED_MODELS_ROSTER.md)）

- **场景与痛点**：硬件产品化阶段 ECAD 与 MCAD 割裂导致三大高频返工：① 外部 SolidWorks 异形壳体与低矮限高区靠人工量尺寸抄进 PCB 极易偏位或漏设规则；② 沉板式 Type-C（如立创 `C5354966`）忘挖板框槽或封装内边框重线，常规 2D DRC 难以直观拦截但打样必废板；③ 改版压缩壳厚或器件换高后缺乏自动化三维实体干涉定位与双向修复闭环。
- **核心功能**：① 外部外壳 STEP → `.eprj3` 约束编译器（自动生成锁定板框、安装孔与嘉立创原生 `CONSTRAINT/HEIGHT` 分区 DRC 规则）；② 三维 B-Rep 防废板核验器（突破 8 MB IPC 限制，精准检出沉板基板残片/干涉与壳件碰撞且对正常插脚零误报，一键自动挖槽）；③ 双档外壳协同生成器（同步输出嘉立创原生 `SHELL/BOSS/SHELL_ENTITY` 与带卡扣/蜂窝散热/首层反倒角补偿的工业级 `STEP/STL`）；④ 零依赖 MCP Server 与 Agent Skill 多模型接口。
- **EDA 接入方案**：深度基于嘉立创 EDA 专业版 v4.1.126+ CLI（`open --headless`、`invoke`、`format validate`、`doc format`）与 `.eprj3`/`.epcb2` 明文记录流，通过 `CompressionStream('gzip')` + 分片桥接无损导出大尺寸整板 STEP，并调用原生 `pcb_Drc.check`、`get3DFile`、`get3DShellFile` 完成端到端复验。
- **预期交付与验证**：开源交付跨平台 Python CLI、零依赖 MCP Server、跨模型护栏 `model_compat.py`、Agent Skill、中文图形化工作台与 `.eext` 原生插件、一页式工程总验收表（[ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html) / [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)）、6 个仓库内置可一键复现的真机测试案例（含 8 顶点双阶梯工业控制盒、真实 63 器件智能护膝主板及缺模型覆盖率+侧壁开窗校验，46/46 断言已全绿通过）、零 CDN 离线 3D HTML 碰撞交互报告、多模型厂商实测报告与日志（[docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)）及演示视频分镜脚本（[docs/DEMO_VIDEO_SCRIPT.md](docs/DEMO_VIDEO_SCRIPT.md)）。

---

## 四、仓库结构

```text
shell2eprj/
├── 启动_Shell2Eprj插件工作台.bat       # 双击即开中文图形化插件工作台（0 命令行门槛）
├── README.md                          # 项目总览、快速上手与立项说明
├── LICENSE                            # MIT 开源许可证
├── CONTRIBUTING.md                    # 社区众测复现打卡与贡献指南
├── ACCEPTANCE_SUMMARY.html            # 一页式工程总验收表（6 大案例 + 多模型真板实测）
├── ACCEPTANCE_MATRIX.md               # 赛事目标验收表（6 大案例 46/46 真机断言全绿）
├── THIRD_PARTY_NOTICES.md             # 开源参考与 MIT 许可证合规声明
├── pyproject.toml                     # Python 包配置与 CLI/MCP/UI 入口
├── .github/                           # GitHub Actions 跨平台 CI 与社区复现/Bug/需求 Issue 模板
├── extension/                         # 嘉立创 EDA 专业版原生菜单插件包（含 .eext 安装包）
│   ├── extension.json                 # 官方扩展清单元数据（headerMenus.pcb 5 项菜单）
│   └── dist/                          # IIFE 入口、内嵌 iframe 面板与打包好的 .eext
├── configs/ai_clients/                # OpenCode / Claude / OpenAI Codex / Cursor / Antigravity 一键 MCP 配置
├── docs/
│   ├── USER_GUIDE_PLAIN_ZH.md         # 零门槛 3 分钟大白话图文操作手册
│   ├── EEXT_INSTALL_10MIN.md          # 嘉立创 EDA 原生 .eext 插件 10 分钟安装留证手册
│   ├── github_ideas_digest.md         # GitHub 6 仓开源设计调研报告
│   ├── COMPETITOR_DIFFERENTIATION.md  # 与官方 eext-pcb-enclosure-generator 源码级互补对比
│   ├── MULTI_MODEL_COMPATIBILITY.md   # 跨厂商多模型实测报告（含智能护膝 V11 真实 MCP 实测）
│   ├── VERIFIED_MODELS_ROSTER.md      # 12 家全球大模型厂商复现协议与验证名单
│   ├── OPUS55_REVIEW_20261211.md      # 工程终期评审与 P0/P1 落地跟踪记录
│   └── DEMO_VIDEO_SCRIPT.md           # 3 分 35 秒冲奖演示视频分镜脚本
├── skills/shell2eprj/
│   └── SKILL.md                       # AI Agent 标准化技能说明（含 5 大 MCP 工具与证据分级）
├── tools/
│   ├── package_eext.py                # 零依赖 .eext 原生插件打包器
│   ├── setup_ai_clients.py            # 各家 AI 客户端 MCP 配置文件生成器
│   ├── render_case05_showcase.py      # 智能护膝 V11 改造前后 3D 对比渲染器
│   └── sw2025_export_case04_shell.vbs # SolidWorks 2025 参数化轮廓/安装孔导出脚本（cscript）
├── src/shell2eprj/
│   ├── autopilot.py                   # v1.0 一键总闭环（CLI autopilot / MCP design_enclosure）与 <2KB 极简回执
│   ├── geom_cache.py                  # WP1 跨进程二进制盘缓存（按器件懒加载 .brep + bbox_index + LRU + 坏档自愈）
│   ├── footprint_infer.py & pkg_height_table.json # WP2 缺模三级语义分类与 IPC-7351 保守高度推断
│   ├── conformal_shell.py             # WP3 圆形/贴形圆角双壳、FDM/SLA/CNC 真实公差、彩色 SW 装配 STEP 与流形 3MF
│   ├── port_detect.py & fastener_bom.py # WP3 板边接口/按键自动开窗投影与 M2/M2.5/M3 紧固件 BOM CSV 生成器
│   ├── eprj3_io.py                    # .eprj3/.epcb2 记录流读写（含 R/ARC 板框、安装孔提取、沉板槽、原生 SHELL 与多区 HEIGHT）
│   ├── cli_bridge.py                  # JLCEDA Pro v4.1.126+ 安全无头桥接（.epro2→.eprj3 转换、Gzip+分片突破 8MB 限制）
│   ├── mcad_step.py                   # 外部外壳 STEP 逆向约束提取、三角网空间哈希加速三维 B-Rep 干涉求解与覆盖率审计
│   ├── shell_openings.py              # 壳体侧壁贯穿开窗识别、板边接口偏差校验与文档层标注回写
│   ├── enclosure_gen.py               # 传统工业增强档 build123d 外壳生成器（卡扣/蜂窝/反倒角/CCW 校正）
│   ├── report_3d_html.py              # 零 CDN 单文件离线 3D 交互碰撞体检报告生成器（含 X/Y/Z 三轴实时剖切与点击复制坐标）
│   ├── model_compat.py                # 跨模型工具调用提取、中英别名/工艺/单位自愈与纠偏护栏
│   ├── ui_server.py & ui_studio.html  # 零依赖本地中文插件工作台窗口与 .eext 伴侣 HTTP 服务（含 v1.0 Autopilot 入口）
│   ├── workflow.py                    # 端到端业务编排与 JSON/Markdown/3D HTML 三联报告器
│   ├── cli.py                         # 统一命令行接口（含 autopilot / gate-check / export-step / ui / convert-epro2）
│   └── mcp_server.py                  # 零依赖标准 stdio JSON-RPC 2.0 MCP Server（8 大工具，含 design_enclosure）
├── probes/                            # v4.1.126 底层可行性探针脚本与实测 JSON 证据
└── tests/
    ├── fixtures/                      # 内置轻量纯文本 .eprj3 测试模板（含 8 器件工业控制板）
    ├── test_geom_cache.py             # WP1 盘缓存一致性、坏档自愈与禁用开关单元测试
    ├── test_footprint_infer.py        # WP2 缺模三级语义分类与 IPC-7351 高度推断单元测试（纯标准库）
    ├── test_wp3_conformal.py          # WP3 圆形贴形壳、接口合并开窗、工艺公差、流形 3MF 与紧固件 BOM 单元测试
    ├── test_autopilot_wp4.py          # WP4 一键 Autopilot、MCP design_enclosure、<2KB 回执与三轴剖面 HTML 端到端测试
    ├── test_model_compat.py           # 跨模型容错护栏与 MCP 握手单元测试
    ├── run_all_cases.py               # Case 01-03 真机验收脚本（19/19 通过）
    ├── run_case04.py                  # Case 04 8 顶点双阶梯工业控制盒真机验收脚本（9/9 通过）
    ├── run_case05_knee_brace.py       # Case 05 真实 63 器件智能护膝 V11 主板改造实测脚本（8/8 通过）
    ├── run_case06_coverage_and_openings.py # Case 06 缺 3D 模型覆盖率审计与侧壁开窗反推实测脚本（10/10 通过）
    ├── run_full_verification.py       # 一键全量/快速复核总入口（--fast / 全真机，刷新总验收表）
    ├── benchmark_models.py            # 27 路多模型标准 3 题批量实测脚本
    ├── benchmark_real_pcb_e2e.py      # 跨 AI 真实智能护膝 V11 活体 MCP 实测脚本
    ├── record_host_model_eval.py      # 宿主直连模型低 Token 评测记账脚本
    ├── cases/                         # 六大案例 JSON/Markdown/3D HTML 报告与对比图
    └── multi_model_logs/              # 各模型厂商原始评测日志（含 real_pcb_v11/）
```

---

## 五、面向打样与售后的防废板成本账（AI 画板出厂终检价值）

无论是人工画板还是 AI 快速生成的 4–6 层高密度板，常见废板事故往往不是纯 2D 连线错误，而是**下单后才暴露的机电装配冲突**。`Shell2Eprj` 通过无壳出厂门禁（`gate-check` / `shell2eprj_gate_check`）把拦截前移到下单前：

| 典型事故环节 | 传统发现时机 | 单轮返工损耗（时间 + 直接成本） | Shell2Eprj 拦截点与证据 |
| --- | --- | --- | --- |
| 沉板接插件（如 `C5354966`）忘挖槽或板框重线 | 打样回板装配时废板 | 3–5 天 + 约 200–600 元（重打样/SMT） | B-Rep 基板残片检出（`93.604→0 mm³`）并自动挖槽 |
| 板边天线/开关/接口外伸撞壳或开窗错位 | 3D 打印/手板试装失败 | 2–5 天 + 约 150–800 元（改壳+改板） | 实测抓出真板 3 处撞壳（`30.508→0 mm³`）与 `1.000 mm` 开窗偏位 |
| 封装缺 3D 模型或 STEP 网格漏导导致的“假零干涉” | 样机合壳顶坏高器件 | 4–7 天 + 约 300–1500 元（拆焊+改模） | 覆盖率 `<95%` 强制报红 `FAIL_INCOMPLETE_COVERAGE`，补高度保守盒抓出 `192.754 mm³` |

该门禁同时暴露为标准 CLI（通过返 `0` / 阻断返 `2`）、GitHub Action 模板与零依赖 MCP 工具 `shell2eprj_gate_check`，可直接接在任意 AI 画板工具及后续嘉立创官方 Agent 下游形成「出板 → 门禁 → 修复 → 复检」质量闭环。

## 六、数据脱敏与安全声明

公开仓库仅包含开源合成测试夹具与脱敏统计报告。真实产品板（Case 05 智能护膝 V11、Case 06 覆盖率审计板）的原始原理图、BOM、Gerber 及本机路径均已剥离，仓库中不含任何密钥、账号或个人隐私信息。仓库内的 `.eprj3` 夹具均为自行绘制的合成样例，不涉及他人私有工程。

## 七、社区众测与参与方式

- 5 分钟 3 行命令复现见 [docs/QUICKSTART_5MIN.md](docs/QUICKSTART_5MIN.md)，贡献流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 复现打卡、Bug 反馈、新外壳需求可通过仓库 Issue 模板提交。
- 板壳众测复现墙在仓库 Discussions，欢迎分享真实板壳试用结果与截图。
