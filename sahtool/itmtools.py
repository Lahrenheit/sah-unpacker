# -*- coding: utf-8 -*-
"""Herramientas de los .ITM (modelos de armas) y .MLT (armaduras) sin ventana:

  merge(ours, theirs)          agrega a un .ITM / .MLT las filas del otro que no tiene (misma malla, textura y brillo
                               = misma fila); no cambia ni borra nada de lo que ya estaba
  unused(sah, assets, items)   filas de los .ITM / .MLT que ningun item del Item.SData usa (y items que apuntan a una
                               fila que no existe)
  render_rgba(...)             dibuja una fila (render por software del visor 3D) con fondo transparente
  weapon_icon(...)             icono de 32x32: el dibujo en diagonal sobre el fondo vacio de la hoja (o un marco)
  add_to_template(path, px)    agrega el icono a una plantilla .png propia (16 columnas de 32 px)
"""
import copy
import math
import os
import re

import numpy as np

from .sdata.icons import CELL


# ------------------------------------------------------------------ filas
def _names(doc, key):
    return [x["Name"].text for x in doc.root[key]]


def rec_key(doc, rec):
    """Lo que identifica una fila: malla, textura y brillo (AlphaBlending)."""
    meshes, texs = _names(doc, "Meshes"), _names(doc, "Textures")
    m = meshes[rec["MeshIndex"]] if 0 <= rec["MeshIndex"] < len(meshes) else ""
    t = texs[rec["TextureIndex"]] if 0 <= rec["TextureIndex"] < len(texs) else ""
    return m.strip().lower(), t.strip().lower(), rec.get("AlphaBlending", 0)


def rec_names(doc, rec):
    meshes, texs = _names(doc, "Meshes"), _names(doc, "Textures")
    m = meshes[rec["MeshIndex"]] if 0 <= rec["MeshIndex"] < len(meshes) else ""
    t = texs[rec["TextureIndex"]] if 0 <= rec["TextureIndex"] < len(texs) else ""
    return m, t


def _index(lst, name, enc):
    from .sdata.schema import Text
    low = name.strip().lower()
    for i, x in enumerate(lst):
        if x["Name"].text.strip().lower() == low:
            return i
    t = Text(b"", enc)
    t.set(name.strip())
    lst.append({"Name": t})
    return len(lst) - 1


def merge(ours, theirs):
    """Agrega al final de ours las filas de theirs que no estan. Devuelve [(fila en theirs, fila nueva, malla,
    textura)]. Las filas que ya estaban no cambian (los items siguen apuntando a lo mismo)."""
    if getattr(ours, "kind", None) != getattr(theirs, "kind", None):
        raise ValueError("no son del mismo tipo de archivo")
    have = {rec_key(ours, r) for r in ours.root["Records"]}
    enc = getattr(ours, "enc", "cp1252")
    out = []
    for i, r in enumerate(theirs.root["Records"]):
        k = rec_key(theirs, r)
        if k in have or not k[0]:
            continue
        have.add(k)
        m, t = rec_names(theirs, r)
        new = copy.deepcopy(r)
        new["MeshIndex"] = _index(ours.root["Meshes"], m, enc)
        new["TextureIndex"] = _index(ours.root["Textures"], t, enc) if t else -1
        ours.root["Records"].append(new)
        out.append((i, len(ours.root["Records"]) - 1, m, t))
    return out


def append_rec(ours, theirs, rec):
    """Agrega rec (de theirs) al final de ours siempre (aunque ya este), con las mallas / texturas reubicadas.
    Devuelve el numero de fila nuevo y (malla, textura)."""
    enc = getattr(ours, "enc", "cp1252")
    m, t = rec_names(theirs, rec)
    new = copy.deepcopy(rec)
    new["MeshIndex"] = _index(ours.root["Meshes"], m, enc) if m else rec["MeshIndex"]
    new["TextureIndex"] = _index(ours.root["Textures"], t, enc) if t else -1
    ours.root["Records"].append(new)
    return len(ours.root["Records"]) - 1, (m, t)


def armor_groups(assets):
    """{(parte, lado): [rutas de los .MLT]}: lado light = Human / Elf, fury = DeathEater / Vile."""
    groups = {}
    for path in sorted(assets.by_path):
        m = re.search(r"_(helmet|upper|lower|hand|foot)\.mlt$", path)
        if not m or not path.startswith("character/"):
            continue
        real = assets.by_path[path][0]
        parts = real.split("/")
        if len(parts) < 3:
            continue
        side = "light" if parts[1].lower() in ("human", "elf") else "fury"
        groups.setdefault((m.group(1), side), []).append(real)
    return groups


