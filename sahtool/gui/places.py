# -*- coding: utf-8 -*-
"""Lugares con nombre de un mapa del cliente: las areas del .wld (puntos que, al pasar, muestran el nombre de la zona;
y las regiones grandes con su imagen) y sus textos en world\\N.txt (linea "indice<TAB>nombre", UTF-16). Se ven sobre el
minimapa; clic mueve el elegido, se cambia el nombre, se agregan y se borran (los indices del .txt se corren solos).
Se guarda el .wld y el .txt en el data.sah."""
import base64
import re
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames

BOX = 512


def parse_txt(raw):
    """{indice: nombre} de world\\N.txt (UTF-16 con BOM o latin-1)."""
    if raw is None:
        return {}
    t = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("latin-1")
    out = {}
    for line in t.splitlines():
        m = re.match(r"\s*(\d+)(?:\t(.*))?$", line)
        if m:
            out[int(m.group(1))] = m.group(2) or ""
    return out


def ends_with_newline(raw):
    if not raw:
        return True
    t = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("latin-1")
    return t.endswith("\n")


def write_txt(names, trailing=True):
    lines = [("%d\t%s" % (k, v)) if v else "%d" % k for k, v in sorted(names.items())]
    return ("\r\n".join(lines) + ("\r\n" if trailing and lines else "")).encode("utf-16")   # con BOM


