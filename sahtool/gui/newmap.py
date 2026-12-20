# -*- coding: utf-8 -*-
"""Asistente de mapa nuevo (todo de una vez) y ventana de las Battle Zones.

Mapa nuevo: el .wld y el minimapa en el cliente, el .svmap en el servidor (vacio o copia de otro mapa), la seccion
[SET_ZONE_N] del Map.ini (tipo y reaparicion), MapCount si hace falta (con .svmap de relleno para los numeros que
queden en el medio), el nombre en la lista de mapas y, si se quiere, un portal de ida desde otro mapa y uno de
vuelta. Antes de hacer nada muestra la lista de lo que va a cambiar."""
import os
import tkinter as tk
from tkinter import ttk, messagebox

from ..i18n import tr
from .. import mapnames, mapsetup
from ..srvini import IniFile


def _server_paths():
    from .tools import _server_file
    mi = _server_file("Map.ini")
    from .monster_extra import map_dir as _md
    md = None
    if mi:
        cand = os.path.join(os.path.dirname(mi), "Map")
        md = cand if os.path.isdir(cand) else None
    return mi, md, _md


class NewMapWizard:
    def __init__(self, app):
        self.app = app
        self.sah = app.st.get("s")
        mi, md, pick_dir = _server_paths()
        if mi and not md:
            md = pick_dir(app.root)
        self.map_ini, self.map_dir = mi, md
        if self.sah is None or not mi or not md:
            messagebox.showinfo(tr("nm_title"), tr("nm_need"), parent=app.root)
            return
        from .gatemap import map_ids
        self.client_ids = set(map_ids(self.sah))
        self.server = mapsetup.svmaps(md)
        self.known = mapnames.names(self.sah)
        free = [m for m in mapnames.FREE_IDS if m not in self.client_ids and m not in self.server]
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("nm_title"))
        w.transient(app.root)
        tk.Label(w, text=tr("nm_hint"), fg="#555", justify="left", wraplength=640, anchor="w").pack(
            fill="x", padx=10, pady=(8, 4))
        g = tk.Frame(w)
        g.pack(fill="x", padx=10)
        r = 0
        tk.Label(g, text=tr("nm_num")).grid(row=r, column=0, sticky="e")
        self.num = ttk.Combobox(g, width=8, values=[str(m) for m in free])
        self.num.set(str(free[0]) if free else "")
        self.num.grid(row=r, column=1, sticky="w", padx=4, pady=2)
        self.num_warn = tk.Label(g, text="", fg="#a05a00", anchor="w")
        self.num_warn.grid(row=r, column=2, columnspan=3, sticky="w")
        self.num.bind("<<ComboboxSelected>>", lambda _e: self.check_num())
        self.num.bind("<KeyRelease>", lambda _e: self.check_num())
        r += 1
        tk.Label(g, text=tr("nm_name")).grid(row=r, column=0, sticky="e")
        self.name = tk.StringVar()
        tk.Entry(g, textvariable=self.name, width=36).grid(row=r, column=1, columnspan=3, sticky="w", padx=4,
                                                          pady=2)
        r += 1
        self.base = tk.StringVar(value="blank")
        tk.Radiobutton(g, text=tr("nm_blank"), variable=self.base, value="blank").grid(row=r, column=0,
                                                                                        columnspan=2, sticky="w")
        self.size = ttk.Combobox(g, width=8, values=["256", "512", "1024", "2048"])
        self.size.set("1024")
        self.size.grid(row=r, column=2, sticky="w")
        r += 1
        tk.Radiobutton(g, text=tr("nm_copy"), variable=self.base, value="copy").grid(row=r, column=0,
                                                                                      columnspan=2, sticky="w")
        labels = [mapnames.label(None, m, self.known) for m in sorted(self.client_ids)]
        self.src = ttk.Combobox(g, width=34, values=labels, state="readonly")
        if labels:
            self.src.current(0)
        self.src.grid(row=r, column=2, columnspan=2, sticky="w")
        r += 1
        self.copy_content = tk.IntVar(value=0)
        tk.Checkbutton(g, text=tr("nm_copy_content"), variable=self.copy_content).grid(row=r, column=2,
                                                                                        columnspan=3, sticky="w")
        r += 1
        tk.Label(g, text=tr("mi_type")).grid(row=r, column=0, sticky="e")
        self.mtype = ttk.Combobox(g, width=16, state="readonly", values=["F · " + tr("mn_t_F"),
                                                                         "D · " + tr("mn_t_D")])
        self.mtype.current(0)
        self.mtype.grid(row=r, column=1, columnspan=2, sticky="w", padx=4, pady=2)
        r += 1
        self.rebirth = tk.IntVar(value=1)
        tk.Checkbutton(g, text=tr("nm_rebirth"), variable=self.rebirth).grid(row=r, column=0, columnspan=4,
                                                                             sticky="w")
        r += 1
        pf = tk.LabelFrame(w, text=tr("nm_portal"), padx=6, pady=4)
        pf.pack(fill="x", padx=10, pady=(6, 0))
        self.portal = tk.IntVar(value=0)
        tk.Checkbutton(pf, text=tr("nm_portal_on"), variable=self.portal).grid(row=0, column=0, columnspan=4,
                                                                               sticky="w")
        tk.Label(pf, text=tr("nm_from")).grid(row=1, column=0, sticky="e")
        slabels = [mapnames.label(None, m, self.known) for m in sorted(self.server)]
        self.pmap = ttk.Combobox(pf, width=34, values=slabels, state="readonly")
        if slabels:
            self.pmap.current(0)
        self.pmap.grid(row=1, column=1, columnspan=2, sticky="w", padx=4)
        tk.Button(pf, text=tr("mi_on_map"), command=self.pick_portal).grid(row=1, column=3, sticky="w")
        self.ppos = None
        self.ppos_lbl = tk.Label(pf, text=tr("nm_no_pos"), fg="#666")
        self.ppos_lbl.grid(row=2, column=1, columnspan=3, sticky="w", padx=4)
        tk.Label(pf, text=tr("nm_levels")).grid(row=3, column=0, sticky="e")
        lv = tk.Frame(pf)
        lv.grid(row=3, column=1, columnspan=3, sticky="w", padx=4)
        self.lmin, self.lmax = tk.StringVar(value="1"), tk.StringVar(value="80")
        tk.Entry(lv, textvariable=self.lmin, width=5).pack(side="left")
        tk.Label(lv, text=" - ").pack(side="left")
        tk.Entry(lv, textvariable=self.lmax, width=5).pack(side="left")
        tk.Label(lv, text="   " + tr("nm_faction")).pack(side="left")
        self.pfac = ttk.Combobox(lv, width=10, state="readonly", values=[tr("mi_rb1"), tr("mi_rb2"), tr("npc_fac_0")])
        self.pfac.current(2)
        self.pfac.pack(side="left", padx=4)
        self.back = tk.IntVar(value=1)
        tk.Checkbutton(pf, text=tr("nm_back"), variable=self.back).grid(row=4, column=0, columnspan=4, sticky="w")
        gf = tk.LabelFrame(w, text=tr("nm_gate"), padx=6, pady=4)
        gf.pack(fill="x", padx=10, pady=(6, 0))
        self.gate = tk.IntVar(value=0)
        tk.Checkbutton(gf, text=tr("nm_gate_on"), variable=self.gate).grid(row=0, column=0, columnspan=4, sticky="w")
        self.gates = self._gatekeepers()
        tk.Label(gf, text="NPC").grid(row=1, column=0, sticky="e")
        self.gk = ttk.Combobox(gf, width=40, state="readonly",
                               values=["%d · %s" % (k, nm) for k, (nm, _t) in self.gates])
        if self.gates:
            self.gk.current(0)
        self.gk.grid(row=1, column=1, columnspan=3, sticky="w", padx=4)
        tk.Label(gf, text=tr("nm_gate_slot")).grid(row=2, column=0, sticky="e")
        self.gslot = ttk.Combobox(gf, width=40, state="readonly")
        self.gslot.grid(row=2, column=1, columnspan=2, sticky="w", padx=4)
        tk.Label(gf, text=tr("gt_cost")).grid(row=2, column=3, sticky="e")
        self.gcost = tk.StringVar(value="0")
        tk.Entry(gf, textvariable=self.gcost, width=8).grid(row=2, column=4, sticky="w", padx=4)
        self.gk.bind("<<ComboboxSelected>>", lambda _e: self._slots())
        self._slots()
        b = tk.Frame(w)
        b.pack(fill="x", padx=10, pady=10)
        tk.Button(b, text=tr("nm_create"), width=14, font=("MS Sans Serif", 9, "bold"), command=self.create).pack(
            side="right")
        tk.Button(b, text=tr("dlg_cancel"), width=10, command=w.destroy).pack(side="right", padx=6)
        self.check_num()

    # ------------------------------------------------------------ Gate-Keeper
    def _client_npq(self):
        from .tools import _entry_of
        from ..sdata.formats import SDataDoc
        e = _entry_of(self.sah, "Npc\\NpcQuest.SData")
        return (e, SDataDoc("NpcQuest.SData", self._client_bytes("Npc\\NpcQuest.SData"))) if e is not None \
            else (None, None)

    def _gatekeepers(self):
        """[(NpcTypeId, (nombre, [texto de cada destino]))] de los Gate-Keepers del cliente."""
        try:
            _e, doc = self._client_npq()
        except Exception:  # noqa
            doc = None
        self._npq = doc
        out = []
        from ..sdata.schema import show
        for t in (doc.tables if doc is not None else []):
            if t.title != "Gate-Keepers":
                continue
            for _m, r in t.rows:
                dests = ["%s (%s)" % (show(x.get("TargetName", "")) or tr("nm_gate_empty"),
                                      mapnames.label(None, x.get("MapId", 0), self.known))
                         if (x.get("MapId") or show(x.get("TargetName", "")).strip()) else tr("nm_gate_empty")
                         for x in r.get("Targets") or []]
                out.append((r.get("NpcTypeId", 0), (show(r.get("Name", "")), dests)))
        return out

    def _slots(self):
        k = self.gk.current()
        if k < 0 or not self.gates:
            self.gslot.config(values=[])
            return
        dests = self.gates[k][1][1]
        self.gslot.config(values=["%d · %s" % (i + 1, d) for i, d in enumerate(dests)])
        empty = next((i for i, d in enumerate(dests) if d == tr("nm_gate_empty")), 0)
        if dests:
            self.gslot.current(empty)

    def _set_gate(self, doc, gid, slot, n, pos, name, cost):
        t = next((t for t in doc.tables if t.title == "Gate-Keepers"), None)
        row = next((r for _m, r in (t.rows if t is not None else []) if r.get("NpcTypeId") == gid), None)
        if row is None or slot >= len(row.get("Targets") or []):
            return False
        tg = row["Targets"][slot]
        tg["MapId"], tg["X"], tg["Y"], tg["Z"], tg["Cost"] = n, float(pos[0]), float(pos[1]), float(pos[2]), cost
        tg["TargetName"].set(name)
        return True

    # ------------------------------------------------------------ ayudas
    def number(self):
        try:
            return int(self.num.get().strip())
        except ValueError:
            return None

    def check_num(self):
        n = self.number()
        msg = ""
        if n is None:
            msg = tr("nm_bad_num")
        elif n >= mapnames.NO_NAME_FROM:
            msg = tr("nm_over_110", mapnames.NO_NAME_FROM)
        elif n in self.client_ids or n in self.server:
            msg = tr("nm_exists")
        self.num_warn.config(text=msg)

    def src_id(self, cb):
        try:
            return int(cb.get().split("·")[0].strip())
        except ValueError:
            return None

    def pick_portal(self):
        m = self.src_id(self.pmap)
        if m is None:
            return
        from .gatemap import pick_point
        start = self.ppos or (512.0, 0.0, 512.0)

        def got(p):
            self.ppos = p
            self.portal.set(1)
            self.ppos_lbl.config(text="X %.1f  Y %.1f  Z %.1f" % p, fg="#000")
        pick_point(self.w, self.sah, m, start, got, tr("nm_portal"))

    def _client_bytes(self, path):
        from .tools import _entry_of
        from ..imaging import read_entry
        e = _entry_of(self.sah, path)
        return read_entry(self.sah, e, 1 << 30) if e is not None else None

    # ------------------------------------------------------------ crear
    def create(self):
        n = self.number()
        if n is None:
            messagebox.showerror(tr("nm_title"), tr("nm_bad_num"), parent=self.w)
            return
        if n in self.client_ids or n in self.server:
            if not messagebox.askyesno(tr("nm_title"), tr("nm_exists_q", n), parent=self.w):
                return
        if n >= mapnames.NO_NAME_FROM and not messagebox.askyesno(
                tr("nm_title"), tr("nw_over_110", n, mapnames.NO_NAME_FROM), parent=self.w):
            return
        from ..wld import Wld
        from ..wldterrain import blank_wld
        try:
            if self.base.get() == "copy":
                src = self.src_id(self.src)
                wld_raw = self._client_bytes("world\\%d.wld" % src)
                mm_raw = self._client_bytes("interface\\minimap\\%d.tga" % src)
                sv_src = self.server.get(src)
                if wld_raw is None:
                    raise ValueError(tr("nm_no_src", src))
            else:
                src = None
                wld_raw = blank_wld("FLD", int(self.size.get()))
                mm_raw = None
                sv_src = None
            wld = Wld(wld_raw)
        except (ValueError, OSError) as e:
            messagebox.showerror(tr("nm_title"), str(e), parent=self.w)
            return
        size = int(wld.extent()) or int(self.size.get() or 1024)
        cx = cz = size / 2.0
        cy = wld.height_at(cx, cz) if wld.field else 0.0
        cy = round((cy or 0.0) + 0.5, 2)
        # .svmap
        if sv_src and self.base.get() == "copy":
            from ..svmap import Svmap
            with open(sv_src, "rb") as fh:
                sv = Svmap(fh.read())
            if not self.copy_content.get():
                sv.monsters, sv.npcs, sv.portals, sv.spawns, sv.areas = [], [], [], [], []
        else:
            from ..svmap import Svmap
            sv = Svmap(mapsetup.blank_svmap(size - size % 8 if size % 8 else size))
        with open(self.map_ini, "rb") as fh:
            ini = IniFile(fh.read())
        count = mapsetup.map_count(ini)
        gap = [m for m in mapsetup.gaps(self.map_dir, n) if m >= count] if n >= count else []
        portal = None
        if self.portal.get():
            if self.ppos is None:
                messagebox.showerror(tr("nm_title"), tr("nm_need_pos"), parent=self.w)
                return
            try:
                lo, hi = int(self.lmin.get()), int(self.lmax.get())
            except ValueError:
                messagebox.showerror(tr("nm_title"), tr("nm_bad_levels"), parent=self.w)
                return
            portal = (self.src_id(self.pmap), self.ppos, lo, hi, self.pfac.current())
        mt = self.mtype.get().split("·")[0].strip()
        # lista de lo que se va a hacer
        plan = [tr("nm_p_wld", n, tr("nm_p_copy_of", src) if src is not None else tr("nm_p_blank", size)),
                tr("nm_p_mm", n), tr("nm_p_svmap", n), tr("nm_p_zone", n, tr("mn_t_" + mt))]
        if n >= count:
            plan.append(tr("nm_p_count", count, n + 1))
        if gap:
            plan.append(tr("nm_p_gaps", ", ".join(map(str, gap)), mapsetup.FILLER))
        if self.name.get().strip():
            plan.append(tr("nm_p_name", self.name.get().strip()))
        if portal:
            plan.append(tr("nm_p_portal", mapnames.label(None, portal[0], self.known)))
            if self.back.get():
                plan.append(tr("nm_p_back"))
        gate = None
        if self.gate.get() and self.gates and self.gk.current() >= 0:
            try:
                cost = int(self.gcost.get() or 0)
            except ValueError:
                messagebox.showerror(tr("nm_title"), tr("nm_bad_levels"), parent=self.w)
                return
            gid = self.gates[self.gk.current()][0]
            gate = (gid, max(0, self.gslot.current()), cost)
            plan.append(tr("nm_p_gate", self.gates[self.gk.current()][1][0], gate[1] + 1))
        if not messagebox.askyesno(tr("nm_title"), tr("nm_plan") + "\n\n- " + "\n- ".join(plan), parent=self.w):
            return
        from .srvbackup import ask_backup
        if not ask_backup(self.w, "mapa_%d" % n):
            return
        from .svmap_editor import save_svmap_file
        done = []
        try:
            # servidor
            if portal and self.back.get():
                sv.portals.append({"Pos": [cx, cy, cz], "Faction": 2, "MinLevel": 0, "MaxLevel": 999,
                                   "Map": portal[0], "Dest": [float(v) for v in portal[1]]})
            p = os.path.join(self.map_dir, "%d.svmap" % n)
            save_svmap_file(p)(sv.to_bytes())
            done.append(p)
            if gap:
                done += mapsetup.fill_gaps(self.map_dir, gap, mapsetup.FILLER, save_svmap_file)
            mapsetup.ensure_zone(ini, n, mt, (n, cx, cy, cz) if self.rebirth.get() else None)
            if n >= count:
                sec = next((s for s, _a, _b in ini.sections() if s.strip().upper() == "BASE"), "BASE")
                ini.set(sec, "MapCount", str(n + 1))
            save_svmap_file(self.map_ini)(ini.to_bytes())
            done.append(self.map_ini)
            if portal:
                ps = self.server[portal[0]]
                from ..svmap import Svmap
                with open(ps, "rb") as fh:
                    sv2 = Svmap(fh.read())
                fac = (0, 1, 2)[portal[4]] if 0 <= portal[4] < 3 else 2
                sv2.portals.append({"Pos": [float(v) for v in portal[1]], "Faction": fac, "MinLevel": portal[2],
                                    "MaxLevel": portal[3], "Map": n, "Dest": [cx, cy, cz]})
                save_svmap_file(ps)(sv2.to_bytes())
                done.append(ps)
            gname = self.name.get().strip() or mapnames.label(None, n, self.known)
            if gate:
                from .tools import _server_file
                sp = _server_file("NpcQuest.SData")
                if sp:
                    from ..sdata.formats import SDataDoc
                    with open(sp, "rb") as fh:
                        sdoc = SDataDoc("NpcQuest.SData", fh.read())
                    if self._set_gate(sdoc, gate[0], gate[1], n, (cx, cy, cz), gname, gate[2]):
                        save_svmap_file(sp)(sdoc.to_bytes())
                        done.append(sp)
            if self.name.get().strip():
                user = mapnames.user_names()
                user[n] = self.name.get().strip()
                mapnames.save_user_names(user)
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("nm_title"), "%s\n\n%s" % (e, tr("nm_partial", "\n".join(done))), parent=self.w)
            return
        # cliente (en segundo plano, como Reemplazar)
        items = [("world/%d.wld" % n, wld_raw)]
        mm = mm_raw or self._flat_minimap(wld)
        if mm:
            items.append(("interface/minimap/%d.tga" % n, mm))
        from .tools import _entry_of
        items = [(_entry_of(self.sah, p.replace("/", "\\")) or p, data) for p, data in items]
        if gate and self._npq is not None:
            if self._set_gate(self._npq, gate[0], gate[1], n, (cx, cy, cz), gname, gate[2]):
                items.append((_entry_of(self.sah, "Npc\\NpcQuest.SData"), self._npq.to_bytes()))
        from .sdata_editor import save_many_into_sah
        self.w.destroy()
        messagebox.showinfo(tr("nm_title"), tr("nm_done", n, "\n".join(done)), parent=self.app.root)
        save_many_into_sah(self.app, items, tr("nm_title"))

    def _flat_minimap(self, wld):
        """Minimapa con el relieve (o gris) en el formato del minimapa 1."""
        try:
            import numpy as np
            from .. import minimap
            tpl = self._client_bytes("interface\\minimap\\1.tga")
            if tpl is None:
                return None
            if wld.field and wld.grid:
                from .gatemap import relief_png
                from ..texconv import to_rgba
                img = to_rgba("r.png", relief_png(wld))[..., :3]
            else:
                img = np.full((512, 512, 3), 60, np.uint8)
            return minimap.encode_like(img, tpl, "minimap.tga")
        except Exception:  # noqa
            return None


