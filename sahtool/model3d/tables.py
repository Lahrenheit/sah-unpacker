# -*- coding: utf-8 -*-
"""Tablas de modelos: .MON (monstruos, NPC, monturas, alas, mascotas), .ITM/.IT2 (armas) y .MLT
(piezas de armadura por raza). Solo lectura. Port de GX Studio (mon_catalog, itm_catalog,
mlt_catalog; BSD-3-Clause)."""
from dataclasses import dataclass
from struct import Struct

from .core import Cursor, decode_text

HEIGHT = Struct("<f")
BONE_EFFECT = Struct("<ii")
ABSENT = b"LOAD"
MON_FORMATS = (b"MO2", b"MO4")
MON_ANIMATIONS = ("Walk", "Run", "Jump/Atk", "Attack 2", "Attack 3", "Die", "Breath", "Damage", "Idle")
ITM_ROW = Struct("<6i")
ITM_EXTENDED = Struct("<Iffi")
ITM_BINDINGS = 16 * 2 * 32
MLT_RECORD = Struct("<3i")


def slot_text(raw):
    text = decode_text(raw)
    return "" if text.casefold() == "load" else text


def _count(reader, stride, what):
    count = reader.word()
    if count > (len(reader.data) - reader.position) // stride:
        raise ValueError("Cantidad invalida en %s (byte %d)" % (what, reader.position))
    return count


@dataclass(frozen=True)
class MonRecord:
    name: bytes
    flags: int
    animations: tuple
    waves: tuple
    effects: tuple
    parts: tuple
    height: float
    bone_effects: tuple

    @property
    def display_name(self):
        return decode_text(self.name)


class MonCatalog:
    def __init__(self, raw):
        reader = Cursor(raw)
        self.signature = reader.take(3)
        if self.signature not in MON_FORMATS:
            raise ValueError("No es una tabla MON (MO2 / MO4)")
        records = []
        for _ in range(_count(reader, 85, "MON")):
            name = reader.string()
            flags = reader.take(1)[0]
            animations = tuple(reader.string() for _ in MON_ANIMATIONS)
            waves = tuple(reader.string() for _ in range(4))
            effects = tuple(reader.string() for _ in range(5 if self.signature == b"MO4" else 4))
            parts = tuple((reader.string(), reader.string()) for _ in range(_count(reader, 8, "MON")))
            height = HEIGHT.unpack(reader.take(4))[0]
            bones = tuple(BONE_EFFECT.unpack(reader.take(8)) for _ in range(_count(reader, 8, "MON")))
            records.append(MonRecord(name, flags, animations, waves, effects, parts, height, bones))
        if reader.position != len(raw):
            raise ValueError("Bytes de mas despues de los registros MON (byte %d)" % reader.position)
        self.records = tuple(records)


@dataclass(frozen=True)
class TableRow:
    mesh: int = -1
    texture: int = -1
    glow: int = -1
    alpha: int = 0          # 0 = recorte por alfa


def name_at(names, index):
    return decode_text(names[index]) if 0 <= index < len(names) else ""


class ItmCatalog:
    """Armas: Item\\NN.ITM (NN = tipo de item). Fila = campo Model del item."""
    def __init__(self, raw):
        reader = Cursor(raw)
        self.signature = reader.take(3)
        if self.signature not in (b"ITM", b"IT2"):
            raise ValueError("No es una tabla ITM / IT2")
        self.meshes, self.textures = (tuple(reader.string() for _ in range(_count(reader, 4, "ITM"))) for _ in range(2))
        binding = ITM_BINDINGS if self.signature == b"IT2" else 0
        rows = []
        for _ in range(_count(reader, ITM_ROW.size + binding, "ITM")):
            mesh, texture, glow, _param, variant, param2 = ITM_ROW.unpack(reader.take(ITM_ROW.size))
            if variant not in (0, 1):
                raise ValueError("Registro ITM con formato %d no soportado" % variant)
            alpha = ITM_EXTENDED.unpack(reader.take(ITM_EXTENDED.size))[-1] if variant else param2
            reader.take(binding)
            rows.append(TableRow(mesh, texture, glow, alpha))
        self.records = tuple(rows)


class MltCatalog:
    """Armaduras: Character\\<Raza>\\<arquetipo>_<parte>.MLT. Fila = campo Model del item."""
    def __init__(self, raw):
        reader = Cursor(raw)
        self.signature = reader.take(3)
        if self.signature not in (b"MLT", b"ML2"):
            raise ValueError("No es una tabla MLT")
        self.meshes, self.textures = (tuple(reader.string() for _ in range(_count(reader, 4, "MLT"))) for _ in range(2))
        rows = []
        for _ in range(_count(reader, 12, "MLT")):
            mesh, texture, alpha = MLT_RECORD.unpack(reader.take(12))
            rows.append(TableRow(mesh, texture, -1, alpha))
        self.records = tuple(rows)
