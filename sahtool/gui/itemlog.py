# -*- coding: utf-8 -*-
"""Historial de un item en el juego: por que manos paso, segun PS_GameLog.dbo.ActionLog (drops, compras, ventas,
intercambios, borrados...). Se busca por ItemUID (Value1: ese item puntual) o por ItemID (Value2: todos los de ese
tipo). Cada tipo de accion (ActionType) se puede nombrar en «Nombres de las acciones», con un ejemplo de lo que
guarda cada columna. Solo lee."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg


def action_name(t):
    from . import prefs
    own = prefs.get("action_names", {}) or {}
    if str(t) in own and own[str(t)]:
        return own[str(t)]
    key = gmdb.ACTION_NAMES.get(int(t)) if str(t).lstrip("-").isdigit() else None
    return tr(key) if key else tr("act_n", t)


def detail(vals, row):
    """'V1=..., V2=... · textos' sin los ceros ni vacios."""
    parts = []
    for name, v in zip(vals, row):
        if v in (None, "", 0):
            continue
        sv = str(v).strip()
        if not sv or sv == "0":
            continue
        parts.append("%s=%s" % (name.replace("Value", "V").replace("Text", "T"), sv))
    return "  ".join(parts)


class ItemHistory:
    def __init__(self, root, db, uid=None, item_id=None):
        self.db = db
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("ih_title"))
        w.geometry("1180x620")
        tk.Label(w, text=tr("ih_hint"), fg="#555", anchor="w", justify="left", wraplength=1140).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        self.v = {k: tk.StringVar() for k in ("uid", "item", "char", "since", "until")}
        if uid:
            self.v["uid"].set(str(uid))
        if item_id:
            self.v["item"].set(str(item_id))
        for i, (k, lab, wd) in enumerate((("uid", "ItemUID", 18), ("item", "ItemID", 10),
                                         ("char", tr("dp_owner"), 14), ("since", tr("cht_since"), 11),
                                         ("until", tr("cht_until"), 11))):
            tk.Label(top, text=lab).grid(row=0, column=i * 2, sticky="w", padx=(0 if i == 0 else 8, 2))
            tk.Entry(top, textvariable=self.v[k], width=wd).grid(row=0, column=i * 2 + 1, sticky="w")
        tk.Button(top, text=tr("ih_by_name"), command=self.by_name).grid(row=0, column=10, padx=8)
        tk.Button(top, text=tr("ih_find"), font=("MS Sans Serif", 9, "bold"), command=self.find).grid(
            row=0, column=11)
        cols = ("t", "act", "char", "acc", "map", "det")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=18)
        for c, txt, wd in (("t", tr("gfh_when"), 150), ("act", tr("ih_action"), 190), ("char", tr("dp_owner"), 140),
                           ("acc", tr("gm_accounts"), 110), ("map", tr("ih_map"), 50),
                           ("det", tr("tl_col_detail"), 500)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "det")
        self.tv.tag_configure("hand", font=("Segoe UI", 9, "bold"))
        sb = ttk.Scrollbar(w, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        sb.pack(side="right", fill="y", padx=(0, 10))
        self.tv.pack(fill="both", expand=True, padx=(10, 0))
        tk.Button(bar, text=tr("ih_names"), command=lambda: ActionNames(self.w, self.db, self.find)).pack(
            side="left")
        tk.Button(bar, text=tr("cht_export"), command=self.export).pack(side="left", padx=6)
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows, self.vals = [], []
        if uid or item_id:
            self.find()

    def by_name(self):
        """Buscar el ItemID por nombre en PS_GameDefs.dbo.Items."""
        from tkinter import simpledialog
        name = simpledialog.askstring(tr("ih_by_name"), tr("tl_col_name") + ":", parent=self.w)
        if not name:
            return

        def work():
            self.gm.need(gmdb.ITEMS, "ItemID", "ItemName")
            return self.gm.q("SELECT TOP (60) [ItemID], [ItemName] FROM %s WHERE [ItemName] LIKE ? ORDER BY 1" %
                             gmdb.T(gmdb.ITEMS), "%" + name.strip() + "%")[1]

        def got(rows):
            if not rows:
                self.status.config(text=tr("ih_no_item"), fg="#b01818")
                return
            d = tk.Toplevel(self.w)
            d.title(tr("ih_by_name"))
            lb = tk.Listbox(d, width=60, height=min(20, len(rows)))
            for iid, nm in rows:
                lb.insert("end", "%s · %s" % (iid, str(nm or "").strip()))
            lb.pack(padx=8, pady=8)

            def pick(_e=None):
                s = lb.curselection()
                if s:
                    self.v["item"].set(str(rows[s[0]][0]))
                    self.v["uid"].set("")
                    d.destroy()
                    self.find()
            lb.bind("<Double-1>", pick)
            tk.Button(d, text="OK", width=10, command=pick).pack(pady=(0, 8))
        _bg(self.w, work, got, lambda m: self.status.config(text=m, fg="#b01818"))

    def find(self):
        uid, item = self.v["uid"].get().strip(), self.v["item"].get().strip()
        if not uid and not item:
            messagebox.showinfo(self.w.title(), tr("ih_need"), parent=self.w)
            return
        try:
            uid_v = int(uid) if uid else None
            item_v = int(item) if item else None
        except ValueError:
            messagebox.showinfo(self.w.title(), tr("ih_need"), parent=self.w)
            return
        self.status.config(text=tr("loading"), fg="#555")
        args = dict(uid=uid_v, item_id=item_v, char=self.v["char"].get().strip(),
                    since=self.v["since"].get().strip() or None, until=self.v["until"].get().strip() or None)
        _bg(self.w, lambda: self.gm.item_history(**args), self._loaded,
            lambda m: self.status.config(text=m, fg="#b01818"))

    def _loaded(self, res):
        self.vals, self.rows = res
        self.tv.delete(*self.tv.get_children())
        last = None
        hands = 0
        for i, r in enumerate(self.rows):
            who = str(r[2] or "").strip()
            tags = ()
            if who != last:
                tags = ("hand",)
                hands += 1
                last = who
            self.tv.insert("", "end", iid=str(i), tags=tags,
                           values=(str(r[0])[:19], "%s · %s" % (r[1], action_name(r[1])), who,
                                   str(r[3] or "").strip(), r[4] if r[4] is not None else "",
                                   detail(self.vals, r[5:])))
        self.status.config(text=tr("ih_count", len(self.rows), hands) if self.rows else tr("ih_none"),
                           fg="#555" if self.rows else "#b01818")

    def export(self):
        if not self.rows:
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", initialfile="historial_item.csv",
                                         filetypes=[("CSV", "*.csv")])
        if p:
            with open(p, "w", encoding="utf-8-sig", newline="") as fh:
                wr = csv.writer(fh, delimiter=";")
                wr.writerow(["ActionTime", "ActionType", "Action", "CharName", "UserID", "MapID"] + self.vals)
                for r in self.rows:
                    wr.writerow([r[0], r[1], action_name(r[1])] + list(r[2:]))


class ActionNames:
    """Los tipos de accion de la ultima semana con cuantas veces aparecen y un ejemplo de cada columna; doble clic
    para ponerle nombre (queda en la configuracion)."""

    def __init__(self, parent, db, then=None):
        self.gm = gmdb.Gm(db)
        self.then = then
        w = self.w = tk.Toplevel(parent)
        w.title(tr("ih_names"))
        w.geometry("1000x480")
        tk.Label(w, text=tr("ih_names_hint"), fg="#555", anchor="w", justify="left", wraplength=960).pack(
            fill="x", padx=10, pady=(8, 4))
        cols = ("t", "n", "name", "ex")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=15)
        for c, txt, wd in (("t", "ActionType", 80), ("n", tr("ih_times"), 80), ("name", tr("tl_col_name"), 220),
                           ("ex", tr("ih_example"), 600)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "ex")
        self.tv.pack(fill="both", expand=True, padx=10)
        self.tv.bind("<Double-1>", lambda _e: self.rename())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.status = tk.Label(bar, text=tr("loading"), anchor="w", fg="#555")
        self.status.pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        _bg(w, lambda: self.gm.action_types(7), self._loaded, lambda m: self.status.config(text=m, fg="#b01818"))

    def _loaded(self, rows):
        self.rows = rows
        self.fill()
        self.status.config(text=tr("ih_types", len(rows)), fg="#555")

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, (t, n, ex) in enumerate(self.rows):
            self.tv.insert("", "end", iid=str(i), values=(t, n, action_name(t), detail(list(ex), list(ex.values()))))

    def rename(self):
        from tkinter import simpledialog
        from . import prefs
        sel = self.tv.selection()
        if not sel:
            return
        t = self.rows[int(sel[0])][0]
        new = simpledialog.askstring(tr("ih_names"), tr("ih_rename", t), initialvalue=action_name(t), parent=self.w)
        if new is None:
            return
        own = dict(prefs.get("action_names", {}) or {})
        own[str(t)] = new.strip()
        prefs.put("action_names", own)
        self.fill()
        if self.then:
            try:
                self.then()
            except tk.TclError:
                pass
