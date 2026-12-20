# -*- coding: utf-8 -*-
"""Ventana de un monstruo (Monster.SData del cliente), como la de GX Studio: modelo por nombre (monster.MON) con
vista 3D, nivel / vida / elemento / tamano, movimiento, los 3 ataques con el nombre de la habilidad
(NpcSkill.SData; 0 = ataque normal) y, si hay sesion de base abierta, lo que dice el servidor (Mobs) y sus drops
(MobItems) con el nombre de los items de cada grado. El MobID es el numero de fila."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata import forms
from ..sdata.schema import show
from .rowform import RowForm
from .refs import ClientRefs


class MobModels:
    _cache = {}

    def __init__(self, sah):
        self.sah, self.names, self.path = sah, [], None
        if sah is None:
            return
        try:
            from .model3d_view import ModelViewer
            from ..model3d.tables import MonCatalog
            assets = ModelViewer.assets_for(sah)
            self.path = assets.resolve("Monster/monster.MON") or assets.find("monster.MON", ("Monster",))
            if self.path:
                self.names = [(r.display_name or "") for r in MonCatalog(assets.read(self.path)).records]
        except Exception:  # noqa
            self.names = []

    @classmethod
    def of(cls, sah):
        hit = cls._cache.get(id(sah))
        if hit is None or hit.sah is not sah:
            hit = cls._cache[id(sah)] = cls(sah)
        return hit

    def label(self, i):
        nm = self.names[i] if 0 <= i < len(self.names) else ""
        return "%d · %s" % (i, nm) if nm else str(i)


class MonsterForm(RowForm):
    def __init__(self, editor, table, row, on_ok, parent=None):
        self.mob = next((i for i, (_m, r) in enumerate(table.rows) if r is row), None)
        RowForm.__init__(self, editor, table, row, on_ok, "%s — %s · %s" % (
            tr("mf_title"), self.mob if self.mob is not None else "?", show(row.get("MobName", ""))), parent,
            "1080x720")
        self.refs = ClientRefs.of(editor.sah)
        self.mm = MobModels.of(editor.sah)
        self.buttons()
        body = tk.Frame(self.w)
        body.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        left = tk.Frame(body)
        left.pack(side="left", fill="y")
        right = tk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        g = tk.Frame(left)
        g.pack(fill="x")
        tk.Label(g, text=tr("npc_name")).grid(row=0, column=0, sticky="e")
        self.entry(g, "MobName", 34, justify="left").grid(row=0, column=1, columnspan=3, sticky="w", padx=4, pady=2)
        tk.Label(g, text="MobID %s" % self.mob, fg="#666").grid(row=0, column=4, sticky="w", padx=6)
        tk.Label(g, text=tr("npc_model")).grid(row=1, column=0, sticky="e")
        cur = self.value("ModelId", 0)
        n = max(len(self.mm.names), cur + 1)
        self.model = ttk.Combobox(g, width=32, values=[self.mm.label(i) for i in range(n)])
        self.model.set(self.mm.label(cur))
        self.model.grid(row=1, column=1, columnspan=3, sticky="w", padx=4, pady=2)
        self.bound["ModelId"] = lambda: self.model.get().split("·")[0].strip()
        tk.Button(g, text=">>", width=4, command=self.view_3d).grid(row=1, column=4, sticky="w")

        st = tk.LabelFrame(left, text=tr("mf_stats"), padx=6, pady=4)
        st.pack(fill="x", pady=(8, 0))
        for r, (col, lab) in enumerate((("Level", tr("qf_level")), ("Hp", "HP"), ("Ai", "AI"),
                                        ("Size", tr("mf_size")), ("QuestItemId", tr("mf_qitem")))):
            tk.Label(st, text=lab).grid(row=r, column=0, sticky="e")
            self.entry(st, col, 9).grid(row=r, column=1, sticky="w", padx=4, pady=1)
        tk.Label(st, text=tr("mf_element")).grid(row=0, column=2, sticky="e", padx=(12, 0))
        self.combo(st, "Element", forms.E(forms.MOB_ELEMENTS), 12).grid(row=0, column=3, sticky="w", padx=4)
        tk.Label(st, text=tr("mf_scale")).grid(row=1, column=2, sticky="e", padx=(12, 0))
        self.combo(st, "Day", forms.E(forms.SCALES), 12).grid(row=1, column=3, sticky="w", padx=4)
        tk.Label(st, text=tr("mf_client_note"), fg="#666", justify="left", wraplength=420).grid(
            row=5, column=0, columnspan=4, sticky="w", pady=(4, 0))

        mv = tk.LabelFrame(left, text=tr("mf_move"), padx=6, pady=4)
        mv.pack(fill="x", pady=(8, 0))
        for c, (col, lab) in enumerate((("NormalTime", tr("mf_walk_ms")), ("NormalStep", tr("mf_step")),
                                        ("ChaseTime", tr("mf_chase_ms")), ("ChaseStep", tr("mf_step")))):
            tk.Label(mv, text=lab).grid(row=c // 2, column=(c % 2) * 2, sticky="e", padx=(8 if c % 2 else 0, 0))
            self.entry(mv, col, 7).grid(row=c // 2, column=(c % 2) * 2 + 1, sticky="w", padx=4, pady=1)

        at = tk.LabelFrame(left, text=tr("mf_attacks"), padx=6, pady=4)
        at.pack(fill="x", pady=(8, 0))
        skills = {0: tr("mf_basic")}
        skills.update(self.refs.npc_skills())
        ani = forms.E((tr("mf_ani_0"), tr("mf_ani_1"), tr("mf_ani_2"), tr("mf_ani_3")))
        for n in (1, 2, 3):
            tk.Label(at, text="%d" % n).grid(row=n, column=0, sticky="e")
            self.combo(at, "AttackType%d" % n, skills, 30).grid(row=n, column=1, sticky="w", padx=4, pady=1)
            self.combo(at, "AttackAni%d" % n, ani, 14).grid(row=n, column=2, sticky="w")
        if self.has("AttackPlus3"):
            tk.Label(at, text="AttackPlus3").grid(row=4, column=0, columnspan=2, sticky="e")
            self.entry(at, "AttackPlus3", 5).grid(row=4, column=2, sticky="w", pady=(2, 0))

        # servidor
        sv = tk.LabelFrame(right, text=tr("mf_server"), padx=6, pady=4)
        sv.pack(fill="both", expand=True)
        bar = tk.Frame(sv)
        bar.pack(fill="x")
        self.db_btn = tk.Button(bar, text=tr("mf_connect"), command=self.connect)
        self.db_btn.pack(side="right", anchor="n")
        self.db_lbl = tk.Label(bar, text="", fg="#555", anchor="w", justify="left", wraplength=340)
        self.db_lbl.pack(side="left", fill="x", expand=True)
        self.srv = tk.Frame(sv)
        self.srv.pack(fill="x", pady=(4, 0))
        self.srv_vars, self.srv_row, self.gm = {}, None, None
        sb2 = tk.Frame(sv)
        sb2.pack(fill="x", pady=(4, 0))
        self.save_btn = tk.Button(sb2, text=tr("mf_db_save") + "...", command=self.save_db, state="disabled")
        self.save_btn.pack(side="left")
        self.copy_btn = tk.Button(sb2, text=tr("mf_copy_client"), command=self.copy_client, state="disabled")
        self.copy_btn.pack(side="left", padx=6)
        tk.Button(sb2, text=tr("pm_btn"), command=self.place_on_map).pack(side="left", padx=6)
        tk.Label(sv, text=tr("mf_drops"), font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", pady=(8, 0))
        self.drops = ttk.Treeview(sv, columns=("slot", "grade", "rate", "items"), show="headings", height=9)
        for c, lab, wd in (("slot", "#", 30), ("grade", tr("mf_grade"), 60), ("rate", tr("mf_rate"), 70),
                           ("items", tr("mf_items"), 300)):
            self.drops.heading(c, text=lab, anchor="w")
            self.drops.column(c, width=wd, stretch=c == "items")
        self.drops.pack(fill="both", expand=True)
        db2 = tk.Frame(sv)
        db2.pack(fill="x", pady=(4, 0))
        if self.mob is not None:
            from .monster_extra import where_spawns, open_drops
            tk.Button(db2, text=tr("mx_where"), command=lambda: where_spawns(self.w, self.mob, show(
                self.row.get("MobName", "")), editor.sah)).pack(side="left")
            tk.Button(db2, text=tr("mf_edit_drops"), command=lambda: open_drops(self.w, self.mob)).pack(
                side="left", padx=6)
        self.load_db()

    # ------------------------------------------------------------ 3D
    def view_3d(self):
        try:
            m = int(self.model.get().split("·")[0].strip())
        except ValueError:
            return
        if not self.mm.path:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=self.w)
            return
        try:
            from .model3d_view import ModelViewer
            ModelViewer(self.w, self.ed.sah, self.mm.path, m)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)

    # ------------------------------------------------------------ base
    def connect(self):
        from .dbbrowser import DbBrowser
        DbBrowser(self.w, then=lambda db: self.load_db(db))

    def load_db(self, db=None):
        from .. import dbsession
        if self.mob is None:
            return
        if db is None:
            if not dbsession.active():
                self.db_lbl.config(text=tr("mf_no_db"))
                return
            from .dbbrowser import Db
            try:
                db = Db(dbsession.connect("PS_GameDefs"))
            except Exception as e:  # noqa
                self.db_lbl.config(text=str(e), fg="#b01818")
                return
        self.db_lbl.config(text=tr("mf_loading"), fg="#555")
        self.db_btn.pack_forget()
        from .. import gmdb
        from .gmpanel import _bg
        gm = self.gm = gmdb.Gm(db)
        mob = self.mob

        def work():
            row = None
            if gm.has(gmdb.MOBS, "MobID"):
                cols, rows = gm.q("SELECT * FROM %s WHERE [MobID] = ?" % gmdb.T(gmdb.MOBS), mob)
                row = dict(zip(cols, rows[0])) if rows else None
            drops = gm.drops(mob) if gm.has(gmdb.DROPS, "MobID", "ItemOrder", "Grade", "DropRate") else {}
            names = {g: [n for _i, n in gm.grade_items(g, 6)] for g, _r in drops.values() if g}
            return row, drops, names
        _bg(self.w, work, self._show_db, lambda m: self.db_lbl.config(text=m, fg="#b01818"))

    SRV_KEYS = ("Level", "HP", "Exp", "Money1", "Money2", "Attrib", "AI", "ChaseRange",
                "AttackType1", "Attack1", "AttackTime1", "Attackrange1",
                "AttackType2", "Attack2", "AttackTime2", "Attackrange2",
                "AttackType3", "Attack3", "AttackTime3", "Attackrange3")

    def _show_db(self, res):
        if not self.w.winfo_exists():
            return
        row, drops, names = res
        for c in self.srv.winfo_children():
            c.destroy()
        self.srv_vars, self.srv_row = {}, row
        if row is None:
            self.db_lbl.config(text=tr("mf_not_in_db", self.mob), fg="#a05a00")
        else:
            self.db_lbl.config(text=tr("mf_db_edit"), fg="#1a5e1a")
            skills = self.refs.npc_skills()
            low = {k.lower(): k for k in row}
            tk.Label(self.srv, text=show(row[low["mobname"]]) if "mobname" in low else "", anchor="w",
                     font=("Segoe UI", 9, "bold")).grid(row=0, column=0, columnspan=6, sticky="w")
            r = 1
            for n, key in enumerate(self.SRV_KEYS):
                k = low.get(key.lower())
                if k is None:
                    continue
                v = tk.StringVar(value="" if row[k] is None else show(row[k]))
                col = (r - 1) % 2 * 3
                tk.Label(self.srv, text=key, anchor="e").grid(row=(r - 1) // 2 + 1, column=col, sticky="e")
                tk.Entry(self.srv, textvariable=v, width=9, justify="right").grid(row=(r - 1) // 2 + 1,
                                                                                 column=col + 1, sticky="w", padx=2)
                hint = tk.Label(self.srv, text="", fg="#666", anchor="w", width=13)
                hint.grid(row=(r - 1) // 2 + 1, column=col + 2, sticky="w")
                if key.startswith("AttackType"):
                    def upd(*_a, v=v, hint=hint):
                        try:
                            n_ = int(v.get())
                        except ValueError:
                            hint.config(text="")
                            return
                        hint.config(text=tr("mf_basic") if not n_ else skills.get(n_, "?"))
                    v.trace_add("write", upd)
                    upd()
                elif key == "Level":
                    def upd(*_a, v=v, hint=hint):
                        hint.config(text=("⚠ " + tr("mf_lv_diff", self.value("Level", 0)))
                                    if v.get().strip() != str(self.value("Level", 0)) else "", fg="#a05a00")
                    v.trace_add("write", upd)
                    upd()
                self.srv_vars[k] = v
                r += 1
            self.save_btn.config(state="normal")
            self.copy_btn.config(state="normal")
        self.drops.delete(*self.drops.get_children())
        for slot in sorted(drops):
            g, rate = drops[slot]
            if not g:
                continue
            nm = names.get(g, [])
            self.drops.insert("", "end", values=(slot, g, rate, ", ".join(nm) + (" ..." if len(nm) >= 6 else "")))

    def place_on_map(self):
        from . import sdata_editor
        from .placemob import PlaceMob
        app = sdata_editor.APP
        if app is not None:
            PlaceMob(app, self.mob)

    def copy_client(self):
        """Nivel y vida que dice esta ventana (cliente) a los campos de la base (sin guardar todavia)."""
        low = {k.lower(): k for k in self.srv_vars}
        for ck, sk in (("Level", "level"), ("Hp", "hp")):
            if sk in low and ck in self.bound:
                self.srv_vars[low[sk]].set(self.bound[ck]().strip())

    def save_db(self):
        from .. import gmdb
        from .gmpanel import run_gm
        if self.srv_row is None or self.gm is None:
            return
        sets, args = [], []
        for k, v in self.srv_vars.items():
            new = v.get().strip()
            old = self.srv_row[k]
            if new == ("" if old is None else show(old)):
                continue
            try:
                val = int(new) if "." not in new else float(new)
            except ValueError:
                messagebox.showerror(self.w.title(), tr("mf_db_bad", k), parent=self.w)
                return
            sets.append("[%s] = ?" % k)
            args.append(val)
        if not sets:
            self.db_lbl.config(text=tr("mi_nochange"), fg="#555")
            return
        plan = [("UPDATE %s SET %s WHERE [MobID] = ?" % (gmdb.T(gmdb.MOBS), ", ".join(sets)), args + [self.mob])]
        if not messagebox.askyesno(self.w.title(), tr("mf_db_q", self.mob, plan[0][0], args), parent=self.w):
            return
        run_gm(self.w, self.gm, plan, tr("mf_db_what", self.mob), lambda _n: self.load_db(self.gm.db),
               title=tr("mf_server"))
