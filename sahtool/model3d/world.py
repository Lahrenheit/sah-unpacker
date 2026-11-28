# -*- coding: utf-8 -*-
"""Modelos del mundo: .SMOD (estaticos) y .VANI (animados por vertices).
Port de GX Studio (world_assets.py, BSD-3-Clause)."""
from dataclasses import dataclass
from struct import Struct

import numpy as np

from .core import Cursor, ModelFormatError

WORLD_VERTEX = np.dtype([("position", "<f4", 3), ("normal", "<f4", 3), ("bone", "<i4"), ("uv", "<f4", 2)])


@dataclass(frozen=True, eq=False)
class WorldPart:
    texture: str
    vertices: np.ndarray        # (frames, n) de WORLD_VERTEX
    faces: np.ndarray


def faces(reader):
    return np.frombuffer(reader.take(reader.count(6) * 6), dtype="<u2").reshape(-1, 3)


def vertices(reader, frames=1):
    count = reader.count(WORLD_VERTEX.itemsize * frames)
    return np.frombuffer(reader.take(count * frames * WORLD_VERTEX.itemsize),
                         dtype=WORLD_VERTEX).reshape(frames, count)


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
