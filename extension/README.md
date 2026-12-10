# Shell2Eprj 嘉立创 EDA 专业版原生扩展插件（`.eext`）

## 插件包位置
- 已打包好的安装文件：`extension/dist/eext-shell2eprj-studio_v1.0.0.eext`
- 重新打包命令（零第三方依赖）：`python tools/package_eext.py`

## 安装与使用（3 步）
1. 在嘉立创 EDA 专业版（`v4.1.126+`）中打开 **扩展 → 扩展管理器 → 安装本地扩展**，选中 `extension/dist/eext-shell2eprj-studio_v1.0.0.eext`。
2. 在已安装列表中为 **Shell2Eprj 机电闭环插件** 开启 **外部交互权限**（用于与本机 `http://127.0.0.1:18765` 伴侣几何引擎通信）。
3. 双击仓库根目录的 **`启动_Shell2Eprj插件工作台.bat`** 启动本机引擎，然后在嘉立创 PCB 界面顶部菜单点击 **「Shell2Eprj 机电闭环」** 即可弹出内嵌中文工作台窗口：
   - 打开机电闭环插件工作台…
   - ① 沉板防废板 3D 体检
   - ② 外部外壳 STEP 反推板框与限高 DRC
   - ③ 一键双档造壳（原生外壳 + 3D 打印）
   - ④ 改版撞壳急救（开窗 / 挪件）
