# -*- coding: utf-8 -*-
"""Boton "Herramientas ▾" de la ventana principal: texturas PNG, quien usa un archivo, verificar cliente,
buscar en los SData, comparar con otro data.sah (y las herramientas de las etapas siguientes).
Cada herramienta recibe la App (ventana principal)."""
import csv
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..archive import path_str, disp
from .tkqueue import ensure, post

IMG_EXT = (".dds", ".tga", ".bmp")


# ------------------------------------------------------------------ ventana de resultados
class ResultsWindow:
    """Lista con filtro, exportar CSV y doble clic opcional (on_open(fila))."""

    def __init__(self, root, title, cols, rows, on_open=None, info="", extra_buttons=()):
        w = self.w = tk.Toplevel(root)
        w.title(title)
        w.geometry("980x560")
        self.cols, self.rows, self.on_open = cols, rows, on_open
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=6)
        self.info = tk.Label(top, text=info, anchor="w", justify="left", wraplength=700)
        self.info.pack(side="left", fill="x", expand=True)
        self.info.bind("<Configure>", lambda e: self.info.config(wraplength=max(200, e.width - 8)))
        tk.Label(top, text=tr("search")).pack(side="left")
        self.q = tk.StringVar()
        self._after = None
        self.q.trace_add("write", lambda *_: self._later())
        tk.Entry(top, textvariable=self.q, width=24).pack(side="left", padx=4)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8)
        t = self.t = ttk.Treeview(fr, columns=[str(i) for i in range(len(cols))], show="headings")
        for i, (name, width) in enumerate(cols):
            t.heading(str(i), text=name, anchor="w", command=lambda i=i: self.sort(i))
            t.column(str(i), width=width, anchor="w", stretch=i == len(cols) - 1)
        sb = ttk.Scrollbar(fr, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        if on_open:
            t.bind("<Double-1>", self._open)
            t.bind("<Return>", self._open)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=6)
        tk.Button(bar, text=tr("sd_export_csv"), command=self.export).pack(side="left")
        for label, cmd in extra_buttons:
            tk.Button(bar, text=label, command=lambda c=cmd: c(self)).pack(side="left", padx=4)
        self.count = tk.Label(bar, text="")
        self.count.pack(side="right")
        self._sort = None
        self.fill()

    def _later(self):
        """Filtra un ratito despues de la ultima tecla (con miles de filas no se traba al escribir)."""
        if self._after:
            self.w.after_cancel(self._after)
        self._after = self.w.after(250 if len(self.rows) > 3000 else 0, self.fill)

    def set_rows(self, rows, info=None):
        self.rows = rows
        if info is not None:
            self.info.config(text=info)
        self.fill()

    def fill(self):
        self._after = None
        q = self.q.get().strip().lower()
        self.t.delete(*self.t.get_children())
        n = 0
        for i, r in enumerate(self.rows):
            if q and not any(q in str(x).lower() for x in r):
                continue
            if n < 20000:
                self.t.insert("", "end", iid=str(i), values=[str(x) for x in r])
            n += 1
        self.count.config(text=tr("matches", n, len(self.rows)) if q else str(n))

    def sort(self, col):
        rev = self._sort == col
        self._sort = None if rev else col

        def key(r):
            v = r[col]
            return (0, v, "") if isinstance(v, (int, float)) else (1, 0, str(v).lower())
        self.rows = sorted(self.rows, key=key, reverse=rev)
        self.fill()

    def selected(self):
        return [self.rows[int(i)] for i in self.t.selection()]

    def _open(self, _e=None):
        sel = self.selected()
        if sel:
            self.on_open(sel[0])

    def export(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not p:
            return
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow([c[0] for c in self.cols])
            wr.writerows(self.rows)


def _bg(app, title, fn, done):
    """fn() en un hilo con cursor de espera; done(resultado) en la ventana. Errores en un mensaje."""
    app.root.config(cursor="watch")
    app.say(tr("loading"))
    box = {}

    def work():
        try:
            box["r"] = fn()
        except SystemExit as e:
            box["e"] = str(e)
        except Exception as e:  # noqa
            from .. import errlog
            errlog.exception(title)
            box["e"] = "%s: %s" % (type(e).__name__, e)
        post(fin)

    def fin():
        app.root.config(cursor="")
        app.say("")
        if "e" in box:
            messagebox.showerror(title, box["e"])
        else:
            done(box["r"])
    ensure()
    threading.Thread(target=work, daemon=True).start()


def new_wld(app):
    """Mapa .WLD nuevo (campo plano o dungeon vacio), como "New world" de GX Studio."""
    from ..wldterrain import blank_wld
    title = tr("tl_new_wld")
    d = tk.Toplevel(app.root)
    d.title(title)
    d.transient(app.root)
    kind = tk.StringVar(value="FLD")
    size = tk.StringVar(value="1024")
    from .. import mapnames
    s0 = app.st.get("s")
    used = set()
    if s0 is not None:
        from .gatemap import map_ids
        used = set(map_ids(s0))
    free = [m for m in mapnames.FREE_IDS if m not in used]
    num = tk.StringVar(value=str(free[0]) if free else "")
    tk.Radiobutton(d, text=tr("nw_field"), variable=kind, value="FLD").grid(row=0, column=0, columnspan=2,
                                                                            sticky="w", padx=10, pady=(10, 0))
    tk.Radiobutton(d, text=tr("nw_dungeon"), variable=kind, value="DUN").grid(row=1, column=0, columnspan=2,
                                                                              sticky="w", padx=10)
    tk.Label(d, text=tr("nw_size")).grid(row=2, column=0, sticky="w", padx=10, pady=4)
    from tkinter import ttk
    ttk.Combobox(d, textvariable=size, values=["256", "512", "1024", "2048"], width=8).grid(row=2, column=1,
                                                                                         sticky="w")
    tk.Label(d, text=tr("nw_num")).grid(row=3, column=0, sticky="w", padx=10, pady=4)
    tk.Entry(d, textvariable=num, width=8).grid(row=3, column=1, sticky="w")
    tk.Label(d, text=tr("nw_hint") + "\n" + tr("nw_free_ids", ", ".join(str(m) for m in free[:13]) or "-",
                                                 mapnames.NO_NAME_FROM),
             fg="#666", wraplength=380, justify="left").grid(row=4, column=0, columnspan=2, sticky="w", padx=10)

    def ok():
        try:
            raw = blank_wld(kind.get(), int(size.get() or 1024))
        except ValueError as e:
            messagebox.showerror(title, str(e), parent=d)
            return
        n = num.get().strip()
        if n.isdigit() and int(n) >= mapnames.NO_NAME_FROM and not messagebox.askyesno(
                title, tr("nw_over_110", n, mapnames.NO_NAME_FROM), parent=d):
            return
        name = "%s.wld" % (n or "nuevo")
        s = app.st.get("s")
        save = None
        if n and s is not None and not app.st.get("patch"):
            if _entry_of(s, "world\\" + name) is not None and not messagebox.askyesno(
                    title, tr("nw_exists", name), parent=d):
                return

            def save_new(data, name=name):
                from .sdata_editor import save_many_into_sah
                e = _entry_of(app.st["s"], "world\\" + name)
                save_many_into_sah(app, [(e if e is not None else "world/" + name, data)], title)
            save = save_new
        d.destroy()
        from .wld_editor import WldEditor
        WldEditor(app.root, name, raw, save, s)
    bar = tk.Frame(d)
    bar.grid(row=5, column=0, columnspan=2, pady=10)
    tk.Button(bar, text="OK", width=10, command=ok).pack(side="left", padx=4)
    tk.Button(bar, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="left")


# ------------------------------------------------------------------ menu
def tool_groups(app):
    """[(grupo, [(texto, funcion) o None])]: el menu Herramientas (por tarea) y el buscador de funciones
    (Ctrl+Shift+P)."""
    def db(then):
        return lambda: _db_tool(app, then)

    def mod(name, attr, *a):
        return lambda: getattr(__import__("sahtool.gui." + name, fromlist=["x"]), attr)(app, *a)

    def ci(kind):
        return lambda: __import__("sahtool.gui.clientimport", fromlist=["x"]).ClientImport(app, kind)
    srv = {e[0]: e[1] for e in __import__("sahtool.gui.servertools", fromlist=["x"]).entries(app) if e}

    def s(key):
        lab = tr(key) + "..."
        return (lab, srv[lab]) if lab in srv else False
    groups = [
        (tr("mg_items"), [
            (tr("wm_title") + "...", lambda: __import__("sahtool.gui.weaponmaker", fromlist=["x"]).WeaponMaker(app)),
            (tr("iu_title") + "...", lambda: __import__("sahtool.gui.itmtools", fromlist=["x"]).unused_window(app)),
            (tr("be2_title") + "...", lambda: __import__("sahtool.gui.massedit", fromlist=["x"]).MassEdit(app)),
            (tr("ci_title_item") + "...", ci("Item")),
            (tr("ci_title_setitem") + "...", ci("SetItem")),
            (tr("ci_title_cash") + "...", ci("Cash")),
            (tr("cp2_export") + "...", lambda: __import__("sahtool.gui.contentpack", fromlist=["x"]).PackExport(app)),
            (tr("cp2_import") + "...", lambda: __import__("sahtool.gui.contentpack", fromlist=["x"]).import_pack(app)),
            (tr("ty_title") + "...", lambda: _need(app, tr("ty_title")) and _tryon(app)),
            None,
            (tr("tl_tex_export"), lambda: tex_export(app)),
            (tr("tl_tex_import"), lambda: tex_import(app)),
            (tr("tl_tex_import_dir"), lambda: tex_import_dir(app)),
            (tr("tl_obj_out"), lambda: mesh_export(app)),
            (tr("tl_obj_in"), lambda: mesh_import(app)),
            None,
            (tr("tl_who"), lambda: who_uses(app)),
            (tr("tl_unused"), lambda: unused(app))]),
        (tr("mg_mobs"), [
            (tr("ci_title_monster") + "...", ci("Monster")),
            s("pm_title"), s("dn_title"), s("tp_title"), None,
            s("nd_title"), s("nd2_undo_title")]),
        (tr("mg_world"), [
            (tr("nm_title") + "...", lambda: __import__("sahtool.gui.newmap", fromlist=["x"]).NewMapWizard(app)),
            (tr("plc_title") + "...", lambda: __import__("sahtool.gui.places", fromlist=["x"]).PlacesEditor(app)),
            (tr("tl_new_wld"), lambda: new_wld(app)),
            (tr("mn_title") + "...", lambda: __import__("sahtool.gui.mapnamesdlg", fromlist=["x"]).open_dialog(app)),
            None,
            s("cm_title"), s("wg_title"), s("lvm_title"), s("bz_title")]),
        (tr("mg_text"), [
            (tr("ci_title_quest") + "...", ci("Quest")),
            (tr("tl_quests"), lambda: quests(app)),
            (tr("qm_title") + "...", lambda: quest_map(app)),
            None,
            (tr("tl_trx_out"), lambda: trx_export(app)),
            (tr("tl_trx_in"), lambda: trx_import(app)),
            (tr("tl_trx_flag"), lambda: trx_export(app, True)),
            (tr("tl_trx_list"), lambda: trx_untranslated(app))]),
        (tr("mg_check"), [
            (tr("rv_title") + "...", lambda: __import__("sahtool.gui.review", fromlist=["x"]).review(app)),
            (tr("tl_verify"), lambda: verify(app)),
            (tr("tl_portals"), lambda: portals(app)),
            (tr("tl_search"), lambda: global_search(app)),
            (tr("tl_diff"), lambda: diff(app)),
            (tr("hc_title") + "...", lambda: __import__("sahtool.gui.changelog", fromlist=["x"]).ChangeLog(app))]),
        (tr("mg_patch"), [
            (tr("ps_title") + "...", lambda: patch_changes(app)),
            (tr("tl_history"), lambda: history(app)),
            (tr("tl_mods"), lambda: mods_dialog(app)),
            (tr("tl_events"), lambda: events_dialog(app)),
            (tr("tl_sign"), lambda: sign_dialog(app)),
            (tr("tl_repair"), lambda: repair_build(app)),
            s("pt_menu")]),
        (tr("mg_db"), [
            (tr("tl_gm"), db("gm")),
            (tr("gf_title") + "...", db(lambda d: __import__("sahtool.gui.gifts", fromlist=["x"]).Gifts(app.root, d))),
            (tr("tl_online"), db("online")),
            (tr("cht_title") + "...",
             db(lambda d: __import__("sahtool.gui.chatview", fromlist=["x"]).ChatView(app.root, d))),
            (tr("dp_title") + "...",
             db(lambda d: __import__("sahtool.gui.dupes", fromlist=["x"]).Dupes(app.root, d))),
            (tr("ih_title") + "...",
             db(lambda d: __import__("sahtool.gui.itemlog", fromlist=["x"]).ItemHistory(app.root, d))),
            (tr("eco_title") + "...",
             db(lambda d: __import__("sahtool.gui.econlog", fromlist=["x"]).EconomyLog(app.root, d))),
            (tr("pc2_title") + "...",
             db(lambda d: __import__("sahtool.gui.playercard", fromlist=["x"]).PlayerCard(app.root, d))),
            (tr("sus_title") + "...",
             db(lambda d: __import__("sahtool.gui.suspects", fromlist=["x"]).Suspects(app.root, d))),
            (tr("sn_title") + "...",
             db(lambda d: __import__("sahtool.gui.sanctionsdlg", fromlist=["x"]).SanctionHistory(
                 app.root, __import__("sahtool.gmdb", fromlist=["x"]).Gm(d)))),
            (tr("gwt_title") + "...",
             db(lambda d: __import__("sahtool.gui.gifts", fromlist=["x"]).PendingList(
                 app.root, __import__("sahtool.gmdb", fromlist=["x"]).Gm(d)))),
            s("cr_title"), s("sr_title"),
            None,
            (tr("tl_card"), lambda: _open_card(app)),
            (tr("tl_sync"), lambda: _open_sync(app)),
            (tr("tl_drops"), db("drops")),
            s("dt_title"), s("re_title"),
            (tr("ew_title") + "...", lambda: __import__("sahtool.gui.eventwizard", fromlist=["x"]).EventWizard(app)),
            s("xc_title"),
            None,
            (tr("lcl_title") + "...",
             db(lambda d: __import__("sahtool.gui.logclean", fromlist=["x"]).LogClean(app.root, d))),
            (tr("tl_backup"), db("backup")),
            s("fb_title"),
            (tr("bv_title") + "...", lambda: __import__("sahtool.gui.backupverify", fromlist=["x"]).BackupVerify(app)),
            s("dc_title"),
            (tr("lgv_title") + "...", lambda: __import__("sahtool.gui.serverlogs", fromlist=["x"]).ServerLogs(app))]),
    ]
    used = {e[0] for _g, lst in groups for e in lst if e}
    rest = []
    for e in __import__("sahtool.gui.servertools", fromlist=["x"]).entries(app):
        if e is None:
            if rest and rest[-1] is not None:
                rest.append(None)
        elif e[0] not in used:
            rest.append(e)
    while rest and rest[-1] is None:
        rest.pop()
    groups.append((tr("st_menu"), rest))
    cleaned = []
    for g, lst in groups:
        out = []
        for e in lst:
            if e is False:                       # una funcion del servidor que no esta
                continue
            if e is None and (not out or out[-1] is None):
                continue
            out.append(e)
        while out and out[-1] is None:
            out.pop()
        cleaned.append((g, out))
    return cleaned


# ------------------------------------------------------------------ usadas hace poco
def _remember(label):
    from . import prefs
    lst = [x for x in prefs.get("recent_tools", []) or [] if isinstance(x, str) and x != label]
    prefs.put("recent_tools", [label] + lst[:7])


def _run_tool(label, fn):
    _remember(label)
    return fn()


def recent_items(app, groups=None):
    from . import prefs
    allf = {}
    for _g, lst in (groups or tool_groups(app)):
        for e in lst:
            if e:
                allf.setdefault(e[0], e[1])
    return [(lab, allf[lab]) for lab in prefs.get("recent_tools", []) or [] if lab in allf]


def show_menu(app, widget):
    m = tk.Menu(app.root, tearoff=0)
    m.add_command(label=tr("cp_menu"), command=lambda: command_palette(app))
    m.add_separator()
    groups = tool_groups(app)
    rec = recent_items(app, groups)
    if rec:
        sub = tk.Menu(m, tearoff=0)
        for lab, fn in rec:
            sub.add_command(label=lab, command=lambda lab=lab, fn=fn: _run_tool(lab, fn))
        m.add_cascade(label=tr("mg_recent"), menu=sub)
        m.add_separator()
    for group, items in groups:
        sub = tk.Menu(m, tearoff=0)
        for e in items:
            if e is None:
                sub.add_separator()
            else:
                sub.add_command(label=e[0], command=lambda e=e: _run_tool(e[0], e[1]))
        m.add_cascade(label=group, menu=sub)
    extra = list(getattr(app, "extra_tools", ()))
    if extra:
        m.add_separator()
    for label, fn in extra:
        if label is None:
            m.add_separator()
        else:
            m.add_command(label=tr(label), command=lambda f=fn: f(app))
    m.add_separator()
    m.add_command(label=tr("up_title") + "...", command=lambda: __import__(
        "sahtool.gui.selfupdate", fromlist=["x"]).check(app, quiet=False))
    m.add_command(label=tr("cfg_out") + "...", command=lambda: __import__(
        "sahtool.gui.cfgport", fromlist=["x"]).export_dialog(app))
    m.add_command(label=tr("cfg_in") + "...", command=lambda: __import__(
        "sahtool.gui.cfgport", fromlist=["x"]).import_dialog(app))
    m.add_command(label=tr("st_title") + "...", command=lambda: __import__(
        "sahtool.gui.selftestdlg", fromlist=["x"]).run_dialog(app))
    m.add_command(label=tr("hp_title"), command=lambda: __import__(
        "sahtool.gui.helpdoc", fromlist=["x"]).show(app.root, "tools"))
    m.add_command(label=tr("man_open"), command=lambda: open_manual(app.root))
    m.add_command(label=tr("log_open"), command=lambda: _open_log(app))
    try:
        m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())
    finally:
        m.grab_release()


