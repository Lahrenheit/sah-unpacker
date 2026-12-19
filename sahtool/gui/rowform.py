# -*- coding: utf-8 -*-
"""Base para las ventanas armadas a mano de una fila de SData (misiones, monstruos): cada control queda atado a
una columna; Aceptar valida todo sobre una copia y recien despues cambia la fila (como la ventana generica)."""
from copy import deepcopy
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show, is_text


def _flat(v):
    if isinstance(v, dict):
        return {k: _flat(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_flat(x) for x in v]
    return show(v)


class RowForm:
    def __init__(self, editor, table, row, on_ok, title, parent=None, size="1000x720"):
        self.ed, self.t, self.row, self.on_ok = editor, table, row, on_ok
        self.before = deepcopy(row)
        self.cols = {c[0]: (c[1], c[2]) for c in table.cols}
        self.bound = {}            # columna -> funcion que devuelve el texto a guardar
        w = self.w = tk.Toplevel(parent or editor.w)
        w.title(title)
        w.transient(parent or editor.w)
        w.geometry(size)
        self._imgs = {}

    # ------------------------------------------------------------ controles atados a columnas
    def has(self, name):
        return name in self.cols

    def value(self, name, default=0):
        if name not in self.cols:
            return default
        try:
            return get(self.row, self.cols[name][0])
        except (KeyError, IndexError, TypeError):
            return default

    def var(self, name):
        """StringVar de la columna (se guarda al aceptar)."""
        v = tk.StringVar(value=show(self.value(name, "")))
        if name in self.cols:
            self.bound[name] = v.get
        return v

    def entry(self, parent, name, width=8, **kw):
        v = self.var(name)
        e = tk.Entry(parent, textvariable=v, width=width, justify=kw.pop("justify", "right"), **kw)
        e.var = v
        if name not in self.cols:
            e.config(state="disabled")
        return e

    def text(self, parent, name, height=4, width=60):
        t = tk.Text(parent, height=height, width=width, wrap="word", font=("Segoe UI", 9), undo=True)
        raw = show(self.value(name, ""))
        cr = "\r" in raw and "\n" not in raw          # el juego corta renglones con \r solo: se ven como renglones
        t.insert("1.0", raw.replace("\r", "\n") if cr else raw)
        if name in self.cols:
            self.bound[name] = (lambda t=t: t.get("1.0", "end-1c").replace("\n", "\r")) if cr else \
                (lambda t=t: t.get("1.0", "end-1c"))
        else:
            t.config(state="disabled")
        return t

    def combo(self, parent, name, choices, width=28):
        """Combobox "n · texto"; se puede escribir un numero que no este en la lista."""
        cur = self.value(name, 0)
        vals = ["%d · %s" % (k, v) for k, v in sorted(choices.items())]
        cb = ttk.Combobox(parent, values=vals, width=width)
        cb.set("%d · %s" % (cur, choices[cur]) if cur in choices else str(cur))
        if name in self.cols:
            self.bound[name] = lambda cb=cb: cb.get().split("·")[0].strip()
        else:
            cb.config(state="disabled")
        return cb

    def check(self, parent, name, text):
        v = tk.IntVar(value=1 if self.value(name, 0) else 0)
        c = tk.Checkbutton(parent, text=text, variable=v)
        if name in self.cols:
            self.bound[name] = lambda v=v: str(v.get())
        else:
            c.config(state="disabled")
        return c

    def keep(self, key, img):
        """Guarda la referencia de una imagen mostrada (si no, Tk la borra)."""
        self._imgs[key] = img
        return img

    # ------------------------------------------------------------ aceptar
    def _write(self, row):
        for name, fn in self.bound.items():
            path, typ = self.cols[name]
            txt = fn()
            try:
                if show(get(row, path)) == (txt if is_text(typ) else txt.strip()):
                    continue
                set_value(row, path, typ, txt)
            except ValueError as e:
                raise ValueError("%s: %s" % (name, e))

    def apply(self):
        try:
            self._write(deepcopy(self.row))           # primero sobre una copia: si algo falla no cambia nada
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        self._write(self.row)
        return True

    def changed(self):
        return _flat(self.row) != _flat(self.before)

    def finish(self):
        if self.changed():
            self.on_ok(self.row, True)

    def ok(self):
        if not self.apply():
            return
        self.w.destroy()
        self.finish()

    def all_fields(self):
        from .formdlg import FormDialog
        if not self.apply():
            return
        self.w.destroy()
        self.finish()
        FormDialog(self.ed, self.t, self.row, self.on_ok, title="%s · %s" % (self.ed.doc.kind, self.t.title))

    def buttons(self):
        bar = tk.Frame(self.w)
        bar.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        tk.Button(bar, text=tr("npc_all_fields"), command=self.all_fields).pack(side="left")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=self.w.destroy).pack(side="right", padx=6)
        self.w.bind("<Escape>", lambda _e: self.w.destroy())
        return bar
