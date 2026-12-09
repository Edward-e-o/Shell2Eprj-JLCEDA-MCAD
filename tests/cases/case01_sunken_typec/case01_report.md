# build_dual_enclosure

- 生成时间：2026-12-09 12:22:49
- eprj3_path：`<REPO_ROOT>\tests\cases\case01_sunken_typec\work_project\case01_work.eprj3`
- epcb2_path：`<REPO_ROOT>\tests\cases\case01_sunken_typec\work_project\pcb\PCB1.epcb2`
- out_dir：`<REPO_ROOT>\tests\cases\case01_sunken_typec\outputs`

## 证据分级

**本地可复现（local_static）**

- 板框轮廓 / 器件坐标（epcb2 本地解析）
- 原生挖槽后 STEP 与外壳 STEP 的干涉体积对比
- 工业增强档几何生成与整板复验（本地 CAD 计算）

**需客户端（client_required）**

- 嘉立创原生上下壳导出（check_drc_and_export_3d 的 out_shell_* 输出）
- epcb2 原生外壳特性是否被客户端接受（validate_epcb2）
- 原生 DRC 在挖槽 / 加壳后的重新判定

## eprj3_path

<REPO_ROOT>\tests\cases\case01_sunken_typec\work_project\case01_work.eprj3

## epcb2_path

<REPO_ROOT>\tests\cases\case01_sunken_typec\work_project\pcb\PCB1.epcb2

## out_dir

<REPO_ROOT>\tests\cases\case01_sunken_typec\outputs

## component_count

4

## client_drc_initial

```json
{
  "ok": true,
  "invoke_error": null,
  "drc_passed": false,
  "drc_error_count": 2,
  "drc_details": [
    {
      "name": "Clearance Error in the same footprint",
      "list": [
        {
          "name": "Board Outline to SMD Pad",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A1B12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err13",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 124.01532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e37",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A1B12"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e37"
              ],
              "globalIndex": "err13",
              "pos": {
                "x": 25.295415000000002,
                "y": 124.01532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A4B9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err14",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 120.86532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e36",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A4B9"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e36"
              ],
              "globalIndex": "err14",
              "pos": {
                "x": 25.295415000000002,
                "y": 120.86532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B1A12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err15",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 98.81832
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e35",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B1A12"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e35"
              ],
              "globalIndex": "err15",
              "pos": {
                "x": 25.295415000000002,
                "y": 98.81832
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B4A9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err16",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 101.96831999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e34",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B4A9"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e34"
              ],
              "globalIndex": "err16",
              "pos": {
                "x": 25.295415000000002,
                "y": 101.96831999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err17",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 103.93677
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e33",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B5"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e33"
              ],
              "globalIndex": "err17",
              "pos": {
                "x": 25.295415000000002,
                "y": 103.93677
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err18",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 105.90477000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e32",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A8"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e32"
              ],
              "globalIndex": "err18",
              "pos": {
                "x": 25.295415000000002,
                "y": 105.90477000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err19",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 107.87377000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e31",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B6"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e31"
              ],
              "globalIndex": "err19",
              "pos": {
                "x": 25.295415000000002,
                "y": 107.87377000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err20",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 109.84177
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e30",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A7"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e30"
              ],
              "globalIndex": "err20",
              "pos": {
                "x": 25.295415000000002,
                "y": 109.84177
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err21",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 111.81076999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e29",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A6"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e29"
              ],
              "globalIndex": "err21",
              "pos": {
                "x": 25.295415000000002,
                "y": 111.81076999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err22",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 113.77877000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e28",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B7"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e28"
              ],
              "globalIndex": "err22",
              "pos": {
                "x": 25.295415000000002,
                "y": 113.77877000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err23",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 115.74776999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e27",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_A5"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e27"
              ],
              "globalIndex": "err23",
              "pos": {
                "x": 25.295415000000002,
                "y": 115.74776999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error in the same footprint",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e3e62"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} in the same footprint distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "7.9mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err24",
                  "position": {
                    "x": 25.295415000000002,
                    "y": 117.71577
                  },
                  "name": "copperThickness1oz",
                  "obj1": "35d4e6b6b1d311c5e62",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e26",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0.7875499999999889,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": true,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e3e62",
                  "obj2Suffix": ": U1_B8"
                }
              },
              "objs": [
                "35d4e6b6b1d311c5e62",
                "35d4e6b6b1d311c5e26"
              ],
              "globalIndex": "err24",
              "pos": {
                "x": 25.295415000000002,
                "y": 117.71577
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error in the same footprint|_|Board Outline to SMD Pad"
            }
          ],
          "count": 12,
          "title": [
            "Board Outline",
            "to",
            "SMD Pad",
            "(12)"
          ],
          "visible": true
        }
      ],
      "visible": true,
      "count": 12,
      "title": [
        "Clearance Error in the same footprint",
        "(12)"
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
                "err25"
              ],
              "explanation": {
                "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                "param": {}
              },
              "globalIndex": "err25",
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
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\board_step_initial\\case01_work_board.step",
  "board_step_bytes": 7400044,
  "native_shell_step_files": [],
  "native_shell_stl_files": []
}
```