def _norm(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def command_palette(app):
    """Ctrl+Shift+P: escribir parte del nombre de una funcion y Enter para abrirla."""
    items = []
    for group, lst in tool_groups(app):
        for e in lst:
            if e is not None:
                items.append(("%s  ›  %s" % (e[0].rstrip(". "), group),
                              lambda e=e: _run_tool(e[0], e[1])))
    items.append((tr("man_open"), lambda: open_manual(app.root)))
    d = tk.Toplevel(app.root)
    d.title(tr("cp_title"))
    d.transient(app.root)
    d.geometry("620x420+%d+%d" % (app.root.winfo_rootx() + 80, app.root.winfo_rooty() + 60))
    q = tk.StringVar()
    ent = tk.Entry(d, textvariable=q, font=("Segoe UI", 12))
    ent.pack(fill="x", padx=8, pady=8)
    lb = tk.Listbox(d, font=("Segoe UI", 10), activestyle="dotbox")
    lb.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    shown = []

    def fill(*_a):
        words = _norm(q.get()).split()
        shown[:] = [it for it in items if all(w in _norm(it[0]) for w in words)]
        lb.delete(0, "end")
        for txt, _f in shown:
            lb.insert("end", txt)
        if shown:
            lb.selection_set(0)
            lb.activate(0)

    def run(_e=None):
        sel = lb.curselection()
        if not sel and shown:
            sel = (0,)
        if sel:
            fn = shown[sel[0]][1]
            d.destroy()
            app.root.after(10, fn)

    def move(dlt):
        sel = lb.curselection()
        k = max(0, min(len(shown) - 1, (sel[0] if sel else -1) + dlt))
        lb.selection_clear(0, "end")
        lb.selection_set(k)
        lb.activate(k)
        lb.see(k)
        return "break"
    q.trace_add("write", fill)
    ent.bind("<Return>", run)
    ent.bind("<Down>", lambda _e: move(1))
    ent.bind("<Up>", lambda _e: move(-1))
    lb.bind("<Double-1>", run)
    lb.bind("<Return>", run)
    d.bind("<Escape>", lambda _e: d.destroy())
    fill()
    ent.focus_set()
    return d


def _tryon(app):
    from .tryon import TryOn
    TryOn(app.root, app.st["s"])


def manual_path():
    """manual\\Manual_<IDIOMA>.pdf al lado del .exe (o del codigo); si falta el del idioma, el de otro."""
    from .. import errlog, i18n
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    dirs = [os.path.join(errlog.exe_dir(), "manual"), os.path.join(here, "manual")]
    names = ["Manual_%s.pdf" % i18n.current().upper()] + ["Manual_%s.pdf" % c for c in ("ES", "EN", "PT")]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                return p
    return None


def open_manual(parent=None):
    """Abre el manual de usuario (PDF) en el idioma del programa con el visor de PDF de Windows."""
    p = manual_path()
    if not p:
        from .. import errlog
        messagebox.showinfo(tr("man_open"), tr("man_missing", os.path.join(errlog.exe_dir(), "manual")),
                            parent=parent)
        return
    try:
        if sys.platform == "win32":
            os.startfile(p)  # noqa  (solo Windows)
        else:
            import subprocess
            subprocess.Popen(["xdg-open", p])
    except Exception as e:  # noqa
        messagebox.showerror(tr("man_open"), "%s\n%s" % (p, e), parent=parent)


def _open_log(app):
    from .. import errlog
    errlog.open_log(app.root)


def _open_card(app):
    from .itemcard import open_card
    open_card(app)


def _open_sync(app):
    from .syncdlg import open_sync
    open_sync(app)


def _need(app, title):
    return app.need_sah(title)


def _selected_images(app):
    """Texturas elegidas en la lista (si se elige una carpeta, todas las de adentro)."""
    out = []
    for r in app.selected():
        if r["type"] == 2:
            e = r["obj"]
            if disp(e.name).lower().endswith(IMG_EXT):
                out.append(e)
        else:
            for e in r["obj"].walk_files():
                if disp(e.name).lower().endswith(IMG_EXT):
                    out.append(e)
    return out


# ------------------------------------------------------------------ texturas
def export_textures(s, entries, outdir):
    from ..imaging import read_entry
    from ..texconv import to_rgba, write_png
    from ..progress import Progress
    pr = Progress(len(entries), len(entries))
    ok, bad = 0, []
    for e in entries:
        rel = path_str(e.parent.parts() + (e.name,))
        parts = rel.split("\\")
        dst = os.path.join(outdir, *parts[:-1], os.path.splitext(parts[-1])[0] + ".png")
        try:
            img = to_rgba(parts[-1], read_entry(s, e, 1 << 30))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh:
                fh.write(write_png(img))
            ok += 1
        except Exception as ex:  # noqa
            bad.append("%s: %s" % (rel, ex))
        pr.add(1, rel)
        pr.file_done()
    pr.finish()
    print(tr("tl_tex_exported", ok, outdir))
    if bad:
        print(tr("tl_tex_bad", len(bad)) + "\n  " + "\n  ".join(bad[:15]))


def tex_export(app):
    title = tr("tl_tex_export")
    if not _need(app, title):
        return
    ents = _selected_images(app)
    if not ents:
        messagebox.showinfo(title, tr("tl_tex_pick"))
        return
    d = filedialog.askdirectory(title=title, mustexist=False, initialdir=app._initdir())
    if d:
        app.run(export_textures, app.st["s"], ents, d, on_done=app.report(title))


def tex_import(app):
    """Reemplaza la textura elegida por una imagen (PNG, TGA, BMP o DDS), comprimida igual que la original."""
    title = tr("tl_tex_import")
    if not _need(app, title) or app.readonly(title):
        return
    ents = [e for e in _selected_images(app)]
    if len(ents) != 1:
        messagebox.showinfo(title, tr("tl_tex_pick_one"))
        return
    e = ents[0]
    p = filedialog.askopenfilename(title=title, filetypes=[(tr("tl_images"), "*.png *.tga *.bmp *.dds"),
                                                          (tr("ft_all"), "*.*")])
    if not p:
        return
    from ..imaging import read_entry
    from ..texconv import png_to_texture, dds_info
    src = open(p, "rb").read()
    old = read_entry(app.st["s"], e, 1 << 30)
    name = disp(e.name)
    if p.lower().endswith(".dds") and name.lower().endswith(".dds"):
        data, desc, warn = src, "DDS %dx%d %s mips=%d" % (dds_info(src) or (0, 0, "?", 0)), []
    else:
        try:
            data, desc, warn = png_to_texture(os.path.basename(p), src, old, name)
        except Exception as ex:  # noqa
            messagebox.showerror(title, "%s: %s" % (type(ex).__name__, ex))
            return
    msgs = []
    oi = dds_info(old)
    if "size" in warn and oi:
        msgs.append(tr("tl_tex_size", "%dx%d" % oi[:2]))
    if "alpha" in warn:
        msgs.append(tr("tl_tex_alpha"))
    if msgs and not messagebox.askyesno(title, "\n\n".join(msgs) + "\n\n" + tr("tl_tex_go")):
        return
    from .sdata_editor import save_many_into_sah
    app.say("%s -> %s" % (name, desc))
    save_many_into_sah(app, [(e, data)], title)


def tex_import_dir(app):
    """Carpeta de PNG exportados (misma estructura) -> reemplaza cada textura con el mismo nombre."""
    title = tr("tl_tex_import_dir")
    if not _need(app, title) or app.readonly(title):
        return
    d = filedialog.askdirectory(title=title, initialdir=app._initdir())
    if not d:
        return
    s = app.st["s"]
    by = {}
    for e in s.root.walk_files():
        rel = path_str(e.parent.parts() + (e.name,))
        if rel.lower().endswith(IMG_EXT):
            by.setdefault(os.path.splitext(rel)[0].lower(), e)
    pairs = []
    for dp, _, fns in os.walk(d):
        for fn in fns:
            if fn.lower().endswith(".png"):
                rel = os.path.relpath(os.path.join(dp, os.path.splitext(fn)[0]), d).replace(os.sep, "\\").lower()
                e = by.get(rel)
                if e is not None:
                    pairs.append((os.path.join(dp, fn), e))
    if not pairs:
        messagebox.showinfo(title, tr("tl_tex_none", d))
        return
    if not messagebox.askyesno(title, tr("tl_tex_dir_ask", len(pairs))):
        return

    def work():
        from ..imaging import read_entry
        from ..texconv import png_to_texture
        out, bad = [], []
        for p, e in pairs:
            try:
                data, _, _ = png_to_texture(os.path.basename(p), open(p, "rb").read(), read_entry(s, e, 1 << 30),
                                            disp(e.name))
                out.append((e, data))
            except Exception as ex:  # noqa
                bad.append("%s: %s" % (p, ex))
        return out, bad

    def done(res):
        out, bad = res
        if bad:
            messagebox.showwarning(title, tr("tl_tex_bad", len(bad)) + "\n" + "\n".join(bad[:10]))
        if out:
            from .sdata_editor import save_many_into_sah
            save_many_into_sah(app, out, title)
    _bg(app, title, work, done)


# ------------------------------------------------------------------ quien usa / verificar
def _refs(app, title, then):
    """Indice de referencias del data.sah abierto (se guarda hasta que se vuelve a abrir el archivo)."""
    s = app.st["s"]
    cache = app.st.get("refs_cache")
    if cache and cache[0] is s:
        then(cache[1])
        return
    from ..clientcheck import references

    def done(refs):
        app.st["refs_cache"] = (s, refs)
        then(refs)
    _bg(app, title, lambda: references(s), done)


def who_uses(app):
    title = tr("tl_who")
    if not _need(app, title):
        return
    sel = [r for r in app.selected() if r["type"] == 2]
    if len(sel) != 1:
        messagebox.showinfo(title, tr("tl_who_pick"))
        return
    target = path_str(sel[0]["obj"].parent.parts() + (sel[0]["obj"].name,))

    def show(refs):
        from ..clientcheck import who_uses as wu
        rows = [(src, ", ".join(names)) for src, names in wu(refs, target)]
        info = tr("tl_who_info", target, len(rows))
        ResultsWindow(app.root, title, [(tr("tl_col_file"), 420), (tr("tl_col_as"), 400)], rows,
                      on_open=lambda r: app.goto(r[0]), info=info)
    _refs(app, title, show)


def verify(app):
    title = tr("tl_verify")
    if not _need(app, title):
        return
    s = app.st["s"]

    def run(refs):
        from ..clientcheck import verify as vf

        def show(res):
            res = sorted(res, key=lambda r: r[0] == "ref_list")      # las listas MLX/MLT al final
            rows = [(tr("vf_" + c), src, det) for c, src, det in res]
            counts = {}
            for c, _, _ in res:
                counts[c] = counts.get(c, 0) + 1
            info = tr("tl_verify_info", len(res)) + ("\n" + "  ·  ".join(
                "%s: %d" % (tr("vf_" + c), n) for c, n in sorted(counts.items())) if res else "")
            ResultsWindow(app.root, title, [(tr("tl_col_kind"), 170), (tr("tl_col_file"), 330),
                                            (tr("tl_col_detail"), 460)], rows,
                          on_open=lambda r: app.goto(r[1]), info=info,
                          extra_buttons=[(tr("fx_btn"), lambda rw: fix_refs(app, rw)),
                                         (tr("mp_btn"), lambda rw: pick_model(app, rw))])
        _bg(app, title, lambda: vf(s, refs), show)
    _refs(app, title, run)


# ------------------------------------------------------------------ busqueda global
def global_search(app):
    title = tr("tl_search")
    if not _need(app, title):
        return
    s = app.st["s"]
    from ..clientcheck import load_docs, search_docs

    srv_files = _server_sdata_files()
    SRV = tr("gs_srv_prefix")

    def ready(docs):
        win = ResultsWindow(app.root, title, [(tr("tl_col_file"), 190), (tr("tl_col_tab"), 120), ("#", 60),
                                              (tr("tl_col_col"), 160), (tr("tl_col_value"), 220),
                                              (tr("tl_col_name"), 220)], [],
                            on_open=lambda r: open_hit(r), info=tr("tl_search_info", len(docs)))
        bar = tk.Frame(win.w)
        bar.pack(fill="x", padx=8, before=win.t.master)
        tk.Label(bar, text=tr("tl_search_lbl")).pack(side="left")
        q = tk.StringVar()
        ent = tk.Entry(bar, textvariable=q, width=40)
        ent.pack(side="left", padx=4)
        srv_on = tk.BooleanVar(value=bool(srv_files))
        srv_docs = {}                                  # ruta en disco -> SDataDoc (se abren una vez, sin cifrar)

        def server_docs():
            from ..sdata.formats import SDataDoc
            for path in srv_files:
                if path not in srv_docs:
                    try:
                        with open(path, "rb") as fh:
                            srv_docs[path] = SDataDoc(os.path.basename(path), fh.read())
                    except Exception:  # noqa
                        srv_docs[path] = None
            return [(SRV + os.path.basename(p), d) for p, d in srv_docs.items() if d is not None]

        def go(_e=None):
            pool = list(docs) + (server_docs() if srv_on.get() else [])
            hits = search_docs(pool, q.get())
            win.set_rows(hits, tr("tl_search_res", q.get(), len(hits)))
        ent.bind("<Return>", go)
        tk.Button(bar, text=tr("tl_search_btn"), command=go).pack(side="left")
        tk.Checkbutton(bar, text=tr("gs_server", len(srv_files)) if srv_files else tr("gs_server_none"),
                       variable=srv_on, state="normal" if srv_files else "disabled").pack(side="left", padx=10)
        ent.focus_set()

        def open_hit(r):
            if r[0].startswith(SRV):
                name = r[0][len(SRV):]
                path = next((p for p in srv_files if os.path.basename(p) == name), None)
                if path is None:
                    return
                from .sdata_editor import SDataEditor
                from .svmap_editor import save_file_with_bak
                with open(path, "rb") as fh:
                    raw = fh.read()
                ed = SDataEditor(app.root, name, raw, save_file_with_bak(path), s, origin="server")
                _select_hit(ed, r)
                return
            app.last_sdata_editor = None
            app.goto(r[0], then_sdata=True)
            ed = getattr(app, "last_sdata_editor", None)
            if ed is not None:
                _select_hit(ed, r)
    _bg(app, title, lambda: load_docs(s), ready)


def _bring_sdata(win, title, shown, mine_raw, other_raw, report):
    """Antes de traer un SData del otro cliente: IDs que se pisan y filas tuyas que se pierden.
    Devuelve los bytes a guardar (el archivo del otro, o el tuyo con las filas nuevas) o None = cancelar."""
    from ..sdata.formats import SDataDoc
    from .. import sdatamerge
    name = shown.rsplit("\\", 1)[-1]
    mine, other = SDataDoc(name, mine_raw), SDataDoc(name, other_raw)
    clash, lost, new = sdatamerge.conflicts(mine, other)
    if not clash and not lost:
        return other_raw
    lines = [tr("mg_head", name, len(clash), len(lost), len(new))]
    lines += ["  ≠ %s: %s → %s" % c for c in clash[:8]]
    if len(clash) > 8:
        lines.append("  …")
    lines += ["  − %s: %s" % c for c in lost[:6]]
    if len(lost) > 6:
        lines.append("  …")
    ch = _choose(win.w, title, "\n".join(lines), (tr("mg_merge"), tr("mg_whole"), tr("dlg_cancel")))
    if ch == 0:
        added, skipped = sdatamerge.merge(mine, other)
        report.append(tr("mg_done", name, len(added), len(skipped)))
        return mine.to_bytes()
    if ch == 1:
        return other_raw
    return None


def _choose(parent, title, text, buttons):
    """Ventana con varios botones: devuelve el indice del elegido (o None si se cierra)."""
    d = tk.Toplevel(parent)
    d.title(title)
    d.transient(parent)
    d.resizable(False, False)
    res = {"v": None}
    tk.Label(d, text=text, justify="left", anchor="w", wraplength=620, font=("Segoe UI", 9)).pack(
        fill="x", padx=12, pady=10)
    bar = tk.Frame(d)
    bar.pack(pady=(0, 10))

    def pick(i):
        res["v"] = i
        d.destroy()
    for i, b in enumerate(buttons):
        tk.Button(bar, text=b, command=lambda i=i: pick(i),
                  font=("MS Sans Serif", 9, "bold") if i == 0 else None).pack(side="left", padx=4)
    d.bind("<Escape>", lambda _e: d.destroy())
    d.grab_set()
    d.wait_window()
    return res["v"]


def _server_sdata_files():
    """Los .SData de la carpeta del servidor configurada (PSM_Client\\Bin\\Data), sin repetir."""
    try:
        from .svmap_editor import _load_cfg
        folder = _load_cfg().get("folder", "")
    except Exception:  # noqa
        return []
    out = []
    for sub in ("", "Bin\\Data", "Bin/Data", "Data"):
        d = os.path.join(folder, sub) if folder else ""
        if d and os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                p = os.path.join(d, f)
                if f.lower().endswith(".sdata") and os.path.isfile(p) and \
                        os.path.basename(p).lower() not in {os.path.basename(x).lower() for x in out}:
                    out.append(p)
    return out


def _select_hit(ed, r):
    """En el editor recien abierto: ir a la pestana y la fila del resultado (r = archivo, tabla, fila, ...)."""
    def go(n=0):
        try:
            if not ed.w.winfo_exists():
                return
            ti = next((k for k, tb in enumerate(ed.doc.tables) if tb.title == r[1]), 0)
            for i, tab in enumerate(ed.tabs):
                tv = ed.trees[i]
                if tab[0] == ti and hasattr(ed, "reveal") and getattr(ed, "pages", {}).get(i, {}).get("done"):
                    ed.reveal(i, int(r[2]))
                if tab[0] == ti and tv.exists(str(r[2])):
                    ed.nb.select(i)
                    tv.selection_set(str(r[2]))
                    tv.see(str(r[2]))
                    tv.focus(str(r[2]))
                    return
            if n < 25:                                  # la tabla se sigue llenando por partes
                ed.w.after(300, lambda: go(n + 1))
        except tk.TclError:
            pass
    ed.w.after(400, go)


# ------------------------------------------------------------------ comparar data.sah
def diff(app):
    title = tr("tl_diff")
    a = app.st.get("sah")
    if not a:
        a = filedialog.askopenfilename(title=tr("df_pick_a"), filetypes=[("Shaiya SAH", "*.sah")])
        if not a:
            return
    b = filedialog.askopenfilename(title=tr("df_pick_b"), filetypes=[("Shaiya SAH", "*.sah")],
                                   initialdir=os.path.dirname(os.path.abspath(a)))
    if not b:
        return
    if os.path.abspath(a) == os.path.abspath(b):
        return
    content = messagebox.askyesno(title, tr("df_content_ask"))
    from ..sahdiff import compare

    def show(res):
        rows = [("+ " + tr("df_added"), p) for p in res["added"]] + \
               [("* " + tr("df_changed"), p) for p in res["changed"]] + \
               [("- " + tr("df_removed"), p) for p in res["removed"]]
        info = tr("df_info", os.path.basename(a), os.path.basename(b)) + "\n" + \
            tr("df_sum", len(res["added"]), len(res["changed"]), len(res["removed"]), res["same"])

        def mk(win, selected_only=False):
            only = [r[1] for r in win.selected()] if selected_only else None
            if selected_only and not only:
                return
            from ..patch import next_patch_number, patch_name
            d = filedialog.askdirectory(parent=win.w, title=tr("dlg_server"))
            if not d:
                return
            n = next_patch_number(os.path.join(d, "patch"))
            out = os.path.join(d, "patch", patch_name(n))
            if not messagebox.askyesno(title, tr("df_patch_ask", out), parent=win.w):
                return
            from ..sahdiff import make_patch
            from ..patch import write_ini_value

            def job():
                make_patch(res, out, only=only)
                write_ini_value(os.path.join(d, "UpdateVersion.ini"), "PatchFileVersion", str(n))
            app.run(job, on_done=app.report(title))
        def key_of(shown):
            k = shown.upper()                     # las claves del indice son la ruta en mayusculas
            return k if k in res["ib"] else None

        def open_row(r):
            """Doble clic en un .SData cambiado: que filas y campos son distintos."""
            k = key_of(r[1])
            if k is None or k not in res["ia"] or not r[1].lower().endswith(".sdata"):
                return
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            from .history import diff_docs
            name = r[1].rsplit("\\", 1)[-1]
            try:
                da = SDataDoc(name, read_entry(res["a"], res["ia"][k], 1 << 30))
                db = SDataDoc(name, read_entry(res["b"], res["ib"][k], 1 << 30))
                rows2 = diff_docs(da, db)
            except Exception as ex:  # noqa
                messagebox.showerror(title, str(ex))
                return
            ResultsWindow(app.root, "%s — %s" % (title, name),
                          [(tr("hv_table"), 110), (tr("hv_rowno"), 60), (tr("tl_col_name"), 200),
                           (tr("hv_col"), 140), ("A", 200), ("B", 200)], rows2,
                          info=tr("df_fields_info", os.path.basename(a), os.path.basename(b), len(rows2)))

        def bring(win):
            """Copia los archivos elegidos de B al data.sah abierto en la ventana principal."""
            sel = [r[1] for r in win.selected() if not r[0].startswith("-")]
            if not sel:
                messagebox.showinfo(title, tr("df_bring_pick"), parent=win.w)
                return
            if app.st.get("sah") is None or os.path.abspath(app.st["sah"]) != os.path.abspath(a) or \
                    app.readonly(title):
                messagebox.showinfo(title, tr("df_bring_need", os.path.basename(a)), parent=win.w)
                return
            if not messagebox.askyesno(title, tr("df_bring_q", len(sel), os.path.basename(b)), parent=win.w):
                return
            from ..imaging import read_entry
            from .sdata_editor import save_many_into_sah
            items, merged = [], []
            for shown in sel:
                k = key_of(shown)
                if k is None:
                    continue
                data = read_entry(res["b"], res["ib"][k], 1 << 31)
                cur = _entry_of(app.st["s"], shown.lstrip("\\"))
                if cur is not None and shown.lower().endswith(".sdata"):
                    try:
                        data = _bring_sdata(win, title, shown, read_entry(app.st["s"], cur, 1 << 31), data, merged)
                    except Exception as ex:  # noqa
                        messagebox.showerror(title, "%s: %s" % (shown, ex), parent=win.w)
                        return
                    if data is None:
                        return
                items.append((cur if cur is not None else shown.lstrip("\\").replace("\\", "/"), data))
            if merged:
                messagebox.showinfo(title, "\n".join(merged), parent=win.w)
            save_many_into_sah(app, items, title)
        ResultsWindow(app.root, title, [(tr("tl_col_kind"), 140), (tr("tl_col_file"), 760)], rows, info=info,
                      on_open=open_row,
                      extra_buttons=((tr("df_patch_all"), mk), (tr("df_patch_sel"), lambda w: mk(w, True)),
                                     (tr("df_bring"), bring)))
    _bg(app, title, lambda: compare(a, b, content), show)


# ------------------------------------------------------------------ historial de parches
def history(app):
    title = tr("tl_history")
    d = filedialog.askdirectory(title=tr("dlg_server"), initialdir=app.st.get("hist_dir") or app._initdir())
    if not d:
        return
    app.st["hist_dir"] = d
    from ..patch import patch_history

    def show(rows):
        if not rows:
            messagebox.showinfo(title, tr("hi_none", d))
            return
        names = {"data": tr("hi_data"), "loose": tr("hi_loose"), "delete": tr("hi_delete"),
                 "updater": tr("hi_updater"), "error": "ERROR"}
        out = [("ps%04d" % n, when, names.get(k, k), path, size) for n, when, k, path, size in rows]
        nps = len({r[0] for r in rows})
        ResultsWindow(app.root, title, [(tr("hi_patch"), 70), (tr("hi_date"), 130), (tr("tl_col_kind"), 150),
                                        (tr("tl_col_file"), 440), ("Bytes", 90)], out,
                      info=tr("hi_info", d, nps, len(rows)), on_open=lambda r: app.goto(r[3]))
    _bg(app, title, lambda: patch_history(d), show)


def _db_tool(app, then):
    """Abre la ventana Base de datos y, al conectarse, la herramienta (panel de GM, drops o backup)."""
    from .dbbrowser import DbBrowser
    DbBrowser(app.root, then=then)


# ------------------------------------------------------------------ firma de parches y reparacion
def sign_dialog(app):
    from ..patch import sign_key, new_sign_key, sign_server, SIGN_KEY
    from .. import ed25519
    d = tk.Toplevel(app.root)
    d.title(tr("tl_sign"))
    d.transient(app.root)
    tk.Label(d, text=tr("sg_hint"), justify="left", wraplength=620, fg="#555").pack(fill="x", padx=12, pady=(12, 6))
    info = tk.Label(d, text="", justify="left", anchor="w", font=("Segoe UI", 9, "bold"))
    info.pack(fill="x", padx=12)
    pub = tk.Entry(d, width=80, font=("Courier New", 9))
    pub.pack(fill="x", padx=12, pady=4)
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=12, pady=10)

    def paint():
        k = sign_key()
        pub.config(state="normal")
        pub.delete(0, "end")
        if k:
            info.config(text=tr("sg_have", SIGN_KEY), fg="#1a5e1a")
            pub.insert(0, "PublicKey=" + ed25519.public_key(k).hex())
        else:
            info.config(text=tr("sg_none"), fg="#b22")
        pub.config(state="readonly")
        b_new.config(state="disabled" if k else "normal")

    def create():
        new_sign_key()
        paint()

    def copy():
        d.clipboard_clear()
        d.clipboard_append(pub.get())

    def sign_all():
        srv = filedialog.askdirectory(parent=d, title=tr("dlg_server"))
        if srv:
            app.run(lambda: print(tr("sg_server", sign_server(srv), srv)), on_done=app.report(tr("tl_sign")))
    b_new = tk.Button(bar, text=tr("sg_new"), command=create)
    b_new.pack(side="left")
    tk.Button(bar, text=tr("sq_copy"), command=copy).pack(side="left", padx=6)
    tk.Button(bar, text=tr("sg_all"), command=sign_all).pack(side="left", padx=6)
    tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
    paint()