class PlacesEditor:
    def __init__(self, app, map_id=None):
        self.app = app
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(tr("plc_title"), tr("gt_no_sah"), parent=app.root)
            return
        from .gatemap import map_ids
        self.known = mapnames.names(self.sah)
        self.ids = sorted(map_ids(self.sah))
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("plc_title"))
        w.geometry("1120x700")
        tk.Label(w, text=tr("plc_hint"), fg="#555", anchor="w", justify="left", wraplength=1080).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("we_map")).pack(side="left")
        self.cb = ttk.Combobox(top, width=40, state="readonly",
                               values=[mapnames.label(None, m, self.known) for m in self.ids])
        self.cb.pack(side="left", padx=4)
        self.cb.bind("<<ComboboxSelected>>", lambda _e: self.load(self.ids[self.cb.current()]))
        self.bar = tk.Frame(w)
        self.bar.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        self.status = tk.Label(self.bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", fill="x", expand=True)
        tk.Button(self.bar, text=tr("mi_save"), width=12, font=("MS Sans Serif", 9, "bold"),
                  command=self.save).pack(side="right")
        tk.Button(self.bar, text=tr("dlg_close"), width=10, command=self.close).pack(side="right", padx=6)
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10, pady=6)
        left = tk.Frame(body)
        left.pack(side="left", fill="both", expand=True)
        self.tv = ttk.Treeview(left, columns=("i", "kind", "name"), show="headings", selectmode="browse")
        for c, lab, wd in (("i", "#", 40), ("kind", tr("plc_kind"), 90), ("name", tr("plc_name"), 330)):
            self.tv.heading(c, text=lab, anchor="w")
            self.tv.column(c, width=wd, stretch=c == "name")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tv.bind("<<TreeviewSelect>>", lambda _e: self.selected())
        right = tk.Frame(body)
        right.pack(side="left", padx=(10, 0), fill="y")
        self.cv = tk.Canvas(right, width=BOX, height=BOX, bg="#222", highlightthickness=0, cursor="crosshair")
        self.cv.pack()
        self.cv.bind("<Button-1>", self.click)
        ed = tk.Frame(right)
        ed.pack(fill="x", pady=(6, 0))
        tk.Label(ed, text=tr("plc_name")).grid(row=0, column=0, sticky="e")
        self.name = tk.StringVar()
        self.name_e = tk.Entry(ed, textvariable=self.name, width=44)
        self.name_e.grid(row=0, column=1, columnspan=3, sticky="w", padx=4)
        self.name.trace_add("write", lambda *_a: self.rename())
        self.add_mode = tk.IntVar(value=0)
        tk.Checkbutton(ed, text=tr("plc_add_click"), variable=self.add_mode).grid(row=1, column=0, columnspan=3,
                                                                                 sticky="w")
        tk.Button(ed, text=tr("plc_del"), command=self.delete).grid(row=1, column=3, sticky="e")
        self.pos = tk.Label(ed, text="", fg="#555", anchor="w")
        self.pos.grid(row=2, column=0, columnspan=4, sticky="w")
        self.map_id = None
        self.dirty = False
        self.sel = None
        start = map_id if map_id in self.ids else (1 if 1 in self.ids else (self.ids[0] if self.ids else None))
        if start is not None:
            self.cb.current(self.ids.index(start))
            self.load(start)

    # ------------------------------------------------------------ cargar
    def load(self, m):
        if self.dirty and not self.ask_save():
            self.cb.current(self.ids.index(self.map_id))
            return
        from .tools import _entry_of
        from ..imaging import read_entry
        from ..wld import Wld
        from .gatemap import load_map
        self.map_id = m
        self.wld_entry = _entry_of(self.sah, "world\\%d.wld" % m)
        self.txt_entry = _entry_of(self.sah, "world\\%d.txt" % m)
        self.wld = Wld(read_entry(self.sah, self.wld_entry, 1 << 30)) if self.wld_entry is not None else None
        raw_txt = read_entry(self.sah, self.txt_entry, 1 << 22) if self.txt_entry is not None else None
        self.names = parse_txt(raw_txt)
        self.trailing = ends_with_newline(raw_txt)
        self.orig = (self.wld.to_bytes() if self.wld is not None else None, dict(self.names))
        _w, png, _src = load_map(self.sah, m)
        self.img = tk.PhotoImage(master=self.w, data=base64.b64encode(png).decode("ascii")) if png else None
        self.size = self.wld.extent() if self.wld is not None else 0
        self.dirty = False
        self.sel = None
        self.fill()
        self.draw()
        self.status.config(text="" if self.wld is not None else tr("plc_no_wld"), fg="#555")

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, a in enumerate(self.wld.areas if self.wld is not None else []):
            kind = tr("plc_k_region") if a["Mode"] == 2 else tr("plc_k_point")
            self.tv.insert("", "end", iid=str(i), values=(i, kind, self.label(i)))
        if self.sel is not None and self.tv.exists(str(self.sel)):
            self.tv.selection_set(str(self.sel))
            self.tv.see(str(self.sel))

    def label(self, i):
        a = self.wld.areas[i]
        if a["Mode"] == 2:
            return self.names.get(i) or "%s (%s)" % (a["Text1"].text, tr("plc_image"))
        return self.names.get(i, "")

    # ------------------------------------------------------------ dibujo
    def to_px(self, x, z):
        return x / self.size * BOX, (self.size - z) / self.size * BOX

    def draw(self):
        cv = self.cv
        cv.delete("all")
        if self.img is not None:
            cv.create_image(0, 0, image=self.img, anchor="nw")
        if not self.size:
            return
        for i, a in enumerate(self.wld.areas):
            b = a["Box"]
            x1, y1 = self.to_px(b[0], b[5])
            x2, y2 = self.to_px(b[3], b[2])
            on = i == self.sel
            if a["Mode"] == 2:
                cv.create_rectangle(x1, y1, x2, y2, outline="#ffd700" if on else "#d0a0ff", width=3 if on else 1)
            else:
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                r = 7 if on else 4
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#ff4040" if on else "#ffb0e0", outline="#000")
                if on or len(self.wld.areas) < 80:
                    cv.create_text(cx + 8, cy, text=self.names.get(i, "")[:22], anchor="w", fill="#fff",
                                   font=("Segoe UI", 7))

    # ------------------------------------------------------------ editar
    def selected(self):
        sel = self.tv.selection()
        if not sel:
            return
        self.sel = int(sel[0])
        self._loading = True
        self.name.set(self.names.get(self.sel, ""))
        self._loading = False
        b = self.wld.areas[self.sel]["Box"]
        self.pos.config(text="X %.1f  Z %.1f" % ((b[0] + b[3]) / 2, (b[2] + b[5]) / 2))
        self.draw()

    def rename(self):
        if getattr(self, "_loading", False) or self.sel is None:
            return
        v = self.name.get()
        if self.names.get(self.sel, "") == v:
            return
        self.names[self.sel] = v
        self.tv.set(str(self.sel), "name", self.label(self.sel))
        self.mark()

    def click(self, e):
        if not self.size:
            return
        x, z = e.x / BOX * self.size, self.size - e.y / BOX * self.size
        h = self.wld.height_at(x, z) if self.wld.field else None
        y = (h or 0.0) + 0.5
        if self.add_mode.get():
            from ..wld import S256
            t1 = S256()
            t1.set(tr("plc_new"))
            self.wld.areas.append({"Box": [x - 0.5, y - 0.5, z - 0.5, x + 0.5, y + 2.0, z + 0.5], "Radius": 0.0,
                                   "Text1": t1, "Text2": S256(), "Mode": 0, "Unknown": 0})
            self.sel = len(self.wld.areas) - 1
            self.names[self.sel] = tr("plc_new")
            self.add_mode.set(0)
            self.fill()
            self.selected()
            self.name_e.focus_set()
            self.name_e.select_range(0, "end")
            self.mark()
            return
        if self.sel is None:
            return
        b = self.wld.areas[self.sel]["Box"]
        dx, dz = x - (b[0] + b[3]) / 2, z - (b[2] + b[5]) / 2
        b[0] += dx
        b[3] += dx
        b[2] += dz
        b[5] += dz
        if self.wld.areas[self.sel]["Mode"] != 2:
            dy = y - b[1]
            b[1] += dy
            b[4] += dy
        self.pos.config(text="X %.1f  Z %.1f" % (x, z))
        self.draw()
        self.mark()

    def delete(self):
        if self.sel is None:
            return
        i = self.sel
        del self.wld.areas[i]
        self.names = {(k if k < i else k - 1): v for k, v in self.names.items() if k != i}
        self.sel = None
        self.fill()
        self.draw()
        self.mark()

    def mark(self):
        self.dirty = True
        self.status.config(text=tr("mi_unsaved"), fg="#a05a00")

    # ------------------------------------------------------------ guardar
    def save(self):
        if self.wld is None:
            return True
        items = []
        data = self.wld.to_bytes()
        if data != self.orig[0]:
            items.append((self.wld_entry, data))
        if self.names != self.orig[1]:
            items.append((self.txt_entry if self.txt_entry is not None else "world/%d.txt" % self.map_id,
                          write_txt(self.names, self.trailing)))
        if not items:
            self.status.config(text=tr("mi_nochange"), fg="#555")
            return True
        from .sdata_editor import save_many_into_sah
        save_many_into_sah(self.app, items, tr("plc_title"))
        self.orig = (data, dict(self.names))
        self.dirty = False
        self.status.config(text=tr("plc_saved"), fg="#1a5e1a")
        return True

    def ask_save(self):
        ans = messagebox.askyesnocancel(tr("plc_title"), tr("mi_save_q"), parent=self.w)
        if ans is None:
            return False
        if ans:
            self.save()
        return True

    def close(self):
        if self.dirty and not self.ask_save():
            return
        self.w.destroy()
