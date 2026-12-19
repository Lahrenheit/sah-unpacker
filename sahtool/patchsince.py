# -*- coding: utf-8 -*-
"""Que cambio en el data.sah desde el ultimo parche: al crear un parche se guarda una foto del indice (ruta ->
posicion y tamano en el .saf); despues, los archivos con otra posicion / tamano o nuevos son los que cambiaron
(el programa siempre escribe al final del .saf). Sin foto, se compara contra data.sah.bak."""
import json
import os
import time

from .archive import load_sah
from .patch import path_str


def _snap_path():
    from . import errlog
    return errlog.cfg_path(".sah_tool_patch_snapshot") + ".json"


def index(sah):
    return {path_str(e.parent.parts() + (e.name,)): e for e in sah.root.walk_files()}


def save_snapshot(sah_path, sah=None):
    sah = sah or load_sah(sah_path)
    try:
        with open(_snap_path(), encoding="utf-8") as fh:
            allsnap = json.load(fh)
    except (OSError, ValueError):
        allsnap = {}
    allsnap[os.path.abspath(sah_path).lower()] = {
        "time": time.strftime("%Y-%m-%d %H:%M"),
        "files": {p: [e.offset, e.size] for p, e in index(sah).items()}}
    with open(_snap_path(), "w", encoding="utf-8") as fh:
        json.dump(allsnap, fh)


def snapshot(sah_path):
    try:
        with open(_snap_path(), encoding="utf-8") as fh:
            return json.load(fh).get(os.path.abspath(sah_path).lower())
    except (OSError, ValueError):
        return None


def changed(sah_path):
    """(sah, [(ruta, Entry, "nuevo"/"cambiado")], [ruta borrada], desde) comparando con la foto o con el .bak."""
    cur = load_sah(sah_path)
    ci = index(cur)
    snap = snapshot(sah_path)
    if snap:
        old = {p: tuple(v) for p, v in snap["files"].items()}
        since = snap["time"]
    elif os.path.exists(sah_path + ".bak"):
        old = {p: (e.offset, e.size) for p, e in index(load_sah(sah_path + ".bak")).items()}
        since = "bak"
    else:
        return cur, [], [], None
    up = {p.upper(): v for p, v in old.items()}
    out = []
    for p, e in ci.items():
        v = up.get(p.upper())
        if v is None:
            out.append((p, e, "new"))
        elif tuple(v) != (e.offset, e.size):
            out.append((p, e, "changed"))
    have = {p.upper() for p in ci}
    gone = [p for p in old if p.upper() not in have]
    out.sort(key=lambda x: x[0].lower())
    return cur, out, gone, since
