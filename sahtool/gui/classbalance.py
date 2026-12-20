# -*- coding: utf-8 -*-
"""Balance entre clases (Item.SData, menu Mas): para cada clase, el mejor ataque de arma y la mejor defensa
(casco + pechera + pantalon + guantes + botas + escudo si lo usa) que puede tener en cada nivel, en un mismo
grafico. Sirve para ver si alguna clase queda atras en algun tramo de niveles.

Se cuenta lo que la clase puede usar (columnas de clase del item), de su faccion, con el modo elegido o menor
(Grow) y con nivel minimo hasta ese nivel. El ataque es el promedio del golpe (Attack .. Attack + AttackAdd)."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from ..sdata.schema import show
from ..sdata.views import (CLASS_FIELDS, CLASS_KEYS, DARK_C, DARK_GEAR, DARK_WEAPONS, KIND_TYPES, LIGHT_C,
                           LIGHT_GEAR, LIGHT_WEAPONS, MODES, gear_part)

COLORS = ("#d1495b", "#2e86ab", "#3c9d5d", "#e09f3e", "#7b4fa0", "#4b4b4b")
PARTS = (0, 1, 2, 4, 5)
SHIELDS = frozenset(KIND_TYPES["wk_shield"])
LOW = 0.85


def curves(rows, side, mode, max_lv):
    """{'atk': [[valor por nivel] x 6 clases], 'def': [...]} (indice = nivel, 0..max_lv)."""
    weapons = (LIGHT_WEAPONS if side == "light" else DARK_WEAPONS) - SHIELDS
    gear = LIGHT_GEAR if side == "light" else DARK_GEAR
    countries = LIGHT_C if side == "light" else DARK_C
    out = {"atk": [], "def": []}
    for ci, field in enumerate(CLASS_FIELDS):
        best_atk = [0.0] * (max_lv + 1)
        part_best = {p: [0] * (max_lv + 1) for p in PARTS + ("shield",)}
        for r in rows:
            if not r.get(field) or r.get("Country", 6) not in countries or int(r.get("Grow", 0) or 0) > mode:
                continue
            lv = max(0, min(max_lv, int(r.get("MinLevel", 0) or 0)))
            t = int(r.get("ItemType", 0))
            if t in weapons:
                a = int(r.get("Attack", 0) or 0)
                v = a + int(r.get("AttackAdd", 0) or 0) / 2.0
                if v > best_atk[lv]:
                    best_atk[lv] = v
            elif t in SHIELDS:
                d = int(r.get("Def", 0) or 0)
                if d > part_best["shield"][lv]:
                    part_best["shield"][lv] = d
            elif t in gear and gear_part(t) in PARTS:
                d = int(r.get("Def", 0) or 0)
                p = gear_part(t)
                if d > part_best[p][lv]:
                    part_best[p][lv] = d
        for i in range(1, max_lv + 1):                       # lo mejor hasta ese nivel
            best_atk[i] = max(best_atk[i], best_atk[i - 1])
            for p in part_best:
                part_best[p][i] = max(part_best[p][i], part_best[p][i - 1])
        out["atk"].append(best_atk)
        out["def"].append([sum(part_best[p][i] for p in part_best) for i in range(max_lv + 1)])
    return out


class ClassBalance:
    def __init__(self, editor):
        self.ed = editor
        self.rows = [r for _m, r in editor.doc.tables[0].rows
                     if show(r.get("Name")).strip() and not show(r.get("Name")).startswith("?")]
        self.max_lv = max([int(r.get("MinLevel", 0) or 0) for r in self.rows if int(r.get("MinLevel", 0) or 0) < 200]
                          or [80])
        w = self.w = tk.Toplevel(editor.w)
        w.title(tr("cb_title"))
        w.geometry("1120x780")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("qd_faction")).pack(side="left")
        self.side = ttk.Combobox(top, state="readonly", width=10, values=[tr("we_light"), tr("we_dark")])
        self.side.set(tr("we_light"))
        self.side.pack(side="left", padx=4)
        tk.Label(top, text="  " + tr("qd_mode")).pack(side="left")
        self.mode = ttk.Combobox(top, state="readonly", width=12,
                                 values=["%d · %s" % (i, tr(m)) for i, m in enumerate(MODES)])
        self.mode.set("3 · %s" % tr(MODES[3]))
        self.mode.pack(side="left", padx=4)
        self.rel = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=tr("cb_relative"), variable=self.rel, command=self.draw).pack(side="left", padx=10)
        for cb in (self.side, self.mode):
            cb.bind("<<ComboboxSelected>>", lambda _e: self.compute())
        tk.Label(w, text=tr("cb_hint"), fg="#555", anchor="w", justify="left", wraplength=1090).pack(fill="x", padx=8)
        self.legend = tk.Frame(w)
        self.legend.pack(fill="x", padx=8, pady=2)
        self.cv = {}
        for key in ("atk", "def"):
            c = tk.Canvas(w, bg="white", height=230, highlightthickness=0)
            c.pack(fill="both", expand=True, padx=8, pady=3)
            c.bind("<Configure>", lambda _e: self.draw())
            self.cv[key] = c
        fr = tk.Frame(w)
        fr.pack(fill="x", padx=8, pady=6)
        self.t = ttk.Treeview(fr, show="headings", height=7)
        self.t.pack(fill="x")
        self.t.tag_configure("low", background="#ffe0e0")
        self.compute()

    def side_key(self):
        return "light" if self.side.get() == tr("we_light") else "dark"

    def names(self):
        return [tr(k) for k in CLASS_KEYS[self.side_key()]]

    def compute(self):
        self.data = curves(self.rows, self.side_key(), int(self.mode.get().split()[0]), self.max_lv)
        for c in self.legend.winfo_children():
            c.destroy()
        for i, nm in enumerate(self.names()):
            tk.Label(self.legend, text="■ " + nm, fg=COLORS[i], font=("Segoe UI", 9, "bold")).pack(side="left", padx=6)
        self.fill_table()
        self.draw()

    def _series(self, key):
        data = self.data[key]
        if not self.rel.get():
            return data
        out = []
        n = len(data)
        for ci in range(n):
            row = []
            for lv in range(self.max_lv + 1):
                vals = [data[k][lv] for k in range(n) if data[k][lv] > 0]
                avg = sum(vals) / len(vals) if vals else 0
                row.append(100.0 * data[ci][lv] / avg if avg and data[ci][lv] else 0)
            out.append(row)
        return out

    def draw(self):
        for key, title in (("atk", tr("cb_atk")), ("def", tr("cb_def"))):
            cv = self.cv[key]
            cv.delete("all")
            W, H = cv.winfo_width(), cv.winfo_height()
            if W < 50:
                continue
            x0, y0, x1, y1 = 56, 18, W - 14, H - 22
            ser = self._series(key)
            top = max([max(s) for s in ser] + [1])
            bot = 0
            if self.rel.get():
                vals = [v for s in ser for v in s if v]
                bot = min(vals + [80]) // 10 * 10
                top = max(vals + [120])
            X = lambda lv: x0 + lv * (x1 - x0) / float(self.max_lv)  # noqa: E731
            Y = lambda v: y1 - (v - bot) * (y1 - y0) / float(max(top - bot, 1))  # noqa: E731
            cv.create_text(x0, 8, text=title + (" (%)" if self.rel.get() else ""), anchor="w",
                           font=("Segoe UI", 9, "bold"))
            for k in range(6):
                v = bot + (top - bot) * k / 5.0
                cv.create_line(x0, Y(v), x1, Y(v), fill="#eee")
                cv.create_text(x0 - 4, Y(v), text="%d" % v, anchor="e", font=("Segoe UI", 7), fill="#777")
            if self.rel.get():
                cv.create_line(x0, Y(100), x1, Y(100), fill="#999", dash=(3, 3))
                cv.create_line(x0, Y(100 * LOW), x1, Y(100 * LOW), fill="#f0b0b0", dash=(2, 4))
            for lv in range(0, self.max_lv + 1, 10):
                cv.create_text(X(lv), y1 + 10, text=str(lv), font=("Segoe UI", 7), fill="#777")
            for ci, s in enumerate(ser):
                pts = [c for lv in range(1, self.max_lv + 1) if s[lv] > 0 for c in (X(lv), Y(s[lv]))]
                if len(pts) >= 4:
                    cv.create_line(*pts, fill=COLORS[ci], width=2)

    def fill_table(self):
        levels = sorted(set(list(range(10, self.max_lv + 1, 10)) + [self.max_lv]))
        cols = ["c"] + ["a%d" % lv for lv in levels] + ["d%d" % lv for lv in levels]
        self.t.config(columns=cols)
        self.t.heading("c", text=tr("cb_class"), anchor="w")
        self.t.column("c", width=110, anchor="w")
        for lv in levels:
            for p, key in (("a", "cb_atk_s"), ("d", "cb_def_s")):
                self.t.heading("%s%d" % (p, lv), text="%s %d" % (tr(key), lv))
                self.t.column("%s%d" % (p, lv), width=62, anchor="e")
        self.t.delete(*self.t.get_children())
        for ci, nm in enumerate(self.names()):
            vals, low = [nm], False
            for key in ("atk", "def"):
                for lv in levels:
                    v = self.data[key][ci][lv]
                    others = [self.data[key][k][lv] for k in range(6) if self.data[key][k][lv] > 0]
                    avg = sum(others) / len(others) if others else 0
                    mark = ""
                    if avg and 0 < v < LOW * avg:
                        mark, low = " ▼", True
                    vals.append(("%d" % v if v else "-") + mark)
            self.t.insert("", "end", values=vals, tags=("low",) if low else ())
