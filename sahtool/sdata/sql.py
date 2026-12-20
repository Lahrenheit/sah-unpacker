# -*- coding: utf-8 -*-
"""Consultas SQL para la base del servidor (SQL Server, base PS_GameDefs) a partir de los SData.

Columnas y equivalencias tomadas de shStudio (MIT, ver licenses/):
  Item.SData  -> [PS_GameDefs].[dbo].[Items]       clave ItemID = Type*1000 + TypeID
  Skill.SData -> [PS_GameDefs].[dbo].[Skills]      clave SkillID + SkillLevel
  Cash.SData  -> [PS_GameDefs].[dbo].[ProductList] clave ProductCode

Modos:
  'upsert'  por cada fila: si existe UPDATE, si no INSERT (no borra nada; lo recomendado)
  'replace' borra la tabla (o los skills de jugador) e inserta todas las filas, como shStudio
"""
from .schema import show

DB = "[PS_GameDefs].[dbo]"
BATCH = 200

# (columna en la DB, campo del SData)
ITEM_COLS = [
    ("ItemName", "Name"), ("Type", "ItemType"), ("TypeID", "ItemTypeId"), ("Reqlevel", "MinLevel"),
    ("Country", "Country"), ("Attackfighter", "AttackFighter"), ("Defensefighter", "DefenseFighter"),
    ("Patrolrogue", "PatrolRogue"), ("Shootrogue", "ShootRogue"), ("Attackmage", "AttackMage"),
    ("Defensemage", "DefenseMage"), ("Grow", "Grow"), ("ReqStr", "ReqStr"), ("ReqDex", "ReqDex"),
    ("ReqRec", "ReqRec"), ("ReqInt", "ReqInt"), ("ReqWis", "ReqWis"), ("Reqluc", "ReqLuc"), ("ReqVg", "ReqVg"),
    ("ReqOg", "ReqOg"), ("ReqIg", "ReqIg"), ("Range", "Range"), ("AttackTime", "AttackTime"), ("Attrib", "Attrib"),
    ("Special", "Special"), ("Slot", "Slot"), ("Quality", "Quality"), ("Effect1", "Attack"),
    ("Effect2", "AttackAdd"), ("Effect3", "Def"), ("Effect4", "Resist"), ("ConstHP", "Hp"), ("ConstSP", "Sp"),
    ("ConstMP", "Mp"), ("ConstStr", "Str"), ("ConstDex", "Dex"), ("ConstRec", "Rec"), ("ConstInt", "Int"),
    ("ConstWis", "Wis"), ("ConstLuc", "Luc"), ("Speed", "Speed"), ("Exp", "Exp"), ("Buy", "BuyPrice"),
    ("Sell", "SellPrice"), ("Grade", "Grade"), ("Drop", "Drop"), ("Server", "Server"), ("Count", "Count"),
]

