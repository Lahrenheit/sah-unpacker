# -*- coding: utf-8 -*-
"""Ventana "Ficha de item": busca un item y muestra todo lo que lo nombra (cliente y, con base, servidor)."""
import base64
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import itemcard
from .tkqueue import ensure, post


class ItemCard:
    def __init__(self, root, sah=None, db=None, item=None, app=None):
        self.root, self.sah, self.app = root, sah, app
        self.gm = None
        self.cd = None
        self.assets = None
        self.cur = None
        self.icon_img = None
        w = self.w = tk.Toplevel(root)
        w.title(tr("ic_title"))
        w.geometry("1180x700")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text=tr("ic_find")).pack(side="left")
        self.q = tk.StringVar(value=str(item or ""))
        e = tk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left")
        self.db_btn = tk.Button(top, text=tr("ic_connect"), command=self.connect)
        self.db_btn.pack(side="right")
        self.status = tk.Label(top, text="", fg="#555", anchor="w")
        self.status.pack(side="left", padx=12, fill="x", expand=True)
        body = tk.PanedWindow(w, orient="horizontal", sashrelief="raised")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        left = tk.Frame(body)
        self.res = ttk.Treeview(left, columns=("0", "1", "2"), show="headings")
        for i, (c, wd) in enumerate(((tr("ic_col_id"), 70), (tr("tl_col_name"), 190), ("Grade", 60))):
            self.res.heading(str(i), text=c, anchor="w")
            self.res.column(str(i), width=wd, anchor="w", stretch=i == 1)
        sb = ttk.Scrollbar(left, orient="vertical", command=self.res.yview)
        self.res.configure(yscrollcommand=sb.set)
        self.res.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.res.bind("<<TreeviewSelect>>", lambda _e: self.pick())
        body.add(left, width=340)
        right = tk.Frame(body)
        head = tk.Frame(right)
        head.pack(fill="x")
        self.icon = tk.Label(head, bg="#2b2b2b", width=9, height=4)
        self.icon.pack(side="left", padx=(0, 8))
        self.title = tk.Label(head, text="", font=("Segoe UI", 12, "bold"), anchor="w", justify="left")
        self.title.pack(side="left", fill="x", expand=True)
        bar = tk.Frame(head)
        bar.pack(side="right")
        self.b3d = tk.Button(bar, text=tr("sd_3d"), command=self.view_3d, state="disabled")
        self.b3d.pack(side="top", fill="x")
        self.bedit = tk.Button(bar, text=tr("ic_edit"), command=self.edit, state="disabled")
        self.bedit.pack(side="top", fill="x", pady=2)
        tk.Button(bar, text=tr("ic_copy"), command=self.copy).pack(side="top", fill="x")
        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True, pady=(8, 0))
        self.txt = tk.Text(nb, wrap="word", font=("Consolas", 10), padx=8, pady=6)
        nb.add(self.txt, text=tr("ic_tab_summary"))
        fr = tk.Frame(nb)
        self.uses = ttk.Treeview(fr, columns=("0", "1", "2"), show="headings")
        for i, (c, wd) in enumerate(((tr("ic_col_where"), 150), (tr("tl_col_name"), 300), (tr("tl_col_detail"), 300))):
            self.uses.heading(str(i), text=c, anchor="w")
            self.uses.column(str(i), width=wd, anchor="w", stretch=i == 2)
        sb2 = ttk.Scrollbar(fr, orient="vertical", command=self.uses.yview)
        self.uses.configure(yscrollcommand=sb2.set)
        self.uses.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        nb.add(fr, text=tr("ic_tab_uses"))
        body.add(right)
        if db is not None:
            self.set_db(db)
        self.say(tr("loading"))
        ensure()
        threading.Thread(target=self._load, args=(item,), daemon=True).start()

    # ------------------------------------------------------------ datos
    def say(self, text, err=False):
        try:
            self.status.config(text=text, fg="#b22" if err else "#555")
        except tk.TclError:
            pass

    def _load(self, item):
        try:
            cd = itemcard.ClientData(self.sah)
            assets = None
            if self.sah is not None:
                from .model3d_view import ModelViewer
                assets = ModelViewer.assets_for(self.sah)
        except Exception as e:  # noqa
            cd, assets = itemcard.ClientData(None), None
            msg = str(e)
            post(lambda: self.say(msg, True))

        def done():
            self.cd, self.assets = cd, assets
            self.say(tr("ic_ready", len(cd.items)) if cd.items else tr("ic_noclient"))
            if item or self.q.get().strip():
                self.find()
        post(done)

    def set_db(self, db):
        from ..gmdb import Gm
        self.gm = Gm(db)
        self.db_btn.config(text=tr("ic_connected", getattr(db, "server", "") or "SQL"), state="disabled")
        if self.cur is not None:
            self.show(self.cur)

    def connect(self):
        from .dbbrowser import DbBrowser
        DbBrowser(self.root, then=self.set_db)

    def find(self):
        if self.cd is None:
            return
        text = self.q.get().strip()
        rows = self.cd.find(text)
        if not rows and self.gm is not None:
            try:
                cols, found = self.gm.find_items(text)
                low = [c.lower() for c in cols]
                rows = [(r[low.index("itemid")], r[low.index("itemname")] if "itemname" in low else "", 0, 0,
                         r[low.index("grade")] if "grade" in low else "") for r in found]
            except Exception as e:  # noqa
                self.say(str(e), True)
        self.res.delete(*self.res.get_children())
        for r in rows:
            self.res.insert("", "end", iid=str(r[0]), values=(r[0], r[1], r[4]))
        self.say(tr("ic_found", len(rows)))
        if len(rows) == 1 or (text.isdigit() and str(int(text)) in self.res.get_children()):
            k = rows[0][0] if len(rows) == 1 else int(text)
            self.res.selection_set(str(k))
            self.res.see(str(k))

    def pick(self):
        sel = self.res.selection()
        if sel:
            self.show(int(sel[0]))

    def show(self, iid):
        self.cur = iid
        self.say(tr("loading"))
        gm, cd, assets = self.gm, self.cd, self.assets

        def work():
            try:
                c = itemcard.card(cd, iid, gm, assets)
                err = None
            except Exception as e:  # noqa
                c, err = None, str(e)
            post(lambda: self._shown(c, err))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ pintar
    def _shown(self, c, err):
        if err:
            self.say(err, True)
            return
        if c["id"] != self.cur:
            return
        self.card = c
        row, srv = c["client"], c["server"]
        name = itemcard._s(row.get("Name")) if row else ((srv or {}).get("ItemName") or "?")
        self.title.config(text="%s\nItemID %d  ·  Type %d  ·  TypeID %d" % (str(name).strip(), c["id"], c["type"],
                                                                             c["typeid"]))
        self.b3d.config(state="normal" if c["models"] else "disabled")
        self.bedit.config(state="normal" if row is not None and self.app is not None else "disabled")
        self._icon(row)
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("end", self.health_text(c) + self.summary(c))
        self.txt.config(state="disabled")
        self.uses.delete(*self.uses.get_children())
        for where, nm, det in self.use_rows(c):
            self.uses.insert("", "end", values=(where, nm, det))
        self.say(" · ".join(c["errors"]) if c["errors"] else tr("ic_done"), bool(c["errors"]))

    def _icon(self, row):
        self.icon.config(image="", text="")
        self.icon_img = None
        if row is None or self.sah is None:
            return
        try:
            from ..sdata.icons import IconProvider
            if not hasattr(self, "_icons"):
                self._icons = IconProvider(self.sah)
            png = self._icons.item(row.get("ItemType", 0), row.get("Icon", 0))
            if png:
                self.icon_img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
                self.icon.config(image=self.icon_img, width=64, height=64)
        except Exception:  # noqa
            pass

    def _server_items(self):
        """{ItemID: fila} del Item.SData del servidor (una vez), o None si no se encuentra."""
        if not hasattr(self, "_srv_items"):
            self._srv_items = None
            try:
                from .tools import _server_file
                from ..sdata.formats import SDataDoc
                p = _server_file("Item.SData")
                if p:
                    with open(p, "rb") as fh:
                        d = SDataDoc("Item.SData", fh.read())
                    self._srv_items = {}
                    for _m, r in d.tables[0].rows:
                        self._srv_items.setdefault(itemcard.item_id(r.get("ItemType", 0), r.get("ItemTypeId", 0)), r)
            except Exception:  # noqa
                self._srv_items = None
        return self._srv_items

    def health_text(self, c):
        icon_ok = None if c["client"] is None or self.sah is None else self.icon_img is not None
        L = ["== %s ==" % tr("ich_title")]
        bad = 0
        for ok, key, args in itemcard.health(c, self._server_items(), icon_ok):
            L.append("  %s %s" % ("✔" if ok else ("?" if ok is None else "✘"), tr(key, *args)))
            bad += ok is False
        L.append("  " + (tr("ich_all_ok") if not bad else tr("ich_fix_hint")))
        return "\n".join(L) + "\n\n"

    def summary(self, c):
        L = []
        row, srv = c["client"], c["server"]
        L.append("== %s ==" % tr("ic_client"))
        if row is None:
            L.append("  " + tr("ic_not_client"))
        else:
            for k in ("Description", "MinLevel", "Grade", "Model", "Icon", "Country", "ReqStr", "ReqDex", "ReqRec",
                      "ReqInt", "ReqWis", "ReqLuc", "Attack", "AttackAdd", "Def", "Resist", "Hp", "Sp", "Mp",
                      "Str", "Dex", "Rec", "Int", "Wis", "Luc", "Slot", "Quality", "BuyPrice", "SellPrice", "Count",
                      "Duration", "Drop", "Server"):
                if k in row:
                    v = itemcard._s(row[k])
                    if v not in ("", "0") or k in ("Grade", "Model", "Icon"):
                        L.append("  %-12s %s" % (k, v))
        L.append("")
        L.append("== %s ==" % tr("ic_server"))
        if self.gm is None:
            L.append("  " + tr("ic_no_db"))
        elif srv is None:
            L.append("  " + tr("ic_not_server"))
        else:
            ig = c["in_game"]
            if "inv" in ig:
                L.append("  " + tr("ic_in_inv", ig["inv"][0], ig["inv"][1]))
            if "bank" in ig:
                L.append("  " + tr("ic_in_bank", ig["bank"][0], ig["bank"][1]))
            if c["diff"]:
                L.append("")
                L.append("  " + tr("ic_diff_head"))
                for f, cv, sv in c["diff"]:
                    L.append("    %-12s %-12s %s" % (f, cv, sv))
            else:
                L.append("  " + tr("ic_same"))
        L.append("")
        n = (len(c["merchants"]), len(c["quests"]), len(c["cash"]) + len(c["products"]), len(c["sets"]),
             len(c["drops"]))
        L.append(tr("ic_counts", *n))
        if c["drops"]:
            best = sorted(c["drops"], key=lambda d: -d[5])[:5]
            L.append("")
            L.append(tr("ic_best_drops", c["grade_items"]))
            for mob, nm, lvl, slot, rate, pk in best:
                L.append("    %-28s %s  1/%s  ·  %s" % ("%s (%s)" % (nm, mob), _pct(pk), _one_in(pk),
                                                       tr("ic_kills_for", _kills_for(pk, 0.5), _kills_for(pk, 0.9))))
        return "\n".join(L)

    def use_rows(self, c):
        out = []
        for nm, npc, tab in c["merchants"]:
            out.append((tr("ic_w_merchant"), nm, "%s · %s" % (tab, npc)))
        for q, roles, lvl in c["quests"]:
            out.append((tr("ic_w_quest"), q, ", ".join(tr(itemcard.ROLE_KEYS[r]) for r in roles) + " · Lv %s" % lvl))
        for code, nm, n, cost in c["cash"]:
            out.append((tr("ic_w_cash"), nm, "%s · x%d · %s" % (code, n, cost)))
        for code, nm, n in c["products"]:
            out.append((tr("ic_w_product"), nm, "%s · x%d" % (code, n)))
        for idx, nm in c["sets"]:
            out.append((tr("ic_w_set"), nm, "#%s" % idx))
        for mob, nm, lvl, slot, rate, pk in sorted(c["drops"], key=lambda d: -d[5]):
            out.append((tr("ic_w_drop"), "%s (MobID %s, Lv %s)" % (nm, mob, lvl if lvl is not None else "?"),
                        tr("ic_drop_det", slot, rate, _pct(pk), _one_in(pk)) + "  ·  " +
                        tr("ic_kills_for", _kills_for(pk, 0.5), _kills_for(pk, 0.9))))
        return out

    # ------------------------------------------------------------ botones
    def view_3d(self):
        c = getattr(self, "card", None)
        if not c or not c["models"]:
            return
        from .model3d_view import ModelViewer
        _label, path, idx = c["models"][0]
        try:
            ModelViewer(self.w, self.sah, path, idx)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), str(e), parent=self.w)

    def edit(self):
        if self.app is not None:
            self.app.goto("Item\\Item.SData", then_sdata=True)

    def copy(self):
        c = getattr(self, "card", None)
        if not c:
            return
        text = self.title.cget("text") + "\n\n" + self.summary(c) + "\n\n" + "\n".join(
            "%s\t%s\t%s" % r for r in self.use_rows(c))
        self.w.clipboard_clear()
        self.w.clipboard_append(text)
        self.say(tr("ic_copied"))


def _pct(p):
    return ("%.4f%%" % (p * 100)) if p < 0.01 else ("%.2f%%" % (p * 100))


def _one_in(p):
    return "%d" % round(1 / p) if p > 0 else "-"


def _kills_for(p, want):
    """Muertes para tener esa probabilidad de que salga al menos uno."""
    import math
    if p <= 0:
        return "-"
    if p >= 1:
        return "1"
    return "{:,}".format(int(math.ceil(math.log(1 - want) / math.log(1 - p))))


def open_card(app):
    """Desde Herramientas: con el data.sah abierto (si hay) y sin base (se conecta desde la ventana)."""
    sah = app.st.get("s") if app is not None else None
    return ItemCard(app.root, sah=sah, app=app)
