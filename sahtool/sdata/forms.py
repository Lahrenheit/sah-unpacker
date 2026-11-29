# -*- coding: utf-8 -*-
"""Distribucion de las ventanas de edicion por tipo de SData (secciones, nombres de codigos y referencias).
Nombres de codigos tomados de GX Studio (item_view, equipment_fields, skill_layout, monster_data,
npcquest_view; BSD-3-Clause). Las claves son las etiquetas de columna del editor (p.ej. "Results2.Exp")."""
from .views import FACTIONS, SKILL_FAMILIES, CASH_BAGS

ELEMENTS = ("None", "Fire 1", "Water 1", "Earth 1", "Wind 1", "Fire 2", "Water 2", "Earth 2", "Wind 2")
MOB_ELEMENTS = ("Neutral", "Fire", "Water", "Earth", "Wind")
ATTACK_SPEED = ("None", "Ext. Slow", "Very Slow", "Slow", "A Bit Slow", "Normal", "A Bit Fast", "Fast", "Very Fast",
                "Ext. Fast")
GROW = ("Easy or higher", "Normal or higher", "Difficult or higher", "Ultimate")
SCALES = ("0.6x", "1x", "1.3x", "1.6x", "2x", "5x", "0.4x")
NPC_TYPES = ("Unknown", "Merchant", "Gate-Keeper", "Blacksmith", "PvP-Manager", "Gambling House", "Warehouse",
             "Normal NPC", "Guard", "Animal", "Apprentice", "Guild-Master", "Dead NPC", "Combat Commander")
NPC_FACTIONS = ("Both", "Light", "Dark")
QUEST_FACTIONS = ("Human", "Elf", "Light", "Deatheater", "Vail", "Fury", "All factions")
START_TYPES = ("Conditional quest in a chain", "Standard quest given by a NPC", "Quest given by object",
               "Hidden quest activated by a drop", "Letter-quest activated by click")
END_TYPES = ("Final", "Farm", "PvE", "PvP")
STATS = {0: "None", 1: "Health (base)", 2: "Mana (base)", 3: "Stamina (base)", 4: "Strength (STR)",
         5: "Reaction (REC)", 6: "Intelligence (INT)", 7: "Wisdom (WIS)", 8: "Dexterity (DEX)", 9: "Luck (LUC)",
         10: "Health (regain)", 11: "Stamina (regain)", 12: "Mana (regain)", 13: "SP Cost Reduction",
         14: "MP Cost Reduction", 15: "Attack Range", 16: "Attack Speed", 17: "Movement Speed",
         18: "Critical Attack Rate", 19: "Spell Cooldown Time", 20: "Physical Attack Rate", 21: "Shooting Attack Rate",
         22: "Magic Attack Rate", 23: "Physical Attack Power", 24: "Shooting Attack Power", 25: "Magic Attack Power",
         26: "Physical Defense", 27: "Shooting Defense", 28: "Magic Resistance", 29: "Physical Evasion Rate",
         30: "Shooting Evasion Rate", 31: "Magic Evasion Rate", 32: "Disable Physical Attack",
         33: "Disable Shooting Attack", 34: "Disable Magic Attack", 35: "Experience Gain Rate",
         38: "Experience Loss Rate", 39: "Warehouse Recall", 44: "Gold Drop Rate"}
WEAPONS = {0: "None", 1: "1H Sword", 2: "2H Sword", 3: "1H Axe", 4: "2H Axe", 5: "Dual Swords", 6: "Spear",
           7: "1H Blunt", 8: "2H Blunt", 9: "Reverse Sword", 10: "Dagger", 11: "Javelin", 12: "Staff", 13: "Bow",
           14: "Crossbow", 15: "Knuckles", 19: "Shield"}

E = lambda seq: dict(enumerate(seq))  # noqa: E731

