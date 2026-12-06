# -*- coding: utf-8 -*-
"""Ventana "Eventos": lista de eventos del servidor, crear uno, empezarlo (parche + inicio.sql) y terminarlo
(parche de vuelta atras + fin.sql)."""
import datetime
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from .. import events as E


def _open_folder(p):
    try:
        if os.name == "nt":
            os.startfile(p)
    except OSError:
        pass


def run_sql(parent, script):
    """Ventana de ejecutar SQL (la misma de Generar SQL) con este script."""
    from .sqldlg import SqlDialog

    class _Shim:
        pass
    s = _Shim()
    s.w, s.script = parent, script
    s.mode = tk.StringVar(master=parent, value="update")
    SqlDialog.exec_dialog(s)


class EventsDialog:
    def __init__(self, app):
        from .patchdlg import _load_cfg
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("ev_title"))
        w.geometry("900x520")
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text=tr("dlg_server")).pack(side="left")
        self.srv = tk.StringVar(value=_load_cfg().get("server", ""))
        tk.Entry(top, textvariable=self.srv, width=60).pack(side="left", padx=4, fill="x", expand=True)
        tk.Button(top, text="...", command=self.pick).pack(side="left")
        tk.Label(w, text=tr("ev_hint"), justify="left", wraplength=870, fg="#555").pack(fill="x", padx=10)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=6)
        cols = (("n", tr("ev_name"), 220), ("s", tr("ev_start"), 100), ("e", tr("ev_end"), 100),
                ("st", tr("ev_status"), 110), ("p", tr("hi_patch"), 140), ("d", "", 200))
        self.t = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings", selectmode="browse")
        for c, txt, wd in cols:
            self.t.heading(c, text=txt, anchor="w")
            self.t.column(c, width=wd, anchor="w")
        self.t.tag_configure("due", background="#ffe9b0")
        self.t.pack(fill="both", expand=True)
        self.t.bind("<Double-1>", lambda e: self.edit())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        for key, cmd in (("ev_new", self.new), ("ev_edit", self.edit), ("ev_go", self.start),
                         ("ev_stop", self.finish), ("ev_folder", self.folder)):
            tk.Button(bar, text=tr(key), command=cmd).pack(side="left", padx=(0, 6))
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.evs = []
        self.srv.trace_add("write", lambda *_: self.fill())
        self.fill()

    def pick(self):
        d = filedialog.askdirectory(parent=self.w, title=tr("dlg_server"))
        if d:
            self.srv.set(d)

    def fill(self):
        self.t.delete(*self.t.get_children())
        s = self.srv.get().strip()
        self.evs = E.list_events(s) if s and os.path.isdir(s) else []
        names = {"preparado": tr("ev_st_ready"), "activo": tr("ev_st_active"), "terminado": tr("ev_st_done")}
        for i, ev in enumerate(self.evs):
            d = E.due(ev)
            pt = ", ".join("ps%04d" % ev[k] for k in ("start_patch", "end_patch") if ev.get(k))
            self.t.insert("", "end", iid=str(i), tags=("due",) if d else (),
                          values=(ev["name"], ev.get("start", ""), ev.get("end", ""),
                                  names.get(ev.get("status"), ev.get("status")), pt,
                                  tr("ev_due_" + d) if d else ""))

    def cur(self):
        sel = self.t.selection()
        return self.evs[int(sel[0])] if sel else None

    def new(self):
        EventForm(self, None)

    def edit(self):
        ev = self.cur()
        if ev:
            EventForm(self, ev)

    def folder(self):
        ev = self.cur()
        if ev:
            _open_folder(ev["_path"])

    def start(self):
        ev = self.cur()
        if ev is None:
            return
        sah = self.app.st.get("sah")
        if ev.get("status") != "preparado":
            messagebox.showinfo(self.w.title(), tr("ev_already"), parent=self.w)
            return
        if not sah or not sah.lower().endswith(".sah") or self.app.readonly(self.w.title()):
            messagebox.showinfo(self.w.title(), tr("ev_need_sah"), parent=self.w)
            return
        if not messagebox.askyesno(self.w.title(), tr("ev_go_ask", ev["name"], sah), parent=self.w):
            return
        srv = self.srv.get().strip()
        sql_ = E.read(os.path.join(ev["_path"], "inicio.sql"))

        def done(text):
            self.app.report(self.w.title())(text)
            self.fill()
            if sql_ and "ERROR" not in text and messagebox.askyesno(self.w.title(), tr("ev_sql_ask", "inicio.sql"),
                                                                    parent=self.w):
                run_sql(self.w, sql_)
        self.app.run(E.start, srv, ev, sah, on_done=done)

    def finish(self):
        ev = self.cur()
        if ev is None:
            return
        if ev.get("status") != "activo":
            messagebox.showinfo(self.w.title(), tr("ev_not_active"), parent=self.w)
            return
        if not messagebox.askyesno(self.w.title(), tr("ev_stop_ask", ev["name"]), parent=self.w):
            return
        srv = self.srv.get().strip()
        sql_ = E.read(os.path.join(ev["_path"], "fin.sql"))

        def done(text):
            self.app.report(self.w.title())(text)
            self.fill()
            if sql_ and "ERROR" not in text and messagebox.askyesno(self.w.title(), tr("ev_sql_ask", "fin.sql"),
                                                                    parent=self.w):
                run_sql(self.w, sql_)
        self.app.run(E.finish, srv, ev, on_done=done)


