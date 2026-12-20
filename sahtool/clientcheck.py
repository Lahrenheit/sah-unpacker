# -*- coding: utf-8 -*-
"""Herramientas sobre el cliente abierto (sin ventana):

  references(sah)      que archivos nombra cada modelo / mapa / efecto (MON, ITM, MLT, MLX, ALT, SMOD, VANI, WLD,
                       EFT, Seff, DG, WTR, PC, ENV...). Sirve para "Quien usa este archivo?" y para verificar.
  who_uses(idx, path)  los archivos que nombran a path (por nombre: si hay dos con el mismo nombre en carpetas
                       distintas, aparecen los dos).
  verify(sah)          referencias rotas (nombran un archivo que no esta), modelos e iconos de los SData que no
                       existen y archivos con datos fuera del .saf.
  search(sah, texto)   busca un numero o un texto en todos los SData del cliente.
"""
import os
import re
import struct

from .archive import path_str
from .imaging import read_entry

REF_EXTS = ("mon", "itm", "it2", "mlt", "mlx", "alt", "smod", "vani", "wld", "eft", "ef2", "ef3", "seff", "dg",
            "wtr", "pc", "env", "3de", "mani")
TARGET_EXTS = ("dds", "tga", "bmp", "jpg", "3dc", "3do", "3de", "ani", "mlt", "itm", "mon", "smod", "vani", "eft",
               "wav", "seff", "dg", "wtr", "mani", "alt", "pc", "ctl", "ef2", "ef3", "wld", "env")
IMAGE = ("dds", "tga", "bmp", "jpg")
TOKEN = re.compile(rb"[A-Za-z0-9_\-]+(?:[ .][A-Za-z0-9_\-]+)*\.(?:%s)(?![A-Za-z0-9])"
                   % b"|".join(e.encode() for e in TARGET_EXTS), re.I)
MAX_SCAN = 64 << 20


def _s(v):
    """Texto visible de un valor de SData (los textos son objetos Text)."""
    return v.text if hasattr(v, "text") and hasattr(v, "raw") else ("" if v is None else str(v))


def _key(name):
    """Clave para comparar nombres: las imagenes por nombre sin extension (el juego busca .dds / .tga)."""
    n = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
    stem, _, ext = n.rpartition(".")
    return ("img:" + stem) if ext in IMAGE else n


def _files(sah):
    for e in sah.root.walk_files():
        yield path_str(e.parent.parts() + (e.name,)), e


def _wld_names(data):
    """Nombres de un .wld leidos con su formato (sin la basura que queda despues del 0 en los textos de 256)."""
    from .wld import Wld, S256
    w = Wld(data)
    out = set()

    def walk(v):
        if isinstance(v, S256):
            for m in TOKEN.finditer(v.raw.split(b"\0", 1)[0]):
                out.add(m.group(0).decode("latin-1").strip())
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
    walk([v for k, v in vars(w).items() if k not in ("heights", "textures", "tail")])
    return out


def scan_refs(data, ext=""):
    if ext == "wld":
        try:
            return _wld_names(data)
        except (ValueError, struct.error):
            pass
    blobs = [data]
    if ext == "mlx" or data[1:2] == b"\0":
        blobs.append(data.replace(b"\0", b""))
    out = set()
    for b in blobs:
        for m in TOKEN.finditer(b):
            out.add(m.group(0).decode("latin-1").strip())
    return out


def references(sah, progress=None):
    """{ruta_del_archivo: set(nombres que menciona)} para todos los archivos que nombran a otros."""
    todo = [(p, e) for p, e in _files(sah) if p.rsplit(".", 1)[-1].lower() in REF_EXTS]
    refs = {}
    for i, (p, e) in enumerate(todo):
        if progress:
            progress(i, len(todo), p)
        try:
            data = read_entry(sah, e, MAX_SCAN)
        except OSError:
            continue
        r = scan_refs(data, p.rsplit(".", 1)[-1].lower())
        own = _key(p)
        r = {x for x in r if _key(x) != own}
        if r:
            refs[p] = r
    return refs


