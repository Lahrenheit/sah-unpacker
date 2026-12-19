# -*- coding: utf-8 -*-
"""Formatos de los .SData del cliente (definiciones tomadas de Parsec, MIT - ver licenses/).

open_sdata(nombre, bytes) detecta el formato por el nombre y el episodio probando cuales leen el
archivo completo, y devuelve un SDataDoc con las tablas para el editor. doc.to_bytes() lo vuelve a
armar (cifrado igual que el original). Sin cambios, el resultado es identico al original.
"""
import os

from . import seed
from . import binfmt
from .schema import F, parse, build, columns, deepcopy

EP4, EP5, EP6, EP64, EP7 = 40, 50, 60, 64, 70
EP_NAMES = {EP4: "EP4", EP5: "EP5", EP6: "EP6", EP64: "EP6.4", EP7: "EP7"}

# ---------------------------------------------------------------- Item.SData
ITEM = [
    F("Name", "str"), F("Description", "str"), F("ItemType", "u8"), F("ItemTypeId", "u8"),
    F("Model", "u8"), F("Icon", "u8"), F("MinLevel", "u16"), F("Country", "u8"),
    F("AttackFighter", "u8"), F("DefenseFighter", "u8"), F("PatrolRogue", "u8"), F("ShootRogue", "u8"),
    F("AttackMage", "u8"), F("DefenseMage", "u8"), F("Grow", "u8"), F("Type2", "u8"), F("Type3", "u8"),
    F("ReqStr", "u16"), F("ReqDex", "u16"), F("ReqRec", "u16"), F("ReqInt", "u16"), F("ReqWis", "u16"),
    F("ReqLuc", "u16", None, EP6), F("ReqLuc", "u32", EP64),
    F("ReqVg", "u16"), F("ReqOg", "u8"), F("ReqIg", "u8"),
    F("Range", "u8", None, EP5), F("Range", "u16", EP6),
    F("AttackTime", "u8"), F("Attrib", "u8"), F("Special", "u8"), F("Slot", "u8"),
    F("Quality", "u16"), F("Attack", "u16"), F("AttackAdd", "u16"), F("Def", "u16"), F("Resist", "u16"),
    F("Hp", "u16"), F("Sp", "u16"), F("Mp", "u16"), F("Str", "u16"), F("Dex", "u16"), F("Rec", "u16"),
    F("Int", "u16"), F("Wis", "u16"), F("Luc", "u16"), F("Speed", "u8"), F("Exp", "u8"),
    F("BuyPrice", "u32"), F("SellPrice", "u32"), F("Grade", "u16"), F("Drop", "u16"),
    F("Server", "u8"), F("Count", "u8"),
    F("Duration", "u32", EP6), F("ExtDuration", "u8", EP6), F("SecOption", "u8", EP6),
    F("OptionRate", "u8", EP6), F("BuyMethod", "u8", EP6), F("MaxLevel", "u8", EP6),
] + [F("Arg%d" % i, "u8", EP6) for i in range(1, 6)] + [F("Arg%d" % i, "u32", EP6) for i in range(6, 15)]
ITEM_FILE = [F("Groups", ("list", None, [F("Items", ("list", None, ITEM))]))]

# ---------------------------------------------------------------- Monster.SData
MONSTER = [
    F("MobName", "str"), F("ModelId", "i16"), F("Level", "i16"), F("Ai", "u8"), F("Hp", "i32"),
    F("Day", "u8"), F("Size", "u8"), F("Element", "u8"), F("NormalTime", "i32"), F("NormalStep", "u8"),
    F("ChaseTime", "i32"), F("ChaseStep", "u8"), F("AttackType1", "u8"), F("AttackAni1", "u8"),
    F("AttackType2", "u8"), F("AttackAni2", "u8"), F("AttackType3", "u8"), F("AttackAni3", "u8"),
    F("AttackPlus3", "u8"), F("QuestItemId", "i16"),
]
MONSTER_FILE = [F("Records", ("list", None, MONSTER))]