def group_import(assets, files, their_doc_of, indices):
    """Agrega las filas indices (numeros en los .MLT del otro cliente) a TODOS los .MLT de files con el mismo numero
    nuevo en todos: primero se emparejan los archivos mas cortos (copiando su ultima fila, que ningun item usa) y
    despues se agregan las filas en el mismo orden. their_doc_of(ruta) = el mismo .MLT del otro cliente (o None).
    Devuelve ({ruta: documento cambiado}, [numeros nuevos], {(malla, textura)}, [rutas sin su .MLT en el otro])."""
    from .sdata.formats import SDataDoc
    docs = {f: SDataDoc(f.rsplit("/", 1)[-1], assets.read(f)) for f in files}
    start = max(len(d.root["Records"]) for d in docs.values()) if docs else 0
    names, lacking = set(), []
    for f, d in docs.items():
        recs = d.root["Records"]
        while len(recs) < start:
            recs.append(copy.deepcopy(recs[-1]))
        theirs = their_doc_of(f)
        if theirs is None:
            lacking.append(f)
        for i in indices:
            if theirs is not None and 0 <= i < len(theirs.root["Records"]):
                _n, mt = append_rec(d, theirs, theirs.root["Records"][i])
                names.add(mt)
            else:
                recs.append(copy.deepcopy(recs[-1]))
    return docs, list(range(start, start + len(indices))), names, lacking


def needed_files(doc, path):
    """[(ruta en el data.sah, nombre)] de las mallas y texturas que usa el archivo: Item/3DO + Item/DDS para un
    .ITM, Character/<raza>/3DC + DDS para un .MLT."""
    folder = path.replace("\\", "/").rsplit("/", 1)[0] if "/" in path.replace("\\", "/") else ""
    mesh_dir = "3DC" if path.lower().endswith(".mlt") else "3DO"
    out = []
    for m in _names(doc, "Meshes"):
        if m.strip():
            out.append(("%s/%s/%s" % (folder, mesh_dir, m.strip()), m.strip()))
    for t in _names(doc, "Textures"):
        if t.strip():
            out.append(("%s/DDS/%s" % (folder, t.strip()), t.strip()))
    return out


def find_on_disk(base_dir, sub, name):
    """Archivo sub/name al lado del .ITM que se importa (sin importar mayusculas). Texturas: tambien .dds."""
    d = os.path.join(base_dir, sub)
    if not os.path.isdir(d):
        for x in os.listdir(base_dir) if os.path.isdir(base_dir) else ():
            if x.lower() == sub.lower() and os.path.isdir(os.path.join(base_dir, x)):
                d = os.path.join(base_dir, x)
                break
        else:
            return None
    cands = {name.lower()}
    stem = name.rsplit(".", 1)[0].lower()
    if sub.lower() == "dds":
        cands |= {stem + ".dds", stem + ".tga"}
    for x in os.listdir(d):
        if x.lower() in cands:
            return os.path.join(d, x)
    return None


# ------------------------------------------------------------------ filas sin usar
WEAPON_FILES = tuple(range(1, 16)) + (19, 34)
COSTUME_TYPES = (150,)


