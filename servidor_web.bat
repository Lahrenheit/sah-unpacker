@echo off
rem ==========================================================================
rem  servidor_web.bat - servidor de parches sin instalar nada (usa Python)
rem  Copialo (con servidor_web.py) dentro de la carpeta del servidor web (la que tiene UpdateVersion.ini,
rem  patch\ y notice.txt) y abrilo. Mientras la ventana este abierta, el updater
rem  puede bajar los parches. En ShaiyaUpdater.ini: Url=http://IP_DE_ESTA_PC/
rem  Puerto 80: puede pedir "Ejecutar como administrador". Para otro puerto:
rem  servidor_web.bat 8080   ->   Url=http://IP:8080/
rem  Jugadores conectados en el updater:  servidor_web.bat 80 --online
rem  (cuenta con sqlcmd y la cuenta de Windows; otro SQL: servidor_web.bat 80 --online --sql 192.168.0.10)
rem ==========================================================================
cd /d "%~dp0"
set PORT=%1
if "%PORT%"=="" set PORT=80
echo Sirviendo %CD% en el puerto %PORT%   (Ctrl+C para cerrar)
echo IPs de esta PC:
ipconfig | findstr /i "IPv4"
rem  servidor_web.py (al lado) acepta Range: el updater sigue las descargas cortadas
set SRV=-m http.server
if exist "%~dp0servidor_web.py" set SRV="%~dp0servidor_web.py"
where py >nul 2>&1
if errorlevel 1 (
    python %SRV% %PORT% %2 %3 %4
) else (
    py -3 %SRV% %PORT% %2 %3 %4
)
pause
