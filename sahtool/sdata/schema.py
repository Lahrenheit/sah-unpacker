# -*- coding: utf-8 -*-
"""Motor de estructuras binarias para los .SData.

Una estructura es una lista de campos (nombre, tipo, ep_min, ep_max). Tipos:
    'u8' 'i8' 'u16' 'i16' 'u32' 'i32' 'u64' 'i64' 'f32'
    'str'                       u32 largo + bytes (con el \\0 incluido en el largo)
    'wstr'                      u32 cantidad de caracteres + UTF-16 (MLX2, Seff)
    'bstr'                      u8 largo + bytes
    ('list', N, Estructura)     lista de N elementos (N = int, None = u32 delante, o funcion(ep))
    ('raw', N)                  N bytes tal cual (no se muestran: firmas, bloques sin editar)
    ('cond', f, Estructura)     estructura que esta solo si f(campos ya leidos) (si no: ceros)
Los valores leidos son dicts. Los textos guardan sus bytes originales: si no se editan se vuelven
a escribir exactos (algunos archivos tienen dobles \\0), asi un archivo sin cambios queda identico.
"""
import struct

SCALARS = {"u8": "<B", "i8": "<b", "u16": "<H", "i16": "<h", "u32": "<I", "i32": "<i",
           "u64": "<Q", "i64": "<q", "f32": "<f"}
_ST = {k: struct.Struct(v) for k, v in SCALARS.items()}
RANGES = {"u8": (0, 255), "i8": (-128, 127), "u16": (0, 65535), "i16": (-32768, 32767),
          "u32": (0, 2 ** 32 - 1), "i32": (-2 ** 31, 2 ** 31 - 1), "u64": (0, 2 ** 64 - 1),
          "i64": (-2 ** 63, 2 ** 63 - 1)}


class Text:
    """Texto de un SData: bytes originales + texto visible."""
    __slots__ = ("raw", "_orig", "enc")

    def __init__(self, raw, enc):
        self.raw, self._orig, self.enc = raw, raw, enc

    @property
    def wide(self):
        return self.enc.startswith("utf-16")

    @property
    def text(self):
        if self.wide:
            return self.raw.decode(self.enc, errors="replace").split("\0", 1)[0]
        return self.raw.split(b"\0", 1)[0].decode(self.enc, errors="replace")

    def set(self, value):
        if value == self.text:
            return
        if self.wide:                         # con terminador solo si el original lo tenia
            end = b"\0\0" if self._orig.endswith(b"\0\0") else b""
        else:
            end = b"\0" if not self._orig or self._orig.endswith(b"\0") else b""
        self.raw = value.encode(self.enc, errors="replace") + end

    def copy(self):
        t = Text(self.raw, self.enc)
        return t


TEXT_TYPES = ("str", "wstr", "bstr")


def is_text(t):
    return t in TEXT_TYPES or (isinstance(t, tuple) and t[0] == "fstr")


def default(fields, ep):
    """Valores en cero para una estructura (campos 'cond' ausentes)."""
    out = {}
    for f in fields:
        if not active(f, ep):
            continue
        t = f[1]
        if t in TEXT_TYPES:
            out[f[0]] = Text(b"", "utf-16-le" if t == "wstr" else "cp1252")
        elif isinstance(t, str):
            out[f[0]] = 0.0 if t == "f32" else 0
        elif t[0] == "raw":
            out[f[0]] = bytes(t[1])
        elif t[0] == "rest":
            out[f[0]] = b""
        elif t[0] == "fstr":
            out[f[0]] = Text(bytes(t[1]), "cp1252")
        elif t[0] == "cond":
            out[f[0]] = default(t[2], ep)
        else:
            n = t[1](ep) if callable(t[1]) else (t[1] if isinstance(t[1], int) else 0)
            out[f[0]] = [_default_value(t[2], ep) for _ in range(n)]
    return out


def _default_value(t, ep):
    if isinstance(t, list):
        return default(t, ep)
    return default([("v", t, None, None)], ep)["v"]


