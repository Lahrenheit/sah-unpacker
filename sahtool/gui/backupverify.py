# -*- coding: utf-8 -*-
"""Probar las copias de la base: que el .bak exista no quiere decir que sirva. Para la ultima copia completa de cada
base (segun msdb): RESTORE VERIFYONLY (lee el archivo entero y revisa la suma de control) y, si se pide, la restaura
como <base>_prueba, cuenta tablas y filas, y la borra. No toca las bases de verdad."""
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import dbfullbackup
from .tkqueue import ensure, post


class BackupVerify:
    def __init__(self, app):
        from .. import dbsession
        self.app = app
        if not dbsession.active():
            messagebox.showinfo(tr("bv_title"), tr("bv_need_db"), parent=app.root)
            return
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("bv_title"))
        w.geometry("1060x460")
        tk.Label(w, text=tr("bv_hint"), fg="#555", anchor="w", justify="left", wraplength=1020).pack(
            fill="x", padx=10, pady=(8, 4))
        cols = ("db", "file", "when", "ok", "tables", "rows")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=8)
        for c, txt, wd in (("db", tr("bv_db"), 110), ("file", tr("bv_file"), 420), ("when", tr("gfh_when"), 130),
                           ("ok", tr("bv_ok"), 200), ("tables", tr("bv_tables"), 70), ("rows", tr("bv_rows"), 90)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "file")
        self.tv.tag_configure("bad", foreground="#b01818")
        self.tv.tag_configure("good", foreground="#1a6e1a")
        self.tv.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.btn = tk.Button(bar, text=tr("bv_run"), font=("MS Sans Serif", 9, "bold"), command=self.run)
        self.btn.pack(side="left")
        self.restore = tk.BooleanVar(value=False)
        tk.Checkbutton(bar, text=tr("bv_restore"), variable=self.restore).pack(side="left", padx=10)
        self.status = tk.Label(bar, text="", fg="#555", anchor="w")
        self.status.pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        last = dbfullbackup.last_result()
        if last:
            self.status.config(text=tr("bv_last", last.get("date", "")))
        self.found = {}
        self.list_backups()

    def _bg(self, work, done):
        def run():
            try:
                res, err = work(), None
            except Exception as e:  # noqa
                res, err = None, "%s: %s" % (type(e).__name__, str(e).split("\n")[0][:300])
            post(lambda: done(res, err))
        ensure()
        threading.Thread(target=run, daemon=True).start()

    def list_backups(self):
        def done(res, err):
            if err:
                self.status.config(text=err, fg="#b01818")
                return
            self.found = res or {}
            self.tv.delete(*self.tv.get_children())
            for db in dbfullbackup.DBS:
                if db in self.found:
                    p, when = self.found[db]
                    self.tv.insert("", "end", iid=db, values=(db, p, str(when)[:16], "", "", ""))
            if not self.found:
                self.status.config(text=tr("bv_none"), fg="#b01818")
        self._bg(dbfullbackup.latest_backups, done)

    def run(self):
        if not self.found:
            return
        restore = self.restore.get()
        if restore and not messagebox.askyesno(self.w.title(), tr("bv_restore_q"), parent=self.w):
            return
        self.btn.config(state="disabled")
        items = [(db, self.found[db][0], str(self.found[db][1])[:16]) for db in dbfullbackup.DBS if db in self.found]

        def work():
            out = []
            for db, p, when in items:
                post(lambda db=db: self.status.config(text=tr("bv_doing", db), fg="#555"))
                ok, msg = dbfullbackup.verify(p)
                r = {"db": db, "file": p, "when": when, "ok": ok, "msg": msg, "tables": "", "rows": ""}
                if ok and restore:
                    ok2, t, n, m2 = dbfullbackup.test_restore(db, p)
                    r.update(ok=ok2, tables=t, rows=n, msg=m2 or msg)
                out.append(r)
                post(lambda r=r: self._row(r))
            dbfullbackup.save_result(out)
            return out

        def done(res, err):
            self.btn.config(state="normal")
            if err:
                self.status.config(text=err, fg="#b01818")
                return
            bad = [r for r in res if not r["ok"]]
            self.status.config(text=tr("bv_done", len(res), len(bad)), fg="#b01818" if bad else "#1a6e1a")
        self._bg(work, done)

    def _row(self, r):
        if not self.tv.exists(r["db"]):
            return
        txt = tr("bv_good") if r["ok"] else tr("bv_bad", r["msg"])
        if r["ok"] and r["msg"]:
            txt += " (%s)" % r["msg"]
        self.tv.item(r["db"], values=(r["db"], r["file"], r["when"], txt, r["tables"], r["rows"]),
                     tags=("good",) if r["ok"] else ("bad",))
