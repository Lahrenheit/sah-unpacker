# -*- coding: utf-8 -*-
"""Iconos de items y skills desde interface\\icon\\ del data.sah (misma logica que shStudio, MIT).

Item: id = base(tipo) + Icon; cada hoja NN.dds (o .tga) tiene celdas de 32x32 en filas.
Skill: icon_skill.dds (1..), icon_skill2.dds (1001..), icon_skill3.dds (2001..).
"""
from ..imaging import decode_dds, decode_tga, rgba_to_png

CELL = 32


def item_icon_sheet(t):
    m = {1: 1, 45: 1, 2: 2, 46: 2, 3: 3, 47: 3, 4: 4, 48: 4, 5: 5, 49: 5, 50: 5, 6: 6, 51: 6, 52: 6,
         7: 7, 53: 7, 54: 7, 8: 8, 55: 8, 56: 8, 9: 9, 57: 9, 10: 10, 58: 10, 11: 11, 59: 11,
         12: 12, 60: 12, 61: 12, 13: 13, 62: 13, 63: 13, 14: 14, 64: 14, 15: 15, 65: 15,
         16: 16, 66: 16, 72: 16, 17: 17, 67: 17, 73: 17, 18: 18, 68: 18, 74: 18, 19: 19, 69: 19,
         20: 20, 70: 20, 76: 20, 21: 21, 71: 21, 77: 21, 22: 22, 37: 22, 23: 23, 96: 23, 24: 24, 25: 25,
         30: 30, 95: 30, 98: 30, 31: 31, 81: 31, 87: 31, 32: 32, 82: 32, 88: 32, 33: 33, 83: 33, 89: 33,
         34: 34, 84: 34, 35: 35, 85: 35, 91: 35, 36: 36, 86: 36, 92: 36, 39: 39, 40: 40, 97: 40}
    return m.get(t, t)


def item_icon_base(t):
    if t in (25, 38, 41, 42, 43, 44, 94):
        return 25000
    if 27 <= t <= 29:
        return 27000
    if 78 <= t <= 80:
        return 78000
    if t in (100, 101):
        return 100000
    if t in (120, 150):
        return 1000 * t
    return 1000 * item_icon_sheet(t)


def _item_sheets():
    s = []
    for n in range(1, 16):
        s.append((n * 1000 + 1, "%02d" % n))
        s.append((n * 1000 + 101, "%d" % (n + 100)))
    s += [(n * 1000 + 1, "%02d" % n) for n in range(16, 25)]
    s += [(n * 1000 + 1, "%02d" % n) for n in range(31, 41)]
    s += [(25001, "icon_somo"), (27001, "icon_quest"), (30001, "icon_rapis"), (78001, "icon_somo1"),
          (99001, "icon_quest2"), (100001, "icon_somo2"), (102001, "icon_somo3"), (120001, "icon_pet"),
          (121001, "icon_Wing"), (150001, "icon_DualLayer")]
    return sorted(s)


ITEM_SHEETS = _item_sheets()
SKILL_SHEETS = [(1, "icon_skill"), (1001, "icon_skill2"), (2001, "icon_skill3")]


