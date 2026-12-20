# -*- coding: utf-8 -*-
"""Revisiones extra del cliente abierto (sin ventana):

  unused_files(sah, refs)       modelos / texturas / animaciones que ningun archivo nombra (posibles sin uso)
  check_portals(sah)            portales de los .wld y destinos de los teleportadores (NpcQuest) que llevan a
                                un mapa que no esta o a coordenadas fuera del mapa
  check_quests(docs)            quests que piden o dan items / monstruos / NPC / quests que no existen
  suggest(name, have_paths)     nombres parecidos a un archivo que falta (para arreglar referencias rotas)
  placeholder(name)             archivo de reemplazo neutro (.dds gris, .tga gris, .wav en silencio)
  target_folder(...)            carpeta donde conviene poner el archivo que falta
"""
import difflib
import re
import struct
from collections import Counter

from .archive import path_str
from .clientcheck import _key, _files, _s, IMAGE
from .i18n import tr
from .imaging import read_entry

# Solo carpetas donde los archivos se cargan por nombre desde otro archivo (MON, ITM, MLT, SMOD, WLD, 3DE...).
# Interface, Sound, Sky, Terrain, world\Field y los .eft numerados los abre el juego directamente: no se listan.
UNUSED_TOPS = ("entity", "monster", "npc", "character", "vehicle", "item", "cloak", "strip", "effect")
UNUSED_EXTS = ("dds", "tga", "3dc", "3do", "smod", "ani", "3de", "vani", "mani")
# El juego abre estos por codigo o por numero (shaders, alas, pantalla de login): nunca se listan.
SKIP_PREFIX = ("effect\\eft", "effect\\shader", "interface\\", "world\\field", "cloak\\character",
               "character\\wing")
SKIP_WORDS = ("login", "loading", "select")


def unused_files(sah, refs):
    """[(ruta, bytes)] de archivos que nadie nombra, de mayor a menor. Son candidatos: revisar antes de borrar."""
    used = set()
    for names in refs.values():
        for n in names:
            used.add(_key(n))
            parts = n.split(" ")
            for i in range(1, len(parts)):
                used.add(_key(" ".join(parts[i:])))
    out = []
    for p, e in _files(sah):
        low = p.lower()
        top, _, ext = low.split("\\", 1)[0], None, low.rsplit(".", 1)[-1]
        if top not in UNUSED_TOPS or ext not in UNUSED_EXTS or "\\" not in low:
            continue
        if low.startswith(SKIP_PREFIX) or (top == "effect" and ext not in ("dds", "tga", "3de")):
            continue
        if any(w in low.rsplit("\\", 1)[-1] for w in SKIP_WORDS):
            continue
        if _key(p) in used:
            continue
        out.append((p, e.size))
    out.sort(key=lambda x: -x[1])
    return out


# ------------------------------------------------------------------ portales
def _maps(sah):
    from .wld import Wld
    maps = {}
    for p, e in _files(sah):
        m = re.match(r"world\\(\d+)\.wld$", p, re.I)
        if not m:
            continue
        try:
            maps[int(m.group(1))] = (p, Wld(read_entry(sah, e, 1 << 30)))
        except Exception:  # noqa
            maps[int(m.group(1))] = (p, None)
    return maps


SPECIAL_MAP = 200            # los mapas de evento usan 200 como destino especial (volver): no se revisa


def _check_dest(maps, mid, x, z):
    if mid >= SPECIAL_MAP:
        return None
    hit = maps.get(mid)
    if hit is None:
        return tr("ck_no_map", mid)
    w = hit[1]
    if w is not None and w.field and w.map_size and not (0 <= x <= w.map_size and 0 <= z <= w.map_size):
        return tr("ck_out_map", mid, x, z, int(w.map_size))
    return None