def who_uses(refs, path):
    k = _key(path)
    return sorted((src, sorted(x for x in names if _key(x) == k)) for src, names in refs.items()
                  if any(_key(x) == k for x in names))


# ------------------------------------------------------------------ verificar
# Listas de modelos por indice: los clientes recortados dejan entradas sin archivo y el juego solo las carga
# si un item / personaje usa ese numero; se informan aparte para no tapar las referencias rotas de verdad.
LIST_EXTS = ("mlx", "mlt")


def _found(name, have):
    """El nombre existe, o existe lo que queda al sacar basura delante ("29 L_A1_x.tga" -> "L_A1_x.tga")."""
    if _key(name) in have:
        return True
    parts = name.split(" ")
    return any(_key(" ".join(parts[i:])) in have for i in range(1, len(parts)))


def _dds_size(data):
    if data[:4] == b"DDS ":
        h, w = struct.unpack_from("<II", data, 12)
        return w, h
    if len(data) >= 18 and data[2] in (2, 10):
        return struct.unpack_from("<HH", data, 12)
    return None


def verify(sah, refs=None, progress=None):
    """Lista de (categoria, archivo, detalle). categorias: outside, ref, ref_sound, model, icon, error."""
    from .model3d.scenes import SahAssets
    out = []
    saf_size = os.path.getsize(sah.saf)
    files = list(_files(sah))
    for p, e in files:
        if e.offset + e.size > saf_size:
            out.append(("outside", p, "%d bytes" % e.size))
    have = {_key(p) for p, _ in files}
    if refs is None:
        refs = references(sah, progress)
    for src, names in sorted(refs.items()):
        listing = src.rsplit(".", 1)[-1].lower() in LIST_EXTS
        for n in sorted(names):
            if not _found(n, have) and not n.lower().startswith("null."):
                if n.lower().endswith(".wav"):
                    cat = "ref_sound"
                else:
                    cat = "ref_list" if listing else "ref"
                out.append((cat, src, n))
    assets = SahAssets(sah)
    out += _verify_sdata(sah, assets)
    return out


def _count_rows(assets, path, cache):
    if path in cache:
        return cache[path]
    n = None
    try:
        from .sdata.formats import SDataDoc
        doc = SDataDoc(path.rsplit("/", 1)[-1], assets.read(path))
        n = len(doc.tables[0].rows)
    except Exception:  # noqa
        n = None
    cache[path] = n
    return n


def _load(assets, path):
    from .sdata.formats import SDataDoc
    p = assets.resolve(path) or assets.find(path.rsplit("/", 1)[-1])
    if not p:
        return None, None
    try:
        return p, SDataDoc(p.rsplit("/", 1)[-1], assets.read(p))
    except Exception:  # noqa
        return p, None


