# -*- coding: utf-8 -*-
"""Mapas del servidor .svmap (PSM_Client\\...\\Map\\NN.svmap): lectura y escritura exacta.

Formato segun Parsec (Svmap.cs, MIT) y GX Studio (svmap.py, BSD-3):
  i32 MapSize, mascara de paso (MapSize*MapSize bits: 1 = no se puede pasar), i32 CellSize
  escaleras [x y z]
  areas de monstruos [caja 6f, [MobId u32, Cantidad u32]]
  NPC [Tipo i32, Id i32, puntos [x y z giro]]
  portales [x y z, faccion/id i32, nivel min u16, nivel max u16, mapa u32, destino x y z]
  zonas de aparicion [cantidad de cajas i32, faccion i32, otro i32, cajas 6f]
  areas con nombre [caja 6f, id1 i32, id2 i32]
"""
import struct

FACTIONS = {0: "Light", 1: "Fury", 2: "Any"}


class _R:
    def __init__(self, d):
        self.d, self.p = d, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError("svmap incompleto en 0x%X" % self.p)
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u(self, fmt):
        st = struct.Struct("<" + fmt)
        v = st.unpack_from(self.d, self.p)
        self.p += st.size
        return list(v) if len(v) > 1 else v[0]

    def count(self, stride):
        n = self.u("i")
        if n < 0 or n * stride > len(self.d) - self.p:
            raise ValueError("cantidad invalida (%d) en 0x%X" % (n, self.p - 4))
        return n


class Svmap:
    def __init__(self, data):
        r = _R(data)
        self.size = r.u("i")
        if not 0 < self.size <= 8192:
            raise ValueError("Tamano de mapa invalido: %d" % self.size)
        self.mask = r.take(self.size * self.size // 8)
        self.cell_size = r.u("i")
        self.ladders = [{"Pos": r.u("3f")} for _ in range(r.count(12))]
        self.monsters = []
        for _ in range(r.count(28)):
            box = r.u("6f")
            self.monsters.append({"Box": box, "Mobs": [r.u("2I") for _ in range(r.count(8))]})
        self.npcs = []
        for _ in range(r.count(12)):
            t, i = r.u("2i")
            pts = [r.u("4f") for _ in range(r.count(16))]
            first = pts[0] if pts else [0.0, 0.0, 0.0, 0.0]
            self.npcs.append({"Type": t, "TypeId": i, "Pos": first[:3], "Orientation": first[3],
                              "Patrol": pts[1:], "_empty": not pts})
        self.portals = []
        for _ in range(r.count(36)):
            pos = r.u("3f")
            fac, lo, hi, mp = r.u("iHHI")
            self.portals.append({"Pos": pos, "Faction": fac, "MinLevel": lo, "MaxLevel": hi, "Map": mp,
                                 "Dest": r.u("3f")})
        self.spawns = []
        for _ in range(r.count(12)):
            n, fac, aux = r.u("3i")
            if n < 0 or n * 24 > len(data) - r.p:
                raise ValueError("zona de aparicion invalida en 0x%X" % r.p)
            boxes = [r.u("6f") for _ in range(n)]
            self.spawns.append({"Faction": fac, "Aux": aux, "Box": boxes[0] if boxes else [0.0] * 6,
                                "More": boxes[1:], "_empty": not boxes})
        self.areas = [dict(zip(("Box", "Id1", "Id2"), (r.u("6f"),) + tuple(r.u("2i"))))
                      for _ in range(r.count(32))]
        self.tail = data[r.p:]

    def to_bytes(self):
        o = bytearray(struct.pack("<i", self.size))
        P = lambda fmt, *v: o.extend(struct.pack("<" + fmt, *v))  # noqa: E731
        if len(self.mask) != self.size * self.size // 8:
            raise ValueError("La mascara no coincide con el tamano del mapa")
        o.extend(self.mask)
        P("i", self.cell_size)
        P("i", len(self.ladders))
        for x in self.ladders:
            P("3f", *x["Pos"])
        P("i", len(self.monsters))
        for m in self.monsters:
            P("6f", *m["Box"])
            P("i", len(m["Mobs"]))
            for mob, cnt in m["Mobs"]:
                P("2I", mob, cnt)
        P("i", len(self.npcs))
        for n in self.npcs:
            pts = [] if n.get("_empty") else [list(n["Pos"]) + [n["Orientation"]]] + [list(p) for p in n["Patrol"]]
            P("2ii", n["Type"], n["TypeId"], len(pts))
            for p in pts:
                P("4f", *p)
        P("i", len(self.portals))
        for p in self.portals:
            P("3fiHHI3f", *p["Pos"], p["Faction"], p["MinLevel"], p["MaxLevel"], p["Map"], *p["Dest"])
        P("i", len(self.spawns))
        for s in self.spawns:
            boxes = [] if s.get("_empty") else [s["Box"]] + s["More"]
            P("3i", len(boxes), s["Faction"], s["Aux"])
            for b in boxes:
                P("6f", *b)
        P("i", len(self.areas))
        for a in self.areas:
            P("6f2i", *a["Box"], a["Id1"], a["Id2"])
        o.extend(self.tail)
        return bytes(o)

    def walk_image(self):
        """Imagen (norte arriba) de la mascara: claro = se puede caminar, oscuro = bloqueado."""
        import numpy as np
        n = self.size
        bits = np.unpackbits(np.frombuffer(self.mask, np.uint8), bitorder="little")[:n * n].reshape(n, n)
        img = np.where(bits[:, :, None] == 1, np.array((38, 42, 50), np.uint8), np.array((120, 128, 118), np.uint8))
        return np.ascontiguousarray(img[::-1])
