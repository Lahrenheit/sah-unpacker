# -*- coding: utf-8 -*-
"""Borrar un NPC del NpcQuest.SData sin romper la numeracion.

El servidor numera los NPC de cada tipo por su lugar en la lista (Data Studio): si se borra uno del medio, todos los
que siguen quedan con otro numero y los mapas, misiones y la casa del gremio apuntan a otro NPC. En vez de eso:

  - el ultimo NPC de ese tipo pasa al lugar del borrado (con su numero) y la lista queda un lugar mas corta;
  - las misiones que empezaban / terminaban en el ultimo pasan a su numero nuevo; las del borrado quedan sin NPC;
  - en los .svmap del servidor se saca el NPC borrado y el ultimo pasa a su numero nuevo;
  - en GuildHouse.ini lo mismo con los numeros de los NPC de ese tipo;
  - se hace lo mismo en el otro NpcQuest.SData (cliente <-> servidor), cada uno con su cifrado."""
import os

from ..i18n import tr

QUEST_KEYS = (("StartNpcType", "StartNpcId"), ("EndNpcType", "EndNpcId"))


def _npc_table(doc, title):
    return next((t for t in doc.tables if getattr(t, "title", "") == title), None)


def move_last(doc, title, idx):
    """Aplica el cambio en un NpcQuest (documento). Devuelve (tipo, numero borrado, numero del ultimo, misiones sin
    NPC). Si el borrado es el ultimo, solo se quita."""
    t = _npc_table(doc, title)
    if t is None or not 0 <= idx < len(t.rows):
        raise ValueError("NpcQuest: %s" % title)
    meta, gone = t.rows[idx]
    _lm, last = t.rows[-1]
    ntype, gid, lid = gone.get("NpcType"), gone.get("NpcTypeId"), last.get("NpcTypeId")
    lst = meta.get("list")
    if lst is None:
        raise ValueError("NpcQuest: %s" % title)
    if last is gone:
        lst.remove(gone)
    else:
        last["NpcTypeId"] = gid
        k = next(i for i, r in enumerate(lst) if r is gone)
        lst.remove(last)
        lst[k] = last
    lost = []
    q = _npc_table(doc, "Quests")
    for _m, r in (q.rows if q is not None else []):
        for a, b in QUEST_KEYS:
            if r.get(a) == ntype and r.get(b) == gid:
                r[b] = 0
                r[a] = 0
                lost.append(r)
            elif r.get(a) == ntype and r.get(b) == lid and last is not gone:
                r[b] = gid
    doc.rebuild_tables()
    return ntype, gid, lid, lost


def fix_svmap(sv, ntype, gid, lid):
    """Saca el NPC (ntype, gid) y pasa (ntype, lid) a gid. Devuelve cuantos cambios."""
    n = 0
    keep = []
    for it in sv.npcs:
        if it.get("Type") == ntype and it.get("TypeId") == gid:
            n += 1
            continue
        if it.get("Type") == ntype and it.get("TypeId") == lid and lid != gid:
            it["TypeId"] = gid
            n += 1
        keep.append(it)
    sv.npcs[:] = keep
    return n


def fix_guildhouse(text, ntype, gid, lid):
    """GuildHouse.ini: gatekeeperN = numero de Gate-Keeper (tipo 2), shopweapon/shopdefen/shopgeneralN = mercader
    (tipo 1). Devuelve (texto nuevo, cambios, avisos)."""
    import re
    keys = {"gatekeeper": 2, "shopweapon": 1, "shopdefen": 1, "shopgeneral": 1}
    out, n, warn = [], 0, []
    for line in text.splitlines(True):
        m = re.match(r"^(\s*)([A-Za-z]+)(\d+)(\s*=\s*)(\d+)(.*)$", line.rstrip("\r\n"))
        if m and keys.get(m.group(2).lower()) == ntype:
            v = int(m.group(5))
            end = line[len(line.rstrip("\r\n")):]
            if v == gid:
                warn.append(m.group(2) + m.group(3))
            elif v == lid and lid != gid:
                line = "%s%s%s%s%d%s%s" % (m.group(1), m.group(2), m.group(3), m.group(4), gid, m.group(6), end)
                n += 1
        out.append(line)
    return "".join(out), n, warn


