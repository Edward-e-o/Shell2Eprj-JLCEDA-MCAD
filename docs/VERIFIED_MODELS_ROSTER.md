# Shell2Eprj 报名填报与已验证模型名单（可直接复制）

更新日期：2026-12-10

---

## 一、项目名称（严格 ≤ 20 字，适配立项表单字数限制）

- **首选推荐（19 字）**：`Shell2Eprj：嘉立创板壳防废板`
- **备选 A（20 字整，突出插件）**：`Shell2Eprj 嘉立创板壳闭环插件`
- **备选 B（18 字，留 2 字余量）**：`Shell2Eprj：板壳双向防废板`
- **备选 C（15 字，纯中文）**：`板壳智联：嘉立创双向防废板插件`

---

## 二、已验证全球模型厂商（填报表单可直接抄）

> **OpenAI、Anthropic (Claude)、Google (Gemini)、DeepSeek (深度求索)、NVIDIA (英伟达)、Meta、Xiaomi (小米)、Tencent (腾讯混元)**（共 **8 家**均已实测 100% 通过；另含今日 OpenCode 免费额度到期、待明日补测的 **Recursive、SubQ** 两家）

---

## 三、目前已验证通过的模型名单（15 路 3/3 满贯）

### A. 8 家真实基础模型公司（11 个具名模型，100% 实测通过）
1. **OpenAI**：`gpt-6-luna`（Codex 免费账号）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**
2. **Anthropic (Claude)**：`claude-sonnet-5.5-low` — 标准 3 题 **3/3**
3. **Google (Gemini)**：`gemini-4-neon` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2** + 全部 5 大案例 **36/36** 真机闭环
4. **DeepSeek (深度求索)**：
   - `deepseek-v4-flash[1m]`（Claude Code CLI 兼容）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**
   - `opencode/deepseek-v4.1-flash-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
5. **NVIDIA (英伟达)**：
   - `nemotron-3.5-super-vl`（OpenCode & OpenAI 兼容网关双通道）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**
   - `opencode/nemotron-3.5-lightning-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
6. **Meta**：`opencode/muse-ember-1.1-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
7. **Xiaomi (小米)**：`opencode/mimo-v2.6-flash-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
8. **Tencent (腾讯混元)**：`opencode/hy4-flash-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）

### B. 平台内置与聚合网关兼容验证（不计入上述 8 家基础模型公司）
- **OpenCode 内置模型**：`opencode/big-pickle` — 标准 3 题 **3/3**
- **OpenRouter 自动路由**：`openrouter/free` — 标准 3 题 **3/3**
- **Kilo Code 自动路由**：`kilo-auto/free` — 标准 3 题 **3/3**
- **OpenAI 兼容多上游自动切换网关**：`combo:free-auto` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**

---

## 四、今日 OpenCode 免费额度到期、待明日刷新补测的模型名单（4 个新模型）

1. **OpenCode**：`opencode/iceman-free`（今日 T1 已通过，T2 触发免费上限，明日补跑 T2/T3 + 智能护膝 V11）
2. **Recursive**：`opencode/flint-v1.1-free`（今日触发免费上限，明日补测）
3. **SubQ**：`opencode/subq-savant-1.4-free`（今日触发免费上限，明日补测）
4. **OpenCode**：`opencode/seaglass-alpha-free`（今日触发免费上限，明日补测）

> 明日额度刷新后一键补测命令：
> ```powershell
> python tests/benchmark_models.py --only opencode/iceman-free,opencode/flint-v1.1-free,opencode/subq-savant-1.4-free,opencode/seaglass-alpha-free
> python tests/benchmark_real_pcb_e2e.py
> ```

---

## 五、已按要求彻底移除的不可用模型（8 个，不再保留）

- 官方已退役/接口报错（2 个）：`opencode/tinsel-alpha-free`（ModelDeprecated）、`opencode/tidepool-alpha-free`（invalid-request）
- 404 不存在（1 个）：`reflection/beam-free`（Reflection AI）
- 本机无 OpenRouter 直连密钥（5 个）：`openrouter/google/gemma-4-31b-it:free`、`openrouter/liquid/lfm-3-1.7b:free`、`openrouter/particle-ai/particle-1:free`、`openrouter/scaledown/toolcall:free`、`openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`
