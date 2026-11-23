# <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup1-4.png" width="50" height="50"/> SAH Unpacker Tool <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater (W.I.P)

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) [![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)

![Screenshot 55](https://github.com/Lahrenheit/sah-unpacker/blob/main/sahunpacker.png)

Editor de `data.sah` + `data.saf` de Shaiya (cliente clásico).
Soporta `.saf` de más de 4 GB (offsets de 64 bits).





## Usar
- **Sin compilar:** doble clic a `run_sah_tool.bat` (o `python run_sah_tool.py`). Necesita Python 3.10+ con tkinter.
- **Crear los .exe:** doble clic a `build_exe.bat` → `dist\SAH_Unpacker_Tool.exe` y `dist\ShaiyaUpdater.exe` (no necesitan Python).
  Busca Python 3.13 → 3.10 (`py -3.13`... luego `python3` / `python`), instala PyInstaller y compila.
  **Iconos:** ya vienen incluidos: `icon\sah_tool.ico` (SAH Tool) y `updater_skin\icon.ico` (updater).
  Para cambiarlos reemplazá esos archivos; para regenerarlos: `python tools\make_icons.py` (necesita Pillow).

## Botones
| Botón | Qué hace |
|---|---|
| Leer | abre un `data.sah` (el `.saf` tiene que estar al lado, mismo nombre) |
| Desempaquetar | extrae todo a una carpeta (`data\...`) |
| Extraer Archivo(s)/Carpeta(s) | extrae lo seleccionado (varios con Ctrl/Shift) |
| Añadir | agrega archivos o una carpeta dentro de la carpeta seleccionada |
| Reemplazar | reemplaza el archivo seleccionado (cualquier tamaño) |
| Eliminar | lo quita del índice |
| Empaquetar | crea un `.sah`/`.saf` nuevo desde una carpeta `data` |
| Compactar | reescribe el `.sah`/`.saf` en otro archivo, sin restos de cambios ni eliminados |
| Restaurar | vuelve al estado anterior al primer cambio |
| Crear parche | arma `psNNNN.patch` para el updater (ver abajo) |
| Aplicar parche | hace en tu cliente lo mismo que el updater, para probar un parche |

**Cómo se edita:** Añadir/Reemplazar escriben el archivo nuevo al **final del .saf** y el `.sah` apunta a él (como los parches
oficiales). Antes del primer cambio se guarda `data.sah.bak` y `data.sah.safsize` (tamaño original del `.saf`): Restaurar copia el
`.bak` y recorta el `.saf`, sin duplicar los GB. Mientras exista el respaldo la barra de título dice PARCHEADO.
Si el 4º campo de cada archivo es un CRC32 (se detecta al abrir) se recalcula al escribir.

**Visor:** `.dds` (DXT1/3/5 y sin comprimir), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (con Pillow) y textos (`.ini`, `.txt`, `.csv`...).

## Parches para el updater (Crear parche)
Contenido UpdateVersion.ini (servidor)
```
[Version]
PatchFileVersion=0
```
Contenido Version.ini (cliente)
```
[Version]
CurrentVersion=0
```
Estructura que usa el Updater.exe clásico de Shaiya:
```
servidor web (carpeta Shaiya)          cliente
  UpdateVersion.ini  PatchFileVersion=N    Version.ini  CurrentVersion=N
  patch\ps0001.patch ... psNNNN.patch
```
El updater baja e instala los parches cuyo número es mayor que `CurrentVersion`. Cada `psNNNN.patch` es un `.zip` (deflate) con
`update.sah` + `update.saf` (se mezclan en `data.sah`/`data.saf`) y archivos sueltos que se copian a la carpeta del cliente.

En **Crear parche** elegís la carpeta del servidor web, el número (sugiere el siguiente) y el contenido, combinable:
- **Cambios hechos en el data.sah abierto**: todo lo que añadiste o reemplazaste con esta herramienta desde el `.bak`.
  Lo eliminado no viaja: el updater solo agrega o reemplaza.
- **Carpeta para data\**: con la misma estructura (`item\item.sdata`, `world\...`).
- **Archivos sueltos**: `game.exe`, `.dll`, etc. (con sus subcarpetas).

Crea `patch\psNNNN.patch` y pone `PatchFileVersion=N` en `UpdateVersion.ini` (conserva el resto del archivo).
**Aplicar parche** sirve para probarlo en un cliente: mezcla el parche, copia los sueltos y pone `CurrentVersion=N` en `Version.ini`.

## <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater (ShaiyaUpdater.exe)
![Screenshot 56](https://github.com/Lahrenheit/sah-unpacker/blob/main/shaiyaupdater.png)

Updater propio para los jugadores: va en la **carpeta del cliente**, junto a `data.sah`.
Al abrirlo lee `Version.ini`, consulta `UpdateVersion.ini` en el servidor, baja e instala los parches que faltan
(`patch/psNNNN.patch`) y habilita **Jugar**, que abre `game.exe`. Si no hay conexión, avisa y deja jugar igual.

Contenido UpdateVersion.ini (servidor)
```
[Version]
PatchFileVersion=0
```
Contenido Version.ini (cliente)
```
[Version]
CurrentVersion=0
```

**Configuración** (`ShaiyaUpdater.ini`, se crea solo la primera vez):
```
[Updater]
Title=Shaiya              nombre que se muestra
Url=http://127.0.0.1/     carpeta del servidor web (con UpdateVersion.ini y patch/)
Game=game.exe
GameArgs=                 argumentos para game.exe (vacío = ninguno; algunos clientes usan: start game)
Data=data.sah
Lang=es                   es / pt / en
AutoStart=0               1 = abre el juego solo al terminar
Timeout=10
RunAsAdmin=1              1 = abre el juego como administrador (como clic derecho > Ejecutar como administrador)
```
`ShaiyaUpdater.exe` pide permiso de administrador al abrirse (se compila con `--uac-admin`).
Si algo falla al abrir el juego, el error queda en rojo en la ventana y en `updater.log` (carpeta del cliente).
**Idioma:** el mismo que el SAH Tool (español, portugués, inglés). Se cambia con **ES · PT · EN** arriba a la derecha
del updater y queda guardado en `Lang=` del `.ini`.
**Noticias:** poné un `notice.txt` en la carpeta del servidor web y aparece en el panel. Para noticias por idioma agregá
`notice_es.txt`, `notice_pt.txt` y/o `notice_en.txt`; si falta el del idioma elegido, se muestra `notice.txt`.
**Skin:** carpeta `updater_skin` junto al .exe, con `background.png` (800x500) e `icon.ico`.

**Servidor de parches sin instalar nada:** copiá `servidor_web.bat` a la carpeta del servidor web (la que elegís en
*Crear parche*) y abrilo; queda sirviendo en el puerto 80 (`servidor_web.bat 8080` para otro puerto).
- Servidor web en **tu misma PC** → `Url=http://127.0.0.1/`
- Servidor web en la **máquina virtual** → `Url=http://IP_DE_LA_VM/` (la muestra el .bat) y abrí el puerto en su firewall.
  La VM tiene que estar en red *Bridged* o *Host-only* para que tu PC la vea.

## Línea de comandos
```
run_sah_tool.py list    data.sah [filtro]
run_sah_tool.py unpack  data.sah carpeta
run_sah_tool.py extract data.sah ruta\interna carpeta
run_sah_tool.py add     data.sah data\item archivo_o_carpeta ...
run_sah_tool.py pack    carpeta_data nuevo\data.sah
run_sah_tool.py compact data.sah nuevo\data.sah
run_sah_tool.py restore data.sah
run_sah_tool.py check   data.sah
run_sah_tool.py mkpatch servidor N [--changes data.sah] [--data carpeta] [--loose carpeta] [--no-ini]
run_sah_tool.py applypatch data.sah psNNNN.patch
run_sah_tool.py patchinfo psNNNN.patch
run_sah_tool.py menu
```
(El `.exe` es de ventana: para la línea de comandos usá `run_sah_tool.py`.)

## Estructura del código
```
run_sah_tool.py          lanzador del SAH Tool (y entrada de su .exe)
run_updater.py           lanzador del updater (y entrada de ShaiyaUpdater.exe)
servidor_web.bat         servidor de parches con Python (copiar a la carpeta del servidor web)
updater_skin\           icono (y fondo opcional) del updater
tools\make_icons.py      dibuja los dos iconos (vista previa en tools\*_preview.png)
build_exe.bat            compila los dos .exe con PyInstaller
run_sah_tool.bat         abre el programa sin compilar
icon\                    .ico del programa
sahtool\
  __init__.py            nombre, versión y enlace (APP_VER, REPO_URL)
  cli.py                 línea de comandos
  console.py             menú en consola
  i18n.py                idioma activo, tr()
  language\es.py pt.py en.py   textos (un archivo por idioma)
  util.py                nombres de archivo y tamaños
  progress.py            barra de progreso (consola o ventana)
  archive.py             formato .sah/.saf: leer, escribir, índice
  ops.py                 extraer, añadir, reemplazar, eliminar, empaquetar, compactar, restaurar
  imaging.py             decodificadores .dds .tga .bmp para el visor
  patch.py               parches del updater: crear, publicar, aplicar
  gui\app.py             ventana principal y acciones de los botones
  gui\navtree.py         árbol de carpetas (carga por partes)
  gui\viewer.py          visor de imágenes y texto
  gui\patchdlg.py        ventana "Crear parche"
  updater\core.py        updater: configuración, descarga y aplicación de parches
  updater\window.py      ventana del updater
  gui\winutil.py         icono y enlaces
```
**Agregar un idioma:** copiá `sahtool\language\en.py`, traducí los textos y sumalo a `LANGS` en `sahtool\i18n.py`.