def repair_build(app):
    title = tr("tl_repair")
    if not messagebox.askokcancel(title, tr("rp_hint")):
        return
    client = filedialog.askdirectory(title=tr("rp_client"))
    if not client:
        return
    if not os.path.isfile(os.path.join(client, "data.sah")):
        messagebox.showerror(title, tr("rp_noclient", client))
        return
    srv = filedialog.askdirectory(title=tr("dlg_server"))
    if not srv:
        return
    from ..repair import build
    app.run(build, client, srv, on_done=app.report(title))


# ------------------------------------------------------------------ traducir el cliente
def _server_data_dir(parent, title):
    """Carpeta de SData del servidor para traducir tambien: la de "Servidor (PSM_Client)..." si esta elegida;
    pregunta si se incluye. None = solo el cliente."""
    p = _server_file("NpcQuest.SData") or _server_file("SetItem.SData")
    if not p:
        if messagebox.askyesno(title, tr("trx_srv_pick"), parent=parent):
            folder = filedialog.askdirectory(parent=parent, title=tr("trx_srv_folder"))
            return folder or None
        return None
    folder = os.path.dirname(p)
    return folder if messagebox.askyesno(title, tr("trx_srv_ask", folder), parent=parent) else None


def trx_export(app, only_flagged=False):
    title = tr("tl_trx_flag" if only_flagged else "tl_trx_out")
    if not _need(app, title):
        return
    p = filedialog.asksaveasfilename(title=title, defaultextension=".csv",
                                     initialfile="textos_sin_traducir.csv" if only_flagged else "textos_cliente.csv",
                                     filetypes=[("CSV", "*.csv")], initialdir=app._initdir())
    if p:
        from ..translate import export_texts
        target = _ask_target(app, title)
        if target is None:
            return
        srv = _server_data_dir(app.root, title)
        app.run(export_texts, app.st["s"], p, "cp1252", srv, only_flagged, target,
                on_done=app.report(title))


