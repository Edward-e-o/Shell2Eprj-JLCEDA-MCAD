# case04_multistep_industrial

- 生成时间：2026-12-10 13:20:54
- eprj3_path：`<REPO_ROOT>\tests\cases\case04_multistep_industrial\work_project\case04_work.eprj3`
- shell_step_path：`<REPO_ROOT>\tests\cases\case04_multistep_industrial\input_industrial_shell.step`

## 证据分级

**本地可复现（local_static）**

- 8 顶点工业控制盒 STEP 精确提取（8 顶点板框、4 个 M3 孔、双级低矮限高区 3.5 mm & 6.5 mm）
- 8 颗立创真实器件与双阶梯外壳的 3D B-Rep 布尔求交（修复前双撞壳 -> 修复后 0.000 mm³）
- 6 颗未授权合规器件坐标逐位锁死校验（100% 不变）

**需客户端（client_required）**

- lceda-pro format validate 官方 Schema 零新增错误
- 嘉立创 4.1.126 原生 pcb_Drc.check 双分区限高拦截（SW1 & SW2 同时报 Maximum Height，USB1/C1-C5 全部放行）
- 批量挪件回写 .epcb2 后重跑原生 DRC 高度违例归零（2 -> 0）

## shell_step_path

<REPO_ROOT>\tests\cases\case04_multistep_industrial\input_industrial_shell.step

## eprj3_path

<REPO_ROOT>\tests\cases\case04_multistep_industrial\work_project\case04_work.eprj3

## shell_meta

```json
{
  "step_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\input_industrial_shell.step",
  "volume_mm3": 46825.051,
  "bbox_mm": {
    "min": [
      -2.5,
      -2.5,
      -2.0
    ],
    "max": [
      78.5,
      56.5,
      22.0
    ]
  },
  "inner_outline_mm": [
    [
      0.0,
      0.0
    ],
    [
      76.0,
      0.0
    ],
    [
      76.0,
      34.0
    ],
    [
      60.0,
      34.0
    ],
    [
      60.0,
      54.0
    ],
    [
      17.0,
      54.0
    ],
    [
      17.0,
      34.0
    ],
    [
      0.0,
      34.0
    ]
  ],
  "wall_thickness_mm": 2.5,
  "stepped_zones": [
    {
      "name": "LOW_Z_1",
      "ceiling_z_mm": 5.4,
      "clearance_above_pcb_mm": 3.5
    },
    {
      "name": "LOW_Z_2",
      "ceiling_z_mm": 8.4,
      "clearance_above_pcb_mm": 6.5
    }
  ],
  "high_bay_ceiling_z_mm": 20.0,
  "mounting_holes": [
    {
      "x_mm": 4.5,
      "y_mm": 4.5,
      "hole_diameter_mm": 3.0
    },
    {
      "x_mm": 71.5,
      "y_mm": 4.5,
      "hole_diameter_mm": 3.0
    },
    {
      "x_mm": 21.5,
      "y_mm": 49.5,
      "hole_diameter_mm": 3.0
    },
    {
      "x_mm": 55.5,
      "y_mm": 49.5,
      "hole_diameter_mm": 3.0
    }
  ]
}
```

## board_outline_mm

```json
[
  [
    0.3,
    0.3
  ],
  [
    75.7,
    0.3
  ],
  [
    75.7,
    33.7
  ],
  [
    59.7,
    33.7
  ],
  [
    59.7,
    53.7
  ],
  [
    17.3,
    53.7
  ],
  [
    17.3,
    33.7
  ],
  [
    0.3,
    33.7
  ]
]
```

## constraints

```json
{
  "shell_bbox_mm": {
    "min_x": -2.5,
    "min_y": -2.5,
    "min_z": -2.0,
    "max_x": 78.5,
    "max_y": 56.5,
    "max_z": 22.0
  },
  "pcb_mount_z_mm": 0.0,
  "pcb_thickness_mm": 1.6,
  "outline_points_mm": [
    [
      0.3,
      0.3
    ],
    [
      75.7,
      0.3
    ],
    [
      75.7,
      33.7
    ],
    [
      59.7,
      33.7
    ],
    [
      59.7,
      53.7
    ],
    [
      17.3,
      53.7
    ],
    [
      17.3,
      33.7
    ],
    [
      0.3,
      33.7
    ]
  ],
  "outline_point_count": 8,
  "mounting_holes_mm": [
    {
      "x_mm": 4.5,
      "y_mm": 4.5,
      "diameter_mm": 3.0,
      "spec": "M3"
    },
    {
      "x_mm": 71.5,
      "y_mm": 4.5,
      "diameter_mm": 3.0,
      "spec": "M3"
    },
    {
      "x_mm": 21.5,
      "y_mm": 49.5,
      "diameter_mm": 3.0,
      "spec": "M3"
    },
    {
      "x_mm": 55.5,
      "y_mm": 49.5,
      "diameter_mm": 3.0,
      "spec": "M3"
    }
  ],
  "height_regions_mm": [
    {
      "name": "LOW_Z_1",
      "x_mm": 0.0,
      "y_mm": 0.0,
      "w_mm": 26.0,
      "h_mm": 24.0,
      "ceiling_z_mm": 5.4,
      "max_component_height_mm": 3.5
    },
    {
      "name": "LOW_Z_2",
      "x_mm": 48.0,
      "y_mm": 0.0,
      "w_mm": 28.0,
      "h_mm": 24.0,
      "ceiling_z_mm": 8.4,
      "max_component_height_mm": 6.5
    }
  ],
  "ok": true
}
```

