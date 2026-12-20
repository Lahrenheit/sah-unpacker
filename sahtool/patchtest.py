# -*- coding: utf-8 -*-
"""Probar un parche antes de publicarlo.

check(): sin tocar nada, abre el parche como lo haria el updater y revisa: que el zip este sano, que cada
archivo de update.sah se pueda leer, SData sin cifrar o con IDs repetidos, modelos / mapas que nombran
archivos que el cliente no va a tener, lineas de delete.lst que no existen, .exe / .dll sueltos rotos y que el
numero del parche sea el siguiente a la version del cliente (si no, el updater no lo baja o saltea versiones).

apply_copy(): lo aplica de verdad sobre una copia del cliente (data.sah, data.saf y Version.ini en otra
carpeta, igual que el updater) y comprueba que cada archivo quedo adentro byte por byte y que el data.sah
resultante abre bien."""
import os
import shutil
import tempfile

from .i18n import tr

OK, INFO, WARN, BAD = "ok", "info", "warn", "bad"


class _All:
    """Sin cliente para comparar: no se avisan archivos que faltan."""

    def __contains__(self, _x):
        return True


def _client_version(client_sah):
    from .patch import read_ini_value
    v = read_ini_value(os.path.join(os.path.dirname(os.path.abspath(client_sah)), "Version.ini"), "CurrentVersion")
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _patch_number(patch_file):
    from .patch import PATCH_RE
    m = PATCH_RE.match(os.path.basename(patch_file))
    return int(m.group(1)) if m else None


def update_files(patch_file, tmp):
    """(sah del update o None, [(ruta, bytes o Exception)], sueltos, lineas de delete, issues)."""
    from .archive import load_sah, path_str
    from .imaging import read_entry
    from .patchfmt import open_patch_as_sah
    sah_path, loose, dels, issues = open_patch_as_sah(patch_file, tmp)
    files = []
    up = None
    if sah_path:
        up = load_sah(sah_path)
        for e in up.root.walk_files():
            rel = path_str(e.parent.parts()[1:] + (e.name,))
            try:
                files.append((rel, read_entry(up, e, 1 << 31)))
            except Exception as ex:  # noqa
                files.append((rel, ex))
    return up, files, loose, dels, issues


