# GitHub 参考仓库整理 —— Shell2Eprj 可借鉴点

> 取证目录：`<REPO_ROOT>\refs\`
> 整理时间：2026-12-08
> 说明：本文所有"已有脚本"清单均来自本地仓库实际文件列表；未逐行阅读的仓库已明确标注，不把推测写成结论。

---

## 一、五个 EasyEDA 官方/半官方仓库：已经有什么，明确没覆盖什么

`refs\` 下共 5 个 EasyEDA 相关仓库：

| 仓库 | 定位（按仓库名与目录结构判断） |
| --- | --- |
| `easyeda_easyeda-eprj3-skill` | **最完整**：AI 设计 `.eprj3` 工程的脚本工具箱（原理图 + PCB） |
| `easyeda_easyeda-eprj3-format` | `.eprj3` 文件格式规范/文档 |
| `easyeda_easyeda-format-skill` | 格式层技能封装（读写工程文件） |
| `easyeda_easyeda-api-skill` | 客户端 JS API 技能封装（`eda.*` 扩展接口） |
| `easyeda_easyeda-client-cli` | 客户端命令行/连接器 |

### 1.1 `easyeda-eprj3-skill` 的脚本清单（实测，`scripts\` 下 36 个 .js）

分四类，这个分类本身就是很好的架构参考：

**① 建工程 / 出入口**
- `init.js`、`intake.js`（`check` / `resolve` 需求收敛）、`intent.js`、`recipe.js`、`open.js`、`pack.js`、`report.js`

**② 原理图原语（写）**
- `add-symbol.js`、`add-footprint.js`、`add-wire.js`、`add-netlabel.js`、`add-text.js`、`add-shape.js`、`set-refdes.js`、`load-library.js`

**③ PCB 原语（写）**
- `add-pcb-shape.js`、`add-pcb-text.js`、`add-region.js`、`make-board.js`、`pins.js`

**④ 校验 / 编译（读 + 判定）**
- `build.js`（58 KB，主编译器：`--geometry` / `--plan` / `--report`）
- `drc.js`、`erc.js`、`netcheck.js`、`netlist.js`、`validate.js`、`lint-layout.js`、`depcheck.js`、`autofix.js`、`cleanup.js`、`generate-symbol.js`、`generate-footprint.js`、`eval.js`、`eda.js`（21 KB，桥接客户端：`run` / `route` 等子命令）
- 另有 `lib\`、`tools\` 两个子目录放共用库与辅助工具。

### 1.2 它自己写明的"未覆盖空白区"（SKILL.md 原话大意）

这是最值得抄的诚实边界清单：

1. **`pcb.place` 只能摆顶层**，底层封装要靠客户端翻转。
2. **`pcb.tracks` 只支持直线/斜线，不支持圆弧走线**（D012 只放行 <45°）。
3. **叠层、阻抗、铜箔厚度等高级参数没有本地模型**，必须以客户端真实 DRC 为准。
4. **布线 AI 不做承诺**：脚本只把铜线写进 `design.json`，或调用 `eda.js route` 让客户端自动布线；真正的连通性/间距/DRC 由客户端复核。
5. **本地静态校验 ≠ 可制造**：明确列出"本地脚本能给证据"与"必须客户端复验"两张表，禁止用 `--allow-drc` 或 `placed-only` 伪装完成。
6. **不替代人工评审**：SI/PI/EMC/3D 装配空间、结构干涉都不在覆盖范围。

> 结论：官方仓库的强项是"原语齐全 + 校验分级"，弱项是"布线不承诺、结构/机械不做、只有顶层"。这正好是我们 `Shell2Eprj` 可以差异化补位的地方。

---

## 二、`x0pherl/b3dkit`：许可证与可借鉴的机械结构模块

### 2.1 许可证

- **MIT License**，`Copyright 2024 Christopher Litsinger`。
- 意味着：可以商用、可修改、可闭源分发，**唯一义务是保留版权声明与许可文本**。
- 落地要求：我们若复制/改写其算法，在 `THIRD_PARTY_NOTICES.md` 里附上 MIT 全文 + 出处链接即可。

### 2.2 模块清单（实测，`src\b3dkit\` 下 12 个 .py）

| 文件 | 大小 | 可借鉴点 |
| --- | --- | --- |
| `click_fit.py` | 2.6 KB | **卡扣**：最轻量的悬臂卡扣参数化，适合做"外壳上下盖免螺丝"默认方案 |
| `twist_snap.py` | 11.3 KB | **旋扣/扭转卡扣**：旋转锁合，适合圆形壳体、电池仓盖 |
| `hexwall.py` | 9.5 KB | **蜂窝散热孔墙**：六边形阵列开孔，兼顾强度/散热/美观，可参数化到任意面 |
| `dovetail.py` | 55.8 KB | **燕尾榫分体**：最厚重，含多种燕尾变体与公差补偿，适合大件分体打印 |
| `slide_box.py` | 11.4 KB | 抽屉式滑盒（直线滑轨 + 限位） |
| `high_top_slide_box.py` | 18.5 KB | 高顶滑盒（内部净空更大） |
| `ball_socket.py` | 7.3 KB | 球窝关节（球形铰接/万向） |
| `bolt_fittings.py` | 13.2 KB | 螺栓连接件（沉头/螺母槽/螺纹避让） |
| `antichamfer.py` | 3.6 KB | **反倒角**：为 3D 打印第一层/装配间隙预留的倒角补偿，解决"打印出来装不进" |
| `basic_shapes.py` | 13.4 KB | 基础几何体与布尔包装 |
| `point.py` | 9.0 KB | 点/向量与变换基础 |
| `__init__.py` | 2.4 KB | 模块导出面，可看它的 API 命名风格 |

### 2.3 值得直接抄的三条设计思路

1. **每个结构一个文件 + 统一参数入口**（间隙 `clearance`、壁厚 `wall`、圆角 `fillet` 作为公共参数），而不是一个巨型 `utils.py`。
2. **公差优先**：`antichamfer.py` 这种"专门处理装配失败"的模块，说明作者把"打出来装不上"当成一等公民。我们也应该把 `tolerance` 做成全局可调参数，而不是散落在各处魔法数字。
3. **`hexwall` 的面无关设计**：六边形阵列给定平面 + 边界多边形即可生成，可复用到任意壳体面（侧面散热、顶面装饰）。

---

## 三、对 `Shell2Eprj` 的具体功能借鉴清单

按"投入产出比"排序，P0 先做：

### P0（直接补我们的短板）

1. **校验分级报告**（抄 `easyeda-eprj3-skill` 的两张表思路）
   - 把检查项分成 `local-static`（我们能给证据）与 `client-required`（必须 EasyEDA 客户端复验）。
   - 报告里每条结论标注证据来源，禁止默认"通过"。
2. **原语分层**：`builder`（写几何）/ `checker`（只读判定）/ `bridge`（调客户端）三层分离，对应它的 `add-*.js` / `drc|erc|netcheck` / `eda.js`。
3. **需求收敛入口**（`intake.js check|resolve`）：我们目前直接从 shell 参数开干，缺一个"先确认边界再生成"的闸门。

### P1（机械/结构差异化）

4. **卡扣库**：移植 `click_fit` + `twist_snap` 的参数模型（悬臂长度、倒扣量、插入角），输出为可布尔的外壳特征。
5. **蜂窝散热孔**：移植 `hexwall` 的阵列算法，支持"给定面 + 边界 + 孔径/间距"。
6. **燕尾分体**：借鉴 `dovetail` 的公差补偿策略（只借思路，不整文件搬 55 KB）。
7. **装配公差全局参数**：`clearance` / `antichamfer` 思路，统一到一个 config，避免每个零件各自写死。

### P2（体验/工程化）

8. **一键报告**：`report.js` 风格的机器可读 JSON + 人读 Markdown 双输出。
9. **`lint-layout` 式布局规则**：把"元件间距/极性/丝印压焊盘"变成可配置规则集。
10. **第三方声明文件**：`THIRD_PARTY_NOTICES.md` 记录 MIT 来源（b3dkit），合规成本极低，先建起来。

---

## 四、风险与不做的事

- **不整仓 fork**：`dovetail.py` 55 KB、`build.js` 58 KB，直接搬运会带来维护负担；只取算法与参数模型。
- **不承诺自动布线质量**：与官方一致，布线结果交客户端 DRC 复核，报告里如实写"未验证"。
- **不把 MIT 代码洗成自有版权**：保留版权头，声明来源。
- **本轮未逐一展开的仓库**：`easyeda-eprj3-format`、`easyeda-format-skill`、`easyeda-api-skill`、`easyeda-client-cli` 四个仓库本轮只按目录定位归类，脚本级细节待下一轮补；本文不对其内部实现下结论。