## board_step_initial

<REPO_ROOT>\tests\cases\case01_sunken_typec\outputs\board_step_initial\case01_work_board.step

## collision_check_initial

```json
{
  "ok_zero_collision": false,
  "substrate_collision_count": 1,
  "shell_collision_count": 0,
  "total_interference_volume_mm3": 93.604,
  "substrate_collisions": [
    {
      "type": "SUBSTRATE_FRAGMENT_HAZARD",
      "designator": "U1",
      "intersection_volume_mm3": 93.604,
      "z_sunken_depth_mm": 1.6,
      "comp_bbox_mm": {
        "min_x": 0.013,
        "min_y": 23.393,
        "min_z": 0.0,
        "max_x": 6.312,
        "max_y": 34.117,
        "max_z": 1.6
      },
      "recommended_notch": {
        "edge": "left",
        "center_mm": 28.755,
        "span_mm": 10.724,
        "depth_mm": 6.299,
        "clearance_mm": 0.3
      }
    }
  ],
  "shell_collisions": [],
  "components_3d": {
    "U1": {
      "bbox": {
        "min_x": -0.175,
        "min_y": 22.225,
        "min_z": 0.0,
        "max_x": 7.027,
        "max_y": 34.117,
        "max_z": 3.97
      },
      "volume_mm3": 191.664,
      "solid_count": 3
    },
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
    }
  },
  "ok": true
}
```

## substrate_collisions_initial

| type | designator | intersection_volume_mm3 | z_sunken_depth_mm | comp_bbox_mm | recommended_notch |
| --- | --- | --- | --- | --- | --- |
| SUBSTRATE_FRAGMENT_HAZARD | U1 | 93.604 | 1.6 | {'min_x': 0.013, 'min_y': 23.393, 'min_z': 0.0, 'max_x': 6.312, 'max_y': 34.117, 'max_z': 1.6} | {'edge': 'left', 'center_mm': 28.755, 'span_mm': 10.724, 'depth_mm': 6.299, 'clearance_mm': 0.3} |

## substrate_collision_count_before

1

## board_outline_mm

```json
[
  [
    0.0,
    0.0
  ],
  [
    50.8,
    0.0
  ],
  [
    50.8,
    38.1
  ],
  [
    0.0,
    38.1
  ],
  [
    0.0,
    0.0
  ]
]
```

## shell_outline_source

未挖槽前的原始板框轮廓

## shell_outline_point_count

5

## notch_save

```json
{
  "ok": true,
  "path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\work_project\\pcb\\PCB1.epcb2"
}
```

## client_drc_after_notch

