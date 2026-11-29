# -*- coding: utf-8 -*-
"""Carpeta de mods -> parche automatico.

La carpeta tiene:
    data\\        tus archivos del data.sah, con la misma estructura (Item\\Item.SData, interface\\...)
    loose\\       archivos sueltos de la carpeta del juego (game.exe, dll...)   (opcional; tambien "sueltos\\")
    delete.lst    (opcional) rutas del data.sah a borrar en el proximo parche
    notas.txt     (opcional) novedades del proximo parche (despues se guarda como notas_psNNNN.txt)
Cada vez que se publica se guarda en .sahtool_mods.json el SHA-256 de cada archivo: el proximo parche lleva solo
lo nuevo o cambiado desde entonces.
"""
import hashlib
import json
import os
import shutil
import tempfile

from .i18n import tr

STATE = ".sahtool_mods.json"
LOOSE_NAMES = ("loose", "sueltos", "soltos")


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _walk(base, kind):
    out = {}
    if not os.path.isdir(base):
        return out
    for dp, _d, fns in os.walk(base):
        for fn in fns:
            p = os.path.join(dp, fn)
            out[kind + "/" + os.path.relpath(p, base).replace(os.sep, "/")] = p
    return out


def scan(mods):
    """-> (nuevos_o_cambiados {clave: ruta}, ya_no_estan [clave], estado_nuevo)."""
    files = _walk(os.path.join(mods, "data"), "data")
    for n in LOOSE_NAMES:
        files.update(_walk(os.path.join(mods, n), "loose"))
    try:
        with open(os.path.join(mods, STATE), encoding="utf-8") as fh:
            old = json.load(fh).get("files", {})
    except (OSError, ValueError):
        old = {}
    state, changed = {}, {}
    for k, p in sorted(files.items()):
        s = _sha(p)
        state[k] = s
        if old.get(k) != s:
            changed[k] = p
    gone = sorted(k for k in old if k not in files)
    return changed, gone, state


def notes_of(mods):
    p = os.path.join(mods, "notas.txt")
    if os.path.isfile(p):
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    return ""


def publish_mods(mods, server, n=None):
    """Arma y publica el parche con lo cambiado. Devuelve el numero de parche (o None si no hay cambios)."""
    from .patch import publish, next_patch_number
    changed, gone, state = scan(mods)
    dl = os.path.join(mods, "delete.lst")
    has_del = os.path.isfile(dl) and open(dl, encoding="utf-8", errors="replace").read().strip()
    if not changed and not has_del:
        print(tr("md_none"))
        return None
    if n is None:
        n = next_patch_number(os.path.join(server, "patch"), os.path.join(server, "UpdateVersion.ini"))
    tmp = tempfile.mkdtemp(prefix="sahmods_")
    try:
        for k, p in changed.items():
            kind, rel = k.split("/", 1)
            dst = os.path.join(tmp, kind, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(p, dst)
        dd, ld = os.path.join(tmp, "data"), os.path.join(tmp, "loose")
        notes = notes_of(mods)
        publish(server, n, notes=notes or None, data_dir=dd if os.path.isdir(dd) else None,
                loose_dir=ld if os.path.isdir(ld) else None, delete=dl if has_del else None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(mods, STATE), "w", encoding="utf-8") as fh:
        json.dump({"last_patch": n, "files": state}, fh, indent=1)
    if notes_of(mods):
        os.replace(os.path.join(mods, "notas.txt"), os.path.join(mods, "notas_ps%04d.txt" % n))
    if has_del:
        os.replace(dl, os.path.join(mods, "delete_ps%04d.lst" % n))
    print(tr("md_done", n, len(changed)))
    if gone:
        print(tr("md_gone", len(gone)) + "\n  " + "\n  ".join(gone[:20]))
    return n


def mark_published(mods):
    """Toma el estado actual como ya publicado (para empezar a usar la carpeta con un cliente que ya los tiene)."""
    _c, _g, state = scan(mods)
    with open(os.path.join(mods, STATE), "w", encoding="utf-8") as fh:
        json.dump({"last_patch": None, "files": state}, fh, indent=1)
    print(tr("md_marked", len(state)))
