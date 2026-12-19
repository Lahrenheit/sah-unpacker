# -*- coding: utf-8 -*-
"""Paquete de contenido: llevar items, monstruos, sets, productos de la tienda o misiones de un cliente a otro (por
ejemplo del servidor de prueba al real) en un solo archivo .zip.

Exportar: se eligen filas del SData del cliente abierto y se arma un .zip con un data.sah / data.saf chiquitos que
traen el SData y todo lo que esas filas usan (el .ITM / .MLT / .MON con sus mallas, texturas y animaciones, y la hoja
de iconos), mas contenido.json con lo que se eligio.
Importar: se abre el .zip y pasa por «Importar de otro cliente» con esas filas ya elegidas: no reemplaza nada, cada
cosa va a un numero libre, con su modelo e icono, y arma el SQL para la base."""
import json
import os
import shutil
import tempfile
import time
import tkinter as tk
import zipfile
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata.schema import show
from .clientimport import PATHS, NAME_KEY, _name

KINDS = ("Item", "Monster", "SetItem", "Cash", "Quest")
MANIFEST = "contenido.json"


def _table(doc, kind):
    if kind == "Quest":
        return next(t for t in doc.tables if getattr(t, "title", "") == "Quests")
    return doc.tables[0]


def needed(sah, assets, kind, doc, rows):
    """{ruta en el data.sah (con /): bytes} de todo lo que hace falta para esas filas, y [avisos]."""
    from .tools import _entry_of
    from ..imaging import read_entry
    from ..archive import path_str
    from ..sdata.formats import SDataDoc
    from ..sdata import views
    from .. import itmtools as IT
    out, notes = {}, []

    def add_entry(path):
        e = _entry_of(sah, path.replace("/", "\\"))
        if e is not None:
            out[path.replace("\\", "/")] = read_entry(sah, e, 1 << 30)
            return True
        return False

    def add_asset(p):
        if p and p not in out:
            try:
                out[p] = assets.read(p)
            except Exception:  # noqa
                notes.append(tr("cp2_cant", p))

    add_entry(PATHS[kind])
    if kind in ("SetItem", "Cash", "Quest"):        # para mostrar los nombres de lo que usan
        add_entry(PATHS["Item"])
        add_entry(PATHS["Monster"])
        return out, notes
    if kind == "Monster":
        mp = assets.resolve("Monster/monster.MON") or assets.find("monster.MON", ("Monster",))
        if not mp:
            notes.append(tr("cp2_cant", "monster.MON"))
            return out, notes
        add_asset(mp)
        mon = SDataDoc("monster.MON", out[mp])
        recs = mon.root["Records"]
        for r in rows:
            mi = r.get("ModelId", 0)
            if not 0 <= mi < len(recs):
                continue
            rec = recs[mi]
            names = [show(v) for k, v in rec.items() if k.endswith("Animation") and show(v).strip()]
            for o in rec.get("Objects", []):
                names += [show(o.get("MeshName", "")), show(o.get("TextureName", ""))]
            for nm in names:
                if nm.strip() and "." in nm:            # LOAD y otros valores sin archivo no son archivos
                    p = assets.find(nm.strip(), ("Monster",))
                    if p:
                        add_asset(p)
                    else:
                        notes.append(tr("cp2_missing", nm.strip()))
        return out, notes
    # items: modelo + icono
    from ..iconmaker import IconSet
    groups = IT.armor_groups(assets)
    isets = {}
    for r in rows:
        typ = r.get("ItemType")
        model_files = []
        n = views.WEAPON_TYPES.get(typ)
        if n:
            p = assets.resolve("Item/%02d.ITM" % n)
            if p:
                model_files = [p]
        elif typ in views.ARMOR_TYPES:
            c = r.get("Country", 6)
            sides = ["light"] if c in (0, 1, 2) else ["fury"] if c in (3, 4, 5) else ["light", "fury"]
            for sd in sides:
                model_files += groups.get((views.ARMOR_TYPES[typ], sd), [])
        for mf in model_files:
            add_asset(mf)
            if mf not in out:
                continue
            d = SDataDoc(mf.rsplit("/", 1)[-1], out[mf])
            recs = d.root["Records"]
            mi = r.get("Model", 0)
            if not 0 <= mi < len(recs):
                continue
            want = {x.strip().lower() for x in IT.rec_names(d, recs[mi]) if x.strip()}
            for sah_path, nm in IT.needed_files(d, mf):
                if nm.strip().lower() in want:
                    p = assets.find(nm.strip(), (sah_path.rsplit("/", 1)[0],))
                    if p:
                        add_asset(p)
                    else:
                        notes.append(tr("cp2_missing", nm.strip()))
        if typ not in isets:
            isets[typ] = IconSet(sah, typ)
        slot = isets[typ].slots.get(r.get("Icon"))
        if slot:
            e = slot[0].entry
            out[path_str(e.parent.parts() + (e.name,), "/")] = read_entry(sah, e, 1 << 30)
    return out, notes


