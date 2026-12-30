# Shell2Eprj：嘉立创板壳防废板

MIT License · Python 3.11+ · 当前版本 `v3.0-rc` · 仓库 `Edward-e-o/Shell2Eprj-JLCEDA-MCAD`

#嘉立创EDA AI生态热身赛 · 赛道方向：**板壳结构协同助手**

> **诚实边界声明**：本工具编译的是机、电、热、结构约束和可制造 PCB 布局骨架，不做铜线自动布线，也不生成原理图；产出的 `.eprj3` 可直接在嘉立创 EDA 专业版中打开继续手工或 AI 辅助布线。温升采用一维集总热阻网络估算（默认温升误差带 `±25%` 且最低 `±2.0°C`，经单点实测标定后可收窄至 `≤10%`，不构成三维 CFD 联合仿真）。每项能力均配一条可复现命令，每个参数均标注一手来源（[docs/SOURCES.md](docs/SOURCES.md)）或标为外置可覆盖项（[config/materials_override.json](config/materials_override.json) / [config/pricing_override.json](config/pricing_override.json)）。

`Shell2Eprj` 是面向嘉立创 EDA 专业版 `.eprj3`/`.epro2` 明文工程的机电热板壳协同编译器与防废板回写插件。与嘉立创官方正向造壳扩展 `eext-pcb-enclosure-generator`（“壳作”）互补，覆盖**整机指标正向骨架生成**、**4 方案机电热 Pareto 权衡（超 HDT 硬约束门禁）**、**持续改版增量 ECO 与 MCAD 归属锁**、**3D 干涉与插拔包络自动自愈**以及**外部外壳反推 PCB 限高 DRC**。

![Shell2Eprj v2.0 实测总览](docs/screenshots/v20_compiler_overview.png)

## 30 秒快速上手

```powershell
# [v3.0] 1. 整机指标正向生成可制造 .eprj3 PCB 骨架（板框/M3孔/PROHIBIT/限高/开窗/TIM）+ 4 方案外壳与 2→0 溢出重排
python -m shell2eprj.cli co-design --input tests/cases/case08_codesign_overflow/codesign_input.json --out-dir out_codesign --auto-relocate

# [v3.0] 2. 对任意 .eprj3 求解 4 方案机电热 Pareto 前沿（支持极限缩体 --shrink-pct 20 与功耗倍增 --power-mult 2.0）
python -m shell2eprj.cli pareto --eprj3 tests/fixtures/industrial_controller_board/industrial_controller_board.eprj3 --out-dir out_pareto

# [v3.0] 3. 单点热电偶实测标定（5Ω/4V≈3W 电阻实测 T_src/T_case/T_amb，计算 k_cal 并校验标定后误差 ≤10%）
python -m shell2eprj.cli calibrate --input <thermal_calibration.json> --out-dir out_cal

# 4. 一键造壳与全量体检（贴形/圆形双壳 + 插拔包络 + DfAM 与报价 + shell.lock.json + <2 KB 回执）
python -m shell2eprj.cli autopilot --eprj3 <your_board.eprj3> --process fdm

# 5. WP5 增量改版编译与 MCAD 特征锁审批（命中 .brep 缓存，保护锁定特征）
python -m shell2eprj.cli eco --eprj3 <your_board.eprj3> --out-dir <out_dir>

# 6. WP6 ECIP 撞壳自动自愈（最多 3 轮确定性归零干涉，输出可回放 heal_trace.json）
python -m shell2eprj.cli heal --eprj3 <your_board.eprj3> --process fdm

# 7. 带四重自检导出 3D STEP（缺高危开关/接口或覆盖率不足自动隔离拦截）
python -m shell2eprj.cli export-step --project <your_board.eprj3>

# 8. 下单前无壳体检门禁（仅需单个工程文件，适合人工出厂检查或 CI 集成）
python -m shell2eprj.cli gate-check --project <your_board.eprj3>

# 9. 打开中文图形化插件工作台（Windows 可直接双击根目录 启动_Shell2Eprj插件工作台.bat）
python -m shell2eprj.cli ui

# 10. 运行快速自动化验收套件（全部单元测试 + WP5–WP13 + MCP 容错 + 8 案例与基线复核）
python tests/run_full_verification.py --fast
```

> 目标验收表与逐项运行证据见 [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)；6 块开源大板 813 器件全量 v3.0 Pareto 实测基线见 [docs/V30_6BOARDS_PARETO_BASELINE.md](docs/V30_6BOARDS_PARETO_BASELINE.md)；5 分钟复现步骤见 [docs/QUICKSTART_5MIN.md](docs/QUICKSTART_5MIN.md)。

## v3.0 核心升级（WP9–WP13 机电热协同与正向骨架编译）

