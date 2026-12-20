# -*- coding: utf-8 -*-
"""Lo que se hace solo mientras el programa esta abierto (cada 30 segundos se fija):

- Copia completa de la base todos los dias a la hora elegida (si hay sesion de base abierta).
- Limpieza de los registros (ChatLog / ActionLog): deja los ultimos N dias, todos los dias a la hora elegida.
- Eventos de drops / experiencia / oro programados en el calendario: empiezan y terminan a su hora.
- Eventos con parche (Eventos) marcados como automaticos: publican el parche de inicio o de fin el dia que
  toca, y ejecutan inicio.sql / fin.sql si hay sesion de base.
Todo queda en el registro (LOG, visible en el calendario) y en sah_tool.log."""
import datetime
import os
import threading
import time

from .. import errlog
from ..i18n import tr

LOG = []
_STATE = {"busy": False, "app": None, "started": False}
TICK_MS = 30000


def log(msg):
    line = "%s  %s" % (time.strftime("%Y-%m-%d %H:%M"), msg)
    LOG.append(line)
    del LOG[:-200]
    errlog.step("scheduler: %s", msg)


def start(app):
    if _STATE["started"]:
        return
    _STATE.update(app=app, started=True)
    app.root.after(TICK_MS, _tick)


def _tick():
    app = _STATE["app"]
    try:
        if not _STATE["busy"]:
            job = next_job()
            if job is not None:
                _STATE["busy"] = True
                threading.Thread(target=_run, args=(job,), daemon=True).start()
    finally:
        try:
            app.root.after(TICK_MS, _tick)
        except Exception:  # noqa  (programa cerrandose)
            pass


def _run(job):
    try:
        job()
    except (Exception, SystemExit) as e:  # noqa
        errlog.exception("scheduler")
        log("ERROR %s: %s" % (type(e).__name__, e))
    finally:
        _STATE["busy"] = False


# ------------------------------------------------------------ que toca ahora
def backup_cfg():
    from . import prefs
    return prefs.get("db_full_backup", {}) or {}


def set_backup_cfg(cfg):
    from . import prefs
    prefs.put("db_full_backup", cfg)


def next_job(now=None):
    """La proxima tarea que ya toca (una funcion sin argumentos) o None."""
    from .. import dbsession, events, rateevent
    now = now or datetime.datetime.now()
    stamp = now.strftime("%Y-%m-%d %H:%M")
    cfg = backup_cfg()
    if cfg.get("on") and cfg.get("dbs") and cfg.get("folder") and cfg.get("last") != now.strftime("%Y-%m-%d") \
            and now.strftime("%H:%M") >= cfg.get("time", "04:00"):
        if dbsession.active():
            return lambda: _do_backup(cfg, now)
        _once("nobk" + now.strftime("%Y-%m-%d"), tr("sc_wait_db", tr("fb_title")))
    lc = logclean_cfg()
    if lc.get("on") and lc.get("tables") and lc.get("last") != now.strftime("%Y-%m-%d") \
            and now.strftime("%H:%M") >= lc.get("time", "05:00"):
        if dbsession.active():
            return lambda: _do_logclean(lc, now)
        _once("nolc" + now.strftime("%Y-%m-%d"), tr("sc_wait_db", tr("lcl_title")))
    from . import gifts
    for j in gifts.schedules():
        if gifts.due(j, now):
            if dbsession.active():
                return lambda j=j: _do_gift(j, now)
            _once("gift" + j.get("id", "") + now.strftime("%Y-%m-%d"), tr("sc_wait_db", tr("gfs_title")))
    if gifts.pending() and dbsession.active() and time.time() - _STATE.get("pend_at", 0) >= 60:
        _STATE["pend_at"] = time.time()
        return lambda: _do_pending(now)
    from .. import sanctions
    for e in sanctions.due(now):
        if dbsession.active():
            return lambda e=e: _do_unban(e)
        _once("unban" + e["id"], tr("sc_wait_db", tr("sn_title")))
    for ev, what in rateevent.due_scheduled(stamp):
        if dbsession.active():
            return lambda ev=ev, what=what: _do_rate(ev, what)
        _once("rate" + ev["id"] + what, tr("sc_wait_db", ev["name"]))
    srv = _server_dir()
    if srv:
        app = _STATE["app"]
        for ev in events.list_events(srv):
            if not ev.get("auto"):
                continue
            d = events.due(ev, now.date().isoformat())
            if d == "start":
                sah = app.st.get("sah") if app is not None else None
                if sah and sah.lower().endswith(".sah"):
                    return lambda ev=ev, sah=sah: _do_patch_event(srv, ev, "start", sah)
                _once("evsah" + ev["name"], tr("sc_wait_sah", ev["name"]))
            elif d == "end":
                return lambda ev=ev: _do_patch_event(srv, ev, "end", None)
    return None


_SAID = set()


def _once(key, msg):
    if key not in _SAID:
        _SAID.add(key)
        log(msg)


