# -*- coding: utf-8 -*-
"""Ver y buscar el chat guardado en la base (PS_ChatLog.dbo.ChatLog) antes de limpiarlo: por texto, personaje,
mapa, tipo y fechas; lo mas nuevo primero; exportar a .csv. Solo lee."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg

TYPES = {1: "normal", 2: "whisper", 3: "guild", 4: "party", 5: "trade", 6: "shout", 7: "zone"}


class ChatView:
    LIMIT = 2000

    def __init__(self, root, db):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("cht_title"))
        w.geometry("1100x640")
        tk.Label(w, text=tr("cht_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.Frame(w)
        f.pack(fill="x", padx=10)
        self.v = {k: tk.StringVar() for k in ("text", "char", "map", "type", "since", "until")}
        for i, (k, key, wd) in enumerate((("text", "cht_text", 22), ("char", "cht_char", 16), ("map", "we_map", 6),
                                          ("type", "cht_type", 6), ("since", "cht_since", 16),
                                          ("until", "cht_until", 16))):
            tk.Label(f, text=tr(key)).grid(row=0, column=i * 2, sticky="e", padx=(8 if i else 0, 2))
            e = tk.Entry(f, textvariable=self.v[k], width=wd)
            e.grid(row=0, column=i * 2 + 1, sticky="w")
            e.bind("<Return>", lambda _e: self.find())
        tk.Button(f, text=tr("tl_search_btn"), command=self.find).grid(row=0, column=12, padx=8)
        cols = ("t", "who", "type", "to", "map", "text")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=20)
        for c, txt, wd in (("t", tr("gfh_when"), 140), ("who", tr("cht_char"), 140), ("type", tr("cht_type"), 70),
                           ("to", tr("cht_to"), 120), ("map", tr("we_map"), 60), ("text", tr("cht_text"), 520)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "text")
        sb = ttk.Scrollbar(w, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        sb.pack(side="right", fill="y", padx=(0, 10))
        self.tv.pack(fill="both", expand=True, padx=(10, 0))
        tk.Button(bar, text=tr("cht_export"), command=self.export).pack(side="left")
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        self.find()

    def find(self):
        v = {k: x.get().strip() for k, x in self.v.items()}
        for k in ("map", "type"):
            if v[k] and not v[k].isdigit():
                self.status.config(text=tr("cht_bad_num"), fg="#b01818")
                return
        self.status.config(text=tr("loading"), fg="#555")
        _bg(self.w, lambda: self.gm.chat_search(v["text"], v["char"], v["map"] or None, v["since"] or None,
                                                v["until"] or None, v["type"] or None, self.LIMIT),
            self._found, lambda m: self.status.config(text=m, fg="#b01818"))

    def _found(self, rows):
        self.rows = rows
        self.tv.delete(*self.tv.get_children())
        for i, r in enumerate(rows):
            t = r[2]
            self.tv.insert("", "end", iid=str(i), values=(
                str(r[0])[:19], r[1] or "", "%s %s" % (t, TYPES.get(t, "")) if t is not None else "", r[3] or "",
                "" if r[4] is None else r[4], str(r[5] or "")))
        self.status.config(text=tr("cht_count", len(rows)) + ("  " + tr("cht_more", self.LIMIT)
                                                             if len(rows) >= self.LIMIT else ""), fg="#555")

    def export(self):
        if not self.rows:
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", initialfile="chat.csv",
                                         filetypes=[("CSV", "*.csv")])
        if not p:
            return
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:
            wr = csv.writer(fh, delimiter=";")
            wr.writerow(["ChatTime", "CharName", "ChatType", "TargetName", "MapID", "ChatData"])
            for r in self.rows:
                wr.writerow([str(r[0])[:19]] + ["" if x is None else x for x in r[1:]])
        self.status.config(text=tr("sd_saved_to", p), fg="#1a5e1a")
