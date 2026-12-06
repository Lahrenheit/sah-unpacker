# -*- coding: utf-8 -*-
"""Ventana del updater, estilo "Teos" (como el updater de Asher, https://github.com/ashershaiya/shaiyaupdater):
arte de fondo a pantalla completa, barra superior con el estado del servidor (ONLINE / OFFLINE), ajustes
graficos (engranaje -> CONFIG.INI), idioma, minimizar y cerrar; a la izquierda titulo, descripcion, etiquetas,
botones Discord / Web y el panel de noticias (notice.txt) de nuestro updater; a la derecha accesos a Ranking,
Drops, Jefes, Registro, Donar; abajo estado, barras y el boton JUGAR. Login opcional (ApiUrl).
Todo se dibuja en un Canvas (sin imagenes del updater de Asher: el arte es propio o el de updater_skin).

Skin opcional (carpeta "updater_skin" junto al updater):
    background.png   fondo de 1000x620 (si no esta, se dibuja uno propio; si es mas chico se centra)
    logo.png         logo en lugar del titulo (PNG con transparencia, hasta ~420x110)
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

W, H = 1000, 620
TOP, BOT = 42, 80
INK = "#0b0c10"
PANEL = "#14151b"
LINE = "#2a2d36"
TXT = "#e8e8ea"
MUTED = "#8d92a0"
ORANGE = "#c4441a"
ORANGE_H = "#e0592a"
GREEN = "#44ff44"
RED = "#ff5e57"
FONT_T = ("Georgia", 32, "bold")
FONT = ("Segoe UI", 10)
FONT_B = ("Segoe UI", 11, "bold")
FONT_S = ("Segoe UI", 9)
FONT_SB = ("Segoe UI", 9, "bold")
STATUS_W = 560


def _fit_lines(text, width, maxlines, font=FONT_S):
    """Une los renglones con ' · ' y lo parte en lineas de hasta width px. Devuelve (texto, se_corto)."""
    import tkinter.font as tkfont
    f = tkfont.Font(font=font)
    joined = ""
    for x in (x.strip() for x in text.splitlines()):
        if x:
            joined += (" " if joined.endswith(":") else " · ") + x if joined else x
    words = joined.split(" ")
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w) if cur else w
        if cur and f.measure(cand) > width:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    if len(lines) <= maxlines:
        return "\n".join(lines), False
    last = lines[maxlines - 1]
    while last and f.measure(last + "…") > width:
        last = last[:-1]
    return "\n".join(lines[:maxlines - 1] + [last.rstrip(" ·") + "…"]), True
LINKS = (("Ranking", "🏆", "upd_ranking"), ("Drops", "📜", "upd_drops"), ("Bosses", "☠", "upd_bosses"),
         ("Register", "✚", "upd_register"), ("Donate", "♥", "upd_donate"))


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


def _open_url(url):
    import webbrowser
    try:
        webbrowser.open(url)
    except Exception:  # noqa
        pass


class UpdaterWindow(core.Events):
    def __init__(self, cfg):
        self.cfg = cfg
        i18n.set_lang(cfg["Lang"].strip().lower())
        # textos, enlaces e imagenes del launcher.ini del servidor (lo ultimo bajado; la 1a vez, si responde rapido)
        cached = core.launcher_cached(cfg)
        core.apply_launcher(cfg, cached if cached is not None else core.refresh_launcher(cfg, timeout=2))
        self.players = None
        r = self.root = tk.Tk()
        from .. import errlog
        errlog.setup("shaiya_updater")
        r.title("%s - %s" % (cfg["Title"], tr("upd_title")))
        r.overrideredirect(True)
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry("%dx%d+%d+%d" % (W, H, max(0, (sw - W) // 2), max(0, (sh - H) // 2)))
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
        self.user = None             # dict del login (userId, points, factionCountry)
        self.updated = False         # termino de actualizar (con o sin error)
        self.overlay = None
        self.online = None
        c = self.c = tk.Canvas(r, width=W, height=H, highlightthickness=0, bd=0, bg=INK)
        c.pack()
        self._bg()
        self._left()
        self._news()
        self._side_links()
        self._bottom()
        self._topbar()
        self.state = "busy"
        self.set_play(False)
        r.report_callback_exception = self.report_error
        r.after(10, self._taskbar_fix)
        r.after(150, self.start)
        if core.server_host(cfg):
            threading.Thread(target=self._poll_server, daemon=True).start()
        if cached is not None:
            threading.Thread(target=self._refresh_launcher, daemon=True).start()
        if cfg["ApiUrl"].strip():
            r.after(400, self._auto_login)

    # ------------------------------------------------------------ fondo
    def _bg(self):
        c = self.c
        p = self.cfg.get("_background") or _skin(self.cfg["_dir"], "background.png")
        self.bg_img = None
        if p:
            try:
                img = tk.PhotoImage(file=p)
                k = max(1, min(img.width() // W, img.height() // H))
                if k > 1:
                    img = img.subsample(k)
                elif img.width() < W or img.height() < H:          # imagen chica: se agranda (entera)
                    z = max(-(-W // max(1, img.width())), -(-H // max(1, img.height())))
                    if z <= 8:
                        img = img.zoom(z)
                self.bg_img = img
                c.create_image(W // 2, H // 2, image=self.bg_img)
            except Exception:  # noqa
                self.bg_img = None
        if self.bg_img is None:               # fondo propio: cielo nocturno + luna + montanas + brasas
            for y in range(0, H, 2):
                t = y / H
                col = _mix("#1c1430", "#07080d", t / 0.7) if t < 0.7 else _mix("#07080d", "#1b0b06", (t - 0.7) / 0.3)
                c.create_rectangle(0, y, W, y + 2, fill=col, outline="")
            rnd = random.Random(7)
            for _ in range(180):
                x, y = rnd.randrange(W), rnd.randrange(int(H * 0.55))
                s = rnd.choice((1, 1, 1, 2))
                c.create_oval(x, y, x + s, y + s, fill=_mix("#ffffff", "#7a7fb0", rnd.random()), outline="")
            mx, my = 760, 150
            sky = _mix("#1c1430", "#07080d", (my / H) / 0.7)
            for i in range(34, 0, -1):
                c.create_oval(mx - 34 - i * 3, my - 34 - i * 3, mx + 34 + i * 3, my + 34 + i * 3,
                              fill=_mix(sky, "#5a3f6e", ((34 - i) / 34) ** 2 * 0.55), outline="")
            c.create_oval(mx - 34, my - 34, mx + 34, my + 34, fill="#f3ead0", outline="")
            c.create_oval(mx - 18, my - 30, mx + 42, my + 34, fill=_mix(sky, "#5a3f6e", 0.55), outline="")
            for layer, (base, col, amp) in enumerate(((400, "#1d1430", 70), (450, "#140e22", 55),
                                                       (500, "#0b0812", 40))):
                pts = [0, H]
                rnd2 = random.Random(layer + 3)
                for x in range(0, W + 40, 40):
                    pts += [x, base - amp * abs(math.sin(x / (110 + layer * 35))) - rnd2.randrange(20)]
                pts += [W, H]
                c.create_polygon(pts, fill=col, outline="")
            rnd3 = random.Random(11)
            for _ in range(60):                                 # brasas
                x, y = rnd3.randrange(W), rnd3.randrange(int(H * 0.55), H - BOT)
                s = rnd3.choice((1, 2, 2, 3))
                c.create_oval(x, y, x + s, y + s, fill=_mix(ORANGE_H, "#ffd28a", rnd3.random()), outline="")
        # sombra a la izquierda para que se lea el texto
        for i in range(12):
            c.create_rectangle(0, TOP, 520 - i * 16, H - BOT, fill="#000000", stipple="gray12", outline="")

    # ------------------------------------------------------------ barra superior
    def _topbar(self):
        c = self.c
        c.create_rectangle(0, 0, W, TOP, fill="#07080b", stipple="gray75", outline="", tags=("drag",))
        c.create_line(0, TOP, W, TOP, fill=LINE)
        c.create_text(22, TOP // 2, text="⚔", fill=ORANGE_H, font=("Segoe UI Symbol", 14, "bold"), tags=("drag",))
        c.create_text(44, TOP // 2, text=" ".join(self.cfg["Title"].upper()), fill=TXT,
                      font=("Segoe UI", 11, "bold"), anchor="w", tags=("drag",))
        if self.cfg.get("_profiles"):
            bb = c.bbox(c.find_withtag("drag")[-1])
            px = (bb[2] + 18) if bb else 260
            self.prof_txt = c.create_text(px, TOP // 2, text="▾ " + (self.cfg.get("_profile") or tr("upd_main")),
                                          fill=ORANGE_H, font=FONT_SB, anchor="w", tags=("prof",))
            c.tag_bind("prof", "<Button-1>", lambda e: self.pick_profile())
            c.tag_bind("prof", "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind("prof", "<Leave>", lambda e: c.config(cursor=""))
        c.tag_bind("drag", "<ButtonPress-1>", self._drag_start)
        c.tag_bind("drag", "<B1-Motion>", self._drag_move)
        x = W - 22
        self._icon_btn(x, "✕", self.close, danger=True)
        x -= 36
        self._icon_btn(x, "—", self.minimize)
        x -= 36
        self._icon_btn(x, "⚙", self.open_settings)
        x -= 120
        self._lang_picker(x)
        x -= 20
        self.srv_dot = c.create_oval(0, 0, 0, 0, fill="", outline="")
        self.srv_txt = c.create_text(x, TOP // 2, text="", fill=MUTED, font=FONT_SB, anchor="e")
        self.srv_x = x
        if self.cfg["ApiUrl"].strip():
            self.login_txt = c.create_text(x - 130, TOP // 2, text="", fill=TXT, font=FONT_SB, anchor="e",
                                           tags=("login",))
            self.login_dot = c.create_oval(0, 0, 0, 0, fill="", outline="")
            c.tag_bind("login", "<Button-1>", lambda e: self.login_click())
            c.tag_bind("login", "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind("login", "<Leave>", lambda e: c.config(cursor=""))
            self._paint_login()

    def pick_profile(self):
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TXT, activebackground=ORANGE, activeforeground="#fff")
        cur = self.cfg.get("_profile") or ""
        for name in [""] + list(self.cfg["_profiles"]):
            label = name or tr("upd_main")
            m.add_command(label=("● " if name == cur else "   ") + label, command=lambda n=name: self.set_profile(n))
        m.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def set_profile(self, name):
        """Cambia de servidor: lo guarda en Profile= y vuelve a abrir el updater con esa configuracion."""
        if self.state == "busy" or name == (self.cfg.get("_profile") or ""):
            return
        from ..patch import write_ini_value
        write_ini_value(self.cfg["_path"], "Profile", name)
        core.log(self.cfg["_dir"], "servidor elegido: %s" % (name or "(principal)"))
        try:
            core.relaunch(self.cfg["_dir"])
        except OSError:
            return
        self.close()

    def _icon_btn(self, x, glyph, cmd, danger=False):
        c = self.c
        bg = c.create_rectangle(x - 16, 6, x + 16, TOP - 6, fill="", outline="")
        t = c.create_text(x, TOP // 2, text=glyph, fill=TXT, font=("Segoe UI Symbol", 11, "bold"))
        for item in (bg, t):
            c.tag_bind(item, "<Enter>", lambda e: c.itemconfig(bg, fill="#7a1f1f" if danger else "#2a2d36"))
            c.tag_bind(item, "<Leave>", lambda e: c.itemconfig(bg, fill=""))
            c.tag_bind(item, "<Button-1>", lambda e: cmd())

    def _refresh_launcher(self):
        """Baja el launcher.ini nuevo para la proxima vez; la noticia corta se cambia ya."""
        vals = core.refresh_launcher(self.cfg)
        if vals is not None and vals.get("News", "") != self.cfg.get("News", ""):
            self.cfg["News"] = vals.get("News", "")
            self._ui(lambda: self.set_news(getattr(self, "_news_text", "")))

    def _set_online(self, on, players=None):
        self.online = on
        self.players = players if on else None
        c, x, y = self.c, self.srv_x, TOP // 2
        txt = tr("upd_online") if on else tr("upd_offline")
        if on and players is not None:
            txt += "  ·  " + tr("upd_players", players)
        c.itemconfig(self.srv_txt, text=txt, fill="#88ff88" if on else "#ff8888")
        bb = c.bbox(self.srv_txt)
        dx = bb[0] - 12 if bb else x - 70
        c.coords(self.srv_dot, dx - 4, y - 4, dx + 4, y + 4)
        c.itemconfig(self.srv_dot, fill=GREEN if on else "#ff4444")
        if hasattr(self, "login_txt"):            # que el login no quede encima del texto del servidor
            c.coords(self.login_txt, min(x - 130, dx - 26), y)
            self._paint_login()

    def _poll_server(self):
        import time
        while True:
            on = core.server_online(core.server_host(self.cfg), self.cfg["ServerPort"])
            st = core.server_status(self.cfg) if on else None
            self._ui(self._set_online, on, st["online"] if st else None)
            time.sleep(30)

    # ------------------------------------------------------------ izquierda: titulo, descripcion, etiquetas
    def _left(self):
        c = self.c
        x, y = 44, TOP + 52
        p = self.cfg.get("_logo") or _skin(self.cfg["_dir"], "logo.png")
        self.logo = None
        if p:
            try:
                self.logo = tk.PhotoImage(file=p)
                c.create_image(x, y - 20, image=self.logo, anchor="nw")
                y += self.logo.height() - 10
            except Exception:  # noqa
                self.logo = None
        if self.logo is None:
            title = self.cfg["Title"]
            for dx, dy, col in ((2, 2, "#000000"), (0, 0, "#f1ece0")):
                c.create_text(x + dx, y + dy, text=title, font=FONT_T, fill=col, anchor="w")
            c.create_line(x + 2, y + 30, x + 2 + max(120, len(title) * 26), y + 30, fill=ORANGE, width=2)
            y += 54
        desc = self.cfg["Description"].strip()
        if desc:
            it = c.create_text(x, y, text=desc, fill="#d6d6dc", font=FONT, anchor="nw", width=430)
            bb = c.bbox(it)
            y = (bb[3] if bb else y) + 12
        tags = [t.strip() for t in self.cfg["Tags"].split(",") if t.strip()]
        tx = x
        for t in tags:
            it = c.create_text(tx + 9, y + 11, text=t, fill="#e4e4e8", font=FONT_S, anchor="w")
            bb = c.bbox(it)
            c.create_rectangle(tx, y, bb[2] + 9, y + 22, outline="#6b707c")
            tx = bb[2] + 18
        if tags:
            y += 34
        bx = x
        for key, glyph, label in (("Discord", "◉", "upd_discord"), ("Website", "🌐", "upd_website")):
            url = self.cfg[key].strip()
            if not url:
                continue
            bx = self._outline_btn(bx, y, glyph, label, lambda u=url: _open_url(u)) + 10
        if bx != x:
            y += 52
        self.news_y = max(y, TOP + 200)

    def _outline_btn(self, x, y, glyph, label, cmd):
        c = self.c
        tag = "ob_%d_%d" % (x, y)
        t = self._t(c.create_text(x + 36, y + 20, text="", fill=TXT, font=FONT_B, anchor="w", tags=(tag,)),
                    lambda: tr(label).upper())
        bb = c.bbox(t)
        w = max(150, bb[2] - x + 16)
        c.create_text(x + 18, y + 20, text=glyph, fill=TXT, font=("Segoe UI Symbol", 12), tags=(tag,))
        r = c.create_rectangle(x, y, x + w, y + 40, outline="#d8d8de", width=1, tags=(tag,))
        c.tag_lower(r, t)
        c.tag_bind(tag, "<Enter>", lambda e: (c.itemconfig(r, outline=ORANGE_H), c.config(cursor="hand2")))
        c.tag_bind(tag, "<Leave>", lambda e: (c.itemconfig(r, outline="#d8d8de"), c.config(cursor="")))
        c.tag_bind(tag, "<Button-1>", lambda e: cmd())
        return x + w

    # ------------------------------------------------------------ noticias (notice.txt del servidor)
    def _news(self):
        c = self.c
        x0, y0, x1, y1 = 44, self.news_y, 500, H - BOT - 22
        if y1 - y0 < 90:
            y0 = y1 - 90
        c.create_rectangle(x0, y0, x1, y1, fill="#07080c", stipple="gray75", outline=LINE)
        c.create_rectangle(x0, y0, x0 + 3, y0 + 26, fill=ORANGE, outline="")
        self._t(c.create_text(x0 + 12, y0 + 13, text="", fill=TXT, font=FONT_SB, anchor="w"),
                lambda: tr("upd_news").upper())
        self.news = tk.Text(self.root, bg="#0d0e13", fg=TXT, font=FONT, bd=0, wrap="word",
                            highlightthickness=0, padx=10, pady=6, cursor="arrow")
        c.create_window(x0 + 1, y0 + 27, window=self.news, anchor="nw", width=x1 - x0 - 2, height=y1 - y0 - 28)
        self.set_news("…")

    def set_news(self, text):
        self._news_text = text
        notes = getattr(self, "_notes_text", "")
        if notes:
            text = notes + ("\n\n" + text if text and text != "…" else "")
        head = self.cfg.get("News", "").replace("\\n", "\n").strip()
        if head:
            text = head + ("\n\n" + text if text and text != "…" else "")
        self.news.config(state="normal")
        self.news.delete("1.0", "end")
        self.news.insert("1.0", text)
        self.news.config(state="disabled")

    # ------------------------------------------------------------ derecha: accesos (Ranking, Drops...)
    def _side_links(self):
        c = self.c
        x, y = W - 44, TOP + 230
        for key, glyph, label in LINKS:
            url = self.cfg[key].strip()
            if not url:
                continue
            tag = "sl_" + key
            r = c.create_rectangle(x - 17, y - 17, x + 17, y + 17, fill="#0d0e13", outline="#6b707c", tags=(tag,))
            c.create_text(x, y, text=glyph, fill=TXT, font=("Segoe UI Symbol", 12), tags=(tag,))
            tip = c.create_text(x - 26, y, text="", fill=TXT, font=FONT_SB, anchor="e")

            def enter(e, r=r, tip=tip, label=label):
                c.itemconfig(r, outline=ORANGE_H)
                c.itemconfig(tip, text=tr(label))
                c.config(cursor="hand2")

            def leave(e, r=r, tip=tip):
                c.itemconfig(r, outline="#6b707c")
                c.itemconfig(tip, text="")
                c.config(cursor="")
            c.tag_bind(tag, "<Enter>", enter)
            c.tag_bind(tag, "<Leave>", leave)
            c.tag_bind(tag, "<Button-1>", lambda e, u=url: _open_url(u))
            y += 46

    # ------------------------------------------------------------ abajo: estado, barras y JUGAR
    def _bottom(self):
        c = self.c
        y0 = H - BOT
        c.create_rectangle(0, y0, W, H, fill="#08090c", outline="")
        c.create_line(0, y0, W, y0, fill=LINE)
        c.create_rectangle(0, 0, W - 1, H - 1, outline="#1e2028")
        self.ver_id = c.create_text(20, y0 + 26, text="", fill=MUTED, font=("Segoe UI", 8), anchor="w")
        self.status_id = c.create_text(W // 2 - 20, y0 + 22, text="", fill=TXT, font=FONT_S, width=STATUS_W)
        self._status_full = ""
        c.tag_bind(self.status_id, "<Button-1>", lambda e: self._status_details())
        c.tag_bind(self.status_id, "<Enter>",
                   lambda e: self._status_full and c.config(cursor="hand2"))
        c.tag_bind(self.status_id, "<Leave>", lambda e: c.config(cursor=""))
        self.bar = {}
        bx0, bx1 = 220, W - 260
        for key, y, h, col in (("total", y0 + 42, 9, ORANGE), ("file", y0 + 56, 4, "#9a9fad")):
            c.create_rectangle(bx0, y, bx1, y + h, fill="#24262e", outline="")
            fill = c.create_rectangle(bx0, y, bx0, y + h, fill=col, outline="")
            self.bar[key] = (bx0, bx1, y, h, fill)
        self.pct_id = c.create_text(bx1 + 8, y0 + 46, text="", fill=MUTED, font=FONT_S, anchor="w")
        self.retry_id = c.create_text(20, y0 + 52, text="", fill=ORANGE_H, font=("Segoe UI", 9, "underline"),
                                      anchor="w", tags=("retry",))
        c.tag_bind("retry", "<Button-1>", lambda e: self.state != "busy" and self.start())
        self.pause_id = c.create_text(20, y0 + 52, text="", fill=ORANGE_H, font=("Segoe UI", 9, "underline"),
                                      anchor="w", tags=("pause",))
        c.tag_bind("pause", "<Button-1>", lambda e: self.toggle_pause())
        self.req_id = c.create_text(20, y0 + 52, text="", fill="#ffb347", font=("Segoe UI", 9, "underline"),
                                    anchor="w", tags=("req",))
        c.tag_bind("req", "<Button-1>", lambda e: self._req_click())
        self._req, self._install = [], None
        x0, x1 = W - 200, W - 24
        tag = "play"
        self.play_bg = c.create_rectangle(x0, y0 + 14, x1, y0 + 64, fill=ORANGE, outline="", tags=(tag,))
        self.play_tx = c.create_text((x0 + x1) // 2, y0 + 39, text="", fill="#ffffff",
                                     font=("Segoe UI", 15, "bold"), tags=(tag,))
        self.play_on = False
        c.tag_bind(tag, "<Enter>", lambda e: self.play_on and c.itemconfig(self.play_bg, fill=ORANGE_H))
        c.tag_bind(tag, "<Leave>", lambda e: c.itemconfig(self.play_bg, fill=ORANGE if self.play_on else "#4a2a20"))
        c.tag_bind(tag, "<Button-1>", lambda e: self.play_on and self.do_play())

    def _set_bar(self, key, frac):
        frac = max(0.0, min(1.0, frac))
        x0, x1, y, h, fill = self.bar[key]
        self.c.coords(fill, x0, y, x0 + (x1 - x0) * frac, y + h)
        if key == "total":
            self.c.itemconfig(self.pct_id, text="%d%%" % int(frac * 100))

    def _play_text(self):
        if self.need_login():
            return tr("upd_login_req")
        return tr("upd_play").upper()

    def need_login(self):
        return bool(self.cfg["ApiUrl"].strip()) and self.cfg["LoginRequired"].strip() == "1" and self.user is None

    def set_play(self, on):
        """on = el updater permite jugar; ademas puede hacer falta el login."""
        self._play_wanted = on
        on = on and not self.need_login()
        self.play_on = on
        self.c.itemconfig(self.play_bg, fill=ORANGE if on else "#4a2a20")
        self.c.itemconfig(self.play_tx, text=self._play_text(), fill="#ffffff" if on else "#9a7a70",
                          font=("Segoe UI", 15 if not self.need_login() else 10, "bold"))

    # ------------------------------------------------------------ textos e idioma
    def _t(self, item, fn):
        """Registra un texto del canvas que se vuelve a escribir al cambiar de idioma."""
        self.tx.append((item, fn))
        self.c.itemconfig(item, text=fn())
        return item

    def set_status(self, fn, color):
        self._status = (fn, color)
        self._show_status(fn(), color)

    def _show_status(self, text, color):
        """El estado entra en 2 lineas sobre las barras; si es mas largo se corta y un clic muestra todo."""
        short, cut = _fit_lines(text, STATUS_W, 2)
        self._status_full = text if cut else ""
        if cut:
            short += "  (" + tr("upd_details") + ")"
            short, _ = _fit_lines(short, STATUS_W, 2)
        self.c.itemconfig(self.status_id, text=short, fill=color)

    def _status_details(self):
        if self._status_full:
            from tkinter import messagebox
            messagebox.showinfo(self.cfg["Title"], self._status_full, parent=self.root)

    def set_ver(self, fn):
        self._ver = fn
        self.c.itemconfig(self.ver_id, text=fn())

    def _lang_picker(self, x):
        """ES · PT · EN en la barra de arriba."""
        c = self.c
        self.lang_items = {}
        for code, _name in i18n.LANGS:
            it = c.create_text(x, TOP // 2, text=code.upper(), font=FONT_SB, fill=MUTED, tags=("lang_" + code,))
            c.tag_bind("lang_" + code, "<Button-1>", lambda e, code=code: self.set_lang(code))
            c.tag_bind("lang_" + code, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind("lang_" + code, "<Leave>", lambda e: c.config(cursor=""))
            self.lang_items[code] = it
            x += 30
        self._paint_lang()

    def _paint_lang(self):
        for code, it in self.lang_items.items():
            self.c.itemconfig(it, fill=ORANGE_H if code == i18n.current() else MUTED)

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
        self._show_status(fn(), color)
        self.c.itemconfig(self.ver_id, text=self._ver())
        if getattr(self, "_retry_on", False):
            self.c.itemconfig(self.retry_id, text="↻ " + tr("upd_retry"))
        if self.online is not None:
            self._set_online(self.online, self.players)
        self._paint_lang()
        self._paint_login()
        self.set_play(getattr(self, "_play_wanted", False))
        if self.overlay is not None:
            self.close_overlay()

    # ------------------------------------------------------------ ventanas superpuestas (ajustes, login)
    def _overlay(self, title, w, h):
        self.close_overlay()
        c = self.c
        dim = c.create_rectangle(0, TOP + 1, W, H, fill="#000000", stipple="gray50", outline="", tags=("dim",))
        c.tag_bind("dim", "<Button-1>", lambda e: "break")
        f = tk.Frame(self.root, bg=PANEL, highlightthickness=1, highlightbackground="#2e3038")
        win = c.create_window(W // 2, (H + TOP) // 2, window=f, width=w, height=h)
        head = tk.Frame(f, bg=PANEL)
        head.pack(fill="x", padx=20, pady=(14, 8))
        tk.Label(head, text=title.upper(), bg=PANEL, fg=TXT, font=FONT_B).pack(side="left")
        x = tk.Label(head, text="✕", bg=PANEL, fg=TXT, font=("Segoe UI Symbol", 12), cursor="hand2")
        x.pack(side="right")
        x.bind("<Button-1>", lambda e: self.close_overlay())
        tk.Frame(f, bg="#2a2c34", height=1).pack(fill="x")
        self.overlay = (dim, win, f)
        return f

    def close_overlay(self):
        if self.overlay is None:
            return
        dim, win, f = self.overlay
        self.c.delete(dim)
        self.c.delete(win)
        f.destroy()
        self.overlay = None

    def _orange_btn(self, parent, text, cmd):
        b = tk.Label(parent, text=text.upper(), bg=ORANGE, fg="#ffffff", font=FONT_SB, padx=26, pady=7,
                     cursor="hand2")
        b.bind("<Enter>", lambda e: b.config(bg=ORANGE_H))
        b.bind("<Leave>", lambda e: b.config(bg=ORANGE))
        b.bind("<Button-1>", lambda e: cmd())
        return b

    def open_settings(self):
        """Ajustes graficos (como el engranaje del updater de Asher): pantalla completa y resolucion,
        escritos en el CONFIG.INI del juego."""
        f = self._overlay(tr("upd_settings"), 640, 470)
        tab = tk.Frame(f, bg=PANEL)
        tab.pack(fill="x", padx=0, pady=(14, 8))
        tk.Label(tab, text="  " + tr("upd_graphics").upper() + "  ", bg="#24262f", fg=TXT, font=FONT_SB,
                 pady=8).pack(side="left", padx=(20, 0))
        tk.Frame(tab, bg=ORANGE_H, width=3).pack(side="left", fill="y")
        fs, w, h = core.game_settings(self.cfg)
        self.v_fs = tk.BooleanVar(value=fs)
        self.v_res = tk.StringVar(value="%dx%d" % (w, h))
        box = tk.Frame(f, bg="#1b1c22")
        box.pack(fill="x", padx=20, pady=(6, 4))
        tk.Checkbutton(box, text=tr("upd_fullscreen"), variable=self.v_fs, bg="#1b1c22", fg=TXT,
                       selectcolor="#2a2c34", activebackground="#1b1c22", activeforeground=TXT, font=FONT,
                       bd=0, highlightthickness=0).pack(anchor="w", padx=14, pady=8)
        grid = tk.Frame(f, bg="#1b1c22")
        grid.pack(fill="x", padx=20, pady=4)
        res = [r.strip() for r in self.cfg["Resolutions"].split(",") if "x" in r]
        if self.v_res.get() not in res:
            res.append(self.v_res.get())
        for i, r in enumerate(res):
            tk.Radiobutton(grid, text=r.replace("x", " x "), value=r, variable=self.v_res, bg="#1b1c22", fg=TXT,
                           selectcolor="#2a2c34", activebackground="#1b1c22", activeforeground=TXT, font=FONT,
                           bd=0, highlightthickness=0).grid(row=i // 3, column=i % 3, sticky="w", padx=14, pady=5)
        for col in range(3):
            grid.columnconfigure(col, weight=1)
        dl = tk.Frame(f, bg="#1b1c22")
        dl.pack(fill="x", padx=20, pady=(8, 4))
        tk.Label(dl, text=tr("upd_limit"), bg="#1b1c22", fg=TXT, font=FONT).pack(side="left", padx=(14, 6), pady=8)
        self.v_limit = tk.StringVar(value=self.cfg.get("MaxSpeedKB", "0"))
        tk.Entry(dl, textvariable=self.v_limit, width=8, bg="#0d0e13", fg=TXT, insertbackground=TXT, relief="flat",
                 font=FONT).pack(side="left")
        rp = tk.Label(dl, text="🛠 " + tr("upd_repair"), bg="#1b1c22", fg=ORANGE_H, font=("Segoe UI", 9, "underline"),
                      cursor="hand2")
        rp.pack(side="right", padx=14)
        rp.bind("<Button-1>", lambda e: (self.close_overlay(), self.do_repair()))
        bottom = tk.Frame(f, bg=PANEL)
        bottom.pack(side="bottom", fill="x", padx=20, pady=14)
        self.set_msg = tk.Label(bottom, text=os.path.join(self.cfg["ConfigIni"]), bg=PANEL, fg=MUTED, font=FONT_S)
        self.set_msg.pack(side="left")
        self._orange_btn(bottom, tr("upd_save"), self.save_settings).pack(side="right")

    def save_settings(self):
        try:
            w, h = (int(x) for x in self.v_res.get().split("x"))
            kb = max(0, int(float(self.v_limit.get().strip() or 0)))
            from ..patch import write_ini_value
            write_ini_value(self.cfg["_path"], "MaxSpeedKB", kb)
            self.cfg["MaxSpeedKB"] = str(kb)
            core.CTL.limit = kb * 1024
            p = core.save_game_settings(self.cfg, self.v_fs.get(), w, h)
        except (OSError, ValueError) as e:
            self.set_msg.config(text=str(e), fg=RED)
            return
        core.log(self.cfg["_dir"], "ajustes: %s fullscreen=%s %dx%d" % (p, self.v_fs.get(), w, h))
        self.close_overlay()
        self.set_status(lambda: tr("upd_saved_cfg", os.path.basename(p)), "#9be39b")

    # ------------------------------------------------------------ login opcional (API como el de Asher)
    def _paint_login(self):
        if not self.cfg["ApiUrl"].strip():
            return
        c = self.c
        u = self.user
        if u is None:
            c.itemconfig(self.login_txt, text="👤 " + tr("upd_login").upper(), fill=TXT)
            c.coords(self.login_dot, 0, 0, 0, 0)
        else:
            c.itemconfig(self.login_txt, text="%s  ·  %s %s  ▾" % (u.get("userId", ""), u.get("points", 0),
                                                                  tr("upd_points")), fill=TXT)
            bb = c.bbox(self.login_txt)
            fc = u.get("factionCountry", 2)
            if bb and fc in (0, 1):
                y = TOP // 2
                c.coords(self.login_dot, bb[0] - 14, y - 5, bb[0] - 4, y + 5)
                c.itemconfig(self.login_dot, fill="#6fb6ff" if fc == 0 else "#ff6060", outline="")
            else:
                c.coords(self.login_dot, 0, 0, 0, 0)

    def login_click(self):
        if self.user is None:
            self.open_login()
            return
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TXT, activebackground=ORANGE, activeforeground="#fff")
        if self.cfg["UserPanel"].strip():
            m.add_command(label=tr("upd_userpanel"), command=lambda: _open_url(self.cfg["UserPanel"].strip()))
        if self.cfg["Donate"].strip():
            m.add_command(label=tr("upd_donate"), command=lambda: _open_url(self.cfg["Donate"].strip()))
        m.add_command(label=tr("upd_logout"), command=self.logout)
        m.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def open_login(self):
        f = self._overlay(tr("upd_login"), 420, 330)
        body = tk.Frame(f, bg=PANEL)
        body.pack(fill="both", expand=True, padx=26, pady=12)
        E = dict(bg="#0d0e13", fg=TXT, insertbackground=TXT, relief="flat", font=("Segoe UI", 11),
                 highlightthickness=1, highlightbackground="#2e3038", highlightcolor=ORANGE)
        tk.Label(body, text=tr("upd_user"), bg=PANEL, fg=MUTED, font=FONT_S).pack(anchor="w")
        self.v_user = tk.Entry(body, **E)
        self.v_user.pack(fill="x", ipady=5, pady=(2, 10))
        tk.Label(body, text=tr("upd_pass"), bg=PANEL, fg=MUTED, font=FONT_S).pack(anchor="w")
        self.v_pass = tk.Entry(body, show="•", **E)
        self.v_pass.pack(fill="x", ipady=5, pady=(2, 8))
        self.v_pass.bind("<Return>", lambda e: self.do_login())
        self.v_keep = tk.BooleanVar(value=False)
        if os.name == "nt":
            tk.Checkbutton(body, text=tr("upd_remember"), variable=self.v_keep, bg=PANEL, fg=TXT,
                           selectcolor="#2a2c34", activebackground=PANEL, activeforeground=TXT, font=FONT_S,
                           bd=0, highlightthickness=0).pack(anchor="w")
        self.login_msg = tk.Label(body, text="", bg=PANEL, fg=RED, font=FONT_S, wraplength=360, justify="left")
        self.login_msg.pack(anchor="w", pady=4)
        row = tk.Frame(body, bg=PANEL)
        row.pack(fill="x", side="bottom")
        if self.cfg["Register"].strip():
            lk = tk.Label(row, text=tr("upd_register"), bg=PANEL, fg=ORANGE_H, font=("Segoe UI", 9, "underline"),
                          cursor="hand2")
            lk.pack(side="left")
            lk.bind("<Button-1>", lambda e: _open_url(self.cfg["Register"].strip()))
        self.login_btn = self._orange_btn(row, tr("upd_enter"), self.do_login)
        self.login_btn.pack(side="right")
        self.v_user.focus_set()

    def do_login(self):
        user, pw = self.v_user.get().strip(), self.v_pass.get()
        if not user or not pw:
            self.login_msg.config(text=tr("upd_login_empty"))
            return
        keep = self.v_keep.get()
        self.login_msg.config(text="…", fg=MUTED)
        threading.Thread(target=self._login_work, args=(user, pw, keep, True), daemon=True).start()

    def _login_work(self, user, pw, keep, show_errors):
        try:
            r = core.api_login(self.cfg, user, pw)
        except Exception as e:  # noqa
            err = "%s" % (getattr(e, "reason", None) or e)
            if show_errors:
                self._ui(self._login_failed, tr("upd_login_err", err))
            return
        if not r.get("success"):
            if show_errors:
                self._ui(self._login_failed, r.get("message") or tr("upd_login_fail"))
            else:
                core.clear_session(self.cfg["_dir"])
            return
        if keep:
            core.save_session(self.cfg["_dir"], user, pw)
        self._ui(self._logged_in, r)

    def _login_failed(self, msg):
        if self.overlay is not None and getattr(self, "login_msg", None) is not None:
            try:
                self.login_msg.config(text=msg, fg=RED)
            except tk.TclError:
                pass

    def _logged_in(self, r):
        self.user = {"userId": r.get("userId") or "", "points": r.get("points", 0),
                     "factionCountry": r.get("factionCountry", 2)}
        self.close_overlay()
        self._paint_login()
        self.set_play(getattr(self, "_play_wanted", False))

    def _auto_login(self):
        s = core.load_session(self.cfg["_dir"])
        if s:
            threading.Thread(target=self._login_work, args=(s[0], s[1], False, False), daemon=True).start()

    def logout(self):
        self.user = None
        core.clear_session(self.cfg["_dir"])
        self._paint_login()
        self.set_play(getattr(self, "_play_wanted", False))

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
    def toggle_pause(self):
        if self.state != "busy":
            return
        if core.CTL.paused.is_set():
            core.CTL.paused.clear()
        else:
            core.CTL.paused.set()
        self._paint_pause()

    def _paint_pause(self):
        if self.state != "busy":
            self.c.itemconfig(self.pause_id, text="")
            return
        self.c.itemconfig(self.pause_id, text=("▶ " + tr("upd_resume")) if core.CTL.paused.is_set()
                          else ("⏸ " + tr("upd_pause")))

    def start(self):
        self.state = "busy"
        self.set_play(False)
        self._retry_on = False
        self.c.itemconfig(self.retry_id, text="")
        try:
            core.CTL.limit = max(0, int(float(self.cfg.get("MaxSpeedKB", "0") or 0) * 1024))
        except ValueError:
            core.CTL.limit = 0
        core.CTL.paused.clear()
        self._paint_pause()
        self._set_bar("file", 0)
        self._set_bar("total", 0)
        self.c.itemconfig(self.req_id, text="")
        if core.game_running():                  # data.sah esta en uso: no se puede actualizar
            self._finish(lambda: tr("upd_game_running"), True)
            return
        if not os.path.exists(os.path.join(self.cfg["_dir"], self.cfg["Data"])):
            self.status("upd_in_check")
            threading.Thread(target=self._check_install, daemon=True).start()
            return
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

    def do_repair(self):
        if self.state == "busy":
            return
        self.state = "busy"
        self.set_play(False)
        self._retry_on = False
        self.c.itemconfig(self.retry_id, text="")
        core.CTL.paused.clear()
        self._paint_pause()
        self._set_bar("file", 0)
        self._set_bar("total", 0)
        if core.game_running():
            self._finish(lambda: tr("upd_game_running"), True)
            return

        def work():
            try:
                n = core.run_repair(self.cfg, self)
            except SystemExit as e:
                code = e.code
                msg = (lambda: tr(*code)) if isinstance(code, tuple) else (lambda: tr("upd_err", code))
                self._ui(self._finish, msg, True)
                return
            except Exception as e:  # noqa
                err = "%s: %s" % (type(e).__name__, getattr(e, "reason", None) or e)
                self._ui(self._finish, lambda: tr("upd_err", err), True)
                return
            if self.cfg.get("_restart") and core.replace_self(self.cfg, self.cfg["_restart"]):
                self._ui(self.close)
                return
            self._ui(lambda: (self.set_status(lambda: tr("upd_rp_done", n) if n else tr("upd_rp_ok"), "#9be39b"),
                              self.root.after(1500, self.start)))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ instalar desde cero / requisitos
    def _check_install(self):
        """No hay data.sah: si el servidor tiene la lista de reparacion, se ofrece instalar el cliente."""
        try:
            listing = core.repair_list(self.cfg)
        except Exception:  # noqa
            listing = None
        self._load_news()
        if not listing:
            self._ui(self._finish, lambda: tr("upd_nodata", self.cfg["Data"]), True)
            return
        size = core._h(sum(r[2] for r in listing[1]))
        self._install = listing

        def show():
            self.state = "install"
            self._paint_pause()
            self.set_status(lambda: tr("upd_in_offer", size), TXT)
            self.c.itemconfig(self.req_id, text="⬇ " + tr("upd_in_btn", size))
        self._ui(show)

    def do_install(self):
        listing, self._install = self._install, None
        if listing is None or self.state == "busy":
            return
        self.state = "busy"
        self.c.itemconfig(self.req_id, text="")
        core.CTL.paused.clear()
        self._paint_pause()

        def work():
            try:
                n = core.run_install(self.cfg, self, listing)
            except SystemExit as e:
                code = e.code
                msg = (lambda: tr(*code)) if isinstance(code, tuple) else (lambda: tr("upd_err", code))
                self._ui(self._finish, msg, True)
                return
            except Exception as e:  # noqa
                err = "%s: %s" % (type(e).__name__, getattr(e, "reason", None) or e)
                self._ui(self._finish, lambda: tr("upd_err", err), True)
                return
            self._ui(lambda: (self.set_status(lambda: tr("upd_in_done", n), "#9be39b"),
                              self.root.after(1200, self.start)))
        threading.Thread(target=work, daemon=True).start()

    def _req_click(self):
        if self._install is not None:
            self.do_install()
        elif self._req:
            _open_url(self._req[0][1])
            if len({u for _n, u in self._req}) > 1:
                self.root.after(800, lambda: _open_url(self._req[-1][1]))

    def _check_req(self):
        try:
            self._req = core.check_requirements(self.cfg)
        except Exception:  # noqa
            self._req = []
        if self._req and self.state != "busy":
            self.c.itemconfig(self.req_id, text="⚠ " + tr("upd_req", ", ".join(n for n, _u in self._req[:4])))

    def _finish(self, msg, error):
        self.state = "error" if error else "done"
        self.updated = True
        core.CTL.paused.clear()
        self._paint_pause()
        self.set_status(msg, RED if error else "#9be39b")
        if not error:
            self._check_req()
        notes = self.cfg.get("_notes") or []
        if notes:
            self._notes_text = "\n\n".join("%s\n%s" % (tr("upd_notes_head", n), txt) for n, txt in notes)
            self.set_news(getattr(self, "_news_text", ""))
        self._notify(msg(), error)
        if error:
            self._retry_on = True
            self.c.itemconfig(self.retry_id, text="↻ " + tr("upd_retry"))
        self.set_play(True)                  # con error igual se puede jugar con lo que hay
        if not error and self.cfg["AutoStart"].strip() == "1" and not self.need_login():
            self.root.after(800, self.do_play)

    def _notify(self, text, error):
        """Si la ventana esta minimizada o en segundo plano: titila en la barra de tareas y avisa con un globo."""
        if os.name != "nt":
            return
        try:
            r = self.root
            if r.state() != "iconic" and r.focus_displayof() is not None:
                return
            import ctypes
            from ctypes import wintypes
            hwnd = ctypes.windll.user32.GetParent(r.winfo_id()) or r.winfo_id()

            class FLASHWINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                            ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
            fi = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x3 | 0xC, 0, 0)   # titila hasta que lo abran
            ctypes.windll.user32.FlashWindowEx(ctypes.byref(fi))
            self._balloon(hwnd, self.cfg["Title"], text.split("\n")[0][:200], error)
        except Exception:  # noqa
            pass

    def _balloon(self, hwnd, title, text, error):
        """Globo de notificacion de Windows (icono temporal en la bandeja que se saca a los 10 s)."""
        import ctypes
        from ctypes import wintypes

        class NOTIFYICONDATA(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                        ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                        ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD),
                        ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                        ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64),
                        ("dwInfoFlags", wintypes.DWORD)]
        user32, shell = ctypes.windll.user32, ctypes.windll.shell32
        icon = user32.SendMessageW(hwnd, 0x7F, 0, 0) or user32.LoadIconW(None, 32512)   # WM_GETICON / IDI_APP
        nid = NOTIFYICONDATA()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        nid.hWnd, nid.uID = hwnd, 4242
        nid.uFlags = 0x2 | 0x4 | 0x10                     # ICON | TIP | INFO
        nid.hIcon = icon
        nid.szTip = title[:127]
        nid.szInfo = text[:255]
        nid.szInfoTitle = title[:63]
        nid.dwInfoFlags = 0x3 if error else 0x1           # NIIF_ERROR / NIIF_INFO
        if shell.Shell_NotifyIconW(0, ctypes.byref(nid)):  # NIM_ADD
            self.root.after(10000, lambda: shell.Shell_NotifyIconW(2, ctypes.byref(nid)))   # NIM_DELETE

    def do_play(self):
        if self.state == "launching" or self.need_login():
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
