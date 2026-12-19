# -*- coding: utf-8 -*-
"""Buscar exploits de economia: lo que mas rompe un servidor privado.

- Comprar en un NPC y venderle de nuevo da ganancia (precio de venta mayor que el de compra).
- Items gratis en un NPC (precio 0) o paquetes gratis en la tienda (Cash).
- Misiones cuyos items pedidos se compran en un NPC por menos de lo que da la recompensa.
- Recompensas de oro o experiencia muy por encima de las misiones del mismo nivel.
- Con la base: drops de items valiosos (caros, de nivel mucho mayor que el monstruo o de un set) con mucha chance.

Lee los SData del cliente (Item, NpcQuest, Cash, SetItem, Monster); si hay base, tambien PS_GameDefs (Items,
Mobs, MobItems). Devuelve filas (gravedad, tipo, que, detalle, archivo)."""
from statistics import median

HIGH, MID, LOW = 3, 2, 1


def _s(v):
    if v is None:
        return ""
    return v.text if hasattr(v, "text") else str(v)


def _iid(t, tid):
    return int(t) * 1000 + int(tid)


class Data:
    """Lo que hace falta de los SData del cliente."""

    def __init__(self, docs):
        """docs = {nombre.lower(): (ruta, SDataDoc)}"""
        self.docs = docs
        self.items, self.item_path = {}, ""
        d = docs.get("item.sdata")
        if d:
            self.item_path = d[0]
            for _m, r in d[1].tables[0].rows:
                name = _s(r.get("Name")).strip()
                if name and not name.startswith("?"):
                    self.items[_iid(r["ItemType"], r["ItemTypeId"])] = r
        self.sold = {}                         # ItemID -> [(NPC, pestana)]
        self.npc_path = ""
        d = docs.get("npcquest.sdata")
        self.quests = []
        if d:
            self.npc_path = d[0]
            for tab in d[1].tables:
                for _m, r in tab.rows:
                    if tab.title == "Quests":
                        self.quests.append(r)
                        continue
                    for it in r.get("Items") or []:
                        if isinstance(it, dict) and it.get("ItemType"):
                            self.sold.setdefault(_iid(it["ItemType"], it["ItemTypeId"]), []).append(
                                (_s(r.get("Name")).strip(), tab.title))
        self.cash, self.cash_path = [], ""
        d = docs.get("cash.sdata")
        if d:
            self.cash_path = d[0]
            self.cash = [r for _m, r in d[1].tables[0].rows]
        self.in_set = set()
        d = docs.get("setitem.sdata")
        if d:
            for _m, r in d[1].tables[0].rows:
                for x in r.get("Items") or []:
                    if isinstance(x, dict) and x.get("Type"):
                        self.in_set.add(_iid(x["Type"], x["TypeId"]))

    def name(self, iid):
        r = self.items.get(iid)
        return _s(r.get("Name")).strip() if r is not None else "#%d" % iid

    def price(self, iid):
        r = self.items.get(iid)
        return (int(r.get("BuyPrice") or 0), int(r.get("SellPrice") or 0)) if r is not None else (None, None)


def merchant_checks(d, out):
    for iid, npcs in sorted(d.sold.items()):
        buy, sell = d.price(iid)
        if buy is None:
            continue
        where = ", ".join(sorted({n for n, _t in npcs}))[:120]
        if buy == 0:
            out.append((MID, "ec_free_npc", "%s (%d)" % (d.name(iid), iid), "ec_free_npc_d", (where,), d.npc_path))
        elif sell > buy:
            out.append((HIGH, "ec_buy_sell", "%s (%d)" % (d.name(iid), iid), "ec_buy_sell_d",
                        (buy, sell, sell - buy, where), d.item_path))


def cash_checks(d, out):
    for r in d.cash:
        items = [x for x in r.get("Items") or [] if isinstance(x, dict) and x.get("ItemId") and x.get("Count")]
        if items and not int(r.get("Cost") or 0):
            out.append((MID, "ec_free_cash", "%s %s" % (_s(r.get("ProductCode")).strip(), _s(r.get("ProductName"))),
                        "ec_free_cash_d", (len(items),), d.cash_path))


