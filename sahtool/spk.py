# -*- coding: utf-8 -*-
"""data.spk (cliente Fawkes): un solo archivo con indice + datos, todo AES-128-GCM + zstd.

Formato y claves segun spk.py de Freeyia (publicado en Discord). Las claves salen de una clave maestra fija
(HMAC-SHA256, etiquetas terminadas en \\x01, se usan los primeros 16 bytes):
    toc  = HMAC(master, "SEAC-v2-toc\\x01")[:16]     manifiesto
    data = HMAC(master, "SEAC-v2-data\\x01")[:16]    archivos
    path = HMAC(master, "SEAC-v3-path\\x01")         nombres: HMAC(path, ruta_en_minusculas_sin_"data/")[:8]

Estructura:
    cabecera: u32 @8 = offset del manifiesto, u32 @16 = su tamano; nonce @0x28 (12) y tag @0x34 (16)
              u32 @0x6C = cantidad de bloques; spk[0x54:0x64] = sal de los nonces de los bloques
    manifiesto (cerca del final): AES-GCM(toc) -> zstd -> registros de 96 bytes:
        hash(8) offset u32 @8, cifrado u64 @0x10, descomprimido u64 @0x18, flag1 i32 @0x28, flag2 i32 @0x2C,
        nonce(12) @0x30, tag(16) @0x3C
    tabla de bloques (justo antes del manifiesto): entradas de 32 bytes: offset u32, -, cifrado u32, -, tag(16)
    archivo: AES-GCM(data, nonce, tag) -> zstd. Si flag1 == 3 va en bloques de 256 KB (del dato comprimido)
        desde la entrada flag2 de la tabla; el nonce del bloque k se calcula:
        HMAC(data, "blk:" + sal + hash + k u32 + "\\x01")[:12]

En el .spk no estan los nombres, solo su hash. Se recuperan con una lista de nombres (incluida: la de Freeyia
mas la de la build 53127 de josettttt, ~51 mil), con las rutas que aparecen dentro de game12.exe, con las referencias que tienen los propios archivos
(MLT, 3DC, MON...) y completando numeros (item_001, item_002...). Los que quedan sin nombre van a raw\\.
Solo lectura: el SAH Tool convierte el .spk a data.sah + data.saf (formato normal) o lo extrae a una carpeta.
Necesita los modulos cryptography y zstandard (pip install cryptography zstandard).
"""
import csv
import gzip
import hashlib
import hmac
import os
import posixpath
import re
import struct

from .i18n import tr
from .progress import Progress
from .util import human

MASTER = bytes.fromhex("6232e2f68a92dd0d0d2afb9d7e0227ce1ac002b29f26284d2702c11af60f4f95")


def _derive(label):
    return hmac.new(MASTER, label.encode() + b"\x01", hashlib.sha256).digest()


TOC_KEY = _derive("SEAC-v2-toc")[:16]
DATA_KEY = _derive("SEAC-v2-data")[:16]
PATH_KEY = _derive("SEAC-v3-path")
REC_SIZE = 96
CHUNK = 0x40000
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spkdata")
BUNDLED_NAMES = os.path.join(DATA_DIR, "names.txt.gz")
BUNDLED_NOTES = os.path.join(DATA_DIR, "notes.csv")


def _deps():
    try:
        import zstandard
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise SystemExit(tr("spk_nodeps"))
    return zstandard, AESGCM


def is_spk(path):
    return path.lower().endswith(".spk")


def norm_rel(rel):
    """Ruta como la hashea el cliente: / , minusculas y sin data/ al principio."""
    rel = rel.strip().replace("\\", "/").lstrip("/")
    if rel.lower().startswith("data/"):
        rel = rel[5:]
    return rel


_PH = hmac.new(PATH_KEY, digestmod=hashlib.sha256)


def name_hash(rel):
    try:
        b = norm_rel(rel).lower().encode("ascii")
    except UnicodeEncodeError:
        return None
    h = _PH.copy()
    h.update(b)
    return h.digest()[:8]


