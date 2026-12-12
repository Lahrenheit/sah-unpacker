# -*- coding: utf-8 -*-
"""Consultas del panel de GM, del editor de drops y del backup (SQL Server de Shaiya).

Tablas que se usan (las de un servidor EP5 / EP6 normal):
  PS_UserData.dbo.Users_Master          cuentas: UserUID, UserID, Status (-5 = ban), AdminLevel, Point
  PS_GameData.dbo.UserStoredPointItems  banco de items de la cuenta (se retiran con el NPC del banco; en
                                        algunos servidores esta en PS_UserData: se busca en las dos):
                                        UserUID, Slot, ItemID, ItemCount, BuyDate
  PS_GameData.dbo.Chars                 personajes: CharID, CharName, UserUID, Level, Family, Job, Map, Del,
                                        LoginStatus
  PS_GameData.dbo.CharItems             inventario: CharID, ItemID, Bag, Slot, Count, Gem1..6, Del
  PS_GameData.dbo.UserMaxGrow           faccion de la cuenta: UserUID, Country (0 = Light, 1 = Fury)
  PS_GameDefs.dbo.Items / Mobs          nombres de items y monstruos
  PS_GameDefs.dbo.MobItems              drops: MobID, ItemOrder (1..9), Grade, DropRate
                                        (casillas 1-6: porcentaje 0-100; 7-9: por millon)

Antes de usar una columna se mira si existe (INFORMATION_SCHEMA), porque cada servidor la puede tener distinta.
Los cambios se arman como una lista de (sql, parametros) que la ventana muestra y despues se ejecuta en una
transaccion: o se aplica todo o nada.
"""
import datetime
import os
from .errlog import cfg_path as _cfg_path

USERS = ("PS_UserData", "Users_Master")
BANK = ("PS_GameData", "UserStoredPointItems")
BANK_ALT = ("PS_UserData", "UserStoredPointItems")
CHARS = ("PS_GameData", "Chars")
CHAR_ITEMS = ("PS_GameData", "CharItems")
GROW = ("PS_GameData", "UserMaxGrow")
ITEMS = ("PS_GameDefs", "Items")
MOBS = ("PS_GameDefs", "Mobs")
DROPS = ("PS_GameDefs", "MobItems")
PRODUCTS = ("PS_GameDefs", "ProductList")
LAPIS_TYPE = 30


# ------------------------------------------------------------------ CraftName (bonus de stats + encantamiento)
# 20 cifras: STR DEX REC INT WIS LUC HP MP SP (2 cada una; HP / MP / SP en centenas) + encantamiento (2).
# El encantamiento de armas va 00-20; el de armaduras 50-70 (50 + nivel), como en los procedimientos de la base.
CRAFT_STATS = ("STR", "DEX", "REC", "INT", "WIS", "LUC", "HP", "MP", "SP")
CRAFT_X100 = ("HP", "MP", "SP")


def parse_craft(text):
    """CraftName -> ({stat: valor real}, encantamiento 0-20, es_armadura o None si no se sabe)."""
    s = "".join(ch for ch in str(text or "") if ch.isdigit())
    s = (s + "0" * 20)[:20]
    stats = {}
    for i, k in enumerate(CRAFT_STATS):
        v = int(s[i * 2:i * 2 + 2])
        stats[k] = v * 100 if k in CRAFT_X100 else v
    ench = int(s[18:20])
    armor = None
    if ench >= 50:
        armor, ench = True, ench - 50
    elif ench > 0:
        armor = False
    return stats, min(ench, 20), armor


def build_craft(stats, enchant, armor):
    out = ""
    for k in CRAFT_STATS:
        v = int(stats.get(k, 0) or 0)
        if k in CRAFT_X100:
            v //= 100
        out += "%02d" % max(0, min(99, v))
    e = max(0, min(20, int(enchant or 0)))
    out += "%02d" % ((50 + e) if (armor and e) else e)
    return out
BANK_SLOTS = 240
BAN_STATUS = -5
def _gm_log_path():
    """Registro de GM al lado del .exe (como sah_tool.log); si no se puede escribir ahi, en la carpeta del usuario."""
    from .errlog import exe_dir
    d = exe_dir()
    return os.path.join(d if os.access(d, os.W_OK) else os.path.expanduser("~"), "sah_tool_gm.log")


GM_LOG = _gm_log_path()
ONLINE_CSV = _cfg_path(".sah_tool_online.csv")
JOBS = {0: "Fighter/Warrior", 1: "Defender/Guardian", 2: "Ranger/Assassin", 3: "Archer/Hunter",
        4: "Mage/Pagan", 5: "Priest/Oracle"}
