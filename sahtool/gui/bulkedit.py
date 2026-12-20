# -*- coding: utf-8 -*-
"""Edicion masiva del editor de SData: elegir filas (las visibles de la pestana o las elegidas, mas hasta 3
condiciones) y cambiar una columna en todas: = valor, + / - / x / dividido (numeros), o reemplazar / agregar
texto. Vista previa antes de aplicar; se puede deshacer con Ctrl+Z."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show, is_text, RANGES

COND_OPS = ("=", "≠", ">", "<", "≥", "≤", "contiene")
NUM_OPS = ("=", "+", "-", "×", "÷")
TXT_OPS = ("=", "reemplazar", "al principio", "al final")


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def match(value, op, want):
    s = show(value)
    if op == "contiene":
        return want.lower() in s.lower()
    a, b = _num(s), _num(want)
    if a is None or b is None:
        return {"=": s == want, "≠": s != want}.get(op, False)
    return {"=": a == b, "≠": a != b, ">": a > b, "<": a < b, "≥": a >= b, "≤": a <= b}[op]


def new_value(old, typ, op, val, val2=""):
    """Texto del valor nuevo (para set_value). Levanta ValueError si no se puede."""
    if is_text(typ):
        s = show(old)
        if op == "=":
            return val
        if op == "reemplazar":
            return s.replace(val, val2)
        if op == "al principio":
            return val + s
        return s + val
    if op == "=":
        return val
    a, b = _num(show(old)), _num(val)
    if b is None:
        raise ValueError("'%s' no es un numero" % val)
    r = {"+": a + b, "-": a - b, "×": a * b, "÷": a / b if b else None}[op]
    if r is None:
        raise ValueError("division por 0")
    if typ == "f32":
        return repr(r)
    r = int(round(r))
    lo, hi = RANGES[typ]
    return str(max(lo, min(hi, r)))          # se ajusta al rango del campo


class BulkEdit:
    def __init__(self, ed):
        self.ed = ed
        i, t, tv = ed.current()
        self.t, self.tv = t, tv
        self.cols = [c for c in t.cols]
        labels = [c[0] for c in self.cols]
        w = self.w = tk.Toplevel(ed.w)
        w.title(tr("be_title"))
        w.transient(ed.w)
        w.geometry("900x600")
        tk.Label(w, text=tr("be_hint"), justify="left", wraplength=860, fg="#555").pack(fill="x", padx=10, pady=(10, 4))
        sc = tk.Frame(w)
        sc.pack(fill="x", padx=10)
        self.scope = tk.StringVar(value="sel" if tv.selection() else "vis")
        self.all_ids = ed.visible_ids(i) if hasattr(ed, "visible_ids") else list(tv.get_children())
        tk.Radiobutton(sc, text=tr("be_visible", len(self.all_ids)), variable=self.scope, value="vis",
                       command=self.preview).pack(side="left")
        tk.Radiobutton(sc, text=tr("be_selected", len(tv.selection())), variable=self.scope, value="sel",
                       command=self.preview).pack(side="left", padx=12)
        cf = tk.LabelFrame(w, text=tr("be_conds"), padx=6, pady=4)
        cf.pack(fill="x", padx=10, pady=6)
        self.conds = []
        for r in range(3):
            cv, ov, vv = tk.StringVar(), tk.StringVar(value="="), tk.StringVar()
            ttk.Combobox(cf, textvariable=cv, values=[""] + labels, width=26, state="readonly").grid(row=r, column=0,
                                                                                                    padx=2, pady=2)
            ttk.Combobox(cf, textvariable=ov, values=COND_OPS, width=9, state="readonly").grid(row=r, column=1, padx=2)
            tk.Entry(cf, textvariable=vv, width=24).grid(row=r, column=2, padx=2)
            self.conds.append((cv, ov, vv))
        af = tk.LabelFrame(w, text=tr("be_action"), padx=6, pady=4)
        af.pack(fill="x", padx=10)
        self.acol, self.aop, self.aval, self.aval2 = tk.StringVar(), tk.StringVar(value="="), tk.StringVar(), \
            tk.StringVar()
        cb = ttk.Combobox(af, textvariable=self.acol, values=labels, width=26, state="readonly")
        cb.grid(row=0, column=0, padx=2)
        cb.bind("<<ComboboxSelected>>", lambda e: self._ops())
        self.op_cb = ttk.Combobox(af, textvariable=self.aop, values=NUM_OPS, width=12, state="readonly")
        self.op_cb.grid(row=0, column=1, padx=2)
        tk.Entry(af, textvariable=self.aval, width=24).grid(row=0, column=2, padx=2)
        self.lbl2 = tk.Label(af, text="→")
        self.e2 = tk.Entry(af, textvariable=self.aval2, width=20)
        tk.Button(af, text=tr("be_preview"), command=self.preview).grid(row=0, column=5, padx=8)
        self.aop.trace_add("write", lambda *_: self._ops(False))
        self.info = tk.Label(w, text="", anchor="w", justify="left")
        self.info.pack(fill="x", padx=10, pady=(6, 0))
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        self.pv = ttk.Treeview(fr, columns=("r", "n", "o", "v"), show="headings")
        for c, txt, wd in (("r", "#", 60), ("n", tr("tl_col_name"), 260), ("o", tr("be_old"), 200),
                           ("v", tr("be_new"), 200)):
            self.pv.heading(c, text=txt, anchor="w")
            self.pv.column(c, width=wd, anchor="w")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.pv.yview)
        self.pv.configure(yscrollcommand=sb.set)
        self.pv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.btn = tk.Button(bar, text=tr("be_apply"), font=("MS Sans Serif", 9, "bold"), command=self.apply,
                             state="disabled")
        self.btn.pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.plan = []

    def _col(self, label):
        return next((c for c in self.cols if c[0] == label), None)

    def _ops(self, reset=True):
        c = self._col(self.acol.get())
        txt = c is not None and is_text(c[2])
        if reset:
            self.op_cb.config(values=TXT_OPS if txt else NUM_OPS)
            self.aop.set("=")
        if txt and self.aop.get() == "reemplazar":
            self.lbl2.grid(row=0, column=3)
            self.e2.grid(row=0, column=4, padx=2)
        else:
            self.lbl2.grid_remove()
            self.e2.grid_remove()

    def rows(self):
        ids = self.tv.selection() if self.scope.get() == "sel" else self.all_ids
        out = []
        conds = [(self._col(c.get()), o.get(), v.get()) for c, o, v in self.conds if c.get()]
        for iid in ids:
            meta, row = self.t.rows[int(iid)]
            if all(match(get(row, col[1]), op, val) for col, op, val in conds):
                out.append((int(iid), meta, row))
        return out

    def preview(self):
        self.pv.delete(*self.pv.get_children())
        self.plan = []
        col = self._col(self.acol.get())
        if col is None:
            self.info.config(text=tr("be_pick_col"), fg="#b22")
            self.btn.config(state="disabled")
            return
        bad = 0
        for n, meta, row in self.rows():
            old = get(row, col[1])
            try:
                new = new_value(old, col[2], self.aop.get(), self.aval.get(), self.aval2.get())
            except (ValueError, KeyError, TypeError):
                bad += 1
                continue
            if new == show(old):
                continue
            self.plan.append((row, new))
            if len(self.plan) <= 2000:
                name = next((show(row[k]) for k in ("Name", "MobName", "ProductName") if k in row), "")
                self.pv.insert("", "end", values=(n, name, show(old), new))
        self.info.config(text=tr("be_count", len(self.plan)) + (("  " + tr("be_bad", bad)) if bad else ""),
                         fg="#1a5e1a" if self.plan else "#555")
        self.btn.config(state="normal" if self.plan else "disabled")

    def apply(self):
        col = self._col(self.acol.get())
        if not self.plan or col is None:
            return
        if not messagebox.askyesno(self.w.title(), tr("be_confirm", len(self.plan), col[0]), parent=self.w):
            return
        ed = self.ed
        snap = ed.snapshot()
        errors = []
        for row, new in self.plan:
            try:
                set_value(row, col[1], col[2], new)
                ed.modified.add(id(row))
                ed.changed_ever.add(id(row))
            except ValueError as e:
                errors.append(str(e))
        ed.push_doc(snap)
        ed.fill_all()
        ed.update_status()
        self.w.destroy()
        msg = tr("be_done", len(self.plan) - len(errors))
        if errors:
            msg += "\n" + tr("be_bad", len(errors)) + "\n" + "\n".join(errors[:8])
        messagebox.showinfo(tr("be_title"), msg, parent=ed.w)
