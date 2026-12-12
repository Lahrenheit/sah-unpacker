# -*- coding: utf-8 -*-
"""Lectura tolerante de parches (.patch) hechos con otras herramientas.

Un parche estandar es un zip con update.sah + update.saf, delete.lst opcional y archivos sueltos
en la raiz. Otros updaters/herramientas generan variantes que el SAH Tool y el Shaiya Updater
aceptan igual (y "Reparar parche" las deja en formato estandar):

  * todo dentro de una carpeta del zip           ps0005/update.sah, ps0005/game.exe ...
  * nombres en mayusculas o distintos            Update.SAH, UPDATE.SAF, patch.sah + patch.saf
  * rutas del zip con barra invertida            data\\item.dll
  * update.sah con la raiz con nombre ("Data") o con el campo version distinto de 0
  * update.sah con todo dentro de una carpeta "data" (data\\Item\\Item.SData en vez de Item\\Item.SData)
  * carpetas o archivos repetidos dentro del update.sah (se juntan; gana el ultimo)
  * delete.lst con "data\\" adelante, con barras "/" o en otra codificacion
Lo que no se puede arreglar (zip roto, compresion que Python no lee, datos fuera del .saf)
se informa con un error claro en vez de dejar el data.sah a medias.
"""
import os
import zipfile

from .i18n import tr
from .archive import Folder, load_sah

DELETE_LST = "delete.lst"


def _norm(name):
    return name.replace("\\", "/").lstrip("/")


class PatchContents:
    """Que hay en un .patch, con las rutas ya normalizadas.
    sah / saf / lst: nombre real dentro del zip (o None).  loose: [(nombre_real, ruta_relativa)].
    issues: [(clave_de_texto, args...)] cosas distintas al formato estandar."""

    def __init__(self, z):
        self.z = z
        self.issues = []
        infos = [i for i in z.infolist() if not i.filename.endswith(("/", "\\"))]
        for i in infos:
            if i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
                raise SystemExit(tr("pf_badcomp", i.filename, i.compress_type))
        names = {_norm(i.filename): i.filename for i in infos}
        if any("\\" in i.filename for i in infos):
            self.issues.append(("pf_backslash",))
        # el par .sah/.saf: preferir update.sah; si no, el unico par que haya
        pairs = []
        low = {k.lower(): k for k in names}
        for k in names:
            if k.lower().endswith(".sah") and (k[:-4] + ".saf").lower() in low:
                pairs.append((k, low[(k[:-4] + ".saf").lower()]))
        pairs.sort(key=lambda p: (os.path.basename(p[0]).lower() != "update.sah", p[0].count("/"), p[0]))
        self.sah = self.saf = None
        prefix = ""
        if pairs:
            sah, saf = pairs[0]
            self.sah, self.saf = names[sah], names[saf]
            prefix = sah.rpartition("/")[0]
            if os.path.basename(sah) != "update.sah" or os.path.basename(saf) != "update.saf":
                self.issues.append(("pf_names", os.path.basename(sah), os.path.basename(saf)))
        elif any(k.lower().endswith((".sah", ".saf")) for k in names):
            raise SystemExit(tr("pf_nopair"))
        if not prefix:                               # sin sah: todo dentro de una sola carpeta?
            tops = {k.split("/", 1)[0] for k in names}
            if len(tops) == 1 and all("/" in k for k in names) and len(names) > 0:
                lone = next(iter(tops))
                if any(k.lower() == (lone + "/" + DELETE_LST).lower() for k in names):
                    prefix = lone
        if prefix:
            self.issues.append(("pf_prefix", prefix))
        self.prefix = prefix
        self.lst = None
        self.loose = []
        skip = {x for x in (self.sah, self.saf) if x}
        for k, real in names.items():
            if real in skip:
                continue
            rel = k[len(prefix) + 1:] if prefix and k.startswith(prefix + "/") else k
            if rel.lower() == DELETE_LST:
                self.lst = real
                if rel != DELETE_LST:
                    self.issues.append(("pf_names", rel, ""))
                continue
            self.loose.append((real, rel))

    def lst_lines(self, client_root=None):
        """Lineas del delete.lst, sin "data\\" adelante si el cliente no tiene esa carpeta."""
        if not self.lst:
            return []
        from .patch import read_lst
        out = []
        for line in read_lst(self.z.read(self.lst)):
            line = line.replace("/", "\\").strip("\\")
            head = line.split("\\", 1)
            if len(head) == 2 and head[0].lower() == "data" and not _has_data_folder(client_root):
                line = head[1]
            out.append(line)
        return out


