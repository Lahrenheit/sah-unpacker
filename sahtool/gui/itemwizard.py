# -*- coding: utf-8 -*-
"""Asistente "Item nuevo" del editor de Item.SData.

Se parte de un item parecido (se copian todas sus estadisticas), se le pone nombre, descripcion, icono y modelo
mirando el icono y el modelo 3D, y se crea con el siguiente ItemTypeId libre de ese tipo. Despues se puede
afinar con "Editar fila" y generar el SQL para PS_GameDefs.dbo.Items con la fila elegida.
"""
import base64
import re
import tkinter as tk
from copy import deepcopy
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import set_value
from .iconpicker import same_sah


def _txt(v):
    return v.text if hasattr(v, "text") and hasattr(v, "raw") else ("" if v is None else str(v))


PLACEHOLDER = re.compile(r"^\s*$|^\?{2,}|bug\s*\d*\s*$", re.I)


def is_placeholder(row):
    """Lugares sin usar del Item.SData (cada tipo tiene 255): nombre vacio, '???253', "It's Bug255"..."""
    return bool(PLACEHOLDER.search(_txt(row.get("Name"))))


class ItemWizard:
    def __init__(self, ed):
        self.ed = ed
        self.items = ed.doc.tables[0]
        w = self.w = tk.Toplevel(ed.w)
        w.title(tr("iw_title"))
        w.transient(ed.w)
        w.geometry("860x600")
        tk.Label(w, text=tr("iw_hint"), justify="left", wraplength=820, fg="#555", anchor="w").pack(
            fill="x", padx=10, pady=(10, 4))

        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10)
        left = tk.LabelFrame(body, text=tr("iw_base"), padx=6, pady=4)
        left.pack(side="left", fill="both", expand=True)
        r = tk.Frame(left)
        r.pack(fill="x")
        tk.Label(r, text=tr("search")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(r, textvariable=self.q).pack(side="left", fill="x", expand=True, padx=4)
        cols = ("type", "id", "name")
        self.tv = ttk.Treeview(left, columns=cols, show="headings", height=16, selectmode="browse")
        for c, txt, wd in (("type", "Type", 50), ("id", "TypeID", 60), ("name", tr("tl_col_name"), 240)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        self.tv.pack(fill="both", expand=True, pady=4)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.pick())

        right = tk.LabelFrame(body, text=tr("iw_new"), padx=8, pady=4)
        right.pack(side="left", fill="both", padx=(8, 0))
        self.v = {k: tk.StringVar() for k in ("Name", "Description", "Icon", "Model", "MinLevel", "BuyPrice")}
        self.info = tk.Label(right, text="", anchor="w", justify="left", font=("Segoe UI", 9, "bold"))
        self.info.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        rows = (("Name", tr("iw_name"), 32), ("Description", tr("iw_desc"), 32), ("Icon", "Icon", 8),
                ("Model", "Model", 8), ("MinLevel", "MinLevel", 8), ("BuyPrice", "BuyPrice", 12))
        for i, (k, label, wd) in enumerate(rows, 1):
            tk.Label(right, text=label).grid(row=i, column=0, sticky="w", pady=2)
            e = tk.Entry(right, textvariable=self.v[k], width=wd)
            e.grid(row=i, column=1, sticky="w", pady=2)
        tk.Button(right, text="◀", width=2, command=lambda: self.step("Icon", -1)).grid(row=3, column=2, sticky="w")
        tk.Button(right, text="▶", width=2, command=lambda: self.step("Icon", 1)).grid(row=3, column=2, padx=(30, 0),
                                                                                         sticky="w")
        tk.Button(right, text=tr("btn_3d"), command=self.view_3d).grid(row=4, column=2, sticky="w")
        ib = tk.Frame(right)
        ib.grid(row=7, column=0, columnspan=3, sticky="w", pady=(6, 0))
        tk.Button(ib, text=tr("ip_choose"), command=self.choose_icon, font=("MS Sans Serif", 9, "bold")).pack(
            side="left")
        tk.Button(ib, text=tr("ip_import_btn"), command=lambda: self.choose_icon(import_now=True)).pack(
            side="left", padx=6)
        self.v["Icon"].trace_add("write", lambda *_: self.show_icon())
        self.icon_lbl = tk.Label(right, bg="#2b2b2b", width=72, height=72)
        self.icon_lbl.grid(row=8, column=0, columnspan=3, pady=10)
        self.icon_lbl.bind("<Button-1>", lambda _e: self.choose_icon())
        self.icon_img = None
        self.newid = tk.Label(right, text="", fg="#0a5", anchor="w", justify="left")
        self.newid.grid(row=9, column=0, columnspan=3, sticky="w")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("iw_create"), command=self.create, font=("MS Sans Serif", 9, "bold")).pack(side="left")
        self.and_sql = tk.BooleanVar(value=True)
        tk.Checkbutton(bar, text=tr("iw_and_sql"), variable=self.and_sql).pack(side="left", padx=10)
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.base = None
        self.fill()
        sel = ed.selected_rows()
        if sel:
            idx = [i for i, (m, r) in enumerate(self.items.rows) if r is sel[0][1]]
            if idx and self.tv.exists(str(idx[0])):
                self.tv.selection_set(str(idx[0]))
                self.tv.see(str(idx[0]))

    def fill(self):
        q = self.q.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        n = 0
        for i, (meta, it) in enumerate(self.items.rows):
            name = _txt(it.get("Name"))
            key = "%s %s %s" % (it.get("ItemType"), it.get("ItemTypeId"), name)
            if q and q not in key.lower():
                continue
            self.tv.insert("", "end", iid=str(i), values=(it.get("ItemType"), it.get("ItemTypeId"), name))
            n += 1
            if n >= 3000:
                break

    def free_slot(self, t):
        """("new", id) si hay un ItemTypeId sin usar; si no, ("reuse", fila) con el primer lugar sin usar."""
        same = [it for _m, it in self.items.rows if it.get("ItemType") == t]
        used = {it.get("ItemTypeId") for it in same}
        for n in range(1, 256):
            if n not in used:
                return "new", n
        for it in sorted(same, key=lambda r: r.get("ItemTypeId", 0)):
            if is_placeholder(it) and it is not (self.base[1] if self.base else None):
                return "reuse", it
        return None

    def pick(self):
        sel = self.tv.selection()
        if not sel:
            return
        if self.base is self.items.rows[int(sel[0])]:
            return
        self.base = self.items.rows[int(sel[0])]
        it = self.base[1]
        for k in self.v:
            self.v[k].set(_txt(it.get(k)) if k in ("Name", "Description") else str(it.get(k, 0)))
        self.v["Name"].set(_txt(it.get("Name")) + " (2)")
        t = it.get("ItemType", 0)
        slot = self.free_slot(t)
        self.info.config(text=tr("iw_from", _txt(it.get("Name")), t, it.get("ItemTypeId")))
        if slot is None:
            txt = tr("iw_full", t)
        elif slot[0] == "new":
            txt = tr("iw_newid", t, slot[1])
        else:
            txt = tr("iw_reuse", t, slot[1].get("ItemTypeId"), _txt(slot[1].get("Name")))
        self.newid.config(text=txt, fg="#0a5" if slot else "#c00")
        self.show_icon()

    def step(self, k, d):
        try:
            self.v[k].set(str(max(0, min(255, int(self.v[k].get() or 0) + d))))
        except ValueError:
            pass

    def show_icon(self):
        if self.base is None:
            return
        try:
            png = self.ed.icons.item(self.base[1].get("ItemType", 0), int(self.v["Icon"].get() or 0), 64)
        except (ValueError, AttributeError):
            png = None
        if png:
            self.icon_img = tk.PhotoImage(data=base64.b64encode(png))
            self.icon_lbl.config(image=self.icon_img, width=72, height=72)
        else:
            self.icon_img = None
            self.icon_lbl.config(image="", width=10, height=4)

    # ------------------------------------------------------------ elegir / importar icono
    def choose_icon(self, import_now=False):
        """Lista de todos los iconos del tipo (y dentro, importar uno nuevo desde una imagen)."""
        if self.base is None:
            messagebox.showinfo(tr("ip_title"), tr("iw_pick"), parent=self.w)
            return
        from .iconpicker import pick_icon
        try:
            cur = int(self.v["Icon"].get() or 0)
        except ValueError:
            cur = 0
        p = pick_icon(self.w, self.ed, self.base[1].get("ItemType", 0), cur,
                      lambda icon: self.v["Icon"].set(str(icon)))
        if p is not None and import_now and hasattr(p, "w"):
            p.w.after(100, p.open_image)

    def icon_from_image(self):
        """Pega una imagen (se achica a 32x32) en la primera celda libre de la hoja de iconos de ese tipo,
        guarda la hoja en el data.sah y pone ese numero de Icon."""
        from tkinter import filedialog
        from . import sdata_editor as SE
        app = getattr(SE, "APP", None)
        title = tr("iw_icon_img")
        if self.base is None:
            messagebox.showinfo(title, tr("iw_pick"), parent=self.w)
            return
        if app is None or not same_sah(self.ed.sah, app) or app.readonly(title):
            messagebox.showinfo(title, tr("iw_icon_nosah"), parent=self.w)
            return
        p = filedialog.askopenfilename(parent=self.w, title=title,
                                       filetypes=[(tr("tl_images"), "*.png *.tga *.bmp *.dds")])
        if not p:
            return
        try:
            entry, data, icon = make_icon(self.ed.sah, self.base[1].get("ItemType", 0), p, self.items.rows)
        except Exception as e:  # noqa
            messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        from .sdata_editor import save_many_into_sah
        save_many_into_sah(app, [(entry, data)], title)
        self.ed.icons.cache.clear()
        try:                                   # que el editor ya muestre la hoja nueva (el data.sah se recarga)
            from ..imaging import decode_dds
            from ..archive import disp
            nm = disp(entry.name).rsplit(".", 1)[0]
            w_, h_, rgba, _ = decode_dds(data, 1)
            self.ed.icons.cache[nm] = (w_, h_, rgba)
        except Exception:  # noqa
            pass
        self.v["Icon"].set(str(icon))
        messagebox.showinfo(title, tr("iw_icon_done", icon), parent=self.w)

    def _row(self):
        """Copia de la base con los valores del formulario (sin agregarla todavia)."""
        meta, base = self.base
        row = deepcopy(base)
        for k, var in self.v.items():
            if k not in row:
                continue
            typ = next((c[2] for c in self.items.cols if c[1] == (k,) or c[0] == k), None)
            if typ is None:
                typ = "str" if k in ("Name", "Description") else "u32"
            set_value(row, (k,), typ, var.get())
        return row

    def view_3d(self):
        if self.base is None:
            return
        try:
            self.ed.view_3d_row(self._row(), self.w)
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)

    def create(self):
        if self.base is None:
            messagebox.showinfo(self.w.title(), tr("iw_pick"), parent=self.w)
            return
        t = self.base[1].get("ItemType", 0)
        slot = self.free_slot(t)
        if slot is None:
            messagebox.showerror(self.w.title(), tr("iw_full", t), parent=self.w)
            return
        try:
            vals = self._row()
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        ed = self.ed
        snap = ed.snapshot()
        if slot[0] == "new":
            idx = self.items.rows.index(self.base)
            new = ed.doc.duplicate(self.items, idx)
            nid = slot[1]
        else:
            new = slot[1]
            nid = new.get("ItemTypeId")
        new.clear()
        new.update(vals)
        new["ItemTypeId"] = nid
        ed.doc.rebuild_tables()
        ed.push_doc(snap)
        ed.modified.add(id(new))
        ed.changed_ever.add(id(new))
        ed.nb.select(0)
        ed.search.set("")
        ed.fill_all()
        ed.update_status()
        for n, (m, r) in enumerate(ed.doc.tables[0].rows):
            if r is new and ed.trees[0].exists(str(n)):
                ed.trees[0].selection_set(str(n))
                ed.trees[0].see(str(n))
        self.w.destroy()
        messagebox.showinfo(tr("iw_title"), tr("iw_done", _txt(new.get("Name")), t, nid), parent=ed.w)
        if self.and_sql.get():
            from .sqldlg import SqlDialog
            d = SqlDialog(ed)
            d.which.set("selected")
            d.refresh()