class EventForm:
    def __init__(self, parent, ev):
        self.p, self.ev = parent, ev
        w = self.w = tk.Toplevel(parent.w)
        w.title(tr("ev_new") if ev is None else ev["name"])
        w.transient(parent.w)
        w.geometry("760x640")
        today = datetime.date.today()
        self.v = {"name": tk.StringVar(value=ev["name"] if ev else ""),
                  "start": tk.StringVar(value=ev.get("start", "") if ev else today.isoformat()),
                  "end": tk.StringVar(value=ev.get("end", "") if ev else (today + datetime.timedelta(14)).isoformat()),
                  "src": tk.StringVar()}
        g = tk.Frame(w)
        g.pack(fill="x", padx=10, pady=8)
        for i, (k, lab) in enumerate((("name", "ev_name"), ("start", "ev_start"), ("end", "ev_end"),
                                      ("src", "ev_src"))):
            tk.Label(g, text=tr(lab)).grid(row=i, column=0, sticky="w", pady=2)
            e = tk.Entry(g, textvariable=self.v[k], width=60 if k in ("name", "src") else 14)
            e.grid(row=i, column=1, sticky="w")
            if k == "name" and ev:
                e.config(state="readonly")
        tk.Button(g, text="...", command=lambda: self.v["src"].set(
            filedialog.askdirectory(parent=w) or self.v["src"].get())).grid(row=3, column=2)
        tk.Label(w, text=tr("ev_src_hint"), fg="#777", justify="left", wraplength=720).pack(fill="x", padx=10)
        nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=10, pady=6)
        self.tx = {}
        path = ev["_path"] if ev else None
        for key, fn in (("ev_notes", "notas.txt"), ("ev_notes_end", "notas_fin.txt"), ("ev_sql_start", "inicio.sql"),
                        ("ev_sql_end", "fin.sql")):
            f = tk.Frame(nb)
            nb.add(f, text=tr(key))
            t = tk.Text(f, wrap="word", font=("Courier New", 9) if fn.endswith(".sql") else ("Segoe UI", 9))
            t.pack(fill="both", expand=True)
            if path:
                t.insert("1.0", E.read(os.path.join(path, fn)))
            self.tx[fn] = t
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("upd_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")

    def save(self):
        srv = self.p.srv.get().strip()
        name = self.v["name"].get().strip()
        if not srv or not name:
            messagebox.showinfo(self.w.title(), tr("ev_need"), parent=self.w)
            return
        for k in ("start", "end"):
            try:
                datetime.date.fromisoformat(self.v[k].get().strip())
            except ValueError:
                messagebox.showerror(self.w.title(), tr("ev_bad_date", self.v[k].get()), parent=self.w)
                return
        tx = {fn: t.get("1.0", "end").strip() for fn, t in self.tx.items()}
        try:
            ev = E.create(srv, name, self.v["start"].get().strip(), self.v["end"].get().strip(),
                          self.v["src"].get().strip() or None, tx["notas.txt"], tx["notas_fin.txt"], tx["inicio.sql"],
                          tx["fin.sql"])
        except OSError as e:
            messagebox.showerror(self.w.title(), str(e), parent=self.w)
            return
        self.w.destroy()
        self.p.fill()
        if self.ev is None:
            messagebox.showinfo(tr("ev_title"), tr("ev_created", ev["_path"]), parent=self.p.w)
            _open_folder(ev["_path"])
