# -*- coding: utf-8 -*-
"""Terreno de los mapas .WLD: esculpir alturas, pintar capas de textura y pintar la luz (lightmap).

Los campos (FLD) guardan las alturas y una capa dominante por punto dentro del .wld; la mezcla fina de las capas y la
luz estan en world\\Field\\<mapa>\\<mapa>_<z><x>_A<capa>.dds (alfa de cada capa) y <mapa>_<z><x>_l.dds (luz RGB), un
juego por sector (2 x 2 sectores si el mapa mide 1536 o mas, si no 1).
Pinceles y mascaras portados de GX Studio (wld_terrain.py / wld_lightmaps.py, BSD-3-Clause, Spelunkern).
Sin ventana: la usa gui/wld_editor.py."""
from math import ceil, floor, hypot

import numpy as np

MODES = ("raise", "lower", "smooth", "flatten")


def sections(map_size):
    return 2 if map_size >= 1536 else 1


def falloff(distance, radius, hardness):
    hard = radius * min(.995, hardness)
    w = np.clip((radius - distance) / max(1e-6, radius - hard), 0, 1)
    return w * w * (3 - 2 * w)


def _region(side, step, x, z, radius):
    x0, x1 = max(0, floor((x - radius) / step)), min(side, ceil((x + radius) / step) + 1)
    z0, z1 = max(0, floor((z - radius) / step)), min(side, ceil((z + radius) / step) + 1)
    ix, iz = np.arange(x0, x1), np.arange(z0, z1)
    dist = np.hypot(iz[:, None] * step - z, ix[None, :] * step - x)
    return (slice(z0, z1), slice(x0, x1)), ix, iz, dist


def stroke_points(prev, x, z, radius):
    """Puntos intermedios entre el ultimo y el actual (para que el trazo no salte)."""
    if prev is None:
        return [(x, z)]
    px, pz = prev
    d = hypot(x - px, z - pz)
    if d > radius * 8:
        return [(x, z)]
    n = max(1, ceil(d / max(.5, radius * .25)))
    return [(px + (x - px) * k / n, pz + (z - pz) * k / n) for k in range(1, n + 1)]


# ------------------------------------------------------------ alturas
def sculpt(samples, map_size, points, radius, strength, hardness, mode, target=10000.0, fractions=None):
    """samples = array uint16 (lado x lado), se cambia en el lugar. strength 0..1. target = valor crudo (aplanar).
    Devuelve True si cambio algo."""
    side = samples.shape[0]
    step = map_size / float(side - 1)
    fan = (side - 1) % 4 == 0
    changed = False
    for x, z in points:
        bounds, ix, iz, dist = _region(side, step, x, z, radius)
        if not ix.size or not iz.size:
            continue
        weight = falloff(dist, radius, hardness)
        if fan:            # en los campos los puntos que valen son los del abanico (como el juego / GX Studio)
            weight = weight * (((iz[:, None] % 4) == (ix[None, :] % 4)) & ((iz[:, None] % 2) == 0))
        patch = samples[bounds]
        cur = patch.astype(np.float32)
        pend = fractions[bounds] if fractions is not None else None
        if pend is not None:
            cur += pend
        k = np.clip(weight * strength, 0, 1)
        if mode == "smooth":
            total, count = cur.copy(), np.ones_like(cur)
            sp = 2 if fan else 1
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                nx, nz = ix + dx * sp, iz + dz * sp
                ok = (nz[:, None] >= 0) & (nz[:, None] < side) & (nx[None, :] >= 0) & (nx[None, :] < side)
                if fan:
                    ok &= (nz[:, None] % 4) == (nx[None, :] % 4)
                total += samples[np.ix_(nz.clip(0, side - 1), nx.clip(0, side - 1))] * ok
                count += ok
            res = cur + (total / count - cur) * k
        elif mode == "flatten":
            res = cur + (target - cur) * k
        else:
            res = cur + weight * strength * 50 * (1 if mode == "raise" else -1)
        res = np.clip(res, 0, 65535)
        rnd = np.rint(res).astype(np.uint16)
        if pend is not None:
            pend[:] = res - rnd
        if not np.array_equal(patch, rnd):
            patch[:] = rnd
            changed = True
    return changed


