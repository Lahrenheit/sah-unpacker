# -*- coding: utf-8 -*-
"""Exportar / importar toda la configuracion del programa (carpeta config: preferencias, plantillas, comentarios,
eventos programados, conexion guardada sin contrasena...) en un .zip, para pasarla a otra PC o tener copia.
No incluye la clave para firmar parches ni los registros."""
import os
import time
import zipfile
from tkinter import filedialog, messagebox

from ..errlog import cfg_path, exe_dir
from ..i18n import tr

SKIP = ("sah_tool_sign.key",)


def files():
    """[(nombre en el zip, ruta)] de la configuracion actual."""
    out = []
    if os.environ.get("SAH_TOOL_PORTABLE") == "1":
        d = os.path.join(exe_dir(), "config")
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                p = os.path.join(d, f)
                if os.path.isfile(p) and f not in SKIP and not f.endswith(".tmp"):
                    out.append((f, p))
        return out
    home = os.path.expanduser("~")
    for f in sorted(os.listdir(home)):
        p = os.path.join(home, f)
        if f.startswith(".sah_tool_") and os.path.isfile(p) and f.lstrip(".") not in SKIP and not f.endswith(".tmp"):
            out.append((f.lstrip("."), p))
    return out


def export(dest):
    fs = files()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name, p in fs:
            z.write(p, name)
    return len(fs)


def import_(src):
    """Copia los archivos del zip a la configuracion (antes guarda la actual en config_anterior_FECHA.zip)."""
    backup = None
    cur = files()
    if cur:
        backup = os.path.join(exe_dir(), "config_anterior_%s.zip" % time.strftime("%Y%m%d_%H%M%S"))
        try:
            export(backup)
        except OSError:
            backup = None
    n = 0
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            name = os.path.basename(info.filename)
            if not name or not name.startswith("sah_tool_") or name in SKIP:
                continue
            dest = cfg_path("." + name)
            with open(dest + ".tmp", "wb") as fh:
                fh.write(z.read(info))
            os.replace(dest + ".tmp", dest)
            n += 1
    return n, backup


def export_dialog(app):
    p = filedialog.asksaveasfilename(title=tr("cfg_out"), defaultextension=".zip",
                                     initialfile="sah_tool_config_%s.zip" % time.strftime("%Y%m%d"),
                                     filetypes=[("ZIP", "*.zip")])
    if not p:
        return
    try:
        n = export(p)
    except OSError as e:
        messagebox.showerror(tr("cfg_out"), str(e))
        return
    messagebox.showinfo(tr("cfg_out"), tr("cfg_out_done", n, p))


def import_dialog(app):
    p = filedialog.askopenfilename(title=tr("cfg_in"), filetypes=[("ZIP", "*.zip")])
    if not p or not messagebox.askyesno(tr("cfg_in"), tr("cfg_in_q")):
        return
    try:
        n, backup = import_(p)
    except (OSError, zipfile.BadZipFile) as e:
        messagebox.showerror(tr("cfg_in"), str(e))
        return
    messagebox.showinfo(tr("cfg_in"), tr("cfg_in_done", n) + (("\n" + tr("cfg_in_backup", backup)) if backup else ""))
