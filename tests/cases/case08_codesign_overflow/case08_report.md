# Case 08：整机指标正向生成 `.eprj3` 骨架与短边 2→0 接口溢出重排（100% 公开可复现）

- **输入指标**：[codesign_input.json](codesign_input.json)（`80×45×22 mm` 紧凑节点，2 mm 壁厚，4×M3 螺丝，热源 `U1=2.4 W` + `U2=0.9 W`，`J1 USB-C (9 mm)` + `J2 RJ45 (16 mm)` 同放 45 mm 短边 `W`）
- **复现命令**：`python -m shell2eprj.cli co-design --input tests/cases/case08_codesign_overflow/codesign_input.json --out-dir out_case08 --auto-relocate`
- **短边冲突消除**：`overflow_before = 2` → `overflow_after = 0`（自动重排：`[{'connector_id': 'J2', 'from_edge': 'W', 'to_edge': 'S'}]`）
- **逐字节确定性**：两次独立生成 `.epcb2` SHA-256 完全一致（`1e74270c4bdf463a...`）
- **嘉立创格式校验**：`lceda-pro format validate` = `True`（0 处新增错误）
- **回执大小**：`1412 B ≤ 2048 B`（[codesign_receipt.json](codesign_receipt.json)）
- **离线 3D 报告**：[compact_edge_node_pareto_3d_report.html](compact_edge_node_pareto_3d_report.html)（含真实 STL 网格、1D 热力场、`ASSUMED` 黄色标注与 ±20% 敏感度）

## 断言清单

| 断言项 | 状态 | 实测详情 |
|---|---|---|
| `before_edge_overflow_equals_2` | PASS | `overflow_before=2, overflow_after=2` |
| `after_auto_relocate_equals_0` | PASS | `relocated=[{'connector_id': 'J2', 'from_edge': 'W', 'to_edge': 'S'}]` |
| `epcb2_deterministic_sha256_match` | PASS | `sha256=1e74270c4bdf463a` |
| `four_m3_holes_written_into_epcb2` | PASS | `holes=4` |
| `lceda_format_validate_zero_authored_errors` | PASS | `format_validated=True` |
| `compact_receipt_under_2kb` | PASS | `receipt_bytes=1412` |
| `feasible_pareto_frontier_and_hdt_gate` | PASS | `frontier=['S2_CHIMNEY_VENTED', 'S3_AL6061_TIM_COLD'], infeasible=['S1_STEPPED_COMPACT', 'S4_MOLD_READY_DFM']` |
| `html_contains_assumed_badge_and_pareto` | PASS | `html_bytes=110332` |
| `real_brep_4_shells_built_when_build123d_available` | PASS | `has_build123d=True, built=4/4, clashes=[None, None, None, None]` |
| `ecad_thermal_vias_and_3d_fem_vtu_coupled` | PASS | `vias=89, via_drop_c=9.62, e_res=1.386e-14, vtu=(compact_edge_node_fdm_thermal_3d.vtu, compact_edge_node_fdm_structural_3d.vtu)` |

## 4 方案机电热 Pareto 权衡（1D 估算 ±25% 温升误差带，非 CFD）

| 方案 | 工艺 | 外包络体积 (cm³) | 1D 估算最高结温 (°C) | 5000 件单价 (CNY) | 可行 / 前沿 |
|---|---|---:|---:|---:|---|
| `S1_STEPPED_COMPACT` | `SLA` | 65.00 | 149.4 ± 31.1 | ¥3.25 | 不可行(超HDT) |
| `S2_CHIMNEY_VENTED` | `MJF` | 69.26 | 137.8 ± 28.2 | ¥3.28 | Pareto 前沿 |
| `S3_AL6061_TIM_COLD` | `CNC` | 65.83 | 72.5 ± 11.9 | ¥111.84 | Pareto 前沿 |
| `S4_MOLD_READY_DFM` | `FDM` | 72.61 | 138.6 ± 28.4 | ¥3.31 | 不可行(超HDT) |
