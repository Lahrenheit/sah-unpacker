# -*- coding: utf-8 -*-
"""Panel de inicio: si esta listo todo lo que usan las funciones (data.sah abierto, carpeta del servidor, base
conectada, carpeta de parches...) y un boton para arreglar cada cosa. Se actualiza solo cada 2 segundos."""
import os
import tkinter as tk

from ..i18n import tr
from . import prefs


def _server_folder():
    try:
        from .svmap_editor import _load_cfg
        f = _load_cfg().get("folder", "")
        return f if f and os.path.isdir(f) else ""
    except Exception:  # noqa
        return ""


def _patch_server():
    try:
        from .patchdlg import _load_cfg
        f = _load_cfg().get("server", "")
        return f if f and os.path.isdir(f) else ""
    except Exception:  # noqa
        return ""


def checks(app):
    """[(clave, listo, detalle, texto_boton, accion, necesario)]"""
    from .. import dbsession
    from . import scheduler
    sah = app.st.get("sah") or ""
    srv = _server_folder()
    pserv = _patch_server()
    disc = (prefs.get("discord", {}) or {}).get("url")
    bk = scheduler.backup_cfg()
    return [
        ("sp_sah", bool(sah), sah or tr("sp_none"), tr("sp_btn_open"), app.do_leer, True),
        ("sp_server", bool(srv), srv or tr("sp_none"), tr("sp_btn_pick"), app.do_server, True),
        ("sp_db", dbsession.active(), dbsession.label() if dbsession.active() else tr("sp_db_no"),
         tr("st_connect"), app.do_db, True),
        ("sp_patch", bool(pserv), pserv or tr("sp_none"), tr("sp_btn_patch"), app.do_mkpatch, True),
        ("sp_check", None, tr("sp_check_d"), tr("sp_btn_check"),
         lambda: __import__("sahtool.gui.servertools", fromlist=["x"]).with_db(
             app, lambda db: __import__("sahtool.gui.servertools", fromlist=["x"]).DbCheck(app, db)), False),
        ("sp_backup", bool(bk.get("on")), (tr("fb_sched_saved", bk.get("time")) if bk.get("on") else tr("sp_off")),
         tr("sp_btn_conf"), lambda: __import__("sahtool.gui.servertools", fromlist=["x"]).FullBackup(app), False),
        ("sp_discord", bool(disc), tr("sp_on") if disc else tr("sp_off"), tr("sp_btn_conf"),
         lambda: __import__("sahtool.gui.discord", fromlist=["x"]).DiscordDialog(app), False),
    ]


# ------------------------------------------------------------ revision rapida (en segundo plano)
QUICK = {"res": None, "busy": False, "when": ""}
BACKUP_DAYS = 3


