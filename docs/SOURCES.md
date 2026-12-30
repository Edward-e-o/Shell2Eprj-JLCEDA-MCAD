# SOURCES.md — 机电热与制造报价工程参数出处与边界声明

> **核查日期**：2026-12-30  
> **核查方式**：通过网页版 Gemini 联网检索一手公开标准、官方材料技术文档与厂商公告；凡未在当次检索中直接命中确切页码、官方明文数值或最新费率者，一律标注 **「待核」**，严禁反推或编造。

---

## 1. JEDEC 电子器件典型热阻（$R_{\theta JC}$ / $R_{\theta JB}$）与使用边界

| 条目 | 核查结论 / 边界 | 原始出处与版本 | 链接 |
| :--- | :--- | :--- | :--- |
| **JEDEC JESD51-12** | 规范 JEDEC JESD51 系列热测试数据的报告与使用边界（2005 初版，2012-11-01 修订为 JESD51-12.01，28 页）。强调必须结合测试板（如 1s/2s2p）、环境条件与封装结构对比，不可脱离边界直接套用。 | JEDEC Solid State Technology Association — *Guidelines for Reporting and Using Electronic Package Thermal Information*（JESD51-12 / JESD51-12.01, 2012-11-01） | [GlobalSpec](https://standards.globalspec.com/std/1671005/jedec-jesd-51-12) / [Intertek Inform](https://www.intertekinform.com/en-gb/standards/jedec-jesd-51-12-01-2012-1137027_saig_jedec_jedec_2689999/) |
| **TI SPRA953** | 说明 $R_{\theta JA}$、$R_{\theta JC}$、$R_{\theta JB}$、$\Psi_{JT}$、$\Psi_{JB}$ 的定义与误用风险；仅 1s vs 2s2p 测试板差异即可带来约 50% 的 $R_{\theta JA}$ 波动；环境温度升高（0°C→100°C）因辐射项增强可使 $R_{\theta JA}$ 改善约 10%–20%。 | Texas Instruments — *Semiconductor and IC Package Thermal Metrics*（SPRA953C 2016-04 / SPRA953D rev. 2024-03） | [TI PDF](https://www.ti.com/lit/pdf/spra953) / [TI E2E](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/196/IC-Package-thermal-metrics_2800_1_2900_.pdf) |
| **SOT-223 / TO-252 (DPAK) / QFN / LQFP / SOIC 典型热阻范围** | **待核**（本次检索到的 JESD51-12 摘要与 SPRA953 摘录未逐一列出上述 5 种封装的官方典型 $R_{\theta JC}/R_{\theta JB}$ 区间；代码中封装缺省值仅作一维估算起点，需按具体料号 Datasheet 核实）。 | 待补各封装官方热阻汇总表或单颗 Datasheet | — |

---

## 2. 自然对流、浮力烟囱与扩展热阻公式出处

| 条目 | 核查结论 / 边界 | 原始出处与版本 | 链接 |
| :--- | :--- | :--- | :--- |
| **Churchill & Chu (1975) 自然对流关联式** | 覆盖宽 $Ra$ 范围的竖壁/水平圆柱关联式（如竖壁全区 $Nu_L = \{0.825 + 0.387 Ra_L^{1/6} / [1 + (0.492/Pr)^{9/16}]^{8/27}\}^2$；层流区 $Ra_L \lesssim 10^9$ 另有简化式）。 | Churchill & Chu (1975)；工程摘要见 Volupe / MOOSE 文档 | [Volupe](https://volupe.com/support/empirical-correlations-for-convective-heat-transfer-coefficients/) / [MOOSE](https://mooseframework.inl.gov/source/functormaterials/ChurchillChuHTCFunctorMaterial.html) |
| **水平热面朝上 $Nu_L = 0.54 Ra_L^{1/4}$ 与 $10^4 \le Ra_L \le 10^7$ 边界** | 工程关联式汇总确认加热板上表面 / 冷却板下表面层流区取 $Nu_L = 0.54 Ra_L^{1/4}$（$10^4 \le Ra_L \le 10^7$）；Incropera 原书具体版次与页码 **待核**。 | Incropera *Fundamentals of Heat and Mass Transfer*（引用汇总见 Volupe） | [Volupe](https://volupe.com/support/empirical-correlations-for-convective-heat-transfer-coefficients/) |
| **ASHRAE 热压烟囱流量公式与 $C_d$** | 烟囱/热压自然通风流量与有效开口面积、高度差及温差比相关；流量系数 $C_d$ 随开口几何变化（常见窗/百叶参考约 0.35–0.65，孔口文献常见 0.6–0.7）。$Q = C_d A_{\text{eff}} \sqrt{2 g \Delta z \Delta T / T_0}$ 的精确符号与章节点 **待核**。 | ASHRAE *Handbook — Fundamentals*（引用摘要见 PDH Online M253 / TradeCalculator） | [PDH Online](https://pdhonline.com/courses/m253/m253content.pdf) / [TradeCalculator](https://tradecalculator.co.uk/sustainability/natural-ventilation-calculator/) |
| **Song, Lee & Au (1994) / Lee, Song, Au & Moran (1995) 扩展热阻** | 1995 论文确切著录已核实：`Lee, Song, Au & Moran (1995)`, *Constriction/Spreading Resistance Model for Electronic Packaging*, Proc. 4th ASME/JSME Thermal Eng. Conf., pp. 199–206；1994 原文卷期与官方 DOI **待核**。 | Lee et al. (1995) ASME/JSME / Electronics Cooling (1998) 综述 | [Electronics Cooling](https://www.electronics-cooling.com/1998/01/calculating-spreading-resistance-in-heat-sinks/) / [ResearchGate](https://www.researchgate.net/publication/271985727_Study_on_the_Factors_Influencing_Spreading_Resistance_of_Heat_Sinks) |

---

## 3. BASF 悬臂卡扣（Snap-Fit）力学与材料许用应变 / HDT

| 条目 | 核查结论 / 边界 | 原始出处与版本 | 链接 |
| :--- | :--- | :--- | :--- |
| **BASF *Snap-Fit Design Manual* 弯曲应变公式** | 手册包含悬臂梁挠度-应变公式（第 III-3 节 / 约 Page 10 附近可见 $\varepsilon = 1.5 (t Y / L^2) Q$ 形式及放大因子 $Q$ 说明，第 IV-1 节 / Page 11 讨论壁面变形修正与 Table IV-1 许用应变）。逐页精确核对 **待核**。 | BASF — *Snap-Fit Design Manual*（公开 PDF 副本） | [ResearchGate PDF](https://www.researchgate.net/profile/Hothifa-Rojob/post/What-are-steps-and-formulae-with-derivations-preferably-required-to-design-a-cantilever-snap-fit/attachment/5b92cd2acfe4a76455f182fd/AS%3A668303727001611%401536347433968/download/Snap-Fit+Design+Manual.pdf) / [USPTO 附件](https://ptacts.uspto.gov/ptacts/public-informations/petitions/1473056/download-documents?artifactId=YyCcCfjbLdKWpwex-e9Hz60mdjsX219AswXRXtuxqxWqqBZWfEpDyrs) |
| **SLA 9600 光敏树脂（JLC3DP）** | 弯曲模量 `2600 MPa`（ASTM D790）；HDT @ 0.45 MPa 为 `59°C`；HDT @ 1.82 MPa 为 `53°C`；缺口冲击 `32 J/m`；吸水率 `0.55%`；硬度 `81D`。**许用/屈服应变 $\varepsilon_y$：待核**（代码中采用保守参数 `E=2350 MPa`、`HDT=58°C`）。 | JLC3DP — *9600 Resin - Photosensitive Resin*（更新于 2025-04-16） | [JLC3DP 9600 文档](https://jlc3dp.com/help/article/photosensitive-9600-resin) |
| **CNC 6061-T6 铝合金** | 弹性模量约 `68.3–69 GPa`（代码中取 `68900 MPa`），屈服强度约 `276 MPa`，抗拉强度约 `310 MPa`，断裂延伸率约 `17%`。**HDT (0.45 MPa) 与许用应变 $\varepsilon_y$：待核**（金属不以 HDT 标定，代码中 200°C 仅作高温报警门槛）。 | LessCAD / METHEUS 材料对比页 | [LessCAD](https://www.lesscad.com/materials/compare/aluminum-6061-t6-vs-plastic-pla) / [METHEUS](https://metheus.ai/features/design-guide/materials-quick) |
| **FDM PLA（含 Z 向各向异性折减）** | 参考样件（如 Ultimaker PLA XY 向）弹性模量约 `3.25 GPa`、屈服/抗拉约 `52.5 MPa`、HDT @ 0.455 MPa 约 `58.8°C`（代码中取保守 `E=2800 MPa`、`HDT=55°C`）；关于 FDM PLA 各向异性的公开期刊文献已锁定（MDPI *Polymers* 2021 / *Machines* 2023）。**统一 Z/XY 折减系数 `k_aniso=0.65` 与 $\varepsilon_y$ 标为 `ASSUMED`（可在 `config/materials_override.json` 覆盖）**。 | LessCAD 材料对比页 / MDPI 期刊文献 | [LessCAD](https://www.lesscad.com/materials/compare/aluminum-6061-t6-vs-plastic-pla) / DOI `10.3390/polym13193368` / DOI `10.3390/machines11121086` |
| **MJF / SLS PA12 尼龙** | **MJF 未填充 PA12 厂商规格表**：拉伸模量 `1700 MPa (XY) / 1800 MPa (Z)`、断裂伸长率 `20% (XY) / 15% (Z)`、**HDT @ 1.82 MPa = `95°C (XY) / 106°C (Z)`**、HDT @ 0.45 MPa = `175°C`；**SLS EOS PA 2200**：拉伸模量 `1700 MPa`、HDT @ 0.45 MPa = `157 / 145°C`（代码中 `E=1750 MPa` 与保守 `HDT=95°C` 对应 MJF PA12 @ 1.82 MPa 档）。注：HP 原厂直链与 JLC3DP PA12 专版 TDS 仍标「待核」，支持在 `config/materials_override.json` 自定义覆盖。 | HLH Rapid MJF PA12 Spec Sheet (2026-09) / Forge Labs EOS PA 2200 (2026-12) | [MJF PA12 Spec PDF](https://hlhrapid.com/wp-content/uploads/2026/09/MJF-PA12-Spec-Sheet.pdf) / [EOS PA 2200 汇总](https://forgelabs.com/3d-printing/materials/nylon-pa12) / [HP PA12 GB PDF](https://forerunner3d.com/wp-content/uploads/2024/09/HP-PA-12-Glass-beads-datasheet-2.0.pdf) |

---

## 4. Roark 平板中心集中载荷挠度公式出处

| 条目 | 核查结论 / 边界 | 原始出处与版本 | 链接 |
| :--- | :--- | :--- | :--- |
| **Roark 矩形薄板表格编号与挠度系数** | 确认 *Roark's Formulas for Stress and Strain* 第 11 章包含等厚直边平板公式表（Table 11.4，pp. 502–510 片段），但本次公开摘要未直接逐行核验「四边简支/固支中心集中载荷最大挠度系数 $\alpha$」。 | Young & Budynas — *Roark's Formulas for Stress and Strain*（Chapter 11, Table 11.4） | [Scribd Table 11.4](https://www.scribd.com/document/334686201/Tab-11-4-0) / [Scribd Ch.11](https://www.scribd.com/document/340593062/248898958-Roark-s-Formulas-for-Stress-and-Strain-507-525-11-pdf) |
| **小挠度适用条件 $\delta < t/2$** | 确认对应 Roark 第 8 版第 11 章 Flat Plates（含 Table 11.4）；精确原文页码 **待核**。 | Roark Ch. 11（参考索引 RoyMech） | [RoyMech Plates](https://www.roymech.co.uk/Useful_Tables/Mechanics/Plates.html) |

---

## 5. 嘉立创三维猴 / JLCPCB 3D 打印、CNC 与快速注塑开模费率口径（2025–2026）

> **口径声明**：`dfam_quote.py` 与 `pareto_coopt.py` 中的单件价格、注塑模具基础费与侧抽芯滑块增费（`+¥2200/向`）均属于**参数化参考估算模型**，用于多方案量级权衡与盈亏拐点对比，**不代表嘉立创/模具厂实时锁定报价**。

| 条目 | 核查结论 / 边界 | 原始出处与版本 | 链接 |
| :--- | :--- | :--- | :--- |
| **嘉立创三维猴 3D 打印历史起步价** | 历史公告记载树脂 `0.39 元/g` 起、尼龙 `2.2 元/g` 起（2021–2022 口径，**2025–2026 最新克重单价：待核**）。 | 嘉立创官方门户公告（2021-01-14 / 2022-07-01） | [嘉立创公告](https://www.jlc.com/portal/q7i23386.html) |
| **JLC3DP 3D 打印费率动态（2025–2026）** | 2025-12-25 发布 CNC 调价通知；2026-07-24 发布材料与后处理调价；第三方 2026 汇总显示 SLA 起步约 `\$0.30`、MJF PA12 起步约 `\$1.00`、WJP 全彩约 `\$5.00`。**完整克重单价表：待核**。 | JLC3DP 新闻公告 / 3DPrinting.com 2026 对比 | [JLC3DP 2026-07-24](https://jlc3dp.com/news/materials-finishing-pricing-update-july2026) / [3DPrinting.com](https://3dprinting.com/3d-printing-service/) |
| **JLCCNC / 嘉立创 CNC 6061 起订价** | 2026-05-08 发布 CNC 服务调价公告；**6061 铝合金起订价明文：待核**。 | JLCCNC 服务公告 | [JLCCNC 2026-05-08](https://jlccnc.com/news/price-adjustment-in-may-2026) |
| **快速铝模 / 小批量注塑模具基础费与侧抽芯滑块增费** | **待核**（本次检索未命中嘉立创/JLCPCB 公开的铝模基础费与侧抽芯滑块增费区间；代码中基础模费与 `+¥2200/滑块向` 为经验参数化参考）。 | 待核 | — |

---

## 6. 待核项与外置可配置参数清单（诚实透明）

> 凡下表未取得原厂直链或原书页码的条目，代码中均已在 `config/materials_override.json` 与 `config/pricing_override.json` 中显式标注 `"source": "ASSUMED"`，用户可直接填入本地实测数据或实时工厂报价覆盖默认值，并可通过 `calibrate.py` 执行 `±20%` 敏感性检验。

| 序号 | 待核条目 | 当前核查状态 | 建议补查或覆盖方式 |
| :--- | :--- | :--- | :--- |
| 1 | SOT-223 / TO-252 / QFN / LQFP / SOIC 典型热阻 | 缺 5 封装统一官方区间表 | 按具体料号 Datasheet 填入 `power_overrides_w` / 器件热阻 |
| 2 | 水平热面朝上 $Nu_L = 0.54 Ra_L^{1/4}$ 原书页码 | Volupe 工程汇总已核实式与 $10^4 \le Ra_L \le 10^7$ 边界，原书版次页码待核 | 核对 Incropera 对应版次章节页码 |
| 3 | ASHRAE 热压烟囱公式章节点 | PDH Online/TradeCalculator 摘要已核实，原手册章节点待核 | 核对 *ASHRAE Handbook — Fundamentals* 气流章节 |
| 4 | Song, Lee & Au (1994) 卷期/DOI | Lee et al. (1995) `pp. 199–206` 已核实，1994 原文 DOI 待核 | 补查 IEEE/ASME 原始 DOI |
| 5 | BASF 悬臂卡扣公式逐页页码 | 公开 PDF 副本已核实第 III-3 / IV-1 节，逐页校对与 $Q$ 图表待核 | 对照完整 PDF 逐页确认 |
| 6 | 材料 `ASSUMED` 参数（PLA `k_aniso=0.65`、9600 $\varepsilon_y$、JLC3DP PA12 专版 TDS） | MJF PA12 已补充 HLH/EOS 规格表（`E=1700-1800 MPa`, `HDT@1.82MPa=95°C`）；上述细节标 `ASSUMED` | 在 `config/materials_override.json` 按厂牌实测值覆盖 |
| 7 | Roark 小挠度判据 $\delta < t/2$ 原文页码 | 第 8 版第 11 章已确认，原文页码待核 | 核对 Roark 第 11 章正文 |
| 8 | 2025–2026 克重单价、CNC 6061 起订价与铝模滑块增费 | 已核实 JLC3DP `2026-07-24` / JLCCNC `2026-05-08` 调价公告，具体费率标 `ASSUMED` | 在 `config/pricing_override.json` 填入实时在线报价器与模具厂 DFM 报价 |
