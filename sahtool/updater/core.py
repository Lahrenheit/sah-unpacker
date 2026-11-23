# -*- coding: utf-8 -*-
"""Logica del updater (sin ventana): configuracion, descarga y aplicacion de parches.

Servidor (cualquier servidor web, p.ej. "python -m http.server 80" en esa carpeta):
    <Url>UpdateVersion.ini        PatchFileVersion=N
    <Url>patch/ps0001.patch ...   (creados con "Crear parche" del SAH Tool)
    <Url>notice.txt               opcional: texto del panel de noticias
    <Url>notice_pt.txt / _en.txt  opcional: noticias en otro idioma (si no estan, se usa notice.txt)
Cliente (carpeta del juego, junto al updater):
    ShaiyaUpdater.ini   configuracion (se crea sola la primera vez)
    Version.ini         CurrentVersion=N (ultimo parche instalado)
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


def server_version(cfg):
    text = fetch(cfg["Url"] + "UpdateVersion.ini", timeout=float(cfg["Timeout"]))
    for line in text.splitlines():
        k, sep, v = line.partition("=")
        if sep and k.strip().lower() == "patchfileversion" and v.strip().isdigit():
            return int(v.strip())
    return None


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


class Events:
    """Lo que el updater informa a la ventana (todas opcionales)."""
    def status(self, key, *args): pass
    def file_progress(self, frac): pass
    def total_progress(self, frac): pass


def run_update(cfg, ev, cur=None, srv=None):
    """Baja e instala los parches pendientes. Devuelve la version final.
    Levanta excepciones (URLError, OSError, SystemExit) para que la ventana las muestre."""
    from .. import progress
    folder = cfg["_dir"]
    data = os.path.join(folder, cfg["Data"])
    if not os.path.exists(data):
        raise SystemExit(("upd_nodata", cfg["Data"]))
    cur = current_version(folder) if cur is None else cur
    srv = server_version(cfg) if srv is None else srv
    if srv is None:
        raise SystemExit(("upd_badini",))
    todo = list(range(cur + 1, srv + 1))
    if not todo:
        ev.file_progress(1.0)
        ev.total_progress(1.0)
        return cur
    tmp = tempfile.mkdtemp(prefix="shaiya_upd_")
    try:
        for i, n in enumerate(todo):
            name = patch_name(n)
            base = i / len(todo)
            step = 1.0 / len(todo)

            def dl(done, total, name=name, i=i):
                f = done / total if total else 0.0
                ev.file_progress(f * 0.5)
                ev.total_progress(base + step * f * 0.5)
                ev.status("upd_downloading", name, i + 1, len(todo), _h(done), _h(total) if total else "?")
            ev.status("upd_downloading", name, i + 1, len(todo), "0 B", "?")
            local = fetch(cfg["Url"] + "patch/" + name, os.path.join(tmp, name), dl, float(cfg["Timeout"]))
            ev.status("upd_applying", name, i + 1, len(todo))

            def ap(done, total, fdone, ftotal, label, base=base, step=step):
                f = done / total if total else 1.0
                ev.file_progress(0.5 + f * 0.5)
                ev.total_progress(base + step * (0.5 + f * 0.5))
            progress.set_callback(ap)
            try:
                apply_patch(data, local)          # tambien pone CurrentVersion=n en Version.ini
            finally:
                progress.set_callback(None)
            os.remove(local)
            ev.file_progress(1.0)
            ev.total_progress((i + 1) / len(todo))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    return srv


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
