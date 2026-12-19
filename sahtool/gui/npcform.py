# -*- coding: utf-8 -*-
"""Ventana de un NPC de NpcQuest.SData (todas las pestanas menos Quests), como la de GX Studio: la cara del NPC
(interface\\NpcFace\\<modelo>.tga) para elegir de una grilla, el modelo por nombre (npc.MON) con vista 3D, nombre,
faccion, movimiento, mensaje de bienvenida y, segun el tipo, la tabla de destinos (Gate-Keepers) o el tipo de
mercader y sus items. Lo que no entra queda en «Todos los campos...» (la ventana generica)."""
import base64
from copy import deepcopy
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata import forms
from ..sdata.schema import show, set_value

FACE = 64
SMALL = 48


def _photo(png):
    return tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))


# listas de misiones y de mercaderia: el juego lee hasta 100
MAX_LIST = 100

class NpcAssets:
    """Caras y nombres de modelos del cliente abierto (se leen una vez por data.sah)."""
    _cache = {}

    def __init__(self, sah):
        self.sah = sah
        self.faces, self.models, self.mon_path = {}, [], None
        if sah is None:
            return
        f = sah.folder_by_parts((b"", b"interface", b"npcface"))
        for e in (f.files if f is not None else []):
            n = e.name.decode("latin-1")
            stem, _, ext = n.rpartition(".")
            if stem.isdigit() and ext.lower() in ("tga", "dds", "bmp", "png"):
                self.faces.setdefault(int(stem), e)
        try:
            from .model3d_view import ModelViewer
            from ..model3d.tables import MonCatalog
            assets = ModelViewer.assets_for(sah)
            self.mon_path = assets.resolve("Npc/npc.MON") or assets.find("npc.MON", ("Npc",))
            if self.mon_path:
                cat = MonCatalog(assets.read(self.mon_path))
                self.models = [(rec.display_name or "") for rec in cat.records]
        except Exception:  # noqa - sin nombres: se ve el numero
            self.models = []
        self._png = {}

    @classmethod
    def of(cls, sah):
        hit = cls._cache.get(id(sah))
        if hit is None or hit.sah is not sah:
            hit = cls._cache[id(sah)] = cls(sah)
        return hit

    def face_png(self, model, box=FACE):
        e = self.faces.get(int(model))
        if e is None:
            return None
        key = (int(model), box)
        if key not in self._png:
            from ..imaging import image_preview, read_entry
            try:
                self._png[key] = image_preview(e.name.decode("latin-1"), read_entry(self.sah, e, 1 << 24),
                                               box=box)[0]
            except Exception:  # noqa
                self._png[key] = None
        return self._png[key]

    def model_label(self, i):
        nm = self.models[i] if 0 <= i < len(self.models) else ""
        return "%d · %s" % (i, nm) if nm else str(i)


