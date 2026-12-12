# -*- coding: utf-8 -*-
"""Logica del updater (sin ventana): configuracion, descarga y aplicacion de parches.

Servidor (cualquier servidor web, p.ej. "python -m http.server 80" en esa carpeta):
    <Url>UpdateVersion.ini        PatchFileVersion=N  (y UpdaterVersion=M si hay updater nuevo)
    <Url>patch/ps0001.patch ...   (creados con "Crear parche" del SAH Tool)
    <Url>updater/ShaiyaUpdater.exe  opcional: updater nuevo (se baja si UpdaterVersion > el del cliente)
    <Url>notice.txt               opcional: texto del panel de noticias
    <Url>notice_pt.txt / _en.txt  opcional: noticias en otro idioma (si no estan, se usa notice.txt)
Cliente (carpeta del juego, junto al updater):
    ShaiyaUpdater.ini   configuracion (se crea sola la primera vez)
    Version.ini         CurrentVersion=N (ultimo parche instalado), UpdaterVersion=M (updater instalado)

Auto-actualizacion: antes de los parches, si UpdaterVersion del servidor es mayor que el del cliente,
baja updater/ShaiyaUpdater.exe, renombra el .exe en uso a .old (Windows deja renombrar un .exe abierto),
pone el nuevo en su lugar y lo abre; el viejo se cierra y el .old se borra al proximo inicio.
Lo mismo si un parche trae ShaiyaUpdater.exe como archivo suelto (se aplica al terminar los parches).
"""
import os
import sys
import time
import shlex
import threading
import urllib.parse
import tempfile
import subprocess
import urllib.request
import urllib.error

from ..patch import apply_patch, patch_name, read_ini_value

CFG_NAME = "ShaiyaUpdater.ini"
DEFAULTS = [
    ("Title", "Shaiya"),                 # nombre que se muestra en la ventana
    ("Url", "http://127.0.0.1/"),        # carpeta del servidor web (con UpdateVersion.ini y patch/)
    ("Game", "game.exe"),
    ("GameArgs", ""),                    # argumentos para el juego (vacio = ninguno, p.ej. "start game")
    ("Data", "data.sah"),
    ("Lang", "es"),                      # es / pt / en
    ("AutoStart", "0"),                  # 1 = abrir el juego solo al terminar de actualizar
    ("Timeout", "10"),                   # segundos de espera al conectar
    ("RunAsAdmin", "1"),                 # 1 = abrir el juego como administrador (game.exe lo necesita)
    ("auto_compac", "1"),                # 1 = compactar data.saf al terminar de instalar (libera espacio)
    ("auto_compac_mb", "50"),            # solo si sobran al menos estos MB (compactar reescribe el .saf)
    # --- ventana (estilo "Teos", como el updater de Asher). Lo que quede vacio no se muestra.
    ("Description", ""),                 # texto corto bajo el titulo
    ("Tags", ""),                        # etiquetas separadas por coma, p.ej. Fantasy,MMORPG,PvP / PvE
    ("ServerHost", ""),                  # IP del servidor del juego para el ONLINE / OFFLINE (vacio = sin;
                                         # auto = la misma IP / dominio que Url=)
    ("ServerPort", "30800"),
    ("Discord", ""), ("Website", ""),    # botones grandes
    ("Ranking", ""), ("Drops", ""), ("Bosses", ""), ("Register", ""), ("Donate", ""), ("UserPanel", ""),
    ("ConfigIni", "CONFIG.INI"),         # el engranaje escribe FULLSCREEN / SIZE_X / SIZE_Y aca
    ("Resolutions", "1280x720,1366x768,1600x900,1920x1080,2560x1080,2560x1440,3840x2160"),
    ("ApiUrl", ""),                      # login opcional (compatible con el login.php del updater de Asher)
    ("LoginRequired", "0"),              # 1 = Jugar solo despues de iniciar sesion
    # --- seguridad y descargas
    ("PublicKey", ""),                   # clave publica del SAH Tool: con ella, solo se instalan parches firmados
    ("Mirrors", ""),                     # otras URL con lo mismo que Url=, separadas por coma (si Url= no responde)
    ("MaxSpeedKB", "0"),                 # limite de descarga en KB/s (0 = sin limite)
    ("Profile", ""),                     # servidor elegido de las secciones [Server:Nombre] (vacio = este)
]


