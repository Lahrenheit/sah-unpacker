# -*- coding: utf-8 -*-
"""Arbol de carpetas y archivos (panel izquierdo).

Se llena por partes (al abrir cada carpeta), asi carga al instante aunque el .sah
tenga 50.000 archivos. Los iid son los mismos que los de la lista principal."""
import tkinter as tk
from tkinter import ttk

from ..util import disp


def _mk_icon(rects):
    im = tk.PhotoImage(width=16, height=16)
    for color, box in rects:
        im.put(color, to=box)
    return im


class NavTree:
    def __init__(self, parent):
        self.frame = tk.Frame(parent)
        self.tree = ttk.Treeview(self.frame, show="tree", selectmode="extended")
        self.tree.column("#0", width=700, stretch=False)
        xs = ttk.Scrollbar(self.frame, orient="horizontal", command=self.tree.xview)
        ys = ttk.Scrollbar(self.frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.icons = {
            "dir": _mk_icon([("#b8860b", (1, 3, 7, 5)), ("#b8860b", (1, 5, 15, 14)),
                             ("#f4cf57", (2, 5, 14, 13)), ("#fbe28a", (2, 5, 14, 7))]),
            "file": _mk_icon([("#6b6b6b", (3, 1, 13, 15)), ("#ffffff", (4, 2, 12, 14)),
                              ("#9aa5b1", (5, 4, 11, 5)), ("#9aa5b1", (5, 7, 11, 8)),
                              ("#9aa5b1", (5, 10, 11, 11))]),
        }
        self.recs = []
        self.kids = {}      # iid carpeta -> [iid hijos]
        self.parent = {}    # iid -> iid carpeta padre
        self.loaded = set()
        self.tree.bind("<<TreeviewOpen>>", self._on_open)

    def pack(self, **kw):
        self.frame.pack(**kw)

    def bind_select(self, fn):
        self.tree.bind("<<TreeviewSelect>>", fn)

    def selection(self):
        return [i for i in self.tree.selection() if not i.endswith("_")]

    def build(self, recs):
        self.tree.delete(*self.tree.get_children())
        self.recs = recs
        self.kids.clear()
        self.parent.clear()
        self.loaded.clear()
        folder_iid = {id(r["obj"]): str(i) for i, r in enumerate(recs) if r["type"] == 1}
        for i, r in enumerate(recs):
            par_obj = r["obj"].parent
            par = folder_iid.get(id(par_obj), "") if par_obj is not None else ""
            self.parent[str(i)] = par
            self.kids.setdefault(par, []).append(str(i))
        self.load_children("")

    def load_children(self, par):
        if par in self.loaded:
            return
        self.loaded.add(par)
        t = self.tree
        if par and t.exists(par + "_"):
            t.delete(par + "_")
        recs = self.recs
        items = sorted(self.kids.get(par, []),
                       key=lambda i: (recs[int(i)]["type"] != 1, recs[int(i)]["name"].upper()))
        for i in items:
            r = recs[int(i)]
            t.insert(par, "end", iid=i, open=False, text=disp(r["name"]) or "\\",
                     image=self.icons["dir" if r["type"] == 1 else "file"])
            if r["type"] == 1 and self.kids.get(i):
                t.insert(i, "end", iid=i + "_", text="...")       # marcador: tiene contenido
        if par == "" and items:                                  # la raiz (data) abierta
            self.load_children(items[0])
            t.item(items[0], open=True)

    def _on_open(self, *_):
        i = self.tree.focus()
        if i:
            self.load_children(i)

    def reveal(self, ids):
        """Marca ids en el arbol, cargando y abriendo las carpetas que los contienen."""
        for i in ids:
            chain, p = [], self.parent.get(i, "")
            while p:
                chain.append(p)
                p = self.parent.get(p, "")
            self.load_children("")
            for p in reversed(chain):
                self.load_children(p)
                self.tree.item(p, open=True)
        ids = [i for i in ids if self.tree.exists(i)]
        if set(self.tree.selection()) == set(ids):
            return
        self.tree.selection_set(ids)
        if ids:
            self.tree.see(ids[0])
