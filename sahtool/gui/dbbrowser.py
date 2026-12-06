# -*- coding: utf-8 -*-
"""Ventana "Base de datos" (como la de shStudio): conectarse al SQL Server del servidor con IP, usuario y
contrasena, ver las bases (PS_GameDefs, PS_GameData...), sus tablas y las filas de cada una.
Tambien permite escribir una consulta y exportar el resultado a CSV. La contrasena no se guarda."""
import csv
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..sdata import sql
from ..errlog import cfg_path as _cfg_path
from .tkqueue import ensure, post

CFG = _cfg_path(".sah_tool_sql.json")
LIMITS = ("100", "1000", "10000", "100000")


class Db:
    """Consultas usadas por la ventana (SQL Server)."""

    def __init__(self, con):
        self.con = con
        self.lock = threading.Lock()

    def _rows(self, q, *args):
        with self.lock:
            cur = self.con.cursor()
            cur.execute(q, *args)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchall() if cur.description else []
            return cols, rows, cur.rowcount

    def databases(self):
        return [r[0] for r in self._rows("SELECT name FROM sys.databases WHERE database_id > 4 ORDER BY name")[1]]

    def tables(self, db):
        q = ("SELECT s.name, t.name, SUM(p.rows) FROM [%s].sys.tables t "
             "JOIN [%s].sys.schemas s ON s.schema_id = t.schema_id "
             "JOIN [%s].sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1) "
             "GROUP BY s.name, t.name ORDER BY t.name") % ((db.replace("]", "]]"),) * 3)
        return [(r[0], r[1], int(r[2] or 0)) for r in self._rows(q)[1]]

    def table(self, db, schema, name, limit):
        q = "SELECT TOP (%d) * FROM [%s].[%s].[%s]" % (int(limit), db.replace("]", "]]"), schema.replace("]", "]]"),
                                                       name.replace("]", "]]"))
        return self._rows(q)[:2]

    def keys(self, db, schema, name):
        """Columnas de la clave primaria (o la columna identity) de la tabla; [] si no tiene."""
        d = db.replace("]", "]]")
        q = ("SELECT c.name FROM [{0}].sys.indexes i "
             "JOIN [{0}].sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id "
             "JOIN [{0}].sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id "
             "JOIN [{0}].sys.tables t ON t.object_id = i.object_id "
             "JOIN [{0}].sys.schemas s ON s.schema_id = t.schema_id "
             "WHERE i.is_primary_key = 1 AND t.name = ? AND s.name = ? ORDER BY ic.key_ordinal").format(d)
        cols = [r[0] for r in self._rows(q, name, schema)[1]]
        if cols:
            return cols
        q = ("SELECT c.name FROM [{0}].sys.identity_columns c JOIN [{0}].sys.tables t ON t.object_id = c.object_id "
             "JOIN [{0}].sys.schemas s ON s.schema_id = t.schema_id WHERE t.name = ? AND s.name = ?").format(d)
        return [r[0] for r in self._rows(q, name, schema)[1]]

    def update(self, db, schema, name, col, value, where):
        """UPDATE de una celda. where = [(columna, valor)]. Devuelve las filas cambiadas."""
        B = lambda x: "[" + x.replace("]", "]]") + "]"  # noqa: E731
        cond = " AND ".join("%s IS NULL" % B(c) if v is None else "%s = ?" % B(c) for c, v in where)
        args = [value] + [v for _c, v in where if v is not None]
        tbl = "%s.%s.%s" % (B(db), B(schema), B(name))
        with self.lock:
            cur = self.con.cursor()
            cur.execute("SELECT COUNT(*) FROM %s WHERE %s" % (tbl, cond), *args[1:])
            n = cur.fetchone()[0]
            if n != 1:
                return -n if n else 0
            cur.execute("UPDATE %s SET %s = ? WHERE %s" % (tbl, B(col), cond), *args)
            return cur.rowcount

    def query(self, db, text):
        with self.lock:
            cur = self.con.cursor()
            cur.execute("USE [%s]" % db.replace("]", "]]"))
            cur.execute(text)
            while cur.description is None:          # saltar los resultados sin filas (INSERT, SET...)
                count = cur.rowcount
                if not cur.nextset():
                    return [], [], count
            cols = [d[0] for d in cur.description]
            return cols, cur.fetchall(), cur.rowcount

    def close(self):
        try:
            self.con.close()
        except Exception:  # noqa
            pass


