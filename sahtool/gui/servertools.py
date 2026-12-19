# -*- coding: utf-8 -*-
"""Herramientas > Servidor: exploits de economia, curva de experiencia, eventos de drops / exp / oro y la
pagina web del servidor."""
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ..i18n import tr


def bg(win, fn, done, title):
    """fn() en un hilo; done(resultado) en la ventana (con espera por sondeo: Tk no se toca desde el hilo)."""
    box = {}
    try:
        win.config(cursor="watch")
    except tk.TclError:
        pass

    def work():
        try:
            box["r"] = fn()
        except (Exception, SystemExit) as e:  # noqa
            from .. import errlog
            errlog.exception(title)
            box["e"] = "%s: %s" % (type(e).__name__, e)

    def poll():
        if "r" not in box and "e" not in box:
            win.after(120, poll)
            return
        try:
            win.config(cursor="")
        except tk.TclError:
            return
        if "e" in box:
            messagebox.showerror(title, box["e"])
        else:
            done(box["r"])
    threading.Thread(target=work, daemon=True).start()
    win.after(120, poll)


def with_db(app, fn):
    """fn(db) con la sesion de base abierta; si no hay sesion, abre la ventana Base de datos para conectarse."""
    from .. import dbsession
    from .dbbrowser import Db, DbBrowser
    if dbsession.active():
        try:
            fn(Db(dbsession.connect("PS_GameDefs")))
            return
        except Exception as e:  # noqa
            messagebox.showerror(tr("db_title"), str(e))
    DbBrowser(app.root, then=fn)


def entries(app):
    """[(texto, funcion) o None = separador] del submenu Servidor (tambien para el buscador de funciones)."""
    def mod(name, attr, *a):
        return lambda: getattr(__import__("sahtool.gui." + name, fromlist=["x"]), attr)(app, *a)
    return [
        (tr("sp_title") + "...", mod("startpanel", "StartPanel")),
        (tr("lg_title") + "...", mod("launch", "LaunchDialog")),
        (tr("sf_title") + "...", mod("srvini_editors", "files_dialog")),
        (tr("bz_title") + "...", mod("newmap", "BattleZones")),
        (tr("wg_title") + "...", mod("worldtools", "MapGraph")),
        (tr("cm_title") + "...", lambda: __import__("sahtool.gui.worldtools", fromlist=["x"]).check_maps_window(app)),
        (tr("lvm_title") + "...", mod("worldtools", "MapLevels")),
        (tr("nd_title") + "...", mod("npqdiff", "NpqDiff")),
        (tr("tp_title") + "...", mod("teleports", "Teleports")),
        (tr("dn_title") + "...", mod("density", "Density")),
        (tr("pm_title") + "...", mod("placemob", "PlaceMob")),
        (tr("nd2_undo_title") + "...", mod("npcdelete", "UndoWindow")),
        (tr("sb_title") + "...", mod("srvbackup", "BackupWindow")),
        (tr("dc_title") + "...", lambda: with_db(app, lambda db: DbCheck(app, db))),
        None,
        (tr("ec_title") + "...", lambda: economy(app)),
        (tr("is_title") + "...", lambda: item_sources(app)),
        (tr("xc_title") + "...", lambda: with_db(app, lambda db: ExpCurve(app, db))),
        (tr("dt_title") + "...", lambda: with_db(app, lambda db: __import__(
            "sahtool.gui.defstables", fromlist=["x"]).DefsTables(app, db))),
        (tr("re_title") + "...", lambda: with_db(app, lambda db: RateEvent(app, db))),
        (tr("we_title") + "...", lambda: web_export(app)),
        None,
        (tr("ca_title") + "...", lambda: Calendar(app)),
        (tr("mo_title") + "...", lambda: __import__("sahtool.gui.monitor", fromlist=["x"]).Monitor(app)),
        (tr("sr_title") + "...", lambda: with_db(app, lambda db: ServerReport(app, db))),
        (tr("cr_title") + "...", lambda: with_db(app, lambda db: CharBackup(app, db))),
        (tr("fb_title") + "...", lambda: FullBackup(app)),
        (tr("dz_title") + "...", lambda: __import__("sahtool.gui.discord", fromlist=["x"]).DiscordDialog(app)),
        None,
        (tr("pt_menu") + "...", lambda: __import__("sahtool.gui.patchtestdlg", fromlist=["x"]).pick_and_test(app)),
    ]


def show_menu(app, parent_menu):
    m = tk.Menu(parent_menu, tearoff=0)
    for e in entries(app):
        if e is None:
            m.add_separator()
        else:
            m.add_command(label=e[0], command=e[1])
    return m


# ------------------------------------------------------------ exploits de economia
def economy(app, db=None):
    title = tr("ec_title")
    if not app.need_sah(title):
        return
    from .. import dbsession, economy as eco
    from .tools import _docs_by_name, ResultsWindow
    s = app.st["s"]

    def work():
        gm = None
        if db is not None or dbsession.active():
            from ..gmdb import Gm
            from .dbbrowser import Db
            gm = Gm(db if db is not None else Db(dbsession.connect("PS_GameDefs")))
        return eco.run(_docs_by_name(s), gm)

    def done(res):
        rows, dbok = res
        sev = {3: "‼ " + tr("ec_high"), 2: "! " + tr("ec_mid"), 1: tr("ec_low")}
        out = []
        for g, kind, what, dkey, args, path in rows:
            args = tuple(", ".join(tr(x) for x in a) if isinstance(a, list) else a for a in args)
            out.append((sev[g], tr(kind), what, tr(dkey, *args), path))
        counts = {}
        for r in rows:
            counts[r[0]] = counts.get(r[0], 0) + 1
        info = tr("ec_info", counts.get(3, 0), counts.get(2, 0), counts.get(1, 0))
        info += "\n" + (tr("ec_db_ok") if dbok else tr("ec_db_no"))

        def open_row(r):
            if r[4]:
                app.goto(r[4], then_sdata=True)
        extra = () if dbok else ((tr("ec_db_btn"), lambda w: (w.w.destroy(),
                                                               with_db(app, lambda d: economy(app, d)))),)
        ResultsWindow(app.root, title, [(tr("ec_col_sev"), 110), (tr("ec_col_kind"), 220), (tr("ck_col_what"), 240),
                                        (tr("tl_col_detail"), 520), (tr("tl_col_file"), 160)], out,
                      on_open=open_row, info=info, extra_buttons=extra)
    bg(app.root, work, done, title)


