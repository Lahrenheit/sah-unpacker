# -*- coding: utf-8 -*-
"""Ventana "Probar el parche": el resultado de patchtest.check y el boton para aplicarlo a una copia del cliente."""
import os
import shutil
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..i18n import tr
from .servertools import bg

COLORS = {"ok": "#1a6e1a", "info": "#333333", "warn": "#a86400", "bad": "#b01818"}
ICONS = {"ok": "✔ ", "info": "• ", "warn": "! ", "bad": "✘ "}


def build_and_test(parent, client_sah, kw, number=1):
    """Arma el parche con kw (lo mismo que Crear parche) en una carpeta temporal y lo prueba."""
    from ..patch import create_patch, patch_name
    tmp = tempfile.mkdtemp(prefix="sahpbuild_")
    out = os.path.join(tmp, patch_name(number))

    def work():
        create_patch(out, **kw)
        return out
    bg(parent, work, lambda p: PatchTest(parent, p, client_sah, cleanup=tmp), tr("pt_title"))


def pick_and_test(app):
    p = filedialog.askopenfilename(title=tr("pt_pick"), filetypes=[("Shaiya patch", "*.patch"), ("*", "*.*")])
    if p:
        PatchTest(app.root, p, app.st.get("sah") if (app.st.get("sah") or "").lower().endswith(".sah") else None)


class PatchTest:
    def __init__(self, parent, patch_file, client_sah, cleanup=None):
        self.patch, self.client, self.cleanup = patch_file, client_sah, cleanup
        w = self.w = tk.Toplevel(parent)
        w.title("%s — %s" % (tr("pt_title"), os.path.basename(patch_file)))
        w.geometry("900x600")
        w.protocol("WM_DELETE_WINDOW", self.close)
        tk.Label(w, text=tr("pt_hint", client_sah or tr("pt_no_client")), justify="left", anchor="w", fg="#555",
                 wraplength=870).pack(fill="x", padx=10, pady=(8, 4))
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10)
        self.t = tk.Text(fr, wrap="word", font=("Segoe UI", 9))
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for k, c in COLORS.items():
            self.t.tag_configure(k, foreground=c)
        self.t.tag_configure("bad", foreground=COLORS["bad"], font=("Segoe UI", 9, "bold"))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.copy_btn = tk.Button(bar, text=tr("pt_copy_btn"), command=self.apply_copy,
                                  state="normal" if client_sah else "disabled")
        self.copy_btn.pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=self.close).pack(side="right")
        self.say([("info", tr("pt_running"))])
        from ..patchtest import check
        bg(w, lambda: check(patch_file, client_sah), self.done, tr("pt_title"))

    def say(self, lines, clear=False):
        self.t.config(state="normal")
        if clear:
            self.t.delete("1.0", "end")
        for level, text in lines:
            self.t.insert("end", ICONS.get(level, "") + text + "\n", (level,))
        self.t.config(state="disabled")
        self.t.see("end")

    def done(self, res):
        lines, info = res
        self.say(lines, clear=True)
        if info.get("files") or info.get("loose"):
            self.say([("info", tr("pt_summary", info["files"], info["bytes"] / 1048576.0, info["loose"],
                                  info["deletes"]))])

    def apply_copy(self):
        base = os.path.dirname(os.path.abspath(self.client))
        size = sum(os.path.getsize(os.path.join(base, f)) for f in os.listdir(base)
                   if f.lower().endswith((".sah", ".saf")) and os.path.isfile(os.path.join(base, f)))
        d = filedialog.askdirectory(parent=self.w, title=tr("pt_copy_dir"))
        if not d:
            return
        if os.path.abspath(d) == base:
            messagebox.showerror(tr("pt_title"), tr("pt_same_dir"), parent=self.w)
            return
        free = shutil.disk_usage(d).free
        if free < size * 1.2:
            messagebox.showerror(tr("pt_title"), tr("pt_no_space", size / 1073741824.0, free / 1073741824.0),
                                 parent=self.w)
            return
        if not messagebox.askyesno(tr("pt_title"), tr("pt_copy_q", size / 1073741824.0, d), parent=self.w):
            return
        from ..patchtest import apply_copy
        self.copy_btn.config(state="disabled")
        self.say([("info", tr("pt_copying_all"))])
        def done(lines):
            self.say(lines)
            from .launch import find_exe
            if find_exe(d) is None:
                src = os.path.dirname(os.path.abspath(self.client))
                self.say([("info", tr("lg_copy_hint", src, d))])
            tk.Button(self.copy_btn.master, text=tr("lg_open_copy"),
                      command=lambda: __import__("sahtool.gui.launch", fromlist=["x"]).run(d, None, self.w)).pack(
                side="left", padx=6)
        bg(self.w, lambda: apply_copy(self.patch, self.client, d), done, tr("pt_title"))

    def close(self):
        if self.cleanup:
            shutil.rmtree(self.cleanup, ignore_errors=True)
        self.w.destroy()
