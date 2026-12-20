# -*- coding: utf-8 -*-
"""Ventana principal: botones, contadores, lista, buscador, idioma y acciones.
El arbol (navtree.py) y el visor (viewer.py) son paneles aparte."""
import os
import threading
import contextlib
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .. import APP_NAME, APP_VER, REPO_URL, i18n, progress
from ..i18n import tr, LANGS
from ..util import human, disp
from ..archive import load_sah, flatten, rec_display, select_many, path_str, ROOT_LABEL
from ..ops import (_run_safe, cmd_fixformat, compact_in_place, waste_bytes, cmd_unpack, cmd_extract_items, cmd_pack, cmd_compact, cmd_restore,
                   has_backup, plan_add, modify_sah)
from .winutil import open_url, set_app_icon
from . import theme
from .navtree import NavTree
from .viewer import Viewer, can_show, is_audio
from .player import PlayerPanel
from .patchdlg import PatchDialog
from .model3d_view import ModelViewer, can_view_3d


def is_table(rec):
    """rec -> True si se abre en el editor de tablas (.SData, MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL...)."""
    if rec is None or rec.get("type") != 2:
        return False
    from ..sdata import binfmt
    n = rec["name"].lower()
    return n.endswith(b".sdata") or binfmt.supported(n.decode("latin-1"))
from ..patch import apply_patch, default_backup_dir
from .tkqueue import ensure, post

TITLE = "%s %s" % (APP_NAME, APP_VER)
NAV_W = 270
VIEW_W = 470
FONT = ("Courier New", 10, "bold")
BTN_FONT = ("MS Sans Serif", 9, "bold")


