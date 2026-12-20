# -*- coding: utf-8 -*-
"""Cadena de misiones del NpcQuest.SData: que mision abre a cual (PreviousQuestId y NextQuestId de cada resultado),
con NPC de inicio y fin, niveles, monstruos a matar y recompensas con su nombre. Marca en rojo lo que apunta a
algo que no existe (mision, NPC o item). Doble clic = ir a la mision en la tabla."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from ..sdata.schema import show
from .formdlg import Lookups

from ..sdata.forms import QUEST_FACTIONS
FACTIONS = dict(enumerate(QUEST_FACTIONS))


def _v(r, path, default=0):
    cur = r
    try:
        for p in path:
            cur = cur[p]
        return cur
    except (KeyError, IndexError, TypeError):
        return default


class QuestChain:
    def __init__(self, editor):
        self.ed = editor
        doc = editor.doc
        self.qt = doc.tables[-1]
        self.qi = len(doc.tables) - 1
        look = Lookups(editor.sah, doc)
        self.items = look._load("item", "Item.SData", "item")
        self.mobs = look._load("mob", "Monster.SData", "monster")
        self.npcs = {}
        for t in doc.tables[:-1]:
            for _m, r in t.rows:
                try:
                    self.npcs[(int(r["NpcType"]), int(r["NpcTypeId"]))] = show(r["Name"]).strip()
                except (KeyError, ValueError, TypeError):
                    pass
        self.q = {}               # id -> (indice de fila, fila)
        for n, (_m, r) in enumerate(self.qt.rows):
            try:
                self.q.setdefault(int(r["Id"]), (n, r))
            except (KeyError, ValueError, TypeError):
                pass
        self.next = {}            # id -> [ids siguientes]
        self.prev = {}
        for qid, (_n, r) in self.q.items():
            nexts = []
            for res in r.get("Results", []) or []:
                nq = int(res.get("NextQuestId", 0) or 0)
                if nq and nq not in nexts:
                    nexts.append(nq)
            pq = int(r.get("PreviousQuestId", 0) or 0)
            if pq:
                self.next.setdefault(pq, [])
                if qid not in self.next[pq]:
                    self.next[pq].append(qid)
                self.prev.setdefault(qid, set()).add(pq)
            for nq in nexts:
                self.next.setdefault(qid, [])
                if nq not in self.next[qid]:
                    self.next[qid].append(nq)
                self.prev.setdefault(nq, set()).add(qid)

        w = self.w = tk.Toplevel(editor.w)
        w.title(tr("qc_title"))
        w.geometry("1200x700")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("search")).pack(side="left")
        self.s = tk.StringVar()
        e = tk.Entry(top, textvariable=self.s, width=30)
        e.pack(side="left", padx=4)
        self.only_chain = tk.BooleanVar(value=True)
        tk.Checkbutton(top, text=tr("qc_only_chains"), variable=self.only_chain, command=self.fill).pack(
            side="left", padx=8)
        self.only_bad = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=tr("qc_only_bad"), variable=self.only_bad, command=self.fill).pack(side="left")
        tk.Button(top, text=tr("qm_title") + "...", command=self.open_map).pack(side="left", padx=8)
        self.info = tk.Label(top, text="", fg="#555")
        self.info.pack(side="right")
        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        lf = tk.Frame(pan)
        pan.add(lf, weight=3)
        tv = self.tv = ttk.Treeview(lf, columns=("id", "lv", "fac", "npc"), show="tree headings")
        tv.heading("#0", text=tr("qc_quest"), anchor="w")
        for c, txt, wd in (("id", "Id", 60), ("lv", tr("qc_level"), 70), ("fac", tr("wl_faction"), 60),
                           ("npc", tr("qc_npcs"), 260)):
            tv.heading(c, text=txt, anchor="w")
            tv.column(c, width=wd, stretch=c == "npc")
        tv.column("#0", width=330)
        sb = ttk.Scrollbar(lf, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tv.pack(fill="both", expand=True)
        tv.tag_configure("bad", foreground="#b22222")
        tv.tag_configure("loop", foreground="#999")
        tv.bind("<<TreeviewOpen>>", self.expand)
        tv.bind("<<TreeviewSelect>>", lambda _e: self.show())
        tv.bind("<Double-1>", self.goto)
        rf = tk.Frame(pan)
        pan.add(rf, weight=2)
        self.det = tk.Text(rf, wrap="word", font=("Segoe UI", 9), bg="#fbfbf6")
        self.det.pack(fill="both", expand=True)
        self.det.tag_configure("h", font=("Segoe UI", 11, "bold"))
        self.det.tag_configure("bad", foreground="#b22222")
        self.det.tag_configure("sub", font=("Segoe UI", 9, "bold"))
        self._job = None
        self.s.trace_add("write", lambda *_: self._later())
        self.fill()
        e.focus_set()

    # ------------------------------------------------------------ problemas
    def problems(self, qid):
        _n, r = self.q[qid]
        out = []
        pq = int(r.get("PreviousQuestId", 0) or 0)
        if pq and pq not in self.q:
            out.append(tr("qc_bad_prev", pq))
        for res in r.get("Results", []) or []:
            nq = int(res.get("NextQuestId", 0) or 0)
            if nq and nq not in self.q:
                out.append(tr("qc_bad_next", nq))
            for k in (1, 2, 3):
                t, d = int(res.get("ItemType%d" % k, 0) or 0), int(res.get("ItemTypeId%d" % k, 0) or 0)
                if (t or d) and self.items and (t, d) not in self.items:
                    out.append(tr("qc_bad_item", t, d))
        for what in ("Start", "End"):
            key = (int(r.get(what + "NpcType", 0) or 0), int(r.get(what + "NpcId", 0) or 0))
            if key[0] and key not in self.npcs:
                out.append(tr("qc_bad_npc", what, key[0], key[1]))
        return out

    # ------------------------------------------------------------ arbol
    def _later(self):
        if self._job:
            self.w.after_cancel(self._job)
        self._job = self.w.after(250, self.fill)

    def _label(self, qid):
        n, r = self.q[qid]
        return "%s" % show(r.get("Name")).strip()

    def _values(self, qid):
        _n, r = self.q[qid]
        lv = "%s-%s" % (r.get("MinLevel", ""), r.get("MaxLevel", ""))
        st = self.npcs.get((int(r.get("StartNpcType", 0) or 0), int(r.get("StartNpcId", 0) or 0)), "")
        en = self.npcs.get((int(r.get("EndNpcType", 0) or 0), int(r.get("EndNpcId", 0) or 0)), "")
        npc = st if st == en or not en else "%s → %s" % (st, en)
        return (qid, lv, FACTIONS.get(r.get("Faction"), r.get("Faction")), npc)

    def _insert(self, parent, qid, path):
        iid = "%s/%d" % (parent, qid) if parent else str(qid)
        if qid not in self.q:
            self.tv.insert(parent, "end", iid=iid, text=tr("qc_missing", qid), values=(qid, "", "", ""),
                           tags=("bad",))
            return
        loop = qid in path
        tags = ("loop",) if loop else (("bad",) if self.problems(qid) else ())
        self.tv.insert(parent, "end", iid=iid, text=("↺ " if loop else "") + self._label(qid),
                       values=self._values(qid), tags=tags)
        if not loop and self.next.get(qid):
            self.tv.insert(iid, "end", iid=iid + "/_", text="...")

    def expand(self, _e=None):
        iid = self.tv.focus()
        kids = self.tv.get_children(iid)
        if len(kids) == 1 and kids[0].endswith("/_"):
            self.tv.delete(kids[0])
            path = [int(p) for p in iid.split("/") if p.lstrip("-").isdigit()]
            for nq in self.next.get(path[-1], []):
                self._insert(iid, nq, path)

    def fill(self):
        self._job = None
        tv = self.tv
        tv.delete(*tv.get_children())
        s = self.s.get().strip().lower()
        n = 0
        if s or self.only_bad.get():
            # resultados planos: las que coinciden (con su cadena debajo)
            for qid in sorted(self.q):
                if s and s not in self._label(qid).lower() and s != str(qid):
                    continue
                if self.only_bad.get() and not self.problems(qid):
                    continue
                self._insert("", qid, [])
                n += 1
                if n >= 2000:
                    break
        else:
            roots = [q for q in sorted(self.q) if not (self.prev.get(q, set()) & set(self.q))]
            for qid in roots:
                if self.only_chain.get() and not self.next.get(qid):
                    continue
                self._insert("", qid, [])
                n += 1
        chains = sum(1 for q in self.q if self.next.get(q) and not (self.prev.get(q, set()) & set(self.q)))
        bad = sum(1 for q in self.q if self.problems(q))
        self.info.config(text=tr("qc_info", len(self.q), chains, bad, n))

    # ------------------------------------------------------------ detalle
    def _sel_qid(self):
        sel = self.tv.selection()
        if not sel:
            return None
        last = sel[0].split("/")[-1]
        return int(last) if last.lstrip("-").isdigit() else None

    def show(self):
        qid = self._sel_qid()
        d = self.det
        d.delete("1.0", "end")
        if qid is None or qid not in self.q:
            return
        _n, r = self.q[qid]
        d.insert("end", "%s  (Id %d)\n" % (self._label(qid), qid), "h")
        d.insert("end", "%s %s-%s · %s\n" % (tr("qc_level"), r.get("MinLevel"), r.get("MaxLevel"),
                                            FACTIONS.get(r.get("Faction"), r.get("Faction"))))
        for what, lab in (("Start", tr("qc_start")), ("End", tr("qc_end"))):
            key = (int(r.get(what + "NpcType", 0) or 0), int(r.get(what + "NpcId", 0) or 0))
            d.insert("end", "%s: %s (%d, %d)\n" % (lab, self.npcs.get(key, "?"), key[0], key[1]))
        pq = int(r.get("PreviousQuestId", 0) or 0)
        if pq:
            d.insert("end", "%s: %s\n" % (tr("qc_prev"), "%d · %s" % (pq, self._label(pq)) if pq in self.q
                                         else tr("qc_missing", pq)))
        mobs = [(r.get("RequiredMobId%d" % k), r.get("RequiredMobCount%d" % k)) for k in (1, 2)]
        mobs = [(m, c) for m, c in mobs if m and c]
        if mobs:
            d.insert("end", "\n%s\n" % tr("qc_kill"), "sub")
            for m, c in mobs:
                d.insert("end", "  %d × %s (MobID %d)\n" % (c, self.mobs.get(int(m), "?"), m))
        for i, res in enumerate(r.get("Results", []) or [], 1):
            exp, money, nq = res.get("Exp", 0), res.get("Money", 0), int(res.get("NextQuestId", 0) or 0)
            its = [(int(res.get("ItemType%d" % k, 0) or 0), int(res.get("ItemTypeId%d" % k, 0) or 0),
                    res.get("ItemCount%d" % k, 0)) for k in (1, 2, 3)]
            its = [x for x in its if x[0] or x[1]]
            if not (exp or money or nq or its):
                continue
            d.insert("end", "\n%s %d\n" % (tr("qc_result"), i), "sub")
            if exp or money:
                d.insert("end", "  Exp %s · %s %s\n" % (exp, tr("qc_money"), money))
            for t, dd, c in its:
                name = self.items.get((t, dd))
                d.insert("end", "  %s × %s (%d, %d)\n" % (c, name or tr("st_missing"), t, dd), () if name
                         else ("bad",))
            if nq:
                d.insert("end", "  → %s\n" % ("%d · %s" % (nq, self._label(nq)) if nq in self.q
                                              else tr("qc_missing", nq)), () if nq in self.q else ("bad",))
        probs = self.problems(qid)
        if probs:
            d.insert("end", "\n%s\n" % tr("qc_problems"), "sub")
            for p in probs:
                d.insert("end", "  • %s\n" % p, "bad")
        summ = show(r.get("Summary", "")).strip()
        if summ:
            d.insert("end", "\n" + summ.replace("\\n", "\n").replace("\r", "") + "\n")

    def open_map(self):
        from .questmap import QuestMap
        return QuestMap(self, self._sel_qid())

    def goto(self, _e=None):
        self.goto_qid(self._sel_qid())

    def goto_qid(self, qid):
        if qid is None or qid not in self.q:
            return
        n, _r = self.q[qid]
        ed = self.ed
        for ti, (tix, _pred, _title, _sort) in enumerate(ed.tabs):
            if tix == self.qi:
                ed.nb.select(ti)
                ed.fill_current()

                def sel(ti=ti, tries=0):
                    tv = ed.trees[ti]
                    if tv.exists(str(n)):
                        tv.selection_set(str(n))
                        tv.see(str(n))
                        ed.w.lift()
                    elif tries < 20:
                        ed.w.after(150, lambda: sel(ti, tries + 1))
                sel()
                return
