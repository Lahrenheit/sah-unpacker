# -*- coding: utf-8 -*-
"""Copia completa de las bases de Shaiya (BACKUP DATABASE) a una carpeta del equipo del SQL Server, guardando
solo las ultimas N de cada base.

- Ahora: con la sesion de la base (la contrasena queda solo en memoria).
- Todos los dias a una hora, mientras el programa esta abierto (ver gui/scheduler).
- Tarea de Windows para la maquina del SQL Server: un .bat con sqlcmd (autenticacion de Windows, asi no se
  guarda ninguna contrasena) y el comando schtasks para programarlo; las viejas se borran por dias (forfiles).
La carpeta es la del equipo donde corre SQL Server (en tu caso la maquina virtual), no la de esta PC."""
import datetime
import os

DBS = ("PS_UserData", "PS_GameData", "PS_GameDefs", "PS_Billing", "PS_GameLog", "PS_ChatLog")


def _con():
    from . import dbsession
    con = dbsession.connect("master", timeout=30)
    try:
        con.autocommit = True                 # BACKUP no puede ir dentro de una transaccion
    except Exception:  # noqa
        pass
    return con


def default_dir():
    cur = _con().cursor()
    try:
        cur.execute("SELECT CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS nvarchar(400))")
        r = cur.fetchone()
        return (r[0] or "") if r else ""
    except Exception:  # noqa  (SQL Server viejo)
        return ""


def existing_dbs():
    cur = _con().cursor()
    cur.execute("SELECT name FROM sys.databases")
    have = {r[0].lower(): r[0] for r in cur.fetchall()}
    return [have[d.lower()] for d in DBS if d.lower() in have]


def _join(folder, name):
    sep = "/" if "/" in folder and "\\" not in folder else "\\"
    return folder.rstrip("\\/") + sep + name


def backup(dbs, folder, keep=7, progress=None, now=None):
    """Hace la copia de cada base. Devuelve [(base, ruta, ok, mensaje)]."""
    now = now or datetime.datetime.now()
    say = progress or (lambda *_a: None)
    con = _con()
    out = []
    stamp = now.strftime("%Y%m%d_%H%M")
    for db in dbs:
        path = _join(folder, "%s_%s.bak" % (db, stamp))
        say(db)
        cur = con.cursor()
        try:
            cur.execute("BACKUP DATABASE [%s] TO DISK = ? WITH INIT, CHECKSUM, NAME = ?" % db.replace("]", "]]"),
                        path, "%s %s (SAH Unpacker Tool)" % (db, stamp))
            while cur.nextset():              # pyodbc: hay que leer los mensajes para que termine
                pass
            out.append((db, path, True, ""))
        except Exception as e:  # noqa
            out.append((db, path, False, str(e).split("\n")[0][:300]))
    removed, err = prune(con, dbs, folder, keep)
    return out, removed, err


def prune(con, dbs, folder, keep):
    """Borra las copias viejas (mas de keep por base) con xp_dirtree / xp_delete_file. Devuelve (borradas, error)."""
    if not keep or keep < 1:
        return 0, ""
    cur = con.cursor()
    try:
        cur.execute("EXEC master.sys.xp_dirtree ?, 1, 1", folder)
        files = [r[0] for r in cur.fetchall() if len(r) > 2 and r[2] == 1]
    except Exception as e:  # noqa
        return 0, str(e).split("\n")[0][:200]
    n = 0
    for db in dbs:
        mine = sorted(f for f in files if f.lower().startswith(db.lower() + "_") and f.lower().endswith(".bak"))
        for f in mine[:-keep]:
            try:
                cur.execute("EXEC master.sys.xp_delete_file 0, ?", _join(folder, f))
                while cur.nextset():
                    pass
                n += 1
            except Exception as e:  # noqa
                return n, str(e).split("\n")[0][:200]
    return n, ""