def quest_checks(d, out, factor=20.0):
    """Ganancia comprando lo que pide la mision, y recompensas muy por encima de las de su nivel."""
    money, exp = [], []
    for q in d.quests:
        for res in q.get("Results") or []:
            if isinstance(res, dict):
                lvl = int(q.get("MinLevel") or 0)
                if res.get("Money"):
                    money.append((lvl, int(res["Money"]), q))
                if res.get("Exp"):
                    exp.append((lvl, int(res["Exp"]), q))
    for q in d.quests:
        need = []
        for grp in ("RequiredItems", "FarmItems"):
            for it in q.get(grp) or []:
                if isinstance(it, dict) and it.get("Count") and it.get("Type"):
                    need.append((_iid(it["Type"], it["TypeId"]), int(it["Count"])))
        for res in q.get("Results") or []:
            if not isinstance(res, dict):
                continue
            items = list(need)
            if res.get("NeedItemId") and res.get("NeedItemCount"):
                items.append((int(res["NeedItemId"]), int(res["NeedItemCount"])))
            if not items or not all(i in d.sold for i, _n in items):
                continue
            cost = sum((d.price(i)[0] or 0) * n for i, n in items)
            gain = int(res.get("Money") or 0)
            for j in (1, 2, 3):
                if res.get("ItemCount%d" % j) and res.get("ItemType%d" % j):
                    rid = _iid(res["ItemType%d" % j], res["ItemTypeId%d" % j])
                    gain += (d.price(rid)[1] or 0) * int(res["ItemCount%d" % j])
            if gain > cost:
                out.append((MID, "ec_quest_profit", "%s %s" % (q.get("Id"), _s(q.get("Name"))), "ec_quest_profit_d",
                            (cost, gain, gain - cost), d.npc_path))
                break
    for key, rows in (("ec_quest_money", money), ("ec_quest_exp", exp)):
        for lvl, val, q in rows:
            near = [v for l2, v, q2 in rows if abs(l2 - lvl) <= 5 and q2 is not q]
            if len(near) >= 6:
                m = median(near)
                if m > 0 and val > factor * m:
                    out.append((LOW, key, "%s %s" % (q.get("Id"), _s(q.get("Name"))), key + "_d",
                                (val, int(m), lvl, val / float(m)), d.npc_path))


def drop_checks(d, gm, out, min_chance=0.01):
    """Items valiosos con mucha chance por muerte (necesita la base)."""
    from .gmdb import DROPS, ITEMS, MOBS, T, drop_chance
    if not gm.has(DROPS, "MobID", "ItemOrder", "Grade", "DropRate") or not gm.has(ITEMS, "ItemID", "Grade"):
        return False
    by_grade = {}
    for iid, g in gm.q("SELECT [ItemID], [Grade] FROM %s WHERE [Grade] > 0" % T(ITEMS))[1]:
        by_grade.setdefault(int(g), []).append(int(iid))
    lv = {}
    if gm.has(MOBS, "MobID", "Level"):
        name = "[MobName]" if gm.has(MOBS, "MobName") else "''"
        lv = {int(m): (int(l or 0), str(n or "").strip()) for m, l, n in
              gm.q("SELECT [MobID], [Level], %s FROM %s" % (name, T(MOBS)))[1]}
    prices = sorted(p for p, _s2 in (d.price(i) for i in d.items) if p)
    top = prices[int(len(prices) * 0.95)] if prices else 0
    seen = set()
    for mob, slot, grade, rate in gm.q("SELECT [MobID], [ItemOrder], [Grade], [DropRate] FROM %s "
                                       "WHERE [DropRate] > 0 AND [Grade] > 0" % T(DROPS))[1]:
        items = by_grade.get(int(grade), [])
        if not items:
            continue
        p = drop_chance(int(slot), int(rate)) / len(items)
        if p < min_chance:
            continue
        mlv, mname = lv.get(int(mob), (0, ""))
        for iid in items:
            r = d.items.get(iid)
            if r is None:
                continue
            why = []
            if top and (d.price(iid)[0] or 0) >= top:
                why.append("ec_why_price")
            if mlv and int(r.get("MinLevel") or 0) >= mlv + 15:
                why.append("ec_why_level")
            if iid in d.in_set:
                why.append("ec_why_set")
            if why and (mob, iid) not in seen:
                seen.add((mob, iid))
                out.append((HIGH if p >= min_chance * 5 else MID, "ec_rare_drop", "%s (%d)" % (d.name(iid), iid),
                            "ec_rare_drop_d", (mname or "#%s" % mob, mob, mlv, slot, p * 100, why), ""))
    return True


def db_price_checks(d, gm, out):
    """Precios de la base (lo que de verdad cobra el servidor) para los items que vende un NPC."""
    from .gmdb import ITEMS, T
    if not gm.has(ITEMS, "ItemID", "Buy", "Sell"):
        return
    rows = {int(i): (int(b or 0), int(s or 0)) for i, b, s in gm.q("SELECT [ItemID], [Buy], [Sell] FROM %s" %
                                                                   T(ITEMS))[1]}
    for iid, npcs in sorted(d.sold.items()):
        if iid in rows:
            buy, sell = rows[iid]
            if sell > buy > 0 or (buy == 0 and iid in d.items):
                out.append((HIGH if sell > buy else MID, "ec_db_price", "%s (%d)" % (d.name(iid), iid),
                            "ec_db_price_d", (buy, sell), ""))


def run(docs, gm=None, min_chance=0.01, factor=20.0):
    d = Data(docs)
    out = []
    merchant_checks(d, out)
    cash_checks(d, out)
    quest_checks(d, out, factor)
    db = None
    if gm is not None:
        try:
            db_price_checks(d, gm, out)
            db = drop_checks(d, gm, out, min_chance)
        except Exception as e:  # noqa
            out.append((LOW, "ec_db_err", "", "ec_db_err_d", (str(e),), ""))
            db = False
    out.sort(key=lambda r: (-r[0], r[1], r[2]))
    return out, db
