@echo off
rem ==========================================================================
rem  servidor_web.bat - servidor de parches sin instalar nada (usa Python)
rem  Copialo dentro de la carpeta del servidor web (la que tiene UpdateVersion.ini,
rem  patch\ y notice.txt) y abrilo. Mientras la ventana este abierta, el updater
rem  puede bajar los parches. En ShaiyaUpdater.ini: Url=http://IP_DE_ESTA_PC/
rem  Puerto 80: puede pedir "Ejecutar como administrador". Para otro puerto:
rem  servidor_web.bat 8080   ->   Url=http://IP:8080/
rem ==========================================================================
cd /d "%~dp0"
set PORT=%1
if "%PORT%"=="" set PORT=80
echo Sirviendo %CD% en el puerto %PORT%   (Ctrl+C para cerrar)
echo IPs de esta PC:
ipconfig | findstr /i "IPv4"
where py >nul 2>&1
if errorlevel 1 (
    python -m http.server %PORT%
) else (
    py -3 -m http.server %PORT%
)
pause
