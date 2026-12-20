# -*- coding: utf-8 -*-
"""Copias completas de la carpeta de datos del servidor (PSM_Client\\Bin\\Data) en historial\\servidor_copias, como
.zip con fecha, para volver atras despues de algo grande (Battle Zones, mapa nuevo, muchos cambios). Restaurar
primero hace otra copia de lo que hay ahora."""
import os
import time
import zipfile
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr

SKIP_EXT = (".bak", ".tmp", ".removed")


def data_dir():
    from .tools import _server_file
    p = _server_file("Map.ini") or _server_file("NpcQuest.SData")
    return os.path.dirname(p) if p else None


def backup_dir():
    from .history import base_dir
    d = os.path.join(base_dir(), "servidor_copias")
    os.makedirs(d, exist_ok=True)
    return d


def make_backup(src, note=""):
    """Zip de toda la carpeta (sin .bak / .tmp / .removed). Devuelve la ruta del zip."""
    name = "Data_%s%s.zip" % (time.strftime("%Y%m%d_%H%M%S"), ("_" + "".join(
        c for c in note if c.isalnum() or c in "-_")[:30]) if note else "")
    out = os.path.join(backup_dir(), name)
    tmp = out + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _dirs, files in os.walk(src):
            for f in files:
                if f.lower().endswith(SKIP_EXT):
                    continue
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, src))
    os.replace(tmp, out)
    return out


def restore_backup(zpath, dst):
    """Copia de lo de ahora y despues extrae el zip encima (no borra archivos que el zip no tenga)."""
    safety = make_backup(dst, "antes_de_restaurar")
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            if n.startswith("/") or ".." in n.replace("\\", "/").split("/"):
                continue
            target = os.path.join(dst, n)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(n) as fh, open(target + ".tmp", "wb") as out:
                out.write(fh.read())
            os.replace(target + ".tmp", target)
    return safety


def ask_backup(parent, note):
    """Antes de algo grande: ofrece hacer la copia. False si el usuario cancela."""
    src = data_dir()
    if not src:
        return True
    ans = messagebox.askyesnocancel(tr("sb_title"), tr("sb_before_q"), parent=parent)
    if ans is None:
        return False
    if ans:
        try:
            make_backup(src, note)
        except OSError as e:
            messagebox.showerror(tr("sb_title"), str(e), parent=parent)
            return False
    return True


class BackupWindow:
    def __init__(self, app):
        self.app = app
        self.src = data_dir()
        if not self.src:
            messagebox.showinfo(tr("sb_title"), tr("nm_need"), parent=app.root)
            return
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("sb_title"))
        w.geometry("760x440")
        tk.Label(w, text=tr("sb_hint", self.src, backup_dir()), fg="#555", anchor="w", justify="left",
                 wraplength=720).pack(fill="x", padx=10, pady=(8, 4))
        self.tv = ttk.Treeview(w, columns=("f", "s"), show="headings")
        self.tv.heading("f", text=tr("wl_file"), anchor="w")
        self.tv.heading("s", text=tr("sb_size"), anchor="w")
        self.tv.column("f", width=520)
        self.tv.column("s", width=120)
        self.tv.pack(fill="both", expand=True, padx=10)
        b = tk.Frame(w)
        b.pack(fill="x", padx=10, pady=8)
        tk.Button(b, text=tr("sb_now"), command=self.now).pack(side="left")
        tk.Button(b, text=tr("sb_restore"), command=self.restore).pack(side="left", padx=6)
        tk.Button(b, text=tr("sb_open"), command=self.open_dir).pack(side="left")
        tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right")
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        d = backup_dir()
        for f in sorted((f for f in os.listdir(d) if f.lower().endswith(".zip")), reverse=True):
            self.tv.insert("", "end", iid=f, values=(f, "%.1f MB" % (os.path.getsize(os.path.join(d, f)) / 1e6)))

    def now(self):
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        try:
            p = make_backup(self.src)
        except OSError as e:
            messagebox.showerror(tr("sb_title"), str(e), parent=self.w)
            return
        finally:
            self.w.config(cursor="")
        self.fill()
        messagebox.showinfo(tr("sb_title"), tr("sb_done", os.path.basename(p)), parent=self.w)

    def restore(self):
        sel = self.tv.selection()
        if not sel:
            return
        if not messagebox.askyesno(tr("sb_title"), tr("sb_restore_q", sel[0], self.src), parent=self.w):
            return
        try:
            safety = restore_backup(os.path.join(backup_dir(), sel[0]), self.src)
        except (OSError, zipfile.BadZipFile) as e:
            messagebox.showerror(tr("sb_title"), str(e), parent=self.w)
            return
        self.fill()
        messagebox.showinfo(tr("sb_title"), tr("sb_restored", sel[0], os.path.basename(safety)), parent=self.w)

    def open_dir(self):
        d = backup_dir()
        try:
            if hasattr(os, "startfile"):
                os.startfile(d)  # noqa
            else:
                import subprocess
                subprocess.Popen(["xdg-open", d])
        except OSError:
            pass