def _ask_target(app, title):
    """Idioma al que se traduce el cliente (lo que no este en ese idioma cuenta como sin traducir)."""
    from . import prefs
    from ..i18n import current
    d = tk.Toplevel(app.root)
    d.title(title)
    d.transient(app.root)
    d.resizable(False, False)
    tk.Label(d, text=tr("trx_target_q"), justify="left", wraplength=380).pack(anchor="w", padx=12, pady=(10, 4))
    v = tk.StringVar(value=prefs.get("trx_target", current()))
    for code, key in (("es", "trx_t_es"), ("pt", "trx_t_pt"), ("en", "trx_t_en")):
        tk.Radiobutton(d, text=tr(key), variable=v, value=code).pack(anchor="w", padx=20)
    res = {"v": None}

    def ok():
        res["v"] = v.get()
        prefs.put("trx_target", v.get())
        d.destroy()
    bar = tk.Frame(d)
    bar.pack(pady=8)
    tk.Button(bar, text="OK", width=10, command=ok).pack(side="left")
    tk.Button(bar, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="left", padx=6)
    d.grab_set()
    d.wait_window()
    return res["v"]


def trx_untranslated(app):
    """Donde estan los textos que parecen sin traducir (coreano, otro alfabeto o ingles); doble clic va a la fila."""
    title = tr("tl_trx_list")
    if not _need(app, title):
        return
    from ..clientcheck import load_docs
    from ..translate import entries
    s = app.st["s"]
    target = _ask_target(app, title)
    if target is None:
        return

    def work():
        docs = load_docs(s)
        idx = {}
        for p, doc in docs:
            for t in doc.tables:
                for n, (meta, row) in enumerate(t.rows):
                    from ..sdata.rowkeys import key_text, row_key
                    idx[(p, t.title, key_text(row_key(doc.kind, t.title, meta, row, n)))] = n
        return entries(docs, target, True), idx

    def done(res):
        rows, idx = res
        names = {"ko": tr("trx_f_ko"), "cjk": tr("trx_f_cjk"), "en": tr("trx_f_en")}
        out = [(p, title2, idx.get((p, title2, k), "-"), field, txt.replace("\n", " ")[:200], names.get(f, f))
               for p, title2, k, field, txt, f in rows]
        counts = {}
        for r in rows:
            counts[r[5]] = counts.get(r[5], 0) + 1

        def open_row(r):
            if str(r[2]).isdigit():
                app.last_sdata_editor = None
                app.goto(r[0], then_sdata=True)
                ed = getattr(app, "last_sdata_editor", None)
                if ed is not None:
                    _select_hit(ed, (r[0], r[1], int(r[2])))
        ResultsWindow(app.root, title, [(tr("tl_col_file"), 190), (tr("tl_col_tab"), 110), ("#", 60),
                                        (tr("tl_col_col"), 170), (tr("tl_col_value"), 460), (tr("trx_col_flag"), 110)],
                      out, on_open=open_row,
                      info=tr("trx_list_info", len(out), counts.get("ko", 0), counts.get("cjk", 0), counts.get("en", 0)))
    _bg(app, title, work, done)


