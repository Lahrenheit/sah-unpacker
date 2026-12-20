# -*- coding: utf-8 -*-
"""Editor de mapas .WLD (como el WLD Editor de Vicsind, hecho de nuevo sobre el formato de Parsec).

Izquierda: el mapa (minimapa del cliente o relieve sacado de las alturas) con los objetos marcados.
  Rueda = zoom, clic derecho y arrastrar = mover la vista, clic = elegir, arrastrar = mover el elegido.
Derecha: pestanas con las listas (objetos, NPC, portales, spawns, areas, sonidos, musica, efectos, MAni,
  zonas sin monstruos, modelos). Doble clic en una celda = editarla.
Arriba: guardar, alturas (RAW 16 bits), texturas del terreno (TGA 8 bits), datos del mapa y ver en 3D.
"""
import math
import struct
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..wld import Wld, ASSET_GROUPS, GROUP_FOLDERS, FACTIONS, S256
from .wld_tools import WldToolsMixin

BG = "#20242a"
COLORS = {"Buildings": "#e0a040", "Shapes": "#c8c8c8", "Trees": "#4caf50", "Grass": "#7fbf5f", "VAni1": "#9e7fd8",
          "VAni2": "#9e7fd8", "Dungeon": "#e0a040", "Objects": "#d0d070", "npcs": "#ffd54a", "portals": "#40c4ff",
          "spawns": "#ff5252", "areas": "#ffb0e0", "sounds": "#80deea", "music": "#b388ff", "effects": "#ff9e40",
          "mani": "#a0e0a0", "no_mob": "#ff8a80", "monsters": "#ff5252", "ladders": "#40c4ff",
          "safezones": "#69f0ae", "zones": "#4dd0e1"}
DEFAULT_ON = {"Buildings", "Dungeon", "Objects", "npcs", "portals", "spawns", "areas"}
MAX_MARKERS = 6000


