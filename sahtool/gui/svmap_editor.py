# -*- coding: utf-8 -*-
"""Editor de mapas del servidor .svmap (como el de shStudio) y ventana "Servidor" para elegirlos.

Igual que shStudio: primero se abre el cliente (data.sah) y despues la carpeta PSM_Client del servidor;
doble clic en un .svmap lo abre con el mapa del cliente de fondo (minimapa o relieve del .wld). Sin cliente
se ve la mascara de paso del propio .svmap y los monstruos / NPC salen sin nombre.
"""
import os
import json
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from ..svmap import Svmap, FACTIONS
from .wld_editor import WldEditor, C, _vec, _num, _box_cols, _f
from ..errlog import cfg_path as _cfg_path

CFG = _cfg_path(".sah_tool_server.json")


CLIP = None          # (capa, elemento) copiado: se puede pegar en otro mapa abierto


class SvmapEditor(WldEditor):
    TITLE = "sv_title"
    TERRAIN = False
    SAVE_KEY = "sv_save"
    FILETYPE = ("SVMAP", "*.svmap")
    LAYERS = ("monsters", "npcs", "portals", "spawns", "areas", "ladders", "safezones")
    DEFAULT_ON = set(LAYERS)

    def __init__(self, root, name, raw, on_save=None, sah=None, disk_path=None):
        self.disk_path = disk_path
        super().__init__(root, name, raw, on_save, sah)

    # ------------------------------------------------------------ zonas seguras (SafeZones.INI, si el servidor lo usa)
    def _load_safezones(self):
        from ..safezones import SafeZones, find_ini
        self.sz = None
        self.sz_path = find_ini(os.path.dirname(self.disk_path)) if getattr(self, "disk_path", None) else None
        self.safezones, self.sz_other = [], []
        if not self.sz_path:
            return
        try:
            with open(self.sz_path, "rb") as fh:
                self.sz = SafeZones(fh.read())
        except (OSError, ValueError):
            self.sz = None
            return
        mid = self._map_id_num()
        for z in self.sz.zones:
            (self.safezones if z["Map"] == mid else self.sz_other).append(z)

    def _map_id_num(self):
        try:
            return int(self.name.rsplit(".", 1)[0])
        except ValueError:
            return -1

    def new_poly_item(self, poly):
        if self.sz is None:
            messagebox.showinfo(tr("sv_title"), tr("sz_none"), parent=self.w)
            return None
        names = {z["Name"].upper() for z in self.safezones + self.sz_other}
        n = 1
        while ("SafeZone_%d_%d" % (self._map_id_num(), n)).upper() in names:
            n += 1
        return {"Name": "SafeZone_%d_%d" % (self._map_id_num(), n), "Map": self._map_id_num(), "Faction": "Both",
                "Poly": [[round(x, 2), round(z, 2)] for x, z in poly]}

    def mark_extra(self, layer):
        if layer == "safezones":
            self.sz_dirty = True
            self.redraw()
            if self.b_sz is not None:
                self.b_sz.config(text="* " + tr("sz_save"))
        else:
            self.mark()

    def save_safezones(self):
        if self.sz is None:
            messagebox.showinfo(tr("sv_title"), tr("sz_none"), parent=self.w)
            return
        try:
            data = self.sz.encode(self.sz_other + self.safezones)
        except ValueError as e:
            messagebox.showerror(tr("sv_title"), str(e), parent=self.w)
            return
        bak = self.sz_path + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(self.sz_path, bak)
        with open(self.sz_path, "wb") as fh:
            fh.write(data)
        from ..safezones import SafeZones
        self.sz = SafeZones(data)
        self.sz_dirty = False
        self.b_sz.config(text=tr("sz_save"))
        messagebox.showinfo(tr("sv_title"), tr("sd_saved_to", self.sz_path), parent=self.w)

    # ------------------------------------------------------------ datos
    def load(self, raw):
        self._load_safezones()
        self.svm = Svmap(raw)
        self.wld = None
        self.client_wld = None
        self.mob_names, self.mob_models, self.mob_levels = {}, {}, {}
        if self.sah is None:
            return
        mid = self.name.rsplit(".", 1)[0]
        try:
            from ..imaging import read_entry
            from ..wld import Wld
            f = self.sah.folder_by_parts((b"", b"world"))
            e = f.find_file(("%s.wld" % mid).encode()) if f is not None else None
            if e is not None:
                self.client_wld = Wld(read_entry(self.sah, e, 1 << 30))
        except Exception:  # noqa
            self.client_wld = None
        try:
            from ..imaging import read_entry
            from ..sdata.formats import SDataDoc
            f = self.sah.folder_by_parts((b"", b"monster"))
            e = f.find_file(b"monster.sdata") if f is not None else None
            if e is not None:
                doc = SDataDoc("Monster.SData", read_entry(self.sah, e, 1 << 30))
                for i, (_m, r) in enumerate(doc.tables[0].rows):
                    self.mob_names[i] = r["MobName"].text
                    self.mob_models[i] = r["ModelId"]
                    self.mob_levels[i] = r.get("Level", 0)
        except Exception:  # noqa
            pass

    def reload_data(self, raw):
        """Deshacer / rehacer: solo vuelve a leer el .svmap (el cliente y los nombres no cambian)."""
        self.svm = Svmap(raw)

    def extent(self):
        return float(self.svm.size)

    def height_at(self, x, z):
        return self.client_wld.height_at(x, z) if self.client_wld is not None and self.client_wld.field else None

    def data_bytes(self):
        return self.svm.to_bytes()

    def is_obj_layer(self, layer):
        return False

    def layer_items(self, layer):
        if layer == "safezones":
            return self.safezones
        return getattr(self.svm, layer)

    def layer_row(self, key):
        return 0

    def layer_label(self, key):
        return {"monsters": tr("sv_monsters"), "npcs": "NPC", "portals": tr("wl_portals"), "spawns": "Spawns",
                "areas": tr("wl_areas"), "ladders": tr("sv_ladders"), "safezones": tr("sz_layer")}[key]

    def kind_label(self):
        return "SVMAP %d" % self.svm.size + ("" if self.sah is not None else "  ·  " + tr("sv_noclient_short"))

    def build_toolbar(self, B):
        B("btn_3d", self.view_3d).pack(side="left", padx=(14, 0))
        B("ld_btn", self.check_ladders).pack(side="left", padx=(6, 0))
        B("cpy_copy", self.copy_sel).pack(side="left", padx=(14, 0))
        B("cpy_paste", self.paste).pack(side="left", padx=(6, 0))
        self.w.bind("<Control-c>", lambda e: self._key_copy(e))
        self.w.bind("<Control-v>", lambda e: self._key_paste(e))
        self.b_sz = None
        if self.sz is not None:
            self.b_sz = B("sz_save", self.save_safezones)
            self.b_sz.pack(side="left", padx=(14, 0))

    def build_extra_tabs(self):
        pass

    # ------------------------------------------------------------ copiar / pegar entre mapas
    def _key_copy(self, e):
        if isinstance(e.widget, (tk.Entry, ttk.Entry, tk.Text)):
            return None
        self.copy_sel()
        return "break"

    def _key_paste(self, e):
        if isinstance(e.widget, (tk.Entry, ttk.Entry, tk.Text)):
            return None
        self.paste()
        return "break"

    def copy_sel(self):
        """Copia lo elegido (area de monstruos, NPC, portal, zona de reaparicion...) para pegarlo en este u otro
        mapa abierto."""
        import copy
        global CLIP
        if self.sel is None:
            messagebox.showinfo(self.w.title(), tr("sel_item"), parent=self.w)
            return
        layer, idx = self.sel
        items = self.layer_items(layer)
        if not 0 <= idx < len(items):
            return
        CLIP = (layer, copy.deepcopy(items[idx]))
        self.status.config(text=tr("cpy_copied", self.layer_label(layer), idx + 1))

    def paste(self):
        """Pega lo copiado donde esta el mouse (o en el centro de lo que se ve)."""
        import copy
        if CLIP is None:
            messagebox.showinfo(self.w.title(), tr("cpy_empty"), parent=self.w)
            return
        layer, it = CLIP
        try:
            items = self.layer_items(layer)
        except (KeyError, AttributeError):
            messagebox.showinfo(self.w.title(), tr("cpy_bad_layer"), parent=self.w)
            return
        it = copy.deepcopy(it)
        mx, my = getattr(self, "_mouse", None) or (self.cv.winfo_pointerx() - self.cv.winfo_rootx(),
                                                   self.cv.winfo_pointery() - self.cv.winfo_rooty())
        if not (0 <= mx < self.cv.winfo_width() and 0 <= my < self.cv.winfo_height()):
            mx, my = self.cv.winfo_width() // 2, self.cv.winfo_height() // 2
        x, z = self.to_world(mx, my)
        x = min(max(x, 0.0), float(self.size))
        z = min(max(z, 0.0), float(self.size))
        x0, z0 = self.item_xz(it)
        dx, dz = x - x0, z - z0
        if "Pos" in it:
            it["Pos"][0] += dx
            it["Pos"][2] += dz
            h = self.height_at(it["Pos"][0], it["Pos"][2])
            dy = (round(h, 3) - it["Pos"][1]) if h is not None else 0.0
            it["Pos"][1] += dy
            for p in it.get("Patrol", []):
                p[0] += dx
                p[1] += dy
                p[2] += dz
        elif "Box" in it:
            for a in (0, 3):
                it["Box"][a] += dx
            for a in (2, 5):
                it["Box"][a] += dz
        elif "Poly" in it:
            for p in it["Poly"]:
                p[0] += dx
                p[1] += dz
        for k, v in list(it.items()):                     # zonas de reaparicion: cajas extra
            if k == "More" and isinstance(v, list):
                for b in v:
                    for a in (0, 3):
                        b[a] += dx
                    for a in (2, 5):
                        b[a] += dz
        items.append(it)
        self.mark_extra(layer)
        self.fill("objects" if self.is_obj_layer(layer) else layer)
        self.select(layer, len(items) - 1)
        self.redraw()

    def check_ladders(self):
        """Escaleras del .svmap contra los objetos (escaleras) del .wld del cliente, y copiarlas si no coinciden."""
        from ..wldladders import ladder_points, compare
        title = tr("ld_title")
        w = self.client_wld
        if w is None:
            messagebox.showinfo(title, tr("ld_no_wld"), parent=self.w)
            return
        client = ladder_points(w)
        server = [tuple(x["Pos"]) for x in self.svm.ladders]
        same, diff = compare(server, client)
        if not diff:
            messagebox.showinfo(title, tr("ld_ok", len(server)), parent=self.w)
            return
        if not messagebox.askyesno(title, tr("ld_diff", len(server), len(client), same), parent=self.w):
            return
        self.mark()
        self.svm.ladders = [{"Pos": list(p)} for p in client]
        self.refill_all()
        self.redraw()

    def fallback_background(self):
        w = self.client_wld
        if w is not None and w.field:
            import numpy as np
            from .wld_editor import relief
            n = w.grid
            H = np.frombuffer(w.heights, "<u2").reshape(n, n).astype(np.float32) * 0.02
            return relief(H), tr("sv_bg_wld", self.name.rsplit(".", 1)[0])
        return self.svm.walk_image(), tr("sv_bg_mask")

    def portal_links(self):
        return self.svm.portals

    BOX_LAYERS = ("monsters", "spawns", "areas", "safezones")

    def world_source(self):
        return self.client_wld

    def new_box_item(self, layer, box):
        return {"monsters": {"Box": box, "Mobs": []},
                "spawns": {"Faction": 0, "Aux": 0, "Box": box, "More": []},
                "areas": {"Box": box, "Id1": 0, "Id2": 0}}.get(layer)

    def after_box_created(self, layer, idx):
        if layer == "monsters":
            self.edit_mobs(idx)                 # elegir los monstruos del area nueva

    def mob_text(self, m):
        parts = []
        for mob, cnt in m["Mobs"]:
            parts.append("%s x%d" % (self.mob_names.get(mob, "#%d" % mob), cnt))
        return ", ".join(parts)

    def tabs_spec(self):
        v = self.svm
        fac = C(tr("wl_faction"), lambda it: "%d · %s" % (it["Faction"], FACTIONS.get(it["Faction"], "?")),
                lambda it, x: it.__setitem__("Faction", int(str(x).split()[0])), 80)
        xyz = [C(a, *_vec("Pos", i)) for i, a in enumerate("XYZ")]
        return [
            ("monsters", tr("sv_monsters"), v.monsters,
             [C("#", lambda it: ""), C(tr("sv_mobs"), self.mob_text, None, 260),
              C(tr("sv_total"), lambda it: str(sum(c for _m, c in it["Mobs"])))] + _box_cols()),
            ("npcs", "NPC", v.npcs,
             [C("#", lambda it: ""), C("Type", *_num("Type")), C("TypeId", *_num("TypeId")),
              C(tr("cp_name"), lambda it: self.npc_names.get((it["Type"], it["TypeId"]), ""), None, 160)] + xyz +
             [C("Orient.", *_num("Orientation", float)), C(tr("sv_points"), lambda it: str(1 + len(it["Patrol"])))]),
            ("portals", tr("wl_portals"), v.portals,
             [C("#", lambda it: "")] + xyz + [fac, C(tr("sv_lvmin"), *_num("MinLevel")),
                                              C(tr("sv_lvmax"), *_num("MaxLevel")), C(tr("wl_map"), *_num("Map"))] +
             [C(tr("wl_dest") + " " + a, *_vec("Dest", i)) for i, a in enumerate("XYZ")]),
            ("spawns", "Spawns", v.spawns, [C("#", lambda it: ""), fac, C("Aux", *_num("Aux"))] + _box_cols() +
             [C(tr("sv_boxes"), lambda it: str(1 + len(it["More"])))]),
            ("areas", tr("wl_areas"), v.areas, [C("#", lambda it: ""), C("Id1", *_num("Id1")),
                                                C("Id2", *_num("Id2"))] + _box_cols()),
            ("ladders", tr("sv_ladders"), v.ladders, [C("#", lambda it: "")] + xyz),
            ("safezones", tr("sz_layer"), self.safezones,
             [C("#", lambda it: ""), C(tr("cp_name"), lambda it: it["Name"], _sz_put("Name"), 150),
              C(tr("wl_faction"), lambda it: it["Faction"], _sz_put("Faction"), 70)] +
             [C("%s%d" % (a, k + 1), (lambda it, k=k, j=j: _f(it["Poly"][k][j])), _sz_vert(k, j))
              for k in range(4) for j, a in enumerate("XZ")]),
        ]

    # ------------------------------------------------------------ monstruos de un area
    def edit_cell(self, key, ev):
        if key == "monsters":
            tv = self.tabs[key]["tree"]
            iid, col = tv.identify_row(ev.y), tv.identify_column(ev.x)
            if iid and col in ("#2", "#3"):
                self.edit_mobs(int(iid))
                return
        WldEditor.edit_cell(self, key, ev)

    def edit_mobs(self, idx):
        area = self.svm.monsters[idx]
        d = tk.Toplevel(self.w)
        d.title("%s #%d" % (tr("sv_monsters"), idx))
        d.transient(self.w)
        d.geometry("760x460")
        left = tk.Frame(d)
        left.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
        right = tk.Frame(d)
        right.pack(side="left", fill="both", expand=True, padx=(4, 8), pady=8)
        tk.Label(left, text=tr("sv_in_area"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w")
        cf = tk.Frame(left)
        cf.pack(fill="both", expand=True)
        cur = ttk.Treeview(cf, columns=("id", "n", "c"), show="headings", height=14)
        for c, lab, wd in (("id", "MobId", 60), ("n", tr("cp_name"), 200), ("c", tr("sv_count"), 60)):
            cur.heading(c, text=lab)
            cur.column(c, width=wd, anchor="w" if c == "n" else "e", stretch=c == "n")
        _scrolled(cf, cur)
        for mob, cnt in area["Mobs"]:
            cur.insert("", "end", values=(mob, self.mob_names.get(mob, ""), cnt))
        row = tk.Frame(left)
        row.pack(fill="x", pady=4)
        tk.Label(row, text=tr("sv_count")).pack(side="left")
        cnt_v = tk.StringVar(value="1")
        tk.Entry(row, textvariable=cnt_v, width=6).pack(side="left", padx=4)

        def set_count():
            for i in cur.selection():
                try:
                    n = max(0, int(cnt_v.get()))
                except ValueError:
                    return
                vals = cur.item(i, "values")
                cur.item(i, values=(vals[0], vals[1], n))
        tk.Button(row, text=tr("sv_set_count"), command=set_count).pack(side="left")
        tk.Button(row, text=tr("mq_remove"), command=lambda: [cur.delete(i) for i in cur.selection()]).pack(
            side="left", padx=6)
        tk.Label(right, text=tr("sv_all_mobs"), font=("MS Sans Serif", 9, "bold")).pack(anchor="w")
        q = tk.StringVar()
        tk.Entry(right, textvariable=q).pack(fill="x", pady=2)
        lf = tk.Frame(right)
        lf.pack(fill="both", expand=True)
        lst = ttk.Treeview(lf, columns=("id", "n"), show="headings", height=14)
        for c, lab, wd in (("id", "MobId", 60), ("n", tr("cp_name"), 220)):
            lst.heading(c, text=lab)
            lst.column(c, width=wd, anchor="w" if c == "n" else "e", stretch=c == "n")
        _scrolled(lf, lst)

        def fill(*_):
            lst.delete(*lst.get_children())
            s = q.get().strip().lower()
            for mid, nm in sorted(self.mob_names.items()):
                if s and s not in nm.lower() and s != str(mid):
                    continue
                lst.insert("", "end", values=(mid, nm))
        q.trace_add("write", fill)
        fill()

        def add(_e=None):
            for i in lst.selection():
                mid, nm = lst.item(i, "values")
                cur.insert("", "end", values=(mid, nm, cnt_v.get() or "1"))
        lst.bind("<Double-1>", add)
        tk.Button(right, text="<< " + tr("wl_add"), command=add).pack(anchor="w", pady=4)
        if not self.mob_names:
            tk.Label(right, text=tr("sv_no_monster_sdata"), fg="#9a2020", wraplength=300, justify="left").pack(
                anchor="w")

        def ok():
            try:
                area["Mobs"] = [[int(cur.item(i, "values")[0]), int(cur.item(i, "values")[2])]
                                for i in cur.get_children()]
            except ValueError as e:
                messagebox.showerror(tr("sv_title"), str(e), parent=d)
                return
            d.destroy()
            self.mark()
            self.fill("monsters")
            self.redraw()
        bf = tk.Frame(left)
        bf.pack(fill="x", side="bottom")
        tk.Button(bf, text="OK", width=10, font=("MS Sans Serif", 9, "bold"), command=ok).pack(side="right")
        tk.Button(bf, text=tr("dlg_cancel"), width=10, command=d.destroy).pack(side="right", padx=6)
        d.grab_set()

    # ------------------------------------------------------------ 3D del monstruo / NPC elegido
    def view_3d(self):
        if self.sel is None or self.sel[0] not in ("monsters", "npcs"):
            messagebox.showinfo(tr("m3d_title"), tr("sv_3d_pick"), parent=self.w)
            return
        if self.sah is None:
            messagebox.showinfo(tr("m3d_title"), tr("sv_noclient"), parent=self.w)
            return
        from .model3d_view import ModelViewer
        layer, idx = self.sel
        it = self.layer_items(layer)[idx]
        assets = ModelViewer.assets_for(self.sah)
        if layer == "monsters":
            if not it["Mobs"]:
                return
            model = self.mob_models.get(it["Mobs"][0][0])
            path = assets.resolve("Monster/monster.MON") or assets.find("monster.MON", ("Monster",))
        else:
            model = self.npc_models.get((it["Type"], it["TypeId"]))
            path = assets.resolve("Npc/npc.MON") or assets.find("npc.MON", ("Npc",))
        if model is None or not path:
            messagebox.showinfo(tr("m3d_title"), tr("sd_3d_none"), parent=self.w)
            return
        try:
            ModelViewer(self.w, self.sah, path, model)
        except Exception as e:  # noqa
            messagebox.showerror(tr("m3d_title"), "%s\n%s: %s" % (tr("m3d_cant"), type(e).__name__, e), parent=self.w)


def _sz_put(key):
    def put(it, v):
        v = str(v).strip()
        if key == "Faction":
            v = v.title()
            if v not in ("Light", "Fury", "Both"):
                raise ValueError("Light, Fury o Both")
        if not v:
            raise ValueError("vacio")
        it[key] = v
    return put


def _sz_vert(k, j):
    def put(it, v):
        it["Poly"][k][j] = float(str(v).replace(",", "."))
    return put


def _scrolled(frame, tv):
    """Barra de desplazamiento vertical (arrastrable) para una lista."""
    sb = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
    tv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    tv.pack(side="left", fill="both", expand=True)


def save_svmap_file(path):
    """Guardar en el archivo del servidor (la primera vez deja una copia .bak) y una version con fecha en
    historial\\servidor (como los SData del cliente): se puede volver a cualquiera desde Servidor > Versiones."""
    def save(data):
        bak = path + ".bak"
        if not os.path.exists(bak) and os.path.exists(path):
            shutil.copy2(path, bak)
        try:                                  # historial de cambios: como estaba antes
            from . import journal
            j = journal.Entry("disk", os.path.basename(path))
            old = None
            if os.path.exists(path):
                with open(path, "rb") as fh:
                    old = fh.read()
            if old != data:
                j.before("disk", path, old)
                j.close()
        except OSError:
            pass
        keep_version(path, data)
        with open(path + ".tmp", "wb") as fh:
            fh.write(data)
        os.replace(path + ".tmp", path)
    return save


def keep_version(path, data):
    """Version en historial\\servidor: la primera vez tambien la original (lo que habia en el disco)."""
    from . import history
    name = os.path.basename(path)
    try:
        if not history.versions(name, "server") and os.path.exists(path):
            with open(path, "rb") as fh:
                history.store(name, "server", fh.read(), "original")
        history.store(name, "server", data)
    except OSError:
        pass


SHORTCUTS = ("Cash.SData", "Skill.SData", "Item.SData", "DualLayerClothes.SData", "SetItem.SData", "monster.MON",
             "Monster.SData", "NpcSkill.SData", "npc.MON", "NpcQuest.SData")
TEXT_EXT = (".ini", ".txt", ".lua", ".cfg", ".xml", ".csv", ".sql", ".log", ".json")


def _human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return ("%d %s" % (n, u)) if u == "B" else ("%.1f %s" % (n, u))
        n /= 1024.0


def save_file_with_bak(path):
    return save_svmap_file(path)


class ServerBrowser:
    """Ventana "Servidor" (como el nodo Server de shStudio): arbol de PSM_Client\\Bin\\Data.
    Doble clic: .svmap -> editor de mapas (con el cliente abierto de fondo), .SData -> editor de SData,
    .ini/.txt/.lua -> editor de texto. Se guarda en el disco (la primera vez queda un .bak)."""

    def __init__(self, app):
        import time
        self.time = time
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.help_topic = "server"
        w.title(tr("sv_server"))
        w.geometry("760x680")
        top = tk.Frame(w)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text="PSM_Client:").pack(side="left")
        self.folder = tk.StringVar(value=_load_cfg().get("folder", ""))
        tk.Entry(top, textvariable=self.folder).pack(side="left", fill="x", expand=True, padx=4)
        tk.Button(top, text="...", width=3, command=self.pick).pack(side="left")
        tk.Button(top, text=tr("sv_load"), command=self.scan).pack(side="left", padx=4)
        tk.Button(top, text=tr("btn_db"), command=self.open_db).pack(side="left")
        tk.Button(top, text=tr("hv_srv_btn"), command=self.versions).pack(side="left", padx=4)
        tk.Button(w, text=tr("cmp_btn"), font=("MS Sans Serif", 9, "bold"), command=self.compare).pack(
            anchor="w", padx=8)
        self.client = tk.Label(w, anchor="w", justify="left", wraplength=740)
        self.client.pack(fill="x", padx=8)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=8, pady=6)
        self.tv = ttk.Treeview(fr, columns=("s", "d"), show="tree headings")
        self.tv.heading("#0", text=tr("wl_file"))
        self.tv.heading("s", text=tr("sv_size"))
        self.tv.heading("d", text=tr("sv_date"))
        self.tv.column("#0", width=430)
        self.tv.column("s", width=90, anchor="e", stretch=False)
        self.tv.column("d", width=140, anchor="e", stretch=False)
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tv.tag_configure("map", foreground="#1a5e9a")
        self.tv.tag_configure("sd", foreground="#7a3e9a")
        self.tv.bind("<Double-1>", lambda _e: self.open())
        self.tv.bind("<Return>", lambda _e: self.open())
        self.tv.bind("<<TreeviewOpen>>", lambda _e: self.expand(self.tv.focus()))
        tk.Label(w, text=tr("sv_hint"), fg="#555", anchor="w", justify="left", wraplength=740).pack(
            fill="x", padx=8, pady=(0, 8))
        self.paths = {}
        self.client_items = {}
        self.refresh_client()
        self.scan(quiet=True)
        self.tv.tag_configure("head", font=("Segoe UI", 9, "bold"))

    def versions(self):
        """Versiones guardadas del archivo elegido (o de todos los del servidor si no hay uno elegido)."""
        node = self.tv.focus()
        p = self.paths.get(node) if node else None
        if not p or os.path.isdir(p):
            messagebox.showinfo(tr("sv_server"), tr("hv_srv_pick"), parent=self.w)
            return
        ServerVersions(self.w, p)

    def refresh_client(self):
        sah = self.app.st.get("sah")
        if sah and not self.app.st.get("patch"):
            self.client.config(text=tr("sv_client_ok", sah), fg="#1a5e1a")
        else:
            self.client.config(text=tr("sv_noclient"), fg="#9a2020")

    def pick(self):
        d = filedialog.askdirectory(parent=self.w, title="PSM_Client", mustexist=True,
                                    initialdir=self.folder.get() or None)
        if d:
            self.folder.set(d)
            self.scan()

    @staticmethod
    def data_root(folder):
        """PSM_Client -> PSM_Client\\Bin\\Data si existe (como muestra shStudio)."""
        for sub in (("Bin", "Data"), ("bin", "data"), ("Data",)):
            p = os.path.join(folder, *sub)
            if os.path.isdir(p):
                return p
        return folder

    def client_sah(self):
        st = self.app.st
        return st.get("s") if st.get("sah") and not st.get("patch") else None

    def find_client(self, name):
        """Archivo del cliente por nombre (en cualquier carpeta del data.sah) -> Entry o None."""
        sah = self.client_sah()
        if sah is None:
            return None
        low = name.lower().encode()
        best = None
        for e in sah.root.walk_files():
            if e.name.lower() == low:
                if best is None or len(e.parent.parts()) < len(best.parent.parts()):
                    best = e
        return best

    def build_client(self):
        """Nodo Cliente > Shortcuts (los mismos archivos que muestra shStudio)."""
        sah = self.client_sah()
        label = "%s - %s" % (tr("sv_client"), self.app.st.get("sah")) if sah is not None else \
            "%s - %s" % (tr("sv_client"), tr("sv_noclient_short"))
        node = self.tv.insert("", "end", text=label, open=True, values=("", ""), tags=("head",))
        if sah is None:
            return
        sc = self.tv.insert(node, "end", text="Shortcuts", open=True, values=("", ""))
        for name in SHORTCUTS:
            e = self.find_client(name)
            if e is None:
                continue
            low = name.lower()
            it = self.tv.insert(sc, "end", text=name, values=(_human(e.size), ""),
                                tags=("sd" if low.endswith(".sdata") else "map",))
            self.client_items[it] = name

    def scan(self, quiet=False):
        folder = self.folder.get().strip()
        self.tv.delete(*self.tv.get_children())
        self.paths = {}
        self.client_items = {}
        self.build_client()
        if not os.path.isdir(folder):
            if not quiet and folder:
                messagebox.showinfo(tr("sv_server"), tr("e_nofolder", folder), parent=self.w)
            self.build_db_node()
            return
        _save_cfg({"folder": folder})
        root = self.data_root(folder)
        label = os.path.relpath(root, os.path.dirname(folder)) if root != folder else os.path.basename(folder)
        top = self.tv.insert("", "end", text=tr("sv_server"), open=True, values=("", ""), tags=("head",))
        node = self.tv.insert(top, "end", text=label, open=True, values=("", ""))
        self.paths[node] = root
        self.expand(node)
        self.build_db_node()

    def build_db_node(self):
        top = self.tv.insert("", "end", text=tr("sv_databases"), open=True, values=("", ""), tags=("head",))
        it = self.tv.insert(top, "end", text="PS_GameDefs", values=("", ""))
        self.db_items = {it}

    def open_client(self, name):
        e = self.find_client(name)
        if e is None:
            return
        from ..imaging import read_entry
        from ..archive import path_str
        sah = self.client_sah()
        if name.lower().endswith(".mon"):
            from .model3d_view import ModelViewer
            ModelViewer(self.app.root, sah, path_str(e.parent.parts() + (e.name,)))
            return
        from .sdata_editor import SDataEditor, save_into_sah
        raw = read_entry(sah, e, 1 << 30)
        SDataEditor(self.app.root, name, raw, lambda data, e=e: save_into_sah(self.app, e, data), sah)

    def expand(self, node):
        path = self.paths.get(node)
        if not path or not os.path.isdir(path):
            return
        kids = self.tv.get_children(node)
        if kids and not (len(kids) == 1 and self.tv.item(kids[0], "text") == "..."):
            return
        self.tv.delete(*kids)
        try:
            names = os.listdir(path)
        except OSError:
            return
        dirs = sorted((n for n in names if os.path.isdir(os.path.join(path, n))), key=str.lower)
        files = sorted((n for n in names if not os.path.isdir(os.path.join(path, n))), key=str.lower)
        for n in dirs:
            p = os.path.join(path, n)
            it = self.tv.insert(node, "end", text=n + "\\", values=("", ""))
            self.paths[it] = p
            self.tv.insert(it, "end", text="...")
        for n in files:
            p = os.path.join(path, n)
            try:
                st = os.stat(p)
                size, date = _human(st.st_size), self.time.strftime("%d/%m/%Y %H:%M", self.time.localtime(st.st_mtime))
            except OSError:
                size = date = ""
            low = n.lower()
            tag = "map" if low.endswith(".svmap") else "sd" if low.endswith(".sdata") else \
                "txt" if low.endswith(TEXT_EXT) else ""
            text = n
            if tag == "map" and n[:-6].isdigit():
                try:
                    from .. import mapnames
                    nm = mapnames.names(self.app.st.get("s")).get(int(n[:-6]))
                    text = "%s   — %s" % (n, nm) if nm else n
                except Exception:  # noqa
                    pass
            it = self.tv.insert(node, "end", text=text, values=(size, date), tags=(tag,))
            self.paths[it] = p

    def open(self):
        node = self.tv.focus()
        if node in getattr(self, "db_items", ()):
            self.open_db()
            return
        if node in getattr(self, "client_items", {}):
            try:
                self.open_client(self.client_items[node])
            except Exception as e:  # noqa
                messagebox.showerror(tr("sv_server"), "%s: %s" % (type(e).__name__, e), parent=self.w)
            return
        p = self.paths.get(node)
        if not p or os.path.isdir(p):
            return
        low = p.lower()
        self.refresh_client()
        sah = self.app.st.get("s") if self.app.st.get("sah") and not self.app.st.get("patch") else None
        self.w.config(cursor="watch")
        self.w.update_idletasks()
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
            if low.endswith(".svmap"):
                if sah is None and not messagebox.askyesno(tr("sv_title"), tr("sv_noclient_ask"), parent=self.w):
                    return
                SvmapEditor(self.app.root, os.path.basename(p), raw, save_svmap_file(p), sah, disk_path=p)
            elif low.endswith(".sdata"):
                from .sdata_editor import SDataEditor
                SDataEditor(self.app.root, os.path.basename(p), raw, save_file_with_bak(p), sah, origin="server")
            elif low.endswith(".ini") and __import__("sahtool.gui.srvini_editors",
                                                     fromlist=["x"]).open_special(self.app, p):
                pass
            elif low.endswith(TEXT_EXT) or b"\0" not in raw[:4096]:
                TextEditor(self.app.root, p, raw)
            else:
                messagebox.showinfo(tr("sv_server"), tr("sv_cant_open", os.path.basename(p)), parent=self.w)
        except Exception as e:  # noqa
            messagebox.showerror(tr("sv_server"), "%s: %s" % (type(e).__name__, e), parent=self.w)
        finally:
            self.w.config(cursor="")

    def find_server(self, name):
        """Archivo del servidor con ese nombre (en PSM_Client\\Bin\\Data o subcarpetas) o None."""
        folder = self.folder.get().strip()
        if not os.path.isdir(folder):
            return None
        root = self.data_root(folder)
        low = name.lower()
        best = None
        for dp, _dn, fns in os.walk(root):
            for fn in fns:
                if fn.lower() == low:
                    p = os.path.join(dp, fn)
                    if best is None or p.count(os.sep) < best.count(os.sep):
                        best = p
        return best

    def compare(self):
        """Comparar el .SData elegido (del servidor o de los Shortcuts del cliente) con su par del otro lado."""
        node = self.tv.focus()
        if self.client_sah() is None:
            messagebox.showinfo(tr("cmp_title"), tr("sv_noclient"), parent=self.w)
            return
        if node in getattr(self, "client_items", {}):
            name = self.client_items[node]
            srv = self.find_server(name)
        else:
            srv = self.paths.get(node)
            name = os.path.basename(srv) if srv else None
        if not name or not name.lower().endswith(".sdata"):
            messagebox.showinfo(tr("cmp_title"), tr("cmp_pick"), parent=self.w)
            return
        if not srv or not os.path.isfile(srv):
            messagebox.showinfo(tr("cmp_title"), tr("cmp_no_server", name), parent=self.w)
            return
        if self.find_client(name) is None:
            messagebox.showinfo(tr("cmp_title"), tr("cmp_no_client", name), parent=self.w)
            return
        from .comparedlg import CompareDialog
        try:
            CompareDialog(self, srv, name)
        except Exception as e:  # noqa
            messagebox.showerror(tr("cmp_title"), "%s: %s" % (type(e).__name__, e), parent=self.w)

    def open_db(self):
        from .dbbrowser import DbBrowser
        DbBrowser(self.app.root)


