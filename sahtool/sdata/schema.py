# -*- coding: utf-8 -*-
"""Motor de estructuras binarias para los .SData.

Una estructura es una lista de campos (nombre, tipo, ep_min, ep_max). Tipos:
    'u8' 'i8' 'u16' 'i16' 'u32' 'i32' 'u64' 'i64' 'f32'
    'str'                       u32 largo + bytes (con el \\0 incluido en el largo)
    ('list', N, Estructura)     lista de N elementos (N = int, None = u32 delante, o funcion(ep))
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
    def text(self):
        return self.raw.split(b"\0", 1)[0].decode(self.enc, errors="replace")

    def set(self, value):
        if value == self.text:
            return
        self.raw = value.encode(self.enc, errors="replace") + b"\0"

    def copy(self):
        t = Text(self.raw, self.enc)
        return t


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

    def text(self):
        n = self.scalar("u32")
        if n > len(self.d) - self.p:
            raise ValueError("texto fuera del archivo en 0x%X" % self.p)
        raw = self.d[self.p:self.p + n]
        self.p += n
        return Text(raw, self.enc)

    def struct(self, fields):
        out = {}
        for f in fields:
            if active(f, self.ep):
                out[f[0]] = self.value(f[1])
        return out

    def value(self, t):
        if isinstance(t, str):
            return self.text() if t == "str" else self.scalar(t)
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
            if active(f, self.ep):
                self.value(f[1], v[f[0]])

    def value(self, t, v):
        if isinstance(t, str):
            if t == "str":
                self.out += struct.pack("<I", len(v.raw)) + v.raw
            else:
                self.out += _ST[t].pack(v)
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
        if isinstance(t, str):
            out.append((lab, prefix + (name,), t))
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
    if typ == "str":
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