def _has_data_folder(root):
    return root is not None and root.find_folder(b"data") is not None


def _merge(dst, src):
    """Junta src dentro de dst (carpetas repetidas). Los archivos repetidos: gana el ultimo."""
    for e in src.files:
        old = dst.find_file(e.name)
        if old is not None:
            dst.files.remove(old)
        e.parent = dst
        dst.files.append(e)
    for f in src.folders:
        tgt = dst.find_folder(f.name)
        if tgt is None or tgt is f:
            f.parent = dst
            if tgt is None:
                dst.folders.append(f)
        else:
            _merge(tgt, f)


def _dedupe(folder):
    """Carpetas o archivos con el mismo nombre dentro de una carpeta -> uno solo. Devuelve cuantos."""
    n = 0
    seen, keep = {}, []
    for f in folder.folders:
        k = f.name.upper()
        if k in seen:
            _merge(seen[k], f)
            n += 1
        else:
            seen[k] = f
            keep.append(f)
    folder.folders = keep
    names, files = {}, []
    for e in folder.files:
        k = e.name.upper()
        if k in names:
            files.remove(names[k])
            n += 1
        names[k] = e
        files.append(e)
    folder.files = files
    for f in folder.folders:
        n += _dedupe(f)
    return n


def load_update(sah_path, client_root=None):
    """Carga un update.sah y lo deja en formato estandar. Devuelve (sah, issues).
    client_root: raiz del data.sah del cliente (para saber si "data\\" es una carpeta real)."""
    s = load_sah(sah_path)
    issues = [("pf_" + k[4:],) + tuple(a) for k, *a in s.format_issues()]
    r = s.root
    while not r.files and len(r.folders) == 1 and r.folders[0].name.lower() == b"data" \
            and not _has_data_folder(client_root):
        inner = r.folders[0]
        r.folders = []
        _merge(r, inner)
        issues.append(("pf_datadir",))
    n = _dedupe(r)
    if n:
        issues.append(("pf_dupes", n))
    size = os.path.getsize(s.saf)
    bad = [e for e in r.walk_files() if e.offset + e.size > size]
    if bad:
        raise SystemExit(tr("pf_outside", s.entry_path(bad[0]), len(bad)))
    return s, issues


def inspect_patch(patch_file, client_sah=None):
    """Lista de diferencias con el formato estandar (vacia = parche estandar). Levanta SystemExit si esta roto."""
    import tempfile
    import shutil
    croot = load_sah(client_sah).root if client_sah else None
    try:
        with zipfile.ZipFile(patch_file) as z:
            bad = z.testzip()
            if bad:
                raise SystemExit(tr("pf_crc", bad))
            pc = PatchContents(z)
            issues = list(pc.issues)
            if pc.sah:
                tmp = tempfile.mkdtemp(prefix="sahinsp_")
                try:
                    a = os.path.join(tmp, "update.sah")
                    with open(a, "wb") as fo:
                        fo.write(z.read(pc.sah))
                    with z.open(pc.saf) as fi, open(os.path.join(tmp, "update.saf"), "wb") as fo:
                        shutil.copyfileobj(fi, fo, 1 << 20)
                    issues += load_update(a, croot)[1]
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
            return issues
    except zipfile.BadZipFile as e:
        raise SystemExit(tr("pf_badzip", os.path.basename(patch_file), e))


def describe(issues):
    return "\n".join("  - " + tr(k, *a) for k, *a in issues)


