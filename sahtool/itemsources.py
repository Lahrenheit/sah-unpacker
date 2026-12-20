# -*- coding: utf-8 -*-
"""Como se consigue cada item: lo vende un NPC, es recompensa de una mision, lo da un NPC al empezar una mision,
esta en la tienda (Cash) o lo tira un monstruo (con la base). Sirve para encontrar items que no se consiguen de
ninguna forma (y quizas deberian) y, al reves, items valiosos que se consiguen demasiado facil."""
from .sdata.schema import show

NONE, EASY, OK = "none", "easy", "ok"


def _s(v):
    return show(v).strip() if v is not None else ""


def _iid(t, tid):
    return int(t) * 1000 + int(tid)


def collect(docs, gm=None):
    """(items {ItemID: fila}, fuentes {ItemID: [(tipo, texto, chance%)]}, con_base)."""
    from .economy import Data
    d = Data(docs)
    src = {}

    def add(iid, kind, text, chance=None):
        src.setdefault(iid, []).append((kind, text, chance))
    for iid, npcs in d.sold.items():
        for nm, _tab in npcs:
            add(iid, "npc", nm)
    for q in d.quests:
        qn = _s(q.get("Name")) or "#%s" % q.get("Id")
        for res in q.get("Results") or []:
            if not isinstance(res, dict):
                continue
            for j in (1, 2, 3):
                if res.get("ItemCount%d" % j) and res.get("ItemType%d" % j):
                    add(_iid(res["ItemType%d" % j], res["ItemTypeId%d" % j]), "quest", qn)
        for it in q.get("RequiredItems") or []:
            if isinstance(it, dict) and it.get("Count") and it.get("Type"):
                add(_iid(it["Type"], it["TypeId"]), "given", qn)
    for r in d.cash:
        name = _s(r.get("ProductName")) or _s(r.get("ProductCode"))
        for x in r.get("Items") or []:
            if isinstance(x, dict) and x.get("ItemId") and x.get("Count"):
                add(int(x["ItemId"]), "cash", name)
    db = False
    if gm is not None:
        from .gmdb import DROPS, ITEMS, MOBS, T, drop_chance
        if gm.has(DROPS, "MobID", "ItemOrder", "Grade", "DropRate") and gm.has(ITEMS, "ItemID", "Grade"):
            grades = {}
            for iid, g in gm.q("SELECT [ItemID], [Grade] FROM %s WHERE [Grade] > 0" % T(ITEMS))[1]:
                grades.setdefault(int(g), []).append(int(iid))
            names = {}
            if gm.has(MOBS, "MobID", "MobName"):
                names = {int(m): str(n or "").strip() for m, n in
                         gm.q("SELECT [MobID], [MobName] FROM %s" % T(MOBS))[1]}
            best = {}
            for mob, slot, grade, rate in gm.q("SELECT [MobID], [ItemOrder], [Grade], [DropRate] FROM %s "
                                               "WHERE [DropRate] > 0 AND [Grade] > 0" % T(DROPS))[1]:
                lst = grades.get(int(grade))
                if not lst:
                    continue
                p = drop_chance(int(slot), int(rate)) / len(lst) * 100
                for iid in lst:
                    k = (iid, int(mob))
                    best[k] = best.get(k, 0) + p
            for (iid, mob), p in best.items():
                add(iid, "drop", names.get(mob) or "#%d" % mob, p)
            db = True
    return d, src, db


def classify(d, src, db, easy_chance=5.0):
    """[(ItemID, nombre, nivel, estado, texto de fuentes)] de los items con nombre."""
    from .i18n import tr
    prices = sorted(p for p, _s2 in (d.price(i) for i in d.items) if p)
    top = prices[int(len(prices) * 0.95)] if prices else 0
    out = []
    for iid, r in sorted(d.items.items()):
        lst = src.get(iid, [])
        lvl = int(r.get("MinLevel") or 0)
        valuable = (top and (d.price(iid)[0] or 0) >= top) or iid in d.in_set or lvl >= 60
        kinds = {k for k, _t, _c in lst}
        state = OK
        if not lst:
            state = NONE
        elif valuable and ("npc" in kinds or any(c and c >= easy_chance for k, _t, c in lst if k == "drop")):
            state = EASY
        parts = []
        for kind in ("npc", "quest", "given", "cash", "drop"):
            xs = [x for x in lst if x[0] == kind]
            if not xs:
                continue
            if kind == "drop":
                xs = sorted(xs, key=lambda x: -(x[2] or 0))
                txt = ", ".join("%s %.2f%%" % (t, c) for _k, t, c in xs[:3])
            else:
                txt = ", ".join(sorted({t for _k, t, _c in xs})[:3])
            more = len(xs) - 3
            parts.append("%s: %s%s" % (tr("is_k_" + kind), txt, (" " + tr("pn_more", more)) if more > 0 else ""))
        out.append((iid, _s(r.get("Name")), lvl, state, "  ·  ".join(parts) or "—"))
    return out
