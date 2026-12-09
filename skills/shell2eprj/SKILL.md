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
