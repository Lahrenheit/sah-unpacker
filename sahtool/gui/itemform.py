# -*- coding: utf-8 -*-
"""Ventana de edicion de un item como las de shStudio / GX Studio (Weapon Editor, Armor Editor, Goods Editor):
cada campo con su nombre de juego (color del nombre, # stats, ítem de mejora, grupo de hechizo...).
Significado de las columnas tomado de GX Studio (equipment_fields, consumable_fields, item_view; BSD-3-Clause).
"Todos los campos..." abre la ventana general con todas las columnas."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show, Text, is_text
from ..sdata import views

NAME_COLORS = (("White (Default)", "#ffffff"), ("Light Blue", "#80ffff"), ("Dark Blue", "#0080ff"),
               ("Green", "#00ff40"), ("Yellow", "#ffff00"), ("Orange", "#ff8000"), ("Light Purple", "#c8c8ff"),
               ("Magenta", "#ff00ff"), ("Dark Purple", "#8000ff"), ("Light Pink", "#ff80ff"))
ELEMENTS = ("None", "Fire 1", "Water 1", "Earth 1", "Wind 1", "Fire 2", "Water 2", "Earth 2", "Wind 2")
ATTACK_SPEED = ("None", "Ext. Slow", "Very Slow", "Slow", "A Bit Slow", "Normal", "A Bit Fast", "Fast", "Very Fast",
                "Ext. Fast")
GROW = ("Easy or higher", "Normal or higher", "Difficult or higher", "Ultimate")
RESTRICT = {0: "No Restriction", 1: "Account Bound", 2: "Character Bound"}
REUSE_SECONDS = {0: 0, 1: 15, 2: 20, 3: 25, 4: 30, 5: 60, 6: 120, 10: 600, 11: 2}
CONSUMABLES = frozenset((25, 27, 28, 29, 38, 41, 43, 44, 78, 79, 80, 94, 99, 100, 101, 102, 103))
ACCESSORIES = (22, 23, 37, 38, 40, 41)
CAPES = (24, 39)
CHEST = (17, 32, 67, 73, 82, 88)
MOUNT = 42
LAPIS = (30, 95, 98)


def profile(item_type):
    t = int(item_type)
    if t in views.WEAPON_TYPES:
        return "shield" if views.WEAPON_TYPES[t] == 19 else "weapon"
    if t in views.ARMOR_TYPES:
        return "armor"
    if t in CAPES:
        return "cape"
    if t in ACCESSORIES and t not in CONSUMABLES:
        return "accessory"
    if t == MOUNT:
        return "mount"
    if t in CONSUMABLES:
        return "goods"
    return ""


class ItemForm:
    """editor = SDataEditor; t = tabla; row = fila; on_ok(row, cambio)."""

    def __init__(self, editor, t, row, on_ok):
        self.ed, self.t, self.row, self.on_ok = editor, t, row, on_ok
        self.cols = {c[0]: c for c in t.cols}
        self.vars = {}
        self.kind = profile(row.get("ItemType", 0))
        w = self.w = tk.Toplevel(editor.w)
        titles = {"weapon": "ie_weapon_ed", "shield": "ie_armor_ed", "armor": "ie_armor_ed", "cape": "ie_armor_ed",
                  "accessory": "ie_acc_ed", "mount": "ie_mount_ed", "goods": "ie_goods_ed"}
        w.title(tr(titles.get(self.kind, "fm_title")))
        w.transient(editor.w)
        w.resizable(False, False)
        # botones abajo siempre a la vista; el resto se desplaza si la pantalla es baja
        bar = tk.Frame(w, padx=10, pady=8)
        bar.pack(side="bottom", fill="x")
        holder = tk.Frame(w)
        holder.pack(side="top", fill="both", expand=True)
        self.cv = tk.Canvas(holder, highlightthickness=0)
        self.ysb = ttk.Scrollbar(holder, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=self.ysb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        body = tk.Frame(self.cv, padx=10, pady=8)
        self.cv.create_window(0, 0, window=body, anchor="nw")

        # --- cabecera: icono, nombre, color, descripcion
        head = tk.Frame(body)
        head.pack(fill="x")
        self.icon = tk.Label(head, bg="#2b2b2b", width=6, height=3, cursor="hand2")
        self.icon.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, 8))
        self.icon.bind("<Button-1>", lambda _e: self.choose_icon())
        tk.Label(head, text=tr("ie_f_name")).grid(row=0, column=1, sticky="e")
        self._entry(head, "Name", 34).grid(row=0, column=2, sticky="w", padx=4)
        tk.Label(head, text=tr("ie_f_color")).grid(row=1, column=1, sticky="e")
        self._combo(head, "ReqDex", {i: n for i, (n, _c) in enumerate(NAME_COLORS)}, 18).grid(
            row=1, column=2, sticky="w", padx=4)
        self.color_dot = tk.Label(head, text="  ███  ", font=("Segoe UI", 9, "bold"))
        self.color_dot.grid(row=1, column=3, sticky="w")
        self.vars["ReqDex"].trace_add("write", lambda *_: self._paint_color())
        tk.Label(head, text="Icon:").grid(row=2, column=1, sticky="e")
        ic = tk.Frame(head)
        ic.grid(row=2, column=2, columnspan=2, sticky="w", padx=4)
        self._entry(ic, "Icon", 6).pack(side="left")
        tk.Button(ic, text=tr("ip_choose"), command=self.choose_icon).pack(side="left", padx=4)
        self.vars["Icon"].trace_add("write", lambda *_: self._show_icon())
        tk.Label(body, text=tr("ie_f_desc"), anchor="w").pack(fill="x", pady=(6, 0))
        self.desc = tk.Text(body, height=4, width=62, wrap="word", font=("Segoe UI", 9))
        self.desc.insert("1.0", show(row.get("Description", "")))
        self.desc.pack(fill="x")

        if self.kind == "goods":
            self._goods(body)
        elif self.kind:
            self._equipment(body)
        else:
            tk.Label(body, text=tr("ie_f_other"), fg="#555").pack(anchor="w", pady=6)

        tk.Button(bar, text=tr("ie_f_all"), command=self.all_fields).pack(side="left")
        if self.kind not in ("goods", "accessory", ""):
            tk.Button(bar, text=tr("sd_3d"), command=lambda: editor.view_3d_row(row, parent=w)).pack(side="left",
                                                                                                    padx=6)
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right",
                                                                                                    padx=6)
        self._paint_color()
        self._show_icon()
        w.bind("<Escape>", lambda _e: w.destroy())
        body.update_idletasks()
        bw, bh = body.winfo_reqwidth(), body.winfo_reqheight()
        maxh = max(300, w.winfo_screenheight() - 160)
        self.cv.configure(width=bw, height=min(bh, maxh), scrollregion=(0, 0, bw, bh))
        if bh > maxh:
            self.ysb.pack(side="right", fill="y")
            w.resizable(False, True)

            def wheel(e):
                self.cv.yview_scroll(-1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1,
                                     "units")
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                w.bind(seq, wheel)

    # ------------------------------------------------------------ controles
    def _val(self, f):
        try:
            return get(self.row, self.cols[f][1])
        except (KeyError, IndexError, TypeError):
            return 0

    def _entry(self, parent, f, width=8):
        var = tk.StringVar(value=show(self._val(f)))
        self.vars[f] = var
        e = tk.Entry(parent, textvariable=var, width=width)
        if f not in self.cols:
            e.config(state="disabled")
        return e

    def _combo(self, parent, f, options, width=16):
        cur = self._val(f)
        try:
            cur_i = int(cur)
        except (TypeError, ValueError):
            cur_i = None
        var = tk.StringVar(value=("%d · %s" % (cur_i, options[cur_i])) if cur_i in options else show(cur))
        self.vars[f] = var
        vals = ["%d · %s" % kv for kv in sorted(options.items())]
        return ttk.Combobox(parent, textvariable=var, values=vals, width=width)

    def _grid(self, parent, rows):
        """rows = [[(etiqueta, campo, opciones|None), ...], ...]"""
        for r, items in enumerate(rows):
            for c, (label, f, opts) in enumerate(items):
                if f not in self.cols:
                    continue
                tk.Label(parent, text=label + ":", anchor="e").grid(row=r, column=c * 2, sticky="e", padx=(6, 2),
                                                                    pady=2)
                wdg = self._combo(parent, f, opts, 13) if opts else self._entry(parent, f, 8)
                wdg.grid(row=r, column=c * 2 + 1, sticky="w", pady=2)

    def _section(self, parent, title):
        f = tk.LabelFrame(parent, text=title, font=("Segoe UI", 9, "bold"), padx=6, pady=4)
        f.pack(fill="x", pady=(6, 0))
        return f

    def _classes(self, parent):
        fac = self.row.get("Country", 6)
        side = "light" if fac in (0, 1, 2) else "dark" if fac in (3, 4, 5) else None
        names = [tr(k) for k in views.CLASS_KEYS[side]] if side else \
            ["%s / %s" % (tr(a), tr(b)) for a, b in zip(views.CLASS_KEYS["light"], views.CLASS_KEYS["dark"])]
        f = self._section(parent, tr("ie_f_usedby"))
        self.cls_vars = {}
        for i, (fld, name) in enumerate(zip(views.CLASS_FIELDS, names)):
            v = tk.BooleanVar(value=bool(self.row.get(fld)))
            self.cls_vars[fld] = v
            tk.Checkbutton(f, text=name, variable=v).grid(row=i % 2, column=i // 2, sticky="w", padx=6)
        g = tk.Frame(f)
        g.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self._grid(g, [[(tr("ie_f_faction"), "Country", dict(enumerate(views.FACTIONS))),
                        (tr("ie_f_mode"), "Grow", dict(enumerate(GROW)))]])

    def _equipment(self, body):
        self._classes(body)
        f = self._section(body, tr("ie_f_char"))
        base = [[(tr("ie_f_level"), "MinLevel", None), (tr("ie_f_slots"), "Slot", {i: str(i) for i in range(7)}),
                 (tr("ie_f_model"), "Model", None)]]
        if self.kind == "weapon":
            base += [[("Attack", "Attack", None), (tr("ie_f_upto"), "_upto", None),
                      (tr("ie_f_elem"), "Attrib", dict(enumerate(ELEMENTS)))],
                     [(tr("ie_f_range"), "Range", None), (tr("ie_f_speed"), "AttackTime", dict(enumerate(ATTACK_SPEED))),
                      (tr("ie_f_move"), "Speed", None)],
                     [(tr("ie_f_absorb"), "Exp", None)]]
        elif self.kind == "mount":
            base = [[(tr("ie_f_level"), "MinLevel", None), (tr("ie_f_mount_model"), "Range", None),
                     (tr("ie_f_seats"), "AttackTime", {1: "Driver only", 2: "Two riders"})],
                    [(tr("ie_f_move"), "Speed", None), (tr("ie_f_cooldown"), "ReqIg", None)]]
        else:
            base += [[("Def", "Def", None), ("Resist", "Resist", None), (tr("ie_f_absorb"), "Exp", None)],
                     [(tr("ie_f_speed_plus"), "AttackTime", None), (tr("ie_f_move"), "Speed", None)]]
            if int(self.row.get("ItemType", 0)) in CHEST:
                base += [[(tr("ie_f_elem"), "Attrib", dict(enumerate(ELEMENTS))),
                          (tr("ie_f_cloak"), "ReqVg", {0: "Default (1)", **{i: str(i) for i in range(1, 9)}})]]
            if int(self.row.get("ItemType", 0)) in (22, 23, 40):
                base = [[("Attack +", "Attack", None), ("Max +", "AttackAdd", None)]] + base
        # "hasta" = Attack + AttackAdd (como shStudio)
        self.cols.setdefault("_upto", ("_upto", None, None))
        self.vars_upto = None
        self._grid(f, base)
        if "_upto" in self.vars:
            self.vars["_upto"].set(str(int(self.row.get("Attack", 0)) + int(self.row.get("AttackAdd", 0))))
        if self.kind != "mount":
            f = self._section(body, tr("ie_f_bonus"))
            self._grid(f, [[("STR", "Str", None), ("DEX", "Dex", None), ("REC", "Rec", None)],
                           [("LUC", "Luc", None), ("INT", "Int", None), ("WIS", "Wis", None)],
                           [("HP", "Hp", None), ("SP", "Sp", None), ("MP", "Mp", None)]])
            f = self._section(body, tr("ie_f_craft"))
            self._grid(f, [[(tr("ie_f_ojrolls"), "Server", None), (tr("ie_f_ojmax"), "ReqWis", None)],
                           [(tr("ie_f_dropgroup"), "Grade", None), (tr("ie_f_stack"), "Count", None),
                            (tr("ie_f_endu"), "Quality", None)]])
            self._enhancement(body)
        f = self._section(body, tr("ie_f_price"))
        self._grid(f, [[(tr("ie_f_buy"), "BuyPrice", None), (tr("ie_f_sell"), "SellPrice", None),
                        (tr("ie_f_restrict"), "ReqOg", RESTRICT)]])
        self._restrict_note(f)

    def _restrict_note(self, parent):
        """Que hace cada valor de ReqOg (segun la documentacion de GX Studio)."""
        if "ReqOg" in self.cols:
            cols, rows = parent.grid_size()
            tk.Label(parent, text=tr("ie_restrict_help"), fg="#666", justify="left", anchor="w",
                     wraplength=640).grid(row=rows, column=0, columnspan=max(cols, 1), sticky="w", padx=4, pady=(2, 0))

    # ------------------------------------------------------------ material de mejora (Enhancement)
    def _items_by_id(self):
        out = getattr(self.ed, "_items_by_id", None)
        if out is None or out[0] is not self.ed.doc:
            ids = {}
            for _m, r in self.t.rows:
                ids[int(r.get("ItemType", 0)) * 1000 + int(r.get("ItemTypeId", 0))] = r
            out = self.ed._items_by_id = (self.ed.doc, ids)
        return out[1]

    def _enhancement(self, body):
        """ReqLuc del equipo = ID (tipo*1000 + TypeID) del material de mejora que pide (como «Enhancement» de
        shStudio). Lista con los materiales que ya usa el cliente y busqueda de cualquier item."""
        if "ReqLuc" not in self.cols:
            return
        f = self._section(body, tr("ie_f_enh"))
        ids = self._items_by_id()
        count = {}
        for _m, r in self.t.rows:
            v = int(r.get("ReqLuc", 0) or 0)
            if v and profile(r.get("ItemType", 0)) in ("weapon", "shield", "armor", "cape", "accessory"):
                count[v] = count.get(v, 0) + 1
        self._enh_opts = ["0 · " + tr("ie_f_enh_none")] + [
            "%d · %s  (%d)" % (v, show(ids[v].get("Name")).strip() if v in ids else "?", n)
            for v, n in sorted(count.items(), key=lambda kv: -kv[1])]
        cur = int(self.row.get("ReqLuc", 0) or 0)
        var = tk.StringVar(value=("%d · %s" % (cur, show(ids[cur].get("Name")).strip())) if cur in ids else str(cur))
        self.vars["ReqLuc"] = var
        tk.Label(f, text=tr("ie_f_enchant") + ":").grid(row=0, column=0, sticky="e", padx=(6, 2))
        ttk.Combobox(f, textvariable=var, values=self._enh_opts, width=36).grid(row=0, column=1, sticky="w")
        tk.Button(f, text=tr("ie_f_enh_find"), command=self._enh_find).grid(row=0, column=2, padx=6)
        self.enh_lbl = tk.Label(f, text="", anchor="w")
        self.enh_lbl.grid(row=1, column=0, columnspan=3, sticky="w", padx=6)
        var.trace_add("write", lambda *_: self._enh_check())
        self._enh_check()

    def _enh_check(self):
        try:
            v = int(self.vars["ReqLuc"].get().split(" · ")[0].strip() or 0)
        except ValueError:
            self.enh_lbl.config(text=tr("ie_f_enh_bad"), fg="#b22")
            return
        ids = self._items_by_id()
        prev = getattr(self, "_enh_prev", None)
        self._enh_prev = v
        if prev is not None and prev != v and prev in ids and v in ids:
            old_n, new_n = show(ids[prev].get("Name")).strip(), show(ids[v].get("Name")).strip()
            txt = self.desc.get("1.0", "end-1c")
            if old_n and old_n in txt:                 # "{c1}Enhancement{/c} : Natura Feeler" en la descripcion
                self.desc.delete("1.0", "end")
                self.desc.insert("1.0", txt.replace(old_n, new_n))
        if v == 0:
            self.enh_lbl.config(text=tr("ie_f_enh_zero"), fg="#666")
        elif v in ids:
            r = ids[v]
            self.enh_lbl.config(text=tr("ie_f_enh_ok", show(r.get("Name")).strip(), r.get("ItemType"),
                                        r.get("ItemTypeId")), fg="#1a6e1a")
        else:
            self.enh_lbl.config(text=tr("ie_f_enh_missing", v), fg="#b22")

    def _enh_find(self):
        """Buscar cualquier item del Item.SData para usarlo de material."""
        d = tk.Toplevel(self.w)
        d.title(tr("ie_f_enh_find"))
        d.transient(self.w)
        d.geometry("520x420")
        q = tk.StringVar()
        top = tk.Frame(d)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("search")).pack(side="left")
        e = tk.Entry(top, textvariable=q)
        e.pack(side="left", fill="x", expand=True, padx=4)
        tv = ttk.Treeview(d, columns=("id", "t", "n"), show="headings", selectmode="browse")
        for c, txt, wd in (("id", "ID", 70), ("t", "Type", 50), ("n", tr("tl_col_name"), 300)):
            tv.heading(c, text=txt, anchor="w")
            tv.column(c, width=wd, anchor="w", stretch=c == "n")
        tv.pack(fill="both", expand=True, padx=8)
        ids = self._items_by_id()

        def fill(*_):
            s = q.get().strip().lower()
            tv.delete(*tv.get_children())
            n = 0
            for iid, r in sorted(ids.items()):
                name = show(r.get("Name")).strip()
                if not name or name.startswith("?"):
                    continue
                if s and s not in name.lower() and s not in str(iid):
                    continue
                tv.insert("", "end", iid=str(iid), values=(iid, r.get("ItemType"), name))
                n += 1
                if n >= 2000:
                    break

        def pick(_e=None):
            sel = tv.selection()
            if sel:
                r = ids[int(sel[0])]
                self.vars["ReqLuc"].set("%s · %s" % (sel[0], show(r.get("Name")).strip()))
                d.destroy()
        q.trace_add("write", fill)
        tv.bind("<Double-1>", pick)
        tk.Button(d, text="OK", width=10, command=pick).pack(pady=6)
        fill()
        e.focus_set()

    def _goods(self, body):
        f = self._section(body, tr("ie_f_usedby"))
        self._grid(f, [[(tr("ie_f_faction"), "Country", dict(enumerate(views.FACTIONS))),
                        (tr("ie_f_mode"), "Grow", dict(enumerate(GROW))), (tr("ie_f_level"), "MinLevel", None)]])
        f = self._section(body, tr("ie_f_boost"))
        self._grid(f, [[("HP", "Hp", None), ("SP", "Sp", None), ("MP", "Mp", None)],
                       [("STR", "Str", None), ("DEX", "Dex", None), ("REC", "Rec", None)],
                       [("LUC", "Luc", None), ("INT", "Int", None), ("WIS", "Wis", None)]])
        f = self._section(body, tr("ie_f_info"))
        self._grid(f, [[(tr("ie_f_quest"), "Slot", {0: "No", 1: tr("ie_f_yes")}),
                        (tr("ie_f_droprate"), "Quality", None)],
                       [(tr("ie_f_skill"), "Range", None), (tr("ie_f_skill_lv"), "AttackTime", None)],
                       [(tr("ie_f_effect"), "Special", None), (tr("ie_f_variant"), "ReqVg", None)],
                       [(tr("ie_f_spell"), "ReqIg", {k: "%d s" % v for k, v in REUSE_SECONDS.items()}),
                        (tr("ie_f_dropgroup"), "Grade", None), (tr("ie_f_stack"), "Count", None)],
                       [(tr("ie_f_buy"), "BuyPrice", None), (tr("ie_f_sell"), "SellPrice", None),
                        (tr("ie_f_restrict"), "ReqOg", RESTRICT)]])
        self.skill_lbl = tk.Label(f, text="", fg="#1a5e9a", anchor="w")
        self.skill_lbl.grid(row=5, column=0, columnspan=6, sticky="w", padx=6)
        self._restrict_note(f)
        for k in ("Range", "AttackTime"):
            if k in self.vars:
                self.vars[k].trace_add("write", lambda *_: self._skill_name())
        self._skill_name()

    def _skill_name(self):
        """Nombre del skill que usa el consumible (Skill.SData)."""
        try:
            sid = int(self.vars["Range"].get().split(" · ")[0])
            lv = int(self.vars["AttackTime"].get().split(" · ")[0])
        except (KeyError, ValueError):
            return
        names = getattr(ItemForm, "_skills", None)
        if names is None:
            names = ItemForm._skills = _load_skills(self.ed)
        self.skill_lbl.config(text=names.get((sid, lv)) or names.get((sid, 1)) or ("" if not sid else "?"))

    def _paint_color(self):
        try:
            i = int(self.vars["ReqDex"].get().split(" · ")[0]) & 0xFF
            self.color_dot.config(fg=NAME_COLORS[i][1] if i < len(NAME_COLORS) else "#ffffff", bg="#202020")
        except (ValueError, KeyError):
            pass

    def _show_icon(self):
        try:
            icon = int(self.vars["Icon"].get()) if "Icon" in self.vars else self.row.get("Icon", 0)
        except ValueError:
            return
        try:
            png = self.ed.icons.item(self.row.get("ItemType", 0), icon)
            if png:
                self._img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
                self.icon.config(image=self._img, width=64, height=64)
            else:
                self._img = None
                self.icon.config(image="", width=6, height=3)
        except Exception:  # noqa
            pass

    def choose_icon(self):
        from .iconpicker import pick_icon
        try:
            cur = int(self.vars["Icon"].get())
        except (KeyError, ValueError):
            cur = 0
        pick_icon(self.w, self.ed, self.row.get("ItemType", 0), cur, lambda icon: self.vars["Icon"].set(str(icon)))

    # ------------------------------------------------------------ aceptar
    def _new_values(self):
        vals = {}
        for f, var in self.vars.items():
            if f not in self.cols or f.startswith("_"):
                continue
            vals[f] = var.get().split(" · ")[0].strip() if not isinstance(self._val(f), Text) else var.get()
        vals["Description"] = self.desc.get("1.0", "end-1c")
        for fld, v in getattr(self, "cls_vars", {}).items():
            vals[fld] = "1" if v.get() else "0"
        if "_upto" in self.vars:
            try:
                upto = int(self.vars["_upto"].get())
                att = int(vals.get("Attack", self.row.get("Attack", 0)))
                vals["AttackAdd"] = str(max(0, upto - att))
            except ValueError:
                raise ValueError(tr("ie_bad", tr("ie_f_upto")))
        return vals

    def ok(self):
        try:
            vals = self._new_values()
            changes = []
            for f, new in vals.items():
                lab, path, typ = self.cols[f]
                if new == show(get(self.row, path)):
                    continue
                probe = {"v": Text(b"", "cp1252") if is_text(typ) else 0}
                set_value(probe, ("v",), typ, new)
                changes.append((path, typ, new))
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        enh = [new for path, typ, new in changes if path == self.cols.get("ReqLuc", (0, None))[1]]
        if enh and int(enh[0] or 0) and int(enh[0]) not in self._items_by_id() and not messagebox.askyesno(
                self.w.title(), tr("ie_f_enh_missing", int(enh[0])) + "\n\n" + tr("ie_f_enh_anyway"), parent=self.w):
            return
        for path, typ, new in changes:
            set_value(self.row, path, typ, new)
        self.w.destroy()
        self.on_ok(self.row, bool(changes))

    def all_fields(self):
        from .formdlg import FormDialog
        self.w.destroy()
        FormDialog(self.ed, self.t, self.row, self.on_ok, title="Item · %s" % self.t.title)


def _load_skills(ed):
    out = {}
    try:
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from .tools import _entry_of
        s = getattr(ed, "sah", None)
        e = _entry_of(s, "Character\\Skill.SData") if s is not None else None
        if e is not None:
            doc = SDataDoc("Skill.SData", read_entry(s, e, 1 << 30))
            for meta, r in doc.tables[0].rows:
                out[(meta.get("SkillId"), r.get("SkillLevel"))] = "%s (Lv %s)" % (show(r.get("Name")).strip(),
                                                                                   r.get("SkillLevel"))
    except Exception:  # noqa
        pass
    return out
