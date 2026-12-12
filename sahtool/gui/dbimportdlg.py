# -*- coding: utf-8 -*-
"""Ventana "Importar de la base": trae Items / Mobs / Skills / ProductList de PS_GameDefs (o de un CSV exportado
desde la ventana Base de datos) al SData abierto en el editor. Muestra cada cambio antes de aplicarlo."""
import csv
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata import dbimport, sql
from .dbbrowser import CFG, _cfg
from .tkqueue import ensure, post


class DbImportDialog:
    def __init__(self, editor):
        self.ed = editor
        self.kind = editor.doc.kind
        self.data = None                  # (cols, rows)
        self.plan = None
        w = self.w = tk.Toplevel(editor.w)
        w.title(tr("di_title", self.kind, dbimport.TABLES[self.kind]))
        w.transient(editor.w)
        w.geometry("940x620")
        cfg = _cfg()
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=(8, 2))
        self.v = {k: tk.StringVar(value=cfg.get(k, dv)) for k, dv in
                  (("server", "127.0.0.1"), ("user", "sa"), ("driver", ""))}
        self.v["password"] = tk.StringVar()
        self.trusted = tk.BooleanVar(value=cfg.get("trusted", False))
        for k, lab, wd in (("server", "sq_server", 20), ("user", "sq_user", 10), ("password", "sq_pass", 12)):
            tk.Label(top, text=tr(lab)).pack(side="left")
            e = tk.Entry(top, textvariable=self.v[k], width=wd, show="*" if k == "password" else "")
            e.pack(side="left", padx=(2, 8))
            if k == "password":
                e.bind("<Return>", lambda _e: self.read_db())
        drv = sql.drivers() or []
        if not self.v["driver"].get():
            self.v["driver"].set(drv[-1] if drv else "SQL Server")
        ttk.Combobox(top, textvariable=self.v["driver"], values=drv or ["SQL Server"], width=26).pack(side="left")
        tk.Checkbutton(top, text=tr("sq_trusted"), variable=self.trusted).pack(side="left", padx=4)
        from . import dblogin
        dblogin.prefill(self.v, self.trusted)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=4)
        self.b_read = tk.Button(bar, text=tr("di_read"), font=("MS Sans Serif", 9, "bold"), command=self.read_db)
        self.b_read.pack(side="left")
        tk.Button(bar, text=tr("di_csv"), command=self.read_csv).pack(side="left", padx=6)
        self.names = tk.BooleanVar(value=False)
        tk.Checkbutton(bar, text=tr("di_names"), variable=self.names, command=self.replan).pack(side="left", padx=10)
        self.sum = tk.Label(w, text=tr("di_hint"), anchor="w", justify="left", fg="#555", wraplength=900)
        self.sum.pack(fill="x", padx=8)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8, pady=4)
        self.tv = ttk.Treeview(fr, columns=("n", "f", "o", "v"), show="headings")
        for c, key, wd in (("n", "di_row", 260), ("f", "di_field", 170), ("o", "di_old", 180), ("v", "di_new", 180)):
            self.tv.heading(c, text=tr(key), anchor="w")
            self.tv.column(c, width=wd, anchor="w")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(side="left", fill="both", expand=True)
        bot = tk.Frame(w)
        bot.pack(fill="x", padx=8, pady=8)
        tk.Button(bot, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        self.b_apply = tk.Button(bot, text=tr("di_apply"), font=("MS Sans Serif", 9, "bold"), state="disabled",
                                 command=self.apply)
        self.b_apply.pack(side="right", padx=6)

    # ------------------------------------------------------------ leer
    def fetch(self, args):
        """(columnas, filas) de la tabla del servidor."""
        if sql.drivers() is None:
            raise RuntimeError(tr("sq_no_pyodbc"))
        con = sql.connect(args[0], args[1], args[2], "PS_GameDefs", args[3], args[4])
        try:
            cur = con.cursor()
            cur.execute(dbimport.select_sql(self.kind))
            return [d[0] for d in cur.description], [tuple(r) for r in cur.fetchall()]
        finally:
            con.close()

    def read_db(self):
        try:
            with open(CFG, "w", encoding="utf-8") as fh:          # la contrasena no se guarda
                json.dump({"server": self.v["server"].get(), "user": self.v["user"].get(),
                           "driver": self.v["driver"].get(), "trusted": self.trusted.get()}, fh)
        except OSError:
            pass
        args = (self.v["server"].get().strip(), self.v["user"].get(), self.v["password"].get(),
                self.v["driver"].get(), self.trusted.get())
        self.b_read.config(state="disabled")
        self.sum.config(text=tr("db_connecting", args[0]), fg="#555")

        def work():
            try:
                res = self.fetch(args)
                from . import dblogin
                dblogin.remember(args)
                post(lambda: self.loaded(res))
            except Exception as e:  # noqa
                err = str(e)
                post(lambda: (self.sum.config(text=tr("db_err", err), fg="#b22"),
                                         self.b_read.config(state="normal")))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def read_csv(self):
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("CSV", "*.csv"), ("*", "*.*")])
        if not p:
            return
        try:
            with open(p, encoding="utf-8-sig", newline="") as fh:
                head = fh.read(4096)
                fh.seek(0)
                delim = ";" if head.count(";") >= head.count(",") else ","
                rd = csv.reader(fh, delimiter=delim)
                cols = next(rd)
                rows = [tuple(None if v in ("", "NULL") else v for v in r) for r in rd if r]
        except (OSError, StopIteration, csv.Error, UnicodeDecodeError) as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        self.loaded((cols, rows))

    def loaded(self, res):
        self.b_read.config(state="normal")
        self.data = res
        self.replan()

    def replan(self):
        if not self.data:
            return
        cols, rows = self.data
        try:
            self.plan = p = dbimport.plan(self.ed.doc, cols, rows, names=self.names.get())
        except Exception as e:  # noqa
            self.sum.config(text=tr("db_err", e), fg="#b22")
            return
        self.tv.delete(*self.tv.get_children())
        for i, c in enumerate(p.changes[:20000]):
            self.tv.insert("", "end", iid=str(i), values=(c.name, c.label, c.old, c.new))
        text = tr("di_sum", len(rows), p.matched, p.rows, len(p.changes), len(p.missing))
        if p.errors:
            text += "\n" + tr("di_errors", len(p.errors), "; ".join("%s %s=%s" % e[:3] for e in p.errors[:5]))
        if p.unmapped:
            text += "\n" + tr("di_unmapped", ", ".join(p.unmapped[:12]))
        self.sum.config(text=text, fg="#1a5e1a" if p.changes else "#555")
        self.b_apply.config(state="normal" if p.changes else "disabled")

    # ------------------------------------------------------------ aplicar
    def apply(self):
        if not self.plan or not self.plan.changes:
            return
        ed = self.ed
        snap = ed.snapshot() if hasattr(ed, "snapshot") else None
        done = self.plan.apply()
        if snap is not None and done:
            ed.push_doc(snap)
        for r in (r for _m, r in ed.doc.tables[0].rows if id(r) in done):
            ed.modified.add(id(r))
            ed.changed_ever.add(id(r))
        ed.fill_current()
        ed.update_status()
        messagebox.showinfo(self.w.title(), tr("di_done", len(self.plan.changes), len(done)), parent=ed.w)
        self.w.destroy()
