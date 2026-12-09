# Shell2Eprj：面向嘉立创 `.eprj3` 与 SolidWorks/STEP 的板壳双向编译与三维防废板核验引擎

#嘉立创EDA AI生态热身赛

## 一、项目定位与核心技术亮点（JLCEDA Pro v4.1.126 全真机通过）

`Shell2Eprj` 面向硬件研发中**“电路板（ECAD）与结构外壳（MCAD）互相卡死、沉板接插件忘挖槽导致打样废板、改版换料顶壳返工”**的真实工程痛点，深度结合**嘉立创 EDA 专业版 CLI（v4.1.126+）与 `.eprj3` 明文工程格式**，构建了确定性的板壳双向编译、三维 B-Rep 防废板干涉求解与双档外壳生成工具链，并提供零依赖标准 stdio **MCP Server** 与 **Agent Skill**，兼容多家主流大模型协同调用。

### 四大核心能力与已通过的真机实证（19/19 断言全绿）

1. **沉板接插件防废板核验与零误报 B-Rep 求解（Case 01 已通过）**
   - 通过 Chromium 原生 `CompressionStream('gzip')` 流式压缩 + 超 5 MB 自动分片回传，彻底突破嘉立创 CLI 单次 `invoke` 8 MB (`RESULT_TOO_LARGE`) 返回墙，稳健导出 **7.41 MB+** 含全部真实立创 3D 器件模型的完整整板 `STEP`；
   - 基于 `build123d` / OpenCASCADE 精确区分**真实沉板破板事故**（如立创 `C5354966` `USB4500-03-0-A` 忘挖槽割裂出 `93.604 mm³` 孤立废板残片）与**正常插脚封装**（如 `C2765186` 固定脚精准落入封装孔，绝不假阳性误报）；
   - 一键在图层 11 板框切出沉板开口槽，并将已被外板框接管的封装内重叠 `layerId=11` 引导线安全迁移至文档层（`layerId=12`），消除板厂 Gerber 双重边框重线隐患，复验基板干涉归零。
2. **外部 SolidWorks / STEP 外壳 → `.eprj3` 约束编译器与原生限高 DRC（Case 02 已通过）**
   - 自动解析异形阶梯外壳 `STEP`，零网格误差提取闭合内腔多边形板框（如 6 顶点 L 形板框）、M2/M3 安装孔与低矮阶梯净高区；
   - 自动写入图层 11 锁定板框、显式多边形 `CONSTRAINT` 区域及 `DEFAULT (50 mm)` + 局部 `NORMAL` `HEIGHT` 规则；
   - 经 `lceda-pro format validate` 零新增错误，并实测触发嘉立创 4.1.126 原生 `pcb_Drc.check` 精准拦截低矮区超高按键 `SW1`（`566.9 mil > 137.8 mil`）同时放行同区低矮 Type-C `USB1`。
3. **`.eprj3` 原生 3D 外壳直写 + 工业增强版 `STEP/STL` 双档生成（Case 01 已通过）**
   - **原生档**：严格按官方 Schema 与 LF `|\n` 协议写出 `SHELL`（上下壳 `T&B`）、`BOSS`（M3 螺丝柱/沉头）与 `SHELL_ENTITY`（侧开孔），通过 `get3DShellFile` 由嘉立创引擎成功生成并解压导出 `3DShell_*_T/B.step` 与 `.stl`（可在 EDA 内直接 3D 预览和外壳下单）；
   - **工业增强档**：基于 `build123d` 输出 SolidWorks 可编辑的精确 B-Rep `STEP` 与 3D 打印 `STL`，吸收 `x0pherl/b3dkit`（MIT）公差优先理念，内置**自动 CCW 逆时针板框校正、免螺丝卡扣、顶盖六边形蜂窝散热孔及 3D 打印首层象脚反倒角公差补偿**，整板闭环静态干涉 `= 0.000 mm³`。
4. **异常与改版冲突双向闭环（Case 03 已通过）+ 诚实证据分级**
   - 面对壳体压薄或阶梯压顶冲突，同时提供 **分支 A（`modify-shell` 顶盖自动开窗避让，撞壳 `1 → 0`）** 与 **分支 B（`move-component` 锁死未授权器件、仅挪移冲突器件并重跑原生 DRC 与 3D 干涉全归零）**；
   - 所有报告同时生成机器可读 JSON 与中文 Markdown，严格遵循 `local_static`（本地确定性几何证据）与 `client_required`（必须经嘉立创客户端复验）双层证据分级，绝不把本地静态检查伪装成整板可制造通过。

---

## 二、快速上手与一键复现

### 环境要求
- Windows + 嘉立创 EDA 专业版 `v4.1.126+`（默认路径 `D:/lceda-pro/lceda-pro.exe`，可通过 `--exe` 覆盖）
- Python 3.11+ 与 `build123d`（本机推荐用 `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python` 零配置秒开）

