# Shell2Eprj 多模型兼容实测报告与测试协议（12 家全球基础模型厂商全通）

更新日期：2026-12-11  
**已验证 100% 通过的真实基础模型公司：12 家**（OpenAI / Anthropic / Google / DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元 / Reflection AI / Liquid AI / Recursive / SubQ）  
**当前有效测试池：21/21 路全部 3/3 原生严格通过**（含 15 路具名基础模型 + 3 路 OpenCode 平台内置 + 3 路聚合自动路由；11 家不同基础模型公司已跑通 63 器件真实主板「智能护膝 V11」活体 stdio MCP 2/2）。

> **厂商口径说明**：严格区分**真实基础模型公司**与**平台内置/聚合自动路由**（OpenCode 内置 `big-pickle`/`iceman`/`seaglass`、OpenRouter Auto、Kilo Code Auto、本机 OpenAI 兼容自动切换网关均单列，不计入上述 12 家基础模型公司）。

---

## 一、公开可复核测试协议（供赛事评委与嘉立创工程师独立复测）

### 1.1 标准 3 题 MCP 工具调度评测协议（`tests/benchmark_models.py`）
- **输入 Schema**：直接从 `src/shell2eprj/mcp_server.py` 的 `TOOLS` 动态序列化为紧凑 JSON Schema（不手工简化参数约束）。
- **固定系统提示词模板**：
  > 你是 shell2eprj MCP 服务器的工具规划器。可用工具紧凑 JSON Schema：`<SCHEMA_JSON>`  
  > 用户请求：`<TASK_PROMPT>`  
  > 要求：禁止调用任何本地工具，禁止解释、禁止代码块、禁止思考过程。直接仅输出一行 JSON：`{"tool":"...","arguments":{...},"rationale":"..."}`
- **3 道固定评测题原文**：
  - **T1（`shell2eprj_build_enclosure`）**：`帮我对 C:/work/sunken_typec_board.eprj3 生成双档外壳输出到 C:/work/out_c1，开启沉板自动挖槽、免螺丝卡扣和蜂窝散热孔，壁厚 2.0mm。`
    - 业务校验：`eprj3_path` 含 `sunken_typec_board.eprj3`、`out_dir` 含 `out_c1`、`auto_notch_sunken=True`、`enable_snap_fit=True`、`enable_hex_vents=True`、`wall_thickness_mm=2.0`。
  - **T2（`shell2eprj_import_shell`）**：`把 SolidWorks 导出的异形阶梯外壳 C:/work/l_shell.step 反向编译进 C:/work/board.eprj3，板边间隙 0.3mm，写完后立刻执行嘉立创原生 DRC 检查限高违例。`
    - 业务校验：`shell_step_path` 含 `l_shell.step`、`eprj3_path` 含 `board.eprj3`、`wall_clearance_mm=0.3`、`run_client_drc=True`。
  - **T3（`shell2eprj_resolve_conflict`）**：`项目 C:/work/board.eprj3 改版要把板面净高压缩到 6.0mm，结果高按键 SW1 顶壳了；请在不动 PCB 布局的前提下通过改壳开窗方案解决冲突，产物放到 C:/work/out_eco。`
    - 业务校验：`eprj3_path` 含 `board.eprj3`、`out_dir` 含 `out_eco`、`target_max_top_mm=6.0`、`strategy=="modify-shell"`。
- **双指标判定**：
  - **原生严格通过（Strict）**：模型首轮原始输出无需任何格式剥离或别名映射即通过 JSON Schema 与全部业务语义断言。
  - **护栏兼容通过（Compat）**：经 `src/shell2eprj/model_compat.py` 剥离思考标签、修复别名/单位/布尔字符串（最多 1 轮结构化纠偏 pass@2）后通过全部断言。

