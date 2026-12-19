# -*- coding: utf-8 -*-
"""Editor de .SData (estilo shStudio): tablas editables, icono y detalle, buscador,
duplicar/borrar filas, exportar/importar CSV y guardar en el data.sah o en un archivo.

Doble clic en una celda = editarla (Enter guarda, Esc cancela). Las columnas en gris son de
solo lectura. Las filas cambiadas se marcan en amarillo.
"""
import os
import base64
from copy import deepcopy
import pickle
import zlib
import tempfile
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr

APP = None                 # ventana principal (la pone App al abrir), para guardar hojas de iconos
from ..sdata import seed
from ..sdata.formats import SDataDoc
from ..sdata.schema import get, set_value, show, is_text
from ..sdata.icons import IconProvider
from ..sdata import sql as sqlgen
from ..sdata import convert
from ..sdata import views
from ..sdata import forms
from ..sdata import dbimport
from .tkqueue import ensure, post

ENCODINGS = ["cp1252", "cp949", "cp1251", "cp1250", "cp874", "gb2312", "big5", "utf-8", "latin-1"]
MOD_BG = "#fff3b0"


MODEL_TABLES = ("MON", "ITM", "MLT")


PAGE = 2000          # filas por pagina en la tabla (el resto con ◀ ▶)


