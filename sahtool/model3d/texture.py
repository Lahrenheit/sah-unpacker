# -*- coding: utf-8 -*-
"""Texturas para el visor 3D: .dds (DXT1/3/5 y sin comprimir) decodificadas con numpy, y .tga/.bmp
con los decodificadores del visor de imagenes. Devuelven un array (alto, ancho, 4) uint8 RGBA."""
import struct

import numpy as np

WHITE = np.full((1, 1, 4), 255, dtype=np.uint8)


def _expand565(c):
    r = ((c >> 11) & 31).astype(np.uint32)
    g = ((c >> 5) & 63).astype(np.uint32)
    b = (c & 31).astype(np.uint32)
    return np.stack(((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)), axis=-1).astype(np.int32)


def _dxt(w, h, fmt, data):
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
    bpb = 8 if fmt == "DXT1" else 16
    need = bw * bh * bpb
    raw = np.frombuffer(data[:need], dtype=np.uint8)
    if len(raw) < need:
        raw = np.concatenate((raw, np.zeros(need - len(raw), dtype=np.uint8)))
    blk = raw.reshape(-1, bpb)
    col = blk[:, -8:]
    c0 = col[:, 0].astype(np.uint32) | (col[:, 1].astype(np.uint32) << 8)
    c1 = col[:, 2].astype(np.uint32) | (col[:, 3].astype(np.uint32) << 8)
    bits = col[:, 4:8].copy().view("<u4").reshape(-1)
    p0, p1 = _expand565(c0), _expand565(c1)
    four = (c0 > c1) | (fmt != "DXT1")
    p2 = np.where(four[:, None], (2 * p0 + p1) // 3, (p0 + p1) // 2)
    p3 = np.where(four[:, None], (p0 + 2 * p1) // 3, 0)
    n = len(blk)
    pal = np.empty((n, 4, 4), dtype=np.uint8)
    pal[:, 0, :3], pal[:, 1, :3], pal[:, 2, :3], pal[:, 3, :3] = p0, p1, p2, p3
    pal[:, :, 3] = 255
    pal[:, 3, 3] = np.where(four, 255, 0)
    shifts = (2 * np.arange(16)).astype(np.uint32)
    idx = (bits[:, None] >> shifts) & 3
    px = pal[np.arange(n)[:, None], idx]                         # (n, 16, 4)
    if fmt == "DXT3":
        a = blk[:, :8].copy().view("<u8").reshape(-1)
        px[:, :, 3] = (((a[:, None] >> (4 * np.arange(16, dtype=np.uint64))) & 15) * 17).astype(np.uint8)
    elif fmt == "DXT5":
        a0, a1 = blk[:, 0].astype(np.int32), blk[:, 1].astype(np.int32)
        ab = np.zeros((n, 8), dtype=np.uint8)
        ab[:, :6] = blk[:, 2:8]
        abits = ab.view("<u8").reshape(-1)
        k = np.arange(1, 7)
        big = a0 > a1
        al = np.empty((n, 8), dtype=np.int32)
        al[:, 0], al[:, 1] = a0, a1
        al[:, 2:8] = np.where(big[:, None], ((7 - k) * a0[:, None] + k * a1[:, None]) // 7, 0)
        small = np.concatenate((((5 - k[:4]) * a0[:, None] + k[:4] * a1[:, None]) // 5,
                                np.zeros((n, 1), np.int32), np.full((n, 1), 255, np.int32)), axis=1)
        al[:, 2:8] = np.where(big[:, None], al[:, 2:8], small)
        aidx = (abits[:, None] >> (3 * np.arange(16, dtype=np.uint64))) & 7
        px[:, :, 3] = al[np.arange(n)[:, None], aidx.astype(np.int64)].astype(np.uint8)
    img = px.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)
    return img[:h, :w]


def _masked(w, h, data, bpp, masks, bottom_up=False):
    step = bpp // 8
    need = w * h * step
    raw = np.frombuffer(data[:need], dtype=np.uint8)
    if len(raw) < need:
        raise ValueError("DDS incompleto")
    raw = raw.reshape(h * w, step)
    v = np.zeros(h * w, dtype=np.uint32)
    for i in range(step):
        v |= raw[:, i].astype(np.uint32) << (8 * i)
    out = np.empty((h * w, 4), dtype=np.uint8)
    for c, m in enumerate(masks):
        if not m:
            out[:, c] = 255
            continue
        shift = (m & -m).bit_length() - 1
        top = m >> shift
        out[:, c] = ((v >> shift) & top) * 255 // top
    img = out.reshape(h, w, 4)
    return img[::-1] if bottom_up else img


def decode_dds_np(data):
    if data[:4] != b"DDS ":
        raise ValueError("no es un DDS")
    h, w = struct.unpack_from("<II", data, 12)
    pf_flags, fourcc, bpp = struct.unpack_from("<I4sI", data, 80)
    masks = struct.unpack_from("<IIII", data, 92)
    off = 128
    if fourcc == b"DX10":
        dxgi, = struct.unpack_from("<I", data, 128)
        off = 148
        fourcc = {70: b"DXT1", 71: b"DXT1", 72: b"DXT1", 73: b"DXT3", 74: b"DXT3", 75: b"DXT3",
                  76: b"DXT5", 77: b"DXT5", 78: b"DXT5"}.get(dxgi)
        if fourcc is None:
            if dxgi in (87, 88, 91):
                return _masked(w, h, data[off:], 32, (0xFF0000, 0xFF00, 0xFF, 0xFF000000))
            if dxgi in (28, 29):
                return _masked(w, h, data[off:], 32, (0xFF, 0xFF00, 0xFF0000, 0xFF000000))
            raise ValueError("DXGI %d no soportado" % dxgi)
    if pf_flags & 4 and fourcc in (b"DXT1", b"DXT2", b"DXT3", b"DXT4", b"DXT5"):
        f = {b"DXT2": "DXT3", b"DXT4": "DXT5"}.get(fourcc, fourcc.decode())
        return _dxt(w, h, f, data[off:])
    if pf_flags & 4:
        raise ValueError("formato %r no soportado" % fourcc)
    if bpp not in (16, 24, 32):
        raise ValueError("%d bits no soportado" % bpp)
    if not pf_flags & 1:
        masks = masks[:3] + (0,)
    return _masked(w, h, data[off:], bpp, masks)


def decode_texture(name, data, limit=1024):
    """Bytes de una textura -> array RGBA. Las muy grandes se achican (el visor no necesita mas)."""
    low = name.lower()
    if low.endswith(".dds") or data[:4] == b"DDS ":
        img = decode_dds_np(data)
    else:
        from ..imaging import decode_tga, decode_bmp
        dec = decode_bmp if low.endswith(".bmp") or data[:2] == b"BM" else decode_tga
        r = dec(data)
        w, h, rgba = r[0], r[1], r[2]
        img = np.frombuffer(bytes(rgba), dtype=np.uint8).reshape(h, w, 4)
    while max(img.shape[:2]) > limit:
        img = img[::2, ::2]
    return np.ascontiguousarray(img)