def trx_import(app):
    title = tr("tl_trx_in")
    if not _need(app, title) or app.readonly(title):
        return
    p = filedialog.askopenfilename(title=title, filetypes=[("CSV", "*.csv")], initialdir=app._initdir())
    if not p:
        return
    from ..translate import import_texts, import_texts_server, write_server
    s = app.st["s"]
    srv = _server_data_dir(app.root, title)

    def work():
        res = import_texts(s, p)
        sres = import_texts_server(srv, p) if srv else ([], 0, [])
        return res, sres

    def done(res):
        (out, n, problems), (sout, sn, sproblems) = res
        problems = problems + sproblems
        if problems:
            messagebox.showwarning(title, tr("trx_problems", len(problems)) + "\n" + "\n".join(problems[:12]))
        if not out and not sout:
            messagebox.showinfo(title, tr("trx_nothing"))
            return
        if sout and messagebox.askyesno(title, tr("trx_srv_write", sn, len(sout), srv)):
            write_server(sout)
        if out and messagebox.askyesno(title, tr("trx_ask", n, len(out))):
            from .sdata_editor import save_many_into_sah
            save_many_into_sah(app, out, title)
    _bg(app, title, work, done)


# ------------------------------------------------------------------ carpeta de mods -> parche
def mods_dialog(app):
    from .patchdlg import _load_cfg, _save_cfg
    from .. import modsdir
    cfg = _load_cfg()
    title = tr("tl_mods")
    d = tk.Toplevel(app.root)
    d.title(title)
    d.transient(app.root)
    d.geometry("760x520")
    tk.Label(d, text=tr("md_hint"), justify="left", wraplength=730, fg="#555").pack(fill="x", padx=10, pady=(10, 6))
    v_mods = tk.StringVar(value=cfg.get("mods", ""))
    v_srv = tk.StringVar(value=cfg.get("server", ""))
    for label, var in ((tr("md_folder"), v_mods), (tr("dlg_server"), v_srv)):
        r = tk.Frame(d)
        r.pack(fill="x", padx=10, pady=2)
        tk.Label(r, text=label, width=24, anchor="w").pack(side="left")
        tk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True)
        tk.Button(r, text="...", command=lambda v=var: v.set(filedialog.askdirectory(parent=d) or v.get())).pack(
            side="left", padx=4)
    info = tk.Label(d, text="", anchor="w", justify="left")
    info.pack(fill="x", padx=10, pady=(8, 2))
    lb = tk.Listbox(d, height=14)
    lb.pack(fill="both", expand=True, padx=10)
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=10, pady=8)

    def check():
        lb.delete(0, "end")
        m = v_mods.get().strip()
        if not os.path.isdir(m):
            info.config(text=tr("md_nofolder"), fg="#b22")
            return
        changed, gone, _s = modsdir.scan(m)
        info.config(text=tr("md_scan", len(changed), len(gone)) + (
            ("\n" + tr("md_notes", modsdir.notes_of(m)[:120])) if modsdir.notes_of(m) else ""), fg="#1a5e1a")
        for k in sorted(changed):
            lb.insert("end", "+ " + k)
        for k in gone:
            lb.insert("end", "- " + k + "   (" + tr("md_gone_short") + ")")

    def go():
        m, s = v_mods.get().strip(), v_srv.get().strip()
        if not os.path.isdir(m) or not s:
            info.config(text=tr("md_nofolder"), fg="#b22")
            return
        _save_cfg({"mods": m, "server": s})
        d.destroy()
        app.run(modsdir.publish_mods, m, s, on_done=app.report(title))

    def mark():
        m = v_mods.get().strip()
        if os.path.isdir(m) and messagebox.askyesno(title, tr("md_mark_ask"), parent=d):
            _save_cfg({"mods": m})
            modsdir.mark_published(m)
            check()
    tk.Button(bar, text=tr("md_check"), command=check).pack(side="left")
    tk.Button(bar, text=tr("md_publish"), font=("MS Sans Serif", 9, "bold"), command=go).pack(side="left", padx=6)
    tk.Button(bar, text=tr("md_mark"), command=mark).pack(side="left", padx=6)
    tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
    if v_mods.get():
        check()