class BattleZones:
    """Estado de las Battle Zones (100-109) y prenderlas / apagarlas."""

    def __init__(self, app, parent=None):
        self.app = app
        mi, md, pick_dir = _server_paths()
        if mi and not md:
            md = pick_dir(parent or app.root)
        self.mi, self.md = mi, md
        if not mi or not md:
            messagebox.showinfo(tr("bz_title"), tr("nm_need"), parent=parent or app.root)
            return
        w = self.w = tk.Toplevel(parent or app.root)
        w.title(tr("bz_title"))
        w.geometry("720x420")
        self.txt = tk.Text(w, wrap="word", font=("Segoe UI", 9), height=16)
        self.txt.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        b = tk.Frame(w)
        b.pack(fill="x", padx=10, pady=8)
        self.on_btn = tk.Button(b, text=tr("bz_on"), command=self.enable)
        self.on_btn.pack(side="left")
        self.off_btn = tk.Button(b, text=tr("bz_off"), command=self.disable)
        self.off_btn.pack(side="left", padx=6)
        tk.Button(b, text=tr("dlg_close"), command=w.destroy).pack(side="right")
        self.refresh()

    def refresh(self):
        st = mapsetup.bz_status(self.mi, self.md)
        known = mapnames.names(self.app.st.get("s"))
        lines = [tr("bz_hint"), "",
                 tr("bz_count", st["count"], tr("bz_is_on") if st["on"] else tr("bz_is_off")),
                 tr("bz_have_svmap", ", ".join(map(str, st["bz_svmap"])) or "-"),
                 tr("bz_have_zone", ", ".join(map(str, st["bz_zone"])) or "-")]
        miss = st["missing_svmap"]
        if miss:
            lines.append(tr("bz_missing", mapsetup.FILLER, mapnames.label(None, mapsetup.FILLER, known),
                            ", ".join(map(str, miss))))
        if st["state"]:
            lines.append(tr("bz_state", st["state"]["old_count"], len(st["state"].get("created", []))))
        lines += ["", tr("bz_note")]
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(lines))
        self.txt.config(state="disabled")
        self.on_btn.config(state="disabled" if st["on"] else "normal")
        self.off_btn.config(state="normal" if st["state"] else "disabled")

    def enable(self):
        if not messagebox.askyesno(tr("bz_title"), tr("bz_on_q"), parent=self.w):
            return
        from .srvbackup import ask_backup
        if not ask_backup(self.w, "battle_zones"):
            return
        from .svmap_editor import save_svmap_file
        try:
            old, made = mapsetup.bz_enable(self.mi, self.md, save_svmap_file)
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("bz_title"), str(e), parent=self.w)
            return
        messagebox.showinfo(tr("bz_title"), tr("bz_on_done", old, len(made)), parent=self.w)
        self.refresh()

    def disable(self):
        if not messagebox.askyesno(tr("bz_title"), tr("bz_off_q"), parent=self.w):
            return
        from .svmap_editor import save_svmap_file
        try:
            old, gone = mapsetup.bz_disable(self.mi, save_svmap_file)
        except (OSError, ValueError) as e:
            messagebox.showerror(tr("bz_title"), str(e), parent=self.w)
            return
        messagebox.showinfo(tr("bz_title"), tr("bz_off_done", old, len(gone)), parent=self.w)
        self.refresh()
