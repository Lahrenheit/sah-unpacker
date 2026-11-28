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
import shlex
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
    url = cfg["Url"].strip()
    if not url.lower().startswith(("http://", "https://", "file:")):
        url = "http://" + url
    cfg["Url"] = url if url.endswith("/") else url + "/"
    cfg["_path"] = path
    cfg["_dir"] = os.path.abspath(folder)
    return cfg


def current_version(folder):
    v = read_ini_value(os.path.join(folder, "Version.ini"), "CurrentVersion")
    return int(v) if v and v.strip().isdigit() else 0


def fetch(url, dest=None, progress=None, timeout=10):
    """Descarga url. Sin dest devuelve el texto; con dest guarda el archivo.
    progress(bajado, total) se llama mientras descarga."""
    req = urllib.request.Request(url, headers={"User-Agent": "ShaiyaUpdater/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        total = int(r.headers.get("Content-Length") or 0)
        if dest is None:
            return r.read().decode("latin-1", errors="replace")
        done = 0
        with open(dest + ".part", "wb") as fh:
            while True:
                c = r.read(256 * 1024)
                if not c:
                    break
                fh.write(c)
                done += len(c)
                if progress:
                    progress(done, total)
        os.replace(dest + ".part", dest)
        return dest


UPDATER_DIR = "updater/"


def server_ini(cfg):
    """UpdateVersion.ini del servidor como dict {clave_en_minusculas: valor}."""
    text = fetch(cfg["Url"] + "UpdateVersion.ini", timeout=float(cfg["Timeout"]))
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
    try:
        fetch(cfg["Url"] + UPDATER_DIR + name, new, dl, float(cfg["Timeout"]))
    except urllib.error.HTTPError as e:
        if e.code != 404 or name == "ShaiyaUpdater.exe":
            raise
        fetch(cfg["Url"] + UPDATER_DIR + "ShaiyaUpdater.exe", new, dl, float(cfg["Timeout"]))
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
    env = dict(os.environ)
    for k in _FROZEN_ENV:
        env.pop(k, None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"    # que el nuevo no use la carpeta temporal de este
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                                      if p and not os.path.normcase(p).startswith(os.path.normcase(mei)))
    flags = 0x00000008 if os.name == "nt" else 0           # DETACHED_PROCESS
    subprocess.Popen([exe, "--after-self-update"], cwd=folder, env=env, close_fds=True, creationflags=flags)
    return True


def notice(cfg, lang=None):
    """Noticias del servidor: notice_<idioma>.txt (p.ej. notice_pt.txt) o, si no esta, notice.txt.
    None si no hay ninguno."""
    names = (["notice_%s.txt" % lang] if lang else []) + ["notice.txt"]
    for name in names:
        try:
            text = fetch(cfg["Url"] + name, timeout=float(cfg["Timeout"])).strip()
            if text:
                return text
        except Exception:  # noqa
            pass
    return None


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
    if s.format_issues():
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
    if todo:
        tmp = tempfile.mkdtemp(prefix="shaiya_upd_")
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
                local = fetch(cfg["Url"] + "patch/" + name, os.path.join(tmp, name), dl, float(cfg["Timeout"]))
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
                ev.file_progress(1.0)
                ev.total_progress((i + 1) / len(todo))
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
    cfg["_freed"] = auto_compact(cfg, ev, data)
    ev.file_progress(1.0)
    ev.total_progress(1.0)
    return srv if todo else cur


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
