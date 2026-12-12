# -*- coding: utf-8 -*-
"""Visor (panel derecho): imagenes .dds .tga .bmp .png .gif .jpg y archivos de texto."""
import os
import base64
import threading
import tkinter as tk

from ..i18n import tr
from ..util import disp, human
from ..imaging import IMG_EXT, TXT_EXT, image_preview, rgba_to_png, text_preview, read_entry
from ..audio import AUDIO_EXT, wav_info, waveform_png, fmt_time
from .tkqueue import ensure, post

BOX = 400


def can_show(rec):
    return rec is not None and rec["type"] == 2 and \
        os.path.splitext(disp(rec["name"]).lower())[1] in IMG_EXT + TXT_EXT + AUDIO_EXT


def is_audio(rec):
    return rec is not None and rec["type"] == 2 and \
        os.path.splitext(disp(rec["name"]).lower())[1] in AUDIO_EXT


def _load(s, e, name, ign):
    """Trabajo pesado (en un hilo): devuelve (tipo, valor, info)."""
    ext = os.path.splitext(name.lower())[1]
    data = read_entry(s, e, 256 * 1024 if ext in TXT_EXT else 64 << 20)
    if ext in TXT_EXT:
        return "text", text_preview(data), "%s  (%s)" % (name, human(e.size))
    if ext in AUDIO_EXT:
        info = wav_info(data)
        desc = "%s  (%s)" % (name, human(e.size))
        if info:
            desc += "    %s, %d Hz, %d bits, %d canal(es), %s" % (
                info["codec"], info["rate"], info["bits"], info["channels"], fmt_time(info["seconds"]))
        png = waveform_png(data, BOX, 200)
        if png is None:
            raise ValueError(desc)
        return "png", png, desc
    if ext in (".png", ".gif"):
        return "tk", data, "%s  (%s)" % (name, human(e.size))
    if ext in (".jpg", ".jpeg"):
        try:
            from PIL import Image
            import io
        except ImportError:
            raise ValueError("JPG: instalá Pillow (pip install pillow)")
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        im.thumbnail((BOX, BOX))
        return "png", rgba_to_png(im.width, im.height, im.tobytes(), BOX, ign), \
            "%s  %dx%d" % (name, im.width, im.height)
    png, info = image_preview(name, data, BOX, ign)
    return "png", png, "%s    %s" % (name, info)


class Viewer:
    def __init__(self, parent, root, reg, on_alpha):
        self.root = root
        self.frame = tk.Frame(parent, width=470)
        self.frame.pack_propagate(False)
        reg(tk.Label(self.frame, font=("MS Sans Serif", 10, "bold"), anchor="w"), "tg_view").pack(fill="x")
        box = tk.Frame(self.frame, width=BOX + 10, height=BOX + 10, bg="#2b2b2b")
        box.pack(pady=(4, 4))
        box.pack_propagate(False)
        self.img = tk.Label(box, bg="#2b2b2b", fg="white", wraplength=420, text=tr("viewer_hint"))
        self.img.pack(expand=True)
        self.txt = tk.Text(box, wrap="none", font=("Courier New", 9), bg="#1e1e1e", fg="#e0e0e0",
                           insertbackground="white")
        self.info = tk.Label(self.frame, text="", anchor="w", justify="left", wraplength=450)
        self.info.pack(fill="x")
        self.ign = tk.BooleanVar(value=False)
        reg(tk.Checkbutton(self.frame, variable=self.ign, anchor="w", command=on_alpha),
            "ign_alpha").pack(fill="x")
        self.token = 0
        self.photo = None
        self.rec = None
        self.hint = True

    # --- panel
    def pack(self, **kw):
        self.frame.pack(**kw)

    def pack_forget(self):
        self.frame.pack_forget()

    def retranslate(self):
        if self.hint:
            self.img.config(text=tr("viewer_hint"))

    def _label(self, text="", image=""):
        self.txt.pack_forget()
        self.img.pack(expand=True)
        self.img.config(image=image, text=text)

    def _text(self, t):
        self.img.pack_forget()
        self.txt.pack(fill="both", expand=True)
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", t)
        self.txt.config(state="disabled")

    def clear(self):
        self.token += 1
        self.photo = None
        self.hint = True
        self._label(tr("viewer_hint"))
        self.info.config(text="")

    def show(self, s, rec):
        """Muestra rec (un archivo del .sah abierto s) sin congelar la ventana."""
        self.token += 1
        tok = self.token
        self.rec = rec
        self.hint = False
        name = disp(rec["name"])
        ign = self.ign.get()
        self._label(tr("loading"))

        def work():
            try:
                res = _load(s, rec["obj"], name, ign)
            except Exception as ex:  # noqa
                res = ("err", str(ex) or type(ex).__name__, name)
            post(lambda: self._apply(tok, res))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def _apply(self, tok, res):
        if tok != self.token:          # ya se eligio otro archivo
            return
        kind, val, info = res
        self.photo = None
        if kind == "err":
            self._label(tr("cant_show") + val)
        elif kind == "text":
            self._text(val)
        else:
            try:
                im = tk.PhotoImage(data=base64.b64encode(val).decode("ascii"))
                if kind == "tk":
                    k = max(1, -(-max(im.width(), im.height()) // BOX))
                    if k > 1:
                        im = im.subsample(k)
                self.photo = im
                self._label("", im)
            except Exception as ex:  # noqa
                self._label(tr("cant_show") + str(ex))
        self.info.config(text=info)
