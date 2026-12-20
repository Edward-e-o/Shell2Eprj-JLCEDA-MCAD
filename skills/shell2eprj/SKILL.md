---
name: shell2eprj
description: 嘉立创 EDA 专业版 (.eprj3 / CLI v4.1.126+) 与 SolidWorks/STEP 外壳双向编译、沉板器件防废板三维干涉核验及双档外壳生成技能。适用于从 STEP 外壳反推异形板框与分区限高 DRC、检查沉板 Type-C 撞基板或器件顶壳、生成原生 SHELL 或带卡扣/蜂窝散热/首层反倒角的工业级 STEP/STL 外壳。
---

# Shell2Eprj Agent Skill

## 核心边界与诚实分级（Local-Static vs Client-Required）

遵循证据分级原则，任何报告都严格区分两类结论：
1. **`local-static`（本地几何与格式层确定性证据）**：
   - `.epcb2` 记录语法、单位换算（`1 mil = 0.0254 mm`）与板框闭合性；
   - `build123d` OpenCASCADE B-Rep 精确三维实体布尔求交体积（`mm³`）：`器件 ∩ PCB 基板`（沉板器件忘挖槽防废板）与 `器件 ∩ 外壳`（顶壳/偏位碰撞）；
   - 生成外壳 `STEP/STL` 的流形闭合性、首层象脚反倒角补偿与上下壳静态零干涉。
2. **`client-required`（必须经嘉立创 EDA 专业版 v4.1.126+ 客户端复验的证据）**：
   - `lceda-pro format validate --file <PCB1.epcb2>` 官方 Schema 校验零新增错误；
   - `eda.pcb_Drc.check(true, false, true)` 原生电气间距与分区 `HEIGHT` 限高 DRC 复核；
   - `eda.pcb_ManufactureData.get3DFile` / `get3DShellFile` 客户端真实三维装配与原生外壳编译导出。

## 标准 CLI 命令入口

在项目根目录使用 `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli` 调用：

0. **`v1.0.0` 首选一键总闭环（`autopilot`：盘缓存体检 + 三级缺模推断 + 圆形/圆角贴形外壳 + 自动开窗 + 真实工艺公差 + 流形 3MF + 彩色 SW 装配 STEP + 紧固件 BOM + 三轴剖面 3D HTML + `<2KB` 回执）**
   ```bash
   uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli autopilot \
     --eprj3 <path/to/project.eprj3> \
     --process fdm \
     --out-dir <path/to/out_autopilot>
   ```

1. **三维防废板核验（含沉板器件撞基板 + 外壳干涉）**
   ```bash
   uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli audit-3d \
     --eprj3 <path/to/project.eprj3> \
     --shell-step <optional/shell.step> \
     --out-report <report.json>
   ```
2. **外部 SolidWorks/STEP 外壳 → 编译写入 `.eprj3` 板框、安装孔与原生分区限高 DRC**
   ```bash
   uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli import-shell \
     --shell-step <path/to/external_shell.step> \
     --eprj3 <path/to/project.eprj3> \
     --run-drc
   ```
3. **从 `.eprj3` 双档生成外壳（嘉立创原生 `SHELL` + 工业级卡扣/蜂窝/反倒角 `STEP/STL`）**
   ```bash
   uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli build-enclosure \
     --eprj3 <path/to/project.eprj3> \
     --auto-notch-sunken \
     --out-dir <path/to/out_enclosure>
   ```
4. **改版冲突自动修复（`--strategy modify-shell` 改壳开窗/抬高，或 `--strategy move-component` 锁死其余器件仅挪移冲突器件并重跑 DRC）**
   ```bash
   uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli resolve-conflict \
     --eprj3 <path/to/project.eprj3> \
     --strategy move-component \
     --out-report <repair_report.json>
   ```
5. **旧版 `.epro2` 无损转换 & 启动中文图形化插件工作台**
   ```bash
   python -m shell2eprj.cli convert-epro2 --epro2 <old.epro2> --out-dir <out_eprj3_dir>
   python -m shell2eprj.cli ui   # 启动 http://127.0.0.1:18765 中文窗口兼嘉立创 .eext 插件本地后端
   ```

## 标准 MCP 工具清单（零依赖 stdio JSON-RPC 2.0，支持所有主流 AI 客户端）

- `design_enclosure(eprj3_path, out_dir?, process?, board_step_path?)`：**`v1.0.0` 首选单轮闭环入口**（≤4 参数、返回严格 `<2KB` 极简 JSON 回执，专为国产/免费大模型防爆上下文设计；`process` 支持 `fdm` / `sla` / `cnc` 真实几何公差与紧固件 BOM）；
- `shell2eprj_inspect_eprj3(eprj3_path)`：毫秒级静态读取 `.eprj3`/`.epcb2` 板框尺寸、全部器件数、原生 3D 外壳与限高约束；
- `shell2eprj_audit_3d(eprj3_path, shell_step_path?, board_step_path?, run_client_drc?)`：整板 3D B-Rep 沉板/撞壳审计；
- `shell2eprj_import_shell(shell_step_path, eprj3_path, wall_clearance_mm?, run_client_drc?)`：外部壳体 STEP 反向编译板框、安装孔与限高 DRC；
- `shell2eprj_build_enclosure(eprj3_path, out_dir, auto_notch_sunken?, enable_snap_fit?, enable_hex_vents?, wall_thickness_mm?)`：自动沉板挖槽 + 原生/3D 打印双档造壳；
- `shell2eprj_resolve_conflict(eprj3_path, out_dir, target_max_top_mm, strategy, shell_step_path?)`：改版撞壳双向自愈闭环。
- `shell2eprj_gate_check(eprj3_path, out_dir, shell_step_path?, min_coverage_ratio?, height_overrides_path?)`：无壳一键出厂门禁——单文件输入，自动补保守默认外壳、跑 3D 覆盖率与干涉红线审计，输出 gate_report.json / gate_report.md / gate_report.html。

一键接入配置见 `configs/ai_clients/`（支持 OpenCode、Claude、OpenAI Codex、Gemini/Antigravity、Cursor、Cline）。
