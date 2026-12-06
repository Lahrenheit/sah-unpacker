# -*- coding: utf-8 -*-
"""Autoprueba del programa en la PC del usuario (Windows, su data.sah, su Python / .exe).

Parte de datos (sin ventanas, en segundo plano):
- entorno: version de Python / Tk / numpy / pyodbc, drivers ODBC, si se puede escribir en config e historial;
- el data.sah: que abra, leer una muestra de archivos del .saf;
- cada SData del cliente y cada tabla de modelos (.MON, .ITM, .MLT...): abrir y volver a armar en memoria y que
  quede identico byte por byte (no se guarda nada).
La parte de ventanas (abrir y cerrar las ventanas principales) la hace gui/selftestdlg.py.
El informe queda en selftest_AAAAMMDD_HHMM.txt al lado del .exe para mandarlo si algo falla. No lleva datos de
cuentas ni contrasenas."""
import os
import platform
import random
import sys
import time

OK, WARN, BAD = "ok", "warn", "bad"


def environment():
    out = []
    out.append((OK, "Python %s · %s · %s" % (platform.python_version(), platform.platform(),
                                            "exe" if getattr(sys, "frozen", False) else "script")))
    try:
        import tkinter
        out.append((OK, "Tk %s" % tkinter.TkVersion))
    except Exception as e:  # noqa
        out.append((BAD, "tkinter: %s" % e))
    try:
        import numpy
        out.append((OK, "numpy %s" % numpy.__version__))
    except Exception as e:  # noqa
        out.append((BAD, "numpy: %s" % e))
    try:
        __import__("pyodbc")
        from .sdata.sql import drivers
        drv = drivers()
        out.append((OK if drv else WARN, "pyodbc · drivers ODBC: %s" % (", ".join(drv) or "ninguno")))
    except Exception as e:  # noqa
        out.append((WARN, "pyodbc: %s" % e))
    from .errlog import cfg_path, exe_dir
    for label, p in (("config", os.path.dirname(cfg_path(".sah_tool_ui.json"))),
                     ("historial", os.path.join(exe_dir(), "historial"))):
        try:
            os.makedirs(p, exist_ok=True)
            test = os.path.join(p, ".selftest")
            with open(test, "w") as fh:
                fh.write("x")
            os.remove(test)
            out.append((OK, "%s: %s" % (label, p)))
        except OSError as e:
            out.append((BAD, "%s: %s (%s)" % (label, p, e)))
    return out


def archive(sah_path, say=None, sample=300):
    """(sah o None, lineas)"""
    from .archive import load_sah
    from .imaging import read_entry
    say = say or (lambda *_a: None)
    out = []
    t0 = time.time()
    try:
        s = load_sah(sah_path)
    except (Exception, SystemExit) as e:  # noqa
        return None, [(BAD, "data.sah: %s: %s" % (type(e).__name__, e))]
    files = list(s.root.walk_files())
    out.append((OK, "data.sah: %d archivos (%.1fs)" % (len(files), time.time() - t0)))
    say("saf")
    rnd = random.Random(1)
    pick = rnd.sample(files, min(sample, len(files)))
    bad = []
    for e in pick:
        try:
            read_entry(s, e, 1 << 28)
        except Exception as ex:  # noqa
            bad.append("%s: %s" % (e.name.decode("latin-1"), ex))
    out.append((OK if not bad else BAD, "data.saf: %d de %d archivos leidos bien" % (len(pick) - len(bad), len(pick))))
    out += [(BAD, "  " + b) for b in bad[:10]]
    return s, out


def tables(s, say=None):
    """Cada SData y tabla de modelos: abrir y volver a armar, identico."""
    from .archive import path_str
    from .imaging import read_entry
    from .sdata.binfmt import TABLE_EXT
    from .sdata.formats import SDataDoc
    say = say or (lambda *_a: None)
    out = []
    n_ok = n = 0
    for e in s.root.walk_files():
        name = e.name.decode("latin-1")
        low = name.lower()
        if not (low.endswith(".sdata") or low.endswith(TABLE_EXT)):
            continue
        p = path_str(e.parent.parts()[1:] + (e.name,))
        n += 1
        if n % 25 == 0:
            say(p)
        try:
            raw = read_entry(s, e, 1 << 30)
            if not raw:
                continue
            doc = SDataDoc(name, raw)
            if doc.to_bytes() == raw:
                n_ok += 1
            else:
                out.append((BAD, "  %s: se vuelve a armar distinto (%s)" % (p, doc.kind)))
        except KeyError:                       # formato que el programa no edita (PriestTalk...): no cuenta
            n -= 1
        except Exception as ex:  # noqa
            out.append((WARN, "  %s: %s: %s" % (p, type(ex).__name__, str(ex)[:120])))
    head = (OK if n_ok == n else (BAD if any(x[0] == BAD for x in out) else WARN),
            "Tablas (SData y modelos): %d de %d identicas al volver a armarlas" % (n_ok, n))
    return [head] + out[:60]


def report(lines, sah_path):
    from . import APP_VER
    from .errlog import exe_dir
    p = os.path.join(exe_dir(), "selftest_%s.txt" % time.strftime("%Y%m%d_%H%M"))
    marks = {OK: "OK  ", WARN: "!   ", BAD: "MAL "}
    text = ["SAH Unpacker Tool %s - autoprueba %s" % (APP_VER, time.strftime("%Y-%m-%d %H:%M")),
            "data.sah: %s" % (sah_path or "-"), ""]
    text += [marks.get(lv, "    ") + t for lv, t in lines]
    bad = sum(1 for lv, _t in lines if lv == BAD)
    text += ["", "Resultado: %s" % ("todo bien" if not bad else "%d problema(s)" % bad)]
    try:
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(text) + "\n")
    except OSError:
        p = None
    return p, "\n".join(text)
