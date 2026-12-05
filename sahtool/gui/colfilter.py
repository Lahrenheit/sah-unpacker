# -*- coding: utf-8 -*-
"""Filtro por columna como el de shStudio: columna + condicion + valor (o rango "entre").
Hasta 2 condiciones a la vez (Y). Se usa en las tablas de .SData y de .MON / .ITM / .MLT."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr

OPS = ("=", "≠", ">", "≥", "<", "≤", "contains", "starts", "between")


def _num(s):
    s = str(s).split(" · ")[0].strip()
    try:
        return float(s)
    except ValueError:
        return None


def check(cell, op, a, b=""):
    """True si la celda cumple la condicion. Compara como numero si los dos lados son numeros."""
    cell_s = str(cell)
    if op in ("contains", "starts"):
        c, v = cell_s.lower(), a.lower()
        return v in c if op == "contains" else c.startswith(v) or c.split(" · ")[-1].startswith(v)
    x, y = _num(cell_s), _num(a)
    if op == "between":
        y2 = _num(b)
        if x is None or y is None or y2 is None:
            return False
        lo, hi = min(y, y2), max(y, y2)
        return lo <= x <= hi
    if x is not None and y is not None:
        left, right = x, y
    else:
        left, right = cell_s.strip().lower(), a.strip().lower()
        if op in ("=", "≠"):            # "3 · Combat" = "Combat" tambien vale
            same = left == right or left.split(" · ")[-1] == right
            return same if op == "=" else not same
    return {"=": left == right, "≠": left != right, ">": left > right, "≥": left >= right,
            "<": left < right, "≤": left <= right}[op]


class ColumnFilter:
    """Barra de filtro. on_change() se llama (con un poco de espera) al cambiar algo."""

    def __init__(self, parent, on_change, rows=2):
        self.on_change = on_change
        self.frame = tk.Frame(parent)
        self.columns = []
        self.conds = []
        self._job = None
        names = [tr("cf_op_" + o) if o in ("contains", "starts", "between") else o for o in OPS]
        self._op_names = dict(zip(names, OPS))
        tk.Label(self.frame, text=tr("cf_filter")).pack(side="left")
        for n in range(rows):
            if n:
                tk.Label(self.frame, text=tr("cf_and")).pack(side="left", padx=(6, 2))
            col, op, a, b = tk.StringVar(), tk.StringVar(value="="), tk.StringVar(), tk.StringVar()
            cb = ttk.Combobox(self.frame, textvariable=col, width=16, state="readonly")
            cb.pack(side="left", padx=(4, 1))
            ttk.Combobox(self.frame, textvariable=op, values=names, width=10, state="readonly").pack(side="left",
                                                                                                    padx=1)
            tk.Entry(self.frame, textvariable=a, width=10).pack(side="left", padx=1)
            e2 = tk.Entry(self.frame, textvariable=b, width=7)
            e2.pack(side="left", padx=1)
            self.conds.append((col, op, a, b, cb, e2))
            for v in (col, op, a, b):
                v.trace_add("write", lambda *_: self._changed())
            op.trace_add("write", lambda *_: self._show_b())
        tk.Button(self.frame, text=tr("cf_clear"), command=self.clear).pack(side="left", padx=(6, 0))
        self._show_b()

    def _show_b(self):
        for _col, op, _a, _b, _cb, e2 in self.conds:
            e2.config(state="normal" if self._op_names.get(op.get()) == "between" else "disabled")

    def set_columns(self, names):
        names = [str(n) for n in names]
        if names == self.columns:
            return
        self.columns = names
        vals = [""] + names
        for col, _op, _a, _b, cb, _e2 in self.conds:
            cb.config(values=vals)
            if col.get() not in names:
                col.set("")

    def clear(self):
        for col, op, a, b, _cb, _e2 in self.conds:
            col.set("")
            op.set("=")
            a.set("")
            b.set("")

    def _changed(self):
        if self._job is not None:
            try:
                self.frame.after_cancel(self._job)
            except tk.TclError:
                pass
        self._job = self.frame.after(250, self._fire)

    def _fire(self):
        self._job = None
        self.on_change()

    def active(self):
        out = []
        for col, op, a, b, _cb, _e2 in self.conds:
            c = col.get()
            o = self._op_names.get(op.get(), op.get())
            if c and c in self.columns and a.get().strip():
                out.append((self.columns.index(c), o, a.get().strip(), b.get().strip()))
        return out

    def match(self, values, conds=None):
        """values = valores de la fila en el orden de las columnas."""
        for ci, o, a, b in (self.active() if conds is None else conds):
            if ci >= len(values) or not check(values[ci], o, a, b):
                return False
        return True
