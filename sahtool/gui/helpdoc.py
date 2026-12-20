# -*- coding: utf-8 -*-
"""Ayuda con F1: muestra el README (en el idioma del programa) abierto en la parte de la ventana donde se apreto
F1, con la lista de secciones a la izquierda y un buscador. Cada ventana dice su tema con w.help_topic = "...";
si no dice nada, se busca por el titulo de la ventana y si no, se abre desde el principio."""
import os
import re
import sys
import tkinter as tk
from tkinter import ttk

from ..i18n import current, tr

FILES = {"es": "README.md", "en": "README.en.md", "pt": "README.pt.md"}
TOPICS = {
    "main": ("## Botones", "## Buttons", "## Botões"),
    "tools": ("## Herramientas", "## Tools", "## Ferramentas"),
    "viewer3d": ("## Visor 3D", "## 3D viewer", "## Visualizador 3D"),
    "tables": ("## Tablas de modelos", "## Model tables", "## Tabelas de modelos"),
    "wld": ("## Editor de mapas WLD", "## WLD map editor", "## Editor de mapas WLD"),
    "server": ("## Servidor (PSM_Client)", "## Server (PSM_Client)", "## Servidor (PSM_Client)"),
    "db": ("## Base de datos", "## Database", "## Banco de dados"),
    "sdata": ("## Editor de SData", "## SData editor", "## Editor de SData"),
    "patch": ("## Parches para el updater", "## Updater patches", "## Patches para o updater"),
    "updater": ("## Shaiya Updater", "## Shaiya Updater", "## Shaiya Updater"),
    "cli": ("## Línea de comandos", "## Command line", "## Linha de comando"),
}


def readme_path(lang=None):
    lang = lang or current()
    name = FILES.get(lang, "README.md")
    here = os.path.dirname(os.path.abspath(__file__))
    from ..errlog import exe_dir
    for base in (getattr(sys, "_MEIPASS", None), exe_dir(), os.path.dirname(os.path.dirname(here))):
        if base:
            for n in (name, "README.md"):
                p = os.path.join(base, n)
                if os.path.isfile(p):
                    return p
    return None


def sections(text):
    """[(linea, titulo)] de los encabezados ## y ###."""
    out = []
    for i, line in enumerate(text.split("\n")):
        if line.startswith("## ") or line.startswith("### "):
            out.append((i, line))
    return out


def topic_line(text, topic, title=""):
    lang = current()
    idx = {"es": 0, "en": 1, "pt": 2}.get(lang, 0)
    secs = sections(text)
    if topic in TOPICS:
        pre = TOPICS[topic][idx]
        for i, h in secs:
            if h.startswith(pre):
                return i
    words = [w for w in re.findall(r"\w{4,}", (title or "").lower())]
    best, score = 0, 0
    for i, h in secs:
        s = sum(1 for w in words if w in h.lower())
        if s > score:
            best, score = i, s
    return best


_OPEN = {}


def show(parent, topic=None, title=""):
    p = readme_path()
    if p is None:
        from tkinter import messagebox
        messagebox.showinfo(tr("hp_title"), tr("hp_missing"), parent=parent)
        return None
    with open(p, encoding="utf-8") as fh:
        text = fh.read()
    win = _OPEN.get("w")
    try:
        if win is not None and win.w.winfo_exists():
            win.go_line(topic_line(text, topic, title))
            win.w.lift()
            return win
    except tk.TclError:
        pass
    win = HelpWindow(parent, text, topic_line(text, topic, title))
    _OPEN["w"] = win
    return win


