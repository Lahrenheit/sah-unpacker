# -*- coding: utf-8 -*-
"""Eventos de drops / experiencia / oro (x2, x1.5...): el SQL que los empieza y el que deja todo como estaba.

Empezar = UPDATE de PS_GameDefs.MobItems (DropRate, con el tope de cada casilla: 100 en las casillas 1-6 y
1000000 en las 7-9) y de PS_GameDefs.Mobs (Exp, Money1, Money2). Antes de ejecutarlo se guardan los valores
de cada fila (copia automatica, ver dbbackup) y eso es el SQL de Terminar: vuelve exactamente a lo de antes.
El servidor (ps_game) lee estas tablas al arrancar: hay que reiniciarlo para que el cambio se note."""
import json
import os
import time

from .gmdb import DROPS, MOBS, T
from .errlog import cfg_path as _cfg_path

FILE = _cfg_path(".sah_tool_rate_events.json")


def _mob_filter(lv_min, lv_max, col="[MobID]"):
    if lv_min is None and lv_max is None:
        return "", []
    return (" AND %s IN (SELECT [MobID] FROM %s WHERE [Level] BETWEEN ? AND ?)" % (col, T(MOBS)),
            [int(lv_min or 0), int(lv_max if lv_max is not None else 1000)])


def start_plan(gm, drops=1.0, exp=1.0, money=1.0, lv_min=None, lv_max=None):
    """[(sql, args)] para empezar el evento."""
    plan = []
    if drops and drops != 1.0 and gm.has(DROPS, "MobID", "ItemOrder", "DropRate"):
        flt, fa = _mob_filter(lv_min, lv_max)
        for lo, hi, cap in ((1, 6, 100), (7, 9, 1000000)):
            plan.append(("UPDATE %s SET [DropRate] = CASE WHEN CAST([DropRate] * ? AS int) > %d THEN %d "
                         "ELSE CAST([DropRate] * ? AS int) END WHERE [ItemOrder] BETWEEN %d AND %d "
                         "AND [DropRate] > 0%s" % (T(DROPS), cap, cap, lo, hi, flt), [drops, drops] + fa))
    lvl = ""
    la = []
    if lv_min is not None or lv_max is not None:
        lvl, la = " AND [Level] BETWEEN ? AND ?", [int(lv_min or 0), int(lv_max if lv_max is not None else 1000)]
    if exp and exp != 1.0 and gm.has(MOBS, "MobID", "Exp"):
        plan.append(("UPDATE %s SET [Exp] = CAST([Exp] * ? AS int) WHERE [Exp] > 0%s" % (T(MOBS), lvl),
                     [exp] + la))
    if money and money != 1.0 and gm.has(MOBS, "MobID", "Money1", "Money2"):
        plan.append(("UPDATE %s SET [Money1] = CAST([Money1] * ? AS int), [Money2] = CAST([Money2] * ? AS int) "
                     "WHERE ([Money1] > 0 OR [Money2] > 0)%s" % (T(MOBS), lvl), [money, money] + la))
    return plan


def end_plan_now(gm, plan):
    """El SQL de Terminar calculado con los valores de hoy, sin ejecutar nada (para guardarlo en un evento)."""
    from .dbbackup import before
    steps = []
    with gm.db.lock:
        cur = gm.db.con.cursor()
        for text, args in plan:
            undo, _after, note = before(cur, text, list(args))
            if note:
                raise ValueError(note)
            steps.append(undo or [])
    return [x for st in reversed(steps) for x in st]


def describe(drops, exp, money, lv_min, lv_max):
    parts = []
    if drops and drops != 1.0:
        parts.append("drops x%g" % drops)
    if exp and exp != 1.0:
        parts.append("exp x%g" % exp)
    if money and money != 1.0:
        parts.append("oro x%g" % money)
    if lv_min is not None or lv_max is not None:
        parts.append("Nv %s-%s" % (lv_min if lv_min is not None else 0, lv_max if lv_max is not None else "∞"))
    return ", ".join(parts)


# ------------------------------------------------------------ eventos activos (para terminarlos despues)
def active():
    try:
        with open(FILE, encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, list) else []
    except Exception:  # noqa
        return []


def _save(lst):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(lst, fh, ensure_ascii=False)
    os.replace(tmp, FILE)


def _jsonable(plan):
    import decimal
    out = []
    for text, args in plan:
        out.append([text, [float(a) if isinstance(a, decimal.Decimal) else
                           (a.isoformat() if hasattr(a, "isoformat") else a) for a in args]])
    return out


def add_active(name, what, server, end):
    lst = active()
    lst.append({"name": name, "what": what, "server": server, "date": time.strftime("%Y-%m-%d %H:%M"),
                "end": _jsonable(end)})
    _save(lst)


def remove_active(date, name):
    _save([x for x in active() if not (x.get("date") == date and x.get("name") == name)])


# ------------------------------------------------------------ eventos programados (calendario)
SCHED = _cfg_path(".sah_tool_rate_schedule.json")


def scheduled():
    try:
        with open(SCHED, encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, list) else []
    except Exception:  # noqa
        return []


def save_scheduled(lst):
    tmp = SCHED + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(lst, fh, ensure_ascii=False)
    os.replace(tmp, SCHED)


def add_scheduled(name, start, end, params):
    """start / end = 'AAAA-MM-DD HH:MM'; params = (drops, exp, oro, nivel_min, nivel_max)."""
    lst = scheduled()
    sid = time.strftime("%Y%m%d%H%M%S")
    ids = {x.get("id") for x in lst}
    k = 0
    while sid in ids:
        k += 1
        sid = time.strftime("%Y%m%d%H%M%S") + "_%d" % k
    lst.append({"id": sid, "name": name, "start": start, "end": end,
                "params": list(params), "state": "pending"})
    save_scheduled(lst)
    return sid


def update_scheduled(sid, **kw):
    lst = scheduled()
    for x in lst:
        if x.get("id") == sid:
            x.update(kw)
    save_scheduled(lst)


def remove_scheduled(sid):
    save_scheduled([x for x in scheduled() if x.get("id") != sid])


def due_scheduled(now=None):
    """[(entrada, 'start' | 'end')] que ya tocan."""
    now = now or time.strftime("%Y-%m-%d %H:%M")
    out = []
    for x in scheduled():
        if x.get("state") == "pending" and x.get("start", "9") <= now:
            out.append((x, "start"))
        elif x.get("state") == "running" and x.get("end", "9") <= now:
            out.append((x, "end"))
    return out
