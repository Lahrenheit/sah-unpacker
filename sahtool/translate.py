# -*- coding: utf-8 -*-
"""Traducir el cliente: todos los textos de los SData (nombres, descripciones, mensajes de misiones...) a una
planilla CSV con un renglon por texto distinto, y de vuelta.

CSV (UTF-8, se abre en Excel): original ; traduccion ; veces ; archivos
Al importar, cada texto que hoy sea igual a "original" pasa a "traduccion" (en todos los SData donde aparezca).
Se controla que la traduccion entre en la codificacion del archivo (cp1252 por defecto: tildes y ene si; letras
de otros alfabetos no) y los SData se guardan cifrados igual que antes.
"""
import csv

from .clientcheck import sdata_files
from .imaging import read_entry
from .i18n import tr

COLS = ("original", "traduccion", "veces", "archivos")


def iter_texts(node):
    """Todos los textos (objetos Text) dentro de un documento."""
    if hasattr(node, "raw") and hasattr(node, "set"):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from iter_texts(v)
    elif isinstance(node, list):
        for v in node:
            yield from iter_texts(v)


def _docs(sah, enc):
    from .sdata.formats import SDataDoc
    for p, e in sdata_files(sah):
        try:
            yield p, e, SDataDoc(p.rsplit("\\", 1)[-1], read_entry(sah, e, 1 << 30), enc)
        except Exception:  # noqa
            continue


SERVER_TAG = " (servidor)"


def server_docs(folder, enc="cp1252"):
    """SData del servidor (PSM_Client\\Bin\\Data, sin cifrar): [(ruta, SDataDoc)] de los que tienen textos."""
    import glob
    import os
    from .sdata.formats import SDataDoc
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.SData")) + glob.glob(os.path.join(folder, "*.sdata"))):
        if any(p == q for q, _d in out):
            continue
        try:
            with open(p, "rb") as fh:
                doc = SDataDoc(os.path.basename(p), fh.read(), enc)
        except Exception:  # noqa
            continue
        if any(t.text.strip() for t in iter_texts(doc.root)):
            out.append((p, doc))
    return out


def export_texts(sah, out_csv, enc="cp1252", server=None):
    """server = carpeta de SData del servidor (o None): sus textos van a la misma planilla; los que son iguales
    a los del cliente quedan en un solo renglon (una traduccion para los dos)."""
    import os
    seen = {}
    docs = []
    if sah is not None:
        docs += [(p.rsplit("\\", 1)[-1], doc) for p, e, doc in _docs(sah, enc)]
    if server:
        docs += [(os.path.basename(p) + SERVER_TAG, doc) for p, doc in server_docs(server, enc)]
    for name, doc in docs:
        for t in iter_texts(doc.root):
            s = t.text
            if not s.strip():
                continue
            n, files = seen.get(s, (0, []))
            if name not in files:
                files.append(name)
            seen[s] = (n + 1, files)
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(COLS)
        for s, (n, files) in sorted(seen.items(), key=lambda kv: (kv[1][1][0], kv[0].lower())):
            w.writerow([s, "", n, ", ".join(files)])
    print(tr("trx_out", len(seen), out_csv))
    return len(seen)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        delim = ";" if sample.count(";") >= sample.count(",") else ","
        rows = list(csv.reader(fh, delimiter=delim))
    if not rows:
        return {}
    head = [h.strip().lower() for h in rows[0]]
    io = head.index("original") if "original" in head else 0
    it = next((head.index(h) for h in ("traduccion", "traducción", "translation", "tradução", "traducao")
               if h in head), 1)
    out = {}
    for r in rows[1:]:
        if len(r) > max(io, it) and r[it].strip() and r[it] != r[io]:
            out[r[io]] = r[it]
    return out


def import_texts(sah, csv_path, enc="cp1252"):
    """Devuelve ([(entry, bytes_nuevos)], cambios, [problemas])."""
    trans = read_csv(csv_path)
    out, changed, problems = [], 0, []
    if not trans:
        return out, 0, [tr("trx_empty")]
    for p, e, doc in _docs(sah, enc):
        n = 0
        for t in iter_texts(doc.root):
            new = trans.get(t.text)
            if new is None:
                continue
            try:
                new.encode(t.enc)
            except UnicodeEncodeError:
                problems.append(tr("trx_enc", new[:60], t.enc, p))
                continue
            t.set(new)
            n += 1
        if n:
            try:
                out.append((e, doc.to_bytes()))
                changed += n
            except Exception as ex:  # noqa
                problems.append("%s: %s" % (p, ex))
    return out, changed, problems


def import_texts_server(folder, csv_path, enc="cp1252"):
    """Como import_texts pero en los SData del servidor: devuelve ([(ruta, bytes_nuevos)], cambios, problemas).
    Quedan sin cifrar, igual que estaban."""
    trans = read_csv(csv_path)
    out, changed, problems = [], 0, []
    if not trans:
        return out, 0, [tr("trx_empty")]
    for p, doc in server_docs(folder, enc):
        n = 0
        for t in iter_texts(doc.root):
            new = trans.get(t.text)
            if new is None:
                continue
            try:
                new.encode(t.enc)
            except UnicodeEncodeError:
                problems.append(tr("trx_enc", new[:60], t.enc, p))
                continue
            t.set(new)
            n += 1
        if n:
            try:
                out.append((p, doc.to_bytes()))
                changed += n
            except Exception as ex:  # noqa
                problems.append("%s: %s" % (p, ex))
    return out, changed, problems


def write_server(out):
    """Escribe los SData del servidor; la primera vez guarda una copia .bak al lado."""
    import os
    import shutil
    for p, data in out:
        bak = p + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(p, bak)
        tmp = p + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, p)
    return len(out)