def make_icon(sah, item_type, image_path, rows):
    """(entry de la hoja, bytes nuevos de la hoja, numero de Icon) con la imagen en la primera celda libre."""
    import numpy as np
    from ..imaging import read_entry
    from ..sdata.icons import ITEM_SHEETS, item_icon_base, CELL
    from ..texconv import to_rgba, png_to_texture, write_png
    base = item_icon_base(item_type)
    start = name = None
    for st, nm in ITEM_SHEETS:
        if st <= base + 1:
            start, name = st, nm
    folder = sah.folder_by_parts((b"", b"interface", b"icon"))
    entry = None
    if folder is not None:
        for ext in (b".dds", b".tga"):
            entry = folder.find_file(name.encode("latin-1") + ext)
            if entry is not None:
                break
    if entry is None:
        raise ValueError("interface\\icon\\%s.dds" % name)
    old = read_entry(sah, entry, 1 << 30)
    sheet = to_rgba(name, old).copy()
    h, w = sheet.shape[:2]
    cols, nrows = w // CELL, h // CELL
    used = {base + it.get("Icon", 0) - start for _m, it in rows if it.get("Icon")
            and item_icon_base(it.get("ItemType", 0)) == base}
    cell = None
    for c in range(cols * nrows):
        ident = start + c - base
        if c in used or not 1 <= ident <= 255:
            continue
        x, y = (c % cols) * CELL, (c // cols) * CELL
        px = sheet[y:y + CELL, x:x + CELL]
        if not px[..., 3].any() or not px[..., :3].any():
            cell = c
            break
    if cell is None:
        raise ValueError("no hay celdas libres en %s" % name)
    img = to_rgba(image_path, open(image_path, "rb").read())
    if img.shape[:2] != (CELL, CELL):                        # achicar / agrandar al tamano de la celda
        ys = (np.arange(CELL) * img.shape[0] / CELL).astype(int)
        xs = (np.arange(CELL) * img.shape[1] / CELL).astype(int)
        img = img[ys][:, xs]
    x, y = (cell % cols) * CELL, (cell // cols) * CELL
    sheet[y:y + CELL, x:x + CELL] = img
    data, _, _ = png_to_texture("sheet.png", write_png(sheet), old, name + ".dds")
    return entry, data, start + cell - base
