# -*- coding: utf-8 -*-
"""Copia automatica antes de cambiar la base (SQL Server).

Antes de cada UPDATE / DELETE / INSERT del panel GM se leen las filas que se van a tocar y se arma el script
que las deja como estaban ("deshacer"). Al terminar, ese script queda en historial/base al lado del .exe y la
ventana del resultado tiene el boton Deshacer. Lo que no se puede leer (sentencias mas raras) queda anotado.

Tambien sirve para los cambios grandes del editor de SData (subir filas a PS_GameDefs): rows_backup() guarda las
filas de la tabla con esas claves antes de ejecutar el script."""
import datetime
import decimal
import os
import re
import time

MAX_ROWS = 200000
# Tablas sin clave primaria: con que columnas se reconoce cada fila (si estan y no son las que se cambian)
KEY_HINTS = {"mobs": ["MobID"], "mobitems": ["MobID", "ItemOrder"], "items": ["ItemID"], "chars": ["CharID"],
             "users_master": ["UserUID"], "charitems": ["ItemUID"], "skills": ["SkillID", "SkillLevel"],
             "productlist": ["ProductCode"], "usermaxgrow": ["UserUID"], "statusdefs": ["Level", "Job"],
             "expdefs": ["Level", "Grow"]}
KEEP = 200

_UPD = re.compile(r"^\s*UPDATE\s+(?:TOP\s*\(\s*\d+\s*\)\s+)?(\S+)\s+SET\s+(.*?)\s+WHERE\s+(.*?)\s*;?\s*$", re.I | re.S)
_DEL = re.compile(r"^\s*DELETE\s+(TOP\s*\(\s*\d+\s*\)\s+)?(?:FROM\s+)?(\S+)(?:\s+WHERE\s+(.*?))?\s*;?\s*$", re.I | re.S)
_INS = re.compile(r"^\s*INSERT\s+INTO\s+(\S+)\s*\((.*?)\)\s*VALUES\s*\((.*)\)\s*;?\s*$", re.I | re.S)
_NUM = re.compile(r"^-?\d+(\.\d+)?$")
_STR = re.compile(r"^N?'((?:[^']|'')*)'$", re.S)