```json
{
  "ok": true,
  "invoke_error": null,
  "drc_passed": false,
  "drc_error_count": 2,
  "drc_details": [
    {
      "name": "Clearance Error",
      "list": [
        {
          "name": "Board Outline to SMD Pad",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A1B12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err18",
                  "position": {
                    "x": 25.78346,
                    "y": 124.01532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e37",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A1B12"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e37"
              ],
              "globalIndex": "err18",
              "pos": {
                "x": 25.78346,
                "y": 124.01532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A4B9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err19",
                  "position": {
                    "x": 25.78346,
                    "y": 120.86532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e36",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A4B9"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e36"
              ],
              "globalIndex": "err19",
              "pos": {
                "x": 25.78346,
                "y": 120.86532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B1A12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err20",
                  "position": {
                    "x": 25.78346,
                    "y": 98.81832
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e35",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B1A12"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e35"
              ],
              "globalIndex": "err20",
              "pos": {
                "x": 25.78346,
                "y": 98.81832
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B4A9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err21",
                  "position": {
                    "x": 25.78346,
                    "y": 101.96831999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e34",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B4A9"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e34"
              ],
              "globalIndex": "err21",
              "pos": {
                "x": 25.78346,
                "y": 101.96831999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err22",
                  "position": {
                    "x": 25.78346,
                    "y": 103.93677
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e33",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B5"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e33"
              ],
              "globalIndex": "err22",
              "pos": {
                "x": 25.78346,
                "y": 103.93677
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err23",
                  "position": {
                    "x": 25.78346,
                    "y": 105.90477000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e32",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A8"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e32"
              ],
              "globalIndex": "err23",
              "pos": {
                "x": 25.78346,
                "y": 105.90477000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err24",
                  "position": {
                    "x": 25.78346,
                    "y": 107.87377000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e31",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B6"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e31"
              ],
              "globalIndex": "err24",
              "pos": {
                "x": 25.78346,
                "y": 107.87377000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err25",
                  "position": {
                    "x": 25.78346,
                    "y": 109.84177
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e30",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A7"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e30"
              ],
              "globalIndex": "err25",
              "pos": {
                "x": 25.78346,
                "y": 109.84177
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err26",
                  "position": {
                    "x": 25.78346,
                    "y": 111.81076999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e29",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A6"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e29"
              ],
              "globalIndex": "err26",
              "pos": {
                "x": 25.78346,
                "y": 111.81076999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err27",
                  "position": {
                    "x": 25.78346,
                    "y": 113.77877000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e28",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B7"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e28"
              ],
              "globalIndex": "err27",
              "pos": {
                "x": 25.78346,
                "y": 113.77877000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err28",
                  "position": {
                    "x": 25.78346,
                    "y": 115.74776999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e27",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A5"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e27"
              ],
              "globalIndex": "err28",
              "pos": {
                "x": 25.78346,
                "y": 115.74776999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err29",
                  "position": {
                    "x": 25.78346,
                    "y": 117.71577
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e26",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B8"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e26"
              ],
              "globalIndex": "err29",
              "pos": {
                "x": 25.78346,
                "y": 117.71577
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            }
          ],
          "count": 12,
          "title": [
            "Board Outline",
            "to",
            "SMD Pad",
            "(12)"
          ],
          "visible": true
        },
        {
          "name": "Board Outline to TH Pad",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_20"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "10.4mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err30",
                  "position": {
                    "x": 5.216340000000002,
                    "y": 90.59644500000002
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e58",
                  "obj2Type": "TH Pad",
                  "minDistance": 1.035449999999983,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_20"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e58"
              ],
              "globalIndex": "err30",
              "pos": {
                "x": 5.216340000000002,
                "y": 90.59644500000002
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_18"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "10.4mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err31",
                  "position": {
                    "x": 21.751739999999998,
                    "y": 90.596445
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e60",
                  "obj2Type": "TH Pad",
                  "minDistance": 1.0354499999999973,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_18"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e60"
              ],
              "globalIndex": "err31",
              "pos": {
                "x": 21.751739999999998,
                "y": 90.596445
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_17"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err32",
                  "position": {
                    "x": 25.78346,
                    "y": 132.36222
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e61",
                  "obj2Type": "TH Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_17"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e61"
              ],
              "globalIndex": "err32",
              "pos": {
                "x": 25.78346,
                "y": 132.36222
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_19"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "9.7mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err34",
                  "position": {
                    "x": 5.216340000000002,
                    "y": 134.816935
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e59",
                  "obj2Type": "TH Pad",
                  "minDistance": 0.9724300000000028,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_19"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e59"
              ],
              "globalIndex": "err34",
              "pos": {
                "x": 5.216340000000002,
                "y": 134.816935
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            }
          ],
          "count": 4,
          "title": [
            "Board Outline",
            "to",
            "TH Pad",
            "(4)"
          ],
          "visible": true
        },
        {
          "name": "Board Outline to Hole",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to Hole",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "Hole",
                "suffix": ": U1_17"
              },
              "layer": "Multi-Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 6.9mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err33",
                  "position": {
                    "x": 25.78346,
                    "y": 132.36132
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e61",
                  "obj2Type": "Hole",
                  "minDistance": 0,
                  "clearance": 0.6929000000000001,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    12
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_17"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e61"
              ],
              "globalIndex": "err33",
              "pos": {
                "x": 25.78346,
                "y": 132.36132
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to Hole"
            }
          ],
          "count": 1,
          "title": [
            "Board Outline",
            "to",
            "Hole",
            "(1)"
          ],
          "visible": true
        }
      ],
      "visible": true,
      "count": 17,
      "title": [
        "Clearance Error",
        "(17)"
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
                "err35"
              ],
              "explanation": {
                "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                "param": {}
              },
              "globalIndex": "err35",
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
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\board_step_after_notch\\case01_work_board.step",
  "board_step_bytes": 7355739,
  "native_shell_step_files": [],
  "native_shell_stl_files": []
}
```

