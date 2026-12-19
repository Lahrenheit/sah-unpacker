# -*- coding: utf-8 -*-
"""Mapa de cadenas de misiones: cada cadena (misiones unidas por PreviousQuestId / NextQuestId) dibujada como
grafico, de izquierda a derecha. Marca:
  - cadena cortada: apunta a una mision que no existe;
  - misiones que nadie da: no estan en el InQuests de ningun NPC ni vienen de otra mision;
  - saltos de nivel raros: la siguiente pide mucho mas nivel que la anterior (o menos);
  - vueltas: una mision que lleva a una anterior de la misma cadena.
Doble clic en una mision = ir a ella en la tabla."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from ..sdata.schema import show

JUMP = 10
NONE_IDS = (9999, 65535)          # PreviousQuestId "ninguna" en los NpcQuest del juego
BOX_W, BOX_H, GAP_X, GAP_Y = 200, 44, 70, 18


def components(q, nexts, prevs):
    """[[ids]] de las cadenas de 2 o mas misiones (las ids que no existen no entran)."""
    seen, out = set(), []
    for start in sorted(q):
        if start in seen:
            continue
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in list(nexts.get(x, ())) + list(prevs.get(x, ())):
                if y in q and y not in seen:
                    seen.add(y)
                    stack.append(y)
        if len(comp) > 1:
            out.append(sorted(comp))
    return out


def given_ids(doc):
    """Ids de misiones que algun NPC da (InQuests)."""
    out = set()
    for t in doc.tables:
        if getattr(t, "title", "") == "Quests":
            continue
        for _m, r in t.rows:
            for i in r.get("InQuests", None) or ():
                try:
                    out.add(int(i))
                except (TypeError, ValueError):
                    pass
    return out


def layers(comp, nexts):
    """{id: columna}: las que no vienen de otra mision de la cadena en la columna 0, y cada siguiente una mas a la
    derecha (las vueltas no empujan)."""
    inside = set(comp)
    has_prev = {y for x in comp for y in nexts.get(x, ()) if y in inside}
    roots = [x for x in comp if x not in has_prev] or [comp[0]]
    col = {}
    frontier = [(r, 0) for r in roots]
    while frontier:
        x, c = frontier.pop(0)
        if x in col and col[x] >= c:
            continue
        if c > len(comp):                      # vuelta: no seguir
            continue
        col[x] = c
        for y in nexts.get(x, ()):
            if y in inside:
                frontier.append((y, c + 1))
    for x in comp:
        col.setdefault(x, 0)
    return col


def analyse(chain, doc):
    """{id: [problemas]} y [(a, b, tipo)] de flechas ('ok', 'jump', 'loop') para todas las cadenas."""
    q, nexts, prevs = chain.q, chain.next, chain.prev
    given = given_ids(doc)
    probs, edges = {}, []

    def lv(i):
        return int(q[i][1].get("MinLevel", 0) or 0)

    def placeholder(i):
        n = show(q[i][1].get("Name", "")).replace(" ", "")
        return not n or n.count("?") * 2 >= len(n)       # vacia o sin traducir (????): misiones sin usar
    for a in q:
        for b in nexts.get(a, ()):
            if b not in q:
                if b not in NONE_IDS and not placeholder(a):
                    probs.setdefault(a, []).append(tr("qm_p_cut", b))
                continue
            d = lv(b) - lv(a)
            kind = "ok"
            if d > JUMP or d < -JUMP:
                kind = "jump"
                probs.setdefault(b, []).append(tr("qm_p_jump", lv(a), lv(b), a))
            edges.append((a, b, kind))
        r = q[a][1]
        if placeholder(a):
            continue
        pq = int(r.get("PreviousQuestId", 0) or 0)
        if pq and pq not in q and pq not in NONE_IDS:
            probs.setdefault(a, []).append(tr("qm_p_cut", pq))
        comes = any(x in q for x in prevs.get(a, ())) or pq in q
        starts_npc = int(r.get("StartType", 1) or 0) == 1
        if starts_npc and not comes and a not in given:
            probs.setdefault(a, []).append(tr("qm_p_nobody"))
    # vueltas
    for a, b, kind in list(edges):
        stack, seen = [b], set()
        while stack:
            x = stack.pop()
            if x == a:
                probs.setdefault(a, []).append(tr("qm_p_loop", b))
                edges[edges.index((a, b, kind))] = (a, b, "loop")
                break
            if x in seen or len(seen) > 500:
                continue
            seen.add(x)
            stack += [y for y in nexts.get(x, ()) if y in q]
    return probs, edges


class QuestMap:
    def __init__(self, chain, focus=None):
        self.chain = chain
        q = chain.q
        self.probs, self.edges = analyse(chain, chain.ed.doc)
        self.comps = components(q, chain.next, chain.prev)
        # misiones sueltas con problemas tambien se listan (una sola caja)
        alone = {x for x in self.probs if not any(x in c for c in self.comps)}
        self.comps += [[x] for x in sorted(alone)]
        w = self.w = tk.Toplevel(chain.w)
        w.title(tr("qm_title"))
        w.geometry("1280x720")
        tk.Label(w, text=tr("qm_hint", JUMP), fg="#555", anchor="w", justify="left", wraplength=1240).pack(
            fill="x", padx=8, pady=(6, 2))
        top = tk.Frame(w)
        top.pack(fill="x", padx=8)
        self.only_bad = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=tr("qc_only_bad"), variable=self.only_bad, command=self.fill).pack(side="left")
        tk.Label(top, text=tr("search")).pack(side="left", padx=(12, 0))
        self.s = tk.StringVar()
        self.s.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.s, width=26).pack(side="left", padx=4)
        n_bad = sum(1 for c in self.comps if any(x in self.probs for x in c))
        self.info = tk.Label(top, text=tr("qm_info", len([c for c in self.comps if len(c) > 1]), n_bad,
                                          len(self.probs)), fg="#555")
        self.info.pack(side="right")
        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=8, pady=6)
        lf = tk.Frame(pan)
        pan.add(lf, weight=1)
        self.tv = ttk.Treeview(lf, columns=("n", "lv", "bad"), show="tree headings", selectmode="browse")
        self.tv.heading("#0", text=tr("qm_first"), anchor="w")
        self.tv.column("#0", width=230)
        for c, txt, wd in (("n", tr("qm_n"), 64), ("lv", tr("qc_level"), 64), ("bad", tr("qm_bad"), 78)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, stretch=False)
        self.tv.tag_configure("bad", foreground="#b22222")
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(fill="both", expand=True)
        self.tv.bind("<<TreeviewSelect>>", lambda _e: self.draw())
        rf = tk.Frame(pan)
        pan.add(rf, weight=4)
        self.cv = tk.Canvas(rf, bg="#fbfbf6", highlightthickness=0)
        xs = ttk.Scrollbar(rf, orient="horizontal", command=self.cv.xview)
        ys = ttk.Scrollbar(rf, orient="vertical", command=self.cv.yview)
        self.cv.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.cv.pack(fill="both", expand=True)
        self.det = tk.Label(rf, text="", anchor="w", justify="left", fg="#b22222", wraplength=900)
        self.det.pack(fill="x")
        self.cv.bind("<Double-1>", self.double)
        self.cv.bind("<Button-1>", self.click)
        self.boxes = {}
        self.fill(focus)

    def _lv(self, i):
        return int(self.chain.q[i][1].get("MinLevel", 0) or 0)

    def _name(self, i):
        return show(self.chain.q[i][1].get("Name", "")).strip()

    def fill(self, focus=None):
        f = self.s.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        pick = None
        for k, c in enumerate(self.comps):
            bad = sum(1 for x in c if x in self.probs)
            if self.only_bad.get() and not bad:
                continue
            first = min(c, key=lambda x: (self._lv(x), x))
            label = "%d · %s" % (first, self._name(first))
            if f and not any(f in self._name(x).lower() or f == str(x) for x in c):
                continue
            lvs = [self._lv(x) for x in c]
            self.tv.insert("", "end", iid=str(k), text=label, tags=("bad",) if bad else (),
                           values=(len(c), "%d–%d" % (min(lvs), max(lvs)), bad or ""))
            if focus is not None and focus in c:
                pick = str(k)
        kids = self.tv.get_children()
        if pick or kids:
            self.tv.selection_set(pick or kids[0])
            self.tv.see(pick or kids[0])

    def draw(self):
        sel = self.tv.selection()
        self.cv.delete("all")
        self.boxes = {}
        if not sel:
            return
        comp = self.comps[int(sel[0])]
        col = layers(comp, self.chain.next)
        rows = {}
        pos = {}
        for x in sorted(comp, key=lambda i: (col[i], self._lv(i), i)):
            r = rows.get(col[x], 0)
            rows[col[x]] = r + 1
            pos[x] = (20 + col[x] * (BOX_W + GAP_X), 20 + r * (BOX_H + GAP_Y))
        inside = set(comp)
        for a, b, kind in self.edges:
            if a in inside and b in inside:
                x1, y1 = pos[a][0] + BOX_W, pos[a][1] + BOX_H / 2
                x2, y2 = pos[b][0], pos[b][1] + BOX_H / 2
                color = {"ok": "#4a6fa5", "jump": "#d08000", "loop": "#b22222"}[kind]
                if kind == "loop" or x2 <= x1:
                    self.cv.create_line(x1, y1, x1 + 30, y1 - 30, x2 - 30, y2 - 30, x2, y2, smooth=True,
                                        arrow="last", fill=color, width=2, dash=(4, 2))
                else:
                    self.cv.create_line(x1, y1, x2, y2, arrow="last", fill=color, width=2)
        for x, (bx, by) in pos.items():
            bad = x in self.probs
            tag = "q%d" % x
            self.cv.create_rectangle(bx, by, bx + BOX_W, by + BOX_H, fill="#ffecec" if bad else "#ffffff",
                                     outline="#b22222" if bad else "#888", width=2 if bad else 1, tags=(tag,))
            name = self._name(x)
            if len(name) > 28:
                name = name[:27] + "…"
            self.cv.create_text(bx + 6, by + 5, anchor="nw", text="%d · %s" % (x, name),
                                font=("Segoe UI", 9, "bold"), tags=(tag,))
            r = self.chain.q[x][1]
            npc = "%s/%s" % (r.get("StartNpcType", 0), r.get("StartNpcId", 0))
            self.cv.create_text(bx + 6, by + 24, anchor="nw", text="Lv %d · NPC %s%s" % (
                self._lv(x), npc, "  ⚠" if bad else ""), font=("Segoe UI", 8), fill="#555", tags=(tag,))
            self.boxes[tag] = x
        # flechas a misiones que no existen
        for x in comp:
            for b in self.chain.next.get(x, ()):
                if b not in self.chain.q and b not in NONE_IDS:
                    bx, by = pos[x]
                    self.cv.create_line(bx + BOX_W, by + BOX_H / 2, bx + BOX_W + 40, by + BOX_H / 2, arrow="last",
                                        fill="#b22222", width=2)
                    self.cv.create_text(bx + BOX_W + 44, by + BOX_H / 2, anchor="w", text="? %d" % b,
                                        fill="#b22222", font=("Segoe UI", 9, "bold"))
        bb = self.cv.bbox("all")
        if bb:
            self.cv.configure(scrollregion=(0, 0, bb[2] + 80, bb[3] + 20))
        bad = [x for x in comp if x in self.probs]
        self.det.config(text="\n".join("%d · %s: %s" % (x, self._name(x), "; ".join(self.probs[x]))
                                       for x in bad[:8]) + ("\n…" if len(bad) > 8 else ""))

    def _at(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        for item in self.cv.find_overlapping(x, y, x, y):
            for tg in self.cv.gettags(item):
                if tg in self.boxes:
                    return self.boxes[tg]
        return None

    def click(self, e):
        qid = self._at(e)
        if qid is not None:
            p = self.probs.get(qid)
            self.det.config(text="%d · %s: %s" % (qid, self._name(qid), "; ".join(p) if p else tr("qm_ok")),
                            fg="#b22222" if p else "#1a6e1a")

    def double(self, e):
        qid = self._at(e)
        if qid is not None:
            self.chain.goto_qid(qid)
