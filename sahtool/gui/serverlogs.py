# -*- coding: utf-8 -*-
"""Visor de los logs del servidor (ps_dbAgent, ps_game, ps_login...): errores resaltados, filtro por texto
(cuenta, personaje, procedimiento) y explicacion de los errores conocidos."""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog

from ..i18n import tr
from .. import serverlogs
from .tkqueue import ensure, post


def log_dirs():
    from . import prefs
    from .tools import _server_file
    own = prefs.get("server_log_dir", "") or ""
    data = None
    for name in ("Map.ini", "NpcQuest.SData", "SetItem.SData"):
        p = _server_file(name)
        if p:
            data = os.path.dirname(p)
            break
    return serverlogs.find_dirs(data, [own] if own else None)


class ServerLogs:
    def __init__(self, app):
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("lgv_title"))
        w.geometry("1240x700")
        tk.Label(w, text=tr("lgv_hint"), fg="#555", anchor="w", justify="left", wraplength=1200).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Button(top, text=tr("lgv_folder"), command=self.pick_dir).pack(side="left")
        tk.Label(top, text=tr("tl_search_btn")).pack(side="left", padx=(12, 2))
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=28)
        e.pack(side="left")
        e.bind("<Return>", lambda _e: self.show())
        self.only = tk.StringVar(value="errors")
        for val, key in (("errors", "lgv_only_err"), ("warn", "lgv_err_warn"), ("all", "lgv_all")):
            tk.Radiobutton(top, text=tr(key), variable=self.only, value=val, command=self.show).pack(side="left",
                                                                                                padx=4)
        tk.Button(top, text=tr("gm_refresh"), command=self.load).pack(side="left", padx=8)
        self.dirs_lbl = tk.Label(top, text="", fg="#555", anchor="w")
        self.dirs_lbl.pack(side="left", padx=8)
        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=10, pady=6)
        lf = tk.Frame(pan)
        pan.add(lf, weight=1)
        self.ft = ttk.Treeview(lf, columns=("prog", "when", "size"), show="tree headings", selectmode="browse")
        self.ft.heading("#0", text=tr("lgv_file"), anchor="w")
        self.ft.column("#0", width=230)
        for c, txt, wd in (("prog", tr("lgv_prog"), 90), ("when", tr("gfh_when"), 135), ("size", "KB", 50)):
            self.ft.heading(c, text=txt, anchor="w")
            self.ft.column(c, width=wd, stretch=False)
        self.ft.pack(fill="both", expand=True)
        self.ft.bind("<<TreeviewSelect>>", lambda _e: self.open_file())
        rf = tk.Frame(pan)
        pan.add(rf, weight=3)
        self.txt = tk.Text(rf, wrap="none", font=("Consolas", 9))
        self.txt.tag_configure("error", foreground="#b01818")
        self.txt.tag_configure("warn", foreground="#a06000")
        self.txt.tag_configure("sel_line", background="#fff2b3")
        ys = ttk.Scrollbar(rf, orient="vertical", command=self.txt.yview)
        xs = ttk.Scrollbar(rf, orient="horizontal", command=self.txt.xview)
        self.txt.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.txt.pack(fill="both", expand=True)
        self.txt.bind("<ButtonRelease-1>", self.explain)
        self.exp = tk.Label(w, text="", anchor="w", justify="left", wraplength=1200, fg="#333", bg="#f4f4ee")
        self.exp.pack(fill="x", padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.status = tk.Label(bar, text="", fg="#555", anchor="w")
        self.status.pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.lines, self.flist, self.shown = [], [], []
        self.load()

    def pick_dir(self):
        from . import prefs
        d = filedialog.askdirectory(parent=self.w, title=tr("lgv_folder"))
        if d:
            prefs.put("server_log_dir", d)
            self.load()

    def load(self):
        self.dirs = log_dirs()
        self.dirs_lbl.config(text=" · ".join(self.dirs) if self.dirs else tr("lgv_no_dir"))
        self.flist = serverlogs.files(self.dirs) if self.dirs else []
        self.ft.delete(*self.ft.get_children())
        import time
        for i, (p, prog, size, mt) in enumerate(self.flist):
            self.ft.insert("", "end", iid=str(i), text=os.path.basename(p),
                           values=(prog, time.strftime("%Y-%m-%d %H:%M", time.localtime(mt)), max(1, size // 1024)))
        if self.flist:
            self.ft.selection_set("0")
        else:
            self.txt.delete("1.0", "end")
            self.status.config(text=tr("lgv_none"))

    def open_file(self):
        sel = self.ft.selection()
        if not sel:
            return
        p = self.flist[int(sel[0])][0]
        self.status.config(text=tr("loading"))

        def work():
            try:
                lines = serverlogs.read_tail(p)
                res = [(ln,) + serverlogs.classify(ln) for ln in lines]
                err = None
            except OSError as e:
                res, err = [], str(e)
            post(lambda: self._loaded(res, err))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def _loaded(self, res, err):
        if err:
            self.status.config(text=err, fg="#b01818")
            return
        self.lines = res
        self.show()

    def show(self):
        q = self.q.get().strip().lower()
        mode = self.only.get()
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.shown = []
        n_err = sum(1 for _l, lv, _k in self.lines if lv == "error")
        for ln, lv, key in self.lines:
            if mode == "errors" and lv != "error":
                continue
            if mode == "warn" and lv is None:
                continue
            if q and q not in ln.lower():
                continue
            self.shown.append((ln, lv, key))
            self.txt.insert("end", ln + "\n", (lv,) if lv else ())
        self.txt.config(state="disabled")
        self.txt.see("end")
        self.status.config(text=tr("lgv_count", len(self.lines), n_err, len(self.shown)), fg="#555")
        self.exp.config(text=tr("lgv_click"))

    def explain(self, e):
        idx = int(self.txt.index("@%d,%d" % (e.x, e.y)).split(".")[0]) - 1
        if not 0 <= idx < len(self.shown):
            return
        self.txt.tag_remove("sel_line", "1.0", "end")
        self.txt.tag_add("sel_line", "%d.0" % (idx + 1), "%d.end" % (idx + 1))
        ln, lv, key = self.shown[idx]
        if key:
            self.exp.config(text=tr(key), fg="#333")
        elif lv == "error":
            self.exp.config(text=tr("lgx_unknown"), fg="#333")
        else:
            self.exp.config(text="")
