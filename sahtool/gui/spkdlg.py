# -*- coding: utf-8 -*-
"""Ventana "data.spk": convertir el .spk del cliente Fawkes a data.sah + data.saf, o extraerlo a una carpeta.

Elige: el .sah de salida (o la carpeta), las listas de nombres (la incluida + las que agregues), el game12.exe
(rutas que trae adentro), buscar referencias dentro de los archivos, completar numeros, y un CSV de notas para
los que quedan sin nombre. El trabajo lo hace la ventana principal (barra de progreso) con on_run(modo, opciones).
"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

from ..i18n import tr
from ..spk import find_exe, BUNDLED_NAMES


class SpkDialog:
    def __init__(self, root, spk_path, spk, on_run):
        self.spk_path, self.on_run = spk_path, on_run
        w = self.w = tk.Toplevel(root)
        w.title(tr("spk_title", os.path.basename(spk_path)))
        w.transient(root)
        w.resizable(True, False)
        pad = dict(padx=10, pady=3)
        tk.Label(w, text=tr("spk_info", os.path.basename(spk_path), len(spk.files),
                            _h(spk.size), _h(spk.total())), font=("MS Sans Serif", 9, "bold"),
                 anchor="w").pack(fill="x", padx=10, pady=(10, 2))
        tk.Label(w, text=tr("spk_hint"), fg="#555", justify="left", wraplength=640, anchor="w").pack(fill="x", **pad)

        d = os.path.dirname(os.path.abspath(spk_path))
        self.out = tk.StringVar(value=os.path.join(d, "data_spk", "data.sah"))
        self._row(tr("spk_out"), self.out, self.pick_out)

        nf = tk.LabelFrame(w, text=tr("spk_names_lbl"), padx=8, pady=4)
        nf.pack(fill="x", padx=10, pady=4)
        self.bundled = tk.BooleanVar(value=os.path.isfile(BUNDLED_NAMES))
        cb = tk.Checkbutton(nf, text=tr("spk_bundled"), variable=self.bundled, anchor="w")
        cb.pack(fill="x")
        if not os.path.isfile(BUNDLED_NAMES):
            cb.config(state="disabled")
        r = tk.Frame(nf)
        r.pack(fill="x", pady=2)
        self.lst = tk.Listbox(r, height=3)
        self.lst.pack(side="left", fill="x", expand=True)
        bb = tk.Frame(r)
        bb.pack(side="left", padx=4)
        tk.Button(bb, text=tr("spk_names_add"), command=self.add_names).pack(fill="x")
        tk.Button(bb, text=tr("cv_clear"), command=lambda: self.lst.delete(0, "end")).pack(fill="x", pady=2)
        self.exe = tk.StringVar(value=find_exe(spk_path) or "")
        self._row(tr("spk_exe"), self.exe, self.pick_exe, parent=nf)
        self.refs = tk.BooleanVar(value=True)
        self.numbers = tk.BooleanVar(value=False)
        tk.Checkbutton(nf, text=tr("spk_refs"), variable=self.refs, anchor="w").pack(fill="x")
        tk.Checkbutton(nf, text=tr("spk_numbers"), variable=self.numbers, anchor="w").pack(fill="x")
        self.notes = tk.StringVar(value="")
        self._row(tr("spk_notes"), self.notes, self.pick_notes)

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=(6, 10))
        tk.Button(bar, text=tr("spk_convert"), command=self.convert,
                  font=("MS Sans Serif", 9, "bold")).pack(side="left")
        tk.Button(bar, text=tr("spk_unpack_btn"), command=self.unpack).pack(side="left", padx=6)
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        w.geometry("680x0")
        w.update_idletasks()
        w.geometry("")

    def _row(self, label, var, cmd, parent=None):
        r = tk.Frame(parent or self.w)
        r.pack(fill="x", padx=0 if parent else 10, pady=3)
        tk.Label(r, text=label, width=18, anchor="w").pack(side="left")
        tk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True, padx=4)
        tk.Button(r, text="...", command=cmd).pack(side="left")

    def pick_out(self):
        v = filedialog.asksaveasfilename(parent=self.w, title=tr("spk_out"), defaultextension=".sah",
                                         initialfile="data.sah", filetypes=[("Shaiya SAH", "*.sah")],
                                         initialdir=os.path.dirname(self.out.get()) or None)
        if v:
            self.out.set(v)

    def add_names(self):
        for v in filedialog.askopenfilenames(parent=self.w, title=tr("spk_names_add"),
                                             filetypes=[("names", "*.txt *.lst *.gz"), (tr("ft_all"), "*.*")]):
            if v not in self.lst.get(0, "end"):
                self.lst.insert("end", v)

    def pick_exe(self):
        v = filedialog.askopenfilename(parent=self.w, title=tr("spk_exe"), filetypes=[("exe", "*.exe")],
                                       initialdir=os.path.dirname(os.path.abspath(self.spk_path)))
        if v:
            self.exe.set(v)

    def pick_notes(self):
        v = filedialog.askopenfilename(parent=self.w, title=tr("spk_notes"), filetypes=[("CSV", "*.csv")])
        if v:
            self.notes.set(v)

    def opts(self):
        exe = self.exe.get().strip()
        if exe and not os.path.isfile(exe):
            messagebox.showwarning(self.w.title(), tr("spk_noexe", exe), parent=self.w)
            return None
        return dict(names_files=list(self.lst.get(0, "end")), exe=exe or None, refs=self.refs.get(),
                    numbers=self.numbers.get(), notes=[self.notes.get()] if self.notes.get().strip() else [],
                    bundled=self.bundled.get())

    def convert(self):
        o = self.opts()
        out = self.out.get().strip()
        if o is None or not out:
            return
        if not out.lower().endswith(".sah"):
            out += ".sah"
        if os.path.exists(out) and not messagebox.askyesno(self.w.title(), tr("spk_exists", out), parent=self.w):
            return
        self.w.destroy()
        self.on_run("sah", out, o)

    def unpack(self):
        o = self.opts()
        if o is None:
            return
        d = filedialog.askdirectory(parent=self.w, title=tr("unpack_dir"), mustexist=False,
                                    initialdir=os.path.dirname(os.path.abspath(self.spk_path)))
        if not d:
            return
        self.w.destroy()
        self.on_run("dir", d, o)


def _h(n):
    from ..util import human
    return human(n)