ENUMS = {
    "Item": {"Country": E(FACTIONS), "Attrib": E(ELEMENTS), "AttackTime": E(ATTACK_SPEED), "Grow": E(GROW)},
    "Skill": {"Country": E(FACTIONS), "Grow": E(GROW), "TypeDetail": SKILL_FAMILIES,
              "TypeShow": E(("Noss / Other", "Passive", "Basic", "Combat", "Special")),
              "TypeAttack": E(("Passive", "Physical Attack", "Shooting Attack", "Magic Attack")),
              "TypeEffect": E(("Buff, Noss...", "Basic Damage", "Healing, Dispel", "Debuff", "Buff", "Fixed Damage",
                               "Other")),
              "TargetType": E(("Default", "Field Trap", "Caster", "Selected target", "Party", "Party / nearby allies",
                               "Enemies near caster", "Enemies near target / selected ally",
                               "Raid (healing or buff)")),
              "AttribType": E(ELEMENTS),
              "StateType": E(("None", "Sleep", "Stun", "Silence", "Darkness", "Immobilize", "Slow", "Flat Damage",
                              "Death's Touch", "HP damage over time", "SP damage over time", "MP damage over time",
                              "Mental Smasher", "Lower Attack or Defense", "Slump Shot", "Misfortunate")),
              "FixRange": E(("Seconds", "Hours / persists on death", "Seconds / persists on death")),
              "DefenseType": E(("None", "Melee Attacks", "Ranged Attacks", "Magical Attacks")),
              "DamageType": E(("Fixed damage", "Attack power plus bonus", "Attack power multiplier",
                               "Caster pool percentage", "Target pool percentage reduction",
                               "Target pool percentage damage")),
              "Weapon1": WEAPONS, "Weapon2": WEAPONS,
              "ChangeType": {0: "None", 10: "Evolution 1", 11: "Evolution 2", 12: "Evolution 3", 100: "Disguise",
                             101: "Degeneration", 102: "Monster Copy"},
              **{"AbilityType%d" % i: STATS for i in range(1, 11)}},
    "Monster": {"Day": E(SCALES), "Element": E(MOB_ELEMENTS),
                **{"AttackAni%d" % i: E(("Default attack", "Attack 1", "Attack 2", "Attack 3")) for i in (1, 2, 3)}},
    "NpcQuest": {"NpcType": E(NPC_TYPES), "Faction": E(NPC_FACTIONS), "StartType": E(START_TYPES),
                 "EndType": E(END_TYPES), "Mode": E(GROW), "ResultType": E(("Conditional or player choice",
                                                                            "First reward")),
                 "StartNpcType": E(NPC_TYPES), "EndNpcType": E(NPC_TYPES)},
    "Cash": {"Bag": E(CASH_BAGS)},
}
ENUMS["NpcSkill"] = ENUMS["Skill"]
QUEST_FACTION_ENUM = E(QUEST_FACTIONS)       # Faction de una quest (distinto del de un NPC)

TEXT_FIELDS = {"Description", "WelcomeMessage", "Summary", "InitialDescription", "QuestWindowSummary",
               "ReminderInstructions", "AlternateResponse", "CompletionMessage"}


def _ab(n):
    return ["AbilityType%d" % i for i in range(1, n + 1)] + ["AbilityValue%d" % i for i in range(1, n + 1)]