def _server_dir():
    try:
        from .patchdlg import _load_cfg
        s = _load_cfg().get("server", "")
        return s if s and os.path.isdir(s) else ""
    except Exception:  # noqa
        return ""


def logclean_cfg():
    from . import prefs
    return prefs.get("log_clean", {}) or {}


def set_logclean_cfg(cfg):
    from . import prefs
    prefs.put("log_clean", cfg)


# ------------------------------------------------------------ tareas
def _do_gift(j, now):
    from . import gifts
    items = gifts.schedules()
    for x in items:
        if x.get("id") == j.get("id"):
            x["last"] = now.strftime("%Y-%m-%d") if j.get("freq") != "once" else now.strftime("%Y-%m-%d %H:%M")
    gifts.save_schedules(items)
    accounts, rows = gifts.run_job(_gm(), j)
    log(tr("sc_gift_done", gifts.job_text(j), accounts, rows))


def _do_pending(now):
    from . import gifts
    n, left = gifts.deliver_pending(_gm(), now)
    if n:
        log(tr("sc_pending_done", n, left))


def _do_unban(e):
    from .. import sanctions
    gm = _gm()
    sanctions.lift(gm, e["id"], auto=True)
    log(tr("sc_unban", e.get("account", e.get("uid")), e.get("reason", "")))


def _do_logclean(cfg, now):
    from ..gmdb import LOG_TABLES
    cfg = dict(cfg, last=now.strftime("%Y-%m-%d"))
    set_logclean_cfg(cfg)
    gm = _gm()
    days = int(cfg.get("days", 30))
    total = 0
    dbs = set()
    for db, tb, col in LOG_TABLES:
        if "%s.%s" % (db, tb) not in cfg["tables"] or not gm.has((db, tb), col):
            continue
        total += gm.delete_logs(db, tb, col, days)
        dbs.add(db)
    if cfg.get("shrink"):
        for db in sorted(dbs):
            try:
                gm.shrink(db)
            except Exception as e:  # noqa
                log("  %s: %s" % (db, e))
    log(tr("sc_logclean_done", total, days))


def _do_backup(cfg, now):
    from .. import dbfullbackup
    cfg = dict(cfg, last=now.strftime("%Y-%m-%d"))
    set_backup_cfg(cfg)
    res, removed, err = dbfullbackup.backup(cfg["dbs"], cfg["folder"], int(cfg.get("keep", 7)), now=now)
    ok = sum(1 for r in res if r[2])
    log(tr("sc_backup_done", ok, len(res), removed) + ((" · " + err) if err else ""))
    for db, _p, good, msg in res:
        if not good:
            log("  %s: %s" % (db, msg))


def _gm():
    from .. import dbsession
    from ..gmdb import Gm
    from .dbbrowser import Db
    return Gm(Db(dbsession.connect("PS_GameDefs")))


def _do_rate(ev, what):
    from .. import rateevent
    gm = _gm()
    if what == "start":
        d, e, m, a, b = ev["params"]
        plan = rateevent.start_plan(gm, d, e, m, a, b)
        n = gm.run(plan, "%s (%s)" % (ev["name"], tr("sc_auto")))
        end = gm.last_undo[0] if gm.last_undo else []
        rateevent.update_scheduled(ev["id"], state="running", end_plan=rateevent._jsonable(end),
                                   started=time.strftime("%Y-%m-%d %H:%M"))
        log(tr("sc_rate_started", ev["name"], n))
        _discord(tr("dz_msg_ev_start", ev["name"], rateevent.describe(*ev["params"])))
    else:
        plan = [(t, a) for t, a in ev.get("end_plan") or []]
        n = gm.run(plan, "%s (%s)" % (tr("re_end_what", ev["name"]), tr("sc_auto"))) if plan else 0
        rateevent.update_scheduled(ev["id"], state="done", ended=time.strftime("%Y-%m-%d %H:%M"))
        log(tr("sc_rate_ended", ev["name"], n))
        _discord(tr("dz_msg_ev_end", ev["name"]))


def _do_patch_event(srv, ev, what, sah):
    from .. import dbsession, events
    from ..sdata import sql
    if what == "start":
        n = events.start(srv, ev, sah)
        log(tr("sc_ev_started", ev["name"], n))
        _discord(tr("dz_msg_ev_start", ev["name"], ""))
        script = events.read(os.path.join(ev["_path"], "inicio.sql"))
    else:
        n = events.finish(srv, ev)
        log(tr("sc_ev_ended", ev["name"], n))
        _discord(tr("dz_msg_ev_end", ev["name"]))
        script = events.read(os.path.join(ev["_path"], "fin.sql"))
    if script and script.strip():
        if dbsession.active():
            a = dbsession.args()
            sql.execute(script, a[0], a[1], a[2], "PS_GameDefs", a[3] or None, a[4])
            log(tr("sc_ev_sql", "inicio.sql" if what == "start" else "fin.sql"))
        else:
            log(tr("sc_ev_sql_skip", "inicio.sql" if what == "start" else "fin.sql"))


def _discord(text):
    from .. import discord
    discord.notify("events", text)
