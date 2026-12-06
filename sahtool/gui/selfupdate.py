# -*- coding: utf-8 -*-
"""Buscar actualizaciones de SAH Unpacker Tool en las releases de GitHub (la ultima etiqueta vX.Y.Z).
Al abrir el programa se revisa una vez por dia en segundo plano y solo avisa si hay una version nueva."""
import json
import threading
import time
import urllib.request
import webbrowser
from tkinter import messagebox

from .. import APP_VER, errlog
from ..i18n import tr
from . import prefs

REPO = "Lahrenheit/sah-unpacker"
API = "https://api.github.com/repos/%s/releases/latest" % REPO
PAGE = "https://github.com/%s/releases/latest" % REPO


def _ver(s):
    s = (s or "").strip().lstrip("vV")
    out = []
    for p in s.split("."):
        num = "".join(c for c in p if c.isdigit())
        out.append(int(num) if num else 0)
    return tuple(out + [0] * (3 - len(out)))


def latest(timeout=10):
    """(etiqueta, url, notas) de la ultima release."""
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "SAH-Unpacker-Tool"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode("utf-8"))
    return d.get("tag_name", ""), d.get("html_url") or PAGE, (d.get("body") or "")[:1500]


def newer(tag, current=APP_VER):
    return _ver(tag) > _ver(current)


def check(app, quiet=True):
    """quiet: al abrir (una vez por dia, solo avisa si hay nueva). No quiet: desde el menu (siempre dice algo)."""
    if quiet:
        if not prefs.get("update_check", True):
            return
        if prefs.get("update_last") == time.strftime("%Y-%m-%d"):
            return
    box = {}

    def work():
        try:
            box["r"] = latest()
        except Exception as e:  # noqa
            errlog.step("buscar actualizaciones: %s", e)
            box["e"] = str(e)

    def wait():
        if "r" not in box and "e" not in box:
            app.root.after(300, wait)
            return
        prefs.put("update_last", time.strftime("%Y-%m-%d"))
        if "e" in box:
            if not quiet:
                messagebox.showerror(tr("up_title"), tr("up_err", box["e"]))
            return
        tag, url, notes = box["r"]
        if newer(tag):
            if messagebox.askyesno(tr("up_title"), tr("up_new", tag, APP_VER, notes.strip()[:800] or "-")):
                webbrowser.open(url)
        elif not quiet:
            messagebox.showinfo(tr("up_title"), tr("up_same", APP_VER, tag or "-"))
    threading.Thread(target=work, daemon=True).start()
    app.root.after(300, wait)