LAYOUTS = {
    "Item": [
        ("Identidad", ["Name", "Description", "ItemType", "ItemTypeId", "Model", "Icon", "Grade", "Quality"]),
        ("Requisitos", ["MinLevel", "MaxLevel", "Country", "AttackFighter", "DefenseFighter", "PatrolRogue",
                        "ShootRogue", "AttackMage", "DefenseMage", "Grow", "ReqStr", "ReqDex", "ReqRec", "ReqInt",
                        "ReqWis", "ReqLuc", "ReqVg", "ReqOg", "ReqIg"]),
        ("Combate", ["Attack", "AttackAdd", "Def", "Resist", "Range", "AttackTime", "Attrib", "Special", "Slot",
                     "Speed"]),
        ("Bonus", ["Hp", "Sp", "Mp", "Str", "Dex", "Rec", "Int", "Wis", "Luc", "Exp"]),
        ("Tienda y otros", ["BuyPrice", "SellPrice", "Drop", "Server", "Count", "Type2", "Type3", "Duration",
                            "ExtDuration", "SecOption", "OptionRate", "BuyMethod"]),
    ],
    "Skill": [
        ("Identidad", ["Name", "Description", "SkillLevel", "Icon", "Animation", "Effect", "Sound", "ToggleType"]),
        ("Requisitos", ["RequiredLevel", "Country", "AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue",
                        "AttackMage", "DefenseMage", "Grow", "Point", "PrevSkill"]
         + ["NeedWeapon%d" % i for i in range(1, 16)] + ["Shield", "Weapon1", "Weapon2", "WeaponValue", "Bag",
                                                          "Arrow"]),
        ("Tipo", ["TypeShow", "TypeAttack", "TypeEffect", "TypeDetail", "TargetType", "StateType", "AttribType",
                  "ChangeType", "ChangeLevel"]),
        ("Costo y tiempos", ["SP", "MP", "ReadyTime", "ResetTime", "AttackRange", "ApplyRange", "MultiAttack",
                             "KeepTime", "FixRange", "Disable", "SuccessType", "SuccessValue"]),
        ("Daño", ["DamageType", "DamageHP", "DamageSP", "DamageMP", "TimeDamageType", "TimeDamageHP",
                  "TimeDamageSP", "TimeDamageMP", "AddDamageHP", "AddDamageSP", "AddDamageMP"]),
        ("Habilidades", _ab(10)),
        ("Curación y defensa", ["HealHP", "HealSP", "HealMP", "TimeHealHP", "TimeHealSP", "TimeHealMP",
                                "DefenseType", "DefenseValue", "LimitHP"]),
    ],
    "Monster": [
        ("Identidad", ["MobName", "ModelId", "Level", "Hp", "Ai", "Day", "Size", "Element", "QuestItemId"]),
        ("Movimiento", ["NormalTime", "NormalStep", "ChaseTime", "ChaseStep"]),
        ("Ataques", ["AttackType1", "AttackAni1", "AttackType2", "AttackAni2", "AttackType3", "AttackAni3",
                     "AttackPlus3"]),
    ],
    "NpcQuest:Gate-Keepers": [
        ("NPC", ["NpcType", "NpcTypeId", "Name", "Model", "Faction", "MoveDistance", "MoveSpeed", "WelcomeMessage"]),
    ] + [("Destino %d" % i, ["Targets%d.%s" % (i, f) for f in ("MapId", "X", "Y", "Z", "TargetName", "Cost")])
         for i in (1, 2, 3)] + [("Quests", ["InQuests", "OutQuests"])],
    "NpcQuest:npc": [
        ("NPC", ["NpcType", "NpcTypeId", "Name", "Model", "Faction", "MoveDistance", "MoveSpeed", "WelcomeMessage"]),
        ("Quests", ["InQuests", "OutQuests"]),
    ],
    "NpcQuest:Quests": [
        ("Quest", ["Id", "Name", "Summary", "MinLevel", "MaxLevel", "Faction", "Mode", "Male", "Female"]),
        ("Clases", ["Fighter", "Defender", "Ranger", "Archer", "Mage", "Priest", "HG", "VG", "CG", "OG", "IG"]),
        ("Grupo y tiempo", ["PreviousQuestId", "RequireParty", "PartyFighter", "PartyDefender", "PartyRanger",
                            "PartyArcher", "PartyMage", "PartyPriest", "MinimumTime", "Time", "TickStartTerm",
                            "TickKeepTime", "TickReceiveCount"]),
        ("Inicio", ["StartType", "StartNpcType", "StartNpcId", "StartItemType", "StartItemId"]
         + ["RequiredItems%d.%s" % (i, f) for i in (1, 2, 3) for f in ("Type", "TypeId", "Count")]),
        ("Objetivo", ["EndType", "EndNpcType", "EndNpcId"]
         + ["FarmItems%d.%s" % (i, f) for i in (1, 2, 3) for f in ("Type", "TypeId", "Count")]
         + ["PvpKillCount", "RequiredMobId1", "RequiredMobCount1", "RequiredMobId2", "RequiredMobCount2",
            "ResultType", "ResultUserSelect"]),
        ("Textos", ["InitialDescription", "QuestWindowSummary", "ReminderInstructions", "AlternateResponse"]),
    ] + [("Recompensa %d" % i, ["Results%d.%s" % (i, f) for f in (
        "NeedMobId", "NeedMobCount", "NeedItemId", "NeedItemCount", "NeedTime", "NeedHG", "NeedVG", "NeedOG",
        "Exp", "Money", "ItemType1", "ItemTypeId1", "ItemCount1", "ItemType2", "ItemTypeId2", "ItemCount2",
        "ItemType3", "ItemTypeId3", "ItemCount3", "NextQuestId", "CompletionMessage")]
        + (["CompletionMessages%d" % i] if i <= 3 else [])) for i in range(1, 7)],
    "SetItem": [("Set", ["Index", "Name"]),
                ("Piezas", ["Items%d.%s" % (i, f) for i in range(1, 14) for f in ("Type", "TypeId")]),
                ("Bonus (sinergias)", ["Synergies%d" % i for i in range(1, 14)])],
    "DualLayerClothes": [("Ropa de dos capas", ["Index", "Upper", "Hands", "Lower", "Feet", "Face", "Head"])],
    "Cash": [("Producto", ["ProductName", "ProductCode", "Description", "Index", "Bag", "Icon", "Cost"]),
             ("Items", ["Items%d.%s" % (i, f) for i in range(1, 25) for f in ("ItemId", "Count")])],
}
LAYOUTS["NpcSkill"] = LAYOUTS["Skill"]

