# -*- coding: utf-8 -*-
"""Archivos .ini del servidor (PSM_Client\\Bin\\Data) sin perder nada: se cambian solo los valores tocados y el resto
del archivo (comentarios en coreano, tabs, espacios, orden) queda igual. Guarda con la misma codificacion (UTF-8 con o
sin BOM, o cp949) y los mismos fines de linea. Sin cambios, los bytes son identicos."""
import re

SECTION = re.compile(r"^\s*\[([^\]]+)\]")
KEYVAL = re.compile(r"^(\s*)([^=;/\[\s][^=]*?)(\s*=\s*)([^\t;/]*?)(\s*(?:(?://|;).*)?)$")


def decode(raw):
    """(texto, codificacion, bom)"""
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8", "replace"), "utf-8", True
    try:
        return raw.decode("utf-8"), "utf-8", False
    except UnicodeDecodeError:
        return raw.decode("cp949", "replace"), "cp949", False


class IniFile:
    def __init__(self, raw):
        self.raw = raw
        text, self.enc, self.bom = decode(raw)
        self.eol = "\r\n" if "\r\n" in text else "\n"
        self.lines = text.split(self.eol)
        self.dirty = False

    # ------------------------------------------------------------ lectura
    def sections(self):
        """[(nombre, primera_linea, ultima_linea_excl)]"""
        out, cur, start = [], None, 0
        for i, line in enumerate(self.lines):
            m = SECTION.match(line)
            if m and "=" not in line.split("]", 1)[0]:
                if cur is not None:
                    out.append((cur, start, i))
                cur, start = m.group(1).strip(), i
        if cur is not None:
            out.append((cur, start, len(self.lines)))
        return out

    def section(self, name):
        for n, a, b in self.sections():
            if n.lower() == name.lower():
                return a, b
        return None

    def _find(self, sec, key):
        rng = self.section(sec)
        if rng is None:
            return None, None
        a, b = rng
        for i in range(a + 1, b):
            m = KEYVAL.match(self.lines[i])
            if m and m.group(2).strip().lower() == key.lower():
                return i, m
        return None, None

    def get(self, sec, key, default=None):
        _i, m = self._find(sec, key)
        return m.group(4).strip() if m else default

    def items(self, sec):
        """[(clave, valor)] en orden."""
        rng = self.section(sec)
        if rng is None:
            return []
        out = []
        for i in range(rng[0] + 1, rng[1]):
            m = KEYVAL.match(self.lines[i])
            if m:
                out.append((m.group(2).strip(), m.group(4).strip()))
        return out

    def comment_of(self, sec):
        """Comentario en la misma linea del titulo ([X] // algo) o en la linea siguiente (// algo, ; algo)."""
        rng = self.section(sec)
        if rng is None:
            return ""
        head = self.lines[rng[0]].split("]", 1)[1]
        for mark in ("//", ";"):
            if mark in head:
                return head.split(mark, 1)[1].strip()
        if rng[0] + 1 < rng[1]:
            nxt = self.lines[rng[0] + 1].strip()
            for mark in ("//", ";"):
                if nxt.startswith(mark):
                    return nxt[len(mark):].strip()
        return ""

    # ------------------------------------------------------------ cambios
    def set(self, sec, key, value):
        value = str(value)
        i, m = self._find(sec, key)
        if m is not None:
            if m.group(4).strip() == value:
                return False
            # se respeta lo que habia antes y despues del valor (tabs, comentario)
            line = self.lines[i]
            start, end = m.start(4), m.end(4)
            trail = line[start:end][len(line[start:end].rstrip()):]
            self.lines[i] = line[:start] + value + trail + line[end:]
            self.dirty = True
            return True
        rng = self.section(sec)
        if rng is None:
            self.add_section(sec, [(key, value)])
            return True
        a, b = rng
        pos = b
        while pos - 1 > a and not self.lines[pos - 1].strip():
            pos -= 1                                    # antes de las lineas vacias del final de la seccion
        sep = self._sep(a, b)
        self.lines.insert(pos, "%s%s%s" % (key, sep, value))
        self.dirty = True
        return True

    def _sep(self, a, b):
        for i in range(a + 1, b):
            m = KEYVAL.match(self.lines[i])
            if m:
                return m.group(3)
        return "="

    def add_section(self, name, pairs, sep="="):
        if self.lines and self.lines[-1].strip():
            self.lines.append("")
        self.lines.append("[%s]" % name)
        for k, v in pairs:
            self.lines.append("%s%s%s" % (k, sep, v))
        self.lines.append("")
        self.dirty = True

    def replace_body(self, sec, lines):
        """Cambia todas las lineas de una seccion (despues del titulo) por estas."""
        a, b = self.section(sec)
        tail = []
        while b - 1 > a and not self.lines[b - 1].strip():
            tail.append(self.lines[b - 1])
            b -= 1
        self.lines[a + 1:b] = list(lines)
        self.dirty = True

    def to_bytes(self):
        if not self.dirty:
            return self.raw
        text = self.eol.join(self.lines)
        data = text.encode(self.enc, "replace")
        return (b"\xef\xbb\xbf" + data) if self.bom else data
