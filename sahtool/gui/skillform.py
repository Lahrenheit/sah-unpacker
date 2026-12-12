# -*- coding: utf-8 -*-
"""Ventana de una skill con todos sus niveles (como el Skill Editor de shStudio / GX Studio):
arriba lo que comparten los niveles (nombre, clases, facción, tipo) y abajo una tabla con un nivel por fila
y solo las columnas que usa esa familia de skill (Noss o de personaje).
Qué columnas usa cada familia: GX Studio, skill_layout.rank_columns (BSD-3-Clause)."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import get, set_value, show, Text, is_text
from ..sdata import forms, views

# nombres de GX -> nuestras columnas
GX = {"ReqLevel": "RequiredLevel", "SkillPoint": "Point", "PrevSkillID": "PrevSkill", "Chance": "SuccessValue",
      "AttrType": "AttribType", "Weaponvalue": "WeaponValue", "DefenceValue": "DefenseValue"}
ABILITIES = ("AbilityType1", "AbilityValue1", "AbilityType2", "AbilityValue2", "AbilityType3", "AbilityValue3")
BASE = ("DamageType", "DamageHP", "DamageSP", "DamageMP")
EXTRA = ("AddDamageHP", "AddDamageSP", "AddDamageMP")
TIME_DMG = ("TimeDamageType", "TimeDamageHP", "TimeDamageSP", "TimeDamageMP")
HEAL = ("HealHP", "HealSP", "HealMP")
TIME_HEAL = ("TimeHealHP", "TimeHealSP", "TimeHealMP")
REFLECT = ("AbilityValue1", "AbilityValue2", "AbilityValue3")
WEAPON_PASSIVES = frozenset((1, 8, 10))
DETAIL = {
    21: ABILITIES + BASE, 22: ("MultiAttack",) + ABILITIES + BASE, 25: BASE + EXTRA, 27: BASE, 41: HEAL,
    61: BASE + TIME_DMG, 62: BASE + ABILITIES, 63: BASE + TIME_DMG, 64: ABILITIES + ("DamageHP",),
    65: ABILITIES + ("DamageHP",), 66: ("DamageHP",), 67: BASE + ABILITIES, 69: ("Arrow",), 72: ("Arrow",),
    74: BASE, 81: TIME_HEAL, 82: ABILITIES, 83: REFLECT, 84: BASE + ("Arrow",), 85: ("DefenceValue",),
    86: ("DefenceValue",), 90: ("ChangeType", "ChangeLevel"), 91: ABILITIES, 101: BASE, 102: ("DamageHP",),
    126: ("DamageHP",),
}


def rank_columns(family, effect, state, noss):
    req = ("ReqLevel", "SkillPoint") if noss else ("ReqLevel", "SkillPoint", "PrevSkillID")
    casting = ("SP", "MP", "ReadyTime", "ResetTime")
    ranges = ("TargetType", "AttackRange", "ApplyRange")
    if family in WEAPON_PASSIVES:
        cols = req + ("Weaponvalue",)
    elif family == 2:
        cols = req + ("Bag",)
    elif family in (4, 5, 6):
        cols = req + {4: ABILITIES, 5: (), 6: ABILITIES + ("LimitHP",)}[family]
    else:
        duration = family in (72, 101, 102) or state in (1, 2, 3, 4, 5, 6, 9, 10, 11) or \
            (effect in (3, 4) and family != 69)
        extra = DETAIL.get(family, ())
        if noss:
            cols = req + casting + ("Chance",) + ranges + extra + ("KeepTime", "FixRange")
        else:
            cols = req + casting + ("Chance", "AttrType") + ranges + extra + (("KeepTime",) if duration else ())
    out = []
    for c in ("Name",) + cols:
        c = GX.get(c, c)
        if c not in out:
            out.append(c)
    return out


class SkillForm:
    """Todos los niveles de la skill de la fila elegida. on_done(cambiadas, snapshot_antes)."""

    def __init__(self, editor, t, row_index, on_done):
        self.ed, self.t, self.on_done = editor, t, on_done
        meta, row = t.rows[row_index]
        self.sid = meta.get("SkillId")
        self.levels = [(m, r) for m, r in t.rows if m.get("SkillId") == self.sid and
                       (r.get("SkillLevel") or show(r.get("Name")).strip())]
        if not self.levels:
            self.levels = [(meta, row)]
        self.first = self.levels[0][1]
        self.cols = {c[0]: c for c in t.cols}
        self.edits = {}                        # (indice de nivel, campo) -> texto
        self.shared = {}                       # campo -> var
        noss = editor.doc.kind == "Skill" and int(self.first.get("TypeShow", 0)) == 0
        fam = int(self.first.get("TypeDetail", 0))
        self.grid_cols = [c for c in rank_columns(fam, int(self.first.get("TypeEffect", 0)),
                                                  int(self.first.get("StateType", 0)), noss) if c in self.cols]

        w = self.w = tk.Toplevel(editor.w)
        w.title("%s · ID %s" % (tr("sk_noss_ed" if noss else "sk_ed"), self.sid))
        w.transient(editor.w)
        w.geometry("1000x780")
        body = tk.Frame(w, padx=10, pady=8)
        body.pack(fill="both", expand=True)

        head = tk.Frame(body)
        head.pack(fill="x")
        self.icon = tk.Label(head, bg="#2b2b2b", width=6, height=3)
        self.icon.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, 8))
        tk.Label(head, text=show(self.first.get("Name")).strip(), font=("Segoe UI", 11, "bold"),
                 anchor="w").grid(row=0, column=1, columnspan=8, sticky="w")
        fams = forms.ENUMS.get(editor.doc.kind, {}).get("TypeDetail") or {}
        tk.Label(head, text="%s: %s · %s: %d" % (tr("sk_family"), fams.get(fam, fam), tr("sk_levels"),
                                                   len(self.levels)), fg="#555", anchor="w").grid(
            row=1, column=1, columnspan=8, sticky="w")
        shared = [("Country", tr("ie_f_faction")), ("Grow", tr("ie_f_mode")), ("TypeShow", tr("sk_typeshow")),
                  ("TypeAttack", tr("sk_typeattack")), ("TypeEffect", tr("sk_typeeffect")),
                  ("TargetType", None), ("StateType", tr("sk_state")), ("Icon", "Icon"),
                  ("Animation", tr("sk_anim")), ("Effect", tr("sk_effect")), ("Sound", tr("sk_sound"))]
        g = tk.LabelFrame(body, text=tr("sk_shared"), font=("Segoe UI", 9, "bold"), padx=6, pady=4)
        g.pack(fill="x", pady=(6, 0))
        n = 0
        for f, lab in shared:
            if lab is None or f not in self.cols:
                continue
            tk.Label(g, text=lab + ":", anchor="e").grid(row=n // 3, column=(n % 3) * 2, sticky="e", padx=(6, 2),
                                                         pady=2)
            self._shared_widget(g, f).grid(row=n // 3, column=(n % 3) * 2 + 1, sticky="w", pady=2)
            n += 1
        # clases
        cf = tk.LabelFrame(body, text=tr("ie_f_usedby"), font=("Segoe UI", 9, "bold"), padx=6, pady=2)
        cf.pack(fill="x", pady=(6, 0))
        fac = self.first.get("Country", 6)
        side = "light" if fac in (0, 1, 2) else "dark" if fac in (3, 4, 5) else None
        names = [tr(k) for k in views.CLASS_KEYS[side]] if side else \
            ["%s / %s" % (tr(a), tr(b)) for a, b in zip(views.CLASS_KEYS["light"], views.CLASS_KEYS["dark"])]
        skill_cls = ("AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue", "AttackMage", "DefenseMage")
        self.cls_vars = {}
        for i, (f, name) in enumerate(zip(skill_cls, names)):
            if f in self.cols:
                v = tk.BooleanVar(value=bool(self.first.get(f)))
                self.cls_vars[f] = v
                tk.Checkbutton(cf, text=name, variable=v).grid(row=0, column=i, sticky="w", padx=4)
        tk.Label(cf, text=tr("sk_shared_hint"), fg="#777").grid(row=1, column=0, columnspan=6, sticky="w")
        # armas con las que se puede usar (NeedWeapon1-15 + Shield) y las que pide (Weapon1 / Weapon2)
        wfields = ["NeedWeapon%d" % i for i in range(1, 16)] + ["Shield"]
        if any(f in self.cols for f in wfields):
            wf = tk.LabelFrame(body, text=tr("sk_weapons"), font=("Segoe UI", 9, "bold"), padx=6, pady=2)
            wf.pack(fill="x", pady=(6, 0))
            names = [forms.WEAPONS.get(i, str(i)) for i in range(1, 16)] + [forms.WEAPONS.get(19, "Shield")]
            self.weapon_fields = []
            for i, (f, name) in enumerate(zip(wfields, names)):
                if f not in self.cols:
                    continue
                v = tk.BooleanVar(value=bool(self.first.get(f)))
                self.cls_vars[f] = v
                self.weapon_fields.append(f)
                tk.Checkbutton(wf, text=name, variable=v).grid(row=i // 6, column=i % 6, sticky="w", padx=4)
            bar_w = tk.Frame(wf)
            bar_w.grid(row=3, column=0, columnspan=6, sticky="w", pady=(2, 2))
            tk.Button(bar_w, text=tr("sk_w_all"), command=lambda: [self.cls_vars[f].set(True)
                                                                   for f in self.weapon_fields]).pack(side="left")
            tk.Button(bar_w, text=tr("sk_w_none"), command=lambda: [self.cls_vars[f].set(False)
                                                                    for f in self.weapon_fields]).pack(side="left",
                                                                                                       padx=4)
            if "Weapon1" in self.cols:
                tk.Label(bar_w, text=tr("sk_requires")).pack(side="left", padx=(16, 2))
                self._shared_widget(bar_w, "Weapon1").pack(side="left")
            if "Weapon2" in self.cols:
                tk.Label(bar_w, text=tr("sk_or")).pack(side="left", padx=4)
                self._shared_widget(bar_w, "Weapon2").pack(side="left")

        # niveles
        lf = tk.LabelFrame(body, text=tr("sk_levels_grid"), font=("Segoe UI", 9, "bold"), padx=4, pady=4)
        lf.pack(fill="both", expand=True, pady=(6, 0))
        cols = ["Lv"] + self.grid_cols
        self.tv = tv = ttk.Treeview(lf, columns=cols, show="headings", height=10, selectmode="browse")
        for c in cols:
            tv.heading(c, text=self._label(c))
            tv.column(c, width=170 if c == "Name" else 34 if c == "Lv" else max(58, 8 * len(self._label(c))),
                      anchor="w" if c == "Name" else "e", stretch=c == "Name")
        xs = ttk.Scrollbar(lf, orient="horizontal", command=tv.xview)
        tv.configure(xscrollcommand=xs.set)
        tv.pack(fill="both", expand=True)
        xs.pack(fill="x")
        tv.bind("<Double-1>", self._edit_cell)
        self.desc = tk.Label(lf, text="", fg="#444", anchor="w", justify="left", wraplength=900)
        self.desc.pack(fill="x", pady=(4, 0))
        tv.bind("<<TreeviewSelect>>", lambda _e: self._show_desc())
        self._fill()

        bar = tk.Frame(body)
        bar.pack(fill="x", pady=(8, 0))
        tk.Button(bar, text=tr("sk_level_all"), command=self.level_fields).pack(side="left")
        if "Description" in self.cols and len(self.levels) > 1:
            self.desc_btn = tk.Button(bar, text=tr("sk_descs"), command=lambda: DescEditor(self))
            self.desc_btn.pack(side="left", padx=6)
            self._desc_badge()
        tk.Label(bar, text=tr("sk_cell_hint"), fg="#777").pack(side="left", padx=8)
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right",
                                                                                                    padx=6)
        self._show_icon()
        w.bind("<Escape>", lambda _e: w.destroy())

    # ------------------------------------------------------------
    def _label(self, c):
        if c == "Lv":
            return "Lv"
        try:
            return tr("sk_c_" + c)
        except KeyError:
            return c

    def _shared_widget(self, parent, f):
        cur = get(self.first, self.cols[f][1])
        opts = forms.enum_for(self.ed.doc.kind, self.t.title, f)
        if opts:
            txt = "%s · %s" % (cur, opts[cur]) if cur in opts else show(cur)
            var = tk.StringVar(value=txt)
            wdg = ttk.Combobox(parent, textvariable=var, width=24,
                               values=["%s · %s" % kv for kv in sorted(opts.items())])
        else:
            var = tk.StringVar(value=show(cur))
            wdg = tk.Entry(parent, textvariable=var, width=8)
        self.shared[f] = var
        return wdg

    def _cell(self, li, c):
        if (li, c) in self.edits:
            return self.edits[(li, c)]
        r = self.levels[li][1]
        v = get(r, self.cols[c][1])
        opts = forms.enum_for(self.ed.doc.kind, self.t.title, c)
        s = show(v)
        if opts and v in opts:
            s = "%s · %s" % (v, opts[v])
        return s.replace("\n", " ")

    def _fill(self):
        self._desc_badge()
        tv = self.tv
        sel = tv.selection()
        tv.delete(*tv.get_children())
        for li, (_m, r) in enumerate(self.levels):
            vals = [r.get("SkillLevel")] + [self._cell(li, c) for c in self.grid_cols]
            tv.insert("", "end", iid=str(li), values=vals,
                      tags=("edited",) if any(k[0] == li for k in self.edits) else ())
        tv.tag_configure("edited", background="#fff4c2")
        if sel and tv.exists(sel[0]):
            tv.selection_set(sel[0])
        elif self.levels:
            tv.selection_set("0")

    def _show_desc(self):
        sel = self.tv.selection()
        if sel:
            li = int(sel[0])
            txt = self.desc_text(li).replace("\\n", " ").strip()
            bad = [p for p in getattr(self, "_desc_probs", []) if p[0] == li]
            if bad:
                txt += "\n" + "   ".join(tr("sk_d_bad", a, self._label(f), v) for _i, _k, a, f, v in bad)
            self.desc.config(text=txt, fg="#b22" if bad else "#444")

    # ------------------------------------------------------------ descripciones por nivel
    def desc_text(self, li):
        if (li, "Description") in self.edits:
            return self.edits[(li, "Description")]
        return show(self.levels[li][1].get("Description"))

    def level_values(self, li):
        """{campo: valor} del nivel con lo editado en esta ventana."""
        from ..sdata.schema import is_text as _is_text
        r = self.levels[li][1]
        out = {}
        for f, (lab, path, typ) in self.cols.items():
            if _is_text(typ):
                continue
            if (li, f) in self.edits:
                try:
                    out[f] = int(str(self.edits[(li, f)]).split(" · ")[0])
                except ValueError:
                    continue
            else:
                v = get(r, path)
                if isinstance(v, int):
                    out[f] = v
        return out

    def desc_problems(self):
        from ..skilldesc import analyze
        n = len(self.levels)
        return analyze([self.desc_text(i) for i in range(n)], [self.level_values(i) for i in range(n)])

    def _desc_badge(self):
        if not hasattr(self, "desc_btn"):
            return
        _m, probs = self.desc_problems()
        self._desc_probs = probs
        lv = len({p[0] for p in probs})
        self.desc_btn.config(text=tr("sk_descs") + ("  ⚠ %d" % lv if lv else ""), fg="#b22" if lv else "black")

    def _edit_cell(self, ev):
        tv = self.tv
        iid, col = tv.identify_row(ev.y), tv.identify_column(ev.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        if ci == 0:
            return
        c = self.grid_cols[ci - 1]
        li = int(iid)
        x, y, wd, ht = tv.bbox(iid, col)
        opts = forms.enum_for(self.ed.doc.kind, self.t.title, c)
        var = tk.StringVar(value=self._cell(li, c))
        if opts:
            e = ttk.Combobox(tv, textvariable=var, values=["%s · %s" % kv for kv in sorted(opts.items())])
            wd = max(wd, 180)
        else:
            e = tk.Entry(tv, textvariable=var)
        e.place(x=x, y=y, width=wd, height=ht)
        e.focus_set()

        def done(_e=None, keep=True):
            if keep:
                new = var.get()
                if new != self._cell(li, c):
                    self.edits[(li, c)] = new
            e.destroy()
            self._fill()
        e.bind("<Return>", done)
        e.bind("<FocusOut>", done)
        e.bind("<Escape>", lambda _e: done(keep=False))

    def _show_icon(self):
        try:
            png = self.ed.icons.skill(self.first.get("Icon", 0))
            if png:
                self._img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
                self.icon.config(image=self._img, width=64, height=64)
        except Exception:  # noqa
            pass

    # ------------------------------------------------------------
    def _plan(self):
        """Lista de (fila, path, tipo, texto) a aplicar; ValueError si algun valor no sirve."""
        out = []

        def add(r, f, text):
            lab, path, typ = self.cols[f]
            if not is_text(typ):
                text = text.split(" · ")[0].strip()
            if text == show(get(r, path)):
                return
            probe = {"v": Text(b"", "cp1252") if is_text(typ) else 0}
            try:
                set_value(probe, ("v",), typ, text)
            except ValueError:
                raise ValueError("%s: %r" % (self._label(f), text))
            out.append((r, path, typ, text))
        for f, var in self.shared.items():
            if var.get().split(" · ")[0].strip() != show(get(self.first, self.cols[f][1])):
                for _m, r in self.levels:
                    add(r, f, var.get())
        for f, v in self.cls_vars.items():
            if bool(v.get()) != bool(self.first.get(f)):
                for _m, r in self.levels:
                    add(r, f, "1" if v.get() else "0")
        for (li, f), text in self.edits.items():
            add(self.levels[li][1], f, text)
        return out

    def ok(self):
        try:
            plan = self._plan()
        except ValueError as e:
            messagebox.showerror(self.w.title(), tr("sk_bad", str(e)), parent=self.w)
            return
        snap = self.ed.snapshot() if plan else None
        for r, path, typ, text in plan:
            set_value(r, path, typ, text)
        self.w.destroy()
        self.on_done({id(r) for r, *_ in plan}, snap)

    def level_fields(self):
        """Todos los campos del nivel elegido (ventana general)."""
        sel = self.tv.selection()
        if not sel:
            return
        li = int(sel[0])
        r = self.levels[li][1]
        if any(k[0] == li for k in self.edits) or self.shared_dirty():
            if not messagebox.askyesno(self.w.title(), tr("sk_pending"), parent=self.w):
                return
            self.ok()
        else:
            self.w.destroy()
        row_index = next(i for i, (_m, rr) in enumerate(self.t.rows) if rr is r)
        self.ed.open_level_form(self.t, row_index)

    def shared_dirty(self):
        try:
            return bool(self._plan())
        except ValueError:
            return True


class DescEditor:
    """La descripcion de cada nivel, con los numeros que no coinciden con los valores del nivel en rojo."""

    def __init__(self, form):
        self.f = form
        w = self.w = tk.Toplevel(form.w)
        w.title(tr("sk_descs_title"))
        w.transient(form.w)
        w.geometry("980x560")
        tk.Label(w, text=tr("sk_descs_hint"), fg="#555", anchor="w", justify="left", wraplength=940).pack(
            fill="x", padx=10, pady=(8, 4))
        outer = tk.Frame(w)
        outer.pack(fill="both", expand=True, padx=10)
        cv = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv)
        inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=inner, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.vars, self.texts, self.marks = [], [], []
        for li, (_m, r) in enumerate(form.levels):
            tk.Label(inner, text=str(r.get("SkillLevel")), width=4, anchor="e").grid(row=li * 2, column=0, sticky="ne",
                                                                                    pady=(4, 0))
            t = tk.Text(inner, height=2, width=110, wrap="word", font=("Segoe UI", 9))
            t.insert("1.0", form.desc_text(li))
            t.tag_configure("bad", foreground="#c00000", underline=True)
            t.grid(row=li * 2, column=1, sticky="w", pady=(4, 0))
            t.bind("<KeyRelease>", lambda _e: self.check())
            m = tk.Label(inner, text="", fg="#b22", anchor="w")
            m.grid(row=li * 2 + 1, column=1, sticky="w")
            self.texts.append(t)
            self.marks.append(m)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sk_d_fix_text"), command=self.fix_text).pack(side="left")
        tk.Button(bar, text=tr("sk_d_fix_vals"), command=self.fix_values).pack(side="left", padx=6)
        tk.Button(bar, text=tr("sk_d_from1"), command=self.from_first).pack(side="left")
        tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
        self.summary = tk.Label(w, text="", anchor="w")
        self.summary.pack(fill="x", padx=10, pady=(0, 6))
        self.val_edits = {}
        w.bind("<Escape>", lambda _e: w.destroy())
        self.check()

    def text(self, li):
        return self.texts[li].get("1.0", "end-1c")

    def values(self, li):
        v = self.f.level_values(li)
        v.update({f: x for (i, f), x in self.val_edits.items() if i == li})
        return v

    def analyze(self):
        from ..skilldesc import analyze
        n = len(self.texts)
        return analyze([self.text(i) for i in range(n)], [self.values(i) for i in range(n)])

    def check(self):
        from ..skilldesc import numbers
        mapping, probs = self.analyze()
        self.mapping, self.probs = mapping, probs
        for li, t in enumerate(self.texts):
            t.tag_remove("bad", "1.0", "end")
            nums = numbers(self.text(li))
            bad = [p for p in probs if p[0] == li]
            for _i, k, _a, _f, _v in bad:
                if k < len(nums):
                    a, b_, _x = nums[k]
                    t.tag_add("bad", "1.0+%dc" % a, "1.0+%dc" % b_)
            self.marks[li].config(text="   ".join(tr("sk_d_bad", a, self.f._label(f), v)
                                                   for _i, _k, a, f, v in bad))
        cols = ", ".join(sorted({self.f._label(f) for f in mapping.values()}))
        lv = len({p[0] for p in probs})
        self.summary.config(text=(tr("sk_d_sum_bad", lv, cols) if lv else
                                  tr("sk_d_sum_ok", cols) if mapping else tr("sk_d_sum_none")),
                            fg="#b22" if lv else "#1a6e1a" if mapping else "#555")

    def fix_text(self):
        """Los numeros que no coinciden pasan a decir el valor del nivel."""
        from ..skilldesc import replace_number
        for li in sorted({p[0] for p in self.probs}):
            txt = self.text(li)
            for _i, k, _a, f, v in sorted([p for p in self.probs if p[0] == li], key=lambda p: -p[1]):
                txt = replace_number(txt, k, v)
            self.texts[li].delete("1.0", "end")
            self.texts[li].insert("1.0", txt)
        self.check()

    def fix_values(self):
        """Los valores que no coinciden pasan a ser el numero que dice la descripcion."""
        for li, _k, a, f, _v in self.probs:
            self.val_edits[(li, f)] = a
        self.check()

    def from_first(self):
        """El texto del primer nivel en todos, con los numeros de cada nivel."""
        from ..skilldesc import fill_from
        if not self.mapping:
            messagebox.showinfo(self.w.title(), tr("sk_d_sum_none"), parent=self.w)
            return
        base = self.text(0)
        for li in range(1, len(self.texts)):
            txt = fill_from(base, self.values(li), self.mapping)
            self.texts[li].delete("1.0", "end")
            self.texts[li].insert("1.0", txt)
        self.check()

    def ok(self):
        for li in range(len(self.texts)):
            txt = self.text(li)
            if txt != show(self.f.levels[li][1].get("Description")):
                self.f.edits[(li, "Description")] = txt
            else:
                self.f.edits.pop((li, "Description"), None)
        for (li, f), v in self.val_edits.items():
            self.f.edits[(li, f)] = str(v)
        self.w.destroy()
        self.f._fill()
        self.f._show_desc()
