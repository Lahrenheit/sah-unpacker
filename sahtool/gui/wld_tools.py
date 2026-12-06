# -*- coding: utf-8 -*-
"""Herramientas del editor de mapas .WLD (ideas de GX Studio: wld_terrain_view, wld_lightmaps, wld_objects,
wld_effects, wld_actors, wld_regions; BSD-3-Clause, Spelunkern):

- Deshacer / rehacer (Ctrl+Z / Ctrl+Y) de todo lo que cambia el mapa.
- Pinceles sobre el mapa: subir, bajar, suavizar y aplanar el terreno; pintar una capa de textura (mascaras
  A0..A7 de world\\Field\\N\\); pintar la luz (lightmap _l.dds) con un color.
- Ver debajo: minimapa, relieve, la mascara de la capa elegida o la luz.
- Colocar con un clic: el objeto o el efecto elegido (copia) en el punto, a la altura del terreno; puntos del
  recorrido del NPC elegido.
- Girar 15 grados y bajar al terreno lo elegido.
- Luz de un sector: importar una imagen o cambiar brillo / contraste."""
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser

import numpy as np

from ..i18n import tr

TOOLS = ("select", "raise", "lower", "smooth", "flatten", "paint", "light", "place_obj", "place_fx", "patrol")
VIEWS = ("minimap", "relief", "mask", "light")
UNDO_MAX = 25


