# -*- coding: utf-8 -*-
"""Vista del terreno para el minimapa (interface\\minimap\\N.tga): cada punto toma el color de las texturas de sus
capas (Terrain\\Detail\\*.dds, repetidas segun TileSize) mezcladas con las mascaras A0..A7 de world\\Field\\N\\,
multiplicado por la luz (_l.dds), con relieve y los edificios marcados. Los minimapas del juego son dibujos (pergamino
con nombres): esta vista sirve de guia para redibujarlo despues de cambiar el terreno, o como minimapa de un mapa
nuevo."""
import numpy as np


def _sample_mask(tiles, kind, size, map_size):
    """Mascara / luz de todo el mapa a size x size (fila 0 = z bajo, como las alturas)."""
    n = tiles.n
    cell = size // n
    out = None
    for sz in range(n):
        for sx in range(n):
            px = tiles.get(sx, sz, kind)
            if px is None:
                continue
            iy = (np.arange(cell) * px.shape[0]) // cell
            ix = (np.arange(cell) * px.shape[1]) // cell
            part = px[iy][:, ix]
            if out is None:
                out = np.zeros((size, size, 4), np.uint8)
                if kind.lower() == "l":
                    out[...] = 255
            out[sz * cell:(sz + 1) * cell, sx * cell:(sx + 1) * cell] = part
    return out


def _texture(assets, name):
    from .model3d.texture import decode_texture
    p = assets.texture_path(name, ("Terrain/Detail", "Terrain", "World"))
    if not p:
        return None
    try:
        img = decode_texture(p, assets.read(p), limit=256)
        return img[..., :3].astype(np.float32)
    except Exception:  # noqa
        return None


def render(wld, tiles, assets, size=512, objects=True):
    """RGB (size x size, fila 0 = arriba = z alto, como el minimapa del juego)."""
    ms = float(wld.map_size)
    step = ms / size
    xs = (np.arange(size) + .5) * step
    xx, zz = np.meshgrid(xs, xs)                   # fila = z bajo -> alto
    color = np.zeros((size, size, 3), np.float32)
    color[...] = (90, 110, 70)
    have_masks = tiles is not None and tiles.available
    for k, layer in enumerate(wld.layers[:8]):
        tex = _texture(assets, layer["Texture"].text)
        if tex is None:
            continue
        # cada pixel del minimapa cubre 'step' unidades: se promedia la textura a esa escala (sin ruido)
        tile = max(0.5, float(layer.get("TileSize", 4.0) or 4.0))
        th, tw = tex.shape[:2]
        k_avg = max(1, int(round(min(th, tw) * step / (tile * 8))))
        if k_avg > 1:
            hh, ww = th // k_avg * k_avg, tw // k_avg * k_avg
            tex = tex[:hh, :ww].reshape(hh // k_avg, k_avg, ww // k_avg, k_avg, 3).mean((1, 3))
            th, tw = tex.shape[:2]
        u = ((xx / (tile * 8)) * tw).astype(np.int64) % tw
        v = ((zz / (tile * 8)) * th).astype(np.int64) % th
        sample = tex[v, u]
        if k == 0 or not have_masks:
            if k == 0:
                color = sample
            continue
        m = _sample_mask(tiles, "a%d" % k, size, ms)
        if m is None:
            continue
        a = m[..., 3:4].astype(np.float32) / 255.0
        color = color * (1 - a) + sample * a
    if not have_masks:
        # sin mascaras: capa dominante de cada punto del .wld
        n = wld.grid
        ctl = np.frombuffer(wld.textures, np.uint8).reshape(n, n)
        gi = np.clip((zz / 2).astype(int), 0, n - 1)
        gj = np.clip((xx / 2).astype(int), 0, n - 1)
        dom = ctl[gi, gj]
        for k, layer in enumerate(wld.layers[:8]):
            tex = _texture(assets, layer["Texture"].text)
            if tex is not None:
                color[dom == k] = tex.reshape(-1, 3).mean(0)
    if have_masks:
        light = _sample_mask(tiles, "l", size, ms)
        if light is not None:
            color = color * (light[..., :3].astype(np.float32) / 255.0) * 1.15
    # relieve suave para que se lean las laderas
    n = wld.grid
    H = np.frombuffer(wld.heights, "<u2").reshape(n, n).astype(np.float32) * 0.02
    gi = np.clip((zz / (ms / (n - 1))).astype(int), 0, n - 1)
    gj = np.clip((xx / (ms / (n - 1))).astype(int), 0, n - 1)
    hs = H[gi, gj]
    gy, gx = np.gradient(hs)
    shade = np.clip(1.0 + (-gx - gy) * 0.08, 0.75, 1.2)
    color = color * shade[..., None]
    if objects:
        _stamp_objects(color, wld, size, ms)
    img = np.clip(color, 0, 255).astype(np.uint8)[::-1]          # fila 0 = z alto
    return img


def _stamp_objects(color, wld, size, ms):
    """Sombra suave donde hay objetos (casas, arboles...) para ubicarse como en el minimapa original."""
    try:
        groups = getattr(wld, "instances", {})
        for name, items in groups.items():
            if name not in ("Buildings", "Dungeon"):
                continue
            r = 2
            for it in items:
                x, z = it["Pos"][0], it["Pos"][2]
                cx, cz = int(x / ms * size), int(z / ms * size)
                z0, z1, x0, x1 = max(0, cz - r), min(size, cz + r + 1), max(0, cx - r), min(size, cx + r + 1)
                if z0 < z1 and x0 < x1:
                    color[z0:z1, x0:x1] *= 0.8
    except Exception:  # noqa
        pass


def encode_like(img, original, name):
    """Bytes de la imagen en el mismo formato y tamano que el minimapa original."""
    from .texconv import png_to_texture, write_png
    rgba = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    data, _d, _w = png_to_texture("minimap.png", write_png(rgba), original, name)
    return data