FAMILIES = {0: "Human", 1: "Elf", 2: "Vail", 3: "Deatheater"}


def T(t):
    return "[%s].[dbo].[%s]" % t


def drop_max(slot):
    return 100 if slot <= 6 else 1000000


class Gm:
    def __init__(self, db):
        """db = gui.dbbrowser.Db (conexion + lock)."""
        self.db = db
        self._cols = {}
        self._bank = None

    @property
    def BANK(self):
        """Tabla del banco: PS_GameData (lo normal, como Shaiya Essentials) o PS_UserData."""
        if self._bank is None:
            self._bank = BANK if self.cols(BANK) or not self.cols(BANK_ALT) else BANK_ALT
        return self._bank

    def q(self, text, *args):
        cols, rows, _ = self.db._rows(text, *args)
        return cols, [tuple(r) for r in rows]

    def cols(self, t):
        if t not in self._cols:
            try:
                _, rows = self.q("SELECT COLUMN_NAME FROM [%s].INFORMATION_SCHEMA.COLUMNS "
                                 "WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = ?" % t[0], t[1])
                self._cols[t] = {r[0].lower(): r[0] for r in rows}
            except Exception:  # noqa
                self._cols[t] = {}
        return self._cols[t]

    def has(self, t, *names):
        c = self.cols(t)
        return all(n.lower() in c for n in names)

    def pick(self, t, names, prefix=""):
        """Columnas de names que existen en t (con su nombre real)."""
        c = self.cols(t)
        return [(n, prefix + "[" + c[n.lower()] + "]") for n in names if n.lower() in c]

    def need(self, t, *names):
        if not self.cols(t):
            raise ValueError("No existe %s" % T(t))
        miss = [n for n in names if n.lower() not in self.cols(t)]
        if miss:
            raise ValueError("%s no tiene: %s" % (T(t), ", ".join(miss)))

    # ------------------------------------------------------------ cuentas y personajes
    def find_accounts(self, text, limit=300):
        self.need(USERS, "UserUID", "UserID")
        sel = self.pick(USERS, ("UserUID", "UserID", "Status", "AdminLevel", "Point"), "u.")
        like = "%" + text.strip() + "%"
        where = "u.[UserID] LIKE ?"
        args = [like]
        if self.has(CHARS, "UserUID", "CharName"):
            where += " OR u.[UserUID] IN (SELECT [UserUID] FROM %s WHERE [CharName] LIKE ?)" % T(CHARS)
            args.append(like)
        if text.strip().isdigit():
            where += " OR u.[UserUID] = ?"
            args.append(int(text.strip()))
        cols, rows = self.q("SELECT TOP (%d) %s FROM %s u WHERE %s ORDER BY u.[UserID]" % (
            limit, ", ".join(s for _n, s in sel), T(USERS), where), *args)
        return [n for n, _s in sel], rows

    def chars(self, uid):
        self.need(CHARS, "CharID", "CharName", "UserUID")
        sel = self.pick(CHARS, ("CharID", "CharName", "Level", "Family", "Job", "Map", "Del", "LoginStatus"))
        order = "[Del], [CharID]" if self.has(CHARS, "Del") else "[CharID]"
        return [n for n, _s in sel], self.q("SELECT %s FROM %s WHERE [UserUID] = ? ORDER BY %s" % (
            ", ".join(s for _n, s in sel), T(CHARS), order), uid)[1]

    def faction(self, uid):
        if not self.has(GROW, "UserUID", "Country"):
            return None
        rows = self.q("SELECT [Country] FROM %s WHERE [UserUID] = ?" % T(GROW), uid)[1]
        return rows[0][0] if rows else None

    def inventory(self, charid):
        self.need(CHAR_ITEMS, "CharID", "ItemID")
        sel = self.pick(CHAR_ITEMS, ("Bag", "Slot", "ItemID", "Count", "Gem1", "Gem2", "Gem3", "Gem4", "Gem5",
                                     "Gem6", "CraftName", "Quality", "ItemUID"), "c.")
        name = ", i.[ItemName]" if self.has(ITEMS, "ItemID", "ItemName") else ", NULL"
        join = (" LEFT JOIN %s i ON i.[ItemID] = c.[ItemID]" % T(ITEMS)) if name != ", NULL" else ""
        where = "c.[CharID] = ?" + (" AND c.[Del] = 0" if self.has(CHAR_ITEMS, "Del") else "")
        order = "c.[Bag], c.[Slot]" if self.has(CHAR_ITEMS, "Bag", "Slot") else "c.[ItemID]"
        names = [n for n, _s in sel] + ["ItemName"]
        rows = self.q("SELECT %s%s FROM %s c%s WHERE %s ORDER BY %s" % (
            ", ".join(s for _n, s in sel), name, T(CHAR_ITEMS), join, where, order), charid)[1]
        return names, rows

    def bank(self, uid):
        if not self.has(self.BANK, "UserUID", "Slot", "ItemID"):
            return [], []
        sel = self.pick(self.BANK, ("Slot", "ItemID", "ItemCount", "BuyDate"), "s.")
        has_names = self.has(ITEMS, "ItemID", "ItemName")
        rows = self.q("SELECT %s%s FROM %s s%s WHERE s.[UserUID] = ? ORDER BY s.[Slot]" % (
            ", ".join(x for _n, x in sel), ", i.[ItemName]" if has_names else ", NULL", T(self.BANK),
            (" LEFT JOIN %s i ON i.[ItemID] = s.[ItemID]" % T(ITEMS)) if has_names else ""), uid)[1]
        return [n for n, _s in sel] + ["ItemName"], rows

    def find_items(self, text, limit=400):
        self.need(ITEMS, "ItemID", "ItemName")
        sel = self.pick(ITEMS, ("ItemID", "ItemName", "Type", "TypeID", "ReqLevel", "Grade", "Count"))
        t = text.strip()
        where, args = "[ItemName] LIKE ?", ["%" + t + "%"]
        if t.isdigit():
            where += " OR [ItemID] = ?"
            args.append(int(t))
        return [n for n, _s in sel], self.q("SELECT TOP (%d) %s FROM %s WHERE %s ORDER BY [ItemID]" % (
            limit, ", ".join(s for _n, s in sel), T(ITEMS), where), *args)[1]

    # ------------------------------------------------------------ ficha de item / simulador / comparar
    def item_row(self, item_id):
        """{columna: valor} del item en PS_GameDefs.Items, o None."""
        if not self.has(ITEMS, "ItemID"):
            return None
        cols, rows = self.q("SELECT * FROM %s WHERE [ItemID] = ?" % T(ITEMS), int(item_id))
        return dict(zip(cols, rows[0])) if rows else None

    def items_of_grade(self, grade, limit=5000):
        """[(ItemID, ItemName)] con ese Grade (los drops de una casilla salen de esta lista)."""
        if not grade or not self.has(ITEMS, "ItemID", "Grade"):
            return []
        name = "[ItemName]" if self.has(ITEMS, "ItemName") else "''"
        return self.q("SELECT TOP (%d) [ItemID], %s FROM %s WHERE [Grade] = ? ORDER BY [ItemID]" % (
            limit, name, T(ITEMS)), grade)[1]

    def grade_size(self, grade):
        if not grade or not self.has(ITEMS, "Grade"):
            return 0
        return int(self.q("SELECT COUNT(*) FROM %s WHERE [Grade] = ?" % T(ITEMS), grade)[1][0][0] or 0)

    def droppers(self, grade, limit=2000):
        """Monstruos que tiran ese Grade: [(MobID, MobName, Level, casilla, DropRate)]."""
        if not grade or not self.has(DROPS, "MobID", "ItemOrder", "Grade", "DropRate"):
            return []
        names = self.has(MOBS, "MobID", "MobName")
        lvl = "m.[Level]" if names and self.has(MOBS, "Level") else "NULL"
        return self.q("SELECT TOP (%d) d.[MobID], %s, %s, d.[ItemOrder], d.[DropRate] FROM %s d%s "
                      "WHERE d.[Grade] = ? AND d.[DropRate] > 0 AND d.[ItemOrder] BETWEEN 1 AND 9 "
                      "ORDER BY d.[MobID], d.[ItemOrder]" % (
                          limit, "m.[MobName]" if names else "NULL", lvl, T(DROPS),
                          (" LEFT JOIN %s m ON m.[MobID] = d.[MobID]" % T(MOBS)) if names else ""), grade)[1]

    def in_game(self, item_id):
        """Cuantos hay: {'inv': (filas, unidades), 'bank': (filas, unidades)}."""
        out = {}
        if self.has(CHAR_ITEMS, "ItemID"):
            cnt = "SUM([Count])" if self.has(CHAR_ITEMS, "Count") else "COUNT(*)"
            where = "[ItemID] = ?" + (" AND [Del] = 0" if self.has(CHAR_ITEMS, "Del") else "")
            r = self.q("SELECT COUNT(*), %s FROM %s WHERE %s" % (cnt, T(CHAR_ITEMS), where), int(item_id))[1][0]
            out["inv"] = (int(r[0] or 0), int(r[1] or 0))
        if self.has(self.BANK, "ItemID"):
            cnt = "SUM([ItemCount])" if self.has(self.BANK, "ItemCount") else "COUNT(*)"
            r = self.q("SELECT COUNT(*), %s FROM %s WHERE [ItemID] = ?" % (cnt, T(self.BANK)), int(item_id))[1][0]
            out["bank"] = (int(r[0] or 0), int(r[1] or 0))
        return out

    def products(self, item_id):
        """Paquetes de la tienda (ProductList) que traen el item: [(ProductCode, ProductName, cantidad)]."""
        c = self.cols(PRODUCTS)
        slots = [i for i in range(1, 25) if "itemid%d" % i in c]
        if not slots or "productcode" not in c:
            return []
        name = "[%s]" % c["productname"] if "productname" in c else "NULL"
        sel = ", ".join("[%s], [%s]" % (c["itemid%d" % i], c.get("itemcount%d" % i, c["itemid%d" % i]))
                        for i in slots)
        where = " OR ".join("[%s] = ?" % c["itemid%d" % i] for i in slots)
        out = []
        for r in self.q("SELECT [%s], %s, %s FROM %s WHERE %s" % (c["productcode"], name, sel, T(PRODUCTS), where),
                        *([int(item_id)] * len(slots)))[1]:
            n = sum(int(r[2 + 2 * k + 1] or 0) for k in range(len(slots)) if r[2 + 2 * k] == int(item_id))
            out.append((str(r[0]).strip(), str(r[1] or "").strip(), n))
        return out

    def table(self, name, db="PS_GameDefs"):
        """SELECT * de una tabla (para comparar con el cliente)."""
        return self.q("SELECT * FROM [%s].[dbo].[%s]" % (db, name))

    # ------------------------------------------------------------ cambios (se muestran antes de ejecutar)
    def plan_give(self, uid, item_id, count):
        """Item al banco de la cuenta (NPC del banco): la forma segura de dar items sin tocar el inventario."""
        self.need(self.BANK, "UserUID", "Slot", "ItemID")
        used = {r[0] for r in self.q("SELECT [Slot] FROM %s WHERE [UserUID] = ?" % T(self.BANK), uid)[1]}
        free = [s for s in range(BANK_SLOTS) if s not in used]
        if not free:
            raise ValueError("El banco de la cuenta esta lleno (%d lugares)." % BANK_SLOTS)
        cols, vals, args = ["[UserUID]", "[Slot]", "[ItemID]"], ["?", "?", "?"], [uid, free[0], item_id]
        if self.has(self.BANK, "ItemCount"):
            cols.append("[ItemCount]")
            vals.append("?")
            args.append(count)
        if self.has(self.BANK, "BuyDate"):
            cols.append("[BuyDate]")
            vals.append("GETDATE()")
        return [("INSERT INTO %s (%s) VALUES (%s)" % (T(self.BANK), ", ".join(cols), ", ".join(vals)), args)]

    # ------------------------------------------------------------ editar un item del inventario / banco
    def lapis(self):
        """[(TypeID, nombre)] de las lapisias (Type 30): lo que va en Gem1..Gem6 es el TypeID."""
        if not self.has(ITEMS, "Type", "TypeID"):
            return []
        name = "[ItemName]" if self.has(ITEMS, "ItemName") else "''"
        return self.q("SELECT [TypeID], %s FROM %s WHERE [Type] = ? ORDER BY [TypeID]" % (name, T(ITEMS)),
                      LAPIS_TYPE)[1]

    def lapis_rows(self):
        """Todas las lapisias (Type 30) con todas sus columnas, con los nombres de campo del Item.SData
        (ItemTypeId = lo que va en Gem1..Gem6). Para la mejor seleccion de lapisias."""
        if not self.has(ITEMS, "Type", "TypeID"):
            return []
        from .lapisbest import from_db
        cols, rows = self.q("SELECT * FROM %s WHERE [Type] = ? ORDER BY [TypeID]" % T(ITEMS), LAPIS_TYPE)
        return [from_db(dict(zip(cols, r))) for r in rows]

    def plan_item_edit(self, charid, key, changes):
        """UPDATE de un item de CharItems. key = {'ItemUID': n} o {'Bag': b, 'Slot': s, 'ItemID': i};
        changes = {columna: valor} (solo columnas que existen)."""
        self.need(CHAR_ITEMS, "CharID")
        c = self.cols(CHAR_ITEMS)
        sets, args = [], []
        for col, val in changes.items():
            if col.lower() in c:
                sets.append("[%s] = ?" % c[col.lower()])
                args.append(val)
        if not sets:
            return []
        where, wargs = ["[CharID] = ?"], [charid]
        for col, val in key.items():
            where.append("[%s] = ?" % c[col.lower()])
            wargs.append(val)
        if self.has(CHAR_ITEMS, "Del"):
            where.append("[Del] = 0")
        return [("UPDATE %s SET %s WHERE %s" % (T(CHAR_ITEMS), ", ".join(sets), " AND ".join(where)),
                 args + wargs)]

    def plan_bank_count(self, uid, slot, count):
        self.need(self.BANK, "UserUID", "Slot", "ItemCount")
        return [("UPDATE %s SET [ItemCount] = ? WHERE [UserUID] = ? AND [Slot] = ?" % T(self.BANK),
                 [count, uid, slot])]

    # ------------------------------------------------------------ dar item directo al inventario
    INV_BAGS = (1, 2, 3, 4, 5)          # el bag 0 es lo equipado
    INV_SLOTS = 24

    def itemuid_fn(self):
        """True si la base tiene dbo.ItemUID() (la que usa el alta de personajes para numerar items)."""
        if getattr(self, "_uidfn", None) is None:
            try:
                r = self.q("SELECT OBJECT_ID('PS_GameData.dbo.ItemUID')")[1]
                self._uidfn = bool(r and r[0][0])
            except Exception:  # noqa
                self._uidfn = False
        return self._uidfn

    def free_slot(self, charid):
        """(Bag, Slot) libre del inventario (bags 1-5, 24 lugares cada uno) o None si esta lleno."""
        self.need(CHAR_ITEMS, "CharID", "Bag", "Slot")
        where = "[CharID] = ?" + (" AND [Del] = 0" if self.has(CHAR_ITEMS, "Del") else "")
        used = {(int(b), int(s)) for b, s in self.q("SELECT [Bag], [Slot] FROM %s WHERE %s" % (
            T(CHAR_ITEMS), where), charid)[1]}
        for bag in self.INV_BAGS:
            for slot in range(self.INV_SLOTS):
                if (bag, slot) not in used:
                    return bag, slot
        return None

    def plan_give_inventory(self, charid, item_id, count):
        """INSERT en CharItems en el primer lugar libre (personaje desconectado). El ItemUID lo da dbo.ItemUID()
        de la base; si no existe, el mayor + 1. Durabilidad = la maxima del item."""
        self.need(CHAR_ITEMS, "CharID", "ItemID", "Bag", "Slot", "ItemUID")
        item = self.item_row(item_id) or {}
        low = {k.lower(): v for k, v in item.items()}
        if not item:
            raise ValueError("ItemID %s no esta en PS_GameDefs.dbo.Items" % item_id)
        free = self.free_slot(charid)
        if free is None:
            raise ValueError("El inventario del personaje esta lleno (5 bolsas x 24).")
        typ, tid = int(item_id) // 1000, int(item_id) % 1000
        vals = [("CharID", "?", charid), ("Bag", "?", free[0]), ("Slot", "?", free[1]), ("ItemID", "?", int(item_id)),
                ("Type", "?", int(low.get("type", typ))), ("TypeID", "?", int(low.get("typeid", tid))),
                ("Quality", "?", int(low.get("quality") or 0)),
                ("Gem1", "0", None), ("Gem2", "0", None), ("Gem3", "0", None), ("Gem4", "0", None),
                ("Gem5", "0", None), ("Gem6", "0", None), ("CraftName", "?", ""), ("Count", "?", int(count)),
                ("Maketime", "GETDATE()", None), ("Maketype", "?", "S"), ("Del", "0", None)]
        if self.itemuid_fn():
            uid = "[PS_GameData].[dbo].[ItemUID]()"
        else:
            uid = "(SELECT ISNULL(MAX([ItemUID]), 0) + 1 FROM %s)" % T(CHAR_ITEMS)
        c = self.cols(CHAR_ITEMS)
        cols, exprs, args = ["[%s]" % c["itemuid"]], [uid], []
        for name, expr, arg in vals:
            if name.lower() not in c:
                continue
            cols.append("[%s]" % c[name.lower()])
            exprs.append(expr)
            if expr == "?":
                args.append(arg)
        return [("INSERT INTO %s (%s) VALUES (%s)" % (T(CHAR_ITEMS), ", ".join(cols), ", ".join(exprs)), args)], free

    def plan_bank_delete(self, uid, slot):
        self.need(self.BANK, "UserUID", "Slot")
        return [("DELETE FROM %s WHERE [UserUID] = ? AND [Slot] = ?" % T(self.BANK), [uid, slot])]

    def plan_bank_to_inventory(self, uid, slot, charid, item_id, count):
        """Del banco al inventario del personaje (como hace el juego con usp_Save_User_StoredPointItems)."""
        plan, free = self.plan_give_inventory(charid, item_id, count)
        return plan + self.plan_bank_delete(uid, slot), free

    def plan_level(self, charid, level):
        self.need(CHARS, "Level")
        return [("UPDATE %s SET [Level] = ? WHERE [CharID] = ?" % T(CHARS), [level, charid])]

    def plan_status(self, uid, status):
        self.need(USERS, "Status")
        return [("UPDATE %s SET [Status] = ? WHERE [UserUID] = ?" % T(USERS), [status, uid])]

    def plan_points(self, uid, points):
        self.need(USERS, "Point")
        return [("UPDATE %s SET [Point] = ? WHERE [UserUID] = ?" % T(USERS), [points, uid])]

    def plan_faction(self, uid, country):
        self.need(GROW, "UserUID", "Country")
        if self.q("SELECT COUNT(*) FROM %s WHERE [UserUID] = ?" % T(GROW), uid)[1][0][0]:
            return [("UPDATE %s SET [Country] = ? WHERE [UserUID] = ?" % T(GROW), [country, uid])]
        return [("INSERT INTO %s ([UserUID], [Country]) VALUES (?, ?)" % T(GROW), [uid, country])]

    # ------------------------------------------------------------ drops
    def find_mobs(self, text, limit=500):
        self.need(MOBS, "MobID", "MobName")
        sel = self.pick(MOBS, ("MobID", "MobName", "Level"))
        t = text.strip()
        where, args = "[MobName] LIKE ?", ["%" + t + "%"]
        if t.isdigit():
            where += " OR [MobID] = ?"
            args.append(int(t))
        return [n for n, _s in sel], self.q("SELECT TOP (%d) %s FROM %s WHERE %s ORDER BY [MobID]" % (
            limit, ", ".join(s for _n, s in sel), T(MOBS), where), *args)[1]

    def mobs_by_id(self, ids):
        """Como find_mobs, pero para una lista de MobID (los de un area del mapa)."""
        self.need(MOBS, "MobID", "MobName")
        ids = sorted({int(i) for i in ids})
        if not ids:
            return [], []
        sel = self.pick(MOBS, ("MobID", "MobName", "Level"))
        rows = []
        for k in range(0, len(ids), 500):
            part = ids[k:k + 500]
            rows += self.q("SELECT %s FROM %s WHERE [MobID] IN (%s) ORDER BY [MobID]" % (
                ", ".join(s for _n, s in sel), T(MOBS), ", ".join("?" * len(part))), *part)[1]
        return [n for n, _s in sel], rows

    def drops(self, mob):
        """{casilla: (grade, rate)} de las casillas 1..9 del monstruo."""
        self.need(DROPS, "MobID", "ItemOrder", "Grade", "DropRate")
        out = {}
        for slot, grade, rate in self.q("SELECT [ItemOrder], [Grade], [DropRate] FROM %s WHERE [MobID] = ? "
                                        "AND [ItemOrder] BETWEEN 1 AND 9 ORDER BY [ItemOrder]" % T(DROPS), mob)[1]:
            out.setdefault(int(slot), (int(grade or 0), int(rate or 0)))
        return out

    def grade_items(self, grade, limit=300):
        if not grade or not self.has(ITEMS, "ItemID", "ItemName", "Grade"):
            return []
        return self.q("SELECT TOP (%d) [ItemID], [ItemName] FROM %s WHERE [Grade] = ? ORDER BY [ItemID]" % (
            limit, T(ITEMS)), grade)[1]

    def plan_drops(self, mob, old, new):
        """Cambios de las casillas (UPDATE si ya existe la fila, INSERT si no)."""
        out = []
        for slot in range(1, 10):
            g, r = new.get(slot, (0, 0))
            if not 0 <= r <= drop_max(slot) or not 0 <= g <= 65535:
                raise ValueError("Casilla %d: grade 0-65535, chance 0-%d" % (slot, drop_max(slot)))
            if old.get(slot, (0, 0)) == (g, r):
                continue
            if slot in old:
                out.append(("UPDATE %s SET [Grade] = ?, [DropRate] = ? WHERE [MobID] = ? AND [ItemOrder] = ?"
                            % T(DROPS), [g, r, mob, slot]))
            else:
                out.append(("INSERT INTO %s ([MobID], [ItemOrder], [Grade], [DropRate]) VALUES (?, ?, ?, ?)"
                            % T(DROPS), [mob, slot, g, r]))
        return out

    # ------------------------------------------------------------ ejecutar
    def run(self, plan, what=""):
        """Ejecuta la lista (sql, args) en una transaccion. Devuelve las filas cambiadas.
        Todo queda anotado en el registro de GM (sah_tool_gm.log al lado del .exe), salga bien o mal."""
        from . import dbbackup
        self.last_undo = None
        try:
            n, undo, notes = self._run(plan)
        except Exception as e:
            log_action(what, plan, "ERROR %s: %s" % (type(e).__name__, e), getattr(self.db, "server", ""))
            raise
        path = dbbackup.save_undo(what, getattr(self.db, "server", ""), undo, notes) if n else None
        self.last_undo = (undo, path, notes) if n else None
        log_action(what, plan, "OK, %d filas%s" % (n, ("  (deshacer: %s)" % path) if path else ""),
                   getattr(self.db, "server", ""))
        return n

    def _run(self, plan):
        """Antes de cada sentencia se leen las filas que toca (copia para deshacer, ver dbbackup)."""
        from .dbbackup import run_with_backup
        with self.db.lock:
            cur = self.db.con.cursor()
            cur.execute("BEGIN TRANSACTION")
            try:
                n, undo, notes = run_with_backup(cur, plan)
                cur.execute("COMMIT TRANSACTION")
            except Exception:
                try:
                    cur.execute("IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION")
                except Exception:  # noqa
                    pass
                raise
        return n, undo, notes

    # ------------------------------------------------------------ jugadores conectados
    def online(self):
        """Personajes conectados: (columnas, filas) con cuenta, nombre, nivel, raza, clase y mapa."""
        self.need(CHARS, "CharName", "LoginStatus")
        sel = self.pick(CHARS, ("CharName", "Level", "Family", "Job", "Map"), "c.")
        join, acc = "", ""
        if self.has(USERS, "UserUID", "UserID") and self.has(CHARS, "UserUID"):
            join = " LEFT JOIN %s u ON u.[UserUID] = c.[UserUID]" % T(USERS)
            acc = "u.[UserID], "
        where = "c.[LoginStatus] = 1" + (" AND c.[Del] = 0" if self.has(CHARS, "Del") else "")
        cols = (["UserID"] if acc else []) + [n for n, _s in sel]
        rows = self.q("SELECT %s%s FROM %s c%s WHERE %s ORDER BY c.[CharName]" % (
            acc, ", ".join(s for _n, s in sel), T(CHARS), join, where))[1]
        return cols, rows

    # ------------------------------------------------------------ backup
    def backup_dir(self):
        try:
            rows = self.q("SELECT CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS nvarchar(400))")[1]
            return rows[0][0] if rows and rows[0][0] else ""
        except Exception:  # noqa
            return ""

    def databases(self):
        return [r[0] for r in self.q("SELECT name FROM sys.databases WHERE database_id > 4 ORDER BY name")[1]]

    def backup(self, db, folder):
        """BACKUP DATABASE en una carpeta DEL SERVIDOR (la ve el SQL Server, no esta PC). Devuelve la ruta."""
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        sep = "\\" if "\\" in folder or ":" in folder else "/"
        path = folder.rstrip("\\/") + sep + "%s_%s.bak" % (db, stamp)
        text = "BACKUP DATABASE [%s] TO DISK = N'%s' WITH INIT, COPY_ONLY" % (db.replace("]", "]]"),
                                                                            path.replace("'", "''"))
        with self.db.lock:
            cur = self.db.con.cursor()
            cur.execute(text)
            while cur.nextset():
                pass
        return path


