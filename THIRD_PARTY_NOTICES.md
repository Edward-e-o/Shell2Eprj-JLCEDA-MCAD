# 第三方开源参考与许可证声明（Third-Party Notices）

本项目（`Shell2Eprj`）为赛事期间全新独立编写的原创工程。在架构设计与部分参数化结构算法设计中，参考或借鉴了以下采用宽松开源许可证（MIT / Apache-2.0）的优秀开源项目，特此致谢并完整保留其版权与许可声明：

1. **`easyeda/easyeda-cli-skill`**（Apache-2.0 License）
   - 用途参考：跨平台嘉立创 EDA 专业版 / EasyEDA Pro 客户端安装探测与 CLI 会话生命周期安全规范。
   - 来源：`https://github.com/easyeda/easyeda-cli-skill`
2. **`easyeda/easyeda-eprj3-skill`**（MIT License, Copyright (c) 2026 easyeda-eprj3-skill contributors）
   - 用途参考：`.eprj3` / `.epcb2` 记录流分隔语法、确定性构建测试思路及“本地几何校验 vs 客户端 DRC 复验”两级证据分级报告范式。
   - 来源：`https://github.com/easyeda/easyeda-eprj3-skill`
3. **`x0pherl/b3dkit`**（MIT License, Copyright (c) 2024 Christopher Litsinger）
   - 用途参考：基于 `build123d` 的 3D 打印外壳悬臂卡扣（`click_fit`）、六边形蜂窝散热孔阵列（`hexwall`）及 3D 打印首层反倒角装配公差补偿（`antichamfer`）参数化设计思路。若后续源码直接移植其类或函数实现，将在对应模块头部完整附上原 MIT License 文本。
   - 来源：`https://github.com/x0pherl/b3dkit`

---

## 二、6 块公开开源 PCB 基准测试板许可证与元数据提取声明

仓内 `benchmarks/oss_boards_snapshots/` 仅存储用于离线可复现基准测试的**派生几何包络坐标、安装孔与接插件/热源元数据**（SHA-256 指向原始 `.epcb2` 校验锚点），**不含任何原始原理图、铜线走线、Gerber、BOM 或第三方 3D 模型资产**。各上游开源工程版权均归原作者所有，许可证清单如下：

| 基准编号 | 上游开源工程 | 上游许可证 | 原始 `.epcb2` SHA-256 前缀 |
| --- | --- | --- | --- |
| `01_YHorizon-JM` | `https://github.com/YHorizon-Robot/YHorizon-JM` | Repository Custom / `NOASSERTION`（仅提取几何元数据供基准评测） | `9bc6caff0733` |
| `02_rhodesepass` | `https://github.com/rhodesepass/hardware` | `CERN-OHL-P-2.0` | `1647ab69bf05` |
| `03_YUAXI` | `https://github.com/YUAXI/HomeAssistant-PWM-Fan-Controlx4` | `MIT` | `4ae5a9717dd6` |
| `04_STM32_FC` | `https://github.com/PrashantHalai-212/STM32-FLIGHT-CONTROLLER` | `MIT` | `e472359d865a` |
| `05_BLDC_ESC` | `https://github.com/Prateek-elec/single-channel-bldc-esc` | `MIT` | `403bd388d957` |
| `06_Aurora_6Layer` | `OSHWHub AuroraOS 6L Open-Source PCB` | OSHWHub Open-Source Hardware（仅提取几何元数据供基准评测） | `d9194612b89b` |
