# -*- coding: utf-8 -*-
"""Ventana de la autoprueba: primero los datos (en segundo plano, ver selftest.py), despues abre y cierra las
ventanas principales una por una (los mensajes que aparecerian se anotan en vez de mostrarse) y, si hay sesion
de base, el diagnostico. Al final guarda el informe al lado del .exe."""
import threading
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

from .. import selftest as st
from ..i18n import tr

COLORS = {st.OK: "#1a6e1a", st.WARN: "#a86400", st.BAD: "#b01818"}


def run_dialog(app, sah_path=None):
    sah_path = sah_path or app.st.get("sah")
    if not sah_path or not sah_path.lower().endswith(".sah"):
        messagebox.showinfo(tr("st_title"), tr("st_need_sah"))
        return None
    return SelfTest(app, sah_path)


class SelfTest:
    def __init__(self, app, sah_path):
        self.app, self.sah_path = app, sah_path
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("st_title"))
        w.geometry("860x600")
        tk.Label(w, text=tr("st_hint"), justify="left", anchor="w", wraplength=830, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        self.state = tk.Label(w, text="", anchor="w", font=("Segoe UI", 9, "bold"))
        self.state.pack(fill="x", padx=10)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        self.t = tk.Text(fr, wrap="word", font=("Consolas", 9))
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        self.t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for k, c in COLORS.items():
            self.t.tag_configure(k, foreground=c)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.copy_btn = tk.Button(bar, text=tr("gm_res_copy"), state="disabled", command=self.copy)
        self.copy_btn.pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="right")
        self.lines = []
        self.text = ""
        self.sah = None
        self.box = {}
        threading.Thread(target=self.data_part, daemon=True).start()
        self.wait_data()

    # --- salida
    def add(self, items):
        for lv, txt in items:
            self.lines.append((lv, txt))
            self.t.insert("end", txt + "\n", (lv,))
        self.t.see("end")

    def say(self, text):
        self.box["say"] = text

    # --- datos (hilo)
    def data_part(self):
        try:
            out = st.environment()
            s, a = st.archive(self.sah_path, self.say)
            out += a
            if s is not None:
                self.sah = s
                out += st.tables(s, self.say)
            self.box["data"] = out
        except Exception as e:  # noqa
            self.box["data"] = [(st.BAD, "datos: %s: %s" % (type(e).__name__, e))]

    def wait_data(self):
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        if "data" not in self.box:
            self.state.config(text=tr("st_data", self.box.get("say", "")))
            self.w.after(200, self.wait_data)
            return
        self.add(self.box["data"])
        if self.sah is None:
            return self.finish()
        self.steps = list(self.gui_steps())
        self.add([(st.OK, ""), (st.OK, tr("st_windows"))])
        self.w.after(200, self.next_step)

    # --- ventanas (hilo de Tk)
    def gui_steps(self):
        app = self.app
        from . import tools
        yield "command_palette", lambda: tools.command_palette(app)
        yield "start_panel", lambda: __import__("sahtool.gui.startpanel", fromlist=["x"]).StartPanel(app)
        yield "calendar", lambda: __import__("sahtool.gui.servertools", fromlist=["x"]).Calendar(app)
        yield "help", lambda: __import__("sahtool.gui.helpdoc", fromlist=["x"]).show(app.root, "sdata")
        yield "launch", lambda: __import__("sahtool.gui.launch", fromlist=["x"]).LaunchDialog(app)
        for path, extra in (("Item\\Item.SData", ("class_balance", "balance", "item_line", "item_form")),
                            ("Monster\\Monster.SData", ("row_form",)),
                            ("Npc\\NpcQuest.SData", ("merchant", "gates", "quest_wizard"))):
            yield "sdata:" + path, (lambda p=path: self.open_sdata(p))
            for x in extra:
                yield x, (lambda x=x: self.editor_extra(x))

    def open_sdata(self, path):
        from ..imaging import read_entry
        from .sdata_editor import SDataEditor
        from .tools import _entry_of
        e = _entry_of(self.sah, path)
        if e is None:
            raise LookupError(tr("st_missing", path))
        self.ed = SDataEditor(self.app.root, path.rsplit("\\", 1)[-1], read_entry(self.sah, e, 1 << 30),
                              lambda data: None, self.sah)
        self.keep_ed = self.ed.w
        return "wait_editor"

    def editor_extra(self, what):
        ed = getattr(self, "ed", None)
        if ed is None:
            raise LookupError("editor")
        i, t, tv = ed.current()
        if what == "class_balance":
            from .classbalance import ClassBalance
            return ClassBalance(ed)
        if what == "balance":
            from .balance import Balance
            return Balance(ed)
        if what == "item_line":
            kids = tv.get_children()
            tv.selection_set(kids[1:3])
            from .itemline import ItemLine
            return ItemLine(ed)
        if what in ("item_form", "row_form"):
            kids = tv.get_children()
            tv.selection_set(kids[5])
            tv.focus(kids[5])
            return ed.edit_row() if hasattr(ed, "edit_row") else None
        if what == "merchant":
            ed.nb.select(0)
            ed.trees[0].selection_set(ed.trees[0].get_children()[0])
            return ed.edit_merchant()
        if what == "gates":
            gi = next(k for k, tb in enumerate(ed.tabs) if "Gate" in ed.doc.tables[tb[0]].title)
            ed.nb.select(gi)
            self.w.update()
            ed.trees[gi].selection_set(ed.trees[gi].get_children()[0])
            return ed.edit_gates()
        if what == "quest_wizard":
            from .questwizard import QuestWizard
            return QuestWizard(ed)
        return None

    def next_step(self):
        try:
            if not self.w.winfo_exists():
                return
        except tk.TclError:
            return
        if not self.steps:
            for wdg in self.app.root.winfo_children():           # cerrar el editor que quedo
                if isinstance(wdg, tk.Toplevel) and wdg is not self.w and wdg is getattr(self, "keep_ed", None):
                    wdg.destroy()
            return self.db_part()
        name, fn = self.steps.pop(0)
        self.state.config(text=tr("st_step", name))
        before = {str(x) for x in self.app.root.winfo_children()} | {str(self.w)}
        msgs = []
        saved = {k: getattr(messagebox, k) for k in ("showinfo", "showerror", "showwarning", "askyesno",
                                                    "askokcancel", "askyesnocancel")}

        def fake(kind):
            def f(title=None, message=None, **_k):
                msgs.append("%s: %s" % (kind, (message or "")[:160].replace("\n", " ")))
                return False
            return f
        for k in saved:
            setattr(messagebox, k, fake(k))
        err = None
        try:
            res = fn()
            self.w.update()
        except Exception as e:  # noqa
            err = "%s: %s" % (type(e).__name__, e)
            from .. import errlog
            errlog.step("autoprueba %s: %s", name, traceback.format_exc()[-600:])
            res = None
        finally:
            for k, f in saved.items():
                setattr(messagebox, k, f)

        def close_and_next():
            for wdg in list(self.app.root.winfo_children()):
                if isinstance(wdg, tk.Toplevel) and str(wdg) not in before and wdg is not getattr(self, "keep_ed",
                                                                                                  None):
                    try:
                        wdg.destroy()
                    except tk.TclError:
                        pass
            bad = [m for m in msgs if m.startswith("showerror")]
            if err:
                self.add([(st.BAD, "  %s: %s" % (name, err))])
            elif bad:
                self.add([(st.WARN, "  %s: %s" % (name, bad[0]))])
            else:
                self.add([(st.OK, "  %s" % name)])
            self.w.after(150, self.next_step)

        if res == "wait_editor":
            self.wait_editor(name, close_and_next)
        else:
            self.w.after(500, close_and_next)

    def wait_editor(self, name, then, n=0):
        ed = getattr(self, "ed", None)
        pages = getattr(ed, "pages", {}) if ed is not None else {}
        if (not pages or not all(p.get("done") for p in pages.values())) and n < 200:
            self.w.after(100, lambda: self.wait_editor(name, then, n + 1))
            return
        then()

    # --- base
    def db_part(self):
        from .. import dbsession
        if not dbsession.active():
            self.add([(st.OK, ""), (st.WARN, tr("st_no_db"))])
            return self.finish()
        self.state.config(text=tr("st_db"))
        box = {}

        def work():
            try:
                from .. import dbcheck
                from ..gmdb import Gm
                from .dbbrowser import Db
                out, perms = dbcheck.run(Gm(Db(dbsession.connect("PS_GameDefs"))))
                lines = [(st.OK if ok else st.WARN, "  " + txt) for txt, ok in perms]
                for key, state, det in out:
                    lv = {dbcheck.OK: st.OK, dbcheck.PART: st.WARN, dbcheck.BAD: st.BAD}[state]
                    lines.append((lv, "  %s: %s" % (tr(key), tr("dc_st_" + state))))
                    lines += [(lv, "      " + d) for d in det]
                box["r"] = lines
            except Exception as e:  # noqa
                box["r"] = [(st.BAD, "  base: %s" % e)]

        def wait():
            if "r" not in box:
                self.w.after(200, wait)
                return
            self.add([(st.OK, ""), (st.OK, tr("dc_title"))] + box["r"])
            self.finish()
        threading.Thread(target=work, daemon=True).start()
        wait()

    def finish(self):
        p, self.text = st.report(self.lines, self.sah_path)
        bad = sum(1 for lv, _t in self.lines if lv == st.BAD)
        self.state.config(text=(tr("st_done_ok") if not bad else tr("st_done_bad", bad)) +
                          (("   ·   " + tr("st_saved", p)) if p else ""), fg="#1a6e1a" if not bad else "#b01818")
        self.copy_btn.config(state="normal")

    def copy(self):
        self.w.clipboard_clear()
        self.w.clipboard_append(self.text)
