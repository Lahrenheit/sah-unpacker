# -*- coding: utf-8 -*-
"""Ventana "Crear parche": arma <servidor>\\patch\\psNNNN.patch y actualiza UpdateVersion.ini."""
import os
import json
import tkinter as tk
from tkinter import filedialog, messagebox

from ..i18n import tr
from ..patch import (next_patch_number, patch_name, changes_since_backup, publish, create_patch, publish_updater,
                     find_backup_parts, BACKUP_DIR)
from ..ops import has_backup
from ..errlog import cfg_path as _cfg_path

_CFG = _cfg_path(".sah_tool_patch.json")


def _load_cfg():
    try:
        with open(_CFG, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa
        return {}


def _save_cfg(d):
    """Guarda las claves de d sin borrar las otras (servidor, carpeta de mods...)."""
    cur = _load_cfg()
    cur.update(d)
    try:
        with open(_CFG, "w", encoding="utf-8") as fh:
            json.dump(cur, fh)
    except Exception:  # noqa
        pass


class PatchDialog:
    """sah_path = data.sah abierto (o None). on_run(fn, *args) ejecuta en segundo plano."""

    def __init__(self, root, sah_path, on_run):
        self.on_run = on_run
        self.sah = sah_path
        cfg = _load_cfg()
        w = self.win = tk.Toplevel(root)
        w.help_topic = "patch"
        w.title(tr("dlg_title"))
        w.transient(root)
        w.resizable(True, False)
        w.minsize(640, 0)
        pad = dict(padx=10, pady=(6, 0), sticky="w")

        # servidor + numero
        tk.Label(w, text=tr("dlg_server"), font=("MS Sans Serif", 9, "bold")).grid(row=0, column=0, columnspan=3, **pad)
        self.server = tk.StringVar(value=cfg.get("server", ""))
        tk.Entry(w, textvariable=self.server, width=70).grid(row=1, column=0, columnspan=2, padx=10, sticky="we")
        tk.Button(w, text="...", width=3, command=self.pick_server).grid(row=1, column=2, padx=(0, 10))
        nrow = tk.Frame(w)
        nrow.grid(row=2, column=0, columnspan=3, padx=10, pady=(6, 0), sticky="w")
        tk.Label(nrow, text=tr("dlg_number")).pack(side="left")
        self.num = tk.IntVar(value=1)
        tk.Spinbox(nrow, from_=1, to=9999, width=6, textvariable=self.num,
                   command=self.refresh_name).pack(side="left", padx=6)
        self.name_lbl = tk.Label(nrow, text="", fg="#1a5e1a", font=("Courier New", 9, "bold"))
        self.name_lbl.pack(side="left", padx=6)
        self.num.trace_add("write", lambda *_: self.refresh_name())
        self.server.trace_add("write", lambda *_: self.suggest_number())

        # contenidos
        tk.Label(w, text=tr("dlg_sources"), font=("MS Sans Serif", 9, "bold")).grid(row=3, column=0, columnspan=3, padx=10, pady=(12, 0), sticky="w")
        self.use_changes = tk.BooleanVar(value=False)
        n_changed, ok = 0, bool(sah_path and has_backup(sah_path))
        if ok:
            try:
                n_changed = len(changes_since_backup(sah_path)[1])
            except SystemExit:
                ok = False
        txt = tr("dlg_src_changes", n_changed) if ok else tr("dlg_src_nochanges")
        cb = tk.Checkbutton(w, text=txt, variable=self.use_changes, anchor="w")
        cb.grid(row=4, column=0, columnspan=3, padx=10, sticky="w")
        if ok and n_changed:
            self.use_changes.set(True)
        else:
            cb.config(state="disabled")

        tk.Label(w, text=tr("dlg_src_data")).grid(row=5, column=0, columnspan=3, **pad)
        self.data_dir = tk.StringVar()
        tk.Entry(w, textvariable=self.data_dir, width=70).grid(row=6, column=0, columnspan=2, padx=10, sticky="we")
        tk.Button(w, text="...", width=3, command=lambda: self.pick_dir(self.data_dir)).grid(row=6, column=2, padx=(0, 10))
        tk.Label(w, text=tr("dlg_src_loose")).grid(row=7, column=0, columnspan=3, **pad)
        self.loose_dir = tk.StringVar()
        tk.Entry(w, textvariable=self.loose_dir, width=70).grid(row=8, column=0, columnspan=2, padx=10, sticky="we")
        tk.Button(w, text="...", width=3, command=lambda: self.pick_dir(self.loose_dir)).grid(row=8, column=2, padx=(0, 10))
        tk.Label(w, text=tr("dlg_src_delete")).grid(row=9, column=0, columnspan=3, **pad)
        self.del_lst = tk.StringVar()
        tk.Entry(w, textvariable=self.del_lst, width=70).grid(row=10, column=0, columnspan=2, padx=10, sticky="we")
        tk.Button(w, text="...", width=3, command=self.pick_lst).grid(row=10, column=2, padx=(0, 10))
        tk.Label(w, text=tr("dlg_src_updater")).grid(row=11, column=0, columnspan=3, **pad)
        self.upd_exe = tk.StringVar()
        tk.Entry(w, textvariable=self.upd_exe, width=70).grid(row=12, column=0, columnspan=2, padx=10, sticky="we")
        tk.Button(w, text="...", width=3, command=self.pick_exe).grid(row=12, column=2, padx=(0, 10))

        bk = tk.Button(w, text="\u21b6 " + tr("dlg_from_backup"), command=self.pick_backup)
        bk.grid(row=3, column=1, columnspan=2, padx=10, pady=(12, 0), sticky="e")
        self.do_ini = tk.BooleanVar(value=True)
        tk.Checkbutton(w, text=tr("dlg_ini"), variable=self.do_ini, anchor="w").grid(
            row=13, column=0, columnspan=3, padx=10, pady=(10, 0), sticky="w")
        nf = tk.Frame(w)
        nf.grid(row=16, column=0, columnspan=3, padx=10, pady=(4, 0), sticky="we")
        nh = tk.Frame(nf)
        nh.pack(fill="x")
        tk.Label(nh, text=tr("dlg_notes"), anchor="w").pack(side="left")
        tk.Button(nh, text=tr("pn_btn"), command=self.make_notes).pack(side="right")
        self.notes = tk.Text(nf, height=6, wrap="word", font=("Segoe UI", 9))
        self.notes.pack(fill="x")
        self.check_var = tk.BooleanVar(value=True)
        tk.Checkbutton(nf, text=tr("pc_check"), variable=self.check_var, anchor="w").pack(fill="x")
        from ..patch import sign_key
        tk.Label(nf, text=tr("dlg_signed") if sign_key() else tr("dlg_unsigned"), anchor="w", justify="left",
                 fg="#1a5e1a" if sign_key() else "#777", wraplength=600).pack(fill="x", pady=(2, 0))
        tk.Label(w, text=tr("dlg_hint"), justify="left", bg="#ffffc0", relief="groove", bd=2,
                 font=("Courier New", 8)).grid(row=14, column=0, columnspan=3, padx=10, pady=(8, 0), sticky="we")
        btns = tk.Frame(w)
        btns.grid(row=17, column=0, columnspan=3, pady=10)
        tk.Button(btns, text=tr("pt_btn"), command=self.test).pack(side="left", padx=6)
        tk.Button(btns, text=tr("dlg_create"), width=12, font=("MS Sans Serif", 9, "bold"),
                  command=self.create).pack(side="left", padx=6)
        tk.Button(btns, text=tr("dlg_cancel"), width=12, command=w.destroy).pack(side="left", padx=6)
        w.columnconfigure(0, weight=1)
        self.suggest_number()
        w.grab_set()

    # --- helpers
    def pick_server(self):
        d = filedialog.askdirectory(parent=self.win, title=tr("dlg_server"), mustexist=False,
                                    initialdir=self.server.get() or None)
        if d:
            self.server.set(d)

    def pick_dir(self, var):
        d = filedialog.askdirectory(parent=self.win, mustexist=True, initialdir=var.get() or None)
        if d:
            var.set(d)

    def pick_lst(self):
        p = filedialog.askopenfilename(parent=self.win, filetypes=[("delete.lst", "*.lst *.txt"), (tr("ft_all"), "*.*")])
        if p:
            self.del_lst.set(p)

    def pick_exe(self):
        p = filedialog.askopenfilename(parent=self.win, filetypes=[("ShaiyaUpdater.exe", "*.exe"), (tr("ft_all"), "*.*")])
        if p:
            self.upd_exe.set(p)

    def pick_backup(self):
        """Carga una copia hecha al aplicar un parche: data\\ y sueltos\\ -> parche que revierte."""
        start = os.path.join(os.path.dirname(os.path.abspath(self.sah)), BACKUP_DIR) if self.sah else None
        d = filedialog.askdirectory(parent=self.win, title=tr("dlg_backup_pick"), mustexist=True,
                                    initialdir=start if start and os.path.isdir(start) else None)
        if not d:
            return
        data, loose, lst = find_backup_parts(d)
        if not data and not loose and not lst:
            messagebox.showinfo(tr("dlg_title"), tr("dlg_backup_bad"), parent=self.win)
            return
        self.data_dir.set(data or "")
        self.loose_dir.set(loose or "")
        self.del_lst.set(lst or "")
        self.use_changes.set(False)            # el parche de reversion lleva solo la copia

    def suggest_number(self):
        srv = self.server.get().strip()
        if srv:
            self.num.set(next_patch_number(os.path.join(srv, "patch"), os.path.join(srv, "UpdateVersion.ini")))
        self.refresh_name()

    def refresh_name(self):
        try:
            n = int(self.num.get())
        except (tk.TclError, ValueError):
            self.name_lbl.config(text="")
            return
        self.name_lbl.config(text=tr("dlg_name", "patch\\" + patch_name(n)))

    # --- notas del parche y revision
    def _sources(self):
        """[(ruta, bytes)] de lo que llevaria el parche (data.sah cambiado y carpeta data\\)."""
        from ..patchnotes import from_backup
        from ..imaging import read_entry
        items = []
        if self.use_changes.get() and self.sah:
            _txt, files, cur, ci = from_backup(self.sah)
            items += [(p, read_entry(cur, ci[p], 1 << 31)) for p in files]
        d = self.data_dir.get().strip()
        if d and os.path.isdir(d):
            for base, _dirs, names in os.walk(d):
                for n in names:
                    full = os.path.join(base, n)
                    with open(full, "rb") as fh:
                        items.append((os.path.relpath(full, d).replace("/", "\\"), fh.read()))
        return items

    def make_notes(self):
        from ..patchnotes import from_backup, from_folder
        self.win.config(cursor="watch")
        self.win.update_idletasks()
        parts = []
        try:
            if self.use_changes.get() and self.sah:
                parts.append(from_backup(self.sah)[0])
            d = self.data_dir.get().strip()
            if d and os.path.isdir(d):
                from ..archive import load_sah
                sah = load_sah(self.sah) if self.sah else None
                parts.append(from_folder(d, sah)[0])
        except (Exception, SystemExit) as e:  # noqa
            messagebox.showerror(tr("dlg_title"), str(e), parent=self.win)
            return
        finally:
            self.win.config(cursor="")
        text = "\n\n".join(p for p in parts if p)
        if not text:
            messagebox.showinfo(tr("dlg_title"), tr("pn_none"), parent=self.win)
            return
        old = self.notes.get("1.0", "end").strip()
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", (old + "\n\n" if old else "") + text)

    def run_check(self):
        """True = seguir. Muestra lo que encontro y, si hay algo grave, pregunta."""
        from ..patchnotes import precheck
        from ..archive import load_sah
        self.win.config(cursor="watch")
        self.win.update_idletasks()
        try:
            items = self._sources()
            names = set()
            if self.sah:
                names = {e.name.decode("latin-1").lower() for e in load_sah(self.sah).root.walk_files()}
            names |= {p.rsplit("\\", 1)[-1].lower() for p, _d in items}
            found = precheck(items, names)
        except (Exception, SystemExit) as e:  # noqa
            found = [(False, "", "%s: %s" % (type(e).__name__, e))]
        finally:
            self.win.config(cursor="")
        if not found:
            return True
        grave = [f for f in found if f[0]]
        text = "\n".join(("✗ " if g else "• ") + "%s: %s" % (p, m) for g, p, m in found[:25])
        if len(found) > 25:
            text += "\n" + tr("pn_and_more", len(found) - 25)
        if grave:
            return messagebox.askyesno(tr("pc_title"), tr("pc_grave", len(grave), text), icon="warning",
                                       parent=self.win)
        return messagebox.askyesno(tr("pc_title"), tr("pc_minor", len(found), text), parent=self.win)

    def test(self):
        """Arma el parche en una carpeta temporal y lo prueba contra el cliente (sin publicar nada)."""
        kw = dict(data_dir=self.data_dir.get().strip() or None,
                  changes_sah=self.sah if self.use_changes.get() else None,
                  loose_dir=self.loose_dir.get().strip() or None,
                  delete=self.del_lst.get().strip() or None)
        if not any(kw.values()):
            messagebox.showinfo(tr("dlg_title"), tr("dlg_need_src"), parent=self.win)
            return
        try:
            n = int(self.num.get())
        except (tk.TclError, ValueError):
            n = 1
        from .patchtestdlg import build_and_test
        self.win.grab_release()
        build_and_test(self.win, self.sah if (self.sah or "").lower().endswith(".sah") else None, kw, n)

    # --- crear
    def create(self):
        notes = self.notes.get("1.0", "end").strip()
        srv = self.server.get().strip()
        if not srv:
            messagebox.showinfo(tr("dlg_title"), tr("dlg_need_server"), parent=self.win)
            return
        kw = dict(data_dir=self.data_dir.get().strip() or None,
                  changes_sah=self.sah if self.use_changes.get() else None,
                  loose_dir=self.loose_dir.get().strip() or None,
                  delete=self.del_lst.get().strip() or None)
        upd = self.upd_exe.get().strip()
        if not any(kw.values()):
            if upd:                                    # solo el updater nuevo, sin parche
                _save_cfg({"server": srv})
                self.win.grab_release()
                self.win.destroy()
                self.on_run(publish_updater, srv, upd)
                return
            messagebox.showinfo(tr("dlg_title"), tr("dlg_need_src"), parent=self.win)
            return
        try:
            n = int(self.num.get())
        except (tk.TclError, ValueError):
            return
        out = os.path.join(srv, "patch", patch_name(n))
        if os.path.exists(out) and not messagebox.askyesno(tr("dlg_title"), tr("dlg_exists", out), parent=self.win):
            return
        if self.check_var.get() and not self.run_check():
            return
        _save_cfg({"server": srv})
        self.win.grab_release()
        self.win.destroy()
        if self.sah:
            try:                       # foto del indice: "lo que cambio desde el ultimo parche" empieza aca
                from ..patchsince import save_snapshot
                save_snapshot(self.sah)
            except Exception:  # noqa
                pass
        if self.do_ini.get():
            self.on_run(_publish, srv, n, kw, upd, notes)
        else:
            self.on_run(_create, out, kw, srv, upd)


def _publish(srv, n, kw, upd=None, notes=None):
    publish(srv, n, notes=notes, **kw)
    if upd:
        publish_updater(srv, upd)
    from .. import discord
    discord.notify("patch", tr("dz_msg_patch", n) + (("\n" + notes.strip()) if notes and notes.strip() else ""))


def _create(out, kw, srv=None, upd=None):
    create_patch(out, **kw)
    if upd:
        publish_updater(srv, upd)
