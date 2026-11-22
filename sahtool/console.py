# -*- coding: utf-8 -*-
"""Menu en consola (si no hay tkinter o con: run_sah_tool.py menu)."""
from . import i18n
from .i18n import tr, LANGS
from .ops import _run_safe, cmd_list, cmd_unpack, cmd_pack, cmd_compact, cmd_restore
import os


def _yes(ans):
    return ans.strip().lower() in ("s", "y", "si", "sim", "yes")


def console_menu():
    i18n.load_lang()
    while True:
        print("\n" + tr("c_menu_title"))
        for k in ("c_m1", "c_m2", "c_m3", "c_m4", "c_m5", "c_m6", "c_m0"):
            print(tr(k))
        op = input(tr("c_opt")).strip()
        if op == "1":
            _run_safe(cmd_list, input(tr("c_sah_path")).strip().strip('"'))
        elif op == "2":
            v = input(tr("c_sah_path")).strip().strip('"')
            d = input(tr("c_outdir")).strip().strip('"')
            _run_safe(cmd_unpack, v, d)
        elif op == "3":
            d = input(tr("c_srcdir")).strip().strip('"')
            v = input(tr("c_sah_new")).strip().strip('"')
            if os.path.exists(v) and not _yes(input(tr("c_overwrite"))):
                continue
            _run_safe(cmd_pack, d, v)
        elif op == "4":
            v = input(tr("c_sah_path")).strip().strip('"')
            o = input(tr("c_sah_new")).strip().strip('"')
            _run_safe(cmd_compact, v, o)
        elif op == "5":
            v = input(tr("c_sah_path")).strip().strip('"')
            if _yes(input(tr("c_sure"))):
                _run_safe(cmd_restore, v)
        elif op == "6":
            c = input(tr("c_lang_ask")).strip().lower()
            if c in [x for x, _ in LANGS]:
                i18n.set_lang(c)
                i18n.save_lang()
        elif op == "0":
            return