def client_dir():
    """Carpeta del juego = carpeta donde esta el updater (.exe o .py)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.getcwd() if os.path.exists(os.path.join(os.getcwd(), CFG_NAME)) else \
        os.path.dirname(os.path.abspath(sys.argv[0] or "."))


def load_config(folder):
    path = os.path.join(folder, CFG_NAME)
    if not os.path.exists(path):
        with open(path, "w", encoding="latin-1", newline="\r\n") as fh:
            fh.write("[Updater]\n" + "".join("%s=%s\n" % kv for kv in DEFAULTS))
    cfg = {}
    for k, v in DEFAULTS:
        val = read_ini_value(path, k)
        cfg[k] = v if val is None else val          # "GameArgs=" vacio = sin argumentos
    profs = profiles(path)
    cfg["_profiles"] = [n for n, _d in profs]
    chosen = cfg["Profile"].strip()
    for n, d in profs:
        if n.lower() == chosen.lower():
            for k, v in d.items():                  # la seccion [Server:Nombre] pisa a [Updater]
                key = next((dk for dk, _v in DEFAULTS if dk.lower() == k.lower()), None)
                if key and key not in ("Profile", "Lang"):
                    cfg[key] = v
            cfg["_profile"] = n
    url = cfg["Url"].strip()
    if not url.lower().startswith(("http://", "https://", "file:")):
        url = "http://" + url
    cfg["Url"] = url if url.endswith("/") else url + "/"
    cfg["_path"] = path
    cfg["_dir"] = os.path.abspath(folder)
    return cfg


def profiles(path):
    """Secciones [Server:Nombre] del ShaiyaUpdater.ini: [(nombre, {clave: valor})] en orden."""
    out, cur = [], None
    try:
        from ..patch import _ini_text
        for line in _ini_text(path)[0].splitlines():
                s = line.strip()
                if s.startswith("[") and s.endswith("]"):
                    name = s[1:-1].strip()
                    cur = None
                    if name.lower().startswith("server:") and name[7:].strip():
                        cur = {}
                        out.append((name[7:].strip(), cur))
                    continue
                if cur is not None and "=" in s and not s.startswith((";", "#")):
                    k, _, v = s.partition("=")
                    cur[k.strip()] = v.strip()
    except OSError:
        pass
    return out


def current_version(folder):
    v = read_ini_value(os.path.join(folder, "Version.ini"), "CurrentVersion")
    return int(v) if v and v.strip().isdigit() else 0


class Control:
    """Pausa y limite de velocidad de las descargas (los cambia la ventana mientras baja)."""

    def __init__(self):
        self.paused = threading.Event()
        self.limit = 0                       # bytes por segundo (0 = sin limite)


CTL = Control()


def fetch(url, dest=None, progress=None, timeout=10, resume=False):
    """Descarga url. Sin dest devuelve el texto; con dest guarda el archivo.
    progress(bajado, total) se llama mientras descarga. resume: si quedo un .part de antes, sigue desde ahi
    (si el servidor acepta Range). Respeta la pausa y el limite de CTL."""
    headers = {"User-Agent": "ShaiyaUpdater/1.0", "Cache-Control": "no-cache"}
    have = 0
    if dest is not None and resume and os.path.exists(dest + ".part"):
        have = os.path.getsize(dest + ".part")
        if have:
            headers["Range"] = "bytes=%d-" % have
    req = urllib.request.Request(url, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 416 and have:           # el .part ya estaba completo o no corresponde: de cero
            os.remove(dest + ".part")
            return fetch(url, dest, progress, timeout, False)
        raise
    with r:
        if dest is None:
            return r.read().decode("latin-1", errors="replace")
        partial = have and r.status == 206
        done = have if partial else 0
        total = int(r.headers.get("Content-Length") or 0)
        total = total + done if total else 0
        t0, b0 = time.monotonic(), done
        with open(dest + ".part", "ab" if partial else "wb") as fh:
            while True:
                while CTL.paused.is_set():
                    time.sleep(0.2)
                    t0, b0 = time.monotonic(), done
                c = r.read(64 * 1024)
                if not c:
                    break
                fh.write(c)
                done += len(c)
                if progress:
                    progress(done, total)
                if CTL.limit > 0:            # dormir lo justo para no pasar el limite
                    wait = (done - b0) / CTL.limit - (time.monotonic() - t0)
                    if wait > 0:
                        time.sleep(min(wait, 2.0))
        if total and done < total:
            raise urllib.error.URLError("descarga cortada (%d de %d bytes)" % (done, total))
        os.replace(dest + ".part", dest)
        return dest


def bases(cfg):
    """Url= y los espejos de Mirrors=, con el que anduvo ultimo primero."""
    out = [cfg["Url"]]
    for m in cfg.get("Mirrors", "").split(","):
        m = m.strip()
        if m:
            if not m.lower().startswith(("http://", "https://", "file:")):
                m = "http://" + m
            out.append(m if m.endswith("/") else m + "/")
    last = cfg.get("_base")
    if last in out:
        out.remove(last)
        out.insert(0, last)
    return out


def fetch_rel(cfg, rel, dest=None, progress=None, resume=False):
    """Como fetch, pero rel es relativo a la carpeta del servidor y prueba Url= y despues los espejos."""
    rel = urllib.parse.quote(rel.replace("\\", "/"))
    err = None
    for base in bases(cfg):
        try:
            res = fetch(base + rel, dest, progress, float(cfg["Timeout"]), resume)
            cfg["_base"] = base
            return res
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code == 404 and len(bases(cfg)) == 1:
                break
    raise err


def _missing(e):
    return isinstance(e, urllib.error.HTTPError) and e.code in (403, 404)


def verify_download(cfg, rel, path):
    """Controla el archivo bajado con <rel>.sha256 y, si hay PublicKey=, con la firma <rel>.sig.
    Sin PublicKey y sin .sha256 en el servidor, no se controla (servidores viejos)."""
    from .. import ed25519
    name = os.path.basename(rel)
    key = cfg.get("PublicKey", "").strip()
    try:
        want = fetch_rel(cfg, rel + ".sha256").split()[0].lower()
    except Exception as e:  # noqa
        if not _missing(e) and not isinstance(e, IndexError):
            raise
        want = None
    if want is None:
        if key:
            _drop(path)
            raise SystemExit(("upd_sig_missing", name))
        return False
    got = ed25519.file_sha256(path)
    if got != want:
        _drop(path)
        raise SystemExit(("upd_hash_bad", name))
    if key:
        try:
            sig = bytes.fromhex(fetch_rel(cfg, rel + ".sig").strip())
            pub = bytes.fromhex(key)
        except Exception:  # noqa
            _drop(path)
            raise SystemExit(("upd_sig_missing", name))
        if not ed25519.verify(pub, ed25519.file_message(name, got), sig):
            _drop(path)
            raise SystemExit(("upd_sig_bad", name))
    return True


def _drop(path):
    for p in (path, path + ".part"):
        try:
            os.remove(p)
        except OSError:
            pass


def cache_dir(cfg):
    """Carpeta donde quedan las descargas a medias (para seguir la proxima vez)."""
    d = os.path.join(cfg["_dir"], "updater_cache")
    os.makedirs(d, exist_ok=True)
    return d


UPDATER_DIR = "updater/"


def server_ini(cfg):
    """UpdateVersion.ini del servidor como dict {clave_en_minusculas: valor}."""
    text = fetch_rel(cfg, "UpdateVersion.ini")
    out = {}
    for line in text.splitlines():
        k, sep, v = line.partition("=")
        if sep:
            out[k.strip().lower()] = v.strip()
    cfg["_srv_ini"] = out
    return out


def _int(v):
    return int(v) if v and v.strip().isdigit() else None


def server_version(cfg):
    return _int(server_ini(cfg).get("patchfileversion"))


def updater_version(folder):
    return _int(read_ini_value(os.path.join(folder, "Version.ini"), "UpdaterVersion")) or 0


def self_exe():
    """Ruta del ShaiyaUpdater.exe en uso (None si corre como .py: no se puede reemplazar solo)."""
    return os.path.abspath(sys.executable) if getattr(sys, "frozen", False) else None


def cleanup_old(folder=None):
    """Borra el .exe viejo que dejo una auto-actualizacion anterior."""
    exe = self_exe()
    for p in ([exe + ".old", exe + ".new.part"] if exe else []):
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError:
            pass


def check_self_update(cfg, ev):
    """Si el servidor tiene un updater mas nuevo, lo baja como <exe>.new y devuelve esa ruta (si no, None)."""
    folder = cfg["_dir"]
    srv = _int((cfg.get("_srv_ini") or {}).get("updaterversion"))
    mine = updater_version(folder)
    if not srv or srv <= mine:
        return None
    exe = self_exe()
    if not exe:
        log(folder, "hay updater nuevo (%d > %d) pero esto corre como .py: no se reemplaza" % (srv, mine))
        return None
    name = os.path.basename(exe)
    ev.status("upd_self_dl", srv)

    sp = Speed()

    def dl(done, total):
        ev.file_progress(done / total if total else 0.0)
        v = sp.update(done)
        ev.status("upd_self_dl_p", srv, _h(done), _h(total) if total else "?", _h(v), Speed.eta(v, done, total))
    new = exe + ".new"
    rel = UPDATER_DIR + name
    try:
        fetch_rel(cfg, rel, new, dl, resume=True)
    except urllib.error.HTTPError as e:
        if e.code != 404 or name == "ShaiyaUpdater.exe":
            raise
        rel = UPDATER_DIR + "ShaiyaUpdater.exe"
        fetch_rel(cfg, rel, new, dl, resume=True)
    verify_download(cfg, rel, new)
    with open(new, "rb") as fh:
        if fh.read(2) != b"MZ":
            os.remove(new)
            raise SystemExit(("upd_self_bad",))
    cfg["_self_ver"] = srv
    return new


def replace_self(cfg, new):
    """Pone <exe>.new en lugar del updater en uso y abre el nuevo. Devuelve True si hay que cerrar este."""
    from ..patch import write_ini_value
    folder = cfg["_dir"]
    exe = self_exe()
    if not exe or not os.path.exists(new):
        return False
    old = exe + ".old"
    try:
        if os.path.exists(old):
            os.remove(old)
    except OSError:
        old = exe + ".%d.old" % os.getpid()
    os.replace(exe, old)                     # Windows permite renombrar un .exe en uso
    try:
        os.replace(new, exe)
    except OSError:
        os.replace(old, exe)                 # volver atras: que quede el updater que andaba
        raise
    if cfg.get("_self_ver"):
        write_ini_value(os.path.join(folder, "Version.ini"), "UpdaterVersion", cfg["_self_ver"])
    log(folder, "updater reemplazado (%s) -> se abre el nuevo" % (cfg.get("_self_ver") or "parche"))
    relaunch(folder, [exe, "--after-self-update"])
    return True


def relaunch(folder, args=None):
    """Abre otra vez el updater (el nuevo, o este con otra configuracion) sin heredar la carpeta temporal
    de PyInstaller de este proceso."""
    if args is None:
        args = [sys.executable, "--after-self-update"] if getattr(sys, "frozen", False) else \
            [sys.executable, os.path.abspath(sys.argv[0])]
    env = dict(os.environ)
    for k in _FROZEN_ENV:
        env.pop(k, None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"    # que el nuevo no use la carpeta temporal de este
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                                      if p and not os.path.normcase(p).startswith(os.path.normcase(mei)))
    flags = 0x00000008 if os.name == "nt" else 0           # DETACHED_PROCESS
    subprocess.Popen(args, cwd=folder, env=env, close_fds=True, creationflags=flags)


def notice(cfg, lang=None):
    """Noticias del servidor: notice_<idioma>.txt (p.ej. notice_pt.txt) o, si no esta, notice.txt.
    None si no hay ninguno."""
    names = (["notice_%s.txt" % lang] if lang else []) + ["notice.txt"]
    for name in names:
        try:
            text = fetch_rel(cfg, name).strip()
            if text:
                return text
        except Exception:  # noqa
            pass
    return None


# ---------------------------------------------------------------- launcher.ini del servidor y status.json
# Lo que se ve en la ventana se puede cambiar desde el servidor sin tocar el .ini de cada jugador.
# Nunca se aceptan desde el servidor Url, Game, PublicKey ni nada que cambie que se baja o que se ejecuta.
LAUNCHER_KEYS = ("Title", "Description", "Tags", "Discord", "Website", "Ranking", "Drops", "Bosses", "Register",
                 "Donate", "UserPanel", "Background", "Logo", "News")
LAUNCHER_FILE = "launcher.ini"
IMAGE_EXT = (".png", ".gif")


def _utf8(text):
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return text


def parse_launcher(text):
    """key=value (con o sin [Launcher]); solo las claves de LAUNCHER_KEYS."""
    allowed = {k.lower(): k for k in LAUNCHER_KEYS}
    out = {}
    for line in _utf8(text).splitlines():
        line = line.strip()
        if not line or line.startswith((";", "#", "[")) or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = allowed.get(k.strip().lower())
        if k and v.strip():                  # vacio = queda lo del ShaiyaUpdater.ini del jugador
            out[k] = v.strip()
    return out


def _safe_image(name):
    """Nombre de imagen del servidor: solo un nombre .png / .gif, sin carpetas."""
    n = os.path.basename(name.replace("\\", "/").strip())
    return n if n.lower().endswith(IMAGE_EXT) and n not in (".", "..") else ""


def launcher_cached(cfg):
    p = os.path.join(cfg["_dir"], "updater_cache", LAUNCHER_FILE)
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return parse_launcher(fh.read().encode("utf-8").decode("latin-1"))
    except OSError:
        return None


def apply_launcher(cfg, values):
    """Pone los valores del servidor en cfg (lo que se ve). Las imagenes quedan en updater_cache."""
    for k, v in (values or {}).items():
        if k in ("Background", "Logo"):
            img = _safe_image(v)
            p = os.path.join(cfg["_dir"], "updater_cache", img) if img else ""
            cfg["_" + k.lower()] = p if p and os.path.isfile(p) else ""
        else:
            cfg[k] = v


def refresh_launcher(cfg, timeout=None):
    """Baja launcher.ini (y sus imagenes si cambiaron) a updater_cache. Devuelve los valores o None si no hay."""
    old_timeout = cfg.get("Timeout")
    if timeout is not None:
        cfg["Timeout"] = str(timeout)
    try:
        try:
            text = fetch_rel(cfg, LAUNCHER_FILE)
        except Exception:  # noqa
            return None
        vals = parse_launcher(text)
        d = cache_dir(cfg)
        for k in ("Background", "Logo"):
            img = _safe_image(vals.get(k, ""))
            if img:
                try:
                    fetch_rel(cfg, img, os.path.join(d, img))
                except Exception:  # noqa
                    pass
        with open(os.path.join(d, LAUNCHER_FILE), "w", encoding="utf-8") as fh:
            fh.write(_utf8(text))
        return vals
    finally:
        if old_timeout is not None:
            cfg["Timeout"] = old_timeout


def server_status(cfg):
    """status.json del servidor web: {"online": 23, ...} (lo escribe servidor_web.py --online). None si no hay."""
    import json
    try:
        data = json.loads(fetch_rel(cfg, "status.json"))
        n = data.get("online")
        return {"online": int(n)} if n is not None else None
    except Exception:  # noqa
        return None


# ---------------------------------------------------------------- estado del servidor, juego abierto, login
def server_host(cfg):
    """IP a revisar para el ONLINE / OFFLINE: ServerHost=, o con ServerHost=auto la del Url= de los parches."""
    h = cfg.get("ServerHost", "").strip()
    if h.lower() == "auto":
        from urllib.parse import urlsplit
        try:
            h = urlsplit(cfg.get("Url", "").strip()).hostname or ""
        except ValueError:
            h = ""
    return h


def server_online(host, port, timeout=3.0):
    """True si el servidor del juego acepta conexiones (como el ONLINE / OFFLINE del updater de Asher)."""
    import socket
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def game_running():
    """True si ya hay una ventana del juego abierta (clase GAME, titulo Shaiya). Solo Windows."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.user32.FindWindowW("GAME", "Shaiya"))
    except Exception:  # noqa
        return False


