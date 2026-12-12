# -*- coding: utf-8 -*-
"""Utilidades de ventana: abrir enlaces e icono (.ico junto al programa o dentro del .exe)."""
import os
import sys
import webbrowser   # import explicito: PyInstaller lo incluye en el .exe


def open_url(url):
    try:
        if webbrowser.open(url):
            return True
    except Exception:  # noqa
        pass
    try:
        os.startfile(url)      # noqa
        return True
    except Exception:  # noqa
        return False


def _find_ico():
    here = os.path.dirname(os.path.abspath(__file__))
    bases = []
    for b in (getattr(sys, "_MEIPASS", None), os.path.dirname(os.path.abspath(sys.argv[0] or ".")),
              os.path.dirname(os.path.dirname(here))):
        if b:
            bases += [os.path.join(b, "icon"), b]     # primero la carpeta "icon"
    for b in bases:
        if b and os.path.isdir(b):
            for f in sorted(os.listdir(b)):
                if f.lower().endswith(".ico"):
                    return os.path.join(b, f)
    return None


def _icon_from_exe(root):
    import ctypes
    from ctypes import wintypes
    root.update_idletasks()
    large, small = wintypes.HICON(), wintypes.HICON()
    shell32, user32 = ctypes.windll.shell32, ctypes.windll.user32
    shell32.ExtractIconExW.argtypes = [wintypes.LPCWSTR, ctypes.c_int,
                                       ctypes.POINTER(wintypes.HICON),
                                       ctypes.POINTER(wintypes.HICON), wintypes.UINT]
    if shell32.ExtractIconExW(sys.executable, 0, ctypes.byref(large), ctypes.byref(small), 1) < 1:
        return False
    user32.GetParent.restype = wintypes.HWND
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
    if large.value:
        user32.SendMessageW(hwnd, 0x80, 1, large.value)
    if small.value:
        user32.SendMessageW(hwnd, 0x80, 0, small.value)
    return bool(large.value or small.value)


def set_app_icon(root):
    ico = _find_ico()
    if ico:
        try:
            root.iconbitmap(default=ico)
            return True
        except Exception:  # noqa
            pass
    if os.name == "nt" and getattr(sys, "frozen", False):
        try:
            return _icon_from_exe(root)
        except Exception:  # noqa
            pass
    return False
