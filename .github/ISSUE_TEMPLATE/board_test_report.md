---
name: 提交开源板实测与免费配壳申请
about: 外部工程师提交公开开源板的实测工程链接、工艺与 receipt.json 回执，或申请免费生成 3MF 外壳 + 螺丝 BOM
title: "[实测/配壳] <开源板名称> - <FDM/SLA/CNC>"
labels: ["board-test", "showcase"]
---

## 一、开源板基本信息

- 开源仓库 / 立创开源平台链接：
- 协议（MIT / CERN-OHL / CC-BY 等）：
- 器件数（约）与板型（矩形 / 圆形 / 异形）：
- 目标制造工艺：`fdm` / `sla` / `cnc`

## 二、本地复现结果（如已自行运行）

```bash
python -m shell2eprj.cli autopilot --eprj3 <your_board.eprj3> --process <fdm|sla|cnc>
```

请粘贴生成的 `<2KB` `receipt.json` 原文（如仅申请免费帮跑，可留空）：

```json
{
  "schema": "shell2eprj.receipt.v1",
  "status": "",
  "board": "",
  "process": "fdm",
  "elapsed_s": 0.0,
  "metrics": {
    "parts": 0,
    "shape": "",
    "ports_carved": 0,
    "clashes": 0,
    "vol_mm3": 0.0,
    "manifold_3mf": true
  },
  "blockers": []
}
```

## 三、需要我们补充/改进的内容（选填）

- [ ] 免费帮跑一套 3D 打印 3MF + 螺丝热熔螺母 BOM + 预览图
- [ ] 存在漏开窗或误拦截器件（请说明位号与封装名）
- [ ] 特殊结构需求（沉板、阶梯限高、特殊接口开窗等）

#嘉立创EDA AI生态热身赛
