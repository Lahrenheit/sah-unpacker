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
        for path, extra in (("Item\\Item.SData", ("class_balance", "balance", "item_line", "item_form",
                                                   "icon_template", "best_lapis")),
                            ("Character\\Skill.SData", ("skill_form", "skill_desc")),
                            ("Monster\\Monster.SData", ("row_form",)),
                            ("Npc\\NpcQuest.SData", ("merchant", "gates", "npc_form", "quest_form",
                                                     "quest_check", "quest_wizard", "quest_map"))):
            yield "sdata:" + path, (lambda p=path: self.open_sdata(p))
            for x in extra:
                yield x, (lambda x=x: self.editor_extra(x))
        yield "map_names", lambda: __import__("sahtool.gui.mapnamesdlg", fromlist=["x"]).open_dialog(app)
        yield "server_ini", lambda: self._server_ini()
        yield "new_map", lambda: __import__("sahtool.gui.newmap", fromlist=["x"]).NewMapWizard(app)
        yield "battle_zones", lambda: __import__("sahtool.gui.newmap", fromlist=["x"]).BattleZones(app)
        wt = lambda: __import__("sahtool.gui.worldtools", fromlist=["x"])  # noqa: E731
        yield "map_graph", lambda: wt().MapGraph(app)
        yield "map_levels", lambda: wt().MapLevels(app)
        yield "npq_diff", lambda: __import__("sahtool.gui.npqdiff", fromlist=["x"]).NpqDiff(app)
        yield "server_backups", lambda: __import__("sahtool.gui.srvbackup", fromlist=["x"]).BackupWindow(app)
        yield "places", lambda: __import__("sahtool.gui.places", fromlist=["x"]).PlacesEditor(app)
        yield "teleports", lambda: __import__("sahtool.gui.teleports", fromlist=["x"]).Teleports(app)
        yield "density", lambda: __import__("sahtool.gui.density", fromlist=["x"]).Density(app)
        yield "patch_changes", lambda: tools.patch_changes(app)
        yield "weapon_maker", lambda: __import__("sahtool.gui.weaponmaker", fromlist=["x"]).WeaponMaker(app)
        yield "itm_unused", lambda: __import__("sahtool.gui.itmtools", fromlist=["x"]).unused_window(app)
        yield "place_mob", lambda: __import__("sahtool.gui.placemob", fromlist=["x"]).PlaceMob(app)
        yield "npc_undo", lambda: __import__("sahtool.gui.npcdelete", fromlist=["x"]).UndoWindow(app)
        yield "change_history", lambda: __import__("sahtool.gui.changelog", fromlist=["x"]).ChangeLog(app)
        yield "mass_edit", lambda: __import__("sahtool.gui.massedit", fromlist=["x"]).MassEdit(app)
        yield "pack_export", lambda: __import__("sahtool.gui.contentpack", fromlist=["x"]).PackExport(app)
        yield "client_import", lambda: __import__("sahtool.gui.clientimport", fromlist=["x"]).ClientImport(
            app, "Item", src=self.sah_path)
        yield "gift_schedules", lambda: __import__("sahtool.gui.gifts", fromlist=["x"]).ScheduleList(app.root)
        yield "item_card", lambda: __import__("sahtool.gui.itemcard", fromlist=["x"]).ItemCard(
            app.root, sah=app.st.get("s"), item=None, app=app)
        yield "server_logs", lambda: __import__("sahtool.gui.serverlogs", fromlist=["x"]).ServerLogs(app)
        yield "event_wizard", lambda: __import__("sahtool.gui.eventwizard", fromlist=["x"]).EventWizard(app)
        yield "event_groups", lambda: __import__("sahtool.gui.eventwizard", fromlist=["x"]).EventGroups(app.root)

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
        if what == "icon_template":
            return self._icon_template(ed)
        if what == "best_lapis":
            return self._best_lapis(ed)
        if what in ("skill_form", "skill_desc"):
            from .skillform import SkillForm, DescEditor
            form = SkillForm(ed, t, 0, lambda *_a: None)
            return DescEditor(form) if what == "skill_desc" else form
        if what == "quest_check":
            gi = next(k for k, tb in enumerate(ed.tabs) if ed.doc.tables[tb[0]].title == "Quests")
            from .questcheck import check
            from .refs import ClientRefs
            t = ed.doc.tables[ed.tabs[gi][0]]
            res = check(t.rows[min(5, len(t.rows) - 1)][1], ed.doc, ClientRefs.of(self.sah))
            if not res:
                raise ValueError("quest_check")
            return None
        if what in ("npc_form", "quest_form"):
            want = "Quests" if what == "quest_form" else "Gate-Keepers"
            gi = next(k for k, tb in enumerate(ed.tabs) if ed.doc.tables[tb[0]].title == want)
            ed.nb.select(gi)
            self.w.update()
            kids = ed.trees[gi].get_children()
            ed.trees[gi].selection_set(kids[min(5, len(kids) - 1)])
            return ed.edit_row()
        if what == "quest_map":
            from .questchain import QuestChain
            qm = QuestChain(ed).open_map()
            if not qm.comps:
                raise ValueError("quest_map: sin cadenas")
            return qm
        if what == "quest_wizard":
            from .questwizard import QuestWizard
            return QuestWizard(ed)
        return None

    def _server_ini(self):
        """Los .ini del servidor con ventana propia (solo abrir y cerrar; sin carpeta del servidor no hace nada)."""
        from .tools import _server_file
        from . import srvini_editors as SE
        SE.files_dialog(self.app)
        for name, _k in SE.FILES:
            p = _server_file(name)
            if p:
                with open(p, "rb") as fh:
                    raw = fh.read()
                SE.open_special(self.app, p)
                from ..srvini import IniFile
                if IniFile(raw).to_bytes() != raw:
                    raise ValueError("%s: no queda igual" % name)
        return None

    def _icon_template(self, ed):
        """Una hoja del juego agrandada al doble como plantilla: tiene que verse en celdas de 64."""
        import os
        import tempfile
        from ..iconmaker import IconSet, guess_cell
        from ..texconv import write_png
        from .iconpicker import pick_icon
        st_ = IconSet(self.sah, 1)
        names = st_.sheet_names()
        if not names:
            raise LookupError("icon sheet")
        img = st_.sheet(names[0][0]).img
        big = img.repeat(2, 0).repeat(2, 1)
        if guess_cell(big) != 64:
            raise ValueError("guess_cell x2 = %s" % guess_cell(big))
        path = os.path.join(tempfile.mkdtemp(), "plantilla.png")
        with open(path, "wb") as fh:
            fh.write(write_png(big))
        p = pick_icon(self.w, ed, 1, 1, lambda _i: None)
        p.open_template(path)
        if p.tpl is None or p.tpl.cell != 64:
            raise ValueError("template cell %s" % (p.tpl.cell if p.tpl is not None else None))
        return p

    def _best_lapis(self, ed):
        """Mejores lapisias para una pechera con casillas, con las lapisias del Item.SData abierto."""
        from .. import lapisbest as LB
        from ..sdata.schema import show
        rows = [{k: (show(v) if hasattr(v, "text") else v) for k, v in r.items()} for _m, r in ed.doc.tables[0].rows]
        lap = [r for r in rows if r.get("ItemType") == 30]
        it = next((r for r in rows if r.get("ItemType") == 17 and r.get("Slot", 0) >= 3), None)
        if not lap or it is None:
            raise LookupError("lapis")
        descs = {r["ItemTypeId"]: r.get("Description", "") for r in lap}
        cls = LB.guess_class(it, 4)
        gems, _n = LB.best(it, lap, LB.CLASS_STAT[cls], it["Slot"], None, descs)
        if not any(gems):
            raise ValueError("best_lapis: nada")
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
            self.defs_window()
        threading.Thread(target=work, daemon=True).start()
        wait()

    def defs_window(self):
        """Con base: abrir y cerrar las ventanas que leen la base (no cambian nada)."""
        from .. import dbsession
        from .dbbrowser import Db
        mods = (("defs_tables", "defstables", "DefsTables", True), ("gifts", "gifts", "Gifts", False),
                ("gift_history", "gifts", "GiftHistory", "gm"), ("chat", "chatview", "ChatView", False),
                ("dupes", "dupes", "Dupes", False), ("log_clean", "logclean", "LogClean", False),
                ("item_history", "itemlog", "ItemHistory", False), ("economy", "econlog", "EconomyLog", False),
                ("suspects", "suspects", "Suspects", False), ("sanctions", "sanctionsdlg", "SanctionHistory", "gm"),
                ("gift_pending", "gifts", "PendingList", "gm"), ("player_card", "playercard", "PlayerCard", False),
                ("backup_verify", "backupverify", "BackupVerify", "app"))
        todo = list(mods)

        def step():
            if not todo:
                return self.finish()
            name, mod, cls, how = todo.pop(0)
            before = {str(x) for x in self.app.root.winfo_children()}
            msgs = []
            saved = {k: getattr(messagebox, k) for k in ("showinfo", "showerror", "showwarning")}
            for k in saved:
                setattr(messagebox, k, lambda title=None, message=None, _k=k, **_a: msgs.append(
                    "%s: %s" % (_k, (message or "")[:160])))
            err = None
            try:
                db = Db(dbsession.connect("PS_GameDefs"))
                C = getattr(__import__("sahtool.gui." + mod, fromlist=["x"]), cls)
                if how is True:
                    C(self.app, db)
                elif how == "gm":
                    from ..gmdb import Gm
                    C(self.app.root, Gm(db))
                elif how == "app":
                    C(self.app)
                else:
                    C(self.app.root, db)
            except Exception as e:  # noqa
                err = "%s: %s" % (type(e).__name__, e)

            def close():
                for k, f in saved.items():
                    setattr(messagebox, k, f)
                for wdg in list(self.app.root.winfo_children()):
                    if isinstance(wdg, tk.Toplevel) and str(wdg) not in before and wdg is not self.w:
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
                self.w.after(150, step)
            self.w.after(2500, close)
        step()

    def finish(self):
        p, self.text = st.report(self.lines, self.sah_path)
        bad = sum(1 for lv, _t in self.lines if lv == st.BAD)
        self.state.config(text=(tr("st_done_ok") if not bad else tr("st_done_bad", bad)) +
                          (("   ·   " + tr("st_saved", p)) if p else ""), fg="#1a6e1a" if not bad else "#b01818")
        self.copy_btn.config(state="normal")

    def copy(self):
        self.w.clipboard_clear()
        self.w.clipboard_append(self.text)
