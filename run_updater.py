#!/usr/bin/env python3
"""Lanzador del Shaiya Updater (y punto de entrada de ShaiyaUpdater.exe).
Va en la carpeta del cliente, junto a data.sah. La configuracion esta en ShaiyaUpdater.ini."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sahtool.updater.window import main  # noqa: E402

if __name__ == "__main__":
    main()
