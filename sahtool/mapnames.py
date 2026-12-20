# -*- coding: utf-8 -*-
"""Nombres de los mapas por numero (MapId). El cliente y el servidor no traen una lista "numero -> nombre" (el
juego la tiene adentro). Se arma asi, en este orden:

  1. los nombres que escribiste o importaste vos (config\\sah_tool_map_names.json), que siempre ganan;
  2. la lista de mapas de Shaiya Essentials (EP6.4) que viene con el programa;
  3. un comentario en el titulo de la seccion del Map.ini del servidor ([SET_ZONE_1] // Erina), si lo hay;
  4. world\\N.txt del cliente cuando nombra un solo lugar que no es un portal.
Sin nada de eso se ve solo el numero."""
import json
import os
import re

# Lista de mapas de Shaiya Essentials (la que usa el usuario para saber a que mapa hace referencia cada numero).
ESSENTIALS = {
    0: "Raigo/Karis (D-Water)", 1: "Light map1 (Erina)", 2: "Dark map1 (Reikeuseu)", 3: "D1 light portal",
    4: "D1 Boss room", 5: "Cornwell Ruins", 6: "Light Asmo room", 7: "Argilla Ruins", 8: "Knight room", 9: "D2",
    10: "D2 floor 2", 11: "Kimu room", 12: "Cloron", 13: "Cloron floor 2", 14: "Cloron floor 3", 15: "Fantasma",
    16: "Fantasma floor 2", 17: "Fantasma floor 3", 18: "Proelium", 19: "Light map2 (Willieoseu)",
    20: "Dark map2 (Keuraijen)", 21: "Maitreyan", 22: "Maitreyan boss room", 23: "Aidion Nekria",
    24: "Aidion Nekria floor 2", 25: "Elemental Cave", 26: "Ruber Chaos", 27: "Ruber Chaos floor 2",
    28: "Light map3 (Adellia)", 29: "Dark map3 (Adeurian)", 30: "Cantabilian", 31: "20-30 dungeon light",
    32: "20-30 dungeon dark", 33: "Fedion Temple", 34: "Kalamus House", 35: "Apulune", 36: "Iris",
    37: "Stigma cave", 38: "Aurizen ruins", 39: "Secret battle arena", 40: "Arena", 41: "Secret Prison",
    42: "Blackmarket", 43: "Pando", 44: "Lanhaar", 45: "DD1", 46: "DD2", 47: "Jungle",
    48: "Cryptic Throne (Light)", 49: "Cryptic Throne (Fury)", 50: "GRB Map", 51: "Light Guildhouse",
    52: "Dark Guildhouse", 53: "Light Management Office", 54: "Dark Management Office",
    55: "SkyCity floor 1 (Light)", 56: "SkyCity floor 1 (Fury)", 57: "SkyCity floor 2", 58: "SkyCity floor 3",
    59: "Etain Garden (Light)", 60: "Stadium", 61: "Etain Garden (Fury)", 62: "Variant Kalamus House (unused)",
    63: "Variant Aurizen Ruins (unused)", 64: "Oblivion Island", 65: "Caelum Sacra floor 1 Light",
    66: "Caelum Sacra floor 1 Fury", 67: "Caelum Sacra floor 2 (Exiel room)", 68: "Valdemar Regnum",
    69: "Palaion Regnum", 70: "Kanos Illium", 71: "Queen Vanus", 72: "Queen Servus", 73: "Zehar Mine",
    74: "Dimension Crack", 75: "Pantanassa", 76: "Theodores", 77: "Arcanus Ruins", 78: "Arcanus Ruins 2F",
    79: "Hypnosis Ruins", 80: "Unused (copy of 40 Arena)", 81: "Canyon of Greed", 82: "Unused (copy of 40 Arena)",
    83: "Unused (copy of 40 Arena)", 84: "Unused (copy of 40 Arena)", 85: "Volcano Map",
    86: "Wildlands (LoL Map Acid)", **{m: "Battle Zone %d" % (m - 99) for m in range(100, 110)}}
FREE_IDS = range(87, 100)        # libres para mapas nuevos (desde 110 no hay minimapa ni nombre en el juego)
NO_NAME_FROM = 110
CFG = ".sah_tool_map_names"


def _cfg_path():
    from . import errlog
    return errlog.cfg_path(CFG) + ".json"


def user_names():
    try:
        with open(_cfg_path(), encoding="utf-8") as fh:
            return {int(k): str(v) for k, v in json.load(fh).items() if str(v).strip()}
    except (OSError, ValueError, AttributeError):
        return {}


def save_user_names(names):
    p = _cfg_path()
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({str(k): v for k, v in sorted(names.items()) if str(v).strip()}, fh, ensure_ascii=False, indent=1)
    _CACHE.clear()


