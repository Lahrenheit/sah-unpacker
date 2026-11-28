# -*- coding: utf-8 -*-
"""Ventana del updater: sin bordes, fondo con arte, panel de noticias, barras Archivo/Total,
botones Jugar / Salir. Todo se dibuja en un Canvas.

Skin opcional (carpeta "updater_skin" junto al updater):
    background.png   fondo de 800x500 (si no esta, se dibuja uno propio)
    icon.ico         icono de la ventana
"""
import os
import sys
import math
import random
import threading
import urllib.error
import tkinter as tk

from .. import i18n
from ..i18n import tr
from . import core

W, H = 800, 500
GOLD = "#e8c25a"
GOLD_D = "#9c7a2a"
INK = "#0d0f1a"
TXT = "#e9e4d6"
MUTED = "#9aa0b4"
RED = "#ff6b5e"
FONT_T = ("Georgia", 26, "bold")
FONT = ("Segoe UI", 10)
FONT_B = ("Segoe UI", 11, "bold")
FONT_S = ("Segoe UI", 9)


def _skin(folder, name):
    for base in (os.path.join(folder, "updater_skin"), getattr(sys, "_MEIPASS", ""),
                 os.path.join(getattr(sys, "_MEIPASS", ""), "updater_skin")):
        p = os.path.join(base, name)
        if base and os.path.exists(p):
            return p
    return None


def _mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