def _cfg():
    try:
        with open(CFG, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa
        return {}


def _show(v):
    if v is None:
        return "NULL"
    if isinstance(v, (bytes, bytearray)):
        return "0x" + bytes(v[:32]).hex().upper() + ("..." if len(v) > 32 else "")
    return str(v)


class DbBrowser:
    def __init__(self, root, connect=None, then=None):
        """connect(servidor, usuario, contrasena, driver, windows) -> conexion DB-API (para pruebas).
        then: "gm" / "drops" / "backup" = abrir esa herramienta apenas se conecte."""
        self.db = None
        self._connect = connect
        self._then = then
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("db_title"))
        w.geometry("1180x720")
        w.protocol("WM_DELETE_WINDOW", self.close)
        cfg = _cfg()
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        self.v = {k: tk.StringVar(value=cfg.get(k, dv)) for k, dv in
                  (("server", "127.0.0.1"), ("user", "sa"), ("driver", ""))}
        self.v["password"] = tk.StringVar()
        self.trusted = tk.BooleanVar(value=cfg.get("trusted", False))
        for k, lab, wd in (("server", "sq_server", 22), ("user", "sq_user", 12), ("password", "sq_pass", 14)):
            tk.Label(top, text=tr(lab)).pack(side="left")
            e = tk.Entry(top, textvariable=self.v[k], width=wd, show="*" if k == "password" else "")
            e.pack(side="left", padx=(2, 10))
            if k == "password":
                e.bind("<Return>", lambda _e: self.connect())
        drv = sql.drivers() or []
        if not self.v["driver"].get():
            self.v["driver"].set(drv[-1] if drv else "SQL Server")
        top2 = tk.Frame(w)
        top2.pack(fill="x", padx=8, pady=(0, 4))
        tk.Label(top2, text="Driver:").pack(side="left")
        ttk.Combobox(top2, textvariable=self.v["driver"], values=drv or ["SQL Server"], width=34).pack(side="left")
        tk.Checkbutton(top2, text=tr("sq_trusted"), variable=self.trusted).pack(side="left", padx=6)
        self.btn = tk.Button(top2, text=tr("db_connect"), font=("MS Sans Serif", 9, "bold"), command=self.connect)
        self.btn.pack(side="left", padx=6)
        self.tool_btns = []
        for key, cmd in (("gm_title", self.open_gm), ("on_title", self.open_online), ("dr_title", self.open_drops),
                         ("bk_title", self.open_backup)):
            b = tk.Button(top2, text=tr(key), command=cmd, state="disabled")
            b.pack(side="left", padx=(6, 0))
            self.tool_btns.append(b)
        self.status = tk.Label(w, text=tr("db_hint"), anchor="w", fg="#555", justify="left", wraplength=1150)
        self.status.pack(fill="x", padx=8)
        from . import dblogin
        if dblogin.prefill(self.v, self.trusted) and self._connect is None:
            w.after(150, self.connect)                     # sesion abierta: se conecta solo

        pan = ttk.PanedWindow(w, orient="horizontal")
        pan.pack(fill="both", expand=True, padx=8, pady=6)
        left = tk.Frame(pan)
        pan.add(left, weight=1)
        tk.Label(left, text=tr("db_database")).pack(anchor="w")
        self.dbname = ttk.Combobox(left, state="readonly")
        self.dbname.pack(fill="x")
        self.dbname.bind("<<ComboboxSelected>>", lambda _e: self.load_tables())
        self.tq = tk.StringVar()
        self.tq.trace_add("write", lambda *_: self.fill_tables())
        tk.Entry(left, textvariable=self.tq).pack(fill="x", pady=4)
        fr = tk.Frame(left)
        fr.pack(fill="both", expand=True)
        self.tables = ttk.Treeview(fr, columns=("t", "n"), show="headings")
        self.tables.heading("t", text=tr("db_table"))
        self.tables.heading("n", text=tr("db_rows"))
        self.tables.column("t", width=200)
        self.tables.column("n", width=70, anchor="e", stretch=False)
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tables.yview)
        self.tables.configure(yscrollcommand=sb.set)
        self.tables.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tables.bind("<Double-1>", lambda _e: self.open_table())
        self.tables.bind("<Return>", lambda _e: self.open_table())
        self.table_list = []

        right = tk.Frame(pan)
        pan.add(right, weight=4)
        qf = tk.Frame(right)
        qf.pack(fill="x")
        tk.Label(qf, text=tr("db_query")).pack(anchor="w")
        self.qtext = tk.Text(qf, height=4, font=("Courier New", 10), wrap="none")
        self.qtext.pack(fill="x")
        bar = tk.Frame(right)
        bar.pack(fill="x", pady=4)
        tk.Button(bar, text=tr("db_run"), font=("MS Sans Serif", 9, "bold"), command=self.run_query).pack(side="left")
        tk.Label(bar, text=tr("db_limit")).pack(side="left", padx=(14, 2))
        self.limit = ttk.Combobox(bar, values=LIMITS, width=8)
        self.limit.set("1000")
        self.limit.pack(side="left")
        tk.Label(bar, text=tr("search")).pack(side="left", padx=(14, 2))
        self.rq = tk.StringVar()
        self.rq.trace_add("write", lambda *_: self.fill_grid())
        tk.Entry(bar, textvariable=self.rq, width=22).pack(side="left")
        tk.Button(bar, text=tr("db_csv"), command=self.export_csv).pack(side="right")
        self.edit_on = tk.BooleanVar(value=False)
        tk.Checkbutton(bar, text=tr("db_edit"), variable=self.edit_on).pack(side="right", padx=8)
        self.cur = None                      # (base, esquema, tabla, claves) de la tabla mostrada
        gf = tk.Frame(right)
        gf.pack(fill="both", expand=True)
        self.grid = ttk.Treeview(gf, show="headings")
        ys = ttk.Scrollbar(gf, orient="vertical", command=self.grid.yview)
        xs = ttk.Scrollbar(gf, orient="horizontal", command=self.grid.xview)
        self.grid.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.grid.pack(side="left", fill="both", expand=True)
        self.grid.bind("<Double-1>", self.edit_cell)
        self.result = ([], [])
        self.info = tk.Label(right, anchor="w", fg="#555")
        self.info.pack(fill="x")

    # ------------------------------------------------------------ conexion
    def connect(self):
        if self._connect is None and sql.drivers() is None:
            messagebox.showinfo(tr("db_title"), tr("sq_no_pyodbc"), parent=self.w)
            return
        try:
            with open(CFG, "w", encoding="utf-8") as fh:          # la contrasena no se guarda
                json.dump({"server": self.v["server"].get(), "user": self.v["user"].get(),
                           "driver": self.v["driver"].get(), "trusted": self.trusted.get()}, fh)
        except OSError:
            pass
        self.say(tr("db_connecting", self.v["server"].get()))
        self.btn.config(state="disabled")
        args = (self.v["server"].get().strip(), self.v["user"].get(), self.v["password"].get(),
                self.v["driver"].get(), self.trusted.get())

        def work():
            try:
                if self._connect:
                    con = self._connect(*args)
                else:
                    con = sql.connect(args[0], args[1], args[2], "master", args[3], args[4])
                db = Db(con)
                db.server = args[0]
                names = db.databases()
                from . import dblogin
                dblogin.remember(args)
                post(lambda: self._connected(db, names))
            except Exception as e:  # noqa
                err = str(e)
                post(lambda: (self.say(tr("db_err", err), True), self.btn.config(state="normal")))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def _connected(self, db, names):
        if self.db:
            self.db.close()
        self.db = db
        self.btn.config(state="normal")
        self.dbname.config(values=names)
        pick = next((n for n in names if n.lower() == "ps_gamedefs"), names[0] if names else "")
        self.dbname.set(pick)
        self.say(tr("db_ok", self.v["server"].get(), len(names)))
        for b in self.tool_btns:
            b.config(state="normal")
        if pick:
            self.load_tables()
        then, self._then = self._then, None
        if callable(then):
            then(self.db)
        elif then:
            {"gm": self.open_gm, "drops": self.open_drops, "backup": self.open_backup,
             "online": self.open_online}[then]()

    def open_gm(self):
        from .gmpanel import GmPanel
        if self.db:
            GmPanel(self.w, self.db)

    def open_online(self):
        from .gmpanel import OnlineMonitor
        if self.db:
            OnlineMonitor(self.w, self.db)

    def open_drops(self):
        from .gmpanel import DropsDialog
        if self.db:
            DropsDialog(self.w, self.db)

    def open_backup(self):
        from .gmpanel import backup_dialog
        if self.db:
            backup_dialog(self.w, self.db)

    def say(self, text, error=False):
        self.status.config(text=text, fg="#b22" if error else "#1a5e1a")

    # ------------------------------------------------------------ tablas
    def bg(self, fn, done):
        def work():
            try:
                res = fn()
                post(lambda: done(res))
            except Exception as e:  # noqa
                err = str(e)
                post(lambda: self.say(tr("db_err", err), True))
        ensure()
        threading.Thread(target=work, daemon=True).start()

    def load_tables(self):
        if not self.db:
            return
        db = self.dbname.get()
        self.say(tr("loading"))

        def done(rows):
            self.table_list = rows
            self.fill_tables()
            self.say(tr("db_tables", db, len(rows)))
        self.bg(lambda: self.db.tables(db), done)

    def fill_tables(self):
        q = self.tq.get().strip().lower()
        self.tables.delete(*self.tables.get_children())
        for i, (sch, name, n) in enumerate(self.table_list):
            if q and q not in name.lower():
                continue
            label = name if sch == "dbo" else "%s.%s" % (sch, name)
            self.tables.insert("", "end", iid=str(i), values=(label, n))

    def open_table(self):
        sel = self.tables.selection()
        if not sel or not self.db:
            return
        sch, name, _n = self.table_list[int(sel[0])]
        db = self.dbname.get()
        try:
            lim = max(1, int(self.limit.get()))
        except ValueError:
            lim = 1000
        self.qtext.delete("1.0", "end")
        self.qtext.insert("1.0", "SELECT TOP (%d) * FROM [%s].[%s]" % (lim, sch, name))
        self.say(tr("loading"))
        self.cur = None

        def get():
            cols, rows = self.db.table(db, sch, name, lim)
            try:
                keys = self.db.keys(db, sch, name)
            except Exception:  # noqa
                keys = []
            return cols, rows, keys

        def done(res):
            self.show_result(res[0], res[1], "%s.%s" % (sch, name))
            self.cur = (db, sch, name, res[2])
        self.bg(get, done)

    def run_query(self):
        if not self.db:
            messagebox.showinfo(tr("db_title"), tr("db_need"), parent=self.w)
            return
        text = self.qtext.get("1.0", "end").strip()
        if not text:
            return
        low = text.lower().lstrip()
        if not low.startswith(("select", "with", "exec sp_help", "sp_help")) and \
                not messagebox.askyesno(tr("db_title"), tr("db_write_ask", self.dbname.get()), parent=self.w):
            return
        db = self.dbname.get()
        self.say(tr("loading"))
        self.cur = None

        def done(res):
            cols, rows, count = res
            if cols:
                self.show_result(cols, rows, tr("db_query"))
            else:
                self.show_result([], [], "")
                self.say(tr("db_affected", count))
        self.bg(lambda: self.db.query(db, text), done)

    def show_result(self, cols, rows, title):
        self.result = (cols, [list(r) for r in rows])
        self.grid.config(columns=["c%d" % i for i in range(len(cols))])
        for i, c in enumerate(cols):
            self.grid.heading("c%d" % i, text=c)
            self.grid.column("c%d" % i, width=max(60, min(220, 9 * len(str(c)) + 20)), stretch=False)
        self.fill_grid()
        if title:
            self.say(tr("db_shown", title, len(rows)))

    def fill_grid(self):
        cols, rows = self.result
        q = self.rq.get().strip().lower()
        self.grid.delete(*self.grid.get_children())
        n = 0
        for i, r in enumerate(rows):
            vals = [_show(v) for v in r]
            if q and not any(q in v.lower() for v in vals):
                continue
            self.grid.insert("", "end", iid=str(i), values=vals)
            n += 1
        self.info.config(text=tr("db_count", n, len(rows)))

    # ------------------------------------------------------------ editar una celda (UPDATE por clave)
    def edit_cell(self, ev):
        if not self.edit_on.get():
            if self.cur:
                self.say(tr("db_edit_hint"))
            return
        if not self.cur or not self.db:
            self.say(tr("db_edit_need"), True)
            return
        iid, col = self.grid.identify_row(ev.y), self.grid.identify_column(ev.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        res = self.result
        cols, rows = res
        row = rows[int(iid)]
        old = row[ci]
        if isinstance(old, (bytes, bytearray)):
            return
        db, sch, name, keys = self.cur
        if cols[ci] in keys:
            self.say(tr("db_edit_key", cols[ci]), True)
            return
        x, y, wdt, hgt = self.grid.bbox(iid, col)
        ent = tk.Entry(self.grid, font=("Segoe UI", 9))
        ent.insert(0, "NULL" if old is None else str(old).rstrip() if isinstance(old, str) else _show(old))
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=max(wdt, 80), height=hgt)
        ent.focus_set()
        idx = {c: i for i, c in enumerate(cols)}
        if keys and all(k in idx for k in keys):
            where = [(k, row[idx[k]]) for k in keys]
        else:                                       # sin clave: todas las columnas (tiene que dar 1 sola fila)
            where = [(c, v) for c, v in zip(cols, row) if not isinstance(v, (bytes, bytearray, float))]

        def commit(_e=None):
            text = ent.get()
            ent.destroy()
            new = None if text.strip().upper() == "NULL" else text
            if new == (None if old is None else str(old).rstrip() if isinstance(old, str) else _show(old)):
                return

            def done(n):
                if n == 1:
                    row[ci] = new
                    if self.result is res and self.grid.exists(iid):
                        self.grid.set(iid, "c%d" % ci, _show(new))
                    self.say(tr("db_edit_ok", name, cols[ci], _show(old), _show(new)))
                elif n < 0:
                    self.say(tr("db_edit_many", -n), True)
                else:
                    self.say(tr("db_edit_none"), True)
            self.bg(lambda: self.db.update(db, sch, name, cols[ci], new, where), done)
        ent.bind("<Return>", commit)
        ent.bind("<KP_Enter>", commit)
        ent.bind("<Escape>", lambda _e: ent.destroy())
        ent.bind("<FocusOut>", lambda _e: ent.winfo_exists() and ent.destroy())

    def export_csv(self):
        cols, rows = self.result
        if not cols:
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not p:
            return
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:
            wr = csv.writer(fh, delimiter=";")
            wr.writerow(cols)
            for r in rows:
                wr.writerow(["" if v is None else _show(v) for v in r])
        messagebox.showinfo(tr("db_title"), tr("sd_saved_to", p), parent=self.w)

    def close(self):
        if self.db:
            self.db.close()
        self.w.destroy()
