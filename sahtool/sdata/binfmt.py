# -*- coding: utf-8 -*-
"""Otros archivos del cliente que son tablas (no SData) y se editan con el mismo editor:

  .MON (MO2/MO4)  modelos de monstruos, NPC, monturas, alas: nombre, animaciones, sonidos, efectos, piezas
  .ITM / .IT2     modelos de armas por tipo: mallas, texturas y registros (fila = Model del item)
  .MLT            piezas de armadura por raza
  .MLX            juegos completos de ropa por raza (MLX1 ASCII / MLX2 UTF-16)
  .ALT            animaciones de las acciones del personaje
  .Seff           efectos de pantalla (clima, eventos)
  .zon            zonas (TacticsZone)
  .ENV            ambiente del mapa (colores, cielo, luz por hora)
  .CTL, Emblem*.dat   texturas de capas y emblemas (256 bytes cada una)
  .WTR            agua / clima: tamano, color, ms por cuadro y texturas de la animacion
  .PC             fisica de capas (mallas flexibles / rigidas)
  DB*.SData       BinarySData del servidor/herramientas (DBItemData, DBMonsterText_USA, DBTransformModelData...)

Formatos tomados de Parsec (MIT, Matias G Ramirez, ver licenses/). Lectura y escritura exactas: sin cambios queda igual byte a byte."""
import os
import struct

from .schema import F

# ------------------------------------------------------------------ MON
MON_ANIMS = ("WalkAnimation", "RunAnimation", "JumpAttack1Animation", "Attack2Animation", "Attack3Animation",
             "DeathAnimation", "BreathAnimation", "DamageAnimation", "IdleAnimation")
MON_OBJECT = [F("MeshName", "str"), F("TextureName", "str")]
MON_EFFECT = [F("BoneId", "i32"), F("EffectId", "i32")]
MON_RECORD = ([F("Name", "str"), F("Unknown", "u8")] + [F(a, "str") for a in MON_ANIMS]
              + [F(w, "str") for w in ("Attack1Wav", "Attack2Wav", "Attack3Wav", "DeathWav")]
              + [F(e, "str") for e in ("Attack1Effect", "Attack2Effect", "Attack3Effect", "DieEffect")]
              + [F("AttachEffect", "str", 4), F("Objects", ("list", None, MON_OBJECT)), F("Height", "f32"),
                 F("Effects", ("list", None, MON_EFFECT))])
MON_FILE = [F("Sig", ("raw", 3)), F("Records", ("list", None, MON_RECORD))]

# ------------------------------------------------------------------ ITM / IT2 / MLT
NAME = [F("Name", "str")]
ITM_RECORD = [F("MeshIndex", "i32"), F("TextureIndex", "i32"), F("AlphaBlending", "i32"), F("Unknown1", "i32"),
              F("RecordFormat", "i32"), F("Unknown2", "i32"),
              F("Extended", ("cond", lambda r: r.get("RecordFormat") == 1,
                             [F("RGBA", "u32"), F("Rotation", "f32"), F("Scale", "f32"), F("Unknown3", "i32")])),
              F("Transforms", ("raw", 1024), 2)]
ITM_FILE = [F("Sig", ("raw", 3)), F("Meshes", ("list", None, NAME)), F("Textures", ("list", None, NAME)),
            F("Records", ("list", None, ITM_RECORD))]
MLT_RECORD = [F("MeshIndex", "i32"), F("TextureIndex", "i32"), F("AlphaBlending", "i32")]
MLT_FILE = [F("Sig", ("raw", 3)), F("Meshes", ("list", None, NAME)), F("Textures", ("list", None, NAME)),
            F("Records", ("list", None, MLT_RECORD))]

# ------------------------------------------------------------------ MLX (ep 1 = MLX1 ASCII, 2 = MLX2 UTF-16)
def _mlx_record(s):
    out = [F("Id", "i32"), F("Name", s)]
    for part in ("Upper", "Lower", "Boots", "Hands"):
        out += [F(part + "Texture", s), F(part + "Mesh", s), F(part + "Number", "i32", 2)]
    return out


MLX1_FILE = [F("Records", ("list", None, _mlx_record("str")))]
MLX2_FILE = [F("Sig", ("raw", 4)), F("Records", ("list", None, _mlx_record("wstr")))]
MLX2A_FILE = [F("Sig", ("raw", 4)), F("Records", ("list", None, _mlx_record("str")))]   # MLX2 con textos ASCII