def lit(v):
    """Valor como literal de T-SQL."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float, decimal.Decimal)):
        return str(v)
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "0x" + bytes(v).hex().upper()
    if isinstance(v, datetime.datetime):
        return "'%s'" % v.strftime("%Y-%m-%dT%H:%M:%S.") + "%03d'" % (v.microsecond // 1000)
    if isinstance(v, (datetime.date, datetime.time)):
        return "'%s'" % v.isoformat()
    return "N'%s'" % str(v).replace("'", "''")


def plan_text(plan):
    out = []
    for text, args in plan:
        parts = text.split("?")
        s = parts[0]
        for a, rest in zip(args, parts[1:]):
            s += lit(a) + rest
        out.append(s.rstrip().rstrip(";") + ";")
    return "\n".join(out) + "\n"


def split_top(s):
    """Separa por comas que no estan dentro de parentesis ni de comillas."""
    out, depth, q, cur = [], 0, False, ""
    for ch in s:
        if ch == "'":
            q = not q
        elif not q and ch == "(":
            depth += 1
        elif not q and ch == ")":
            depth -= 1
        elif not q and depth == 0 and ch == ",":
            out.append(cur.strip())
            cur = ""
            continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _col(expr):
    m = re.match(r"^\s*\[?([\w ]+?)\]?\s*$", expr)
    return m.group(1) if m else None


def _b(name):
    return "[%s]" % name.replace("]", "]]")


def _parts(table):
    """'[PS_GameData].[dbo].[Chars]' -> ('PS_GameData', 'dbo', 'Chars')."""
    p = [x.strip("[]") for x in re.findall(r"\[[^\]]+\]|[^.\[\]]+", table)]
    if len(p) == 3:
        return p[0], p[1], p[2]
    if len(p) == 2:
        return None, p[0], p[1]
    return None, "dbo", p[-1]


def _try(cur, q, *args):
    try:
        cur.execute(q, *args)
        return cur.fetchall() if cur.description else []
    except Exception:  # noqa  (otra base, permisos: sin datos)
        return None


def pk_cols(cur, table):
    db, sch, name = _parts(table)
    pre = (_b(db) + ".") if db else ""
    rows = _try(cur, "SELECT kc.COLUMN_NAME FROM %sINFORMATION_SCHEMA.TABLE_CONSTRAINTS tc "
                     "JOIN %sINFORMATION_SCHEMA.KEY_COLUMN_USAGE kc ON kc.CONSTRAINT_NAME = tc.CONSTRAINT_NAME "
                     "AND kc.TABLE_SCHEMA = tc.TABLE_SCHEMA AND kc.TABLE_NAME = tc.TABLE_NAME "
                     "WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY' AND tc.TABLE_SCHEMA = ? AND tc.TABLE_NAME = ? "
                     "ORDER BY kc.ORDINAL_POSITION" % (pre, pre), sch, name)
    return [r[0] for r in rows or []]


def identity_col(cur, table):
    db, sch, name = _parts(table)
    pre = (_b(db) + ".") if db else ""
    full = ".".join(_b(x) for x in (db, sch, name) if x)
    rows = _try(cur, "SELECT c.name FROM %ssys.columns c WHERE c.object_id = OBJECT_ID(?) AND c.is_identity = 1" % pre,
                full)
    return rows[0][0] if rows else None


def _select(cur, table, where, args, top=""):
    cur.execute("SELECT %s* FROM %s%s" % (top, table, (" WHERE " + where) if where else ""), *args)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchmany(MAX_ROWS + 1) if hasattr(cur, "fetchmany") else cur.fetchall()
    if len(rows) > MAX_ROWS:
        raise OverflowError("mas de %d filas" % MAX_ROWS)
    return cols, [tuple(r) for r in rows]


def _cond(cols, vals):
    parts, args = [], []
    for c, v in zip(cols, vals):
        if v is None:
            parts.append("%s IS NULL" % _b(c))
        else:
            parts.append("%s = ?" % _b(c))
            args.append(v)
    return " AND ".join(parts) or "1 = 0", args


def _inserts(table, cols, rows, ident):
    if not rows:
        return []
    out = []
    if ident and ident in cols:
        out.append(("SET IDENTITY_INSERT %s ON" % table, []))
    names = ", ".join(_b(c) for c in cols)
    for r in rows:
        out.append(("INSERT INTO %s (%s) VALUES (%s)" % (table, names, ", ".join("?" * len(cols))), list(r)))
    if ident and ident in cols:
        out.append(("SET IDENTITY_INSERT %s OFF" % table, []))
    return out


def before(cur, text, args):
    """Antes de ejecutar text: devuelve (deshacer, despues, nota).
    deshacer = [(sql, args)] o None; despues(cur) se llama tras ejecutar y devuelve mas deshacer (INSERT)."""
    m = _UPD.match(text)
    if m:
        table, sets, where = m.groups()
        n_set = sets.count("?")
        changed = [c for c in (_col(a.split("=", 1)[0]) for a in split_top(sets)) if c]
        if not changed:
            return None, None, "UPDATE sin columnas reconocibles"
        cols, rows = _select(cur, table, where, list(args[n_set:]))
        if not rows:
            return [], None, None
        keys = [k for k in pk_cols(cur, table) if k not in changed]
        lower = {c.lower(): i for i, c in enumerate(cols)}
        chg = [c for c in cols if c.lower() in {x.lower() for x in changed}]
        chg_low = {x.lower() for x in changed}
        if not keys:
            hint = KEY_HINTS.get(_parts(table)[2].lower(), [])
            hint = [next(c for c in cols if c.lower() == h.lower()) for h in hint
                    if h.lower() in lower and h.lower() not in chg_low]
            if hint and len(hint) == len(KEY_HINTS.get(_parts(table)[2].lower(), [])):
                keys = hint
        if not keys:
            keys = [c for c in cols if c.lower() not in chg_low]
        out = []
        for r in rows:
            cond, cargs = _cond(keys, [r[lower[k.lower()]] for k in keys])
            out.append(("UPDATE %s SET %s WHERE %s" % (table, ", ".join("%s = ?" % _b(c) for c in chg), cond),
                        [r[lower[c.lower()]] for c in chg] + cargs))
        return out, None, None
    m = _DEL.match(text)
    if m:
        top, table, where = m.groups()
        top = ("TOP (%s) " % re.sub(r"\D", "", top)) if top else ""
        cols, rows = _select(cur, table, where, list(args), top)
        return _inserts(table, cols, rows, identity_col(cur, table)), None, None
    m = _INS.match(text)
    if m:
        table, names, values = m.groups()
        names = [_col(x) for x in split_top(names)]
        vals = split_top(values)
        if len(names) != len(vals) or None in names:
            return None, None, "INSERT sin columnas reconocibles"
        ai, known = 0, []
        for c, v in zip(names, vals):
            if v == "?":
                known.append((c, args[ai]))
                ai += 1
                continue
            ai += v.count("?")
            if _NUM.match(v):
                known.append((c, decimal.Decimal(v) if "." in v else int(v)))
            elif _STR.match(v):
                known.append((c, _STR.match(v).group(1).replace("''", "'")))
        ident = identity_col(cur, table)

        def after(cur2):
            if ident and ident not in names:
                got = _try(cur2, "SELECT CAST(SCOPE_IDENTITY() AS bigint)")
                if got and got[0][0] is not None:
                    return [("DELETE FROM %s WHERE %s = ?" % (table, _b(ident)), [got[0][0]])]
            if not known:
                return None
            cond, cargs = _cond([k for k, _ in known], [v for _, v in known])
            return [("DELETE FROM %s WHERE %s" % (table, cond), cargs)]
        return None, after, None
    return None, None, "sin copia automatica (sentencia no reconocida)"


def run_with_backup(cur, plan):
    """Ejecuta el plan con el cursor (ya dentro de la transaccion). Devuelve (filas, deshacer, notas)."""
    n, steps, notes = 0, [], []
    for i, (text, args) in enumerate(plan, 1):
        try:
            undo, after, note = before(cur, text, list(args))
        except Exception as e:  # noqa  (la copia no frena el cambio: queda anotado)
            undo, after, note = None, None, "%s: %s" % (type(e).__name__, e)
        cur.execute(text, *args)
        n += max(cur.rowcount, 0)
        if after is not None:
            try:
                undo = after(cur)
            except Exception as e:  # noqa
                note = "%s: %s" % (type(e).__name__, e)
            if undo is None and note is None:
                note = "INSERT sin valores para identificarlo"
        if note:
            notes.append("%d. %s  <- %s" % (i, note, " ".join(text.split())[:160]))
        if undo:
            steps.append(undo)
    undo_plan = [x for st in reversed(steps) for x in st]
    return n, undo_plan, notes


def folder():
    from .gui.history import base_dir
    d = os.path.join(base_dir(), "base")
    os.makedirs(d, exist_ok=True)
    return d


def save_undo(what, server, undo_plan, notes):
    """Escribe el .sql para deshacer en historial/base. Devuelve la ruta (o None si no hubo nada que guardar)."""
    if not undo_plan and not notes:
        return None
    safe = "".join(ch if ch.isalnum() or ch in " -_+" else "_" for ch in what).strip()[:60] or "gm"
    p = os.path.join(folder(), "%s deshacer %s.sql" % (time.strftime("%Y%m%d_%H%M%S"), safe))
    k = 2
    while os.path.exists(p):
        p = os.path.join(folder(), "%s deshacer %s (%d).sql" % (time.strftime("%Y%m%d_%H%M%S"), safe, k))
        k += 1
    head = ["-- Deshacer: %s" % what, "-- %s%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), (" · " + server) if server else ""),
            "-- Copia automatica de las filas como estaban antes del cambio (SAH Unpacker Tool)."]
    head += ["-- AVISO " + x for x in notes]
    try:
        with open(p, "w", encoding="utf-8-sig") as fh:
            fh.write("\n".join(head) + "\nSET XACT_ABORT ON;\nBEGIN TRANSACTION;\n" + plan_text(undo_plan)
                     + "COMMIT TRANSACTION;\n")
    except OSError:
        return None
    _trim()
    return p


def _trim():
    try:
        d = folder()
        fs = sorted(f for f in os.listdir(d) if f.endswith(".sql"))
        for f in fs[:-KEEP]:
            os.remove(os.path.join(d, f))
    except OSError:
        pass


def rows_backup(con, table, keycols, keys, what, server=""):
    """Antes de un script grande (editor de SData): guarda las filas con esas claves y como dejarlas.
    keys = [(v1, v2...)] en el orden de keycols. Devuelve la ruta del .sql o None."""
    cur = con.cursor()
    ident = identity_col(cur, table)
    dels, old, seen, cols = [], [], set(), None
    chunk = max(1, 400 // max(1, len(keycols)))
    for i in range(0, len(keys), chunk):
        part = [tuple(k) for k in keys[i:i + chunk]]
        where = " OR ".join("(" + " AND ".join("%s = ?" % _b(c) for c in keycols) + ")" for _ in part)
        cols, rows = _select(cur, table, where, [v for k in part for v in k])
        old += rows
        for k in part:
            if k not in seen:
                seen.add(k)
                cond, cargs = _cond(keycols, k)
                dels.append(("DELETE FROM %s WHERE %s" % (table, cond), cargs))
    undo = dels + (_inserts(table, cols, old, ident) if cols else [])
    return save_undo(what, server, undo, [])


def read_plan(path):
    """El .sql de deshacer como texto, para ejecutarlo por lotes."""
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()