## format_validation

```json
{
  "ok_authored": true,
  "summary": {
    "error": 5,
    "warning": 0,
    "info": 1,
    "byCode": {
      "SCHEMA_REQUIRED": 5,
      "REF_UNVERIFIABLE": 1
    }
  },
  "authored_errors": [],
  "builtin_baseline_count": 5,
  "all_problems": [
    {
      "severity": "error",
      "code": "SCHEMA_REQUIRED",
      "message": "缺少必填字段 \"preferenceConfig\"",
      "expected": "该字段必填（类型里没有 ? 或 | undefined）",
      "field": "preferenceConfig",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 623,
      "fileLine": 624,
      "offset": 163007,
      "type": "PREFERENCE",
      "id": "PREFERENCE"
    },
    {
      "severity": "error",
      "code": "SCHEMA_REQUIRED",
      "message": "缺少必填字段 \"display\"",
      "expected": "该字段必填（类型里没有 ? 或 | undefined）",
      "field": "display",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 628,
      "fileLine": 629,
      "offset": 164978,
      "type": "PRIMITIVE",
      "id": "[\"PRIMITIVE\",\"DRC\",0]"
    },
    {
      "severity": "error",
      "code": "SCHEMA_REQUIRED",
      "message": "缺少必填字段 \"display\"",
      "expected": "该字段必填（类型里没有 ? 或 | undefined）",
      "field": "display",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 629,
      "fileLine": 630,
      "offset": 165067,
      "type": "PRIMITIVE",
      "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
    },
    {
      "severity": "error",
      "code": "SCHEMA_REQUIRED",
      "message": "缺少必填字段 \"display\"",
      "expected": "该字段必填（类型里没有 ? 或 | undefined）",
      "field": "display",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 630,
      "fileLine": 631,
      "offset": 165169,
      "type": "PRIMITIVE",
      "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
    },
    {
      "severity": "error",
      "code": "SCHEMA_REQUIRED",
      "message": "缺少必填字段 \"display\"",
      "expected": "该字段必填（类型里没有 ? 或 | undefined）",
      "field": "display",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 631,
      "fileLine": 632,
      "offset": 165265,
      "type": "PRIMITIVE",
      "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
    },
    {
      "severity": "info",
      "code": "REF_UNVERIFIABLE",
      "message": "META.board=\"5f53f45834f65ec1\" 指向工程内另一份文档；本文件不含该文档，无法校验",
      "field": "board",
      "value": "5f53f45834f65ec1",
      "docIndex": 9,
      "docUuid": "6ce6060fddee8f57",
      "docType": "PCB",
      "recordIndex": 491,
      "fileLine": 492,
      "offset": 134734,
      "type": "META",
      "id": "META"
    }
  ],
  "ok": true
}
```

## import_stage

