# -*- coding: utf-8 -*-
"""Vista previa del cartel (tooltip) de un item como se ve en el juego: icono, nombre con su color (ReqDex), nivel,
facción y clases, ataque / defensa, bonus, ranuras, precio y la descripción con sus códigos de color {cN}...{/c} y
saltos \\n ya aplicados. Se actualiza solo mientras está abierta y cambiás la fila en el editor."""
import base64
import re
import tkinter as tk

from ..i18n import tr
from ..sdata.schema import show
from ..sdata import views
from .itemform import NAME_COLORS, ELEMENTS, ATTACK_SPEED, profile, RESTRICT

# colores de {cN} en las descripciones (los del juego son parecidos a los del nombre)
CODE_COLORS = {0: "#ffffff", 1: "#80ffff", 2: "#5aa0ff", 3: "#00ff40", 4: "#ffff00", 5: "#ff9020", 6: "#c8c8ff",
               7: "#ff00ff", 8: "#a060ff", 9: "#ff80ff"}
BG = "#15161a"


class ItemTooltip:
    def __init__(self, editor, row):
        self.ed, self.row = editor, row
        w = self.w = tk.Toplevel(editor.w)
        w.title(tr("tt_title"))
        w.transient(editor.w)
        w.configure(bg="#000000")
        frame = tk.Frame(w, bg=BG, highlightthickness=1, highlightbackground="#8a7a50", padx=10, pady=8)
        frame.pack(padx=6, pady=6)
        head = tk.Frame(frame, bg=BG)
        head.pack(fill="x")
        self.icon = tk.Label(head, bg=BG)
        self.icon.pack(side="left", padx=(0, 8))
        self.name = tk.Label(head, text="", bg=BG, font=("Segoe UI", 11, "bold"), anchor="w", justify="left")
        self.name.pack(side="left", fill="x")
        self.tx = tk.Text(frame, width=46, height=22, bg=BG, fg="#e8e8e8", relief="flat", wrap="word",
                          font=("Segoe UI", 9), highlightthickness=0, cursor="arrow")
        self.tx.pack(fill="both", expand=True, pady=(6, 0))
        for k, c in CODE_COLORS.items():
            self.tx.tag_configure("c%d" % k, foreground=c)
        self.tx.tag_configure("dim", foreground="#9a9a9a")
        self.tx.tag_configure("stat", foreground="#7fd0ff")
        self.tx.tag_configure("bad", foreground="#ff6060")
        tk.Label(w, text=tr("tt_hint"), bg="#000000", fg="#888", font=("Segoe UI", 8)).pack(pady=(0, 4))
        self.render()
        self._tick()

    def _tick(self):
        """Sigue a la fila elegida en el editor."""
        try:
            if not self.w.winfo_exists():
                return
            i, t, tv = self.ed.current()
            sel = tv.selection()
            if sel and self.ed.doc.kind == "Item":
                r = t.rows[int(sel[0])][1]
                if r is not self.row or getattr(self, "_sig", None) != self._signature(r):
                    self.row = r
                    self.render()
            self.w.after(500, self._tick)
        except (tk.TclError, IndexError, ValueError):
            pass

    @staticmethod
    def _signature(r):
        return tuple((k, show(v)) for k, v in r.items() if not isinstance(v, (list, dict)))

    def put(self, text, *tags):
        self.tx.insert("end", text, tags)

    def render(self):
        r = self.row
        self._sig = self._signature(r)
        tx = self.tx
        tx.config(state="normal")
        tx.delete("1.0", "end")
        g = lambda k, d=0: r.get(k, d)  # noqa: E731
        col = int(g("ReqDex") or 0) & 0xFF
        self.name.config(text=show(g("Name")).strip(), fg=NAME_COLORS[col][1] if col < len(NAME_COLORS)
                         else "#ffffff")
        try:
            png = self.ed.icons.item(g("ItemType"), g("Icon"), 48)
            self._img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii")) if png else None
            self.icon.config(image=self._img or "")
        except Exception:  # noqa
            self.icon.config(image="")
        kind = profile(g("ItemType"))
        # requisitos
        fac = g("Country", 6)
        side = "light" if fac in (0, 1, 2) else "dark" if fac in (3, 4, 5) else None
        names = views.CLASS_KEYS[side] if side else views.CLASS_KEYS["light"]
        cls = [tr(n) for f, n in zip(views.CLASS_FIELDS, names) if g(f)]
        if g("MinLevel"):
            self.put(tr("tt_level", g("MinLevel")) + "\n")
        if cls and len(cls) < 6:
            self.put(", ".join(cls) + "\n", "dim")
        if kind == "weapon":
            lo, hi = int(g("Attack")), int(g("Attack")) + int(g("AttackAdd"))
            self.put(tr("tt_attack", lo, hi) + "\n", "stat")
            sp = int(g("AttackTime") or 0)
            if 0 < sp < len(ATTACK_SPEED):
                self.put(tr("tt_speed", ATTACK_SPEED[sp]) + "\n")
            el = int(g("Attrib") or 0)
            if 0 < el < len(ELEMENTS):
                self.put(tr("tt_elem", ELEMENTS[el]) + "\n", "c5")
        elif kind in ("armor", "shield", "cape"):
            if g("Def"):
                self.put(tr("tt_def", g("Def")) + "\n", "stat")
            if g("Resist"):
                self.put(tr("tt_resist", g("Resist")) + "\n", "stat")
        bon = [(lab, g(k)) for lab, k in (("STR", "Str"), ("DEX", "Dex"), ("REC", "Rec"), ("INT", "Int"),
                                          ("WIS", "Wis"), ("LUC", "Luc"), ("HP", "Hp"), ("MP", "Mp"), ("SP", "Sp"))
               if g(k)]
        if bon and kind != "goods":
            self.put(" ".join("%s +%s" % b for b in bon) + "\n", "c3")
        if kind in ("weapon", "armor", "shield", "cape", "accessory") and g("Slot"):
            self.put(tr("tt_slots", g("Slot")) + "  " + "◇" * int(g("Slot")) + "\n", "dim")
        if g("Count", 1) and int(g("Count", 1)) > 1:
            self.put(tr("tt_stack", g("Count")) + "\n", "dim")
        if int(g("ReqOg") or 0) in (1, 2):
            self.put(RESTRICT[int(g("ReqOg"))] + "\n", "bad")
        self.put("\n")
        # descripcion con codigos de color
        desc = show(g("Description")).replace("\\n", "\n")
        pos = 0
        cur = ()
        for m in re.finditer(r"\{([cC])(\d)\}|\{/[cC]\}", desc):
            self.put(desc[pos:m.start()], *cur)
            cur = ("c%s" % m.group(2),) if m.group(2) is not None else ()
            pos = m.end()
        self.put(desc[pos:], *cur)
        self.put("\n\n")
        if g("BuyPrice") or g("SellPrice"):
            self.put(tr("tt_price", "{:,}".format(int(g("BuyPrice"))).replace(",", "."),
                        "{:,}".format(int(g("SellPrice"))).replace(",", ".")) + "\n", "c4")
        lines = int(tx.index("end-1c").split(".")[0])
        tx.config(height=min(30, max(8, lines + 1)), state="disabled")
