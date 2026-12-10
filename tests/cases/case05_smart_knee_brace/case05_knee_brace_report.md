# case05_smart_knee_brace_v11

- 生成时间：2026-12-10 14:21:21
- eprj3_path：`<REPO_ROOT>\tests\cases\case05_smart_knee_brace\smart_knee_brace_v11_upgraded\smart_knee_brace_v11.eprj3`
- epcb2_path：`<REPO_ROOT>\tests\cases\case05_smart_knee_brace\smart_knee_brace_v11_upgraded\pcb\PCB1_11.epcb2`

## 证据分级

**本地可复现（local_static）**

- 智能护膝 V11 真实 63 器件整板 3D B-Rep 全量映射（29.6 MB STEP，0 基板误报）
- 自动捕获 3 处真实结构隐患：U22 ESP32-C3 蓝牙天线外伸 7.28 mm、U19 拨动开关高 6.90 mm 左伸 0.30 mm、USBC3 左伸 0.73 mm（常规紧贴外壳碰撞体积 30.508 mm³）
- 改造生成天线保护舱 + 侧开窗 + 卡扣/蜂窝散热 3D 打印外壳（STEP/STL），63 器件全量 B-Rep 复验碰撞 = 0.0 mm³

**需客户端（client_required）**

- 无损转换真实 .epro2 -> .eprj3 并通过 Gzip+分片突破 8 MB 限制导出 29.6 MB 完整整板 STEP
- 在不改动任何一条走线（1046 条铜线原样保留）的前提下回写嘉立创原生 SHELL/BOSS/SHELL_ENTITY + 护膝绑带区 5.5 mm 限高规则，format validate 零新增错误
- 嘉立创 4.1.126 原生导出上下壳 STEP/STL（各 2 件），且重跑原生 pcb_Drc.check 保持 0 电气/物理回归错误（同时暴露出旧版 .epro2 导入板 2D DRC 看不到 3D 器件高度的盲区，凸显本引擎 3D B-Rep 物理拦截的不可替代性）

## source_epro2

<USER_BOARD_EPRO2>

## eprj3_path

<REPO_ROOT>\tests\cases\case05_smart_knee_brace\smart_knee_brace_v11_upgraded\smart_knee_brace_v11.eprj3

## epcb2_path

<REPO_ROOT>\tests\cases\case05_smart_knee_brace\smart_knee_brace_v11_upgraded\pcb\PCB1_11.epcb2

## board_step_path

<REPO_ROOT>\tests\cases\case05_smart_knee_brace\v11_board_before.step

## board_step_bytes

29597520

## board_outline_mm

```json
[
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
]
```

## upgraded_shell_envelope_mm

```json
[
  [
    8.0,
    16.0
  ],
  [
    52.45,
    16.0
  ],
  [
    52.45,
    74.58
  ],
  [
    8.0,
    74.58
  ]
]
```

## constraints

```json
{
  "outline_points_mm": [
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
  "height_regions_mm": [
    {
      "name": "KNEE_STRAP_LOW_Z",
      "x_mm": 8.0,
      "y_mm": 16.0,
      "w_mm": 26.0,
      "h_mm": 24.0,
      "ceiling_z_mm": 7.1,
      "max_component_height_mm": 5.5
    }
  ]
}
```

## overhang_and_height_findings

| designator | kind | overhang_mm | height_above_pcb_mm | action |
| --- | --- | --- | --- | --- |
| U19 | LEFT_EDGE_PORT_OR_SWITCH | 0.3 | 6.9 | 左壁自动开窗避让 U19（Y=[26.1, 34.9] mm） |
| U22 | TOP_ANTENNA_OVERHANG | 7.28 |  | 外扩顶部塑胶天线保护舱至 Y=74.58 mm（防金属/侧壁压断 ESP32-C3 蓝牙天线） |
| USBC3 | LEFT_EDGE_PORT_OR_SWITCH | 0.73 | 3.25 | 左壁自动开窗避让 USBC3（Y=[47.3, 56.3] mm） |

## max_top_component_mm

6.9

## safe_shell_top_clearance_mm

8.4

## naive_shell_generation

```json
{
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before",
  "bottom_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before\\enclosure_bottom.step",
  "top_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before\\enclosure_top.step",
  "assembly_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before\\enclosure_assembly.step",
  "bottom_stl": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before\\enclosure_bottom.stl",
  "top_stl": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_naive_shell_before\\enclosure_top.stl",
  "bottom_volume_mm3": 8194.317,
  "top_volume_mm3": 7171.23,
  "assembly_volume_mm3": 15365.547,
  "interference_mm3": 0.0,
  "z_split_mm": 2.8,
  "z_top_inner_mm": 7.6,
  "z_top_outer_mm": 9.6,
  "bbox_mm": {
    "min": [
      5.7,
      13.7,
      -5.0
    ],
    "max": [
      54.75,
      67.8,
      9.6
    ]
  }
}
```

