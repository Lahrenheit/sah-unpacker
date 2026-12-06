#!/usr/bin/env python3
"""Lanzador de SAH Unpacker Tool (y punto de entrada para el .exe con PyInstaller).
Doble clic o: python run_sah_tool.py [data.sah | comando ...]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SAH_TOOL_PORTABLE", "1")      # configuracion en la carpeta config al lado del .exe

from sahtool.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv))
