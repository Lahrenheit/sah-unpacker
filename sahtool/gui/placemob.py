# -*- coding: utf-8 -*-
"""Poner un monstruo en un lugar del mapa, con los pasos revisados:

  1. el monstruo esta en el Monster.SData del cliente (el MobID es el numero de fila);
  2. esta en PS_GameDefs.dbo.Mobs con el mismo MobID (el servidor EP6 lee los monstruos de la base);
  3. tiene drops en PS_GameDefs.dbo.MobItems (si no, no deja nada);
  4. el lugar elegido se puede pisar (mascara del .svmap): si toda el area es pared no aparece nada;
  5. no mas de 50 del mismo monstruo por area (el servidor crea todos al arrancar);
  6. se guarda el area en el .svmap del servidor (con .bak y version) y se reinicia ps_game.

Tambien "Monstruo nuevo": copia el elegido al final del Monster.SData del cliente con otro nombre y arma el SQL que lo
copia en Mobs y MobItems con el MobID nuevo."""
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from ..i18n import tr
from ..sdata.schema import show


class PlaceMob:
    def __init__(self, app, mob=None):
        from .tools import _entry_of, _server_file
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from .. import mapnames
        self.app = app
        title = tr("pm_title")
        self.sah = app.st.get("s")
        if self.sah is None:
            messagebox.showinfo(title, tr("gt_no_sah"), parent=app.root)
            return
        self.mentry = _entry_of(self.sah, "Monster\\Monster.SData")
        if self.mentry is None:
            messagebox.showinfo(title, tr("pm_no_mobs"), parent=app.root)
            return
        if not _server_file("Map.ini"):
            messagebox.showinfo(title, tr("nm_need"), parent=app.root)
            return
        from .monster_extra import map_dir
        self.dir = map_dir(app.root)
        if not self.dir or not os.path.isdir(self.dir):
            return
        self.doc = SDataDoc("Monster.SData", read_entry(self.sah, self.mentry, 1 << 30))
        self.mobs = [(show(r.get("MobName", "")).strip(), r.get("Level", 0)) for _m, r in self.doc.tables[0].rows]
        self.files = sorted((f for f in os.listdir(self.dir) if f.lower().endswith(".svmap") and f[:-6].isdigit()),
                            key=lambda f: int(f[:-6]))
        self.known = mapnames.names(self.sah)
        self.label = lambda m: mapnames.label(None, m, self.known)  # noqa: E731
        self.pos, self.db_state = None, None
        w = self.w = tk.Toplevel(app.root)
        w.title(title)
        w.geometry("1040x640")
        tk.Label(w, text=tr("pm_hint"), fg="#555", anchor="w", justify="left", wraplength=1000).pack(
            fill="x", padx=10, pady=(8, 4))
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10)
        left = tk.LabelFrame(body, text=tr("pm_mob"), padx=6, pady=4)
        left.pack(side="left", fill="both", expand=True)
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(left, textvariable=self.q).pack(fill="x")
        self.tv = ttk.Treeview(left, columns=("id", "name", "lv"), show="headings", height=16, selectmode="browse")
        for c, t, wd in (("id", "MobID", 60), ("name", tr("tl_col_name"), 220), ("lv", "Lv", 50)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "name")
        self.tv.pack(fill="both", expand=True, pady=4)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.mob_changed())
        tk.Button(left, text=tr("pm_new_mob"), command=self.new_mob).pack(anchor="w")

        right = tk.LabelFrame(body, text=tr("pm_where"), padx=8, pady=4)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        tk.Label(right, text=tr("we_map")).grid(row=0, column=0, sticky="w")
        self.map_cb = ttk.Combobox(right, state="readonly", width=44)
        self.map_cb.grid(row=0, column=1, columnspan=3, sticky="w", pady=2)
        self.map_cb.bind("<<ComboboxSelected>>", lambda e: self.check())
        tk.Label(right, text=tr("pm_size")).grid(row=1, column=0, sticky="w")
        self.size = tk.StringVar(value="12")
        tk.Entry(right, textvariable=self.size, width=6, justify="right").grid(row=1, column=1, sticky="w")
        tk.Label(right, text=tr("pm_count")).grid(row=1, column=2, sticky="e")
        self.count = tk.StringVar(value="5")
        tk.Entry(right, textvariable=self.count, width=6, justify="right").grid(row=1, column=3, sticky="w")
        for v in (self.size, self.count):
            v.trace_add("write", lambda *_: self.check())
        tk.Button(right, text=tr("pm_pick"), command=self.pick).grid(row=2, column=0, columnspan=2, sticky="w",
                                                                     pady=6)
        self.pos_lbl = tk.Label(right, text="", anchor="w")
        self.pos_lbl.grid(row=2, column=2, columnspan=2, sticky="w")
        tk.Label(right, text=tr("pm_steps"), font=("Segoe UI", 9, "bold"), anchor="w").grid(
            row=3, column=0, columnspan=4, sticky="w", pady=(8, 2))
        self.steps = tk.Text(right, height=12, width=60, wrap="word", relief="flat", bg=w.cget("bg"),
                             font=("Segoe UI", 9))
        self.steps.grid(row=4, column=0, columnspan=4, sticky="nsew")
        for tag, col in (("ok", "#1a5e1a"), ("warn", "#a05a00"), ("bad", "#b01818"), ("info", "#555")):
            self.steps.tag_config(tag, foreground=col)
        right.rowconfigure(4, weight=1)
        tk.Button(right, text=tr("pm_db_check"), command=self.db_check).grid(row=5, column=0, columnspan=2,
                                                                             sticky="w", pady=4)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("pm_add"), font=("MS Sans Serif", 9, "bold"), command=self.add).pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.fill(mob)
        if mob is not None and self.tv.exists(str(mob)):
            self.mob_changed()

    # ------------------------------------------------------------ listas
    def fill(self, select=None):
        q = self.q.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        for i, (name, lv) in enumerate(self.mobs):
            if not name:
                continue
            if q and q not in ("%d %s" % (i, name)).lower():
                continue
            self.tv.insert("", "end", iid=str(i), values=(i, name, lv))
        if select is not None and self.tv.exists(str(select)):
            self.tv.selection_set(str(select))
            self.tv.see(str(select))

    def mob(self):
        sel = self.tv.selection()
        return int(sel[0]) if sel else None

    def mob_changed(self):
        from .monster_extra import spawns_of
        m = self.mob()
        if m is None:
            return
        where = {int(x[0]) for x in spawns_of(self.dir, m)} if m is not None else set()
        cur = self.map_cb.current()
        self.map_cb.config(values=[self.label(int(f[:-6])) + ("  ★" if int(f[:-6]) in where else "")
                                   for f in self.files])
        if cur < 0 and self.files:
            first = next((k for k, f in enumerate(self.files) if int(f[:-6]) in where), 0)
            self.map_cb.current(first)
        elif cur >= 0:
            self.map_cb.current(cur)
        self.db_state = None
        self.check()

    def map_id(self):
        k = self.map_cb.current()
        return int(self.files[k][:-6]) if k >= 0 else None

    def _sv(self):
        from ..svmap import Svmap
        m = self.map_id()
        with open(os.path.join(self.dir, "%d.svmap" % m), "rb") as fh:
            return Svmap(fh.read())

    def _nums(self):
        try:
            return max(1, int(float(self.size.get()))), max(1, int(self.count.get()))
        except ValueError:
            return None, None

    # ------------------------------------------------------------ lugar
    def pick(self):
        m = self.map_id()
        if m is None or self.mob() is None:
            messagebox.showinfo(self.w.title(), tr("pm_pick_first"), parent=self.w)
            return
        sv = self._sv()
        start = self.pos if self.pos else (sv.size / 2.0, 0.0, sv.size / 2.0)

        def put(p):
            self.pos = tuple(float(x) for x in p)
            self.check()
        from .gatemap import pick_point
        pick_point(self.w, self.sah, m, start, put, self.mobs[self.mob()][0])

    def box(self):
        side, _n = self._nums()
        x, y, z = self.pos
        h = side / 2.0
        return [x - h, y - 2.0, z - h, x + h, y + 2.0, z + h]

    # ------------------------------------------------------------ pasos
    def check(self):
        from .worldtools import open_cell, USUAL_PER_AREA, MOST_PER_AREA
        st = self.steps
        st.config(state="normal")
        st.delete("1.0", "end")
        m = self.mob()

        def line(tag, key, *a):
            st.insert("end", ("✔ " if tag == "ok" else "⚠ " if tag == "warn" else "✖ " if tag == "bad" else "• ")
                      + tr(key, *a) + "\n", tag)
        if m is None:
            line("info", "pm_s_pick_mob")
            st.config(state="disabled")
            return
        name, lv = self.mobs[m]
        line("ok", "pm_s_client", m, name)
        if self.db_state is None:
            line("info", "pm_s_db_unknown")
        else:
            ok, drops, dbname = self.db_state
            if not ok:
                line("bad", "pm_s_db_missing", m)
            else:
                line("ok" if dbname.strip() == name else "warn", "pm_s_db", m, dbname)
                line("ok" if drops else "warn", "pm_s_drops", drops)
        side, n = self._nums()
        if side is None:
            line("bad", "pm_s_bad_nums")
        elif n > MOST_PER_AREA:
            line("bad", "pm_s_too_many", n, MOST_PER_AREA)
        elif n > USUAL_PER_AREA:
            line("warn", "pm_s_many", n, USUAL_PER_AREA)
        mid = self.map_id()
        if mid is not None and self.pos is not None and side is not None:
            sv = self._sv()
            self.pos_lbl.config(text="X %.1f   Z %.1f" % (self.pos[0], self.pos[2]))
            if not (0 <= self.pos[0] <= sv.size and 0 <= self.pos[2] <= sv.size):
                line("bad", "pm_s_out")
            elif open_cell(sv, self.box()):
                line("ok", "pm_s_walk")
            else:
                line("bad", "pm_s_wall")
            lvs = [self.mobs[mb][1] for a in sv.monsters for mb, c in a["Mobs"] if mb and c and mb < len(self.mobs)]
            if lvs:
                avg = sum(lvs) / float(len(lvs))
                line("ok" if abs(lv - avg) <= 15 else "warn", "pm_s_level", lv, min(lvs), max(lvs))
        else:
            line("info", "pm_s_pick_place")
        line("info", "pm_s_restart")
        st.config(state="disabled")

    def db_check(self):
        m = self.mob()
        if m is None:
            return
        from .tools import _db_tool

        def then(db):
            from .. import gmdb
            from .gmpanel import _bg
            gm = gmdb.Gm(db)

            def work():
                rows = gm.q("SELECT [MobName] FROM %s WHERE [MobID] = ?" % gmdb.T(gmdb.MOBS), m)[1]
                drops = 0
                if rows and gm.has(gmdb.DROPS, "MobID", "Grade"):
                    drops = gm.q("SELECT COUNT(*) FROM %s WHERE [MobID] = ? AND [Grade] > 0" % gmdb.T(gmdb.DROPS),
                                 m)[1][0][0]
                return bool(rows), int(drops or 0), str(rows[0][0] or "") if rows else ""

            def done(res):
                self.db_state = res
                if self.w.winfo_exists():
                    self.check()
            _bg(self.w, work, done, lambda msg: messagebox.showerror(self.w.title(), msg, parent=self.w))
        _db_tool(self.app, then)

    # ------------------------------------------------------------ guardar
    def add(self):
        from .worldtools import open_cell, MOST_PER_AREA
        title = self.w.title()
        m, mid = self.mob(), self.map_id()
        side, n = self._nums()
        if m is None or mid is None or self.pos is None or side is None:
            messagebox.showinfo(title, tr("pm_pick_first"), parent=self.w)
            return
        if n > MOST_PER_AREA:
            messagebox.showerror(title, tr("pm_s_too_many", n, MOST_PER_AREA), parent=self.w)
            return
        sv = self._sv()
        box = self.box()
        if not open_cell(sv, box) and not messagebox.askyesno(title, tr("pm_wall_q"), parent=self.w):
            return
        if not messagebox.askyesno(title, tr("pm_q", n, self.mobs[m][0], self.label(mid), box[0], box[2], box[3],
                                                     box[5]), parent=self.w):
            return
        from .srvbackup import ask_backup
        if not ask_backup(self.w, "monstruo"):
            return
        sv.monsters.append({"Box": [float(v) for v in box], "Mobs": [[m, n]]})
        from .svmap_editor import save_svmap_file
        try:
            save_svmap_file(os.path.join(self.dir, "%d.svmap" % mid))(sv.to_bytes())
        except OSError as e:
            messagebox.showerror(title, str(e), parent=self.w)
            return
        messagebox.showinfo(title, tr("pm_done", self.mobs[m][0], self.label(mid), len(sv.monsters)), parent=self.w)
        self.mob_changed()

    # ------------------------------------------------------------ monstruo nuevo
    def new_mob(self):
        from ..sdata.schema import set_value
        from copy import deepcopy
        title = tr("pm_new_mob")
        m = self.mob()
        if m is None:
            messagebox.showinfo(title, tr("pm_s_pick_mob"), parent=self.w)
            return
        name = simpledialog.askstring(title, tr("pm_new_name", self.mobs[m][0]), parent=self.w,
                                      initialvalue=self.mobs[m][0] + " 2")
        if not name or not name.strip():
            return
        name = name.strip()
        if len(name.encode("cp1252", "replace")) > 40:
            messagebox.showerror(title, tr("pm_name_long"), parent=self.w)
            return
        if self.app.readonly(title):
            return
        t = self.doc.tables[0]
        meta, base = t.rows[m]
        lst = meta.get("list")
        if lst is None:
            messagebox.showerror(title, "Monster.SData", parent=self.w)
            return
        new = deepcopy(base)
        typ = {c[0]: c[2] for c in t.cols}
        set_value(new, ("MobName",), typ.get("MobName", "str"), name)
        lst.append(new)
        self.doc.rebuild_tables()
        nid = len(t.rows) - 1
        script = mob_copy_sql(m, nid, name)
        from .sdata_editor import save_many_into_sah
        root = self.app.root

        def after(_text=None):
            from .scriptdlg import ScriptDialog
            messagebox.showinfo(title, tr("pm_new_done", name, nid, m), parent=root)
            ScriptDialog(root, tr("pm_new_sql", name), script, "monstruo_%d.sql" % nid, tr("pm_new_sql_note", nid))
        self.mobs.append((name, base.get("Level", 0)))
        self.fill(nid)
        save_many_into_sah(self.app, [(self.mentry, self.doc.to_bytes())], title, after=after)


