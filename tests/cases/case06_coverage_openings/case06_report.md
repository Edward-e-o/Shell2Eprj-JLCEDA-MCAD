# case06_coverage_and_openings

- 生成时间：2026-12-11 10:17:56

## 证据分级

**本地可复现（local_static）**

- 真实 Case 05 智能护膝 V11 副本上注入 5 颗 3D 模型缺失标记并剔除对应 STEP 实体，覆盖率审计 5/5 分类准确
- 未填高度表时硬门禁返回 INCOMPLETE 且禁止判定零干涉；填写后 5/5 保守碰撞盒生效、覆盖率 1.0
- U19 预埋 18.0 mm 超高保守盒被外壳顶盖 3D B-Rep 干涉检出，证明漏件不再成为安全盲区
- Case 01 / Case 05 外壳 STEP 侧壁开窗反推、器件配对与 1 mm 偏差检出
- 两处开窗以 Document 层（layerId=12）图元写回 .epcb2 并通过格式校验

**需客户端（client_required）**

- 嘉立创 EDA 专业版打开写入开窗标注的副本，人工核对侧壁接口对位
- 真实外壳上机装配验证 USB/开关窗与器件的 1 mm 级对位公差

## passed

True

## assertions

| field | ok | actual | expected |
| --- | --- | --- | --- |
| P0-1 coverage: 3 no_model parts classified | True | {'no_model_count': 3, 'status': {'C35': 'no_model', 'C36': 'no_model', 'U22': 'no_model'}} | == 3 且 C35/C36/U22 均为 no_model |
| P0-1 coverage: 2 mesh_dropped parts classified | True | {'mesh_dropped_count': 2, 'status': {'U19': 'mesh_dropped', 'USBC3': 'mesh_dropped'}} | == 2 且 U19/USBC3 均为 mesh_dropped |
| P0-1 audit: incomplete gate forbids zero-collision claim | True | {'coverage_incomplete': True, 'audit_status': 'INCOMPLETE', 'ok_zero_collision': False} | incomplete=True, INCOMPLETE, ok_zero=False |
| P0-1 artifacts: coverage report + prefilled override template | True | {'coverage_report': True, 'template': True, 'template_has_5': True, 'template_dims_ok': True, 'template_designators': ['C35', 'C36', 'U19', 'U22', 'USBC3']} | 两文件落盘且 5 颗封装宽长已预填 |
| P0-1 override: 5/5 covered, coverage ratio 1.0 | True | {'coverage_incomplete': False, 'overridden_count': 5, 'coverage_ratio': 1.0, 'mapped_count': 58, 'total_components': 63} | incomplete=False, overridden=5, ratio=1.0 |
| P0-1 conservative box catches planted U19 18 mm collision | True | {'shell_collision_count': 1, 'hit_designators': ['U19'], 'U19_intersection_volume_mm3': 192.754} | count>=1 且 U19 干涉体积>0 |
| P0-2 Case 01: single left Type-C window | True | {'opening_count': 1, 'edges': ['left'], 'windows': [{'id': 'OPEN_L1', 'edge': 'left', 'normal': [-1.0, 0.0, 0.0], 'wall_coord_mm': -2.4, 'center_mm': [-2.4, 23.918, 3.23], 'width_mm': 21.715, 'height_mm': 5.26, 'span_range_mm': [13.06, 34.775], 'z_range_mm': [0.6, 5.86]}]} | count==1 且 edge==left |
| P0-2 Case 05: two left windows paired to U19/USBC3 <=0.05 mm | True | {'opening_count': 2, 'pairs': {'U19': {'signed_offset_mm': 0.0, 'abs_error_mm': 0.0, 'aligned': True}, 'USBC3': {'signed_offset_mm': 0.0, 'abs_error_mm': 0.0, 'aligned': True}}} | count==2 且 U19/USBC3 偏移<=0.05 |
| P0-2 +1.000 mm USBC3 shift detected and flagged | True | {'before_abs_offset_mm': 0.0, 'after_abs_offset_mm': 1.0, 'delta_mm': 1.0, 'after_aligned': False} | |delta-1.000|<=0.05 且 aligned=False |
| P0-2 Document-layer annotations validate with 0 new errors | True | {'ok_authored': True, 'annotations_written': 2, 'layer12_records': 6, 'authored_error_count': 0} | ok_authored=True 且 写入数==2 |

## summary

P0-1：在真实智能护膝 V11 副本上人工制造 5 颗漏件（3 颗 no_model：C35, C36, U22；2 颗 mesh_dropped：U19, USBC3）。第 1 轮体检覆盖率 58/63，状态 INCOMPLETE，ok_zero_collision=False，拒绝误报零干涉。第 2 轮填写高度表后 overridden=5、覆盖率=1.0，保守碰撞盒检出 U19 预埋撞壳 192.754 mm³。P0-2：Case 01 检出 1 处左壁 Type-C 窗；Case 05 检出 2 处左壁窗并配对 U19/USBC3（偏移 0.000 mm）；USBC3 平移 +1.000 mm 后偏移变化 1.000 mm 且 aligned=False；两处窗写入副本 Document 层（layerId=12）共 6 条图元，格式校验 ok_authored=True。

## interference_check

```json
{
  "audit_status": "INCOMPLETE",
  "ok_zero_collision": false,
  "coverage_incomplete": true,
  "coverage": {
    "total_components": 63,
    "mapped_count": 58,
    "no_model_count": 3,
    "mesh_dropped_count": 2,
    "no_height_count": 0,
    "counts": {
      "mapped": 58,
      "no_model": 3,
      "mesh_dropped": 2,
      "no_height": 0
    },
    "overridden_count": 0,
    "effective_covered_count": 58,
    "coverage_ratio": 0.9206,
    "uncovered_count": 5,
    "uncovered_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "raw_uncovered_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "overridden_designators": [],
    "incomplete": true,
    "verdict": "未完成：存在 5 颗未覆盖器件（C35, C36, U19, USBC3, U22），禁止判定零干涉",
    "coverage_report_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\coverage_report.json",
    "override_template_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\height_override.template.json",
    "components": [
      {
        "designator": "C35",
        "status": "no_model",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 48.385,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C36",
        "status": "no_model",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 14.731,
        "y_mm": 45.21,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C37",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.018,
        "y_mm": 48.004,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C38",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 27.938,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C39",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 32.51,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C40",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.399,
        "y_mm": 29.081,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C41",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 32.51,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C42",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 31.368,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C43",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 21.97,
        "y_mm": 23.874,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C44",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 35.812,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C45",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 38.353,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C46",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 43.94,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C47",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 47.75,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C48",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 41.908,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C49",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 39.876,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C50",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 38.988,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C51",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 41.4,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C52",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 34.416,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C53",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 31.24,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C54",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 38.86,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C55",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 36.957,
        "y_mm": 47.244,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C56",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 29.083,
        "y_mm": 51.308,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C57",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 33.274,
        "y_mm": 60.198,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "CN3",
        "status": "mapped",
        "footprint": "CONN-TH_3P-P2.00_DEALON_PH-3AW_C2904959",
        "layer_id": 1,
        "x_mm": 14.35,
        "y_mm": 24.636,
        "footprint_width_mm": 8.015,
        "footprint_length_mm": 6.154,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "D2",
        "status": "mapped",
        "footprint": "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
        "layer_id": 1,
        "x_mm": 18.922,
        "y_mm": 51.814,
        "footprint_width_mm": 2.569,
        "footprint_length_mm": 3.207,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "L2",
        "status": "mapped",
        "footprint": "IND-SMD_L4.0-W4.0-A",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 31.367,
        "footprint_width_mm": 4.165,
        "footprint_length_mm": 4.192,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R37",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 18.414,
        "y_mm": 48.207,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R38",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 44.448,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R39",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 45.21,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R40",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 24.002,
        "y_mm": 42.416,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R41",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 41.654,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R42",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 40.13,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R43",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.494,
        "y_mm": 26.16,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R44",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 26.16,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R45",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 20.318,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R47",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 35.432,
        "y_mm": 29.208,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R48",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 37.336,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R49",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.147,
        "y_mm": 57.15,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R50",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 44.83,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R51",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 48.64,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R54",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 40.892,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R55",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 39.114,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R56",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 17.144,
        "y_mm": 54.862,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R57",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 50.036,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW5",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 33.272,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW6",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 28.192,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U18",
        "status": "mapped",
        "footprint": "VQFN-HR-15_L3.0-W2.5-P0.50-BL_TPS63070RNMR",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 26.922,
        "footprint_width_mm": 3.0,
        "footprint_length_mm": 3.077,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U19",
        "status": "mesh_dropped",
        "footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
        "layer_id": 1,
        "x_mm": 9.651,
        "y_mm": 30.478,
        "footprint_width_mm": 5.207,
        "footprint_length_mm": 13.525,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U20",
        "status": "mapped",
        "footprint": "LQFP-64_L10.0-W10.0-P0.50-LS12.0-BL",
        "layer_id": 1,
        "x_mm": 34.67,
        "y_mm": 39.622,
        "footprint_width_mm": 14.119,
        "footprint_length_mm": 11.32,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "USBC3",
        "status": "mesh_dropped",
        "footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
        "layer_id": 1,
        "x_mm": 12.318,
        "y_mm": 51.814,
        "footprint_width_mm": 6.3,
        "footprint_length_mm": 8.94,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U17",
        "status": "mapped",
        "footprint": "QFN-16_L3.0-W3.0-P0.50-TL-EP1.7",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 45.21,
        "footprint_width_mm": 11.195,
        "footprint_length_mm": 3.8,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U22",
        "status": "no_model",
        "footprint": "WIFIM-SMD_ESPC3-12",
        "layer_id": 1,
        "x_mm": 43.433,
        "y_mm": 56.513,
        "footprint_width_mm": 17.268,
        "footprint_length_mm": 25.518,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C58",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 44.196,
        "y_mm": 36.322,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q1",
        "status": "mapped",
        "footprint": "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 45.466,
        "y_mm": 22.86,
        "footprint_width_mm": 2.453,
        "footprint_length_mm": 3.0,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q2",
        "status": "mapped",
        "footprint": "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 36.576,
        "y_mm": 22.86,
        "footprint_width_mm": 2.186,
        "footprint_length_mm": 3.052,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R60",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 50.292,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R61",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 47.498,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R62",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 41.402,
        "y_mm": 22.86,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R52",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 28.194,
        "y_mm": 60.198,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R53",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 29.464,
        "y_mm": 58.42,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R46",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 22.732,
        "y_mm": 38.225,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R58",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.908,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R59",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 32.384,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      }
    ]
  },
  "substrate_collision_count": 0,
  "shell_collision_count": 0,
  "total_interference_volume_mm3": 0,
  "substrate_collisions": [],
  "shell_collisions": [],
  "components_3d": {
    "C43": {
      "bbox": {
        "min_x": 21.589,
        "min_y": 23.493,
        "min_z": 1.85,
        "max_x": 22.351,
        "max_y": 24.255,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C44": {
      "bbox": {
        "min_x": 26.161,
        "min_y": 35.431,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 36.51,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C45": {
      "bbox": {
        "min_x": 36.294,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 38.734,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.617,
      "solid_count": 6,
      "source": "step"
    },
    "C46": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 43.257,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 44.321,
        "max_z": 2.612
      },
      "volume_mm3": 0.477,
      "solid_count": 2,
      "source": "step"
    },
    "C47": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 31.547,
        "max_y": 48.131,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C48": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 41.258,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 43.007,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C49": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 41.008,
        "max_z": 2.612
      },
      "volume_mm3": 0.757,
      "solid_count": 10,
      "source": "step"
    },
    "C51": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 41.019,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 41.781,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C52": {
      "bbox": {
        "min_x": 32.796,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 36.044,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.687,
      "solid_count": 8,
      "source": "step"
    },
    "C53": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 30.859,
        "min_z": 1.6,
        "max_x": 32.546,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C54": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 38.479,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 39.241,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C55": {
      "bbox": {
        "min_x": 34.795,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 38.543,
        "max_y": 47.625,
        "max_z": 2.612
      },
      "volume_mm3": 0.722,
      "solid_count": 9,
      "source": "step"
    },
    "C57": {
      "bbox": {
        "min_x": 32.893,
        "min_y": 59.817,
        "min_z": 1.85,
        "max_x": 33.655,
        "max_y": 60.579,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C58": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 35.761,
        "min_z": 1.6,
        "max_x": 44.577,
        "max_y": 36.703,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "L2": {
      "bbox": {
        "min_x": 20.319,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 21.081,
        "max_y": 31.748,
        "max_z": 2.362
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C37": {
      "bbox": {
        "min_x": 24.018,
        "min_y": 47.354,
        "min_z": 1.6,
        "max_x": 26.018,
        "max_y": 48.654,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C38": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 26.938,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 28.938,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C39": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 31.51,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 33.51,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C40": {
      "bbox": {
        "min_x": 24.749,
        "min_y": 28.081,
        "min_z": 1.6,
        "max_x": 26.049,
        "max_y": 30.081,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C41": {
      "bbox": {
        "min_x": 24.78,
        "min_y": 31.86,
        "min_z": 1.6,
        "max_x": 26.78,
        "max_y": 33.16,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C42": {
      "bbox": {
        "min_x": 30.368,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 32.368,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C50": {
      "bbox": {
        "min_x": 37.988,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 39.988,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C56": {
      "bbox": {
        "min_x": 28.083,
        "min_y": 50.658,
        "min_z": 1.6,
        "max_x": 30.083,
        "max_y": 51.958,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "R37": {
      "bbox": {
        "min_x": 17.914,
        "min_y": 47.957,
        "min_z": 1.6,
        "max_x": 18.914,
        "max_y": 48.458,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R38": {
      "bbox": {
        "min_x": 23.497,
        "min_y": 43.948,
        "min_z": 1.6,
        "max_x": 23.998,
        "max_y": 44.948,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R39": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 44.96,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 45.461,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R40": {
      "bbox": {
        "min_x": 23.502,
        "min_y": 42.166,
        "min_z": 1.6,
        "max_x": 24.502,
        "max_y": 42.667,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R41": {
      "bbox": {
        "min_x": 19.438,
        "min_y": 41.404,
        "min_z": 1.6,
        "max_x": 20.438,
        "max_y": 41.905,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R42": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 39.88,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 40.381,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R43": {
      "bbox": {
        "min_x": 23.243,
        "min_y": 25.66,
        "min_z": 1.6,
        "max_x": 23.744,
        "max_y": 26.66,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R44": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 25.91,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 26.411,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R45": {
      "bbox": {
        "min_x": 23.248,
        "min_y": 20.068,
        "min_z": 1.6,
        "max_x": 24.248,
        "max_y": 20.569,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R47": {
      "bbox": {
        "min_x": 34.932,
        "min_y": 28.958,
        "min_z": 1.6,
        "max_x": 35.932,
        "max_y": 29.459,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R48": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 38.01,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R49": {
      "bbox": {
        "min_x": 32.647,
        "min_y": 56.9,
        "min_z": 1.6,
        "max_x": 33.647,
        "max_y": 57.401,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R50": {
      "bbox": {
        "min_x": 44.33,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 45.33,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R51": {
      "bbox": {
        "min_x": 48.14,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 49.14,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R54": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 40.259,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 43.507,
        "max_z": 2.399
      },
      "volume_mm3": 0.532,
      "solid_count": 10,
      "source": "step"
    },
    "R55": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 38.26,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 40.009,
        "max_z": 2.399
      },
      "volume_mm3": 0.428,
      "solid_count": 7,
      "source": "step"
    },
    "R56": {
      "bbox": {
        "min_x": 16.644,
        "min_y": 54.612,
        "min_z": 1.6,
        "max_x": 17.644,
        "max_y": 55.113,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R57": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 49.786,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 50.287,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R60": {
      "bbox": {
        "min_x": 49.792,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 50.792,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R61": {
      "bbox": {
        "min_x": 46.998,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 47.998,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R62": {
      "bbox": {
        "min_x": 40.902,
        "min_y": 22.61,
        "min_z": 1.6,
        "max_x": 41.902,
        "max_y": 23.111,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R52": {
      "bbox": {
        "min_x": 27.694,
        "min_y": 59.948,
        "min_z": 1.6,
        "max_x": 28.694,
        "max_y": 60.449,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R53": {
      "bbox": {
        "min_x": 28.964,
        "min_y": 58.17,
        "min_z": 1.6,
        "max_x": 29.964,
        "max_y": 58.671,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R46": {
      "bbox": {
        "min_x": 22.232,
        "min_y": 37.975,
        "min_z": 1.6,
        "max_x": 23.232,
        "max_y": 38.476,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R58": {
      "bbox": {
        "min_x": 33.296,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 34.545,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R59": {
      "bbox": {
        "min_x": 31.796,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 33.046,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "CN3": {
      "bbox": {
        "min_x": 10.35,
        "min_y": 18.542,
        "min_z": 0.4,
        "max_x": 18.35,
        "max_y": 24.942,
        "max_z": 6.41
      },
      "volume_mm3": 110.519,
      "solid_count": 1,
      "source": "step"
    },
    "U17": {
      "bbox": {
        "min_x": 18.428,
        "min_y": 43.7,
        "min_z": 1.6,
        "max_x": 21.448,
        "max_y": 46.72,
        "max_z": 2.36
      },
      "volume_mm3": 6.8,
      "solid_count": 1,
      "source": "step"
    },
    "D2": {
      "bbox": {
        "min_x": 17.526,
        "min_y": 50.374,
        "min_z": 1.6,
        "max_x": 20.318,
        "max_y": 53.254,
        "max_z": 3.237
      },
      "volume_mm3": 6.963,
      "solid_count": 7,
      "source": "step"
    },
    "Q1": {
      "bbox": {
        "min_x": 44.213,
        "min_y": 21.41,
        "min_z": 1.6,
        "max_x": 46.719,
        "max_y": 24.31,
        "max_z": 2.649
      },
      "volume_mm3": 3.601,
      "solid_count": 4,
      "source": "step"
    },
    "Q2": {
      "bbox": {
        "min_x": 35.326,
        "min_y": 21.413,
        "min_z": 1.6,
        "max_x": 37.826,
        "max_y": 24.307,
        "max_z": 2.647
      },
      "volume_mm3": 3.577,
      "solid_count": 4,
      "source": "step"
    },
    "SW5": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 31.822,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 34.722,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "SW6": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 26.742,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 29.642,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "U18": {
      "bbox": {
        "min_x": 19.2,
        "min_y": 25.856,
        "min_z": 1.62,
        "max_x": 22.2,
        "max_y": 28.356,
        "max_z": 2.5
      },
      "volume_mm3": 6.597,
      "solid_count": 14,
      "source": "step"
    },
    "U20": {
      "bbox": {
        "min_x": 29.672,
        "min_y": 34.636,
        "min_z": 1.649,
        "max_x": 39.668,
        "max_y": 44.632,
        "max_z": 3.05
      },
      "volume_mm3": 136.337,
      "solid_count": 1,
      "source": "step"
    }
  },
  "ok": true
}
```

