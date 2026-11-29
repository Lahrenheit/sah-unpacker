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
        cols = ["c%d" % i for i in range(len(self.doc.columns))]
        frame = tk.Frame(left)
        frame.pack(fill="both", expand=True, padx=4)
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        for c, title_ in zip(cols, self.doc.columns):
            self.tree.heading(c, text=title_)
            wide = title_ in ("Name", "Mesh", "Texture", "Effects")
            self.tree.column(c, width=170 if wide else 62, anchor="w" if wide else "e", stretch=wide)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.status = tk.Label(left, text="%s  ·  %s" % (self.doc.kind_label, real.replace("/", "\\")),
                               anchor="w", fg="#444")
        self.status.pack(fill="x", padx=4, pady=(2, 4))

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
        for i, row in enumerate(self.doc.rows):
            if q and not any(q in str(v).lower() for v in row):
                continue
            tags = () if self.doc.scenes[i] is not None else ("off",)
            self.tree.insert("", "end", iid=str(i), values=row, tags=tags)
        self.tree.tag_configure("off", foreground="#999")

    def on_select(self, _e=None):
        sel = self.tree.selection()
        if not sel:
            return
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