# ---------------------------------------------------------------- Skill / NpcSkill.SData
SKILL = [
    F("Name", "str"), F("Description", "str"), F("SkillLevel", "u8"), F("Icon", "u16"), F("Animation", "u16"),
    F("Effect", "u8", EP6), F("ToggleType", "u8"), F("Sound", "u16"), F("RequiredLevel", "u16"),
    F("Country", "u8"), F("AttackFighter", "u8"), F("DefenseFighter", "u8"), F("PatrolRogue", "u8"),
    F("ShootRogue", "u8"), F("AttackMage", "u8"), F("DefenseMage", "u8"), F("Grow", "u8"), F("Point", "u8"),
    F("TypeShow", "u8"), F("TypeAttack", "u8"), F("TypeEffect", "u8"), F("TypeDetail", "u16"),
] + [F("NeedWeapon%d" % i, "u8") for i in range(1, 16)] + [
    F("Shield", "u8"), F("SP", "u16"), F("MP", "u16"), F("ReadyTime", "u8"), F("ResetTime", "u16"),
    F("AttackRange", "u8"), F("StateType", "u8"), F("AttribType", "u8"), F("Disable", "u16"),
    F("PrevSkill", "u16"), F("SuccessType", "u8"), F("SuccessValue", "u8"), F("TargetType", "u8"),
    F("ApplyRange", "u8"), F("MultiAttack", "u8"), F("KeepTime", "u16"), F("Weapon1", "u8"),
    F("Weapon2", "u8"), F("WeaponValue", "u8"), F("Bag", "u8"), F("Arrow", "u16"), F("DamageType", "u8"),
    F("DamageHP", "u16"), F("DamageSP", "u16"), F("DamageMP", "u16"), F("TimeDamageType", "u8"),
    F("TimeDamageHP", "u16"), F("TimeDamageSP", "u16"), F("TimeDamageMP", "u16"),
    F("AddDamageHP", "u16"), F("AddDamageSP", "u16"), F("AddDamageMP", "u16"),
]
for _i in range(1, 11):
    SKILL += [F("AbilityType%d" % _i, "u8", None if _i <= 3 else EP6),
              F("AbilityValue%d" % _i, "u16", None if _i <= 3 else EP6)]
SKILL += [F("HealHP", "u16"), F("HealSP", "u16"), F("HealMP", "u16"), F("TimeHealHP", "u16"),
          F("TimeHealSP", "u16"), F("TimeHealMP", "u16"), F("DefenseType", "u8"), F("DefenseValue", "u8"),
          F("LimitHP", "u8"), F("FixRange", "u8"), F("ChangeType", "u16"), F("ChangeLevel", "u16")]
SKILL_FILE = [F("Groups", ("list", None, [F("Levels", ("list", lambda ep: 9 if ep <= EP5 else 15, SKILL))]))]

# ---------------------------------------------------------------- otros
SETITEM = [F("Index", "u16"), F("Name", "str"),
           F("Items", ("list", 13, [F("Type", "u16"), F("TypeId", "u16")])),
           F("Synergies", ("list", 13, [F("Synergy", "str")]))]
SETITEM_FILE = [F("Records", ("list", None, SETITEM))]

CASH = [F("Index", "u32"), F("Bag", "u32"), F("Icon", "u32"), F("Cost", "u32"),
        F("Items", ("list", 24, [F("ItemId", "u32"), F("Count", "u8")])),
        F("ProductName", "str"), F("ProductCode", "str"), F("Description", "str")]
CASH_FILE = [F("Products", ("list", None, CASH))]

KILLSTATUS = [F("Faction", "u8"), F("BlessValue", "i32"), F("Index", "u16"),
              F("Bonuses", ("list", 6, [F("BonusType", "u8"), F("BonusValue", "u16")]))]
KILLSTATUS_FILE = [F("Records", ("list", None, KILLSTATUS))]

DUALLAYER = [F("Index", "u16"), F("Upper", "u16"), F("Hands", "u16"), F("Lower", "u16"),
             F("Feet", "u16"), F("Face", "u16"), F("Head", "u16")]
