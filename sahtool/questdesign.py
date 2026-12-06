# -*- coding: utf-8 -*-
"""Disenador de misiones: arma una fila nueva de la pestana Quests de NpcQuest.SData a partir de lo que se pide
(NPC de inicio y de fin, que hay que matar, juntar o entregar, y la recompensa) y la engancha a los NPC
(InQuests del NPC que la da, OutQuests del que la recibe), igual que las misiones del juego.

Lo que no se pide (tipos de inicio / fin / resultado) se copia de la mision mas comun del mismo tipo, asi la
mision nueva se comporta como las del juego. Sirve igual para el NpcQuest del cliente (cifrado) y el del
servidor (sin cifrar): mismo formato."""
from collections import Counter
from copy import deepcopy
from statistics import median

from .sdata.schema import Text, show

KINDS = ("kill", "collect", "deliver", "talk")


def quests_table(doc):
    return next((t for t in doc.tables if t.title == "Quests"), None)


def npc_list(doc):
    """[(pestana, NpcType, NpcTypeId, nombre)] de todas las pestanas de NPC."""
    out = []
    for t in doc.tables:
        if t.title == "Quests":
            continue
        for _m, r in t.rows:
            if "NpcTypeId" in r:
                out.append((t.title, int(r["NpcType"]), int(r["NpcTypeId"]), show(r.get("Name", "")).strip()))
    return out


def find_npc(doc, npc_type, npc_id):
    for t in doc.tables:
        if t.title == "Quests":
            continue
        for _m, r in t.rows:
            if r.get("NpcType") == npc_type and r.get("NpcTypeId") == npc_id:
                return r
    return None


def kind_of(r):
    if r.get("RequiredMobId1"):
        return "kill"
    req = [x for x in r.get("RequiredItems") or [] if x.get("Count")]
    farm = [x for x in r.get("FarmItems") or [] if x.get("Count")]
    if req:
        return "deliver"
    if farm:
        return "collect"
    return "talk"


def template(doc, kind):
    """La mision que se usa de base: la combinacion de tipos de inicio/fin/resultado mas comun para ese tipo."""
    qt = quests_table(doc)
    if qt is None or not qt.rows:
        return None
    rows = [r for _m, r in qt.rows if kind_of(r) == kind and r.get("StartNpcId") and r.get("EndNpcId")]
    rows = rows or [r for _m, r in qt.rows if kind_of(r) == kind] or [r for _m, r in qt.rows]
    combo = Counter((r["StartType"], r["EndType"], r["ResultType"]) for r in rows).most_common(1)[0][0]
    return next(r for r in rows if (r["StartType"], r["EndType"], r["ResultType"]) == combo)


def suggest(doc, level, kind, effort=None, mode=None):
    """(exp, oro) sugeridos: mediana de las misiones de nivel parecido (y del mismo tipo), escalada por el
    esfuerzo (cuantos hay que matar / juntar comparado con esas misiones)."""
    qt = quests_table(doc)
    if qt is None:
        return 0, 0
    pool = []
    for _m, r in qt.rows:
        res = (r.get("Results") or [{}])[0]
        if not (res.get("Exp") or res.get("Money")):
            continue
        if abs(int(r.get("MinLevel") or 0) - level) > 3:
            continue
        if mode is not None and r.get("Mode") != mode:
            continue
        pool.append((kind_of(r), r, res))
    same = [p for p in pool if p[0] == kind] or pool
    if not same:
        return 0, 0
    exp = median(int(p[2].get("Exp") or 0) for p in same)
    money = median(int(p[2].get("Money") or 0) for p in same)
    if effort and kind in ("kill", "collect"):
        efforts = [_effort(p[1], kind) for p in same]
        efforts = [e for e in efforts if e]
        if efforts:
            k = max(0.5, min(3.0, effort / float(median(efforts))))
            exp, money = exp * k, money * k
    return int(round(exp)), int(round(money, -1))


def _effort(r, kind):
    if kind == "kill":
        return int(r.get("RequiredMobCount1") or 0) + int(r.get("RequiredMobCount2") or 0)
    return sum(int(x.get("Count") or 0) for x in r.get("FarmItems") or [])


