# -*- coding: utf-8 -*-
"""Mapas .WLD de Shaiya (world\\NN.wld): lectura y escritura exacta.

Formato segun Parsec (Wld.cs, MIT). Campos de 256 bytes (String256) se guardan con sus bytes originales:
si no se editan, el archivo vuelve a quedar identico byte a byte.

  "FLD\\0" o "DUN\\0"
  FLD: u32 MapSize, alturas (MapSize/2+1)^2 x u16, mapa de texturas (MapSize/2+1)^2 x u8, capas de terreno
  nombre del layout (256)
  edificios, shapes, arboles, pasto, VAni 1, VAni 2, dungeon: [nombres 256] + [instancias]
  MAni: nombres + instancias; archivo de efectos (256) + efectos; 3 x i32
  objetos: nombres + instancias; musica: nombres + zonas; sonidos: nombres
  zonas, sonidos, zonas sin monstruos, portales, spawns, areas con nombre, NPCs (con recorrido)
  FLD: cielo, nubes 1, nubes 2 (256 c/u)
  2 colores sin uso, color de niebla (3 x f32), niebla inicio, niebla fin
"""
import struct

ASSET_GROUPS = ("Buildings", "Shapes", "Trees", "Grass", "VAni1", "VAni2", "Dungeon")
GROUP_FOLDERS = {"Buildings": ("Entity/Building",), "Shapes": ("Entity/Shape",), "Trees": ("Entity/Tree",),
                 "Grass": ("Entity/Grass",), "VAni1": ("Entity/VAni",), "VAni2": ("Entity/VAni",),
                 "Dungeon": ("World/Dungeon",), "Objects": ("Entity/Object", "Entity/Shape")}
FACTIONS = {0: "Light", 1: "Fury", 2: "Any"}


class S256:
    """Texto de 256 bytes; conserva los bytes originales si no se cambia."""
    __slots__ = ("raw",)

    def __init__(self, raw=b"\0" * 256):
        self.raw = raw

    @property
    def text(self):
        return self.raw.split(b"\0", 1)[0].decode("cp1252", "replace")

    def set(self, value):
        if value == self.text:
            return
        b = value.encode("cp1252", "replace")[:255]
        self.raw = b + b"\0" * (256 - len(b))

    def __str__(self):
        return self.text


class _R:
    def __init__(self, d):
        self.d, self.p = d, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError("WLD incompleto en 0x%X" % self.p)
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u(self, fmt):
        st = struct.Struct("<" + fmt)
        v = st.unpack_from(self.d, self.p)
        self.p += st.size
        return v if len(v) > 1 else v[0]

    def count(self, stride=1):
        n = self.u("i")
        if n < 0 or n * stride > len(self.d) - self.p:
            raise ValueError("cantidad invalida (%d) en 0x%X" % (n, self.p - 4))
        return n

    def s256(self):
        return S256(self.take(256))

    def vec(self):
        return list(self.u("3f"))

    def box(self):
        return self.vec() + self.vec()


