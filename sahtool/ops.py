# -*- coding: utf-8 -*-
"""Operaciones: listar, extraer, anadir/reemplazar/eliminar, empaquetar, compactar, restaurar.

Como se edita (igual que los parches oficiales de Shaiya):
  * Anadir / Reemplazar: el archivo nuevo se agrega al FINAL del .saf y el .sah apunta a el.
  * Eliminar: se quita del indice; los datos quedan en el .saf hasta usar Compactar.
  * Antes del primer cambio se guarda data.sah.bak y el tamano original del .saf
    (data.sah.safsize). Restaurar copia el .bak y recorta el .saf.
  * Si el campo "extra" resulta ser un CRC32 se recalcula al escribir.
"""
import os
import shutil
from .i18n import tr
from .util import COPY_BUF, human, fs_to_raw
from .progress import Progress
from .archive import (Entry, Folder, Sah, saf_of, load_sah, save_sah, path_str,
                      select_items)


def _run_safe(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except SystemExit as e:
        if e.code not in (None, 0):
            print("ERROR:", e.code)
    except Exception as e:  # noqa
        from . import errlog
        errlog.exception("%s%r" % (getattr(fn, "__name__", "?"), tuple(str(a)[:80] for a in args)))
        print("ERROR: %s: %s" % (type(e).__name__, e))


def copy_range(fi, fo, size, pr, label):
    while size:
        c = fi.read(min(COPY_BUF, size))
        if not c:
            raise SystemExit(tr("e_filetrunc", label))
        fo.write(c)
        size -= len(c)
        pr.add(len(c), label)


def cmd_list(sah_path, filt=None):
    s = load_sah(sah_path)
    nf = 0
    tot = 0
    for e in s.root.walk_files():
        p = s.entry_path(e)
        if filt and filt.lower() not in p.lower():
            continue
        print("%12d  %10d  %s" % (e.offset, e.size, p))
        nf += 1
        tot += e.size
    print(tr("c_list_sum", nf, s.root.count()[1] + 1, human(tot)))


def extract_items(s, items, outdir):
    saf = s.saf
    end = os.path.getsize(saf)
    files = [it for it in items if it[0] == "f"]
    bad = [it for it in files if it[1].offset + it[1].size > end]
    files = [it for it in files if it not in bad]
    pr = Progress(sum(e.size for _, e, _ in files), len(files))
    os.makedirs(outdir, exist_ok=True)
    for kind, x, rel in items:
        if kind == "d":
            os.makedirs(os.path.join(outdir, *rel.split("/")), exist_ok=True)
    files.sort(key=lambda it: it[1].offset)          # lectura secuencial del .saf = mas rapido
    with open(saf, "rb") as f:
        for _, e, rel in files:
            dest = os.path.join(outdir, *rel.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            f.seek(e.offset)
            with open(dest, "wb") as o:
                copy_range(f, o, e.size, pr, rel)
            pr.file_done()
    pr.finish()
    if bad:
        print(tr("c_outside", len(bad)))
        print(tr("be_skipped", len(bad)))
    return len(files)


def cmd_unpack(sah_path, outdir):
    s = load_sah(sah_path)
    root = dict(type=1, obj=s.root, name=s.root.name, dir=b"")
    n = extract_items(s, select_items(root), outdir)
    print(tr("be_unpacked", n, outdir))


def cmd_extract_items(sah_path, items, outdir, s=None):
    s = s or load_sah(sah_path)
    n = extract_items(s, items, outdir)
    print(tr("be_extracted", n, outdir))


def backup_once(sah_path):
    """Antes del primer cambio: data.sah.bak + tamano original del .saf (data.sah.safsize).
    Si ya existen (de una sesion anterior) se conservan: siempre apuntan al original."""
    bak, szf = sah_path + ".bak", sah_path + ".safsize"
    if os.path.exists(bak) and os.path.exists(szf):
        return None
    shutil.copy2(sah_path, bak)
    with open(szf, "w") as fh:
        fh.write(str(os.path.getsize(saf_of(sah_path))))
    print(tr("be_backup", bak))
    return bak


def has_backup(sah_path):
    return os.path.exists(sah_path + ".bak") and os.path.exists(sah_path + ".safsize")


def cmd_restore(sah_path):
    if not has_backup(sah_path):
        raise SystemExit(tr("e_nobak"))
    saf = saf_of(sah_path)
    with open(sah_path + ".safsize") as fh:
        size = int(fh.read().strip())
    shutil.copy2(sah_path + ".bak", sah_path)
    with open(saf, "r+b") as f:
        f.truncate(size)
    os.remove(sah_path + ".bak")
    os.remove(sah_path + ".safsize")
    print(tr("be_restored", sah_path))


def plan_add(s, target_parts, files=(), folder=None):
    """Que se va a anadir dentro de la carpeta interna target_parts (tupla de bytes, con la raiz).
    Devuelve (adds, conflictos)."""
    adds = []
    for p in files:
        adds.append(dict(kind="f", parts=tuple(target_parts), name=fs_to_raw(os.path.basename(p)), src=p))

    def add_dir(path, parent):
        nm = fs_to_raw(os.path.basename(os.path.normpath(path)))
        adds.append(dict(kind="d", parts=parent, name=nm, src=None))
        child = parent + (nm,)
        for e in sorted(os.scandir(path), key=lambda e: e.name.upper()):
            if e.is_dir():
                add_dir(e.path, child)
            else:
                adds.append(dict(kind="f", parts=child, name=fs_to_raw(e.name), src=e.path))
    if folder:
        add_dir(folder, tuple(target_parts))
    conflicts = []
    for a in adds:
        if a["kind"] == "f":
            f = s.folder_by_parts(a["parts"])
            if f is not None and f.find_file(a["name"]) is not None:
                conflicts.append(a)
    return adds, conflicts


def modify_sah(sah_path, remove=(), adds=(), backup=True, in_place=False):
    """remove = [('f'|'d', parts_de_la_carpeta, nombre)]; adds = lista de plan_add.
    Los datos nuevos se agregan al final del .saf; el .sah se reescribe (formato estandar).
    backup=False no crea data.sah.bak (lo usa el updater de los jugadores).
    in_place=True: un archivo reemplazado que entra en el lugar del viejo se escribe ahi (menos espacio
    sobrante; lo usa el updater). Con Restaurar activo no se usa, porque pisaria el original."""
    s = load_sah(sah_path)
    saf = s.saf
    if backup:
        backup_once(sah_path)
    n_del = 0
    emptied = []
    for kind, parts, name in remove:
        f = s.folder_by_parts(parts)
        if f is None:
            continue
        if kind == "f":
            e = f.find_file(name)
            if e is not None:
                f.files.remove(e)
                n_del += 1
                emptied.append(f)
        else:
            sub = f.find_folder(name)
            if sub is not None:
                n_del += sub.count()[0]
                f.folders.remove(sub)
    for f in emptied:                        # carpetas que quedaron vacias por un borrado
        while f is not None and f.parent is not None and not f.files and not f.folders:
            f.parent.folders.remove(f)
            f = f.parent
    files = [a for a in adds if a["kind"] == "f"]
    pr = Progress(sum(os.path.getsize(a["src"]) for a in files), len(files))
    n_new = n_rep = 0
    with open(saf, "r+b") as out:
        out.seek(0, 2)
        for a in adds:
            f = s.folder_by_parts(a["parts"], create=True)
            if f is None:            # destino fuera de la raiz: no deberia pasar
                continue
            if a["kind"] == "d":
                f.sub(a["name"])
                continue
            label = path_str(a["parts"] + (a["name"],))
            old = f.find_file(a["name"])
            if in_place and not backup and old is not None and os.path.getsize(a["src"]) <= old.size:
                out.seek(old.offset)
            else:
                out.seek(0, 2)
            off = out.tell()
            with open(a["src"], "rb") as fi:
                while True:
                    c = fi.read(COPY_BUF)
                    if not c:
                        break
                    out.write(c)
                    pr.add(len(c), label)
            size = out.tell() - off
            e = f.find_file(a["name"])
            if e is None:
                f.files.append(Entry(a["name"], off, size, 0, f))
                n_new += 1
            else:
                e.offset, e.size = off, size
                n_rep += 1
            pr.file_done()
    pr.finish()
    save_sah(s)
    print(tr("be_modified", n_new, n_rep, n_del))


def cmd_add(sah_path, internal_dir, paths):
    s = load_sah(sah_path)
    parts = internal_parts(s, internal_dir)
    adds = []
    for p in paths:
        if os.path.isdir(p):
            adds += plan_add(s, parts, folder=p)[0]
        else:
            adds += plan_add(s, parts, files=[p])[0]
    modify_sah(sah_path, (), adds)


def internal_parts(s, internal_dir):
    """'item' o 'data\\item' -> (b'', b'item'). 'data\\' al principio se ignora si la raiz no tiene
    una carpeta data (convencion vieja de esta herramienta)."""
    parts = [fs_to_raw(p) for p in internal_dir.replace("/", "\\").strip("\\").split("\\") if p]
    if parts and parts[0].lower() == b"data" and s.root.find_folder(b"data") is None:
        parts = parts[1:]
    return (b"",) + tuple(parts)


def _pack_tree(src):
    """Carpeta en disco -> arbol Folder con la ruta real en cada Entry (en .offset temporal)."""
    root = Folder(b"")                    # formato estandar: raiz sin nombre
    order = []

    def walk(path, f):
        ents = sorted(os.scandir(path), key=lambda e: e.name.upper())
        for e in ents:
            if e.is_file():
                order.append((f, fs_to_raw(e.name), e.path))
        for e in ents:
            if e.is_dir():
                walk(e.path, f.sub(fs_to_raw(e.name)))
    walk(src, root)
    return root, order


def cmd_fixformat(sah_path):
    """Pasa el .sah al formato estandar (raiz sin nombre, version 0). Solo reescribe el .sah:
    los offsets no cambian, el .saf no se toca. Deja copia en data.sah.fmtbak."""
    s = load_sah(sah_path)
    if not report_format(s):
        return False
    bak = sah_path + ".fmtbak"
    if not os.path.exists(bak):
        shutil.copy2(sah_path, bak)
        print(tr("be_backup", bak))
    s.cn = False                                     # cliente CN: queda descifrado (como CN_Client_Decryptor)
    save_sah(s)
    if os.path.exists(sah_path + ".bak"):            # el .bak de los parches tambien
        b = load_sah(sah_path + ".bak")
        if b.format_issues():
            b.cn = False
            save_sah(b, sah_path + ".bak")
    print(tr("fmt_fixed", sah_path))
    return True


def cmd_pack(src, out_sah):
    src = os.path.abspath(src)
    if not os.path.isdir(src):
        raise SystemExit(tr("e_nofolder", src))
    inner = [e for e in os.listdir(src) if e.lower() == "data" and os.path.isdir(os.path.join(src, e))]
    if os.path.basename(src).lower() != "data" and inner and len(os.listdir(src)) == 1:
        src = os.path.join(src, inner[0])            # eligieron la carpeta que contiene data\
    root, order = _pack_tree(src)
    out_saf = os.path.splitext(out_sah)[0] + ".saf"
    os.makedirs(os.path.dirname(os.path.abspath(out_sah)) or ".", exist_ok=True)
    pr = Progress(sum(os.path.getsize(p) for _, _, p in order), len(order))
    with open(out_saf + ".tmp", "wb") as o:
        for f, name, p in order:
            off = o.tell()
            label = path_str(f.parts() + (name,))
            with open(p, "rb") as fi:
                while True:
                    c = fi.read(COPY_BUF)
                    if not c:
                        break
                    o.write(c)
                    pr.add(len(c), label)
            f.files.append(Entry(name, off, o.tell() - off, 0, f))
            pr.file_done()
    os.replace(out_saf + ".tmp", out_saf)
    s = Sah(out_sah, 0, root)
    save_sah(s)
    pr.finish()
    nf, nd = root.count()
    print(tr("be_created", out_sah, nf, nd + 1, human(os.path.getsize(out_saf))))


def cmd_compact(sah_path, out_sah):
    """Reescribe el .sah/.saf solo con lo que esta en el indice (sin restos de parches/eliminados)."""
    if os.path.abspath(out_sah).lower() == os.path.abspath(sah_path).lower():
        raise SystemExit(tr("cmp_same"))
    s = load_sah(sah_path)
    saf = s.saf
    out_saf = os.path.splitext(out_sah)[0] + ".saf"
    if os.path.abspath(out_saf).lower() == os.path.abspath(saf).lower():
        raise SystemExit(tr("cmp_same"))
    os.makedirs(os.path.dirname(os.path.abspath(out_sah)) or ".", exist_ok=True)
    files = list(s.root.walk_files())
    end = os.path.getsize(saf)
    bad = [e for e in files if e.offset + e.size > end]
    if bad:
        raise SystemExit(tr("e_range", s.entry_path(bad[0])))
    pr = Progress(sum(e.size for e in files), len(files))
    with open(saf, "rb") as fi, open(out_saf + ".tmp", "wb") as o:
        for e in files:
            off = o.tell()
            fi.seek(e.offset)
            copy_range(fi, o, e.size, pr, s.entry_path(e))
            e.offset = off
            pr.file_done()
    os.replace(out_saf + ".tmp", out_saf)
    save_sah(s, out_sah)
    pr.finish()
    print(tr("be_compacted", out_sah, human(os.path.getsize(out_saf)), human(end)))


def waste_bytes(s):
    """Espacio del .saf que no usa ningun archivo del indice (restos de parches y eliminados)."""
    used = sum(e.size for e in s.root.walk_files())
    return max(0, os.path.getsize(s.saf) - used)


def _finish_swap(sah_path, saf):
    """Termina (o deshace) un compactado en el lugar que se corto a la mitad. Ver compact_in_place."""
    prev_sah, prev_saf = sah_path + ".prev", saf + ".prev"
    tmp_sah, tmp_saf = sah_path + ".ctmp", saf + ".ctmp"
    if not (os.path.exists(prev_sah) or os.path.exists(prev_saf)):
        for t in (tmp_sah, tmp_saf):           # nunca se llego a cambiar nada: basura
            if os.path.exists(t):
                os.remove(t)
        return
    if os.path.exists(tmp_sah) and os.path.exists(tmp_saf):
        # se corto en medio del cambio de nombres y los nuevos estan completos: terminarlo
        for t, real in ((tmp_saf, saf), (tmp_sah, sah_path)):
            if os.path.exists(real) and not os.path.exists(real + ".prev"):
                os.replace(real, real + ".prev")
            os.replace(t, real)
    elif not (os.path.exists(sah_path) and os.path.exists(saf)):
        for prev, real in ((prev_sah, sah_path), (prev_saf, saf)):   # volver a los anteriores
            if os.path.exists(prev):
                os.replace(prev, real)
        for t in (tmp_sah, tmp_saf):
            if os.path.exists(t):
                os.remove(t)
        return
    for p in (prev_sah, prev_saf):
        if os.path.exists(p):
            os.remove(p)


def compact_in_place(sah_path, min_waste=0):
    """Compacta data.sah/data.saf en el mismo lugar. Escribe data.saf.ctmp y data.sah.ctmp completos,
    despues cambia los nombres (los viejos pasan a .prev un instante) y borra los viejos. Si se corta
    en el medio, la proxima vez _finish_swap lo termina o lo deshace. Hace falta espacio libre para un
    .saf nuevo. Devuelve los bytes liberados (0 si no hizo falta o no habia espacio)."""
    s = load_sah(sah_path)
    saf = s.saf
    _finish_swap(sah_path, saf)
    waste = waste_bytes(s)
    if waste <= 0 or waste < min_waste:
        print(tr("cmp_nothing", human(waste)))
        return 0
    files = sorted(s.root.walk_files(), key=lambda e: e.offset)        # lectura secuencial
    need = sum(e.size for e in files)
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(saf))).free
    if free < need + (64 << 20):
        print(tr("cmp_nospace", human(need), human(free)))
        return 0
    end = os.path.getsize(saf)
    bad = [e for e in files if e.offset + e.size > end]
    if bad:
        raise SystemExit(tr("e_range", s.entry_path(bad[0])))
    tmp_saf, tmp_sah = saf + ".ctmp", sah_path + ".ctmp"
    pr = Progress(need, len(files))
    try:
        with open(saf, "rb") as fi, open(tmp_saf, "wb") as o:
            for e in files:
                off = o.tell()
                fi.seek(e.offset)
                copy_range(fi, o, e.size, pr, tr("cmp_label", s.entry_path(e)))
                e.offset = off
                pr.file_done()
            o.flush()
            os.fsync(o.fileno())
        save_sah(s, tmp_sah)
    except BaseException:
        for t in (tmp_saf, tmp_sah):
            if os.path.exists(t):
                os.remove(t)
        raise
    os.replace(saf, saf + ".prev")
    os.replace(sah_path, sah_path + ".prev")
    os.replace(tmp_saf, saf)
    os.replace(tmp_sah, sah_path)
    os.remove(saf + ".prev")
    os.remove(sah_path + ".prev")
    for p in (sah_path + ".bak", sah_path + ".safsize"):   # Restaurar ya no seria valido
        if os.path.exists(p):
            os.remove(p)
    pr.finish()
    print(tr("be_compacted_inplace", human(waste), human(os.path.getsize(saf))))
    return waste


def report_format(s):
    issues = s.format_issues()
    if not issues:
        print(tr("fmt_ok"))
    for key, val in issues:
        print(tr(key, val))
    return issues


def cmd_check(sah_path):
    s = load_sah(sah_path)
    report_format(s)
    end = os.path.getsize(s.saf)
    bad = sum(1 for e in s.root.walk_files() if e.offset + e.size > end)
    if bad:
        print(tr("c_outside", bad))