# ------------------------------------------------------------ curva de experiencia
class ExpCurve:
    def __init__(self, app, db):
        from ..gmdb import Gm
        from .monster_extra import map_dir
        self.app, self.gm = app, Gm(db)
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("xc_title"))
        w.geometry("1100x700")
        self.folder = map_dir(w)
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("xc_grow")).pack(side="left")
        self.grow = ttk.Combobox(top, state="readonly", width=14)
        self.grow.pack(side="left", padx=4)
        self.cum = tk.BooleanVar(value=True)
        tk.Checkbutton(top, text=tr("xc_cumulative"), variable=self.cum, command=self.fill).pack(side="left", padx=8)
        tk.Label(top, text=tr("xc_window")).pack(side="left")
        self.below, self.above = tk.IntVar(value=3), tk.IntVar(value=5)
        for v in (self.below, self.above):
            tk.Spinbox(top, from_=0, to=30, width=3, textvariable=v, command=self.fill).pack(side="left", padx=2)
        tk.Label(w, text=tr("xc_hint"), anchor="w", justify="left", fg="#555", wraplength=1060).pack(fill="x", padx=8)
        self.info = tk.Label(w, text="", anchor="w", justify="left", font=("Segoe UI", 9, "bold"))
        self.info.pack(fill="x", padx=8)
        pan = ttk.PanedWindow(w, orient="vertical")
        pan.pack(fill="both", expand=True, padx=8, pady=6)
        self.cv = tk.Canvas(pan, bg="white", height=220, highlightthickness=0)
        pan.add(self.cv, weight=1)
        fr = tk.Frame(pan)
        pan.add(fr, weight=2)
        cols = (("lv", tr("we_level"), 60), ("need", tr("xc_need"), 120), ("map", tr("we_map"), 70),
                ("mob", tr("xc_mob"), 300), ("exp", tr("xc_exp_kill"), 110), ("kills", tr("xc_kills"), 110),
                ("n", tr("xc_mobs"), 120))
        self.t = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings")
        for k, lab, wd in cols:
            self.t.heading(k, text=lab, anchor="w")
            self.t.column(k, width=wd, anchor="w")
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.t.tag_configure("gap", background="#ffd6d6")
        self.t.bind("<Double-1>", self.open_map)
        self.cv.bind("<Configure>", lambda _e: self.chart())
        self.grow.bind("<<ComboboxSelected>>", lambda _e: self.fill())
        self.rows = []
        bg(w, self.load, self.loaded, tr("xc_title"))

    def load(self):
        from ..expcurve import load_db, load_maps
        exp, mobs = load_db(self.gm)
        return exp, mobs, load_maps(self.folder)

    def loaded(self, res):
        from ..expcurve import GROW_NAMES, looks_cumulative
        self.exp, self.mobs, self.maps = res
        if not self.exp:
            messagebox.showinfo(tr("xc_title"), tr("xc_no_exp"), parent=self.w)
            return
        vals = ["%d %s" % (g, GROW_NAMES.get(g, "")) for g in sorted(self.exp)]
        self.grow.config(values=vals)
        self.grow.set(vals[-1])
        self.cum.set(looks_cumulative(self.exp[sorted(self.exp)[-1]]))
        if not self.maps:
            self.info.config(text=tr("xc_no_maps"), fg="#b22")
        self.fill()

    def fill(self):
        from ..expcurve import curve
        if not getattr(self, "exp", None):
            return
        g = int(self.grow.get().split()[0])
        try:
            b, a = int(self.below.get()), int(self.above.get())
        except (tk.TclError, ValueError):
            return
        self.rows = curve(self.exp[g], self.mobs, self.maps, self.cum.get(), b, a)
        self.t.delete(*self.t.get_children())
        gaps = 0
        for r in self.rows:
            if r[2] is None:
                gaps += 1
                self.t.insert("", "end", values=(r[0], "{:,}".format(r[1]), "-", tr("xc_gap"), "", "", ""),
                              tags=("gap",))
            else:
                self.t.insert("", "end", values=(r[0], "{:,}".format(r[1]), r[2], r[3], r[4], "{:,}".format(r[5]),
                                                 r[6]))
        if self.maps:
            self.info.config(text=tr("xc_info", len(self.rows), gaps, len(self.maps)), fg="#333")
        self.chart()

    def chart(self):
        cv = self.cv
        cv.delete("all")
        pts = [(r[0], r[5]) for r in self.rows if r[5]]
        if len(pts) < 2:
            return
        import math
        W, H = cv.winfo_width(), cv.winfo_height()
        x0, y0, x1, y1 = 60, 14, W - 16, H - 28
        lv0, lv1 = min(p[0] for p in pts), max(p[0] for p in pts)
        top = math.log10(max(p[1] for p in pts) + 1)
        X = lambda lv: x0 + (lv - lv0) * (x1 - x0) / float(max(1, lv1 - lv0))  # noqa: E731
        Y = lambda k: y1 - math.log10(k + 1) * (y1 - y0) / max(top, 1e-6)  # noqa: E731
        for e in range(0, int(top) + 1):
            y = Y(10 ** e - 1)
            cv.create_line(x0, y, x1, y, fill="#eee")
            cv.create_text(x0 - 6, y, text="{:,}".format(10 ** e), anchor="e", font=("Segoe UI", 7), fill="#777")
        for r in self.rows:
            if r[2] is None:
                cv.create_rectangle(X(r[0]) - 2, y0, X(r[0]) + 2, y1, fill="#ffd6d6", outline="")
        cv.create_line(*[c for p in pts for c in (X(p[0]), Y(p[1]))], fill="#2f6fd0", width=2)
        cv.create_text((x0 + x1) / 2, H - 10, text=tr("xc_axis"), font=("Segoe UI", 8), fill="#555")
        for lv in range(lv0, lv1 + 1, max(1, (lv1 - lv0) // 15)):
            cv.create_text(X(lv), y1 + 8, text=str(lv), font=("Segoe UI", 7), fill="#777")

    def open_map(self, _e=None):
        sel = self.t.selection()
        if not sel:
            return
        mp = self.t.item(sel[0])["values"][2]
        p = os.path.join(self.folder or "", "%s.svmap" % mp)
        if not os.path.isfile(p):
            return
        from .svmap_editor import SvmapEditor, save_svmap_file
        with open(p, "rb") as fh:
            raw = fh.read()
        SvmapEditor(self.app.root, os.path.basename(p), raw, save_svmap_file(p), self.app.st.get("s"), disk_path=p)


# ------------------------------------------------------------ eventos de drops / exp / oro
class RateEvent:
    def __init__(self, app, db):
        from ..gmdb import Gm
        self.app, self.gm, self.db = app, Gm(db), db
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("re_title"))
        w.geometry("640x560")
        tk.Label(w, text=tr("re_hint"), justify="left", anchor="w", wraplength=610, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.LabelFrame(w, text=tr("re_new"))
        f.pack(fill="x", padx=10, pady=4)
        self.name = tk.StringVar(value=tr("re_default_name"))
        self.drops, self.exp, self.money = tk.StringVar(value="2"), tk.StringVar(value="1"), tk.StringVar(value="1")
        self.lv_min, self.lv_max = tk.StringVar(), tk.StringVar()
        for r, (lab, var) in enumerate(((tr("re_name"), self.name), (tr("re_drops"), self.drops),
                                        (tr("re_exp"), self.exp), (tr("re_money"), self.money),
                                        (tr("re_lv_min"), self.lv_min), (tr("re_lv_max"), self.lv_max))):
            tk.Label(f, text=lab).grid(row=r, column=0, sticky="e", padx=6, pady=2)
            tk.Entry(f, textvariable=var, width=30 if r == 0 else 8).grid(row=r, column=1, sticky="w", pady=2)
        bar = tk.Frame(f)
        bar.grid(row=6, column=0, columnspan=2, pady=6)
        tk.Button(bar, text=tr("re_start"), font=("MS Sans Serif", 9, "bold"), command=self.start).pack(side="left")
        tk.Button(bar, text=tr("re_save_sql"), command=self.save_sql).pack(side="left", padx=6)
        g = tk.LabelFrame(w, text=tr("re_active"))
        g.pack(fill="both", expand=True, padx=10, pady=6)
        self.t = ttk.Treeview(g, columns=("n", "w", "d"), show="headings", height=6)
        for k, lab, wd in (("n", tr("re_name"), 180), ("w", tr("re_what"), 260), ("d", tr("re_date"), 120)):
            self.t.heading(k, text=lab, anchor="w")
            self.t.column(k, width=wd, anchor="w")
        self.t.pack(fill="both", expand=True, padx=4, pady=4)
        tk.Button(g, text=tr("re_end"), command=self.end).pack(anchor="w", padx=4, pady=(0, 6))
        self.fill()

    def params(self):
        def num(v, d=1.0):
            v = v.get().strip().replace(",", ".")
            return float(v) if v else d

        def lvl(v):
            v = v.get().strip()
            return int(v) if v else None
        d, e, m = num(self.drops), num(self.exp), num(self.money)
        if not all(0 < x <= 100 for x in (d, e, m)):
            raise ValueError(tr("re_bad"))
        return d, e, m, lvl(self.lv_min), lvl(self.lv_max)

    def fill(self):
        from ..rateevent import active
        self.t.delete(*self.t.get_children())
        for n, ev in enumerate(active()):
            self.t.insert("", "end", iid=str(n), values=(ev.get("name"), ev.get("what"), ev.get("date")))

    def start(self):
        from .. import rateevent
        from .gmpanel import run_gm
        try:
            d, e, m, a, b = self.params()
            plan = rateevent.start_plan(self.gm, d, e, m, a, b)
        except ValueError as ex:
            messagebox.showerror(tr("re_title"), str(ex), parent=self.w)
            return
        if not plan:
            messagebox.showinfo(tr("re_title"), tr("re_nothing"), parent=self.w)
            return
        what = rateevent.describe(d, e, m, a, b)
        name = self.name.get().strip() or tr("re_default_name")
        if not messagebox.askyesno(tr("re_title"), tr("re_start_q", name, what), parent=self.w):
            return

        def done(_n):
            undo = getattr(self.gm, "last_undo", None)
            if undo and undo[0]:
                rateevent.add_active(name, what, getattr(self.db, "server", ""), undo[0])
            self.fill()
            from .. import discord
            discord.notify("events", tr("dz_msg_ev_start", name, what))
        run_gm(self.w, self.gm, plan, "%s · %s" % (name, what), done, title=tr("re_title"))

    def end(self):
        from .. import rateevent
        from .gmpanel import run_gm
        sel = self.t.selection()
        lst = rateevent.active()
        if not sel or int(sel[0]) >= len(lst):
            return
        ev = lst[int(sel[0])]
        if not messagebox.askyesno(tr("re_title"), tr("re_end_q", ev["name"], len(ev["end"])), parent=self.w):
            return
        plan = [(t, a) for t, a in ev["end"]]

        def done(_n):
            rateevent.remove_active(ev["date"], ev["name"])
            self.fill()
            from .. import discord
            discord.notify("events", tr("dz_msg_ev_end", ev["name"]))
        run_gm(self.w, self.gm, plan, tr("re_end_what", ev["name"]), done, title=tr("re_title"))

    def save_sql(self):
        """Inicio y fin como .sql (para la herramienta Eventos o para ejecutarlos a mano)."""
        from .. import rateevent
        from ..dbbackup import plan_text
        try:
            d, e, m, a, b = self.params()
            plan = rateevent.start_plan(self.gm, d, e, m, a, b)
        except ValueError as ex:
            messagebox.showerror(tr("re_title"), str(ex), parent=self.w)
            return
        if not plan:
            messagebox.showinfo(tr("re_title"), tr("re_nothing"), parent=self.w)
            return
        folder = filedialog.askdirectory(parent=self.w, title=tr("re_save_sql"))
        if not folder:
            return

        def work():
            return rateevent.end_plan_now(self.gm, plan)

        def done(end):
            safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in self.name.get().strip())[:50] or "evento"
            what = rateevent.describe(d, e, m, a, b)
            for suffix, pl in (("inicio", plan), ("fin", end)):
                with open(os.path.join(folder, "%s %s.sql" % (safe, suffix)), "w", encoding="utf-8-sig") as fh:
                    fh.write("-- %s (%s) · %s\nSET XACT_ABORT ON;\nBEGIN TRANSACTION;\n%sCOMMIT TRANSACTION;\n" % (
                        self.name.get(), what, suffix, plan_text(pl)))
            messagebox.showinfo(tr("re_title"), tr("re_saved", folder, len(end)), parent=self.w)
        bg(self.w, work, done, tr("re_title"))


# ------------------------------------------------------------ pagina web
def web_export(app):
    title = tr("we_title")
    if not app.need_sah(title):
        return
    from .. import dbsession, webexport
    from .monster_extra import map_dir
    folder = filedialog.askdirectory(title=tr("we_pick"))
    if not folder:
        return
    if os.listdir(folder) and not messagebox.askyesno(title, tr("we_not_empty", folder)):
        return
    maps = map_dir(app.root)
    name = os.path.splitext(os.path.basename(app.st.get("sah") or "Shaiya"))[0]
    from tkinter import simpledialog
    site = simpledialog.askstring(title, tr("we_name_q"), initialvalue="Shaiya") or name
    s = app.st["s"]

    rank = dbsession.active() and messagebox.askyesno(title, tr("we_rank_opt") + "?")

    def work():
        gm = None
        if dbsession.active():
            from ..gmdb import Gm
            from .dbbrowser import Db
            gm = Gm(Db(dbsession.connect("PS_GameDefs")))
        data, pngs = webexport.collect(s, gm, maps, rankings=rank)
        return webexport.export(folder, data, pngs, site), data

    def done(res):
        p, data = res
        msg = tr("we_done", p, len(data["items"]), len(data["mobs"]), len(data["sets"]), len(data["quests"]))
        if not data.get("drops"):
            msg += "\n\n" + tr("we_no_drops")
        if not data.get("maps"):
            msg += "\n" + tr("we_no_maps")
        if messagebox.askyesno(title, msg + "\n\n" + tr("we_open_q")):
            import webbrowser
            webbrowser.open("file:///" + p.replace("\\", "/"))
    bg(app.root, work, done, title)


# ------------------------------------------------------------ resumen semanal
class ServerReport:
    def __init__(self, app, db):
        from ..gmdb import Gm
        self.app, self.gm = app, Gm(db)
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("sr_title"))
        w.geometry("820x720")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=6)
        tk.Button(bar, text=tr("sr_refresh"), command=self.run).pack(side="left")
        tk.Button(bar, text=tr("sr_save_txt"), command=self.save_txt).pack(side="left", padx=6)
        tk.Button(bar, text=tr("bk_folder"), command=self.folder).pack(side="left")
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.t = tk.Text(fr, wrap="none", font=("Consolas", 10))
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.run()

    def run(self):
        from .. import serverreport as sr

        def work():
            prev = sr.previous()
            cur = sr.snapshot(self.gm)
            gains = sr.compare(cur, prev)
            sr.save(cur)
            return cur, prev, gains

        def done(res):
            cur, prev, gains = res
            names = {}
            try:
                from .cashdlg import item_names
                names = item_names(self.app.st.get("s"))
            except Exception:  # noqa
                pass
            self.t.config(state="normal")
            self.t.delete("1.0", "end")
            self.t.insert("1.0", sr.render(cur, prev, gains, names))
            self.t.config(state="disabled")
        self.t.config(state="normal")
        self.t.delete("1.0", "end")
        self.t.insert("1.0", tr("sr_wait"))
        bg(self.w, work, done, tr("sr_title"))

    def save_txt(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".txt", filetypes=[("Texto", "*.txt")],
                                         initialfile="resumen_servidor.txt")
        if p:
            with open(p, "w", encoding="utf-8-sig") as fh:
                fh.write(self.t.get("1.0", "end"))

    def folder(self):
        from .. import serverreport as sr
        from .gmpanel import _open_folder
        _open_folder(sr.folder())


