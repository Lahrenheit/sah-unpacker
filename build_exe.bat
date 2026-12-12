@echo off
setlocal EnableDelayedExpansion
rem ==========================================================================
rem  build_exe.bat - crea SAH_Unpacker_Tool.exe y ShaiyaUpdater.exe con PyInstaller
rem  Resultado: dist\SAH_Unpacker_Tool.exe y dist\ShaiyaUpdater.exe   (un archivo cada uno)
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
    if not defined CI pause
    exit /b 1
)
echo Usando Python: %PY%
%PY% --version

rem --- tkinter es obligatorio (viene con el instalador oficial de Python)
%PY% -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo.
    echo Este Python no tiene tkinter. Reinstala Python marcando "tcl/tk and IDLE".
    if not defined CI pause
    exit /b 1
)

rem --- dependencias de compilacion
%PY% -m pip install --upgrade pyinstaller numpy
if errorlevel 1 (
    echo.
    echo pip fallo ^(ver el mensaje de arriba^). Hacen falta pyinstaller y numpy para crear el .exe.
    if not defined CI pause
    exit /b 1
)
rem Opcionales: Pillow (ver .jpg en el visor) y pyodbc (ejecutar el SQL directo en el SQL Server)
%PY% -m pip install pillow >nul 2>&1
%PY% -m pip install pyodbc >nul 2>&1
rem data.spk del cliente Fawkes (AES-GCM + zstd)
%PY% -m pip install cryptography zstandard >nul 2>&1

rem --- detalles de los .exe (Propiedades > Detalles): los mismos para los dos, con la version de sahtool\__init__.py
%PY% -m sahtool.version_info version_info.txt
if errorlevel 1 goto :fail

rem --- 1) SAH_Unpacker_Tool.exe  (icono: primer .ico de la carpeta icon)
set ICON_ARG=
set DATA_ARG=
for %%F in (icon\*.ico) do (
    if not defined ICON_ARG (
        set "ICON_ARG=--icon "%%~fF""
        echo Icono del SAH Tool: %%~nxF
    )
)
if exist icon\ set "DATA_ARG=--add-data "icon;icon""
if exist build rmdir /s /q build
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name %NAME% --version-file version_info.txt ^
    !ICON_ARG! !DATA_ARG! ^
    --hidden-import sahtool.language.es --hidden-import sahtool.language.pt --hidden-import sahtool.language.en ^
    --collect-submodules sahtool ^
    --hidden-import numpy --hidden-import pyodbc --add-data "licenses;licenses" ^
    --add-data "sahtool\model3d\data;sahtool\model3d\data" --add-data "sahtool\spkdata;sahtool\spkdata" ^
    --add-data "README.md;." --add-data "README.en.md;." --add-data "README.pt.md;." ^
    --hidden-import zstandard --hidden-import cryptography.hazmat.primitives.ciphers.aead ^
    run_sah_tool.py
if errorlevel 1 goto :fail

rem --- 2) ShaiyaUpdater.exe  (icono: updater_skin\icon.ico, si no el de la carpeta icon)
set UICON_ARG=
if exist updater_skin\icon.ico (
    set "UICON_ARG=--icon "%~dp0updater_skin\icon.ico""
) else (
    set "UICON_ARG=!ICON_ARG!"
)
if exist build rmdir /s /q build
set UDATA_ARG=
if exist updater_skin\ set "UDATA_ARG=--add-data "updater_skin;updater_skin""
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --uac-admin --name ShaiyaUpdater --version-file version_info.txt ^
    !UICON_ARG! !UDATA_ARG! ^
    --hidden-import sahtool.language.es --hidden-import sahtool.language.pt --hidden-import sahtool.language.en ^
    --hidden-import sahtool.patchfmt --exclude-module numpy ^
    run_updater.py
if errorlevel 1 goto :fail
if exist %NAME%.spec del /q %NAME%.spec
if exist ShaiyaUpdater.spec del /q ShaiyaUpdater.spec
if exist version_info.txt del /q version_info.txt
if exist build rmdir /s /q build
if exist manual\ xcopy /e /i /y /q manual dist\manual >nul

echo.
echo ==========================================================
echo  Listo:
echo    dist\%NAME%.exe      (editor de data.sah / parches)
echo    dist\ShaiyaUpdater.exe  (va en la carpeta del cliente, junto a data.sah)
echo    dist\manual\         (manual de usuario en PDF: ES, PT, EN)
echo  Para el fondo del updater: copia la carpeta updater_skin junto a ShaiyaUpdater.exe
echo ==========================================================
if not defined CI pause
exit /b 0

:fail
echo.
echo PyInstaller fallo (ver el mensaje de arriba).
if not defined CI pause
exit /b 1
