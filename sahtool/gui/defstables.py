# -*- coding: utf-8 -*-
"""Tablas de PS_GameDefs que ps_game lee al arrancar (idea de GX Studio, defs_tables / starter_items, adaptada a
SQL Server y a las tablas del Shaiya original):

  StatusDefs     HP / SP / MP base de cada clase en cada nivel (Level, Job, HP, SP, MP)
  ExpDefs        experiencia de cada nivel en cada modo (Level, Grow, Exp)
  BaseItemsDefs  items con los que empieza un personaje nuevo (Family, Job, ItemID, Type, TypeID, Count, Slot, Quality)

Los cambios se guardan con el mismo sistema que el panel de GM: SQL que se ve antes, transaccion y copia para
deshacer. ps_game las lee al arrancar: hay que reiniciarlo."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from ..i18n import tr
from .. import gmdb

GF = "PS_GameDefs"
STATUS = (GF, "StatusDefs")
EXP = (GF, "ExpDefs")
BASE = (GF, "BaseItemsDefs")
JOBS = [gmdb.JOBS[i] for i in range(6)]
# razas y clases que se pueden crear (el resto de las combinaciones no existe en el juego)
PLAYABLE = {0: (0, 1, 5), 1: (2, 3, 4), 2: (2, 4, 5), 3: (0, 1, 3)}


def T(t):
    return "[%s].[dbo].[%s]" % t


def _int(v):
    try:
        return int(str(v).replace(".", "").replace(",", "").strip())
    except ValueError:
        raise ValueError(tr("dt_bad_num", v))


def looks_cumulative(values):
    """True si la experiencia casi nunca baja de un nivel al siguiente y crece mucho (total acumulado)."""
    v = [x for x in values if x is not None]
    if len(v) < 3:
        return False
    up = sum(1 for a, b in zip(v, v[1:]) if b >= a)          # tolera algun nivel mal cargado
    return up >= 0.9 * (len(v) - 1) and v[-1] > 4 * max(1, v[len(v) // 2])


def per_level_formula(start, step, level):
    return int(start) + int(step) * (int(level) - 1)


class DefsTables:
    def __init__(self, app, db):
        from .gmpanel import _bg
        self.app, self.gm, self._bg = app, gmdb.Gm(db), _bg
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("dt_title"))
        w.geometry("980x680")
        tk.Label(w, text=tr("dt_hint"), fg="#555", anchor="w", justify="left", wraplength=940).pack(
            fill="x", padx=10, pady=(8, 2))
        self.nb = ttk.Notebook(w)
        self.nb.pack(fill="both", expand=True, padx=8, pady=6)
        self.status = StatusTab(self, self.nb)
        self.exp = ExpTab(self, self.nb)
        self.base = BaseItemsTab(self, self.nb)
        w.bind("<Escape>", lambda _e: w.destroy())

    def run(self, plan, what, done):
        from .gmpanel import run_gm
        if not plan:
            messagebox.showinfo(tr("dt_title"), tr("dt_nothing"), parent=self.w)
            return
        run_gm(self.w, self.gm, plan, what, lambda n: done(), title=tr("dt_title"))


class _Grid:
    """Treeview con celdas editables (doble clic). rows = lista de listas; editable = indices de columna."""

    def __init__(self, parent, heads, editable, on_edit):
        fr = tk.Frame(parent)
        fr.pack(fill="both", expand=True)
        self.tv = tv = ttk.Treeview(fr, columns=[str(i) for i in range(len(heads))], show="headings",
                                    selectmode="extended")
        for i, (h, wd) in enumerate(heads):
            tv.heading(str(i), text=h, anchor="w")
            tv.column(str(i), width=wd, anchor="e" if i else "w", stretch=i == len(heads) - 1)
        sb = ttk.Scrollbar(fr, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        tv.tag_configure("edited", background="#fff4c2")
        tv.tag_configure("bad", foreground="#c00000")
        self.editable, self.on_edit = editable, on_edit
        tv.bind("<Double-1>", self._edit)

    def _edit(self, ev):
        tv = self.tv
        iid, col = tv.identify_row(ev.y), tv.identify_column(ev.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        if ci not in self.editable:
            return
        x, y, wd, ht = tv.bbox(iid, col)
        var = tk.StringVar(value=tv.set(iid, str(ci)))
        e = tk.Entry(tv, textvariable=var, justify="right")
        e.place(x=x, y=y, width=max(wd, 80), height=ht)
        e.focus_set()
        e.select_range(0, "end")

        def done(_e=None, keep=True):
            val = var.get()
            e.destroy()
            if keep:
                try:
                    self.on_edit(iid, ci, val)
                except ValueError as ex:
                    messagebox.showerror(tr("dt_title"), str(ex), parent=tv)
        e.bind("<Return>", done)
        e.bind("<FocusOut>", done)
        e.bind("<Escape>", lambda _e: done(keep=False))


# ------------------------------------------------------------------ StatusDefs
class StatusTab:
    COLS = ("HP", "SP", "MP")

    def __init__(self, top, nb):
        self.top = top
        f = tk.Frame(nb)
        nb.add(f, text="StatusDefs (HP / SP / MP)")
        bar = tk.Frame(f)
        bar.pack(fill="x", pady=4)
        tk.Label(bar, text=tr("dt_class")).pack(side="left")
        self.job = ttk.Combobox(bar, values=JOBS, state="readonly", width=22)
        self.job.current(0)
        self.job.pack(side="left", padx=4)
        self.job.bind("<<ComboboxSelected>>", lambda _e: self.fill())
        tk.Button(bar, text=tr("dt_formula"), command=self.formula).pack(side="left", padx=(12, 0))
        tk.Button(bar, text=tr("dt_mult"), command=self.multiply).pack(side="left", padx=4)
        tk.Button(bar, text=tr("dt_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="right")
        tk.Button(bar, text=tr("dt_reload"), command=self.load).pack(side="right", padx=4)
        self.info = tk.Label(f, text=tr("loading"), fg="#555", anchor="w", justify="left", wraplength=920)
        self.info.pack(fill="x")
        self.grid = _Grid(f, [(tr("we_level"), 70), ("HP", 120), ("SP", 120), ("MP", 120), (tr("dt_note"), 300)],
                          (1, 2, 3), self.edit)
        self.rows, self.orig = {}, {}
        self.load()

    def load(self):
        gm = self.top.gm

        def get():
            gm.need(STATUS, "Level", "Job", "HP", "SP", "MP")
            return gm.q("SELECT [Level], [Job], [HP], [SP], [MP] FROM %s ORDER BY [Job], [Level]" % T(STATUS))[1]

        def done(rows):
            self.rows = {(int(lv), int(j)): [int(hp or 0), int(sp or 0), int(mp or 0)] for lv, j, hp, sp, mp in rows}
            self.orig = {k: list(v) for k, v in self.rows.items()}
            self.fill()
        self.top._bg(self.top.w, get, done, lambda m: self.info.config(text=m, fg="#b22"))

    def jid(self):
        return max(0, self.job.current())

    def fill(self):
        tv = self.grid.tv
        tv.delete(*tv.get_children())
        j = self.jid()
        levels = sorted(lv for lv, jj in self.rows if jj == j)
        for lv in levels:
            v = self.rows[(lv, j)]
            note = ""
            prev = self.rows.get((lv - 1, j))
            if prev and any(a < b for a, b in zip(v, prev)):
                note = tr("dt_drop")
            tv.insert("", "end", iid="%d" % lv, values=[lv] + v + [note],
                      tags=(("edited",) if v != self.orig.get((lv, j)) else ()) + (("bad",) if note else ()))
        ch = sum(1 for k, v in self.rows.items() if v != self.orig.get(k))
        self.info.config(text=tr("dt_status_info", len(levels), levels[-1] if levels else 0, ch), fg="#555")

    def edit(self, iid, ci, val):
        n = _int(val)
        if not 0 <= n <= 2 ** 31 - 1:
            raise ValueError(tr("dt_bad_num", val))
        self.rows[(int(iid), self.jid())][ci - 1] = n
        self.fill()

    def _levels_of(self, jobs):
        return sorted({lv for lv, j in self.rows if j in jobs})

    def formula(self):
        """Valor = inicio + paso x (nivel - 1), en las clases y los niveles elegidos."""
        d = tk.Toplevel(self.top.w)
        d.title(tr("dt_formula"))
        d.transient(self.top.w)
        tk.Label(d, text=tr("dt_formula_hint"), fg="#555", justify="left", wraplength=460).grid(
            row=0, column=0, columnspan=4, sticky="w", padx=10, pady=(8, 4))
        jv = []
        for i, name in enumerate(JOBS):
            v = tk.BooleanVar(value=i == self.jid())
            tk.Checkbutton(d, text=name, variable=v).grid(row=1 + i // 3, column=i % 3, sticky="w", padx=10)
            jv.append(v)
        ent = {}
        for k, c in enumerate(self.COLS):
            tk.Label(d, text=c).grid(row=4 + k, column=0, sticky="e", padx=(10, 4))
            a, b = tk.StringVar(), tk.StringVar()
            tk.Label(d, text=tr("dt_start")).grid(row=4 + k, column=1, sticky="e")
            tk.Entry(d, textvariable=a, width=10).grid(row=4 + k, column=2, sticky="w")
            tk.Label(d, text=tr("dt_step")).grid(row=4 + k, column=3, sticky="e")
            tk.Entry(d, textvariable=b, width=10).grid(row=4 + k, column=4, sticky="w", padx=(0, 10))
            ent[c] = (a, b)
        rng = tk.Frame(d)
        rng.grid(row=8, column=0, columnspan=5, sticky="w", padx=10, pady=6)
        lo, hi = tk.StringVar(value="1"), tk.StringVar(value="")
        tk.Label(rng, text=tr("dt_from_lv")).pack(side="left")
        tk.Entry(rng, textvariable=lo, width=5).pack(side="left", padx=4)
        tk.Label(rng, text=tr("dt_to_lv")).pack(side="left")
        tk.Entry(rng, textvariable=hi, width=5).pack(side="left", padx=4)

        def apply():
            try:
                jobs = [i for i, v in enumerate(jv) if v.get()]
                rules = {}
                for c, (a, b) in ent.items():
                    if a.get().strip() or b.get().strip():
                        rules[c] = (_int(a.get() or 0), _int(b.get() or 0))
                l0 = _int(lo.get() or 1)
                l1 = _int(hi.get()) if hi.get().strip() else 10 ** 6
                if not jobs or not rules:
                    raise ValueError(tr("dt_formula_need"))
                new = {}
                for (lv, j), v in self.rows.items():
                    if j in jobs and l0 <= lv <= l1:
                        v = list(v)
                        for c, (s, st) in rules.items():
                            x = per_level_formula(s, st, lv)
                            if not 0 <= x <= 2 ** 31 - 1:
                                raise ValueError(tr("dt_out_range", c, lv, x))
                            v[self.COLS.index(c)] = x
                        new[(lv, j)] = v
            except ValueError as e:
                messagebox.showerror(tr("dt_formula"), str(e), parent=d)
                return
            self.rows.update(new)
            d.destroy()
            self.fill()
        bar = tk.Frame(d)
        bar.grid(row=9, column=0, columnspan=5, sticky="e", padx=10, pady=(0, 10))
        tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
        tk.Button(bar, text=tr("dt_apply"), font=("MS Sans Serif", 9, "bold"), command=apply).pack(side="right",
                                                                                                 padx=6)

    def multiply(self):
        sel = self.grid.tv.selection() or self.grid.tv.get_children()
        f = simpledialog.askfloat(tr("dt_mult"), tr("dt_mult_ask", len(sel)), parent=self.top.w, minvalue=0.0,
                                  maxvalue=1000.0, initialvalue=1.1)
        if not f:
            return
        j = self.jid()
        for iid in sel:
            v = self.rows[(int(iid), j)]
            self.rows[(int(iid), j)] = [min(2 ** 31 - 1, int(round(x * f))) for x in v]
        self.fill()

    def save(self):
        plan = []
        for (lv, j), v in sorted(self.rows.items()):
            if v != self.orig.get((lv, j)):
                plan.append(("UPDATE %s SET [HP] = ?, [SP] = ?, [MP] = ? WHERE [Level] = ? AND [Job] = ?" % T(STATUS),
                             v + [lv, j]))
        self.top.run(plan, "StatusDefs · %d" % len(plan), self.load)


# ------------------------------------------------------------------ ExpDefs
class ExpTab:
    def __init__(self, top, nb):
        self.top = top
        f = tk.Frame(nb)
        nb.add(f, text="ExpDefs (%s)" % tr("dt_exp"))
        bar = tk.Frame(f)
        bar.pack(fill="x", pady=4)
        tk.Label(bar, text=tr("xc_grow")).pack(side="left")
        self.grow = ttk.Combobox(bar, state="readonly", width=14)
        self.grow.pack(side="left", padx=4)
        self.grow.bind("<<ComboboxSelected>>", lambda _e: self.fill())
        tk.Button(bar, text=tr("dt_mult"), command=self.multiply).pack(side="left", padx=(12, 0))
        tk.Button(bar, text=tr("dt_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="right")
        tk.Button(bar, text=tr("dt_reload"), command=self.load).pack(side="right", padx=4)
        self.info = tk.Label(f, text=tr("loading"), fg="#555", anchor="w", justify="left", wraplength=920)
        self.info.pack(fill="x")
        self.grid = _Grid(f, [(tr("we_level"), 70), (tr("dt_exp").capitalize(), 160), (tr("dt_exp_other"), 160),
                              (tr("dt_note"), 300)], (1,), self.edit)
        self.rows, self.orig, self.grows = {}, {}, []
        self.load()

    def load(self):
        gm = self.top.gm

        def get():
            gm.need(EXP, "Level", "Grow", "Exp")
            return gm.q("SELECT [Level], [Grow], [Exp] FROM %s ORDER BY [Grow], [Level]" % T(EXP))[1]

        def done(rows):
            self.rows = {(int(lv), int(g)): int(e or 0) for lv, g, e in rows}
            self.orig = dict(self.rows)
            self.grows = sorted({g for _lv, g in self.rows})
            names = {0: "0 · Easy", 1: "1 · Normal", 2: "2 · Hard", 3: "3 · Ultimate"}
            self.grow.config(values=[names.get(g, str(g)) for g in self.grows])
            if self.grows and not self.grow.get():
                self.grow.current(0)
            self.fill()
        self.top._bg(self.top.w, get, done, lambda m: self.info.config(text=m, fg="#b22"))

    def gid(self):
        i = self.grow.current()
        return self.grows[i] if 0 <= i < len(self.grows) else (self.grows[0] if self.grows else 0)

    def fill(self):
        tv = self.grid.tv
        tv.delete(*tv.get_children())
        g = self.gid()
        levels = sorted(lv for lv, gg in self.rows if gg == g)
        vals = [self.rows[(lv, g)] for lv in levels]
        cum = looks_cumulative([self.orig.get((lv, g)) for lv in levels])
        self.grid.tv.heading("2", text=tr("dt_exp_step") if cum else tr("dt_exp_total"))
        total = 0
        bad = 0
        for i, lv in enumerate(levels):
            v = vals[i]
            other = v - vals[i - 1] if cum and i else v if cum else total + v
            total += v
            note = ""
            if cum and i and v < vals[i - 1]:
                note = tr("dt_exp_drop")
                bad += 1
            tv.insert("", "end", iid=str(lv), values=(lv, "{:,}".format(v), "{:,}".format(other), note),
                      tags=(("edited",) if v != self.orig.get((lv, g)) else ()) + (("bad",) if note else ()))
        ch = sum(1 for k, v in self.rows.items() if v != self.orig.get(k))
        self.info.config(text=tr("dt_exp_info", len(levels), tr("dt_exp_cum") if cum else tr("dt_exp_per"), ch) +
                         ("   " + tr("dt_exp_bad", bad) if bad else ""), fg="#b22" if bad else "#555")

    def edit(self, iid, ci, val):
        n = _int(val)
        if not 0 <= n <= 2 ** 63 - 1:
            raise ValueError(tr("dt_bad_num", val))
        self.rows[(int(iid), self.gid())] = n
        self.fill()

    def multiply(self):
        sel = self.grid.tv.selection() or self.grid.tv.get_children()
        f = simpledialog.askfloat(tr("dt_mult"), tr("dt_mult_ask", len(sel)), parent=self.top.w, minvalue=0.0,
                                  maxvalue=1000.0, initialvalue=1.1)
        if not f:
            return
        g = self.gid()
        for iid in sel:
            self.rows[(int(iid), g)] = int(round(self.rows[(int(iid), g)] * f))
        self.fill()

    def save(self):
        plan = [("UPDATE %s SET [Exp] = ? WHERE [Level] = ? AND [Grow] = ?" % T(EXP), [v, lv, g])
                for (lv, g), v in sorted(self.rows.items()) if v != self.orig.get((lv, g))]
        self.top.run(plan, "ExpDefs · %d" % len(plan), self.load)


# ------------------------------------------------------------------ BaseItemsDefs
class BaseItemsTab:
    def __init__(self, top, nb):
        self.top = top
        f = tk.Frame(nb)
        nb.add(f, text="BaseItemsDefs (%s)" % tr("dt_starter"))
        bar = tk.Frame(f)
        bar.pack(fill="x", pady=4)
        tk.Label(bar, text=tr("dt_race")).pack(side="left")
        self.race = ttk.Combobox(bar, values=[gmdb.FAMILIES[i] for i in range(4)], state="readonly", width=12)
        self.race.current(0)
        self.race.pack(side="left", padx=4)
        self.race.bind("<<ComboboxSelected>>", lambda _e: self._jobs())
        tk.Label(bar, text=tr("dt_class")).pack(side="left", padx=(8, 0))
        self.job = ttk.Combobox(bar, state="readonly", width=20)
        self.job.pack(side="left", padx=4)
        self.job.bind("<<ComboboxSelected>>", lambda _e: self.fill())
        tk.Button(bar, text=tr("dt_add_item"), command=self.add).pack(side="left", padx=(12, 0))
        tk.Button(bar, text=tr("dt_del_item"), command=self.remove).pack(side="left", padx=4)
        tk.Button(bar, text=tr("dt_copy_to"), command=self.copy_to).pack(side="left", padx=4)
        tk.Button(bar, text=tr("dt_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="right")
        tk.Button(bar, text=tr("dt_reload"), command=self.load).pack(side="right", padx=4)
        self.info = tk.Label(f, text=tr("loading"), fg="#555", anchor="w", justify="left", wraplength=920)
        self.info.pack(fill="x")
        self.grid = _Grid(f, [("ItemID", 80), (tr("dt_name"), 240), ("Count", 70), ("Slot", 70), ("Quality", 80),
                              (tr("dt_note"), 260)], (2, 3, 4), self.edit)
        self.cols, self.groups, self.orig, self.names, self.quality, self.ident = [], {}, {}, {}, {}, set()
        self._jobs()
        self.load()

    def _jobs(self):
        fam = max(0, self.race.current())
        jobs = PLAYABLE.get(fam, range(6))
        self.job_ids = list(jobs)
        self.job.config(values=[gmdb.JOBS[j] for j in jobs])
        self.job.current(0)
        self.fill()

    def key(self):
        fam = max(0, self.race.current())
        j = self.job_ids[max(0, self.job.current())] if getattr(self, "job_ids", None) else 0
        return fam, j

    def load(self):
        gm = self.top.gm

        def get():
            gm.need(BASE, "Family", "Job", "ItemID")
            cols, rows = gm.q("SELECT * FROM %s" % T(BASE))
            names, qual = {}, {}
            if gm.has(gmdb.ITEMS, "ItemID", "ItemName"):
                ids = sorted({int(r[[c.lower() for c in cols].index("itemid")]) for r in rows})
                for i in range(0, len(ids), 500):
                    part = ids[i:i + 500]
                    q = "SELECT [ItemID], [ItemName]%s FROM %s WHERE [ItemID] IN (%s)" % (
                        ", [Quality]" if gm.has(gmdb.ITEMS, "Quality") else "", gmdb.T(gmdb.ITEMS),
                        ",".join(str(x) for x in part))
                    for r in gm.q(q)[1]:
                        names[int(r[0])] = str(r[1] or "").strip()
                        if len(r) > 2:
                            qual[int(r[0])] = int(r[2] or 0)
            ident = set()
            try:                                    # columnas IDENTITY: no se escriben en el INSERT
                ident = {str(r[0]).lower() for r in gm.q(
                    "SELECT [name] FROM [PS_GameDefs].sys.identity_columns "
                    "WHERE [object_id] = OBJECT_ID('PS_GameDefs.dbo.BaseItemsDefs')")[1]}
            except Exception:  # noqa
                pass
            return cols, rows, names, qual, ident

        def done(res):
            cols, rows, self.names, self.quality, self.ident = res
            self.cols = list(cols)
            low = [c.lower() for c in cols]
            self.groups = {}
            for r in rows:
                d = {c: v for c, v in zip(cols, r)}
                k = (int(r[low.index("family")]), int(r[low.index("job")]))
                self.groups.setdefault(k, []).append(d)
            self.orig = {k: [dict(x) for x in v] for k, v in self.groups.items()}
            self.fill()
        self.top._bg(self.top.w, get, done, lambda m: self.info.config(text=m, fg="#b22"))

    def _get(self, d, name, default=0):
        for c, v in d.items():
            if c.lower() == name.lower():
                return v
        return default

    def _set(self, d, name, value):
        for c in list(d):
            if c.lower() == name.lower():
                d[c] = value
                return
        real = next((c for c in self.cols if c.lower() == name.lower()), None)
        if real:
            d[real] = value

    def fill(self):
        tv = self.grid.tv
        tv.delete(*tv.get_children())
        k = self.key()
        rows = self.groups.get(k, [])
        for i, d in enumerate(rows):
            iid = int(self._get(d, "ItemID") or 0)
            note = "" if iid in self.names or not self.names else tr("dt_no_item")
            tv.insert("", "end", iid=str(i), values=(iid, self.names.get(iid, ""), self._get(d, "Count", ""),
                                                      self._get(d, "Slot", ""), self._get(d, "Quality", ""), note),
                      tags=("bad",) if note else ())
        dirty = [kk for kk in set(self.groups) | set(self.orig) if self.groups.get(kk, []) != self.orig.get(kk, [])]
        self.info.config(text=tr("dt_base_info", len(rows), len(dirty)), fg="#555")

    def edit(self, iid, ci, val):
        d = self.groups[self.key()][int(iid)]
        col = {2: "Count", 3: "Slot", 4: "Quality"}[ci]
        n = _int(val)
        if not 0 <= n <= 65535:
            raise ValueError(tr("dt_bad_num", val))
        self._set(d, col, n)
        self.fill()

    def add(self):
        s = simpledialog.askstring(tr("dt_add_item"), tr("dt_add_ask"), parent=self.top.w)
        if not s:
            return
        try:
            iid = _int(s)
        except ValueError as e:
            messagebox.showerror(tr("dt_add_item"), str(e), parent=self.top.w)
            return
        gm = self.top.gm

        def get():
            if not gm.has(gmdb.ITEMS, "ItemID"):
                return None
            return gm.item_row(iid)

        def done(row):
            if row is None and gm.has(gmdb.ITEMS, "ItemID"):
                messagebox.showerror(tr("dt_add_item"), tr("dt_no_item_id", iid), parent=self.top.w)
                return
            low = {str(k).lower(): v for k, v in (row or {}).items()}
            fam, job = self.key()
            d = {c: 0 for c in self.cols}
            for c, v in (("Family", fam), ("Job", job), ("ItemID", iid), ("Type", iid // 1000),
                         ("TypeID", iid % 1000), ("Count", 1), ("Slot", 0),
                         ("Quality", int(low.get("quality") or 0))):
                self._set(d, c, v)
            self.names[iid] = str(low.get("itemname") or "").strip()
            self.groups.setdefault((fam, job), []).append(d)
            self.fill()
        self.top._bg(self.top.w, get, done, lambda m: messagebox.showerror(tr("dt_add_item"), m, parent=self.top.w))

    def remove(self):
        sel = sorted((int(i) for i in self.grid.tv.selection()), reverse=True)
        rows = self.groups.get(self.key(), [])
        for i in sel:
            del rows[i]
        self.fill()

    def copy_to(self):
        """Los items de esta raza y clase pasan a ser los de otra (reemplaza los que tenia)."""
        src = self.key()
        d = tk.Toplevel(self.top.w)
        d.title(tr("dt_copy_to"))
        d.transient(self.top.w)
        tk.Label(d, text=tr("dt_copy_hint"), justify="left", wraplength=420).pack(padx=10, pady=(8, 4), anchor="w")
        vs = []
        for fam, jobs in PLAYABLE.items():
            for j in jobs:
                if (fam, j) == src:
                    continue
                v = tk.BooleanVar(value=False)
                tk.Checkbutton(d, text="%s · %s" % (gmdb.FAMILIES[fam], gmdb.JOBS[j]), variable=v).pack(
                    anchor="w", padx=14)
                vs.append(((fam, j), v))

        def ok():
            for (fam, j), v in vs:
                if v.get():
                    new = []
                    for row in self.groups.get(src, []):
                        x = dict(row)
                        self._set(x, "Family", fam)
                        self._set(x, "Job", j)
                        new.append(x)
                    self.groups[(fam, j)] = new
            d.destroy()
            self.fill()
        bar = tk.Frame(d)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
        tk.Button(bar, text=tr("dt_apply"), font=("MS Sans Serif", 9, "bold"), command=ok).pack(side="right", padx=6)

    def save(self):
        """Por cada raza y clase cambiada: se borran sus filas y se escriben las de la ventana."""
        plan = []
        for k in sorted(set(self.groups) | set(self.orig)):
            if self.groups.get(k, []) == self.orig.get(k, []):
                continue
            fam_c = next(c for c in self.cols if c.lower() == "family")
            job_c = next(c for c in self.cols if c.lower() == "job")
            plan.append(("DELETE FROM %s WHERE [%s] = ? AND [%s] = ?" % (T(BASE), fam_c, job_c), [k[0], k[1]]))
            for d in self.groups.get(k, []):
                cols = [c for c in self.cols if c in d and d[c] is not None and c.lower() not in self.ident]
                plan.append(("INSERT INTO %s (%s) VALUES (%s)" % (T(BASE), ", ".join("[%s]" % c for c in cols),
                                                                  ", ".join("?" * len(cols))),
                             [d[c] for c in cols]))
        self.top.run(plan, "BaseItemsDefs · %d" % len(plan), self.load)
