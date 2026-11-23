# -*- coding: utf-8 -*-
"""Linea de comandos.

    run_sah_tool.py                           ventana (o menu en consola si no hay tkinter)
    run_sah_tool.py data.sah                  ventana con ese archivo abierto
    run_sah_tool.py list    data.sah [filtro]
    run_sah_tool.py unpack  data.sah  carpeta_salida
    run_sah_tool.py extract data.sah  ruta\\interna  carpeta_salida   (un archivo o carpeta)
    run_sah_tool.py add     data.sah  ruta\\interna\\carpeta  archivo_o_carpeta ...
    run_sah_tool.py pack    carpeta_data  nuevo.sah
    run_sah_tool.py compact data.sah  nuevo.sah
    run_sah_tool.py restore data.sah
    run_sah_tool.py check   data.sah
    run_sah_tool.py mkpatch servidor N [--data carpeta] [--changes data.sah] [--loose carpeta] [--no-ini]
                     -> servidor\\patch\\psNNNN.patch + UpdateVersion.ini (PatchFileVersion=N)
    run_sah_tool.py applypatch data.sah psNNNN.patch [--backup [carpeta]]
                     -> lo mismo que el updater; --backup guarda antes lo que se reemplaza
                        (por defecto en backup_parches\\psNNNN junto a data.sah)
    run_sah_tool.py backuppatch data.sah psNNNN.patch carpeta   (solo la copia, sin aplicar)
    run_sah_tool.py patchinfo  psNNNN.patch
    run_sah_tool.py menu                      menu en consola
"""
import sys
from . import i18n
from .i18n import tr
from .archive import load_sah, find_rec, select_items
from .ops import (cmd_list, cmd_unpack, cmd_pack, cmd_extract_items, cmd_add, cmd_compact,
                  cmd_restore, cmd_check)
from .console import console_menu
from . import patch as P


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    i18n.load_lang()
    if len(argv) == 1 or (len(argv) == 2 and argv[1].lower().endswith(".sah")):
        try:
            import tkinter  # noqa: F401
        except ImportError:
            console_menu()
            return 0
        from .gui.app import gui
        gui(argv[1] if len(argv) == 2 else None)
        return 0
    cmd = argv[1]
    if cmd == "list" and len(argv) >= 3:
        cmd_list(argv[2], argv[3] if len(argv) > 3 else None)
    elif cmd == "unpack" and len(argv) == 4:
        cmd_unpack(argv[2], argv[3])
    elif cmd == "pack" and len(argv) == 4:
        cmd_pack(argv[2], argv[3])
    elif cmd == "extract" and len(argv) == 5:
        s = load_sah(argv[2], detect_crc=False)
        r = find_rec(s, argv[3])
        if r is None:
            raise SystemExit(tr("c_notfound", argv[3]))
        cmd_extract_items(argv[2], select_items(r), argv[4], s)
    elif cmd == "add" and len(argv) >= 5:
        cmd_add(argv[2], argv[3], argv[4:])
    elif cmd == "compact" and len(argv) == 4:
        cmd_compact(argv[2], argv[3])
    elif cmd == "restore" and len(argv) == 3:
        cmd_restore(argv[2])
    elif cmd == "check" and len(argv) == 3:
        cmd_check(argv[2])
    elif cmd == "mkpatch" and len(argv) >= 4:
        kw, rest, no_ini = {}, argv[4:], False
        keys = {"--data": "data_dir", "--changes": "changes_sah", "--loose": "loose_dir"}
        i = 0
        while i < len(rest):
            if rest[i] == "--no-ini":
                no_ini = True
                i += 1
            elif rest[i] in keys and i + 1 < len(rest):
                kw[keys[rest[i]]] = rest[i + 1]
                i += 2
            else:
                print(__doc__)
                return 1
        n = int(argv[3])
        if no_ini:
            P.create_patch(P.os.path.join(argv[2], "patch", P.patch_name(n)), **kw)
        else:
            P.publish(argv[2], n, **kw)
    elif cmd == "applypatch" and len(argv) in (4, 5, 6) and (len(argv) == 4 or argv[4] == "--backup"):
        bdir = None
        if len(argv) >= 5:
            bdir = argv[5] if len(argv) == 6 else P.default_backup_dir(argv[2], argv[3])
        P.apply_patch(argv[2], argv[3], True, bdir)
    elif cmd == "backuppatch" and len(argv) == 5:
        P.backup_for_patch(argv[2], argv[3], argv[4])
    elif cmd == "patchinfo" and len(argv) == 3:
        P.list_patch(argv[2])
    elif cmd == "menu":
        console_menu()
    else:
        print(__doc__)
        return 1
    return 0