def mob_copy_sql(base, new, name):
    """T-SQL que copia el monstruo base (todas las columnas de Mobs, menos el MobID y el nombre) y sus drops con el
    MobID nuevo. Si el MobID nuevo ya existe, no hace nada (THROW)."""
    nm = name.replace("'", "''")
    return """-- Monstruo nuevo %(new)d copiado del %(base)d (SAH Unpacker Tool)
USE [PS_GameDefs];
GO
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF EXISTS (SELECT 1 FROM dbo.Mobs WHERE [MobID] = %(new)d)
    THROW 50000, N'El MobID %(new)d ya existe en PS_GameDefs.dbo.Mobs', 1;
DECLARE @cols nvarchar(max) = STUFF((SELECT N',' + QUOTENAME(c.name) FROM sys.columns c
    WHERE c.object_id = OBJECT_ID(N'dbo.Mobs') AND c.is_identity = 0 AND c.is_computed = 0
      AND c.name NOT IN (N'MobID', N'MobName') ORDER BY c.column_id FOR XML PATH('')), 1, 1, N'');
DECLARE @sql nvarchar(max) = N'INSERT INTO dbo.Mobs ([MobID], [MobName], ' + @cols + N') SELECT @new, @name, '
    + @cols + N' FROM dbo.Mobs WHERE [MobID] = @base';
EXEC sp_executesql @sql, N'@new int, @name varchar(40), @base int', @new = %(new)d, @name = '%(nm)s', @base = %(base)d;
INSERT INTO dbo.MobItems ([MobID], [ItemOrder], [Grade], [DropRate])
    SELECT %(new)d, [ItemOrder], [Grade], [DropRate] FROM dbo.MobItems WHERE [MobID] = %(base)d;
COMMIT TRANSACTION;
GO
""" % {"new": new, "base": base, "nm": nm}
