# -*- coding: utf-8 -*-
"""Destinos de un teletransportador (pestana Gate-Keepers de NpcQuest.SData) sobre el minimapa.

Se elige un destino, se ve el minimapa de su mapa (interface\\minimap\\N.tga; si no hay, el relieve del .wld) con
todos los destinos de ese mapa marcados, y un clic pone X / Z ahi; la altura (Y) se toma del terreno del .wld.
Avisa si un destino cae fuera del mapa, bajo tierra o muy en el aire, o si el mapa no existe en el cliente."""
import base64
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.schema import show

BOX = 512
ABOVE = 0.5          # se lo pone apenas sobre el piso


def map_ids(sah):
    f = sah.folder_by_parts((b"", b"world")) if sah is not None else None
    out = []
    for e in (f.files if f is not None else []):
        n = e.name.decode("latin-1")
        if n.lower().endswith(".wld") and n[:-4].isdigit():
            out.append(int(n[:-4]))
    return sorted(out)


def load_map(sah, map_id):
    """(Wld o None, png del minimapa o del relieve o None, de_donde)"""
    from ..imaging import image_preview, read_entry
    from ..wld import Wld
    from .tools import _entry_of
    wld = None
    e = _entry_of(sah, "world\\%d.wld" % map_id)
    if e is not None:
        try:
            wld = Wld(read_entry(sah, e, 1 << 30))
        except Exception:  # noqa
            wld = None
    e = _entry_of(sah, "interface\\minimap\\%d.tga" % map_id)
    if e is not None:
        try:
            png, _info = image_preview("%d.tga" % map_id, read_entry(sah, e, 1 << 28), box=BOX)
            return wld, png, "minimap"
        except Exception:  # noqa
            pass
    if wld is not None and wld.field and wld.grid:
        return wld, relief_png(wld), "relief"
    return wld, None, None


def relief_png(wld):
    import numpy as np
    from ..imaging import rgba_to_png
    n = wld.grid
    h = np.frombuffer(wld.heights, "<u2").reshape(n, n).astype(np.float32)[::-1]   # fila 0 = Z alto
    lo, hi = float(h.min()), float(h.max())
    g = ((h - lo) / max(hi - lo, 1.0) * 200 + 30).astype(np.uint8)
    rgba = np.dstack([g, g, g, np.full_like(g, 255)])
    return rgba_to_png(n, n, rgba.tobytes(), BOX, True)


def check_target(wld, t, exists=True):
    """Aviso (clave, args) o None."""
    if not exists:
        return ("gt_w_nomap", t["MapId"])
    if wld is None:
        return None
    size = wld.extent()
    if not (0 <= t["X"] <= size and 0 <= t["Z"] <= size):
        return ("gt_w_out", int(size))
    h = wld.height_at(t["X"], t["Z"]) if wld.field else None
    if h is None:
        return ("gt_w_dungeon",) if not wld.field else None
    if t["Y"] < h - 1.5:
        return ("gt_w_under", round(h, 1))
    if t["Y"] > h + 15:
        return ("gt_w_air", round(h, 1))
    return None


