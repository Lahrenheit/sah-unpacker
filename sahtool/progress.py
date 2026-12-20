# -*- coding: utf-8 -*-
"""Progreso: barra en consola o, si la ventana registra un callback, en la ventana."""
import sys
import time
from .i18n import tr


def console_progress(done, total, fdone, ftotal, name, final=False):
    pct = 100.0 if total == 0 else done * 100.0 / total
    if sys.stdout.isatty():
        w = 30
        k = int(w * pct / 100)
        line = "\r[%s%s] %5.1f%%  %d/%d %s  %s" % (
            "#" * k, "-" * (w - k), pct, fdone, ftotal, tr("c_files_n"), name[-35:].ljust(35))
        sys.stdout.write(line + ("\n" if final else ""))
        sys.stdout.flush()
    else:
        step = int(pct // 10)
        if final or step > console_progress.last:
            console_progress.last = step
            print("%3d%%  %d/%d %s" % (int(pct), fdone, ftotal, tr("c_files_n")))
console_progress.last = -1

_cb = {"f": console_progress}


def set_callback(fn):
    """La ventana registra aqui su funcion (done, total, fdone, ftotal, name)."""
    _cb["f"] = fn or console_progress


class Progress:
    def __init__(self, total_bytes, total_files):
        self.total, self.ftotal = total_bytes, total_files
        self.done = self.fdone = 0
        self.name = ""
        self.last = 0.0
        console_progress.last = -1
        self._emit(False)

    def _emit(self, final):
        f = _cb["f"]
        if f is console_progress:
            f(self.done, self.total, self.fdone, self.ftotal, self.name, final)
        else:
            f(self.done, self.total, self.fdone, self.ftotal, self.name)

    def add(self, nbytes, name=None):
        self.done += nbytes
        if name is not None:
            self.name = name
        now = time.time()
        if now - self.last >= 0.05:
            self.last = now
            self._emit(False)

    def file_done(self):
        self.fdone += 1

    def finish(self):
        self.done, self.fdone = self.total, self.ftotal
        self._emit(True)
