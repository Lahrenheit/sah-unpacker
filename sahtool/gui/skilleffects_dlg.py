# -*- coding: utf-8 -*-
"""Ventana "Efectos de skills" (como la pestana Skill Effects de effect-renderer): elegir clase y skill, el nivel,
y ver en 3D los efectos de cada momento (inicio del casteo, casteo, proyectil, area, impacto)."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr

ROLE_KEYS = {"startCast": "se_start", "casting": "se_casting", "castProjectile": "se_projectile",
             "secondaryOrStop": "se_secondary", "area": "se_area", "target": "se_target"}


def role_label(key, default):
    k = ROLE_KEYS.get(key)
    return tr(k) if k else default


class SkillEffectsDialog:
    def __init__(self, root, sah, assets=None, select=None):
        from .model3d_view import ModelViewer
        from ..model3d import skilleffects as se
        self.se = se
        self.sah = sah
        self.assets = assets or ModelViewer.assets_for(sah)
        self.cat = None
        self.names = self._client_names()
        w = self.w = tk.Toplevel(root)
        w.title(tr("se_title"))
        w.geometry("760x620")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=(8, 4))
        self.cat_lbl = tk.Label(top, text="", anchor="w", fg="#555")
        self.cat_lbl.pack(side="left", fill="x", expand=True)
        tk.Button(top, text=tr("se_pick"), command=self.pick_catalog).pack(side="right")
        flt = tk.Frame(w)
        flt.pack(fill="x", padx=8, pady=4)
        tk.Label(flt, text=tr("se_class")).pack(side="left")
        self.cls = ttk.Combobox(flt, state="readonly", width=22)
        self.cls.pack(side="left", padx=(2, 10))
        self.cls.bind("<<ComboboxSelected>>", lambda _e: self.fill())
        tk.Label(flt, text=tr("search")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(flt, textvariable=self.q, width=20).pack(side="left", padx=(2, 10))
        self.only = tk.BooleanVar(value=True)
        tk.Checkbutton(flt, text=tr("se_only"), variable=self.only, command=self.fill).pack(side="left")
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8)
        self.tv = ttk.Treeview(fr, columns=("id", "name", "roles"), show="headings", selectmode="browse")
        for c, k, wd in (("id", "#", 60), ("name", "se_skill", 230), ("roles", "se_roles", 400)):
            self.tv.heading(c, text=tr(k) if k != "#" else "Id", anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "roles")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(side="left", fill="both", expand=True)
        self.tv.bind("<Double-1>", lambda _e: self.view())
        self.tv.bind("<Return>", lambda _e: self.view())
        bot = tk.Frame(w)
        bot.pack(fill="x", padx=8, pady=8)
        tk.Label(bot, text=tr("se_level")).pack(side="left")
        self.level = tk.Spinbox(bot, from_=1, to=20, width=4)
        self.level.pack(side="left", padx=4)
        tk.Button(bot, text=tr("se_view"), font=("MS Sans Serif", 9, "bold"), command=self.view).pack(side="left",
                                                                                                    padx=10)
        tk.Label(bot, text=tr("se_hint"), fg="#666", justify="left", wraplength=480).pack(side="left")
        self.select = select
        p = se.find_catalog()
        if p:
            self.load(p)
        else:
            self.cat_lbl.config(text=tr("se_nocat"), fg="#b22")

    def _client_names(self):
        """Nombres de las skills del Skill.SData del cliente (los del catalogo pueden estar en otro idioma)."""
        out = {}
        try:
            p = self.assets.find("Skill.SData")
            if p:
                from ..sdata.formats import SDataDoc
                doc = SDataDoc("Skill.SData", self.assets.read(p))
                for meta, r in doc.tables[0].rows:
                    if r["SkillLevel"] and meta["SkillId"] not in out and r["Name"].text:
                        out[meta["SkillId"]] = r["Name"].text
        except Exception:  # noqa
            pass
        return out

    def pick_catalog(self):
        p = filedialog.askopenfilename(parent=self.w, title=tr("se_pick"),
                                       filetypes=[("skill_effect_catalogue.json", "*.json"), ("*", "*.*")])
        if p:
            self.load(p, True)

    def load(self, path, remember=False):
        try:
            self.cat = self.se.Catalog(path)
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("se_title"), str(e), parent=self.w)
            return
        if remember:
            self.se.remember_catalog(path)
        self.cat_lbl.config(text=tr("se_cat", path, len(self.cat.skills)), fg="#1a5e1a")
        self.cls.config(values=[tr("se_all")] + self.cat.classes)
        self.cls.current(0)
        self.fill()
        if self.select:
            sid, lv = self.select
            self.level.delete(0, "end")
            self.level.insert(0, str(max(1, lv)))
            if self.tv.exists(str(sid)):
                self.tv.selection_set(str(sid))
                self.tv.see(str(sid))
            else:
                self.only.set(False)
                self.fill()
                if self.tv.exists(str(sid)):
                    self.tv.selection_set(str(sid))
                    self.tv.see(str(sid))

    def name_of(self, s):
        return self.names.get(int(s["id"])) or s.get("name") or ""

    def fill(self):
        if self.cat is None:
            return
        self.tv.delete(*self.tv.get_children())
        ci = self.cls.current()
        cls = self.cat.classes[ci - 1] if ci > 0 else None
        q = self.q.get().strip().lower()
        for s in self.cat.skills:
            roles = self.cat.roles(s)
            if self.only.get() and not roles:
                continue
            if cls and cls not in (s.get("classes") or []):
                continue
            nm = self.name_of(s)
            if q and q not in nm.lower() and q not in (s.get("name") or "").lower() and q != str(s["id"]):
                continue
            summary = ", ".join(role_label(k, r.get("label", k)) for k, r in roles)
            self.tv.insert("", "end", iid=str(s["id"]), values=(s["id"], nm, summary))

    def view(self):
        from .model3d_view import ModelViewer
        if self.cat is None:
            messagebox.showinfo(tr("se_title"), tr("se_nocat"), parent=self.w)
            return
        sel = self.tv.selection()
        if not sel:
            return
        skill = self.cat.by_id[int(sel[0])]
        try:
            lv = int(self.level.get())
        except ValueError:
            lv = 1
        doc = self.se.build_document(self.assets, self.cat, skill, lv, role_label)
        if not any(sc is not None for sc in doc.scenes):
            messagebox.showinfo(tr("se_title"), tr("se_missing", "\n".join("%s: %s" % r[:2] for r in doc.rows)),
                                parent=self.w)
            return
        ModelViewer(self.w, self.sah, "", title="%s — %s" % (self.name_of(skill) or skill.get("name"), tr("se_title")),
                    assets=self.assets, doc=doc)


def open_dialog(root, sah, select=None):
    if sah is None:
        messagebox.showinfo(tr("se_title"), tr("sd_3d_nosah"))
        return None
    import importlib.util
    if importlib.util.find_spec("numpy") is None:
        messagebox.showerror(tr("se_title"), tr("m3d_numpy"))
        return None
    return SkillEffectsDialog(root, sah, select=select)

