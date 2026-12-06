# -*- coding: utf-8 -*-
"""Diagnostico de la base: que tablas y columnas de las que usa el programa existen en tu SQL Server, y que
funciones van a andar completas, a medias o no. No lee datos de nadie: solo nombres de tablas y columnas
(INFORMATION_SCHEMA) y los permisos del usuario conectado."""
from .i18n import tr

GD, GF, UD = "PS_GameData", "PS_GameDefs", "PS_UserData"

# funcion -> [(tabla, columnas que hacen falta, columnas opcionales)]
REQS = (
    ("dc_f_gm", [((UD, "Users_Master"), ("UserUID", "UserID"), ("Status", "AdminLevel", "Point")),
                 ((GD, "Chars"), ("CharID", "CharName", "UserUID", "Level"), ("Family", "Job", "Map", "Del")),
                 ((GD, "CharItems"), ("CharID", "ItemID", "Bag", "Slot", "Count"), ("ItemUID", "Del"))]),
    ("dc_f_drops", [((GF, "MobItems"), ("MobID", "ItemOrder", "Grade", "DropRate"), ()),
                    ((GF, "Items"), ("ItemID", "Grade"), ()),
                    ((GF, "Mobs"), ("MobID",), ("MobName", "Level"))]),
    ("dc_f_push", [((GF, "Items"), ("ItemID",), ()), ((GF, "Skills"), ("SkillID", "SkillLevel"), ()),
                   ((GF, "ProductList"), ("ProductCode",), ())]),
    ("dc_f_economy", [((GF, "Items"), ("ItemID", "Buy", "Sell"), ())]),
    ("dc_f_exp", [((GF, "ExpDefs"), ("Level", "Grow", "Exp"), ()), ((GF, "Mobs"), ("MobID", "Level", "Exp"), ())]),
    ("dc_f_rate", [((GF, "MobItems"), ("MobID", "ItemOrder", "DropRate"), ()),
                   ((GF, "Mobs"), ("MobID", "Exp"), ("Money1", "Money2", "Level"))]),
    ("dc_f_report", [((GD, "Chars"), ("CharID", "CharName", "Level"),
                      ("Del", "LoginStatus", "RegDate", "LeaveDate", "Money", "Job", "Family")),
                     ((UD, "Users_Master"), (), ("JoinDate",)), ((GD, "UserStoredMoney"), (), ("Money",)),
                     ((GD, "CharItems"), ("ItemID",), ("Count", "Del"))]),
    ("dc_f_monitor", [((GD, "Chars"), (), ("LoginStatus",))]),
    ("dc_f_charbk", [((GD, "Chars"), ("CharID", "CharName", "UserUID"), ("LoginStatus",)),
                     ((GD, "CharItems"), ("CharID",), ("ItemUID",)), ((GD, "CharSkills"), (), ("CharID",)),
                     ((GD, "CharQuickSlots"), (), ("CharID",)), ((GD, "CharQuests"), (), ("CharID",)),
                     ((GD, "CharApplySkills"), (), ("CharID",)), ((GD, "CharSavePoint"), (), ("CharID",)),
                     ((GD, "UserStoredItems"), (), ("UserUID", "ItemUID")), ((GD, "UserStoredMoney"), (), ("UserUID",))]),
    ("dc_f_rank", [((GD, "Chars"), ("CharName", "Level"), ("K1", "Exp", "Del", "Job", "Family")),
                   ((GD, "Guilds"), (), ("GuildName", "GuildPoint", "TotalCount", "Del")),
                   ((UD, "Users_Master"), (), ("Admin", "AdminLevel", "Status"))]),
)

OK, PART, BAD = "ok", "part", "bad"


def run(gm):
    """[(funcion, estado, [detalles])] y permisos [(texto, ok)]."""
    out = []
    for key, reqs in REQS:
        state, det = OK, []
        for table, need, opt in reqs:
            cols = gm.cols(table)
            name = "%s.%s" % table
            if not cols:
                if need:
                    state = BAD
                    det.append(tr("dc_no_table", name))
                else:
                    state = PART if state == OK else state
                    det.append(tr("dc_no_table_opt", name))
                continue
            miss = [c for c in need if c.lower() not in cols]
            mopt = [c for c in opt if c.lower() not in cols]
            if miss:
                state = BAD
                det.append(tr("dc_missing", name, ", ".join(miss)))
            if mopt:
                state = PART if state == OK else state
                det.append(tr("dc_missing_opt", name, ", ".join(mopt)))
        out.append((key, state, det))
    perms = []
    try:
        sa = gm.q("SELECT IS_SRVROLEMEMBER('sysadmin')")[1][0][0]
        perms.append((tr("dc_sysadmin"), bool(sa)))
    except Exception:  # noqa
        sa = None
    if not sa:
        for db in (GD, GF, UD):
            try:
                v = gm.q("SELECT HAS_PERMS_BY_NAME(?, 'DATABASE', 'BACKUP DATABASE')", db)[1][0][0]
                perms.append((tr("dc_backup_perm", db), bool(v)))
            except Exception:  # noqa
                pass
    try:
        ver = gm.q("SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(40)), "
                   "CAST(SERVERPROPERTY('Edition') AS nvarchar(80))")[1][0]
        perms.insert(0, (tr("dc_version", ver[0], ver[1]), True))
    except Exception:  # noqa
        pass
    return out, perms


def report_text(res, perms):
    marks = {OK: "✔", PART: "~", BAD: "✘"}
    lines = [tr("dc_head"), ""]
    for txt, ok in perms:
        lines.append(("✔ " if ok else "✘ ") + txt)
    lines.append("")
    for key, state, det in res:
        lines.append("%s %s — %s" % (marks[state], tr(key), tr("dc_st_" + state)))
        lines += ["     " + d for d in det]
    return "\n".join(lines)