def _mlx2_ascii(plain):
    """MLX2 con textos de 1 byte (clientes como Shaiya Essentials) en vez de UTF-16."""
    import struct as _s
    try:
        n = _s.unpack_from("<I", plain, 12)[0]
        pos = 16 + n
        ln = _s.unpack_from("<I", plain, pos)[0]
        txt = plain[pos + 4:pos + 4 + ln]
    except _s.error:
        return False
    return 0 < ln < 300 and len(txt) == ln and b"\0" not in txt.rstrip(b"\0") and txt.rstrip(b"\0").isascii()

# ------------------------------------------------------------------ ALT
ALT_ANIM = [F("Name", "str"),
            F("Data", ("cond", lambda r: r["Name"].raw.strip(b"\0") != b"",
                       [F("Mode", "i32"), F("Unknown", "i32"), F("Float1", "f32"), F("Float2", "f32"),
                        F("Float3", "f32"), F("Float4", "f32")]))]
ALT_FILE = [F("Sig", ("raw", 3)), F("Animations", ("list", None, ALT_ANIM))]

# ------------------------------------------------------------------ Seff (ep = formato del archivo)
SEFF_EFFECT = [F("ParticleCount", "u32"), F("ParticleVelocity", "f32"), F("TextureBlendMode", "u32"),
               F("StartPositionMultiplier", "u32"), F("ParticleLifetime", "u32"), F("Unknown6", "f32"),
               F("TextureFileName", "wstr"), F("Red", "u8"), F("Green", "u8"), F("Blue", "u8"),
               F("StartX", "f32"), F("StartY", "f32"), F("StartZ", "f32"), F("Unknown10", "f32"),
               F("ParticleStartSize", "f32"), F("IsVisible", "u8"), F("Unknown12", "f32"),
               F("RotateWithStretchMultiplier", "f32", 3), F("VelocityMultiplier", "f32", 4),
               F("Unknown15", "u32", 6)]
SEFF_RECORD = [F("Id", "i32"), F("Effects", ("list", None, SEFF_EFFECT))]
SEFF_FILE = [F("Format", "i32")] + [F(n, "i16") for n in ("Year", "Month", "Day", "Hour", "Minute", "Second")] + \
    [F("Records", ("list", None, SEFF_RECORD))]

# ------------------------------------------------------------------ zon (ep = formato)
V3 = lambda n: [F(n + "X", "f32"), F(n + "Y", "f32"), F(n + "Z", "f32")]  # noqa: E731
ZON_RECORD = [F("Index", "u8"), F("P1", "u8"), F("P2", "u8", 3)] + V3("Pos1") + V3("Pos2") + \
    [F(n, "f32", 3) for n in ("Pos3X", "Pos3Y", "Pos3Z", "Pos4X", "Pos4Y", "Pos4Z", "Unknown1", "Unknown2")] + \
    [F("MapId", "u16"), F("Description", "str")]
ZON_FILE = [F("Format", "i32"), F("Records", ("list", None, ZON_RECORD))]

# ------------------------------------------------------------------ ENV (V2)
ENV_RECORD = [F("StartTime", "i32"), F("EndTime", "i32")] + \
    [F("%s%d" % (c, i), "i32") for i in (1, 2, 3) for c in ("Red", "Green", "Blue")] + \
    [F("Sky%d" % i, "str") for i in (1, 2, 3, 4)] + [F("Light%d" % i, "f32") for i in range(1, 7)] + \
    [F("Weather", "u8"), F("TransitionMs", "i32")]
ENV_FILE = [F("Sig", ("raw", 2)), F("Records", ("list", None, ENV_RECORD))]

# ------------------------------------------------------------------ capas: CTL / Emblem*.dat / PC
TEX256 = [F("Texture", ("fstr", 256))]
CTL_FILE = [F("Textures", ("list", None, TEX256))]
EMBLEM_FILE = CTL_FILE + [F("Tail", ("rest",))]
PC_MESH = [F("Id", "i32"), F("FileName", ("fstr", 128))]
PC_FILE = [F("FlexibleMeshes", ("list", None, PC_MESH)), F("Links", ("list", None, [F("Data", ("raw", 0x20C))])),
           F("RigidMeshes", ("list", None, PC_MESH))]