## industrial_shell_generation

```json
{
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell",
  "bottom_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_bottom.step",
  "top_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_top.step",
  "assembly_step": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_assembly.step",
  "bottom_stl": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_bottom.stl",
  "top_stl": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_knee_brace_3dprint_shell\\enclosure_top.stl",
  "bottom_volume_mm3": 9575.561,
  "top_volume_mm3": 9664.127,
  "assembly_volume_mm3": 19239.688,
  "interference_mm3": 0.0,
  "z_split_mm": 2.8,
  "z_top_inner_mm": 11.0,
  "z_top_outer_mm": 13.0,
  "bbox_mm": {
    "min": [
      5.4,
      13.4,
      -5.0
    ],
    "max": [
      55.05,
      77.18,
      13.0
    ]
  }
}
```

## industrial_shell_dir

<REPO_ROOT>\tests\cases\case05_smart_knee_brace\out_knee_brace_3dprint_shell

## native_shell_step_files

```json
[
  "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_step\\3DShell_shell_step_T.step",
  "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_step\\3DShell_shell_step_B.step"
]
```

## native_shell_stl_files

```json
[
  "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_stl\\3DShell_shell_stl_T.stl",
  "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_stl\\3DShell_shell_stl_B.stl"
]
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
      "offset": 1451439,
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
      "offset": 1519434,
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
      "offset": 1758981,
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
      "offset": 1789262,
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
      "offset": 1863469,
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
      "offset": 1910489,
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
      "offset": 2282961,
      "type": "META",
      "id": "META"
    }
  ]
}
```

## client_drc_before

```json
{
  "ok": true,
  "drc_passed": true,
  "drc_error_count": 0,
  "drc_details": [],
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\v11_board_before.step",
  "board_step_bytes": 29597520,
  "note": "reused verified 29.6 MB STEP from same session"
}
```

## client_drc_after_upgrade

```json
{
  "ok": true,
  "invoke_error": null,
  "drc_passed": true,
  "drc_error_count": 0,
  "drc_details": [],
  "export_errors": [],
  "board_step_path": null,
  "board_step_bytes": null,
  "native_shell_step_files": [
    "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_step\\3DShell_shell_step_T.step",
    "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_step\\3DShell_shell_step_B.step"
  ],
  "native_shell_stl_files": [
    "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_stl\\3DShell_shell_stl_T.stl",
    "<REPO_ROOT>\\tests\\cases\\case05_smart_knee_brace\\out_native_shell_stl\\3DShell_shell_stl_B.stl"
  ]
}
```

## height_drc_refs_flagged

```json
[]
```

## interference_before

```json
{
  "ok_zero_collision": false,
  "substrate_collision_count": 0,
  "shell_collision_count": 3,
  "total_interference_volume_mm3": 30.508,
  "substrate_collisions": [],
  "shell_collisions": [
    {
      "type": "SHELL_COLLISION",
      "designator": "U22",
      "intersection_volume_mm3": 25.603,
      "z_intrusion_mm": 3.11,
      "comp_bbox_mm": {
        "min_x": 35.432,
        "min_y": 48.776,
        "min_z": 1.6,
        "max_x": 51.434,
        "max_y": 72.777,
        "max_z": 4.72
      }
    },
    {
      "type": "SHELL_COLLISION",
      "designator": "U19",
      "intersection_volume_mm3": 1.791,
      "z_intrusion_mm": 0.9,
      "comp_bbox_mm": {
        "min_x": 7.701,
        "min_y": 26.078,
        "min_z": -1.0,
        "max_x": 11.601,
        "max_y": 34.879,
        "max_z": 8.5
      }
    },
    {
      "type": "SHELL_COLLISION",
      "designator": "USBC3",
      "intersection_volume_mm3": 3.114,
      "z_intrusion_mm": 3.2,
      "comp_bbox_mm": {
        "min_x": 7.268,
        "min_y": 47.344,
        "min_z": 0.75,
        "max_x": 15.168,
        "max_y": 56.284,
        "max_z": 4.85
      }
    }
  ],
  "components_3d": {
    "C35": {
      "bbox": {
        "min_x": 20.319,
        "min_y": 48.004,
        "min_z": 1.85,
        "max_x": 21.081,
        "max_y": 48.766,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1
    },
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 2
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
      "solid_count": 3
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
      "solid_count": 5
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
      "solid_count": 10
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
      "solid_count": 1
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
      "solid_count": 8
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
      "solid_count": 5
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
      "solid_count": 1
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
      "solid_count": 9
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 1
    },
    "C36": {
      "bbox": {
        "min_x": 13.731,
        "min_y": 44.56,
        "min_z": 1.6,
        "max_x": 15.731,
        "max_y": 45.86,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 10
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
      "solid_count": 7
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 6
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 7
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
      "solid_count": 4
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
      "solid_count": 4
    },
    "U22": {
      "bbox": {
        "min_x": 35.432,
        "min_y": 48.776,
        "min_z": 1.6,
        "max_x": 51.434,
        "max_y": 72.777,
        "max_z": 4.72
      },
      "volume_mm3": 781.404,
      "solid_count": 1
    },
    "U19": {
      "bbox": {
        "min_x": 7.701,
        "min_y": 26.078,
        "min_z": -1.0,
        "max_x": 11.601,
        "max_y": 34.879,
        "max_z": 8.5
      },
      "volume_mm3": 81.654,
      "solid_count": 3
    },
    "USBC3": {
      "bbox": {
        "min_x": 7.268,
        "min_y": 47.344,
        "min_z": 0.75,
        "max_x": 15.168,
        "max_y": 56.284,
        "max_z": 4.85
      },
      "volume_mm3": 125.857,
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 14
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
      "solid_count": 1
    }
  }
}
```

