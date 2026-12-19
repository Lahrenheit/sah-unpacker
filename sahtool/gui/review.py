# -*- coding: utf-8 -*-
"""Revision general antes de publicar: junta en un solo informe los chequeos que estan sueltos.
- Referencias del cliente (texturas, modelos, sonidos que faltan; listas MLX/MLT rotas).
- Portales con destino fuera del mapa o a un mapa que no existe.
- Misiones con items, monstruos, NPC o misiones que no existen (cliente y servidor).
- Cliente vs servidor: los .SData que estan en los dos lados y no coinciden (filas y campos).
- Cliente vs base (si hay una conexion abierta): Items, Skills, Monstruos distintos de PS_GameDefs.
Doble clic en una fila abre el archivo (o la herramienta que lo arregla)."""
import os
from tkinter import messagebox

from ..i18n import tr


def _server_docs():
    from .tools import _server_file
    out = {}
    for name in ("Item.SData", "Monster.SData", "NpcQuest.SData", "SetItem.SData", "Skill.SData", "NpcSkill.SData",
                 "KillStatus.SData"):
        p = _server_file(name)
        if p:
            out[name.lower()] = p
    return out


def run_review(s, progress=None):
    from ..clientcheck import references, verify, load_docs
    from ..checks import check_portals, check_quests, item_keys, mob_ids
    from ..sdata.formats import SDataDoc
    from .history import diff_docs
    rows = []
    say = progress or (lambda *_: None)
    # 1. referencias
    say(tr("rv_step_refs"))
    try:
        refs = references(s)
        per = {}
        for c, src, det in verify(s, refs):
            per[c] = per.get(c, 0) + 1
            if per[c] <= 200:                 # el resto se ve en Verificar referencias
                rows.append((tr("rv_c_refs"), tr("vf_" + c), src, det))
        for c, n in per.items():
            if n > 200:
                rows.append((tr("rv_c_refs"), tr("vf_" + c), "", tr("rv_more", n - 200, n)))
    except Exception as e:  # noqa
        rows.append((tr("rv_c_refs"), "ERROR", "", str(e)))
    say(tr("rv_step_docs"))
    docs = {p.rsplit("\\", 1)[-1].lower(): (p, d) for p, d in load_docs(s)}
    # 2. portales
    try:
        nq = docs.get("npcquest.sdata")
        for f, what, det in check_portals(s, nq[1] if nq else None):
            rows.append((tr("rv_c_portals"), what, f, det))
    except Exception as e:  # noqa
        rows.append((tr("rv_c_portals"), "ERROR", "", str(e)))
    # 3. misiones
    say(tr("rv_step_quests"))
    srv = _server_docs()
    try:
        items = item_keys(docs["item.sdata"][1]) if "item.sdata" in docs else None
        mobs = mob_ids(docs["monster.sdata"][1]) if "monster.sdata" in docs else None
        if "npcquest.sdata" in docs:
            for f, q, det in check_quests(docs["npcquest.sdata"][1], items, mobs, docs["npcquest.sdata"][0]):
                rows.append((tr("rv_c_quests"), q, f, det))
        if "npcquest.sdata" in srv:
            with open(srv["npcquest.sdata"], "rb") as fh:
                for f, q, det in check_quests(SDataDoc("NpcQuest.SData", fh.read()), items, mobs,
                                              srv["npcquest.sdata"]):
                    rows.append((tr("rv_c_quests"), q, f, det))
    except Exception as e:  # noqa
        rows.append((tr("rv_c_quests"), "ERROR", "", str(e)))
    # 4. cliente vs servidor (archivos)
    say(tr("rv_step_server"))
    for key, path in srv.items():
        if key not in docs:
            continue
        try:
            with open(path, "rb") as fh:
                sd = SDataDoc(os.path.basename(path), fh.read())
            diffs = diff_docs(docs[key][1], sd, limit=300)
            for tab, i, name, col, a, b in diffs:
                rows.append((tr("rv_c_server"), "%s · %s #%d %s" % (key, tab, i, name), docs[key][0],
                             "%s: %s ≠ %s" % (col, a, b)))
        except Exception as e:  # noqa
            rows.append((tr("rv_c_server"), "ERROR", path, str(e)))
    # 5. cliente vs base
    from .. import dbsession
    if dbsession.active():
        say(tr("rv_step_db"))
        try:
            from .. import gmdb, syncdiff
            from .dbbrowser import Db
            gm = gmdb.Gm(Db(dbsession.connect("PS_GameDefs")))
            for k in syncdiff.KINDS:
                d = next((v for v in docs.values() if v[1].kind == k), None)
                if d is None:
                    continue
                cols, dbrows = gm.table(syncdiff.TABLE[k])
                r = syncdiff.compare(d[1], cols, dbrows, False)
                for c in r.changes[:300]:
                    rows.append((tr("rv_c_db"), "%s · %s" % (k, c.name), d[0], "%s: %s ≠ %s" % (c.label, c.old,
                                                                                               c.new)))
                for key, name in r.only_client[:100]:
                    rows.append((tr("rv_c_db"), "%s · %s" % (k, name), d[0], tr("sy_only_client")))
                for key in r.only_server[:100]:
                    rows.append((tr("rv_c_db"), "%s · %s" % (k, key), d[0], tr("sy_only_server")))
        except Exception as e:  # noqa
            rows.append((tr("rv_c_db"), "ERROR", "", str(e)))
    else:
        rows.append((tr("rv_c_db"), tr("rv_db_skip"), "", ""))
    return rows


def review(app):
    from .tools import _need, _bg, ResultsWindow
    title = tr("rv_title")
    if not _need(app, title):
        return
    s = app.st["s"]

    def show(rows):
        counts = {}
        import re
        for r in rows:
            if r[1] == tr("rv_db_skip"):
                continue
            m = re.search(r"\((\d+)\)$", r[3]) if r[3].startswith("…") else None
            counts[r[0]] = counts.get(r[0], 0) + (int(m.group(1)) - 200 if m else 1)
        info = tr("rv_info", sum(counts.values())) + "\n" + "  ·  ".join(
            "%s: %d" % kv for kv in sorted(counts.items()))
        if not counts:
            info = tr("rv_all_ok")

        def open_row(r):
            p = r[2]
            if p and not os.path.isabs(p):
                app.goto(p, then_sdata=True)
            elif r[0] == tr("rv_c_db"):
                from .tools import _open_sync
                _open_sync(app)
        win = ResultsWindow(app.root, title, [(tr("rv_col_cat"), 150), (tr("ck_col_what"), 300),
                                              (tr("tl_col_file"), 260), (tr("tl_col_detail"), 380)], rows,
                            on_open=open_row, info=info)
        return win
    try:
        _bg(app, title, lambda: run_review(s), show)
    except Exception as e:  # noqa
        messagebox.showerror(title, str(e))
