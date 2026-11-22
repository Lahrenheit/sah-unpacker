# SAH Unpacker Tool v1.0

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) [![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)

Editor de `data.sah` + `data.saf` de Shaiya (cliente clásico). Misma ventana que el VPK Unpacker Tool de Torrente Online.
Soporta `.saf` de más de 4 GB (offsets de 64 bits).

## Usar
- **Sin compilar:** doble clic a `run_sah_tool.bat` (o `python run_sah_tool.py`). Necesita Python 3.10+ con tkinter.
- **Crear el .exe:** doble clic a `build_exe.bat` → `dist\SAH_Unpacker_Tool.exe` (un solo archivo, no necesita Python).
  Busca Python 3.13 → 3.10 (`py -3.13`... luego `python3` / `python`), instala PyInstaller y compila.
  **Icono:** poné un `.ico` en la carpeta `icon\` antes de compilar.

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

**Cómo se edita:** Añadir/Reemplazar escriben el archivo nuevo al **final del .saf** y el `.sah` apunta a él (como los parches
oficiales). Antes del primer cambio se guarda `data.sah.bak` y `data.sah.safsize` (tamaño original del `.saf`): Restaurar copia el
`.bak` y recorta el `.saf`, sin duplicar los GB. Mientras exista el respaldo la barra de título dice PARCHEADO.
Si el 4º campo de cada archivo es un CRC32 (se detecta al abrir) se recalcula al escribir.

**Visor:** `.dds` (DXT1/3/5 y sin comprimir), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (con Pillow) y textos (`.ini`, `.txt`, `.csv`...).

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
run_sah_tool.py menu
```
(El `.exe` es de ventana: para la línea de comandos usá `run_sah_tool.py`.)

## Estructura del código
```
run_sah_tool.py          lanzador (y entrada del .exe)
build_exe.bat            compila el .exe con PyInstaller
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
  gui\app.py             ventana principal y acciones de los botones
  gui\navtree.py         árbol de carpetas (carga por partes)
  gui\viewer.py          visor de imágenes y texto
  gui\winutil.py         icono y enlaces
```
**Agregar un idioma:** copiá `sahtool\language\en.py`, traducí los textos y sumalo a `LANGS` en `sahtool\i18n.py`.
