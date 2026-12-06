# -*- coding: utf-8 -*-
"""SafeZones.INI del servidor (zonas seguras: cuadrilateros por mapa donde una faccion no puede ser atacada),
como el editor de GX Studio (safe_zones.py, BSD-3-Clause). Formato de cada seccion:

    [Nombre]
    Map = 0
    ProtectedFaction = Light | Fury | Both
    Vertices = (x1, z1) (x2, z2) (x3, z3) (x4, z4)

Al guardar solo se reescriben las secciones que cambiaron; comentarios y el resto del archivo quedan igual.
No todos los servidores usan este archivo (el de Shaiya original no lo tiene)."""
import os
import re

SECTION = re.compile(r"^\s*\[([^\]]+)\]")
FACTIONS = ("Light", "Fury", "Both")


def find_ini(start, levels=4):
    """Busca SafeZones.INI subiendo desde la carpeta start (sin importar mayusculas)."""
    d = os.path.abspath(start)
    for _ in range(levels):
        try:
            for n in os.listdir(d):
                if n.lower() == "safezones.ini":
                    return os.path.join(d, n)
        except OSError:
            pass
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return None


def validate(z):
    name = str(z["Name"]).strip()
    if not name or any(t in name for t in ("[", "]", "\r", "\n")):
        raise ValueError("Nombre de zona invalido: %r" % name)
    if str(z["Faction"]).title() not in FACTIONS:
        raise ValueError("%s: la faccion tiene que ser Light, Fury o Both" % name)
    pts = z["Poly"]
    if len(pts) != 4:
        raise ValueError("%s: hacen falta 4 vertices" % name)
    dirs = []
    for i, (x, zz) in enumerate(pts):
        bx, bz = pts[(i + 1) % 4]
        cx, cz = pts[(i + 2) % 4]
        dirs.append((bx - x) * (cz - zz) - (bz - zz) * (cx - x))
    if not all(d * dirs[0] > 0 for d in dirs):
        raise ValueError("%s: los vertices tienen que formar un cuadrilatero convexo en orden" % name)


class SafeZones:
    def __init__(self, raw):
        self.raw = raw
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        self.text = raw.decode("utf-8-sig", errors="surrogateescape")
        self.newline = "\r\n" if "\r\n" in self.text else "\n"
        self.lines = self.text.splitlines(keepends=True)
        self.zones = []
        cur = None
        for line in self.lines:
            m = SECTION.match(line)
            if m:
                cur = {"Name": m[1].strip(), "_keys": {}}
                self.zones.append(cur)
                continue
            if cur is None or line.lstrip().startswith(("//", "#", ";")):
                continue
            k, sep, v = line.partition("=")
            if sep and k.strip():
                cur["_keys"][k.strip().upper()] = v.split("//", 1)[0].split(";", 1)[0].strip().strip('"')
        good = []
        for z in self.zones:
            k = z.pop("_keys")
            try:
                nums = [float(v) for v in re.split(r"[(),\s]+", k["VERTICES"].strip(" ,()")) if v]
                if len(nums) != 8:
                    continue
                z.update(Map=int(k["MAP"]), Faction=k["PROTECTEDFACTION"].title(),
                         Poly=[[nums[i], nums[i + 1]] for i in range(0, 8, 2)])
                good.append(z)
            except (KeyError, ValueError):
                continue
        self.zones = good
        self.original = {z["Name"].upper(): _sig(z) for z in self.zones}

    def for_map(self, map_id):
        return [z for z in self.zones if z["Map"] == map_id]

    def section(self, z):
        verts = " ".join("(%.9g, %.9g)" % (x, zz) for x, zz in z["Poly"])
        return [s + self.newline for s in ("[%s]" % z["Name"], "Map = %d" % z["Map"],
                                           "ProtectedFaction = %s" % str(z["Faction"]).title(), "Vertices = %s" % verts)]

    def encode(self, zones):
        """Archivo con la lista completa de zonas (las de todos los mapas)."""
        for z in zones:
            validate(z)
        names = [z["Name"].upper() for z in zones]
        if len(set(names)) != len(names):
            raise ValueError("Hay dos zonas con el mismo nombre")
        new = {z["Name"].upper(): z for z in zones}
        changed = {n for n in set(self.original) | set(new)
                   if n not in self.original or n not in new or self.original[n] != _sig(new[n])}
        if not changed:
            return self.raw
        out, written, active = [], set(), None
        for line in self.lines:
            m = SECTION.match(line)
            if m:
                active = m[1].strip().upper()
                if active not in changed:
                    out.append(line)
                elif active in new and active not in written:
                    out.extend(self.section(new[active]))
                    written.add(active)
                continue
            if active not in changed or not line.strip() or line.lstrip().startswith((";", "#", "//")):
                out.append(line)
        for n, z in new.items():
            if n in changed and n not in written:
                if out and not out[-1].endswith(("\n", "\r")):
                    out[-1] += self.newline
                out.append(self.newline)
                out.extend(self.section(z))
        raw = "".join(out).encode("utf-8", errors="surrogateescape")
        return (b"\xef\xbb\xbf" if self.bom else b"") + raw


def _sig(z):
    return (z["Map"], str(z["Faction"]).title(), tuple(tuple(round(v, 6) for v in p) for p in z["Poly"]))
