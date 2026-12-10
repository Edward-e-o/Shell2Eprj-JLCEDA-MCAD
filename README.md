# Shell2Eprj：面向嘉立创 `.eprj3` 的 MCAD 反向约束编译与三维防废板回写引擎

#嘉立创EDA AI生态热身赛

## 一、项目定位与生态互补价值（与官方 `eext-pcb-enclosure-generator` 精准互补）

硬件产品化过程中，**70% 以上属于“先定结构外壳（SolidWorks/CAD），再在受限空间内画 PCB”或“结构改版压薄迫使 PCB 避让”的反向协同场景**。

经源码级调研（详见 [docs/COMPETITOR_DIFFERENTIATION.md](docs/COMPETITOR_DIFFERENTIATION.md)），嘉立创官方开源的 `easyeda/eext-pcb-enclosure-generator`（“壳作”）已出色解决了**正向 GUI 造壳（只读 PCB STEP → 浏览器生成外壳）**，但未涉及向 `.eprj3`/`.epcb2` 回写约束、沉板废板自愈、原生 DRC 闭环与无头 CLI/MCP 自动化。

`Shell2Eprj` **不重复造轮子，而是专门补齐官方生态缺失的“MCAD → `.eprj3` 反向编译与防废板回写闭环”**：深度集成嘉立创 EDA 专业版 CLI（v4.1.126+）与 `.eprj3` 明文工程，实现确定性的异形外壳反向约束编译、沉板防废板自愈与改版 ECO 回写核验，既支持工程师脱离 AI 直接作为无头确定性工具/CI 门禁运行，也提供零依赖 stdio MCP Server 与 Agent Skill 兼容多家主流大模型协同调用。

### 四大核心能力与已通过的真机实证（4 大工程案例 · 28/28 断言全绿）

1. **外部 SolidWorks / STEP 外壳 → `.eprj3` 反向约束编译与原生多区限高 DRC（Case 02 6/6 + Case 04 9/9 已通过 · 核心主力）**
   - 自动解析外部异形多阶梯外壳 `STEP`，零网格误差提取闭合内腔多边形板框（如 6 顶点 L 形板框与 **8 顶点 T 型双阶梯工业控制盒**）、多个 M2/M3 安装孔与**多级独立低矮净高区**（如 `LOW_Z_1 = 3.5 mm` 电池压顶区 + `LOW_Z_2 = 6.5 mm` 散热筋压顶区）；
   - 自动写入图层 11 锁定板框、显式多边形 `CONSTRAINT` 区域及 `DEFAULT (50 mm)` + 多组局部 `NORMAL` `HEIGHT` 规则；
   - 经 `lceda-pro format validate` 零新增错误，并实测触发嘉立创 4.1.126 原生 `pcb_Drc.check` 精准同时拦截双区超高按键 `SW1`/`SW2`（误差精确到封装边界越区），同时放行同区低矮 Type-C `USB1` 及贴片电容 `C1..C5`。
2. **沉板接插件防废板核验、零误报 B-Rep 求解与自动修板框（Case 01 已通过 · 核心主力）**
   - 通过 Chromium 原生 `CompressionStream('gzip')` 流式压缩 + 超 5 MB 自动分片回传，彻底突破嘉立创 CLI 单次 `invoke` 8 MB (`RESULT_TOO_LARGE`) 返回墙，稳健导出 **7.41 MB+** 含全部真实立创 3D 器件模型的完整整板 `STEP`；
   - 基于 `build123d` / OpenCASCADE 精确区分**真实沉板破板事故**（如立创 `C5354966` `USB4500-03-0-A` 忘挖槽割裂出 `93.604 mm³` 孤立废板残片）与**正常插脚封装**（如 `C2765186` 固定脚精准落入封装孔，绝不假阳性误报）；
   - 一键在图层 11 板框切出沉板开口槽，并将已被外板框接管的封装内重叠 `layerId=11` 引导线安全迁移至文档层（`layerId=12`），消除板厂 Gerber 双重边框重线隐患，复验基板干涉归零。
