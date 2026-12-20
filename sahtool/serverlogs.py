# -*- coding: utf-8 -*-
"""Registros (logs) de los programas del servidor: ps_dbAgent, ps_game, ps_login, ps_session, ps_gameLog,
ps_userLog. Estan en PSM_Client\\Bin\\Log (y a veces PSM_Client\\Log), al lado de la carpeta Data del servidor.

  find_dirs(data_dir)        carpetas de logs que existen
  files(dirs)                [(ruta, programa, tamano, fecha)] lo mas nuevo primero
  read_tail(ruta)            las ultimas lineas (lee como mucho los ultimos MAX_BYTES)
  classify(linea)            ("error" | "warn" | None, clave de explicacion o None)
  recent_errors(dirs, horas) cuantas lineas de error hay en los logs cambiados en las ultimas horas
Solo lee."""
import os
import re
import time

MAX_BYTES = 4 * 1024 * 1024
PROGRAMS = ("ps_dbagent", "ps_game", "ps_login", "ps_session", "ps_gamelog", "ps_userlog", "ps_gamewar", "psm_")

# (expresion, clave de explicacion). La primera que coincide gana.
KNOWN = [
    (r"invalid object name|el nombre de objeto .* no es v", "lgx_object"),
    (r"invalid column name|el nombre de columna .* no es v", "lgx_column"),
    (r"could not find stored procedure|no se encontr. el procedimiento almacenado", "lgx_proc"),
    (r"varchar.*datetime|datetime.*fuera de intervalo|out-of-range|sql state: ?22007|native error: ?242", "lgx_date"),
    (r"login failed for user|error de inicio de sesi.n del usuario", "lgx_login"),
    (r"violation of primary key|duplicate key|infracci.n de la restricci.n primary key|clave duplicada|native error: ?(?:2627|2601)",
     "lgx_dup"),
    (r"string or binary data would be truncated|se truncar|native error: ?(?:8152|2628)", "lgx_trunc"),
    (r"cannot insert the value null|no se puede insertar el valor null|native error: ?515", "lgx_null"),
    (r"deadlock|interbloqueo|native error: ?1205", "lgx_deadlock"),
    (r"timeout|tiempo de espera", "lgx_timeout"),
    (r"conversion failed|error al convertir|native error: ?245", "lgx_convert"),
    (r"permission denied|se deneg. el permiso|native error: ?229", "lgx_perm"),
    (r"access violation|exception|crash|0xc0000005", "lgx_crash"),
    (r"connect(ion)? (fail|lost|refused|closed)|disconnect|socket error|wsa ?error ?(?:10054|10061)", "lgx_conn"),
]
ERROR_WORDS = re.compile(r"error|fail|fall[oó]|exception|invalid|violation|native error|sql state|denied|"
                         r"deadlock|crash|cannot|no se pudo|no se puede", re.I)
WARN_WORDS = re.compile(r"warn|aviso|timeout|retry|disconnect|reconnect", re.I)
STAMP = re.compile(r"(\d{4})[-/.](\d{2})[-/.](\d{2})[ T_]+(\d{1,2}):(\d{2})(?::(\d{2}))?")
_KNOWN = [(re.compile(rx, re.I), key) for rx, key in KNOWN]


def find_dirs(data_dir, extra=None):
    """Carpetas de logs a partir de la carpeta Data del servidor (PSM_Client\\Bin\\Data)."""
    out = []
    cands = list(extra or [])
    if data_dir:
        b = os.path.dirname(os.path.normpath(data_dir))
        cands += [os.path.join(b, "Log"), os.path.join(os.path.dirname(b), "Log"), os.path.join(b, "Logs"),
                  os.path.join(os.path.dirname(b), "Logs")]
    for c in cands:
        if c and os.path.isdir(c) and os.path.normcase(os.path.abspath(c)) not in \
                {os.path.normcase(os.path.abspath(x)) for x in out}:
            out.append(c)
    return out


def program_of(name):
    n = name.lower()
    for p in PROGRAMS:
        if p in n:
            return p.rstrip("_")
    return ""


def files(dirs, depth=2):
    """[(ruta, programa, tamano, fecha de cambio)] de los archivos de texto de esas carpetas, lo mas nuevo primero."""
    out = []
    for d in dirs:
        base = d.rstrip("\\/").count(os.sep)
        for root, subdirs, names in os.walk(d):
            if root.count(os.sep) - base >= depth:
                subdirs[:] = []
            for n in names:
                if not n.lower().endswith((".log", ".txt")) and "." in n:
                    continue
                p = os.path.join(root, n)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                out.append((p, program_of(n) or program_of(root), st.st_size, st.st_mtime))
    out.sort(key=lambda x: -x[3])
    return out


def _decode(b):
    if b.startswith(b"\xff\xfe") or b.startswith(b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    if len(b) > 4 and b[1:2] == b"\x00" and b[3:4] == b"\x00":
        return b.decode("utf-16-le", "replace")
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def read_tail(path, max_bytes=MAX_BYTES):
    """Lineas del final del archivo (lo que entra en max_bytes)."""
    with open(path, "rb") as fh:
        fh.seek(0, 2)
        size = fh.tell()
        start = max(0, size - max_bytes)
        if start and start % 2:
            start += 1
        fh.seek(start)
        b = fh.read()
    text = _decode(b)
    lines = text.splitlines()
    if start and lines:
        lines = lines[1:]                     # la primera puede estar cortada
    return [x for x in lines if x.strip()]


def classify(line):
    """(nivel, clave) de una linea: nivel "error", "warn" o None."""
    for rx, key in _KNOWN:
        if rx.search(line):
            level = "warn" if key in ("lgx_timeout", "lgx_conn") and not ERROR_WORDS.search(line) else "error"
            return level, key
    if ERROR_WORDS.search(line):
        return "error", None
    if WARN_WORDS.search(line):
        return "warn", None
    return None, None


def stamp_of(line):
    """'AAAA-MM-DD HH:MM:SS' si la linea tiene fecha y hora, o ''."""
    m = STAMP.search(line)
    if not m:
        return ""
    y, mo, d, h, mi, s = m.groups()
    return "%s-%s-%s %02d:%s:%s" % (y, mo, d, int(h), mi, s or "00")


def recent_errors(dirs, hours=24, now=None):
    """[(archivo, linea)] de errores de las ultimas horas (en los logs cambiados en ese tiempo)."""
    now = now or time.time()
    limit = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - hours * 3600))
    out = []
    for p, _prog, _size, mt in files(dirs):
        if mt < now - hours * 3600:
            continue
        try:
            lines = read_tail(p, 1024 * 1024)
        except OSError:
            continue
        for ln in lines:
            lv, _k = classify(ln)
            if lv != "error":
                continue
            st = stamp_of(ln)
            if st and st < limit:
                continue
            out.append((p, ln))
    return out
