# -*- coding: utf-8 -*-
"""Respaldar y restaurar un personaje (para devolverlo como estaba si un jugador pierde algo por un bug o un
error de un GM).

export(): guarda en un .json (historial\\personajes al lado del .exe) la fila de Chars y todas sus filas de las
tablas del personaje que existan (CharItems, CharSkills, CharQuickSlots, CharQuests, CharApplySkills,
CharSavePoint) y, si se pide, el banco de la cuenta (UserStoredItems, UserStoredMoney).
restore_plan(): el SQL que lo deja como en el archivo: UPDATE de Chars (sin tocar Id, nombre, cuenta ni si esta
conectado) y, para cada tabla, borra las filas actuales y vuelve a poner las guardadas. Los items cuyo ItemUID
ya esta en otro personaje o banco no se ponen (quedarian repetidos) y se avisa. Se ejecuta con el panel GM, asi
queda tambien la copia automatica para deshacer."""
import base64
import datetime
import decimal
import json
import os
import time

from .gmdb import CHARS, T

CHAR_TABLES = ("CharItems", "CharSkills", "CharQuickSlots", "CharQuests", "CharApplySkills", "CharSavePoint")
BANK_TABLES = ("UserStoredItems", "UserStoredMoney")
KEEP = {"charid", "charname", "useruid", "userid", "serverid", "loginstatus"}
ITEM_TABLES = ("CharItems", "UserStoredItems")


def _enc(v):
    if isinstance(v, datetime.datetime):
        return {"__dt": v.isoformat()}
    if isinstance(v, datetime.date):
        return {"__d": v.isoformat()}
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {"__b": base64.b64encode(bytes(v)).decode("ascii")}
    if isinstance(v, decimal.Decimal):
        return {"__n": str(v)}
    return v


def _dec(v):
    if isinstance(v, dict):
        if "__dt" in v:
            return datetime.datetime.fromisoformat(v["__dt"])
        if "__d" in v:
            return datetime.date.fromisoformat(v["__d"])
        if "__b" in v:
            return base64.b64decode(v["__b"])
        if "__n" in v:
            return decimal.Decimal(v["__n"])
    return v


def folder():
    from .gui.history import base_dir
    d = os.path.join(base_dir(), "personajes")
    os.makedirs(d, exist_ok=True)
    return d


def find_chars(gm, text, limit=200):
    """[(CharID, CharName, Level, UserUID, conectado)] por nombre (o Id)."""
    c = gm.cols(CHARS)
    login = "[LoginStatus]" if "loginstatus" in c else "0"
    where, args = "[CharName] LIKE ?", ["%" + text.strip() + "%"]
    if text.strip().isdigit():
        where += " OR [CharID] = ?"
        args.append(int(text.strip()))
    rows = gm.q("SELECT TOP (%d) [CharID], [CharName], [Level], [UserUID], %s FROM %s WHERE %s ORDER BY [CharName]"
                % (limit, login, T(CHARS), where), *args)[1]
    return [tuple(r) for r in rows]


def _rows(gm, table, key, value):
    cols, rows = gm.q("SELECT * FROM %s WHERE [%s] = ?" % (T(table), key), value)
    return cols, [[_enc(v) for v in r] for r in rows]


def export(gm, char_id, bank=True):
    cols, rows = _rows(gm, CHARS, "CharID", char_id)
    if not rows:
        raise ValueError("CharID %s" % char_id)
    ch = dict(zip(cols, rows[0]))
    data = {"version": 1, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "server": getattr(gm.db, "server", ""),
            "char_id": char_id, "name": str(ch.get("CharName", "")).strip(), "user_uid": ch.get("UserUID"),
            "level": ch.get("Level"), "tables": {"Chars": {"cols": cols, "rows": rows}}}
    for t in CHAR_TABLES:
        if gm.has(("PS_GameData", t), "CharID"):
            c, r = _rows(gm, ("PS_GameData", t), "CharID", char_id)
            data["tables"][t] = {"cols": c, "rows": r}
    if bank and ch.get("UserUID") is not None:
        for t in BANK_TABLES:
            if gm.has(("PS_GameData", t), "UserUID"):
                c, r = _rows(gm, ("PS_GameData", t), "UserUID", ch["UserUID"])
                data["tables"][t] = {"cols": c, "rows": r}
    return data


