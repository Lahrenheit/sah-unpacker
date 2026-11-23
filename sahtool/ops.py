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
import zlib
from .i18n import tr
from .util import COPY_BUF, human, disp, fs_to_raw
from .progress import Progress
from .archive import (Entry, Folder, Sah, saf_of, load_sah, save_sah, crc_sample,
                      select_items)


def _run_safe(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except SystemExit as e:
        if e.code not in (None, 0):
            print("ERROR:", e.code)
    except Exception as e:  # noqa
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
    s = load_sah(sah_path, detect_crc=False)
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
    s = load_sah(sah_path, detect_crc=False)
    root = dict(type=1, obj=s.root, name=s.root.name, dir=b"")
    n = extract_items(s, select_items(root), outdir)
    print(tr("be_unpacked", n, outdir))


def cmd_extract_items(sah_path, items, outdir, s=None):
    s = s or load_sah(sah_path, detect_crc=False)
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


def modify_sah(sah_path, remove=(), adds=()):
    """remove = [('f'|'d', parts_de_la_carpeta, nombre)]; adds = lista de plan_add.
    Los datos nuevos se agregan al final del .saf; el .sah se reescribe."""
    s = load_sah(sah_path)
    saf = s.saf
    backup_once(sah_path)
    n_del = 0
    for kind, parts, name in remove:
        f = s.folder_by_parts(parts)
        if f is None:
            continue
        if kind == "f":
            e = f.find_file(name)
            if e is not None:
                f.files.remove(e)
                n_del += 1
        else:
            sub = f.find_folder(name)
            if sub is not None:
                n_del += sub.count()[0]
                f.folders.remove(sub)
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
            off = out.tell()
            crc = 0
            label = disp(b"\\".join(a["parts"] + (a["name"],)))
            with open(a["src"], "rb") as fi:
                while True:
                    c = fi.read(COPY_BUF)
                    if not c:
                        break
                    out.write(c)
                    crc = zlib.crc32(c, crc)
                    pr.add(len(c), label)
            size = out.tell() - off
            e = f.find_file(a["name"])
            if e is None:
                f.files.append(Entry(a["name"], off, size, crc if s.crc else 0, f))
                n_new += 1
            else:
                e.offset, e.size = off, size
                if s.crc:
                    e.extra = crc
                n_rep += 1
            pr.file_done()
    pr.finish()
    save_sah(s)
    print(tr("be_modified", n_new, n_rep, n_del))


def cmd_add(sah_path, internal_dir, paths):
    s = load_sah(sah_path, detect_crc=False)
    parts = tuple(fs_to_raw(p) for p in internal_dir.replace("/", "\\").strip("\\").split("\\") if p)
    if s.folder_by_parts(parts) is None and not (parts and parts[0].upper() == s.root.name.upper()):
        parts = (s.root.name,) + parts
    adds = []
    for p in paths:
        if os.path.isdir(p):
            adds += plan_add(s, parts, folder=p)[0]
        else:
            adds += plan_add(s, parts, files=[p])[0]
    modify_sah(sah_path, (), adds)


def _pack_tree(src):
    """Carpeta en disco -> arbol Folder con la ruta real en cada Entry (en .offset temporal)."""
    root = Folder(fs_to_raw(os.path.basename(os.path.normpath(src))) or b"data")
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
            crc = 0
            label = disp(b"\\".join(f.parts() + (name,)))
            with open(p, "rb") as fi:
                while True:
                    c = fi.read(COPY_BUF)
                    if not c:
                        break
                    o.write(c)
                    crc = zlib.crc32(c, crc)
                    pr.add(len(c), label)
            f.files.append(Entry(name, off, o.tell() - off, crc, f))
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


def cmd_check(sah_path):
    s = load_sah(sah_path, detect_crc=False)
    ok, tot = crc_sample(s, 200)
    print(tr("be_crc", ok, tot))
    end = os.path.getsize(s.saf)
    bad = sum(1 for e in s.root.walk_files() if e.offset + e.size > end)
    if bad:
        print(tr("c_outside", bad))
