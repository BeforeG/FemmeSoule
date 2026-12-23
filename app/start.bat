@echo off
cd /d "%~dp0"
set ELECTRON_RUN_AS_NODE=
if not exist "node_modules\electron\dist\electron.exe" (
  echo [Femme Soule] 先安装依赖：npm install
  pause
  exit /b 1
)
"%~dp0node_modules\electron\dist\electron.exe" . --no-sandbox %*
