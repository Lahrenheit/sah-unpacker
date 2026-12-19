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
    try:
        from .. import mapnames
        known = mapnames.names(sah)
        rows = [(mapnames.label(None, r[0], known),) + tuple(r[1:]) for r in rows]
    except Exception:  # noqa
        pass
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
                  [(tr("wl_map"), 170), (tr("mx_area"), 60), (tr("mx_count"), 70), ("X", 80), ("Z", 80),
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


def npc_places(folder, ntype, nid):
    """[(mapa, indice, X, Z, ruta)] de los NPC de los .svmap con ese tipo e id."""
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
        for i, n in enumerate(sv.npcs):
            if n.get("_empty"):
                continue
            if n.get("Type") == ntype and n.get("TypeId") == nid:
                out.append((f[:-6], i, round(n["Pos"][0], 1), round(n["Pos"][2], 1), p))
    return out


def where_npc(parent, ntype, nid, name, sah=None):
    """Ventana con los mapas del servidor donde esta puesto ese NPC; doble clic abre el mapa ahi."""
    d = map_dir(parent)
    if not d or not os.path.isdir(d):
        return
    rows = npc_places(d, ntype, nid)
    if not rows:
        messagebox.showinfo(tr("mx_npc_where"), tr("mx_npc_nowhere", name, ntype, nid, d), parent=parent)
        return
    from .. import mapnames
    known = mapnames.names(sah)
    shown = [(mapnames.label(None, r[0], known), r[1] + 1, r[2], r[3], r[4]) for r in rows]
    from .tools import ResultsWindow

    def open_row(r):
        from .svmap_editor import SvmapEditor, save_svmap_file
        p = r[4]
        with open(p, "rb") as fh:
            raw = fh.read()
        ed = SvmapEditor(parent.winfo_toplevel(), os.path.basename(p), raw, save_svmap_file(p), sah, disk_path=p)

        def go():
            try:
                ed.select("npcs", int(r[1]) - 1)
                ed.scale = max(ed.scale, 1.0)
                ed.center_on(float(r[2]), float(r[3]))
                ed.redraw()
            except Exception:  # noqa
                pass
        ed.w.after(400, go)
    ResultsWindow(parent, "%s · %s" % (tr("mx_npc_where"), name),
                  [(tr("wl_map"), 200), ("#", 50), ("X", 80), ("Z", 80), (tr("wl_file"), 380)], shown,
                  on_open=open_row, info=tr("mx_npc_where_info", name, len(rows)))


def place_npc(parent, ntype, nid, name, sah=None):
    """Poner (o mover) el NPC en un .svmap del servidor: elegir el mapa y hacer clic en el minimapa."""
    import tkinter as tk
    from tkinter import ttk
    from .. import mapnames
    d = map_dir(parent)
    if not d or not os.path.isdir(d):
        return
    files = sorted((f for f in os.listdir(d) if f.lower().endswith(".svmap") and f[:-6].isdigit()),
                   key=lambda f: int(f[:-6]))
    known = mapnames.names(sah)
    where = {r[0]: r for r in npc_places(d, ntype, nid)}
    w = tk.Toplevel(parent)
    w.title("%s — %s" % (tr("mx_npc_place"), name))
    w.transient(parent)
    tk.Label(w, text=tr("mx_npc_place_hint"), fg="#555", justify="left", wraplength=440).pack(fill="x", padx=10,
                                                                                             pady=(8, 4))
    vals = [mapnames.label(None, f[:-6], known) + ("  ★" if f[:-6] in where else "") for f in files]
    cb = ttk.Combobox(w, values=vals, width=46, state="readonly")
    cb.pack(padx=10, pady=4)
    first = next((k for k, f in enumerate(files) if f[:-6] in where), 0)
    if vals:
        cb.current(first)

    def go():
        k = cb.current()
        if k < 0:
            return
        f = files[k]
        p = os.path.join(d, f)
        from ..svmap import Svmap
        with open(p, "rb") as fh:
            sv = Svmap(fh.read())
        mid = int(f[:-6])
        idx = [i for i, n in enumerate(sv.npcs) if not n.get("_empty") and n.get("Type") == ntype
               and n.get("TypeId") == nid]
        move = None
        if idx:
            move = messagebox.askyesnocancel(tr("mx_npc_place"), tr("mx_npc_move_q", name, len(idx)), parent=w)
            if move is None:
                return
        start = tuple(sv.npcs[idx[0]]["Pos"]) if idx and move else (sv.size / 2.0, 0.0, sv.size / 2.0)

        def put(pos):
            from .svmap_editor import save_svmap_file
            if move:
                sv.npcs[idx[0]]["Pos"] = [float(pos[0]), float(pos[1]), float(pos[2])]
            else:
                sv.npcs.append({"Type": ntype, "TypeId": nid, "Pos": [float(pos[0]), float(pos[1]), float(pos[2])],
                                "Orientation": 0.0, "Patrol": [], "_empty": False})
            try:
                save_svmap_file(p)(sv.to_bytes())
            except OSError as e:
                messagebox.showerror(tr("mx_npc_place"), str(e), parent=w)
                return
            w.destroy()
            messagebox.showinfo(tr("mx_npc_place"), tr("mx_npc_placed", name, mapnames.label(None, mid, known),
                                                       pos[0], pos[2]), parent=parent)
        from .gatemap import pick_point
        pick_point(w, sah, mid, start, put, name)
    b = tk.Frame(w)
    b.pack(fill="x", padx=10, pady=8)
    tk.Button(b, text=tr("mx_npc_pick"), command=go).pack(side="left")
    tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right")
    return w
