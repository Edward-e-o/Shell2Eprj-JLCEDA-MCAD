# case03_eco_conflict

- 生成时间：2026-12-09 10:36:59

## branch_a

```json
{
  "task": "resolve_eco_conflict",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\work_branch_a\\case03_branch_a.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\work_branch_a\\pcb\\PCB1.epcb2",
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a",
  "strategy": "modify-shell",
  "target_max_top_mm": 6.0,
  "client_drc_before": {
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
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\board_step_before\\case03_branch_a_board.step",
    "board_step_bytes": 4237476,
    "native_shell_step_files": [],
    "native_shell_stl_files": []
  },
  "shell_before_generation": {
    "out_dir": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before",
    "bottom_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_bottom.step",
    "top_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_top.step",
    "assembly_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_assembly.step",
    "bottom_stl": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_bottom.stl",
    "top_stl": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_top.stl",
    "bottom_volume_mm3": 7570.953,
    "top_volume_mm3": 6925.08,
    "assembly_volume_mm3": 14496.033,
    "interference_mm3": 0.0,
    "z_split_mm": 2.8,
    "z_top_inner_mm": 8.6,
    "z_top_outer_mm": 10.6,
    "bbox_mm": {
      "min": [
        -2.4,
        -2.4,
        -5.0
      ],
      "max": [
        53.2,
        40.5,
        10.6
      ]
    },
    "ok": true
  },
  "shell_before_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_compressed_before\\enclosure_assembly.step",
  "interference_before": {
    "ok_zero_collision": false,
    "substrate_collision_count": 0,
    "shell_collision_count": 1,
    "total_interference_volume_mm3": 76.969,
    "substrate_collisions": [],
    "shell_collisions": [
      {
        "type": "SHELL_COLLISION",
        "designator": "SW1",
        "intersection_volume_mm3": 76.969,
        "z_intrusion_mm": 7.4,
        "comp_bbox_mm": {
          "min_x": 18.6,
          "min_y": 13.113,
          "min_z": 1.1,
          "max_x": 32.2,
          "max_y": 24.987,
          "max_z": 16.0
        }
      }
    ],
    "components_3d": {
      "C1": {
        "bbox": {
          "min_x": 37.6,
          "min_y": 18.8,
          "min_z": 1.6,
          "max_x": 38.6,
          "max_y": 19.3,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.69,
          "min_y": 14.06,
          "min_z": 0.7,
          "max_x": 14.63,
          "max_y": 21.64,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 18.6,
          "min_y": 13.113,
          "min_z": 1.1,
          "max_x": 32.2,
          "max_y": 24.987,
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
        "min_x": 37.6,
        "min_y": 18.8,
        "min_z": 1.6,
        "max_x": 38.6,
        "max_y": 19.3,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "USB1": {
      "bbox": {
        "min_x": 5.69,
        "min_y": 14.06,
        "min_z": 0.7,
        "max_x": 14.63,
        "max_y": 21.64,
        "max_z": 4.86
      },
      "volume_mm3": 115.446,
      "solid_count": 2
    },
    "SW1": {
      "bbox": {
        "min_x": 18.6,
        "min_y": 13.113,
        "min_z": 1.1,
        "max_x": 32.2,
        "max_y": 24.987,
        "max_z": 16.0
      },
      "volume_mm3": 747.06,
      "solid_count": 1
    }
  },
  "before_collisions": [
    {
      "designator": "SW1",
      "intersection_volume_mm3": 76.969,
      "z_intrusion_mm": 7.4,
      "comp_bbox_mm": {
        "min_x": 18.6,
        "min_y": 13.113,
        "min_z": 1.1,
        "max_x": 32.2,
        "max_y": 24.987,
        "max_z": 16.0
      }
    }
  ],
  "before_shell_collision_count": 1,
  "top_windows": [
    {
      "name": "top_button_window_SW1",
      "face": "top",
      "designator": "SW1",
      "x_mm": 25.4,
      "y_mm": 19.05,
      "z_mm": 13.4,
      "dx_mm": 15.6,
      "dy_mm": 13.874,
      "dz_mm": 13.2
    }
  ],
  "shell_after_generation": {
    "out_dir": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after",
    "bottom_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_bottom.step",
    "top_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_top.step",
    "assembly_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_assembly.step",
    "bottom_stl": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_bottom.stl",
    "top_stl": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_top.stl",
    "bottom_volume_mm3": 7570.953,
    "top_volume_mm3": 6492.211,
    "assembly_volume_mm3": 14063.165,
    "interference_mm3": 0.0,
    "z_split_mm": 2.8,
    "z_top_inner_mm": 8.6,
    "z_top_outer_mm": 10.6,
    "bbox_mm": {
      "min": [
        -2.4,
        -2.4,
        -5.0
      ],
      "max": [
        53.2,
        40.5,
        10.6
      ]
    },
    "ok": true
  },
  "shell_after_step": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_a\\shell_modify_shell_after\\enclosure_assembly.step",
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
          "min_x": 37.6,
          "min_y": 18.8,
          "min_z": 1.6,
          "max_x": 38.6,
          "max_y": 19.3,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.69,
          "min_y": 14.06,
          "min_z": 0.7,
          "max_x": 14.63,
          "max_y": 21.64,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 18.6,
          "min_y": 13.113,
          "min_z": 1.1,
          "max_x": 32.2,
          "max_y": 24.987,
          "max_z": 16.0
        },
        "volume_mm3": 747.06,
        "solid_count": 1
      }
    },
    "ok": true
  },
  "after_shell_collision_count": 0,
  "after_collision_volume_mm3": 0.0,
  "passed": true,
  "assertions": {
    "zero_shell_collision": true,
    "pcb_untouched": true,
    "component_coordinates_unchanged": true
  },
  "evidence_grade": {
    "local_static": [
      "压缩外壳生成与顶盖开窗（本地 CAD 几何）",
      "开窗前后的壳-件干涉对比"
    ],
    "client_required": [
      "嘉立创客户端对改后工程的原生 DRC / 3D 判定（未在本分支执行）"
    ]
  },
  "summary": "改壳策略：撞壳器件 1 个，生成顶盖避让窗 1 个；复验撞壳 0 处（已清零）"
}
```

