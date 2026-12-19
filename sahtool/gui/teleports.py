# -*- coding: utf-8 -*-
"""Todos los destinos de todos los Gate-Keepers en una tabla: NPC, en que mapa esta puesto, destino con nombre,
costo y si el punto cae bien. Se cambian los costos de varios a la vez (poner un valor, multiplicar, gratis) y se
guarda en el NpcQuest del cliente (data.sah) y en el del servidor."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames, mapsetup
from ..sdata.schema import show


class Teleports:
    def __init__(self, app):
        from .tools import _server_file, _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        self.app = app
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(tr("tp_title"), tr("gt_no_sah"), parent=app.root)
            return
        self.centry = _entry_of(self.sah, "Npc\\NpcQuest.SData")
        if self.centry is None:
            messagebox.showinfo(tr("tp_title"), tr("nd_need"), parent=app.root)
            return
        self.cdoc = SDataDoc("NpcQuest.SData", read_entry(self.sah, self.centry, 1 << 30))
        self.spath = _server_file("NpcQuest.SData")
        self.sdoc = None
        if self.spath:
            with open(self.spath, "rb") as fh:
                self.sdoc = SDataDoc("NpcQuest.SData", fh.read())
        mi = _server_file("Map.ini")
        import os
        md = os.path.join(os.path.dirname(mi), "Map") if mi else None
        self.placed = {}
        if md and os.path.isdir(md):
            from ..svmap import Svmap
            for m, p in mapsetup.svmaps(md).items():
                try:
                    with open(p, "rb") as fh:
                        sv = Svmap(fh.read())
                except Exception:  # noqa
                    continue
                for n in sv.npcs:
                    if not n.get("_empty") and n.get("Type") == 2:
                        self.placed.setdefault(n.get("TypeId"), set()).add(m)
        self.known = mapnames.names(self.sah)
        self.maps = {}
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("tp_title"))
        w.geometry("1200x680")
        tk.Label(w, text=tr("tp_hint"), fg="#555", anchor="w", justify="left", wraplength=1160).pack(
            fill="x", padx=10, pady=(8, 4))
        b = tk.Frame(w)
        b.pack(side="bottom", fill="x", padx=10, pady=8)
        self.status = tk.Label(b, text="", anchor="w", fg="#555")
        self.status.pack(side="left", fill="x", expand=True)
        tk.Button(b, text=tr("mi_save"), width=12, font=("MS Sans Serif", 9, "bold"), command=self.save).pack(
            side="right")
        tk.Button(b, text=tr("dlg_close"), width=10, command=self.close).pack(side="right", padx=6)
        c = tk.Frame(w)
        c.pack(side="bottom", fill="x", padx=10)
        tk.Label(c, text=tr("tp_cost_sel")).pack(side="left")
        self.cost = tk.StringVar(value="0")
        tk.Entry(c, textvariable=self.cost, width=10).pack(side="left", padx=4)
        tk.Button(c, text=tr("tp_set"), command=lambda: self.change("set")).pack(side="left")
        tk.Button(c, text=tr("tp_mul"), command=lambda: self.change("mul")).pack(side="left", padx=4)
        tk.Button(c, text=tr("tp_free"), command=lambda: self.change("free")).pack(side="left")
        tk.Button(c, text=tr("nd_all"), command=lambda: self.tv.selection_set(self.tv.get_children())).pack(
            side="left", padx=12)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        cols = (("npc", "NPC", 200), ("at", tr("tp_at"), 200), ("slot", "#", 30), ("dest", tr("tp_dest"), 210),
                ("tname", tr("gt_name"), 170), ("xz", "X / Z", 110), ("cost", tr("gt_cost"), 80),
                ("ok", tr("tp_check"), 200))
        self.tv = ttk.Treeview(fr, columns=[c_[0] for c_ in cols], show="headings", selectmode="extended")
        for k, lab, wd in cols:
            self.tv.heading(k, text=lab, anchor="w", command=lambda k=k: self.sort(k))
            self.tv.column(k, width=wd, stretch=k in ("dest", "ok"))
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tv.tag_configure("bad", foreground="#b01818")
        self.rows = self.collect()
        self.orig = [r["cost"] for r in self.rows]
        self.skey = None
        self.fill()

    def collect(self):
        from .gatemap import check_target, load_wld, map_ids
        ids = set(map_ids(self.sah))
        out = []
        t = next((t for t in self.cdoc.tables if t.title == "Gate-Keepers"), None)
        for _m, r in (t.rows if t is not None else []):
            gid = r.get("NpcTypeId")
            for k, tg in enumerate(r.get("Targets") or []):
                if not tg.get("MapId") and not show(tg.get("TargetName", "")).strip():
                    continue
                m = tg["MapId"]
                if m not in self.maps:
                    self.maps[m] = load_wld(self.sah, m) if m in ids else None
                t_ = {"Name": show(tg.get("TargetName", "")), "MapId": m, "X": tg["X"], "Y": tg["Y"],
                      "Z": tg["Z"], "Cost": tg["Cost"]}
                bad = check_target(self.maps[m], t_, m in ids)
                out.append({"gid": gid, "npc": show(r.get("Name", "")), "slot": k, "map": m,
                            "tname": t_["Name"], "x": tg["X"], "z": tg["Z"], "cost": tg["Cost"],
                            "ok": tr(bad[0], *bad[1:]) if bad else "✔", "bad": bool(bad)})
        return out

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, r in enumerate(self.rows):
            at = ", ".join(mapnames.label(None, m, self.known) for m in sorted(self.placed.get(r["gid"], ()))) \
                or tr("tp_unplaced")
            self.tv.insert("", "end", iid=str(i), tags=("bad",) if r["bad"] else (), values=(
                "%d · %s" % (r["gid"], r["npc"]), at, r["slot"] + 1, mapnames.label(None, r["map"], self.known),
                r["tname"], "%.0f / %.0f" % (r["x"], r["z"]), r["cost"], r["ok"]))
        self.status.config(text=tr("tp_info", len(self.rows), sum(1 for r in self.rows if r["bad"])))

    def sort(self, key):
        k = {"npc": "gid", "dest": "map", "cost": "cost", "ok": "bad", "tname": "tname"}.get(key)
        if k is None:
            return
        order = sorted(range(len(self.rows)), key=lambda i: self.rows[i][k])
        for pos, i in enumerate(order):
            self.tv.move(str(i), "", pos)

    def change(self, how):
        sel = [int(i) for i in self.tv.selection()]
        if not sel:
            messagebox.showinfo(tr("tp_title"), tr("nd_pick"), parent=self.w)
            return
        try:
            v = float(self.cost.get().replace(",", ".")) if how != "free" else 0
        except ValueError:
            messagebox.showerror(tr("tp_title"), tr("cs_bad"), parent=self.w)
            return
        for i in sel:
            r = self.rows[i]
            new = 0 if how == "free" else int(round(v)) if how == "set" else int(round(r["cost"] * v))
            r["cost"] = max(0, min(new, 4294967295))
            self.tv.set(str(i), "cost", r["cost"])
        self.status.config(text=tr("mi_unsaved"), fg="#a05a00")

    def _apply(self, doc):
        t = next((t for t in doc.tables if t.title == "Gate-Keepers"), None)
        rows = {r.get("NpcTypeId"): r for _m, r in (t.rows if t is not None else [])}
        n = 0
        for r in self.rows:
            row = rows.get(r["gid"])
            if row is None or r["slot"] >= len(row.get("Targets") or []):
                continue
            if row["Targets"][r["slot"]]["Cost"] != r["cost"]:
                row["Targets"][r["slot"]]["Cost"] = r["cost"]
                n += 1
        return n

    def save(self):
        if [r["cost"] for r in self.rows] == self.orig:
            self.status.config(text=tr("mi_nochange"), fg="#555")
            return True
        try:
            nc = self._apply(self.cdoc)
            from .sdata_editor import save_many_into_sah
            save_many_into_sah(self.app, [(self.centry, self.cdoc.to_bytes())], tr("tp_title"))
            ns = 0
            if self.sdoc is not None:
                ns = self._apply(self.sdoc)
                if ns:
                    from .svmap_editor import save_svmap_file
                    save_svmap_file(self.spath)(self.sdoc.to_bytes())
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("tp_title"), str(e), parent=self.w)
            return False
        self.orig = [r["cost"] for r in self.rows]
        self.status.config(text=tr("tp_saved", nc, ns), fg="#1a5e1a")
        return True

    def close(self):
        if [r["cost"] for r in self.rows] != self.orig:
            ans = messagebox.askyesnocancel(tr("tp_title"), tr("mi_save_q"), parent=self.w)
            if ans is None:
                return
            if ans and not self.save():
                return
        self.w.destroy()