# ------------------------------------------------------------ copia completa de la base
class FullBackup:
    def __init__(self, app, db=None):
        from .. import dbfullbackup as fb
        from . import scheduler
        self.app = app
        cfg = scheduler.backup_cfg()
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("fb_title"))
        w.geometry("720x600")
        tk.Label(w, text=tr("fb_hint"), justify="left", anchor="w", wraplength=690, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.LabelFrame(w, text=tr("fb_what"))
        f.pack(fill="x", padx=10, pady=4)
        self.vars = {}
        row = tk.Frame(f)
        row.pack(fill="x", padx=4, pady=2)
        for dbn in fb.DBS:
            v = tk.BooleanVar(value=dbn in (cfg.get("dbs") or fb.DBS[:3]))
            self.vars[dbn] = v
            tk.Checkbutton(row, text=dbn, variable=v).pack(side="left", padx=(0, 6))
        g = tk.Frame(f)
        g.pack(fill="x", padx=4, pady=4)
        tk.Label(g, text=tr("fb_folder")).grid(row=0, column=0, sticky="e")
        self.folder = tk.StringVar(value=cfg.get("folder", ""))
        tk.Entry(g, textvariable=self.folder, width=60).grid(row=0, column=1, sticky="w", padx=4)
        tk.Label(g, text=tr("fb_keep")).grid(row=1, column=0, sticky="e")
        self.keep = tk.StringVar(value=str(cfg.get("keep", 7)))
        tk.Spinbox(g, from_=1, to=365, width=5, textvariable=self.keep).grid(row=1, column=1, sticky="w", padx=4)
        tk.Button(f, text=tr("fb_now"), font=("MS Sans Serif", 9, "bold"), command=self.now).pack(anchor="w", padx=4,
                                                                                               pady=4)
        s = tk.LabelFrame(w, text=tr("fb_sched"))
        s.pack(fill="x", padx=10, pady=4)
        r1 = tk.Frame(s)
        r1.pack(fill="x", padx=4, pady=2)
        self.on = tk.BooleanVar(value=bool(cfg.get("on")))
        tk.Checkbutton(r1, text=tr("fb_daily"), variable=self.on).pack(side="left")
        self.time = tk.StringVar(value=cfg.get("time", "04:00"))
        tk.Entry(r1, textvariable=self.time, width=6).pack(side="left", padx=4)
        tk.Button(r1, text=tr("fb_save_sched"), command=self.save_sched).pack(side="left", padx=8)
        tk.Label(s, text=tr("fb_sched_hint"), fg="#777", justify="left", wraplength=680, anchor="w").pack(fill="x",
                                                                                                      padx=4)
        tk.Button(s, text=tr("fb_task"), command=self.task).pack(anchor="w", padx=4, pady=4)
        self.out = tk.Text(w, height=10, font=("Consolas", 9), wrap="word")
        self.out.pack(fill="both", expand=True, padx=10, pady=8)
        if cfg.get("last"):
            self._say(tr("fb_last", cfg["last"]))
        from .. import dbsession
        if dbsession.active():
            bg(w, lambda: (fb.default_dir(), fb.existing_dbs()), self._loaded, tr("fb_title"))
        else:
            self._say(tr("fb_no_session"))

    def _loaded(self, res):
        folder, have = res
        if not self.folder.get().strip() and folder:
            self.folder.set(folder)
        missing = [d for d in self.vars if d not in have]
        for d in missing:
            self.vars[d].set(False)
        self._say(tr("fb_dbs", ", ".join(have) or "-"))

    def _say(self, text):
        self.out.insert("end", text + "\n")
        self.out.see("end")

    def _params(self):
        dbs = [d for d, v in self.vars.items() if v.get()]
        folder = self.folder.get().strip()
        if not dbs or not folder:
            raise ValueError(tr("fb_need"))
        try:
            keep = int(self.keep.get())
        except ValueError:
            keep = 7
        return dbs, folder, keep

    def now(self):
        from .. import dbfullbackup as fb, dbsession
        try:
            dbs, folder, keep = self._params()
        except ValueError as e:
            messagebox.showinfo(tr("fb_title"), str(e), parent=self.w)
            return
        if not dbsession.active():
            with_db(self.app, lambda _db: self.now())
            return
        self._say(tr("fb_running", ", ".join(dbs)))

        def done(res):
            out, removed, err = res
            for db, path, ok, msg in out:
                self._say(("OK  " if ok else "ERROR  ") + db + "  →  " + path + (("  " + msg) if msg else ""))
            self._say(tr("fb_removed", removed) + ((" · " + err) if err else ""))
        bg(self.w, lambda: fb.backup(dbs, folder, keep), done, tr("fb_title"))

    def save_sched(self):
        from . import scheduler
        try:
            dbs, folder, keep = self._params()
        except ValueError as e:
            messagebox.showinfo(tr("fb_title"), str(e), parent=self.w)
            return
        tm = self.time.get().strip()
        if len(tm) != 5 or tm[2] != ":" or not (tm[:2] + tm[3:]).isdigit():
            messagebox.showinfo(tr("fb_title"), tr("fb_bad_time"), parent=self.w)
            return
        cfg = scheduler.backup_cfg()
        cfg.update(on=self.on.get(), time=tm, dbs=dbs, folder=folder, keep=keep)
        scheduler.set_backup_cfg(cfg)
        self._say(tr("fb_sched_saved", tm) if self.on.get() else tr("fb_sched_off"))

    def task(self):
        from .. import dbfullbackup as fb, dbsession
        try:
            dbs, folder, keep = self._params()
        except ValueError as e:
            messagebox.showinfo(tr("fb_title"), str(e), parent=self.w)
            return
        out = filedialog.askdirectory(parent=self.w, title=tr("fb_task_dir"))
        if not out:
            return
        server = (dbsession.args() or ("localhost",))[0] or "localhost"
        bat = fb.windows_task(out, server, dbs, folder, keep, self.time.get().strip() or "04:00")
        cmd = fb.schtasks_cmd("C:\\ShaiyaBackup\\backup_shaiya.bat", self.time.get().strip() or "04:00")
        self._say(tr("fb_task_done", os.path.dirname(bat)))
        self._say(cmd)
        try:
            self.w.clipboard_clear()
            self.w.clipboard_append(cmd)
        except tk.TclError:
            pass


# ------------------------------------------------------------ calendario de eventos
class Calendar:
    """Mes con los eventos de parche (Eventos) y los de drops / experiencia / oro (programados o empezados).
    Los marcados como automaticos empiezan y terminan solos mientras el programa esta abierto."""
    COLORS = {"patch": "#cfe3ff", "patch_auto": "#9cc6ff", "rate": "#d7f2d0", "rate_run": "#9fe08f",
              "done": "#e4e4e4"}

    def __init__(self, app):
        import datetime
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("ca_title"))
        w.geometry("1080x760")
        today = datetime.date.today()
        self.year, self.month = today.year, today.month
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Button(top, text="◀", width=3, command=lambda: self.shift(-1)).pack(side="left")
        self.title = tk.Label(top, text="", font=("Segoe UI", 12, "bold"), width=22)
        self.title.pack(side="left")
        tk.Button(top, text="▶", width=3, command=lambda: self.shift(1)).pack(side="left")
        tk.Button(top, text=tr("ca_today"), command=self.today).pack(side="left", padx=8)
        for key, col in (("ca_k_patch", "patch"), ("ca_k_auto", "patch_auto"), ("ca_k_rate", "rate"),
                         ("ca_k_run", "rate_run"), ("ca_k_done", "done")):
            tk.Label(top, text=" " + tr(key) + " ", bg=self.COLORS[col], relief="solid", bd=1).pack(side="left", padx=2)
        self.grid = tk.Frame(w)
        self.grid.pack(fill="both", expand=True, padx=8)
        low = tk.Frame(w)
        low.pack(fill="both", padx=8, pady=6)
        self.t = ttk.Treeview(low, columns=("k", "n", "s", "e", "st", "a"), show="headings", height=7)
        for c, lab, wd in (("k", tr("ca_kind"), 120), ("n", tr("re_name"), 220), ("s", tr("ev_start"), 130),
                           ("e", tr("ev_end"), 130), ("st", tr("ev_status"), 110), ("a", tr("ca_auto"), 90)):
            self.t.heading(c, text=lab, anchor="w")
            self.t.column(c, width=wd, anchor="w")
        self.t.pack(fill="x")
        bar = tk.Frame(low)
        bar.pack(fill="x", pady=4)
        tk.Button(bar, text=tr("ca_new_rate"), command=self.new_rate).pack(side="left")
        tk.Button(bar, text=tr("ca_toggle_auto"), command=self.toggle_auto).pack(side="left", padx=6)
        tk.Button(bar, text=tr("ca_delete"), command=self.delete).pack(side="left")
        tk.Button(bar, text=tr("ev_title") + "...", command=self.open_events).pack(side="left", padx=6)
        tk.Label(low, text=tr("ca_log"), anchor="w").pack(fill="x")
        self.log = tk.Text(low, height=5, font=("Consolas", 8))
        self.log.pack(fill="x")
        tk.Label(low, text=tr("ca_hint"), fg="#777", anchor="w", justify="left", wraplength=1040).pack(fill="x")
        self.refresh()
        self._poll()

    def _poll(self):
        from . import scheduler
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        txt = "\n".join(scheduler.LOG[-50:]) or tr("ca_log_empty")
        if self.log.get("1.0", "end").strip() != txt:
            self.log.delete("1.0", "end")
            self.log.insert("1.0", txt)
            self.log.see("end")
        self.w.after(5000, self._poll)

    def entries(self):
        """[(tipo, nombre, inicio, fin, estado, automatico, clave)]; fechas 'AAAA-MM-DD[ HH:MM]'."""
        from .. import events, rateevent
        from .scheduler import _server_dir
        out = []
        srv = _server_dir()
        if srv:
            names = {"preparado": tr("ev_st_ready"), "activo": tr("ev_st_active"), "terminado": tr("ev_st_done")}
            for ev in events.list_events(srv):
                out.append(("patch", ev["name"], ev.get("start", ""), ev.get("end", ""),
                            names.get(ev.get("status"), ev.get("status")), bool(ev.get("auto")), ("p", ev["_path"])))
        st = {"pending": tr("ca_st_pending"), "running": tr("ev_st_active"), "done": tr("ev_st_done")}
        for x in rateevent.scheduled():
            out.append(("rate", "%s (%s)" % (x["name"], rateevent.describe(*x["params"])), x["start"], x["end"],
                        st.get(x.get("state"), x.get("state")), True, ("s", x["id"])))
        for x in rateevent.active():
            out.append(("rate", "%s (%s)" % (x["name"], x["what"]), x["date"], "", tr("ev_st_active"), False,
                        ("a", x["date"])))
        return sorted(out, key=lambda e: e[2] or "9")

    def refresh(self):
        import calendar
        import datetime
        for c in self.grid.winfo_children():
            c.destroy()
        self.title.config(text="%s %d" % (tr("ca_month_%d" % self.month), self.year))
        ents = self.entries()
        days = [tr("ca_d%d" % i) for i in range(7)]
        for i, d in enumerate(days):
            tk.Label(self.grid, text=d, font=("Segoe UI", 9, "bold")).grid(row=0, column=i, sticky="we")
        today = datetime.date.today()
        for r, week in enumerate(calendar.Calendar(0).monthdatescalendar(self.year, self.month), 1):
            for c, day in enumerate(week):
                f = tk.Frame(self.grid, relief="solid", bd=1, bg="#ffffff" if day.month == self.month else "#f3f3f3")
                f.grid(row=r, column=c, sticky="nsew")
                tk.Label(f, text=str(day.day), anchor="w", bg=f["bg"],
                         font=("Segoe UI", 9, "bold" if day == today else "normal"),
                         fg="#c00" if day == today else "#333").pack(fill="x")
                iso = day.isoformat()
                for kind, name, s, e, status, auto, _k in ents:
                    s0, e0 = (s or "")[:10], (e or s or "")[:10]
                    if s0 and s0 <= iso <= (e0 or s0):
                        col = "done" if status in (tr("ev_st_done"),) else \
                            ("patch_auto" if auto else "patch") if kind == "patch" else \
                            ("rate_run" if status == tr("ev_st_active") else "rate")
                        tk.Label(f, text=name[:26], bg=self.COLORS[col], anchor="w",
                                 font=("Segoe UI", 8)).pack(fill="x", padx=1, pady=0)
        for c in range(7):
            self.grid.columnconfigure(c, weight=1, uniform="d")
        for r in range(1, 7):
            self.grid.rowconfigure(r, weight=1, uniform="w")
        self.t.delete(*self.t.get_children())
        self.keys = {}
        for n, (kind, name, s, e, status, auto, key) in enumerate(ents):
            self.keys[str(n)] = (kind, key)
            self.t.insert("", "end", iid=str(n), values=(tr("ca_k_patch") if kind == "patch" else tr("ca_k_rate"),
                                                          name, s, e, status, tr("yes") if auto else "-"))

    def shift(self, d):
        m = self.month + d
        self.year += (m - 1) // 12
        self.month = (m - 1) % 12 + 1
        self.refresh()

    def today(self):
        import datetime
        t = datetime.date.today()
        self.year, self.month = t.year, t.month
        self.refresh()

    def chosen(self):
        sel = self.t.selection()
        return self.keys.get(sel[0]) if sel else None

    def toggle_auto(self):
        from .. import events
        c = self.chosen()
        if not c or c[1][0] != "p":
            messagebox.showinfo(tr("ca_title"), tr("ca_pick_patch"), parent=self.w)
            return
        ev = events.load(c[1][1])
        ev["auto"] = not ev.get("auto")
        if ev["auto"] and not messagebox.askyesno(tr("ca_title"), tr("ca_auto_q", ev["name"]), parent=self.w):
            return
        events.save(ev)
        self.refresh()

    def delete(self):
        from .. import rateevent
        c = self.chosen()
        if not c or c[1][0] != "s":
            messagebox.showinfo(tr("ca_title"), tr("ca_pick_sched"), parent=self.w)
            return
        x = next((e for e in rateevent.scheduled() if e["id"] == c[1][1]), None)
        if x and x.get("state") == "running":
            messagebox.showinfo(tr("ca_title"), tr("ca_running"), parent=self.w)
            return
        if x and messagebox.askyesno(tr("ca_title"), tr("rt_del_q", x["name"]), parent=self.w):
            rateevent.remove_scheduled(x["id"])
            self.refresh()

    def open_events(self):
        from .eventsdlg import EventsDialog
        EventsDialog(self.app)

    def new_rate(self):
        NewScheduledRate(self)