## collision_check_after_notch

```json
{
  "ok_zero_collision": true,
  "substrate_collision_count": 0,
  "shell_collision_count": 0,
  "total_interference_volume_mm3": 0,
  "substrate_collisions": [],
  "shell_collisions": [],
  "components_3d": {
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
    },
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
    "U1": {
      "bbox": {
        "min_x": -0.175,
        "min_y": 22.225,
        "min_z": 0.8,
        "max_x": 7.027,
        "max_y": 33.775,
        "max_z": 3.97
      },
      "volume_mm3": 98.06,
      "solid_count": 2
    }
  },
  "ok": true
}
```

## substrate_collision_count_after

0

## board_outline_after_mm

```json
[
  [
    0.0,
    0.0
  ],
  [
    50.8,
    0.0
  ],
  [
    50.8,
    38.1
  ],
  [
    0.0,
    38.1
  ],
  [
    0.0,
    34.367
  ],
  [
    6.549,
    34.367
  ],
  [
    6.549,
    23.143
  ],
  [
    0.0,
    23.143
  ],
  [
    0.0,
    0.0
  ]
]
```

## notches

| ok | designator | edge | center_mm | span_mm | depth_mm |
| --- | --- | --- | --- | --- | --- |
| True | U1 | left | 28.755 | 10.724 | 6.299 |

## components_3d

```json
{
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
  },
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
  "U1": {
    "bbox": {
      "min_x": -0.175,
      "min_y": 22.225,
      "min_z": 0.8,
      "max_x": 7.027,
      "max_y": 33.775,
      "max_z": 3.97
    },
    "volume_mm3": 98.06,
    "solid_count": 2
  }
}
```

## max_top_component_mm

15.9

## port_cutouts_source

自动检测贴边低矮接口

## port_cutouts_mm

| name | designator | edge | x_mm | y_mm | z_mm |
| --- | --- | --- | --- | --- | --- |
| port_USB1 | USB1 | left | 5.315 | 17.85 | 3.23 |
| port_U1 | U1 | left | 1.514 | 28.0 | 2.785 |

## native_enclosure

