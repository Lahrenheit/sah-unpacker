# -*- coding: utf-8 -*-
"""Historial de versiones de cada .SData: cada vez que se guarda queda una copia con fecha en la carpeta
"historial" al lado del .exe (cliente y servidor por separado, hasta 60 por archivo). Desde el editor se puede ver
la lista, comparar una version con lo que esta abierto (que filas y campos cambiaron) y volver a una version
(se puede deshacer con Ctrl+Z; para que quede hay que guardar)."""
import os
import time
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr

KEEP = 60


def base_dir():
    from ..errlog import exe_dir
    d = os.path.join(exe_dir(), "historial")
    try:
        os.makedirs(d, exist_ok=True)
        if os.access(d, os.W_OK):
            return d
    except OSError:
        pass
    d = os.path.join(os.path.expanduser("~"), "sah_tool_historial")
    os.makedirs(d, exist_ok=True)
    return d


def folder_for(name, origin):
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
    return os.path.join(base_dir(), "servidor" if origin == "server" else "cliente", safe)


def store(name, origin, data, note=""):
    """Guarda una version. Si es igual a la ultima no hace nada."""
    try:
        d = folder_for(name, origin)
        os.makedirs(d, exist_ok=True)
        vers = versions(name, origin)
        if vers:
            with open(vers[0][0], "rb") as fh:
                if fh.read() == data:
                    return
        stamp = time.strftime("%Y%m%d_%H%M%S")
        ext = os.path.splitext(name)[1] or ".bin"
        p = os.path.join(d, "%s%s%s" % (stamp, ("_" + note) if note else "", ext))
        k = 2
        while os.path.exists(p):                      # dos guardados en el mismo segundo
            p = os.path.join(d, "%s_%s%d%s" % (stamp, (note + "-") if note else "", k, ext))
            k += 1
        with open(p, "wb") as fh:
            fh.write(data)
        for old, _t, _s in versions(name, origin)[KEEP:]:
            try:
                os.remove(old)
            except OSError:
                pass
    except OSError:
        from .. import errlog
        errlog.exception("Historial de %s" % name)


def versions(name, origin):
    """[(ruta, fecha legible, tamano)] de la mas nueva a la mas vieja."""
    d = folder_for(name, origin)
    if not os.path.isdir(d):
        return []
    out = []
    for f in os.listdir(d):
        p = os.path.join(d, f)
        if os.path.isfile(p):
            st = f[:15]
            try:
                when = time.strftime("%d/%m/%Y %H:%M:%S", time.strptime(st, "%Y%m%d_%H%M%S"))
            except ValueError:
                when = f
            note = f[16:].rsplit(".", 1)[0] if len(f) > 16 and f[15] == "_" else ""
            out.append((p, when + (("  (" + note + ")") if note else ""), os.path.getsize(p), f))
    out.sort(key=lambda x: (x[3][:15], 0 if "_original" in x[3] else 1, x[3]), reverse=True)
    return [(p, w, s) for p, w, s, _f in out]


def diff_docs(old, new, limit=5000):
    """[(tabla, fila, nombre, columna, antes, despues)] entre dos documentos del mismo tipo."""
    from ..sdata.schema import get, show
    out = []
    for to, tn in zip(old.tables, new.tables):
        cols = [(lab, path) for lab, path, _t in tn.cols]
        n = max(len(to.rows), len(tn.rows))
        for i in range(n):
            ro = to.rows[i][1] if i < len(to.rows) else None
            rn = tn.rows[i][1] if i < len(tn.rows) else None
            name = show(rn.get(tn.name_col) if rn is not None and tn.name_col else
                        (ro.get(to.name_col) if ro is not None and to.name_col else "")).strip()
            if ro is None or rn is None:
                out.append((tn.title, i, name, "—", tr("hv_absent") if ro is None else tr("hv_row"),
                            tr("hv_absent") if rn is None else tr("hv_row")))
                continue
            for lab, path in cols:
                try:
                    a, b = show(get(ro, path)), show(get(rn, path))
                except (KeyError, IndexError, TypeError):
                    continue
                if a != b:
                    out.append((tn.title, i, name, lab, a[:120], b[:120]))
                    if len(out) >= limit:
                        return out
    return out