def run(editor, title, idx):
    """Desde el editor del NpcQuest.SData (cliente o servidor): cambia el documento abierto (se guarda como siempre)
    y guarda solo el otro NpcQuest, los .svmap y GuildHouse.ini. Devuelve el texto del resumen."""
    from copy import deepcopy
    from ..sdata.formats import SDataDoc
    from .tools import _server_file, _entry_of
    from . import sdata_editor
    t = _npc_table(editor.doc, title)
    gone = t.rows[idx][1]
    name = str(getattr(gone.get("Name"), "text", gone.get("Name", ""))).strip()
    bk = Backup(name)
    srv0 = _server_file("NpcQuest.SData")
    if editor.origin == "client":
        bk.sah("Npc\\NpcQuest.SData", editor.doc.to_bytes())
        if srv0:
            bk.disk(srv0)
    else:
        if srv0:
            bk.disk(srv0, editor.doc.to_bytes())
        app0 = sdata_editor.APP
        if app0 is not None and app0.st.get("s") is not None:
            e0 = _entry_of(app0.st["s"], "Npc\\NpcQuest.SData")
            if e0 is not None:
                from ..imaging import read_entry
                bk.sah("Npc\\NpcQuest.SData", read_entry(app0.st["s"], e0, 1 << 30))
    editor.push_doc(editor.snapshot())
    ntype, gid, lid, lost = move_last(editor.doc, title, idx)
    editor.modified.add("del")
    editor.fill_all()
    lines = [tr("nd2_main", name, ntype, gid, lid)]
    if lost:
        lines.append(tr("nd2_lost", len(lost)))
    app = sdata_editor.APP
    # el otro NpcQuest
    srv = _server_file("NpcQuest.SData")
    if editor.origin == "client" and srv:
        try:
            with open(srv, "rb") as fh:
                other = SDataDoc("NpcQuest.SData", fh.read())
            move_last(other, title, idx)
            from .svmap_editor import save_file_with_bak
            save_file_with_bak(srv)(other.to_bytes())
            lines.append(tr("nd2_other_srv"))
        except Exception as e:  # noqa
            lines.append(tr("nd2_other_err", e))
    elif editor.origin == "server" and app is not None and app.st.get("s") is not None:
        e = _entry_of(app.st["s"], "Npc\\NpcQuest.SData")
        if e is not None:
            from ..imaging import read_entry
            try:
                other = SDataDoc("NpcQuest.SData", read_entry(app.st["s"], e, 1 << 30))
                move_last(other, title, idx)
                sdata_editor.save_many_into_sah(app, [(e, other.to_bytes())], tr("nd2_title"))
                lines.append(tr("nd2_other_cli"))
            except Exception as ex:  # noqa
                lines.append(tr("nd2_other_err", ex))
    # mapas del servidor
    mapini = _server_file("Map.ini")
    if mapini:
        from ..svmap import Svmap
        from .svmap_editor import save_svmap_file
        d = os.path.join(os.path.dirname(mapini), "Map")
        changed = 0
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
            if not f.lower().endswith(".svmap"):
                continue
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                sv = Svmap(fh.read())
            before = deepcopy(sv.npcs)
            n = fix_svmap(sv, ntype, gid, lid)
            if n and sv.npcs != before:
                bk.disk(p)
                save_svmap_file(p)(sv.to_bytes())
                changed += 1
        lines.append(tr("nd2_maps", changed))
    gh = _server_file("GuildHouse.ini")
    if gh and ntype in (1, 2):
        from ..srvini import IniFile
        with open(gh, "rb") as fh:
            raw = fh.read()
        ini = IniFile(raw)
        text, n, warn = fix_guildhouse(ini.eol.join(ini.lines), ntype, gid, lid)
        if n:
            from .svmap_editor import save_file_with_bak
            bk.disk(gh, raw)
            ini.lines = text.split(ini.eol)
            ini.dirty = True
            save_file_with_bak(gh)(ini.to_bytes())
        lines.append(tr("nd2_gh", n))
        if warn:
            lines.append(tr("nd2_gh_warn", ", ".join(warn)))
    bk.close()
    lines.append(tr("nd2_save"))
    lines.append(tr("nd2_undo_hint"))
    return "\n".join(lines)


# ------------------------------------------------------------------ deshacer un borrado entero
def backups_dir():
    from .history import base_dir
    d = os.path.join(base_dir(), "npc_borrados")
    os.makedirs(d, exist_ok=True)
    return d


