# -*- coding: utf-8 -*-
"""Ventana "Mercader" de NpcQuest.SData (como el Merchant Editor de GX Studio): nombre, tipo, a quien
le vende, mensaje de bienvenida, items que vende y lista de items disponibles para agregar."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import set_value, show

MERCHANT_TYPES = {0: "Generic Merchant", 1: "Weapon Merchant", 2: "Protection Merchant", 3: "Accessory Merchant",
                  4: "Liquid Medicine Merchant", 5: "Professional Trader", 6: "Riding Merchant",
                  7: "Mantle Merchant", 8: "Badge Merchant", 9: "Bank Teller", 10: "Gold Bar Merchant",
                  11: "EP6 Merchant", 15: "Professional Blacksmith", 16: "Professional Blacksmith (reward)",
                  100: "Etin Manager", 101: "Etin Seller", 117: "Auction Board", 200: "PvP Quests"}
SELL_TO = {0: "Any", 1: "Light", 2: "Fury"}
TYPE_NAMES = {1: "1-Hand Swords", 2: "2-Hand Swords", 3: "1-Hand Axes", 4: "2-Hand Axes", 5: "Dual Swords",
              6: "Spears", 7: "1-Hand Blunt", 8: "2-Hand Blunt", 9: "Reverse Swords", 10: "Daggers",
              11: "Javelins", 12: "Staffs", 13: "Bows", 14: "Crossbows", 15: "Knuckles", 16: "Helmets",
              17: "Upper Armor", 18: "Lower Armor", 19: "Shields", 20: "Gloves", 21: "Boots", 22: "Rings",
              23: "Necklaces", 24: "Capes", 25: "Consumables", 30: "Lapis", 40: "Bracelets", 42: "Mounts"}


def item_table(sah):
    """{(tipo, id): (nombre, nivel)} desde Item.SData del data.sah."""
    return {k: (v[0], v[1]) for k, v in item_info(sah).items()}


def item_info(sah, cache={}):  # noqa: B006 - un data.sah a la vez
    """{(tipo, id): (nombre, nivel, compra, venta, Country)} desde Item.SData."""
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
                out[(r["ItemType"], r["ItemTypeId"])] = (
                    show(r["Name"]), r.get("MinLevel", 0), r.get("BuyPrice", 0), r.get("SellPrice", 0),
                    r.get("Country", 6))
    except Exception:  # noqa
        out = {}
    cache.clear()
    cache[id(sah)] = (sah, out)
    return out


def side_of(country):
    """Country del item -> 1 Luz, 2 Furia, 0 las dos."""
    return 1 if country in (0, 1, 2) else 2 if country in (3, 4, 5) else 0


def side_label(s):
    return {0: tr("we_light") + "/" + tr("we_dark"), 1: tr("we_light"), 2: tr("we_dark")}[s]


class MerchantDialog:
    """Editor de la tienda: arrastrar items entre las listas (o dentro de la lista para ordenarlos), con nivel,
    precio y faccion a la vista. Marca en rojo los de otra faccion, en naranja los repetidos y en amarillo los
    de precio 0 o que el NPC compra mas caro de lo que vende."""

    def __init__(self, editor, row, on_ok):
        self.ed, self.row, self.on_ok = editor, row, on_ok
        self.items = item_info(editor.sah)
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("mq_title"), show(row["Name"])))
        w.transient(editor.w)
        w.geometry("1260x680")
        left = tk.Frame(w)
        left.pack(side="left", fill="both", expand=True, padx=(10, 4), pady=10)
        mid = tk.Frame(w)
        mid.pack(side="left", fill="y", pady=10)
        right = tk.Frame(w)
        right.pack(side="left", fill="both", expand=True, padx=(4, 10), pady=10)

        g = tk.Frame(left)
        g.pack(fill="x")
        tk.Label(g, text=tr("cp_name")).grid(row=0, column=0, sticky="w")
        self.name = tk.StringVar(value=show(row["Name"]))
        tk.Entry(g, textvariable=self.name, width=40).grid(row=0, column=1, sticky="we", pady=2)
        tk.Label(g, text=tr("mq_type")).grid(row=1, column=0, sticky="w")
        self.mtype = ttk.Combobox(g, state="readonly", width=34,
                                  values=["%d · %s" % kv for kv in MERCHANT_TYPES.items()])
        mt = row.get("MerchantType", 0)
        self.mtype.set("%d · %s" % (mt, MERCHANT_TYPES.get(mt, "?")))
        self.mtype.grid(row=1, column=1, sticky="w", pady=2)
        tk.Label(g, text=tr("mq_sell")).grid(row=2, column=0, sticky="w")
        self.sell = ttk.Combobox(g, state="readonly", width=12, values=["%d · %s" % kv for kv in SELL_TO.items()])
        f = row.get("Faction", 0)
        self.sell.set("%d · %s" % (f, SELL_TO.get(f, "?")))
        self.sell.grid(row=2, column=1, sticky="w", pady=2)
        self.sell.bind("<<ComboboxSelected>>", lambda _e: self.check())
        # cara y modelo del NPC (como la ventana de los demas NPC)
        from .npcform import NpcAssets, FACE, _photo
        self.na = NpcAssets.of(editor.sah)
        tk.Label(g, text=tr("npc_model")).grid(row=3, column=0, sticky="w")
        mf = tk.Frame(g)
        mf.grid(row=3, column=1, sticky="w", pady=2)
        n_models = max(len(self.na.models), row.get("Model", 0) + 1)
        self.model = ttk.Combobox(mf, width=34, values=[self.na.model_label(i) for i in range(n_models)])
        self.model.set(self.na.model_label(row.get("Model", 0)))
        self.model.pack(side="left")
        tk.Button(mf, text=">>", width=3, command=self.view_3d).pack(side="left", padx=4)
        self.face = tk.Label(g, width=FACE, height=FACE, relief="sunken", bd=1)
        self.face.grid(row=0, column=2, rowspan=4, sticky="ne", padx=(12, 0))

        def face(_e=None):
            m = self._model_id()
            png = self.na.face_png(m) if m is not None else None
            self._img = _photo(png) if png else None
            self.face.config(image=self._img or "", text="" if png else tr("npc_no_face"),
                             width=FACE if png else 9, height=FACE if png else 4)
        self.model.bind("<<ComboboxSelected>>", face)
        self.model.bind("<FocusOut>", face)
        face()
        tk.Label(left, text=tr("mq_welcome")).pack(anchor="w", pady=(6, 0))
        self.welcome = tk.Text(left, height=3, wrap="word")
        self.welcome.insert("1.0", show(row["WelcomeMessage"]))
        self.welcome.pack(fill="x")
        tk.Label(left, text=tr("mq_sold"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w", pady=(8, 0))
        self.sold = self._tree(left)
        for c, col in (("other", "#ffd6d6"), ("dup", "#ffe2b8"), ("money", "#fff6b0")):
            self.sold.tag_configure(c, background=col)
        for it in row["Items"]:
            self._add_sold(it["ItemType"], it["ItemTypeId"])
        bt = tk.Frame(left)
        bt.pack(fill="x", pady=4)
        tk.Button(bt, text=tr("mq_remove"), command=self.remove).pack(side="left")
        tk.Button(bt, text="↑", width=3, command=lambda: self.move(-1)).pack(side="left", padx=(8, 2))
        tk.Button(bt, text="↓", width=3, command=lambda: self.move(1)).pack(side="left")
        tk.Button(bt, text=tr("mq_sort"), command=self.sort_sold).pack(side="left", padx=8)
        self.warn = tk.Label(left, text="", anchor="w", justify="left", fg="#9a2020", wraplength=540)
        self.warn.pack(fill="x")

        tk.Button(mid, text="<<", width=4, command=self.add).pack(expand=True)

        top = tk.Frame(right)
        top.pack(fill="x")
        tk.Label(top, text=tr("mq_avail2"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w")
        tk.Label(top, text="Type:").pack(side="left")
        types = sorted({t for t, _ in self.items})
        self.ftype = ttk.Combobox(top, state="readonly", width=24,
                                  values=[tr("sd_tab_all")] + ["%d · %s" % (t, TYPE_NAMES.get(t, "")) for t in types])
        self.ftype.set(tr("sd_tab_all"))
        self.ftype.pack(side="left", padx=4)
        self.ftype.bind("<<ComboboxSelected>>", lambda _e: self.fill_avail())
        lv = tk.Frame(right)
        lv.pack(fill="x", pady=(4, 0))
        tk.Label(lv, text=tr("mq_levels")).pack(side="left")
        self.lv_min, self.lv_max = tk.StringVar(), tk.StringVar()
        for v in (self.lv_min, self.lv_max):
            e = tk.Entry(lv, textvariable=v, width=5)
            e.pack(side="left", padx=2)
            v.trace_add("write", lambda *_: self.fill_avail())
        self.only_side = tk.BooleanVar(value=True)
        tk.Checkbutton(lv, text=tr("mq_only_side"), variable=self.only_side,
                       command=self.fill_avail).pack(side="left", padx=10)
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill_avail())
        tk.Entry(right, textvariable=self.q).pack(fill="x", pady=4)
        self.avail = self._tree(right)
        self.avail.bind("<Double-1>", lambda _e: self.add())
        self.fill_avail()
        bot = tk.Frame(left)
        bot.pack(fill="x", side="bottom")
        tk.Button(bot, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right")
        tk.Button(bot, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
        if not self.items:
            tk.Label(right, text=tr("cp_noitems"), fg="#9a2020", wraplength=380, justify="left").pack(anchor="w")
        self._drag = None
        for tv in (self.sold, self.avail):
            tv.bind("<ButtonPress-1>", self._press, add="+")
            tv.bind("<B1-Motion>", self._motion, add="+")
            tv.bind("<ButtonRelease-1>", self._release, add="+")
        self.check()
        w.grab_set()

    def _tree(self, parent):
        f = tk.Frame(parent)
        f.pack(fill="both", expand=True)
        cols = (("t", "Type", 44, "e"), ("i", "ID", 44, "e"), ("n", tr("tl_col_name"), 190, "w"),
                ("lv", tr("we_level"), 46, "e"), ("pr", tr("we_price"), 80, "e"), ("f", tr("mq_side"), 70, "w"))
        tv = ttk.Treeview(f, columns=[c[0] for c in cols], show="headings", selectmode="extended")
        for c, lab, wd, an in cols:
            tv.heading(c, text=lab)
            tv.column(c, width=wd, anchor=an, stretch=c == "n")
        sb = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    def _vals(self, t, i):
        nm, lv, buy, _sell, c = self.items.get((t, i), ("", "", "", "", 6))
        return (t, i, nm, lv, "{:,}".format(buy) if isinstance(buy, int) else buy, side_label(side_of(c)))

    def _add_sold(self, t, i, index="end"):
        self.sold.insert("", index, values=self._vals(t, i))

    def merchant_side(self):
        try:
            return int(self.sell.get().split()[0])
        except (ValueError, IndexError):
            return 0

    def fill_avail(self):
        self.avail.delete(*self.avail.get_children())
        sel = self.ftype.get()
        ft = int(sel.split()[0]) if sel and sel[0].isdigit() else None
        q = self.q.get().strip().lower()
        ms = self.merchant_side()

        def num(v):
            try:
                return int(v.get())
            except (ValueError, tk.TclError):
                return None
        a, b = num(self.lv_min), num(self.lv_max)
        n = 0
        for (t, i), (nm, lv, _buy, _sell, c) in sorted(self.items.items()):
            if ft is not None and t != ft:
                continue
            if q and q not in nm.lower() and q != str(t * 1000 + i):
                continue
            if nm.startswith("?") or not nm.strip():
                continue
            if self.only_side.get() and ms and side_of(c) not in (0, ms):
                continue
            if (a is not None and (lv or 0) < a) or (b is not None and (lv or 0) > b):
                continue
            self.avail.insert("", "end", values=self._vals(t, i))
            n += 1
            if n >= 3000:
                break

    def check(self):
        """Colores y avisos de la lista de lo que vende."""
        ms = self.merchant_side()
        seen, other, dup, money = {}, 0, 0, 0
        for iid in self.sold.get_children():
            t, i = (int(x) for x in self.sold.item(iid, "values")[:2])
            nm, _lv, buy, sell, c = self.items.get((t, i), ("", 0, 0, 0, 6))
            tags = ()
            if (t, i) in seen:
                tags, dup = ("dup",), dup + 1
            elif ms and side_of(c) not in (0, ms):
                tags, other = ("other",), other + 1
            elif self.items and (not buy or (sell or 0) > buy):
                tags, money = ("money",), money + 1
            seen[(t, i)] = True
            self.sold.item(iid, tags=tags)
        msg = [tr("mq_count", len(self.sold.get_children()))]
        if other:
            msg.append(tr("mq_w_other", other, SELL_TO.get(ms, "")))
        if dup:
            msg.append(tr("mq_w_dup", dup))
        if money:
            msg.append(tr("mq_w_money", money))
        self.warn.config(text="  ·  ".join(msg), fg="#9a2020" if len(msg) > 1 else "#555")

    def add(self, index="end"):
        for iid in self.avail.selection():
            t, i = self.avail.item(iid, "values")[:2]
            self._add_sold(int(t), int(i), index)
            if index != "end":
                index += 1
        self.check()

    def remove(self):
        for iid in self.sold.selection():
            self.sold.delete(iid)
        self.check()

    def move(self, d):
        for iid in (self.sold.selection() if d < 0 else reversed(self.sold.selection())):
            idx = self.sold.index(iid)
            self.sold.move(iid, "", max(0, idx + d))

    def sort_sold(self):
        kids = list(self.sold.get_children())
        kids.sort(key=lambda k: (int(self.sold.item(k, "values")[0]),
                                 int(self.items.get(tuple(int(x) for x in self.sold.item(k, "values")[:2]),
                                                    ("", 0))[1] or 0),
                                 int(self.sold.item(k, "values")[1])))
        for n, k in enumerate(kids):
            self.sold.move(k, "", n)

    # --- arrastrar y soltar
    def _press(self, e):
        self._drag = {"src": e.widget, "x": e.x_root, "y": e.y_root, "on": False}

    def _motion(self, e):
        d = self._drag
        if d and not d["on"] and abs(e.x_root - d["x"]) + abs(e.y_root - d["y"]) > 6:
            d["on"] = True
            self.w.config(cursor="hand2")

    def _release(self, e):
        d, self._drag = self._drag, None
        if not d or not d["on"]:
            return
        self.w.config(cursor="")
        target = self.w.winfo_containing(e.x_root, e.y_root)
        src = d["src"]
        if target is self.sold:
            row = self.sold.identify_row(e.y_root - self.sold.winfo_rooty())
            index = self.sold.index(row) if row else "end"
            if src is self.avail:
                self.add(index)
            else:
                sel = list(self.sold.selection())
                if row in sel:
                    return
                for iid in sel:
                    self.sold.move(iid, "", (self.sold.index(row) if row else len(self.sold.get_children())))
                self.check()
        elif target is self.avail and src is self.sold:
            self.remove()

    def _model_id(self):
        try:
            return int(self.model.get().split("·")[0].strip())
        except ValueError:
            return None

    def view_3d(self):
        m = self._model_id()
        if m is None or not self.na.mon_path:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=self.w)
            return
        try:
            from .model3d_view import ModelViewer
            ModelViewer(self.w, self.ed.sah, self.na.mon_path, m)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)

    def ok(self):
        row = self.row
        try:
            if self._model_id() is None:
                raise ValueError(tr("npc_bad_model"))
            set_value(row, ("Model",), "i32", str(self._model_id()))
            set_value(row, ("Name",), "str", self.name.get())
            set_value(row, ("WelcomeMessage",), "str", self.welcome.get("1.0", "end-1c"))
            set_value(row, ("MerchantType",), "u8", self.mtype.get().split()[0])
            set_value(row, ("Faction",), "i32", self.sell.get().split()[0])
        except ValueError as e:
            messagebox.showerror(tr("mq_title"), str(e), parent=self.w)
            return
        row["Items"][:] = [{"ItemType": int(self.sold.item(i, "values")[0]),
                            "ItemTypeId": int(self.sold.item(i, "values")[1])} for i in self.sold.get_children()]
        self.w.destroy()
        self.on_ok(row)
