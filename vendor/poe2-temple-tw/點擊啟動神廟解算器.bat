@echo off
chcp 65001 >nul
setlocal
title POE2 神廟解算器
cd /d "%~dp0"

if not exist "index.html" (
  echo [錯誤] 找不到 index.html。
  echo 請先完整解壓縮 ZIP，再執行本檔。
  echo.
  pause
  exit /b 1
)

where powershell.exe >nul 2>nul
if errorlevel 1 (
  echo [錯誤] 找不到 Windows PowerShell。請使用 Windows 10 或 Windows 11。
  echo.
  pause
  exit /b 1
)

echo 正在啟動 POE2 神廟解算器...
echo 不需要另外安裝 Python 或 Node.js。
echo 請保持此視窗開啟；關閉視窗即可停止本機伺服器。
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0啟動神廟解算器.ps1"
if errorlevel 1 (
  echo.
  echo [錯誤] 啟動失敗。請確認已完整解壓縮資料夾，且連接埠 8000-8010 未被防火牆或其他程式阻擋。
  pause
)
