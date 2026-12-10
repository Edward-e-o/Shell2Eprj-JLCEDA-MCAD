# Shell2Eprj 多模型兼容实测报告（10 家全球基础模型厂商全通）

更新日期：2026-12-10  
**已验证 100% 通过的真实基础模型公司：10 家**（OpenAI / Anthropic / Google / DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元 / Reflection AI / Liquid AI）  
**当前有效测试池：21 路**（17 路已 3/3 满贯全通 + 4 路今日仅触达 OpenCode 每日免费额度，待明日刷新补测；此前不可用/已退役/404 模型已全部清理）。

> **厂商口径说明**：严格区分**真实基础模型公司**与**平台内置/聚合自动路由**（OpenCode 内置 `big-pickle`、OpenRouter Auto、Kilo Code Auto、本机 OpenAI 兼容自动切换网关均不计入上述 10 家基础模型公司，仅作协议与网关兼容性实测）。

## 一、标准 3 题 MCP 工具调用实测矩阵（21 路有效池）

判定：**原生严格通过** = 原始输出即完全符合 Schema 且无多余格式；**护栏兼容通过** = 经 `shell2eprj.model_compat` 归一化后可用且业务预期全中。

| 通道 | 基础模型公司 / 路由性质 | 精确模型 ID | T1 | T2 | T3 | 原生严格 | 护栏兼容 | 平均耗时(s) | 状态 | 日志 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| codex | **OpenAI** | `gpt-6-luna`（Codex 免费账号） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.9 | ✅ 已验证通过 | `gpt-6-luna.json` |
| antigravity | **Anthropic (Claude)** | `claude-sonnet-5.5-low` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.2 | ✅ 已验证通过 | `antigravity_claude-sonnet-5.5-low.json` |
| antigravity | **Google (Gemini)** | `gemini-4-neon` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.5 | ✅ 已验证通过（+5 大案例 36/36） | `antigravity_gemini-4-neon.json` |
| claude | **DeepSeek（深度求索）** | `deepseek-v4-flash[1m]`（Claude Code CLI 兼容） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 4.4 | ✅ 已验证通过 | `claude-default.json` |
| opencode | **DeepSeek（深度求索）** | `opencode/deepseek-v4.1-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.8 | ✅ 已验证通过 | `opencode_deepseek-v4.1-flash-free.json` |
| opencode | **NVIDIA（英伟达）** | `opencode/nemotron-3.5-lightning-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 9.8 | ✅ 已验证通过 | `opencode_nemotron-3.5-lightning-free.json` |
| opencode | **NVIDIA（英伟达）** | `opencode/nemotron-3.5-super-vl-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.8 | ✅ 已验证通过 | `opencode_nemotron-3.5-super-vl-free.json` |
| opencode | **NVIDIA（英伟达）** | `nvidia/nemotron-3.5-super-vl:free`（OpenAI 兼容网关） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 40.5 | ✅ 已验证通过 | `our-free_nvidia_nemotron-3.5-super-vl_free.json` |
| opencode | **Meta** | `opencode/muse-ember-1.1-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | ✅ 已验证通过 | `opencode_muse-ember-1.1-free.json` |
| opencode | **Xiaomi（小米）** | `opencode/mimo-v2.6-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 11.7 | ✅ 已验证通过 | `opencode_mimo-v2.6-flash-free.json` |
| opencode | **Tencent（腾讯混元）** | `opencode/hy4-flash-free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 8.7 | ✅ 已验证通过 | `opencode_hy4-flash-free.json` |
| openai-compat | **Reflection AI** | `reflection/beam-contributor` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 3.4 | ✅ 已验证通过（极速响应） | `openai_compat_reflection_beam-contributor.json` |
| openrouter | **Liquid AI** | `openrouter/liquid/lfm-3-1.7b:free`（1.7B 端侧模型） | ✅ | ✅ | ✅ | 3/3 | 3/3 | 36.2 | ✅ 已验证通过（端侧小模型通吃） | `openai_compat_liquid_lfm-3-1.7b_free.json` |
| opencode | *OpenCode（平台内置模型，非独立基础模型厂商）* | `opencode/big-pickle` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 7.2 | ✅ 平台内置通过 | `opencode_big-pickle.json` |
| opencode | *聚合路由（OpenRouter Auto，非单一厂商）* | `openrouter/free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 32.8 | ✅ 网关适配通过 | `our-free_openrouter_free.json` |
| opencode | *聚合路由（Kilo Code Auto，非单一厂商）* | `kilo-auto/free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 23.0 | ✅ 网关适配通过 | `our-free_kilo-auto_free.json` |
| opencode | *聚合路由（多上游自动切换，非单一厂商）* | `combo:free-auto` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 41.5 | ✅ 网关适配通过 | `our-free_combo_free-auto.json` |
| opencode | **Recursive**（今日额度到期） | `opencode/flint-v1.1-free` | ⏳ | ⏳ | ⏳ | — | — | — | ⏳ 触达今日免费额度，待明日刷新补测（另 OpenRouter 通道 T1 已跑通） | `opencode_flint-v1.1-free.json` |
| opencode | **SubQ**（今日额度到期） | `opencode/subq-savant-1.4-free` | ⏳ | ⏳ | ⏳ | — | — | — | ⏳ 触达今日免费额度，待明日刷新补测 | `opencode_subq-savant-1.4-free.json` |
| opencode | *OpenCode 平台内置*（今日额度到期） | `opencode/iceman-free` | ✅ | ⏳ | ⏳ | 1/3 | 1/3 | 7.7 | ⏳ T1 已通过，T2/T3 触达今日免费额度，待明日补测 | `opencode_iceman-free.json` |
| opencode | *OpenCode 平台内置*（今日额度到期） | `opencode/seaglass-alpha-free` | ⏳ | ⏳ | ⏳ | — | — | — | ⏳ 触达今日免费额度，待明日刷新补测 | `opencode_seaglass-alpha-free.json` |

