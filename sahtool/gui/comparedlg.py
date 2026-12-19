# -*- coding: utf-8 -*-
"""Ventana "Comparar con el cliente": el mismo .SData del servidor (PSM_Client, sin cifrar) y del cliente
(data.sah, cifrado), fila por fila. Permite copiar filas o el archivo entero de un lado al otro; cada lado
conserva siempre su cifrado."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from ..sdata.compare import Comparison, SAME, DIFF, ONLY_A, ONLY_B
from ..sdata import seed

STATE_COLORS = {DIFF: "#fff3b0", ONLY_A: "#d6ecff", ONLY_B: "#ffe0e0"}


class CompareDialog:
    def __init__(self, browser, server_path, client_name):
        self.br = browser
        self.app = browser.app
        self.server_path = server_path
        self.client_name = client_name
        w = self.w = tk.Toplevel(self.app.root)
        w.title("%s - %s" % (tr("cmp_title"), client_name))
        w.geometry("1180x700")
        self.head = tk.Label(w, anchor="w", justify="left", font=("Segoe UI", 9))
        self.head.pack(fill="x", padx=8, pady=(8, 2))
        self.summary = tk.Label(w, anchor="w", font=("Segoe UI", 10, "bold"))
        self.summary.pack(fill="x", padx=8)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=4)
        self.only_diff = tk.BooleanVar(value=True)
        tk.Checkbutton(bar, text=tr("cmp_only_diff"), variable=self.only_diff, command=self.fill).pack(side="left")
        B = lambda key, cmd: tk.Button(bar, text=tr(key), command=cmd)  # noqa: E731
        B("cmp_rows_to_client", lambda: self.copy_rows(True)).pack(side="left", padx=(16, 2))
        B("cmp_rows_to_server", lambda: self.copy_rows(False)).pack(side="left", padx=2)
        B("cmp_all_to_client", lambda: self.copy_all(True)).pack(side="left", padx=(16, 2))
        B("cmp_all_to_server", lambda: self.copy_all(False)).pack(side="left", padx=2)
        self.extra_bar = tk.Frame(w)
        self.extra_bar.pack(fill="x", padx=8)
        pan = ttk.PanedWindow(w, orient="vertical")
        pan.pack(fill="both", expand=True, padx=8, pady=4)
        self.nb = ttk.Notebook(pan)
        pan.add(self.nb, weight=3)
        self.det = tk.Text(pan, height=9, wrap="none", font=("Courier New", 9), bg="#fbfbf6")
        pan.add(self.det, weight=1)
        tk.Label(w, text=tr("cmp_legend"), anchor="w", fg="#555").pack(fill="x", padx=8, pady=(0, 6))
        self.trees = []
        self.load()

    # ------------------------------------------------------------ datos
    def read_sides(self):
        from ..imaging import read_entry
        with open(self.server_path, "rb") as fh:
            srv = fh.read()
        e = self.br.find_client(self.client_name)
        if e is None:
            raise ValueError(tr("cmp_no_client", self.client_name))
        return srv, read_entry(self.br.client_sah(), e, 1 << 30), e

    def load(self, srv=None, cli=None):
        if srv is None or cli is None:
            try:
                srv, cli, e = self.read_sides()
            except Exception as ex:  # noqa
                messagebox.showerror(tr("cmp_title"), str(ex), parent=self.w)
                self.w.destroy()
                return
        from ..archive import path_str
        e = self.br.find_client(self.client_name)
        self.c = Comparison(self.client_name, srv, cli)
        enc = lambda raw: tr("sd_encrypted") if seed.is_encrypted(raw) else tr("sd_plain")  # noqa: E731
        self.head.config(text="%s: %s  (%s)\n%s: %s  (%s)" % (
            tr("sd_origin_server"), self.server_path, enc(srv), tr("sd_origin_client"),
            path_str(e.parent.parts() + (e.name,)) if e is not None else self.client_name, enc(cli)))
        n = self.c.counts()
        if self.c.in_sync:
            self.summary.config(text=tr("cmp_in_sync"), fg="#1a7a1a")
        else:
            txt = tr("cmp_summary", n[DIFF], n[ONLY_A], n[ONLY_B])
            if self.c.extra:
                txt += "   ·   " + tr("cmp_extra", ", ".join(self.c.extra))
            self.summary.config(text=txt, fg="#b22")
        for wdg in self.extra_bar.winfo_children():
            wdg.destroy()
        for k in self.c.extra:
            tk.Label(self.extra_bar, text=k + ":").pack(side="left")
            tk.Button(self.extra_bar, text=tr("cmp_to_client"),
                      command=lambda k=k: self.copy_root(k, True)).pack(side="left", padx=2)
            tk.Button(self.extra_bar, text=tr("cmp_to_server"),
                      command=lambda k=k: self.copy_root(k, False)).pack(side="left", padx=(2, 12))
        sel = self.nb.index(self.nb.select()) if self.trees else 0
        for tab in self.nb.tabs():
            self.nb.forget(tab)
        self.trees = []
        for title, rows in self.c.tables:
            bad = sum(1 for r in rows if r["state"] != SAME)
            f = tk.Frame(self.nb)
            self.nb.add(f, text="%s (%d)" % (title, bad) if bad else title)
            tv = ttk.Treeview(f, columns=("i", "n", "s", "d"), show="headings", selectmode="extended")
            for c, lab, wd in (("i", "#", 60), ("n", tr("cp_name"), 260), ("s", tr("cmp_state"), 130),
                               ("d", tr("cmp_diffs"), 600)):
                tv.heading(c, text=lab)
                tv.column(c, width=wd, anchor="e" if c == "i" else "w", stretch=c == "d")
            for st, col in STATE_COLORS.items():
                tv.tag_configure(st, background=col)
            sb = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
            tv.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            tv.pack(fill="both", expand=True)
            tv.bind("<<TreeviewSelect>>", lambda _e, k=len(self.trees): self.detail(k))
            self.trees.append(tv)
        self.fill()
        if self.trees:
            self.nb.select(min(sel, len(self.trees) - 1))

    def fill(self):
        names = {SAME: tr("cmp_same"), DIFF: tr("cmp_diff"), ONLY_A: tr("cmp_only_server"),
                 ONLY_B: tr("cmp_only_client")}
        for (title, rows), tv in zip(self.c.tables, self.trees):
            tv.delete(*tv.get_children())
            for r in rows:
                if self.only_diff.get() and r["state"] == SAME:
                    continue
                d = ", ".join(p for p, _a, _b in r["diffs"][:6]) + (" ..." if len(r["diffs"]) > 6 else "")
                tv.insert("", "end", iid=str(r["i"]), values=(r["i"], r["name"], names[r["state"]], d),
                          tags=(r["state"],))

    def detail(self, k):
        tv = self.trees[k]
        sel = tv.selection()
        self.det.delete("1.0", "end")
        if not sel:
            return
        r = self.c.tables[k][1][int(sel[0])]
        if r["state"] == ONLY_A:
            self.det.insert("end", tr("cmp_only_server_txt"))
        elif r["state"] == ONLY_B:
            self.det.insert("end", tr("cmp_only_client_txt"))
        elif not r["diffs"]:
            self.det.insert("end", tr("cmp_same"))
        else:
            wd = max(len(p) for p, _a, _b in r["diffs"])
            self.det.insert("end", "%-*s   %-40s   %s\n" % (wd, "", tr("sd_origin_server"), tr("sd_origin_client")))
            for p, a, b in r["diffs"]:
                self.det.insert("end", "%-*s   %-40s   %s\n" % (wd, p, a, b))

    # ------------------------------------------------------------ copiar
    def _write(self, data, to_client):
        """Escribe el resultado en el data.sah (cliente) o en el archivo del servidor (con .bak)."""
        if to_client:
            from .sdata_editor import save_into_sah
            e = self.br.find_client(self.client_name)
            save_into_sah(self.app, e, data)
            self.load(self.c.raw_a, data)
        else:
            from .svmap_editor import save_svmap_file
            save_svmap_file(self.server_path)(data)
            self.load(data, self.c.raw_b)

    def _confirm(self, to_client, what):
        dest = tr("cmp_dest_client") if to_client else tr("cmp_dest_server", self.server_path)
        return messagebox.askyesno(tr("cmp_title"), tr("cmp_confirm", what, dest), parent=self.w)

    def copy_rows(self, to_client):
        k = self.nb.index(self.nb.select()) if self.trees else 0
        tv = self.trees[k]
        idx = [int(i) for i in tv.selection()]
        if not idx:
            messagebox.showinfo(tr("cmp_title"), tr("sel_item"), parent=self.w)
            return
        if not self._confirm(to_client, tr("cmp_n_rows", len(idx))):
            return
        try:
            data = self.c.copy_rows(k, idx, to_b=to_client)
        except ValueError as e:
            messagebox.showerror(tr("cmp_title"), str(e), parent=self.w)
            return
        self._write(data, to_client)

    def copy_all(self, to_client):
        if not self._confirm(to_client, tr("cmp_whole")):
            return
        self._write(self.c.copy_all(to_b=to_client), to_client)

    def copy_root(self, key, to_client):
        if not self._confirm(to_client, key):
            return
        self._write(self.c.copy_root(key, to_b=to_client), to_client)