class NewScheduledRate:
    def __init__(self, cal):
        import datetime
        self.cal = cal
        w = self.w = tk.Toplevel(cal.w)
        w.title(tr("ca_new_rate"))
        w.transient(cal.w)
        tom = datetime.date.today() + datetime.timedelta(days=(4 - datetime.date.today().weekday()) % 7 or 7)
        fields = (("name", tr("re_name"), tr("re_default_name")),
                  ("start", tr("ca_start_dt"), tom.isoformat() + " 18:00"),
                  ("end", tr("ca_end_dt"), (tom + datetime.timedelta(days=3)).isoformat() + " 00:00"),
                  ("drops", tr("re_drops"), "2"), ("exp", tr("re_exp"), "1"), ("money", tr("re_money"), "1"),
                  ("lv_min", tr("re_lv_min"), ""), ("lv_max", tr("re_lv_max"), ""))
        self.v = {}
        for r, (k, lab, val) in enumerate(fields):
            tk.Label(w, text=lab).grid(row=r, column=0, sticky="e", padx=6, pady=2)
            self.v[k] = tk.StringVar(value=val)
            tk.Entry(w, textvariable=self.v[k], width=28 if r < 3 else 8).grid(row=r, column=1, sticky="w", pady=2)
        tk.Label(w, text=tr("ca_new_hint"), fg="#777", wraplength=380, justify="left").grid(
            row=len(fields), column=0, columnspan=2, padx=6, pady=4)
        bar = tk.Frame(w)
        bar.grid(row=len(fields) + 1, column=0, columnspan=2, pady=8)
        tk.Button(bar, text=tr("rn_save"), font=("MS Sans Serif", 9, "bold"), command=self.ok).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="left", padx=6)

    def ok(self):
        import datetime
        from .. import rateevent
        v = {k: x.get().strip() for k, x in self.v.items()}
        try:
            for k in ("start", "end"):
                datetime.datetime.strptime(v[k], "%Y-%m-%d %H:%M")
            if v["end"] <= v["start"]:
                raise ValueError(tr("ca_bad_range"))
            nums = [float((v[k] or "1").replace(",", ".")) for k in ("drops", "exp", "money")]
            if not all(0 < x <= 100 for x in nums):
                raise ValueError(tr("re_bad"))
            lv = [int(v[k]) if v[k] else None for k in ("lv_min", "lv_max")]
        except ValueError as e:
            messagebox.showerror(tr("ca_title"), tr("ca_bad_date") if "time data" in str(e) else str(e), parent=self.w)
            return
        if all(x == 1.0 for x in nums):
            messagebox.showinfo(tr("ca_title"), tr("re_nothing"), parent=self.w)
            return
        rateevent.add_scheduled(v["name"] or tr("re_default_name"), v["start"], v["end"], nums + lv)
        self.w.destroy()
        self.cal.refresh()


