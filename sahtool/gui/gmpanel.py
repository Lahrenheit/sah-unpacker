# -*- coding: utf-8 -*-
"""Panel de GM, editor de drops y backup de la base (se abren desde la ventana Base de datos ya conectada).

Todo cambio se muestra como SQL antes de ejecutarse y se ejecuta en una transaccion.
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from ..i18n import tr
from .. import gmdb
from .tkqueue import ensure, post


def _client_sah():
    """El data.sah abierto en la ventana principal (para nombres de mapa), o None."""
    try:
        from . import sdata_editor
        app = sdata_editor.APP
        return app.st.get("s") if app is not None and app.st.get("sah") and not app.st.get("patch") else None
    except Exception:  # noqa
        return None


def _bg(win, fn, done, err=None):
    def work():
        try:
            r = fn()
        except Exception as e:  # noqa
            from .. import errlog
            errlog.exception("Panel GM")
            msg = "%s: %s" % (type(e).__name__, e)
            post(lambda: (err or (lambda m: messagebox.showerror(win.title(), m, parent=win)))(msg))
            return
        post(lambda: done(r))
    ensure()
    threading.Thread(target=work, daemon=True).start()


def result_dialog(parent, title, plan, what, ok, detail, server="", undo=None, gm=None):
    """Despues de ejecutar: si salio bien o mal, el SQL que se ejecuto y Guardar .sql / Copiar."""
    import os
    import time
    from tkinter import filedialog
    from ..syncdiff import sql_text
    from . import prefs
    d = tk.Toplevel(parent)
    d.title(title)
    d.transient(parent)
    d.geometry("780x380")
    color = "#1a7a1a" if ok else "#b22222"
    tk.Label(d, text=("✓ " + tr("gm_res_ok", detail)) if ok else ("✗ " + tr("gm_res_err", detail)),
             font=("Segoe UI", 11, "bold"), fg=color, anchor="w", justify="left", wraplength=750).pack(
        fill="x", padx=10, pady=(10, 2))
    tk.Label(d, text=what + ((" · " + server) if server else ""), fg="#555", anchor="w").pack(fill="x", padx=10)
    tx = tk.Text(d, height=12, font=("Courier New", 9), wrap="none")
    tx.pack(fill="both", expand=True, padx=10, pady=(6, 0))
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    script = ("-- %s\n-- %s%s\n-- %s\n" % (what, stamp, (" · " + server) if server else "",
                                          tr("gm_res_ok", detail) if ok else tr("gm_res_err", detail))
              + "BEGIN TRANSACTION;\n" + sql_text(plan) + "COMMIT TRANSACTION;\n")
    tx.insert("1.0", script)
    tx.config(state="disabled")
    info = tk.Label(d, text="", fg="#1a5e1a", anchor="w")
    info.pack(fill="x", padx=10)
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=10, pady=8)

    def save():
        safe = "".join(ch if ch.isalnum() or ch in " -_+" else "_" for ch in what).strip()[:60] or "gm"
        p = filedialog.asksaveasfilename(parent=d, defaultextension=".sql", filetypes=[("SQL", "*.sql")],
                                         initialdir=prefs.get("gm_sql_dir", "") or None,
                                         initialfile="%s %s.sql" % (time.strftime("%Y%m%d_%H%M"), safe))
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8-sig") as fh:
                fh.write(script)
        except OSError as e:
            messagebox.showerror(title, str(e), parent=d)
            return
        prefs.put("gm_sql_dir", os.path.dirname(p))
        info.config(text=tr("ie_sql_saved", p))

    def copy():
        d.clipboard_clear()
        d.clipboard_append(script)
        info.config(text=tr("gm_res_copied"))
    tk.Button(bar, text=tr("gm_res_save"), font=("MS Sans Serif", 9, "bold"), command=save).pack(side="left")
    tk.Button(bar, text=tr("gm_res_copy"), command=copy).pack(side="left", padx=6)
    if ok and undo is not None and gm is not None:
        uplan, upath, unotes = undo
        if upath:
            info.config(text=tr("bk_saved", upath) + ((" · " + tr("bk_notes", len(unotes))) if unotes else ""),
                        fg="#555")

        def do_undo():
            if not uplan:
                messagebox.showinfo(title, tr("bk_nothing"), parent=d)
                return
            if not messagebox.askyesno(title, tr("bk_undo_q", what, len(uplan)), parent=d):
                return
            d.destroy()
            run_gm(parent, gm, uplan, tr("bk_undo_what", what), lambda n: None, title=title)
        tk.Button(bar, text="↶ " + tr("bk_undo"), command=do_undo,
                  state="normal" if uplan else "disabled").pack(side="left", padx=6)
        if upath:
            tk.Button(bar, text=tr("bk_folder"), command=lambda: _open_folder(os.path.dirname(upath))).pack(
                side="left")
    tk.Button(bar, text=tr("gm_res_close"), width=10, command=d.destroy).pack(side="right")
    d.bind("<Escape>", lambda _e: d.destroy())
    d.focus_set()
    return d


def _open_folder(p):
    import subprocess
    import sys
    try:
        if sys.platform.startswith("win"):
            os.startfile(p)  # noqa
        else:
            subprocess.Popen(["xdg-open", p])
    except Exception:  # noqa
        pass


def run_gm(win, gm, plan, what, done, err=None, title=None):
    """Ejecuta el plan en segundo plano y despues muestra el resultado (con el SQL para guardarlo)."""
    server = getattr(getattr(gm, "db", None), "server", "") or ""
    title = title or what.split(" · ")[0]

    def ok(n):
        result_dialog(win, title, plan, what, True, tr("gm_res_rows", n) + ("" if n else "  ·  " + tr("gm_res_zero")),
                      server, getattr(gm, "last_undo", None), gm)
        done(n)

    def bad(msg):
        result_dialog(win, title, plan, what, False, msg, server)
        if err is not None:
            err(msg)
    _bg(win, lambda: gm.run(plan, what), ok, bad)


def _tree(parent, cols, height=8):
    fr = tk.Frame(parent)
    t = ttk.Treeview(fr, columns=[str(i) for i in range(len(cols))], show="headings", height=height)
    for i, (c, w) in enumerate(cols):
        t.heading(str(i), text=c, anchor="w")
        t.column(str(i), width=w, anchor="w", stretch=i == len(cols) - 1)
    sb = ttk.Scrollbar(fr, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=sb.set)
    t.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return fr, t


def _set_cols(t, names, widths=None):
    t["columns"] = [str(i) for i in range(len(names))]
    for i, n in enumerate(names):
        t.heading(str(i), text=n, anchor="w")
        t.column(str(i), width=(widths or {}).get(n, 90), anchor="w", stretch=i == len(names) - 1)


def _show(v):
    return "" if v is None else str(v)


def confirm_plan(parent, title, plan, on_ok, note=""):
    """Muestra el SQL que se va a ejecutar; Ejecutar llama on_ok()."""
    d = tk.Toplevel(parent)
    d.title(title)
    d.transient(parent)
    d.geometry("760x320")
    tk.Label(d, text=tr("gm_sql_hint") + (("\n" + note) if note else ""), justify="left", anchor="w",
             wraplength=730, fg="#555").pack(fill="x", padx=10, pady=(10, 4))
    tx = tk.Text(d, height=10, font=("Courier New", 9), wrap="none")
    tx.pack(fill="both", expand=True, padx=10)
    tx.insert("1.0", gmdb.show_sql(plan))
    tx.config(state="disabled")
    bar = tk.Frame(d)
    bar.pack(fill="x", padx=10, pady=8)
    tk.Button(bar, text=tr("sq_exec"), font=("MS Sans Serif", 9, "bold"),
              command=lambda: (d.destroy(), on_ok())).pack(side="left")
    tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")


# ------------------------------------------------------------------ panel de GM
class GmPanel:
    def __init__(self, root, db):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("gm_title"))
        w.geometry("1180x720")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text=tr("gm_find")).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left")
        tk.Button(top, text=tr("na_btn"), command=self.new_account).pack(side="left", padx=6)
        self.status = tk.Label(top, text=tr("gm_hint"), fg="#555", anchor="w")
        self.status.pack(side="left", padx=12, fill="x", expand=True)
        e.focus_set()

        pan = ttk.PanedWindow(w, orient="vertical")
        pan.pack(fill="both", expand=True, padx=8)
        up = ttk.PanedWindow(pan, orient="horizontal")
        pan.add(up, weight=1)
        fr, self.acc = _tree(up, [(tr("gm_accounts"), 300)], 7)
        up.add(fr, weight=1)
        self.acc.bind("<<TreeviewSelect>>", lambda e: self.load_account())
        fr, self.chs = _tree(up, [(tr("gm_chars"), 300)], 7)
        up.add(fr, weight=1)
        self.chs.bind("<<TreeviewSelect>>", lambda e: self.load_char())
        low = tk.Frame(pan)
        pan.add(low, weight=2)
        self.nb = ttk.Notebook(low)
        self.nb.pack(fill="both", expand=True)
        f1 = tk.Frame(self.nb)
        self.nb.add(f1, text=tr("gm_inventory"))
        fr, self.inv = _tree(f1, [("", 200)], 10)
        fr.pack(fill="both", expand=True)
        self.inv.bind("<Double-1>", lambda e: self.edit_item())
        f2 = tk.Frame(self.nb)
        self.nb.add(f2, text=tr("gm_bank"))
        fr, self.bank = _tree(f2, [("", 200)], 10)
        fr.pack(fill="both", expand=True)
        self.bank.bind("<Double-1>", lambda e: self.edit_bank())
        tk.Button(f2, text=tr("bkc_btn"), command=self.check_bank).pack(anchor="w", pady=(4, 0))
        tk.Label(low, text=tr("ie_hint"), fg="#555", anchor="w").pack(fill="x")

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=8, pady=8)
        for key, cmd in (("gm_give", self.give), ("gm_level", self.level), ("gm_faction", self.faction),
                         ("gm_points", self.points), ("gm_ban", lambda: self.ban(True)),
                         ("gm_unban", lambda: self.ban(False)), ("gm_refresh", self.load_account),
                         ("gf_btn", self.gifts), ("sn_btn", self.sanctions), ("pc2_btn", self.player_card),
                         ("mv_btn", self.move_char)):
            tk.Button(bar, text=tr(key), command=cmd).pack(side="left", padx=(0, 6))
        tk.Button(bar, text=tr("gm_log"), command=lambda: show_log(self.w)).pack(side="right")
        self.acc_rows, self.acc_cols, self.char_rows, self.char_cols = [], [], [], []
        self.uid = self.charid = None

    def say(self, text, err=False):
        self.status.config(text=text, fg="#b22" if err else "#1a5e1a")

    def err(self, msg):
        self.say(msg, True)

    # --- busqueda
    def find(self):
        text = self.q.get()
        self.say(tr("loading"))
        _bg(self.w, lambda: self.gm.find_accounts(text), self._found, self.err)

    def _found(self, res):
        cols, rows = res
        self.acc_cols, self.acc_rows = cols, rows
        _set_cols(self.acc, cols, {"UserUID": 70, "UserID": 140, "Status": 60, "AdminLevel": 80})
        self.acc.delete(*self.acc.get_children())
        for i, r in enumerate(rows):
            self.acc.insert("", "end", iid=str(i), values=[_show(x) for x in r])
        self.say(tr("gm_found", len(rows)))
        if len(rows) == 1:
            self.acc.selection_set("0")

    def _acc(self, name):
        sel = self.acc.selection()
        if not sel or name not in self.acc_cols:
            return None
        return self.acc_rows[int(sel[0])][self.acc_cols.index(name)]

    def load_account(self):
        uid = self._acc("UserUID")
        if uid is None:
            return
        self.uid = uid

        def get():
            return self.gm.chars(uid), self.gm.bank(uid), self.gm.faction(uid)

        def done(res):
            (cc, cr), (bc, br), fac = res
            self.fac = fac
            self.char_cols, self.char_rows = cc, cr
            shown = [c for c in cc]
            _set_cols(self.chs, shown, {"CharID": 60, "CharName": 130, "Level": 50, "Map": 45, "Del": 35,
                                        "Family": 85, "Job": 120})
            self.chs.delete(*self.chs.get_children())
            for i, r in enumerate(cr):
                vals = [_show(x) for x in r]
                if "Job" in cc:
                    vals[cc.index("Job")] = gmdb.JOBS.get(r[cc.index("Job")], vals[cc.index("Job")])
                if "Family" in cc:
                    vals[cc.index("Family")] = gmdb.FAMILIES.get(r[cc.index("Family")], vals[cc.index("Family")])
                self.chs.insert("", "end", iid=str(i), values=vals)
            self.bank_cols, self.bank_rows = bc, br
            _set_cols(self.bank, bc, {"ItemName": 260})
            self.bank.delete(*self.bank.get_children())
            for i, r in enumerate(br):
                self.bank.insert("", "end", iid=str(i), values=[_show(x) for x in r])
            self.inv.delete(*self.inv.get_children())
            self.say(tr("gm_account", self._acc("UserID"), uid, {0: "Light", 1: "Fury"}.get(fac, "-"), len(cr)))
            self._sanction_note(uid)
        _bg(self.w, get, done, self.err)

    def _sanction_note(self, uid):
        """Aviso si la cuenta esta sancionada o comparte IP con una baneada."""
        from .. import sanctions
        act = sanctions.active_for(uid)

        def got(rows):
            if self.uid != uid:
                return
            bad = [r[1] for r in rows if r[2] == gmdb.BAN_STATUS]
            msg = []
            if act:
                e = act[-1]
                msg.append(tr("sn_active", e.get("until") or tr("sn_d_perm"), e.get("reason", "")))
            if bad:
                msg.append(tr("sn_ip_banned", ", ".join(bad[:6])))
            if msg:
                self.say(self.status.cget("text") + " · " + " · ".join(msg), True)
        _bg(self.w, lambda: sanctions.same_ip(self.gm, uid), got, lambda m: None)

    def _char(self, name):
        sel = self.chs.selection()
        if not sel or name not in self.char_cols:
            return None
        return self.char_rows[int(sel[0])][self.char_cols.index(name)]

    def load_char(self):
        cid = self._char("CharID")
        if cid is None:
            return
        self.charid = cid

        def done(res):
            cols, rows = res
            self.inv_cols, self.inv_rows = cols, rows
            _set_cols(self.inv, cols, {"ItemName": 260})
            self.inv.delete(*self.inv.get_children())
            for i, r in enumerate(rows):
                self.inv.insert("", "end", iid=str(i), values=[_show(x) for x in r])
            self.nb.select(0)
        _bg(self.w, lambda: self.gm.inventory(cid), done, self.err)

    # --- editar un item (doble clic)
    def edit_item(self):
        sel = self.inv.selection()
        if not sel or self.charid is None:
            return
        row = dict(zip(self.inv_cols, self.inv_rows[int(sel[0])]))
        online = bool(self._char("LoginStatus"))
        ItemEditor(self, row, online, self.charid)

    def edit_bank(self):
        sel = self.bank.selection()
        if not sel or self.uid is None:
            return
        row = dict(zip(self.bank_cols, self.bank_rows[int(sel[0])]))
        if "Slot" not in row:
            return
        BankItemDialog(self, row)

    # --- acciones
    def _need_acc(self):
        if self.uid is None or self._acc("UserUID") is None:
            messagebox.showinfo(self.w.title(), tr("gm_pick_acc"), parent=self.w)
            return False
        return True

    def _apply(self, title, plan, note=""):
        what = "%s · %s" % (title, self._acc("UserID") or "")

        def ok():
            run_gm(self.w, self.gm, plan, what,
                   lambda n: (self.say(tr("gm_done", n)), self.load_account()), self.err, title)
        confirm_plan(self.w, title, plan, ok, note)

    def _online_note(self):
        st = self._char("LoginStatus")
        return tr("gm_online") if st not in (None, 0) else ""

    def give(self):
        if not self._need_acc():
            return
        cid, cname = self._char("CharID"), self._char("CharName")
        online = bool(self._char("LoginStatus"))
        ItemPicker(self, self._give_to, (cid, cname, online))

    def _give_to(self, item, count, dest):
        if dest == "inv":
            cid, cname = self._char("CharID"), self._char("CharName")

            def get():
                return self.gm.plan_give_inventory(cid, item, count)

            def done(res):
                plan, (bag, slot) = res
                note = tr("gm_give_inv_note", cname, bag, slot)
                if self._char("LoginStatus"):
                    note = tr("gm_give_online") + "\n\n" + note
                self._apply_char(tr("gm_give"), plan, note)
            _bg(self.w, get, done, self.err)
        else:
            uid = self.uid

            def get():
                return self.gm.plan_give(uid, item, count), self.gm.online_accounts([uid]).get(int(uid), [])

            def done(res):
                plan, online = res
                note = tr("gm_give_note")
                if online:
                    from . import gifts
                    ans = messagebox.askyesnocancel(tr("gm_give"), tr("gwt_one_q", ", ".join(online),
                                                                      gifts.wait_minutes()), parent=self.w)
                    if ans is None:
                        return
                    if ans:
                        name = ""
                        try:
                            name = str(self.gm.item_row(item).get("ItemName") or "").strip()
                        except Exception:  # noqa
                            pass
                        gifts.add_pending({int(uid): online}, {"mode": "item", "item_id": int(item),
                                                               "item_name": name or str(item), "count": int(count)},
                                          "%s · %s" % (tr("gm_give"), self._acc("UserID") or uid))
                        self.say(tr("gwt_queued", 1))
                        return
                    note = tr("bkc_online_give", ", ".join(online)) + "\n\n" + note
                if len(plan) > 1:
                    note = tr("bkc_split", len(plan)) + "\n\n" + note
                self._apply(tr("gm_give"), plan, note)
            _bg(self.w, get, done, self.err)

    def check_bank(self):
        if not self._need_acc():
            return
        BankCheck(self, self.uid, self._acc("UserID") or "")

    def _apply_char(self, title, plan, note=""):
        """Como _apply, pero despues recarga el inventario del personaje elegido."""
        what = "%s · %s" % (title, self._char("CharName") or "")

        def ok():
            run_gm(self.w, self.gm, plan, what,
                   lambda n: (self.say(tr("gm_done", n)), self.load_char()), self.err, title)
        confirm_plan(self.w, title, plan, ok, note)

    def level(self):
        if self._char("CharID") is None:
            messagebox.showinfo(self.w.title(), tr("gm_pick_char"), parent=self.w)
            return
        cur = self._char("Level")
        v = simpledialog.askinteger(tr("gm_level"), tr("gm_level_ask", self._char("CharName")), parent=self.w,
                                    initialvalue=cur or 1, minvalue=1, maxvalue=255)
        if v is not None:
            try:
                self._apply(tr("gm_level"), self.gm.plan_level(self._char("CharID"), v), self._online_note())
            except ValueError as e:
                self.err(str(e))

    def faction(self):
        if not self._need_acc():
            return
        v = simpledialog.askinteger(tr("gm_faction"), tr("gm_faction_ask"), parent=self.w, minvalue=0, maxvalue=1)
        if v is not None:
            try:
                self._apply(tr("gm_faction"), self.gm.plan_faction(self.uid, v),
                            tr("gm_faction_note") if self.char_rows else "")
            except ValueError as e:
                self.err(str(e))

    def points(self):
        if not self._need_acc():
            return
        v = simpledialog.askinteger(tr("gm_points"), tr("gm_points_ask", self._acc("UserID")), parent=self.w,
                                    initialvalue=self._acc("Point") or 0, minvalue=0, maxvalue=2147483647)
        if v is not None:
            try:
                self._apply(tr("gm_points"), self.gm.plan_points(self.uid, v))
            except ValueError as e:
                self.err(str(e))

    def gifts(self):
        from .gifts import Gifts
        preset = None
        if self._char("CharName"):
            preset = ("char", self._char("CharName"))
        elif self.uid is not None and self._acc("UserID"):
            preset = ("account", self._acc("UserID"))
        Gifts(self.w, self.gm.db, preset)

    def ban(self, on):
        """Banear con motivo y duracion (queda en el historial de sanciones) o levantar el ban."""
        if not self._need_acc():
            return
        from .sanctionsdlg import SanctionDialog
        from .. import sanctions
        account = self._acc("UserID") or str(self.uid)
        if on:
            names = ", ".join(str(r[self.char_cols.index("CharName")]).strip() for r in self.char_rows[:4]) \
                if "CharName" in self.char_cols else ""
            SanctionDialog(self, self.uid, account, names)
            return
        if not messagebox.askyesno(tr("gm_unban"), tr("sn_lift_q", account), parent=self.w):
            return
        uid = self.uid
        _bg(self.w, lambda: sanctions.lift_account(self.gm, uid),
            lambda _r: (self.say(tr("gm_done", 1)), self.find()), self.err)

    def player_card(self):
        from .playercard import PlayerCard
        PlayerCard(self.w, self.gm.db, str(self._acc("UserID") or self.q.get() or ""))

    def move_char(self):
        """Mover el personaje elegido a otro mapa: al punto de aparicion de su faccion (sacado del .svmap del
        servidor) o a coordenadas escritas a mano."""
        cid = self._char("CharID")
        if cid is None:
            self.say(tr("mv_pick_char"), True)
            return
        name = str(self._char("CharName") or cid).strip()
        MoveChar(self, cid, name, self._char("LoginStatus"), self.gm.faction(self.uid) if self.uid else None,
                 self._char("Map"))

    def new_account(self):
        """Cuenta nueva (para probar como jugador comun, por ejemplo)."""
        d = tk.Toplevel(self.w)
        d.title(tr("na_title"))
        d.transient(self.w)
        d.resizable(False, False)
        tk.Label(d, text=tr("na_hint"), fg="#555", justify="left", wraplength=380).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 6))
        v = {k: tk.StringVar() for k in ("user", "pw", "pw2")}
        for r, (k, key) in enumerate((("user", "na_user"), ("pw", "na_pw"), ("pw2", "na_pw2")), 1):
            tk.Label(d, text=tr(key)).grid(row=r, column=0, sticky="e", padx=(10, 4), pady=2)
            tk.Entry(d, textvariable=v[k], width=24, show="•" if k != "user" else "").grid(row=r, column=1,
                                                                                          sticky="w", padx=(0, 10))
        gm = tk.BooleanVar(value=False)
        tk.Checkbutton(d, text=tr("na_gm"), variable=gm).grid(row=4, column=1, sticky="w")
        msg = tk.Label(d, text="", fg="#b01818", justify="left", wraplength=380)
        msg.grid(row=5, column=0, columnspan=2, sticky="w", padx=10)

        def ok():
            if v["pw"].get() != v["pw2"].get():
                msg.config(text=tr("na_pw_diff"))
                return
            try:
                plan = self.gm.plan_new_account(v["user"].get(), v["pw"].get(), gm.get())
            except Exception as e:  # noqa
                msg.config(text=str(e))
                return
            user = v["user"].get().strip()
            d.destroy()

            def run():
                run_gm(self.w, self.gm, plan, "%s · %s" % (tr("na_title"), user),
                       lambda n: (self.say(tr("na_done", user)), self.q.set(user), self.find()), self.err,
                       tr("na_title"))
            confirm_plan(self.w, tr("na_title"), plan, run, tr("na_note"))
        bar = tk.Frame(d)
        bar.grid(row=6, column=0, columnspan=2, pady=8)
        tk.Button(bar, text=tr("na_create"), width=12, command=ok).pack(side="left", padx=4)
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="left", padx=4)

    def sanctions(self):
        from .sanctionsdlg import SanctionHistory
        SanctionHistory(self.w, self.gm)


class ItemPicker:
    """Buscar un item de PS_GameDefs.dbo.Items y la cantidad."""

    def __init__(self, panel, on_ok, char=None):
        self.p, self.on_ok = panel, on_ok
        d = self.d = tk.Toplevel(panel.w)
        d.title(tr("gm_give"))
        d.transient(panel.w)
        d.geometry("680x520")
        cid, cname, online = char or (None, None, False)
        dest = tk.Frame(d)
        dest.pack(fill="x", padx=8, pady=(8, 0))
        self.dest = tk.StringVar(value="inv" if cid is not None else "bank")
        tk.Label(dest, text=tr("gm_give_dest")).pack(side="left")
        rb = tk.Radiobutton(dest, text=tr("gm_give_to_inv", cname or "-"), variable=self.dest, value="inv")
        rb.pack(side="left", padx=(6, 0))
        if cid is None:
            rb.config(state="disabled")
        tk.Radiobutton(dest, text=tr("gm_give_to_bank"), variable=self.dest, value="bank").pack(side="left", padx=6)
        if online:
            tk.Label(d, text=tr("gm_give_online_short"), fg="#b22", anchor="w").pack(fill="x", padx=8)
        top = tk.Frame(d)
        top.pack(fill="x", padx=8, pady=8)
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left")
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left", padx=4)
        tk.Label(top, text=tr("gm_count")).pack(side="left", padx=(16, 2))
        self.count = tk.Spinbox(top, from_=1, to=255, width=6)
        self.count.pack(side="left")
        fr, self.t = _tree(d, [("", 200)], 14)
        fr.pack(fill="both", expand=True, padx=8)
        self.t.bind("<Double-1>", lambda e: self.ok())
        bar = tk.Frame(d)
        bar.pack(fill="x", padx=8, pady=8)
        tk.Button(bar, text="OK", width=10, command=self.ok).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")
        self.cols, self.rows = [], []
        e.focus_set()

    def find(self):
        _bg(self.d, lambda: self.p.gm.find_items(self.q.get()), self._found, self.p.err)

    def _found(self, res):
        self.cols, self.rows = res
        _set_cols(self.t, self.cols, {"ItemName": 240})
        self.t.delete(*self.t.get_children())
        for i, r in enumerate(self.rows):
            self.t.insert("", "end", iid=str(i), values=[_show(x) for x in r])

    def ok(self):
        sel = self.t.selection()
        if not sel:
            return
        item = self.rows[int(sel[0])][self.cols.index("ItemID")]
        try:
            n = max(1, min(255, int(self.count.get())))
        except ValueError:
            n = 1
        self.d.destroy()
        try:
            self.on_ok(item, n, self.dest.get())
        except ValueError as e:
            self.p.err(str(e))


# ------------------------------------------------------------------ drops
class DropsDialog:
    def __init__(self, root, db):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("dr_title"))
        w.geometry("1100x640")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text=tr("dr_find")).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left")
        # por mapa / area de monstruos del .svmap del servidor (como "Drops" de GX Studio)
        tk.Label(top, text=tr("dm_map")).pack(side="left", padx=(14, 2))
        self.map_cb = ttk.Combobox(top, state="readonly", width=24)
        self.map_cb.pack(side="left")
        self.map_cb.bind("<<ComboboxSelected>>", lambda _e: self.map_changed())
        self.area_cb = ttk.Combobox(top, state="readonly", width=34)
        self.area_cb.pack(side="left", padx=2)
        self.area_cb.bind("<<ComboboxSelected>>", lambda _e: self.area_changed())
        self.map_cb.bind("<Button-1>", lambda _e: self.fill_maps(), add="+")
        tk.Button(top, text=tr("ms_btn"), command=self.map_sim).pack(side="left", padx=4)
        self.status = tk.Label(top, text=tr("dr_hint"), fg="#555", anchor="w", justify="left", wraplength=600)
        self.status.pack(side="left", padx=12, fill="x", expand=True)
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=8)
        fr, self.mobs = _tree(body, [("", 200)], 20)
        self.mobs.configure(selectmode="extended")
        fr.pack(side="left", fill="both", expand=True)
        self.mobs.bind("<<TreeviewSelect>>", lambda e: self.load())
        right = tk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.title_lbl = tk.Label(right, text="", font=("Segoe UI", 10, "bold"), anchor="w")
        self.title_lbl.pack(fill="x")
        grid = tk.Frame(right)
        grid.pack(fill="x", pady=4)
        tk.Label(grid, text="#").grid(row=0, column=0)
        tk.Label(grid, text="Grade").grid(row=0, column=1)
        tk.Label(grid, text=tr("dr_chance")).grid(row=0, column=2)
        self.g, self.r, self.pct = {}, {}, {}
        for s in range(1, 10):
            tk.Label(grid, text=str(s)).grid(row=s, column=0, padx=4)
            self.g[s] = tk.StringVar()
            self.r[s] = tk.StringVar()
            eg = tk.Entry(grid, textvariable=self.g[s], width=8)
            eg.grid(row=s, column=1, padx=2, pady=1)
            eg.bind("<FocusIn>", lambda e, s=s: self.show_grade(s))
            tk.Entry(grid, textvariable=self.r[s], width=10).grid(row=s, column=2, padx=2)
            self.pct[s] = tk.Label(grid, text="", width=14, anchor="w", fg="#555")
            self.pct[s].grid(row=s, column=3, sticky="w")
            self.r[s].trace_add("write", lambda *_, s=s: self._pct(s))
        rb = tk.Frame(right)
        rb.pack(fill="x")
        tk.Button(rb, text=tr("dr_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="left")
        tk.Button(rb, text=tr("dm_apply_sel"), command=self.save_many).pack(side="left", padx=4)
        tk.Label(rb, text=tr("ds_kills")).pack(side="left", padx=(16, 2))
        self.kills = tk.StringVar(value="1000")
        tk.Entry(rb, textvariable=self.kills, width=9).pack(side="left")
        tk.Button(rb, text=tr("ds_run"), command=self.simulate).pack(side="left", padx=4)
        self.items_lbl = tk.Label(right, text="", anchor="w")
        self.items_lbl.pack(fill="x", pady=(8, 0))
        self.items = tk.Listbox(right, height=12)
        self.items.pack(fill="both", expand=True)
        self.items.bind("<Double-1>", lambda _e: self.card())
        tk.Label(right, text=tr("ds_card_hint"), fg="#555", anchor="w").pack(fill="x")
        self.cols, self.rows, self.mob, self.old = [], [], None, {}
        e.focus_set()

    def say(self, text, err=False):
        self.status.config(text=text, fg="#b22" if err else "#1a5e1a")

    # ------------------------------------------------------------ por mapa
    def _map_dir(self):
        from .tools import _server_file
        for probe in ("Map\\0.svmap", "Map/0.svmap"):
            p = _server_file(probe)
            if p:
                return os.path.dirname(p)
        d = getattr(self, "_mapdir", None)
        if d:
            return d
        from tkinter import filedialog
        d = filedialog.askdirectory(parent=self.w, title=tr("dm_pick_dir"))
        self._mapdir = d or None
        return self._mapdir

    def fill_maps(self):
        if self.map_cb.cget("values"):
            return
        d = self._map_dir()
        if not d or not os.path.isdir(d):
            return
        names = [f for f in os.listdir(d) if f.lower().endswith(".svmap")]
        names.sort(key=lambda f: (len(f), f))
        from .. import mapnames
        known = mapnames.names(_client_sah())
        self.map_cb.config(values=[mapnames.label(None, f[:-6], known) if f[:-6].isdigit() else f[:-6]
                                   for f in names])

    def map_changed(self):
        from ..svmap import Svmap
        d = self._map_dir()
        try:
            with open(os.path.join(d, self.map_cb.get().split("·")[0].strip() + ".svmap"), "rb") as fh:
                sv = Svmap(fh.read())
        except Exception as e:  # noqa
            self.say(str(e), True)
            return
        self.groups = []
        self.counts = {0: {}}
        allm = set()
        for i, area in enumerate(sv.monsters, 1):
            mobs = sorted({m for m, c in area["Mobs"] if m and c})
            if mobs:
                self.groups.append((i, mobs))
                allm.update(mobs)
                cnt = self.counts.setdefault(i, {})
                for m, c in area["Mobs"]:
                    if m and c:
                        cnt[m] = cnt.get(m, 0) + c
                        self.counts[0][m] = self.counts[0].get(m, 0) + c
        self.groups.insert(0, (0, sorted(allm)))
        self.area_cb.config(values=[tr("dm_all", len(allm)) if i == 0 else tr("dm_area", i, len(m), ", ".join(
            str(x) for x in m[:6]) + ("..." if len(m) > 6 else "")) for i, m in self.groups])
        self.area_cb.current(0)
        self.area_changed()

    def map_sim(self):
        """Una hora (o N) en el mapa / area elegido: que items salen, segun cuantos hay de cada monstruo."""
        k = self.area_cb.current()
        if not getattr(self, "groups", None):
            self.say(tr("ms_pick_map"), True)
            return
        k = max(0, k)
        area = self.groups[k][0]
        MapDropSim(self.w, self.gm, "%s · %s" % (self.map_cb.get(), self.area_cb.get() or tr("dm_all", 0)),
                   dict(self.counts.get(area, {})))

    def area_changed(self):
        k = self.area_cb.current()
        if k < 0 or not getattr(self, "groups", None):
            return
        ids = self.groups[k][1]
        _bg(self.w, lambda: self.gm.mobs_by_id(ids), self._found, lambda m: self.say(m, True))

    def save_many(self):
        """La grilla de casillas a todos los monstruos elegidos en la lista (cambia solo lo distinto)."""
        sel = self.mobs.selection()
        if not sel:
            self.say(tr("dm_pick_mobs"), True)
            return
        try:
            new = {s: (int(self.g[s].get() or 0), int(self.r[s].get() or 0)) for s in range(1, 10)}
        except ValueError as e:
            self.say(str(e), True)
            return
        mobs = [self.rows[int(i)][self.cols.index("MobID")] for i in sel]

        def work():
            plan = []
            for mob in mobs:
                plan += self.gm.plan_drops(mob, self.gm.drops(mob), new)
            return plan

        def done(plan):
            if not plan:
                self.say(tr("dr_same"))
                return
            what = "%s · %s" % (tr("dr_title"), tr("dm_n_mobs", len(mobs)))

            def ok():
                run_gm(self.w, self.gm, plan, what, lambda n: (self.say(tr("gm_done", n)), self.load()),
                       lambda m: self.say(m, True), tr("dr_title"))
            confirm_plan(self.w, tr("dr_title"), plan, ok, tr("dm_note", len(mobs)))
        _bg(self.w, work, done, lambda m: self.say(m, True))

    def find(self):
        _bg(self.w, lambda: self.gm.find_mobs(self.q.get()), self._found, lambda m: self.say(m, True))

    def _found(self, res):
        self.cols, self.rows = res
        _set_cols(self.mobs, self.cols, {"MobName": 220})
        self.mobs.delete(*self.mobs.get_children())
        for i, r in enumerate(self.rows):
            self.mobs.insert("", "end", iid=str(i), values=[_show(x) for x in r])

    def load(self):
        sel = self.mobs.selection()
        if not sel:
            return
        row = self.rows[int(sel[0])]
        mob = row[self.cols.index("MobID")]

        def done(d):
            self.mob, self.old = mob, d
            self.title_lbl.config(text="%s  (MobID %s)" % (row[self.cols.index("MobName")], mob))
            for s in range(1, 10):
                g, r = d.get(s, (0, 0))
                self.g[s].set(str(g))
                self.r[s].set(str(r))
        _bg(self.w, lambda: self.gm.drops(mob), done, lambda m: self.say(m, True))

    def _pct(self, s):
        try:
            v = int(self.r[s].get() or 0)
        except ValueError:
            self.pct[s].config(text="?")
            return
        self.pct[s].config(text=("%d%%" % v) if s <= 6 else ("%.4f%%" % (v / 10000.0)))

    def show_grade(self, s):
        try:
            g = int(self.g[s].get() or 0)
        except ValueError:
            return

        def done(rows):
            self.items_lbl.config(text=tr("dr_items", g, len(rows)))
            self.items.delete(0, "end")
            for iid, name in rows:
                self.items.insert("end", "%s  %s" % (iid, name))
        _bg(self.w, lambda: self.gm.grade_items(g), done, lambda m: self.say(m, True))

    def card(self):
        sel = self.items.curselection()
        if not sel:
            return
        try:
            iid = int(self.items.get(sel[0]).split()[0])
        except (ValueError, IndexError):
            return
        from .itemcard import ItemCard
        from . import sdata_editor
        app = sdata_editor.APP
        sah = app.st.get("s") if app is not None else None
        ItemCard(self.w, sah=sah, db=self.gm.db, item=iid, app=app)

    def simulate(self):
        """Con lo que esta escrito en las casillas (sin guardar): N muertes -> que items salen."""
        if self.mob is None:
            return
        try:
            kills = max(1, min(10 ** 7, int(self.kills.get())))
            slots = {s: (int(self.g[s].get() or 0), int(self.r[s].get() or 0)) for s in range(1, 10)}
        except ValueError:
            self.say(tr("ds_bad"), True)
            return
        grades = sorted({g for g, r in slots.values() if g and r})
        mob = self.title_lbl.cget("text")

        def work():
            items = {g: self.gm.items_of_grade(g) for g in grades}
            res = gmdb.simulate_drops(slots, items, kills)
            sell = {}
            try:
                if self.gm.has(gmdb.ITEMS, "ItemID", "Sell"):
                    ids = sorted({r[2] for r in res[0] if r[2] is not None})
                    for i in range(0, len(ids), 500):
                        part = ids[i:i + 500]
                        for iid, s in self.gm.q("SELECT [ItemID], [Sell] FROM %s WHERE [ItemID] IN (%s)" % (
                                gmdb.T(gmdb.ITEMS), ",".join("?" * len(part))), *part)[1]:
                            sell[int(iid)] = int(s or 0)
            except Exception:  # noqa  (sin precios: igual se muestra lo que salio)
                pass
            return res, sell

        def done(res):
            (rows, total), sell = res
            from .tools import ResultsWindow
            out = [(slot, grade, iid if iid is not None else "-", (name or tr("ds_no_items")).strip(),
                    round(exp, 3), got, "{:,}".format(sell.get(iid, 0) * got) if sell else "")
                   for slot, grade, iid, name, exp, got in rows]
            out.sort(key=lambda r: (-r[5], r[0]))
            gold = sum(sell.get(iid, 0) * got for _s, _g, iid, _n, _e, got in rows)
            info = tr("ds_info", mob, kills, total, total / float(kills))
            if sell:
                info += "\n" + tr("ds_gold", "{:,}".format(gold), "{:,.1f}".format(gold / float(kills)))
            ResultsWindow(self.w, tr("ds_title"), [(tr("ds_slot"), 60), ("Grade", 70), ("ItemID", 80),
                                                    (tr("tl_col_name"), 260), (tr("ds_expected"), 110),
                                                    (tr("ds_got"), 110), (tr("ds_sell"), 120)], out, info=info)
        _bg(self.w, work, done, lambda m: self.say(m, True))

    def save(self):
        if self.mob is None:
            return
        try:
            new = {s: (int(self.g[s].get() or 0), int(self.r[s].get() or 0)) for s in range(1, 10)}
            plan = self.gm.plan_drops(self.mob, self.old, new)
        except ValueError as e:
            self.say(str(e), True)
            return
        if not plan:
            self.say(tr("dr_same"))
            return

        def ok():
            what = "%s · MobID %s" % (tr("dr_title"), self.mob)
            run_gm(self.w, self.gm, plan, what, lambda n: (self.say(tr("gm_done", n)), self.load()),
                   lambda m: self.say(m, True), tr("dr_title"))
        confirm_plan(self.w, tr("dr_title"), plan, ok, tr("dr_note"))


# ------------------------------------------------------------------ backup
def backup_dialog(root, db, preselect="PS_GameDefs"):
    gm = gmdb.Gm(db)
    d = tk.Toplevel(root)
    d.title(tr("bk_title"))
    d.transient(root)
    tk.Label(d, text=tr("bk_hint"), justify="left", wraplength=520, fg="#555").grid(
        row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(10, 6))
    tk.Label(d, text=tr("db_database")).grid(row=1, column=0, sticky="w", padx=10)
    dbv = tk.StringVar(value=preselect)
    cb = ttk.Combobox(d, textvariable=dbv, width=30)
    cb.grid(row=1, column=1, sticky="w", padx=4, pady=2)
    tk.Label(d, text=tr("bk_folder")).grid(row=2, column=0, sticky="w", padx=10)
    fv = tk.StringVar()
    tk.Entry(d, textvariable=fv, width=50).grid(row=2, column=1, columnspan=2, sticky="w", padx=4, pady=2)
    allv = tk.BooleanVar(value=False)
    tk.Checkbutton(d, text=tr("bk_all"), variable=allv).grid(row=3, column=1, sticky="w")
    st = tk.Label(d, text="", justify="left", wraplength=520)
    st.grid(row=5, column=0, columnspan=3, sticky="w", padx=10, pady=6)

    def init():
        return gm.databases(), gm.backup_dir()

    def ready(res):
        names, folder = res
        cb.config(values=names)
        if folder and not fv.get():
            fv.set(folder)

    def run():
        folder = fv.get().strip()
        if not folder:
            st.config(text=tr("bk_need_folder"), fg="#b22")
            return
        dbs = [n for n in cb["values"] if n.upper().startswith("PS_")] if allv.get() else [dbv.get().strip()]
        st.config(text=tr("loading"), fg="#555")

        def work():
            return [gm.backup(n, folder) for n in dbs if n]
        _bg(d, work, lambda paths: st.config(text=tr("bk_done") + "\n" + "\n".join(paths), fg="#1a5e1a"),
            lambda m: st.config(text=m, fg="#b22"))
    tk.Button(d, text=tr("bk_run"), font=("MS Sans Serif", 9, "bold"), command=run).grid(
        row=4, column=1, sticky="w", padx=4, pady=8)
    tk.Button(d, text=tr("dlg_cancel"), command=d.destroy).grid(row=4, column=2, sticky="e", padx=10)
    tk.Button(d, text=tr("bs_btn"), command=lambda: schedule_dialog(d, getattr(db, "server", ""),
                                                                    [n for n in cb["values"] if n.upper().startswith(
                                                                        "PS_")], fv.get().strip())).grid(
        row=4, column=0, sticky="w", padx=10)
    _bg(d, init, ready, lambda m: st.config(text=m, fg="#b22"))
    return d


def schedule_dialog(parent, server, dbs, folder):
    """Arma backup_shaiya.bat + instalar_tarea_backup.bat para copiar a la VM (backup diario con tarea programada)."""
    from tkinter import filedialog
    d = tk.Toplevel(parent)
    d.title(tr("bs_title"))
    d.transient(parent)
    tk.Label(d, text=tr("bs_hint"), justify="left", wraplength=560, fg="#555").grid(
        row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(10, 6))
    v = {k: tk.StringVar(value=x) for k, x in (("server", server.split(",")[0] if server else ".\\SQLEXPRESS"),
                                                ("folder", folder or "C:\\Backups\\Shaiya"), ("days", "14"),
                                                ("hour", "04:00"), ("user", ""), ("pw", ""))}
    rows = (("bs_server", "server"), ("bk_folder", "folder"), ("bs_days", "days"), ("bs_hour", "hour"),
            ("bs_user", "user"), ("bs_pw", "pw"))
    for i, (lab, k) in enumerate(rows, 1):
        tk.Label(d, text=tr(lab)).grid(row=i, column=0, sticky="w", padx=10, pady=2)
        tk.Entry(d, textvariable=v[k], width=40, show="•" if k == "pw" else "").grid(row=i, column=1, sticky="w")
    dbv = tk.StringVar(value=", ".join(dbs or ("PS_GameDefs", "PS_GameData", "PS_UserData", "PS_Billing",
                                               "PS_GameLog")))
    tk.Label(d, text=tr("bs_dbs")).grid(row=7, column=0, sticky="w", padx=10)
    tk.Entry(d, textvariable=dbv, width=60).grid(row=7, column=1, columnspan=2, sticky="w")
    st = tk.Label(d, text="", justify="left", wraplength=560)
    st.grid(row=9, column=0, columnspan=3, sticky="w", padx=10, pady=6)

    def make():
        try:
            days = int(v["days"].get() or 0)
        except ValueError:
            days = 14
        out = filedialog.askdirectory(parent=d, title=tr("bs_out"))
        if not out:
            return
        names = [x.strip() for x in dbv.get().split(",") if x.strip()]
        fol = v["folder"].get().strip().rstrip("\\")
        bat = gmdb.backup_script(v["server"].get().strip(), names, fol, days, v["user"].get().strip(),
                                 v["pw"].get())
        import os
        with open(os.path.join(out, "backup_shaiya.bat"), "w", encoding="latin-1", newline="") as fh:
            fh.write(bat)
        with open(os.path.join(out, "instalar_tarea_backup.bat"), "w", encoding="latin-1", newline="") as fh:
            fh.write(gmdb.task_script(fol + "\\backup_shaiya.bat", v["hour"].get().strip() or "04:00",
                                      as_user=not v["user"].get().strip()))
        st.config(text=tr("bs_done", out, fol), fg="#1a5e1a")
    tk.Button(d, text=tr("bs_make"), font=("MS Sans Serif", 9, "bold"), command=make).grid(
        row=8, column=1, sticky="w", pady=8)
    tk.Button(d, text=tr("dlg_cancel"), command=d.destroy).grid(row=8, column=2, sticky="e", padx=10)


def show_log(parent):
    d = tk.Toplevel(parent)
    d.title(tr("gm_log"))
    d.geometry("900x560")
    tx = tk.Text(d, font=("Courier New", 9), wrap="none")
    sb = ttk.Scrollbar(d, orient="vertical", command=tx.yview)
    tx.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    tx.pack(fill="both", expand=True)
    tx.insert("1.0", gmdb.read_log() or tr("gm_log_empty"))
    tx.see("end")
    tx.config(state="disabled")
    tk.Label(d, text=gmdb.GM_LOG, fg="#777", anchor="w").pack(fill="x")


# ------------------------------------------------------------------ jugadores conectados
class OnlineMonitor:
    """Quien esta conectado (cada 30 s), cuantos por mapa y grafico de las ultimas horas."""

    def __init__(self, root, db):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("on_title"))
        w.geometry("980x640")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        self.lbl = tk.Label(top, text=tr("loading"), font=("Segoe UI", 11, "bold"), anchor="w")
        self.lbl.pack(side="left")
        self.hours = tk.IntVar(value=24)
        for h, key in ((24, "on_24h"), (168, "on_7d")):
            tk.Radiobutton(top, text=tr(key), variable=self.hours, value=h, command=self.draw).pack(side="right")
        body = ttk.PanedWindow(w, orient="vertical")
        body.pack(fill="both", expand=True, padx=8)
        up = ttk.PanedWindow(body, orient="horizontal")
        body.add(up, weight=2)
        fr, self.t = _tree(up, [("", 200)], 10)
        up.add(fr, weight=3)
        fr2, self.maps = _tree(up, [(tr("on_map"), 170), (tr("on_count"), 60)], 10)
        up.add(fr2, weight=1)
        self.cv = tk.Canvas(body, height=200, bg="#111318", highlightthickness=0)
        body.add(self.cv, weight=1)
        self.cv.bind("<Configure>", lambda e: self.draw())
        tk.Label(w, text=tr("on_hint"), fg="#777", anchor="w").pack(fill="x", padx=8, pady=4)
        self.refresh()

    def refresh(self):
        if not self.w.winfo_exists():
            return

        def done(res):
            if not self.w.winfo_exists():
                return
            cols, rows = res
            _set_cols(self.t, cols, {"CharName": 150, "UserID": 130})
            self.t.delete(*self.t.get_children())
            by_map = {}
            mi = cols.index("Map") if "Map" in cols else None
            for i, r in enumerate(rows):
                vals = [_show(x) for x in r]
                if "Job" in cols:
                    vals[cols.index("Job")] = gmdb.JOBS.get(r[cols.index("Job")], vals[cols.index("Job")])
                if "Family" in cols:
                    vals[cols.index("Family")] = gmdb.FAMILIES.get(r[cols.index("Family")],
                                                                   vals[cols.index("Family")])
                self.t.insert("", "end", iid=str(i), values=vals)
                if mi is not None:
                    by_map[r[mi]] = by_map.get(r[mi], 0) + 1
            self.maps.delete(*self.maps.get_children())
            from .. import mapnames
            known = mapnames.names(_client_sah())
            for m, n in sorted(by_map.items(), key=lambda kv: -kv[1]):
                self.maps.insert("", "end", values=(mapnames.label(None, m, known), n))
            gmdb.add_sample(len(rows), by_map)
            import datetime
            self.lbl.config(text=tr("on_now", len(rows), datetime.datetime.now().strftime("%H:%M:%S")), fg="#1a5e1a")
            self.draw()
            self.w.after(30000, self.refresh)

        def err(m):
            if self.w.winfo_exists():
                self.lbl.config(text=m, fg="#b22")
                self.w.after(30000, self.refresh)
        _bg(self.w, self.gm.online, done, err)

    def draw(self):
        c = self.cv
        c.delete("all")
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 100)
        pts = gmdb.samples(self.hours.get())
        if len(pts) < 2:
            c.create_text(W // 2, H // 2, text=tr("on_nodata"), fill="#9aa0aa")
            return
        t0, t1 = pts[0][0], pts[-1][0]
        span = max((t1 - t0).total_seconds(), 60)
        top = max(max(n for _d, n in pts), 1)
        L, R, T, B = 40, 12, 14, 24
        for k in range(5):
            y = T + (H - T - B) * k / 4
            c.create_line(L, y, W - R, y, fill="#262a33")
            c.create_text(L - 6, y, text=str(round(top * (4 - k) / 4)), fill="#7d8592", anchor="e",
                          font=("Segoe UI", 8))
        xy = []
        for d, n in pts:
            xy += [L + (W - L - R) * (d - t0).total_seconds() / span, T + (H - T - B) * (1 - n / top)]
        c.create_line(*xy, fill="#e0662a", width=2)
        c.create_text(L, H - 8, text=t0.strftime("%d/%m %H:%M"), fill="#7d8592", anchor="w", font=("Segoe UI", 8))
        c.create_text(W - R, H - 8, text=t1.strftime("%d/%m %H:%M"), fill="#7d8592", anchor="e",
                      font=("Segoe UI", 8))


# ------------------------------------------------------------------ mejor seleccion de lapisias
def _client_lapis_descs():
    """{TypeID: descripcion} de las lapisias del cliente abierto (dicen si van solo en accesorios, cascos...)."""
    try:
        from . import sdata_editor
        from .. import clientcheck
        app = sdata_editor.APP
        sah = app.st.get("s") if app is not None and not app.st.get("patch") else None
        if sah is None:
            return {}
        for p, doc in clientcheck.load_docs(sah):
            if p.lower().endswith("item\\item.sdata") and doc.kind == "Item":
                out = {}
                for _m, r in doc.tables[0].rows:
                    if r.get("ItemType") == gmdb.LAPIS_TYPE:
                        d = r.get("Description")
                        out[int(r.get("ItemTypeId") or 0)] = d.text if hasattr(d, "text") else str(d or "")
                return out
    except Exception:  # noqa - sin descripciones se decide solo con los campos
        pass
    return {}


class BestLapisDialog:
    """Elegir clase, stat y elemento y poner en las casillas las mejores lapisias para el item."""

    def __init__(self, ed):
        from .. import lapisbest as LB
        from . import prefs
        self.ed, self.LB, self.prefs = ed, LB, prefs
        self.item = LB.from_db(ed.item_def)
        self.kind = LB.item_kind(self.item.get("ItemType"))
        w = self.w = tk.Toplevel(ed.w)
        w.title(tr("lb_title"))
        w.transient(ed.w)
        w.resizable(False, False)
        f = tk.Frame(w)
        f.pack(fill="both", padx=12, pady=10)
        country = int(self.item.get("Country") or 0)
        dark = country in (3, 4, 5) or country not in (0, 1, 2) and getattr(ed.panel, "fac", 0) == 1
        from ..sdata import views
        self.cls_names = [tr(k) for k in views.CLASS_KEYS["dark" if dark else "light"]]
        job = ed.panel._char("Job") if hasattr(ed.panel, "_char") else None
        try:
            job = int(job) if job is not None else None
        except (TypeError, ValueError):
            job = None
        cls = LB.guess_class(self.item, job)
        usable = LB.item_classes(self.item)
        kind_txt = tr({"weapon": "lb_k_weapon", "armor": "lb_k_armor", "accessory": "lb_k_acc"}.get(
            self.kind, "lb_k_other"))
        tk.Label(f, text=tr("lb_item", self.item.get("Name"), kind_txt, self.item.get("MinLevel"),
                            ed.slots if ed.slots is not None else "?",
                            ", ".join(self.cls_names[i] for i in usable) or "-"),
                 anchor="w", justify="left", wraplength=460).grid(row=0, column=0, columnspan=2, sticky="w",
                                                                  pady=(0, 8))
        tk.Label(f, text=tr("lb_class")).grid(row=1, column=0, sticky="w", pady=2)
        self.cls = tk.StringVar(value=self.cls_names[cls])
        cb = ttk.Combobox(f, textvariable=self.cls, values=self.cls_names, state="readonly", width=22)
        cb.grid(row=1, column=1, sticky="w", pady=2)
        cb.bind("<<ComboboxSelected>>", lambda _e: (self.stat.set(self._class_stat()), self.update()))
        tk.Label(f, text=tr("lb_stat")).grid(row=2, column=0, sticky="w", pady=2)
        self.stat = tk.StringVar(value=self._class_stat())
        sb = ttk.Combobox(f, textvariable=self.stat, values=[s.upper() for s in LB.STATS], state="readonly",
                          width=8)
        sb.grid(row=2, column=1, sticky="w", pady=2)
        sb.bind("<<ComboboxSelected>>", lambda _e: self._remember_stat())
        self.el_names = [tr("lb_el_none")] + [tr("lb_el_" + e) for e in LB.ELEMENTS]
        tk.Label(f, text=tr("lb_elem")).grid(row=3, column=0, sticky="w", pady=2)
        self.elem = tk.StringVar(value=self.el_names[0])
        last = prefs.get("lapis_best_elem")
        if last in LB.ELEMENTS:
            self.elem.set(self.el_names[1 + LB.ELEMENTS.index(last)])
        eb = ttk.Combobox(f, textvariable=self.elem, values=self.el_names, state="readonly", width=14)
        eb.grid(row=3, column=1, sticky="w", pady=2)
        eb.bind("<<ComboboxSelected>>", lambda _e: self.update())
        pre = LB.element_of(self.item.get("Attrib"))[0]
        note = ""
        if self.kind != "armor":
            eb.config(state="disabled")
            self.elem.set(self.el_names[0])
            note = tr("lb_el_only_armor")
        elif pre:
            eb.config(state="disabled")
            self.elem.set(self.el_names[0])
            note = tr("lb_el_pre", tr("lb_el_" + pre))
        tk.Label(f, text=note, fg="#555", anchor="w", justify="left", wraplength=460).grid(
            row=4, column=0, columnspan=2, sticky="w")
        self.repeat = tk.BooleanVar(value=bool(prefs.get("lapis_best_repeat", True)))
        tk.Checkbutton(f, text=tr("lb_repeat"), variable=self.repeat, command=self.update).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        if not ed.lapis_descs:
            tk.Label(f, text=tr("lb_no_client"), fg="#8a5a00", anchor="w", justify="left", wraplength=460).grid(
                row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        tk.Label(f, text=tr("lb_result"), anchor="w").grid(row=7, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.out = tk.Label(f, text="", font=("Consolas", 9), anchor="w", justify="left", bg="#f6f6f6",
                            relief="groove", padx=6, pady=4, width=62)
        self.out.grid(row=8, column=0, columnspan=2, sticky="we")
        self.notes = tk.Label(f, text="", fg="#555", anchor="w", justify="left", wraplength=460)
        self.notes.grid(row=9, column=0, columnspan=2, sticky="w", pady=(4, 0))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(bar, text=tr("lb_apply"), font=("MS Sans Serif", 9, "bold"), command=self.apply).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right", padx=6)
        w.bind("<Escape>", lambda _e: w.destroy())
        self.update()

    def _cls_index(self):
        try:
            return self.cls_names.index(self.cls.get())
        except ValueError:
            return 0

    def _class_stat(self):
        custom = self.prefs.get("lapis_best_stats", {}) or {}
        st = custom.get(str(self._cls_index())) or self.LB.CLASS_STAT[self._cls_index()]
        return st.upper()

    def _remember_stat(self):
        custom = dict(self.prefs.get("lapis_best_stats", {}) or {})
        st = self.stat.get().capitalize()
        if st == self.LB.CLASS_STAT[self._cls_index()]:
            custom.pop(str(self._cls_index()), None)
        else:
            custom[str(self._cls_index())] = st
        self.prefs.put("lapis_best_stats", custom)
        self.update()

    def _element(self):
        k = self.el_names.index(self.elem.get()) if self.elem.get() in self.el_names else 0
        return self.LB.ELEMENTS[k - 1] if k else None

    def compute(self):
        slots = self.ed.slots if self.ed.slots is not None else len(self.ed.gems)
        return self.LB.best(self.item, self.ed.lapis_full, self.stat.get().capitalize(), slots, self._element(),
                            self.ed.lapis_descs, self.repeat.get())

    def update(self):
        gems, notes = self.compute()
        by = {int(l.get("ItemTypeId") or 0): l for l in self.ed.lapis_full}
        lines = []
        for k, g in enumerate(gems):
            lines.append("Gem%d  %s" % (k + 1, ("%d · %s" % (g, by[g].get("Name"))) if g in by else
                                        "0 · " + tr("ie_empty")))
        tot = self.LB.total(gems, self.ed.lapis_full)
        if tot:
            lines.append("")
            lines.append("= " + "   ".join("+%d %s" % (v, k.upper()) for k, v in tot.items()))
        self.out.config(text="\n".join(lines) if lines else tr("lb_no_slots"))
        shown = []
        for k, a in notes:
            if k in ("lb_n_pre_elem", "lb_n_no_elem"):
                a = (tr("lb_el_" + a[0]),)
            shown.append(tr(k, *a) if a else tr(k))
        self.notes.config(text="\n".join(shown))
        self.gems = gems

    def apply(self):
        self.prefs.put("lapis_best_elem", self._element() or "")
        self.prefs.put("lapis_best_repeat", bool(self.repeat.get()))
        for k, v in enumerate(self.ed.gems):
            g = self.gems[k] if k < len(self.gems) else 0
            v.set(self.ed._gem_text(str(g)))
        self.ed.info.config(text=tr("lb_applied"), fg="#1a6e1a")
        self.w.destroy()


# ------------------------------------------------------------------ editar un item del inventario
class ItemEditor:
    """Lapisias (Gem1-6), bonus de stats y encantamiento (CraftName), cantidad y durabilidad de un item."""

    def __init__(self, panel, row, online, charid):
        self.panel, self.gm, self.row, self.charid = panel, panel.gm, row, charid
        w = self.w = tk.Toplevel(panel.w)
        w.title(tr("ie_title"))
        w.transient(panel.w)
        name = row.get("ItemName") or ""
        tk.Label(w, text="%s   (ItemID %s · Bag %s · Slot %s)" % (str(name).strip(), row.get("ItemID"), row.get("Bag"),
                                                                 row.get("Slot")),
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=10, pady=(10, 2))
        if online:
            tk.Label(w, text=tr("ie_online"), fg="#b22", anchor="w", justify="left", wraplength=640).pack(
                fill="x", padx=10)
        self.info = tk.Label(w, text=tr("loading"), fg="#555", anchor="w", justify="left", wraplength=640)
        self.info.pack(fill="x", padx=10)
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10, pady=6)

        # lapisias
        gf = ttk.LabelFrame(body, text=tr("ie_gems"))
        gf.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.gems, self.gem_boxes = [], []
        for k in range(6):
            tk.Label(gf, text="Gem%d" % (k + 1)).grid(row=k, column=0, sticky="w", padx=4, pady=2)
            v = tk.StringVar(value=str(row.get("Gem%d" % (k + 1)) or 0))
            cb = ttk.Combobox(gf, textvariable=v, width=34)
            cb.grid(row=k, column=1, padx=4, pady=2)
            cb.bind("<FocusOut>", lambda e, v=v: v.set(self._gem_text(v.get())) if self._gem_id(v.get()) >= 0
                    else None)
            self.gems.append(v)
            self.gem_boxes.append(cb)
        tk.Label(gf, text=tr("ie_gems_hint"), fg="#555", justify="left", wraplength=290).grid(
            row=6, column=0, columnspan=2, sticky="w", padx=4, pady=(2, 4))
        self.best_btn = tk.Button(gf, text=tr("lb_btn"), state="disabled", command=self.best_lapis)
        self.best_btn.grid(row=7, column=0, columnspan=2, sticky="w", padx=4, pady=(0, 6))

        # stats
        sf = ttk.LabelFrame(body, text=tr("ie_stats"))
        sf.grid(row=0, column=1, sticky="nsew")
        stats, ench, armor = gmdb.parse_craft(row.get("CraftName"))
        self.craft0 = str(row.get("CraftName") or "")
        self.stats = {}
        for k, st in enumerate(gmdb.CRAFT_STATS):
            tk.Label(sf, text=st).grid(row=k % 5, column=(k // 5) * 2, sticky="w", padx=4, pady=2)
            v = tk.StringVar(value=str(stats[st]))
            big = st in gmdb.CRAFT_X100
            tk.Spinbox(sf, from_=0, to=9900 if big else 99, increment=100 if big else 1, textvariable=v,
                       width=7).grid(row=k % 5, column=(k // 5) * 2 + 1, padx=4, pady=2, sticky="w")
            v.trace_add("write", lambda *_: self._craft_preview())
            self.stats[st] = v
        tk.Label(sf, text=tr("ie_enchant")).grid(row=5, column=0, sticky="w", padx=4, pady=(8, 2))
        self.ench = tk.StringVar(value=str(ench))
        self.ench.trace_add("write", lambda *_: self._craft_preview())
        tk.Spinbox(sf, from_=0, to=20, textvariable=self.ench, width=7).grid(row=5, column=1, padx=4, pady=(8, 2),
                                                                             sticky="w")
        self.armor = tk.BooleanVar(value=bool(armor) if armor is not None else not self._is_weapon())
        fr = tk.Frame(sf)
        fr.grid(row=6, column=0, columnspan=4, sticky="w", padx=4)
        tk.Radiobutton(fr, text=tr("ie_weapon"), variable=self.armor, value=False,
                       command=self._craft_preview).pack(side="left")
        tk.Radiobutton(fr, text=tr("ie_armor"), variable=self.armor, value=True,
                       command=self._craft_preview).pack(side="left")
        self.craft_lbl = tk.Label(sf, text="", font=("Consolas", 10), fg="#333")
        self.craft_lbl.grid(row=7, column=0, columnspan=4, sticky="w", padx=4, pady=(4, 4))

        # cantidad y durabilidad
        of = ttk.LabelFrame(body, text=tr("ie_other"))
        of.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.count = tk.StringVar(value=str(row.get("Count") or 1))
        tk.Label(of, text="Count").pack(side="left", padx=4)
        tk.Spinbox(of, from_=1, to=255, textvariable=self.count, width=6).pack(side="left", padx=(0, 16))
        self.quality = None
        if "Quality" in row:
            self.quality = tk.StringVar(value=str(row.get("Quality") or 0))
            tk.Label(of, text=tr("ie_quality")).pack(side="left", padx=4)
            tk.Spinbox(of, from_=0, to=65535, textvariable=self.quality, width=8).pack(side="left")
            self.qmax = tk.Label(of, text="", fg="#555")
            self.qmax.pack(side="left", padx=6)

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=10)
        tk.Button(bar, text=tr("ie_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="right")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right", padx=6)
        pb = tk.Button(bar, text=tr("ip_menu"))
        pb.config(command=lambda: self.preset_menu(pb))
        pb.pack(side="left")
        tk.Button(bar, text=tr("ie_sql"), command=self.save_sql).pack(side="left", padx=6)
        tk.Button(bar, text=tr("ie_clear_gems"), command=lambda: [v.set("0") for v in self.gems]).pack(side="left")
        tk.Button(bar, text=tr("ie_clear_stats"), command=self._clear_stats).pack(side="left", padx=6)
        self._craft_preview()
        _bg(self.w, self._load, self._loaded, lambda m: self.info.config(text=m, fg="#b22"))

    def _is_weapon(self):
        from ..sdata import views
        t = int(self.row.get("ItemID") or 0) // 1000
        return t in (views.LIGHT_WEAPONS | views.DARK_WEAPONS) and t not in views.KIND_TYPES["wk_shield"]

    def _load(self):
        lapis, item = self.gm.lapis(), self.gm.item_row(self.row.get("ItemID"))
        try:
            full = self.gm.lapis_rows()
        except Exception:  # noqa - la mejor seleccion queda apagada
            full = []
        return lapis, item, full, _client_lapis_descs()

    def _loaded(self, res):
        lapis, item, self.lapis_full, self.lapis_descs = res
        self.item_def = item
        if self.lapis_full and item:
            self.best_btn.config(state="normal")
        self.lapis = {int(tid): str(n or "").strip() for tid, n in lapis}
        values = ["0 · " + tr("ie_empty")] + ["%d · %s" % (tid, n) for tid, n in sorted(self.lapis.items())]
        for v, cb in zip(self.gems, self.gem_boxes):
            cb.config(values=values)
            v.set(self._gem_text(v.get()))
        low = {k.lower(): val for k, val in (item or {}).items()}
        slots = low.get("slot")
        self.slots = int(slots) if slots is not None else None
        if slots is not None:
            for k, cb in enumerate(self.gem_boxes):
                if k >= int(slots) and self._gem_id(self.gems[k].get()) == 0:
                    cb.config(state="disabled")
        if self.quality is not None and low.get("quality") is not None:
            self.qmax.config(text=tr("ie_qmax", low.get("quality")))
        self.info.config(text=tr("ie_info", slots if slots is not None else "?", len(self.lapis)), fg="#555")

    def best_lapis(self):
        BestLapisDialog(self)

    def _gem_text(self, v):
        gid = self._gem_id(v)
        if gid == 0:
            return "0 · " + tr("ie_empty")
        return "%d · %s" % (gid, getattr(self, "lapis", {}).get(gid, "?"))

    @staticmethod
    def _gem_id(v):
        s = str(v).split("·")[0].strip()
        try:
            return int(s)
        except ValueError:
            return -1

    def _craft(self):
        stats = {}
        for k, v in self.stats.items():
            try:
                stats[k] = int(float(v.get() or 0))
            except ValueError:
                raise ValueError(tr("ie_bad", k))
        try:
            ench = int(self.ench.get() or 0)
        except ValueError:
            raise ValueError(tr("ie_bad", tr("ie_enchant")))
        return gmdb.build_craft(stats, ench, self.armor.get())

    def _craft_preview(self):
        if not hasattr(self, "craft_lbl"):
            return
        try:
            self.craft_lbl.config(text="CraftName: " + self._craft(), fg="#333")
        except ValueError as e:
            self.craft_lbl.config(text=str(e), fg="#b22")

    def _clear_stats(self):
        for v in self.stats.values():
            v.set("0")
        self.ench.set("0")

    def _values(self):
        """Lo que hay en la ventana: {columna: valor} de todas las columnas que se editan (valida todo)."""
        vals = {}
        for k, v in enumerate(self.gems):
            gid = self._gem_id(v.get())
            if gid < 0 or gid > 255:
                raise ValueError(tr("ie_bad", "Gem%d" % (k + 1)))
            if gid and getattr(self, "lapis", None) and gid not in self.lapis:
                raise ValueError(tr("ie_no_lapis", gid))
            vals["Gem%d" % (k + 1)] = gid
        vals["CraftName"] = self._craft()
        n = int(self.count.get())
        if not 1 <= n <= 255:
            raise ValueError(tr("ie_bad", "Count"))
        vals["Count"] = n
        if self.quality is not None:
            vals["Quality"] = int(self.quality.get())
        return vals

    def _changes(self):
        vals = self._values()
        changes = {}
        for col, v in vals.items():
            if col == "CraftName":
                if v != self.craft0 and not (self.craft0.strip() == "" and v == "0" * 20):
                    changes[col] = v
            elif v != int(self.row.get(col) or 0):
                changes[col] = v
        return vals, changes

    def _key(self):
        if self.row.get("ItemUID") is not None:
            return {"ItemUID": self.row["ItemUID"]}
        return {"Bag": self.row.get("Bag"), "Slot": self.row.get("Slot"), "ItemID": self.row.get("ItemID")}

    def save(self):
        try:
            _vals, changes = self._changes()
        except ValueError as e:
            messagebox.showerror(tr("ie_title"), str(e), parent=self.w)
            return
        if not changes:
            self.w.destroy()
            return
        plan = self.gm.plan_item_edit(self.charid, self._key(), changes)
        if not plan:
            return
        panel = self.panel
        what = "%s · %s" % (tr("ie_title"), self.row.get("ItemName") or self.row.get("ItemID"))

        def ok():
            self.w.destroy()
            run_gm(panel.w, self.gm, plan, what,
                   lambda n: (panel.say(tr("gm_done", n)), panel.load_char()), panel.err, tr("ie_title"))
        confirm_plan(self.w, tr("ie_title"), plan, ok, tr("ie_note"))

    # ------------------------------------------------------------ guardar la consulta
    def save_sql(self):
        """La configuracion completa del item como UPDATE en un .sql (para correrlo despues)."""
        import os
        import time
        from tkinter import filedialog
        from ..syncdiff import sql_text
        try:
            vals = self._values()
        except ValueError as e:
            messagebox.showerror(tr("ie_title"), str(e), parent=self.w)
            return
        plan = self.gm.plan_item_edit(self.charid, self._key(), vals)
        if not plan:
            return
        name = str(self.row.get("ItemName") or self.row.get("ItemID")).strip()
        safe = "".join(ch if ch.isalnum() or ch in " -_+" else "_" for ch in name).strip() or "item"
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".sql", filetypes=[("SQL", "*.sql")],
                                         initialfile="%s.sql" % safe, confirmoverwrite=False)
        if not p:
            return
        mode = "w"
        if os.path.exists(p):
            ans = messagebox.askyesnocancel(tr("ie_title"), tr("ie_sql_append", os.path.basename(p)), parent=self.w)
            if ans is None:
                return
            mode = "a" if ans else "w"
        head = "-- %s · %s · CharID %s · %s\n" % (name, ", ".join("%s %s" % kv for kv in self._key().items()),
                                                  self.charid, time.strftime("%Y-%m-%d %H:%M"))
        with open(p, mode, encoding="utf-8-sig" if mode == "w" else "utf-8") as fh:
            fh.write(("\n" if mode == "a" else "") + head + sql_text(plan))
        self.info.config(text=tr("ie_sql_saved", p), fg="#1a5e1a")

    # ------------------------------------------------------------ plantillas
    def _preset_now(self, name):
        stats = {k: int(float(v.get() or 0)) for k, v in self.stats.items()}
        return dict(name=name, item_id=int(self.row.get("ItemID") or 0),
                    item_name=str(self.row.get("ItemName") or "").strip(),
                    gems=[max(0, self._gem_id(v.get())) for v in self.gems], stats=stats,
                    enchant=int(self.ench.get() or 0), armor=self.armor.get())

    def save_preset(self):
        from .. import itempresets
        try:
            self._values()
        except ValueError as e:
            messagebox.showerror(tr("ie_title"), str(e), parent=self.w)
            return
        default = "%s +%s" % (str(self.row.get("ItemName") or "").strip(), self.ench.get())
        name = simpledialog.askstring(tr("ip_title"), tr("ip_name"), initialvalue=default, parent=self.w)
        if not name or not name.strip():
            return
        itempresets.add(self._preset_now(name.strip()))
        self.info.config(text=tr("ip_saved", name.strip(), itempresets.PATH), fg="#1a5e1a")

    def apply_preset(self, p):
        slots = getattr(self, "slots", None)
        skipped = 0
        for k, (v, g) in enumerate(zip(self.gems, p["gems"])):
            if slots is not None and k >= slots:
                skipped += 1 if g else 0
                continue
            v.set(self._gem_text(g))
        for k, v in self.stats.items():
            v.set(str(p["stats"].get(k, 0)))
        self.ench.set(str(p["enchant"]))
        msg = tr("ip_loaded", p["name"])
        if p["item_id"] != int(self.row.get("ItemID") or 0):
            msg += " " + tr("ip_other_item", p["item_name"] or p["item_id"])
        if skipped:
            msg += " " + tr("ip_skipped", skipped)
        self.info.config(text=msg, fg="#1a5e1a")

    def preset_menu(self, button):
        from .. import itempresets
        m = tk.Menu(self.w, tearoff=0)
        m.add_command(label=tr("ip_save"), command=self.save_preset)
        m.add_separator()
        same, kind, other = itempresets.grouped(itempresets.load(), self.row.get("ItemID") or 0)

        def label(p, with_item):
            g = sum(1 for x in p["gems"] if x)
            txt = "%s   (+%d, %d lapis)" % (p["name"], p["enchant"], g)
            return ("%s · %s" % (p["item_name"] or p["item_id"], txt)) if with_item else txt
        if not (same or kind or other):
            m.add_command(label=tr("ip_none"), state="disabled")
        for p in same:
            m.add_command(label="★ " + label(p, False), command=lambda p=p: self.apply_preset(p))
        if kind:
            sub = tk.Menu(m, tearoff=0)
            for p in kind:
                sub.add_command(label=label(p, True), command=lambda p=p: self.apply_preset(p))
            m.add_cascade(label=tr("ip_same_type", len(kind)), menu=sub)
        if other:
            sub = tk.Menu(m, tearoff=0)
            for p in other:
                sub.add_command(label=label(p, True), command=lambda p=p: self.apply_preset(p))
            m.add_cascade(label=tr("ip_others", len(other)), menu=sub)
        m.add_separator()
        mine = same + kind + other
        if mine:
            sub = tk.Menu(m, tearoff=0)
            for p in mine:
                sub.add_command(label=label(p, True), command=lambda p=p: self._del_preset(p))
            m.add_cascade(label=tr("ip_delete"), menu=sub)
        m.add_command(label=tr("ip_export"), command=self._export_presets)
        m.add_command(label=tr("ip_import"), command=self._import_presets)
        try:
            m.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())
        finally:
            m.grab_release()

    def _del_preset(self, p):
        from .. import itempresets
        if messagebox.askyesno(tr("ip_title"), tr("ip_ask_delete", p["name"]), parent=self.w):
            itempresets.remove(p["name"], p["item_id"])

    def _export_presets(self):
        import shutil
        from tkinter import filedialog
        from .. import itempresets
        if not itempresets.load():
            return
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".json", filetypes=[("JSON", "*.json")],
                                         initialfile="plantillas_items.json")
        if p:
            shutil.copyfile(itempresets.PATH, p)
            self.info.config(text=tr("ie_sql_saved", p), fg="#1a5e1a")

    def _import_presets(self):
        from tkinter import filedialog
        from .. import itempresets
        p = filedialog.askopenfilename(parent=self.w, filetypes=[("JSON", "*.json")])
        if p:
            n = itempresets.import_file(p)
            self.info.config(text=tr("ip_imported", n), fg="#1a5e1a")


# ------------------------------------------------------------------ item del banco de la cuenta
class BankItemDialog:
    """Cantidad, pasar al inventario del personaje elegido o quitar un item del banco (UserStoredPointItems)."""

    def __init__(self, panel, row):
        self.p, self.row = panel, row
        d = self.d = tk.Toplevel(panel.w)
        d.title(tr("ie_bank_title"))
        d.transient(panel.w)
        name = str(row.get("ItemName") or row.get("ItemID")).strip()
        tk.Label(d, text="%s   (ItemID %s · Slot %s)" % (name, row.get("ItemID"), row.get("Slot")),
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(d, text=tr("bk_hint"), fg="#555", justify="left", wraplength=520, anchor="w").pack(fill="x", padx=10)
        f = tk.Frame(d)
        f.pack(fill="x", padx=10, pady=8)
        self.count = tk.StringVar(value=str(row.get("ItemCount") or 1))
        if "ItemCount" in row:
            tk.Label(f, text="ItemCount").pack(side="left")
            tk.Spinbox(f, from_=1, to=255, textvariable=self.count, width=6).pack(side="left", padx=4)
            tk.Button(f, text=tr("bk_save_count"), command=self.save_count).pack(side="left", padx=4)
        bar = tk.Frame(d)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        cname = panel._char("CharName")
        b = tk.Button(bar, text=tr("bk_to_inv", cname or "-"), font=("MS Sans Serif", 9, "bold"),
                      command=self.to_inv)
        b.pack(side="left")
        if cname is None:
            b.config(state="disabled")
        tk.Button(bar, text=tr("bk_delete"), command=self.delete).pack(side="left", padx=6)
        tk.Button(bar, text=tr("dlg_cancel"), command=d.destroy).pack(side="right")

    def _count(self):
        try:
            return max(1, min(255, int(self.count.get())))
        except ValueError:
            return 1

    def save_count(self):
        n = self._count()
        self.d.destroy()
        try:
            plan = self.p.gm.plan_bank_count(self.p.uid, self.row["Slot"], n)
        except ValueError as e:
            self.p.err(str(e))
            return
        self.p._apply(tr("ie_bank_title"), plan)

    def delete(self):
        self.d.destroy()
        try:
            plan = self.p.gm.plan_bank_delete(self.p.uid, self.row["Slot"])
        except ValueError as e:
            self.p.err(str(e))
            return
        self.p._apply(tr("bk_delete"), plan)

    def to_inv(self):
        p, row, n = self.p, self.row, self._count()
        cid, cname, uid = p._char("CharID"), p._char("CharName"), p.uid
        self.d.destroy()

        def done(res):
            plan, (bag, slot) = res
            note = tr("gm_give_inv_note", cname, bag, slot)
            if p._char("LoginStatus"):
                note = tr("gm_give_online") + "\n\n" + note
            what = "%s · %s" % (tr("bk_to_inv", cname), row.get("ItemName") or row.get("ItemID"))

            def ok():
                run_gm(p.w, p.gm, plan, what,
                       lambda k: (p.say(tr("gm_done", k)), p.load_account(), p.load_char()), p.err,
                       tr("bk_to_inv", cname))
            confirm_plan(p.w, tr("bk_to_inv", cname), plan, ok, note)
        _bg(p.w, lambda: p.gm.plan_bank_to_inventory(uid, row["Slot"], cid, row["ItemID"], n), done, p.err)


class BankCheck:
    """Por que un item del deposito de la tienda no aparece en el juego: revisa las filas de la cuenta y explica que
    el servidor (ps_dbAgent) guarda el deposito en memoria mientras la cuenta esta en uso."""

    def __init__(self, panel, uid, account):
        self.panel, self.uid = panel, uid
        self.gm = panel.gm
        w = self.w = tk.Toplevel(panel.w)
        w.title(tr("bkc_title", account))
        w.geometry("900x560")
        self.t = tk.Text(w, wrap="word", font=("Segoe UI", 9))
        for tag, col in (("ok", "#1a6e1a"), ("bad", "#b01818"), ("det", "#555555")):
            self.t.tag_configure(tag, foreground=col)
        self.t.tag_configure("h", font=("Segoe UI", 10, "bold"))
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        self.t.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.fix_btn = tk.Button(bar, text=tr("bkc_fix"), state="disabled", command=self.fix)
        self.fix_btn.pack(side="left")
        tk.Button(bar, text=tr("gm_refresh"), command=self.load).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.load()

    def load(self):
        self.t.delete("1.0", "end")
        self.t.insert("end", tr("loading"))
        _bg(self.w, lambda: self.gm.bank_check(self.uid), self.show,
            lambda m: (self.t.delete("1.0", "end"), self.t.insert("end", m, ("bad",))))

    def show(self, rep):
        t = self.t
        t.delete("1.0", "end")
        t.insert("end", tr("bkc_table", "%s.dbo.%s" % rep["table"]) + "\n", ("h",))
        t.insert("end", tr("bkc_cols", ", ".join(rep["cols"])) + "\n", ("det",))
        if rep["other"] is not None:
            t.insert("end", tr("bkc_other", "%s.dbo.%s" % rep["other"], rep["other_n"]) + "\n",
                     ("bad",) if rep["other_n"] else ("det",))
        t.insert("end", tr("bkc_account", rep.get("uid", ""), ", ".join(rep.get("chars") or []) or "-") + "\n",
                 ("det",))
        if rep.get("game") is not None:
            g = rep["game"]
            same = sorted((int(a), int(b)) for a, b, *_c in g) == sorted(
                (int(r[0]), int(r[1])) for r in rep["rows"] if r[0] is not None and r[1] is not None)
            t.insert("end", tr("bkc_game", len(g)) + "\n", ("ok",) if same else ("bad",))
            for r in g[:20]:
                t.insert("end", "      " + "  ".join(str(x) for x in r) + "\n", ("det",))
            if not same:
                t.insert("end", tr("bkc_game_diff") + "\n", ("bad",))
        elif rep.get("game_err"):
            t.insert("end", tr("bkc_game_err", rep["game_err"]) + "\n", ("bad",))
        t.insert("end", "\n")
        if rep["online"]:
            t.insert("end", tr("bkc_online", ", ".join(rep["online"])) + "\n\n", ("bad",))
        rows = rep["rows"]
        t.insert("end", tr("bkc_rows", len(rows)) + "\n", ("h",))
        bad = 0
        fixable = 0
        for sl, iid, n, nm, stack, probs in rows:
            txt = "  %s %s · ItemID %s · %s · x%d" % ("✘" if probs else "✔", tr("bkc_slot", sl), iid, nm or "?", n)
            t.insert("end", txt + "\n", ("bad",) if probs else ("ok",))
            for p in probs:
                t.insert("end", "      " + (tr("bkc_p_stack", stack) if p == "stack" else tr("bkc_p_" + p)) + "\n",
                         ("det",))
                bad += 1
                if p != "noitem":
                    fixable += 1
        if not rows:
            t.insert("end", "  " + tr("bkc_empty") + "\n", ("det",))
        t.insert("end", "\n" + tr("bkc_why") + "\n", ("det",))
        self.fix_btn.config(state="normal" if fixable else "disabled")

    def fix(self):
        def get():
            return self.gm.plan_bank_fix(self.uid)

        def done(plan):
            if not plan:
                return
            what = "%s · %s" % (tr("bkc_fix"), self.uid)

            def ok():
                run_gm(self.w, self.gm, plan, what, lambda n: (self.load(), self.panel.load_account()),
                       lambda m: messagebox.showerror(self.w.title(), m, parent=self.w), tr("bkc_fix"))
            confirm_plan(self.w, tr("bkc_fix"), plan, ok, tr("bkc_fix_note"))
        _bg(self.w, get, done, lambda m: messagebox.showerror(self.w.title(), m, parent=self.w))


def simulate_map(gm, counts, kills, mult=1.0, seed=None):
    """counts = {MobID: cuantos hay}; kills = muertes en total (se reparten segun cuantos hay de cada uno).
    mult = multiplicador de drops (evento). Devuelve ([(ItemID, nombre, salieron)], {MobID: muertes}, total)."""
    total_n = sum(counts.values()) or 1
    per_mob = {m: int(round(kills * c / float(total_n))) for m, c in counts.items()}
    got, total, cache = {}, 0, {}
    for mob, k in per_mob.items():
        if k <= 0:
            continue
        slots = gm.drops(mob)
        slots = {s: (g, int(r * mult)) for s, (g, r) in slots.items()}
        for g in {g for g, r in slots.values() if g and r}:
            if g not in cache:
                cache[g] = gm.items_of_grade(g)
        res, n = gmdb.simulate_drops(slots, cache, k, seed)
        total += n
        for _slot, _g, iid, name, _exp, hits in res:
            if hits and iid is not None:
                key = (iid, str(name or "").strip())
                got[key] = got.get(key, 0) + hits
    rows = sorted(((iid, name, n) for (iid, name), n in got.items()), key=lambda x: -x[2])
    return rows, per_mob, total


class MapDropSim:
    def __init__(self, parent, gm, title, counts):
        self.gm, self.counts = gm, counts
        w = self.w = tk.Toplevel(parent)
        w.title(tr("ms_title", title))
        w.geometry("760x540")
        tk.Label(w, text=tr("ms_hint"), fg="#555", anchor="w", justify="left", wraplength=720).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        self.v = {k: tk.StringVar(value=d) for k, d in (("kph", "300"), ("hours", "1"), ("mult", "1"))}
        for i, (k, key) in enumerate((("kph", "ms_kph"), ("hours", "ms_hours"), ("mult", "ms_mult"))):
            tk.Label(top, text=tr(key)).grid(row=0, column=i * 2, sticky="w", padx=(0 if i == 0 else 10, 2))
            tk.Entry(top, textvariable=self.v[k], width=7).grid(row=0, column=i * 2 + 1)
        tk.Button(top, text=tr("ds_run"), command=self.run).grid(row=0, column=6, padx=10)
        fr, self.tv = _tree(w, [(tr("ms_item"), 380), (tr("ms_got"), 100), (tr("ms_per_h"), 100)], 16)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        self.info = tk.Label(bar, text=tr("ms_mobs", len(counts), sum(counts.values())), fg="#555", anchor="w")
        self.info.pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")

    def run(self):
        try:
            kph = max(1, int(self.v["kph"].get()))
            hours = max(0.1, float(self.v["hours"].get().replace(",", ".")))
            mult = max(0.0, float(self.v["mult"].get().replace(",", ".")))
        except ValueError:
            self.info.config(text=tr("ds_bad"), fg="#b01818")
            return
        kills = int(kph * hours)
        self.info.config(text=tr("loading"), fg="#555")

        def done(res):
            rows, _per, total = res
            self.tv.delete(*self.tv.get_children())
            for i, (iid, name, n) in enumerate(rows):
                self.tv.insert("", "end", iid=str(i), values=("%s  %s" % (iid, name), n, "%.1f" % (n / hours)))
            self.info.config(text=tr("ms_done", kills, total, len(rows)), fg="#555")
        _bg(self.w, lambda: simulate_map(self.gm, self.counts, kills, mult), done,
            lambda m: self.info.config(text=m, fg="#b01818"))


def spawn_point(sv, faction):
    """(x, y, z) del centro de la zona de aparicion de esa faccion (0 Luz, 1 Furia) en un Svmap, o None.
    En el .svmap la faccion va como 1 = Luz, 2 = Furia, 0 = las dos."""
    cands = [sp for sp in sv.spawns if not sp.get("_empty")]
    if not cands:
        return None
    want = (faction + 1) if faction in (0, 1) else None
    pick = [sp for sp in cands if sp["Faction"] == want] or [sp for sp in cands if sp["Faction"] == 0] or cands
    b = pick[0]["Box"]
    return ((b[0] + b[3]) / 2.0, max(b[1], b[4]), (b[2] + b[5]) / 2.0)


class MoveChar:
    def __init__(self, panel, cid, name, login, faction, cur_map):
        self.panel, self.cid, self.name, self.faction = panel, cid, name, faction
        w = self.w = tk.Toplevel(panel.w)
        w.title(tr("mv_title", name))
        w.transient(panel.w)
        w.geometry("560x380")
        tk.Label(w, text=tr("mv_hint", cur_map if cur_map is not None else "?"), fg="#555", justify="left",
                 wraplength=530).pack(fill="x", padx=10, pady=(8, 4))
        if login not in (None, 0):
            tk.Label(w, text=tr("mv_online"), fg="#b01818", justify="left", wraplength=530).pack(fill="x", padx=10)
        f = tk.Frame(w)
        f.pack(fill="x", padx=10, pady=4)
        tk.Label(f, text=tr("mv_map")).grid(row=0, column=0, sticky="w")
        self.map_cb = ttk.Combobox(f, width=40)
        self.map_cb.grid(row=0, column=1, columnspan=3, sticky="w", pady=2)
        self.map_cb.bind("<<ComboboxSelected>>", lambda _e: self.map_changed())
        self.map_cb.bind("<Return>", lambda _e: self.map_changed())
        self.v = {k: tk.StringVar() for k in ("x", "y", "z")}
        for i, k in enumerate(("x", "y", "z")):
            tk.Label(f, text=k.upper() + ":").grid(row=1, column=i * 2, sticky="e", padx=(0 if i == 0 else 8, 2))
            tk.Entry(f, textvariable=self.v[k], width=10).grid(row=1, column=i * 2 + 1, sticky="w", pady=2)
        self.info = tk.Label(w, text="", fg="#555", justify="left", wraplength=530)
        self.info.pack(fill="x", padx=10, pady=4)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("mv_do"), font=("MS Sans Serif", 9, "bold"), command=self.do).pack(side="left")
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.fill_maps()

    def _map_dir(self):
        return DropsDialog._map_dir(self)

    def fill_maps(self):
        d = self._map_dir()
        if not d or not os.path.isdir(d):
            self.info.config(text=tr("mv_no_maps"))
            return
        names = [f for f in os.listdir(d) if f.lower().endswith(".svmap")]
        names.sort(key=lambda f: (len(f), f))
        from .. import mapnames
        known = mapnames.names(_client_sah())
        self.map_cb.config(values=[mapnames.label(None, f[:-6], known) if f[:-6].isdigit() else f[:-6]
                                   for f in names])

    def map_id(self):
        t = self.map_cb.get().split("·")[0].strip()
        return int(t) if t.isdigit() else None

    def map_changed(self):
        from ..svmap import Svmap
        m = self.map_id()
        d = self._map_dir()
        if m is None or not d:
            return
        try:
            with open(os.path.join(d, "%d.svmap" % m), "rb") as fh:
                sv = Svmap(fh.read())
        except Exception as e:  # noqa
            self.info.config(text=tr("mv_no_spawn") + " (%s)" % e, fg="#b01818")
            return
        p = spawn_point(sv, self.faction)
        if p is None:
            self.info.config(text=tr("mv_no_spawn"), fg="#b01818")
            return
        for k, val in zip(("x", "y", "z"), p):
            self.v[k].set("%.1f" % val)
        self.info.config(text=tr("mv_spawn"), fg="#555")

    def do(self):
        m = self.map_id()
        try:
            x, y, z = (float(self.v[k].get().replace(",", ".")) for k in ("x", "y", "z"))
        except ValueError:
            self.info.config(text=tr("mv_bad"), fg="#b01818")
            return
        if m is None:
            self.info.config(text=tr("mv_bad"), fg="#b01818")
            return
        try:
            plan = self.panel.gm.plan_move_char(self.cid, m, x, y, z)
        except ValueError as e:
            self.info.config(text=str(e), fg="#b01818")
            return
        self.w.destroy()
        self.panel._apply_char(tr("mv_title", self.name), plan, tr("mv_note"))
