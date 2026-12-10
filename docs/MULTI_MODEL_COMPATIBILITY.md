# shell2eprj 多模型工具调用兼容性报告

生成时间：2026-12-10　实测模型厂商：8 家明确具名公司（OpenAI / Anthropic / Google / DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元）全部 100% 通过　总测试路线：27 路（15 路 3/3 全通）

> **厂商口径说明**：下表严格区分**基础模型公司**（OpenAI、Anthropic、Google、DeepSeek、NVIDIA、Meta、小米、腾讯混元、Reflection AI、Liquid AI、Particle AI 等）与**聚合自动路由**（OpenRouter Auto、Kilo Code Auto、本机 OpenAI 兼容自动切换网关——此类聚合路由会动态分派不同上游模型，**不计入基础模型厂商数量**，仅作 OpenAI 兼容网关适配实测）。其中本机网关挂载的 `nvidia/nemotron-3.5-super-vl:free` 归属公司为 **NVIDIA（英伟达）**。

判定：**原生严格通过** = 原始输出即完全符合 Schema 且无多余格式；**护栏兼容通过** = 经 `shell2eprj.model_compat` 归一化后可用且业务预期全中（含单轮 pass@2 纠偏）。

| 通道 | 厂商 | 精确模型 ID（含实测响应模型）| T1 | T2 | T3 | 原生严格通过 | 护栏兼容通过 | 平均耗时(s) | 状态与备注 | 日志 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| codex | OpenAI (Codex) | `gpt-6-luna → gpt-6-luna` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.9 | 正常 | `gpt-6-luna.json` |
| claude | Claude Code CLI (协议兼容) | `claude-default → deepseek-v4-flash[1m]` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 4.4 | 正常 | `claude-default.json` |
| opencode | DeepSeek | `opencode/deepseek-v4.1-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.8 | 正常 | `opencode_deepseek-v4.1-flash-free.json` |
| opencode | Xiaomi (小米) | `opencode/mimo-v2.6-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 11.7 | 正常 | `opencode_mimo-v2.6-flash-free.json` |
| opencode | Tencent (腾讯混元) | `opencode/hy4-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.7 | 正常 | `opencode_hy4-flash-free.json` |
| opencode | NVIDIA | `opencode/nemotron-3.5-lightning-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.8 | 正常 | `opencode_nemotron-3.5-lightning-free.json` |
| opencode | NVIDIA | `opencode/nemotron-3.5-super-vl-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.8 | 正常 | `opencode_nemotron-3.5-super-vl-free.json` |
| opencode | Meta | `opencode/muse-ember-1.1-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | 正常 | `opencode_muse-ember-1.1-free.json` |
| opencode | Recursive | `opencode/flint-v1.1-free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 4.4 | T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro | `opencode_flint-v1.1-free.json` |
| opencode | SubQ | `opencode/subq-savant-1.4-free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 4.4 | T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro | `opencode_subq-savant-1.4-free.json` |
| opencode | OpenCode Free | `opencode/big-pickle` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | 正常 | `opencode_big-pickle.json` |
| opencode | OpenCode Free | `opencode/iceman-free` | ✅ | ❌ | ❌ | 1/3 | 1/3 | 7.7 | T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro | `opencode_iceman-free.json` |
| opencode | OpenCode Free | `opencode/seaglass-alpha-free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 4.4 | T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro | `opencode_seaglass-alpha-free.json` |
| opencode | OpenCode Free | `opencode/tidepool-alpha-free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 4.5 | T1: 通道或模型返回错误 | "type": "provider.invalid-request", "message": "；T2: 通道或模型返回错误 | "type": "provider.invalid-request", "message": "；T3: 通道或模型返回错误 | "type": "provider.invalid-request", "message": " | `opencode_tidepool-alpha-free.json` |
| opencode | OpenCode Free | `opencode/tinsel-alpha-free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 4.4 | T1: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca；T2: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca；T3: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca | `opencode_tinsel-alpha-free.json` |
| opencode | 聚合路由（OpenAI 兼容自动切换，非单一厂商） | `combo:free-auto`（本机 OpenAI 兼容网关） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 41.5 | 正常（动态自动切换上游） | `our-free_combo_free-auto.json` |
| opencode | 聚合路由（Kilo Code Auto，非单一厂商） | `kilo-auto/free`（经 OpenAI 兼容网关） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 23.0 | 正常（Kilo 动态自动路由） | `our-free_kilo-auto_free.json` |
| opencode | **NVIDIA（英伟达）** | `nvidia/nemotron-3.5-super-vl:free`（经 OpenAI 兼容网关） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 40.5 | 正常 | `our-free_nvidia_nemotron-3.5-super-vl_free.json` |
| opencode | 聚合路由（OpenRouter Auto，非单一厂商） | `openrouter/free`（经 OpenAI 兼容网关） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 32.8 | 正常（OpenRouter 动态自动路由） | `our-free_openrouter_free.json` |
| opencode | Reflection AI | `reflection/beam-free`（经 OpenAI 兼容网关） | ❌ | ⏭ | ⏭ | 0/3 | 0/3 | 3.5 | 认证/额度/超时熔断；T1: 路由或模型不存在 (404 / not found)；T2/T3 熔断跳过 | `our-free_reflection_beam-free.json` |
| opencode | Google (Gemma 4) | `openrouter/google/gemma-4-31b-it:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_google_gemma-4-31b-it_free.json` |
| opencode | Liquid AI | `openrouter/liquid/lfm-3-1.7b:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.1 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_liquid_lfm-3-1.7b_free.json` |
| opencode | Particle AI | `openrouter/particle-ai/particle-1:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_particle-ai_particle-1_free.json` |
| opencode | ScaleDown | `openrouter/scaledown/toolcall:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.1 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_scaledown_toolcall_free.json` |
| opencode | NVIDIA (Ultra 550B) | `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_nvidia_nemotron-3-ultra-550b-a55b_free.json` |
| antigravity | Anthropic (Claude) | `claude-sonnet-5.5-low → claude-sonnet-5.5-low` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.2 | 正常 | `antigravity_claude-sonnet-5.5-low.json` |
| antigravity | Google (Gemini) | `gemini-4-neon → gemini-4-neon` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.5 | 正常 | `antigravity_gemini-4-neon.json` |

## 可 100% 跑通的 8 家模型公司与具名模型清单（3/3）

1. **OpenAI**：`gpt-6-luna`（Codex 免费账号）
2. **Anthropic (Claude)**：`claude-sonnet-5.5-low`
3. **Google (Gemini)**：`gemini-4-neon`
4. **DeepSeek (深度求索)**：`deepseek-v4.1-flash-free`、`deepseek-v4-flash[1m]`（Claude Code CLI 兼容通道）
5. **NVIDIA (英伟达)**：`nemotron-3.5-lightning-free`、`nemotron-3.5-super-vl`（OpenCode 与 OpenAI 兼容网关双通道复验）
6. **Meta**：`muse-ember-1.1-free`
7. **Xiaomi (小米)**：`mimo-v2.6-flash-free`
8. **Tencent (腾讯混元)**：`hy4-flash-free`
- **另附（平台内置/聚合自动路由兼容验证，不计入上述 8 家基础模型厂商）**：OpenCode `big-pickle`、OpenRouter 自动路由 (`openrouter/free`)、Kilo Code 自动路由 (`kilo-auto/free`)、OpenAI 兼容自动切换网关 (`combo:free-auto`)。

## 靠跨模型容错护栏修复拉通的案例统计

| 厂商 | 模型 | 题目 | 修复要点 |
| --- | --- | --- | --- |
| — | — | — | 无 |

合计拉通：**0** 例。

## 未通过/受限模型如实明细

- `opencode/flint-v1.1-free` — 兼容通过 0/3；T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro
- `opencode/subq-savant-1.4-free` — 兼容通过 0/3；T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro
- `opencode/iceman-free` — 兼容通过 1/3；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro
- `opencode/seaglass-alpha-free` — 兼容通过 0/3；T1: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T2: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro；T3: 通道或模型返回错误 | error\",\"error\":{\"type\":\"FreeUsageLimitErro
- `opencode/tidepool-alpha-free` — 兼容通过 0/3；T1: 通道或模型返回错误 | "type": "provider.invalid-request", "message": "；T2: 通道或模型返回错误 | "type": "provider.invalid-request", "message": "；T3: 通道或模型返回错误 | "type": "provider.invalid-request", "message": "
- `opencode/tinsel-alpha-free` — 兼容通过 0/3；T1: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca；T2: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca；T3: 通道或模型返回错误 | e\":\"error\",\"error\":{\"type\":\"ModelDepreca
- `reflection/beam-free`（Reflection AI，经本机网关） — 兼容通过 0/3；路由或模型不存在 (404 / not found)，T2/T3 熔断跳过
- `openrouter/google/gemma-4-31b-it:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/liquid/lfm-3-1.7b:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/particle-ai/particle-1:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/scaledown/toolcall:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误


