@echo off
chcp 65001 >nul
title ScrcpySecureOverlay v2.0
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
echo ============================================================
echo   ScrcpySecureOverlay v2.0 - Dang khoi dong...
echo ============================================================
python -u -m scrcpy_overlay %*
if errorlevel 1 (
    echo.
    echo [LOI] Ung dung thoat voi ma loi %errorlevel%.
    pause
)
