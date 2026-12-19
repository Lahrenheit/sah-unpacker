# -*- coding: utf-8 -*-
"""Importar items o monstruos de otro cliente (otro data.sah) sin reemplazar nada.

Items: se listan los del otro Item.SData cuyo numero (tipo / ItemTypeId) no esta en el tuyo (o esta pero vacio, ???)
y cuyo nombre no tenes en ese tipo. Al importar, cada item:
  - va a su mismo numero si esta libre (si no, al siguiente libre del tipo);
  - modelo de arma / escudo (.ITM): si tu .ITM tiene la misma fila (malla, textura, brillo) se usa esa; si no, se
    agrega al final y se copian las mallas y texturas que falten; armaduras (.MLT): se busca la misma fila en tu
    archivo; si no esta, queda el numero que traia y se avisa (agregar filas a todos los .MLT de una parte se hace con
    "Importar filas de otro..." en el visor 3D);
  - icono: si tu hoja ya tiene el mismo dibujo se usa ese; si no, va a una celda libre;
  - SQL para PS_GameDefs.dbo.Items.
Monstruos: los del otro Monster.SData cuyo nombre no tenes; van al final (MobID nuevo) con su modelo (.MON: misma
fila si ya la tenes, si no se agrega con sus mallas, texturas y animaciones) y un SQL que los crea en Mobs copiando un
monstruo tuyo de nivel parecido y poniendo los numeros que trae el cliente (sin drops)."""
import os
import tkinter as tk
from copy import deepcopy
from tkinter import ttk, filedialog, messagebox

import numpy as np

from ..i18n import tr
from ..sdata.schema import show
from .. import itmtools as IT


PATHS = {"Item": "Item\\Item.SData", "Monster": "Monster\\Monster.SData", "SetItem": "Item\\SetItem.SData",
         "Cash": "Cash.SData", "Quest": "Npc\\NpcQuest.SData"}
NAME_KEY = {"Item": "Name", "Monster": "MobName", "SetItem": "Name", "Cash": "ProductName", "Quest": "Name"}


def _name(r, key="Name"):
    return show(r.get(key, "")).strip()