### 1. 一键跑通全部 3 个标准赛事测试案例（19 项真机断言）
```powershell
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_all_cases.py
```
验收汇总报告见 [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) 与 [tests/cases/all_cases_summary.json](tests/cases/all_cases_summary.json)。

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
已在 **DeepSeek、Xiaomi (小米 MiMo)、Tencent (腾讯混元 HY4)、NVIDIA (Nemotron)、SubQ、Our-Free/Kilo、Recursive** 共 7 家模型上完成同一版本、同一组 3 题的 MCP Schema 协议实测（6 家 100% 通过，总通过率 `19/21 = 90.5%`），并在 **Google Gemini** 完成全部 3 大端到端真机案例验收。详见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)。

---

## 三、报名立项填报草稿（工具生态赛道）

> 报名页面：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem`（推荐赛道：**工具生态赛道**）

- **场景与痛点**：硬件产品化阶段 ECAD 与 MCAD 割裂导致三大高频返工：① 外部 SolidWorks 异形壳体与低矮限高区靠人工量尺寸抄进 PCB 极易偏位或漏设规则；② 沉板式 Type-C（如立创 `C5354966`）忘挖板框槽或封装内边框重线，常规 2D DRC 难以直观拦截但打样必废板；③ 改版压缩壳厚或器件换高后缺乏自动化三维实体干涉定位与双向修复闭环。
- **核心功能**：① 外部外壳 STEP → `.eprj3` 约束编译器（自动生成锁定板框、安装孔与嘉立创原生 `CONSTRAINT/HEIGHT` 分区 DRC 规则）；② 三维 B-Rep 防废板核验器（突破 8 MB IPC 限制，精准检出沉板基板残片/干涉与壳件碰撞且对正常插脚零误报，一键自动挖槽）；③ 双档外壳协同生成器（同步输出嘉立创原生 `SHELL/BOSS/SHELL_ENTITY` 与带卡扣/蜂窝散热/首层反倒角补偿的工业级 `STEP/STL`）；④ 零依赖 MCP Server 与 Agent Skill 多模型接口。
- **EDA 接入方案**：深度基于嘉立创 EDA 专业版 v4.1.126+ CLI（`open --headless`、`invoke`、`format validate`、`doc format`）与 `.eprj3`/`.epcb2` 明文记录流，通过 `CompressionStream('gzip')` + 分片桥接无损导出大尺寸整板 STEP，并调用原生 `pcb_Drc.check`、`get3DFile`、`get3DShellFile` 完成端到端复验。
- **预期交付与验证**：开源交付跨平台 Python CLI、零依赖 MCP Server、Agent Skill、中文文档、目标验收表（[ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)）、3 个仓库内置可一键复现的真机测试案例（19/19 断言已全绿通过）、多模型厂商实测报告与日志（[docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)）及演示视频。

---

## 四、仓库结构

```text
shell2eprj/
├── README.md                          # 项目总览、快速上手与立项说明
├── ACCEPTANCE_MATRIX.md               # 赛事目标验收表（G1-G5 全部真机核验）
├── THIRD_PARTY_NOTICES.md             # 开源参考与 MIT 许可证合规声明
├── pyproject.toml                     # Python 包配置与 CLI/MCP 入口
├── docs/
│   ├── github_ideas_digest.md         # GitHub 6 仓开源设计调研报告
│   └── MULTI_MODEL_COMPATIBILITY.md   # 多模型厂商兼容实测报告
├── skills/shell2eprj/
│   └── SKILL.md                       # AI Agent 标准化技能说明（含证据分级规范）
├── src/shell2eprj/
│   ├── eprj3_io.py                    # .eprj3/.epcb2 记录流读写（LF 规范、沉板槽、原生 SHELL 与分区 HEIGHT 规则）
│   ├── cli_bridge.py                  # JLCEDA Pro v4.1.126+ 安全无头桥接（Gzip+分片突破 8MB 导出限制）
│   ├── mcad_step.py                   # 外部外壳 STEP 逆向约束提取与三维 B-Rep 防废板干涉求解器
│   ├── enclosure_gen.py               # 工业增强档 build123d 外壳生成器（卡扣/蜂窝散热/首层反倒角/CCW 校正）
│   ├── workflow.py                    # 四大端到端业务编排与 JSON/Markdown 分级报告器
│   ├── cli.py                         # 统一命令行接口
│   └── mcp_server.py                  # 零依赖标准 stdio JSON-RPC 2.0 MCP Server
├── probes/                            # v4.1.126 底层可行性探针脚本与实测 JSON 证据
└── tests/
    ├── fixtures/                      # 内置轻量纯文本 .eprj3 测试模板（可直接复现）
    ├── run_all_cases.py               # 三大标准赛事测试案例一键验收脚本
    ├── benchmark_models.py            # 多模型厂商兼容实测脚本
    ├── cases/                         # 三大案例双报告与总验收 JSON
    └── multi_model_logs/              # 各模型厂商原始评测日志
```