class HistoryDialog:
    def __init__(self, editor):
        self.ed = editor
        self.origin = getattr(editor, "origin", "client") or "client"
        w = self.w = tk.Toplevel(editor.w)
        w.title("%s — %s" % (tr("hv_title"), editor.name))
        w.transient(editor.w)
        w.geometry("640x420")
        tk.Label(w, text=tr("hv_info", folder_for(editor.name, self.origin)), fg="#555", wraplength=600,
                 justify="left", anchor="w").pack(fill="x", padx=10, pady=(8, 4))
        tv = self.tv = ttk.Treeview(w, columns=("w", "s"), show="headings", selectmode="browse")
        tv.heading("w", text=tr("hv_when"), anchor="w")
        tv.heading("s", text=tr("hv_size"), anchor="w")
        tv.column("w", width=380)
        tv.column("s", width=120)
        tv.pack(fill="both", expand=True, padx=10)
        tv.bind("<Double-1>", lambda _e: self.compare())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("hv_compare"), command=self.compare).pack(side="left")
        tk.Button(bar, text=tr("hv_restore"), command=self.restore).pack(side="left", padx=6)
        tk.Button(bar, text=tr("hv_save_now"), command=self.save_now).pack(side="left")
        tk.Button(bar, text=tr("hv_folder"), command=self.open_folder).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.fill()

    def fill(self):
        self.vers = versions(self.ed.name, self.origin)
        self.tv.delete(*self.tv.get_children())
        for i, (_p, when, size) in enumerate(self.vers):
            self.tv.insert("", "end", iid=str(i), values=(when, "{:,}".format(size).replace(",", ".")))
        if not self.vers:
            self.tv.insert("", "end", iid="none", values=(tr("hv_none"), ""))

    def _pick(self):
        sel = self.tv.selection()
        if not sel or sel[0] == "none":
            messagebox.showinfo(tr("hv_title"), tr("hv_pick"), parent=self.w)
            return None
        return self.vers[int(sel[0])]

    def _doc(self, path):
        from ..sdata.formats import SDataDoc
        with open(path, "rb") as fh:
            return SDataDoc(self.ed.name, fh.read())

    def compare(self):
        v = self._pick()
        if v is None:
            return
        try:
            old = self._doc(v[0])
        except Exception as e:  # noqa
            messagebox.showerror(tr("hv_title"), str(e), parent=self.w)
            return
        rows = diff_docs(old, self.ed.doc)
        if not rows:
            messagebox.showinfo(tr("hv_title"), tr("hv_same", v[1]), parent=self.w)
            return
        from .tools import ResultsWindow
        ResultsWindow(self.w, "%s — %s" % (tr("hv_compare"), v[1]),
                      [(tr("hv_table"), 110), (tr("hv_rowno"), 60), (tr("tl_col_name"), 200), (tr("hv_col"), 140),
                       (tr("hv_before"), 200), (tr("hv_now"), 200)], rows,
                      info=tr("hv_diff_info", v[1], len(rows)))

    def restore(self):
        v = self._pick()
        if v is None:
            return
        if not messagebox.askyesno(tr("hv_title"), tr("hv_restore_q", v[1]), parent=self.w):
            return
        try:
            old = self._doc(v[0])
        except Exception as e:  # noqa
            messagebox.showerror(tr("hv_title"), str(e), parent=self.w)
            return
        ed = self.ed
        ed.push_doc(ed.snapshot())
        ed.doc.root = old.root
        ed.doc.rebuild_tables()
        ed.modified.add("history")
        ed.changed_ever.update(id(r) for t in ed.doc.tables for _m, r in t.rows)
        ed.fill_all()
        ed.update_status()
        self.w.destroy()
        messagebox.showinfo(tr("hv_title"), tr("hv_restored", v[1]), parent=ed.w)

    def save_now(self):
        try:
            data = self.ed.doc.to_bytes()
        except Exception as e:  # noqa
            messagebox.showerror(tr("hv_title"), str(e), parent=self.w)
            return
        store(self.ed.name, self.origin, data, "manual")
        self.fill()

    def open_folder(self):
        d = folder_for(self.ed.name, self.origin)
        os.makedirs(d, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(d)  # noqa
            else:
                import subprocess
                subprocess.Popen(["xdg-open", d])
        except Exception:  # noqa
            messagebox.showinfo(tr("hv_title"), d, parent=self.w)
