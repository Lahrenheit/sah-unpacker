# -*- coding: utf-8 -*-
"""Texturas: .dds / .tga / .bmp -> PNG, y PNG (o .tga / .bmp) -> .dds comprimido igual que el original.

Compresion DXT1 / DXT3 / DXT5 propia con numpy (extremos por bloque sobre el eje principal de color, como los
compresores rapidos). Los mipmaps se arman promediando 2x2. Sin Pillow; si esta, se usa para leer PNG raros
(entrelazados o de 16 bits).
"""
import struct
import zlib

import numpy as np

from .model3d.texture import decode_dds_np


# ------------------------------------------------------------------ leer
def dds_info(data):
    """(ancho, alto, formato, mipmaps) de un .dds. formato: DXT1 / DXT3 / DXT5 / ARGB / RGB."""
    if data[:4] != b"DDS ":
        return None
    h, w = struct.unpack_from("<II", data, 12)
    mips = max(1, struct.unpack_from("<I", data, 28)[0])
    flags, four, bpp = struct.unpack_from("<I4sI", data, 80)
    if flags & 4:
        f = {b"DXT2": "DXT3", b"DXT4": "DXT5"}.get(four, four.decode("ascii", "replace"))
    else:
        f = "ARGB" if (flags & 1 and bpp == 32) else "RGB"
    return w, h, f, mips


def to_rgba(name, data):
    """Bytes de una textura -> array (alto, ancho, 4) uint8."""
    low = name.lower()
    if low.endswith(".png") or data[:8] == b"\x89PNG\r\n\x1a\n":
        return read_png(data)
    if low.endswith(".dds") or data[:4] == b"DDS ":
        return decode_dds_np(data)
    from .imaging import decode_tga, decode_bmp
    dec = decode_bmp if low.endswith(".bmp") or data[:2] == b"BM" else decode_tga
    r = dec(data)
    return np.frombuffer(bytes(r[2]), dtype=np.uint8).reshape(r[1], r[0], 4).copy()


def read_png(data):
    try:
        import io
        from PIL import Image
    except ImportError:
        return _read_png(data)
    return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA")).copy()


