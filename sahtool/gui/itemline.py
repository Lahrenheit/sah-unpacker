# -*- coding: utf-8 -*-
"""Crear una linea de items de una vez (Item.SData): se parte de las filas elegidas (por ejemplo las piezas de un
set para todas las clases) y se crea una copia de cada una con el siguiente ItemTypeId libre de su tipo, cambiando
el nombre (reemplazar texto, prefijo / sufijo), el nivel, los stats y el precio con un porcentaje, y opcionalmente
el color del nombre, el Model y el material de mejora. Despues se puede abrir el SQL para PS_GameDefs."""
import copy
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show, set_value
from .itemwizard import is_placeholder

STATS = ("Attack", "AttackAdd", "Def", "Resist", "Str", "Dex", "Rec", "Int", "Wis", "Luc", "Hp", "Mp", "Sp")


class ItemLine:
    def __init__(self, ed):
        self.ed = ed
        self.t = ed.doc.tables[0]
        i, t, tv = ed.current()
        sel = tv.selection()
        self.base = [t.rows[int(s)][1] for s in sel] if sel else []
        if not self.base:
            messagebox.showinfo(tr("il_title"), tr("il_pick"), parent=ed.w)
            return
        self.cols = {c[0]: c for c in self.t.cols}
        w = self.w = tk.Toplevel(ed.w)
        w.title("%s — %d" % (tr("il_title"), len(self.base)))
        w.transient(ed.w)
        w.geometry("760x620")
        tk.Label(w, text=tr("il_hint"), fg="#555", wraplength=730, justify="left").pack(fill="x", padx=10, pady=6)
        f = tk.LabelFrame(w, text=tr("il_changes"), padx=8, pady=6)
        f.pack(fill="x", padx=10)
        self.find, self.repl = tk.StringVar(), tk.StringVar()
        self.prefix, self.suffix = tk.StringVar(), tk.StringVar()
        self.lv, self.pct, self.price = tk.StringVar(value="0"), tk.StringVar(value="0"), tk.StringVar(value="0")
        self.model, self.color, self.enh = tk.StringVar(value="0"), tk.StringVar(value=""), tk.StringVar(value="")
        self.desc = tk.BooleanVar(value=True)
        rows = ((tr("il_find"), self.find, tr("il_repl"), self.repl),
                (tr("il_prefix"), self.prefix, tr("il_suffix"), self.suffix),
                (tr("il_level"), self.lv, tr("il_stats"), self.pct),
                (tr("il_price"), self.price, tr("il_model"), self.model),
                (tr("il_color"), self.color, tr("il_enh"), self.enh))
        for r, (a, va, b, vb) in enumerate(rows):
            tk.Label(f, text=a).grid(row=r, column=0, sticky="e", pady=2)
            tk.Entry(f, textvariable=va, width=22).grid(row=r, column=1, sticky="w", padx=4)
            tk.Label(f, text=b).grid(row=r, column=2, sticky="e", padx=(12, 0))
            tk.Entry(f, textvariable=vb, width=22).grid(row=r, column=3, sticky="w", padx=4)
        tk.Checkbutton(f, text=tr("il_desc"), variable=self.desc).grid(row=5, column=0, columnspan=4, sticky="w")
        self.and_sql = tk.BooleanVar(value=True)
        tk.Checkbutton(f, text=tr("iw_and_sql"), variable=self.and_sql).grid(row=6, column=0, columnspan=4,
                                                                              sticky="w")
        tk.Label(w, text=tr("il_preview"), anchor="w", font=("Segoe UI", 9, "bold")).pack(fill="x", padx=10,
                                                                                           pady=(8, 0))
        tv2 = self.pv = ttk.Treeview(w, columns=("t", "id", "old", "new", "lv", "at", "pr"), show="headings")
        for c, txt, wd in (("t", "Type", 45), ("id", "TypeId", 60), ("old", tr("il_from"), 180),
                           ("new", tr("il_to"), 180), ("lv", tr("qc_level"), 50), ("at", "Attack/Def", 90),
                           ("pr", "BuyPrice", 90)):
            tv2.heading(c, text=txt, anchor="w")
            tv2.column(c, width=wd, stretch=c in ("old", "new"))
        tv2.pack(fill="both", expand=True, padx=10)
        for v in (self.find, self.repl, self.prefix, self.suffix, self.lv, self.pct, self.price, self.model):
            v.trace_add("write", lambda *_: self.preview())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("il_create"), font=("MS Sans Serif", 9, "bold"), command=self.create).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.preview()

    # ------------------------------------------------------------
    def _num(self, var, default=0.0):
        s = var.get().strip().replace("%", "").replace(",", ".")
        if not s:
            return default
        return float(s)

    def _name(self, old):
        new = old
        if self.find.get():
            new = new.replace(self.find.get(), self.repl.get())
        return self.prefix.get() + new + self.suffix.get()

    def plan(self):
        """[(fila base, valores nuevos, (ItemType, ItemTypeId) destino o fila a reusar)]"""
        lv, pct, price, model = self._num(self.lv), self._num(self.pct), self._num(self.price), int(self._num(
            self.model))
        k, kp = 1 + pct / 100.0, 1 + price / 100.0
        used = {}
        for _m, r in self.t.rows:
            used.setdefault(r.get("ItemType", 0), set()).add(r.get("ItemTypeId", 0))
        taken_reuse = set()
        out = []
        for b in self.base:
            t = b.get("ItemType", 0)
            vals = copy.deepcopy(b)
            name_old = show(b.get("Name")).strip()
            vals["_name"] = self._name(name_old)
            vals["_lv"] = max(1, int(b.get("MinLevel", 0)) + int(lv))
            for s in STATS:
                if s in b and b.get(s):
                    vals["_" + s] = max(0, int(round(int(b.get(s)) * k)))
            vals["_BuyPrice"] = max(0, int(round(int(b.get("BuyPrice", 0)) * kp)))
            vals["_SellPrice"] = max(0, int(round(int(b.get("SellPrice", 0)) * kp)))
            vals["_Model"] = max(0, int(b.get("Model", 0)) + model)
            dest = None
            for n in range(1, 256):
                if n not in used.setdefault(t, set()):
                    dest = ("new", n)
                    used[t].add(n)
                    break
            if dest is None:
                for _m, r in sorted(self.t.rows, key=lambda x: x[1].get("ItemTypeId", 0)):
                    if r.get("ItemType") == t and is_placeholder(r) and id(r) not in taken_reuse:
                        dest = ("reuse", r)
                        taken_reuse.add(id(r))
                        break
            out.append((b, vals, dest))
        return out

    def preview(self):
        tv = self.pv
        tv.delete(*tv.get_children())
        try:
            plan = self.plan()
        except ValueError:
            return
        for i, (b, v, dest) in enumerate(plan):
            nid = dest[1] if dest and dest[0] == "new" else (dest[1].get("ItemTypeId") if dest else "—")
            stat = v.get("_Attack", v.get("_Def", ""))
            tv.insert("", "end", iid=str(i), values=(b.get("ItemType"), nid, show(b.get("Name")).strip(), v["_name"],
                                                    v["_lv"], stat, v["_BuyPrice"]))

    def _set(self, row, col, text):
        lab, path, typ = self.cols[col]
        set_value(row, path, typ, str(text))

    def create(self):
        try:
            plan = self.plan()
            color = self.color.get().strip()
            enh = self.enh.get().strip().split(" ")[0]
            if color:
                int(color)
            if enh:
                int(enh)
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        if any(d is None for _b, _v, d in plan):
            full = sorted({b.get("ItemType") for b, _v, d in plan if d is None})
            messagebox.showerror(self.w.title(), tr("il_full", ", ".join(map(str, full))), parent=self.w)
            return
        ed = self.ed
        snap = ed.snapshot()
        made = []
        for b, v, dest in plan:
            if dest[0] == "new":
                idx = next(i for i, (_m, r) in enumerate(self.t.rows) if r is b)
                new = ed.doc.duplicate(self.t, idx)
                nid = dest[1]
            else:
                new = dest[1]
                nid = new.get("ItemTypeId")
                new.clear()
                new.update(copy.deepcopy(b))
            new["ItemTypeId"] = nid
            try:
                self._set(new, "Name", v["_name"])
                if self.desc.get() and self.find.get() and "Description" in self.cols:
                    self._set(new, "Description", show(b.get("Description")).replace(self.find.get(),
                                                                                    self.repl.get()))
                self._set(new, "MinLevel", v["_lv"])
                for s in STATS:
                    if "_" + s in v and s in self.cols:
                        self._set(new, s, v["_" + s])
                for s in ("BuyPrice", "SellPrice", "Model"):
                    if s in self.cols:
                        self._set(new, s, v["_" + s])
                if color and "ReqDex" in self.cols:
                    self._set(new, "ReqDex", color)
                if enh and "ReqLuc" in self.cols:
                    self._set(new, "ReqLuc", enh)
            except (ValueError, KeyError) as e:
                ed._apply(snap)                  # se deja todo como estaba
                ed.fill_all()
                messagebox.showerror(self.w.title(), "%s: %s" % (show(b.get("Name")), e), parent=self.w)
                return
            made.append(new)
        ed.doc.rebuild_tables()
        ed.push_doc(snap)
        for r in made:
            ed.modified.add(id(r))
            ed.changed_ever.add(id(r))
        ed.nb.select(0)
        ed.search.set("")
        ed.fill_all()
        ed.update_status()
        tv0 = ed.trees[0]
        ids = [str(n) for n, (_m, r) in enumerate(ed.doc.tables[0].rows) if any(r is x for x in made)]
        ids = [i for i in ids if tv0.exists(i)]
        if ids:
            tv0.selection_set(ids)
            tv0.see(ids[0])
        self.w.destroy()
        messagebox.showinfo(tr("il_title"), tr("il_done", len(made)), parent=ed.w)
        if self.and_sql.get():
            from .sqldlg import SqlDialog
            d = SqlDialog(ed)
            d.which.set("selected")
            d.refresh()
