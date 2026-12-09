# shell2eprj 多模型厂商兼容实测报告

- 版本：shell2eprj v0.1.0（同一作品版本）
- 工具来源：`src/shell2eprj/mcp_server.py` 暴露的 4 个标准 MCP 工具 Schema
- 生成时间：2026-12-09 10:42:35
- 单题超时：90s；并发：ThreadPoolExecutor(max_workers=4)

## 复现命令

```powershell
cd <REPO_ROOT>
python tests/benchmark_models.py
```

每家模型实际命令行：

```text
"<opencode-cli.exe>" --standalone run --model <model_id> --format json "<单题标准 prompt>"
```

## 实测结果

| 厂商 | 精确模型 ID | T1 Case01 | T2 Case02 | T3 Case03 | 通过率 | 平均耗时(s) | 日志 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DeepSeek | `opencode/deepseek-v4.1-flash-free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 8.89 | [opencode_deepseek-v4.1-flash-free.json](../tests/multi_model_logs/opencode_deepseek-v4.1-flash-free.json) |
| Xiaomi (小米) | `opencode/mimo-v2.6-flash-free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 13.78 | [opencode_mimo-v2.6-flash-free.json](../tests/multi_model_logs/opencode_mimo-v2.6-flash-free.json) |
| Tencent (腾讯混元) | `opencode/hy4-flash-free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 10.74 | [opencode_hy4-flash-free.json](../tests/multi_model_logs/opencode_hy4-flash-free.json) |
| NVIDIA | `opencode/nemotron-3.5-lightning-free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 11.18 | [opencode_nemotron-3.5-lightning-free.json](../tests/multi_model_logs/opencode_nemotron-3.5-lightning-free.json) |
| Recursive | `opencode/flint-40b-free` | ✅ 通过 | ❌ 未通过 | ❌ 未通过 | 1/3 (33.3%) | 34.57 | [opencode_flint-40b-free.json](../tests/multi_model_logs/opencode_flint-40b-free.json) |
| SubQ | `opencode/subq-savant-1.4-free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 9.38 | [opencode_subq-savant-1.4-free.json](../tests/multi_model_logs/opencode_subq-savant-1.4-free.json) |
| Our-Free / Kilo Auto | `our-free/kilo-auto/free` | ✅ 通过 | ✅ 通过 | ✅ 通过 | 3/3 (100.0%) | 6.96 | [our-free_kilo-auto_free.json](../tests/multi_model_logs/our-free_kilo-auto_free.json) |

**总计：19/21 题通过（90.5%）**

## 测试题与验收标准

### T1 — Case 01 沉板 Type-C 自动挖槽 + 双档外壳

- 指令：`帮我对 C:/work/sunken_typec_board.eprj3 生成双档外壳输出到 C:/work/out_c1，开启沉板自动挖槽、免螺丝卡扣和蜂窝散热孔，壁厚 2.0mm。`
- 验收：工具 `shell2eprj_build_enclosure`，必填参数、数值容差 1e-3、枚举/布尔值严格匹配，
  且所有参数键必须存在于真实 `mcp_server.TOOLS` JSON Schema（无非法字段），
  并通过 `mcp_server.handle_request({'method': 'tools/list'})` 协议闭环核验。

### T2 — Case 02 外部 L 形阶梯外壳 STEP 反推约束 + 原生限高 DRC

- 指令：`把 SolidWorks 导出的异形阶梯外壳 C:/work/l_shell.step 反向编译进 C:/work/board.eprj3，板边间隙 0.3mm，写完后立刻执行嘉立创原生 DRC 检查限高违例。`
- 验收：工具 `shell2eprj_import_shell`，必填参数、数值容差 1e-3、枚举/布尔值严格匹配，
  且所有参数键必须存在于真实 `mcp_server.TOOLS` JSON Schema（无非法字段），
  并通过 `mcp_server.handle_request({'method': 'tools/list'})` 协议闭环核验。

### T3 — Case 03 改版压薄外壳触发 SW1 撞壳冲突消解

- 指令：`项目 C:/work/board.eprj3 改版要把板面净高压缩到 6.0mm，结果高按键 SW1 顶壳了；请在不动 PCB 布局的前提下通过改壳开窗方案解决冲突，产物放到 C:/work/out_eco。`
- 验收：工具 `shell2eprj_resolve_conflict`，必填参数、数值容差 1e-3、枚举/布尔值严格匹配，
  且所有参数键必须存在于真实 `mcp_server.TOOLS` JSON Schema（无非法字段），
  并通过 `mcp_server.handle_request({'method': 'tools/list'})` 协议闭环核验。

## 未通过明细（如实记录）

- `opencode/flint-40b-free` / T2：timeout after 90s
- `opencode/flint-40b-free` / T3：cli exit 3221225794: 

## 附注

- 本工程开发与真机验收已同步在 Google Gemini 模型上通过全部 3 大端到端案例（Case 01 沉板 Type-C 双档外壳、Case 02 STEP 反推 + 原生 DRC、Case 03 改版撞壳冲突消解），与上表多厂商 MCP 工具规划实测互为独立证据。
- 评测只使用模型回复的 JSON 工具调用计划；工具执行由脚本按真实 Schema 校验，未连接任何实体机械/PCB 产线。
