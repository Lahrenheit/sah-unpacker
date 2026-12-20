# -*- coding: utf-8 -*-
"""Visor 3D de modelos de Shaiya (.MON, .3DC, .3DO, .ITM, .MLT, .SMOD, .VANI, .3DE, .EFT).

La lectura de formatos y el render por software (numpy) son un port de GX Studio
(https://github.com/Spelunkern/GX-Studio, licencia BSD-3-Clause, ver licenses/), adaptado para
leer los archivos directamente desde data.sah/.saf y mostrarlos en tkinter sin Qt ni Pillow.
Agregado aca: mallas .3DC de EP6 (version 444, tres pesos por vertice) y camara libre.
"""
MODEL_EXT = (".mon", ".3dc", ".3do", ".itm", ".it2", ".mlt", ".smod", ".vani", ".3de", ".eft", ".dg", ".wtr",
             ".mani", ".mlx", ".alt", ".ani", ".pc", ".ef2", ".ef3")
