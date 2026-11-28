# -*- coding: utf-8 -*-
"""Conversiones de .SData (sin ventana; las usan el editor, el convertidor y la linea de comandos).

  decrypt(raw)                    -> datos planos (si no estaba cifrado, igual)
  encrypt(raw, like=None)         -> cifrado SEED (con la cabecera de 'like' si se da)
  to_csv(doc, carpeta)            -> un CSV por tabla: <nombre>.csv o <nombre>_<tabla>.csv
  apply_csv(doc, i, filas)        -> carga filas de CSV en la tabla i (devuelve cambios y errores)
  from_csv(raw, nombre, carpeta)  -> SData nuevo armado con el original + sus CSV
CSV: UTF-8 con BOM (Excel lo abre bien), coma como separador, primera fila = nombres de columna.
"""
import os
import csv

from . import seed
from .formats import SDataDoc
from .schema import get, set_value, show
from .sql import generate as sql_generate, supported as sql_supported


def decrypt(raw):
    return seed.decode(raw)[0]


def encrypt(raw, like=None):
    if seed.is_encrypted(raw):
        return raw
    if like is None or not seed.is_encrypted(like):
        like = seed.SIGNATURE + bytes(seed.HEADER_SIZE - len(seed.SIGNATURE))
    return seed.encode_like(like, raw)


def header(t):
    return list(t.virt) + [c[0] for c in t.cols]


def row_values(t, meta, row):
    return [meta.get(v, "") for v in t.virt] + [show(get(row, c[1])) for c in t.cols]


def csv_name(doc, t):
    base = os.path.splitext(doc.name)[0]
    return "%s.csv" % base if len(doc.tables) == 1 else "%s_%s.csv" % (base, t.title)


def write_csv(path, t):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh)
        wr.writerow(header(t))
        for meta, row in t.rows:
            wr.writerow(row_values(t, meta, row))


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.reader(fh))


def to_csv(doc, folder):
    """Escribe un CSV por tabla. Devuelve las rutas."""
    os.makedirs(folder, exist_ok=True)
    out = []
    for t in doc.tables:
        p = os.path.join(folder, csv_name(doc, t))
        write_csv(p, t)
        out.append(p)
    return out


def apply_csv(doc, i, data, mark=None):
    """Carga data (lista de filas del CSV, la primera es el encabezado) en la tabla i.
    Si la tabla admite agregar/borrar filas, se ajusta a la cantidad del CSV.
    mark(fila) se llama con cada fila cambiada. Devuelve (cambios, errores)."""
    t = doc.tables[i]
    if not data:
        return 0, []
    head, body = data[0], data[1:]
    idx = {lab: n for n, lab in enumerate(head)}
    missing = [c[0] for c in t.cols if c[0] not in idx]
    if missing:
        raise ValueError("faltan columnas: " + ", ".join(missing[:8]))
    if len(body) != len(t.rows):
        if not t.growable:
            raise ValueError("la tabla tiene %d filas fijas y el CSV trae %d" % (len(t.rows), len(body)))
        while len(t.rows) < len(body):                  # filas nuevas: copia de la ultima
            new = doc.duplicate(t, len(t.rows) - 1)
            t = doc.tables[i]
            if mark:
                mark(new)
        if len(t.rows) > len(body):
            doc.delete(t, t.rows[len(body):])
            t = doc.tables[i]
    errors, changed = [], 0
    for n, rec in enumerate(body):
        meta, row = t.rows[n]
        for lab, path, typ in t.cols:
            val = rec[idx[lab]] if idx[lab] < len(rec) else ""
            if val == show(get(row, path)):
                continue
            try:
                set_value(row, path, typ, val)
                changed += 1
                if mark:
                    mark(row)
            except ValueError as e:
                errors.append("fila %d %s: %s" % (n + 2, lab, e))
    return changed, errors


def from_csv(raw, name, folder, enc="cp1252"):
    """Arma el SData nuevo: lee el original (raw) y le aplica sus CSV de 'folder'.
    Devuelve (bytes, cambios, errores, csv_usados)."""
    doc = SDataDoc(name, raw, enc)
    changed, errors, used = 0, [], []
    for i, t in enumerate(list(doc.tables)):
        p = os.path.join(folder, csv_name(doc, doc.tables[i]))
        if not os.path.exists(p):
            continue
        c, e = apply_csv(doc, i, read_csv(p))
        changed += c
        errors += ["%s: %s" % (os.path.basename(p), x) for x in e]
        used.append(p)
    if not used:
        raise FileNotFoundError("no hay CSV para %s en %s" % (name, folder))
    return doc.to_bytes(), changed, errors, used


def to_sql(doc, mode="upsert"):
    if not sql_supported(doc.kind):
        raise ValueError("sin SQL para %s" % doc.kind)
    return sql_generate(doc, None, mode)
