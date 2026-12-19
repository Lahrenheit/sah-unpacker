# -*- coding: utf-8 -*-
"""Vista de todo el mundo del servidor:

  MapGraph     como se llega de un mapa a otro (portales de los .svmap, destinos de los Gate-Keepers y reaparicion
               del Map.ini), con los mapas a los que no se llega y los destinos que no existen.
  check_maps   revisar todos los .svmap: monstruos / NPC que no existen, portales a mapas que no existen o fuera del
               mapa, cosas bajo tierra y areas vacias.
  MapLevels    nivel de los monstruos de cada mapa (min / max / promedio) y los niveles sin ningun mapa.
"""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames, mapsetup
from ..sdata.schema import show

OK, WARN, BAD = "ok", "warn", "bad"


def special_maps():
    """Numeros de mapa que los portales usan con otro sentido (los marca el usuario; no se avisan)."""
    from . import prefs
    return set(int(x) for x in prefs.get("special_portal_maps", []) if str(x).isdigit())


_WLD_CACHE = {}       # (data.sah, offset, tamanio) -> Wld leido: el mismo archivo no se vuelve a leer


class World:
    """Todo lo que hace falta leer una vez: .svmap, Map.ini, NpcQuest y Monster del cliente."""

    def __init__(self, app, parent):
        from .tools import _server_file
        from .monster_extra import map_dir
        from .refs import ClientRefs, _doc
        from .gatemap import map_ids
        self.sah = app.st.get("s")
        self.map_ini = _server_file("Map.ini")
        cand = os.path.join(os.path.dirname(self.map_ini), "Map") if self.map_ini else None
        self.map_dir = cand if cand and os.path.isdir(cand) else (map_dir(parent) if self.map_ini else None)
        self.refs = ClientRefs.of(self.sah)
        self.known = mapnames.names(self.sah)
        self.client = set(map_ids(self.sah)) if self.sah is not None else set()
        from ..svmap import Svmap
        self.sv = {}
        for m, p in mapsetup.svmaps(self.map_dir).items():
            try:
                with open(p, "rb") as fh:
                    self.sv[m] = Svmap(fh.read())
            except Exception:  # noqa
                pass
        self.paths = mapsetup.svmaps(self.map_dir)
        self.npq = _doc(self.sah, "npc", "NpcQuest.SData")
        mdoc = _doc(self.sah, "monster", "Monster.SData")
        self.mobs = [(show(r.get("MobName", "")), r.get("Level", 0), r.get("Hp", 0))
                     for _m, r in (mdoc.tables[0].rows if mdoc is not None else [])]
        self.npcs = {}
        for t in (self.npq.tables if self.npq is not None else []):
            if t.title != "Quests":
                for _m, r in t.rows:
                    self.npcs[(r.get("NpcType"), r.get("NpcTypeId"))] = r
        self.starts, self.rebirth, self.count = [], {}, 0
        if self.map_ini:
            from ..srvini import IniFile
            with open(self.map_ini, "rb") as fh:
                ini = IniFile(fh.read())
            self.count = mapsetup.map_count(ini)
            base = next((n for n, _a, _b in ini.sections() if n.strip().upper() == "BASE"), "BASE")
            for k, v in ini.items(base):
                if k.lower().endswith("gamestartmappos"):
                    n = re.findall(r"-?\d+", v)
                    if n and int(n[0]) >= 0:
                        self.starts.append(int(n[0]))
            for name, _a, _b in ini.sections():
                mm = re.match(r"SET_ZONE_(\d+)$", name.strip(), re.I)
                if mm:
                    for k, v in ini.items(name):
                        if k.lower().startswith("rebirthmappos"):
                            n = re.findall(r"-?\d+", v)
                            if n and int(n[0]) >= 0:
                                self.rebirth.setdefault(int(mm.group(1)), set()).add(int(n[0]))
        self._wld = {}

    def label(self, m):
        return mapnames.label(None, m, self.known)

    def wld(self, m):
        if m not in self._wld:
            self._wld[m] = None
            try:
                from .tools import _entry_of
                from ..imaging import read_entry
                from ..wld import Wld
                e = _entry_of(self.sah, "world\\%d.wld" % m) if self.sah is not None else None
                if e is not None:
                    key = (getattr(self.sah, "path", id(self.sah)), e.offset, e.size)
                    hit = _WLD_CACHE.get(key)
                    if hit is None:                      # solo se lee (alturas): se puede compartir entre ventanas
                        hit = Wld(read_entry(self.sah, e, 1 << 30))
                        if len(_WLD_CACHE) > 120:
                            _WLD_CACHE.clear()
                        _WLD_CACHE[key] = hit
                    self._wld[m] = hit
            except Exception:  # noqa
                self._wld[m] = None
        return self._wld[m]

    def ground(self, m, x, z):
        w = self.wld(m)
        try:
            return w.height_at(x, z) if w is not None and w.field else None
        except Exception:  # noqa
            return None

    def mob_name(self, mob):
        return self.mobs[mob][0] if 0 <= mob < len(self.mobs) and self.mobs[mob][0].strip() else "#%d" % mob

    def npc_name(self, t, i):
        r = self.npcs.get((t, i))
        return show(r.get("Name", "")) if r else "?"

    def edges(self):
        """[(desde, hacia, tipo, detalle)] tipo = portal / gate / rebirth."""
        out = []
        for m, sv in sorted(self.sv.items()):
            for k, p in enumerate(sv.portals):
                out.append((m, p["Map"], "portal", "#%d (%.0f, %.0f)" % (k + 1, p["Pos"][0], p["Pos"][2])))
        placed = {}
        for m, sv in self.sv.items():
            for n in sv.npcs:
                if not n.get("_empty"):
                    placed.setdefault((n.get("Type"), n.get("TypeId")), set()).add(m)
        for key, r in self.npcs.items():
            if not isinstance(r.get("Targets"), list):
                continue
            for t in r["Targets"]:
                if not t.get("MapId") and not show(t.get("TargetName", "")).strip():
                    continue
                for m in sorted(placed.get(key, ())):
                    out.append((m, t["MapId"], "gate", "%s → %s" % (show(r.get("Name", "")),
                                                                  show(t.get("TargetName", "")))))
        for m, dests in self.rebirth.items():
            for d in dests:
                if d != m:
                    out.append((m, d, "rebirth", "Map.ini"))
        return out, placed