class Wld:
    def __init__(self, data):
        r = _R(data)
        self.kind = r.take(4)
        if self.kind not in (b"FLD\0", b"DUN\0"):
            raise ValueError("No es un .wld (falta FLD / DUN)")
        self.field = self.kind == b"FLD\0"
        self.map_size = 0
        self.heights = self.textures = b""
        self.layers = []
        if self.field:
            self.map_size = r.u("I")
            n = int(self.map_size // 2 + 1) ** 2
            self.heights = r.take(n * 2)
            self.textures = r.take(n)
            for _ in range(r.count(260)):
                self.layers.append({"Texture": r.s256(), "TileSize": r.u("f"), "WalkSound": r.s256()})
        self.layout = r.s256()
        self.assets, self.instances = {}, {}
        for g in ASSET_GROUPS:
            self.assets[g] = [r.s256() for _ in range(r.count(256))]
            self.instances[g] = [self._obj(r) for _ in range(r.count(40))]
        self.mani_assets = [r.s256() for _ in range(r.count(256))]
        self.mani = []
        for _ in range(r.count(44)):
            b, m = r.u("2i")
            self.mani.append({"Building": b, "Mani": m, "Pos": r.vec(), "Fwd": r.vec(), "Up": r.vec()})
        self.effect_file = r.s256()
        self.effects = []
        for _ in range(r.count(40)):
            self.effects.append({"Pos": r.vec(), "Fwd": r.vec(), "Up": r.vec(), "Effect": r.u("i")})
        self.unknown = r.u("3i")
        self.assets["Objects"] = [r.s256() for _ in range(r.count(256))]
        self.instances["Objects"] = [self._obj(r) for _ in range(r.count(40))]
        self.music_assets = [r.s256() for _ in range(r.count(256))]
        self.music = []
        for _ in range(r.count(36)):
            box = r.box()
            rad = r.u("f")
            mid, unk = r.u("2i")
            self.music.append({"Box": box, "Radius": rad, "Music": mid, "Unknown": unk})
        self.sound_assets = [r.s256() for _ in range(r.count(256))]
        self.zones = []
        for _ in range(r.count(28)):
            box = r.box()
            self.zones.append({"Box": box, "Ids": [r.u("i") for _ in range(r.count(4))]})
        self.sounds = []
        for _ in range(r.count(20)):
            sid = r.u("i")
            self.sounds.append({"Sound": sid, "Pos": r.vec(), "Radius": r.u("f")})
        self.no_mob = []
        for _ in range(r.count(28)):
            box = r.box()
            self.no_mob.append({"Box": box, "Radius": r.u("f")})
        self.portals = []
        for _ in range(r.count(556)):            # caja 24 + radio 4 + 2 textos 512 + 4 + destino 12
            box = r.box()
            rad = r.u("f")
            t1, t2 = r.s256(), r.s256()
            mp, fac, unk = r.u("BhB")
            self.portals.append({"Box": box, "Radius": rad, "Text1": t1, "Text2": t2, "Map": mp, "Faction": fac,
                                 "Unknown": unk, "Dest": r.vec()})
        self.spawns = []
        for _ in range(r.count(40)):
            u1 = r.u("i")
            box = r.box()
            rad = r.u("f")
            fac, u3 = r.u("2i")
            self.spawns.append({"Unknown1": u1, "Box": box, "Radius": rad, "Faction": fac, "Unknown3": u3})
        self.areas = []
        for _ in range(r.count(548)):
            box = r.box()
            rad = r.u("f")
            t1, t2 = r.s256(), r.s256()
            mode, unk = r.u("2i")
            self.areas.append({"Box": box, "Radius": rad, "Text1": t1, "Text2": t2, "Mode": mode, "Unknown": unk})
        self.npcs = []
        left = r.u("i")                      # NPCs + puntos de recorrido
        while left > 0:
            t, tid = r.u("2i")
            pos = r.vec()
            ori = r.u("f")
            patrol = [r.vec() for _ in range(r.count(12))]
            self.npcs.append({"Type": t, "TypeId": tid, "Pos": pos, "Orientation": ori, "Patrol": patrol})
            left -= 1 + len(patrol)
        self.sky = self.cloud1 = self.cloud2 = None
        if self.field:
            self.sky, self.cloud1, self.cloud2 = r.s256(), r.s256(), r.s256()
        self.colors = [list(r.u("3f")) for _ in range(3)]          # sin uso, sin uso, niebla
        self.fog_start, self.fog_end = r.u("2f")
        self.tail = data[r.p:]                                       # por si algun cliente agrega algo

    @staticmethod
    def _obj(r):
        idx = r.u("i")
        return {"Asset": idx, "Pos": r.vec(), "Fwd": r.vec(), "Up": r.vec()}

    # ------------------------------------------------------------ escritura
    def to_bytes(self):
        o = bytearray(self.kind)
        P = lambda fmt, *v: o.extend(struct.pack("<" + fmt, *v))  # noqa: E731

        def names(lst):
            P("i", len(lst))
            for s in lst:
                o.extend(s.raw)

        def objs(lst):
            P("i", len(lst))
            for x in lst:
                P("i3f3f3f", x["Asset"], *x["Pos"], *x["Fwd"], *x["Up"])
        if self.field:
            n = int(self.map_size // 2 + 1) ** 2
            if len(self.heights) != n * 2 or len(self.textures) != n:
                raise ValueError("El mapa de alturas / texturas no coincide con el tamano del mapa")
            P("I", self.map_size)
            o.extend(self.heights)
            o.extend(self.textures)
            P("i", len(self.layers))
            for L in self.layers:
                o.extend(L["Texture"].raw)
                P("f", L["TileSize"])
                o.extend(L["WalkSound"].raw)
        o.extend(self.layout.raw)
        for g in ASSET_GROUPS:
            names(self.assets[g])
            objs(self.instances[g])
        names(self.mani_assets)
        P("i", len(self.mani))
        for m in self.mani:
            P("2i3f3f3f", m["Building"], m["Mani"], *m["Pos"], *m["Fwd"], *m["Up"])
        o.extend(self.effect_file.raw)
        P("i", len(self.effects))
        for e in self.effects:
            P("3f3f3fi", *e["Pos"], *e["Fwd"], *e["Up"], e["Effect"])
        P("3i", *self.unknown)
        names(self.assets["Objects"])
        objs(self.instances["Objects"])
        names(self.music_assets)
        P("i", len(self.music))
        for m in self.music:
            P("6ff2i", *m["Box"], m["Radius"], m["Music"], m["Unknown"])
        names(self.sound_assets)
        P("i", len(self.zones))
        for z in self.zones:
            P("6fi", *z["Box"], len(z["Ids"]))
            for i in z["Ids"]:
                P("i", i)
        P("i", len(self.sounds))
        for s in self.sounds:
            P("i3ff", s["Sound"], *s["Pos"], s["Radius"])
        P("i", len(self.no_mob))
        for z in self.no_mob:
            P("6ff", *z["Box"], z["Radius"])
        P("i", len(self.portals))
        for p in self.portals:
            P("6ff", *p["Box"], p["Radius"])
            o.extend(p["Text1"].raw)
            o.extend(p["Text2"].raw)
            P("BhB3f", p["Map"], p["Faction"], p["Unknown"], *p["Dest"])
        P("i", len(self.spawns))
        for s in self.spawns:
            P("i6ff2i", s["Unknown1"], *s["Box"], s["Radius"], s["Faction"], s["Unknown3"])
        P("i", len(self.areas))
        for a in self.areas:
            P("6ff", *a["Box"], a["Radius"])
            o.extend(a["Text1"].raw)
            o.extend(a["Text2"].raw)
            P("2i", a["Mode"], a["Unknown"])
        P("i", sum(1 + len(n["Patrol"]) for n in self.npcs))
        for n in self.npcs:
            P("2i3ff", n["Type"], n["TypeId"], *n["Pos"], n["Orientation"])
            P("i", len(n["Patrol"]))
            for v in n["Patrol"]:
                P("3f", *v)
        if self.field:
            for s in (self.sky, self.cloud1, self.cloud2):
                o.extend(s.raw)
        for c in self.colors:
            P("3f", *c)
        P("2f", self.fog_start, self.fog_end)
        o.extend(self.tail)
        return bytes(o)

    # ------------------------------------------------------------ alturas / texturas
    @property
    def grid(self):
        """Lado de la grilla de alturas (MapSize/2 + 1)."""
        return int(self.map_size // 2 + 1) if self.field else 0

    def height_at(self, x, z):
        """Altura del terreno en (x, z) del mundo (None en dungeons o fuera del mapa)."""
        n = self.grid
        if not n:
            return None
        gx, gz = x / 2.0, z / 2.0
        if not (0 <= gx <= n - 1 and 0 <= gz <= n - 1):
            return None
        i, j = min(int(gx), n - 2), min(int(gz), n - 2)
        fx, fz = gx - i, gz - j
        h = lambda a, b: struct.unpack_from("<H", self.heights, (b * n + a) * 2)[0]  # noqa: E731
        v = (h(i, j) * (1 - fx) * (1 - fz) + h(i + 1, j) * fx * (1 - fz) + h(i, j + 1) * (1 - fx) * fz
             + h(i + 1, j + 1) * fx * fz)
        return v * HEIGHT_SCALE + HEIGHT_OFFSET

    def extent(self):
        """Tamano a dibujar: MapSize en campos; en dungeons, lo que ocupan los objetos."""
        if self.field and self.map_size:
            return float(self.map_size)
        m = 0.0
        for g in self.instances.values():
            for x in g:
                m = max(m, abs(x["Pos"][0]), abs(x["Pos"][2]))
        for n in self.npcs:
            m = max(m, abs(n["Pos"][0]), abs(n["Pos"][2]))
        for lst in (self.portals, self.spawns, self.areas, self.music, self.no_mob):
            for it in lst:
                m = max(m, abs(it["Box"][3]), abs(it["Box"][5]), abs(it["Box"][0]), abs(it["Box"][2]))
        return max(64.0, m * 1.08)


# Altura del terreno = valor / 50 - 200 (medido con los NPC y arboles de los mapas 0, 1 y 2: error < 0.15)
HEIGHT_SCALE = 0.02
HEIGHT_OFFSET = -200.0


def height_to_value(y):
    return max(0, min(65535, int(round((y - HEIGHT_OFFSET) / HEIGHT_SCALE))))