def _f(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _rot(fwd):
    return round(math.degrees(math.atan2(fwd[0], fwd[2])) % 360, 1)


def _set_rot(fwd, deg):
    a = math.radians(float(deg))
    h = math.hypot(fwd[0], fwd[2]) or 1.0
    fwd[0], fwd[2] = math.sin(a) * h, math.cos(a) * h


def _center(box):
    return (box[0] + box[3]) / 2, (box[1] + box[4]) / 2, (box[2] + box[5]) / 2


# ------------------------------------------------------------------ columnas de cada pestana
def C(label, get, put=None, width=64):
    return (label, get, put, width)


def _vec(key, i):
    def put(item, v):
        item[key][i] = float(v)
    return (lambda it: _f(it[key][i])), put


def _num(key, cast=int):
    return (lambda it: _f(it[key])), (lambda it, v: it.__setitem__(key, cast(v)))


def _txt(key):
    return (lambda it: it[key].text), (lambda it, v: it[key].set(v))


def _box_move(item, axis, v):
    """Mover una caja cambiando su centro en un eje."""
    c = _center(item["Box"])[axis]
    d = float(v) - c
    item["Box"][axis] += d
    item["Box"][axis + 3] += d


def _box_cols():
    out = []
    for i, ax in enumerate("XYZ"):
        out.append(C(ax, (lambda it, i=i: _f(round(_center(it["Box"])[i], 2))),
                     (lambda it, v, i=i: _box_move(it, i, v))))
    out.append(C(tr("wl_width") + " X", lambda it: _f(round(it["Box"][3] - it["Box"][0], 2)), _resize(0)))
    out.append(C(tr("wl_width") + " Z", lambda it: _f(round(it["Box"][5] - it["Box"][2], 2)), _resize(2)))
    return out


def _resize(axis):
    def put(it, v):
        c = _center(it["Box"])[axis]
        h = float(v) / 2
        it["Box"][axis], it["Box"][axis + 3] = c - h, c + h
    return put


class WldEditor(WldToolsMixin):
    TITLE = "wl_title"
    SAVE_KEY = "sd_save_sah"
    DEFAULT_ON = DEFAULT_ON
    FILETYPE = ("WLD", "*.wld")
    LAYERS = ASSET_GROUPS + ("Objects", "npcs", "portals", "spawns", "areas", "sounds", "zones", "music", "effects",
                             "mani", "no_mob")

    def __init__(self, root, name, raw, on_save=None, sah=None):
        self.name, self.raw, self.on_save, self.sah = name, raw, on_save, sah
        self.w = tk.Toplevel(root)
        self.w.help_topic = "server" if not getattr(self, "TERRAIN", True) else "wld"
        self.w.title("%s - %s" % (tr(self.TITLE), name))
        self.w.geometry("1340x780")
        self.w.minsize(1000, 560)
        self.load(raw)
        self.dirty = False
        self.map_id = name.rsplit(".", 1)[0]
        self.size = self.extent()
        self.scale = 1.0
        self.vx = self.vy = 0.0                 # esquina sup. izq. de la vista (unidades del mapa)
        self.sel = None                         # (capa, indice)
        self.bg_img = None
        self.bg_arr = None
        self.npc_names = self._npc_names()
        self.layers_on = {}
        self.tiles = None
        self._build()
        self._load_background()
        self.undo_init()
        self.w.after(50, self.fit)
        self.w.protocol("WM_DELETE_WINDOW", self.close)

    # ------------------------------------------------------------ puntos de enganche (el editor de .svmap los cambia)
    def load(self, raw):
        self.wld = Wld(raw)

    def extent(self):
        return self.wld.extent()

    def height_at(self, x, z):
        return self.wld.height_at(x, z)

    def data_bytes(self):
        return self.wld.to_bytes()

    def is_obj_layer(self, layer):
        return layer in self.wld.instances

    def layer_row(self, key):
        return 0 if key in ASSET_GROUPS or key == "Objects" else 1

    def layer_label(self, key):
        return {"npcs": "NPC", "portals": tr("wl_portals"), "spawns": "Spawns", "areas": tr("wl_areas"),
                "sounds": tr("wl_sounds"), "music": tr("wl_music"), "effects": tr("wl_effects"), "mani": "MAni",
                "no_mob": tr("wl_nomob"), "zones": tr("wt_zones")}.get(key, key)

    def kind_label(self):
        return "FLD %d" % self.wld.map_size if self.wld.field else "DUN"

    def build_toolbar(self, B):
        if self.wld.field:
            B("wl_h_out", self.export_raw).pack(side="left", padx=(14, 0))
            B("wl_h_in", self.import_raw).pack(side="left", padx=4)
            B("wl_t_out", self.export_tga).pack(side="left", padx=(14, 0))
            B("wl_t_in", self.import_tga).pack(side="left", padx=4)
        B("wl_info", self.map_info).pack(side="left", padx=(14, 0))
        B("btn_3d", self.view_3d).pack(side="left", padx=4)

    def build_extra_tabs(self):
        mf = tk.Frame(self.nb)
        self.nb.add(mf, text=tr("wl_models"))
        self._build_models(mf)

    def fallback_background(self):
        """Fondo cuando no esta el minimapa del cliente: relieve de las alturas."""
        import numpy as np
        if not self.wld.field:
            return None
        n = self.wld.grid
        H = np.frombuffer(self.wld.heights, "<u2").reshape(n, n).astype(np.float32) * 0.02
        return relief(H), tr("wl_relief")

    def portal_links(self):
        return self.wld.portals

    BOX_LAYERS = ("spawns", "areas", "music", "no_mob", "portals", "zones")

    def world_source(self):
        """Wld con alturas y objetos para la vista 3D de la zona."""
        return self.wld

    def new_box_item(self, layer, box):
        """Elemento nuevo de una capa vacia (None = hace falta uno de modelo)."""
        return {"music": {"Box": box, "Radius": 0.0, "Music": 0, "Unknown": 0},
                "no_mob": {"Box": box, "Radius": 0.0},
                "spawns": {"Unknown1": 0, "Box": box, "Radius": 0.0, "Faction": 0, "Unknown3": 0}}.get(layer)

    def after_box_created(self, layer, idx):
        pass

    def new_poly_item(self, poly):
        return None

    def mark_extra(self, layer):
        self.mark()

    # ------------------------------------------------------------ datos de ayuda
    def _npc_names(self):
        out = {}
        self.npc_models = {}
        if self.sah is None:
            return out
        try:
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            f = self.sah.folder_by_parts((b"", b"npcquest"))
            e = f.find_file(b"npcquest.sdata") if f is not None else None
            if e is None:
                return out
            doc = SDataDoc("NpcQuest.SData", read_entry(self.sah, e, 1 << 30))
            for t in doc.tables[:-1]:
                for _m, r in t.rows:
                    out[(r["NpcType"], r["NpcTypeId"])] = r["Name"].text
                    self.npc_models[(r["NpcType"], r["NpcTypeId"])] = r["Model"]
        except Exception:  # noqa
            pass
        return out

    def asset_name(self, group, idx):
        names = self.wld.assets.get(group, [])
        return names[idx].text if 0 <= idx < len(names) else "#%d" % idx

    def tabs_spec(self):
        w = self.wld
        obj_cols = [C("#", lambda it: ""), C(tr("wl_model"), None, None, 200)] + \
            [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")] + \
            [C("Rot°", lambda it: _f(_rot(it["Fwd"])), lambda it, v: _set_rot(it["Fwd"], v))]
        return [
            ("objects", tr("wl_objects"), None, obj_cols),
            ("npcs", "NPC", w.npcs, [C("#", lambda it: ""), C("Type", *_num("Type")), C("TypeId", *_num("TypeId")),
                                     C(tr("cp_name"), lambda it: self.npc_names.get((it["Type"], it["TypeId"]), ""),
                                       None, 160)] +
             [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")] +
             [C("Orient.", *_num("Orientation", float)), C(tr("wl_patrol"), lambda it: str(len(it["Patrol"])))]),
            ("portals", tr("wl_portals"), w.portals,
             [C("#", lambda it: ""), C("Text1", *_txt("Text1"), 110), C("Text2", *_txt("Text2"), 110),
              C(tr("wl_map"), *_num("Map")),
              C(tr("wl_faction"), lambda it: "%d · %s" % (it["Faction"], FACTIONS.get(it["Faction"], "?")),
                lambda it, v: it.__setitem__("Faction", int(str(v).split()[0])), 80)] + _box_cols() +
             [C(tr("wl_dest") + " " + a, *_vec("Dest", i)) for i, a in enumerate("XYZ")]),
            ("spawns", "Spawns", w.spawns,
             [C("#", lambda it: ""), C(tr("wl_faction"),
                                       lambda it: "%d · %s" % (it["Faction"], FACTIONS.get(it["Faction"], "?")),
                                       lambda it, v: it.__setitem__("Faction", int(str(v).split()[0])), 80)] +
             _box_cols() + [C(tr("wl_radius"), *_num("Radius", float))]),
            ("areas", tr("wl_areas"), w.areas,
             [C("#", lambda it: ""), C("Text1", *_txt("Text1"), 130), C("Text2", *_txt("Text2"), 130),
              C("Mode", *_num("Mode"))] + _box_cols()),
            ("sounds", tr("wl_sounds"), w.sounds,
             [C("#", lambda it: ""), C(tr("wl_file"), lambda it: self._nm(w.sound_assets, it["Sound"]), None, 160),
              C("Id", *_num("Sound"))] + [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")] +
             [C(tr("wl_radius"), *_num("Radius", float))]),
            ("zones", tr("wt_zones"), w.zones,
             [C("#", lambda it: "")] + _box_cols() +
             [C(tr("wt_zone_sounds"), lambda it: ", ".join("%d · %s" % (i, self._nm(w.sound_assets, i))
                                                           for i in it["Ids"]),
                lambda it, v: it.__setitem__("Ids", [int(p.strip().split(" ")[0]) for p in str(v).split(",")
                                                     if p.strip()]), 260)]),
            ("music", tr("wl_music"), w.music,
             [C("#", lambda it: ""), C(tr("wl_file"), lambda it: self._nm(w.music_assets, it["Music"]), None, 160),
              C("Id", *_num("Music"))] + _box_cols()),
            ("effects", tr("wl_effects"), w.effects,
             [C("#", lambda it: ""), C("Effect", *_num("Effect")),
              C(tr("cp_name"), lambda it: self._fx_names().get(it["Effect"], ""), None, 170)] +
             [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")] +
             [C("Rot°", lambda it: _f(_rot(it["Fwd"])), lambda it, v: _set_rot(it["Fwd"], v))]),
            ("mani", "MAni", w.mani,
             [C("#", lambda it: ""), C(tr("wl_file"), lambda it: self._nm(w.mani_assets, it["Mani"]), None, 160),
              C("Mani", *_num("Mani")), C("Building", *_num("Building"))] +
             [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")]),
            ("no_mob", tr("wl_nomob"), w.no_mob, [C("#", lambda it: "")] + _box_cols()),
        ]

    def _fx_names(self):
        """Nombres de los efectos del archivo de efectos del mapa (.EFT): el numero Effect es el orden ahi."""
        cache = getattr(self, "_fx_cache", None)
        name = self.wld.effect_file.text if hasattr(self.wld, "effect_file") else ""
        if cache is not None and cache[0] == name:
            return cache[1]
        out = {}
        if self.sah is not None and name:
            try:
                from .model3d_view import ModelViewer
                from ..model3d.effects import read_eft
                a = ModelViewer.assets_for(self.sah)
                p = a.find(name)
                if p:
                    lib = read_eft(a.read(p))
                    for i, n in enumerate(lib.sequence_names):
                        try:            # los nombres vienen en coreano (cp949)
                            n = n.encode("latin-1").decode("cp949")
                        except (UnicodeError, AttributeError):
                            pass
                        out[i] = n
            except Exception:  # noqa
                out = {}
        self._fx_cache = (name, out)
        return out

    @staticmethod
    def _nm(lst, i):
        return lst[i].text if 0 <= i < len(lst) else "#%d" % i

    # ------------------------------------------------------------ ventana
    def _build(self):
        w = self.w
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=(8, 4))
        B = lambda key, cmd: tk.Button(bar, text=tr(key), command=cmd, font=("MS Sans Serif", 9, "bold"))  # noqa
        b = B(self.SAVE_KEY, self.save_sah)
        b.pack(side="left")
        if not self.on_save:
            b.config(state="disabled")
        B("sd_save_file", self.save_file).pack(side="left", padx=4)
        self.build_toolbar(B)
        B("wl_world3d", self.world_3d).pack(side="left", padx=4)
        self.draw_on = tk.BooleanVar(value=False)
        tk.Checkbutton(bar, text=tr("wl_draw"), variable=self.draw_on, font=("MS Sans Serif", 9, "bold"),
                       command=lambda: self.cv.config(cursor="tcross" if self.draw_on.get() else "crosshair")
                       ).pack(side="left", padx=(14, 0))
        self.draw_layer = ttk.Combobox(bar, state="readonly", width=12,
                                       values=[self.layer_label(k) for k in self.BOX_LAYERS])
        self.draw_layer.current(0)
        self.draw_layer.pack(side="left")
        tk.Label(bar, text="%s  ·  %s" % (self.name, self.kind_label()),
                 font=("Courier New", 10, "bold")).pack(side="right")

        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=8)
        w.after(120, lambda: pan.winfo_exists() and pan.sashpos(0, int(pan.winfo_width() * 0.56)))
        left = tk.Frame(pan)
        pan.add(left, weight=5)
        lay1, lay2 = tk.Frame(left, bg="#2b2f36"), tk.Frame(left, bg="#2b2f36")
        lay1.pack(fill="x")
        lay2.pack(fill="x")
        for key in self.LAYERS:
            lay = lay1 if self.layer_row(key) == 0 else lay2
            v = tk.BooleanVar(value=key in self.DEFAULT_ON)
            self.layers_on[key] = v
            lab = self.layer_label(key)
            tk.Checkbutton(lay, text=lab, variable=v, fg=COLORS[key], selectcolor="#333", bg="#2b2f36",
                           activebackground="#2b2f36", activeforeground=COLORS[key], command=self.redraw,
                           font=("Segoe UI", 8)).pack(side="left")
        self.cv = tk.Canvas(left, bg=BG, highlightthickness=0, cursor="crosshair")
        self.build_tools(left)
        self.cv.pack(fill="both", expand=True)
        self.status = tk.Label(left, anchor="w", font=("Courier New", 9))
        self.status.pack(fill="x")
        cv = self.cv
        cv.bind("<Configure>", lambda _e: self.redraw())
        cv.bind("<MouseWheel>", lambda e: self.zoom(1.25 if e.delta > 0 else 0.8, e.x, e.y))
        cv.bind("<Button-4>", lambda e: self.zoom(1.25, e.x, e.y))
        cv.bind("<Button-5>", lambda e: self.zoom(0.8, e.x, e.y))
        cv.bind("<ButtonPress-3>", self._pan_start)
        cv.bind("<B3-Motion>", self._pan_move)
        cv.bind("<ButtonPress-2>", self._pan_start)
        cv.bind("<B2-Motion>", self._pan_move)
        cv.bind("<ButtonPress-1>", self._press)
        cv.bind("<B1-Motion>", self._drag)
        cv.bind("<ButtonRelease-1>", self._release)
        cv.bind("<Motion>", self._motion)
        cv.bind("<Double-Button-1>", self._double)

        right = tk.Frame(pan)
        pan.add(right, weight=4)
        self.nb = ttk.Notebook(right)
        self.nb.pack(fill="both", expand=True)
        self.tabs = {}
        for key, title, items, cols in self.tabs_spec():
            f = tk.Frame(self.nb)
            self.nb.add(f, text=title)
            top = tk.Frame(f)
            top.pack(fill="x", pady=2)
            group = None
            if key == "objects":
                tk.Label(top, text=tr("wl_group")).pack(side="left")
                group = ttk.Combobox(top, state="readonly", width=12, values=list(ASSET_GROUPS) + ["Objects"])
                group.set("Buildings")
                group.pack(side="left", padx=4)
                group.bind("<<ComboboxSelected>>", lambda _e: (self.fill("objects"), self.redraw()))
            tk.Button(top, text=tr("wl_add"), command=lambda k=key: self.add_row(k)).pack(side="left", padx=(8, 2))
            tk.Button(top, text=tr("sd_del"), command=lambda k=key: self.del_rows(k)).pack(side="left")
            q = tk.StringVar()
            tk.Entry(top, textvariable=q, width=16).pack(side="right")
            tk.Label(top, text=tr("search")).pack(side="right")
            fr = tk.Frame(f)
            fr.pack(fill="both", expand=True)
            ids = ["c%d" % i for i in range(len(cols))]
            tv = ttk.Treeview(fr, columns=ids, show="headings", selectmode="extended")
            for cid, (lab, _g, put, wd) in zip(ids, cols):
                tv.heading(cid, text=lab)
                tv.column(cid, width=wd if lab != "#" else 46, stretch=wd > 100, anchor="w" if wd > 100 else "e")
            ys = ttk.Scrollbar(fr, orient="vertical", command=tv.yview)
            xs = ttk.Scrollbar(fr, orient="horizontal", command=tv.xview)
            tv.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            xs.pack(side="bottom", fill="x")
            ys.pack(side="right", fill="y")
            tv.pack(side="left", fill="both", expand=True)
            tv.bind("<Double-1>", lambda e, k=key: self.edit_cell(k, e))
            tv.bind("<<TreeviewSelect>>", lambda _e, k=key: self.on_table_select(k))
            self.tabs[key] = dict(tree=tv, cols=cols, items=items, group=group, q=q)
            q.trace_add("write", lambda *_a, k=key: self.fill(k))
        self.build_extra_tabs()
        for k in self.tabs:
            self.fill(k)

    def _build_models(self, f):
        top = tk.Frame(f)
        top.pack(fill="x", pady=2)
        self.m_group = ttk.Combobox(top, state="readonly", width=14,
                                    values=list(ASSET_GROUPS) + ["Objects", "MAni", tr("wl_music"), tr("wl_sounds")])
        self.m_group.set("Buildings")
        self.m_group.pack(side="left")
        self.m_group.bind("<<ComboboxSelected>>", lambda _e: self.fill_models())
        tk.Button(top, text=tr("wl_add_model"), command=self.add_model).pack(side="left", padx=6)
        tk.Label(f, text=tr("wl_models_hint"), fg="#555", anchor="w", justify="left", wraplength=480).pack(fill="x")
        fr = tk.Frame(f)
        fr.pack(fill="both", expand=True)
        self.m_tree = ttk.Treeview(fr, columns=("i", "n", "u"), show="headings")
        for c, lab, wd in (("i", "#", 50), ("n", tr("wl_file"), 300), ("u", tr("wl_uses"), 70)):
            self.m_tree.heading(c, text=lab)
            self.m_tree.column(c, width=wd, stretch=c == "n", anchor="w" if c == "n" else "e")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.m_tree.yview)
        self.m_tree.configure(yscrollcommand=sb.set)
        self.m_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.m_tree.bind("<Double-1>", self.rename_model)
        self.fill_models()

    def _model_list(self):
        g = self.m_group.get()
        w = self.wld
        if g in w.assets:
            uses = {}
            for it in w.instances[g]:
                uses[it["Asset"]] = uses.get(it["Asset"], 0) + 1
            return w.assets[g], uses
        if g == "MAni":
            lst, key, items = w.mani_assets, "Mani", w.mani
        elif g == tr("wl_music"):
            lst, key, items = w.music_assets, "Music", w.music
        else:
            lst, key, items = w.sound_assets, "Sound", w.sounds
        uses = {}
        for it in items:
            uses[it[key]] = uses.get(it[key], 0) + 1
        return lst, uses

    def fill_models(self):
        lst, uses = self._model_list()
        self.m_tree.delete(*self.m_tree.get_children())
        for i, s in enumerate(lst):
            self.m_tree.insert("", "end", iid=str(i), values=(i, s.text, uses.get(i, 0)))

    def add_model(self):
        lst, _ = self._model_list()
        lst.append(S256())
        lst[-1].set("nuevo.smod")
        self.mark()
        self.fill_models()
        self.m_tree.selection_set(str(len(lst) - 1))
        self.m_tree.see(str(len(lst) - 1))

    def rename_model(self, ev):
        iid = self.m_tree.identify_row(ev.y)
        if not iid:
            return
        lst, _ = self._model_list()
        self._inline_edit(self.m_tree, iid, "#2", lst[int(iid)].text,
                          lambda v: (lst[int(iid)].set(v), self.mark(), self.fill_models(), self.refill_all()))

    # ------------------------------------------------------------ tablas
    def items_of(self, key):
        t = self.tabs[key]
        if key == "objects":
            return self.wld.instances[t["group"].get()]
        return t["items"]

    def fill(self, key):
        t = self.tabs[key]
        tv, cols = t["tree"], t["cols"]
        items = self.items_of(key)
        q = t["q"].get().strip().lower()
        g = t["group"].get() if t["group"] is not None else None
        tv.delete(*tv.get_children())
        for i, it in enumerate(items):
            vals = self.row_values(key, i, it, cols, g)
            if q and not any(q in str(v).lower() for v in vals):
                continue
            tv.insert("", "end", iid=str(i), values=vals)

    def row_values(self, key, i, it, cols, g):
        out = []
        for lab, get, _put, _w in cols:
            if lab == "#":
                out.append(i)
            elif get is None:
                out.append(self.asset_name(g, it["Asset"]))
            else:
                out.append(get(it))
        return out

    def refill_all(self):
        for k in self.tabs:
            self.fill(k)

    def _inline_edit(self, tv, iid, col, value, commit):
        x, y, wd, ht = tv.bbox(iid, col)
        ent = tk.Entry(tv)
        ent.insert(0, value)
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=max(wd, 90), height=ht)
        ent.focus_set()

        def ok(_e=None):
            try:
                commit(ent.get())
            except (ValueError, IndexError) as e:
                messagebox.showerror(tr("wl_title"), str(e), parent=self.w)
                return
            ent.destroy()
        ent.bind("<Return>", ok)
        ent.bind("<KP_Enter>", ok)
        ent.bind("<Escape>", lambda _e: ent.destroy())
        ent.bind("<FocusOut>", lambda _e: ent.winfo_exists() and ent.destroy())

    def edit_cell(self, key, ev):
        t = self.tabs[key]
        tv = t["tree"]
        iid, col = tv.identify_row(ev.y), tv.identify_column(ev.x)
        if not iid or not col:
            return
        lab, get, put, _wd = t["cols"][int(col[1:]) - 1]
        it = self.items_of(key)[int(iid)]
        if key == "objects" and get is None:                 # modelo: elegir de la lista de nombres
            g = t["group"].get()
            names = [s.text for s in self.wld.assets[g]]
            self._pick_model(tv, iid, col, names, it)
            return
        if put is None:
            return

        def commit(v):
            put(it, v)
            self.mark_extra(key)
            tv.item(iid, values=self.row_values(key, int(iid), it, t["cols"], t["group"].get() if t["group"] else None))
            self.redraw()
        self._inline_edit(tv, iid, col, str(tv.set(iid, col)).split(" · ")[0], commit)

    def _pick_model(self, tv, iid, col, names, it):
        x, y, wd, ht = tv.bbox(iid, col)
        cb = ttk.Combobox(tv, values=["%d · %s" % (i, n) for i, n in enumerate(names)], state="readonly")
        if 0 <= it["Asset"] < len(names):
            cb.current(it["Asset"])
        cb.place(x=x, y=y, width=max(wd, 220), height=ht)
        cb.focus_set()

        def ok(_e=None):
            if cb.current() >= 0:
                it["Asset"] = cb.current()
                self.mark()
                self.fill("objects")
                self.redraw()
            cb.destroy()
        cb.bind("<<ComboboxSelected>>", ok)
        cb.bind("<Escape>", lambda _e: cb.destroy())
        cb.bind("<FocusOut>", lambda _e: cb.winfo_exists() and cb.destroy())

    def add_row(self, key, pos=None):
        import copy
        items = self.items_of(key)
        tv = self.tabs[key]["tree"]
        sel = tv.selection()
        if sel:
            new = copy.deepcopy(items[int(sel[0])])
        elif items:
            new = copy.deepcopy(items[-1])
        else:
            messagebox.showinfo(tr("wl_title"), tr("wl_add_empty"), parent=self.w)
            return
        cx, cz = pos if pos is not None else self.view_center()
        if "Pos" in new:
            new["Pos"][0], new["Pos"][2] = cx, cz
            h = self.height_at(cx, cz)
            if h is not None:
                new["Pos"][1] = h
        elif "Box" in new:
            _box_move(new, 0, cx)
            _box_move(new, 2, cz)
        elif "Poly" in new:
            ox, oz = self.item_xz(new)
            for p in new["Poly"]:
                p[0] += cx - ox
                p[1] += cz - oz
            if "Name" in new:
                new["Name"] = new["Name"] + "_2"
        if "Patrol" in new:
            new["Patrol"] = []
        items.append(new)
        self.mark_extra(key)
        self.fill(key)
        if pos is not None:
            layer = self.tabs[key]["group"].get() if key == "objects" else key
            self.sel = (layer, len(items) - 1)
        tv.selection_set(str(len(items) - 1))
        tv.see(str(len(items) - 1))
        self.redraw()

    def del_rows(self, key):
        tv = self.tabs[key]["tree"]
        sel = sorted((int(s) for s in tv.selection()), reverse=True)
        if not sel or not messagebox.askyesno(tr("wl_title"), tr("sd_del_confirm", len(sel)), parent=self.w):
            return
        items = self.items_of(key)
        for i in sel:
            del items[i]
        self.sel = None
        self.mark_extra(key)
        self.fill(key)
        self.redraw()

    def on_table_select(self, key):
        tv = self.tabs[key]["tree"]
        s = tv.selection()
        if not s:
            return
        layer = self.tabs[key]["group"].get() if key == "objects" else key
        self.sel = (layer, int(s[0]))
        if not self.layers_on[layer].get():
            self.layers_on[layer].set(True)
        it = self.layer_items(layer)[self.sel[1]]
        x, z = self.item_xz(it)
        sx, sy = self.to_screen(x, z)
        if not (0 <= sx <= self.cv.winfo_width() and 0 <= sy <= self.cv.winfo_height()):
            self.center_on(x, z)
        self.redraw()

    # ------------------------------------------------------------ mapa
    def layer_items(self, layer):
        w = self.wld
        if layer in w.instances:
            return w.instances[layer]
        return getattr(w, layer)

    @staticmethod
    def item_xz(it):
        if "Pos" in it:
            return it["Pos"][0], it["Pos"][2]
        if "Poly" in it:
            return (sum(p[0] for p in it["Poly"]) / len(it["Poly"]), sum(p[1] for p in it["Poly"]) / len(it["Poly"]))
        c = _center(it["Box"])
        return c[0], c[2]

    def to_screen(self, x, z):
        return (x - self.vx) * self.scale, (self.size - z - self.vy) * self.scale

    def to_world(self, sx, sy):
        return sx / self.scale + self.vx, self.size - (sy / self.scale + self.vy)

    def view_center(self):
        return self.to_world(self.cv.winfo_width() / 2, self.cv.winfo_height() / 2)

    def center_on(self, x, z):
        cw, ch = self.cv.winfo_width(), self.cv.winfo_height()
        self.vx = x - cw / 2 / self.scale
        self.vy = (self.size - z) - ch / 2 / self.scale

    def fit(self):
        cw, ch = max(50, self.cv.winfo_width()), max(50, self.cv.winfo_height())
        self.scale = min(cw, ch) / self.size
        self.vx = -(cw / self.scale - self.size) / 2
        self.vy = -(ch / self.scale - self.size) / 2
        self.redraw()

    def zoom(self, k, sx, sy):
        x, z = self.to_world(sx, sy)
        self.scale = max(0.05, min(64.0, self.scale * k))
        self.vx = x - sx / self.scale
        self.vy = (self.size - z) - sy / self.scale
        self.redraw()

    def _pan_start(self, e):
        self._pan = (e.x, e.y, self.vx, self.vy)

    def _pan_move(self, e):
        x0, y0, vx, vy = self._pan
        self.vx = vx - (e.x - x0) / self.scale
        self.vy = vy - (e.y - y0) / self.scale
        self.redraw()

    def _motion(self, e):
        self.tool_motion(e)
        x, z = self.to_world(e.x, e.y)
        h = self.height_at(x, z)
        self.status.config(text="X: %.1f   Y: %s   Z: %.1f      %s" % (x, "%.1f" % h if h is not None else "-", z,
                                                                       tr("wl_hint")))

    def _double(self, e):
        """Doble clic: sobre un area de monstruos elegida abre sus monstruos (svmap); si no, encuadra el mapa."""
        if self.sel is not None and self.sel[0] == "monsters" and hasattr(self, "edit_mobs"):
            hit = self.cv.find_closest(e.x, e.y, halo=6)
            tags = self.cv.gettags(hit[0]) if hit else ()
            if "it:monsters:%d" % self.sel[1] in tags:
                self.edit_mobs(self.sel[1])
                return
        self.fit()

    def _corner_at(self, e):
        """(indice X, indice Z) de la caja elegida si el clic cae en una de sus esquinas (para agrandar / achicar)."""
        if self.sel is None or self.draw_on.get():
            return None
        items = self.layer_items(self.sel[0])
        if not 0 <= self.sel[1] < len(items) or "Box" not in items[self.sel[1]]:
            return None
        b = items[self.sel[1]]["Box"]
        best = None
        for xi in (0, 3):
            for zi in (2, 5):
                sx, sy = self.to_screen(b[xi], b[zi])
                d = abs(e.x - sx) + abs(e.y - sy)
                if abs(e.x - sx) <= 7 and abs(e.y - sy) <= 7 and (best is None or d < best[0]):
                    best = (d, xi, zi)
        return best[1:] if best else None

    def _press(self, e):
        self._drag_from = None
        self._rect = None
        self._resize = None
        if self.cur_tool() == "select":
            c = self._corner_at(e)
            if c is not None:
                self._resize = c
                return
        if self.tool_press(e):
            return
        if self.draw_on.get():
            self._rect = (e.x, e.y, self.cv.create_rectangle(e.x, e.y, e.x, e.y, outline="#ffd54a", width=2,
                                                              dash=(4, 2)))
            return
        hit = self.cv.find_closest(e.x, e.y, halo=6)
        tags = self.cv.gettags(hit[0]) if hit else ()
        ref = next((t for t in tags if t.startswith("it:")), None)
        if ref:
            _, layer, idx = ref.split(":")
            bx = self.cv.bbox(hit[0])
            if bx and bx[0] - 8 <= e.x <= bx[2] + 8 and bx[1] - 8 <= e.y <= bx[3] + 8:
                self.select(layer, int(idx))
                self._drag_from = (e.x, e.y)
                return
        self._motion(e)

    def _drag(self, e):
        if getattr(self, "_resize", None) and self.sel is not None:
            xi, zi = self._resize
            it = self.layer_items(self.sel[0])[self.sel[1]]
            x, z = self.to_world(e.x, e.y)
            it["Box"][xi] = round(min(max(x, 0.0), float(self.size)), 2)
            it["Box"][zi] = round(min(max(z, 0.0), float(self.size)), 2)
            self._moved = True
            self.redraw()
            return
        if not getattr(self, "_rect", None) and self.cur_tool() != "select":
            self.tool_drag(e)
            return
        if getattr(self, "_rect", None):
            x0, y0, rid = self._rect
            self.cv.coords(rid, x0, y0, e.x, e.y)
            return
        if not self._drag_from or self.sel is None:
            return
        layer, idx = self.sel
        it = self.layer_items(layer)[idx]
        x, z = self.to_world(e.x, e.y)
        x0, z0 = self.item_xz(it)
        dx, dz = x - x0, z - z0
        if "Pos" in it:
            it["Pos"][0] += dx
            it["Pos"][2] += dz
            for p in it.get("Patrol", []):
                p[0] += dx
                p[2] += dz
        elif "Poly" in it:
            for p in it["Poly"]:
                p[0] += dx
                p[1] += dz
        else:
            for a in (0, 2):
                it["Box"][a] += dx if a == 0 else dz
                it["Box"][a + 3] += dx if a == 0 else dz
        self._moved = True
        self.redraw()

    def _release(self, e):
        if getattr(self, "_resize", None) and self.sel is not None:
            self._resize = None
            layer, idx = self.sel
            b = self.layer_items(layer)[idx]["Box"]
            for lo in (0, 1, 2):                       # que el minimo quede antes que el maximo
                if b[lo] > b[lo + 3]:
                    b[lo], b[lo + 3] = b[lo + 3], b[lo]
            if getattr(self, "_moved", False):
                self.mark_extra(layer)
                self.fill("objects" if self.is_obj_layer(layer) else layer)
                self._show_sel_in_table()
            self._moved = False
            self.redraw()
            return
        if not getattr(self, "_rect", None) and self.cur_tool() != "select":
            self.tool_release(e)
            return
        if getattr(self, "_rect", None):
            x0, y0, rid = self._rect
            self._rect = None
            self.cv.delete(rid)
            self.create_box(x0, y0, e.x, e.y)
            return
        if self._drag_from and getattr(self, "_moved", False) and self.sel:
            layer, idx = self.sel
            it = self.layer_items(layer)[idx]
            if "Pos" in it:
                h = self.height_at(it["Pos"][0], it["Pos"][2])
                if h is not None and layer in ("npcs",):
                    it["Pos"][1] = round(h, 3)
            self.mark_extra(layer)
            key = "objects" if self.is_obj_layer(layer) else layer
            self.fill(key)
            self._show_sel_in_table()
        self._drag_from = None
        self._moved = False

    def create_box(self, sx0, sy0, sx1, sy1):
        """Caja nueva dibujada con el mouse en la capa elegida (como en shStudio)."""
        import copy
        if abs(sx1 - sx0) < 4 or abs(sy1 - sy0) < 4:
            return
        layer = self.BOX_LAYERS[max(0, self.draw_layer.current())]
        (ax, az), (bx, bz) = self.to_world(sx0, sy0), self.to_world(sx1, sy1)
        x0, x1 = sorted((ax, bx))
        z0, z1 = sorted((az, bz))
        items = self.layer_items(layer)
        if layer == "safezones":
            new = self.new_poly_item([[x0, z0], [x1, z0], [x1, z1], [x0, z1]])
            if new is None:
                return
            items.append(new)
            self.layers_on[layer].set(True)
            self.mark_extra(layer)
            self.fill(layer)
            self.select(layer, len(items) - 1)
            return
        tpl = None
        if self.sel is not None and self.sel[0] == layer:
            tpl = items[self.sel[1]]
        elif items:
            tpl = items[-1]
        hs = [h for h in (self.height_at(x, z) for x in (x0, x1, (x0 + x1) / 2) for z in (z0, z1, (z0 + z1) / 2))
              if h is not None]
        if tpl is not None:
            y0, y1 = tpl["Box"][1], tpl["Box"][4]
            if hs:
                span = max(abs(y1 - y0), 20.0)
                y0, y1 = min(hs) - 10.0, max(min(hs) - 10.0 + span, max(hs) + 10.0)
            new = copy.deepcopy(tpl)
        else:
            y0, y1 = (min(hs) - 10.0, max(hs) + 40.0) if hs else (-100.0, 400.0)
            new = None
        box = [round(x0, 2), round(y0, 2), round(z0, 2), round(x1, 2), round(y1, 2), round(z1, 2)]
        if new is None:
            new = self.new_box_item(layer, box)
            if new is None:
                messagebox.showinfo(tr("wl_title"), tr("wl_add_empty"), parent=self.w)
                return
        new["Box"] = box
        for k in ("More",):
            if k in new:
                new[k] = []
        if "Mobs" in new:
            new["Mobs"] = []
        new.pop("_empty", None)
        items.append(new)
        idx = len(items) - 1
        self.layers_on[layer].set(True)
        self.mark()
        self.fill(layer)
        self.select(layer, idx)
        self.after_box_created(layer, idx)

    def select(self, layer, idx):
        self.sel = (layer, idx)
        self._show_sel_in_table()
        self.redraw()

    def _show_sel_in_table(self):
        layer, idx = self.sel
        key = "objects" if self.is_obj_layer(layer) else layer
        t = self.tabs[key]
        if key == "objects" and t["group"].get() != layer:
            t["group"].set(layer)
            self.fill("objects")
        self.nb.select(list(self.tabs).index(key))
        tv = t["tree"]
        if tv.exists(str(idx)):
            tv.selection_set(str(idx))
            tv.see(str(idx))

    def _load_background(self):
        """Minimapa del cliente (interface\\minimap\\N.tga) o, si no esta, relieve de las alturas."""
        arr = None
        if self.sah is not None:
            try:
                from ..imaging import read_entry
                from ..model3d.texture import decode_texture
                f = self.sah.folder_by_parts((b"", b"interface", b"minimap"))
                if f is not None:
                    for nm in ("%s.tga" % self.map_id, "minimap_%s.tga" % self.map_id, "%s.dds" % self.map_id):
                        e = f.find_file(nm.encode())
                        if e is not None:
                            arr = decode_texture(nm, read_entry(self.sah, e), limit=2048)[:, :, :3]
                            self.bg_label = "interface\\minimap\\" + nm
                            self.minimap_path = "interface/minimap/" + nm
                            break
            except Exception:  # noqa
                arr = None
        if arr is None:
            fb = self.fallback_background()
            if fb is not None:
                arr, self.bg_label = fb
        self.bg_arr = arr

    def _bg_photo(self):
        import numpy as np
        if self.bg_arr is None:
            return None
        cw, ch = max(1, self.cv.winfo_width()), max(1, self.cv.winfo_height())
        h, w = self.bg_arr.shape[:2]
        k = self.size / max(w, h)                        # unidades del mapa por pixel de la imagen
        ox = (self.size - w * k) / 2
        oy = (self.size - h * k) / 2
        xs = ((np.arange(cw) / self.scale + self.vx - ox) / k).astype(np.int64)
        ys = ((np.arange(ch) / self.scale + self.vy - oy) / k).astype(np.int64)
        okx, oky = (xs >= 0) & (xs < w), (ys >= 0) & (ys < h)
        img = np.empty((ch, cw, 3), np.uint8)
        img[:] = (32, 36, 42)
        sub = self.bg_arr[np.clip(ys, 0, h - 1)][:, np.clip(xs, 0, w - 1)]
        mask = oky[:, None] & okx[None, :]
        img[mask] = sub[mask]
        return tk.PhotoImage(data=b"P6 %d %d 255 " % (cw, ch) + img.tobytes(), format="PPM")

    def redraw(self):
        cv = self.cv
        cv.delete("all")
        try:
            self.bg_img = self._bg_photo()
        except Exception:  # noqa
            self.bg_img = None
        if self.bg_img is not None:
            cv.create_image(0, 0, image=self.bg_img, anchor="nw")
        if hasattr(self, "draw_density"):
            self.draw_density()
        x0, y0 = self.to_screen(0, self.size)
        x1, y1 = self.to_screen(self.size, 0)
        cv.create_rectangle(x0, y0, x1, y1, outline="#555")
        cw, ch = cv.winfo_width(), cv.winfo_height()
        drawn = 0
        r = max(2, min(6, int(self.scale * 3)))
        for layer, var in self.layers_on.items():
            if not var.get():
                continue
            col = COLORS[layer]
            for i, it in enumerate(self.layer_items(layer)):
                if drawn >= MAX_MARKERS:
                    break
                tag = ("it:%s:%d" % (layer, i),)
                if "Poly" in it:
                    pts = [c for p in it["Poly"] for c in self.to_screen(p[0], p[1])]
                    cv.create_polygon(*pts, outline=col, fill="", width=2, tags=tag)
                    sx, sy = self.to_screen(*self.item_xz(it))
                    cv.create_text(sx, sy, text=it.get("Name", ""), fill=col, font=("Segoe UI", 8), tags=tag)
                elif "Box" in it:
                    bx0, by0 = self.to_screen(it["Box"][0], it["Box"][5])
                    bx1, by1 = self.to_screen(it["Box"][3], it["Box"][2])
                    if bx1 < 0 or by1 < 0 or bx0 > cw or by0 > ch:
                        continue
                    cv.create_rectangle(bx0, by0, bx1, by1, outline=col, width=2, tags=tag)
                else:
                    sx, sy = self.to_screen(it["Pos"][0], it["Pos"][2])
                    if sx < -10 or sy < -10 or sx > cw + 10 or sy > ch + 10:
                        continue
                    if layer == "npcs":
                        pts = [self.to_screen(p[0], p[2]) for p in [it["Pos"]] + it["Patrol"]]
                        if len(pts) > 1:
                            cv.create_line(*[c for p in pts for c in p], fill=col, dash=(3, 2))
                        cv.create_oval(sx - r - 1, sy - r - 1, sx + r + 1, sy + r + 1, fill=col, outline="black",
                                       tags=tag)
                    else:
                        cv.create_rectangle(sx - r, sy - r, sx + r, sy + r, fill=col, outline="black", tags=tag)
                drawn += 1
        for p in (self.portal_links() if self.layers_on["portals"].get() else []):
            ax, ay = self.to_screen(*self.item_xz(p))
            dx, dy = self.to_screen(p["Dest"][0], p["Dest"][2])
            if p["Map"] == self._map_num():
                cv.create_line(ax, ay, dx, dy, fill=COLORS["portals"], arrow="last", dash=(4, 3))
        if self.sel:
            layer, idx = self.sel
            items = self.layer_items(layer)
            if 0 <= idx < len(items):
                it = items[idx]
                if "Poly" in it:
                    pts = [c for p in it["Poly"] for c in self.to_screen(p[0], p[1])]
                    cv.create_polygon(*pts, outline="white", fill="", width=3)
                elif "Box" in it:
                    bx0, by0 = self.to_screen(it["Box"][0], it["Box"][5])
                    bx1, by1 = self.to_screen(it["Box"][3], it["Box"][2])
                    cv.create_rectangle(bx0 - 3, by0 - 3, bx1 + 3, by1 + 3, outline="white", width=2)
                    for hx, hy in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):   # esquinas para agrandar
                        cv.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4, fill="white", outline="black")
                    if layer == "monsters" and hasattr(self, "mob_text"):
                        cv.create_text(bx0, by0 - 6, anchor="sw", text=self.mob_text(it)[:80], fill="white",
                                       font=("Segoe UI", 8))
                else:
                    sx, sy = self.to_screen(it["Pos"][0], it["Pos"][2])
                    cv.create_rectangle(sx - r - 4, sy - r - 4, sx + r + 4, sy + r + 4, outline="white", width=2)
                    if "Fwd" in it:
                        a = math.atan2(it["Fwd"][0], it["Fwd"][2])
                        cv.create_line(sx, sy, sx + math.sin(a) * 18, sy - math.cos(a) * 18, fill="white",
                                       arrow="last")
        note = getattr(self, "bg_label", "")
        if drawn >= MAX_MARKERS:
            note += "   " + tr("wl_too_many", MAX_MARKERS)
        cv.create_text(6, ch - 6, anchor="sw", text=note, fill="#9aa", font=("Segoe UI", 8))

    def _map_num(self):
        try:
            return int(self.map_id)
        except ValueError:
            return -1

    # ------------------------------------------------------------ alturas / texturas
    def export_raw(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".raw", initialfile="%s.raw" % self.map_id,
                                         filetypes=[("RAW 16 bits", "*.raw")])
        if p:
            with open(p, "wb") as fh:
                fh.write(self.wld.heights)
            n = self.wld.grid
            messagebox.showinfo(tr("wl_title"), tr("wl_raw_out", p, n, n), parent=self.w)

    def import_raw(self):
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("RAW 16 bits", "*.raw"), (tr("ft_all"), "*.*")])
        if not p:
            return
        data = open(p, "rb").read()
        need = len(self.wld.heights)
        if len(data) != need:
            messagebox.showerror(tr("wl_title"), tr("wl_raw_bad", need, len(data), self.wld.map_size), parent=self.w)
            return
        self.wld.heights = data
        self.mark()
        self._load_background()
        self.redraw()

    def export_tga(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".tga", initialfile="%s.tga" % self.map_id,
                                         filetypes=[("Targa", "*.tga")])
        if not p:
            return
        n = self.wld.grid
        hdr = struct.pack("<BBBHHBHHHHBB", 0, 0, 3, 0, 0, 0, 0, 0, n, n, 8, 0x20)   # gris 8 bits, arriba-izq.
        with open(p, "wb") as fh:
            fh.write(hdr + self.wld.textures)
        messagebox.showinfo(tr("wl_title"), tr("wl_tga_out", p, n, n), parent=self.w)

    def import_tga(self):
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("Targa", "*.tga"), (tr("ft_all"), "*.*")])
        if not p:
            return
        try:
            data = read_tga_gray(open(p, "rb").read())
        except ValueError as e:
            messagebox.showerror(tr("wl_title"), str(e), parent=self.w)
            return
        n = self.wld.grid
        if data[0] != n or data[1] != n:
            messagebox.showerror(tr("wl_title"), tr("wl_tga_bad", n, n, data[0], data[1]), parent=self.w)
            return
        self.wld.textures = data[2]
        self.mark()

    # ------------------------------------------------------------ datos del mapa
    def map_info(self):
        w = self.wld
        d = tk.Toplevel(self.w)
        d.title(tr("wl_info"))
        d.transient(self.w)
        rows = [("Layout", w.layout), (tr("wl_effects_file"), w.effect_file)]
        if w.field:
            rows += [(tr("wl_sky"), w.sky), (tr("wl_cloud") + " 1", w.cloud1), (tr("wl_cloud") + " 2", w.cloud2)]
        vars_ = []
        for r, (lab, s) in enumerate(rows):
            tk.Label(d, text=lab).grid(row=r, column=0, sticky="w", padx=8, pady=2)
            v = tk.StringVar(value=s.text)
            tk.Entry(d, textvariable=v, width=50).grid(row=r, column=1, padx=8, pady=2)
            vars_.append((s, v))
        r = len(rows)
        fog = [tk.StringVar(value=_f(c)) for c in w.colors[2]] + [tk.StringVar(value=_f(w.fog_start)),
                                                                     tk.StringVar(value=_f(w.fog_end))]
        tk.Label(d, text=tr("wl_fog")).grid(row=r, column=0, sticky="w", padx=8)
        ff = tk.Frame(d)
        ff.grid(row=r, column=1, sticky="w", padx=8)
        for lab, v in zip(("R", "G", "B", tr("wl_fog_start"), tr("wl_fog_end")), fog):
            tk.Label(ff, text=lab).pack(side="left")
            tk.Entry(ff, textvariable=v, width=7).pack(side="left", padx=(0, 6))

        def fog_rgb():
            try:
                return tuple(max(0, min(255, int(float(x.get())))) for x in fog[:3])
            except ValueError:
                return (128, 128, 128)
        swatch = tk.Button(ff, text="   ", width=3, bg="#%02x%02x%02x" % fog_rgb())

        def pick_fog():
            from tkinter import colorchooser
            c = colorchooser.askcolor(color="#%02x%02x%02x" % fog_rgb(), parent=d, title=tr("wl_fog"))
            if c and c[0]:
                for var, val in zip(fog[:3], c[0]):
                    var.set(str(int(val)))
                swatch.config(bg=c[1])
        swatch.config(command=pick_fog)
        swatch.pack(side="left", padx=4)
        r += 1
        if w.field:
            tk.Label(d, text=tr("wl_layers")).grid(row=r, column=0, sticky="nw", padx=8, pady=(8, 0))
            lf = tk.Frame(d)
            lf.grid(row=r, column=1, sticky="w", padx=8, pady=(8, 0))
            for L in w.layers:
                tv, sv, tz = tk.StringVar(value=L["Texture"].text), tk.StringVar(value=L["WalkSound"].text), \
                    tk.StringVar(value=_f(L["TileSize"]))
                row = tk.Frame(lf)
                row.pack(fill="x")
                tk.Entry(row, textvariable=tv, width=26).pack(side="left")
                tk.Entry(row, textvariable=tz, width=6).pack(side="left", padx=4)
                tk.Entry(row, textvariable=sv, width=22).pack(side="left")
                vars_.append((L, (tv, tz, sv)))
            r += 1

        def ok():
            try:
                for s, v in vars_:
                    if isinstance(s, S256):
                        s.set(v.get())
                    else:
                        s["Texture"].set(v[0].get())
                        s["TileSize"] = float(v[1].get())
                        s["WalkSound"].set(v[2].get())
                w.colors[2] = [float(x.get()) for x in fog[:3]]
                w.fog_start, w.fog_end = float(fog[3].get()), float(fog[4].get())
            except ValueError as e:
                messagebox.showerror(tr("wl_info"), str(e), parent=d)
                return
            self.mark()
            d.destroy()
        bf = tk.Frame(d)
        bf.grid(row=r, column=0, columnspan=2, pady=8)
        tk.Button(bf, text="OK", width=10, command=ok).pack(side="left", padx=4)
        tk.Button(bf, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="left")

    # ------------------------------------------------------------ 3D
    def view_3d(self):
        if self.sel is None or self.sel[0] not in self.wld.instances:
            messagebox.showinfo(tr("m3d_title"), tr("wl_3d_pick"), parent=self.w)
            return
        if self.sah is None:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_nosah"), parent=self.w)
            return
        from .model3d_view import ModelViewer
        layer, idx = self.sel
        name = self.asset_name(layer, self.wld.instances[layer][idx]["Asset"])
        assets = ModelViewer.assets_for(self.sah)
        path = assets.resolve(name) or assets.find(name, GROUP_FOLDERS.get(layer, ()))
        if not path:
            messagebox.showinfo(tr("m3d_title"), tr("wl_3d_missing", name), parent=self.w)
            return
        try:
            ModelViewer(self.w, self.sah, path)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)

    def world_3d(self):
        """Vista 3D de la zona visible del mapa: terreno + objetos (SMOD / VANI) del .WLD del cliente."""
        wld = self.world_source()
        if self.sah is None or wld is None:
            messagebox.showinfo(tr("m3d_title"), tr("wl_world3d_need"), parent=self.w)
            return
        import importlib.util
        if importlib.util.find_spec("numpy") is None:
            messagebox.showerror(tr("m3d_title"), tr("m3d_numpy"), parent=self.w)
            return
        from .model3d_view import ModelViewer
        from ..model3d.worldview import build_document
        cw, ch = max(1, self.cv.winfo_width()), max(1, self.cv.winfo_height())
        (ax, az), (bx, bz) = self.to_world(0, 0), self.to_world(cw, ch)
        x0, x1 = sorted((ax, bx))
        z0, z1 = sorted((az, bz))
        lim = 600.0                                     # zona maxima (unidades), centrada en la vista
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        x0, x1 = max(x0, cx - lim / 2), min(x1, cx + lim / 2)
        z0, z1 = max(z0, cz - lim / 2), min(z1, cz + lim / 2)
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        try:
            assets = ModelViewer.assets_for(self.sah)
            mm = getattr(self, "minimap_path", "") or ""
            doc, used, _miss = build_document(assets, wld, (x0, z0, x1, z1), GROUP_FOLDERS, mm)
            if doc.scenes[0] is None:
                messagebox.showinfo(tr("m3d_title"), tr("wl_world3d_empty"), parent=self.w)
                return
            ModelViewer(self.w, self.sah, "", title="%s — %s" % (self.name, tr("wl_world3d")), assets=assets,
                        doc=doc)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)
        finally:
            self.w.config(cursor="")

    # ------------------------------------------------------------ guardar
    def mark(self):
        self.undo_push()
        self.dirty = True
        if not self.w.title().startswith("*"):
            self.w.title("*" + self.w.title())

    def _bytes(self):
        try:
            return self.data_bytes()
        except Exception as e:  # noqa
            messagebox.showerror(tr(self.TITLE), str(e), parent=self.w)
            return None

    def save_sah(self):
        data = self._bytes()
        tiles = getattr(self, "tiles", None)
        if data is not None and tiles is not None and tiles.dirty and self.sah is not None:
            # el mapa y sus mascaras / luz juntos en una sola pasada
            from . import sdata_editor
            from .tools import _entry_of
            app = sdata_editor.APP
            e = _entry_of(self.sah, "World\\" + self.name) or _entry_of(self.sah, "world\\" + self.name)
            if app is None or e is None or app.readonly(tr(self.TITLE)):
                messagebox.showerror(tr(self.TITLE), tr("wt_cant_save_tiles"), parent=self.w)
                return
            sdata_editor.save_many_into_sah(app, [(e, data)] + tiles.items_to_save(), tr(self.TITLE))
            tiles.mark_saved()
            self.raw = data
            self.dirty = False
            self.w.title(self.w.title().lstrip("*"))
            return
        if data is not None and self.on_save:
            self.on_save(data)
            self.raw = data
            self.dirty = False
            self.w.title(self.w.title().lstrip("*"))

    def save_file(self):
        data = self._bytes()
        if data is None:
            return
        p = filedialog.asksaveasfilename(parent=self.w, initialfile=self.name, filetypes=[self.FILETYPE])
        if p:
            with open(p, "wb") as fh:
                fh.write(data)
            messagebox.showinfo(tr(self.TITLE), tr("sd_saved_to", p), parent=self.w)

    def close(self):
        if (self.dirty or getattr(self, "sz_dirty", False)) and \
                not messagebox.askyesno(tr(self.TITLE), tr("sd_close_unsaved"), parent=self.w):
            return
        self.w.destroy()