class UpdaterWindow(core.Events):
    def __init__(self, cfg):
        self.cfg = cfg
        i18n.set_lang(cfg["Lang"].strip().lower())
        r = self.root = tk.Tk()
        r.title("%s - %s" % (cfg["Title"], tr("upd_title")))
        r.overrideredirect(True)
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry("%dx%d+%d+%d" % (W, H, (sw - W) // 2, (sh - H) // 2))
        r.configure(bg=INK)
        ico = _skin(cfg["_dir"], "icon.ico")
        done = False
        if ico:
            try:
                r.iconbitmap(default=ico)
                done = True
            except Exception:  # noqa
                pass
        if not done and os.name == "nt" and getattr(sys, "frozen", False):
            try:                                   # sin .ico: el icono que trae el propio .exe
                from ..gui.winutil import _icon_from_exe
                r.after(20, lambda: _icon_from_exe(r))
            except Exception:  # noqa
                pass
        self.tx = []                 # (item del canvas, funcion que devuelve el texto) -> se retraducen
        self._status = (lambda: "", TXT)
        self._ver = lambda: ""
        c = self.c = tk.Canvas(r, width=W, height=H, highlightthickness=0, bd=0, bg=INK)
        c.pack()
        self._bg()
        self._chrome()
        self._news()
        self._bars()
        self._buttons()
        self.state = "busy"
        self.set_play(False)
        r.report_callback_exception = self.report_error
        r.after(10, self._taskbar_fix)
        r.after(150, self.start)

    # ------------------------------------------------------------ dibujo
    def _bg(self):
        c = self.c
        p = _skin(self.cfg["_dir"], "background.png")
        self.bg_img = None
        if p:
            try:
                self.bg_img = tk.PhotoImage(file=p)
                c.create_image(0, 0, image=self.bg_img, anchor="nw")
            except Exception:  # noqa
                self.bg_img = None
        if self.bg_img is None:               # fondo propio: cielo nocturno + bruma + montanas
            for y in range(0, H, 2):
                t = y / H
                col = _mix("#1b1440", "#06070d", t) if t < 0.75 else _mix("#06070d", "#140c07", (t - 0.75) / 0.25)
                c.create_rectangle(0, y, W, y + 2, fill=col, outline="")
            rnd = random.Random(7)
            for _ in range(140):
                x, y = rnd.randrange(W), rnd.randrange(int(H * 0.6))
                s = rnd.choice((1, 1, 1, 2))
                c.create_oval(x, y, x + s, y + s, fill=_mix("#ffffff", "#7a7fb0", rnd.random()), outline="")
            sky = _mix("#1b1440", "#06070d", 118 / H)            # color del cielo a la altura de la luna
            for i in range(30, 0, -1):                          # halo que se funde con el cielo
                c.create_oval(640 - 30 - i * 3, 118 - 30 - i * 3, 640 + 30 + i * 3, 118 + 30 + i * 3,
                              fill=_mix(sky, "#4a3f86", ((30 - i) / 30) ** 2 * 0.6), outline="")
            c.create_oval(610, 88, 670, 148, fill="#f3ead0", outline="")
            c.create_oval(624, 92, 680, 148, fill=_mix(sky, "#4a3f86", 0.58), outline="")   # luna creciente
            for layer, (base, col, amp) in enumerate(((330, "#191338", 55), (370, "#110d24", 45),
                                                       (410, "#0a0815", 35))):
                pts = [0, H]
                rnd2 = random.Random(layer + 3)
                for x in range(0, W + 40, 40):
                    pts += [x, base - amp * abs(math.sin(x / (90 + layer * 30))) - rnd2.randrange(18)]
                pts += [W, H]
                c.create_polygon(pts, fill=col, outline="")
        # titulo con brillo dorado
        title = self.cfg["Title"]
        for dx, dy, col in ((2, 2, "#000000"), (0, 0, GOLD)):
            c.create_text(40 + dx, 74 + dy, text=title.upper(), font=FONT_T, fill=col, anchor="w")
        c.create_line(42, 96, 42 + max(120, len(title) * 22), 96, fill=GOLD_D, width=2)

    def _chrome(self):
        c = self.c
        c.create_rectangle(0, 0, W, 30, fill="#000000", stipple="gray50", outline="", tags=("drag",))
        self._t(c.create_text(12, 15, text="", fill=MUTED, font=FONT_S, anchor="w", tags=("drag",)),
                lambda: "%s  •  %s" % (self.cfg["Title"], tr("upd_title")))
        self._lang_picker(W - 160)
        self._icon_btn(W - 52, "—", self.minimize)
        self._icon_btn(W - 26, "✕", self.close)
        c.create_rectangle(0, 0, W - 1, H - 1, outline=GOLD_D)
        c.tag_bind("drag", "<ButtonPress-1>", self._drag_start)
        c.tag_bind("drag", "<B1-Motion>", self._drag_move)

    def _icon_btn(self, x, glyph, cmd):
        c = self.c
        bg = c.create_rectangle(x - 12, 3, x + 12, 27, fill="", outline="")
        t = c.create_text(x, 15, text=glyph, fill=TXT, font=("Segoe UI", 10, "bold"))
        for item in (bg, t):
            c.tag_bind(item, "<Enter>", lambda e: c.itemconfig(bg, fill="#5a1f1f" if glyph == "✕" else "#2a2a3a"))
            c.tag_bind(item, "<Leave>", lambda e: c.itemconfig(bg, fill=""))
            c.tag_bind(item, "<Button-1>", lambda e: cmd())

    def _news(self):
        c = self.c
        x0, y0, x1, y1 = 40, 120, 470, 330
        c.create_rectangle(x0, y0, x1, y1, fill="#05060c", stipple="gray75", outline=GOLD_D)
        c.create_rectangle(x0, y0, x1, y0 + 26, fill="#000000", stipple="gray50", outline="")
        self._t(c.create_text(x0 + 10, y0 + 13, text="", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="w"),
                lambda: self.cfg["Title"].upper() + "  •  " + tr("upd_news").upper())
        self.news = tk.Text(self.root, bg="#0b0d18", fg=TXT, font=FONT, bd=0, wrap="word",
                            highlightthickness=0, padx=8, pady=6, cursor="arrow")
        c.create_window(x0 + 2, y0 + 28, window=self.news, anchor="nw", width=x1 - x0 - 4, height=y1 - y0 - 30)
        self.set_news("…")

    def set_news(self, text):
        self.news.config(state="normal")
        self.news.delete("1.0", "end")
        self.news.insert("1.0", text)
        self.news.config(state="disabled")

    def _bars(self):
        c = self.c
        self.bar = {}
        for key, y, label in (("file", 372, "upd_bar_file"), ("total", 408, "upd_bar_total")):
            self._t(c.create_text(40, y + 7, text="", fill=MUTED, font=FONT_S, anchor="w"),
                    lambda label=label: tr(label))
            x0, x1 = 100, 575
            c.create_rectangle(x0, y, x1, y + 14, fill="#07080f", outline=GOLD_D)
            fill = c.create_rectangle(x0 + 1, y + 1, x0 + 1, y + 13, fill=GOLD, outline="")
            shine = c.create_rectangle(x0 + 1, y + 1, x0 + 1, y + 5, fill="#f7e3a3", outline="")
            pct = c.create_text(x1 + 10, y + 7, text="0%", fill=TXT, font=FONT_S, anchor="w")
            self.bar[key] = (x0, x1, y, fill, shine, pct)
        self.status_id = c.create_text(40, 448, text="", fill=TXT, font=FONT_S, anchor="w", width=560)
        self.ver_id = c.create_text(W - 14, H - 12, text="", fill=MUTED, font=("Segoe UI", 8), anchor="e")

    def _set_bar(self, key, frac):
        frac = max(0.0, min(1.0, frac))
        x0, x1, y, fill, shine, pct = self.bar[key]
        x = x0 + 1 + (x1 - x0 - 2) * frac
        self.c.coords(fill, x0 + 1, y + 1, x, y + 13)
        self.c.coords(shine, x0 + 1, y + 1, x, y + 5)
        self.c.itemconfig(pct, text="%d%%" % int(frac * 100))

    def _button(self, x, y, w, h, textfn, cmd, primary):
        c = self.c
        tag = "btn_%d_%d" % (x, y)
        col, edge = ("#7a5a16", GOLD) if primary else ("#1d1f2e", "#5c6070")
        c.create_rectangle(x, y, x + w, y + h, fill=col, outline=edge, width=2, tags=(tag, tag + "_bg"))
        c.create_rectangle(x + 3, y + 3, x + w - 3, y + h // 2, fill=_mix(col, "#ffffff", 0.12), outline="",
                           tags=(tag, tag + "_hl"))
        self._t(c.create_text(x + w // 2, y + h // 2, text="", fill=TXT if not primary else "#fff4d0",
                              font=FONT_B, tags=(tag, tag + "_tx")), textfn)
        b = {"tag": tag, "col": col, "edge": edge, "cmd": cmd, "on": True}
        c.tag_bind(tag, "<Enter>", lambda e: b["on"] and c.itemconfig(tag + "_bg", fill=_mix(col, "#ffffff", 0.18)))
        c.tag_bind(tag, "<Leave>", lambda e: c.itemconfig(tag + "_bg", fill=col if b["on"] else "#2b2b30"))
        c.tag_bind(tag, "<Button-1>", lambda e: b["on"] and cmd())
        return b

    def _buttons(self):
        self.play = self._button(640, 362, 130, 46, lambda: tr("upd_play").upper(), self.do_play, True)
        self.exit = self._button(640, 418, 130, 34, lambda: tr("upd_exit"), self.close, False)
        self.retry_id = self.c.create_text(640, 340, text="", fill=GOLD, font=("Segoe UI", 9, "underline"),
                                           anchor="w", tags=("retry",))
        self.c.tag_bind("retry", "<Button-1>", lambda e: self.state != "busy" and self.start())

    # ------------------------------------------------------------ idioma
    def _t(self, item, fn):
        """Registra un texto del canvas que se vuelve a escribir al cambiar de idioma."""
        self.tx.append((item, fn))
        self.c.itemconfig(item, text=fn())
        return item

    def set_status(self, fn, color):
        self._status = (fn, color)
        self.c.itemconfig(self.status_id, text=fn(), fill=color)

    def set_ver(self, fn):
        self._ver = fn
        self.c.itemconfig(self.ver_id, text=fn())

    def _lang_picker(self, x):
        """ES · PT · EN en la barra de titulo."""
        c = self.c
        self.lang_items = {}
        for code, _name in i18n.LANGS:
            it = c.create_text(x, 15, text=code.upper(), font=("Segoe UI", 9, "bold"), fill=MUTED,
                               tags=("lang_" + code,))
            c.tag_bind("lang_" + code, "<Button-1>", lambda e, code=code: self.set_lang(code))
            c.tag_bind("lang_" + code, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind("lang_" + code, "<Leave>", lambda e: c.config(cursor=""))
            self.lang_items[code] = it
            x += 30
        self._paint_lang()

    def _paint_lang(self):
        for code, it in self.lang_items.items():
            self.c.itemconfig(it, fill=GOLD if code == i18n.current() else MUTED)

    def set_lang(self, code):
        if code == i18n.current():
            return
        i18n.set_lang(code)
        self.cfg["Lang"] = code
        try:
            from ..patch import write_ini_value
            write_ini_value(self.cfg["_path"], "Lang", code)       # se recuerda para la proxima vez
        except Exception:  # noqa
            pass
        self.retranslate()
        threading.Thread(target=self._load_news, daemon=True).start()

    def _load_news(self):
        """Baja las noticias en el idioma actual (se llama desde un hilo)."""
        lang = i18n.current()
        news = core.notice(self.cfg, lang)
        if lang == i18n.current():
            self._ui(self.set_news, news or "%s\n\n%s" % (self.cfg["Title"], self.cfg["Url"]))

    def retranslate(self):
        self.root.title("%s - %s" % (self.cfg["Title"], tr("upd_title")))
        for item, fn in self.tx:
            self.c.itemconfig(item, text=fn())
        fn, color = self._status
        self.c.itemconfig(self.status_id, text=fn(), fill=color)
        self.c.itemconfig(self.ver_id, text=self._ver())
        if getattr(self, "_retry_on", False):
            self.c.itemconfig(self.retry_id, text="↻ " + tr("upd_retry"))
        self._paint_lang()

    def set_play(self, on):
        b, c = self.play, self.c
        b["on"] = on
        c.itemconfig(b["tag"] + "_bg", fill=b["col"] if on else "#2b2b30", outline=b["edge"] if on else "#45454d")
        c.itemconfig(b["tag"] + "_hl", fill=_mix(b["col"], "#ffffff", 0.12) if on else "#333338")
        c.itemconfig(b["tag"] + "_tx", fill="#fff4d0" if on else "#77777f")

    # ------------------------------------------------------------ ventana sin bordes
    def _taskbar_fix(self):
        """Con overrideredirect Windows no muestra el boton en la barra de tareas: se lo devolvemos."""
        if os.name != "nt":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            style = (style & ~0x00000080) | 0x00040000      # quitar TOOLWINDOW, poner APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
            self.root.withdraw()
            self.root.after(10, self.root.deiconify)
        except Exception:  # noqa
            pass

    def _drag_start(self, e):
        self._dx, self._dy = e.x, e.y

    def _drag_move(self, e):
        self.root.geometry("+%d+%d" % (e.x_root - self._dx, e.y_root - self._dy))

    def minimize(self):
        r = self.root
        r.overrideredirect(False)
        r.iconify()

        def restore(_e):
            if r.state() == "normal":
                r.overrideredirect(True)
                r.unbind("<Map>")
                r.after(10, self._taskbar_fix)
        r.bind("<Map>", restore)

    def close(self):
        self.root.destroy()

    # ------------------------------------------------------------ eventos del core (desde un hilo)
    def _ui(self, fn, *a):
        try:
            self.root.after(0, fn, *a)
        except RuntimeError:
            pass

    def status(self, key, *args):
        self._ui(self.set_status, lambda: tr(key, *args), TXT)

    def file_progress(self, frac):
        self._ui(self._set_bar, "file", frac)

    def total_progress(self, frac):
        self._ui(self._set_bar, "total", frac)

    # ------------------------------------------------------------ flujo
    def start(self):
        self.state = "busy"
        self.set_play(False)
        self._retry_on = False
        self.c.itemconfig(self.retry_id, text="")
        self._set_bar("file", 0)
        self._set_bar("total", 0)
        self.status("upd_checking", self.cfg["Url"])
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        cfg = self.cfg
        cur = core.current_version(cfg["_dir"])
        self._load_news()
        try:
            srv = core.server_version(cfg)
            if srv is None:
                raise SystemExit(("upd_badini",))
            self._ui(self.set_ver, lambda: tr("upd_versions", cur, srv))
            final = core.run_update(cfg, self, cur, srv)
            if cfg.get("_restart"):
                self.status("upd_self_restart")
                if core.replace_self(cfg, cfg["_restart"]):
                    self._ui(self.close)
                    return
            self._ui(self.set_ver, lambda: tr("upd_versions", final, srv))
            key = "upd_uptodate" if final == cur else "upd_done"
            freed = cfg.get("_freed") or 0
            if freed:
                self._ui(self._finish, lambda: tr(key, final) + "  " + tr("upd_freed", core._h(freed)), False)
            else:
                self._ui(self._finish, lambda: tr(key, final), False)
        except (urllib.error.URLError, OSError, ValueError) as e:
            reason = str(getattr(e, "reason", None) or e)
            if isinstance(e, (urllib.error.URLError, ConnectionError, TimeoutError)):
                msg = lambda: tr("upd_conn_fail", cfg["Url"], "%s\n%s" % (reason, tr("upd_cfg_hint", core.CFG_NAME)))  # noqa: E731
            else:
                err = str(e)
                msg = lambda: tr("upd_err", err)  # noqa: E731
            self._ui(self._finish, msg, True)
        except SystemExit as e:
            code = e.code
            msg = (lambda: tr(*code)) if isinstance(code, tuple) else (lambda: tr("upd_err", code))
            self._ui(self._finish, msg, True)
        except Exception as e:  # noqa
            err = "%s: %s" % (type(e).__name__, e)
            self._ui(self._finish, lambda: tr("upd_err", err), True)

    def _finish(self, msg, error):
        self.state = "error" if error else "done"
        self.set_status(msg, RED if error else "#9be39b")
        if error:
            self._retry_on = True
            self.c.itemconfig(self.retry_id, text="↻ " + tr("upd_retry"))
        self.set_play(True)                  # con error igual se puede jugar con lo que hay
        if not error and self.cfg["AutoStart"].strip() == "1":
            self.root.after(800, self.do_play)

    def do_play(self):
        if self.state == "launching":
            return
        self.state = "launching"
        self.set_play(False)
        self.set_status(lambda: tr("upd_launching", self.cfg["Game"]), TXT)
        self.root.update_idletasks()
        try:
            core.launch_game(self.cfg)
        except SystemExit as e:
            code = e.code
            self._launch_error((lambda: tr(*code)) if isinstance(code, tuple) else (lambda: str(code)))
            return
        except Exception as e:  # noqa
            err = "%s: %s" % (type(e).__name__, e)
            self._launch_error(lambda: tr("upd_err", err))
            return
        self.root.after(1500, self.close)      # deja ver el mensaje y cierra

    def _launch_error(self, msg):
        core.log(self.cfg["_dir"], "ERROR al abrir: " + msg().replace("\n", " "))
        self.state = "done"
        self.set_play(True)
        self.set_status(msg, RED)

    def report_error(self, exc, val, tb):
        """Errores no previstos dentro de la ventana: se muestran y quedan en updater.log."""
        import traceback
        core.log(self.cfg["_dir"], "".join(traceback.format_exception(exc, val, tb)))
        try:
            err = "%s: %s" % (exc.__name__, val)
            self.set_status(lambda: tr("upd_err", err), RED)
            self.set_play(True)
        except Exception:  # noqa
            pass

    def mainloop(self):
        self.root.mainloop()


def main():
    folder = core.client_dir()
    if "--after-self-update" in sys.argv:          # el viejo todavia se esta cerrando
        import time
        time.sleep(1.0)
    core.cleanup_old(folder)
    cfg = core.load_config(folder)
    UpdaterWindow(cfg).mainloop()
