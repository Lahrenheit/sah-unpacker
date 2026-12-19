# -*- coding: utf-8 -*-
"""Escaleras: el .svmap del servidor lista un punto por cada escalera, y tiene que coincidir con los objetos del
grupo Objects del .wld del cliente (los modelos de escalera), en el mismo orden. Si se agrega o mueve una escalera
en el .wld y no en el .svmap, el personaje no puede subir.

En los datos oficiales (comparados mapa por mapa) el punto del .svmap es la posicion del objeto, tal cual. La idea
de editar las dos cosas juntas es de GX Studio (wld_ladders, BSD-3-Clause), que en su servidor usa la base del
modelo; aca se sigue lo que hacen los archivos originales."""


def ladder_points(wld):
    """Puntos que deberia tener el .svmap: la posicion de cada objeto del grupo Objects, en orden."""
    return [tuple(float(v) for v in o["Pos"]) for o in wld.instances.get("Objects", [])]


def compare(server, client, tol=0.01):
    """(iguales, distintos): cuantas escaleras coinciden en el mismo orden (a tol unidades)."""
    same = sum(1 for a, b in zip(server, client) if max(abs(float(x) - float(y)) for x, y in zip(a, b)) <= tol)
    return same, max(len(server), len(client)) - same
