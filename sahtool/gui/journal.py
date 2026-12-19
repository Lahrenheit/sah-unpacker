# -*- coding: utf-8 -*-
"""Un solo historial de todo lo que cambia el programa (historial\\cambios): cada cambio guarda como estaban los
archivos antes (del data.sah o de la carpeta del servidor), y anota los cambios de la base (con su .sql para
deshacer), los borrados de NPC y los regalos. La ventana "Historial de cambios" los lista por fecha y vuelve atras
cada uno."""
import json
import os
import threading
import time

KEEP = 300
_LOCK = threading.Lock()


def folder():
    from .history import base_dir
    d = os.path.join(base_dir(), "cambios")
    os.makedirs(d, exist_ok=True)
    return d


def _log():
    return os.path.join(folder(), "cambios.jsonl")


class Entry:
    """Se arma antes de cambiar: before(...) guarda la copia de cada archivo; close() lo anota."""

    def __init__(self, kind, what):
        self.rec = {"id": time.strftime("%Y%m%d_%H%M%S") + "_%04d" % (int(time.time() * 1000) % 10000),
                    "t": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "what": what, "files": [], "undone": ""}
        self.dir = None

    def _write(self, data):
        if self.dir is None:
            self.dir = os.path.join(folder(), self.rec["id"])
            os.makedirs(self.dir, exist_ok=True)
        fn = "f%03d.bin" % len(self.rec["files"])
        with open(os.path.join(self.dir, fn), "wb") as fh:
            fh.write(data)
        return fn

    def before(self, where, path, data):
        """where = "sah" (ruta dentro del data.sah) o "disk"; data = como estaba (None = no existia)."""
        try:
            self.rec["files"].append({"where": where, "path": path,
                                      "bak": self._write(data) if data is not None else None})
        except OSError:
            pass

    def note(self, **kw):
        self.rec.update(kw)

    def close(self):
        add(self.rec)


def add(rec):
    try:
        with _LOCK:
            with open(_log(), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        _trim()
    except OSError:
        pass


def simple(kind, what, **kw):
    """Anota algo sin copias de archivos (un cambio de la base con su .sql, un regalo, un borrado de NPC)."""
    e = Entry(kind, what)
    e.note(**kw)
    e.close()


def entries():
    out = []
    try:
        with open(_log(), encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def mark_undone(rid):
    items = entries()
    for x in items:
        if x.get("id") == rid:
            x["undone"] = time.strftime("%Y-%m-%d %H:%M")
    _rewrite(items)


def _rewrite(items):
    with _LOCK:
        with open(_log() + ".tmp", "w", encoding="utf-8") as fh:
            for x in items:
                fh.write(json.dumps(x, ensure_ascii=False, default=str) + "\n")
        os.replace(_log() + ".tmp", _log())


def _trim():
    items = entries()
    if len(items) <= KEEP + 50:
        return
    import shutil
    for x in items[:-KEEP]:
        d = os.path.join(folder(), x.get("id", ""))
        if x.get("id") and os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
    _rewrite(items[-KEEP:])


def read_before(rec, f):
    if not f.get("bak"):
        return None
    with open(os.path.join(folder(), rec["id"], f["bak"]), "rb") as fh:
        return fh.read()
