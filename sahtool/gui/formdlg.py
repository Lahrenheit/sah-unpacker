# -*- coding: utf-8 -*-
"""Ventana de edicion de una fila de SData por secciones (como los editores de shStudio y GX Studio):
combos con el nombre de cada codigo, nombre del item / monstruo / NPC / quest al lado de cada ID, textos
largos en cuadros grandes y listas de quests (InQuests / OutQuests) como "1, 2, 3". Los campos que no estan
en ninguna seccion van a "Otros". Aceptar valida todo antes de cambiar nada."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show, Text, is_text
from ..sdata import forms

LIST_FIELDS = ("InQuests", "OutQuests")


class Lookups:
    """Nombres para mostrar al lado de los IDs (se cargan una vez por data.sah)."""
    _cache = {}

    def __init__(self, sah, doc):
        self.sah, self.doc = sah, doc
        key = id(sah)
        hit = Lookups._cache.get(key)
        if hit is None or hit[0] is not sah:
            Lookups._cache = {key: (sah, {})}
        self.store = Lookups._cache[key][1]

    def _load(self, what, fname, folder):
        if what in self.store:
            return self.store[what]
        out = {}
        if self.doc is not None and self.doc.name.lower() == fname.lower():
            src = self.doc
        else:
            src = None
            if self.sah is not None:
                try:
                    from ..imaging import read_entry
                    from ..sdata.formats import SDataDoc
                    f = self.sah.folder_by_parts((b"", folder.encode()))
                    e = f.find_file(fname.encode()) if f is not None else None
                    if e is not None:
                        src = SDataDoc(fname, read_entry(self.sah, e, 1 << 30))
                except Exception:  # noqa
                    src = None
        if src is not None:
            try:
                if what == "item":
                    for _m, r in src.tables[0].rows:
                        out[(r["ItemType"], r["ItemTypeId"])] = show(r["Name"])
                elif what == "mob":
                    for i, (_m, r) in enumerate(src.tables[0].rows):
                        out[i] = show(r["MobName"])
                elif what == "npc":
                    for t in src.tables[:-1]:
                        for _m, r in t.rows:
                            out[(r["NpcType"], r["NpcTypeId"])] = show(r["Name"])
                elif what == "quest":
                    for _m, r in src.tables[-1].rows:
                        out[r["Id"]] = show(r["Name"])
            except Exception:  # noqa
                out = {}
        if src is not self.doc:
            self.store[what] = out
        return out

    def name(self, ref, vals):
        kind = ref[0]
        try:
            if kind == "item":
                return self._load("item", "Item.SData", "item").get((int(vals[ref[1]]), int(vals[ref[2]])), "")
            if kind == "item_id":
                v = int(vals[None])
                return self._load("item", "Item.SData", "item").get(divmod(v, 1000), "")
            if kind == "mob":
                return self._load("mob", "Monster.SData", "monster").get(int(vals[None]), "")
            if kind == "npc":
                return self._load("npc", "NpcQuest.SData", "npcquest").get((int(vals[ref[1]]), int(vals[ref[2]])), "")
            if kind == "quest":
                return self._load("quest", "NpcQuest.SData", "npcquest").get(int(vals[None]), "")
        except (ValueError, KeyError, TypeError):
            return ""
        return ""


class FormDialog:
    def __init__(self, editor, table, row, on_ok, title=""):
        self.ed, self.t, self.row, self.on_ok = editor, table, row, on_ok
        kind = editor.doc.kind
        self.kind = kind
        self.layout = forms.layout_for(kind, table.title) or []
        self.cols = {c[0]: c for c in table.cols}
        self.refs = forms.REFS.get(kind, {})
        self.look = Lookups(editor.sah, editor.doc)
        w = self.w = tk.Toplevel(editor.w)
        name = show(row[table.name_col]) if table.name_col and table.name_col in row else ""
        w.title("%s — %s" % (title or tr("fm_title"), name))
        w.transient(editor.w)
        w.geometry("1100x760")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=(8, 4))
        self.icon_lbl = tk.Label(top)
        self.icon_lbl.pack(side="left")
        tk.Label(top, text=name, font=("Segoe UI", 12, "bold")).pack(side="left", padx=8)
        if kind in ("Item", "Monster") or (kind == "NpcQuest" and table.title != "Quests"):
            tk.Button(top, text=tr("btn_3d"), command=self.view_3d).pack(side="right")
        if kind == "Monster":
            idx = next((i for i, (_m, r) in enumerate(table.rows) if r is row), None)
            if idx is not None:
                from .monster_extra import where_spawns, open_drops
                tk.Button(top, text=tr("mx_where"), command=lambda: where_spawns(w, idx, name, editor.sah)).pack(
                    side="right", padx=4)
                tk.Button(top, text=tr("mx_drops"), command=lambda: open_drops(w, idx)).pack(side="right")
        # area con scroll
        outer = tk.Frame(w)
        outer.pack(fill="both", expand=True, padx=8)
        cv = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        body = tk.Frame(cv)
        win = cv.create_window(0, 0, window=body, anchor="nw")
        body.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfig(win, width=e.width))
        cv.bind_all("<MouseWheel>", lambda e: cv.winfo_exists() and cv.yview_scroll(-int(e.delta / 120), "units"))
        cv.bind_all("<Button-4>", lambda _e: cv.winfo_exists() and cv.yview_scroll(-3, "units"))
        cv.bind_all("<Button-5>", lambda _e: cv.winfo_exists() and cv.yview_scroll(3, "units"))
        self.widgets = {}                 # etiqueta -> (tipo, widget/var)
        self.hints = {}
        used = set()
        sections = [(s, [f for f in fl if f in self.cols or f in LIST_FIELDS]) for s, fl in self.layout]
        for _s, fl in sections:
            used.update(fl)
        rest = [c for c in self.cols if c not in used and not c.startswith("_")]
        if rest:
            sections.append((tr("fm_other"), rest))
        for title_, fields in sections:
            if not fields:
                continue
            lf = tk.LabelFrame(body, text=title_, font=("Segoe UI", 9, "bold"), padx=6, pady=4)
            lf.pack(fill="x", pady=4)
            # 3 columnas iguales si los campos son cortos; 2 si hay nombres largos o referencias con nombre
            ncol = 3 if all(len(f) <= 13 and f not in self.refs for f in fields) else 2
            lw = 14 if ncol == 3 else 22
            for c in range(ncol):
                lf.columnconfigure(c, weight=1, uniform="c")
            col = 0
            r = 0
            for f in fields:
                base = f.rsplit(".", 1)[-1]
                if base in forms.TEXT_FIELDS or base.startswith("CompletionMessage"):
                    if col:
                        r, col = r + 1, 0
                    cell = tk.Frame(lf)
                    cell.grid(row=r, column=0, columnspan=ncol, sticky="we", pady=2)
                    tk.Label(cell, text=f, width=lw, anchor="ne").pack(side="left", anchor="n", padx=(0, 4))
                    txt = tk.Text(cell, height=3, width=40, wrap="word", font=("Segoe UI", 9))
                    txt.insert("1.0", show(get(row, self.cols[f][1])))
                    txt.pack(side="left", fill="x", expand=True)
                    self.widgets[f] = ("text", txt)
                    r += 1
                    continue
                cell = tk.Frame(lf)
                cell.grid(row=r, column=col, sticky="we", pady=1)
                tk.Label(cell, text=f, width=lw, anchor="e").pack(side="left", padx=(0, 3))
                if f in LIST_FIELDS:
                    var = tk.StringVar(value=", ".join(str(x) for x in row.get(f, [])))
                    tk.Entry(cell, textvariable=var, width=28).pack(side="left")
                    self.widgets[f] = ("list", var)
                else:
                    cur = get(row, self.cols[f][1])
                    enum = forms.enum_for(kind, table.title, f)
                    var = tk.StringVar(value=show(cur))
                    if enum:
                        vals = ["%d · %s" % kv for kv in sorted(enum.items())]
                        cb = ttk.Combobox(cell, textvariable=var, values=vals, width=22 if ncol == 2 else 16)
                        try:
                            var.set("%d · %s" % (int(cur), enum[int(cur)]) if int(cur) in enum else show(cur))
                        except (TypeError, ValueError):
                            pass
                        cb.pack(side="left")
                    else:
                        wd = 28 if isinstance(cur, Text) else 10
                        tk.Entry(cell, textvariable=var, width=wd).pack(side="left")
                    self.widgets[f] = ("var", var)
                    if f in self.refs:
                        hint = tk.Label(cell, text="", fg="#1a5e9a", font=("Segoe UI", 8), anchor="w")
                        hint.pack(side="left", padx=4)
                        self.hints[f] = hint
                        var.trace_add("write", lambda *_a: self.update_hints())
                        for dep in self.refs[f][1:]:
                            if dep in self.widgets and self.widgets[dep][0] == "var":
                                self.widgets[dep][1].trace_add("write", lambda *_a: self.update_hints())
                col += 1
                if col == ncol:
                    col, r = 0, r + 1
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=8)
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right",
                                                                                                    padx=6)
        self.update_hints()
        self.show_icon()
        w.bind("<Escape>", lambda _e: w.destroy())

    # ------------------------------------------------------------ ayuda
    def _val(self, label):
        kind, wdg = self.widgets.get(label, (None, None))
        if kind == "var":
            return wdg.get().split(" · ")[0].strip()
        return None

    def update_hints(self):
        for f, lbl in self.hints.items():
            ref = self.refs[f]
            vals = {None: self._val(f)}
            for dep in ref[1:]:
                vals[dep] = self._val(dep) if dep in self.widgets else show(get(self.row, self.cols[dep][1]))
            lbl.config(text=self.look.name(ref, vals))

    def show_icon(self):
        import base64
        try:
            png = None
            if self.kind == "Item":
                png = self.ed.icons.item(self.row.get("ItemType", 0), self.row.get("Icon", 0))
            elif self.kind in ("Skill", "NpcSkill"):
                png = self.ed.icons.skill(self.row.get("Icon", 0))
            if png:
                self._img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
                self.icon_lbl.config(image=self._img)
        except Exception:  # noqa
            pass

    def view_3d(self):
        self.ed.view_3d_row(self.row, parent=self.w)

    # ------------------------------------------------------------ aceptar
    def ok(self):
        changes = []
        try:
            for f, (kind, wdg) in self.widgets.items():
                if kind == "list":
                    txt = wdg.get().replace(";", ",")
                    vals = [int(x) for x in txt.split(",") if x.strip()]
                    for v in vals:
                        if not -32768 <= v <= 32767:
                            raise ValueError("%s: %d fuera de rango" % (f, v))
                    changes.append((f, None, vals))
                    continue
                lab, path, typ = self.cols[f]
                new = wdg.get("1.0", "end-1c") if kind == "text" else wdg.get()
                if kind == "var" and " · " in new:
                    new = new.split(" · ")[0]
                if new != show(get(self.row, path)):
                    probe = {"v": Text(b"", "cp1252") if is_text(typ) else 0}
                    set_value(probe, ("v",), typ, new)            # valida antes de tocar la fila
                    changes.append((f, (path, typ), new))
        except ValueError as e:
            messagebox.showerror(tr("fm_title"), str(e), parent=self.w)
            return
        for f, spec, new in changes:
            if spec is None:
                self.row[f][:] = new
            else:
                set_value(self.row, spec[0], spec[1], new)
        self.w.destroy()
        self.on_ok(self.row, bool(changes))
