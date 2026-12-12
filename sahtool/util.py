# -*- coding: utf-8 -*-
"""Nombres (bytes del indice <-> nombres de archivo) y formato de tamanos."""

COPY_BUF = 4 * 1024 * 1024
_BAD = set('<>:"/\\|?*%')


def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return ("%d %s" % (n, u)) if u == "B" else ("%.2f %s" % (n, u))
        n /= 1024.0


def raw_to_fs(raw: bytes) -> str:
    """bytes del indice -> nombre seguro para Windows/Linux (reversible con %XX)."""
    out = []
    for b in raw:
        ch = None
        if b >= 0x20 and b != 0x7F:
            try:
                ch = bytes([b]).decode("cp1252")
            except UnicodeDecodeError:
                ch = None
        if ch is None or ch in _BAD:
            out.append("%%%02X" % b)
        else:
            out.append(ch)
    s = "".join(out)
    if s and s[-1] in ". ":
        s = s[:-1] + "%%%02X" % ord(s[-1])
    if s in (".", ".."):
        s = "".join("%%%02X" % ord(c) for c in s)
    return s


def fs_to_raw(name: str) -> bytes:
    out = bytearray()
    i = 0
    while i < len(name):
        c = name[i]
        if c == "%" and _is_hex(name[i + 1:i + 3]):
            out.append(int(name[i + 1:i + 3], 16))
            i += 3
        else:
            try:
                out += c.encode("cp1252")
            except UnicodeEncodeError:
                raise SystemExit("Nombre no representable (caracter fuera de cp1252): %r" % name)
            i += 1
    return bytes(out)


def _is_hex(s):
    return len(s) == 2 and all(c in "0123456789abcdefABCDEF" for c in s)


def disp(raw):
    return raw.decode("cp1252", errors="replace")
