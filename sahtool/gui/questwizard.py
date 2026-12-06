# -*- coding: utf-8 -*-
"""Disenador de misiones paso a paso (editor de NpcQuest.SData, menu Mas): NPC de inicio y de fin, que hay que
matar / juntar / entregar, recompensa sugerida segun el nivel, y la mision se agrega al archivo abierto y, si
se quiere, tambien al otro NpcQuest (el del servidor si este es el del cliente, o al reves) con el mismo Id."""
import tkinter as tk
from tkinter import ttk, messagebox

from .. import questdesign as qd
from ..i18n import tr
from ..sdata.schema import show
from ..sdata.views import FACTIONS, MODES


class Picker(ttk.Combobox):
    """Combobox que filtra la lista mientras se escribe. value() = clave del elegido (o None)."""

    def __init__(self, parent, items, width=46):
        """items = [(clave, texto)]"""
        self.all = items
        self.by_text = {txt: k for k, txt in items}
        super().__init__(parent, width=width, values=[txt for _k, txt in items[:400]])
        self.bind("<KeyRelease>", self._filter)

    def _filter(self, e):
        if e.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        q = self.get().strip().lower()
        vals = [txt for _k, txt in self.all if q in txt.lower()] if q else [txt for _k, txt in self.all]
        self.config(values=vals[:400])

    def value(self):
        txt = self.get().strip()
        if txt in self.by_text:
            return self.by_text[txt]
        q = txt.lower()
        hits = [k for k, t in self.all if t.lower().startswith(q)] if q else []
        return hits[0] if len(hits) == 1 else None

    def set_key(self, key):
        for k, txt in self.all:
            if k == key:
                self.set(txt)
                return


