# -*- coding: utf-8 -*-
"""Notas del parche automaticas y revision antes de publicar.

notes(): a partir de lo que cambio (data.sah contra data.sah.bak, o una carpeta data\\ contra el data.sah
abierto) arma el texto de novedades: items, NPC, misiones, monstruos y sets nuevos o cambiados (con los valores
viejo -> nuevo) y un resumen de los otros archivos por carpeta.

precheck(): lo grave antes de crear el parche: SData del servidor (sin cifrar) metido en el cliente, IDs
repetidos dentro de un SData, y archivos del parche que nombran texturas / mallas que no estan."""
import os

from .i18n import tr
from .sdata.rowkeys import index, key_label, row_name
from .sdata.schema import show

SKIP = {"Icon", "Model", "Quality", "Server", "Grade", "Drop", "ModelId", "Ai", "Day", "Size"}
LABEL = {"Item": "pn_item", "Monster": "pn_mob", "SetItem": "pn_set", "Skill": "pn_skill", "NpcSkill": "pn_skill",
         "Cash": "pn_cash"}
MAX_ROWS = 60
REF_EXT = {"mon", "itm", "mlt", "mlx", "alt", "smod", "vani", "wld", "eft", "dg", "3de", "mani", "seff"}


def _kind_label(kind, title):
    if kind == "NpcQuest":
        return "pn_quest" if title == "Quests" else "pn_npc"
    return LABEL.get(kind, "pn_row")


