# -*- coding: utf-8 -*-
"""Cambios en masa en el Item.SData: elegir items por filtro (tipo, nivel, faccion, clase, set, nombre) y aplicar
una formula a un campo (+10 %, x2, +5, =100...). Vista previa de antes / despues; se guarda en el data.sah (queda en
el Historial de cambios) y arma el SQL para PS_GameDefs.dbo.Items."""
import re
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show, RANGES

FIRST = ("Attack", "AttackAdd", "Def", "Resist", "Hp", "Sp", "Mp", "Str", "Dex", "Rec", "Int", "Wis", "Luc",
         "BuyPrice", "SellPrice", "MinLevel", "ReqStr", "ReqDex", "ReqRec", "ReqInt", "ReqWis", "ReqLuc", "Quality",
         "Slot", "Speed", "Exp", "Range", "AttackTime", "Count", "Duration", "Grade", "Drop")
SKIP = {"ItemType", "ItemTypeId", "Model", "Icon"}


def parse_change(text):
    """'+10%' '-5 %' 'x2' '*1.5' '+5' '-3' '=100' -> funcion(valor) -> valor nuevo (float). ValueError si no se
    entiende."""
    t = text.strip().replace(",", ".").replace(" ", "").lower()
    m = re.fullmatch(r"([+-])(\d+(?:\.\d+)?)%", t)
    if m:
        f = float(m.group(2)) / 100.0
        return (lambda v: v * (1 + f)) if m.group(1) == "+" else (lambda v: v * (1 - f))
    m = re.fullmatch(r"[x*](\d+(?:\.\d+)?)", t)
    if m:
        f = float(m.group(1))
        return lambda v: v * f
    m = re.fullmatch(r"([+-])(\d+(?:\.\d+)?)", t)
    if m:
        f = float(m.group(2)) * (1 if m.group(1) == "+" else -1)
        return lambda v: v + f
    m = re.fullmatch(r"=(\d+(?:\.\d+)?)", t)
    if m:
        f = float(m.group(1))
        return lambda v: f
    raise ValueError(text)