---

## 二、真实量产板（智能护膝 V11 · 63 器件 · 29.6 MB STEP）活体 MCP 端到端实测

复现命令：`python tests/benchmark_real_pcb_e2e.py`（日志目录：`tests/multi_model_logs/real_pcb_v11/`，汇总 JSON：`tests/cases/case05_smart_knee_brace/multi_model_real_pcb_summary.json`）。

| 基础模型公司 / 路由性质 | 模型 | 通道 | 智能护膝 V11 活体 MCP 实测 | 耗时 / 说明 |
| --- | --- | --- | --- | --- |
| **Google（谷歌）** | `gemini-4-neon` | Antigravity 宿主 + 全真机 | ✅ **2/2 活体 MCP + Case 05 8/8 全闭环** | 完成 29.6 MB STEP 导出、3D 改造与双档造壳 |
| **Reflection AI** | `reflection/beam-contributor` | OpenAI 兼容免费通道 | ✅ **2/2 原生严格通过** | **5.0s**（全榜最快），活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **DeepSeek（深度求索）** | `deepseek-v4-flash[1m]` | Claude Code CLI 兼容 | ✅ **2/2 原生严格通过** | **8.2s**，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **OpenAI** | `gpt-6-luna` | Codex CLI（免费账号） | ✅ **2/2 原生严格通过** | 23.0s，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **Liquid AI** | `liquid/lfm-3-1.7b:free`（1.7B 端侧） | OpenRouter 免费通道 | ✅ **2/2 原生严格通过** | 56.1s，1.7B 超轻量化端侧模型活体 MCP 全通 |
| **Meta** | `meta/muse-ember-1.1:free` | OpenRouter 免费通道 | ✅ **2/2 原生严格通过** | 118.1s，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **NVIDIA（英伟达）** | `nemotron-3.5-super-vl` | OpenAI 兼容网关 | ✅ **2/2 原生严格通过** | 122.5s，活体 MCP 读出 63 器件 + 调度 3D 审计 |
| **Anthropic（Claude）** | `claude-sonnet-5.5-low` | Antigravity 宿主 | ✅ **标准 3 题已 3/3 严格通过** | 遵守用户额度保护未重复扣费重跑 |
| *聚合路由（多上游自动切换）* | `combo:free-auto` | OpenAI 兼容网关 | ✅ **2/2 原生严格通过** | 85.9s（非单一基础模型厂商） |
| **Xiaomi（小米）/ Tencent（腾讯混元）/ Recursive / SubQ** | OpenCode 免费池 | OpenCode CLI | ⏳ **今日免费额度已用完，待明日刷新补跑真板 MCP** | 小米、腾讯混元均已在标准 3 题 3/3 全通 |

> 完整可直接填报的 10 家厂商名单摘要见 [VERIFIED_MODELS_ROSTER.md](VERIFIED_MODELS_ROSTER.md)；各家 AI 客户端一键 MCP 配置见 `configs/ai_clients/`。
