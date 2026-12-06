# -*- coding: utf-8 -*-
"""Probador 3D: un personaje (raza, sexo y tipo de clase) con las piezas de armadura que elijas del Item.SData
(casco, pechera, pantalón, guantes, botas), visto en el visor 3D con sus animaciones. Las piezas salen de los .MLT
de esa raza (el Model del item es el registro); sin pieza se usa la del primer juego del .MLX (ropa base)."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show
from ..sdata import views

PARTS = (("helmet", "ty_helmet"), ("upper", "ty_upper"), ("lower", "ty_lower"), ("hand", "ty_hand"),
         ("foot", "ty_foot"))
MLX_FIELD = {"upper": "Upper", "lower": "Lower", "hand": "Hands", "foot": "Boots"}


def bodies(assets):
    """[(etiqueta, carpeta, prefijo)] de los personajes que hay en el cliente (huwf, humm, elwr...)."""
    out = []
    for race, folder, prefix, role, _jobs, _c in views.BODIES:
        for g, gl in (("m", "M"), ("w", "F")):
            pfx = prefix + g + role
            if assets.resolve("Character/%s/%s_upper.MLT" % (folder, pfx)):
                out.append(("%s %s (%s) · %s" % (race, views.ROLE[role], gl, pfx), "Character/" + folder, pfx))
    return out


def compose(assets, folder, pfx, picks):
    """picks = {parte: numero de registro del .MLT o None}. Devuelve (superficies, animaciones)."""
    from ..model3d.scenes import _char_part, _first_mlt, _actions, _mlx_rows, ARMOR_POSE
    from ..model3d.core import Surface
    from ..model3d.tables import MltCatalog, name_at
    pose = assets.resolve("%s/%s" % (folder, ARMOR_POSE(pfx))) or ""
    base = {}
    mlx = assets.resolve("%s/%s.MLX" % (folder, pfx))
    if mlx:
        try:
            for rec in _mlx_rows(assets, mlx):
                if rec["UpperMesh"].text:
                    for part, fld in MLX_FIELD.items():
                        base[part] = (rec[fld + "Mesh"].text, rec[fld + "Texture"].text)
                    break
        except (ValueError, OSError, KeyError):
            pass
    surfaces, notes = [], []
    for part, _k in PARTS:
        idx = picks.get(part)
        mesh = tex = None
        cut = True
        if idx is not None:
            p = assets.resolve("%s/%s_%s.MLT" % (folder, pfx, part))
            if p:
                cat = MltCatalog(assets.read(p))
                if 0 <= idx < len(cat.records):
                    r = cat.records[idx]
                    mesh, tex = name_at(cat.meshes, r.mesh), name_at(cat.textures, r.texture)
                    cut = r.alpha == 0             # como el visor de .MLT
                else:
                    notes.append(tr("ty_no_rec", part, idx))
        if mesh is None and part in base:
            mesh, tex = base[part]
        if mesh:
            s = _char_part(assets, folder, mesh, tex, pose)
            if s:
                surfaces.append(Surface(s.mesh, s.texture, s.mesh_kind, cut, True, pose))
            else:
                notes.append(tr("ty_no_mesh", mesh))
    for extra in ("face", "hair"):
        if extra == "hair" and picks.get("helmet") is not None:
            continue                      # con casco no se muestra el pelo (como en el juego)
        hit = _first_mlt(assets, folder, pfx, extra)
        if hit:
            s = _char_part(assets, folder, hit[0], hit[1], pose)
            if s:
                surfaces.append(s)
    return surfaces, _actions(assets, folder, pfx), notes


class TryOn:
    def __init__(self, root, sah, item_rows=None, preselect=None):
        from .model3d_view import ModelViewer
        self.sah = sah
        self.assets = ModelViewer.assets_for(sah)
        self.bodies = bodies(self.assets)
        if not self.bodies:
            messagebox.showinfo(tr("ty_title"), tr("ty_nobody"), parent=root)
            return
        self.items = item_rows if item_rows is not None else self._load_items()
        self.viewer = None
        w = self.w = tk.Toplevel(root)
        w.title(tr("ty_title"))
        w.geometry("720x400")
        f = tk.Frame(w, padx=10, pady=8)
        f.pack(fill="both", expand=True)
        tk.Label(f, text=tr("ty_body")).grid(row=0, column=0, sticky="w")
        self.body = ttk.Combobox(f, state="readonly", width=44, values=[b[0] for b in self.bodies])
        self.body.grid(row=0, column=1, columnspan=2, sticky="w", pady=4)
        self.body.bind("<<ComboboxSelected>>", lambda _e: self.refill())
        tk.Label(f, text=tr("ty_filter")).grid(row=1, column=0, sticky="w")
        self.flt = tk.StringVar()
        tk.Entry(f, textvariable=self.flt, width=30).grid(row=1, column=1, sticky="w")
        tk.Button(f, text=tr("ty_apply_set"), command=self.apply_set).grid(row=1, column=2, sticky="w", padx=4)
        self.flt.trace_add("write", lambda *_: self.refill(keep=True))
        self.cbs = {}
        for r, (part, key) in enumerate(PARTS, 2):
            tk.Label(f, text=tr(key)).grid(row=r, column=0, sticky="w", pady=3)
            cb = ttk.Combobox(f, state="readonly", width=56)
            cb.grid(row=r, column=1, columnspan=2, sticky="w")
            self.cbs[part] = cb
        self.note = tk.Label(f, text=tr("ty_hint"), fg="#666", wraplength=580, justify="left")
        self.note.grid(row=8, column=0, columnspan=3, sticky="w", pady=(8, 4))
        bar = tk.Frame(f)
        bar.grid(row=9, column=0, columnspan=3, sticky="we", pady=6)
        tk.Button(bar, text=tr("ty_show"), font=("MS Sans Serif", 9, "bold"), command=self.show).pack(side="left")
        tk.Button(bar, text=tr("ty_clear"), command=self.clear).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.body.current(0)
        if preselect is not None:
            self._preselect(preselect)
        self.refill()
        if preselect is not None:
            self._pick_item(preselect)

    def _load_items(self):
        try:
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            from .tools import _entry_of
            e = _entry_of(self.sah, "Item\\Item.SData")
            return [r for _m, r in SDataDoc("Item.SData", read_entry(self.sah, e, 1 << 30)).tables[0].rows]
        except Exception:  # noqa
            return []

    def _cur_body(self):
        return self.bodies[max(0, self.body.current())]

    def _preselect(self, row):
        """Elegir un cuerpo que pueda usar ese item."""
        targets = {p.lower() for _l, p, _m in views.item_3d_targets(row, self.assets)}
        for i, (_lab, folder, pfx) in enumerate(self.bodies):
            part = views.ARMOR_TYPES.get(row.get("ItemType", 0))
            if part and ("%s/%s_%s.mlt" % (folder, pfx, part)).lower() in targets:
                self.body.current(i)
                return

    def refill(self, keep=False):
        _lab, folder, pfx = self._cur_body()
        flt = self.flt.get().strip().lower()
        self.opts = {}
        for part, _k in PARTS:
            path = ("%s/%s_%s.mlt" % (folder, pfx, part)).lower()
            lst = []
            for r in self.items:
                t = r.get("ItemType", 0)
                if views.ARMOR_TYPES.get(t) != part:
                    continue
                name = show(r.get("Name")).strip()
                if not name or name.startswith("?") or (flt and flt not in name.lower()):
                    continue
                if path not in {p.lower() for _l, p, _m in views.item_3d_targets(r, self.assets)}:
                    continue
                lst.append((r.get("MinLevel", 0), name, r.get("Model", 0), r))
            lst.sort(key=lambda x: (x[0], x[1]))
            self.opts[part] = lst
            cb = self.cbs[part]
            old = cb.get() if keep else ""
            vals = [tr("ty_default")] + ["%s  (Nv %s · Model %s)" % (n, lv, m) for lv, n, m, _r in lst]
            cb.config(values=vals)
            cb.set(old if old in vals else vals[0])

    def _pick_item(self, row):
        part = views.ARMOR_TYPES.get(row.get("ItemType", 0))
        if not part:
            return
        for i, (_lv, _n, _m, r) in enumerate(self.opts.get(part, [])):
            if r is row:
                self.cbs[part].current(i + 1)
                return

    def apply_set(self):
        """Con el filtro (por ejemplo «Nightmare»), elige en cada parte el primero que coincide."""
        for part, _k in PARTS:
            if self.opts.get(part):
                self.cbs[part].current(1)
        self.show()

    def clear(self):
        for cb in self.cbs.values():
            cb.current(0)

    def picks(self):
        out = {}
        for part, _k in PARTS:
            i = self.cbs[part].current()
            out[part] = self.opts[part][i - 1][2] if i > 0 else None
        return out

    def show(self):
        from ..model3d.scenes import Document, Scene
        from ..model3d.core import ModelChoice
        from .model3d_view import ModelViewer
        lab, folder, pfx = self._cur_body()
        try:
            surfaces, acts, notes = compose(self.assets, folder, pfx, self.picks())
        except Exception as e:  # noqa
            messagebox.showerror(tr("ty_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        if not surfaces:
            messagebox.showinfo(tr("ty_title"), tr("ty_empty"), parent=self.w)
            return
        self.note.config(text="\n".join(notes) if notes else tr("ty_hint"), fg="#b05a00" if notes else "#666")
        names = [self.cbs[p].get().split("  (")[0] for p, _k in PARTS if self.cbs[p].current() > 0]
        doc = Document((tr("ty_body"), tr("ty_pieces")), [(pfx, ", ".join(names) or tr("ty_default"))],
                       [Scene("armor", ModelChoice(pfx, tuple(surfaces)))], tr("ty_title"), {0: acts})
        try:
            if self.viewer is not None and self.viewer.win.winfo_exists():
                self.viewer.win.destroy()
        except (tk.TclError, AttributeError):
            pass
        self.viewer = ModelViewer(self.w, self.sah, "%s/%s.MLX" % (folder, pfx), 0,
                                  title="%s — %s" % (tr("ty_title"), lab), doc=doc)
