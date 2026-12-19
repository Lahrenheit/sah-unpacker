# -*- coding: utf-8 -*-
"""Traer filas de otro cliente sin pisar las tuyas.

conflicts(): con la clave de cada fila (ItemID, NPC, mision, skill...) dice que IDs usan los dos con otro
contenido (se pisan) y cuantas filas tuyas se perderian si se trae el archivo entero.
merge(): agrega a tu SData solo las filas del otro que no tenes (o que en el tuyo son un lugar vacio «???»)."""
from copy import deepcopy

from .sdata.rowkeys import index, key_label, row_name


def _named(row):
    nm = row_name(row)
    return bool(nm) and not nm.startswith("?")


def conflicts(mine, other):
    """(pisados [(clave, nombre_mio, nombre_otro)], perdidos [(clave, nombre)], nuevos [(clave, nombre)])."""
    a, b = index(mine), index(other)
    clash, lost, new = [], [], []
    for k, (_t, _n, _m, rb) in b.items():
        if k in a:
            ra = a[k][3]
            if _named(ra) and _named(rb) and row_name(ra) != row_name(rb):
                clash.append((key_label(k), row_name(ra), row_name(rb)))
            elif not _named(ra) and _named(rb):
                new.append((key_label(k), row_name(rb)))
        elif _named(rb):
            new.append((key_label(k), row_name(rb)))
    for k, (_t, _n, _m, ra) in a.items():
        if (k not in b or not _named(b[k][3])) and _named(ra):
            lost.append((key_label(k), row_name(ra)))
    return clash, lost, new


def merge(mine, other):
    """Agrega a mine (se cambia) las filas con nombre de other que mine no tiene. Devuelve (agregadas, saltadas)."""
    if mine.kind != other.kind:
        raise ValueError("%s / %s" % (mine.kind, other.kind))
    a, b = index(mine), index(other)
    added, skipped = [], []
    for k, (title, _n, _m, rb) in b.items():
        if not _named(rb):
            continue
        if k in a:
            ra = a[k][3]
            if _named(ra):
                continue                                  # ya esta (igual o distinto): no se pisa
            if set(ra) == set(rb):                        # lugar vacio en el tuyo: se completa
                ra.clear()
                ra.update(deepcopy(rb))
                added.append((key_label(k), row_name(rb)))
            else:
                skipped.append((key_label(k), row_name(rb)))
            continue
        lst = _list_for(mine, title, rb)
        if lst is None or (lst and set(lst[0]) != set(rb)):
            skipped.append((key_label(k), row_name(rb)))
            continue
        lst.append(deepcopy(rb))
        added.append((key_label(k), row_name(rb)))
    if added:
        mine.rebuild_tables()
    return added, skipped


def _list_for(doc, title, row):
    for t in doc.tables:
        if t.title != title:
            continue
        for meta, r in t.rows:
            lst = meta.get("list") if meta else None
            if lst is None:
                continue
            if doc.kind == "Item" and r.get("ItemType") != row.get("ItemType"):
                continue
            return lst
    return None
