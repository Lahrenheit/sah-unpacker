# -*- coding: utf-8 -*-
"""Recientes y favoritos de la ventana principal: los data.sah abiertos hace poco y, del data.sah abierto, los
archivos abiertos hace poco y los marcados como favoritos (se guardan en ~/.sah_tool_ui.json)."""
import os
import tkinter as tk

from ..i18n import tr
from ..archive import rec_display
from . import prefs

MAX_SAH, MAX_FILES = 8, 15


def _key(path):
    return os.path.normcase(os.path.abspath(path or ""))


def note_sah(path):
    lst = [p for p in prefs.get("recent_sah", []) if _key(p) != _key(path)]
    prefs.put("recent_sah", [path] + lst[:MAX_SAH - 1])


def note_file(sah, rec):
    if not sah or rec is None or rec.get("type") != 2:
        return
    d = prefs.get("recent_files", {})
    name = rec_display(rec)
    lst = [n for n in d.get(_key(sah), []) if n != name]
    d[_key(sah)] = [name] + lst[:MAX_FILES - 1]
    prefs.put("recent_files", d)


def favorites(sah):
    return prefs.get("favorites", {}).get(_key(sah), [])


def toggle_favorite(sah, rec):
    if not sah or rec is None:
        return
    d = prefs.get("favorites", {})
    name = rec_display(rec)
    lst = d.get(_key(sah), [])
    lst = [n for n in lst if n != name] if name in lst else lst + [name]
    d[_key(sah)] = lst
    prefs.put("favorites", d)


def show_menu(app, widget):
    sah = app.st.get("sah")
    m = tk.Menu(app.root, tearoff=0)
    sel = app.tree.selection()
    rec = app.st["rows"].get(sel[0]) if sel else None
    if sah and rec is not None:
        fav = rec_display(rec) in favorites(sah)
        m.add_command(label=tr("fv_remove" if fav else "fv_add", rec_display(rec)),
                      command=lambda: toggle_favorite(sah, rec))
        m.add_separator()
    if sah:
        favs = favorites(sah)
        m.add_command(label=tr("fv_favs"), state="disabled")
        for n in favs:
            m.add_command(label="★ " + n, command=lambda n=n: open_name(app, n))
        if not favs:
            m.add_command(label="  " + tr("fv_none"), state="disabled")
        rec_files = prefs.get("recent_files", {}).get(_key(sah), [])
        m.add_separator()
        m.add_command(label=tr("fv_recent_files"), state="disabled")
        for n in rec_files:
            m.add_command(label="   " + n, command=lambda n=n: open_name(app, n))
        if not rec_files:
            m.add_command(label="  " + tr("fv_none"), state="disabled")
        m.add_separator()
    m.add_command(label=tr("fv_recent_sah"), state="disabled")
    for p in prefs.get("recent_sah", []):
        m.add_command(label="   " + p, command=lambda p=p: app.cargar(p) if os.path.exists(p) else None,
                      state="normal" if os.path.exists(p) else "disabled")
    m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())


def open_name(app, name):
    """Elige el archivo en la lista y lo abre como con doble clic."""
    for iid, r in app.st["rows"].items():
        if r.get("type") == 2 and rec_display(r) == name:
            if not app.tree.exists(iid) and app.search_var.get():
                app.search_var.set("")          # la busqueda la ocultaba
            if app.tree.exists(iid):
                app.tree.selection_set(iid)
                app.tree.see(iid)
                try:
                    app.mirror_to_nav()
                except Exception:  # noqa
                    pass
            app.on_double()
            return
    from tkinter import messagebox
    messagebox.showinfo(tr("fv_title"), tr("fv_missing", name))
