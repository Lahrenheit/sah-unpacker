# -*- coding: utf-8 -*-
"""Parches para el updater clasico de Shaiya.

Formato que espera el Updater.exe:
  servidor web (carpeta Shaiya):
      UpdateVersion.ini      PatchFileVersion=N   (numero del ultimo parche)
      patch\\ps0001.patch ... psNNNN.patch
  cliente:
      Version.ini            CurrentVersion=N     (ultimo parche instalado)
  psNNNN.patch = un .zip (compresion deflate) que contiene:
      update.sah + update.saf   archivos que se mezclan dentro de data.sah / data.saf
      otros archivos sueltos     se copian tal cual a la carpeta del cliente (game.exe, *.dll...)

Origenes para crear un parche (se pueden combinar):
  * una carpeta con la estructura de data\\ (item\\, world\\...): va a update.sah/.saf
  * los cambios hechos en un data.sah con esta herramienta (se compara con data.sah.bak)
  * una carpeta de archivos sueltos: se copian tal cual al cliente (game.exe, *.dll...)
"""
import os
import re
import shutil
import zipfile
import tempfile

from .i18n import tr
from .util import COPY_BUF, human, disp, raw_to_fs, fs_to_raw
from .archive import Folder, Entry, Sah, load_sah, save_sah
from .ops import extract_items, modify_sah
from .progress import Progress

PATCH_RE = re.compile(r"^ps(\d{4,})\.patch$", re.I)


# ---------------------------------------------------------------- numeracion / ini
def patch_name(n):
    return "ps%04d.patch" % n


def next_patch_number(patch_dir, ini_path=None):
    """Siguiente numero libre: max(psNNNN.patch existentes, PatchFileVersion del ini) + 1."""
    n = 0
    if patch_dir and os.path.isdir(patch_dir):
        for f in os.listdir(patch_dir):
            m = PATCH_RE.match(f)
            if m:
                n = max(n, int(m.group(1)))
    if ini_path:
        v = read_ini_value(ini_path, "PatchFileVersion")
        if v and v.isdigit():
            n = max(n, int(v))
    return n + 1


def read_ini_value(path, key):
    try:
        with open(path, "r", encoding="latin-1") as fh:
            for line in fh:
                k, sep, v = line.partition("=")
                if sep and k.strip().lower() == key.lower():
                    return v.strip()
    except OSError:
        pass
    return None


def write_ini_value(path, key, value):
    """Cambia key=valor conservando el resto del archivo (o lo crea)."""
    lines, found = [], False
    if os.path.exists(path):
        with open(path, "r", encoding="latin-1") as fh:
            lines = fh.read().splitlines()
        for i, line in enumerate(lines):
            k, sep, _ = line.partition("=")
            if sep and k.strip().lower() == key.lower():
                lines[i] = "%s=%s" % (k.strip(), value)
                found = True
    if not found:
        lines.append("%s=%s" % (key, value))
    with open(path, "w", encoding="latin-1", newline="\r\n") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- update.sah / update.saf
def _write_update(root, order, tmp):
    """Escribe update.sah/update.saf en tmp a partir de (carpeta, nombre, ruta_en_disco)."""
    import zlib
    sah, saf = os.path.join(tmp, "update.sah"), os.path.join(tmp, "update.saf")
    pr = Progress(sum(os.path.getsize(p) for _, _, p in order), len(order))
    with open(saf, "wb") as o:
        for f, name, p in order:
            off, crc = o.tell(), 0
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
    pr.finish()
    save_sah(Sah(sah, 0, root))
    return sah, saf


def _zip(out_patch, members):
    """members = [(ruta_en_disco, nombre_en_el_zip)]  -> zip deflate."""
    os.makedirs(os.path.dirname(os.path.abspath(out_patch)) or ".", exist_ok=True)
    tmp = out_patch + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as z:
        for src, arc in members:
            z.write(src, arc)
    os.replace(tmp, out_patch)


def _collect(root, src, order):
    """Suma el contenido de la carpeta src (en disco) al arbol root (update.sah)."""
    for e in sorted(os.scandir(src), key=lambda e: e.name.upper()):
        if e.is_dir():
            _collect(root.sub(fs_to_raw(e.name)), e.path, order)
        elif e.is_file():
            name = fs_to_raw(e.name)
            order[:] = [x for x in order if not (x[0] is root and x[1].upper() == name.upper())]
            order.append((root, name, e.path))


def _data_root(folder, root_name):
    """Si eligieron la carpeta que contiene data\\, usar data\\."""
    rn = root_name.decode("latin-1").lower()
    if os.path.basename(os.path.normpath(folder)).lower() == rn:
        return folder
    inner = [e for e in os.listdir(folder) if os.path.isdir(os.path.join(folder, e))]
    if len(os.listdir(folder)) == 1 and inner and inner[0].lower() == rn:
        return os.path.join(folder, inner[0])
    return folder


