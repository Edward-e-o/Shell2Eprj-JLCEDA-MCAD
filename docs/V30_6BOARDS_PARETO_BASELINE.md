# Shell2Eprj v3.0：6 块公开开源真板全量机电热 Pareto 基线报告

- **实测规模**：**6 块公开开源 PCB，累计 813 颗器件**（全量 `build123d` 真 B-Rep：`已实测生成 STEP/STL/3MF`，总耗时 `57.47 s`）
- **工程口径声明**：热指标采用 WP9 一维集总热阻网络与经验关联式估算（非三维 CFD 流动仿真）；考虑实际接触热阻离散、局部绕流与铜箔分布差异，保守预留温升 `±25%`（最低 `±2.0°C`）工程误差带；5000 件单价中塑料方案为转注塑摊销，CNC Al6061 保持金属批价，所有参数出处与 `ASSUMED` 外置项见 `docs/SOURCES.md` 与 `config/*_override.json`。
- **硬约束门禁**：凡壳壁最高温 `≥` 材料 HDT 者自动判为不可行解移出 Pareto 前沿。

## 一、6 块公开开源板基线 Pareto 实测总表（25°C 环境）

| 开源板（器件数 / 层数） | 估算功耗 | S1 SLA 结温 (±25%温升) | S2 PA12 烟囱结温 / 5k转注塑 | S3 CNC铝+TIM 结温 / SF / 5k金属 | 可行 Pareto 前沿 | 超 HDT 不可行解 | 回执字节 | 3D 报告 |
|---|---:|---:|---:|---:|---|---|---:|---|
| **YHorizon-JM 圆形机器人 (126 件)** (4L) | 6.06 W | 201.3±44.1°C (超HDT) | 180.7±38.9°C / ¥3.12 | 91.5±16.6°C / SF=13.3 / ¥100.9 | **S2, S3** | S1, S4 | 1893 B | [3D HTML](../tests/cases/v30_6board_baseline/01_YHorizon-JM/01_baseline/YHorizon-JM_pareto_3d_report.html) |
| **rhodesepass 开源硬件 (147 件)** (4L) | 4.35 W | 120.0±23.8°C | 113.1±22.0°C / ¥3.69 | 64.6±9.9°C / SF=11.5 / ¥135.1 | **S1, S2, S3** | S4 | 1906 B | [3D HTML](../tests/cases/v30_6board_baseline/02_rhodesepass/01_baseline/白银明日方舟电子通行证-你的开源舟学播放器与开发平台_pareto_3d_report.html) |
| **YUAXI 四路 PWM 风扇控制 (64 件)** (2L) | 5.16 W | 159.3±33.6°C (超HDT) | 145.8±30.2°C / ¥3.16 | 103.2±19.6°C / SF=12.7 / ¥101.0 | **S2, S3** | S1, S4 | 1916 B | [3D HTML](../tests/cases/v30_6board_baseline/03_YUAXI/01_baseline/esp32_4路pwm调速模块_pareto_3d_report.html) |
| **STM32 飞控 36×36 (86 件)** (4L) | 2.61 W | 154.2±32.3°C (超HDT) | 137.1±28.0°C / ¥2.85 | 75.2±12.6°C / SF=14.4 / ¥82.4 | **S2, S3** | S1, S4 | 1795 B | [3D HTML](../tests/cases/v30_6board_baseline/04_STM32_FC/01_baseline/PrashantHalai-212__Flight_Controller_eprj3_pareto_3d_report.html) |
| **BLDC 无刷电调 (131 件)** (4L) | 18.19 W | 391.8±91.7°C (超HDT) | 352.8±81.9°C / ¥2.93 | 186.4±40.4°C / SF=13.7 / ¥87.0 | **S3** | S1, S2, S4 | 1872 B | [3D HTML](../tests/cases/v30_6board_baseline/05_BLDC_ESC/01_baseline/esc_v1_pareto_3d_report.html) |
| **Aurora 6 层高密主板 (259 件)** (6L) | 8.83 W | 114.4±22.3°C (超HDT) | 110.1±21.3°C / ¥5.72 | 66.5±10.4°C / SF=10.1 / ¥304.0 | **S2, S3** | S1, S4 | 1900 B | [3D HTML](../tests/cases/v30_6board_baseline/06_Aurora_6Layer/01_baseline/auroraos-all_pareto_3d_report.html) |

## 二、6 块板动态约束切换实测摘要（缩体 -20% / 功耗 ×2 / 接口重排）

| 开源板 | S2 体积基线 → 缩体-20% (cm³) | S3 结温基线 → 功耗×2 (°C) | 接口重排 S1 滑块数 → S4 分型对齐滑块数 |
|---|---:|---:|---:|
| **01_YHorizon-JM** | 40.13 → 32.11 | 91.5±16.6 → 143.8±29.7 | 2 → 2 |
| **02_rhodesepass** | 98.92 → 93.33 | 64.6±9.9 → 98.1±18.3 | 2 → 2 |
| **03_YUAXI** | 53.90 → 50.79 | 103.2±19.6 → 167.0±35.5 | 2 → 2 |
| **04_STM32_FC** | 27.85 → 26.20 | 75.2±12.6 → 116.8±23.0 | 2 → 2 |
| **05_BLDC_ESC** | 34.66 → 32.62 | 186.4±40.4 → 299.0±68.5 | 2 → 2 |
| **06_Aurora_6Layer** | 91.66 → 86.41 | 66.5±10.4 → 101.3±19.1 | 2 → 2 |