class GateMap:
    def __init__(self, editor, row, on_ok):
        self.ed, self.row, self.on_ok = editor, row, on_ok
        self.sah = editor.sah
        if self.sah is None:
            messagebox.showinfo(tr("gt_title"), tr("gt_no_sah"), parent=editor.w)
            return
        self.ids = map_ids(self.sah)
        self.targets = [dict(MapId=t["MapId"], X=float(t["X"]), Y=float(t["Y"]), Z=float(t["Z"]),
                             Name=show(t["TargetName"]), Cost=int(t.get("Cost", 0))) for t in row["Targets"]]
        self.cache = {}
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("gt_title"), show(row.get("Name", ""))))
        w.transient(editor.w)
        w.geometry("1020x640")
        left = tk.Frame(w)
        left.pack(side="left", fill="y", padx=10, pady=10)
        self.lst = ttk.Treeview(left, columns=("m", "n", "c"), show="headings", height=8, selectmode="browse")
        for k, lab, wd in (("m", tr("we_map"), 50), ("n", tr("gt_name"), 200), ("c", tr("gt_cost"), 70)):
            self.lst.heading(k, text=lab, anchor="w")
            self.lst.column(k, width=wd, anchor="w")
        self.lst.pack(fill="x")
        self.lst.bind("<<TreeviewSelect>>", lambda _e: self.pick())
        f = tk.LabelFrame(left, text=tr("gt_target"))
        f.pack(fill="x", pady=8)
        self.v = {}
        for r, (k, lab) in enumerate((("MapId", tr("we_map")), ("Name", tr("gt_name")), ("X", "X"), ("Y", "Y"),
                                      ("Z", "Z"), ("Cost", tr("gt_cost")))):
            tk.Label(f, text=lab).grid(row=r, column=0, sticky="e", padx=4, pady=1)
            if k == "MapId":
                from .. import mapnames
                self.mnames = mapnames.names(self.sah)
                cb = ttk.Combobox(f, width=24, values=[mapnames.label(self.sah, i, self.mnames) for i in self.ids])
                cb.grid(row=r, column=1, sticky="w")
                cb.bind("<<ComboboxSelected>>", lambda _e: self.field_changed())
                cb.bind("<Return>", lambda _e: self.field_changed())
                self.v[k] = cb
            else:
                var = tk.StringVar()
                ent = tk.Entry(f, textvariable=var, width=28 if k == "Name" else 12)
                ent.grid(row=r, column=1, sticky="w")
                ent.bind("<Return>", lambda _e: self.field_changed())
                ent.bind("<FocusOut>", lambda _e: self.field_changed())
                self.v[k] = var
        tk.Button(f, text=tr("gt_ground"), command=self.to_ground).grid(row=6, column=0, columnspan=2, pady=4)
        self.warn = tk.Label(left, text="", fg="#b01818", justify="left", wraplength=320, anchor="w")
        self.warn.pack(fill="x")
        tk.Label(left, text=tr("gt_hint"), fg="#666", justify="left", wraplength=320, anchor="w").pack(fill="x",
                                                                                                   pady=6)
        bot = tk.Frame(left)
        bot.pack(side="bottom", fill="x")
        tk.Button(bot, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="right")
        tk.Button(bot, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
        right = tk.Frame(w)
        right.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)
        self.src = tk.Label(right, text="", anchor="w", fg="#555")
        self.src.pack(fill="x")
        self.cv = tk.Canvas(right, width=BOX, height=BOX, bg="#202020", highlightthickness=0, cursor="crosshair")
        self.cv.pack(anchor="nw")
        self.cv.bind("<Button-1>", self.click)
        self.pos = tk.Label(right, text="", anchor="w", fg="#555")
        self.pos.pack(fill="x")
        self.cv.bind("<Motion>", self.motion)
        self.cur = None
        self.fill_list()
        if self.targets:
            self.lst.selection_set("0")

    # --- datos
    def mapdata(self, mid):
        if mid not in self.cache:
            self.cache[mid] = load_map(self.sah, mid)
        return self.cache[mid]

    def fill_list(self):
        sel = self.lst.selection()
        self.lst.delete(*self.lst.get_children())
        for i, t in enumerate(self.targets):
            wld, _png, _src = self.mapdata(t["MapId"])
            bad = check_target(wld, t, t["MapId"] in self.ids)
            self.lst.insert("", "end", iid=str(i), values=(t["MapId"], ("⚠ " if bad else "") + t["Name"], t["Cost"]))
        if sel and self.lst.exists(sel[0]):
            self.lst.selection_set(sel[0])

    def pick(self):
        sel = self.lst.selection()
        if not sel:
            return
        self.cur = int(sel[0])
        t = self.targets[self.cur]
        from .. import mapnames
        self.v["MapId"].set(mapnames.label(self.sah, t["MapId"], self.mnames))
        for k in ("Name", "X", "Y", "Z", "Cost"):
            self.v[k].set(("%.2f" % t[k]) if k in ("X", "Y", "Z") else str(t[k]))
        self.draw()

    def field_changed(self):
        if self.cur is None:
            return
        t = self.targets[self.cur]
        try:
            t["MapId"] = int(self.v["MapId"].get().split("·")[0].strip())
            t["X"], t["Y"], t["Z"] = (float(self.v[k].get().replace(",", ".")) for k in ("X", "Y", "Z"))
            t["Cost"] = int(self.v["Cost"].get() or 0)
        except ValueError:
            return
        t["Name"] = self.v["Name"].get()
        self.fill_list()
        self.draw()

    # --- mapa
    def draw(self):
        cv = self.cv
        cv.delete("all")
        if self.cur is None:
            return
        t = self.targets[self.cur]
        wld, png, src = self.mapdata(t["MapId"])
        self.img = None
        if png:
            self.img = tk.PhotoImage(data=base64.b64encode(png))
            cv.create_image(0, 0, image=self.img, anchor="nw")
        self.src.config(text=tr("gt_src_" + (src or "none"), t["MapId"]))
        size = self.size(wld)
        for i, o in enumerate(self.targets):
            if o["MapId"] != t["MapId"] or not size:
                continue
            x, y = o["X"] / size * BOX, (1 - o["Z"] / size) * BOX
            col = "#ffdd33" if i == self.cur else "#ff7a33"
            cv.create_oval(x - 6, y - 6, x + 6, y + 6, outline="black", fill=col, width=2)
            cv.create_text(x + 9, y, text=o["Name"][:20], anchor="w", fill="white", font=("Segoe UI", 8, "bold"))
        bad = check_target(wld, t, t["MapId"] in self.ids)
        self.warn.config(text=("⚠ " + tr(bad[0], *bad[1:])) if bad else "")

    @staticmethod
    def size(wld):
        return wld.extent() if wld is not None else 0

    def motion(self, e):
        if self.cur is None:
            return
        wld = self.mapdata(self.targets[self.cur]["MapId"])[0]
        size = self.size(wld)
        if size:
            x, z = e.x / BOX * size, (1 - e.y / BOX) * size
            h = wld.height_at(x, z) if wld.field else None
            self.pos.config(text="X %.1f  Z %.1f%s" % (x, z, ("  ·  %s %.1f" % (tr("gt_ground_h"), h)) if h is not None
                                                        else ""))

    def click(self, e):
        if self.cur is None:
            return
        t = self.targets[self.cur]
        wld = self.mapdata(t["MapId"])[0]
        size = self.size(wld)
        if not size:
            return
        t["X"], t["Z"] = round(e.x / BOX * size, 2), round((1 - e.y / BOX) * size, 2)
        h = wld.height_at(t["X"], t["Z"]) if wld.field else None
        if h is not None:
            t["Y"] = round(h + ABOVE, 2)
        self.pick_refresh()

    def to_ground(self):
        if self.cur is None:
            return
        self.field_changed()
        t = self.targets[self.cur]
        wld = self.mapdata(t["MapId"])[0]
        h = wld.height_at(t["X"], t["Z"]) if wld is not None and wld.field else None
        if h is None:
            messagebox.showinfo(tr("gt_title"), tr("gt_w_dungeon"), parent=self.w)
            return
        t["Y"] = round(h + ABOVE, 2)
        self.pick_refresh()

    def pick_refresh(self):
        i = self.cur
        self.fill_list()
        self.lst.selection_set(str(i))
        self.pick()

    def ok(self):
        self.field_changed()
        bad = [(t, check_target(self.mapdata(t["MapId"])[0], t, t["MapId"] in self.ids)) for t in self.targets]
        bad = [(t, b) for t, b in bad if b]
        if bad and not messagebox.askyesno(tr("gt_title"), tr("gt_warn_q", "\n".join(
                "• %s: %s" % (t["Name"], tr(b[0], *b[1:])) for t, b in bad)), parent=self.w):
            return
        for src, t in zip(self.targets, self.row["Targets"]):
            t["MapId"], t["X"], t["Y"], t["Z"], t["Cost"] = src["MapId"], src["X"], src["Y"], src["Z"], src["Cost"]
            if show(t["TargetName"]) != src["Name"]:
                t["TargetName"].set(src["Name"])
        self.w.destroy()
        self.on_ok(self.row)


