@echo off
rem Abre SAH Unpacker Tool sin compilar (necesita Python con tkinter)
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
    python run_sah_tool.py %*
) else (
    py -3 run_sah_tool.py %*
)
