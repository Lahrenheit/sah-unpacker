# -*- coding: utf-8 -*-
"""Sesion de la base (SQL Server) mientras el programa esta abierto, como shStudio: te conectas una vez
y el editor, el panel GM, la tarjeta de item, "Ejecutar SQL" e "Importar de la base" la usan sin
volver a pedir la contrasena. La contrasena queda SOLO en memoria: nunca se escribe en disco."""
import threading

_S = {"args": None, "ok": False}
_listeners = []
_lock = threading.Lock()


def remember(server, user, password, driver="", trusted=False):
    """Guardar (en memoria) los datos de una conexion que funciono."""
    with _lock:
        _S["args"] = (str(server).strip(), user or "", password or "", driver or "", bool(trusted))
        _S["ok"] = True
    _notify()


def forget():
    with _lock:
        _S["args"], _S["ok"] = None, False
    _notify()


def args():
    """(server, user, password, driver, trusted) o None."""
    return _S["args"]


def active():
    return bool(_S["args"] and _S["ok"])


def label():
    a = _S["args"]
    if not a:
        return ""
    return ("%s (Windows)" % a[0]) if a[4] else "%s@%s" % (a[1], a[0])


def same_login(server, user):
    a = _S["args"]
    return bool(a) and a[0].lower() == str(server).strip().lower() and (a[4] or a[1] == user)


def password_for(server, user):
    """Contrasena de la sesion si el servidor y el usuario son los mismos ('' si no)."""
    return _S["args"][2] if same_login(server, user) else ""


def connect(database="master", timeout=10):
    """Conexion nueva con los datos de la sesion. ValueError si no hay sesion."""
    a = _S["args"]
    if not a:
        raise ValueError("no session")
    from .sdata import sql
    return sql.connect(a[0], a[1], a[2], database, a[3] or None, a[4], timeout=timeout)


def on_change(cb):
    _listeners.append(cb)


def _notify():
    for cb in list(_listeners):
        try:
            cb()
        except Exception:  # noqa - una ventana cerrada no corta a las demas
            pass
