# -*- coding: utf-8 -*-
"""Formato .sah / .saf: lectura, escritura e indice en memoria.

  .sah  "SAH"  u32 desconocido (se conserva)  u32 total de archivos  40 bytes en cero
        carpeta raiz (recursiva):
            u32 largo + nombre + \\0
            u32 cantidad de archivos; por cada uno:
                u32 largo + nombre + \\0, u64 offset en el .saf, u32 tamano, u32 extra
            u32 cantidad de subcarpetas; cada una con esta misma estructura
        8 bytes en cero
  .saf  datos de los archivos uno detras de otro, sin comprimir (offsets de 64 bits).

Formato estandar (el del cliente original, Parsec, shStudio y SAH-Editor):
  * la carpeta raiz NO tiene nombre (u32 1 + "\\0"). Las herramientas arman las rutas
    incluyendo el nombre de la raiz: con raiz "Data" el editor busca Item\\Item.SData y
    encuentra Data\\Item\\Item.SData -> "no abre los SData". El juego no lo usa.
  * el 4o campo de cada archivo es una "version" y vale 0.
Al leer se toma la raiz siempre sin nombre (se recuerda la original en Sah.orig_root) y al
guardar se escribe siempre en formato estandar.

Cliente CN (tabla de claves y metodo de CN_Client_Decryptor, de Papi Shaco): el indice del .sah va cifrado con XOR. Largos de nombre, cantidades y el
campo version ^ K[1]; offset: parte baja ^ K[2], alta ^ K[3]; tamano ^ K[4]; los bytes de cada nombre (menos el
ultimo) ^ la tabla de bytes que empieza en K+0x14. La raiz solo tiene el largo cifrado. El .saf no esta cifrado.
Se lee solo (Sah.cn = True) y se guarda igual; "Reparar formato" lo deja en el formato normal (descifrado).
"""
import os
import sys
import zlib
import struct
from .i18n import tr
from .util import disp, raw_to_fs


CN_KEY = struct.pack("<69I", *(
    0x0c573e93, 0x0a958b81, 0xe0156b82, 0x0000fa93, 0x010a4904, 0x3bedb03f, 0x8f816b83, 0x8b004c55, 0x7952d9b5,
    0x7ee3f1fb, 0xf0149499, 0x836da1e4, 0x4e9d70dd, 0xe1cd09e9, 0x3a6dba2c, 0x4351283f, 0x6da7a9af, 0x5e6b788f,
    0x1a2135cf, 0xf54fec5b, 0xe7705c29, 0xfc219c82, 0x053a185f, 0x33e66708, 0x54d2c47a, 0x690ff1a5, 0x56cd6345,
    0x2fe23705, 0xbb295c1b, 0x9b36f891, 0x5e225520, 0xd62a56a5, 0x0f83a4eb, 0x2e766c6d, 0x7b02ca37, 0x8a8fd7ec,
    0x9ae1b684, 0x79f9f652, 0xde26ba64, 0x53f7315f, 0x509d3800, 0xa3842159, 0x5fbb07e0, 0x54ddf540, 0x326eed0d,
    0x8efa0494, 0xf7d77b55, 0x6af3b874, 0xe9090fb5, 0x04fb345c, 0x9c7a68da, 0x8b280e24, 0xbffc99c0, 0xa426629f,
    0xb642c9ba, 0xb5c946b2, 0x8602c491, 0xa16a7a46, 0x6a74e00f, 0xc89c918c, 0x9c7e5bf4, 0xb09a23d0, 0xab2beb3d,
    0x3ec4ffc7, 0xda178159, 0x41848594, 0x623f30b4, 0x00467f32, 0x90cfb464))
CN_K1, CN_K2, CN_K3, CN_K4 = struct.unpack_from("<4I", CN_KEY, 4)
CN_NAME = CN_KEY[0x14:]                 # 256 bytes para los nombres


def cn_name(raw):
    """Cifra / descifra (es XOR) los bytes de un nombre CN; el ultimo byte (\\0) queda igual."""
    n = len(raw) - 1
    if n > len(CN_NAME):
        raise ValueError("nombre de mas de %d bytes" % len(CN_NAME))
    return bytes(b ^ CN_NAME[i] for i, b in enumerate(raw[:n])) + raw[n:] if n > 0 else raw


class Entry:
    __slots__ = ("name", "offset", "size", "extra", "parent")

    def __init__(self, name, offset, size, extra, parent):
        self.name, self.offset, self.size, self.extra, self.parent = name, offset, size, extra, parent


