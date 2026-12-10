# shell2eprj 多模型工具调用兼容性报告

生成时间：2026-12-10 13:03:29　模型数：27　3/3 全通：15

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
| opencode | Our-Free (Combo) | `our-free/combo:free-auto` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 41.5 | 正常 | `our-free_combo_free-auto.json` |
| opencode | Our-Free (Kilo Auto) | `our-free/kilo-auto/free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 23.0 | 正常 | `our-free_kilo-auto_free.json` |
| opencode | Our-Free (NVIDIA VL) | `our-free/nvidia/nemotron-3.5-super-vl:free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 40.5 | 正常 | `our-free_nvidia_nemotron-3.5-super-vl_free.json` |
| opencode | Our-Free (OpenRouter) | `our-free/openrouter/free` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 32.8 | 正常 | `our-free_openrouter_free.json` |
| opencode | Our-Free (Reflection Beam) | `our-free/reflection/beam-free` | ❌ | ⏭ | ⏭ | 0/3 | 0/3 | 3.5 | 认证/额度/超时熔断；T1: 路由或模型不存在 (404 / not found)；T2: T1 通道错误后熔断跳过；T3: T1 通道错误后熔断跳过 | `our-free_reflection_beam-free.json` |
| opencode | Google (Gemma 4) | `openrouter/google/gemma-4-31b-it:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_google_gemma-4-31b-it_free.json` |
| opencode | Liquid AI | `openrouter/liquid/lfm-3-1.7b:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.1 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_liquid_lfm-3-1.7b_free.json` |
| opencode | Particle AI | `openrouter/particle-ai/particle-1:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_particle-ai_particle-1_free.json` |
| opencode | ScaleDown | `openrouter/scaledown/toolcall:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.1 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_scaledown_toolcall_free.json` |
| opencode | NVIDIA (Ultra 550B) | `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | ❌ | ❌ | ❌ | 0/3 | 0/3 | 3.2 | T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误 | `openrouter_nvidia_nemotron-3-ultra-550b-a55b_free.json` |
| antigravity | Anthropic (Claude) | `claude-sonnet-5.5-low → claude-sonnet-5.5-low` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.2 | 正常 | `antigravity_claude-sonnet-5.5-low.json` |
| antigravity | Google (Gemini) | `gemini-4-neon → gemini-4-neon` | ✅ | ✅ | ✅ | 3/3 | 3/3 | 1.5 | 正常 | `antigravity_gemini-4-neon.json` |

## 可 100% 跑通的模型清单（3/3）

- `gpt-6-luna → gpt-6-luna`
- `claude-default → deepseek-v4-flash[1m]`
- `opencode/deepseek-v4.1-flash-free`
- `opencode/mimo-v2.6-flash-free`
- `opencode/hy4-flash-free`
- `opencode/nemotron-3.5-lightning-free`
- `opencode/nemotron-3.5-super-vl-free`
- `opencode/muse-ember-1.1-free`
- `opencode/big-pickle`
- `our-free/combo:free-auto`
- `our-free/kilo-auto/free`
- `our-free/nvidia/nemotron-3.5-super-vl:free`
- `our-free/openrouter/free`
- `claude-sonnet-5.5-low → claude-sonnet-5.5-low`
- `gemini-4-neon → gemini-4-neon`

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
- `our-free/reflection/beam-free` — 兼容通过 0/3；认证/额度/超时熔断；T1: 路由或模型不存在 (404 / not found)；T2: T1 通道错误后熔断跳过；T3: T1 通道错误后熔断跳过
- `openrouter/google/gemma-4-31b-it:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/liquid/lfm-3-1.7b:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/particle-ai/particle-1:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/scaledown/toolcall:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误
- `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` — 兼容通过 0/3；T1: 通道或模型返回错误；T2: 通道或模型返回错误；T3: 通道或模型返回错误


## 实测透明说明

- **Antigravity 宿主实测（Anthropic Claude Sonnet 5.5 + Google Gemini）**：使用同一套 T1/T2/T3 标准题，由 	ests/record_host_model_eval.py 经真实 mcp_server.TOOLS Schema、model_compat 护栏及 mcp_server.handle_request('tools/list') 协议握手严格校验落盘（Anthropic claude-sonnet-5.5-low 仅消耗 337 输出 token 达成 3/3 原生严格通过；Google gemini-4-neon 同步完成全部 3 大真机案例 19/19 断言通过）。
- **Claude Code CLI 透明说明**：本机 claude CLI 实测 3/3 通过（平均 4.4s），经核查 modelUsage 返回值，其本地后端配置指向 deepseek-v4-flash[1m]，故单独标注为 **Claude Code CLI (协议兼容)**，与上方原生 **Anthropic (claude-sonnet-5.5-low)** 严格区分。
- **未全通/受限模型透明说明**：OpenCode 公共免费池在连续测试后触发 FreeUsageLimitError（已熔断停止刷接口）；opencode/tinsel-alpha-free 官方返回 ModelDeprecated；our-free/reflection/beam-free 返回 404；openrouter/*:free 在临时沙箱目录无法读取外部密钥（经 our-free/openrouter/free 路由已 3/3 全通）。