def api_login(cfg, user, password):
    """POST {username, password} a <ApiUrl>login.php -> {success, message, userId, points, factionCountry}.
    Mismo contrato que el API del updater de Asher. Devuelve el dict de la respuesta."""
    import json
    url = cfg["ApiUrl"].strip()
    if not url.lower().endswith(".php"):
        url = url.rstrip("/") + "/login.php"
    body = json.dumps({"username": user, "password": password}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json",
                                                          "User-Agent": "ShaiyaUpdater/1.0"})
    with urllib.request.urlopen(req, timeout=float(cfg["Timeout"])) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


SESSION = ".session"


def _dpapi(data, protect):
    """Cifra / descifra con la cuenta de Windows del usuario (DPAPI), como el updater de Asher."""
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    src, out = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def save_session(folder, user, password):
    """'Recordarme': solo en Windows (cifrado con DPAPI, como el updater de Asher)."""
    if os.name != "nt":
        return False
    import json
    try:
        p = os.path.join(folder, SESSION)
        data = _dpapi(json.dumps({"u": user, "p": password}).encode("utf-8"), True)
        if os.path.exists(p):
            os.remove(p)
        with open(p, "wb") as fh:
            fh.write(data)
        import ctypes
        ctypes.windll.kernel32.SetFileAttributesW(p, 2)          # oculto
        return True
    except Exception:  # noqa
        return False