class Folder:
    def __init__(self, name, parent=None):
        self.name = name          # bytes
        self.parent = parent
        self.files = []
        self.folders = []

    def parts(self):
        p, f = [], self
        while f is not None:
            p.append(f.name)
            f = f.parent
        return tuple(reversed(p))

    def find_file(self, name):
        u = name.upper()
        for e in self.files:
            if e.name.upper() == u:
                return e
        return None

    def find_folder(self, name):
        u = name.upper()
        for f in self.folders:
            if f.name.upper() == u:
                return f
        return None

    def sub(self, name):
        f = self.find_folder(name)
        if f is None:
            f = Folder(name, self)
            self.folders.append(f)
        return f

    def walk_files(self):
        for e in self.files:
            yield e
        for f in self.folders:
            yield from f.walk_files()

    def count(self):
        nf, nd = len(self.files), len(self.folders)
        for f in self.folders:
            a, b = f.count()
            nf, nd = nf + a, nd + b
        return nf, nd


class Sah:
    def __init__(self, path=None, unk=0, root=None):
        self.path = path
        self.unk = unk
        self.root = root or Folder(b"data")
        self.orig_root = self.root.name     # nombre que tenia la raiz en el archivo
        self.versions = 0                   # archivos con el campo version distinto de 0 al leer
        self.cn = False                     # indice cifrado del cliente CN

    @property
    def saf(self):
        return saf_of(self.path)

    def entry_path(self, e):
        return path_str(e.parent.parts() + (e.name,))

    def format_issues(self):
        """Diferencias con el formato estandar encontradas al leer (lista vacia = todo bien)."""
        out = []
        if self.orig_root:
            out.append(("fmt_root", disp(self.orig_root)))
        if self.versions:
            out.append(("fmt_version", self.versions))
        if self.cn:
            out.append(("fmt_cn", self.root.count()[0]))
        return out

    def folder_by_parts(self, parts, create=False):
        """parts incluye la raiz (p.ej. (b'data', b'item'))."""
        if not parts or parts[0].upper() != self.root.name.upper():
            return None
        f = self.root
        for p in parts[1:]:
            nxt = f.find_folder(p)
            if nxt is None:
                if not create:
                    return None
                nxt = f.sub(p)
            f = nxt
        return f


def saf_of(sah_path):
    base = os.path.splitext(sah_path)[0]
    for ext in (".saf", ".SAF", ".Saf"):
        if os.path.isfile(base + ext):
            return base + ext
    raise SystemExit(tr("e_nosaf", sah_path))


def _parse(d, path, cn):
    k1 = CN_K1 if cn else 0
    unk, total = struct.unpack_from("<II", d, 3)
    pos = 3 + 8 + 40

    def name(root=False):
        nonlocal pos
        n, = struct.unpack_from("<I", d, pos)
        n ^= k1
        if n > len(d) - pos - 4:
            raise struct.error
        s = d[pos + 4:pos + 4 + n]
        pos += 4 + n
        if cn and not root:
            s = cn_name(s)
        return s.rstrip(b"\0")

    def u32():
        nonlocal pos
        v, = struct.unpack_from("<I", d, pos)
        pos += 4
        return v ^ k1

    def folder(parent):
        nonlocal pos
        f = Folder(name(parent is None), parent)
        nf = u32()
        if nf > (len(d) - pos) // 20:
            raise struct.error
        for _ in range(nf):
            fn = name()
            lo, hi, size, extra = struct.unpack_from("<IIII", d, pos); pos += 16
            if cn:
                lo, hi, size, extra = lo ^ CN_K2, hi ^ CN_K3, size ^ CN_K4, extra ^ CN_K1
            f.files.append(Entry(fn, lo | (hi << 32), size, extra, f))
        nd = u32()
        if nd > (len(d) - pos) // 8:
            raise struct.error
        for _ in range(nd):
            f.folders.append(folder(f))
        return f

    s = Sah(path, unk, folder(None))
    s.cn = cn
    s.total = total
    return s


def load_sah(path):
    with open(path, "rb") as fh:
        d = fh.read()
    if d[:3] != b"SAH":
        raise SystemExit(tr("e_notsah"))
    try:
        s = _parse(d, path, False)
    except (struct.error, RecursionError):
        try:                                                # indice cifrado (cliente CN)
            s = _parse(d, path, True)
        except (struct.error, RecursionError, ValueError):
            raise SystemExit(tr("e_trunc"))
    s.orig_root = s.root.name
    s.root.name = b""                                       # raiz estandar: sin nombre
    s.versions = sum(1 for e in s.root.walk_files() if e.extra)
    n = s.root.count()[0]
    if n != s.total and not (s.cn and n == s.total ^ CN_K1):
        print(tr("c_warn_hdr", s.total, n), file=sys.stderr)
    return s


