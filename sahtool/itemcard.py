# -*- coding: utf-8 -*-
"""Ficha completa de un item: todo lo que lo nombra en el cliente y, si hay base conectada, en el servidor.

  ClientData(sah)          abre una vez Item, Monster, NpcQuest, Cash y SetItem del data.sah
  ClientData.find(texto)   items del cliente por nombre o numero (ItemID = Type*1000 + TypeID)
  card(cd, item_id, gm)    dict con: client, server, diff, merchants, quests, cash, sets, drops, in_game,
                           products, models

Todo es de solo lectura."""
from .clientcheck import load_docs, _s

ROLE_KEYS = {"start": "ic_q_start", "need": "ic_q_need", "farm": "ic_q_farm", "reward": "ic_q_reward"}


def item_id(t, tid):
    return int(t) * 1000 + int(tid)


class ClientData:
    def __init__(self, sah, enc="cp1252"):
        self.sah = sah
        self.docs = {}
        if sah is not None:
            for p, doc in load_docs(sah, enc):
                self.docs[p.rsplit("\\", 1)[-1].lower()] = doc
        self.items = {}
        doc = self.docs.get("item.sdata")
        if doc is not None:
            for _m, r in doc.tables[0].rows:
                self.items.setdefault(item_id(r.get("ItemType", 0), r.get("ItemTypeId", 0)), r)

    def doc(self, name):
        return self.docs.get(name.lower())

    def name(self, iid):
        r = self.items.get(int(iid))
        return _s(r.get("Name")) if r else ""

    def mob_name(self, mob):
        doc = self.doc("monster.sdata")
        if doc is None or not 0 <= int(mob) < len(doc.tables[0].rows):
            return ""
        return _s(doc.tables[0].rows[int(mob)][1].get("MobName"))

    def find(self, text, limit=500):
        t = text.strip().lower()
        out = []
        for iid, r in sorted(self.items.items()):
            name = _s(r.get("Name"))
            if not t or t in name.lower() or (t.isdigit() and int(t) in (iid, r.get("ItemTypeId"))):
                out.append((iid, name, r.get("ItemType", 0), r.get("ItemTypeId", 0), r.get("Grade", 0)))
                if len(out) >= limit:
                    break
        return out

    # ------------------------------------------------------------ usos dentro del cliente
    def merchants(self, iid):
        t, tid = divmod(int(iid), 1000)
        doc = self.doc("npcquest.sdata")
        out = []
        if doc is None:
            return out
        for tab in doc.tables:
            for _m, r in tab.rows:
                for it in r.get("Items") or []:
                    if isinstance(it, dict) and (it.get("ItemType"), it.get("ItemTypeId")) == (t, tid):
                        out.append((_s(r.get("Name")), "%s/%s" % (r.get("NpcType"), r.get("NpcTypeId")), tab.title))
                        break
        return out

    def quests(self, iid):
        t, tid = divmod(int(iid), 1000)
        doc = self.doc("npcquest.sdata")
        out = []
        if doc is None:
            return out
        for tab in doc.tables:
            if tab.title != "Quests":
                continue
            for _m, r in tab.rows:
                roles = []
                if (r.get("StartItemType"), r.get("StartItemId")) == (t, tid):
                    roles.append("start")
                for grp, role in (("RequiredItems", "need"), ("FarmItems", "farm")):
                    for it in r.get(grp) or []:
                        if isinstance(it, dict) and it.get("Count") and (it.get("Type"), it.get("TypeId")) == (t, tid):
                            roles.append(role)
                for res in r.get("Results") or []:
                    if not isinstance(res, dict):
                        continue
                    if res.get("NeedItemCount") and int(res.get("NeedItemId") or 0) == int(iid):
                        roles.append("need")
                    for j in (1, 2, 3):
                        if res.get("ItemCount%d" % j) and (res.get("ItemType%d" % j), res.get("ItemTypeId%d" % j)) \
                                == (t, tid):
                            roles.append("reward")
                if roles:
                    out.append(("%s %s" % (r.get("Id"), _s(r.get("Name"))), sorted(set(roles)),
                                r.get("MinLevel", 0)))
        return out

    def cash(self, iid):
        doc = self.doc("cash.sdata")
        out = []
        if doc is None:
            return out
        for _m, r in doc.tables[0].rows:
            n = sum(int(x.get("Count") or 0) for x in r.get("Items") or []
                    if isinstance(x, dict) and int(x.get("ItemId") or 0) == int(iid))
            if n:
                out.append((_s(r.get("ProductCode")).strip(), _s(r.get("ProductName")), n, r.get("Cost", 0)))
        return out

    def sets(self, iid):
        t, tid = divmod(int(iid), 1000)
        doc = self.doc("setitem.sdata")
        out = []
        if doc is None:
            return out
        for _m, r in doc.tables[0].rows:
            if any(isinstance(x, dict) and (x.get("Type"), x.get("TypeId")) == (t, tid) for x in r.get("Items") or []):
                out.append((r.get("Index"), _s(r.get("Name"))))
        return out