def unused(sah, assets, item_rows, armors=True):
    """[(archivo, fila, malla, textura, estado, cuantos, items)]: estado 'free' = ningun item la usa, 'broken' = hay
    items que apuntan a una fila que no existe (items = esas filas del Item.SData)."""
    from .sdata import views
    from .sdata.formats import SDataDoc
    out = []
    used_w = {}
    for r in item_rows:
        t = r.get("ItemType", 0)
        if t in views.WEAPON_TYPES:
            used_w.setdefault(views.WEAPON_TYPES[t], {}).setdefault(r.get("Model", 0), []).append(r)
    for n in WEAPON_FILES:
        p = assets.resolve("Item/%02d.ITM" % n)
        if not p:
            continue
        try:
            doc = SDataDoc(p.rsplit("/", 1)[-1], assets.read(p))
        except Exception:  # noqa
            continue
        recs = doc.root["Records"]
        use = used_w.get(n, {})
        for i, rec in enumerate(recs):
            if i not in use:
                m, t = rec_names(doc, rec)
                out.append((p, i, m, t, "free", 0, []))
        for i, rs in sorted(use.items()):
            if i >= len(recs):
                out.append((p, i, "", "", "broken", len(rs), rs))
    if armors:
        # armaduras: el numero de Model es la misma fila en todos los .MLT de la parte (humf_upper, elwm_upper...);
        # se junta por parte y lado (Luz = Human/Elf, Furia = DeathEater/Vile): sin usar = en ningun archivo del grupo
        from .gui.model3d_view import itm_users
        groups = {}
        for path in sorted(assets.by_path):
            if not path.endswith(".mlt") or not path.startswith("character/"):
                continue
            real = assets.by_path[path][0]
            parts = real.split("/")
            m = re.search(r"_(helmet|upper|lower|hand|foot)\.mlt$", path)
            if len(parts) < 3 or not m:
                continue
            side = "light" if parts[1].lower() in ("human", "elf") else "fury"
            groups.setdefault((m.group(1), side), []).append(real)
        # los trajes (tipo 150, DualLayer) usan las mismas filas de las armaduras: cuentan como usadas
        costume = {r.get("Model", 0) for r in item_rows if r.get("ItemType", 0) in COSTUME_TYPES}
        for (part, side), files in sorted(groups.items()):
            used, count, first, broken = set(costume), 0, None, {}
            for real in files:
                try:
                    doc = SDataDoc(real.rsplit("/", 1)[-1], assets.read(real))
                except Exception:  # noqa
                    continue
                users = itm_users(sah, assets, real) or {}
                used |= set(users)
                n = len(doc.root["Records"])
                if first is None or n > count:
                    first, count = (real, doc), n
                for i, rs in users.items():
                    if i >= n:
                        lst = broken.setdefault(i, [])
                        lst += [r for r in rs if not any(r is x for x in lst)]
            if first is None:
                continue
            real, doc = first
            label = "%s:%s:%s" % (part, side, real)
            for i, rec in enumerate(doc.root["Records"]):
                if i not in used:
                    mm, tt = rec_names(doc, rec)
                    if mm.strip():
                        out.append((label, i, mm, tt, "free", len(files), []))
            for i, rs in sorted(broken.items()):
                out.append((label, i, "", "", "broken", len(rs), rs))
    return out


# ------------------------------------------------------------------ dibujo e icono
def render_rgba(renderer, scene, size=192, turn=0.0, tilt=0.0):
    """La escena (una fila de .ITM) dibujada en size x size, con alfa (lo que no es el modelo queda transparente)."""
    from .model3d.core import camera_axes, model_buffers
    frame = renderer.frame(scene, size, size)
    axes = camera_axes(scene.kind, turn, frame.extent, tilt)
    surfaces = renderer.surfaces(scene)
    canvas, depth = model_buffers(surfaces, frame, scene.kind, size, size, axes, background=(0, 0, 0))
    alpha = np.where(depth > 0, 255, 0).astype(np.uint8)
    return np.dstack([canvas, alpha])


def brighten(rgba, k):
    """Mas (k > 1) o menos luz al dibujo (los iconos del juego son mas claros que el visor)."""
    if abs(k - 1.0) < 0.01:
        return rgba
    out = rgba.copy()
    out[..., :3] = np.clip(rgba[..., :3].astype(np.float32) * k, 0, 255).astype(np.uint8)
    return out


def long_axis_angle(rgba):
    """Angulo (grados, como en una pantalla: y hacia abajo) del eje largo del dibujo."""
    ys, xs = np.nonzero(rgba[..., 3] > 0)
    if len(xs) < 3:
        return 0.0
    x = xs - xs.mean()
    y = ys - ys.mean()
    cov = np.cov(np.vstack([x, y]))
    vals, vecs = np.linalg.eigh(cov)
    vx, vy = vecs[:, int(np.argmax(vals))]
    return math.degrees(math.atan2(vy, vx))


