# -*- coding: utf-8 -*-
"""Reproductor de sonido/musica (debajo del visor): play/pausa, stop, posicion, volumen y repetir."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from ..util import disp
from ..audio import Player, fmt_time, wav_info
from ..imaging import read_entry


class PlayerPanel:
    def __init__(self, parent, root, reg):
        self.root = root
        self.p = Player()
        self.rec = None
        self.length = 0.0
        self.dragging = False
        self.f = tk.LabelFrame(parent, font=("MS Sans Serif", 9, "bold"), padx=6, pady=4)
        reg(self.f, "pl_title")
        self.name = tk.Label(self.f, text="", anchor="w", font=("Courier New", 9))
        self.name.pack(fill="x")
        row = tk.Frame(self.f)
        row.pack(fill="x", pady=(2, 0))
        self.b_play = tk.Button(row, text="▶", width=3, command=self.toggle, font=("Segoe UI Symbol", 10))
        self.b_play.pack(side="left")
        tk.Button(row, text="■", width=3, command=self.stop, font=("Segoe UI Symbol", 10)).pack(side="left", padx=2)
        self.pos = tk.DoubleVar(value=0)
        self.scale = ttk.Scale(row, from_=0, to=1, variable=self.pos, orient="horizontal",
                               command=lambda v: None)
        self.scale.pack(side="left", fill="x", expand=True, padx=6)
        self.scale.bind("<ButtonPress-1>", lambda e: setattr(self, "dragging", True))
        self.scale.bind("<ButtonRelease-1>", self._seek)
        self.time = tk.Label(row, text="0:00 / 0:00", font=("Courier New", 9), width=12)
        self.time.pack(side="left")
        row2 = tk.Frame(self.f)
        row2.pack(fill="x", pady=(2, 0))
        reg(tk.Label(row2), "pl_volume").pack(side="left")
        self.vol = tk.IntVar(value=80)
        ttk.Scale(row2, from_=0, to=100, variable=self.vol, orient="horizontal", length=120,
                  command=lambda v: self.p.set_volume(float(v) * 10)).pack(side="left", padx=4)
        self.loop = tk.BooleanVar(value=False)
        reg(tk.Checkbutton(row2, variable=self.loop), "pl_loop").pack(side="left", padx=6)
        self.auto = tk.BooleanVar(value=False)
        reg(tk.Checkbutton(row2, variable=self.auto), "pl_autoplay").pack(side="left")
        self.msg = tk.Label(self.f, text="", anchor="w", fg="#a33", wraplength=440, justify="left")
        self.msg.pack(fill="x")
        if not self.p.available():
            self.msg.config(text=tr("pl_unavailable"))
        self._tick()

    def pack(self, **kw):
        self.f.pack(**kw)

    def load(self, s, rec):
        """Carga un archivo de sonido del .sah abierto (no empieza a sonar salvo 'al seleccionar')."""
        if rec is self.rec:
            return
        self.rec = rec
        name = disp(rec["name"])
        try:
            data = read_entry(s, rec["obj"], 256 << 20)
        except Exception as e:  # noqa
            self.msg.config(text=str(e))
            return
        info = wav_info(data)
        extra = ""
        if info:
            extra = "  %s %d Hz %s" % (info["codec"], info["rate"], "mono" if info["channels"] == 1 else "stereo")
        self.name.config(text=name + extra)
        self.length = info["seconds"] if info else 0.0
        if not self.p.available():
            self._show_time(0)
            return
        try:
            ln = self.p.load(data, name)
            self.length = ln or self.length
            self.msg.config(text="")
        except OSError as e:
            self.msg.config(text=tr("pl_error", e))
            return
        self.scale.config(to=max(0.1, self.length))
        self.pos.set(0)
        self._show_time(0)
        if self.auto.get():
            self.play()

    def play(self):
        try:
            if self.p.mode() == "paused":
                self.p._send("resume %s" % self.p.ALIAS)
            else:
                self.p.play()
        except OSError as e:
            self.msg.config(text=tr("pl_error", e))

    def toggle(self):
        if self.p.mode() == "playing":
            self.p.pause()
        else:
            self.play()

    def stop(self):
        self.p.stop()
        self.pos.set(0)
        self._show_time(0)

    def unload(self):
        self.p.close()
        self.rec = None
        self.name.config(text="")
        self.pos.set(0)
        self.length = 0.0
        self._show_time(0)

    def _seek(self, _e):
        self.dragging = False
        try:
            self.p.seek(self.pos.get(), self.p.mode() == "playing")
        except OSError:
            pass

    def _show_time(self, t):
        self.time.config(text="%s / %s" % (fmt_time(t), fmt_time(self.length)))

    def _tick(self):
        """Actualiza posicion y boton cada 200 ms; repite si 'Repetir' esta marcado."""
        try:
            mode = self.p.mode()
            self.b_play.config(text="⏸" if mode == "playing" else "▶")
            if mode and not self.dragging:
                t = self.p.position()
                self.pos.set(t)
                self._show_time(t)
                if mode == "stopped" and self.loop.get() and self.length and t >= self.length - 0.3:
                    self.p.play(0)
        except Exception:  # noqa
            pass
        self.root.after(200, self._tick)