def save(data):
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in data["name"])[:40] or str(data["char_id"])
    p = os.path.join(folder(), "%s_%s.json" % (safe, data["date"].replace(":", "").replace(" ", "_")))
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    return p


def load(path):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if not isinstance(d, dict) or "tables" not in d or "Chars" not in d["tables"]:
        raise ValueError("no es un respaldo de personaje")
    return d


def summary(data):
    t = data["tables"]
    return {k: len(v["rows"]) for k, v in t.items()}


def restore_plan(gm, data, bank=False, char_id=None):
    """([(sql, args)], avisos). char_id = a que personaje (por defecto el mismo del archivo)."""
    char_id = data["char_id"] if char_id is None else char_id
    plan, notes = [], []
    t = data["tables"]
    cols = t["Chars"]["cols"]
    row = [_dec(v) for v in t["Chars"]["rows"][0]]
    have = gm.cols(CHARS)
    sets = [(c, v) for c, v in zip(cols, row) if c.lower() not in KEEP and c.lower() in have]
    plan.append(("UPDATE %s SET %s WHERE [CharID] = ?" % (T(CHARS), ", ".join("[%s] = ?" % c for c, _v in sets)),
                 [v for _c, v in sets] + [char_id]))
    user_uid = data.get("user_uid")
    if char_id != data["char_id"]:
        r = gm.q("SELECT [UserUID] FROM %s WHERE [CharID] = ?" % T(CHARS), char_id)[1]
        user_uid = r[0][0] if r else user_uid
    names = list(CHAR_TABLES) + (list(BANK_TABLES) if bank else [])
    for name in names:
        if name not in t:
            continue
        key = "UserUID" if name in BANK_TABLES else "CharID"
        kval = user_uid if key == "UserUID" else char_id
        table = ("PS_GameData", name)
        if not gm.has(table, key):
            notes.append(("cr_no_table", name))
            continue
        tcols = [c for c in t[name]["cols"] if c.lower() in gm.cols(table)]
        idx = [t[name]["cols"].index(c) for c in tcols]
        rows = [[_dec(r[i]) for i in idx] for r in t[name]["rows"]]
        for r in rows:
            for j, c in enumerate(tcols):
                if c.lower() == key.lower():
                    r[j] = kval
        if name in ITEM_TABLES and "itemuid" in [c.lower() for c in tcols]:
            k = [c.lower() for c in tcols].index("itemuid")
            uids = [r[k] for r in rows if r[k] is not None]
            taken = set()
            excl = {"CharItems": ("CharID", char_id), "UserStoredItems": ("UserUID", user_uid) if bank else None}
            for other in ITEM_TABLES:
                ot = ("PS_GameData", other)
                if not uids or not gm.has(ot, "ItemUID"):
                    continue
                for i in range(0, len(uids), 500):
                    part = uids[i:i + 500]
                    q = "SELECT [ItemUID] FROM %s WHERE [ItemUID] IN (%s)" % (T(ot), ",".join("?" * len(part)))
                    args = list(part)
                    if excl.get(other):                  # esas filas se borran antes de poner las guardadas
                        q += " AND NOT ([%s] = ?)" % excl[other][0]
                        args.append(excl[other][1])
                    taken |= {r2[0] for r2 in gm.q(q, *args)[1]}
            if taken:
                notes.append(("cr_uid_taken", name, len(taken)))
                rows = [r for r in rows if r[k] not in taken]
        plan.append(("DELETE FROM %s WHERE [%s] = ?" % (T(table), key), [kval]))
        ident = _identity(gm, table)
        on = ident and ident.lower() in [c.lower() for c in tcols]
        if on and rows:
            plan.append(("SET IDENTITY_INSERT %s ON" % T(table), []))
        for r in rows:
            plan.append(("INSERT INTO %s (%s) VALUES (%s)" % (T(table), ", ".join("[%s]" % c for c in tcols),
                                                             ", ".join("?" * len(tcols))), r))
        if on and rows:
            plan.append(("SET IDENTITY_INSERT %s OFF" % T(table), []))
    return plan, notes


def _identity(gm, table):
    from .dbbackup import identity_col
    with gm.db.lock:
        return identity_col(gm.db.con.cursor(), T(table))


def is_online(gm, char_id):
    if "loginstatus" not in gm.cols(CHARS):
        return False
    r = gm.q("SELECT [LoginStatus] FROM %s WHERE [CharID] = ?" % T(CHARS), char_id)[1]
    return bool(r and r[0][0])