class SDataEditor:
    """name = nombre del archivo; raw = bytes; on_save(bytes) guarda en el data.sah (o None);
    sah = Sah abierto (para los iconos) o None."""

    def __init__(self, root, name, raw, on_save=None, sah=None, enc="cp1252", origin="client", path=None,
                 dirty=False):
        """origin: "client" (dentro del data.sah: va cifrado) o "server" (PSM_Client: sin cifrar).
        Al guardar se respeta siempre el cifrado del archivo original: nunca se pasa de uno a otro.
        path: ruta del archivo en el data.sah (o en el disco), para Ver 3D de MON / ITM / MLT."""
        self.origin = origin
        self.path = path
        self.root = root
        self.name, self.raw, self.on_save = name, raw, on_save
        self.sah = sah
        self.icons = IconProvider(sah)
        self.icon_img = None
        self.row_imgs = {}                 # iconos chicos de las filas (PhotoImage) por clave
        self.modified = set()
        self.changed_ever = set()          # filas cambiadas desde que se abrio (para el SQL)
        self.undo_stack, self.redo_stack = [], []
        self.w = tk.Toplevel(root)
        self.w.help_topic = "sdata"
        self.w.title("%s - %s  [%s]" % (tr("sd_title"), name,
                                        tr("sd_origin_server") if origin == "server" else tr("sd_origin_client")))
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
        if dirty:                          # viene de Convertir episodio: hay que guardar
            self.modified.add("ep")
            self.update_status()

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
        self.search_entry = e
        self.search.trace_add("write", lambda *_: self.fill_current())
        from . import prefs
        self.hide_q = prefs.bool_var("hide_question_names", False, lambda: self.fill_current())
        tk.Checkbutton(top, text=tr("sd_hide_q"), variable=self.hide_q).pack(side="left", padx=(12, 0))
        # estado como shStudio: data.sah cargado y base conectada (avisa si falta)
        self.badge = tk.Label(top, text="", anchor="e", font=("Segoe UI", 9))
        self.badge.pack(side="right")
        self.badge.bind("<Button-1>", lambda _e: self.connect_db())
        self.w.after(50, self._badge_tick)
        from .colfilter import ColumnFilter
        self.colfilter = ColumnFilter(w, self.fill_current)
        self.colfilter.frame.pack(fill="x", padx=8, pady=(0, 4))

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=(0, 4))
        B = lambda key, cmd: tk.Button(bar, text=tr(key), command=cmd, font=("MS Sans Serif", 9, "bold"))  # noqa
        self.b_save = B("sd_save_server" if self.origin == "server" else "sd_save_sah", self.save_sah)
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
        self.b_undo = tk.Button(bar, text="↶", width=3, command=self.undo, font=("Segoe UI", 10, "bold"))
        self.b_undo.pack(side="left", padx=(12, 0))
        self.b_redo = tk.Button(bar, text="↷", width=3, command=self.redo, font=("Segoe UI", 10, "bold"))
        self.b_redo.pack(side="left", padx=2)
        _tip(self.b_undo, tr("sd_undo"))
        _tip(self.b_redo, tr("sd_redo"))
        for seq in ("<Control-z>", "<Control-Z>"):
            w.bind(seq, lambda e: self._key_undo(e, self.undo))
        for seq in ("<Control-y>", "<Control-Y>", "<Control-Shift-Z>"):
            w.bind(seq, lambda e: self._key_undo(e, self.redo))
        # teclas rapidas (Mas > Teclas rapidas)
        keys = (("s", self._key_save), ("f", self._key_find), ("d", lambda: self.dup_row()),
                ("b", lambda: self.bulk_edit()), ("t", lambda: self.tooltip_preview()),
                ("m", self.toggle_mark), ("e", lambda: self.edit_row()), ("g", self.goto_row),
                ("k", lambda: __import__("sahtool.gui.rownotes", fromlist=["x"]).edit(self)))
        for k, fn in keys:
            for seq in ("<Control-%s>" % k, "<Control-%s>" % k.upper()):
                w.bind(seq, lambda e, fn=fn: self._key_undo(e, fn) if fn not in (self._key_save, self._key_find)
                       else (fn(), "break")[1])
        w.bind("<F4>", lambda _e: self.next_mark(1))
        w.bind("<Shift-F4>", lambda _e: self.next_mark(-1))
        self._undo_buttons()
        B("sd_dup", self.dup_row).pack(side="left", padx=(12, 0))
        B("sd_del", self.del_rows).pack(side="left", padx=4)
        if self.doc.kind in ("Item", "Monster", "NpcQuest") or (self.doc.kind in MODEL_TABLES and self.path):
            B("btn_3d", self.view_3d).pack(side="left", padx=(12, 0))
        if self.doc.kind == "Skill" and self.sah is not None:
            B("se_btn", self.skill_effects).pack(side="left", padx=(12, 0))
        if self.doc.kind == "Cash":
            B("cp_edit", self.edit_product).pack(side="left", padx=(12, 0))
        if self.doc.kind == "NpcQuest":
            B("mq_edit", self.edit_merchant).pack(side="left", padx=(12, 0))
        if dbimport.supported(self.doc.kind) and self.origin != "server":
            B("di_btn", self.import_db).pack(side="left", padx=(12, 0))
        if self.doc.kind == "Item" and self.origin != "server":
            B("iw_btn", self.item_wizard).pack(side="left", padx=(12, 0))
        self.has_forms = any(forms.layout_for(self.doc.kind, t.title) for t in self.doc.tables)
        if self.has_forms:
            B("fm_edit", self.edit_row).pack(side="left", padx=(12, 0))
        mb = tk.Menubutton(bar, text=tr("sd_more"), relief="raised", font=("MS Sans Serif", 9, "bold"), padx=8)
        m = tk.Menu(mb, tearoff=0)
        m.add_command(label=tr("be_title") + "...   Ctrl+B", command=self.bulk_edit)
        if self.doc.kind == "NpcQuest":
            m.add_command(label=tr("qc_title") + "...", command=self.quest_chain)
            m.add_command(label=tr("qk_all") + "...", command=lambda: __import__(
                "sahtool.gui.questcheck", fromlist=["x"]).check_all_window(self))
            m.add_command(label=tr("qd_title") + "...", command=lambda: __import__(
                "sahtool.gui.questwizard", fromlist=["x"]).QuestWizard(self))
            m.add_command(label=tr("gt_title") + "...", command=self.edit_gates)
        if self.doc.kind == "Item":
            m.add_command(label=tr("tt_title") + "...   Ctrl+T", command=self.tooltip_preview)
            m.add_command(label=tr("ty_title") + "...", command=self.try_on)
            m.add_command(label=tr("bl_title") + "...", command=lambda: __import__(
                "sahtool.gui.balance", fromlist=["x"]).Balance(self))
            m.add_command(label=tr("il_title") + "...", command=lambda: __import__(
                "sahtool.gui.itemline", fromlist=["x"]).ItemLine(self))
            m.add_command(label=tr("cb_title") + "...", command=lambda: __import__(
                "sahtool.gui.classbalance", fromlist=["x"]).ClassBalance(self))
        if self.doc.kind in ("Skill", "NpcSkill"):
            m.add_command(label=tr("sk_d_scan") + "...", command=self.skill_desc_scan)
        if any(tb.growable for tb in self.doc.tables):
            m.add_separator()
            m.add_command(label=tr("rt_save") + "...", command=lambda: __import__(
                "sahtool.gui.rowtemplates", fromlist=["x"]).save_row(self))
            m.add_command(label=tr("rt_new") + "...", command=lambda: __import__(
                "sahtool.gui.rowtemplates", fromlist=["x"]).TemplatePicker(self))
            m.add_separator()
        m.add_command(label=tr("rn_edit") + "...   Ctrl+K", command=lambda: __import__(
            "sahtool.gui.rownotes", fromlist=["x"]).edit(self))
        m.add_command(label=tr("rn_list") + "...", command=lambda: __import__(
            "sahtool.gui.rownotes", fromlist=["x"]).list_all(self))
        m.add_command(label=tr("hv_title") + "...", command=self.history_dialog)
        m.add_command(label=tr("hk_title") + "...", command=self.hotkeys_help)
        m.add_separator()
        m.add_command(label=tr("sd_json_out"), command=self.export_json)
        m.add_command(label=tr("sd_json_in"), command=self.import_json)
        if self.doc.episodes():
            m.add_separator()
            m.add_command(label=tr("sd_ep_convert"), command=self.convert_episode)
        m.add_separator()
        m.add_command(label=tr("sd_export_plain"), command=lambda: self._export_plain(self.doc.plain))
        mb.config(menu=m)
        mb.pack(side="right")

        # barra de abajo (antes que la tabla, asi siempre queda a la vista): filas encontradas en negro + ayuda
        sbar = tk.Frame(w)
        sbar.pack(side="bottom", fill="x", padx=8, pady=(2, 6))
        self.count_lbl = tk.Label(sbar, anchor="w", fg="#000000", font=("Segoe UI", 9, "bold"))
        self.count_lbl.pack(side="left")
        self.page_nav = tk.Frame(sbar)
        tk.Button(self.page_nav, text="◀", width=3, command=lambda: self.page_step(-1)).pack(side="left")
        self.page_lbl = tk.Label(self.page_nav, text="", font=("Segoe UI", 9))
        self.page_lbl.pack(side="left", padx=4)
        tk.Button(self.page_nav, text="▶", width=3, command=lambda: self.page_step(1)).pack(side="left")
        self.status = tk.Label(sbar, anchor="w", fg="#555555")
        self.status.pack(side="left", fill="x", expand=True, padx=(12, 0))
        body = tk.PanedWindow(w, orient="horizontal", sashwidth=6)
        body.pack(fill="both", expand=True, padx=8)
        self.nb = ttk.Notebook(body)
        body.add(self.nb, stretch="always")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: (self.fill_current(), self.update_status()))
        self.tab_filters = {}                 # pestana -> filtro de clase / raza / parte / modo (clic derecho)
        if self.doc.kind == "Item":
            self.nb.bind("<Button-3>", self.tab_menu)
        det = tk.Frame(body, width=300)
        body.add(det, minsize=240)
        self.icon_lbl = tk.Label(det, bg="#2b2b2b", width=72, height=72)
        self.icon_lbl.pack(pady=(4, 6))
        self.det = tk.Text(det, wrap="word", height=30, font=("Segoe UI", 9), bg="#fbfbf6")
        self.det.pack(fill="both", expand=True)
        self.trees = []
        # pestanas: cada tabla completa y, como GX Studio, vistas por categoria (Item, Skill, Cash)
        self.tabs = [(i, None, t.title, None) for i, t in enumerate(self.doc.tables)]
        extra = views.pages(self.doc.kind)
        if extra:
            self.tabs = [(0, None, tr("sd_tab_all"), None)] + [(0, p[1], p[0], p[2] if len(p) > 2 else None)
                                                               for p in extra]
        self.with_icons = self.doc.kind in ("Item", "Skill", "NpcSkill", "Cash") and self.sah is not None
        for ti, _pred, title, _sort in self.tabs:
            t = self.doc.tables[ti]
            f = tk.Frame(self.nb)
            self.nb.add(f, text=title)
            cols = ["c%d" % i for i in range(len(t.virt) + len(t.cols))]
            tv = ttk.Treeview(f, columns=cols, show="tree headings" if self.with_icons else "headings",
                              selectmode="extended")
            if self.with_icons:
                tv.column("#0", width=28, minwidth=28, stretch=False)
            labels = list(t.virt) + [c[0] for c in t.cols]
            tab_no = len(self.trees)
            try:
                import tkinter.font as tkfont
                head_font = tkfont.nametofont("TkHeadingFont")
            except (tk.TclError, ImportError):
                head_font = None
            if head_font is None:
                class _F:
                    @staticmethod
                    def measure(s):
                        return 7 * len(s)
                head_font = _F()
            for i, (c, lab) in enumerate(zip(cols, labels)):
                tv.heading(c, text=lab, anchor="w", command=lambda tab_no=tab_no, i=i: self.sort_by(tab_no, i))
                wide = 200 if t.name_col and lab == t.name_col else (90 if len(lab) > 9 else 70)
                wide = max(wide, head_font.measure(lab + "  ▲") + 14)      # que el titulo y la flecha se lean
                tv.column(c, width=wide, stretch=False, anchor="w")
            ys = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
            xs = ttk.Scrollbar(f, orient="horizontal", command=tv.xview)
            tv.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            xs.pack(side="bottom", fill="x")
            ys.pack(side="right", fill="y")
            tv.pack(side="left", fill="both", expand=True)
            tv.tag_configure("mod", background=MOD_BG)
            tv.tag_configure("marked", foreground="#0b4fa8", font=("Segoe UI", 9, "bold"))
            tv.tag_configure("noted", foreground="#1d6b2f", font=("Segoe UI", 9, "italic"))
            # doble clic = ventana de edicion (como shStudio); Ctrl / Mayus + doble clic o F2 = editar la celda
            dbl = self.edit_cell
            if self.doc.kind == "Cash":
                dbl = self.edit_product
            elif self.doc.kind == "NpcQuest":
                dbl = self.edit_row
            elif forms.layout_for(self.doc.kind, t.title):
                dbl = self.edit_row
            tv.bind("<Double-1>", dbl)
            tv.bind("<Control-Double-1>", self.edit_cell)
            tv.bind("<Shift-Double-1>", self.edit_cell)
            tv.bind("<ButtonRelease-1>", lambda e, tv=tv: setattr(self, "_last_click", (tv, e.x, e.y)), add="+")
            tv.bind("<F2>", self._edit_cell_f2)
            if forms.layout_for(self.doc.kind, t.title):
                tv.bind("<Return>", self.edit_row)
            tv.bind("<<TreeviewSelect>>", lambda e: self.show_detail())
            self.trees.append(tv)
        self.update_info()

    def update_info(self):
        d = self.doc
        org = tr("sd_origin_server") if self.origin == "server" else tr("sd_origin_client")
        self.info.config(text="%s   %s   %s   %s" % (org, d.kind, d.ep_name,
                                                    tr("sd_encrypted") if d.encrypted else tr("sd_plain")))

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
        if not hasattr(self, "pages"):
            self.pages = {}
        ti, pred, _title, sort = self.tabs[i]
        t, tv = self.doc.tables[ti], self.trees[i]
        q = self.search.get().strip().lower()
        cf = getattr(self, "colfilter", None)
        if cf is not None:
            cf.set_columns(list(t.virt) + [c[0] for c in t.cols])
        conds = cf.active() if cf is not None else []
        flt = self.tab_filters.get(i) if hasattr(self, "tab_filters") else None
        hide_q = bool(getattr(self, "hide_q", None) and self.hide_q.get() and t.name_col)
        from .prefs import hidden_name
        tv.delete(*tv.get_children())
        self._fill_token = getattr(self, "_fill_token", 0) + 1
        tok = self._fill_token
        rows = list(enumerate(t.rows))
        marks = self._marks()
        from . import rownotes
        notes = rownotes.notes_map(self)
        from .. import errlog
        errlog.step("Llenar tabla %s / %s: %d filas, buscar=%r, filtros=%r, clase=%r, ocultar?=%s, iconos=%s",
                    self.doc.kind, _title, len(rows), q, conds, flt, hide_q, self.with_icons)
        user_sort = self.sort_state.get(i) if hasattr(self, "sort_state") else None
        if user_sort is not None:
            rows.sort(key=lambda nr: self._sort_key(t, user_sort[0], nr[1]), reverse=user_sort[1])
        elif sort is not None:
            rows.sort(key=lambda nr: sort(nr[1][1]))

        matched = []
        self.pages[i] = {"m": matched, "p": 0, "done": False}

        def chunk(start):
            """Filtra todas las filas por partes, pero en la tabla solo pone una pagina (PAGE filas): con tablas
            de decenas de miles de filas, Tk no tiene que crear todas (eso pesaba y podia cerrar el programa)."""
            if tok != self._fill_token or not tv.winfo_exists():
                return
            for n, (meta, row) in rows[start:start + 1500]:
                if pred is not None and not pred(row):
                    continue
                if flt and not views.item_filter_ok(row, flt):
                    continue
                if hide_q and t.name_col in row and hidden_name(show(row[t.name_col])):
                    continue
                vals = self.row_values(t, meta, row)
                note = notes.get(rownotes.key(self, t, meta, row, n)) if notes else None
                if q and not any(q in str(v).lower() for v in vals) and \
                        not (note and q in note.get("t", "").lower()):
                    continue
                if conds and not cf.match(vals, conds):
                    continue
                tags = ("mod",) if id(row) in self.modified else ()
                if (ti, n) in marks:
                    tags += ("marked",)
                if note:
                    tags += ("noted",)
                matched.append((n, vals, tags, row))
                if len(matched) <= PAGE:
                    self._insert_row(tv, n, vals, tags, row)
            if start + 1500 < len(rows):
                self.w.after(1, lambda: chunk(start + 1500))
            else:
                self.pages[i]["done"] = True
            self.update_status()
        chunk(0)

    def _insert_row(self, tv, n, vals, tags, row):
        kw = dict(image=self.row_icon(row)) if self.with_icons else {}
        tv.insert("", "end", iid=str(n), values=vals, tags=tags, **kw)

    def show_page(self, i, p):
        """Pone en la tabla la pagina p de las filas encontradas."""
        st = self.pages.get(i)
        if not st:
            return
        last = max(0, (len(st["m"]) - 1) // PAGE)
        p = max(0, min(p, last))
        st["p"] = p
        tv = self.trees[i]
        tv.delete(*tv.get_children())
        for n, vals, tags, row in st["m"][p * PAGE:(p + 1) * PAGE]:
            self._insert_row(tv, n, vals, tags, row)
        self.update_status()

    def page_step(self, d):
        i = self.current()[0]
        st = self.pages.get(i)
        if st:
            self.show_page(i, st["p"] + d)

    def reveal(self, i, n):
        """Si la fila n esta entre las encontradas pero en otra pagina, muestra esa pagina. True si quedo a la vista."""
        tv = self.trees[i]
        if tv.exists(str(n)):
            return True
        st = self.pages.get(i)
        if not st:
            return False
        for k, (m, _v, _t, _r) in enumerate(st["m"]):
            if m == n:
                self.show_page(i, k // PAGE)
                return tv.exists(str(n))
        return False

    def select_later(self, i, n, tries=0):
        """Elige la fila n de la pestana i cuando la tabla termino de llenarse (mostrando su pagina)."""
        st = getattr(self, "pages", {}).get(i)
        if (not st or not st["done"]) and tries < 60:
            self.w.after(150, lambda: self.select_later(i, n, tries + 1))
            return
        if self.reveal(i, n):
            tv = self.trees[i]
            self.nb.select(i)
            tv.selection_set(str(n))
            tv.see(str(n))

    def visible_ids(self, i=None):
        """Todas las filas encontradas (todas las paginas), como iid."""
        i = self.current()[0] if i is None else i
        st = self.pages.get(i)
        if not st:
            return list(self.trees[i].get_children())
        return [str(n) for n, _v, _t, _r in st["m"]]

    # ------------------------------------------------------------ ordenar por columna (clic en el encabezado)
    @staticmethod
    def _sort_key(t, col, meta_row):
        """Numeros como numeros (2 antes que 10) y textos sin importar mayusculas; los vacios al final."""
        meta, row = meta_row
        nv = len(t.virt)
        try:
            v = meta.get(t.virt[col], "") if col < nv else show(get(row, t.cols[col - nv][1]))
        except (KeyError, IndexError, TypeError):
            v = ""
        s = str(v).strip()
        if s == "":
            return (2, 0, "")
        try:
            return (0, float(s), "")
        except ValueError:
            return (1, 0, s.lower())

    def sort_by(self, tab_no, col):
        """1er clic: ascendente; 2do: descendente; 3ro: orden original. La flecha muestra cual."""
        if not hasattr(self, "sort_state"):
            self.sort_state = {}
        cur = self.sort_state.get(tab_no)
        if cur is None or cur[0] != col:
            new = (col, False)
        elif not cur[1]:
            new = (col, True)
        else:
            new = None
        tv = self.trees[tab_no]
        t = self.doc.tables[self.tabs[tab_no][0]]
        labels = list(t.virt) + [c[0] for c in t.cols]
        for k, lab in enumerate(labels):
            arrow = ""
            if new is not None and k == new[0]:
                arrow = "  ▼" if new[1] else "  ▲"
            tv.heading("c%d" % k, text=lab + arrow)
        if new is None:
            self.sort_state.pop(tab_no, None)
        else:
            self.sort_state[tab_no] = new
        sel = tv.selection()
        self.fill(tab_no)
        keep = [s for s in sel if tv.exists(s)]
        if keep:
            tv.selection_set(keep)
            tv.see(keep[0])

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
        i, t, tv = self.current()
        from ..i18n import current as cur_lang
        sep = "," if cur_lang() == "en" else "."
        st = getattr(self, "pages", {}).get(i)
        shown = len(st["m"]) if st else len(tv.get_children())
        total = self._tab_total(i, t)
        nav = getattr(self, "page_nav", None)
        if nav is not None:
            if st and len(st["m"]) > PAGE:
                a, b = st["p"] * PAGE + 1, min(len(st["m"]), (st["p"] + 1) * PAGE)
                self.page_lbl.config(text=tr("pg_rows", a, b, len(st["m"])) + ("" if st["done"] else " …"))
                if not nav.winfo_ismapped():
                    nav.pack(side="right")
            elif nav.winfo_ismapped():
                nav.pack_forget()

        def num(n):
            return "{:,}".format(n).replace(",", sep)
        count = tr("sd_count", num(shown), num(total)) if shown != total else tr("sd_count_all", num(total))
        if self.modified:
            count += "   ·   " + tr("sd_unsaved", len(self.modified))
        self.count_lbl.config(text=count)
        text = tr("sd_cell_hint")
        desc = self._filter_text(i)
        if desc:
            text += "   ·   " + tr("sf_active", desc)
        elif self.doc.kind == "Item":
            text += "   ·   " + tr("sf_hint")
        if forms.layout_for(self.doc.kind, t.title):
            text += "   ·   " + tr("sd_edit_hint")
        self.status.config(text=text)

    def _tab_total(self, i, t):
        """Filas de la pestana sin buscar ni filtrar (Light Gears = las de esa categoria, no todo el Item)."""
        flt = self.tabs[i][1] if i < len(self.tabs) else None
        cache = getattr(self, "_totals", None)
        key = (i, len(t.rows), id(self.doc))
        if cache and cache[0] == key:
            return cache[1]
        if flt is None:
            n = len(t.rows)
        else:
            n = 0
            for _meta, row in t.rows:
                try:
                    if flt(row):
                        n += 1
                except Exception:  # noqa
                    n += 1
        self._totals = (key, n)
        return n

    # ------------------------------------------------------------ filtros por clase (clic derecho en la pestana)
    def _scope(self, i):
        """('light' | 'dark' | None, es_armadura) de la pestana i."""
        return views.TAB_SCOPE.get(self.tabs[i][2], (None, False))

    def _class_names(self, fac):
        if fac:
            return [tr(k) for k in views.CLASS_KEYS[fac]]
        return ["%s / %s" % (tr(a), tr(b)) for a, b in zip(views.CLASS_KEYS["light"], views.CLASS_KEYS["dark"])]

    def _filter_text(self, i):
        f = self.tab_filters.get(i)
        if not f:
            return ""
        fac, _gear = self._scope(i)
        names = self._class_names(fac)
        parts = []
        if f.get("classes"):
            parts.append(", ".join(names[c] for c in sorted(f["classes"])) + (" (%s)" % tr("sf_only_short")
                                                                              if f.get("only") else ""))
        if f.get("races"):
            races = [tr(k) for fc in ("light", "dark") for k, v in views.RACES[fc] if v in f["races"]]
            parts.append(", ".join(races))
        if f.get("parts"):
            parts.append(", ".join(tr(k) for k, off in views.GEAR_PARTS if off in f["parts"]))
        if f.get("wkinds"):
            parts.append(", ".join(tr(k) for k, _t in views.WEAPON_KINDS if k in f["wkinds"]))
        if f.get("mode") is not None:
            parts.append(tr(views.MODES[f["mode"]]))
        return " · ".join(parts)

    def _set_filter(self, i, f):
        f = {k: v for k, v in f.items() if v not in (None, set(), False)}
        if not f.get("classes"):
            f.pop("only", None)
        if f:
            self.tab_filters[i] = f
        else:
            self.tab_filters.pop(i, None)
        base = self.tabs[i][2]
        self.nb.tab(i, text=base + ("  ▼" if i in self.tab_filters else ""))
        if self.nb.index(self.nb.select()) != i:
            self.nb.select(i)            # al cambiar de pestana se llena sola
        else:
            self.fill_current()

    def _weapon_kinds(self, i):
        """Tipos de arma que hay en la pestana i (solo en Light / Dark Weapons), en orden."""
        if not self.tabs[i][2].endswith("Weapons"):
            return []
        pred = self.tabs[i][1]
        have = {r.get("ItemType", 0) for _m, r in self.doc.tables[self.tabs[i][0]].rows if pred is None or pred(r)}
        return [k for k, types in views.WEAPON_KINDS if have & set(types)]

    def tab_menu(self, event):
        try:
            i = self.nb.index("@%d,%d" % (event.x, event.y))
        except tk.TclError:
            return
        fac, gear = self._scope(i)
        cur = dict(self.tab_filters.get(i) or {})
        m = tk.Menu(self.w, tearoff=0)

        def toggle(key, val):
            f = dict(self.tab_filters.get(i) or {})
            s = set(f.get(key) or ())
            s.symmetric_difference_update({val})
            f[key] = s
            self._set_filter(i, f)

        def setv(key, val):
            f = dict(self.tab_filters.get(i) or {})
            f[key] = val
            self._set_filter(i, f)

        def only_one(idx):
            f = dict(self.tab_filters.get(i) or {})
            f["classes"] = {idx}
            self._set_filter(i, f)

        title = tr("sf_classes_light") if fac == "light" else tr("sf_classes_dark") if fac == "dark" else \
            tr("sf_classes")
        m.add_command(label=title, state="disabled")
        self._menu_vars = []
        for idx, name in enumerate(self._class_names(fac)):
            v = tk.BooleanVar(value=idx in (cur.get("classes") or ()))
            self._menu_vars.append(v)
            m.add_checkbutton(label="   " + name, variable=v, command=lambda idx=idx: toggle("classes", idx))
        v = tk.BooleanVar(value=bool(cur.get("only")))
        self._menu_vars.append(v)
        m.add_checkbutton(label="   " + tr("sf_only"), variable=v,
                          command=lambda: setv("only", not cur.get("only")))
        sub = tk.Menu(m, tearoff=0)
        for idx, name in enumerate(self._class_names(fac)):
            sub.add_command(label=name, command=lambda idx=idx: only_one(idx))
        m.add_cascade(label="   " + tr("sf_just"), menu=sub)
        m.add_separator()
        m.add_command(label=tr("sf_race"), state="disabled")
        for fc in ((fac,) if fac else ("light", "dark")):
            for key, vals in views.RACES[fc]:
                v = tk.BooleanVar(value=vals in (cur.get("races") or ()))
                self._menu_vars.append(v)
                m.add_checkbutton(label="   " + tr(key), variable=v, command=lambda vals=vals: toggle("races", vals))
        if gear:
            m.add_separator()
            m.add_command(label=tr("sf_part"), state="disabled")
            for key, off in views.GEAR_PARTS:
                v = tk.BooleanVar(value=off in (cur.get("parts") or ()))
                self._menu_vars.append(v)
                m.add_checkbutton(label="   " + tr(key), variable=v, command=lambda off=off: toggle("parts", off))
        kinds = self._weapon_kinds(i)
        if kinds:
            m.add_separator()
            m.add_command(label=tr("sf_weapon"), state="disabled")
            for key in kinds:
                v = tk.BooleanVar(value=key in (cur.get("wkinds") or ()))
                self._menu_vars.append(v)
                m.add_checkbutton(label="   " + tr(key), variable=v, command=lambda key=key: toggle("wkinds", key))
        m.add_separator()
        mode = tk.Menu(m, tearoff=0)
        mv = tk.IntVar(value=-1 if cur.get("mode") is None else cur["mode"])
        self._menu_vars.append(mv)
        mode.add_radiobutton(label=tr("sf_any"), variable=mv, value=-1, command=lambda: setv("mode", None))
        for n, key in enumerate(views.MODES):
            mode.add_radiobutton(label=tr(key), variable=mv, value=n, command=lambda n=n: setv("mode", n))
        m.add_cascade(label=tr("sf_mode"), menu=mode)
        m.add_separator()
        m.add_command(label=tr("sf_clear"), command=lambda: self._set_filter(i, {}),
                      state="normal" if i in self.tab_filters else "disabled")
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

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
        from . import rownotes
        note = rownotes.notes_map(self).get(rownotes.key(self, t, meta, row, int(sel[0])))
        if note:
            self.det.insert("end", "✎ %s  (%s)\n\n" % (note.get("t", ""), note.get("d", "")), ("note",))
            self.det.tag_configure("note", foreground="#1d6b2f", background="#eaf6ea", font=("Segoe UI", 9, "italic"))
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
                post(lambda: self._set_icon(png))
            ensure()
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
        ent.place(x=x, y=y, width=max(wdt, 120 if is_text(typ) else wdt), height=hgt)
        ent.focus_set()

        def commit(_e=None):
            before = deepcopy(row)
            try:
                set_value(row, path, typ, ent.get())
            except ValueError as e:
                messagebox.showerror(tr("sd_title"), "%s: %s" % (lab, e), parent=self.w)
                return
            ent.destroy()
            self.push_row(row, before)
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
        snap = self.snapshot()
        try:
            new = self.doc.duplicate(t, int(sel[0]))
        except ValueError as e:
            messagebox.showinfo(tr("sd_title"), str(e), parent=self.w)
            return
        self.push_doc(snap)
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
        if (getattr(self.doc, "kind", "") == "NpcQuest" and t.title != "Quests"
                and min(int(s) for s in sel) < len(t.rows) - len(sel)):
            # el servidor numera los NPC por lugar: borrar uno del medio corre a todos los que siguen (Data Studio)
            if len(sel) == 1:
                ans = messagebox.askyesnocancel(tr("sd_title"), tr("sd_npc_gap_move"), parent=self.w,
                                                icon="warning")
                if ans is None:
                    return
                if ans:
                    from . import npcdelete
                    try:
                        msg = npcdelete.run(self, t.title, int(sel[0]))
                    except Exception as e:  # noqa
                        messagebox.showerror(tr("sd_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)
                        return
                    messagebox.showinfo(tr("nd2_title"), msg, parent=self.w)
                    return
            elif not messagebox.askyesno(tr("sd_title"), tr("sd_npc_gap"), parent=self.w, icon="warning"):
                return
        if not messagebox.askyesno(tr("sd_title"), tr("sd_del_confirm", len(sel)), parent=self.w):
            return
        rows = [t.rows[int(s)] for s in sel]
        self.push_doc(self.snapshot())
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
        before = deepcopy(row)

        def ok(r):
            self.push_row(r, before)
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
        before = deepcopy(row)

        def ok(r):
            self.push_row(r, before)
            self.modified.add(id(r))
            self.changed_ever.add(id(r))
            self.fill_current()
            if tv.exists(iid):
                tv.selection_set(iid)
                tv.see(iid)
            self.update_status()
        MerchantDialog(self, row, ok)
        return "break"

    def edit_gates(self, _e=None):
        """Destinos del teletransportador elegido sobre el minimapa."""
        from .gatemap import GateMap
        i, t, tv = self.current()
        sel = tv.selection()
        if "Gate" not in t.title or not sel:
            messagebox.showinfo(tr("gt_title"), tr("gt_pick"), parent=self.w)
            return "break"
        iid = sel[0]
        meta, row = t.rows[int(iid)]
        before = deepcopy(row)

        def ok(r):
            self.push_row(r, before)
            self.modified.add(id(r))
            self.changed_ever.add(id(r))
            self.fill_current()
            if tv.exists(iid):
                tv.selection_set(iid)
                tv.see(iid)
            self.update_status()
        GateMap(self, row, ok)
        return "break"

    # ------------------------------------------------------------ 3D (Item / Monster)
    def view_3d(self):
        i, t, tv = self.current()
        sel = tv.selection()
        if not sel:
            messagebox.showinfo(tr("sd_title"), tr("sel_item"), parent=self.w)
            return
        self.view_3d_row(t.rows[int(sel[0])][1])

    def view_3d_row(self, row, parent=None):
        from .model3d_view import ModelViewer
        parent = parent or self.w
        if self.doc.kind in MODEL_TABLES:
            return self._view_model_table(row, parent)
        if self.sah is None:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_nosah"), parent=parent)
            return
        import importlib.util
        if importlib.util.find_spec("numpy") is None:
            messagebox.showerror(tr("m3d_title"), tr("m3d_numpy"), parent=parent)
            return
        fn = {"Item": views.item_3d_targets, "Monster": views.monster_3d_target,
              "NpcQuest": views.npc_3d_target}.get(self.doc.kind)
        assets = ModelViewer.assets_for(self.sah)
        targets = fn(row, assets) if fn else []
        if not targets:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=parent)
            return

        def open_(target):
            _label, path, idx = target
            try:
                ModelViewer(self.w, self.sah, path, idx)
            except Exception as e:  # noqa
                messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e),
                                     parent=parent)
        if len(targets) == 1:
            open_(targets[0])
            return
        menu = tk.Menu(parent, tearoff=0)
        for tg in targets:
            menu.add_command(label=tg[0], command=lambda tg=tg: open_(tg))
        menu.tk_popup(parent.winfo_pointerx(), parent.winfo_pointery())

    # ------------------------------------------------------------ JSON y episodios
    def export_json(self):
        from ..sdata import jsonio
        base = self.name.rsplit(".", 1)[0]
        p = filedialog.asksaveasfilename(parent=self.w, initialfile=base + ".json", defaultextension=".json",
                                         filetypes=[("JSON", "*.json")], title=tr("sd_json_out"))
        if not p:
            return
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        try:
            self.doc.regroup_items()
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(jsonio.dumps(self.doc))
        finally:
            self.w.config(cursor="")
        messagebox.showinfo(tr("sd_title"), tr("sd_saved_to", p), parent=self.w)

    def import_json(self):
        from ..sdata import jsonio
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("JSON", "*.json"), ("*", "*.*")],
                                       title=tr("sd_json_in"))
        if not p:
            return
        try:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            before = self.doc.plain_bytes()
            snap = self.snapshot()
            jsonio.loads_into(self.doc, text)
        except (OSError, ValueError, UnicodeDecodeError) as e:
            messagebox.showerror(tr("sd_title"), "%s\n%s" % (tr("sd_json_err"), e), parent=self.w)
            return
        if self.doc.plain_bytes() == before:
            messagebox.showinfo(tr("sd_title"), tr("sd_json_same"), parent=self.w)
            return
        self.push_doc(snap)
        self.modified.add("json")
        self.changed_ever.update(id(r) for t in self.doc.tables for _m, r in t.rows)
        self.fill_all()
        self.update_status()
        messagebox.showinfo(tr("sd_title"), tr("sd_json_done"), parent=self.w)

    def convert_episode(self):
        eps = self.doc.episodes()
        d = tk.Toplevel(self.w)
        d.title(tr("sd_ep_convert"))
        d.transient(self.w)
        d.resizable(False, False)
        tk.Label(d, text=tr("sd_ep_now", self.doc.kind, self.doc.ep_name), font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=12, pady=(10, 4))
        v = tk.IntVar(value=self.doc.ep)
        for ep, nm in eps:
            tk.Radiobutton(d, text=nm, variable=v, value=ep).pack(anchor="w", padx=24)
        tk.Label(d, text=tr("sd_ep_note"), justify="left", wraplength=420, fg="#555").pack(anchor="w", padx=12,
                                                                                          pady=6)

        def ok():
            ep = v.get()
            d.destroy()
            if ep == self.doc.ep:
                return
            self.w.config(cursor="watch")
            self.w.update_idletasks()
            try:
                self.doc.convert_episode(ep)
                data = self.doc.to_bytes()
            except Exception as e:  # noqa
                self.w.config(cursor="")
                messagebox.showerror(tr("sd_ep_convert"), "%s: %s" % (type(e).__name__, e), parent=self.w)
                return
            geo = self.w.geometry()
            self.w.destroy()
            ed = SDataEditor(self.root, self.name, data, self.on_save, self.sah, self.enc.get(), self.origin,
                             self.path, dirty=True)
            ed.w.geometry(geo)
        bf = tk.Frame(d)
        bf.pack(pady=8)
        tk.Button(bf, text="OK", width=10, command=ok).pack(side="left", padx=4)
        tk.Button(bf, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="left")

    def quest_chain(self):
        from .questchain import QuestChain
        QuestChain(self)

    def tooltip_preview(self, _e=None):
        if self.doc.kind != "Item":
            return
        i, t, tv = self.current()
        sel = tv.selection()
        if not sel:
            return "break"
        from .tooltip import ItemTooltip
        ItemTooltip(self, t.rows[int(sel[0])][1])
        return "break"

    def try_on(self):
        if self.sah is None:
            messagebox.showinfo(tr("ty_title"), tr("iw_icon_nosah"), parent=self.w)
            return
        from .tryon import TryOn
        i, t, tv = self.current()
        sel = tv.selection()
        row = t.rows[int(sel[0])][1] if sel else None
        TryOn(self.w, self.sah, [r for _m, r in self.doc.tables[0].rows], row)

    def history_dialog(self):
        from .history import HistoryDialog
        HistoryDialog(self)

    def bulk_edit(self):
        if self.doc is None or not self.trees:
            return
        from .bulkedit import BulkEdit
        BulkEdit(self)

    def item_wizard(self):
        from .itemwizard import ItemWizard
        ItemWizard(self)

    def import_db(self):
        from .dbimportdlg import DbImportDialog
        DbImportDialog(self)

    def skill_effects(self):
        """Efectos en 3D de la skill elegida, en su nivel (como effect-renderer)."""
        from .skilleffects_dlg import open_dialog
        i, t, tv = self.current()
        sel = tv.selection()
        select = None
        if sel:
            meta, row = t.rows[int(sel[0])]
            select = (meta.get("SkillId", 0), row.get("SkillLevel", 1) or 1)
        dlg = open_dialog(self.w, self.sah, select)
        if dlg is not None and select and dlg.cat is not None and dlg.tv.selection():
            dlg.view()

    def _view_model_table(self, row, parent):
        """MON / ITM / MLT: abre el visor 3D del archivo en el registro de la fila (version guardada)."""
        from .model3d_view import ModelViewer
        import importlib.util
        if importlib.util.find_spec("numpy") is None:
            messagebox.showerror(tr("m3d_title"), tr("m3d_numpy"), parent=parent)
            return
        idx = None
        for t in self.doc.tables:
            for meta, r in t.rows:
                if r is row:
                    idx = meta.get("#")
                    break
            if idx is not None:
                break
        if t.title in ("Meshes", "Textures"):
            idx = None
        try:
            if self.sah is None:
                from ..model3d.scenes import DiskAssets
                a = DiskAssets(self.path)
                ModelViewer(self.w, None, a.start, select=idx, assets=a)
            else:
                ModelViewer(self.w, self.sah, self.path, idx)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e),
                                 parent=parent)

    # ------------------------------------------------------------ ventana de edicion por secciones
    def _edit_cell_f2(self, _e=None):
        """F2: editar la celda del ultimo clic (como en una planilla)."""
        last = getattr(self, "_last_click", None)
        if not last:
            return "break"
        tv, x, y = last

        class Ev:
            pass
        ev = Ev()
        ev.widget, ev.x, ev.y = tv, x, y
        return self.edit_cell(ev)

    def edit_row(self, ev=None):
        from .formdlg import FormDialog
        from .. import errlog
        i, t, tv = self.current()
        errlog.step("Ventana de edicion %s / %s, fila %s", self.doc.kind, t.title, tv.selection())
        if ev is not None and getattr(ev, "y", None) is not None and hasattr(ev, "widget"):
            try:
                if ev.widget.identify_region(ev.x, ev.y) == "heading":
                    return "break"                    # doble clic en el titulo de la columna: no abre nada
            except (tk.TclError, AttributeError):
                pass
        if not forms.layout_for(self.doc.kind, t.title):
            if self.doc.kind == "NpcQuest":
                return self.edit_merchant()
            return "break"
        sel = tv.selection()
        if not sel:
            messagebox.showinfo(tr("sd_title"), tr("sel_item"), parent=self.w)
            return "break"
        iid = sel[0]
        _meta, row = t.rows[int(iid)]
        before = deepcopy(row)

        def ok(r, changed):
            if not changed:
                return
            self.push_row(r, before)
            self.modified.add(id(r))
            self.changed_ever.add(id(r))
            self.fill_current()
            if tv.exists(iid):
                tv.selection_set(iid)
                tv.see(iid)
            self.update_status()
            self.show_detail()
        if self.doc.kind == "Item":
            from .itemform import ItemForm, profile
            if profile(row.get("ItemType", 0)):
                ItemForm(self, t, row, ok)
                return "break"
        if self.doc.kind == "NpcQuest" and t.title == "Quests" and "Results" in row:
            from .questform import QuestForm
            QuestForm(self, t, row, ok)
            return "break"
        if self.doc.kind == "Monster" and "MobName" in row and "ModelId" in row:
            from .monsterform import MonsterForm
            MonsterForm(self, t, row, ok)
            return "break"
        if self.doc.kind == "NpcQuest" and t.title != "Quests" and "WelcomeMessage" in row:
            from .npcform import NpcForm
            NpcForm(self, t, row, ok)
            return "break"
        if self.doc.kind == "SetItem" and "Items1.Type" in [c[0] for c in t.cols]:
            from .setform import SetForm
            SetForm(self, t, row, ok)
            return "break"
        if self.doc.kind in ("Skill", "NpcSkill") and getattr(self, "_skill_level_form", None) is None:
            from .skillform import SkillForm

            def done(changed, snap):
                if not changed:
                    return
                self.push_doc(snap)
                self.modified.update(changed)
                self.changed_ever.update(changed)
                self.fill_current()
                if tv.exists(iid):
                    tv.selection_set(iid)
                    tv.see(iid)
                self.update_status()
                self.show_detail()
            SkillForm(self, t, int(iid), done)
            return "break"
        self._skill_level_form = None
        FormDialog(self, t, row, ok, title="%s · %s" % (self.doc.kind, t.title))
        return "break"

    def skill_desc_scan(self):
        """Skills cuya descripcion dice otros numeros que sus valores (por nivel). Doble clic abre la skill."""
        from ..skilldesc import scan
        t = self.doc.tables[0]
        by, first = {}, {}
        for i, (m, r) in enumerate(t.rows):
            sid = m.get("SkillId")
            if not (r.get("SkillLevel") or show(r.get("Name")).strip()):
                continue
            e = by.setdefault(sid, (show(r.get("Name")).strip(), [], []))
            first.setdefault(sid, i)
            e[1].append(show(r.get("Description")))
            e[2].append({k: v for k, v in r.items() if isinstance(v, int)})
        res = scan(by)
        w = tk.Toplevel(self.w)
        w.title(tr("sk_d_scan"))
        w.transient(self.w)
        w.geometry("900x480")
        tk.Label(w, text=tr("sk_d_scan_hint", len(res), len(by)), anchor="w", justify="left", wraplength=860).pack(
            fill="x", padx=10, pady=(8, 4))
        tv = ttk.Treeview(w, columns=("id", "name", "lv", "what"), show="headings")
        for c, txt, wd in (("id", "ID", 60), ("name", tr("sk_d_c_name"), 220), ("lv", tr("sk_d_c_lv"), 80),
                           ("what", tr("sk_d_c_what"), 480)):
            tv.heading(c, text=txt)
            tv.column(c, width=wd, anchor="w", stretch=c == "what")
        sb = ttk.Scrollbar(w, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(0, 10))
        sb.pack(side="left", fill="y", pady=(0, 10), padx=(0, 10))
        for sid, name, probs in res:
            lvs = sorted({p[0] + 1 for p in probs})
            what = "; ".join(tr("sk_d_bad", a, f, v) for _i, _k, a, f, v in probs[:4])
            tv.insert("", "end", iid=str(sid), values=(sid, name, ", ".join(map(str, lvs)), what))

        def open_skill(_e=None):
            sel = tv.selection()
            if not sel:
                return
            sid = int(sel[0])
            try:
                self.reveal(0, first[sid])
            except Exception:  # noqa - solo es para que la fila quede a la vista
                pass
            from .skillform import SkillForm

            def done(changed, snap):
                if not changed:
                    return
                self.push_doc(snap)
                self.modified.update(changed)
                self.changed_ever.update(changed)
                self.fill_current()
                self.update_status()
            SkillForm(self, t, first[sid], done)
        tv.bind("<Double-1>", open_skill)
        w.bind("<Escape>", lambda _e: w.destroy())

    def open_level_form(self, t, row_index):
        """Desde la ventana de la skill: todos los campos de un nivel."""
        _i, _t, tv = self.current()
        if tv.exists(str(row_index)):
            tv.selection_set(str(row_index))
            tv.see(str(row_index))
        else:
            # la fila puede estar en otra pestana (Toon / Noss / todas): se busca la que la muestra
            for ti, tvv in enumerate(self.trees):
                if tvv.exists(str(row_index)):
                    self.nb.select(ti)
                    tvv.selection_set(str(row_index))
                    break
        self._skill_level_form = True
        try:
            self.edit_row()
        finally:
            self._skill_level_form = None

    # ------------------------------------------------------------ deshacer / rehacer
    UNDO_MAX, DOC_MAX = 100, 12

    def snapshot(self):
        """Copia de todo el documento (para cambios de estructura: duplicar, borrar, CSV, JSON, base)."""
        return zlib.compress(pickle.dumps(self.doc.root, pickle.HIGHEST_PROTOCOL), 1)

    def push_row(self, row, before):
        """La fila se guarda por su lugar en el documento (no por el objeto): despues de deshacer un
        duplicar / borrar el documento se rearma y la fila es otro objeto en el mismo lugar."""
        where = _locate(self.doc.root, row)
        self._push(("row", where if where is not None else row, before))

    def push_doc(self, snap):
        self._push(("doc", snap))

    def _push(self, item):
        self.undo_stack.append(item)
        self.redo_stack.clear()
        self._trim(self.undo_stack)
        self._undo_buttons()

    def _trim(self, stack):
        del stack[:-self.UNDO_MAX]
        docs = [i for i, x in enumerate(stack) if x[0] == "doc"]
        for i in reversed(docs[:-self.DOC_MAX]):          # las copias completas pesan: se guardan las ultimas
            del stack[i]

    def _apply(self, item):
        """Vuelve al estado de item y devuelve lo necesario para ir en sentido contrario."""
        if item[0] == "row":
            _, where, state = item
            row = _resolve(self.doc.root, where) if isinstance(where, tuple) else where
            if row is None:
                return item
            back = deepcopy(row)
            _restore(row, state)
            self.modified.add(id(row))
            self.changed_ever.add(id(row))
            return ("row", where, back)
        back = self.snapshot()
        self.doc.root = pickle.loads(zlib.decompress(item[1]))
        self.doc.rebuild_tables()
        self.modified.add("undo")
        self.changed_ever.update(id(r) for t in self.doc.tables for _m, r in t.rows)
        return ("doc", back)

    def undo(self):
        self._step(self.undo_stack, self.redo_stack)

    def redo(self):
        self._step(self.redo_stack, self.undo_stack)

    def _step(self, src, dst):
        if not src or self.doc is None:
            return
        dst.append(self._apply(src.pop()))
        self._trim(dst)
        self.modified.add("undo")
        self.fill_all()
        self.update_status()
        self.show_detail()
        self._undo_buttons()

    # ------------------------------------------------------------ teclas rapidas y filas marcadas
    def _key_save(self):
        if self.on_save:
            self.save_sah()
        else:
            self.save_file() if hasattr(self, "save_file") else None

    def _key_find(self):
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    def _mark_key(self):
        return "marks:%s:%s" % (self.origin or "client", self.name.lower())

    def _marks(self):
        from . import prefs
        return {tuple(x) for x in prefs.get(self._mark_key(), [])}

    def toggle_mark(self):
        """Ctrl+M: marca / desmarca las filas elegidas (quedan en azul y se recuerdan); F4 = siguiente marcada."""
        from . import prefs
        i, t, tv = self.current()
        ti = self.tabs[i][0]
        marks = self._marks()
        sel = [(ti, int(s)) for s in tv.selection()]
        if not sel:
            return
        if all(s in marks for s in sel):
            marks -= set(sel)
        else:
            marks |= set(sel)
        prefs.put(self._mark_key(), sorted(list(m) for m in marks))
        for _ti, n in sel:
            tags = tuple(x for x in tv.item(str(n), "tags") if x != "marked")
            if (ti, n) in marks:
                tags += ("marked",)
            tv.item(str(n), tags=tags)

    def next_mark(self, step):
        i, t, tv = self.current()
        ti = self.tabs[i][0]
        marked = [iid for iid in tv.get_children() if (ti, int(iid)) in self._marks()]
        if not marked:
            self.status.config(text=tr("mk_none"))
            return "break"
        kids = list(tv.get_children())
        cur = tv.selection()[0] if tv.selection() else None
        pos = kids.index(cur) if cur in kids else -1
        order = kids[pos + 1:] + kids[:pos + 1] if step > 0 else list(reversed(kids[:pos])) + \
            list(reversed(kids[pos:]))
        nxt = next((k for k in order if k in marked), marked[0])
        tv.selection_set(nxt)
        tv.see(nxt)
        return "break"

    def goto_row(self):
        """Ctrl+G: ir a una fila por numero (#) o, en Item, por ItemID (tipo*1000+TypeID)."""
        from tkinter import simpledialog
        v = simpledialog.askstring(tr("hk_goto"), tr("hk_goto_q"), parent=self.w)
        if not v or not v.strip().isdigit():
            return
        n = int(v.strip())
        i, t, tv = self.current()
        target = None
        if self.doc.kind == "Item" and n >= 1000:
            for k, (_m, r) in enumerate(t.rows):
                if r.get("ItemType", 0) * 1000 + r.get("ItemTypeId", 0) == n:
                    target = k
                    break
        if target is None and 0 <= n < len(t.rows):
            target = n
        if target is not None:
            self.reveal(i, target)
        if target is None or not tv.exists(str(target)):
            if target is not None and self.search.get():
                self.search.set("")
                self.w.after(300, lambda: tv.exists(str(target)) and (tv.selection_set(str(target)),
                                                                       tv.see(str(target))))
                return
            self.status.config(text=tr("hk_goto_none", n))
            return
        tv.selection_set(str(target))
        tv.see(str(target))

    def hotkeys_help(self):
        messagebox.showinfo(tr("hk_title"), tr("hk_list"), parent=self.w)

    def _key_undo(self, e, fn):
        if isinstance(e.widget, (tk.Entry, tk.Text, ttk.Entry, ttk.Combobox)):
            return None                      # dentro de un cuadro de texto, Ctrl+Z es del cuadro
        fn()
        return "break"

    def _undo_buttons(self):
        if hasattr(self, "b_undo"):
            self.b_undo.config(state="normal" if self.undo_stack else "disabled")
            self.b_redo.config(state="normal" if self.redo_stack else "disabled")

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
        snap = self.snapshot()
        try:
            changed, errors = convert.apply_csv(self.doc, self.tabs[i][0], convert.read_csv(p), mark)
        except ValueError as e:
            messagebox.showerror(tr("sd_title"), str(e), parent=self.w)
            return
        if changed:
            self.push_doc(snap)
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
        from . import history                         # copia con fecha de cada version guardada
        if not history.versions(self.name, self.origin or "client") and self.raw:
            history.store(self.name, self.origin or "client", self.raw, "original")
        history.store(self.name, self.origin or "client", data)
        self.on_save(data)
        self.raw = data
        pend, self.pending_saves = getattr(self, "pending_saves", []), []
        for fn in pend:                                 # otros archivos que se guardan junto con este
            fn()
        self.modified.clear()
        if self.doc:
            self.fill_all()

    def _badge_tick(self):
        """Se revisa cada 1,5 s (la sesion puede abrirse o cerrarse desde otra ventana)."""
        if getattr(self, "_badge_hold", 0) <= time.time():
            self._badge()
        try:
            self.w.after(1500, self._badge_tick)
        except tk.TclError:
            pass

    def _badge(self):
        from .. import dbsession
        from ..sdata import sql
        try:
            if not self.badge.winfo_exists():
                return
        except tk.TclError:
            return
        parts = []
        parts.append(tr("st_sah_ok") if self.sah is not None else tr("st_sah_no"))
        if self.doc is not None and sql.supported(self.doc.kind):
            parts.append(tr("st_db_ok", dbsession.label()) if dbsession.active() else tr("st_db_no"))
        bad = self.sah is None or (self.doc is not None and sql.supported(self.doc.kind) and not dbsession.active())
        self.badge.config(text="   ".join(parts), fg="#b05a00" if bad else "#1a6e1a",
                          cursor="hand2" if not dbsession.active() else "")

    def connect_db(self, then=None):
        from .. import dbsession
        if dbsession.active() and then is None:
            return
        from .dbbrowser import DbBrowser
        DbBrowser(self.w, then=then or (lambda _db: None))

    def _modified_rows(self):
        if not self.doc or not self.modified:
            return []
        return [(m, r) for m, r in self.doc.tables[0].rows if id(r) in self.modified]

    def push_to_db(self, rows):
        """Sube a SQL Server (con la sesion abierta) las filas cambiadas, en segundo plano."""
        import threading
        from .. import dbsession, errlog
        from ..sdata import sql
        try:
            script = sql.generate(self.doc, rows, "upsert")
        except Exception as e:  # noqa
            messagebox.showerror(tr("sd_title"), str(e), parent=self.w)
            return
        a = dbsession.args()
        self.say_db(tr("st_db_pushing", len(rows), dbsession.label()), "#555")

        res = []

        keys = sql.backup_keys(self.doc, rows)
        saved = []

        def backup(con):                     # copia de las filas como estaban (historial/base, para deshacer)
            from .. import dbbackup
            if keys:
                try:
                    saved.append(dbbackup.rows_backup(con, keys[0], keys[1], keys[2],
                                                      "%s %d filas" % (self.doc.kind, len(rows)), a[0]))
                except Exception:  # noqa  (la copia no frena la subida)
                    errlog.exception("Copia antes de subir %s" % self.doc.kind)

        def work():
            try:
                n = sql.execute(script, a[0], a[1], a[2], "PS_GameDefs", a[3] or None, a[4], before=backup)
                res.append((tr("st_db_pushed", len(rows), n) + (("  ·  " + tr("bk_saved_short")) if saved and saved[0]
                                                                else ""), "#1a6e1a"))
            except Exception as e:  # noqa
                errlog.exception("Subir %d filas de %s a la base" % (len(rows), self.doc.kind))
                res.append((tr("sq_exec_err", e) + "  ·  " + tr("log_see", errlog.path()), "#b22"))

        def poll():                                   # el resultado se muestra desde el hilo de la ventana
            if res:
                self.say_db(*res[0])
            elif self.w.winfo_exists():
                self.w.after(150, poll)
        ensure()
        threading.Thread(target=work, daemon=True).start()
        self.w.after(150, poll)

    def say_db(self, msg, color):
        try:
            self.badge.config(text=msg, fg=color)
            self._badge_hold = time.time() + 12
        except tk.TclError:
            pass

    def save_sah(self):
        from .. import dbsession, errlog
        errlog.step("Guardar %s en data.sah: %d filas cambiadas", self.doc.kind, len(self.modified))
        from ..sdata import sql
        rows = self._modified_rows()
        use_db = bool(rows) and self.doc is not None and sql.supported(self.doc.kind)
        if use_db and not dbsession.active() and not getattr(self, "_db_warned", False):
            ans = messagebox.askyesnocancel(tr("sd_title"), tr("st_db_ask", len(rows)), parent=self.w)
            if ans is None:
                return
            self._db_warned = True
            if ans:
                data = self._bytes()
                if data is not None:
                    self._save_bytes(data)
                    self.connect_db(then=lambda _db: self.push_to_db(rows))
                return
        data = self._bytes()
        if data is not None:
            self._save_bytes(data)
            if use_db and dbsession.active() and messagebox.askyesno(
                    tr("sd_title"), tr("st_db_push_q", len(rows), dbsession.label()), parent=self.w):
                self.push_to_db(rows)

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


