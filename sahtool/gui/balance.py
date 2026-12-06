# -*- coding: utf-8 -*-
"""Balance de stats del Item.SData: grafico de un stat (ataque, defensa, precio...) contra el nivel minimo, por tipo
de item. Marca en rojo los que se salen de la curva de sus vecinos (comparados con la mediana de los items del
mismo tipo con nivel parecido). Doble clic en la lista = ir a la fila en el editor."""
import tkinter as tk
from tkinter import ttk

import numpy as np

from ..i18n import tr
from ..sdata.schema import show

STATS = (("Attack", "Attack"), ("AttackMax", "Attack + AttackAdd"), ("Def", "Def"), ("Resist", "Resist"),
         ("Str", "STR"), ("Dex", "DEX"), ("Rec", "REC"), ("Int", "INT"), ("Wis", "WIS"), ("Luc", "LUC"),
         ("Hp", "HP"), ("Mp", "MP"), ("Sp", "SP"), ("BuyPrice", "BuyPrice"), ("SellPrice", "SellPrice"),
         ("Quality", "Quality"), ("Slot", "Slot"))
W, H, PAD = 640, 420, 46


def value(r, stat):
    if stat == "AttackMax":
        return int(r.get("Attack", 0)) + int(r.get("AttackAdd", 0))
    return int(r.get(stat, 0) or 0)


def outliers(points, window=3, tol=0.35, min_n=3):
    """points = [(nivel, valor, fila)] -> [(nivel, valor, esperado, fila)] de los que se alejan mas de tol."""
    out = []
    lv = np.array([p[0] for p in points], float)
    va = np.array([p[1] for p in points], float)
    for i, (l, v, r) in enumerate(points):
        near = (np.abs(lv - l) <= window)
        near[i] = False
        if near.sum() < min_n:
            continue
        exp = float(np.median(va[near]))
        if exp <= 0 and v <= 0:
            continue
        dev = abs(v - exp) / max(abs(exp), 1.0)
        if dev > tol:
            out.append((l, v, exp, r))
    return out