class TextEditor:
    """Editor de texto simple para los .ini / .lua / .txt del servidor (mantiene la codificacion)."""

    def __init__(self, root, path, raw):
        self.path = path
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            self.enc = "utf-16"
        elif raw.startswith(b"\xef\xbb\xbf"):
            self.enc = "utf-8-sig"
        else:
            try:
                raw.decode("utf-8")
                self.enc = "utf-8"
            except UnicodeDecodeError:
                self.enc = "cp1252"
        self.crlf = b"\r\n" in raw
        w = self.w = tk.Toplevel(root)
        w.title("%s - %s" % (os.path.basename(path), tr("sv_text")))
        w.geometry("900x640")
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=6, pady=6)
        tk.Button(bar, text=tr("sv_save"), font=("MS Sans Serif", 9, "bold"), command=self.save).pack(side="left")
        tk.Label(bar, text="%s  \u00b7  %s" % (path, self.enc), fg="#555").pack(side="left", padx=10)
        fr = tk.Frame(w)
        fr.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.t = tk.Text(fr, wrap="none", font=("Courier New", 10), undo=True)
        ys = ttk.Scrollbar(fr, orient="vertical", command=self.t.yview)
        xs = ttk.Scrollbar(fr, orient="horizontal", command=self.t.xview)
        self.t.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        xs.pack(side="bottom", fill="x")
        ys.pack(side="right", fill="y")
        self.t.pack(fill="both", expand=True)
        self.t.insert("1.0", raw.decode(self.enc, errors="replace").replace("\r\n", "\n"))
        self.t.edit_modified(False)
        w.bind("<Control-s>", lambda _e: self.save())
        w.protocol("WM_DELETE_WINDOW", self.close)

    def save(self):
        text = self.t.get("1.0", "end-1c")
        if self.crlf:
            text = text.replace("\n", "\r\n")
        save_svmap_file(self.path)(text.encode(self.enc, errors="replace"))
        self.t.edit_modified(False)
        messagebox.showinfo(tr("sv_text"), tr("sd_saved_to", self.path), parent=self.w)

    def close(self):
        if self.t.edit_modified() and not messagebox.askyesno(tr("sv_text"), tr("sd_close_unsaved"), parent=self.w):
            return
        self.w.destroy()


