"""Generate ready-to-use MCP configuration files for every major AI client.

Outputs into `configs/ai_clients/` without touching the user's global home configs.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "configs" / "ai_clients"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    src_dir = (ROOT / "src").as_posix()

    cmd = "uvx"
    args = [
        "--no-config",
        "--managed-python",
        "--python",
        "3.13",
        "--from",
        "cadgen==0.7.26",
        "python",
        "-m",
        "shell2eprj.mcp_server",
    ]

    # 1. OpenCode (works with DeepSeek, Our-Free, NVIDIA, MiMo, Hunyuan, Big-Pickle, etc.)
    (OUT_DIR / "opencode.json").write_text(
        json.dumps(
            {
                "$schema": "https://opencode.ai/config.json",
                "mcp": {
                    "shell2eprj": {
                        "type": "local",
                        "command": [cmd, *args],
                        "environment": {"PYTHONPATH": src_dir},
                        "enabled": True,
                    }
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # 2. Claude Desktop / Claude Code / Cursor / Windsurf / Cline / Antigravity
    (OUT_DIR / "mcp_standard_claude_cursor_antigravity.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "shell2eprj": {
                        "command": cmd,
                        "args": args,
                        "env": {"PYTHONPATH": src_dir},
                    }
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # 3. OpenAI Codex CLI (~/.codex/config.toml snippet)
    (OUT_DIR / "openai_codex_snippet.toml").write_text(
        '[mcp_servers.shell2eprj]\n'
        f'command = "{cmd}"\n'
        f'args = {json.dumps(args)}\n'
        f'env = {{ PYTHONPATH = "{src_dir}" }}\n',
        encoding="utf-8",
    )

    # 4. Short plain-Chinese README
    (OUT_DIR / "README.md").write_text(
        "# 各家 AI 客户端一键接入 Shell2Eprj MCP 配置\n\n"
        "- **OpenCode（DeepSeek / NVIDIA / Meta / 小米 / 腾讯混元 / OpenRouter / Kilo）**：把 `opencode.json` 合并到 `~/.config/opencode/opencode.json` 或放项目根目录。\n"
        "- **Claude Desktop / Claude Code / Cursor / Windsurf / Cline / Antigravity**：把 `mcp_standard_claude_cursor_antigravity.json` 合并到对应客户端的 `mcp.json` / `.mcp.json`。\n"
        "- **OpenAI Codex CLI（GPT-6 / 免费 ChatGPT 账号）**：把 `openai_codex_snippet.toml` 追加到 `~/.codex/config.toml`。\n\n"
        "配好之后直接对任意 AI 用大白话说：\n"
        "> 「帮我用 shell2eprj 工具检查我的智能护膝主板 `.eprj3`，顺便生成卡扣 3D 打印外壳并检查撞壳」\n\n"
        "> 模板里的 `<PATH_TO_SHELL2EPRJ>` 需要换成你本机这个仓库的实际路径（例如 `D:/tools/shell2eprj`）。\n"
        "> 也可以直接运行 `python tools/setup_ai_clients.py`，脚本会按当前仓库位置自动生成填好路径的配置。\n",
        encoding="utf-8",
    )
    print(f"Generated AI client MCP configs in {OUT_DIR}")


if __name__ == "__main__":
    main()
