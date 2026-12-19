# -*- coding: utf-8 -*-
"""Ventana del visor 3D (como el Asset Viewer / MON viewer de GX Studio).

Izquierda: las filas del archivo (modelos de un .MON, armas de un .ITM, piezas de un .MLT,
texturas posibles de un .3DC/.3DO, partes de un .SMOD, secuencias/emisores de un .EFT).
Derecha: vista 3D. Arrastrar = girar, rueda = zoom, doble clic = vista inicial.
"""
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr

BG = "#ecebe6"


def _ppm(img):
    h, w = img.shape[:2]
    return b"P6 %d %d 255 " % (w, h) + img.tobytes()


class ModelViewer:
    _assets = {}          # id(sah) -> (sah, SahAssets, Renderer): el indice se arma una sola vez

    @classmethod
    def assets_for(cls, sah):
        from ..model3d.scenes import SahAssets
        hit = cls._assets.get(id(sah))
        if not hit or hit[0] is not sah:
            cls._assets = {id(sah): (sah, SahAssets(sah), None)}
            hit = cls._assets[id(sah)]
        return hit[1]

    def __init__(self, root, sah, path, select=None, title=None, assets=None, doc=None):
        from ..model3d.scenes import Renderer, open_asset
        self.assets = assets if assets is not None else ModelViewer.assets_for(sah)
        self.renderer = Renderer(self.assets)
        real = (self.assets.resolve(path) or path) if path else ""
        self.doc = doc if doc is not None else open_asset(self.assets, real)
        self.path = real
        w = self.win = tk.Toplevel(root)
        w.help_topic = "viewer3d"
        w.title(title or "%s — %s" % (real.rsplit("/", 1)[-1], tr("m3d_title")))
        w.geometry("1080x620")
        w.minsize(760, 440)
        self.scene = None
        self.turn = 0.0
        self.tilt = 0.0
        self.zoom = 1.0
        self.t0 = time.time()
        self.paused_at = 0.0
        self.playing = tk.BooleanVar(value=True)
        self.spin = tk.BooleanVar(value=False)
        self.fx = tk.BooleanVar(value=True)
        self.anim = tk.StringVar(value="")
        self.photo = None
        self._drag = None
        self._job = None
        self._busy = False
        self._dirty = True

        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True)
        left = tk.Frame(pan)
        pan.add(left, weight=3)
        top = tk.Frame(left)
        top.pack(fill="x", padx=4, pady=(4, 2))
        tk.Label(top, text=tr("search")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q).pack(side="left", fill="x", expand=True, padx=4)
        from . import prefs
        self.hide_q = prefs.bool_var("hide_question_names", False, lambda: self.fill())
        if "Name" in self.doc.columns:
            tk.Checkbutton(top, text=tr("sd_hide_q"), variable=self.hide_q).pack(side="left")
        # .ITM: que items del Item.SData del cliente usan cada registro y para que clases son
        self.users = itm_users(sah, self.assets, real) if real.lower().endswith((".itm", ".it2", ".mlt")) else None
        self.extra_cols = [tr("itu_classes"), tr("itu_items")] if self.users is not None else []
        from .colfilter import ColumnFilter
        self.colfilter = ColumnFilter(left, lambda: self.fill(), rows=1)
        self.colfilter.set_columns(list(self.doc.columns) + self.extra_cols)
        self.colfilter.frame.pack(fill="x", padx=4, pady=(0, 2))
        cols = ["c%d" % i for i in range(len(self.doc.columns) + len(self.extra_cols))]
        frame = tk.Frame(left)
        frame.pack(fill="both", expand=True, padx=4)
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        for c, title_ in zip(cols, list(self.doc.columns) + self.extra_cols):
            self.tree.heading(c, text=title_)
            wide = title_ in ("Name", "Mesh", "Texture", "Effects") or title_ in self.extra_cols
            width = 170 if wide else 62
            if self.extra_cols and title_ in ("Mesh", "Texture"):
                width = 110
            self.tree.column(c, width=width, anchor="w" if wide else "e", stretch=wide)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        info = "%s  ·  %s" % (self.doc.kind_label, real.replace("/", "\\"))
        kind = users_summary(self.users) if self.users else itm_kind(real)
        if kind:
            info += "  ·  " + kind
        self.count_lbl = tk.Label(left, text="", anchor="w", fg="#000000", font=("Segoe UI", 9, "bold"))
        self.count_lbl.pack(fill="x", padx=4, pady=(2, 0))
        self.status = tk.Label(left, text=info, anchor="w", fg="#444", justify="left", wraplength=560)
        self.status.pack(fill="x", padx=4, pady=(2, 4))
        self.rec_info = None
        if self.users is not None:
            self.rec_info = tk.Label(left, text="", anchor="w", fg="#1a5e9a", justify="left", wraplength=560)
            self.rec_info.pack(fill="x", padx=4, pady=(0, 4))
        if real.lower().endswith((".itm", ".it2", ".mlt")) and sah is not None:
            self.sah = sah
            eb = tk.Frame(left)
            eb.pack(fill="x", padx=4, pady=(0, 4))
            tk.Button(eb, text=tr("it_add"), command=self.itm_add).pack(side="left")
            tk.Button(eb, text=tr("it_dup"), command=self.itm_dup).pack(side="left", padx=3)
            tk.Button(eb, text=tr("it_edit"), command=self.itm_edit).pack(side="left")
            tk.Button(eb, text=tr("it_del"), command=self.itm_del).pack(side="left", padx=3)
            tk.Button(eb, text=tr("im_btn"), command=self.itm_import).pack(side="left", padx=(10, 0))
            if real.lower().endswith((".itm", ".it2")):
                tk.Button(eb, text=tr("wm_btn"), command=self.itm_weapon).pack(side="left", padx=3)
            self.tree.bind("<Double-1>", lambda _e: self.itm_edit())

        right = tk.Frame(pan, bg=BG)
        pan.add(right, weight=4)
        self.canvas = tk.Canvas(right, bg=BG, highlightthickness=0, width=460, height=460)
        self.canvas.pack(fill="both", expand=True, padx=4, pady=4)
        self.img_id = self.canvas.create_image(0, 0, anchor="center")
        self.msg_id = self.canvas.create_text(10, 10, anchor="nw", fill="#9a2020", width=440, text="")
        bar = tk.Frame(right, bg=BG)
        bar.pack(fill="x", padx=4, pady=(0, 2))
        self.play_btn = tk.Button(bar, text="⏸ " + tr("m3d_pause"), width=10, command=self.toggle_play)
        self.play_btn.pack(side="left")
        tk.Checkbutton(bar, text=tr("m3d_spin"), variable=self.spin, bg=BG, command=self.kick).pack(side="left", padx=6)
        self.fx_cb = tk.Checkbutton(bar, text=tr("m3d_effects"), variable=self.fx, bg=BG, command=self.redraw)
        self.fx_cb.pack(side="left")
        self.anim_cb = ttk.Combobox(bar, textvariable=self.anim, state="readonly", width=16)
        self.anim_cb.bind("<<ComboboxSelected>>", lambda _e: self.redraw())
        self.anim_cb.pack(side="left", padx=6)
        bar2 = tk.Frame(right, bg=BG)
        bar2.pack(fill="x", padx=4, pady=(0, 4))
        tk.Button(bar2, text=tr("m3d_reset"), command=self.reset).pack(side="right")
        tk.Button(bar2, text=tr("m3d_png"), command=self.save_png).pack(side="right", padx=4)
        tk.Button(bar2, text=tr("m3d_obj"), command=self.save_obj).pack(side="right", padx=4)
        self.info = tk.Label(bar2, text=tr("m3d_hint"), anchor="w", bg=BG, fg="#555")
        self.info.pack(side="left", fill="x", expand=True)

        c = self.canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_drag", None))
        c.bind("<Double-Button-1>", lambda _e: self.reset())
        c.bind("<MouseWheel>", self.on_wheel)
        c.bind("<Button-4>", lambda _e: self.zoom_by(1.1))
        c.bind("<Button-5>", lambda _e: self.zoom_by(1 / 1.1))
        c.bind("<Configure>", lambda _e: self.redraw())
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.fill()
        first = None
        if select is not None and 0 <= select < len(self.doc.rows):
            first = str(select)
        else:
            for i, sc in enumerate(self.doc.scenes):
                if sc is not None:
                    first = str(i)
                    break
        if first is not None and self.tree.exists(first):
            self.tree.selection_set(first)
            self.tree.see(first)
        else:
            self.show_msg(tr("m3d_none"))
        self.loop()

    # ------------------------------------------------------------ lista
    def fill(self):
        q = self.q.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        name_i = self.doc.columns.index("Name") if "Name" in self.doc.columns else None
        hide = bool(name_i is not None and self.hide_q.get())
        cf = getattr(self, "colfilter", None)
        conds = cf.active() if cf is not None else []
        for i, row in enumerate(self.doc.rows):
            if self.extra_cols:
                us = self.users.get(i, [])
                row = list(row) + [classes_text(us), items_text(us)]
            if q and not any(q in str(v).lower() for v in row):
                continue
            if conds and not cf.match(row, conds):
                continue
            if hide and str(row[name_i]).strip().startswith("?"):
                continue
            tags = () if self.doc.scenes[i] is not None else ("off",)
            self.tree.insert("", "end", iid=str(i), values=row, tags=tags)
        self.tree.tag_configure("off", foreground="#999")
        lbl = getattr(self, "count_lbl", None)
        if lbl is not None:
            from ..i18n import current as cur_lang
            sep = "," if cur_lang() == "en" else "."

            def num(n):
                return "{:,}".format(n).replace(",", sep)
            shown, total = len(self.tree.get_children()), len(self.doc.rows)
            lbl.config(text=tr("sd_count", num(shown), num(total)) if shown != total else
                       tr("sd_count_all", num(total)))

    def on_select(self, _e=None):
        sel = self.tree.selection()
        if not sel:
            return
        if self.rec_info is not None:
            us = self.users.get(int(sel[0]), [])
            self.rec_info.config(text=tr("itu_rec", int(sel[0]), classes_text(us) or "—",
                                         items_text(us, 12) or tr("itu_unused")))
        i = int(sel[0])
        sc = self.doc.scenes[i]
        self.scene = sc
        anims = self.doc.animations.get(i) or []
        self.anim_paths = dict(anims)
        if anims:
            self.anim_cb.config(values=[tr("m3d_rest")] + [a for a, _ in anims], state="readonly")
            self.anim.set(anims[0][0] if getattr(self.doc, "auto_anim", False) else tr("m3d_rest"))
        else:
            self.anim_cb.config(values=[], state="disabled")
            self.anim.set("")
        self.t0 = time.time()
        if sc is None:
            self.show_msg(tr("m3d_norow"))
            return
        self.redraw()

    # ------------------------------------------------------------ dibujo
    def show_msg(self, text):
        self.canvas.itemconfig(self.img_id, image="")
        self.photo = None
        self.canvas.itemconfig(self.msg_id, text=text)

    def size(self):
        w = max(80, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())
        k = min(1.0, 640.0 / max(w, h))             # tope 640 px: es render por software
        return int(w * k), int(h * k)

    def elapsed(self):
        return (time.time() - self.t0) if self.playing.get() else self.paused_at

    def redraw(self):
        self._dirty = True

    def kick(self):
        self._dirty = True

    def render_now(self):
        sc = self.scene
        if sc is None:
            return
        w, h = self.size()
        a = self.anim.get()
        anim = self.anim_paths.get(a) if getattr(self, "anim_paths", None) and a != tr("m3d_rest") else None
        try:
            img, issues = self.renderer.render(sc, w, h, self.turn, self.tilt, self.zoom, self.elapsed(), anim,
                                               self.fx.get())
        except Exception as e:  # noqa
            self.show_msg("%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e))
            return
        self.photo = tk.PhotoImage(data=_ppm(img), format="PPM")
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if (w, h) != (cw, ch) and cw > 1:
            kx = max(1, round(cw / w))
            if kx > 1:
                self.photo = self.photo.zoom(kx)
        self.canvas.coords(self.img_id, max(1, cw) // 2, max(1, ch) // 2)
        self.canvas.itemconfig(self.img_id, image=self.photo)
        self.canvas.itemconfig(self.msg_id, text="\n".join(issues[:4]))
        txt = sc.info or ""
        if anim:
            txt = (txt + "  ·  " if txt else "") + a
        self.info.config(text=(txt + "    " if txt else "") + tr("m3d_hint"))

    def animated(self):
        sc = self.scene
        if sc is None:
            return False
        if self.spin.get():
            return True
        if not self.playing.get():
            return False
        a = self.anim.get()
        return bool(sc.eft or sc.mesh_3de is not None and len(sc.mesh_3de.keys) > 1
                    or any(len(l.vertices) > 1 for l in sc.layers)
                    or (a and a != tr("m3d_rest"))
                    or (sc.bone_effects and self.fx.get()))

    def loop(self):
        if not self.win.winfo_exists():
            return
        start = time.time()
        if self.spin.get():
            self.turn = (self.turn + 3) % 360
        if self._dirty or self.animated():
            self._dirty = False
            self.render_now()
        spent = (time.time() - start) * 1000
        self._job = self.win.after(max(15, int(66 - spent)), self.loop)

    # ------------------------------------------------------------ mouse y botones
    def on_press(self, e):
        self._drag = (e.x, e.y, self.turn, self.tilt)

    def on_drag(self, e):
        if not self._drag:
            return
        x0, y0, t0, p0 = self._drag
        self.turn = (t0 + (e.x - x0) * 0.6) % 360
        self.tilt = max(-80.0, min(80.0, p0 + (e.y - y0) * 0.4))
        self._dirty = True

    def zoom_by(self, k):
        self.zoom = max(0.2, min(8.0, self.zoom * k))
        self._dirty = True

    def on_wheel(self, e):
        self.zoom_by(1.1 if e.delta > 0 else 1 / 1.1)

    def reset(self):
        self.turn = self.tilt = 0.0
        self.zoom = 1.0
        self._dirty = True

    def toggle_play(self):
        if self.playing.get():
            self.paused_at = time.time() - self.t0
            self.playing.set(False)
            self.play_btn.config(text="▶ " + tr("m3d_play"))
        else:
            self.t0 = time.time() - self.paused_at
            self.playing.set(True)
            self.play_btn.config(text="⏸ " + tr("m3d_pause"))
        self._dirty = True

    def save_png(self):
        if self.scene is None:
            return
        p = filedialog.asksaveasfilename(parent=self.win, defaultextension=".png", filetypes=[("PNG", "*.png")],
                                         initialfile=self.path.rsplit("/", 1)[-1].rsplit(".", 1)[0] + ".png")
        if not p:
            return
        try:
            from ..imaging import _png_rgb
            w, h = self.size()
            a = self.anim.get()
            anim = self.anim_paths.get(a) if getattr(self, "anim_paths", None) and a != tr("m3d_rest") else None
            img, _ = self.renderer.render(self.scene, w * 2, h * 2, self.turn, self.tilt, self.zoom, self.elapsed(),
                                          anim, self.fx.get())
            raw = b"".join(b"\0" + img[y].tobytes() for y in range(img.shape[0]))
            with open(p, "wb") as fh:
                fh.write(_png_rgb(img.shape[1], img.shape[0], raw))
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), str(e), parent=self.win)

    def save_obj(self):
        """La pose que se ve -> .obj + .mtl + texturas .png (para Blender)."""
        if self.scene is None:
            return
        if getattr(self.scene, "eft", None):
            messagebox.showinfo(tr("m3d_title"), tr("m3d_obj_eft"), parent=self.win)
            return
        p = filedialog.asksaveasfilename(parent=self.win, defaultextension=".obj", filetypes=[("Wavefront OBJ", "*.obj")],
                                         initialfile=self.path.rsplit("/", 1)[-1].rsplit(".", 1)[0] + ".obj")
        if not p:
            return
        try:
            from ..model3d.objexport import export_obj
            a = self.anim.get()
            anim = self.anim_paths.get(a) if getattr(self, "anim_paths", None) and a != tr("m3d_rest") else None
            nv, nf = export_obj(self.renderer.surfaces(self.scene, anim, self.elapsed()), p,
                                self.path.rsplit("/", 1)[-1])
            messagebox.showinfo(tr("m3d_title"), tr("m3d_obj_done", p, nv, nf), parent=self.win)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s: %s" % (type(e).__name__, e), parent=self.win)

    # ------------------------------------------------------------ editar el .ITM (agregar / duplicar / quitar)
    def _itm_doc(self):
        from ..clientcheck import _load
        p, doc = _load(self.assets, self.path)
        if doc is None:
            raise ValueError(tr("mp_cant", self.path))
        return p, doc

    def _sel_index(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def itm_add(self):
        ItmRecordDialog(self, None)

    def itm_dup(self):
        i = self._sel_index()
        if i is not None:
            ItmRecordDialog(self, i, duplicate=True)

    def itm_edit(self):
        i = self._sel_index()
        if i is not None:
            ItmRecordDialog(self, i)

    def itm_del(self):
        i = self._sel_index()
        if i is None:
            return
        _p, doc = self._itm_doc()
        recs = doc.root["Records"]
        if i != len(recs) - 1:
            if not messagebox.askyesno(tr("m3d_title"), tr("it_del_mid", i, len(recs) - 1), parent=self.win):
                return
        elif not messagebox.askyesno(tr("m3d_title"), tr("it_del_ask", i), parent=self.win):
            return
        del recs[i]
        self.itm_save(doc, max(0, i - 1))

    def itm_import(self):
        from . import sdata_editor
        from .itmtools import import_rows
        app = sdata_editor.APP
        if app is None:
            return
        path, root = self.path, self.win.master

        def reopen(_text=None):
            try:
                ModelViewer._assets = {}
                ModelViewer(root, app.st["s"], path)
            except Exception as ex:  # noqa
                messagebox.showerror(tr("m3d_title"), str(ex))
        import_rows(app, path, self.win, after=reopen)

    def itm_weapon(self):
        import re
        from . import sdata_editor
        from .weaponmaker import WeaponMaker
        app = sdata_editor.APP
        m = re.search(r"(\d+)\.it[m2]$", self.path.lower())
        if app is None or not m:
            return
        WeaponMaker(app, int(m.group(1)), self._sel_index())

    def itm_save(self, doc, select, extra=()):
        """Guarda el .ITM / .MLT (y extra = [(entry, bytes)] de otros archivos) en el data.sah y vuelve a abrir el
        visor en la fila elegida."""
        from . import sdata_editor
        from .tools import _entry_of
        app = sdata_editor.APP
        if app is None or app.readonly(tr("m3d_title")):
            return
        e = _entry_of(app.st["s"], self.path.replace("/", "\\"))
        if e is None:
            messagebox.showerror(tr("m3d_title"), tr("mp_cant", self.path), parent=self.win)
            return
        data = doc.to_bytes()
        path, root = self.path, self.win.master

        def reopen(_text=None):
            try:
                ModelViewer._assets = {}
                ModelViewer(root, app.st["s"], path, select)
            except Exception as ex:  # noqa
                messagebox.showerror(tr("m3d_title"), str(ex))
        self.close()
        sdata_editor.save_many_into_sah(app, [(e, data)] + list(extra), tr("m3d_title"), after=reopen)

    def close(self):
        if self._job:
            try:
                self.win.after_cancel(self._job)
            except tk.TclError:
                pass
        self.win.destroy()


def can_view_3d(rec):
    """rec de la lista principal -> True si tiene visor 3D."""
    from ..model3d import MODEL_EXT
    if rec is None or rec.get("type") != 2:
        return False
    n = rec["name"].lower()
    return any(n.endswith(x.encode()) for x in MODEL_EXT)


# ------------------------------------------------------------------ tipos de .ITM (segun el Item.SData)
ITM_KINDS = {1: "itk_sword1", 2: "itk_sword2", 3: "itk_axe1", 4: "itk_axe2", 5: "itk_dual", 6: "itk_spear",
             7: "itk_mace", 8: "itk_hammer", 9: "itk_blade", 10: "itk_dagger", 11: "itk_javelin", 12: "itk_staff",
             13: "itk_bow", 14: "itk_crossbow", 15: "itk_claw", 19: "itk_shield_l", 34: "itk_shield_d"}


_ITEMS = {}      # id(sah) -> (sah, [filas de Item.SData con modelo de arma / escudo])


def _weapon_items(sah):
    hit = _ITEMS.get(id(sah))
    if hit and hit[0] is sah:
        return hit[1]
    rows = []
    try:
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from ..sdata import views
        from .tools import _entry_of
        e = _entry_of(sah, "Item\\Item.SData")
        if e is not None:
            doc = SDataDoc("Item.SData", read_entry(sah, e, 1 << 30))
            rows = [r for _m, r in doc.tables[0].rows
                    if r.get("ItemType", 0) in views.WEAPON_TYPES or r.get("ItemType", 0) in views.ARMOR_TYPES]
    except Exception:  # noqa - sin Item.SData se muestra sin esta ayuda
        from .. import errlog
        errlog.exception("Item.SData para la ayuda de .ITM")
        rows = []
    _ITEMS.clear()
    _ITEMS[id(sah)] = (sah, rows)
    return rows


def itm_users(sah, assets, real):
    """{registro: [filas de Item.SData]} de los items que usan este .ITM (mismo calculo que Ver 3D). None si no hay
    data.sah o Item.SData."""
    if sah is None:
        return None
    from ..sdata import views
    rows = _weapon_items(sah)
    if not rows:
        return None
    out = {}
    low = str(real).lower()
    cache = {}
    mlt = low.endswith(".mlt")
    for r in rows:
        t = r.get("ItemType", 0)
        if mlt != (t in views.ARMOR_TYPES):
            continue
        # las armaduras van a un .MLT por raza y sexo segun faccion y clases
        key = (t, r.get("Country", 6)) + tuple(r.get(f, 0) for f in views.CLASS_FIELDS) if mlt else t
        if key not in cache:
            probe = dict(r) if mlt else {"ItemType": t, "Model": 0}
            cache[key] = [p.lower() for _l, p, _m in views.item_3d_targets(probe, assets)]
        if low in cache[key]:
            out.setdefault(r.get("Model", 0), []).append(r)
    return out


def mlt_siblings(assets, path):
    """Los otros .MLT de la misma parte (huwf_upper -> humf_upper, elwm_upper, demr_upper...): el numero de
    Model de una armadura es el mismo registro en todos, asi que conviene que tengan la misma cantidad."""
    import re
    low = path.replace("\\", "/").lower()
    m = re.match(r"(.*?/)?[^/]+?(_[a-z0-9]+\.mlt)$", low)
    if not m or not low.startswith("character/"):
        return []
    suffix = m.group(2)
    out = []
    for k, (real, _e) in assets.by_path.items():
        if k.endswith(suffix) and k.startswith("character/") and k != low and k.rsplit("/", 1)[-1].count("_") == 1:
            out.append(real)
    return sorted(out)


def pad_mlt(doc, upto, copy_from=None):
    """Agrega registros al .MLT hasta tener upto+1 (copias del registro copy_from o del ultimo).
    Devuelve cuantos agrego."""
    import copy
    recs = doc.root["Records"]
    n = 0
    while len(recs) <= upto and recs:
        src = recs[copy_from] if copy_from is not None and 0 <= copy_from < len(recs) else recs[-1]
        recs.append(copy.deepcopy(src))
        n += 1
    return n


def classes_text(rows):
    """'Light: Luchador, Defensor · Fury: Guerrero' de las filas (segun la faccion de cada item)."""
    from ..sdata import views
    light, dark = set(), set()
    for r in rows:
        c = r.get("Country", 6)
        on = {i for i, f in enumerate(views.CLASS_FIELDS) if r.get(f)}
        if c in (0, 1, 2, 6):
            light |= on
        if c in (3, 4, 5, 6):
            dark |= on
    parts = []
    if light:
        parts.append("Light: " + ", ".join(tr(views.CLASS_KEYS["light"][i]) for i in sorted(light)))
    if dark:
        parts.append("Fury: " + ", ".join(tr(views.CLASS_KEYS["dark"][i]) for i in sorted(dark)))
    return " · ".join(parts)


def items_text(rows, most=3):
    from ..sdata.schema import show
    names = []
    for r in rows:
        n = show(r.get("Name")).strip()
        if n and not n.startswith("?") and n not in names:
            names.append(n)
    if not names:
        return ""
    return ", ".join(names[:most]) + (" (+%d)" % (len(names) - most) if len(names) > most else "")


def users_summary(users):
    rows = [r for rs in users.values() for r in rs]
    if not rows:
        return tr("itu_none")
    types = sorted({r.get("ItemType", 0) for r in rows})
    return tr("itu_summary", len(rows), ", ".join(str(x) for x in types), classes_text(rows))


def itm_kind(path):
    """'Item/09.ITM' -> 'Hoja corta (daga invertida) · Ranger, Asesino' o ''."""
    import re
    m = re.search(r"(\d+)\.it[m2]$", str(path).lower())
    if not m or int(m.group(1)) not in ITM_KINDS:
        return ""
    return tr(ITM_KINDS[int(m.group(1))])


class ItmRecordDialog:
    """Fila de un .ITM: malla, textura, brillo (AlphaBlending). Nueva fila = un numero de Model nuevo."""

    def __init__(self, viewer, index, duplicate=False):
        self.v = viewer
        self.p, self.doc = viewer._itm_doc()
        recs = self.doc.root["Records"]
        self.index, self.dup = index, duplicate
        base = recs[index] if index is not None else (recs[-1] if recs else None)
        meshes = [m["Name"].text for m in self.doc.root["Meshes"]]
        texs = [x["Name"].text for x in self.doc.root["Textures"]]
        d = self.d = tk.Toplevel(viewer.win)
        self.mlt = self.p.lower().endswith(".mlt")
        d.title(tr("ml_title" if self.mlt else "it_title"))
        d.transient(viewer.win)
        new = index is None or duplicate
        n = len(recs) if new else index
        tk.Label(d, text=tr("it_head_new" if new else "it_head", n, self.p), font=("Segoe UI", 10, "bold"),
                 anchor="w", justify="left", wraplength=480).grid(row=0, column=0, columnspan=2, sticky="w",
                                                                    padx=10, pady=(10, 6))
        self.mesh = tk.StringVar(value=meshes[base["MeshIndex"]] if base and 0 <= base["MeshIndex"] < len(meshes)
                                 else "")
        self.tex = tk.StringVar(value=texs[base["TextureIndex"]] if base and 0 <= base["TextureIndex"] < len(texs)
                                else "")
        self.glow = tk.StringVar(value=str(base["AlphaBlending"]) if base else "-1")
        for r, (lab, var, vals) in enumerate(((tr("ml_mesh" if self.mlt else "it_mesh"), self.mesh, meshes),
                                              (tr("it_tex"), self.tex, texs)), 1):
            tk.Label(d, text=lab).grid(row=r, column=0, sticky="w", padx=10, pady=3)
            ttk.Combobox(d, textvariable=var, values=vals, width=36).grid(row=r, column=1, padx=10, pady=3)
        if self.mlt:
            if self.glow.get() not in ("0", "1"):
                self.glow.set("0")
            tk.Label(d, text=tr("ml_alpha")).grid(row=3, column=0, sticky="w", padx=10, pady=3)
            ttk.Combobox(d, textvariable=self.glow, values=["0", "1"], width=8).grid(
                row=3, column=1, sticky="w", padx=10, pady=3)
        else:
            tk.Label(d, text=tr("it_glow")).grid(row=3, column=0, sticky="w", padx=10, pady=3)
            ttk.Combobox(d, textvariable=self.glow, values=["-1", "0", "1", "2", "3"], width=8).grid(
                row=3, column=1, sticky="w", padx=10, pady=3)
        self.warn = tk.Label(d, text="", fg="#b05a00", justify="left", wraplength=480, anchor="w")
        self.warn.grid(row=4, column=0, columnspan=2, sticky="w", padx=10)
        for var in (self.mesh, self.tex):
            var.trace_add("write", lambda *_: self._check_files())
        tk.Label(d, text=tr("ml_hint" if self.mlt else "it_hint"), fg="#555", justify="left", wraplength=480).grid(
            row=5, column=0, columnspan=2, sticky="w", padx=10, pady=(6, 4))
        self.sibs = []
        self.fill_sibs = tk.BooleanVar(value=True)
        if self.mlt and new:
            self.sibs = mlt_siblings(viewer.assets, self.p)
            if self.sibs:
                short = [s.rsplit("/", 1)[-1] for s in self.sibs]
                tk.Checkbutton(d, text=tr("ml_sibs", len(self.sibs)), variable=self.fill_sibs,
                               wraplength=470, justify="left").grid(row=6, column=0, columnspan=2, sticky="w",
                                                                    padx=10)
                tk.Label(d, text=", ".join(short), fg="#777", wraplength=470, justify="left",
                         font=("Segoe UI", 8)).grid(row=7, column=0, columnspan=2, sticky="w", padx=28)
        self._check_files()
        bar = tk.Frame(d)
        bar.grid(row=8, column=0, columnspan=2, sticky="e", padx=10, pady=10)
        tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
        tk.Button(bar, text=tr("it_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(
            side="right", padx=6)

    @staticmethod
    def _index(lst, name, enc):
        from ..sdata.schema import Text
        low = name.strip().lower()
        for i, x in enumerate(lst):
            if x["Name"].text.lower() == low:
                return i
        t = Text(b"", enc)
        t.set(name.strip())
        lst.append({"Name": t})
        return len(lst) - 1

    def save(self):
        import copy
        mesh, tex = self.mesh.get().strip(), self.tex.get().strip()
        try:
            glow = int(self.glow.get())
        except ValueError:
            glow = None
        if not mesh or not tex or glow is None:
            messagebox.showerror(tr("it_title"), tr("it_bad"), parent=self.d)
            return
        root = self.doc.root
        enc = getattr(self.doc, "enc", "cp1252")
        mi = self._index(root["Meshes"], mesh, enc)
        ti = self._index(root["Textures"], tex, enc)
        recs = root["Records"]
        if self.index is None or self.dup:
            src = recs[self.index] if self.index is not None else (recs[-1] if recs else None)
            if src is None:
                messagebox.showerror(tr("it_title"), tr("it_bad"), parent=self.d)
                return
            rec = copy.deepcopy(src)
            recs.append(rec)
            sel = len(recs) - 1
        else:
            rec, sel = recs[self.index], self.index
        rec["MeshIndex"], rec["TextureIndex"], rec["AlphaBlending"] = mi, ti, glow
        extra, padded = [], 0
        if self.mlt and (self.index is None or self.dup) and self.sibs and self.fill_sibs.get():
            from ..clientcheck import _load
            from . import sdata_editor
            from .tools import _entry_of
            app = sdata_editor.APP
            for sp in self.sibs:
                _p2, d2 = _load(self.v.assets, sp)
                if d2 is None:
                    continue
                k = pad_mlt(d2, sel, self.index if self.dup else None)
                e2 = _entry_of(app.st["s"], sp.replace("/", "\\")) if app is not None else None
                if k and e2 is not None:
                    extra.append((e2, d2.to_bytes()))
                    padded += 1
        self.d.destroy()
        if padded:
            messagebox.showinfo(tr("ml_title"), tr("ml_padded", sel, padded), parent=self.v.win)
        self.v.itm_save(self.doc, sel, extra)

    def _check_files(self):
        """Avisa si la malla o la textura no estan en el data.sah (hay que agregarlas)."""
        miss = []
        for name in (self.mesh.get().strip(), self.tex.get().strip()):
            if name and not self.v.assets.find(name):
                miss.append(name)
        self.warn.config(text=tr("it_missing", ", ".join(miss)) if miss else "")
