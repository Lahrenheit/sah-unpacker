# -*- coding: utf-8 -*-
"""Editores de .ini del servidor con nombres e iconos (en vez de numeros sueltos):

  ChaoticSquare.ini  recetas de sintesis (Chaotic Square): materiales, resultado, chance.
  RewardItem.ini     premios por tiempo conectado.
  ItemEnchant.ini    chance de encantar con lapisianas (+0 -> +20) y lo que suma cada nivel, con grafico.
  Obelisk.ini        reliquias (obeliscos), sus monstruos y portales, con nombres (solo ver; se edita como texto).

Se guardan en el disco (la primera vez queda .bak y una version en historial\\servidor). Sin cambios, el archivo queda
igual byte a byte."""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames
from ..srvini import IniFile
from .refs import ClientRefs, ItemCell

SPECIAL = {"chaoticsquare.ini": "ChaoticEditor", "rewarditem.ini": "RewardEditor",
           "itemenchant.ini": "EnchantEditor", "obelisk.ini": "ObeliskViewer", "obeliskwar.ini": "ObeliskViewer",
           "guildhouse.ini": "GuildHouseEditor", "itemremake4.ini": "RemakeEditor",
           "itemremake5.ini": "RemakeEditor", "mobcreate.ini": "MobCreateViewer", "map.ini": "map"}


def open_special(app, path, parent=None):
    """Abre el editor propio del .ini si tiene uno; False si no."""
    kind = SPECIAL.get(os.path.basename(path).lower())
    if kind is None:
        return False
    if kind == "map":
        from .mapini import MapIniEditor
        MapIniEditor(app, path)
        return True
    globals()[kind](app, path, parent)
    return True


class _Base:
    title_key = ""

    def __init__(self, app, path, parent=None, size="1040x700"):
        self.app, self.path = app, path
        self.sah = app.st.get("s") if app.st.get("sah") and not app.st.get("patch") else app.st.get("s")
        self.refs = ClientRefs.of(self.sah)
        with open(path, "rb") as fh:
            self.raw = fh.read()
        self.ini = IniFile(self.raw)
        w = self.w = tk.Toplevel(parent or app.root)
        w.title("%s — %s" % (tr(self.title_key), path))
        w.geometry(size)
        w.protocol("WM_DELETE_WINDOW", self.close)

    def bar(self, hint=True):
        b = tk.Frame(self.w)
        b.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        self.status = tk.Label(b, text="", anchor="w", fg="#555")
        self.status.pack(side="left", fill="x", expand=True)
        tk.Button(b, text=tr("mi_save"), width=12, font=("MS Sans Serif", 9, "bold"), command=self.save).pack(
            side="right")
        tk.Button(b, text=tr("dlg_close"), width=10, command=self.close).pack(side="right", padx=6)
        tk.Button(b, text=tr("si_as_text"), command=self.as_text).pack(side="right")
        return b

    def as_text(self):
        from .svmap_editor import TextEditor
        if self.data() != self.raw and not messagebox.askyesno(self.w.title(), tr("si_text_q"), parent=self.w):
            return
        self.w.destroy()
        with open(self.path, "rb") as fh:
            TextEditor(self.app.root, self.path, fh.read())

    def data(self):
        return self.raw

    def save(self):
        data = self.data()
        if data == self.raw:
            self.status.config(text=tr("mi_nochange"), fg="#555")
            return True
        try:
            from .svmap_editor import save_svmap_file
            save_svmap_file(self.path)(data)
        except OSError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        self.raw = data
        self.status.config(text=tr("mi_saved", os.path.basename(self.path)), fg="#1a5e1a")
        return True

    def close(self):
        try:
            changed = self.data() != self.raw
        except ValueError:
            changed = True
        if changed:
            ans = messagebox.askyesnocancel(self.w.title(), tr("mi_save_q"), parent=self.w)
            if ans is None:
                return
            if ans and not self.save():
                return
        self.w.destroy()

    def mark(self, *_a):
        if hasattr(self, "status"):
            self.status.config(text=tr("mi_unsaved"), fg="#a05a00")


def _ints(text, n=None):
    out = [int(x) for x in re.findall(r"-?\d+", text or "")]
    if n is not None:
        out = (out + [0] * n)[:n]
    return out