def changes_since_backup(sah_path):
    """Compara data.sah con data.sah.bak: (sah_actual, cambiados_o_nuevos [Entry], eliminados [ruta])."""
    bak = sah_path + ".bak"
    if not os.path.exists(bak):
        raise SystemExit(tr("e_nobak"))
    cur = load_sah(sah_path, detect_crc=False)
    old = load_sah(bak, detect_crc=False)

    def index(s):
        return {b"\\".join(e.parent.parts()[1:] + (e.name,)).upper(): e for e in s.root.walk_files()}
    ci, oi = index(cur), index(old)
    changed = [e for k, e in ci.items() if k not in oi or (oi[k].offset, oi[k].size) != (e.offset, e.size)]
    deleted = [disp(b"\\".join(oi[k].parent.parts() + (oi[k].name,))) for k in oi if k not in ci]
    return cur, changed, deleted


def create_patch(out_patch, data_dir=None, changes_sah=None, loose_dir=None, root_name=None):
    """Crea psNNNN.patch (zip deflate) juntando:
       data_dir     carpeta con la misma estructura que data\\ (item\\..., world\\...) -> update.sah/.saf
       changes_sah  data.sah editado con esta herramienta: lo anadido/reemplazado desde el .bak
       loose_dir    archivos que se copian tal cual a la carpeta del cliente (game.exe, dll...)"""
    tmp = tempfile.mkdtemp(prefix="sahpatch_")
    deleted = []
    try:
        if root_name is None:
            root_name = load_sah(changes_sah, detect_crc=False).root.name if changes_sah else b"data"
        root, order = Folder(root_name), []
        if changes_sah:
            cur, changed, deleted = changes_since_backup(changes_sah)
            stage = os.path.join(tmp, "stage")
            items = [("f", e, "/".join(raw_to_fs(p) for p in e.parent.parts()[1:] + (e.name,)))
                     for e in changed]
            if items:
                extract_items(cur, items, stage)
                _collect(root, stage, order)
        if data_dir:
            if not os.path.isdir(data_dir):
                raise SystemExit(tr("e_nofolder", data_dir))
            _collect(root, _data_root(os.path.abspath(data_dir), root_name), order)
        members = []
        if order:
            out = os.path.join(tmp, "out")
            os.makedirs(out)
            sah, saf = _write_update(root, order, out)
            members += [(sah, "update.sah"), (saf, "update.saf")]
        loose = []
        if loose_dir:
            if not os.path.isdir(loose_dir):
                raise SystemExit(tr("e_nofolder", loose_dir))
            for dp, _, fns in os.walk(loose_dir):
                for fn in sorted(fns):
                    p = os.path.join(dp, fn)
                    loose.append((p, os.path.relpath(p, loose_dir).replace(os.sep, "/")))
        members += loose
        if not members:
            raise SystemExit(tr("p_empty"))
        _zip(out_patch, members)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(tr("p_created", out_patch, len(order), len(loose), human(os.path.getsize(out_patch))))
    if deleted:
        print(tr("p_deleted_warn", len(deleted), "\n  ".join(deleted[:10])))
    return len(order), len(loose)


def publish(server_dir, n, **kw):
    """Crea <servidor>\\patch\\psNNNN.patch y pone PatchFileVersion=N en <servidor>\\UpdateVersion.ini."""
    out_patch = os.path.join(server_dir, "patch", patch_name(n))
    create_patch(out_patch, **kw)
    ini = os.path.join(server_dir, "UpdateVersion.ini")
    write_ini_value(ini, "PatchFileVersion", n)
    print(tr("p_ini", ini, n))
    return out_patch


# ---------------------------------------------------------------- aplicar (para probar en el cliente)
BACKUP_DIR = "backup_parches"


def default_backup_dir(sah_path, patch_file):
    """<cliente>\\backup_parches\\psNNNN  (si ya existe: psNNNN_2, psNNNN_3...)."""
    client = os.path.dirname(os.path.abspath(sah_path))
    base = os.path.join(client, BACKUP_DIR, os.path.splitext(os.path.basename(patch_file))[0])
    out, k = base, 2
    while os.path.exists(out):
        out = "%s_%d" % (base, k)
        k += 1
    return out


