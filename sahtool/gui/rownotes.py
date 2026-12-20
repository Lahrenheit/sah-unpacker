# -*- coding: utf-8 -*-
"""Comentarios por fila: una nota tuya en cualquier item, NPC, mision, monstruo... ("lo cambie por el evento de
Navidad", "falta probar"). Se guardan en ~/.sah_tool_row_notes.json por archivo (cliente y servidor aparte) y
por la clave de la fila (ItemID, NPC, Id de mision...), asi siguen en su fila aunque se agreguen otras.
En la tabla las filas con comentario salen en verde; la busqueda tambien encuentra el texto del comentario."""
import json
import os
import time
import tkinter as tk
from tkinter import messagebox

from ..i18n import tr
from ..sdata.rowkeys import key_text, row_key, row_name
from ..errlog import cfg_path as _cfg_path

FILE = _cfg_path(".sah_tool_row_notes.json")
_CACHE = {"mtime": None, "data": {}}


def _load():
    try:
        m = os.path.getmtime(FILE)
    except OSError:
        return {}
    if _CACHE["mtime"] != m:
        try:
            with open(FILE, encoding="utf-8") as fh:
                d = json.load(fh)
            _CACHE.update(mtime=m, data=d if isinstance(d, dict) else {})
        except Exception:  # noqa
            _CACHE.update(mtime=m, data={})
    return _CACHE["data"]


def _save(d):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, FILE)
    _CACHE["mtime"] = None


def file_key(ed):
    return "%s|%s" % (ed.origin or "client", ed.name.lower())


def notes_map(ed):
    """{clave de fila: {"t": texto, "d": fecha}} del archivo del editor."""
    return _load().get(file_key(ed), {})


def key(ed, table, meta, row, n):
    return key_text(row_key(ed.doc.kind, table.title, meta, row, n))


def selected(ed):
    i, t, tv = ed.current()
    sel = tv.selection()
    if not sel:
        return None
    n = int(sel[0])
    meta, row = t.rows[n]
    return t, n, meta, row


def edit(ed):
    """Ctrl+K: escribir / cambiar / borrar el comentario de la fila elegida."""
    s = selected(ed)
    if s is None:
        messagebox.showinfo(tr("rn_title"), tr("sel_item"), parent=ed.w)
        return
    t, n, meta, row = s
    k = key(ed, t, meta, row, n)
    cur = notes_map(ed).get(k, {}).get("t", "")
    d = tk.Toplevel(ed.w)
    d.title("%s — %s" % (tr("rn_title"), row_name(row) or "#%d" % n))
    d.transient(ed.w)
    d.geometry("460x240")
    tk.Label(d, text=tr("rn_hint"), anchor="w", fg="#555").pack(fill="x", padx=10, pady=(8, 2))
    tx = tk.Text(d, height=6, wrap="word", font=("Segoe UI", 10))
    tx.pack(fill="both", expand=True, padx=10)
    tx.insert("1.0", cur)
    tx.focus_set()

    def save(text):
        data = _load()
        fk = file_key(ed)
        notes = dict(data.get(fk, {}))
        if text:
            notes[k] = {"t": text, "d": time.strftime("%Y-%m-%d %H:%M"), "n": row_name(row), "tab": t.title}
        else:
            notes.pop(k, None)
        data = dict(data)
        if notes:
            data[fk] = notes
        else:
            data.pop(fk, None)
        try:
            _save(data)
        except OSError as e:
            messagebox.showerror(tr("rn_title"), str(e), parent=d)
            return
        d.destroy()
        ed.fill_current()
        ed.w.after(300, lambda: ed.trees[ed.current()[0]].exists(str(n)) and (
            ed.trees[ed.current()[0]].selection_set(str(n)), ed.trees[ed.current()[0]].see(str(n))))
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=10, pady=8)
    tk.Button(bar, text=tr("rn_save"), font=("MS Sans Serif", 9, "bold"),
              command=lambda: save(tx.get("1.0", "end").strip())).pack(side="left")
    if cur:
        tk.Button(bar, text=tr("rn_delete"), command=lambda: save("")).pack(side="left", padx=6)
    tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
    d.bind("<Escape>", lambda _e: d.destroy())
    d.bind("<Control-Return>", lambda _e: save(tx.get("1.0", "end").strip()))


def list_all(ed):
    """Todos los comentarios del archivo; doble clic va a la fila."""
    from .tools import ResultsWindow, _select_hit
    notes = notes_map(ed)
    where = {}
    for ti, t in enumerate(ed.doc.tables):
        for n, (meta, row) in enumerate(t.rows):
            k = key(ed, t, meta, row, n)
            if k in notes:
                where[k] = (t.title, n, row_name(row))
    rows = []
    for k, v in notes.items():
        title, n, nm = where.get(k, (v.get("tab", ""), "-", v.get("n", "")))
        rows.append((title, n, nm, v.get("t", "").replace("\n", " · "), v.get("d", "")))
    rows.sort(key=lambda r: (r[0], r[1] if isinstance(r[1], int) else 1 << 30))

    def go(r):
        if isinstance(r[1], int) or str(r[1]).isdigit():
            _select_hit(ed, (ed.name, r[0], int(r[1])))
    ResultsWindow(ed.w, "%s — %s" % (tr("rn_list"), ed.name),
                  [(tr("tl_col_tab"), 120), ("#", 60), (tr("tl_col_name"), 220), (tr("rn_title"), 420),
                   (tr("rt_date"), 120)], rows, on_open=go, info=tr("rn_list_info", len(rows)))