def check(patch_file, client_sah=None, progress=None):
    """[(nivel, texto)] y un resumen {'files', 'bytes', 'loose', 'deletes'}."""
    import zipfile
    from .archive import load_sah, path_str
    from .patchfmt import describe
    from .patchnotes import precheck
    say = progress or (lambda *_a: None)
    out = []
    info = {"files": 0, "bytes": 0, "loose": 0, "deletes": 0}
    say(tr("pt_zip"))
    try:
        with zipfile.ZipFile(patch_file) as z:
            bad = z.testzip()
            if bad:
                out.append((BAD, tr("pf_crc", bad)))
                return out, info
            info["zip_size"] = os.path.getsize(patch_file)
    except zipfile.BadZipFile as e:
        out.append((BAD, tr("pf_badzip", os.path.basename(patch_file), e)))
        return out, info
    out.append((OK, tr("pt_zip_ok", os.path.getsize(patch_file) / 1048576.0)))
    tmp = tempfile.mkdtemp(prefix="sahptest_")
    try:
        say(tr("pt_read"))
        try:
            _up, files, loose, dels, issues = update_files(patch_file, tmp)
        except (Exception, SystemExit) as e:  # noqa
            out.append((BAD, tr("pt_open_err", e)))
            return out, info
        if issues:
            out.append((WARN, tr("pt_format") + "\n" + describe(issues)))
        broken = [(p, d) for p, d in files if isinstance(d, Exception)]
        good = [(p, d) for p, d in files if not isinstance(d, Exception)]
        info.update(files=len(files), bytes=sum(len(d) for _p, d in good), loose=len(loose), deletes=len(dels))
        out.append((OK if not broken else BAD, tr("pt_files", len(good), len(files), info["bytes"] / 1048576.0)))
        for p, e in broken[:20]:
            out.append((BAD, "  %s: %s" % (p, e)))
        client_names, client_paths = set(), set()
        if client_sah:
            say(tr("pt_client"))
            cs = load_sah(client_sah)
            for e in cs.root.walk_files():
                client_paths.add(path_str(e.parent.parts()[1:] + (e.name,)).upper())
                client_names.add(e.name.decode("latin-1").lower())
        gone = set()
        for line in dels:
            key = line.strip().replace("/", "\\").strip("\\").upper()
            if client_sah and key not in client_paths:
                out.append((WARN, tr("pt_del_missing", line.strip())))
            gone.add(key.rsplit("\\", 1)[-1].lower())
        if dels:
            out.append((INFO, tr("pt_dels", len(dels))))
        names = (client_names - gone) | {p.rsplit("\\", 1)[-1].lower() for p, _d in good}
        say(tr("pt_check"))
        for grave, p, msg in precheck(good, names if client_sah else _All()):
            out.append((BAD if grave else WARN, "%s: %s" % (p, msg)))
        for rel in loose:
            low = rel.lower()
            out.append((INFO, tr("pt_loose", rel)))
            if low.endswith((".exe", ".dll")):
                try:
                    with zipfile.ZipFile(patch_file) as z:
                        real = next(n for n in z.namelist() if n.replace("\\", "/").lower().endswith(low))
                        head = z.read(real)[:2]
                    if head != b"MZ":
                        out.append((BAD, tr("pt_bad_exe", rel)))
                except (StopIteration, KeyError, OSError):
                    pass
        n = _patch_number(patch_file)
        cur = _client_version(client_sah) if client_sah else None
        if n is None:
            out.append((WARN, tr("pt_name", os.path.basename(patch_file))))
        elif cur is not None:
            if n <= cur:
                out.append((BAD, tr("pt_ver_old", n, cur)))
            elif n > cur + 1:
                out.append((WARN, tr("pt_ver_skip", n, cur)))
            else:
                out.append((OK, tr("pt_ver_ok", n, cur)))
        if not any(level == BAD for level, _t in out):
            out.append((OK, tr("pt_all_ok")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out, info


def apply_copy(patch_file, client_sah, out_dir, progress=None):
    """Copia data.sah / data.saf / Version.ini a out_dir, aplica el parche y lo verifica. Devuelve [(nivel, texto)]."""
    from .archive import load_sah, path_str
    from .imaging import read_entry
    from .patch import apply_patch
    say = progress or (lambda *_a: None)
    out = []
    os.makedirs(out_dir, exist_ok=True)
    src_dir = os.path.dirname(os.path.abspath(client_sah))
    base = os.path.splitext(os.path.basename(client_sah))[0]
    for name in (base + ".sah", base + ".saf", "Version.ini"):
        src = os.path.join(src_dir, name)
        if os.path.isfile(src):
            say(tr("pt_copying", name))
            shutil.copyfile(src, os.path.join(out_dir, name))
    copy_sah = os.path.join(out_dir, base + ".sah")
    say(tr("pt_applying"))
    apply_patch(copy_sah, patch_file, set_version=True, keep_bak=False)
    out.append((OK, tr("pt_applied", out_dir)))
    say(tr("pt_verify"))
    tmp = tempfile.mkdtemp(prefix="sahptest_")
    try:
        _up, files, _loose, _dels, _issues = update_files(patch_file, tmp)
        cs = load_sah(copy_sah)
        idx = {path_str(e.parent.parts()[1:] + (e.name,)).upper(): e for e in cs.root.walk_files()}
        bad = 0
        for p, data in files:
            if isinstance(data, Exception):
                continue
            e = idx.get(p.upper())
            if e is None:
                out.append((BAD, tr("pt_not_in", p)))
                bad += 1
                continue
            if read_entry(cs, e, 1 << 31) != data:
                out.append((BAD, tr("pt_differs", p)))
                bad += 1
        out.append((OK if not bad else BAD, tr("pt_verified", len(files) - bad, len(files))))
        v = _client_version(copy_sah)
        if v is not None:
            out.append((INFO, tr("pt_new_ver", v)))
        out.append((INFO, tr("pt_copy_files", len(idx))))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out
