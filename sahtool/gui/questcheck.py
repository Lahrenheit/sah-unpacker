# -*- coding: utf-8 -*-
"""Revisar una mision: que el NPC que la da y el que la recibe existan, esten puestos en algun mapa del servidor y la
tengan en su lista; que los monstruos a matar existan y aparezcan en algun .svmap; que los items a juntar existan y
se consigan (monstruos con QuestItemId; con la base, los que tiran ese grado); que las recompensas existan y las
pueda usar alguna de las clases de la mision; y que las misiones anterior / siguiente existan."""
import os

from ..i18n import tr
from ..sdata.schema import show

OK, WARN, BAD = "ok", "warn", "bad"
NO_QUEST = (9999, 65535)          # "ninguna" en los datos oficiales
JOBS = ("Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest")
_SV = {}


def server_index(folder):
    """{"npcs": {(tipo, id): [mapa]}, "mobs": {mob: [mapa]}} de los .svmap (se lee una vez por carpeta)."""
    if not folder or not os.path.isdir(folder):
        return None
    stamp = tuple(sorted((f, os.path.getmtime(os.path.join(folder, f))) for f in os.listdir(folder)
                         if f.lower().endswith(".svmap")))
    hit = _SV.get(folder)
    if hit and hit[0] == stamp:
        return hit[1]
    from ..svmap import Svmap
    npcs, mobs = {}, {}
    for f, _t in stamp:
        try:
            with open(os.path.join(folder, f), "rb") as fh:
                sv = Svmap(fh.read())
        except Exception:  # noqa
            continue
        m = f[:-6]
        for n in sv.npcs:
            if not n.get("_empty"):
                npcs.setdefault((n.get("Type"), n.get("TypeId")), []).append(m)
        for area in sv.monsters:
            for mob, cnt in area["Mobs"]:
                if mob and cnt:
                    mobs.setdefault(mob, []).append(m)
    # monstruos de las reliquias (Obelisk.ini / ObeliskWar.ini, en la carpeta de arriba)
    import re
    for ini in ("Obelisk.ini", "ObeliskWar.ini"):
        p = os.path.join(os.path.dirname(folder.rstrip("\\/")), ini)
        try:
            with open(p, "rb") as fh:
                text = fh.read().decode("latin-1")
        except OSError:
            continue
        zone = None
        for line in text.splitlines():
            line = line.split("//", 1)[0]
            m = re.match(r"\s*\[zone_(\d+)\]", line, re.I)
            if m:
                zone = m.group(1)
                continue
            if zone is not None and re.match(r"\s*\[(Mob|Obelisk_\d+)\]", line, re.I):
                tups = re.findall(r"\(([^()]*)\)", line)
                for v in re.findall(r"\d+", tups[1] if len(tups) > 1 else ""):
                    if int(v):
                        mobs.setdefault(int(v), []).append(zone)
    idx = {"npcs": npcs, "mobs": mobs}
    _SV[folder] = (stamp, idx)
    return idx


def doc_index(doc):
    """({(NpcType, NpcTypeId): fila}, {Id de mision}) del NpcQuest."""
    npcs = {}
    for t in doc.tables:
        if t.title != "Quests":
            for _m, r in t.rows:
                npcs[(r.get("NpcType"), r.get("NpcTypeId"))] = r
    quests = {r.get("Id") for t in doc.tables if t.title == "Quests" for _m, r in t.rows}
    return npcs, quests


