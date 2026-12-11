# Shell2Eprj 报名填报与已验证模型名单（12 家全球基础模型厂商全部实测满贯）

更新日期：2026-12-11（今日已完成 OpenCode 免费池额度刷新全量补测，**21/21 有效测试池零未测、零失败、100% 3/3 原生严格通过**）

---

## 一、项目名称（严格 ≤ 20 字，适配立项表单字数限制）

- **首选推荐（19 字）**：`Shell2Eprj：嘉立创板壳防废板`
- **备选 A（20 字整，突出插件）**：`Shell2Eprj 嘉立创板壳闭环插件`
- **备选 B（18 字，留 2 字余量）**：`Shell2Eprj：板壳双向防废板`
- **备选 C（15 字，纯中文）**：`板壳智联：嘉立创双向防废板插件`

---

## 二、已验证全球模型厂商（12 家全部 100% 实测通过；报名表单最多填 10 家，推荐直接填前 10 家）

> **推荐填满表单 10 席**：`OpenAI、Anthropic (Claude)、Google (Gemini)、DeepSeek (深度求索)、NVIDIA (英伟达)、Meta、Xiaomi (小米)、Tencent (腾讯混元)、Reflection AI、Liquid AI`
>
> **另有 2 家今日已同步实测满贯（可作为备选替换或写入项目文档）**：`Recursive、SubQ`

- 以上 **12 家均为真实独立的基础模型公司**（不含本地代理名 `our-free`、OpenCode 平台内置模型或聚合路由凑数）。
- **全部 12 家**在同一套 `Shell2Eprj` MCP 工具集上均已实测标准 3 题 **3/3 (100%) 原生严格通过**。
- 其中 **11 家**（Google、OpenAI、DeepSeek、NVIDIA、Meta、Xiaomi 小米、Tencent 腾讯混元、Reflection AI、Liquid AI、Recursive、SubQ）已直接在用户真实量产板 **63 器件「智能护膝 V11」（29.6 MB STEP）** 上跑通活体 stdio MCP **2/2 原生严格通过**（Anthropic 遵守用户额度保护未重复扣费，已在标准 3 题 3/3 严格通过）。

---

## 三、目前已验证通过的 12 家厂商明细（21/21 有效池全通）

### A. 12 家真实全球基础模型公司（15 个具名模型通道，全部 3/3 严格通过）
1. **OpenAI**：`gpt-6-luna`（Codex CLI 免费账号）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（23.0s）
2. **Anthropic (Claude)**：`claude-sonnet-5.5-low` — 标准 3 题 **3/3**（仅耗 337 输出 token，遵守额度保护）
3. **Google (Gemini)**：`gemini-4-neon` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2** + 全部真机案例全闭环
4. **DeepSeek (深度求索)**：
   - `deepseek-v4-flash[1m]`（Claude Code CLI 兼容）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（8.2s）
   - `opencode/deepseek-v4.1-flash-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（16.7s）
5. **NVIDIA (英伟达)**：
   - `nemotron-3.5-super-vl`（OpenCode & OpenAI 兼容网关双通道）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（122.5s）
   - `opencode/nemotron-3.5-lightning-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（17.5s）
6. **Meta**：
   - `opencode/muse-ember-1.1-free`（OpenCode 免费池）— 标准 3 题 **3/3**
   - `meta/muse-ember-1.1:free`（OpenRouter 免费通道）— 智能护膝 V11 活体 MCP **2/2**（118.1s）
7. **Xiaomi (小米)**：`opencode/mimo-v2.6-flash-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（17.8s）
8. **Tencent (腾讯混元)**：`opencode/hy4-flash-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（17.5s）
9. **Reflection AI**：`reflection/beam-contributor`（OpenAI 兼容免费通道）— 标准 3 题 **3/3**（3.4s）+ 智能护膝 V11 活体 MCP **2/2**（**5.0s，全榜最快**）
10. **Liquid AI**：`openrouter/liquid/lfm-3-1.7b:free`（1.7B 端侧轻量化模型）— 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（56.1s）
11. **Recursive**：`opencode/flint-v1.1-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（23.8s）
12. **SubQ**：`opencode/subq-savant-1.4-free` — 标准 3 题 **3/3** + 智能护膝 V11 活体 MCP **2/2**（17.0s）

### B. 平台内置模型与聚合路由兼容验证（诚实单列，不计入上述 12 家基础模型公司）
- **OpenCode 内置模型**：`opencode/big-pickle`（3/3 + V11 活体 MCP **2/2**, 30.4s）、`opencode/iceman-free`（3/3）、`opencode/seaglass-alpha-free`（3/3）
- **OpenRouter 自动路由**：`openrouter/free`（3/3）
- **Kilo Code 自动路由**：`kilo-auto/free`（3/3）
- **OpenAI 兼容多上游自动切换网关**：`combo:free-auto`（3/3 + V11 活体 MCP **2/2**, 85.9s）

---

## 四、本机豆包 / Kimi 核查记录与已清理不可用模型

- **豆包（字节跳动）**：本机已装桌面端，但豆包客户端目前**不支持 MCP / 插件协议挂载**（仅支持粘贴自定义提示词），无法以自动化工具协议实测，故未列入。
- **Kimi（月之暗面）**：本机未安装 Kimi 本地 CLI；OpenRouter 上 `moonshotai/kimi-*` 均为付费计费模型（无 `:free` 通道），遵守不擅自扣费原则未调用。
- **已彻底移除的不可用模型**：`opencode/tinsel-alpha-free`（退役）、`opencode/tidepool-alpha-free`（接口报错）、`reflection/beam-free`（旧路由 404，已替换为 `reflection/beam-contributor`）、`scaledown/toolcall:free`（HTTP 400）、`particle-ai/particle-1:free`（无可用路由）。

完整测试协议、逐题提示词与原始日志索引见 [MULTI_MODEL_COMPATIBILITY.md](MULTI_MODEL_COMPATIBILITY.md)。
