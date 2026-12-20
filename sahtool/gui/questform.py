# -*- coding: utf-8 -*-
"""Ventana de una mision (NpcQuest.SData, pestana Quests): quien la da y quien la recibe (con la cara del NPC),
requisitos, objetivos con nombre e icono de cada item / monstruo, recompensas (hasta 6 opciones, con icono) y
los textos. Lo que no entra queda en «Todos los campos...»."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from ..sdata import forms
from ..sdata.schema import show
from .rowform import RowForm
from .refs import ClientRefs, pick_list
from .npcform import NpcAssets, quest_names, _photo

JOB_COLS = ("Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest")
TEXTS = ("Summary", "InitialDescription", "QuestWindowSummary", "ReminderInstructions", "AlternateResponse")


def _int(s, default=0):
    try:
        return int(str(s).split("·")[0].strip(), 0)
    except ValueError:
        return default


class QuestForm(RowForm):
    def __init__(self, editor, table, row, on_ok, parent=None):
        RowForm.__init__(self, editor, table, row, on_ok,
                         "%s — %d · %s" % (tr("qf_title"), row.get("Id", 0), show(row.get("Name", ""))), parent,
                         "1040x760")
        self.refs = ClientRefs.of(editor.sah)
        self.na = NpcAssets.of(editor.sah)
        self.doc = editor.doc
        self.qnames = quest_names(editor.doc)
        bar = self.buttons()
        tk.Button(bar, text=tr("qk_title") + "...", command=self.check_quest).pack(side="left", padx=6)
        head = tk.Frame(self.w)
        head.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(head, text=tr("npc_name")).pack(side="left")
        self.entry(head, "Name", 46, justify="left").pack(side="left", padx=4)
        tk.Label(head, text="Id %d" % row.get("Id", 0), fg="#666").pack(side="left", padx=8)
        nb = self.nb = ttk.Notebook(self.w)
        nb.pack(fill="both", expand=True, padx=10)
        for title, fn in ((tr("qf_t_general"), self._general), (tr("qf_t_goals"), self._goals),
                          (tr("qf_t_rewards"), self._rewards), (tr("qf_t_texts"), self._texts)):
            f = tk.Frame(nb, padx=8, pady=8)
            nb.add(f, text=title)
            fn(f)

    # ------------------------------------------------------------ ayudas
    def _blank(self, size=32):
        """Imagen vacia del tamano del icono (asi la fila no cambia de alto)."""
        key = ("blank", size)
        if key not in self._imgs:
            self._imgs[key] = tk.PhotoImage(master=self.w, width=size, height=size)
        return self._imgs[key]

    def _picker_btn(self, parent, fn):
        return tk.Button(parent, text="...", width=2, command=fn)

    def item_line(self, parent, r, label, tcol, icol, ccol):
        """Fila Tipo / Id / Cantidad + icono + nombre + buscar."""
        tk.Label(parent, text=label, anchor="e").grid(row=r, column=0, sticky="e", padx=(0, 4), pady=2)
        et, ei = self.entry(parent, tcol, 4), self.entry(parent, icol, 5)
        et.grid(row=r, column=1, sticky="w")
        ei.grid(row=r, column=2, sticky="w", padx=2)
        if ccol:
            tk.Label(parent, text="x").grid(row=r, column=3)
            self.entry(parent, ccol, 4).grid(row=r, column=4, sticky="w")
        ico = tk.Label(parent, image=self._blank(), bd=0)
        ico.grid(row=r, column=5, padx=6)
        name = tk.Label(parent, text="", anchor="w", width=34)
        name.grid(row=r, column=6, sticky="w")

        def refresh(*_a):
            t, i = _int(et.var.get()), _int(ei.var.get())
            img = self.refs.item_icon(t, i, 32) if t else None
            ico.config(image=self.keep(("i", tcol), img) or self._blank())
            name.config(text=self.refs.item_label(t, i) if t or i else "", fg="#b01818" if
                        (t and self.refs.item_label(t, i) == "?") else "#000")

        def pick():
            items = self.refs.items()
            pick_list(self.w, tr("qf_pick_item"), [(k, "%d · %d  %s" % (k[0], k[1], v[0]))
                                                    for k, v in sorted(items.items())],
                      lambda k: (et.var.set(str(k[0])), ei.var.set(str(k[1])), refresh()))
        self._picker_btn(parent, pick).grid(row=r, column=7, padx=2)
        et.var.trace_add("write", refresh)
        ei.var.trace_add("write", refresh)
        refresh()

    def mob_line(self, parent, r, label, mcol, ccol):
        tk.Label(parent, text=label, anchor="e").grid(row=r, column=0, sticky="e", padx=(0, 4), pady=2)
        em = self.entry(parent, mcol, 6)
        em.grid(row=r, column=1, columnspan=2, sticky="w")
        if ccol:
            tk.Label(parent, text="x").grid(row=r, column=3)
            self.entry(parent, ccol, 4).grid(row=r, column=4, sticky="w")
        name = tk.Label(parent, text="", anchor="w", width=34)
        name.grid(row=r, column=5, columnspan=2, sticky="w", padx=6)

        def refresh(*_a):
            m = _int(em.var.get())
            nm = self.refs.mob_label(m)
            name.config(text=nm, fg="#b01818" if nm == "?" else "#000")

        def pick():
            mobs = self.refs.mobs()
            pick_list(self.w, tr("qf_pick_mob"), [(i, "%d · %s" % (i, n)) for i, n in enumerate(mobs) if i],
                      lambda k: em.var.set(str(k)))
        self._picker_btn(parent, pick).grid(row=r, column=7, padx=2)
        em.var.trace_add("write", refresh)
        refresh()

    def quest_line(self, parent, r, label, col):
        tk.Label(parent, text=label, anchor="e").grid(row=r, column=0, sticky="e", padx=(0, 4), pady=2)
        e = self.entry(parent, col, 6)
        e.grid(row=r, column=1, columnspan=2, sticky="w")
        name = tk.Label(parent, text="", anchor="w")
        name.grid(row=r, column=3, columnspan=4, sticky="w", padx=6)

        def refresh(*_a):
            q = _int(e.var.get())
            nm = self.qnames.get(q, tr("npc_q_missing")) if q else ""
            name.config(text=nm, fg="#b01818" if q and q not in self.qnames else "#000")

        def pick():
            from .npcform import pick_quest
            pick_quest(self.w, self.qnames, lambda q: e.var.set(str(q)))
        self._picker_btn(parent, pick).grid(row=r, column=7, padx=2)
        e.var.trace_add("write", refresh)
        refresh()

    def npc_box(self, parent, title, kind_col, tcol, icol):
        lf = tk.LabelFrame(parent, text=title, padx=6, pady=4)
        face = tk.Label(lf, image=self._blank(48), relief="sunken", bd=1)
        face.grid(row=0, column=0, rowspan=3, padx=(0, 8), sticky="n")
        tk.Label(lf, text=tr("qf_how")).grid(row=0, column=1, sticky="e")
        choices = forms.E(forms.START_TYPES if kind_col == "StartType" else forms.END_TYPES)
        self.combo(lf, kind_col, choices, 30).grid(row=0, column=2, columnspan=3, sticky="w", padx=4, pady=1)
        tk.Label(lf, text="NPC").grid(row=1, column=1, sticky="e")
        ct = self.combo(lf, tcol, forms.E(forms.NPC_TYPES), 16)
        ct.grid(row=1, column=2, sticky="w", padx=4)
        ei = self.entry(lf, icol, 6)
        ei.grid(row=1, column=3, sticky="w")
        name = tk.Label(lf, text="", anchor="w", width=30)
        name.grid(row=2, column=1, columnspan=4, sticky="w", pady=(2, 0))

        def refresh(*_a):
            key = (_int(ct.get()), _int(ei.var.get()))
            hit = self.refs.npcs(self.doc).get(key)
            if not key[0] and not key[1]:
                name.config(text=tr("qf_no_npc"), fg="#666")
                hit = None
            else:
                name.config(text=hit[0] if hit else tr("qf_npc_missing"), fg="#000" if hit else "#b01818")
            png = self.na.face_png(hit[1], 48) if hit else None
            img = _photo(png) if png else None
            face.config(image=self.keep(("f", tcol), img) or self._blank(48))

        def pick():
            npcs = self.refs.npcs(self.doc)
            pick_list(self.w, tr("qf_pick_npc"), [(k, "%s %d · %s" % (forms.NPC_TYPES[k[0]] if 0 <= k[0] < len(
                forms.NPC_TYPES) else k[0], k[1], v[0])) for k, v in sorted(npcs.items())],
                lambda k: (ct.set("%d · %s" % (k[0], forms.NPC_TYPES[k[0]])), ei.var.set(str(k[1])), refresh()))
        tk.Button(lf, text=tr("qf_pick_npc") + "...", command=pick).grid(row=1, column=4, sticky="w", padx=4)
        ct.bind("<<ComboboxSelected>>", refresh)
        ct.bind("<FocusOut>", refresh)
        ei.var.trace_add("write", refresh)
        refresh()
        return lf

    # ------------------------------------------------------------ pestanas
    def _general(self, f):
        g = tk.Frame(f)
        g.pack(fill="x")
        tk.Label(g, text=tr("qf_level")).grid(row=0, column=0, sticky="e")
        lv = tk.Frame(g)
        lv.grid(row=0, column=1, sticky="w", padx=4)
        self.entry(lv, "MinLevel", 5).pack(side="left")
        tk.Label(lv, text=" - ").pack(side="left")
        self.entry(lv, "MaxLevel", 5).pack(side="left")
        tk.Label(g, text=tr("npc_faction")).grid(row=0, column=2, sticky="e", padx=(16, 0))
        self.combo(g, "Faction", forms.QUEST_FACTION_ENUM, 18).grid(row=0, column=3, sticky="w", padx=4)
        tk.Label(g, text=tr("qf_mode")).grid(row=0, column=4, sticky="e", padx=(16, 0))
        self.combo(g, "Mode", forms.E(forms.GROW), 18).grid(row=0, column=5, sticky="w", padx=4)
        cl = tk.LabelFrame(f, text=tr("qf_who"), padx=6, pady=2)
        cl.pack(fill="x", pady=(8, 0))
        from ..gmdb import JOBS
        for i, c in enumerate(JOB_COLS):
            self.check(cl, c, JOBS[i]).grid(row=0, column=i, sticky="w")
        self.check(cl, "Male", tr("qf_male")).grid(row=1, column=0, sticky="w")
        self.check(cl, "Female", tr("qf_female")).grid(row=1, column=1, sticky="w")
        self.check(cl, "RequireParty", tr("qf_party")).grid(row=1, column=2, sticky="w")
        q = tk.Frame(f)
        q.pack(fill="x", pady=(8, 0))
        self.quest_line(q, 0, tr("qf_prev"), "PreviousQuestId")
        tk.Label(q, text=tr("qf_time"), anchor="e").grid(row=1, column=0, sticky="e", padx=(0, 4), pady=2)
        self.entry(q, "Time", 8).grid(row=1, column=1, columnspan=2, sticky="w")
        tk.Label(q, text=tr("qf_time_hint"), fg="#666").grid(row=1, column=3, columnspan=4, sticky="w", padx=6)
        se = tk.Frame(f)
        se.pack(fill="x", pady=(10, 0))
        self.npc_box(se, tr("qf_start"), "StartType", "StartNpcType", "StartNpcId").pack(side="left", fill="both",
                                                                                         expand=True, padx=(0, 6))
        self.npc_box(se, tr("qf_end"), "EndType", "EndNpcType", "EndNpcId").pack(side="left", fill="both",
                                                                               expand=True)
        it = tk.Frame(f)
        it.pack(fill="x", pady=(8, 0))
        self.item_line(it, 0, tr("qf_start_item"), "StartItemType", "StartItemId", None)

    def _goals(self, f):
        lf = tk.LabelFrame(f, text=tr("qf_farm"), padx=6, pady=4)
        lf.pack(fill="x")
        for i in (1, 2, 3):
            self.item_line(lf, i, "%d" % i, "FarmItems%d.Type" % i, "FarmItems%d.TypeId" % i,
                           "FarmItems%d.Count" % i)
        lf = tk.LabelFrame(f, text=tr("qf_kill"), padx=6, pady=4)
        lf.pack(fill="x", pady=(8, 0))
        for i in (1, 2):
            self.mob_line(lf, i, "%d" % i, "RequiredMobId%d" % i, "RequiredMobCount%d" % i)
        tk.Label(lf, text=tr("qf_pvp"), anchor="e").grid(row=3, column=0, sticky="e", padx=(0, 4), pady=2)
        self.entry(lf, "PvpKillCount", 5).grid(row=3, column=1, columnspan=2, sticky="w")
        lf = tk.LabelFrame(f, text=tr("qf_req_items"), padx=6, pady=4)
        lf.pack(fill="x", pady=(8, 0))
        for i in (1, 2, 3):
            self.item_line(lf, i, "%d" % i, "RequiredItems%d.Type" % i, "RequiredItems%d.TypeId" % i,
                           "RequiredItems%d.Count" % i)

    def _used(self, k):
        r = (self.row.get("Results") or [{}] * 6)[k - 1]
        return bool(r.get("Exp") or r.get("Money") or r.get("ItemType1") or r.get("ItemType2") or
                    r.get("ItemType3") or r.get("NextQuestId") or r.get("NeedMobId") or r.get("NeedItemId"))

    def _rewards(self, f):
        top = tk.Frame(f)
        top.pack(fill="x")
        tk.Label(top, text=tr("qf_rmode")).pack(side="left")
        rt = self.combo(top, "ResultType", forms.E((tr("qf_rt_0"), tr("qf_rt_1"))), 34)
        rt.pack(side="left", padx=4)
        tk.Label(top, text=tr("qf_select")).pack(side="left", padx=(12, 0))
        us = self.entry(top, "ResultUserSelect", 3)
        us.pack(side="left", padx=4)
        expl = tk.Label(f, text="", fg="#555", anchor="w", justify="left", wraplength=960)
        expl.pack(fill="x", pady=(4, 6))

        def explain(*_a):
            t, n = _int(rt.get()), _int(us.var.get())
            expl.config(text=tr("qf_rx_first") if t == 1 else tr("qf_rx_choose", n) if n >= 2 else
                        tr("qf_rx_cond"))
        rt.bind("<<ComboboxSelected>>", explain)
        us.var.trace_add("write", explain)
        explain()
        nb = ttk.Notebook(f)
        nb.pack(fill="both", expand=True)
        n = len(self.row.get("Results") or [])
        for k in range(1, n + 1):
            p = tk.Frame(nb, padx=6, pady=6)
            nb.add(p, text=("★ " if self._used(k) else "") + tr("qf_opt", k))
            pre = "Results%d." % k
            g = tk.Frame(p)
            g.pack(fill="x")
            tk.Label(g, text=tr("qf_exp")).grid(row=0, column=0, sticky="e")
            self.entry(g, pre + "Exp", 10).grid(row=0, column=1, sticky="w", padx=4)
            tk.Label(g, text=tr("qf_money")).grid(row=0, column=2, sticky="e", padx=(16, 0))
            self.entry(g, pre + "Money", 10).grid(row=0, column=3, sticky="w", padx=4)
            items = tk.LabelFrame(p, text=tr("qf_r_items"), padx=6, pady=4)
            items.pack(fill="x", pady=(6, 0))
            for j in (1, 2, 3):
                self.item_line(items, j, "%d" % j, pre + "ItemType%d" % j, pre + "ItemTypeId%d" % j,
                               pre + "ItemCount%d" % j)
            nx = tk.Frame(p)
            nx.pack(fill="x", pady=(6, 0))
            self.quest_line(nx, 0, tr("qf_next"), pre + "NextQuestId")
            cond = tk.LabelFrame(p, text=tr("qf_cond"), padx=6, pady=4)
            cond.pack(fill="x", pady=(6, 0))
            for c, (col, lab) in enumerate((("NeedMobId", tr("qf_c_mob")), ("NeedMobCount", "x"),
                                            ("NeedItemId", tr("qf_c_item")), ("NeedItemCount", "x"),
                                            ("NeedTime", tr("qf_c_time")), ("NeedHG", "HG"), ("NeedVG", "VG"),
                                            ("NeedOG", "OG"))):
                tk.Label(cond, text=lab).grid(row=0, column=c * 2, sticky="e", padx=(6 if c else 0, 2))
                self.entry(cond, pre + col, 6).grid(row=0, column=c * 2 + 1, sticky="w")
            tk.Label(p, text=tr("qf_done_msg"), anchor="w").pack(fill="x", pady=(6, 0))
            self.text(p, pre + "CompletionMessage", 4, 100).pack(fill="both", expand=True)

    def _texts(self, f):
        for col in TEXTS:
            if not self.has(col):
                continue
            tk.Label(f, text=tr("qf_x_" + col), anchor="w").pack(fill="x")
            self.text(f, col, 4, 110).pack(fill="x", pady=(0, 6))


    # ------------------------------------------------------------ revisar
    def check_quest(self):
        from copy import deepcopy
        from .questcheck import check, OK, WARN
        from .monster_extra import map_dir
        from .gmpanel import _bg
        row = deepcopy(self.row)
        try:
            self._write(row)
        except ValueError as e:
            from tkinter import messagebox
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        folder = map_dir(self.w)
        d = tk.Toplevel(self.w)
        d.title("%s — %s" % (tr("qk_title"), show(row.get("Name", ""))))
        d.transient(self.w)
        d.geometry("760x420")
        txt = tk.Text(d, wrap="word", font=("Segoe UI", 9))
        txt.pack(fill="both", expand=True, padx=8, pady=8)
        txt.tag_configure(OK, foreground="#1a6e1a")
        txt.tag_configure(WARN, foreground="#a05a00")
        txt.tag_configure("bad", foreground="#b01818")
        txt.insert("end", tr("loading"))
        tk.Button(d, text=tr("dlg_close"), command=d.destroy).pack(pady=(0, 8))
        doc, refs = self.doc, self.refs

        def work():
            gm = None
            from .. import dbsession
            if dbsession.active():
                try:
                    from .. import gmdb
                    from .dbbrowser import Db
                    gm = gmdb.Gm(Db(dbsession.connect("PS_GameDefs")))
                except Exception:  # noqa
                    gm = None
            return check(row, doc, refs, folder, gm)

        def done(res):
            if not d.winfo_exists():
                return
            txt.delete("1.0", "end")
            for lv, t in res:
                txt.insert("end", {"ok": "✔ ", "warn": "⚠ ", "bad": "✖ "}[lv] + t + "\n", lv)
            txt.config(state="disabled")
        _bg(d, work, done)
