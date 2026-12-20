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
GUILDS = ("PS_GameData", "Guilds")
GUILD_CHARS = ("PS_GameData", "GuildChars")
USER_ITEMS = ("PS_GameData", "UserStoredItems")
GUILD_ITEMS = ("PS_GameData", "GuildStoredItems")
CHATLOG = ("PS_ChatLog", "ChatLog")
ACTIONLOG = ("PS_GameLog", "ActionLog")
# Tipos de ActionLog que se conocen (el resto se puede nombrar en la ventana; prefs "action_names")
ACTION_NAMES = {114: "act_114", 116: "act_116"}
# registros que crecen solos: (base, tabla, columna de fecha)
LOG_TABLES = (("PS_ChatLog", "ChatLog", "ChatTime"), ("PS_GameLog", "ActionLog", "ActionTime"))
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

    def maxlen(self, t, col):
        """Largo maximo de una columna de texto (CHARACTER_MAXIMUM_LENGTH) o None (sin limite / no se sabe)."""
        cache = self.__dict__.setdefault("_maxlen", {})
        key = (t, col.lower())
        if key not in cache:
            try:
                rows = self.q("SELECT CHARACTER_MAXIMUM_LENGTH FROM [%s].INFORMATION_SCHEMA.COLUMNS "
                              "WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = ? AND COLUMN_NAME = ?" % t[0], t[1], col)[1]
                v = rows[0][0] if rows else None
                cache[key] = int(v) if v not in (None, -1) else None
            except Exception:  # noqa
                cache[key] = None
        return cache[key]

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
        """Item al banco de la cuenta (NPC del banco): la forma segura de dar items sin tocar el inventario. Se parte
        en montones de Items.Count (un item que no se apila va de a 1 por lugar; si no, el juego no lo muestra)."""
        if self.has(ITEMS, "ItemID") and self.item_row(item_id) is None:
            raise ValueError("El ItemID %s no existe en PS_GameDefs.dbo.Items: el juego no lo mostraria." % item_id)
        plan, full = self.plan_give_bank_many([uid], item_id, count)
        if full:
            raise ValueError("El banco de la cuenta no tiene lugar para %d montones (%d lugares)." % (
                -(-int(count) // self.stack_of(item_id)), BANK_SLOTS))
        return plan

    def online_accounts(self, uids):
        """De esas cuentas, las que tienen un personaje conectado (LoginStatus = 1): {UserUID: [personajes]}."""
        if not self.has(CHARS, "UserUID", "LoginStatus", "CharName"):
            return {}
        out = {}
        uids = sorted({int(u) for u in uids})
        for i in range(0, len(uids), 500):
            part = uids[i:i + 500]
            for u, n in self.q("SELECT [UserUID], [CharName] FROM %s WHERE [LoginStatus] = 1 AND [UserUID] IN (%s)" % (
                    T(CHARS), ", ".join(str(x) for x in part)))[1]:
                out.setdefault(int(u), []).append(str(n or "").strip())
        return out

    def bank_check(self, uid):
        """Revisa el deposito de la tienda (UserStoredPointItems) de una cuenta: lo que haria que el juego no muestre
        un item. Devuelve dict: table, cols, other (la misma tabla en la otra base y cuantas filas tiene la cuenta
        ahi), rows [(Slot, ItemID, cantidad, nombre, montón maximo, [problemas])], online [personajes]."""
        t = self.BANK
        self.need(t, "UserUID", "Slot", "ItemID")
        cols = sorted(self.cols(t).values()) if isinstance(self.cols(t), dict) else sorted(self.cols(t))
        other = BANK_ALT if t == BANK else BANK
        other_n = None
        if self.cols(other) and self.has(other, "UserUID"):
            other_n = int(self.q("SELECT COUNT(*) FROM %s WHERE [UserUID] = ?" % T(other), int(uid))[1][0][0] or 0)
        cnt = "[ItemCount]" if self.has(t, "ItemCount") else "1"
        rows = self.q("SELECT [Slot], [ItemID], %s FROM %s WHERE [UserUID] = ? ORDER BY [Slot]" % (cnt, T(t)),
                      int(uid))[1]
        info = {}
        ids = sorted({int(r[1]) for r in rows if r[1] is not None})
        if ids and self.has(ITEMS, "ItemID"):
            sel = ", ".join(x for x in ("[ItemName]" if self.has(ITEMS, "ItemName") else "''",
                                        "[Count]" if self.has(ITEMS, "Count") else "1"))
            for i in range(0, len(ids), 500):
                part = ids[i:i + 500]
                for iid, nm, c in self.q("SELECT [ItemID], %s FROM %s WHERE [ItemID] IN (%s)" % (
                        sel, T(ITEMS), ", ".join(str(x) for x in part)))[1]:
                    info[int(iid)] = (str(nm or "").strip(), max(1, int(c or 1)))
        seen = {}
        for r in rows:
            seen[r[0]] = seen.get(r[0], 0) + 1
        out = []
        for sl, iid, n in rows:
            probs = []
            nm, stack = info.get(int(iid), (None, 1)) if iid is not None else (None, 1)
            if nm is None and self.has(ITEMS, "ItemID"):
                probs.append("noitem")
            if sl is None or not 0 <= int(sl) < BANK_SLOTS:
                probs.append("slot")
            elif seen.get(sl, 0) > 1:
                probs.append("dup")
            n = int(n if n is not None else 1)
            if n < 1:
                probs.append("zero")
            elif n > stack or n > 255:
                probs.append("stack")
            out.append((sl, iid, n, nm or "", stack, probs))
        online = self.online_accounts([uid]).get(int(uid), [])
        # lo que lee el juego: el mismo procedimiento que usa ps_dbAgent para llenar el Bank Teller
        game, game_err = None, ""
        try:
            game = [tuple(r) for r in self.q("EXEC [PS_GameData].[dbo].[usp_Read_User_StoredPointItems] ?",
                                             int(uid))[1]]
        except Exception as ex:  # noqa
            game_err = "%s: %s" % (type(ex).__name__, str(ex)[:300])
        chars = []
        if self.has(CHARS, "UserUID", "CharName"):
            dele = " AND [Del] = 0" if self.has(CHARS, "Del") else ""
            chars = [str(n or "").strip() for (n,) in self.q("SELECT [CharName] FROM %s WHERE [UserUID] = ?%s" % (
                T(CHARS), dele), int(uid))[1]]
        return {"table": t, "cols": cols, "other": other if other_n is not None else None, "other_n": other_n,
                "rows": out, "online": online, "game": game, "game_err": game_err, "chars": chars, "uid": int(uid)}

    def plan_bank_fix(self, uid):
        """Arregla lo que se puede del deposito de la tienda de una cuenta: lugares repetidos o fuera de 0..239 van a
        uno libre, y los montones mas grandes que Items.Count se parten en varios lugares. Los items que no existen
        en Items no se tocan (se avisa). Devuelve el plan."""
        rep = self.bank_check(uid)
        t = T(self.BANK)
        used = {r[0] for r in rep["rows"] if "slot" not in r[5]}
        free = [x for x in range(BANK_SLOTS) if x not in used]
        has_count, has_date = self.has(self.BANK, "ItemCount"), self.has(self.BANK, "BuyDate")
        plan = []
        taken = set()
        for sl, iid, n, _nm, stack, probs in rep["rows"]:
            if "noitem" in probs:
                continue
            if "slot" in probs or ("dup" in probs and sl in taken):
                if not free:
                    break
                new = free.pop(0)
                plan.append(("UPDATE TOP (1) %s SET [Slot] = ? WHERE [UserUID] = ? AND [Slot] %s AND [ItemID] = ?" % (
                    t, "IS NULL" if sl is None else "= ?"), [new, int(uid)] + ([] if sl is None else [sl]) + [iid]))
                sl = new
            taken.add(sl)
            if "stack" in probs and has_count:
                size = min(stack, 255)
                piles = []
                left = n - size
                while left > 0:
                    piles.append(min(size, left))
                    left -= piles[-1]
                plan.append(("UPDATE %s SET [ItemCount] = ? WHERE [UserUID] = ? AND [Slot] = ? AND [ItemID] = ?" % t,
                             [size, int(uid), sl, iid]))
                for p in piles:
                    if not free:
                        break
                    cols = "[UserUID], [Slot], [ItemID], [ItemCount]" + (", [BuyDate]" if has_date else "")
                    vals = "?, ?, ?, ?" + (", GETDATE()" if has_date else "")
                    plan.append(("INSERT INTO %s (%s) VALUES (%s)" % (t, cols, vals), [int(uid), free.pop(0), iid, p]))
        return plan

    # ------------------------------------------------------------ regalos: AP e items a muchos a la vez
    TARGETS = ("account", "char", "guild", "all", "online", "faction", "level", "top")

    def recipients(self, kind, value="", clean=True, limit=100000):
        """Cuentas a las que se les da: [(UserUID, UserID, personaje de muestra o '')].
        kind: account (UserID), char (CharName), guild (GuildName), all, online (personajes conectados),
        faction (0 Luz / 1 Furia), level (algun personaje con ese nivel o mas). clean = sin GMs ni baneados."""
        self.need(USERS, "UserUID", "UserID")
        v = str(value or "").strip()
        dele = " AND c.[Del] = 0" if self.has(CHARS, "Del") else ""
        sub, args = None, []
        if kind == "account":
            where, args = "u.[UserID] = ?", [v]
        elif kind == "char":
            self.need(CHARS, "CharName", "UserUID")
            sub, args = "SELECT c.[UserUID] FROM %s c WHERE c.[CharName] = ?%s" % (T(CHARS), dele), [v]
        elif kind == "guild":
            self.need(GUILDS, "GuildID", "GuildName")
            self.need(GUILD_CHARS, "GuildID", "CharID")
            gdel = " AND gc.[Del] = 0" if self.has(GUILD_CHARS, "Del") else ""
            sub = ("SELECT c.[UserUID] FROM %s c JOIN %s gc ON gc.[CharID] = c.[CharID] JOIN %s g ON g.[GuildID] = "
                   "gc.[GuildID] WHERE g.[GuildName] = ?%s%s" % (T(CHARS), T(GUILD_CHARS), T(GUILDS), gdel, dele))
            args = [v]
        elif kind == "all":
            where = "1 = 1"
        elif kind == "online":
            self.need(CHARS, "LoginStatus", "UserUID")
            sub = "SELECT c.[UserUID] FROM %s c WHERE c.[LoginStatus] = 1%s" % (T(CHARS), dele)
        elif kind == "faction":
            self.need(GROW, "UserUID", "Country")
            sub, args = "SELECT g.[UserUID] FROM %s g WHERE g.[Country] = ?" % T(GROW), [int(v or 0)]
        elif kind == "level":
            self.need(CHARS, "Level", "UserUID")
            sub, args = "SELECT c.[UserUID] FROM %s c WHERE c.[Level] >= ?%s" % (T(CHARS), dele), [int(v or 1)]
        elif kind == "top":
            # las cuentas de los N mejores personajes por nivel (y experiencia), sin GMs
            self.need(CHARS, "Level", "UserUID")
            order = "c.[Level] DESC" + (", c.[Exp] DESC" if self.has(CHARS, "Exp") else "")
            noadm = ""
            if self.has(USERS, "AdminLevel"):
                noadm = " AND c.[UserUID] NOT IN (SELECT [UserUID] FROM %s WHERE ISNULL([AdminLevel], 0) > 0)" % T(
                    USERS)
            sub = "SELECT TOP (%d) c.[UserUID] FROM %s c WHERE 1 = 1%s%s ORDER BY %s" % (
                max(1, int(v or 10)), T(CHARS), dele, noadm, order)
        else:
            raise ValueError(kind)
        if sub:
            where = "u.[UserUID] IN (%s)" % sub
        if clean:
            if self.has(USERS, "Status"):
                where += " AND ISNULL(u.[Status], 0) <> %d" % BAN_STATUS
            if self.has(USERS, "AdminLevel"):
                where += " AND ISNULL(u.[AdminLevel], 0) = 0"
        char = "''"
        if self.has(CHARS, "UserUID", "CharName"):
            char = ("(SELECT TOP (1) c.[CharName] FROM %s c WHERE c.[UserUID] = u.[UserUID]%s ORDER BY %s)" % (
                T(CHARS), dele, "c.[Level] DESC" if self.has(CHARS, "Level") else "c.[CharID]"))
        rows = self.q("SELECT TOP (%d) u.[UserUID], u.[UserID], %s FROM %s u WHERE %s ORDER BY u.[UserID]" % (
            int(limit), char, T(USERS), where), *args)[1]
        return [(r[0], r[1], r[2] or "") for r in rows]

    def plan_add_points(self, uids, amount):
        """Suma (o resta, sin bajar de 0) AP a cada cuenta. Un UPDATE por cada 500 cuentas."""
        self.need(USERS, "UserUID", "Point")
        amount = int(amount)
        uids = sorted({int(u) for u in uids})
        out = []
        for i in range(0, len(uids), 500):
            part = uids[i:i + 500]
            expr = ("ISNULL([Point], 0) + ?" if amount >= 0 else
                    "CASE WHEN ISNULL([Point], 0) + ? < 0 THEN 0 ELSE ISNULL([Point], 0) + ? END")
            args = [amount] if amount >= 0 else [amount, amount]
            out.append(("UPDATE %s SET [Point] = %s WHERE [UserUID] IN (%s)" % (
                T(USERS), expr, ", ".join(str(u) for u in part)), args))
        return out

    def stack_of(self, item_id):
        """Cuantos entran en un lugar (Items.Count; 1 si no se apila o no se sabe)."""
        it = self.item_row(item_id) or {}
        low = {k.lower(): v for k, v in it.items()}
        try:
            return max(1, int(low.get("count") or 1))
        except (TypeError, ValueError):
            return 1

    def plan_give_bank_many(self, uids, item_id, count):
        """El item a los bancos de muchas cuentas, partido en montones de Items.Count. Devuelve (plan, sin lugar)."""
        self.need(self.BANK, "UserUID", "Slot", "ItemID")
        stack = self.stack_of(item_id)
        piles = []
        left = max(1, int(count))
        stack = min(stack, 255)                      # ItemCount es de 1 byte en el juego
        while left > 0:
            piles.append(min(stack, left))
            left -= piles[-1]
        uids = sorted({int(u) for u in uids})
        used = {}
        for i in range(0, len(uids), 500):
            part = uids[i:i + 500]
            for u, sl in self.q("SELECT [UserUID], [Slot] FROM %s WHERE [UserUID] IN (%s)" % (
                    T(self.BANK), ", ".join(str(x) for x in part)))[1]:
                used.setdefault(int(u), set()).add(int(sl))
        has_count, has_date = self.has(self.BANK, "ItemCount"), self.has(self.BANK, "BuyDate")
        cols = "[UserUID], [Slot], [ItemID]" + (", [ItemCount]" if has_count else "") + (", [BuyDate]" if has_date
                                                                                         else "")
        vals = "?, ?, ?" + (", ?" if has_count else "") + (", GETDATE()" if has_date else "")
        plan, full = [], []
        for u in uids:
            free = [x for x in range(BANK_SLOTS) if x not in used.get(u, set())]
            if len(free) < len(piles):
                full.append(u)
                continue
            for slot, n in zip(free, piles):
                plan.append(("INSERT INTO %s (%s) VALUES (%s)" % (T(self.BANK), cols, vals),
                             [u, slot, int(item_id)] + ([n] if has_count else [])))
        return plan, full

    # ------------------------------------------------------------ ver el chat
    def chat_search(self, text="", char="", map_id=None, since=None, until=None, ctype=None, limit=2000):
        """Filas del ChatLog (lo mas nuevo primero): (fecha, personaje, tipo, a quien, mapa, texto). since / until =
        'AAAA-MM-DD' o 'AAAA-MM-DD HH:MM'. Solo lee."""
        t = CHATLOG
        self.need(t, "ChatData", "ChatTime")
        where, args = ["1 = 1"], []
        has_char = self.has(t, "CharID") and self.has(CHARS, "CharID", "CharName")
        if text:
            where.append("l.[ChatData] LIKE ?")
            args.append("%" + text.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]") + "%")
        if char:
            if has_char:
                where.append("c.[CharName] LIKE ?")
            elif self.has(t, "CharName"):
                where.append("l.[CharName] LIKE ?")
            else:
                raise ValueError("ChatLog: CharID / CharName")
            args.append(char.replace("*", "%"))
        if map_id not in (None, "") and self.has(t, "MapID"):
            where.append("l.[MapID] = ?")
            args.append(int(map_id))
        if ctype not in (None, "") and self.has(t, "ChatType"):
            where.append("l.[ChatType] = ?")
            args.append(int(ctype))
        if since:
            where.append("l.[ChatTime] >= ?")
            args.append(since)
        if until:
            where.append("l.[ChatTime] < DATEADD(day, 1, CAST(? AS date))" if len(until) <= 10 else
                         "l.[ChatTime] <= ?")
            args.append(until)
        who = "c.[CharName]" if has_char else ("l.[CharName]" if self.has(t, "CharName") else "''")
        join = " LEFT JOIN %s c ON c.[CharID] = l.[CharID]" % T(CHARS) if has_char else ""
        col = lambda n: "l.[%s]" % n if self.has(t, n) else "NULL"  # noqa: E731
        q = ("SELECT TOP (%d) l.[ChatTime], %s, %s, %s, %s, l.[ChatData] FROM %s l%s WHERE %s "
             "ORDER BY l.[ChatTime] DESC" % (int(limit), who, col("ChatType"), col("TargetName"), col("MapID"),
                                             T(t), join, " AND ".join(where)))
        return self.q(q, *args)[1]

    # ------------------------------------------------------------ items duplicados
    def find_dupes(self, limit=5000):
        """El mismo ItemUID en mas de un lugar (inventario, banco de la cuenta, deposito del gremio): la senal
        tipica de un dupeo. [(ItemUID, ItemID, nombre, lugar, duenio, cuenta)]. Solo lee."""
        parts = []
        if self.has(CHAR_ITEMS, "ItemUID", "CharID", "ItemID"):
            dele = " AND i.[Del] = 0" if self.has(CHAR_ITEMS, "Del") else ""
            acc = "c.[UserUID]" if self.has(CHARS, "UserUID") else "NULL"
            name = "c.[CharName]" if self.has(CHARS, "CharName") else "CAST(i.[CharID] AS varchar(20))"
            parts.append("SELECT i.[ItemUID] u, i.[ItemID] it, 'char' p, %s o, %s a FROM %s i LEFT JOIN %s c ON "
                         "c.[CharID] = i.[CharID] WHERE i.[ItemUID] <> 0%s" % (name, acc, T(CHAR_ITEMS), T(CHARS),
                                                                             dele))
        if self.has(USER_ITEMS, "ItemUID", "UserUID", "ItemID"):
            parts.append("SELECT s.[ItemUID], s.[ItemID], 'bank', CAST(s.[UserUID] AS varchar(20)), s.[UserUID] "
                         "FROM %s s WHERE s.[ItemUID] <> 0%s" % (
                             T(USER_ITEMS), " AND s.[Del] = 0" if self.has(USER_ITEMS, "Del") else ""))
        if self.has(GUILD_ITEMS, "ItemUID", "GuildID", "ItemID"):
            parts.append("SELECT g.[ItemUID], g.[ItemID], 'guild', CAST(g.[GuildID] AS varchar(20)), NULL FROM %s g "
                         "WHERE g.[ItemUID] <> 0%s" % (
                             T(GUILD_ITEMS), " AND g.[Del] = 0" if self.has(GUILD_ITEMS, "Del") else ""))
        if not parts:
            from .i18n import tr
            raise ValueError(tr("dp_no_tables"))
        allq = " UNION ALL ".join(parts)
        iname = ("(SELECT TOP (1) [ItemName] FROM %s WHERE [ItemID] = x.it)" % T(ITEMS)
                 if self.has(ITEMS, "ItemID", "ItemName") else "''")
        uid = "(SELECT TOP (1) [UserID] FROM %s WHERE [UserUID] = x.a)" % T(USERS) if self.has(
            USERS, "UserUID", "UserID") else "''"
        q = ("WITH x AS (%s) SELECT TOP (%d) x.u, x.it, %s, x.p, x.o, %s FROM x WHERE x.u IN "
             "(SELECT u FROM x GROUP BY u HAVING COUNT(*) > 1) ORDER BY x.u, x.p" % (allq, int(limit), iname, uid))
        return self.q(q)[1]

    # ------------------------------------------------------------ registro de acciones (PS_GameLog.ActionLog)
    def _act_cols(self):
        t = ACTIONLOG
        self.need(t, "ActionTime", "ActionType")
        vals = [c for c in ["Value%d" % i for i in range(1, 11)] + ["Text%d" % i for i in range(1, 5)]
                if self.has(t, c)]
        return t, vals

    def item_history(self, uid=None, item_id=None, char="", since=None, until=None, types=None, limit=2000):
        """Filas del ActionLog de un item (lo mas viejo primero): por ItemUID (Value1) o por ItemID (Value2).
        [(fecha, tipo, personaje, cuenta, mapa, Value1..Value10, Text1..Text4)] + nombres de esas columnas.
        Solo lee."""
        t, vals = self._act_cols()
        where, args = [], []
        ors = []
        if uid not in (None, "") and self.has(t, "Value1"):
            ors.append("[Value1] = ?")
            args.append(int(uid))
        if item_id not in (None, "") and self.has(t, "Value2"):
            ors.append("[Value2] = ?")
            args.append(int(item_id))
        if not ors:
            raise ValueError("ItemUID / ItemID")
        where.append("(" + " OR ".join(ors) + ")")
        if char and self.has(t, "CharName"):
            where.append("[CharName] LIKE ?")
            args.append(char.replace("*", "%"))
        if since:
            where.append("[ActionTime] >= ?")
            args.append(since)
        if until:
            where.append("[ActionTime] < DATEADD(day, 1, CAST(? AS date))")
            args.append(until)
        if types:
            where.append("[ActionType] IN (%s)" % ", ".join(str(int(x)) for x in types))
        col = lambda n: "[%s]" % n if self.has(t, n) else "NULL"  # noqa: E731
        q = ("SELECT TOP (%d) [ActionTime], [ActionType], %s, %s, %s%s FROM %s WHERE %s ORDER BY [ActionTime]" % (
            int(limit), col("CharName"), col("UserID"), col("MapID"), "".join(", [%s]" % v for v in vals), T(t),
            " AND ".join(where)))
        return vals, self.q(q, *args)[1]

    def char_actions(self, name, limit=300):
        """Ultimas acciones de un personaje (lo mas nuevo primero): (columnas, filas)."""
        t, vals = self._act_cols()
        self.need(t, "CharName")
        mp = "[MapID]" if self.has(t, "MapID") else "NULL"
        q = "SELECT TOP (%d) [ActionTime], [ActionType], %s%s FROM %s WHERE [CharName] = ? ORDER BY [ActionTime] DESC" % (
            int(limit), mp, "".join(", [%s]" % v for v in vals), T(t))
        return vals, self.q(q, name)[1]

    def action_types(self, days=7):
        """[(tipo, cantidad, ejemplo {columna: valor})] de los ultimos days dias: para ponerle nombre a cada tipo."""
        t, vals = self._act_cols()
        q = ("SELECT x.* FROM (SELECT [ActionType] AS at, COUNT(*) OVER (PARTITION BY [ActionType]) AS n, "
             "ROW_NUMBER() OVER (PARTITION BY [ActionType] ORDER BY [ActionTime] DESC) AS rn%s FROM %s "
             "WHERE [ActionTime] >= DATEADD(day, ?, GETDATE())) x WHERE x.rn = 1 ORDER BY x.at" % (
                 "".join(", [%s]" % v for v in vals), T(t)))
        out = []
        for r in self.q(q, -int(days))[1]:
            out.append((int(r[0]), int(r[1] or 0), dict(zip(vals, r[3:]))))
        return out

    def actions_per_day(self, days=30):
        """[(dia 'AAAA-MM-DD', tipo, cantidad)] de los ultimos days dias."""
        t, _v = self._act_cols()
        q = ("SELECT CONVERT(varchar(10), [ActionTime], 120) AS d, [ActionType], COUNT_BIG(*) FROM %s "
             "WHERE [ActionTime] >= DATEADD(day, ?, GETDATE()) GROUP BY CONVERT(varchar(10), [ActionTime], 120), "
             "[ActionType] ORDER BY 1, 2" % T(t))
        return [(str(d)[:10], int(a), int(n or 0)) for d, a, n in self.q(q, -int(days))[1]]

    def action_top_items(self, atype, days=30, limit=40):
        """[(ItemID, veces, suma de Value4)] del tipo atype en los ultimos days dias (Value2 = ItemID)."""
        t, _v = self._act_cols()
        if not self.has(t, "Value2"):
            return []
        amount = "SUM(CAST(ISNULL([Value4], 0) AS bigint))" if self.has(t, "Value4") else "0"
        q = ("SELECT TOP (%d) [Value2], COUNT_BIG(*), %s FROM %s WHERE [ActionType] = ? AND [ActionTime] >= "
             "DATEADD(day, ?, GETDATE()) GROUP BY [Value2] ORDER BY 2 DESC" % (int(limit), amount, T(t)))
        return [(int(a or 0), int(n or 0), int(s or 0)) for a, n, s in self.q(q, int(atype), -int(days))[1]]

    def actions_per_char(self, days=7):
        """[(personaje, cuenta, tipo, cantidad)] de los ultimos days dias."""
        t, _v = self._act_cols()
        self.need(t, "CharName")
        acc = "MAX([UserID])" if self.has(t, "UserID") else "''"
        q = ("SELECT [CharName], %s, [ActionType], COUNT_BIG(*) FROM %s WHERE [ActionTime] >= DATEADD(day, ?, "
             "GETDATE()) AND [CharName] IS NOT NULL AND [CharName] <> '' GROUP BY [CharName], [ActionType]" % (
                 acc, T(t)))
        return [(str(c or "").strip(), str(a or "").strip(), int(ty), int(n or 0))
                for c, a, ty, n in self.q(q, -int(days))[1]]

    def hours_per_char(self, days=7):
        """[(personaje, dia 'AAAA-MM-DD', horas distintas con acciones ese dia)]."""
        t, _v = self._act_cols()
        self.need(t, "CharName")
        q = ("SELECT [CharName], CONVERT(varchar(10), [ActionTime], 120), COUNT(DISTINCT DATEPART(hour, "
             "[ActionTime])) FROM %s WHERE [ActionTime] >= DATEADD(day, ?, GETDATE()) AND [CharName] IS NOT NULL "
             "GROUP BY [CharName], CONVERT(varchar(10), [ActionTime], 120)" % T(t))
        return [(str(c or "").strip(), str(d)[:10], int(h or 0)) for c, d, h in self.q(q, -int(days))[1]]

    def char_money(self, limit=3000):
        """{personaje: oro} de los que mas oro tienen (para comparar con una foto anterior)."""
        if not self.has(CHARS, "CharName", "Money"):
            return {}
        alive = " WHERE [Del] = 0" if self.has(CHARS, "Del") else ""
        q = "SELECT TOP (%d) [CharName], [Money] FROM %s%s ORDER BY [Money] DESC" % (int(limit), T(CHARS), alive)
        return {str(c or "").strip(): int(m or 0) for c, m in self.q(q)[1]}

    # ------------------------------------------------------------ limpiar registros (chat / acciones)
    def log_tables(self):
        """[(base, tabla, columna de fecha, filas, MB, mas viejo, mas nuevo)] de los registros que existen."""
        out = []
        for db, tb, col in LOG_TABLES:
            t = (db, tb)
            if not self.has(t, col):
                continue
            try:
                n, old, new = self.q("SELECT COUNT_BIG(*), MIN([%s]), MAX([%s]) FROM %s" % (col, col, T(t)))[1][0]
            except Exception:  # noqa
                continue
            mb = None
            try:
                r = self.q("SELECT SUM(a.total_pages) * 8 / 1024.0 FROM [%s].sys.partitions p JOIN [%s].sys."
                           "allocation_units a ON a.container_id = p.partition_id WHERE p.object_id = "
                           "OBJECT_ID('[%s].[dbo].[%s]')" % (db, db, db, tb))[1]
                mb = float(r[0][0]) if r and r[0][0] is not None else None
            except Exception:  # noqa
                pass
            out.append((db, tb, col, int(n or 0), mb, old, new))
        return out

    def count_older(self, db, tb, col, days):
        return int(self.q("SELECT COUNT_BIG(*) FROM %s WHERE [%s] < DATEADD(day, ?, GETDATE())" % (
            T((db, tb)), col), -int(days))[1][0][0] or 0)

    def delete_logs(self, db, tb, col, days, batch=20000, progress=None, stop=None):
        """Borra en tandas (cada una se confirma sola, para que el .ldf no crezca de golpe) lo anterior a days dias;
        days = None vacia la tabla (TRUNCATE). Sin copia para deshacer: son registros. Devuelve las filas borradas."""
        t = T((db, tb))
        total = 0
        with self.db.lock:
            cur = self.db.con.cursor()
            if days is None:
                cur.execute("SELECT COUNT_BIG(*) FROM %s" % t)
                n = int(cur.fetchone()[0] or 0)
                cur.execute("TRUNCATE TABLE %s" % t)
                self._commit(cur)
                log_action("Limpiar %s.%s (todo)" % (db, tb), [("TRUNCATE TABLE %s" % t, [])], "OK, %d filas" % n,
                           getattr(self.db, "server", ""))
                return n
            while True:
                if stop is not None and stop():
                    break
                cur.execute("DELETE TOP (%d) FROM %s WHERE [%s] < DATEADD(day, ?, GETDATE())" % (int(batch), t, col),
                            -int(days))
                n = max(cur.rowcount, 0)
                self._commit(cur)
                total += n
                if progress is not None:
                    progress(total)
                if n < batch:
                    break
        log_action("Limpiar %s.%s (mas de %d dias)" % (db, tb, days),
                   [("DELETE FROM %s WHERE [%s] < DATEADD(day, ?, GETDATE())" % (t, col), [-int(days)])],
                   "OK, %d filas" % total, getattr(self.db, "server", ""))
        return total

    def _commit(self, cur):
        con = self.db.con
        if hasattr(con, "commit"):
            try:
                con.commit()
                return
            except Exception:  # noqa
                pass
        try:
            cur.execute("IF @@TRANCOUNT > 0 COMMIT TRANSACTION")
        except Exception:  # noqa
            pass

    def shrink(self, db):
        """Achica los archivos de la base (despues de borrar mucho). Fuera de transaccion."""
        with self.db.lock:
            cur = self.db.con.cursor()
            self._commit(cur)
            cur.execute("DBCC SHRINKDATABASE ([%s], 10)" % db)
            try:
                while cur.nextset():
                    pass
            except Exception:  # noqa
                pass
            self._commit(cur)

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

    def plan_new_account(self, user_id, password, gm=False):
        """Cuenta nueva en Users_Master. Llena las columnas que conoce (UserID, Pw, fechas, Status, Admin...) y, para
        cualquier otra columna obligatoria sin valor por defecto, un 0 / '' / fecha de hoy. Si UserUID no es
        autonumerico, usa el mayor + 1. gm=True: Status 16, Admin 1, AdminLevel 255 (GM). Devuelve el plan."""
        t = USERS
        self.need(t, "UserID")
        user_id, password = user_id.strip(), password.strip()
        if not user_id or not password:
            raise ValueError("Falta el usuario o la contraseña.")
        if self.q("SELECT COUNT(*) FROM %s WHERE [UserID] = ?" % T(t), user_id)[1][0][0]:
            raise ValueError("Ya existe la cuenta %s." % user_id)
        for col, val in (("UserID", user_id), ("Pw", password)):
            ml = self.maxlen(t, col) if self.has(t, col) else None
            if ml and len(val) > ml:
                raise ValueError("%s: como mucho %d letras." % (col, ml))
        info = {}
        try:
            rows = self.q("SELECT COLUMN_NAME, IS_NULLABLE, COLUMN_DEFAULT, DATA_TYPE, "
                          "COLUMNPROPERTY(OBJECT_ID('[%s].[dbo].[%s]'), COLUMN_NAME, 'IsIdentity') "
                          "FROM [%s].INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = ?" % (
                              t[0], t[1], t[0]), t[1])[1]
            info = {r[0].lower(): (r[0], r[1] == "YES", r[2] is not None, str(r[3] or "").lower(), r[4] == 1)
                    for r in rows}
        except Exception:  # noqa - sin INFORMATION_SCHEMA: solo las columnas conocidas
            info = {k: (v, True, False, "", False) for k, v in self.cols(t).items()}
        vals = {"userid": user_id, "pw": password, "status": 16 if gm else 0, "admin": 1 if gm else 0,
                "adminlevel": 255 if gm else 0, "usequeue": 0, "leave": 0, "usertype": "N", "point": 0}
        cols, marks, args = [], [], []
        ident = info.get("useruid", (None, True, False, "", False))[4]
        if "useruid" in info and not ident:
            cols.append("[UserUID]")
            marks.append("(SELECT ISNULL(MAX([UserUID]), 0) + 1 FROM %s)" % T(t))
        for low, (name, nullable, has_default, dtype, is_ident) in info.items():
            if is_ident or low == "useruid":
                continue
            if low in vals:
                cols.append("[%s]" % name)
                marks.append("?")
                args.append(vals[low])
            elif low in ("joindate", "leavedate"):
                cols.append("[%s]" % name)
                marks.append("GETDATE()")
            elif not nullable and not has_default:
                cols.append("[%s]" % name)
                if "date" in dtype or "time" in dtype:
                    marks.append("GETDATE()")
                else:
                    marks.append("?")
                    args.append("" if "char" in dtype or "text" in dtype else 0)
        return [("INSERT INTO %s (%s) VALUES (%s)" % (T(t), ", ".join(cols), ", ".join(marks)), args)]

    def plan_move_char(self, charid, map_id, x, y, z):
        """Mover un personaje (desconectado) a otro mapa / lugar: Chars.Map, PosX, PosY, PosZ."""
        self.need(CHARS, "CharID", "Map", "PosX", "PosY", "PosZ")
        return [("UPDATE %s SET [Map] = ?, [PosX] = ?, [PosY] = ?, [PosZ] = ? WHERE [CharID] = ?" % T(CHARS),
                 [int(map_id), float(x), float(y), float(z), int(charid)])]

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
        if n:
            try:
                from .gui import journal
                journal.simple("db", what, undo=path, rows=n)
            except Exception:  # noqa
                pass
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


def task_script(bat_path, hour="04:00", as_user=True, name="Backup Shaiya"):
    """Texto del .bat que crea la tarea programada de Windows (se ejecuta una vez, como administrador)."""
    ru = '/ru "%USERNAME%"' if as_user else "/ru SYSTEM"
    return "\r\n".join([
        "@echo off",
        "rem Crea la tarea programada (%s) que corre todos los dias a las %s." % (name, hour),
        "rem Ejecutar como administrador. %s" % ("Te va a pedir tu contrasena de Windows." if as_user else ""),
        'schtasks /create /tn "%s" /tr "\\"%s\\"" /sc daily /st %s %s /rl highest /f' % (
            name, bat_path, hour, ru),
        "pause"]) + "\r\n"


def logclean_sql(tables, days, shrink=True, batch=20000):
    """T-SQL que deja solo los ultimos days dias de cada (base, tabla, columna), en tandas, y achica las bases."""
    out = ["SET NOCOUNT ON;"]
    for db, tb, col in tables:
        out.append("WHILE 1 = 1 BEGIN DELETE TOP (%d) FROM [%s].[dbo].[%s] WHERE [%s] < DATEADD(day, -%d, GETDATE()); "
                   "IF @@ROWCOUNT < %d BREAK; END;" % (int(batch), db, tb, col, int(days), int(batch)))
    if shrink:
        for db in sorted({t[0] for t in tables}):
            out.append("DBCC SHRINKDATABASE ([%s], 10) WITH NO_INFOMSGS;" % db)
    return " ".join(out)


def logclean_script(server, tables, days, folder, shrink=True, user="", password="", sqlcmd="sqlcmd"):
    """.bat para la maquina del SQL Server: deja los ultimos days dias de los registros (sin guardar contrasenas
    con -E)."""
    auth = "-E" if not user else '-U "%s" -P "%s"' % (user, password.replace('"', '""'))
    q = logclean_sql(tables, days, shrink).replace('"', '""')
    return "\r\n".join([
        "@echo off",
        "rem Limpieza diaria de los registros de Shaiya (lo armo el SAH Tool): deja los ultimos %d dias." % days,
        'if not exist "%s" mkdir "%s"' % (folder, folder),
        'echo %%date%% %%time%% inicio >> "%s\\limpieza.log"' % folder,
        '%s -S "%s" %s -b -t 0 -Q "%s" >> "%s\\limpieza.log" 2>&1' % (sqlcmd, server, auth, q, folder),
        'echo %%date%% %%time%% fin >> "%s\\limpieza.log"' % folder]) + "\r\n"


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
