# -*- coding: utf-8 -*-
"""Avisar a la ventana desde un hilo de fondo sin tocar Tk desde ese hilo.

Tk no admite que otro hilo llame a sus funciones (ni siquiera widget.after): casi siempre anda, pero de vez en
cuando termina en un cierre fatal del programa (por ejemplo "Fatal Python error ... 0x80000003" en tcl/tk).
post(fn) deja fn en una cola; el hilo de la ventana la vacia cada 30 ms y ejecuta cada fn ahi."""
import queue
import threading
import tkinter as tk

_Q = queue.Queue()
_S = {"root": None}
EVERY_MS = 30


def ensure(root=None):
    """Arranca el bombeo de la cola (llamar desde el hilo de la ventana; varias veces no hace nada)."""
    if threading.current_thread() is not threading.main_thread():
        return
    r = _S["root"]
    try:
        if r is not None and r.winfo_exists():
            return
    except tk.TclError:
        pass
    root = root or getattr(tk, "_default_root", None)
    if root is None:
        return
    _S["root"] = root
    root.after(EVERY_MS, _pump)


def _pump():
    root = _S["root"]
    for _ in range(500):
        try:
            fn = _Q.get_nowait()
        except queue.Empty:
            break
        try:
            fn()
        except tk.TclError:
            pass                                      # la ventana ya se cerro
        except Exception:  # noqa
            try:
                import sys
                root.report_callback_exception(*sys.exc_info())
            except Exception:  # noqa
                pass
    try:
        root.after(EVERY_MS, _pump)
    except tk.TclError:
        _S["root"] = None


def post(fn):
    """Ejecuta fn en el hilo de la ventana (enseguida si ya se esta en el)."""
    if threading.current_thread() is threading.main_thread():
        ensure()
        r = _S["root"]
        if r is not None:
            try:
                r.after(0, fn)
                return
            except tk.TclError:
                pass
    _Q.put(fn)
