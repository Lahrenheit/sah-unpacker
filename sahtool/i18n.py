# -*- coding: utf-8 -*-
"""Idioma activo y traduccion: tr(clave, *args). Textos en sahtool/language/<codigo>.py."""
from .language import es, pt, en
from .errlog import cfg_path as _cfg_path

LANGS = [("es", es.NAME), ("pt", pt.NAME), ("en", en.NAME)]
_TABLES = {"es": es.STR, "pt": pt.STR, "en": en.STR}
_LANG = {"v": "es"}
_LANG_CFG = _cfg_path(".sah_tool_lang")


def current():
    return _LANG["v"]


def set_lang(code):
    if code in _TABLES:
        _LANG["v"] = code


def load_lang():
    """Idioma elegido la ultima vez (compartido por la ventana y la consola)."""
    try:
        with open(_LANG_CFG, encoding="utf-8") as fh:
            code = fh.read().strip()
        if code in [c for c, _ in LANGS]:
            _LANG["v"] = code
    except Exception:  # noqa
        pass


def save_lang():
    try:
        with open(_LANG_CFG, "w", encoding="utf-8") as fh:
            fh.write(_LANG["v"])
    except Exception:  # noqa
        pass


def tr(key, *args):
    t = _TABLES[_LANG["v"]].get(key) or _TABLES["es"][key]
    return t % args if args else t


def has(key):
    """True si la clave existe (para etiquetas opcionales)."""
    return key in _TABLES["es"]
