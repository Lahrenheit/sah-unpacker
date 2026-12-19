# -*- coding: utf-8 -*-
"""Que entra y sale de la economia, segun lo que pasa de verdad en el juego:
  - Acciones por dia (PS_GameLog.dbo.ActionLog): cuantas veces paso cada tipo de accion por dia, con grafico, y
    aviso cuando un dia se dispara (mucho mas que lo normal de la semana anterior). Para el tipo elegido, los items
    que mas se movieron (Value2 = ItemID) con su nombre.
  - Oro: oro total de personajes + bancos a lo largo del tiempo (una foto cada vez que se abre esta ventana, como
    mucho una por hora, mas las del Resumen semanal), con aviso si salta de golpe.
Complementa a «Buscar exploits de economia», que mira los numeros del cliente. Solo lee."""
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

SPIKE_X, SPIKE_MIN = 3.0, 50
GOLD_JUMP = 0.20


def spikes(series):
    """series = [(dia, cantidad)] ordenada -> [(dia, cantidad, normal)] de los dias que se disparan: mas de SPIKE_X
    veces la mediana de los 7 dias anteriores y al menos SPIKE_MIN mas."""
    out = []
    for i in range(3, len(series)):
        prev = [n for _d, n in series[max(0, i - 7):i]]
        normal = statistics.median(prev) if prev else 0
        d, n = series[i]
        if n > normal * SPIKE_X and n - normal >= SPIKE_MIN:
            out.append((d, n, normal))
    return out


def gold_file():
    from .history import base_dir
    d = os.path.join(base_dir(), "economia")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "oro.jsonl")


def gold_points():
    """[(fecha 'AAAA-MM-DD HH:MM', oro total)] de las fotos propias y de los resumenes semanales."""
    pts = {}
    try:
        with open(gold_file(), encoding="utf-8") as fh:
            for line in fh:
                try:
                    x = json.loads(line)
                    pts[x["date"]] = int(x["gold"])
                except (ValueError, KeyError):
                    pass
    except OSError:
        pass
    try:
        from .. import serverreport
        d = serverreport.folder()
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try:
                    with open(os.path.join(d, f), encoding="utf-8") as fh:
                        x = json.load(fh)
                    if "gold_chars" in x or "gold_bank" in x:
                        pts.setdefault(x["date"], int(x.get("gold_chars", 0)) + int(x.get("gold_bank", 0)))
                except (OSError, ValueError, KeyError):
                    pass
    except Exception:  # noqa
        pass
    return sorted(pts.items())


def take_gold(gm, now=None):
    """Foto del oro total (como mucho una por hora). Devuelve el valor o None."""
    from ..serverreport import STORED_MONEY
    now = now or datetime.datetime.now()
    total, got = 0, False
    try:
        c = gm.cols(gmdb.CHARS)
        if "money" in c:
            alive = " WHERE [Del] = 0" if "del" in c else ""
            total += int(gm.q("SELECT SUM(CAST([Money] AS bigint)) FROM %s%s" % (gmdb.T(gmdb.CHARS), alive))[1][0][0]
                         or 0)
            got = True
        if gm.has(STORED_MONEY, "Money"):
            total += int(gm.q("SELECT SUM(CAST([Money] AS bigint)) FROM %s" % gmdb.T(STORED_MONEY))[1][0][0] or 0)
            got = True
    except Exception:  # noqa
        return None
    if not got:
        return None
    pts = gold_points()
    stamp = now.strftime("%Y-%m-%d %H:%M")
    if not pts or pts[-1][0][:13] != stamp[:13]:
        try:
            with open(gold_file(), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"date": stamp, "gold": total}) + "\n")
        except OSError:
            pass
    return total


def gold_jumps(pts):
    out = []
    for (d0, a), (d1, b) in zip(pts, pts[1:]):
        if a > 0 and abs(b - a) / float(a) > GOLD_JUMP:
            out.append((d0, d1, a, b))
    return out