3. **结构改版（ECO）碰撞双向闭环回写 PCB + 原生 DRC 复验（Case 03 已通过 · 核心主力）**
   - 可直接承接外部 SolidWorks 改版外壳或官方 `eext-pcb-enclosure-generator` 导出的外壳 `STEP`；
   - 面对壳体压薄或阶梯压顶冲突，同时提供 **分支 A（`modify-shell` 顶盖自动开窗避让，撞壳 `1 → 0`）** 与 **分支 B（`move-component` 锁死未授权器件、仅挪移冲突器件回写 `.epcb2` 并重跑嘉立创原生 DRC 与 3D 干涉全归零）**；
   - 所有报告同时生成机器可读 JSON、中文 Markdown 与离线单文件 HTML 三维碰撞体检报告，严格区分 `local_static` 与 `client_required` 证据分级。
4. **`.eprj3` 原生 3D 外壳直写与无头 CI 工业壳生成（Case 01 已通过 · 与官方正向插件互补）**
   - 在无头 CLI/CI 场景下，支持严格按官方 Schema 与 LF `|\n` 协议回写 `.epcb2` 原生 `SHELL`/`BOSS`/`SHELL_ENTITY`（经 `get3DShellFile` 实测导出 `3DShell_*_T/B.step` 与 `.stl`），以及输出带免螺丝卡扣、蜂窝散热孔与首层反倒角补偿的工业级 `STEP/STL`（整板闭环干涉 `= 0.000 mm³`）。

---

## 二、快速上手与一键复现

### 环境要求
- Windows + 嘉立创 EDA 专业版 `v4.1.126+`（默认路径 `D:/lceda-pro/lceda-pro.exe`，可通过 `--exe` 覆盖）
- Python 3.11+ 与 `build123d`（本机推荐用 `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python` 零配置秒开）

### 1. 一键复现全部 4 个标准赛事测试案例（28 项真机断言 + 离线 3D 报告）
```powershell
# 快速复核（<3秒：验证 model_compat 护栏单元测试、MCP 协议握手与已落盘 4 大案例报告/3D HTML）
python tests/run_full_verification.py --fast

# 完整真机端到端复验（调用嘉立创 EDA 专业版 v4.1.126 + build123d 重跑 Case 01-04 全部 28 项断言）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_full_verification.py

# 也可单独运行 Case 01-03 或 Case 04（8 顶点双阶梯工业控制盒）
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_all_cases.py
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python tests/run_case04.py
```
验收汇总报告见 [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)、[tests/cases/all_cases_summary.json](tests/cases/all_cases_summary.json) 与 [tests/cases/case04_multistep_industrial/case04_report.md](tests/cases/case04_multistep_industrial/case04_report.md)；零 CDN 离线 3D 交互碰撞体检页见 `tests/cases/*/case0*_3d_report.html`。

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
已在 **OpenAI (`gpt-6-luna`)、Anthropic (`claude-sonnet-5.5-low`)、Google (`gemini-4-neon`)、DeepSeek、Meta (`muse-ember-1.1`)、NVIDIA (`nemotron-3.5-lightning` & `super-vl`)、Xiaomi (小米 `mimo-v2.6-flash`)、Tencent (腾讯混元 `hy4-flash`)、OpenCode (`big-pickle`)、Our-Free 4 路免费路由（Combo / Kilo Auto / NVIDIA VL / OpenRouter）以及 Claude Code 协议兼容层** 共 **15 路模型/通道（全量测试 27 路）** 上实现同一版本、同一组 3 题 **3/3 (100%) 实测严格全通**，内置 `src/shell2eprj/model_compat.py` 跨模型参数自愈护栏（推理标签剥离、别名映射、单位转换与结构化纠偏），并在 **Google Gemini** 完成全部 3 大端到端真机案例验收（19/19 断言通过）。详见 [docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)。

---

## 三、报名立项填报草稿（工具生态赛道）

