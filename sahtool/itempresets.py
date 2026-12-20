# -*- coding: utf-8 -*-
"""Plantillas de items del panel de GM: lapisias, stats extra y encantamiento guardados con un nombre para
ponerlos igual en otro item (del mismo tipo o no). Se guardan en ~/.sah_tool_item_presets.json y se pueden
exportar / importar para pasarlas a otra PC."""
import json
import os
import time
from .errlog import cfg_path as _cfg_path

PATH = _cfg_path(".sah_tool_item_presets.json")


def _clean(p):
    out = {
        "name": str(p.get("name") or "").strip()[:80],
        "item_id": int(p.get("item_id") or 0),
        "item_name": str(p.get("item_name") or "").strip()[:80],
        "gems": [max(0, min(255, int(g or 0))) for g in (list(p.get("gems") or []) + [0] * 6)[:6]],
        "stats": {str(k).upper(): int(v or 0) for k, v in (p.get("stats") or {}).items()},
        "enchant": max(0, min(20, int(p.get("enchant") or 0))),
        "armor": bool(p.get("armor")),
        "created": str(p.get("created") or time.strftime("%Y-%m-%d %H:%M")),
    }
    out["type"] = out["item_id"] // 1000
    return out


def load(path=PATH):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    items = data.get("presets", []) if isinstance(data, dict) else data
    out = []
    for p in items if isinstance(items, list) else []:
        try:
            q = _clean(p)
        except (TypeError, ValueError, AttributeError):
            continue
        if q["name"]:
            out.append(q)
    return out


def save(presets, path=PATH):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"version": 1, "presets": [_clean(p) for p in presets]}, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def add(preset, path=PATH):
    """Agrega o reemplaza (mismo nombre e item) y guarda. Devuelve la lista nueva."""
    p = _clean(preset)
    lst = [x for x in load(path) if not (x["name"].lower() == p["name"].lower() and x["item_id"] == p["item_id"])]
    lst.append(p)
    save(lst, path)
    return lst


def remove(name, item_id, path=PATH):
    lst = [x for x in load(path) if not (x["name"] == name and x["item_id"] == item_id)]
    save(lst, path)
    return lst


def grouped(presets, item_id):
    """(del mismo item, del mismo tipo, otras) ordenadas por nombre."""
    t = int(item_id) // 1000
    same = sorted((p for p in presets if p["item_id"] == int(item_id)), key=lambda p: p["name"].lower())
    kind = sorted((p for p in presets if p["item_id"] != int(item_id) and p["type"] == t),
                  key=lambda p: (p["item_name"].lower(), p["name"].lower()))
    other = sorted((p for p in presets if p["type"] != t), key=lambda p: (p["item_name"].lower(), p["name"].lower()))
    return same, kind, other


def import_file(src, path=PATH):
    """Suma las plantillas de otro .json (las de mismo nombre e item se reemplazan). Devuelve cuantas trajo."""
    new = load(src)
    keys = {(p["name"].lower(), p["item_id"]) for p in new}
    lst = [x for x in load(path) if (x["name"].lower(), x["item_id"]) not in keys] + new
    save(lst, path)
    return len(new)
