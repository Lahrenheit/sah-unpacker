# -*- coding: utf-8 -*-
"""NpcQuest.SData del cliente contra el del servidor (PSM_Client\\Bin\\Data): que NPC y misiones estan en uno solo o
son distintas, y copiar las elegidas de uno al otro. El del cliente va cifrado y el del servidor no: cada uno se
guarda como estaba (el del cliente en el data.sah, el del servidor en su carpeta con .bak y version en historial)."""
import os
from copy import deepcopy
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show


def _flat(v):
    if isinstance(v, dict):
        return {k: _flat(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_flat(x) for x in v]
    return show(v)


def _key(title, row):
    return row.get("Id") if title == "Quests" else (row.get("NpcType"), row.get("NpcTypeId"))


def diff(cdoc, sdoc):
    """[(titulo, clave, nombre, tipo, campos)] tipo = client / server / diff."""
    out = []
    stabs = {t.title: t for t in sdoc.tables}
    for t in cdoc.tables:
        st = stabs.get(t.title)
        if st is None:
            continue
        crow = {_key(t.title, r): r for _m, r in t.rows}
        srow = {_key(t.title, r): r for _m, r in st.rows}
        for k in sorted(set(crow) | set(srow), key=lambda x: (str(type(x)), x)):
            a, b = crow.get(k), srow.get(k)
            name = show((a or b).get("Name", ""))
            if b is None:
                out.append((t.title, k, name, "client", []))
            elif a is None:
                out.append((t.title, k, name, "server", []))
            else:
                fa, fb = _flat(a), _flat(b)
                if fa != fb:
                    out.append((t.title, k, name, "diff", [f for f in fa if fa[f] != fb.get(f)]))
    return out


def copy_rows(src, dst, items):
    """Copia (titulo, clave) de src a dst: reemplaza la fila o la agrega al final de su tabla. Devuelve cuantas."""
    n = 0
    stabs = {t.title: t for t in src.tables}
    for title, key in items:
        st = stabs.get(title)
        dt = next((t for t in dst.tables if t.title == title), None)
        if st is None or dt is None:
            continue
        srow = next((r for _m, r in st.rows if _key(title, r) == key), None)
        if srow is None:
            continue
        drow = next((r for _m, r in dt.rows if _key(title, r) == key), None)
        if drow is not None:
            drow.clear()
            drow.update(deepcopy(srow))
        else:
            lst = dt.rows[0][0].get("list") if dt.rows else None
            if lst is None:
                raise ValueError(tr("nd_cant_add", title))
            lst.append(deepcopy(srow))
            dst.rebuild_tables()
        n += 1
    return n


class NpqDiff:
    def __init__(self, app):
        from .tools import _server_file, _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        self.app = app
        self.sah = app.st.get("s")
        self.spath = _server_file("NpcQuest.SData")
        if self.sah is None or not self.spath:
            messagebox.showinfo(tr("nd_title"), tr("nd_need"), parent=app.root)
            return
        self.centry = _entry_of(self.sah, "Npc\\NpcQuest.SData")
        if self.centry is None:
            messagebox.showinfo(tr("nd_title"), tr("nd_need"), parent=app.root)
            return
        self.cdoc = SDataDoc("NpcQuest.SData", read_entry(self.sah, self.centry, 1 << 30))
        with open(self.spath, "rb") as fh:
            self.sdoc = SDataDoc("NpcQuest.SData", fh.read())
        if [(t.title, [c[0] for c in t.cols]) for t in self.cdoc.tables] != \
                [(t.title, [c[0] for c in t.cols]) for t in self.sdoc.tables]:
            messagebox.showerror(tr("nd_title"), tr("nd_format", self.cdoc.ep, self.sdoc.ep), parent=app.root)
            return
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("nd_title"))
        w.geometry("1100x620")
        tk.Label(w, text=tr("nd_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(
            fill="x", padx=10, pady=(8, 4))
        self.info = tk.Label(w, text="", anchor="w", font=("Segoe UI", 9, "bold"))
        self.info.pack(fill="x", padx=10)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        cols = (("t", tr("nd_table"), 120), ("k", tr("nd_key"), 90), ("n", tr("npc_name"), 240),
                ("w", tr("nd_where"), 160), ("f", tr("nd_fields"), 460))
        self.tv = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings", selectmode="extended")
        for c, lab, wd in cols:
            self.tv.heading(c, text=lab, anchor="w")
            self.tv.column(c, width=wd, stretch=c == "f")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        b = tk.Frame(w)
        b.pack(fill="x", padx=10, pady=8)
        tk.Button(b, text=tr("nd_to_server"), command=lambda: self.copy("server")).pack(side="left")
        tk.Button(b, text=tr("nd_to_client"), command=lambda: self.copy("client")).pack(side="left", padx=6)
        tk.Button(b, text=tr("nd_all"), command=lambda: self.tv.selection_set(self.tv.get_children())).pack(
            side="left")
        tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right")
        self.refresh()

    def refresh(self):
        self.rows = diff(self.cdoc, self.sdoc)
        self.tv.delete(*self.tv.get_children())
        for k, (title, key, name, kind, fields) in enumerate(self.rows):
            self.tv.insert("", "end", iid=str(k), values=(
                title, key if not isinstance(key, tuple) else "%s / %s" % key, name, tr("nd_k_" + kind),
                ", ".join(fields[:8]) + (" ..." if len(fields) > 8 else "")))
        self.info.config(text=tr("nd_same") if not self.rows else tr("nd_count", len(self.rows)),
                         fg="#1a6e1a" if not self.rows else "#a05a00")

    def copy(self, to):
        sel = [self.rows[int(i)] for i in self.tv.selection()]
        if not sel:
            messagebox.showinfo(tr("nd_title"), tr("nd_pick"), parent=self.w)
            return
        if not messagebox.askyesno(tr("nd_title"), tr("nd_q_" + to, len(sel)), parent=self.w):
            return
        src, dst = (self.cdoc, self.sdoc) if to == "server" else (self.sdoc, self.cdoc)
        try:
            n = copy_rows(src, dst, [(r[0], r[1]) for r in sel])
            data = dst.to_bytes()
            if to == "server":
                from .svmap_editor import save_svmap_file
                save_svmap_file(self.spath)(data)
            else:
                from .sdata_editor import save_many_into_sah
                save_many_into_sah(self.app, [(self.centry, data)], tr("nd_title"))
        except (ValueError, OSError) as e:
            messagebox.showerror(tr("nd_title"), str(e), parent=self.w)
            return
        messagebox.showinfo(tr("nd_title"), tr("nd_done", n, os.path.basename(self.spath) if to == "server"
                                               else "data.sah"), parent=self.w)
        self.refresh()
