# -*- coding: utf-8 -*-
"""Cifrado SEED de los .SData de Shaiya (envoltorio "0001CBCEBC5B...", 64 bytes de cabecera).

Adaptado de GX Studio (BSD-3, Spelunkern), que lo adapta de Parsec (MIT, Matias G Ramirez) via
Shaiya GX. Ver la carpeta licenses/. Usa numpy si esta instalado (rapido); si no, una version en
Python puro (lenta para Item.SData, pero funciona).
"""
from struct import Struct, pack_into, unpack_from
from zlib import crc32

from .seed_constants import ROUND_KEYS, SBOXES

SIGNATURE = b"0001CBCEBC5B2784D3FC9A2A9DB84D1C3FEB6E99"
BLOCK = Struct(">4I")
HEADER_SIZE = 64
KEYS = tuple(zip(ROUND_KEYS[::2], ROUND_KEYS[1::2]))
CHUNK_SIZE = 1024 * 1024
M32 = 0xFFFFFFFF

try:
    import numpy as np
    _SB = np.asarray(SBOXES, dtype=np.uint32)
except ImportError:          # sin numpy: version lenta
    np = None


def is_encrypted(raw):
    return raw.startswith(SIGNATURE)


# ---------------------------------------------------------------- numpy
def _sub_np(word):
    a, b, c, d = _SB
    return a[word & 255] ^ b[(word >> 8) & 255] ^ c[(word >> 16) & 255] ^ d[word >> 24]


def _transform_np(data, decrypt):
    keys = KEYS[::-1] if decrypt else KEYS
    output = bytearray(len(data))
    for offset in range(0, len(data), CHUNK_SIZE):
        end = min(offset + CHUNK_SIZE, len(data))
        words = np.frombuffer(data, dtype=">u4", count=(end - offset) // 4, offset=offset)
        l0, l1, r0, r1 = words.reshape(-1, 4).T.astype(np.uint32, order="C")
        for k0, k1 in keys:
            t0 = r0 ^ k0
            t1 = _sub_np(t0 ^ r1 ^ k1)
            t0 = _sub_np(t0 + t1)
            t1 = _sub_np(t0 + t1)
            l0, r0 = r0, l0 ^ (t0 + t1)
            l1, r1 = r1, l1 ^ t1
        enc = np.frombuffer(output, dtype=">u4", count=words.size, offset=offset).reshape(-1, 4)
        enc.T[:] = r0, r1, l0, l1
    return bytes(output)


# ---------------------------------------------------------------- python puro
def _transform_py(data, decrypt):
    keys = KEYS[::-1] if decrypt else KEYS
    a, b, c, d = SBOXES

    def g(w):
        return a[w & 255] ^ b[(w >> 8) & 255] ^ c[(w >> 16) & 255] ^ d[w >> 24]
    out = bytearray(len(data))
    for off in range(0, len(data) - len(data) % 16, 16):
        l0, l1, r0, r1 = BLOCK.unpack_from(data, off)
        for k0, k1 in keys:
            t0 = r0 ^ k0
            t1 = g((t0 ^ r1 ^ k1) & M32)
            t0 = g((t0 + t1) & M32)
            t1 = g((t0 + t1) & M32)
            l0, r0 = r0, l0 ^ ((t0 + t1) & M32)
            l1, r1 = r1, l1 ^ t1
        BLOCK.pack_into(out, off, r0, r1, l0, l1)
    return bytes(out)


def _transform(data, decrypt):
    return _transform_np(data, decrypt) if np is not None else _transform_py(data, decrypt)


def decode(raw):
    """Devuelve (datos_planos, estaba_cifrado)."""
    if not raw.startswith(SIGNATURE):
        return raw, False
    if len(raw) < HEADER_SIZE or len(raw) % BLOCK.size:
        raise ValueError("Cabecera de cifrado incompleta.")
    checksum, size, alternate = unpack_from("<III", raw, 40)
    if not checksum:
        size = alternate
    if not 0 < size <= len(raw) - HEADER_SIZE:
        raise ValueError("La cabecera de cifrado declara un tamaño inválido.")
    plain = _transform(raw[HEADER_SIZE:], decrypt=True)[:size]
    if checksum and crc32(plain) != checksum:
        raise ValueError("El checksum del archivo cifrado no coincide.")
    return plain, True


def encode_like(original, plain):
    """Cifra plain con la misma cabecera que original (si original no estaba cifrado, devuelve plain)."""
    if not original.startswith(SIGNATURE):
        return plain
    try:
        if decode(original)[0] == plain:                    # sin cambios: el original tal cual
            return original
    except ValueError:
        pass
    header = bytearray(original[:HEADER_SIZE])
    shifted = unpack_from("<I", original, 40)[0] == 0      # variante: 0, checksum, tamano (DB*.SData)
    if shifted:
        pack_into("<II", header, 44, crc32(plain), len(plain))
    else:
        pack_into("<II", header, 40, crc32(plain), len(plain))
    pad = -len(plain) % BLOCK.size
    fill = bytes(pad)
    if pad:                                  # mismo relleno que el original (algunos DB*.SData no usan ceros)
        try:
            size = unpack_from("<I", original, 48 if shifted else 44)[0]
            if -size % BLOCK.size == pad and len(original) - HEADER_SIZE >= size + pad:
                start = HEADER_SIZE + (size // BLOCK.size) * BLOCK.size
                last = _transform(original[start:start + BLOCK.size], decrypt=True)
                fill = last[size % BLOCK.size:size % BLOCK.size + pad]
        except Exception:  # noqa
            fill = bytes(pad)
    padded = plain + fill
    return bytes(header) + _transform(padded, decrypt=False)