## audit_before_override

```json
{
  "task": "audit_3d_project",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\knee_v11_p01_test.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\pcb\\PCB1_11.epcb2",
  "work_dir": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override",
  "shell_step_path": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_assembly.step",
  "component_count": 63,
  "components": [
    {
      "designator": "C35",
      "x_mm": 20.7,
      "y_mm": 48.385,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C36",
      "x_mm": 14.731,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C37",
      "x_mm": 25.018,
      "y_mm": 48.004,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C38",
      "x_mm": 17.2202,
      "y_mm": 27.938,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C39",
      "x_mm": 17.2202,
      "y_mm": 32.51,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C40",
      "x_mm": 25.399,
      "y_mm": 29.081,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C41",
      "x_mm": 25.78,
      "y_mm": 32.51,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C42",
      "x_mm": 31.368,
      "y_mm": 28.7,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C43",
      "x_mm": 21.97,
      "y_mm": 23.874,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C44",
      "x_mm": 26.542,
      "y_mm": 35.812,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C45",
      "x_mm": 38.353,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "C46",
      "x_mm": 42.798,
      "y_mm": 43.94,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C47",
      "x_mm": 30.86,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C48",
      "x_mm": 42.798,
      "y_mm": 41.908,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C49",
      "x_mm": 42.798,
      "y_mm": 39.876,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C50",
      "x_mm": 38.988,
      "y_mm": 28.7,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C51",
      "x_mm": 46.1,
      "y_mm": 41.4,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C52",
      "x_mm": 34.416,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "C53",
      "x_mm": 30.86,
      "y_mm": 31.24,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C54",
      "x_mm": 46.1,
      "y_mm": 38.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C55",
      "x_mm": 36.957,
      "y_mm": 47.244,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C56",
      "x_mm": 29.083,
      "y_mm": 51.308,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C57",
      "x_mm": 33.274,
      "y_mm": 60.198,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "CN3",
      "x_mm": 14.35,
      "y_mm": 24.636,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "D2",
      "x_mm": 18.922,
      "y_mm": 51.814,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "L2",
      "x_mm": 20.7,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R37",
      "x_mm": 18.414,
      "y_mm": 48.2072,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R38",
      "x_mm": 23.748,
      "y_mm": 44.448,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "R39",
      "x_mm": 25.78,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R40",
      "x_mm": 24.002,
      "y_mm": 42.416,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R41",
      "x_mm": 19.938,
      "y_mm": 41.654,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R42",
      "x_mm": 23.24,
      "y_mm": 40.13,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R43",
      "x_mm": 23.494,
      "y_mm": 26.16,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "R44",
      "x_mm": 25.78,
      "y_mm": 26.16,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R45",
      "x_mm": 23.748,
      "y_mm": 20.318,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R47",
      "x_mm": 35.432,
      "y_mm": 29.208,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R48",
      "x_mm": 26.542,
      "y_mm": 37.336,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "R49",
      "x_mm": 33.147,
      "y_mm": 57.15,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R50",
      "x_mm": 44.83,
      "y_mm": 45.464,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R51",
      "x_mm": 48.64,
      "y_mm": 45.464,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R54",
      "x_mm": 26.542,
      "y_mm": 40.892,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R55",
      "x_mm": 26.542,
      "y_mm": 39.114,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R56",
      "x_mm": 17.144,
      "y_mm": 54.862,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R57",
      "x_mm": 23.24,
      "y_mm": 50.036,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW5",
      "x_mm": 45.338,
      "y_mm": 33.272,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW6",
      "x_mm": 45.338,
      "y_mm": 28.192,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U18",
      "x_mm": 20.7,
      "y_mm": 26.922,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U19",
      "x_mm": 9.651,
      "y_mm": 30.478,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "U20",
      "x_mm": 34.67,
      "y_mm": 39.622,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "USBC3",
      "x_mm": 12.318,
      "y_mm": 51.814,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "U17",
      "x_mm": 19.938,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U22",
      "x_mm": 43.433,
      "y_mm": 56.513,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C58",
      "x_mm": 44.196,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "Q1",
      "x_mm": 45.466,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "Q2",
      "x_mm": 36.576,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R60",
      "x_mm": 50.292,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R61",
      "x_mm": 47.498,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R62",
      "x_mm": 41.402,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R52",
      "x_mm": 28.194,
      "y_mm": 60.198,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R53",
      "x_mm": 29.464,
      "y_mm": 58.42,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R46",
      "x_mm": 22.732,
      "y_mm": 38.225,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R58",
      "x_mm": 33.908,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": -90.0,
      "locked": false
    },
    {
      "designator": "R59",
      "x_mm": 32.384,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": -90.0,
      "locked": false
    }
  ],
  "board_outline_mm": [
    [
      8.0,
      16.0
    ],
    [
      8.0,
      65.5
    ],
    [
      52.45,
      65.5
    ],
    [
      52.45,
      16.0
    ],
    [
      8.0,
      16.0
    ]
  ],
  "format_validation": {
    "ok_authored": true,
    "summary": {
      "error": 9,
      "warning": 6,
      "info": 1,
      "byCode": {
        "SCHEMA_REQUIRED": 9,
        "REF_DANGLING": 6,
        "REF_UNVERIFIABLE": 1
      }
    },
    "authored_errors": [],
    "builtin_baseline_count": 9,
    "legacy_warning_count": 6,
    "all_problems": [
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2684,
        "fileLine": 2685,
        "offset": 802749,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2685,
        "fileLine": 2686,
        "offset": 802848,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2686,
        "fileLine": 2687,
        "offset": 802960,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2687,
        "fileLine": 2688,
        "offset": 803066,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"preferenceConfig\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "preferenceConfig",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2990,
        "fileLine": 2991,
        "offset": 1280210,
        "type": "PREFERENCE",
        "id": "PREFERENCE"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2995,
        "fileLine": 2996,
        "offset": 1282166,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2996,
        "fileLine": 2997,
        "offset": 1282257,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2997,
        "fileLine": 2998,
        "offset": 1282361,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2998,
        "fileLine": 2999,
        "offset": 1282459,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"182b08da8bcd57e8\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "182b08da8bcd57e8",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 3611,
        "fileLine": 3612,
        "offset": 1451557,
        "type": "POURED",
        "id": "[\"POURED\",\"182b08da8bcd57e8\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"b531e53b2aa2b770\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "b531e53b2aa2b770",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 3612,
        "fileLine": 3613,
        "offset": 1519552,
        "type": "POURED",
        "id": "[\"POURED\",\"b531e53b2aa2b770\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"4ca61a1819e2328b\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "4ca61a1819e2328b",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4779,
        "fileLine": 4780,
        "offset": 1759099,
        "type": "POURED",
        "id": "[\"POURED\",\"4ca61a1819e2328b\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"ea198819088283f3\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "ea198819088283f3",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4780,
        "fileLine": 4781,
        "offset": 1789380,
        "type": "POURED",
        "id": "[\"POURED\",\"ea198819088283f3\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"e083bcd61fccf16d\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "e083bcd61fccf16d",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4781,
        "fileLine": 4782,
        "offset": 1863587,
        "type": "POURED",
        "id": "[\"POURED\",\"e083bcd61fccf16d\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"edf3bef955e5f61e\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "edf3bef955e5f61e",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4782,
        "fileLine": 4783,
        "offset": 1910607,
        "type": "POURED",
        "id": "[\"POURED\",\"edf3bef955e5f61e\"]"
      },
      {
        "severity": "info",
        "code": "REF_UNVERIFIABLE",
        "message": "META.board=\"6e30fcad106e12cc\" 指向工程内另一份文档；本文件不含该文档，无法校验",
        "field": "board",
        "value": "6e30fcad106e12cc",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 5714,
        "fileLine": 5715,
        "offset": 2283107,
        "type": "META",
        "id": "META"
      }
    ],
    "ok": true
  },
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\v11_board_dropped5.step",
  "interference_check": {
    "audit_status": "INCOMPLETE",
    "ok_zero_collision": false,
    "coverage_incomplete": true,
    "coverage": {
      "total_components": 63,
      "mapped_count": 58,
      "no_model_count": 3,
      "mesh_dropped_count": 2,
      "no_height_count": 0,
      "counts": {
        "mapped": 58,
        "no_model": 3,
        "mesh_dropped": 2,
        "no_height": 0
      },
      "overridden_count": 0,
      "effective_covered_count": 58,
      "coverage_ratio": 0.9206,
      "uncovered_count": 5,
      "uncovered_designators": [
        "C35",
        "C36",
        "U19",
        "USBC3",
        "U22"
      ],
      "raw_uncovered_designators": [
        "C35",
        "C36",
        "U19",
        "USBC3",
        "U22"
      ],
      "overridden_designators": [],
      "incomplete": true,
      "verdict": "未完成：存在 5 颗未覆盖器件（C35, C36, U19, USBC3, U22），禁止判定零干涉",
      "coverage_report_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\coverage_report.json",
      "override_template_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\height_override.template.json",
      "components": [
        {
          "designator": "C35",
          "status": "no_model",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 48.385,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C36",
          "status": "no_model",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 14.731,
          "y_mm": 45.21,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C37",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.018,
          "y_mm": 48.004,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C38",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 17.22,
          "y_mm": 27.938,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C39",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 17.22,
          "y_mm": 32.51,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C40",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.399,
          "y_mm": 29.081,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C41",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 32.51,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C42",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 31.368,
          "y_mm": 28.7,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C43",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 21.97,
          "y_mm": 23.874,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C44",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 35.812,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C45",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 38.353,
          "y_mm": 31.367,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C46",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 43.94,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C47",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 30.86,
          "y_mm": 47.75,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C48",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 41.908,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C49",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 39.876,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C50",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 38.988,
          "y_mm": 28.7,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C51",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 46.1,
          "y_mm": 41.4,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C52",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 34.416,
          "y_mm": 31.367,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C53",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 30.86,
          "y_mm": 31.24,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C54",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 46.1,
          "y_mm": 38.86,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C55",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 36.957,
          "y_mm": 47.244,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C56",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 29.083,
          "y_mm": 51.308,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C57",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 33.274,
          "y_mm": 60.198,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "CN3",
          "status": "mapped",
          "footprint": "CONN-TH_3P-P2.00_DEALON_PH-3AW_C2904959",
          "layer_id": 1,
          "x_mm": 14.35,
          "y_mm": 24.636,
          "footprint_width_mm": 8.015,
          "footprint_length_mm": 6.154,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "D2",
          "status": "mapped",
          "footprint": "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
          "layer_id": 1,
          "x_mm": 18.922,
          "y_mm": 51.814,
          "footprint_width_mm": 2.569,
          "footprint_length_mm": 3.207,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "L2",
          "status": "mapped",
          "footprint": "IND-SMD_L4.0-W4.0-A",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 31.367,
          "footprint_width_mm": 4.165,
          "footprint_length_mm": 4.192,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R37",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 18.414,
          "y_mm": 48.207,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R38",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.748,
          "y_mm": 44.448,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R39",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 45.21,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R40",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 24.002,
          "y_mm": 42.416,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R41",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 19.938,
          "y_mm": 41.654,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R42",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.24,
          "y_mm": 40.13,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R43",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.494,
          "y_mm": 26.16,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R44",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 26.16,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R45",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.748,
          "y_mm": 20.318,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R47",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 35.432,
          "y_mm": 29.208,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R48",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 37.336,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R49",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 33.147,
          "y_mm": 57.15,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R50",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 44.83,
          "y_mm": 45.464,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R51",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 48.64,
          "y_mm": 45.464,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R54",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 40.892,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R55",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 39.114,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R56",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 17.144,
          "y_mm": 54.862,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R57",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.24,
          "y_mm": 50.036,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "SW5",
          "status": "mapped",
          "footprint": "SW-SMD_L3.9-W3.0-P4.45",
          "layer_id": 1,
          "x_mm": 45.338,
          "y_mm": 33.272,
          "footprint_width_mm": 4.052,
          "footprint_length_mm": 3.082,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "SW6",
          "status": "mapped",
          "footprint": "SW-SMD_L3.9-W3.0-P4.45",
          "layer_id": 1,
          "x_mm": 45.338,
          "y_mm": 28.192,
          "footprint_width_mm": 4.052,
          "footprint_length_mm": 3.082,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U18",
          "status": "mapped",
          "footprint": "VQFN-HR-15_L3.0-W2.5-P0.50-BL_TPS63070RNMR",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 26.922,
          "footprint_width_mm": 3.0,
          "footprint_length_mm": 3.077,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U19",
          "status": "mesh_dropped",
          "footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
          "layer_id": 1,
          "x_mm": 9.651,
          "y_mm": 30.478,
          "footprint_width_mm": 5.207,
          "footprint_length_mm": 13.525,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
        },
        {
          "designator": "U20",
          "status": "mapped",
          "footprint": "LQFP-64_L10.0-W10.0-P0.50-LS12.0-BL",
          "layer_id": 1,
          "x_mm": 34.67,
          "y_mm": 39.622,
          "footprint_width_mm": 14.119,
          "footprint_length_mm": 11.32,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "USBC3",
          "status": "mesh_dropped",
          "footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
          "layer_id": 1,
          "x_mm": 12.318,
          "y_mm": 51.814,
          "footprint_width_mm": 6.3,
          "footprint_length_mm": 8.94,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
        },
        {
          "designator": "U17",
          "status": "mapped",
          "footprint": "QFN-16_L3.0-W3.0-P0.50-TL-EP1.7",
          "layer_id": 1,
          "x_mm": 19.938,
          "y_mm": 45.21,
          "footprint_width_mm": 11.195,
          "footprint_length_mm": 3.8,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U22",
          "status": "no_model",
          "footprint": "WIFIM-SMD_ESPC3-12",
          "layer_id": 1,
          "x_mm": 43.433,
          "y_mm": 56.513,
          "footprint_width_mm": 17.268,
          "footprint_length_mm": 25.518,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C58",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 44.196,
          "y_mm": 36.322,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "Q1",
          "status": "mapped",
          "footprint": "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
          "layer_id": 1,
          "x_mm": 45.466,
          "y_mm": 22.86,
          "footprint_width_mm": 2.453,
          "footprint_length_mm": 3.0,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "Q2",
          "status": "mapped",
          "footprint": "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR",
          "layer_id": 1,
          "x_mm": 36.576,
          "y_mm": 22.86,
          "footprint_width_mm": 2.186,
          "footprint_length_mm": 3.052,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R60",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 50.292,
          "y_mm": 36.322,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R61",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 47.498,
          "y_mm": 36.322,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R62",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 41.402,
          "y_mm": 22.86,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R52",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 28.194,
          "y_mm": 60.198,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R53",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 29.464,
          "y_mm": 58.42,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R46",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 22.732,
          "y_mm": 38.225,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R58",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 33.908,
          "y_mm": 47.75,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R59",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 32.384,
          "y_mm": 47.75,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        }
      ]
    },
    "substrate_collision_count": 0,
    "shell_collision_count": 0,
    "total_interference_volume_mm3": 0,
    "substrate_collisions": [],
    "shell_collisions": [],
    "components_3d": {
      "C43": {
        "bbox": {
          "min_x": 21.589,
          "min_y": 23.493,
          "min_z": 1.85,
          "max_x": 22.351,
          "max_y": 24.255,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C44": {
        "bbox": {
          "min_x": 26.161,
          "min_y": 35.431,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 36.51,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "C45": {
        "bbox": {
          "min_x": 36.294,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 38.734,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.617,
        "solid_count": 6,
        "source": "step"
      },
      "C46": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 43.257,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 44.321,
          "max_z": 2.612
        },
        "volume_mm3": 0.477,
        "solid_count": 2,
        "source": "step"
      },
      "C47": {
        "bbox": {
          "min_x": 30.479,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 31.547,
          "max_y": 48.131,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "C48": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 41.258,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 43.007,
          "max_z": 2.612
        },
        "volume_mm3": 0.582,
        "solid_count": 5,
        "source": "step"
      },
      "C49": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 36.76,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 41.008,
          "max_z": 2.612
        },
        "volume_mm3": 0.757,
        "solid_count": 10,
        "source": "step"
      },
      "C51": {
        "bbox": {
          "min_x": 45.719,
          "min_y": 41.019,
          "min_z": 1.85,
          "max_x": 46.481,
          "max_y": 41.781,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C52": {
        "bbox": {
          "min_x": 32.796,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 36.044,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.687,
        "solid_count": 8,
        "source": "step"
      },
      "C53": {
        "bbox": {
          "min_x": 30.479,
          "min_y": 30.859,
          "min_z": 1.6,
          "max_x": 32.546,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.582,
        "solid_count": 5,
        "source": "step"
      },
      "C54": {
        "bbox": {
          "min_x": 45.719,
          "min_y": 38.479,
          "min_z": 1.85,
          "max_x": 46.481,
          "max_y": 39.241,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C55": {
        "bbox": {
          "min_x": 34.795,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 38.543,
          "max_y": 47.625,
          "max_z": 2.612
        },
        "volume_mm3": 0.722,
        "solid_count": 9,
        "source": "step"
      },
      "C57": {
        "bbox": {
          "min_x": 32.893,
          "min_y": 59.817,
          "min_z": 1.85,
          "max_x": 33.655,
          "max_y": 60.579,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C58": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 35.761,
          "min_z": 1.6,
          "max_x": 44.577,
          "max_y": 36.703,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "L2": {
        "bbox": {
          "min_x": 20.319,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 21.081,
          "max_y": 31.748,
          "max_z": 2.362
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C37": {
        "bbox": {
          "min_x": 24.018,
          "min_y": 47.354,
          "min_z": 1.6,
          "max_x": 26.018,
          "max_y": 48.654,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C38": {
        "bbox": {
          "min_x": 16.57,
          "min_y": 26.938,
          "min_z": 1.6,
          "max_x": 17.87,
          "max_y": 28.938,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C39": {
        "bbox": {
          "min_x": 16.57,
          "min_y": 31.51,
          "min_z": 1.6,
          "max_x": 17.87,
          "max_y": 33.51,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C40": {
        "bbox": {
          "min_x": 24.749,
          "min_y": 28.081,
          "min_z": 1.6,
          "max_x": 26.049,
          "max_y": 30.081,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C41": {
        "bbox": {
          "min_x": 24.78,
          "min_y": 31.86,
          "min_z": 1.6,
          "max_x": 26.78,
          "max_y": 33.16,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C42": {
        "bbox": {
          "min_x": 30.368,
          "min_y": 28.05,
          "min_z": 1.6,
          "max_x": 32.368,
          "max_y": 29.35,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C50": {
        "bbox": {
          "min_x": 37.988,
          "min_y": 28.05,
          "min_z": 1.6,
          "max_x": 39.988,
          "max_y": 29.35,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C56": {
        "bbox": {
          "min_x": 28.083,
          "min_y": 50.658,
          "min_z": 1.6,
          "max_x": 30.083,
          "max_y": 51.958,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "R37": {
        "bbox": {
          "min_x": 17.914,
          "min_y": 47.957,
          "min_z": 1.6,
          "max_x": 18.914,
          "max_y": 48.458,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R38": {
        "bbox": {
          "min_x": 23.497,
          "min_y": 43.948,
          "min_z": 1.6,
          "max_x": 23.998,
          "max_y": 44.948,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R39": {
        "bbox": {
          "min_x": 25.28,
          "min_y": 44.96,
          "min_z": 1.6,
          "max_x": 26.28,
          "max_y": 45.461,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R40": {
        "bbox": {
          "min_x": 23.502,
          "min_y": 42.166,
          "min_z": 1.6,
          "max_x": 24.502,
          "max_y": 42.667,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R41": {
        "bbox": {
          "min_x": 19.438,
          "min_y": 41.404,
          "min_z": 1.6,
          "max_x": 20.438,
          "max_y": 41.905,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R42": {
        "bbox": {
          "min_x": 22.74,
          "min_y": 39.88,
          "min_z": 1.6,
          "max_x": 23.74,
          "max_y": 40.381,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R43": {
        "bbox": {
          "min_x": 23.243,
          "min_y": 25.66,
          "min_z": 1.6,
          "max_x": 23.744,
          "max_y": 26.66,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R44": {
        "bbox": {
          "min_x": 25.28,
          "min_y": 25.91,
          "min_z": 1.6,
          "max_x": 26.28,
          "max_y": 26.411,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R45": {
        "bbox": {
          "min_x": 23.248,
          "min_y": 20.068,
          "min_z": 1.6,
          "max_x": 24.248,
          "max_y": 20.569,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R47": {
        "bbox": {
          "min_x": 34.932,
          "min_y": 28.958,
          "min_z": 1.6,
          "max_x": 35.932,
          "max_y": 29.459,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R48": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 36.76,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 38.01,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "R49": {
        "bbox": {
          "min_x": 32.647,
          "min_y": 56.9,
          "min_z": 1.6,
          "max_x": 33.647,
          "max_y": 57.401,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R50": {
        "bbox": {
          "min_x": 44.33,
          "min_y": 45.214,
          "min_z": 1.6,
          "max_x": 45.33,
          "max_y": 45.715,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R51": {
        "bbox": {
          "min_x": 48.14,
          "min_y": 45.214,
          "min_z": 1.6,
          "max_x": 49.14,
          "max_y": 45.715,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R54": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 40.259,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 43.507,
          "max_z": 2.399
        },
        "volume_mm3": 0.532,
        "solid_count": 10,
        "source": "step"
      },
      "R55": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 38.26,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 40.009,
          "max_z": 2.399
        },
        "volume_mm3": 0.428,
        "solid_count": 7,
        "source": "step"
      },
      "R56": {
        "bbox": {
          "min_x": 16.644,
          "min_y": 54.612,
          "min_z": 1.6,
          "max_x": 17.644,
          "max_y": 55.113,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R57": {
        "bbox": {
          "min_x": 22.74,
          "min_y": 49.786,
          "min_z": 1.6,
          "max_x": 23.74,
          "max_y": 50.287,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R60": {
        "bbox": {
          "min_x": 49.792,
          "min_y": 36.072,
          "min_z": 1.6,
          "max_x": 50.792,
          "max_y": 36.573,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R61": {
        "bbox": {
          "min_x": 46.998,
          "min_y": 36.072,
          "min_z": 1.6,
          "max_x": 47.998,
          "max_y": 36.573,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R62": {
        "bbox": {
          "min_x": 40.902,
          "min_y": 22.61,
          "min_z": 1.6,
          "max_x": 41.902,
          "max_y": 23.111,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R52": {
        "bbox": {
          "min_x": 27.694,
          "min_y": 59.948,
          "min_z": 1.6,
          "max_x": 28.694,
          "max_y": 60.449,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R53": {
        "bbox": {
          "min_x": 28.964,
          "min_y": 58.17,
          "min_z": 1.6,
          "max_x": 29.964,
          "max_y": 58.671,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R46": {
        "bbox": {
          "min_x": 22.232,
          "min_y": 37.975,
          "min_z": 1.6,
          "max_x": 23.232,
          "max_y": 38.476,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R58": {
        "bbox": {
          "min_x": 33.296,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 34.545,
          "max_y": 48.25,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "R59": {
        "bbox": {
          "min_x": 31.796,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 33.046,
          "max_y": 48.25,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "CN3": {
        "bbox": {
          "min_x": 10.35,
          "min_y": 18.542,
          "min_z": 0.4,
          "max_x": 18.35,
          "max_y": 24.942,
          "max_z": 6.41
        },
        "volume_mm3": 110.519,
        "solid_count": 1,
        "source": "step"
      },
      "U17": {
        "bbox": {
          "min_x": 18.428,
          "min_y": 43.7,
          "min_z": 1.6,
          "max_x": 21.448,
          "max_y": 46.72,
          "max_z": 2.36
        },
        "volume_mm3": 6.8,
        "solid_count": 1,
        "source": "step"
      },
      "D2": {
        "bbox": {
          "min_x": 17.526,
          "min_y": 50.374,
          "min_z": 1.6,
          "max_x": 20.318,
          "max_y": 53.254,
          "max_z": 3.237
        },
        "volume_mm3": 6.963,
        "solid_count": 7,
        "source": "step"
      },
      "Q1": {
        "bbox": {
          "min_x": 44.213,
          "min_y": 21.41,
          "min_z": 1.6,
          "max_x": 46.719,
          "max_y": 24.31,
          "max_z": 2.649
        },
        "volume_mm3": 3.601,
        "solid_count": 4,
        "source": "step"
      },
      "Q2": {
        "bbox": {
          "min_x": 35.326,
          "min_y": 21.413,
          "min_z": 1.6,
          "max_x": 37.826,
          "max_y": 24.307,
          "max_z": 2.647
        },
        "volume_mm3": 3.577,
        "solid_count": 4,
        "source": "step"
      },
      "SW5": {
        "bbox": {
          "min_x": 42.938,
          "min_y": 31.822,
          "min_z": 1.6,
          "max_x": 47.738,
          "max_y": 34.722,
          "max_z": 3.55
        },
        "volume_mm3": 16.227,
        "solid_count": 3,
        "source": "step"
      },
      "SW6": {
        "bbox": {
          "min_x": 42.938,
          "min_y": 26.742,
          "min_z": 1.6,
          "max_x": 47.738,
          "max_y": 29.642,
          "max_z": 3.55
        },
        "volume_mm3": 16.227,
        "solid_count": 3,
        "source": "step"
      },
      "U18": {
        "bbox": {
          "min_x": 19.2,
          "min_y": 25.856,
          "min_z": 1.62,
          "max_x": 22.2,
          "max_y": 28.356,
          "max_z": 2.5
        },
        "volume_mm3": 6.597,
        "solid_count": 14,
        "source": "step"
      },
      "U20": {
        "bbox": {
          "min_x": 29.672,
          "min_y": 34.636,
          "min_z": 1.649,
          "max_x": 39.668,
          "max_y": 44.632,
          "max_z": 3.05
        },
        "volume_mm3": 136.337,
        "solid_count": 1,
        "source": "step"
      }
    },
    "ok": true
  },
  "substrate_collisions": [],
  "shell_collisions": [],
  "substrate_collision_count": 0,
  "shell_collision_count": 0,
  "total_collision_volume_mm3": 0.0,
  "components_3d": {
    "C43": {
      "bbox": {
        "min_x": 21.589,
        "min_y": 23.493,
        "min_z": 1.85,
        "max_x": 22.351,
        "max_y": 24.255,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C44": {
      "bbox": {
        "min_x": 26.161,
        "min_y": 35.431,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 36.51,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C45": {
      "bbox": {
        "min_x": 36.294,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 38.734,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.617,
      "solid_count": 6,
      "source": "step"
    },
    "C46": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 43.257,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 44.321,
        "max_z": 2.612
      },
      "volume_mm3": 0.477,
      "solid_count": 2,
      "source": "step"
    },
    "C47": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 31.547,
        "max_y": 48.131,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C48": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 41.258,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 43.007,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C49": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 41.008,
        "max_z": 2.612
      },
      "volume_mm3": 0.757,
      "solid_count": 10,
      "source": "step"
    },
    "C51": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 41.019,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 41.781,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C52": {
      "bbox": {
        "min_x": 32.796,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 36.044,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.687,
      "solid_count": 8,
      "source": "step"
    },
    "C53": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 30.859,
        "min_z": 1.6,
        "max_x": 32.546,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C54": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 38.479,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 39.241,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C55": {
      "bbox": {
        "min_x": 34.795,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 38.543,
        "max_y": 47.625,
        "max_z": 2.612
      },
      "volume_mm3": 0.722,
      "solid_count": 9,
      "source": "step"
    },
    "C57": {
      "bbox": {
        "min_x": 32.893,
        "min_y": 59.817,
        "min_z": 1.85,
        "max_x": 33.655,
        "max_y": 60.579,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C58": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 35.761,
        "min_z": 1.6,
        "max_x": 44.577,
        "max_y": 36.703,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "L2": {
      "bbox": {
        "min_x": 20.319,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 21.081,
        "max_y": 31.748,
        "max_z": 2.362
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C37": {
      "bbox": {
        "min_x": 24.018,
        "min_y": 47.354,
        "min_z": 1.6,
        "max_x": 26.018,
        "max_y": 48.654,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C38": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 26.938,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 28.938,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C39": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 31.51,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 33.51,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C40": {
      "bbox": {
        "min_x": 24.749,
        "min_y": 28.081,
        "min_z": 1.6,
        "max_x": 26.049,
        "max_y": 30.081,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C41": {
      "bbox": {
        "min_x": 24.78,
        "min_y": 31.86,
        "min_z": 1.6,
        "max_x": 26.78,
        "max_y": 33.16,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C42": {
      "bbox": {
        "min_x": 30.368,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 32.368,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C50": {
      "bbox": {
        "min_x": 37.988,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 39.988,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C56": {
      "bbox": {
        "min_x": 28.083,
        "min_y": 50.658,
        "min_z": 1.6,
        "max_x": 30.083,
        "max_y": 51.958,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "R37": {
      "bbox": {
        "min_x": 17.914,
        "min_y": 47.957,
        "min_z": 1.6,
        "max_x": 18.914,
        "max_y": 48.458,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R38": {
      "bbox": {
        "min_x": 23.497,
        "min_y": 43.948,
        "min_z": 1.6,
        "max_x": 23.998,
        "max_y": 44.948,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R39": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 44.96,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 45.461,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R40": {
      "bbox": {
        "min_x": 23.502,
        "min_y": 42.166,
        "min_z": 1.6,
        "max_x": 24.502,
        "max_y": 42.667,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R41": {
      "bbox": {
        "min_x": 19.438,
        "min_y": 41.404,
        "min_z": 1.6,
        "max_x": 20.438,
        "max_y": 41.905,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R42": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 39.88,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 40.381,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R43": {
      "bbox": {
        "min_x": 23.243,
        "min_y": 25.66,
        "min_z": 1.6,
        "max_x": 23.744,
        "max_y": 26.66,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R44": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 25.91,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 26.411,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R45": {
      "bbox": {
        "min_x": 23.248,
        "min_y": 20.068,
        "min_z": 1.6,
        "max_x": 24.248,
        "max_y": 20.569,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R47": {
      "bbox": {
        "min_x": 34.932,
        "min_y": 28.958,
        "min_z": 1.6,
        "max_x": 35.932,
        "max_y": 29.459,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R48": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 38.01,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R49": {
      "bbox": {
        "min_x": 32.647,
        "min_y": 56.9,
        "min_z": 1.6,
        "max_x": 33.647,
        "max_y": 57.401,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R50": {
      "bbox": {
        "min_x": 44.33,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 45.33,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R51": {
      "bbox": {
        "min_x": 48.14,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 49.14,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R54": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 40.259,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 43.507,
        "max_z": 2.399
      },
      "volume_mm3": 0.532,
      "solid_count": 10,
      "source": "step"
    },
    "R55": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 38.26,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 40.009,
        "max_z": 2.399
      },
      "volume_mm3": 0.428,
      "solid_count": 7,
      "source": "step"
    },
    "R56": {
      "bbox": {
        "min_x": 16.644,
        "min_y": 54.612,
        "min_z": 1.6,
        "max_x": 17.644,
        "max_y": 55.113,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R57": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 49.786,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 50.287,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R60": {
      "bbox": {
        "min_x": 49.792,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 50.792,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R61": {
      "bbox": {
        "min_x": 46.998,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 47.998,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R62": {
      "bbox": {
        "min_x": 40.902,
        "min_y": 22.61,
        "min_z": 1.6,
        "max_x": 41.902,
        "max_y": 23.111,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R52": {
      "bbox": {
        "min_x": 27.694,
        "min_y": 59.948,
        "min_z": 1.6,
        "max_x": 28.694,
        "max_y": 60.449,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R53": {
      "bbox": {
        "min_x": 28.964,
        "min_y": 58.17,
        "min_z": 1.6,
        "max_x": 29.964,
        "max_y": 58.671,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R46": {
      "bbox": {
        "min_x": 22.232,
        "min_y": 37.975,
        "min_z": 1.6,
        "max_x": 23.232,
        "max_y": 38.476,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R58": {
      "bbox": {
        "min_x": 33.296,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 34.545,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R59": {
      "bbox": {
        "min_x": 31.796,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 33.046,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "CN3": {
      "bbox": {
        "min_x": 10.35,
        "min_y": 18.542,
        "min_z": 0.4,
        "max_x": 18.35,
        "max_y": 24.942,
        "max_z": 6.41
      },
      "volume_mm3": 110.519,
      "solid_count": 1,
      "source": "step"
    },
    "U17": {
      "bbox": {
        "min_x": 18.428,
        "min_y": 43.7,
        "min_z": 1.6,
        "max_x": 21.448,
        "max_y": 46.72,
        "max_z": 2.36
      },
      "volume_mm3": 6.8,
      "solid_count": 1,
      "source": "step"
    },
    "D2": {
      "bbox": {
        "min_x": 17.526,
        "min_y": 50.374,
        "min_z": 1.6,
        "max_x": 20.318,
        "max_y": 53.254,
        "max_z": 3.237
      },
      "volume_mm3": 6.963,
      "solid_count": 7,
      "source": "step"
    },
    "Q1": {
      "bbox": {
        "min_x": 44.213,
        "min_y": 21.41,
        "min_z": 1.6,
        "max_x": 46.719,
        "max_y": 24.31,
        "max_z": 2.649
      },
      "volume_mm3": 3.601,
      "solid_count": 4,
      "source": "step"
    },
    "Q2": {
      "bbox": {
        "min_x": 35.326,
        "min_y": 21.413,
        "min_z": 1.6,
        "max_x": 37.826,
        "max_y": 24.307,
        "max_z": 2.647
      },
      "volume_mm3": 3.577,
      "solid_count": 4,
      "source": "step"
    },
    "SW5": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 31.822,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 34.722,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "SW6": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 26.742,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 29.642,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "U18": {
      "bbox": {
        "min_x": 19.2,
        "min_y": 25.856,
        "min_z": 1.62,
        "max_x": 22.2,
        "max_y": 28.356,
        "max_z": 2.5
      },
      "volume_mm3": 6.597,
      "solid_count": 14,
      "source": "step"
    },
    "U20": {
      "bbox": {
        "min_x": 29.672,
        "min_y": 34.636,
        "min_z": 1.649,
        "max_x": 39.668,
        "max_y": 44.632,
        "max_z": 3.05
      },
      "volume_mm3": 136.337,
      "solid_count": 1,
      "source": "step"
    }
  },
  "audit_status": "INCOMPLETE",
  "ok_zero_collision": false,
  "coverage_incomplete": true,
  "coverage": {
    "total_components": 63,
    "mapped_count": 58,
    "no_model_count": 3,
    "mesh_dropped_count": 2,
    "no_height_count": 0,
    "counts": {
      "mapped": 58,
      "no_model": 3,
      "mesh_dropped": 2,
      "no_height": 0
    },
    "overridden_count": 0,
    "effective_covered_count": 58,
    "coverage_ratio": 0.9206,
    "uncovered_count": 5,
    "uncovered_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "raw_uncovered_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "overridden_designators": [],
    "incomplete": true,
    "verdict": "未完成：存在 5 颗未覆盖器件（C35, C36, U19, USBC3, U22），禁止判定零干涉",
    "coverage_report_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\coverage_report.json",
    "override_template_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\height_override.template.json",
    "components": [
      {
        "designator": "C35",
        "status": "no_model",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 48.385,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C36",
        "status": "no_model",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 14.731,
        "y_mm": 45.21,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C37",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.018,
        "y_mm": 48.004,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C38",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 27.938,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C39",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 32.51,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C40",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.399,
        "y_mm": 29.081,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C41",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 32.51,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C42",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 31.368,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C43",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 21.97,
        "y_mm": 23.874,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C44",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 35.812,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C45",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 38.353,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C46",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 43.94,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C47",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 47.75,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C48",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 41.908,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C49",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 39.876,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C50",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 38.988,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C51",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 41.4,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C52",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 34.416,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C53",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 31.24,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C54",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 38.86,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C55",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 36.957,
        "y_mm": 47.244,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C56",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 29.083,
        "y_mm": 51.308,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C57",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 33.274,
        "y_mm": 60.198,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "CN3",
        "status": "mapped",
        "footprint": "CONN-TH_3P-P2.00_DEALON_PH-3AW_C2904959",
        "layer_id": 1,
        "x_mm": 14.35,
        "y_mm": 24.636,
        "footprint_width_mm": 8.015,
        "footprint_length_mm": 6.154,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "D2",
        "status": "mapped",
        "footprint": "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
        "layer_id": 1,
        "x_mm": 18.922,
        "y_mm": 51.814,
        "footprint_width_mm": 2.569,
        "footprint_length_mm": 3.207,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "L2",
        "status": "mapped",
        "footprint": "IND-SMD_L4.0-W4.0-A",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 31.367,
        "footprint_width_mm": 4.165,
        "footprint_length_mm": 4.192,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R37",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 18.414,
        "y_mm": 48.207,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R38",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 44.448,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R39",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 45.21,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R40",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 24.002,
        "y_mm": 42.416,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R41",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 41.654,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R42",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 40.13,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R43",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.494,
        "y_mm": 26.16,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R44",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 26.16,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R45",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 20.318,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R47",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 35.432,
        "y_mm": 29.208,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R48",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 37.336,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R49",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.147,
        "y_mm": 57.15,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R50",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 44.83,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R51",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 48.64,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R54",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 40.892,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R55",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 39.114,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R56",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 17.144,
        "y_mm": 54.862,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R57",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 50.036,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW5",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 33.272,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW6",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 28.192,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U18",
        "status": "mapped",
        "footprint": "VQFN-HR-15_L3.0-W2.5-P0.50-BL_TPS63070RNMR",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 26.922,
        "footprint_width_mm": 3.0,
        "footprint_length_mm": 3.077,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U19",
        "status": "mesh_dropped",
        "footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
        "layer_id": 1,
        "x_mm": 9.651,
        "y_mm": 30.478,
        "footprint_width_mm": 5.207,
        "footprint_length_mm": 13.525,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U20",
        "status": "mapped",
        "footprint": "LQFP-64_L10.0-W10.0-P0.50-LS12.0-BL",
        "layer_id": 1,
        "x_mm": 34.67,
        "y_mm": 39.622,
        "footprint_width_mm": 14.119,
        "footprint_length_mm": 11.32,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "USBC3",
        "status": "mesh_dropped",
        "footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
        "layer_id": 1,
        "x_mm": 12.318,
        "y_mm": 51.814,
        "footprint_width_mm": 6.3,
        "footprint_length_mm": 8.94,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U17",
        "status": "mapped",
        "footprint": "QFN-16_L3.0-W3.0-P0.50-TL-EP1.7",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 45.21,
        "footprint_width_mm": 11.195,
        "footprint_length_mm": 3.8,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U22",
        "status": "no_model",
        "footprint": "WIFIM-SMD_ESPC3-12",
        "layer_id": 1,
        "x_mm": 43.433,
        "y_mm": 56.513,
        "footprint_width_mm": 17.268,
        "footprint_length_mm": 25.518,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C58",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 44.196,
        "y_mm": 36.322,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q1",
        "status": "mapped",
        "footprint": "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 45.466,
        "y_mm": 22.86,
        "footprint_width_mm": 2.453,
        "footprint_length_mm": 3.0,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q2",
        "status": "mapped",
        "footprint": "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 36.576,
        "y_mm": 22.86,
        "footprint_width_mm": 2.186,
        "footprint_length_mm": 3.052,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R60",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 50.292,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R61",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 47.498,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R62",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 41.402,
        "y_mm": 22.86,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R52",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 28.194,
        "y_mm": 60.198,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R53",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 29.464,
        "y_mm": 58.42,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R46",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 22.732,
        "y_mm": 38.225,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R58",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.908,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R59",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 32.384,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      }
    ]
  },
  "evidence_grade": {
    "local_static": [
      "epcb2 器件坐标清单（本地解析，可复现）",
      "板框轮廓与元件层 id 读取",
      "导出的整板 STEP 与外壳 STEP 的实体干涉体积计算",
      "substrate_collisions / shell_collisions 明细与推荐挖槽"
    ],
    "client_required": [
      "嘉立创原生 DRC（含 Maximum Height 规则）",
      "epcb2 格式合规性校验",
      "本次 run_client_drc=False，DRC 未执行（结论不完整）"
    ]
  },
  "summary": "未完成：存在 5 颗未覆盖器件，禁止判定零干涉；器件 63 个；基板干涉 0 处；外壳干涉 0 处；干涉体积 0.0 mm³",
  "coverage_warning": "体检未完成：存在 5 颗无 3D 模型或漏导器件（C35, C36, U19, USBC3, U22），禁止判定零干涉。请填写 <REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_before_override\\height_override.template.json 后重测。"
}
```

