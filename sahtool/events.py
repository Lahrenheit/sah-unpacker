# -*- coding: utf-8 -*-
"""Eventos temporales (Navidad, Halloween...): todo lo del evento junto, con su parche de inicio y su vuelta atras.

<servidor>\\eventos\\<nombre>\\
    evento.json      nombre, fechas, estado (preparado / activo / terminado) y parches publicados
    data\\  loose\\    archivos del evento (misma estructura que una carpeta de mods)
    notas.txt        novedades del parche de inicio;  notas_fin.txt: las del parche de fin
    inicio.sql  fin.sql   cambios en la base al empezar y al terminar (opcional: drops, Cash...)
    revert\\          se arma al empezar, con los archivos originales del cliente (y delete.lst con los nuevos)
"""
import datetime
import json
import os
import re
import shutil

from .archive import load_sah, path_str
from .i18n import tr
from .util import raw_to_fs

EV_DIR = "eventos"


def slug(name):
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip()).strip("_")
    return s or "evento"


def folder(server, name):
    return os.path.join(server, EV_DIR, slug(name))


def load(path):
    with open(os.path.join(path, "evento.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    d["_path"] = path
    return d


def save(ev):
    d = {k: v for k, v in ev.items() if not k.startswith("_")}
    with open(os.path.join(ev["_path"], "evento.json"), "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1, ensure_ascii=False)


def list_events(server):
    base = os.path.join(server, EV_DIR)
    out = []
    if os.path.isdir(base):
        for n in sorted(os.listdir(base)):
            p = os.path.join(base, n)
            if os.path.isfile(os.path.join(p, "evento.json")):
                try:
                    out.append(load(p))
                except (OSError, ValueError):
                    pass
    return out


def _write(path, text):
    if text and text.strip():
        with open(path, "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(text.strip() + "\n")
    elif os.path.exists(path):
        os.remove(path)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def create(server, name, start, end, src=None, notes="", notes_end="", sql_start="", sql_end=""):
    p = folder(server, name)
    os.makedirs(p, exist_ok=True)
    if src:
        for sub in ("data", "loose", "sueltos"):
            s = os.path.join(src, sub)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(p, "loose" if sub == "sueltos" else sub), dirs_exist_ok=True)
    for sub in ("data", "loose"):
        os.makedirs(os.path.join(p, sub), exist_ok=True)
    _write(os.path.join(p, "notas.txt"), notes)
    _write(os.path.join(p, "notas_fin.txt"), notes_end)
    _write(os.path.join(p, "inicio.sql"), sql_start)
    _write(os.path.join(p, "fin.sql"), sql_end)
    ev = {"name": name, "start": start, "end": end, "status": "preparado", "created":
          datetime.date.today().isoformat(), "_path": p}
    if os.path.isfile(os.path.join(p, "evento.json")):
        old = load(p)
        for k in ("status", "start_patch", "end_patch", "created"):
            if k in old:
                ev[k] = old[k]
    save(ev)
    return ev


def _files(base):
    out = []
    for dp, _d, fns in os.walk(base):
        for fn in fns:
            out.append(os.path.relpath(os.path.join(dp, fn), base).replace(os.sep, "\\"))
    return sorted(out)


def build_revert(ev, sah_path):
    """revert\\ con los originales del cliente para cada archivo del evento; los nuevos van a delete.lst."""
    p = ev["_path"]
    rv = os.path.join(p, "revert")
    shutil.rmtree(rv, ignore_errors=True)
    os.makedirs(rv)
    s = load_sah(sah_path)
    idx = {path_str(e.parent.parts() + (e.name,)).upper(): e for e in s.root.walk_files()}
    new, kept, loose_new = [], 0, []
    with open(s.saf, "rb") as fh:
        for rel in _files(os.path.join(p, "data")):
            e = idx.get(rel.upper())
            if e is None:
                new.append(rel)
                continue
            dst = os.path.join(rv, "data", *[raw_to_fs(x) for x in e.parent.parts()[1:] + (e.name,)])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            fh.seek(e.offset)
            with open(dst, "wb") as o:
                o.write(fh.read(e.size))
            kept += 1
    client = os.path.dirname(os.path.abspath(sah_path))
    for rel in _files(os.path.join(p, "loose")):
        src = os.path.join(client, *rel.split("\\"))
        if os.path.isfile(src):
            dst = os.path.join(rv, "loose", *rel.split("\\"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
        else:
            loose_new.append(rel)
    if new:
        with open(os.path.join(rv, "delete.lst"), "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write("\n".join(new) + "\n")
    return kept, new, loose_new


def start(server, ev, sah_path):
    """Arma la vuelta atras y publica el parche del evento. Devuelve el numero de parche."""
    from .patch import publish, next_patch_number
    p = ev["_path"]
    if not _files(os.path.join(p, "data")) and not _files(os.path.join(p, "loose")):
        raise SystemExit(tr("ev_empty", p))
    kept, new, loose_new = build_revert(ev, sah_path)
    n = next_patch_number(os.path.join(server, "patch"), os.path.join(server, "UpdateVersion.ini"))
    dd, ld = os.path.join(p, "data"), os.path.join(p, "loose")
    publish(server, n, notes=read(os.path.join(p, "notas.txt")) or None,
            data_dir=dd if _files(dd) else None, loose_dir=ld if _files(ld) else None)
    ev.update(status="activo", start_patch=n, started=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    save(ev)
    print(tr("ev_started", ev["name"], n, kept, len(new)))
    if loose_new:
        print(tr("ev_loose_new", len(loose_new)) + "\n  " + "\n  ".join(loose_new[:10]))
    return n


def finish(server, ev):
    """Publica el parche que deja el cliente como antes del evento. Devuelve el numero de parche."""
    from .patch import publish, next_patch_number
    rv = os.path.join(ev["_path"], "revert")
    if not os.path.isdir(rv):
        raise SystemExit(tr("ev_norevert"))
    n = next_patch_number(os.path.join(server, "patch"), os.path.join(server, "UpdateVersion.ini"))
    dd, ld, dl = os.path.join(rv, "data"), os.path.join(rv, "loose"), os.path.join(rv, "delete.lst")
    if not _files(dd) and not _files(ld) and not os.path.isfile(dl):
        raise SystemExit(tr("ev_norevert"))
    publish(server, n, notes=read(os.path.join(ev["_path"], "notas_fin.txt")) or None,
            data_dir=dd if _files(dd) else None, loose_dir=ld if _files(ld) else None,
            delete=dl if os.path.isfile(dl) else None)
    ev.update(status="terminado", end_patch=n, ended=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    save(ev)
    print(tr("ev_finished", ev["name"], n))
    return n


def due(ev, today=None):
    """'start' si hay que empezarlo, 'end' si hay que terminarlo, o None (segun las fechas)."""
    today = today or datetime.date.today().isoformat()
    if ev.get("status") == "preparado" and ev.get("start") and ev["start"] <= today:
        return "start"
    if ev.get("status") == "activo" and ev.get("end") and ev["end"] <= today:
        return "end"
    return None
