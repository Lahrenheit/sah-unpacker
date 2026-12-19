# -*- coding: utf-8 -*-
"""Regalos del panel de GM: AP (puntos de la tienda, Users_Master.Point) e items a una cuenta, a un personaje, a un
gremio, a todas las cuentas, a los conectados, a una faccion o desde un nivel.

Los items van al banco de la cuenta (UserStoredPointItems, lo que se retira con el NPC del banco) partidos en
montones de lo que entra en un lugar (Items.Count). A un solo personaje desconectado tambien se le puede poner en el
inventario. Antes de ejecutar se muestra el SQL; todo queda en el registro de GM y con su copia para deshacer."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from .. import gmdb
from .gmpanel import _bg, _tree, _set_cols, _show, confirm_plan, run_gm


class Gifts:
    LIMIT = 100000

    def __init__(self, root, db, preset=None):
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("gf_title"))
        w.geometry("1020x700")
        tk.Label(w, text=tr("gf_hint"), fg="#555", anchor="w", justify="left", wraplength=940).pack(
            fill="x", padx=10, pady=(8, 4))

        who = tk.LabelFrame(w, text=tr("gf_who"), padx=8, pady=4)
        who.pack(fill="x", padx=10)
        self.kind = tk.StringVar(value="account")
        self.kinds = [(k, tr("gf_k_" + k)) for k in gmdb.Gm.TARGETS]
        self.kind_cb = ttk.Combobox(who, state="readonly", width=34, values=[t for _k, t in self.kinds])
        self.kind_cb.current(0)
        self.kind_cb.grid(row=0, column=0, sticky="w")
        self.kind_cb.bind("<<ComboboxSelected>>", lambda e: self.kind_changed())
        self.value = tk.StringVar()
        self.val_e = tk.Entry(who, textvariable=self.value, width=30)
        self.val_e.grid(row=0, column=1, sticky="w", padx=6)
        self.val_e.bind("<Return>", lambda e: self.find())
        self.fac = ttk.Combobox(who, state="readonly", width=14, values=[tr("gf_light"), tr("gf_fury")])
        self.fac.current(0)
        self.clean = tk.IntVar(value=1)
        tk.Checkbutton(who, text=tr("gf_clean"), variable=self.clean).grid(row=0, column=3, sticky="w", padx=6)
        tk.Button(who, text=tr("gf_find"), command=self.find).grid(row=0, column=4, padx=6)
        self.val_hint = tk.Label(who, text="", fg="#555", anchor="w")
        self.val_hint.grid(row=1, column=0, columnspan=5, sticky="w")
        fr, self.tv = _tree(w, [(tr("gm_accounts"), 220), (tr("gf_char"), 220)], 9)
        fr.pack(fill="both", expand=True, padx=10, pady=4)
        self.count_lbl = tk.Label(w, text="", anchor="w", font=("Segoe UI", 9, "bold"))
        self.count_lbl.pack(fill="x", padx=10)

        what = tk.LabelFrame(w, text=tr("gf_what"), padx=8, pady=4)
        what.pack(fill="x", padx=10, pady=4)
        self.mode = tk.StringVar(value="ap")
        r0 = tk.Frame(what)
        r0.grid(row=0, column=0, columnspan=8, sticky="w")
        tk.Radiobutton(r0, text=tr("gf_ap"), variable=self.mode, value="ap", command=self.mode_changed).pack(
            side="left")
        self.ap = tk.StringVar(value="1000")
        tk.Entry(r0, textvariable=self.ap, width=10, justify="right").pack(side="left", padx=4)
        tk.Label(r0, text=tr("gf_ap_hint"), fg="#555").pack(side="left")
        r1 = tk.Frame(what)
        r1.grid(row=1, column=0, columnspan=8, sticky="w", pady=(6, 0))
        tk.Radiobutton(r1, text=tr("gf_item"), variable=self.mode, value="item", command=self.mode_changed).pack(
            side="left")
        self.q = tk.StringVar()
        e = tk.Entry(r1, textvariable=self.q, width=24)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find_item())
        tk.Button(r1, text=tr("tl_search_btn"), command=self.find_item).pack(side="left")
        tk.Label(r1, text=tr("gm_count")).pack(side="left", padx=(14, 2))
        self.count = tk.StringVar(value="1")
        tk.Entry(r1, textvariable=self.count, width=6, justify="right").pack(side="left")
        self.inv = tk.IntVar(value=0)
        self.inv_cb = tk.Checkbutton(r1, text=tr("gf_to_inv"), variable=self.inv)
        self.inv_cb.pack(side="left", padx=10)
        fr, self.it = _tree(what, [("", 200)], 5)
        fr.grid(row=2, column=0, columnspan=8, sticky="we", pady=4)
        what.columnconfigure(7, weight=1)
        self.it.bind("<<TreeviewSelect>>", lambda e: self.item_picked())
        self.item_lbl = tk.Label(what, text="", fg="#1a5e1a", anchor="w")
        self.item_lbl.grid(row=3, column=0, columnspan=8, sticky="w")

        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("gf_give"), font=("MS Sans Serif", 9, "bold"), command=self.give).pack(side="left")
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=12, fill="x", expand=True)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        tk.Button(bar, text=tr("gfh_title") + "...", command=self.history).pack(side="right", padx=6)
        tk.Button(bar, text=tr("gfs_list") + "...", command=lambda: ScheduleList(self.w)).pack(side="right", padx=6)
        tk.Button(bar, text=tr("gfs_btn"), command=self.schedule).pack(side="left", padx=8)
        self.people, self.icols, self.irows, self.item = [], [], [], None
        if preset:
            k, v = preset
            self.kind_cb.current([x for x, _t in self.kinds].index(k))
            self.value.set(v)
        self.kind_changed()
        self.mode_changed()
        if preset:
            self.find()

    # ------------------------------------------------------------ a quien
    def _kind(self):
        return self.kinds[self.kind_cb.current()][0]

    def kind_changed(self):
        k = self._kind()
        self.fac.grid_forget()
        self.val_e.grid_forget()
        if k == "faction":
            self.fac.grid(row=0, column=1, sticky="w", padx=6)
        elif k not in ("all", "online"):
            self.val_e.grid(row=0, column=1, sticky="w", padx=6)
        self.val_hint.config(text=tr("gf_v_" + k))
        self.people = []
        self.tv.delete(*self.tv.get_children())
        self.count_lbl.config(text="")
        self.mode_changed()

    def _value(self):
        k = self._kind()
        if k == "faction":
            return self.fac.current()
        return self.value.get().strip()

    def find(self):
        k, v = self._kind(), self._value()
        if k in ("account", "char", "guild") and not v:
            self.say(tr("gf_need_value"), True)
            return
        if k in ("level", "top"):
            try:
                int(v)
            except ValueError:
                self.say(tr("gf_need_level"), True)
                return
        self.say(tr("loading"))
        _bg(self.w, lambda: self.gm.recipients(k, v, bool(self.clean.get()), self.LIMIT), self._found, self.err)

    def _found(self, rows):
        self.people = rows
        self.tv.delete(*self.tv.get_children())
        for i, (_u, uid, ch) in enumerate(rows[:3000]):
            self.tv.insert("", "end", iid=str(i), values=(uid, ch))
        self.count_lbl.config(text=tr("gf_count", len(rows)) if rows else tr("gf_nobody"),
                              fg="#1a5e1a" if rows else "#b01818")
        self.say("")
        self.mode_changed()

    # ------------------------------------------------------------ que
    def mode_changed(self):
        single = self._kind() == "char" and len(self.people) == 1
        self.inv_cb.config(state="normal" if self.mode.get() == "item" and single else "disabled")
        if not single:
            self.inv.set(0)

    def find_item(self):
        _bg(self.w, lambda: self.gm.find_items(self.q.get()), self._items, self.err)

    def _items(self, res):
        self.icols, self.irows = res
        _set_cols(self.it, self.icols, {"ItemName": 240})
        self.it.delete(*self.it.get_children())
        for i, r in enumerate(self.irows):
            self.it.insert("", "end", iid=str(i), values=[_show(x) for x in r])
        self.mode.set("item")
        self.mode_changed()

    def item_picked(self):
        sel = self.it.selection()
        if not sel:
            return
        r = dict(zip(self.icols, self.irows[int(sel[0])]))
        try:
            stack = max(1, int(r.get("Count") or 1))
        except (TypeError, ValueError):
            stack = 1
        self.item = (r.get("ItemID"), str(r.get("ItemName") or "").strip(), stack)
        self.item_lbl.config(text=tr("gf_item_sel", self.item[1], self.item[0], stack))
        self.mode.set("item")
        self.mode_changed()

    # ------------------------------------------------------------ dar
    def say(self, text, err=False):
        self.status.config(text=text, fg="#b01818" if err else "#555")

    def err(self, msg):
        self.say(msg, True)

    def give(self):
        if not self.people:
            self.say(tr("gf_find_first"), True)
            return
        uids = [u for u, _i, _c in self.people]
        who = self._who_text()
        if self.mode.get() == "ap":
            try:
                n = int(self.ap.get().strip())
            except ValueError:
                self.say(tr("gf_bad_ap"), True)
                return
            if not n:
                return
            try:
                plan = self.gm.plan_add_points(uids, n)
            except ValueError as e:
                self.err(str(e))
                return
            note = tr("gf_ap_note", n, len(uids)) + "\n" + tr("gf_relog")
            self._run(plan, "%s · %+d AP · %s" % (tr("gf_title"), n, who), note)
            return
        if self.item is None:
            self.say(tr("gf_pick_item"), True)
            return
        try:
            count = max(1, int(self.count.get().strip()))
        except ValueError:
            self.say(tr("gf_bad_count"), True)
            return
        item_id, name, stack = self.item
        what = "%s · %s x%d · %s" % (tr("gf_title"), name, count, who)
        if self.inv.get():
            ch = self.value.get().strip() or self.people[0][2]
            if count > stack:
                self.say(tr("gf_inv_one", stack), True)
                return

            def get():
                rows = self.gm.q("SELECT [CharID], [LoginStatus] FROM %s WHERE [CharName] = ?" % gmdb.T(gmdb.CHARS),
                                 ch)[1] if self.gm.has(gmdb.CHARS, "LoginStatus") else \
                    [(r[0], 0) for r in self.gm.q("SELECT [CharID] FROM %s WHERE [CharName] = ?" % gmdb.T(
                        gmdb.CHARS), ch)[1]]
                if not rows:
                    raise ValueError(tr("gf_nochar", ch))
                cid, online = rows[0]
                plans, _free = self.gm.plan_give_inventory(cid, item_id, count)
                return plans, online

            def done(res):
                plan, online = res
                note = tr("gf_inv_note", ch, len(plan))
                if online:
                    note = tr("gm_give_online") + "\n\n" + note
                self._run(plan, what, note)
            _bg(self.w, get, done, self.err)
            return

        def work():
            return self.gm.plan_give_bank_many(uids, item_id, count), self.gm.online_accounts(uids)

        def done(res):
            (plan, full), online = res
            if not plan:
                self.say(tr("gf_all_full"), True)
                return
            piles = -(-count // stack)
            note = tr("gf_bank_note", name, count, piles, len(uids) - len(full))
            if full:
                note += "\n" + tr("gf_full", len(full))
            if online:
                names = [n for lst in online.values() for n in lst]
                note = tr("bkc_online_many", len(online), ", ".join(names[:8])) + "\n\n" + note
            self._run(plan, what, note)
        _bg(self.w, work, done, self.err)

    def _who_text(self):
        k = self._kind()
        if k in ("all", "online"):
            return tr("gf_k_" + k)
        v = self.fac.get() if k == "faction" else self.value.get().strip()
        return "%s %s" % (tr("gf_k_" + k), v)

    def _run(self, plan, what, note):
        accounts = len(self.people)

        def done(n):
            self.say(tr("gm_done", n))
            undo = getattr(self.gm, "last_undo", None)
            if n and undo:
                add_history(what, accounts, n, undo[0])

        def ok():
            run_gm(self.w, self.gm, plan, what, done, self.err, tr("gf_title"))
        confirm_plan(self.w, tr("gf_title"), plan, ok, note)

    def history(self):
        GiftHistory(self.w, self.gm)

    def schedule(self):
        """Guarda este regalo (a quien y que) para que se de solo, una vez, todos los dias o un dia por semana."""
        k = self._kind()
        v = self._value()
        if k in ("account", "char", "guild") and not v:
            self.say(tr("gf_need_value"), True)
            return
        job = {"kind": k, "value": v, "clean": bool(self.clean.get()), "mode": self.mode.get(), "who": self._who_text()}
        try:
            if job["mode"] == "ap":
                job["amount"] = int(self.ap.get().strip())
            else:
                if self.item is None:
                    self.say(tr("gf_pick_item"), True)
                    return
                job.update(item_id=int(self.item[0]), item_name=self.item[1], count=max(1, int(self.count.get())))
        except (TypeError, ValueError):
            self.say(tr("gf_bad_count"), True)
            return
        ScheduleDialog(self.w, job)


# ------------------------------------------------------------------ historial de regalos (para deshacer uno entero)
def history_path():
    import os
    from .history import base_dir
    return os.path.join(base_dir(), "regalos.jsonl")


def load_history():
    import json
    out = []
    try:
        with open(history_path(), encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def save_history(items):
    import json
    try:
        with open(history_path(), "w", encoding="utf-8") as fh:
            for it in items[-500:]:
                fh.write(json.dumps(it, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass


def add_history(what, accounts, rows, undo_plan):
    import time
    items = load_history()
    items.append({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "what": what, "accounts": accounts, "rows": rows,
                  "undo": [[q, list(a)] for q, a in undo_plan], "undone": ""})
    save_history(items)


class GiftHistory:
    def __init__(self, parent, gm):
        self.gm = gm
        w = self.w = tk.Toplevel(parent)
        w.title(tr("gfh_title"))
        w.geometry("900x420")
        tk.Label(w, text=tr("gfh_hint"), fg="#555", anchor="w", justify="left", wraplength=860).pack(
            fill="x", padx=10, pady=(8, 4))
        fr, self.tv = _tree(w, [(tr("gfh_when"), 140), (tr("gfh_what"), 460), (tr("gfh_accounts"), 80),
                                (tr("gfh_state"), 160)], 12)
        fr.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text="↶ " + tr("gfh_undo"), command=self.undo).pack(side="left")
        self.status = tk.Label(bar, text="", anchor="w", fg="#555")
        self.status.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.load()

    def load(self):
        self.items = load_history()
        self.tv.delete(*self.tv.get_children())
        for i in range(len(self.items) - 1, -1, -1):
            it = self.items[i]
            self.tv.insert("", "end", iid=str(i), values=(it.get("t", ""), it.get("what", ""), it.get("accounts", ""),
                                                         tr("gfh_undone", it["undone"]) if it.get("undone")
                                                         else tr("gfh_done")))

    def undo(self):
        import time
        sel = self.tv.selection()
        if not sel:
            return
        i = int(sel[0])
        it = self.items[i]
        if it.get("undone"):
            self.status.config(text=tr("gfh_already"), fg="#a05a00")
            return
        plan = [(q, list(a)) for q, a in it.get("undo", [])]
        if not plan:
            return
        from tkinter import messagebox
        if not messagebox.askyesno(self.w.title(), tr("gfh_q", it.get("what", ""), len(plan)), parent=self.w):
            return

        def done(n):
            items = load_history()
            for x in items:
                if x.get("t") == it.get("t") and x.get("what") == it.get("what"):
                    x["undone"] = time.strftime("%Y-%m-%d %H:%M")
            save_history(items)
            if self.w.winfo_exists():
                self.load()
        run_gm(self.w, self.gm, plan, tr("bk_undo_what", it.get("what", "")), done,
               lambda m: self.status.config(text=m, fg="#b01818"), self.w.title())


# ------------------------------------------------------------------ regalos programados
DAYS = ("gfs_d0", "gfs_d1", "gfs_d2", "gfs_d3", "gfs_d4", "gfs_d5", "gfs_d6")


def schedules():
    from . import prefs
    return [x for x in prefs.get("gift_schedules", []) or [] if isinstance(x, dict)]


def save_schedules(items):
    from . import prefs
    prefs.put("gift_schedules", items)


def job_what(j):
    what = ("%+d AP" % j.get("amount", 0)) if j.get("mode") == "ap" else "%s x%d" % (j.get("item_name", ""),
                                                                                  j.get("count", 1))
    return "%s · %s" % (what, j.get("who", ""))


def job_text(j):
    if j.get("freq") == "daily":
        when = tr("gfs_daily", j.get("time", ""))
    elif j.get("freq") == "weekly":
        when = tr("gfs_weekly", tr(DAYS[int(j.get("day", 0)) % 7]), j.get("time", ""))
    else:
        when = tr("gfs_once", j.get("date", ""), j.get("time", ""))
    return "%s · %s" % (job_what(j), when)


def due(j, now):
    """True si al regalo programado le toca ahora (y todavia no se dio en ese dia / esa vez)."""
    t = j.get("time", "00:00")
    today = now.strftime("%Y-%m-%d")
    if now.strftime("%H:%M") < t and j.get("freq") != "once":
        return False
    if j.get("freq") == "daily":
        return j.get("last") != today
    if j.get("freq") == "weekly":
        return now.weekday() == int(j.get("day", 0)) and j.get("last") != today
    if j.get("last"):
        return False
    return now.strftime("%Y-%m-%d %H:%M") >= "%s %s" % (j.get("date", "9999-12-31"), t)


def run_job(gm, j):
    """Da el regalo programado (lo llama el programador en segundo plano). Devuelve (cuentas, filas)."""
    people = gm.recipients(j["kind"], j.get("value", ""), bool(j.get("clean", True)))
    uids = [u for u, _i, _c in people]
    if not uids:
        return 0, 0
    if j.get("mode") == "ap":
        plan = gm.plan_add_points(uids, int(j.get("amount", 0)))
    else:
        plan, _full = gm.plan_give_bank_many(uids, int(j["item_id"]), int(j.get("count", 1)))
    if not plan:
        return len(uids), 0
    what = "%s · %s" % (tr("gfs_title"), job_text(j))
    n = gm.run(plan, what)
    undo = getattr(gm, "last_undo", None)
    if n and undo:
        add_history(what, len(uids), n, undo[0])
    return len(uids), n


class ScheduleDialog:
    def __init__(self, parent, job):
        import time
        self.job = job
        w = self.w = tk.Toplevel(parent)
        w.title(tr("gfs_title"))
        w.transient(parent)
        tk.Label(w, text=tr("gfs_what", job_what(job)), anchor="w",
                 justify="left", wraplength=520).grid(row=0, column=0, columnspan=4, sticky="w", padx=10, pady=8)
        self.freq = tk.StringVar(value="weekly")
        for i, (val, key) in enumerate((("once", "gfs_f_once"), ("daily", "gfs_f_daily"),
                                        ("weekly", "gfs_f_weekly"))):
            tk.Radiobutton(w, text=tr(key), variable=self.freq, value=val).grid(row=1, column=i, sticky="w", padx=10)
        tk.Label(w, text=tr("gfs_day")).grid(row=2, column=0, sticky="e", padx=10)
        self.day = ttk.Combobox(w, state="readonly", width=12, values=[tr(d) for d in DAYS])
        self.day.current(5)
        self.day.grid(row=2, column=1, sticky="w")
        tk.Label(w, text=tr("gfs_date")).grid(row=3, column=0, sticky="e", padx=10)
        self.date = tk.StringVar(value=time.strftime("%Y-%m-%d"))
        tk.Entry(w, textvariable=self.date, width=12).grid(row=3, column=1, sticky="w")
        tk.Label(w, text=tr("gfs_time")).grid(row=4, column=0, sticky="e", padx=10)
        self.time = tk.StringVar(value="20:00")
        tk.Entry(w, textvariable=self.time, width=8).grid(row=4, column=1, sticky="w")
        tk.Label(w, text=tr("gfs_note"), fg="#555", justify="left", wraplength=520).grid(
            row=5, column=0, columnspan=4, sticky="w", padx=10, pady=6)
        self.msg = tk.Label(w, text="", fg="#b01818")
        self.msg.grid(row=6, column=0, columnspan=4, sticky="w", padx=10)
        tk.Button(w, text=tr("gfs_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).grid(
            row=7, column=0, sticky="w", padx=10, pady=8)
        tk.Button(w, text=tr("dlg_cancel"), command=w.destroy).grid(row=7, column=3, sticky="e", padx=10)

    def save(self):
        import re
        import time
        t = self.time.get().strip()
        if not re.match(r"^([01]?\d|2[0-3]):[0-5]\d$", t):
            self.msg.config(text=tr("lcl_bad_time"))
            return
        h, m = t.split(":")
        t = "%02d:%02d" % (int(h), int(m))
        d = self.date.get().strip()
        if self.freq.get() == "once" and not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            self.msg.config(text=tr("gfs_bad_date"))
            return
        j = dict(self.job, freq=self.freq.get(), time=t, day=self.day.current(), date=d,
                 id=time.strftime("%Y%m%d%H%M%S"), last="")
        items = schedules()
        items.append(j)
        save_schedules(items)
        self.w.destroy()
        from tkinter import messagebox
        messagebox.showinfo(tr("gfs_title"), tr("gfs_saved", job_text(j)))


class ScheduleList:
    def __init__(self, parent):
        w = self.w = tk.Toplevel(parent)
        w.title(tr("gfs_list"))
        w.geometry("860x360")
        tk.Label(w, text=tr("gfs_list_hint"), fg="#555", anchor="w", justify="left", wraplength=820).pack(
            fill="x", padx=10, pady=(8, 4))
        fr, self.tv = _tree(w, [(tr("gfh_what"), 620), (tr("gfs_last"), 150)], 10)
        fr.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("gfs_del"), command=self.delete).pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.load()

    def load(self):
        self.items = schedules()
        self.tv.delete(*self.tv.get_children())
        for i, j in enumerate(self.items):
            self.tv.insert("", "end", iid=str(i), values=(job_text(j), j.get("last", "") or "-"))

    def delete(self):
        sel = self.tv.selection()
        if not sel:
            return
        gone = {self.items[int(x)].get("id") for x in sel}
        save_schedules([j for j in schedules() if j.get("id") not in gone])
        self.load()