# ------------------------------------------------------------ items que no se consiguen
def item_sources(app, db=None):
    title = tr("is_title")
    if not app.need_sah(title):
        return
    from .. import dbsession, itemsources
    from .tools import _docs_by_name, ResultsWindow, _select_hit
    s = app.st["s"]

    def work():
        gm = None
        if db is not None or dbsession.active():
            from ..gmdb import Gm
            from .dbbrowser import Db
            gm = Gm(db if db is not None else Db(dbsession.connect("PS_GameDefs")))
        docs = _docs_by_name(s)
        d, src, has_db = itemsources.collect(docs, gm)
        where = {}
        it = docs.get("item.sdata")
        if it:
            t = it[1].tables[0]
            for n, (_m, r) in enumerate(t.rows):
                where[int(r["ItemType"]) * 1000 + int(r["ItemTypeId"])] = (it[0], t.title, n)
        return itemsources.classify(d, src, has_db), has_db, where

    def done(res):
        rows, has_db, where = res
        names = {itemsources.NONE: "✘ " + tr("is_none"), itemsources.EASY: "! " + tr("is_easy"),
                 itemsources.OK: tr("is_ok")}
        allrows = [(iid, nm, lv, names[st], txt) for iid, nm, lv, st, txt in rows]
        counts = {k: sum(1 for r in rows if r[3] == k) for k in names}
        info = tr("is_info", len(rows), counts[itemsources.NONE], counts[itemsources.EASY])
        info += "\n" + (tr("ec_db_ok") if has_db else tr("is_no_db"))

        def only(w, state):
            sel = [r for r, o in zip(allrows, rows) if state is None or o[3] == state]
            w.set_rows(sel, info)

        def open_row(r):
            loc = where.get(int(r[0]))
            if loc is None:
                return
            app.last_sdata_editor = None
            app.goto(loc[0], then_sdata=True)
            ed = getattr(app, "last_sdata_editor", None)
            if ed is not None:
                _select_hit(ed, (loc[0], loc[1], loc[2]))
        extra = [(tr("is_btn_none"), lambda w: only(w, itemsources.NONE)),
                 (tr("is_btn_easy"), lambda w: only(w, itemsources.EASY)),
                 (tr("is_btn_all"), lambda w: only(w, None))]
        if not has_db:
            extra.append((tr("ec_db_btn"), lambda w: (w.w.destroy(), with_db(app, lambda d2: item_sources(app, d2)))))
        win = ResultsWindow(app.root, title, [("ItemID", 80), (tr("tl_col_name"), 230), (tr("we_level"), 60),
                                              (tr("is_col_state"), 160), (tr("is_col_how"), 640)], [],
                            on_open=open_row, info=info, extra_buttons=extra)
        only(win, itemsources.NONE)
    bg(app.root, work, done, title)