def _flat(v, pre=""):
    if hasattr(v, "raw") and hasattr(v, "text"):
        yield pre, v.text
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _flat(x, "%s.%s" % (pre, k) if pre else k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _flat(x, "%s[%d]" % (pre, i))
    else:
        yield pre, v


def _changes(old, new):
    a, b = dict(_flat(old)), dict(_flat(new))
    out = []
    for k, v in b.items():
        if k.split(".")[0].split("[")[0] in SKIP:
            continue
        if a.get(k) != v:
            out.append((k, a.get(k), v))
    return out


def doc_notes(old, new):
    """Lineas para un SData (old puede ser None: todo es nuevo)."""
    lines = []
    ni = index(new)
    oi = index(old) if old is not None else {}
    added = [k for k in ni if k not in oi]
    removed = [k for k in oi if k not in ni]
    changed = [k for k in ni if k in oi and _changes(oi[k][3], ni[k][3])]
    if old is None and len(added) > MAX_ROWS:              # archivo nuevo entero
        return [tr("pn_new_file", new.name, len(ni))]
    if old is not None and len(added) > MAX_ROWS * 4:      # el archivo es otro (otro episodio, otro orden)
        return [tr("pn_replaced", new.name, len(ni))]
    for k in added[:MAX_ROWS]:
        title, _n, _m, row = ni[k]
        nm = row_name(row)
        if not nm or nm.startswith("?"):
            continue
        lvl = row.get("MinLevel") or row.get("Level")
        lines.append("+ " + tr(_kind_label(new.kind, title)) + ": " + nm + ((" (Nv %s)" % lvl) if lvl else ""))
    for k in changed[:MAX_ROWS]:
        title, _n, _m, row = ni[k]
        ch = _changes(oi[k][3], row)
        nm = row_name(row) or "%s #%s" % (title, k[-1])
        if any(c[0] in ("Name", "MobName") for c in ch):
            old_nm = row_name(oi[k][3])
            ch = [c for c in ch if c[0] not in ("Name", "MobName")]
            nm = "%s → %s" % (old_nm, nm)
        txt = ", ".join("%s %s → %s" % (f, show(a) if a is not None else "-", show(b)) for f, a, b in ch[:4])
        if len(ch) > 4:
            txt += tr("pn_more", len(ch) - 4)
        lines.append("* " + tr(_kind_label(new.kind, title)) + ": " + nm + ((": " + txt) if txt else ""))
    for k in removed[:MAX_ROWS]:
        title, _n, _m, row = oi[k]
        nm = row_name(row)
        if nm and not nm.startswith("?"):
            lines.append("- " + tr(_kind_label(old.kind, title)) + ": " + nm)
    extra = max(0, len(added) - MAX_ROWS) + max(0, len(changed) - MAX_ROWS) + max(0, len(removed) - MAX_ROWS)
    if extra:
        lines.append(tr("pn_and_more", extra))
    return lines


FOLDERS = {"world": "pn_f_maps", "interface": "pn_f_ui", "effect": "pn_f_fx", "monster": "pn_f_mobs",
           "character": "pn_f_chars", "item": "pn_f_items", "npc": "pn_f_npc", "sound": "pn_f_sound",
           "music": "pn_f_music", "entity": "pn_f_world", "cursor": "pn_f_ui", "font": "pn_f_ui"}


def notes(files, old_reader, new_reader, deleted=(), old_exists=None):
    """files = [ruta "item\\Item.SData"]; old_reader(ruta) / new_reader(ruta) -> bytes o None.
    Devuelve el texto de novedades."""
    from .sdata.formats import SDataDoc
    out, groups = [], {}
    for p in sorted(files, key=lambda x: x.lower()):
        name = p.replace("/", "\\").rsplit("\\", 1)[-1]
        if name.lower().endswith(".sdata"):
            try:
                new = SDataDoc(name, new_reader(p))
                ob = old_reader(p)
                old = SDataDoc(name, ob) if ob else None
                lines = doc_notes(old, new)
            except Exception:  # noqa  (formato raro: va al resumen)
                lines = None
            if lines is not None:
                if lines:
                    out.append("[%s]" % name)
                    out += lines
                    out.append("")
                continue
        top = p.replace("/", "\\").strip("\\").split("\\")[0].lower()
        g = groups.setdefault(FOLDERS.get(top, "pn_f_other"), [0, 0])
        had = old_exists(p) if old_exists is not None else old_reader(p) is not None
        g[1 if had else 0] += 1
    if groups:
        out.append(tr("pn_files"))
        for key, (n_new, n_chg) in sorted(groups.items(), key=lambda kv: tr(kv[0])):
            out.append("  " + tr(key) + ": " + tr("pn_counts", n_new, n_chg))
    if deleted:
        out.append("  " + tr("pn_deleted", len(deleted)))
    return "\n".join(out).strip()


# ------------------------------------------------------------ desde el data.sah editado (contra el .bak)
def from_backup(sah_path):
    """(texto, archivos, cur, old) comparando data.sah con data.sah.bak (mismo .saf)."""
    from .archive import load_sah, path_str
    from .imaging import read_entry
    from .patch import changes_since_backup
    cur, changed, deleted = changes_since_backup(sah_path)
    old = load_sah(sah_path + ".bak")
    old.path = cur.path                                   # el .bak usa el mismo .saf
    oi = {path_str(e.parent.parts()[1:] + (e.name,)).upper(): e for e in old.root.walk_files()}
    ci = {path_str(e.parent.parts()[1:] + (e.name,)): e for e in changed}

    def rd_old(p):
        e = oi.get(p.upper())
        return read_entry(old, e, 1 << 30) if e is not None else None
    files = list(ci)
    text = notes(files, rd_old, lambda p: read_entry(cur, ci[p], 1 << 30), deleted, lambda p: p.upper() in oi)
    return text, files, cur, ci


def from_folder(data_dir, sah=None):
    """Una carpeta data\\ (como el data.sah) contra el data.sah abierto (sah, puede ser None)."""
    from .imaging import read_entry
    files = []
    for base, _dirs, names in os.walk(data_dir):
        for n in names:
            files.append(os.path.relpath(os.path.join(base, n), data_dir).replace("/", "\\"))
    idx = {}
    if sah is not None:
        from .archive import path_str
        idx = {path_str(e.parent.parts()[1:] + (e.name,)).upper(): e for e in sah.root.walk_files()}

    def rd_old(p):
        e = idx.get(p.upper())
        return read_entry(sah, e, 1 << 30) if e is not None else None

    def rd_new(p):
        with open(os.path.join(data_dir, p), "rb") as fh:
            return fh.read()
    return notes(files, rd_old, rd_new, (), lambda p: p.upper() in idx), files


# ------------------------------------------------------------ revision antes de crear el parche
def precheck(items, all_names):
    """items = [(ruta, bytes)] que van en el parche; all_names = nombres (en minusculas, sin carpeta) de todo lo que
    va a tener el cliente. Devuelve [(grave?, ruta, problema)]."""
    from .clientcheck import scan_refs
    from .sdata.formats import SDataDoc
    out = []
    for p, data in items:
        low = p.lower()
        name = p.replace("/", "\\").rsplit("\\", 1)[-1]
        if low.endswith(".sdata"):
            from .sdata import seed
            plain_ok = name.lower() in ("guildhouse.sdata", "killstatus.sdata", "priesttalk.sdata")
            if not plain_ok and not seed.is_encrypted(data[:64]):
                out.append((True, p, tr("pc_plain")))
            try:
                doc = SDataDoc(name, data)
                seen = {}
                for k, (title, n, _m, row) in _dups(doc):
                    seen.setdefault(k, []).append((title, n, row_name(row)))
                for k, rows in seen.items():
                    if len(rows) > 1 and any(r[2] and not r[2].startswith("?") for r in rows):
                        out.append((True, p, tr("pc_dup", key_label(k), ", ".join("%s #%d %s" % r for r in rows[:4]))))
            except Exception as e:  # noqa
                out.append((True, p, tr("pc_bad", e)))
            continue
        ext = os.path.splitext(low)[1].lstrip(".")
        if ext not in REF_EXT:
            continue
        try:
            refs = scan_refs(data, ext)
        except Exception:  # noqa
            refs = []
        miss = sorted({r for r in refs if r.replace("/", "\\").rsplit("\\", 1)[-1].lower() not in all_names})
        if miss:
            out.append((False, p, tr("pc_missing", len(miss), ", ".join(miss[:5]))))
    return out


def _dups(doc):
    from .sdata.rowkeys import row_key
    for t in doc.tables:
        for n, (meta, row) in enumerate(t.rows):
            k = row_key(doc.kind, t.title, meta, row, n)
            if k[0] == "#":
                continue
            yield k, (t.title, n, meta, row)