# ---------------------------------------------------------------- cambiar de episodio
def convert_ep(fields, v, ep_from, ep_to):
    """Pasa una estructura leida con ep_from a ep_to: los campos que no existen en el destino se quitan, los nuevos
    quedan en cero y las listas de largo fijo se completan o se cortan."""
    out = {}
    for f in fields:
        if not active(f, ep_to):
            continue
        name, t = f[0], f[1]
        if name in v:                       # (el mismo campo puede cambiar de tipo: Range u8 en EP5, u16 en EP6)
            val = _convert_value(t, v[name], ep_from, ep_to)
            if isinstance(t, str) and t in RANGES and isinstance(val, int):
                lo, hi = RANGES[t]
                val = min(hi, max(lo, val))
            out[name] = val
        else:
            out[name] = _default_value(t, ep_to) if not (isinstance(t, tuple) and t[0] == "cond") else \
                default(t[2], ep_to)
    return out


def _convert_value(t, x, ep_from, ep_to):
    if isinstance(t, list):
        return convert_ep(t, x, ep_from, ep_to)
    if isinstance(t, str) or t[0] in ("fstr", "raw", "rest"):
        return deepcopy(x)
    if t[0] == "cond":
        return convert_ep(t[2], x, ep_from, ep_to)
    _kind, count, sub = t
    items = [_convert_value(sub, it, ep_from, ep_to) for it in x]
    n = count(ep_to) if callable(count) else count
    if n is not None:
        items = items[:n] + [_default_value(sub, ep_to) for _ in range(n - len(items))]
    return items


def F(name, typ, ep_min=None, ep_max=None):
    return (name, typ, ep_min, ep_max)


def active(field, ep):
    _, _, lo, hi = field
    return (lo is None or ep >= lo) and (hi is None or ep <= hi)


class Reader:
    def __init__(self, data, ep, enc):
        self.d, self.p, self.ep, self.enc = data, 0, ep, enc

    def scalar(self, t):
        st = _ST[t]
        v = st.unpack_from(self.d, self.p)[0]
        self.p += st.size
        return v

    def text(self, t="str"):
        n = self.scalar("u8" if t == "bstr" else "u32")
        if t == "wstr":
            n *= 2
        if n > len(self.d) - self.p:
            raise ValueError("texto fuera del archivo en 0x%X" % self.p)
        raw = self.d[self.p:self.p + n]
        self.p += n
        return Text(raw, "utf-16-le" if t == "wstr" else self.enc)

    def struct(self, fields):
        out = {}
        for f in fields:
            if not active(f, self.ep):
                continue
            t = f[1]
            if isinstance(t, tuple) and t[0] == "cond":
                out[f[0]] = self.struct(t[2]) if t[1](out) else default(t[2], self.ep)
            else:
                out[f[0]] = self.value(t)
        return out

    def value(self, t):
        if isinstance(t, str):
            return self.text(t) if t in TEXT_TYPES else self.scalar(t)
        if t[0] == "rest":                               # lo que sobra al final (relleno de algunos archivos)
            raw = bytes(self.d[self.p:])
            self.p = len(self.d)
            return raw
        if t[0] in ("raw", "fstr"):
            n = t[1]
            if n > len(self.d) - self.p:
                raise ValueError("bloque fuera del archivo en 0x%X" % self.p)
            self.p += n
            raw = bytes(self.d[self.p - n:self.p])
            return Text(raw, self.enc) if t[0] == "fstr" else raw
        kind, count, sub = t
        n = count(self.ep) if callable(count) else count
        if n is None:
            n = self.scalar("u32")
            if n > len(self.d):
                raise ValueError("cantidad imposible (%d) en 0x%X" % (n, self.p))
        return [self.value(sub) if not isinstance(sub, list) else self.struct(sub) for _ in range(n)]


