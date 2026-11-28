# -*- coding: utf-8 -*-
"""Editor de .SData (estilo shStudio): tablas editables, icono y detalle, buscador,
duplicar/borrar filas, exportar/importar CSV y guardar en el data.sah o en un archivo.

Doble clic en una celda = editarla (Enter guarda, Esc cancela). Las columnas en gris son de
solo lectura. Las filas cambiadas se marcan en amarillo.
"""
import os
import base64
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata import seed
from ..sdata.formats import SDataDoc
from ..sdata.schema import get, set_value, show
from ..sdata.icons import IconProvider
from ..sdata import sql as sqlgen
from ..sdata import convert
from ..sdata import views

ENCODINGS = ["cp1252", "cp949", "cp1251", "cp1250", "cp874", "gb2312", "big5", "utf-8", "latin-1"]
MOD_BG = "#fff3b0"


class SDataEditor:
    """name = nombre del archivo; raw = bytes; on_save(bytes) guarda en el data.sah (o None);
    sah = Sah abierto (para los iconos) o None."""

    def __init__(self, root, name, raw, on_save=None, sah=None, enc="cp1252"):
        self.root = root
        self.name, self.raw, self.on_save = name, raw, on_save
        self.sah = sah
        self.icons = IconProvider(sah)
        self.icon_img = None
        self.row_imgs = {}                 # iconos chicos de las filas (PhotoImage) por clave
        self.modified = set()
        self.changed_ever = set()          # filas cambiadas desde que se abrio (para el SQL)
        self.w = tk.Toplevel(root)
        self.w.title("%s - %s" % (tr("sd_title"), name))
        self.w.geometry("1280x720")
        self.w.minsize(900, 500)
        self.w.protocol("WM_DELETE_WINDOW", self.close)
        self.enc = tk.StringVar(value=enc)
        self.search = tk.StringVar()
        try:
            self.doc = SDataDoc(name, raw, enc)
        except KeyError:
            self.doc = None
            self._raw_mode()
            return
        except Exception as e:  # noqa
            self.doc = None
            self._raw_mode(str(e))
            return
        self._build()
        self.fill_all()

    # ------------------------------------------------------------ formatos sin soporte
    def _raw_mode(self, err=None):
        w = self.w
        w.geometry("620x260")
        try:
            plain, enc = seed.decode(self.raw)
        except Exception as e:  # noqa
            plain, enc = None, str(e)
        txt = tr("sd_unsupported", self.name) + ("\n\n" + err if err else "")
        if plain is not None:
            txt += "\n\n" + tr("sd_enc_state", tr("yes") if enc else tr("no"), len(plain))
        tk.Label(w, text=txt, justify="left", wraplength=580).pack(padx=16, pady=14, anchor="w")
        row = tk.Frame(w)
        row.pack(pady=6)
        if plain is not None:
            tk.Button(row, text=tr("sd_export_plain"), command=lambda: self._export_plain(plain)).pack(side="left", padx=4)
        tk.Button(row, text=tr("sd_import_plain"), command=self._import_plain).pack(side="left", padx=4)
        tk.Button(row, text=tr("dlg_cancel"), command=self.close).pack(side="left", padx=4)

    def _export_plain(self, plain):
        p = filedialog.asksaveasfilename(parent=self.w, initialfile=self.name.replace(".", "_descifrado."),
                                         title=tr("sd_export_plain"))
        if p:
            with open(p, "wb") as fh:
                fh.write(plain)
            messagebox.showinfo(tr("sd_title"), tr("sd_saved_to", p), parent=self.w)

    def _import_plain(self):
        p = filedialog.askopenfilename(parent=self.w, title=tr("sd_import_plain"))
        if not p:
            return
        with open(p, "rb") as fh:
            data = fh.read()
        if not seed.is_encrypted(data):
            data = seed.encode_like(self.raw, data)        # se cifra como el original
        self._save_bytes(data)

    # ------------------------------------------------------------ interfaz
    def _build(self):
        w = self.w
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=(8, 4))
        self.info = tk.Label(top, font=("Courier New", 10, "bold"), anchor="w")
        self.info.pack(side="left")
        tk.Label(top, text=tr("sd_encoding")).pack(side="left", padx=(16, 2))
        cb = ttk.Combobox(top, textvariable=self.enc, values=ENCODINGS, width=9, state="readonly")
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", self.change_encoding)
        tk.Label(top, text=tr("search")).pack(side="left", padx=(16, 2))
        e = tk.Entry(top, textvariable=self.search, width=28)
        e.pack(side="left")
        self.search.trace_add("write", lambda *_: self.fill_current())

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=(0, 4))
        B = lambda key, cmd: tk.Button(bar, text=tr(key), command=cmd, font=("MS Sans Serif", 9, "bold"))  # noqa
        self.b_save = B("sd_save_sah", self.save_sah)
        self.b_save.pack(side="left")
        if not self.on_save:
            self.b_save.config(state="disabled")
        B("sd_save_file", self.save_file).pack(side="left", padx=4)
        B("sd_export_csv", self.export_csv).pack(side="left", padx=(12, 0))
        B("sd_import_csv", self.import_csv).pack(side="left", padx=4)
        b_sql = B("sq_title", self.sql_dialog)
        b_sql.pack(side="left", padx=(12, 0))
        if not sqlgen.supported(self.doc.kind):
            b_sql.config(state="disabled")
        B("sd_dup", self.dup_row).pack(side="left", padx=(12, 0))
        B("sd_del", self.del_rows).pack(side="left", padx=4)
        if self.doc.kind in ("Item", "Monster", "NpcQuest"):
            B("btn_3d", self.view_3d).pack(side="left", padx=(12, 0))
        if self.doc.kind == "Cash":
            B("cp_edit", self.edit_product).pack(side="left", padx=(12, 0))
        if self.doc.kind == "NpcQuest":
            B("mq_edit", self.edit_merchant).pack(side="left", padx=(12, 0))
        B("sd_export_plain", lambda: self._export_plain(self.doc.plain)).pack(side="right")

        body = tk.PanedWindow(w, orient="horizontal", sashwidth=6)
        body.pack(fill="both", expand=True, padx=8)
        self.nb = ttk.Notebook(body)
        body.add(self.nb, stretch="always")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: (self.fill_current(), self.update_status()))
        det = tk.Frame(body, width=300)
        body.add(det, minsize=240)
        self.icon_lbl = tk.Label(det, bg="#2b2b2b", width=72, height=72)
        self.icon_lbl.pack(pady=(4, 6))
        self.det = tk.Text(det, wrap="word", height=30, font=("Segoe UI", 9), bg="#fbfbf6")
        self.det.pack(fill="both", expand=True)
        self.status = tk.Label(w, anchor="w")
        self.status.pack(fill="x", padx=8, pady=(2, 6))
        self.trees = []
        # pestanas: cada tabla completa y, como GX Studio, vistas por categoria (Item, Skill, Cash)
        self.tabs = [(i, None, t.title) for i, t in enumerate(self.doc.tables)]
        extra = views.pages(self.doc.kind)
        if extra:
            self.tabs = [(0, None, tr("sd_tab_all"))] + [(0, pred, title) for title, pred in extra]
        self.with_icons = self.doc.kind in ("Item", "Skill", "NpcSkill", "Cash") and self.sah is not None
        for ti, _pred, title in self.tabs:
            t = self.doc.tables[ti]
            f = tk.Frame(self.nb)
            self.nb.add(f, text=title)
            cols = ["c%d" % i for i in range(len(t.virt) + len(t.cols))]
            tv = ttk.Treeview(f, columns=cols, show="tree headings" if self.with_icons else "headings",
                              selectmode="extended")
            if self.with_icons:
                tv.column("#0", width=28, minwidth=28, stretch=False)
            labels = list(t.virt) + [c[0] for c in t.cols]
            for i, (c, lab) in enumerate(zip(cols, labels)):
                tv.heading(c, text=lab, anchor="w")
                wide = 200 if t.name_col and lab == t.name_col else (90 if len(lab) > 9 else 70)
                tv.column(c, width=wide, stretch=False, anchor="w")
            ys = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
            xs = ttk.Scrollbar(f, orient="horizontal", command=tv.xview)
            tv.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            xs.pack(side="bottom", fill="x")
            ys.pack(side="right", fill="y")
            tv.pack(side="left", fill="both", expand=True)
            tv.tag_configure("mod", background=MOD_BG)
            dbl = self.edit_cell
            if self.doc.kind == "Cash":
                dbl = self.edit_product
            elif self.doc.kind == "NpcQuest" and ti == 0:
                dbl = self.edit_merchant
            tv.bind("<Double-1>", dbl)
            tv.bind("<<TreeviewSelect>>", lambda e: self.show_detail())
            self.trees.append(tv)
        self.update_info()

    def update_info(self):
        d = self.doc
        self.info.config(text="%s   %s   %s" % (d.kind, d.ep_name, tr("sd_encrypted") if d.encrypted else tr("sd_plain")))

    def current(self):
        i = self.nb.index(self.nb.select()) if self.trees else 0
        return i, self.doc.tables[self.tabs[i][0]], self.trees[i]

    def selected_rows(self):
        """Filas elegidas en la pestana visible (de la tabla 0), para el SQL."""
        i, t, tv = self.current()
        if self.tabs[i][0] != 0:
            return []
        return [t.rows[int(s)] for s in tv.selection()]

    # ------------------------------------------------------------ llenar tablas
    def row_values(self, t, meta, row):
        kind = self.doc.kind
        out = [meta.get(v, "") for v in t.virt]
        for c in t.cols:
            v = show(get(row, c[1]))
            name = views.label(kind, c[0], v) if len(c[1]) == 1 else None
            out.append("%s · %s" % (v, name) if name else v)
        return out

    def row_icon(self, row):
        """Icono chico de la fila (o '' si no hay)."""
        k = self.doc.kind
        if k == "Item":
            key = ("item", row.get("ItemType", 0), row.get("Icon", 0))
        elif k in ("Skill", "NpcSkill"):
            key = ("skill", row.get("Icon", 0), None)
        elif k == "Cash":
            key = ("mall", row.get("Icon", 0), None)
        else:
            return ""
        if key in self.row_imgs:
            return self.row_imgs[key]
        img = ""
        ppm = self.icons.small_ppm(*key)
        if ppm:
            try:
                img = tk.PhotoImage(data=ppm, format="PPM")
            except tk.TclError:
                img = ""
        self.row_imgs[key] = img
        return img

    def fill(self, i):
        """Llena la tabla por partes (1500 filas cada vez): la ventana responde enseguida."""
        ti, pred, _title = self.tabs[i]
        t, tv = self.doc.tables[ti], self.trees[i]
        q = self.search.get().strip().lower()
        tv.delete(*tv.get_children())
        self._fill_token = getattr(self, "_fill_token", 0) + 1
        tok = self._fill_token
        rows = list(enumerate(t.rows))

        def chunk(start):
            if tok != self._fill_token or not tv.winfo_exists():
                return
            for n, (meta, row) in rows[start:start + 1500]:
                if pred is not None and not pred(row):
                    continue
                vals = self.row_values(t, meta, row)
                if q and not any(q in str(v).lower() for v in vals):
                    continue
                kw = dict(image=self.row_icon(row)) if self.with_icons else {}
                tv.insert("", "end", iid=str(n), values=vals, tags=("mod",) if id(row) in self.modified else (), **kw)
            if start + 1500 < len(rows):
                self.w.after(1, lambda: chunk(start + 1500))
            self.update_status()
        chunk(0)

    def fill_current(self):
        if self.doc and self.trees:
            self.fill(self.current()[0])
            self.update_status()

    def fill_all(self):
        """Llena la pestana visible; las otras se llenan al elegirlas."""
        self.fill_current()

    def update_status(self):
        if not self.trees:
            return
        _, t, tv = self.current()
        self.status.config(text=tr("sd_status", len(tv.get_children()), len(t.rows), len(self.modified)))

    # ------------------------------------------------------------ detalle (icono + datos)
    def show_detail(self):
        _, t, tv = self.current()
        sel = tv.selection()
        if not sel:
            return
        meta, row = t.rows[int(sel[0])]
        lines = []
        for lab, path, typ in t.cols:
            v = show(get(row, path))
            if v not in ("0", ""):
                lines.append("%s: %s" % (lab, v))
        self.det.config(state="normal")
        self.det.delete("1.0", "end")
        title = show(row.get(t.name_col)) if t.name_col and t.name_col in row else ""
        if title:
            self.det.insert("end", title + "\n", ("title",))
            self.det.tag_configure("title", font=("Segoe UI", 11, "bold"))
        if "Description" in row and show(row["Description"]):
            self.det.insert("end", show(row["Description"]) + "\n\n", ("desc",))
            self.det.tag_configure("desc", foreground="#555")
        self.det.insert("end", "\n".join(lines))
        self.det.config(state="disabled")
        self.icon_lbl.config(image="", text="")
        self.icon_img = None
        kind = self.doc.kind
        if kind == "Item" or kind in ("Skill", "NpcSkill"):
            args = (row.get("ItemType", 0), row.get("Icon", 0)) if kind == "Item" else (row.get("Icon", 0),)

            def work():
                try:
                    png = self.icons.item(*args) if kind == "Item" else self.icons.skill(*args)
                except Exception:  # noqa
                    png = None
                self.w.after(0, lambda: self._set_icon(png))
            threading.Thread(target=work, daemon=True).start()

    def _set_icon(self, png):
        if not png:
            return
        try:
            self.icon_img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
            self.icon_lbl.config(image=self.icon_img, width=72, height=72)
        except tk.TclError:
            pass

    # ------------------------------------------------------------ editar celdas
    def edit_cell(self, ev):
        _, t, tv = self.current()
        iid = tv.identify_row(ev.y)
        col = tv.identify_column(ev.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        if ci < len(t.virt):
            return                                   # columna de solo lectura
        lab, path, typ = t.cols[ci - len(t.virt)]
        meta, row = t.rows[int(iid)]
        x, y, wdt, hgt = tv.bbox(iid, col)
        ent = tk.Entry(tv, font=("Segoe UI", 9))
        ent.insert(0, show(get(row, path)))
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=max(wdt, 120 if typ == "str" else wdt), height=hgt)
        ent.focus_set()

        def commit(_e=None):
            try:
                set_value(row, path, typ, ent.get())
            except ValueError as e:
                messagebox.showerror(tr("sd_title"), "%s: %s" % (lab, e), parent=self.w)
                return
            ent.destroy()
            self.modified.add(id(row)); self.changed_ever.add(id(row))
            tv.item(iid, values=self.row_values(t, meta, row), tags=("mod",))
            self.update_status()
            self.show_detail()
        ent.bind("<Return>", commit)
        ent.bind("<KP_Enter>", commit)
        ent.bind("<Escape>", lambda e: ent.destroy())
        ent.bind("<FocusOut>", lambda e: ent.winfo_exists() and ent.destroy())

    # ------------------------------------------------------------ filas
    def dup_row(self):
        i, t, tv = self.current()
        sel = tv.selection()
        if not sel or not t.growable:
            messagebox.showinfo(tr("sd_title"), tr("sd_fixed_rows") if not t.growable else tr("sel_item"), parent=self.w)
            return
        try:
            new = self.doc.duplicate(t, int(sel[0]))
        except ValueError as e:
            messagebox.showinfo(tr("sd_title"), str(e), parent=self.w)
            return
        self.modified.add(id(new)); self.changed_ever.add(id(new))
        self.fill_all()
        t = self.doc.tables[self.tabs[i][0]]
        for n, (m, r) in enumerate(t.rows):
            if r is new and self.trees[i].exists(str(n)):
                self.trees[i].selection_set(str(n))
                self.trees[i].see(str(n))

    def del_rows(self):
        _, t, tv = self.current()
        sel = tv.selection()
        if not sel or not t.growable:
            messagebox.showinfo(tr("sd_title"), tr("sd_fixed_rows") if not t.growable else tr("sel_item"), parent=self.w)
            return
        if not messagebox.askyesno(tr("sd_title"), tr("sd_del_confirm", len(sel)), parent=self.w):
            return
        rows = [t.rows[int(s)] for s in sel]
        self.doc.delete(t, rows)
        self.modified.add("del")
        self.fill_all()

    # ------------------------------------------------------------ Cash: ventana de producto
    def edit_product(self, _e=None):
        from .cashdlg import ProductDialog
        i, t, tv = self.current()
        sel = tv.selection()
        if not sel:
            messagebox.showinfo(tr("sd_title"), tr("sel_item"), parent=self.w)
            return "break"
        iid = sel[0]
        meta, row = t.rows[int(iid)]

        def ok(r):
            self.modified.add(id(r))
            self.changed_ever.add(id(r))
            self.fill_current()
            if tv.exists(iid):
                tv.selection_set(iid)
                tv.see(iid)
            self.update_status()
        ProductDialog(self, row, ok)
        return "break"

    def edit_merchant(self, _e=None):
        from .merchantdlg import MerchantDialog
        i, t, tv = self.current()
        if self.tabs[i][0] != 0:
            messagebox.showinfo(tr("mq_title"), tr("mq_pick"), parent=self.w)
            return "break"
        sel = tv.selection()
        if not sel:
            messagebox.showinfo(tr("sd_title"), tr("sel_item"), parent=self.w)
            return "break"
        iid = sel[0]
        meta, row = t.rows[int(iid)]

        def ok(r):
            self.modified.add(id(r))
            self.changed_ever.add(id(r))
            self.fill_current()
            if tv.exists(iid):
                tv.selection_set(iid)
                tv.see(iid)
            self.update_status()
        MerchantDialog(self, row, ok)
        return "break"

    # ------------------------------------------------------------ 3D (Item / Monster)
    def view_3d(self):
        from .model3d_view import ModelViewer
        i, t, tv = self.current()
        sel = tv.selection()
        if not sel:
            messagebox.showinfo(tr("sd_title"), tr("sel_item"), parent=self.w)
            return
        if self.sah is None:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_nosah"), parent=self.w)
            return
        import importlib.util
        if importlib.util.find_spec("numpy") is None:
            messagebox.showerror(tr("m3d_title"), tr("m3d_numpy"), parent=self.w)
            return
        _meta, row = t.rows[int(sel[0])]
        assets = ModelViewer.assets_for(self.sah)
        targets = {"Item": views.item_3d_targets, "Monster": views.monster_3d_target,
                   "NpcQuest": views.npc_3d_target}[self.doc.kind](row, assets)
        if not targets:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=self.w)
            return

        def open_(target):
            _label, path, idx = target
            try:
                ModelViewer(self.w, self.sah, path, idx)
            except Exception as e:  # noqa
                messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e),
                                     parent=self.w)
        if len(targets) == 1:
            open_(targets[0])
            return
        menu = tk.Menu(self.w, tearoff=0)
        for tg in targets:
            menu.add_command(label=tg[0], command=lambda tg=tg: open_(tg))
        menu.tk_popup(self.w.winfo_pointerx(), self.w.winfo_pointery())

    # ------------------------------------------------------------ CSV
    def export_csv(self):
        i, t, _ = self.current()                  # las vistas por categoria exportan la tabla completa
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv",
                                         initialfile=convert.csv_name(self.doc, t), filetypes=[("CSV", "*.csv")])
        if not p:
            return
        convert.write_csv(p, t)
        messagebox.showinfo(tr("sd_title"), tr("sd_csv_out", len(t.rows), p), parent=self.w)

    def import_csv(self):
        i, t, _ = self.current()
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("CSV", "*.csv"), (tr("ft_all"), "*.*")])
        if not p:
            return

        def mark(row):
            self.modified.add(id(row))
            self.changed_ever.add(id(row))
        try:
            changed, errors = convert.apply_csv(self.doc, self.tabs[i][0], convert.read_csv(p), mark)
        except ValueError as e:
            messagebox.showerror(tr("sd_title"), str(e), parent=self.w)
            return
        self.fill_all()
        msg = tr("sd_csv_in", changed)
        if errors:
            msg += "\n\n" + "\n".join(errors[:12])
        messagebox.showinfo(tr("sd_title"), msg, parent=self.w)

    def sql_dialog(self):
        from .sqldlg import SqlDialog
        SqlDialog(self)

    # ------------------------------------------------------------ guardar
    def change_encoding(self, _e=None):
        if self.modified and not messagebox.askyesno(tr("sd_title"), tr("sd_enc_lose"), parent=self.w):
            self.enc.set(self.doc.enc)
            return
        self.doc = SDataDoc(self.name, self.raw, self.enc.get())
        self.modified.clear()
        self.fill_all()

    def _bytes(self):
        try:
            return self.doc.to_bytes()
        except Exception as e:  # noqa
            messagebox.showerror(tr("sd_title"), tr("upd_err", e), parent=self.w)
            return None

    def _save_bytes(self, data):
        if not self.on_save:
            return
        self.on_save(data)
        self.raw = data
        self.modified.clear()
        if self.doc:
            self.fill_all()

    def save_sah(self):
        data = self._bytes()
        if data is not None:
            self._save_bytes(data)

    def save_file(self):
        data = self._bytes()
        if data is None:
            return
        p = filedialog.asksaveasfilename(parent=self.w, initialfile=self.name, filetypes=[("SData", "*.SData")])
        if p:
            with open(p, "wb") as fh:
                fh.write(data)
            messagebox.showinfo(tr("sd_title"), tr("sd_saved_to", p), parent=self.w)

    def close(self):
        if self.modified and not messagebox.askyesno(tr("sd_title"), tr("sd_close_unsaved"), parent=self.w):
            return
        self.w.destroy()


