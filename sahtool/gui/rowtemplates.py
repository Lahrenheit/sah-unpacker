# -*- coding: utf-8 -*-
"""Plantillas de filas (NPC, misiones, items, ...): guardar una fila con un nombre y crear filas nuevas desde ella.

Se guardan en ~/.sah_tool_row_templates.json por tipo de SData y pestana (por ejemplo "NpcQuest|Merchants"),
asi una plantilla de mercader solo aparece en la pestana de mercaderes. Los textos se guardan como bytes
(sirven igual en cliente y servidor: el cifrado es del archivo, no de la fila). Al crear desde una plantilla
el ID se cambia por el siguiente libre si ya esta usado."""
import json
import os
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from ..i18n import tr
from ..sdata.schema import Text, show
from ..errlog import cfg_path as _cfg_path

FILE = _cfg_path(".sah_tool_row_templates.json")
ID_KEYS = re.compile(r"^(Id|ID|NpcTypeId|QuestId|QuestID|MobId|SkillId|ProductCode)$")


def _load():
    try:
        with open(FILE, encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except Exception:  # noqa
        return {}


def _save(d):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, FILE)


def encode(v):
    if isinstance(v, Text):
        return {"__text__": v.raw.hex()}
    if isinstance(v, (bytes, bytearray)):
        return {"__bytes__": bytes(v).hex()}
    if isinstance(v, dict):
        return {k: encode(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [encode(x) for x in v]
    return v


def decode(v, like):
    """Valor guardado -> valor de fila, con la forma de 'like' (la fila nueva) para saber el tipo y el idioma."""
    if isinstance(v, dict) and "__text__" in v:
        enc = like.enc if isinstance(like, Text) else "cp1252"
        t = Text(bytes.fromhex(v["__text__"]), enc)
        if isinstance(like, Text):
            t._orig = like._orig             # mismo terminador que el original de este archivo
        return t
    if isinstance(v, dict) and "__bytes__" in v:
        return bytes.fromhex(v["__bytes__"])
    if isinstance(v, dict):
        lk = like if isinstance(like, dict) else {}
        return {k: decode(x, lk.get(k)) for k, x in v.items()}
    if isinstance(v, list):
        lk = like if isinstance(like, list) and like else [None]
        return [decode(x, lk[min(i, len(lk) - 1)]) for i, x in enumerate(v)]
    return v


def _shape(v):
    """Forma de una fila (claves y tipos) para no meter una plantilla de otro formato/episodio."""
    if isinstance(v, dict) and ("__text__" in v):
        return "T"
    if isinstance(v, Text):
        return "T"
    if isinstance(v, dict):
        return tuple(sorted((k, _shape(x)) for k, x in v.items()))
    if isinstance(v, list):
        return ("L", _shape(v[0]) if v else None)
    return "N" if isinstance(v, (int, float)) and not isinstance(v, bool) else type(v).__name__


def key_of(ed, table):
    return "%s|%s" % (ed.doc.kind, table.title)


def templates(ed, table):
    return _load().get(key_of(ed, table), [])


def save_row(ed):
    i, t, tv = ed.current()
    sel = tv.selection()
    if not sel:
        messagebox.showinfo(tr("rt_title"), tr("sel_item"), parent=ed.w)
        return
    meta, row = t.rows[int(sel[0])]
    name = simpledialog.askstring(tr("rt_title"), tr("rt_name_q"), parent=ed.w,
                                  initialvalue=show(row.get("Name", row.get("MobName", ""))) or "")
    if not name:
        return
    d = _load()
    lst = d.setdefault(key_of(ed, t), [])
    lst[:] = [x for x in lst if x.get("name") != name]
    lst.append({"name": name, "date": time.strftime("%Y-%m-%d %H:%M"), "row": encode(row)})
    try:
        _save(d)
    except OSError as e:
        messagebox.showerror(tr("rt_title"), str(e), parent=ed.w)
        return
    ed.status.config(text=tr("rt_saved", name, t.title))


def _free_ids(new, lst):
    """Si el ID de la fila nueva ya lo usa otra, poner el siguiente libre."""
    for k, v in list(new.items()):
        if ID_KEYS.match(k) and isinstance(v, int) and not isinstance(v, bool):
            used = {r.get(k) for r in lst if r is not new}
            if v in used:
                new[k] = max([x for x in used if isinstance(x, int)] + [0]) + 1


def create_from(ed, tpl):
    i, t, tv = ed.current()
    if not t.growable or not t.rows:
        messagebox.showinfo(tr("rt_title"), tr("sd_fixed_rows"), parent=ed.w)
        return None
    sel = tv.selection()
    base = int(sel[0]) if sel else len(t.rows) - 1
    if _shape(tpl["row"]) != _shape(t.rows[base][1]):
        messagebox.showerror(tr("rt_title"), tr("rt_shape"), parent=ed.w)
        return None
    snap = ed.snapshot()
    try:
        new = ed.doc.duplicate(t, base)
        keep = {k: new[k] for k in ("ItemTypeId",) if k in new}  # el Item ya recibio un lugar libre
        vals = decode(tpl["row"], new)
        for k in list(new.keys()):
            if k in vals:
                new[k] = vals[k]
        new.update(keep)
        lst = t.rows[base][0].get("list") or []
        _free_ids(new, lst)
        ed.doc.rebuild_tables()
    except Exception as e:  # noqa
        ed._apply(snap)
        ed.fill_all()
        messagebox.showerror(tr("rt_title"), "%s: %s" % (type(e).__name__, e), parent=ed.w)
        return None
    ed.push_doc(snap)
    ed.modified.add(id(new))
    ed.changed_ever.add(id(new))
    ed.fill_all()
    t = ed.doc.tables[ed.tabs[i][0]]
    for n, (m, r) in enumerate(t.rows):
        if r is new:
            ed.select_later(i, n)
    ed.status.config(text=tr("rt_created", tpl["name"]))
    return new


class TemplatePicker:
    """Lista de plantillas de la pestana actual: Crear / Borrar."""

    def __init__(self, ed):
        self.ed = ed
        i, t, tv = ed.current()
        self.key = key_of(ed, t)
        w = self.w = tk.Toplevel(ed.w)
        w.title("%s — %s" % (tr("rt_title"), t.title))
        w.transient(ed.w)
        w.geometry("520x380")
        tk.Label(w, text=tr("rt_hint"), justify="left", anchor="w", wraplength=500, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10)
        self.t = ttk.Treeview(fr, columns=("n", "d"), show="headings", height=10, selectmode="browse")
        self.t.heading("n", text=tr("tl_col_name"), anchor="w")
        self.t.heading("d", text=tr("rt_date"), anchor="w")
        self.t.column("n", width=330)
        self.t.column("d", width=140)
        self.t.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.t.bind("<Double-1>", lambda _e: self.create())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("rt_create"), font=("MS Sans Serif", 9, "bold"), command=self.create).pack(side="left")
        tk.Button(bar, text=tr("rt_delete"), command=self.delete).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="right")
        w.bind("<Escape>", lambda _e: w.destroy())
        self.fill()

    def items(self):
        return _load().get(self.key, [])

    def fill(self):
        self.t.delete(*self.t.get_children())
        for n, x in enumerate(self.items()):
            self.t.insert("", "end", iid=str(n), values=(x.get("name", ""), x.get("date", "")))
        if not self.items():
            self.t.insert("", "end", iid="none", values=(tr("rt_none"), ""))

    def chosen(self):
        sel = self.t.selection()
        if not sel or sel[0] == "none":
            return None
        lst = self.items()
        n = int(sel[0])
        return lst[n] if n < len(lst) else None

    def create(self):
        tpl = self.chosen()
        if tpl is not None and create_from(self.ed, tpl) is not None:
            self.w.destroy()

    def delete(self):
        tpl = self.chosen()
        if tpl is None or not messagebox.askyesno(tr("rt_title"), tr("rt_del_q", tpl["name"]), parent=self.w):
            return
        d = _load()
        d[self.key] = [x for x in d.get(self.key, []) if x.get("name") != tpl["name"]]
        try:
            _save(d)
        except OSError as e:
            messagebox.showerror(tr("rt_title"), str(e), parent=self.w)
        self.fill()