# ------------------------------------------------------------------ agua / clima (.WTR; "Weather" en shStudio)
WTR_HEAD = [F("Scale", "f32"), F("ColorARGB", "u32"), F("IntervalMs", "i32")]
WTR_FILE = WTR_HEAD + [F("Frames", ("list", None, TEX256))]

# ------------------------------------------------------------------ BinarySData (DB*.SData)
TEXT_NAMES = {"name", "text", "itemname", "productname", "desc", "description", "mobname", "skillname"}


def bsd_fields(plain):
    """Campos de un BinarySData: cabecera de 128 bytes, nombres de columnas (UTF-16) y registros.
    Las columnas de texto se reconocen por el nombre (name, text, itemname, seteffN...); el resto son int64."""
    if len(plain) < 136:
        raise ValueError("muy corto para BinarySData")
    p = 128
    n = struct.unpack_from("<I", plain, p)[0]
    p += 4
    if not 0 < n < 1000:
        raise ValueError("no es BinarySData")
    names = []
    for _ in range(n):
        ln = plain[p]
        p += 1
        names.append(plain[p:p + 2 * ln].decode("utf-16-le"))
        p += 2 * ln
    rec = []
    for nm in names:
        low = nm.lower()
        if low == "productcode":
            typ = "bstr"
        elif low in TEXT_NAMES or low.startswith(("seteff", "text")):
            typ = "str"
        else:
            typ = "i64"
        rec.append(F(nm, typ))
    head = [F("Header", ("raw", 128)), F("Columns", ("raw", p - 128))]
    return head + [F("Records", ("list", None, rec)), F("Tail", ("rest",))]


# ------------------------------------------------------------------ registro
def _sig(n, *names):
    def eps(plain):
        if plain[:n] not in names:
            raise ValueError("firma %r" % plain[:n])
        return [names.index(plain[:n]) + 1]
    return eps


def _mon_ep(plain):
    if plain[:3] not in (b"MO2", b"MO4"):
        raise ValueError("no es MON")
    return [4 if plain[:3] == b"MO4" else 2]


def _first_i32(plain):
    if len(plain) < 4:
        raise ValueError("vacio")
    return [struct.unpack_from("<i", plain, 0)[0]]


def _mlx_ep(plain):
    if not plain:
        raise ValueError("el archivo esta vacio (0 bytes)")
    if plain[:4] == b"MLX2":
        return [3] if _mlx2_ascii(plain) else [2]
    return [1]


def _alt_ep(plain):
    if plain[:2] != b"AL":
        raise ValueError("no es ALT")
    return [1]


def _mlx_fields(plain):
    if plain[:4] == b"MLX2":
        return MLX2A_FILE if _mlx2_ascii(plain) else MLX2_FILE
    return MLX1_FILE


def _env_ep(plain):
    if plain[:2] != b"V2":
        raise ValueError("no es ENV V2")
    return [1]