class HelpWindow:
    def __init__(self, parent, text, line):
        self.text = text
        w = self.w = tk.Toplevel(parent)
        w.title(tr("hp_title"))
        w.geometry("1080x720")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text=tr("hp_find")).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=36)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left")
        from .tools import open_manual
        tk.Button(top, text=tr("man_open"), command=lambda: open_manual(w)).pack(side="right")
        self.found = tk.Label(top, text="", fg="#555")
        self.found.pack(side="left", padx=8)
        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        lf = tk.Frame(pan)
        self.toc = tk.Listbox(lf, font=("Segoe UI", 9), activestyle="none")
        self.toc.pack(fill="both", expand=True)
        pan.add(lf, weight=1)
        rf = tk.Frame(pan)
        self.t = tk.Text(rf, wrap="word", font=("Segoe UI", 10), padx=10, pady=6)
        sb = ttk.Scrollbar(rf, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        pan.add(rf, weight=4)
        self.t.tag_configure("h2", font=("Segoe UI", 14, "bold"), spacing1=12, spacing3=4, foreground="#1b3d6e")
        self.t.tag_configure("h3", font=("Segoe UI", 11, "bold"), spacing1=8, spacing3=2)
        self.t.tag_configure("code", font=("Consolas", 9), background="#f2f2f2")
        self.t.tag_configure("row", lmargin1=10, lmargin2=30)
        self.t.tag_configure("hit", background="#ffe66e")
        self.t.tag_configure("cur", background="#fff4c2")
        self.secs = []
        self.render()
        self.toc.bind("<<ListboxSelect>>", self.toc_go)
        w.bind("<Escape>", lambda _e: w.destroy())
        self.go_line(line)

    def render(self):
        t = self.t
        in_code = False
        for i, line in enumerate(self.text.split("\n")):
            if line.startswith("```"):
                in_code = not in_code
                t.insert("end", "\n")
                continue
            if in_code:
                t.insert("end", line + "\n", ("code",))
                continue
            if line.startswith("## ") or line.startswith("### "):
                lvl = "h2" if line.startswith("## ") else "h3"
                self.secs.append((t.index("end-1c"), i))
                self.toc.insert("end", ("" if lvl == "h2" else "    ") + line.lstrip("# "))
                t.insert("end", line.lstrip("# ") + "\n", (lvl, "L%d" % i))
                continue
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                txt = "• " + cells[0] + (" — " + " · ".join(cells[1:]) if len(cells) > 1 else "")
                t.insert("end", self._plain(txt) + "\n", ("row", "L%d" % i))
                continue
            t.insert("end", self._plain(line) + "\n", ("L%d" % i,))
        t.config(state="disabled")

    @staticmethod
    def _plain(s):
        s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        return s.replace("`", "")

    def go_line(self, line):
        idx = None
        for pos, ln in self.secs:
            if ln == line:
                idx = pos
                break
        if idx is None:
            idx = "1.0"
        self.t.tag_remove("cur", "1.0", "end")
        self.t.tag_add("cur", idx, "%s lineend" % idx)
        self.t.yview(idx)
        for k, (_p, ln) in enumerate(self.secs):
            if ln == line:
                self.toc.selection_clear(0, "end")
                self.toc.selection_set(k)
                self.toc.see(k)

    def toc_go(self, _e=None):
        sel = self.toc.curselection()
        if sel:
            self.t.yview(self.secs[sel[0]][0])

    def find(self):
        q = self.q.get().strip()
        t = self.t
        t.tag_remove("hit", "1.0", "end")
        if not q:
            self.found.config(text="")
            return
        first, n, pos = None, 0, "1.0"
        while True:
            pos = t.search(q, pos, "end", nocase=True)
            if not pos:
                break
            end = "%s+%dc" % (pos, len(q))
            t.tag_add("hit", pos, end)
            first = first or pos
            n += 1
            pos = end
        self.found.config(text=tr("hp_found", n))
        if first:
            t.see(first)


def on_f1(event):
    """Para bind_all("<F1>"): ayuda de la ventana donde esta el foco."""
    try:
        top = event.widget.winfo_toplevel()
    except (AttributeError, tk.TclError):
        return None
    topic = getattr(top, "help_topic", None)
    try:
        title = top.title()
    except (AttributeError, tk.TclError):
        title = ""
    show(top, topic, title)
    return "break"