def area_names(sah):
    """{mapa: [lugares de world\\N.txt]}"""
    from .imaging import read_entry
    out = {}
    f = sah.folder_by_parts((b"", b"world")) if sah is not None else None
    for e in (f.files if f is not None else []):
        n = e.name.decode("latin-1")
        if not (n.lower().endswith(".txt") and n[:-4].isdigit()):
            continue
        try:
            d = read_entry(sah, e, 1 << 20)
            t = d.decode("utf-16") if d[:2] in (b"\xff\xfe", b"\xfe\xff") else d.decode("latin-1")
        except Exception:  # noqa
            continue
        names = []
        for line in t.splitlines():
            if "\t" in line:
                v = line.split("\t", 1)[1].strip()
                if v:
                    names.append(v)
        out[int(n[:-4])] = names
    return out


def client_names(sah):
    """{mapa: (nombre, de_donde)} sacado del cliente: world\\N.txt cuando nombra un solo lugar."""
    out = {}
    for m, names in area_names(sah).items():
        places = [n for n in dict.fromkeys(names) if not n.lower().startswith(("portal", "to ", "ship ", "boat ",
                                                                                "teleport", "lv"))]
        if len(places) == 1:
            out[m] = (places[0], "txt")
    return out


def server_info(map_ini_path):
    """{mapa: {"type": "F"/"D", "comment": texto}} del Map.ini del servidor ({} si no se puede leer)."""
    out = {}
    try:
        from .srvini import IniFile
        with open(map_ini_path, "rb") as fh:
            ini = IniFile(fh.read())
    except (OSError, TypeError):
        return out
    for name, _a, _b in ini.sections():
        m = re.match(r"SET_ZONE_(\d+)$", name.strip(), re.I)
        if m:
            out[int(m.group(1))] = {"type": (ini.get(name, "MapType") or "").strip().upper()[:1],
                                    "comment": ini.comment_of(name)}
    return out


def all_sources(sah, map_ini_path=None):
    """{mapa: (nombre, de_donde)} sin lo del usuario: lista Essentials > comentario del Map.ini > cliente."""
    out = {m: (n, "txt") for m, (n, _s) in client_names(sah).items()} if sah is not None else {}
    for m, info in (server_info(map_ini_path) if map_ini_path else {}).items():
        if info["comment"]:
            out[m] = (info["comment"], "ini")
    for m, n in ESSENTIALS.items():
        out[m] = (n, "list")
    return out


def parse_list(text):
    """Lista de mapas en texto ("0= Raigo", "75 - Pantanassa", "100 to 109 - Battle Zones") -> {mapa: nombre}."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d+)\s*(?:(?:to|a|-|\.\.)\s*(\d+)\s*)?[=:\-\t]\s*(.+?)\s*$", line, re.I)
        if not m:
            continue
        a, b, name = int(m.group(1)), m.group(2), m.group(3).strip()
        if not name:
            continue
        if b is not None and int(b) >= a and int(b) - a < 200:
            for k in range(a, int(b) + 1):
                out[k] = "%s %d" % (name, k - a + 1) if int(b) > a else name
        else:
            out[a] = name
    return out


_CACHE = {}


def _map_ini():
    try:
        from .gui.tools import _server_file
        return _server_file("Map.ini")
    except Exception:  # noqa
        return None


def names(sah):
    """{mapa: nombre} con lo del usuario encima de lo del cliente."""
    key = id(sah)
    hit = _CACHE.get(key)
    if hit is None or hit[0] is not sah:
        mi = _map_ini()
        auto = {m: n for m, (n, _src) in all_sources(sah, mi).items()}
        hit = _CACHE[key] = (sah, auto)
    out = dict(hit[1])
    out.update(user_names())
    return out


def label(sah, map_id, known=None):
    known = names(sah) if known is None else known
    try:
        m = int(map_id)
    except (TypeError, ValueError):
        return str(map_id)
    n = known.get(m)
    return "%d · %s" % (m, n) if n else str(m)


def parse(text):
    """'35 · Apulune' -> 35 (ValueError si no empieza con un numero)."""
    return int(str(text).split("·")[0].strip())


def gate_names(sah):
    """{mapa: [nombres de destino de los Gate-Keepers, del mas usado al menos]} (ayuda para ponerle nombre)."""
    import collections
    from .sdata.schema import show
    out = collections.defaultdict(collections.Counter)
    try:
        from .gui.refs import _doc
        d = _doc(sah, "npc", "NpcQuest.SData")
        for t in (d.tables if d is not None else []):
            for _m, r in t.rows:
                for g in (r.get("Targets") if isinstance(r.get("Targets"), list) else []):
                    n = show(g.get("TargetName", "")).strip()
                    if n and "?" not in n:
                        out[g.get("MapId", 0)][n] += 1
    except Exception:  # noqa
        pass
    return {m: [n for n, _c in c.most_common()] for m, c in out.items()}