## audit_after_override

```json
{
  "task": "audit_3d_project",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\knee_v11_p01_test.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\pcb\\PCB1_11.epcb2",
  "work_dir": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_after_override",
  "shell_step_path": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_assembly.step",
  "component_count": 63,
  "components": [
    {
      "designator": "C35",
      "x_mm": 20.7,
      "y_mm": 48.385,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C36",
      "x_mm": 14.731,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C37",
      "x_mm": 25.018,
      "y_mm": 48.004,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C38",
      "x_mm": 17.2202,
      "y_mm": 27.938,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C39",
      "x_mm": 17.2202,
      "y_mm": 32.51,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C40",
      "x_mm": 25.399,
      "y_mm": 29.081,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C41",
      "x_mm": 25.78,
      "y_mm": 32.51,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C42",
      "x_mm": 31.368,
      "y_mm": 28.7,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C43",
      "x_mm": 21.97,
      "y_mm": 23.874,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C44",
      "x_mm": 26.542,
      "y_mm": 35.812,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C45",
      "x_mm": 38.353,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "C46",
      "x_mm": 42.798,
      "y_mm": 43.94,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C47",
      "x_mm": 30.86,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "C48",
      "x_mm": 42.798,
      "y_mm": 41.908,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C49",
      "x_mm": 42.798,
      "y_mm": 39.876,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C50",
      "x_mm": 38.988,
      "y_mm": 28.7,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C51",
      "x_mm": 46.1,
      "y_mm": 41.4,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C52",
      "x_mm": 34.416,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "C53",
      "x_mm": 30.86,
      "y_mm": 31.24,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C54",
      "x_mm": 46.1,
      "y_mm": 38.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C55",
      "x_mm": 36.957,
      "y_mm": 47.244,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C56",
      "x_mm": 29.083,
      "y_mm": 51.308,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "C57",
      "x_mm": 33.274,
      "y_mm": 60.198,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "CN3",
      "x_mm": 14.35,
      "y_mm": 24.636,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "D2",
      "x_mm": 18.922,
      "y_mm": 51.814,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "L2",
      "x_mm": 20.7,
      "y_mm": 31.367,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R37",
      "x_mm": 18.414,
      "y_mm": 48.2072,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R38",
      "x_mm": 23.748,
      "y_mm": 44.448,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "R39",
      "x_mm": 25.78,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R40",
      "x_mm": 24.002,
      "y_mm": 42.416,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R41",
      "x_mm": 19.938,
      "y_mm": 41.654,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R42",
      "x_mm": 23.24,
      "y_mm": 40.13,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R43",
      "x_mm": 23.494,
      "y_mm": 26.16,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "R44",
      "x_mm": 25.78,
      "y_mm": 26.16,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R45",
      "x_mm": 23.748,
      "y_mm": 20.318,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R47",
      "x_mm": 35.432,
      "y_mm": 29.208,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R48",
      "x_mm": 26.542,
      "y_mm": 37.336,
      "layer_id": 1,
      "angle": 180.0,
      "locked": false
    },
    {
      "designator": "R49",
      "x_mm": 33.147,
      "y_mm": 57.15,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R50",
      "x_mm": 44.83,
      "y_mm": 45.464,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R51",
      "x_mm": 48.64,
      "y_mm": 45.464,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R54",
      "x_mm": 26.542,
      "y_mm": 40.892,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R55",
      "x_mm": 26.542,
      "y_mm": 39.114,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R56",
      "x_mm": 17.144,
      "y_mm": 54.862,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R57",
      "x_mm": 23.24,
      "y_mm": 50.036,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW5",
      "x_mm": 45.338,
      "y_mm": 33.272,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW6",
      "x_mm": 45.338,
      "y_mm": 28.192,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U18",
      "x_mm": 20.7,
      "y_mm": 26.922,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U19",
      "x_mm": 9.651,
      "y_mm": 30.478,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "U20",
      "x_mm": 34.67,
      "y_mm": 39.622,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "USBC3",
      "x_mm": 12.318,
      "y_mm": 51.814,
      "layer_id": 1,
      "angle": 270.0,
      "locked": false
    },
    {
      "designator": "U17",
      "x_mm": 19.938,
      "y_mm": 45.21,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "U22",
      "x_mm": 43.433,
      "y_mm": 56.513,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C58",
      "x_mm": 44.196,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 90.0,
      "locked": false
    },
    {
      "designator": "Q1",
      "x_mm": 45.466,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "Q2",
      "x_mm": 36.576,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R60",
      "x_mm": 50.292,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R61",
      "x_mm": 47.498,
      "y_mm": 36.322,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R62",
      "x_mm": 41.402,
      "y_mm": 22.86,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R52",
      "x_mm": 28.194,
      "y_mm": 60.198,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R53",
      "x_mm": 29.464,
      "y_mm": 58.42,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R46",
      "x_mm": 22.732,
      "y_mm": 38.225,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "R58",
      "x_mm": 33.908,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": -90.0,
      "locked": false
    },
    {
      "designator": "R59",
      "x_mm": 32.384,
      "y_mm": 47.75,
      "layer_id": 1,
      "angle": -90.0,
      "locked": false
    }
  ],
  "board_outline_mm": [
    [
      8.0,
      16.0
    ],
    [
      8.0,
      65.5
    ],
    [
      52.45,
      65.5
    ],
    [
      52.45,
      16.0
    ],
    [
      8.0,
      16.0
    ]
  ],
  "format_validation": {
    "ok_authored": true,
    "summary": {
      "error": 9,
      "warning": 6,
      "info": 1,
      "byCode": {
        "SCHEMA_REQUIRED": 9,
        "REF_DANGLING": 6,
        "REF_UNVERIFIABLE": 1
      }
    },
    "authored_errors": [],
    "builtin_baseline_count": 9,
    "legacy_warning_count": 6,
    "all_problems": [
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2684,
        "fileLine": 2685,
        "offset": 802749,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2685,
        "fileLine": 2686,
        "offset": 802848,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2686,
        "fileLine": 2687,
        "offset": 802960,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 41,
        "docUuid": "cc8f2ab36ec1c8b0",
        "docType": "FOOTPRINT",
        "recordIndex": 2687,
        "fileLine": 2688,
        "offset": 803066,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\"]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"preferenceConfig\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "preferenceConfig",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2990,
        "fileLine": 2991,
        "offset": 1280210,
        "type": "PREFERENCE",
        "id": "PREFERENCE"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2995,
        "fileLine": 2996,
        "offset": 1282166,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2996,
        "fileLine": 2997,
        "offset": 1282257,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2997,
        "fileLine": 2998,
        "offset": 1282361,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 2998,
        "fileLine": 2999,
        "offset": 1282459,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"182b08da8bcd57e8\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "182b08da8bcd57e8",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 3611,
        "fileLine": 3612,
        "offset": 1451557,
        "type": "POURED",
        "id": "[\"POURED\",\"182b08da8bcd57e8\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"b531e53b2aa2b770\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "b531e53b2aa2b770",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 3612,
        "fileLine": 3613,
        "offset": 1519552,
        "type": "POURED",
        "id": "[\"POURED\",\"b531e53b2aa2b770\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"4ca61a1819e2328b\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "4ca61a1819e2328b",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4779,
        "fileLine": 4780,
        "offset": 1759099,
        "type": "POURED",
        "id": "[\"POURED\",\"4ca61a1819e2328b\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"ea198819088283f3\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "ea198819088283f3",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4780,
        "fileLine": 4781,
        "offset": 1789380,
        "type": "POURED",
        "id": "[\"POURED\",\"ea198819088283f3\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"e083bcd61fccf16d\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "e083bcd61fccf16d",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4781,
        "fileLine": 4782,
        "offset": 1863587,
        "type": "POURED",
        "id": "[\"POURED\",\"e083bcd61fccf16d\"]"
      },
      {
        "severity": "warning",
        "code": "REF_DANGLING",
        "message": "POURED 的父覆铜 \"edf3bef955e5f61e\" 不存在或不是 POUR",
        "hint": "POURED 的 id 约定是 [\"POURED\", 父 POUR 的 id]；删 POUR 时应一并删除它（存量数据里可能有残留）。",
        "field": "id[1]",
        "value": "edf3bef955e5f61e",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 4782,
        "fileLine": 4783,
        "offset": 1910607,
        "type": "POURED",
        "id": "[\"POURED\",\"edf3bef955e5f61e\"]"
      },
      {
        "severity": "info",
        "code": "REF_UNVERIFIABLE",
        "message": "META.board=\"6e30fcad106e12cc\" 指向工程内另一份文档；本文件不含该文档，无法校验",
        "field": "board",
        "value": "6e30fcad106e12cc",
        "docIndex": 72,
        "docUuid": "9cf1e56e805f3f12",
        "docType": "PCB",
        "recordIndex": 5714,
        "fileLine": 5715,
        "offset": 2283107,
        "type": "META",
        "id": "META"
      }
    ],
    "ok": true
  },
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\v11_board_dropped5.step",
  "interference_check": {
    "audit_status": "COLLISION_DETECTED",
    "ok_zero_collision": false,
    "coverage_incomplete": false,
    "coverage": {
      "total_components": 63,
      "mapped_count": 58,
      "no_model_count": 3,
      "mesh_dropped_count": 2,
      "no_height_count": 0,
      "counts": {
        "mapped": 58,
        "no_model": 3,
        "mesh_dropped": 2,
        "no_height": 0
      },
      "overridden_count": 5,
      "effective_covered_count": 63,
      "coverage_ratio": 1.0,
      "uncovered_count": 0,
      "uncovered_designators": [],
      "raw_uncovered_designators": [
        "C35",
        "C36",
        "U19",
        "USBC3",
        "U22"
      ],
      "overridden_designators": [
        "C35",
        "C36",
        "U19",
        "USBC3",
        "U22"
      ],
      "incomplete": false,
      "verdict": "已完成（含 5 颗保守碰撞盒补充）",
      "coverage_report_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_after_override\\coverage_report.json",
      "override_template_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_after_override\\height_override.template.json",
      "components": [
        {
          "designator": "C35",
          "status": "no_model",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 48.385,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": true,
          "override_height_mm": 1.2,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C36",
          "status": "no_model",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 14.731,
          "y_mm": 45.21,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": true,
          "override_height_mm": 1.2,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C37",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.018,
          "y_mm": 48.004,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C38",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 17.22,
          "y_mm": 27.938,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C39",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 17.22,
          "y_mm": 32.51,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C40",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.399,
          "y_mm": 29.081,
          "footprint_width_mm": 3.927,
          "footprint_length_mm": 4.572,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C41",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 32.51,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C42",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 31.368,
          "y_mm": 28.7,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C43",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 21.97,
          "y_mm": 23.874,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C44",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 35.812,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C45",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 38.353,
          "y_mm": 31.367,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C46",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 43.94,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C47",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 30.86,
          "y_mm": 47.75,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C48",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 41.908,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C49",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 42.798,
          "y_mm": 39.876,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C50",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 38.988,
          "y_mm": 28.7,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C51",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 46.1,
          "y_mm": 41.4,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C52",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 34.416,
          "y_mm": 31.367,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C53",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 30.86,
          "y_mm": 31.24,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C54",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 46.1,
          "y_mm": 38.86,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C55",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 36.957,
          "y_mm": 47.244,
          "footprint_width_mm": 3.16,
          "footprint_length_mm": 1.748,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C56",
          "status": "mapped",
          "footprint": "C0805",
          "layer_id": 1,
          "x_mm": 29.083,
          "y_mm": 51.308,
          "footprint_width_mm": 4.572,
          "footprint_length_mm": 3.927,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "C57",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 33.274,
          "y_mm": 60.198,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "CN3",
          "status": "mapped",
          "footprint": "CONN-TH_3P-P2.00_DEALON_PH-3AW_C2904959",
          "layer_id": 1,
          "x_mm": 14.35,
          "y_mm": 24.636,
          "footprint_width_mm": 8.015,
          "footprint_length_mm": 6.154,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "D2",
          "status": "mapped",
          "footprint": "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
          "layer_id": 1,
          "x_mm": 18.922,
          "y_mm": 51.814,
          "footprint_width_mm": 2.569,
          "footprint_length_mm": 3.207,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "L2",
          "status": "mapped",
          "footprint": "IND-SMD_L4.0-W4.0-A",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 31.367,
          "footprint_width_mm": 4.165,
          "footprint_length_mm": 4.192,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R37",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 18.414,
          "y_mm": 48.207,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R38",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.748,
          "y_mm": 44.448,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R39",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 45.21,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R40",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 24.002,
          "y_mm": 42.416,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R41",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 19.938,
          "y_mm": 41.654,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R42",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.24,
          "y_mm": 40.13,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R43",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.494,
          "y_mm": 26.16,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R44",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 25.78,
          "y_mm": 26.16,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R45",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.748,
          "y_mm": 20.318,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R47",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 35.432,
          "y_mm": 29.208,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R48",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 37.336,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R49",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 33.147,
          "y_mm": 57.15,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R50",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 44.83,
          "y_mm": 45.464,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R51",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 48.64,
          "y_mm": 45.464,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R54",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 40.892,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R55",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 26.542,
          "y_mm": 39.114,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R56",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 17.144,
          "y_mm": 54.862,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R57",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 23.24,
          "y_mm": 50.036,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "SW5",
          "status": "mapped",
          "footprint": "SW-SMD_L3.9-W3.0-P4.45",
          "layer_id": 1,
          "x_mm": 45.338,
          "y_mm": 33.272,
          "footprint_width_mm": 4.052,
          "footprint_length_mm": 3.082,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "SW6",
          "status": "mapped",
          "footprint": "SW-SMD_L3.9-W3.0-P4.45",
          "layer_id": 1,
          "x_mm": 45.338,
          "y_mm": 28.192,
          "footprint_width_mm": 4.052,
          "footprint_length_mm": 3.082,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U18",
          "status": "mapped",
          "footprint": "VQFN-HR-15_L3.0-W2.5-P0.50-BL_TPS63070RNMR",
          "layer_id": 1,
          "x_mm": 20.7,
          "y_mm": 26.922,
          "footprint_width_mm": 3.0,
          "footprint_length_mm": 3.077,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U19",
          "status": "mesh_dropped",
          "footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
          "layer_id": 1,
          "x_mm": 9.651,
          "y_mm": 30.478,
          "footprint_width_mm": 5.207,
          "footprint_length_mm": 13.525,
          "override_applied": true,
          "override_height_mm": 18.0,
          "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
        },
        {
          "designator": "U20",
          "status": "mapped",
          "footprint": "LQFP-64_L10.0-W10.0-P0.50-LS12.0-BL",
          "layer_id": 1,
          "x_mm": 34.67,
          "y_mm": 39.622,
          "footprint_width_mm": 14.119,
          "footprint_length_mm": 11.32,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "USBC3",
          "status": "mesh_dropped",
          "footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
          "layer_id": 1,
          "x_mm": 12.318,
          "y_mm": 51.814,
          "footprint_width_mm": 6.3,
          "footprint_length_mm": 8.94,
          "override_applied": true,
          "override_height_mm": 1.2,
          "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
        },
        {
          "designator": "U17",
          "status": "mapped",
          "footprint": "QFN-16_L3.0-W3.0-P0.50-TL-EP1.7",
          "layer_id": 1,
          "x_mm": 19.938,
          "y_mm": 45.21,
          "footprint_width_mm": 11.195,
          "footprint_length_mm": 3.8,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "U22",
          "status": "no_model",
          "footprint": "WIFIM-SMD_ESPC3-12",
          "layer_id": 1,
          "x_mm": 43.433,
          "y_mm": 56.513,
          "footprint_width_mm": 17.268,
          "footprint_length_mm": 25.518,
          "override_applied": true,
          "override_height_mm": 2.5,
          "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
        },
        {
          "designator": "C58",
          "status": "mapped",
          "footprint": "C0402",
          "layer_id": 1,
          "x_mm": 44.196,
          "y_mm": 36.322,
          "footprint_width_mm": 1.748,
          "footprint_length_mm": 3.16,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "Q1",
          "status": "mapped",
          "footprint": "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
          "layer_id": 1,
          "x_mm": 45.466,
          "y_mm": 22.86,
          "footprint_width_mm": 2.453,
          "footprint_length_mm": 3.0,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "Q2",
          "status": "mapped",
          "footprint": "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR",
          "layer_id": 1,
          "x_mm": 36.576,
          "y_mm": 22.86,
          "footprint_width_mm": 2.186,
          "footprint_length_mm": 3.052,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R60",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 50.292,
          "y_mm": 36.322,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R61",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 47.498,
          "y_mm": 36.322,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R62",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 41.402,
          "y_mm": 22.86,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R52",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 28.194,
          "y_mm": 60.198,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R53",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 29.464,
          "y_mm": 58.42,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R46",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 22.732,
          "y_mm": 38.225,
          "footprint_width_mm": 1.888,
          "footprint_length_mm": 0.997,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R58",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 33.908,
          "y_mm": 47.75,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        },
        {
          "designator": "R59",
          "status": "mapped",
          "footprint": "R0402",
          "layer_id": 1,
          "x_mm": 32.384,
          "y_mm": 47.75,
          "footprint_width_mm": 0.997,
          "footprint_length_mm": 1.888,
          "override_applied": false,
          "override_height_mm": null,
          "reason": "STEP 实体映射正常"
        }
      ]
    },
    "substrate_collision_count": 0,
    "shell_collision_count": 1,
    "total_interference_volume_mm3": 192.754,
    "substrate_collisions": [],
    "shell_collisions": [
      {
        "type": "SHELL_COLLISION",
        "designator": "U19",
        "intersection_volume_mm3": 192.754,
        "z_intrusion_mm": 18.0,
        "comp_bbox_mm": {
          "min_x": 6.748,
          "min_y": 23.416,
          "min_z": 1.6,
          "max_x": 12.555,
          "max_y": 37.541,
          "max_z": 19.6
        }
      }
    ],
    "components_3d": {
      "C43": {
        "bbox": {
          "min_x": 21.589,
          "min_y": 23.493,
          "min_z": 1.85,
          "max_x": 22.351,
          "max_y": 24.255,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C44": {
        "bbox": {
          "min_x": 26.161,
          "min_y": 35.431,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 36.51,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "C45": {
        "bbox": {
          "min_x": 36.294,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 38.734,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.617,
        "solid_count": 6,
        "source": "step"
      },
      "C46": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 43.257,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 44.321,
          "max_z": 2.612
        },
        "volume_mm3": 0.477,
        "solid_count": 2,
        "source": "step"
      },
      "C47": {
        "bbox": {
          "min_x": 30.479,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 31.547,
          "max_y": 48.131,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "C48": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 41.258,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 43.007,
          "max_z": 2.612
        },
        "volume_mm3": 0.582,
        "solid_count": 5,
        "source": "step"
      },
      "C49": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 36.76,
          "min_z": 1.6,
          "max_x": 43.179,
          "max_y": 41.008,
          "max_z": 2.612
        },
        "volume_mm3": 0.757,
        "solid_count": 10,
        "source": "step"
      },
      "C51": {
        "bbox": {
          "min_x": 45.719,
          "min_y": 41.019,
          "min_z": 1.85,
          "max_x": 46.481,
          "max_y": 41.781,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C52": {
        "bbox": {
          "min_x": 32.796,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 36.044,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.687,
        "solid_count": 8,
        "source": "step"
      },
      "C53": {
        "bbox": {
          "min_x": 30.479,
          "min_y": 30.859,
          "min_z": 1.6,
          "max_x": 32.546,
          "max_y": 34.636,
          "max_z": 2.612
        },
        "volume_mm3": 0.582,
        "solid_count": 5,
        "source": "step"
      },
      "C54": {
        "bbox": {
          "min_x": 45.719,
          "min_y": 38.479,
          "min_z": 1.85,
          "max_x": 46.481,
          "max_y": 39.241,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C55": {
        "bbox": {
          "min_x": 34.795,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 38.543,
          "max_y": 47.625,
          "max_z": 2.612
        },
        "volume_mm3": 0.722,
        "solid_count": 9,
        "source": "step"
      },
      "C57": {
        "bbox": {
          "min_x": 32.893,
          "min_y": 59.817,
          "min_z": 1.85,
          "max_x": 33.655,
          "max_y": 60.579,
          "max_z": 2.612
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C58": {
        "bbox": {
          "min_x": 39.668,
          "min_y": 35.761,
          "min_z": 1.6,
          "max_x": 44.577,
          "max_y": 36.703,
          "max_z": 2.612
        },
        "volume_mm3": 0.512,
        "solid_count": 3,
        "source": "step"
      },
      "L2": {
        "bbox": {
          "min_x": 20.319,
          "min_y": 30.986,
          "min_z": 1.6,
          "max_x": 21.081,
          "max_y": 31.748,
          "max_z": 2.362
        },
        "volume_mm3": 0.442,
        "solid_count": 1,
        "source": "step"
      },
      "C37": {
        "bbox": {
          "min_x": 24.018,
          "min_y": 47.354,
          "min_z": 1.6,
          "max_x": 26.018,
          "max_y": 48.654,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C38": {
        "bbox": {
          "min_x": 16.57,
          "min_y": 26.938,
          "min_z": 1.6,
          "max_x": 17.87,
          "max_y": 28.938,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C39": {
        "bbox": {
          "min_x": 16.57,
          "min_y": 31.51,
          "min_z": 1.6,
          "max_x": 17.87,
          "max_y": 33.51,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C40": {
        "bbox": {
          "min_x": 24.749,
          "min_y": 28.081,
          "min_z": 1.6,
          "max_x": 26.049,
          "max_y": 30.081,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C41": {
        "bbox": {
          "min_x": 24.78,
          "min_y": 31.86,
          "min_z": 1.6,
          "max_x": 26.78,
          "max_y": 33.16,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C42": {
        "bbox": {
          "min_x": 30.368,
          "min_y": 28.05,
          "min_z": 1.6,
          "max_x": 32.368,
          "max_y": 29.35,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C50": {
        "bbox": {
          "min_x": 37.988,
          "min_y": 28.05,
          "min_z": 1.6,
          "max_x": 39.988,
          "max_y": 29.35,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "C56": {
        "bbox": {
          "min_x": 28.083,
          "min_y": 50.658,
          "min_z": 1.6,
          "max_x": 30.083,
          "max_y": 51.958,
          "max_z": 2.9
        },
        "volume_mm3": 3.262,
        "solid_count": 1,
        "source": "step"
      },
      "R37": {
        "bbox": {
          "min_x": 17.914,
          "min_y": 47.957,
          "min_z": 1.6,
          "max_x": 18.914,
          "max_y": 48.458,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R38": {
        "bbox": {
          "min_x": 23.497,
          "min_y": 43.948,
          "min_z": 1.6,
          "max_x": 23.998,
          "max_y": 44.948,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R39": {
        "bbox": {
          "min_x": 25.28,
          "min_y": 44.96,
          "min_z": 1.6,
          "max_x": 26.28,
          "max_y": 45.461,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R40": {
        "bbox": {
          "min_x": 23.502,
          "min_y": 42.166,
          "min_z": 1.6,
          "max_x": 24.502,
          "max_y": 42.667,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R41": {
        "bbox": {
          "min_x": 19.438,
          "min_y": 41.404,
          "min_z": 1.6,
          "max_x": 20.438,
          "max_y": 41.905,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R42": {
        "bbox": {
          "min_x": 22.74,
          "min_y": 39.88,
          "min_z": 1.6,
          "max_x": 23.74,
          "max_y": 40.381,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R43": {
        "bbox": {
          "min_x": 23.243,
          "min_y": 25.66,
          "min_z": 1.6,
          "max_x": 23.744,
          "max_y": 26.66,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R44": {
        "bbox": {
          "min_x": 25.28,
          "min_y": 25.91,
          "min_z": 1.6,
          "max_x": 26.28,
          "max_y": 26.411,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R45": {
        "bbox": {
          "min_x": 23.248,
          "min_y": 20.068,
          "min_z": 1.6,
          "max_x": 24.248,
          "max_y": 20.569,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R47": {
        "bbox": {
          "min_x": 34.932,
          "min_y": 28.958,
          "min_z": 1.6,
          "max_x": 35.932,
          "max_y": 29.459,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R48": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 36.76,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 38.01,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "R49": {
        "bbox": {
          "min_x": 32.647,
          "min_y": 56.9,
          "min_z": 1.6,
          "max_x": 33.647,
          "max_y": 57.401,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R50": {
        "bbox": {
          "min_x": 44.33,
          "min_y": 45.214,
          "min_z": 1.6,
          "max_x": 45.33,
          "max_y": 45.715,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R51": {
        "bbox": {
          "min_x": 48.14,
          "min_y": 45.214,
          "min_z": 1.6,
          "max_x": 49.14,
          "max_y": 45.715,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R54": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 40.259,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 43.507,
          "max_z": 2.399
        },
        "volume_mm3": 0.532,
        "solid_count": 10,
        "source": "step"
      },
      "R55": {
        "bbox": {
          "min_x": 26.042,
          "min_y": 38.26,
          "min_z": 1.6,
          "max_x": 29.672,
          "max_y": 40.009,
          "max_z": 2.399
        },
        "volume_mm3": 0.428,
        "solid_count": 7,
        "source": "step"
      },
      "R56": {
        "bbox": {
          "min_x": 16.644,
          "min_y": 54.612,
          "min_z": 1.6,
          "max_x": 17.644,
          "max_y": 55.113,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R57": {
        "bbox": {
          "min_x": 22.74,
          "min_y": 49.786,
          "min_z": 1.6,
          "max_x": 23.74,
          "max_y": 50.287,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R60": {
        "bbox": {
          "min_x": 49.792,
          "min_y": 36.072,
          "min_z": 1.6,
          "max_x": 50.792,
          "max_y": 36.573,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R61": {
        "bbox": {
          "min_x": 46.998,
          "min_y": 36.072,
          "min_z": 1.6,
          "max_x": 47.998,
          "max_y": 36.573,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R62": {
        "bbox": {
          "min_x": 40.902,
          "min_y": 22.61,
          "min_z": 1.6,
          "max_x": 41.902,
          "max_y": 23.111,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R52": {
        "bbox": {
          "min_x": 27.694,
          "min_y": 59.948,
          "min_z": 1.6,
          "max_x": 28.694,
          "max_y": 60.449,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R53": {
        "bbox": {
          "min_x": 28.964,
          "min_y": 58.17,
          "min_z": 1.6,
          "max_x": 29.964,
          "max_y": 58.671,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R46": {
        "bbox": {
          "min_x": 22.232,
          "min_y": 37.975,
          "min_z": 1.6,
          "max_x": 23.232,
          "max_y": 38.476,
          "max_z": 1.96
        },
        "volume_mm3": 0.288,
        "solid_count": 3,
        "source": "step"
      },
      "R58": {
        "bbox": {
          "min_x": 33.296,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 34.545,
          "max_y": 48.25,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "R59": {
        "bbox": {
          "min_x": 31.796,
          "min_y": 44.632,
          "min_z": 1.6,
          "max_x": 33.046,
          "max_y": 48.25,
          "max_z": 2.399
        },
        "volume_mm3": 0.393,
        "solid_count": 6,
        "source": "step"
      },
      "CN3": {
        "bbox": {
          "min_x": 10.35,
          "min_y": 18.542,
          "min_z": 0.4,
          "max_x": 18.35,
          "max_y": 24.942,
          "max_z": 6.41
        },
        "volume_mm3": 110.519,
        "solid_count": 1,
        "source": "step"
      },
      "U17": {
        "bbox": {
          "min_x": 18.428,
          "min_y": 43.7,
          "min_z": 1.6,
          "max_x": 21.448,
          "max_y": 46.72,
          "max_z": 2.36
        },
        "volume_mm3": 6.8,
        "solid_count": 1,
        "source": "step"
      },
      "D2": {
        "bbox": {
          "min_x": 17.526,
          "min_y": 50.374,
          "min_z": 1.6,
          "max_x": 20.318,
          "max_y": 53.254,
          "max_z": 3.237
        },
        "volume_mm3": 6.963,
        "solid_count": 7,
        "source": "step"
      },
      "Q1": {
        "bbox": {
          "min_x": 44.213,
          "min_y": 21.41,
          "min_z": 1.6,
          "max_x": 46.719,
          "max_y": 24.31,
          "max_z": 2.649
        },
        "volume_mm3": 3.601,
        "solid_count": 4,
        "source": "step"
      },
      "Q2": {
        "bbox": {
          "min_x": 35.326,
          "min_y": 21.413,
          "min_z": 1.6,
          "max_x": 37.826,
          "max_y": 24.307,
          "max_z": 2.647
        },
        "volume_mm3": 3.577,
        "solid_count": 4,
        "source": "step"
      },
      "SW5": {
        "bbox": {
          "min_x": 42.938,
          "min_y": 31.822,
          "min_z": 1.6,
          "max_x": 47.738,
          "max_y": 34.722,
          "max_z": 3.55
        },
        "volume_mm3": 16.227,
        "solid_count": 3,
        "source": "step"
      },
      "SW6": {
        "bbox": {
          "min_x": 42.938,
          "min_y": 26.742,
          "min_z": 1.6,
          "max_x": 47.738,
          "max_y": 29.642,
          "max_z": 3.55
        },
        "volume_mm3": 16.227,
        "solid_count": 3,
        "source": "step"
      },
      "U18": {
        "bbox": {
          "min_x": 19.2,
          "min_y": 25.856,
          "min_z": 1.62,
          "max_x": 22.2,
          "max_y": 28.356,
          "max_z": 2.5
        },
        "volume_mm3": 6.597,
        "solid_count": 14,
        "source": "step"
      },
      "U20": {
        "bbox": {
          "min_x": 29.672,
          "min_y": 34.636,
          "min_z": 1.649,
          "max_x": 39.668,
          "max_y": 44.632,
          "max_z": 3.05
        },
        "volume_mm3": 136.337,
        "solid_count": 1,
        "source": "step"
      },
      "C35": {
        "bbox": {
          "min_x": 18.82,
          "min_y": 47.211,
          "min_z": 1.6,
          "max_x": 22.58,
          "max_y": 49.559,
          "max_z": 2.8
        },
        "volume_mm3": 10.594,
        "solid_count": 1,
        "source": "conservative_override"
      },
      "C36": {
        "bbox": {
          "min_x": 12.145,
          "min_y": 42.947,
          "min_z": 1.6,
          "max_x": 17.317,
          "max_y": 47.474,
          "max_z": 2.8
        },
        "volume_mm3": 28.096,
        "solid_count": 1,
        "source": "conservative_override"
      },
      "U19": {
        "bbox": {
          "min_x": 6.748,
          "min_y": 23.416,
          "min_z": 1.6,
          "max_x": 12.555,
          "max_y": 37.541,
          "max_z": 19.6
        },
        "volume_mm3": 1476.43,
        "solid_count": 1,
        "source": "conservative_override"
      },
      "USBC3": {
        "bbox": {
          "min_x": 8.868,
          "min_y": 47.044,
          "min_z": 1.6,
          "max_x": 15.768,
          "max_y": 56.584,
          "max_z": 2.8
        },
        "volume_mm3": 78.991,
        "solid_count": 1,
        "source": "conservative_override"
      },
      "U22": {
        "bbox": {
          "min_x": 34.499,
          "min_y": 43.454,
          "min_z": 1.6,
          "max_x": 52.367,
          "max_y": 69.572,
          "max_z": 4.1
        },
        "volume_mm3": 1166.691,
        "solid_count": 1,
        "source": "conservative_override"
      }
    },
    "ok": true
  },
  "substrate_collisions": [],
  "shell_collisions": [
    {
      "type": "SHELL_COLLISION",
      "designator": "U19",
      "intersection_volume_mm3": 192.754,
      "z_intrusion_mm": 18.0,
      "comp_bbox_mm": {
        "min_x": 6.748,
        "min_y": 23.416,
        "min_z": 1.6,
        "max_x": 12.555,
        "max_y": 37.541,
        "max_z": 19.6
      }
    }
  ],
  "substrate_collision_count": 0,
  "shell_collision_count": 1,
  "total_collision_volume_mm3": 192.754,
  "components_3d": {
    "C43": {
      "bbox": {
        "min_x": 21.589,
        "min_y": 23.493,
        "min_z": 1.85,
        "max_x": 22.351,
        "max_y": 24.255,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C44": {
      "bbox": {
        "min_x": 26.161,
        "min_y": 35.431,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 36.51,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C45": {
      "bbox": {
        "min_x": 36.294,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 38.734,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.617,
      "solid_count": 6,
      "source": "step"
    },
    "C46": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 43.257,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 44.321,
        "max_z": 2.612
      },
      "volume_mm3": 0.477,
      "solid_count": 2,
      "source": "step"
    },
    "C47": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 31.547,
        "max_y": 48.131,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "C48": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 41.258,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 43.007,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C49": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 43.179,
        "max_y": 41.008,
        "max_z": 2.612
      },
      "volume_mm3": 0.757,
      "solid_count": 10,
      "source": "step"
    },
    "C51": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 41.019,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 41.781,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C52": {
      "bbox": {
        "min_x": 32.796,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 36.044,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.687,
      "solid_count": 8,
      "source": "step"
    },
    "C53": {
      "bbox": {
        "min_x": 30.479,
        "min_y": 30.859,
        "min_z": 1.6,
        "max_x": 32.546,
        "max_y": 34.636,
        "max_z": 2.612
      },
      "volume_mm3": 0.582,
      "solid_count": 5,
      "source": "step"
    },
    "C54": {
      "bbox": {
        "min_x": 45.719,
        "min_y": 38.479,
        "min_z": 1.85,
        "max_x": 46.481,
        "max_y": 39.241,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C55": {
      "bbox": {
        "min_x": 34.795,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 38.543,
        "max_y": 47.625,
        "max_z": 2.612
      },
      "volume_mm3": 0.722,
      "solid_count": 9,
      "source": "step"
    },
    "C57": {
      "bbox": {
        "min_x": 32.893,
        "min_y": 59.817,
        "min_z": 1.85,
        "max_x": 33.655,
        "max_y": 60.579,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C58": {
      "bbox": {
        "min_x": 39.668,
        "min_y": 35.761,
        "min_z": 1.6,
        "max_x": 44.577,
        "max_y": 36.703,
        "max_z": 2.612
      },
      "volume_mm3": 0.512,
      "solid_count": 3,
      "source": "step"
    },
    "L2": {
      "bbox": {
        "min_x": 20.319,
        "min_y": 30.986,
        "min_z": 1.6,
        "max_x": 21.081,
        "max_y": 31.748,
        "max_z": 2.362
      },
      "volume_mm3": 0.442,
      "solid_count": 1,
      "source": "step"
    },
    "C37": {
      "bbox": {
        "min_x": 24.018,
        "min_y": 47.354,
        "min_z": 1.6,
        "max_x": 26.018,
        "max_y": 48.654,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C38": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 26.938,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 28.938,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C39": {
      "bbox": {
        "min_x": 16.57,
        "min_y": 31.51,
        "min_z": 1.6,
        "max_x": 17.87,
        "max_y": 33.51,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C40": {
      "bbox": {
        "min_x": 24.749,
        "min_y": 28.081,
        "min_z": 1.6,
        "max_x": 26.049,
        "max_y": 30.081,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C41": {
      "bbox": {
        "min_x": 24.78,
        "min_y": 31.86,
        "min_z": 1.6,
        "max_x": 26.78,
        "max_y": 33.16,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C42": {
      "bbox": {
        "min_x": 30.368,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 32.368,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C50": {
      "bbox": {
        "min_x": 37.988,
        "min_y": 28.05,
        "min_z": 1.6,
        "max_x": 39.988,
        "max_y": 29.35,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "C56": {
      "bbox": {
        "min_x": 28.083,
        "min_y": 50.658,
        "min_z": 1.6,
        "max_x": 30.083,
        "max_y": 51.958,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1,
      "source": "step"
    },
    "R37": {
      "bbox": {
        "min_x": 17.914,
        "min_y": 47.957,
        "min_z": 1.6,
        "max_x": 18.914,
        "max_y": 48.458,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R38": {
      "bbox": {
        "min_x": 23.497,
        "min_y": 43.948,
        "min_z": 1.6,
        "max_x": 23.998,
        "max_y": 44.948,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R39": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 44.96,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 45.461,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R40": {
      "bbox": {
        "min_x": 23.502,
        "min_y": 42.166,
        "min_z": 1.6,
        "max_x": 24.502,
        "max_y": 42.667,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R41": {
      "bbox": {
        "min_x": 19.438,
        "min_y": 41.404,
        "min_z": 1.6,
        "max_x": 20.438,
        "max_y": 41.905,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R42": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 39.88,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 40.381,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R43": {
      "bbox": {
        "min_x": 23.243,
        "min_y": 25.66,
        "min_z": 1.6,
        "max_x": 23.744,
        "max_y": 26.66,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R44": {
      "bbox": {
        "min_x": 25.28,
        "min_y": 25.91,
        "min_z": 1.6,
        "max_x": 26.28,
        "max_y": 26.411,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R45": {
      "bbox": {
        "min_x": 23.248,
        "min_y": 20.068,
        "min_z": 1.6,
        "max_x": 24.248,
        "max_y": 20.569,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R47": {
      "bbox": {
        "min_x": 34.932,
        "min_y": 28.958,
        "min_z": 1.6,
        "max_x": 35.932,
        "max_y": 29.459,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R48": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 36.76,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 38.01,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R49": {
      "bbox": {
        "min_x": 32.647,
        "min_y": 56.9,
        "min_z": 1.6,
        "max_x": 33.647,
        "max_y": 57.401,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R50": {
      "bbox": {
        "min_x": 44.33,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 45.33,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R51": {
      "bbox": {
        "min_x": 48.14,
        "min_y": 45.214,
        "min_z": 1.6,
        "max_x": 49.14,
        "max_y": 45.715,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R54": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 40.259,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 43.507,
        "max_z": 2.399
      },
      "volume_mm3": 0.532,
      "solid_count": 10,
      "source": "step"
    },
    "R55": {
      "bbox": {
        "min_x": 26.042,
        "min_y": 38.26,
        "min_z": 1.6,
        "max_x": 29.672,
        "max_y": 40.009,
        "max_z": 2.399
      },
      "volume_mm3": 0.428,
      "solid_count": 7,
      "source": "step"
    },
    "R56": {
      "bbox": {
        "min_x": 16.644,
        "min_y": 54.612,
        "min_z": 1.6,
        "max_x": 17.644,
        "max_y": 55.113,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R57": {
      "bbox": {
        "min_x": 22.74,
        "min_y": 49.786,
        "min_z": 1.6,
        "max_x": 23.74,
        "max_y": 50.287,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R60": {
      "bbox": {
        "min_x": 49.792,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 50.792,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R61": {
      "bbox": {
        "min_x": 46.998,
        "min_y": 36.072,
        "min_z": 1.6,
        "max_x": 47.998,
        "max_y": 36.573,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R62": {
      "bbox": {
        "min_x": 40.902,
        "min_y": 22.61,
        "min_z": 1.6,
        "max_x": 41.902,
        "max_y": 23.111,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R52": {
      "bbox": {
        "min_x": 27.694,
        "min_y": 59.948,
        "min_z": 1.6,
        "max_x": 28.694,
        "max_y": 60.449,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R53": {
      "bbox": {
        "min_x": 28.964,
        "min_y": 58.17,
        "min_z": 1.6,
        "max_x": 29.964,
        "max_y": 58.671,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R46": {
      "bbox": {
        "min_x": 22.232,
        "min_y": 37.975,
        "min_z": 1.6,
        "max_x": 23.232,
        "max_y": 38.476,
        "max_z": 1.96
      },
      "volume_mm3": 0.288,
      "solid_count": 3,
      "source": "step"
    },
    "R58": {
      "bbox": {
        "min_x": 33.296,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 34.545,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "R59": {
      "bbox": {
        "min_x": 31.796,
        "min_y": 44.632,
        "min_z": 1.6,
        "max_x": 33.046,
        "max_y": 48.25,
        "max_z": 2.399
      },
      "volume_mm3": 0.393,
      "solid_count": 6,
      "source": "step"
    },
    "CN3": {
      "bbox": {
        "min_x": 10.35,
        "min_y": 18.542,
        "min_z": 0.4,
        "max_x": 18.35,
        "max_y": 24.942,
        "max_z": 6.41
      },
      "volume_mm3": 110.519,
      "solid_count": 1,
      "source": "step"
    },
    "U17": {
      "bbox": {
        "min_x": 18.428,
        "min_y": 43.7,
        "min_z": 1.6,
        "max_x": 21.448,
        "max_y": 46.72,
        "max_z": 2.36
      },
      "volume_mm3": 6.8,
      "solid_count": 1,
      "source": "step"
    },
    "D2": {
      "bbox": {
        "min_x": 17.526,
        "min_y": 50.374,
        "min_z": 1.6,
        "max_x": 20.318,
        "max_y": 53.254,
        "max_z": 3.237
      },
      "volume_mm3": 6.963,
      "solid_count": 7,
      "source": "step"
    },
    "Q1": {
      "bbox": {
        "min_x": 44.213,
        "min_y": 21.41,
        "min_z": 1.6,
        "max_x": 46.719,
        "max_y": 24.31,
        "max_z": 2.649
      },
      "volume_mm3": 3.601,
      "solid_count": 4,
      "source": "step"
    },
    "Q2": {
      "bbox": {
        "min_x": 35.326,
        "min_y": 21.413,
        "min_z": 1.6,
        "max_x": 37.826,
        "max_y": 24.307,
        "max_z": 2.647
      },
      "volume_mm3": 3.577,
      "solid_count": 4,
      "source": "step"
    },
    "SW5": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 31.822,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 34.722,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "SW6": {
      "bbox": {
        "min_x": 42.938,
        "min_y": 26.742,
        "min_z": 1.6,
        "max_x": 47.738,
        "max_y": 29.642,
        "max_z": 3.55
      },
      "volume_mm3": 16.227,
      "solid_count": 3,
      "source": "step"
    },
    "U18": {
      "bbox": {
        "min_x": 19.2,
        "min_y": 25.856,
        "min_z": 1.62,
        "max_x": 22.2,
        "max_y": 28.356,
        "max_z": 2.5
      },
      "volume_mm3": 6.597,
      "solid_count": 14,
      "source": "step"
    },
    "U20": {
      "bbox": {
        "min_x": 29.672,
        "min_y": 34.636,
        "min_z": 1.649,
        "max_x": 39.668,
        "max_y": 44.632,
        "max_z": 3.05
      },
      "volume_mm3": 136.337,
      "solid_count": 1,
      "source": "step"
    },
    "C35": {
      "bbox": {
        "min_x": 18.82,
        "min_y": 47.211,
        "min_z": 1.6,
        "max_x": 22.58,
        "max_y": 49.559,
        "max_z": 2.8
      },
      "volume_mm3": 10.594,
      "solid_count": 1,
      "source": "conservative_override"
    },
    "C36": {
      "bbox": {
        "min_x": 12.145,
        "min_y": 42.947,
        "min_z": 1.6,
        "max_x": 17.317,
        "max_y": 47.474,
        "max_z": 2.8
      },
      "volume_mm3": 28.096,
      "solid_count": 1,
      "source": "conservative_override"
    },
    "U19": {
      "bbox": {
        "min_x": 6.748,
        "min_y": 23.416,
        "min_z": 1.6,
        "max_x": 12.555,
        "max_y": 37.541,
        "max_z": 19.6
      },
      "volume_mm3": 1476.43,
      "solid_count": 1,
      "source": "conservative_override"
    },
    "USBC3": {
      "bbox": {
        "min_x": 8.868,
        "min_y": 47.044,
        "min_z": 1.6,
        "max_x": 15.768,
        "max_y": 56.584,
        "max_z": 2.8
      },
      "volume_mm3": 78.991,
      "solid_count": 1,
      "source": "conservative_override"
    },
    "U22": {
      "bbox": {
        "min_x": 34.499,
        "min_y": 43.454,
        "min_z": 1.6,
        "max_x": 52.367,
        "max_y": 69.572,
        "max_z": 4.1
      },
      "volume_mm3": 1166.691,
      "solid_count": 1,
      "source": "conservative_override"
    }
  },
  "audit_status": "COLLISION_DETECTED",
  "ok_zero_collision": false,
  "coverage_incomplete": false,
  "coverage": {
    "total_components": 63,
    "mapped_count": 58,
    "no_model_count": 3,
    "mesh_dropped_count": 2,
    "no_height_count": 0,
    "counts": {
      "mapped": 58,
      "no_model": 3,
      "mesh_dropped": 2,
      "no_height": 0
    },
    "overridden_count": 5,
    "effective_covered_count": 63,
    "coverage_ratio": 1.0,
    "uncovered_count": 0,
    "uncovered_designators": [],
    "raw_uncovered_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "overridden_designators": [
      "C35",
      "C36",
      "U19",
      "USBC3",
      "U22"
    ],
    "incomplete": false,
    "verdict": "已完成（含 5 颗保守碰撞盒补充）",
    "coverage_report_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_after_override\\coverage_report.json",
    "override_template_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\audit_after_override\\height_override.template.json",
    "components": [
      {
        "designator": "C35",
        "status": "no_model",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 48.385,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": true,
        "override_height_mm": 1.2,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C36",
        "status": "no_model",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 14.731,
        "y_mm": 45.21,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": true,
        "override_height_mm": 1.2,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C37",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.018,
        "y_mm": 48.004,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C38",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 27.938,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C39",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 17.22,
        "y_mm": 32.51,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C40",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.399,
        "y_mm": 29.081,
        "footprint_width_mm": 3.927,
        "footprint_length_mm": 4.572,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C41",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 32.51,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C42",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 31.368,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C43",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 21.97,
        "y_mm": 23.874,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C44",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 35.812,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C45",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 38.353,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C46",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 43.94,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C47",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 47.75,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C48",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 41.908,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C49",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 42.798,
        "y_mm": 39.876,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C50",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 38.988,
        "y_mm": 28.7,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C51",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 41.4,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C52",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 34.416,
        "y_mm": 31.367,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C53",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 30.86,
        "y_mm": 31.24,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C54",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 46.1,
        "y_mm": 38.86,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C55",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 36.957,
        "y_mm": 47.244,
        "footprint_width_mm": 3.16,
        "footprint_length_mm": 1.748,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C56",
        "status": "mapped",
        "footprint": "C0805",
        "layer_id": 1,
        "x_mm": 29.083,
        "y_mm": 51.308,
        "footprint_width_mm": 4.572,
        "footprint_length_mm": 3.927,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "C57",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 33.274,
        "y_mm": 60.198,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "CN3",
        "status": "mapped",
        "footprint": "CONN-TH_3P-P2.00_DEALON_PH-3AW_C2904959",
        "layer_id": 1,
        "x_mm": 14.35,
        "y_mm": 24.636,
        "footprint_width_mm": 8.015,
        "footprint_length_mm": 6.154,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "D2",
        "status": "mapped",
        "footprint": "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
        "layer_id": 1,
        "x_mm": 18.922,
        "y_mm": 51.814,
        "footprint_width_mm": 2.569,
        "footprint_length_mm": 3.207,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "L2",
        "status": "mapped",
        "footprint": "IND-SMD_L4.0-W4.0-A",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 31.367,
        "footprint_width_mm": 4.165,
        "footprint_length_mm": 4.192,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R37",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 18.414,
        "y_mm": 48.207,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R38",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 44.448,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R39",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 45.21,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R40",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 24.002,
        "y_mm": 42.416,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R41",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 41.654,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R42",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 40.13,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R43",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.494,
        "y_mm": 26.16,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R44",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 25.78,
        "y_mm": 26.16,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R45",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.748,
        "y_mm": 20.318,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R47",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 35.432,
        "y_mm": 29.208,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R48",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 37.336,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R49",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.147,
        "y_mm": 57.15,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R50",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 44.83,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R51",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 48.64,
        "y_mm": 45.464,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R54",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 40.892,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R55",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 26.542,
        "y_mm": 39.114,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R56",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 17.144,
        "y_mm": 54.862,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R57",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 23.24,
        "y_mm": 50.036,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW5",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 33.272,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "SW6",
        "status": "mapped",
        "footprint": "SW-SMD_L3.9-W3.0-P4.45",
        "layer_id": 1,
        "x_mm": 45.338,
        "y_mm": 28.192,
        "footprint_width_mm": 4.052,
        "footprint_length_mm": 3.082,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U18",
        "status": "mapped",
        "footprint": "VQFN-HR-15_L3.0-W2.5-P0.50-BL_TPS63070RNMR",
        "layer_id": 1,
        "x_mm": 20.7,
        "y_mm": 26.922,
        "footprint_width_mm": 3.0,
        "footprint_length_mm": 3.077,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U19",
        "status": "mesh_dropped",
        "footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
        "layer_id": 1,
        "x_mm": 9.651,
        "y_mm": 30.478,
        "footprint_width_mm": 5.207,
        "footprint_length_mm": 13.525,
        "override_applied": true,
        "override_height_mm": 18.0,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U20",
        "status": "mapped",
        "footprint": "LQFP-64_L10.0-W10.0-P0.50-LS12.0-BL",
        "layer_id": 1,
        "x_mm": 34.67,
        "y_mm": 39.622,
        "footprint_width_mm": 14.119,
        "footprint_length_mm": 11.32,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "USBC3",
        "status": "mesh_dropped",
        "footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
        "layer_id": 1,
        "x_mm": 12.318,
        "y_mm": 51.814,
        "footprint_width_mm": 6.3,
        "footprint_length_mm": 8.94,
        "override_applied": true,
        "override_height_mm": 1.2,
        "reason": "工程或封装声明了 3D/网格模型，但 STEP 导出未包含对应实体（疑似纯网格漏导）"
      },
      {
        "designator": "U17",
        "status": "mapped",
        "footprint": "QFN-16_L3.0-W3.0-P0.50-TL-EP1.7",
        "layer_id": 1,
        "x_mm": 19.938,
        "y_mm": 45.21,
        "footprint_width_mm": 11.195,
        "footprint_length_mm": 3.8,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "U22",
        "status": "no_model",
        "footprint": "WIFIM-SMD_ESPC3-12",
        "layer_id": 1,
        "x_mm": 43.433,
        "y_mm": 56.513,
        "footprint_width_mm": 17.268,
        "footprint_length_mm": 25.518,
        "override_applied": true,
        "override_height_mm": 2.5,
        "reason": "器件未绑定 3D 模型且 STEP 中无对应实体"
      },
      {
        "designator": "C58",
        "status": "mapped",
        "footprint": "C0402",
        "layer_id": 1,
        "x_mm": 44.196,
        "y_mm": 36.322,
        "footprint_width_mm": 1.748,
        "footprint_length_mm": 3.16,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q1",
        "status": "mapped",
        "footprint": "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 45.466,
        "y_mm": 22.86,
        "footprint_width_mm": 2.453,
        "footprint_length_mm": 3.0,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "Q2",
        "status": "mapped",
        "footprint": "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR",
        "layer_id": 1,
        "x_mm": 36.576,
        "y_mm": 22.86,
        "footprint_width_mm": 2.186,
        "footprint_length_mm": 3.052,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R60",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 50.292,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R61",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 47.498,
        "y_mm": 36.322,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R62",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 41.402,
        "y_mm": 22.86,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R52",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 28.194,
        "y_mm": 60.198,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R53",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 29.464,
        "y_mm": 58.42,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R46",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 22.732,
        "y_mm": 38.225,
        "footprint_width_mm": 1.888,
        "footprint_length_mm": 0.997,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R58",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 33.908,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      },
      {
        "designator": "R59",
        "status": "mapped",
        "footprint": "R0402",
        "layer_id": 1,
        "x_mm": 32.384,
        "y_mm": 47.75,
        "footprint_width_mm": 0.997,
        "footprint_length_mm": 1.888,
        "override_applied": false,
        "override_height_mm": null,
        "reason": "STEP 实体映射正常"
      }
    ]
  },
  "evidence_grade": {
    "local_static": [
      "epcb2 器件坐标清单（本地解析，可复现）",
      "板框轮廓与元件层 id 读取",
      "导出的整板 STEP 与外壳 STEP 的实体干涉体积计算",
      "substrate_collisions / shell_collisions 明细与推荐挖槽"
    ],
    "client_required": [
      "嘉立创原生 DRC（含 Maximum Height 规则）",
      "epcb2 格式合规性校验",
      "本次 run_client_drc=False，DRC 未执行（结论不完整）"
    ]
  },
  "summary": "器件 63 个；基板干涉 0 处；外壳干涉 1 处；干涉体积 192.754 mm³"
}
```