def pick_point(parent, sah, map_id, pos, on_pick, title=""):
    """Ventanita con el minimapa (o el relieve) del mapa y el punto marcado; clic = poner X / Z ahi (Y del piso).
    pos = (x, y, z). on_pick((x, y, z)) al aceptar. None (y avisa) si el cliente no tiene ese mapa."""
    from .. import mapnames
    wld, png, _src = load_map(sah, map_id) if sah is not None else (None, None, None)
    size = wld.extent() if wld is not None else 0
    if png is None or not size:
        messagebox.showinfo(title or tr("gt_title"), tr("pp_no_map", map_id), parent=parent)
        return None
    d = tk.Toplevel(parent)
    d.title("%s — %s" % (title or tr("gt_title"), mapnames.label(sah, map_id)))
    d.transient(parent)
    d.resizable(False, False)
    img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
    cv = tk.Canvas(d, width=BOX, height=BOX, highlightthickness=0, cursor="crosshair")
    cv.pack(padx=8, pady=8)
    cv.create_image(0, 0, image=img, anchor="nw")
    cv.img = img
    cur = list(pos)
    info = tk.Label(d, text="", anchor="w")
    info.pack(fill="x", padx=8)

    def draw():
        cv.delete("pt")
        x, y = cur[0] / size * BOX, (1 - cur[2] / size) * BOX
        cv.create_oval(x - 7, y - 7, x + 7, y + 7, outline="#ff3030", width=3, tags="pt")
        cv.create_line(x - 12, y, x + 12, y, fill="#ffffff", tags="pt")
        cv.create_line(x, y - 12, x, y + 12, fill="#ffffff", tags="pt")
        info.config(text="X %.2f   Y %.2f   Z %.2f" % tuple(cur))

    def click(e):
        cur[0], cur[2] = round(e.x / BOX * size, 2), round((1 - e.y / BOX) * size, 2)
        h = wld.height_at(cur[0], cur[2]) if wld.field else None
        if h is not None:
            cur[1] = round(h + ABOVE, 2)
        draw()
    cv.bind("<Button-1>", click)
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=8, pady=8)
    tk.Label(bar, text=tr("pp_hint"), fg="#555").pack(side="left")
    tk.Button(bar, text="OK", width=10, command=lambda: (d.destroy(), on_pick(tuple(cur)))).pack(side="right")
    tk.Button(bar, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="right", padx=6)
    d.bind("<Escape>", lambda _e: d.destroy())
    draw()
    return d


def load_wld(sah, map_id):
    """Solo el .wld del mapa (sin minimapa), o None."""
    from ..imaging import read_entry
    from ..wld import Wld
    from .tools import _entry_of
    e = _entry_of(sah, "world\\%d.wld" % map_id) if sah is not None else None
    if e is None:
        return None
    try:
        return Wld(read_entry(sah, e, 1 << 30))
    except Exception:  # noqa
        return None