def read_tga_gray(data):
    """TGA sin comprimir (gris 8 bits, o 24/32 bits: se toma el rojo) -> (ancho, alto, bytes de arriba abajo)."""
    if len(data) < 18:
        raise ValueError("TGA invalido")
    idlen, cmtype, itype = data[0], data[1], data[2]
    w, h, bpp, desc = struct.unpack_from("<HHBB", data, 12)
    if cmtype or itype not in (2, 3):
        raise ValueError("Solo TGA sin comprimir (gris 8 bits o color 24/32 bits)")
    off = 18 + idlen
    step = bpp // 8
    px = data[off:off + w * h * step]
    if len(px) < w * h * step:
        raise ValueError("TGA incompleto")
    if step == 1:
        rows = [px[y * w:(y + 1) * w] for y in range(h)]
    else:
        rows = [bytes(px[y * w * step + 2:(y + 1) * w * step:step]) for y in range(h)]
    if not desc & 0x20:                       # origen abajo: dar vuelta
        rows.reverse()
    return w, h, b"".join(rows)


def relief(H):
    """Imagen de relieve (norte arriba) desde una grilla de alturas [z, x]."""
    import numpy as np
    gx = np.gradient(H, axis=1)
    gz = np.gradient(H, axis=0)
    shade = np.clip(0.6 + (gx * -0.5 + gz * 0.5) * 0.25, 0.15, 1.0)
    hn = (H - H.min()) / max(1e-6, float(H.max() - H.min()))
    base = np.stack((70 + 60 * hn, 95 + 70 * hn, 60 + 40 * hn), axis=-1)
    return np.clip(base * shade[:, :, None], 0, 255).astype(np.uint8)[::-1]
