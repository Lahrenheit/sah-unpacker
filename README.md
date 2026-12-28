# <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup1-4.png" width="50" height="50"/> SAH Unpacker Tool + <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) 
[![License](https://img.shields.io/github/license/Lahrenheit/sah-unpacker?color=6b34db)](LICENSE)
[![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)


**Español** · [English](README.en.md) · [Português](README.pt.md)

Versión actual: **v1.0.77** · Lahrenheit · https://github.com/Lahrenheit/sah-unpacker

Herramienta todo en uno para servidores privados de **Shaiya**: editor de `data.sah` + `data.saf` (cliente clásico, `.saf`
de más de 4 GB), editor de SData, visor 3D, editores de mapas (`.wld` y `.svmap`), base de datos `PS_GameDefs`, creador
de parches y un **updater** propio para los jugadores. En español, portugués e inglés.

**Qué trae**
- Abrir, extraer, añadir, reemplazar, borrar, empaquetar y compactar `data.sah`/`data.saf` (también clientes CN con el índice cifrado), y convertir el `data.spk` del cliente Fawkes a `data.sah`/`data.saf`.
- Editor de SData (Item, Skill, Monster, NpcQuest, Cash, SetItem...) con vistas por categoría, ventanas de edición,
  CSV, JSON, SQL, cambio de episodio y comparación cliente / servidor.
- Visor 3D por software: monstruos, armas, armaduras, personajes completos, animaciones, efectos, efectos de skills,
  mazmorras, capas y objetos del mapa.
- Editor de mapas `.wld` del cliente y `.svmap` del servidor (dibujar áreas, vista 3D de la zona).
- Base de datos: navegar, editar celdas, ejecutar SQL e importar `PS_GameDefs` a los SData del cliente.
- Parches `psNNNN.patch` (crear, aplicar, revertir eventos, reparar los de otras herramientas) y **Shaiya Updater**
  (actualiza el juego, los archivos sueltos y a sí mismo).

Las versiones se numeran de a una (v1.0.1, v1.0.2...). El número está en `sahtool\__init__.py` (`APP_VER`).

## Usar
- **Sin compilar:** doble clic a `run_sah_tool.bat` (o `python run_sah_tool.py`). Necesita Python 3.10+ con tkinter.
- **Crear los .exe:** doble clic a `build_exe.bat` → `dist\SAH_Unpacker_Tool.exe` y `dist\ShaiyaUpdater.exe` (no necesitan Python).
  Busca Python 3.13 → 3.10 (`py -3.13`... luego `python3` / `python`), instala PyInstaller y compila.
  Los dos `.exe` llevan los mismos **detalles** (clic derecho > Propiedades > Detalles): versión, "Lahrenheit" y el enlace del repositorio; salen de `sahtool\__init__.py` (`python -m sahtool.version_info`).
  **Iconos:** ya vienen incluidos: `icon\sah_tool.ico` (SAH Tool) y `updater_skin\icon.ico` (updater).
  Para cambiarlos reemplazá esos archivos; para regenerarlos: `python tools\make_icons.py` (necesita Pillow).

## Botones
| Botón | Qué hace |
|---|---|
| Leer | abre un `data.sah` (el `.saf` tiene que estar al lado, mismo nombre); también un `.patch` o un `data.spk` (Fawkes) |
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
| Editar SData | abre el `.SData` elegido en el editor de tablas (también con doble clic). El doble clic funciona igual en la lista y en el árbol de la izquierda: `.SData` y tablas → editor, `.ITM` / `.MON` / `.MLT`... → Ver 3D, `.wld` → editor de mapa, sonido → reproducir |
| Reparar formato | deja el `.sah` en el formato estándar (ver abajo) |

**Cómo se edita:** Añadir/Reemplazar escriben el archivo nuevo al **final del .saf** y el `.sah` apunta a él (como los parches
oficiales). Antes del primer cambio se guarda `data.sah.bak` y `data.sah.safsize` (tamaño original del `.saf`): Restaurar copia el
`.bak` y recorta el `.saf`, sin duplicar los GB. Mientras exista el respaldo la barra de título dice PARCHEADO.

**Visor:** `.dds` (DXT1/3/5 y sin comprimir), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (con Pillow), textos (`.ini`, `.txt`, `.csv`...)
y la forma de onda de los `.wav`.

**Reproductor** (debajo del visor): elegí un `.wav` (o doble clic para que suene). Play/pausa, stop, barra de posición
(arrastrala para saltar), volumen, *Repetir* y *Reproducir al elegir*. Usa el audio de Windows (MCI), sin instalar nada:
reproduce PCM, ADPCM y MP3 dentro de WAV.

## Herramientas ▾
Botón **Herramientas ▾** (al lado de *Efectos de skills*):

Las herramientas están agrupadas por tarea: **Items y modelos**, **Monstruos y NPC**, **Mapas**, **Misiones y
textos**, **Revisar y buscar**, **Parches, eventos y updater**, **Jugadores y base de datos** y **Servidor**. Arriba,
**Usadas hace poco** tiene las últimas 8 que abriste. **Buscar función** (`Ctrl+Shift+P`, desde cualquier ventana): escribís parte del nombre
(«drops», «monitor», «ranking»...) y Enter abre esa función. **Buscar actualizaciones** revisa si hay una versión
nueva en las releases de GitHub (también lo hace solo una vez por día al abrir el programa y solo avisa si hay una).

**Panel de inicio** (Servidor ▸, y al abrir el programa si falta el cliente o la carpeta del servidor): muestra si está
listo lo que usan las funciones (data.sah, carpeta del servidor, base conectada, carpeta de parches, diagnóstico de la
base, copia diaria, avisos a Discord) con un botón para arreglar cada cosa.

**Manual de usuario:** en `manual\` (al lado del `.exe`) están `Manual_ES.pdf`, `Manual_PT.pdf` y `Manual_EN.pdf`, con capturas del programa; se abre en el idioma del programa desde **Herramientas ▾ → Manual de usuario (PDF)**, desde **Buscar función** o con el botón de la ayuda (F1). `build_exe.bat` lo copia a `dist\manual\`.

**Ayuda (F1):** en cualquier ventana, F1 abre este README en la parte de esa ventana (en el idioma del programa), con
la lista de secciones y un buscador. **Autoprueba del programa** (Herramientas, o `SAH_Unpacker_Tool.exe selftest
data.sah`): revisa Python / Tk / ODBC, que se pueda escribir la configuración, que el data.sah y el .saf se lean,
que cada SData y tabla de modelos se vuelva a armar idéntica, y abre y cierra las ventanas principales sin guardar
nada (también las de NPC, misión, monstruo, skill con sus descripciones, plantillas de iconos, nombres de mapas y
prueba la mejor selección de lapisias); con la base conectada agrega el diagnóstico y abre las tablas de inicio del
servidor. El informe queda en `selftest_FECHA.txt` al lado del `.exe` para
mandarlo si algo falla. **Exportar / importar configuración:** toda la carpeta `config` en un `.zip` (sin la clave
para firmar parches); al importar, la anterior queda en `config_anterior_FECHA.zip`. Los SData del cliente se leen
una sola vez mientras el data.sah no cambie (economía, buscar en todo, la web, la revisión... abren mucho más rápido).

**Configuración portable:** las preferencias, plantillas, comentarios, eventos programados, la conexión guardada (sin
contraseña) y demás quedan en la carpeta `config` al lado del `.exe`, así copiás la carpeta del programa a otra PC con
todo. La primera vez se traen las que había en la carpeta del usuario. La clave para firmar parches sigue en la carpeta
del usuario (es secreta: así no se copia sin querer con el programa).

| Herramienta | Qué hace |
|---|---|
| Texturas: exportar a PNG | las texturas elegidas (o todas las de una carpeta) a `.png`, con la misma estructura de carpetas |
| Texturas: reemplazar con una imagen | elegís un `.png` / `.tga` / `.bmp` (o un `.dds`) y reemplaza la textura elegida. Se comprime igual que la original: mismo formato (DXT1 / DXT3 / DXT5 / sin comprimir) y con mipmaps si los tenía. Avisa si cambia el tamaño o si la imagen tiene semitransparencias y la original es DXT1 |
| Texturas: importar carpeta de PNG | la carpeta exportada, ya editada: reemplaza cada textura que tenga un PNG con el mismo nombre y carpeta |
| Modelos: exportar malla a OBJ / importar OBJ | un `.3DO` (armas, items) o `.3DC` (personajes, armaduras, monstruos) a `.obj` tal cual está en el archivo (y la textura del `.3DO` en `.png`), para editarlo en Blender y volver a meterlo. Al importar se reemplaza la malla: el `.3DO` conserva su textura (y si el `.mtl` trae una imagen, ofrece cambiarla también); el `.3DC` conserva el esqueleto y cada vértice nuevo toma los huesos y pesos del vértice más cercano del original, así sigue la animación. Funciona bien si no lo movés de lugar ni de pose; avisa cuántos vértices quedan lejos de lo original. No hace modelos con esqueleto nuevo ni `.SMOD` |
| ¿Quién usa este archivo? | qué modelos, mapas y efectos (MON, ITM, MLT, MLX, ALT, SMOD, VANI, WLD, EFT, Seff, DG...) nombran al archivo elegido. Sirve antes de borrar o cambiar algo |
| Verificar cliente | referencias rotas (un modelo nombra una textura o malla que no está), sonidos que faltan, items y monstruos cuyo modelo no existe en su tabla, iconos fuera de la hoja u hojas de iconos que faltan, y archivos con datos fuera del `.saf`. En la lista: **Arreglar referencia...** (para lo que falta: copia un archivo de nombre parecido con ese nombre, o pone uno neutro: textura gris o sonido en silencio, en la carpeta donde están los otros archivos de ese modelo) y **Elegir modelo...** (para un item con modelo fuera de su tabla: lista los modelos del `.ITM`, se ven en 3D y se guarda el elegido en `Item.SData`). Las entradas de listas MLX/MLT sin archivo salen aparte, al final: son normales en un cliente recortado |
| Buscar en los SData | un número (ID, tipo, modelo...) o un texto en Item, Monster, Skill, NpcSkill, Cash, SetItem, NpcQuest... Con **Buscar también en los SData del servidor** (si elegiste la carpeta `PSM_Client`) entran los `.SData` de `Bin\Data` (salen como `[servidor] NpcQuest.SData`; se abren sin cifrar y se guardan en su carpeta, nunca se mezclan con los del cliente). Doble clic abre ese SData en la fila encontrada |
| Comparar con otro data.sah | qué se agregó, cambió o falta entre dos clientes (por tamaño o también por contenido) y arma un parche que lleva el tuyo hasta el otro (todo o solo lo elegido). Doble clic en un `.SData` cambiado: qué filas y campos son distintos (A y B). **Traer los elegidos al mío**: copia los archivos agregados o cambiados elegidos del otro cliente al data.sah abierto (queda `data.sah.bak`). Si un `.SData` del otro usa IDs que vos ya tenés con otra cosa, o traerlo entero te haría perder filas que solo tenés vos, avisa cuáles y ofrece **Traer solo las filas nuevas** (se agregan a tu archivo sin tocar las tuyas; también completa lugares vacíos «???») |
| Historial de parches | todo lo que trae cada `psNNNN.patch` publicado (archivos del data.sah, sueltos, delete.lst, updater nuevo) con su fecha. Buscando un nombre se ve qué parches tocaron ese archivo |
| Carpeta de mods → parche | una carpeta con `data\` (como el data.sah), `loose\` (sueltos), y opcional `delete.lst` y `notas.txt`. Cada vez que publicás, el parche lleva solo lo nuevo o cambiado desde la vez anterior (guarda el SHA-256 de cada archivo en `.sahtool_mods.json`) y las notas |
| Eventos | cada evento (Navidad, Halloween...) en `<servidor>\eventos\<nombre>\` con sus archivos (`data\`, `loose\`), novedades y SQL de inicio y fin. **Empezar** guarda los originales del data.sah abierto y publica el parche del evento; **Terminar** publica el que deja todo como antes (y borra lo que el evento agregó). Las fechas son recordatorios: al abrir el SAH Tool avisa si hay que empezar o terminar uno |
| Jugadores conectados | abre la ventana Base de datos y, al conectarse, el monitor de jugadores |
| Traducir: exportar / importar textos | todos los textos de los SData (nombres, descripciones, mensajes de misiones...) a un CSV con un renglón por texto distinto; completás la columna `traduccion` y al importarlo se cambian en todos los SData donde aparecen. Avisa si un texto no entra en la codificación del cliente (cp1252: tildes y ñ sí). También incluye los `.SData` del servidor (`PSM_Client\Bin\Data`: `NpcQuest`, `SetItem`... sin cifrar): un solo CSV traduce los dos lados; los del servidor llevan ` (servidor)` en la columna del archivo y al importar se guardan en su carpeta (queda un `.bak` la primera vez). La columna `aviso` marca los textos que parecen sin traducir (coreano, otro alfabeto o posible inglés). **Exportar solo los textos sin traducir** arma la planilla solo con esos (pregunta a qué idioma traducís: si el cliente queda en inglés, solo busca coreano), y **Ver dónde quedaron textos sin traducir** los lista con archivo, pestaña, fila y campo (doble clic abre la fila) |
| Firma de parches | crea tu clave (Ed25519), muestra la `PublicKey=` para el `ShaiyaUpdater.ini` y firma todo lo ya publicado |
| Preparar reparación del cliente | arma `repair\` en el servidor a partir de un cliente sano, para el **Reparar cliente** del updater |
| Servidor: economía, experiencia, eventos, web ▸ | **Diagnóstico de la base:** qué tablas y columnas de las que usa el programa existen en tu SQL Server y qué funciones andan completas, a medias o no (con el motivo); también la versión de SQL Server y si el usuario puede hacer copias. No lee datos de nadie; **Copiar** copia el informe. **Avisos a Discord:** con la URL del webhook de un canal, publica ahí cuando el monitor ve que se cae o vuelve el servidor, cuando se publica un parche (con las notas) y cuando empiezan y terminan eventos; botón para mandar un mensaje de prueba. **Abrir el juego:** abre `game.exe` (con `start game`, se puede cambiar) de la carpeta del cliente sin pasar por el updater; desde «Probar el parche» también la copia parcheada. **Ítems que no se consiguen:** cómo se consigue cada ítem (NPC, recompensa de misión, lo da un NPC al empezar una misión, tienda y, con la base, qué monstruos lo tiran y con qué chance); lista los que no se consiguen de ninguna forma y los valiosos (de los más caros, de un set o nivel 60+) que se consiguen demasiado fácil; doble clic abre el ítem. **Monitor del servidor:** si ps_login y ps_game aceptan conexiones (puertos 30800 / 30810, se pueden cambiar), si la base contesta y cuántos jugadores hay conectados, cada N segundos, con gráfico y aviso (sonido, la ventana pasa al frente) cuando algo se cae o vuelve. **Respaldar / restaurar personaje:** guarda un personaje (Chars, CharItems, skills, barra de accesos, misiones y, si querés, el banco de la cuenta) en `historial\personajes` y lo devuelve como estaba (sin cambiar nombre ni cuenta; los ítems cuyo ItemUID ya está en otro lado no se repiten; con la copia automática para deshacer; el personaje tiene que estar desconectado). La **página web** puede llevar además un **Ranking**: los 50 mejores por nivel, por muertes PvP y los gremios (sin cuentas de GM). **Buscar exploits de economía:** ítems que un NPC vende más barato de lo que los compra (ganancia sin límite), ítems gratis en un NPC, paquetes gratis en la tienda, misiones cuyos ítems pedidos se compran en un NPC por menos de lo que vale la recompensa, y recompensas de oro o experiencia muy por encima de las misiones del mismo nivel. Con la base, además: los precios del servidor (`PS_GameDefs.Items`) y drops de ítems valiosos (de los más caros, de nivel mucho mayor que el monstruo o de un set) con mucha chance. **Tablas de inicio del servidor (HP/SP/MP, experiencia, items iniciales):** las tablas de `PS_GameDefs` que ps_game lee al arrancar, en pestañas: `StatusDefs` (HP, SP y MP base de cada clase por nivel, con **Fórmula por nivel** = inicio + paso × (nivel − 1) para varias clases y un rango de niveles, y **Multiplicar**), `ExpDefs` (experiencia de cada nivel por modo; dice si los valores son acumulados o por nivel, muestra la otra forma al lado y marca en rojo los niveles que bajan) y `BaseItemsDefs` (con qué items empieza cada raza y clase: agregar por ItemID, quitar, cambiar Count / Slot / Quality y **Copiar a otras razas / clases**). Doble clic cambia una celda; se guarda con el SQL a la vista, en una transacción y con copia para deshacer (idea de GX Studio, adaptada a SQL Server). **Curva de experiencia por mapa:** con `ExpDefs` y la experiencia de cada monstruo (`Mobs`), cuántas muertes hacen falta para subir cada nivel en el mapa con monstruos de nivel parecido donde se sube más rápido (gráfico y tabla); en rojo los niveles sin dónde subir. **Evento de drops / experiencia / oro:** multiplica `MobItems.DropRate` (con el tope de cada casilla), `Mobs.Exp` y `Money1/2`, para todos o un rango de niveles; **Terminar** deja exactamente los valores de antes (también se puede guardar el SQL de inicio y fin para la herramienta Eventos; el servidor lee estas tablas al arrancar). **Página web del servidor:** una carpeta con `index.html`, `data.js` e iconos para subir a tu web: ítems con icono, stats, clases, descripción, quién los vende, sets y misiones; monstruos con nivel, vida, dónde aparecen (con la carpeta del servidor) y qué tiran (con la base); sets y misiones, con buscador. No necesita servidor ni base: es HTML estático. **Calendario de eventos:** el mes con los eventos con parche (Eventos) y los de drops / experiencia / oro; se pueden programar eventos de drops / exp / oro con fecha y hora de inicio y fin, y marcar eventos con parche como automáticos: mientras el programa está abierto empiezan y terminan solos (los de la base con la sesión conectada, el parche de inicio con el data.sah abierto; si el programa estaba cerrado, lo hace al abrirlo). **Resumen semanal del servidor:** cuentas y personajes (nuevos y activos de la semana), conectados, personajes por nivel, clase y raza, oro en circulación (personajes y bancos), los ítems que más hay y quiénes subieron muy rápido (desde el resumen anterior y personajes nuevos con muchos niveles por día); cada resumen queda en `historial\resumen` para comparar con el siguiente. **Copia completa de la base:** `BACKUP DATABASE` de las bases elegidas a una carpeta del equipo del SQL Server guardando las últimas N, ahora o todos los días a una hora (con el programa abierto y conectado), o **Crear tarea de Windows** (un `.bat` con `sqlcmd -E` y el comando `schtasks` para que se haga sola en la máquina del SQL Server, sin guardar contraseñas). **Probar un parche (.patch):** como «Probar sin publicar» (ver Parches) para un parche ya hecho |
| Ficha de item | ponés un nombre o número y muestra todo junto: la fila del cliente con su icono y **Ver 3D**, la fila de `PS_GameDefs.Items` y en qué campos no coincide, cuántos hay en inventarios y bancos, qué monstruos lo tiran y con qué chance por muerte, qué NPC lo vende, en qué quests aparece (la empieza, la pide, hay que juntarlo, premio), en qué paquetes de la tienda (`Cash.SData` y `ProductList`) y en qué sets. La base es opcional (**Conectar base de datos...**). En **Drops de monstruos**, doble clic en un item abre su ficha |
| Comparar cliente con servidor | `Item.SData` contra `PS_GameDefs.Items`, `Monster.SData` contra `Mobs` y `Cash.SData` contra `ProductList`, en los campos que significan lo mismo (los de **Generar SQL**): qué no coincide y qué está en un solo lado. Elegís filas (o ninguna = todas) y: **Servidor → cliente** cambia el SData y lo guarda en el data.sah; **Cliente → servidor...** muestra los `UPDATE` y los ejecuta en una transacción; **Guardar .sql** los deja en un archivo. Los nombres solo si marcás *Comparar nombres* (el cliente puede estar traducido) |
| Archivos sin uso | modelos, texturas y animaciones de `Entity`, `Monster`, `Npc`, `Character`, `Item`, `Effect`... que ningún archivo nombra, con su tamaño, para achicar el cliente (después: compactar). Son candidatos: el juego abre algunos por código (no se listan shaders, alas ni pantallas de login). **Quitar seleccionados** los saca del data.sah (Restaurar los devuelve) |
| Revisar portales y teleportadores | portales de los `world\N.wld` y destinos de los teleportadores del `NpcQuest` que llevan a un mapa que no está en el cliente o a coordenadas fuera del mapa (los mapas con destino 200, de eventos, no se revisan) |
| Ver registro de errores | abre `sah_tool.log`, que está en la misma carpeta que el `.exe`: cada error (SQL, guardar, hilos) con su detalle. Si el programa se cierra de golpe queda además `sah_tool_crash.log`. Mandá esos dos archivos si algo falla. El Shaiya Updater deja el suyo (`shaiya_updater.log`) al lado de su `.exe`, y el registro del panel de GM es `sah_tool_gm.log`. Si esa carpeta no deja escribir, van a la carpeta del usuario |
| Revisión general antes de publicar | todo junto, con un botón: referencias rotas del cliente (hasta 200 por clase), portales y teleportadores, misiones, cliente contra los SData del servidor (si elegiste la carpeta `PSM_Client`), cliente contra la base (si hay una sesión abierta) y textos que no entran en la codificación. Doble clic va al archivo |
| Probador 3D | elegís personaje (raza, sexo y clase) y le ponés casco, pechera, pantalón, guantes y botas de los `.ITM` / `.MLT`, uno por uno o el set entero; se ve en el visor 3D con sus animaciones. También desde el editor de Item.SData (menú Más) con los ítems elegidos |
| Revisar quests | quests del `NpcQuest.SData` que piden o dan items, monstruos, NPC o quests que no existen (contra `Item.SData` y `Monster.SData`). Si elegiste la carpeta `PSM_Client` en **Servidor (PSM_Client)...**, revisa también el del servidor |

Las listas de resultados se filtran, se ordenan por columna y se exportan a CSV. En el **visor 3D** hay además
**Exportar OBJ**: la pose que se ve, con su `.mtl` y las texturas en `.png`, para abrirlo en Blender.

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
| `.MLX` (`Character\<Raza>\humf.MLX`...) | **personaje completo**: cada juego de ropa (torso, piernas, botas, manos) con cara y pelo del primer registro de `<prefijo>_face/_hair.MLT`, y las animaciones de `<prefijo>_action.alt` |
| `.ALT` (`humf_action.alt`...) | las acciones del personaje: cada fila reproduce su `.ANI` sobre el personaje base de esa raza |
| `.ANI` | la animación sobre los modelos de los `.MON` de su carpeta que la usan (o sobre el personaje, si es de `Character`). Lee también `ANI_V2` (EP6) |
| `.DG` | mazmorras completas (octree), y cada textura por separado |
| `.WTR` | agua: cada cuadro de la animación sobre un plano, con tamaño, color e intervalo |
| `.MANI` | rotación de un objeto del mapa (eje y velocidad), con su `.SMOD`/`.VANI` si tiene el mismo nombre |

**Arrastrar** = girar, **rueda** = zoom, **doble clic** = vista inicial. **Girar solo**, **Pausa/Animar**, **Guardar PNG**.
Desde el **editor de SData** también: en `Item.SData` el botón **Ver 3D** abre el arma/pieza/montura del ítem elegido
(para armaduras te deja elegir raza y sexo), en `Monster.SData` el modelo del monstruo (`ModelId`) y en `NpcQuest.SData`
el del NPC (`Model`). Es render por software (numpy): no necesita placa de video ni drivers.
Sin las texturas en el data.sah el modelo se ve gris (las texturas `.jpg` del agua también: no hay decodificador JPG).
**Capas (`.PC`):** cada capa del archivo con su tela (`3DC`), hombrera (`3DC\Static`) y textura del
`cloak\ClothTexture\CLOTH_TEXTHRE_XX.CTL` (en reposo, sin la simulación de tela). Los `.EF2` / `.EF3` sueltos se abren
como `.EFT`.

**Efectos de skills** (botón *Efectos de skills...*, o *Efectos 3D* en el editor de `Skill.SData` con la fila elegida),
como la pestaña *Skill Effects* de effect-renderer (github.com/cupsocino/effect-renderer): filtrar por clase, buscar la
skill, elegir el nivel y verla en 3D: una fila por momento (inicio del casteo, casteo, lanzamiento / proyectil,
secundario, área, impacto) con su `.EFT` y la secuencia de ese nivel. Los nombres salen del `Skill.SData` del cliente.
Qué efecto usa cada skill está dentro de `game.exe`, así que se lee del catálogo de effect-renderer
(`skill_effect_catalogue.json`, de cupsocino), que **viene incluido** (`sahtool\model3d\data\`, y dentro del .exe).
Con **Elegir catálogo...** se puede usar otro (por ejemplo uno más nuevo) y queda recordado.
**Archivos sueltos (como SMOD Viewer):** sin data.sah abierto (o sin nada elegido), **Ver 3D** pide un archivo del disco
(`.smod`, `.mon`, `.3dc`, `.wld`...). Busca las texturas subiendo hasta la carpeta que tiene `Entity`, `Monster`, `Item`...
(un `data\` descomprimido). También se puede abrir directo: `SAH_Unpacker_Tool.exe archivo.smod`.

No asocia ninguna extensión en Windows: los archivos se abren desde el SAH Tool o arrastrándolos sobre
`SAH_Unpacker_Tool.exe`.

## Tablas de modelos y otros archivos del cliente (editor de tablas)
Con **Editar SData** (o doble clic en los que no tienen 3D) se abren en el mismo editor que los SData: buscar, editar
celdas, duplicar/borrar filas, CSV, guardar en el data.sah o como archivo. Sin cambios quedan idénticos byte a byte
(probado con todos los ejemplos de Parsec).

| Archivo | Pestañas |
|---|---|
| `.MON` (MO2/MO4) | **Records** (nombre, 9 animaciones, 4 sonidos, 4-5 efectos, altura) · **Objects** (malla + textura de cada parte, con el registro al que pertenece) |
| `.ITM` / `.IT2` | **Records** (malla, textura, mezcla, formato extendido: color, rotación, escala; muestra el nombre de la malla y la textura) · **Meshes** · **Textures** |
| `.MLT` | **Records** · **Meshes** · **Textures** |
| `.MLX` (MLX1 / MLX2 UTF-16) | juegos de ropa: torso, piernas, botas, manos (textura, malla, número) |
| `.ALT` | acciones: archivo `.ANI`, modo y valores |
| `.Seff` | **Records** · **Effects** (partículas: cantidad, velocidad, textura, color, tamaño...) |
| `.zon` | zonas (`TacticsZone.zon`): posiciones, mapa, descripción |
| `.ENV` | ambiente por hora: colores, cielos, luz, clima |
| `.CTL`, `Emblem*.dat` | texturas de capas y emblemas |
| `.WTR` (agua / clima, el "Weather" de shStudio) | **General** (tamaño, color ARGB, ms por cuadro) · **Frames** (texturas de la animación) |
| `.PC` | física de capas: mallas flexibles y rígidas |
| `DB*.SData` (BinarySData) | `DBItemData`, `DBMonsterText_USA`, `DBTransformModelData`, `DBTransformWeaponModelData`, `DBSetItemData`... Las columnas salen del archivo; cifradas o no |

En `.MON`, `.ITM` y `.MLT` el botón **Ver 3D** abre el registro elegido (la versión guardada en el data.sah).

**Agregar en los `.ITM` (como shStudio):** abiertos desde el data.sah, en el visor hay **Agregar · Duplicar · Editar... ·
Quitar**. La ventana del registro tiene la malla y la textura (lista de las del archivo o un nombre nuevo, que se suma a
**Meshes** / **Textures**) y el brillo (`-1` ninguno, `0` azul, `1` rojo, `2` verde, `3` blanco). Se guarda en el data.sah y
se vuelve a abrir.

**Agregar partes en los `.MLT` (armaduras por raza y sexo):** los mismos botones **Agregar · Duplicar · Editar... ·
Quitar** que en los `.ITM`, con malla `.3DC`, textura y Alpha (0 opaco, 1 con transparencia). El número del registro es
el `Model` de la armadura, y es el mismo en las 16 `.MLT` de esa parte (`huwf_upper`, `humm_upper`, `elwf_upper`,
`demr_upper`...): al agregar uno nuevo, por defecto también se agrega en las otras (con una copia de su pieza) para que
ese Model exista en todas las razas. Avisa si la malla o la textura no están en el data.sah. Arriba se ve cuántas
armaduras usan el archivo y para qué clases, y al elegir un registro qué ítems lo usan.

**Para qué clases es cada arma:** al abrir un `.ITM` se lee el `Item.SData` del cliente y se ve quién lo usa: arriba, cuántos
ítems y de qué tipo, con las clases Light y Fury (por ejemplo `09.ITM` · Light: Ranger · Fury: Asesino); en la tabla, las
columnas **Clases** e **Ítems que lo usan** de cada registro; y al elegir un registro, la lista completa de sus ítems (o
«registro sin usar»). Sale del orden real del cliente, no de una lista fija.

**Filtro (como shStudio)** en las tablas de SData y en `.MON` / `.ITM` / `.MLT`: columna + condición (`=`, `≠`, `>`, `≥`,
`<`, `≤`, contiene, empieza con, entre) + valor; en SData hasta dos condiciones a la vez (por ejemplo `MinLevel` entre 60 y
70 **y** `ItemType` = 1). **Ocultar nombres con ?** saca las filas sin traducir (`???`); queda recordado. Abajo a la izquierda, en negro, se ve cuántas filas quedaron (por ejemplo *Filas encontradas: 381 de 3.423*, sobre el total de la pestaña) y los cambios sin guardar.
Desde el disco: **Ver 3D** sin data.sah abierto también abre estas tablas (`.MLX`, `.ALT`, `.Seff`, `.SData`...).

## Editor de mapas WLD (como WLD Editor)
Doble clic en un `world\NN.wld` (o **Ver 3D** con el `.wld` elegido). Formato tomado de Parsec; abre y guarda los 6 mapas
de prueba de Parsec (campos y dungeons) idénticos byte a byte.
- **Mapa** a la izquierda: el minimapa del cliente (`interface\minimap\NN.tga`) o, si no está, el relieve sacado de las
  alturas. Encima, los objetos de cada capa con su color: edificios, shapes, árboles, pasto, VAni, NPC (con su recorrido),
  portales (con flecha al destino si es el mismo mapa), spawns, áreas con nombre, sonidos, música, efectos, MAni y zonas
  sin monstruos. Cada capa se prende y apaga arriba (pasto y VAni vienen apagados: son miles).
  Rueda = zoom, clic derecho y arrastrar = mover la vista, clic = elegir, **arrastrar = mover** el elegido, doble clic =
  todo el mapa. Abajo se ve X / Y / Z del mouse (Y = altura del terreno).
- **Listas** a la derecha: Objetos (por tipo, con el nombre del modelo y su giro), NPC (con el nombre de NpcQuest.SData),
  Portales (textos, mapa, facción, destino), Spawns, Áreas, Sonidos, Música, Efectos, MAni, Sin monstruos y Modelos (los
  .smod que usa el mapa: cambiar nombre o agregar). Doble clic en una celda = editarla. **Agregar** copia la fila elegida
  al centro de la vista; **Borrar fila(s)**.
- **Exportar / importar alturas:** RAW 16 bits del tamaño exacto (`(MapSize/2+1)²`; avisa si no coincide).
  Altura = valor / 50 − 200.
- **Exportar / importar texturas:** el mapa de capas del terreno como TGA gris 8 bits.
- **Datos del mapa:** layout, archivo de efectos, cielo, nubes, niebla (color y distancias) y capas del terreno.
- **Ver 3D:** abre en el visor el modelo del objeto elegido.
- **Vista 3D de la zona:** el terreno (alturas, con el minimapa como textura) y los objetos colocados (SMOD / VANI) de
  la parte del mapa que se ve en la ventana (hasta 600 x 600 unidades alrededor del centro y los 350 objetos más
  cercanos). Acercá el mapa a la parte que querés ver antes de tocarlo.
- **Dibujar caja:** marcá la casilla, elegí la capa (Spawns, Áreas, Música, Sin monstruos, Portales) y arrastrá un
  rectángulo en el mapa: se crea un elemento nuevo con esa caja (copia el elegido o el último de la capa; la altura se
  ajusta al terreno).
- Guardar en el data.sah (como Reemplazar) o como archivo.
- **Herramientas** (ideas de GX Studio), en las dos filas de arriba del mapa:
  - **Deshacer / rehacer** (↶ ↷, Ctrl+Z / Ctrl+Y) de todo lo que cambia el mapa, también pinceles y máscaras.
  - **Pinceles de terreno:** subir, bajar, suavizar y aplanar (a la altura donde empezás el trazo), con radio, fuerza y
    dureza; el círculo amarillo muestra el pincel.
  - **Pintar capa:** elegís una de las capas de textura del mapa y la pintás; cambia las máscaras de mezcla
    `world\Field\N\N_<sector>_A<capa>.dds` (y la capa dominante de cada punto dentro del `.wld`). Si a un sector le
    falta la máscara de esa capa, se crea.
  - **Pintar luz:** pinta la luz del terreno (`N_<sector>_l.dds`) con el color que elijas. **Luz del sector...**:
    brillo / contraste, importar una imagen o exportarla a PNG.
  - **Ver debajo:** minimapa, relieve, la máscara de la capa elegida o la luz (se actualiza mientras pintás).
  - **Colocar objeto / efecto (clic):** copia el objeto o efecto elegido en el punto donde hacés clic, a la altura del
    terreno. **⟲ ⟳ 15°** gira lo elegido y **Al terreno** lo baja (o sube) al suelo.
  - **Recorrido del NPC (clic):** con un NPC elegido, cada clic agrega un punto a su recorrido; quitar el último o
    borrarlo.
  - Al **Guardar en data.sah** van juntos el `.wld` y las máscaras / luz cambiadas.
- **Zonas de sonido:** pestaña nueva con las cajas y qué sonidos suenan en cada una (índices de la lista de sonidos).
- **Efectos:** columna con el nombre de cada efecto (del `.EFT` del mapa, en coreano como vienen).
- **Datos del mapa:** botón de color para la niebla.
- **Minimapa...:** el minimapa del juego al lado de la vista del terreno actual (alturas, capas pintadas y edificios),
  con una barra para comparar. Los minimapas del juego son dibujos, así que no se «regeneran» solos: si cambiaste el
  terreno, **Guardar vista del terreno (PNG)**, redibujás encima y **Importar imagen como minimapa** (se guarda como
  `interface\minimap\N.tga` igual que el original). Un mapa sin minimapa puede usar la vista tal cual.
- **Herramientas > Mapa WLD nuevo...:** campo plano (256 a 2048) o dungeon vacío; con número y el data.sah abierto se
  guarda como `world\N.wld`.

## Servidor (PSM_Client) y mapas .svmap (como shStudio)
**Archivos .ini del servidor** (Servidor ▸ Archivos .ini del servidor..., o doble clic en el archivo en la ventana
Servidor): ventanas propias con nombres e iconos en lugar de números. Se cambian solo los valores que tocás (el resto
del archivo, con sus comentarios en coreano, queda igual; sin cambios queda idéntico byte a byte), con `.bak` la
primera vez y versión en `historial\servidor`; **Abrir como texto** para lo demás. ps_game los lee al arrancar.
- **`Map.ini`:** dónde empieza cada raza (`[BASE]`) y, por mapa, si es campo o mazmorra, el clima (lluvia / nieve,
  chance, fuerza, duración) y dónde reaparece cada facción al morir; **Ver en el mapa...** muestra el punto en el
  minimapa y un clic lo mueve (la altura se toma del piso).
- **`ChaoticSquare.ini`:** las recetas de síntesis: materiales (hasta 24) y resultado con icono y nombre, chance y el
  ítem de la receta; nueva, duplicar y borrar (renumera `ItemSynthesis_N`).
- **`RewardItem.ini`:** premios por tiempo conectado (cada cuántos minutos, ítem con icono, cantidad).
- **`ItemEnchant.ini`:** chance de encantar con lapisianas de +0 a +20 (arma y armadura, en % además del número) y lo
  que suma cada nivel, con gráfico y cuántas lapisianas hacen falta en promedio para llegar a cada nivel.
- **`Obelisk.ini` / `ObeliskWar.ini`:** las reliquias de cada mapa sobre el minimapa: elegís una reliquia o una
  guardia y un clic la mueve (altura del piso); se cambian los monstruos (neutral / Luz / Furia, con nombre), de quién
  empieza, radio y cantidad, y se agregan o quitan guardias. En **Portales** se cambian los portales de invasión: mapa, id y a qué reliquias
  lleva cada facción (con los nombres de los mapas).
- **`GuildHouse.ini`:** cada valor de la casa del gremio explicado (precio, mantenimiento y mejora por nivel,
  descuentos, lugares del almacén, ranking necesario) y los NPC de cada nivel con su nombre.
- **`ItemRemake4.ini` / `ItemRemake5.ini`:** las recetas de 3 ítems iguales → 1 ítem nuevo, con icono y nombre.
- **`MobCreate.ini`:** los grupos de monstruos con su chance y en qué mapas se usan o no, con el nombre del mapa
  (para ver). `ItemCreate.ini` y `SequenceItemCreate.ini` se siguen abriendo como texto.

**Mapa nuevo (asistente)** (Herramientas ▾ → Mundo y personajes): crea de una vez todo lo que necesita un mapa (del
87 al 99): el `.wld` (campo vacío o copia de otro mapa) y el minimapa en el cliente, el `.svmap` en el servidor (vacío
o copia, con o sin sus monstruos y NPC), `[SET_ZONE_N]` en `Map.ini` (tipo y reaparición en el centro), sube
`MapCount` si hace falta (con `.svmap` de relleno para los números del medio), el nombre en la lista de mapas y, si
querés, un portal de ida desde otro mapa (lugar elegido en el minimapa, niveles y facción), uno de vuelta y un destino
en un Gate-Keeper (en el NpcQuest del cliente y del servidor). Antes de
cambiar nada muestra la lista de lo que va a hacer.

**Battle Zones** (Servidor ▸ Battle Zones..., o desde la ventana de `Map.ini`): las Battle Zones (100-109) vienen
apagadas en Essentials porque `MapCount` es 87. La ventana dice qué tienen y qué falta; **Activar** pone `MapCount` =
110 y un `.svmap` de relleno (copia del 40, como hace Essentials con los mapas sin uso) en cada número que falte, y
**Volver como estaba** deja `MapCount` como antes y saca esos rellenos (quedan como `.removed`). Para que los
jugadores lleguen hace falta un NPC o un portal que lleve ahí. Antes de cambiar nada, el asistente y las Battle Zones
ofrecen hacer una copia de la carpeta del servidor.

**Más herramientas del mundo** (Servidor ▸):
- **Conexiones entre mapas:** todos los mapas en columnas según cuántos saltos hay desde donde se empieza (`Map.ini`),
  con flechas para los portales de los `.svmap`, los destinos de los Gate-Keepers (según dónde está puesto el NPC) y,
  si querés, la reaparición. Clic en un mapa muestra adónde va y de dónde llega; doble clic abre el `.svmap`. Abajo,
  los problemas: mapas a los que no se llega, portales o destinos a mapas que no existen en el servidor o en el
  cliente, Gate-Keepers con destinos que no están puestos en ningún mapa y Battle Zones apagadas.
- **Revisar mapas del servidor:** todos los `.svmap` (en segundo plano): monstruos que no existen en `Monster.SData`,
  NPC que no existen en `NpcQuest.SData`, cosas fuera del mapa, NPC y destinos de portales bajo tierra (con el `.wld`
  del cliente), portales a mapas que no existen o fuera del mapa de destino y áreas de monstruos vacías. Doble clic
  abre el mapa en ese lugar.
- **Niveles por mapa:** nivel mínimo, máximo y promedio de los monstruos de cada mapa (contando cuántos hay de cada
  uno), los que más hay, un gráfico de todos los mapas ordenados por nivel y los niveles que no tiene ningún mapa.
- **NpcQuest: cliente contra servidor:** los NPC y misiones que están en uno solo de los dos `NpcQuest.SData` o que son
  distintos (con los campos que cambian); se copian las filas elegidas de un lado al otro (el del cliente se guarda en
  el data.sah cifrado como estaba; el del servidor con `.bak`).
- **Copias de la carpeta del servidor:** un `.zip` con fecha de todo `Bin\Data` en `historial\servidor_copias`;
  **Restaurar** primero copia lo que hay ahora.
- **Arreglos con un clic** en Revisar mapas del servidor: **Sacar NPC que no existen**, **Subir al piso** (NPC y
  destinos bajo tierra), **Borrar áreas vacías** y **Marcar números especiales...** (los mapas 117/118/200 u otros que
  los portales usan con otro sentido, para que no se avisen más). Pregunta antes y ofrece copia de la carpeta.
- **Teletransportes:** todos los destinos de todos los Gate-Keepers en una tabla (NPC, mapa donde está puesto,
  destino con nombre, X/Z, costo y si el punto cae bien). Elegís filas y ponés un costo, lo multiplicás o lo dejás
  gratis; **Guardar** escribe los dos `NpcQuest.SData` (cliente y servidor).
- **Cantidad de monstruos:** multiplica cuántos monstruos salen en cada área, en los mapas elegidos y solo para
  monstruos de un rango de niveles, con vista previa antes/después; guarda los `.svmap` con `.bak` y versión.

**Lugares con nombre** (Herramientas ▸): los nombres de zona que el juego muestra al pasar por un lugar (los puntos y
regiones del `.wld` del cliente y su texto en `world\N.txt`). Se ven sobre el minimapa; clic mueve el elegido,
**Agregar con un clic** pone uno nuevo, se cambia el nombre o se borra. Guarda el `.wld` y el `.txt` en el data.sah.
Útil para darle nombres a los mapas nuevos 87–99.

**Parche con lo que cambió** (Herramientas ▸): lista los archivos del data.sah nuevos o cambiados desde el último
parche que hiciste con el programa (o desde el `data.sah.bak` si todavía no hiciste ninguno). **Crear parche con
estos** los copia a `historial\parche_pendiente\fecha` y abre Crear parche con esa carpeta cargada; **Marcar como ya
publicado** empieza a contar de nuevo desde ahora.

**Página web del servidor:** nueva pestaña **Mapas** con el rango de niveles de cada mapa, a qué mapas se va y los
teletransportes con su costo (hace falta la carpeta del servidor).

**Revisar mapas del servidor** ahora también avisa (reglas del servidor, como las revisa Data Studio): áreas de
monstruos que son toda pared o están fuera del mapa (no aparece nada), más de 50 de un mismo monstruo en un área
(más de 10.000 es un error: el servidor los crea todos al arrancar), guardias que empiezan en una pared (no se mueven)
y zonas de reaparición sin caja o con una caja de menos de 1 de ancho (el servidor falla cuando alguien muere ahí).
**Cantidad de monstruos** nunca pasa de 10.000 por lugar y avisa cuando quedan más de 50.

**Poner monstruo en el mapa** (Servidor ▸, o **Poner en el mapa...** en la ventana de un monstruo): elegís el
monstruo, el mapa, el tamaño y la cantidad y hacés clic en el minimapa; el área se agrega al `.svmap`. Al costado se
revisan los pasos: que esté en el `Monster.SData` del cliente y en `PS_GameDefs.Mobs` con el mismo MobID (**Revisar en
la base...**), que tenga drops en `MobItems`, que el lugar se pueda pisar, que no sean demasiados y el nivel comparado
con el del mapa. **Monstruo nuevo copiando este...** lo agrega al final del `Monster.SData` del cliente con otro nombre
y abre el SQL que lo copia en `Mobs` y `MobItems` con el MobID nuevo (todas las columnas y los drops del original).

**Arma nueva desde un modelo** (Herramientas ▸ Items y modelos, o **Arma nueva con esta fila...** en el visor 3D de un
`.ITM`): elegís una fila del `.ITM` (con **Solo filas sin usar**), el tipo, de qué arma se copian las estadísticas,
el nombre, la descripción, el nivel, los números, la facción y las clases. El icono se arma solo desde el visor 3D
(en diagonal, con giro, inclinación, rotación y luz) sobre el **fondo vacío de la hoja** de ese tipo (o un marco o
transparente) y va a una celda libre de la hoja del juego; también se guarda en una **plantilla propia**
(`plantillas_iconos\NN tipo.png` al lado del `.exe`, por ejemplo `09 Hoja corta.png`) que crece con cada arma de ese
tipo y queda en la lista de plantillas de la ventana de iconos, sin tocar las hojas ni las plantillas originales.
La fila va al `Item.SData` del cliente (siguiente ItemTypeId libre) y se abre el SQL para `PS_GameDefs.dbo.Items`.

**Modelos sin usar (.ITM / .MLT)** (Herramientas ▸ Items y modelos): las filas de los `.ITM` de armas y de los `.MLT` de
armaduras (juntadas por parte y lado: Luz = Human/Elf, Furia = DeathEater/Vile; los trajes cuentan como usados) que
ningún item usa, para hacer piezas nuevas sin tocar las que existen, y los items que apuntan a una fila que no existe
(no se ven). Doble clic = verla en 3D. **Importar filas de otro...** (en el visor 3D de un `.ITM` / `.MLT`) agrega al
final las filas de otro archivo (de una carpeta o de otro data.sah) que no están (misma malla, textura y brillo =
misma fila), sin cambiar ni renumerar las que ya están, y suma las mallas y texturas que falten.

**Regalos: AP e items** (Base de datos ▸, o **Regalos...** en el panel de GM): AP (`Users_Master.Point`, se suma o se
resta sin bajar de 0) o un item a una cuenta, un personaje, un gremio, todas las cuentas, los conectados, una facción o
las cuentas con un personaje desde cierto nivel (opción **Sin GMs ni baneados**). Los items van al banco de la cuenta
partidos en montones de lo que entra en un lugar (`Items.Count`); a un solo personaje desconectado, también al
inventario. Antes se ve el SQL; queda en el registro de GM con su copia para deshacer.

**Limpiar registros de la base** (Base de datos ▸): `PS_ChatLog.dbo.ChatLog` y `PS_GameLog.dbo.ActionLog` con
cuántas filas, cuánto ocupan y las fechas; borra lo anterior a N días en tandas (cada una se confirma sola, con
**Parar**) o vacía la tabla, y después achica los archivos de la base (`DBCC SHRINKDATABASE`).

**Con la base:** al pasar del cliente al servidor, los nombres más largos que la columna (`MobName` 40 letras...) se
cortan y se avisa; el `Weaponvalue` de las skills (el cliente guarda un byte y la base hasta 900) ya no pisa el valor
grande de la base. Al borrar un NPC del medio del `NpcQuest.SData` avisa que el servidor los numera por lugar, y el
NPC avisa si tiene más de 100 misiones en una lista.

**Arma, escudo o armadura nueva desde un modelo:** además de los `.ITM` de armas, ahora los escudos (`19.ITM`) y las
armaduras: se elige la parte y la facción (por ejemplo «Pechera · Luz», los 8 `.MLT` de esa parte) y la fila; avisa si
la fila no está en todos los `.MLT` y cuáles usan los trajes. **Sugerir números para el nivel** propone ataque,
defensa, vida, requisitos y precios para el nivel puesto, en línea entre los items de ese tipo de nivel más bajo y más
alto. **Dirección** (↗ o ↘) y **Dar vuelta** acomodan el arma en el icono. **Iconos de varios items...** arma iconos
nuevos desde el modelo para los items elegidos de ese tipo, de una vez (en celdas libres o en la suya).

**Modelos sin usar:** **Asignar otro modelo...** arregla los items que apuntan a una fila que no existe: elegís la fila
(viéndola en 3D) y se guarda el `Item.SData`.

**Revisar mapas del servidor ▸ Revisar contra la base...:** los monstruos puestos en los `.svmap` que no están en
`PS_GameDefs.Mobs` (el servidor no los crea) y los que no tienen drops; doble clic abre el mapa en esa área.

**Importar items / monstruos de otro cliente** (Herramientas ▸ Items y modelos / Monstruos y NPC): elegís otro data.sah y se listan los items
(o monstruos) que no tenés. Se importan sin reemplazar nada: los items en su mismo número si está libre, con su
modelo (`.ITM`: misma fila si la tenés, si no se agrega con sus mallas y texturas), su icono (el mismo dibujo si ya
lo tenés, si no en una celda libre) y el SQL para `PS_GameDefs.Items`; los monstruos al final del `Monster.SData` con
su modelo del `monster.MON` (con mallas, texturas y animaciones) y un SQL que los crea en `Mobs` copiando uno tuyo de
nivel parecido y poniéndole los números del cliente (sin drops).

**Borrar un NPC sin romper la numeración:** al borrar un NPC del medio del `NpcQuest.SData`, **Sí** mueve el último
NPC de ese tipo a ese lugar y actualiza todo lo que apunta a él: las misiones, el otro `NpcQuest.SData` (cliente ↔
servidor), los `.svmap` del servidor (y saca el NPC borrado) y `GuildHouse.ini`.

**Limpiar registros ▸ Automático:** todos los días a una hora deja solo los últimos N días (con el programa abierto y
la base conectada), o **Crear tarea de Windows...** arma `limpiar_registros.bat` e `instalar_tarea_limpieza.bat` para
la máquina del SQL Server (con `sqlcmd -E`, sin guardar contraseñas).

**Editor de .svmap:** la caja elegida tiene esquinas para agrandarla o achicarla con el mouse, muestra sus monstruos
arriba y doble clic sobre un área de monstruos abre la lista para poner varios.

**Regalos ▸ Historial de regalos...:** cada regalo dado (fecha, qué, cuántas cuentas) y **Deshacer el regalo**, que
vuelve atrás uno entero (todas las cuentas a la vez).

**Diagnóstico de la base:** además de revisar tablas y columnas, ahora **prueba de verdad** las consultas de cada
función (regalos, gremios, conectados, banco, chat, registros, duplicados, mapas contra la base) solo leyendo y con
valores que no existen; si una falla, muestra el mensaje de SQL Server (qué columna o tabla falta). El informe
también se guarda solo como `diagnostico_<fecha>.txt` al lado del `.exe` (como el de la Autoprueba,
`selftest_<fecha>.txt`): si algo falla en tu servidor, mandá esos dos archivos.

**Historial de cambios** (Herramientas ▸ Revisar y buscar): todo lo que cambió el programa, lo más nuevo primero, en
un solo lugar: archivos del data.sah (cada guardado guarda cómo estaban antes), archivos del servidor (.svmap, .ini,
NpcQuest), cambios de la base (con su SQL para deshacer) y borrados de NPC. **Volver atrás** deja ese cambio como
estaba (los archivos que ese cambio agregó no se borran: se avisa). Se guarda en `historial\cambios` (los últimos 300).

**Misiones importadas con su NPC:** al importar misiones de otro cliente se puede elegir el NPC que las da y el que
las recibe: quedan en sus listas (InQuests / OutQuests) y con su NPC de inicio y fin, en el cliente y en el servidor.

**Armar el parche al terminar:** después de importar items / monstruos / misiones, crear un arma o armadura,
arreglar modelos, importar filas de `.ITM` / `.MLT` o hacer muchos iconos, pregunta si armar ya el parche con lo que
cambió (Parche con lo que cambió).

**Depósito de la tienda: por qué no aparece un item** (Panel de GM ▸ pestaña del banco ▸ «Revisar por qué no
aparece...»): muestra qué tabla usa (`PS_GameData` o `PS_UserData`, y si la otra también tiene filas de la cuenta),
si la cuenta está en uso, y cada item con lo que haría que el juego no lo muestre: ItemID que no existe en
`PS_GameDefs.dbo.Items`, lugar repetido o fuera de 0–239, o más cantidad de la que entra en un lugar. También ejecuta el mismo procedimiento que usa el juego
(`usp_Read_User_StoredPointItems`) y avisa si no lee lo mismo. **Arreglar
lugares y cantidades** lo corrige (con copia para deshacer). Importante: el servidor (ps_dbAgent) tiene el depósito
de la cuenta en memoria mientras está en uso y un rato después; lo que se agrega a la base en ese momento no se ve
hasta salir del juego del todo y volver a entrar (o reiniciar ps_dbAgent). Al dar items ahora se parte en montones de
`Items.Count` (los que no se apilan van de a uno), se revisa que el ItemID exista y se avisa si la cuenta está en uso.
Los items del depósito de la tienda se sacan en el NPC del banco de la tienda, no en el almacén común.

**Paquete de contenido** (Herramientas ▸ Items y modelos): exportar items, monstruos, sets, productos de la tienda o
misiones a un `.zip` con todo lo que usan (modelo `.ITM` / `.MLT` / `.MON`, mallas, texturas, animaciones, hoja de
iconos) e importarlo en otro cliente sin reemplazar nada (pasa por «Importar de otro cliente» con esas filas ya
elegidas, a números libres y con el SQL para la base). Sirve para pasar contenido del servidor de prueba al real.

**Historial de un item** (Herramientas ▸ Jugadores y base de datos, o desde Items duplicados): por qué manos pasó un
item según `PS_GameLog.dbo.ActionLog`, por ItemUID (ese item) o ItemID (todos los de ese tipo), con buscar por nombre.
En negrita cada cambio de personaje. **Nombres de las acciones** lista los ActionType de la última semana con un
ejemplo de cada columna para ponerles nombre (vienen nombrados 114 = venta a NPC y 116 = intercambio).

**Qué entra y sale de la economía** (Herramientas ▸ Jugadores y base de datos): cuántas veces pasó cada tipo de
acción por día con gráfico y aviso cuando un día se dispara (más de 3 veces lo normal de la semana anterior), los
items que más se movieron en cada tipo (doble clic: su historial) y el oro total de personajes + bancos a lo largo del
tiempo (una foto por hora como mucho al abrir la ventana, más las del Resumen semanal), con aviso si salta más de 20 %.

**Cambios en masa con fórmula** (Herramientas ▸ Items y modelos): filtrar items por tipos, nivel, facción, clase, set
o nombre y aplicar a un campo `+10%`, `-10%`, `x2`, `+5`, `-3` o `=100`, con redondeo y vista previa; se guarda en el
data.sah (queda en el Historial de cambios) y arma el SQL para la base. (La edición masiva del editor de SData sigue
igual.)

**Mapa de cadenas de misiones** (Herramientas ▸ Misiones y textos, o botón en «Cadena de misiones»): cada cadena
dibujada de izquierda a derecha; en rojo las cortadas, las que ningún NPC da y las vueltas, en naranja los saltos de
más de 10 niveles. Las misiones sin traducir (`????`) y los `PreviousQuestId` 9999 / 65535 no cuentan como error.

**Revisión rápida** (Panel de inicio): en segundo plano revisa si el NpcQuest del cliente y el del servidor coinciden,
si hay cambios del data.sah sin parche y hace cuántos días se hizo la última copia de la base (lee `msdb`); al abrir el
programa deja un aviso en la barra de estado si algo falta.

**Autoprueba:** ahora también abre el Historial de cambios, Cambios en masa, Paquete de contenido, Importar de otro
cliente, Regalos programados y el Mapa de cadenas de misiones; con la base, Regalos, Historial de regalos, Ver el chat,
Items duplicados, Limpiar registros, Historial de un item y Economía (todo solo leyendo).

**Regalos en espera** (Herramientas ▸ Jugadores y base de datos, o «En espera» en Regalos): si al dar AP o items la
cuenta está en uso, el servidor (ps_dbAgent) no lo vería; ahora queda en espera y se entrega solo cuando la cuenta
lleva 20 minutos fuera del juego (el programa revisa cada minuto con la base conectada). Vale para Regalos, los regalos
programados y «Dar item» del Panel de GM (pregunta: en espera o igual ahora). Se pueden cancelar o entregar ya.

**Sanciones** (Panel de GM ▸ Banear, o Herramientas ▸ Jugadores y base de datos ▸ Sanciones): ban con motivo y
duración (1 hora, 1, 3, 7 o 30 días, o para siempre). Queda en `historial\sanciones.json` con quién, cuándo, por qué
y el Status anterior; al vencer se levanta solo. Muestra las cuentas con la misma IP (`Users_Master.UserIp`) y el
Panel de GM avisa si la cuenta está baneada o comparte IP con una baneada.

**Jugadores raros** (Herramientas ▸ Jugadores y base de datos): con `ActionLog`, personajes que hacen un tipo de
acción más de 5 veces lo normal, con acciones en 18 horas o más de un día, o que ganaron mucho oro desde la foto del
día anterior. Ordenados por rareza; doble clic abre el Panel de GM. Solo lee.

**Simular el mapa** (Drops por monstruo): qué items salen en N horas en un mapa o área, repartiendo las muertes según
cuántos hay de cada monstruo en el `.svmap`, con multiplicador para simular un evento de drops.

**Evento armado en un paso** (Herramientas ▸ Parches, eventos y updater): x experiencia / x drops / x oro durante N
horas + regalo a los conectados al empezar, programado todo junto (con aviso en Discord); en «Eventos armados» se
cancela o se repite la semana siguiente.

**Logs del servidor** (Herramientas ▸ Servidor): los registros de `ps_dbAgent`, `ps_game`, `ps_login` y los demás
(carpeta `Log` al lado de `Data` del servidor, o la que elijas). Errores en rojo, filtro por texto (cuenta,
procedimiento) y explicación de los errores conocidos (tabla o columna que falta, fecha mal escrita, fila repetida,
permiso, conexión...). La Revisión rápida avisa si hubo errores en las últimas 24 horas.

**Revisión del item** (Ficha de item): arriba de la ficha, si el item está en el Item.SData del cliente, en
`PS_GameDefs.dbo.Items` con los mismos valores (y en el Item.SData del servidor si existe), si tiene modelo y si
tiene icono: lo típico de un item que está en la base pero el juego no muestra.

**Nueva cuenta** (Panel de GM, al lado de Buscar): crea una cuenta común o GM en `Users_Master` (la contraseña no
se guarda en el programa); sirve para probar como jugador.

**Mover de mapa** (Panel de GM, con un personaje elegido): cambia `Chars.Map` y la posición; al elegir el mapa usa el
punto de aparición de la facción del personaje (del `.svmap` del servidor). El personaje tiene que estar fuera del juego.

**Ficha de jugador** (Herramientas ▸ Jugadores y base de datos, o en el Panel de GM): una cuenta y sus personajes en
una sola ventana: AP, facción, Status, sanciones, misma IP, inventario, depósito de la tienda, regalos (dados y en
espera), últimas acciones y chat.

**Probar las copias de la base** (Herramientas ▸ Jugadores y base de datos): `RESTORE VERIFYONLY` de la última copia
de cada base y, si se pide, restaurarla como `<base>_prueba`, contar tablas y filas y borrarla. La Revisión rápida
muestra hace cuánto se probaron.

**Bot de Discord** (Discord ▸ Bot de comandos, opcional): en un canal, `!conectados`, `!top`, `!evento` y, para los
IDs autorizados, `!regalo <cuenta> <n> AP` o `!regalo <cuenta> <ItemID> [cantidad]` (los de cuentas en uso quedan en
espera). Pide los mensajes por HTTPS cada 5 segundos mientras el programa está abierto; el token se guarda en tu
carpeta de usuario (`.sah_tool_discord_bot_token.txt`), no en la configuración.

**Ajustes:** minutos de espera de los regalos (Regalos en espera), "veces lo normal" de Jugadores raros, y en
Sanciones «Baneadas sin anotar» para darle motivo y fecha de fin a las cuentas con `Status = -5` de antes.

**Filas de armadura en todos los .MLT:** «Importar filas de otro...» en un `.MLT` pregunta si hacerlo en los 8 `.MLT`
de esa parte y facción: agrega las filas que faltan en todos con el **mismo número** (empareja antes los más cortos) y
suma las mallas y texturas. «Importar items de otro cliente» lo usa para las armaduras que no tenés.

**Iconos:** **Contorno** (para que las armas finitas se lean) y **Zoom %** en el armado del icono.

**Monstruos importados:** opción de copiar los drops del monstruo tuyo de nivel parecido.

**Deshacer borrados de NPC** (Servidor ▸): cada borrado con «mover el último a su lugar» guarda copia de todo lo que
toca (los dos `NpcQuest.SData`, los `.svmap` y `GuildHouse.ini`) y desde acá se deja todo como estaba.

**Ver el chat** (Base de datos ▸, o desde Limpiar registros): buscar en `ChatLog` por texto, personaje, mapa, tipo y
fechas, lo más nuevo primero, y **Exportar .csv**. Solo lee.

**Items duplicados** (Base de datos ▸): el mismo ItemUID en más de un lugar (inventarios, bancos, depósitos de gremio),
con el item, dónde está, el dueño y la cuenta; doble clic abre el panel de GM. Solo lee.

**Regalos programados:** **Programar...** en Regalos guarda el regalo (a quién y qué) para darse solo una vez, todos
los días o un día por semana a una hora (con el programa abierto y la base conectada); queda en el historial y se
puede deshacer. Nuevo destino: **Los N mejores por nivel** (sin GMs).

**Importar sets, productos de la tienda y misiones de otro cliente** (Herramientas ▸ Items y modelos / Misiones y textos): lo que no tenés, sin
reemplazar nada; avisa si usan items, monstruos o NPC que no están. Los productos traen el SQL para `ProductList`; las
misiones van al `NpcQuest.SData` del cliente y del servidor, y las encadenadas siguen apuntándose entre sí.

**Copiar y pegar entre mapas:** en el editor de `.svmap`, **Copiar** (Ctrl+C) lo elegido (área de monstruos, NPC,
portal, zona de reaparición...) y **Pegar** (Ctrl+V) en ese u otro mapa abierto, donde está el mouse.

**Versiones de los archivos del servidor:** cada vez que el programa guarda un archivo de `PSM_Client` (SData,
`.svmap`, `.ini`, textos traducidos...) queda una versión con fecha en `historial\servidor` (las últimas 60; la primera
vez también la original). Botón **Versiones...** en la ventana Servidor: qué cambió desde una versión (SData) y
**Volver a esta versión** (lo actual también queda guardado).

**Densidad de monstruos** (casilla arriba del mapa del `.svmap`): mancha de calor con cuántos monstruos hay en cada
zona (verde = pocos, rojo = muchos). **Resumen del mapa**: áreas con monstruos, total, tipos distintos, rango de niveles
(de `Monster.SData`), zonas vacías y los monstruos que más aparecen.

1. Abrí el cliente con **Leer** (data.sah): de ahí salen el minimapa, el relieve del `.wld` y los nombres.
2. **Servidor (PSM_Client)...** → elegí la carpeta `PSM_Client`. El árbol es como el de shStudio:
   - **Cliente > Shortcuts:** Cash, Skill, Item, DualLayerClothes, SetItem, Monster, NpcSkill y NpcQuest `.SData`, más
     `monster.MON` y `npc.MON` del data.sah abierto (doble clic: editor de SData, que guarda en el data.sah, o visor 3D).
   - **Servidor:** `PSM_Client\Bin\Data` (AI, Lua, Map, los `.ini` y los `.SData` del servidor).
   - **Bases de datos > PS_GameDefs:** doble clic abre la ventana Base de datos.
3. Doble clic:
   - `Map\NN.svmap` → editor del mapa del servidor: el mapa con monstruos (áreas), NPC (con sus puntos), portales (con
     flecha al destino), spawns, áreas con nombre y escaleras; listas para editar como en el editor WLD; arrastrar para
     mover. En **Monstruos**, doble clic en la columna Monstruos abre la lista del área (MobId + cantidad) con todos los
     monstruos del `Monster.SData` del cliente para agregar. **Ver 3D** muestra el monstruo o NPC elegido.
     Sin cliente abierto se ve la máscara de paso del propio `.svmap` y sin nombres.
     **Escaleras vs .wld:** las escaleras del `.svmap` tienen que ser las del grupo Objects del `.wld` del cliente, en el
     mismo orden (en los mapas oficiales el punto es la posición del objeto); si no coinciden (se agregó o movió una
     escalera en el `.wld`), en el juego puede no poder subirse. Compara y ofrece copiarlas del `.wld` (idea de GX Studio).
     **Dibujar caja** (como en shStudio): marcá la casilla, elegí Monstruos, Spawns, Áreas o Zonas seguras y arrastrá un
     rectángulo en el mapa. Un área de monstruos nueva abre enseguida la lista para elegir los monstruos.
     **Vista 3D de la zona:** terreno y objetos del `World\NN.wld` del cliente en la parte visible.
     **Zonas seguras:** si junto al `.svmap` (o en las carpetas de arriba) hay un `SafeZones.INI` (lo usan algunos
     servidores, como GX World; el de Shaiya original no lo tiene), se ven y editan las zonas de ese mapa (nombre,
     facción protegida Light/Fury/Both, 4 vértices; arrastrar para mover) y **Guardar zonas seguras** reescribe solo las
     secciones cambiadas (queda `.bak` la primera vez).
   - `.SData` del servidor (`NpcQuest.SData`, `KillStatus.SData`, `SetItem.SData`...) → el editor de SData.
   - `.ini`, `.txt`, `.lua` → editor de texto (mantiene la codificación y los saltos de línea).
4. Se guarda en el archivo del servidor; la primera vez queda `archivo.bak`. Reiniciá `ps_game` para que tome los cambios.

**SData de cliente y de servidor no se mezclan.** Los del cliente (dentro del data.sah) van cifrados con SEED, salvo
`GuildHouse`, `KillStatus` y `PriestTalk`; los del servidor (`PSM_Client`) van sin cifrar.
- El editor muestra arriba **CLIENTE** o **SERVIDOR** y siempre guarda con el mismo cifrado que tenía el archivo:
  uno del servidor se guarda en el servidor sin cifrar (**Guardar en el servidor**), uno del cliente en el data.sah cifrado.
- Si con **Añadir**, **Reemplazar** o **Convertir SData > Meter en data.sah** metés en el cliente un `.SData` con el
  cifrado cambiado (por ejemplo uno copiado del servidor), avisa y ofrece dejarlo como el del cliente (cifrado igual
  que el original).

**Comparar cliente y servidor** (botón en la ventana Servidor, como el "Rules in sync" de GX Studio): elegí un `.SData`
del servidor (o de los Shortcuts del cliente) y compara su contenido descifrado con el del otro lado, fila por fila:
- arriba dice si están **en sincronía** (mismo contenido, solo cambia el cifrado) o cuántas filas difieren;
- una pestaña por tabla (Merchants, Gate-Keepers, Quests...) con las filas distintas (amarillo), solo en el servidor
  (celeste) o solo en el cliente (rosa); abajo, campo por campo qué tiene cada lado (también los ítems de un mercader);
- datos generales distintos (p.ej. `QuestLinks` de NpcQuest) aparecen aparte;
- copiar **filas elegidas** o **todo** de un lado al otro: el servidor queda sin cifrar (con `.bak` la primera vez) y
  el cliente cifrado dentro del data.sah (se vuelve atrás con Restaurar).
Qué está en los dos lados: `NpcQuest`, `SetItem`, `KillStatus`, `GuildHouse`. `Item`, `Monster`, `Skill`, `NpcSkill` y
`Cash` son solo del cliente: el servidor usa las tablas de `PS_GameDefs` (por eso el editor genera el SQL). Los `.MON`
y modelos también son solo del cliente.
Los 10 `.svmap` de prueba de Parsec se abren y guardan idénticos byte a byte.

## Base de datos
**Copia automática antes de cambiar la base:** antes de cada `UPDATE` / `DELETE` / `INSERT` del panel de GM (y de
subir filas desde el editor de SData) se leen las filas que se van a tocar y se guarda el script que las deja como
estaban en `historial\base\` al lado del `.exe` (las últimas 200). La ventana del resultado tiene **Deshacer** (lo
ejecuta, y eso también deja su copia) y **Abrir carpeta de copias**. Lo que no se puede copiar (sentencias raras) queda
anotado en el `.sql` como AVISO.

**Base de datos...** (o el botón en la ventana Servidor): IP del SQL Server, usuario y contraseña (o autenticación de
Windows) → **Conectar**. Lista las bases (elige `PS_GameDefs`) y sus tablas con la cantidad de filas; doble clic en una
tabla muestra sus filas (las primeras 100 / 1000 / 10000...). Abajo de la consulta se puede escribir cualquier SQL y
**Ejecutar** (si no es un SELECT pide confirmación), buscar en el resultado y **Exportar CSV**. Necesita pyodbc
(`build_exe.bat` lo incluye), TCP/IP habilitado en el SQL Server y el puerto 1433 abierto en la VM.
La contraseña no se guarda en disco.

**Sesión (como shStudio):** después de conectarte una vez, la conexión queda abierta mientras el programa esté abierto:
el editor de SData, el panel de GM, la ficha de item, **Ejecutar en el servidor** e **Importar de la base** la usan sin
volver a pedir la contraseña (que vive solo en memoria). Abajo en la ventana principal se ve `data.sah: ... · Base: ...`
con **Conectar base / Desconectar**. La base es SQL Server (como la de Shaiya), no SQLite.

**Editar celdas:** con una tabla abierta desde la lista, marcá **Editar celdas** y hacé doble clic en una celda: Enter
hace el `UPDATE` en la base al instante (Esc cancela; `NULL` deja la celda vacía). La fila se busca por su clave primaria
(o la columna identity); si la tabla no tiene clave, por todos sus valores, y solo se cambia si hay exactamente una fila
así. Las columnas de la clave no se editan. El resultado de una consulta escrita a mano no se edita.

**Importar de la base a un SData del cliente** (como GX Studio): en el editor de `Item`, `Monster`, `Skill`, `NpcSkill` o
`Cash` → **Importar de la base...**. Lee `PS_GameDefs.dbo.Items / Mobs / Skills / ProductList` (o un CSV exportado desde
esta ventana con **Desde CSV...**) y muestra la lista de cambios (fila, campo, valor en el SData → valor en la base)
antes de aplicar:
- Solo cambian las filas que ya existen en el SData (Item por Type + TypeID, Monster por MobID, Skill por SkillID +
  SkillLevel, Cash por ProductCode). Las de la base que no están se cuentan y se ignoran.
- Se usan las mismas columnas que **Generar SQL**, al revés. En Monster solo las que significan lo mismo en cliente y
  servidor (nivel, HP, IA, tamaño, elemento, movimiento, ítem de quest).
- Los nombres solo si marcás **Incluir nombres** (el cliente puede estar traducido).
- Un valor que no entra en el campo del cliente (p.ej. `NormalStep = 300` en un byte) se avisa y no se cambia.
- Después se guarda el SData como siempre: se cifra igual que el original. Solo para SData del cliente.

**Panel de GM, drops y backup** (botones de la ventana Base de datos, o **Herramientas ▾**, que abre la ventana y
los muestra al conectarse). Todo cambio se muestra como SQL antes de ejecutarse y va en una transacción: si algo
falla, no se cambia nada. Al terminar aparece el resultado (✓ con cuántas filas cambiaron, o ✗ con el error) y el SQL
ejecutado, con **Guardar .sql...** y **Copiar** (también en Cliente → servidor). Antes de usar una columna se fija si existe en tu base.
- **Panel de GM:** buscar cuentas por usuario, personaje o UserUID; ver sus personajes (raza y clase con nombre),
  el inventario de cada uno y el banco de la cuenta, con los nombres de los items. Acciones:
  - **Dar item:** elegís el destino.
    - **Inventario del personaje elegido:** lo agrega a `CharItems` en el primer lugar libre (bolsas 1 a 5), con la
      durabilidad máxima del item y el `ItemUID` que da la función `dbo.ItemUID()` de la base (si no existe, el mayor
      + 1). El personaje tiene que estar **desconectado**: el juego no ve un item agregado así hasta que vuelve a entrar.
    - **Banco de la cuenta:** `UserStoredPointItems` (en `PS_GameData`, o en `PS_UserData` según el servidor). No
      aparece en el inventario: el jugador lo retira hablando con el **NPC banquero**, pero solo en servidores que usan
      ese depósito. En los que la tienda entrega directo al inventario (como Essentials) no se ve en el juego: usá
      *Inventario*. Doble clic en un item de la pestaña **Banco de la cuenta**: cambiar la cantidad, **pasarlo al
      inventario** del personaje elegido (desconectado) o **quitarlo**.
  - **Cambiar nivel** (avisa si el personaje figura conectado), **facción** (avisa si la cuenta ya tiene
    personajes), **puntos (AP)**, **banear** (`Status = -5`) y **desbanear**.
  - **Editar un item** (doble clic en el inventario): las **lapisias** `Gem1` a `Gem6` (lista con los nombres de
    `Items` Type 30; las casillas que el item no tiene, según `Items.Slot`, quedan apagadas), los **stats extra**
    (STR, DEX, REC, INT, WIS, LUC, HP, MP, SP) y el **encantamiento** de `CraftName` (armas 00-20, armaduras y escudos
    50-70), la **cantidad** y la **durabilidad** (`Quality`, con el máximo del item). Muestra el `UPDATE` antes de
    hacerlo y avisa si el personaje está conectado (el juego pisaría el cambio al salir). En el banco, doble clic
    cambia la cantidad.
    **Guardar .sql...** escribe la configuración completa del item como `UPDATE` (o la agrega al final de un `.sql` que
    ya tenías) para correrla después. **Plantillas ▾** guarda las lapisias, stats y encantamiento con un nombre y los
    pone en otro item con un clic: primero las del mismo item (★), después las del mismo tipo y las demás; si el item
    nuevo tiene menos casillas, avisa cuántas lapisias no entraron. Quedan en `config\sah_tool_item_presets.json` y se
    pueden exportar / importar para pasarlas a otra PC.
    **Mejor selección de lapisias...** pone en las casillas las lapisias que más suben el stat de la clase: Luchador /
    Guerrero STR, Defensor / Guardián REC, Ranger / Asesino DEX, Arquero / Cazador LUC, Mago / Pagano INT,
    Sacerdote / Oráculo WIS (la clase sale del item si es de una sola; si no, del personaje elegido; el stat se puede
    cambiar y se recuerda por clase). Solo usa lapisias que van en ese tipo de item: en armas las que el juego marca para
    armas (`Reqlevel` = 1 en las lapisias), en armaduras y escudos las que no son solo de armas, las de casco solo en
    cascos, las de accesorios solo en accesorios (eso lo dice la descripción del cliente: abrí el data.sah en la ventana
    principal) y respeta el nivel mínimo del item («solo items de nivel 31 o más» = `ReqInt` de la lapisia). En
    armaduras y escudos que no son preelementales (`Attrib` = 0) se puede elegir **Fuego, Agua, Tierra o Viento**: va
    primero la lapisia de elemento de defensa de nivel II (si no existe, la de nivel I). Muestra cómo queda y el total
    (+250 WIS...) antes de ponerlas; después se guarda como siempre.
- **Drops de monstruos:** las 9 casillas de `PS_GameDefs.dbo.MobItems` de cada monstruo (Grade y chance; casillas
  1-6 en porcentaje, 7-9 por millón) y la lista de items de cada Grade. Reiniciá `ps_game` para que los use.
- **Drops por mapa** (como GX Studio): en la ventana de drops, **Mapa** + área de monstruos del `.svmap` del
  servidor lista esos monstruos; elegís varios (Ctrl / Mayús + clic) y **Aplicar a los elegidos** les pone las 9
  casillas de la grilla (solo cambia lo distinto, con el SQL para revisar antes).
- **Simulador de drops** (en la ventana de drops; también dice cuánto oro da venderlo todo al NPC, con los precios de `Items.Sell`, y la ficha de ítem dice cuántas muertes hacen falta para que salga con 50 % y 90 % de probabilidad): *Simular muertes* con lo escrito en las casillas, aunque no esté guardado. Muestra para cada casilla y cada item cuántos se esperaban y cuántos salieron (cada casilla tira con su chance y el item sale al azar entre los de ese Grade).
- **Backup:** `BACKUP DATABASE` de una base (o de todas las `PS_*`) a un `.bak` en una carpeta **del servidor**
  (por defecto la de backups del SQL Server). También se ofrece antes de ejecutar un SQL en modo *reemplazar*.
- **Jugadores conectados:** quién está conectado (cuenta, personaje, nivel, raza, clase, mapa), cuántos por mapa y un gráfico de las últimas 24 h / 7 días. Se actualiza cada 30 s; el gráfico se arma con lo que se ve mientras la ventana está abierta.
- **Registro de GM:** cada cambio del panel de GM y de drops queda anotado (fecha, servidor, qué y el SQL) en `sah_tool_gm.log` (al lado del .exe); botón **Registro de GM** en el panel.
- **Backups diarios** (en la ventana de backup): arma `backup_shaiya.bat` (backup con `sqlcmd` y borra los de más de N días) e `instalar_tarea_backup.bat` (crea la tarea programada de Windows). Se copian a la VM y el segundo se ejecuta una vez como administrador. SQL Express no trae el Agente de SQL Server: esta es la forma de tenerlos.

## Cliente CN (data.sah con el índice cifrado)
Como **CN_Client_Decryptor**: algunos clientes chinos traen el índice del `data.sah` cifrado (XOR en largos, cantidades,
offsets, tamaños y nombres; el `.saf` no está cifrado). El SAH Tool lo detecta solo al **Leer**: lo abre, extrae, agrega,
reemplaza, aplica parches y guarda **manteniéndolo cifrado**, para que ese cliente lo siga leyendo. Al abrirlo avisa y
ofrece **Reparar formato**, que lo deja descifrado en formato normal (lo mismo que hace CN_Client_Decryptor con
`decrypted.sah`; queda `data.sah.fmtbak`). También el updater actualiza un cliente CN sin descifrarlo.
Línea de comandos: `cndecrypt data.sah [decrypted.sah]` y `cnencrypt data.sah [salida.sah]` (el `.saf` es el mismo).

## Cliente Fawkes (data.spk)
El cliente Fawkes trae todo en un solo `data.spk`: índice y datos cifrados con AES-128-GCM y comprimidos con zstd. A
diferencia del `data.sah` normal, ahí no están los nombres de los archivos, solo un hash de cada uno. Las claves salen
de una clave fija que está en el cliente, así que se lee sin conexión y en cualquier PC.

**Leer** → elegí el `data.spk` y se abre la ventana **data.spk**:
- **Convertir a data.sah:** crea un `data.sah` + `data.saf` normales (por defecto en `data_spk\` al lado del `.spk`) y
  los abre acá. Desde ahí funciona todo como con cualquier cliente: ver, extraer, 3D, editor de SData, mapas, parches.
- **Extraer a carpeta...:** lo mismo que hace `spk.py`: cada archivo en su carpeta.

**Nombres:** el `.spk` solo guarda `HMAC(ruta)`, así que el nombre se recupera probando rutas:
- la **lista incluida** (51.152 nombres, la de Freeyia más la de la build 53127 de josettttt), que según Freeyia nombra
  ~98,5 % de los archivos del cliente actual;
- **listas tuyas** (texto, una ruta por línea, como `names.txt`);
- las rutas que aparecen dentro de **game12.exe** (si está al lado del `.spk` se elige solo);
- **referencias dentro de los archivos** ya nombrados (un `.MLT` nombra sus `.3DC` y `.dds`...);
- **completar números** (`set_001.dds` → `set_002.dds`...), opcional porque tarda más.

Los que quedan sin nombre van a `raw\NNNNN_hash.ext` (la extensión sale del contenido) y se listan en
`data_sin_nombre.csv` con su tipo, tamaño y formato (`DDS 256x256 DXT5 mips=9`, `TGA 108x42 24bpp`...), con las
notas de la lista de pendientes de Discord y las de un CSV tuyo (**Notas**, columnas `hash` y `nota`).

Es solo lectura: el SAH Tool no vuelve a armar un `.spk`. Necesita los módulos `cryptography` y `zstandard`
(`build_exe.bat` los instala y los mete en el `.exe`; sin compilar: `pip install cryptography zstandard`).
Línea de comandos: `spkinfo`, `spk2sah` y `spkunpack` (ver abajo).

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
Las tablas muy grandes (por ejemplo Item.SData) muestran 2000 filas por página, con **◀ ▶** abajo a la derecha: la
búsqueda, los filtros, el contador y la edición masiva siguen usando todas las filas encontradas, e ir a una fila
(Ctrl+G, buscar en todo, doble clic en una lista) muestra su página sola. Así la tabla abre más rápido y Tk no tiene
que crear decenas de miles de filas de una (eso podía cerrar el programa).

Seleccioná un `.SData` y tocá **Editar SData** (o doble clic). Descifra el SEED, detecta el formato y el episodio y muestra
las tablas:

| Archivo | Tabla |
|---|---|
| `Item\Item.SData` | ítems (EP5 / EP6 / EP6.4), con su icono de `interface\icon\` |
| `Monster\Monster.SData` | monstruos |
| `Skill.SData`, `Skill4`, `Skill5`, `NpcSkill.SData` | skills por Id y nivel, con icono |
| `SetItem`, `Cash`, `KillStatus`, `DualLayerClothes`, `GuildHouse` | sus registros |

- **Doble clic en una fila** abre su ventana de edición (como shStudio). **Ctrl + doble clic**, **Mayús + doble clic** o
  **F2** editan solo la celda (Enter guarda, Esc cancela). Valida el rango de cada número. Las filas cambiadas quedan en
  amarillo. Columnas `#`, `SkillId`, `Nivel`: solo lectura.
- **Item.SData:** la ventana es la de shStudio / GX Studio según el tipo: **arma** (ataque «hasta», elemento, alcance,
  velocidad, absorción), **armadura / escudo / capa** (defensa, resistencia, elemento y ajuste de capa en las pecheras),
  **accesorio**, **montura** (asientos, espera) y **consumible** (ítem de misión, chance de drop, skill que usa y su
  nombre, efecto, grupo de espera con sus segundos). En todas: color del nombre (paleta del juego), clases con el nombre
  de su facción, bonus, # stats y máximo de OJ, ítem de mejora, grupo de drop, apilable, durabilidad, precio y
  restricción (cuenta / personaje). **Material de mejora (Enhancement)** (armas, armaduras, escudos, capas y accesorios: es `ReqLuc` = ID del ítem, tipo × 1000 + TypeID): lista con los materiales que ya usa el cliente, **Buscar ítem...** para cualquier otro, y avisa si el ID no existe; si la descripción nombra el material viejo («Enhancement : Natura Feeler») lo cambia por el nuevo. Acordate de subir el cambio a la base (`Items.Reqluc`). **Todos los campos...** abre la lista completa.
- **Skill.SData / NpcSkill.SData** (Toon y Noss Skills): la ventana muestra la skill con **todos sus niveles**: arriba lo
  común (facción, modo, pestaña, tipo, estado, icono, clases), que se aplica a todos los niveles; abajo una tabla con un
  nivel por fila y solo las columnas que usa esa familia (como GX Studio). Doble clic en una celda para cambiarla.
  **Todos los campos del nivel...** abre la lista completa de ese nivel.
  **Se puede usar con:** las armas con las que anda la skill (`NeedWeapon1`-`15` y escudo, con **Todas / Ninguna**) y
  **Requiere: … o …** (`Weapon1` / `Weapon2`). **Descripciones por nivel...** muestra el texto de cada nivel con los
  números que no coinciden con su valor en rojo (por ejemplo «aumenta el ataque en 276» con Bonus arma = 20): para cada
  número que cambia entre niveles busca la columna que más veces coincide con él. Se puede escribir ahí, **poner los
  valores en el texto**, **poner los números del texto en los valores** o **copiar el texto del primer nivel a todos**
  con sus números. El botón dice ⚠ y cuántos niveles no coinciden. **Más ▾ → Descripciones que no coinciden con los
  valores** lo revisa en todo el Skill.SData (doble clic abre la skill). Idea de GX Studio.
- **Arriba a la derecha** se ve si hay data.sah y base conectados (como shStudio). Al **Guardar en data.sah** un Item,
  Skill, NpcSkill o Cash sin base conectada, avisa que el servidor va a seguir con los datos viejos y ofrece conectar y
  subir los cambios; con la base conectada pregunta si subir también las filas cambiadas a `PS_GameDefs`.
- **Buscar** filtra por cualquier columna. A la derecha: icono, nombre, descripción y valores del elegido.
- **↶ / ↷ (Ctrl+Z / Ctrl+Y):** deshacer y rehacer los últimos cambios (celdas, Editar fila, producto, mercader, duplicar, borrar, CSV, JSON, importar de la base).
- **Item nuevo...** (Item.SData): se parte de un item parecido, se le pone nombre, descripción, icono (**Elegir icono...** muestra todos los iconos de ese tipo, con los libres marcados y quién usa cada uno; **Importar imagen...** arma uno nuevo) y modelo (con Ver 3D), y se crea con el siguiente ItemTypeId libre. Si el tipo ya tiene sus 255 lugares, usa uno sin usar (nombre vacío, «???», «Bug»). Después abre el SQL para PS_GameDefs con ese item.
- **Set de ítems** (SetItem.SData, doble clic): las 13 piezas con icono y nombre, elegidas con el buscador de ítems
  (en rojo si no existen), y el texto del bonus por cantidad de piezas puestas.
- **Ventana de monstruo** (Monster.SData, doble clic, como en GX Studio): nombre, **modelo por nombre** de
  `monster.MON` con **>>** (vista 3D), nivel, vida, AI, elemento, escala, tamaño, movimiento y los **3 ataques con el
  nombre de la habilidad** de `NpcSkill.SData` (0 = ataque normal) y su animación. A la derecha, si hay sesión de base
  abierta (o con **Conectar...**), lo que dice el servidor en `Mobs` (nivel, HP, experiencia, oro, ataques con nombre;
  avisa si el nivel no coincide con el del cliente), que se pueden cambiar ahí mismo y **Guardar en la base...** (con
  el SQL a la vista y copia para deshacer; **Nivel y vida del cliente →** los copia), y los **drops** de `MobItems`
  con los ítems de cada grado.
  **¿Dónde aparece?** (las áreas de los `.svmap` del servidor que tienen ese MobID; doble clic abre el mapa en esa
  área) y **Editar drops...** (la ventana de drops con ese monstruo). El resto, en **Todos los campos...**.
- **Revisar todas las misiones** (NpcQuest.SData, menú Más): lo mismo que **Revisar misión...** para todas a la vez
  (en segundo plano), con los errores primero; doble clic va a la misión. No cuenta las que no tienen nombre o solo
  «???». Los monstruos que salen en una reliquia cuentan como que aparecen.
- **Cadena de misiones** (NpcQuest.SData, menú Más): qué misión abre a cuál (misión previa y siguiente de cada
  resultado), con NPC de inicio y fin, niveles, monstruos a matar y recompensas con nombre; en rojo lo que apunta a
  algo que no existe. Doble clic = ir a la misión en la tabla.
- **Cartel del ítem como en el juego** (Item.SData, Ctrl+T o menú Más): nombre con su color, nivel, clases, ataque /
  defensa, bonus, ranuras, precio y la descripción con los colores `{cN}` y los saltos aplicados. Sigue a la fila
  elegida mientras está abierto.
- **Crear línea de ítems** (Item.SData, menú Más): elegís los ítems base (por ejemplo las piezas de un set para todas
  las clases) y se crea una copia de cada uno con el siguiente ItemTypeId libre de su tipo: reemplazar parte del nombre
  (y en la descripción), prefijo / sufijo, nivel + N, stats + %, precio + %, model + N, color del nombre y material de
  mejora. Vista previa antes de crear; Ctrl+Z deshace todo. Opcional: abrir el SQL para `PS_GameDefs`.
- **Balance de stats** (Item.SData, menú Más): gráfico de ataque / defensa / HP / stats según el nivel, por tipo de
  ítem, con la curva del resto y en rojo los que se van de la curva (tolerancia regulable). Doble clic = ir a la fila.
- **Comentarios por fila** (Ctrl+K o menú Más): una nota tuya en cualquier ítem, NPC, misión... («lo cambié por el
  evento de Navidad», «falta probar»). No va al juego: se guarda en `config\sah_tool_row_notes.json` (por archivo,
  cliente y servidor separados, y por el ID de la fila, así sigue en su fila aunque agregues otras). Las filas con
  comentario salen en verde, el comentario aparece arriba del detalle y la búsqueda también lo encuentra. **Ver
  comentarios** lista todos los del archivo.
- **Balance entre clases** (Item.SData, menú Más): el mejor ataque de arma y la mejor defensa (casco + pechera +
  pantalón + guantes + botas + escudo) que cada clase puede tener en cada nivel, por facción y modo, en un mismo
  gráfico (también relativo al promedio de las clases) y una tabla cada 10 niveles con ▼ donde una clase queda por
  debajo del 85 % del promedio.
- **Plantillas de filas** (menú Más, en las tablas que crecen: NPC y misiones de NpcQuest, ítems, monstruos...):
  **Guardar fila como plantilla** con un nombre y **Nueva fila desde plantilla** (se agrega después de la elegida; si el
  ID ya está usado recibe el siguiente libre). Cada pestaña tiene las suyas (`config\sah_tool_row_templates.json`) y no se
  usa una plantilla de otro formato o episodio.
- **Historial de versiones** (menú Más): cada vez que guardás un `.SData` queda una copia con fecha en la carpeta
  `historial` al lado del `.exe` (cliente y servidor aparte, hasta 60). Se puede comparar una versión con lo abierto
  (qué filas y campos cambiaron) o volver a ella (con Ctrl+Z para deshacer).
- **Filas marcadas:** Ctrl+M marca / desmarca las filas elegidas (quedan en azul y se recuerdan); F4 / Mayús+F4 va a la
  siguiente / anterior.
- **Teclas rápidas** (menú Más): Ctrl+S guardar, Ctrl+F buscar, Ctrl+E ventana de edición, Ctrl+D duplicar,
  Ctrl+B editar en bloque, Ctrl+T cartel, Ctrl+G ir a una fila (# o ItemID), Ctrl+M / F4 marcas.
- **Iconos (Elegir icono...)**, también desde la ventana del item (clic en el icono): la lista de todos los iconos del tipo,
  como shStudio. Verde punteado = libre (el fondo vacío de la hoja, sin items), gris = dibujado pero sin item; abajo dice
  qué items usan el elegido. **Icono nuevo desde una imagen** (PNG, TGA, BMP, DDS, JPG): se recortan los bordes vacíos, se
  achica a 32x32 promediando (sin pixelar ni deformar), se centra con el margen que elijas y se pega sobre una base: el
  **fondo vacío de la hoja** (el marco que traen las celdas libres, como los iconos del juego), un marco generado
  (oscuro, azul, rojo, verde), transparente o **cualquier icono de la lista** (clic derecho → usar como base). Se ve la
  vista previa grande y en tamaño real, y se guarda en la celda libre elegida (o la primera libre) de la hoja en el data.sah.
  - **Plantilla de iconos ▾ → Importar plantilla de iconos...**: una imagen con muchos iconos (un pack descargado, la hoja
    de otro cliente, una que armaste vos). Se parte en celdas (32 px como el juego; si los iconos son de otro tamaño, 64, 48...,
    se detecta por los bordes entre iconos, o se cambia en el mismo menú, y se achican a 32x32) y arriba, en **Ver:**, se pasa de **Hoja del juego** a la
    plantilla. Clic elige, Ctrl/Mayús + clic elige varios. **Usar este icono** lo copia a un lugar libre de la hoja y se lo
    pone al item; **Agregar los elegidos a la hoja** copia varios de una vez a los lugares libres (desde el libre que
    tengas elegido). Las últimas plantillas quedan en el mismo menú.
  - **Hoja ▾ → Exportar la hoja como PNG** / **Cambiar la hoja entera por una imagen** / **por la plantilla**: para
    editar la hoja completa afuera y volver a cargarla, o pasar a otro set de iconos de una vez. Si el tipo tiene dos
    hojas (por ejemplo `01` y `101` en las espadas) pregunta cuál. Avisa cuántos items usan esa hoja; el original
    sigue en `data.sah.bak` (Restaurar).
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
  **Clic derecho en una pestaña** filtra por **clase** (en Light: Luchador, Defensor, Ranger, Arquero, Mago, Sacerdote;
  en Dark: Guerrero, Guardián, Asesino, Cazador, Pagano, Oráculo), con *que no lo use ninguna otra clase* o *solo esta
  clase*, por **raza** (Humano / Elfo, Deatheater / Vail), por **parte** (casco, armadura, pantalón, guantes, botas; en las
  pestañas Gears), por **tipo de arma** (en Light / Dark Weapons: espada de una o dos manos, hacha, armas dobles, lanza,
  maza, martillo, daga, espada corta, jabalina, báculo, arco, ballesta, garra, escudo; solo los que hay en esa pestaña) y por **modo que pide** (Fácil, Normal, Difícil, Ultimate). Sirve para encontrar un ítem sin saber el
  nombre; se combina con *Buscar*. La pestaña filtrada muestra ▼ y abajo se ve el filtro.
- **Ordenar:** clic en el encabezado de cualquier columna (ItemTypeId, MinLevel, Name...) ordena de menor a mayor (▲),
  otro clic de mayor a menor (▼) y el tercero vuelve al orden original. Los números se ordenan como números (2 antes que
  10) y se combina con los filtros y *Buscar*. Funciona en todos los SData.
- `Skill.SData`: **Todos · Toon Skills · Noss Skills**, con icono y el nombre del tipo (`21 · Unique Hit Attack`).
- `Cash.SData`: pestañas por bolsa (**EXP & More · Buffs · Character & Fun · Gear & Upgrades · Hidden**). Doble clic o
  **Editar producto...** abre la ventana del producto: nombre, código, descripción, bolsa, precio, icono y los 24 ítems del
  paquete con el nombre de cada uno; **Buscar ítems...** busca en `Item.SData` y lo pone en la casilla elegida.
- `NpcQuest.SData` (EP5 y EP6): **Merchants · Gate-Keepers · Blacksmiths · ... · Quests**. Doble clic en un mercader (o
  **Editar mercader...**) abre la ventana del mercader: tipo, a quién vende, mensaje de bienvenida, ítems que vende y la
  lista de ítems para agregar (filtro por tipo, nivel, facción y buscador). Se **arrastran** los ítems de la lista de la
  derecha a la de la izquierda (o dentro de la lista para ordenarlos; arrastrar afuera los quita), con nivel, precio y
  facción a la vista. En rojo los de la otra facción, en naranja los repetidos y en amarillo los de precio 0 o que el NPC
  compra más caro de lo que vende. **Ordenar por tipo y nivel**. Se guarda idéntico byte a byte si no cambiás nada.
  Arriba también están la **cara** y el **modelo** del NPC por nombre, con **>>** para verlo en 3D.
- **Ventana de NPC** (NpcQuest.SData, doble clic en cualquier NPC que no sea mercader, como en GX Studio): la **cara**
  (`interface\NpcFace\<modelo>.tga`; el ▾ abre todas las caras y elegir una cambia el modelo), nombre, facción, el
  **modelo por nombre** de `npc.MON` con **>>** (vista 3D), cuánto y a qué velocidad se mueve y el mensaje de bienvenida.
  En los Gate-Keepers, la **tabla de destinos** (nombre, mapa, X, Y, Z, costo) con avisos si uno cae fuera del mapa,
  bajo tierra o en un mapa que el cliente no tiene, y **Ver y marcar en el minimapa...**. Abajo, las **misiones que da**
  (`InQuests`, empiezan en este NPC) y **las que recibe** (`OutQuests`, se entregan acá) con su nombre: **Agregar...**
  (lista de misiones con buscador), **Quitar** y doble clic abre la misión; avisa si una misión dice que empieza o se
  entrega en otro NPC. **¿Dónde está?...** dice en qué mapas del servidor está puesto (doble clic abre el `.svmap`
  en ese NPC) y **Poner en el mapa...** lo agrega a un `.svmap` (o lo mueve si ya está) con un clic en el minimapa.
  El resto de los campos sigue en **Todos los campos...**.
- **Ventana de misión** (NpcQuest.SData, pestaña Quests, doble clic): en pestañas. **General:** nombre, niveles,
  facción, dificultad, clases y sexo, grupo, misión anterior (con nombre y buscador), tiempo límite y **quién la da y
  quién la recibe** con la cara del NPC, cómo empieza / termina y **Elegir NPC...**. **Objetivos:** ítems a juntar
  (con icono y nombre), monstruos a matar (con nombre), muertes PvP e ítems de inicio; **...** busca el ítem o el
  monstruo. **Recompensas:** cómo se da (siempre la primera, el jugador elige 1 de N, o la que cumple la condición) y
  cada opción (★ = usada) con experiencia, oro, hasta 3 ítems con icono, misión siguiente, condición y mensaje al
  terminar. **Textos:** resumen, lo que dice el NPC al ofrecerla, recordatorio y respuesta alternativa. El resto, en
  **Todos los campos...**. **Revisar misión...** avisa si el NPC que la da o la recibe no existe, no la tiene en su
  lista o no está puesto en ningún mapa del servidor; si un monstruo a matar no aparece en ningún `.svmap`; si nadie
  tira un ítem a juntar (por `QuestItemId` o, con la base, por su grado); si una recompensa no la puede usar ninguna
  de las clases de la misión, y si la misión anterior o siguiente no existe.
- **Nombres de mapas** (Herramientas ▾ → Mundo y personajes): ni el cliente ni el servidor traen una lista número →
  nombre, así que viene cargada la **lista de mapas de Shaiya Essentials** (EP6.4: 0 Raigo/Karis, 1 Erina, ..., 64
  Oblivion Island, 70 Kanos Illium, 100-109 Battle Zones). Si el `Map.ini` tiene un comentario en `[SET_ZONE_N]` o
  `world\N.txt` nombra un solo lugar, también se usa. Doble clic en Nombre pone el tuyo (en azul, se guarda en
  `config`) e **Importar lista (.txt)** carga una lista tuya (líneas `0= Raigo`, `75 - Pantanassa`, `100 to 109 -
  Battle Zones`). Muestra si cada mapa es campo o mazmorra (`Map.ini`), los destinos de los Gate-Keepers y los
  lugares de cada mapa, y marca los números libres para mapas nuevos (87-99: desde el 110 el juego no muestra
  minimapa ni nombre; **Mapa WLD nuevo...** propone uno libre y avisa si elegís 110 o más). Los nombres se ven en los
  destinos de los NPC, el mapa de destinos, la lista de `.svmap` del servidor, los drops por mapa, ¿Dónde aparece?,
  los conectados por mapa, Revisar misión y los editores de `.ini` del servidor.
- **Destinos en el mapa** (NpcQuest.SData, pestaña Gate-Keepers, menú Más): los destinos del teletransportador elegido
  sobre el minimapa de cada mapa (o el relieve del `.wld` si no tiene); clic en el mapa = mover el destino ahí con la
  altura del terreno. Avisa si un destino queda fuera del mapa, bajo tierra, muy en el aire o en un mapa que el cliente
  no tiene.
- **Diseñar misión** (NpcQuest.SData, menú Más): nombre, niveles, facción, modo, NPC que la da y que la recibe, qué hay
  que hacer (matar hasta 2 monstruos, juntar o entregar hasta 3 ítems, o hablar con un NPC), recompensa (experiencia,
  oro y hasta 3 ítems) con **Sugerir según el nivel** (mediana de las misiones del mismo tipo de nivel parecido,
  ajustada por cuántos hay que matar o juntar) y los textos. Lo demás se copia de la misión más común de ese tipo, la
  nueva queda enganchada a los NPC (InQuests / OutQuests) y, si pusiste una anterior, sigue a esa. Con **Agregarla
  también** se agrega con el mismo Id al otro NpcQuest (el del servidor si abriste el del cliente, o al revés); ese
  archivo se guarda junto con el que tenés abierto cuando lo guardás (si deshacés la misión antes, no se agrega).
- Códigos con nombre: facción (`2 · Light`), bolsa del Cash, tipos de skill.
- `Item.SData` también tiene la pestaña **Grades**: los ítems con grado de drop (Grade > 0), ordenados por grado.
- En la lista principal, al elegir un `.SData` se ve si está cifrado (SEED) o no.

**Ventanas de edición (Editar fila...)** — como los editores de shStudio y GX Studio. Elegí una fila y tocá
**Editar fila...** o Enter; en `NpcQuest` también con doble clic (Gate-Keepers, NPCs y Quests; los mercaderes tienen su
ventana propia). La fila se muestra por secciones:

| SData | Secciones |
|---|---|
| Item | Identidad · Requisitos · Combate · Bonus · Tienda y otros |
| Skill / NpcSkill | Identidad · Requisitos · Tipo · Costo y tiempos · Daño · Habilidades · Curación y defensa |
| Monster | ventana propia (arriba); **Todos los campos...**: Identidad · Movimiento · Ataques |
| NpcQuest: Gate-Keepers | NPC · Destino 1-3 (mapa, X/Y/Z, nombre, costo) · Quests que da / recibe |
| NpcQuest: NPCs | NPC · Quests que da / recibe (`InQuests` / `OutQuests` como `1, 2, 3`) |
| NpcQuest: Quests | ventana propia (arriba); **Todos los campos...**: Quest · Clases · Grupo y tiempo · Inicio · Objetivo · Textos · Recompensa 1-6 (EP5: 3) |
| SetItem | Set · Piezas (13) · Bonus |
| DualLayerClothes, Cash | sus campos (Cash también con los 24 ítems) |

- Los códigos son listas con nombre (elemento, velocidad de ataque, tipo de NPC, facción, tipo de quest, stats de las
  habilidades, armas, etc.); se puede escribir otro número igual.
- Al lado de cada ID aparece el nombre del ítem / monstruo / NPC / quest y se actualiza al escribir.
- Los textos largos (descripción, mensajes) van en cuadros grandes. Los campos que no entran en ninguna sección van a
  **Otros**.
- **OK** valida todos los valores antes de cambiar algo; si uno está fuera de rango no se cambia nada. **Ver 3D** abre el
  modelo del ítem / monstruo / NPC.

**Más ▾** (en el editor):
- **Edición masiva:** elegís filas (las visibles, con la búsqueda puesta, o las elegidas) y hasta 3 condiciones (`ItemType = 1`, `MinLevel ≥ 40`, el nombre contiene...), y cambiás una columna en todas: `= valor`, `+ − × ÷` (se ajusta al rango del campo) o reemplazar / agregar texto. Vista previa de cada cambio; se deshace con Ctrl+Z.
- **Exportar JSON / Importar JSON** (como Parsec): el archivo completo en JSON (también lo que no son filas, como
  `QuestLinks`; los bloques binarios van como `{"$hex": ...}`). Al importar se valida todo antes de cambiar nada; los
  textos que no cambiaron conservan sus bytes, así que exportar e importar sin tocar deja el archivo idéntico (probado
  con todos los SData, MON, ITM, MLX, Seff y DB*.SData). Sirve para cualquier tabla del editor.
- **Convertir episodio** (Item EP5 / EP6 / EP6.4, Skill y NpcSkill EP5 / EP6, NpcQuest EP5 / EP6): los campos que el
  otro episodio no tiene se pierden y los nuevos quedan en 0; los que cambian de tamaño (p.ej. `Range`) se ajustan.
  Skill de EP6 a EP5 conserva 9 niveles de 15. En NpcQuest los mensajes de finalización pasan de un formato al otro.
  Pasar a un episodio mayor y volver deja el archivo idéntico. El resultado queda abierto sin guardar.
- **Exportar descifrado.**

## Tema claro / oscuro / sistema
**Tema** (al lado de Idioma, a la derecha de Buscar): **Claro**, **Oscuro** o **Sistema** (sigue el modo de Windows,
Configuración ▸ Personalización ▸ Colores, y se revisa cada minuto). Cambia todas las ventanas abiertas y las que se
abran después, incluidos los textos de colores, las listas y los dibujos (mapa de misiones, gráficos); se recuerda
para la próxima vez.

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
**Probar sin publicar** (en la ventana Crear parche): arma el parche en una carpeta temporal y lo abre como el updater,
sin publicar nada: zip sano, cada archivo de `update.sah` legible, SData sin cifrar o con IDs repetidos, archivos que
el cliente no va a tener, líneas de `delete.lst` que no existen, `.exe` / `.dll` sueltos rotos y que el número del
parche siga a la versión del cliente. **Aplicar a una copia del cliente** lo aplica de verdad sobre una copia de
`data.sah`, `data.saf` y `Version.ini` en otra carpeta y comprueba byte por byte que cada archivo quedó bien.
**Generar notas con lo que cambió** (en la ventana Crear parche): arma el texto de novedades a partir de lo que lleva el
parche: ítems, NPC, misiones, monstruos y sets nuevos, cambiados (con valor viejo → nuevo, p.ej. «Silver Sword: Attack
32 → 47») o quitados, y un resumen de los demás archivos por carpeta (mapas, interfaz, efectos...). Lo corregís y va a
las novedades del updater. **Revisar antes de crear** (activado): un `.SData` sin cifrar (del servidor) metido en el
cliente, IDs repetidos dentro de un `.SData` y modelos o mapas del parche que nombran archivos que el cliente no tiene;
si hay algo grave pregunta antes de crear.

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

## Shaiya Updater (ShaiyaUpdater.exe)
Updater propio para los jugadores: va en la **carpeta del cliente**, junto a `data.sah`.
Al abrirlo lee `Version.ini`, consulta `UpdateVersion.ini` en el servidor, baja e instala los parches que faltan
(si un archivo reemplazado entra en el lugar del viejo, se escribe ahí y el `.saf` no crece)
(`patch/psNNNN.patch`) mostrando lo bajado, la **velocidad** (promedio de los últimos 3 s) y el **tiempo que falta**
(`Descargando ps0005.patch (1 de 2) 14.8 MB / 28.6 MB · 3.5 MB/s · faltan 0:04`), y habilita **Jugar**, que abre `game.exe`. Si no hay conexión, avisa y deja jugar igual.

**Configuración** (`ShaiyaUpdater.ini`, se crea solo la primera vez; se puede guardar en UTF-8, como lo deja el Bloc de notas de Windows 11, o en ANSI: las tildes se ven bien en los dos):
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
; --- ventana (lo que quede vacío no se muestra)
Description=              texto corto bajo el título
Tags=Fantasy,MMORPG,PvP / PvE
ServerHost=               IP del servidor del juego -> ONLINE / OFFLINE arriba (se revisa cada 30 s)
                          auto = la misma IP / dominio que Url= (servidor web y juego en la misma máquina)
ServerPort=30800
Discord= / Website=       botones grandes (JOIN DISCORD / VISIT WEBSITE)
Ranking= Drops= Bosses= Register= Donate= UserPanel=   accesos de la derecha / menú del usuario
ConfigIni=CONFIG.INI      el engranaje escribe FULLSCREEN, SIZE_X y SIZE_Y acá
Resolutions=1280x720,1366x768,1600x900,1920x1080,2560x1080,2560x1440,3840x2160
ApiUrl=                   login opcional (ver abajo)
LoginRequired=0           1 = JUGAR solo después de iniciar sesión
PublicKey=                clave pública de tu firma: con ella solo se instalan parches firmados por vos
Mirrors=                  otras URL con lo mismo que Url=, separadas por coma (si Url= no responde)
MaxSpeedKB=0              límite de descarga en KB/s (0 = sin límite; también desde el engranaje)
Profile=                  servidor elegido de las secciones [Server:Nombre] (vacío = el principal)
```
**Varios servidores:** agregá secciones `[Server:Nombre]` al final del `.ini` con las claves que cambian
(`Title=`, `Url=`, `ServerHost=`, `GameArgs=`, `Data=`...). Arriba, al lado del título, aparece **▾ Principal** para
elegir; el updater se vuelve a abrir con ese servidor. Si dos servidores usan la misma carpeta del cliente comparten
los parches instalados: usá otra carpeta o otro `Data=` para cada uno.

**Seguridad y descargas**
- **SHA-256 y firma:** al publicar, el SAH Tool deja `psNNNN.patch.sha256` (y `.sig` si creaste una clave en
  **Herramientas ▾ → Firma de parches**). El updater controla que el parche llegue entero; con `PublicKey=` además
  exige la firma, así nadie puede meter un parche o un updater falso aunque cambie los archivos del servidor web o la
  conexión. Firma Ed25519 en Python puro (no hace falta instalar nada).
- **Reanudar:** las descargas quedan en `updater_cache\` y, si se cortan, siguen desde donde iban (si el servidor
  web acepta *Range*, como Apache, IIS, Nginx o `servidor_web.bat` + `servidor_web.py`).
- **Pausar / límite:** **⏸ Pausar** abajo a la izquierda mientras baja; el límite de KB/s en el engranaje.
- **Espejos:** si `Url=` no responde, prueba las de `Mirrors=` en orden.
- **Notas por parche:** lo que escribas en *Novedades del parche* al crearlo (`patch\psNNNN.txt`, o
  `psNNNN_pt.txt` / `_en.txt` por idioma) aparece arriba de las noticias al instalarlo.
- **Reparar cliente** (engranaje): con **Herramientas ▾ → Preparar reparación del cliente** el servidor tiene la
  lista de archivos de un cliente sano con su SHA-256 (`repair\`); el updater revisa el del jugador y baja solo lo que
  falta o está dañado, y después sigue con los parches.
- **Instalar el cliente desde cero:** si el updater está en una carpeta sin `data.sah` y el servidor tiene la reparación armada (`repair\`), ofrece **Instalar el cliente (tamaño)**: baja todo, verifica cada archivo con su SHA-256, arma el `data.sah`/`data.saf` y después sigue con los parches. Si se corta, sigue desde donde iba. A un amigo nuevo le alcanza con pasarle `ShaiyaUpdater.exe` y `ShaiyaUpdater.ini`.
- **Requisitos:** al terminar revisa qué DLL de DirectX 9 (`d3dx9_NN.dll`...) y Visual C++ (`msvcr`, `msvcp`, `vcruntime`) nombra `game.exe` y, si falta alguna en Windows, muestra **⚠ Falta instalar...** con el link de descarga. Si el `game.exe` está comprimido puede no encontrar ninguna; en ese caso no avisa.
- **Aviso al terminar:** si la ventana está minimizada, al terminar titila en la barra de tareas y muestra un globo
  de Windows.
**Ventana estilo "Teos"** (como el updater de Asher): arte a pantalla completa (1000x620), barra superior con el
estado del servidor, ajustes, idioma, minimizar y cerrar; a la izquierda título (o `logo.png`), descripción, etiquetas,
botones Discord / Web y **nuestro panel de noticias** (`notice.txt`); a la derecha los accesos (Ranking, Drops, Jefes,
Crear cuenta, Donar); abajo el estado con velocidad y tiempo restante, las barras y **JUGAR**.
- **⚙ Ajustes:** pantalla completa y resolución, guardados en el `CONFIG.INI` del juego (solo cambia esas 3 líneas;
  ya no hace falta `CONFIG.exe`).
- **Juego abierto:** si ya hay una ventana del juego, no actualiza (data.sah está en uso) y avisa.
- **Login (opcional):** con `ApiUrl=` aparece *Iniciar sesión*; usa el mismo contrato que el `API/login.php` del updater
  de Asher (POST JSON `{username, password}` → `{success, message, userId, points, factionCountry}`), así que ese PHP sirve
  tal cual. Muestra usuario, puntos y facción; **Recordarme** guarda la sesión cifrada con la cuenta de Windows (DPAPI).
  Ojo: ese PHP compara la contraseña en texto plano y viaja por HTTP; usá HTTPS si el servidor es público.

**Comparación con el updater de Asher** (github.com/ashershaiya/shaiyaupdater): su núcleo es el de kurtekat sin
cambios (él mismo lo aclara); lo nuevo es la interfaz (fondo, ONLINE/OFFLINE, ajustes, login, botones) y eso es lo que se
sumó acá. Lo que el nuestro ya hacía y ese no: velocidad y tiempo restante, archivos sueltos en la carpeta del juego,
reemplazo del propio updater sin pasar por `game.exe "new updater"`, copia antes de cada parche, parches de otras
herramientas reparados, compactado solo cuando sobra espacio (ese reconstruye **todo** el `data.saf` al final de cada
actualización, lo que tarda y necesita el doble de espacio), cliente CN con el índice cifrado, noticias por idioma y
tres idiomas. Su panel de noticias es un navegador web; acá se mantiene nuestro `notice.txt`.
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
**Skin:** carpeta `updater_skin` junto al .exe, con `background.png` (1000x620), `logo.png` (opcional, en lugar del
título) e `icon.ico`. El arte del updater de Asher no se incluye (es de su repositorio); poné el tuyo.
**Se actualiza solo:** en *Crear parche* elegí el `ShaiyaUpdater.exe` nuevo en el último campo (o
`pubupdater servidor ShaiyaUpdater.exe`). Queda en `updater\ShaiyaUpdater.exe` del servidor y sube `UpdaterVersion` en
`UpdateVersion.ini`. Al abrir el updater de un jugador: si `UpdaterVersion` del servidor es mayor que el de su `Version.ini`,
baja el nuevo, lo pone en lugar del viejo (Windows deja renombrar un .exe abierto), lo abre y se cierra; el nuevo sigue con
los parches. También funciona si un parche trae `ShaiyaUpdater.exe` como archivo suelto: se reemplaza al terminar de instalar.
Los demás sueltos (`game.exe`, dll...) se actualizan con los parches como siempre.

**Servidor de parches sin instalar nada:** copiá `servidor_web.bat` y `servidor_web.py` a la carpeta del servidor web (la que elegís en
*Crear parche*) y abrilo; queda sirviendo en el puerto 80 (`servidor_web.bat 8080` para otro puerto).
- Servidor web en **tu misma PC** → `Url=http://127.0.0.1/`
- Servidor web en la **máquina virtual** → `Url=http://IP_DE_LA_VM/` (la muestra el .bat) y abrí el puerto en su firewall.
  La VM tiene que estar en red *Bridged* o *Host-only* para que tu PC la vea.

### Cambiar el launcher desde el servidor (launcher.ini) y jugadores conectados
- **launcher.ini** en la carpeta del servidor web (al lado de `UpdateVersion.ini`) cambia lo que ven todos los jugadores
  sin recompilar ni tocar su `ShaiyaUpdater.ini`: `Title`, `Description`, `Tags`, `News` (noticia corta arriba de las
  noticias), los enlaces (`Discord`, `Website`, `Ranking`, `Drops`, `Bosses`, `Register`, `Donate`, `UserPanel`) y las
  imágenes `Background` / `Logo` (un `.png` de esa misma carpeta; se baja una vez). Ejemplo: `launcher.ini.ejemplo`.
  `Url`, `Game`, `PublicKey` y todo lo que decide qué se baja o se ejecuta **no** se pueden cambiar desde ahí. Se aplica
  al abrir el updater (lo último que bajó; la primera vez, si el servidor responde en 2 segundos).
- **Jugadores conectados:** `servidor_web.bat 80 --online` publica `status.json` y el updater muestra
  `ONLINE · 23 jugando`. Se cuenta cada 60 s con `sqlcmd` (viene con SQL Server) y la cuenta de Windows: no se guarda
  ninguna contraseña ni hay que abrir el puerto 1433. Otro SQL: `--online --sql 192.168.0.10`.

## Compilar y publicar en GitHub (automático)
`.github/workflows/release.yml`: al subir una etiqueta de versión (`git tag v1.0.77` y `git push origin v1.0.77`),
GitHub compila en Windows los dos `.exe` con `build_exe.bat` y los publica en **Releases** con `SHA256SUMS.txt`. La
etiqueta tiene que ser igual a `APP_VER` de `sahtool/__init__.py` (si no, se corta). Desde la pestaña **Actions**
también se puede correr a mano: quedan como artefacto, sin publicar.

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
run_sah_tool.py sdata2json archivo.SData salida.json          (también .MON .ITM .MLX .Seff DB*.SData...)
run_sah_tool.py json2sdata original.SData entrada.json salida.SData
run_sah_tool.py sdataep   archivo.SData EP5|EP6|EP6.4 salida.SData
run_sah_tool.py cndecrypt data.sah [decrypted.sah]
run_sah_tool.py cnencrypt data.sah [salida.sah]
run_sah_tool.py spkinfo   data.spk
run_sah_tool.py spk2sah   data.spk data.sah [opciones]     (cliente Fawkes -> data.sah + data.saf)
run_sah_tool.py spkunpack data.spk carpeta [opciones]
run_sah_tool.py sahdiff   A.sah B.sah [salida.patch] [--fast]   (qué cambió de A a B; con salida: parche A -> B)
run_sah_tool.py verify    data.sah
run_sah_tool.py tex2png   textura.dds salida.png
run_sah_tool.py png2dds   imagen.png salida.dds [original.dds | DXT1 | DXT3 | DXT5 | ARGB]
run_sah_tool.py signkey
run_sah_tool.py signserver servidor
run_sah_tool.py repairbuild cliente_sano servidor
                opciones: --names lista.txt  --exe game12.exe  --no-bundled  --no-refs  --numbers  --notes notas.csv
run_sah_tool.py menu
```
(El `.exe` es de ventana: para la línea de comandos usá `run_sah_tool.py`.)

## Estructura del código
```
run_sah_tool.py          lanzador del SAH Tool (y entrada de su .exe)
run_updater.py           lanzador del updater (y entrada de ShaiyaUpdater.exe)
servidor_web.bat / .py   servidor de parches con Python, con Range (copiar a la carpeta del servidor web)
updater_skin\           icono y fondo (noche con luna) del updater
tools\make_icons.py      dibuja los dos iconos (vista previa en tools\*_preview.png)
build_exe.bat            compila los dos .exe con PyInstaller
run_sah_tool.bat         abre el programa sin compilar
icon\                    .ico del programa
sahtool\
  __init__.py            nombre, versión, autor y enlace (APP_VER, APP_AUTHOR, REPO_URL)
  version_info.py        detalles de los dos .exe (versión, autor, enlace)
  cli.py                 línea de comandos
  console.py             menú en consola
  i18n.py                idioma activo, tr()
  language\es.py pt.py en.py   textos (un archivo por idioma)
  util.py                nombres de archivo y tamaños
  progress.py            barra de progreso (consola o ventana)
  archive.py             formato .sah/.saf: leer, escribir, índice
  spk.py                 data.spk del cliente Fawkes: descifrar, nombres, convertir a .sah/.saf o a carpeta
  spkdata\              lista de nombres incluida (names.txt.gz) y notas de los sin nombre (notes.csv)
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
  gui\itemform.py        ventana de item como shStudio (arma, armadura, consumible...)
  gui\skillform.py       ventana de skill con todos sus niveles (armas, descripciones por nivel)
  gui\npcform.py         ventana de NPC (cara, modelo, destinos, misiones que da / recibe)
  gui\questform.py       ventana de misión (NPC con cara, objetivos y recompensas con icono)
  gui\monsterform.py     ventana de monstruo (modelo, ataques con nombre, datos y drops de la base)
  gui\rowform.py         base de las ventanas de fila hechas a mano
  gui\refs.py            nombres e iconos del cliente (ítems, monstruos, NPC, skills de NPC) y lista con buscador
  gui\mapnamesdlg.py     ventana Nombres de mapas
  mapnames.py            nombres de mapas (lista Essentials, Map.ini, cliente y los tuyos en config)
  srvini.py              .ini del servidor sin perder nada (cambia solo los valores tocados)
  gui\mapini.py          ventana Map.ini del servidor
  gui\srvini_editors.py  Chaotic Square, premios por tiempo, encantar, reliquias
  gui\questcheck.py      Revisar misión / todas las misiones
  mapsetup.py            lo que necesita un mapa en el servidor (.svmap, Map.ini, MapCount) y las Battle Zones
  gui\newmap.py          asistente de mapa nuevo y ventana Battle Zones
  gui\worldtools.py      conexiones entre mapas, revisar mapas del servidor, niveles por mapa
  gui\npqdiff.py         NpcQuest del cliente contra el del servidor
  gui\srvbackup.py       copias de la carpeta del servidor
  gui\places.py          lugares con nombre (wld + world\N.txt)
  gui\teleports.py       tabla de teletransportes de los Gate-Keepers
  gui\density.py         cantidad de monstruos por mapa
  patchsince.py          archivos cambiados desde el último parche
  itmtools.py            filas de .ITM / .MLT: importar, sin usar, render e icono de armas
  gui\weaponmaker.py     arma nueva desde un modelo
  gui\itmtools.py        modelos sin usar e importar filas
  gui\placemob.py        poner monstruo en el mapa y monstruo nuevo
  gui\gifts.py           regalos de AP e items
  gui\logclean.py        limpiar ChatLog / ActionLog
  gui\scriptdlg.py       ver / guardar / ejecutar un script SQL
  gui\clientimport.py    importar items / monstruos de otro cliente
  gui\npcdelete.py       borrar un NPC sin romper la numeración
  gui\journal.py         historial de cambios único (historial\cambios)
  gui\changelog.py       ventana Historial de cambios con Volver atrás
  gui\massedit.py        cambios en masa con fórmula en el Item.SData
  gui\questmap.py        mapa de cadenas de misiones
  gui\itemlog.py         historial de un item (ActionLog) y nombres de las acciones
  gui\econlog.py         qué entra y sale de la economía (acciones por día y oro)
  gui\contentpack.py     paquete de contenido (exportar / importar)
  gui\suspects.py        jugadores raros (ActionLog y oro)
  gui\sanctionsdlg.py    ventanas de sanciones
  gui\eventwizard.py     evento armado en un paso
  sanctions.py           sanciones con motivo y duración
  serverlogs.py          logs del servidor (leer y clasificar errores)
  discordbot.py          bot de comandos de Discord
  gui\serverlogs.py      visor de los logs del servidor
  gui\playercard.py      ficha de jugador
  gui\backupverify.py    probar las copias de la base
  gui\chatview.py        ver y buscar el chat de la base
  gui\dupes.py           items duplicados (mismo ItemUID)
  gui\defstables.py      tablas de inicio del servidor: StatusDefs, ExpDefs, BaseItemsDefs
  gui\colfilter.py       filtro por columna (SData y tablas de modelos)
  dbsession.py           sesión de la base (contraseña solo en memoria)
  errlog.py              registro de errores (sah_tool.log al lado del .exe)
  gui\convertdlg.py      ventana "Convertir SData"
  gui\cashdlg.py         ventana "Producto" de Cash.SData
  gui\merchantdlg.py     ventana "Mercader" de NpcQuest.SData
  gui\model3d_view.py    ventana del visor 3D
  model3d\               lectura de MON/3DC/3DO/ITM/MLT/MLX/ALT/ANI/SMOD/VANI/DG/WTR/MANI/3DE/EFT y render por software (port de GX Studio)
  sdata\views.py         pestañas por categoría, nombres de códigos y qué modelo 3D usa cada ítem
  patchfmt.py            lectura tolerante y reparación de parches de otras herramientas
  wld.py                 mapas .WLD: lectura y escritura exacta, alturas
  gui\wld_editor.py      editor de mapas WLD
  gui\wld_tools.py       herramientas del editor WLD (pinceles, deshacer, colocar)
  wldterrain.py          terreno: esculpir, máscaras de capas y luz (Field)
  gui\setform.py         ventana de sets
  gui\questchain.py      cadena de misiones
  gui\tooltip.py         cartel del ítem como en el juego
  gui\history.py         historial de versiones de los SData
  gui\tkqueue.py         cola para que los hilos en segundo plano avisen a la ventana sin tocar Tk (evita cierres al azar)
  gui\tryon.py           probador 3D de personaje
  minimap.py             vista del terreno para el minimapa
  gui\review.py          revisión general antes de publicar
  gui\balance.py         balance de stats por nivel
  gui\itemline.py        crear una línea de ítems
  gui\rowtemplates.py    plantillas de filas
  dbbackup.py            copia de la base antes de cambiarla y deshacer
  economy.py             exploits de economía
  expcurve.py            curva de experiencia por mapa
  rateevent.py           eventos de drops / experiencia / oro
  webexport.py           página web del servidor
  patchnotes.py          notas del parche y revisión antes de publicar
  sdatamerge.py          traer filas de otro cliente sin pisar las tuyas
  sdata\rowkeys.py       clave estable de cada fila (ItemID, NPC, misión...)
  gui\servertools.py     ventanas de economía, experiencia, eventos y web
  gui\rownotes.py        comentarios por fila
  questdesign.py         diseñador de misiones (lógica)
  serverreport.py        resumen semanal del servidor
  dbfullbackup.py        copia completa de la base (BACKUP DATABASE, tarea de Windows)
  patchtest.py           probar un parche antes de publicarlo
  gui\questwizard.py     ventana del diseñador de misiones
  gui\classbalance.py    balance entre clases
  gui\scheduler.py       lo que se hace solo (copias, eventos programados)
  gui\patchtestdlg.py    ventana de probar el parche
  itemsources.py         cómo se consigue cada ítem
  charbackup.py          respaldar / restaurar un personaje
  gui\launch.py          abrir el juego
  gui\monitor.py         monitor del servidor
  gui\gatemap.py         destinos de los teletransportadores sobre el minimapa
  dbcheck.py             diagnóstico de la base
  discord.py             avisos a Discord (webhook)
  gui\discord.py         ventana de los avisos a Discord
  gui\startpanel.py      panel de inicio
  gui\selfupdate.py      buscar actualizaciones en GitHub
  selftest.py            autoprueba (datos)
  gui\selftestdlg.py     autoprueba (ventanas e informe)
  gui\helpdoc.py         ayuda con F1
  gui\cfgport.py         exportar / importar la configuración
  gui\favorites.py       recientes y favoritos
  gui\monster_extra.py   dónde aparece un monstruo y sus drops
  svmap.py               mapas del servidor .svmap: lectura y escritura exacta
  gui\svmap_editor.py    editor de .svmap, ventana Servidor (PSM_Client) y editor de texto
  gui\dbbrowser.py       ventana Base de datos
  sdata\compare.py       comparar el mismo SData de cliente y servidor
  gui\comparedlg.py      ventana Comparar cliente y servidor
  gui\sqldlg.py          ventana "Generar SQL"
  sdata\forms.py         secciones, nombres de códigos y referencias de las ventanas de edición
  gui\formdlg.py         ventana "Editar fila" (por secciones)
  gui\itemwizard.py     asistente "Item nuevo"
  gui\iconpicker.py     elegir icono e icono nuevo desde una imagen
  iconmaker.py           hojas de iconos, achicar y componer sobre una base
  sdata\dbimport.py      importar Items / Mobs / Skills / ProductList de la base a los SData del cliente
  gui\dbimportdlg.py     ventana "Importar de la base"
  gui\gmpanel.py         panel de GM, drops de monstruos y backup
  gmdb.py                consultas del panel de GM, drops y backup
  gui\bulkedit.py        edición masiva del editor de SData
  translate.py           exportar / importar los textos del cliente para traducir
  modsdir.py             carpeta de mods -> parche con lo cambiado
  events.py              eventos: archivos, vuelta atrás y parches de inicio y fin
  gui\eventsdlg.py       ventana Eventos
  ed25519.py             firmas Ed25519 en Python puro (parches firmados)
  repair.py              reparar cliente: lista de archivos con SHA-256 y comparación
  gui\spkdlg.py          ventana "data.spk"
  gui\tools.py           botón Herramientas: texturas PNG, quién usa, verificar, buscar, comparar
  texconv.py             texturas: DDS/TGA/BMP <-> PNG, compresión DXT1/3/5 y mipmaps
  clientcheck.py         referencias entre archivos, verificar cliente, búsqueda en los SData
  checks.py              archivos sin uso, portales, quests y arreglo de referencias rotas
  itemcard.py            ficha de item (cliente + base)
  itempresets.py         plantillas de items del panel de GM (lapisias, stats, encantamiento)
  lapisbest.py           mejor selección de lapisias por clase y elemento (panel de GM)
  skilldesc.py           descripciones de skills contra sus valores por nivel
  wldladders.py          escaleras del .svmap contra los objetos del .wld
  syncdiff.py            comparar cliente con servidor (Item / Monster / Cash)
  sahdiff.py             comparar dos data.sah y parche con las diferencias
  model3d\objexport.py   exportar el visor 3D a OBJ + MTL + PNG
  model3d\meshio.py      mallas .3DO / .3DC <-> OBJ (importar conservando esqueleto y pesos)
  sdata\binfmt.py        tablas que no son SData: MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, PC, WTR, DB*.SData
  model3d\worldview.py   vista 3D de una zona del mapa (terreno + objetos)
  safezones.py           SafeZones.INI (zonas seguras por mapa)
  sdata\jsonio.py        SData y tablas <-> JSON
  gui\theme.py           tema claro / oscuro / sistema
  model3d\skilleffects.py efectos de skills (catálogo de effect-renderer)
  gui\skilleffects_dlg.py ventana "Efectos de skills"
licenses\               licencias y créditos (CREDITOS.txt)
manual\                 manual de usuario en PDF (Manual_ES.pdf, Manual_PT.pdf, Manual_EN.pdf)
```

## Créditos
**Lahrenheit** — https://github.com/Lahrenheit/sah-unpacker

Este programa usa funciones, formatos y partes de código de otros proyectos de la comunidad de Shaiya. Gracias a sus autores:

| Autor | Proyecto | Qué se usó | Licencia |
|---|---|---|---|
| **Spelunkern** | [GX Studio](https://github.com/Spelunkern/GX-Studio) y Shaiya GX | Visor 3D portado (lectura de modelos, animaciones, efectos y objetos del mundo, render por software), tablas de modelos MON/ITM/MLT, pestañas por categoría, ventanas de Producto (Cash) y Mercader (NpcQuest), "Rules in sync" (comparar cliente y servidor), "Import from DB", nombres de códigos de las ventanas de edición, significado de los campos de las ventanas de item y qué columnas usa cada familia de skill, formato `.svmap`, herramientas del editor WLD (pinceles de terreno, máscaras de capas, luz, colocar objetos / efectos, recorridos, mapa nuevo), drops por mapa, ideas de los editores de sets, monstruos y misiones, adaptación del cifrado SEED | BSD-3-Clause |
| **Matias G Ramirez** (matigramirez) | [Parsec](https://github.com/matigramirez/Parsec) | Formatos de los SData (Item, Skill, Monster, NpcQuest, SetItem, Cash...), constantes SEED, formatos WLD, svmap, MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, WTR, PC, DB*.SData y `.EFT` EF3, exportar / importar JSON, archivos de ejemplo para las pruebas | MIT |
| **ilya** (1ly4337) | [shStudio](https://github.com/1ly4337/shStudio) | Lógica de iconos de items y skills, estilo del editor de SData, árbol Servidor (PSM_Client), ventana Base de datos, editor de `.svmap` y "dibujar caja" | MIT |
| **cupsocino** | [effect-renderer](https://github.com/cupsocino/effect-renderer) | Catálogo de efectos de skills (`skill_effect_catalogue.json`, incluido sin cambios) y la idea de la pestaña "Skill Effects" | sin licencia publicada; incluido con crédito, los derechos son de su autor |
| **Freeyia** | spk.py (Discord) | Formato del `data.spk` de Fawkes (claves, manifiesto, bloques, hash de nombres), lista de nombres (`names.txt`); la búsqueda de nombres por el exe, referencias y números | — |
| **josettttt** | (Discord) | Lista de pendientes del `data.spk` (`notes.csv`) y los nombres que faltaban (la lista de la build 53127, sumada a la incluida) | — |
| **Papi Shaco** | CN_Client_Decryptor | Tabla de claves y método para descifrar / cifrar el índice de los clientes CN | — |
| **Asher** (ashershaiya) | [shaiyaupdater](https://github.com/ashershaiya/shaiyaupdater) | Estilo de la ventana del updater, estado del servidor, configuración de `CONFIG.INI` y el contrato de `API/login.php` (sin su arte) | — |
| **kurtekat** | Shaiya Updater | Formato de `delete.lst` y estructura de los parches del updater (base del de Asher) | — |
| **Velocity.** (Data Studio contributors) | [Data Studio](https://github.com/gonbrandonj-boop/Data-Studio) | Reglas del servidor para los `.svmap` (áreas en pared, demasiados monstruos por área, guardias en pared, zonas de reaparición sin caja o muy chicas), el `Weaponvalue` de las skills que el cliente guarda en un byte, el largo de `MobName`, las listas de 100 lugares y el aviso de números de NPC al borrar | MIT |
| **Vicsind** | WLD Editor y SMOD Viewer | Ideas para el editor de mapas WLD y para abrir modelos sueltos en el visor 3D (el código es nuevo) | — |
| KISA | Algoritmo SEED (RFC 4269) | Cifrado de los `.SData` | — |

Los textos completos de las licencias están en `licenses\` (y un resumen en `licenses\CREDITOS.txt`). Si sos autor de
alguno de estos proyectos y querés que se cambie algo de este crédito, abrí un issue en el repositorio.

**Agregar un idioma:** copiá `sahtool\language\en.py`, traducí los textos y sumalo a `LANGS` en `sahtool\i18n.py`.