## coverage_injection

```json
{
  "flags": [
    {
      "designator": "C35",
      "marker": "none",
      "component_id": "40aab81b44ab4359"
    },
    {
      "designator": "C36",
      "marker": "none",
      "component_id": "dbc844aef7f262d8"
    },
    {
      "designator": "U19",
      "marker": "mesh",
      "component_id": "ada14ae40e1dd312"
    },
    {
      "designator": "USBC3",
      "marker": "mesh",
      "component_id": "0cfd71095e714a07"
    },
    {
      "designator": "U22",
      "marker": "none",
      "component_id": "5d158b8e58b8a098"
    }
  ],
  "marker_readback": {
    "C35": {
      "model3d_present": false,
      "model3d_format": "none"
    },
    "C36": {
      "model3d_present": false,
      "model3d_format": "none"
    },
    "U22": {
      "model3d_present": false,
      "model3d_format": "none"
    },
    "U19": {
      "model3d_present": true,
      "model3d_format": "mesh"
    },
    "USBC3": {
      "model3d_present": true,
      "model3d_format": "mesh"
    }
  },
  "dropped_step": {
    "out_step": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\v11_board_dropped5.step",
    "out_bytes": 29767361,
    "kept_solid_count": 204,
    "dropped_solid_counts": {
      "C35": 1,
      "C36": 1,
      "U22": 1,
      "U19": 3,
      "USBC3": 1
    },
    "substrate_kept": true,
    "groups_before_drop": 63
  },
  "template_filled_heights_mm": {
    "C35": 1.2,
    "C36": 1.2,
    "U22": 2.5,
    "U19": 18.0,
    "USBC3": 1.2
  }
}
```