def rotate_rgba(img, deg):
    """Gira la imagen deg grados (antihorario en pantalla) agrandando el lienzo; bilineal."""
    if abs(deg) < 0.01:
        return img
    h, w = img.shape[:2]
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    nw = int(math.ceil(abs(w * ca) + abs(h * sa)))
    nh = int(math.ceil(abs(w * sa) + abs(h * ca)))
    yy, xx = np.mgrid[0:nh, 0:nw].astype(np.float64)
    xx -= nw / 2.0
    yy -= nh / 2.0
    # inversa: punto de destino -> origen (pantalla con y hacia abajo: antihorario = -a)
    sx = ca * xx - sa * yy + w / 2.0
    sy = sa * xx + ca * yy + h / 2.0
    x0 = np.floor(sx).astype(int)
    y0 = np.floor(sy).astype(int)
    fx, fy = sx - x0, sy - y0
    src = img.astype(np.float64)
    src[..., :3] *= src[..., 3:4] / 255.0                 # alfa premultiplicado: sin bordes oscuros
    out = np.zeros((nh, nw, 4))
    for dy, wy in ((0, 1 - fy), (1, fy)):
        for dx, wx in ((0, 1 - fx), (1, fx)):
            xi, yi = x0 + dx, y0 + dy
            ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
            wgt = (wx * wy * ok)[..., None]
            out += src[np.clip(yi, 0, h - 1), np.clip(xi, 0, w - 1)] * wgt
    a_ = out[..., 3:4]
    out[..., :3] = np.where(a_ > 0, out[..., :3] * 255.0 / np.maximum(a_, 1e-6), 0)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


DIAGONAL = -45.0          # el arma va de abajo a la izquierda hacia arriba a la derecha
DIRECTIONS = (-45.0, 45.0)   # / y \\ (en pantalla, y hacia abajo)


def outline(img, px=1.0, color=(18, 14, 10), alpha=235):
    """Contorno oscuro alrededor del dibujo (de px pixeles en el icono de 32): las armas finitas se leen mejor."""
    from .iconmaker import autocrop
    img = autocrop(img)
    h, w = img.shape[:2]
    r = max(1, int(round(px * max(h, w) / 30.0)))
    pad = r + 1
    big = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    big[pad:pad + h, pad:pad + w] = img
    m = big[..., 3] > 40
    grown = m.copy()
    for _ in range(r):
        g = grown.copy()
        g[1:, :] |= grown[:-1, :]
        g[:-1, :] |= grown[1:, :]
        g[:, 1:] |= grown[:, :-1]
        g[:, :-1] |= grown[:, 1:]
        grown = g
    ring = grown & ~m
    out = big.copy()
    out[ring] = (color[0], color[1], color[2], alpha)
    return out


def zoom_crop(img, zoom):
    """Agranda el dibujo dentro del icono cortando los bordes (zoom 1 = entero)."""
    from .iconmaker import autocrop
    if zoom <= 1.01:
        return img
    img = autocrop(img)
    h, w = img.shape[:2]
    nh, nw = max(2, int(h / zoom)), max(2, int(w / zoom))
    y0, x0 = (h - nh) // 2, (w - nw) // 2
    return img[y0:y0 + nh, x0:x0 + nw]


def weapon_icon(rgba, base=None, extra=0.0, margin=1, auto=True, target=DIAGONAL, flip=False, edge=0.0, zoom=1.0):
    """Icono de 32x32: el dibujo girado para que su eje largo quede en la diagonal target (si auto), dado vuelta
    (flip = la punta del otro lado) + extra grados, con contorno de edge pixeles y zoom, sobre base."""
    from .iconmaker import compose
    ang = 0.0
    if auto:
        ang = target - long_axis_angle(rgba)
        while ang > 90:
            ang -= 180
        while ang < -90:
            ang += 180
    if flip:
        ang += 180
    img = rotate_rgba(rgba, -(ang + extra))
    img = zoom_crop(img, zoom)
    if edge > 0:
        img = outline(img, edge)
    return compose(img, base, margin)


# ------------------------------------------------------------------ numeros sugeridos por nivel
SUGGEST = ("Attack", "AttackAdd", "Def", "Resist", "Hp", "Mp", "Sp", "Str", "Dex", "Rec", "Int", "Wis", "Luc",
           "ReqStr", "ReqDex", "ReqInt", "ReqWis", "BuyPrice", "SellPrice", "Quality")