SKILL_COLS = [
    ("SkillName", "Name"), ("Country", "Country"), ("Attackfighter", "AttackFighter"),
    ("Defensefighter", "DefenseFighter"), ("Patrolrogue", "PatrolRogue"), ("Shootrogue", "ShootRogue"),
    ("Attackmage", "AttackMage"), ("Defensemage", "DefenseMage"), ("PrevSkillID", "PrevSkill"),
    ("ReqLevel", "RequiredLevel"), ("Grow", "Grow"), ("SkillPoint", "Point"), ("TypeShow", "TypeShow"),
    ("TypeAttack", "TypeAttack"), ("TypeEffect", "TypeEffect"), ("TypeDetail", "TypeDetail"),
] + [("NeedWeapon%d" % i, "NeedWeapon%d" % i) for i in range(1, 16)] + [
    ("Shield", "Shield"), ("SP", "SP"), ("MP", "MP"), ("ReadyTime", "ReadyTime"), ("ResetTime", "ResetTime"),
    ("AttackRange", "AttackRange"), ("StateType", "StateType"), ("AttrType", "AttribType"), ("[Disable]", "Disable"),
    ("SuccessType", "SuccessType"), ("SuccessValue", "SuccessValue"), ("TargetType", "TargetType"),
    ("ApplyRange", "ApplyRange"), ("MultiAttack", "MultiAttack"), ("KeepTime", "KeepTime"), ("Weapon1", "Weapon1"),
    ("Weapon2", "Weapon2"), ("Weaponvalue", "WeaponValue"), ("Bag", "Bag"), ("Arrow", "Arrow"),
    ("DamageType", "DamageType"), ("DamageHP", "DamageHP"), ("DamageSP", "DamageSP"), ("DamageMP", "DamageMP"),
    ("TimeDamageType", "TimeDamageType"), ("TimeDamageHP", "TimeDamageHP"), ("TimeDamageSP", "TimeDamageSP"),
    ("TimeDamageMP", "TimeDamageMP"), ("AddDamageHP", "AddDamageHP"), ("AddDamageSP", "AddDamageSP"),
    ("AddDamageMP", "AddDamageMP"),
] + [c for i in range(1, 11) for c in (("AbilityType%d" % i, "AbilityType%d" % i),
                                         ("AbilityValue%d" % i, "AbilityValue%d" % i))] + [
    ("HealHP", "HealHP"), ("HealSP", "HealSP"), ("HealMP", "HealMP"), ("TimeHealHP", "TimeHealHP"),
    ("TimeHealSP", "TimeHealSP"), ("TimeHealMP", "TimeHealMP"), ("DefenceType", "DefenseType"),
    ("DefenceValue", "DefenseValue"), ("LimitHP", "LimitHP"), ("FixRange", "FixRange"),
    ("ChangeType", "ChangeType"), ("ChangeLevel", "ChangeLevel"),
]


def q(v):
    """Valor SQL: numeros tal cual, textos como N'...' con comillas duplicadas."""
    if isinstance(v, (int, float)):
        return str(v)
    return "N'" + str(v).replace("'", "''") + "'"


# Columnas SMALLINT de Items: el SData guarda 0-65535 y la base -32768..32767 (como hace shStudio: 44061 -> -21475)
SMALLINT = {"Reqluc", "ReqVg", "ReqStr", "ReqDex", "ReqRec", "ReqInt", "ReqWis", "Range", "Quality", "Effect1",
            "Effect2", "Effect3", "Effect4", "ConstHP", "ConstSP", "ConstMP", "ConstStr", "ConstDex", "ConstRec",
            "ConstInt", "ConstWis", "ConstLuc", "Grade"}


# consumibles cuyo Range es el ID de la skill que lanzan (GX Studio, install.preserve_item_spell_ids)
SPELL_TYPES = frozenset((25, 44, 100, 101, 102))


def _val(row, field):
    v = row.get(field)
    if v is None:
        return 0
    return show(v) if not isinstance(v, (int, float)) else v


def _ival(row, field, col):
    v = _val(row, field)
    if col in SMALLINT and isinstance(v, int) and 32767 < v <= 65535:
        return v - 65536
    return v


def b(c):
    """Nombre de columna entre corchetes: Drop, Count, Server, Range, Exp... son palabras de SQL Server."""
    c = str(c)
    return c if c.startswith("[") else "[%s]" % c


def _upsert(table, key, cols, extra_set=(), extra_ins=(), set_expr=None):
    """key = [(col, valor)], cols = [(col, valor)]. set_expr = {col: expresion SQL} para el UPDATE en lugar del
    valor (el INSERT usa el valor)."""
    set_expr = set_expr or {}
    where = " AND ".join("%s=%s" % (b(k), q(v)) for k, v in key)
    sets = ", ".join(["%s=%s" % (b(c), set_expr.get(c, q(v))) for c, v in cols] + list(extra_set))
    names = ", ".join([b(k) for k, _ in key] + [b(c) for c, _ in cols] + [b(c) for c, _ in extra_ins])
    vals = ", ".join([q(v) for _, v in key] + [q(v) for _, v in cols] + [v for _, v in extra_ins])
    return ("IF EXISTS (SELECT 1 FROM %s.%s WHERE %s)\n    UPDATE %s.%s SET %s WHERE %s;\n"
            "ELSE\n    INSERT INTO %s.%s (%s) VALUES (%s);\n" % (
                DB, table, where, DB, table, sets, where, DB, table, names, vals))