def save_many_into_sah(app, items, title=None, after=None):
    """items = [(entry, bytes)]: los mete en el data.sah abierto (como Reemplazar), en segundo plano."""
    from ..ops import modify_sah
    tmps, adds = [], []
    for entry, data in items:
        fd, tmp = tempfile.mkstemp(prefix="sdata_", suffix=".SData")
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        tmps.append(tmp)
        if isinstance(entry, str):          # archivo nuevo: "world/Field/0/0_00_A6.dds"
            segs = [s for s in entry.replace("\\", "/").split("/") if s]
            adds.append(dict(kind="f", parts=(b"",) + tuple(s.encode("latin-1") for s in segs[:-1]),
                             name=segs[-1].encode("latin-1"), src=tmp))
        else:
            adds.append(dict(kind="f", parts=entry.parent.parts(), name=entry.name, src=tmp))
    adds = app.check_sdata_encryption(adds, title or tr("sd_title"))   # no mezclar SData de servidor y cliente
    if adds is None:
        for t in tmps:
            try:
                os.remove(t)
            except OSError:
                pass
        return
    _journal_sah(app, items, title)

    def done(text):
        for t in tmps:
            try:
                os.remove(t)
            except OSError:
                pass
        app.after_edit(title or tr("sd_title"))(text)
        if after is not None:
            after(text)
    app.run(modify_sah, app.st["sah"], (), adds, on_done=done)