## 实测透明说明

- **Antigravity 宿主实测（Anthropic Claude Sonnet 5.5 + Google Gemini）**：使用同一套 T1/T2/T3 标准题，由 `tests/record_host_model_eval.py` 经真实 `mcp_server.TOOLS` Schema、`model_compat` 护栏及 `mcp_server.handle_request('tools/list')` 协议握手严格校验落盘（Anthropic `claude-sonnet-5.5-low` 仅消耗 337 输出 token 达成 3/3 原生严格通过；Google `gemini-4-neon` 同步完成全部 5 大真机案例 36/36 断言通过）。
- **Claude Code CLI 透明说明**：本机 `claude` CLI 实测 3/3 通过（平均 4.4s），经核查 `modelUsage` 返回值，其本地后端配置指向 `deepseek-v4-flash[1m]`，故单独标注为 **Claude Code CLI (协议兼容)**，与上方原生 **Anthropic (`claude-sonnet-5.5-low`)** 严格区分。
- **未全通/受限模型透明说明**：OpenCode 公共免费池在连续测试后触发 `FreeUsageLimitError`（已熔断停止刷接口）；`opencode/tinsel-alpha-free` 官方返回 `ModelDeprecated`；Reflection AI `reflection/beam-free` 返回 404；直连 `openrouter/*:free` 在临时沙箱目录无法读取外部密钥（经 OpenAI 兼容网关调用 OpenRouter 自动路由已 3/3 全通）。