def load_session(folder):
    if os.name != "nt":
        return None
    import json
    try:
        with open(os.path.join(folder, SESSION), "rb") as fh:
            d = json.loads(_dpapi(fh.read(), False).decode("utf-8"))
        return d["u"], d["p"]
    except Exception:  # noqa
        return None


def clear_session(folder):
    try:
        os.remove(os.path.join(folder, SESSION))
    except OSError:
        pass


def game_settings(cfg):
    """(pantalla completa, ancho, alto) del CONFIG.INI del juego."""
    from ..patch import read_ini_value as rv
    p = os.path.join(cfg["_dir"], cfg["ConfigIni"])
    fs = (rv(p, "FULLSCREEN") or "FALSE").strip().upper() == "TRUE"
    try:
        w, h = int((rv(p, "SIZE_X") or "1920").strip()), int((rv(p, "SIZE_Y") or "1080").strip())
    except ValueError:
        w, h = 1920, 1080
    return fs, w, h


def save_game_settings(cfg, fullscreen, w, h):
    """Escribe FULLSCREEN / SIZE_X / SIZE_Y en el CONFIG.INI (conserva el resto del archivo)."""
    from ..patch import write_ini_value
    p = os.path.join(cfg["_dir"], cfg["ConfigIni"])
    write_ini_value(p, "FULLSCREEN", "TRUE" if fullscreen else "FALSE")
    write_ini_value(p, "SIZE_X", str(int(w)))
    write_ini_value(p, "SIZE_Y", str(int(h)))
    return p