def _journal_sah(app, items, title):
    """Historial de cambios: como estaban los archivos del data.sah antes de este guardado."""
    try:
        from . import journal
        from ..imaging import read_entry
        from ..archive import path_str
        j = journal.Entry("sah", title or tr("sd_title"))
        for entry, _data in items:
            if isinstance(entry, str):
                j.before("sah", entry.replace("/", "\\"), None)
            else:
                j.before("sah", path_str(entry.parent.parts() + (entry.name,)),
                         read_entry(app.st["s"], entry, 1 << 30))
        j.close()
    except Exception:  # noqa
        from .. import errlog
        errlog.exception("historial de cambios")


def save_into_sah(app, entry, data):
    """Guarda data como nuevo contenido de entry dentro del data.sah abierto en app (en segundo plano)."""
    from ..ops import modify_sah
    fd, tmp = tempfile.mkstemp(prefix="sdata_", suffix=".SData")
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    adds = [dict(kind="f", parts=entry.parent.parts(), name=entry.name, src=tmp)]
    _journal_sah(app, [(entry, data)], tr("sd_title") + ": " + __import__("sahtool.archive", fromlist=["x"]).disp(entry.name))

    def done(text):
        try:
            os.remove(tmp)
        except OSError:
            pass
        app.after_edit(tr("sd_title"))(text)
    app.run(modify_sah, app.st["sah"], (), adds, on_done=done)