## branch_b

```json
{
  "task": "resolve_eco_conflict",
  "eprj3_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\work_branch_b\\case03_branch_b.eprj3",
  "epcb2_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\work_branch_b\\pcb\\PCB1.epcb2",
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_b",
  "strategy": "move-component",
  "target_max_top_mm": 3.0,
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
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_b\\board_step_before\\case03_branch_b_board.step",
    "board_step_bytes": 4243162,
    "native_shell_step_files": [],
    "native_shell_stl_files": []
  },
  "shell_before_generation": {
    "ok": true,
    "source": "external_shell_step",
    "assembly_step": "<REPO_ROOT>\\tests\\cases\\case02_l_step_shell\\input_l_stepped_shell.step"
  },
  "shell_before_step": "<REPO_ROOT>\\tests\\cases\\case02_l_step_shell\\input_l_stepped_shell.step",
  "interference_before": {
    "ok_zero_collision": false,
    "substrate_collision_count": 0,
    "shell_collision_count": 1,
    "total_interference_volume_mm3": 409.273,
    "substrate_collisions": [],
    "shell_collisions": [
      {
        "type": "SHELL_COLLISION",
        "designator": "SW1",
        "intersection_volume_mm3": 409.273,
        "z_intrusion_mm": 10.6,
        "comp_bbox_mm": {
          "min_x": 7.2,
          "min_y": 5.063,
          "min_z": 1.1,
          "max_x": 20.8,
          "max_y": 16.937,
          "max_z": 16.0
        }
      }
    ],
    "components_3d": {
      "C1": {
        "bbox": {
          "min_x": 37.6,
          "min_y": 18.8,
          "min_z": 1.6,
          "max_x": 38.6,
          "max_y": 19.3,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.69,
          "min_y": 14.06,
          "min_z": 0.7,
          "max_x": 14.63,
          "max_y": 21.64,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 7.2,
          "min_y": 5.063,
          "min_z": 1.1,
          "max_x": 20.8,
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
        "min_x": 37.6,
        "min_y": 18.8,
        "min_z": 1.6,
        "max_x": 38.6,
        "max_y": 19.3,
        "max_z": 2.1
      },
      "volume_mm3": 0.239,
      "solid_count": 1
    },
    "USB1": {
      "bbox": {
        "min_x": 5.69,
        "min_y": 14.06,
        "min_z": 0.7,
        "max_x": 14.63,
        "max_y": 21.64,
        "max_z": 4.86
      },
      "volume_mm3": 115.446,
      "solid_count": 2
    },
    "SW1": {
      "bbox": {
        "min_x": 7.2,
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 20.8,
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
        "min_y": 5.063,
        "min_z": 1.1,
        "max_x": 20.8,
        "max_y": 16.937,
        "max_z": 16.0
      }
    }
  ],
  "before_shell_collision_count": 1,
  "coords_before": {
    "USB1": [
      10.16,
      19.05
    ],
    "SW1": [
      14.0,
      11.0
    ],
    "C1": [
      38.1,
      19.05
    ]
  },
  "moves": [
    {
      "designator": "SW1",
      "new_x_mm": 45.0,
      "new_y_mm": 11.0,
      "ok": true
    }
  ],
  "save": {
    "ok": true,
    "path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\work_branch_b\\pcb\\PCB1.epcb2"
  },
  "coords_after": {
    "USB1": [
      10.16,
      19.05
    ],
    "SW1": [
      45.0,
      11.0
    ],
    "C1": [
      38.1,
      19.05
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
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case03_eco_conflict\\out_branch_b\\board_step_after_move\\case03_branch_b_board.step",
    "board_step_bytes": 4243169,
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
          "min_x": 37.6,
          "min_y": 18.8,
          "min_z": 1.6,
          "max_x": 38.6,
          "max_y": 19.3,
          "max_z": 2.1
        },
        "volume_mm3": 0.239,
        "solid_count": 1
      },
      "USB1": {
        "bbox": {
          "min_x": 5.69,
          "min_y": 14.06,
          "min_z": 0.7,
          "max_x": 14.63,
          "max_y": 21.64,
          "max_z": 4.86
        },
        "volume_mm3": 115.446,
        "solid_count": 2
      },
      "SW1": {
        "bbox": {
          "min_x": 38.2,
          "min_y": 5.063,
          "min_z": 1.1,
          "max_x": 51.8,
          "max_y": 16.937,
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
  "summary": "挪件策略：计划移动 1 个，未授权器件变动 0 个；改后干涉体积 0.0 mm³（通过）",
  "preplaced_sw1": {
    "ok": true,
    "x_mm": 14.0,
    "y_mm": 11.0
  }
}
```

## branch_a_passed

True

## branch_b_passed

True

## passed

True