DUALLAYER_FILE = [F("Records", ("list", None, DUALLAYER))]

GH_GENERAL = [F("Unknown", "i32"), F("HousePrice", "i32"), F("ServicePrice", "i32")]
GH_NPCINFO = [F("PriceRate", "u8"), F("NpcLvl", "u8"), F("RapiceMixPercentRate", "u8"),
              F("RapiceMixDecreRate", "u8"), F("MinRank", "u8"), F("Icon", "u16"), F("SysMsgId", "u16"),
              F("UpPrice", "u16"), F("ServicePrice", "u16"), F("NpcType", "u8"), F("Group", "u8")]
GH_NPC = [F("NpcId", "u32")]
GUILDHOUSE_FILE = GH_GENERAL + [F("NpcInfoList", ("list", 36, GH_NPCINFO)), F("Npcs", ("list", 24, GH_NPC))]


# ---------------------------------------------------------------- tablas
class Table:
    """Una pestana del editor. rows = [(meta, dict)]; virt = columnas de solo lectura sacadas de meta.
    containers: lista (por fila) de la lista que la contiene, si se pueden agregar/borrar filas."""

    def __init__(self, title, rows, fields, ep, virt=(), growable=False, name_col=None):
        self.title, self.rows, self.fields, self.ep = title, rows, fields, ep
        self.cols = columns(fields, ep)
        if name_col:                       # la columna del nombre primero (como GX Studio / shStudio)
            self.cols.sort(key=lambda c: c[0] != name_col)
        self.virt = list(virt)
        self.growable = growable
        self.name_col = name_col


def _item_tables(root, ep):
    rows = [({"list": g["Items"], "group": gi}, it) for gi, g in enumerate(root["Groups"]) for it in g["Items"]]
    return [Table("Item", rows, ITEM, ep, growable=True, name_col="Name")]


def _skill_tables(root, ep):
    rows = [({"SkillId": gi + 1, "Nivel": li + 1}, s)              # la ID de skill empieza en 1 (como la base)
            for gi, g in enumerate(root["Groups"]) for li, s in enumerate(g["Levels"])]
    return [Table("Skill", rows, SKILL, ep, virt=("SkillId", "Nivel"), name_col="Name")]


def _list_tables(key, fields, title, name_col=None):
    def make(root, ep):
        rows = [({"list": root[key], "#": i}, r) for i, r in enumerate(root[key])]
        return [Table(title, rows, fields, ep, virt=("#",), growable=True, name_col=name_col)]
    return make


def _gh_tables(root, ep):
    return [Table("General", [({}, root)], GH_GENERAL, ep),
            Table("NpcInfo", [({"#": i}, r) for i, r in enumerate(root["NpcInfoList"])], GH_NPCINFO, ep, virt=("#",)),
            Table("Npcs", [({"#": i}, r) for i, r in enumerate(root["Npcs"])], GH_NPC, ep, virt=("#",))]

# ---------------------------------------------------------------- NpcQuest.SData (Parsec NpcQuest, EP5 / EP6)
NPC_HEAD = [F("NpcType", "u8"), F("NpcTypeId", "i16")]
NPC_BODY = [F("Model", "i32"), F("MoveDistance", "i32"), F("MoveSpeed", "i32"), F("Faction", "i32"),
            F("Name", "str"), F("WelcomeMessage", "str")]
NPC_TAIL = [F("InQuests", ("list", None, "i16")), F("OutQuests", ("list", None, "i16"))]
MERCHANT = NPC_HEAD + [F("MerchantType", "u8")] + NPC_BODY + \
    [F("Items", ("list", None, [F("ItemType", "u8"), F("ItemTypeId", "u8")]))] + NPC_TAIL
GATE_TARGET = [F("MapId", "u16"), F("X", "f32"), F("Y", "f32"), F("Z", "f32"), F("TargetName", "str"),
               F("Cost", "u32")]