def check_portals(sah, npcquest=None):
    """[(archivo, que, problema)]. npcquest = SDataDoc del NpcQuest (para los teleportadores) o None."""
    maps = _maps(sah)
    out = []
    for mid in sorted(maps):
        p, w = maps[mid]
        if w is None:
            continue
        for i, pt in enumerate(w.portals):
            d = pt["Dest"]
            bad = _check_dest(maps, pt["Map"], d[0], d[2])
            if bad:
                out.append((p, tr("ck_portal", i + 1, pt["Text1"].text if hasattr(pt["Text1"], "text") else ""),
                            bad))
    if npcquest is not None:
        for t in npcquest.tables:
            if not t.title.lower().startswith("gate"):
                continue
            for meta, r in t.rows:
                for k in range(1, 4):
                    tg = r.get("Targets") or []
                    if isinstance(tg, list) and len(tg) >= k:
                        tgt = tg[k - 1]
                    else:
                        tgt = r.get("Targets%d" % k)
                    if not isinstance(tgt, dict):
                        continue
                    mid = tgt.get("MapId", 0)
                    if not mid and not tgt.get("X") and not tgt.get("Z"):
                        continue
                    bad = _check_dest(maps, int(mid), float(tgt.get("X", 0)), float(tgt.get("Z", 0)))
                    if bad:
                        out.append(("NpcQuest.SData", "%s · %s %d (%s)" % (
                            _s(r.get("Name")), tr("ck_target"), k, _s(tgt.get("TargetName"))), bad))
    return out


# ------------------------------------------------------------------ quests
def _get(r, key, default=0):
    v = r.get(key, default)
    return default if v is None else v


