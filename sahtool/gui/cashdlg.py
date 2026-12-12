# -*- coding: utf-8 -*-
"""Ventana "Producto" de Cash.SData (como el Cash Product de GX Studio): nombre, codigo, descripcion,
bolsa, precio, icono y los 24 items del paquete, con buscador de items de Item.SData."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show
from ..sdata.views import CASH_BAGS

SLOTS = 24


def item_names(sah, cache={}):  # noqa: B006 - cache a proposito (uno por data.sah)
    """{ItemID: nombre} desde item\\item.sdata del data.sah (vacio si no esta)."""
    if sah is None:
        return {}
    if id(sah) in cache and cache[id(sah)][0] is sah:
        return cache[id(sah)][1]
    out = {}
    try:
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        f = sah.folder_by_parts((b"", b"item"))
        e = f.find_file(b"item.sdata") if f is not None else None
        if e is not None:
            doc = SDataDoc("Item.SData", read_entry(sah, e, 1 << 30))
            for _m, r in doc.tables[0].rows:
                out[r["ItemType"] * 1000 + r["ItemTypeId"]] = show(r["Name"])
    except Exception:  # noqa
        out = {}
    cache.clear()
    cache[id(sah)] = (sah, out)
    return out


class ProductDialog:
    def __init__(self, editor, row, on_ok):
        self.ed, self.row, self.on_ok = editor, row, on_ok
        self.names = item_names(editor.sah)
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("cp_title"), show(row.get("ProductName", ""))))
        w.transient(editor.w)
        w.resizable(False, False)
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=(10, 4))
        self.icon_lbl = tk.Label(top, width=6, height=3, relief="groove")
        self.icon_lbl.grid(row=0, column=0, rowspan=2, padx=(0, 10))
        self.v = {}
        for r, (key, lab) in enumerate((("ProductName", "cp_name"), ("ProductCode", "cp_code"))):
            tk.Label(top, text=tr(lab)).grid(row=r, column=1, sticky="w")
            var = tk.StringVar(value=show(row.get(key, "")))
            tk.Entry(top, textvariable=var, width=46).grid(row=r, column=2, sticky="w", pady=2)
            self.v[key] = var
        tk.Label(w, text=tr("cp_desc")).pack(anchor="w", padx=10)
        self.desc = tk.Text(w, height=4, width=70, wrap="word")
        self.desc.insert("1.0", show(row.get("Description", "")))
        self.desc.pack(padx=10)
        mid = tk.Frame(w)
        mid.pack(fill="x", padx=10, pady=6)
        tk.Label(mid, text=tr("cp_bag")).pack(side="left")
        self.bag = ttk.Combobox(mid, state="readonly", width=18,
                                values=["%d · %s" % (i, n) for i, n in enumerate(CASH_BAGS)])
        b = row.get("Bag", 0)
        self.bag.set("%d · %s" % (b, CASH_BAGS[b]) if 0 <= b < len(CASH_BAGS) else str(b))
        self.bag.pack(side="left", padx=4)
        for key, lab in (("Cost", "cp_cost"), ("Icon", "cp_icon")):
            tk.Label(mid, text=tr(lab)).pack(side="left", padx=(12, 2))
            var = tk.StringVar(value=show(row.get(key, 0)))
            tk.Entry(mid, textvariable=var, width=10).pack(side="left")
            self.v[key] = var
        self.v["Icon"].trace_add("write", lambda *_: self.show_icon())
        grid = tk.LabelFrame(w, text=tr("cp_items"))
        grid.pack(padx=10, pady=4, fill="x")
        self.ids, self.counts, self.lbls = [], [], []
        items = row.get("Items", [])
        for i in range(SLOTS):
            col, r = divmod(i, 8)
            f = tk.Frame(grid)
            f.grid(row=r, column=col, padx=6, pady=1, sticky="w")
            tk.Label(f, text="#%d" % (i + 1), width=4, anchor="e").pack(side="left")
            iv = tk.StringVar(value=show(items[i]["ItemId"]) if i < len(items) else "0")
            cv = tk.StringVar(value=show(items[i]["Count"]) if i < len(items) else "0")
            e = tk.Entry(f, textvariable=iv, width=8, justify="right")
            e.pack(side="left")
            e.bind("<FocusIn>", lambda _e, i=i: setattr(self, "slot", i))
            tk.Entry(f, textvariable=cv, width=4, justify="right").pack(side="left", padx=2)
            lb = tk.Label(f, text="", width=18, anchor="w", fg="#555", font=("Segoe UI", 8))
            lb.pack(side="left")
            iv.trace_add("write", lambda *_a, i=i: self.show_name(i))
            self.ids.append(iv)
            self.counts.append(cv)
            self.lbls.append(lb)
            self.show_name(i)
        self.slot = 0
        bot = tk.Frame(w)
        bot.pack(fill="x", padx=10, pady=(4, 10))
        tk.Button(bot, text=tr("cp_browse"), command=self.browse).pack(side="left")
        tk.Button(bot, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bot, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right", padx=6)
        self.show_icon()
        w.grab_set()

    def show_name(self, i):
        try:
            iid = int(self.ids[i].get() or 0)
        except ValueError:
            self.lbls[i].config(text="?")
            return
        self.lbls[i].config(text=self.names.get(iid, "") if iid else "")

    def show_icon(self):
        try:
            icon = int(self.v["Icon"].get() or 0)
        except ValueError:
            return
        ppm = self.ed.icons.small_ppm("mall", icon, None, 32, (240, 240, 240))
        self._img = tk.PhotoImage(data=ppm, format="PPM") if ppm else None
        self.icon_lbl.config(image=self._img or "", width=36 if self._img else 6, height=36 if self._img else 3)

    def browse(self):
        """Buscador de items: elegir uno lo pone en la casilla activa."""
        if not self.names:
            messagebox.showinfo(tr("cp_title"), tr("cp_noitems"), parent=self.w)
            return
        d = tk.Toplevel(self.w)
        d.title(tr("cp_browse"))
        d.transient(self.w)
        q = tk.StringVar()
        tk.Entry(d, textvariable=q, width=40).pack(fill="x", padx=8, pady=6)
        lb = tk.Listbox(d, width=60, height=20)
        lb.pack(fill="both", expand=True, padx=8)
        items = sorted(self.names.items())

        def refresh(*_):
            s = q.get().strip().lower()
            lb.delete(0, "end")
            for iid, nm in items:
                if not s or s in nm.lower() or s in str(iid):
                    lb.insert("end", "%6d  %s" % (iid, nm))
                    if lb.size() >= 2000:
                        break
        q.trace_add("write", refresh)
        refresh()

        def pick(_e=None):
            sel = lb.curselection()
            if not sel:
                return
            iid = lb.get(sel[0]).split()[0]
            self.ids[self.slot].set(iid)
            if self.counts[self.slot].get() in ("", "0"):
                self.counts[self.slot].set("1")
            self.slot = min(SLOTS - 1, self.slot + 1)
            d.destroy()
        lb.bind("<Double-1>", pick)
        tk.Button(d, text=tr("cp_use"), command=pick).pack(pady=6)

    def ok(self):
        row = self.row
        try:
            for key in ("ProductName", "ProductCode"):
                set_value(row, (key,), "str", self.v[key].get())
            set_value(row, ("Description",), "str", self.desc.get("1.0", "end-1c"))
            set_value(row, ("Bag",), "u32", self.bag.get().split()[0])
            set_value(row, ("Cost",), "u32", self.v["Cost"].get() or "0")
            set_value(row, ("Icon",), "u32", self.v["Icon"].get() or "0")
            for i in range(min(SLOTS, len(row["Items"]))):
                set_value(row, ("Items", i, "ItemId"), "u32", self.ids[i].get() or "0")
                set_value(row, ("Items", i, "Count"), "u8", self.counts[i].get() or "0")
        except (ValueError, KeyError) as e:
            messagebox.showerror(tr("cp_title"), str(e), parent=self.w)
            return
        self.w.destroy()
        self.on_ok(row)


__all__ = ["ProductDialog", "item_names", "get"]