class ClientImport:
    def __init__(self, app, kind="Item", src=None, only=None, title=None):
        from .tools import _entry_of
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from .model3d_view import ModelViewer
        self.app, self.kind = app, kind
        title = title or tr("ci_title_" + kind.lower())
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
            return
        self.spath = PATHS[kind]
        self.entry = _entry_of(self.sah, self.spath)
        if self.entry is None:
            messagebox.showinfo(title, tr("ci_no_file", self.spath), parent=app.root)
            return
        src = src or filedialog.askopenfilename(parent=app.root, title=tr("ci_pick"),
                                                filetypes=[("data.sah", "*.sah")])
        if not src:
            return
        from ..archive import load_sah
        from ..model3d.scenes import SahAssets
        try:
            self.osah = load_sah(src)
            oe = _entry_of(self.osah, self.spath)
            if oe is None:
                raise ValueError(tr("ci_no_file", self.spath))
            self.odoc = SDataDoc(os.path.basename(self.spath), read_entry(self.osah, oe, 1 << 30))
        except Exception as e:  # noqa
            messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=app.root)
            return
        self.doc = SDataDoc(os.path.basename(self.spath), read_entry(self.sah, self.entry, 1 << 30))
        self.assets = ModelViewer.assets_for(self.sah)
        self.oassets = SahAssets(self.osah)
        self.cands = self.candidates()
        if only is not None:                       # paquete de contenido: solo lo que trae
            want = {x.strip().lower() for x in only}
            self.cands = [c for c in self.cands if _name(c[0], NAME_KEY[kind]).lower() in want]
        w = self.w = tk.Toplevel(app.root)
        w.title(title)
        w.geometry("920x600")
        tk.Label(w, text=tr("ci_hint_" + kind.lower(), os.path.basename(src)), fg="#555", anchor="w",
                 justify="left", wraplength=880).pack(fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("tl_search_btn")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q, width=30).pack(side="left", padx=4)
        tk.Button(top, text=tr("ci_all"), command=lambda: self.tv.selection_set(self.tv.get_children())).pack(
            side="left", padx=6)
        cols = ("type", "id", "name", "lv", "state")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=18)
        for c, t, wd in (("type", tr("wm_type"), 60), ("id", "Id", 60), ("name", tr("tl_col_name"), 320),
                         ("lv", "Lv", 50), ("state", tr("ci_state"), 260)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "state")
        self.tv.pack(fill="both", expand=True, padx=10, pady=4)
        self.and_sql = tk.IntVar(value=1)
        tk.Checkbutton(w, text=tr("ci_sql"), variable=self.and_sql).pack(anchor="w", padx=10)
        self.drops = tk.IntVar(value=1)
        if kind == "Monster":
            tk.Checkbutton(w, text=tr("ci_drops"), variable=self.drops).pack(anchor="w", padx=10)
        self.npcs = []
        if kind == "Quest":
            for t in self.doc.tables:
                if getattr(t, "title", "") == "Quests":
                    continue
                for _m, r in t.rows:
                    if isinstance(r.get("InQuests"), list):
                        self.npcs.append((r.get("NpcType"), r.get("NpcTypeId"),
                                          "%s · %d/%d · %s" % (t.title, r.get("NpcType"), r.get("NpcTypeId"),
                                                               _name(r))))
            nf = tk.Frame(w)
            nf.pack(fill="x", padx=10)
            vals = [tr("ci_npc_none")] + [x[2] for x in self.npcs]
            self.giver = ttk.Combobox(nf, state="readonly", width=48, values=vals)
            self.taker = ttk.Combobox(nf, state="readonly", width=48, values=vals)
            for i, (cb, key) in enumerate(((self.giver, "ci_npc_give"), (self.taker, "ci_npc_take"))):
                tk.Label(nf, text=tr(key)).grid(row=i, column=0, sticky="w")
                cb.current(0)
                cb.grid(row=i, column=1, sticky="w", pady=1)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("ci_go"), font=("MS Sans Serif", 9, "bold"), command=self.go).pack(side="left")
        self.info = tk.Label(bar, text=tr("ci_count", len(self.cands)), fg="#555", anchor="w")
        self.info.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.fill()
        if only is not None:
            self.tv.selection_set(self.tv.get_children())

    # ------------------------------------------------------------ que falta
    @staticmethod
    def _table(doc, kind):
        if kind == "Quest":
            return next(t for t in doc.tables if getattr(t, "title", "") == "Quests")
        return doc.tables[0]

    def candidates(self):
        from .itemwizard import is_placeholder
        if self.kind in ("SetItem", "Cash", "Quest"):
            key = NAME_KEY[self.kind]
            ours = self._table(self.doc, self.kind).rows
            if self.kind == "Cash":
                pick = lambda r: show(r.get("ProductCode", "")).strip().lower()  # noqa: E731
                have = {pick(r) for _m, r in ours}
            elif self.kind == "SetItem":                 # el mismo nombre puede estar en Luz y en Furia
                pick = lambda r: (_name(r, key).lower(), tuple(  # noqa: E731
                    (i.get("Type"), i.get("TypeId")) for i in r.get("Items", []) if i.get("Type")))
                have = {pick(r) for _m, r in ours}
            else:
                have = {_name(r, key).lower() for _m, r in ours}
                pick = lambda r: _name(r, key).lower()  # noqa: E731
            out = []
            for _m, r in self._table(self.odoc, self.kind).rows:
                k = pick(r)
                if k and k not in have and _name(r, key):
                    out.append((r, tr("ci_new_row")))
            return out
        ours = self.doc.tables[0].rows
        out = []
        if self.kind == "Item":
            have = {(r.get("ItemType"), r.get("ItemTypeId")): r for _m, r in ours}
            names = {(r.get("ItemType"), _name(r).lower()) for _m, r in ours if not is_placeholder(r)}
            for _m, r in self.odoc.tables[0].rows:
                if is_placeholder(r):
                    continue
                key = (r.get("ItemType"), r.get("ItemTypeId"))
                if (key[0], _name(r).lower()) in names:
                    continue
                mine = have.get(key)
                if mine is not None and not is_placeholder(mine):
                    state = tr("ci_other_id")
                else:
                    state = tr("ci_same_id")
                out.append((r, state))
        else:
            names = {_name(r, "MobName").lower() for _m, r in ours}
            for i, (_m, r) in enumerate(self.odoc.tables[0].rows):
                n = _name(r, "MobName")
                if n and n.lower() not in names:
                    out.append((r, tr("ci_new_mob")))
        return out

    def fill(self):
        q = self.q.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        for k, (r, state) in enumerate(self.cands):
            if self.kind == "Item":
                vals = (r.get("ItemType"), r.get("ItemTypeId"), _name(r), r.get("MinLevel"), state)
            elif self.kind in ("SetItem", "Cash", "Quest"):
                ident = {"SetItem": "Index", "Cash": "ProductCode", "Quest": "Id"}[self.kind]
                vals = ("-", show(r.get(ident, "")), _name(r, NAME_KEY[self.kind]),
                        r.get("MinLevel", ""), state)
            else:
                vals = ("-", self.odoc_index(r), _name(r, "MobName"), r.get("Level"), state)
            if q and q not in " ".join(str(v) for v in vals).lower():
                continue
            self.tv.insert("", "end", iid=str(k), values=vals)

    def odoc_index(self, r):
        cache = self.__dict__.setdefault("_oidx", {id(x): i for i, (_m, x) in enumerate(self.odoc.tables[0].rows)})
        return cache.get(id(r), "")

    # ------------------------------------------------------------ archivos que faltan
    def _copy_file(self, name, prefer, files, missing):
        if not name or not name.strip():
            return
        name = name.strip()
        if self.assets.find(name, prefer) or any(p.rsplit("/", 1)[-1].lower() == name.lower() for p, _d in files):
            return
        op = self.oassets.find(name, prefer)
        if not op:
            missing.add(name)
            return
        files.append((op, self.oassets.read(op)))

    # ------------------------------------------------------------ importar
    def go(self):
        title = self.w.title()
        sel = [self.cands[int(x)][0] for x in self.tv.selection()]
        if not sel:
            messagebox.showinfo(title, tr("iu_pick"), parent=self.w)
            return
        if self.app.readonly(title):
            return
        try:
            res = self.import_items(sel) if self.kind == "Item" else self.import_mobs(sel) \
                if self.kind == "Monster" else self.import_simple(sel)
        except Exception as e:  # noqa
            from .. import errlog
            errlog.exception("importar de otro cliente")
            messagebox.showerror(title, "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        items, summary, script = res
        if not messagebox.askyesno(title, summary + "\n\n" + tr("ci_q"), parent=self.w):
            return
        from .sdata_editor import save_many_into_sah
        root = self.app.root
        self.w.destroy()

        def after(_t=None):
            messagebox.showinfo(title, summary, parent=root)
            if script:
                from .scriptdlg import ScriptDialog
                ScriptDialog(root, tr("ci_sql_title"), script, "importados.sql", tr("ci_sql_note"))
            from .tools import offer_patch
            offer_patch(self.app, root)
        srv = getattr(self, "_server_save", None)
        if srv:
            from .svmap_editor import save_file_with_bak
            save_file_with_bak(srv[0])(srv[1])
        from .model3d_view import ModelViewer
        ModelViewer._assets = {}
        save_many_into_sah(self.app, items, title, after=after)

    def import_items(self, sel):
        from ..sdata import views, sql
        from ..sdata.formats import SDataDoc
        from ..iconmaker import IconSet
        from .tools import _entry_of
        from ..imaging import read_entry
        t = self.doc.tables[0]
        orows = self.odoc.tables[0].rows
        isets, oisets, itms, files, missing, notes, made = {}, {}, {}, [], set(), [], []
        armor_wait = []
        for r in sel:
            typ = r.get("ItemType")
            new = deepcopy(r)
            # --- modelo
            n = views.WEAPON_TYPES.get(typ)
            if n:
                op = self.oassets.resolve("Item/%02d.ITM" % n)
                mp = self.assets.resolve("Item/%02d.ITM" % n)
                if op and mp:
                    if n not in itms:
                        itms[n] = (mp, SDataDoc(mp.rsplit("/", 1)[-1], self.assets.read(mp)),
                                   SDataDoc(op.rsplit("/", 1)[-1], self.oassets.read(op)))
                    _mp, mine, theirs = itms[n]
                    recs = theirs.root["Records"]
                    mi = r.get("Model", 0)
                    if 0 <= mi < len(recs):
                        key = IT.rec_key(theirs, recs[mi])
                        hit = next((k for k, x in enumerate(mine.root["Records"]) if IT.rec_key(mine, x) == key),
                                   None)
                        if hit is None:
                            one = SDataDoc(op.rsplit("/", 1)[-1], theirs.to_bytes())
                            one.root["Records"][:] = [one.root["Records"][mi]]
                            added = IT.merge(mine, one)
                            hit = added[0][1] if added else mi
                            want = {added[0][2], added[0][3]} if added else set()
                            for sah_path, nm in IT.needed_files(mine, mp):
                                if nm in want:
                                    self._copy_file(nm, (sah_path.rsplit("/", 1)[0],), files, missing)
                        new["Model"] = hit
            elif typ in views.ARMOR_TYPES:
                files = self._armor_files(typ, r.get("Country", 6))
                if files:
                    j = self._same_armor_row(files, r.get("Model", 0))
                    if j is None:
                        armor_wait.append((new, tuple(files), r.get("Model", 0)))
                    else:
                        new["Model"] = j
                else:
                    notes.append(_name(r))
            # --- icono
            if typ not in isets:
                isets[typ] = IconSet(self.sah, typ, self.doc.tables[0].rows)
                oisets[typ] = IconSet(self.osah, typ, orows)
            ic = r.get("Icon")
            if ic in oisets[typ].slots and ic in isets[typ].slots:
                px = oisets[typ].rgba(ic)
                same = next((k for k in isets[typ].icons() if np.array_equal(isets[typ].rgba(k), px)), None)
                if same is None:
                    free = isets[typ].first_free()
                    if free:
                        isets[typ].put(free, px)
                        same = free
                new["Icon"] = same if same is not None else ic
            # --- lugar en el Item.SData
            t = self.doc.tables[0]
            slot = self._place(t, typ, r.get("ItemTypeId"))
            if slot is None:
                notes.append(tr("iw_full", typ))
                continue
            kind, val = slot
            if kind == "reuse":
                val.clear()
                val.update(new)
                made.append(val)
            else:
                base_idx = next(i for i, (_m, x) in enumerate(t.rows) if x.get("ItemType") == typ)
                row = self.doc.duplicate(t, base_idx)
                row.clear()
                row.update(new)
                row["ItemTypeId"] = val
                made.append(row)
            self.doc.rebuild_tables()
        # armaduras que no estan: se agregan sus filas en todos los .MLT de la parte (mismo numero en todos)
        armor_docs = {}
        for files_key in sorted({w[1] for w in armor_wait}):
            idx = sorted({w[2] for w in armor_wait if w[1] == files_key})
            docs, new_ids, names, _lacking = IT.group_import(self.assets, list(files_key), self._their_mlt, idx)
            remap = dict(zip(idx, new_ids))
            for row, fk, i in armor_wait:
                if fk == files_key:
                    for x in made:
                        if x.get("Name") is row.get("Name") or x is row:
                            x["Model"] = remap[i]
                    row["Model"] = remap[i]
            armor_docs.update(docs)
            flat = {n for pair in names for n in pair if n}
            for f, d in docs.items():
                for sah_path, nm in IT.needed_files(d, f):
                    if nm in flat:
                        self._copy_file(nm, (sah_path.rsplit("/", 1)[0],), files, missing)
        if armor_wait:
            self.doc.rebuild_tables()
        items = [(self.entry, self.doc.to_bytes())]
        for f, d in armor_docs.items():
            e = _entry_of(self.sah, f.replace("/", "\\"))
            if e is not None:
                items.append((e, d.to_bytes()))
        for ist in isets.values():
            items += ist.saved()
        for n, (mp, mine, _th) in itms.items():
            e = _entry_of(self.sah, mp.replace("/", "\\"))
            if e is not None and mine.to_bytes() != read_entry(self.sah, e, 1 << 30):
                items.append((e, mine.to_bytes()))
        items += [(p.replace("/", "\\"), d) for p, d in files]
        lines = [tr("ci_done_items", len(made), len(files))]
        if notes:
            lines.append(tr("ci_armor_note", len(notes)))
        if missing:
            lines.append(tr("im_missing", len(missing), ", ".join(sorted(missing)[:8])))
        script = None
        if self.and_sql.get() and made:
            ids = {id(x) for x in made}
            script = sql.generate(self.doc, [(m, x) for m, x in self.doc.tables[0].rows if id(x) in ids], "upsert")
        return items, "\n".join(lines), script

    # ------------------------------------------------------------ armaduras (.MLT de una parte)
    def _armor_files(self, typ, country):
        from ..sdata import views
        groups = self.__dict__.setdefault("_groups", IT.armor_groups(self.assets))
        part = views.ARMOR_TYPES.get(typ)
        sides = ["light"] if country in (0, 1, 2) else ["fury"] if country in (3, 4, 5) else ["light", "fury"]
        out = []
        for sd in sides:
            out += groups.get((part, sd), [])
        return out

    def _their_mlt(self, f):
        from ..sdata.formats import SDataDoc
        cache = self.__dict__.setdefault("_their", {})
        if f not in cache:
            op = self.oassets.resolve(f)
            cache[f] = SDataDoc(op.rsplit("/", 1)[-1], self.oassets.read(op)) if op else None
        return cache[f]

    def _same_armor_row(self, files, mi):
        """La fila de tus .MLT que es la misma que la fila mi del otro cliente en TODOS los archivos de la parte
        (mismo numero en todos), o None."""
        from ..sdata.formats import SDataDoc
        mine = self.__dict__.setdefault("_mine", {})
        common = None
        for f in files:
            th = self._their_mlt(f)
            if th is None or not 0 <= mi < len(th.root["Records"]):
                continue
            if f not in mine:
                mine[f] = SDataDoc(f.rsplit("/", 1)[-1], self.assets.read(f))
            d = mine[f]
            k = IT.rec_key(th, th.root["Records"][mi])
            hits = {j for j, x in enumerate(d.root["Records"]) if IT.rec_key(d, x) == k}
            common = hits if common is None else common & hits
            if not common:
                return None
        return min(common) if common else None

    @staticmethod
    def _place(t, typ, want):
        from .itemwizard import is_placeholder
        same = {r.get("ItemTypeId"): r for _m, r in t.rows if r.get("ItemType") == typ}
        if not same:
            return None
        if want not in same:
            return "new", want
        if is_placeholder(same[want]):
            return "reuse", same[want]
        return IT.free_slot(t, typ)

    def import_mobs(self, sel):
        from ..sdata.formats import SDataDoc
        from ..sdata import dbimport
        from .tools import _entry_of
        from .placemob import mob_copy_sql
        t = self.doc.tables[0]
        mp = self.assets.resolve("Monster/monster.MON") or self.assets.find("monster.MON", ("Monster",))
        op = self.oassets.resolve("Monster/monster.MON") or self.oassets.find("monster.MON", ("Monster",))
        mine = SDataDoc("monster.MON", self.assets.read(mp)) if mp else None
        theirs = SDataDoc("monster.MON", self.oassets.read(op)) if op else None

        def key(rec):
            objs = tuple((show(o.get("MeshName", "")).lower(), show(o.get("TextureName", "")).lower())
                         for o in rec.get("Objects", []))
            return show(rec.get("Name", "")).lower(), objs
        files, missing, made, mon_changed = [], set(), [], False
        lst = t.rows[0][0].get("list")
        levels = [(i, r.get("Level", 0)) for i, (_m, r) in enumerate(t.rows) if _name(r, "MobName")]
        script = []
        cols = dbimport._mapping("Monster")
        for r in sel:
            new = deepcopy(r)
            if mine is not None and theirs is not None:
                recs = theirs.root["Records"]
                mi = r.get("ModelId", 0)
                if 0 <= mi < len(recs):
                    k = key(recs[mi])
                    hit = next((j for j, x in enumerate(mine.root["Records"]) if key(x) == k), None)
                    if hit is None:
                        rec = deepcopy(recs[mi])
                        mine.root["Records"].append(rec)
                        hit = len(mine.root["Records"]) - 1
                        mon_changed = True
                        for kk, v in rec.items():
                            if kk.endswith("Animation") and show(v).strip():
                                self._copy_file(show(v), ("Monster",), files, missing)
                        for o in rec.get("Objects", []):
                            self._copy_file(show(o.get("MeshName", "")), ("Monster",), files, missing)
                            self._copy_file(show(o.get("TextureName", "")), ("Monster",), files, missing)
                    new["ModelId"] = hit
            lst.append(new)
            self.doc.rebuild_tables()
            mid = len(self.doc.tables[0].rows) - 1
            made.append(mid)
            lv = new.get("Level", 0)
            base = min(levels, key=lambda x: abs(x[1] - lv))[0] if levels else 1
            nm = _name(new, "MobName")[:40]
            s = mob_copy_sql(base, mid, nm)
            if not self.drops.get():
                s = s.replace("INSERT INTO dbo.MobItems", "-- (sin drops) INSERT INTO dbo.MobItems").replace(
                    "    SELECT %d, [ItemOrder]" % mid, "--     SELECT %d, [ItemOrder]" % mid)
            sets = []
            for dbcol, f in cols:
                if f in new and dbcol.lower() not in ("mobid", "mobname"):
                    v = new.get(f)
                    if isinstance(v, (int, float)):
                        sets.append("[%s] = %s" % (dbcol, int(v) if float(v).is_integer() else v))
            if sets:
                s = s.replace("COMMIT TRANSACTION;", "UPDATE dbo.Mobs SET %s WHERE [MobID] = %d;\nCOMMIT TRANSACTION;"
                              % (", ".join(sets), mid))
            script.append(s)
        items = [(self.entry, self.doc.to_bytes())]
        if mon_changed:
            e = _entry_of(self.sah, mp.replace("/", "\\"))
            if e is not None:
                items.append((e, mine.to_bytes()))
        items += [(p.replace("/", "\\"), d) for p, d in files]
        lines = [tr("ci_done_mobs", len(made), made[0] if made else 0, made[-1] if made else 0, len(files))]
        if missing:
            lines.append(tr("im_missing", len(missing), ", ".join(sorted(missing)[:8])))
        return items, "\n".join(lines), ("\n".join(script) if self.and_sql.get() else None)

    # ------------------------------------------------------------ sets, productos de la tienda y misiones
    def _known_items(self):
        from .itemwizard import is_placeholder
        if "_items" not in self.__dict__:
            from .tools import _entry_of
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            e = _entry_of(self.sah, "Item\\Item.SData")
            rows = SDataDoc("Item.SData", read_entry(self.sah, e, 1 << 30)).tables[0].rows if e else []
            self._items = {(r.get("ItemType"), r.get("ItemTypeId")) for _m, r in rows if not is_placeholder(r)}
            e = _entry_of(self.sah, "Monster\\Monster.SData")
            mobs = SDataDoc("Monster.SData", read_entry(self.sah, e, 1 << 30)).tables[0].rows if e else []
            self._mobs = {i for i, (_m, r) in enumerate(mobs) if _name(r, "MobName")}
            npcs = set()
            for t in self.doc.tables if self.kind == "Quest" else ():
                if getattr(t, "title", "") != "Quests":
                    for _m, r in t.rows:
                        npcs.add((r.get("NpcType"), r.get("NpcTypeId")))
            self._npcs = npcs
        return self._items

    def missing_refs(self, row):
        """Cuantos items / monstruos / NPC que usa la fila no existen en tu cliente."""
        items = self._known_items()
        miss = 0

        def walk(x):
            nonlocal miss
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == "Type" and "TypeId" in x and v:
                        miss += (v, x["TypeId"]) not in items
                    elif k.startswith("ItemType") and not k.startswith("ItemTypeId") and v:
                        tid = x.get("ItemTypeId" + k[len("ItemType"):])
                        if tid is not None:
                            miss += (v, tid) not in items
                    elif k in ("ItemId",) and v:
                        miss += (v // 1000, v % 1000) not in items
                    elif ("MobId" in k) and v and isinstance(v, int):
                        miss += v not in self._mobs
                    elif k in ("StartNpcType", "EndNpcType") and v:
                        miss += (v, x.get(k.replace("Type", "Id"))) not in self._npcs
                    else:
                        walk(v)
            elif isinstance(x, list):
                for y in x:
                    walk(y)
        walk(row)
        return miss

    def import_simple(self, sel):
        from ..sdata.formats import SDataDoc
        from ..sdata import sql
        t = self._table(self.doc, self.kind)
        lst = t.rows[0][0].get("list") if t.rows else None
        if lst is None:
            raise ValueError(self.spath)
        made, bad = [], 0
        ident = {"SetItem": "Index", "Quest": "Id"}.get(self.kind)
        used = {r.get(ident) for _m, r in t.rows} if ident else set()
        remap = {}
        for r in sel:
            new = deepcopy(r)
            if ident:
                want = r.get(ident)
                if want in used:
                    want = max(x for x in used if isinstance(x, int)) + 1
                remap[r.get(ident)] = want
                new[ident] = want
                used.add(want)
            bad += 1 if self.missing_refs(r) else 0
            lst.append(new)
            made.append(new)
        if self.kind == "Quest":                       # misiones encadenadas que vinieron juntas
            for q in made:
                if q.get("PreviousQuestId") in remap:
                    q["PreviousQuestId"] = remap[q["PreviousQuestId"]]
                for res in q.get("Results", []) or []:
                    if isinstance(res, dict) and res.get("NextQuestId") in remap:
                        res["NextQuestId"] = remap[res["NextQuestId"]]
        giver = taker = None
        if self.kind == "Quest":
            giver = self.npcs[self.giver.current() - 1][:2] if self.giver.current() > 0 else None
            taker = self.npcs[self.taker.current() - 1][:2] if self.taker.current() > 0 else None
            for q in made:
                if giver:
                    q["StartNpcType"], q["StartNpcId"] = giver
                if taker:
                    q["EndNpcType"], q["EndNpcId"] = taker
            self._attach(self.doc, made, giver, taker)
        self.doc.rebuild_tables()
        items = [(self.entry, self.doc.to_bytes())]
        lines = [tr("ci_done_rows", len(made))]
        if giver or taker:
            lines.append(tr("ci_npc_done", len(made)))
        if bad:
            lines.append(tr("ci_refs", bad))
        script = None
        if self.kind == "Quest":
            from .tools import _server_file
            srv = _server_file("NpcQuest.SData")
            if srv:
                with open(srv, "rb") as fh:
                    sdoc = SDataDoc("NpcQuest.SData", fh.read())
                st = self._table(sdoc, "Quest")
                slst = st.rows[0][0].get("list")
                have = {_name(r).lower(): r for _m, r in st.rows}
                srows = []
                for q in made:
                    r = have.get(_name(q).lower())
                    if r is None:
                        r = deepcopy(q)
                        slst.append(r)
                    srows.append(r)
                    if giver:                    # la que ya estaba en el servidor tambien cambia de NPC
                        r["StartNpcType"], r["StartNpcId"] = giver
                    if taker:
                        r["EndNpcType"], r["EndNpcId"] = taker
                self._attach(sdoc, srows, giver, taker)
                sdoc.rebuild_tables()
                self._server_save = (srv, sdoc.to_bytes())
                lines.append(tr("ci_quest_srv"))
            if not (giver or taker):
                lines.append(tr("ci_quest_npc"))
        elif self.kind == "Cash" and self.and_sql.get():
            ids = {id(x) for x in made}
            t2 = self._table(self.doc, self.kind)
            script = sql.generate(self.doc, [(m, x) for m, x in t2.rows if id(x) in ids], "upsert")
        return items, "\n".join(lines), script

    @staticmethod
    def _attach(doc, quests, giver, taker):
        """Agrega las misiones a la lista del NPC que las da (InQuests) y del que las recibe (OutQuests)."""
        for t in doc.tables:
            if getattr(t, "title", "") == "Quests":
                continue
            for _m, r in t.rows:
                key = (r.get("NpcType"), r.get("NpcTypeId"))
                for who, field in ((giver, "InQuests"), (taker, "OutQuests")):
                    if not who or not isinstance(r.get(field), list):
                        continue
                    ids = [q.get("Id") for q in quests]
                    if key == tuple(who):
                        r[field].extend(i for i in ids if i not in r[field])
                    else:                        # deja de estar en el NPC que la tenia antes
                        r[field][:] = [i for i in r[field] if i not in ids]
