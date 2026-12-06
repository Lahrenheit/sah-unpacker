# -*- coding: utf-8 -*-
"""Traducir el cliente: todos los textos de los SData (nombres, descripciones, mensajes de misiones...) a una
planilla CSV con un renglon por texto distinto, y de vuelta.

CSV (UTF-8, se abre en Excel): original ; traduccion ; veces ; archivos
Al importar, cada texto que hoy sea igual a "original" pasa a "traduccion" (en todos los SData donde aparezca).
Se controla que la traduccion entre en la codificacion del archivo (cp1252 por defecto: tildes y ene si; letras
de otros alfabetos no) y los SData se guardan cifrados igual que antes.
"""
import csv
import re

from .clientcheck import sdata_files
from .imaging import read_entry
from .i18n import tr
from .sdata.rowkeys import key_text, row_key

COLS = ("original", "traduccion", "veces", "archivos", "aviso")
HANGUL = re.compile(r"[ᄀ-ᇿ㄰-㆏가-힯]")
CJK = re.compile(r"[぀-ヿ一-鿿]")
EN_WORDS = {"the", "of", "and", "you", "your", "to", "is", "with", "for", "this", "that", "please", "kill", "bring",
            "go", "find", "will", "are", "have", "from", "my", "me", "it", "be", "can", "not"}
ES_HINT = re.compile(r"[áéíóúñ¿¡ãõç]|\b(el|la|los|las|de|del|que|para|con|una|por|tu|tus|mis|es|está)\b", re.I)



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


def _texts(v, path=""):
    if hasattr(v, "raw") and hasattr(v, "text"):
        yield path, v
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _texts(x, "%s.%s" % (path, k) if path else k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _texts(x, "%s[%d]" % (path, i))


def flag(text, lang="es"):
    if not text.strip():
        return ""
    if HANGUL.search(text):
        return "ko"
    if CJK.search(text):
        return "cjk"
    if lang in ("es", "pt"):
        words = set(re.findall(r"[a-z']+", text.lower()))
        if len(words & EN_WORDS) >= 2 and not ES_HINT.search(text):
            return "en"
    return ""


def entries(docs, lang="es", only_flagged=False):
    """[(archivo, pestana, clave, campo, original, aviso)] de todos los textos con algo escrito."""
    out = []
    for path, doc in docs:
        for t in doc.tables:
            for n, (meta, row) in enumerate(t.rows):
                k = None
                for field, tx in _texts(row):
                    s = tx.text
                    if not s.strip() or s.startswith("???"):
                        continue
                    if k is None:
                        k = key_text(row_key(doc.kind, t.title, meta, row, n))
                    f = flag(s, lang)
                    if only_flagged and not f:
                        continue
                    out.append((path, t.title, k, field, s, f))
    return out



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


def export_texts(sah, out_csv, enc="cp1252", server=None, only_flagged=False, lang="es"):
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
        names = {"ko": tr("trx_f_ko"), "cjk": tr("trx_f_cjk"), "en": tr("trx_f_en")}
        written = 0
        for s, (n, files) in sorted(seen.items(), key=lambda kv: (kv[1][1][0], kv[0].lower())):
            f = flag(s, lang)
            if only_flagged and not f:
                continue
            w.writerow([s, "", n, ", ".join(files), names.get(f, "")])
            written += 1
    print(tr("trx_out", written, out_csv))
    return written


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
    from .gui.svmap_editor import keep_version
    for p, data in out:
        keep_version(p, data)
        bak = p + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(p, bak)
        tmp = p + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, p)
    return len(out)
