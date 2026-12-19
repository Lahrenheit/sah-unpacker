# -*- coding: utf-8 -*-
"""Traer datos de la base del servidor (PS_GameDefs) a un SData del cliente, como "Import from DB" de GX Studio.

  Items       -> Item.SData      clave Type + TypeID (o ItemID = Type*1000 + TypeID)
  Mobs        -> Monster.SData   clave MobID = numero de fila
  Skills      -> Skill.SData / NpcSkill.SData   clave SkillID + SkillLevel
  ProductList -> Cash.SData      clave ProductCode

Solo se cambian las filas que ya existen en el SData y los campos que tienen la misma columna en la base
(las mismas equivalencias que usa "Generar SQL"). Los nombres solo si se pide (el cliente puede estar traducido).
Primero se arma un plan (que cambia) y despues se aplica: asi se puede revisar antes."""
from .schema import get, set_value, show, is_text
from .sql import ITEM_COLS, SKILL_COLS

# Monster.SData: solo los campos que significan lo mismo en el cliente y en el servidor (GX Studio, SYNC_FIELDS)
MOB_COLS = [("MobName", "MobName"), ("Level", "Level"), ("AI", "Ai"), ("HP", "Hp"), ("Size", "Size"),
            ("Attrib", "Element"), ("NormalTime", "NormalTime"), ("NormalStep", "NormalStep"),
            ("ChaseTime", "ChaseTime"), ("ChaseStep", "ChaseStep"), ("QuestItemID", "QuestItemId")]
CASH_COLS = [("ProductName", "ProductName"), ("BuyCost", "Cost")] + [
    c for i in range(1, 25) for c in (("ItemID%d" % i, "Items%d.ItemId" % i), ("ItemCount%d" % i, "Items%d.Count" % i))]
NAME_COLS = {"itemname", "mobname", "skillname", "productname"}
# campos de 1 byte en el cliente que en la base pueden ser mas grandes (Data Studio, MIT: "a value the client cuts to
# a byte, the server's reach 900"): se compara y se trae solo el byte bajo
LOW_BYTE = {"Skill": ("WeaponValue",), "NpcSkill": ("WeaponValue",)}

TABLES = {"Item": "Items", "Monster": "Mobs", "Skill": "Skills", "NpcSkill": "Skills", "Cash": "ProductList"}


def supported(kind):
    return kind in TABLES


def select_sql(kind):
    return "SELECT * FROM [PS_GameDefs].[dbo].[%s]" % TABLES[kind]


def _mapping(kind):
    cols = {"Item": ITEM_COLS, "Monster": MOB_COLS, "Skill": SKILL_COLS, "NpcSkill": SKILL_COLS,
            "Cash": CASH_COLS}[kind]
    return [(c.strip("[]"), f) for c, f in cols]