def save_many_into_sah(app, items, title=None):
    """items = [(entry, bytes)]: los mete en el data.sah abierto (como Reemplazar), en segundo plano."""
    from ..ops import modify_sah
    tmps, adds = [], []
    for entry, data in items:
        fd, tmp = tempfile.mkstemp(prefix="sdata_", suffix=".SData")
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        tmps.append(tmp)
        adds.append(dict(kind="f", parts=entry.parent.parts(), name=entry.name, src=tmp))

    def done(text):
        for t in tmps:
            try:
                os.remove(t)
            except OSError:
                pass
        app.after_edit(title or tr("sd_title"))(text)
    app.run(modify_sah, app.st["sah"], (), adds, on_done=done)


def save_into_sah(app, entry, data):
    """Guarda data como nuevo contenido de entry dentro del data.sah abierto en app (en segundo plano)."""
    from ..ops import modify_sah
    fd, tmp = tempfile.mkstemp(prefix="sdata_", suffix=".SData")
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    adds = [dict(kind="f", parts=entry.parent.parts(), name=entry.name, src=tmp)]

    def done(text):
        try:
            os.remove(tmp)
        except OSError:
            pass
        app.after_edit(tr("sd_title"))(text)
    app.run(modify_sah, app.st["sah"], (), adds, on_done=done)
