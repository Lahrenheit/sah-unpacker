# -*- coding: utf-8 -*-
"""Monitor del servidor en vivo: si ps_login y ps_game responden (puerto TCP abierto), si la base contesta y
cuantos jugadores hay conectados, cada N segundos, con un grafico de conectados y aviso (sonido, la ventana
pasa al frente y queda anotado) cuando algo se cae o vuelve. Funciona mientras la ventana esta abierta (se puede
minimizar). El equipo y los puertos se guardan en las preferencias."""
import socket
import threading
import time
import tkinter as tk

from ..i18n import tr
from . import prefs

DEFAULT_PORTS = [["ps_login", 30800], ["ps_game", 30810]]


def host_of(server):
    """'192.168.0.10\\SQLEXPRESS' o 'vm,1433' -> '192.168.0.10' / 'vm'."""
    h = (server or "").split("\\")[0].split(",")[0].strip()
    if h in ("", ".", "(local)", "localhost"):
        return "127.0.0.1"
    return h


def port_open(host, port, timeout=2.0):
    t0 = time.time()
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True, (time.time() - t0) * 1000.0
    except OSError:
        return False, None


def check(host, ports, gm=None):
    """{nombre: (ok, ms o texto)} y conectados (o None)."""
    res = {}
    for name, port in ports:
        ok, ms = port_open(host, port)
        res[name] = (ok, "%d ms" % ms if ok else tr("mo_closed", port))
    online = None
    if gm is not None:
        t0 = time.time()
        try:
            from ..gmdb import CHARS, T
            if gm.has(CHARS, "LoginStatus"):
                online = gm.q("SELECT COUNT(*) FROM %s WHERE [LoginStatus] = 1" % T(CHARS))[1][0][0]
            else:
                gm.q("SELECT 1")
            res["db"] = (True, "%d ms" % ((time.time() - t0) * 1000))
        except Exception as e:  # noqa
            res["db"] = (False, str(e).split("\n")[0][:80])
    return res, online