# ------------------------------------------------------------------ Chaotic Square
class ChaoticEditor(_Base):
    title_key = "cs_title"
    KEYS = ("ItemID", "SuccessRate", "MaterialType", "MaterialTypeID", "MaterialCount", "CreateType", "CreateTypeID",
            "CreateCount")
    SLOTS = 24

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "1240x760")
        self.recipes = []
        for name, _a, _b in self.ini.sections():
            if name.lower().startswith("itemsynthesis_"):
                d = dict((k.lower(), v) for k, v in self.ini.items(name))
                self.recipes.append({
                    "ItemID": int((_ints(d.get("itemid", "0")) or [0])[0]),
                    "SuccessRate": int((_ints(d.get("successrate", "0")) or [0])[0]),
                    "mt": _ints(d.get("materialtype"), self.SLOTS), "mi": _ints(d.get("materialtypeid"), self.SLOTS),
                    "mc": _ints(d.get("materialcount"), self.SLOTS),
                    "ct": int((_ints(d.get("createtype", "0")) or [0])[0]),
                    "ci": int((_ints(d.get("createtypeid", "0")) or [0])[0]),
                    "cc": int((_ints(d.get("createcount", "0")) or [0])[0])})
        self.orig = self._text(self.recipes)
        tk.Label(self.w, text=tr("cs_hint"), fg="#555", anchor="w", justify="left", wraplength=1140).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        body = tk.Frame(self.w)
        body.pack(fill="both", expand=True, padx=10)
        left = tk.Frame(body)
        left.pack(side="left", fill="y")
        self.lb = tk.Listbox(left, width=32, activestyle="none", exportselection=False)
        self.lb.pack(fill="y", expand=True)
        lb2 = tk.Frame(left)
        lb2.pack(fill="x", pady=4)
        tk.Button(lb2, text=tr("cs_new"), command=self.new).pack(side="left")
        tk.Button(lb2, text=tr("cs_dup"), command=self.dup).pack(side="left", padx=4)
        tk.Button(lb2, text=tr("cs_del"), command=self.delete).pack(side="left")
        self.lb.bind("<<ListboxSelect>>", lambda _e: self.show())
        self.right = tk.Frame(body)
        self.right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.cur = None
        self.fill()
        if self.recipes:
            self.lb.selection_set(0)
            self.show()

    def label(self, k, r):
        return "%d · %s (%d%%)" % (k, self.refs.item_label(r["ct"], r["ci"]) or "-", r["SuccessRate"])

    def fill(self):
        sel = self.lb.curselection()
        self.lb.delete(0, "end")
        for k, r in enumerate(self.recipes):
            self.lb.insert("end", self.label(k, r))
        if sel and sel[0] < len(self.recipes):
            self.lb.selection_set(sel[0])

    def show(self):
        self.commit()
        sel = self.lb.curselection()
        for c in self.right.winfo_children():
            c.destroy()
        if not sel:
            self.cur = None
            return
        self.cur = sel[0]
        r = self.recipes[self.cur]
        S = tk.StringVar
        self.v = {"ItemID": S(value=str(r["ItemID"])), "SuccessRate": S(value=str(r["SuccessRate"])),
                  "ct": S(value=str(r["ct"])), "ci": S(value=str(r["ci"])), "cc": S(value=str(r["cc"])),
                  "mt": [S(value=str(x)) for x in r["mt"]], "mi": [S(value=str(x)) for x in r["mi"]],
                  "mc": [S(value=str(x)) for x in r["mc"]]}
        top = tk.LabelFrame(self.right, text=tr("cs_result"), padx=6, pady=4)
        top.pack(fill="x")
        ItemCell(top, self.refs, 0, 0, self.v["ct"], self.v["ci"], self.v["cc"], on_change=self.mark)
        g = tk.Frame(self.right)
        g.pack(fill="x", pady=(6, 0))
        tk.Label(g, text=tr("cs_rate")).grid(row=0, column=0, sticky="e")
        tk.Entry(g, textvariable=self.v["SuccessRate"], width=6, justify="right").grid(row=0, column=1, sticky="w",
                                                                                      padx=4)
        tk.Label(g, text="%").grid(row=0, column=2, sticky="w")
        tk.Label(g, text=tr("cs_itemid")).grid(row=1, column=0, sticky="e", pady=(4, 0))
        ItemCell(g, self.refs, 1, 1, id_var=self.v["ItemID"], on_change=self.mark)
        mf = tk.LabelFrame(self.right, text=tr("cs_mats"), padx=6, pady=4)
        mf.pack(fill="both", expand=True, pady=(6, 0))
        half = self.SLOTS // 2
        for k in range(self.SLOTS):
            col = 0 if k < half else 8
            tk.Label(mf, text="%d" % (k + 1), fg="#666").grid(row=k % half, column=col, sticky="e", padx=(8 if col else
                                                                                                       0, 2))
            ItemCell(mf, self.refs, k % half, col + 1, self.v["mt"][k], self.v["mi"][k], self.v["mc"][k],
                     on_change=self.mark, name_width=17)

    def commit(self):
        """Pasa lo de la ventana a la receta elegida (ValueError si hay un numero mal escrito)."""
        if self.cur is None or not hasattr(self, "v") or self.cur >= len(self.recipes):
            return
        r = self.recipes[self.cur]
        num = lambda var: int(var.get().strip() or 0)  # noqa: E731
        r["ItemID"], r["SuccessRate"] = num(self.v["ItemID"]), num(self.v["SuccessRate"])
        r["ct"], r["ci"], r["cc"] = num(self.v["ct"]), num(self.v["ci"]), num(self.v["cc"])
        for key in ("mt", "mi", "mc"):
            r[key] = [num(x) for x in self.v[key]]
        txt = self.label(self.cur, r)
        if self.lb.get(self.cur) != txt:
            self.lb.delete(self.cur)
            self.lb.insert(self.cur, txt)
            self.lb.selection_set(self.cur)

    def new(self):
        self.commit()
        base = self.recipes[self.cur] if self.cur is not None else None
        self.recipes.append({"ItemID": base["ItemID"] if base else 0, "SuccessRate": 100, "mt": [0] * self.SLOTS,
                             "mi": [0] * self.SLOTS, "mc": [0] * self.SLOTS, "ct": 0, "ci": 0, "cc": 1})
        self._go(len(self.recipes) - 1)

    def dup(self):
        if self.cur is None:
            return
        self.commit()
        import copy
        self.recipes.insert(self.cur + 1, copy.deepcopy(self.recipes[self.cur]))
        self._go(self.cur + 1)

    def delete(self):
        if self.cur is None:
            return
        del self.recipes[self.cur]
        k = min(self.cur, len(self.recipes) - 1)
        self.cur = None
        self._go(k)

    def _go(self, k):
        self.cur = None
        self.fill()
        self.lb.selection_clear(0, "end")
        if k >= 0:
            self.lb.selection_set(k)
            self.lb.see(k)
        self.show()
        self.mark()

    @staticmethod
    def _text(recipes):
        out = []
        for k, r in enumerate(recipes):
            out += ["[ItemSynthesis_%d]" % k, "ItemID=%d" % r["ItemID"], "SuccessRate=%d" % r["SuccessRate"],
                    "MaterialType=" + ",".join(map(str, r["mt"])), "MaterialTypeID=" + ",".join(map(str, r["mi"])),
                    "MaterialCount=" + ",".join(map(str, r["mc"])), "CreateType=%d" % r["ct"],
                    "CreateTypeID=%d" % r["ci"], "CreateCount=%d" % r["cc"], ""]
        return out

    def data(self):
        try:
            self.commit()
        except ValueError:
            raise ValueError(tr("cs_bad"))
        lines = self._text(self.recipes)
        if lines == self.orig:
            return self.raw
        if lines and not lines[-1]:
            lines = lines[:-1]
        text = self.ini.eol.join(lines)
        data = text.encode(self.ini.enc, "replace")
        return (b"\xef\xbb\xbf" + data) if self.ini.bom else data

    def save(self):
        try:
            self.data()
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        ok = _Base.save(self)
        if ok:
            self.orig = self._text(self.recipes)
        return ok


