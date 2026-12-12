# -*- coding: utf-8 -*-
"""Resumen semanal del servidor (PS_GameData / PS_UserData): personajes y cuentas, conectados, niveles, clases,
oro en circulacion, items que mas hay y quienes subieron muy rapido (posibles bots o abusos).

Cada resumen se guarda en historial\\resumen\\AAAA-MM-DD_HHMM.json al lado del .exe (numeros y nivel de cada
personaje) para compararlo con el anterior: cuanto subio cada uno desde el ultimo resumen."""
import datetime
import json
import os

from .gmdb import CHAR_ITEMS, CHARS, FAMILIES, JOBS, USERS, T
from .i18n import tr

STORED_MONEY = ("PS_GameData", "UserStoredMoney")
FAST_DELTA = 15          # niveles desde el resumen anterior para marcarlo
FAST_PER_DAY = 10.0      # niveles por dia desde que se creo el personaje


def folder():
    from .gui.history import base_dir
    d = os.path.join(base_dir(), "resumen")
    os.makedirs(d, exist_ok=True)
    return d


def previous():
    d = folder()
    fs = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if not fs:
        return None
    try:
        with open(os.path.join(d, fs[-1]), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _one(gm, sql, *args):
    try:
        rows = gm.q(sql, *args)[1]
        return rows[0][0] if rows else None
    except Exception:  # noqa
        return None


def snapshot(gm, now=None):
    now = now or datetime.datetime.now()
    week = now - datetime.timedelta(days=7)
    out = {"date": now.strftime("%Y-%m-%d %H:%M")}
    c = gm.cols(CHARS)
    alive = " WHERE [Del] = 0" if "del" in c else " WHERE 1 = 1"
    out["chars"] = _one(gm, "SELECT COUNT(*) FROM %s%s" % (T(CHARS), alive)) or 0
    out["accounts"] = _one(gm, "SELECT COUNT(*) FROM %s" % T(USERS)) or 0
    if "loginstatus" in c:
        out["online"] = _one(gm, "SELECT COUNT(*) FROM %s%s AND [LoginStatus] = 1" % (T(CHARS), alive)) or 0
    if "regdate" in c:
        out["new_chars"] = _one(gm, "SELECT COUNT(*) FROM %s%s AND [RegDate] >= ?" % (T(CHARS), alive), week)
    if "leavedate" in c:
        out["active_chars"] = _one(gm, "SELECT COUNT(*) FROM %s%s AND [LeaveDate] >= ?" % (T(CHARS), alive), week)
    if gm.has(USERS, "JoinDate"):
        out["new_accounts"] = _one(gm, "SELECT COUNT(*) FROM %s WHERE [JoinDate] >= ?" % T(USERS), week)
    if "money" in c:
        out["gold_chars"] = int(_one(gm, "SELECT SUM(CAST([Money] AS bigint)) FROM %s%s" % (T(CHARS), alive)) or 0)
    if gm.has(STORED_MONEY, "Money"):
        out["gold_bank"] = int(_one(gm, "SELECT SUM(CAST([Money] AS bigint)) FROM %s" % T(STORED_MONEY)) or 0)
    out["by_job"] = {}
    out["by_family"] = {}
    out["by_level"] = {}
    levels = {}
    cols = ["[CharID]", "[CharName]", "[Level]"] + [("[%s]" % x) for x in ("Job", "Family", "RegDate") if x.lower() in c]
    names = [x.strip("[]") for x in cols]
    _cols, rows = gm.q("SELECT %s FROM %s%s" % (", ".join(cols), T(CHARS), alive))
    regs = {}
    for r in rows:
        d = dict(zip(names, r))
        lv = int(d.get("Level") or 0)
        levels[str(d["CharID"])] = [str(d.get("CharName") or "").strip(), lv]
        b = "%d-%d" % (lv // 10 * 10 or 1, lv // 10 * 10 + 9)
        out["by_level"][b] = out["by_level"].get(b, 0) + 1
        if "Job" in d:
            out["by_job"][str(d["Job"])] = out["by_job"].get(str(d["Job"]), 0) + 1
        if "Family" in d:
            out["by_family"][str(d["Family"])] = out["by_family"].get(str(d["Family"]), 0) + 1
        if d.get("RegDate"):
            regs[str(d["CharID"])] = d["RegDate"]
    out["max_level"] = max([v[1] for v in levels.values()] or [0])
    out["levels"] = levels
    fast = []
    for cid, reg in regs.items():
        try:
            days = max((now - reg).total_seconds() / 86400.0, 0.25)
        except TypeError:
            continue
        nm, lv = levels[cid]
        if lv >= 30 and lv / days >= FAST_PER_DAY:
            fast.append([nm, lv, round(days, 1), round(lv / days, 1)])
    out["fast_new"] = sorted(fast, key=lambda x: -x[3])[:20]
    items = {}
    if gm.has(CHAR_ITEMS, "ItemID"):
        del_ = " WHERE [Del] = 0" if gm.has(CHAR_ITEMS, "Del") else ""
        cnt = "SUM(CAST([Count] AS bigint))" if gm.has(CHAR_ITEMS, "Count") else "COUNT(*)"
        for iid, n in gm.q("SELECT [ItemID], %s FROM %s%s GROUP BY [ItemID]" % (cnt, T(CHAR_ITEMS), del_))[1]:
            items[str(iid)] = int(n or 0)
    out["items_top"] = sorted(items.items(), key=lambda kv: -kv[1])[:25]
    out["items_kinds"] = len(items)
    return out


def compare(cur, prev):
    """Quienes subieron mas niveles desde el resumen anterior."""
    if not prev:
        return []
    old = prev.get("levels", {})
    out = []
    for cid, (nm, lv) in cur.get("levels", {}).items():
        if cid in old:
            d = lv - int(old[cid][1])
            if d >= FAST_DELTA:
                out.append([nm, old[cid][1], lv, d])
    return sorted(out, key=lambda x: -x[3])[:25]


def save(snap):
    p = os.path.join(folder(), snap["date"].replace(" ", "_").replace(":", "") + ".json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(snap, fh, ensure_ascii=False)
    return p


def _n(v):
    return "{:,}".format(int(v)) if isinstance(v, (int, float)) else "-"


def _delta(cur, prev, key):
    if not prev or key not in prev or key not in cur:
        return ""
    d = int(cur[key]) - int(prev[key])
    return "  (%+d)" % d if d else "  (=)"


def render(cur, prev, gains, item_names=None):
    """Texto del resumen."""
    names = item_names or {}
    L = [tr("sr_head", cur["date"]) + ((" · " + tr("sr_since", prev["date"])) if prev else "")]
    L.append("")
    L.append(tr("sr_people"))
    for key, lab in (("accounts", "sr_accounts"), ("new_accounts", "sr_new_accounts"), ("chars", "sr_chars"),
                     ("new_chars", "sr_new_chars"), ("active_chars", "sr_active"), ("online", "sr_online"),
                     ("max_level", "sr_max_level")):
        if key in cur and cur[key] is not None:
            L.append("  %-34s %12s%s" % (tr(lab), _n(cur[key]), _delta(cur, prev, key)))
    if "gold_chars" in cur or "gold_bank" in cur:
        L.append("")
        L.append(tr("sr_gold"))
        tot = int(cur.get("gold_chars", 0)) + int(cur.get("gold_bank", 0))
        for key, lab in (("gold_chars", "sr_gold_chars"), ("gold_bank", "sr_gold_bank")):
            if key in cur:
                L.append("  %-34s %18s%s" % (tr(lab), _n(cur[key]), _delta(cur, prev, key)))
        L.append("  %-34s %18s" % (tr("sr_gold_total"), _n(tot)))
        if cur.get("chars"):
            L.append("  %-34s %18s" % (tr("sr_gold_avg"), _n(tot / float(cur["chars"]))))
    if cur.get("by_level"):
        L.append("")
        L.append(tr("sr_levels"))
        top = max(cur["by_level"].values())
        for b in sorted(cur["by_level"], key=lambda x: int(x.split("-")[0])):
            n = cur["by_level"][b]
            L.append("  %-8s %6d  %s" % (b, n, "█" * max(1, int(30 * n / float(top)))))
    if cur.get("by_job"):
        L.append("")
        L.append(tr("sr_jobs"))
        for j, n in sorted(cur["by_job"].items(), key=lambda kv: -kv[1]):
            L.append("  %-22s %6d" % (JOBS.get(int(j), j), n))
    if cur.get("by_family"):
        L.append("")
        L.append(tr("sr_families"))
        for f, n in sorted(cur["by_family"].items(), key=lambda kv: -kv[1]):
            L.append("  %-22s %6d" % (FAMILIES.get(int(f), f), n))
    if cur.get("items_top"):
        L.append("")
        L.append(tr("sr_items", cur.get("items_kinds", 0)))
        for iid, n in cur["items_top"]:
            L.append("  %8s  %-34s %12s" % (iid, names.get(int(iid), "")[:34], _n(n)))
    L.append("")
    L.append(tr("sr_fast"))
    if gains:
        L.append("  " + tr("sr_fast_week", FAST_DELTA))
        for nm, a, b, d in gains:
            L.append("    %-20s %3d → %3d  (+%d)" % (nm, a, b, d))
    elif prev:
        L.append("  " + tr("sr_fast_none_week", FAST_DELTA))
    else:
        L.append("  " + tr("sr_first"))
    if cur.get("fast_new"):
        L.append("  " + tr("sr_fast_new", FAST_PER_DAY))
        for nm, lv, days, per in cur["fast_new"]:
            L.append("    %-20s Nv %3d  %5.1f d  (%.1f/d)" % (nm, lv, days, per))
    L.append("")
    L.append(tr("sr_note"))
    return "\n".join(L)
