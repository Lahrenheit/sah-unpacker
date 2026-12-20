# -*- coding: utf-8 -*-
"""Limpiar los registros que crecen solos en la base: el chat (PS_ChatLog.dbo.ChatLog) y las acciones
(PS_GameLog.dbo.ActionLog). Muestra cuantas filas y cuanto ocupan, borra lo anterior a N dias en tandas (cada una se
confirma sola, asi el .ldf no crece de golpe) o vacia la tabla, y despues puede achicar los archivos de la base."""
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg
from .tkqueue import ensure, post


class LogClean:
    def __init__(self, root, db):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("lcl_title"))
        w.geometry("900x560")
        tk.Label(w, text=tr("lcl_hint"), fg="#555", anchor="w", justify="left", wraplength=860).pack(
            fill="x", padx=10, pady=(8, 4))
        cols = ("tb", "rows", "mb", "old", "new")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=6)
        for c, t, wd in (("tb", tr("lcl_table"), 220), ("rows", tr("lcl_rows"), 110), ("mb", "MB", 80),
                         ("old", tr("lcl_oldest"), 170), ("new", tr("lcl_newest"), 170)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "new")
        self.tv.pack(fill="both", expand=True, padx=10, pady=4)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.count())
        opt = tk.Frame(w)
        opt.pack(fill="x", padx=10, pady=4)
        self.how = tk.StringVar(value="older")
        tk.Radiobutton(opt, text=tr("lcl_older"), variable=self.how, value="older",
                       command=self.count).pack(side="left")
        self.days = tk.StringVar(value="30")
        e = tk.Entry(opt, textvariable=self.days, width=5, justify="right")
        e.pack(side="left", padx=4)
        e.bind("<KeyRelease>", lambda _e: self.count())
        tk.Label(opt, text=tr("lcl_days")).pack(side="left")
        tk.Radiobutton(opt, text=tr("lcl_all"), variable=self.how, value="all",
                       command=self.count).pack(side="left", padx=(18, 0))
        self.shrink = tk.IntVar(value=1)
        tk.Checkbutton(opt, text=tr("lcl_shrink"), variable=self.shrink).pack(side="left", padx=18)
        self.info = tk.Label(w, text="", anchor="w", fg="#555", justify="left", wraplength=860)
        self.info.pack(fill="x", padx=10)
        from . import scheduler
        cfg = scheduler.logclean_cfg()
        auto = tk.LabelFrame(w, text=tr("lcl_auto"), padx=8, pady=4)
        auto.pack(fill="x", padx=10, pady=(6, 0))
        self.a_on = tk.IntVar(value=1 if cfg.get("on") else 0)
        self.a_time = tk.StringVar(value=cfg.get("time", "05:00"))
        self.a_days = tk.StringVar(value=str(cfg.get("days", 30)))
        tk.Checkbutton(auto, text=tr("lcl_auto_on"), variable=self.a_on, command=self.save_auto).pack(side="left")
        tk.Entry(auto, textvariable=self.a_time, width=6).pack(side="left", padx=4)
        tk.Label(auto, text=tr("lcl_auto_keep")).pack(side="left")
        tk.Entry(auto, textvariable=self.a_days, width=5, justify="right").pack(side="left", padx=4)
        tk.Label(auto, text=tr("lcl_days")).pack(side="left")
        tk.Button(auto, text=tr("lcl_task"), command=self.task).pack(side="right")
        tk.Button(auto, text=tr("lcl_auto_save"), command=self.save_auto).pack(side="right", padx=6)
        self.a_info = tk.Label(w, text=tr("lcl_auto_hint"), anchor="w", fg="#777", justify="left", wraplength=860)
        self.a_info.pack(fill="x", padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.go_btn = tk.Button(bar, text=tr("lcl_go"), font=("MS Sans Serif", 9, "bold"), command=self.go)
        self.go_btn.pack(side="left")
        self.stop_btn = tk.Button(bar, text=tr("lcl_stop"), command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_refresh"), command=self.load).pack(side="left", padx=6)
        tk.Button(bar, text=tr("cht_title") + "...", command=lambda: __import__(
            "sahtool.gui.chatview", fromlist=["x"]).ChatView(self.w, self.gm.db)).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows, self._stop, self._count_job = [], False, None
        self.load()

    def _auto_values(self):
        import re
        t = self.a_time.get().strip()
        if not re.match(r"^([01]?\d|2[0-3]):[0-5]\d$", t):
            raise ValueError(tr("lcl_bad_time"))
        d = int(self.a_days.get().strip())
        if d < 1:
            raise ValueError(tr("lcl_bad_days"))
        h, m = t.split(":")
        return "%02d:%02d" % (int(h), int(m)), d

    def _tables(self):
        return ["%s.%s" % (r[0], r[1]) for r in self.rows] or ["PS_ChatLog.ChatLog"]

    def save_auto(self):
        from . import scheduler
        try:
            t, d = self._auto_values()
        except ValueError as e:
            self.a_info.config(text=str(e), fg="#b01818")
            return
        cfg = scheduler.logclean_cfg()
        cfg.update(on=bool(self.a_on.get()), time=t, days=d, tables=self._tables(), shrink=bool(self.shrink.get()))
        scheduler.set_logclean_cfg(cfg)
        self.a_info.config(text=tr("lcl_auto_saved", t, d) if cfg["on"] else tr("lcl_auto_off"), fg="#1a5e1a")

    def task(self):
        import os
        from tkinter import filedialog, simpledialog
        try:
            t, d = self._auto_values()
        except ValueError as e:
            self.a_info.config(text=str(e), fg="#b01818")
            return
        server = getattr(self.gm.db, "server", "") or ".\\SQLEXPRESS"
        folder = simpledialog.askstring(self.w.title(), tr("lcl_task_folder"), parent=self.w,
                                        initialvalue="C:\\Backups\\Shaiya")
        if not folder:
            return
        out = filedialog.askdirectory(parent=self.w, title=tr("bs_out"))
        if not out:
            return
        tables = [x for x in gmdb.LOG_TABLES if "%s.%s" % (x[0], x[1]) in self._tables()]
        folder = folder.strip().rstrip("\\")
        with open(os.path.join(out, "limpiar_registros.bat"), "w", encoding="latin-1", newline="") as fh:
            fh.write(gmdb.logclean_script(server.split(",")[0], tables, d, folder, bool(self.shrink.get())))
        with open(os.path.join(out, "instalar_tarea_limpieza.bat"), "w", encoding="latin-1", newline="") as fh:
            fh.write(gmdb.task_script(folder + "\\limpiar_registros.bat", t, name="Limpieza registros Shaiya"))
        self.a_info.config(text=tr("lcl_task_done", out, folder), fg="#1a5e1a")

    def load(self):
        self.info.config(text=tr("loading"), fg="#555")
        _bg(self.w, self.gm.log_tables, self._loaded, lambda m: self.info.config(text=m, fg="#b01818"))

    def _loaded(self, rows):
        self.rows = rows
        self.tv.delete(*self.tv.get_children())
        for i, (db, tb, _c, n, mb, old, new) in enumerate(rows):
            self.tv.insert("", "end", iid=str(i), values=("%s.%s" % (db, tb), "{:,}".format(n).replace(",", "."),
                                                         "" if mb is None else "%.1f" % mb, old or "", new or ""))
        if rows:
            self.tv.selection_set("0")
        else:
            self.info.config(text=tr("lcl_none"), fg="#a05a00")

    def _sel(self):
        sel = self.tv.selection()
        return self.rows[int(sel[0])] if sel else None

    def _days(self):
        try:
            d = int(self.days.get().strip())
        except ValueError:
            return None
        return d if d >= 0 else None

    def count(self):
        r = self._sel()
        if r is None:
            return
        if self.how.get() == "all":
            self.info.config(text=tr("lcl_q_all_info", r[3]), fg="#a05a00")
            return
        d = self._days()
        if d is None:
            self.info.config(text=tr("lcl_bad_days"), fg="#b01818")
            return
        db, tb, col = r[:3]
        _bg(self.w, lambda: self.gm.count_older(db, tb, col, d),
            lambda n: self.info.config(text=tr("lcl_would", n, d), fg="#555"),
            lambda m: self.info.config(text=m, fg="#b01818"))

    def stop(self):
        self._stop = True

    def go(self):
        r = self._sel()
        if r is None:
            return
        db, tb, col = r[:3]
        days = None
        if self.how.get() == "older":
            days = self._days()
            if days is None:
                messagebox.showerror(self.w.title(), tr("lcl_bad_days"), parent=self.w)
                return
            q = tr("lcl_q_older", "%s.%s" % (db, tb), days)
        else:
            q = tr("lcl_q_all", "%s.%s" % (db, tb), r[3])
        if not messagebox.askyesno(self.w.title(), q, parent=self.w, icon="warning"):
            return
        shrink = bool(self.shrink.get())
        self._stop = False
        self.go_btn.config(state="disabled")
        self.stop_btn.config(state="normal" if days is not None else "disabled")

        def progress(n):
            post(lambda: self.info.config(text=tr("lcl_progress", n), fg="#555"))

        def work():
            try:
                n = self.gm.delete_logs(db, tb, col, days, progress=progress, stop=lambda: self._stop)
                msg = tr("lcl_done", n)
                if shrink:
                    post(lambda: self.info.config(text=tr("lcl_shrinking", db), fg="#555"))
                    try:
                        self.gm.shrink(db)
                        msg += "  " + tr("lcl_shrunk", db)
                    except Exception as e:  # noqa
                        msg += "  " + tr("lcl_shrink_err", e)
                col_ = "#1a5e1a"
            except Exception as e:  # noqa
                from .. import errlog
                errlog.exception("Limpiar %s.%s" % (db, tb))
                msg, col_ = "%s: %s" % (type(e).__name__, e), "#b01818"

            def fin():
                if not self.w.winfo_exists():
                    return
                self.go_btn.config(state="normal")
                self.stop_btn.config(state="disabled")
                self.load()
                self.w.after(300, lambda: self.info.config(text=msg, fg=col_))
            post(fin)
        ensure()
        threading.Thread(target=work, daemon=True).start()