def unpack_patch(patch_file, out_dir, client_root=None):
    """Extrae un parche (de cualquier variante) a out_dir en formato estandar:
         out_dir/data/...      contenido de update.sah (para "Carpeta con archivos para data\\")
         out_dir/sueltos/...   archivos sueltos
         out_dir/delete.lst    si trae
    Devuelve (carpeta_data o None, carpeta_sueltos o None, delete.lst o None, issues)."""
    import tempfile
    import shutil
    from .ops import extract_items
    from .util import raw_to_fs
    from .patch import write_lst
    data_dir = loose_dir = lst = None
    with zipfile.ZipFile(patch_file) as z:
        pc = PatchContents(z)
        issues = list(pc.issues)
        if pc.sah:
            tmp = tempfile.mkdtemp(prefix="sahunp_")
            try:
                a = os.path.join(tmp, "update.sah")
                with open(a, "wb") as fo:
                    fo.write(z.read(pc.sah))
                with z.open(pc.saf) as fi, open(os.path.join(tmp, "update.saf"), "wb") as fo:
                    shutil.copyfileobj(fi, fo, 1 << 20)
                up, more = load_update(a, client_root)
                issues += more
                items = [("f", e, "/".join(raw_to_fs(p) for p in e.parent.parts()[1:] + (e.name,)))
                         for e in up.root.walk_files()]
                data_dir = os.path.join(out_dir, "data")
                if items:
                    extract_items(up, items, data_dir)
                else:
                    os.makedirs(data_dir, exist_ok=True)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        if pc.loose:
            loose_dir = os.path.join(out_dir, "sueltos")
            for real, rel in pc.loose:
                dest = os.path.join(loose_dir, *rel.split("/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(real) as fi, open(dest, "wb") as fo:
                    shutil.copyfileobj(fi, fo, 1 << 20)
        lines = pc.lst_lines(client_root)
        if lines:
            lst = os.path.join(out_dir, DELETE_LST)
            os.makedirs(out_dir, exist_ok=True)
            write_lst(lst, lines)
    return data_dir, loose_dir, lst, issues


def fix_patch(patch_file, out_patch=None, client_sah=None):
    """Reescribe el parche en formato estandar. Sin out_patch lo reemplaza y deja el original como .orig.
    Devuelve las diferencias que se arreglaron."""
    import tempfile
    import shutil
    from .patch import create_patch
    croot = load_sah(client_sah).root if client_sah else None
    tmp = tempfile.mkdtemp(prefix="sahfix_")
    try:
        d, l, lst, issues = unpack_patch(patch_file, tmp, croot)
        if not issues:
            print(tr("pf_ok", os.path.basename(patch_file)))
            return []
        dest = out_patch or patch_file
        new = os.path.join(tmp, "fixed.patch")
        create_patch(new, data_dir=d if d and os.listdir(d) else None, loose_dir=l, delete=lst)
        if not out_patch:
            orig = patch_file + ".orig"
            if not os.path.exists(orig):
                shutil.copy2(patch_file, orig)
        shutil.move(new, dest)
        print(tr("pf_fixed", dest, describe(issues)))
        return issues
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def open_patch_as_sah(patch_file, tmp_dir):
    """Para ver un parche en la ventana principal: deja update.sah/.saf normalizados en tmp_dir.
    Devuelve (ruta_del_sah o None, sueltos [rel], lineas_delete, issues)."""
    import shutil
    from .archive import save_sah
    with zipfile.ZipFile(patch_file) as z:
        pc = PatchContents(z)
        issues = list(pc.issues)
        sah = None
        if pc.sah:
            sah = os.path.join(tmp_dir, "update.sah")
            with open(sah, "wb") as fo:
                fo.write(z.read(pc.sah))
            with z.open(pc.saf) as fi, open(os.path.join(tmp_dir, "update.saf"), "wb") as fo:
                shutil.copyfileobj(fi, fo, 1 << 20)
            s, more = load_update(sah)
            s.cn = False                                  # update.sah de cliente CN -> formato normal
            issues += more
            save_sah(s)
        return sah, [rel for _, rel in pc.loose], pc.lst_lines(), issues


__all__ = ["PatchContents", "load_update", "inspect_patch", "unpack_patch", "fix_patch", "open_patch_as_sah",
           "describe", "Folder"]