def events_dialog(app):
    from .eventsdlg import EventsDialog
    EventsDialog(app)


def remind_events(app):
    """Al abrir: si un evento del servidor ya tiene que empezar o terminar, lo dice en la barra de estado."""
    try:
        from .patchdlg import _load_cfg
        from .. import events as E
        srv = _load_cfg().get("server", "")
        if srv and os.path.isdir(srv):
            due = [(ev["name"], E.due(ev)) for ev in E.list_events(srv) if E.due(ev)]
            if due:
                app.say(tr("ev_remind", ", ".join("%s (%s)" % (n, tr("ev_due_" + d)) for n, d in due)))
    except Exception:  # noqa
        pass


# ------------------------------------------------------------------ mallas .3DO / .3DC <-> OBJ
def _one_mesh(app, title):
    sel = [r for r in app.selected() if r["type"] == 2 and disp(r["obj"].name).lower().endswith((".3do", ".3dc"))]
    if len(sel) != 1:
        messagebox.showinfo(title, tr("ob_pick"))
        return None
    return sel[0]["obj"]


def mesh_export(app):
    title = tr("tl_obj_out")
    if not _need(app, title):
        return
    e = _one_mesh(app, title)
    if e is None:
        return
    from ..imaging import read_entry
    from ..model3d import meshio
    name = disp(e.name)
    p = filedialog.asksaveasfilename(title=title, defaultextension=".obj", initialfile=name.rsplit(".", 1)[0] + ".obj",
                                     filetypes=[("Wavefront OBJ", "*.obj")], initialdir=app._initdir())
    if not p:
        return
    s = app.st["s"]
    try:
        data = read_entry(s, e, 1 << 30)
        stem = os.path.splitext(os.path.basename(p))[0]
        kind = meshio.kind_of(name)
        tex_png = None
        if kind == "rigid":                          # la textura del .3DO va como .png al lado
            tex = meshio.parse(data, kind)["texture"]
            from ..model3d.scenes import SahAssets
            from ..texconv import to_rgba, write_png
            a = SahAssets(s)
            tp = a.texture_path(tex, _tex_folders(e)) if tex else None
            if tp:
                tex_png = stem + ".png"
                with open(os.path.join(os.path.dirname(p), tex_png), "wb") as fh:
                    fh.write(write_png(to_rgba(tp, a.read(tp))))
        obj, _tex = meshio.to_obj(data, kind, name, stem + ".mtl")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(obj)
        with open(os.path.join(os.path.dirname(p), stem + ".mtl"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("newmtl %s\nKd 1 1 1\n%s" % (name.rsplit(".", 1)[0], ("map_Kd %s\n" % tex_png) if tex_png else ""))
    except Exception as ex:  # noqa
        messagebox.showerror(title, "%s: %s" % (type(ex).__name__, ex))
        return
    messagebox.showinfo(title, tr("ob_out_done", p))


def mesh_import(app):
    title = tr("tl_obj_in")
    if not _need(app, title) or app.readonly(title):
        return
    e = _one_mesh(app, title)
    if e is None:
        return
    p = filedialog.askopenfilename(title=title, filetypes=[("Wavefront OBJ", "*.obj")], initialdir=app._initdir())
    if not p:
        return
    from ..imaging import read_entry
    from ..model3d import meshio
    name = disp(e.name)
    kind = meshio.kind_of(name)
    s = app.st["s"]
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        new, info = meshio.from_obj(text, read_entry(s, e, 1 << 30), kind)
    except Exception as ex:  # noqa
        messagebox.showerror(title, "%s: %s" % (type(ex).__name__, ex))
        return
    msg = tr("ob_info", name, info["old_verts"], info["verts"], info["faces"])
    if kind == "skin":
        msg += "\n\n" + tr("ob_skin")
        if info.get("far"):
            msg += "\n" + tr("ob_far", info["far"])
    if not messagebox.askyesno(title, msg + "\n\n" + tr("ob_go")):
        return
    items = [(e, new)]
    if kind == "rigid":                               # textura del .mtl (map_Kd) -> la del modelo, si se quiere
        img = _mtl_texture(p, text)
        tex = meshio.parse(new, kind)["texture"]
        if img and tex:
            from ..model3d.scenes import SahAssets
            a = SahAssets(s)
            tp = a.texture_path(tex, _tex_folders(e))
            te = _entry_of(s, tp) if tp else None
            if te is not None and messagebox.askyesno(title, tr("ob_tex_ask", os.path.basename(img), tp)):
                from ..texconv import png_to_texture
                try:
                    data, _d, _w = png_to_texture(img, open(img, "rb").read(), a.read(tp), tp)
                    items.append((te, data))
                except Exception as ex:  # noqa
                    messagebox.showwarning(title, "%s: %s" % (type(ex).__name__, ex))
    from .sdata_editor import save_many_into_sah
    save_many_into_sah(app, items, title)


def _mtl_texture(obj_path, text):
    import re
    m = re.search(r"^mtllib\s+(.+)$", text, re.M)
    if not m:
        return None
    mtl = os.path.join(os.path.dirname(obj_path), m.group(1).strip())
    try:
        with open(mtl, encoding="utf-8", errors="replace") as fh:
            k = re.search(r"^\s*map_Kd\s+(.+)$", fh.read(), re.M)
    except OSError:
        return None
    if not k:
        return None
    img = os.path.join(os.path.dirname(mtl), k.group(1).strip())
    return img if os.path.isfile(img) else None


def _count_files(folder):
    n = len(folder.files)
    for f in folder.folders:
        n += _count_files(f)
    return n


def _entry_of(s, path):
    """La entrada del data.sah para esa ruta (o None). Usa un indice guardado en el Sah (antes se recorrian los
    40.000 archivos en cada llamada: 0,3 s cada vez); si el arbol cambio, se vuelve a armar."""
    want = path.replace("/", "\\").upper()
    idx = getattr(s, "_sah_tool_index", None)
    if idx is not None:
        e = idx.get(want)
        if e is not None and e.parent is not None and any(x is e for x in e.parent.files):
            return e
        if e is None and idx.get("\0count") == _count_files(s.root):
            return None
    idx = {}
    for e in s.root.walk_files():
        idx.setdefault(path_str(e.parent.parts() + (e.name,)).upper(), e)
    idx["\0count"] = _count_files(s.root)
    try:
        s._sah_tool_index = idx
    except AttributeError:
        pass
    e = idx.get(want)
    return e if e is not None and not isinstance(e, int) else None


def _tex_folders(e):
    """Carpetas donde buscar la textura de un modelo: <carpeta>/DDS, la de arriba /DDS y la misma carpeta."""
    parts = [disp(x) for x in e.parent.parts() if x]
    out = []
    for k in (len(parts), len(parts) - 1):
        if k > 0:
            base = "/".join(parts[:k])
            out += [base + "/DDS", base]
    return tuple(dict.fromkeys(out))


# ------------------------------------------------------------------ meter archivos nuevos en el data.sah
def _add_files(app, files, title):
    """files = [(parts_de_la_carpeta, nombre, bytes)] -> se agregan al data.sah abierto (como Anadir)."""
    import tempfile
    from ..ops import modify_sah
    from ..util import fs_to_raw
    tmps, adds = [], []
    for parts, name, data in files:
        fd, tmp = tempfile.mkstemp(prefix="fix_")
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        tmps.append(tmp)
        adds.append(dict(kind="f", parts=tuple(parts), name=name if isinstance(name, bytes) else fs_to_raw(name),
                         src=tmp))

    def done(text):
        for t in tmps:
            try:
                os.remove(t)
            except OSError:
                pass
        app.st.pop("refs_cache", None)
        app.after_edit(title)(text)
    app.run(modify_sah, app.st["sah"], (), adds, on_done=done)


def _cat_of(display):
    """Texto de la columna Tipo de Verificar -> categoria (ref, ref_list, model...)."""
    for c in ("outside", "ref", "ref_list", "ref_sound", "model", "icon", "model_file", "icon_file", "error"):
        if tr("vf_" + c) == display:
            return c
    return ""


# ------------------------------------------------------------------ arreglar referencias rotas
class FixRefDialog:
    """Para un archivo que falta: copiar uno parecido con ese nombre, o poner uno neutro (gris / silencio)."""

    def __init__(self, app, rows, refs):
        from .. import checks
        self.app, self.rows, self.refs = app, rows, refs
        s = app.st["s"]
        self.s = s
        self.by_key = checks.entries_by_key(s)
        self.paths = [checks.path_of(e) for e in self.by_key.values()]
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("fx_title"))
        w.geometry("820x480")
        w.transient(app.root)
        self.i = 0
        self.head = tk.Label(w, text="", justify="left", anchor="w", font=("Segoe UI", 10, "bold"), wraplength=790)
        self.head.pack(fill="x", padx=10, pady=(10, 2))
        self.where = tk.Label(w, text="", justify="left", anchor="w", fg="#555", wraplength=790)
        self.where.pack(fill="x", padx=10)
        tk.Label(w, text=tr("fx_similar"), anchor="w").pack(fill="x", padx=10, pady=(8, 0))
        self.lb = tk.Listbox(w, height=10)
        self.lb.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("fx_copy"), command=self.copy_similar).pack(side="left")
        self.bneutral = tk.Button(bar, text=tr("fx_neutral"), command=self.neutral)
        self.bneutral.pack(side="left", padx=6)
        tk.Button(bar, text=tr("fx_neutral_all", len(rows)), command=self.neutral_all).pack(side="left")
        tk.Button(bar, text=tr("fx_skip"), command=self.next).pack(side="right")
        self.pending = []            # [(parts, nombre, bytes)]
        self.show()

    def cur(self):
        return self.rows[self.i]

    def show(self):
        from .. import checks
        if self.i >= len(self.rows):
            return self.finish()
        src, name = self.cur()
        self.head.config(text=tr("fx_missing", name, self.i + 1, len(self.rows)))
        self.folder = checks.target_folder(self.s, src, self.refs, self.by_key)
        fold = "\\".join(disp(p) for p in self.folder[1:]) if self.folder else "?"
        self.where.config(text=tr("fx_where", src, fold))
        self.sugg = checks.suggest(name, self.paths)
        self.lb.delete(0, "end")
        for p in self.sugg:
            self.lb.insert("end", p)
        if self.sugg:
            self.lb.selection_set(0)
        self.bneutral.config(state="normal" if checks.placeholder(name) else "disabled")

    def _put(self, data, name=None):
        src, missing = self.cur()
        name = name or missing
        if self.folder is None:
            messagebox.showinfo(tr("fx_title"), tr("fx_nofolder"), parent=self.w)
            return
        self.pending.append((self.folder, name, data))
        self.next()

    def copy_similar(self):
        from ..imaging import read_entry
        sel = self.lb.curselection()
        if not sel:
            return
        p = self.sugg[sel[0]]
        e = _entry_of(self.s, p)
        if e is not None:
            # misma extension que la copiada (.dds con nombre .tga no lo lee nadie); el juego busca la imagen
            # por nombre sin importar si es .tga o .dds
            stem = self.cur()[1].rsplit(".", 1)[0]
            self._put(read_entry(self.s, e, 1 << 30), stem + "." + p.rsplit(".", 1)[-1])

    def neutral(self):
        from .. import checks
        data = checks.placeholder(self.cur()[1])
        if data:
            self._put(data)

    def neutral_all(self):
        from .. import checks
        while self.i < len(self.rows):
            src, name = self.cur()
            data = checks.placeholder(name)
            folder = checks.target_folder(self.s, src, self.refs, self.by_key)
            if data and folder is not None:
                self.pending.append((folder, name, data))
            self.i += 1
        self.finish()

    def next(self):
        self.i += 1
        self.show()

    def finish(self):
        files, seen = [], set()
        for parts, name, data in self.pending:
            k = (parts, name.lower())
            if k not in seen:
                seen.add(k)
                files.append((parts, name, data))
        self.w.destroy()
        if not files:
            return
        if self.app.readonly(tr("fx_title")):
            return
        if messagebox.askyesno(tr("fx_title"), tr("fx_ask", len(files), "\n".join(
                "  " + n for _p, n, _d in files[:12]) + ("\n  ..." if len(files) > 12 else ""))):
            _add_files(self.app, files, tr("fx_title"))