def save_sah(s, path=None):
    """Escribe el .sah SIEMPRE en formato estandar: raiz sin nombre y version 0.
    Un .sah del cliente CN (s.cn) se escribe con su indice cifrado, para que ese cliente lo siga leyendo."""
    path = path or s.path
    out = bytearray()
    cn = getattr(s, "cn", False)
    k1 = CN_K1 if cn else 0

    def name(b, root=False):
        b = b + b"\0"
        out.extend(struct.pack("<I", len(b) ^ k1))
        out.extend(cn_name(b) if cn and not root else b)

    def folder(f):
        name(f.name if f.parent is not None else b"", f.parent is None)
        out.extend(struct.pack("<I", len(f.files) ^ k1))
        for e in f.files:
            name(e.name)
            if cn:
                out.extend(struct.pack("<IIII", (e.offset & 0xFFFFFFFF) ^ CN_K2, (e.offset >> 32) ^ CN_K3,
                                       e.size ^ CN_K4, CN_K1))
            else:
                out.extend(struct.pack("<QII", e.offset, e.size, 0))
        out.extend(struct.pack("<I", len(f.folders) ^ k1))
        for sub in f.folders:
            folder(sub)

    out.extend(b"SAH" + struct.pack("<II", s.unk, s.root.count()[0]) + bytes(40))
    folder(s.root)
    out.extend(bytes(8))
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(out)
    os.replace(tmp, path)


def crc_sample(s, count=40):
    """Cuantos archivos chicos tienen extra == CRC32 de sus datos."""
    saf = s.saf
    end = os.path.getsize(saf)
    ents = [e for e in s.root.walk_files() if 0 < e.size <= (1 << 20) and e.offset + e.size <= end][:count]
    ok = 0
    with open(saf, "rb") as f:
        for e in ents:
            f.seek(e.offset)
            ok += zlib.crc32(f.read(e.size)) == e.extra
    return ok, len(ents)


def path_str(parts, sep="\\"):
    """Ruta visible sin la raiz vacia: (b'', b'Item', b'Item.SData') -> Item\\Item.SData."""
    return sep.join(disp(p) for p in parts if p)


def flatten(s):
    """Lista de registros (como la tabla del VPK): carpetas y archivos en orden del indice."""
    recs = []

    def walk(f):
        recs.append(dict(type=1, obj=f, name=f.name,
                         dir=b"".join(p + b"\\" for p in (f.parent.parts() if f.parent else ()) if p),
                         size=0, off=0))
        here = b"".join(p + b"\\" for p in f.parts() if p)
        for e in f.files:
            recs.append(dict(type=2, obj=e, name=e.name, dir=here, size=e.size, off=e.offset))
        for sub in f.folders:
            walk(sub)
    walk(s.root)
    return recs


ROOT_LABEL = "\\"      # como se muestra la raiz (no tiene nombre)


def rec_display(r):
    if r["type"] == 1 and r["obj"].parent is None:
        return ROOT_LABEL
    return disp(r["dir"] + r["name"])


def select_items(r):
    """('d'|'f', objeto, ruta relativa en disco) para extraer r (archivo o carpeta completa)."""
    if r["type"] == 2:
        return [("f", r["obj"], raw_to_fs(r["name"]))]
    items = []

    def walk(f, rel):
        items.append(("d", f, rel))
        for e in f.files:
            items.append(("f", e, rel + "/" + raw_to_fs(e.name)))
        for sub in f.folders:
            walk(sub, rel + "/" + raw_to_fs(sub.name))
    walk(r["obj"], raw_to_fs(r["name"]))
    return items


def select_many(chosen):
    items, seen, rels = [], set(), set()
    for r in chosen:
        for kind, x, rel in select_items(r):
            if id(x) in seen:
                continue
            seen.add(id(x))
            if kind == "f" and rel.lower() in rels:
                base, ext = os.path.splitext(rel)
                k = 2
                while ("%s (%d)%s" % (base, k, ext)).lower() in rels:
                    k += 1
                rel = "%s (%d)%s" % (base, k, ext)
            rels.add(rel.lower())
            items.append((kind, x, rel))
    return items


def find_rec(s, internal):
    want = internal.replace("/", "\\").strip("\\").lower()
    alts = {want}
    if want.startswith("data\\"):                 # rutas viejas "data\\item\\..."
        alts.add(want[5:])
    if want in ("", "data"):
        alts.add(ROOT_LABEL)
    for r in flatten(s):
        if rec_display(r).lower() in alts:
            return r
    return None
