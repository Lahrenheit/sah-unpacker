# -*- coding: utf-8 -*-
"""Ficha de jugador: todo de una cuenta y sus personajes en una sola ventana, para atender un reclamo
("me desaparecio un item", "no me llego el regalo"): cuenta (Status, AP, faccion, sanciones, misma IP), personajes,
inventario del personaje elegido, deposito de la tienda, regalos (recibidos y en espera), ultimas acciones y chat.
Solo lee; desde aca se abre el Panel de GM para cambiar algo."""
import tkinter as tk
from tkinter import ttk

from ..i18n import tr
from .. import gmdb, sanctions
from .gmpanel import _bg, _tree, _set_cols, _show
from .itemlog import action_name, detail


class PlayerCard:
    def __init__(self, root, db, query=""):
        self.root, self.db = root, db
        self.gm = gmdb.Gm(db)
        w = self.w = tk.Toplevel(root)
        w.help_topic = "db"
        w.title(tr("pc2_title"))
        w.geometry("1180x720")
        top = tk.Frame(w)
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text=tr("pc2_find")).pack(side="left")
        self.q = tk.StringVar(value=query)
        e = tk.Entry(top, textvariable=self.q, width=28)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.find())
        tk.Button(top, text=tr("tl_search_btn"), command=self.find).pack(side="left")
        self.acc_cb = ttk.Combobox(top, state="readonly", width=40)
        self.acc_cb.pack(side="left", padx=10)
        self.acc_cb.bind("<<ComboboxSelected>>", lambda _e: self.load())
        tk.Button(top, text=tr("pc2_gm"), command=self.open_gm).pack(side="right")
        self.head = tk.Label(w, text="", anchor="w", justify="left", font=("Segoe UI", 10, "bold"))
        self.head.pack(fill="x", padx=10)
        self.sub = tk.Label(w, text="", anchor="w", justify="left", fg="#b01818", wraplength=1140)
        self.sub.pack(fill="x", padx=10)
        body = ttk.PanedWindow(w, orient="vertical")
        body.pack(fill="both", expand=True, padx=10, pady=6)
        cf = tk.Frame(body)
        body.add(cf, weight=1)
        fr, self.chs = _tree(cf, [("", 100)], 5)
        fr.pack(fill="both", expand=True)
        self.chs.bind("<<TreeviewSelect>>", lambda _e: self.load_char())
        self.nb = ttk.Notebook(body)
        body.add(self.nb, weight=3)
        self.tabs = {}
        for key in ("pc2_t_inv", "pc2_t_bank", "pc2_t_gifts", "pc2_t_actions", "pc2_t_chat", "pc2_t_sanctions"):
            f = tk.Frame(self.nb)
            self.nb.add(f, text=tr(key))
            fr, tv = _tree(f, [("", 100)], 12)
            fr.pack(fill="both", expand=True)
            self.tabs[key] = tv
        self.status = tk.Label(w, text="", fg="#555", anchor="w")
        self.status.pack(fill="x", padx=10, pady=(0, 8))
        self.accs, self.char_cols, self.char_rows, self.uid = [], [], [], None
        if query:
            self.find()

    def say(self, text, err=False):
        self.status.config(text=text, fg="#b01818" if err else "#555")

    def _fill(self, key, cols, rows, widths=None):
        tv = self.tabs[key]
        _set_cols(tv, cols, widths or {})
        tv.delete(*tv.get_children())
        for i, r in enumerate(rows):
            tv.insert("", "end", iid=str(i), values=[_show(x) for x in r])

    def find(self):
        text = self.q.get().strip()
        if not text:
            return
        self.say(tr("loading"))

        def done(res):
            cols, rows = res
            self.accs = [dict(zip(cols, r)) for r in rows]
            self.acc_cb.config(values=["%s · UserUID %s" % (a.get("UserID", ""), a.get("UserUID")) for a in self.accs])
            if self.accs:
                exact = [i for i, a in enumerate(self.accs) if str(a.get("UserID", "")).strip().lower() == text.lower()]
                self.acc_cb.current(exact[0] if exact else 0)
                self.load(text)
            else:
                self.say(tr("pc2_none"), True)
        _bg(self.w, lambda: self.gm.find_accounts(text), done, lambda m: self.say(m, True))

    def load(self, want_char=None):
        k = self.acc_cb.current()
        if k < 0:
            return
        a = self.accs[k]
        uid = self.uid = int(a["UserUID"])
        gm = self.gm

        def work():
            chars = gm.chars(uid)
            bank = gm.bank(uid)
            fac = gm.faction(uid)
            ip = []
            try:
                ip = sanctions.same_ip(gm, uid)
            except Exception:  # noqa
                pass
            return chars, bank, fac, ip

        def done(res):
            (cc, cr), (bc, br), fac, ip = res
            self.char_cols, self.char_rows = cc, cr
            _set_cols(self.chs, cc, {"CharName": 140, "Job": 120})
            self.chs.delete(*self.chs.get_children())
            pick = None
            for i, r in enumerate(cr):
                vals = [_show(x) for x in r]
                if "Job" in cc:
                    vals[cc.index("Job")] = gmdb.JOBS.get(r[cc.index("Job")], vals[cc.index("Job")])
                if "Family" in cc:
                    vals[cc.index("Family")] = gmdb.FAMILIES.get(r[cc.index("Family")], vals[cc.index("Family")])
                self.chs.insert("", "end", iid=str(i), values=vals)
                if want_char and "CharName" in cc and str(r[cc.index("CharName")]).strip().lower() == \
                        want_char.lower():
                    pick = str(i)
            self._fill("pc2_t_bank", bc, br, {"ItemName": 260})
            status = a.get("Status")
            self.head.config(text=tr("pc2_head", a.get("UserID", ""), uid, a.get("Point", "-"),
                                     {0: "Light", 1: "Fury"}.get(fac, "-"), status, len(cr)))
            notes = []
            act = sanctions.active_for(uid)
            if act:
                notes.append(tr("sn_active", act[-1].get("until") or tr("sn_d_perm"), act[-1].get("reason", "")))
            elif status == gmdb.BAN_STATUS:
                notes.append(tr("pc2_banned_raw"))
            bad = [r[1] for r in ip if r[2] == gmdb.BAN_STATUS]
            if bad:
                notes.append(tr("sn_ip_banned", ", ".join(bad[:6])))
            elif ip:
                notes.append(tr("sn_ip", len(ip), ", ".join(r[1] for r in ip[:8])))
            self.sub.config(text=" · ".join(notes))
            self._sanctions(uid)
            self._gifts(a)
            if cr:
                self.chs.selection_set(pick or "0")
            self.say(tr("pc2_loaded"))
        _bg(self.w, work, done, lambda m: self.say(m, True))

    def _sanctions(self, uid):
        rows = [(e.get("at", ""), e.get("until") or tr("sn_d_perm"), e.get("reason", ""),
                 tr("sn_s_" + e.get("state", "active")), e.get("by", "")) for e in reversed(sanctions.of_account(uid))]
        self._fill("pc2_t_sanctions", [tr("gfh_when"), tr("sn_until"), tr("sn_reason"), tr("gfh_state"), tr("sn_by")],
                   rows, {tr("sn_reason"): 360})

    def _gifts(self, a):
        from . import gifts
        uid = int(a["UserUID"])
        rows = [(e.get("created", ""), "%s · %s" % (gifts.pending_text(e), e.get("what", "")), tr("gwt_waiting"))
                for e in gifts.pending() if int(e.get("uid", -1)) == uid]
        names = {str(a.get("UserID", "")).strip().lower()} | {
            str(r[self.char_cols.index("CharName")]).strip().lower() for r in self.char_rows
            if "CharName" in self.char_cols}
        for h in reversed(gifts.load_history()):
            what = str(h.get("what", ""))
            mine = any(n and n in what.lower() for n in names)
            if mine or int(h.get("accounts", 0) or 0) > 1:
                rows.append((h.get("t", ""), what, tr("gfh_undone", h["undone"]) if h.get("undone") else
                             (tr("pc2_given") if mine else tr("pc2_mass"))))
            if len(rows) > 300:
                break
        self._fill("pc2_t_gifts", [tr("gfh_when"), tr("gfh_what"), tr("gfh_state")], rows, {tr("gfh_what"): 560})

    def load_char(self):
        sel = self.chs.selection()
        if not sel or "CharID" not in self.char_cols:
            return
        r = self.char_rows[int(sel[0])]
        cid = r[self.char_cols.index("CharID")]
        name = str(r[self.char_cols.index("CharName")]).strip() if "CharName" in self.char_cols else ""
        gm = self.gm

        def work():
            inv = gm.inventory(cid)
            acts, chat = ([], []), []
            errs = []
            try:
                acts = gm.char_actions(name)
            except Exception as e:  # noqa
                errs.append(str(e))
            try:
                chat = gm.chat_search(char=name, limit=300)
            except Exception as e:  # noqa
                errs.append(str(e))
            return inv, acts, chat, errs

        def done(res):
            (ic, ir), (vals, ar), chat, errs = res
            self._fill("pc2_t_inv", ic, ir, {"ItemName": 240})
            self._fill("pc2_t_actions", [tr("gfh_when"), tr("ih_action"), tr("ih_map"), tr("tl_col_detail")],
                       [(str(x[0])[:19], "%s · %s" % (x[1], action_name(x[1])), x[2], detail(vals, x[3:]))
                        for x in ar], {tr("tl_col_detail"): 520})
            self._fill("pc2_t_chat", [tr("gfh_when"), tr("dp_owner"), "Tipo", tr("pc2_to"), tr("ih_map"), "Chat"],
                       [(str(x[0])[:19],) + tuple(x[1:]) for x in chat], {"Chat": 480})
            self.say(tr("pc2_char", name) + ((" · " + " · ".join(errs)) if errs else ""), bool(errs))
        _bg(self.w, work, done, lambda m: self.say(m, True))

    def open_gm(self):
        from .gmpanel import GmPanel
        p = GmPanel(self.root, self.db)
        k = self.acc_cb.current()
        if k >= 0:
            p.q.set(str(self.accs[k].get("UserID", "")))
            p.find()