# ------------------------------------------------------------------ RewardItem
class RewardEditor(_Base):
    title_key = "rw_title"

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "820x480")
        self.rows = []
        for name, _a, _b in self.ini.sections():
            if name.lower().startswith("rewarditem_"):
                d = dict((k.lower(), v) for k, v in self.ini.items(name))
                self.rows.append([int((_ints(d.get(k, "0")) or [0])[0]) for k in ("delay", "type", "typeid",
                                                                                  "count")])
        self.orig = [list(r) for r in self.rows]
        tk.Label(self.w, text=tr("rw_hint"), fg="#555", anchor="w", justify="left", wraplength=780).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        b2 = tk.Frame(self.w)
        b2.pack(side="bottom", fill="x", padx=10)
        tk.Button(b2, text=tr("rw_add"), command=self.add).pack(side="left")
        self.grid = tk.Frame(self.w)
        self.grid.pack(fill="both", expand=True, padx=10)
        self.draw()

    def draw(self):
        for c in self.grid.winfo_children():
            c.destroy()
        for c, t in enumerate((tr("rw_delay"), tr("qf_r_items"))):
            tk.Label(self.grid, text=t, font=("Segoe UI", 9, "bold")).grid(row=0, column=c * 1, sticky="w",
                                                                           columnspan=1 if c == 0 else 8)
        self.vars = []
        for k, r in enumerate(self.rows):
            vs = [tk.StringVar(value=str(x)) for x in r]
            tk.Entry(self.grid, textvariable=vs[0], width=6, justify="right").grid(row=k + 1, column=0, sticky="w",
                                                                                  pady=1)
            ItemCell(self.grid, self.refs, k + 1, 1, vs[1], vs[2], vs[3], on_change=self.mark)
            tk.Button(self.grid, text="✕", width=2, command=lambda k=k: self.remove(k)).grid(row=k + 1, column=9,
                                                                                          padx=4)
            vs[0].trace_add("write", self.mark)
            self.vars.append(vs)

    def commit(self):
        self.rows = [[int(v.get().strip() or 0) for v in vs] for vs in self.vars]

    def add(self):
        self.commit()
        self.rows.append(list(self.rows[-1]) if self.rows else [5, 0, 0, 1])
        self.draw()
        self.mark()

    def remove(self, k):
        self.commit()
        del self.rows[k]
        self.draw()
        self.mark()

    def data(self):
        try:
            self.commit()
        except ValueError:
            raise ValueError(tr("cs_bad"))
        if self.rows == self.orig:
            return self.raw
        lines = []
        for k, r in enumerate(self.rows, 1):
            lines += ["[RewardItem_%d]" % k] + (["; minutes"] if k == 1 else []) + [
                "Delay=%d" % r[0], "Type=%d" % r[1], "TypeID=%d" % r[2], "Count=%d" % r[3], ""]
        text = self.ini.eol.join(lines[:-1])
        data = text.encode(self.ini.enc, "replace")
        return (b"\xef\xbb\xbf" + data) if self.ini.bom else data

    def save(self):
        try:
            self.data()
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        ok = _Base.save(self)
        if ok:
            self.orig = [list(r) for r in self.rows]
        return ok


# ------------------------------------------------------------------ ItemEnchant
class EnchantEditor(_Base):
    title_key = "en_title"
    RATE, ADD = "LapisianEnchantPercentRate", "LapisianEnchantAddValue"
    STEPS = 21

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "1100x720")
        tk.Label(self.w, text=tr("en_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        body = tk.Frame(self.w)
        body.pack(fill="both", expand=True, padx=10)
        g = tk.Frame(body)
        g.pack(side="left", fill="y")
        heads = ("+", tr("en_w_rate"), "%", tr("en_d_rate"), "%", tr("en_w_add"), tr("en_d_add"),
                 tr("en_w_need"), tr("en_d_need"))
        for c, h in enumerate(heads):
            tk.Label(g, text=h, font=("Segoe UI", 8, "bold"), wraplength=90).grid(row=0, column=c, padx=2)
        self.v = {}
        self.pct, self.need = {}, {}
        for s in range(self.STEPS):
            key = "%02d" % s
            tk.Label(g, text="%d→%d" % (s, s + 1)).grid(row=s + 1, column=0, sticky="e")
            for c, (sec, kind) in ((1, (self.RATE, "Weapon")), (3, (self.RATE, "Defense")), (5, (self.ADD, "Weapon")),
                                   (6, (self.ADD, "Defense"))):
                var = tk.StringVar(value=self.ini.get(sec, "%sStep%s" % (kind, key), "") or "")
                tk.Entry(g, textvariable=var, width=9, justify="right").grid(row=s + 1, column=c, padx=1, pady=0)
                var.trace_add("write", lambda *_a, sec=sec, kind=kind, key=key, var=var: self.changed(sec, kind, key,
                                                                                                    var))
                self.v[(sec, kind, s)] = var
            for c, kind in ((2, "Weapon"), (4, "Defense")):
                lab = tk.Label(g, text="", fg="#555", width=7, anchor="e")
                lab.grid(row=s + 1, column=c)
                self.pct[(kind, s)] = lab
            for c, kind in ((7, "Weapon"), (8, "Defense")):
                lab = tk.Label(g, text="", fg="#555", width=8, anchor="e")
                lab.grid(row=s + 1, column=c)
                self.need[(kind, s)] = lab
        tk.Label(g, text=tr("en_need_h"), fg="#666", wraplength=600, justify="left").grid(
            row=self.STEPS + 2, column=0, columnspan=9, sticky="w", pady=(6, 0))
        self.cv = tk.Canvas(body, bg="white", highlightthickness=1, highlightbackground="#aaa")
        self.cv.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.cv.bind("<Configure>", lambda _e: self.draw())
        self.update_calc()

    def changed(self, sec, kind, key, var):
        val = var.get().strip()
        if val and val != (self.ini.get(sec, "%sStep%s" % (kind, key), "") or "").strip():
            self.ini.set(sec, "%sStep%s" % (kind, key), val)
            self.mark()
        self.update_calc()

    def rate(self, kind, s):
        try:
            return max(0, int(self.v[(self.RATE, kind, s)].get().strip())) / 1000000.0
        except ValueError:
            return None

    def update_calc(self):
        for kind in ("Weapon", "Defense"):
            total = 0.0
            for s in range(self.STEPS):
                p = self.rate(kind, s)
                self.pct[(kind, s)].config(text="" if p is None else ("%.2f" % (p * 100)).rstrip("0").rstrip("."))
                if p and total is not None:
                    total += 1.0 / p
                else:
                    total = None
                self.need[(kind, s)].config(text="" if total is None else ("%.0f" % total if total >= 10 else
                                                                           "%.1f" % total))
        self.draw()

    def draw(self):
        cv = self.cv
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 50 or H < 50:
            return
        import math
        L, R, T, B = 50, 16, 24, 36
        cv.create_text(L, 10, text=tr("en_chart"), anchor="w", font=("Segoe UI", 9, "bold"))
        lo, hi = -4.0, 0.0                                    # 0.01 % .. 100 % (escala logaritmica)
        for e in range(-4, 1):
            y = T + (hi - e) / (hi - lo) * (H - T - B)
            cv.create_line(L, y, W - R, y, fill="#eee")
            cv.create_text(L - 4, y, text=("%g%%" % (10 ** e * 100)), anchor="e", font=("Segoe UI", 7))
        for s in range(0, self.STEPS, 2):
            x = L + s / (self.STEPS - 1) * (W - L - R)
            cv.create_text(x, H - B + 12, text="+%d" % (s + 1), font=("Segoe UI", 7))
        for kind, col in (("Weapon", "#d0602a"), ("Defense", "#2a6ed0")):
            pts = []
            for s in range(self.STEPS):
                p = self.rate(kind, s)
                if p:
                    y = T + (hi - max(lo, math.log10(p))) / (hi - lo) * (H - T - B)
                    pts += [L + s / (self.STEPS - 1) * (W - L - R), y]
            if len(pts) >= 4:
                cv.create_line(*pts, fill=col, width=2)
        cv.create_text(W - R, H - 8, text="■ " + tr("en_w"), fill="#d0602a", anchor="e", font=("Segoe UI", 8))
        cv.create_text(W - R - 90, H - 8, text="■ " + tr("en_d"), fill="#2a6ed0", anchor="e", font=("Segoe UI", 8))

    def data(self):
        return self.ini.to_bytes()

    def save(self):
        ok = _Base.save(self)
        if ok:
            self.ini = IniFile(self.raw)
        return ok


# ------------------------------------------------------------------ Obelisk (editar)
OBE = re.compile(r"^(\s*)\[(Obelisk_\d+)\]\s*=\s*\(([^()]*)\)\s*,\s*\(([^()]*)\)\s*,\s*(-?\d+)(.*)$", re.I)
GUARD = re.compile(r"^(\s*)\[Mob\]\s*=\s*\(([^()]*)\)\s*,\s*\(([^()]*)\)\s*,\s*(\d+)(.*)$", re.I)
ZONE = re.compile(r"^\s*\[zone_(\d+)\]", re.I)


def _floats(text):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text or "")]


