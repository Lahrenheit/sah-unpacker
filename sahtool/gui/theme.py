# -*- coding: utf-8 -*-
"""Modo oscuro. Tk no tiene temas globales para los widgets clasicos, asi que se recorre cada ventana y se cambian
los colores claros por oscuros (guardando los originales para volver). Las ventanas que se abren despues se
pintan al mostrarse (<Map> de Toplevel). Los widgets ttk (listas, pestanas, combos) usan un estilo "clam" oscuro.
La eleccion se guarda en ~/.sah_tool_theme."""
import tkinter as tk
from tkinter import ttk
from ..errlog import cfg_path as _cfg_path

CFG = _cfg_path(".sah_tool_theme")

BG = "#202124"
BG2 = "#2b2d31"          # botones, cabeceras
FIELD = "#18191c"        # entradas, textos, listas
FG = "#e3e3e3"
SEL = "#3d5a80"
_state = {"dark": False, "orig": {}, "theme": None, "root": None}


def load():
    try:
        with open(CFG, encoding="utf-8") as fh:
            return fh.read().strip() == "dark"
    except OSError:
        return False


def save(dark):
    try:
        with open(CFG, "w", encoding="utf-8") as fh:
            fh.write("dark" if dark else "light")
    except OSError:
        pass


def is_dark():
    return _state["dark"]


def _lum(widget, color):
    try:
        r, g, b = widget.winfo_rgb(color)
    except tk.TclError:
        return None
    return (0.299 * r + 0.587 * g + 0.114 * b) / 65535.0


FIELDS = (tk.Entry, tk.Text, tk.Listbox, tk.Spinbox)


def _paint(w):
    """Colores oscuros para un widget clasico (guarda los originales)."""
    orig = _state["orig"]
    opts = []
    try:
        keys = w.keys()
    except tk.TclError:
        return
    field = isinstance(w, FIELDS)
    for opt in ("background", "foreground", "activebackground", "activeforeground", "selectcolor",
                "insertbackground", "highlightbackground", "disabledforeground", "selectbackground", "troughcolor"):
        if opt not in keys:
            continue
        try:
            cur = w.cget(opt)
        except tk.TclError:
            continue
        if not cur:
            continue
        key = (str(w), opt)
        if key not in orig:
            orig[key] = cur
        base = orig[key]
        lum = _lum(w, base)
        if lum is None:
            continue
        new = None
        if opt in ("background", "activebackground", "highlightbackground", "troughcolor"):
            if lum > 0.55:
                new = FIELD if field and opt == "background" else (BG2 if isinstance(w, tk.Button) or
                                                                     opt == "activebackground" else BG)
        elif opt == "selectcolor":
            if lum > 0.55:
                new = SEL if isinstance(w, tk.Checkbutton) and w.cget("indicatoron") in (0, "0", False) else FIELD
        elif opt == "selectbackground":
            new = SEL
        elif opt in ("foreground", "activeforeground", "insertbackground"):
            if lum < 0.45:
                new = FG
            elif lum < 0.6:
                new = "#9ecbff"                    # azules / colores medios: mas claros para que se lean
        elif opt == "disabledforeground":
            new = "#777"
        if new is not None:
            opts.append((opt, new))
    for opt, val in opts:
        try:
            w.configure(**{opt: val})
        except tk.TclError:
            pass


DARK = {BG.lower(), BG2.lower(), FIELD.lower(), FG.lower(), SEL.lower()}
_defaults = {}


def _default(w, opt):
    """Color por defecto (tema claro) de una clase de widget, con un widget de prueba."""
    cls = w.__class__
    key = (cls, opt)
    if key not in _defaults:
        val = None
        try:
            tmp = cls(_state["root"])
            val = tmp.cget(opt)
            tmp.destroy()
        except (tk.TclError, TypeError):
            val = None
        _defaults[key] = val
    return _defaults[key]


def _restore(w):
    orig = _state["orig"]
    try:
        keys = w.keys()
    except tk.TclError:
        return
    for opt in ("background", "foreground", "activebackground", "activeforeground", "selectcolor",
                "insertbackground", "highlightbackground", "disabledforeground", "selectbackground", "troughcolor"):
        if opt not in keys:
            continue
        val = orig.get((str(w), opt))
        try:
            cur = str(w.cget(opt)).lower()
        except tk.TclError:
            continue
        if val is None or str(val).lower() in DARK:      # creado en modo oscuro: el color claro por defecto
            if cur not in DARK:
                continue
            val = _default(w, opt)
        if val:
            try:
                w.configure(**{opt: val})
            except tk.TclError:
                pass


def walk(w, fn):
    fn(w)
    for c in w.winfo_children():
        walk(c, fn)


def _ttk(dark, root):
    st = ttk.Style(root)
    if _state["theme"] is None:
        _state["theme"] = st.theme_use()
    if not dark:
        st.theme_use(_state["theme"])
        return
    st.theme_use("clam")
    st.configure(".", background=BG, foreground=FG, fieldbackground=FIELD, bordercolor="#3a3b3f",
                 lightcolor=BG2, darkcolor=BG, troughcolor=FIELD, arrowcolor=FG, insertcolor=FG)
    st.configure("Treeview", background=FIELD, fieldbackground=FIELD, foreground=FG)
    st.map("Treeview", background=[("selected", SEL)], foreground=[("selected", "white")])
    st.configure("Treeview.Heading", background=BG2, foreground=FG)
    st.map("Treeview.Heading", background=[("active", "#3a3b3f")])
    st.configure("TNotebook", background=BG)
    st.configure("TNotebook.Tab", background=BG2, foreground=FG)
    st.map("TNotebook.Tab", background=[("selected", "#3a3b3f")])
    st.configure("TCombobox", fieldbackground=FIELD, background=BG2, foreground=FG)
    st.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", FG)])
    st.configure("TButton", background=BG2, foreground=FG)
    st.configure("TCheckbutton", background=BG, foreground=FG)
    st.configure("TScrollbar", background=BG2, troughcolor=FIELD)
    st.configure("Horizontal.TProgressbar", background=SEL, troughcolor=FIELD)
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", FG)


def _on_map(e):
    if _state["dark"] and isinstance(e.widget, tk.Toplevel):
        walk(e.widget, _paint)


def apply(root, dark):
    """Cambia el tema de todas las ventanas abiertas (y de las que se abran)."""
    _state["dark"] = dark
    _state["root"] = root
    _ttk(dark, root)
    if dark:
        root.option_add("*Background", BG, "widgetDefault")
        root.option_add("*Foreground", FG, "widgetDefault")
        walk(root, _paint)
        for t in root.winfo_children():
            if isinstance(t, tk.Toplevel):
                walk(t, _paint)
    else:
        root.option_clear()
        walk(root, _restore)
        _state["orig"].clear()
    if not getattr(root, "_theme_bound", False):
        root.bind_class("Toplevel", "<Map>", _on_map, add="+")
        root._theme_bound = True