def quick_checks(app):
    """[(clave, ok, detalle, texto_boton, accion)]: NpcQuest del cliente contra el del servidor, cambios sin parche y
    hace cuanto se hizo copia de la base. Lee archivos y la base: llamar en un hilo."""
    import datetime
    from .. import dbsession
    from .tools import _server_file, _entry_of, patch_changes
    out = []
    s = app.st.get("s")
    sah_path = app.st.get("sah") or ""
    srv = _server_file("NpcQuest.SData")
    if s is not None and srv:
        try:
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            from .npqdiff import diff
            e = _entry_of(s, "Npc\\NpcQuest.SData")
            if e is not None:
                with open(srv, "rb") as fh:
                    d = diff(SDataDoc("NpcQuest.SData", read_entry(s, e, 1 << 30)), SDataDoc("NpcQuest.SData",
                                                                                            fh.read()))
                out.append(("qck_npq", not d, tr("qck_npq_ok") if not d else tr("qck_npq_bad", len(d)),
                            tr("qck_open"), lambda: __import__("sahtool.gui.npqdiff", fromlist=["x"]).NpqDiff(app)))
        except Exception as ex:  # noqa
            out.append(("qck_npq", None, "%s: %s" % (type(ex).__name__, ex), tr("qck_open"), None))
    if sah_path and sah_path.lower().endswith(".sah") and not app.st.get("patch"):
        try:
            from .. import patchsince
            _cur, rows, gone, since = patchsince.changed(sah_path)
            if since is not None:
                n = len(rows) + len(gone)
                out.append(("qck_patch", not n, tr("qck_patch_ok") if not n else tr("qck_patch_bad", n),
                            tr("qck_open"), lambda: patch_changes(app)))
        except Exception as ex:  # noqa
            out.append(("qck_patch", None, "%s: %s" % (type(ex).__name__, ex), tr("qck_open"), None))
    try:
        from .serverlogs import log_dirs
        from .. import serverlogs
        dirs = log_dirs()
        if dirs:
            errs = serverlogs.recent_errors(dirs, 24)
            out.append(("qck_logs", not errs, tr("qck_logs_ok") if not errs else tr("qck_logs_bad", len(errs)),
                        tr("qck_open"), lambda: __import__("sahtool.gui.serverlogs", fromlist=["x"]).ServerLogs(app)))
    except Exception:  # noqa
        pass
    last = None
    if dbsession.active():
        try:
            from .dbbrowser import Db
            from ..gmdb import Gm
            gm = Gm(Db(dbsession.connect("PS_GameDefs")))
            r = gm.q("SELECT MAX(backup_finish_date) FROM msdb.dbo.backupset WHERE database_name IN "
                     "('PS_GameData', 'PS_UserData')")[1]
            if r and r[0][0]:
                last = r[0][0] if isinstance(r[0][0], datetime.datetime) else datetime.datetime.fromisoformat(
                    str(r[0][0])[:19])
        except Exception:  # noqa
            last = None
    if last is None:
        from . import scheduler
        lb = scheduler.backup_cfg().get("last")
        if lb:
            try:
                last = datetime.datetime.strptime(lb[:10], "%Y-%m-%d")
            except ValueError:
                pass
    if last is not None or dbsession.active():
        days = (datetime.datetime.now() - last).days if last is not None else None
        ok = days is not None and days <= int(prefs.get("quick_backup_days", BACKUP_DAYS))
        det = tr("qck_bk_days", last.strftime("%Y-%m-%d"), days) if last is not None else tr("qck_bk_never")
        out.append(("qck_backup", ok, det, tr("sp_btn_conf"),
                    lambda: __import__("sahtool.gui.servertools", fromlist=["x"]).FullBackup(app)))
    if dbsession.active() or last is not None:
        from .. import dbfullbackup
        lr = dbfullbackup.last_result()
        act = lambda: __import__("sahtool.gui.backupverify", fromlist=["x"]).BackupVerify(app)  # noqa: E731
        if not lr:
            out.append(("qck_verify", False, tr("qck_verify_never"), tr("qck_open"), act))
        else:
            try:
                age = (datetime.datetime.now() - datetime.datetime.strptime(lr["date"], "%Y-%m-%d %H:%M")).days
            except (KeyError, ValueError):
                age = 999
            bad = [r for r in lr.get("results", []) if not r.get("ok")]
            ok = not bad and age <= 30
            out.append(("qck_verify", ok, tr("qck_verify_bad", len(bad)) if bad else tr("qck_verify_days", age),
                        tr("qck_open"), act))
    return out


def run_quick(app, then=None):
    """Revision rapida en un hilo; then(resultados) en el hilo de Tk."""
    import threading
    import time
    from .tkqueue import ensure, post
    if QUICK["busy"]:
        return
    QUICK["busy"] = True

    def work():
        try:
            res = quick_checks(app)
        except Exception:  # noqa
            res = []
        QUICK.update(res=res, busy=False, when=time.strftime("%H:%M"))
        if then is not None:
            post(lambda: then(res))
    ensure()
    threading.Thread(target=work, daemon=True).start()


def quick_at_start(app):
    """Al abrir: si hay data.sah, revisar en silencio y dejar un aviso en la barra de estado si algo falta."""
    if app.st.get("s") is None:
        return

    def done(res):
        bad = [x for x in res if x[1] is False]
        if bad:
            try:
                app.say(tr("qck_status", len(bad)))
            except Exception:  # noqa
                pass
    run_quick(app, done)