def build_pack(sah, kind, doc, rows, dest):
    """Arma el .zip en dest. Devuelve (archivos, avisos)."""
    from ..model3d.scenes import SahAssets
    from ..ops import cmd_pack
    assets = SahAssets(sah)
    files, notes = needed(sah, assets, kind, doc, rows)
    tmp = tempfile.mkdtemp(prefix="sahpack_")
    try:
        data = os.path.join(tmp, "data")
        for p, b in files.items():
            full = os.path.join(data, *[x for x in p.replace("\\", "/").split("/") if x])
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as fh:
                fh.write(b)
        out_sah = os.path.join(tmp, "pack", "data.sah")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_pack(data, out_sah)
        from .. import APP_VER
        man = {"kind": kind, "names": [_name(r, NAME_KEY[kind]) for r in rows], "files": sorted(files),
               "made": time.strftime("%Y-%m-%d %H:%M"), "by": "SAH Unpacker Tool " + APP_VER, "notes": notes}
        with zipfile.ZipFile(dest + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
            z.write(out_sah, "data.sah")
            z.write(os.path.splitext(out_sah)[0] + ".saf", "data.saf")
            z.writestr(MANIFEST, json.dumps(man, ensure_ascii=False, indent=1))
        os.replace(dest + ".tmp", dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return files, notes


def read_pack(path):
    """(manifiesto, carpeta temporal con data.sah / data.saf). ValueError si no es un paquete."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if MANIFEST not in names or "data.sah" not in names or "data.saf" not in names:
            raise ValueError(tr("cp2_not_pack"))
        man = json.loads(z.read(MANIFEST).decode("utf-8"))
        if man.get("kind") not in KINDS:
            raise ValueError(tr("cp2_not_pack"))
        tmp = tempfile.mkdtemp(prefix="sahpack_")
        for n in ("data.sah", "data.saf"):
            with open(os.path.join(tmp, n), "wb") as fh:
                fh.write(z.read(n))
    return man, tmp


def import_pack(app, path=None):
    title = tr("cp2_import")
    if app.st.get("s") is None:
        messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
        return None
    path = path or filedialog.askopenfilename(parent=app.root, title=title, filetypes=[(tr("cp2_files"), "*.zip")])
    if not path:
        return None
    try:
        man, tmp = read_pack(path)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        messagebox.showerror(title, "%s: %s" % (os.path.basename(path), e), parent=app.root)
        return None
    from .clientimport import ClientImport
    ci = ClientImport(app, man["kind"], src=os.path.join(tmp, "data.sah"), only=man.get("names", []),
                      title="%s: %s" % (title, os.path.basename(path)))
    if getattr(ci, "w", None) is not None and not ci.cands:
        messagebox.showinfo(title, tr("cp2_nothing"), parent=ci.w)
    return ci


class PackExport:
    def __init__(self, app):
        from .tools import _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        self.app = app
        title = tr("cp2_export")
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
            return
        self.docs = {}
        for k in KINDS:
            e = _entry_of(self.sah, PATHS[k])
            if e is not None:
                try:
                    self.docs[k] = SDataDoc(PATHS[k].rsplit("\\", 1)[-1], read_entry(self.sah, e, 1 << 30))
                except Exception:  # noqa
                    pass
        w = self.w = tk.Toplevel(app.root)
        w.title(title)
        w.geometry("860x600")
        tk.Label(w, text=tr("cp2_hint"), fg="#555", anchor="w", justify="left", wraplength=820).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        self.kinds = [k for k in KINDS if k in self.docs]
        self.kind = ttk.Combobox(top, state="readonly", width=30,
                                 values=[tr("cp2_k_" + k.lower()) for k in self.kinds])
        if self.kinds:
            self.kind.current(0)
        self.kind.pack(side="left")
        self.kind.bind("<<ComboboxSelected>>", lambda e: self.fill())
        tk.Label(top, text=tr("tl_search_btn")).pack(side="left", padx=(12, 2))
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q, width=30).pack(side="left")
        self.tv = ttk.Treeview(w, columns=("id", "name", "lv"), show="headings", height=18)
        for c, txt, wd in (("id", "Id", 90), ("name", tr("tl_col_name"), 520), ("lv", "Lv", 60)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        self.tv.pack(fill="both", expand=True, padx=10, pady=4)
        tk.Button(bar, text=tr("cp2_go"), font=("MS Sans Serif", 9, "bold"), command=self.export).pack(side="left")
        self.info = tk.Label(bar, text="", fg="#555", anchor="w")
        self.info.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        self.fill()

    def current(self):
        i = self.kind.current()
        return self.kinds[i] if 0 <= i < len(self.kinds) else None

    def fill(self):
        from .itemwizard import is_placeholder
        k = self.current()
        self.tv.delete(*self.tv.get_children())
        self.rows = []
        if k is None:
            return
        q = self.q.get().strip().lower()
        key = NAME_KEY[k]
        for n, (_m, r) in enumerate(_table(self.docs[k], k).rows):
            name = _name(r, key)
            if not name or (k == "Item" and is_placeholder(r)):
                continue
            ident = ("%s/%s" % (r.get("ItemType"), r.get("ItemTypeId")) if k == "Item" else
                     show(r.get({"SetItem": "Index", "Cash": "ProductCode", "Quest": "Id"}.get(k, ""), n)))
            if q and q not in name.lower() and q != ident.lower():
                continue
            self.rows.append(r)
            self.tv.insert("", "end", iid=str(len(self.rows) - 1),
                           values=(ident, name, r.get("MinLevel", r.get("Level", ""))))
        self.info.config(text=tr("ci_count", len(self.rows)))

    def export(self):
        title = self.w.title()
        k = self.current()
        sel = [self.rows[int(x)] for x in self.tv.selection()]
        if not sel or k is None:
            messagebox.showinfo(title, tr("iu_pick"), parent=self.w)
            return
        first = _name(sel[0], NAME_KEY[k])
        safe = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in first).strip() or "contenido"
        dest = filedialog.asksaveasfilename(parent=self.w, title=title, defaultextension=".zip",
                                            initialfile="paquete_%s%s.zip" % (safe, "" if len(sel) == 1 else
                                                                               "_y_%d_mas" % (len(sel) - 1)),
                                            filetypes=[(tr("cp2_files"), "*.zip")])
        if not dest:
            return
        self.info.config(text=tr("loading"))
        self.w.update()
        try:
            files, notes = build_pack(self.sah, k, self.docs[k], sel, dest)
        except Exception as e:  # noqa
            from .. import errlog
            errlog.exception("paquete de contenido")
            messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        msg = tr("cp2_done", len(sel), len(files), os.path.basename(dest))
        if notes:
            msg += "\n\n" + tr("cp2_notes", len(notes)) + "\n" + "\n".join(sorted(set(notes))[:10])
        self.info.config(text=tr("ci_count", len(self.rows)))
        messagebox.showinfo(title, msg, parent=self.w)
