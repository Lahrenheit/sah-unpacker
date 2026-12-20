# -*- coding: utf-8 -*-
"""Mas o menos monstruos: multiplicar la cantidad de cada monstruo en las areas de los mapas elegidos (todos o solo
los de un rango de nivel). Muestra el antes y el despues de cada mapa y guarda los .svmap (con .bak y version)."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .worldtools import MOST_PER_AREA, USUAL_PER_AREA


class Density:
    def __init__(self, app):
        from .worldtools import World, map_levels
        self.app = app
        root = app.root
        root.config(cursor="watch")
        root.update_idletasks()
        try:
            self.wd = World(app, root)
        finally:
            root.config(cursor="")
        if not self.wd.sv:
            messagebox.showinfo(tr("dn_title"), tr("nm_need"), parent=root)
            return
        self.levels = {r[0]: r for r in map_levels(self.wd)}
        w = self.w = tk.Toplevel(root)
        w.title(tr("dn_title"))
        w.geometry("1080x660")
        tk.Label(w, text=tr("dn_hint"), fg="#555", anchor="w", justify="left", wraplength=1040).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("dn_factor")).pack(side="left")
        self.factor = tk.StringVar(value="1.5")
        tk.Entry(top, textvariable=self.factor, width=6).pack(side="left", padx=4)
        tk.Label(top, text=tr("dn_levels")).pack(side="left", padx=(16, 0))
        self.lo, self.hi = tk.StringVar(value="1"), tk.StringVar(value="99")
        tk.Entry(top, textvariable=self.lo, width=4).pack(side="left", padx=2)
        tk.Label(top, text="-").pack(side="left")
        tk.Entry(top, textvariable=self.hi, width=4).pack(side="left", padx=2)
        self.min1 = tk.IntVar(value=1)
        tk.Checkbutton(top, text=tr("dn_min1"), variable=self.min1).pack(side="left", padx=12)
        tk.Button(top, text=tr("dn_preview"), command=self.preview).pack(side="left", padx=6)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=6)
        cols = (("map", tr("we_map"), 260), ("lv", tr("lvm_avg"), 70), ("now", tr("dn_now"), 90),
                ("new", tr("dn_new"), 90), ("areas", tr("dn_areas"), 90))
        self.tv = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings", selectmode="extended")
        for c, lab, wd in cols:
            self.tv.heading(c, text=lab, anchor="w")
            self.tv.column(c, width=wd, stretch=c == "map")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tv.bind("<<TreeviewSelect>>", lambda _e: self.preview())
        b = tk.Frame(w)
        b.pack(fill="x", padx=10, pady=8)
        self.info = tk.Label(b, text="", anchor="w", fg="#555")
        self.info.pack(side="left", fill="x", expand=True)
        tk.Button(b, text=tr("dn_apply"), font=("MS Sans Serif", 9, "bold"), command=self.apply).pack(side="right")
        tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right", padx=6)
        for m in sorted(self.wd.sv, key=lambda m: self.levels.get(m, (0, 0, 0, 999))[3]):
            if m not in self.levels:
                continue
            r = self.levels[m]
            self.tv.insert("", "end", iid=str(m), values=(self.wd.label(m), "%.0f" % r[3], r[4], "", ""))
        self.preview()

    def params(self):
        f = float(self.factor.get().replace(",", "."))
        lo, hi = int(self.lo.get()), int(self.hi.get())
        if f < 0 or f > 20:
            raise ValueError(tr("dn_bad_factor"))
        return f, lo, hi

    _big = 0

    def plan(self, m, f, lo, hi):
        """(total antes, total despues, areas cambiadas, [(area, indice, cantidad nueva)])"""
        sv = self.wd.sv[m]
        before = after = 0
        changes, areas = [], set()
        for ai, area in enumerate(sv.monsters):
            for k, (mob, c) in enumerate(area["Mobs"]):
                if not mob or not c:
                    continue
                before += c
                lv = self.wd.mobs[mob][1] if mob < len(self.wd.mobs) else 0
                if lo <= lv <= hi:
                    n = int(round(c * f))
                    if self.min1.get():
                        n = max(1, n)
                    n = min(n, MOST_PER_AREA)            # el servidor los crea todos al arrancar
                    if n > USUAL_PER_AREA and n > c:
                        self._big += 1
                    after += n
                    if n != c:
                        changes.append((ai, k, n))
                        areas.add(ai)
                else:
                    after += c
        return before, after, len(areas), changes

    def preview(self):
        try:
            f, lo, hi = self.params()
        except ValueError as e:
            self.info.config(text=str(e), fg="#b01818")
            return
        sel = set(self.tv.selection())
        tb = ta = 0
        self._big = 0
        for iid in self.tv.get_children():
            if sel and iid not in sel:
                self.tv.set(iid, "new", "")
                self.tv.set(iid, "areas", "")
                continue
            b, a, n, _c = self.plan(int(iid), f, lo, hi)
            self.tv.set(iid, "new", a)
            self.tv.set(iid, "areas", n)
            tb, ta = tb + b, ta + a
        txt = tr("dn_info", len(sel) if sel else len(self.tv.get_children()), tb, ta)
        if self._big:
            txt += "   ⚠ " + tr("dn_big", self._big, USUAL_PER_AREA)
        self.info.config(text=txt, fg="#a05a00" if self._big else "#555")

    def apply(self):
        try:
            f, lo, hi = self.params()
        except ValueError as e:
            messagebox.showerror(tr("dn_title"), str(e), parent=self.w)
            return
        sel = [int(i) for i in (self.tv.selection() or self.tv.get_children())]
        plans = {m: self.plan(m, f, lo, hi) for m in sel}
        plans = {m: p for m, p in plans.items() if p[3]}
        if not plans:
            messagebox.showinfo(tr("dn_title"), tr("mi_nochange"), parent=self.w)
            return
        if not messagebox.askyesno(tr("dn_title"), tr("dn_q", len(plans), sum(p[0] for p in plans.values()),
                                                       sum(p[1] for p in plans.values())), parent=self.w):
            return
        from .srvbackup import ask_backup
        if not ask_backup(self.w, "monstruos"):
            return
        from .svmap_editor import save_svmap_file
        done = 0
        for m, (_b, _a, _n, changes) in plans.items():
            sv = self.wd.sv[m]
            for ai, k, n in changes:
                mob, _c = sv.monsters[ai]["Mobs"][k]
                sv.monsters[ai]["Mobs"][k] = [mob, n]
            try:
                save_svmap_file(self.wd.paths[m])(sv.to_bytes())
                done += 1
            except OSError as e:
                messagebox.showerror(tr("dn_title"), str(e), parent=self.w)
                break
        for iid in self.tv.get_children():
            m = int(iid)
            b, *_r = self.plan(m, 1.0, 0, -1)
            self.tv.set(iid, "now", b)
        self.preview()
        messagebox.showinfo(tr("dn_title"), tr("dn_done", done), parent=self.w)
