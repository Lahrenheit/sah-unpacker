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
"""
import os
import sys
import zlib
import struct
from .i18n import tr
from .util import disp, raw_to_fs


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
        self.crc = False

    @property
    def saf(self):
        return saf_of(self.path)

    def entry_path(self, e):
        return "\\".join(disp(x) for x in e.parent.parts() + (e.name,))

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


def load_sah(path, detect_crc=True):
    with open(path, "rb") as fh:
        d = fh.read()
    if d[:3] != b"SAH":
        raise SystemExit(tr("e_notsah"))
    try:
        unk, total = struct.unpack_from("<II", d, 3)
        pos = 3 + 8 + 40

        def name():
            nonlocal pos
            n, = struct.unpack_from("<I", d, pos)
            s = d[pos + 4:pos + 4 + n]
            if len(s) != n:
                raise struct.error
            pos += 4 + n
            return s.rstrip(b"\0")

        def folder(parent):
            nonlocal pos
            f = Folder(name(), parent)
            nf, = struct.unpack_from("<I", d, pos); pos += 4
            for _ in range(nf):
                fn = name()
                off, size, extra = struct.unpack_from("<QII", d, pos); pos += 16
                f.files.append(Entry(fn, off, size, extra, f))
            nd, = struct.unpack_from("<I", d, pos); pos += 4
            for _ in range(nd):
                f.folders.append(folder(f))
            return f

        s = Sah(path, unk, folder(None))
    except (struct.error, RecursionError):
        raise SystemExit(tr("e_trunc"))
    n = s.root.count()[0]
    if n != total:
        print(tr("c_warn_hdr", total, n), file=sys.stderr)
    if detect_crc:
        try:
            ok, tot = crc_sample(s)
            s.crc = tot > 0 and ok >= tot * 0.9
        except SystemExit:
            pass
    return s


def save_sah(s, path=None):
    path = path or s.path
    out = bytearray()

    def name(b):
        b = b + b"\0"
        out.extend(struct.pack("<I", len(b)))
        out.extend(b)

    def folder(f):
        name(f.name)
        out.extend(struct.pack("<I", len(f.files)))
        for e in f.files:
            name(e.name)
            out.extend(struct.pack("<QII", e.offset, e.size, e.extra))
        out.extend(struct.pack("<I", len(f.folders)))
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


def flatten(s):
    """Lista de registros (como la tabla del VPK): carpetas y archivos en orden del indice."""
    recs = []

    def walk(f):
        recs.append(dict(type=1, obj=f, name=f.name,
                         dir=b"".join(p + b"\\" for p in (f.parent.parts() if f.parent else ())),
                         size=0, off=0))
        here = b"".join(p + b"\\" for p in f.parts())
        for e in f.files:
            recs.append(dict(type=2, obj=e, name=e.name, dir=here, size=e.size, off=e.offset))
        for sub in f.folders:
            walk(sub)
    walk(s.root)
    return recs


def rec_display(r):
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
    for r in flatten(s):
        p = rec_display(r).lower()
        if p == want or p.split("\\", 1)[-1] == want:
            return r
    return None