---

## 真实量产板（智能护膝 V11 · 63 器件 · 29.6 MB STEP）活体 MCP 端到端实测

复现命令：`python tests/benchmark_real_pcb_e2e.py`（日志目录：`tests/multi_model_logs/real_pcb_v11/`，汇总 JSON：`tests/cases/case05_smart_knee_brace/multi_model_real_pcb_summary.json`）。

每路模型均接收活体 `python -m shell2eprj.mcp_server` 经 `tools/list` 返回的真实 Schema，并针对用户真实制作的 **智能护膝 V11（`smart_knee_brace_v11.eprj3`）** 执行两项实战调度：① **Task A（活体 MCP 执行）**：调度 `shell2eprj_inspect_eprj3` 并实际通过 JSON-RPC 2.0 `tools/call` 解析 2.29 MB `PCB1_11.epcb2` 验出 `component_count=63`、`has_native_shell=True`、`44.45×49.5 mm`；② **Task B（29.6 MB 3D 撞壳审计调度）**：调度 `shell2eprj_audit_3d` 校验 `v11_board_before.step` 与紧贴外壳冲突（并已通过活体 stdio MCP 实跑带 6 项脏参数自愈校验，精准检出 `['U19', 'U22', 'USBC3']` 共 `30.508 mm³` 干涉）。

| 厂商 | 模型 | 通道 | 智能护膝 V11 活体 MCP 实测 | 耗时 / 透明说明 |
|---|---|---|---|---|
| **Google** | `gemini-4-neon` | Antigravity 宿主 + 全真机 | ✅ **2/2 活体 MCP + Case 05 8/8 全闭环** | 完成 29.6 MB STEP 导出、3D 改造、双档造壳与全量复验 |
| **OpenAI** | `gpt-6-luna` | Codex CLI（免费 ChatGPT 账号） | ✅ **2/2 原生严格通过** | 23.0s，活体 MCP 精准读出 63 器件 + 调度 3D 审计 |
| **DeepSeek / Claude CLI** | `claude-cli-default → deepseek-v4-flash[1m]` | Claude Code CLI | ✅ **2/2 原生严格通过** | 8.2s，活体 MCP 精准读出 63 器件 + 调度 3D 审计 |
| **NVIDIA（英伟达）** | `nemotron-3.5-super-vl`（经本机 OpenAI 兼容网关） | OpenCode + OpenAI 兼容网关 | ✅ **2/2 原生严格通过** | 122.5s，活体 MCP 精准读出 63 器件 + 调度 3D 审计 |
| **聚合路由（多上游自动切换）** | `combo:free-auto`（非单一基础模型厂商） | OpenCode + OpenAI 兼容网关 | ✅ **2/2 原生严格通过** | 85.9s，活体 MCP 精准读出 63 器件 + 调度 3D 审计 |
| **Anthropic（Claude）** | `claude-sonnet-5.5-low` | Antigravity 宿主（节省额度） | ✅ **已验证标准 3 题 3/3 严格通过** | 遵守用户 Claude 额度保护要求，未重复扣费重跑 |
| 聚合路由（Kilo Code Auto） | `kilo-auto/free`（非单一基础模型厂商） | OpenCode + OpenAI 兼容网关 | ⚠️ 1/2（Task B 通过，Task A 上游 100s 超时） | 此前标准 3 题已 3/3 通过，本次免费上游队列慢 |
| 聚合路由（OpenRouter Auto） | `openrouter/free`（非单一基础模型厂商） | OpenCode + OpenAI 兼容网关 | ⚠️ 1/2（Task A 活体读出 63 器件通过，Task B 100s 超时） | 此前标准 3 题已 3/3 通过，本次免费上游队列慢 |
| OpenCode 公共免费池（DeepSeek/小米/腾讯/Meta/NVIDIA/Big-Pickle） | `opencode/*` | OpenCode CLI | ⏭ 公共免费池触限（已熔断不刷接口） | 该 7 路模型此前均已在同套 MCP 标准 3 题中实测 3/3 全通 |

> **各家 AI 客户端一键接入配置文件**已全部生成至 `configs/ai_clients/`（含 `opencode.json`、`mcp_standard_claude_cursor_antigravity.json`、`openai_codex_snippet.toml`），工作台「5. 每个 AI 都能调用」页也可一键复制。
