# <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup1-4.png" width="50" height="50"/> SAH Unpacker Tool + <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) 
[![License](https://img.shields.io/github/license/Lahrenheit/sah-unpacker?color=6b34db)](LICENSE)
[![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)


[Español](README.md) · **English** · [Português](README.pt.md)

Current version: **v1.0.77** · Lahrenheit · https://github.com/Lahrenheit/sah-unpacker

All-in-one tool for **Shaiya** private servers. It includes:
- an editor for `data.sah` + `data.saf` (classic client, `.saf` files over 4 GB),
- an SData editor,
- a 3D viewer,
- map editors (`.wld` and `.svmap`),
- a `PS_GameDefs` database browser,
- a patch builder,
- its own **updater** for players.

Available in Spanish, Portuguese and English.

**Features**
- Open, extract, add, replace, delete, pack and compact `data.sah`/`data.saf`. CN clients with an encrypted index work too. The Fawkes client's `data.spk` can be converted to `data.sah`/`data.saf`.
- SData editor (Item, Skill, Monster, NpcQuest, Cash, SetItem...):
  - category views and edit windows;
  - CSV, JSON and SQL;
  - episode conversion;
  - client / server comparison.
- Software 3D viewer: monsters, weapons, armor, full characters, animations, effects, skill effects, dungeons, capes and map objects.
- Map editors for client `.wld` and server `.svmap` files, including drawing areas and a 3D view of the area.
- Database: browse tables, edit cells, run SQL, and import `PS_GameDefs` into the client SData.
- `psNNNN.patch` patches:
  - create and apply them;
  - revert event patches;
  - repair patches made by other tools.
- **Shaiya Updater:** updates the game, the loose files and itself.

Versions go up one at a time (v1.0.1, v1.0.2...). The number lives in `sahtool\__init__.py` (`APP_VER`).

## Usage
- **Without building:** double-click `run_sah_tool.bat` (or run `python run_sah_tool.py`). It needs Python 3.10+ with tkinter.
- **Build the .exe files:** double-click `build_exe.bat`. It produces `dist\SAH_Unpacker_Tool.exe` and `dist\ShaiyaUpdater.exe`, which don't need Python.
  - It looks for Python 3.13 → 3.10 (`py -3.13`... then `python3` / `python`), installs PyInstaller and builds.
  - Both `.exe` files carry the same **details** (right-click > Properties > Details): the version, "Lahrenheit" and the repository link. They come from `sahtool\__init__.py` (`python -m sahtool.version_info`).
- **Icons** are included: `icon\sah_tool.ico` (SAH Tool) and `updater_skin\icon.ico` (updater).
  - To change them, replace those files.
  - To regenerate them, run `python tools\make_icons.py` (needs Pillow).

## Buttons
| Button | What it does |
|---|---|
| Read | opens a `data.sah` (the `.saf` must be next to it, same name); also a `.patch` or a `data.spk` (Fawkes) |
| Unpack | extracts everything to a folder (same layout as the data.sah root: `Item\`, `Character\`...) |
| Extract File(s)/Folder(s) | extracts the selection (several with Ctrl/Shift) |
| Add | adds files or a folder inside the selected folder |
| Replace | replaces the selected file (any size) |
| Delete | removes it from the index |
| Pack | builds a new `.sah`/`.saf` from a folder (its contents become the root) |
| Compact | removes leftover space (old copies and deleted files), in place or to another file |
| Restore | goes back to the state before the first change |
| Create patch | builds a `psNNNN.patch` for the updater (see below) |
| Apply patch | does to your client what the updater does, to test a patch |
| Edit SData | opens the chosen `.SData` in the table editor (also with double-click). Double-click works the same in the list and in the left tree: `.SData` and tables → editor, `.ITM` / `.MON` / `.MLT`... → 3D view, `.wld` → map editor, sound → play |
| Fix format | rewrites the `.sah` in the standard format (see below) |

**How editing works**
- Add and Replace write the new file at the **end of the .saf**, and the `.sah` points to it, the same way official patches do.
- Before the first change, the tool saves `data.sah.bak` and `data.sah.safsize` (the original `.saf` size). Restore copies the `.bak` back and trims the `.saf`, without duplicating gigabytes.
- While the backup exists, the title bar says PATCHED.

**Viewer:** `.dds` (DXT1/3/5 and uncompressed), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (with Pillow), text files (`.ini`, `.txt`, `.csv`...) and the waveform of `.wav` files.

**Player** (below the viewer): pick a `.wav`, or double-click it to play.
- Controls: play/pause, stop, a seek bar (drag it to jump), volume, *Repeat* and *Play on select*.
- It uses Windows audio (MCI), so nothing needs installing. It plays PCM, ADPCM and MP3-in-WAV.

## Tools ▾
**Tools ▾** button (next to *Skill effects*):

Tools are grouped by task: **Items and models**, **Monsters and NPCs**, **Maps**, **Quests and texts**, **Check and
search**, **Patches, events and updater**, **Players and database** and **Server**. At the top, **Recently used** has
the last 8 you opened. **Find a feature** (`Ctrl+Shift+P`, from any window): type part of the name («drops», «monitor»,
«ranking»...) and Enter opens it. **Check for updates** looks for a new version in the GitHub releases (it also checks
on its own once a day when the program opens and only says something if there is one).

**Start panel** (Server ▸, and when the program opens if the client or server folder is missing): shows whether what
the features use is ready (data.sah, server folder, database connection, patch folder, database check, daily copy,
Discord notifications) with a button to fix each one.

**User manual:** `manual\` (next to the `.exe`) has `Manual_ES.pdf`, `Manual_PT.pdf` and `Manual_EN.pdf`, with screenshots of the program; it opens in the program's language from **Tools ▾ → User manual (PDF)**, from **Find a feature** or with the button in the help window (F1). `build_exe.bat` copies it to `dist\manual\`.

**Help (F1):** in any window, F1 opens this README at that window's section (in the program's language), with the
section list and a search box. **Program self-test** (Tools, or `SAH_Unpacker_Tool.exe selftest data.sah`): checks
Python / Tk / ODBC, that settings can be written, that data.sah and .saf read, that every SData and model table
rebuilds identically, and opens and closes the main windows without saving anything (also the NPC, quest, monster,
skill with its descriptions, icon template and map names windows, and it tests the best lapis choice); with the
database connected it adds the database check and opens the server start tables. The report is saved as `selftest_DATE.txt` next to the `.exe` to send if something fails.
**Export / import settings:** the whole `config` folder in a `.zip` (without the patch signing key); on import the
previous one is kept in `config_anterior_DATE.zip`. Client SData are read only once while the data.sah doesn't change
(economy, global search, the web page, the review... open much faster).

**Portable settings:** preferences, templates, comments, scheduled events, the saved connection (without password)
and the rest are kept in the `config` folder next to the `.exe`, so you can copy the program folder to another PC with
everything. The first time, the ones in your user folder are brought over. The patch signing key stays in the user
folder (it's secret: this way it isn't copied with the program by accident).

| Tool | What it does |
|---|---|
| Textures: export to PNG | the chosen textures (or every texture in a folder) to `.png`, keeping the folder structure |
| Textures: replace with an image | pick a `.png` / `.tga` / `.bmp` (or a `.dds`) and it replaces the chosen texture. It's compressed like the original: same format (DXT1 / DXT3 / DXT5 / uncompressed) and with mipmaps if it had them. It warns if the size changes or if the image has semi-transparency and the original is DXT1 |
| Textures: import a PNG folder | the exported folder, already edited: replaces every texture that has a PNG with the same name and folder |
| Models: export mesh to OBJ / import OBJ | a `.3DO` (weapons, items) or `.3DC` (characters, armor, monsters) to `.obj` exactly as it is in the file (and the `.3DO` texture as `.png`), to edit in Blender and put back. On import the mesh is replaced: the `.3DO` keeps its texture (and if the `.mtl` has an image, it offers to change it too); the `.3DC` keeps its skeleton and each new vertex takes the bones and weights of the nearest original vertex, so it follows the animation. It works well if you don't move it or change its pose; it reports how many vertices end up far from the original. It doesn't make models with a new skeleton or `.SMOD` files |
| Who uses this file? | which models, maps and effects (MON, ITM, MLT, MLX, ALT, SMOD, VANI, WLD, EFT, Seff, DG...) name the chosen file. Useful before deleting or changing something |
| Verify client | broken references (a model names a texture or mesh that isn't there), missing sounds, items and monsters whose model doesn't exist in its table, icons outside the sheet or missing icon sheets, and files with data outside the `.saf`. In the list: **Fix reference...** (for a missing file: copies a file with a similar name under that name, or puts a neutral one: grey texture or silent sound, in the folder where that model's other files are) and **Pick model...** (for an item whose model is outside its table: lists the `.ITM` models, viewable in 3D, and saves the chosen one into `Item.SData`). MLX/MLT list entries without a file are listed separately, at the end: they are normal in a trimmed client |
| Search the SData | a number (ID, type, model...) or text in Item, Monster, Skill, NpcSkill, Cash, SetItem, NpcQuest... With **Also search the server SData** (if you picked the `PSM_Client` folder) the `.SData` in `Bin\Data` are included (shown as `[server] NpcQuest.SData`; opened unencrypted and saved to their folder, never mixed with the client ones). Double-click opens that SData at the row found |
| Compare with another data.sah | what was added, changed or is missing between two clients (by size or also by content), and builds a patch that brings yours up to the other (everything or only the selected files). Double-click a changed `.SData`: which rows and fields differ (A and B). **Bring selected into mine**: copies the selected added or changed files from the other client into the open data.sah (`data.sah.bak` is kept). If one of the other's `.SData` uses IDs you already have with something else, or bringing it whole would lose rows only you have, it lists them and offers **Bring only the new rows** (added to your file without touching yours; it also fills empty «???» slots) |
| Patch history | everything each published `psNNNN.patch` carries (data.sah files, loose files, delete.lst, new updater) with its date. Searching a name shows which patches touched that file |
| Mods folder → patch | a folder with `data\` (like the data.sah), `loose\` (loose files), and optional `delete.lst` and `notas.txt`. Every time you publish, the patch carries only what's new or changed since the last time (it keeps each file's SHA-256 in `.sahtool_mods.json`) and the notes |
| Events | each event (Christmas, Halloween...) in `<server>\eventos\<name>\` with its files (`data\`, `loose\`), notes and start/end SQL. **Start** saves the originals from the open data.sah and publishes the event patch; **End** publishes the one that puts everything back (and deletes what the event added). Dates are reminders: when the SAH Tool opens it warns if one has to start or end |
| Online players | opens the Database window and, once connected, the player monitor |
| Translate: export / import texts | every text in the SData (names, descriptions, quest messages...) to a CSV with one line per distinct text; fill the `traduccion` column and on import they change in every SData where they appear. It warns if a text doesn't fit the client's encoding (cp1252: accents yes). It also includes the server `.SData` (`PSM_Client\Bin\Data`: `NpcQuest`, `SetItem`... unencrypted): one CSV translates both sides; server files carry ` (servidor)` in the file column and on import they are written to their folder (a `.bak` is kept the first time). The `aviso` column marks texts that look untranslated (Korean, other scripts or possibly English). **Export only untranslated texts** makes the sheet with just those (it asks which language you translate into: if the client stays in English, it only looks for Korean), and **Show where untranslated texts are** lists them with file, tab, row and field (double-click opens the row) |
| Patch signing | creates your key (Ed25519), shows the `PublicKey=` for `ShaiyaUpdater.ini` and signs everything already published |
| Prepare client repair | builds `repair\` on the server from a healthy client, for the updater's **Repair client** |
| Server: economy, experience, events, web ▸ | **Database check:** which of the tables and columns the program uses exist on your SQL Server and which features fully work, partly work or don't (with the reason); also the SQL Server version and whether the user can back up. It reads nobody's data; **Copy** copies the report. **Discord notifications:** with a channel's webhook URL, posts there when the monitor sees the server go down or come back, when a patch is published (with the notes) and when events start and end; with a test-message button. **Open the game:** runs `game.exe` (with `start game`, changeable) from the client folder without the updater; from «Test the patch», also the patched copy. **Items that can't be obtained:** how each item is obtained (NPC, quest reward, given by an NPC when a quest starts, shop and, with the database, which monsters drop it and how often); lists those that can't be obtained at all and valuable ones (among the most expensive, part of a set or level 60+) that are too easy to get; double-click opens the item. **Server monitor:** whether ps_login and ps_game accept connections (ports 30800 / 30810, changeable), whether the database answers and how many players are online, every N seconds, with a chart and an alert (beep, window to the front) when something goes down or comes back. **Back up / restore a character:** saves a character (Chars, CharItems, skills, quick slots, quests and, optionally, the account bank) in `historial\personajes` and gives it back as it was (name and account unchanged; items whose ItemUID is elsewhere aren't duplicated; with the automatic undo copy; the character must be offline). The **web page** can also include a **Ranking**: top 50 by level, by PvP kills and guilds (GM accounts excluded). **Find economy exploits:** items an NPC sells for less than it buys them (unlimited profit), free items at an NPC, free shop packages, quests whose required items cost less at an NPC than the reward is worth, and gold or experience rewards far above quests of the same level. With the database, also: server prices (`PS_GameDefs.Items`) and drops of valuable items (among the most expensive, much higher level than the monster, or part of a set) with a high chance. **Server start tables (HP/SP/MP, experience, starter items):** the `PS_GameDefs` tables ps_game reads at startup, in tabs: `StatusDefs` (base HP, SP and MP of each class per level, with **Per-level formula** = start + step × (level − 1) for several classes and a level range, and **Multiply**), `ExpDefs` (experience of each level per mode; it tells whether the values are cumulative or per level, shows the other form next to them and marks levels that go down in red) and `BaseItemsDefs` (which items each race and class starts with: add by ItemID, remove, change Count / Slot / Quality and **Copy to other races / classes**). Double-click changes a cell; it saves with the SQL shown, in a transaction and with an undo copy (idea from GX Studio, adapted to SQL Server). **Experience curve by map:** with `ExpDefs` and each monster's experience (`Mobs`), how many kills it takes to level up on the map with similar-level monsters where it's fastest (chart and table); levels with nowhere to level are in red. **Drop / experience / gold event:** multiplies `MobItems.DropRate` (with each slot's cap), `Mobs.Exp` and `Money1/2`, for all monsters or a level range; **End** restores exactly the previous values (you can also save the start and end SQL for the Events tool; the server reads these tables at startup). **Server web page:** a folder with `index.html`, `data.js` and icons to upload to your site: items with icon, stats, classes, description, who sells them, sets and quests; monsters with level, HP, where they spawn (with the server folder) and what they drop (with the database); sets and quests, with search. No server or database needed: it's static HTML. **Event calendar:** the month with patch events (Events) and drop / experience / gold events; you can schedule drop / exp / gold events with a start and end date and time, and mark patch events as automatic: while the program is open they start and end on their own (database ones with the session connected, the start patch with the data.sah open; if the program was closed, it runs when you open it). **Weekly server summary:** accounts and characters (new and active this week), online, characters by level, class and race, gold in circulation (characters and banks), the most common items and who levelled very fast (since the previous summary, and new characters with many levels per day); each summary is kept in `historial\resumen` to compare with the next one. **Full database backup:** `BACKUP DATABASE` of the chosen databases to a folder on the SQL Server machine keeping the last N, now or every day at a set time (with the program open and connected), or **Create Windows task** (a `.bat` with `sqlcmd -E` and the `schtasks` command so it runs by itself on the SQL Server machine, no passwords saved). **Test a patch (.patch):** like «Test without publishing» (see Patches) for an existing patch |
| Item card | type a name or number and see everything together: the client row with its icon and **View 3D**, the `PS_GameDefs.Items` row and which fields don't match, how many exist in inventories and banks, which monsters drop it and the chance per kill, which NPC sells it, which quests use it (starts it, requires it, must be farmed, reward), which shop packages (`Cash.SData` and `ProductList`) and which sets. The database is optional (**Connect database...**). In **Monster drops**, double-clicking an item opens its card |
| Compare client with server | `Item.SData` vs `PS_GameDefs.Items`, `Monster.SData` vs `Mobs` and `Cash.SData` vs `ProductList`, on the fields that mean the same (those of **Generate SQL**): what doesn't match and what exists on one side only. Pick rows (or none = all) and: **Server → client** changes the SData and saves it into data.sah; **Client → server...** shows the `UPDATE`s and runs them in a transaction; **Save .sql** writes them to a file. Names only if *Compare names* is checked (the client may be translated) |
| Unused files | models, textures and animations in `Entity`, `Monster`, `Npc`, `Character`, `Item`, `Effect`... that no file names, with their size, to shrink the client (then: compact). They are candidates: the game opens some from code (shaders, wings and login screens are not listed). **Remove selected** takes them out of data.sah (Restore brings them back) |
| Check portals and teleporters | portals in `world\N.wld` and `NpcQuest` teleporter targets that go to a map that isn't in the client or to coordinates outside the map (event maps with destination 200 are not checked) |
| View error log | opens `sah_tool.log`, in the same folder as the `.exe`: every error (SQL, saving, threads) with its details. If the program closes suddenly there is also `sah_tool_crash.log`. Send both files if something fails. The Shaiya Updater keeps its own (`shaiya_updater.log`) next to its `.exe`, and the GM panel log is `sah_tool_gm.log`. If that folder isn't writable, they go to the user folder |
| Full review before publishing | everything at once, with one button: the client's broken references (up to 200 per kind), portals and teleporters, quests, client against the server SData (if you picked the `PSM_Client` folder), client against the database (if a session is open) and texts that don't fit the encoding. Double-click goes to the file |
| 3D try-on | pick a character (race, gender and class) and put on helmet, upper, lower, gloves and boots from the `.ITM` / `.MLT`, one by one or the whole set; shown in the 3D viewer with its animations. Also from the Item.SData editor (More menu) with the selected items |
| Check quests | `NpcQuest.SData` quests that require or give items, monsters, NPCs or quests that don't exist (against `Item.SData` and `Monster.SData`). If you picked the `PSM_Client` folder in **Server (PSM_Client)...**, the server one is checked too |

Result lists can be filtered, sorted by column and exported to CSV. The **3D viewer** also has **Export OBJ**: the
pose on screen, with its `.mtl` and the textures as `.png`, to open in Blender.

## 3D viewer (3D view)
Pick a model in the list and press **3D view** (or double-click). It works like GX Studio's Asset Viewer and MON viewer:

| File | What it shows |
|---|---|
| `.MON` (`Monster\monster.MON`, `Npc\npc.MON`, `Vehicle\Vehicle_*_01.MON`) | the model list (name, parts, textures, height, bone effects) and the chosen one in 3D, with its animations (Walk, Run, Attack, Die, Breath...) and the `Effect\Monster.EFT` effects attached to its bones |
| `.ITM` (`Item\NN.ITM`) | weapons: each row is the **Model** field of the items of that type |
| `.MLT` (`Character\<Race>\<archetype>_<part>.MLT`) | set pieces (helmet, chest, pants, gloves, boots, hair, face) |
| `.3DC` / `.3DO` | a single mesh, with every texture the MON/MLT/ITM files in its folder use with it (EP5 and EP6) |
| `.SMOD` / `.VANI` | map objects (trees, houses, rocks; VANI are animated) |
| `.3DE` / `.EFT` | animated effect meshes and particle effects (sequences and emitters) |
| `.MLX` (`Character\<Race>\humf.MLX`...) | a **full character**: each outfit (torso, legs, boots, hands) with face and hair from the first record of `<prefix>_face/_hair.MLT`, and the animations from `<prefix>_action.alt` |
| `.ALT` (`humf_action.alt`...) | the character's actions: each row plays its `.ANI` on that race's base character |
| `.ANI` | the animation on the models of the `.MON` files in its folder that use it (or on the character, for `Character` animations). Also reads `ANI_V2` (EP6) |
| `.DG` | whole dungeons (octree), and each texture group separately |
| `.WTR` | water: each animation frame on a plane, with size, color and interval |
| `.MANI` | rotation of a map object (axis and speed), with its `.SMOD`/`.VANI` if it has the same name |
| `.PC` | capes: each cape in the file with its cloth (`3DC`), shoulder piece (`3DC\Static`) and texture from `cloak\ClothTexture\CLOTH_TEXTHRE_XX.CTL` (at rest, without the cloth simulation) |

**Controls:** **drag** = rotate, **wheel** = zoom, **double-click** = initial view. There are also **Auto-rotate**, **Pause/Animate** and **Save PNG**.

**From the SData editor:**
- In `Item.SData`, **3D view** opens the weapon, armor piece or mount of the chosen item. For armor you can pick race and gender.
- In `Monster.SData` it opens the monster model (`ModelId`).
- In `NpcQuest.SData` it opens the NPC model (`Model`).

Rendering is done in software (numpy), so no graphics card or drivers are needed. Models whose textures aren't in the data.sah show up gray. The water's `.jpg` textures show up gray too, because there is no JPG decoder. Loose `.EF2` / `.EF3` files open as `.EFT`.

**Skill effects** (the *Skill effects...* button, or *3D effects* in the `Skill.SData` editor with a row selected) work like the *Skill Effects* tab of effect-renderer (github.com/cupsocino/effect-renderer):
- Filter by class, search for the skill, pick the level and view it in 3D.
- The viewer shows one row per moment of the skill (start cast, casting, cast / projectile, secondary, area, impact), each with its `.EFT` and the sequence for that level.
- Skill names come from the client's `Skill.SData`.
- Which effect each skill uses is stored inside `game.exe`, so it is read from effect-renderer's catalogue (`skill_effect_catalogue.json`, by cupsocino). It is **bundled** (`sahtool\model3d\data\`, and inside the .exe).
- **Choose catalogue...** lets you use a different one (for example a newer one); your choice is remembered.

**Loose files** (like SMOD Viewer):
- With no data.sah open (or nothing selected), **3D view** asks for a file from disk (`.smod`, `.mon`, `.3dc`, `.wld`...).
- It looks for textures by walking up to the folder that contains `Entity`, `Monster`, `Item`... (an unpacked `data\`).
- You can also open a file directly: `SAH_Unpacker_Tool.exe file.smod`.

The tool does not register any file extension in Windows. Files open from the SAH Tool, or by dragging them onto `SAH_Unpacker_Tool.exe`.

## Model tables and other client files (table editor)
**Edit SData** opens these files in the same editor as SData; double-click works for files that have no 3D view. You can:
- search and edit cells;
- duplicate and delete rows;
- export and import CSV;
- save into the data.sah or as a file.

Unchanged files are saved byte-for-byte identical (tested with every Parsec sample).

| File | Tabs |
|---|---|
| `.MON` (MO2/MO4) | **Records** (name, 9 animations, 4 sounds, 4-5 effects, height) · **Objects** (mesh + texture of each part, with the record it belongs to) |
| `.ITM` / `.IT2` | **Records** (mesh, texture, blending, extended format: color, rotation, scale; shows the mesh and texture names) · **Meshes** · **Textures** |
| `.MLT` | **Records** · **Meshes** · **Textures** |
| `.MLX` (MLX1 / MLX2 UTF-16) | outfits: torso, legs, boots, hands (texture, mesh, number) |
| `.ALT` | actions: `.ANI` file, mode and values |
| `.Seff` | **Records** · **Effects** (particles: count, speed, texture, color, size...) |
| `.zon` | zones (`TacticsZone.zon`): positions, map, description |
| `.ENV` | environment by hour: colors, skies, light, weather |
| `.CTL`, `Emblem*.dat` | cape and emblem textures |
| `.WTR` (water / weather, shStudio's "Weather") | **General** (size, ARGB color, ms per frame) · **Frames** (animation textures) |
| `.PC` | cape physics: flexible and rigid meshes |
| `DB*.SData` (BinarySData) | `DBItemData`, `DBMonsterText_USA`, `DBTransformModelData`, `DBTransformWeaponModelData`, `DBSetItemData`... The columns come from the file; encrypted or not |

In `.MON`, `.ITM` and `.MLT`, the **3D view** button opens the chosen record (the version saved in the data.sah). From disk, **3D view** with no data.sah open also opens these tables (`.MLX`, `.ALT`, `.Seff`, `.SData`...).

**Adding to `.ITM` files (like shStudio):** when opened from the data.sah, the viewer has **Add · Duplicate · Edit... ·
Remove**. The record window has the mesh and texture (pick from the file's list or type a new name, which is added to
**Meshes** / **Textures**) and the glow (`-1` none, `0` blue, `1` red, `2` green, `3` white). It is saved into the
data.sah and reopened.

**Adding parts to `.MLT` files (armor per race and gender):** the same **Add · Duplicate · Edit... · Remove** buttons
as in `.ITM`, with `.3DC` mesh, texture and Alpha (0 opaque, 1 transparent). The record number is the armor's `Model`,
and it is the same in the 16 `.MLT` files of that part (`huwf_upper`, `humm_upper`, `elwf_upper`, `demr_upper`...):
when adding a new one, by default it is also added to the others (with a copy of their piece) so that Model exists for
every race. It warns if the mesh or texture is not in the data.sah. On top it shows how many armors use the file and for
which classes, and selecting a record shows which items use it.

**Which classes each weapon is for:** opening an `.ITM` reads the client's `Item.SData` and shows who uses it: on top, how
many items and of which type, with the Light and Fury classes (e.g. `09.ITM` · Light: Ranger · Fury: Assassin); in the
table, the **Classes** and **Items using it** columns for each record; and when you pick a record, the full list of its
items (or "unused record"). It comes from the client's real order, not from a fixed list.

**Filter (like shStudio)** in the SData tables and in `.MON` / `.ITM` / `.MLT`: column + condition (`=`, `≠`, `>`, `≥`,
`<`, `≤`, contains, starts with, between) + value; in SData up to two conditions at once (e.g. `MinLevel` between 60 and
70 **and** `ItemType` = 1). **Hide names with ?** hides untranslated rows (`???`); it is remembered. Bottom left, in black, shows how many rows are left (e.g. *Rows found: 381 of 3,423*, out of the tab's total) and the unsaved changes.

## WLD map editor (like WLD Editor)
Double-click a `world\NN.wld` (or press **3D view** with the `.wld` selected). The format comes from Parsec; the 6 Parsec test maps (fields and dungeons) open and save byte-for-byte identical.

**Map** (left side)
- The background is the client minimap (`interface\minimap\NN.tga`) or, if it's missing, a relief built from the heights.
- On top, each layer's objects in its own color: buildings, shapes, trees, grass, VAni, NPCs (with their route), portals (with an arrow to the destination if it's on the same map), spawns, named areas, sounds, music, effects, MAni and no-monster zones.
- Each layer can be switched on and off at the top. Grass and VAni start off because there are thousands of them.
- Mouse: wheel = zoom, right-click and drag = pan, click = select, **drag = move** the selection, double-click = whole map.
- The bottom bar shows X / Y / Z under the mouse (Y = terrain height).

**Lists** (right side)
- Tabs: Objects (by type, with model name and rotation), NPCs (with the name from NpcQuest.SData), Portals (texts, map, faction, destination), Spawns, Areas, Sounds, Music, Effects, MAni, No monsters and Models (the .smod files the map uses: rename or add).
- Double-click a cell to edit it. **Add** copies the selected row to the center of the view; **Delete row(s)** removes rows.

**Other tools**
- **Export / import heights:** 16-bit RAW of the exact size (`(MapSize/2+1)²`; it warns if the size doesn't match). Height = value / 50 − 200.
- **Export / import textures:** the terrain layer map as an 8-bit gray TGA.
- **Map data:** layout, effects file, sky, clouds, fog (color and distances) and terrain layers.
- **3D view:** opens the selected object's model in the viewer.
- **3D view of the area:** the terrain (heights, with the minimap as texture) and the placed objects (SMOD / VANI) of the part of the map shown in the window. It covers up to 600 x 600 units around the center and the 350 nearest objects, so zoom in on the part you want first.
- **Draw box:** tick the box, pick the layer (Spawns, Areas, Music, No monsters, Portals) and drag a rectangle on the map. A new element is created with that box: it copies the selected element or the layer's last one, and its height is fitted to the terrain.
- Save into the data.sah (like Replace) or as a file.
- **Tools** (ideas from GX Studio), in the two rows above the map:
  - **Undo / redo** (↶ ↷, Ctrl+Z / Ctrl+Y) of everything that changes the map, brushes and masks included.
  - **Terrain brushes:** raise, lower, smooth and flatten (to the height where the stroke starts), with radius,
    strength and hardness; the yellow circle shows the brush.
  - **Paint layer:** pick one of the map's texture layers and paint it; it changes the blend masks
    `world\Field\N\N_<sector>_A<layer>.dds` (and each point's dominant layer inside the `.wld`). If a sector lacks
    that layer's mask, it is created.
  - **Paint light:** paints the terrain light (`N_<sector>_l.dds`) with the color you choose. **Sector light...**:
    brightness / contrast, import an image or export it to PNG.
  - **Underlay:** minimap, relief, the selected layer's mask or the light (updates while painting).
  - **Place object / effect (click):** copies the selected object or effect to the clicked point, at terrain height.
    **⟲ ⟳ 15°** rotates the selection and **To ground** drops it onto the terrain.
  - **NPC patrol (click):** with an NPC selected, each click adds a point to its patrol; remove the last one or clear.
  - **Save to data.sah** saves the `.wld` and the changed masks / light together.
- **Sound zones:** new tab with the boxes and which sounds play in each one (indices of the sound list).
- **Effects:** column with each effect's name (from the map's `.EFT`, in Korean as they come).
- **Map data:** color button for the fog.
- **Minimap...:** the game minimap next to a view of the current terrain (heights, painted layers and buildings), with a
  slider to compare. Game minimaps are drawings, so they aren't «regenerated» automatically: if you changed the terrain,
  **Save terrain view (PNG)**, draw over it and **Import image as minimap** (saved as `interface\minimap\N.tga` like
  the original). A map without a minimap can use the view as it is.
- **Tools > New WLD map...:** flat field (256 to 2048) or empty dungeon; with a number and the data.sah open it is saved
  as `world\N.wld`.

## Server (PSM_Client) and .svmap maps (like shStudio)
**Server .ini files** (Server ▸ Server .ini files..., or double-click the file in the Server window): their own windows with names and icons instead of numbers. Only the values you touch change (the rest of the file, with its Korean comments, stays the same; without changes it is byte-for-byte identical), with a `.bak` the first time and a version in `historial\servidor`; **Open as text** for anything else. ps_game reads them at startup.
- **`Map.ini`:** where each race starts (`[BASE]`) and, per map, whether it's a field or a dungeon, the weather (rain / snow, chance, strength, duration) and where each faction respawns on death; **View on map...** shows the point on the minimap and a click moves it (height taken from the ground).
- **`ChaoticSquare.ini`:** synthesis recipes: materials (up to 24) and result with icon and name, chance and the recipe item; new, duplicate and delete (renumbers `ItemSynthesis_N`).
- **`RewardItem.ini`:** rewards for time online (every how many minutes, item with icon, count).
- **`ItemEnchant.ini`:** lapisian enchant chance from +0 to +20 (weapon and armor, also in %) and what each level adds, with a chart and how many lapisians are needed on average to reach each level.
- **`Obelisk.ini` / `ObeliskWar.ini`:** each map's relics on the minimap: pick a relic or a guard and a click moves it (ground height); change the monsters (neutral / Light / Fury, with names), who starts with it, radius and count, and add or remove guards. **Portals** edits the invasion portals: map, id and which relics each faction is sent to (with map names).
- **`GuildHouse.ini`:** every guild house value explained (price, upkeep and upgrade per level, discounts, warehouse slots, required ranking) and each level's NPCs with their names.
- **`ItemRemake4.ini` / `ItemRemake5.ini`:** recipes of 3 equal items → 1 new item, with icon and name.
- **`MobCreate.ini`:** monster groups with their chance and the maps where they are or aren't used, with map names (view only). `ItemCreate.ini` and `SequenceItemCreate.ini` still open as text.

**New map (wizard)** (Tools ▾ → World and characters): creates everything a map needs at once (87 to 99): the `.wld` (empty field or copy of another map) and the minimap in the client, the `.svmap` on the server (empty or copy, with or without its monsters and NPCs), `[SET_ZONE_N]` in `Map.ini` (type and respawn at the center), raises `MapCount` if needed (with filler `.svmap` files for the numbers in between), the name in the map list and, if you want, a portal there from another map (spot chosen on the minimap, levels and faction) one back and a Gate-Keeper destination (in the client and server NpcQuest). It shows the list of what it will do before changing anything.

**Battle Zones** (Server ▸ Battle Zones..., or from the `Map.ini` window): the Battle Zones (100-109) come disabled in Essentials because `MapCount` is 87. The window shows what they have and what's missing; **Enable** sets `MapCount` = 110 and a filler `.svmap` (copy of 40, as Essentials does with unused maps) for each missing number, and **Put it back as it was** restores `MapCount` and removes those fillers (kept as `.removed`). Players need an NPC or a portal leading there. Before changing anything, the wizard and the Battle Zones offer to back up the server folder.

**More world tools** (Server ▸):
- **Map connections:** every map in columns by how many hops from where players start (`Map.ini`), with arrows for `.svmap` portals, Gate-Keeper destinations (by where the NPC is placed) and, optionally, respawns. Clicking a map shows where it goes and comes from; double-click opens the `.svmap`. Below, the problems: unreachable maps, portals or destinations to maps missing on the server or in the client, Gate-Keepers with destinations that aren't placed on any map and disabled Battle Zones.
- **Check server maps:** every `.svmap` (in the background): monsters missing from `Monster.SData`, NPCs missing from `NpcQuest.SData`, things outside the map, NPCs and portal destinations underground (using the client `.wld`), portals to missing maps or outside the destination map, and empty monster areas. Double-click opens the map at that spot.
- **Levels per map:** min, max and average monster level of each map (weighted by count), the most common monsters, a chart of every map sorted by level and the levels no map has.
- **NpcQuest: client vs server:** NPCs and quests that are in only one of the two `NpcQuest.SData` files or differ (with the changed fields); copy the chosen rows from one side to the other (the client one is saved into the data.sah encrypted as before; the server one with a `.bak`).
- **Server folder backups:** a dated `.zip` of all of `Bin\Data` in `historial\servidor_copias`; **Restore** first backs up what's there now.
- **One-click fixes** in Check server maps: **Remove NPCs that don't exist**, **Raise to the ground** (underground
  NPCs and destinations), **Delete empty areas** and **Mark special numbers...** (maps 117/118/200 or others that
  portals use with another meaning, so they stop being reported). Asks first and offers a server folder backup.
- **Teleports:** every destination of every Gate-Keeper in one table (NPC, map where it's placed, named destination,
  X/Z, cost and whether the spot is fine). Pick rows and set a cost, multiply it or make it free; **Save** writes
  both `NpcQuest.SData` (client and server).
- **Monster count:** multiplies how many monsters spawn per area, on the chosen maps and only for monsters in a
  level range, with a before/after preview; saves the `.svmap` files with `.bak` and version.

**Named places** (Tools ▸): the zone names the game shows when passing a place (points and regions of the client
`.wld` and their text in `world\N.txt`). Shown on the minimap; click moves the selected one, **Add with a click**
puts a new one, rename or delete. Saves the `.wld` and `.txt` into the data.sah. Handy to name new maps 87–99.

**Patch with what changed** (Tools ▸): lists the data.sah files that are new or changed since the last patch you
made with the program (or since `data.sah.bak` if you haven't made one). **Create a patch with these** copies them
to `historial\parche_pendiente\date` and opens Create patch with that folder loaded; **Mark as already published**
starts counting again from now.

**Server web page:** new **Maps** tab with each map's level range, which maps it leads to and the teleports with
their cost (needs the server folder).

**Check server maps** now also reports (server rules, as Data Studio checks them): monster areas that are all wall or
outside the map (nothing appears), more than 50 of the same monster in one area (over 10,000 is an error: the server
creates them all at startup), guards starting in a wall (they never move) and respawn zones with no box or a box less
than 1 wide (the server fails when someone dies there). **Monster count** never goes over 10,000 per spot and warns
when more than 50 remain.

**Put a monster on the map** (Server ▸, or **Put on the map...** in a monster's window): pick the monster, the map,
size and count and click the minimap; the area is added to the `.svmap`. On the side the steps are checked: it's in
the client `Monster.SData` and in `PS_GameDefs.Mobs` with the same MobID (**Check in the database...**), it has drops in
`MobItems`, the spot is walkable, they aren't too many, and its level against the map's. **New monster copying this
one...** adds it at the end of the client `Monster.SData` with another name and opens the SQL that copies it into
`Mobs` and `MobItems` with the new MobID (all of the original's columns and drops).

**New weapon from a model** (Tools ▸ Items and models, or **New weapon with this row...** in the 3D viewer of an `.ITM`): pick an
`.ITM` row (with **Unused rows only**), the type, which weapon to copy stats from, the name, description, level,
numbers, faction and classes. The icon is built automatically from the 3D viewer (diagonal, with turn, tilt, rotation
and light) on the **empty background of the sheet** of that type (or a frame, or transparent) and goes to a free cell
of the game's sheet; it's also saved in **your own template** (`plantillas_iconos\NN type.png` next to the `.exe`,
e.g. `09 Hoja corta.png`) that grows with each weapon of that type and shows in the icon window's template list,
without touching the original sheets or templates. The row goes to the client `Item.SData` (next free ItemTypeId) and
the SQL for `PS_GameDefs.dbo.Items` opens.

**Unused models (.ITM / .MLT)** (Tools ▸ Items and models): weapon `.ITM` and armor `.MLT` rows (grouped by part and side:
Light = Human/Elf, Fury = DeathEater/Vile; costumes count as used) no item uses, to make new pieces without touching
existing ones, and items pointing to a row that doesn't exist (invisible). Double-click = view in 3D. **Import rows
from another...** (in the 3D viewer of an `.ITM` / `.MLT`) appends the rows of another file (from a folder or another
data.sah) that are missing (same mesh, texture and glow = same row), without changing or renumbering existing ones,
and adds missing meshes and textures.

**Gifts: AP and items** (Database ▸, or **Gifts...** in the GM panel): AP (`Users_Master.Point`, added or subtracted
never below 0) or an item to an account, a character, a guild, all accounts, those online, a faction or accounts with
a character from some level (**No GMs or banned** option). Items go to the account's bank split into stacks of what
fits per slot (`Items.Count`); for one offline character, also to the inventory. The SQL is shown first; it's logged
in the GM log with its undo copy.

**Clean database logs** (Database ▸): `PS_ChatLog.dbo.ChatLog` and `PS_GameLog.dbo.ActionLog` with row count, size and
dates; deletes what's older than N days in batches (each committed on its own, with **Stop**) or empties the table, then
shrinks the database files (`DBCC SHRINKDATABASE`).

**With the database:** when copying client to server, names longer than the column (`MobName` 40 letters...) are cut
with a warning; skill `Weaponvalue` (the client keeps one byte, the database up to 900) no longer overwrites the
database's large value. Deleting an NPC in the middle of `NpcQuest.SData` warns that the server numbers them by place,
and the NPC window warns when a list has more than 100 quests.

**New weapon, shield or armor from a model:** besides weapon `.ITM` files, now shields (`19.ITM`) and armors: pick the
part and faction (e.g. “Chest · Light”, the 8 `.MLT` files of that part) and the row; it warns if the row isn't in
every `.MLT` and which ones costumes use. **Suggest numbers for the level** proposes attack, defense, HP, requirements
and prices for the level set, on a line between items of that type with lower and higher level. **Direction** (↗ or
↘) and **Flip** place the weapon in the icon. **Icons for several items...** builds new icons from the model for the
chosen items of that type at once (in free cells or their own).

**Unused models:** **Assign another model...** fixes items pointing to a row that doesn't exist: pick the row (viewing
it in 3D) and `Item.SData` is saved.

**Check server maps ▸ Check against the database...:** monsters placed in `.svmap` files that aren't in
`PS_GameDefs.Mobs` (the server doesn't create them) and those without drops; double-click opens the map at that area.

**Import items / monsters from another client** (Tools ▸ Items and models / Monsters and NPCs): pick another data.sah and the items (or monsters)
you don't have are listed. They're imported without replacing anything: items at their same number if free, with
their model (`.ITM`: same row if you have it, otherwise added with its meshes and textures), their icon (same picture
if you already have it, otherwise a free cell) and the SQL for `PS_GameDefs.Items`; monsters at the end of
`Monster.SData` with their `monster.MON` model (with meshes, textures and animations) and an SQL that creates them in
`Mobs` by copying one of yours of similar level and setting the client's numbers (no drops).

**Delete an NPC without breaking numbering:** when deleting an NPC in the middle of `NpcQuest.SData`, **Yes** moves the
last NPC of that type into that place and updates everything pointing to it: quests, the other `NpcQuest.SData`
(client ↔ server), the server `.svmap` files (removing the deleted NPC) and `GuildHouse.ini`.

**Clean logs ▸ Automatic:** every day at a set time keeps only the last N days (with the program open and the database
connected), or **Create Windows task...** builds `limpiar_registros.bat` and `instalar_tarea_limpieza.bat` for the SQL
Server machine (with `sqlcmd -E`, no passwords saved).

**.svmap editor:** the selected box has corners to resize it with the mouse, shows its monsters above, and
double-clicking a monster area opens the list to put several.

**Gifts ▸ Gift history...:** every gift given (date, what, how many accounts) and **Undo the gift**, which reverts a
whole one (all accounts at once).

**Database check:** besides checking tables and columns, it now **actually tests** each feature's queries (gifts,
guilds, online, bank, chat, logs, duplicates, maps against the database) read-only and with values that don't exist;
if one fails it shows SQL Server's message (which column or table is missing). The report is also saved on its own
as `diagnostico_<date>.txt` next to the `.exe` (like the Self-test one, `selftest_<date>.txt`): if something fails on
your server, send those two files.

**Change history** (Tools ▸ Check and search): everything the program changed, newest first, in one place: data.sah
files (each save keeps how they were before), server files (.svmap, .ini, NpcQuest), database changes (with their undo
SQL) and NPC deletions. **Undo** puts that change back (files the change added are not deleted: you are told). Kept in
`historial\cambios` (the last 300).

**Imported quests with their NPC:** when importing quests from another client you can pick the NPC that gives them and
the one that receives them: they go into their lists (InQuests / OutQuests) and get their start / end NPC, in the
client and on the server.

**Build the patch when done:** after importing items / monsters / quests, creating a weapon or armor, fixing models,
importing `.ITM` / `.MLT` rows or making many icons, it asks whether to build the patch with what changed right away
(Patch with what changed).

**Shop storage: why an item doesn't show** (GM panel ▸ bank tab ▸ “Check why it doesn't show...”): shows which table
is used (`PS_GameData` or `PS_UserData`, and whether the other one also has rows for the account), whether the account
is in use, and each item with whatever would keep the game from showing it: an ItemID missing from
`PS_GameDefs.dbo.Items`, a repeated slot or one outside 0–239, or more than fits in one slot. It also runs the same procedure the game uses
(`usp_Read_User_StoredPointItems`) and warns if it doesn't read the same. **Fix slots and
amounts** corrects it (with an undo copy). Important: the server (ps_dbAgent) keeps the account's storage in memory
while it's in use and for a while after; whatever is added to the database then isn't seen until the player quits the
game completely and logs in again (or ps_dbAgent is restarted). Giving items now splits them into `Items.Count`
stacks (non-stacking items go one per slot), checks the ItemID exists and warns if the account is in use. Shop
storage items are collected at the shop bank NPC, not at the regular warehouse.

**Content pack** (Tools ▸ Items and models): export items, monsters, sets, shop products or quests to a `.zip` with
everything they use (`.ITM` / `.MLT` / `.MON` model, meshes, textures, animations, icon sheet) and import it into
another client replacing nothing (it goes through “Import from another client” with those rows already picked, to free
numbers and with the database SQL). Handy to move content from the test server to the real one.

**Item history** (Tools ▸ Players and database, or from Duplicate items): whose hands an item went through according
to `PS_GameLog.dbo.ActionLog`, by ItemUID (that item) or ItemID (all of that kind), with search by name. Bold on each
character change. **Action names** lists last week's ActionTypes with an example of each column so you can name them
(114 = sale to NPC and 116 = trade come named).

**What enters and leaves the economy** (Tools ▸ Players and database): how many times each action type happened per
day, with a chart and a warning when a day spikes (more than 3 times the previous week's normal), the items that moved
the most for each type (double-click: its history) and total gold of characters + banks over time (at most one
snapshot per hour when the window opens, plus the Weekly summary ones), warning when it jumps more than 20 %.

**Bulk changes with a formula** (Tools ▸ Items and models): filter items by types, level, faction, class, set or name
and apply `+10%`, `-10%`, `x2`, `+5`, `-3` or `=100` to a field, with rounding and preview; saved into the data.sah
(logged in the Change history) with the database SQL. (The SData editor's bulk edit stays as it was.)

**Quest chain map** (Tools ▸ Quests and texts, or button in “Quest chain”): each chain drawn left to right; red for
broken ones, quests no NPC gives and loops, orange for jumps of more than 10 levels. Untranslated quests (`????`) and
`PreviousQuestId` 9999 / 65535 don't count as errors.

**Quick check** (Start panel): in the background it checks whether the client and server NpcQuest match, whether there
are data.sah changes without a patch and how many days since the last database backup (reads `msdb`); when the program
opens it leaves a note in the status bar if something's missing.

**Self-test:** now also opens the Change history, Bulk changes, Content pack, Import from another client, Scheduled
gifts and the Quest chain map; with the database, Gifts, Gift history, View chat, Duplicate items, Clean logs, Item
history and Economy (all read-only).

**Waiting gifts** (Tools ▸ Players and database, or “Waiting” in Gifts): if an account is in use when you give AP or
items, the server (ps_dbAgent) wouldn't see it; now it waits and is delivered on its own once the account has been out
of the game for 20 minutes (the program checks every minute with the database connected). Works for Gifts, scheduled
gifts and the GM panel's “Give item” (it asks: wait or give now). They can be cancelled or delivered right away.

**Sanctions** (GM panel ▸ Ban, or Tools ▸ Players and database ▸ Sanctions): bans with a reason and duration (1 hour,
1, 3, 7 or 30 days, or forever). Logged in `historial\sanciones.json` with who, when, why and the previous Status;
lifted on its own when it expires. Shows accounts with the same IP (`Users_Master.UserIp`), and the GM panel warns if
the account is banned or shares an IP with a banned one.

**Odd players** (Tools ▸ Players and database): from `ActionLog`, characters doing an action type more than 5 times
the normal, with actions in 18 or more hours of a day, or who gained a lot of gold since the previous day's snapshot.
Sorted by oddness; double-click opens the GM panel. Read-only.

**Simulate the map** (Drops per monster): which items drop in N hours on a map or area, splitting kills by how many of
each monster the `.svmap` has, with a multiplier to simulate a drop event.

**One-step event** (Tools ▸ Patches, events and updater): x experience / x drops / x gold for N hours + a gift to
those online when it starts, scheduled together (with a Discord notice); “Built events” cancels it or repeats it next
week.

**Server logs** (Tools ▸ Server): logs from `ps_dbAgent`, `ps_game`, `ps_login` and the rest (`Log` folder next to the
server's `Data`, or one you pick). Errors in red, text filter (account, procedure) and explanations of known errors
(missing table or column, badly written date, duplicate row, permission, connection...). The Quick check warns about
errors in the last 24 hours.

**Item check** (Item card): at the top of the card, whether the item is in the client Item.SData, in
`PS_GameDefs.dbo.Items` with the same values (and in the server Item.SData if there is one), whether it has a model
and an icon: the usual reasons an item is in the database but the game doesn't show it.

**New account** (GM panel, next to Search): creates a regular or GM account in `Users_Master` (the password isn't
kept by the program); handy to test as a player.

**Move to map** (GM panel, with a character picked): changes `Chars.Map` and the position; picking a map uses the
character's faction spawn point (from the server `.svmap`). The character must be out of the game.

**Player card** (Tools ▸ Players and database, or from the GM panel): an account and its characters in one window: AP,
faction, Status, sanctions, same IP, inventory, shop storage, gifts (given and waiting), recent actions and chat.

**Test the database backups** (Tools ▸ Players and database): `RESTORE VERIFYONLY` of each database's latest backup
and, if asked, restore it as `<database>_prueba`, count tables and rows and drop it. The Quick check shows how long
ago they were tested.

**Discord bot** (Discord ▸ Command bot, optional): in one channel, `!conectados`, `!top`, `!evento` and, for the
authorized IDs, `!regalo <account> <n> AP` or `!regalo <account> <ItemID> [count]` (accounts in use wait). It polls the
messages over HTTPS every 5 seconds while the program is open; the token is kept in your user folder
(`.sah_tool_discord_bot_token.txt`), not in the settings.

**Settings:** waiting minutes for gifts (Waiting gifts), "times the normal" for Odd players, and in Sanctions
“Unlogged bans” to give a reason and end date to older `Status = -5` accounts.

**Armor rows in every .MLT:** “Import rows from another...” on an `.MLT` asks whether to do it in the 8 `.MLT` files of
that part and faction: it adds the missing rows to all of them with the **same number** (padding shorter ones first)
and adds meshes and textures. “Import items from another client” uses it for armors you don't have.

**Icons:** **Outline** (so thin weapons can be read) and **Zoom %** when building the icon.

**Imported monsters:** option to copy the drops of your similar-level monster.

**Undo NPC deletions** (Server ▸): every “move the last one into its place” deletion keeps a copy of everything it
touched (both `NpcQuest.SData`, the `.svmap` files and `GuildHouse.ini`) and from here everything goes back.

**View the chat** (Database ▸, or from Clean logs): search `ChatLog` by text, character, map, type and dates, newest
first, and **Export .csv**. Read-only.

**Duplicated items** (Database ▸): the same ItemUID in more than one place (inventories, banks, guild storage), with the
item, where it is, the owner and the account; double-click opens the GM panel. Read-only.

**Scheduled gifts:** **Schedule...** in Gifts saves the gift (who and what) to be given by itself once, every day or one
day a week at a time (with the program open and the database connected); it goes to the history and can be undone.
New target: **The top N by level** (no GMs).

**Import sets, shop products and quests from another client** (Tools ▸ Items and models / Quests and texts): what you don't have, replacing nothing;
it warns if they use items, monsters or NPCs that aren't there. Products bring the SQL for `ProductList`; quests go to
the client and server `NpcQuest.SData`, and chained ones keep pointing to each other.

**Copy and paste between maps:** in the `.svmap` editor, **Copy** (Ctrl+C) the selection (monster area, NPC, portal,
respawn zone...) and **Paste** (Ctrl+V) on that or another open map, at the mouse.

**Server file versions:** every time the program saves a `PSM_Client` file (SData, `.svmap`, `.ini`, translated
texts...) a dated version is kept in `historial\servidor` (the last 60; the first time, the original too). **Versions...**
button in the Server window: what changed since a version (SData) and **Go back to this version** (the current one is
kept too).

**Monster density** (checkbox above the `.svmap` map): heat overlay of how many monsters there are in each zone (green =
few, red = many). **Map summary**: areas with monsters, total, different kinds, level range (from `Monster.SData`),
empty zones and the most common monsters.

1. Open the client with **Read** (data.sah). The minimap, the `.wld` relief and the names come from it.
2. Click **Server (PSM_Client)...** and pick the `PSM_Client` folder. The tree looks like shStudio's:
   - **Client > Shortcuts:** the Cash, Skill, Item, DualLayerClothes, SetItem, Monster, NpcSkill and NpcQuest `.SData`, plus `monster.MON` and `npc.MON` from the open data.sah. Double-click opens the SData editor (which saves into the data.sah) or the 3D viewer.
   - **Server:** `PSM_Client\Bin\Data` (AI, Lua, Map, the `.ini` files and the server `.SData`).
   - **Databases > PS_GameDefs:** double-click opens the Database window.
3. Double-click a file:
   - `.SData` from the server (`NpcQuest.SData`, `KillStatus.SData`, `SetItem.SData`...) opens the SData editor.
   - `.ini`, `.txt`, `.lua` open a text editor that keeps the encoding and line endings.
   - `Map\NN.svmap` opens the server map editor (see below).
4. Changes are saved to the server file; the first time, `file.bak` is kept. Restart `ps_game` to load the changes.

**The .svmap editor**
- The map shows monster areas, NPCs (with their points), portals (with an arrow to the destination), spawns, named areas and ladders.
- **Ladders vs .wld:** the `.svmap` ladders must be the client `.wld`'s Objects group, in the same order (in the official maps the point is the object's position); if they don't match (a ladder was added or moved in the `.wld`) it may not be climbable in the game. It compares them and offers to copy them from the `.wld` (idea from GX Studio).
- Lists are edited like in the WLD editor; drag on the map to move things.
- In **Monsters**, double-click the Monsters column to open the area's list (MobId + count), with every monster from the client `Monster.SData` available to add.
- **3D view** shows the selected monster or NPC.
- With no client open, the map shows the `.svmap`'s own walk mask and no names.
- **Draw box** (like shStudio): tick the box, pick Monsters, Spawns, Areas or Safe zones, and drag a rectangle on the map. A new monster area opens the monster list right away.
- **3D view of the area:** terrain and objects from the client's `World\NN.wld` in the visible part.
- **Safe zones:** some servers (like GX World) use a `SafeZones.INI`; original Shaiya doesn't have one.
  - If that file is next to the `.svmap` (or in the folders above), that map's zones can be viewed and edited: name, protected faction Light/Fury/Both, and 4 vertices. Drag them to move.
  - **Save safe zones** rewrites only the changed sections (a `.bak` is kept the first time).

**Client and server SData are never mixed.**
- Client files (inside the data.sah) are SEED-encrypted, except `GuildHouse`, `KillStatus` and `PriestTalk`. Server files (`PSM_Client`) are plain.
- The editor shows **CLIENT** or **SERVER** at the top and always saves with the file's own encryption:
  - a server file is saved to the server, unencrypted (**Save to server**);
  - a client file is saved encrypted into the data.sah.
- If **Add**, **Replace** or **Convert SData > Put into data.sah** would put a `.SData` with the wrong encryption into the client (for example one copied from the server), the tool warns you and offers to encrypt it like the client's original.

**Compare client and server** (a button in the Server window, like GX Studio's "Rules in sync"): pick a `.SData` from the server (or from the client Shortcuts). The tool compares its decrypted content with the other side, row by row:
- the top says whether they are **in sync** (same content, only the encryption differs) or how many rows differ;
- there is one tab per table (Merchants, Gate-Keepers, Quests...) listing rows that differ (yellow), exist only on the server (light blue) or exist only on the client (pink);
- the bottom pane shows, field by field, what each side has (including a merchant's items);
- general data that differs (e.g. NpcQuest's `QuestLinks`) is listed separately;
- you can copy **selected rows** or **everything** from one side to the other. The server file stays unencrypted (with a `.bak` the first time) and the client file stays encrypted inside the data.sah (undo with Restore).

Which files exist on both sides:
- On both sides: `NpcQuest`, `SetItem`, `KillStatus`, `GuildHouse`.
- Client only: `Item`, `Monster`, `Skill`, `NpcSkill` and `Cash` (the server uses the `PS_GameDefs` tables, which is why the editor generates SQL). `.MON` files and models are client only too.

The 10 Parsec test `.svmap` files open and save byte-for-byte identical.

## Database
**Automatic backup before changing the database:** before every `UPDATE` / `DELETE` / `INSERT` of the GM panel (and
when pushing rows from the SData editor) the rows about to change are read and the script that puts them back is saved
in `historial\base\` next to the `.exe` (the last 200). The result window has **Undo** (runs it, which also keeps its
own copy) and **Open backups folder**. Anything that can't be copied (unusual statements) is noted in the `.sql` as a
warning.

1. Click **Database...** (or the button in the Server window).
2. Enter the SQL Server IP, user and password (or use Windows authentication), then **Connect**.
3. It lists the databases (pick `PS_GameDefs`) and their tables with row counts. Double-click a table to see its rows (the first 100 / 1000 / 10000...).

Below the query you can:
- type any SQL and **Run** it (anything that isn't a SELECT asks for confirmation);
- search the result;
- **Export CSV**.

Requirements: pyodbc (`build_exe.bat` includes it), TCP/IP enabled on SQL Server and port 1433 open on the VM. The password is never stored on disk.

**Session (like shStudio):** after connecting once, the connection stays open while the program runs: the SData editor, the GM panel, the item card, **Run on the server** and **Import from DB** use it without asking for the password again (it lives only in memory). The main window shows `data.sah: ... · Database: ...` with **Connect DB / Disconnect**. The database is SQL Server (as Shaiya uses), not SQLite.

**Edit cells:** with a table opened from the list, tick **Edit cells** and double-click a cell.
- Enter runs the `UPDATE` on the database right away. Esc cancels; `NULL` empties the cell.
- The row is found by its primary key (or identity column). If the table has no key, it is found by all its values, and only changed if exactly one row matches.
- Key columns can't be edited, and the result of a hand-written query can't be edited either.

**Import from the database into a client SData** (like GX Studio): in the `Item`, `Monster`, `Skill`, `NpcSkill` or `Cash` editor, click **Import from DB...**.
- It reads `PS_GameDefs.dbo.Items / Mobs / Skills / ProductList` (or a CSV exported from the Database window, with **From CSV...**).
- It lists every change (row, field, SData value → database value) before applying anything.
- Only rows that already exist in the SData change: Item by Type + TypeID, Monster by MobID, Skill by SkillID + SkillLevel, Cash by ProductCode. Database rows with no match are counted and ignored.
- It uses the same columns as **Generate SQL**, in reverse. For Monster, only the columns that mean the same on client and server (level, HP, AI, size, element, movement, quest item).
- Names are imported only if you tick **Include names**, because the client may be translated.
- A value that doesn't fit the client field (e.g. `NormalStep = 300` in a byte) is reported and left unchanged.
- Then save the SData as usual; it is encrypted like the original. This works for client SData only.

**GM panel, drops and backup** (buttons in the Database window, or **Tools ▾**, which opens the window and shows
them once connected). Every change is shown as SQL before it runs and goes in a transaction: if anything fails,
nothing changes. When it finishes the result shows up (✓ with how many rows changed, or ✗ with the error) along with
the SQL that ran, with **Save .sql...** and **Copy** (also in Client → server). Before using a column it checks that it exists in your database.
- **GM panel:** search accounts by user, character or UserUID; see their characters (race and class by name), each
  character's inventory and the account bank, with item names. Actions:
  - **Give item:** pick the destination.
    - **Selected character's inventory:** inserted into `CharItems` in the first free place (bags 1 to 5), with the
      item's maximum durability and the `ItemUID` from the database function `dbo.ItemUID()` (if missing, the highest
      + 1). The character must be **offline**: the game won't see an item added this way until they log in again.
    - **Account bank:** `UserStoredPointItems` (in `PS_GameData`, or `PS_UserData` depending on the server). It does not
      show in the inventory: the player takes it from the **banker NPC**, but only on servers that use that storage. Where
      the shop delivers straight to the inventory (like Essentials) it isn't shown in game: use *Inventory*.
      Double-click an item in the **Account bank** tab to change its count, **move it to the inventory** of the
      selected character (offline) or **remove it**.
  - **Change level** (warns if the character shows as online), **faction** (warns if the account already has
    characters), **points (AP)**, **ban** (`Status = -5`) and **unban**.
  - **Edit an item** (double-click in the inventory): the **lapisia** `Gem1` to `Gem6` (list with the names from
    `Items` Type 30; slots the item doesn't have, per `Items.Slot`, are disabled), the **bonus stats** (STR, DEX, REC,
    INT, WIS, LUC, HP, MP, SP) and the **enchant** in `CraftName` (weapons 00-20, armor and shields 50-70), the
    **count** and the **durability** (`Quality`, with the item's maximum). Shows the `UPDATE` first and warns if the
    character is online (the game would overwrite the change on logout). In the bank, double-click changes the count.
    **Save .sql...** writes the item's whole setup as an `UPDATE` (or appends it to an existing `.sql`) to run it
    later. **Presets ▾** saves the lapisia, stats and enchant under a name and puts them on another item with one click:
    first those of the same item (★), then the same type and the rest; if the new item has fewer slots it says how many
    lapisia didn't fit. They are kept in `config\sah_tool_item_presets.json` and can be exported / imported.
    **Best lapis setup...** fills the slots with the lapis that raise the class stat the most: Fighter / Warrior STR,
    Defender / Guardian REC, Ranger / Assassin DEX, Archer / Hunter LUC, Mage / Pagan INT, Priest / Oracle WIS (the
    class comes from the item if only one class can use it, otherwise from the selected character; the stat can be
    changed and is remembered per class). It only uses lapis that go in that item type: in weapons the ones the game
    marks for weapons (`Reqlevel` = 1 on lapis), in armor and shields the ones that aren't weapon-only, helmet lapis
    only in helmets, accessory lapis only in accessories (the client description says so: open the data.sah in the main
    window), and it respects the item's minimum level ("only items of level 31 or higher" = the lapis `ReqInt`). On
    armor and shields that aren't pre-elemental (`Attrib` = 0) you can pick **Fire, Water, Earth or Wind**: the level II
    defense element lapis goes first (level I if there's no II). It shows the result and the total (+250 WIS...)
    before placing them; then you save as usual.
- **Monster drops:** the 9 slots of `PS_GameDefs.dbo.MobItems` for each monster (Grade and chance; slots 1-6 in
  percent, 7-9 per million) and the items of each Grade. Restart `ps_game` so it uses them.
- **Drops by map** (like GX Studio): in the drops window, **Map** + a monster area of the server `.svmap` lists those
  monsters; pick several (Ctrl / Shift + click) and **Apply to selected** sets the grid's 9 slots on them (only what
  differs changes, with the SQL to review first).
- **Drop simulator** (in the drops window; it also shows the gold from selling everything to an NPC, with `Items.Sell` prices, and the item card shows how many kills give a 50 % and 90 % chance to get it): *Simulate kills* with what is typed in the slots, even unsaved. Shows for each slot and item how many were expected and how many dropped (each slot rolls its chance and the item is random among that Grade's items).
- **Backup:** `BACKUP DATABASE` of one database (or all `PS_*` ones) to a `.bak` in a folder **on the server**
  (by default SQL Server's backup folder). It's also offered before running SQL in *replace* mode.
- **Online players:** who is online (account, character, level, race, class, map), how many per map and a chart of the last 24 h / 7 days. Refreshes every 30 s; the chart is built from what is seen while the window is open.
- **GM log:** every change from the GM panel and drops is logged (date, server, what and the SQL) in `sah_tool_gm.log` (next to the .exe); **GM log** button in the panel.
- **Daily backups** (in the backup window): builds `backup_shaiya.bat` (backup with `sqlcmd`, deletes those older than N days) and `instalar_tarea_backup.bat` (creates the Windows scheduled task). Copy them to the VM and run the second one once as administrator. SQL Express has no SQL Server Agent: this is the way to get them.

## CN client (data.sah with an encrypted index)
Some Chinese clients ship with the `data.sah` index encrypted, the case CN_Client_Decryptor handles. Lengths, counts, offsets, sizes and names are XORed; the `.saf` is not encrypted.
- The SAH Tool detects this on **Read**. You can open, extract, add, replace, apply patches and save, and the index **stays encrypted** so that client can still read it.
- When the file opens, the tool warns you and offers **Fix format**. That decrypts it to the normal format, the same as CN_Client_Decryptor's `decrypted.sah`, and keeps `data.sah.fmtbak`.
- The updater also updates a CN client without decrypting it.
- Command line: `cndecrypt data.sah [decrypted.sah]` and `cnencrypt data.sah [output.sah]` (the `.saf` stays the same).

## Fawkes client (data.spk)
The Fawkes client ships everything in one `data.spk`: index and data encrypted with AES-128-GCM and compressed with
zstd. Unlike a normal `data.sah`, it has no file names, only a hash of each one. The keys come from a fixed key inside
the client, so it can be read offline on any PC.

**Read** → pick the `data.spk` and the **data.spk** window opens:
- **Convert to data.sah:** creates a normal `data.sah` + `data.saf` (by default in `data_spk\` next to the `.spk`) and
  opens it here. From then on everything works as with any client: view, extract, 3D, SData editor, maps, patches.
- **Extract to folder...:** the same as `spk.py`: each file in its folder.

**Names:** the `.spk` only keeps `HMAC(path)`, so names are recovered by trying paths:
- the **bundled list** (51,152 names: Freeyia's plus josettttt's build 53127 one), which according to Freeyia names ~98.5%
  of the current client's files;
- **your own lists** (text, one path per line, like `names.txt`);
- the paths found inside **game12.exe** (picked automatically if it's next to the `.spk`);
- **references inside the files** already named (an `.MLT` names its `.3DC` and `.dds` files...);
- **number completion** (`set_001.dds` → `set_002.dds`...), optional because it's slower.

Files left without a name go to `raw\NNNNN_hash.ext` (the extension comes from the content) and are listed in
`data_sin_nombre.csv` with their type, size and format (`DDS 256x256 DXT5 mips=9`, `TGA 108x42 24bpp`...), plus the
notes from the Discord pending list and from a CSV of yours (**Notes**, columns `hash` and `nota`).

It's read-only: the SAH Tool doesn't build a `.spk` back. It needs the `cryptography` and `zstandard` modules
(`build_exe.bat` installs them and puts them in the `.exe`; without building: `pip install cryptography zstandard`).
Command line: `spkinfo`, `spk2sah` and `spkunpack` (see below).

## Standard data.sah format (why shStudio / SAH-Editor couldn't open the SData)
The original `data.sah` has a **nameless root folder**, and each file's 4th field (version) is **0**.
- Older versions of this tool, when **packing**, named the root after the chosen folder (`Data`) and wrote a CRC into that field.
- The game doesn't care, but shStudio, SAH-Editor and the converters build paths from the root name: they look for `Item\Item.SData` and find `Data\Item\Item.SData`, so they "can't open the SData".
- The `.SData` files themselves never changed; they are identical to the originals.

Since v1.0.1 everything is saved in the standard format, including the updater and patches. To fix an existing `data.sah`:
- When you open it, the program warns you and offers **Fix format** (or run `run_sah_tool.py fixformat data.sah`).
- Only the `.sah` is rewritten (a few MB). The `.saf` is not touched, and a copy is kept as `data.sah.fmtbak`.
- The players' updater fixes it automatically.

## SData editor (shStudio style)
Very large tables (Item.SData, for instance) show 2000 rows per page, with **◀ ▶** at the bottom right: search,
filters, the counter and bulk edit still use every matching row, and going to a row (Ctrl+G, global search,
double-click in a list) shows its page by itself. The table opens faster and Tk doesn't have to create tens of
thousands of rows at once (which could crash the program).

Select a `.SData` and press **Edit SData** (or double-click). The editor decrypts SEED, detects the format and the episode, and shows the tables:

| File | Table |
|---|---|
| `Item\Item.SData` | items (EP5 / EP6 / EP6.4), with their icon from `interface\icon\` |
| `Monster\Monster.SData` | monsters |
| `Skill.SData`, `Skill4`, `Skill5`, `NpcSkill.SData` | skills by Id and level, with icon |
| `SetItem`, `Cash`, `KillStatus`, `DualLayerClothes`, `GuildHouse` | their records |

**Editing**
- **Double-click a row** opens its edit window (like shStudio). **Ctrl + double-click**, **Shift + double-click** or
  **F2** edit just the cell (Enter saves, Esc cancels). Every number is range-checked.
- **Item.SData:** the window is the shStudio / GX Studio one for the type: **weapon** (attack "up to", element, range,
  speed, absorb), **armor / shield / cape** (defense, resist, element and cloak fit on chests), **accessory**, **mount**
  (seats, cooldown) and **goods** (quest item, drop rate, the skill it uses and its name, effect, spell group with its
  seconds). All of them: name color (the game palette), classes named by faction, bonuses, OJ # stats and max, enchant
  item, drop group, stack, endurance, price and restriction (account / character). **Enhancement material** (weapons, armor, shields, capes and accessories: it's `ReqLuc` = item ID, type × 1000 + TypeID): list of the materials the client already uses, **Find item...** for any other, and a warning if the ID doesn't exist; if the description names the old material ("Enhancement : Natura Feeler") it is replaced by the new one. Remember to upload the change to the database (`Items.Reqluc`). **All fields...** opens the full list.
- **Skill.SData / NpcSkill.SData** (Toon and Noss Skills): the window shows the skill with **all its levels**: on top
  what they share (faction, mode, tab, type, state, icon, classes), applied to every level; below a table with one level
  per row and only the columns that skill family uses (like GX Studio). Double-click a cell to change it. **All fields of
  the level...** opens that level's full list.
  **Usable with:** the weapons the skill works with (`NeedWeapon1`-`15` and shield, with **All / None**) and
  **Requires: … or …** (`Weapon1` / `Weapon2`). **Descriptions per level...** shows each level's text with the numbers
  that don't match its value in red (e.g. "increases attack by 276" with Weapon bonus = 20): for each number that
  changes between levels it finds the column that matches it most often. You can type there, **put the values in the
  text**, **put the text's numbers in the values** or **copy the first level's text to all** with their numbers. The
  button shows ⚠ and how many levels don't match. **More ▾ → Descriptions that don't match the values** checks the
  whole Skill.SData (double-click opens the skill). Idea from GX Studio.
- **Top right** shows whether a data.sah and a database are loaded (like shStudio). On **Save to data.sah** of an Item,
  Skill, NpcSkill or Cash with no database connected, it warns that the server keeps the old data and offers to connect
  and upload the changes; with the database connected it asks whether to upload the changed rows to `PS_GameDefs` too.
- Changed rows turn yellow. The `#`, `SkillId` and `Level` columns are read-only.
- **Search** filters by any column. The right side shows the icon, name, description and values of the selection.
- **↶ / ↷ (Ctrl+Z / Ctrl+Y):** undo and redo the latest changes (cells, Edit row, product, merchant, duplicate, delete, CSV, JSON, import from DB).
- **New item...** (Item.SData): start from a similar item, set the name, description, icon (**Choose icon...** shows every icon of that type, free ones marked and who uses each; **Import image...** builds a new one) and model (with 3D view), and it is created with the next free ItemTypeId. If the type already has its 255 slots, an unused one is used (empty name, «???», «Bug»). Then it opens the SQL for PS_GameDefs with that item.
- **Item set** (SetItem.SData, double-click): the 13 pieces with icon and name, picked with the item finder (red if
  they don't exist), and the bonus text by number of pieces worn.
- **Monster window** (Monster.SData, double-click, like in GX Studio): name, **model by name** from `monster.MON` with
  **>>** (3D view), level, HP, AI, element, scale, size, movement and the **3 attacks with the skill name** from
  `NpcSkill.SData` (0 = basic attack) and their animation. On the right, with an open database session (or
  **Connect...**), what the server has in `Mobs` (level, HP, experience, gold, named attacks; warns when the level
  differs from the client's), editable right there with **Save to database...** (SQL shown, undo copy; **Client level and HP →** copies them), and the **drops** from `MobItems` with the items of each grade. **Where does it spawn?**
  (the server `.svmap` areas with that MobID; double-click opens the map at that area) and **Edit drops...** (the drops
  window with that monster). The rest is in **All fields...**.
- **Check all quests** (NpcQuest.SData, More menu): the same as **Check quest...** for every quest at once (in the background), errors first; double-click goes to the quest. Quests with no name or only “???” are skipped. Monsters that appear at a relic count as spawning.
- **Quest chain** (NpcQuest.SData, More menu): which quest leads to which (previous quest and each result's next), with
  start and end NPC, levels, monsters to kill and named rewards; anything pointing to something missing is red.
  Double-click = go to the quest in the table.
- **In-game item tooltip** (Item.SData, Ctrl+T or More menu): name in its color, level, classes, attack / defense,
  bonuses, slots, price and the description with `{cN}` colors and line breaks applied. It follows the selected row.
- **Create item line** (Item.SData, More menu): select the base items (e.g. a set's pieces for every class) and a copy
  of each is created with its type's next free ItemTypeId: replace part of the name (and in the description), prefix /
  suffix, level + N, stats + %, price + %, model + N, name color and enhancement material. Preview before creating;
  Ctrl+Z undoes it all. Optional: open the SQL for `PS_GameDefs`.
- **Stat balance** (Item.SData, More menu): chart of attack / defense / HP / stats by level, per item type, with the
  curve of the rest and the outliers in red (adjustable tolerance). Double-click = go to the row.
- **Row comments** (Ctrl+K or More menu): your own note on any item, NPC, quest... («changed for the Christmas
  event», «needs testing»). It isn't sent to the game: it's kept in `config\sah_tool_row_notes.json` (per file, client and
  server apart, and by the row's ID, so it stays on its row even if you add others). Rows with a comment are shown in
  green, the comment appears above the details and the search finds it too. **View comments** lists all of the file's.
- **Class balance** (Item.SData, More menu): the best weapon attack and best defense (helmet + chest + pants + gloves +
  boots + shield) each class can have at each level, per faction and mode, in one chart (also relative to the class
  average) and a table every 10 levels with ▼ where a class falls below 85 % of the average.
- **Row templates** (More menu, in tables that can grow: NpcQuest NPCs and quests, items, monsters...): **Save row as
  template** with a name and **New row from template** (added after the selected one; if the ID is taken it gets the
  next free one). Each tab has its own (`config\sah_tool_row_templates.json`) and a template of another format or episode
  isn't used.
- **Version history** (More menu): every `.SData` save keeps a dated copy in the `historial` folder next to the `.exe`
  (client and server apart, up to 60). Compare a version with what is open (which rows and fields changed) or go back to
  it (Ctrl+Z undoes).
- **Marked rows:** Ctrl+M marks / unmarks the selected rows (blue, remembered); F4 / Shift+F4 goes to the next /
  previous one.
- **Keyboard shortcuts** (More menu): Ctrl+S save, Ctrl+F search, Ctrl+E edit window, Ctrl+D duplicate, Ctrl+B bulk
  edit, Ctrl+T tooltip, Ctrl+G go to a row (# or ItemID), Ctrl+M / F4 marks.
- **Icons (Choose icon...)**, also from the item window (click the icon): every icon of the type, like shStudio. Dotted
  green = free (the sheet's empty background, no items), grey = drawn but unused; below it says which items use the
  selected one. **New icon from an image** (PNG, TGA, BMP, DDS, JPG): empty borders are trimmed, it is scaled to 32x32 by
  averaging (no pixelation or stretching), centered with the margin you pick and pasted over a base: the **sheet's empty
  background** (the frame free cells have, like the game's icons), a generated frame (dark, blue, red, green),
  transparent or **any icon from the list** (right-click → use as base). Large and actual-size preview; it is saved into
  the chosen free cell (or the first free one) of the sheet in the data.sah.
  - **Icon template ▾ → Import an icon template...**: an image with many icons (a downloaded pack, another client's
    sheet, one you made). It is split into cells (32 px like the game; other sizes, 64, 48..., are detected from the
    edges between icons, or set in the same menu, and shrunk to 32x32), and **Show:** at the top switches between **Game sheet** and the template. Click
    selects, Ctrl/Shift + click selects several. **Use this icon** copies it to a free slot of the sheet and gives it to
    the item; **Add selected to the sheet** copies several at once to the free slots (starting from the free one you
    selected). Recent templates stay in the same menu.
  - **Sheet ▾ → Export the sheet as PNG** / **Replace the whole sheet with an image** / **with the template**: edit the
    whole sheet outside and load it back, or switch to another icon set at once. If the type has two sheets (e.g. `01`
    and `101` for swords) it asks which one. It tells you how many items use that sheet; the original stays in
    `data.sah.bak` (Restore).
- **Duplicate row / Delete row(s)** in tables that allow it. In Item, if you change `ItemType`, the item moves to that type's group when saved.
- **Export CSV / Import CSV** (UTF-8, opens in Excel). On import, columns are matched by name; if the CSV has more or fewer rows, rows are added or removed (in tables that allow it).
- **Text:** the encoding of the names (cp1252 by default; cp949 Korean, cp1251 Russian, etc.).

**Saving**
- **Save into data.sah** works like Replace: the file goes to the end of the `.saf`, and a `.bak` is kept for Restore. Or use **Save as file...**.
- The file is encrypted like the original. With no changes, it stays byte-for-byte identical.
- `NpcQuest.SData`, `PriestTalk.SData` and others without a table: **Export decrypted...** lets you use them in another tool, and **Replace with file** puts them back (encrypted like the original).

Decrypting is fast with numpy (`build_exe.bat` includes it). Without numpy it still works, but `Item.SData` takes about 7 s.

**GX Studio-style views:**
- `Item.SData`: tabs **All · Light Gears · Dark Gears · Light Weapons · Dark Weapons · Accessories · Lapis · Capes · Mounts · Consumables · Pets · Wings · Costumes · Others**, with each item's icon in its row.
  **Right-click a tab** to filter by **class** (Light: Fighter, Defender, Ranger, Archer, Mage, Priest; Dark: Warrior,
  Guardian, Assassin, Hunter, Pagan, Oracle), with *not usable by any other class* or *just this class*, by **race**
  (Human / Elf, Deatheater / Vail), by **part** (helmet, armor, pants, gloves, boots; in the Gears tabs), by **weapon
  type** (in Light / Dark Weapons: one- or two-handed sword, axe, dual weapons, spear, mace, hammer, dagger, short sword,
  javelin, staff, bow, crossbow, claw, shield; only those present in that tab) and by
  **required mode** (Easy, Normal, Hard, Ultimate). Handy to find an item without knowing its name; it combines with
  *Search*. A filtered tab shows ▼ and the filter is shown at the bottom.
- **Sort:** click any column header (ItemTypeId, MinLevel, Name...) to sort ascending (▲), again for descending (▼) and a
  third time to go back to the original order. Numbers sort as numbers (2 before 10) and it combines with the filters
  and *Search*. Works in every SData.
  - The tabs are views of the same table, so editing in any of them changes the same item. CSV and SQL always use the full table.
  - There is also a **Grades** tab: items with a drop grade (Grade > 0), sorted by grade.
- `Skill.SData`: **All · Toon Skills · Noss Skills**, with icon and the type name (`21 · Unique Hit Attack`).
- `Cash.SData`: one tab per bag (**EXP & More · Buffs · Character & Fun · Gear & Upgrades · Hidden**).
  - Double-click a product (or **Edit product...**) to open the product window: name, code, description, bag, price, icon and the package's 24 items with their names.
  - **Find items...** searches `Item.SData` and puts the result in the selected slot.
- `NpcQuest.SData` (EP5 and EP6): **Merchants · Gate-Keepers · Blacksmiths · ... · Quests**.
  - Double-click a merchant (or **Edit merchant...**) to open the merchant window: type, who it sells to, welcome message, items it sells, and a list of items to add (type, level and faction filters and search). **Drag** items from the right list to the left one (or within the list to reorder; drag out to remove), with level, price and faction shown. Other-faction items are red, duplicates orange, and items with price 0 or bought back for more than sold yellow. **Sort by type and level**.
  - **Destinations on the map** (NpcQuest.SData, Gate-Keepers tab, More menu): the selected teleporter's destinations on each map's minimap (or the `.wld` relief if there's none); click on the map = move the destination there with the terrain height. Warns if a destination is outside the map, underground, high in the air or on a map the client doesn't have.
  - **Design a quest** (NpcQuest.SData, More menu): name, levels, faction, mode, giving and receiving NPC, what to do (kill up to 2 monsters, collect or deliver up to 3 items, or talk to an NPC), reward (experience, gold and up to 3 items) with **Suggest for the level** (median of same-kind quests of a similar level, scaled by how many must be killed or collected) and the texts. The rest is copied from the most common quest of that kind, the new one is linked to the NPCs (InQuests / OutQuests) and follows the previous quest if you set one. **Also add it** adds it with the same Id to the other NpcQuest (the server one if you opened the client's, or the other way round); that file is saved together with the open one when you save it (if you undo the quest first, it isn't added).
  - The merchant window also shows the NPC's **face** and **model** by name, with **>>** for the 3D view.
  - **NPC window** (double-click any NPC that isn't a merchant, like in GX Studio): the **face** (`interface\NpcFace\<model>.tga`; ▾ opens every face and picking one changes the model), name, faction, the **model by name** from `npc.MON` with **>>** (3D view), how far and how fast it moves and the welcome message. For Gate-Keepers, the **destinations table** (name, map, X, Y, Z, cost) with warnings when one is outside the map, underground or on a map the client doesn't have, and **View and mark on the minimap...**. Below, the **quests it gives** (`InQuests`, they start at this NPC) and **the ones it receives** (`OutQuests`, turned in here) with their names: **Add...** (quest list with search), **Remove**, and double-click opens the quest; it warns when a quest says it starts or ends at another NPC. **Where is it?...** lists the server maps where it is placed (double-click opens the `.svmap` at that NPC) and **Place on map...** adds it to a `.svmap` (or moves it if already there) with a click on the minimap. The other fields stay in **All fields...**.
  - **Quest window** (Quests tab, double-click), in tabs. **General:** name, levels, faction, difficulty, classes and sex, party, previous quest (with name and search), time limit and **who gives it and who receives it** with the NPC's face, how it starts / ends and **Choose NPC...**. **Objectives:** items to collect (with icon and name), monsters to kill (with name), PvP kills and start items; **...** finds the item or monster. **Rewards:** how it is given (always the first, the player picks 1 of N, or the one whose condition is met) and each option (★ = used) with experience, gold, up to 3 items with icon, next quest, condition and completion message. **Texts:** summary, what the NPC says when offering it, reminder and alternate response. The rest is in **All fields...**. **Check quest...** warns when the NPC that gives or receives it doesn't exist, doesn't list it or isn't placed on any server map; when a monster to kill doesn't spawn in any `.svmap`; when nobody drops an item to collect (by `QuestItemId` or, with the database, by its grade); when none of the quest's classes can use a reward; and when the previous or next quest doesn't exist.
- **Map names** (Tools ▾ → World and characters): neither the client nor the server has a number → name list, so the **Shaiya Essentials map list** comes loaded (EP6.4: 0 Raigo/Karis, 1 Erina, ..., 64 Oblivion Island, 70 Kanos Illium, 100-109 Battle Zones). If `Map.ini` has a comment in `[SET_ZONE_N]` or `world\N.txt` names a single place, that is used too. Double-click Name to set your own (in blue, saved in `config`), and **Import list (.txt)** loads a list of yours (lines `0= Raigo`, `75 - Pantanassa`, `100 to 109 - Battle Zones`). It shows whether each map is a field or a dungeon (`Map.ini`), the Gate-Keeper destinations and the places of each map, and marks the free numbers for new maps (87-99: from 110 on the game shows no minimap or name; **New WLD map...** suggests a free one and warns if you pick 110 or more). The names show in NPC destinations, the destinations map, the server's `.svmap` list, drops by map, Where does it spawn?, online players by map, Check quest and the server `.ini` editors.
  - The file is saved byte-for-byte identical if you change nothing.
- Codes have names: faction (`2 · Light`), Cash bag, skill types.
- In the main list, selecting a `.SData` shows whether it is encrypted (SEED) or not.

**Edit windows (Edit row...)**, like the shStudio and GX Studio editors: pick a row and press **Edit row...** or Enter. In `NpcQuest`, double-click works too (Gate-Keepers, NPCs and Quests; merchants have their own window). The row is shown in sections:

| SData | Sections |
|---|---|
| Item | Identity · Requirements · Combat · Bonus · Shop and other |
| Skill / NpcSkill | Identity · Requirements · Type · Cost and timing · Damage · Abilities · Healing and defense |
| Monster | its own window (above); **All fields...**: Identity · Movement · Attacks |
| NpcQuest: Gate-Keepers | NPC · Destination 1-3 (map, X/Y/Z, name, cost) · Quests given / received |
| NpcQuest: NPCs | NPC · Quests given / received (`InQuests` / `OutQuests` as `1, 2, 3`) |
| NpcQuest: Quests | its own window (above); **All fields...**: Quest · Classes · Party and time · Start · Goal · Texts · Reward 1-6 (EP5: 3) |
| SetItem | Set · Pieces (13) · Bonus |
| DualLayerClothes, Cash | their fields (Cash also with the 24 items) |

- Codes are named lists (element, attack speed, NPC type, faction, quest type, ability stats, weapons, etc.); you can still type any other number.
- Next to each ID, the item / monster / NPC / quest name appears and updates as you type.
- Long texts (description, messages) get large boxes. Fields that don't fit any section go to **Other**.
- **OK** validates every value before changing anything; if one is out of range, nothing changes.
- **3D view** opens the item / monster / NPC model.

**More ▾** (in the editor):
- **Bulk edit:** choose rows (the visible ones, with your search, or the selected ones) and up to 3 conditions (`ItemType = 1`, `MinLevel ≥ 40`, name contains...), and change one column in all of them: `= value`, `+ − × ÷` (clamped to the field's range) or replace / add text. Preview of every change; undo with Ctrl+Z.
- **Export JSON / Import JSON** (like Parsec): the whole file as JSON.
  - It includes data that isn't rows, such as `QuestLinks`; binary blocks are written as `{"$hex": ...}`.
  - On import, everything is validated before anything changes.
  - Unchanged texts keep their bytes, so exporting and importing without edits leaves the file identical. This was tested with every SData, MON, ITM, MLX, Seff and DB*.SData.
  - It works for any table in the editor.
- **Convert episode** (Item EP5 / EP6 / EP6.4, Skill and NpcSkill EP5 / EP6, NpcQuest EP5 / EP6):
  - Fields the other episode doesn't have are lost; new fields are set to 0; fields that change size (e.g. `Range`) are adjusted.
  - Skill from EP6 to EP5 keeps 9 of 15 levels. In NpcQuest, completion messages are moved from one format to the other.
  - Converting up and back leaves the file identical.
  - The result stays open, unsaved.
- **Export decrypted...**

## Light / dark / system theme
**Theme** (next to Language, right of Search): **Light**, **Dark** or **System** (follows the Windows mode, Settings ▸
Personalization ▸ Colors, checked every minute). It restyles every open window and the ones opened later, including
colored text, lists and drawings (quest map, charts); it's remembered for next time.

## Convert SData (encrypt / decrypt / CSV / SQL)
**Convert SData** button: add one or more `.SData` files (from disk or selected in the data.sah) and choose an action:

| Action | Result |
|---|---|
| Decrypt | `.SData` without SEED (for tools that need it plain) |
| Encrypt | encrypts it like the client does (if it was already encrypted, it stays the same) |
| SData → CSV | one `.csv` per table (UTF-8, Excel) |
| CSV → SData | uses the original SData as a template and applies the CSV; the output is encrypted or plain like the original |
| SData → SQL | generates the `.sql` for the server database (see below) |

**Put into data.sah** sends the result straight back to the client. `GuildHouse`, `KillStatus` and `PriestTalk` are plain in the client, so the converter warns you and doesn't encrypt them.

## Generate SQL (update the PS_GameDefs database)
In the editor, click **SQL…**. It generates the queries so the server uses the same values as the client:

| SData | Table | Key |
|---|---|---|
| Item | `PS_GameDefs.dbo.Items` | `ItemID = Type*1000 + TypeID` |
| Skill / NpcSkill | `PS_GameDefs.dbo.Skills` | `SkillID` + `SkillLevel` |
| Cash | `PS_GameDefs.dbo.ProductList` | `ProductCode` |

- **Rows:** only changed ones, selected ones, or all.
- **Mode:** *update/insert* (UPDATE if it exists, INSERT if not) or *replace* (DELETE + INSERT).
- Queries run in batches of 200 with `BEGIN TRAN` / `COMMIT` and `SET XACT_ABORT ON`, so a batch is never left half done.
- **Save .sql** (to open in SQL Server Management Studio) or **Run** it directly with pyodbc. Enter the server (e.g. `192.168.x.x\SQLEXPRESS` or `192.168.x.x,1433`), user and ODBC driver; the password is never stored.
- To run it from your PC against the VM you need:
  - SQL Server with TCP/IP enabled (SQL Server Configuration Manager);
  - port 1433 open in the VM's firewall;
  - SQL authentication (user `sa` or another).
- Back up the database before a *replace*, especially.
- After updating, restart `ps_game` so it reads the changes.

## Updater patches (Create patch)
**Test without publishing** (in the Create patch window): builds the patch in a temporary folder and opens it like the
updater, without publishing anything: sound zip, every `update.sah` file readable, unencrypted SData or duplicated IDs,
files the client won't have, `delete.lst` lines that don't exist, broken loose `.exe` / `.dll`, and the patch number
following the client version. **Apply to a copy of the client** really applies it to a copy of `data.sah`, `data.saf`
and `Version.ini` in another folder and checks byte by byte that every file went in right.
**Write notes from the changes** (in the Create patch window): builds the news text from what the patch carries: new,
changed (old → new value, e.g. «Silver Sword: Attack 32 → 47») or removed items, NPCs, quests, monsters and sets, and a
summary of the other files by folder (maps, interface, effects...). Edit it and it goes to the updater news. **Check
before creating** (on): an unencrypted (server) `.SData` in the client, duplicated IDs inside a `.SData`, and models or
maps in the patch naming files the client doesn't have; if something is serious it asks before creating.

This is the layout used by Shaiya's classic Updater.exe:
```
web server (Shaiya folder)             client
  UpdateVersion.ini  PatchFileVersion=N    Version.ini  CurrentVersion=N
  patch\ps0001.patch ... psNNNN.patch
```
- The updater downloads and installs every patch whose number is greater than `CurrentVersion`.
- Each `psNNNN.patch` is a `.zip` (deflate) with `update.sah` + `update.saf`, which are merged into `data.sah`/`data.saf`.
- It can also contain loose files, which are copied to the client folder.

In **Create patch**, pick the web server folder and the number (the next one is suggested). The content can be combined:
- **Changes made to the open data.sah:** everything you added or replaced with this tool since the `.bak`. Deleted files don't travel: the updater only adds or replaces.
- **Folder for data\\:** with the same structure (`item\item.sdata`, `world\...`).
- **Loose files:** `game.exe`, `.dll`, etc. (with their subfolders).

It creates `patch\psNNNN.patch` and sets `PatchFileVersion=N` in `UpdateVersion.ini`, keeping the rest of the file.

**Apply patch** is for testing it on a client: it merges the patch, copies the loose files and sets `CurrentVersion=N` in `Version.ini`.

### Temporary patches (events) and how to revert them
**Apply patch** asks whether to back up what is about to be replaced. The backup goes to `backup_parches\psNNNN\` next to `data.sah`:
```
backup_parches\ps0005\
   data\...      previous versions of the data.sah files the patch replaces
   sueltos\...   previous versions of the loose files (game.exe, dll...)
   LEEME.txt     list of replaced and new files
```
To go back (e.g. when the Christmas event ends): **Create patch → ↶ From backup (revert)** → pick that folder → Create. This makes a new patch (ps0006) that restores the original files for every player.
- Files the patch **added** are listed in the backup's `delete.lst`, and the revert patch deletes them.
- Files the patch deleted are saved in the backup too, so they come back.
- The result is a client exactly like before.
- New loose files (a `.dll` that didn't exist) can't be deleted; they are listed in `LEEME.txt`.

### Deleting files with a patch (delete.lst)
In **Create patch → Files to delete**, pick a `.lst` file: plain text, one path per line, as the SAH Tool shows them:
```
Item\old_event.dds
world\christmas\tree.dds
```
- It goes inside the patch as `delete.lst`, and the updater removes those entries from `data.sah`.
- With **From changes**, the entries you deleted from the data.sah are added automatically.
- It's the same format kurtekat's updater uses.

Recommended: apply the event patch with a backup **on a client identical to the players'** (with every previous patch), so the backup holds exactly the versions they have.

### Folder layout (from now on)
**Web server** (the folder you pick in *Create patch*; it is the `Url=` of `ShaiyaUpdater.ini`):
```
web\
   UpdateVersion.ini        PatchFileVersion=5      (latest patch)
                            UpdaterVersion=2        (only if you published a new updater)
   patch\ps0001.patch ... ps0005.patch
   updater\ShaiyaUpdater.exe                        (new updater, optional)
   notice.txt  notice_pt.txt  notice_en.txt          (news, optional)
```
**What you put into Create patch:**
```
my_changes\data\             same structure as data.sah:  Item\Item.SData, world\..., interface\...
my_changes\loose\            same structure as the game folder: game.exe, *.dll, ShaiyaUpdater.exe...
my_changes\delete.lst        (optional) one data.sah path per line: Item\old.dds
```
**Inside each psNNNN.patch** (built by the SAH Tool): `update.sah` + `update.saf`, `delete.lst`, and the loose files at their paths (`game.exe`, `data\something.dll`...).

**Player client:**
```
Shaiya\  game.exe  data.sah  data.saf  ShaiyaUpdater.exe  ShaiyaUpdater.ini
         Version.ini   CurrentVersion=5   UpdaterVersion=2
```

### Patches made by other tools
**Read** also accepts a `.patch`. It shows the patch's `update.sah`/`.saf`, the loose files and the `delete.lst`, read-only; you can extract files and view them in 3D.
- If the patch has a different layout, the tool offers to **repair** it (the original is kept as `.orig`). Layout differences it handles:
  - everything inside a folder of the zip;
  - `Update.SAH` (different case);
  - paths with `\`;
  - a `Data` root;
  - versions;
  - everything inside a `data` folder;
  - repeated folders;
  - a `delete.lst` with `data\` in front.
- Even unrepaired, the SAH Tool and the Shaiya Updater apply it correctly, because they normalize it when reading.
- If the patch is damaged (broken zip, data outside the `.saf`), the tool says so and nothing is applied.
- Command line: `fixpatch psNNNN.patch [output.patch]`.

## Shaiya Updater (ShaiyaUpdater.exe)
Our own updater for players. It goes in the **client folder**, next to `data.sah`.

When it opens:
1. It reads `Version.ini` and checks `UpdateVersion.ini` on the server.
2. It downloads and installs the missing patches (`patch/psNNNN.patch`). If a replaced file fits in the old one's place, it is written there and the `.saf` doesn't grow.
3. While downloading it shows the amount downloaded, the **speed** (average of the last 3 s) and the **time left**, e.g. `Downloading ps0005.patch (1 of 2) 14.8 MB / 28.6 MB · 3.5 MB/s · 0:04 left`.
4. It enables **Play**, which starts `game.exe`. With no connection, it warns you and still lets you play.

**Settings** (`ShaiyaUpdater.ini`, created automatically the first time; it can be saved as UTF-8, as Windows 11 Notepad does, or ANSI: accented letters show correctly either way):
```
[Updater]
Title=Shaiya              name shown
Url=http://127.0.0.1/     web server folder (with UpdateVersion.ini and patch/)
Game=game.exe
GameArgs=                 arguments for game.exe (empty = none; some clients use: start game)
Data=data.sah
Lang=es                   es / pt / en
AutoStart=0               1 = start the game automatically when done
Timeout=10
RunAsAdmin=1              1 = run the game as administrator (like right-click > Run as administrator)
auto_compac=1             1 = after installing, compact data.saf (frees the space of replaced files)
auto_compac_mb=50         only compact if at least this many MB are free (compacting rewrites the whole .saf)
; --- window (anything left empty is not shown)
Description=              short text under the title
Tags=Fantasy,MMORPG,PvP / PvE
ServerHost=               game server IP -> ONLINE / OFFLINE at the top (checked every 30 s)
                          auto = the same IP / domain as Url= (web server and game on the same machine)
ServerPort=30800
Discord= / Website=       big buttons (JOIN DISCORD / VISIT WEBSITE)
Ranking= Drops= Bosses= Register= Donate= UserPanel=   shortcuts on the right / user menu
ConfigIni=CONFIG.INI      the gear writes FULLSCREEN, SIZE_X and SIZE_Y here
Resolutions=1280x720,1366x768,1600x900,1920x1080,2560x1080,2560x1440,3840x2160
ApiUrl=                   optional login (see below)
LoginRequired=0           1 = PLAY only after logging in
PublicKey=                your signing public key: with it only patches signed by you are installed
Mirrors=                  other URLs with the same content as Url=, comma-separated (if Url= doesn't answer)
MaxSpeedKB=0              download limit in KB/s (0 = no limit; also from the gear)
Profile=                  chosen server from the [Server:Name] sections (empty = the main one)
```
**Several servers:** add `[Server:Name]` sections at the end of the `.ini` with the keys that change (`Title=`,
`Url=`, `ServerHost=`, `GameArgs=`, `Data=`...). At the top, next to the title, **▾ Main** lets you choose; the
updater reopens with that server. If two servers use the same client folder they share the installed patches: use
another folder or another `Data=` for each one.

**Security and downloads**
- **SHA-256 and signature:** when publishing, the SAH Tool writes `psNNNN.patch.sha256` (and `.sig` if you created a
  key in **Tools ▾ → Patch signing**). The updater checks the patch arrived whole; with `PublicKey=` it also requires
  the signature, so nobody can push a fake patch or updater even by changing the web server files or the connection.
  Ed25519 signatures in pure Python (nothing to install).
- **Resume:** downloads stay in `updater_cache\` and, if they're cut, continue where they left off (if the web server
  supports *Range*, like Apache, IIS, Nginx or `servidor_web.bat` + `servidor_web.py`).
- **Pause / limit:** **⏸ Pause** at the bottom left while downloading; the KB/s limit in the gear.
- **Mirrors:** if `Url=` doesn't answer, it tries the `Mirrors=` ones in order.
- **Patch notes:** what you write in *Patch notes* when creating it (`patch\psNNNN.txt`, or `psNNNN_pt.txt` /
  `_en.txt` by language) shows above the news when it's installed.
- **Repair client** (gear): with **Tools ▾ → Prepare client repair** the server has the file list of a healthy client
  with its SHA-256 (`repair\`); the updater checks the player's and downloads only what's missing or damaged, then
  continues with the patches.
- **Install the client from scratch:** if the updater is in a folder without `data.sah` and the server has the repair built (`repair\`), it offers **Install the client (size)**: it downloads everything, checks each file's SHA-256, builds the `data.sah`/`data.saf` and then continues with the patches. If it's cut, it continues where it left off. A new friend only needs `ShaiyaUpdater.exe` and `ShaiyaUpdater.ini`.
- **Requirements:** when done it checks which DirectX 9 (`d3dx9_NN.dll`...) and Visual C++ (`msvcr`, `msvcp`, `vcruntime`) DLLs `game.exe` names and, if one is missing in Windows, shows **⚠ Missing...** with the download link. If `game.exe` is packed it may find none; then it doesn't warn.
- **Notification when done:** if the window is minimized, when it finishes it flashes in the taskbar and shows a
  Windows balloon.
**"Teos"-style window** (like Asher's updater): full-window artwork (1000x620).
- Top bar: server status, settings, language, minimize and close.
- Left: title (or `logo.png`), description, tags, Discord / Website buttons and **our news panel** (`notice.txt`).
- Right: shortcuts (Ranking, Drops, Bosses, Create account, Donate).
- Bottom: status with speed and time left, progress bars and **PLAY**.

What the window can do:
- **⚙ Settings:** full screen and resolution, saved to the game's `CONFIG.INI`. Only those 3 lines change, so `CONFIG.exe` is no longer needed.
- **Game already open:** if a game window is already open, the updater doesn't update (data.sah is in use) and says so.
- **Login (optional):** with `ApiUrl=`, a *Log in* option appears.
  - It uses the same contract as the `API/login.php` from Asher's updater (POST JSON `{username, password}` → `{success, message, userId, points, factionCountry}`), so that PHP works as is.
  - It shows the user, points and faction.
  - **Keep me logged in** stores the session encrypted with the Windows account (DPAPI).
  - Note: that PHP compares the password in plain text, and it travels over HTTP. Use HTTPS if the server is public.

**Comparison with Asher's updater** (github.com/ashershaiya/shaiyaupdater): its core is kurtekat's, unchanged (he says so himself). What's new there is the interface (background, ONLINE/OFFLINE, settings, login, buttons), and that is what was added here.

What ours already did and that one doesn't:
- download speed and time left;
- loose files in the game folder;
- replacing itself without going through `game.exe "new updater"`;
- a backup before each patch;
- repairing patches made by other tools;
- compacting only when there is wasted space (that one rebuilds the **whole** `data.saf` after every update, which is slow and needs twice the disk space);
- CN clients with an encrypted index;
- news by language, and three languages.

Its news panel is a web browser; here we keep our `notice.txt`.

**Automatic compacting**
- Each patch appends new files to the end of `data.saf`; replaced data is left as unused space.
- With `auto_compac=1`, the updater rewrites the `.saf` without that space after installing. It needs free disk space for a new `.saf`; if there isn't enough, it doesn't compact and says so.
- If the power goes out halfway, the next run finishes or undoes it automatically, so the `.sah` always matches the `.saf`.

**Other details**
- `ShaiyaUpdater.exe` asks for administrator rights when it opens (it's built with `--uac-admin`).
- If starting the game fails, the error is shown in red in the window and written to `updater.log` (client folder).
- **Language:** the same ones as the SAH Tool (Spanish, Portuguese, English). Switch with **ES · PT · EN** at the top right; the choice is stored in `Lang=` in the `.ini`.
- **News:** put a `notice.txt` in the web server folder and it shows in the panel. For news by language, add `notice_es.txt`, `notice_pt.txt` and/or `notice_en.txt`; if the chosen language's file is missing, `notice.txt` is shown.
- **Skin:** an `updater_skin` folder next to the .exe, with `background.png` (1000x620), `logo.png` (optional, instead of the title) and `icon.ico`. Asher's artwork is not included (it belongs to his repository); use your own.

**It updates itself**
1. In *Create patch*, pick the new `ShaiyaUpdater.exe` in the last field (or run `pubupdater server ShaiyaUpdater.exe`).
2. It goes to `updater\ShaiyaUpdater.exe` on the server, and `UpdaterVersion` goes up in `UpdateVersion.ini`.
3. When a player opens the updater and the server's `UpdaterVersion` is higher than the one in their `Version.ini`, it downloads the new one and puts it in place of the old one (Windows allows renaming a running .exe).
4. It starts the new one and closes; the new one carries on with the patches.

It also works if a patch carries `ShaiyaUpdater.exe` as a loose file: it is replaced when installation finishes. Other loose files (`game.exe`, dll...) are updated with the patches as always.

**Patch server with nothing to install:** copy `servidor_web.bat` and `servidor_web.py` to the web server folder (the one you pick in *Create patch*) and run it. It serves on port 80 (`servidor_web.bat 8080` for another port).
- Web server on **your own PC** → `Url=http://127.0.0.1/`
- Web server on the **virtual machine** → `Url=http://VM_IP/` (the .bat shows it). Open the port in the VM's firewall. The VM must use a *Bridged* or *Host-only* network so your PC can see it.

### Change the launcher from the server (launcher.ini) and online players
- **launcher.ini** in the web server folder (next to `UpdateVersion.ini`) changes what every player sees without
  recompiling or touching their `ShaiyaUpdater.ini`: `Title`, `Description`, `Tags`, `News` (short headline above the
  news), the links (`Discord`, `Website`, `Ranking`, `Drops`, `Bosses`, `Register`, `Donate`, `UserPanel`) and the
  `Background` / `Logo` images (a `.png` in that same folder; downloaded once). Example: `launcher.ini.ejemplo`.
  `Url`, `Game`, `PublicKey` and anything that decides what is downloaded or run can **not** be changed from there. It
  applies when the updater opens (the last one downloaded; the first time, if the server answers within 2 seconds).
- **Online players:** `servidor_web.bat 80 --online` publishes `status.json` and the updater shows
  `ONLINE · 23 playing`. Counted every 60 s with `sqlcmd` (comes with SQL Server) and the Windows account: no password
  is stored and port 1433 doesn't need to be open. Another SQL: `--online --sql 192.168.0.10`.

## Build and publish on GitHub (automatic)
`.github/workflows/release.yml`: when you push a version tag (`git tag v1.0.77` and `git push origin v1.0.77`), GitHub
builds both `.exe` on Windows with `build_exe.bat` and publishes them in **Releases** with `SHA256SUMS.txt`. The tag must
equal `APP_VER` in `sahtool/__init__.py` (otherwise it stops). It can also be run by hand from the **Actions** tab: the
files stay as an artifact, unpublished.

## Command line
```
run_sah_tool.py list    data.sah [filter]
run_sah_tool.py unpack  data.sah folder
run_sah_tool.py extract data.sah internal\path folder
run_sah_tool.py add     data.sah data\item file_or_folder ...
run_sah_tool.py pack    data_folder new\data.sah
run_sah_tool.py compact data.sah [new\data.sah]   (without new = in place)
run_sah_tool.py restore data.sah
run_sah_tool.py check   data.sah          (format and files outside the .saf)
run_sah_tool.py fixformat data.sah        (converts the .sah to the standard format)
run_sah_tool.py sdatainfo data.sah Item\Item.SData
run_sah_tool.py mkpatch server N [--changes data.sah] [--data folder] [--loose folder] [--delete list.lst] [--no-ini]
run_sah_tool.py applypatch data.sah psNNNN.patch [--backup [folder]]
run_sah_tool.py backuppatch data.sah psNNNN.patch folder     (backup only, without applying)
run_sah_tool.py patchinfo psNNNN.patch
run_sah_tool.py fixpatch  psNNNN.patch [output.patch]
run_sah_tool.py pubupdater server ShaiyaUpdater.exe
run_sah_tool.py decrypt   file.SData output.SData
run_sah_tool.py encrypt   file.SData output.SData
run_sah_tool.py sdata2csv file.SData folder
run_sah_tool.py csv2sdata original.SData csv_folder output.SData
run_sah_tool.py sdata2sql file.SData output.sql [replace]
run_sah_tool.py sdata2json file.SData output.json          (also .MON .ITM .MLX .Seff DB*.SData...)
run_sah_tool.py json2sdata original.SData input.json output.SData
run_sah_tool.py sdataep   file.SData EP5|EP6|EP6.4 output.SData
run_sah_tool.py cndecrypt data.sah [decrypted.sah]
run_sah_tool.py cnencrypt data.sah [output.sah]
run_sah_tool.py spkinfo   data.spk
run_sah_tool.py spk2sah   data.spk data.sah [options]     (Fawkes client -> data.sah + data.saf)
run_sah_tool.py spkunpack data.spk folder [options]
run_sah_tool.py sahdiff   A.sah B.sah [output.patch] [--fast]   (what changed from A to B; with output: patch A -> B)
run_sah_tool.py verify    data.sah
run_sah_tool.py tex2png   texture.dds output.png
run_sah_tool.py png2dds   image.png output.dds [original.dds | DXT1 | DXT3 | DXT5 | ARGB]
run_sah_tool.py signkey
run_sah_tool.py signserver server
run_sah_tool.py repairbuild healthy_client server
                options: --names list.txt  --exe game12.exe  --no-bundled  --no-refs  --numbers  --notes notes.csv
run_sah_tool.py menu
```
(The `.exe` is a windowed app: use `run_sah_tool.py` for the command line.)

## Code layout
```
run_sah_tool.py          SAH Tool launcher (and its .exe entry point)
run_updater.py           updater launcher (and ShaiyaUpdater.exe entry point)
servidor_web.bat / .py   Python patch server with Range (copy both to the web server folder)
updater_skin\           updater icon (and optional background)
tools\make_icons.py      draws both icons (preview in tools\*_preview.png)
build_exe.bat            builds both .exe files with PyInstaller
run_sah_tool.bat         runs the program without building
icon\                    program .ico
sahtool\
  __init__.py            name, version, author and link (APP_VER, APP_AUTHOR, REPO_URL)
  version_info.py        details of both .exe files (version, author, link)
  cli.py                 command line
  console.py             console menu
  i18n.py                active language, tr()
  language\es.py pt.py en.py   texts (one file per language)
  util.py                file names and sizes
  progress.py            progress bar (console or window)
  archive.py             .sah/.saf format: read, write, index (also CN)
  spk.py                 Fawkes data.spk: decryption, names, conversion to .sah/.saf or to a folder
  spkdata\              bundled name list (names.txt.gz) and notes for unnamed files (notes.csv)
  ops.py                 extract, add, replace, delete, pack, compact, restore
  imaging.py             .dds .tga .bmp decoders for the viewer
  audio.py               .wav data and waveform, player (Windows MCI)
  patch.py               updater patches: create, publish, apply
  patchfmt.py            tolerant reading and repair of patches from other tools
  wld.py                 .WLD maps: exact read/write, heights
  svmap.py               server .svmap maps: exact read/write
  safezones.py           SafeZones.INI (safe zones per map)
  sdata\seed.py          SData SEED encryption
  sdata\schema.py        structure engine (read/write/columns)
  sdata\formats.py       Item, Monster, Skill, NpcSkill, SetItem, Cash, KillStatus, DualLayerClothes, GuildHouse, NpcQuest
  sdata\binfmt.py        non-SData tables: MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, PC, WTR, DB*.SData
  sdata\icons.py         item and skill icons
  sdata\views.py         category tabs, code names and which 3D model each item uses
  sdata\forms.py         sections, code names and references for the edit windows
  sdata\convert.py       encrypt/decrypt, SData <-> CSV
  sdata\jsonio.py        SData and tables <-> JSON
  sdata\sql.py           PS_GameDefs queries and execution with pyodbc
  sdata\dbimport.py      import Items / Mobs / Skills / ProductList from the database into client SData
  sdata\compare.py       compare the same SData on client and server
  model3d\               MON/3DC/3DO/ITM/MLT/MLX/ALT/ANI/SMOD/VANI/DG/WTR/MANI/PC/3DE/EFT readers and software renderer (GX Studio port)
  model3d\worldview.py   3D view of a map area (terrain + objects)
  model3d\skilleffects.py skill effects (effect-renderer catalogue)
  updater\core.py        updater: settings, download and patch install, server status, login
  updater\window.py      updater window
  gui\app.py             main window and button actions
  gui\navtree.py         folder tree (loaded in parts)
  gui\viewer.py          image and text viewer
  gui\player.py          sound player
  gui\winutil.py         icon and links
  gui\theme.py           light / dark / system theme
  gui\patchdlg.py        "Create patch" window
  gui\sdata_editor.py    SData editor
  gui\itemform.py        shStudio-style item window (weapon, armor, goods...)
  gui\skillform.py       skill window with all its levels (weapons, descriptions per level)
  gui\npcform.py         NPC window (face, model, destinations, quests it gives / receives)
  gui\questform.py       quest window (NPC with face, objectives and rewards with icons)
  gui\monsterform.py     monster window (model, named attacks, database data and drops)
  gui\rowform.py         base of the hand-made row windows
  gui\refs.py            client names and icons (items, monsters, NPCs, NPC skills) and a searchable list
  gui\mapnamesdlg.py     Map names window
  mapnames.py            map names (Essentials list, Map.ini, client and yours in config)
  srvini.py              server .ini files without losing anything (only touched values change)
  gui\mapini.py          server Map.ini window
  gui\srvini_editors.py  Chaotic Square, online rewards, enchanting, relics
  gui\questcheck.py      Check quest / all quests
  mapsetup.py            what a map needs on the server (.svmap, Map.ini, MapCount) and the Battle Zones
  gui\newmap.py          new map wizard and Battle Zones window
  gui\worldtools.py      map connections, check server maps, levels per map
  gui\npqdiff.py         client vs server NpcQuest
  gui\srvbackup.py       server folder backups
  gui\places.py          named places (wld + world\N.txt)
  gui\teleports.py       Gate-Keeper teleports table
  gui\density.py         monster count per map
  patchsince.py          files changed since the last patch
  itmtools.py            .ITM / .MLT rows: import, unused, weapon render and icon
  gui\weaponmaker.py     new weapon from a model
  gui\itmtools.py        unused models and import rows
  gui\placemob.py        put a monster on the map and new monster
  gui\gifts.py           AP and item gifts
  gui\logclean.py        clean ChatLog / ActionLog
  gui\scriptdlg.py       view / save / run an SQL script
  gui\clientimport.py    import items / monsters from another client
  gui\npcdelete.py       delete an NPC without breaking numbering
  gui\journal.py         single change history (historial\cambios)
  gui\changelog.py       Change history window with Undo
  gui\massedit.py        bulk changes with a formula on Item.SData
  gui\questmap.py        quest chain map
  gui\itemlog.py         item history (ActionLog) and action names
  gui\econlog.py         what enters and leaves the economy (actions per day and gold)
  gui\contentpack.py     content pack (export / import)
  gui\suspects.py        odd players (ActionLog and gold)
  gui\sanctionsdlg.py    sanction windows
  gui\eventwizard.py     one-step event
  sanctions.py           sanctions with reason and duration
  serverlogs.py          server logs (read and classify errors)
  discordbot.py          Discord command bot
  gui\serverlogs.py      server log viewer
  gui\playercard.py      player card
  gui\backupverify.py    test the database backups
  gui\chatview.py        view and search the database chat
  gui\dupes.py           duplicated items (same ItemUID)
  gui\defstables.py      server start tables: StatusDefs, ExpDefs, BaseItemsDefs
  gui\colfilter.py       column filter (SData and model tables)
  dbsession.py           database session (password only in memory)
  errlog.py              error log (sah_tool.log next to the .exe)
  gui\formdlg.py         "Edit row" window (by sections)
  gui\itemwizard.py     "New item" wizard
  gui\iconpicker.py     choose icon and new icon from an image
  iconmaker.py           icon sheets, scaling and composing over a base
  gui\convertdlg.py      "Convert SData" window
  gui\sqldlg.py          "Generate SQL" window
  gui\cashdlg.py         Cash.SData "Product" window
  gui\merchantdlg.py     NpcQuest.SData "Merchant" window
  gui\model3d_view.py    3D viewer window
  gui\skilleffects_dlg.py "Skill effects" window
  gui\wld_editor.py      WLD map editor
  gui\wld_tools.py       WLD editor tools (brushes, undo, placing)
  wldterrain.py          terrain: sculpting, layer masks and light (Field)
  gui\setform.py         item set window
  gui\questchain.py      quest chain
  gui\tooltip.py         in-game item tooltip
  gui\history.py         SData version history
  gui\tkqueue.py         queue so background threads notify the window without touching Tk (avoids random crashes)
  gui\tryon.py           3D character try-on
  minimap.py             terrain view for the minimap
  gui\review.py          full review before publishing
  gui\balance.py         stat balance by level
  gui\itemline.py        create an item line
  gui\rowtemplates.py    row templates
  dbbackup.py            database backup before changes, and undo
  economy.py             economy exploits
  expcurve.py            experience curve by map
  rateevent.py           drop / experience / gold events
  webexport.py           server web page
  patchnotes.py          patch notes and pre-publish check
  sdatamerge.py          bring rows from another client without overwriting yours
  sdata\rowkeys.py       stable key of each row (ItemID, NPC, quest...)
  gui\servertools.py     economy, experience, events and web windows
  gui\rownotes.py        row comments
  questdesign.py         quest designer (logic)
  serverreport.py        weekly server summary
  dbfullbackup.py        full database backup (BACKUP DATABASE, Windows task)
  patchtest.py           test a patch before publishing
  gui\questwizard.py     quest designer window
  gui\classbalance.py    class balance
  gui\scheduler.py       things that run on their own (backups, scheduled events)
  gui\patchtestdlg.py    test-the-patch window
  itemsources.py         how each item is obtained
  charbackup.py          back up / restore a character
  gui\launch.py          open the game
  gui\monitor.py         server monitor
  gui\gatemap.py         teleporter destinations on the minimap
  dbcheck.py             database check
  discord.py             Discord notifications (webhook)
  gui\discord.py         Discord notifications window
  gui\startpanel.py      start panel
  gui\selfupdate.py      check for updates on GitHub
  selftest.py            self-test (data)
  gui\selftestdlg.py     self-test (windows and report)
  gui\helpdoc.py         F1 help
  gui\cfgport.py         export / import settings
  gui\favorites.py       recent and favorites
  gui\monster_extra.py   where a monster spawns and its drops
  gui\svmap_editor.py    .svmap editor, Server (PSM_Client) window and text editor
  gui\dbbrowser.py       Database window
  gui\dbimportdlg.py     "Import from DB" window
  gui\gmpanel.py         GM panel, monster drops and backup
  gmdb.py                queries for the GM panel, drops and backup
  gui\bulkedit.py        SData editor bulk edit
  translate.py           export / import client texts for translation
  modsdir.py             mods folder -> patch with what changed
  events.py              events: files, rollback and start / end patches
  gui\eventsdlg.py       Events window
  ed25519.py             pure-Python Ed25519 signatures (signed patches)
  repair.py              client repair: file list with SHA-256 and comparison
  gui\spkdlg.py          "data.spk" window
  gui\tools.py           Tools button: PNG textures, who uses, verify, search, compare
  texconv.py             textures: DDS/TGA/BMP <-> PNG, DXT1/3/5 compression and mipmaps
  clientcheck.py         references between files, client verification, SData search
  checks.py              unused files, portals, quests and broken-reference fixes
  itemcard.py            item card (client + database)
  itempresets.py         GM panel item presets (lapisia, stats, enchant)
  lapisbest.py           best lapis setup by class and element (GM panel)
  skilldesc.py           skill descriptions against their per-level values
  wldladders.py          .svmap ladders against the .wld objects
  syncdiff.py            compare client with server (Item / Monster / Cash)
  sahdiff.py             compare two data.sah files and patch with the differences
  model3d\objexport.py   export the 3D viewer to OBJ + MTL + PNG
  model3d\meshio.py      .3DO / .3DC meshes <-> OBJ (import keeping skeleton and weights)
  gui\comparedlg.py      Compare client and server window
licenses\               licenses and credits (CREDITOS.txt)
manual\                 user manual as PDF (Manual_ES.pdf, Manual_PT.pdf, Manual_EN.pdf)
```

## Credits
**Lahrenheit** — https://github.com/Lahrenheit/sah-unpacker

This program uses features, formats and parts of the code of other Shaiya community projects. Thanks to their authors:

| Author | Project | What was used | License |
|---|---|---|---|
| **Spelunkern** | [GX Studio](https://github.com/Spelunkern/GX-Studio) and Shaiya GX | Ported 3D viewer (reading models, animations, effects and world objects, software rendering), MON/ITM/MLT model tables, category tabs, Product (Cash) and Merchant (NpcQuest) windows, "Rules in sync" (client / server comparison), "Import from DB", code names in the edit windows, meaning of the item window fields and which columns each skill family uses, `.svmap` format, WLD editor tools (terrain brushes, layer masks, light, placing objects / effects, patrols, new map), drops by map, ideas for the set, monster and quest editors, SEED encryption adaptation | BSD-3-Clause |
| **Matias G Ramirez** (matigramirez) | [Parsec](https://github.com/matigramirez/Parsec) | SData formats (Item, Skill, Monster, NpcQuest, SetItem, Cash...), SEED constants, WLD, svmap, MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, WTR, PC, DB*.SData and EF3 `.EFT` formats, JSON export / import, sample files for the tests | MIT |
| **ilya** (1ly4337) | [shStudio](https://github.com/1ly4337/shStudio) | Item and skill icon logic, SData editor style, Server (PSM_Client) tree, Database window, `.svmap` editor and "draw box" | MIT |
| **cupsocino** | [effect-renderer](https://github.com/cupsocino/effect-renderer) | Skill effect catalogue (`skill_effect_catalogue.json`, included unchanged) and the idea of the "Skill Effects" tab | no published license; included with credit, all rights belong to its author |
| **Freeyia** | spk.py (Discord) | Fawkes `data.spk` format (keys, manifest, chunks, name hash), name list (`names.txt`); name search through the exe, references and numbers | — |
| **josettttt** | (Discord) | `data.spk` pending list (`notes.csv`) and the missing names (the build 53127 list, merged into the bundled one) | — |
| **Papi Shaco** | CN_Client_Decryptor | Key table and method to decrypt / encrypt the index of CN clients | — |
| **Asher** (ashershaiya) | [shaiyaupdater](https://github.com/ashershaiya/shaiyaupdater) | Updater window style, server status, `CONFIG.INI` settings and the `API/login.php` contract (without his artwork) | — |
| **kurtekat** | Shaiya Updater | `delete.lst` format and updater patch layout (the base of Asher's) | — |
| **Velocity.** (Data Studio contributors) | [Data Studio](https://github.com/gonbrandonj-boop/Data-Studio) | Server rules for `.svmap` files (areas in walls, too many monsters per area, guards in walls, respawn zones with no box or too small), the skill `Weaponvalue` the client keeps in one byte, `MobName` length, 100-slot lists and the NPC numbering warning on delete | MIT |
| **Vicsind** | WLD Editor and SMOD Viewer | Ideas for the WLD map editor and for opening loose models in the 3D viewer (the code is new) | — |
| KISA | SEED algorithm (RFC 4269) | `.SData` encryption | — |

The full license texts are in `licenses\` (with a summary in `licenses\CREDITOS.txt`). If you are the author of one of
these projects and want something in this credit changed, please open an issue in the repository.

**Adding a language:** copy `sahtool\language\en.py`, translate the texts and add it to `LANGS` in `sahtool\i18n.py`.
