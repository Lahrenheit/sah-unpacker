# -*- coding: utf-8 -*-
"""Items duplicados: el mismo ItemUID en mas de un lugar (inventarios, bancos de las cuentas, depositos de gremio).
Es la senal tipica de un dupeo. Solo lee; doble clic abre el panel de GM en esa cuenta / personaje."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg


class Dupes:
    def __init__(self, root, db):
        self.db = db
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("dp_title"))
        w.geometry("1000x560")
        tk.Label(w, text=tr("dp_hint"), fg="#555", anchor="w", justify="left", wraplength=960).pack(
            fill="x", padx=10, pady=(8, 4))
        cols = ("uid", "item", "name", "where", "owner", "acc")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=18)
        for c, txt, wd in (("uid", "ItemUID", 150), ("item", "ItemID", 80), ("name", tr("tl_col_name"), 220),
                           ("where", tr("dp_where"), 110), ("owner", tr("dp_owner"), 180),
                           ("acc", tr("gm_accounts"), 160)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        self.tv.tag_configure("odd", background="#f1f4f8")
        self.tv.pack(fill="both", expand=True, padx=10)
        self.tv.bind("<Double-1>", lambda _e: self.open())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("gm_refresh"), command=self.load).pack(side="left")
        tk.Button(bar, text=tr("cht_export"), command=self.export).pack(side="left", padx=6)
        tk.Button(bar, text=tr("ih_title") + "...", command=self.history).pack(side="left")
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        self.load()

    def load(self):
        self.status.config(text=tr("loading"), fg="#555")
        _bg(self.w, self.gm.find_dupes, self._loaded, lambda m: self.status.config(text=m, fg="#b01818"))

    def _loaded(self, rows):
        self.rows = rows
        self.tv.delete(*self.tv.get_children())
        groups = 0
        last = None
        for i, r in enumerate(rows):
            if r[0] != last:
                groups += 1
                last = r[0]
            self.tv.insert("", "end", iid=str(i), tags=("odd",) if groups % 2 else (),
                           values=(r[0], r[1], str(r[2] or "").strip(), tr("dp_p_" + str(r[3])), r[4] or "",
                                   r[5] or ""))
        self.status.config(text=tr("dp_count", groups, len(rows)) if rows else tr("dp_none"),
                           fg="#b01818" if rows else "#1a5e1a")

    def open(self):
        sel = self.tv.selection()
        if not sel:
            return
        r = self.rows[int(sel[0])]
        from .gmpanel import GmPanel
        p = GmPanel(self.w, self.db)
        q = r[5] or (r[4] if r[3] == "char" else "")
        if q:
            p.q.set(str(q))
            p.find()

    def history(self):
        """De donde salio cada copia: el historial del ItemUID en el registro de acciones."""
        sel = self.tv.selection()
        if not sel:
            return
        r = self.rows[int(sel[0])]
        from .itemlog import ItemHistory
        ItemHistory(self.w, self.db, uid=r[0])

    def export(self):
        if not self.rows:
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", initialfile="duplicados.csv",
                                         filetypes=[("CSV", "*.csv")])
        if p:
            with open(p, "w", encoding="utf-8-sig", newline="") as fh:
                wr = csv.writer(fh, delimiter=";")
                wr.writerow(["ItemUID", "ItemID", "ItemName", "Lugar", "Duenio", "Cuenta"])
                for r in self.rows:
                    wr.writerow(["" if x is None else x for x in r])
            self.status.config(text=tr("sd_saved_to", p), fg="#1a5e1a")