class Balance:
    def __init__(self, editor):
        self.ed = editor
        self.rows = [(n, r) for n, (_m, r) in enumerate(editor.doc.tables[0].rows)
                     if show(r.get("Name")).strip() and not show(r.get("Name")).startswith("?")]
        w = self.w = tk.Toplevel(editor.w)
        w.title(tr("bl_title"))
        w.geometry("1120x560")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("bl_type")).pack(side="left")
        types = {}
        for _n, r in self.rows:
            types[r.get("ItemType", 0)] = types.get(r.get("ItemType", 0), 0) + 1
        self.types = sorted(types)
        self.type_cb = ttk.Combobox(top, state="readonly", width=16,
                                    values=["%d (%d)" % (t, types[t]) for t in self.types])
        self.type_cb.pack(side="left", padx=4)
        tk.Label(top, text=tr("bl_stat")).pack(side="left", padx=(10, 2))
        self.stat_cb = ttk.Combobox(top, state="readonly", width=18, values=[s[1] for s in STATS])
        self.stat_cb.current(0)
        self.stat_cb.pack(side="left")
        tk.Label(top, text=tr("bl_tol")).pack(side="left", padx=(10, 2))
        self.tol = tk.IntVar(value=35)
        tk.Scale(top, variable=self.tol, from_=10, to=100, orient="horizontal", length=120,
                 command=lambda _v: self.draw()).pack(side="left")
        self.info = tk.Label(top, text="", fg="#555")
        self.info.pack(side="left", padx=10)
        for cb in (self.type_cb, self.stat_cb):
            cb.bind("<<ComboboxSelected>>", lambda _e: self.draw())
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.cv = tk.Canvas(body, width=W, height=H, bg="white", highlightthickness=1, highlightbackground="#bbb")
        self.cv.pack(side="left", fill="y")
        self.cv.bind("<Motion>", self.hover)
        self.cv.bind("<Double-1>", self.click_point)
        right = tk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        tk.Label(right, text=tr("bl_list"), anchor="w", font=("Segoe UI", 9, "bold")).pack(fill="x")
        tv = self.tv = ttk.Treeview(right, columns=("n", "lv", "v", "e"), show="headings")
        for c, txt, wd in (("n", tr("tl_col_name"), 200), ("lv", tr("qc_level"), 50), ("v", tr("bl_value"), 70),
                           ("e", tr("bl_expected"), 80)):
            tv.heading(c, text=txt, anchor="w")
            tv.column(c, width=wd, stretch=c == "n")
        tv.pack(fill="both", expand=True)
        tv.bind("<Double-1>", lambda _e: self.goto(self.tv.selection()[0]) if self.tv.selection() else None)
        # tipo inicial: el de la fila elegida, si hay
        i, t, cur_tv = editor.current()
        sel = cur_tv.selection()
        t0 = t.rows[int(sel[0])][1].get("ItemType", 0) if sel else None
        self.type_cb.current(self.types.index(t0) if t0 in self.types else 0)
        if t0 is not None and t.rows[int(sel[0])][1].get("Def", 0) and not t.rows[int(sel[0])][1].get("Attack", 0):
            self.stat_cb.current(2)
        self.draw()

    def draw(self):
        cv = self.cv
        cv.delete("all")
        t = self.types[self.type_cb.current()]
        stat = STATS[self.stat_cb.current()][0]
        pts = [(int(r.get("MinLevel", 0)), value(r, stat), (n, r)) for n, r in self.rows if r.get("ItemType") == t]
        self.pts = pts
        bad = outliers(pts, tol=self.tol.get() / 100.0) if pts else []
        bad_ids = {id(b[3][1]) for b in bad}
        self.tv.delete(*self.tv.get_children())
        for l, v, e, (n, r) in sorted(bad, key=lambda b: -abs(b[1] - b[2]) / max(abs(b[2]), 1)):
            self.tv.insert("", "end", iid=str(n), values=(show(r.get("Name")).strip(), l, v, int(e)))
        self.info.config(text=tr("bl_info", len(pts), len(bad)))
        if not pts:
            return
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1 = min(xs), max(max(xs), min(xs) + 1)
        y0, y1 = min(0, min(ys)), max(max(ys), 1)
        self.map = lambda x, y: (PAD + (x - x0) * (W - PAD * 1.5) / (x1 - x0),
                                 H - PAD - (y - y0) * (H - PAD * 1.6) / (y1 - y0))
        # ejes
        cv.create_line(PAD, H - PAD, W - PAD / 2, H - PAD, fill="#888")
        cv.create_line(PAD, PAD / 2, PAD, H - PAD, fill="#888")
        for k in range(6):
            yv = y0 + (y1 - y0) * k / 5.0
            _x, yy = self.map(x0, yv)
            cv.create_line(PAD - 4, yy, W - PAD / 2, yy, fill="#eee")
            cv.create_text(PAD - 6, yy, text="%d" % yv, anchor="e", font=("Segoe UI", 7), fill="#666")
        for k in range(6):
            xv = x0 + (x1 - x0) * k / 5.0
            xx, _y = self.map(xv, y0)
            cv.create_text(xx, H - PAD + 12, text="%d" % xv, font=("Segoe UI", 7), fill="#666")
        cv.create_text(W / 2, H - 12, text=tr("qc_level") + " (MinLevel)", font=("Segoe UI", 8), fill="#444")
        cv.create_text(12, H / 2, text=STATS[self.stat_cb.current()][1], angle=90, font=("Segoe UI", 8),
                       fill="#444")
        # curva (mediana por nivel)
        by = {}
        for l, v, _r in pts:
            by.setdefault(l, []).append(v)
        line = [self.map(l, float(np.median(by[l]))) for l in sorted(by)]
        if len(line) > 1:
            cv.create_line(*[c for p in line for c in p], fill="#9ab", width=2, smooth=True)
        self.dots = []
        for l, v, (n, r) in pts:
            px, py = self.map(l, v)
            badp = id(r) in bad_ids
            col = "#d22" if badp else "#2a6fb0"
            cv.create_oval(px - 3, py - 3, px + 3, py + 3, fill=col, outline="")
            self.dots.append((px, py, n, r))
        self.tip = cv.create_text(0, 0, text="", anchor="sw", font=("Segoe UI", 8), fill="#000")

    def _near(self, x, y):
        best = None
        for px, py, n, r in getattr(self, "dots", []):
            d = (px - x) ** 2 + (py - y) ** 2
            if d < 64 and (best is None or d < best[0]):
                best = (d, n, r, px, py)
        return best

    def hover(self, e):
        b = self._near(e.x, e.y)
        if b is None:
            self.cv.itemconfig(self.tip, text="")
            return
        _d, n, r, px, py = b
        stat = STATS[self.stat_cb.current()][0]
        self.cv.itemconfig(self.tip, text="%s · Nv %s · %s" % (show(r.get("Name")).strip(), r.get("MinLevel"),
                                                               value(r, stat)))
        self.cv.coords(self.tip, min(px + 6, W - 220), max(14, py - 6))

    def click_point(self, e):
        b = self._near(e.x, e.y)
        if b:
            self.goto(str(b[1]))

    def goto(self, iid):
        ed = self.ed
        i, t, tv = ed.current()
        if not tv.exists(iid):
            ed.nb.select(0)
            ed.fill_current()
            i, t, tv = ed.current()
        if ed.search.get() and not tv.exists(iid):
            ed.search.set("")

        def sel(tries=0):
            _i, _t, tv2 = ed.current()
            if tv2.exists(iid):
                tv2.selection_set(iid)
                tv2.see(iid)
                ed.w.lift()
            elif tries < 20:
                ed.w.after(150, lambda: sel(tries + 1))
        sel()