class IconProvider:
    """Busca y recorta iconos del data.sah abierto. Cachea las hojas ya decodificadas."""

    def __init__(self, sah):
        self.sah = sah
        self.cache = {}
        self.folder = None
        if sah is not None:
            self.folder = sah.folder_by_parts((b"", b"interface", b"icon"))

    def _sheet(self, base):
        if base in self.cache:
            return self.cache[base]
        res = None
        if self.folder is not None:
            from ..imaging import read_entry
            for ext, dec in ((b".dds", decode_dds), (b".tga", decode_tga)):
                e = self.folder.find_file(base.encode("latin-1") + ext)
                if e is None:
                    continue
                try:
                    w, h, rgba, _ = dec(read_entry(self.sah, e), 1)
                    res = (w, h, rgba)
                    break
                except Exception:  # noqa
                    continue
        self.cache[base] = res
        return res

    def _cell_png(self, sheets, ident, size):
        start = name = None
        for st, nm in sheets:
            if st <= ident:
                start, name = st, nm
        if name is None:
            return None
        sh = self._sheet(name)
        if sh is None:
            return None
        w, h, rgba = sh
        cols, rows = w // CELL, h // CELL
        cell = ident - start
        if cols <= 0 or cell >= cols * rows:
            return None
        cx, cy = (cell % cols) * CELL, (cell // cols) * CELL
        out = bytearray(CELL * CELL * 4)
        for y in range(CELL):
            src = ((cy + y) * w + cx) * 4
            out[y * CELL * 4:(y + 1) * CELL * 4] = rgba[src:src + CELL * 4]
        if not any(out[3::4]) or not any(out[0::4]) and not any(out[1::4]) and not any(out[2::4]):
            return None
        return rgba_to_png(CELL, CELL, out, size, False)

    def item(self, item_type, icon, size=64):
        if not icon:
            return None
        return self._cell_png(ITEM_SHEETS, item_icon_base(item_type) + icon, size)

    def skill(self, icon, size=64):
        if not icon:
            return None
        return self._cell_png(SKILL_SHEETS, icon, size)

    # ------------------------------------------------------------ iconos chicos para las listas (numpy)
    def _sheet_np(self, name):
        key = ("np", name)
        if key in self.cache:
            return self.cache[key]
        arr = None
        try:
            import numpy as np
            from ..imaging import read_entry
            from ..model3d.texture import decode_texture
        except ImportError:
            self.cache[key] = None
            return None
        if self.folder is not None:
            for ext in (b".dds", b".tga", b".DDS", b".TGA"):
                e = self.folder.find_file(name.encode("latin-1") + ext)
                if e is None:
                    continue
                try:
                    arr = decode_texture(name + ext.decode().lower(), read_entry(self.sah, e), limit=4096)
                    break
                except Exception:  # noqa
                    continue
        if arr is not None:
            arr = np.ascontiguousarray(arr)
        self.cache[key] = arr
        return arr

    def _cell_np(self, sheet, cell, cols=None, rows=None):
        if sheet is None:
            return None
        h, w = sheet.shape[:2]
        if cols:                                   # hoja con cantidad fija de columnas (Cash: 16 x 16)
            cw, ch = w // cols, h // (rows or cols)
        else:
            cw = ch = CELL
            cols = w // CELL
        if cols <= 0 or cw <= 0 or ch <= 0:
            return None
        y0, x0 = (cell // cols) * ch, (cell % cols) * cw
        if y0 + ch > h:
            return None
        c = sheet[y0:y0 + ch, x0:x0 + cw]
        if not c[:, :, 3].any() or not c[:, :, :3].any():
            return None
        return c

    def small_ppm(self, kind, a, b=None, size=16, bg=(255, 255, 255)):
        """Icono chico (PPM, fondo bg) para poner en una fila. kind: 'item' (tipo, icon), 'skill' (icon),
        'mall' (icon de Cash.SData). None si no hay."""
        key = ("ppm", kind, a, b, size, bg)
        if key in self.cache:
            return self.cache[key]
        res = None
        try:
            import numpy as np
            cell = None
            if kind == "mall":
                atlas, index = divmod(a - 1, 1000) if a else (-1, 0)
                name = {0: "icon_somo2", 1: "icon_somo3"}.get(atlas)
                if name and index < 256:
                    cell = self._cell_np(self._sheet_np(name), index, 16, 16)
            else:
                sheets = ITEM_SHEETS if kind == "item" else SKILL_SHEETS
                ident = (item_icon_base(a) + b) if kind == "item" else a
                if (b if kind == "item" else a):
                    start = name = None
                    for st, nm in sheets:
                        if st <= ident:
                            start, name = st, nm
                    if name is not None:
                        cell = self._cell_np(self._sheet_np(name), ident - start)
            if cell is not None:
                hh, ww = cell.shape[:2]
                ys = (np.arange(size) * hh // size)
                xs = (np.arange(size) * ww // size)
                c = cell[ys][:, xs].astype(np.float32)
                al = c[:, :, 3:4] / 255.0
                rgb = c[:, :, :3] * al + np.array(bg, np.float32) * (1 - al)
                res = b"P6 %d %d 255 " % (size, size) + np.clip(rgb, 0, 255).astype(np.uint8).tobytes()
        except Exception:  # noqa
            res = None
        self.cache[key] = res
        return res

