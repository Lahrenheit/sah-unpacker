# -*- coding: utf-8 -*-
"""Detalles del .exe (clic derecho > Propiedades > Detalles), los mismos para SAH_Unpacker_Tool.exe y
ShaiyaUpdater.exe: version (APP_VER), "Lahrenheit" y el enlace del repositorio.

build_exe.bat lo usa asi:   python -m sahtool.version_info version_info.txt
y despues PyInstaller ... --version-file version_info.txt  (en los dos .exe)."""
import re
import sys

from . import APP_NAME, APP_VER, APP_AUTHOR, REPO_URL

PRODUCT = APP_NAME + " + Shaiya Updater"


def numbers(ver=APP_VER):
    """'v1.0.19' -> (1, 0, 19, 0)."""
    n = [int(x) for x in re.findall(r"\d+", ver)][:4]
    return tuple(n + [0] * (4 - len(n)))


def text(ver=APP_VER):
    nums = numbers(ver)
    strings = [
        ("CompanyName", APP_AUTHOR),
        ("FileDescription", PRODUCT),
        ("FileVersion", ver),
        ("InternalName", "sah-unpacker"),
        ("LegalCopyright", "%s - %s" % (APP_AUTHOR, REPO_URL)),
        ("ProductName", PRODUCT),
        ("ProductVersion", ver),
        ("Comments", REPO_URL),
    ]
    body = ",\n".join("        StringStruct(%r, %r)" % kv for kv in strings)
    return """# UTF-8
# Generado por sahtool/version_info.py (no editar a mano: cambiar APP_VER en sahtool/__init__.py)
VSVersionInfo(
  ffi=FixedFileInfo(filevers=%(n)r, prodvers=%(n)r, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1,
                    subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
%(body)s])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""" % {"n": nums, "body": body}


def write(path="version_info.txt"):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text())
    return path


if __name__ == "__main__":
    print(write(sys.argv[1] if len(sys.argv) > 1 else "version_info.txt"))
