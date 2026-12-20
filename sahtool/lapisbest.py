# -*- coding: utf-8 -*-
"""Mejor seleccion de lapisias para un item (panel de GM): las que mas suben el stat de la clase, entre las que
van en ese tipo de item, y en las armaduras sin elemento propio, una lapisia de elemento (la "II" si existe).

Las filas de lapisias y del item usan los nombres de campo del Item.SData (MinLevel, Str, Attrib...); las de la base
se pasan por from_db(). Sin ventana: la usa gui/gmpanel.py."""
from .sdata import views

STATS = ("Str", "Dex", "Rec", "Int", "Wis", "Luc")
# clase (columna Job de Chars, 0-5, igual para las dos facciones) -> stat principal
CLASS_STAT = {0: "Str", 1: "Rec", 2: "Dex", 3: "Luc", 4: "Int", 5: "Wis"}
# Attrib: 1-4 = elemento nivel I, 5-8 = nivel II
ELEMENTS = ("fire", "water", "earth", "wind")
WEAPON_ONLY = ("Attack", "AttackAdd", "AttackTime", "Range", "Special")
ARMOR_ONLY = ("Def", "Resist", "Speed")
ONLY_WORDS = ("only", "solo", "sólo", "somente", "apenas", "exclusiv")


def from_db(row):
    """Fila de PS_GameDefs.Items (columnas de la base) -> nombres del Item.SData."""
    from .sdata.sql import ITEM_COLS
    low = {str(k).lower(): v for k, v in row.items()}
    out = {f: low.get(c.lower()) for c, f in ITEM_COLS if c.lower() in low}
    for k in ("ItemID",):
        if k.lower() in low:
            out[k] = low[k.lower()]
    for k, v in list(out.items()):
        if v is None:
            out[k] = 0
        elif k != "Name" and not isinstance(v, (int, float)):
            try:
                out[k] = int(v)
            except (TypeError, ValueError):
                pass
    out["Name"] = str(out.get("Name") or "").strip()
    return out


def element_of(attrib):
    """(elemento, nivel) de un Attrib: (None, 0) si no tiene."""
    a = int(attrib or 0)
    if 1 <= a <= 4:
        return ELEMENTS[a - 1], 1
    if 5 <= a <= 8:
        return ELEMENTS[a - 5], 2
    return None, 0


def item_kind(item_type):
    t = int(item_type or 0)
    if t in views.ACCESSORIES:
        return "accessory"
    shield = t in views.KIND_TYPES["wk_shield"]
    if t in (views.LIGHT_WEAPONS | views.DARK_WEAPONS) and not shield:
        return "weapon"
    if shield or t in (views.LIGHT_GEAR | views.DARK_GEAR):
        return "armor"
    return "other"


def is_helm(item_type):
    return views.gear_part(int(item_type or 0)) == 0


def item_classes(item):
    """Clases (0-5) que pueden usar el item."""
    return [i for i, f in enumerate(views.CLASS_FIELDS) if item.get(f)]


def guess_class(item, job=None):
    """La clase del item si es de una sola; si no, la del personaje (si puede usarlo); si no, la primera."""
    cls = item_classes(item)
    if len(cls) == 1:
        return cls[0]
    if job is not None and (not cls or int(job) in cls):
        return int(job)
    return cls[0] if cls else (int(job) if job is not None else 0)


def _restrictions(lap, desc):
    """Lo que dice la descripcion del cliente sobre donde va (en, es, pt)."""
    d = (desc or "").lower()
    name = str(lap.get("Name") or "").lower()
    only = any(w in d for w in ONLY_WORDS)
    acc = only and ("accessor" in d or "acessório" in d or "acessorio" in d)
    helm = ("helm" in name or "elmo" in name or "capacete" in name or "casco" in name or
            only and any(w in d for w in ("helm", "elmo", "capacete", "casco")))
    boots = only and any(w in d for w in ("footwear", "boots", "botas", "calzado", "calçado"))
    return acc, helm, boots