def _locate(root, obj, path=()):
    """Camino (claves / indices) hasta obj dentro de root, o None."""
    if root is obj:
        return path
    if isinstance(root, dict):
        items = root.items()
    elif isinstance(root, list):
        items = enumerate(root)
    else:
        return None
    for k, v in items:
        if isinstance(v, (dict, list)):
            r = _locate(v, obj, path + (k,))
            if r is not None:
                return r
    return None


def _resolve(root, path):
    try:
        for k in path:
            root = root[k]
        return root
    except (KeyError, IndexError, TypeError):
        return None


def _restore(dst, src):
    """Pone en dst (dict / list) el estado de src sin cambiar los objetos que ya existen (otras pestanas
    pueden apuntar a las listas y diccionarios de adentro)."""
    if isinstance(dst, dict):
        for k in list(dst):
            if k not in src:
                del dst[k]
        for k, v in src.items():
            cur = dst.get(k)
            if isinstance(v, (dict, list)) and type(cur) is type(v) and \
                    (not isinstance(v, list) or len(cur) == len(v)):
                _restore(cur, v)
            else:
                dst[k] = deepcopy(v)
    else:
        if len(dst) != len(src):
            dst[:] = deepcopy(src)
            return
        for i, v in enumerate(src):
            cur = dst[i]
            if isinstance(v, (dict, list)) and type(cur) is type(v) and \
                    (not isinstance(v, list) or len(cur) == len(v)):
                _restore(cur, v)
            else:
                dst[i] = deepcopy(v)


def _tip(widget, text):
    """Cartelito al pasar el mouse."""
    state = {}

    def show(_e):
        x, y = widget.winfo_rootx() + 10, widget.winfo_rooty() + widget.winfo_height() + 4
        tw = state["w"] = tk.Toplevel(widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry("+%d+%d" % (x, y))
        tk.Label(tw, text=text, bg="#ffffe0", relief="solid", bd=1, padx=4).pack()

    def hide(_e):
        if state.get("w"):
            state["w"].destroy()
            state["w"] = None
    widget.bind("<Enter>", show)
    widget.bind("<Leave>", hide)
