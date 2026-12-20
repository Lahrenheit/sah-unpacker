# -*- coding: utf-8 -*-
"""Comparar el cliente con el servidor: Item.SData <-> PS_GameDefs.Items, Monster.SData <-> Mobs,
Cash.SData <-> ProductList (los mismos campos que "Importar de la base" y "Generar SQL").

  compare(doc, cols, rows, names)  -> Result con las diferencias, lo que solo esta en un lado y el plan
  fix_client(changes)              pone en el SData los valores del servidor
  server_plan(kind, changes, gm)   [(sql, args)] para poner en la base los valores del cliente

Lo que no coincide entre cliente y servidor es lo que hace que un item "diga una cosa y haga otra"."""
from .sdata import dbimport
from .sdata.schema import show, is_text

KINDS = ("Item", "Monster", "Cash")
FILES = {"Item": "item.sdata", "Monster": "monster.sdata", "Cash": "cash.sdata"}


class Result:
    def __init__(self, kind):
        self.kind = kind
        self.changes = []          # dbimport.Change: old = cliente, new = servidor
        self.only_server = []      # claves de la base sin fila en el cliente
        self.only_client = []      # (clave, nombre) del cliente sin fila en la base
        self.unmapped = []
        self.errors = []


def _client_name(kind, r):
    for k in ("Name", "MobName", "ProductName"):
        if k in r:
            return show(r[k]).strip()
    return ""


def compare(doc, cols, rows, names=False):
    kind = doc.kind
    res = Result(kind)
    p = dbimport.plan(doc, cols, rows, names)
    res.changes, res.unmapped, res.errors = p.changes, p.unmapped, p.errors
    res.only_server = list(p.missing)
    low = {c.lower(): i for i, c in enumerate(cols)}
    keys = set()
    for dbrow in rows:
        def get_col(c, dbrow=dbrow):
            i = low.get(c)
            return None if i is None else dbrow[i]
        try:
            k = dbimport._key_db(kind, get_col)
        except (TypeError, ValueError):
            k = None
        if k is not None:
            keys.add(k)
    for k, r in dbimport._index_sdata(doc).items():
        name = _client_name(kind, r)
        if k in keys:
            continue
        if kind == "Monster" and not name:
            continue                                   # huecos del Monster.SData
        if kind == "Item" and (k == (0, 0) or name.startswith("???") or not name):
            continue                                   # casillas vacias del Item.SData
        res.only_client.append((k, name))
    return res


def fix_client(changes):
    """Pone los valores del servidor en las filas del SData. Devuelve la cantidad de filas tocadas."""
    from .sdata.schema import set_value
    rows = set()
    for c in changes:
        set_value(c.row, c.path, c.typ, c.new)
        rows.add(id(c.row))
    return len(rows)


def _where(kind, row, gm):
    """(texto WHERE, args) de la fila del servidor que corresponde a la fila del cliente."""
    from .gmdb import ITEMS
    if kind == "Item":
        t, tid = int(row.get("ItemType", 0)), int(row.get("ItemTypeId", 0))
        if gm.has(ITEMS, "ItemID"):
            return "[ItemID] = ?", [t * 1000 + tid]
        return "[Type] = ? AND [TypeID] = ?", [t, tid]
    if kind == "Cash":
        return "[ProductCode] = ?", [show(row.get("ProductCode")).strip()]
    raise ValueError(kind)


TABLE = {"Item": "Items", "Monster": "Mobs", "Cash": "ProductList"}


def _value(c):
    v = c.old
    if is_text(c.typ):
        return v
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return v


def server_plan(kind, changes, gm, mob_ids=None, warnings=None):
    """UPDATE de la base con los valores del cliente (los cambios elegidos), agrupados por fila.
    mob_ids = {id(fila): MobID} para Monster (el MobID es el numero de fila del Monster.SData).
    Un texto mas largo que la columna de la base (MobName varchar(40)...) se corta y se anota en warnings."""
    cols = {f: dbcol for dbcol, f in dbimport._mapping(kind)}
    by_row = {}
    for c in changes:
        by_row.setdefault(id(c.row), (c.row, []))[1].append(c)
    out = []
    for row, cs in by_row.values():
        if kind == "Monster":
            mid = (mob_ids or {}).get(id(row))
            if mid is None:
                continue
            where, args = "[MobID] = ?", [mid]
        else:
            where, args = _where(kind, row, gm)
        sets, vals = [], []
        for c in cs:
            col = cols.get(c.label)
            if not col:
                continue
            sets.append("[%s] = ?" % col)
            v = _value(c)
            if isinstance(v, str) and hasattr(gm, "maxlen"):
                most = gm.maxlen(("PS_GameDefs", TABLE[kind]), col)
                if most and len(v) > most:
                    if warnings is not None:
                        warnings.append((col, v, most))
                    v = v[:most]
            from .sdata.sql import SMALLINT
            if kind == "Item" and col in SMALLINT and isinstance(v, int) and 32767 < v <= 65535:
                v -= 65536                          # SMALLINT de la base
            vals.append(v)
        if sets:
            out.append(("UPDATE [PS_GameDefs].[dbo].[%s] SET %s WHERE %s" % (TABLE[kind], ", ".join(sets), where),
                        vals + args))
    return out


def mob_index(doc):
    return {id(r): i for i, (_m, r) in enumerate(doc.tables[0].rows)}


def sql_text(plan):
    """El plan como texto .sql (para guardarlo o pasarlo a otro)."""
    def lit(v):
        if v is None:
            return "NULL"
        if isinstance(v, (int, float)):
            return repr(v)
        return "N'%s'" % str(v).replace("'", "''")
    out = []
    for text, args in plan:
        parts = text.split("?")
        s = parts[0]
        for a, rest in zip(args, parts[1:]):
            s += lit(a) + rest
        out.append(s + ";")
    return "\n".join(out) + "\n"
