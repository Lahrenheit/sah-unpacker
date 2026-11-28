# (W.I.P) <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup1-4.png" width="50" height="50"/> SAH Unpacker Tool <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) [![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)

![Screenshot 55](https://github.com/Lahrenheit/sah-unpacker/blob/main/sahunp1.png)

Editor de `data.sah` + `data.saf` de Shaiya (cliente clásico). Misma ventana que el VPK Unpacker Tool de Torrente Online.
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
| Desempaquetar | extrae todo a una carpeta (queda igual que la raíz del data.sah: `Item\`, `Character\`...) |
| Extraer Archivo(s)/Carpeta(s) | extrae lo seleccionado (varios con Ctrl/Shift) |
| Añadir | agrega archivos o una carpeta dentro de la carpeta seleccionada |
| Reemplazar | reemplaza el archivo seleccionado (cualquier tamaño) |
| Eliminar | lo quita del índice |
| Empaquetar | crea un `.sah`/`.saf` nuevo desde una carpeta (su contenido pasa a ser la raíz) |
| Compactar | quita el espacio sobrante (restos de cambios y eliminados): en el mismo lugar o en otro archivo |
| Restaurar | vuelve al estado anterior al primer cambio |
| Crear parche | arma `psNNNN.patch` para el updater (ver abajo) |
| Aplicar parche | hace en tu cliente lo mismo que el updater, para probar un parche |
| Editar SData | abre el `.SData` elegido en el editor de tablas (también con doble clic) |
| Reparar formato | deja el `.sah` en el formato estándar (ver abajo) |

**Cómo se edita:** Añadir/Reemplazar escriben el archivo nuevo al **final del .saf** y el `.sah` apunta a él (como los parches
oficiales). Antes del primer cambio se guarda `data.sah.bak` y `data.sah.safsize` (tamaño original del `.saf`): Restaurar copia el
`.bak` y recorta el `.saf`, sin duplicar los GB. Mientras exista el respaldo la barra de título dice PARCHEADO.

**Visor:** `.dds` (DXT1/3/5 y sin comprimir), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (con Pillow), textos (`.ini`, `.txt`, `.csv`...)
y la forma de onda de los `.wav`.

**Reproductor** (debajo del visor): elegí un `.wav` (o doble clic para que suene). Play/pausa, stop, barra de posición
(arrastrala para saltar), volumen, *Repetir* y *Reproducir al elegir*. Usa el audio de Windows (MCI), sin instalar nada:
reproduce PCM, ADPCM y MP3 dentro de WAV.

## Visor 3D (Ver 3D)
Elegí un modelo en la lista y tocá **Ver 3D** (o doble clic). Como el Asset Viewer y el MON viewer de GX Studio:

| Archivo | Qué muestra |
|---|---|
| `.MON` (`Monster\monster.MON`, `Npc\npc.MON`, `Vehicle\Vehicle_*_01.MON`) | lista de modelos (nombre, partes, texturas, altura, efectos de huesos) y el elegido en 3D, con sus animaciones (Walk, Run, Attack, Die, Breath...) y los efectos de `Effect\Monster.EFT` pegados a los huesos |
| `.ITM` (`Item\NN.ITM`) | armas: cada fila = campo **Model** de los ítems de ese tipo |
| `.MLT` (`Character\<Raza>\<arquetipo>_<parte>.MLT`) | piezas de los sets (casco, pechera, pantalón, guantes, botas, pelo, cara) |
| `.3DC` / `.3DO` | una malla suelta, con cada textura con la que la usan los MON/MLT/ITM de su carpeta (EP5 y EP6) |
| `.SMOD` / `.VANI` | objetos del mapa (árboles, casas, rocas; los VANI animados) |
| `.3DE` / `.EFT` | mallas de efectos animadas y efectos de partículas (secuencias y emisores) |

**Arrastrar** = girar, **rueda** = zoom, **doble clic** = vista inicial. **Girar solo**, **Pausa/Animar**, **Guardar PNG**.
Desde el **editor de SData** también: en `Item.SData` el botón **Ver 3D** abre el arma/pieza/montura del ítem elegido
(para armaduras te deja elegir raza y sexo), en `Monster.SData` el modelo del monstruo (`ModelId`) y en `NpcQuest.SData`
el del NPC (`Model`). Es render por software (numpy): no necesita placa de video ni drivers.
Sin las texturas en el data.sah el modelo se ve gris. Capas (`.PC`) y mapas (`.WLD`) todavía no.

## Formato estándar del data.sah (por qué shStudio / SAH-Editor no abrían los SData)
El `data.sah` original tiene la **carpeta raíz sin nombre** y el 4º campo de cada archivo (versión) en **0**. Las versiones
anteriores de esta herramienta, al **Empaquetar**, le ponían a la raíz el nombre de la carpeta elegida (`Data`) y un CRC en
ese campo. Al juego no le importa, pero shStudio, SAH-Editor y los conversores arman las rutas con el nombre de la raíz:
buscan `Item\Item.SData` y encuentran `Data\Item\Item.SData`, así que "no abren los SData". Los `.SData` en sí nunca
cambiaron (son idénticos a los originales).

Desde v1.0.1 todo se guarda en el formato estándar (también el updater y los parches). Para arreglar un `data.sah` existente:
al abrirlo el programa avisa y ofrece **Reparar formato** (o `run_sah_tool.py fixformat data.sah`). Solo reescribe el `.sah`
(unos MB): el `.saf` no se toca y queda una copia en `data.sah.fmtbak`. El updater de los jugadores lo repara solo.

## Editor de SData (estilo shStudio)
Seleccioná un `.SData` y tocá **Editar SData** (o doble clic). Descifra el SEED, detecta el formato y el episodio y muestra
las tablas:

| Archivo | Tabla |
|---|---|
| `Item\Item.SData` | ítems (EP5 / EP6 / EP6.4), con su icono de `interface\icon\` |
| `Monster\Monster.SData` | monstruos |
| `Skill.SData`, `Skill4`, `Skill5`, `NpcSkill.SData` | skills por Id y nivel, con icono |
| `SetItem`, `Cash`, `KillStatus`, `DualLayerClothes`, `GuildHouse` | sus registros |

- **Doble clic en una celda** para editarla (Enter guarda, Esc cancela). Valida el rango de cada número. Las filas
  cambiadas quedan en amarillo. Columnas `#`, `SkillId`, `Nivel`: solo lectura.
- **Buscar** filtra por cualquier columna. A la derecha: icono, nombre, descripción y valores del elegido.
- **Duplicar fila / Borrar fila(s)** en las tablas que lo permiten. En Item, si cambiás `ItemType`, al guardar el ítem
  pasa al grupo de ese tipo.
- **Exportar CSV / Importar CSV** (UTF-8, se abre en Excel). Al importar se comparan las columnas por nombre; si el CSV trae
  más o menos filas, se agregan o quitan (en tablas que lo permiten).
- **Texto:** codificación de los nombres (cp1252 por defecto; cp949 coreano, cp1251 ruso, etc.).
- **Guardar en data.sah** (como Reemplazar: va al final del `.saf`, queda `.bak` para Restaurar) o **Guardar como archivo**.
  Se cifra igual que el original. Sin cambios, el archivo queda idéntico byte a byte.
- `NpcQuest.SData`, `PriestTalk.SData` y otros sin tabla: **Exportar descifrado** para usarlos en otra herramienta y
  **Reemplazar con archivo** para volver a meterlos (se cifran como el original).

Necesita numpy para descifrar rápido (`build_exe.bat` lo incluye). Sin numpy funciona igual, pero `Item.SData` tarda ~7 s.

**Vistas como GX Studio:**
- `Item.SData`: pestañas **Todos · Light Gears · Dark Gears · Light Weapons · Dark Weapons · Accessories · Lapis · Capes ·
  Mounts · Consumables · Pets · Wings · Costumes · Others**, con el icono de cada ítem en la fila. Las pestañas son vistas
  de la misma tabla: editar en cualquiera cambia el mismo ítem. CSV y SQL siempre usan la tabla completa.
- `Skill.SData`: **Todos · Toon Skills · Noss Skills**, con icono y el nombre del tipo (`21 · Unique Hit Attack`).
- `Cash.SData`: pestañas por bolsa (**EXP & More · Buffs · Character & Fun · Gear & Upgrades · Hidden**). Doble clic o
  **Editar producto...** abre la ventana del producto: nombre, código, descripción, bolsa, precio, icono y los 24 ítems del
  paquete con el nombre de cada uno; **Buscar ítems...** busca en `Item.SData` y lo pone en la casilla elegida.
- `NpcQuest.SData` (EP5 y EP6): **Merchants · Gate-Keepers · Blacksmiths · ... · Quests**. Doble clic en un mercader (o
  **Editar mercader...**) abre la ventana del mercader: tipo, a quién vende, mensaje de bienvenida, ítems que vende y la
  lista de ítems para agregar (filtro por tipo y buscador). Se guarda idéntico byte a byte si no cambiás nada.
- Códigos con nombre: facción (`2 · Light`), bolsa del Cash, tipos de skill.
- En la lista principal, al elegir un `.SData` se ve si está cifrado (SEED) o no.

## Convertir SData (cifrar / descifrar / CSV / SQL)
Botón **Convertir SData**: agregás uno o varios `.SData` (del disco o los seleccionados en el data.sah) y elegís:

| Acción | Resultado |
|---|---|
| Descifrar | `.SData` sin el SEED (para herramientas que lo piden plano) |
| Cifrar | lo cifra igual que el cliente (si ya estaba cifrado, lo deja igual) |
| SData → CSV | un `.csv` por tabla (UTF-8, Excel) |
| CSV → SData | toma el SData original como molde y le aplica el CSV; sale cifrado o plano como el original |
| SData → SQL | genera el `.sql` para la base del servidor (ver abajo) |

Con **Meter en data.sah** el resultado vuelve directo al cliente. `GuildHouse`, `KillStatus` y `PriestTalk` van planos
en el cliente: el conversor avisa y no los cifra.

## Generar SQL (actualizar la base PS_GameDefs)
En el editor: **SQL…**. Genera las consultas para que el servidor use los mismos valores que el cliente:

| SData | Tabla | Clave |
|---|---|---|
| Item | `PS_GameDefs.dbo.Items` | `ItemID = Type*1000 + TypeID` |
| Skill / NpcSkill | `PS_GameDefs.dbo.Skills` | `SkillID` + `SkillLevel` |
| Cash | `PS_GameDefs.dbo.ProductList` | `ProductCode` |

- **Filas:** solo las cambiadas, las seleccionadas o todas.
- **Modo:** *actualizar/insertar* (UPDATE si existe, INSERT si no) o *reemplazar* (DELETE + INSERT).
- Va en lotes de 200 con `BEGIN TRAN` / `COMMIT` y `SET XACT_ABORT ON`: si algo falla, el lote no queda a medias.
- **Guardar .sql** (para abrir en SQL Server Management Studio) o **Ejecutar** directo con pyodbc: servidor
  (p.ej. `192.168.x.x\SQLEXPRESS` o `192.168.x.x,1433`), usuario y driver ODBC. La contraseña no se guarda.
  Para ejecutar desde tu PC contra la VM: SQL Server con TCP/IP habilitado (SQL Server Configuration Manager), el
  puerto 1433 abierto en el firewall de la VM y autenticación SQL (usuario `sa` u otro).
- Hacé una copia de la base antes de un *reemplazar* sobre todo.
- Después de actualizar, reiniciá `ps_game` para que lea los cambios.

## Parches para el updater (Crear parche)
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

### Parches temporales (eventos) y cómo revertirlos
Al **Aplicar parche** pregunta si guardar una copia de lo que se va a reemplazar. Se guarda en
`backup_parches\psNNNN\` junto a `data.sah`:
```
backup_parches\ps0005\
   data\...      versiones anteriores de los archivos de data.sah que el parche reemplaza
   sueltos\...   versiones anteriores de los archivos sueltos (game.exe, dll...)
   LEEME.txt     lista de reemplazados y de nuevos
```
Para volver atrás (p.ej. al terminar el evento de Navidad): **Crear parche → ↶ Desde copia de seguridad (revertir)** →
elegir esa carpeta → Crear. Sale un parche nuevo (ps0006) que devuelve los archivos originales a todos los jugadores.

Los archivos que el parche agregó **nuevos** quedan en `delete.lst` de la copia, y el parche de reversión los borra.
Los que el parche borraba también se guardan en la copia, así que vuelven. Resultado: el cliente queda igual que antes.
Los sueltos nuevos (un `.dll` que no existía) no se pueden borrar; quedan anotados en `LEEME.txt`.

### Borrar archivos con un parche (delete.lst)
En **Crear parche → Archivos a borrar** elegís un `.lst` (texto, una ruta por línea, como las ve el SAH Tool):
```
Item\viejo_evento.dds
world\navidad\arbol.dds
```
Va dentro del parche como `delete.lst` y el updater borra esas entradas del `data.sah`. Con **Desde los cambios**
también se agregan solas las entradas que borraste del data.sah. Es el mismo formato que usa el updater de kurtekat.

Recomendado: aplicá el parche del evento con copia **en un cliente igual al de los jugadores** (con todos los
parches anteriores), así la copia tiene exactamente las versiones que ellos tienen.

### Cómo se ordenan las carpetas (de ahora en más)
**Servidor web** (la carpeta que elegís en *Crear parche*; es la `Url=` del `ShaiyaUpdater.ini`):
```
web\
   UpdateVersion.ini        PatchFileVersion=5      (último parche)
                            UpdaterVersion=2        (solo si publicaste un updater nuevo)
   patch\ps0001.patch ... ps0005.patch
   updater\ShaiyaUpdater.exe                        (updater nuevo, opcional)
   notice.txt  notice_pt.txt  notice_en.txt          (noticias, opcional)
```
**Lo que ponés en Crear parche:**
```
mis_cambios\data\            misma estructura que data.sah:  Item\Item.SData, world\..., interface\...
mis_cambios\sueltos\         misma estructura que la carpeta del juego: game.exe, *.dll, ShaiyaUpdater.exe...
mis_cambios\borrar.lst        (opcional) una ruta de data.sah por línea: Item\viejo.dds
```
**Dentro de cada psNNNN.patch** (lo arma el SAH Tool): `update.sah` + `update.saf`, `delete.lst` y los sueltos en su
ruta (`game.exe`, `data\algo.dll`...).
**Cliente del jugador:**
```
Shaiya\  game.exe  data.sah  data.saf  ShaiyaUpdater.exe  ShaiyaUpdater.ini
         Version.ini   CurrentVersion=5   UpdaterVersion=2
```

### Parches de otras herramientas
**Leer** acepta también un `.patch`: muestra su `update.sah`/`.saf`, los sueltos y el `delete.lst` (solo lectura, se puede
extraer y ver en 3D). Si el parche tiene un formato distinto (todo dentro de una carpeta del zip, `Update.SAH`, rutas con
`\`, raíz `Data`, versiones, todo dentro de una carpeta `data`, carpetas repetidas, `delete.lst` con `data\` adelante...)
te ofrece **repararlo** (el original queda como `.orig`). Igual, el SAH Tool y el Shaiya Updater lo aplican bien aunque no
lo repares: lo normalizan al leerlo. Si el parche está dañado (zip roto, datos fuera del `.saf`) se avisa y no se aplica nada.
Línea de comandos: `fixpatch psNNNN.patch [salida.patch]`.

## <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater (ShaiyaUpdater.exe)

![Screenshot 55](https://github.com/Lahrenheit/sah-unpacker/blob/main/shaiyaupdater.png)


Updater propio para los jugadores: va en la **carpeta del cliente**, junto a `data.sah`.
Al abrirlo lee `Version.ini`, consulta `UpdateVersion.ini` en el servidor, baja e instala los parches que faltan
(si un archivo reemplazado entra en el lugar del viejo, se escribe ahí y el `.saf` no crece)
(`patch/psNNNN.patch`) y habilita **Jugar**, que abre `game.exe`. Si no hay conexión, avisa y deja jugar igual.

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
auto_compac=1             1 = al terminar de instalar, compacta data.saf (libera el espacio de lo reemplazado)
auto_compac_mb=50         solo compacta si sobran al menos estos MB (compactar reescribe todo el .saf)
```

Version.ini
```
[Version]
CurrentVersion=0
UpdaterVersion=0
```

UpdateVersion.ini
```
[Version]
PatchFileVersion=0
UpdaterVersion=0
```

**Compactado automático:** cada parche agrega los archivos nuevos al final del `data.saf`; lo reemplazado queda como espacio
sin usar. Con `auto_compac=1` el updater reescribe el `.saf` sin ese espacio después de instalar. Necesita espacio libre en
el disco para un `.saf` nuevo (si no hay, no compacta y avisa). Si se corta la luz a la mitad, la próxima vez lo termina o lo
deshace solo: nunca queda un `.sah` que no corresponda al `.saf`.
`ShaiyaUpdater.exe` pide permiso de administrador al abrirse (se compila con `--uac-admin`).
Si algo falla al abrir el juego, el error queda en rojo en la ventana y en `updater.log` (carpeta del cliente).
**Idioma:** el mismo que el SAH Tool (español, portugués, inglés). Se cambia con **ES · PT · EN** arriba a la derecha
del updater y queda guardado en `Lang=` del `.ini`.
**Noticias:** poné un `notice.txt` en la carpeta del servidor web y aparece en el panel. Para noticias por idioma agregá
`notice_es.txt`, `notice_pt.txt` y/o `notice_en.txt`; si falta el del idioma elegido, se muestra `notice.txt`.
**Skin:** carpeta `updater_skin` junto al .exe, con `background.png` (800x500) e `icon.ico`.
**Se actualiza solo:** en *Crear parche* elegí el `ShaiyaUpdater.exe` nuevo en el último campo (o
`pubupdater servidor ShaiyaUpdater.exe`). Queda en `updater\ShaiyaUpdater.exe` del servidor y sube `UpdaterVersion` en
`UpdateVersion.ini`. Al abrir el updater de un jugador: si `UpdaterVersion` del servidor es mayor que el de su `Version.ini`,
baja el nuevo, lo pone en lugar del viejo (Windows deja renombrar un .exe abierto), lo abre y se cierra; el nuevo sigue con
los parches. También funciona si un parche trae `ShaiyaUpdater.exe` como archivo suelto: se reemplaza al terminar de instalar.
Los demás sueltos (`game.exe`, dll...) se actualizan con los parches como siempre.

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
run_sah_tool.py compact data.sah [nuevo\data.sah]   (sin nuevo = en el mismo lugar)
run_sah_tool.py restore data.sah
run_sah_tool.py check   data.sah          (formato y archivos fuera del .saf)
run_sah_tool.py fixformat data.sah        (pasa el .sah al formato estándar)
run_sah_tool.py sdatainfo data.sah Item\Item.SData
run_sah_tool.py mkpatch servidor N [--changes data.sah] [--data carpeta] [--loose carpeta] [--delete lista.lst] [--no-ini]
run_sah_tool.py applypatch data.sah psNNNN.patch [--backup [carpeta]]
run_sah_tool.py backuppatch data.sah psNNNN.patch carpeta     (solo la copia, sin aplicar)
run_sah_tool.py patchinfo psNNNN.patch
run_sah_tool.py fixpatch  psNNNN.patch [salida.patch]
run_sah_tool.py pubupdater servidor ShaiyaUpdater.exe
run_sah_tool.py decrypt   archivo.SData salida.SData
run_sah_tool.py encrypt   archivo.SData salida.SData
run_sah_tool.py sdata2csv archivo.SData carpeta
run_sah_tool.py csv2sdata original.SData carpeta_csv salida.SData
run_sah_tool.py sdata2sql archivo.SData salida.sql [replace]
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
  audio.py               datos y forma de onda de .wav, reproductor (MCI de Windows)
  sdata\seed.py          cifrado SEED de los SData
  sdata\schema.py        motor de estructuras (leer/escribir/columnas)
  sdata\formats.py       Item, Monster, Skill, NpcSkill, SetItem, Cash, KillStatus, DualLayerClothes, GuildHouse
  sdata\icons.py         iconos de ítems y skills
  sdata\convert.py       cifrar/descifrar, SData <-> CSV
  sdata\sql.py           consultas para PS_GameDefs y ejecución con pyodbc
  patch.py               parches del updater: crear, publicar, aplicar
  gui\app.py             ventana principal y acciones de los botones
  gui\navtree.py         árbol de carpetas (carga por partes)
  gui\viewer.py          visor de imágenes y texto
  gui\patchdlg.py        ventana "Crear parche"
  updater\core.py        updater: configuración, descarga y aplicación de parches
  updater\window.py      ventana del updater
  gui\winutil.py         icono y enlaces
  gui\player.py          reproductor de sonido
  gui\sdata_editor.py    editor de SData
  gui\convertdlg.py      ventana "Convertir SData"
  gui\cashdlg.py         ventana "Producto" de Cash.SData
  gui\merchantdlg.py     ventana "Mercader" de NpcQuest.SData
  gui\model3d_view.py    ventana del visor 3D
  model3d\               lectura de MON/3DC/3DO/ITM/MLT/SMOD/VANI/3DE/EFT y render por software (port de GX Studio)
  sdata\views.py         pestañas por categoría, nombres de códigos y qué modelo 3D usa cada ítem
  patchfmt.py            lectura tolerante y reparación de parches de otras herramientas
  gui\sqldlg.py          ventana "Generar SQL"
licenses\               licencias de Parsec, shStudio y GX Studio
```

## Créditos
El visor 3D (lectura de modelos/efectos y render por software), las pestañas por categoría y las ventanas de producto y
mercader están portados o tomados de GX Studio. El formato de NpcQuest y del .EFT EF3 sale de Parsec.
El formato de los SData, el cifrado SEED y la lógica de iconos están adaptados de
[Parsec](https://github.com/matigramirez/Parsec) (MIT), [shStudio](https://github.com/1ly4337/shStudio) (MIT) y
[GX Studio](https://github.com/Spelunkern/GX-Studio) (BSD-3). Sus licencias están en `licenses\`.
**Agregar un idioma:** copiá `sahtool\language\en.py`, traducí los textos y sumalo a `LANGS` en `sahtool\i18n.py`.

  updater\window.py      ventana del updater
  gui\winutil.py         icono y enlaces
```
**Agregar un idioma:** copiá `sahtool\language\en.py`, traducí los textos y sumalo a `LANGS` en `sahtool\i18n.py`.
