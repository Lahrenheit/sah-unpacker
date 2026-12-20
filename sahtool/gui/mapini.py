# -*- coding: utf-8 -*-
"""Map.ini del servidor (PSM_Client\\Bin\\Data): donde empieza cada raza y, por mapa, si es campo o mazmorra, el
clima y donde reaparece cada faccion al morir. Las posiciones se ven y se marcan sobre el minimapa. Se cambian solo
los valores tocados (el resto del archivo, con sus comentarios en coreano, queda igual); la primera vez deja .bak."""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames
from ..srvini import IniFile

NUM = re.compile(r"-?\d+(?:\.\d+)?")
STARTS = (("HUGameStartMapPos", "mi_hu"), ("ELGameStartMapPos", "mi_el"), ("BAGameStartMapPos", "mi_ba"),
          ("DEGameStartMapPos", "mi_de"))
REBIRTH = (("RebirthMapPos", "mi_rb"), ("RebirthMapPos1", "mi_rb1"), ("RebirthMapPos2", "mi_rb2"))
WEATHER = (("WeatherState", "mi_w_state"), ("WeatherRate", "mi_w_rate"), ("WeatherPower", "mi_w_power"),
           ("WeatherDelay", "mi_w_delay"), ("WeatherNoneDelay", "mi_w_none"))


def nums(text):
    return [float(x) for x in NUM.findall(text or "")]


def set_nums(text, values):
    """Cambia los primeros numeros del texto por estos, sin tocar separadores ni parentesis."""
    it = iter(values)

    def rep(m):
        try:
            v = next(it)
        except StopIteration:
            return m.group(0)
        return str(int(v)) if float(v).is_integer() and "." not in m.group(0) else ("%.2f" % v).rstrip("0").rstrip(".")
    return NUM.sub(rep, text)