def server_diff(client_row, server_row):
    """Campos que significan lo mismo en Item.SData y en PS_GameDefs.Items y que no coinciden:
    [(campo, cliente, servidor)]."""
    from .sdata.sql import ITEM_COLS
    out = []
    if not client_row or not server_row:
        return out
    low = {k.lower(): v for k, v in server_row.items()}
    for col, field in ITEM_COLS:
        c = col.lower()
        if c not in low or c == "itemname" or field not in client_row:
            continue
        cv, sv = _s(client_row[field]), low[c]
        if sv is None:
            continue
        try:
            if isinstance(sv, int) and -32768 <= sv < 0:
                sv += 65536                     # SMALLINT de la base
            same = float(cv) == float(sv)
        except (TypeError, ValueError):
            same = str(cv).strip() == str(sv).strip()
        if not same:
            out.append((field, cv, sv))
    return out


def card(cd, iid, gm=None, assets=None):
    """Ficha del item iid. gm = gmdb.Gm conectado o None. assets = SahAssets para los modelos 3D o None."""
    iid = int(iid)
    row = cd.items.get(iid)
    out = dict(id=iid, type=iid // 1000, typeid=iid % 1000, client=row, server=None, diff=[], drops=[],
               in_game={}, products=[], grade_items=0, errors=[],
               merchants=cd.merchants(iid), quests=cd.quests(iid), cash=cd.cash(iid), sets=cd.sets(iid),
               models=[])
    if row is not None and assets is not None:
        try:
            from .sdata.views import item_3d_targets
            out["models"] = item_3d_targets(row, assets)
        except Exception:  # noqa
            pass
    out["gm_used"] = gm is not None
    if gm is not None:
        for key, fn in (("server", lambda: gm.item_row(iid)), ("in_game", lambda: gm.in_game(iid)),
                        ("products", lambda: gm.products(iid))):
            try:
                out[key] = fn()
            except Exception as e:  # noqa
                out["errors"].append("%s: %s" % (key, e))
        srv = out["server"] or {}
        grade = int({k.lower(): v for k, v in srv.items()}.get("grade") or (row or {}).get("Grade") or 0)
        if grade:
            try:
                n = gm.grade_size(grade)
                out["grade_items"] = n
                from .gmdb import drop_chance
                for mob, name, lvl, slot, rate in gm.droppers(grade):
                    per_kill = drop_chance(int(slot), int(rate)) / max(1, n)
                    out["drops"].append((mob, (name or cd.mob_name(mob) or "").strip(), lvl, slot, rate, per_kill))
            except Exception as e:  # noqa
                out["errors"].append("drops: %s" % e)
        out["diff"] = server_diff(row, srv)
    return out


def health(c, server_items=None, icon_ok=None):
    """Revision de "por que este item no sirve": [(ok True/False/None, clave, args)].
    server_items = {ItemID: fila} del Item.SData del servidor (None si no se encontro); icon_ok = True / False /
    None (no se pudo ver)."""
    from .sdata.views import WEAPON_TYPES, ARMOR_TYPES
    out = []
    row, srv = c.get("client"), c.get("server")
    out.append((row is not None, "ich_client" if row is not None else "ich_no_client", ()))
    if server_items is not None:            # sin Item.SData en el servidor: ps_game usa PS_GameDefs.Items
        srow = server_items.get(c["id"])
        if srow is None:
            out.append((False, "ich_no_srvsdata", ()))
        elif row is not None:
            diff = [(f, _s(row.get(f)), _s(srow.get(f))) for f in row if f in srow
                    if f not in ("Name", "Description") and _s(row.get(f)) != _s(srow.get(f))]
            if diff:
                out.append((False, "ich_srv_diff", (", ".join("%s %s/%s" % d for d in diff[:6]),)))
            else:
                out.append((True, "ich_srv_same", ()))
    if c.get("gm_used"):
        if srv is None:
            out.append((False, "ich_no_db", ()))
        elif c.get("diff"):
            out.append((False, "ich_db_diff", (", ".join("%s %s/%s" % d for d in c["diff"][:6]),)))
        else:
            out.append((True, "ich_db_same", ()))
    if row is not None:
        t = row.get("ItemType")
        if t in WEAPON_TYPES or t in ARMOR_TYPES:
            out.append((bool(c.get("models")), "ich_model" if c.get("models") else "ich_no_model", ()))
        if icon_ok is not None:
            out.append((icon_ok, "ich_icon" if icon_ok else "ich_no_icon", ()))
    return out