> 报名页面：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem`（推荐赛道：**工具生态赛道**）

- **场景与痛点**：硬件产品化阶段 ECAD 与 MCAD 割裂导致三大高频返工：① 外部 SolidWorks 异形壳体与低矮限高区靠人工量尺寸抄进 PCB 极易偏位或漏设规则；② 沉板式 Type-C（如立创 `C5354966`）忘挖板框槽或封装内边框重线，常规 2D DRC 难以直观拦截但打样必废板；③ 改版压缩壳厚或器件换高后缺乏自动化三维实体干涉定位与双向修复闭环。
- **核心功能**：① 外部外壳 STEP → `.eprj3` 约束编译器（自动生成锁定板框、安装孔与嘉立创原生 `CONSTRAINT/HEIGHT` 分区 DRC 规则）；② 三维 B-Rep 防废板核验器（突破 8 MB IPC 限制，精准检出沉板基板残片/干涉与壳件碰撞且对正常插脚零误报，一键自动挖槽）；③ 双档外壳协同生成器（同步输出嘉立创原生 `SHELL/BOSS/SHELL_ENTITY` 与带卡扣/蜂窝散热/首层反倒角补偿的工业级 `STEP/STL`）；④ 零依赖 MCP Server 与 Agent Skill 多模型接口。
- **EDA 接入方案**：深度基于嘉立创 EDA 专业版 v4.1.126+ CLI（`open --headless`、`invoke`、`format validate`、`doc format`）与 `.eprj3`/`.epcb2` 明文记录流，通过 `CompressionStream('gzip')` + 分片桥接无损导出大尺寸整板 STEP，并调用原生 `pcb_Drc.check`、`get3DFile`、`get3DShellFile` 完成端到端复验。
- **预期交付与验证**：开源交付跨平台 Python CLI、零依赖 MCP Server、跨模型护栏 `model_compat.py`、Agent Skill、中文文档、目标验收表（[ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md)）、4 个仓库内置可一键复现的真机测试案例（含 8 顶点双阶梯 8 器件工业控制盒，28/28 断言已全绿通过）、零 CDN 离线 3D HTML 碰撞交互报告、多模型厂商实测报告与日志（[docs/MULTI_MODEL_COMPATIBILITY.md](docs/MULTI_MODEL_COMPATIBILITY.md)）及演示视频分镜脚本（[docs/DEMO_VIDEO_SCRIPT.md](docs/DEMO_VIDEO_SCRIPT.md)）。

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
│   ├── COMPETITOR_DIFFERENTIATION.md  # 与官方 eext-pcb-enclosure-generator 源码级互补对比
│   ├── MULTI_MODEL_COMPATIBILITY.md   # 27 路跨厂商模型兼容实测报告（15 路 3/3 满贯）
│   └── DEMO_VIDEO_SCRIPT.md           # 3 分 30 秒冲奖演示视频分镜脚本
├── skills/shell2eprj/
│   └── SKILL.md                       # AI Agent 标准化技能说明（含证据分级规范）
├── tools/
│   └── sw2025_export_case04_shell.vbs # SolidWorks 2025 参数化轮廓/安装孔导出脚本（cscript）
├── src/shell2eprj/
│   ├── eprj3_io.py                    # .eprj3/.epcb2 记录流读写（LF 规范、沉板槽、原生 SHELL 与多区 HEIGHT 规则）
│   ├── cli_bridge.py                  # JLCEDA Pro v4.1.126+ 安全无头桥接（Gzip+分片突破 8MB 导出限制与超时重试）
│   ├── mcad_step.py                   # 外部外壳 STEP 逆向约束提取与三维 B-Rep 防废板干涉求解器
│   ├── enclosure_gen.py               # 工业增强档 build123d 外壳与 8 顶点双阶梯壳生成器（卡扣/蜂窝/反倒角/CCW 校正）
│   ├── report_3d_html.py              # 零 CDN 单文件离线 3D 交互碰撞体检报告生成器
│   ├── model_compat.py                # 跨模型工具调用提取、别名/单位自愈与中英双语纠偏护栏
│   ├── workflow.py                    # 四大端到端业务编排与 JSON/Markdown/3D HTML 三联报告器
│   ├── cli.py                         # 统一命令行接口
│   └── mcp_server.py                  # 零依赖标准 stdio JSON-RPC 2.0 MCP Server
├── probes/                            # v4.1.126 底层可行性探针脚本与实测 JSON 证据
└── tests/
    ├── fixtures/                      # 内置轻量纯文本 .eprj3 测试模板（含 8 器件工业控制板）
    ├── test_model_compat.py           # 跨模型容错护栏与 MCP 握手单元测试
    ├── run_all_cases.py               # Case 01-03 真机验收脚本（19/19 通过）
    ├── run_case04.py                  # Case 04 8 顶点双阶梯工业控制盒真机验收脚本（9/9 通过）
    ├── run_full_verification.py       # 一键全量/快速复核总入口（--fast / 全真机）
    ├── benchmark_models.py            # 多模型厂商兼容批量实测脚本
    ├── record_host_model_eval.py      # 宿主直连模型低 Token 评测记账脚本
    ├── cases/                         # 四大案例 JSON/Markdown/3D HTML 报告与汇总 JSON
    └── multi_model_logs/              # 各模型厂商原始评测日志
```
