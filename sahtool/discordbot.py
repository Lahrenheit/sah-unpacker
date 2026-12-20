# -*- coding: utf-8 -*-
"""Bot de Discord de dos vias (opcional): mientras el programa esta abierto y la base conectada, lee los mensajes
nuevos de UN canal y contesta comandos:

  !ayuda                       lista de comandos
  !conectados                  cuantos estan conectados y quienes
  !top [n]                     los n personajes de mas nivel (hasta 20)
  !evento                      eventos de drops / experiencia / oro en curso y los que vienen
  !regalo <cuenta> <n> AP      (solo usuarios autorizados) AP a una cuenta
  !regalo <cuenta> <ItemID> [cantidad]   (solo autorizados) item al deposito de la tienda
Los regalos a cuentas en uso quedan en espera (Regalos en espera), como en el programa.

Usa la API de Discord por HTTPS (sin websockets): cada POLL segundos pide los mensajes nuevos del canal. El bot
necesita en el portal de desarrolladores el permiso «Message Content Intent» y en el canal: ver, leer el historial y
enviar mensajes. El token es secreto: se guarda en la carpeta del usuario (como la clave de los parches), no en la
configuracion del programa."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

from . import errlog

API = "https://discord.com/api/v10"
POLL = 5
_STATE = {"thread": None, "stop": False, "app": None, "last_error": "", "gen": 0}


def token_path():
    return os.path.join(os.path.expanduser("~"), ".sah_tool_discord_bot_token.txt")


def get_token():
    try:
        with open(token_path(), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def set_token(tok):
    p = token_path()
    if not tok:
        try:
            os.remove(p)
        except OSError:
            pass
        return
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(tok.strip())


def cfg():
    try:
        from .gui import prefs
        return prefs.get("discord_bot", {}) or {}
    except Exception:  # noqa
        return {}


def save_cfg(c):
    from .gui import prefs
    prefs.put("discord_bot", c)


# ------------------------------------------------------------------ HTTP
def _req(method, path, token, body=None, opener=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bot " + token, "User-Agent": "DiscordBot (SAH-Unpacker-Tool, 1)",
        "Content-Type": "application/json"})
    op = opener or urllib.request.urlopen
    try:
        with op(req, timeout=15) as r:
            raw = r.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except urllib.error.HTTPError as e:
        if e.code == 429:
            try:
                wait = float(json.loads(e.read().decode("utf-8")).get("retry_after", 2))
            except Exception:  # noqa
                wait = 2.0
            time.sleep(min(wait, 30))
            return _req(method, path, token, body, opener)
        raise


def me(token, opener=None):
    return _req("GET", "/users/@me", token, opener=opener)


def fetch(token, channel, after=None, opener=None):
    q = "/channels/%s/messages?limit=50" % channel + ("&after=%s" % after if after else "")
    return _req("GET", q, token, opener=opener) or []


def reply(token, channel, msg_id, text, opener=None):
    text = text if len(text) <= 1900 else text[:1880] + "\n…"
    body = {"content": text, "allowed_mentions": {"parse": []}}
    if msg_id:
        body["message_reference"] = {"message_id": msg_id, "fail_if_not_exists": False}
    return _req("POST", "/channels/%s/messages" % channel, token, body, opener=opener)


# ------------------------------------------------------------------ comandos
def _gm():
    from . import dbsession
    from .gmdb import Gm
    from .gui.dbbrowser import Db
    if not dbsession.active():
        return None
    return Gm(Db(dbsession.connect("PS_GameDefs")))


def handle(text, author_id, admins, gm, tr):
    """Respuesta (texto) a un mensaje, o None si no es un comando."""
    from . import gmdb
    t = text.strip()
    if not t.startswith("!"):
        return None
    parts = t.split()
    cmd = parts[0].lower()
    if cmd in ("!ayuda", "!help", "!ajuda"):
        return tr("bot_help")
    if cmd not in ("!conectados", "!online", "!top", "!evento", "!eventos", "!regalo", "!gift"):
        return None
    if cmd in ("!evento", "!eventos"):
        from . import rateevent
        sch = rateevent.scheduled()
        run = [tr("bot_ev_now", x.get("name", ""), x.get("end", "")) for x in sch if x.get("state") == "running"]
        run += [tr("bot_ev_manual", x.get("name", ""), x.get("date", "")) for x in rateevent.active()]
        nxt = sorted((x for x in sch if x.get("state") == "pending"), key=lambda x: x.get("start", ""))
        lines = run or [tr("bot_ev_none")]
        lines += [tr("bot_ev_next", x.get("name", ""), x.get("start", ""),
                     rateevent.describe(*x.get("params", [1, 1, 1, None, None]))) for x in nxt[:5]]
        return "\n".join(lines)
    if gm is None:
        return tr("bot_no_db")
    if cmd in ("!conectados", "!online"):
        if not gm.has(gmdb.CHARS, "LoginStatus", "CharName"):
            return tr("bot_no_col")
        rows = gm.q("SELECT TOP (40) [CharName] FROM %s WHERE [LoginStatus] = 1 ORDER BY [CharName]" %
                    gmdb.T(gmdb.CHARS))[1]
        n = gm.q("SELECT COUNT(*) FROM %s WHERE [LoginStatus] = 1" % gmdb.T(gmdb.CHARS))[1][0][0]
        names = ", ".join(str(r[0]).strip() for r in rows)
        return tr("bot_online", int(n or 0)) + ((": " + names + (" …" if n > len(rows) else "")) if n else "")
    if cmd == "!top":
        k = 10
        if len(parts) > 1 and parts[1].isdigit():
            k = max(1, min(20, int(parts[1])))
        dele = " WHERE [Del] = 0" if gm.has(gmdb.CHARS, "Del") else ""
        order = "[Level] DESC" + (", [Exp] DESC" if gm.has(gmdb.CHARS, "Exp") else "")
        rows = gm.q("SELECT TOP (%d) [CharName], [Level] FROM %s%s ORDER BY %s" % (k, gmdb.T(gmdb.CHARS), dele, order))[1]
        return tr("bot_top", k) + "\n" + "\n".join("%d. %s (%s)" % (i + 1, str(c).strip(), lv)
                                                     for i, (c, lv) in enumerate(rows))
    # !regalo
    if str(author_id) not in {str(a) for a in admins}:
        return tr("bot_not_allowed")
    m = re.match(r"^!(?:regalo|gift)\s+(\S+)\s+(\d+)\s*(ap)?\s*(\d+)?\s*$", t, re.I)
    if not m:
        return tr("bot_gift_usage")
    account, n, is_ap, count = m.group(1), int(m.group(2)), bool(m.group(3)), int(m.group(4) or 1)
    rows = gm.q("SELECT [UserUID] FROM %s WHERE [UserID] = ?" % gmdb.T(gmdb.USERS), account)[1]
    if not rows:
        return tr("bot_no_account", account)
    uid = int(rows[0][0])
    from .gui import gifts
    online = gm.online_accounts([uid])
    if is_ap:
        job = {"mode": "ap", "amount": n}
        what = "Discord · %+d AP · %s" % (n, account)
    else:
        item = gm.item_row(n)
        if item is None:
            return tr("bot_no_item", n)
        name = str(item.get("ItemName") or n).strip()
        job = {"mode": "item", "item_id": n, "item_name": name, "count": count}
        what = "Discord · %s x%d · %s" % (name, count, account)
    if online and gifts.wait_enabled():
        gifts.add_pending(online, job, what)
        return tr("bot_gift_wait", account)
    if is_ap:
        plan = gm.plan_add_points([uid], n)
    else:
        plan, full = gm.plan_give_bank_many([uid], n, count)
        if full:
            return tr("bot_full", account)
    done = gm.run(plan, what)
    undo = getattr(gm, "last_undo", None)
    if done and undo:
        gifts.add_history(what, 1, done, undo[0])
    return tr("bot_gift_ok", account)


# ------------------------------------------------------------------ bucle
def _loop(gen):
    from .i18n import tr
    c = cfg()
    token, channel = get_token(), str(c.get("channel", "")).strip()
    last = c.get("last_id") or None
    first = last is None
    alive = lambda: not _STATE["stop"] and _STATE["gen"] == gen  # noqa: E731
    while alive():
        try:
            msgs = fetch(token, channel, last)
            msgs.sort(key=lambda m: int(m["id"]))
            if first:                       # al empezar no contestar lo viejo
                if msgs:
                    last = msgs[-1]["id"]
                first = False
            else:
                gm = None
                for m in msgs:
                    last = m["id"]
                    if m.get("author", {}).get("bot"):
                        continue
                    content = m.get("content", "")
                    if not content.startswith("!"):
                        continue
                    if gm is None:
                        gm = _gm() or False
                    try:
                        ans = handle(content, m["author"]["id"], cfg().get("admins", []), gm or None, tr)
                    except Exception as e:  # noqa
                        errlog.exception("discord bot")
                        ans = tr("bot_error", "%s: %s" % (type(e).__name__, str(e)[:200]))
                    if ans:
                        reply(token, channel, m["id"], ans)
            if last and last != cfg().get("last_id"):
                c2 = cfg()
                c2["last_id"] = last
                save_cfg(c2)
            _STATE["last_error"] = ""
        except Exception as e:  # noqa
            _STATE["last_error"] = "%s: %s" % (type(e).__name__, e)
            errlog.step("discord bot: %s", e)
            time.sleep(25)
        for _ in range(POLL * 2):
            if not alive():
                break
            time.sleep(0.5)


def start(app=None):
    c = cfg()
    if not c.get("on") or not get_token() or not str(c.get("channel", "")).strip():
        return False
    if running():
        return True
    _STATE.update(stop=False, app=app, gen=_STATE["gen"] + 1)
    th = threading.Thread(target=_loop, args=(_STATE["gen"],), daemon=True)
    _STATE["thread"] = th
    th.start()
    return True


def stop():
    _STATE["stop"] = True
    _STATE["gen"] += 1


def running():
    th = _STATE["thread"]
    return th is not None and th.is_alive() and not _STATE["stop"]