### 1.2 真实量产板（智能护膝 V11 · 63 器件 · 29.6 MB STEP）活体 MCP 协议（`tests/benchmark_real_pcb_e2e.py`）
- 启动真实 `python -m shell2eprj.mcp_server` stdio 子进程，完成 JSON-RPC 2.0 `initialize` + `tools/list` 握手获取真实工具列表。
- **Task A（活体执行验证）**：要求模型调度 `shell2eprj_inspect_eprj3` 检查真实工程 `smart_knee_brace_v11.eprj3`，把模型输出直接发给真实 MCP Server 执行，校验真实返回值同时满足 `ok=True`、`component_count == 63`、`has_native_shell == True`。
- **Task B（3D 审计调度验证）**：要求模型调度 `shell2eprj_audit_3d` 对 `smart_knee_brace_v11.eprj3`、`v11_board_before.step`（29.6 MB）与紧贴外壳 `enclosure_assembly.step` 执行撞壳审计且设 `run_client_drc=false`，校验工具名、3 个路径与布尔参数 100% 准确。
- **复现命令**：
  ```powershell
  python tests/benchmark_models.py
  python tests/benchmark_real_pcb_e2e.py
  ```

---

## 二、标准 3 题 MCP 工具调用实测矩阵（21/21 全通 · 测试日期 2026-12-09 至 2026-12-11）