GATEKEEPER = NPC_HEAD + NPC_BODY + [F("Targets", ("list", 3, GATE_TARGET))] + NPC_TAIL
STANDARD_NPC = NPC_HEAD + NPC_BODY + NPC_TAIL
NPC_GROUPS = ("Blacksmiths", "PvpManagers", "GamblingHouses", "Warehouses", "NormalNpcs", "Guards", "Animals",
              "Apprentices", "GuildMasters", "DeadNpcs", "CombatCommanders")
QUEST_ITEM = [F("Type", "u8"), F("TypeId", "u8"), F("Count", "u8")]
QUEST_RESULT = [F("NeedMobId", "u16"), F("NeedMobCount", "u8"), F("NeedItemId", "u8"), F("NeedItemCount", "u8"),
                F("NeedTime", "u32"), F("NeedHG", "u16"), F("NeedVG", "i16"), F("NeedOG", "u8"),
                F("Exp", "u32"), F("Money", "u32"), F("ItemType1", "u8"), F("ItemTypeId1", "u8"),
                F("ItemCount1", "u8", EP6), F("ItemType2", "u8", EP6), F("ItemTypeId2", "u8", EP6),
                F("ItemCount2", "u8", EP6), F("ItemType3", "u8", EP6), F("ItemTypeId3", "u8", EP6),
                F("ItemCount3", "u8", EP6), F("NextQuestId", "u16"), F("CompletionMessage", "str", EP6)]
QUEST = [F("Id", "u16"), F("Name", "str"), F("Summary", "str"), F("MinLevel", "u16"), F("MaxLevel", "u16"),
         F("Faction", "u8"), F("Mode", "u8"), F("Male", "u8"), F("Female", "u8")] + \
    [F(j, "u8") for j in ("Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest")] + \
    [F("HG", "u16"), F("VG", "i16"), F("CG", "u8"), F("OG", "u8"), F("IG", "u8"), F("PreviousQuestId", "u16"),
     F("RequireParty", "u8")] + \
    [F("Party" + j, "u8") for j in ("Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest")] + \
    [F("MinimumTime", "u32"), F("Time", "u32"), F("TickStartTerm", "u32"), F("TickKeepTime", "u32"),
     F("TickReceiveCount", "u32"), F("StartType", "u8"), F("StartNpcType", "u8"), F("StartNpcId", "u16"),
     F("StartItemType", "u8"), F("StartItemId", "u8"), F("RequiredItems", ("list", 3, QUEST_ITEM)),
     F("EndType", "u8"), F("EndNpcType", "u8"), F("EndNpcId", "i16"), F("FarmItems", ("list", 3, QUEST_ITEM)),
     F("PvpKillCount", "u8"), F("RequiredMobId1", "u16"), F("RequiredMobCount1", "u8"),
     F("RequiredMobId2", "u16"), F("RequiredMobCount2", "u8"), F("ResultType", "u8"), F("ResultUserSelect", "u8"),
     F("Results", ("list", lambda ep: 3 if ep <= EP5 else 6, QUEST_RESULT)),
     F("InitialDescription", "str"), F("QuestWindowSummary", "str"), F("ReminderInstructions", "str"),
     F("AlternateResponse", "str"),
     F("CompletionMessages", ("list", 3, [F("CompletionMessage", "str")]), None, EP5)]
QUEST_LINK = [F("StartQuests", ("list", None, "u16")), F("EndQuests", ("list", None, "u16"))]
NPCQUEST_FILE = [F("Merchants", ("list", None, MERCHANT)), F("Gatekeepers", ("list", None, GATEKEEPER))] + \
    [F(g, ("list", None, STANDARD_NPC)) for g in NPC_GROUPS] + \
    [F("QuestLinks", ("list", 65536, QUEST_LINK)), F("Quests", ("list", None, QUEST))]


def _npcquest_tables(root, ep):
    def tab(key, fields, title):
        rows = [({"list": root[key], "#": i}, r) for i, r in enumerate(root[key])]
        return Table(title, rows, fields, ep, virt=("#",), growable=True,
                     name_col="Name")
    return [tab("Merchants", MERCHANT, "Merchants"), tab("Gatekeepers", GATEKEEPER, "Gate-Keepers")] + \
        [tab(g, STANDARD_NPC, g) for g in NPC_GROUPS] + [tab("Quests", QUEST, "Quests")]