def fix_refs(app, rw):
    rows = [(r[1], r[2]) for r in (rw.selected() or [])
            if _cat_of(r[0]) in ("ref", "ref_sound", "ref_list")]
    if not rows:
        messagebox.showinfo(tr("fx_title"), tr("fx_pick"), parent=rw.w)
        return
    cache = app.st.get("refs_cache")
    if not cache or cache[0] is not app.st["s"]:
        return
    FixRefDialog(app, rows, cache[1])


# ------------------------------------------------------------------ elegir un modelo valido
class ModelPick:
    """Item con Model fuera de la tabla: lista los modelos de su .ITM / .MLT, se ven en 3D y se elige uno."""

    def __init__(self, app, type_, typeid, table_path, current):
        from .model3d_view import ModelViewer
        from ..clientcheck import _load
        self.app, self.t, self.tid, self.path = app, type_, typeid, table_path
        self.s = app.st["s"]
        assets = ModelViewer.assets_for(self.s)
        p, doc = _load(assets, table_path)
        if doc is None:
            raise ValueError(tr("mp_cant", table_path))
        self.path = p
        meshes = [m.get("Name") for m in doc.root.get("Meshes", [])]
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("mp_title"))
        w.geometry("560x520")
        tk.Label(w, text=tr("mp_head", type_, typeid, current, p, len(doc.tables[0].rows)), justify="left",
                 anchor="w", wraplength=530).pack(fill="x", padx=10, pady=8)
        self.lb = tk.Listbox(w)
        self.lb.pack(fill="both", expand=True, padx=10)
        for i, (_m, r) in enumerate(doc.tables[0].rows):
            mi = r.get("MeshIndex", -1)
            nm = meshes[mi].text if 0 <= mi < len(meshes) and hasattr(meshes[mi], "text") else "?"
            self.lb.insert("end", "#%d  %s" % (i, nm))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sd_3d"), command=self.view).pack(side="left")
        tk.Button(bar, text=tr("mp_use"), font=("MS Sans Serif", 9, "bold"), command=self.use).pack(side="left",
                                                                                                padx=6)
        self.lb.bind("<Double-1>", lambda _e: self.view())

    def _sel(self):
        s = self.lb.curselection()
        return s[0] if s else None

    def view(self):
        from .model3d_view import ModelViewer
        i = self._sel()
        if i is not None:
            try:
                ModelViewer(self.w, self.s, self.path, i)
            except Exception as e:  # noqa
                messagebox.showerror(tr("m3d_title"), str(e), parent=self.w)

    def use(self):
        i = self._sel()
        if i is None or self.app.readonly(tr("mp_title")):
            return
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from .sdata_editor import save_many_into_sah
        e = _entry_of(self.s, "Item\\Item.SData")
        if e is None:
            return
        doc = SDataDoc("Item.SData", read_entry(self.s, e, 1 << 30))
        n = 0
        for _m, r in doc.tables[0].rows:
            if (r.get("ItemType"), r.get("ItemTypeId")) == (self.t, self.tid):
                r["Model"] = i
                n += 1
        if n:
            self.w.destroy()
            save_many_into_sah(self.app, [(e, doc.to_bytes())], tr("mp_title"))


