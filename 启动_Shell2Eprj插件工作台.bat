@echo off
chcp 65001 >nul
title Shell2Eprj 插件工作台 - 嘉立创 EDA 机电闭环引擎
cd /d "%~dp0"
set PYTHONPATH=%~dp0src;%PYTHONPATH%
echo ============================================================
echo   Shell2Eprj 插件工作台正在启动...
echo   启动后将自动打开中文图形化操作窗口 (http://127.0.0.1:18765)
echo   使用期间请保持本黑色窗口不要关闭；用完直接关掉即可。
echo ============================================================
python -m shell2eprj.cli ui
if errorlevel 1 (
  echo.
  echo [提示] 未检测到默认 python，尝试通过 uvx 启动...
  uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python -m shell2eprj.cli ui
)
pause
