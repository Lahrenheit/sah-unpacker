# -*- coding: utf-8 -*-
"""Elegir icono de un item (todos los iconos de su tipo, como shStudio) e importar uno nuevo desde una imagen:
se achica sin pixelar, se centra con margen y se pega sobre una base (transparente, marco generado o cualquier
icono de la lista: por ejemplo uno de fondo vacio). Se guarda en la hoja de interface\\icon\\ del data.sah."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import numpy as np

from ..i18n import tr
from ..iconmaker import IconSet, compose, frame, load_image, CELL
from ..texconv import write_png

ZOOM = 40            # tamano de cada icono en la grilla
PAD = 4
COLS = 16


def same_sah(sah, app):
    """El data.sah del editor es el abierto en la ventana principal (aunque se haya vuelto a leer al guardar)."""
    import os
    cur = app.st.get("s") if app is not None else None
    if sah is None or cur is None or app.st.get("patch"):
        return False
    if sah is cur:
        return True
    try:
        return os.path.normcase(os.path.abspath(sah.path)) == os.path.normcase(os.path.abspath(cur.path))
    except (AttributeError, TypeError):
        return False


def _txt(v):
    return v.text if hasattr(v, "text") and hasattr(v, "raw") else ("" if v is None else str(v))


def _photo(img, scale=1):
    if scale != 1:
        img = img.repeat(scale, axis=0).repeat(scale, axis=1)
    return tk.PhotoImage(data=base64.b64encode(write_png(img)).decode("ascii"))


def _checker(n):
    yy, xx = np.mgrid[0:n, 0:n]
    v = np.where(((yy // 4) + (xx // 4)) % 2 == 0, 70, 50).astype(np.uint8)
    return np.dstack([v, v, v, np.full((n, n), 255, np.uint8)])


def _over(img, bg):
    a = img[..., 3:4].astype(np.float64) / 255.0
    rgb = img[..., :3] * a + bg[..., :3] * (1 - a)
    return np.dstack([rgb.astype(np.uint8), np.full(img.shape[:2], 255, np.uint8)])


class IconPicker:
    """on_pick(icon) al elegir. editor = SDataEditor (para el data.sah y la cache de iconos)."""

    def __init__(self, parent, editor, item_type, current, on_pick):
        self.ed, self.item_type, self.on_pick = editor, item_type, on_pick
        try:
            self.set = IconSet(editor.sah, item_type, editor.doc.tables[0].rows)
        except Exception as e:  # noqa
            messagebox.showerror(tr("ip_title"), "%s: %s" % (type(e).__name__, e), parent=parent)
            return
        if not self.set.slots:
            messagebox.showinfo(tr("ip_title"), tr("ip_nosheet", item_type), parent=parent)
            return
        self.sel = current if current in self.set.slots else None
        self.base_icon = None
        self.src = None                    # imagen importada (RGBA)
        self.src_name = ""
        w = self.w = tk.Toplevel(parent)
        w.title(tr("ip_title") + " · %s %d" % ("ItemType", item_type))
        w.transient(parent)
        w.geometry("1140x660")
        right = tk.LabelFrame(w, text=tr("ip_import"), padx=8, pady=6)
        right.pack(side="right", fill="y", padx=(4, 8), pady=8)
        left = tk.Frame(w)
        left.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
        top = tk.Frame(left)
        top.pack(fill="x")
        self.only_free = tk.BooleanVar(value=False)
        self.free_cb = tk.Checkbutton(top, text=tr("ip_only_free"), variable=self.only_free, command=self.draw)
        self.free_cb.pack(side="left")
        # plantillas de iconos: una imagen con muchos iconos para elegir desde ahi
        self.tpl = None                    # iconmaker.Template abierta
        self.tsel = []                     # celdas elegidas de la plantilla
        self.view = tk.StringVar(value=tr("icp_v_game"))
        tk.Label(top, text=tr("icp_view")).pack(side="left", padx=(14, 2))
        self.view_cb = ttk.Combobox(top, textvariable=self.view, state="readonly", width=30,
                                    values=[tr("icp_v_game")])
        self.view_cb.pack(side="left")
        self.view_cb.bind("<<ComboboxSelected>>", lambda _e: self.set_view())
        tb = tk.Button(top, text=tr("icp_tpl_menu"))
        tb.config(command=lambda: self.tpl_menu(tb))
        tb.pack(side="left", padx=(8, 0))
        hb = tk.Button(top, text=tr("icp_sheet_menu"))
        hb.config(command=lambda: self.sheet_menu(hb))
        hb.pack(side="left", padx=(4, 0))
        self.legend = tk.Label(left, text=tr("ip_legend"), fg="#666", anchor="w", justify="left", wraplength=700)
        self.legend.pack(fill="x")
        cf = tk.Frame(left)
        cf.pack(fill="both", expand=True, pady=4)
        self.cv = tk.Canvas(cf, bg="#1e1e1e", highlightthickness=0, width=COLS * (ZOOM + PAD) + PAD)
        sb = ttk.Scrollbar(cf, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.cv.bind("<Button-1>", self.click)
        self.cv.bind("<Control-Button-1>", lambda e: self.click(e, add=True))
        self.cv.bind("<Shift-Button-1>", lambda e: self.click(e, add=True))
        self.cv.bind("<Double-1>", lambda e: (self.click(e), self.use()))
        self.cv.bind("<Button-3>", self.click_base)
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.cv.bind("<Button-4>", lambda e: self.cv.yview_scroll(-1, "units"))
        self.cv.bind("<Button-5>", lambda e: self.cv.yview_scroll(1, "units"))
        self.info = tk.Label(left, text="", anchor="w", justify="left", wraplength=700)
        self.info.pack(fill="x")
        bar = tk.Frame(left)
        bar.pack(fill="x", pady=(6, 0))
        tk.Button(bar, text=tr("ip_use"), font=("MS Sans Serif", 9, "bold"), command=self.use).pack(side="left")
        self.base_btn = tk.Button(bar, text=tr("ip_as_base"), command=self.set_base_selected)
        self.base_btn.pack(side="left", padx=6)
        self.add_btn = tk.Button(bar, text=tr("icp_add_sel"), command=self.add_selected)
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")

        # ---- importar
        tk.Button(right, text=tr("ip_open_img"), command=self.open_image).grid(row=0, column=0, columnspan=2,
                                                                               sticky="we")
        self.src_lbl = tk.Label(right, text=tr("ip_no_img"), fg="#666", wraplength=250, justify="left")
        self.src_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 8))
        tk.Label(right, text=tr("ip_base")).grid(row=2, column=0, sticky="w")
        self.bases = [("none", tr("ip_b_none")), ("dark", tr("ip_b_dark")), ("blue", tr("ip_b_blue")),
                      ("red", tr("ip_b_red")), ("green", tr("ip_b_green")), ("icon", tr("ip_b_icon"))]
        if self.set.blank is not None:                # el fondo vacio de la hoja (como los iconos del juego)
            self.bases.insert(0, ("blank", tr("ip_b_blank")))
        self.base_kind = tk.StringVar(value=self.bases[0][1] if self.set.blank is not None else self.bases[2][1])
        ttk.Combobox(right, textvariable=self.base_kind, values=[b[1] for b in self.bases], state="readonly",
                     width=24).grid(row=2, column=1, sticky="w")
        self.base_kind.trace_add("write", lambda *_: self.preview())
        self.base_lbl = tk.Label(right, text=tr("ip_base_hint"), fg="#666", wraplength=250, justify="left")
        self.base_lbl.grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 6))
        tk.Label(right, text=tr("ip_margin")).grid(row=4, column=0, sticky="w")
        self.margin = tk.IntVar(value=3)
        tk.Scale(right, from_=0, to=10, orient="horizontal", variable=self.margin, length=150,
                 command=lambda _v: self.preview()).grid(row=4, column=1, sticky="w")
        self.crop = tk.BooleanVar(value=True)
        tk.Checkbutton(right, text=tr("ip_crop"), variable=self.crop, command=self.preview).grid(
            row=5, column=0, columnspan=2, sticky="w")
        tk.Label(right, text=tr("ip_preview")).grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 2))
        pv = tk.Frame(right)
        pv.grid(row=7, column=0, columnspan=2, sticky="w")
        self.pv_big = tk.Label(pv, bg="#2b2b2b", width=16, height=8)
        self.pv_big.pack(side="left")
        self.pv_real = tk.Label(pv, bg="#2b2b2b", width=4, height=2)
        self.pv_real.pack(side="left", padx=8, anchor="s")
        self.target_lbl = tk.Label(right, text="", fg="#1a5e9a", wraplength=250, justify="left")
        self.target_lbl.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 2))
        tk.Button(right, text=tr("ip_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).grid(
            row=9, column=0, columnspan=2, sticky="we", pady=(4, 0))
        self.draw()
        self.preview()
        w.bind("<Escape>", lambda _e: w.destroy())

    # ------------------------------------------------------------ grilla
    def tpl_mode(self):
        return self.tpl is not None and self.view.get() != tr("icp_v_game")

    def visible(self):
        if self.tpl_mode():
            return [k for k, _px in self.tpl.cells]
        icons = self.set.icons()
        return [i for i in icons if self.set.free(i)] if self.only_free.get() else icons

    def _px(self, n):
        return self.tpl.all[n] if self.tpl_mode() else self.set.rgba(n)

    def draw(self):
        cv = self.cv
        cv.delete("all")
        self.cells = self.visible()
        n = len(self.cells)
        rows = (n + COLS - 1) // COLS
        size = ZOOM + PAD
        bg = _checker(ZOOM)
        big = np.zeros((rows * size + PAD, COLS * size + PAD, 4), np.uint8)
        big[..., :3] = 30
        big[..., 3] = 255
        k = ZOOM // CELL if ZOOM % CELL == 0 else None
        for n_, icon in enumerate(self.cells):
            px = self._px(icon)
            if k:
                px = px.repeat(k, 0).repeat(k, 1)
            else:
                idx = (np.arange(ZOOM) * CELL // ZOOM)
                px = px[idx][:, idx]
            x, y = PAD + (n_ % COLS) * size, PAD + (n_ // COLS) * size
            big[y:y + ZOOM, x:x + ZOOM] = _over(px, bg)
        self._big = tk.PhotoImage(data=base64.b64encode(write_png(big)).decode("ascii"))
        cv.create_image(0, 0, image=self._big, anchor="nw")
        tpl = self.tpl_mode()
        for n_, icon in enumerate(self.cells):
            x, y = PAD + (n_ % COLS) * size, PAD + (n_ // COLS) * size
            if tpl:
                if icon in self.tsel:
                    cv.create_rectangle(x - 2, y - 2, x + ZOOM + 1, y + ZOOM + 1, outline="#ff9a20", width=2)
                continue
            if self.set.free(icon):
                cv.create_rectangle(x, y, x + ZOOM - 1, y + ZOOM - 1, outline="#3a9a3a", dash=(2, 2))
            elif icon not in self.set.users:
                cv.create_rectangle(x, y, x + ZOOM - 1, y + ZOOM - 1, outline="#9a9a9a", dash=(1, 3))
            if icon == self.base_icon:
                cv.create_rectangle(x - 2, y - 2, x + ZOOM + 1, y + ZOOM + 1, outline="#c060ff", width=2)
            if icon == self.sel:
                cv.create_rectangle(x - 2, y - 2, x + ZOOM + 1, y + ZOOM + 1, outline="#ff9a20", width=2,
                                    tags=("sel",))
        cv.configure(scrollregion=(0, 0, COLS * size + PAD, rows * size + PAD))
        self.show_info()
        if tpl:
            return
        if self.sel in self.cells:
            n_ = self.cells.index(self.sel)
            frac = (n_ // COLS) * size / float(max(1, rows * size))
            cv.yview_moveto(max(0.0, frac - 0.2))

    def _at(self, e):
        size = ZOOM + PAD
        x, y = self.cv.canvasx(e.x) - PAD, self.cv.canvasy(e.y) - PAD
        if x < 0 or y < 0:
            return None
        c, r = int(x // size), int(y // size)
        if c >= COLS:
            return None
        n = r * COLS + c
        return self.cells[n] if n < len(self.cells) else None

    def click(self, e, add=False):
        icon = self._at(e)
        if icon is None:
            return
        if self.tpl_mode():
            if add:
                if icon in self.tsel:
                    self.tsel.remove(icon)
                else:
                    self.tsel.append(icon)
            else:
                self.tsel = [icon]
            if self.tsel:
                self._load_tpl_cell(self.tsel[-1])
            self.draw()
            self.preview()
            return
        self.sel = icon
        self.draw()
        self.preview()

    def _load_tpl_cell(self, k):
        """La celda de la plantilla pasa a ser la imagen a guardar, tal cual (sin base, margen ni recorte)."""
        self.src = self.tpl.all[k].copy()
        self.src_name = "%s #%d" % (self.tpl.name, k + 1)
        self.src_lbl.config(text=tr("icp_src_tpl", self.tpl.name, k + 1), fg="#222")
        self.base_kind.set(tr("ip_b_none"))
        self.margin.set(0)
        self.crop.set(False)

    def click_base(self, e):
        if self.tpl_mode():
            return
        icon = self._at(e)
        if icon is not None:
            self.sel = icon
            self.set_base_selected()

    def set_base_selected(self):
        if self.sel is None:
            return
        self.base_icon = self.sel
        self.base_kind.set(self.bases[-1][1])
        self.draw()
        self.preview()

    def show_info(self):
        if self.tpl_mode():
            self.info.config(text=tr("icp_tpl_info", self.tpl.name, len(self.tpl), self.tpl.cell, len(self.tsel),
                                     len([i for i in self.set.icons() if self.set.free(i)])))
            return
        if self.sel is None:
            self.info.config(text=tr("ip_pick_hint"))
            return
        users = self.set.users.get(self.sel, [])
        if users:
            names = ", ".join(sorted({_txt(u.get("Name")).strip() for u in users})[:8])
            more = len(users) - 8
            txt = tr("ip_used", self.sel, names + (" (+%d)" % more if more > 0 else ""))
        elif self.set.empty(self.sel):
            txt = tr("ip_free", self.sel)
        else:
            txt = tr("ip_unused", self.sel)
        self.info.config(text=txt)

    def use(self):
        if self.tpl_mode():
            if not self.tsel:
                messagebox.showinfo(tr("ip_title"), tr("icp_pick_tpl"), parent=self.w)
                return
            self._load_tpl_cell(self.tsel[-1])
            self.save()
            return
        if self.sel is None:
            return
        if self.set.free(self.sel) and not messagebox.askyesno(tr("ip_title"), tr("ip_use_empty", self.sel),
                                                                parent=self.w):
            return
        self.w.destroy()
        self.on_pick(self.sel)

    # ------------------------------------------------------------ importar
    def open_image(self):
        p = filedialog.askopenfilename(parent=self.w, title=tr("ip_open_img"),
                                       filetypes=[(tr("tl_images"), "*.png *.tga *.bmp *.dds *.jpg *.jpeg")])
        if not p:
            return
        try:
            self.src = load_image(p)
        except Exception as e:  # noqa
            messagebox.showerror(tr("ip_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        import os
        self.src_name = os.path.basename(p)
        self.src_lbl.config(text="%s  (%dx%d)" % (self.src_name, self.src.shape[1], self.src.shape[0]), fg="#222")
        self.preview()

    def _base(self):
        kind = dict((b[1], b[0]) for b in self.bases).get(self.base_kind.get(), "none")
        if kind == "none":
            return None, tr("ip_b_none")
        if kind == "blank":
            return self.set.blank.copy(), tr("ip_b_blank")
        if kind == "icon":
            if self.base_icon is None:
                return None, tr("ip_base_need")
            return self.set.rgba(self.base_icon).copy(), tr("ip_base_is", self.base_icon)
        return frame(kind), self.base_kind.get()

    def result(self):
        if self.src is None:
            return None
        base, _ = self._base()
        return compose(self.src, base, self.margin.get(), self.crop.get())

    def target(self):
        """Donde va el icono nuevo: el seleccionado si esta libre; si no, el primero libre."""
        if self.sel is not None and self.set.free(self.sel):
            return self.sel
        return self.set.first_free()

    def preview(self):
        if not hasattr(self, "pv_big"):
            return
        _b, base_txt = self._base()
        self.base_lbl.config(text=base_txt if self.base_kind.get() == self.bases[-1][1] else tr("ip_base_hint"))
        img = self.result()
        if img is None:
            self.pv_big.config(image="", width=16, height=8)
            self.pv_real.config(image="", width=4, height=2)
        else:
            shown = _over(img, _checker(CELL))
            self._pv1 = _photo(shown, 4)
            self._pv2 = _photo(shown, 1)
            self.pv_big.config(image=self._pv1, width=128, height=128)
            self.pv_real.config(image=self._pv2, width=32, height=32)
        t = self.target()
        self.target_lbl.config(text=tr("ip_target", t) if t else tr("ip_full"), fg="#1a5e9a" if t else "#b22")

    def save(self):
        from . import sdata_editor as SE
        app = getattr(SE, "APP", None)
        title = tr("ip_title")
        img = self.result()
        if img is None:
            messagebox.showinfo(title, tr("ip_need_img"), parent=self.w)
            return
        if app is None or not same_sah(self.ed.sah, app) or app.readonly(title):
            messagebox.showinfo(title, tr("iw_icon_nosah"), parent=self.w)
            return
        icon = self.target()
        if icon is None:
            messagebox.showerror(title, tr("ip_full"), parent=self.w)
            return
        self.set.put(icon, img)
        items = self.set.saved()
        SE.save_many_into_sah(app, items, title)
        # que el editor ya muestre las hojas nuevas
        try:
            from ..imaging import decode_dds, decode_tga
            from ..archive import disp
            self.ed.icons.cache.clear()
            for entry, data in items:
                nm = disp(entry.name).rsplit(".", 1)[0]
                dec = decode_dds if data[:4] == b"DDS " else decode_tga
                w_, h_, rgba, _ = dec(data, 1)
                self.ed.icons.cache[nm] = (w_, h_, rgba)
        except Exception:  # noqa
            pass
        self.w.destroy()
        messagebox.showinfo(title, tr("iw_icon_done", icon), parent=self.ed.w)
        self.on_pick(icon)


    # ------------------------------------------------------------ plantillas de iconos
    def set_view(self):
        tpl = self.tpl_mode()
        self.legend.config(text=tr("icp_legend") if tpl else tr("ip_legend"))
        self.free_cb.config(state="disabled" if tpl else "normal")
        self.base_btn.config(state="disabled" if tpl else "normal")
        if tpl:
            self.add_btn.pack(side="left", padx=6)
        else:
            self.add_btn.pack_forget()
        self.draw()
        self.preview()

    def tpl_menu(self, btn):
        from . import prefs
        m = tk.Menu(self.w, tearoff=0)
        m.add_command(label=tr("icp_tpl_open"), command=self.open_template)
        recent = [p for p in prefs.get("icon_templates", []) if isinstance(p, str)]
        if recent:
            m.add_separator()
            import os
            for p in recent[:10]:
                m.add_command(label=os.path.basename(p) + ("" if os.path.isfile(p) else "  (?)"),
                              command=lambda p=p: self.open_template(p))
            m.add_separator()
            m.add_command(label=tr("icp_tpl_forget"), command=lambda: prefs.put("icon_templates", []))
        if self.tpl is not None:
            m.add_separator()
            m.add_command(label=tr("icp_tpl_cell", self.tpl.cell), command=self.ask_cell)
        m.tk_popup(btn.winfo_rootx(), btn.winfo_rooty() + btn.winfo_height())

    def open_template(self, path=None, cell=None):
        import os
        from . import prefs
        from ..iconmaker import load_template
        if path is None:
            path = filedialog.askopenfilename(parent=self.w, title=tr("icp_tpl_open"),
                                              filetypes=[(tr("tl_images"), "*.png *.tga *.bmp *.dds *.jpg *.jpeg")])
            if not path:
                return
        try:
            tpl = load_template(path, cell)
        except Exception as e:  # noqa
            messagebox.showerror(tr("ip_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        if not len(tpl):
            messagebox.showinfo(tr("ip_title"), tr("icp_tpl_empty", os.path.basename(path), tpl.cell), parent=self.w)
            return
        self.tpl, self.tpl_path, self.tsel = tpl, path, []
        recent = [p for p in prefs.get("icon_templates", []) if isinstance(p, str) and p != path]
        prefs.put("icon_templates", [path] + recent[:9])
        label = tr("icp_v_tpl", tpl.name)
        self.view_cb.config(values=[tr("icp_v_game"), label])
        self.view.set(label)
        self.set_view()

    def ask_cell(self):
        from tkinter import simpledialog
        v = simpledialog.askinteger(tr("ip_title"), tr("icp_cell_ask", self.tpl.img.shape[1], self.tpl.img.shape[0]),
                                    parent=self.w, initialvalue=self.tpl.cell, minvalue=8, maxvalue=256)
        if v and v != self.tpl.cell:
            self.open_template(self.tpl_path, v)

    def add_selected(self):
        """Copia las celdas elegidas de la plantilla a lugares libres de la hoja del juego (sin elegir ninguna
        para el item)."""
        if not self.tsel:
            messagebox.showinfo(tr("ip_title"), tr("icp_pick_tpl"), parent=self.w)
            return
        free = [i for i in self.set.icons() if self.set.free(i)]
        if self.sel in free:                            # desde el libre elegido en la hoja
            free = free[free.index(self.sel):] + free[:free.index(self.sel)]
        if len(free) < len(self.tsel):
            if not free:
                messagebox.showerror(tr("ip_title"), tr("ip_full"), parent=self.w)
                return
            if not messagebox.askyesno(tr("ip_title"), tr("icp_not_all", len(self.tsel), len(free)), parent=self.w):
                return
        placed = []
        for k, icon in zip(self.tsel, free):
            self.set.put(icon, self.tpl.all[k].copy())
            placed.append(icon)
        if self._commit(tr("icp_added", len(placed), ", ".join(str(i) for i in placed))):
            self.tsel = []
            self.sel = placed[0]
            self.view.set(tr("icp_v_game"))
            self.set_view()

    def _commit(self, done_msg=None):
        """Mete en el data.sah las hojas cambiadas. False si no se pudo."""
        from . import sdata_editor as SE
        app = getattr(SE, "APP", None)
        title = tr("ip_title")
        if app is None or not same_sah(self.ed.sah, app) or app.readonly(title):
            messagebox.showinfo(title, tr("iw_icon_nosah"), parent=self.w)
            for sh in self.set.sheets.values():
                if sh is not None and sh.dirty:
                    sh.dirty = False
            return False
        items = self.set.saved()
        if not items:
            return True
        SE.save_many_into_sah(app, items, title)
        try:
            from ..imaging import decode_dds, decode_tga
            from ..archive import disp
            self.ed.icons.cache.clear()
            for entry, data in items:
                nm = disp(entry.name).rsplit(".", 1)[0]
                dec = decode_dds if data[:4] == b"DDS " else decode_tga
                w_, h_, rgba, _ = dec(data, 1)
                self.ed.icons.cache[nm] = (w_, h_, rgba)
        except Exception:  # noqa
            pass
        for sh in self.set.sheets.values():
            if sh is not None:
                sh.dirty = False
        if done_msg:
            messagebox.showinfo(title, done_msg, parent=self.w)
        return True

    # ------------------------------------------------------------ la hoja entera
    def _which_sheet(self, title):
        names = self.set.sheet_names()
        if len(names) == 1:
            return names[0][0]
        top = tk.Toplevel(self.w)
        top.title(title)
        top.transient(self.w)
        tk.Label(top, text=tr("icp_which_sheet"), anchor="w").pack(fill="x", padx=10, pady=(10, 4))
        labels = ["%s.dds  (Icon %d-%d)" % (nm, first, self.set.sheet_icons(nm)[-1]) for nm, first in names]
        v = tk.StringVar(value=labels[0])
        ttk.Combobox(top, textvariable=v, values=labels, state="readonly", width=36).pack(padx=10)
        res = {}
        bar = tk.Frame(top)
        bar.pack(fill="x", padx=10, pady=10)
        tk.Button(bar, text=tr("dlg_ok"), command=lambda: (res.setdefault("n", names[labels.index(v.get())][0]),
                                                          top.destroy())).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), command=top.destroy).pack(side="right", padx=6)
        top.grab_set()
        self.w.wait_window(top)
        return res.get("n")

    def sheet_menu(self, btn):
        m = tk.Menu(self.w, tearoff=0)
        m.add_command(label=tr("icp_sheet_export"), command=self.export_sheet)
        m.add_command(label=tr("icp_sheet_replace"), command=self.replace_sheet)
        if self.tpl is not None:
            m.add_command(label=tr("icp_sheet_from_tpl", self.tpl.name), command=lambda: self.replace_sheet(self.tpl))
        m.tk_popup(btn.winfo_rootx(), btn.winfo_rooty() + btn.winfo_height())

    def export_sheet(self):
        name = self._which_sheet(tr("icp_sheet_export"))
        if not name:
            return
        p = filedialog.asksaveasfilename(parent=self.w, title=tr("icp_sheet_export"), defaultextension=".png",
                                         initialfile=name + ".png", filetypes=[("PNG", "*.png")])
        if not p:
            return
        with open(p, "wb") as fh:
            fh.write(write_png(self.set.sheet(name).img))
        messagebox.showinfo(tr("ip_title"), tr("icp_sheet_saved", p), parent=self.w)

    def replace_sheet(self, tpl=None):
        """Cambia la hoja entera del juego por una imagen (por ejemplo la exportada y editada, o una plantilla)."""
        title = tr("icp_sheet_replace")
        name = self._which_sheet(title)
        if not name:
            return
        if tpl is None:
            p = filedialog.askopenfilename(parent=self.w, title=title,
                                           filetypes=[(tr("tl_images"), "*.png *.tga *.bmp *.dds *.jpg *.jpeg")])
            if not p:
                return
            try:
                img = load_image(p)
            except Exception as e:  # noqa
                messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=self.w)
                return
            from ..iconmaker import guess_cell
            sh = self.set.sheet(name)
            cell = CELL if img.shape[:2] == sh.img.shape[:2] else guess_cell(img)
        else:
            img, cell = tpl.img, tpl.cell
        used = sum(len(self.set.users.get(i, [])) for i in self.set.sheet_icons(name))
        if not messagebox.askyesno(title, tr("icp_sheet_confirm", name, used), parent=self.w):
            return
        try:
            n = self.set.replace_sheet(name, img, cell)
        except Exception as e:  # noqa
            messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        if not n:
            messagebox.showinfo(title, tr("icp_sheet_same"), parent=self.w)
            return
        if self._commit(tr("icp_sheet_done", name, n)):
            self.view.set(tr("icp_v_game"))
            self.set_view()


def pick_icon(parent, editor, item_type, current, on_pick):
    if getattr(editor, "sah", None) is None:
        messagebox.showinfo(tr("ip_title"), tr("iw_icon_nosah"), parent=parent)
        return None
    return IconPicker(parent, editor, item_type, current, on_pick)