def _open_svmap(parent, w, m, layer=None, idx=None, x=None, z=None):
    from .svmap_editor import SvmapEditor, save_svmap_file
    p = w.paths.get(m)
    if not p:
        return
    with open(p, "rb") as fh:
        raw = fh.read()
    ed = SvmapEditor(parent.winfo_toplevel(), os.path.basename(p), raw, save_svmap_file(p), w.sah, disk_path=p)

    def go():
        try:
            if layer is not None and idx is not None:
                ed.select(layer, idx)
            if x is not None:
                ed.scale = max(ed.scale, 1.0)
                ed.center_on(float(x), float(z))
            ed.redraw()
        except Exception:  # noqa
            pass
    ed.w.after(400, go)


# ------------------------------------------------------------------ conexiones
class MapGraph:
    NW, NH, GX, GY = 170, 30, 60, 14
    COLORS = {"portal": "#2f6fd0", "gate": "#2a9d2a", "rebirth": "#999999"}

    def __init__(self, app):
        self.app = app
        win = app.root
        win.config(cursor="watch")
        win.update_idletasks()
        try:
            self.wd = World(app, win)
        finally:
            win.config(cursor="")
        if not self.wd.sv:
            messagebox.showinfo(tr("wg_title"), tr("nm_need"), parent=win)
            return
        self.E, self.placed = self.wd.edges()
        w = self.w = tk.Toplevel(win)
        w.title(tr("wg_title"))
        w.geometry("1280x800")
        tk.Label(w, text=tr("wg_hint"), fg="#555", anchor="w", justify="left", wraplength=1240).pack(
            fill="x", padx=10, pady=(8, 4))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10)
        self.show = {k: tk.IntVar(value=1 if k != "rebirth" else 0) for k in self.COLORS}
        for k in self.COLORS:
            tk.Checkbutton(bar, text=tr("wg_k_" + k), variable=self.show[k], fg=self.COLORS[k],
                           command=self.draw).pack(side="left", padx=(0, 10))
        pan = ttk.Panedwindow(w, orient="vertical")
        pan.pack(fill="both", expand=True, padx=10, pady=6)
        top = tk.Frame(pan)
        pan.add(top, weight=3)
        self.cv = tk.Canvas(top, bg="white", highlightthickness=0)
        xs = ttk.Scrollbar(top, orient="horizontal", command=self.cv.xview)
        ys = ttk.Scrollbar(top, orient="vertical", command=self.cv.yview)
        self.cv.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        xs.pack(side="bottom", fill="x")
        self.cv.pack(side="left", fill="both", expand=True)
        side = tk.Frame(top, width=300)
        side.pack(side="right", fill="y")
        self.info = tk.Text(side, width=44, wrap="word", font=("Segoe UI", 9))
        self.info.pack(fill="both", expand=True)
        bottom = tk.Frame(pan)
        pan.add(bottom, weight=1)
        self.pl = ttk.Treeview(bottom, columns=("lv", "map", "what"), show="headings", height=7)
        for c, lab, wd in (("lv", "", 30), ("map", tr("we_map"), 220), ("what", tr("qk_problem"), 800)):
            self.pl.heading(c, text=lab, anchor="w")
            self.pl.column(c, width=wd, stretch=c == "what")
        self.pl.pack(fill="both", expand=True)
        self.pl.bind("<Double-1>", self.open_problem)
        self.sel = None
        self.layout()
        self.problems()
        self.draw()

    # ------------------------------------------------------------ datos
    def nodes(self):
        return sorted(set(self.wd.sv) | {d for _s, d, k, _i in self.E if k != "rebirth"})

    def layout(self):
        """Columnas por distancia desde los mapas donde se empieza; los que no se alcanzan, en la ultima."""
        adj = {}
        for s, d, k, _i in self.E:
            if k != "rebirth":
                adj.setdefault(s, set()).add(d)
        starts = [m for m in self.wd.starts if m in self.wd.sv] or [min(self.wd.sv)]
        dist = {m: 0 for m in starts}
        q = list(starts)
        while q:
            m = q.pop(0)
            for d in adj.get(m, ()):
                if d not in dist:
                    dist[d] = dist[m] + 1
                    q.append(d)
        self.dist = dist
        cols = {}
        maxd = max(dist.values()) if dist else 0
        for m in self.nodes():
            c = dist.get(m, maxd + 1)
            cols.setdefault(c, []).append(m)
        self.pos = {}
        for c, ms in sorted(cols.items()):
            for r, m in enumerate(sorted(ms)):
                self.pos[m] = (20 + c * (self.NW + self.GX), 20 + r * (self.NH + self.GY))
        self.unreach = [m for m in self.nodes() if m not in dist]

    def problems(self):
        self.pl.delete(*self.pl.get_children())
        self.prob = []
        wd = self.wd
        for s, d, k, info in self.E:
            if k == "rebirth":
                continue
            if d in special_maps():
                continue
            if d not in wd.sv:
                self.prob.append((BAD if d < mapnames.NO_NAME_FROM else WARN, s,
                                  tr("wg_p_nodest", tr("wg_k_" + k), info, wd.label(d)) +
                                  ("" if d < mapnames.NO_NAME_FROM else " " + tr("wg_special"))))
            elif d not in wd.client:
                self.prob.append((WARN, s, tr("wg_p_noclient", tr("wg_k_" + k), info, wd.label(d))))
        for key, r in wd.npcs.items():
            if isinstance(r.get("Targets"), list) and any(t.get("MapId") or show(t.get("TargetName", "")).strip()
                                                          for t in r["Targets"]) and key not in self.placed:
                self.prob.append((WARN, None, tr("wg_p_gate_unplaced", show(r.get("Name", "")), key[1])))
        for m in self.unreach:
            self.prob.append((WARN if m not in mapsetup.BZ else BAD, m, tr("wg_p_unreach")))
        for m in mapsetup.BZ:
            if m in wd.sv and m in self.dist:
                continue
            if m in wd.sv and wd.count <= max(mapsetup.BZ):
                self.prob.append((WARN, m, tr("wg_p_bz_off", wd.count)))
        for lv, m, txt in self.prob:
            self.pl.insert("", "end", values=({"bad": "✖", "warn": "⚠"}.get(lv, ""),
                                              wd.label(m) if m is not None else "-", txt))

    def open_problem(self, _e=None):
        sel = self.pl.selection()
        if not sel:
            return
        k = self.pl.index(sel[0])
        m = self.prob[k][1]
        if m is not None:
            self.select(m)

    # ------------------------------------------------------------ dibujo
    def draw(self):
        cv = self.cv
        cv.delete("all")
        show_k = {k for k, v in self.show.items() if v.get()}
        W2, H2 = self.NW / 2, self.NH / 2
        for s, d, k, _i in self.E:
            if k not in show_k or s not in self.pos or d not in self.pos or s == d:
                continue
            hot = self.sel in (s, d)
            if self.sel is not None and not hot:
                col, wdt = "#e4e4e4", 1
            else:
                col, wdt = self.COLORS[k], 2 if hot else 1
            (x1, y1), (x2, y2) = self.pos[s], self.pos[d]
            cv.create_line(x1 + W2, y1 + H2, x2 + W2, y2 + H2, fill=col, width=wdt, arrow="last",
                           arrowshape=(8, 10, 3), dash=(3, 2) if k == "rebirth" else None, tags="edge")
        for m, (x, y) in self.pos.items():
            fill = "#ffe0e0" if m in self.unreach else "#e8f0ff" if m in self.wd.starts else "#f4f4f4"
            if m not in self.wd.sv:
                fill = "#ffc0c0"
            out = "#d08000" if m == self.sel else "#888"
            cv.create_rectangle(x, y, x + self.NW, y + self.NH, fill=fill, outline=out, width=3 if m == self.sel
                                else 1, tags=("node", "n%d" % m))
            cv.create_text(x + 6, y + H2, text=self.wd.label(m)[:26], anchor="w", font=("Segoe UI", 8),
                           tags=("node", "n%d" % m))
        cv.tag_raise("node")
        bb = cv.bbox("all")
        if bb:
            cv.configure(scrollregion=(0, 0, bb[2] + 20, bb[3] + 20))
        cv.tag_bind("node", "<Button-1>", self.click)
        cv.tag_bind("node", "<Double-1>", self.dbl)

    def _node_at(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        for m, (nx, ny) in self.pos.items():
            if nx <= x <= nx + self.NW and ny <= y <= ny + self.NH:
                return m
        return None

    def click(self, e):
        m = self._node_at(e)
        if m is not None:
            self.select(m)

    def dbl(self, e):
        m = self._node_at(e)
        if m is not None:
            _open_svmap(self.w, self.wd, m)

    def select(self, m):
        self.sel = m
        self.draw()
        x, y = self.pos.get(m, (0, 0))
        bb = self.cv.bbox("all")
        if bb:
            self.cv.xview_moveto(max(0, (x - 200) / max(1, bb[2])))
            self.cv.yview_moveto(max(0, (y - 200) / max(1, bb[3])))
        wd = self.wd
        lines = [wd.label(m), tr("wg_dist", self.dist[m]) if m in self.dist else tr("wg_p_unreach"), ""]
        lines.append(tr("wg_out"))
        lines += ["  → %s  (%s %s)" % (wd.label(d), tr("wg_k_" + k), i) for s, d, k, i in self.E if s == m]
        lines += ["", tr("wg_in")]
        lines += ["  ← %s  (%s %s)" % (wd.label(s), tr("wg_k_" + k), i) for s, d, k, i in self.E if d == m]
        self.info.delete("1.0", "end")
        self.info.insert("1.0", "\n".join(lines))


# ------------------------------------------------------------------ revisar los .svmap
# Reglas del servidor (las mismas que revisa Data Studio, MIT): el servidor crea todos los monstruos de un area al
# arrancar; un area toda en pared no hace aparecer nada; un guardia que empieza en una pared no se mueve; una zona de
# reaparicion sin caja (o de menos de 1 de ancho / largo) hace fallar al servidor cuando alguien muere ahi.
MOST_PER_AREA = 10000
USUAL_PER_AREA = 50
GUARD_TYPE = 8


def walkable(sv, x, z):
    """True si la celda (x, z) del .svmap se puede pisar (bit 0 en la mascara). Una mascara corta cuenta como libre."""
    try:
        cx, cz = int(x), int(z)
    except (TypeError, ValueError, OverflowError):
        return False
    n = sv.size
    if not (0 <= cx < n and 0 <= cz < n):
        return False
    bit = cx + cz * n
    if bit // 8 >= len(sv.mask):
        return True
    return not (sv.mask[bit // 8] >> (bit % 8)) & 1


def open_cell(sv, box):
    """True si algun lugar del area (el servidor prueba x0 + i, z0 + j) se puede pisar."""
    import numpy as np
    n = sv.size
    try:
        w = max(1, int(box[3] - box[0]))
        d = max(1, int(box[5] - box[2]))
        x0, z0 = int(box[0]), int(box[2])
    except (TypeError, ValueError, OverflowError):
        return False
    xa, xb = max(0, x0), min(n, x0 + w)
    za, zb = max(0, z0), min(n, z0 + d)
    if xa >= xb or za >= zb:
        return False
    if len(sv.mask) < n * n // 8:
        return True
    grid = getattr(sv, "_grid", None)
    if grid is None:
        grid = np.unpackbits(np.frombuffer(sv.mask, np.uint8), bitorder="little")[:n * n].reshape(n, n)
        sv._grid = grid
    return bool((grid[za:zb, xa:xb] == 0).any())


def check_maps(wd):
    """[(nivel, mapa, capa, indice, x, z, texto)]"""
    out = []
    n_mobs = len(wd.mobs)
    for m, sv in sorted(wd.sv.items()):
        add = lambda lv, layer, i, x, z, key, *a: out.append((lv, m, layer, i, x, z, tr(key, *a), key))  # noqa
        size = sv.size
        for i, area in enumerate(sv.monsters):
            b = area["Box"]
            cx, cz = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
            mobs = [(mob, c) for mob, c in area["Mobs"] if mob and c]
            if not mobs:
                add(WARN, "monsters", i, cx, cz, "cm_empty_area", i + 1)
            for mob, _c in mobs:
                if mob >= n_mobs or not wd.mobs[mob][0].strip():
                    add(BAD, "monsters", i, cx, cz, "cm_bad_mob", i + 1, mob)
            if not (0 <= cx <= size and 0 <= cz <= size):
                add(BAD, "monsters", i, cx, cz, "cm_out", tr("sv_monsters"), i + 1)
            elif mobs and not open_cell(sv, b):
                add(WARN, "monsters", i, cx, cz, "cm_area_wall", i + 1)
            per = {}
            for mob, c in mobs:
                per[mob] = per.get(mob, 0) + c
            for mob, c in sorted(per.items()):
                if c > MOST_PER_AREA:
                    add(BAD, "monsters", i, cx, cz, "cm_too_many", i + 1, c, wd.mob_name(mob), MOST_PER_AREA)
                elif c > USUAL_PER_AREA:
                    add(WARN, "monsters", i, cx, cz, "cm_many", i + 1, c, wd.mob_name(mob), USUAL_PER_AREA)
        for i, n in enumerate(sv.npcs):
            if n.get("_empty"):
                continue
            x, y, z = n["Pos"]
            if not n["Type"] and not n["TypeId"]:
                continue                                   # lugar sin usar
            if (n["Type"], n["TypeId"]) not in wd.npcs:
                add(BAD, "npcs", i, x, z, "cm_bad_npc", i + 1, n["Type"], n["TypeId"])
            if not (0 <= x <= size and 0 <= z <= size):
                add(BAD, "npcs", i, x, z, "cm_out", "NPC", i + 1)
            elif n["Type"] == GUARD_TYPE and n.get("Patrol") and not walkable(sv, x, z):
                add(WARN, "npcs", i, x, z, "cm_guard_wall", i + 1, wd.npc_name(n["Type"], n["TypeId"]))
            g = wd.ground(m, x, z)
            if g is not None and y < g - 5:
                add(WARN, "npcs", i, x, z, "cm_under", "NPC %s" % wd.npc_name(n["Type"], n["TypeId"]), y, g)
        for i, sp in enumerate(sv.spawns):
            boxes = [] if sp.get("_empty") else [sp["Box"]] + list(sp.get("More", []))
            if not boxes:
                add(BAD, "spawns", i, 0, 0, "cm_resp_nobox", i + 1)
                continue
            for bx in boxes:
                cx, cz = (bx[0] + bx[3]) / 2, (bx[2] + bx[5]) / 2
                if bx[3] - bx[0] < 1 or bx[5] - bx[2] < 1:
                    add(BAD, "spawns", i, cx, cz, "cm_resp_small", i + 1)
                elif not all(0 <= v < size for v in (bx[0], bx[2], bx[3], bx[5])):
                    add(WARN, "spawns", i, cx, cz, "cm_resp_out", i + 1, size)
        for i, p in enumerate(sv.portals):
            x, y, z = p["Pos"]
            d = p["Map"]
            if d in special_maps():
                continue
            if d not in wd.sv:
                add(BAD if d < mapnames.NO_NAME_FROM else WARN, "portals", i, x, z, "cm_portal_nomap", i + 1,
                    wd.label(d) + ("" if d < mapnames.NO_NAME_FROM else " " + tr("wg_special")))
            else:
                dx, dy, dz = p["Dest"]
                ds = wd.sv[d].size
                if not (0 <= dx <= ds and 0 <= dz <= ds):
                    add(BAD, "portals", i, x, z, "cm_portal_out", i + 1, wd.label(d), dx, dz)
                else:
                    g = wd.ground(d, dx, dz)
                    if g is not None and dy < g - 5:
                        add(WARN, "portals", i, x, z, "cm_portal_under", i + 1, wd.label(d), dy, g)
            if p["MinLevel"] > p["MaxLevel"]:
                add(WARN, "portals", i, x, z, "cm_portal_levels", i + 1, p["MinLevel"], p["MaxLevel"])
    order = {"bad": 0, "warn": 1}
    out.sort(key=lambda r: (order.get(r[0], 2), r[1]))
    return out


def check_maps_window(app):
    root = app.root
    root.config(cursor="watch")
    root.update_idletasks()
    try:
        wd = World(app, root)
    finally:
        root.config(cursor="")
    if not wd.sv:
        messagebox.showinfo(tr("cm_title"), tr("nm_need"), parent=root)
        return
    from .gmpanel import _bg
    root.config(cursor="watch")

    def done(rows):
        root.config(cursor="")
        _show_checks(app, wd, rows)
    _bg(root, lambda: check_maps(wd), done, lambda m: (root.config(cursor=""), messagebox.showerror(
        tr("cm_title"), m, parent=root)))


def _show_checks(app, wd, rows):
    from .tools import ResultsWindow
    root = app.root
    shown = [({"bad": "✖", "warn": "⚠"}.get(r[0], ""), wd.label(r[1]), r[2], r[3] + 1, round(r[4], 1),
              round(r[5], 1), r[6]) for r in rows]

    def go(row):
        k = shown.index(row) if row in shown else None
        if k is None:
            return
        r = rows[k]
        _open_svmap(root, wd, r[1], r[2], r[3], r[4], r[5])

    def fixer(codes):
        def run(win):
            fixes = [r for r in rows if r[7] in codes]
            if not fixes:
                messagebox.showinfo(tr("cm_title"), tr("fx_none"), parent=win.w)
                return
            maps = sorted({r[1] for r in fixes})
            if not messagebox.askyesno(tr("cm_title"), tr("fx_q", len(fixes), len(maps), ", ".join(
                    wd.label(m) for m in maps[:12]) + (" ..." if len(maps) > 12 else "")), parent=win.w):
                return
            from .srvbackup import ask_backup
            if not ask_backup(win.w, "arreglos"):
                return
            try:
                n = apply_fixes(wd, fixes)
            except OSError as e:
                messagebox.showerror(tr("cm_title"), str(e), parent=win.w)
                return
            win.w.destroy()
            messagebox.showinfo(tr("cm_title"), tr("fx_done", n), parent=root)
            check_maps_window(app)
        return run

    def special(win):
        nums = sorted({int(re.findall(r"\d+", r[6])[-1]) for r in rows if r[7] == "cm_portal_nomap"
                       and re.findall(r"\d+", r[6])})
        nums = [x for x in nums if x >= mapnames.NO_NAME_FROM] or nums
        if not nums:
            messagebox.showinfo(tr("cm_title"), tr("fx_none"), parent=win.w)
            return
        from tkinter import simpledialog
        txt = simpledialog.askstring(tr("cm_title"), tr("fx_special_q"), initialvalue=", ".join(map(str, nums)),
                                     parent=win.w)
        if txt is None:
            return
        from . import prefs
        cur = set(int(x) for x in prefs.get("special_portal_maps", []) if str(x).isdigit())
        cur |= {int(x) for x in re.findall(r"\d+", txt)}
        prefs.put("special_portal_maps", sorted(cur))
        win.w.destroy()
        check_maps_window(app)
    nbad = sum(1 for r in rows if r[0] == BAD)
    ResultsWindow(root, tr("cm_title"), [("", 30), (tr("we_map"), 200), (tr("cm_layer"), 80), ("#", 50),
                                         ("X", 70), ("Z", 70), (tr("qk_problem"), 520)], shown, on_open=go,
                  info=tr("cm_info", len(wd.sv), nbad, len(rows) - nbad),
                  extra_buttons=[(tr("fx_npc"), fixer({"cm_bad_npc"})),
                                 (tr("fx_ground"), fixer({"cm_under", "cm_portal_under"})),
                                 (tr("fx_empty"), fixer({"cm_empty_area"})),
                                 (tr("fx_special"), special),
                                 (tr("cmd_btn"), lambda win: db_check_window(app, wd, win.w))])


def check_maps_db(wd, mob_rows, drop_counts):
    """Monstruos puestos en los .svmap contra PS_GameDefs: mob_rows = {MobID: MobName}, drop_counts = {MobID: n de
    lugares de drop con algo}. [(nivel, mapa, capa, indice, x, z, texto, codigo)], uno por monstruo y area."""
    out = []
    for m, sv in sorted(wd.sv.items()):
        for i, area in enumerate(sv.monsters):
            b = area["Box"]
            cx, cz = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
            for mob in sorted({mob for mob, c in area["Mobs"] if mob and c}):
                if mob not in mob_rows:
                    out.append((BAD, m, "monsters", i, cx, cz, tr("cmd_missing", i + 1, mob, wd.mob_name(mob)),
                                "cmd_missing"))
                elif not drop_counts.get(mob):
                    out.append((WARN, m, "monsters", i, cx, cz, tr("cmd_nodrops", i + 1, mob, wd.mob_name(mob)),
                                "cmd_nodrops"))
    return out


def db_check_window(app, wd, parent):
    from .tools import _db_tool

    def then(db):
        from .. import gmdb
        from .gmpanel import _bg
        gm = gmdb.Gm(db)

        def work():
            mobs = {int(r[0]): str(r[1] or "") for r in gm.q("SELECT [MobID], [MobName] FROM %s" % gmdb.T(
                gmdb.MOBS))[1]}
            drops = {}
            if gm.has(gmdb.DROPS, "MobID", "Grade"):
                drops = {int(r[0]): int(r[1]) for r in gm.q(
                    "SELECT [MobID], COUNT(*) FROM %s WHERE [Grade] > 0 GROUP BY [MobID]" % gmdb.T(gmdb.DROPS))[1]}
            return mobs, drops

        def done(res):
            rows = check_maps_db(wd, *res)
            from .tools import ResultsWindow
            shown = [({"bad": "✖", "warn": "⚠"}.get(r[0], ""), wd.label(r[1]), r[3] + 1, round(r[4], 1),
                      round(r[5], 1), r[6]) for r in rows]

            def go(row):
                k = shown.index(row) if row in shown else None
                if k is not None:
                    r = rows[k]
                    _open_svmap(app.root, wd, r[1], r[2], r[3], r[4], r[5])
            nbad = sum(1 for r in rows if r[0] == BAD)
            ResultsWindow(app.root, tr("cmd_title"), [("", 30), (tr("we_map"), 200), ("#", 50), ("X", 70),
                                                      ("Z", 70), (tr("qk_problem"), 560)], shown, on_open=go,
                          info=tr("cmd_info", len(res[0]), nbad, len(rows) - nbad))
        _bg(parent, work, done, lambda m: messagebox.showerror(tr("cmd_title"), m, parent=parent))
    _db_tool(app, then)


def apply_fixes(wd, fixes):
    """Sacar NPC inexistentes, subir al piso, borrar areas vacias. Guarda cada .svmap tocado. Devuelve cuantos."""
    from .svmap_editor import save_svmap_file
    by_map = {}
    for r in fixes:
        by_map.setdefault(r[1], []).append(r)
    n = 0
    for m, rs in by_map.items():
        sv = wd.sv[m]
        drop_npc, drop_area = set(), set()
        for r in rs:
            code, i = r[7], r[3]
            if code == "cm_bad_npc":
                drop_npc.add(i)
            elif code == "cm_empty_area":
                drop_area.add(i)
            elif code == "cm_under" and r[2] == "npcs":
                x, _y, z = sv.npcs[i]["Pos"]
                g = wd.ground(m, x, z)
                if g is not None:
                    sv.npcs[i]["Pos"] = [x, round(g + 0.5, 2), z]
                    n += 1
            elif code == "cm_portal_under":
                p = sv.portals[i]
                dx, _dy, dz = p["Dest"]
                g = wd.ground(p["Map"], dx, dz)
                if g is not None:
                    p["Dest"] = [dx, round(g + 0.5, 2), dz]
                    n += 1
        if drop_npc:
            sv.npcs = [x for k, x in enumerate(sv.npcs) if k not in drop_npc]
            n += len(drop_npc)
        if drop_area:
            sv.monsters = [x for k, x in enumerate(sv.monsters) if k not in drop_area]
            n += len(drop_area)
        save_svmap_file(wd.paths[m])(sv.to_bytes())
    return n


# ------------------------------------------------------------------ niveles por mapa
def map_levels(wd):
    """[(mapa, min, max, promedio, cantidad, [nombres mas comunes])] de los mapas con monstruos."""
    out = []
    for m, sv in sorted(wd.sv.items()):
        tot, s, lo, hi, cnt = 0, 0.0, None, None, {}
        for area in sv.monsters:
            for mob, c in area["Mobs"]:
                if not mob or not c or mob >= len(wd.mobs):
                    continue
                lv = wd.mobs[mob][1]
                if lv <= 0:
                    continue
                tot += c
                s += lv * c
                lo = lv if lo is None else min(lo, lv)
                hi = lv if hi is None else max(hi, lv)
                cnt[mob] = cnt.get(mob, 0) + c
        if tot:
            top = [wd.mobs[k][0] for k, _c in sorted(cnt.items(), key=lambda kv: -kv[1])[:3]]
            out.append((m, lo, hi, s / tot, tot, top))
    return out


class MapLevels:
    def __init__(self, app):
        root = app.root
        root.config(cursor="watch")
        root.update_idletasks()
        try:
            self.wd = World(app, root)
        finally:
            root.config(cursor="")
        if not self.wd.sv:
            messagebox.showinfo(tr("lvm_title"), tr("nm_need"), parent=root)
            return
        self.rows = map_levels(self.wd)
        w = self.w = tk.Toplevel(root)
        w.title(tr("lvm_title"))
        w.geometry("1200x760")
        tk.Label(w, text=tr("lvm_hint"), fg="#555", anchor="w", justify="left", wraplength=1160).pack(
            fill="x", padx=10, pady=(8, 4))
        pan = ttk.Panedwindow(w, orient="vertical")
        pan.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        top = tk.Frame(pan)
        pan.add(top, weight=1)
        cols = (("map", tr("we_map"), 240), ("lo", tr("lvm_min"), 60), ("hi", tr("lvm_max"), 60),
                ("avg", tr("lvm_avg"), 70), ("n", tr("lvm_count"), 70), ("top", tr("lvm_top"), 520))
        self.tv = ttk.Treeview(top, columns=[c[0] for c in cols], show="headings", height=10)
        for c, lab, wd_ in cols:
            self.tv.heading(c, text=lab, anchor="w", command=lambda c=c: self.sort(c))
            self.tv.column(c, width=wd_, stretch=c == "top")
        sb = ttk.Scrollbar(top, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tv.bind("<Double-1>", self.dbl)
        bot = tk.Frame(pan)
        pan.add(bot, weight=1)
        self.cv = tk.Canvas(bot, bg="white", highlightthickness=1, highlightbackground="#aaa")
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", lambda _e: self.draw())
        self.gaps_lbl = tk.Label(w, text="", fg="#a05a00", anchor="w", justify="left", wraplength=1160)
        self.gaps_lbl.pack(fill="x", padx=10, pady=(0, 8))
        self.key = "avg"
        self.fill()

    def sort(self, key):
        self.key = key
        self.fill()

    def fill(self):
        idx = {"map": 0, "lo": 1, "hi": 2, "avg": 3, "n": 4}.get(self.key, 3)
        self.rows.sort(key=lambda r: r[idx])
        self.tv.delete(*self.tv.get_children())
        for r in self.rows:
            self.tv.insert("", "end", iid=str(r[0]), values=(self.wd.label(r[0]), r[1], r[2], "%.1f" % r[3], r[4],
                                                            ", ".join(r[5])))
        covered = set()
        for r in self.rows:
            covered.update(range(r[1], r[2] + 1))
        top = max((r[2] for r in self.rows), default=0)
        gaps = [lv for lv in range(1, top + 1) if lv not in covered]
        runs, start = [], None
        for lv in gaps + [None]:
            if lv is not None and start is None:
                start = prev = lv
            elif lv is not None and lv == prev + 1:
                prev = lv
            else:
                if start is not None:
                    runs.append("%d" % start if start == prev else "%d-%d" % (start, prev))
                start = prev = lv
        self.gaps_lbl.config(text=tr("lvm_gaps", ", ".join(runs)) if runs else tr("lvm_nogaps"),
                             fg="#a05a00" if runs else "#1a6e1a")
        self.draw()

    def draw(self):
        cv = self.cv
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 100 or H < 60 or not self.rows:
            return
        rows = sorted(self.rows, key=lambda r: r[3])
        top = max(r[2] for r in rows)
        L, R, T, B = 40, 10, 18, 22
        bw = (W - L - R) / len(rows)
        cv.create_text(L, 8, text=tr("lvm_chart"), anchor="w", font=("Segoe UI", 8, "bold"))
        for lv in range(0, top + 1, 10):
            y = T + (1 - lv / float(top)) * (H - T - B)
            cv.create_line(L, y, W - R, y, fill="#eee")
            cv.create_text(L - 4, y, text=str(lv), anchor="e", font=("Segoe UI", 7))
        for k, r in enumerate(rows):
            x = L + k * bw
            y1 = T + (1 - r[2] / float(top)) * (H - T - B)
            y2 = T + (1 - r[1] / float(top)) * (H - T - B)
            ya = T + (1 - r[3] / float(top)) * (H - T - B)
            cv.create_rectangle(x + 1, y1, x + max(2, bw - 1), max(y2, y1 + 2), fill="#9ec5f0", outline="")
            cv.create_line(x + 1, ya, x + max(2, bw - 1), ya, fill="#c03030", width=2)
            if bw >= 14:
                cv.create_text(x + bw / 2, H - B + 8, text=str(r[0]), font=("Segoe UI", 6))

    def dbl(self, _e=None):
        sel = self.tv.selection()
        if sel:
            _open_svmap(self.w, self.wd, int(sel[0]))
