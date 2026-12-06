# -*- coding: utf-8 -*-
"""Clave estable de una fila de SData (no cambia si se agregan filas antes): ItemID, NpcTypeId, Id de mision,
SkillId + nivel, codigo de producto... Si el archivo no tiene una, el numero de fila (Monster: MobID = fila)."""
from .schema import show


def row_key(kind, title, meta, row, idx):
    try:
        if kind == "Item" and "ItemType" in row:
            return ("I", int(row["ItemType"]), int(row["ItemTypeId"]))
        if kind == "NpcQuest":
            if title == "Quests" and "Id" in row:
                return ("Q", int(row["Id"]))
            if "NpcTypeId" in row:
                return ("N", title, int(row["NpcTypeId"]))
        if kind in ("Skill", "NpcSkill") and meta and "SkillId" in meta:
            return ("S", int(meta["SkillId"]), int(row.get("SkillLevel", 0)))
        if kind == "Cash" and "ProductCode" in row:
            return ("C", show(row["ProductCode"]).strip())
        if kind == "SetItem" and "Index" in row:
            return ("T", int(row["Index"]))
    except (TypeError, ValueError, KeyError):
        pass
    return ("#", title, idx)


def key_text(k):
    """Clave para guardar en un .json."""
    return "|".join(str(x) for x in k)


def row_name(row):
    for c in ("Name", "MobName", "ProductName", "SkillName"):
        if c in row:
            return show(row[c]).strip()
    return ""


def index(doc):
    """{clave: (titulo, fila, meta, row)} de todas las tablas."""
    out = {}
    for t in doc.tables:
        for n, (meta, row) in enumerate(t.rows):
            out[row_key(doc.kind, t.title, meta, row, n)] = (t.title, n, meta, row)
    return out


def key_label(k):
    """Para mostrar: ItemID 1255, NPC 1/44, Mision 12, Skill 3 Nv 2..."""
    if k[0] == "I":
        return "ItemID %d" % (k[1] * 1000 + k[2])
    if k[0] == "N":
        return "%s %d" % (k[1], k[2])
    if k[0] == "Q":
        return "Quest %d" % k[1]
    if k[0] == "S":
        return "Skill %d Lv %d" % (k[1], k[2])
    return str(k[-1])