def suggest(rows, level, fields=SUGGEST):
    """Numeros para un item de nivel level sacados de los items parecidos (rows): por cada nivel la mediana, y entre
    los dos niveles mas cercanos (abajo y arriba) una recta. Fuera del rango sigue la recta de los dos ultimos.
    Devuelve {campo: valor} (enteros, sin negativos) o {} si no hay con que comparar."""
    by = {}
    for r in rows:
        lv = int(r.get("MinLevel", 0) or 0)
        if lv > 0:
            by.setdefault(lv, []).append(r)
    if not by:
        return {}
    lvs = sorted(by)
    out = {}
    for f in fields:
        pts = []
        for lv in lvs:
            vals = sorted(int(r.get(f, 0) or 0) for r in by[lv])
            pts.append((lv, vals[len(vals) // 2]))
        if len(pts) == 1:
            out[f] = pts[0][1]
            continue
        lo = [p for p in pts if p[0] <= level]
        hi = [p for p in pts if p[0] >= level]
        if lo and hi:
            a, b = lo[-1], hi[0]
        elif lo:
            a, b = pts[-2], pts[-1]
        else:
            a, b = pts[0], pts[1]
        if b[0] == a[0]:
            v = a[1]
        else:
            v = a[1] + (b[1] - a[1]) * (level - a[0]) / float(b[0] - a[0])
        out[f] = max(0, int(round(v)))
    return out


# ------------------------------------------------------------------ plantillas propias
COLS = 16


def templates_dir():
    from .errlog import exe_dir
    d = os.path.join(exe_dir(), "plantillas_iconos")
    os.makedirs(d, exist_ok=True)
    return d


def template_name(itm_number, label=""):
    safe = re.sub(r'[\\/:*?"<>|]+', "", label).strip()
    return "%02d %s.png" % (itm_number, safe) if safe else "%02d.png" % itm_number


def add_to_template(path, px):
    """Agrega el icono (32x32 RGBA) en la primera celda vacia de la plantilla (la crea si no existe; agrega una fila
    si esta llena). Devuelve el numero de celda."""
    from .iconmaker import is_empty, load_image
    from .texconv import write_png
    if os.path.isfile(path):
        img = load_image(path)
        if img.shape[2] == 3:
            img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
        img = img.copy()
    else:
        img = np.zeros((CELL, CELL * COLS, 4), np.uint8)
    cols = max(1, img.shape[1] // CELL)
    rows = img.shape[0] // CELL
    cell = None
    for c in range(cols * rows):
        y, x = (c // cols) * CELL, (c % cols) * CELL
        if is_empty(img[y:y + CELL, x:x + CELL]):
            cell = c
            break
    if cell is None:
        img = np.vstack([img, np.zeros((CELL, img.shape[1], 4), np.uint8)])
        cell = cols * rows
    y, x = (cell // cols) * CELL, (cell % cols) * CELL
    img[y:y + CELL, x:x + CELL] = px
    with open(path, "wb") as fh:
        fh.write(write_png(img))
    return cell


# ------------------------------------------------------------------ fila nueva del Item.SData
def free_slot(table, item_type, avoid=None):
    """("new", ItemTypeId) si hay un numero sin usar del tipo; si no, ("reuse", fila) con el primer lugar sin usar
    (nombre vacio, '???', 'Bug...'). None si esta lleno."""
    from .gui.itemwizard import is_placeholder
    same = [it for _m, it in table.rows if it.get("ItemType") == item_type]
    used = {it.get("ItemTypeId") for it in same}
    for n in range(1, 256):
        if n not in used:
            return "new", n
    for it in sorted(same, key=lambda r: r.get("ItemTypeId", 0)):
        if is_placeholder(it) and it is not avoid:
            return "reuse", it
    return None


def make_item(doc, base_row, values):
    """Crea la fila nueva (copia de base_row con values) en el lugar libre de su tipo. Devuelve (fila, ItemTypeId)."""
    from .sdata.schema import set_value
    t = doc.tables[0]
    item_type = int(values.get("ItemType", base_row.get("ItemType")))
    slot = free_slot(t, item_type, base_row)
    if slot is None:
        raise ValueError("full:%d" % item_type)
    typ = {c[0]: c[2] for c in t.cols}
    row = copy.deepcopy(base_row)
    for k, v in values.items():
        if k in row:
            set_value(row, (k,), typ.get(k, "str" if k in ("Name", "Description") else "u32"), v)
    if slot[0] == "new":
        idx = next(i for i, (_m, r) in enumerate(t.rows) if r is base_row)
        new = doc.duplicate(t, idx)
        nid = slot[1]
    else:
        new = slot[1]
        nid = new.get("ItemTypeId")
    new.clear()
    new.update(row)
    new["ItemType"] = item_type
    new["ItemTypeId"] = nid
    doc.rebuild_tables()
    return new, nid