class NpcForm:
    def __init__(self, editor, table, row, on_ok):
        self.ed, self.t, self.row, self.on_ok = editor, table, row, on_ok
        self.before = deepcopy(row)
        self.types = {c[0]: c[2] for c in table.cols}
        self.na = NpcAssets.of(editor.sah)
        self.targets = row.get("Targets") if isinstance(row.get("Targets"), list) else None
        w = self.w = tk.Toplevel(editor.w)
        kind = forms.NPC_TYPES[row.get("NpcType", 0)] if 0 <= row.get("NpcType", 0) < len(forms.NPC_TYPES) else "?"
        w.title("%s — %s" % (kind, show(row.get("Name", ""))))
        w.transient(editor.w)
        w.resizable(True, False)
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=12, pady=10)

        top = tk.Frame(body)
        top.pack(fill="x")
        face = tk.Frame(top, relief="sunken", bd=1)
        face.grid(row=0, column=0, rowspan=4, sticky="nw", padx=(0, 12))
        self.face = tk.Button(face, width=FACE, height=FACE, relief="flat", command=self.pick_face, text="?",
                              compound="center")
        self.face.pack(side="left")
        tk.Button(face, text="▾", width=1, relief="flat", command=self.pick_face).pack(side="left", fill="y")
        self._img = None

        tk.Label(top, text=tr("npc_name")).grid(row=0, column=1, sticky="e")
        self.name = tk.StringVar(value=show(row.get("Name", "")))
        tk.Entry(top, textvariable=self.name, width=44).grid(row=0, column=2, columnspan=3, sticky="w", padx=4,
                                                            pady=2)
        tk.Label(top, text=tr("npc_faction")).grid(row=1, column=1, sticky="e")
        self.fac_names = [tr("npc_fac_%d" % i) for i in range(3)]
        self.fac = ttk.Combobox(top, values=self.fac_names, state="readonly", width=12)
        fv = row.get("Faction", 0)
        self.fac.set(self.fac_names[fv] if 0 <= fv < 3 else str(fv))
        self.fac.grid(row=1, column=2, sticky="w", padx=4, pady=2)
        tk.Label(top, text="%s %s · %s %d" % (tr("npc_type"), kind, "Id", row.get("NpcTypeId", 0)),
                 fg="#666").grid(row=1, column=3, columnspan=2, sticky="w", padx=8)
        tk.Label(top, text=tr("npc_model")).grid(row=2, column=1, sticky="e")
        n_models = max(len(self.na.models), row.get("Model", 0) + 1)
        self.model = ttk.Combobox(top, width=40, values=[self.na.model_label(i) for i in range(n_models)])
        self.model.set(self.na.model_label(row.get("Model", 0)))
        self.model.grid(row=2, column=2, columnspan=2, sticky="w", padx=4, pady=2)
        self.model.bind("<<ComboboxSelected>>", lambda _e: self.show_face())
        self.model.bind("<Return>", lambda _e: self.show_face())
        self.model.bind("<FocusOut>", lambda _e: self.show_face())
        tk.Button(top, text=">>", width=4, command=self.view_3d).grid(row=2, column=4, sticky="w")
        mv = tk.Frame(top)
        mv.grid(row=3, column=1, columnspan=4, sticky="w", pady=2)
        tk.Label(mv, text=tr("npc_move_dist")).pack(side="left")
        self.mdist = tk.StringVar(value=str(row.get("MoveDistance", 0)))
        tk.Entry(mv, textvariable=self.mdist, width=7).pack(side="left", padx=(4, 12))
        tk.Label(mv, text=tr("npc_move_speed")).pack(side="left")
        self.mspeed = tk.StringVar(value=str(row.get("MoveSpeed", 0)))
        tk.Entry(mv, textvariable=self.mspeed, width=7).pack(side="left", padx=4)

        if "MerchantType" in row:
            from .merchantdlg import MERCHANT_TYPES
            mf = tk.Frame(body)
            mf.pack(fill="x", pady=(8, 0))
            tk.Label(mf, text=tr("npc_merchant")).pack(side="left")
            self.mtype = ttk.Combobox(mf, state="readonly", width=30,
                                      values=["%d · %s" % kv for kv in MERCHANT_TYPES.items()])
            mt = row.get("MerchantType", 0)
            self.mtype.set("%d · %s" % (mt, MERCHANT_TYPES.get(mt, "?")))
            self.mtype.pack(side="left", padx=4)
            n_items = len(row.get("Items") or []) if isinstance(row.get("Items"), list) else 0
            tk.Button(mf, text=tr("npc_items", n_items), command=self.merchant_items).pack(side="left", padx=8)
        else:
            self.mtype = None

        tk.Label(body, text=tr("npc_welcome"), anchor="w").pack(fill="x", pady=(10, 0))
        self.msg = tk.Text(body, height=4, width=70, wrap="word", font=("Segoe UI", 9))
        self.msg.insert("1.0", show(row.get("WelcomeMessage", "")))
        self.msg.pack(fill="x")

        self.tv = None
        if self.targets is not None:
            self._destinations(body)

        self.qlists = None
        if isinstance(row.get("InQuests"), list) and isinstance(row.get("OutQuests"), list):
            self._quests(body)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(bar, text=tr("npc_all_fields"), command=self.all_fields).pack(side="left")
        tk.Button(bar, text=tr("mx_npc_where") + "...", command=self.where).pack(side="left", padx=6)
        tk.Button(bar, text=tr("mx_npc_place") + "...", command=lambda: __import__(
            "sahtool.gui.monster_extra", fromlist=["x"]).place_npc(self.w, self.row.get("NpcType", 0),
                                                                    self.row.get("NpcTypeId", 0), self.name.get(),
                                                                    self.ed.sah)).pack(side="left")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
        w.bind("<Escape>", lambda _e: w.destroy())
        self.show_face()

    # ------------------------------------------------------------ cara y modelo
    def model_id(self):
        try:
            return int(self.model.get().split("·")[0].strip())
        except ValueError:
            return None

    def show_face(self):
        m = self.model_id()
        png = self.na.face_png(m) if m is not None else None
        if png:
            self._img = _photo(png)
            self.face.config(image=self._img, text="", width=FACE, height=FACE)
        else:
            self._img = None
            self.face.config(image="", text=tr("npc_no_face"), width=9, height=4)

    def pick_face(self):
        """Grilla con todas las caras: elegir una cambia el modelo (la cara es la del modelo)."""
        if not self.na.faces:
            messagebox.showinfo(tr("npc_faces"), tr("npc_no_faces"), parent=self.w)
            return
        d = tk.Toplevel(self.w)
        d.title(tr("npc_faces"))
        d.transient(self.w)
        d.geometry("700x520")
        tk.Label(d, text=tr("npc_faces_hint"), fg="#555", anchor="w", justify="left", wraplength=660).pack(
            fill="x", padx=10, pady=(8, 4))
        outer = tk.Frame(d)
        outer.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        cv = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv)
        inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=inner, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(-1 if e.delta > 0 else 1, "units"), add="+")
        d._imgs = []
        cur = self.model_id()
        cols = 10
        for k, m in enumerate(sorted(self.na.faces)):
            png = self.na.face_png(m, SMALL)
            f = tk.Frame(inner, bd=2, relief="solid" if m == cur else "flat",
                         highlightthickness=0, bg="#ff9a20" if m == cur else inner.cget("bg"))
            f.grid(row=k // cols * 2, column=k % cols, padx=2, pady=(2, 0))
            if png:
                img = _photo(png)
                d._imgs.append(img)
                b = tk.Button(f, image=img, relief="flat", command=lambda m=m: choose(m))
            else:
                b = tk.Button(f, text="?", width=6, height=3, relief="flat", command=lambda m=m: choose(m))
            b.pack()
            nm = self.na.models[m] if m < len(self.na.models) else ""
            tk.Label(inner, text=str(m), fg="#555", font=("Segoe UI", 7)).grid(row=k // cols * 2 + 1,
                                                                             column=k % cols)
            if nm:
                _tip(b, "%d · %s" % (m, nm))

        def choose(m):
            self.model.set(self.na.model_label(m))
            self.show_face()
            d.destroy()
        d.bind("<Escape>", lambda _e: d.destroy())

    def view_3d(self):
        m = self.model_id()
        if m is None or not self.na.mon_path:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=self.w)
            return
        try:
            from .model3d_view import ModelViewer
            ModelViewer(self.w, self.ed.sah, self.na.mon_path, m)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)

    # ------------------------------------------------------------ destinos
    def _destinations(self, body):
        tk.Label(body, text=tr("npc_dests"), font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x",
                                                                                          pady=(10, 2))
        g = tk.Frame(body)
        g.pack(fill="x")
        heads = (tr("gt_name"), tr("we_map"), "X", "Y", "Z", tr("gt_cost"))
        widths = (26, 20, 9, 8, 9, 8)
        for c, (h, wd) in enumerate(zip(heads, widths)):
            tk.Label(g, text=h, anchor="w").grid(row=0, column=c, sticky="w", padx=2)
        self.dest = []
        from .gatemap import map_ids
        from .. import mapnames
        mn = mapnames.names(self.ed.sah) if self.ed.sah is not None else {}
        self._mlabel = lambda m: mapnames.label(self.ed.sah, m, mn)
        ids = [self._mlabel(i) for i in map_ids(self.ed.sah)] if self.ed.sah is not None else []
        for r, t in enumerate(self.targets):
            vs = [tk.StringVar(value=show(t.get("TargetName", ""))),
                  tk.StringVar(value=self._mlabel(t.get("MapId", 0))),
                  tk.StringVar(value=show(t.get("X", 0))), tk.StringVar(value=show(t.get("Y", 0))),
                  tk.StringVar(value=show(t.get("Z", 0))), tk.StringVar(value=str(t.get("Cost", 0)))]
            for c, (v, wd) in enumerate(zip(vs, widths)):
                if c == 1:
                    e = ttk.Combobox(g, textvariable=v, width=wd, values=ids)
                    e.bind("<<ComboboxSelected>>", lambda _e: self.check_dests())
                else:
                    e = tk.Entry(g, textvariable=v, width=wd, justify="left" if c == 0 else "right")
                e.grid(row=r + 1, column=c, sticky="w", padx=2, pady=1)
                e.bind("<FocusOut>", lambda _e: self.check_dests())
            self.dest.append(vs)
        bar = tk.Frame(body)
        bar.pack(fill="x", pady=(4, 0))
        tk.Button(bar, text=tr("npc_on_map"), command=self.on_map).pack(side="left")
        self.dwarn = tk.Label(bar, text="", fg="#b01818", anchor="w", justify="left", wraplength=520)
        self.dwarn.pack(side="left", padx=8)
        self.check_dests()

    def _read_dests(self, strict=True):
        out = []
        for vs in self.dest:
            try:
                out.append(dict(Name=vs[0].get(), MapId=int(vs[1].get().split("·")[0].strip()), X=float(vs[2].get().replace(",", ".")),
                                Y=float(vs[3].get().replace(",", ".")), Z=float(vs[4].get().replace(",", ".")),
                                Cost=int(vs[5].get())))
            except ValueError:
                if strict:
                    raise ValueError(tr("npc_bad_dest", len(out) + 1))
                out.append(None)
        return out

    def check_dests(self):
        from .gatemap import check_target, load_map, map_ids
        if self.ed.sah is None:
            return
        ids = set(map_ids(self.ed.sah))
        msgs = []
        for k, t in enumerate(self._read_dests(strict=False)):
            if t is None:
                msgs.append("%d: %s" % (k + 1, tr("npc_bad_dest", k + 1)))
                continue
            if not t["MapId"] and not t["X"] and not t["Name"].strip():
                continue                                   # destino vacio
            cache = getattr(self, "_maps", None)
            if cache is None:
                cache = self._maps = {}
            if t["MapId"] not in cache:
                cache[t["MapId"]] = load_map(self.ed.sah, t["MapId"])[0] if t["MapId"] in ids else None
            b = check_target(cache[t["MapId"]], t, t["MapId"] in ids)
            if b:
                msgs.append("%s: %s" % (t["Name"] or k + 1, tr(b[0], *b[1:])))
        self.dwarn.config(text="\n".join(msgs))

    def on_map(self):
        """Abre los destinos sobre el minimapa y trae lo que se cambie ahi."""
        from .gatemap import GateMap
        try:
            cur = self._read_dests()
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        tmp = deepcopy(self.row)
        for src, t in zip(cur, tmp["Targets"]):
            t["MapId"], t["X"], t["Y"], t["Z"], t["Cost"] = src["MapId"], src["X"], src["Y"], src["Z"], src["Cost"]
            if show(t["TargetName"]) != src["Name"]:
                t["TargetName"].set(src["Name"])

        def back(r):
            for vs, t in zip(self.dest, r["Targets"]):
                vs[0].set(show(t["TargetName"]))
                vs[1].set(self._mlabel(t["MapId"]))
                for v, k in zip(vs[2:5], ("X", "Y", "Z")):
                    v.set(show(float(t[k])))
                vs[5].set(str(t.get("Cost", 0)))
            self.check_dests()
        GateMap(self.ed, tmp, back)

    def where(self):
        from .monster_extra import where_npc
        where_npc(self.w, self.row.get("NpcType", 0), self.row.get("NpcTypeId", 0), self.name.get(), self.ed.sah)

    # ------------------------------------------------------------ misiones
    def _quests(self, body):
        """Misiones que da (InQuests: empiezan en este NPC) y que recibe (OutQuests: se entregan aca)."""
        self.qnames = quest_names(self.ed.doc)
        f = tk.Frame(body)
        f.pack(fill="x", pady=(10, 0))
        self.qlists = {}
        for col, (key, title) in enumerate((("InQuests", tr("npc_q_in")), ("OutQuests", tr("npc_q_out")))):
            box = tk.LabelFrame(f, text=title, padx=4, pady=2)
            box.grid(row=0, column=col, sticky="nsew", padx=(0, 6) if col == 0 else 0)
            f.columnconfigure(col, weight=1, uniform="q")
            lb = tk.Listbox(box, height=5, activestyle="none", exportselection=False)
            lb.pack(fill="both", expand=True)
            ids = list(self.row.get(key) or [])
            self.qlists[key] = (lb, ids)
            self._fill_q(key)
            lb.bind("<Double-1>", lambda _e, k=key: self.open_quest(k))
            bb = tk.Frame(box)
            bb.pack(fill="x")
            tk.Button(bb, text=tr("npc_q_add"), command=lambda k=key: self.add_quest(k)).pack(side="left")
            tk.Button(bb, text=tr("npc_q_del"), command=lambda k=key: self.del_quest(k)).pack(side="left", padx=4)
        self.qwarn = tk.Label(body, text="", fg="#a05a00", anchor="w", justify="left", wraplength=640)
        self.qwarn.pack(fill="x")
        self.check_quests()

    def _fill_q(self, key):
        lb, ids = self.qlists[key]
        lb.delete(0, "end")
        for q in ids:
            lb.insert("end", "%d · %s" % (q, self.qnames.get(q, tr("npc_q_missing"))))

    def add_quest(self, key):
        lb, ids = self.qlists[key]

        def got(q):
            if q in ids:
                return
            ids.append(q)
            self._fill_q(key)
            lb.see("end")
            self.check_quests()
        pick_quest(self.w, self.qnames, got)

    def del_quest(self, key):
        lb, ids = self.qlists[key]
        for i in sorted(lb.curselection(), reverse=True):
            del ids[i]
        self._fill_q(key)
        self.check_quests()

    def open_quest(self, key):
        lb, ids = self.qlists[key]
        sel = lb.curselection()
        if not sel:
            return
        q = ids[sel[0]]
        qt = next((t for t in self.ed.doc.tables if t.title == "Quests"), None)
        row = next((r for _m, r in qt.rows if r.get("Id") == q), None) if qt is not None else None
        if row is None:
            return
        from .questform import QuestForm
        ed = self.ed

        def ok(r, changed):
            if changed:
                ed.modified.add(id(r))
                ed.changed_ever.add(id(r))
                ed.update_status()
        QuestForm(ed, qt, row, ok, parent=self.w)

    def check_quests(self):
        """Avisa si una mision de la lista dice que empieza / termina en otro NPC."""
        if self.qlists is None:
            return
        qt = next((t for t in self.ed.doc.tables if t.title == "Quests"), None)
        if qt is None:
            return
        by_id = {r.get("Id"): r for _m, r in qt.rows}
        me = (self.row.get("NpcType"), self.row.get("NpcTypeId"))
        msgs = []
        for key, a, b in (("InQuests", "StartNpcType", "StartNpcId"), ("OutQuests", "EndNpcType", "EndNpcId")):
            if len(self.qlists[key][1]) > MAX_LIST:          # el juego tiene 100 lugares (Data Studio)
                msgs.insert(0, tr("npc_q_toomany", len(self.qlists[key][1]), MAX_LIST))
            for q in self.qlists[key][1]:
                r = by_id.get(q)
                if r is None:
                    msgs.append(tr("npc_q_nofound", q))
                elif r.get(b) and (r.get(a), r.get(b)) != me:
                    msgs.append(tr("npc_q_other_" + key[:2].lower(), q, self.qnames.get(q, ""), r.get(a), r.get(b)))
        self.qwarn.config(text="\n".join(msgs[:6]) + ("\n..." if len(msgs) > 6 else ""))

    # ------------------------------------------------------------ mercader y todo
    def merchant_items(self):
        from .merchantdlg import MerchantDialog
        if not self._apply():
            return
        self.w.destroy()
        self._done()
        MerchantDialog(self.ed, self.row, lambda r: self.on_ok(r, True))

    def all_fields(self):
        from .formdlg import FormDialog
        if not self._apply():
            return
        self.w.destroy()
        self._done()
        FormDialog(self.ed, self.t, self.row, self.on_ok, title="%s · %s" % (self.ed.doc.kind, self.t.title))

    def _set(self, field, value):
        set_value(self.row, (field,), self.types.get(field, "u16"), str(value))

    def _apply(self):
        """Pasa lo de la ventana a la fila. False (y avisa) si algo no es valido."""
        try:
            if self.mdist.get().strip() == "" or self.mspeed.get().strip() == "":
                raise ValueError(tr("npc_bad_move"))
            m = self.model_id()
            if m is None:
                raise ValueError(tr("npc_bad_model"))
            dests = self._read_dests() if self.targets is not None else None
            snap = deepcopy(self.row)
            try:
                self._set("Model", m)
                self._set("MoveDistance", int(self.mdist.get()))
                self._set("MoveSpeed", int(self.mspeed.get()))
                fv = self.fac_names.index(self.fac.get()) if self.fac.get() in self.fac_names else self.row["Faction"]
                self._set("Faction", fv)
                if self.mtype is not None:
                    self._set("MerchantType", int(self.mtype.get().split()[0]))
            except Exception:
                self.row.clear()
                self.row.update(snap)
                raise
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        if show(self.row["Name"]) != self.name.get():
            self.row["Name"].set(self.name.get())
        msg = self.msg.get("1.0", "end-1c")
        if show(self.row["WelcomeMessage"]) != msg:
            self.row["WelcomeMessage"].set(msg)
        if self.qlists is not None:
            for key, (_lb, ids) in self.qlists.items():
                if list(self.row[key]) != ids:
                    self.row[key] = list(ids)
        if dests is not None:
            for src, t in zip(dests, self.row["Targets"]):
                t["MapId"], t["X"], t["Y"], t["Z"], t["Cost"] = (src["MapId"], src["X"], src["Y"], src["Z"],
                                                                 src["Cost"])
                if show(t["TargetName"]) != src["Name"]:
                    t["TargetName"].set(src["Name"])
        return True

    def _changed(self):
        def flat(v):
            if isinstance(v, dict):
                return {k: flat(x) for k, x in v.items()}
            if isinstance(v, list):
                return [flat(x) for x in v]
            return show(v)
        return flat(self.row) != flat(self.before)

    def _done(self):
        if self._changed():
            self.on_ok(self.row, True)

    def ok(self):
        if not self._apply():
            return
        if self.targets is not None:
            self.check_dests()
            if self.dwarn.cget("text") and not messagebox.askyesno(
                    self.w.title(), tr("gt_warn_q", self.dwarn.cget("text")), parent=self.w):
                return
        self.w.destroy()
        self._done()


def quest_names(doc):
    """{Id: nombre} de la pestana Quests del mismo NpcQuest."""
    qt = next((t for t in doc.tables if t.title == "Quests"), None)
    return {r.get("Id"): show(r.get("Name", "")) for _m, r in (qt.rows if qt is not None else [])}


def pick_quest(parent, names, on_pick, title=None):
    """Lista de misiones con buscador; doble clic / Enter elige."""
    from .refs import pick_list
    return pick_list(parent, title or tr("npc_q_pick"), [(k, "%d · %s" % (k, names[k])) for k in sorted(names)],
                     on_pick)


def _tip(widget, text):
    """Cartelito al pasar el mouse."""
    state = {}

    def show_(e):
        t = state["t"] = tk.Toplevel(widget)
        t.wm_overrideredirect(True)
        t.geometry("+%d+%d" % (e.x_root + 12, e.y_root + 12))
        tk.Label(t, text=text, bg="#ffffe0", relief="solid", bd=1, padx=4).pack()

    def hide(_e):
        t = state.pop("t", None)
        if t is not None:
            t.destroy()
    widget.bind("<Enter>", show_, add="+")
    widget.bind("<Leave>", hide, add="+")
