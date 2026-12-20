# -*- coding: utf-8 -*-
"""Servidor de parches (lo abre servidor_web.bat): como "python -m http.server", pero acepta Range,
asi el updater puede seguir una descarga cortada desde donde iba.

Uso: python servidor_web.py [puerto] [--online] [--sql SERVIDOR]   (sirve la carpeta donde esta este archivo)

  --online      publica /status.json con los jugadores conectados ({"online": 23, "time": "..."}); el
                ShaiyaUpdater lo muestra al lado de ONLINE. Se cuenta cada 60 s con sqlcmd (viene con SQL Server)
                y la cuenta de Windows (-E): no hace falta guardar ninguna contrasena.
  --sql X       servidor SQL para --online (por defecto "." = esta PC)."""
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import time

STATUS = {"data": None}
ONLINE_SQL = ("SET NOCOUNT ON; SELECT COUNT(*) FROM [PS_GameData].[dbo].[Chars] WHERE [LoginStatus] = 1 "
              "AND [Del] = 0")


def count_online(server="."):
    """Personajes conectados segun la base, o None si no se pudo (sin sqlcmd, sin permiso...)."""
    try:
        out = subprocess.run(["sqlcmd", "-S", server, "-E", "-h", "-1", "-W", "-Q", ONLINE_SQL],
                             capture_output=True, text=True, timeout=20,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        for line in out.splitlines():
            if line.strip().isdigit():
                return int(line.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def status_loop(server, every=60):
    while True:
        n = count_online(server)
        STATUS["data"] = None if n is None else json.dumps(
            {"online": n, "time": time.strftime("%Y-%m-%d %H:%M:%S")}).encode("ascii")
        time.sleep(every)


class Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        if self.path.split("?", 1)[0] == "/status.json" and STATUS["data"] is not None:
            import io
            data = STATUS["data"]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            return io.BytesIO(data)
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        m = re.match(r"bytes=(\d+)-$", rng or "")
        if not m or not os.path.isfile(path):
            return super().send_head()
        start, size = int(m.group(1)), os.path.getsize(path)
        if start >= size:
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % size)
            self.end_headers()
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Length", str(size - start))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, size - 1, size))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        return f


if __name__ == "__main__":
    args = sys.argv[1:]
    port = int(args[0]) if args and args[0].isdigit() else 80
    here = os.path.dirname(os.path.abspath(__file__))
    if "--online" in args:
        sql = args[args.index("--sql") + 1] if "--sql" in args and args.index("--sql") + 1 < len(args) else "."
        threading.Thread(target=status_loop, args=(sql,), daemon=True).start()
        print("Jugadores conectados en /status.json (SQL: %s, cada 60 s)" % sql)
    srv = http.server.ThreadingHTTPServer(("", port), functools.partial(Handler, directory=here))
    print("Sirviendo %s en el puerto %d (Ctrl+C para cerrar)" % (here, port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