FORMATS = {
    "item.sdata": ("Item", ITEM_FILE, (EP64, EP6, EP5), _item_tables),
    "monster.sdata": ("Monster", MONSTER_FILE, (EP5,), _list_tables("Records", MONSTER, "Monster", "MobName")),
    "skill.sdata": ("Skill", SKILL_FILE, (EP6, EP5), _skill_tables),
    "skill4.sdata": ("Skill", SKILL_FILE, (EP6, EP5), _skill_tables),
    "skill5.sdata": ("Skill", SKILL_FILE, (EP6, EP5), _skill_tables),
    "npcskill.sdata": ("NpcSkill", SKILL_FILE, (EP6, EP5), _skill_tables),
    "setitem.sdata": ("SetItem", SETITEM_FILE, (EP5,), _list_tables("Records", SETITEM, "SetItem", "Name")),
    "cash.sdata": ("Cash", CASH_FILE, (EP5,), _list_tables("Products", CASH, "Cash", "ProductName")),
    "killstatus.sdata": ("KillStatus", KILLSTATUS_FILE, (EP5,), _list_tables("Records", KILLSTATUS, "KillStatus")),
    "duallayerclothes.sdata": ("DualLayerClothes", DUALLAYER_FILE, (EP5,),
                               _list_tables("Records", DUALLAYER, "DualLayerClothes")),
    "guildhouse.sdata": ("GuildHouse", GUILDHOUSE_FILE, (EP5,), _gh_tables),
    "npcquest.sdata": ("NpcQuest", NPCQUEST_FILE, (EP6, EP5), _npcquest_tables),
}


def supported(name):
    return os.path.basename(name.replace("\\", "/")).lower() in FORMATS


def _guess_keys(name):
    """Formatos a probar: el del nombre exacto; si no, los que aparecen en el nombre
    (nuevo_Item.SData -> item) y despues todos los demas."""
    low = os.path.basename(name.replace("\\", "/")).lower()
    if low in FORMATS:
        return [low]
    inname = sorted((k for k in FORMATS if k[:-6] in low), key=len, reverse=True)
    return inname + [k for k in FORMATS if k not in inname]