def _insert(table, key, cols, extra_ins=()):
    names = ", ".join([b(k) for k, _ in key] + [b(c) for c, _ in cols] + [b(c) for c, _ in extra_ins])
    vals = ", ".join([q(v) for _, v in key] + [q(v) for _, v in cols] + [v for _, v in extra_ins])
    return "INSERT INTO %s.%s (%s) VALUES (%s);\n" % (DB, table, names, vals)


def supported(kind):
    return kind in ("Item", "Skill", "NpcSkill", "Cash")


def _skill_cols(row):
    return [(c, _val(row, f)) for c, f in SKILL_COLS if f in row]


def generate(doc, rows=None, mode="upsert"):
    """Script T-SQL para doc (SDataDoc). rows = [(meta, fila)] a incluir (None = todas)."""
    kind = doc.kind
    if not supported(kind):
        raise ValueError(kind)
    t = doc.tables[0]
    rows = t.rows if rows is None else rows
    head = ["-- Generado por SAH Unpacker Tool desde %s (%s, %s)" % (doc.name, kind, doc.ep_name),
            "-- Modo: %s   Filas: %d" % (mode, len(rows)),
            "-- Se ejecuta en lotes de %d (cada lote en su transaccion: si uno falla, se deshace solo ese)." % BATCH,
            "USE [PS_GameDefs];", "GO", "SET NOCOUNT ON;", "SET XACT_ABORT ON;", "GO"]
    out = []
    if kind == "Item":
        if mode == "replace":
            out.append("DELETE FROM %s.[Items];" % DB)
        narrow = any(c[0] == "Range" and c[2] == "u8" for c in t.cols)
        for _, r in rows:
            key = [("ItemID", r["ItemType"] * 1000 + r["ItemTypeId"])]
            cols = [(c, _ival(r, f, c)) for c, f in ITEM_COLS]
            expr = None
            if narrow and r.get("ItemType") in SPELL_TYPES:
                # EP5: el SData guarda solo el byte bajo del ID de la skill que usa el consumible; si la base tiene
                # el ID entero (mas de 255) con ese mismo byte bajo, se deja el de la base (como GX Studio)
                v = int(_val(r, "Range") or 0)
                expr = {"Range": "CASE WHEN [Range] > 255 AND ([Range] & 255) = %d THEN [Range] ELSE %d END" % (v, v)}
            out.append(_upsert("[Items]", key, cols, set_expr=expr) if mode == "upsert"
                       else _insert("[Items]", key, cols))
    elif kind in ("Skill", "NpcSkill"):
        if mode == "replace":
            out.append("DELETE FROM %s.[Skills] WHERE [SkillLevel]%s;" % (DB, "=100" if kind == "NpcSkill" else "<100"))
        for meta, r in rows:
            key = [("SkillID", meta["SkillId"]), ("SkillLevel", r["SkillLevel"])]
            cols = _skill_cols(r)
            if r["SkillLevel"] == 0 and not show(r["Name"]):
                continue                                     # nivel vacio
            if mode == "upsert":
                # Weaponvalue: el cliente guarda un byte y la base hasta 900; si la base tiene uno mas grande con el
                # mismo byte bajo, se deja el de la base
                wv = int(_val(r, "WeaponValue") or 0) if "WeaponValue" in r else None
                expr = None if wv is None else {
                    "Weaponvalue": "CASE WHEN [Weaponvalue] > 255 AND ([Weaponvalue] & 255) = %d THEN [Weaponvalue] "
                                   "ELSE %d END" % (wv, wv)}
                out.append(_upsert("[Skills]", key, cols, ("[UpdateDate]=GETDATE()",), (("UpdateDate", "GETDATE()"),),
                                   set_expr=expr))
            else:
                out.append(_insert("[Skills]", key, cols, (("UpdateDate", "GETDATE()"),)))
    elif kind == "Cash":
        if mode == "replace":
            out.append("DELETE FROM %s.[ProductList];" % DB)
        for _, r in rows:
            code = show(r["ProductCode"])
            if not code:
                continue
            cols = [("ProductName", show(r["ProductName"])), ("BuyCost", r["Cost"])]
            for i, it in enumerate(r["Items"], 1):
                cols += [("ItemID%d" % i, it["ItemId"]), ("ItemCount%d" % i, it["Count"])]
            key = [("ProductCode", code)]
            out.append(_upsert("[ProductList]", key, cols) if mode == "upsert" else _insert("[ProductList]", key, cols))
    body = []
    for i in range(0, len(out), BATCH):
        body += ["BEGIN TRANSACTION;"] + out[i:i + BATCH] + ["COMMIT TRANSACTION;", "GO"]
    return "\n".join(head + body + [""])


