# -*- coding: utf-8 -*-
"""Sonido: datos de un .wav, forma de onda para el visor y reproduccion.

Reproduccion en Windows con MCI (winmm.dll, viene con Windows): reproduce cualquier .wav que
Windows sepa abrir (PCM, ADPCM, MP3 dentro de WAV...) y permite pausa, posicion y volumen.
En otros sistemas no hay reproduccion (el resto del programa funciona igual).
"""
import os
import sys
import struct
import tempfile

AUDIO_EXT = (".wav", ".mp3", ".ogg", ".wma", ".mid", ".midi")

_CODECS = {1: "PCM", 2: "MS ADPCM", 3: "IEEE float", 6: "A-law", 7: "u-law", 17: "IMA ADPCM",
           0x55: "MP3", 0xFFFE: "PCM (ext)"}


def wav_info(data):
    """Datos del formato de un .wav: dict(codec, channels, rate, bits, seconds) o None."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    pos, fmt, size = 12, None, 0
    while pos + 8 <= len(data):
        cid, clen = data[pos:pos + 4], struct.unpack_from("<I", data, pos + 4)[0]
        if cid == b"fmt ":
            tag, ch, rate, bps, align, bits = struct.unpack_from("<HHIIHH", data, pos + 8)
            fmt = dict(tag=tag, codec=_CODECS.get(tag, "0x%04X" % tag), channels=ch, rate=rate,
                       bits=bits, byterate=bps, align=align)
        elif cid == b"data":
            size = clen
            fmt and fmt.update(data_pos=pos + 8)
            break
        pos += 8 + clen + (clen & 1)
    if not fmt:
        return None
    fmt["data_size"] = size
    fmt["seconds"] = size / fmt["byterate"] if fmt["byterate"] else 0.0
    return fmt


def fmt_time(sec):
    sec = max(0, int(sec))
    return "%d:%02d" % (sec // 60, sec % 60)


def waveform_png(data, width=440, height=200):
    """PNG con la forma de onda (solo PCM de 8/16 bits; si no, None)."""
    from .imaging import _png_rgb
    info = wav_info(data)
    if not info or info["tag"] not in (1, 0xFFFE) or info["bits"] not in (8, 16) or "data_pos" not in info:
        return None
    raw = data[info["data_pos"]:info["data_pos"] + info["data_size"]]
    ch, bits = max(1, info["channels"]), info["bits"]
    frame = ch * bits // 8
    n = len(raw) // frame
    if n == 0:
        return None
    if bits == 16:
        import array
        a = array.array("h")
        a.frombytes(raw[:n * frame])
        if sys.byteorder == "big":
            a.byteswap()
        get = lambda i: a[i * ch] / 32768.0          # noqa: E731 (primer canal)
    else:
        get = lambda i: (raw[i * frame] - 128) / 128.0  # noqa: E731
    bg, mid, wave = (24, 26, 40), (60, 64, 90), (120, 210, 255)
    img = [[bg] * width for _ in range(height)]
    for x in range(width):
        img[height // 2][x] = mid
    step = max(1, n // width)
    for x in range(width):
        i0 = x * n // width
        lo = hi = 0.0
        for i in range(i0, min(n, i0 + step), max(1, step // 64)):
            v = get(i)
            lo, hi = min(lo, v), max(hi, v)
        y0 = int((1 - hi) * (height - 1) / 2)
        y1 = int((1 - lo) * (height - 1) / 2)
        for y in range(max(0, y0), min(height, y1 + 1)):
            img[y][x] = wave
    rows = bytearray()
    for row in img:
        rows += b"\0" + bytes(c for px in row for c in px)
    return _png_rgb(width, height, bytes(rows))


# ---------------------------------------------------------------- reproduccion
class Player:
    """Reproductor con MCI. Un solo sonido a la vez. Todas las llamadas desde el hilo de la ventana."""

    ALIAS = "sahtool_snd"

    def __init__(self):
        self.ok = os.name == "nt"
        self.path = None
        self.length_ms = 0
        self.volume = 800
        self._tmp = None
        if self.ok:
            try:
                import ctypes
                self._mci = ctypes.windll.winmm.mciSendStringW
                self._buf = ctypes.create_unicode_buffer(256)
            except Exception:  # noqa
                self.ok = False

    def _send(self, cmd):
        r = self._mci(cmd, self._buf, 255, 0)
        if r:
            raise OSError("MCI %d: %s" % (r, cmd.split(" ")[0]))
        return self._buf.value

    def available(self):
        return self.ok

    def load(self, data, name):
        """Carga un sonido (bytes) para reproducir. Devuelve la duracion en segundos."""
        self.close()
        if not self.ok:
            return 0.0
        ext = os.path.splitext(name)[1] or ".wav"
        fd, path = tempfile.mkstemp(prefix="sahtool_", suffix=ext)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        self._tmp = path
        try:
            self._send('open "%s" type mpegvideo alias %s' % (path, self.ALIAS))
        except OSError:
            self._send('open "%s" alias %s' % (path, self.ALIAS))   # waveaudio u otro
        self._send("set %s time format milliseconds" % self.ALIAS)
        try:
            self.length_ms = int(self._send("status %s length" % self.ALIAS) or 0)
        except (OSError, ValueError):
            self.length_ms = 0
        self.set_volume(self.volume)
        self.path = path
        return self.length_ms / 1000.0

    def play(self, from_sec=None):
        if not self.path:
            return
        if from_sec is None:
            self._send("play %s" % self.ALIAS)
        else:
            self._send("play %s from %d" % (self.ALIAS, int(from_sec * 1000)))

    def pause(self):
        if self.path:
            self._send("pause %s" % self.ALIAS)

    def stop(self):
        if self.path:
            try:
                self._send("stop %s" % self.ALIAS)
                self._send("seek %s to start" % self.ALIAS)
            except OSError:
                pass

    def seek(self, sec, playing):
        if not self.path:
            return
        if playing:
            self.play(sec)
        else:
            self._send("seek %s to %d" % (self.ALIAS, int(sec * 1000)))

    def position(self):
        if not self.path:
            return 0.0
        try:
            return int(self._send("status %s position" % self.ALIAS) or 0) / 1000.0
        except (OSError, ValueError):
            return 0.0

    def mode(self):
        """'playing', 'paused', 'stopped' o '' si no hay nada cargado."""
        if not self.path:
            return ""
        try:
            return self._send("status %s mode" % self.ALIAS)
        except OSError:
            return ""

    def set_volume(self, v):
        """v de 0 a 1000."""
        self.volume = max(0, min(1000, int(v)))
        if self.path or self.ok:
            try:
                self._send("setaudio %s volume to %d" % (self.ALIAS, self.volume))
            except OSError:
                pass                      # waveaudio no tiene volumen

    def close(self):
        if self.ok:
            try:
                self._send("close %s" % self.ALIAS)
            except OSError:
                pass
        self.path = None
        self.length_ms = 0
        if self._tmp:
            try:
                os.remove(self._tmp)
            except OSError:
                pass
            self._tmp = None