class WldToolsMixin:
    TERRAIN = True

    # ------------------------------------------------------------ deshacer
    def _state(self):
        try:
            raw = self.data_bytes()
        except Exception:  # noqa
            return None
        tiles = self.tiles.snapshot() if getattr(self, "tiles", None) is not None else None
        return raw, tiles

    def undo_init(self):
        self.undo_stack, self.redo_stack = [], []
        self._cur_state = self._state()
        self.w.bind("<Control-z>", lambda _e: self.undo())
        self.w.bind("<Control-Z>", lambda _e: self.undo())
        self.w.bind("<Control-y>", lambda _e: self.redo())
        self.w.bind("<Control-Y>", lambda _e: self.redo())

    def undo_push(self):
        """Se llama en cada cambio (mark): guarda como deshacible el estado anterior."""
        if getattr(self, "_restoring", False) or not hasattr(self, "undo_stack"):
            return
        new = self._state()
        if new is None or self._cur_state is None or new[0] == self._cur_state[0] and not new[1] and \
                not self._cur_state[1]:
            self._cur_state = new
            return
        self.undo_stack.append(self._cur_state)
        del self.undo_stack[:-UNDO_MAX]
        self.redo_stack.clear()
        self._cur_state = new
        self._undo_buttons()

    def _apply_state(self, st):
        raw, tiles = st
        self._restoring = True
        try:
            getattr(self, "reload_data", self.load)(raw)
            if tiles is not None and getattr(self, "tiles", None) is not None:
                self.tiles.restore(tiles)
            self._cur_state = st
            self.sel = None
            for k in self.tabs:
                self.fill(k)
            if hasattr(self, "m_group"):
                self.fill_models()
            self._view_changed()
            self.mark()
        finally:
            self._restoring = False
        self._undo_buttons()

    def undo(self):
        if not getattr(self, "undo_stack", None):
            return "break"
        self.redo_stack.append(self._cur_state)
        self._apply_state(self.undo_stack.pop())
        return "break"

    def redo(self):
        if not getattr(self, "redo_stack", None):
            return "break"
        self.undo_stack.append(self._cur_state)
        self._apply_state(self.redo_stack.pop())
        return "break"

    def _undo_buttons(self):
        for b, st in ((getattr(self, "b_undo", None), self.undo_stack), (getattr(self, "b_redo", None),
                                                                         self.redo_stack)):
            if b is not None:
                b.config(state="normal" if st else "disabled")

    # ------------------------------------------------------------ barra de herramientas
    def build_tools(self, parent):
        """Fila de herramientas debajo de las capas."""
        f = tk.Frame(parent, bg="#262a31")
        f.pack(fill="x")
        f2 = tk.Frame(parent, bg="#262a31")
        f2.pack(fill="x")
        st = dict(bg="#262a31", fg="#dde", font=("Segoe UI", 8))
        self.b_undo = tk.Button(f, text="↶", width=3, command=self.undo, state="disabled")
        self.b_undo.pack(side="left", padx=(2, 0))
        self.b_redo = tk.Button(f, text="↷", width=3, command=self.redo, state="disabled")
        self.b_redo.pack(side="left", padx=(0, 6))
        tools = [t for t in TOOLS if self.TERRAIN or t == "select"]
        if not self.wld_field():
            tools = [t for t in tools if t not in ("raise", "lower", "smooth", "flatten", "paint", "light")]
        self.tool_keys = tools
        tk.Label(f, text=tr("wt_tool"), **st).pack(side="left")
        self.tool = ttk.Combobox(f, state="readonly", width=17, values=[tr("wt_t_" + t) for t in tools])
        self.tool.current(0)
        self.tool.pack(side="left", padx=2)
        self.tool.bind("<<ComboboxSelected>>", lambda _e: self._tool_changed())
        self.brush = tk.DoubleVar(value=24.0)
        self.strength = tk.DoubleVar(value=0.35)
        self.hard = tk.DoubleVar(value=0.3)
        self.bf = tk.Frame(parent, bg="#262a31")
        self._row1 = f
        for lab, var, lo, hi, res in ((tr("wt_radius"), self.brush, 2, 200, 1), (tr("wt_strength"), self.strength,
                                                                                  0.02, 1, 0.01),
                                      (tr("wt_hard"), self.hard, 0, 0.95, 0.05)):
            tk.Label(self.bf, text=lab, **st).pack(side="left", padx=(6, 0))
            tk.Scale(self.bf, variable=var, from_=lo, to=hi, resolution=res, orient="horizontal", length=80,
                     showvalue=True, bg="#262a31", fg="#dde", highlightthickness=0, font=("Segoe UI", 7),
                     sliderlength=12, width=8).pack(side="left")
        self.layer_cb = ttk.Combobox(f, state="readonly", width=22)
        self.layer_cb.bind("<<ComboboxSelected>>", lambda _e: self._view() == "mask" and self._view_changed())
        self.light_col = (255, 255, 255)
        self.col_btn = tk.Button(f, text="   ", bg="#ffffff", width=3, command=self._pick_light_color)
        self.patrol_bar = tk.Frame(f2, bg="#262a31")
        tk.Button(self.patrol_bar, text=tr("wt_patrol_undo"), command=self.patrol_undo).pack(side="left", padx=2)
        tk.Button(self.patrol_bar, text=tr("wt_patrol_clear"), command=self.patrol_clear).pack(side="left")
        # ver
        vw = [v for v in VIEWS if self.wld_field() or v == "minimap"]
        self.view_keys = vw
        tk.Label(f2, text=tr("wt_view"), **st).pack(side="left", padx=(4, 2))
        self.view = ttk.Combobox(f2, state="readonly", width=18, values=[tr("wt_v_" + v) for v in vw])
        self.view.current(0)
        self.view.pack(side="left")
        self.view.bind("<<ComboboxSelected>>", lambda _e: self._view_changed())
        if self.TERRAIN and self.wld_field():
            tk.Button(f2, text=tr("wt_light_menu"), command=self.light_menu).pack(side="left", padx=4)
            tk.Button(f2, text=tr("mm_btn"), command=self.minimap_dialog).pack(side="left")
        if not self.TERRAIN and hasattr(self, "svm"):
            self.density_on = tk.BooleanVar(value=False)
            tk.Checkbutton(f2, text=tr("dn_density"), variable=self.density_on, command=self.redraw, bg="#262a31",
                           fg="#dde", selectcolor="#262a31", activebackground="#262a31",
                           font=("Segoe UI", 8)).pack(side="left", padx=4)
            tk.Button(f2, text=tr("dn_summary"), command=self.density_summary).pack(side="left")
        self.sel_bar = tk.Frame(f2, bg="#262a31")
        self.sel_bar.pack(side="right", padx=4)
        tk.Button(self.sel_bar, text="⟲ 15°", command=lambda: self.rotate_sel(-15)).pack(side="left")
        tk.Button(self.sel_bar, text="⟳ 15°", command=lambda: self.rotate_sel(15)).pack(side="left")
        tk.Button(self.sel_bar, text=tr("wt_to_ground"), command=self.ground_sel).pack(side="left", padx=2)
        self._fill_layers()
        self._tool_changed()

    def wld_field(self):
        return bool(getattr(self.wld, "field", False))

    def _fill_layers(self):
        if not hasattr(self, "layer_cb"):
            return
        names = []
        for i, l in enumerate(getattr(self.wld, "layers", [])[:8]):
            names.append("%d · %s" % (i, l["Texture"].text))
        self.layer_cb.config(values=names)
        if names and self.layer_cb.current() < 0:
            self.layer_cb.current(min(1, len(names) - 1))

    def cur_tool(self):
        try:
            return self.tool_keys[self.tool.current()]
        except (AttributeError, IndexError):
            return "select"

    def _tool_changed(self):
        t = self.cur_tool()
        for wdg in (self.bf, self.layer_cb, self.col_btn, self.patrol_bar):
            wdg.pack_forget()
        if t in ("raise", "lower", "smooth", "flatten", "paint", "light"):
            self.bf.pack(fill="x", after=self._row1)
            if t == "paint":
                self.layer_cb.pack(side="left", padx=4)
                if self.view_keys and "mask" in self.view_keys and self._view() not in ("mask",):
                    self.view.current(self.view_keys.index("mask"))
                    self._view_changed()
            if t == "light":
                self.col_btn.pack(side="left", padx=4)
                if "light" in self.view_keys and self._view() != "light":
                    self.view.current(self.view_keys.index("light"))
                    self._view_changed()
            if t in ("raise", "lower", "smooth", "flatten") and "relief" in self.view_keys and \
                    self._view() == "minimap":
                self.view.current(self.view_keys.index("relief"))
                self._view_changed()
        elif t == "patrol":
            self.patrol_bar.pack(side="left", padx=4)
        if self.draw_on.get() and t != "select":
            self.draw_on.set(False)
        self.cv.config(cursor="circle" if t in ("raise", "lower", "smooth", "flatten", "paint", "light")
                       else "plus" if t.startswith("place") or t == "patrol" else "crosshair")
        self.redraw()

    def _pick_light_color(self):
        c = colorchooser.askcolor(color="#%02x%02x%02x" % self.light_col, parent=self.w, title=tr("wt_t_light"))
        if c and c[0]:
            self.light_col = tuple(int(v) for v in c[0])
            self.col_btn.config(bg=c[1])

    # ------------------------------------------------------------ vista de fondo
    def _view(self):
        try:
            return self.view_keys[self.view.current()]
        except (AttributeError, IndexError):
            return "minimap"

    def _view_changed(self):
        v = self._view()
        if v == "minimap" or not self.wld_field():
            self._load_background()
        elif v == "relief":
            from .wld_editor import relief
            n = self.wld.grid
            H = np.frombuffer(self.wld.heights, "<u2").reshape(n, n).astype(np.float32) * 0.02
            self.bg_arr, self.bg_label = relief(H), tr("wl_relief")
        elif self.tiles_ok():
            if v == "light":
                self.bg_arr = self.tiles.mosaic("l", 1024)[::-1]
                self.bg_label = tr("wt_v_light")
            else:
                slot = max(0, self.layer_cb.current())
                self.bg_arr = self.tiles.mosaic("a%d" % slot, 1024)[::-1]
                self.bg_label = "%s %d" % (tr("wt_v_mask"), slot)
        self.redraw()

    def tiles_ok(self):
        if getattr(self, "tiles", None) is None:
            from ..wldterrain import FieldTiles
            self.tiles = FieldTiles(self.sah, self.map_id, self.wld.map_size) if self.sah is not None and \
                self.wld_field() else None
            if self.tiles is not None and not self.tiles.available:
                self.tiles_missing_said = getattr(self, "tiles_missing_said", False)
            if hasattr(self, "undo_stack") and self.tiles is not None:
                self._cur_state = self._state()
        return self.tiles is not None and self.tiles.available

    # ------------------------------------------------------------ mouse
    def tool_press(self, e):
        """True si la herramienta se encargo del clic."""
        t = self.cur_tool()
        if t == "select" or self.draw_on.get():
            return False
        x, z = self.to_world(e.x, e.y)
        if t in ("raise", "lower", "smooth", "flatten"):
            n = self.wld.grid
            self._samples = np.frombuffer(bytearray(self.wld.heights), "<u2").reshape(n, n).copy()
            self._fracs = np.zeros(self._samples.shape, np.float32)
            gx, gz = int(round(x / 2.0)), int(round(z / 2.0))
            self._flat = float(self._samples[min(max(gz, 0), n - 1), min(max(gx, 0), n - 1)])
            self._stroke_prev = None
            self._last_bg = 0
            self._stroke(x, z)
            return True
        if t in ("paint", "light"):
            if not self.tiles_ok():
                messagebox.showinfo(tr("wl_title"), tr("wt_no_tiles", self.map_id), parent=self.w)
                return True
            if t == "paint" and self.layer_cb.current() < 0:
                return True
            self._stroke_prev = None
            self._last_bg = 0
            self._stroke(x, z)
            return True
        if t == "place_obj":
            self.place_at("objects", x, z)
            return True
        if t == "place_fx":
            self.place_at("effects", x, z)
            return True
        if t == "patrol":
            self.patrol_add(x, z)
            return True
        return False

    def tool_drag(self, e):
        t = self.cur_tool()
        if t in ("raise", "lower", "smooth", "flatten", "paint", "light") and hasattr(self, "_stroke_prev"):
            x, z = self.to_world(e.x, e.y)
            self._stroke(x, z)
            return True
        return t != "select"

    def tool_release(self, e):
        t = self.cur_tool()
        if t in ("raise", "lower", "smooth", "flatten", "paint", "light"):
            if hasattr(self, "_stroke_prev"):
                del self._stroke_prev
                if getattr(self, "_stroke_changed", False):
                    self._stroke_changed = False
                    self.mark()
                self._view_changed()
            return True
        return t != "select"

    def _stroke(self, x, z):
        from ..wldterrain import stroke_points, sculpt
        t = self.cur_tool()
        r = float(self.brush.get())
        pts = stroke_points(self._stroke_prev, x, z, r)
        self._stroke_prev = (x, z)
        ch = False
        if t in ("raise", "lower", "smooth", "flatten"):
            ch = sculpt(self._samples, self.wld.map_size, pts, r, float(self.strength.get()), float(self.hard.get()),
                        t, self._flat, self._fracs)
            if ch:
                self.wld.heights = self._samples.astype("<u2").tobytes()
        elif t == "paint":
            ch = self.tiles.paint_layer(pts, r, float(self.strength.get()), float(self.hard.get()),
                                        self.layer_cb.current(), len(self.wld.layers))
            if ch:          # capa dominante de cada punto (la usa el juego: sonido de pasos, etc.)
                from ..wldterrain import falloff
                n = self.wld.grid
                ctl = np.frombuffer(bytearray(self.wld.textures), np.uint8).reshape(n, n).copy()
                for px, pz in pts:
                    x0, x1 = max(0, int((px - r) / 2)), min(n, int((px + r) / 2) + 2)
                    z0, z1 = max(0, int((pz - r) / 2)), min(n, int((pz + r) / 2) + 2)
                    ix, iz = np.arange(x0, x1), np.arange(z0, z1)
                    d = np.hypot(iz[:, None] * 2.0 - pz, ix[None, :] * 2.0 - px)
                    ctl[z0:z1, x0:x1][falloff(d, r, float(self.hard.get())) >= .18] = self.layer_cb.current()
                self.wld.textures = ctl.tobytes()
        elif t == "light":
            ch = self.tiles.paint_light(pts, r, float(self.strength.get()), float(self.hard.get()), self.light_col)
        if ch:
            self._stroke_changed = True
            now = time.time()
            if now - self._last_bg > 0.12:          # no recalcular el fondo en cada punto
                self._last_bg = now
                self._view_changed()
        # circulo del pincel
        self._brush_ring(x, z, r)

    def _brush_ring(self, x, z, r):
        self.cv.delete("brush")
        sx, sy = self.to_screen(x, z)
        rr = r * self.scale
        self.cv.create_oval(sx - rr, sy - rr, sx + rr, sy + rr, outline="#ffeb3b", width=1, tags=("brush",))

    def tool_motion(self, e):
        t = self.cur_tool()
        if t in ("raise", "lower", "smooth", "flatten", "paint", "light"):
            x, z = self.to_world(e.x, e.y)
            self._brush_ring(x, z, float(self.brush.get()))

    # ------------------------------------------------------------ colocar / girar / al terreno
    def place_at(self, key, x, z):
        if key not in self.tabs:
            return
        self.add_row(key, pos=(x, z))

    def _selected_items(self):
        """[(capa, item)] de lo elegido en la lista visible (o en el mapa)."""
        out = []
        try:
            key = list(self.tabs)[self.nb.index(self.nb.select())]
        except (tk.TclError, ValueError, IndexError):
            key = None
        if key in self.tabs:
            layer = self.tabs[key]["group"].get() if key == "objects" else key
            items = self.layer_items(layer)
            for s in self.tabs[key]["tree"].selection():
                if int(s) < len(items):
                    out.append((layer, items[int(s)]))
        if not out and self.sel is not None:
            items = self.layer_items(self.sel[0])
            if 0 <= self.sel[1] < len(items):
                out.append((self.sel[0], items[self.sel[1]]))
        return out

    def rotate_sel(self, deg):
        from .wld_editor import _rot, _set_rot
        ch = False
        for _layer, it in self._selected_items():
            if "Fwd" in it:
                _set_rot(it["Fwd"], (_rot(it["Fwd"]) + deg) % 360)
                ch = True
        if ch:
            self.mark()
            self.refill_all()
            self.redraw()

    def ground_sel(self):
        ch = False
        for _layer, it in self._selected_items():
            if "Pos" in it:
                h = self.height_at(it["Pos"][0], it["Pos"][2])
                if h is not None:
                    it["Pos"][1] = round(h, 3)
                    ch = True
        if ch:
            self.mark()
            self.refill_all()
            self.redraw()

    # ------------------------------------------------------------ recorrido de NPC
    def _sel_npc(self):
        if self.sel is not None and self.sel[0] == "npcs":
            items = self.layer_items("npcs")
            if 0 <= self.sel[1] < len(items):
                return items[self.sel[1]]
        messagebox.showinfo(tr("wl_title"), tr("wt_patrol_pick"), parent=self.w)
        return None

    def patrol_add(self, x, z):
        npc = self._sel_npc()
        if npc is None:
            return
        h = self.height_at(x, z)
        y = round(h, 3) if h is not None else npc["Pos"][1]
        npc.setdefault("Patrol", []).append([round(x, 2), y, round(z, 2)])
        self.mark_extra("npcs")
        self.fill("npcs")
        self.redraw()

    def patrol_undo(self):
        npc = self._sel_npc()
        if npc is not None and npc.get("Patrol"):
            npc["Patrol"].pop()
            self.mark_extra("npcs")
            self.fill("npcs")
            self.redraw()

    def patrol_clear(self):
        npc = self._sel_npc()
        if npc is not None and npc.get("Patrol"):
            npc["Patrol"].clear()
            self.mark_extra("npcs")
            self.fill("npcs")
            self.redraw()

    # ------------------------------------------------------------ luz de un sector
    def light_menu(self):
        if not self.tiles_ok():
            messagebox.showinfo(tr("wl_title"), tr("wt_no_tiles", self.map_id), parent=self.w)
            return
        n = self.tiles.n
        d = tk.Toplevel(self.w)
        d.title(tr("wt_light_menu"))
        d.transient(self.w)
        tk.Label(d, text=tr("wt_sector")).grid(row=0, column=0, sticky="w", padx=8, pady=6)
        secs = ["%d%d" % (sz, sx) for sz in range(n) for sx in range(n)]
        sec = ttk.Combobox(d, state="readonly", values=secs, width=6)
        sec.current(0)
        sec.grid(row=0, column=1, sticky="w")
        tk.Label(d, text=tr("wt_sector_hint"), fg="#666", wraplength=330, justify="left").grid(
            row=1, column=0, columnspan=3, sticky="w", padx=8)
        bright, contrast = tk.DoubleVar(value=1.0), tk.DoubleVar(value=1.0)
        for r, (lab, var) in enumerate(((tr("wt_bright"), bright), (tr("wt_contrast"), contrast)), 2):
            tk.Label(d, text=lab).grid(row=r, column=0, sticky="w", padx=8)
            tk.Scale(d, variable=var, from_=0.3, to=2.0, resolution=0.05, orient="horizontal", length=200).grid(
                row=r, column=1, columnspan=2, sticky="w")

        def pick():
            s = secs[sec.current()]
            return int(s[1]), int(s[0])

        def apply_adj():
            sx, sz = pick()
            self.tiles.adjust_light(sx, sz, bright.get(), contrast.get())
            self.mark()
            self._view_changed()
            bright.set(1.0)
            contrast.set(1.0)

        def import_img():
            p = filedialog.askopenfilename(parent=d, filetypes=[(tr("tl_images"),
                                                                 "*.png *.tga *.bmp *.dds *.jpg *.jpeg")])
            if not p:
                return
            try:
                from ..iconmaker import load_image
                img = load_image(p)
                sx, sz = pick()
                self.tiles.set_light(sx, sz, img)
            except Exception as ex:  # noqa
                messagebox.showerror(tr("wl_title"), str(ex), parent=d)
                return
            self.mark()
            self._view_changed()

        def export_img():
            from ..texconv import write_png
            sx, sz = pick()
            px = self.tiles.get(sx, sz, "l")
            if px is None:
                return
            p = filedialog.asksaveasfilename(parent=d, defaultextension=".png",
                                             initialfile="%s_%d%d_l.png" % (self.map_id, sz, sx),
                                             filetypes=[("PNG", "*.png")])
            if p:
                with open(p, "wb") as fh:
                    fh.write(write_png(px))
        bar = tk.Frame(d)
        bar.grid(row=4, column=0, columnspan=3, pady=8, padx=8, sticky="we")
        tk.Button(bar, text=tr("wt_apply_adj"), command=apply_adj).pack(side="left")
        tk.Button(bar, text=tr("wt_import_light"), command=import_img).pack(side="left", padx=4)
        tk.Button(bar, text=tr("wt_export_light"), command=export_img).pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=d.destroy).pack(side="right")


    # ------------------------------------------------------------ minimapa
    def minimap_dialog(self):
        """Minimapa del juego al lado de la vista del terreno (con mezcla para ver si coinciden); guardar la vista
        como PNG de guia, importar un dibujo como minimapa o usar la vista directamente (mapas nuevos)."""
        import base64
        from .. import minimap
        from ..texconv import write_png
        from .model3d_view import ModelViewer
        self.tiles_ok()
        assets = ModelViewer.assets_for(self.sah) if self.sah is not None else None
        if assets is None:
            messagebox.showinfo(tr("wl_title"), tr("wt_cant_save_tiles"), parent=self.w)
            return
        mm = self.sah.folder_by_parts((b"", b"interface", b"minimap"))
        e = mm.find_file(("%s.tga" % self.map_id).encode()) if mm is not None else None
        orig_raw, orig = None, None
        if e is not None:
            from ..imaging import read_entry
            from ..model3d.texture import decode_texture
            orig_raw = read_entry(self.sah, e, 1 << 28)
            try:
                orig = decode_texture("m.tga", orig_raw, limit=2048)[..., :3]
            except Exception:  # noqa
                orig = None
        size = orig.shape[0] if orig is not None else 512
        try:
            render = minimap.render(self.wld, self.tiles, assets, size)
        except Exception as ex:  # noqa
            messagebox.showerror(tr("wl_title"), "%s: %s" % (type(ex).__name__, ex), parent=self.w)
            return
        d = tk.Toplevel(self.w)
        d.title("%s — %s" % (tr("mm_title"), self.map_id))
        d.transient(self.w)
        show = 420
        lab = tk.Label(d, bg="#222")
        lab.pack(padx=8, pady=8)
        mix = tk.DoubleVar(value=0.5 if orig is not None else 1.0)

        def paint(*_):
            from ..iconmaker import resize
            a = render.astype(np.float32)
            if orig is not None:
                o = orig.astype(np.float32)
                if o.shape != a.shape:
                    o = resize(np.dstack([orig, np.full(orig.shape[:2], 255, np.uint8)]), a.shape[1],
                               a.shape[0])[..., :3].astype(np.float32)
                k = float(mix.get())
                img = o * (1 - k) + a * k
            else:
                img = a
            img = img.astype(np.uint8)
            iy = np.arange(show) * img.shape[0] // show
            img = img[iy][:, iy]
            self._mm_photo = tk.PhotoImage(data=base64.b64encode(write_png(np.dstack(
                [img, np.full(img.shape[:2], 255, np.uint8)]))).decode("ascii"))
            lab.config(image=self._mm_photo)
        if orig is not None:
            row = tk.Frame(d)
            row.pack(fill="x", padx=8)
            tk.Label(row, text=tr("mm_game")).pack(side="left")
            tk.Scale(row, variable=mix, from_=0, to=1, resolution=0.05, orient="horizontal", length=260,
                     command=paint, showvalue=False).pack(side="left", padx=6)
            tk.Label(row, text=tr("mm_terrain")).pack(side="left")
        tk.Label(d, text=tr("mm_hint") if orig is not None else tr("mm_hint_new"), fg="#666", wraplength=430,
                 justify="left").pack(fill="x", padx=8, pady=4)
        paint()

        def save_png():
            p = filedialog.asksaveasfilename(parent=d, defaultextension=".png", filetypes=[("PNG", "*.png")],
                                             initialfile="minimapa_%s_terreno.png" % self.map_id)
            if p:
                with open(p, "wb") as fh:
                    fh.write(write_png(np.dstack([render, np.full(render.shape[:2], 255, np.uint8)])))

        def put(img):
            from . import sdata_editor
            app = sdata_editor.APP
            if app is None or app.readonly(tr("mm_title")):
                messagebox.showerror(tr("mm_title"), tr("wt_cant_save_tiles"), parent=d)
                return
            name = "%s.tga" % self.map_id
            data = minimap.encode_like(img, orig_raw, name)
            target = e if e is not None else "interface/minimap/" + name
            if not messagebox.askyesno(tr("mm_title"), tr("mm_replace_q", name), parent=d):
                return
            sdata_editor.save_many_into_sah(app, [(target, data)], tr("mm_title"))
            d.destroy()

        def use_render():
            put(render)

        def import_img():
            p = filedialog.askopenfilename(parent=d, filetypes=[(tr("tl_images"),
                                                                 "*.png *.tga *.bmp *.dds *.jpg *.jpeg")])
            if not p:
                return
            from ..iconmaker import load_image, resize
            img = load_image(p)
            if img.shape[0] != size or img.shape[1] != size:
                img = resize(img, size, size)
            put(img[..., :3])

        def export_cur():
            if orig is None:
                return
            p = filedialog.asksaveasfilename(parent=d, defaultextension=".png", filetypes=[("PNG", "*.png")],
                                             initialfile="minimapa_%s.png" % self.map_id)
            if p:
                with open(p, "wb") as fh:
                    fh.write(write_png(np.dstack([orig, np.full(orig.shape[:2], 255, np.uint8)])))
        bar = tk.Frame(d)
        bar.pack(fill="x", padx=8, pady=(8, 2))
        bar2 = tk.Frame(d)
        bar2.pack(fill="x", padx=8, pady=(2, 8))
        tk.Button(bar, text=tr("mm_save_png"), command=save_png).pack(side="left")
        if orig is not None:
            tk.Button(bar, text=tr("mm_export"), command=export_cur).pack(side="left", padx=4)
        tk.Button(bar2, text=tr("mm_import"), command=import_img).pack(side="left")
        tk.Button(bar2, text=tr("mm_use"), command=use_render).pack(side="left", padx=4)
        tk.Button(bar2, text=tr("gm_res_close"), command=d.destroy).pack(side="right")


    # ------------------------------------------------------------ densidad de monstruos (svmap)
    def density_grid(self, n=48):
        size = float(self.extent())
        g = np.zeros((n, n), np.float32)
        for area in getattr(self.svm, "monsters", []):
            cnt = sum(c for m, c in area["Mobs"] if m)
            if not cnt:
                continue
            b = area["Box"]
            x0, x1 = sorted((b[0], b[3]))
            z0, z1 = sorted((b[2], b[5]))
            i0, i1 = int(max(0, x0) / size * n), int(min(size - 1e-3, x1) / size * n)
            j0, j1 = int(max(0, z0) / size * n), int(min(size - 1e-3, z1) / size * n)
            cells = max(1, (i1 - i0 + 1) * (j1 - j0 + 1))
            g[j0:j1 + 1, i0:i1 + 1] += cnt / float(cells)
        return g

    def draw_density(self):
        if not getattr(self, "density_on", None) or not self.density_on.get():
            return
        g = self.density_grid()
        top = float(np.percentile(g[g > 0], 95)) if (g > 0).any() else 1.0
        n = g.shape[0]
        size = float(self.extent())
        cs = size / n
        for j in range(n):
            for i in range(n):
                v = g[j, i]
                if v <= 0:
                    continue
                k = min(1.0, v / max(top, 1e-6))
                col = "#%02x%02x%02x" % (int(255 * k), int(200 * (1 - k)), 40)
                xa, ya = self.to_screen(i * cs, (j + 1) * cs)
                xb, yb = self.to_screen((i + 1) * cs, j * cs)
                self.cv.create_rectangle(xa, ya, xb, yb, fill=col, outline="", stipple="gray50",
                                         tags=("density",))

    def density_summary(self):
        areas = [a for a in getattr(self.svm, "monsters", []) if any(m and c for m, c in a["Mobs"])]
        total = sum(c for a in areas for m, c in a["Mobs"] if m)
        mobs = {}
        for a in areas:
            for m, c in a["Mobs"]:
                if m and c:
                    mobs[m] = mobs.get(m, 0) + c
        lv = [self.mob_levels.get(m, 0) for m in mobs if self.mob_levels.get(m)]
        g = self.density_grid(16)
        empty = int((g == 0).sum())
        lines = [tr("dn_sum", len(areas), total, len(mobs), (min(lv) if lv else 0), (max(lv) if lv else 0), empty)]
        lines.append("")
        lines.append(tr("dn_top"))
        for m, c in sorted(mobs.items(), key=lambda kv: -kv[1])[:12]:
            lines.append("  %5d × %s (Nv %s)" % (c, self.mob_names.get(m, "#%d" % m), self.mob_levels.get(m, "?")))
        messagebox.showinfo(tr("dn_summary"), "\n".join(lines), parent=self.w)
