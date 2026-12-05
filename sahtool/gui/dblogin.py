# -*- coding: utf-8 -*-
"""Completa los campos de conexion con la sesion abierta (la contrasena solo vive en memoria)."""
from .. import dbsession


def prefill(v, trusted):
    """v = {"server", "user", "password", "driver"} StringVar. True si habia sesion."""
    a = dbsession.args()
    if not a:
        return False
    v["server"].set(a[0])
    v["user"].set(a[1])
    v["password"].set(a[2])
    if a[3]:
        v["driver"].set(a[3])
    trusted.set(a[4])
    return True


def remember(args):
    """args = (server, user, password, driver, trusted) de una conexion que funciono."""
    dbsession.remember(*args)