def _verify_sdata(sah, assets):
    from .sdata import views
    from .sdata.icons import ITEM_SHEETS, SKILL_SHEETS, item_icon_base
    out, cache, sheets = [], {}, {}
    missing = {}                     # (categoria, archivo_que_falta) -> [cantidad, sdata, ejemplo]

    def miss(cat, what, src, example):
        m = missing.setdefault((cat, what), [0, src, example])
        m[0] += 1

    def sheet_cells(name):
        """Celdas de 32x32 de la hoja; None = no esta; -1 = no se pudo medir."""
        if name not in sheets:
            res = None
            for ext in (".dds", ".tga"):
                p = assets.resolve("interface/icon/" + name + ext)
                if p:
                    try:
                        wh = _dds_size(assets.read(p))
                        res = (wh[0] // 32) * (wh[1] // 32) if wh else -1
                    except Exception:  # noqa
                        res = -1
                    break
            sheets[name] = res
        return sheets[name]

    def icon_ok(table, ident):
        start = name = None
        for st, nm in table:
            if st <= ident:
                start, name = st, nm
        if name is None:
            return "?"
        cells = sheet_cells(name)
        if cells is None:
            return ("sheet", "interface\\icon\\%s.dds" % name)
        if cells >= 0 and ident - start >= cells:
            return ("cell", "%s.dds #%d" % (name, ident - start))
        return None

    p, doc = _load(assets, "Item/Item.SData")
    if doc is not None:
        for meta, it in doc.tables[0].rows:
            name = "%s (%s/%s)" % (_s(it.get("Name")), it.get("ItemType", "?"), it.get("ItemTypeId", "?"))
            t = it.get("ItemType", 0)
            if it.get("Icon"):
                bad = icon_ok(ITEM_SHEETS, item_icon_base(t) + it["Icon"])
                if bad and bad[0] == "sheet":
                    miss("icon", bad[1], "Item.SData", name)
                elif bad:
                    out.append(("icon", "Item.SData", "%s -> %s" % (name, bad[1])))
            if t in views.WEAPON_TYPES or t in views.ARMOR_TYPES:
                targets = views.item_3d_targets(it, assets)
                if not targets:
                    miss("model", "ItemType %d: %s" % (t, "Item\\%02d.ITM" % t if t in views.WEAPON_TYPES
                                                       else "Character\\...\\*_%s.MLT" % views.ARMOR_TYPES[t]),
                         "Item.SData", name)
                for label, tp, row in targets[:1]:
                    n = _count_rows(assets, tp, cache)
                    if n is not None and row >= n:
                        out.append(("model", "Item.SData", "%s -> %s #%d (%d)" % (name, tp, row, n)))
    for fn in ("Skill.SData", "NpcSkill.SData"):
        p, doc = _load(assets, fn)
        if doc is None:
            continue
        seen = set()
        for meta, sk in doc.tables[0].rows:
            ic = sk.get("Icon", 0)
            if ic and ic not in seen:
                seen.add(ic)
                bad = icon_ok(SKILL_SHEETS, ic)
                if bad and bad[0] == "sheet":
                    miss("icon", bad[1], fn, _s(sk.get("Name")))
                elif bad:
                    out.append(("icon", fn, "%s -> %s" % (_s(sk.get("Name")), bad[1])))
    p, doc = _load(assets, "Monster/Monster.SData")
    mon = assets.resolve("Monster/monster.MON") or assets.find("monster.MON", ("Monster",))
    if doc is not None and mon:
        n = _count_rows(assets, mon, cache)
        for i, (meta, m) in enumerate(doc.tables[0].rows):
            if n is not None and m.get("ModelId", 0) >= n:
                out.append(("model", "Monster.SData", "#%d %s -> monster.MON #%d (%d)" % (
                    i, _s(m.get("MobName")), m.get("ModelId", 0), n)))
    p, doc = _load(assets, "NpcQuest.SData")
    npc = assets.resolve("Npc/npc.MON") or assets.find("npc.MON", ("Npc",))
    if doc is not None and npc:
        n = _count_rows(assets, npc, cache)
        for t in doc.tables:
            for meta, r in t.rows:
                if "Model" in r and n is not None and r["Model"] >= n:
                    out.append(("model", "NpcQuest.SData", "%s: %s -> npc.MON #%d (%d)" % (
                        t.title, _s(r.get("Name")), r["Model"], n)))
    for (cat, what), (n, src, ex) in sorted(missing.items()):
        out.append((cat + "_file", src, "%s  (%d, p.ej. %s)" % (what, n, ex)))
    return out


# ------------------------------------------------------------------ busqueda global
SEARCH_FILES = ("item/item.sdata", "monster/monster.sdata", "skill.sdata", "npcskill.sdata", "cash.sdata",
                "setitem.sdata", "npcquest.sdata", "killstatus.sdata", "duallayerclothes.sdata", "guildhouse.sdata")


def sdata_files(sah):
    out = []
    for p, e in _files(sah):
        low = p.replace("\\", "/").lower()
        if low.endswith(".sdata") and (low in SEARCH_FILES or low.rsplit("/", 1)[-1] in SEARCH_FILES):
            out.append((p, e))
    return out


_DOCS_CACHE = {"key": None, "docs": None}
_DOCS_LOCK = __import__("threading").Lock()


def _docs_key(sah, enc):
    import os
    p = getattr(sah, "path", None)
    try:
        return (os.path.abspath(p), os.path.getmtime(p), os.path.getsize(p), enc, id(sah)) if p else None
    except OSError:
        return None


def load_docs(sah, enc="cp1252", cache=True):
    """Abre una vez los SData del cliente para buscar varias veces: [(ruta, SDataDoc)].
    Con cache (para leer, no para cambiar): mientras el data.sah no cambie se devuelven los mismos documentos, asi
    economia, buscar en todo, la web, la revision... no vuelven a leer todo cada vez."""
    if cache:
        key = _docs_key(sah, enc)
        with _DOCS_LOCK:
            if key is not None and _DOCS_CACHE["key"] == key:
                return list(_DOCS_CACHE["docs"])
            docs = load_docs(sah, enc, cache=False)
            if key is not None:
                _DOCS_CACHE.update(key=key, docs=docs)
            return list(docs)
    from .sdata.formats import SDataDoc
    out = []
    for p, e in sdata_files(sah):
        try:
            out.append((p, SDataDoc(p.rsplit("\\", 1)[-1], read_entry(sah, e, 1 << 30), enc)))
        except Exception:  # noqa
            continue
    return out


def search_docs(docs, text, limit=5000):
    """[(archivo, pestana, fila, columna, valor, nombre)] donde aparece text (numero exacto o texto contenido)."""
    text = text.strip()
    if not text:
        return []
    try:
        num = int(text)
    except ValueError:
        num = None
    low = text.lower()
    hits = []
    for p, doc in docs:
        for t in doc.tables:
            for ri, (meta, row) in enumerate(t.rows):
                for col, v in _flat(row):
                    if isinstance(v, bool):
                        continue
                    if hasattr(v, "raw") and hasattr(v, "text"):
                        v = v.text
                    if isinstance(v, int):
                        if num is not None and v == num:
                            hits.append((p, t.title, ri, col, v, _row_name(row)))
                    elif isinstance(v, str) and low in v.lower():
                        hits.append((p, t.title, ri, col, v, _row_name(row)))
                    if len(hits) >= limit:
                        return hits
    return hits


def search(sah, text, enc="cp1252", progress=None, limit=5000):
    """[(archivo, pestana, fila, columna, valor)] donde aparece text (numero exacto o texto contenido)."""
    from .sdata.formats import SDataDoc
    text = text.strip()
    if not text:
        return []
    num = None
    try:
        num = int(text)
    except ValueError:
        pass
    low = text.lower()
    hits = []
    files = sdata_files(sah)
    for i, (p, e) in enumerate(files):
        if progress:
            progress(i, len(files), p)
        if len(hits) >= limit:
            break
        try:
            doc = SDataDoc(p.rsplit("\\", 1)[-1], read_entry(sah, e, 1 << 30), enc)
        except Exception:  # noqa
            continue
        for t in doc.tables:
            for ri, (meta, row) in enumerate(t.rows):
                for col, v in _flat(row):
                    if isinstance(v, bool):
                        continue
                    if hasattr(v, "raw") and hasattr(v, "text"):
                        v = v.text
                    if isinstance(v, int):
                        if num is not None and v == num:
                            hits.append((p, t.title, ri, col, v, _row_name(row)))
                    elif isinstance(v, str):
                        if low in v.lower():
                            hits.append((p, t.title, ri, col, v, _row_name(row)))
    return hits[:limit]


def _flat(row, prefix=""):
    for k, v in row.items():
        if isinstance(v, dict):
            yield from _flat(v, prefix + k + ".")
        elif isinstance(v, list):
            for i, x in enumerate(v):
                if isinstance(x, dict):
                    yield from _flat(x, "%s%s[%d]." % (prefix, k, i))
                else:
                    yield "%s%s[%d]" % (prefix, k, i), x
        else:
            yield prefix + k, v


def _row_name(row):
    for k in ("ItemName", "MobName", "SkillName", "ProductName", "Name", "NpcName", "QuestName", "SetName"):
        v = _s(row.get(k))
        if v:
            return v
    return ""