def pick_model(app, rw):
    import re
    for r in rw.selected() or []:
        if _cat_of(r[0]) != "model" or r[1] != "Item.SData":
            continue
        m = re.search(r"\((\d+)/(\d+)\) -> (\S+) #(\d+)", r[2])
        if m:
            try:
                ModelPick(app, int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(4)))
            except Exception as e:  # noqa
                messagebox.showerror(tr("mp_title"), str(e), parent=rw.w)
            return
    messagebox.showinfo(tr("mp_title"), tr("mp_pick"), parent=rw.w)


# ------------------------------------------------------------------ archivos sin uso
def unused(app):
    title = tr("tl_unused")
    if not _need(app, title):
        return
    s = app.st["s"]

    def run(refs):
        from ..checks import unused_files

        def show(res):
            total = sum(n for _p, n in res)
            rows = [(p, n, "%.1f KB" % (n / 1024.0)) for p, n in res]

            def delete(rw):
                sel = rw.selected()
                if not sel or app.readonly(title):
                    return
                if not messagebox.askyesno(title, tr("un_ask", len(sel)), parent=rw.w):
                    return
                from ..ops import modify_sah
                remove = []
                for p, _n, _k in sel:
                    e = _entry_of(s, p)
                    if e is not None:
                        remove.append(("f", e.parent.parts(), e.name))
                rw.w.destroy()
                app.run(modify_sah, app.st["sah"], remove, (), on_done=app.after_edit(title))
            ResultsWindow(app.root, title, [(tr("tl_col_file"), 520), ("Bytes", 110), ("KB", 110)], rows,
                          on_open=lambda r: app.goto(r[0]), info=tr("un_info", len(rows), total / 1048576.0),
                          extra_buttons=[(tr("un_delete"), delete)])
        _bg(app, title, lambda: unused_files(s, refs), show)
    _refs(app, title, run)


# ------------------------------------------------------------------ portales y quests
def _server_file(name):
    """Archivo del PSM_Client configurado en "Servidor (PSM_Client)" (Bin\\Data\\name), o None."""
    try:
        from .svmap_editor import _load_cfg
        folder = _load_cfg().get("folder", "")
    except Exception:  # noqa
        return None
    for sub in ("", "Bin\\Data", "Bin/Data", "Data"):
        p = os.path.join(folder, sub, name) if folder else ""
        if p and os.path.isfile(p):
            return p
    return None


def _docs_by_name(s):
    from ..clientcheck import load_docs
    return {p.rsplit("\\", 1)[-1].lower(): (p, d) for p, d in load_docs(s)}


def portals(app):
    title = tr("tl_portals")
    if not _need(app, title):
        return
    s = app.st["s"]

    def work():
        from ..checks import check_portals
        nq = _docs_by_name(s).get("npcquest.sdata")
        return check_portals(s, nq[1] if nq else None)

    def show(res):
        ResultsWindow(app.root, title, [(tr("tl_col_file"), 220), (tr("ck_col_what"), 330),
                                        (tr("tl_col_detail"), 420)], res,
                      on_open=lambda r: app.goto(r[0] if "\\" in r[0] else "Npc\\NpcQuest.SData"),
                      info=tr("ck_portals_info", len(res)))
    _bg(app, title, work, show)


def open_sdata_editor(app, path):
    """Abre path (ruta dentro del data.sah) en el editor de SData, como el boton SData, y devuelve el editor."""
    from ..imaging import read_entry
    from .sdata_editor import SDataEditor, save_into_sah
    e = _entry_of(app.st["s"], path)
    if e is None:
        messagebox.showinfo(tr("sd_title"), tr("ci_no_file", path), parent=app.root)
        return None
    ed = SDataEditor(app.root, disp(e.name), read_entry(app.st["s"], e, 1 << 30),
                     lambda data: save_into_sah(app, e, data), app.st["s"], path=path)
    app.last_sdata_editor = ed
    return ed


def quest_map(app):
    """Herramientas: abre el NpcQuest.SData del cliente, la Cadena de misiones y el mapa de cadenas."""
    if not _need(app, tr("qm_title")):
        return
    ed = open_sdata_editor(app, "Npc\\NpcQuest.SData")
    if ed is None:
        return

    def go(n=0):
        pages = getattr(ed, "pages", {})
        if (not pages or not all(p.get("done") for p in pages.values())) and n < 100:
            app.root.after(100, lambda: go(n + 1))
            return
        from .questchain import QuestChain
        QuestChain(ed).open_map()
    go()


def quests(app):
    title = tr("tl_quests")
    if not _need(app, title):
        return
    s = app.st["s"]

    def work():
        from ..checks import check_quests, item_keys, mob_ids
        from ..sdata.formats import SDataDoc
        docs = _docs_by_name(s)
        items = item_keys(docs["item.sdata"][1]) if "item.sdata" in docs else None
        mobs = mob_ids(docs["monster.sdata"][1]) if "monster.sdata" in docs else None
        out = []
        if "npcquest.sdata" in docs:
            out += check_quests(docs["npcquest.sdata"][1], items, mobs, docs["npcquest.sdata"][0])
        srv = _server_file("NpcQuest.SData")
        if srv:
            with open(srv, "rb") as fh:
                out += check_quests(SDataDoc("NpcQuest.SData", fh.read()), items, mobs, srv)
        return out, srv

    def show(res):
        rows, srv = res
        info = tr("ck_quests_info", len(rows)) + ("\n" + tr("ck_quests_srv", srv) if srv else
                                                   "\n" + tr("ck_quests_nosrv"))
        ResultsWindow(app.root, title, [(tr("tl_col_file"), 260), ("Quest", 300), (tr("tl_col_detail"), 420)], rows,
                      on_open=lambda r: app.goto("Npc\\NpcQuest.SData") if not os.path.isabs(r[0]) else None,
                      info=info)
    _bg(app, title, work, show)


def offer_patch(app, parent=None):
    """Despues de importar o crear algo en el data.sah: ofrecer armar el parche con lo que cambio (para no olvidar
    archivos al publicarlo a los jugadores)."""
    from . import prefs
    if not prefs.get("offer_patch", True):
        return
    if messagebox.askyesno(tr("ps_title"), tr("ps_offer"), parent=parent or app.root):
        patch_changes(app)


def patch_changes(app):
    """Los archivos del cliente que cambiaron desde el ultimo parche (o desde el .bak) y armar un parche con ellos."""
    from .. import patchsince
    title = tr("ps_title")
    sah_path = app.st.get("sah")
    if not sah_path or app.st.get("patch"):
        messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
        return
    app.root.config(cursor="watch")
    app.root.update_idletasks()
    try:
        cur, rows, gone, since = patchsince.changed(sah_path)
    finally:
        app.root.config(cursor="")
    if since is None:
        messagebox.showinfo(title, tr("ps_nobase"), parent=app.root)
        return
    shown = [(p, tr("ps_k_" + k), "%.1f KB" % (e.size / 1024.0)) for p, e, k in rows]
    shown += [(p, tr("ps_k_gone"), "") for p in gone]

    def make(win):
        if not rows:
            messagebox.showinfo(title, tr("ps_none"), parent=win.w)
            return
        from .history import base_dir
        import time as _t
        from ..imaging import read_entry
        out = os.path.join(base_dir(), "parche_pendiente", _t.strftime("%Y%m%d_%H%M%S"))
        for p, e, _k in rows:
            dst = os.path.join(out, *p.split("\\"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh:
                fh.write(read_entry(cur, e, 1 << 31))
        from .patchdlg import PatchDialog

        def done(text):
            app.report(tr("btn_mkpatch"))(text)
        dlg = PatchDialog(app.root, sah_path, lambda fn, *a: app.run(fn, *a, on_done=done))
        dlg.use_changes.set(False)
        dlg.data_dir.set(out)
        if gone:
            messagebox.showinfo(title, tr("ps_gone_note", len(gone)), parent=dlg.win)

    def mark(win):
        patchsince.save_snapshot(sah_path)
        messagebox.showinfo(title, tr("ps_marked"), parent=win.w)
        win.w.destroy()
    ResultsWindow(app.root, title, [(tr("wl_file"), 520), (tr("ps_what"), 120), (tr("sb_size"), 90)], shown,
                  info=tr("ps_info", len(rows), len(gone), tr("ps_since_bak") if since == "bak" else since),
                  extra_buttons=[(tr("ps_make"), make), (tr("ps_mark"), mark)])
