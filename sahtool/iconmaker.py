# -*- coding: utf-8 -*-
"""Iconos de items: lista de todos los iconos de un tipo (las hojas de interface\\icon\\) y armado de un icono
nuevo desde una imagen: se achica (promediando, no "pixelado"), se centra con un margen y se pega sobre una base
(transparente, un marco generado al estilo del juego o cualquier icono de la lista, por ejemplo uno vacio).
Sin ventana: la usa gui/iconpicker.py."""
import numpy as np

from .sdata.icons import ITEM_SHEETS, item_icon_base, CELL


class Sheet:
    def __init__(self, name, entry, start, data, img):
        self.name, self.entry, self.start, self.data, self.img = name, entry, start, data, img
        self.cols = img.shape[1] // CELL
        self.rows = img.shape[0] // CELL
        self.dirty = False

    def cell(self, c):
        x, y = (c % self.cols) * CELL, (c // self.cols) * CELL
        return self.img[y:y + CELL, x:x + CELL]


def is_empty(px):
    """Celda sin dibujo (transparente o negra)."""
    return not px[..., 3].any() or not px[..., :3].any()


class IconSet:
    """Todos los Icon (1..255) de un tipo de item: icon -> (hoja, celda)."""

    def __init__(self, sah, item_type, rows=()):
        from .imaging import read_entry
        from .texconv import to_rgba
        self.base = item_icon_base(item_type)
        self.sheets = {}
        self.slots = {}                    # icon -> (Sheet, celda)
        folder = sah.folder_by_parts((b"", b"interface", b"icon")) if sah is not None else None
        for icon in range(1, 256):
            ident = self.base + icon
            start = name = None
            for st, nm in ITEM_SHEETS:
                if st <= ident:
                    start, name = st, nm
            if name is None or folder is None:
                continue
            if name not in self.sheets:
                sh = None
                for ext in (b".dds", b".tga", b".DDS", b".TGA"):
                    e = folder.find_file(name.encode("latin-1") + ext)
                    if e is None:
                        continue
                    try:
                        data = read_entry(sah, e, 1 << 30)
                        sh = Sheet(name, e, start, data, to_rgba(name + ext.decode().lower(), data).copy())
                        break
                    except Exception:  # noqa - hoja rota: esos iconos no se muestran
                        continue
                self.sheets[name] = sh
            sh = self.sheets[name]
            if sh is None:
                continue
            c = ident - start
            if 0 <= c < sh.cols * sh.rows:
                self.slots[icon] = (sh, c)
        # quien usa cada icono (items del mismo grupo de hojas)
        self.users = {}
        for _m, it in rows:
            ic = it.get("Icon", 0)
            if ic and item_icon_base(it.get("ItemType", 0)) == self.base:
                self.users.setdefault(ic, []).append(it)
        # "fondo vacio": las hojas del juego traen las celdas sin usar con el mismo marco de fondo. Es el dibujo
        # que mas se repite entre los iconos que ningun item usa.
        self.blank = None
        count = {}
        for icon in self.slots:
            if icon in self.users:
                continue
            px = self.rgba(icon)
            if is_empty(px):
                continue
            key = (px[::2, ::2] // 8).tobytes()
            count.setdefault(key, []).append(icon)
        if count:
            best = max(count.values(), key=len)
            if len(best) >= 3:
                self.blank = self.rgba(best[0]).copy()
                self.blank_icon = best[0]

    def icons(self):
        return sorted(self.slots)

    def rgba(self, icon):
        sh, c = self.slots[icon]
        return sh.cell(c)

    def empty(self, icon):
        """Sin dibujo: transparente / negro o igual al fondo vacio de la hoja."""
        px = self.rgba(icon)
        if is_empty(px):
            return True
        if self.blank is not None:
            return float(np.abs(px.astype(np.int16) - self.blank.astype(np.int16)).mean()) < 6.0
        return False

    def free(self, icon):
        """Libre = sin dibujo y sin items que lo usen."""
        return icon in self.slots and self.empty(icon) and icon not in self.users

    def first_free(self):
        return next((i for i in self.icons() if self.free(i)), None)

    def put(self, icon, px):
        sh, c = self.slots[icon]
        sh.cell(c)[...] = px
        sh.dirty = True

    def sheet_names(self):
        """Hojas de este tipo, en orden (por ejemplo 01 y 101 para las espadas): [(nombre, primer Icon)]."""
        out, seen = [], set()
        for icon in self.icons():
            sh, _c = self.slots[icon]
            if sh.name not in seen:
                seen.add(sh.name)
                out.append((sh.name, icon))
        return out

    def sheet_icons(self, name):
        return [i for i in self.icons() if self.slots[i][0].name == name]

    def sheet(self, name):
        return self.sheets.get(name)

    def replace_sheet(self, name, img, cell=CELL):
        """Cambia la hoja entera por img. Si tiene el mismo tamano se copia tal cual; si no, se toma como una
        grilla de celdas de cell px y cada una va (achicada a 32x32) a la celda con el mismo numero.
        Devuelve cuantas celdas cambiaron."""
        sh = self.sheets.get(name)
        if sh is None:
            raise KeyError(name)
        if img.shape[:2] == sh.img.shape[:2] and cell == CELL:
            n = sum(1 for c in range(sh.cols * sh.rows) if not np.array_equal(
                sh.cell(c), img[(c // sh.cols) * CELL:(c // sh.cols + 1) * CELL,
                                (c % sh.cols) * CELL:(c % sh.cols + 1) * CELL]))
            sh.img[...] = img
        else:
            tpl = Template(img, cell)
            n = 0
            for c in range(min(len(tpl.all), sh.cols * sh.rows)):
                px = tpl.all[c]
                if not np.array_equal(sh.cell(c), px):
                    sh.cell(c)[...] = px
                    n += 1
        sh.dirty = sh.dirty or n > 0
        return n

    def saved(self):
        """[(entry, bytes)] de las hojas cambiadas, en el mismo formato que tenian."""
        from .texconv import png_to_texture, write_png
        out = []
        for sh in self.sheets.values():
            if sh is not None and sh.dirty:
                data, _, _ = png_to_texture("sheet.png", write_png(sh.img), sh.data, sh.name + ".dds")
                out.append((sh.entry, data))
        return out


# ------------------------------------------------------------ armar el icono
def resize(img, w, h):
    """Achica o agranda promediando (con el alfa premultiplicado: sin bordes oscuros)."""
    src = img.astype(np.float64)
    a = src[..., 3:4] / 255.0
    pre = np.concatenate([src[..., :3] * a, a * 255.0], axis=2)
    sh, sw = pre.shape[:2]

    def axis(n_out, n_in):
        """Matriz (n_out, n_in) de pesos: cada salida cubre su tramo de la entrada."""
        m = np.zeros((n_out, n_in))
        scale = n_in / float(n_out)
        for o in range(n_out):
            lo, hi = o * scale, (o + 1) * scale
            if scale < 1:                                   # agrandar: interpolacion lineal
                c = (o + 0.5) * scale - 0.5
                i0 = int(np.floor(c))
                f = c - i0
                m[o, min(max(i0, 0), n_in - 1)] += 1 - f
                m[o, min(max(i0 + 1, 0), n_in - 1)] += f
                continue
            i = int(lo)
            while i < hi and i < n_in:
                m[o, i] = min(hi, i + 1) - max(lo, i)
                i += 1
            m[o] /= m[o].sum()
        return m
    my, mx = axis(h, sh), axis(w, sw)
    out = np.tensordot(my, pre, axes=(1, 0))                       # (h, sw, 4)
    out = np.tensordot(out, mx, axes=(1, 1)).transpose(0, 2, 1)    # (h, w, 4)
    alpha = out[..., 3:4]
    rgb = np.where(alpha > 0, out[..., :3] / np.maximum(alpha / 255.0, 1e-6), 0)
    return np.clip(np.concatenate([rgb, alpha], axis=2) + 0.5, 0, 255).astype(np.uint8)


def autocrop(img):
    """Saca los bordes transparentes (o del color de la esquina si no tiene alfa)."""
    if (img[..., 3] < 255).any():
        mask = img[..., 3] > 8
    else:
        corner = img[0, 0, :3].astype(int)
        mask = np.abs(img[..., :3].astype(int) - corner).sum(axis=2) > 24
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return img
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def frame(style="dark"):
    """Base generada de 32x32 al estilo de los iconos del juego: fondo oscuro con degradado y borde en relieve."""
    yy, xx = np.mgrid[0:CELL, 0:CELL].astype(np.float64)
    d = np.sqrt((xx - 15.5) ** 2 + (yy - 13.0) ** 2) / 22.0
    tones = {"dark": ((58, 52, 46), (14, 12, 11)), "blue": ((40, 58, 86), (8, 12, 22)),
             "red": ((86, 36, 30), (20, 8, 8)), "green": ((40, 74, 44), (8, 18, 10))}
    hi, lo = tones.get(style, tones["dark"])
    t = np.clip(d, 0, 1)[..., None]
    rgb = np.array(hi) * (1 - t) + np.array(lo) * t
    img = np.concatenate([rgb, np.full((CELL, CELL, 1), 255.0)], axis=2)
    img[0, :, :3] = img[:, 0, :3] = (150, 140, 120)        # luz arriba / izquierda
    img[-1, :, :3] = img[:, -1, :3] = (20, 18, 16)          # sombra abajo / derecha
    img[1, 1:-1, :3] = img[1:-1, 1, :3] = (95, 88, 76)
    img[-2, 1:-1, :3] = img[1:-1, -2, :3] = (34, 30, 27)
    return img.astype(np.uint8)


def compose(img, base=None, margin=2, crop=True):
    """Icono de 32x32: img achicada (sin deformar) y centrada dentro del margen, encima de base."""
    if crop:
        img = autocrop(img)
    inner = max(4, CELL - 2 * int(margin))
    h, w = img.shape[:2]
    k = inner / float(max(h, w))
    nw, nh = max(1, int(round(w * k))), max(1, int(round(h * k)))
    small = resize(img, nw, nh).astype(np.float64)
    out = (np.zeros((CELL, CELL, 4)) if base is None else base.astype(np.float64).copy())
    x0, y0 = (CELL - nw) // 2, (CELL - nh) // 2
    dst = out[y0:y0 + nh, x0:x0 + nw]
    a = small[..., 3:4] / 255.0
    da = dst[..., 3:4] / 255.0
    oa = a + da * (1 - a)
    rgb = np.where(oa > 0, (small[..., :3] * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    dst[..., :3] = rgb
    dst[..., 3:4] = oa * 255.0
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def load_image(path):
    from .texconv import to_rgba
    with open(path, "rb") as fh:
        data = fh.read()
    return to_rgba(path, data)


# ------------------------------------------------------------ plantillas de iconos (una imagen con muchos iconos)
CELL_SIZES = (32, 64, 48, 40, 36, 30, 24, 16)


def _cut(img, c):
    """Cuanto "cortan dibujo" las lineas de una grilla de c px: de los pixeles con dibujo junto a las lineas, la
    parte que sigue del otro lado con casi el mismo color (la linea pasa por adentro de un icono)."""
    h, w = img.shape[:2]
    px = img.astype(np.int16)
    solid = (img[..., 3] > 16) & (img[..., :3].max(axis=2) > 12)
    cut = near = 0
    for x in range(c, w, c):
        a, b = solid[:, x - 1], solid[:, x]
        same = np.abs(px[:, x - 1] - px[:, x]).sum(axis=1) < 40
        cut += int((a & b & same).sum())
        near += int((a | b).sum())
    for y in range(c, h, c):
        a, b = solid[y - 1], solid[y]
        same = np.abs(px[y - 1] - px[y]).sum(axis=1) < 40
        cut += int((a & b & same).sum())
        near += int((a | b).sum())
    return cut / float(near) if near else 0.0


def _edges(img):
    """Salto de color promedio entre cada columna y la anterior (y entre filas), solo donde hay dibujo de algun
    lado: [col], [fila] (NaN si no hay dibujo)."""
    px = img.astype(np.int16)
    solid = (img[..., 3] > 16) & (img[..., :3].max(axis=2) > 12)
    diff = np.abs(px[..., :3] * (px[..., 3:4] > 16) - 0).astype(np.int16)

    def axis(d, sol):
        jump = np.abs(d[:, 1:].astype(np.int32) - d[:, :-1]).sum(axis=2)      # (h, w-1)
        any_ = sol[:, 1:] | sol[:, :-1]
        n = any_.sum(axis=0)
        out = np.full(d.shape[1], np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[1:] = np.where(n > 0, (jump * any_).sum(axis=0) / np.maximum(n, 1), np.nan)
        return out
    return axis(diff, solid), axis(diff.transpose(1, 0, 2), solid.T)


def guess_cell(img):
    """Tamano de celda de una plantilla. Los bordes entre iconos son saltos de color y el medio de cada icono no:
    para cada tamano que entra justo se compara el salto en sus lineas con el de las lineas que pasan por la mitad
    de sus celdas. El tamano real da la mayor diferencia (uno a la mitad tiene la mitad de lineas por adentro de
    los iconos; uno al doble tiene bordes tambien en el medio). Si no se ve nada claro, el metodo de antes."""
    h, w = img.shape[:2]
    cands = sorted(c for c in CELL_SIZES if w % c == 0 and h % c == 0 and w >= c and h >= c)
    if not cands:
        return CELL
    if img.ndim == 2 or img.shape[2] < 4:
        img = np.dstack([img if img.ndim == 3 else np.dstack([img] * 3),
                         np.full(img.shape[:2], 255, np.uint8)])[..., :4]
    # iconos separados por bordes transparentes: el tamano mas chico cuyas lineas son todas transparentes y cuyas
    # lineas del medio pasan por los iconos
    alpha = img[..., 3] > 16
    col_empty, row_empty = ~alpha.any(axis=0), ~alpha.any(axis=1)

    def frac(empty, pos):
        pos = [p for p in pos if 0 < p < len(empty)]
        return sum(1 for p in pos if empty[p - 1] or empty[p]) / float(len(pos)) if pos else None
    for c in cands:
        g = [frac(col_empty, range(c, w, c)), frac(row_empty, range(c, h, c))]
        m = [frac(col_empty, range(c // 2, w, c)), frac(row_empty, range(c // 2, h, c))]
        g, m = [x for x in g if x is not None], [x for x in m if x is not None]
        if g and m and min(g) >= 0.95 and max(m) <= 0.5:
            return c
    cols, rows = _edges(img)

    def mean(vals):
        vals = [v for v in vals if v is not None and np.isfinite(v)]
        return sum(vals) / len(vals) if vals else None
    score = {}
    for c in cands:
        grid = mean([cols[x] for x in range(c, w, c)] + [rows[y] for y in range(c, h, c)])
        mid = mean([cols[x] for x in range(c // 2, w, c)] + [rows[y] for y in range(c // 2, h, c)])
        if grid is not None and mid is not None:
            score[c] = grid / (mid + 1.0)
    if not score or max(score.values()) < 1.3:
        # no hay bordes claros: si con alguna celda el lado largo tiene 16 iconos (como las hojas del juego:
        # 512 px en celdas de 32) es esa; si no, el metodo de antes
        sixteen = [c for c in cands if max(w, h) // c == 16]
        return sixteen[0] if sixteen else _guess_cut(img, cands)
    return max(score, key=lambda c: (score[c], -c))


def _guess_cut(img, cands):
    """Metodo anterior (por si los bordes no dicen nada): 32 y solo uno mas grande si 32 corta los iconos."""
    ref = CELL if CELL in cands else cands[0]
    cut_ref = _cut(img, ref)
    for c in cands:
        if c <= ref or c % ref and ref % 8:
            continue
        cc = _cut(img, c)
        if cut_ref > cc + 0.2:
            ref, cut_ref = c, cc
    return ref


class Template:
    """Una plantilla de iconos: imagen partida en celdas de cell px. all = todas las celdas en 32x32 (en orden),
    cells = [(numero, rgba 32x32)] solo las que tienen dibujo."""

    def __init__(self, img, cell=None, name=""):
        if img.ndim == 2:
            img = np.dstack([img, img, img, np.full(img.shape, 255, np.uint8)])
        if img.shape[2] == 3:
            img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
        self.img, self.name = img, name
        self.cell = int(cell or guess_cell(img))
        c = self.cell
        self.cols, self.rows = img.shape[1] // c, img.shape[0] // c
        self.all = []
        for k in range(self.cols * self.rows):
            y, x = (k // self.cols) * c, (k % self.cols) * c
            px = np.ascontiguousarray(img[y:y + c, x:x + c])
            if c != CELL:
                px = resize(px, CELL, CELL)
            self.all.append(px)
        self.cells = [(k, px) for k, px in enumerate(self.all) if not is_empty(px)]

    def __len__(self):
        return len(self.cells)


def load_template(path, cell=None):
    import os
    return Template(load_image(path), cell, os.path.basename(path))
