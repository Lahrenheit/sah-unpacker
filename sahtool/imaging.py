# -*- coding: utf-8 -*-
"""Visor: decodificadores propios (sin librerias) de .dds (DXT1/3/5 y sin comprimir),
.tga (normal y RLE) y .bmp, y conversion a PNG para mostrar en la ventana."""
import os
import zlib
import struct

IMG_EXT = (".dds", ".tga", ".bmp", ".png", ".gif", ".jpg", ".jpeg")
TXT_EXT = (".txt", ".ini", ".csv", ".sql", ".xml", ".cfg", ".lua", ".htm", ".html", ".log",
           ".json", ".inf", ".lst")


def _rgb565(c):
    r, g, b = (c >> 11) & 31, (c >> 5) & 63, c & 31
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


def decode_dxt(w, h, fmt, data, step=1):
    """DXT1/DXT3/DXT5 tomando 1 de cada 'step' pixeles. Devuelve (ancho, alto, RGBA)."""
    bw, bh = (w + 3) // 4, (h + 3) // 4
    bpb = 8 if fmt == "DXT1" else 16
    ow, oh = (w + step - 1) // step, (h + step - 1) // step
    out = bytearray(ow * oh * 4)
    for by in range(bh):
        ys = [j for j in range(4) if (by * 4 + j) % step == 0 and by * 4 + j < h]
        if not ys:
            continue
        for bx in range(bw):
            xs = [i for i in range(4) if (bx * 4 + i) % step == 0 and bx * 4 + i < w]
            if not xs:
                continue
            o = (by * bw + bx) * bpb
            blk = data[o:o + bpb]
            if len(blk) < bpb:
                continue
            al = abits = None
            if fmt == "DXT5":
                a0, a1 = blk[0], blk[1]
                abits = int.from_bytes(blk[2:8], "little")
                if a0 > a1:
                    al = [a0, a1] + [((7 - k) * a0 + k * a1) // 7 for k in range(1, 7)]
                else:
                    al = [a0, a1] + [((5 - k) * a0 + k * a1) // 5 for k in range(1, 5)] + [0, 255]
                cb = blk[8:16]
            elif fmt == "DXT3":
                abits = int.from_bytes(blk[0:8], "little")
                cb = blk[8:16]
            else:
                cb = blk
            c0, c1, bits = struct.unpack("<HHI", cb)
            r0, g0, b0 = _rgb565(c0)
            r1, g1, b1 = _rgb565(c1)
            if c0 > c1 or fmt != "DXT1":
                pal = [(r0, g0, b0, 255), (r1, g1, b1, 255),
                       ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3, 255),
                       ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3, 255)]
            else:
                pal = [(r0, g0, b0, 255), (r1, g1, b1, 255),
                       ((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2, 255), (0, 0, 0, 0)]
            for j in ys:
                for i in xs:
                    k = j * 4 + i
                    px = pal[(bits >> (2 * k)) & 3]
                    if fmt == "DXT5":
                        a = al[(abits >> (3 * k)) & 7]
                    elif fmt == "DXT3":
                        a = ((abits >> (4 * k)) & 15) * 17
                    else:
                        a = px[3]
                    q = (((by * 4 + j) // step) * ow + (bx * 4 + i) // step) * 4
                    out[q], out[q + 1], out[q + 2], out[q + 3] = px[0], px[1], px[2], a
    return ow, oh, out


def _mask_info(m):
    if not m:
        return 0, 0
    sh = 0
    while not (m >> sh) & 1:
        sh += 1
    bits = 0
    while (m >> (sh + bits)) & 1:
        bits += 1
    return sh, bits


def _decode_masked(w, h, data, bpp, masks, step, bottom_up=False):
    """Pixeles sin comprimir con mascaras R,G,B,A (DDS y BMP de 16/24/32 bits)."""
    bypp = bpp // 8
    pitch = w * bypp
    ow, oh = (w + step - 1) // step, (h + step - 1) // step
    out = bytearray(ow * oh * 4)
    infos = [_mask_info(m) for m in masks]
    fast = bpp in (24, 32) and masks[:3] == (0xFF0000, 0xFF00, 0xFF)
    for y in range(0, h, step):
        sy = (h - 1 - y) if bottom_up else y
        row = data[sy * pitch:(sy + 1) * pitch]
        q = (y // step) * ow * 4
        if fast:
            px = bytes(row).ljust(pitch, b"\0")
            out[q + 2:q + ow * 4:4] = px[0::bypp * step][:ow]
            out[q + 1:q + ow * 4:4] = px[1::bypp * step][:ow]
            out[q + 0:q + ow * 4:4] = px[2::bypp * step][:ow]
            if bpp == 32 and masks[3]:
                out[q + 3:q + ow * 4:4] = px[3::bypp * step][:ow]
            else:
                out[q + 3:q + ow * 4:4] = b"\xff" * ow
            continue
        for x in range(0, w, step):
            v = int.from_bytes(row[x * bypp:(x + 1) * bypp], "little")
            vals = []
            for (sh, bits), m in zip(infos, masks):
                if not bits:
                    vals.append(None)
                    continue
                c = (v & m) >> sh
                vals.append(c * 255 // ((1 << bits) - 1))
            r, g, b, a = vals
            if r is None and g is None and b is None:      # luminancia
                r = g = b = 0
            if g is None and b is None and r is not None:  # L8 / L16
                g = b = r
            qq = q + (x // step) * 4
            out[qq:qq + 4] = bytes((r or 0, g or 0, b or 0, 255 if a is None else a))
    return ow, oh, out


def decode_dds(data, step=1):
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
            if dxgi in (87, 88, 91):           # B8G8R8A8 / B8G8R8X8
                return _decode_masked(w, h, data[off:], 32, (0xFF0000, 0xFF00, 0xFF, 0xFF000000), step)
            if dxgi in (28, 29):               # R8G8B8A8
                return _decode_masked(w, h, data[off:], 32, (0xFF, 0xFF00, 0xFF0000, 0xFF000000), step)
            raise ValueError("DXGI %d no soportado" % dxgi)
    if pf_flags & 4 and fourcc in (b"DXT1", b"DXT2", b"DXT3", b"DXT4", b"DXT5"):
        f = {b"DXT2": "DXT3", b"DXT4": "DXT5"}.get(fourcc, fourcc.decode())
        return decode_dxt(w, h, f, data[off:], step) + ("%dx%d  %s" % (w, h, f),)
    if pf_flags & 4:
        raise ValueError("formato %r no soportado" % fourcc)
    if bpp not in (8, 16, 24, 32):
        raise ValueError("%d bits no soportado" % bpp)
    if not pf_flags & 1:
        masks = masks[:3] + (0,)
    r = _decode_masked(w, h, data[off:], bpp, masks, step)
    return r + ("%dx%d  %d bits" % (w, h, bpp),)


def decode_tga(data, step=1):
    idlen, cmtype, itype = data[0], data[1], data[2]
    cmfirst, cmlen, cmbits = struct.unpack_from("<HHB", data, 3)
    w, h, bpp, desc = struct.unpack_from("<HHBB", data, 12)
    if itype not in (1, 2, 3, 9, 10, 11):
        raise ValueError("TGA tipo %d no soportado" % itype)
    p = 18 + idlen
    pal = None
    if cmtype == 1:
        cb = (cmbits + 7) // 8
        pal = data[p:p + cmlen * cb]
        p += cmlen * cb
    bypp = (bpp + 7) // 8
    npx = w * h
    if itype in (9, 10, 11):                  # RLE
        raw = bytearray()
        need = npx * bypp
        while len(raw) < need and p < len(data):
            c = data[p]; p += 1
            n = (c & 0x7F) + 1
            if c & 0x80:
                raw += data[p:p + bypp] * n
                p += bypp
            else:
                raw += data[p:p + n * bypp]
                p += n * bypp
        px = bytes(raw[:need])
    else:
        px = data[p:p + npx * bypp]
    if len(px) < npx * bypp:
        raise ValueError("TGA incompleto")
    rgba = bytearray(npx * 4)
    if itype in (3, 11):                        # escala de grises
        g = px[0::bypp]
        rgba[0::4] = g; rgba[1::4] = g; rgba[2::4] = g
        rgba[3::4] = px[1::bypp] if bypp == 2 else b"\xff" * npx
    elif itype in (1, 9):                       # con paleta
        cb = (cmbits + 7) // 8
        for i in range(npx):
            k = (px[i] - cmfirst) * cb
            c = pal[k:k + cb]
            if cb >= 3:
                rgba[i * 4:i * 4 + 4] = bytes((c[2], c[1], c[0], c[3] if cb == 4 else 255))
    elif bypp in (3, 4):
        rgba[0::4] = px[2::bypp]; rgba[1::4] = px[1::bypp]; rgba[2::4] = px[0::bypp]
        rgba[3::4] = px[3::bypp] if bypp == 4 and (desc & 15) else b"\xff" * npx
    elif bypp == 2:                             # A1R5G5B5
        for i in range(npx):
            v = px[i * 2] | (px[i * 2 + 1] << 8)
            rgba[i * 4:i * 4 + 4] = bytes((((v >> 10) & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31,
                                           (v & 31) * 255 // 31, 255))
    else:
        raise ValueError("TGA de %d bits no soportado" % bpp)
    if not desc & 0x20:                         # origen abajo: dar vuelta
        rows = [rgba[y * w * 4:(y + 1) * w * 4] for y in range(h)]
        rgba = bytearray(b"".join(reversed(rows)))
    ow, oh, out = _downsample(w, h, rgba, step)
    return ow, oh, out, "%dx%d  %d bits%s" % (w, h, bpp, " RLE" if itype > 8 else "")


def decode_bmp(data, step=1):
    if data[:2] != b"BM":
        raise ValueError("no es un BMP")
    off, = struct.unpack_from("<I", data, 10)
    hsz, w, h, _, bpp, comp = struct.unpack_from("<IiiHHI", data, 14)
    bottom_up = h > 0
    h = abs(h)
    pitch = ((w * bpp + 31) // 32) * 4
    if bpp in (24, 32) and comp in (0, 3):
        masks = (0xFF0000, 0xFF00, 0xFF, 0)
        if comp == 3 and hsz >= 52:
            masks = struct.unpack_from("<IIII" if hsz >= 56 else "<III", data, 54)
            masks = tuple(masks) + ((0,) if len(masks) == 3 else ())
        rgba = bytearray(w * h * 4)
        for y in range(h):
            sy = (h - 1 - y) if bottom_up else y
            row = data[off + sy * pitch:off + sy * pitch + w * bpp // 8]
            q = y * w * 4
            sub = _decode_masked(w, 1, row, bpp, masks, 1)[2]
            rgba[q:q + w * 4] = sub
        ow, oh, out = _downsample(w, h, rgba, step)
        return ow, oh, out, "%dx%d  %d bits" % (w, h, bpp)
    if bpp == 8 and comp == 0:
        ncol, = struct.unpack_from("<I", data, 46)
        ncol = ncol or 256
        pal = data[14 + hsz:14 + hsz + ncol * 4]
        rgba = bytearray(w * h * 4)
        for y in range(h):
            sy = (h - 1 - y) if bottom_up else y
            row = data[off + sy * pitch:off + sy * pitch + w]
            for x, k in enumerate(row):
                c = pal[k * 4:k * 4 + 3]
                q = (y * w + x) * 4
                rgba[q:q + 4] = bytes((c[2], c[1], c[0], 255))
        ow, oh, out = _downsample(w, h, rgba, step)
        return ow, oh, out, "%dx%d  8 bits" % (w, h)
    raise ValueError("BMP %d bits / compresion %d no soportado" % (bpp, comp))


def _downsample(w, h, rgba, step):
    if step == 1:
        return w, h, rgba
    ow, oh = (w + step - 1) // step, (h + step - 1) // step
    out = bytearray(ow * oh * 4)
    for y in range(oh):
        row = rgba[(y * step) * w * 4:(y * step + 1) * w * 4]
        q = y * ow * 4
        for c in range(4):
            out[q + c:q + ow * 4:4] = row[c::4 * step][:ow]
    return ow, oh, out


def _png_rgb(w, h, raw):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def rgba_to_png(ow, oh, rgba, box, ignore_alpha):
    """Escala a box x box (vecino mas cercano) y compone la transparencia sobre un tablero gris."""
    sc = min(box / ow, box / oh, 4.0)
    nw, nh = max(1, int(ow * sc)), max(1, int(oh * sc))
    xi = [min(ow - 1, int(x / sc)) * 4 for x in range(nw)]
    raw = bytearray()
    for y in range(nh):
        base = min(oh - 1, int(y / sc)) * ow * 4
        row = bytearray(nw * 3)
        for x in range(nw):
            q = base + xi[x]
            r, g, b, a = rgba[q], rgba[q + 1], rgba[q + 2], rgba[q + 3]
            if a != 255 and not ignore_alpha:
                bg = 205 if ((x >> 3) + (y >> 3)) & 1 else 140
                r = (r * a + bg * (255 - a)) // 255
                g = (g * a + bg * (255 - a)) // 255
                b = (b * a + bg * (255 - a)) // 255
            row[x * 3:x * 3 + 3] = bytes((r, g, b))
        raw += b"\0" + row
    return _png_rgb(nw, nh, bytes(raw))


def image_preview(name, data, box=440, ignore_alpha=False):
    """Devuelve (png, info) para .dds/.tga/.bmp (decodificador propio, sin librerias)."""
    ext = os.path.splitext(name.lower())[1]
    if ext == ".dds":
        h, w = struct.unpack_from("<II", data, 12)
    elif ext == ".tga":
        w, h = struct.unpack_from("<HH", data, 12)
    elif ext == ".bmp":
        w, h = struct.unpack_from("<ii", data, 18)
        h = abs(h)
    else:
        raise ValueError("formato no soportado")
    if not (0 < w <= 16384 and 0 < h <= 16384):
        raise ValueError("tama\u00f1o inv\u00e1lido %dx%d" % (w, h))
    step = 1
    while max(w, h) // step > 1024:
        step *= 2
    dec = {".dds": decode_dds, ".tga": decode_tga, ".bmp": decode_bmp}[ext]
    ow, oh, rgba, info = dec(data, step)
    return rgba_to_png(ow, oh, rgba, box, ignore_alpha), info


def text_preview(data):
    for enc in ("utf-8", "cp949", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("latin-1")


def read_entry(s, e, limit=64 << 20):
    with open(s.saf, "rb") as f:
        f.seek(e.offset)
        return f.read(min(e.size, limit))
