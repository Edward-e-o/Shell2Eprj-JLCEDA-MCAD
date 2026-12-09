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