class StartPanel:
    def __init__(self, app):
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("sp_title"))
        w.transient(app.root)
        w.geometry("760x600")
        tk.Label(w, text=tr("sp_hint"), justify="left", anchor="w", wraplength=730, fg="#555").pack(
            fill="x", padx=12, pady=(10, 6))
        self.body = tk.Frame(w)
        self.body.pack(fill="both", expand=True, padx=12)
        bot = tk.Frame(w)
        bot.pack(fill="x", padx=12, pady=8)
        self.auto = tk.BooleanVar(value=prefs.get("startpanel_auto", True))
        tk.Checkbutton(bot, text=tr("sp_auto"), variable=self.auto,
                       command=lambda: prefs.put("startpanel_auto", self.auto.get())).pack(side="left")
        tk.Button(bot, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="right")
        tk.Button(bot, text=tr("qck_run"), command=self.quick).pack(side="right", padx=8)
        self.qbox = tk.LabelFrame(w, text=tr("qck_title"), padx=6, pady=2)
        self.qbox.pack(fill="x", padx=12, before=bot)
        self.qinfo = tk.Label(self.qbox, text="", anchor="w", fg="#555")
        self.qinfo.grid(row=99, column=0, columnspan=4, sticky="w")
        self.rows = {}
        self.qrows = []
        self.refresh()
        if QUICK["res"] is not None:
            self.show_quick(QUICK["res"])
        self.quick()

    def quick(self):
        self.qinfo.config(text=tr("qck_running"))
        run_quick(self.app, self.show_quick)

    def show_quick(self, res):
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        for wdg in self.qrows:
            wdg.destroy()
        self.qrows = []
        for r, (key, ok, det, btn, act) in enumerate(res):
            col = "#1a9e1a" if ok else ("#888" if ok is None else "#d08000")
            row = [tk.Label(self.qbox, text="●", font=("Segoe UI", 11), fg=col),
                   tk.Label(self.qbox, text=tr(key), font=("Segoe UI", 9, "bold"), anchor="w"),
                   tk.Label(self.qbox, text=det, anchor="w", fg="#555", wraplength=380, justify="left")]
            if act is not None:
                row.append(tk.Button(self.qbox, text=btn, command=act))
            for c, wdg in enumerate(row):
                wdg.grid(row=r, column=c, sticky="e" if c == 3 else "w", padx=(0 if c == 0 else 6, 0), pady=1)
            self.qrows += row
        self.qbox.columnconfigure(2, weight=1)
        self.qinfo.config(text=tr("qck_when", QUICK.get("when") or "") if res else tr("qck_nothing"))

    def refresh(self):
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        for r, (key, ok, det, btn, act, need) in enumerate(checks(self.app)):
            if key not in self.rows:
                dot = tk.Label(self.body, text="●", font=("Segoe UI", 13))
                dot.grid(row=r, column=0, sticky="w")
                tk.Label(self.body, text=tr(key), font=("Segoe UI", 9, "bold"), anchor="w").grid(
                    row=r, column=1, sticky="w", padx=6)
                d = tk.Label(self.body, anchor="w", fg="#555", wraplength=380, justify="left")
                d.grid(row=r, column=2, sticky="w", pady=4)
                b = tk.Button(self.body, text=btn, command=act)
                b.grid(row=r, column=3, sticky="e", padx=(8, 0))
                self.rows[key] = (dot, d, b)
            dot, d, b = self.rows[key]
            col = "#1a9e1a" if ok else ("#888" if ok is None or not need else "#d01818")
            dot.config(fg=col)
            d.config(text=det)
        self.body.columnconfigure(2, weight=1)
        self.w.after(2000, self.refresh)


def maybe_show(app):
    """Al abrir el programa: si falta algo necesario y no se desactivo, muestra el panel."""
    if not prefs.get("startpanel_auto", True):
        return
    if any(need and not ok for _k, ok, _d, _b, _a, need in checks(app)[:2]):
        StartPanel(app)