class Writer:
    def __init__(self, ep):
        self.out, self.ep = bytearray(), ep

    def struct(self, fields, v):
        for f in fields:
            if not active(f, self.ep):
                continue
            t = f[1]
            if isinstance(t, tuple) and t[0] == "cond":
                if t[1](v):
                    self.struct(t[2], v[f[0]])
            else:
                self.value(t, v[f[0]])

    def value(self, t, v):
        if isinstance(t, str):
            if t == "str":
                self.out += struct.pack("<I", len(v.raw)) + v.raw
            elif t == "wstr":
                self.out += struct.pack("<I", len(v.raw) // 2) + v.raw
            elif t == "bstr":
                if len(v.raw) > 255:
                    raise ValueError("texto de mas de 255 bytes")
                self.out += struct.pack("<B", len(v.raw)) + v.raw
            else:
                self.out += _ST[t].pack(v)
            return
        if t[0] == "rest":
            self.out += v
            return
        if t[0] == "raw":
            if len(v) != t[1]:
                raise ValueError("el bloque debe tener %d bytes" % t[1])
            self.out += v
            return
        if t[0] == "fstr":                              # texto de largo fijo, relleno con ceros
            raw = v.raw
            if len(raw) > t[1]:
                raise ValueError("texto de mas de %d bytes" % (t[1] - 1))
            self.out += raw + bytes(t[1] - len(raw))
            return
        kind, count, sub = t
        n = count(self.ep) if callable(count) else count
        if n is None:
            self.out += struct.pack("<I", len(v))
        elif len(v) != n:
            raise ValueError("la lista debe tener %d elementos" % n)
        for item in v:
            if isinstance(sub, list):
                self.struct(sub, item)
            else:
                self.value(sub, item)


def parse(data, fields, ep, enc):
    r = Reader(data, ep, enc)
    v = r.struct(fields)
    return v, r.p


def build(fields, v, ep):
    w = Writer(ep)
    w.struct(fields, v)
    return bytes(w.out)


def deepcopy(v):
    if isinstance(v, dict):
        return {k: deepcopy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [deepcopy(x) for x in v]
    if isinstance(v, Text):
        return v.copy()
    return v


# ---------------------------------------------------------------- columnas para la tabla
def columns(fields, ep, prefix=(), label=""):
    """Columnas editables de una fila: [(etiqueta, ruta, tipo)]. Las listas de tamano fijo se
    despliegan: Items[3].Type -> 'Items4.Type'."""
    out = []
    for f in fields:
        if not active(f, ep):
            continue
        name, t = f[0], f[1]
        lab = (label + "." if label else "") + name
        if isinstance(t, str) or t[0] == "fstr":
            out.append((lab, prefix + (name,), t))
            continue
        if t[0] in ("raw", "rest"):
            continue                                   # bloques sin editar
        if t[0] == "cond":                             # sus campos van con su nombre, sin prefijo
            out += columns(t[2], ep, prefix + (name,), label)
            continue
        _, count, sub = t
        n = count(ep) if callable(count) else count
        if n is None:
            continue                                   # listas variables: no van en la fila
        for i in range(n):
            base = "%s%d" % (lab, i + 1)
            if isinstance(sub, list):
                if len([x for x in sub if active(x, ep)]) == 1:
                    s0 = [x for x in sub if active(x, ep)][0]
                    out.append((base, prefix + (name, i, s0[0]), s0[1]))
                else:
                    out += columns(sub, ep, prefix + (name, i), base)
            else:
                out.append((base, prefix + (name, i), sub))
    return out


def get(row, path):
    v = row
    for k in path:
        v = v[k]
    return v


def set_value(row, path, typ, text):
    """Asigna text (str) en la ruta, validando el tipo. Levanta ValueError si no es valido."""
    parent = get(row, path[:-1])
    key = path[-1]
    if is_text(typ):
        parent[key].set(text)
        return
    if typ == "f32":
        parent[key] = float(text.replace(",", "."))
        return
    v = int(text.strip(), 0)
    lo, hi = RANGES[typ]
    if not lo <= v <= hi:
        raise ValueError("%s: %d fuera de rango (%d a %d)" % (typ, v, lo, hi))
    parent[key] = v


def show(v):
    if isinstance(v, Text):
        return v.text
    if isinstance(v, float):
        return ("%.4f" % v).rstrip("0").rstrip(".")
    return str(v)
