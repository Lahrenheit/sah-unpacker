# -*- coding: utf-8 -*-
"""Vista 3D de una zona de un mapa .WLD: terreno (alturas + minimapa) y los objetos colocados (SMOD / VANI / DG)
dentro del rectangulo elegido. Todo se pasa a coordenadas del mundo y se dibuja con el mismo Renderer del visor."""
import numpy as np

from .core import basename
from .scenes import Document, Layer, Scene
from .world import WORLD_VERTEX, read_smod, read_vani, read_dg

MAX_TERRAIN = 160            # vertices por lado del terreno
MAX_OBJECTS = 350


def _terrain(wld, rect, texture):
    x0, z0, x1, z1 = rect
    n = wld.grid
    H = np.frombuffer(wld.heights, "<u2").reshape(n, n).astype(np.float32) * 0.02 - 200.0
    gx0, gx1 = max(0, int(x0 // 2)), min(n - 1, int(x1 // 2) + 1)
    gz0, gz1 = max(0, int(z0 // 2)), min(n - 1, int(z1 // 2) + 1)
    if gx1 - gx0 < 2 or gz1 - gz0 < 2:
        return None
    step = max(1, max(gx1 - gx0, gz1 - gz0) // MAX_TERRAIN)
    xs = np.arange(gx0, gx1 + 1, step)
    zs = np.arange(gz0, gz1 + 1, step)
    gz, gx = np.meshgrid(zs, xs, indexing="ij")
    h = H[gz, gx]
    size = float(wld.map_size) or 1.0
    v = np.zeros(gx.size, dtype=WORLD_VERTEX)
    v["position"] = np.stack((gx.ravel() * 2.0, h.ravel(), gz.ravel() * 2.0), axis=1)
    # normales por diferencias
    dzh, dxh = np.gradient(h, step * 2.0)
    nor = np.stack((-dxh, np.ones_like(h), -dzh), axis=-1).reshape(-1, 3)
    v["normal"] = nor / np.linalg.norm(nor, axis=1, keepdims=True)
    v["uv"] = np.stack((gx.ravel() * 2.0 / size, (size - gz.ravel() * 2.0) / size), axis=1)
    rows, cols = gx.shape
    i = np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)[None, :]
    a, b, c, d = i, i + 1, i + cols, i + cols + 1
    faces = np.concatenate((np.stack((a, c, b), -1).reshape(-1, 3), np.stack((b, c, d), -1).reshape(-1, 3)))
    return Layer(texture, v.reshape(1, -1), faces.astype(np.uint32), False)


def _basis(obj):
    pos = np.asarray(obj["Pos"], np.float32)
    fwd = np.asarray(obj["Fwd"], np.float32)
    up = np.asarray(obj["Up"], np.float32)
    right = np.cross(up, fwd)
    n = np.linalg.norm(right)
    if not np.isfinite(n) or n < 1e-6:
        right, up, fwd = np.array((1, 0, 0), np.float32), np.array((0, 1, 0), np.float32), np.array((0, 0, 1),
                                                                                                    np.float32)
    else:
        right = right / n * np.linalg.norm(fwd)          # misma escala que el frente
    return pos, np.stack((right, up, fwd))


def _parts(assets, cache, path):
    if path in cache:
        return cache[path]
    parts = ()
    try:
        raw = assets.read(path)
        low = path.lower()
        if low.endswith(".smod"):
            parts = read_smod(raw)
        elif low.endswith(".vani"):
            parts = read_vani(raw)[0]
        elif low.endswith(".dg"):
            parts = read_dg(raw)[0]
    except Exception:  # noqa
        parts = ()
    cache[path] = parts
    return parts


def build_document(assets, wld, rect, folders, minimap=""):
    """rect = (x0, z0, x1, z1) del mundo. folders: grupo -> carpetas donde buscar los modelos.
    Devuelve (Document, cantidad de objetos, cantidad de objetos sin modelo)."""
    x0, z0, x1, z1 = rect
    layers = []
    if wld.field and wld.grid:
        t = _terrain(wld, rect, minimap)
        if t is not None:
            layers.append(t)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    objs = []
    for group, lst in wld.instances.items():
        names = wld.assets.get(group, [])
        for o in lst:
            x, z = o["Pos"][0], o["Pos"][2]
            if x0 <= x <= x1 and z0 <= z <= z1:
                nm = names[o["Asset"]].text if 0 <= o["Asset"] < len(names) else ""
                objs.append(((x - cx) ** 2 + (z - cz) ** 2, group, nm, o))
    objs.sort(key=lambda t: t[0])
    cache, missing, used = {}, 0, 0
    tex_cache = {}
    for _d, group, nm, o in objs[:MAX_OBJECTS]:
        path = assets.resolve(nm) or assets.find(basename(nm), folders.get(group, ()))
        parts = _parts(assets, cache, path) if path else ()
        if not parts:
            missing += 1
            continue
        pos, R = _basis(o)
        used += 1
        for part in parts:
            if not part.vertices.shape[1] or not len(part.faces):
                continue
            src = part.vertices[0]
            v = np.zeros(len(src), dtype=WORLD_VERTEX)
            v["position"] = src["position"] @ R + pos
            nr = src["normal"] @ R
            ln = np.linalg.norm(nr, axis=1, keepdims=True)
            v["normal"] = np.where(ln > 1e-6, nr / np.maximum(ln, 1e-6), 0)
            v["uv"] = src["uv"]
            key = part.texture
            if key not in tex_cache:
                tex_cache[key] = assets.texture_path(part.texture, ("Entity/Texture", "World/Dungeon"))
            layers.append(Layer(tex_cache[key], v.reshape(1, -1), part.faces, group != "Dungeon"))
    info = "%d objetos%s · zona %.0f x %.0f" % (used, " (%d sin modelo)" % missing if missing else "", x1 - x0, z1 - z0)
    if len(objs) > MAX_OBJECTS:
        info += " · se muestran los %d mas cercanos al centro" % MAX_OBJECTS
    scene = Scene("dungeon", layers=tuple(layers), info=info)
    doc = Document(("Zona",), [("X %.0f-%.0f · Z %.0f-%.0f" % (x0, x1, z0, z1),)], [scene] if layers else [None],
                   info)
    return doc, used, missing
