# -*- coding: utf-8 -*-
"""Linea de comandos.

    run_sah_tool.py                           ventana (o menu en consola si no hay tkinter)
    run_sah_tool.py data.sah                  ventana con ese archivo abierto
run_sah_tool.py archivo.smod / mapa.wld   visor 3D / editor de mapas de un archivo suelto (tambien .patch,
                                         .dg .wtr .mani .mlx .alt .ani y las tablas .SData .MLX .ALT .Seff .zon...)
    run_sah_tool.py list    data.sah [filtro]
    run_sah_tool.py unpack  data.sah  carpeta_salida
    run_sah_tool.py extract data.sah  ruta\\interna  carpeta_salida   (un archivo o carpeta)
    run_sah_tool.py add     data.sah  ruta\\interna\\carpeta  archivo_o_carpeta ...
    run_sah_tool.py pack    carpeta_data  nuevo.sah
    run_sah_tool.py compact data.sah  [nuevo.sah]   (sin nuevo.sah = en el mismo lugar)
    run_sah_tool.py restore data.sah
    run_sah_tool.py check   data.sah          (formato y archivos fuera del .saf)
    run_sah_tool.py fixformat data.sah        (raiz sin nombre + version 0, como el original)
    run_sah_tool.py mkpatch servidor N [--data carpeta] [--changes data.sah] [--loose carpeta] [--delete lista.lst] [--notes notas.txt] [--no-ini]
                     -> servidor\\patch\\psNNNN.patch + UpdateVersion.ini (PatchFileVersion=N)
    run_sah_tool.py applypatch data.sah psNNNN.patch [--backup [carpeta]]
                     -> lo mismo que el updater; --backup guarda antes lo que se reemplaza
                        (por defecto en backup_parches\\psNNNN junto a data.sah)
    run_sah_tool.py backuppatch data.sah psNNNN.patch carpeta   (solo la copia, sin aplicar)
    run_sah_tool.py patchinfo  psNNNN.patch
run_sah_tool.py fixpatch   psNNNN.patch [salida.patch]   (parche de otra herramienta -> formato estandar)
run_sah_tool.py pubupdater servidor ShaiyaUpdater.exe   (updater nuevo: servidor\\updater\\ + UpdaterVersion)
    run_sah_tool.py sdatainfo data.sah Item\\Item.SData   (formato, episodio, filas de un SData)
    run_sah_tool.py decrypt   archivo.SData salida.SData         (quita el cifrado SEED)
    run_sah_tool.py encrypt   archivo.SData salida.SData         (lo cifra como el cliente)
    run_sah_tool.py sdata2csv archivo.SData carpeta              (un CSV por tabla)
    run_sah_tool.py csv2sdata original.SData carpeta_csv salida.SData
    run_sah_tool.py sdata2sql archivo.SData salida.sql [replace] (PS_GameDefs: Items, Skills, ProductList)
    run_sah_tool.py sdata2json archivo.SData salida.json         (tambien .MON .ITM .MLX .Seff DB*.SData...)
    run_sah_tool.py json2sdata original.SData entrada.json salida.SData
    run_sah_tool.py sdataep   archivo.SData EP5|EP6|EP6.4 salida.SData   (cambiar de episodio)
    run_sah_tool.py cndecrypt data.sah [decrypted.sah]   (cliente CN: indice descifrado, como CN_Client_Decryptor)
    run_sah_tool.py cnencrypt data.sah [salida.sah]      (lo vuelve a cifrar como el cliente CN)
    run_sah_tool.py spkinfo   data.spk                   (cliente Fawkes: archivos y tamano)
    run_sah_tool.py spk2sah   data.spk data.sah [opciones]   (.spk -> data.sah + data.saf normales)
    run_sah_tool.py spkunpack data.spk carpeta [opciones]    (.spk -> carpeta, como spk.py)
                     opciones: --names lista.txt (varias veces)  --exe game12.exe  --no-bundled
                               --no-refs  --numbers  --notes notas.csv
    run_sah_tool.py sahdiff   A.sah B.sah [salida.patch] [--fast]   (que cambio de A a B; con salida: parche A -> B)
    run_sah_tool.py verify    data.sah                   (referencias rotas, modelos e iconos que faltan)
    run_sah_tool.py tex2png   textura.dds salida.png
    run_sah_tool.py png2dds   imagen.png salida.dds [original.dds | DXT1 | DXT3 | DXT5 | ARGB]
    run_sah_tool.py signkey                   (crea la clave de firma y muestra PublicKey= para el updater)
    run_sah_tool.py signserver servidor       (firma los parches y el updater publicados)
    run_sah_tool.py repairbuild cliente_sano servidor   (arma repair/ para "Reparar cliente")
    run_sah_tool.py menu                      menu en consola
"""
import os
import sys
from . import i18n
from .i18n import tr
from .archive import load_sah, find_rec, select_items
from .ops import (cmd_list, cmd_unpack, cmd_pack, cmd_extract_items, cmd_add, cmd_compact,
                  cmd_restore, cmd_check, cmd_fixformat, compact_in_place)