def parse_obelisks(lines):
    """{zona: [reliquia]} con reliquia = {"line", "name", "pos", "mobs", "country", "guards": [guardia]} y
    guardia = {"line", "pos" (x, y, z, radio), "ids", "count"}."""
    out, zone, obe = {}, None, None
    for i, raw in enumerate(lines):
        code = raw.split("//", 1)[0]
        m = ZONE.match(code)
        if m:
            zone, obe = int(m.group(1)), None
            out.setdefault(zone, [])
            continue
        if zone is None:
            continue
        m = OBE.match(code)
        if m:
            obe = {"line": i, "name": m.group(2), "pos": (_floats(m.group(3)) + [0, 0, 0])[:3],
                   "mobs": (_ints(m.group(4)) + [0, 0, 0])[:3], "country": int(m.group(5)), "guards": []}
            out[zone].append(obe)
            continue
        m = GUARD.match(code)
        if m and obe is not None:
            obe["guards"].append({"line": i, "pos": (_floats(m.group(2)) + [0, 0, 0, 1])[:4],
                                  "ids": _ints(m.group(3)), "count": int(m.group(4))})
    return out


PORTAL = re.compile(r"^(\s*)\[Portal_(\d+)\s*,\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*\](.*)$", re.I)
SIDE = re.compile(r"^(\s*)\[(light|fury)\]\s*=\s*(.*?)\s*$", re.I)


def parse_portals(lines):
    """[portal] con portal = {"line", "num", "map", "pid", "sides": [{"line", "side", "value"}]}"""
    out, cur = [], None
    for i, raw in enumerate(lines):
        code = raw.split("//", 1)[0]
        m = PORTAL.match(code)
        if m:
            cur = {"line": i, "num": m.group(2), "map": int(m.group(3)), "pid": int(m.group(4)), "sides": []}
            out.append(cur)
            continue
        if ZONE.match(code):
            cur = None
            continue
        m = SIDE.match(code)
        if m and cur is not None:
            cur["sides"].append({"line": i, "side": m.group(2), "value": m.group(3)})
    return out


def _num(v):
    return ("%.2f" % v) if abs(v - round(v)) > 1e-6 else str(int(round(v)))


def obelisk_line(old, o):
    m = OBE.match(old.split("//", 1)[0])
    indent = m.group(1) if m else "    "
    tail = old[len(old.split("//", 1)[0]):]
    trail = (m.group(6) if m else "")
    return "%s[%s] = (%s),(%s),%d%s%s" % (indent, o["name"], ",".join("%.2f" % v for v in o["pos"]),
                                          ", ".join(str(v) for v in o["mobs"]), o["country"], trail, tail)


def guard_line(old, g, indent="        "):
    m = GUARD.match((old or "").split("//", 1)[0])
    indent = m.group(1) if m else indent
    tail = (old or "")[len((old or "").split("//", 1)[0]):]
    p = g["pos"]
    return "%s[Mob] = (%s,%s,%s,%s),(%s),%d%s" % (indent, "%.2f" % p[0], "%.2f" % p[1], "%.2f" % p[2], _num(p[3]),
                                                 ", ".join(str(v) for v in g["ids"]), g["count"], tail)


