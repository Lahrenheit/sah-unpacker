# -*- coding: utf-8 -*-
"""Jugadores raros (posibles bots, mulas o abusos), con el registro de acciones de los ultimos dias:
  - personajes que hacen un tipo de accion muchas mas veces que el resto (mas de 5 veces la mediana de los que la
    hacen, y entre los primeros);
  - personajes con acciones casi todas las horas del dia (18 horas o mas en un mismo dia);
  - personajes que ganaron mucho oro desde la foto anterior (se guarda una foto del oro por personaje al abrir esta
    ventana, como mucho una por dia).
Lista ordenada por «que tan raro»; doble clic abre el Panel de GM con ese personaje. Solo lee: decidis vos."""
import datetime
import json
import os
import statistics
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg
from .itemlog import action_name

TIMES_MEDIAN = 5.0
MIN_COUNT = 50
HOURS = 18
GOLD_X = 5.0
GOLD_MIN = 10000000


def money_file():
    from .history import base_dir
    d = os.path.join(base_dir(), "economia")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "oro_personajes.json")


def money_snapshot(now_money, today=None):
    """Guarda la foto de hoy (si no hay) y devuelve (fecha, {personaje: oro}) de la foto anterior mas nueva que no
    sea de hoy, o (None, {})."""
    today = today or datetime.date.today().isoformat()
    try:
        with open(money_file(), encoding="utf-8") as fh:
            snaps = json.load(fh)
    except (OSError, ValueError):
        snaps = {}
    old = sorted(d for d in snaps if d < today)
    prev = (old[-1], snaps[old[-1]]) if old else (None, {})
    if today not in snaps and now_money:
        snaps[today] = now_money
        for d in sorted(snaps)[:-8]:
            snaps.pop(d, None)
        try:
            with open(money_file() + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(snaps, fh)
            os.replace(money_file() + ".tmp", money_file())
        except OSError:
            pass
    return prev


def analyse(per_char, hours, money_now, money_prev, days, times=None):
    """[(puntaje, personaje, cuenta, texto)] ordenada de mas a menos rara."""
    out = {}
    by_type = {}
    acc = {}
    for c, a, t, n in per_char:
        by_type.setdefault(t, []).append((n, c))
        if a:
            acc[c] = a
    for t, lst in by_type.items():
        if len(lst) < 5:
            continue
        counts = [n for n, _c in lst]
        med = statistics.median(counts) or 1
        top = sorted(lst, reverse=True)[:max(3, len(lst) // 50)]
        for n, c in top:
            ratio = n / float(med)
            if ratio >= (times or TIMES_MEDIAN) and n >= MIN_COUNT:
                out.setdefault(c, []).append((min(50.0, ratio), tr("sus_many", action_name(t), n, int(med), days)))
    for c, d, h in hours:
        if h >= HOURS:
            out.setdefault(c, []).append((h / 4.0, tr("sus_hours", h, d)))
    if money_prev:
        gains = [(money_now.get(c, 0) - m, c) for c, m in money_prev.items() if c in money_now]
        # con pocos personajes la mediana no dice nada: solo cuenta el minimo
        med = statistics.median([g for g, _c in gains]) if len(gains) >= 10 else 0
        med = max(med, 0)
        for g, c in gains:
            if g >= GOLD_MIN and g >= med * GOLD_X:
                out.setdefault(c, []).append((min(50.0, g / float(max(med, GOLD_MIN / 10)) / 2.0),
                                              tr("sus_gold", _fmt(g))))
    res = []
    for c, items in out.items():
        items.sort(reverse=True)
        score = sum(r for r, _t in items)
        res.append((score, c, acc.get(c, ""), " · ".join(t for _r, t in items)))
    res.sort(reverse=True)
    return res


def _fmt(n):
    return "{:,}".format(int(n)).replace(",", ".")


class Suspects:
    def __init__(self, root, db):
        self.root, self.db = root, db
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("sus_title"))
        w.geometry("1100x560")
        tk.Label(w, text=tr("sus_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("eco_days")).pack(side="left")
        self.days = ttk.Combobox(top, state="readonly", width=5, values=("1", "3", "7", "14", "30"))
        self.days.set("7")
        self.days.pack(side="left", padx=4)
        from . import prefs
        tk.Label(top, text=tr("sus_times")).pack(side="left", padx=(10, 2))
        self.times = tk.StringVar(value=str(prefs.get("sus_times", TIMES_MEDIAN)))
        tk.Entry(top, textvariable=self.times, width=5).pack(side="left")
        tk.Button(top, text=tr("gm_refresh"), command=self.load).pack(side="left", padx=6)
        tk.Button(top, text=tr("ih_names"), command=self.names).pack(side="left")
        self.status = tk.Label(top, text="", fg="#555", anchor="w")
        self.status.pack(side="left", padx=10)
        cols = ("score", "char", "acc", "why")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=18)
        for c, txt, wd in (("score", tr("sus_score"), 70), ("char", tr("dp_owner"), 150),
                           ("acc", tr("gm_accounts"), 120), ("why", tr("sus_why"), 700)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "why")
        self.tv.pack(fill="both", expand=True, padx=10, pady=4)
        self.tv.bind("<Double-1>", lambda _e: self.open_gm())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=(0, 8))
        tk.Label(bar, text=tr("sus_note"), fg="#555", anchor="w").pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        self.load()

    def names(self):
        from .itemlog import ActionNames
        ActionNames(self.w, self.db, self.load)

    def load(self):
        days = int(self.days.get())
        from . import prefs
        try:
            times = max(1.5, float(self.times.get().replace(",", ".")))
            prefs.put("sus_times", times)
        except ValueError:
            times = TIMES_MEDIAN
        self.status.config(text=tr("loading"), fg="#555")

        def work():
            per = self.gm.actions_per_char(days)
            hrs = self.gm.hours_per_char(days)
            money = self.gm.char_money()
            _d, prev = money_snapshot(money)
            return analyse(per, hrs, money, prev, days, times), _d

        def done(res):
            self.rows, prev_date = res
            self.tv.delete(*self.tv.get_children())
            for i, (sc, c, a, why) in enumerate(self.rows):
                self.tv.insert("", "end", iid=str(i), values=("%.1f" % sc, c, a, why))
            txt = tr("sus_count", len(self.rows))
            txt += "  " + (tr("sus_gold_since", prev_date) if prev_date else tr("sus_gold_first"))
            self.status.config(text=txt, fg="#555")
        _bg(self.w, work, done, lambda m: self.status.config(text=m, fg="#b01818"))

    def open_gm(self):
        sel = self.tv.selection()
        if not sel:
            return
        name = self.rows[int(sel[0])][1]
        from .gmpanel import GmPanel
        p = GmPanel(self.root, self.db)
        p.q.set(name)
        p.find()
