# -*- coding: utf-8 -*-
"""Ventana "Convertir SData": varios archivos a la vez, del disco o del data.sah abierto.

  Descifrar        -> .SData sin cifrar (para otras herramientas)
  Cifrar           -> .SData cifrado SEED (como los del cliente)
  SData -> CSV     -> un CSV por tabla
  CSV -> SData     -> arma el SData con el original + sus CSV (misma carpeta de los CSV)
  SData -> SQL     -> script para PS_GameDefs (Item, Skill, NpcSkill, Cash)
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata import convert
from ..sdata.formats import SDataDoc
from .tkqueue import ensure, post

PLAIN_IN_CLIENT = ("guildhouse.sdata", "killstatus.sdata", "priesttalk.sdata")   # el cliente los usa sin cifrar
ACTIONS = (("decrypt", "cv_decrypt"), ("encrypt", "cv_encrypt"), ("csv", "cv_to_csv"),
           ("fromcsv", "cv_from_csv"), ("sql", "cv_to_sql"))


class ConvertDialog:
    """sah = Sah abierto (o None); on_put(lista de (entry, bytes)) mete resultados en el data.sah."""

    def __init__(self, root, sah=None, on_put=None, start_dir=None):
        self.sah, self.on_put = sah, on_put
        self.items = []                  # (etiqueta, funcion que devuelve bytes, entry del sah o None)
        w = self.w = tk.Toplevel(root)
        w.title(tr("cv_title"))
        w.geometry("820x560")
        w.transient(root)
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=(10, 4))
        tk.Button(top, text=tr("cv_add_disk"), command=self.add_disk).pack(side="left")
        b = tk.Button(top, text=tr("cv_add_sah"), command=self.add_sah)
        b.pack(side="left", padx=6)
        if sah is None:
            b.config(state="disabled")
        tk.Button(top, text=tr("cv_clear"), command=self.clear).pack(side="left")
        self.lst = tk.Listbox(w, height=8, selectmode="extended", font=("Courier New", 9))
        self.lst.pack(fill="x", padx=10)
        opt = tk.LabelFrame(w, text=tr("cv_action"), padx=8, pady=4)
        opt.pack(fill="x", padx=10, pady=6)
        self.action = tk.StringVar(value="csv")
        for i, (val, key) in enumerate(ACTIONS):
            tk.Radiobutton(opt, text=tr(key), variable=self.action, value=val).grid(row=0, column=i, sticky="w", padx=4)
        row = tk.Frame(opt)
        row.grid(row=1, column=0, columnspan=5, sticky="we", pady=(6, 0))
        tk.Label(row, text=tr("cv_out")).pack(side="left")
        self.out = tk.StringVar(value=start_dir or "")
        tk.Entry(row, textvariable=self.out, width=60).pack(side="left", padx=4)
        tk.Button(row, text="...", command=self.pick_out).pack(side="left")
        row2 = tk.Frame(opt)
        row2.grid(row=2, column=0, columnspan=5, sticky="we", pady=(4, 0))
        tk.Label(row2, text=tr("sd_encoding")).pack(side="left")
        self.enc = tk.StringVar(value="cp1252")
        ttk.Combobox(row2, textvariable=self.enc, values=["cp1252", "cp949", "cp1251", "cp1250", "utf-8"],
                     width=9, state="readonly").pack(side="left", padx=4)
        self.put = tk.BooleanVar(value=False)
        cb = tk.Checkbutton(row2, text=tr("cv_put_sah"), variable=self.put)
        cb.pack(side="left", padx=12)
        if on_put is None:
            cb.config(state="disabled")
        tk.Label(opt, text=tr("cv_hint"), fg="#555", justify="left", wraplength=760).grid(
            row=3, column=0, columnspan=5, sticky="w", pady=(6, 0))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10)
        tk.Button(bar, text=tr("cv_run"), command=self.run, font=("MS Sans Serif", 9, "bold")).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.log = tk.Text(w, height=10, font=("Courier New", 9))
        self.log.pack(fill="both", expand=True, padx=10, pady=8)

    # --- entradas
    def _add(self, label, getter, entry=None):
        if any(x[0] == label for x in self.items):
            return
        self.items.append((label, getter, entry))
        self.lst.insert("end", label)

    def add_disk(self):
        ps = filedialog.askopenfilenames(parent=self.w, filetypes=[("SData", "*.SData *.sdata"), (tr("ft_all"), "*.*")])
        for p in ps:
            self._add(p, lambda p=p: open(p, "rb").read())
        if ps and not self.out.get():
            self.out.set(os.path.join(os.path.dirname(ps[0]), "convertidos"))

    def add_sah(self):
        from ..imaging import read_entry
        s = self.sah
        for e in s.root.walk_files():
            if e.name.lower().endswith(b".sdata"):
                self._add(s.entry_path(e), lambda e=e: read_entry(s, e, 1 << 30), e)
        if not self.out.get():
            self.out.set(os.path.join(os.path.dirname(os.path.abspath(s.path)), "sdata_convertidos"))

    def clear(self):
        self.items.clear()
        self.lst.delete(0, "end")

    def pick_out(self):
        d = filedialog.askdirectory(parent=self.w, mustexist=False)
        if d:
            self.out.set(d)

    def say(self, text):
        post(lambda: (self.log.insert("end", text + "\n"), self.log.see("end")))

    # --- ejecutar
    def run(self):
        sel = [self.items[i] for i in self.lst.curselection()] or list(self.items)
        out = self.out.get().strip()
        if not sel or not out:
            messagebox.showinfo(tr("cv_title"), tr("cv_need"), parent=self.w)
            return
        act, enc, put = self.action.get(), self.enc.get(), self.put.get()
        os.makedirs(out, exist_ok=True)

        def work():
            results = []
            for label, getter, entry in sel:
                name = os.path.basename(label.replace("\\", "/"))
                base = os.path.splitext(name)[0]
                try:
                    raw = getter()
                    if act == "decrypt":
                        p = os.path.join(out, name)
                        open(p, "wb").write(convert.decrypt(raw))
                        self.say("OK  %s -> %s" % (name, p))
                    elif act == "encrypt":
                        data = convert.encrypt(raw)
                        p = os.path.join(out, name)
                        open(p, "wb").write(data)
                        results.append((entry, data))
                        self.say("OK  %s -> %s" % (name, p))
                        if name.lower() in PLAIN_IN_CLIENT:
                            self.say("    ! " + tr("cv_plain_note"))
                    elif act == "csv":
                        ps = convert.to_csv(SDataDoc(name, raw, enc), out)
                        self.say("OK  %s -> %s" % (name, ", ".join(os.path.basename(x) for x in ps)))
                    elif act == "fromcsv":
                        data, n, errs, used = convert.from_csv(raw, name, out, enc)
                        p = os.path.join(out, name)
                        open(p, "wb").write(data)
                        results.append((entry, data))
                        self.say("OK  %s <- %s  (%d cambio(s)) -> %s" % (name, ", ".join(os.path.basename(x) for x in used), n, p))
                        for er in errs[:10]:
                            self.say("    ! " + er)
                    elif act == "sql":
                        p = os.path.join(out, base + ".sql")
                        with open(p, "w", encoding="utf-8-sig", newline="\r\n") as fh:
                            fh.write(convert.to_sql(SDataDoc(name, raw, enc)))
                        self.say("OK  %s -> %s" % (name, p))
                except KeyError:
                    self.say("--  %s: %s" % (name, tr("cv_no_table")))
                except Exception as e:  # noqa
                    self.say("ERR %s: %s" % (name, e))
            todo = [(e, d) for e, d in results if e is not None]
            if put and todo and self.on_put:
                post(lambda: self.on_put(todo))
                self.say(tr("cv_put_done", len(todo)))
            self.say(tr("cv_done"))
        ensure()
        threading.Thread(target=work, daemon=True).start()