# ------------------------------------------------------------ archivos de mascara y luz
class FieldTiles:
    """Mascaras (A0..A7) y luz (l) de cada sector del mapa en el data.sah. Se decodifican al pedirlas; las cambiadas
    se vuelven a codificar en el mismo formato (DXT5...) al guardar."""

    def __init__(self, sah, map_id, map_size):
        self.sah, self.stem, self.map_size = sah, str(map_id), map_size
        self.n = sections(map_size)
        self.cache = {}             # nombre en minusculas -> [entry|None, bytes originales|None, rgba, sucio]
        self.files = {}
        self.folder_parts = None
        try:
            f = sah.folder_by_parts((b"", b"world", b"Field", self.stem.encode())) if sah is not None else None
            if f is None and sah is not None:
                w = sah.folder_by_parts((b"", b"world"))
                fld = next((d for d in (w.folders if w else []) if d.name.lower() == b"field"), None)
                f = next((d for d in (fld.folders if fld else []) if d.name.decode("latin-1").lower() ==
                          self.stem.lower()), None)
            if f is not None:
                self.folder_parts = f.parts()
                for e in f.files:
                    self.files[e.name.decode("latin-1").lower()] = e
        except Exception:  # noqa
            pass

    @property
    def available(self):
        return bool(self.files)

    def name(self, sx, sz, kind):
        return "%s_%d%d_%s.dds" % (self.stem, sz, sx, kind)

    def layers(self):
        """Capas que tienen mascara en algun sector (0..7)."""
        out = set()
        for sz in range(self.n):
            for sx in range(self.n):
                for k in range(8):
                    if self.name(sx, sz, "a%d" % k) in self.files:
                        out.add(k)
        return sorted(out)

    def get(self, sx, sz, kind, create=False, size=256):
        """RGBA (array, se puede cambiar en el lugar) o None si no existe y no se pide crear."""
        from .imaging import read_entry
        from .texconv import to_rgba
        key = self.name(sx, sz, kind.lower())
        if key in self.cache:
            return self.cache[key][2]
        e = self.files.get(key)
        if e is None:
            if not create:
                return None
            px = np.full((size, size, 4), 255, np.uint8)
            if kind.lower() != "a0" and kind.lower() != "l":
                px[..., 3] = 0
            self.cache[key] = [None, None, px, True]
            return px
        raw = read_entry(self.sah, e, 1 << 28)
        px = to_rgba(key, raw).copy()
        self.cache[key] = [e, raw, px, False]
        return px

    def touch(self, sx, sz, kind):
        self.cache[self.name(sx, sz, kind.lower())][3] = True

    @property
    def dirty(self):
        return any(c[3] for c in self.cache.values())

    def snapshot(self):
        return {k: (c[2].copy(), c[3]) for k, c in self.cache.items() if c[3]}

    def restore(self, snap):
        for k, c in list(self.cache.items()):
            if k in snap:
                c[2][...] = snap[k][0]
                c[3] = snap[k][1]
            elif c[3]:
                # se cambio despues de la foto: se vuelve a leer del data.sah
                if c[0] is None:
                    del self.cache[k]
                else:
                    from .texconv import to_rgba
                    c[2][...] = to_rgba(k, c[1])
                    c[3] = False

    def items_to_save(self):
        """[(entry o ruta 'world/Field/N/archivo.dds', bytes)] de lo cambiado."""
        from .texconv import png_to_texture, write_png
        out = []
        for k, (e, raw, px, dirty) in self.cache.items():
            if not dirty:
                continue
            data, _d, _w = png_to_texture("x.png", write_png(px), raw, k)
            if e is not None:
                out.append((e, data))
            else:
                folder = "/".join(p.decode("latin-1") for p in (self.folder_parts or ())[1:]) or \
                    "world/Field/" + self.stem
                out.append((folder + "/" + k.replace("_a", "_A"), data))
        return out

    def mark_saved(self):
        for c in self.cache.values():
            c[3] = False

    # -------------------------------------------------------- pintar
    def _sector_dabs(self, points, radius):
        ext = self.map_size / float(self.n)
        for sz in range(self.n):
            for sx in range(self.n):
                ox, oz = sx * ext, sz * ext
                d = [(x, z) for x, z in points
                     if x + radius > ox and z + radius > oz and x - radius < ox + ext and z - radius < oz + ext]
                if d:
                    yield sx, sz, ox, oz, ext, d

    @staticmethod
    def _weights(dabs, radius, hardness, strength, ox, oz, ext, w, h):
        xs = [p[0] for p in dabs]
        zs = [p[1] for p in dabs]
        x0 = max(0, floor((min(xs) - radius - ox) * w / ext))
        x1 = min(w, ceil((max(xs) + radius - ox) * w / ext))
        z0 = max(0, floor((min(zs) - radius - oz) * h / ext))
        z1 = min(h, ceil((max(zs) + radius - oz) * h / ext))
        xx = ox + (np.arange(x0, x1) + .5) * ext / w
        zz = oz + (np.arange(z0, z1) + .5) * ext / h
        rem = np.ones((len(zz), len(xx)), np.float32)
        for x, z in dabs:
            rem *= 1 - falloff(np.hypot(zz[:, None] - z, xx[None, :] - x), radius, hardness) * strength
        return (slice(z0, z1), slice(x0, x1)), 1 - rem

    def paint_layer(self, points, radius, strength, hardness, slot, nlayers):
        """Capa 'slot' hacia 255 y las de arriba hacia 0 (como el juego mezcla A0..A7)."""
        changed = False
        for sx, sz, ox, oz, ext, dabs in self._sector_dabs(points, radius):
            base = self.get(sx, sz, "a0")
            size = base.shape[0] if base is not None else 256
            cache_w = {}
            for k in range(max(1, slot), min(nlayers, 8)):
                px = self.get(sx, sz, "a%d" % k, create=(k == slot), size=size)
                if px is None:
                    continue
                h, w = px.shape[:2]
                if (w, h) not in cache_w:
                    cache_w[(w, h)] = self._weights(dabs, radius, hardness, strength, ox, oz, ext, w, h)
                b, wt = cache_w[(w, h)]
                a = px[..., 3][b]
                res = a.astype(np.float32) + ((255 if k == slot else 0) - a.astype(np.float32)) * wt
                rnd = np.rint(res).astype(np.uint8)
                if not np.array_equal(a, rnd):
                    a[:] = rnd
                    self.touch(sx, sz, "a%d" % k)
                    changed = True
        return changed

    def paint_light(self, points, radius, strength, hardness, color):
        changed = False
        col = np.asarray(color, np.float32)
        for sx, sz, ox, oz, ext, dabs in self._sector_dabs(points, radius):
            px = self.get(sx, sz, "l")
            if px is None:
                continue
            h, w = px.shape[:2]
            b, wt = self._weights(dabs, radius, hardness, strength, ox, oz, ext, w, h)
            rgb = px[..., :3][b]
            res = rgb.astype(np.float32) + (col - rgb.astype(np.float32)) * wt[..., None]
            rnd = np.rint(res).astype(np.uint8)
            if not np.array_equal(rgb, rnd):
                rgb[:] = rnd
                self.touch(sx, sz, "l")
                changed = True
        return changed

    def set_light(self, sx, sz, rgb):
        """Luz de un sector desde una imagen (se ajusta al tamano del original)."""
        from .iconmaker import resize
        px = self.get(sx, sz, "l", create=True, size=256)
        h, w = px.shape[:2]
        img = rgb if rgb.shape[2] == 4 else np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        if img.shape[:2] != (h, w):
            img = resize(img, w, h)
        px[..., :3] = img[..., :3]
        self.touch(sx, sz, "l")

    def adjust_light(self, sx, sz, bright, contrast):
        px = self.get(sx, sz, "l")
        if px is None:
            return
        v = px[..., :3].astype(np.float32) * bright
        mean = v.mean()
        v = (v - mean) * contrast + mean
        px[..., :3] = np.clip(v + .5, 0, 255).astype(np.uint8)
        self.touch(sx, sz, "l")

    def mosaic(self, kind, size=1024):
        """Imagen de todo el mapa (todos los sectores) de una mascara o de la luz, para verla debajo del mapa."""
        cell = size // self.n
        out = np.zeros((cell * self.n, cell * self.n, 3), np.uint8)
        out[:] = (40, 40, 40)
        for sz in range(self.n):
            for sx in range(self.n):
                px = self.get(sx, sz, kind)
                if px is None:
                    continue
                if kind.lower() == "l":
                    img = px
                else:
                    a = px[..., 3]
                    img = np.dstack([a, a, a, np.full(a.shape, 255, np.uint8)])
                if img.shape[0] != cell or img.shape[1] != cell:      # solo para ver: muestreo directo
                    iy = np.arange(cell) * img.shape[0] // cell
                    ix = np.arange(cell) * img.shape[1] // cell
                    img = img[iy][:, ix]
                out[sz * cell:(sz + 1) * cell, sx * cell:(sx + 1) * cell] = img[..., :3]
        return out


def blank_wld(kind="FLD", size=1024):
    """Bytes de un mapa nuevo vacio (campo plano o dungeon), como GX Studio WorldLayout.new."""
    import struct
    k = kind.encode() + b"\0"
    raw = k
    if kind == "FLD":
        if not 2 <= size <= 8192 or size % 2:
            raise ValueError("El tamano tiene que ser par, entre 2 y 8192")
        side = size // 2 + 1
        raw += struct.pack("<i", size) + struct.pack("<H", 10000) * side * side + bytes(side * side + 4)
    raw += bytes(256 + 7 * 8 + 8 + 256 + 4 + 12 + 8 + 10 * 4)
    if kind == "FLD":
        raw += bytes(3 * 256)
    return raw + bytes(24) + struct.pack("<5f", 128, 128, 128, 150, 200)