class Rec:
    __slots__ = ("index", "hash", "off", "ct", "dec", "flag1", "flag2", "nonce", "tag")

    def __init__(self, index, raw):
        self.index = index
        self.hash = raw[:8]
        self.off = struct.unpack_from("<I", raw, 8)[0]
        self.ct, self.dec = struct.unpack_from("<QQ", raw, 0x10)
        self.flag1, self.flag2 = struct.unpack_from("<ii", raw, 0x28)
        self.nonce, self.tag = raw[0x30:0x3C], raw[0x3C:0x4C]

    @property
    def chunked(self):
        return self.flag1 == 3


class Spk:
    def __init__(self, path):
        zstd, AESGCM = _deps()
        self.path = path
        self._zstd = zstd
        self.size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(0x70)
            if len(head) < 0x70:
                raise SystemExit(tr("spk_bad", path, "header"))
            mo, msize = struct.unpack_from("<I", head, 8)[0], struct.unpack_from("<I", head, 16)[0]
            nonce, tag = head[0x28:0x34], head[0x34:0x44]
            self.salt = head[0x54:0x64]
            nchunks = struct.unpack_from("<I", head, 0x6C)[0]
            if mo + msize > self.size or nchunks * 32 > mo:
                raise SystemExit(tr("spk_bad", path, "offsets"))
            f.seek(mo)
            ct = f.read(msize)
            try:
                pt = AESGCM(TOC_KEY).decrypt(nonce, ct + tag, None)
            except Exception:
                raise SystemExit(tr("spk_bad", path, "manifest"))
            man = zstd.ZstdDecompressor().decompressobj().decompress(pt)
            f.seek(mo - nchunks * 32)
            tb = f.read(nchunks * 32)
        self.chunks = [struct.unpack_from("<III", tb, i * 32)[::2] + (tb[i * 32 + 16:i * 32 + 32],)
                       for i in range(nchunks)]          # (offset, cifrado, tag)
        self.recs = [Rec(i, man[i * REC_SIZE:(i + 1) * REC_SIZE]) for i in range(len(man) // REC_SIZE)]
        self.files = [r for r in self.recs if r.off]
        self._aes = AESGCM(DATA_KEY)

    def total(self):
        return sum(r.dec for r in self.files)

    def iter_data(self, f, r):
        """Partes descomprimidas del archivo r (f = el .spk abierto)."""
        d = self._zstd.ZstdDecompressor().decompressobj()
        if not r.chunked:
            f.seek(r.off)
            yield d.decompress(self._aes.decrypt(r.nonce, f.read(r.ct) + r.tag, None))
            return
        for k in range((r.ct + CHUNK - 1) // CHUNK):
            eoff, ect, etag = self.chunks[r.flag2 + k]
            nk = hmac.new(DATA_KEY, b"blk:" + self.salt + r.hash + struct.pack("<I", k) + b"\x01",
                          hashlib.sha256).digest()[:12]
            f.seek(eoff)
            part = d.decompress(self._aes.decrypt(nk, f.read(ect) + etag, None))
            if part:
                yield part

    def read(self, r):
        with open(self.path, "rb") as f:
            return b"".join(self.iter_data(f, r))


# ------------------------------------------------------------------ tipo y descripcion
def detect_ext(b):
    if b[:4] == b"DDS ":
        return "dds"
    if b[:3] == b"\xff\xd8\xff":
        return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[:2] == b"BM":
        return "bmp"
    if b[:4] == b"RIFF" and b[8:12] == b"WAVE":
        return "wav"
    if b[:6] == b"ANI_V2":
        return "ani"
    if b[:4] in (b"EFT\x01", b"EFT\x02", b"EFT\x05", b"EF2\x00", b"EF3\x00"):
        return "eft"
    if b[:3] == b"MO4":
        return "mon"
    if b[:3] == b"AL3":
        return "alt"
    if b[:4] in (b"DUN\x00", b"FLD\x00"):
        return "wld"
    if b[:8] == b"0001CBCE":
        return "sdata"
    if len(b) >= 4 and struct.unpack_from("<I", b, 0)[0] == 444:
        return "3dc"
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "txt"
    if b[:5] == b"<?xml" or b[:1] == b"<":
        return "xml"
    if len(b) >= 3 and b[0] == 0 and b[1] == 0 and b[2] in (1, 2, 3, 9, 10, 11):
        return "tga"
    n = min(len(b), 512)
    if len(b) >= 64 and sum(1 for x in b[:512] if 9 <= x <= 13 or 32 <= x < 127) / n > 0.85:
        return "txt"
    return "bin"


def describe(b, ext):
    """Formato corto como el de la lista de pendientes: DDS 256x256 DXT5 mips=9, TGA 108x42 24bpp..."""
    try:
        if ext == "dds" and len(b) >= 88:
            h, w = struct.unpack_from("<II", b, 12)
            mips = struct.unpack_from("<I", b, 28)[0]
            four = b[84:88].rstrip(b"\0").decode("ascii", "replace") or "RGB"
            return "DDS %dx%d %s mips=%d" % (w, h, four, mips)
        if ext == "tga" and len(b) >= 18:
            w, h = struct.unpack_from("<HH", b, 12)
            return "TGA %dx%d %dbpp" % (w, h, b[16])
        if ext == "wav" and len(b) >= 36:
            ch, rate = struct.unpack_from("<HI", b, 22)
            return "WAV %dch %dHz %dbit" % (ch, rate, struct.unpack_from("<H", b, 34)[0])
    except struct.error:
        pass
    if ext in ("ani", "bin"):
        return "%s %s" % (ext.upper(), b[:4 if ext == "ani" else 8].hex())
    return ext.upper()


# ------------------------------------------------------------------ nombres
EXTS = tuple("." + e for e in
             "dds tga 3dc ani wav sdata xml 3do 3de eft smod wld bmp cfg txt "
             "ini ctl dat mlt env vani dg svmap zon fx seff pc itm mlx mon bin "
             "db mani alt".split())
SUBDIR = {".3dc": "3dc", ".3do": "3do", ".3de": "3de", ".ani": "ani", ".vani": "vani", ".mani": "mani",
          ".dds": "dds", ".tga": "dds", ".bmp": "dds", ".eft": "eft", ".smod": "smod", ".wav": "sound",
          ".mlt": "mlt", ".env": "env", ".wld": "world", ".seff": "effect", ".zon": "world", ".dg": "world"}
RACES = ("deatheater", "elf", "human", "vile", "wing")
SDATA_BASES = ("item", "skill", "monster", "npcquest", "cash", "killstatus", "setitem", "guildhouse", "npcskill",
               "duallayerclothes", "priesttalk", "npcquesttrans_usa", "npcquesttrans_brazil", "npcquesttrans_france",
               "npcquesttrans_germany", "npcquesttrans_italy", "npcquesttrans_spain", "npcquesttrans_tur")
SDATA_DIRS = ("", "character/", "item/", "world/", "monster/", "npc/", "binarysdata/")
TOKEN = re.compile(rb"[A-Za-z0-9_\-]+(?:\.[A-Za-z0-9]{2,6})")
PATHRE = re.compile(rb"[A-Za-z0-9_\-]+/(?:[A-Za-z0-9_\-]+/)*[A-Za-z0-9_\-]+\.[A-Za-z0-9]{2,6}")
NO_REFS = ("dds", "tga", "bmp", "jpg", "png", "wav")


class Names:
    """Hash -> nombre para los archivos del .spk."""

    def __init__(self, spk):
        self.want = {}
        for r in spk.files:
            self.want.setdefault(r.hash, r)
        self.names = {}          # hash -> ruta (con / y sin data/)
        self.count = {}          # fuente -> cuantos nombro

    def add(self, rel, src):
        h = name_hash(rel)
        if h is None or h not in self.want or h in self.names:
            return False
        self.names[h] = norm_rel(rel)
        self.count[src] = self.count.get(src, 0) + 1
        return True

    def done(self):
        return len(self.names) >= len(self.want)

    def from_list(self, path, src="list"):
        op = gzip.open if path.lower().endswith(".gz") else open
        with op(path, "rt", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                n = line.rstrip("\r\n").split("\t")[0]
                if n:
                    self.add(n, src)

    def from_exe(self, exe):
        blob = open(exe, "rb").read().lower()
        seeds = set()
        for m in PATHRE.finditer(blob):
            seeds.add(m.group(0).decode())
        for m in TOKEN.finditer(blob):
            t = m.group(0).decode()
            if not t.endswith(EXTS):
                continue
            ext = "." + t.rsplit(".", 1)[-1]
            if ext == ".wav":
                seeds.add("sound/" + t)
            elif ext in (".eft", ".seff"):
                seeds.add("effect/" + t)
            elif ext == ".mon":
                seeds.add("monster/" + t)
            elif ext in (".dds", ".tga", ".bmp"):
                seeds.add("interface/icon/" + t)
            elif ext == ".sdata":
                seeds.update(d + t for d in SDATA_DIRS)
            for race in RACES:
                if ext in (".mlt", ".alt", ".pc"):
                    seeds.add("character/%s/%s" % (race, t))
                elif ext == ".3dc":
                    seeds.add("character/%s/3dc/%s" % (race, t))
                elif ext in (".dds", ".tga", ".bmp"):
                    seeds.add("character/%s/dds/%s" % (race, t))
                elif ext == ".ani":
                    seeds.add("character/%s/ani/%s" % (race, t))
        for base in SDATA_BASES:
            seeds.update(d + base + ".sdata" for d in SDATA_DIRS)
        for p in seeds:
            self.add(p, "exe")

    def from_refs(self, read, ext_of):
        """Busca nombres dentro de los archivos ya nombrados (read(hash) -> bytes), hasta no encontrar mas."""
        todo = [h for h in self.names if ext_of(h) not in NO_REFS]
        seen, tok_seen, dir_seen = set(), set(), set()
        while todo:
            nxt = []
            for h in todo:
                if h in seen:
                    continue
                seen.add(h)
                try:
                    blob = read(h)
                except Exception:  # noqa
                    continue
                d = posixpath.dirname(self.names[h])
                for t in {m.group(0).decode("ascii", "replace") for m in TOKEN.finditer(blob)}:
                    tl = t.lower()
                    if not tl.endswith(EXTS):
                        continue
                    cands = []
                    if (d.lower(), tl) not in dir_seen:
                        dir_seen.add((d.lower(), tl))
                        cands += _dir_candidates(d, t)
                    if tl not in tok_seen:
                        tok_seen.add(tl)
                        cands += _global_candidates(t)
                    for cand in cands:
                        if self.add(cand, "refs"):
                            nh = name_hash(cand)
                            if ext_of(nh) not in NO_REFS:
                                nxt.append(nh)
            todo = nxt

    def from_numbers(self, stop=None):
        """Completa familias numeradas (set_01.dds -> set_02.dds...). Puede tardar."""
        pats = set()
        for rel in list(self.names.values()):
            d, fn = posixpath.split(rel)
            if "." not in fn:
                continue
            stem, ext = fn.rsplit(".", 1)
            if "." + ext.lower() not in (".3dc", ".dds", ".ani", ".tga", ".bmp", ".3do", ".wav", ".eft", ".mlt",
                                         ".mon", ".alt", ".seff", ".itm", ".pc", ".env"):
                continue
            m = re.match(r"^(.*?)(\d{1,4})(.*)$", stem)
            if m:
                pats.add((d, m.group(1), m.group(3), "." + ext, len(m.group(2))))
        for d, pref, suf, ext, nd in pats:
            if stop and stop():
                return
            limit = 10 ** max(nd, 3)
            hits = 0
            base = (d + "/" if d else "") + pref
            for n in range(1, limit):
                if n == min(limit, 100) and hits == 0:
                    break
                for fmt in ("%d", "%02d", "%03d", "%04d"):
                    hits += self.add("%s%s%s%s" % (base, fmt % n, suf, ext), "numbers")
            if self.done():
                return


def _dir_candidates(d, t):
    sub = SUBDIR.get("." + t.rsplit(".", 1)[-1].lower(), "")
    return [posixpath.join(d, t)] + ([posixpath.join(d, sub, t)] if sub else [])


def _global_candidates(t):
    ext = "." + t.rsplit(".", 1)[-1].lower()
    sub = SUBDIR.get(ext, "")
    c = []
    if ext in (".3dc", ".3do", ".ani", ".dds", ".tga", ".bmp", ".mlt", ".alt", ".pc"):
        for race in RACES:
            c.append(posixpath.join("character", race, sub, t) if sub else posixpath.join("character", race, t))
            c.append(posixpath.join("character", race, "3dc", t))
            c.append(posixpath.join("character", race, "dds", t))
    for top, dirs in (("item", ("3do", "3dc", "dds", "")), ("monster", ("3dc", "ani", "dds", "")),
                      ("cloak", ("clothTexture", "3dc", "dds", "")), ("effect", ("3de", "dds", "")),
                      ("npc", ("3dc", "dds", "")), ("vehicle", ("3dc", "dds", "")),
                      ("world", ("",)), ("sound", ("",))):
        for sd in dirs:
            c.append(posixpath.join(top, sd, t) if sd else posixpath.join(top, t))
    return c


def find_exe(spk_path):
    d = os.path.dirname(os.path.abspath(spk_path))
    for n in ("game12.exe", "game.exe"):
        p = os.path.join(d, n)
        if os.path.isfile(p):
            return p
    return None


def load_notes(paths):
    """hash -> nota, de CSV con columnas hash y nota (como fawkes_pendientes)."""
    out = {}
    for p in paths:
        if not p or not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8-sig", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh):
                h, n = (row.get("hash") or "").strip().lower(), (row.get("nota") or row.get("note") or "").strip()
                if h and n:
                    out[h] = n
    return out


# ------------------------------------------------------------------ conversion
def _decrypt_all(spk, write, label):
    """Descifra cada archivo en el orden del .spk. write(rec, partes) -> destino. Devuelve {hash: info}."""
    files = sorted(spk.files, key=lambda r: r.off)
    pr = Progress(spk.total(), len(files))
    info = {}
    with open(spk.path, "rb") as f:
        for r in files:
            head = []

            def parts():
                for p in spk.iter_data(f, r):
                    if not head:
                        head.append(p[:128])
                    pr.add(len(p), label)
                    yield p
            dest, size = write(r, parts())
            b = head[0] if head else b""
            ext = detect_ext(b)
            info.setdefault(r.hash, []).append(dict(rec=r, dest=dest, size=size, ext=ext, fmt=describe(b, ext)))
            pr.file_done()
    pr.finish()
    return info


def _resolve(spk, info, read, names_files, exe, refs, numbers, bundled):
    nm = Names(spk)
    if bundled and os.path.isfile(BUNDLED_NAMES):
        nm.from_list(BUNDLED_NAMES, "bundled")
    for p in names_files or ():
        if p:
            if not os.path.isfile(p):
                print(tr("spk_nonames", p))
                continue
            nm.from_list(p, "list")
    if exe:
        nm.from_exe(exe)
    ext_of = lambda h: info[h][0]["ext"] if h in info else ""     # noqa: E731
    if refs and not nm.done():
        nm.from_refs(lambda h: read(info[h][0]), ext_of)
    if numbers and not nm.done():
        nm.from_numbers()
    return nm


def _plan(info, nm):
    """(ruta_final, item) para cada archivo: los nombrados en su ruta, el resto en raw/NNNNN_hash.ext."""
    out, unnamed = [], []
    for h, items in info.items():
        for k, it in enumerate(items):
            if k == 0 and h in nm.names:
                out.append((nm.names[h], it))
            else:
                rel = "raw/%05d_%s.%s" % (it["rec"].index, h.hex(), it["ext"])
                out.append((rel, it))
                unnamed.append((rel, it))
    return out, unnamed


def _write_csv(path, unnamed, notes):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["hash", "tipo", "bytes", "formato", "nota", "archivo"])
        for rel, it in sorted(unnamed, key=lambda x: ("." + x[1]["ext"], x[1]["rec"].hash)):
            h = it["rec"].hash.hex()
            w.writerow([h, "." + it["ext"], it["size"], it["fmt"], notes.get(h, ""), posixpath.basename(rel)])


def _summary(spk, nm, unnamed, csv_path):
    total = len(spk.files)
    print(tr("spk_named", total - len(unnamed), total, 100.0 * (total - len(unnamed)) / max(total, 1)))
    for src in ("bundled", "list", "exe", "refs", "numbers"):
        if nm.count.get(src):
            print("  %s: %d" % (tr("spk_src_" + src), nm.count[src]))
    if unnamed:
        print(tr("spk_unnamed", len(unnamed), csv_path))


def spk_to_sah(spk_path, out_sah, names_files=(), exe=None, refs=True, numbers=False, notes=(), bundled=True):
    """data.spk -> data.sah + data.saf normales (los sin nombre en raw\\). Devuelve la ruta del .sah."""
    from .archive import Entry, Folder, Sah, save_sah
    spk = Spk(spk_path)
    out_sah = os.path.abspath(out_sah)
    os.makedirs(os.path.dirname(out_sah), exist_ok=True)
    out_saf = os.path.splitext(out_sah)[0] + ".saf"
    tmp = out_saf + ".tmp"
    print(tr("spk_info", os.path.basename(spk_path), len(spk.files), human(spk.size), human(spk.total())))
    with open(tmp, "wb") as o:
        def write(r, parts):
            off = o.tell()
            for p in parts:
                o.write(p)
            return off, o.tell() - off
        info = _decrypt_all(spk, write, os.path.basename(spk_path))
    with open(tmp, "rb") as fi:
        def read(it, limit=4 << 20):
            fi.seek(it["dest"])
            return fi.read(min(it["size"], limit))
        nm = _resolve(spk, info, read, names_files, exe, refs, numbers, bundled)
    plan, unnamed = _plan(info, nm)
    root = Folder(b"")
    for rel, it in sorted(plan, key=lambda x: x[0].lower()):
        parts = [p for p in rel.split("/") if p]
        f = root
        for p in parts[:-1]:
            f = f.sub(p.encode("latin-1"))
        f.files.append(Entry(parts[-1].encode("latin-1"), it["dest"], it["size"], 0, f))
    os.replace(tmp, out_saf)
    save_sah(Sah(out_sah, 0, root))
    csv_path = os.path.splitext(out_sah)[0] + "_sin_nombre.csv"
    if unnamed:
        _write_csv(csv_path, unnamed, load_notes((BUNDLED_NOTES,) + tuple(notes or ())))
    print(tr("be_created", out_sah, root.count()[0], root.count()[1] + 1, human(os.path.getsize(out_saf))))
    _summary(spk, nm, unnamed, csv_path)
    return out_sah


def spk_unpack(spk_path, outdir, names_files=(), exe=None, refs=True, numbers=False, notes=(), bundled=True):
    """data.spk -> carpeta (como spk.py): los nombrados en su ruta, el resto en raw\\."""
    spk = Spk(spk_path)
    raw = os.path.join(outdir, "raw")
    os.makedirs(raw, exist_ok=True)
    print(tr("spk_info", os.path.basename(spk_path), len(spk.files), human(spk.size), human(spk.total())))

    def write(r, parts):
        p = os.path.join(raw, "%05d_%s.tmp" % (r.index, r.hash.hex()))
        n = 0
        with open(p, "wb") as o:
            for c in parts:
                o.write(c)
                n += len(c)
        return p, n
    info = _decrypt_all(spk, write, os.path.basename(spk_path))

    def read(it, limit=4 << 20):
        with open(it["dest"], "rb") as fh:
            return fh.read(limit)
    nm = _resolve(spk, info, read, names_files, exe, refs, numbers, bundled)
    plan, unnamed = _plan(info, nm)
    for rel, it in plan:
        dst = os.path.join(outdir, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(it["dest"], dst)
    csv_path = os.path.join(outdir, "sin_nombre.csv")
    if unnamed:
        _write_csv(csv_path, unnamed, load_notes((BUNDLED_NOTES,) + tuple(notes or ())))
    print(tr("spk_unpacked", outdir))
    _summary(spk, nm, unnamed, csv_path)
    return outdir


def spk_info(spk_path):
    spk = Spk(spk_path)
    big = sum(1 for r in spk.files if r.chunked)
    print(tr("spk_info", os.path.basename(spk_path), len(spk.files), human(spk.size), human(spk.total())))
    print(tr("spk_info2", len(spk.recs), big, len(spk.chunks)))
    return spk