def show_sql(plan):
    """Texto de la lista de cambios con los valores en su lugar (solo para mostrar)."""
    out = []
    for text, args in plan:
        parts = text.split("?")
        s = parts[0]
        for a, rest in zip(args, parts[1:]):
            s += ("N'%s'" % str(a).replace("'", "''")) if isinstance(a, str) else str(a)
            s += rest
        out.append(s + ";")
    return "\n".join(out)


def log_action(what, plan, result, server=""):
    try:
        with open(GM_LOG, "a", encoding="utf-8") as fh:
            fh.write("=== %s  %s  %s\n%s\n-> %s\n\n" % (
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), server, what, show_sql(plan), result))
    except OSError:
        pass


def read_log():
    try:
        with open(GM_LOG, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def add_sample(count, by_map):
    """Guarda (fecha, conectados, mapa:cantidad...) para el grafico de jugadores."""
    try:
        with open(ONLINE_CSV, "a", encoding="utf-8") as fh:
            fh.write("%s;%d;%s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), count,
                                     ",".join("%s:%d" % kv for kv in sorted(by_map.items()))))
    except OSError:
        pass


def samples(hours=24):
    """[(datetime, conectados)] de las ultimas horas."""
    out = []
    since = datetime.datetime.now() - datetime.timedelta(hours=hours)
    try:
        with open(ONLINE_CSV, encoding="utf-8") as fh:
            for line in fh:
                p = line.strip().split(";")
                try:
                    d = datetime.datetime.strptime(p[0], "%Y-%m-%d %H:%M")
                except (ValueError, IndexError):
                    continue
                if d >= since:
                    out.append((d, int(p[1])))
    except OSError:
        pass
    return out