class Speed:
    """Velocidad de descarga (promedio de los ultimos ~3 s) y tiempo restante."""

    def __init__(self, window=3.0):
        import time
        self._now = time.monotonic
        self.window = window
        self.samples = [(self._now(), 0)]

    def update(self, done):
        t = self._now()
        self.samples.append((t, done))
        while len(self.samples) > 2 and t - self.samples[0][0] > self.window:
            self.samples.pop(0)
        t0, d0 = self.samples[0]
        return (done - d0) / (t - t0) if t > t0 else 0.0

    @staticmethod
    def eta(speed, done, total):
        if not total or speed <= 0 or done >= total:
            return "--:--"
        sec = int((total - done) / speed)
        h, rest = divmod(sec, 3600)
        return ("%d:%02d:%02d" % (h, rest // 60, rest % 60)) if h else ("%d:%02d" % (rest // 60, rest % 60))


class Events:
    """Lo que el updater informa a la ventana (todas opcionales)."""
    def status(self, key, *args): pass
    def file_progress(self, frac): pass
    def total_progress(self, frac): pass


def maintenance(data):
    """Antes de actualizar: termina un compactado cortado y deja el .sah en formato estandar
    (raiz sin nombre, version 0: lo que esperan shStudio, SAH-Editor y el resto de las herramientas)."""
    from ..archive import load_sah, save_sah
    from ..ops import _finish_swap
    _finish_swap(data, os.path.splitext(data)[0] + ".saf")
    s = load_sah(data)
    if [i for i in s.format_issues() if i[0] != "fmt_cn"]:      # un cliente CN queda cifrado
        save_sah(s)


def auto_compact(cfg, ev, data):
    """Compacta data.sah/.saf en el lugar si auto_compac=1 y sobra suficiente espacio.
    Devuelve los bytes liberados."""
    from .. import progress
    from ..archive import load_sah
    from ..ops import compact_in_place, waste_bytes
    if cfg.get("auto_compac", "1").strip() != "1":
        return 0
    try:
        min_mb = float(cfg.get("auto_compac_mb", "50") or 0)
    except ValueError:
        min_mb = 50.0
    waste = waste_bytes(load_sah(data))
    if waste <= 0 or waste < min_mb * 1024 * 1024:
        return 0
    ev.status("upd_compacting", _h(waste))
    ev.file_progress(0.0)

    def cp(done, total, fdone, ftotal, label):
        ev.file_progress(done / total if total else 1.0)
        ev.status("upd_compacting_p", _h(waste), int(100 * done / total) if total else 100)
    progress.set_callback(cp)
    try:
        return compact_in_place(data)
    finally:
        progress.set_callback(None)


def run_update(cfg, ev, cur=None, srv=None):
    """Baja e instala los parches pendientes y, si auto_compac=1, compacta al final.
    Devuelve la version final (los bytes liberados quedan en cfg["_freed"]).
    Levanta excepciones (URLError, OSError, SystemExit) para que la ventana las muestre."""
    from .. import progress
    folder = cfg["_dir"]
    cfg["_freed"] = 0
    data = os.path.join(folder, cfg["Data"])
    if not os.path.exists(data):
        raise SystemExit(("upd_nodata", cfg["Data"]))
    maintenance(data)
    if not cfg.get("_srv_ini"):
        server_ini(cfg)
    new = check_self_update(cfg, ev)
    if new:                                  # primero el updater: el nuevo sigue con los parches
        cfg["_restart"] = new
        return cur if cur is not None else current_version(folder)
    cur = current_version(folder) if cur is None else cur
    srv = server_version(cfg) if srv is None else srv
    if srv is None:
        raise SystemExit(("upd_badini",))
    todo = list(range(cur + 1, srv + 1))
    cfg["_notes"] = []
    if todo:
        tmp = cache_dir(cfg)
        try:
            for i, n in enumerate(todo):
                name = patch_name(n)
                base = i / len(todo)
                step = 1.0 / len(todo)

                sp = Speed()

                def dl(done, total, name=name, i=i, base=base, step=step, sp=sp):
                    f = done / total if total else 0.0
                    ev.file_progress(f * 0.5)
                    ev.total_progress(base + step * f * 0.5)
                    v = sp.update(done)
                    ev.status("upd_downloading", name, i + 1, len(todo), _h(done), _h(total) if total else "?",
                              _h(v), Speed.eta(v, done, total))
                ev.status("upd_downloading", name, i + 1, len(todo), "0 B", "?", "0 B", "--:--")
                local = os.path.join(tmp, name)
                if not os.path.exists(local):
                    fetch_rel(cfg, "patch/" + name, local, dl, resume=True)
                ev.status("upd_verifying", name)
                verify_download(cfg, "patch/" + name, local)
                ev.status("upd_applying", name, i + 1, len(todo))

                def ap(done, total, fdone, ftotal, label, base=base, step=step):
                    f = done / total if total else 1.0
                    ev.file_progress(0.5 + f * 0.5)
                    ev.total_progress(base + step * (0.5 + f * 0.5))
                progress.set_callback(ap)
                try:
                    me = apply_patch(data, local, keep_bak=False, in_place=True, self_exe=self_exe())
                    if me:                   # el parche trae un ShaiyaUpdater.exe nuevo
                        cfg["_restart"] = me
                finally:
                    progress.set_callback(None)
                os.remove(local)
                note = patch_notes(cfg, n)
                if note:
                    cfg["_notes"].append((n, note))
                ev.file_progress(1.0)
                ev.total_progress((i + 1) / len(todo))
        finally:
            for f in os.listdir(tmp):            # quedan solo las descargas a medias (.part)
                if not f.endswith(".part"):
                    _drop(os.path.join(tmp, f))
    cfg["_freed"] = auto_compact(cfg, ev, data)
    ev.file_progress(1.0)
    ev.total_progress(1.0)
    return srv if todo else cur


def patch_notes(cfg, n):
    """Novedades de un parche (patch/psNNNN_<idioma>.txt o patch/psNNNN.txt), o None."""
    from .. import i18n
    base = "patch/" + patch_name(n)[:-len(".patch")]
    for rel in (base + "_%s.txt" % i18n.current(), base + ".txt"):
        try:
            raw = fetch_rel(cfg, rel)
        except Exception:  # noqa
            continue
        try:
            text = raw.encode("latin-1").decode("utf-8")
        except UnicodeError:
            text = raw
        text = text.replace("\r\n", "\n").strip()
        if text:
            return text
    return None


def run_repair(cfg, ev):
    """Reparar cliente: compara con repair/repair.lst del servidor y baja lo que falta o esta danado.
    Devuelve la cantidad de archivos reparados."""
    from .. import progress, repair
    from ..patch import create_patch, write_ini_value
    folder = cfg["_dir"]
    data = os.path.join(folder, cfg["Data"])
    if not os.path.exists(data):
        raise SystemExit(("upd_nodata", cfg["Data"]))
    maintenance(data)
    tmp = cache_dir(cfg)
    lst = os.path.join(tmp, repair.LIST)
    ev.status("upd_rp_list")
    try:
        fetch_rel(cfg, "repair/" + repair.LIST, lst)
    except urllib.error.HTTPError as e:
        if _missing(e):
            raise SystemExit(("upd_rp_none",))
        raise
    verify_download(cfg, "repair/" + repair.LIST, lst)
    with open(lst, encoding="utf-8") as fh:
        ver, rows = repair.read_list(fh.read())
    _drop(lst)

    def chk(done, total, label):
        ev.file_progress(done / total if total else 1.0)
        ev.status("upd_rp_check", int(100 * done / total) if total else 100)
    bad = repair.check(folder, cfg["Data"], rows, chk)
    if not bad:
        if ver is not None and current_version(folder) < ver:
            write_ini_value(os.path.join(folder, "Version.ini"), "CurrentVersion", ver)
        return 0
    stage = tempfile.mkdtemp(prefix="shaiya_rep_", dir=tmp)
    import hashlib
    import shutil
    try:
        total = sum(r[2] for r in bad)
        got = 0
        for i, (kind, rel, size, sha) in enumerate(bad):
            sub = "data" if kind == "D" else "loose"
            dst = os.path.join(stage, sub, *rel.split("\\"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)

            def dl(done, t, base=got):
                ev.file_progress((base + done) / total if total else 1.0)
                ev.status("upd_rp_dl", i + 1, len(bad), _h(base + done), _h(total))
            fetch_rel(cfg, "repair/%s/%s" % (sub, rel.replace("\\", "/")), dst, dl)
            h = hashlib.sha256()
            with open(dst, "rb") as fh:
                for c in iter(lambda: fh.read(1 << 20), b""):
                    h.update(c)
            if h.hexdigest() != sha:
                raise SystemExit(("upd_hash_bad", rel))
            got += size
        ev.status("upd_rp_apply", len(bad))
        pt = os.path.join(stage, "repair.patch")
        dd, ld = os.path.join(stage, "data"), os.path.join(stage, "loose")
        create_patch(pt, data_dir=dd if os.path.isdir(dd) else None, loose_dir=ld if os.path.isdir(ld) else None)

        def ap(done, t, fdone, ftotal, label):
            ev.file_progress(done / t if t else 1.0)
        progress.set_callback(ap)
        try:
            me = apply_patch(data, pt, set_version=False, keep_bak=False, in_place=True, self_exe=self_exe())
            if me:
                cfg["_restart"] = me
        finally:
            progress.set_callback(None)
        if ver is not None:
            write_ini_value(os.path.join(folder, "Version.ini"), "CurrentVersion", ver)
        log(folder, "reparar: %d archivos (%s)" % (len(bad), _h(total)))
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return len(bad)


def repair_list(cfg):
    """(version, filas) de repair/repair.lst del servidor, verificada (hash y firma). None si no hay."""
    from .. import repair
    tmp = cache_dir(cfg)
    lst = os.path.join(tmp, repair.LIST)
    try:
        fetch_rel(cfg, "repair/" + repair.LIST, lst)
    except urllib.error.HTTPError as e:
        if _missing(e):
            return None
        raise
    verify_download(cfg, "repair/" + repair.LIST, lst)
    with open(lst, encoding="utf-8") as fh:
        res = repair.read_list(fh.read())
    _drop(lst)
    return res


INSTALL_STATE = "install.json"


def run_install(cfg, ev, listing=None):
    """Instala el cliente desde cero con la lista de reparacion del servidor: baja los archivos del data.sah
    directo a un data.saf nuevo (armando el indice) y los sueltos a su lugar. Si se corta, sigue desde donde iba.
    Devuelve la cantidad de archivos."""
    import hashlib
    import json
    from ..archive import Entry, Folder, Sah, save_sah
    from ..util import fs_to_raw
    from ..patch import write_ini_value
    folder = cfg["_dir"]
    if listing is None:
        listing = repair_list(cfg)
    if listing is None:
        raise SystemExit(("upd_rp_none",))
    ver, rows = listing
    sah = os.path.join(folder, cfg["Data"])
    saf = os.path.splitext(sah)[0] + ".saf"
    part = saf + ".part"
    stf = os.path.join(cache_dir(cfg), INSTALL_STATE)
    try:
        with open(stf, encoding="utf-8") as fh:
            state = json.load(fh)
    except (OSError, ValueError):
        state = {}
    if not os.path.exists(part) or state.get("count") != len(rows):
        state = {"count": len(rows), "done": {}, "size": 0}
        open(part, "wb").close()
    total = sum(r[2] for r in rows)
    import shutil
    with open(part, "r+b") as fh:
        fh.truncate(state["size"])           # lo que quedo a medio escribir se descarta
    got = sum(r[2] for r in rows if (r[0] + "|" + r[1]) in state["done"])
    free = shutil.disk_usage(folder).free
    if free < (total - got) * 1.05:
        raise SystemExit(("upd_in_space", _h(total - got), _h(free)))
    tmp = os.path.join(cache_dir(cfg), "install.tmp")

    def save_state():
        with open(stf + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(stf + ".tmp", stf)
    for i, (kind, rel, size, sha) in enumerate(rows):
        key = kind + "|" + rel
        if key in state["done"]:
            continue
        sub = "data" if kind == "D" else "loose"
        if kind == "L":
            dst = os.path.join(folder, *rel.split("\\"))
            if os.path.isfile(dst) and os.path.getsize(dst) == size:
                h = hashlib.sha256()
                with open(dst, "rb") as fh:
                    for c in iter(lambda: fh.read(1 << 20), b""):
                        h.update(c)
                if h.hexdigest() == sha:
                    state["done"][key] = 1
                    got += size
                    continue

        def dl(done, t, base=got):
            ev.file_progress(done / t if t else 1.0)
            ev.total_progress((base + done) / total if total else 1.0)
            ev.status("upd_in_dl", i + 1, len(rows), _h(base + done), _h(total))
        fetch_rel(cfg, "repair/%s/%s" % (sub, rel.replace("\\", "/")), tmp, dl, resume=True)
        h = hashlib.sha256()
        with open(tmp, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        if h.hexdigest() != sha or os.path.getsize(tmp) != size:
            _drop(tmp)
            raise SystemExit(("upd_hash_bad", rel))
        if kind == "D":
            with open(part, "ab") as o, open(tmp, "rb") as fh:
                off = o.tell()
                shutil.copyfileobj(fh, o, 1 << 20)
            state["done"][key] = [off, size]
            state["size"] = off + size
            os.remove(tmp)
        else:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            os.replace(tmp, dst)
            state["done"][key] = 1
        got += size
        save_state()
    ev.status("upd_in_index")
    root = Folder(b"")
    for kind, rel, size, sha in rows:
        if kind != "D":
            continue
        off, n = state["done"]["D|" + rel]
        parts = [p for p in rel.split("\\") if p]
        f = root
        for p in parts[:-1]:
            f = f.sub(fs_to_raw(p))
        f.files.append(Entry(fs_to_raw(parts[-1]), off, n, 0, f))
    os.replace(part, saf)
    save_sah(Sah(sah, 0, root))
    if ver is not None:
        write_ini_value(os.path.join(folder, "Version.ini"), "CurrentVersion", ver)
    _drop(stf)
    log(folder, "cliente instalado desde cero: %d archivos, %s" % (len(rows), _h(total)))
    return len(rows)


# ------------------------------------------------------------------ requisitos del juego
DX_URL = "https://www.microsoft.com/download/details.aspx?id=35"
VC_URL = "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist"


def required_dlls(exe):
    """DLL de DirectX / Visual C++ que nombra el ejecutable del juego (las que se ven: si esta comprimido,
    puede no encontrar ninguna)."""
    import re
    try:
        with open(exe, "rb") as fh:
            blob = fh.read()
    except OSError:
        return [], False
    names = {m.group(0).decode("ascii").lower() for m in re.finditer(
        rb"(?i)\b(d3dx9_\d+|d3dx10_\d+|d3dx11_\d+|xinput1_\d|x3daudio1_\d|xactengine\d_\d|msvc[pr]\d{2,3}|"
        rb"vcruntime\d{3}(?:_1)?|mfc\d{2,3}u?)\.dll", blob)}
    is32 = False
    try:
        pe = int.from_bytes(blob[0x3C:0x40], "little")
        is32 = blob[pe:pe + 4] == b"PE\0\0" and int.from_bytes(blob[pe + 4:pe + 6], "little") == 0x14C
    except (ValueError, IndexError):
        pass
    return sorted(names), is32


def check_requirements(cfg):
    """[(dll, url)] que nombra game.exe y no estan ni en la carpeta del juego ni en Windows. Solo en Windows."""
    if os.name != "nt":
        return []
    exe = os.path.join(cfg["_dir"], cfg["Game"])
    names, is32 = required_dlls(exe)
    if not names:
        return []
    win = os.environ.get("SystemRoot", r"C:\Windows")
    sysdir = os.path.join(win, "SysWOW64") if is32 and os.path.isdir(os.path.join(win, "SysWOW64")) else \
        os.path.join(win, "System32")
    out = []
    for n in names:
        if os.path.isfile(os.path.join(cfg["_dir"], n)) or os.path.isfile(os.path.join(sysdir, n)):
            continue
        dx = n.startswith(("d3dx", "xinput", "x3daudio", "xact"))
        out.append((n, DX_URL if dx else VC_URL))
    return out


def log(folder, msg):
    """Agrega una linea a updater.log (para diagnosticar cuando algo falla sin mostrarse)."""
    try:
        import time
        with open(os.path.join(folder, "updater.log"), "a", encoding="utf-8") as fh:
            fh.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:  # noqa
        pass


# variables que pone PyInstaller y que el juego no tiene que heredar
_FROZEN_ENV = ("TCL_LIBRARY", "TK_LIBRARY", "_MEIPASS2", "_PYI_APPLICATION_HOME_DIR",
               "_PYI_ARCHIVE_FILE", "_PYI_PARENT_PROCESS_LEVEL", "PYTHONHOME", "PYTHONPATH")

_SE_ERR = {0: "sin memoria", 2: "archivo no encontrado", 3: "ruta no encontrada", 5: "acceso denegado",
           8: "sin memoria", 11: "exe no valido", 26: "violacion de uso compartido", 31: "sin programa asociado",
           32: "DLL no encontrada"}


def _clean_env():
    """Deja el entorno como si el updater no fuera un .exe de PyInstaller."""
    mei = getattr(sys, "_MEIPASS", None)
    for k in _FROZEN_ENV:
        os.environ.pop(k, None)
    if mei:
        parts = [p for p in os.environ.get("PATH", "").split(os.pathsep)
                 if p and not os.path.normcase(p).startswith(os.path.normcase(mei))]
        os.environ["PATH"] = os.pathsep.join(parts)


def launch_game(cfg):
    """Abre el juego. En Windows usa ShellExecute (como un doble clic o 'Ejecutar como administrador'),
    asi el juego no hereda nada del updater. Devuelve sin error si Windows lo abrio."""
    folder = cfg["_dir"]
    exe = os.path.join(folder, cfg["Game"])
    if not os.path.exists(exe):
        raise SystemExit(("upd_nogame", cfg["Game"]))
    params = cfg["GameArgs"].strip()
    admin = cfg.get("RunAsAdmin", "1").strip() == "1"
    log(folder, "abrir %s %s  (admin=%s, carpeta=%s)" % (exe, params, admin, folder))
    if os.name == "nt":
        import ctypes
        try:
            ctypes.windll.kernel32.SetDllDirectoryW(None)     # PyInstaller la cambia y se hereda
        except Exception:  # noqa
            pass
        _clean_env()
        sh = ctypes.windll.shell32.ShellExecuteW
        sh.restype = ctypes.c_void_p
        r = sh(None, "runas" if admin else "open", exe, params or None, folder, 1)
        r = int(r or 0)
        log(folder, "ShellExecute -> %d" % r)
        if r <= 32:
            if r == 5 and admin:
                raise SystemExit(("upd_uac_cancel",))
            raise SystemExit(("upd_launch_fail", cfg["Game"], r, _SE_ERR.get(r, "")))
        return
    args = shlex.split(params, posix=False) if params else []
    subprocess.Popen([exe] + args, cwd=folder)


def _h(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return ("%d %s" % (n, u)) if u == "B" else ("%.1f %s" % (n, u))
        n /= 1024.0