def backup_for_patch(sah_path, patch_file, out_dir):
    """Copia los archivos del cliente que el parche va a REEMPLAZAR, tal como estan ahora:
         out_dir\\data\\...      archivos de data.sah   (misma estructura)
         out_dir\\sueltos\\...   archivos sueltos de la carpeta del cliente
         out_dir\\LEEME.txt    lista de reemplazados y de nuevos
    Con esa carpeta, "Crear parche" arma el parche que revierte el cambio.
    Devuelve (reemplazados, nuevos)."""
    client = os.path.dirname(os.path.abspath(sah_path))
    replaced, new = [], []
    tmp = tempfile.mkdtemp(prefix="sahbak_")
    try:
        with zipfile.ZipFile(patch_file) as z:
            names = z.namelist()
            low = {n.lower(): n for n in names}
            if "update.sah" in low:
                z.extract(low["update.sah"], tmp)
                up = load_sah(os.path.join(tmp, low["update.sah"]), detect_crc=False)
                cur = load_sah(sah_path, detect_crc=False)
                items = []
                for e in up.root.walk_files():
                    parts = (cur.root.name,) + e.parent.parts()[1:]
                    shown = disp(b"\\".join(parts + (e.name,)))
                    f = cur.folder_by_parts(parts)
                    old = f.find_file(e.name) if f is not None else None
                    if old is None:
                        new.append(shown)
                        continue
                    rel = "/".join(["data"] + [raw_to_fs(p) for p in parts[1:] + (old.name,)])
                    items.append(("f", old, rel))
                    replaced.append(shown)
                if items:
                    extract_items(cur, items, out_dir)
            for n in names:
                if n.lower() in ("update.sah", "update.saf") or n.endswith("/"):
                    continue
                src = os.path.join(client, *n.split("/"))
                if os.path.isfile(src):
                    dest = os.path.join(out_dir, "sueltos", *n.split("/"))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.copy2(src, dest)
                    replaced.append(n.replace("/", "\\"))
                else:
                    new.append(n.replace("/", "\\"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "LEEME.txt"), "w", encoding="utf-8") as fh:
        fh.write(tr("bk_readme", os.path.basename(patch_file), os.path.abspath(sah_path)) + "\n\n")
        fh.write(tr("bk_replaced", len(replaced)) + "\n")
        fh.writelines("  %s\n" % x for x in replaced)
        fh.write("\n" + tr("bk_new", len(new)) + "\n")
        fh.writelines("  %s\n" % x for x in new)
    print(tr("p_backup_done", len(replaced), out_dir))
    if new:
        print(tr("p_backup_new", len(new), "\n  ".join(new[:10])))
    return replaced, new


def find_backup_parts(folder):
    """Carpeta de copia -> (carpeta data, carpeta sueltos) para Crear parche (None si no estan)."""
    data = os.path.join(folder, "data")
    loose = os.path.join(folder, "sueltos")
    return (data if os.path.isdir(data) else None), (loose if os.path.isdir(loose) else None)


def apply_patch(sah_path, patch_file, set_version=True, backup_dir=None):
    """Hace lo mismo que el updater: mezcla update.sah/.saf en data.sah/.saf y copia los sueltos
    a la carpeta del cliente. Con set_version actualiza CurrentVersion en Version.ini.
    Con backup_dir, antes guarda ahi los archivos que se van a reemplazar (ver backup_for_patch)."""
    client = os.path.dirname(os.path.abspath(sah_path))
    if backup_dir:
        backup_for_patch(sah_path, patch_file, backup_dir)
    tmp = tempfile.mkdtemp(prefix="sahapply_")
    n_loose = 0
    try:
        with zipfile.ZipFile(patch_file) as z:
            names = z.namelist()
            low = {n.lower(): n for n in names}
            if "update.sah" in low and "update.saf" in low:
                z.extract(low["update.sah"], tmp)
                z.extract(low["update.saf"], tmp)
                up = load_sah(os.path.join(tmp, low["update.sah"]), detect_crc=False)
                cur = load_sah(sah_path, detect_crc=False)
                stage = os.path.join(tmp, "stage")
                items = []
                adds = []
                for e in up.root.walk_files():
                    rel_parts = e.parent.parts()[1:] + (e.name,)
                    rel = "/".join(raw_to_fs(p) for p in rel_parts)
                    items.append(("f", e, rel))
                    adds.append(dict(kind="f", parts=(cur.root.name,) + e.parent.parts()[1:],
                                     name=e.name, src=os.path.join(stage, *rel.split("/"))))
                extract_items(up, items, stage)
                modify_sah(sah_path, (), adds)
            for n in names:
                if n.lower() in ("update.sah", "update.saf") or n.endswith("/"):
                    continue
                dest = os.path.join(client, *n.split("/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(n) as fi, open(dest, "wb") as fo:
                    shutil.copyfileobj(fi, fo, COPY_BUF)
                n_loose += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    m = PATCH_RE.match(os.path.basename(patch_file))
    if set_version and m:
        ini = os.path.join(client, "Version.ini")
        write_ini_value(ini, "CurrentVersion", int(m.group(1)))
        print(tr("p_ini_client", ini, int(m.group(1))))
    print(tr("p_applied", os.path.basename(patch_file), n_loose))


def list_patch(patch_file):
    with zipfile.ZipFile(patch_file) as z:
        for i in z.infolist():
            print("%12d  %s" % (i.file_size, i.filename))
        names = {n.lower(): n for n in z.namelist()}
        if "update.sah" in names:
            tmp = tempfile.mkdtemp(prefix="sahlist_")
            try:
                z.extract(names["update.sah"], tmp)
                s = load_sah(os.path.join(tmp, names["update.sah"]), detect_crc=False)
                print("--- update.sah")
                for e in s.root.walk_files():
                    print("%12d  %s" % (e.size, s.entry_path(e)))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
