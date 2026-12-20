# -*- coding: utf-8 -*-
"""Nombres de los mapas: la lista de Shaiya Essentials, lo que sale del Map.ini / cliente y lo que escribas o
importes vos (se guarda en config)."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ..i18n import tr
from .. import mapnames


def open_dialog(app):
    sah = app.st.get("s")
    from .gatemap import map_ids
    from .tools import _server_file
    mi = _server_file("Map.ini")
    auto = mapnames.all_sources(sah, mi)
    srv = mapnames.server_info(mi) if mi else {}
    areas = mapnames.area_names(sah) if sah is not None else {}
    gates = mapnames.gate_names(sah) if sah is not None else {}
    user = mapnames.user_names()
    ids = sorted(set(map_ids(sah) if sah is not None else []) | set(user) | set(auto) | set(srv))
    w = tk.Toplevel(app.root)
    w.title(tr("mn_title"))
    w.geometry("1100x640")
    tk.Label(w, text=tr("mn_hint"), fg="#555", anchor="w", justify="left", wraplength=1060).pack(fill="x", padx=10,
                                                                                                pady=(8, 4))
    fr = tk.Frame(w)
    fr.pack(fill="both", expand=True, padx=10)
    cols = (("id", tr("we_map"), 50), ("name", tr("mn_name"), 220), ("src", tr("mn_src"), 110),
            ("type", tr("mn_type"), 80), ("gates", tr("mn_gates"), 220), ("areas", tr("mn_areas"), 300))
    tv = ttk.Treeview(fr, columns=[c[0] for c in cols], show="headings")
    for c, lab, wd in cols:
        tv.heading(c, text=lab, anchor="w")
        tv.column(c, width=wd, anchor="w", stretch=c == "areas")
    sb = ttk.Scrollbar(fr, orient="vertical", command=tv.yview)
    tv.configure(yscrollcommand=sb.set)
    tv.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tv.tag_configure("user", foreground="#0b4fa8")
    tv.tag_configure("free", foreground="#888")

    def row(m):
        if m in user:
            nm, src = user[m], tr("mn_src_user")
        elif m in auto:
            nm, src = auto[m][0], tr("mn_src_" + auto[m][1])
        else:
            nm, src = (tr("mn_free") if m in mapnames.FREE_IDS else ""), ""
        t = srv.get(m, {}).get("type", "")
        return (m, nm, src, tr("mn_t_" + t) if t in ("F", "D") else "", " · ".join(gates.get(m, [])[:4]),
                " · ".join(dict.fromkeys(areas.get(m, [])))[:200])

    def fill():
        tv.delete(*tv.get_children())
        for m in sorted(set(ids) | set(user)):
            tv.insert("", "end", iid=str(m), values=row(m), tags=("user",) if m in user else
                      ("free",) if m in mapnames.FREE_IDS and m not in auto else ())
    fill()

    def edit(ev):
        iid = tv.identify_row(ev.y)
        if not iid:
            return
        x, y, wd, ht = tv.bbox(iid, "name")
        var = tk.StringVar(value=tv.set(iid, "name") if int(iid) in user or int(iid) in auto else "")
        e = tk.Entry(tv, textvariable=var)
        e.place(x=x, y=y, width=max(wd, 160), height=ht)
        e.focus_set()
        e.select_range(0, "end")

        def done(_e=None, keep=True):
            v = var.get().strip()
            e.destroy()
            if keep:
                m = int(iid)
                if v and v != (auto.get(m) or ("",))[0]:
                    user[m] = v
                else:
                    user.pop(m, None)
                tv.item(iid, values=row(m), tags=("user",) if m in user else ())
        e.bind("<Return>", done)
        e.bind("<FocusOut>", done)
        e.bind("<Escape>", lambda _e: done(keep=False))
    tv.bind("<Double-1>", edit)

    def import_list():
        p = filedialog.askopenfilename(parent=w, title=tr("mn_import"), filetypes=[("TXT", "*.txt"), ("*", "*.*")])
        if not p:
            return
        with open(p, "rb") as fh:
            raw = fh.read()
        from ..srvini import decode
        got = mapnames.parse_list(decode(raw)[0] if raw[:2] not in (b"\xff\xfe", b"\xfe\xff") else
                                  raw.decode("utf-16"))
        if not got:
            messagebox.showinfo(tr("mn_title"), tr("mn_import_none"), parent=w)
            return
        changed = 0
        for m, n in got.items():
            if (auto.get(m) or ("",))[0] != n and user.get(m) != n:
                user[m] = n
                changed += 1
            ids.append(m)
        fill()
        messagebox.showinfo(tr("mn_title"), tr("mn_import_ok", len(got), changed), parent=w)

    def save():
        mapnames.save_user_names(user)
        w.destroy()

    def clear():
        if messagebox.askyesno(tr("mn_title"), tr("mn_clear_q"), parent=w):
            user.clear()
            fill()
    bar = tk.Frame(w)
    bar.pack(fill="x", padx=10, pady=8)
    tk.Button(bar, text=tr("mn_import") + "...", command=import_list).pack(side="left")
    tk.Button(bar, text=tr("mn_clear"), command=clear).pack(side="left", padx=6)
    if mi:
        tk.Button(bar, text=tr("mi_title") + "...", command=lambda: __import__(
            "sahtool.gui.mapini", fromlist=["x"]).MapIniEditor(app, mi)).pack(side="left")
    tk.Button(bar, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=save).pack(side="right")
    tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
    w.bind("<Escape>", lambda _e: w.destroy())
    return w
