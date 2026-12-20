# -*- coding: utf-8 -*-
"""Tema claro / oscuro / del sistema. Tk no tiene temas globales para los widgets clasicos, asi que se recorre cada
ventana y se cambian los colores claros por oscuros (guardando los originales para volver). Ademas, en modo oscuro:
  - cada widget nuevo se pinta al crearse, y los colores que se le ponen despues (.config(fg=...)) se adaptan;
  - los colores de las etiquetas de los textos y las listas (tag_configure) y los dibujos de los Canvas se aclaran
    u oscurecen para que se lean.
Los widgets ttk (listas, pestanas, combos) usan un estilo "clam" oscuro. «Sistema» sigue el modo de Windows
(Configuracion > Personalizacion > Colores) y se revisa cada minuto.
La eleccion se guarda en ~/.sah_tool_theme ("light", "dark" o "system")."""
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


MODES = ("light", "dark", "system")


def load_mode():
    try:
        with open(CFG, encoding="utf-8") as fh:
            m = fh.read().strip()
            return m if m in MODES else "light"
    except OSError:
        return "light"


def load():
    """True si hay que arrancar en oscuro (segun el modo guardado)."""
    return effective(load_mode())


def save_mode(mode):
    try:
        with open(CFG, "w", encoding="utf-8") as fh:
            fh.write(mode if mode in MODES else "light")
    except OSError:
        pass


def save(dark):
    save_mode("dark" if dark else "light")


def system_dark():
    """True si el sistema esta en modo oscuro (Windows: AppsUseLightTheme = 0; macOS: AppleInterfaceStyle Dark;
    Linux: GTK_THEME o gsettings con «dark»)."""
    import os
    import sys
    try:
        if sys.platform.startswith("win"):
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            import subprocess
            r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True,
                               timeout=3)
            return "dark" in r.stdout.lower()
        if "dark" in os.environ.get("GTK_THEME", "").lower():
            return True
        import subprocess
        r = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"], capture_output=True,
                           text=True, timeout=3)
        return "dark" in r.stdout.lower()
    except Exception:  # noqa - sin forma de saberlo: claro
        return False


def effective(mode):
    return mode == "dark" or (mode == "system" and system_dark())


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
            if lum < 0.6:
                new = _lighter(base)               # el mismo color, mas claro (rojo -> rojo claro, gris -> claro)
        elif opt == "disabledforeground":
            new = "#777"
        if new is not None:
            opts.append((opt, new))
    for opt, val in opts:
        try:
            _ORIG["configure"](w, **{opt: val})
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
                _ORIG["configure"](w, **{opt: val})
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


# ------------------------------------------------------------------ colores puestos despues (modo oscuro)
_ORIG = {"configure": tk.Misc.configure}
ALIASES = {"fg": "foreground", "bg": "background"}
COLOR_OPTS = ("background", "foreground", "activebackground", "activeforeground", "selectcolor", "insertbackground",
              "highlightbackground", "disabledforeground", "selectbackground", "troughcolor")


def _dark_text(color):
    """Color de texto que se lea sobre fondo oscuro."""
    lum = _lum(_state["root"], color) if _state["root"] is not None else None
    if lum is None:
        return color
    if lum < 0.45:
        return _lighter(color)
    return color


def _dark_fill(color):
    """Fondo claro -> oscuro (los colores medios y oscuros quedan)."""
    lum = _lum(_state["root"], color) if _state["root"] is not None else None
    if lum is None or lum <= 0.8:
        return color
    try:
        r, g, b = _state["root"].winfo_rgb(color)
    except tk.TclError:
        return color
    # el mismo tono, muy oscuro (un rosado claro queda bordo oscuro, un amarillo claro queda oliva oscuro)
    k = 0.22
    return "#%02x%02x%02x" % (int(r / 257 * k + 20), int(g / 257 * k + 20), int(b / 257 * k + 22))


def _lighter(color):
    """Aclara un color oscuro conservando el tono: el negro y los grises van al texto claro, los colores se
    llevan hacia el blanco hasta que se leen."""
    try:
        r, g, b = (x / 257.0 for x in _state["root"].winfo_rgb(color))
    except tk.TclError:
        return FG
    if max(r, g, b) - min(r, g, b) < 24:            # gris
        return FG if max(r, g, b) < 90 else "#b4b4b4"
    for _ in range(12):
        if 0.299 * r + 0.587 * g + 0.114 * b >= 150:
            break
        r, g, b = r + (255 - r) * 0.2, g + (255 - g) * 0.2, b + (255 - b) * 0.2
    return "#%02x%02x%02x" % (int(r), int(g), int(b))


