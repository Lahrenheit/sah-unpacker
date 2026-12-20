# -*- coding: utf-8 -*-
"""Modelos del mundo: .SMOD (estaticos), .VANI (animados por vertices), .DG (mazmorras, octree),
.WTR (agua: cuadros de textura) y .MANI (rotacion de un objeto del mapa).
Port de GX Studio (world_assets.py, BSD-3-Clause)."""
from dataclasses import dataclass
from math import isfinite
from struct import Struct

import numpy as np

from .core import Cursor, ModelFormatError, decode_text

I32 = Struct("<i")

WORLD_VERTEX = np.dtype([("position", "<f4", 3), ("normal", "<f4", 3), ("bone", "<i4"), ("uv", "<f4", 2)])


@dataclass(frozen=True, eq=False)
class WorldPart:
    texture: str
    vertices: np.ndarray        # (frames, n) de WORLD_VERTEX
    faces: np.ndarray


def faces(reader):
    return np.frombuffer(reader.take(reader.count(6) * 6), dtype="<u2").reshape(-1, 3)


DUNGEON_VERTEX = np.dtype(WORLD_VERTEX.descr + [("uv2", "<f4", 2)])


def vertices(reader, frames=1, dtype=WORLD_VERTEX):
    count = reader.count(dtype.itemsize * frames)
    return np.frombuffer(reader.take(count * frames * dtype.itemsize), dtype=dtype).reshape(frames, count)


def read_smod(raw):
    reader = Cursor(raw)
    reader.take(40)
    parts = []
    for _ in range(reader.count(12)):
        texture = reader.name()
        points = vertices(reader)
        parts.append(WorldPart(texture, points, faces(reader)))
    return tuple(parts)


def read_vani(raw):
    reader = Cursor(raw)
    reader.take(40)
    count, frame_count, interval = reader.unpack(Struct("<3i"))
    if not 0 <= count <= min(65536, (len(raw) - reader.offset) // 12) or not 1 <= frame_count <= 65536:
        raise ModelFormatError("VANI con cantidad de mallas o cuadros invalida")
    parts = []
    for _ in range(count):
        texture = reader.name()
        triangles = faces(reader)
        parts.append(WorldPart(texture, vertices(reader, frame_count), triangles))
    return tuple(parts), interval if interval > 0 else 1000 / 30


def read_dg(raw):
    """Mazmorra .DG: texturas de 256 bytes y un octree de grupos de mallas (con mapa de luz)."""
    reader = Cursor(raw)
    reader.take(24)
    textures = tuple(decode_text(reader.take(256)) for _ in range(reader.count(256)))
    lightmaps = reader.unpack(I32)[0]
    parts = []

    def node(depth):
        if depth > 32:
            raise ModelFormatError("Octree del DG demasiado profundo")
        reader.take(60)
        for _ in range(reader.count(8)):
            ti = reader.unpack(I32)[0]
            texture = textures[ti] if 0 <= ti < len(textures) else ""
            for _ in range(reader.count(12)):
                reader.unpack(I32)                                  # mapa de luz
                points = vertices(reader, 1, DUNGEON_VERTEX)
                parts.append(WorldPart(texture, points, faces(reader)))
        if reader.unpack(I32)[0] == 1:                              # malla de colision
            reader.take(reader.count(12) * 12)
            reader.take(reader.count(6) * 6)
        for _ in range(8):
            if reader.unpack(I32)[0] > 0:
                node(depth + 1)

    if reader.unpack(I32)[0] > 0:
        node(0)
    return tuple(parts), textures, lightmaps


def read_wtr(raw):
    """Agua .WTR: tamano del cuadro, color ARGB, ms por cuadro y las texturas de la animacion."""
    reader = Cursor(raw)
    scale, color, interval = reader.unpack(Struct("<fIi"))
    if not isfinite(scale) or scale <= 0 or interval < 0:
        raise ModelFormatError("Agua con tamano o intervalo invalido")
    count = reader.count(256)
    names = tuple(decode_text(reader.take(256)) for _ in range(count))
    reader.finish()
    return scale, color, interval, names


def read_mani(raw):
    """.MANI: (eje x, y, z), velocidad (rad/s) de la rotacion de un objeto del mapa."""
    reader = Cursor(raw)
    if reader.unpack(I32)[0] != 33:
        raise ModelFormatError("Version de MANI desconocida")
    reader.take(56)
    enabled, x, y, z, rate = reader.unpack(Struct("<i4f"))
    if not all(map(isfinite, (x, y, z, rate))):
        raise ModelFormatError("Rotacion invalida en el MANI")
    return (x, y, z), rate * 30 if enabled else 0.0


def water_quad(scale):
    """Un cuadro de agua plano para mostrar una textura del .WTR."""
    v = np.zeros((1, 4), dtype=WORLD_VERTEX)
    h = scale / 2.0
    v["position"][0] = ((-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h))
    v["normal"][0] = (0, 1, 0)
    v["uv"][0] = ((0, 0), (1, 0), (1, 1), (0, 1))
    return v, np.array(((0, 1, 2), (0, 2, 3)), dtype="<u2")
