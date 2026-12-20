# -*- coding: utf-8 -*-
"""Arma nueva desde un modelo: se elige una fila de un .ITM (el dibujo 3D), el tipo de item, el item del que se copian
las estadisticas, las clases, el nombre, el nivel y los numeros, y el programa:

  1. arma el icono desde el visor 3D (en diagonal, sobre el fondo vacio de la hoja de ese tipo o un marco) y lo pone
     en una celda libre de la hoja del juego;
  2. guarda tambien el icono en una plantilla propia (plantillas_iconos\\NN tipo.png al lado del .exe) para volver a
     usarla con "Plantilla" en la lista de iconos, sin tocar las hojas ni las plantillas originales;
  3. crea la fila en el Item.SData del cliente (siguiente ItemTypeId libre del tipo);
  4. arma el SQL para PS_GameDefs.dbo.Items (el servidor EP6 lee los items de la base), para guardarlo o ejecutarlo."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import itmtools as IT
from ..sdata import views

EDIT = ("Name", "Description", "MinLevel", "Grade", "Attack", "AttackAdd", "Def", "Resist", "Str", "Dex", "Rec",
        "Int", "Wis", "Luc", "Hp", "Mp", "Sp", "ReqStr", "ReqDex", "ReqInt", "ReqWis", "BuyPrice", "SellPrice",
        "Quality")
STYLES = ("sheet", "dark", "blue", "red", "green", "none")
COUNTRY = (("wm_light", 2), ("wm_fury", 5), ("wm_both", 6))


def _txt(v):
    return v.text if hasattr(v, "text") and hasattr(v, "raw") else ("" if v is None else str(v))


def _png(rgba, scale=1):
    import numpy as np
    from ..texconv import write_png
    if scale != 1:
        rgba = np.repeat(np.repeat(rgba, scale, 0), scale, 1)
    return tk.PhotoImage(data=base64.b64encode(write_png(rgba)))


class WeaponMaker:
    def __init__(self, app, itm=None, record=None):
        from .tools import _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from ..model3d.scenes import Renderer, open_asset
        from .model3d_view import ModelViewer, ITM_KINDS
        self.app = app
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(tr("wm_title"), tr("gt_no_sah"), parent=app.root)
            return
        self.ientry = _entry_of(self.sah, "Item\\Item.SData")
        if self.ientry is None:
            messagebox.showinfo(tr("wm_title"), tr("wm_no_items"), parent=app.root)
            return
        self.doc = SDataDoc("Item.SData", read_entry(self.sah, self.ientry, 1 << 30))
        self.items = [r for _m, r in self.doc.tables[0].rows]
        self.assets = ModelViewer.assets_for(self.sah)
        self.renderer = Renderer(self.assets)
        self.open_asset = open_asset
        self.kinds = ITM_KINDS
        self.sources = self._sources()
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("wm_title"))
        w.geometry("1240x800")
        tk.Label(w, text=tr("wm_hint"), fg="#555", anchor="w", justify="left", wraplength=1200).pack(
            fill="x", padx=10, pady=(8, 4))
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10)

        # --- izquierda: archivo y filas
        left = tk.LabelFrame(body, text=tr("wm_model"), padx=6, pady=4)
        left.pack(side="left", fill="both", expand=True)
        top = tk.Frame(left)
        top.pack(fill="x")
        self.file_cb = ttk.Combobox(top, state="readonly", width=44, values=[x["label"] for x in self.sources])
        self.file_cb.pack(side="left")
        self.file_cb.bind("<<ComboboxSelected>>", lambda e: self.load_file())
        self.only_free = tk.IntVar(value=1)
        tk.Checkbutton(top, text=tr("wm_only_free"), variable=self.only_free,
                       command=self.fill_records).pack(side="left", padx=8)
        cols = ("n", "mesh", "tex", "used")
        self.tv = ttk.Treeview(left, columns=cols, show="headings", height=9, selectmode="browse")
        for c, t, wd in (("n", "#", 40), ("mesh", tr("wm_mesh"), 130), ("tex", tr("wm_tex"), 130),
                         ("used", tr("wm_used"), 160)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "used")
        self.tv.pack(fill="both", expand=True, pady=4)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.record_changed())
        pv = tk.Frame(left)
        pv.pack(fill="x")
        self.cv = tk.Label(pv, bg="#1c1c1c", width=192, height=192)
        self.cv.pack(side="left")
        ic = tk.Frame(pv)
        ic.pack(side="left", padx=10, fill="y")
        tk.Label(ic, text=tr("wm_icon")).pack(anchor="w")
        self.icon_big = tk.Label(ic, bg="#2b2b2b", width=96, height=96)
        self.icon_big.pack(anchor="w")
        self.icon_small = tk.Label(ic, bg="#2b2b2b", width=32, height=32)
        self.icon_small.pack(anchor="w", pady=4)
        knobs = tk.Frame(left)
        knobs.pack(fill="x", pady=4)
        self.turn, self.tilt, self.extra = tk.DoubleVar(value=0), tk.DoubleVar(value=0), tk.DoubleVar(value=0)
        self.light = tk.DoubleVar(value=130)
        self.zoom = tk.DoubleVar(value=100)
        for r_, (var, key, lo, hi) in enumerate(((self.turn, "wm_turn", -180, 180), (self.tilt, "wm_tilt", -80, 80),
                                                 (self.extra, "wm_rotate", -90, 90),
                                                 (self.light, "wm_light_pct", 50, 250),
                                                 (self.zoom, "wm_zoom", 100, 180))):
            tk.Label(knobs, text=tr(key)).grid(row=r_, column=0, sticky="w")
            tk.Scale(knobs, variable=var, from_=lo, to=hi, orient="horizontal", length=220, showvalue=False,
                     command=lambda _v: self.later()).grid(row=r_, column=1, sticky="w")
        tk.Label(knobs, text=tr("wm_base")).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.style_cb = ttk.Combobox(knobs, state="readonly", width=22,
                                     values=[tr("wm_st_" + s) for s in STYLES])
        self.style_cb.current(0)
        self.style_cb.grid(row=0, column=3, sticky="w")
        self.style_cb.bind("<<ComboboxSelected>>", lambda e: self.later())
        self.auto = tk.IntVar(value=1)
        tk.Checkbutton(knobs, text=tr("wm_auto"), variable=self.auto, command=self.later).grid(
            row=1, column=2, columnspan=2, sticky="w", padx=(12, 0))
        self.dir_cb = ttk.Combobox(knobs, state="readonly", width=22, values=[tr("wm_dir_up"), tr("wm_dir_down")])
        self.dir_cb.current(0)
        self.dir_cb.grid(row=2, column=3, sticky="w")
        self.dir_cb.bind("<<ComboboxSelected>>", lambda e: self.later())
        tk.Label(knobs, text=tr("wm_dir")).grid(row=2, column=2, sticky="w", padx=(12, 0))
        self.flip = tk.IntVar(value=0)
        tk.Checkbutton(knobs, text=tr("wm_flip"), variable=self.flip, command=self.later).grid(
            row=3, column=2, columnspan=2, sticky="w", padx=(12, 0))
        self.edge = tk.IntVar(value=1)
        tk.Checkbutton(knobs, text=tr("wm_edge"), variable=self.edge, command=self.later).grid(
            row=4, column=2, columnspan=2, sticky="w", padx=(12, 0))

        # --- derecha: el item
        right = tk.LabelFrame(body, text=tr("wm_item"), padx=8, pady=4)
        right.pack(side="left", fill="both", padx=(8, 0))
        tk.Label(right, text=tr("wm_type")).grid(row=0, column=0, sticky="w")
        self.type_cb = ttk.Combobox(right, state="readonly", width=34)
        self.type_cb.grid(row=0, column=1, columnspan=3, sticky="w", pady=2)
        self.type_cb.bind("<<ComboboxSelected>>", lambda e: self.type_changed())
        tk.Label(right, text=tr("wm_from")).grid(row=1, column=0, sticky="w")
        self.base_cb = ttk.Combobox(right, state="readonly", width=34)
        self.base_cb.grid(row=1, column=1, columnspan=3, sticky="w", pady=2)
        self.base_cb.bind("<<ComboboxSelected>>", lambda e: self.base_changed())
        self.v = {k: tk.StringVar() for k in EDIT}
        r = 2
        for i, k in enumerate(EDIT):
            wide = k in ("Name", "Description")
            if wide:
                tk.Label(right, text=tr("iw_name") if k == "Name" else tr("iw_desc")).grid(row=r, column=0,
                                                                                         sticky="w")
                tk.Entry(right, textvariable=self.v[k], width=40).grid(row=r, column=1, columnspan=3, sticky="w",
                                                                       pady=1)
                r += 1
                continue
            j = i - 2
            col = (j % 2) * 2
            row_ = r + j // 2
            tk.Label(right, text=k).grid(row=row_, column=col, sticky="w")
            tk.Entry(right, textvariable=self.v[k], width=10, justify="right").grid(row=row_, column=col + 1,
                                                                                   sticky="w", pady=1, padx=(0, 8))
        r = r + (len(EDIT) - 2 + 1) // 2
        fac = tk.Frame(right)
        fac.grid(row=r, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self.country = tk.IntVar(value=6)
        for key, val in COUNTRY:
            tk.Radiobutton(fac, text=tr(key), variable=self.country, value=val).pack(side="left")
        r += 1
        cl = tk.Frame(right)
        cl.grid(row=r, column=0, columnspan=4, sticky="w")
        self.cls = {}
        for i, f in enumerate(views.CLASS_FIELDS):
            self.cls[f] = tk.IntVar(value=0)
            text = "%s / %s" % (tr(views.CLASS_KEYS["light"][i]), tr(views.CLASS_KEYS["dark"][i]))
            tk.Checkbutton(cl, text=text, variable=self.cls[f]).grid(row=i // 2, column=i % 2, sticky="w")
        r += 1
        self.to_tpl = tk.IntVar(value=1)
        self.tpl_cb = tk.Checkbutton(right, text="", variable=self.to_tpl, wraplength=380, justify="left")
        self.tpl_cb.grid(row=r, column=0, columnspan=4, sticky="w", pady=(6, 0))
        r += 1
        self.and_sql = tk.IntVar(value=1)
        tk.Checkbutton(right, text=tr("wm_and_sql"), variable=self.and_sql).grid(row=r, column=0, columnspan=4,
                                                                               sticky="w")
        r += 1
        self.slot_lbl = tk.Label(right, text="", fg="#0a5", anchor="w", justify="left", wraplength=380)
        self.slot_lbl.grid(row=r, column=0, columnspan=4, sticky="w", pady=(6, 0))

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("wm_create"), font=("MS Sans Serif", 9, "bold"), command=self.create).pack(
            side="left")
        tk.Button(bar, text=tr("btn_3d"), command=self.view_3d).pack(side="left", padx=6)
        tk.Button(bar, text=tr("wm_suggest"), command=self.suggest).pack(side="left", padx=6)
        tk.Button(bar, text=tr("wm_many"), command=self.many_icons).pack(side="left", padx=6)
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10, fill="x", expand=True)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")

        self.scenes, self.recs, self.iset, self.icon_px, self._job = [], [], None, None, None
        self.imgs = {}
        key = itm if isinstance(itm, tuple) else ("itm", itm) if itm is not None else None
        n0 = next((k for k, x in enumerate(self.sources) if x["key"] == key), 0)
        if self.sources:
            self.file_cb.current(n0)
            self.load_file(record)

    # ------------------------------------------------------------ archivo / filas
    def _sources(self):
        """Lo que se puede elegir: los .ITM de armas y escudos, y las armaduras por parte y lado (todos los .MLT de
        esa parte en las razas de la faccion comparten los numeros de fila)."""
        import re
        out = []
        for n in IT.WEAPON_FILES:
            p = self.assets.resolve("Item/%02d.ITM" % n)
            types = sorted(t for t, f in views.WEAPON_TYPES.items() if f == n)
            if not p or not types:
                continue
            label = tr(self.kinds[n]) if n in self.kinds else ""
            out.append({"key": ("itm", n), "kind": "shield" if n == 19 else "weapon", "path": p, "files": [p],
                        "types": types, "label": "%02d.ITM · %s" % (n, label),
                        "tpl": IT.template_name(n, label.split("(")[0].strip())})
        groups = {}
        for path in sorted(self.assets.by_path):
            m = re.search(r"_(helmet|upper|lower|hand|foot)\.mlt$", path)
            if not m or not path.startswith("character/"):
                continue
            real = self.assets.by_path[path][0]
            parts = real.split("/")
            if len(parts) < 3:
                continue
            side = "light" if parts[1].lower() in ("human", "elf") else "fury"
            groups.setdefault((m.group(1), side), []).append(real)
        order = ("helmet", "upper", "lower", "hand", "foot")
        for (part, side), files in sorted(groups.items(), key=lambda kv: (order.index(kv[0][0]), kv[0][1])):
            types = sorted(t for t, pp in views.ARMOR_TYPES.items() if pp == part)
            name = "%s · %s" % (tr("iu_part_" + part), tr("iu_" + side))
            out.append({"key": ("mlt", part, side), "kind": "armor", "path": files[0], "files": files,
                        "types": types, "side": side, "label": "%s (%d .MLT)" % (name, len(files)),
                        "tpl": IT.template_name(0, name.replace(" · ", " ")).replace("00 ", "")})
        return out

    def source(self):
        return self.sources[self.file_cb.current()]

    def itm(self):
        src = self.source()
        return src["key"][1] if src["key"][0] == "itm" else None

    def load_file(self, select=None):
        from .model3d_view import itm_users
        src = self.source()
        docs = []
        for f in src["files"]:
            try:
                docs.append((f, self.open_asset(self.assets, f)))
            except Exception:  # noqa
                pass
        p, doc = max(docs, key=lambda d: len(d[1].rows)) if docs else (src["path"], None)
        self.path, self.scenes, self.recs = p, (doc.scenes if doc else []), (doc.rows if doc else [])
        self.lengths = [len(d.rows) for _f, d in docs]
        self.users = {}
        if src["kind"] == "armor":
            seen = set()
            for f, _d in docs:
                for i, rs in (itm_users(self.sah, self.assets, f) or {}).items():
                    for r in rs:
                        if id(r) not in seen:
                            seen.add(id(r))
                            self.users.setdefault(i, []).append(r)
            costume = {r.get("Model", 0) for r in self.items if r.get("ItemType") in IT.COSTUME_TYPES}
            for i in costume:
                self.users.setdefault(i, [])
            self.costume = costume
        else:
            n = src["key"][1]
            self.costume = set()
            for r in self.items:
                if views.WEAPON_TYPES.get(r.get("ItemType", 0)) == n:
                    self.users.setdefault(r.get("Model", 0), []).append(r)
        types = list(src["types"])
        count = {t: sum(1 for r in self.items if r.get("ItemType") == t and not self._ph(r)) for t in types}
        if src["kind"] == "armor":                      # primero los tipos de esa faccion
            light = {t: sum(1 for r in self.items if r.get("ItemType") == t and not self._ph(r)
                            and r.get("Country", 6) in (0, 1, 2)) for t in types}
            want = src["side"] == "light"
            types.sort(key=lambda t: (-(light[t] if want else count[t] - light[t]), t))
        self.types = types
        self.type_cb.config(values=[tr("wm_type_n", t, count[t]) for t in types])
        self.type_cb.current(0)
        self.tpl_path = src["tpl"]
        self.tpl_cb.config(text=tr("wm_to_tpl", self.tpl_path))
        self.auto.set(1 if src["kind"] == "weapon" else 0)
        self.type_changed()
        if select is not None:
            self.only_free.set(0 if select in self.users else self.only_free.get())
        self.fill_records(select)

    @staticmethod
    def _ph(r):
        from .itemwizard import is_placeholder
        return is_placeholder(r)

    def fill_records(self, select=None):
        self.tv.delete(*self.tv.get_children())
        first = None
        for i, (_n, mesh, tex, _g) in enumerate(self.recs):
            us = [u for u in self.users.get(i, []) if not self._ph(u)]
            busy = us or i in self.costume
            if self.only_free.get() and busy and i != select:
                continue
            txt = tr("wm_free") if not busy else tr("wm_costume") if not us else "%d · %s" % (
                len(us), _txt(us[0].get("Name")))
            if self.lengths and sum(1 for n in self.lengths if n > i) < len(self.lengths):
                txt += "  " + tr("wm_not_all", sum(1 for n in self.lengths if n > i), len(self.lengths))
            self.tv.insert("", "end", iid=str(i), values=(i, mesh, tex, txt))
            first = i if first is None else first
        pick = select if select is not None and self.tv.exists(str(select)) else first
        if pick is not None:
            self.tv.selection_set(str(pick))
            self.tv.see(str(pick))

    def record(self):
        sel = self.tv.selection()
        return int(sel[0]) if sel else None

    def record_changed(self):
        self.later()
        i = self.record()
        if i is not None and not self.v["Name"].get().strip():
            self.v["Name"].set("%s %d" % (tr("wm_new_name"), i))

    # ------------------------------------------------------------ tipo / base
    def item_type(self):
        return self.types[self.type_cb.current()]

    def type_changed(self):
        from ..iconmaker import IconSet
        t = self.item_type()
        self.bases = sorted([r for r in self.items if r.get("ItemType") == t and not self._ph(r)],
                            key=lambda r: (r.get("MinLevel", 0), r.get("ItemTypeId", 0)))
        self.base_cb.config(values=["Lv %s · %s (%s)" % (r.get("MinLevel", 0), _txt(r.get("Name")),
                                                         r.get("ItemTypeId")) for r in self.bases])
        if self.bases:
            self.base_cb.current(len(self.bases) - 1)
        self.iset = IconSet(self.sah, t, self.doc.tables[0].rows)
        slot = IT.free_slot(self.doc.tables[0], t)
        icon = self.iset.first_free()
        if slot is None:
            txt, col = tr("iw_full", t), "#c00"
        else:
            nid = slot[1] if slot[0] == "new" else slot[1].get("ItemTypeId")
            txt, col = tr("wm_slot", t, nid, icon if icon else "-"), "#0a5" if icon else "#a05a00"
            if not icon:
                txt += "\n" + tr("wm_no_icon")
        self.slot_lbl.config(text=txt, fg=col)
        self.base_changed()

    def base(self):
        i = self.base_cb.current()
        return self.bases[i] if self.bases and i >= 0 else None

    def base_changed(self):
        b = self.base()
        if b is None:
            return
        name = self.v["Name"].get()
        for k in EDIT:
            if k in ("Name",):
                continue
            self.v[k].set(_txt(b.get(k)) if k == "Description" else str(b.get(k, 0)))
        if not name.strip():
            self.v["Name"].set(_txt(b.get("Name")) + " (2)")
        c = b.get("Country", 6)
        self.country.set(c if c in (2, 5, 6) else 6)
        for f in views.CLASS_FIELDS:
            self.cls[f].set(1 if b.get(f) else 0)
        self.later()

    # ------------------------------------------------------------ dibujo
    def later(self):
        if self._job:
            self.w.after_cancel(self._job)
        self._job = self.w.after(120, self.draw)

    def _base_px(self):
        from ..iconmaker import frame
        st = STYLES[self.style_cb.current()]
        if st == "sheet":
            return self.iset.blank if self.iset is not None and self.iset.blank is not None else frame("dark")
        if st == "none":
            return None
        return frame(st)

    def draw(self):
        self._job = None
        i = self.record()
        if i is None or i >= len(self.scenes) or self.scenes[i] is None:
            self.cv.config(image="")
            self.icon_px = None
            return
        try:
            rgba = self.render(i)
            self.icon_px = self.make_icon(rgba)
        except Exception as e:  # noqa
            self.status.config(text="%s: %s" % (type(e).__name__, e), fg="#b01818")
            return
        import numpy as np
        show = rgba.copy()
        bg = np.array((28, 28, 28), np.float64)
        a = show[..., 3:4] / 255.0
        show = np.dstack([(show[..., :3] * a + bg * (1 - a)).astype(np.uint8), np.full(show.shape[:2], 255,
                                                                                       np.uint8)])
        self.imgs["3d"] = _png(show)
        self.cv.config(image=self.imgs["3d"], width=192, height=192)
        self.imgs["big"] = _png(self.icon_px, 3)
        self.icon_big.config(image=self.imgs["big"], width=96, height=96)
        self.imgs["small"] = _png(self.icon_px)
        self.icon_small.config(image=self.imgs["small"], width=32, height=32)
        self.status.config(text="", fg="#555")

    def make_icon(self, rgba):
        return IT.weapon_icon(rgba, self._base_px(), self.extra.get(), auto=bool(self.auto.get()),
                              target=IT.DIRECTIONS[max(0, self.dir_cb.current())], flip=bool(self.flip.get()),
                              edge=1.0 if self.edge.get() else 0.0, zoom=self.zoom.get() / 100.0)

    def render(self, i):
        rgba = IT.render_rgba(self.renderer, self.scenes[i], 192, self.turn.get(), self.tilt.get())
        return IT.brighten(rgba, self.light.get() / 100.0)

    # ------------------------------------------------------------ numeros sugeridos
    def suggest(self):
        t = self.item_type()
        try:
            lv = int(self.v["MinLevel"].get().strip())
        except ValueError:
            self.status.config(text=tr("wm_bad_level"), fg="#b01818")
            return
        rows = [r for r in self.items if r.get("ItemType") == t and not self._ph(r)]
        same = [r for r in rows if r.get("Country", 6) == self.country.get()]
        res = IT.suggest(same if len(same) >= 3 else rows, lv)
        if not res:
            self.status.config(text=tr("wm_no_suggest"), fg="#a05a00")
            return
        for k, v in res.items():
            if k in self.v:
                self.v[k].set(str(v))
        self.status.config(text=tr("wm_suggested", lv, len(same if len(same) >= 3 else rows)), fg="#1a5e1a")

    # ------------------------------------------------------------ iconos de varios items
    def many_icons(self):
        ManyIcons(self)

    def view_3d(self):
        from .model3d_view import ModelViewer
        i = self.record()
        if i is not None:
            ModelViewer(self.w, self.sah, self.path, i)

    # ------------------------------------------------------------ crear
    def values(self):
        from ..sdata.schema import set_value
        typ = {c[0]: c[2] for c in self.doc.tables[0].cols}
        out = {}
        for k in EDIT:
            v = self.v[k].get()
            if k not in ("Name", "Description"):
                v = v.strip() or "0"
                probe = {"v": 0}
                try:
                    set_value(probe, ("v",), typ.get(k, "u32"), v)
                except ValueError as e:
                    raise ValueError("%s: %s" % (k, e))
            out[k] = v
        out["Country"] = str(self.country.get())
        for f in views.CLASS_FIELDS:
            out[f] = str(self.cls[f].get())
        return out

    def create(self):
        title = tr("wm_title")
        i, b = self.record(), self.base()
        if i is None or b is None:
            messagebox.showinfo(title, tr("wm_pick"), parent=self.w)
            return
        if not self.v["Name"].get().strip():
            messagebox.showinfo(title, tr("wm_need_name"), parent=self.w)
            return
        if not any(v.get() for v in self.cls.values()):
            messagebox.showinfo(title, tr("wm_need_class"), parent=self.w)
            return
        try:
            vals = self.values()
        except ValueError as e:
            messagebox.showerror(title, str(e), parent=self.w)
            return
        app = self.app
        if app.readonly(title):
            return
        t = self.item_type()
        vals["ItemType"] = str(t)
        vals["Model"] = str(i)
        icon = self.iset.first_free() if self.iset is not None else None
        if icon and self.icon_px is not None:
            vals["Icon"] = str(icon)
            self.iset.put(icon, self.icon_px)
        try:
            row, nid = IT.make_item(self.doc, b, vals)
        except ValueError as e:
            if str(e).startswith("full:"):
                messagebox.showerror(title, tr("iw_full", t), parent=self.w)
            else:
                messagebox.showerror(title, str(e), parent=self.w)
            return
        tpl = None
        if self.to_tpl.get() and self.icon_px is not None:
            import os
            from . import prefs
            try:
                tpl = os.path.join(IT.templates_dir(), self.tpl_path)
                IT.add_to_template(tpl, self.icon_px)
                recent = [p for p in prefs.get("icon_templates", []) if isinstance(p, str) and p != tpl]
                prefs.put("icon_templates", [tpl] + recent[:9])
            except OSError as e:
                messagebox.showwarning(title, str(e), parent=self.w)
                tpl = None
        items = [(self.ientry, self.doc.to_bytes())] + (self.iset.saved() if self.iset is not None else [])
        meta = next(m for m, r in self.doc.tables[0].rows if r is row)
        from ..sdata import sql
        script = sql.generate(self.doc, [(meta, row)], "upsert") if self.and_sql.get() else None
        name = _txt(row.get("Name"))
        done_txt = tr("wm_done", name, t, nid, icon or "-", i) + (("\n" + tr("wm_tpl_saved", tpl)) if tpl else "")
        root = app.root

        def after(_text=None):
            messagebox.showinfo(title, done_txt, parent=root)
            if script:
                from .scriptdlg import ScriptDialog
                ScriptDialog(root, tr("wm_sql_title", name), script, "arma_%d_%d.sql" % (t, nid), tr("wm_sql_note"))
            from .tools import offer_patch
            offer_patch(app, root)
        self.w.destroy()
        from .sdata_editor import save_many_into_sah
        save_many_into_sah(app, items, title, after=after)


class ManyIcons:
    """Iconos nuevos de golpe para varios items del tipo elegido, desde su modelo y con el mismo armado (fondo,
    direccion, luz...). Cada icono va a una celda libre de la hoja (o a la celda que ya tiene el item, si se elige)."""

    def __init__(self, maker):
        self.m = maker
        t = maker.item_type()
        self.rows = [r for r in maker.items if r.get("ItemType") == t and not maker._ph(r)]
        w = self.w = tk.Toplevel(maker.w)
        w.title(tr("wm_many_title", t))
        w.geometry("720x520")
        tk.Label(w, text=tr("wm_many_hint"), fg="#555", anchor="w", justify="left", wraplength=690).pack(
            fill="x", padx=10, pady=(8, 4))
        cols = ("id", "name", "lv", "model", "icon")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=14)
        for c, txt, wd in (("id", "Id", 50), ("name", tr("tl_col_name"), 300), ("lv", "Lv", 50),
                           ("model", "Model", 60), ("icon", tr("wm_icon"), 60)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        self.tv.pack(fill="both", expand=True, padx=10)
        for k, r in enumerate(self.rows):
            self.tv.insert("", "end", iid=str(k), values=(r.get("ItemTypeId"), _txt(r.get("Name")),
                                                         r.get("MinLevel"), r.get("Model"), r.get("Icon")))
        self.same_cell = tk.IntVar(value=0)
        tk.Checkbutton(w, text=tr("wm_many_same"), variable=self.same_cell).pack(anchor="w", padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("wm_many_go"), font=("MS Sans Serif", 9, "bold"), command=self.go).pack(side="left")
        self.info = tk.Label(bar, text="", fg="#555", anchor="w")
        self.info.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")

    def go(self):
        m = self.m
        title = self.w.title()
        sel = [self.rows[int(x)] for x in self.tv.selection()]
        if not sel:
            self.info.config(text=tr("iu_pick"), fg="#b01818")
            return
        if m.app.readonly(title):
            return
        if m.iset is None:
            return
        done, skipped = 0, 0
        for r in sel:
            i = r.get("Model", 0)
            if i >= len(m.scenes) or m.scenes[i] is None:
                skipped += 1
                continue
            try:
                px = m.make_icon(m.render(i))
            except Exception:  # noqa
                skipped += 1
                continue
            own = r.get("Icon")
            alone = len(m.iset.users.get(own, ())) <= 1 if hasattr(m.iset.users, "get") else False
            icon = own if self.same_cell.get() and alone and own in m.iset.slots else m.iset.first_free()
            if not icon:
                skipped += 1
                continue
            m.iset.put(icon, px)
            m.iset.users.setdefault(icon, []).append(r)       # una espada finita puede parecer "vacia"
            r["Icon"] = icon
            done += 1
        if not done:
            self.info.config(text=tr("wm_many_none"), fg="#b01818")
            return
        if not messagebox.askyesno(title, tr("wm_many_q", done, skipped), parent=self.w):
            return
        items = [(m.ientry, m.doc.to_bytes())] + m.iset.saved()
        from .sdata_editor import save_many_into_sah
        root = m.app.root
        m.w.destroy()
        def fin(_t=None):
            messagebox.showinfo(title, tr("wm_many_done", done), parent=root)
            from .tools import offer_patch
            offer_patch(m.app, root)
        save_many_into_sah(m.app, items, title, after=fin)
