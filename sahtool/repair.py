# -*- coding: utf-8 -*-
"""Reparar cliente: el servidor publica la lista de archivos de un cliente sano con su SHA-256, y el updater
compara el del jugador y baja solo los que faltan o estan danados.

Servidor (lo arma el SAH Tool con "Preparar reparacion del cliente"):
    repair/repair.lst          lineas "D|ruta_en_data.sah|bytes|sha256" y "L|archivo_suelto|bytes|sha256",
                               y arriba "#version=N" (parches que ya tiene ese cliente)
    repair/repair.lst.sha256 / .sig   como los parches (firmado si hay clave)
    repair/data/...            los archivos del data.sah
    repair/loose/...           los archivos sueltos (game.exe, dll...)
Updater: "Reparar cliente" en el engranaje. Lo que baja lo verifica contra la lista (que esta firmada), lo mete
como un parche y deja CurrentVersion=N; despues sigue con los parches que falten.
"""
import hashlib
import os
import shutil

from .archive import load_sah, path_str
from .i18n import tr
from .progress import Progress
from .util import human, raw_to_fs

LIST = "repair.lst"
SKIP_FILES = {"data.sah", "data.saf", "version.ini", "shaiyaupdater.ini", "shaiyaupdater.exe", "updater.log",
              ".session", "config.ini", "data.sah.bak", "data.sah.safsize", "data.sah.fmtbak"}
SKIP_DIRS = {"updater_cache", "backup_parches", "screenshot", "screenshots", "log", "logs", "data_spk"}
SKIP_EXT = (".bak", ".old", ".part", ".tmp", ".log", ".dmp")


def _sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _sha_entry(fh, e, pr=None, label=""):
    h = hashlib.sha256()
    fh.seek(e.offset)
    left = e.size
    while left:
        c = fh.read(min(1 << 20, left))
        if not c:
            break
        h.update(c)
        left -= len(c)
        if pr:
            pr.add(len(c), label)
    return h.hexdigest()


def loose_files(client):
    out = []
    for dp, dns, fns in os.walk(client):
        dns[:] = [d for d in dns if d.lower() not in SKIP_DIRS]
        for fn in fns:
            low = fn.lower()
            if low in SKIP_FILES or low.endswith(SKIP_EXT):
                continue
            p = os.path.join(dp, fn)
            out.append((os.path.relpath(p, client).replace(os.sep, "\\"), p))
    return sorted(out)


def read_list(text):
    """-> (version o None, [(tipo, ruta, bytes, sha)])."""
    ver, rows = None, []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            k, _, v = line[1:].partition("=")
            if k.strip().lower() == "version" and v.strip().isdigit():
                ver = int(v.strip())
            continue
        parts = line.split("|")
        if len(parts) == 4 and parts[0] in ("D", "L"):
            rows.append((parts[0], parts[1], int(parts[2]), parts[3].lower()))
    return ver, rows


def build(client, server, version=None, include_loose=True):
    """Arma repair/ en el servidor a partir del cliente sano. Reusa los archivos que ya estaban iguales."""
    from .patch import read_ini_value, sign_file
    sah_path = os.path.join(client, "data.sah")
    s = load_sah(sah_path)
    out = os.path.join(server, "repair")
    os.makedirs(out, exist_ok=True)
    old = {}
    if os.path.isfile(os.path.join(out, LIST)):
        with open(os.path.join(out, LIST), encoding="utf-8") as fh:
            old = {(k, p): (n, h) for k, p, n, h in read_list(fh.read())[1]}
    if version is None:
        v = read_ini_value(os.path.join(client, "Version.ini"), "CurrentVersion")
        version = int(v) if v and v.isdigit() else 0
    ents = list(s.root.walk_files())
    loose = loose_files(client) if include_loose else []
    pr = Progress(sum(e.size for e in ents) + sum(os.path.getsize(p) for _r, p in loose), len(ents) + len(loose))
    lines = ["#repair v1", "#version=%d" % version]
    copied = 0
    with open(s.saf, "rb") as fh:
        for e in ents:
            rel = path_str(e.parent.parts() + (e.name,))
            sha = _sha_entry(fh, e, pr, rel)
            lines.append("D|%s|%d|%s" % (rel, e.size, sha))
            dst = os.path.join(out, "data", *[raw_to_fs(x) for x in e.parent.parts()[1:] + (e.name,)])
            if old.get(("D", rel)) != (e.size, sha) or not os.path.isfile(dst) or os.path.getsize(dst) != e.size:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                fh.seek(e.offset)
                with open(dst + ".part", "wb") as o:
                    left = e.size
                    while left:
                        c = fh.read(min(1 << 20, left))
                        if not c:
                            break
                        o.write(c)
                        left -= len(c)
                os.replace(dst + ".part", dst)
                copied += 1
                fh.seek(e.offset + e.size)
            pr.file_done()
    for rel, p in loose:
        sha = _sha_file(p)
        n = os.path.getsize(p)
        lines.append("L|%s|%d|%s" % (rel, n, sha))
        dst = os.path.join(out, "loose", *rel.split("\\"))
        if old.get(("L", rel)) != (n, sha) or not os.path.isfile(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(p, dst)
            copied += 1
        pr.add(n, rel)
        pr.file_done()
    pr.finish()
    lst = os.path.join(out, LIST)
    with open(lst, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    sign_file(lst, quiet=True)
    print(tr("rp_built", out, len(ents), len(loose), copied, version))
    return lst


def check(client, data_name, rows, progress=None):
    """Lo que falta o esta distinto en el cliente: [(tipo, ruta, bytes, sha)]."""
    sah = os.path.join(client, data_name)
    s = load_sah(sah)
    idx = {path_str(e.parent.parts() + (e.name,)).upper(): e for e in s.root.walk_files()}
    bad = []
    total = sum(r[2] for r in rows)
    done = 0
    with open(s.saf, "rb") as fh:
        for kind, rel, size, sha in rows:
            if kind == "D":
                e = idx.get(rel.upper())
                ok = e is not None and e.size == size and _sha_entry(fh, e) == sha
            else:
                p = os.path.join(client, *rel.split("\\"))
                ok = os.path.isfile(p) and os.path.getsize(p) == size and _sha_file(p) == sha
            if not ok:
                bad.append((kind, rel, size, sha))
            done += size
            if progress:
                progress(done, total, rel)
    return bad


def summary(bad):
    return human(sum(r[2] for r in bad))