## openings_case01

```json
{
  "shell_step_path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_assembly.step",
  "shell_bbox_mm": {
    "min_x": -2.4,
    "min_y": -2.4,
    "min_z": -5.0,
    "max_x": 53.2,
    "max_y": 40.5,
    "max_z": 20.5
  },
  "opening_count": 1,
  "openings": [
    {
      "id": "OPEN_L1",
      "edge": "left",
      "normal": [
        -1.0,
        0.0,
        0.0
      ],
      "wall_coord_mm": -2.4,
      "center_mm": [
        -2.4,
        23.918,
        3.23
      ],
      "width_mm": 21.715,
      "height_mm": 5.26,
      "span_range_mm": [
        13.06,
        34.775
      ],
      "z_range_mm": [
        0.6,
        5.86
      ]
    }
  ],
  "openings_json_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\case01_openings.json"
}
```

## openings_case05

```json
{
  "shell_step_path": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_assembly.step",
  "shell_bbox_mm": {
    "min_x": 5.4,
    "min_y": 13.4,
    "min_z": -5.0,
    "max_x": 55.05,
    "max_y": 77.18,
    "max_z": 13.0
  },
  "opening_count": 2,
  "openings": [
    {
      "id": "OPEN_L2",
      "edge": "left",
      "normal": [
        -1.0,
        0.0,
        0.0
      ],
      "wall_coord_mm": 5.4,
      "center_mm": [
        5.4,
        30.478,
        4.75
      ],
      "width_mm": 11.201,
      "height_mm": 9.5,
      "span_range_mm": [
        24.878,
        36.078
      ],
      "z_range_mm": [
        0.0,
        9.5
      ]
    },
    {
      "id": "OPEN_L1",
      "edge": "left",
      "normal": [
        -1.0,
        0.0,
        0.0
      ],
      "wall_coord_mm": 5.4,
      "center_mm": [
        5.4,
        51.814,
        2.925
      ],
      "width_mm": 11.34,
      "height_mm": 5.85,
      "span_range_mm": [
        46.144,
        57.484
      ],
      "z_range_mm": [
        0.0,
        5.85
      ]
    }
  ],
  "openings_json_path": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\openings.json"
}
```