def windows_task(out_dir, server, dbs, folder, keep_days=7, time="04:00"):
    """Escribe backup_shaiya.sql, backup_shaiya.bat y LEEME.txt en out_dir. Devuelve la ruta del .bat."""
    os.makedirs(out_dir, exist_ok=True)
    lines = ["-- Copia completa de las bases de Shaiya (SAH Unpacker Tool)",
             "SET NOCOUNT ON;",
             "DECLARE @d nvarchar(20) = CONVERT(nvarchar(8), GETDATE(), 112) + N'_' + "
             "REPLACE(CONVERT(nvarchar(5), GETDATE(), 108), N':', N'');",
             "DECLARE @p nvarchar(400);"]
    for db in dbs:
        lines.append("SET @p = N'%s' + @d + N'.bak';" % _join(folder, db + "_").replace("'", "''"))
        lines.append("BACKUP DATABASE [%s] TO DISK = @p WITH INIT, CHECKSUM;" % db)
    sql_path = os.path.join(out_dir, "backup_shaiya.sql")
    with open(sql_path, "w", encoding="utf-8-sig") as fh:
        fh.write("\n".join(lines) + "\n")
    bat = ["@echo off", "rem Copia de las bases de Shaiya. Programar con el comando de LEEME.txt",
           'echo %date% %time% >> "%~dp0backup_shaiya.log"',
           'sqlcmd -S "%s" -E -b -i "%%~dp0backup_shaiya.sql" >> "%%~dp0backup_shaiya.log" 2>&1' % server]
    for db in dbs:
        bat.append('forfiles /p "%s" /m %s_*.bak /d -%d /c "cmd /c del @path" >nul 2>&1'
                   % (folder.rstrip("\\"), db, int(keep_days)))
    bat_path = os.path.join(out_dir, "backup_shaiya.bat")
    with open(bat_path, "w", encoding="cp1252", newline="\r\n") as fh:
        fh.write("\n".join(bat) + "\n")
    from .i18n import tr
    readme = tr("fb_readme", folder, keep_days, time, time, server, os.path.dirname(bat_path))
    with open(os.path.join(out_dir, "LEEME.txt"), "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write(readme.replace("\r\n", "\n") + "\n")
    return bat_path


def schtasks_cmd(bat_path, time="04:00"):
    return 'schtasks /Create /SC DAILY /ST %s /TN "Shaiya - copia de la base" /TR "\\"%s\\"" /RL HIGHEST /F' % (
        time, bat_path)


# ------------------------------------------------------------------ probar las copias
def latest_backups(dbs=DBS):
    """{base: (ruta, fecha de fin)} de la ultima copia completa de cada base segun msdb (donde quedo el .bak)."""
    cur = _con().cursor()
    cur.execute("SELECT s.database_name, m.physical_device_name, s.backup_finish_date FROM msdb.dbo.backupset s "
                "JOIN msdb.dbo.backupmediafamily m ON m.media_set_id = s.media_set_id WHERE s.type = 'D' "
                "ORDER BY s.backup_finish_date DESC")
    out = {}
    want = {d.lower() for d in dbs}
    for name, path, when in cur.fetchall():
        if name and name.lower() in want and name not in out:
            out[name] = (path, when)
    return out


def verify(path):
    """RESTORE VERIFYONLY: (ok, mensaje). Lee el .bak entero y revisa la suma de control (no cambia nada)."""
    cur = _con().cursor()
    try:
        cur.execute("RESTORE VERIFYONLY FROM DISK = ? WITH CHECKSUM", path)
        while cur.nextset():
            pass
        return True, ""
    except Exception as e:  # noqa
        msg = str(e).split("\n")[0][:300]
        if "checksum" in msg.lower() and ("not" in msg.lower() or "no " in msg.lower()):
            try:                              # copias hechas sin CHECKSUM: verificar igual
                cur.execute("RESTORE VERIFYONLY FROM DISK = ?", path)
                while cur.nextset():
                    pass
                return True, "sin CHECKSUM"
            except Exception as e2:  # noqa
                return False, str(e2).split("\n")[0][:300]
        return False, msg


def test_restore(db, path, progress=None):
    """Restaura la copia como <base>_prueba (archivos nuevos en la carpeta de datos del SQL Server), cuenta tablas y
    filas, y la borra. Devuelve (ok, tablas, filas, mensaje). No toca la base original."""
    say = progress or (lambda *_a: None)
    con = _con()
    cur = con.cursor()
    test = "%s_prueba" % db
    qt = "[%s]" % test.replace("]", "]]")
    try:
        cur.execute("SELECT CAST(SERVERPROPERTY('InstanceDefaultDataPath') AS nvarchar(400)), "
                    "CAST(SERVERPROPERTY('InstanceDefaultLogPath') AS nvarchar(400))")
        data_dir, log_dir = cur.fetchone()
        cur.execute("RESTORE FILELISTONLY FROM DISK = ?", path)
        files = cur.fetchall()
        while cur.nextset():
            pass
        moves, args = [], []
        for i, f in enumerate(files):
            logical, kind = f[0], (f[2] or "D")
            folder = (log_dir if kind == "L" else data_dir) or data_dir or ""
            moves.append("MOVE ? TO ?")
            args += [logical, _join(folder, "%s_%d%s" % (test, i, ".ldf" if kind == "L" else ".mdf"))]
        cur.execute("IF DB_ID(?) IS NOT NULL BEGIN ALTER DATABASE %s SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
                    "DROP DATABASE %s END" % (qt, qt), test)
        while cur.nextset():
            pass
        say(test)
        cur.execute("RESTORE DATABASE %s FROM DISK = ? WITH %s, RECOVERY, STATS = 50" % (qt, ", ".join(moves)),
                    path, *args)
        while cur.nextset():
            pass
        cur.execute("SELECT COUNT(DISTINCT p.object_id), ISNULL(SUM(p.rows), 0) FROM %s.sys.partitions p "
                    "JOIN %s.sys.tables t ON t.object_id = p.object_id WHERE p.index_id IN (0, 1)" % (qt, qt))
        tables, rows = cur.fetchone()
        return True, int(tables or 0), int(rows or 0), ""
    except Exception as e:  # noqa
        return False, 0, 0, str(e).split("\n")[0][:300]
    finally:
        try:
            cur.execute("IF DB_ID(?) IS NOT NULL BEGIN ALTER DATABASE %s SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
                        "DROP DATABASE %s END" % (qt, qt), test)
            while cur.nextset():
                pass
        except Exception:  # noqa
            pass


def save_result(results):
    """Anota la ultima verificacion (para la Revision rapida)."""
    import json
    import time
    from .gui.history import base_dir
    p = os.path.join(base_dir(), "copias_verificadas.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "results": results}, fh, ensure_ascii=False, indent=1)


def last_result():
    import json
    from .gui.history import base_dir
    try:
        with open(os.path.join(base_dir(), "copias_verificadas.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None