def backup_script(server, dbs, folder, keep_days, user="", password="", sqlcmd="sqlcmd"):
    """Texto de un .bat que hace BACKUP de las bases y borra los .bak de mas de keep_days dias."""
    auth = "-E" if not user else '-U "%s" -P "%s"' % (user, password.replace('"', '""'))
    lines = ["@echo off", "rem Backup diario de las bases de Shaiya (lo armo el SAH Tool).",
             "rem Se puede probar a mano: doble clic. Lo deja en %s" % folder,
             'for /f %%i in (\'powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"\') do set TS=%%i',
             'if not exist "%s" mkdir "%s"' % (folder, folder),
             'echo %%date%% %%time%% inicio >> "%s\\backup.log"' % folder]
    for db in dbs:
        q = "BACKUP DATABASE [%s] TO DISK = N'%s\\%s_%%TS%%.bak' WITH INIT, COPY_ONLY" % (
            db.replace("]", "]]"), folder.replace("'", "''"), db)
        lines.append('%s -S "%s" %s -b -Q "%s" >> "%s\\backup.log" 2>&1' % (sqlcmd, server, auth, q, folder))
    if keep_days > 0:
        lines.append('forfiles /p "%s" /m *.bak /d -%d /c "cmd /c del @path" >nul 2>&1' % (folder, keep_days))
    lines.append('echo %%date%% %%time%% fin >> "%s\\backup.log"' % folder)
    return "\r\n".join(lines) + "\r\n"