def _zero(v):
    """Copia de v con los numeros en 0 y los textos vacios."""
    if isinstance(v, Text):
        t = v.copy()
        t._orig = v._orig
        t.set("")
        return t
    if isinstance(v, dict):
        return {k: _zero(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_zero(x) for x in v]
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return type(v)(0)
    return v


def next_id(*docs):
    ids = [0]
    for d in docs:
        qt = quests_table(d) if d is not None else None
        if qt is not None:
            ids += [int(r.get("Id") or 0) for _m, r in qt.rows]
    return max(ids) + 1


def _set_text(row, key, text):
    if key in row and isinstance(row[key], Text):
        row[key].set(text or "")


def build(doc, spec, qid):
    """Agrega la mision al doc (se cambia) y la engancha a los NPC. Devuelve la fila nueva.
    spec: name, summary, initial, window, reminder, completion, min_lv, max_lv, faction, mode, start=(tipo, id),
    end=(tipo, id), kind, mobs=[(MobID, cant)], items=[(tipo, id, cant)], exp, money,
    rewards=[(tipo, id, cant)], prev."""
    qt = quests_table(doc)
    if qt is None or not qt.rows:
        raise ValueError("NpcQuest.SData sin pestana Quests")
    base = template(doc, spec["kind"])
    lst = qt.rows[0][0].get("list")
    if lst is None:
        raise ValueError("Quests no se puede agrandar")
    row = _zero(base)
    for k in ("StartType", "EndType", "ResultType", "Male", "Female", "Fighter", "Defender", "Ranger", "Archer",
              "Mage", "Priest"):
        if k in base:
            row[k] = base[k]
    for k in ("Male", "Female", "Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest"):
        if k in row:
            row[k] = 1
    row["Id"] = qid
    _set_text(row, "Name", spec["name"])
    _set_text(row, "Summary", spec.get("summary"))
    _set_text(row, "InitialDescription", spec.get("initial"))
    _set_text(row, "QuestWindowSummary", spec.get("window") or spec.get("summary"))
    _set_text(row, "ReminderInstructions", spec.get("reminder"))
    _set_text(row, "AlternateResponse", spec.get("alternate"))
    row["MinLevel"] = int(spec.get("min_lv") or 1)
    row["MaxLevel"] = int(spec.get("max_lv") or 0)
    row["Faction"] = int(spec.get("faction", 6))
    row["Mode"] = int(spec.get("mode") or 0)
    row["PreviousQuestId"] = int(spec.get("prev") or 0)
    st, sid = spec["start"]
    row["StartNpcType"], row["StartNpcId"] = st, sid
    et, eid = spec["end"]
    row["EndNpcType"], row["EndNpcId"] = et, eid
    mobs = [m for m in spec.get("mobs") or [] if m[0] and m[1]][:2]
    for j, (m, c) in enumerate(mobs, 1):
        row["RequiredMobId%d" % j], row["RequiredMobCount%d" % j] = int(m), int(c)
    items = [x for x in spec.get("items") or [] if x[2]][:3]
    target = "RequiredItems" if spec["kind"] == "deliver" else "FarmItems"
    for j, (t, i, c) in enumerate(items):
        if j < len(row[target]):
            row[target][j].update(Type=int(t), TypeId=int(i), Count=int(c))
            if spec["kind"] == "deliver" and j < len(row["FarmItems"]):     # lo que se entrega vuelve al final
                row["FarmItems"][j].update(Type=int(t), TypeId=int(i), Count=int(c))
    res = row["Results"][0]
    res["Exp"], res["Money"] = int(spec.get("exp") or 0), int(spec.get("money") or 0)
    for j, (t, i, c) in enumerate([x for x in spec.get("rewards") or [] if x[2]][:3], 1):
        res["ItemType%d" % j], res["ItemTypeId%d" % j], res["ItemCount%d" % j] = int(t), int(i), int(c)
    _set_text(res, "CompletionMessage", spec.get("completion"))
    lst.append(row)
    for (nt, ni), key in (((st, sid), "InQuests"), ((et, eid), "OutQuests")):
        npc = find_npc(doc, nt, ni)
        if npc is not None and key in npc and qid not in npc[key]:
            npc[key].append(qid)
    if spec.get("prev"):
        prev = next((r for _m, r in qt.rows if r.get("Id") == int(spec["prev"])), None)
        res0 = (prev.get("Results") or [None])[0] if prev is not None else None
        if res0 is not None and not res0.get("NextQuestId"):      # solo si la anterior no sigue con otra
            res0["NextQuestId"] = qid
    doc.rebuild_tables()
    return row


def check(spec, doc):
    """Avisos antes de crear: [texto clave, args]."""
    out = []
    if not spec["name"].strip():
        out.append(("qd_w_name",))
    for key in ("start", "end"):
        if find_npc(doc, *spec[key]) is None:
            out.append(("qd_w_npc", "%d/%d" % spec[key]))
    if spec["kind"] == "kill" and not any(m[0] and m[1] for m in spec.get("mobs") or []):
        out.append(("qd_w_mobs",))
    if spec["kind"] in ("collect", "deliver") and not any(x[2] for x in spec.get("items") or []):
        out.append(("qd_w_items",))
    if spec.get("max_lv") and int(spec["max_lv"]) < int(spec.get("min_lv") or 0):
        out.append(("qd_w_levels",))
    return out


def copy_spec(spec):
    return deepcopy(spec)