def check_quests(npcquest, items=None, mobs=None, where="NpcQuest.SData"):
    """npcquest: SDataDoc; items: set de (Type, TypeId) o None; mobs: set de MobID o None.
    Devuelve [(archivo, quest, problema)]."""
    quests, npcs, rows = set(), set(), []
    none = (0, 9999, 65535)                 # 9999 / 65535: "sin quest" en los SData originales
    for t in npcquest.tables:
        for meta, r in t.rows:
            if t.title == "Quests":
                rows.append(r)
                quests.add(int(_get(r, "Id")))
            elif "NpcType" in r:
                npcs.add((int(_get(r, "NpcType")), int(_get(r, "NpcTypeId"))))
    out = []

    def item_ok(tp, tid):
        return not tp or items is None or (int(tp), int(tid)) in items

    def mob_ok(m):
        return not m or mobs is None or int(m) in mobs

    for r in rows:
        name = "%s %s" % (_get(r, "Id"), _s(r.get("Name")))
        bad = []
        for k in ("PreviousQuestId",):
            q = int(_get(r, k))
            if q not in none and q not in quests:
                bad.append(tr("ck_q_quest", k, q))
        for k in ("Start", "End"):
            nt, ni = int(_get(r, k + "NpcType")), int(_get(r, k + "NpcId"))
            if nt and (nt, ni) not in npcs:
                bad.append(tr("ck_q_npc", k, nt, ni))
        if not item_ok(_get(r, "StartItemType"), _get(r, "StartItemId")):
            bad.append(tr("ck_q_item", "StartItem", _get(r, "StartItemType"), _get(r, "StartItemId")))
        for grp in ("RequiredItems", "FarmItems"):
            for i, it in enumerate(r.get(grp) or [], 1):
                if isinstance(it, dict) and it.get("Count", 1) and not item_ok(it.get("Type"), it.get("TypeId")):
                    bad.append(tr("ck_q_item", "%s%d" % (grp, i), it.get("Type"), it.get("TypeId")))
        for i in (1, 2):
            m = _get(r, "RequiredMobId%d" % i)
            if _get(r, "RequiredMobCount%d" % i) and not mob_ok(m):
                bad.append(tr("ck_q_mob", "RequiredMobId%d" % i, m))
        for ri, res in enumerate(r.get("Results") or [], 1):
            if not isinstance(res, dict):
                continue
            if res.get("NeedMobCount") and not mob_ok(res.get("NeedMobId")):
                bad.append(tr("ck_q_mob", "Results%d.NeedMobId" % ri, res.get("NeedMobId")))
            nid = int(res.get("NeedItemId") or 0)
            if nid and res.get("NeedItemCount") and not item_ok(*divmod(nid, 1000)):
                bad.append(tr("ck_q_item", "Results%d.NeedItemId" % ri, nid // 1000, nid % 1000))
            for j in (1, 2, 3):
                tp, tid = res.get("ItemType%d" % j), res.get("ItemTypeId%d" % j)
                if res.get("ItemCount%d" % j) and not item_ok(tp, tid):
                    bad.append(tr("ck_q_item", "Results%d.Item%d" % (ri, j), tp, tid))
            q = int(res.get("NextQuestId") or 0)
            if q not in none and q not in quests:
                bad.append(tr("ck_q_quest", "Results%d.NextQuestId" % ri, q))
        for b in bad:
            out.append((where, name, b))
    return out


def item_keys(item_doc):
    return {(int(r.get("ItemType", 0)), int(r.get("ItemTypeId", 0))) for _m, r in item_doc.tables[0].rows}


def mob_ids(mob_doc):
    """Monster.SData: el MobID es el numero de fila; las filas sin nombre son huecos."""
    return {i for i, (_m, r) in enumerate(mob_doc.tables[0].rows) if _s(r.get("MobName")).strip()}


# ------------------------------------------------------------------ arreglar referencias rotas
def suggest(name, have_paths, n=6):
    """Rutas existentes con nombre parecido al que falta (mismo tipo: imagen con imagen, sonido con sonido)."""
    base = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
    stem, _, ext = base.rpartition(".")
    img = ext in IMAGE
    pool = {}
    for p in have_paths:
        b = p.rsplit("\\", 1)[-1].lower()
        s2, _, e2 = b.rpartition(".")
        if (e2 in IMAGE) if img else (e2 == ext):
            pool.setdefault(s2, []).append(p)
    out = []
    for m in difflib.get_close_matches(stem, list(pool), n=n, cutoff=0.6):
        out.extend(pool[m])
    return out[:n]


def target_folder(sah, src_path, refs, have_by_key):
    """Carpeta (parts) donde poner un archivo que falta: donde estan los otros archivos que nombra el mismo
    modelo; si no hay, la del modelo."""
    folders = Counter()
    for n in refs.get(src_path, ()):
        hit = have_by_key.get(_key(n))
        if hit is not None:
            folders[hit.parent.parts()] += 1
    if folders:
        return folders.most_common(1)[0][0]
    for p, e in _files(sah):
        if p == src_path:
            return e.parent.parts()
    return None


def _tga(w=4, h=4, rgba=(128, 128, 128, 255)):
    hdr = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8)
    r, g, b, a = rgba
    return hdr + bytes((b, g, r, a)) * (w * h)


def _dds_grey():
    hdr = bytearray(128)
    hdr[:4] = b"DDS "
    struct.pack_into("<IIIIIII", hdr, 4, 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, 4, 4, 8, 0, 1)
    struct.pack_into("<II4s", hdr, 76, 32, 0x4, b"DXT1")
    struct.pack_into("<I", hdr, 108, 0x1000)
    grey = (16 << 11) | (32 << 5) | 16
    return bytes(hdr) + struct.pack("<HHI", grey, grey, 0)


def _wav_silence(ms=100, rate=22050):
    n = rate * ms // 1000
    data = b"\0\0" * n
    return (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(data)) + data)


def placeholder(name):
    """Bytes de un archivo neutro para el nombre que falta, o None si no hay reemplazo seguro para ese tipo."""
    ext = name.rsplit(".", 1)[-1].lower()
    if ext == "dds":
        return _dds_grey()
    if ext == "tga":
        return _tga()
    if ext == "wav":
        return _wav_silence()
    return None


def entries_by_key(sah):
    out = {}
    for p, e in _files(sah):
        out.setdefault(_key(p), e)
    return out


def path_of(e):
    return path_str(e.parent.parts() + (e.name,))
