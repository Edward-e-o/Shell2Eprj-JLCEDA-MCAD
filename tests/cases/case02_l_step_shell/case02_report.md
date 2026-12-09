# import_shell_to_eprj3

- 生成时间：2026-12-09 12:23:06
- eprj3_path：`<REPO_ROOT>\tests\cases\case02_l_step_shell\work_project\case02_work.eprj3`
- epcb2_path：`<REPO_ROOT>\tests\cases\case02_l_step_shell\work_project\pcb\PCB1.epcb2`
- shell_step_path：`<REPO_ROOT>\tests\cases\case02_l_step_shell\input_l_stepped_shell.step`

## 证据分级

**本地可复现（local_static）**

- 外壳 STEP 几何提取（型腔轮廓、台阶高度）
- epcb2 板框重设与高度约束区域写入（本地文件改写）

**需客户端（client_required）**

- 嘉立创原生 DRC：Maximum Height 规则是否真的判过
- epcb2 格式合规性校验

## shell_step_path

<REPO_ROOT>\tests\cases\case02_l_step_shell\input_l_stepped_shell.step

## eprj3_path

<REPO_ROOT>\tests\cases\case02_l_step_shell\work_project\case02_work.eprj3

## epcb2_path

<REPO_ROOT>\tests\cases\case02_l_step_shell\work_project\pcb\PCB1.epcb2

## wall_clearance_mm

0.3

## components

| designator | x_mm | y_mm | layer_id | angle | locked |
| --- | --- | --- | --- | --- | --- |
| USB1 | 10.16 | 19.05 | 1 | 0.0 | False |
| SW1 | 14.0 | 11.0 | 1 | 0.0 | False |
| C1 | 38.1 | 19.05 | 1 | 0.0 | False |

## constraints

```json
{
  "shell_bbox_mm": {
    "min_x": -2.5,
    "min_y": -2.5,
    "min_z": -2.0,
    "max_x": 63.46,
    "max_y": 48.22,
    "max_z": 20.0
  },
  "pcb_mount_z_mm": 0.0,
  "pcb_thickness_mm": 1.6,
  "outline_points_mm": [
    [
      0.3,
      0.3
    ],
    [
      60.66,
      0.3
    ],
    [
      60.66,
      22.56
    ],
    [
      30.18,
      22.56
    ],
    [
      30.18,
      45.42
    ],
    [
      0.3,
      45.42
    ]
  ],
  "outline_point_count": 6,
  "mounting_holes_mm": [
    {
      "x_mm": 4.0,
      "y_mm": 4.0,
      "diameter_mm": 3.0,
      "spec": "M3"
    },
    {
      "x_mm": 56.0,
      "y_mm": 4.0,
      "diameter_mm": 3.0,
      "spec": "M3"
    },
    {
      "x_mm": 4.0,
      "y_mm": 41.0,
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
      "h_mm": 22.0,
      "ceiling_z_mm": 5.4,
      "max_component_height_mm": 3.5
    }
  ],
  "ok": true
}
```

## outline_point_count

6

## height_region_count

1

## outline_applied

cfd06d77ffa14ee9

## height_regions_applied

| name | rule | region_id | ok |
| --- | --- | --- | --- |
| LOW_Z_1 | LOW_Z_1 | dfeeb78f99374837 | True |

## save

```json
{
  "ok": true,
  "path": "<REPO_ROOT>\\tests\\cases\\case02_l_step_shell\\work_project\\pcb\\PCB1.epcb2"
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

## client_drc_and_export

```json
{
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
                  "globalIndex": "err2",
                  "position": {
                    "x": 55.11811,
                    "y": 43.30709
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
              "globalIndex": "err2",
              "pos": {
                "x": 55.11811,
                "y": 43.30709
              },
              "parentId": "DRCTab|_|Errors|_|Physical Error|_|Maximum Height"
            }
          ],
          "count": 1,
          "title": [
            "Maximum Height",
            "(1)"
          ],
          "visible": true
        }
      ],
      "visible": true,
      "count": 1,
      "title": [
        "Physical Error",
        "(1)"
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
                "err3"
              ],
              "explanation": {
                "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                "param": {}
              },
              "globalIndex": "err3",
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
}
```

## height_violation_hits

```json
[
  "Maximum Height",
  "Maximum Height",
  "DRCTab|_|Errors|_|Physical Error|_|Maximum Height",
  "Maximum Height"
]
```

## summary

写入板框 6 点、高度约束区 1 个；DRC 已执行

## demo_shell_generation

```json
{
  "step_path": "<REPO_ROOT>\\tests\\cases\\case02_l_step_shell\\input_l_stepped_shell.step",
  "volume_mm3": 27810.862,
  "bbox_mm": {
    "min": [
      -2.5,
      -2.5,
      -2.0
    ],
    "max": [
      63.46,
      48.22,
      20.0
    ]
  },
  "inner_outline_mm": [
    [
      0,
      0
    ],
    [
      60.96,
      0
    ],
    [
      60.96,
      22.86
    ],
    [
      30.48,
      22.86
    ],
    [
      30.48,
      45.72
    ],
    [
      0,
      45.72
    ]
  ],
  "wall_thickness_mm": 2.5,
  "left_region_top_z_mm": 5.4,
  "left_region_clearance_above_pcb_mm": 3.5,
  "mounting_holes": [
    {
      "x_mm": 4.0,
      "y_mm": 4.0,
      "hole_diameter_mm": 3.0
    },
    {
      "x_mm": 56.0,
      "y_mm": 4.0,
      "hole_diameter_mm": 3.0
    },
    {
      "x_mm": 4.0,
      "y_mm": 41.0,
      "hole_diameter_mm": 3.0
    }
  ]
}
```

## preplaced_sw1

```json
{
  "ok": true,
  "x_mm": 14.0,
  "y_mm": 11.0
}
```