def _load_cfg():
    try:
        with open(CFG, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa
        return {}


def _save_cfg(d):
    try:
        cfg = _load_cfg()
        cfg.update(d)
        with open(CFG, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh)
    except Exception:  # noqa
        pass


__all__ = ["SvmapEditor", "ServerBrowser", "_f"]


class ServerVersions:
    """Versiones de un archivo del servidor (historial\\servidor): ver que cambio (SData) y volver a una."""

    def __init__(self, parent, path):
        from . import history
        self.path = path
        self.name = os.path.basename(path)
        w = self.w = tk.Toplevel(parent)
        w.title("%s — %s" % (tr("hv_title"), self.name))
        w.geometry("640x420")
        tk.Label(w, text=tr("hv_srv_hint", path), justify="left", anchor="w", wraplength=610, fg="#555").pack(
            fill="x", padx=10, pady=(8, 4))
        self.t = ttk.Treeview(w, columns=("d", "s"), show="headings", selectmode="browse")
        self.t.heading("d", text=tr("cr_date"), anchor="w")
        self.t.heading("s", text=tr("sv_size"), anchor="e")
        self.t.column("d", width=380)
        self.t.column("s", width=120, anchor="e")
        self.t.pack(fill="both", expand=True, padx=10)
        self.vers = history.versions(self.name, "server")
        for i, (_p, when, size) in enumerate(self.vers):
            self.t.insert("", "end", iid=str(i), values=(when, _human(size)))
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("hv_srv_diff"), command=self.diff,
                  state="normal" if self.name.lower().endswith(".sdata") else "disabled").pack(side="left")
        tk.Button(bar, text=tr("hv_srv_restore"), command=self.restore).pack(side="left", padx=6)
        tk.Button(bar, text=tr("gm_res_close"), width=10, command=w.destroy).pack(side="right")
        if not self.vers:
            self.t.insert("", "end", iid="none", values=(tr("hv_srv_none"), ""))

    def chosen(self):
        sel = self.t.selection()
        return self.vers[int(sel[0])] if sel and sel[0] != "none" else None

    def diff(self):
        from .history import diff_docs
        from .tools import ResultsWindow
        from ..sdata.formats import SDataDoc
        v = self.chosen()
        if v is None:
            return
        try:
            with open(v[0], "rb") as fh:
                old = SDataDoc(self.name, fh.read())
            with open(self.path, "rb") as fh:
                cur = SDataDoc(self.name, fh.read())
            rows = diff_docs(old, cur)
        except Exception as e:  # noqa
            messagebox.showerror(tr("hv_title"), str(e), parent=self.w)
            return
        ResultsWindow(self.w, "%s — %s" % (self.name, v[1]),
                      [(tr("hv_table"), 110), (tr("hv_rowno"), 60), (tr("tl_col_name"), 200), (tr("hv_col"), 140),
                       (tr("hv_srv_then"), 200), (tr("hv_srv_now"), 200)], rows, info=tr("hv_srv_diff_info", len(rows)))

    def restore(self):
        v = self.chosen()
        if v is None or not messagebox.askyesno(tr("hv_title"), tr("hv_srv_restore_q", self.name, v[1]), parent=self.w):
            return
        with open(v[0], "rb") as fh:
            data = fh.read()
        if os.path.exists(self.path):
            with open(self.path, "rb") as fh:
                keep_version(self.path, fh.read())          # lo de ahora tambien queda
        save_svmap_file(self.path)(data)
        messagebox.showinfo(tr("hv_title"), tr("hv_srv_restored", self.name), parent=self.w)
        self.w.destroy()