```json
{
  "shell_height_mm": 22.9,
  "bottom_height_mm": 5.0,
  "bosses": [
    {
      "x_mm": 5.5,
      "y_mm": 5.5,
      "outer_d_mm": 6.0,
      "inner_d_mm": 2.6,
      "height_mm": 5.0
    },
    {
      "x_mm": 45.3,
      "y_mm": 5.5,
      "outer_d_mm": 6.0,
      "inner_d_mm": 2.6,
      "height_mm": 5.0
    },
    {
      "x_mm": 5.5,
      "y_mm": 32.6,
      "outer_d_mm": 6.0,
      "inner_d_mm": 2.6,
      "height_mm": 5.0
    },
    {
      "x_mm": 45.3,
      "y_mm": 32.6,
      "outer_d_mm": 6.0,
      "inner_d_mm": 2.6,
      "height_mm": 5.0
    }
  ],
  "upsert": {
    "shell_id": "63b4a503ac6b4575",
    "boss_ids": [
      "2792d042911346c5",
      "d428464a1925425a",
      "c362f519de8c410e",
      "f17652c46ae44747"
    ],
    "slot_ids": [
      "242f673d95124bf9",
      "cfd667b5a4e24e63"
    ]
  },
  "save": {
    "ok": true,
    "path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\work_project\\pcb\\PCB1.epcb2"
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
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 812,
        "fileLine": 813,
        "offset": 228841,
        "type": "PREFERENCE",
        "id": "PREFERENCE"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 817,
        "fileLine": 818,
        "offset": 230812,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"DRC\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 818,
        "fileLine": 819,
        "offset": 230901,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PROHIBITEDREGION\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 819,
        "fileLine": 820,
        "offset": 231003,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"BOARDSHAPE\",0]"
      },
      {
        "severity": "error",
        "code": "SCHEMA_REQUIRED",
        "message": "缺少必填字段 \"display\"",
        "expected": "该字段必填（类型里没有 ? 或 | undefined）",
        "field": "display",
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 820,
        "fileLine": 821,
        "offset": 231099,
        "type": "PRIMITIVE",
        "id": "[\"PRIMITIVE\",\"PARTITION\",0]"
      },
      {
        "severity": "info",
        "code": "REF_UNVERIFIABLE",
        "message": "META.board=\"5f53f45834f65ec1\" 指向工程内另一份文档；本文件不含该文档，无法校验",
        "field": "board",
        "value": "5f53f45834f65ec1",
        "docIndex": 12,
        "docUuid": "6ce6060fddee8f57",
        "docType": "PCB",
        "recordIndex": 680,
        "fileLine": 681,
        "offset": 200568,
        "type": "META",
        "id": "META"
      }
    ],
    "ok": true
  },
  "client_export": {
    "ok": true,
    "invoke_error": null,
    "drc_passed": false,
    "drc_error_count": 2,
    "drc_details": [
      {
        "name": "Clearance Error",
        "list": [
          {
            "name": "Board Outline to SMD Pad",
            "list": [
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A1B12"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err18",
                    "position": {
                      "x": 25.78346,
                      "y": 124.01532
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e37",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A1B12"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e37"
                ],
                "globalIndex": "err18",
                "pos": {
                  "x": 25.78346,
                  "y": 124.01532
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A4B9"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err19",
                    "position": {
                      "x": 25.78346,
                      "y": 120.86532
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e36",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A4B9"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e36"
                ],
                "globalIndex": "err19",
                "pos": {
                  "x": 25.78346,
                  "y": 120.86532
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B1A12"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err20",
                    "position": {
                      "x": 25.78346,
                      "y": 98.81832
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e35",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B1A12"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e35"
                ],
                "globalIndex": "err20",
                "pos": {
                  "x": 25.78346,
                  "y": 98.81832
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B4A9"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err21",
                    "position": {
                      "x": 25.78346,
                      "y": 101.96831999999999
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e34",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B4A9"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e34"
                ],
                "globalIndex": "err21",
                "pos": {
                  "x": 25.78346,
                  "y": 101.96831999999999
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B5"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err22",
                    "position": {
                      "x": 25.78346,
                      "y": 103.93677
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e33",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B5"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e33"
                ],
                "globalIndex": "err22",
                "pos": {
                  "x": 25.78346,
                  "y": 103.93677
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A8"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err23",
                    "position": {
                      "x": 25.78346,
                      "y": 105.90477000000001
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e32",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A8"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e32"
                ],
                "globalIndex": "err23",
                "pos": {
                  "x": 25.78346,
                  "y": 105.90477000000001
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B6"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err24",
                    "position": {
                      "x": 25.78346,
                      "y": 107.87377000000001
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e31",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B6"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e31"
                ],
                "globalIndex": "err24",
                "pos": {
                  "x": 25.78346,
                  "y": 107.87377000000001
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A7"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err25",
                    "position": {
                      "x": 25.78346,
                      "y": 109.84177
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e30",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A7"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e30"
                ],
                "globalIndex": "err25",
                "pos": {
                  "x": 25.78346,
                  "y": 109.84177
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A6"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err26",
                    "position": {
                      "x": 25.78346,
                      "y": 111.81076999999999
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e29",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A6"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e29"
                ],
                "globalIndex": "err26",
                "pos": {
                  "x": 25.78346,
                  "y": 111.81076999999999
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B7"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err27",
                    "position": {
                      "x": 25.78346,
                      "y": 113.77877000000001
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e28",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B7"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e28"
                ],
                "globalIndex": "err27",
                "pos": {
                  "x": 25.78346,
                  "y": 113.77877000000001
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_A5"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err28",
                    "position": {
                      "x": 25.78346,
                      "y": 115.74776999999999
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e27",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_A5"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e27"
                ],
                "globalIndex": "err28",
                "pos": {
                  "x": 25.78346,
                  "y": 115.74776999999999
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to SMD Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "SMD Pad",
                  "suffix": ": U1_B8"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err29",
                    "position": {
                      "x": 25.78346,
                      "y": 117.71577
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e26",
                    "obj2Type": "SMD Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_B8"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e26"
                ],
                "globalIndex": "err29",
                "pos": {
                  "x": 25.78346,
                  "y": 117.71577
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
              }
            ],
            "count": 12,
            "title": [
              "Board Outline",
              "to",
              "SMD Pad",
              "(12)"
            ],
            "visible": true
          },
          {
            "name": "Board Outline to TH Pad",
            "list": [
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to TH Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "TH Pad",
                  "suffix": ": U1_20"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "10.4mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err30",
                    "position": {
                      "x": 5.216340000000002,
                      "y": 90.59644500000002
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e58",
                    "obj2Type": "TH Pad",
                    "minDistance": 1.035449999999983,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_20"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e58"
                ],
                "globalIndex": "err30",
                "pos": {
                  "x": 5.216340000000002,
                  "y": 90.59644500000002
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to TH Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "TH Pad",
                  "suffix": ": U1_18"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "10.4mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err31",
                    "position": {
                      "x": 21.751739999999998,
                      "y": 90.596445
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e60",
                    "obj2Type": "TH Pad",
                    "minDistance": 1.0354499999999973,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_18"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e60"
                ],
                "globalIndex": "err31",
                "pos": {
                  "x": 21.751739999999998,
                  "y": 90.596445
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to TH Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "TH Pad",
                  "suffix": ": U1_17"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err32",
                    "position": {
                      "x": 25.78346,
                      "y": 132.36222
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e61",
                    "obj2Type": "TH Pad",
                    "minDistance": 0,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_17"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e61"
                ],
                "globalIndex": "err32",
                "pos": {
                  "x": 25.78346,
                  "y": 132.36222
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
              },
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to TH Pad",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "TH Pad",
                  "suffix": ": U1_19"
                },
                "layer": "Top Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "9.7mil",
                    "shouldBe": ">= 11.8mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err34",
                    "position": {
                      "x": 5.216340000000002,
                      "y": 134.816935
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e59",
                    "obj2Type": "TH Pad",
                    "minDistance": 0.9724300000000028,
                    "clearance": 1.1800000000000002,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      1
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_19"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e59"
                ],
                "globalIndex": "err34",
                "pos": {
                  "x": 5.216340000000002,
                  "y": 134.816935
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
              }
            ],
            "count": 4,
            "title": [
              "Board Outline",
              "to",
              "TH Pad",
              "(4)"
            ],
            "visible": true
          },
          {
            "name": "Board Outline to Hole",
            "list": [
              {
                "visible": true,
                "errorType": "Clearance Error",
                "errorObjType": "Board Outline to Hole",
                "ruleName": "copperThickness1oz",
                "ruleTypeName": "Safe Spacing",
                "obj1": {
                  "typeName": "Board Outline",
                  "suffix": ": e0"
                },
                "obj2": {
                  "typeName": "Hole",
                  "suffix": ": U1_17"
                },
                "layer": "Multi-Layer",
                "explanation": {
                  "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                  "param": {
                    "minDistance": "0mil",
                    "shouldBe": ">= 6.9mil",
                    "obj1": "Object 1",
                    "obj2": "object 2",
                    "type": "ClearanceError"
                  },
                  "errData": {
                    "globalIndex": "err33",
                    "position": {
                      "x": 25.78346,
                      "y": 132.36132
                    },
                    "name": "copperThickness1oz",
                    "obj1": "f33066a8f01640c9",
                    "obj1Type": "Board Outline",
                    "obj2": "35d4e6b6b1d311c5e61",
                    "obj2Type": "Hole",
                    "minDistance": 0,
                    "clearance": 0.6929000000000001,
                    "errorType": "Safe Spacing",
                    "isInSameComponent": false,
                    "layerIds": [
                      12
                    ],
                    "obj1Suffix": ": e0",
                    "obj2Suffix": ": U1_17"
                  }
                },
                "objs": [
                  "f33066a8f01640c9",
                  "35d4e6b6b1d311c5e61"
                ],
                "globalIndex": "err33",
                "pos": {
                  "x": 25.78346,
                  "y": 132.36132
                },
                "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to Hole"
              }
            ],
            "count": 1,
            "title": [
              "Board Outline",
              "to",
              "Hole",
              "(1)"
            ],
            "visible": true
          }
        ],
        "visible": true,
        "count": 17,
        "title": [
          "Clearance Error",
          "(17)"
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
                  "err35"
                ],
                "explanation": {
                  "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                  "param": {}
                },
                "globalIndex": "err35",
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
    "board_step_path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\board_step_native\\board.step",
    "board_step_bytes": 7355693,
    "native_shell_step_files": [
      "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_step\\3DShell_shell_step_T.step",
      "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_step\\3DShell_shell_step_B.step"
    ],
    "native_shell_stl_files": [
      "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_stl\\3DShell_shell_stl_T.stl",
      "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_stl\\3DShell_shell_stl_B.stl"
    ]
  },
  "native_shell_step_dir": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_step",
  "native_shell_stl_dir": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\native_shell_stl"
}
```