# Referencias: campo -> que nombre mostrar al lado. ("item", tipo, id) | ("item_id",) | ("mob",) | ("npc", tipo, id)
# | ("quest",). Se buscan por etiqueta de columna.
REFS = {
    "Item": {"ItemTypeId": ("item", "ItemType", "ItemTypeId")},
    "SetItem": {"Items%d.TypeId" % i: ("item", "Items%d.Type" % i, "Items%d.TypeId" % i) for i in range(1, 14)},
    "Monster": {"QuestItemId": ("item_id",)},
    "Cash": {"Items%d.ItemId" % i: ("item_id",) for i in range(1, 25)},
    "NpcQuest": dict(
        [("StartItemId", ("item", "StartItemType", "StartItemId")), ("StartNpcId", ("npc", "StartNpcType", "StartNpcId")),
         ("EndNpcId", ("npc", "EndNpcType", "EndNpcId")), ("PreviousQuestId", ("quest",)),
         ("RequiredMobId1", ("mob",)), ("RequiredMobId2", ("mob",))]
        + [("RequiredItems%d.TypeId" % i, ("item", "RequiredItems%d.Type" % i, "RequiredItems%d.TypeId" % i))
           for i in (1, 2, 3)]
        + [("FarmItems%d.TypeId" % i, ("item", "FarmItems%d.Type" % i, "FarmItems%d.TypeId" % i)) for i in (1, 2, 3)]
        + [("Results%d.NeedMobId" % i, ("mob",)) for i in range(1, 7)]
        + [("Results%d.NextQuestId" % i, ("quest",)) for i in range(1, 7)]
        + [("Results%d.ItemTypeId%d" % (i, k), ("item", "Results%d.ItemType%d" % (i, k), "Results%d.ItemTypeId%d" % (i, k)))
           for i in range(1, 7) for k in (1, 2, 3)]),
}


def layout_for(kind, table_title):
    if kind == "NpcQuest":
        if table_title == "Merchants":
            return None                             # tiene su propia ventana
        if table_title in ("Gate-Keepers", "Quests"):
            return LAYOUTS["NpcQuest:" + table_title]
        return LAYOUTS["NpcQuest:npc"]
    return LAYOUTS.get(kind)


def enum_for(kind, table_title, label):
    base = label.rsplit(".", 1)[-1]
    if kind == "NpcQuest" and table_title == "Quests" and base == "Faction":
        return QUEST_FACTION_ENUM
    return ENUMS.get(kind, {}).get(base)