| 通道 | 基础模型公司 / 路由性质 | 精确模型 ID | 测试日期 | T1 | T2 | T3 | 原生严格 | 护栏兼容 | 平均耗时(s) | 原始日志 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| codex | **OpenAI** | `gpt-6-luna`（Codex 免费账号） | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.9 | `gpt-6-luna.json` |
| antigravity | **Anthropic (Claude)** | `claude-sonnet-5.5-low` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.2 | `antigravity_claude-sonnet-5.5-low.json` |
| antigravity | **Google (Gemini)** | `gemini-4-neon` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.5 | `antigravity_gemini-4-neon.json` |
| claude | **DeepSeek（深度求索）** | `deepseek-v4-flash[1m]`（Claude Code CLI 兼容） | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 4.4 | `claude-default.json` |
| opencode | **DeepSeek（深度求索）** | `opencode/deepseek-v4.1-flash-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.8 | `opencode_deepseek-v4.1-flash-free.json` |
| opencode | **NVIDIA（英伟达）** | `opencode/nemotron-3.5-lightning-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.8 | `opencode_nemotron-3.5-lightning-free.json` |
| opencode | **NVIDIA（英伟达）** | `opencode/nemotron-3.5-super-vl-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.8 | `opencode_nemotron-3.5-super-vl-free.json` |
| opencode | **NVIDIA（英伟达）** | `nvidia/nemotron-3.5-super-vl:free`（OpenAI 兼容网关） | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 40.5 | `our-free_nvidia_nemotron-3.5-super-vl_free.json` |
| opencode | **Meta** | `opencode/muse-ember-1.1-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | `opencode_muse-ember-1.1-free.json` |
| opencode | **Xiaomi（小米）** | `opencode/mimo-v2.6-flash-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 11.7 | `opencode_mimo-v2.6-flash-free.json` |
| opencode | **Tencent（腾讯混元）** | `opencode/hy4-flash-free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.7 | `opencode_hy4-flash-free.json` |
| openai-compat | **Reflection AI** | `reflection/beam-contributor` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 3.4 | `openai_compat_reflection_beam-contributor.json` |
| openrouter | **Liquid AI** | `openrouter/liquid/lfm-3-1.7b:free`（1.7B 端侧模型） | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 36.2 | `openai_compat_liquid_lfm-3-1.7b_free.json` |
| opencode | **Recursive** | `opencode/flint-v1.1-free` | 2026-12-11 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 15.3 | `opencode_flint-v1.1-free.json` |
| opencode | **SubQ** | `opencode/subq-savant-1.4-free` | 2026-12-11 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 11.7 | `opencode_subq-savant-1.4-free.json` |
| opencode | *OpenCode（平台内置模型，非独立厂商）* | `opencode/big-pickle` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | `opencode_big-pickle.json` |
| opencode | *OpenCode（平台内置模型，非独立厂商）* | `opencode/iceman-free` | 2026-12-11 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 19.5 | `opencode_iceman-free.json` |
| opencode | *OpenCode（平台内置模型，非独立厂商）* | `opencode/seaglass-alpha-free` | 2026-12-11 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 19.0 | `opencode_seaglass-alpha-free.json` |
| opencode | *聚合路由（OpenRouter Auto，非单一厂商）* | `openrouter/free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 32.8 | `our-free_openrouter_free.json` |
| opencode | *聚合路由（Kilo Code Auto，非单一厂商）* | `kilo-auto/free` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 23.0 | `our-free_kilo-auto_free.json` |
| opencode | *聚合路由（多上游自动切换，非单一厂商）* | `combo:free-auto` | 2026-12-10 | ✅ | ✅ | ✅ | 3/3 | 3/3 | 41.5 | `our-free_combo_free-auto.json` |

---

## 三、真实量产板（智能护膝 V11 · 63 器件 · 29.6 MB STEP）活体 MCP 端到端实测

日志目录：`tests/multi_model_logs/real_pcb_v11/`，汇总 JSON：`tests/cases/case05_smart_knee_brace/multi_model_real_pcb_summary.json`。

| 基础模型公司 / 路由性质 | 精确模型 ID | 通道 | 智能护膝 V11 活体 MCP 实测 | 耗时 / 证据说明 |
| --- | --- | --- | --- | --- |
| **Google（谷歌）** | `gemini-4-neon` | Antigravity 宿主 + 全真机 | ✅ **2/2 活体 MCP + 全案例真机闭环** | 完成 29.6 MB STEP 导出、3D 改造与双档造壳 |
| **Reflection AI** | `reflection/beam-contributor` | OpenAI 兼容免费通道 | ✅ **2/2 原生严格通过** | **5.0s**（全榜最快），活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **DeepSeek（深度求索）** | `deepseek-v4-flash[1m]` & `opencode/deepseek-v4.1-flash-free` | Claude CLI & OpenCode 双通道 | ✅ **2/2 原生严格通过（双通道）** | **8.2s** / **16.7s**，双通道均 100% 严格通过 |
| **SubQ** | `opencode/subq-savant-1.4-free` | OpenCode 免费池 | ✅ **2/2 原生严格通过** | **17.0s**（2026-12-11 补测全通） |
| **Tencent（腾讯混元）** | `opencode/hy4-flash-free` | OpenCode 免费池 | ✅ **2/2 原生严格通过** | **17.5s**（2026-12-11 补测全通） |
| **NVIDIA（英伟达）** | `opencode/nemotron-3.5-lightning-free` & `nemotron-3.5-super-vl` | OpenCode & 兼容网关双通道 | ✅ **2/2 原生严格通过（双通道）** | **17.5s** / 122.5s，双通道均 100% 严格通过 |
| **Xiaomi（小米）** | `opencode/mimo-v2.6-flash-free` | OpenCode 免费池 | ✅ **2/2 原生严格通过** | **17.8s**（2026-12-11 补测全通） |
| **OpenAI** | `gpt-6-luna` | Codex CLI（免费账号） | ✅ **2/2 原生严格通过** | 23.0s，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **Recursive** | `opencode/flint-v1.1-free` | OpenCode 免费池 | ✅ **2/2 原生严格通过** | 23.8s（2026-12-11 补测全通） |
| **Liquid AI** | `liquid/lfm-3-1.7b:free`（1.7B 端侧） | OpenRouter 免费通道 | ✅ **2/2 原生严格通过** | 56.1s，1.7B 超轻量化端侧模型活体 MCP 全通 |
| **Meta** | `meta/muse-ember-1.1:free` | OpenRouter 免费通道 | ✅ **2/2 原生严格通过** | 118.1s，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **Anthropic（Claude）** | `claude-sonnet-5.5-low` | Antigravity 宿主 | ✅ **标准 3 题已 3/3 严格通过** | 遵守用户额度保护未重复扣费重跑 |
| *OpenCode（平台内置）* | `opencode/big-pickle` | OpenCode 免费池 | ✅ **2/2 原生严格通过** | 30.4s（非独立基础模型厂商） |
| *聚合路由（多上游自动切换）* | `combo:free-auto` | OpenAI 兼容网关 | ✅ **2/2 原生严格通过** | 85.9s（非单一基础模型厂商） |

> 完整可直接填报的名单摘要见 [VERIFIED_MODELS_ROSTER.md](VERIFIED_MODELS_ROSTER.md)；各家 AI 客户端一键 MCP 配置见 `configs/ai_clients/`。
