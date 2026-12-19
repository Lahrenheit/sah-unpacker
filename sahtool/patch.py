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
from .util import COPY_BUF, human, raw_to_fs, fs_to_raw
from .archive import Folder, Entry, Sah, load_sah, save_sah, path_str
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


def _ini_text(path):
    """(texto, codificacion) de un .ini: UTF-8 (con o sin BOM, el Bloc de notas de Windows 11 guarda asi) o latin-1."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", "replace"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def read_ini_value(path, key):
    try:
        text, _enc = _ini_text(path)
    except OSError:
        return None
    for line in text.splitlines():
        k, sep, v = line.partition("=")
        if sep and k.strip().lower() == key.lower():
            return v.strip()
    return None


def write_ini_value(path, key, value):
    """Cambia key=valor conservando el resto del archivo (o lo crea) y su codificacion."""
    lines, found, enc = [], False, "latin-1"
    if os.path.exists(path):
        text, enc = _ini_text(path)
        if enc == "utf-8" and text.isascii():
            enc = "latin-1"
        lines = text.splitlines()
        for i, line in enumerate(lines):
            k, sep, _ = line.partition("=")
            if sep and k.strip().lower() == key.lower():
                lines[i] = "%s=%s" % (k.strip(), value)
                found = True
    if not found:
        lines.append("%s=%s" % (key, value))
    if enc == "latin-1":
        try:
            "\n".join(lines).encode("latin-1")
        except UnicodeEncodeError:
            enc = "utf-8"
    with open(path, "w", encoding=enc, newline="\r\n") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- update.sah / update.saf
DELETE_LST = "delete.lst"


def lst_path_to_parts(line):
    """'Item\\Item.SData' o 'item/item.sdata' -> ((b'', b'Item'), b'Item.SData'). None si esta vacia."""
    parts = [fs_to_raw(p) for p in line.strip().replace("/", "\\").split("\\") if p]
    if not parts:
        return None
    return (b"",) + tuple(parts[:-1]), parts[-1]


def read_lst(path_or_bytes):
    """Lineas de un delete.lst (bytes o ruta), sin vacias ni comentarios."""
    data = path_or_bytes if isinstance(path_or_bytes, bytes) else open(path_or_bytes, "rb").read()
    text = data.decode("utf-8-sig", errors="strict") if data.startswith(b"\xef\xbb\xbf") else data.decode("cp1252", "replace")
    return [x.strip() for x in text.splitlines() if x.strip() and not x.strip().startswith(("#", ";"))]


def write_lst(path, lines):
    with open(path, "w", encoding="cp1252", errors="replace", newline="\r\n") as fh:
        fh.write("\n".join(lines) + ("\n" if lines else ""))


def _write_update(root, order, tmp):
    """Escribe update.sah/update.saf en tmp a partir de (carpeta, nombre, ruta_en_disco)."""
    sah, saf = os.path.join(tmp, "update.sah"), os.path.join(tmp, "update.saf")
    pr = Progress(sum(os.path.getsize(p) for _, _, p in order), len(order))
    with open(saf, "wb") as o:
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
    pr.finish()
    save_sah(Sah(sah, 0, root))
    return sah, saf


ZIP_LEVEL = 6     # 9 tarda mucho mas con texturas y casi no achica: parecia "colgado al 100%"


def _zip(out_patch, members):
    """members = [(ruta_en_disco, nombre_en_el_zip)]  -> zip deflate, con progreso ("Comprimiendo")."""
    os.makedirs(os.path.dirname(os.path.abspath(out_patch)) or ".", exist_ok=True)
    tmp = out_patch + ".tmp"
    total = sum(os.path.getsize(src) for src, _ in members)
    pr = Progress(total, len(members))
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=ZIP_LEVEL, allowZip64=True) as z:
            for src, arc in members:
                zi = zipfile.ZipInfo.from_file(src, arc)
                zi.compress_type = zipfile.ZIP_DEFLATED
                for attr in ("compress_level", "_compresslevel"):      # 3.13+ / 3.10-3.12
                    try:
                        setattr(zi, attr, ZIP_LEVEL)
                    except AttributeError:
                        pass
                label = tr("p_zipping", arc)
                with open(src, "rb") as fi, z.open(zi, "w", force_zip64=os.path.getsize(src) > 0x7FFF0000) as fo:
                    while True:
                        c = fi.read(COPY_BUF)
                        if not c:
                            break
                        fo.write(c)
                        pr.add(len(c), label)
                pr.file_done()
        os.replace(tmp, out_patch)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    pr.finish()


def _collect(root, src, order):
    """Suma el contenido de la carpeta src (en disco) al arbol root (update.sah)."""
    for e in sorted(os.scandir(src), key=lambda e: e.name.upper()):
        if e.is_dir():
            _collect(root.sub(fs_to_raw(e.name)), e.path, order)
        elif e.is_file():
            name = fs_to_raw(e.name)
            order[:] = [x for x in order if not (x[0] is root and x[1].upper() == name.upper())]
            order.append((root, name, e.path))


def _data_root(folder, root_name=b""):
    """Si eligieron la carpeta que contiene data\\, usar data\\."""
    rn = "data"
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
    cur = load_sah(sah_path)
    old = load_sah(bak)

    def index(s):
        return {b"\\".join(e.parent.parts()[1:] + (e.name,)).upper(): e for e in s.root.walk_files()}
    ci, oi = index(cur), index(old)
    changed = [e for k, e in ci.items() if k not in oi or (oi[k].offset, oi[k].size) != (e.offset, e.size)]
    deleted = [path_str(oi[k].parent.parts() + (oi[k].name,)) for k in oi if k not in ci]
    return cur, changed, deleted


def create_patch(out_patch, data_dir=None, changes_sah=None, loose_dir=None, root_name=None, delete=None):
    """Crea psNNNN.patch (zip deflate) juntando:
       data_dir     carpeta con la misma estructura que data\\ (item\\..., world\\...) -> update.sah/.saf
       changes_sah  data.sah editado con esta herramienta: lo anadido/reemplazado desde el .bak
       loose_dir    archivos que se copian tal cual a la carpeta del cliente (game.exe, dll...)
       delete       archivos a borrar del data.sah (lista de rutas o ruta de un .lst) -> delete.lst
                    (con changes_sah se agregan solos los que eliminaste)"""
    tmp = tempfile.mkdtemp(prefix="sahpatch_")
    deleted = []
    try:
        root_name = b""                       # update.sah en formato estandar: raiz sin nombre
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
        dels = []
        if delete:
            dels += read_lst(delete) if isinstance(delete, str) else list(delete)
        dels += [d for d in deleted if d.lower() not in {x.lower() for x in dels}]
        if dels:
            lp = os.path.join(tmp, DELETE_LST)
            write_lst(lp, dels)
            members.append((lp, DELETE_LST))
        if not members:
            raise SystemExit(tr("p_empty"))
        _zip(out_patch, members)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(tr("p_created", out_patch, len(order), len(loose), human(os.path.getsize(out_patch))))
    if dels:
        print(tr("p_dels", len(dels), "\n  ".join(dels[:10])))
    return len(order), len(loose)


SIGN_KEY = os.path.join(os.path.expanduser("~"), ".sah_tool_sign.key")


def sign_key(path=None):
    """Clave privada Ed25519 (32 bytes) para firmar parches, o None si todavia no se creo."""
    try:
        with open(path or SIGN_KEY, "r", encoding="ascii") as fh:
            k = bytes.fromhex(fh.read().strip())
        return k if len(k) == 32 else None
    except (OSError, ValueError):
        return None


def new_sign_key(path=None):
    """Crea la clave (si no existe) y devuelve la publica en hex (va en PublicKey= del ShaiyaUpdater.ini)."""
    from . import ed25519
    k = sign_key(path)
    if k is None:
        k = ed25519.new_secret()
        with open(path or SIGN_KEY, "w", encoding="ascii") as fh:
            fh.write(k.hex())
    return ed25519.public_key(k).hex()


def sign_file(path, key=None, quiet=False):
    """Escribe <archivo>.sha256 (siempre) y <archivo>.sig (si hay clave). El updater los verifica."""
    from . import ed25519
    sha = ed25519.file_sha256(path)
    name = os.path.basename(path)
    with open(path + ".sha256", "w", encoding="ascii", newline="\n") as fh:
        fh.write("%s  %s\n" % (sha, name))
    key = sign_key() if key is None else key
    if key:
        with open(path + ".sig", "w", encoding="ascii", newline="\n") as fh:
            fh.write(ed25519.sign(key, ed25519.file_message(name, sha)).hex() + "\n")
    elif os.path.exists(path + ".sig"):
        os.remove(path + ".sig")                       # una firma vieja ya no corresponde
    if not quiet:
        print(tr("sg_signed" if key else "sg_hashed", name))
    return sha


def sign_server(server_dir):
    """Firma (o vuelve a firmar) todos los parches y el updater publicados en el servidor."""
    import re
    key = sign_key()
    d = os.path.join(server_dir, "patch")
    files = [os.path.join(d, f) for f in sorted(os.listdir(d))] if os.path.isdir(d) else []
    files = [f for f in files if re.search(r"ps\d+\.patch$", f, re.I)]
    upd = os.path.join(server_dir, "updater", "ShaiyaUpdater.exe")
    if os.path.isfile(upd):
        files.append(upd)
    for f in files:
        sign_file(f, key)
    return len(files)


def publish(server_dir, n, notes=None, **kw):
    """Crea <servidor>\\patch\\psNNNN.patch y pone PatchFileVersion=N en <servidor>\\UpdateVersion.ini.
    notes = texto con las novedades (patch\\psNNNN.txt: el updater lo muestra al instalarlo)."""
    out_patch = os.path.join(server_dir, "patch", patch_name(n))
    create_patch(out_patch, **kw)
    sign_file(out_patch)
    if notes and notes.strip():
        with open(os.path.splitext(out_patch)[0] + ".txt", "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(notes.strip() + "\n")
    ini = os.path.join(server_dir, "UpdateVersion.ini")
    write_ini_value(ini, "PatchFileVersion", n)
    print(tr("p_ini", ini, n))
    return out_patch


def publish_updater(server_dir, exe_path):
    """Pone un ShaiyaUpdater.exe nuevo en <servidor>\\updater\\ y sube UpdaterVersion en UpdateVersion.ini.
    Los updaters de los jugadores lo bajan y se reemplazan solos antes de instalar los parches."""
    if not os.path.isfile(exe_path):
        raise SystemExit(tr("e_nofile", exe_path))
    with open(exe_path, "rb") as fh:
        if fh.read(2) != b"MZ":
            raise SystemExit(tr("p_upd_notexe", exe_path))
    dest_dir = os.path.join(server_dir, "updater")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "ShaiyaUpdater.exe")
    shutil.copyfile(exe_path, dest + ".part")
    os.replace(dest + ".part", dest)
    sign_file(dest)
    ini = os.path.join(server_dir, "UpdateVersion.ini")
    v = read_ini_value(ini, "UpdaterVersion")
    n = (int(v) if v and v.isdigit() else 0) + 1
    write_ini_value(ini, "UpdaterVersion", n)
    print(tr("p_upd_published", dest, ini, n))
    return n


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


def _extract_update(z, pc, tmp, client_root):
    """update.sah/.saf del parche (cualquier variante) -> Sah normalizado en tmp, o None si no trae."""
    from .patchfmt import load_update
    if not pc.sah:
        return None
    a = os.path.join(tmp, "update.sah")
    with open(a, "wb") as fo:
        fo.write(z.read(pc.sah))
    with z.open(pc.saf) as fi, open(os.path.join(tmp, "update.saf"), "wb") as fo:
        shutil.copyfileobj(fi, fo, COPY_BUF)
    up, issues = load_update(a, client_root)
    for k, *args in issues:
        print("  " + tr(k, *args))
    return up


def backup_for_patch(sah_path, patch_file, out_dir):
    """Copia los archivos del cliente que el parche va a REEMPLAZAR o BORRAR, tal como estan ahora:
         out_dir\\data\\...      archivos de data.sah   (misma estructura)
         out_dir\\sueltos\\...   archivos sueltos de la carpeta del cliente
         out_dir\\delete.lst   archivos nuevos del data.sah (el parche de reversion los borra)
         out_dir\\LEEME.txt    lista de reemplazados y de nuevos
    Con esa carpeta, "Crear parche" arma el parche que revierte el cambio.
    Devuelve (reemplazados, nuevos)."""
    from .patchfmt import PatchContents
    client = os.path.dirname(os.path.abspath(sah_path))
    replaced, new, new_data = [], [], set()
    tmp = tempfile.mkdtemp(prefix="sahbak_")
    try:
        with zipfile.ZipFile(patch_file) as z:
            pc = PatchContents(z)
            cur = load_sah(sah_path)
            up = _extract_update(z, pc, tmp, cur.root)
            items = []
            if up is not None:
                for e in up.root.walk_files():
                    parts = (cur.root.name,) + e.parent.parts()[1:]
                    shown = path_str(parts + (e.name,))
                    f = cur.folder_by_parts(parts)
                    old = f.find_file(e.name) if f is not None else None
                    if old is None:
                        new.append(shown)
                        new_data.add(shown)
                        continue
                    rel = "/".join(["data"] + [raw_to_fs(p) for p in parts[1:] + (old.name,)])
                    items.append(("f", old, rel))
                    replaced.append(shown)
            for line in pc.lst_lines(cur.root):     # lo que el parche borra tambien se guarda
                pp = lst_path_to_parts(line)
                f = cur.folder_by_parts(pp[0]) if pp else None
                old = f.find_file(pp[1]) if f is not None else None
                if old is None or any(it[1] is old for it in items):
                    continue
                rel = "/".join(["data"] + [raw_to_fs(p) for p in pp[0][1:] + (old.name,)])
                items.append(("f", old, rel))
                replaced.append(path_str(pp[0] + (old.name,)) + "  (" + tr("bk_deleted") + ")")
            if items:
                extract_items(cur, items, out_dir)
            for _real, rel in pc.loose:
                src = os.path.join(client, *rel.split("/"))
                if os.path.isfile(src):
                    dest = os.path.join(out_dir, "sueltos", *rel.split("/"))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.copy2(src, dest)
                    replaced.append(rel.replace("/", "\\"))
                else:
                    new.append(rel.replace("/", "\\"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    data_new = [x for x in new if x in new_data]
    if data_new:                     # la reversion los borra del data.sah
        write_lst(os.path.join(out_dir, DELETE_LST), data_new)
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
    """Carpeta de copia -> (carpeta data, carpeta sueltos, delete.lst) para Crear parche (None si no estan)."""
    data = os.path.join(folder, "data")
    loose = os.path.join(folder, "sueltos")
    lst = os.path.join(folder, DELETE_LST)
    return ((data if os.path.isdir(data) else None), (loose if os.path.isdir(loose) else None),
            (lst if os.path.isfile(lst) else None))


def apply_patch(sah_path, patch_file, set_version=True, backup_dir=None, keep_bak=True, in_place=False,
                self_exe=None):
    """Hace lo mismo que el updater: mezcla update.sah/.saf en data.sah/.saf y copia los sueltos
    a la carpeta del cliente. Con set_version actualiza CurrentVersion en Version.ini.
    Con backup_dir, antes guarda ahi los archivos que se van a reemplazar (ver backup_for_patch).
    delete.lst (si viene): esos archivos se quitan del data.sah antes de agregar los nuevos.
    in_place=True: si el archivo nuevo entra en el lugar del viejo lo escribe ahi (como Parsec; lo usa el
    updater). False: siempre al final del .saf (asi Restaurar puede recortar).
    Acepta parches de otras herramientas (ver patchfmt): los normaliza al leerlos.
    self_exe: ruta del updater que esta corriendo; si el parche trae ese archivo se guarda como
    <exe>.new (un .exe abierto no se puede pisar) y se devuelve esa ruta para reemplazarlo despues."""
    from .patchfmt import PatchContents
    client = os.path.dirname(os.path.abspath(sah_path))
    if backup_dir:
        backup_for_patch(sah_path, patch_file, backup_dir)
    tmp = tempfile.mkdtemp(prefix="sahapply_")
    n_loose = 0
    pending_self = None
    try:
        with zipfile.ZipFile(patch_file) as z:
            pc = PatchContents(z)
            for k, *args in pc.issues:
                print("  " + tr(k, *args))
            cur = load_sah(sah_path)
            remove = []
            for line in pc.lst_lines(cur.root):
                pp = lst_path_to_parts(line)
                if pp:
                    remove.append(("f", pp[0], pp[1]))
            adds = []
            up = _extract_update(z, pc, tmp, cur.root)
            if up is not None:
                stage = os.path.join(tmp, "stage")
                items = []
                for e in up.root.walk_files():
                    rel_parts = e.parent.parts()[1:] + (e.name,)
                    rel = "/".join(raw_to_fs(p) for p in rel_parts)
                    items.append(("f", e, rel))
                    adds.append(dict(kind="f", parts=(cur.root.name,) + e.parent.parts()[1:],
                                     name=e.name, src=os.path.join(stage, *rel.split("/"))))
                if items:
                    extract_items(up, items, stage)
            if remove or adds:
                modify_sah(sah_path, remove, adds, backup=keep_bak, in_place=in_place)
            me = os.path.normcase(os.path.abspath(self_exe)) if self_exe else None
            for real, rel in pc.loose:
                dest = os.path.join(client, *rel.split("/"))
                if me and os.path.normcase(os.path.abspath(dest)) == me:
                    dest = pending_self = dest + ".new"
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(real) as fi, open(dest + ".part", "wb") as fo:
                    shutil.copyfileobj(fi, fo, COPY_BUF)
                os.replace(dest + ".part", dest)
                n_loose += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    m = PATCH_RE.match(os.path.basename(patch_file))
    if set_version and m:
        ini = os.path.join(client, "Version.ini")
        write_ini_value(ini, "CurrentVersion", int(m.group(1)))
        print(tr("p_ini_client", ini, int(m.group(1))))
    print(tr("p_applied", os.path.basename(patch_file), n_loose))
    return pending_self


def list_patch(patch_file):
    from .patchfmt import PatchContents, describe
    with zipfile.ZipFile(patch_file) as z:
        for i in z.infolist():
            print("%12d  %s" % (i.file_size, i.filename))
        pc = PatchContents(z)
        lines = pc.lst_lines()
        if lines:
            print("--- " + DELETE_LST)
            for line in lines:
                print("              " + line)
        tmp = tempfile.mkdtemp(prefix="sahlist_")
        try:
            up = _extract_update(z, pc, tmp, None) if pc.sah else None
            if up is not None:
                print("--- update.sah")
                for e in up.root.walk_files():
                    print("%12d  %s" % (e.size, up.entry_path(e)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if pc.issues:
            print(tr("pf_issues") + "\n" + describe(pc.issues))


def patch_history(server_dir):
    """Lo que trae cada psNNNN.patch publicado: [(numero, fecha, tipo, ruta, bytes)].
    tipo: data (va a data.sah), loose (archivo suelto), delete (delete.lst), updater (ShaiyaUpdater.exe nuevo)."""
    import datetime
    import re
    import struct
    from .archive import _parse
    from .patchfmt import PatchContents
    d = os.path.join(server_dir, "patch")
    if not os.path.isdir(d):
        d = server_dir
    rows = []
    files = sorted(f for f in os.listdir(d) if re.match(r"ps\d+\.patch$", f, re.I))
    for fn in files:
        n = int(re.findall(r"\d+", fn)[0])
        p = os.path.join(d, fn)
        when = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M")
        try:
            with zipfile.ZipFile(p) as z:
                pc = PatchContents(z)
                if pc.sah:
                    try:
                        dt = z.getinfo(pc.sah).date_time
                        when = "%04d-%02d-%02d %02d:%02d" % dt[:5]
                    except KeyError:
                        pass
                    raw = z.read(pc.sah)
                    try:
                        up = _parse(raw, "update.sah", False)
                    except (struct.error, RecursionError):
                        up = _parse(raw, "update.sah", True)
                    for e in up.root.walk_files():
                        parts = [x for x in e.parent.parts() + (e.name,) if x]
                        if len(parts) > 1 and parts[0].lower() == b"data" and len(up.root.folders) == 1 \
                                and not up.root.files:
                            parts = parts[1:]
                        rows.append((n, when, "data", "\\".join(x.decode("latin-1") for x in parts), e.size))
                for real, rel in pc.loose:
                    kind = "updater" if rel.lower().endswith("shaiyaupdater.exe") else "loose"
                    rows.append((n, when, kind, rel.replace("/", "\\"), z.getinfo(real).file_size))
                for line in pc.lst_lines():
                    rows.append((n, when, "delete", line, 0))
        except (zipfile.BadZipFile, SystemExit, OSError) as e:
            rows.append((n, when, "error", str(e), 0))
    return rows