## opening_alignment_case05

```json
{
  "tolerance_mm": 0.2,
  "opening_count": 2,
  "paired_count": 2,
  "misaligned_count": 0,
  "all_aligned": true,
  "alignments": [
    {
      "opening_id": "OPEN_L2",
      "edge": "left",
      "opening_center_along_wall_mm": 30.478,
      "opening_width_mm": 11.201,
      "opening_height_mm": 9.5,
      "paired_designator": "U19",
      "component_footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
      "component_center_along_wall_mm": 30.478,
      "reference_source": "epcb2_coord",
      "signed_offset_mm": 0.0,
      "abs_error_mm": 0.0,
      "tolerance_mm": 0.2,
      "aligned": true,
      "annotation_text": "侧壁窗(U19)中心 Y=30.48mm ±0.2mm"
    },
    {
      "opening_id": "OPEN_L1",
      "edge": "left",
      "opening_center_along_wall_mm": 51.814,
      "opening_width_mm": 11.34,
      "opening_height_mm": 5.85,
      "paired_designator": "USBC3",
      "component_footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
      "component_center_along_wall_mm": 51.814,
      "reference_source": "epcb2_coord",
      "signed_offset_mm": 0.0,
      "abs_error_mm": 0.0,
      "tolerance_mm": 0.2,
      "aligned": true,
      "annotation_text": "USB窗(USBC3)中心 Y=51.81mm ±0.2mm"
    }
  ]
}
```