class QuestWizard:
    def __init__(self, ed):
        self.ed = ed
        if qd.quests_table(ed.doc) is None:
            messagebox.showinfo(tr("qd_title"), tr("qd_no_quests"), parent=ed.w)
            return
        from .merchantdlg import item_info
        items = item_info(ed.sah)
        self.item_list = [((t, i), "%d · %s (Nv %s)" % (t * 1000 + i, nm, lv))
                          for (t, i), (nm, lv, _b, _s, _c) in sorted(items.items())
                          if nm.strip() and not nm.startswith("?")]
        self.mob_list = self._mobs()
        npcs = qd.npc_list(ed.doc)
        self.npc_items = [((nt, ni), "%s · %s (%d/%d)" % (title, nm or "?", nt, ni)) for title, nt, ni, nm in npcs]
        w = self.w = tk.Toplevel(ed.w)
        w.title(tr("qd_title"))
        w.transient(ed.w)
        w.geometry("980x820")
        body = tk.Frame(w)
        body.pack(fill="both", expand=True, padx=10, pady=8)
        r = 0

        def lab(text, row, col=0):
            tk.Label(body, text=text, anchor="e").grid(row=row, column=col, sticky="e", padx=(0, 6), pady=2)

        self.name = tk.StringVar()
        lab(tr("qd_name"), r)
        tk.Entry(body, textvariable=self.name, width=50).grid(row=r, column=1, columnspan=3, sticky="w")
        r += 1
        lab(tr("qd_levels"), r)
        lv = tk.Frame(body)
        lv.grid(row=r, column=1, columnspan=3, sticky="w")
        self.min_lv, self.max_lv = tk.StringVar(value="1"), tk.StringVar(value="")
        tk.Entry(lv, textvariable=self.min_lv, width=5).pack(side="left")
        tk.Label(lv, text="–").pack(side="left")
        tk.Entry(lv, textvariable=self.max_lv, width=5).pack(side="left")
        tk.Label(lv, text="   " + tr("qd_faction")).pack(side="left")
        self.faction = ttk.Combobox(lv, state="readonly", width=14, values=["%d · %s" % x for x in enumerate(FACTIONS)])
        self.faction.set("6 · %s" % FACTIONS[6])
        self.faction.pack(side="left", padx=4)
        tk.Label(lv, text="  " + tr("qd_mode")).pack(side="left")
        self.mode = ttk.Combobox(lv, state="readonly", width=10, values=["%d · %s" % (i, tr(m)) for i, m in enumerate(MODES)])
        self.mode.set("0 · %s" % tr(MODES[0]))
        self.mode.pack(side="left", padx=4)
        r += 1
        lab(tr("qd_start"), r)
        self.start = Picker(body, self.npc_items)
        self.start.grid(row=r, column=1, columnspan=3, sticky="w")
        r += 1
        lab(tr("qd_end"), r)
        self.end = Picker(body, self.npc_items)
        self.end.grid(row=r, column=1, columnspan=3, sticky="w")
        tk.Label(body, text=tr("qd_npc_hint"), fg="#777", font=("Segoe UI", 8)).grid(row=r + 1, column=1, columnspan=3,
                                                                                    sticky="w")
        r += 2
        lab(tr("qd_kind"), r)
        kf = tk.Frame(body)
        kf.grid(row=r, column=1, columnspan=3, sticky="w")
        self.kind = tk.StringVar(value="kill")
        for k in qd.KINDS:
            tk.Radiobutton(kf, text=tr("qd_k_" + k), variable=self.kind, value=k, command=self.kind_changed).pack(
                side="left", padx=(0, 10))
        r += 1
        self.obj = tk.LabelFrame(body, text=tr("qd_objective"))
        self.obj.grid(row=r, column=0, columnspan=4, sticky="we", pady=6)
        self.mobs = []
        for j in range(2):
            f = tk.Frame(self.obj)
            tk.Label(f, text=tr("qd_mob", j + 1), width=12, anchor="e").pack(side="left")
            p = Picker(f, self.mob_list)
            p.pack(side="left", padx=4)
            c = tk.StringVar(value="")
            tk.Label(f, text="×").pack(side="left")
            tk.Entry(f, textvariable=c, width=6).pack(side="left")
            self.mobs.append((f, p, c))
        self.items = []
        for j in range(3):
            f = tk.Frame(self.obj)
            tk.Label(f, text=tr("qd_item", j + 1), width=12, anchor="e").pack(side="left")
            p = Picker(f, self.item_list)
            p.pack(side="left", padx=4)
            c = tk.StringVar(value="")
            tk.Label(f, text="×").pack(side="left")
            tk.Entry(f, textvariable=c, width=6).pack(side="left")
            self.items.append((f, p, c))
        self.talk_lbl = tk.Label(self.obj, text=tr("qd_talk_hint"), fg="#555")
        r += 1
        rw = tk.LabelFrame(body, text=tr("qd_reward"))
        rw.grid(row=r, column=0, columnspan=4, sticky="we", pady=6)
        top = tk.Frame(rw)
        top.pack(fill="x")
        self.exp, self.money = tk.StringVar(value="0"), tk.StringVar(value="0")
        tk.Label(top, text=tr("we_exp")).pack(side="left", padx=(4, 2))
        tk.Entry(top, textvariable=self.exp, width=10).pack(side="left")
        tk.Label(top, text=tr("we_gold")).pack(side="left", padx=(10, 2))
        tk.Entry(top, textvariable=self.money, width=12).pack(side="left")
        tk.Button(top, text=tr("qd_suggest"), command=self.suggest).pack(side="left", padx=10)
        self.sugg = tk.Label(rw, text="", fg="#555", anchor="w")
        self.sugg.pack(fill="x", padx=4)
        self.rewards = []
        for j in range(3):
            f = tk.Frame(rw)
            f.pack(fill="x")
            tk.Label(f, text=tr("qd_item", j + 1), width=12, anchor="e").pack(side="left")
            p = Picker(f, self.item_list)
            p.pack(side="left", padx=4)
            c = tk.StringVar(value="")
            tk.Label(f, text="×").pack(side="left")
            tk.Entry(f, textvariable=c, width=6).pack(side="left")
            self.rewards.append((p, c))
        r += 1
        tx = tk.LabelFrame(body, text=tr("qd_texts"))
        tx.grid(row=r, column=0, columnspan=4, sticky="we", pady=6)
        self.texts = {}
        for key, lab_key, h in (("summary", "qd_t_summary", 2), ("initial", "qd_t_initial", 3),
                                ("reminder", "qd_t_reminder", 2), ("completion", "qd_t_completion", 2)):
            tk.Label(tx, text=tr(lab_key), anchor="w").pack(fill="x", padx=4)
            t = tk.Text(tx, height=h, wrap="word", font=("Segoe UI", 9))
            t.pack(fill="x", padx=4, pady=(0, 3))
            self.texts[key] = t
        r += 1
        lab(tr("qd_prev"), r)
        self.prev = tk.StringVar()
        tk.Entry(body, textvariable=self.prev, width=8).grid(row=r, column=1, sticky="w")
        body.columnconfigure(3, weight=1)
        bot = tk.Frame(w)
        bot.pack(fill="x", padx=10, pady=8)
        other = self._other_label()
        self.both = tk.BooleanVar(value=bool(other))
        tk.Checkbutton(bot, text=tr("qd_both", other or "-"), variable=self.both,
                       state="normal" if other else "disabled").pack(side="left")
        tk.Button(bot, text=tr("qd_create"), font=("MS Sans Serif", 9, "bold"), command=self.create).pack(side="right")
        tk.Button(bot, text=tr("dlg_cancel"), command=w.destroy).pack(side="right", padx=6)
        self.kind_changed()

    # --- datos
    def _mobs(self):
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        from .tools import _entry_of
        s = self.ed.sah
        if s is None:
            return []
        e = _entry_of(s, "Monster\\Monster.SData")
        if e is None:
            return []
        try:
            d = SDataDoc("Monster.SData", read_entry(s, e, 1 << 30))
        except Exception:  # noqa
            return []
        return [(n, "%d · %s (Nv %s)" % (n, show(r.get("MobName")).strip(), r.get("Level", "?")))
                for n, (_m, r) in enumerate(d.tables[0].rows)
                if show(r.get("MobName")).strip() and not show(r.get("MobName")).startswith("?")]

    def _other_label(self):
        """El otro NpcQuest: el del cliente si este es el del servidor, o al reves."""
        if (self.ed.origin or "") == "server":
            from . import sdata_editor
            app = sdata_editor.APP
            if app is not None and app.st.get("s") is not None:
                from .tools import _entry_of
                if _entry_of(app.st["s"], "Npc\\NpcQuest.SData") is not None:
                    return tr("qd_other_client")
            return None
        from .tools import _server_file
        return tr("qd_other_server") if _server_file("NpcQuest.SData") else None

    def kind_changed(self):
        k = self.kind.get()
        for f, _p, _c in self.mobs + self.items:
            f.pack_forget()
        self.talk_lbl.pack_forget()
        if k == "kill":
            for f, _p, _c in self.mobs:
                f.pack(fill="x", pady=1)
        elif k in ("collect", "deliver"):
            for f, _p, _c in self.items:
                f.pack(fill="x", pady=1)
        else:
            self.talk_lbl.pack(anchor="w", padx=6, pady=4)

    @staticmethod
    def _int(v, d=0):
        try:
            return int(str(v.get() if hasattr(v, "get") else v).strip() or d)
        except ValueError:
            raise ValueError(tr("qd_bad_num", v.get() if hasattr(v, "get") else v))

    def spec(self):
        k = self.kind.get()
        mobs, items, rewards = [], [], []
        for _f, p, c in self.mobs:
            if p.get().strip():
                m = p.value()
                if m is None:
                    raise ValueError(tr("qd_bad_pick", p.get()))
                mobs.append((m, self._int(c, 1)))
        for _f, p, c in self.items:
            if p.get().strip():
                it = p.value()
                if it is None:
                    raise ValueError(tr("qd_bad_pick", p.get()))
                items.append((it[0], it[1], self._int(c, 1)))
        for p, c in self.rewards:
            if p.get().strip():
                it = p.value()
                if it is None:
                    raise ValueError(tr("qd_bad_pick", p.get()))
                rewards.append((it[0], it[1], self._int(c, 1)))
        st, en = self.start.value(), self.end.value() or self.start.value()
        if st is None:
            raise ValueError(tr("qd_w_pick_npc"))
        return dict(name=self.name.get().strip(), min_lv=self._int(self.min_lv, 1), max_lv=self._int(self.max_lv, 0),
                    faction=int(self.faction.get().split()[0]), mode=int(self.mode.get().split()[0]),
                    start=st, end=en, kind=k, mobs=mobs if k == "kill" else [],
                    items=items if k in ("collect", "deliver") else [], exp=self._int(self.exp),
                    money=self._int(self.money), rewards=rewards, prev=self._int(self.prev, 0),
                    **{key: t.get("1.0", "end").strip() for key, t in self.texts.items()})

    def suggest(self):
        try:
            s = self.spec() if self.start.value() else None
        except ValueError:
            s = None
        k = self.kind.get()
        lvl = self._int(self.min_lv, 1)
        effort = None
        if s:
            effort = sum(c for _m, c in s["mobs"]) if k == "kill" else sum(x[2] for x in s["items"]) or None
        exp, money = qd.suggest(self.ed.doc, lvl, k, effort, int(self.mode.get().split()[0]))
        if not exp and not money:
            exp, money = qd.suggest(self.ed.doc, lvl, k, effort)
        self.exp.set(str(exp))
        self.money.set(str(money))
        self.sugg.config(text=tr("qd_sugg_info", lvl))

    # --- crear
    def create(self):
        try:
            spec = self.spec()
        except ValueError as e:
            messagebox.showerror(tr("qd_title"), str(e), parent=self.w)
            return
        warns = qd.check(spec, self.ed.doc)
        if warns:
            text = "\n".join("• " + tr(k, *a) for k, *a in warns)
            if not messagebox.askyesno(tr("qd_title"), tr("qd_warn_q", text), parent=self.w):
                return
        other = None
        if self.both.get():
            try:
                other = self._load_other()
            except Exception as e:  # noqa
                messagebox.showerror(tr("qd_title"), str(e), parent=self.w)
                return
        qid = qd.next_id(self.ed.doc, other[1] if other else None)
        ed = self.ed
        snap = ed.snapshot()
        try:
            row = qd.build(ed.doc, spec, qid)
        except Exception as e:  # noqa
            ed._apply(snap)
            ed.fill_all()
            messagebox.showerror(tr("qd_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        ed.push_doc(snap)
        ed.modified.add(id(row))
        ed.changed_ever.add(id(row))
        ed.fill_all()
        msg = tr("qd_done", qid, spec["name"])
        if other is not None:
            save, doc, label = other
            try:
                qd.build(doc, qd.copy_spec(spec), qid)
                data = doc.to_bytes()
            except Exception as e:  # noqa
                msg += "\n" + tr("qd_other_err", label, e)
            else:
                def later(row=row, data=data, save=save, label=label):
                    """Se guarda junto con este archivo, y solo si la mision sigue en el (no se deshizo)."""
                    qt = qd.quests_table(ed.doc)
                    if qt is None or not any(r is row for _m, r in qt.rows):
                        return
                    try:
                        save(data)
                    except Exception as e:  # noqa
                        messagebox.showerror(tr("qd_title"), tr("qd_other_err", label, e), parent=ed.w)
                if not hasattr(ed, "pending_saves"):
                    ed.pending_saves = []
                ed.pending_saves.append(later)
                msg += "\n" + tr("qd_other_later", label)
        self.w.destroy()
        for i, tab in enumerate(ed.tabs):
            t = ed.doc.tables[tab[0]]
            if t.title == "Quests":
                ed.nb.select(i)
                for n, (_m, r) in enumerate(t.rows):
                    if r is row:
                        ed.select_later(i, n)
                break
        messagebox.showinfo(tr("qd_title"), msg, parent=ed.w)

    def _load_other(self):
        """(guardar(bytes), doc, nombre) del otro NpcQuest."""
        from ..imaging import read_entry
        from ..sdata.formats import SDataDoc
        if (self.ed.origin or "") == "server":
            from . import sdata_editor
            from .tools import _entry_of
            app = sdata_editor.APP
            e = _entry_of(app.st["s"], "Npc\\NpcQuest.SData")
            doc = SDataDoc("NpcQuest.SData", read_entry(app.st["s"], e, 1 << 30))
            return (lambda data: sdata_editor.save_many_into_sah(app, [(e, data)], tr("qd_title")), doc,
                    tr("qd_other_client"))
        from .svmap_editor import save_file_with_bak
        from .tools import _server_file
        p = _server_file("NpcQuest.SData")
        with open(p, "rb") as fh:
            doc = SDataDoc("NpcQuest.SData", fh.read())
        return save_file_with_bak(p), doc, tr("qd_other_server")