class Monitor:
    def __init__(self, app):
        from .. import dbsession
        self.app = app
        cfg = prefs.get("monitor", {}) or {}
        server = (dbsession.args() or ("",))[0] if dbsession.active() else ""
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("mo_title"))
        w.geometry("640x560")
        self.base_title = tr("mo_title")
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text=tr("mo_host")).grid(row=0, column=0, sticky="e")
        self.host = tk.StringVar(value=cfg.get("host") or host_of(server))
        tk.Entry(top, textvariable=self.host, width=22).grid(row=0, column=1, sticky="w", padx=4)
        tk.Label(top, text=tr("mo_ports")).grid(row=0, column=2, sticky="e", padx=(10, 0))
        ports = cfg.get("ports") or DEFAULT_PORTS
        self.ports = tk.StringVar(value=", ".join("%s=%d" % (n, p) for n, p in ports))
        tk.Entry(top, textvariable=self.ports, width=30).grid(row=0, column=3, sticky="w", padx=4)
        tk.Label(top, text=tr("mo_every")).grid(row=1, column=0, sticky="e", pady=4)
        self.every = tk.StringVar(value=str(cfg.get("every", 15)))
        tk.Spinbox(top, from_=5, to=600, width=5, textvariable=self.every).grid(row=1, column=1, sticky="w", padx=4)
        tk.Button(top, text=tr("mo_apply"), command=self.apply).grid(row=1, column=3, sticky="w", padx=4)
        self.rows = tk.Frame(w)
        self.rows.pack(fill="x", padx=10)
        self.cv = tk.Canvas(w, height=150, bg="white", highlightthickness=0)
        self.cv.pack(fill="x", padx=10, pady=6)
        self.lbl_online = tk.Label(w, text="", font=("Segoe UI", 10, "bold"), anchor="w")
        self.lbl_online.pack(fill="x", padx=10)
        tk.Label(w, text=tr("mo_log"), anchor="w").pack(fill="x", padx=10)
        self.log = tk.Text(w, height=8, font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        tk.Label(w, text=tr("mo_hint"), fg="#777", anchor="w", justify="left", wraplength=610).pack(fill="x", padx=10,
                                                                                                 pady=(0, 6))
        self.state, self.history, self.busy, self.labels = {}, [], False, {}
        self.gm = None
        self.after_id = None
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.apply()

    def parse_ports(self):
        out = []
        for part in self.ports.get().split(","):
            if "=" in part:
                n, p = part.split("=", 1)
                try:
                    out.append([n.strip(), int(p)])
                except ValueError:
                    pass
        return out or DEFAULT_PORTS

    def apply(self):
        try:
            every = max(5, int(self.every.get()))
        except ValueError:
            every = 15
        prefs.put("monitor", {"host": self.host.get().strip(), "ports": self.parse_ports(), "every": every})
        for c in self.rows.winfo_children():
            c.destroy()
        self.labels = {}
        names = [n for n, _p in self.parse_ports()] + ["db"]
        for r, n in enumerate(names):
            dot = tk.Label(self.rows, text="●", fg="#999", font=("Segoe UI", 12))
            dot.grid(row=r, column=0)
            tk.Label(self.rows, text=tr("mo_db") if n == "db" else n, width=14, anchor="w").grid(row=r, column=1)
            st = tk.Label(self.rows, text=tr("mo_wait"), anchor="w")
            st.grid(row=r, column=2, sticky="w")
            self.labels[n] = (dot, st)
        self.every_ms = every * 1000
        if self.after_id:
            self.w.after_cancel(self.after_id)
        self.tick()

    def _gm(self):
        from .. import dbsession
        if not dbsession.active():
            return None
        if self.gm is None:
            from ..gmdb import Gm
            from .dbbrowser import Db
            self.gm = Gm(Db(dbsession.connect("PS_GameData", timeout=5)))
        return self.gm

    def tick(self):
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        if not self.busy:
            self.busy = True
            host, ports = self.host.get().strip() or "127.0.0.1", self.parse_ports()
            box = {}

            def work():
                try:
                    box["r"] = check(host, ports, self._gm())
                except Exception as e:  # noqa
                    self.gm = None
                    box["r"] = ({"db": (False, str(e)[:80])}, None)
            threading.Thread(target=work, daemon=True).start()
            self._wait(box)
        self.after_id = self.w.after(self.every_ms, self.tick)

    def _wait(self, box):
        if "r" not in box:
            self.w.after(200, lambda: self._wait(box))
            return
        self.busy = False
        try:
            self.show(*box["r"])
        except tk.TclError:
            pass

    def show(self, res, online):
        from .. import dbsession
        now = time.strftime("%H:%M:%S")
        down = []
        for name, (dot, st) in self.labels.items():
            if name == "db" and name not in res:
                dot.config(fg="#999")
                st.config(text=tr("mo_no_session") if not dbsession.active() else "-")
                continue
            ok, txt = res.get(name, (False, "?"))
            dot.config(fg="#1a9e1a" if ok else "#d01818")
            st.config(text=(tr("mo_up") if ok else tr("mo_down")) + "  ·  " + txt)
            prev = self.state.get(name)
            if prev is not None and prev != ok:
                self.note(("✔ " if ok else "✘ ") + tr("mo_back" if ok else "mo_fell", tr("mo_db") if name == "db"
                                                     else name), alert=not ok)
            elif prev is None and not ok:
                self.note("✘ " + tr("mo_fell", tr("mo_db") if name == "db" else name), alert=False, send=False)
            self.state[name] = ok
            if not ok:
                down.append(name)
        self.w.title(("⚠ " if down else "") + self.base_title)
        if online is not None:
            self.history.append((now, int(online)))
            del self.history[:-120]
            self.lbl_online.config(text=tr("mo_online", online, now))
        self.chart()

    def note(self, msg, alert=False, send=True):
        self.log.insert("end", "%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
        self.log.see("end")
        from .. import errlog, discord
        errlog.step("monitor: %s", msg)
        if send and (alert or msg.startswith("✔")):
            discord.notify("down", "%s %s" % ("⚠" if alert else "✅", msg.lstrip("✘✔ ")))
        if alert:
            try:
                self.w.bell()
                self.w.deiconify()
                self.w.lift()
                self.w.attributes("-topmost", True)
                self.w.after(1500, lambda: self.w.attributes("-topmost", False))
            except tk.TclError:
                pass

    def chart(self):
        cv = self.cv
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if len(self.history) < 2 or W < 50:
            cv.create_text(W / 2, H / 2, text=tr("mo_chart_wait"), fill="#999")
            return
        top = max(max(v for _t, v in self.history), 1)
        x0, y0, x1, y1 = 40, 10, W - 10, H - 20
        n = len(self.history)
        pts = []
        for i, (_t, v) in enumerate(self.history):
            pts += [x0 + i * (x1 - x0) / float(max(n - 1, 1)), y1 - v * (y1 - y0) / float(top)]
        cv.create_line(x0, y1, x1, y1, fill="#ccc")
        cv.create_text(x0 - 4, y0, text=str(top), anchor="e", font=("Segoe UI", 7), fill="#777")
        cv.create_text(x0 - 4, y1, text="0", anchor="e", font=("Segoe UI", 7), fill="#777")
        cv.create_line(*pts, fill="#2f6fd0", width=2)
        cv.create_text(x0, H - 8, text=self.history[0][0], anchor="w", font=("Segoe UI", 7), fill="#777")
        cv.create_text(x1, H - 8, text=self.history[-1][0], anchor="e", font=("Segoe UI", 7), fill="#777")

    def close(self):
        if self.after_id:
            try:
                self.w.after_cancel(self.after_id)
            except tk.TclError:
                pass
        self.w.destroy()


def open_monitor(app):
    Monitor(app)

