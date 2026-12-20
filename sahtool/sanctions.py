# -*- coding: utf-8 -*-
"""Sanciones a cuentas con motivo y duracion: ban (Users_Master.Status = -5) por un tiempo o para siempre. El
historial queda en historial/sanciones.json (quien, cuando, por que, hasta cuando, el Status que tenia antes); los bans
con fecha de fin se levantan solos (programador) devolviendo el Status anterior. Tambien: cuentas con la misma IP
(Users_Master.UserIp) para ver si alguien vuelve con otra cuenta."""
import datetime
import getpass
import json
import os
import time

from . import gmdb

DURATIONS = (("sn_d_1h", 1 / 24.0), ("sn_d_1d", 1), ("sn_d_3d", 3), ("sn_d_7d", 7), ("sn_d_30d", 30),
             ("sn_d_perm", None))


def path():
    from .gui.history import base_dir
    return os.path.join(base_dir(), "sanciones.json")


def entries():
    try:
        with open(path(), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _save(lst):
    p = path()
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(lst, fh, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def until_of(days, now=None):
    if days is None:
        return ""
    now = now or datetime.datetime.now()
    return (now + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M")


def current_status(gm, uid):
    gm.need(gmdb.USERS, "Status")
    r = gm.q("SELECT [Status] FROM %s WHERE [UserUID] = ?" % gmdb.T(gmdb.USERS), int(uid))[1]
    return int(r[0][0] or 0) if r else 0


def ban(gm, uid, account, reason, days, chars=""):
    """Banea la cuenta y lo anota. Devuelve la entrada."""
    prev = current_status(gm, uid)
    if prev == gmdb.BAN_STATUS:
        old = [e for e in entries() if e.get("uid") == int(uid) and e.get("state") == "active"]
        prev = old[-1].get("prev_status", 0) if old else 0
    gm.run(gm.plan_status(uid, gmdb.BAN_STATUS), "Ban: %s (%s)" % (account, reason))
    lst = entries()
    for e in lst:                       # un ban nuevo reemplaza al anterior de la misma cuenta
        if e.get("uid") == int(uid) and e.get("state") == "active":
            e.update(state="replaced", lifted=time.strftime("%Y-%m-%d %H:%M"))
    e = {"id": time.strftime("%Y%m%d%H%M%S") + "_%d" % int(uid), "uid": int(uid), "account": account,
         "chars": chars, "kind": "ban", "reason": reason, "at": time.strftime("%Y-%m-%d %H:%M"),
         "until": until_of(days), "by": _who(), "prev_status": prev, "state": "active"}
    lst.append(e)
    _save(lst)
    return e


def annotate(uid, account, reason, days, chars="", at=""):
    """Anota un ban hecho antes o a mano (Status = -5 sin anotacion), sin cambiar la base."""
    lst = entries()
    e = {"id": time.strftime("%Y%m%d%H%M%S") + "_%d" % int(uid), "uid": int(uid), "account": account,
         "chars": chars, "kind": "ban", "reason": reason, "at": at or time.strftime("%Y-%m-%d %H:%M"),
         "until": until_of(days), "by": _who(), "prev_status": 0, "state": "active", "noted": True}
    lst.append(e)
    _save(lst)
    return e


def unnoted(gm):
    """[(UserUID, UserID)] de las cuentas con Status = -5 que no tienen un ban anotado vigente."""
    gm.need(gmdb.USERS, "Status")
    have = {e["uid"] for e in entries() if e.get("state") == "active"}
    rows = gm.q("SELECT [UserUID], [UserID] FROM %s WHERE [Status] = ? ORDER BY [UserID]" % gmdb.T(gmdb.USERS),
                gmdb.BAN_STATUS)[1]
    return [(int(u), str(n or "").strip()) for u, n in rows if int(u) not in have]


def lift(gm, sid, auto=False):
    lst = entries()
    for e in lst:
        if e.get("id") == sid and e.get("state") == "active":
            gm.run(gm.plan_status(e["uid"], int(e.get("prev_status", 0) or 0)),
                   "Unban: %s" % e.get("account", e["uid"]))
            e.update(state="lifted", lifted=time.strftime("%Y-%m-%d %H:%M"), auto=bool(auto))
    _save(lst)


def lift_account(gm, uid):
    """Levantar el ban de una cuenta (si no hay anotado, Status = 0)."""
    act = [e for e in entries() if e.get("uid") == int(uid) and e.get("state") == "active"]
    if act:
        for e in act:
            lift(gm, e["id"])
    else:
        gm.run(gm.plan_status(uid, 0), "Unban: %s" % uid)


def due(now=None):
    now = (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M")
    return [e for e in entries() if e.get("state") == "active" and e.get("until") and e["until"] <= now]


def active_for(uid):
    return [e for e in entries() if e.get("uid") == int(uid) and e.get("state") == "active"]


def of_account(uid):
    return [e for e in entries() if e.get("uid") == int(uid)]


def same_ip(gm, uid):
    """[(UserUID, UserID, Status)] de las otras cuentas con la misma Users_Master.UserIp ([] si no hay esa
    columna)."""
    if not gm.has(gmdb.USERS, "UserIp"):
        return []
    st = "[Status]" if gm.has(gmdb.USERS, "Status") else "0"
    q = ("SELECT [UserUID], [UserID], %s FROM %s WHERE [UserIp] = (SELECT [UserIp] FROM %s WHERE [UserUID] = ?) "
         "AND [UserUID] <> ? AND ISNULL([UserIp], '') <> ''" % (st, gmdb.T(gmdb.USERS), gmdb.T(gmdb.USERS)))
    return [(int(a), str(b or "").strip(), int(c or 0)) for a, b, c in gm.q(q, int(uid), int(uid))[1]]


def _who():
    try:
        return getpass.getuser()
    except Exception:  # noqa
        return ""
