@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动闪动校园外壳...
python app.py
if errorlevel 1 (
  echo.
  echo 启动失败，先执行：pip install -r requirements.txt
  pause
)
