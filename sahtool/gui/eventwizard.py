# -*- coding: utf-8 -*-
"""Evento armado en un paso: x experiencia / x drops / x oro durante N horas + regalo a los conectados al empezar
(+ aviso en Discord, que ya hacen los eventos de drops / experiencia / oro). Se guarda como un solo evento con sus
partes (un evento de drops / experiencia programado y un regalo programado de una vez), que se pueden cancelar
juntas o repetir la semana siguiente."""
import datetime
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import rateevent
from . import gifts


def groups():
    from . import prefs
    return [x for x in prefs.get("event_groups", []) or [] if isinstance(x, dict)]


def save_groups(lst):
    from . import prefs
    prefs.put("event_groups", lst)


def create(name, start, hours, drops, exp, money, lv_min=None, lv_max=None, gift=None):
    """start = datetime. gift = None o {"mode": "ap", "amount": n} / {"mode": "item", "item_id", "item_name",
    "count"}. Devuelve el grupo."""
    end = start + datetime.timedelta(hours=hours)
    s, e = start.strftime("%Y-%m-%d %H:%M"), end.strftime("%Y-%m-%d %H:%M")
    rate_id = None
    if drops != 1 or exp != 1 or money != 1:
        rate_id = rateevent.add_scheduled(name, s, e, (drops, exp, money, lv_min, lv_max))
    gift_id = None
    if gift:
        job = dict(gift, kind="online", value="", clean=True, who=tr("gf_k_online"), freq="once",
                   date=start.strftime("%Y-%m-%d"), time=start.strftime("%H:%M"), day=start.weekday(), last="",
                   id="ev" + time.strftime("%Y%m%d%H%M%S"))
        items = gifts.schedules()
        items.append(job)
        gifts.save_schedules(items)
        gift_id = job["id"]
    g = {"id": time.strftime("%Y%m%d%H%M%S"), "name": name, "start": s, "end": e, "hours": hours,
         "params": [drops, exp, money, lv_min, lv_max], "gift": gift, "rate_id": rate_id, "gift_id": gift_id}
    lst = groups()
    lst.append(g)
    save_groups(lst)
    return g


def cancel(g):
    """Saca las partes que todavia no pasaron (un evento que ya empezo se termina desde Eventos de drops)."""
    if g.get("rate_id"):
        ev = [x for x in rateevent.scheduled() if x.get("id") == g["rate_id"]]
        if ev and ev[0].get("state") == "pending":
            rateevent.remove_scheduled(g["rate_id"])
    if g.get("gift_id"):
        gifts.save_schedules([x for x in gifts.schedules() if x.get("id") != g["gift_id"]])
    save_groups([x for x in groups() if x.get("id") != g.get("id")])


def state(g):
    ev = [x for x in rateevent.scheduled() if x.get("id") == g.get("rate_id")] if g.get("rate_id") else []
    if ev:
        return ev[0].get("state", "pending")
    now = time.strftime("%Y-%m-%d %H:%M")
    return "pending" if g.get("start", "") > now else ("running" if g.get("end", "") > now else "done")


def repeat(g, days=7):
    start = datetime.datetime.strptime(g["start"], "%Y-%m-%d %H:%M") + datetime.timedelta(days=days)
    d, e, m, a, b = g["params"]
    return create(g["name"], start, g.get("hours", 1), d, e, m, a, b, g.get("gift"))


def describe(g):
    d, e, m, a, b = g["params"]
    txt = rateevent.describe(d, e, m, a, b)
    gf = g.get("gift")
    if gf:
        txt += " · " + tr("ew_gift_txt", ("%+d AP" % gf.get("amount", 0)) if gf.get("mode") == "ap" else
                          "%s x%d" % (gf.get("item_name", gf.get("item_id")), gf.get("count", 1)))
    return txt


