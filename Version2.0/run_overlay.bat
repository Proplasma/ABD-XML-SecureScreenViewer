@echo off
chcp 65001 >nul
title ScrcpySecureOverlay v2.0.2
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
echo ============================================================
echo   ScrcpySecureOverlay v2.0.2 - Dang khoi dong...
echo ============================================================
python -u -m scrcpy_overlay %*
if %errorlevel% neq 0 (
    echo.
    echo [LOI] Ung dung thoat voi ma loi %errorlevel%.
    pause
)