from .console import console_menu
from . import patch as P


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    i18n.load_lang()
    from .model3d import MODEL_EXT
    from .sdata.binfmt import TABLE_EXT
    opens = (".sah", ".patch", ".spk", ".wld", ".sdata") + MODEL_EXT + TABLE_EXT
    if len(argv) == 1 or (len(argv) == 2 and argv[1].lower().endswith(opens)):
        try:
            import tkinter  # noqa: F401
        except ImportError:
            console_menu()
            return 0
        from .gui.app import gui
        gui(argv[1] if len(argv) == 2 else None)
        return 0
    cmd = argv[1]
    if cmd == "selftest":                       # autoprueba con ventanas: SahTool.exe selftest [data.sah]
        os.environ["SAH_SELFTEST"] = "1"
        from .gui.app import gui
        gui(argv[2] if len(argv) > 2 else None)
        return 0
    if cmd == "list" and len(argv) >= 3:
        cmd_list(argv[2], argv[3] if len(argv) > 3 else None)
    elif cmd == "unpack" and len(argv) == 4:
        cmd_unpack(argv[2], argv[3])
    elif cmd == "pack" and len(argv) == 4:
        cmd_pack(argv[2], argv[3])
    elif cmd == "extract" and len(argv) == 5:
        s = load_sah(argv[2])
        r = find_rec(s, argv[3])
        if r is None:
            raise SystemExit(tr("c_notfound", argv[3]))
        cmd_extract_items(argv[2], select_items(r), argv[4], s)
    elif cmd == "add" and len(argv) >= 5:
        cmd_add(argv[2], argv[3], argv[4:])
    elif cmd == "compact" and len(argv) == 4:
        cmd_compact(argv[2], argv[3])
    elif cmd == "compact" and len(argv) == 3:
        compact_in_place(argv[2])
    elif cmd == "restore" and len(argv) == 3:
        cmd_restore(argv[2])
    elif cmd == "fixformat" and len(argv) == 3:
        cmd_fixformat(argv[2])
    elif cmd == "check" and len(argv) == 3:
        cmd_check(argv[2])
    elif cmd == "mkpatch" and len(argv) >= 4:
        kw, rest, no_ini = {}, argv[4:], False
        keys = {"--data": "data_dir", "--changes": "changes_sah", "--loose": "loose_dir", "--delete": "delete",
                "--notes": "notes"}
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
        if kw.get("notes") and P.os.path.isfile(kw["notes"]):
            kw["notes"] = open(kw["notes"], encoding="utf-8").read()
        if no_ini:
            kw.pop("notes", None)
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
    elif cmd == "fixpatch" and len(argv) in (3, 4):
        from .patchfmt import fix_patch
        fix_patch(argv[2], argv[3] if len(argv) == 4 else None)
    elif cmd == "pubupdater" and len(argv) == 4:
        P.publish_updater(argv[2], argv[3])
    elif cmd == "sdatainfo" and len(argv) == 4:
        import time
        from .imaging import read_entry
        from .sdata.formats import SDataDoc
        from .sdata import seed
        s = load_sah(argv[2])
        r = find_rec(s, argv[3])
        if r is None or r["type"] != 2:
            raise SystemExit(tr("c_notfound", argv[3]))
        t = time.time()
        d = SDataDoc(argv[3], read_entry(s, r["obj"], 1 << 30))
        print("%s %s %s  filas=%d  numpy=%s  %.2fs" % (d.kind, d.ep_name, "cifrado" if d.encrypted else "plano",
              sum(len(x.rows) for x in d.tables), seed.np is not None, time.time() - t))
    elif cmd in ("decrypt", "encrypt", "sdata2csv", "csv2sdata", "sdata2sql") and len(argv) >= 4:
        from .sdata import convert
        from .sdata.formats import SDataDoc
        raw = open(argv[2], "rb").read()
        name = os.path.basename(argv[2])
        if cmd == "decrypt":
            open(argv[3], "wb").write(convert.decrypt(raw))
        elif cmd == "encrypt":
            open(argv[3], "wb").write(convert.encrypt(raw))
        elif cmd == "sdata2csv":
            for p in convert.to_csv(SDataDoc(name, raw), argv[3]):
                print(p)
        elif cmd == "csv2sdata" and len(argv) == 5:
            data, n, errs, used = convert.from_csv(raw, name, argv[3])
            open(argv[4], "wb").write(data)
            print("%s: %d cambio(s) desde %s" % (argv[4], n, ", ".join(used)))
            for e in errs:
                print("  ! " + e)
        elif cmd == "sdata2sql":
            mode = "replace" if len(argv) > 4 and argv[4] == "replace" else "upsert"
            with open(argv[3], "w", encoding="utf-8-sig", newline="\r\n") as fh:
                fh.write(convert.to_sql(SDataDoc(name, raw), mode))
        else:
            print(__doc__)
            return 1
        if cmd != "sdata2csv":
            print("OK -> " + argv[-1] if cmd != "sdata2sql" else "OK -> " + argv[3])
    elif cmd in ("sdata2json", "json2sdata", "sdataep") and len(argv) >= 4:
        from .sdata.formats import SDataDoc
        from .sdata import jsonio
        raw = open(argv[2], "rb").read()
        d = SDataDoc(os.path.basename(argv[2]), raw)
        if cmd == "sdata2json":
            with open(argv[3], "w", encoding="utf-8") as fh:
                fh.write(jsonio.dumps(d))
        elif cmd == "json2sdata" and len(argv) == 5:
            with open(argv[3], encoding="utf-8") as fh:
                jsonio.loads_into(d, fh.read())
            open(argv[4], "wb").write(d.to_bytes())
        elif cmd == "sdataep" and len(argv) == 5:
            names = {n.upper(): e for e, n in d.episodes()}
            if argv[3].upper() not in names:
                raise SystemExit("Episodios posibles para %s: %s" % (d.kind, ", ".join(names) or "ninguno"))
            d.convert_episode(names[argv[3].upper()])
            open(argv[4], "wb").write(d.to_bytes())
        else:
            print(__doc__)
            return 1
        print("OK -> " + argv[-1])
    elif cmd in ("cndecrypt", "cnencrypt") and len(argv) in (3, 4):
        from .archive import load_sah, save_sah
        s = load_sah(argv[2])
        out = argv[3] if len(argv) == 4 else os.path.join(os.path.dirname(os.path.abspath(argv[2])),
                                                           "decrypted.sah" if cmd == "cndecrypt" else "encrypted.sah")
        s.cn = cmd == "cnencrypt"
        save_sah(s, out)
        print("OK -> %s  (%d archivos; el .saf es el mismo: copialo con el mismo nombre)" % (out, s.root.count()[0]))
    elif cmd in ("spkinfo", "spk2sah", "spkunpack") and len(argv) >= 3:
        from . import spk as K
        if cmd == "spkinfo":
            K.spk_info(argv[2])
            return 0
        if len(argv) < 4:
            print(__doc__)
            return 1
        opts = dict(names_files=[], exe=None, refs=True, numbers=False, notes=[], bundled=True)
        rest = argv[4:]
        while rest:
            a = rest.pop(0)
            if a in ("--names", "--exe", "--notes") and rest:
                v = rest.pop(0)
                if a == "--exe":
                    opts["exe"] = v
                else:
                    opts["names_files" if a == "--names" else "notes"].append(v)
            elif a == "--no-bundled":
                opts["bundled"] = False
            elif a == "--no-refs":
                opts["refs"] = False
            elif a == "--numbers":
                opts["numbers"] = True
            else:
                print(__doc__)
                return 1
        if opts["exe"] is None:
            opts["exe"] = K.find_exe(argv[2])
        (K.spk_to_sah if cmd == "spk2sah" else K.spk_unpack)(argv[2], argv[3], **opts)
    elif cmd == "sahdiff" and len(argv) >= 4:
        from .sahdiff import cmd_diff
        rest = [a for a in argv[4:] if a != "--fast"]
        cmd_diff(argv[2], argv[3], rest[0] if rest else None, content="--fast" not in argv)
    elif cmd == "verify" and len(argv) == 3:
        from .clientcheck import verify
        res = verify(load_sah(argv[2]))
        for c, src, det in res:
            print("%-11s %s  %s" % (c, src, det))
        print(len(res))
    elif cmd == "tex2png" and len(argv) == 4:
        from .texconv import to_rgba, write_png
        with open(argv[3], "wb") as fh:
            fh.write(write_png(to_rgba(argv[2], open(argv[2], "rb").read())))
        print("OK -> " + argv[3])
    elif cmd == "png2dds" and len(argv) in (4, 5):
        from .texconv import png_to_texture, to_rgba, encode_dds
        src = open(argv[2], "rb").read()
        how = argv[4] if len(argv) == 5 else "DXT5"
        if os.path.isfile(how):
            data, desc, _ = png_to_texture(argv[2], src, open(how, "rb").read(), how)
        else:
            data, desc = encode_dds(to_rgba(argv[2], src), how.upper()), how.upper()
        with open(argv[3], "wb") as fh:
            fh.write(data)
        print("OK -> %s  (%s)" % (argv[3], desc))
    elif cmd == "signkey" and len(argv) == 2:
        print("PublicKey=" + P.new_sign_key())
        print(P.SIGN_KEY)
    elif cmd == "signserver" and len(argv) == 3:
        print(tr("sg_server", P.sign_server(argv[2]), argv[2]))
    elif cmd == "repairbuild" and len(argv) == 4:
        from .repair import build
        build(argv[2], argv[3])
    elif cmd == "menu":
        console_menu()
    else:
        print(__doc__)
        return 1
    return 0