def line_chart(cv, labels, values, color="#4a6fa5", marks=()):
    """Grafico de lineas simple en un Canvas (labels = textos del eje X)."""
    cv.delete("all")
    cv.update_idletasks()
    w, h = max(cv.winfo_width(), 300), max(cv.winfo_height(), 160)
    if not values:
        cv.create_text(w / 2, h / 2, text=tr("eco_nodata"), fill="#888")
        return
    pl, pr, pt, pb = 70, 16, 14, 34
    top = max(values) or 1
    n = len(values)

    def xy(i, v):
        x = pl + (w - pl - pr) * (i / float(max(1, n - 1)))
        y = h - pb - (h - pt - pb) * (v / float(top))
        return x, y
    for k in range(5):
        v = top * k / 4.0
        _x, y = xy(0, v)
        cv.create_line(pl, y, w - pr, y, fill="#e4e4e4")
        cv.create_text(pl - 6, y, text=_short(v), anchor="e", fill="#666", font=("Segoe UI", 8))
    step = max(1, n // 8)
    for i in range(0, n, step):
        x, _y = xy(i, 0)
        cv.create_text(x, h - pb + 12, text=labels[i][5:] if len(labels[i]) >= 10 else labels[i], fill="#666",
                       font=("Segoe UI", 8))
    pts = [c for i, v in enumerate(values) for c in xy(i, v)]
    if len(pts) >= 4:
        cv.create_line(*pts, fill=color, width=2)
    marks = set(marks)
    for i, v in enumerate(values):
        x, y = xy(i, v)
        bad = labels[i] in marks
        r = 4 if bad else 2
        cv.create_oval(x - r, y - r, x + r, y + r, fill="#b22222" if bad else color, outline="")


def _short(v):
    v = float(v)
    for div, suf in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if abs(v) >= div:
            return ("%.1f" % (v / div)).rstrip("0").rstrip(".") + suf
    return "%d" % v


class EconomyLog:
    def __init__(self, root, db):
        self.db = db
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("eco_title"))
        w.geometry("1180x720")
        tk.Label(w, text=tr("eco_hint"), fg="#555", anchor="w", justify="left", wraplength=1140).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("eco_days")).pack(side="left")
        self.days = ttk.Combobox(top, state="readonly", width=6, values=("14", "30", "60", "90"))
        self.days.set("30")
        self.days.pack(side="left", padx=4)
        tk.Button(top, text=tr("gm_refresh"), command=self.load).pack(side="left", padx=6)
        tk.Button(top, text=tr("ih_names"), command=self.names).pack(side="left")
        self.status = tk.Label(top, text="", fg="#555", anchor="w")
        self.status.pack(side="left", padx=10)
        nb = self.nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=10, pady=6)
        # --- acciones
        a = tk.Frame(nb)
        nb.add(a, text=tr("eco_tab_actions"))
        cols = ("t", "name", "total", "avg", "last", "alert")
        self.tv = ttk.Treeview(a, columns=cols, show="headings", height=8, selectmode="browse")
        for c, txt, wd in (("t", "ActionType", 80), ("name", tr("tl_col_name"), 220), ("total", tr("eco_total"), 90),
                           ("avg", tr("eco_avg"), 90), ("last", tr("eco_last"), 90), ("alert", tr("eco_alert"), 420)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "alert")
        self.tv.tag_configure("bad", foreground="#b22222")
        self.tv.pack(fill="x")
        self.tv.bind("<<TreeviewSelect>>", lambda _e: self.pick())
        mid = tk.Frame(a)
        mid.pack(fill="both", expand=True, pady=4)
        self.cv = tk.Canvas(mid, bg="white", height=220, highlightthickness=1, highlightbackground="#ccc")
        self.cv.pack(side="left", fill="both", expand=True)
        self.items = ttk.Treeview(mid, columns=("id", "name", "n", "sum"), show="headings", height=10)
        for c, txt, wd in (("id", "ItemID", 70), ("name", tr("tl_col_name"), 200), ("n", tr("ih_times"), 70),
                           ("sum", tr("eco_amount"), 80)):
            self.items.heading(c, text=txt, anchor="w")
            self.items.column(c, width=wd, anchor="w")
        self.items.pack(side="left", fill="y", padx=(6, 0))
        self.items.bind("<Double-1>", lambda _e: self.item_history())
        # --- oro
        g = tk.Frame(nb)
        nb.add(g, text=tr("eco_tab_gold"))
        self.gcv = tk.Canvas(g, bg="white", height=300, highlightthickness=1, highlightbackground="#ccc")
        self.gcv.pack(fill="both", expand=True)
        self.ginfo = tk.Label(g, text="", anchor="w", justify="left", wraplength=1100)
        self.ginfo.pack(fill="x", pady=4)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=(0, 8))
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.per_type = {}
        self.day_list = []
        self.load()

    def names(self):
        from .itemlog import ActionNames
        ActionNames(self.w, self.db, self.fill)

    def load(self):
        days = int(self.days.get())
        self.status.config(text=tr("loading"), fg="#555")

        def work():
            rows = self.gm.actions_per_day(days)
            gold = take_gold(self.gm)
            return rows, gold
        _bg(self.w, work, self._loaded, lambda m: self.status.config(text=m, fg="#b01818"))

    def _loaded(self, res):
        rows, gold = res
        days = int(self.days.get())
        today = datetime.date.today()
        self.day_list = [(today - datetime.timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
        self.per_type = {}
        for d, t, n in rows:
            self.per_type.setdefault(t, {})[d] = n
        self.fill()
        self.status.config(text=tr("eco_loaded", len(self.per_type), len(rows)), fg="#555")
        self.show_gold(gold)

    def series(self, t):
        got = self.per_type.get(t, {})
        return [(d, got.get(d, 0)) for d in self.day_list]

    def fill(self):
        sel = self.tv.selection()
        self.tv.delete(*self.tv.get_children())
        order = sorted(self.per_type, key=lambda t: -sum(self.per_type[t].values()))
        for t in order:
            s = self.series(t)
            total = sum(n for _d, n in s)
            sp = spikes(s)
            alert = "; ".join(tr("eco_spike", d[5:], n, int(normal)) for d, n, normal in sp[-3:])
            self.tv.insert("", "end", iid=str(t), tags=("bad",) if sp else (),
                           values=(t, action_name(t), total, "%.0f" % (total / float(max(1, len(s)))),
                                   s[-1][1] if s else 0, alert))
        if sel and self.tv.exists(sel[0]):
            self.tv.selection_set(sel[0])
        elif order:
            self.tv.selection_set(str(order[0]))

    def pick(self):
        sel = self.tv.selection()
        if not sel:
            return
        t = int(sel[0])
        s = self.series(t)
        self.w.update_idletasks()
        line_chart(self.cv, [d for d, _n in s], [n for _d, n in s], marks=[d for d, _n, _x in spikes(s)])
        days = int(self.days.get())

        def work():
            top = self.gm.action_top_items(t, days)
            names = {}
            ids = [x[0] for x in top if x[0]]
            if ids and self.gm.has(gmdb.ITEMS, "ItemID", "ItemName"):
                q = "SELECT [ItemID], [ItemName] FROM %s WHERE [ItemID] IN (%s)" % (
                    gmdb.T(gmdb.ITEMS), ", ".join(str(int(i)) for i in ids))
                names = {int(a): str(b or "").strip() for a, b in self.gm.q(q)[1]}
            return top, names

        def done(res):
            top, names = res
            self.items.delete(*self.items.get_children())
            for i, (iid, n, sm) in enumerate(top):
                self.items.insert("", "end", iid=str(i), values=(iid, names.get(iid, ""), n, sm or ""))
        _bg(self.w, work, done, lambda m: self.status.config(text=m, fg="#b01818"))

    def item_history(self):
        sel = self.items.selection()
        if not sel:
            return
        iid = self.items.item(sel[0])["values"][0]
        from .itemlog import ItemHistory
        ItemHistory(self.w, self.db, item_id=iid)

    def show_gold(self, now_gold):
        pts = gold_points()
        self.w.update_idletasks()
        jumps = gold_jumps(pts)
        line_chart(self.gcv, [d[:10] for d, _g in pts], [g for _d, g in pts], color="#c09020",
                   marks=[d1[:10] for _d0, d1, _a, _b in jumps])
        lines = []
        if now_gold is not None:
            lines.append(tr("eco_gold_now", "{:,}".format(now_gold).replace(",", ".")))
        if len(pts) < 2:
            lines.append(tr("eco_gold_few"))
        for d0, d1, a, b in jumps[-5:]:
            lines.append(tr("eco_gold_jump", d0, d1, (b - a) * 100.0 / a))
        self.ginfo.config(text="\n".join(lines), fg="#b22222" if jumps else "#333")
