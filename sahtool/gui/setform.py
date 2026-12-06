# -*- coding: utf-8 -*-
"""Ventana de un set (SetItem.SData), como la de GX Studio: las 13 piezas con su nombre e icono, elegidas con el
buscador de items, y el texto del bonus por cantidad de piezas puestas (Synergies: N = con N piezas)."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show, set_value, get
from .formdlg import Lookups


class SetForm:
    def __init__(self, editor, t, row, on_ok):
        self.ed, self.t, self.row, self.on_ok = editor, t, row, on_ok
        self.cols = {c[0]: c for c in t.cols}
        self.look = Lookups(editor.sah, editor.doc)
        self.items = self.look._load("item", "Item.SData", "item")
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("st_title"), show(row.get("Name"))))
        w.transient(editor.w)
        w.geometry("1060x720")
        top = tk.Frame(w, padx=10, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="Index:").pack(side="left")
        self.v_index = tk.StringVar(value=show(row.get("Index")))
        tk.Entry(top, textvariable=self.v_index, width=6).pack(side="left", padx=(2, 12))
        tk.Label(top, text=tr("ie_f_name")).pack(side="left")
        self.v_name = tk.StringVar(value=show(row.get("Name")))
        tk.Entry(top, textvariable=self.v_name, width=48).pack(side="left", padx=2)
        if not self.items:
            tk.Label(top, text=tr("st_noitems"), fg="#b05a00").pack(side="left", padx=10)
        body = tk.PanedWindow(w, orient="horizontal", sashwidth=6)
        body.pack(fill="both", expand=True, padx=10)
        # piezas
        left = tk.LabelFrame(body, text=tr("st_pieces"), padx=6, pady=4)
        body.add(left, minsize=430)
        self.pv = []          # (type var, id var, name label, icon label)
        self._imgs = {}
        for i in range(13):
            it = row["Items"][i]
            tv, iv = tk.StringVar(value=str(it["Type"])), tk.StringVar(value=str(it["TypeId"]))
            tk.Label(left, text="%d" % (i + 1), width=3, anchor="e").grid(row=i, column=0)
            ic = tk.Label(left, width=2)
            ic.grid(row=i, column=1, padx=2)
            tk.Entry(left, textvariable=tv, width=4).grid(row=i, column=2)
            tk.Entry(left, textvariable=iv, width=5).grid(row=i, column=3, padx=2)
            nm = tk.Label(left, text="", anchor="w", width=30)
            nm.grid(row=i, column=4, sticky="w")
            tk.Button(left, text="…", width=2, command=lambda i=i: self.pick(i)).grid(row=i, column=5, padx=2)
            tk.Button(left, text="✕", width=2, command=lambda i=i: self.clear(i)).grid(row=i, column=6)
            self.pv.append((tv, iv, nm, ic))
            for v in (tv, iv):
                v.trace_add("write", lambda *_, i=i: self._show(i))
            self._show(i)
        tk.Label(left, text=tr("st_pieces_hint"), fg="#666", wraplength=420, justify="left").grid(
            row=14, column=0, columnspan=7, sticky="w", pady=(8, 0))
        # bonus
        right = tk.LabelFrame(body, text=tr("st_bonus"), padx=6, pady=4)
        body.add(right)
        cv = tk.Canvas(right, highlightthickness=0)
        sb = ttk.Scrollbar(right, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(cv)
        cv.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        self.syn = []
        for i in range(13):
            tk.Label(inner, text=tr("st_with", i + 1), font=("Segoe UI", 9, "bold"), anchor="w").grid(
                row=i * 2, column=0, sticky="w", pady=(4, 0))
            tx = tk.Text(inner, height=3, width=52, font=("Segoe UI", 9), wrap="word")
            val = show(row["Synergies"][i]["Synergy"])
            tx.insert("1.0", "" if val.strip() == "0" else val)
            tx.grid(row=i * 2 + 1, column=0, sticky="we")
            self.syn.append((tx, val))
        bar = tk.Frame(w, padx=10, pady=8)
        bar.pack(fill="x")
        tk.Label(bar, text=tr("st_hint0"), fg="#666").pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right",
                                                                                                    padx=6)
        w.bind("<Escape>", lambda _e: w.destroy())

    def _show(self, i):
        tv, iv, nm, ic = self.pv[i]
        try:
            t, d = int(tv.get() or 0), int(iv.get() or 0)
        except ValueError:
            nm.config(text="?", fg="#b22")
            return
        if not t and not d:
            nm.config(text="—", fg="#999")
            ic.config(image="", width=2)
            return
        name = self.items.get((t, d))
        nm.config(text=name or tr("st_missing"), fg="#222" if name else "#b22")
        try:
            png = self.ed.icons.item(t, next((r.get("Icon", 0) for _m, r in self._item_rows() if
                                              r.get("ItemType") == t and r.get("ItemTypeId") == d), 0), 16)
        except Exception:  # noqa
            png = None
        if png:
            self._imgs[i] = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
            ic.config(image=self._imgs[i], width=16)
        else:
            ic.config(image="", width=2)

    def _item_rows(self):
        rows = getattr(self, "_rows", None)
        if rows is None:
            rows = []
            try:
                from ..imaging import read_entry
                from ..sdata.formats import SDataDoc
                from .tools import _entry_of
                e = _entry_of(self.ed.sah, "Item\\Item.SData") if self.ed.sah is not None else None
                if e is not None:
                    rows = SDataDoc("Item.SData", read_entry(self.ed.sah, e, 1 << 30)).tables[0].rows
            except Exception:  # noqa
                rows = []
            self._rows = rows
        return rows

    def clear(self, i):
        self.pv[i][0].set("0")
        self.pv[i][1].set("0")

    def pick(self, i):
        """Buscador de items (nombre, tipo o ID)."""
        d = tk.Toplevel(self.w)
        d.title(tr("ie_f_enh_find"))
        d.transient(self.w)
        d.geometry("520x420")
        q = tk.StringVar()
        top = tk.Frame(d)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("search")).pack(side="left")
        e = tk.Entry(top, textvariable=q)
        e.pack(side="left", fill="x", expand=True, padx=4)
        tv = ttk.Treeview(d, columns=("t", "i", "n"), show="headings", selectmode="browse")
        for c, txt, wd in (("t", "Type", 50), ("i", "TypeId", 60), ("n", tr("tl_col_name"), 320)):
            tv.heading(c, text=txt, anchor="w")
            tv.column(c, width=wd, anchor="w", stretch=c == "n")
        tv.pack(fill="both", expand=True, padx=8)
        allit = sorted(self.items.items())

        def fill(*_):
            s = q.get().strip().lower()
            tv.delete(*tv.get_children())
            n = 0
            for (t, d_), name in allit:
                if not name or name.startswith("?"):
                    continue
                if s and s not in name.lower() and s != str(t) and s != "%d %d" % (t, d_):
                    continue
                tv.insert("", "end", iid="%d_%d" % (t, d_), values=(t, d_, name))
                n += 1
                if n >= 3000:
                    break

        def ok(_e=None):
            sel = tv.selection()
            if sel:
                t, d_ = sel[0].split("_")
                self.pv[i][0].set(t)
                self.pv[i][1].set(d_)
                d.destroy()
        q.trace_add("write", fill)
        tv.bind("<Double-1>", ok)
        tk.Button(d, text="OK", width=10, command=ok).pack(pady=6)
        fill()
        e.focus_set()

    def ok(self):
        r = self.row
        plan = []
        try:
            for col, txt in (("Index", self.v_index.get()), ("Name", self.v_name.get())):
                lab, path, typ = self.cols[col]
                if txt != show(get(r, path)):
                    plan.append((path, typ, txt))
            for i, (tv, iv, _n, _ic) in enumerate(self.pv):
                for col, v in (("Items%d.Type" % (i + 1), tv.get()), ("Items%d.TypeId" % (i + 1), iv.get())):
                    lab, path, typ = self.cols[col]
                    if str(int(v or 0)) != show(get(r, path)):
                        plan.append((path, typ, str(int(v or 0))))
            for i, (tx, old) in enumerate(self.syn):
                new = tx.get("1.0", "end-1c")
                if not new.strip():
                    new = "0" if old.strip() == "0" or not old.strip() else ""
                if new != old:
                    lab, path, typ = self.cols["Synergies%d" % (i + 1)]
                    plan.append((path, typ, new))
            probe = {}
            for path, typ, v in plan:
                from ..sdata.schema import Text, is_text
                probe["v"] = Text(b"", "cp1252") if is_text(typ) else 0
                set_value(probe, ("v",), typ, v)
        except (ValueError, KeyError) as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        for path, typ, v in plan:
            set_value(r, path, typ, v)
        self.w.destroy()
        self.on_ok(r, bool(plan))
