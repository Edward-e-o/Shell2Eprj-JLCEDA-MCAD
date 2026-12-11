# 第三方开源真实板无壳出厂门禁实测基准（5 块 GitHub 公开嘉立创工程）

> 实测日期：2026-12-11 · 实测环境：Windows + 嘉立创 EDA 专业版 `v4.1.126` + `build123d` · 命令：`python -m shell2eprj.cli gate-check --project <board.epro2>`
> 合规声明：本仓库**不搬运或再分发**第三方 `.epro2` 原工程文件，仅保留对公开仓库实测后的统计结论、复现命令与原作者/协议署名；任何人均可从原仓库下载 `.epro2` 后用同一命令原样复现。

## 一、5 块真实开源板批量门禁总表

| # | 开源仓库（原作者） | Stars | 协议 | 器件数 | 3D 模型覆盖率 | 未覆盖器件 | 实测干涉体积 (mm³) | 门禁结论 | 单板耗时 |
|---|---|---:|---|---:|---:|---:|---:|---|---:|
| 1 | [YHorizon-Robot/YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM) | 442 | Open Source (GitHub) | 126 | 90.5% | 12 | 0.0 | `FAIL_INCOMPLETE_COVERAGE` | 112.2s |
| 2 | [rhodesepass/hardware](https://github.com/rhodesepass/hardware) | 252 | CERN-OHL-P-2.0 | 147 | 24.5% | 111 | 101.551 | `FAIL_INCOMPLETE_COVERAGE` | 89.6s |
| 3 | [YUAXI/HomeAssistant-PWM-Fan-Controlx4](https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4) | 59 | MIT | 64 | 0.0% | 64 | 0.0 | `FAIL_INCOMPLETE_COVERAGE` | 72.8s |
| 4 | [Prateek-elec/single-channel-bldc-esc](https://github.com/Prateek-elec/single-channel-bldc-esc) | 0 | MIT | 131 | 84.7% | 18 | 0.0 | `FAIL_INCOMPLETE_COVERAGE` | 30.5s |
| 5 | [PrashantHalai-212/STM32-FLIGHT-CONTROLLER](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER) | 0 | MIT | 86 | 84.9% | 12 | 0.0 | `FAIL_INCOMPLETE_COVERAGE` | 28.5s |

- **总计核验真实第三方器件**：**554 颗**（5 块不同架构真实开源硬件工程，全部无外部外壳 STEP、单文件直接跑通）。
- **核心工程发现**：
  1. **5/5 真实开源工程均存在 3D 模型盲区（覆盖率 24.5%–90.5%）**：若不做覆盖率红线校验，常规 3D 检查器极易误报“零干涉”；`Shell2Eprj` 全部触发 `<95%` 红线阻断并精准列出缺失/漏导位号（含 `rhodesepass/hardware` 中被 STEP 漏导出的 23 颗接插件/开关网格模型 `SW1/SW6/USB1/CARD1/J1/J2`）。
  2. **实板测试反哺核心引擎修复**：在跑这 5 块真实第三方板时，暴露并修复了稀疏弧线板框退化包络与嵌套冲突双重计数两项真实边界问题（commit `f869641`），证明本基准不仅用于展示，更是真实的回归门禁。

## 二、逐板实测明细与拦截原因

### 1. [YHorizon-Robot/YHorizon-JM](https://github.com/YHorizon-Robot/YHorizon-JM)（★442 · Open Source (GitHub)）
- 器件数：`126` · 3D 覆盖率：`90.5%` · 基板干涉：`0` 处 · 外壳干涉：`0` 处 · 总干涉体积：`0.0 mm³` · 耗时：`112.2s`
- 门禁拦截条目：
  - `COVERAGE_RATIO_BELOW_MIN`：3D 模型覆盖率 90.5% 低于红线 95.0%，不够格作为出厂依据。
  - `COVERAGE_INCOMPLETE`：仍有 12 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。
  - `COVERAGE_NO_MODEL`：12 颗器件 未绑定 3D 模型。
- 未覆盖位号样例：`TP6, TP4, TP5, TP7, TP9, TP11, TP14, LED2, TP3, TP12`

### 2. [rhodesepass/hardware](https://github.com/rhodesepass/hardware)（★252 · CERN-OHL-P-2.0）
- 器件数：`147` · 3D 覆盖率：`24.5%` · 基板干涉：`1` 处 · 外壳干涉：`0` 处 · 总干涉体积：`101.551 mm³` · 耗时：`89.6s`
- 门禁拦截条目：
  - `COVERAGE_RATIO_BELOW_MIN`：3D 模型覆盖率 24.5% 低于红线 95.0%，不够格作为出厂依据。
  - `COVERAGE_INCOMPLETE`：仍有 111 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。
  - `COVERAGE_NO_MODEL`：88 颗器件 未绑定 3D 模型。
  - `COVERAGE_MESH_DROPPED`：23 颗器件 声明了 3D/网格模型但 STEP 导出缺失。
  - `SUBSTRATE_INTERFERENCE`：基板干涉 1 处，干涉体积 101.551 mm3。
- 未覆盖位号样例：`MARK2, MARK3, TP2, TP3, MARK1, SW6, CARD1, SW1, J1, USB1`
- 干涉位号样例：`UNMATCHED_00`

### 3. [YUAXI/HomeAssistant-PWM-Fan-Controlx4](https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4)（★59 · MIT）
- 器件数：`64` · 3D 覆盖率：`0%` · 基板干涉：`0` 处 · 外壳干涉：`0` 处 · 总干涉体积：`0.0 mm³` · 耗时：`72.8s`
- 门禁拦截条目：
  - `COVERAGE_RATIO_BELOW_MIN`：3D 模型覆盖率 0.0% 低于红线 95.0%，不够格作为出厂依据。
  - `COVERAGE_INCOMPLETE`：仍有 64 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。
  - `COVERAGE_NO_MODEL`：64 颗器件 未绑定 3D 模型。
- 未覆盖位号样例：`U4, U5, C10, D1, D2, U3, SW1, SW2, C5, C7`

### 4. [Prateek-elec/single-channel-bldc-esc](https://github.com/Prateek-elec/single-channel-bldc-esc)（★0 · MIT）
- 器件数：`131` · 3D 覆盖率：`84.7%` · 基板干涉：`0` 处 · 外壳干涉：`0` 处 · 总干涉体积：`0.0 mm³` · 耗时：`30.5s`
- 板框包络自愈：检测到第三方稀疏弧线板框，自动切换为 `bbox_from_sparse_arc_outline` 保守包络。
- 门禁拦截条目：
  - `COVERAGE_RATIO_BELOW_MIN`：3D 模型覆盖率 84.7% 低于红线 95.0%，不够格作为出厂依据。
  - `COVERAGE_INCOMPLETE`：仍有 18 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。
  - `COVERAGE_NO_MODEL`：20 颗器件 未绑定 3D 模型。
- 未覆盖位号样例：`GND, +3.3V, DIO, CLK, TP5, PVDD, SHA, SHB, SHC, +10V`

### 5. [PrashantHalai-212/STM32-FLIGHT-CONTROLLER](https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER)（★0 · MIT）
- 器件数：`86` · 3D 覆盖率：`84.9%` · 基板干涉：`0` 处 · 外壳干涉：`0` 处 · 总干涉体积：`0.0 mm³` · 耗时：`28.5s`
- 板框包络自愈：检测到第三方稀疏弧线板框，自动切换为 `bbox_from_sparse_arc_outline` 保守包络。
- 门禁拦截条目：
  - `COVERAGE_RATIO_BELOW_MIN`：3D 模型覆盖率 84.9% 低于红线 95.0%，不够格作为出厂依据。
  - `COVERAGE_INCOMPLETE`：仍有 12 颗器件未纳入 3D 干涉判定，禁止宣称 0 干涉。
  - `COVERAGE_NO_MODEL`：13 颗器件 未绑定 3D 模型。
- 未覆盖位号样例：`CUR, GND, M1, M2, M3, M4, RX, VLI, RX1, TX1`

## 三、3 行命令自行复现任意一块开源板

```powershell
git clone https://github.com/Edward-e-o/Shell2Eprj-JLCEDA-MCAD.git
cd Shell2Eprj-JLCEDA-MCAD
python -m shell2eprj.cli gate-check --project <下载的开源板.epro2> --out-dir out_gate
```

#嘉立创EDA AI生态热身赛
