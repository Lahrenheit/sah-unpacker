# -*- coding: utf-8 -*-
"""Ventanas de los .ITM / .MLT: filas sin usar (para armas y armaduras nuevas) e importar las filas que faltan de
otro .ITM / .MLT (de una carpeta o de otro data.sah) sin cambiar las que ya estan."""
import os
from tkinter import filedialog, messagebox

from ..i18n import tr
from .. import itmtools as IT


def _need_sah(app, title):
    if app.st.get("s") is None:
        messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
        return None
    return app.st["s"]


# ------------------------------------------------------------------ filas sin usar
def unused_window(app):
    from .tools import ResultsWindow, _entry_of
    from .model3d_view import ModelViewer
    from ..imaging import read_entry
    from ..sdata.formats import SDataDoc
    title = tr("iu_title")
    sah = _need_sah(app, title)
    if sah is None:
        return
    e = _entry_of(sah, "Item\\Item.SData")
    if e is None:
        messagebox.showinfo(title, tr("wm_no_items"), parent=app.root)
        return
    root = app.root
    root.config(cursor="watch")
    root.update_idletasks()
    try:
        from .itemwizard import is_placeholder
        doc = SDataDoc("Item.SData", read_entry(sah, e, 1 << 30))
        items = [r for _m, r in doc.tables[0].rows if not is_placeholder(r)]
        assets = ModelViewer.assets_for(sah)
        found = IT.unused(sah, assets, items)
    finally:
        root.config(cursor="")
    rows, paths = [], []
    for path, i, mesh, tex, state, n, _rs in found:
        if ":" in path:
            part, side, real = path.split(":", 2)
            shown = "%s · %s" % (tr("iu_part_" + part), tr("iu_" + side))
        else:
            real, shown = path, path.rsplit("/", 1)[-1]
        if state == "broken":
            txt = tr("iu_broken", n)
        else:
            txt = tr("iu_free")
        rows.append((shown, i, mesh, tex, txt))
        paths.append(real)
    nfree = sum(1 for r in found if r[4] == "free")

    def open_(r):
        k = rows.index(r)
        if found[k][4] == "free":
            ModelViewer(root, sah, paths[k], r[1])

    def chosen(win):
        sel = win.t.selection()
        if not sel:
            messagebox.showinfo(title, tr("iu_pick"), parent=win.w)
            return None
        return rows.index(win.rows[int(sel[0])])

    def make(win):
        k = chosen(win)
        if k is None:
            return
        p = found[k][0]
        if found[k][4] != "free":
            messagebox.showinfo(title, tr("iu_only_free"), parent=win.w)
            return
        import re
        from .weaponmaker import WeaponMaker
        if ":" in p:
            part, side, _real = p.split(":", 2)
            WeaponMaker(app, ("mlt", part, side), found[k][1])
            return
        m = re.search(r"(\d+)\.it[m2]$", p.lower())
        WeaponMaker(app, ("itm", int(m.group(1))) if m else None, found[k][1])

    def fix(win):
        k = chosen(win)
        if k is None:
            return
        if found[k][4] != "broken":
            messagebox.showinfo(title, tr("iu_only_broken"), parent=win.w)
            return
        free = [f[1] for f in found if f[0] == found[k][0] and f[4] == "free"]
        FixModel(app, doc, e, found[k], paths[k], free, win.w)
    ResultsWindow(root, title, [(tr("wl_file"), 200), ("Model", 60), (tr("wm_mesh"), 170), (tr("wm_tex"), 170),
                                (tr("qk_problem"), 300)], rows, on_open=open_,
                  info=tr("iu_info", nfree, len(found) - nfree),
                  extra_buttons=[(tr("iu_make"), make), (tr("iu_fix"), fix)])


