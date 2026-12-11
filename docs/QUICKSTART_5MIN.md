# Shell2Eprj 5分钟快速上手

## 3 条命令复现

```bash
# 1. 安装依赖 (仅首次)
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli --help

# 2. 无壳门禁检查 (单文件，自动补默认外壳并出 3 件套报告)
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli gate-check --eprj3 path/to/board.eprj3 --out-dir ./gate_out

# 3. 启动可视化工作台 (浏览器打开 http://127.0.0.1:18765)
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli ui --host 127.0.0.1 --port 18765
```

## Discussions / Issue 回执

完成以上 3 条命令后，请在 **Discussions** 或 **Issue** 中回执：

- ✅ 已完成 3 条命令复现
- ✅ gate-check 报告已生成（含 JSON/MD/HTML 三件套）
- ⚠️ 遇到的问题 / 建议（可选）

您的反馈将直接用于下一次版本的优先级排定。谢谢！
