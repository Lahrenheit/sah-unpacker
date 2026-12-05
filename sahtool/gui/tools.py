# -*- coding: utf-8 -*-
"""Boton "Herramientas ▾" de la ventana principal: texturas PNG, quien usa un archivo, verificar cliente,
buscar en los SData, comparar con otro data.sah (y las herramientas de las etapas siguientes).
Cada herramienta recibe la App (ventana principal)."""
import csv
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..archive import path_str, disp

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
        app.root.after(0, fin)

    def fin():
        app.root.config(cursor="")
        app.say("")
        if "e" in box:
            messagebox.showerror(title, box["e"])
        else:
            done(box["r"])
    threading.Thread(target=work, daemon=True).start()


# ------------------------------------------------------------------ menu
def show_menu(app, widget):
    m = tk.Menu(app.root, tearoff=0)
    m.add_command(label=tr("tl_tex_export"), command=lambda: tex_export(app))
    m.add_command(label=tr("tl_tex_import"), command=lambda: tex_import(app))
    m.add_command(label=tr("tl_tex_import_dir"), command=lambda: tex_import_dir(app))
    m.add_command(label=tr("tl_obj_out"), command=lambda: mesh_export(app))
    m.add_command(label=tr("tl_obj_in"), command=lambda: mesh_import(app))
    m.add_separator()
    m.add_command(label=tr("tl_who"), command=lambda: who_uses(app))
    m.add_command(label=tr("tl_verify"), command=lambda: verify(app))
    m.add_command(label=tr("tl_unused"), command=lambda: unused(app))
    m.add_command(label=tr("tl_portals"), command=lambda: portals(app))
    m.add_command(label=tr("tl_quests"), command=lambda: quests(app))
    m.add_command(label=tr("tl_search"), command=lambda: global_search(app))
    m.add_command(label=tr("tl_diff"), command=lambda: diff(app))
    m.add_command(label=tr("tl_history"), command=lambda: history(app))
    m.add_command(label=tr("tl_mods"), command=lambda: mods_dialog(app))
    m.add_command(label=tr("tl_events"), command=lambda: events_dialog(app))
    m.add_command(label=tr("tl_trx_out"), command=lambda: trx_export(app))
    m.add_command(label=tr("tl_trx_in"), command=lambda: trx_import(app))
    m.add_command(label=tr("tl_sign"), command=lambda: sign_dialog(app))
    m.add_command(label=tr("tl_repair"), command=lambda: repair_build(app))
    m.add_separator()
    m.add_command(label=tr("tl_card"), command=lambda: _open_card(app))
    m.add_command(label=tr("tl_sync"), command=lambda: _open_sync(app))
    for key, then in (("tl_gm", "gm"), ("tl_online", "online"), ("tl_drops", "drops"), ("tl_backup", "backup")):
        m.add_command(label=tr(key), command=lambda th=then: _db_tool(app, th))
    for label, fn in getattr(app, "extra_tools", ()):
        if label is None:
            m.add_separator()
        else:
            m.add_command(label=tr(label), command=lambda f=fn: f(app))
    m.add_separator()
    m.add_command(label=tr("log_open"), command=lambda: _open_log(app))
    try:
        m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())
    finally:
        m.grab_release()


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

    def ready(docs):
        win = ResultsWindow(app.root, title, [(tr("tl_col_file"), 170), (tr("tl_col_tab"), 120), ("#", 60),
                                              (tr("tl_col_col"), 160), (tr("tl_col_value"), 220),
                                              (tr("tl_col_name"), 220)], [],
                            on_open=lambda r: open_hit(r), info=tr("tl_search_info", len(docs)))
        bar = tk.Frame(win.w)
        bar.pack(fill="x", padx=8, before=win.t.master)
        tk.Label(bar, text=tr("tl_search_lbl")).pack(side="left")
        q = tk.StringVar()
        ent = tk.Entry(bar, textvariable=q, width=40)
        ent.pack(side="left", padx=4)

        def go(_e=None):
            hits = search_docs(docs, q.get())
            win.set_rows(hits, tr("tl_search_res", q.get(), len(hits)))
        ent.bind("<Return>", go)
        tk.Button(bar, text=tr("tl_search_btn"), command=go).pack(side="left")
        ent.focus_set()

        def open_hit(r):
            app.goto(r[0], then_sdata=True)
    _bg(app, title, lambda: load_docs(s), ready)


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
        ResultsWindow(app.root, title, [(tr("tl_col_kind"), 140), (tr("tl_col_file"), 760)], rows, info=info,
                      extra_buttons=((tr("df_patch_all"), mk), (tr("df_patch_sel"), lambda w: mk(w, True))))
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


def trx_export(app):
    title = tr("tl_trx_out")
    if not _need(app, title):
        return
    p = filedialog.asksaveasfilename(title=title, defaultextension=".csv", initialfile="textos_cliente.csv",
                                     filetypes=[("CSV", "*.csv")], initialdir=app._initdir())
    if p:
        from ..translate import export_texts
        srv = _server_data_dir(app.root, title)
        app.run(export_texts, app.st["s"], p, "cp1252", srv, on_done=app.report(title))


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


def _entry_of(s, path):
    want = path.replace("/", "\\").upper()
    for e in s.root.walk_files():
        if path_str(e.parent.parts() + (e.name,)).upper() == want:
            return e
    return None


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
