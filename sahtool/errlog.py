# -*- coding: utf-8 -*-
"""Registro de errores (sah_tool.log / shaiya_updater.log al lado del .exe) y hilos seguros para la ventana.

setup(nombre)      errores no atrapados (del programa, de los hilos y de Tk) y cierres bruscos
                   (faulthandler) van al .log con fecha y la version
install_tk(root)   errores de los botones: al .log y en un mensaje (en vez de cortar), y las llamadas
                   widget.after(...) que hacen los hilos se pasan a la ventana principal (Tk no se lleva bien
                   con varios hilos en Windows y puede cerrar el programa)
path()             ruta del .log
"""
import logging
import logging.handlers
import os
import queue
import sys
import threading
import traceback

_log = logging.getLogger("sahtool")
_state = {"fault": None, "root": None, "path": None}
_q = queue.Queue()


def exe_dir():
    """Carpeta del .exe (o de run_sah_tool.py / run_updater.py si se corre con Python)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    main = sys.argv[0] if sys.argv and sys.argv[0] not in ("", "-c") else ""
    return os.path.dirname(os.path.abspath(main)) if main else os.getcwd()


def cfg_path(filename):
    """Donde se guarda un archivo de configuracion. En SAH Unpacker Tool (SAH_TOOL_PORTABLE=1, lo pone
    run_sah_tool.py): en la carpeta config al lado del .exe, asi el programa se copia a otra PC con todo; la primera
    vez se copia el que habia en la carpeta del usuario. En el updater (o si no se puede escribir): carpeta del usuario."""
    home = os.path.join(os.path.expanduser("~"), filename)
    if os.environ.get("SAH_TOOL_PORTABLE") != "1":
        return home
    d = os.path.join(exe_dir(), "config")
    try:
        os.makedirs(d, exist_ok=True)
        if not os.access(d, os.W_OK):
            return home
    except OSError:
        return home
    new = os.path.join(d, filename.lstrip("."))
    if not os.path.exists(new) and os.path.exists(home):
        try:
            import shutil
            shutil.copy2(home, new)
        except OSError:
            return home
    return new


def _writable(p):
    try:
        with open(p, "a", encoding="utf-8"):
            pass
        return True
    except OSError:
        return False


def path(name="sah_tool"):
    """Ruta del .log: al lado del .exe; si esa carpeta no deja escribir (Archivos de programa...), en la carpeta
    del usuario."""
    if _state["path"]:
        return _state["path"]
    p = os.path.join(exe_dir(), "%s.log" % name)
    if not _writable(p):
        p = os.path.join(os.path.expanduser("~"), "%s.log" % name)
    return p


def crash_path(p=None):
    """sah_tool.log -> sah_tool_crash.log (termina en .log: el Reparar cliente del updater no lo toca)."""
    p = p or path()
    return p[:-4] + "_crash.log"


def setup(name="sah_tool"):
    if _log.handlers:
        return _log
    from . import APP_NAME, APP_VER
    p = path(name)
    try:
        h = logging.handlers.RotatingFileHandler(p, maxBytes=2 * 1024 * 1024, backupCount=2, encoding="utf-8")
    except OSError:
        return _log
    h.namer = lambda n: n[:-6] + "." + n[-1] + ".log" if n[-2:-1] == "." and n[-6:-2] == ".log" else n
    _state["path"] = p
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(threadName)s: %(message)s"))
    _log.addHandler(h)
    _log.setLevel(logging.INFO)
    import struct
    try:
        import tkinter
        tkv = "Tk %s" % tkinter.TkVersion
    except Exception:  # noqa
        tkv = "sin Tk"
    _log.info("---- %s %s  python %s %d bits  %s  %s", APP_NAME, APP_VER, sys.version.split()[0],
              struct.calcsize("P") * 8, sys.platform, tkv)
    try:
        import faulthandler
        _state["fault"] = open(crash_path(p), "a", encoding="utf-8")
        faulthandler.enable(_state["fault"])
        import atexit

        def _drop_empty():                      # si no hubo cierre brusco, no queda un archivo vacio
            try:
                f = _state["fault"]
                faulthandler.disable()
                f.close()
                if os.path.getsize(f.name) == 0:
                    os.remove(f.name)
            except (OSError, ValueError):
                pass
        atexit.register(_drop_empty)
    except (OSError, RuntimeError, ImportError, AttributeError):
        pass

    def hook(t, v, tb):
        _log.error("Error no atrapado:\n%s", "".join(traceback.format_exception(t, v, tb)))
        sys.__excepthook__(t, v, tb)
    sys.excepthook = hook

    def thook(args):
        if args.exc_type is SystemExit:
            return
        _log.error("Error en el hilo %s:\n%s", getattr(args.thread, "name", "?"),
                   "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
    threading.excepthook = thook
    return _log


def mem_mb():
    """Memoria usada por el programa (MB) en Windows; 0 si no se puede saber."""
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c),
                                                    c.cb):
            return c.WorkingSetSize // (1024 * 1024)
    except Exception:  # noqa - fuera de Windows
        pass
    return 0


def step(msg, *args):
    """Pista de lo que se estaba haciendo: si el programa se cierra de golpe, la ultima linea del .log dice
    donde estaba."""
    try:
        _log.info(msg + "  [mem %d MB]", *(args + (mem_mb(),)))
        for h in _log.handlers:
            h.flush()
    except Exception:  # noqa
        pass


def error(msg, *args):
    _log.error(msg, *args)


def info(msg, *args):
    _log.info(msg, *args)


def exception(msg):
    """Llamar dentro de un except: guarda el traceback completo."""
    _log.error("%s\n%s", msg, traceback.format_exc())


def install_tk(root, title="SAH Unpacker Tool"):
    import tkinter as tk
    _state["root"] = root

    def report(exc, val, tb):
        text = "".join(traceback.format_exception(exc, val, tb))
        _log.error("Error en la ventana:\n%s", text)
        try:
            from tkinter import messagebox
            messagebox.showerror(title, "%s: %s\n\n%s" % (exc.__name__, val, path()))
        except Exception:  # noqa
            pass
    root.report_callback_exception = report

    if not getattr(tk.Misc, "_sah_after", None):
        orig = tk.Misc.after

        def after(self, ms, func=None, *args):
            if func is not None and threading.current_thread() is not threading.main_thread() \
                    and _state["root"] is not None:
                _q.put((self, func, args))
                return None
            return orig(self, ms, func, *args)
        tk.Misc.after = after
        tk.Misc._sah_after = orig

    def poll():
        try:
            while True:
                w, func, args = _q.get_nowait()
                try:
                    if w.winfo_exists():
                        func(*args)
                except tk.TclError:
                    pass
                except Exception:  # noqa
                    report(*sys.exc_info())
        except queue.Empty:
            pass
        try:
            tk.Misc._sah_after(root, 40, poll)
        except tk.TclError:
            pass
    poll()


def open_log(parent=None):
    """Abre el .log con el programa que tenga Windows para .txt / .log."""
    p = path()
    if not os.path.exists(p):
        open(p, "a").close()
    try:
        os.startfile(p)  # noqa  (solo Windows)
    except AttributeError:
        import subprocess
        subprocess.Popen(["xdg-open", p])
    except OSError as e:
        from tkinter import messagebox
        messagebox.showinfo("log", "%s\n%s" % (p, e), parent=parent)