class FixModel:
    """Items que apuntan a una fila que no existe: elegir otra fila del mismo archivo (sin usar o cualquiera), verla en
    3D y guardar el Item.SData con el Model nuevo."""

    def __init__(self, app, doc, entry, row, real, free, parent):
        import tkinter as tk
        from tkinter import ttk
        from .model3d_view import ModelViewer
        from ..sdata.schema import show
        self.app, self.doc, self.entry, self.items = app, doc, entry, row[6]
        self.real = real
        sah = app.st["s"]
        assets = ModelViewer.assets_for(sah)
        from ..model3d.scenes import open_asset
        d = open_asset(assets, real)
        self.recs = d.rows
        w = self.w = tk.Toplevel(parent)
        w.title(tr("iu_fix_title"))
        w.geometry("760x520")
        names = ", ".join(show(r.get("Name", "")).strip() for r in self.items[:6]) + (
            " ..." if len(self.items) > 6 else "")
        tk.Label(w, text=tr("iu_fix_hint", len(self.items), row[1], len(self.recs), names), fg="#555",
                 anchor="w", justify="left", wraplength=720).pack(fill="x", padx=10, pady=(8, 4))
        self.only = tk.IntVar(value=1)
        tk.Checkbutton(w, text=tr("wm_only_free"), variable=self.only, command=self.fill).pack(anchor="w", padx=10)
        self.free = set(free)
        self.tv = ttk.Treeview(w, columns=("n", "mesh", "tex"), show="headings", height=14, selectmode="browse")
        for c, t, wd in (("n", "#", 50), ("mesh", tr("wm_mesh"), 260), ("tex", tr("wm_tex"), 260)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w")
        self.tv.pack(fill="both", expand=True, padx=10)
        self.tv.bind("<Double-1>", lambda _e: self.view())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("iu_fix_go"), font=("MS Sans Serif", 9, "bold"), command=self.go).pack(side="left")
        tk.Button(bar, text=tr("btn_3d"), command=self.view).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, (_n, mesh, tex, _g) in enumerate(self.recs):
            if self.only.get() and i not in self.free:
                continue
            self.tv.insert("", "end", iid=str(i), values=(i, mesh, tex))

    def pick(self):
        sel = self.tv.selection()
        return int(sel[0]) if sel else None

    def view(self):
        from .model3d_view import ModelViewer
        i = self.pick()
        if i is not None:
            ModelViewer(self.w, self.app.st["s"], self.real, i)

    def go(self):
        i = self.pick()
        title = self.w.title()
        if i is None:
            messagebox.showinfo(title, tr("iu_pick"), parent=self.w)
            return
        if not messagebox.askyesno(title, tr("iu_fix_q", len(self.items), i), parent=self.w):
            return
        if self.app.readonly(title):
            return
        for r in self.items:
            r["Model"] = i
        from .sdata_editor import save_many_into_sah
        root = self.app.root
        n = len(self.items)
        self.w.destroy()
        app = self.app

        def fin(_t=None):
            messagebox.showinfo(title, tr("iu_fixed", n, i), parent=root)
            from .tools import offer_patch
            offer_patch(app, root)
        save_many_into_sah(self.app, [(self.entry, self.doc.to_bytes())], title, after=fin)


# ------------------------------------------------------------------ importar filas de otro .ITM / .MLT
def _with_patch(app, after):
    def run(text=None):
        if after is not None:
            after(text)
        from .tools import offer_patch
        offer_patch(app)
    return run


def _fetch(assets, other, their_dir, sah_path, name):
    """(ruta en el data.sah, bytes) de una malla / textura que falta, sacada del otro data.sah (other) o de la
    carpeta del archivo importado (their_dir); None si ya esta o no se encuentra; "" si no se encuentra."""
    sub = sah_path.rsplit("/", 2)[-2]
    folder = sah_path.rsplit("/", 1)[0]
    if assets.resolve(sah_path) or (sub.upper() == "DDS" and assets.texture_path(name, (folder,), search=False)):
        return None
    if other is not None:
        op = other.resolve(sah_path) or (other.texture_path(name, (folder,), search=False)
                                         if sub.upper() == "DDS" else None)
        if op:
            return folder + "/" + op.rsplit("/", 1)[-1], other.read(op)
    elif their_dir:
        fp = IT.find_on_disk(their_dir, sub, name)
        if fp:
            with open(fp, "rb") as fh:
                return folder + "/" + os.path.basename(fp), fh.read()
    return ""


def _find_ci(base, *parts):
    """Ruta en el disco sin importar mayusculas (base/parte1/parte2...)."""
    cur = base
    for p in parts:
        if not os.path.isdir(cur):
            return None
        hit = next((x for x in os.listdir(cur) if x.lower() == p.lower()), None)
        if hit is None:
            return None
        cur = os.path.join(cur, hit)
    return cur