def check(row, doc, refs, folder=None, gm=None, mobs_doc=None, idx=None, qdrops=None):
    """[(nivel, texto)]"""
    out = []
    add = lambda lv, key, *a: out.append((lv, tr(key, *a)))  # noqa: E731
    sv = server_index(folder) if folder else None
    if sv is None:
        add(WARN, "qc_no_server")
    qid = row.get("Id", 0)
    npcs, quests = idx or doc_index(doc)
    # niveles
    if row.get("MinLevel", 0) > row.get("MaxLevel", 0) > 0:
        add(BAD, "qc_levels", row.get("MinLevel"), row.get("MaxLevel"))
    jobs = [j for j in JOBS if row.get(j, 1)]
    if not jobs:
        add(BAD, "qc_no_class")
    # NPC que la da / recibe
    for kind, tcol, icol, lst in (("start", "StartNpcType", "StartNpcId", "InQuests"),
                                  ("end", "EndNpcType", "EndNpcId", "OutQuests")):
        key = (row.get(tcol, 0), row.get(icol, 0))
        if not key[0] and not key[1]:
            continue
        npc = npcs.get(key)
        if npc is None:
            add(BAD, "qc_npc_missing_" + kind, key[0], key[1])
            continue
        name = show(npc.get("Name", ""))
        if isinstance(npc.get(lst), list) and qid not in npc[lst]:
            add(WARN, "qc_npc_list_" + kind, name)
        if sv is not None:
            maps = sv["npcs"].get(key)
            if not maps:
                add(BAD, "qc_npc_unplaced", name)
            else:
                from .. import mapnames
                known = mapnames.names(refs.sah)
                add(OK, "qc_npc_placed_" + kind, name, ", ".join(mapnames.label(None, m, known) for m in
                                                                 sorted(set(maps), key=lambda m: (len(m), m))))
    # monstruos a matar
    names = refs.mobs(mobs_doc)
    for i in (1, 2):
        mob, cnt = row.get("RequiredMobId%d" % i, 0), row.get("RequiredMobCount%d" % i, 0)
        if not mob:
            continue
        if mob >= len(names):
            add(BAD, "qc_mob_missing", mob)
            continue
        if sv is not None and mob not in sv["mobs"]:
            add(WARN, "qc_mob_nospawn", names[mob], mob)
        elif sv is not None:
            add(OK, "qc_mob_ok", names[mob], cnt, len(set(sv["mobs"][mob])))
    # items a juntar
    quest_drops = qdrops
    for f in row.get("FarmItems") or []:
        t, i = f.get("Type", 0), f.get("TypeId", 0)
        if not t:
            continue
        lab = refs.item_label(t, i)
        if lab == "?":
            add(BAD, "qc_item_missing", t, i)
            continue
        if t in (27, 28, 29):
            if quest_drops is None:
                quest_drops = {}
                d = mobs_doc
                if d is None:
                    from .refs import _doc
                    d = _doc(refs.sah, "monster", "Monster.SData")
                for k, (_m, r) in enumerate(d.tables[0].rows if d is not None else []):
                    q = r.get("QuestItemId", 0)
                    if q and q > 0:
                        quest_drops.setdefault(q % 1000, []).append(k)
            who = quest_drops.get(i, [])
            if not who:
                add(WARN, "qc_item_nodrop", lab)
            else:
                add(OK, "qc_item_drop", lab, ", ".join(names[k] for k in who[:3] if k < len(names)) +
                    (" ..." if len(who) > 3 else ""))
        elif gm is not None:
            try:
                info = gm.item_row(t * 1000 + i)
                grade = int((info or {}).get("Grade") or 0)
                who = gm.droppers(grade, 50) if grade else []
                if who:
                    add(OK, "qc_item_db", lab, len(who))
                else:
                    add(WARN, "qc_item_nodb", lab)
            except Exception:  # noqa
                pass
    # recompensas
    used = [r for r in row.get("Results") or [] if r.get("Exp") or r.get("Money") or r.get("ItemType1") or
            r.get("ItemType2") or r.get("ItemType3") or r.get("NextQuestId")]
    if not used:
        add(WARN, "qc_no_reward")
    for k, res in enumerate(row.get("Results") or [], 1):
        for j in (1, 2, 3):
            t, i = res.get("ItemType%d" % j, 0), res.get("ItemTypeId%d" % j, 0)
            if not t:
                continue
            lab = refs.item_label(t, i)
            if lab == "?":
                add(BAD, "qc_reward_missing", k, t, i)
                continue
            info = refs.item_info(t, i)
            if info and jobs and any(info["classes"]) and \
                    not any(info["classes"][JOBS.index(j_)] for j_ in jobs):
                add(WARN, "qc_reward_class", k, lab)
        nq = res.get("NextQuestId", 0)
        if nq and nq not in quests and nq not in NO_QUEST:
            add(BAD, "qc_next_missing", k, nq)
    pq = row.get("PreviousQuestId", 0)
    if pq and pq not in quests and pq not in NO_QUEST:
        add(BAD, "qc_prev_missing", pq)
    seen = set()
    out = [x for x in out if not (x in seen or seen.add(x))]
    if not any(lv != OK for lv, _t in out):
        out.append((OK, tr("qc_all_ok")))
    return out


