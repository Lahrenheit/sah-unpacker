@echo off
setlocal EnableDelayedExpansion
rem ==========================================================================
rem  build_exe.bat - crea SAH_Unpacker_Tool.exe con PyInstaller
rem  Resultado: dist\SAH_Unpacker_Tool.exe   (un solo archivo)
rem  Icono: pone un .ico en la carpeta "icon" (usa el primero que encuentre)
rem ==========================================================================
cd /d "%~dp0"
set NAME=SAH_Unpacker_Tool

rem --- buscar un Python 3.10 - 3.13 (en ese orden de preferencia)
set PY=
for %%V in (3.13 3.12 3.11 3.10) do (
    if not defined PY (
        py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
    )
)
if not defined PY (
    for %%C in (python3 python) do (
        if not defined PY (
            %%C -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1 && set "PY=%%C"
        )
    )
)
if not defined PY (
    echo.
    echo No se encontro Python 3.10 a 3.13.
    echo Instala Python 3.12 desde https://www.python.org/downloads/ ^(marca "Add python.exe to PATH"^)
    pause
    exit /b 1
)
echo Usando Python: %PY%
%PY% --version

rem --- tkinter es obligatorio (viene con el instalador oficial de Python)
%PY% -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo.
    echo Este Python no tiene tkinter. Reinstala Python marcando "tcl/tk and IDLE".
    pause
    exit /b 1
)

rem --- dependencias de compilacion
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo.
    echo pip fallo ^(ver el mensaje de arriba^). Hace falta pyinstaller para crear el .exe.
    pause
    exit /b 1
)
rem Pillow es opcional: solo para ver .jpg en el visor
%PY% -m pip install pillow >nul 2>&1

rem --- icono
set ICON_ARG=
set DATA_ARG=
for %%F in (icon\*.ico) do (
    if not defined ICON_ARG (
        set "ICON_ARG=--icon "%%~fF""
        echo Icono: %%~nxF
    )
)
if exist icon\ set "DATA_ARG=--add-data "icon;icon""
if not defined ICON_ARG echo Sin icono: pone un .ico en la carpeta icon para usarlo.

rem --- compilar
if exist build rmdir /s /q build
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name %NAME% ^
    !ICON_ARG! !DATA_ARG! ^
    --hidden-import sahtool.language.es --hidden-import sahtool.language.pt --hidden-import sahtool.language.en ^
    run_sah_tool.py
if errorlevel 1 (
    echo.
    echo PyInstaller fallo ^(ver el mensaje de arriba^).
    pause
    exit /b 1
)
if exist %NAME%.spec del /q %NAME%.spec
if exist build rmdir /s /q build

echo.
echo ==========================================================
echo  Listo: dist\%NAME%.exe
echo ==========================================================
pause
