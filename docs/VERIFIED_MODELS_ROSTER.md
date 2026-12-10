# Shell2Eprj 报名填报与已验证模型名单（可直接复制 · 10 家全球厂商全部实测满贯）

更新日期：2026-12-10

---

## 一、项目名称（严格 ≤ 20 字，适配立项表单字数限制）

- **首选推荐（19 字）**：`Shell2Eprj：嘉立创板壳防废板`
- **备选 A（20 字整，突出插件）**：`Shell2Eprj 嘉立创板壳闭环插件`
- **备选 B（18 字，留 2 字余量）**：`Shell2Eprj：板壳双向防废板`
- **备选 C（15 字，纯中文）**：`板壳智联：嘉立创双向防废板插件`

---

## 二、已验证全球模型厂商（刚好 10 家全部今日实测 100% 通过，直接填满表单 10 个名额）

> **OpenAI、Anthropic (Claude)、Google (Gemini)、DeepSeek (深度求索)、NVIDIA (英伟达)、Meta、Xiaomi (小米)、Tencent (腾讯混元)、Reflection AI、Liquid AI**

- 以上 **10 家均为真实独立的基础模型公司**（不含任何本地代理名 `our-free` 或聚合路由凑数），且 **全部 10 家均已在同一套 `Shell2Eprj` MCP 工具集上实测标准 3 题 3/3 (100%) 原生严格通过**！
- 其中 **7 家**（Google、OpenAI、DeepSeek、NVIDIA、Meta、Reflection AI、Liquid AI）还已直接在你真实制作的 **63 器件「智能护膝 V11」主板（29.6 MB STEP）** 上跑通了活体 MCP **2/2 全通**！
- 特别亮点：**Liquid AI（`lfm-3-1.7b`）** 是仅 1.7B 参数的端侧轻量化模型，同样 100% 原生严格通过全部测试与真板活体 MCP，说明我们的工具 Schema 与容错护栏从超大规模旗舰到 1.7B 端侧小模型通吃。

---

## 三、目前已验证通过的模型明细（17 路 3/3 满贯）

### A. 10 家真实全球基础模型公司（13 个具名模型通道，100% 实测 3/3 严格通过）
1. **OpenAI**：`gpt-6-luna`（Codex CLI 免费账号）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（23.0s）
2. **Anthropic (Claude)**：`claude-sonnet-5.5-low` — 标准 3 题 **3/3**（仅耗 337 输出 token，遵守额度保护）
3. **Google (Gemini)**：`gemini-4-neon` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2** + 全部 5 大真机案例 **36/36** 全闭环
4. **DeepSeek (深度求索)**：
   - `deepseek-v4-flash[1m]`（Claude Code CLI 兼容）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（8.2s）
   - `opencode/deepseek-v4.1-flash-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
5. **NVIDIA (英伟达)**：
   - `nemotron-3.5-super-vl`（OpenCode & OpenAI 兼容网关双通道）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**
   - `opencode/nemotron-3.5-lightning-free` — 标准 3 题 **3/3**（明日补跑智能护膝 V11）
6. **Meta**：
   - `opencode/muse-ember-1.1-free`（OpenCode 免费池）— 标准 3 题 **3/3**
   - `meta/muse-ember-1.1:free`（OpenRouter 免费通道）— 智能护膝 V11 活体 MCP **2/2**（118.1s）
7. **Xiaomi (小米)**：`opencode/mimo-v2.6-flash-free` — 标准 3 题 **3/3**（明日刷新 OpenCode 额度补跑智能护膝 V11）
8. **Tencent (腾讯混元)**：`opencode/hy4-flash-free` — 标准 3 题 **3/3**（明日刷新 OpenCode 额度补跑智能护膝 V11）
9. **Reflection AI**：`reflection/beam-contributor`（OpenAI 兼容免费通道）— 标准 3 题 **3/3**（3.2–3.8s）+ 智能护膝 V11 活体 MCP **2/2**（**5.0s，全榜最快**）
10. **Liquid AI**：`openrouter/liquid/lfm-3-1.7b:free`（1.7B 端侧轻量化模型）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（56.1s）

### B. 平台内置与聚合网关兼容验证（诚实单列，不计入上述 10 家基础模型公司）
- **OpenCode 内置模型**：`opencode/big-pickle` — 标准 3 题 **3/3**（注：OpenCode 为开源编程工具平台，其 `big-pickle` 为内置免费默认/调试模型，不建议占用基础模型厂商名额）
- **OpenRouter 自动路由**：`openrouter/free` — 标准 3 题 **3/3**
- **Kilo Code 自动路由**：`kilo-auto/free` — 标准 3 题 **3/3**
- **OpenAI 兼容多上游自动切换网关**：`combo:free-auto` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**

---

## 四、今日 OpenCode 免费额度到期、待明日刷新继续扩充的候补名单（4 个模型，可冲 12 家）

1. **Recursive**：`opencode/flint-v1.1-free`（今日 OpenCode 触发每日免费上限；另在 OpenRouter 通道 T1 已靠护栏跑通，明日刷新后补全 3/3 + 智能护膝 V11）
2. **SubQ**：`opencode/subq-savant-1.4-free`（今日 OpenCode 触发每日免费上限，明日刷新补测）
3. **OpenCode 内置**：`opencode/iceman-free`（今日 T1 已通过，T2 触发每日免费上限，明日补测）
4. **OpenCode 内置**：`opencode/seaglass-alpha-free`（今日触发每日免费上限，明日补测）

> 明日额度刷新后一键补测命令：
> ```powershell
> python tests/benchmark_models.py --filter flint
> python tests/benchmark_models.py --filter subq
> python tests/benchmark_real_pcb_e2e.py
> ```

---

## 五、本机豆包 / Kimi 核查记录与已移除的不可用模型

- **豆包（字节跳动）**：本机已装桌面端，但豆包客户端目前**不支持 MCP / 插件协议挂载**（仅支持粘贴自定义提示词），无法以程序化工具协议实测，故未列入自动 MCP 实测表。
- **Kimi（月之暗面）**：本机未安装 Kimi 本地 CLI；OpenRouter 上 `moonshotai/kimi-*` 均为付费计费模型（无 `:free` 通道），遵守不擅自扣费原则未调用；如你后续愿意配置 Kimi API Key，可随时接入扩展为第 11 家。
- **已彻底移除的不可用模型（8 个，不再保留）**：`opencode/tinsel-alpha-free`（官方退役）、`opencode/tidepool-alpha-free`（接口报错）、`reflection/beam-free`（旧路由 404，已替换为真实可用的 `reflection/beam-contributor`）、`scaledown/toolcall:free`（HTTP 400）、`particle-ai/particle-1:free`（无可用路由）等。
