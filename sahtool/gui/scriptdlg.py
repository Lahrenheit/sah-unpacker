# -*- coding: utf-8 -*-
"""Ventana para un script SQL ya armado (arma nueva, monstruo nuevo...): verlo, guardarlo como .sql, copiarlo o
ejecutarlo en el SQL Server con el mismo dialogo de conexion que "Generar SQL"."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..i18n import tr
from .sqldlg import SqlDialog


class ScriptDialog(SqlDialog):
    def __init__(self, parent, title, script, filename="script.sql", note=""):
        self.script, self.filename = script, filename
        w = self.w = tk.Toplevel(parent)
        w.title(title)
        w.geometry("860x560")
        self.mode = tk.StringVar(value="upsert")          # SqlDialog.exec_dialog pregunta por la copia solo en replace
        if note:
            tk.Label(w, text=note, anchor="w", justify="left", fg="#555", wraplength=820).pack(
                fill="x", padx=10, pady=(10, 4))
        self.text = tk.Text(w, wrap="none", font=("Courier New", 9))
        ys = ttk.Scrollbar(w, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=ys.set)
        bar = tk.Frame(w)
        bar.pack(side="bottom", fill="x", padx=10, pady=8)
        tk.Button(bar, text=tr("sq_save"), command=self.save, font=("MS Sans Serif", 9, "bold")).pack(side="left")
        tk.Button(bar, text=tr("sq_copy"), command=self.copy).pack(side="left", padx=6)
        tk.Button(bar, text=tr("sq_exec"), command=self.exec_dialog).pack(side="left", padx=(18, 0))
        tk.Button(bar, text=tr("gm_res_close"), command=w.destroy).pack(side="right")
        self.info = tk.Label(w, anchor="w", fg="#555", justify="left", wraplength=820, text=tr("sq_hint"))
        self.info.pack(side="bottom", fill="x", padx=10)
        ys.pack(side="right", fill="y", padx=(0, 10))
        self.text.pack(fill="both", expand=True, padx=(10, 0))
        self.text.insert("1.0", script)

    def refresh(self):
        pass

    def save(self):
        p = filedialog.asksaveasfilename(parent=self.w, defaultextension=".sql", initialfile=self.filename,
                                         filetypes=[("SQL", "*.sql")])
        if p:
            with open(p, "w", encoding="utf-8-sig", newline="\r\n") as fh:
                fh.write(self.script)
            messagebox.showinfo(self.w.title(), tr("sd_saved_to", p), parent=self.w)