def _read_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no es un PNG")
    pos, idat, pal, trns = 8, bytearray(), None, None
    w = h = depth = ctype = inter = None
    while pos < len(data):
        n, = struct.unpack_from(">I", data, pos)
        t = data[pos + 4:pos + 8]
        d = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if t == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", d)
        elif t == b"IDAT":
            idat += d
        elif t == b"PLTE":
            pal = np.frombuffer(d, dtype=np.uint8).reshape(-1, 3)
        elif t == b"tRNS":
            trns = d
        elif t == b"IEND":
            break
    if depth != 8 or inter:
        raise ValueError("PNG de %s bits / entrelazado no soportado" % depth)
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    out = np.zeros((h, stride), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.int32)
    p = 0
    for y in range(h):
        f = raw[p]
        line = np.frombuffer(raw, dtype=np.uint8, count=stride, offset=p + 1).astype(np.int32)
        p += 1 + stride
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        elif f == 1:
            cur = (np.cumsum(line.reshape(w, ch), axis=0) & 255).reshape(stride)
        else:
            cur = line.copy()
            pl = prev.tolist()
            cl = cur.tolist()
            if f == 3:
                for i in range(stride):
                    a = cl[i - ch] if i >= ch else 0
                    cl[i] = (cl[i] + ((a + pl[i]) >> 1)) & 255
            else:
                for i in range(stride):
                    a = cl[i - ch] if i >= ch else 0
                    b = pl[i]
                    c = pl[i - ch] if i >= ch else 0
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    cl[i] = (cl[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            cur = np.array(cl, dtype=np.int32)
        out[y] = cur
        prev = cur
    px = out.reshape(h, w, ch)
    if ctype == 6:
        return px.copy()
    rgba = np.full((h, w, 4), 255, dtype=np.uint8)
    if ctype == 2:
        rgba[..., :3] = px
        if trns and len(trns) >= 6:
            key = struct.unpack(">HHH", trns[:6])
            rgba[..., 3][(px == np.array(key, dtype=np.uint8)).all(-1)] = 0
    elif ctype == 0:
        rgba[..., :3] = px
    elif ctype == 4:
        rgba[..., :3] = px[..., :1]
        rgba[..., 3] = px[..., 1]
    elif ctype == 3:
        rgba[..., :3] = pal[px[..., 0]]
        if trns:
            a = np.full(256, 255, dtype=np.uint8)
            a[:len(trns)] = np.frombuffer(trns, dtype=np.uint8)
            rgba[..., 3] = a[px[..., 0]]
    return rgba


# ------------------------------------------------------------------ escribir PNG
def write_png(img):
    """Array RGBA -> bytes PNG (RGBA, o RGB si es todo opaco)."""
    h, w = img.shape[:2]
    rgb = bool((img[..., 3] == 255).all())
    px = img[..., :3] if rgb else img
    raw = np.zeros((h, 1 + w * px.shape[2]), dtype=np.uint8)
    raw[:, 1:] = px.reshape(h, -1)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if rgb else 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ DXT
def _blocks(img):
    h, w = img.shape[:2]
    bh, bw = (h + 3) // 4, (w + 3) // 4
    pad = np.zeros((bh * 4, bw * 4, 4), dtype=np.uint8)
    pad[:h, :w] = img
    if h % 4:
        pad[h:, :w] = img[-1:, :]
    if w % 4:
        pad[:, w:] = pad[:, w - 1:w]
    return pad.reshape(bh, 4, bw, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(np.float32)


def _to565(c):
    c = np.clip(np.rint(c), 0, 255).astype(np.uint32)
    return ((c[..., 0] >> 3) << 11) | ((c[..., 1] >> 2) << 5) | (c[..., 2] >> 3)


def _from565(v):
    r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
    return np.stack(((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)), -1).astype(np.float32)


def _color_block(px, three=False, transparent=None):
    """px (n,16,3) -> (n, 8) bytes de color DXT. three = modo de 3 colores (DXT1 con transparencia)."""
    n = px.shape[0]
    mean = px.mean(1, keepdims=True)
    d = px - mean
    cov = np.einsum("nki,nkj->nij", d, d)
    axis = np.ones((n, 3), dtype=np.float32)
    for _ in range(8):                                   # metodo de la potencia: eje principal
        axis = np.einsum("nij,nj->ni", cov, axis)
        axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-6)
    t = np.einsum("nki,ni->nk", d, axis)
    lo = mean[:, 0] + axis * t.min(1, keepdims=True)
    hi = mean[:, 0] + axis * t.max(1, keepdims=True)
    c0, c1 = _to565(hi), _to565(lo)
    if three:
        swap = c0 > c1
    else:
        swap = c0 < c1
        eq = c0 == c1
        c1 = np.where(eq & (c0 > 0), c0 - 1, c1)          # siempre c0 > c1 (4 colores)
        c0 = np.where(eq & (c0 == 0), 1, c0)
    c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)
    e0, e1 = _from565(c0), _from565(c1)
    if three:
        pal = np.stack((e0, e1, (e0 + e1) / 2, np.zeros_like(e0)), 1)
    else:
        pal = np.stack((e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3), 1)
    dist = ((px[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(-1)
    if three:
        dist[..., 3] = np.inf
    idx = dist.argmin(-1).astype(np.uint32)
    if three and transparent is not None:
        idx = np.where(transparent, 3, idx)
    bits = (idx << (2 * np.arange(16, dtype=np.uint32))).sum(1).astype(np.uint32)
    out = np.zeros((n, 8), dtype=np.uint8)
    out[:, 0:2] = c0.astype("<u2").view(np.uint8).reshape(n, 2)
    out[:, 2:4] = c1.astype("<u2").view(np.uint8).reshape(n, 2)
    out[:, 4:8] = bits.astype("<u4").view(np.uint8).reshape(n, 4)
    return out


def _alpha5(a):
    """a (n,16) -> (n, 8) bloque alfa de DXT5."""
    n = a.shape[0]
    a0, a1 = a.max(1), a.min(1)
    a1 = np.where(a0 == a1, np.maximum(a0 - 1, 0), a1)
    a0 = np.where(a0 == a1, a0 + 1, a0)
    a0, a1 = np.clip(a0, 0, 255), np.clip(a1, 0, 255)
    lv = np.stack([a0, a1] + [((7 - i) * a0 + i * a1) / 7 for i in range(1, 7)], 1)
    idx = np.abs(a[:, :, None] - lv[:, None, :]).argmin(-1).astype(np.uint64)
    bits = (idx << (3 * np.arange(16, dtype=np.uint64))).sum(1).astype(np.uint64)
    out = np.zeros((n, 8), dtype=np.uint8)
    out[:, 0] = a0
    out[:, 1] = a1
    out[:, 2:8] = bits.astype("<u8").view(np.uint8).reshape(n, 8)[:, :6]
    return out


def _alpha3(a):
    q = np.clip(np.rint(a / 17.0), 0, 15).astype(np.uint64)
    bits = (q << (4 * np.arange(16, dtype=np.uint64))).sum(1).astype(np.uint64)
    return bits.astype("<u8").view(np.uint8).reshape(-1, 8)


def encode_level(img, fmt):
    b = _blocks(img)
    rgb, a = b[..., :3], b[..., 3]
    if fmt == "DXT1":
        transp = a < 128
        has = transp.any(1)
        out = _color_block(rgb, False)
        if has.any():
            out[has] = _color_block(rgb[has], True, transp[has])
        return out.tobytes()
    col = _color_block(rgb, False)
    alpha = _alpha5(a) if fmt == "DXT5" else _alpha3(a)
    return np.concatenate((alpha, col), 1).tobytes()


def _half(img):
    h, w = img.shape[:2]
    nh, nw = max(1, h // 2), max(1, w // 2)
    f = img[:nh * 2 if h > 1 else 1, :nw * 2 if w > 1 else 1].astype(np.float32)
    if h > 1:
        f = (f[0::2] + f[1::2]) / 2
    if w > 1:
        f = (f[:, 0::2] + f[:, 1::2]) / 2
    return np.clip(np.rint(f), 0, 255).astype(np.uint8)


def encode_dds(img, fmt="DXT5", mips=0):
    """Array RGBA -> .dds. fmt: DXT1 / DXT3 / DXT5 / ARGB. mips: 0 = todos hasta 1x1, 1 = sin mipmaps."""
    h, w = img.shape[:2]
    full = 1 + int(np.floor(np.log2(max(w, h))))
    mips = full if mips <= 0 else min(mips, full)
    levels, cur = [], img
    for i in range(mips):
        if fmt == "ARGB":
            levels.append(cur[..., [2, 1, 0, 3]].tobytes())
        else:
            levels.append(encode_level(cur, fmt))
        cur = _half(cur)
    hdr = bytearray(128)
    hdr[:4] = b"DDS "
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | (0x20000 if mips > 1 else 0)
    if fmt == "ARGB":
        flags |= 0x8
        pitch = w * 4
    else:
        flags |= 0x80000
        pitch = len(levels[0])
    struct.pack_into("<IIIIIII", hdr, 4, 124, flags, h, w, pitch, 0, mips)
    if fmt == "ARGB":
        struct.pack_into("<II4sIIIII", hdr, 76, 32, 0x41, b"\0\0\0\0", 32,
                         0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    else:
        struct.pack_into("<II4s", hdr, 76, 32, 0x4, fmt.encode())
    caps = 0x1000 | (0x400008 if mips > 1 else 0)
    struct.pack_into("<I", hdr, 108, caps)
    return bytes(hdr) + b"".join(levels)


def png_to_texture(src_name, src_data, like=None, like_name=""):
    """Imagen nueva -> bytes en el formato de la textura que reemplaza (like). Sin like: DXT5 / DXT1 segun alfa.
    Devuelve (bytes, descripcion, avisos)."""
    img = to_rgba(src_name, src_data)
    warn = []
    low = like_name.lower()
    if like is not None and (low.endswith(".tga") or low.endswith(".bmp")):
        h, w = img.shape[:2]
        if low.endswith(".tga"):
            hdr = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 0x28)
            return hdr + img[..., [2, 1, 0, 3]].tobytes(), "TGA %dx%d 32bpp" % (w, h), warn
        row = img[::-1, :, [2, 1, 0]].reshape(h, -1)
        pad = (-row.shape[1]) % 4
        body = np.concatenate((row, np.zeros((h, pad), np.uint8)), 1).tobytes()
        hdr = b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54) + struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0,
                                                                                     len(body), 2835, 2835, 0, 0)
        return hdr + body, "BMP %dx%d 24bpp" % (w, h), warn
    info = dds_info(like) if like is not None else None
    if info:
        ow, oh, fmt, mips = info
        if fmt not in ("DXT1", "DXT3", "DXT5", "ARGB"):
            fmt = "ARGB" if fmt == "RGB" else "DXT5"
        if (img.shape[1], img.shape[0]) != (ow, oh):
            warn.append("size")
        if mips > 1:
            mips = 0
    else:
        fmt = "DXT5" if (img[..., 3] < 255).any() else "DXT1"
        mips = 0
    if fmt == "DXT1" and ((img[..., 3] > 0) & (img[..., 3] < 255)).any():
        warn.append("alpha")
    out = encode_dds(img, fmt, mips)
    i = dds_info(out)
    return out, "DDS %dx%d %s mips=%d" % i, warn