## industrial_enclosure

```json
{
  "out_dir": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d",
  "bottom_step": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_bottom.step",
  "top_step": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_top.step",
  "assembly_step": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_assembly.step",
  "bottom_stl": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_bottom.stl",
  "top_stl": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\industrial_b3d\\enclosure_top.stl",
  "bottom_volume_mm3": 7749.888,
  "top_volume_mm3": 10560.327,
  "assembly_volume_mm3": 18310.216,
  "interference_mm3": 0.0,
  "z_split_mm": 2.8,
  "z_top_inner_mm": 18.5,
  "z_top_outer_mm": 20.5,
  "bbox_mm": {
    "min": [
      -2.4,
      -2.4,
      -5.0
    ],
    "max": [
      53.2,
      40.5,
      20.5
    ]
  },
  "ok": true
}
```

## industrial_assembly_step

<REPO_ROOT>\tests\cases\case01_sunken_typec\outputs\industrial_b3d\enclosure_assembly.step

## client_drc_final

```json
{
  "ok": true,
  "invoke_error": null,
  "drc_passed": false,
  "drc_error_count": 2,
  "drc_details": [
    {
      "name": "Clearance Error",
      "list": [
        {
          "name": "Board Outline to SMD Pad",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A1B12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err18",
                  "position": {
                    "x": 25.78346,
                    "y": 124.01532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e37",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A1B12"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e37"
              ],
              "globalIndex": "err18",
              "pos": {
                "x": 25.78346,
                "y": 124.01532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A4B9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err19",
                  "position": {
                    "x": 25.78346,
                    "y": 120.86532
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e36",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A4B9"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e36"
              ],
              "globalIndex": "err19",
              "pos": {
                "x": 25.78346,
                "y": 120.86532
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B1A12"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err20",
                  "position": {
                    "x": 25.78346,
                    "y": 98.81832
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e35",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B1A12"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e35"
              ],
              "globalIndex": "err20",
              "pos": {
                "x": 25.78346,
                "y": 98.81832
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B4A9"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err21",
                  "position": {
                    "x": 25.78346,
                    "y": 101.96831999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e34",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B4A9"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e34"
              ],
              "globalIndex": "err21",
              "pos": {
                "x": 25.78346,
                "y": 101.96831999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err22",
                  "position": {
                    "x": 25.78346,
                    "y": 103.93677
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e33",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B5"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e33"
              ],
              "globalIndex": "err22",
              "pos": {
                "x": 25.78346,
                "y": 103.93677
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err23",
                  "position": {
                    "x": 25.78346,
                    "y": 105.90477000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e32",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A8"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e32"
              ],
              "globalIndex": "err23",
              "pos": {
                "x": 25.78346,
                "y": 105.90477000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err24",
                  "position": {
                    "x": 25.78346,
                    "y": 107.87377000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e31",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B6"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e31"
              ],
              "globalIndex": "err24",
              "pos": {
                "x": 25.78346,
                "y": 107.87377000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err25",
                  "position": {
                    "x": 25.78346,
                    "y": 109.84177
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e30",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A7"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e30"
              ],
              "globalIndex": "err25",
              "pos": {
                "x": 25.78346,
                "y": 109.84177
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A6"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err26",
                  "position": {
                    "x": 25.78346,
                    "y": 111.81076999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e29",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A6"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e29"
              ],
              "globalIndex": "err26",
              "pos": {
                "x": 25.78346,
                "y": 111.81076999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B7"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err27",
                  "position": {
                    "x": 25.78346,
                    "y": 113.77877000000001
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e28",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B7"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e28"
              ],
              "globalIndex": "err27",
              "pos": {
                "x": 25.78346,
                "y": 113.77877000000001
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_A5"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err28",
                  "position": {
                    "x": 25.78346,
                    "y": 115.74776999999999
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e27",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_A5"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e27"
              ],
              "globalIndex": "err28",
              "pos": {
                "x": 25.78346,
                "y": 115.74776999999999
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to SMD Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "SMD Pad",
                "suffix": ": U1_B8"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err29",
                  "position": {
                    "x": 25.78346,
                    "y": 117.71577
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e26",
                  "obj2Type": "SMD Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_B8"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e26"
              ],
              "globalIndex": "err29",
              "pos": {
                "x": 25.78346,
                "y": 117.71577
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to SMD Pad"
            }
          ],
          "count": 12,
          "title": [
            "Board Outline",
            "to",
            "SMD Pad",
            "(12)"
          ],
          "visible": true
        },
        {
          "name": "Board Outline to TH Pad",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_20"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "10.4mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err30",
                  "position": {
                    "x": 5.216340000000002,
                    "y": 90.59644500000002
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e58",
                  "obj2Type": "TH Pad",
                  "minDistance": 1.035449999999983,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_20"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e58"
              ],
              "globalIndex": "err30",
              "pos": {
                "x": 5.216340000000002,
                "y": 90.59644500000002
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_18"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "10.4mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err31",
                  "position": {
                    "x": 21.751739999999998,
                    "y": 90.596445
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e60",
                  "obj2Type": "TH Pad",
                  "minDistance": 1.0354499999999973,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_18"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e60"
              ],
              "globalIndex": "err31",
              "pos": {
                "x": 21.751739999999998,
                "y": 90.596445
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_17"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err32",
                  "position": {
                    "x": 25.78346,
                    "y": 132.36222
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e61",
                  "obj2Type": "TH Pad",
                  "minDistance": 0,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_17"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e61"
              ],
              "globalIndex": "err32",
              "pos": {
                "x": 25.78346,
                "y": 132.36222
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            },
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to TH Pad",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "TH Pad",
                "suffix": ": U1_19"
              },
              "layer": "Top Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "9.7mil",
                  "shouldBe": ">= 11.8mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err34",
                  "position": {
                    "x": 5.216340000000002,
                    "y": 134.816935
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e59",
                  "obj2Type": "TH Pad",
                  "minDistance": 0.9724300000000028,
                  "clearance": 1.1800000000000002,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    1
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_19"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e59"
              ],
              "globalIndex": "err34",
              "pos": {
                "x": 5.216340000000002,
                "y": 134.816935
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to TH Pad"
            }
          ],
          "count": 4,
          "title": [
            "Board Outline",
            "to",
            "TH Pad",
            "(4)"
          ],
          "visible": true
        },
        {
          "name": "Board Outline to Hole",
          "list": [
            {
              "visible": true,
              "errorType": "Clearance Error",
              "errorObjType": "Board Outline to Hole",
              "ruleName": "copperThickness1oz",
              "ruleTypeName": "Safe Spacing",
              "obj1": {
                "typeName": "Board Outline",
                "suffix": ": e0"
              },
              "obj2": {
                "typeName": "Hole",
                "suffix": ": U1_17"
              },
              "layer": "Multi-Layer",
              "explanation": {
                "str": "{obj1} to {obj2} distance is {minDistance}, should be {shouldBe}",
                "param": {
                  "minDistance": "0mil",
                  "shouldBe": ">= 6.9mil",
                  "obj1": "Object 1",
                  "obj2": "object 2",
                  "type": "ClearanceError"
                },
                "errData": {
                  "globalIndex": "err33",
                  "position": {
                    "x": 25.78346,
                    "y": 132.36132
                  },
                  "name": "copperThickness1oz",
                  "obj1": "f33066a8f01640c9",
                  "obj1Type": "Board Outline",
                  "obj2": "35d4e6b6b1d311c5e61",
                  "obj2Type": "Hole",
                  "minDistance": 0,
                  "clearance": 0.6929000000000001,
                  "errorType": "Safe Spacing",
                  "isInSameComponent": false,
                  "layerIds": [
                    12
                  ],
                  "obj1Suffix": ": e0",
                  "obj2Suffix": ": U1_17"
                }
              },
              "objs": [
                "f33066a8f01640c9",
                "35d4e6b6b1d311c5e61"
              ],
              "globalIndex": "err33",
              "pos": {
                "x": 25.78346,
                "y": 132.36132
              },
              "parentId": "DRCTab|_|Errors|_|Clearance Error|_|Board Outline to Hole"
            }
          ],
          "count": 1,
          "title": [
            "Board Outline",
            "to",
            "Hole",
            "(1)"
          ],
          "visible": true
        }
      ],
      "visible": true,
      "count": 17,
      "title": [
        "Clearance Error",
        "(17)"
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
                "err35"
              ],
              "explanation": {
                "str": "PCB and schematic netlist does not match. You can click on the rule name \"Import Changes\" to view the difference.",
                "param": {}
              },
              "globalIndex": "err35",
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
  "board_step_path": "<REPO_ROOT>\\tests\\cases\\case01_sunken_typec\\outputs\\board_step_final\\case01_work_board.step",
  "board_step_bytes": 7355693,
  "native_shell_step_files": [],
  "native_shell_stl_files": []
}
```

## final_board_step

<REPO_ROOT>\tests\cases\case01_sunken_typec\outputs\board_step_final\case01_work_board.step

## final_interference_check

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
    },
    "U1": {
      "bbox": {
        "min_x": -0.175,
        "min_y": 22.225,
        "min_z": 0.8,
        "max_x": 7.027,
        "max_y": 33.775,
        "max_z": 3.97
      },
      "volume_mm3": 98.06,
      "solid_count": 2
    }
  },
  "ok": true
}
```

## final_collision_volume_mm3

0.0

## final_shell_collision_count

0

## final_substrate_collision_count

0

## final_verified_zero

True

## summary

基板干涉 1 → 0；净高 15.9 mm；最终干涉体积 0.0 mm³（通过）
