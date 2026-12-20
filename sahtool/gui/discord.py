# -*- coding: utf-8 -*-
"""Ventana de los avisos a Discord (URL del webhook, que avisar y prueba)."""
import tkinter as tk
from tkinter import messagebox

from ..i18n import tr
from . import prefs


class DiscordDialog:
    def __init__(self, app):
        c = prefs.get("discord", {}) or {}
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("dz_title"))
        w.transient(app.root)
        w.resizable(False, False)  # noqa
        tk.Label(w, text=tr("dz_hint"), justify="left", wraplength=560, fg="#555").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 6))
        tk.Label(w, text=tr("dz_url")).grid(row=1, column=0, sticky="e", padx=(10, 4))
        self.url = tk.StringVar(value=c.get("url", ""))
        tk.Entry(w, textvariable=self.url, width=62, show="•").grid(row=1, column=1, sticky="w", padx=(0, 10))
        tk.Label(w, text=tr("dz_name")).grid(row=2, column=0, sticky="e", padx=(10, 4))
        self.name = tk.StringVar(value=c.get("name", "Shaiya"))
        tk.Entry(w, textvariable=self.name, width=24).grid(row=2, column=1, sticky="w", pady=4)
        self.v = {}
        for r, (k, key) in enumerate((("down", "dz_on_down"), ("patch", "dz_on_patch"), ("events", "dz_on_events")), 3):
            self.v[k] = tk.BooleanVar(value=c.get("on_" + k, True))
            tk.Checkbutton(w, text=tr(key), variable=self.v[k]).grid(row=r, column=1, sticky="w")
        from .. import discordbot
        bc = discordbot.cfg()
        bf = tk.LabelFrame(w, text=tr("bot_frame"), padx=6, pady=4)
        bf.grid(row=6, column=0, columnspan=2, sticky="we", padx=10, pady=(8, 0))
        tk.Label(bf, text=tr("bot_hint"), justify="left", wraplength=560, fg="#555").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.bot_on = tk.BooleanVar(value=bool(bc.get("on")))
        tk.Checkbutton(bf, text=tr("bot_on"), variable=self.bot_on).grid(row=1, column=0, columnspan=2, sticky="w")
        self.bot = {k: tk.StringVar(value=v) for k, v in (
            ("token", discordbot.get_token()), ("channel", str(bc.get("channel", ""))),
            ("admins", ", ".join(str(a) for a in bc.get("admins", []))))}
        for r, (k, key) in enumerate((("token", "bot_token"), ("channel", "bot_channel"), ("admins", "bot_admins")), 2):
            tk.Label(bf, text=tr(key)).grid(row=r, column=0, sticky="e", padx=(0, 4))
            tk.Entry(bf, textvariable=self.bot[k], width=52, show="•" if k == "token" else "").grid(
                row=r, column=1, sticky="w", pady=1)
        self.bot_state = tk.Label(bf, text=tr("bot_running") if discordbot.running() else "", fg="#1a6e1a")
        self.bot_state.grid(row=5, column=1, sticky="w")
        tk.Button(bf, text=tr("bot_test"), command=self.test_bot).grid(row=5, column=0, sticky="w", pady=4)
        bar = tk.Frame(w)
        bar.grid(row=7, column=0, columnspan=2, pady=10)
        tk.Button(bar, text=tr("dz_test"), command=self.test).pack(side="left")
        tk.Button(bar, text=tr("rn_save"), width=10, font=("MS Sans Serif", 9, "bold"), command=self.save).pack(
            side="left", padx=6)
        tk.Button(bar, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="left")

    def data(self):
        d = {"url": self.url.get().strip(), "name": self.name.get().strip() or "Shaiya"}
        d.update({"on_" + k: v.get() for k, v in self.v.items()})
        return d

    def test(self):
        from .. import discord
        d = self.data()
        if not d["url"].startswith("https://"):
            messagebox.showerror(tr("dz_title"), tr("dz_bad_url"), parent=self.w)
            return
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        err = discord.send(tr("dz_msg_test"), d["url"], wait=True)
        self.w.config(cursor="")
        if err:
            messagebox.showerror(tr("dz_title"), tr("dz_test_err", err), parent=self.w)
        else:
            messagebox.showinfo(tr("dz_title"), tr("dz_test_ok"), parent=self.w)

    def bot_data(self):
        import re
        admins = [x for x in re.split(r"[\s,;]+", self.bot["admins"].get().strip()) if x.isdigit()]
        return {"on": bool(self.bot_on.get()), "channel": self.bot["channel"].get().strip(), "admins": admins}

    def test_bot(self):
        from .. import discordbot
        tok, ch = self.bot["token"].get().strip(), self.bot["channel"].get().strip()
        if not tok or not ch.isdigit():
            messagebox.showerror(tr("dz_title"), tr("bot_need"), parent=self.w)
            return
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        try:
            who = discordbot.me(tok)
            discordbot.fetch(tok, ch)
            discordbot.reply(tok, ch, None, tr("bot_hello"))
            messagebox.showinfo(tr("dz_title"), tr("bot_test_ok", who.get("username", "?")), parent=self.w)
        except Exception as e:  # noqa
            messagebox.showerror(tr("dz_title"), tr("bot_test_err", "%s: %s" % (type(e).__name__, e)), parent=self.w)
        finally:
            self.w.config(cursor="")

    def save(self):
        from .. import discordbot
        d = self.data()
        if d["url"] and not d["url"].startswith("https://"):
            messagebox.showerror(tr("dz_title"), tr("dz_bad_url"), parent=self.w)
            return
        b = self.bot_data()
        if b["on"] and (not self.bot["token"].get().strip() or not b["channel"].isdigit()):
            messagebox.showerror(tr("dz_title"), tr("bot_need"), parent=self.w)
            return
        prefs.put("discord", d)
        old = discordbot.cfg()
        if old.get("channel") == b["channel"]:
            b["last_id"] = old.get("last_id")
        discordbot.save_cfg(b)
        discordbot.set_token(self.bot["token"].get().strip())
        discordbot.stop()
        if b["on"]:
            discordbot.start()
        self.w.destroy()