def _db_text(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else repr(v)
    if isinstance(v, (bytes, bytearray)):
        return None
    s = str(v).rstrip()
    if hasattr(v, "as_tuple"):                     # Decimal
        s = str(int(v)) if v == int(v) else s
    return s


class Change:
    __slots__ = ("row", "label", "path", "typ", "old", "new", "name")

    def __init__(self, row, label, path, typ, old, new, name):
        self.row, self.label, self.path, self.typ, self.old, self.new, self.name = row, label, path, typ, old, new, name


class Plan:
    def __init__(self):
        self.changes = []          # [Change]
        self.rows = 0              # filas del SData que cambian
        self.matched = 0           # filas de la base que tienen fila en el SData
        self.missing = []          # claves de la base sin fila en el SData
        self.errors = []           # (clave, campo, valor, error)
        self.unmapped = []         # columnas esperadas que la base no tiene

    def apply(self):
        """Cambia las filas. Devuelve el set de filas (id) cambiadas."""
        done = set()
        for c in self.changes:
            set_value(c.row, c.path, c.typ, c.new)
            done.add(id(c.row))
        return done


def _key_db(kind, get_col):
    if kind == "Item":
        t, i = get_col("type"), get_col("typeid")
        if t is None or i is None:
            iid = get_col("itemid")
            if iid is None:
                return None
            return divmod(int(iid), 1000)
        return int(t), int(i)
    if kind == "Monster":
        v = get_col("mobid")
        return None if v is None else int(v)
    if kind in ("Skill", "NpcSkill"):
        a, b = get_col("skillid"), get_col("skilllevel")
        return None if a is None or b is None else (int(a), int(b))
    if kind == "Cash":
        v = get_col("productcode")
        return None if v is None else str(v).strip()
    return None


def _index_sdata(doc):
    kind = doc.kind
    t = doc.tables[0]
    out = {}
    for n, (meta, r) in enumerate(t.rows):
        if kind == "Item":
            k = (r["ItemType"], r["ItemTypeId"])
        elif kind == "Monster":
            k = n
        elif kind in ("Skill", "NpcSkill"):
            if not r["SkillLevel"]:
                continue                                # nivel vacio
            k = (meta.get("SkillId"), r["SkillLevel"])
        elif kind == "Cash":
            k = show(r["ProductCode"]).strip()
            if not k:
                continue
        else:
            continue
        out.setdefault(k, r)
    return out


def plan(doc, cols, rows, names=False):
    """cols = nombres de columnas de la base, rows = filas (tuplas). Devuelve un Plan."""
    kind = doc.kind
    if not supported(kind):
        raise ValueError(kind)
    t = doc.tables[0]
    lab = {c[0]: c for c in t.cols}
    low = {c.lower(): i for i, c in enumerate(cols)}
    p = Plan()
    mapping = []
    for dbcol, field in _mapping(kind):
        if field not in lab:
            continue
        if dbcol.lower() in NAME_COLS and not names:
            continue
        if dbcol.lower() not in low:
            p.unmapped.append(dbcol)
            continue
        mapping.append((low[dbcol.lower()], lab[field]))
    index = _index_sdata(doc)
    changed_rows = set()
    for dbrow in rows:
        def get_col(c, dbrow=dbrow):
            i = low.get(c)
            return None if i is None else dbrow[i]
        try:
            key = _key_db(kind, get_col)
        except (TypeError, ValueError):
            key = None
        if key is None:
            continue
        r = index.get(key)
        if r is None and kind == "NpcSkill" and key[1] >= 100:
            r = index.get((key[0], 1))              # skills de monstruo: nivel 100 en la base, 1 en el cliente
        if r is None:
            p.missing.append(key)
            continue
        p.matched += 1
        for ci, (label, path, typ) in mapping:
            new = _db_text(dbrow[ci])
            if new is None:
                continue
            old = show(get(r, path))
            if not is_text(typ):
                if typ == "u8" and label == "Range" and kind == "Item" and r.get("ItemType") in (25, 44, 100, 101, 102):
                    try:                                # EP5: el cliente guarda el byte bajo del ID de la skill
                        if int(float(new)) > 255:
                            new = str(int(float(new)) & 255)
                    except ValueError:
                        pass
                if typ == "u8" and label in LOW_BYTE.get(kind, ()):
                    try:                                # la base guarda hasta 900; el cliente solo el byte bajo
                        if int(float(new)) > 255:
                            new = str(int(float(new)) & 255)
                    except ValueError:
                        pass
                if typ == "u16":                        # SMALLINT de la base: 44061 se guarda como -21475
                    try:
                        if -32768 <= int(float(new)) < 0:
                            new = str(int(float(new)) + 65536)
                    except ValueError:
                        pass
                try:
                    same = float(old) == float(new)
                except ValueError:
                    same = False
                if same:
                    continue
                try:
                    probe = {"v": 0}
                    set_value(probe, ("v",), typ, new)
                    new = show(probe["v"])
                except ValueError as e:
                    p.errors.append((key, label, new, str(e)))
                    continue
            elif old.rstrip() == new:
                continue                                # la base rellena con espacios
            name = show(r[t.name_col]) if t.name_col and t.name_col in r else str(key)
            p.changes.append(Change(r, label, path, typ, old, new, name))
            changed_rows.add(id(r))
    p.rows = len(changed_rows)
    return p