## shift_check

```json
{
  "shift_designator": "USBC3",
  "shift_mm": 1.0,
  "before_abs_offset_mm": 0.0,
  "after_abs_offset_mm": 1.0,
  "delta_mm": 1.0,
  "after": {
    "opening_id": "OPEN_L1",
    "edge": "left",
    "opening_center_along_wall_mm": 51.814,
    "opening_width_mm": 11.34,
    "opening_height_mm": 5.85,
    "paired_designator": "USBC3",
    "component_footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
    "component_center_along_wall_mm": 52.814,
    "reference_source": "epcb2_coord",
    "signed_offset_mm": 1.0,
    "abs_error_mm": 1.0,
    "tolerance_mm": 0.2,
    "aligned": false,
    "annotation_text": "USB窗(USBC3)中心 Y=51.81mm ±0.2mm"
  },
  "alignment_after_shift": {
    "tolerance_mm": 0.2,
    "opening_count": 2,
    "paired_count": 2,
    "misaligned_count": 1,
    "all_aligned": false,
    "alignments": [
      {
        "opening_id": "OPEN_L2",
        "edge": "left",
        "opening_center_along_wall_mm": 30.478,
        "opening_width_mm": 11.201,
        "opening_height_mm": 9.5,
        "paired_designator": "U19",
        "component_footprint": "SW-TH_3P-L8.8-W3.9-P2.50_SS12D00G3",
        "component_center_along_wall_mm": 30.478,
        "reference_source": "epcb2_coord",
        "signed_offset_mm": 0.0,
        "abs_error_mm": 0.0,
        "tolerance_mm": 0.2,
        "aligned": true,
        "annotation_text": "侧壁窗(U19)中心 Y=30.48mm ±0.2mm"
      },
      {
        "opening_id": "OPEN_L1",
        "edge": "left",
        "opening_center_along_wall_mm": 51.814,
        "opening_width_mm": 11.34,
        "opening_height_mm": 5.85,
        "paired_designator": "USBC3",
        "component_footprint": "USB-C_SMD-TYPE-C-31-M-12_1",
        "component_center_along_wall_mm": 52.814,
        "reference_source": "epcb2_coord",
        "signed_offset_mm": 1.0,
        "abs_error_mm": 1.0,
        "tolerance_mm": 0.2,
        "aligned": false,
        "annotation_text": "USB窗(USBC3)中心 Y=51.81mm ±0.2mm"
      }
    ]
  }
}
```

## format_validation

```json
{
  "ok_authored": true,
  "summary": {
    "error": 9,
    "warning": 6,
    "info": 1,
    "byCode": {
      "SCHEMA_REQUIRED": 9,
      "REF_DANGLING": 6,
      "REF_UNVERIFIABLE": 1
    }
  },
  "authored_errors": [],
  "builtin_baseline_count": 9,
  "legacy_warning_count": 6,
  "annotations_written": 2,
  "layer12_record_count": 6
}
```

## write_targets

```json
{
  "audit_eprj3": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\knee_v11_p01_test.eprj3",
  "audit_epcb2": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p01_test\\pcb\\PCB1_11.epcb2",
  "openings_eprj3": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p02_openings\\knee_v11_p02_openings.eprj3",
  "openings_epcb2": "<REPO_ROOT>\\tests\\cases\\case06_coverage_openings\\knee_v11_p02_openings\\pcb\\PCB1_11.epcb2"
}
```
