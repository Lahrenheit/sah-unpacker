# -*- coding: utf-8 -*-
"""Ventanas de sanciones: banear con motivo y duracion (se levanta solo al vencer) e historial de sanciones."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import sanctions
from .gmpanel import _bg


class SanctionDialog:
    def __init__(self, panel, uid, account, chars=""):
        self.panel, self.uid, self.account, self.chars = panel, uid, account, chars
        self.gm = panel.gm
        w = self.w = tk.Toplevel(panel.w)
        w.title(tr("sn_ban_title", account))
        w.transient(panel.w)
        w.geometry("620x470")
        tk.Label(w, text=tr("sn_ban_hint"), fg="#555", anchor="w", justify="left", wraplength=590).pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.Frame(w)
        f.pack(fill="x", padx=10)
        tk.Label(f, text=tr("sn_duration")).grid(row=0, column=0, sticky="w")
        self.dur = ttk.Combobox(f, state="readonly", width=20, values=[tr(k) for k, _d in sanctions.DURATIONS])
        self.dur.current(3)
        self.dur.grid(row=0, column=1, sticky="w", pady=2)
        tk.Label(f, text=tr("sn_reason")).grid(row=1, column=0, sticky="nw")
        self.reason = tk.Text(f, width=56, height=3, font=("Segoe UI", 9))
        self.reason.grid(row=1, column=1, sticky="w", pady=2)
        tk.Label(w, text=tr("sn_prev"), font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", padx=10,
                                                                                      pady=(8, 0))
        self.prev = tk.Text(w, height=7, wrap="word", font=("Segoe UI", 9), fg="#333")
        self.prev.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sn_do_ban"), font=("MS Sans Serif", 9, "bold"), command=self.do_ban).pack(side="left")
        self.msg = tk.Label(bar, text="", fg="#b01818")
        self.msg.pack(side="left", padx=8)
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")
        self.show_prev()

    def show_prev(self):
        lines = []
        for e in sanctions.of_account(self.uid)[-6:]:
            lines.append(tr("sn_line", e.get("at", ""), e.get("until") or tr("sn_d_perm"), e.get("reason", ""),
                            tr("sn_s_" + e.get("state", "active"))))
        self.prev.insert("end", "\n".join(lines) if lines else tr("sn_none") + "\n")

        def got(rows):
            if not rows:
                return
            bad = [r for r in rows if r[2] == sanctions.gmdb.BAN_STATUS]
            self.prev.insert("end", "\n" + tr("sn_ip", len(rows), ", ".join(r[1] for r in rows[:10])) +
                             ("\n" + tr("sn_ip_banned", ", ".join(r[1] for r in bad[:10])) if bad else ""))
        _bg(self.w, lambda: sanctions.same_ip(self.gm, self.uid), got, lambda m: None)

    def do_ban(self):
        reason = self.reason.get("1.0", "end").strip()
        if not reason:
            self.msg.config(text=tr("sn_need_reason"))
            return
        days = sanctions.DURATIONS[self.dur.current()][1]
        until = sanctions.until_of(days) or tr("sn_d_perm")
        if not messagebox.askyesno(self.w.title(), tr("sn_ban_q", self.account, until, reason), parent=self.w):
            return

        def done(_e):
            self.w.destroy()
            self.panel.say(tr("sn_banned", self.account, until))
            self.panel.find()
        _bg(self.w, lambda: sanctions.ban(self.gm, self.uid, self.account, reason, days, self.chars), done,
            lambda m: self.msg.config(text=m))


class SanctionHistory:
    def __init__(self, parent, gm):
        self.gm = gm
        w = self.w = tk.Toplevel(parent)
        w.title(tr("sn_title"))
        w.geometry("1020x460")
        tk.Label(w, text=tr("sn_hist_hint"), fg="#555", anchor="w", justify="left", wraplength=980).pack(
            fill="x", padx=10, pady=(8, 4))
        top = tk.Frame(w)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=tr("tl_search_btn")).pack(side="left")
        self.q = tk.StringVar()
        self.q.trace_add("write", lambda *_: self.fill())
        tk.Entry(top, textvariable=self.q, width=24).pack(side="left", padx=4)
        self.only = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=tr("sn_only_active"), variable=self.only, command=self.fill).pack(side="left", padx=8)
        cols = ("acc", "chars", "at", "until", "reason", "state", "by")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=14)
        for c, txt, wd in (("acc", tr("gm_accounts"), 110), ("chars", tr("gm_chars"), 140), ("at", tr("gfh_when"), 120),
                           ("until", tr("sn_until"), 120), ("reason", tr("sn_reason"), 300),
                           ("state", tr("gfh_state"), 100), ("by", tr("sn_by"), 80)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "reason")
        self.tv.tag_configure("act", foreground="#b01818")
        self.tv.pack(fill="both", expand=True, padx=10, pady=4)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sn_lift"), command=self.lift).pack(side="left")
        tk.Button(bar, text=tr("sn_unnoted") + "...", command=lambda: Unnoted(self.w, self.gm, self.fill)).pack(
            side="left", padx=6)
        self.info = tk.Label(bar, text="", fg="#555")
        self.info.pack(side="left", padx=10)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.fill()

    def fill(self):
        q = self.q.get().strip().lower()
        self.items = list(reversed(sanctions.entries()))
        self.tv.delete(*self.tv.get_children())
        n = 0
        for i, e in enumerate(self.items):
            if self.only.get() and e.get("state") != "active":
                continue
            vals = (e.get("account", ""), e.get("chars", ""), e.get("at", ""), e.get("until") or tr("sn_d_perm"),
                    e.get("reason", ""), tr("sn_s_" + e.get("state", "active")), e.get("by", ""))
            if q and q not in " ".join(str(v) for v in vals).lower():
                continue
            self.tv.insert("", "end", iid=str(i), values=vals, tags=("act",) if e.get("state") == "active" else ())
            n += 1
        self.info.config(text=tr("sn_count", n))

    def lift(self):
        sel = self.tv.selection()
        if not sel:
            return
        e = self.items[int(sel[0])]
        if e.get("state") != "active":
            return
        if not messagebox.askyesno(self.w.title(), tr("sn_lift_q", e.get("account", "")), parent=self.w):
            return
        _bg(self.w, lambda: sanctions.lift(self.gm, e["id"]), lambda _r: self.fill(),
            lambda m: self.info.config(text=m, fg="#b01818"))


class Unnoted:
    """Cuentas baneadas (Status = -5) sin anotacion: ponerles motivo y fecha de fin."""

    def __init__(self, parent, gm, then=None):
        self.gm, self.then = gm, then
        w = self.w = tk.Toplevel(parent)
        w.title(tr("sn_unnoted"))
        w.geometry("640x460")
        tk.Label(w, text=tr("sn_unnoted_hint"), fg="#555", anchor="w", justify="left", wraplength=600).pack(
            fill="x", padx=10, pady=(8, 4))
        self.lb = tk.Listbox(w, selectmode="extended", height=12)
        self.lb.pack(fill="both", expand=True, padx=10)
        f = tk.Frame(w)
        f.pack(fill="x", padx=10, pady=4)
        tk.Label(f, text=tr("sn_duration")).grid(row=0, column=0, sticky="w")
        self.dur = ttk.Combobox(f, state="readonly", width=20, values=[tr(k) for k, _d in sanctions.DURATIONS])
        self.dur.current(len(sanctions.DURATIONS) - 1)
        self.dur.grid(row=0, column=1, sticky="w")
        tk.Label(f, text=tr("sn_reason")).grid(row=1, column=0, sticky="w")
        self.reason = tk.StringVar()
        tk.Entry(f, textvariable=self.reason, width=56).grid(row=1, column=1, sticky="w")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sn_note_btn"), command=self.note).pack(side="left")
        self.info = tk.Label(bar, text=tr("loading"), fg="#555")
        self.info.pack(side="left", padx=8)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.rows = []
        _bg(w, lambda: sanctions.unnoted(gm), self.loaded, lambda m: self.info.config(text=m, fg="#b01818"))

    def loaded(self, rows):
        self.rows = rows
        self.lb.delete(0, "end")
        for u, n in rows:
            self.lb.insert("end", "%s  (UserUID %d)" % (n, u))
        self.info.config(text=tr("sn_unnoted_n", len(rows)))

    def note(self):
        sel = [self.rows[i] for i in self.lb.curselection()]
        reason = self.reason.get().strip()
        if not sel or not reason:
            self.info.config(text=tr("sn_need_reason"), fg="#b01818")
            return
        days = sanctions.DURATIONS[self.dur.current()][1]
        for u, n in sel:
            sanctions.annotate(u, n, reason, days)
        self.info.config(text=tr("sn_noted", len(sel)), fg="#1a6e1a")
        _bg(self.w, lambda: sanctions.unnoted(self.gm), self.loaded, lambda m: None)
        if self.then:
            self.then()
