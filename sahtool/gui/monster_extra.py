# -*- coding: utf-8 -*-
"""Extras de la ventana de un monstruo (Monster.SData): donde aparece (areas de los .svmap del servidor) y sus drops
en la base (MobItems), como el editor de monstruos de GX Studio. El MobID es el numero de fila del Monster.SData."""
import os
from tkinter import filedialog, messagebox

from ..i18n import tr

_MAPDIR = {}


def map_dir(parent):
    from .tools import _server_file
    for probe in ("Map\\0.svmap", "Map/0.svmap"):
        p = _server_file(probe)
        if p:
            return os.path.dirname(p)
    if _MAPDIR.get("d"):
        return _MAPDIR["d"]
    d = filedialog.askdirectory(parent=parent, title=tr("dm_pick_dir"))
    _MAPDIR["d"] = d or None
    return _MAPDIR["d"]


def spawns_of(folder, mob):
    """[(mapa, area, cantidad, x, z, ruta)] de las areas de monstruos que tienen ese MobID."""
    from ..svmap import Svmap
    out = []
    for f in sorted(os.listdir(folder), key=lambda f: (len(f), f)):
        if not f.lower().endswith(".svmap"):
            continue
        p = os.path.join(folder, f)
        try:
            with open(p, "rb") as fh:
                sv = Svmap(fh.read())
        except Exception:  # noqa
            continue
        for i, area in enumerate(sv.monsters, 1):
            n = sum(c for m, c in area["Mobs"] if m == mob)
            if n:
                b = area["Box"]
                out.append((f[:-6], i, n, round((b[0] + b[3]) / 2, 1), round((b[2] + b[5]) / 2, 1), p))
    return out


def where_spawns(parent, mob, name, sah=None):
    d = map_dir(parent)
    if not d or not os.path.isdir(d):
        return
    rows = spawns_of(d, mob)
    if not rows:
        messagebox.showinfo(tr("mx_where"), tr("mx_nowhere", name, mob, d), parent=parent)
        return
    from .tools import ResultsWindow

    def open_row(r):
        from .svmap_editor import SvmapEditor, save_svmap_file
        p = r[5]
        with open(p, "rb") as fh:
            raw = fh.read()
        ed = SvmapEditor(parent.winfo_toplevel(), os.path.basename(p), raw, save_svmap_file(p), sah, disk_path=p)

        def go():
            try:
                ed.select("monsters", int(r[1]) - 1)
                ed.center_on(float(r[3]), float(r[4]))
                ed.scale = max(ed.scale, 1.0)
                ed.center_on(float(r[3]), float(r[4]))
                ed.redraw()
            except Exception:  # noqa
                pass
        ed.w.after(400, go)
    ResultsWindow(parent, "%s · %s" % (tr("mx_where"), name),
                  [(tr("wl_map"), 70), (tr("mx_area"), 60), (tr("mx_count"), 70), ("X", 80), ("Z", 80),
                   (tr("wl_file"), 400)], rows, on_open=open_row, info=tr("mx_where_info", name, mob, len(rows)))


def open_drops(parent, mob):
    """Ventana de drops de la base con este monstruo (usa la conexion abierta; si no, pide conectar)."""
    from .dbbrowser import DbBrowser
    from .gmpanel import DropsDialog

    def go(db):
        dd = DropsDialog(parent.winfo_toplevel(), db)
        dd.q.set(str(mob))
        dd.find()

        def pick(tries=0):
            kids = dd.mobs.get_children()
            if kids:
                for k in kids:
                    if str(dd.rows[int(k)][dd.cols.index("MobID")]) == str(mob):
                        dd.mobs.selection_set(k)
                        dd.mobs.see(k)
                        return
            elif tries < 30:
                dd.w.after(200, lambda: pick(tries + 1))
        dd.w.after(300, pick)
    DbBrowser(parent, then=go)
