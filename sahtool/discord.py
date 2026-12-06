# -*- coding: utf-8 -*-
"""Avisos a un canal de Discord por webhook (Ajustes del canal > Integraciones > Webhooks > Copiar URL).

- Si el monitor ve que se cae (o vuelve) ps_login, ps_game o la base.
- Al publicar un parche: numero y notas.
- Al empezar y terminar eventos (de drops / experiencia / oro y con parche).
La URL queda en la configuracion del programa (config\\sah_tool_ui.json). Los envios van en segundo plano: si
Discord no contesta, queda anotado en el registro y el programa sigue."""
import json
import threading
import urllib.request

from . import errlog

LIMIT = 1900


def cfg():
    try:
        from .gui import prefs
        return prefs.get("discord", {}) or {}
    except Exception:  # noqa
        return {}


def send(text, url=None, wait=False):
    """Manda el mensaje (en otro hilo salvo wait=True). Devuelve None o el error si wait."""
    url = url or cfg().get("url", "")
    if not url:
        return "no url"
    text = text if len(text) <= LIMIT else text[:LIMIT - 20] + "\n…"
    body = json.dumps({"content": text, "username": cfg().get("name") or "Shaiya"}).encode("utf-8")

    def go():
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json",
                                                                  "User-Agent": "SAH-Unpacker-Tool"})
            with urllib.request.urlopen(req, timeout=15) as r:
                r.read()
            return None
        except Exception as e:  # noqa
            errlog.step("discord: %s", e)
            return str(e)
    if wait:
        return go()
    threading.Thread(target=go, daemon=True).start()
    return None


def notify(kind, text):
    """kind = 'down' | 'patch' | 'events': solo si esta activado."""
    c = cfg()
    if c.get("url") and c.get("on_" + kind, True):
        send(text)