| 模块 | 实现文件与入口 | 核心能力与量化实测证据 |
| --- | --- | --- |
| **WP9 1D 热阻网络** | [thermal_physics.py](src/shell2eprj/thermal_physics.py) · [docs/SOURCES.md](docs/SOURCES.md) | 识别功率器件 + 多层 PCB 扩展热阻 + Churchill-Chu 自然对流 + 辐射 + 浮力烟囱双口通流 + CNC Al6061 一体 TIM 凸台并联导热；强制附带温升 `±25%`（`≥±2.0°C`）误差带与超 HDT 报警 |
| **WP10 结构力学与阶梯 B-Rep** | [structural_mechanics.py](src/shell2eprj/structural_mechanics.py) · [conformal_shell.py](src/shell2eprj/conformal_shell.py) | BASF 悬臂梁卡扣（含 FDM 各向异性折减 `k_aniso=0.65`，CNC 自动回退纯螺钉）+ Roark 30 N 顶盖挠度与避障加强筋 + 阶梯缩体屋顶 + `.epcb2` 原生 `PROHIBIT` / `TIM` 写回（5/5 B-Rep 单测通过） |
| **WP11 四方案机电热 Pareto** | [pareto_coopt.py](src/shell2eprj/pareto_coopt.py) · CLI `pareto` / MCP `pareto` | 并行求解 `S1_ULTRA_COMPACT` / `S2_CHIMNEY_VENTED` / `S3_AL6061_TIM_COLD` / `S4_MOLD_READY_DFM`，严格剔除超 HDT 或撞壳不可行解；塑料 5000 件标「转注塑」，CNC 保持金属批价；已在 **6 块公开开源真板（813 器件，24 组真 B-Rep 壳体）** 完成基线 + 缩体 `-20%` / 功耗 `×2` / 接口重排实测（[基线报告](docs/V30_6BOARDS_PARETO_BASELINE.md)） |
| **WP12 离线 STL 热力 3D HTML** | [report_3d_html.py](src/shell2eprj/report_3d_html.py) | 纯标准库解析降采样真实 STL 网格 + X/Y/Z 三轴剖切 + 器件稳态热力场 + Pareto 对比矩阵 + `ASSUMED` 外置参数黄色标注与 `±20%` 敏感度提示 |
| **WP13 整机正向协同与热标定** | [co_design.py](src/shell2eprj/co_design.py) · [calibrate.py](src/shell2eprj/calibrate.py) · CLI `co-design` / `calibrate` | ① 确定性输入 `codesign_input.json` → 逐字节可复现 `.eprj3` 骨架（板框、安装孔、PROHIBIT 禁布区、限高、开窗与 TIM 标注，通过 `lceda-pro format validate` 0 错误）+ 短边溢出 `2 → 0` 自动重排 + 4 方案外壳（`<2 KB` 回执，详见公开 Case 08）；② 外置 `config/*_override.json` 与单点热电偶标定工具（`≤10%` 门禁） |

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

自动化验证基线：6 大真机工程案例 **46/46 断言全绿** + **32 项 v2.0（WP5–WP8）单元测试通过** + 跨模型参数容错护栏（一页式验收表见 [ACCEPTANCE_SUMMARY.html](ACCEPTANCE_SUMMARY.html) / [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)）。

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
5. **运行环境要求**：无 CAD 内核环境（如普通 Linux/Windows CI）可直接运行 WP5 差分、WP6 策略单测、WP7 解析核验、WP8 DfAM 与报价、WP2 语义缺模及 MCP 护栏；需要生成三维 STEP/STL/3MF 或调用嘉立创原生 DRC 时，需 Windows 下的嘉立创 EDA 专业版 `v4.1.126+` 与 `build123d`。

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
| [docs/V30_6BOARDS_PARETO_BASELINE.md](docs/V30_6BOARDS_PARETO_BASELINE.md) | 6 块开源真板 813 器件全量 v3.0 Pareto 实测基线 |
| [docs/SOURCES.md](docs/SOURCES.md) | 工程公式、材料 TDS 与外置 `ASSUMED` 覆盖配置溯源 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 社区众测复现打卡与贡献流程 |

<details>
<summary>展开查看仓库核心目录结构</summary>

```text
shell2eprj/
├── 启动_Shell2Eprj插件工作台.bat          # Windows 中文插件工作台快捷入口
├── extension/                             # 嘉立创 EDA 专业版 .eext 插件源码与安装包（v2.0.0）
├── src/shell2eprj/
│   ├── autopilot.py                       # 一键全量闭环与 <2 KB 回执
│   ├── eco_diff.py                        # WP5 语义差分与 shell.lock.json 归属仲裁
│   ├── ecip_heal.py                       # WP6 ECIP 碰撞确定性自愈与轨迹记录
│   ├── mating_envelope.py                 # WP7 9 类接插件插拔与线束弯折包络
│   ├── dfam_quote.py                      # WP8 纯标准库 STL DfAM 与立创五工艺参考估价
│   ├── conformal_shell.py                 # 贴形/圆形双壳、.brep 增量缓存、彩色 STEP 与 3MF
│   ├── eprj3_io.py & cli_bridge.py        # .eprj3/.epcb2 明文读写与嘉立创 CLI 桥接
│   ├── mcad_step.py & geom_cache.py       # 外部外壳反推、盘缓存与三维 B-Rep 干涉计算
│   ├── footprint_infer.py & shell_openings.py # 缺模语义分级推断与侧壁开窗偏差校验
│   ├── report_3d_html.py                  # 零外链离线 3D 报告（含三轴剖切与插拔包络图层）
│   ├── ui_server.py & ui_studio.html      # 中文插件工作台与 .eext 伴侣服务
│   ├── cli.py & mcp_server.py & model_compat.py # CLI、stdio MCP Server 与跨模型容错护栏
├── tools/                                 # .eext 打包器、AI 客户端配置生成与总览图渲染脚本
├── tests/                                 # 6 大真机案例脚本与 WP1–WP8 自动化单元测试套件
└── docs/                                  # 安装手册、实测基准、多模型报告与竞品对比
```

</details>

## 数据脱敏与开源合规声明

公开仓库仅包含开源合成测试夹具与脱敏统计报告；真实产品板（Case 05 智能护膝 V11、Case 06 覆盖率审计板）的原始原理图、BOM、Gerber 及本机路径均已剥离，不含任何密钥、账号或个人隐私信息。项目按 MIT 协议开源，第三方开源参考详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