class EventWizard:
    def __init__(self, app):
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("ew_title"))
        w.geometry("640x520")
        tk.Label(w, text=tr("ew_hint"), fg="#555", anchor="w", justify="left", wraplength=600).pack(
            fill="x", padx=10, pady=(8, 4))
        f = tk.Frame(w)
        f.pack(fill="x", padx=10)
        nxt = datetime.date.today() + datetime.timedelta(days=(5 - datetime.date.today().weekday()) % 7)
        self.v = {k: tk.StringVar(value=d) for k, d in (
            ("name", tr("ew_default_name")), ("date", nxt.isoformat()), ("time", "20:00"), ("hours", "48"),
            ("exp", "2"), ("drops", "2"), ("money", "1"), ("lv_min", ""), ("lv_max", ""), ("ap", "100"),
            ("item", ""), ("count", "1"))}
        rows = (("name", "ew_name", 30), ("date", "ew_date", 12), ("time", "ew_time", 8), ("hours", "ew_hours", 6),
                ("exp", "ew_exp", 6), ("drops", "ew_drops", 6), ("money", "ew_money", 6))
        for i, (k, key, wd) in enumerate(rows):
            tk.Label(f, text=tr(key)).grid(row=i, column=0, sticky="w", pady=1)
            tk.Entry(f, textvariable=self.v[k], width=wd).grid(row=i, column=1, sticky="w")
        tk.Label(f, text=tr("ew_levels")).grid(row=len(rows), column=0, sticky="w")
        lv = tk.Frame(f)
        lv.grid(row=len(rows), column=1, sticky="w")
        tk.Entry(lv, textvariable=self.v["lv_min"], width=5).pack(side="left")
        tk.Label(lv, text="–").pack(side="left")
        tk.Entry(lv, textvariable=self.v["lv_max"], width=5).pack(side="left")
        g = tk.LabelFrame(w, text=tr("ew_gift"), padx=6, pady=4)
        g.pack(fill="x", padx=10, pady=6)
        self.gift = tk.StringVar(value="none")
        tk.Radiobutton(g, text=tr("ew_g_none"), variable=self.gift, value="none").grid(row=0, column=0, sticky="w")
        tk.Radiobutton(g, text=tr("ew_g_ap"), variable=self.gift, value="ap").grid(row=1, column=0, sticky="w")
        tk.Entry(g, textvariable=self.v["ap"], width=8).grid(row=1, column=1, sticky="w")
        tk.Radiobutton(g, text=tr("ew_g_item"), variable=self.gift, value="item").grid(row=2, column=0, sticky="w")
        it = tk.Frame(g)
        it.grid(row=2, column=1, sticky="w")
        tk.Entry(it, textvariable=self.v["item"], width=10).pack(side="left")
        tk.Label(it, text=tr("gm_count")).pack(side="left", padx=(8, 2))
        tk.Entry(it, textvariable=self.v["count"], width=5).pack(side="left")
        tk.Label(g, text=tr("ew_gift_note"), fg="#555", justify="left", wraplength=580).grid(
            row=3, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.msg = tk.Label(w, text="", fg="#b01818", anchor="w", justify="left", wraplength=600)
        self.msg.pack(fill="x", padx=10)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("ew_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="left")
        tk.Button(bar, text=tr("ew_list") + "...", command=lambda: EventGroups(self.w)).pack(side="left", padx=6)
        tk.Button(bar, text=tr("dlg_cancel"), command=w.destroy).pack(side="right")

    def values(self):
        v = {k: x.get().strip() for k, x in self.v.items()}
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v["date"]) or not re.match(r"^([01]?\d|2[0-3]):[0-5]\d$", v["time"]):
            raise ValueError(tr("gfs_bad_date"))
        start = datetime.datetime.strptime("%s %s" % (v["date"], v["time"]), "%Y-%m-%d %H:%M")
        hours = float(v["hours"].replace(",", "."))
        mult = [float(v[k].replace(",", ".")) for k in ("drops", "exp", "money")]
        if hours <= 0 or any(m <= 0 or m > 50 for m in mult):
            raise ValueError(tr("ew_bad"))
        lv_min = int(v["lv_min"]) if v["lv_min"] else None
        lv_max = int(v["lv_max"]) if v["lv_max"] else None
        gift = None
        if self.gift.get() == "ap":
            gift = {"mode": "ap", "amount": int(v["ap"])}
        elif self.gift.get() == "item":
            gift = {"mode": "item", "item_id": int(v["item"]), "item_name": v["item"],
                    "count": max(1, int(v["count"] or 1))}
        if gift is None and mult == [1.0, 1.0, 1.0]:
            raise ValueError(tr("ew_empty"))
        return v["name"] or tr("ew_default_name"), start, hours, mult, lv_min, lv_max, gift

    def save(self):
        try:
            name, start, hours, (d, e, m), a, b, gift = self.values()
        except ValueError as ex:
            self.msg.config(text=str(ex) if str(ex) else tr("ew_bad"))
            return
        if start < datetime.datetime.now() - datetime.timedelta(minutes=1):
            self.msg.config(text=tr("ew_past"))
            return
        g = create(name, start, hours, d, e, m, a, b, gift)
        messagebox.showinfo(self.w.title(), tr("ew_saved", g["name"], g["start"], g["end"], describe(g)),
                            parent=self.w)
        self.w.destroy()


class EventGroups:
    def __init__(self, parent):
        w = self.w = tk.Toplevel(parent)
        w.title(tr("ew_list"))
        w.geometry("940x380")
        cols = ("name", "start", "end", "what", "state")
        self.tv = ttk.Treeview(w, columns=cols, show="headings", height=12)
        for c, txt, wd in (("name", tr("ew_name"), 180), ("start", tr("ew_start"), 120), ("end", tr("ew_end"), 120),
                           ("what", tr("gfh_what"), 380), ("state", tr("gfh_state"), 100)):
            self.tv.heading(c, text=txt, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "what")
        self.tv.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("ew_cancel"), command=self.cancel).pack(side="left")
        tk.Button(bar, text=tr("ew_repeat"), command=self.repeat).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.load()

    def load(self):
        self.items = list(reversed(groups()))
        self.tv.delete(*self.tv.get_children())
        for i, g in enumerate(self.items):
            self.tv.insert("", "end", iid=str(i), values=(g.get("name", ""), g.get("start", ""), g.get("end", ""),
                                                          describe(g), tr("ew_s_" + state(g))))

    def _sel(self):
        sel = self.tv.selection()
        return self.items[int(sel[0])] if sel else None

    def cancel(self):
        g = self._sel()
        if g is None or not messagebox.askyesno(self.w.title(), tr("ew_cancel_q", g["name"]), parent=self.w):
            return
        cancel(g)
        self.load()

    def repeat(self):
        g = self._sel()
        if g is None:
            return
        n = repeat(g)
        messagebox.showinfo(self.w.title(), tr("ew_saved", n["name"], n["start"], n["end"], describe(n)),
                            parent=self.w)
        self.load()
