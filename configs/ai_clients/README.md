# 各家 AI 客户端一键接入 Shell2Eprj MCP 配置

- **OpenCode（DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元 / OpenRouter / Kilo）**：把 `opencode.json` 合并到 `~/.config/opencode/opencode.json` 或放项目根目录。
- **Claude Desktop / Claude Code / Cursor / Windsurf / Cline / Antigravity**：把 `mcp_standard_claude_cursor_antigravity.json` 合并到对应客户端的 `mcp.json` / `.mcp.json`。
- **OpenAI Codex CLI（GPT-6 / 免费 ChatGPT 账号）**：把 `openai_codex_snippet.toml` 追加到 `~/.codex/config.toml`。

> 模板里的 `<PATH_TO_SHELL2EPRJ>` 需要换成你本机这个仓库的实际路径（例如 `D:/tools/shell2eprj`）。
> 也可以直接运行 `python tools/setup_ai_clients.py`，脚本会按当前仓库位置自动生成填好路径的配置。

配好之后直接对任意 AI 用大白话说：
> 「帮我用 shell2eprj 工具检查我的智能护膝主板 `.eprj3`，顺便生成卡扣 3D 打印外壳并检查撞壳」
