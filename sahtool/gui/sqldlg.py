# -*- coding: utf-8 -*-
"""Ventana "Generar SQL": arma las consultas para PS_GameDefs desde el SData abierto en el editor,
las guarda en un .sql, las copia o las ejecuta en el SQL Server (pyodbc, opcional)."""
import os
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata import sql
from ..errlog import cfg_path as _cfg_path
from .tkqueue import ensure, post

_CFG = _cfg_path(".sah_tool_sql.json")


def _cfg():
    try:
        with open(_CFG, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa
        return {}


class SqlDialog:
    def __init__(self, editor):
        self.ed = editor
        doc = editor.doc
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s - %s" % (tr("sq_title"), doc.name))
        w.transient(editor.w)
        w.geometry("860x600")
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(top, text=tr("sq_rows"), font=("MS Sans Serif", 9, "bold")).grid(row=0, column=0, sticky="w")
        self.which = tk.StringVar(value="changed" if editor.changed_ever else "selected")
        t = doc.tables[0]
        n_sel = len(editor.selected_rows())
        for i, (val, key, n) in enumerate((("changed", "sq_changed", len(self._changed())),
                                           ("selected", "sq_selected", n_sel),
                                           ("all", "sq_all", len(t.rows)))):
            tk.Radiobutton(top, text=tr(key, n), variable=self.which, value=val,
                           command=self.refresh).grid(row=0, column=i + 1, sticky="w", padx=6)
        tk.Label(top, text=tr("sq_mode"), font=("MS Sans Serif", 9, "bold")).grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.mode = tk.StringVar(value="upsert")
        tk.Radiobutton(top, text=tr("sq_upsert"), variable=self.mode, value="upsert",
                       command=self.refresh).grid(row=1, column=1, columnspan=2, sticky="w", padx=6, pady=(6, 0))
        tk.Radiobutton(top, text=tr("sq_replace"), variable=self.mode, value="replace",
                       command=self.refresh).grid(row=1, column=3, sticky="w", padx=6, pady=(6, 0))
        self.text = tk.Text(w, wrap="none", font=("Courier New", 9))
        ys = ttk.Scrollbar(w, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=ys.set)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sq_save"), command=self.save, font=("MS Sans Serif", 9, "bold")).pack(side="left")
        tk.Button(bar, text=tr("sq_copy"), command=self.copy).pack(side="left", padx=6)
        tk.Button(bar, text=tr("sq_exec"), command=self.exec_dialog).pack(side="left", padx=(18, 0))
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.info = tk.Label(w, anchor="w", fg="#555", justify="left", wraplength=820)
        self.info.pack(side="bottom", fill="x", padx=10)
        ys.pack(side="right", fill="y", padx=(0, 10))
        self.text.pack(fill="both", expand=True, padx=(10, 0))
        self.script = ""
        self.refresh()

    def _changed(self):
        t = self.ed.doc.tables[0]
        return [(m, r) for m, r in t.rows if id(r) in self.ed.changed_ever]

    def rows(self):
        t = self.ed.doc.tables[0]
        w = self.which.get()
        if w == "changed":
            return self._changed()
        if w == "selected":
            return self.ed.selected_rows()
        return t.rows

    def refresh(self):
        rows = self.rows()
        if self.mode.get() == "replace" and self.which.get() != "all":
            self.which.set("all")
            rows = self.rows()
        self.script = sql.generate(self.ed.doc, rows, self.mode.get())
        self.text.delete("1.0", "end")
        shown = self.script if len(self.script) < 400_000 else self.script[:400_000] + "\n-- ... (" + tr("sq_trunc") + ")"
        self.text.insert("1.0", shown)
        warn = tr("sq_warn_replace") if self.mode.get() == "replace" else tr("sq_hint")
        self.info.config(text=tr("sq_count", len(rows), len(self.script) // 1024) + "\n" + warn)

    def save(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".sql",
                                         initialfile="%s.sql" % os.path.splitext(self.ed.doc.name)[0],
                                         filetypes=[("SQL", "*.sql")])
        if p:
            with open(p, "w", encoding="utf-8-sig", newline="\r\n") as fh:
                fh.write(self.script)
            messagebox.showinfo(tr("sq_title"), tr("sd_saved_to", p), parent=self.w)

    def copy(self):
        self.w.clipboard_clear()
        self.w.clipboard_append(self.script)
        self.info.config(text=tr("sq_copied"))

    # --- ejecutar en el SQL Server
    def exec_dialog(self):
        drv = sql.drivers()
        if drv is None:
            messagebox.showinfo(tr("sq_title"), tr("sq_no_pyodbc"), parent=self.w)
            return
        cfg = _cfg()
        d = tk.Toplevel(self.w)
        d.title(tr("sq_exec"))
        d.transient(self.w)
        v = {k: tk.StringVar(value=cfg.get(k, dv)) for k, dv in
             (("server", "127.0.0.1"), ("user", "sa"), ("driver", (drv or ["SQL Server"])[-1]))}
        v["password"] = tk.StringVar()
        trusted = tk.BooleanVar(value=cfg.get("trusted", False))
        for i, (k, lab) in enumerate((("server", "sq_server"), ("user", "sq_user"), ("password", "sq_pass"))):
            tk.Label(d, text=tr(lab)).grid(row=i, column=0, sticky="w", padx=10, pady=4)
            tk.Entry(d, textvariable=v[k], width=34, show="*" if k == "password" else "").grid(row=i, column=1, padx=10)
        tk.Label(d, text="Driver ODBC:").grid(row=3, column=0, sticky="w", padx=10)
        ttk.Combobox(d, textvariable=v["driver"], values=drv or ["SQL Server"], width=32).grid(row=3, column=1, padx=10)
        tk.Checkbutton(d, text=tr("sq_trusted"), variable=trusted).grid(row=4, column=1, sticky="w", padx=10)
        from . import dblogin
        dblogin.prefill(v, trusted)
        status = tk.Label(d, text=tr("sq_exec_hint"), fg="#555", wraplength=380, justify="left")
        status.grid(row=6, column=0, columnspan=2, padx=10, pady=6, sticky="w")

        def run():
            try:
                with open(_CFG, "w", encoding="utf-8") as fh:
                    json.dump({"server": v["server"].get(), "user": v["user"].get(),
                               "driver": v["driver"].get(), "trusted": trusted.get()}, fh)
            except OSError:
                pass
            if not messagebox.askyesno(tr("sq_exec"), tr("sq_exec_confirm", v["server"].get()), parent=d):
                return
            backup = self.mode.get() == "replace" and messagebox.askyesno(tr("bk_title"), tr("bk_before"),
                                                                           parent=d)
            status.config(text=tr("loading"), fg="#555")
            script = self.script
            # los valores se leen aca (hilo de la ventana): desde el hilo de fondo no se puede tocar Tk
            srv, usr, pwd, drv, tru = (v["server"].get(), v["user"].get(), v["password"].get(), v["driver"].get(),
                                       trusted.get())

            def work():
                try:
                    pre = ""
                    if backup:
                        from .. import gmdb
                        from .dbbrowser import Db
                        con = sql.connect(srv, usr, pwd, "master", drv, tru)
                        try:
                            g = gmdb.Gm(Db(con))
                            folder = g.backup_dir()
                            if not folder:
                                raise ValueError(tr("bk_need_folder"))
                            pre = tr("bk_done") + " " + g.backup("PS_GameDefs", folder) + "\n"
                        finally:
                            con.close()
                    n = sql.execute(script, srv, usr, pwd, driver=drv, trusted=tru)
                    msg, col = pre + tr("sq_exec_ok", n), "#1a7a1a"
                    from . import dblogin
                    dblogin.remember((srv, usr, pwd, drv, tru))
                except Exception as e:  # noqa
                    from .. import errlog
                    errlog.exception("Ejecutar SQL en %s" % srv)
                    msg, col = tr("sq_exec_err", e) + "\n" + tr("log_see", errlog.path()), "#b22"
                post(lambda: status.config(text=msg, fg=col))
            ensure()
            threading.Thread(target=work, daemon=True).start()
        tk.Button(d, text=tr("sq_exec"), command=run, font=("MS Sans Serif", 9, "bold")).grid(row=5, column=1, sticky="e", padx=10, pady=8)
