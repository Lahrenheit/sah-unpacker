# -*- coding: utf-8 -*-
"""Abrir el juego (game.exe) directamente, sin pasar por el updater, para probar cambios.

Shaiya arranca con los argumentos "start game" (el updater los pasa); se pueden cambiar si el cliente usa otros.
La carpeta por defecto es la del data.sah abierto; desde "Probar el parche" se puede abrir la copia parcheada."""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from ..i18n import tr
from . import prefs

DEFAULT_ARGS = "start game"
EXES = ("game.exe", "Game.exe", "shaiya.exe")


def find_exe(folder):
    if not folder or not os.path.isdir(folder):
        return None
    names = {f.lower(): f for f in os.listdir(folder)}
    for e in EXES:
        if e.lower() in names:
            return os.path.join(folder, names[e.lower()])
    return None


def run(folder, args=None, parent=None):
    """Abre el juego de esa carpeta. Devuelve True si se lanzo."""
    exe = find_exe(folder)
    if exe is None:
        messagebox.showerror(tr("lg_title"), tr("lg_no_exe", folder), parent=parent)
        return False
    args = (prefs.get("game_args", DEFAULT_ARGS) if args is None else args).split()
    try:
        flags = 0x00000008 if sys.platform.startswith("win") else 0         # DETACHED_PROCESS
        subprocess.Popen([exe] + args, cwd=folder, creationflags=flags, close_fds=True)
    except OSError as e:
        messagebox.showerror(tr("lg_title"), tr("lg_fail", exe, e), parent=parent)
        return False
    from .. import errlog
    errlog.step("juego abierto: %s %s", exe, " ".join(args))
    return True


class LaunchDialog:
    def __init__(self, app, folder=None):
        self.app = app
        sah = app.st.get("sah") or ""
        folder = folder or (os.path.dirname(os.path.abspath(sah)) if sah.lower().endswith(".sah") else "")
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("lg_title"))
        w.transient(app.root)
        w.resizable(False, False)
        tk.Label(w, text=tr("lg_hint"), justify="left", wraplength=520, fg="#555").grid(
            row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(8, 6))
        tk.Label(w, text=tr("lg_folder")).grid(row=1, column=0, sticky="e", padx=(10, 4))
        self.folder = tk.StringVar(value=folder)
        tk.Entry(w, textvariable=self.folder, width=50).grid(row=1, column=1, sticky="w")
        tk.Button(w, text="...", command=self.pick).grid(row=1, column=2, padx=6)
        tk.Label(w, text=tr("lg_args")).grid(row=2, column=0, sticky="e", padx=(10, 4))
        self.args = tk.StringVar(value=prefs.get("game_args", DEFAULT_ARGS))
        tk.Entry(w, textvariable=self.args, width=24).grid(row=2, column=1, sticky="w", pady=4)
        self.state = tk.Label(w, text="", anchor="w")
        self.state.grid(row=3, column=0, columnspan=3, sticky="we", padx=10)
        bar = tk.Frame(w)
        bar.grid(row=4, column=0, columnspan=3, pady=8)
        tk.Button(bar, text=tr("lg_open"), font=("MS Sans Serif", 9, "bold"), width=14, command=self.go).pack(
            side="left")
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="left", padx=6)
        self.folder.trace_add("write", lambda *_: self.check())
        self.check()

    def pick(self):
        d = filedialog.askdirectory(parent=self.w, initialdir=self.folder.get() or None)
        if d:
            self.folder.set(d)

    def check(self):
        exe = find_exe(self.folder.get().strip())
        self.state.config(text=(tr("lg_found", os.path.basename(exe)) if exe else tr("lg_no_exe_short")),
                          fg="#1a6e1a" if exe else "#b01818")

    def go(self):
        prefs.put("game_args", self.args.get().strip())
        if run(self.folder.get().strip(), self.args.get().strip(), self.w):
            self.w.destroy()
