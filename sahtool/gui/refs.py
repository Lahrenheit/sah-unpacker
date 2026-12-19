# -*- coding: utf-8 -*-
"""Datos del cliente para mostrar nombres e iconos al lado de los numeros (items, monstruos, NPC, habilidades de
monstruo). Se leen una vez por data.sah; si la ventana edita uno de esos archivos se usa el documento abierto."""
import base64
import tkinter as tk

from ..sdata.schema import show


def _doc(sah, folder, fname):
    if sah is None:
        return None
    try:
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        f = sah.folder_by_parts((b"", folder.encode()))
        e = f.find_file(fname.encode()) if f is not None else None
        return SDataDoc(fname, read_entry(sah, e, 1 << 30)) if e is not None else None
    except Exception:  # noqa
        return None


class ClientRefs:
    _cache = {}

    def __init__(self, sah):
        self.sah = sah
        self._items = self._mobs = self._npcs = self._nskills = None
        self._icons = None
        self._img = {}

    @classmethod
    def of(cls, sah):
        hit = cls._cache.get(id(sah))
        if hit is None or hit.sah is not sah:
            hit = cls._cache[id(sah)] = cls(sah)
        return hit

    # ------------------------------------------------------------ tablas
    def items(self, doc=None):
        """{(ItemType, ItemTypeId): (nombre, Icon)}"""
        src = doc if doc is not None and doc.kind == "Item" else None
        if src is None and self._items is not None:
            return self._items
        d = src or _doc(self.sah, "item", "Item.SData")
        out = {}
        full = {}
        cls = ("AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue", "AttackMage", "DefenseMage")
        for _m, r in (d.tables[0].rows if d is not None else []):
            k = (r.get("ItemType", 0), r.get("ItemTypeId", 0))
            out[k] = (show(r.get("Name", "")), r.get("Icon", 0))
            full[k] = {"classes": tuple(bool(r.get(c, 1)) for c in cls), "MinLevel": r.get("MinLevel", 0),
                       "Country": r.get("Country", 0)}
        if src is None:
            self._items = out
            self._full = full
        return out

    def item_info(self, item_type, type_id):
        """{"classes": (6 bools), "MinLevel", "Country"} del item o None."""
        if self._items is None:
            self.items()
        return getattr(self, "_full", {}).get((item_type, type_id))

    def mobs(self, doc=None):
        """[nombre] por MobID (= numero de fila de Monster.SData)."""
        src = doc if doc is not None and doc.kind == "Monster" else None
        if src is None and self._mobs is not None:
            return self._mobs
        d = src or _doc(self.sah, "monster", "Monster.SData")
        out = [show(r.get("MobName", "")) for _m, r in (d.tables[0].rows if d is not None else [])]
        if src is None:
            self._mobs = out
        return out

    def npcs(self, doc=None):
        """{(NpcType, NpcTypeId): (nombre, modelo)}"""
        src = doc if doc is not None and doc.kind == "NpcQuest" else None
        if src is None and self._npcs is not None:
            return self._npcs
        d = src or _doc(self.sah, "npc", "NpcQuest.SData")
        out = {}
        for t in (d.tables if d is not None else []):
            if t.title == "Quests":
                continue
            for _m, r in t.rows:
                out[(r.get("NpcType", 0), r.get("NpcTypeId", 0))] = (show(r.get("Name", "")), r.get("Model", 0))
        if src is None:
            self._npcs = out
        return out

    def npc_skills(self):
        """{SkillId: nombre} de NpcSkill.SData (el primer nivel con nombre)."""
        if self._nskills is None:
            out = {}
            d = _doc(self.sah, "monster", "NpcSkill.SData")
            for m, r in (d.tables[0].rows if d is not None else []):
                sid = m.get("SkillId")
                nm = show(r.get("Name", "")).strip()
                if sid is not None and nm and sid not in out:
                    out[sid] = nm
            self._nskills = out
        return self._nskills

    # ------------------------------------------------------------ iconos
    def item_icon(self, item_type, type_id, size=32, doc=None):
        """PhotoImage del icono del item (o None). Hay que guardar la referencia mientras se muestre."""
        if self.sah is None or not item_type:
            return None
        hit = self.items(doc).get((item_type, type_id))
        if hit is None:
            return None
        key = (item_type, hit[1], size)
        if key not in self._img:
            img = None
            try:
                if self._icons is None:
                    from ..sdata.icons import IconProvider
                    self._icons = IconProvider(self.sah)
                png = self._icons.item(item_type, hit[1], size)
                if png:
                    img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
            except Exception:  # noqa
                img = None
            self._img[key] = img
        return self._img[key]

    def item_label(self, item_type, type_id, doc=None):
        if not item_type and not type_id:
            return ""
        hit = self.items(doc).get((item_type, type_id))
        return hit[0] if hit else "?"

    def mob_label(self, mob, doc=None):
        if not mob:
            return ""
        names = self.mobs(doc)
        return names[mob] if 0 <= mob < len(names) else "?"