def allowed(lap, item, desc=None):
    """True si la lapisia puede ir en el item (segun lo que se sabe de las lapisias del juego)."""
    kind = item_kind(item.get("ItemType"))
    acc_only, helm_only, boots_only = _restrictions(lap, desc)
    if int(lap.get("ReqInt") or 0) > int(item.get("MinLevel") or 0):     # "solo items de nivel 31 o mas"
        return False
    if int(lap.get("ReqIg") or 0) == 255 or str(lap.get("Name") or "").startswith("???"):
        return False
    weapon_flag = int(lap.get("MinLevel") or 0) == 1                       # en las lapisias: va en armas
    elem = int(lap.get("Attrib") or 0) > 0
    w_only = any(lap.get(k) for k in WEAPON_ONLY) or (elem and weapon_flag)
    a_only = any(lap.get(k) for k in ARMOR_ONLY) or (elem and not weapon_flag)
    if kind == "accessory":
        return acc_only
    if acc_only:
        return False
    if helm_only and not (kind == "armor" and is_helm(item.get("ItemType"))):
        return False
    if (boots_only or lap.get("Speed")) and views.gear_part(int(item.get("ItemType") or 0)) != 5:
        return False
    if kind == "weapon":
        return weapon_flag and not a_only
    if kind == "armor":
        return not w_only
    return False


def score(lap, stat):
    """(principal, resto): cuanto sube el stat elegido y, para desempatar, los otros stats y HP/MP/SP."""
    main = int(lap.get(stat) or 0)
    rest = sum(int(lap.get(s) or 0) for s in STATS if s != stat)
    rest += sum(int(lap.get(s) or 0) for s in ("Hp", "Mp", "Sp")) / 100.0
    return main, rest


def best(item, lapis, stat, slots, element=None, descs=None, repeat=True, key="ItemTypeId"):
    """Devuelve (gemas, notas). gemas = lista de largo slots con el TypeID de cada lapisia (0 = vacia).
    element = 'fire'/'water'/'earth'/'wind' o None: en armaduras sin elemento propio se pone primero la lapisia de
    ese elemento (nivel II si existe). notas = [(clave, args)] para explicar lo que se hizo."""
    descs = descs or {}
    notes = []
    slots = max(0, int(slots or 0))
    gems = []
    kind = item_kind(item.get("ItemType"))
    if kind == "other":
        return [0] * slots, [("lb_n_kind", ())]
    if element and slots:
        if kind != "armor":
            notes.append(("lb_n_elem_weapon", ()))
        elif element_of(item.get("Attrib"))[0]:
            notes.append(("lb_n_pre_elem", (element_of(item.get("Attrib"))[0],)))
        else:
            cands = [l for l in lapis if element_of(l.get("Attrib"))[0] == element and
                     not any(l.get(s) for s in STATS) and allowed(l, item, descs.get(l.get(key)))]
            if cands:
                el = max(cands, key=lambda l: (element_of(l.get("Attrib"))[1], -int(l.get(key) or 0)))
                gems.append(int(el.get(key)))
                notes.append(("lb_n_elem", (el.get("Name"), element_of(el.get("Attrib"))[1])))
            else:
                notes.append(("lb_n_no_elem", (element,)))
    cands = [l for l in lapis if not int(l.get("Attrib") or 0) and score(l, stat)[0] > 0 and
             allowed(l, item, descs.get(l.get(key)))]
    cands.sort(key=lambda l: (score(l, stat), -int(l.get(key) or 0)), reverse=True)
    if not cands:
        notes.append(("lb_n_none", (stat.upper(),)))
    used = set()
    k = 0
    while len(gems) < slots and cands:
        if repeat:
            gems.append(int(cands[0].get(key)))
        else:
            while k < len(cands) and int(cands[k].get(key)) in used:
                k += 1
            if k >= len(cands):
                break
            gems.append(int(cands[k].get(key)))
            used.add(gems[-1])
    gems += [0] * (slots - len(gems))
    return gems[:slots], notes


def total(gems, lapis, key="ItemTypeId"):
    """{stat: suma} de las lapisias puestas (para mostrar el resultado)."""
    by = {int(l.get(key)): l for l in lapis}
    out = {}
    for g in gems:
        l = by.get(int(g or 0))
        if not l:
            continue
        for s in STATS + ("Hp", "Mp", "Sp", "Attack", "AttackAdd", "Def", "Resist"):
            v = int(l.get(s) or 0)
            if v:
                out[s] = out.get(s, 0) + v
    return out
