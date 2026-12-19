# -*- coding: utf-8 -*-
"""Ventana "Comparar cliente con servidor": Item / Monster / Cash del data.sah contra PS_GameDefs."""
import csv
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ..i18n import tr
from .. import syncdiff, gmdb
from ..clientcheck import load_docs
from .tkqueue import ensure, post


class SyncDialog:
    def __init__(self, app, db):
        self.app, self.gm = app, gmdb.Gm(db)
        self.docs = {}            # kind -> (ruta, doc)
        self.items = []           # [(kind, Change|None, valores)]
        self.results = {}
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("sy_title"))
        w.geometry("1200x680")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        self.kv = {}
        for k in syncdiff.KINDS:
            self.kv[k] = tk.BooleanVar(value=True)
            tk.Checkbutton(top, text=k, variable=self.kv[k]).pack(side="left")
        self.names = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=tr("sy_names"), variable=self.names).pack(side="left", padx=(12, 0))
        tk.Button(top, text=tr("sy_run"), font=("MS Sans Serif", 9, "bold"), command=self.run).pack(side="left",
                                                                                                padx=10)
        tk.Label(top, text=tr("search")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q, width=20).pack(side="left", padx=4)
        self.status = tk.Label(w, text=tr("sy_hint"), anchor="w", justify="left", fg="#555", wraplength=1150)
        self.status.pack(fill="x", padx=8)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8, pady=4)
        cols = ((tr("sy_col_table"), 90), (tr("sy_col_key"), 110), (tr("tl_col_name"), 230), (tr("sy_col_field"), 150),
                (tr("sy_col_client"), 180), (tr("sy_col_server"), 180))
        t = self.t = ttk.Treeview(fr, columns=[str(i) for i in range(len(cols))], show="headings")
        for i, (c, wd) in enumerate(cols):
            t.heading(str(i), text=c, anchor="w")
            t.column(str(i), width=wd, anchor="w", stretch=i == len(cols) - 1)
        sb = ttk.Scrollbar(fr, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        t.tag_configure("only", foreground="#8a5a00")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=8)
        tk.Button(bar, text=tr("sy_to_client"), command=self.to_client).pack(side="left")
        tk.Button(bar, text=tr("sy_to_server"), command=self.to_server).pack(side="left", padx=6)
        tk.Button(bar, text=tr("sy_save_sql"), command=self.save_sql).pack(side="left")
        tk.Button(bar, text=tr("sd_export_csv"), command=self.export).pack(side="left", padx=6)
        self.count = tk.Label(bar, text="")
        self.count.pack(side="right")

    def say(self, text, err=False):
        self.status.config(text=text, fg="#b22" if err else "#1a5e1a")

    # ------------------------------------------------------------ comparar
    def run(self):
        s = self.app.st.get("s")
        if s is None:
            messagebox.showinfo(tr("sy_title"), tr("sy_need_sah"), parent=self.w)
            return
        kinds = [k for k in syncdiff.KINDS if self.kv[k].get()]
        names = self.names.get()
        self.say(tr("loading"))
        self.w.config(cursor="watch")

        def work():
            try:
                docs = {}
                for p, d in load_docs(s, cache=False):      # se cambian (Traer al cliente)
                    if d.kind in kinds and d.kind not in docs:
                        docs[d.kind] = (p, d)
                res = {}
                for k in kinds:
                    if k not in docs:
                        continue
                    cols, rows = self.gm.table(syncdiff.TABLE[k])
                    res[k] = syncdiff.compare(docs[k][1], cols, rows, names)
                out = (docs, res, None)
            except Exception as e:  # noqa
                out = (None, None, "%s: %s" % (type(e).__name__, e))
            post(lambda: self._done(*out))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def _done(self, docs, res, err):
        self.w.config(cursor="")
        if err:
            self.say(err, True)
            return
        self.docs, self.results = docs, res
        items = []
        for k, r in res.items():
            mobs = syncdiff.mob_index(docs[k][1]) if k == "Monster" else {}
            for c in r.changes:
                items.append((k, c, (k, mobs.get(id(c.row), _key(c)), c.name, c.label, c.old, c.new)))
            for key in r.only_server:
                items.append((k, None, (k, _fmt(key), "", "—", "", tr("sy_only_server"))))
            for key, name in r.only_client:
                items.append((k, None, (k, _fmt(key), name, "—", tr("sy_only_client"), "")))
        self.items = items
        self.fill()
        parts = ["%s: %d / %d / %d" % (k, len(r.changes), len(r.only_client), len(r.only_server))
                 for k, r in res.items()]
        self.say(tr("sy_summary", "  ·  ".join(parts)) if items else tr("sy_equal"))

    def fill(self):
        q = self.q.get().strip().lower()
        self.t.delete(*self.t.get_children())
        n = 0
        for i, (k, c, vals) in enumerate(self.items):
            if q and not any(q in str(v).lower() for v in vals):
                continue
            if n < 20000:
                self.t.insert("", "end", iid=str(i), values=[str(v) for v in vals], tags=() if c else ("only",))
            n += 1
        self.count.config(text=str(n))

    def _chosen(self):
        sel = [self.items[int(i)] for i in self.t.selection()]
        if not sel:
            sel = [self.items[int(i)] for i in self.t.get_children()]
        return [(k, c) for k, c, _v in sel if c is not None]

    # ------------------------------------------------------------ acciones
    def to_client(self):
        ch = self._chosen()
        if not ch:
            return
        kinds = sorted({k for k, _c in ch})
        if not messagebox.askyesno(tr("sy_title"), tr("sy_ask_client", len(ch), ", ".join(kinds)), parent=self.w):
            return
        from .tools import _entry_of
        from .sdata_editor import save_many_into_sah
        s = self.app.st["s"]
        out = []
        for k in kinds:
            syncdiff.fix_client([c for kk, c in ch if kk == k])
            path, doc = self.docs[k]
            e = _entry_of(s, path)
            if e is not None:
                out.append((e, doc.to_bytes()))
        if out:
            save_many_into_sah(self.app, out, tr("sy_title"))
            self.items = [it for it in self.items if (it[0], it[1]) not in set(ch)]
            self.fill()
            self.say(tr("sy_client_done", len(ch)))

    def _plan(self, ch):
        plan = []
        self.cut = []
        for k in sorted({k for k, _c in ch}):
            cs = [c for kk, c in ch if kk == k]
            mobs = syncdiff.mob_index(self.docs[k][1]) if k == "Monster" else None
            plan += syncdiff.server_plan(k, cs, self.gm, mobs, self.cut)
        return plan

    def _cut_note(self):
        cut = getattr(self, "cut", [])
        if not cut:
            return ""
        lines = ["%s: «%s» (%d > %d)" % (c, v, len(v), m) for c, v, m in cut[:8]]
        return "\n" + tr("sy_cut", len(cut)) + "\n" + "\n".join(lines) + ("\n..." if len(cut) > 8 else "")

    def to_server(self):
        ch = self._chosen()
        plan = self._plan(ch)
        if not plan:
            return
        from .gmpanel import confirm_plan, run_gm

        def ok():
            run_gm(self.w, self.gm, plan, tr("sy_title"),
                   lambda n: self.say(tr("gm_done", n)), lambda m: self.say(m, True))
        confirm_plan(self.w, tr("sy_title"), plan, ok, tr("sy_server_note") + self._cut_note())

    def save_sql(self):
        plan = self._plan(self._chosen())
        if not plan:
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".sql", filetypes=[("SQL", "*.sql")],
                                         initialfile="cliente_a_servidor.sql")
        if p:
            with open(p, "w", encoding="utf-8-sig") as fh:
                fh.write(syncdiff.sql_text(plan))
            self.say(tr("sy_saved", p))

    def export(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not p:
            return
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow([self.t.heading(str(i))["text"] for i in range(6)])
            wr.writerows(v for _k, _c, v in self.items)


def _fmt(key):
    return "/".join(map(str, key)) if isinstance(key, tuple) else str(key)


def _key(c):
    r = c.row
    if "ItemType" in r:
        return "%s/%s" % (r.get("ItemType"), r.get("ItemTypeId"))
    if "ProductCode" in r:
        from ..sdata.schema import show
        return show(r["ProductCode"]).strip()
    return ""


def open_sync(app):
    if not app.need_sah(tr("sy_title")):
        return
    from .dbbrowser import DbBrowser
    DbBrowser(app.root, then=lambda db: SyncDialog(app, db))