def split_batches(script):
    """Separa el script por las lineas GO (para ejecutarlo con pyodbc)."""
    parts, cur = [], []
    for line in script.splitlines():
        if line.strip().upper() == "GO":
            if any(x.strip() for x in cur):
                parts.append("\n".join(cur))
            cur = []
        else:
            cur.append(line)
    if any(x.strip() for x in cur):
        parts.append("\n".join(cur))
    return parts


def drivers():
    try:
        import pyodbc
    except ImportError:
        return None
    return [d for d in pyodbc.drivers() if "SQL Server" in d]


def _odbc(v):
    """Valor para la cadena de conexion: entre llaves si tiene ; { } o espacios al borde."""
    v = str(v)
    if any(c in v for c in ";{}") or v != v.strip():
        return "{" + v.replace("}", "}}") + "}"
    return v


def connect(server, user, password, database="PS_GameDefs", driver=None, trusted=False, timeout=10):
    """Conexion pyodbc al SQL Server (autocommit)."""
    import pyodbc
    drv = driver or (drivers() or ["SQL Server"])[-1]
    cs = "DRIVER={%s};SERVER=%s;DATABASE=%s;" % (drv, _odbc(server), _odbc(database))
    if trusted:
        cs += "Trusted_Connection=yes;"
    else:
        cs += "UID=%s;PWD=%s;" % (_odbc(user), _odbc(password))
    if "18" in drv or "17" in drv:
        cs += "TrustServerCertificate=yes;"
    return pyodbc.connect(cs, autocommit=True, timeout=timeout)


def backup_keys(doc, rows):
    """(tabla, columnas clave, [claves]) de las filas que va a tocar generate() (para la copia automatica)."""
    rows = doc.tables[0].rows if rows is None else rows
    if doc.kind == "Item":
        return DB + ".[Items]", ["ItemID"], [(r["ItemType"] * 1000 + r["ItemTypeId"],) for _, r in rows]
    if doc.kind in ("Skill", "NpcSkill"):
        return DB + ".[Skills]", ["SkillID", "SkillLevel"], [(m["SkillId"], r["SkillLevel"]) for m, r in rows]
    if doc.kind == "Cash":
        return DB + ".[ProductList]", ["ProductCode"], [(show(r["ProductCode"]),) for _, r in rows
                                                         if show(r["ProductCode"])]
    return None


def execute(script, server, user, password, database="PS_GameDefs", driver=None, trusted=False, before=None):
    """Ejecuta el script en SQL Server (necesita pyodbc). Devuelve la cantidad de lotes ejecutados.
    before(con) se llama antes (la copia automatica de las filas que se van a cambiar)."""
    con = connect(server, user, password, database, driver, trusted)
    n = 0
    try:
        if before is not None:
            before(con)
        cur = con.cursor()
        for b in split_batches(script):
            cur.execute(b)
            while cur.nextset():
                pass
            n += 1
    finally:
        con.close()
    return n
