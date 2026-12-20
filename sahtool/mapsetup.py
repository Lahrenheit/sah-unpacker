# -*- coding: utf-8 -*-
"""Lo que necesita un mapa para existir en el servidor: su .svmap, su seccion [SET_ZONE_N] en Map.ini y que
MapCount lo incluya (ps_game carga los mapas 0 .. MapCount-1, asi que cada numero en el medio necesita un .svmap;
Shaiya Essentials usa copias del 40 (Arena) para los numeros que no se usan). Tambien prender / apagar las Battle
Zones (100-109), que vienen apagadas porque MapCount = 87."""
import json
import os
import shutil
import struct

from .srvini import IniFile

FILLER = 40                 # mapa que se copia para los numeros sin uso (como hace Essentials con 80, 82-84)
BZ = range(100, 110)


def blank_svmap(size):
    """Bytes de un .svmap vacio (todo caminable, sin monstruos, NPC, portales ni zonas)."""
    size = int(size)
    if size <= 0 or size * size % 8:
        raise ValueError("Tamano de mapa invalido: %d" % size)
    return struct.pack("<i", size) + bytes(size * size // 8) + struct.pack("<i", 0) + struct.pack("<6i", *[0] * 6)


def svmaps(map_dir):
    """{numero: ruta} de los .svmap del servidor."""
    out = {}
    for f in os.listdir(map_dir) if map_dir and os.path.isdir(map_dir) else []:
        if f.lower().endswith(".svmap") and f[:-6].isdigit():
            out[int(f[:-6])] = os.path.join(map_dir, f)
    return out


def map_count(ini):
    try:
        return int((ini.get("BASE", "MapCount") or "0").split()[0])
    except ValueError:
        return 0


def gaps(map_dir, upto):
    """Numeros menores a upto que no tienen .svmap (ps_game los necesita si MapCount los incluye)."""
    have = svmaps(map_dir)
    return [m for m in range(upto) if m not in have]


def zone_section(ini, n):
    for name, _a, _b in ini.sections():
        if name.strip().lower() == "set_zone_%d" % n:
            return name
    return None


def ensure_zone(ini, n, map_type="F", rebirth=None):
    """Seccion [SET_ZONE_n] (la crea si no esta). rebirth = (mapa, x, y, z) o None."""
    sec = zone_section(ini, n)
    if sec is None:
        pairs = [("MapType", map_type)]
        if rebirth:
            pairs.append(("RebirthMapPos", "%d, %.2f, %.2f, %.2f" % tuple(rebirth)))
        ini.add_section("SET_ZONE_%d" % n, pairs, sep="\t\t = ")
        return True
    ini.set(sec, "MapType", map_type)
    if rebirth:
        ini.set(sec, "RebirthMapPos", "%d, %.2f, %.2f, %.2f" % tuple(rebirth))
    return False


def fill_gaps(map_dir, ids, filler=FILLER, save=None):
    """Crea un .svmap copia del filler para cada numero. save(ruta)(bytes) guarda (con .bak / historial)."""
    have = svmaps(map_dir)
    src = have.get(filler)
    if src is None:
        raise ValueError("No esta el %d.svmap para copiar" % filler)
    with open(src, "rb") as fh:
        raw = fh.read()
    made = []
    for m in ids:
        p = os.path.join(map_dir, "%d.svmap" % m)
        if os.path.exists(p):
            continue
        if save:
            save(p)(raw)
        else:
            shutil.copy2(src, p)
        made.append(p)
    return made


# ------------------------------------------------------------------ Battle Zones
def _state_path():
    from . import errlog
    return errlog.cfg_path(".sah_tool_battlezones") + ".json"


def bz_state():
    try:
        with open(_state_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def bz_status(map_ini_path, map_dir):
    """dict con lo que hay y lo que falta para que funcionen las Battle Zones."""
    with open(map_ini_path, "rb") as fh:
        ini = IniFile(fh.read())
    have = svmaps(map_dir)
    count = map_count(ini)
    return {"count": count, "on": count > max(BZ),
            "missing_svmap": [m for m in range(max(BZ) + 1) if m not in have],
            "bz_svmap": [m for m in BZ if m in have], "bz_zone": [m for m in BZ if zone_section(ini, m)],
            "state": bz_state()}


def bz_enable(map_ini_path, map_dir, save):
    """MapCount = 110 y un .svmap de relleno en cada numero que falte antes del 110. Devuelve lo hecho."""
    with open(map_ini_path, "rb") as fh:
        raw = fh.read()
    ini = IniFile(raw)
    old = map_count(ini)
    made = fill_gaps(map_dir, gaps(map_dir, max(BZ) + 1), FILLER, save)
    sec = next((n for n, _a, _b in ini.sections() if n.strip().upper() == "BASE"), "BASE")
    ini.set(sec, "MapCount", str(max(old, max(BZ) + 1)))
    save(map_ini_path)(ini.to_bytes())
    prev = bz_state() or {}
    st = {"old_count": prev.get("old_count", old), "created": sorted(set(prev.get("created", [])) | set(made))}
    with open(_state_path(), "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1)
    return old, made


def bz_disable(map_ini_path, save):
    """Vuelve MapCount al valor de antes y saca los .svmap de relleno que creo bz_enable (quedan como .removed)."""
    st = bz_state()
    if not st:
        raise ValueError("no state")
    with open(map_ini_path, "rb") as fh:
        ini = IniFile(fh.read())
    sec = next((n for n, _a, _b in ini.sections() if n.strip().upper() == "BASE"), "BASE")
    ini.set(sec, "MapCount", str(st["old_count"]))
    save(map_ini_path)(ini.to_bytes())
    gone = []
    for p in st.get("created", []):
        if os.path.exists(p):
            os.replace(p, p + ".removed")
            gone.append(p)
    os.remove(_state_path())
    return st["old_count"], gone