def pick_list(parent, title, entries, on_pick, size="480x500"):
    """Lista [(clave, texto)] con buscador; doble clic / Enter elige y llama on_pick(clave)."""
    d = tk.Toplevel(parent)
    d.title(title)
    d.transient(parent)
    d.geometry(size)
    q = tk.StringVar()
    e = tk.Entry(d, textvariable=q)
    e.pack(fill="x", padx=8, pady=(8, 4))
    fr = tk.Frame(d)
    fr.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    lb = tk.Listbox(fr, activestyle="none")
    sb = tk.Scrollbar(fr, command=lb.yview)
    lb.config(yscrollcommand=sb.set)
    lb.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    shown = []

    def fill(*_a):
        s = q.get().strip().lower()
        lb.delete(0, "end")
        shown.clear()
        for k, t in entries:
            if not s or s in t.lower():
                shown.append(k)
                lb.insert("end", t)
                if len(shown) >= 3000:
                    break

    def choose(_e=None):
        sel = lb.curselection() or ((0,) if len(shown) == 1 else ())
        if sel:
            k = shown[sel[0]]
            d.destroy()
            on_pick(k)
    q.trace_add("write", fill)
    lb.bind("<Double-1>", choose)
    lb.bind("<Return>", choose)
    e.bind("<Return>", choose)
    e.bind("<Down>", lambda _e: (lb.focus_set(), lb.selection_set(0)))
    d.bind("<Escape>", lambda _e: d.destroy())
    fill()
    e.focus_set()
    return d


class ItemCell:
    """Tipo / Id / [Cantidad] + icono + nombre + buscar, en una fila de una grilla. tvar, ivar, cvar = StringVar
    (cvar puede ser None). Si id_var se da en lugar de tvar/ivar, es un ItemID del servidor (tipo*1000 + id)."""

    def __init__(self, parent, refs, row, col=0, tvar=None, ivar=None, cvar=None, id_var=None, on_change=None,
                 name_width=30, picker_parent=None):
        self.refs, self.tvar, self.ivar, self.id_var = refs, tvar, ivar, id_var
        self.on_change = on_change
        self.pp = picker_parent or parent.winfo_toplevel()
        c = col
        if id_var is not None:
            tk.Entry(parent, textvariable=id_var, width=10, justify="right").grid(row=row, column=c, columnspan=2,
                                                                                 sticky="w")
            c += 2
        else:
            tk.Entry(parent, textvariable=tvar, width=4, justify="right").grid(row=row, column=c, sticky="w")
            tk.Entry(parent, textvariable=ivar, width=5, justify="right").grid(row=row, column=c + 1, sticky="w",
                                                                              padx=2)
            c += 2
        if cvar is not None:
            tk.Label(parent, text="x").grid(row=row, column=c)
            tk.Entry(parent, textvariable=cvar, width=5, justify="right").grid(row=row, column=c + 1, sticky="w")
            c += 2
        self.blank = tk.PhotoImage(master=parent, width=32, height=32)
        self.ico = tk.Label(parent, image=self.blank, bd=0)
        self.ico.grid(row=row, column=c, padx=4)
        self.name = tk.Label(parent, text="", anchor="w", width=name_width)
        self.name.grid(row=row, column=c + 1, sticky="w")
        tk.Button(parent, text="...", width=2, command=self.pick).grid(row=row, column=c + 2, padx=2)
        for v in (tvar, ivar, id_var, cvar):
            if v is not None:
                v.trace_add("write", self.refresh)
        self.img = None
        self._ready = False
        self.refresh()
        self._ready = True

    def key(self):
        def num(v):
            try:
                return int(str(v.get()).strip() or 0)
            except ValueError:
                return 0
        if self.id_var is not None:
            return divmod(num(self.id_var), 1000)
        return num(self.tvar), num(self.ivar)

    def refresh(self, *_a):
        t, i = self.key()
        self.img = self.refs.item_icon(t, i, 32) if t else None
        self.ico.config(image=self.img or self.blank)
        lab = self.refs.item_label(t, i) if t or i else ""
        self.name.config(text=lab, fg="#b01818" if lab == "?" else "#000")
        if self.on_change and self._ready:
            self.on_change()

    def pick(self):
        items = self.refs.items()

        def got(k):
            if self.id_var is not None:
                self.id_var.set(str(k[0] * 1000 + k[1]))
            else:
                self.tvar.set(str(k[0]))
                self.ivar.set(str(k[1]))
        pick_list(self.pp, tr_("qf_pick_item"), [(k, "%d · %d  %s" % (k[0], k[1], v[0]))
                                                for k, v in sorted(items.items())], got)


def tr_(key):
    from ..i18n import tr
    return tr(key)