def import_rows(app, path, parent=None, after=None):
    """path = ruta del .ITM / .MLT del data.sah abierto (Item/09.ITM). Pide el otro archivo y agrega lo que falta.
    En un .MLT se puede hacer en todos los .MLT de esa parte y faccion a la vez (mismo numero de fila en todos)."""
    from ..sdata.formats import SDataDoc
    from .model3d_view import ModelViewer
    from .tools import _entry_of
    title = tr("im_title")
    parent = parent or app.root
    sah = _need_sah(app, title)
    if sah is None:
        return
    ext = path.rsplit(".", 1)[-1].lower()
    group = None
    assets = ModelViewer.assets_for(sah)
    if ext == "mlt":
        for key, files in IT.armor_groups(assets).items():
            if any(f.lower() == path.lower() for f in files) and len(files) > 1:
                ans = messagebox.askyesnocancel(title, tr("im_group_q", len(files)), parent=parent)
                if ans is None:
                    return
                if ans:
                    group = files
                break
    src = filedialog.askopenfilename(parent=parent, title=tr("im_pick", path.rsplit("/", 1)[-1]),
                                     filetypes=[(path.rsplit("/", 1)[-1], "*." + ext), ("data.sah", "*.sah"),
                                                (tr("all_files"), "*.*")])
    if not src:
        return
    ours_e = _entry_of(sah, path.replace("/", "\\"))
    if ours_e is None:
        messagebox.showerror(title, tr("mp_cant", path), parent=parent)
        return
    other = None
    try:
        ours = SDataDoc(path.rsplit("/", 1)[-1], assets.read(path))
        if src.lower().endswith(".sah"):
            from ..archive import load_sah
            from ..model3d.scenes import SahAssets
            other = SahAssets(load_sah(src))
            op = other.resolve(path)
            if not op:
                messagebox.showerror(title, tr("im_not_in", path, src), parent=parent)
                return
            theirs = SDataDoc(op.rsplit("/", 1)[-1], other.read(op))
        else:
            with open(src, "rb") as fh:
                theirs = SDataDoc(os.path.basename(src), fh.read())
        if group:
            return _import_group(app, assets, other, src, path, group, ours, theirs, title, parent, after)
        added = IT.merge(ours, theirs)
    except Exception as e:  # noqa
        messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=parent)
        return
    if not added:
        messagebox.showinfo(title, tr("im_none"), parent=parent)
        return
    # mallas y texturas que hacen falta y no estan en el data.sah
    want = {}
    for _i, _n, m, t in added:
        for sah_path, name in IT.needed_files(ours, path):
            if name in (m, t):
                want[sah_path] = name
    files, missing = [], []
    for sah_path, name in sorted(want.items()):
        got = _fetch(assets, other, os.path.dirname(src), sah_path, name)
        if got == "":
            missing.append(name)
        elif got:
            files.append(got)
    first, last = added[0][1], added[-1][1]
    q = tr("im_q", len(added), first, last, path, len(files))
    if missing:
        q += "\n\n" + tr("im_missing", len(missing), ", ".join(missing[:8]) + (" ..." if len(missing) > 8 else ""))
    if not messagebox.askyesno(title, q, parent=parent):
        return
    if app.readonly(title):
        return
    from .sdata_editor import save_many_into_sah
    ModelViewer._assets = {}
    save_many_into_sah(app, [(ours_e, ours.to_bytes())] + files, title, after=_with_patch(app, after))


def _import_group(app, assets, other, src, path, group, ours, theirs, title, parent, after):
    """Las filas del otro .MLT que no estan en el tuyo, agregadas en todos los .MLT de la parte y faccion."""
    from ..sdata.formats import SDataDoc
    from .model3d_view import ModelViewer
    from .tools import _entry_of
    have = {IT.rec_key(ours, r) for r in ours.root["Records"]}
    idx = [i for i, r in enumerate(theirs.root["Records"]) if IT.rec_key(theirs, r)[0] and
           IT.rec_key(theirs, r) not in have]
    if not idx:
        messagebox.showinfo(title, tr("im_none"), parent=parent)
        return
    base = os.path.dirname(os.path.dirname(src))

    def their_doc_of(f):
        if other is not None:
            op = other.resolve(f)
            return SDataDoc(op.rsplit("/", 1)[-1], other.read(op)) if op else None
        if f.lower() == path.lower():
            return theirs
        parts = f.split("/")
        fp = _find_ci(base, parts[-2], parts[-1])
        if not fp:
            return None
        with open(fp, "rb") as fh:
            return SDataDoc(os.path.basename(fp), fh.read())
    docs, new_ids, names, lacking = IT.group_import(assets, group, their_doc_of, idx)
    flat = {n for pair in names for n in pair if n}
    files, missing, seen = [], [], set()
    for f, d in docs.items():
        their_dir = None
        if other is None:
            parts = f.split("/")
            their_dir = _find_ci(base, parts[-2])
        for sah_path, name in IT.needed_files(d, f):
            if name not in flat or sah_path.lower() in seen:
                continue
            seen.add(sah_path.lower())
            got = _fetch(assets, other, their_dir, sah_path, name)
            if got == "":
                missing.append(name)
            elif got:
                files.append(got)
    q = tr("im_group_done", len(idx), new_ids[0], new_ids[-1], len(docs), len(files))
    if lacking:
        q += "\n\n" + tr("im_group_lacking", len(lacking), ", ".join(f.rsplit("/", 1)[-1] for f in lacking[:6]))
    if missing:
        q += "\n\n" + tr("im_missing", len(missing), ", ".join(sorted(set(missing))[:8]))
    if not messagebox.askyesno(title, q, parent=parent):
        return
    if app.readonly(title):
        return
    items = []
    for f, d in docs.items():
        e = _entry_of(app.st["s"], f.replace("/", "\\"))
        if e is not None:
            items.append((e, d.to_bytes()))
    from .sdata_editor import save_many_into_sah
    ModelViewer._assets = {}
    save_many_into_sah(app, items + files, title, after=_with_patch(app, after))
    return new_ids
