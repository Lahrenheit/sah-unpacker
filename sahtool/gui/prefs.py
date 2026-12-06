# -*- coding: utf-8 -*-
"""Preferencias chicas de la interfaz (~/.sah_tool_ui.json): casillas que se recuerdan entre usos."""
import json
import os
from ..errlog import cfg_path as _cfg_path

PATH = _cfg_path(".sah_tool_ui.json")


def get(key, default=None):
    try:
        with open(PATH, "r", encoding="utf-8") as fh:
            return json.load(fh).get(key, default)
    except (OSError, ValueError, AttributeError):
        return default


def put(key, value):
    try:
        with open(PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data[key] = value
    try:
        with open(PATH + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.replace(PATH + ".tmp", PATH)
    except OSError:
        pass


def bool_var(key, default=False, on_change=None):
    """BooleanVar de Tk que se guarda sola al cambiar."""
    import tkinter as tk
    v = tk.BooleanVar(value=bool(get(key, default)))

    def changed(*_):
        put(key, bool(v.get()))
        if on_change:
            on_change()
    v.trace_add("write", changed)
    return v


def hidden_name(text):
    """Nombre que no sirve para ver (??? del coreano perdido, o vacio)."""
    s = str(text or "").strip()
    return s.startswith("?")