def check_all(doc, refs, folder=None, gm=None, progress=None):
    """[(nivel, Id, nombre, texto)] de todas las misiones (sin las lineas que estan bien)."""
    qt = next((t for t in doc.tables if t.title == "Quests"), None)
    if qt is None:
        return []
    from .refs import _doc
    mobs_doc = _doc(refs.sah, "monster", "Monster.SData")
    out = []
    n = len(qt.rows)
    idx = doc_index(doc)
    qdrops = {}
    for k, (_m, r) in enumerate(mobs_doc.tables[0].rows if mobs_doc is not None else []):
        q = r.get("QuestItemId", 0)
        if q and q > 0:
            qdrops.setdefault(q % 1000, []).append(k)
    for k, (_m, r) in enumerate(qt.rows):
        if progress and k % 100 == 0:
            progress(k, n)
        nm = show(r.get("Name", "")).strip()
        if not nm or not nm.replace("?", "").replace(" ", "").strip("!.<>"):
            continue                       # sin nombre o solo "???" (misiones coreanas sin traducir)
        for lv, txt in check(r, doc, refs, folder, gm, mobs_doc, idx, qdrops):
            if lv != OK and txt != tr("qc_no_server"):
                out.append((lv, r.get("Id", 0), show(r.get("Name", "")), txt))
    order = {"bad": 0, "warn": 1}
    out.sort(key=lambda x: (order.get(x[0], 2), x[1]))
    return out


def check_all_window(ed):
    """Revisar todas las misiones del NpcQuest abierto (en segundo plano) y mostrar la lista."""
    from .monster_extra import map_dir
    from .gmpanel import _bg
    from .refs import ClientRefs
    from .tools import ResultsWindow
    folder = map_dir(ed.w)
    refs = ClientRefs.of(ed.sah)
    ed.w.config(cursor="watch")

    def done(rows):
        ed.w.config(cursor="")
        qi = next((k for k, t in enumerate(ed.doc.tables) if t.title == "Quests"), None)
        ids = {r.get("Id"): k for k, (_m, r) in enumerate(ed.doc.tables[qi].rows)} if qi is not None else {}

        def go(row):
            n = ids.get(int(row[1]))
            if n is None:
                return
            for ti, (tix, _p, _t, _s) in enumerate(ed.tabs):
                if tix == qi:
                    ed.nb.select(ti)
                    ed.fill_current()

                    def sel(ti=ti, tries=0):
                        tv = ed.trees[ti]
                        if tv.exists(str(n)):
                            tv.selection_set(str(n))
                            tv.see(str(n))
                            tv.focus(str(n))
                            ed.w.lift()
                        elif tries < 20:
                            ed.w.after(150, lambda: sel(ti, tries + 1))
                    sel()
                    return
        shown = [({"bad": "✖", "warn": "⚠"}.get(lv, lv), qid, name, txt) for lv, qid, name, txt in rows]
        nbad = sum(1 for r in rows if r[0] == "bad")
        ResultsWindow(ed.w, tr("qk_all"), [("", 30), ("Id", 60), (tr("qc_quest"), 220), (tr("qk_problem"), 560)],
                      shown, on_open=go, info=tr("qk_all_info", len({r[1] for r in rows}), nbad, len(rows) - nbad) +
                      ("" if folder else "  " + tr("qc_no_server")))
    _bg(ed.w, lambda: check_all(ed.doc, refs, folder), done)