class App:
    def __init__(self, initial=None):
        i18n.load_lang()
        self.root = root = tk.Tk()
        from .. import errlog
        errlog.setup()
        errlog.install_tk(root)
        ensure(root)
        root.title(TITLE)
        try:
            root.geometry("%dx%d" % (min(1560, root.winfo_screenwidth() - 40),
                                     min(740, root.winfo_screenheight() - 80)))
        except Exception:  # noqa
            root.geometry("1560x720")
        root.minsize(1060, 560)
        set_app_icon(root)
        self.labels = []      # (widget, opcion, clave): se retraducen al cambiar de idioma
        self.buttons = []
        from . import sdata_editor as _se
        _se.APP = self
        self.root.after(2500, lambda: __import__("sahtool.gui.tools", fromlist=["x"]).remind_events(self))
        self.root.after(5000, lambda: __import__("sahtool.gui.scheduler", fromlist=["x"]).start(self))
        if os.environ.get("SAH_SELFTEST") == "1":       # SahTool.exe selftest [data.sah]
            self.root.after(4000, lambda: __import__("sahtool.gui.selftestdlg", fromlist=["x"]).run_dialog(self))
        else:
            self.root.after(1500, lambda: __import__("sahtool.gui.startpanel", fromlist=["x"]).maybe_show(self))
        self.root.after(8000, lambda: __import__("sahtool.gui.selfupdate", fromlist=["x"]).check(self, quiet=True))
        self.root.after(9000, lambda: __import__("sahtool.gui.startpanel", fromlist=["x"]).quick_at_start(self))
        self.root.after(10000, lambda: __import__("sahtool.discordbot", fromlist=["x"]).start(self))
        self.st = {"sah": None, "s": None, "recs": [], "rows": {}, "all": [], "busy": False}

        # paneles: visor (derecha), arbol (izquierda) y principal (centro)
        self.viewer = Viewer(root, root, self.reg, self.on_select)
        self.viewer.pack(side="right", fill="y", padx=(0, 8), pady=8)
        self.player = PlayerPanel(self.viewer.frame, root, self.reg)     # debajo del visor
        self.player.pack(fill="x", pady=(8, 0))
        self.nav_frame = tk.Frame(root, width=NAV_W)
        self.nav_frame.pack(side="left", fill="y", padx=(8, 0), pady=8)
        self.nav_frame.pack_propagate(False)
        self.reg(tk.Label(self.nav_frame, font=("MS Sans Serif", 10, "bold"), anchor="w"),
                 "nav_title").pack(fill="x")
        self.nav = NavTree(self.nav_frame)
        self.nav.pack(fill="both", expand=True, pady=(4, 0))
        self.nav.bind_select(self.nav_select)
        self.nav.tree.bind("<Double-1>", self.nav_double)
        self.nav.tree.bind("<Return>", self.nav_double)
        self.left = tk.Frame(root)
        self.left.pack(side="left", fill="both", expand=True)

        self._build_top()
        self._build_list()
        self._build_bottom()
        progress.set_callback(self.gui_progress)
        self.say(tr("status_init"))
        if self.dark_on.get():
            theme.apply(root, True)
        theme.watch_system(root, lambda: self.theme_mode, self._system_theme_changed)
        self.update_min()
        if initial:
            from ..model3d import MODEL_EXT
            from ..sdata.binfmt import TABLE_EXT
            if initial.lower().endswith(MODEL_EXT + (".wld", ".sdata") + TABLE_EXT):   # un .smod / .wld suelto
                root.after(100, lambda: self.open_from_disk(initial))
            else:
                root.after(100, lambda: self.cargar(initial))

    # ------------------------------------------------------------ construccion
    def reg(self, w, key, opt="text"):
        w.config(**{opt: tr(key)})
        self.labels.append((w, opt, key))
        return w

    def mkbtn(self, parent, key, cmd, w=9):
        b = tk.Button(parent, width=w, command=cmd, font=BTN_FONT)
        self.reg(b, key)
        self.buttons.append(b)
        return b

    def counter(self, parent, key, width, lw=0):
        """Etiqueta con borde + cuadro de valor (contadores estilo UnpaKer)."""
        self.reg(tk.Label(parent, font=("Courier New", 11, "bold"), relief="raised", bd=2,
                          bg="#f0d9b5" if key == "box_extr" else "#f0f0f0", padx=10, width=lw),
                 key).pack(side="left", padx=(6, 2))
        v = tk.Label(parent, text="", font=FONT, relief="sunken", bd=2, bg="white",
                     width=width, anchor="w")
        v.pack(side="left", padx=(0, 6))
        return v

    def _build_top(self):
        left = self.left
        row1 = tk.Frame(left)
        row1.pack(fill="x", padx=6, pady=(8, 2))
        self.mkbtn(row1, "btn_leer", self.do_leer, 14).pack(side="left")
        fb = tk.Button(row1, text="★ ▾", font=("MS Sans Serif", 9, "bold"))
        fb.config(command=lambda: __import__("sahtool.gui.favorites", fromlist=["x"]).show_menu(self, fb))
        fb.pack(side="left", padx=(4, 0))
        self.v_files = self.counter(row1, "box_files", 7, 10)
        self.v_dirs = self.counter(row1, "box_dirs", 5, 5)
        self.v_total = self.counter(row1, "box_total", 7)
        self.v_extr = self.counter(row1, "box_extr", 7, 10)
        self.v_extr.config(text="0")

        row2 = tk.Frame(left)
        row2.pack(fill="x", padx=6, pady=2)
        self.mkbtn(row2, "btn_unpack", self.do_unpack, 14).pack(side="left")
        self.mkbtn(row2, "btn_add", self.do_add, 10).pack(side="left", padx=4)
        self.mkbtn(row2, "btn_replace", self.do_replace, 12).pack(side="left")
        self.mkbtn(row2, "btn_pack", self.do_pack, 11).pack(side="right", padx=2)
        self.mkbtn(row2, "btn_compact", self.do_compact, 10).pack(side="right", padx=2)
        self.mkbtn(row2, "btn_restore", self.do_restore, 10).pack(side="right", padx=2)

        row3 = tk.Frame(left)                       # parches para el updater
        row3.pack(fill="x", padx=6, pady=2)
        self.mkbtn(row3, "btn_mkpatch", self.do_mkpatch, 14).pack(side="left")
        self.mkbtn(row3, "btn_applypatch", self.do_applypatch, 14).pack(side="left", padx=4)
        self.mkbtn(row3, "btn_fixformat", self.do_fixformat, 14).pack(side="right", padx=2)
        self.mkbtn(row3, "btn_sdata", self.do_sdata, 14).pack(side="left", padx=(16, 0))
        self.mkbtn(row3, "btn_convert", self.do_convert, 15).pack(side="left", padx=4)
        self.mkbtn(row3, "btn_3d", self.do_3d, 8).pack(side="left")
        row4 = tk.Frame(left)                       # servidor: mapas .svmap y base de datos
        row4.pack(fill="x", padx=6, pady=2)
        self.mkbtn(row4, "btn_server", self.do_server, 19).pack(side="left")
        self.mkbtn(row4, "btn_db", self.do_db, 14).pack(side="left", padx=3)
        self.mkbtn(row4, "btn_skilleff", self.do_skill_effects, 15).pack(side="left", padx=3)
        tb = self.mkbtn(row4, "btn_tools", lambda: None, 13)
        tb.config(command=lambda: self._tools_menu(tb))
        tb.pack(side="left", padx=3, fill="x", expand=True)

        bf = tk.Frame(left)
        bf.pack(fill="x", padx=8, pady=(4, 2))
        self.bar = ttk.Progressbar(bf, maximum=100, mode="determinate")
        self.bar.pack(fill="x")
        self.status = tk.Label(bf, text="", anchor="w")
        self.status.pack(fill="x")
        sb = tk.Frame(bf)                            # como shStudio: siempre a la vista que hay cargado
        sb.pack(fill="x")
        self.session_btn = tk.Button(sb, text=tr("st_connect"), font=("Segoe UI", 8), command=self._session_click)
        self.session_btn.pack(side="right")
        self.session_lbl = tk.Label(sb, text="", anchor="w", font=("Segoe UI", 8))
        self.session_lbl.pack(side="left", fill="x", expand=True)
        self.root.after(300, self._session_tick)

    def _build_list(self):
        self.mid = tk.Frame(self.left)      # se empaqueta al final: se queda con el espacio libre
        cols = ("archivo", "sizeb", "size", "offset")
        t = self.tree = ttk.Treeview(self.mid, columns=cols, show="headings",
                                     selectmode="extended", height=6)
        for c, txt, w in (("archivo", "", 330), ("sizeb", "Size b.", 80), ("size", "Size", 80),
                          ("offset", "Offset", 100)):
            t.heading(c, text=tr("col_file") if c == "archivo" else txt, anchor="w")
            t.column(c, width=w, anchor="w", stretch=(c == "archivo"))
        ys = ttk.Scrollbar(self.mid, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        t.bind("<<TreeviewSelect>>", self.on_select)
        t.bind("<Double-1>", self.on_double)

    def _build_bottom(self):
        left = self.left
        rowx = tk.Frame(left)
        self.mkbtn(rowx, "btn_extract_sel", self.do_extract_sel, 29).pack(side="left")
        self.mkbtn(rowx, "btn_delete", self.do_delete, 29).pack(side="left", padx=4)
        self.nav_on = tk.BooleanVar(value=True)
        self.view_on = tk.BooleanVar(value=True)
        for var, key, cmd in ((self.nav_on, "tg_nav", self.toggle_nav),
                              (self.view_on, "tg_view", self.toggle_view)):
            self.reg(tk.Checkbutton(rowx, variable=var, command=cmd, indicatoron=False, padx=8,
                                    selectcolor="#bfe0ff", font=("MS Sans Serif", 8, "bold")),
                     key).pack(side="left", padx=(0, 4))

        rowb = tk.Frame(left)
        self.reg(tk.Label(rowb, font=("MS Sans Serif", 9, "bold")), "search").pack(side="left")
        self.search_var = tk.StringVar()
        link = tk.Label(rowb, text=REPO_URL, fg="#0645ad", cursor="hand2",
                        font=("MS Sans Serif", 8, "underline"))
        link.pack(side="right", padx=(8, 0))
        link.bind("<Button-1>", lambda e: open_url(REPO_URL) or messagebox.showinfo(
            tr("link_title"), tr("link_fail") + "\n\n" + REPO_URL))
        # idioma y tema, a la derecha de Buscar (en la fila de abajo no entraban)
        self.theme_mode = theme.load_mode()
        self.dark_on = tk.BooleanVar(value=theme.effective(self.theme_mode))
        self.theme_cb = ttk.Combobox(rowb, state="readonly", width=8, values=[tr("th_" + m) for m in theme.MODES])
        self.theme_cb.current(theme.MODES.index(self.theme_mode))
        self.theme_cb.pack(side="right")
        self.theme_cb.bind("<<ComboboxSelected>>", lambda _e: self.set_theme(theme.MODES[self.theme_cb.current()]))
        self.reg(tk.Label(rowb, font=("MS Sans Serif", 9, "bold")), "th_lbl").pack(side="right", padx=(8, 2))
        self.lang_cb = ttk.Combobox(rowb, state="readonly", width=9, values=[n for _, n in LANGS])
        self.lang_cb.current([c for c, _ in LANGS].index(i18n.current()))
        self.lang_cb.pack(side="right")
        self.lang_cb.bind("<<ComboboxSelected>>", self.apply_lang)
        self.reg(tk.Label(rowb, font=("MS Sans Serif", 9, "bold")), "lang_lbl").pack(side="right", padx=(8, 2))
        self.search_entry = tk.Entry(rowb, textvariable=self.search_var, font=("Courier New", 10))
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.search_var.trace_add("write", self.on_search)
        # teclas rapidas de la ventana principal
        for seq in ("<Control-f>", "<Control-F>"):
            self.root.bind(seq, lambda _e: (self.search_entry.focus_set(), self.search_entry.select_range(0, "end"),
                                            "break")[2])
        for seq in ("<Control-o>", "<Control-O>"):
            self.root.bind(seq, lambda _e: (self.do_leer(), "break")[1])
        self.root.help_topic = "main"
        self.root.bind_all("<F1>", lambda e: __import__("sahtool.gui.helpdoc", fromlist=["x"]).on_f1(e))
        self.root.bind_all("<Control-P>", lambda _e: (__import__("sahtool.gui.tools", fromlist=["x"]).command_palette(
            self), "break")[1])

        leg = tk.Frame(left, bg="#ffffc0", bd=2, relief="groove")
        self.reg(tk.Label(leg, bg="#ffffc0", justify="left", anchor="w", font=("Courier New", 9)),
                 "legend").pack(fill="x", padx=4, pady=4)
        # de abajo hacia arriba y la lista al final: el orden no cambia con el tamano de ventana
        leg.pack(side="bottom", fill="x", padx=6, pady=(4, 2))
        rowb.pack(side="bottom", fill="x", padx=6, pady=(6, 0))
        rowx.pack(side="bottom", fill="x", padx=6, pady=(4, 0))
        self.mid.pack(side="top", fill="both", expand=True, padx=6, pady=2)

    # ------------------------------------------------------------ paneles e idioma
    def update_min(self):
        try:
            self.root.update_idletasks()
            need = self.left.winfo_reqwidth() + 40
            if self.nav_on.get():
                need += NAV_W + 8
            if self.view_on.get():
                need += VIEW_W + 8
            self.root.minsize(min(max(700, need), self.root.winfo_screenwidth() - 20), 560)
        except Exception:  # noqa
            pass

    def toggle_nav(self):
        if self.nav_on.get():
            self.nav_frame.pack(side="left", fill="y", padx=(8, 0), pady=8, before=self.left)
            self.mirror_to_nav()
        else:
            self.nav_frame.pack_forget()
        self.update_min()

    def toggle_view(self):
        if self.view_on.get():
            self.viewer.pack(side="right", fill="y", padx=(0, 8), pady=8, before=self.left)
            self.on_select()
        else:
            self.viewer.pack_forget()
        self.update_min()

    def toggle_dark(self):
        self.set_theme("dark" if self.dark_on.get() else "light")

    def set_theme(self, mode):
        """Claro / oscuro / sistema: se aplica a todas las ventanas abiertas y se guarda."""
        self.theme_mode = mode
        theme.save_mode(mode)
        dark = theme.effective(mode)
        self.dark_on.set(dark)
        if dark != theme.is_dark():
            theme.apply(self.root, dark)
        try:
            self.theme_cb.current(theme.MODES.index(mode))
        except tk.TclError:
            pass

    def _system_theme_changed(self, dark):
        self.dark_on.set(dark)
        theme.apply(self.root, dark)

    def apply_lang(self, *_):
        i18n.set_lang(LANGS[self.lang_cb.current()][0])
        for w, opt, key in self.labels:
            w.config(**{opt: tr(key)})
        self.tree.heading("archivo", text=tr("col_file"))
        self.theme_cb.config(values=[tr("th_" + m) for m in theme.MODES])
        self.theme_cb.current(theme.MODES.index(self.theme_mode))
        self.viewer.retranslate()
        if not self.st["sah"] and not self.st["busy"]:
            self.say(tr("status_init"))
        i18n.save_lang()
        self.update_min()

    # ------------------------------------------------------------ estado / tareas en segundo plano
    def say(self, txt):
        self.status.config(text=txt)

    def gui_progress(self, done, total, fdone, ftotal, name):
        pct = 100.0 if total == 0 else done * 100.0 / total

        self._prog = (pct, fdone, ftotal, name)           # solo se pinta el ultimo (no se acumulan miles)
        if getattr(self, "_prog_pending", False):
            return
        self._prog_pending = True

        def u():
            self._prog_pending = False
            pct2, fdone2, ftotal2, name2 = self._prog
            self.bar["value"] = pct2
            self.status.config(text=tr("progress", pct2, fdone2, ftotal2, name2))
            if self.st.get("count_extr"):
                self.v_extr.config(text=str(fdone2))
        post(u)

    def run(self, fn, *args, count_extr=False, on_done=None):
        """Ejecuta fn en un hilo; lo que imprime se muestra al terminar."""
        if self.st["busy"]:
            return
        self.st["busy"] = True
        self.st["count_extr"] = count_extr
        self.bar["value"] = 0
        for b in self.buttons:
            b.config(state="disabled")
        buf = []

        class W:
            def write(self, t):
                buf.append(t)
                return len(t)

            def flush(self):
                pass

        def work():
            w = W()
            with contextlib.redirect_stdout(w), contextlib.redirect_stderr(w):
                _run_safe(fn, *args)
            text = "".join(buf).strip()

            def fin():
                self.st["busy"] = False
                for b in self.buttons:
                    b.config(state="normal")
                if on_done:
                    on_done(text)
            post(fin)
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def report(self, title, extra=""):
        def done(text):
            self.say(text.splitlines()[-1] if text else "")
            if "ERROR" in text:
                messagebox.showwarning(title, text)
            else:
                messagebox.showinfo(title, extra + text)
        return done

    def after_edit(self, title):
        def done(text):
            self.report(title)(text)
            self.cargar(self.st["sah"])
        return done

    # ------------------------------------------------------------ lista, buscador y arbol
    def populate(self):
        q = self.search_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        n = 0
        for iid, vals in self.st["all"]:
            if q and q not in vals[0].lower():
                continue
            self.tree.insert("", "end", iid=iid, values=vals)
            n += 1
        return n

    def on_search(self, *_):
        if not self.st["all"]:
            return
        n = self.populate()
        tot = len(self.st["all"])
        self.say(tr("matches", n, tot) if self.search_var.get().strip() else tr("showing_all", tot))

    def nav_select(self, *_):
        """Elegir en el arbol = elegir en la lista (los botones actuan sobre la lista)."""
        sel = self.nav.selection()
        if not sel or not self.st["all"]:
            return
        present = set(self.tree.get_children())
        if any(i not in present for i in sel) and self.search_var.get():
            self.search_var.set("")      # el filtro ocultaba algo: se quita
            present = set(self.tree.get_children())
        ids = [i for i in sel if i in present]
        if set(self.tree.selection()) != set(ids):
            self.tree.selection_set(ids)
        if ids:
            self.tree.see(ids[0])

    def nav_double(self, e=None):
        """Doble clic en el arbol: un archivo se abre igual que con doble clic en la lista (.SData, .ITM, .MON,
        sonido, .wld...). En una carpeta queda el comportamiento normal (abrir / cerrar)."""
        tv = self.nav.tree
        iid = tv.identify_row(e.y) if e is not None and getattr(e, "y", None) is not None and \
            getattr(e, "keysym", "") != "Return" else tv.focus()
        if not iid or iid.endswith("_"):
            return None
        r = self.st["rows"].get(iid)
        if r is None or r["type"] == 1:
            return None
        if tv.selection() != (iid,):
            tv.selection_set(iid)
        self.nav_select()
        if iid not in self.tree.selection():
            return "break"
        self.on_double()
        return "break"

    def mirror_to_nav(self):
        if self.nav_on.get():
            self.nav.reveal(list(self.tree.selection()))

    def on_select(self, *_):
        self.mirror_to_nav()
        if not self.view_on.get():
            return
        sel = self.tree.selection()
        if not sel:
            return
        r = self.st["rows"].get(sel[0])
        if can_show(r):
            self.viewer.show(self.st["s"], r)
        elif can_view_3d(r):
            self.viewer.clear()
            self.viewer._label(tr("m3d_dbl_hint") + ("\n\n" + tr("tb_hint_3d") if is_table(r) else ""))
        elif is_table(r) and not r["name"].lower().endswith(b".sdata"):
            self.viewer.clear()
            self.viewer._label(tr("tb_hint"))
        elif r is not None and r["type"] == 2 and r["name"].lower().endswith(b".wld"):
            self.viewer.clear()
            self.viewer._label(tr("wl_dbl_hint"))
        elif r is not None and r["type"] == 2 and r["name"].lower().endswith(b".sdata"):
            self.viewer.clear()
            try:
                from ..imaging import read_entry
                from ..sdata import seed
                enc = seed.is_encrypted(read_entry(self.st["s"], r["obj"], 64))
                self.viewer._label(tr("sd_sel_info", tr("sd_encrypted") if enc else tr("sd_plain")))
            except Exception:  # noqa
                pass
        else:
            self.viewer.clear()
        if is_audio(r):
            self.player.load(self.st["s"], r)

    def on_double(self, _e=None):
        """Doble clic: un sonido se reproduce, un .SData se abre en el editor."""
        sel = self.tree.selection()
        r = self.st["rows"].get(sel[0]) if sel else None
        if r is not None and not self.st.get("patch"):
            from . import favorites
            favorites.note_file(self.st.get("sah"), r)
        if r is not None and r["type"] == 2 and r["name"].lower().endswith(b".sdata"):
            self.do_sdata()
            return
        if is_table(r) and not can_view_3d(r):
            self.do_sdata()
            return
        if is_audio(r):
            self.player.load(self.st["s"], r)
            self.player.play()
            return
        if can_view_3d(r):
            self.do_3d()
            return
        if r is not None and r["type"] == 2 and r["name"].lower().endswith(b".wld"):
            self.do_wld(r)

    def do_skill_effects(self):
        """Efectos de las skills en 3D (como effect-renderer)."""
        if not self.need_sah(tr("se_title")):
            return
        from .skilleffects_dlg import open_dialog
        open_dialog(self.root, self.st["s"])

    def do_server(self):
        """Como shStudio: carpeta PSM_Client del servidor -> .svmap (con el cliente abierto de fondo)."""
        from .svmap_editor import ServerBrowser
        ServerBrowser(self)

    def do_db(self):
        """Conectarse al SQL Server (IP, usuario, contrasena) y ver las tablas de PS_GameDefs."""
        from .dbbrowser import DbBrowser
        DbBrowser(self.root)

    def open_from_disk(self, p=None):
        """Ver 3D / editar WLD de un archivo suelto del disco (como SMOD Viewer / WLD Editor)."""
        from ..model3d import MODEL_EXT
        from ..sdata import binfmt
        exts = " ".join("*" + x for x in MODEL_EXT + (".wld",) + binfmt.TABLE_EXT + (".sdata",))
        if not p:
            p = filedialog.askopenfilename(title=tr("m3d_disk"), filetypes=[(tr("m3d_disk_ft"), exts),
                                                                             (tr("ft_all"), "*.*")])
        if not p:
            return
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            low = p.lower()
            if low.endswith(".sdata") or (binfmt.supported(p) and not low.endswith(MODEL_EXT)):
                from .sdata_editor import SDataEditor
                from .svmap_editor import save_file_with_bak
                with open(p, "rb") as fh:
                    raw = fh.read()
                SDataEditor(self.root, os.path.basename(p), raw, save_file_with_bak(p), None, path=p)
            elif low.endswith(".wld"):
                from .wld_editor import WldEditor
                with open(p, "rb") as fh:
                    raw = fh.read()

                def save(data, p=p):
                    with open(p, "wb") as fh:
                        fh.write(data)
                ed = WldEditor(self.root, os.path.basename(p), raw, save, None)
                ed.w.lift()
                ed.w.focus_force()
            else:
                from ..model3d.scenes import DiskAssets
                a = DiskAssets(p)
                ModelViewer(self.root, None, a.start, assets=a)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e))
        finally:
            self.root.config(cursor="")

    def do_wld(self, rec):
        """Editor de mapas .WLD (objetos, NPC, portales, spawns, alturas...)."""
        from ..imaging import read_entry
        from .wld_editor import WldEditor
        from .sdata_editor import save_into_sah
        e = rec["obj"]
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            raw = read_entry(self.st["s"], e, 1 << 30)
            save = None if self.st.get("patch") else (lambda data: save_into_sah(self, e, data))
            WldEditor(self.root, disp(e.name), raw, save, self.st["s"])
        except Exception as ex:  # noqa
            messagebox.showerror(tr("wl_title"), "%s: %s" % (type(ex).__name__, ex))
        finally:
            self.root.config(cursor="")

    def do_3d(self, rec=None, select=None):
        """Visor 3D del archivo elegido (.MON .3DC .3DO .ITM .MLT .SMOD .VANI .3DE .EFT)."""
        title = tr("m3d_title")
        if rec is None and self.st["sah"]:
            sel = self.tree.selection()
            rec = self.st["rows"].get(sel[0]) if sel else None
        if rec is None or not self.st["sah"]:
            self.open_from_disk()
            return
        if rec is not None and rec["type"] == 2 and rec["name"].lower().endswith(b".wld"):
            self.do_wld(rec)
            return
        if not can_view_3d(rec):
            messagebox.showinfo(title, tr("m3d_pick"))
            return
        import importlib.util
        if importlib.util.find_spec("numpy") is None:
            messagebox.showerror(title, tr("m3d_numpy"))
            return
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            ModelViewer(self.root, self.st["s"], rec_display(rec), select)
        except Exception as e:  # noqa
            messagebox.showerror(title, "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e))
        finally:
            self.root.config(cursor="")

    def selected(self):
        return [self.st["rows"][i] for i in self.tree.selection()]

    def _tools_menu(self, widget):
        from .tools import show_menu
        show_menu(self, widget)

    def goto(self, path, then_sdata=False):
        """Elige en la lista el archivo path (como lo muestra la lista, con \\) y opcionalmente lo abre."""
        want = path.replace("/", "\\").lower()
        for iid, r in self.st["rows"].items():
            if r["type"] == 2 and rec_display(r).lower() == want:
                if self.search_var.get():
                    self.search_var.set("")
                    self.populate()
                if not self.tree.exists(iid):
                    return
                self.tree.selection_set(iid)
                self.tree.see(iid)
                self.tree.focus(iid)
                self.root.lift()
                if then_sdata:
                    self.do_sdata()
                return

    # ------------------------------------------------------------ abrir
    def cargar_patch(self, path):
        """Un .patch se abre para ver/extraer: su update.sah/.saf normalizado va a una carpeta temporal."""
        import shutil
        import tempfile
        from ..patchfmt import open_patch_as_sah, describe
        old = self.st.get("patch_tmp")
        if old:
            shutil.rmtree(old, ignore_errors=True)
        tmp = tempfile.mkdtemp(prefix="sahview_")
        self.st["patch_tmp"] = tmp
        try:
            sah, loose, dels, issues = open_patch_as_sah(path, tmp)
        except SystemExit as e:
            messagebox.showerror(tr("btn_leer"), str(e))
            return
        except Exception as e:  # noqa
            messagebox.showerror(tr("btn_leer"), "%s: %s" % (type(e).__name__, e))
            return
        if sah is None:
            from ..archive import Sah, save_sah
            sah = os.path.join(tmp, "update.sah")
            open(os.path.join(tmp, "update.saf"), "wb").close()
            e = Sah(sah)
            e.root.name = b""
            save_sah(e)
        self.cargar(sah, patch=path)
        info = tr("pv_info", os.path.basename(path), len(loose), len(dels))
        extra = []
        if loose:
            extra.append(tr("pv_loose") + "\n  " + "\n  ".join(x.replace("/", "\\") for x in loose[:15]))
        if dels:
            extra.append("delete.lst:" + "\n  " + "\n  ".join(dels[:15]))
        self.say(info)
        if issues:
            if messagebox.askyesno(tr("btn_leer"), tr("pv_fix_ask", os.path.basename(path), describe(issues))):
                from ..patchfmt import fix_patch
                self.run(fix_patch, path, on_done=lambda text: (self.report(tr("btn_leer"))(text), self.cargar_patch(path)))
        elif extra:
            messagebox.showinfo(os.path.basename(path), info + "\n\n" + "\n\n".join(extra))

    def abrir_spk(self, path):
        """data.spk (Fawkes): no se edita; se convierte a data.sah + data.saf o se extrae a una carpeta."""
        import functools
        from ..spk import Spk, spk_to_sah, spk_unpack
        from .spkdlg import SpkDialog
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            spk = Spk(path)
        except SystemExit as e:
            messagebox.showerror(tr("btn_leer"), str(e))
            return
        except Exception as e:  # noqa
            messagebox.showerror(tr("btn_leer"), "%s: %s" % (type(e).__name__, e))
            return
        finally:
            self.root.config(cursor="")
        title = tr("spk_title", os.path.basename(path))

        def go(mode, dest, opts):
            fn = spk_to_sah if mode == "sah" else spk_unpack

            def done(text):
                self.report(title)(text)
                if mode == "sah" and "ERROR" not in text and os.path.isfile(dest):
                    self.cargar(dest)
            self.run(functools.partial(fn, path, dest, **opts), on_done=done)
        SpkDialog(self.root, path, spk, go)

    def readonly(self, title):
        if self.st.get("patch"):
            messagebox.showinfo(title, tr("pv_readonly"))
            return True
        return False

    def cargar(self, path, patch=None):
        if patch is None and path.lower().endswith((".patch", ".zip")):
            self.cargar_patch(path)
            return
        if patch is None and path.lower().endswith(".spk"):
            self.abrir_spk(path)
            return
        root = self.root
        self.say(tr("loading"))
        root.config(cursor="watch")
        root.update_idletasks()
        try:
            s = load_sah(path)
            saf_size = os.path.getsize(s.saf)
        except SystemExit as e:
            root.config(cursor="")
            messagebox.showerror(tr("btn_leer"), str(e))
            return
        except Exception as e:  # noqa
            root.config(cursor="")
            messagebox.showerror(tr("btn_leer"), "%s: %s" % (type(e).__name__, e))
            return
        recs = flatten(s)
        st = self.st
        st.update(sah=path, s=s, recs=recs, rows={}, all=[], patch=patch)
        nf = nd = outside = 0
        for i, r in enumerate(recs):
            if r["type"] == 2:
                nf += 1
                outside += r["off"] + r["size"] > saf_size
            else:
                nd += 1
            iid = str(i)
            st["all"].append((iid, (rec_display(r), r["size"], "%08X" % r["size"], "%09X" % r["off"])))
            st["rows"][iid] = r
        self.populate()
        self.nav.build(recs)
        self.viewer.clear()
        self.player.unload()
        self.v_files.config(text=str(nf))
        self.v_dirs.config(text=str(nd))
        self.v_total.config(text=str(len(recs)))
        self.v_extr.config(text="0")
        self.bar["value"] = 0
        if patch:
            root.title("%s - %s  %s" % (TITLE, os.path.basename(patch), tr("pv_title")))
        else:
            root.title("%s - %s%s" % (TITLE, os.path.basename(path), tr("patched") if has_backup(path) else ""))
        root.config(cursor="")
        self.say(tr("loaded", path, human(saf_size)))
        if not patch:
            from . import favorites
            favorites.note_sah(path)
        if outside:
            messagebox.showwarning(tr("btn_leer"), tr("c_outside", outside))
        issues = s.format_issues()
        if issues and not patch and not self.st.get("fmt_asked_" + path):
            self.st["fmt_asked_" + path] = True
            msg = "\n".join("- " + tr(k, v) for k, v in issues)
            if messagebox.askyesno(tr("btn_fixformat"), tr("fmt_ask", msg)):
                self.run(cmd_fixformat, path, on_done=self.after_edit(tr("btn_fixformat")))

    def do_leer(self):
        v = filedialog.askopenfilename(title=tr("pick_sah"),
                                       filetypes=[("Shaiya SAH / patch / spk", "*.sah *.patch *.spk"), ("Shaiya SAH", "*.sah"),
                                                  (tr("ft_patch"), "*.patch"), ("Fawkes data.spk", "*.spk"),
                                                  (tr("ft_all"), "*.*")])
        if v:
            self.cargar(v)

    def need_sah(self, title):
        if not self.st["sah"]:
            messagebox.showinfo(title, tr("need_sah"))
            return False
        return True

    def _initdir(self):
        return os.path.dirname(os.path.abspath(self.st["sah"])) if self.st["sah"] else None

    # ------------------------------------------------------------ acciones
    def do_unpack(self):
        if not self.st["sah"]:
            self.do_leer()
            if not self.st["sah"]:
                return
        d = filedialog.askdirectory(title=tr("unpack_dir"), mustexist=False, initialdir=self._initdir())
        if not d:
            return
        self.v_extr.config(text="0")
        self.run(cmd_unpack, self.st["sah"], d, count_extr=True,
                 on_done=self.report(tr("btn_unpack"), tr("unpack_done")))

    def do_extract_sel(self):
        title = tr("btn_extract_sel")
        if not self.need_sah(title):
            return
        chosen = self.selected()
        if not chosen:
            messagebox.showinfo(title, tr("sel_item"))
            return
        what = rec_display(chosen[0]) if len(chosen) == 1 else tr("n_items", len(chosen))
        d = filedialog.askdirectory(title=tr("extract_dir", what), mustexist=False,
                                    initialdir=self._initdir())
        if not d:
            return
        self.v_extr.config(text="0")
        self.run(cmd_extract_items, self.st["sah"], select_many(chosen), d, self.st["s"],
                 count_extr=True, on_done=self.report(title, tr("extract_done")))

    def do_pack(self):
        d = filedialog.askdirectory(title=tr("pack_dir"), mustexist=True)
        if not d:
            return
        o = filedialog.asksaveasfilename(title=tr("save_sah"), defaultextension=".sah",
                                         initialfile="data.sah",
                                         filetypes=[("Shaiya SAH", "*.sah"), (tr("ft_all"), "*.*")])
        if not o:
            return
        if self.st["sah"] and os.path.abspath(o).lower() == os.path.abspath(self.st["sah"]).lower():
            messagebox.showerror(tr("btn_pack"), tr("cmp_same"))
            return

        def done(text):
            self.report(tr("btn_pack"))(text)
            if "ERROR" not in text:
                self.cargar(o)
        self.run(cmd_pack, d, o, on_done=done)

    def do_compact(self):
        title = tr("btn_compact")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        q = messagebox.askyesnocancel(title, tr("cmp_where", human(waste_bytes(self.st["s"]))))
        if q is None:
            return
        if q:
            self.run(compact_in_place, self.st["sah"], on_done=self.after_edit(title))
            return
        base = os.path.splitext(os.path.basename(self.st["sah"]))[0]
        o = filedialog.asksaveasfilename(title=tr("cmp_save"), defaultextension=".sah",
                                         initialfile=base + "_compacto.sah", initialdir=self._initdir(),
                                         filetypes=[("Shaiya SAH", "*.sah"), (tr("ft_all"), "*.*")])
        if not o:
            return
        if os.path.abspath(o).lower() == os.path.abspath(self.st["sah"]).lower():
            messagebox.showerror(title, tr("cmp_same"))
            return
        self.run(cmd_compact, self.st["sah"], o, on_done=self.report(title))

    def do_restore(self):
        title = tr("btn_restore")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        if not has_backup(self.st["sah"]):
            messagebox.showinfo(title, tr("e_nobak"))
            return
        if not messagebox.askyesno(title, tr("rst_confirm", os.path.basename(self.st["sah"]))):
            return
        self.run(cmd_restore, self.st["sah"], on_done=self.after_edit(title))

    def check_sdata_encryption(self, adds, title):
        """Los .SData del cliente van cifrados (salvo GuildHouse, KillStatus y PriestTalk) y los del servidor no.
        Si se mete en el data.sah un SData con el cifrado cambiado (p.ej. uno del servidor), avisa y ofrece
        dejarlo como el del cliente. Devuelve la lista (con los archivos convertidos) o None si se cancela."""
        import tempfile
        from ..sdata import seed, convert
        from ..imaging import read_entry
        from .convertdlg import PLAIN_IN_CLIENT
        wrong = []
        for a in adds:
            if a.get("kind") != "f" or not a["name"].lower().endswith(b".sdata"):
                continue
            try:
                with open(a["src"], "rb") as fh:
                    head = fh.read(64)
            except OSError:
                continue
            f = self.st["s"].folder_by_parts(a["parts"])
            old = f.find_file(a["name"]) if f is not None else None
            old_raw = read_entry(self.st["s"], old, 1 << 30) if old is not None else None
            want = seed.is_encrypted(old_raw) if old_raw is not None else \
                disp(a["name"]).lower() not in PLAIN_IN_CLIENT
            if seed.is_encrypted(head) != want:
                wrong.append((a, want, old_raw))
        if not wrong:
            return adds
        names = "\n".join("  %s  (%s \u2192 %s)" % (disp(a["name"]), tr("sd_encrypted") if not w else tr("sd_plain"),
                                                    tr("sd_encrypted") if w else tr("sd_plain")) for a, w, _o in wrong)
        ans = messagebox.askyesnocancel(title, tr("enc_mismatch", names))
        if ans is None:
            return None
        if not ans:
            return adds
        for a, want, old_raw in wrong:
            with open(a["src"], "rb") as fh:
                raw = fh.read()
            data = convert.encrypt(raw, like=old_raw) if want else seed.decode(raw)[0]
            fd, tmp = tempfile.mkstemp(prefix="sdata_fix_", suffix=".SData")
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            a["src"] = tmp
        return adds

    def do_replace(self):
        title = tr("btn_replace")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        chosen = self.selected()
        if not chosen:
            messagebox.showinfo(title, tr("rep_sel"))
            return
        if len(chosen) != 1:
            messagebox.showinfo(title, tr("rep_one"))
            return
        r = chosen[0]
        if r["type"] != 2:
            messagebox.showinfo(title, tr("rep_isdir"))
            return
        f = filedialog.askopenfilename(title=tr("rep_pick", rec_display(r)))
        if not f:
            return
        if not messagebox.askyesno(title, tr("rep_confirm", os.path.basename(self.st["sah"]),
                                             rec_display(r), f)):
            return
        e = r["obj"]
        adds = [dict(kind="f", parts=e.parent.parts(), name=e.name, src=f)]
        adds = self.check_sdata_encryption(adds, title)
        if adds is None:
            return
        self.run(modify_sah, self.st["sah"], (), adds, on_done=self.after_edit(title))

    def do_add(self):
        title = tr("btn_add")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        chosen = self.selected()
        if not chosen:
            messagebox.showinfo(title, tr("add_need_dir"))
            return
        r = chosen[0]
        target = r["obj"].parts() if r["type"] == 1 else r["obj"].parent.parts()
        dest = path_str(target) or ROOT_LABEL
        q = messagebox.askyesnocancel(title, tr("add_ask", dest))
        if q is None:
            return
        try:
            if q:
                files = filedialog.askopenfilenames(title=tr("add_files", dest))
                if not files:
                    return
                adds, conf = plan_add(self.st["s"], target, files=list(files))
            else:
                folder = filedialog.askdirectory(title=tr("add_folder", dest), mustexist=True)
                if not folder:
                    return
                adds, conf = plan_add(self.st["s"], target, folder=folder)
        except SystemExit as e:
            messagebox.showerror(title, str(e))
            return
        if conf:
            lista = "\n".join("  " + path_str(c["parts"] + (c["name"],)) for c in conf[:10])
            if len(conf) > 10:
                lista += "\n  ..."
            a = messagebox.askyesnocancel(tr("btn_replace"), tr("add_conflict", len(conf), lista))
            if a is None:
                return
            if not a:
                skip = {id(c) for c in conf}
                adds = [x for x in adds if id(x) not in skip]
        if not any(x["kind"] == "f" for x in adds):
            messagebox.showinfo(title, tr("add_none"))
            return
        adds = self.check_sdata_encryption(adds, title)
        if adds is None:
            return
        self.run(modify_sah, self.st["sah"], (), adds, on_done=self.after_edit(title))

    def do_delete(self):
        title = tr("btn_delete")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        chosen = self.selected()
        if not chosen:
            messagebox.showinfo(title, tr("del_sel"))
            return
        if any(r["type"] == 1 and r["obj"].parent is None for r in chosen):
            messagebox.showinfo(title, tr("del_root"))
            return
        items = select_many(chosen)
        nf = sum(1 for k, _, _ in items if k == "f")
        nd = sum(1 for k, _, _ in items if k == "d")
        lista = "\n".join("  " + rec_display(r) for r in chosen[:8])
        if len(chosen) > 8:
            lista += "\n  ..."
        if not messagebox.askyesno(title, tr("del_confirm", lista, nf, nd)):
            return
        remove = [("f" if r["type"] == 2 else "d", r["obj"].parent.parts(), r["obj"].name) for r in chosen]
        self.run(modify_sah, self.st["sah"], remove, (), on_done=self.after_edit(title))

    def _session_tick(self):
        from .. import dbsession
        try:
            sah = os.path.basename(self.st.get("sah") or "") if self.st.get("s") is not None else ""
            db = dbsession.label() if dbsession.active() else ""
            self.session_lbl.config(text=tr("st_main", sah or tr("st_none"), db or tr("st_disconnected")),
                                    fg="#1a6e1a" if sah and db else "#b05a00")
            self.session_btn.config(text=tr("st_disconnect") if db else tr("st_connect"))
            self.root.after(1000, self._session_tick)
        except tk.TclError:
            pass

    def _session_click(self):
        from .. import dbsession
        if dbsession.active():
            dbsession.forget()
        else:
            self.do_db()

    def do_sdata(self):
        """Abre el .SData (o una tabla de modelos: MON, ITM, MLT, MLX, ALT, Seff...) en el editor de tablas."""
        title = tr("sd_title")
        if not self.need_sah(title):
            return
        chosen = self.selected()
        if len(chosen) != 1 or not is_table(chosen[0]):
            messagebox.showinfo(title, tr("sd_pick"))
            return
        e = chosen[0]["obj"]
        from ..imaging import read_entry
        from .sdata_editor import SDataEditor, save_into_sah
        try:
            raw = read_entry(self.st["s"], e, 1 << 30)
            self.last_sdata_editor = SDataEditor(self.root, disp(e.name), raw,
                                                 lambda data: save_into_sah(self, e, data), self.st["s"],
                                                 path=rec_display(chosen[0]))
        except Exception as ex:  # noqa
            messagebox.showerror(title, "%s: %s" % (type(ex).__name__, ex))

    def do_convert(self):
        """Convertidor de SData por lotes (disco o data.sah abierto)."""
        from .convertdlg import ConvertDialog
        from .sdata_editor import save_many_into_sah
        s = self.st["s"]
        ConvertDialog(self.root, s, (lambda items: save_many_into_sah(self, items, tr("cv_title"))) if s else None,
                      os.path.dirname(os.path.abspath(self.st["sah"])) + os.sep + "sdata_convertidos" if s else None)

    def do_fixformat(self):
        title = tr("btn_fixformat")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        self.run(cmd_fixformat, self.st["sah"], on_done=self.after_edit(title))

    # ------------------------------------------------------------ parches
    def do_mkpatch(self):
        title = tr("btn_mkpatch")

        def done(text):
            self.report(title)(text)
            if self.st["sah"]:
                self.cargar(self.st["sah"])
        PatchDialog(self.root, self.st["sah"], lambda fn, *a: self.run(fn, *a, on_done=done))

    def do_applypatch(self):
        title = tr("btn_applypatch")
        if not self.need_sah(title):
            return
        if self.readonly(title):
            return
        f = filedialog.askopenfilename(title=tr("ap_pick"),
                                       filetypes=[(tr("ft_patch"), "*.patch"), ("Zip", "*.zip"),
                                                  (tr("ft_all"), "*.*")])
        if not f:
            return
        if not messagebox.askyesno(title, tr("ap_confirm", os.path.basename(f),
                                             os.path.basename(self.st["sah"]))):
            return
        bdir = default_backup_dir(self.st["sah"], f)
        backup = messagebox.askyesno(title, tr("ap_backup_ask", bdir))
        self.run(apply_patch, self.st["sah"], f, True, bdir if backup else None,
                 on_done=self.after_edit(title))

    def mainloop(self):
        self.root.mainloop()


def gui(initial=None):
    App(initial).mainloop()