def parse_types(text):
    """'' -> None (todos); '1,2,45-65' -> set."""
    t = text.replace(" ", "")
    if not t:
        return None
    out = set()
    for part in t.split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def compute(rows, field, typ, fn, only_nonzero=True, rounding="round"):
    """[(fila, antes, despues)] (despues ya ajustado al rango del campo; sin las que no cambian)."""
    lo, hi = RANGES.get(typ, (0, 2 ** 31 - 1))
    out = []
    for r in rows:
        v = r.get(field, 0)
        if not isinstance(v, (int, float)):
            continue
        if only_nonzero and not v:
            continue
        n = fn(float(v))
        if typ != "f32":
            n = int(n + 0.5) if rounding == "round" else int(n) if rounding == "down" else int(-(-n // 1))
            n = max(lo, min(hi, n))
        if n != v:
            out.append((r, v, n))
    return out


class MassEdit:
    def __init__(self, app):
        from .tools import _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        self.app = app
        title = tr("be2_title")
        s = app.st.get("s")
        if s is None:
            messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
            return
        self.entry = _entry_of(s, "Item\\Item.SData")
        if self.entry is None:
            messagebox.showinfo(title, tr("ci_no_file", "Item\\Item.SData"), parent=app.root)
            return
        self.doc = SDataDoc("Item.SData", read_entry(s, self.entry, 1 << 30))
        self.sets = set()
        se = _entry_of(s, "Item\\SetItem.SData")
        if se is not None:
            try:
                sd = SDataDoc("SetItem.SData", read_entry(s, se, 1 << 30))
                for _m, r in sd.tables[0].rows:
                    for it in r.get("Items", []) or []:
                        if it.get("Type"):
                            self.sets.add((it.get("Type"), it.get("TypeId")))
            except Exception:  # noqa - sin sets
                pass
        cols = self.doc.tables[0].cols
        self.types = {c[0]: c[2] for c in cols}
        nums = [c[0] for c in cols if c[2] in RANGES or c[2] == "f32"]
        self.fields = [f for f in FIRST if f in nums] + sorted(f for f in nums if f not in FIRST and f not in SKIP)
        w = self.w = tk.Toplevel(app.root)
        w.title(title)
        w.geometry("1000x640")
        tk.Label(w, text=tr("be2_hint"), fg="#555", anchor="w", justify="left", wraplength=960).pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.LabelFrame(w, text=tr("be2_filter"), padx=6, pady=4)
        f.pack(fill="x", padx=10)
        self.v = {k: tk.StringVar() for k in ("types", "lv_from", "lv_to", "name", "change")}
        self.v["lv_from"].set("0")
        self.v["lv_to"].set("999")
        tk.Label(f, text=tr("be2_types")).grid(row=0, column=0, sticky="w")
        tk.Entry(f, textvariable=self.v["types"], width=24).grid(row=0, column=1, sticky="w")
        tk.Label(f, text=tr("be2_level")).grid(row=0, column=2, sticky="w", padx=(12, 0))
        tk.Entry(f, textvariable=self.v["lv_from"], width=5).grid(row=0, column=3)
        tk.Label(f, text="–").grid(row=0, column=4)
        tk.Entry(f, textvariable=self.v["lv_to"], width=5).grid(row=0, column=5)
        tk.Label(f, text=tr("tl_col_name")).grid(row=0, column=6, sticky="w", padx=(12, 0))
        tk.Entry(f, textvariable=self.v["name"], width=18).grid(row=0, column=7, sticky="w")
        from ..sdata import views
        tk.Label(f, text=tr("ie_f_faction")).grid(row=1, column=0, sticky="w")
        self.faction = ttk.Combobox(f, state="readonly", width=22,
                                    values=[tr("hc_all")] + ["%d · %s" % x for x in enumerate(views.FACTIONS)])
        self.faction.current(0)
        self.faction.grid(row=1, column=1, sticky="w")
        tk.Label(f, text=tr("be2_class")).grid(row=1, column=2, sticky="w", padx=(12, 0))
        self.cls = ttk.Combobox(f, state="readonly", width=20, values=[tr("hc_all")] + list(views.CLASS_FIELDS))
        self.cls.current(0)
        self.cls.grid(row=1, column=3, columnspan=3, sticky="w")
        self.only_set = tk.IntVar()
        tk.Checkbutton(f, text=tr("be2_only_set"), variable=self.only_set).grid(row=1, column=6, columnspan=2,
                                                                                sticky="w", padx=(12, 0))
        g = tk.LabelFrame(w, text=tr("be2_change"), padx=6, pady=4)
        g.pack(fill="x", padx=10, pady=4)
        tk.Label(g, text=tr("be2_field")).grid(row=0, column=0, sticky="w")
        self.field = ttk.Combobox(g, state="readonly", width=18, values=self.fields)
        self.field.current(0)
        self.field.grid(row=0, column=1, sticky="w")
        tk.Label(g, text=tr("be2_formula")).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.v["change"].set("+10%")
        tk.Entry(g, textvariable=self.v["change"], width=10).grid(row=0, column=3, sticky="w")
        tk.Label(g, text=tr("be2_formula_hint"), fg="#555").grid(row=0, column=4, sticky="w", padx=6)
        self.rounding = ttk.Combobox(g, state="readonly", width=16,
                                     values=[tr("be2_round"), tr("be2_down"), tr("be2_up")])
        self.rounding.current(0)
        self.rounding.grid(row=1, column=1, sticky="w", pady=(4, 0))
        tk.Label(g, text=tr("be2_rounding")).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.nonzero = tk.IntVar(value=1)
        tk.Checkbutton(g, text=tr("be2_nonzero"), variable=self.nonzero).grid(row=1, column=2, columnspan=3,
                                                                              sticky="w", padx=(12, 0))
        tk.Button(g, text=tr("be2_preview"), font=("MS Sans Serif", 9, "bold"), command=self.preview).grid(
            row=0, column=5, rowspan=2, padx=12)
        cols = ("type", "id", "name", "lv", "before", "after")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=14)
        for c, txt, wd in (("type", tr("wm_type"), 60), ("id", "Id", 60), ("name", tr("tl_col_name"), 360),
                           ("lv", "Lv", 60), ("before", tr("be2_before"), 120), ("after", tr("be2_after"), 120)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        self.tv.pack(fill="both", expand=True, padx=10)
        self.apply_btn = tk.Button(bar, text=tr("be2_apply"), state="disabled", command=self.apply)
        self.apply_btn.pack(side="left")
        self.sql = tk.IntVar(value=1)
        tk.Checkbutton(bar, text=tr("ci_sql"), variable=self.sql).pack(side="left", padx=8)
        self.info = tk.Label(bar, text="", fg="#555", anchor="w")
        self.info.pack(side="left", padx=8)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.result = []

    def chosen(self):
        from .itemwizard import is_placeholder
        types = parse_types(self.v["types"].get())
        lo = int(self.v["lv_from"].get() or 0)
        hi = int(self.v["lv_to"].get() or 99999)
        name = self.v["name"].get().strip().lower()
        fac = self.faction.current() - 1
        cls = self.cls.get() if self.cls.current() > 0 else None
        out = []
        for _m, r in self.doc.tables[0].rows:
            if is_placeholder(r):
                continue
            if types is not None and r.get("ItemType") not in types:
                continue
            if not lo <= r.get("MinLevel", 0) <= hi:
                continue
            if name and name not in show(r.get("Name", "")).lower():
                continue
            if fac >= 0 and r.get("Country") != fac:
                continue
            if cls and not r.get(cls):
                continue
            if self.only_set.get() and (r.get("ItemType"), r.get("ItemTypeId")) not in self.sets:
                continue
            out.append(r)
        return out

    def preview(self):
        title = self.w.title()
        try:
            fn = parse_change(self.v["change"].get())
            rows = self.chosen()
        except ValueError as e:
            messagebox.showinfo(title, tr("be2_bad", e), parent=self.w)
            return
        field = self.field.get()
        rnd = ("round", "down", "up")[self.rounding.current()]
        self.result = compute(rows, field, self.types.get(field, "u32"), fn, bool(self.nonzero.get()), rnd)
        self.tv.delete(*self.tv.get_children())
        for k, (r, a, b) in enumerate(self.result):
            self.tv.insert("", "end", iid=str(k), values=(r.get("ItemType"), r.get("ItemTypeId"),
                                                          show(r.get("Name", "")), r.get("MinLevel"), a, b))
        self.info.config(text=tr("be2_count", len(rows), len(self.result)))
        self.apply_btn.config(state="normal" if self.result else "disabled")

    def apply(self):
        title = self.w.title()
        if not self.result or self.app.readonly(title):
            return
        field = self.field.get()
        what = "%s %s (%d items)" % (field, self.v["change"].get().strip(), len(self.result))
        if not messagebox.askyesno(title, tr("be2_q", what), parent=self.w):
            return
        for r, _a, b in self.result:
            r[field] = b
        script = None
        if self.sql.get():
            from ..sdata import sql
            ids = {id(r) for r, _a, _b in self.result}
            script = sql.generate(self.doc, [(m, x) for m, x in self.doc.tables[0].rows if id(x) in ids], "upsert")
        from .sdata_editor import save_many_into_sah
        root, app = self.app.root, self.app
        n = len(self.result)
        self.result = []
        self.apply_btn.config(state="disabled")

        def after(_t=None):
            messagebox.showinfo(title, tr("be2_done", n), parent=root)
            if script:
                from .scriptdlg import ScriptDialog
                ScriptDialog(root, tr("be2_sql_title", what), script, "cambios_en_masa.sql", tr("wm_sql_note"))
            from .tools import offer_patch
            offer_patch(app, root)
        save_many_into_sah(app, [(self.entry, self.doc.to_bytes())], tr("be2_title") + ": " + what, after=after)