# ------------------------------------------------------------ respaldar / restaurar un personaje
class CharBackup:
    def __init__(self, app, db):
        from ..gmdb import Gm
        self.app, self.gm = app, Gm(db)
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("cr_title"))
        w.geometry("860x620")
        tk.Label(w, text=tr("cr_hint"), justify="left", anchor="w", wraplength=830, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("cr_search")).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=28)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.search())
        tk.Button(top, text=tr("tl_search_btn"), command=self.search).pack(side="left")
        self.bank = tk.BooleanVar(value=True)
        tk.Checkbutton(top, text=tr("cr_bank"), variable=self.bank).pack(side="left", padx=12)
        self.t = self._tree(w, (("id", "CharID", 70), ("n", tr("tl_col_name"), 200), ("lv", tr("we_level"), 60),
                                ("u", "UserUID", 80), ("on", tr("cr_online"), 90)), 8)
        self.t.bind("<<TreeviewSelect>>", lambda _e: self.fill_files())
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=4)
        tk.Button(bar, text=tr("cr_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="left")
        tk.Button(bar, text=tr("cr_from_file"), command=self.restore_file).pack(side="left", padx=6)
        tk.Button(bar, text=tr("bk_folder"), command=self.folder).pack(side="left")
        tk.Label(w, text=tr("cr_saved"), anchor="w").pack(fill="x", padx=10, pady=(8, 0))
        self.f = self._tree(w, (("d", tr("cr_date"), 150), ("lv", tr("we_level"), 60), ("c", tr("cr_counts"), 420),
                                ("p", tr("tl_col_file"), 200)), 8)
        self.f.bind("<Double-1>", lambda _e: self.restore_selected_file())
        tk.Button(w, text=tr("cr_restore"), command=self.restore_selected_file).pack(anchor="w", padx=10, pady=6)
        self.files = {}
        e.focus_set()

    def _tree(self, parent, cols, h):
        fr = tk.Frame(parent)
        fr.pack(fill="both", expand=True, padx=10)
        tv = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings", height=h, selectmode="browse")
        for k, lab, wd in cols:
            tv.heading(k, text=lab, anchor="w")
            tv.column(k, width=wd, anchor="w")
        sb = ttk.Scrollbar(fr, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    def search(self):
        from .. import charbackup as cb
        text = self.q.get().strip()

        def done(rows):
            self.t.delete(*self.t.get_children())
            for cid, nm, lv, uid, on in rows:
                self.t.insert("", "end", iid=str(cid), values=(cid, str(nm).strip(), lv, uid,
                                                               tr("yes") if on else "-"))
        bg(self.w, lambda: cb.find_chars(self.gm, text), done, tr("cr_title"))

    def chosen(self):
        sel = self.t.selection()
        if not sel:
            return None
        v = self.t.item(sel[0], "values")
        return int(v[0]), v[1]

    def fill_files(self):
        import json
        from .. import charbackup as cb
        self.f.delete(*self.f.get_children())
        self.files = {}
        c = self.chosen()
        if c is None:
            return
        d = cb.folder()
        for fn in sorted(os.listdir(d), reverse=True):
            if not fn.endswith(".json"):
                continue
            p = os.path.join(d, fn)
            try:
                with open(p, encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                continue
            if data.get("char_id") != c[0]:
                continue
            counts = ", ".join("%s %d" % (k, v) for k, v in cb.summary(data).items())
            iid = str(len(self.files))
            self.files[iid] = p
            self.f.insert("", "end", iid=iid, values=(data.get("date"), data.get("level"), counts, fn))

    def save(self):
        from .. import charbackup as cb
        c = self.chosen()
        if c is None:
            messagebox.showinfo(tr("cr_title"), tr("sel_item"), parent=self.w)
            return

        def work():
            data = cb.export(self.gm, c[0], self.bank.get())
            return cb.save(data), data

        def done(res):
            p, data = res
            self.fill_files()
            messagebox.showinfo(tr("cr_title"), tr("cr_saved_ok", data["name"], os.path.basename(p),
                                                   ", ".join("%s %d" % kv for kv in cb.summary(data).items())),
                                parent=self.w)
        bg(self.w, work, done, tr("cr_title"))

    def folder(self):
        from .. import charbackup as cb
        from .gmpanel import _open_folder
        _open_folder(cb.folder())

    def restore_selected_file(self):
        sel = self.f.selection()
        if sel and sel[0] in self.files:
            self.restore(self.files[sel[0]])

    def restore_file(self):
        from .. import charbackup as cb
        p = filedialog.askopenfilename(parent=self.w, initialdir=cb.folder(), filetypes=[("JSON", "*.json")])
        if p:
            self.restore(p)

    def restore(self, path):
        from .. import charbackup as cb
        from .gmpanel import run_gm
        try:
            data = cb.load(path)
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("cr_title"), str(e), parent=self.w)
            return
        target = data["char_id"]
        c = self.chosen()
        if c is not None and c[0] != target:
            if not messagebox.askyesno(tr("cr_title"), tr("cr_other_char", data["name"], c[1]), parent=self.w):
                return
            target = c[0]
        bank = self.bank.get() and any(k in data["tables"] for k in cb.BANK_TABLES)

        def work():
            if cb.is_online(self.gm, target):
                raise ValueError(tr("cr_is_online"))
            return cb.restore_plan(self.gm, data, bank, target)

        def ready(res):
            plan, notes = res
            text = "\n".join("• " + tr(n[0], *n[1:]) for n in notes)
            counts = ", ".join("%s %d" % kv for kv in cb.summary(data).items()
                               if bank or kv[0] not in cb.BANK_TABLES)
            if not messagebox.askyesno(tr("cr_title"), tr("cr_restore_q", data["name"], data["date"], counts,
                                                          tr("cr_with_bank") if bank else tr("cr_without_bank"))
                                       + (("\n\n" + text) if text else ""), parent=self.w):
                return
            run_gm(self.w, self.gm, plan, tr("cr_what", data["name"], data["date"]), lambda _n: None,
                   title=tr("cr_title"))
        bg(self.w, work, ready, tr("cr_title"))


# ------------------------------------------------------------ diagnostico de la base
class DbCheck:
    def __init__(self, app, db):
        from ..gmdb import Gm
        self.gm = Gm(db)
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("dc_title"))
        w.geometry("820x640")
        tk.Label(w, text=tr("dc_hint"), justify="left", anchor="w", wraplength=790, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10)
        self.t = tk.Text(fr, wrap="word", font=("Segoe UI", 9))
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for tag, col in (("ok", "#1a6e1a"), ("part", "#a86400"), ("bad", "#b01818"), ("det", "#555555")):
            self.t.tag_configure(tag, foreground=col)
        self.t.tag_configure("bad", foreground="#b01818", font=("Segoe UI", 9, "bold"))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("gm_res_copy"), command=self.copy).pack(side="left")
        tk.Button(bar, text=tr("sr_refresh"), command=self.run).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="right")
        self.text = ""
        self.run()

    def run(self):
        from .. import dbcheck
        self.gm._cols = {}
        self.t.delete("1.0", "end")
        self.t.insert("1.0", tr("sr_wait"))

        def done(res):
            out, perms = res
            self.text = dbcheck.report_text(out, perms)
            t = self.t
            t.delete("1.0", "end")
            for txt, ok in perms:
                t.insert("end", ("✔ " if ok else "✘ ") + txt + "\n", ("ok" if ok else "bad",))
            t.insert("end", "\n")
            marks = {dbcheck.OK: "✔", dbcheck.PART: "~", dbcheck.BAD: "✘"}
            for key, state, det in out:
                t.insert("end", "%s %s — %s\n" % (marks[state], tr(key), tr("dc_st_" + state)), (state,))
                for d in det:
                    t.insert("end", "      " + d + "\n", ("det",))
            n_bad = sum(1 for o in out if o[1] == dbcheck.BAD)
            t.insert("end", "\n" + (tr("dc_all_ok") if not n_bad else tr("dc_some_bad", n_bad)) + "\n",
                     ("ok" if not n_bad else "bad",))
            try:
                import time
                from .. import errlog, APP_NAME, APP_VER
                path = os.path.join(errlog.exe_dir(), "diagnostico_%s.txt" % time.strftime("%Y%m%d_%H%M%S"))
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write("%s %s\n\n%s\n" % (APP_NAME, APP_VER, self.text))
                t.insert("end", "\n" + tr("dc_saved", path) + "\n", ("det",))
            except Exception:  # noqa
                pass
        bg(self.w, lambda: dbcheck.run(self.gm), done, tr("dc_title"))

    def copy(self):
        self.w.clipboard_clear()
        self.w.clipboard_append(self.text)