class MapIniEditor:
    def __init__(self, app, path):
        self.app, self.path = app, path
        self.sah = app.st.get("s")
        with open(path, "rb") as fh:
            self.ini = IniFile(fh.read())
        self.names = mapnames.names(self.sah)
        w = self.w = tk.Toplevel(app.root)
        w.title("%s — %s" % (tr("mi_title"), path))
        w.geometry("1140x760")
        tk.Label(w, text=tr("mi_hint"), fg="#555", anchor="w", justify="left", wraplength=960).pack(
            fill="x", padx=10, pady=(8, 4))
        # inicio por raza
        st = tk.LabelFrame(w, text=tr("mi_starts"), padx=6, pady=4)
        st.pack(fill="x", padx=10)
        self.vars = {}
        for r, (key, lab) in enumerate(STARTS):
            self._pos_row(st, r, "BASE", key, tr(lab))
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10, pady=6)
        left = tk.Frame(body)
        left.pack(side="left", fill="y")
        self.lb = tk.Listbox(left, width=34, activestyle="none", exportselection=False)
        sb = ttk.Scrollbar(left, orient="vertical", command=self.lb.yview)
        self.lb.config(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="y")
        sb.pack(side="left", fill="y")
        self.zones = []
        for name, _a, _b in self.ini.sections():
            m = re.match(r"SET_ZONE_(\d+)$", name.strip(), re.I)
            if m:
                self.zones.append((int(m.group(1)), name))
        self.zones.sort()
        self._fill_list()
        self.lb.bind("<<ListboxSelect>>", lambda _e: self.show())
        self.right = tk.Frame(body)
        self.right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", fill="x", expand=True)
        tk.Button(bar, text=tr("mi_save"), width=12, font=("MS Sans Serif", 9, "bold"), command=self.save).pack(
            side="right")
        tk.Button(bar, text=tr("dlg_close"), width=10, command=self.close).pack(side="right", padx=6)
        tk.Button(bar, text=tr("bz_title") + "...", command=self.battle_zones).pack(side="right")
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.cur = None
        if self.zones:
            self.lb.selection_set(0)
            self.show()

    def _fill_list(self):
        sel = self.lb.curselection()
        self.lb.delete(0, "end")
        for zid, name in self.zones:
            t = (self.ini.get(name, "MapType") or "").strip().upper()[:1]
            self.lb.insert("end", "%s  [%s]" % (mapnames.label(self.sah, zid, self.names),
                                                tr("mn_t_" + t) if t in ("F", "D") else "?"))
        if sel:
            self.lb.selection_set(sel[0])

    # ------------------------------------------------------------ posiciones
    def _pos_row(self, parent, r, sec, key, label, width=44, name_w=30):
        tk.Label(parent, text=label, anchor="e").grid(row=r, column=0, sticky="e", padx=(0, 4), pady=1)
        v = tk.StringVar(value=self.ini.get(sec, key, "") or "")
        e = tk.Entry(parent, textvariable=v, width=width)
        e.grid(row=r, column=1, sticky="w")
        name = tk.Label(parent, text="", fg="#555", anchor="w", width=name_w)
        name.grid(row=r, column=2, sticky="w", padx=6)

        def refresh(*_a):
            n = nums(v.get())
            name.config(text=(tr("mi_ignored") if n and n[0] < 0 else mapnames.label(self.sah, int(n[0]), self.names))
                        if n else "")
            if v.get().strip() != (self.ini.get(sec, key, "") or "").strip():
                if not (self.ini.get(sec, key) is None and not v.get().strip()):
                    self.ini.set(sec, key, v.get().strip())
                    self.status.config(text=tr("mi_unsaved"), fg="#a05a00")
        v.trace_add("write", refresh)
        refresh()
        tk.Button(parent, text=tr("mi_on_map"), command=lambda: self.on_map(v, label)).grid(row=r, column=3,
                                                                                           sticky="w")
        self.vars[(sec, key)] = v
        return v

    def on_map(self, v, label):
        n = nums(v.get())
        if len(n) < 4 or n[0] < 0:
            messagebox.showinfo(tr("mi_title"), tr("mi_need_map"), parent=self.w)
            return
        from .gatemap import pick_point
        pick_point(self.w, self.sah, int(n[0]), (n[1], n[2], n[3]),
                   lambda p: v.set(set_nums(v.get(), [n[0], p[0], p[1], p[2]])), label)

    # ------------------------------------------------------------ zona
    def show(self):
        sel = self.lb.curselection()
        if not sel:
            return
        zid, sec = self.zones[sel[0]]
        self.cur = sec
        for c in self.right.winfo_children():
            c.destroy()
        tk.Label(self.right, text=mapnames.label(self.sah, zid, self.names), font=("Segoe UI", 11, "bold"),
                 anchor="w").pack(fill="x")
        g = tk.Frame(self.right)
        g.pack(fill="x", pady=(6, 0))
        tk.Label(g, text=tr("mi_type")).grid(row=0, column=0, sticky="e")
        cur = (self.ini.get(sec, "MapType") or "").strip()
        cb = ttk.Combobox(g, width=16, values=["F · " + tr("mn_t_F"), "D · " + tr("mn_t_D")])
        cb.set("%s · %s" % (cur.upper(), tr("mn_t_" + cur.upper()[:1])) if cur and cur.upper()[:1] in "FD" else cur)
        self._type_cb = cb
        cb.grid(row=0, column=1, sticky="w", padx=4)

        def type_changed(*_a):
            val = cb.get().split("·")[0].strip()
            if val and val.upper() != (self.ini.get(sec, "MapType") or "").strip().upper():
                self.ini.set(sec, "MapType", val)
                self.status.config(text=tr("mi_unsaved"), fg="#a05a00")
                self._fill_list()
        cb.bind("<<ComboboxSelected>>", type_changed)
        cb.bind("<FocusOut>", type_changed)
        wf = tk.LabelFrame(self.right, text=tr("mi_weather"), padx=6, pady=4)
        wf.pack(fill="x", pady=(8, 0))
        for r, (key, lab) in enumerate(WEATHER):
            tk.Label(wf, text=tr(lab), anchor="e").grid(row=r, column=0, sticky="e")
            v = tk.StringVar(value=self.ini.get(sec, key, "") or "")
            tk.Entry(wf, textvariable=v, width=8, justify="right").grid(row=r, column=1, sticky="w", padx=4, pady=1)
            tk.Label(wf, text=tr(lab + "_h"), fg="#666").grid(row=r, column=2, sticky="w")

            def ch(*_a, key=key, v=v):
                val = v.get().strip()
                if val != (self.ini.get(sec, key, "") or "").strip() and (val or self.ini.get(sec, key) is not None):
                    self.ini.set(sec, key, val)
                    self.status.config(text=tr("mi_unsaved"), fg="#a05a00")
            v.trace_add("write", ch)
        rb = tk.LabelFrame(self.right, text=tr("mi_rebirth"), padx=6, pady=4)
        rb.pack(fill="x", pady=(8, 0))
        for r, (key, lab) in enumerate(REBIRTH):
            self._pos_row(rb, r, sec, key, tr(lab), 24, 16)
        tk.Label(rb, text=tr("mi_rb_hint"), fg="#666", anchor="w", justify="left", wraplength=560).grid(
            row=3, column=0, columnspan=4, sticky="w", pady=(4, 0))
        known = {k.lower() for k, _l in WEATHER + REBIRTH} | {"maptype"}
        other = [(k, v) for k, v in self.ini.items(sec) if k.lower() not in known]
        if other:
            tk.Label(self.right, text=tr("mi_other") + "  " + "  ·  ".join("%s = %s" % kv for kv in other),
                     fg="#555", anchor="w", justify="left", wraplength=560).pack(fill="x", pady=(8, 0))

    def battle_zones(self):
        if self.ini.to_bytes() != self.ini.raw:
            if not messagebox.askyesno(tr("mi_title"), tr("bz_save_first"), parent=self.w) or not self.save():
                return
        from .newmap import BattleZones
        bz = BattleZones(self.app, self.w)

        def reload_(_e=None):
            with open(self.path, "rb") as fh:
                self.ini = IniFile(fh.read())
        if hasattr(bz, "w"):
            bz.w.bind("<Destroy>", reload_, add="+")

    # ------------------------------------------------------------ guardar
    def save(self):
        data = self.ini.to_bytes()
        if data == self.ini.raw:
            self.status.config(text=tr("mi_nochange"), fg="#555")
            return True
        try:
            from .svmap_editor import save_svmap_file
            save_svmap_file(self.path)(data)
        except OSError as e:
            messagebox.showerror(tr("mi_title"), str(e), parent=self.w)
            return False
        self.ini = IniFile(data)
        self.status.config(text=tr("mi_saved", os.path.basename(self.path)), fg="#1a5e1a")
        return True

    def close(self):
        if self.ini.to_bytes() != self.ini.raw:
            ans = messagebox.askyesnocancel(tr("mi_title"), tr("mi_save_q"), parent=self.w)
            if ans is None:
                return
            if ans and not self.save():
                return
        self.w.destroy()