class SDataDoc:
    def __init__(self, name, raw, enc="cp1252"):
        self.name = os.path.basename(name.replace("\\", "/"))
        self.raw = raw
        self.enc = enc
        self.plain, self.encrypted = seed.decode(raw)
        if binfmt.supported(self.name):
            self._open_bin(binfmt.key_for(self.name), enc)
            return
        keys = _guess_keys(self.name)
        exact = len(keys) == 1
        last = None
        for key in keys:
            kind, fields, eps, tables = FORMATS[key]
            for ep in eps:                  # el formato/episodio que lee el archivo completo
                try:
                    root, end = parse(self.plain, fields, ep, enc)
                except Exception as e:      # noqa
                    last = e
                    continue
                if end == len(self.plain) and (exact or self._plausible(kind, root)):
                    self.kind, self.fields, self._tables = kind, fields, tables
                    self.eps = eps
                    self.ep, self.root = ep, root
                    break
                last = ValueError("sobran %d bytes" % (len(self.plain) - end))
            else:
                continue
            break
        else:
            if not exact and not any(k[:-6] in self.name.lower() for k in FORMATS):
                raise KeyError(self.name)
            raise ValueError("Formato no reconocido para %s (%s)" % (self.name, last))
        self.tables = self._tables(self.root, self.ep)

    def _open_bin(self, key, enc):
        """Tablas que no son SData (MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, PC, DB*.SData)."""
        kind, fields, eps, tables = binfmt.registry()[key]
        if callable(fields):
            fields = fields(self.plain)
        if tables is None:
            tables = binfmt.bsd_tables(fields)
        last = None
        for ep in eps(self.plain):
            try:
                root, end = parse(self.plain, fields, ep, enc)
            except Exception as e:      # noqa
                last = e
                continue
            if end == len(self.plain):
                break
            last = ValueError("sobran %d bytes" % (len(self.plain) - end))
        else:
            raise ValueError("Formato no reconocido para %s (%s)" % (self.name, last))
        self.kind, self.fields, self._tables, self.ep, self.root = kind, fields, tables, ep, root
        self.eps = ()
        self.tables = tables(root, ep)

    @staticmethod
    def _plausible(kind, root):
        """Evita falsos positivos al adivinar por contenido (listas no vacias)."""
        for v in root.values():
            if isinstance(v, list):
                return len(v) > 0
        return True

    @property
    def ep_name(self):
        if binfmt.supported(self.name):
            sig = self.root.get("Sig")
            if isinstance(sig, bytes):
                return sig.decode("latin-1")
            return "v%s" % self.ep if self.kind in ("Seff", "Zon") else ""
        return EP_NAMES.get(self.ep, str(self.ep))

    def episodes(self):
        """[(ep, nombre)] a los que se puede pasar el archivo (vacio si no tiene episodios)."""
        return [(e, EP_NAMES.get(e, str(e))) for e in getattr(self, "eps", ()) if len(self.eps) > 1]

    def convert_episode(self, ep_to):
        """Cambia el episodio del documento (EP5 / EP6 / EP6.4...)."""
        from .schema import convert_ep
        if ep_to == self.ep:
            return
        old, ep_from = self.root, self.ep
        self.root = convert_ep(self.fields, self.root, self.ep, ep_to)
        if self.kind == "NpcQuest":         # EP5: 3 mensajes aparte; EP6: un mensaje dentro de cada resultado
            for qo, qn in zip(old["Quests"], self.root["Quests"]):
                if ep_from <= EP5 < ep_to:
                    for i, m in enumerate(qo["CompletionMessages"][:len(qn["Results"])]):
                        qn["Results"][i]["CompletionMessage"] = m["CompletionMessage"].copy()
                elif ep_to <= EP5 < ep_from:
                    for i, r in enumerate(qo["Results"][:len(qn["CompletionMessages"])]):
                        qn["CompletionMessages"][i]["CompletionMessage"] = r["CompletionMessage"].copy()
        self.ep = ep_to
        self.rebuild_tables()

    def rebuild_tables(self):
        self.tables = self._tables(self.root, self.ep)

    def regroup_items(self):
        """Item.SData: cada item tiene que estar en el grupo de su ItemType (grupo N = tipo N)."""
        if self.kind != "Item":
            return 0
        moved = 0
        groups = self.root["Groups"]
        for gi, g in enumerate(groups):
            keep = []
            for it in g["Items"]:
                t = it["ItemType"]
                if 1 <= t != gi + 1:
                    while len(groups) < t:
                        groups.append({"Items": []})
                    groups[t - 1]["Items"].append(it)
                    moved += 1
                else:
                    keep.append(it)
            g["Items"][:] = keep
        if moved:
            self.rebuild_tables()
        return moved

    def plain_bytes(self):
        self.regroup_items()
        return build(self.fields, self.root, self.ep)

    def to_bytes(self):
        """Archivo final, cifrado igual que el original."""
        return seed.encode_like(self.raw, self.plain_bytes())

    # --- filas
    def duplicate(self, table, idx):
        meta, row = table.rows[idx]
        lst = meta.get("list")
        if lst is None:
            raise ValueError("Esta tabla tiene una cantidad fija de filas.")
        new = deepcopy(row)
        if self.kind == "Item":
            new["ItemTypeId"] = min(255, max([r["ItemTypeId"] for r in lst] + [0]) + 1)
        lst.insert(lst.index(row) + 1, new)
        self.rebuild_tables()
        return new

    def delete(self, table, rows):
        for meta, row in rows:
            lst = meta.get("list")
            if lst is None:
                raise ValueError("Esta tabla tiene una cantidad fija de filas.")
            for i, r in enumerate(lst):
                if r is row:
                    del lst[i]
                    break
        self.rebuild_tables()


def open_sdata(name, raw, enc="cp1252"):
    return SDataDoc(name, raw, enc)