class Backup:
    """Copia de todo lo que toca un borrado (los dos NpcQuest, los .svmap y GuildHouse.ini) como estaba antes."""

    def __init__(self, name):
        import time
        self.dir = os.path.join(backups_dir(), time.strftime("%Y%m%d_%H%M%S"))
        k = 2
        while os.path.exists(self.dir):
            self.dir = os.path.join(backups_dir(), time.strftime("%Y%m%d_%H%M%S") + "_%d" % k)
            k += 1
        os.makedirs(self.dir)
        self.man = {"name": name, "when": time.strftime("%Y-%m-%d %H:%M"), "files": []}
        self.done = set()

    def _write(self, data):
        fn = "f%03d.bin" % len(self.man["files"])
        with open(os.path.join(self.dir, fn), "wb") as fh:
            fh.write(data)
        return fn

    def disk(self, path, data=None):
        if ("disk", path) in self.done:
            return
        self.done.add(("disk", path))
        if data is None:
            with open(path, "rb") as fh:
                data = fh.read()
        self.man["files"].append({"kind": "disk", "path": path, "bak": self._write(data)})

    def sah(self, entry, data):
        if ("sah", entry) in self.done:
            return
        self.done.add(("sah", entry))
        self.man["files"].append({"kind": "sah", "path": entry, "bak": self._write(data)})

    def close(self):
        import json
        with open(os.path.join(self.dir, "borrado.json"), "w", encoding="utf-8") as fh:
            json.dump(self.man, fh, ensure_ascii=False, indent=1)
        from . import journal
        journal.simple("npcdel", tr("nd2_title") + ": " + self.man["name"], folder=self.dir)


def list_backups():
    import json
    out = []
    d = backups_dir()
    for x in sorted(os.listdir(d), reverse=True):
        p = os.path.join(d, x, "borrado.json")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    m = json.load(fh)
                out.append((os.path.join(d, x), m))
            except (OSError, ValueError):
                pass
    return out


def restore(app, folder, man, after=None):
    """Deja todos los archivos como estaban antes del borrado. Los del disco se escriben ya; el NpcQuest del cliente
    se guarda en el data.sah (en segundo plano)."""
    sah_items = []
    n = 0
    for f in man["files"]:
        with open(os.path.join(folder, f["bak"]), "rb") as fh:
            data = fh.read()
        if f["kind"] == "disk":
            from .svmap_editor import save_file_with_bak
            save_file_with_bak(f["path"])(data)
            n += 1
        elif app is not None and app.st.get("s") is not None:
            from .tools import _entry_of
            e = _entry_of(app.st["s"], f["path"])
            if e is not None:
                sah_items.append((e, data))
    if sah_items:
        from .sdata_editor import save_many_into_sah
        save_many_into_sah(app, sah_items, tr("nd2_undo_title"), after=after)
    elif after is not None:
        after()
    return n + len(sah_items)


class UndoWindow:
    def __init__(self, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        w = self.w = tk.Toplevel(app.root)
        w.title(tr("nd2_undo_title"))
        w.geometry("760x380")
        tk.Label(w, text=tr("nd2_undo_win_hint"), fg="#555", anchor="w", justify="left", wraplength=720).pack(
            fill="x", padx=10, pady=(8, 4))
        self.tv = ttk.Treeview(w, columns=("when", "name", "files"), show="headings", height=12)
        for c, t, wd in (("when", tr("gfh_when"), 140), ("name", "NPC", 300), ("files", tr("nd2_files"), 260)):
            self.tv.heading(c, text=t, anchor="w")
            self.tv.column(c, width=wd, anchor="w", stretch=c == "files")
        self.tv.pack(fill="both", expand=True, padx=10)
        bar = tk.Frame(w)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Button(bar, text="↶ " + tr("nd2_undo_go"), command=self.go).pack(side="left")
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.items = list_backups()
        for i, (_f, m) in enumerate(self.items):
            self.tv.insert("", "end", iid=str(i), values=(m.get("when", ""), m.get("name", ""), ", ".join(
                os.path.basename(x["path"].replace("\\", "/")) for x in m.get("files", []))[:200]))

    def go(self):
        from tkinter import messagebox
        sel = self.tv.selection()
        if not sel:
            return
        folder, man = self.items[int(sel[0])]
        if not messagebox.askyesno(self.w.title(), tr("nd2_undo_q", len(man["files"]), man.get("name", "")),
                                   parent=self.w, icon="warning"):
            return
        root = self.app.root
        title = self.w.title()
        n = restore(self.app, folder, man, after=lambda _t=None: messagebox.showinfo(title, tr("nd2_undone"),
                                                                                       parent=root))
        if not n:
            messagebox.showinfo(title, tr("nd2_undo_none"), parent=self.w)