```json
{
  "task": "import_shell_to_eprj3",
  "shell_step_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\input_industrial_shell.step",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\case04_work.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\pcb\\PCB1.epcb2",
  "wall_clearance_mm": 0.3,
  "components": [
    {
      "designator": "USB1",
      "x_mm": 10.0,
      "y_mm": 19.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW1",
      "x_mm": 14.0,
      "y_mm": 10.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C1",
      "x_mm": 35.0,
      "y_mm": 38.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "SW2",
      "x_mm": 60.0,
      "y_mm": 11.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C2",
      "x_mm": 20.0,
      "y_mm": 35.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C3",
      "x_mm": 42.0,
      "y_mm": 38.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C4",
      "x_mm": 52.0,
      "y_mm": 35.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    },
    {
      "designator": "C5",
      "x_mm": 38.0,
      "y_mm": 18.0,
      "layer_id": 1,
      "angle": 0.0,
      "locked": false
    }
  ],
  "constraints": {
    "shell_bbox_mm": {
      "min_x": -2.5,
      "min_y": -2.5,
      "min_z": -2.0,
      "max_x": 78.5,
      "max_y": 56.5,
      "max_z": 22.0
    },
    "pcb_mount_z_mm": 0.0,
    "pcb_thickness_mm": 1.6,
    "outline_points_mm": [
      [
        0.3,
        0.3
      ],
      [
        75.7,
        0.3
      ],
      [
        75.7,
        33.7
      ],
      [
        59.7,
        33.7
      ],
      [
        59.7,
        53.7
      ],
      [
        17.3,
        53.7
      ],
      [
        17.3,
        33.7
      ],
      [
        0.3,
        33.7
      ]
    ],
    "outline_point_count": 8,
    "mounting_holes_mm": [
      {
        "x_mm": 4.5,
        "y_mm": 4.5,
        "diameter_mm": 3.0,
        "spec": "M3"
      },
      {
        "x_mm": 71.5,
        "y_mm": 4.5,
        "diameter_mm": 3.0,
        "spec": "M3"
      },
      {
        "x_mm": 21.5,
        "y_mm": 49.5,
        "diameter_mm": 3.0,
        "spec": "M3"
      },
      {
        "x_mm": 55.5,
        "y_mm": 49.5,
        "diameter_mm": 3.0,
        "spec": "M3"
      }
    ],
    "height_regions_mm": [
      {
        "name": "LOW_Z_1",
        "x_mm": 0.0,
        "y_mm": 0.0,
        "w_mm": 26.0,
        "h_mm": 24.0,
        "ceiling_z_mm": 5.4,
        "max_component_height_mm": 3.5
      },
      {
        "name": "LOW_Z_2",
        "x_mm": 48.0,
        "y_mm": 0.0,
        "w_mm": 28.0,
        "h_mm": 24.0,
        "ceiling_z_mm": 8.4,
        "max_component_height_mm": 6.5
      }
    ],
    "ok": true
  },
  "outline_point_count": 8,
  "height_region_count": 2,
  "outline_applied": "28def031938c4ad3",
  "height_regions_applied": [
    {
      "name": "LOW_Z_1",
      "rule": "LOW_Z_1",
      "region_id": "527bf63e4c2a4358",
      "ok": true
    },
    {
      "name": "LOW_Z_2",
      "rule": "LOW_Z_2",
      "region_id": "350ff2028f2b4c00",
      "ok": true
    }
  ],
  "save": {
    "ok": true,
    "path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\pcb\\PCB1.epcb2"
  },
  "format_validation": {
    "ok_authored": true,
    "summary": {
      "error": 5,
      "warning": 0,
      "info": 1,
      "byCode": {
        "SCHEMA_REQUIRED": 5,
        "REF_UNVERIFIABLE": 1
      }
    },
    "authored_errors": [],
    "builtin_baseline_count": 5,
    "all_problems": [
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"preferenceConfig\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "preferenceConfig",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 623,
        "fileLine": 624,
        "offset": 163007,
        "type": "PREFERENCE",
        "id": "PREFERENCE"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 628,
        "fileLine": 629,
        "offset": 164978,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 629,
        "fileLine": 630,
        "offset": 165067,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 630,
        "fileLine": 631,
        "offset": 165169,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 631,
        "fileLine": 632,
        "offset": 165265,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
      },
      {
        "severity": "info",
        "code": "REF_UNVERIFIABLE",
        "message": "META.board=\"5f53f45834f65ec1\" 指向工程内另一份文档；本文件不含该文档，无法校验",
        "field": "board",
        "value": "5f53f45834f65ec1",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 491,
        "fileLine": 492,
        "offset": 134734,
        "type": "META",
        "id": "META"
      }
    ],
    "ok": true
  },
  "client_drc_and_export": {
    "ok": true,
    "invoke_error": null,
    "drc_passed": false,
    "drc_error_count": 2,
    "drc_details": [
      {
        "name": "Physical Error",
        "list": [
          {
            "name": "Maximum Height",
            "list": [
              {
                "visible": true,
                "errorType": "Physical Error",
                "errorObjType": "Height",
                "ruleName": "LOW_Z_1",
                "obj1": {
                  "typeName": "Maximum Height",
                  "suffix": ": SW1"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "The height of {obj1} is {height}, should be ≤ {shouldBe}",
                  "param": {
                    "height": "566.9mil",
                    "shouldBe": "137.8mil",
                    "obj1": "object 1",
                    "type": "HeightError"
                  },
                  "errData": {
                    "globalIndex": "err3",
                    "position": {
                      "x": 55.11811,
                      "y": 39.37008
                    },
                    "name": "LOW_Z_1",
                    "obj1": "27018b4af37ff601",
                    "obj1Type": "Device",
                    "height": 56.69279685274862,
                    "maxHeight": 13.77953,
                    "layerIds": [
                      1
                    ],
                    "errorType": "MaxHeight Error"
                  }
                },
                "objs": [
                  "27018b4af37ff601"
                ],
                "globalIndex": "err3",
                "pos": {
                  "x": 55.11811,
                  "y": 39.37008
                },
                "parentId": "DRCTab|_|Errors|_|Physical Error|_|Maximum Height"
              },
              {
                "visible": true,
                "errorType": "Physical Error",
                "errorObjType": "Height",
                "ruleName": "LOW_Z_2",
                "obj1": {
                  "typeName": "Maximum Height",
                  "suffix": ": SW2"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "The height of {obj1} is {height}, should be ≤ {shouldBe}",
                  "param": {
                    "height": "566.9mil",
                    "shouldBe": "255.9mil",
                    "obj1": "object 1",
                    "type": "HeightError"
                  },
                  "errData": {
                    "globalIndex": "err4",
                    "position": {
                      "x": 236.22046999999998,
                      "y": 43.30709
                    },
                    "name": "LOW_Z_2",
                    "obj1": "236c6258ee21b947",
                    "obj1Type": "Device",
                    "height": 56.69279685274862,
                    "maxHeight": 25.59055,
                    "layerIds": [
                      1
                    ],
                    "errorType": "MaxHeight Error"
                  }
                },
                "objs": [
                  "236c6258ee21b947"
                ],
                "globalIndex": "err4",
                "pos": {
                  "x": 236.22046999999998,
                  "y": 43.30709
                },
                "parentId": "DRCTab|_|Errors|_|Physical Error|_|Maximum Height"
              }
            ],
            "count": 2,
            "title": [
              "Maximum Height",
              "(2)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 2,
        "title": [
          "Physical Error",
          "(2)"
        ]
      },
      {
        "name": "Netlist Error",
        "list": [
          {
            "name": "Netlist Error",
            "list": [
              {
                "visible": true,
                "errorType": "Netlist Error",
                "errorObjType": "Netlist Error",
                "ruleName": "Import Changes",
                "ruleTypeName": "Import Changes",
                "obj1": {
                  "typeName": "Schematic Netlist",
                  "suffix": ""
                },
                "obj2": {
                  "typeName": "PCB Netlist",
                  "suffix": ""
                },
                "objs": [
                  "err5"
                ],
                "explanation": {
                  "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                  "param": {}
                },
                "globalIndex": "err5",
                "parentId": "DRCTab|_|Errors|_|Netlist Error|_|Netlist Error"
              }
            ],
            "count": 1,
            "title": [
              "Netlist Error",
              "(1)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 1,
        "title": [
          "Netlist Error",
          "(1)"
        ]
      }
    ],
    "export_errors": [],
    "board_step_path": null,
    "board_step_bytes": null,
    "native_shell_step_files": [],
    "native_shell_stl_files": []
  },
  "height_violation_hits": [
    "Maximum Height",
    "Maximum Height",
    "DRCTab|_|Errors|_|Physical Error|_|Maximum Height",
    "Maximum Height",
    "DRCTab|_|Errors|_|Physical Error|_|Maximum Height",
    "Maximum Height"
  ],
  "evidence_grade": {
    "local_static": [
      "外壳 STEP 几何提取（型腔轮廓、台阶高度）",
      "epcb2 板框重设与高度约束区域写入（本地文件改写）"
    ],
    "client_required": [
      "嘉立创原生 DRC：Maximum Height 规则是否真的判过",
      "epcb2 格式合规性校验"
    ]
  },
  "summary": "写入板框 8 点、高度约束区 2 个；DRC 已执行"
}
```