def _patched_configure(self, cnf=None, **kw):
    if _state["dark"] and (cnf or kw):
        if isinstance(cnf, dict):
            kw = dict(cnf, **kw)
            cnf = None
        if kw:
            try:
                keys = self.keys()
            except tk.TclError:
                keys = ()
            out = {}
            for k, v in kw.items():
                opt = ALIASES.get(k, k)
                if opt in COLOR_OPTS and opt in keys and isinstance(v, str) and v:
                    _state["orig"][(str(self), opt)] = v       # el color claro de verdad, para volver
                    out[k] = v
                    continue
                out[k] = v
            res = _ORIG["configure"](self, cnf, **out)
            if any(ALIASES.get(k, k) in COLOR_OPTS for k in out):
                _paint(self)
            return res
    return _ORIG["configure"](self, cnf, **kw)


def _tag_kw(kw):
    if not _state["dark"]:
        return kw
    kw = dict(kw)
    for k in ("foreground", "fg"):
        if isinstance(kw.get(k), str) and kw[k]:
            kw[k] = _dark_text(kw[k])
    for k in ("background", "bg"):
        if isinstance(kw.get(k), str) and kw[k]:
            kw[k] = _dark_fill(kw[k])
    return kw


def _wrap_tag(orig):
    def tag_configure(self, tagName, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw = dict(cnf, **kw)
            cnf = None
        return orig(self, tagName, cnf, **_tag_kw(kw))
    return tag_configure


def _canvas_kw(item_type, kw):
    if not _state["dark"]:
        return kw
    kw = dict(kw)
    if item_type == "text":
        if isinstance(kw.get("fill"), str) and kw["fill"]:
            kw["fill"] = _dark_text(kw["fill"])
        elif "fill" not in kw:
            kw["fill"] = FG
    else:
        if isinstance(kw.get("fill"), str) and kw["fill"]:
            kw["fill"] = _dark_fill(kw["fill"])
        if isinstance(kw.get("outline"), str) and kw["outline"]:
            o = kw["outline"]
            lum = _lum(_state["root"], o) if _state["root"] is not None else None
            if lum is not None and lum < 0.3:
                kw["outline"] = "#8a8f98"
    return kw


_ORIG_CANVAS_CREATE = tk.Canvas._create
_ORIG_INIT = tk.BaseWidget.__init__


def _patched_create(self, itemType, args, kw):
    if _state["dark"]:
        if args and isinstance(args[-1], dict):
            args = args[:-1] + (_canvas_kw(itemType, args[-1]),)
        kw = _canvas_kw(itemType, kw)
    return _ORIG_CANVAS_CREATE(self, itemType, args, kw)


def _patched_init(self, master, widgetName, cnf={}, kw={}, extra=()):  # noqa: B006 - firma de tkinter
    _ORIG_INIT(self, master, widgetName, cnf, kw, extra)
    if _state["dark"] and not isinstance(self, tk.Toplevel) and not widgetName.startswith("ttk::"):
        try:
            _paint(self)
        except tk.TclError:
            pass


def _install():
    if getattr(tk, "_sah_theme_hooks", False):
        return
    tk._sah_theme_hooks = True
    tk.Misc.configure = tk.Misc.config = _patched_configure
    tk.Text.tag_configure = tk.Text.tag_config = _wrap_tag(tk.Text.tag_configure)
    ttk.Treeview.tag_configure = _wrap_tag(ttk.Treeview.tag_configure)
    tk.Canvas._create = _patched_create
    tk.BaseWidget.__init__ = _patched_init


def watch_system(root, mode_getter, on_change):
    """En modo «Sistema», revisar cada minuto si Windows cambio de claro a oscuro (o al reves)."""
    def tick():
        try:
            if mode_getter() == "system":
                dark = system_dark()
                if dark != _state["dark"]:
                    on_change(dark)
        finally:
            root.after(60000, tick)
    root.after(60000, tick)


def _on_map(e):
    if _state["dark"] and isinstance(e.widget, tk.Toplevel):
        walk(e.widget, _paint)


def apply(root, dark):
    """Cambia el tema de todas las ventanas abiertas (y de las que se abran)."""
    _install()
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