def task_script(bat_path, hour="04:00", as_user=True):
    """Texto del .bat que crea la tarea programada de Windows (se ejecuta una vez, como administrador)."""
    ru = '/ru "%USERNAME%"' if as_user else "/ru SYSTEM"
    return "\r\n".join([
        "@echo off",
        "rem Crea la tarea programada que corre el backup todos los dias a las %s." % hour,
        "rem Ejecutar como administrador. %s" % ("Te va a pedir tu contrasena de Windows." if as_user else ""),
        'schtasks /create /tn "Backup Shaiya" /tr "\\"%s\\"" /sc daily /st %s %s /rl highest /f' % (
            bat_path, hour, ru),
        "pause"]) + "\r\n"


# ------------------------------------------------------------------ simulador de drops
def drop_chance(slot, rate):
    """Probabilidad de que la casilla tire algo en una muerte."""
    return max(0.0, min(1.0, rate / float(drop_max(slot))))


def simulate_drops(slots, items_by_grade, kills, seed=None):
    """slots = {casilla: (grade, rate)}; items_by_grade = {grade: [(ItemID, ItemName)]}.
    Cada casilla tira con su probabilidad y el item sale al azar (parejo) entre los de ese Grade.
    Devuelve [(casilla, grade, ItemID, ItemName, esperado, salieron)] y el total de items."""
    import random
    rnd = random.Random(seed)
    try:
        import numpy as np
        gen = np.random.default_rng(seed)
    except ImportError:
        gen = None
    out, total = [], 0
    for slot in sorted(slots):
        grade, rate = slots[slot]
        items = items_by_grade.get(grade) or []
        p = drop_chance(slot, rate)
        if not grade or p <= 0:
            continue
        if gen is not None:
            hits = int(gen.binomial(kills, p))
        else:
            hits = sum(1 for _ in range(kills) if rnd.random() < p)
        total += hits
        if not items:
            out.append((slot, grade, None, "", kills * p, hits))
            continue
        if gen is not None:
            per = gen.multinomial(hits, [1.0 / len(items)] * len(items)).tolist()
        else:
            per = [0] * len(items)
            for _ in range(hits):
                per[rnd.randrange(len(items))] += 1
        for (iid, name), got in zip(items, per):
            out.append((slot, grade, iid, name, kills * p / len(items), got))
    return out, total
