# -*- coding: utf-8 -*-
"""SData (y las otras tablas del editor) <-> JSON, como los WriteJson / FromJson de Parsec.

El JSON tiene todo el archivo (tambien los datos que no son filas). Al importar se aplica sobre el original:
los textos que no cambiaron conservan sus bytes exactos, asi que exportar e importar sin tocar nada deja el
archivo identico. Los bloques binarios van como {"$hex": "..."}."""
import json

from .schema import Text, active, default, set_value, is_text

FORMAT = "sah-tool-sdata-json/1"


def to_obj(v):
    if isinstance(v, dict):
        return {k: to_obj(x) for k, x in v.items()}
    if isinstance(v, list):
        return [to_obj(x) for x in v]
    if isinstance(v, Text):
        return v.text
    if isinstance(v, (bytes, bytearray)):
        return {"$hex": bytes(v).hex()}
    return v


def export(doc):
    return {"format": FORMAT, "file": doc.name, "kind": doc.kind, "episode": doc.ep_name,
            "encrypted": bool(doc.encrypted), "data": to_obj(doc.root)}


def dumps(doc):
    return json.dumps(export(doc), ensure_ascii=False, indent=1)


def _struct(fields, cur, o, ep, path):
    out = {}
    for f in fields:
        if not active(f, ep):
            continue
        name, t = f[0], f[1]
        c = cur.get(name) if isinstance(cur, dict) else None
        if not isinstance(o, dict) or name not in o:
            if c is None:
                raise ValueError("%s%s: falta en el JSON" % (path, name))
            out[name] = c
            continue
        if isinstance(t, tuple) and t[0] == "cond":
            out[name] = _struct(t[2], c if c is not None else default(t[2], ep), o[name], ep, path + name + ".")
        else:
            out[name] = _value(t, c, o[name], ep, path + name)
    return out


def _value(t, c, o, ep, path):
    if isinstance(t, list):
        return _struct(t, c if c is not None else default(t, ep), o, ep, path + ".")
    if is_text(t):
        if isinstance(c, Text):
            n = c.copy()
        else:
            n = default([("v", t, None, None)], ep)["v"]
        n.set("" if o is None else str(o))
        return n
    if isinstance(t, str):
        probe = {"v": 0}
        try:
            set_value(probe, ("v",), t, repr(float(o)) if t == "f32" else str(int(o) if isinstance(o, bool) else o))
        except ValueError as e:
            raise ValueError("%s: %s" % (path, e))
        return probe["v"]
    if t[0] in ("raw", "rest"):
        if not isinstance(o, dict) or "$hex" not in o:
            raise ValueError("%s: se esperaba {\"$hex\": ...}" % path)
        b = bytes.fromhex(o["$hex"])
        if t[0] == "raw" and len(b) != t[1]:
            raise ValueError("%s: tiene que tener %d bytes" % (path, t[1]))
        return b
    _kind, count, sub = t
    if not isinstance(o, list):
        raise ValueError("%s: se esperaba una lista" % path)
    n = count(ep) if callable(count) else count
    if n is not None and len(o) != n:
        raise ValueError("%s: la lista tiene que tener %d elementos (tiene %d)" % (path, n, len(o)))
    c = c if isinstance(c, list) else []
    return [_value(sub, c[i] if i < len(c) else None, x, ep, "%s[%d]" % (path, i)) for i, x in enumerate(o)]


def apply(doc, obj):
    """Aplica un JSON exportado sobre doc (mismo tipo y episodio). Devuelve el root nuevo (no lo asigna)."""
    if not isinstance(obj, dict) or "data" not in obj:
        raise ValueError("No es un JSON exportado por el SAH Tool (falta \"data\").")
    if obj.get("kind") and obj["kind"] != doc.kind:
        raise ValueError("El JSON es de %s y el archivo es %s." % (obj["kind"], doc.kind))
    if obj.get("episode") is not None and obj["episode"] != doc.ep_name:
        raise ValueError("El JSON es %s y el archivo %s: pasá primero el archivo a %s (Convertir episodio)."
                         % (obj["episode"], doc.ep_name, obj["episode"]))
    return _struct(doc.fields, doc.root, obj["data"], doc.ep, "")


def loads_into(doc, text):
    root = apply(doc, json.loads(text))
    doc.root = root
    doc.rebuild_tables()
    return doc