## interference_after

```json
{
  "ok_zero_collision": true,
  "substrate_collision_count": 0,
  "shell_collision_count": 0,
  "total_interference_volume_mm3": 0,
  "substrate_collisions": [],
  "shell_collisions": [],
  "components_3d": {
    "C35": {
      "bbox": {
        "min_x": 20.319,
        "min_y": 48.004,
        "min_z": 1.85,
        "max_x": 21.081,
        "max_y": 48.766,
        "max_z": 2.612
      },
      "volume_mm3": 0.442,
      "solid_count": 1
    },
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 2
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
      "solid_count": 3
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
      "solid_count": 5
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
      "solid_count": 10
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
      "solid_count": 1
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
      "solid_count": 8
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
      "solid_count": 5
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
      "solid_count": 1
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
      "solid_count": 9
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 1
    },
    "C36": {
      "bbox": {
        "min_x": 13.731,
        "min_y": 44.56,
        "min_z": 1.6,
        "max_x": 15.731,
        "max_y": 45.86,
        "max_z": 2.9
      },
      "volume_mm3": 3.262,
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 10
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
      "solid_count": 7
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 6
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
      "solid_count": 6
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
      "solid_count": 1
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
      "solid_count": 1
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
      "solid_count": 7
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
      "solid_count": 4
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
      "solid_count": 4
    },
    "U22": {
      "bbox": {
        "min_x": 35.432,
        "min_y": 48.776,
        "min_z": 1.6,
        "max_x": 51.434,
        "max_y": 72.777,
        "max_z": 4.72
      },
      "volume_mm3": 781.404,
      "solid_count": 1
    },
    "U19": {
      "bbox": {
        "min_x": 7.701,
        "min_y": 26.078,
        "min_z": -1.0,
        "max_x": 11.601,
        "max_y": 34.879,
        "max_z": 8.5
      },
      "volume_mm3": 81.654,
      "solid_count": 3
    },
    "USBC3": {
      "bbox": {
        "min_x": 7.268,
        "min_y": 47.344,
        "min_z": 0.75,
        "max_x": 15.168,
        "max_y": 56.284,
        "max_z": 4.85
      },
      "volume_mm3": 125.857,
      "solid_count": 1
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
      "solid_count": 3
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
      "solid_count": 3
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
      "solid_count": 14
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
      "solid_count": 1
    }
  }
}
```

## summary

真实产品板【智能护膝 V11（63 器件 / 29.6 MB STEP）】改造实测：普通板框壳触发 ['U19', 'U22', 'USBC3'] 3 处真实撞壳（30.508 mm³）→ Shell2Eprj 自动外扩 ESP32-C3 天线保护舱（Y→74.58 mm）+ USBC3/U19 左壁开窗 + 卡扣蜂窝 3D 打印外壳，全板 63 器件干涉清零（0.0 mm³），同步写入嘉立创原生双壳并导出 STEP/STL，1046 条原走线原生 DRC 零回归错误。

## assertions

| field | ok | actual | expected |
| --- | --- | --- | --- |
| all_63_components_mapped | True | 63 | == 63 |
| zero_substrate_false_positives | True | 0 | == 0 |
| naive_shell_catches_U22_U19_USBC3 | True | ['U19', 'U22', 'USBC3'] | == ['U19', 'U22', 'USBC3'] |
| upgraded_3dprint_shell_zero_collision | True | 0.0 | == 0.0 |
| upgraded_epcb2_format_zero_new_errors | True | True | is True |
| native_jlceda_shell_step_exported | True | 2 | >= 2 |
| native_jlceda_shell_stl_exported | True | 2 | >= 2 |
| native_drc_zero_electrical_regression | True | {'drc_passed': True, 'err_count': 0} | drc_passed=True & err_count=0 |

## passed

True
