# -*- coding: utf-8 -*-
"""Historial de cambios: todo lo que cambio el programa (archivos del data.sah, archivos del servidor, la base de
datos, borrados de NPC), lo mas nuevo primero, con "Volver atras" para cada uno."""
import os
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from . import journal

KINDS = {"sah": "hc_k_sah", "disk": "hc_k_disk", "db": "hc_k_db", "npcdel": "hc_k_npcdel"}


class ChangeLog:
    def __init__(self, app):
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("hc_title"))
        w.geometry("1060x560")
        tk.Label(w, text=tr("hc_hint"), fg="#555", anchor="w", justify="left", wraplength=1020).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("tl_search_btn")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q, width=30).pack(side="left", padx=4)
        self.kind = ttk.Combobox(top, state="readonly", width=24,
                                 values=[tr("hc_all")] + [tr(v) for v in KINDS.values()])
        self.kind.current(0)
        self.kind.pack(side="left", padx=8)
        self.kind.bind("<<ComboboxSelected>>", lambda e: self.fill())
        cols = ("t", "kind", "what", "files", "state")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=18, selectmode="browse")
        for c, txt, wd in (("t", tr("gfh_when"), 165), ("kind", tr("hc_where"), 120), ("what", tr("gfh_what"), 330),
                           ("files", tr("nd2_files"), 300), ("state", tr("gfh_state"), 130)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "files")
        sb = ttk.Scrollbar(w, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        sb.pack(side="right", fill="y", padx=(0, 10))
        self.tv.pack(fill="both", expand=True, padx=(10, 0))
        tk.Button(bar, text="↶ " + tr("hc_undo"), font=("MS Sans Serif", 9, "bold"), command=self.undo).pack(
            side="left")
        tk.Button(bar, text=tr("bk_folder"), command=self.open_folder).pack(side="left", padx=6)
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.load()

    def load(self):
        self.items = journal.entries()
        self.fill()

    def fill(self):
        q = self.q.get().strip().lower()
        k = self.kind.current()
        want = list(KINDS)[k - 1] if k > 0 else None
        self.tv.delete(*self.tv.get_children())
        for i in range(len(self.items) - 1, -1, -1):
            x = self.items[i]
            if want and x.get("kind") != want:
                continue
            files = ", ".join(os.path.basename(f["path"].replace("\\", "/")) for f in x.get("files", []))
            if x.get("kind") == "db":
                files = os.path.basename(x.get("undo") or "")
            vals = (x.get("t", ""), tr(KINDS.get(x.get("kind"), "hc_k_sah")), x.get("what", ""), files[:300],
                    tr("gfh_undone", x["undone"]) if x.get("undone") else "")
            if q and q not in " ".join(str(v) for v in vals).lower():
                continue
            self.tv.insert("", "end", iid=str(i), values=vals)
        self.status.config(text=tr("hc_count", len(self.tv.get_children())), fg="#555")

    def open_folder(self):
        d = journal.folder()
        try:
            if os.name == "nt":
                os.startfile(d)  # noqa
            else:
                import subprocess
                subprocess.Popen(["xdg-open", d])
        except Exception:  # noqa
            pass

    def undo(self):
        sel = self.tv.selection()
        if not sel:
            return
        x = self.items[int(sel[0])]
        title = self.w.title()
        kind = x.get("kind")
        if kind == "db":
            p = x.get("undo")
            if not p or not os.path.isfile(p):
                messagebox.showinfo(title, tr("hc_no_undo"), parent=self.w)
                return
            from ..dbbackup import read_plan
            from .scriptdlg import ScriptDialog
            ScriptDialog(self.w, tr("bk_undo_what", x.get("what", "")), read_plan(p), os.path.basename(p),
                         tr("hc_db_note"))
            journal.mark_undone(x["id"])
            self.load()
            return
        if kind == "npcdel":
            from . import npcdelete
            import json
            folder = x.get("folder", "")
            try:
                with open(os.path.join(folder, "borrado.json"), encoding="utf-8") as fh:
                    man = json.load(fh)
            except (OSError, ValueError):
                messagebox.showinfo(title, tr("hc_no_undo"), parent=self.w)
                return
            if not messagebox.askyesno(title, tr("nd2_undo_q", len(man["files"]), man.get("name", "")),
                                       parent=self.w):
                return
            npcdelete.restore(self.app, folder, man)
            journal.mark_undone(x["id"])
            self.load()
            return
        files = x.get("files", [])
        if not files:
            return
        new = [f["path"] for f in files if not f.get("bak")]
        q = tr("hc_q", x.get("what", ""), len(files))
        if new:
            q += "\n\n" + tr("hc_new_files", len(new))
        if not messagebox.askyesno(title, q, parent=self.w, icon="warning"):
            return
        sah_items, n = [], 0
        for f in files:
            data = journal.read_before(x, f)
            if data is None:
                continue
            if f["where"] == "disk":
                from .svmap_editor import save_file_with_bak
                save_file_with_bak(f["path"])(data)
                n += 1
            else:
                if self.app.st.get("s") is None:
                    continue
                from .tools import _entry_of
                e = _entry_of(self.app.st["s"], f["path"])
                if e is not None:
                    sah_items.append((e, data))
        journal.mark_undone(x["id"])
        if sah_items:
            if self.app.readonly(title):
                return
            from .sdata_editor import save_many_into_sah
            root = self.app.root
            save_many_into_sah(self.app, sah_items, tr("hc_undo_title", x.get("what", "")),
                               after=lambda _t=None: messagebox.showinfo(title, tr("hc_done"), parent=root))
        elif n:
            messagebox.showinfo(title, tr("hc_done"), parent=self.w)
        self.load()
