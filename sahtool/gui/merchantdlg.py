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
    from .cashdlg import item_names
    names = item_names(sah)
    out = {}
    lv = getattr(item_names, "_levels", {})
    for iid, nm in names.items():
        out[divmod(iid, 1000)] = (nm, lv.get(iid, ""))
    return out


class MerchantDialog:
    def __init__(self, editor, row, on_ok):
        self.ed, self.row, self.on_ok = editor, row, on_ok
        self.items = item_table(editor.sah)
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("mq_title"), show(row["Name"])))
        w.transient(editor.w)
        w.geometry("980x620")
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
        tk.Label(left, text=tr("mq_welcome")).pack(anchor="w", pady=(6, 0))
        self.welcome = tk.Text(left, height=4, wrap="word")
        self.welcome.insert("1.0", show(row["WelcomeMessage"]))
        self.welcome.pack(fill="x")
        tk.Label(left, text=tr("mq_sold"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w", pady=(8, 0))
        self.sold = self._tree(left)
        for it in row["Items"]:
            self._add_sold(it["ItemType"], it["ItemTypeId"])
        bt = tk.Frame(left)
        bt.pack(fill="x", pady=4)
        tk.Button(bt, text=tr("mq_remove"), command=self.remove).pack(side="left")
        tk.Button(bt, text="↑", width=3, command=lambda: self.move(-1)).pack(side="left", padx=(8, 2))
        tk.Button(bt, text="↓", width=3, command=lambda: self.move(1)).pack(side="left")

        tk.Button(mid, text="<<", width=4, command=self.add).pack(expand=True)

        top = tk.Frame(right)
        top.pack(fill="x")
        tk.Label(top, text=tr("mq_avail"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w")
        tk.Label(top, text="Type:").pack(side="left")
        types = sorted({t for t, _ in self.items})
        self.ftype = ttk.Combobox(top, state="readonly", width=24,
                                  values=[tr("sd_tab_all")] + ["%d · %s" % (t, TYPE_NAMES.get(t, "")) for t in types])
        self.ftype.set(tr("sd_tab_all"))
        self.ftype.pack(side="left", padx=4)
        self.ftype.bind("<<ComboboxSelected>>", lambda _e: self.fill_avail())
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
        w.grab_set()

    def _tree(self, parent):
        f = tk.Frame(parent)
        f.pack(fill="both", expand=True)
        tv = ttk.Treeview(f, columns=("t", "i", "n"), show="headings", selectmode="extended")
        for c, lab, wd in (("t", "Type", 50), ("i", "ID", 50), ("n", "Name", 240)):
            tv.heading(c, text=lab)
            tv.column(c, width=wd, anchor="w" if c == "n" else "e", stretch=c == "n")
        sb = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    def _add_sold(self, t, i, index="end"):
        nm = self.items.get((t, i), ("", ""))[0]
        self.sold.insert("", index, values=(t, i, nm))

    def fill_avail(self):
        self.avail.delete(*self.avail.get_children())
        sel = self.ftype.get()
        ft = int(sel.split()[0]) if sel and sel[0].isdigit() else None
        q = self.q.get().strip().lower()
        n = 0
        for (t, i), (nm, _lv) in sorted(self.items.items()):
            if ft is not None and t != ft:
                continue
            if q and q not in nm.lower() and q != str(t * 1000 + i):
                continue
            if nm.startswith("?"):
                continue
            self.avail.insert("", "end", values=(t, i, nm))
            n += 1
            if n >= 3000:
                break

    def add(self):
        for iid in self.avail.selection():
            t, i, _ = self.avail.item(iid, "values")
            self._add_sold(int(t), int(i))

    def remove(self):
        for iid in self.sold.selection():
            self.sold.delete(iid)

    def move(self, d):
        for iid in (self.sold.selection() if d < 0 else reversed(self.sold.selection())):
            idx = self.sold.index(iid)
            self.sold.move(iid, "", max(0, idx + d))

    def ok(self):
        row = self.row
        try:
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