# extension (o prefijo de nombre) -> (tipo, campos o funcion(plain), episodios o funcion(plain), tablas)
def _tables():
    from .formats import Table

    def rows_of(lst, extra=None):
        return [(dict({"list": lst, "#": i}, **(extra or {})), r) for i, r in enumerate(lst)]

    def plain_list(key, fields, title, name_col=None):
        def make(root, ep):
            return [Table(title, rows_of(root[key]), fields, ep, virt=("#",), growable=True, name_col=name_col)]
        return make

    def nested(key, fields, title, sub_key, sub_fields, sub_title, name_col=None, sub_name=None):
        def make(root, ep):
            top = Table(title, rows_of(root[key]), fields, ep, virt=("#",), growable=True, name_col=name_col)
            subs = []
            for i, r in enumerate(root[key]):
                parent = r.get(name_col).text if name_col and hasattr(r.get(name_col), "text") else str(i)
                for j, s in enumerate(r[sub_key]):
                    subs.append(({"list": r[sub_key], "#": i, "Parte": j + 1, "De": parent}, s))
            sub = Table(sub_title, subs, sub_fields, ep, virt=("#", "Parte", "De"), growable=True, name_col=sub_name)
            return [top, sub]
        return make

    def names_tables(root, ep, rec_fields):
        meshes = [m["Name"].text for m in root["Meshes"]]
        texs = [m["Name"].text for m in root["Textures"]]
        recs = []
        for i, r in enumerate(root["Records"]):
            mi, ti = r["MeshIndex"], r["TextureIndex"]
            recs.append(({"list": root["Records"], "#": i,
                          "Malla": meshes[mi] if 0 <= mi < len(meshes) else "",
                          "Textura": texs[ti] if 0 <= ti < len(texs) else ""}, r))
        return [Table("Records", recs, rec_fields, ep, virt=("#", "Malla", "Textura"), growable=True),
                Table("Meshes", rows_of(root["Meshes"]), NAME, ep, virt=("#",), growable=True, name_col="Name"),
                Table("Textures", rows_of(root["Textures"]), NAME, ep, virt=("#",), growable=True,
                      name_col="Name")]

    def pc(root, ep):
        return [Table("FlexibleMeshes", rows_of(root["FlexibleMeshes"]), PC_MESH, ep, virt=("#",), growable=True),
                Table("RigidMeshes", rows_of(root["RigidMeshes"]), PC_MESH, ep, virt=("#",), growable=True)]

    def mlx(root, ep):
        return [Table("Records", rows_of(root["Records"]), _mlx_record("wstr" if ep == 2 else "str"), ep,
                      virt=("#",), growable=True, name_col="Name")]

    return {
        "mon": ("MON", MON_FILE, _mon_ep, nested("Records", MON_RECORD, "Records", "Objects", MON_OBJECT, "Objects",
                                                   "Name", "MeshName")),
        "itm": ("ITM", ITM_FILE, _sig(3, b"ITM", b"IT2"), lambda root, ep: names_tables(root, ep, ITM_RECORD)),
        "it2": ("ITM", ITM_FILE, _sig(3, b"ITM", b"IT2"), lambda root, ep: names_tables(root, ep, ITM_RECORD)),
        "mlt": ("MLT", MLT_FILE, _sig(3, b"MLT", b"ML2"), lambda root, ep: names_tables(root, ep, MLT_RECORD)),
        "mlx": ("MLX", _mlx_fields, _mlx_ep, mlx),
        "alt": ("ALT", ALT_FILE, _alt_ep, plain_list("Animations", ALT_ANIM, "Animations", "Name")),
        "seff": ("Seff", SEFF_FILE, _first_i32, nested("Records", SEFF_RECORD, "Records", "Effects", SEFF_EFFECT,
                                                         "Effects", None, "TextureFileName")),
        "zon": ("Zon", ZON_FILE, _first_i32, plain_list("Records", ZON_RECORD, "Zones", "Description")),
        "env": ("Env", ENV_FILE, _env_ep, plain_list("Records", ENV_RECORD, "Env")),
        "ctl": ("CTL", CTL_FILE, lambda p: [1], plain_list("Textures", TEX256, "Textures", "Texture")),
        "emblem": ("Emblem", EMBLEM_FILE, lambda p: [1], plain_list("Textures", TEX256, "Textures", "Texture")),
        "pc": ("PC", PC_FILE, lambda p: [1], pc),
        "wtr": ("WTR", WTR_FILE, lambda p: [1], lambda root, ep: [
            Table("General", [({}, root)], WTR_HEAD, ep),
            Table("Frames", rows_of(root["Frames"]), TEX256, ep, virt=("#",), growable=True, name_col="Texture")]),
        "db": ("BinarySData", bsd_fields, lambda p: [1], None),
    }


TABLE_EXT = (".mon", ".itm", ".it2", ".mlt", ".mlx", ".alt", ".seff", ".zon", ".env", ".ctl", ".pc", ".dat", ".wtr")
_REG = None


def registry():
    global _REG
    if _REG is None:
        _REG = _tables()
    return _REG


def key_for(name):
    """Clave del formato por el nombre del archivo, o None."""
    base = os.path.basename(name.replace("\\", "/"))
    low = base.lower()
    ext = low.rsplit(".", 1)[-1] if "." in low else ""
    if ext == "sdata" and low.startswith("db"):
        return "db"
    if ext == "dat" and low.startswith("emblem"):
        return "emblem"
    if ext in registry() and ext not in ("db", "emblem"):
        return ext
    return None


def supported(name):
    return key_for(name) is not None


def bsd_tables(fields):
    """Tablas de un BinarySData (los campos salen del archivo)."""
    from .formats import Table
    rec = fields[2][1][2]
    name_col = next((f[0] for f in rec if f[1] == "str"), None)

    def make(root, ep):
        lst = root["Records"]
        return [Table("Records", [({"list": lst, "#": i}, r) for i, r in enumerate(lst)], rec, ep, virt=("#",),
                      growable=True, name_col=name_col)]
    return make