## height_error_refs_before

```json
[
  "SW1",
  "SW2"
]
```

## height_error_refs_after

```json
[]
```

## eco_stage

```json
{
  "task": "resolve_eco_conflict",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\case04_work.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\pcb\\PCB1.epcb2",
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\out_eco_repair",
  "strategy": "move-component",
  "target_max_top_mm": 3.5,
  "client_drc_before": {
    "ok": true,
    "invoke_error": null,
    "drc_passed": false,
    "drc_error_count": 2,
    "drc_details": [
      {
        "name": "Physical Error",
        "list": [
          {
            "name": "Maximum Height",
            "list": [
              {
                "visible": true,
                "errorType": "Physical Error",
                "errorObjType": "Height",
                "ruleName": "LOW_Z_1",
                "obj1": {
                  "typeName": "Maximum Height",
                  "suffix": ": SW1"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "The height of {obj1} is {height}, should be ≤ {shouldBe}",
                  "param": {
                    "height": "566.9mil",
                    "shouldBe": "137.8mil",
                    "obj1": "object 1",
                    "type": "HeightError"
                  },
                  "errData": {
                    "globalIndex": "err3",
                    "position": {
                      "x": 55.11811,
                      "y": 39.37008
                    },
                    "name": "LOW_Z_1",
                    "obj1": "27018b4af37ff601",
                    "obj1Type": "Device",
                    "height": 56.69279685274862,
                    "maxHeight": 13.77953,
                    "layerIds": [
                      1
                    ],
                    "errorType": "MaxHeight Error"
                  }
                },
                "objs": [
                  "27018b4af37ff601"
                ],
                "globalIndex": "err3",
                "pos": {
                  "x": 55.11811,
                  "y": 39.37008
                },
                "parentId": "DRCTab|_|Errors|_|Physical Error|_|Maximum Height"
              },
              {
                "visible": true,
                "errorType": "Physical Error",
                "errorObjType": "Height",
                "ruleName": "LOW_Z_2",
                "obj1": {
                  "typeName": "Maximum Height",
                  "suffix": ": SW2"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "The height of {obj1} is {height}, should be ≤ {shouldBe}",
                  "param": {
                    "height": "566.9mil",
                    "shouldBe": "255.9mil",
                    "obj1": "object 1",
                    "type": "HeightError"
                  },
                  "errData": {
                    "globalIndex": "err4",
                    "position": {
                      "x": 236.22046999999998,
                      "y": 43.30709
                    },
                    "name": "LOW_Z_2",
                    "obj1": "236c6258ee21b947",
                    "obj1Type": "Device",
                    "height": 56.69279685274862,
                    "maxHeight": 25.59055,
                    "layerIds": [
                      1
                    ],
                    "errorType": "MaxHeight Error"
                  }
                },
                "objs": [
                  "236c6258ee21b947"
                ],
                "globalIndex": "err4",
                "pos": {
                  "x": 236.22046999999998,
                  "y": 43.30709
                },
                "parentId": "DRCTab|_|Errors|_|Physical Error|_|Maximum Height"
              }
            ],
            "count": 2,
            "title": [
              "Maximum Height",
              "(2)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 2,
        "title": [
          "Physical Error",
          "(2)"
        ]
      },
      {
        "name": "Netlist Error",
        "list": [
          {
            "name": "Netlist Error",
            "list": [
              {
                "visible": true,
                "errorType": "Netlist Error",
                "errorObjType": "Netlist Error",
                "ruleName": "Import Changes",
                "ruleTypeName": "Import Changes",
                "obj1": {
                  "typeName": "Schematic Netlist",
                  "suffix": ""
                },
                "obj2": {
                  "typeName": "PCB Netlist",
                  "suffix": ""
                },
                "objs": [
                  "err5"
                ],
                "explanation": {
                  "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                  "param": {}
                },
                "globalIndex": "err5",
                "parentId": "DRCTab|_|Errors|_|Netlist Error|_|Netlist Error"
              }
            ],
            "count": 1,
            "title": [
              "Netlist Error",
              "(1)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 1,
        "title": [
          "Netlist Error",
          "(1)"
        ]
      }
    ],
    "export_errors": [],
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\out_eco_repair\\board_step_before\\case04_work_board.step",
    "board_step_bytes": 4266532,
    "native_shell_step_files": [],
    "native_shell_stl_files": []
  },
  "shell_before_generation": {
    "ok": true,
    "source": "external_shell_step",
    "assembly_step": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\input_industrial_shell.step"
  },
  "shell_before_step": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\input_industrial_shell.step",
  "interference_before": {
    "ok_zero_collision": false,
    "substrate_collision_count": 0,
    "shell_collision_count": 2,
    "total_interference_volume_mm3": 555.801,
    "substrate_collisions": [],
    "shell_collisions": [
      {
        "type": "SHELL_COLLISION",
        "designator": "SW1",
        "intersection_volume_mm3": 409.273,
        "z_intrusion_mm": 10.6,
        "comp_bbox_mm": {
          "min_x": 7.2,
          "min_y": 4.063,
          "min_z": 1.1,
          "max_x": 20.8,
          "max_y": 15.937,
          "max_z": 16.0
        }
      },
      {
        "type": "SHELL_COLLISION",
        "designator": "SW2",
        "intersection_volume_mm3": 146.528,
        "z_intrusion_mm": 7.6,
        "comp_bbox_mm": {
          "min_x": 53.2,
          "min_y": 5.063,
          "min_z": 1.1,
          "max_x": 66.8,
          "max_y": 16.937,
          "max_z": 16.0
        }
      }
    ],
    "components_3d": {
      "C1": {
        "bbox": {
          "min_x": 34.5,
          "min_y": 37.75,
          "min_z": 1.6,
          "max_x": 35.5,
          "max_y": 38.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C2": {
        "bbox": {
          "min_x": 19.5,
          "min_y": 34.75,
          "min_z": 1.6,
          "max_x": 20.5,
          "max_y": 35.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C3": {
        "bbox": {
          "min_x": 41.5,
          "min_y": 37.75,
          "min_z": 1.6,
          "max_x": 42.5,
          "max_y": 38.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C4": {
        "bbox": {
          "min_x": 51.5,
          "min_y": 34.75,
          "min_z": 1.6,
          "max_x": 52.5,
          "max_y": 35.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C5": {
        "bbox": {
          "min_x": 37.5,
          "min_y": 17.75,
          "min_z": 1.6,
          "max_x": 38.5,
          "max_y": 18.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.53,
          "min_y": 14.01,
          "min_z": 0.7,
          "max_x": 14.47,
          "max_y": 21.59,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 7.2,
          "min_y": 4.063,
          "min_z": 1.1,
          "max_x": 20.8,
          "max_y": 15.937,
          "max_z": 16.0
        },
        "volume_mm3": 747.06,
        "solid_count": 1
      },
      "SW2": {
        "bbox": {
          "min_x": 53.2,
          "min_y": 5.063,
          "min_z": 1.1,
          "max_x": 66.8,
          "max_y": 16.937,
          "max_z": 16.0
        },
        "volume_mm3": 747.06,
        "solid_count": 1
      }
    },
    "ok": true
  },
  "components_3d": {
    "C1": {
      "bbox": {
        "min_x": 34.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 35.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C2": {
      "bbox": {
        "min_x": 19.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 20.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C3": {
      "bbox": {
        "min_x": 41.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 42.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C4": {
      "bbox": {
        "min_x": 51.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 52.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C5": {
      "bbox": {
        "min_x": 37.5,
        "min_y": 17.75,
        "min_z": 1.6,
        "max_x": 38.5,
        "max_y": 18.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "USB1": {
      "bbox": {
        "min_x": 5.53,
        "min_y": 14.01,
        "min_z": 0.7,
        "max_x": 14.47,
        "max_y": 21.59,
        "max_z": 4.86
      },
      "volume_mm3": 115.446,
      "solid_count": 2
    },
    "SW1": {
      "bbox": {
        "min_x": 7.2,
        "min_y": 4.063,
        "min_z": 1.1,
        "max_x": 20.8,
        "max_y": 15.937,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    },
    "SW2": {
      "bbox": {
        "min_x": 53.2,
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 66.8,
        "max_y": 16.937,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    }
  },
  "before_collisions": [
    {
      "designator": "SW1",
      "intersection_volume_mm3": 409.273,
      "z_intrusion_mm": 10.6,
      "comp_bbox_mm": {
        "min_x": 7.2,
        "min_y": 4.063,
        "min_z": 1.1,
        "max_x": 20.8,
        "max_y": 15.937,
        "max_z": 16.0
      }
    },
    {
      "designator": "SW2",
      "intersection_volume_mm3": 146.528,
      "z_intrusion_mm": 7.6,
      "comp_bbox_mm": {
        "min_x": 53.2,
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 66.8,
        "max_y": 16.937,
        "max_z": 16.0
      }
    }
  ],
  "before_shell_collision_count": 2,
  "coords_before": {
    "USB1": [
      10.0,
      19.0
    ],
    "SW1": [
      14.0,
      10.0
    ],
    "C1": [
      35.0,
      38.0
    ],
    "SW2": [
      60.0,
      11.0
    ],
    "C2": [
      20.0,
      35.0
    ],
    "C3": [
      42.0,
      38.0
    ],
    "C4": [
      52.0,
      35.0
    ],
    "C5": [
      38.0,
      18.0
    ]
  },
  "moves": [
    {
      "designator": "SW1",
      "new_x_mm": 31.0,
      "new_y_mm": 45.5,
      "ok": true
    },
    {
      "designator": "SW2",
      "new_x_mm": 46.0,
      "new_y_mm": 45.5,
      "ok": true
    }
  ],
  "save": {
    "ok": true,
    "path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\work_project\\pcb\\PCB1.epcb2"
  },
  "coords_after": {
    "USB1": [
      10.0,
      19.0
    ],
    "SW1": [
      31.0,
      45.5
    ],
    "C1": [
      35.0,
      38.0
    ],
    "SW2": [
      46.0,
      45.5
    ],
    "C2": [
      20.0,
      35.0
    ],
    "C3": [
      42.0,
      38.0
    ],
    "C4": [
      52.0,
      35.0
    ],
    "C5": [
      38.0,
      18.0
    ]
  },
  "unauthorized_changed": [],
  "unauthorized_missing": [],
  "format_validation": {
    "ok_authored": true,
    "summary": {
      "error": 5,
      "warning": 0,
      "info": 1,
      "byCode": {
        "SCHEMA_REQUIRED": 5,
        "REF_UNVERIFIABLE": 1
      }
    },
    "authored_errors": [],
    "builtin_baseline_count": 5,
    "all_problems": [
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"preferenceConfig\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "preferenceConfig",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 623,
        "fileLine": 624,
        "offset": 163007,
        "type": "PREFERENCE",
        "id": "PREFERENCE"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 628,
        "fileLine": 629,
        "offset": 164978,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 629,
        "fileLine": 630,
        "offset": 165067,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 630,
        "fileLine": 631,
        "offset": 165169,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 631,
        "fileLine": 632,
        "offset": 165265,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
      },
      {
        "severity": "info",
        "code": "REF_UNVERIFIABLE",
        "message": "META.board=\"5f53f45834f65ec1\" 指向工程内另一份文档；本文件不含该文档，无法校验",
        "field": "board",
        "value": "5f53f45834f65ec1",
        "docIndex": 9,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 491,
        "fileLine": 492,
        "offset": 134734,
        "type": "META",
        "id": "META"
      }
    ],
    "ok": true
  },
  "client_drc_after_move": {
    "ok": true,
    "invoke_error": null,
    "drc_passed": false,
    "drc_error_count": 1,
    "drc_details": [
      {
        "name": "Netlist Error",
        "list": [
          {
            "name": "Netlist Error",
            "list": [
              {
                "visible": true,
                "errorType": "Netlist Error",
                "errorObjType": "Netlist Error",
                "ruleName": "Import Changes",
                "ruleTypeName": "Import Changes",
                "obj1": {
                  "typeName": "Schematic Netlist",
                  "suffix": ""
                },
                "obj2": {
                  "typeName": "PCB Netlist",
                  "suffix": ""
                },
                "objs": [
                  "err1"
                ],
                "explanation": {
                  "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                  "param": {}
                },
                "globalIndex": "err1",
                "parentId": "DRCTab|_|Errors|_|Netlist Error|_|Netlist Error"
              }
            ],
            "count": 1,
            "title": [
              "Netlist Error",
              "(1)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 1,
        "title": [
          "Netlist Error",
          "(1)"
        ]
      }
    ],
    "export_errors": [],
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case04_multistep_industrial\\out_eco_repair\\board_step_after_move\\case04_work_board.step",
    "board_step_bytes": 4266574,
    "native_shell_step_files": [],
    "native_shell_stl_files": []
  },
  "interference_after": {
    "ok_zero_collision": true,
    "substrate_collision_count": 0,
    "shell_collision_count": 0,
    "total_interference_volume_mm3": 0,
    "substrate_collisions": [],
    "shell_collisions": [],
    "components_3d": {
      "C1": {
        "bbox": {
          "min_x": 34.5,
          "min_y": 37.75,
          "min_z": 1.6,
          "max_x": 35.5,
          "max_y": 38.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C2": {
        "bbox": {
          "min_x": 19.5,
          "min_y": 34.75,
          "min_z": 1.6,
          "max_x": 20.5,
          "max_y": 35.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C3": {
        "bbox": {
          "min_x": 41.5,
          "min_y": 37.75,
          "min_z": 1.6,
          "max_x": 42.5,
          "max_y": 38.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C4": {
        "bbox": {
          "min_x": 51.5,
          "min_y": 34.75,
          "min_z": 1.6,
          "max_x": 52.5,
          "max_y": 35.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "C5": {
        "bbox": {
          "min_x": 37.5,
          "min_y": 17.75,
          "min_z": 1.6,
          "max_x": 38.5,
          "max_y": 18.25,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.53,
          "min_y": 14.01,
          "min_z": 0.7,
          "max_x": 14.47,
          "max_y": 21.59,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 24.2,
          "min_y": 39.564,
          "min_z": 1.1,
          "max_x": 37.8,
          "max_y": 51.437,
          "max_z": 16.0
        },
        "volume_mm3": 747.06,
        "solid_count": 1
      },
      "SW2": {
        "bbox": {
          "min_x": 39.2,
          "min_y": 39.564,
          "min_z": 1.1,
          "max_x": 52.8,
          "max_y": 51.437,
          "max_z": 16.0
        },
        "volume_mm3": 747.06,
        "solid_count": 1
      }
    },
    "ok": true
  },
  "after_shell_collision_count": 0,
  "after_substrate_collision_count": 0,
  "after_collision_volume_mm3": 0.0,
  "height_violation_mentions": 0,
  "assertions": {
    "authorized_moves_applied": true,
    "unauthorized_coords_identical": true,
    "no_new_height_violation": true,
    "no_interference_after_move": true
  },
  "passed": true,
  "evidence_grade": {
    "local_static": [
      "改前后器件坐标逐位比对（授权 / 未授权分离）",
      "改后 STEP 与压缩外壳的干涉复算"
    ],
    "client_required": [
      "嘉立创原生 DRC 复跑（Maximum Height 是否新增违例）",
      "epcb2 格式合规性校验"
    ]
  },
  "summary": "挪件策略：计划移动 2 个，未授权器件变动 0 个；改后干涉体积 0.0 mm³（通过）"
}
```