class ObeliskViewer(_Base):
    """Reliquias de cada mapa sobre el minimapa: clic mueve la elegida (o la guardia), se cambian los monstruos por
    numero con el nombre al lado, y se agregan o quitan guardias. Los portales de invasion se ven en la lista."""
    title_key = "ob_title"
    BOX = 512

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "1180x760")
        from ..srvini import decode
        self.text, self.enc, self.bom = decode(self.raw)
        self.eol = "\r\n" if "\r\n" in self.text else "\n"
        self.lines = self.text.split(self.eol)
        self.data_ = parse_obelisks(self.lines)
        self.known = mapnames.names(self.sah)
        tk.Label(self.w, text=tr("ob_hint2"), fg="#555", anchor="w", justify="left", wraplength=1140).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        body = tk.Frame(self.w)
        body.pack(fill="both", expand=True, padx=10)
        left = tk.Frame(body)
        left.pack(side="left", fill="both", expand=True)
        tv = self.tv = ttk.Treeview(left, columns=("info",), show="tree headings")
        tv.heading("#0", text=tr("ob_what"), anchor="w")
        tv.heading("info", text=tr("ob_detail"), anchor="w")
        tv.column("#0", width=230)
        tv.column("info", width=330)
        sb = ttk.Scrollbar(left, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        tv.bind("<<TreeviewSelect>>", lambda _e: self.selected())
        right = tk.Frame(body)
        right.pack(side="left", fill="y", padx=(10, 0))
        self.cv = tk.Canvas(right, width=self.BOX, height=self.BOX, bg="#222", highlightthickness=0,
                            cursor="crosshair")
        self.cv.pack()
        self.cv.bind("<Button-1>", self.click)
        self.pos_lbl = tk.Label(right, text="", anchor="w", justify="left", wraplength=self.BOX)
        self.pos_lbl.pack(fill="x")
        self.edit = tk.Frame(right)
        self.edit.pack(fill="x", pady=(4, 0))
        self.sel = None              # (zona, i, j o None)
        self.map_cache = {}
        self.fill()

    # ------------------------------------------------------------ lista
    def mob(self, i):
        return "%d · %s" % (i, self.refs.mob_label(i)) if i else "-"

    def fill(self):
        tv = self.tv
        opened = {tv.item(i, "text") for i in tv.get_children() if tv.item(i, "open")}
        tv.delete(*tv.get_children())
        self.iids = {}
        self.portals = parse_portals(self.lines)
        if self.portals:
            pi = tv.insert("", "end", text=tr("ob_portals"), open=tr("ob_portals") in opened)
            self.iids[pi] = ("P", None, None)
            for k, p in enumerate(self.portals):
                it = tv.insert(pi, "end", text="Portal %s" % p["num"], values=(
                    "%s · id %d · %s" % (mapnames.label(self.sah, p["map"], self.known), p["pid"],
                                         "  ".join("%s = %s" % (sd["side"], sd["value"]) for sd in p["sides"])),))
                self.iids[it] = ("P", k, None)
        for z in sorted(self.data_):
            zl = mapnames.label(self.sah, z, self.known)
            zi = tv.insert("", "end", text=zl, open=zl in opened)
            self.iids[zi] = (z, None, None)
            for i, o in enumerate(self.data_[z]):
                oi = tv.insert(zi, "end", text=o["name"], values=(
                    " / ".join(self.mob(m) for m in o["mobs"]) + "  · " + tr("ob_country") + " " +
                    (tr("ob_c_%d" % o["country"]) if 0 <= o["country"] < 3 else str(o["country"])),))
                self.iids[oi] = (z, i, None)
                for j, g in enumerate(o["guards"]):
                    gi = tv.insert(oi, "end", text="  [Mob] x%d" % g["count"],
                                   values=(" / ".join(self.mob(m) for m in g["ids"]),))
                    self.iids[gi] = (z, i, j)

    def _select_iid(self, key):
        for iid, k in self.iids.items():
            if k == key:
                parent = self.tv.parent(iid)
                while parent:
                    self.tv.item(parent, open=True)
                    parent = self.tv.parent(parent)
                self.tv.selection_set(iid)
                self.tv.see(iid)
                return

    def selected(self):
        sel = self.tv.selection()
        if not sel:
            return
        self.sel = self.iids.get(sel[0])
        self.draw()
        self.show_edit()

    # ------------------------------------------------------------ mapa
    def mapdata(self, z):
        if z not in self.map_cache:
            from .gatemap import load_map
            import base64
            wld, png, _src = load_map(self.sah, z) if self.sah is not None else (None, None, None)
            img = tk.PhotoImage(master=self.w, data=base64.b64encode(png).decode("ascii")) if png else None
            self.map_cache[z] = (wld, img, wld.extent() if wld is not None else 0)
        return self.map_cache[z]

    def draw(self):
        cv = self.cv
        cv.delete("all")
        if not self.sel:
            return
        z, si, sj = self.sel
        if z == "P":
            if si is not None:
                p = self.portals[si]
                z = p["map"]
                wld, img, size = self.mapdata(z)
                if img is not None:
                    cv.create_image(0, 0, image=img, anchor="nw")
                    for o in self.data_.get(z, []):
                        S = self.BOX / size
                        x, y = o["pos"][0] * S, (size - o["pos"][2]) * S
                        cv.create_polygon(x, y - 8, x + 8, y, x, y + 8, x - 8, y, fill="#c09010", outline="#000")
                        cv.create_text(x + 10, y - 8, text=o["name"], fill="#fff", anchor="w", font=("Segoe UI", 7))
            return
        wld, img, size = self.mapdata(z)
        if img is None or not size:
            cv.create_text(self.BOX / 2, self.BOX / 2, text=tr("pp_no_map", z), fill="#ddd")
            return
        cv.create_image(0, 0, image=img, anchor="nw")
        S = self.BOX / size
        for i, o in enumerate(self.data_[z]):
            x, y = o["pos"][0] * S, (size - o["pos"][2]) * S
            on = si == i and sj is None
            cv.create_polygon(x, y - 8, x + 8, y, x, y + 8, x - 8, y, fill="#ffd700" if on else "#c09010",
                              outline="#fff" if on else "#000", width=2 if on else 1)
            cv.create_text(x + 10, y - 8, text=o["name"].split("_")[-1], fill="#fff", anchor="w",
                           font=("Segoe UI", 7))
            for j, g in enumerate(o["guards"]):
                gx, gy = g["pos"][0] * S, (size - g["pos"][2]) * S
                r = max(3, g["pos"][3] * S)
                on = si == i and sj == j
                cv.create_oval(gx - r, gy - r, gx + r, gy + r, outline="#ff4040" if on else "#e08080",
                               width=3 if on else 1)

    def click(self, e):
        if not self.sel or self.sel[1] is None or self.sel[0] == "P":
            return
        z, i, j = self.sel
        wld, img, size = self.mapdata(z)
        if not size:
            return
        x, zz = e.x / self.BOX * size, size - e.y / self.BOX * size
        h = wld.height_at(x, zz) if wld is not None and wld.field else None
        o = self.data_[z][i]
        item = o if j is None else o["guards"][j]
        item["pos"][0], item["pos"][2] = round(x, 2), round(zz, 2)
        if h is not None:
            item["pos"][1] = round(h + 0.5, 2)
        self._write(z, i, j)
        self.pos_lbl.config(text="X %.2f  Y %.2f  Z %.2f" % tuple(item["pos"][:3]))
        self.draw()

    # ------------------------------------------------------------ editar
    def show_edit(self):
        for c in self.edit.winfo_children():
            c.destroy()
        z, i, j = self.sel
        if i is None:
            return
        if z == "P":
            return self._portal_edit(i)
        o = self.data_[z][i]
        item = o if j is None else o["guards"][j]
        self.pos_lbl.config(text="X %.2f  Y %.2f  Z %.2f" % tuple(item["pos"][:3]) + "   " + tr("ob_click"))
        f = self.edit
        if j is None:
            self.ev = []
            for k, lab in enumerate((tr("ob_c_0"), tr("ob_c_1"), tr("ob_c_2"))):
                tk.Label(f, text=lab).grid(row=k, column=0, sticky="e")
                v = tk.StringVar(value=str(o["mobs"][k]))
                tk.Entry(f, textvariable=v, width=7, justify="right").grid(row=k, column=1, sticky="w", padx=4)
                nm = tk.Label(f, text=self.refs.mob_label(o["mobs"][k]) if o["mobs"][k] else "-", anchor="w",
                              width=30)
                nm.grid(row=k, column=2, sticky="w")
                v.trace_add("write", lambda *_a, k=k, v=v, nm=nm: self._mob_changed(k, v, nm))
                self.ev.append(v)
            tk.Label(f, text=tr("ob_country")).grid(row=3, column=0, sticky="e")
            cb = ttk.Combobox(f, state="readonly", width=12, values=[tr("ob_c_%d" % k) for k in range(3)])
            cb.current(o["country"] if 0 <= o["country"] < 3 else 0)
            cb.grid(row=3, column=1, columnspan=2, sticky="w", padx=4)
            cb.bind("<<ComboboxSelected>>", lambda _e: self._country(cb.current()))
            tk.Button(f, text=tr("ob_add_guard"), command=self.add_guard).grid(row=4, column=0, columnspan=3,
                                                                               sticky="w", pady=(6, 0))
        else:
            g = item
            tk.Label(f, text=tr("ob_guard_ids")).grid(row=0, column=0, sticky="e")
            v = tk.StringVar(value=", ".join(str(x) for x in g["ids"]))
            tk.Entry(f, textvariable=v, width=24).grid(row=0, column=1, sticky="w", padx=4)
            nm = tk.Label(f, text="", anchor="w", justify="left", wraplength=480)
            nm.grid(row=1, column=0, columnspan=4, sticky="w")
            tk.Label(f, text=tr("ob_radius")).grid(row=2, column=0, sticky="e")
            rv = tk.StringVar(value=_num(g["pos"][3]))
            tk.Entry(f, textvariable=rv, width=6, justify="right").grid(row=2, column=1, sticky="w", padx=4)
            tk.Label(f, text=tr("ob_count")).grid(row=3, column=0, sticky="e")
            cv = tk.StringVar(value=str(g["count"]))
            tk.Entry(f, textvariable=cv, width=6, justify="right").grid(row=3, column=1, sticky="w", padx=4)

            def upd(*_a):
                try:
                    ids = _ints(v.get())
                    g["ids"] = ids
                    g["pos"][3] = float(rv.get().replace(",", "."))
                    g["count"] = int(cv.get())
                except ValueError:
                    return
                nm.config(text=" / ".join(self.mob(x) for x in ids))
                self._write(z, i, j)
            for var in (v, rv, cv):
                var.trace_add("write", upd)
            nm.config(text=" / ".join(self.mob(x) for x in g["ids"]))
            tk.Button(f, text=tr("ob_del_guard"), command=self.del_guard).grid(row=4, column=0, columnspan=2,
                                                                               sticky="w", pady=(6, 0))

    def _portal_edit(self, k):
        p = self.portals[k]
        f = self.edit
        self.pos_lbl.config(text=tr("ob_portal_hint"))
        tk.Label(f, text=tr("ob_portal_map")).grid(row=0, column=0, sticky="e")
        maps = sorted(set(self.data_) | {p["map"]})
        cb = ttk.Combobox(f, width=30, state="readonly", values=[mapnames.label(self.sah, m, self.known)
                                                                 for m in maps])
        cb.current(maps.index(p["map"]))
        cb.grid(row=0, column=1, columnspan=2, sticky="w", padx=4)
        tk.Label(f, text=tr("ob_portal_id")).grid(row=1, column=0, sticky="e")
        pv = tk.StringVar(value=str(p["pid"]))
        tk.Entry(f, textvariable=pv, width=8).grid(row=1, column=1, sticky="w", padx=4)

        def head(*_a):
            try:
                p["map"], p["pid"] = maps[cb.current()], int(pv.get())
            except (ValueError, IndexError):
                return
            m = PORTAL.match(self.lines[p["line"]].split("//", 1)[0])
            rest = self.lines[p["line"]][len(self.lines[p["line"]].split("//", 1)[0]):]
            self.lines[p["line"]] = "%s[Portal_%s, (%d, %d) ]%s" % (m.group(1) if m else "", p["num"], p["map"],
                                                                   p["pid"], rest)
            self.mark()
        cb.bind("<<ComboboxSelected>>", head)
        pv.trace_add("write", head)
        for r, sd in enumerate(p["sides"], 2):
            tk.Label(f, text=tr("ob_c_1") if sd["side"].lower() == "light" else tr("ob_c_2")).grid(
                row=r * 2, column=0, sticky="e")
            v = tk.StringVar(value=sd["value"])
            tk.Entry(f, textvariable=v, width=44).grid(row=r * 2, column=1, columnspan=3, sticky="w", padx=4)
            names = tk.Label(f, text="", fg="#555", anchor="w", justify="left", wraplength=480)
            names.grid(row=r * 2 + 1, column=1, columnspan=3, sticky="w", padx=4)

            def upd(*_a, sd=sd, v=v, names=names):
                pairs = re.findall(r"\(\s*(\d+)\s*,\s*(Obelisk_\d+)\s*\)", v.get(), re.I)
                names.config(text="  ·  ".join("%s %s" % (mapnames.label(self.sah, int(a), self.known), b)
                                                for a, b in pairs) or "?")
                if v.get().strip() != sd["value"]:
                    sd["value"] = v.get().strip()
                    m = SIDE.match(self.lines[sd["line"]].split("//", 1)[0])
                    rest = self.lines[sd["line"]][len(self.lines[sd["line"]].split("//", 1)[0]):]
                    self.lines[sd["line"]] = "%s[%s] = %s%s" % (m.group(1) if m else "", sd["side"], sd["value"],
                                                               rest)
                    self.mark()
            v.trace_add("write", upd)
            upd()

    def _mob_changed(self, k, v, nm):
        z, i, _j = self.sel
        try:
            m = int(v.get())
        except ValueError:
            return
        self.data_[z][i]["mobs"][k] = m
        nm.config(text=self.refs.mob_label(m) if m else "-")
        self._write(z, i, None)

    def _country(self, c):
        z, i, _j = self.sel
        self.data_[z][i]["country"] = c
        self._write(z, i, None)

    def _write(self, z, i, j):
        o = self.data_[z][i]
        if j is None:
            self.lines[o["line"]] = obelisk_line(self.lines[o["line"]], o)
        else:
            g = o["guards"][j]
            self.lines[g["line"]] = guard_line(self.lines[g["line"]], g)
        self.mark()

    def add_guard(self):
        z, i, _j = self.sel
        o = self.data_[z][i]
        after = o["guards"][-1]["line"] if o["guards"] else o["line"]
        tpl = self.lines[o["guards"][-1]["line"]] if o["guards"] else None
        g = {"pos": list(o["pos"][:3]) + [1.0], "ids": list(o["mobs"]), "count": 1}
        self.lines.insert(after + 1, guard_line(tpl, g))
        self._reparse((z, i, len(o["guards"])))

    def del_guard(self):
        z, i, j = self.sel
        g = self.data_[z][i]["guards"][j]
        del self.lines[g["line"]]
        self._reparse((z, i, None))

    def _reparse(self, sel):
        self.data_ = parse_obelisks(self.lines)
        self.mark()
        self.fill()
        self.sel = sel
        self._select_iid(sel)
        self.draw()
        self.show_edit()

    def data(self):
        text = self.eol.join(self.lines)
        if text == self.text:
            return self.raw
        out = text.encode(self.enc, "replace")
        return (b"\xef\xbb\xbf" + out) if self.bom else out

    def save(self):
        ok = _Base.save(self)
        if ok:
            self.text = self.eol.join(self.lines)
        return ok


# ------------------------------------------------------------------ GuildHouse.ini
class GuildHouseEditor(_Base):
    """GuildHouse.ini con cada valor explicado; los NPC de cada nivel con su nombre."""
    title_key = "gh_title"
    NPC_KEYS = {"gatekeeper": 2, "shopweapon": 1, "shopdefen": 1, "shopgeneral": 1}

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "980x720")
        tk.Label(self.w, text=tr("gh_hint"), fg="#555", anchor="w", justify="left", wraplength=940).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        outer = tk.Frame(self.w)
        outer.pack(fill="both", expand=True, padx=10)
        cv = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        body = tk.Frame(cv)
        body.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window(0, 0, window=body, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        cv.bind_all("<MouseWheel>", lambda e: cv.winfo_exists() and cv.yview_scroll(-int(e.delta / 120), "units"))
        npcs = self.refs.npcs()
        from .. import i18n
        for sec, _a, _b in self.ini.sections():
            items = self.ini.items(sec)
            if not items:
                continue
            key = "gh_s_" + sec
            lf = tk.LabelFrame(body, text="%s  [%s]" % (tr(key), sec) if i18n.has(key) else "[%s]" % sec,
                               padx=6, pady=4, font=("Segoe UI", 9, "bold"))
            lf.pack(fill="x", pady=4)
            for r, (k, v) in enumerate(items):
                base = k.rstrip("0123456789")
                lvl = k[len(base):]
                if base.lower() in self.NPC_KEYS and lvl:
                    lab = tr("gh_n_" + base, lvl) if i18n.has("gh_n_" + base) else k
                elif i18n.has("gh_" + k):
                    lab = tr("gh_" + k)
                else:
                    lab = k
                tk.Label(lf, text=lab, anchor="e", wraplength=380, justify="right").grid(row=r, column=0,
                                                                                          sticky="e")
                var = tk.StringVar(value=v)
                tk.Entry(lf, textvariable=var, width=34).grid(row=r, column=1, sticky="w", padx=4, pady=1)
                hint = tk.Label(lf, text="", fg="#555", anchor="w")
                hint.grid(row=r, column=2, sticky="w")
                ntype = self.NPC_KEYS.get(base.lower()) if lvl else None

                def ch(*_a, sec=sec, k=k, var=var, hint=hint, ntype=ntype):
                    val = var.get().strip()
                    if ntype:
                        try:
                            hit = npcs.get((ntype, int(val)))
                        except ValueError:
                            hit = None
                        hint.config(text=hit[0] if hit else "?", fg="#555" if hit else "#b01818")
                    if val != (self.ini.get(sec, k, "") or "").strip():
                        self.ini.set(sec, k, val)
                        self.mark()
                var.trace_add("write", ch)
                if ntype:
                    ch()

    def data(self):
        return self.ini.to_bytes()

    def save(self):
        ok = _Base.save(self)
        if ok:
            self.ini = IniFile(self.raw)
        return ok


# ------------------------------------------------------------------ ItemRemake4/5.ini
class RemakeEditor(_Base):
    """ItemRemake: 3 items iguales (ItemID del servidor) -> 1 item nuevo."""
    title_key = "rm_title"

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "1100x460")
        self.rows = []
        for name, _a, _b in self.ini.sections():
            if name.lower().startswith("itemremake_"):
                d = dict((k.lower(), v) for k, v in self.ini.items(name))
                self.rows.append([int((_ints(d.get(k, "0")) or [0])[0]) for k in
                                  ("itemid1", "itemid2", "itemid3", "createtype", "createtypeid")])
        self.orig = [list(r) for r in self.rows]
        tk.Label(self.w, text=tr("rm_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(
            fill="x", padx=10, pady=(8, 4))
        self.bar()
        b2 = tk.Frame(self.w)
        b2.pack(side="bottom", fill="x", padx=10)
        tk.Button(b2, text=tr("rw_add"), command=self.add).pack(side="left")
        self.grid = tk.Frame(self.w)
        self.grid.pack(fill="both", expand=True, padx=10)
        self.draw()

    def draw(self):
        for c in self.grid.winfo_children():
            c.destroy()
        self.vars = []
        for k, r in enumerate(self.rows):
            vs = [tk.StringVar(value=str(x)) for x in r]
            base = k * 4
            tk.Label(self.grid, text="#%d" % (k + 1), font=("Segoe UI", 9, "bold")).grid(row=base, column=0,
                                                                                       sticky="w")
            for j in range(3):
                tk.Label(self.grid, text="%s %d" % (tr("rm_in"), j + 1)).grid(row=base + j, column=1, sticky="e")
                ItemCell(self.grid, self.refs, base + j, 2, id_var=vs[j], on_change=self.mark, name_width=24)
            tk.Label(self.grid, text=tr("rm_out")).grid(row=base + 3, column=1, sticky="e")
            ItemCell(self.grid, self.refs, base + 3, 2, vs[3], vs[4], on_change=self.mark, name_width=24)
            tk.Button(self.grid, text="✕", width=2, command=lambda k=k: self.remove(k)).grid(row=base, column=9,
                                                                                          padx=6)
            self.vars.append(vs)

    def commit(self):
        self.rows = [[int(v.get().strip() or 0) for v in vs] for vs in self.vars]

    def add(self):
        self.commit()
        self.rows.append(list(self.rows[-1]) if self.rows else [0, 0, 0, 0, 0])
        self.draw()
        self.mark()

    def remove(self, k):
        self.commit()
        del self.rows[k]
        self.draw()
        self.mark()

    def data(self):
        try:
            self.commit()
        except ValueError:
            raise ValueError(tr("cs_bad"))
        if self.rows == self.orig:
            return self.raw
        lines = []
        for k, r in enumerate(self.rows, 1):
            lines += ["[ItemRemake_%d]" % k, "ItemID1=%d" % r[0], "ItemID2=%d" % r[1], "ItemID3=%d" % r[2],
                      "CreateType=%d" % r[3], "CreateTypeID=%d" % r[4], ""]
        text = self.ini.eol.join(lines[:-1])
        out = text.encode(self.ini.enc, "replace")
        return (b"\xef\xbb\xbf" + out) if self.ini.bom else out

    def save(self):
        try:
            self.data()
        except ValueError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return False
        ok = _Base.save(self)
        if ok:
            self.orig = [list(r) for r in self.rows]
        return ok


# ------------------------------------------------------------------ MobCreate.ini (ver)
class MobCreateViewer(_Base):
    """MobCreate.ini: cada grupo con sus (GroupID, %) y en que mapas se usa o no, con el nombre de los mapas."""
    title_key = "mc_title"

    def __init__(self, app, path, parent=None):
        _Base.__init__(self, app, path, parent, "900x620")
        tk.Label(self.w, text=tr("mc_hint"), fg="#555", anchor="w", justify="left", wraplength=860).pack(
            fill="x", padx=10, pady=(8, 4))
        b = tk.Frame(self.w)
        b.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        tk.Button(b, text=tr("dlg_close"), width=10, command=self.w.destroy).pack(side="right")
        tk.Button(b, text=tr("si_as_text"), command=self.as_text).pack(side="right", padx=6)
        fr = tk.Frame(self.w)
        fr.pack(fill="both", expand=True, padx=10)
        tv = ttk.Treeview(fr, columns=("info",), show="tree headings")
        tv.heading("#0", text=tr("ob_what"), anchor="w")
        tv.heading("info", text=tr("ob_detail"), anchor="w")
        tv.column("#0", width=220)
        tv.column("info", width=600)
        sb = ttk.Scrollbar(fr, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        known = mapnames.names(self.sah)
        cur = None
        mode = None
        for raw in self.ini.lines:
            line = raw.strip()
            if not line or line.startswith("--") or line.startswith(";"):
                continue
            m = re.match(r"\[MobCreateSet_(\d+)\]", line, re.I)
            if m:
                cur = tv.insert("", "end", text="Set %s" % m.group(1))
                mode = None
                continue
            if cur is None:
                continue
            if re.match(r"\[MobCreateColumn\]", line, re.I):
                mode = "col"
                continue
            m = re.match(r"\[MobCreate(Enable|Diable|Disable)Map\]\s*=\s*\((.*)\)", line, re.I)
            if m:
                ids = _ints(m.group(2))
                tv.insert(cur, "end", text=tr("mc_on") if m.group(1).lower() == "enable" else tr("mc_off"),
                          values=(", ".join(mapnames.label(None, x, known) for x in ids),))
                mode = None
                continue
            m = re.match(r"\((\d+)\s*,\s*(\d+)\)", line)
            if m and mode == "col":
                tv.insert(cur, "end", text=tr("mc_group", m.group(1)), values=(tr("mc_rate", m.group(2)),))


FILES = (("Map.ini", "sf_map"), ("ChaoticSquare.ini", "sf_chaotic"), ("RewardItem.ini", "sf_reward"),
         ("ItemEnchant.ini", "sf_enchant"), ("Obelisk.ini", "sf_obelisk"), ("ObeliskWar.ini", "sf_obeliskwar"),
         ("GuildHouse.ini", "sf_guild"), ("ItemRemake4.ini", "sf_remake"), ("ItemRemake5.ini", "sf_remake"),
         ("MobCreate.ini", "sf_mobcreate"))


def files_dialog(app):
    """Lista de los .ini del servidor que tienen editor propio."""
    from .tools import _server_file
    w = tk.Toplevel(app.root)
    w.title(tr("sf_title"))
    w.geometry("760x320")
    tk.Label(w, text=tr("sx_hint"), fg="#555", anchor="w", justify="left", wraplength=720).pack(fill="x", padx=10,
                                                                                              pady=(8, 4))
    tv = ttk.Treeview(w, columns=("f", "d"), show="headings", height=8)
    tv.heading("f", text=tr("wl_file"), anchor="w")
    tv.heading("d", text=tr("sf_what"), anchor="w")
    tv.column("f", width=170, stretch=False)
    tv.column("d", width=540)
    tv.pack(fill="both", expand=True, padx=10)
    paths = {}
    for name, key in FILES:
        p = _server_file(name)
        iid = tv.insert("", "end", values=(name, tr(key) if p else tr("sf_missing")))
        paths[iid] = p

    def go(_e=None):
        sel = tv.selection()
        if sel and paths.get(sel[0]):
            open_special(app, paths[sel[0]])
    tv.bind("<Double-1>", go)
    tv.bind("<Return>", go)
    b = tk.Frame(w)
    b.pack(fill="x", padx=10, pady=8)
    tk.Button(b, text=tr("sf_open"), command=go).pack(side="left")
    tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right")
    return w