## interference_before

```json
{
  "ok_zero_collision": false,
  "substrate_collision_count": 0,
  "shell_collision_count": 2,
  "total_interference_volume_mm3": 555.801,
  "substrate_collisions": [],
  "shell_collisions": [
    {
      "type": "SHELL_COLLISION",
      "designator": "SW1",
      "intersection_volume_mm3": 409.273,
      "z_intrusion_mm": 10.6,
      "comp_bbox_mm": {
        "min_x": 7.2,
        "min_y": 4.063,
        "min_z": 1.1,
        "max_x": 20.8,
        "max_y": 15.937,
        "max_z": 16.0
      }
    },
    {
      "type": "SHELL_COLLISION",
      "designator": "SW2",
      "intersection_volume_mm3": 146.528,
      "z_intrusion_mm": 7.6,
      "comp_bbox_mm": {
        "min_x": 53.2,
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 66.8,
        "max_y": 16.937,
        "max_z": 16.0
      }
    }
  ],
  "components_3d": {
    "C1": {
      "bbox": {
        "min_x": 34.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 35.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C2": {
      "bbox": {
        "min_x": 19.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 20.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C3": {
      "bbox": {
        "min_x": 41.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 42.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C4": {
      "bbox": {
        "min_x": 51.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 52.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C5": {
      "bbox": {
        "min_x": 37.5,
        "min_y": 17.75,
        "min_z": 1.6,
        "max_x": 38.5,
        "max_y": 18.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "USB1": {
      "bbox": {
        "min_x": 5.53,
        "min_y": 14.01,
        "min_z": 0.7,
        "max_x": 14.47,
        "max_y": 21.59,
        "max_z": 4.86
      },
      "volume_mm3": 115.446,
      "solid_count": 2
    },
    "SW1": {
      "bbox": {
        "min_x": 7.2,
        "min_y": 4.063,
        "min_z": 1.1,
        "max_x": 20.8,
        "max_y": 15.937,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    },
    "SW2": {
      "bbox": {
        "min_x": 53.2,
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 66.8,
        "max_y": 16.937,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    }
  },
  "ok": true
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
    "C1": {
      "bbox": {
        "min_x": 34.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 35.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C2": {
      "bbox": {
        "min_x": 19.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 20.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C3": {
      "bbox": {
        "min_x": 41.5,
        "min_y": 37.75,
        "min_z": 1.6,
        "max_x": 42.5,
        "max_y": 38.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C4": {
      "bbox": {
        "min_x": 51.5,
        "min_y": 34.75,
        "min_z": 1.6,
        "max_x": 52.5,
        "max_y": 35.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "C5": {
      "bbox": {
        "min_x": 37.5,
        "min_y": 17.75,
        "min_z": 1.6,
        "max_x": 38.5,
        "max_y": 18.25,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "USB1": {
      "bbox": {
        "min_x": 5.53,
        "min_y": 14.01,
        "min_z": 0.7,
        "max_x": 14.47,
        "max_y": 21.59,
        "max_z": 4.86
      },
      "volume_mm3": 115.446,
      "solid_count": 2
    },
    "SW1": {
      "bbox": {
        "min_x": 24.2,
        "min_y": 39.564,
        "min_z": 1.1,
        "max_x": 37.8,
        "max_y": 51.437,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    },
    "SW2": {
      "bbox": {
        "min_x": 39.2,
        "min_y": 39.564,
        "min_z": 1.1,
        "max_x": 52.8,
        "max_y": 51.437,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    }
  },
  "ok": true
}
```

## summary

8 顶点双阶梯工业壳反推：提取 8 顶点 / 4 M3孔 / 2 独立限高区；原生 DRC 超高拦截 ['SW1', 'SW2'] → 批量挪件后 []；三维干涉 555.801 → 0.0 mm³

## assertions

| field | ok | actual | expected |
| --- | --- | --- | --- |
| outline_point_count | True | 8 | == 8 |
| mounting_holes | True | 4 | == 4 |
| height_region_count | True | 2 | == 2 |
| format_ok_after_import | True | True | is True |
| drc_catches_both_SW1_SW2_only | True | ['SW1', 'SW2'] | == ['SW1', 'SW2'] |
| 3d_before_catches_2_collisions | True | 2 | == 2 |
| unauthorized_6_parts_locked | True | True | is True |
| drc_height_errors_cleared | True | [] | == [] |
| 3d_after_zero_collision | True | 0.0 | == 0.0 |

## passed

True
